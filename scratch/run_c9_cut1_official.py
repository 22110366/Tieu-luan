"""
Script: scratch/run_c9_cut1_official.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Thực nghiệm CHÍNH THỨC ĐÓNG BĂNG 1 LẦN DUY NHẤT trên Test set Lát cắt 1 (N = 1.782):
    C9 = Proposed V3 (V1_STRICT_SKIP), k_probe = 5 khóa cứng, Pool N = 20,
         Adaptive-k single-pass (đã sửa lỗi double-truncation cục bộ), K_min floor = 6.

Thông số đã chốt (1A, 2A):
- Generator: gemma2:9b (Ollama local RTX 4060, num_ctx = 4096, num_predict = 512, T = 0.0)
  -> Khớp 100% với Generator của bảng C1-C6 chính thức Lát cắt 1 VÀ với Generator chọn K_min=6 trên Dev.
- Tầng 1/2 Gating: k_probe = 5 khóa cứng, τ_low = 0.44, τ_high = 0.48, δ_margin = 0.02, V1_STRICT_SKIP.
  Tái sử dụng đúng 210 phán quyết Tầng 2 đã thẩm định từ C5 (Google Direct) để đảm bảo quyết định
  Gating bất biến 100% giữa C5 và C9 (ablation 1 biến chuẩn Mục 4 QUY_TAC).
- top_k_semantic = 2.
- Judge: gemini-3.5-flash-lite (T = 0.0), pool kết hợp Google Direct + Proxy Shopaikey (3:1 + circuit breaker),
  tái sử dụng exact (uid, prediction) cache từ C1-C6 cho các câu trùng nguyên văn (ví dụ SKIP).
- Dữ liệu: CHỈ data/stage_c_cut1_questions.json (N = 1.782 = 1.682 LoCoMo conv-41..50 + 100 LongMemEval).
- Seed cố định: SEED = 42 (giống hệt C1-C6 và Cluster Bootstrap B = 1.000).
- Chạy ĐÚNG 1 LẦN, KHÔNG sửa code lõi (dual_memory_agent.py, retrieval_gating.py),
  KHÔNG tự ý chạy thêm biến thể nào khác sau khi có kết quả.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import random
import re
import sys
import time
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy import stats

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"c:\ncTLCN")

from dotenv import load_dotenv
load_dotenv(r"c:\ncTLCN\.env")

from episodic_memory import (
    EpisodicStoreManager,
    RetrievedEpisode,
    SentenceTransformerEmbeddingProvider,
)
from semantic_memory import SemanticMemoryConfig, SemanticStoreManager
from retrieval_gating import (
    ArbitratorLLMClient,
    GateDecision,
    GeminiArbitratorClient,
    LowZoneVariant,
    RetrievalGatingConfig,
    RetrievalGatingEngine,
    TargetMemoryStore,
    truncate_adaptive_k,
)
from dual_memory_agent import (
    MAX_PROMPT_BUDGET_TOKENS,
    OllamaGeneratorClient,
)
from qa_evaluator import (
    GeminiJudgeClient,
    GeminiProxyJudgeClient,
    compute_token_f1,
)

SEED = 42
POOL_N = 20
K_MIN_FLOOR = 6
CONFIG_NAME = "C9_PROPOSED_V3_KMIN6"

CUT1_QUESTIONS_PATH = r"c:\ncTLCN\data\stage_c_cut1_questions.json"
RUN1_PATH = r"c:\ncTLCN\data\stage_c_run1_results.jsonl"
RUN2_PATH = r"c:\ncTLCN\data\stage_c_run2_results.jsonl"
OUT_RESULTS_PATH = r"c:\ncTLCN\data\stage_c_c9_cut1_results.jsonl"
OUT_SUMMARY_PATH = r"c:\ncTLCN\data\stage_c_c9_cut1_summary.json"

SYSTEM_PROMPT_EN = (
    "You are an AI assistant with access to conversational long-term memory. "
    "Answer the user's question accurately and concisely based on the provided context. "
    "Always respond strictly in English. "
    "If the context does not contain the answer, or if the question has a false premise, "
    "state clearly that it is not mentioned."
)


class UidCachedArbitratorClient(ArbitratorLLMClient):
    """
    Trọng tài Tầng 2 sử dụng chính xác phán quyết đã thẩm định từ C5 (Google Direct) theo uid
    để đảm bảo 100% bất biến quyết định Gating giữa C5 và C9; fallback Google Direct nếu thiếu.
    """

    def __init__(self, cache_by_uid: Dict[str, str], fallback: ArbitratorLLMClient) -> None:
        self.cache_by_uid = cache_by_uid
        self.fallback = fallback
        self.current_uid: Optional[str] = None
        self.cache_hits = 0
        self.live_calls = 0

    def set_current_uid(self, uid: str) -> None:
        self.current_uid = uid

    def evaluate(self, prompt: str) -> Tuple[str, int, int, float]:
        if self.current_uid and self.current_uid in self.cache_by_uid:
            self.cache_hits += 1
            return self.cache_by_uid[self.current_uid], max(1, len(prompt) // 4), 1, 15.0
        self.live_calls += 1
        decision, t_in, t_out, lat_ms = self.fallback.evaluate(prompt)
        if self.current_uid:
            self.cache_by_uid[self.current_uid] = "YES" if "YES" in decision.upper() else "NO"
        return decision, t_in, t_out, lat_ms


class ResilientCombinedJudgePool:
    """
    Pool Judge kết hợp Google Direct (pool keys) + Proxy Shopaikey (3:1) kèm Circuit-Breaker:
    - Nếu Google Direct lỗi liên tiếp 3 lần (ví dụ 429/quota), tạm cô lập Google trong 180s và
      định tuyến thẳng sang Proxy Shopaikey để không lãng phí thời gian chờ.
    - Không bao giờ âm thầm trả UNKNOWN: nếu cả 2 nguồn thất bại sau tối đa retries thì ném lỗi
      dừng an toàn sau khi đã lưu checkpoint.
    """

    def __init__(self, google_keys: List[str], timeout_sec: float = 25.0) -> None:
        self.google_client = (
            GeminiJudgeClient(api_keys=google_keys, model="gemini-3.5-flash-lite", timeout_sec=timeout_sec, max_retries=3)
            if google_keys
            else None
        )
        try:
            self.proxy_client = GeminiProxyJudgeClient(model="gemini-3.5-flash-lite", timeout_sec=timeout_sec + 10.0, max_retries=4)
        except Exception:
            self.proxy_client = None

        if not self.google_client and not self.proxy_client:
            raise RuntimeError("Không có Judge client nào khả dụng (Google Direct & Proxy đều trống)!")

        self.turn = 0
        self.google_consec_fails = 0
        self.google_cooldown_until = 0.0
        self.stats = {
            "google_direct": {"calls": 0, "success": 0, "errors": 0},
            "proxy_shopaikey": {"calls": 0, "success": 0, "errors": 0},
        }

    def judge_single(self, question: str, ground_truth: str, prediction: str, max_retries: int = 3) -> Tuple[bool, str, float, str]:
        self.turn += 1
        now = time.time()
        google_ready = (self.google_client is not None) and (now >= self.google_cooldown_until)

        order: List[Tuple[str, Any]] = []
        if google_ready and self.proxy_client is not None:
            if self.turn % 4 == 0:
                order = [("proxy_shopaikey", self.proxy_client), ("google_direct", self.google_client)]
            else:
                order = [("google_direct", self.google_client), ("proxy_shopaikey", self.proxy_client)]
        elif self.proxy_client is not None:
            order = [("proxy_shopaikey", self.proxy_client)]
            if self.google_client is not None:
                order.append(("google_direct", self.google_client))
        elif self.google_client is not None:
            order = [("google_direct", self.google_client)]

        last_err = None
        for attempt in range(1, max_retries + 1):
            for source_name, client in order:
                self.stats[source_name]["calls"] += 1
                try:
                    _, raw_text, lat_ms = client.judge(
                        question=question,
                        ground_truth=ground_truth,
                        prediction=prediction,
                    )
                    cleaned = raw_text.strip().upper()
                    has_yes = bool(re.search(r"\bYES\b|\[YES\]", cleaned))
                    has_no = bool(re.search(r"\bNO\b|\[NO\]", cleaned))

                    if has_yes and not has_no:
                        self.stats[source_name]["success"] += 1
                        if source_name == "google_direct":
                            self.google_consec_fails = 0
                        return True, "YES", lat_ms, source_name
                    if has_no and not has_yes:
                        self.stats[source_name]["success"] += 1
                        if source_name == "google_direct":
                            self.google_consec_fails = 0
                        return False, "NO", lat_ms, source_name

                    self.stats[source_name]["errors"] += 1
                    last_err = f"{source_name} ambiguous output: '{cleaned[:60]}'"
                    time.sleep(1.0)
                except Exception as e:
                    self.stats[source_name]["errors"] += 1
                    last_err = f"{source_name}: {e}"
                    if source_name == "google_direct":
                        self.google_consec_fails += 1
                        if self.google_consec_fails >= 3:
                            self.google_cooldown_until = time.time() + 180.0
                    time.sleep(1.2)

        raise RuntimeError(f"Judge pool thất bại sau {max_retries} vòng thử: {last_err}")


def check_vietnamese(text: str) -> bool:
    vn_chars = "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
    return any(c in vn_chars for c in text.lower())


def truncate_to_budget(text_blocks: List[str], max_tokens: int = MAX_PROMPT_BUDGET_TOKENS) -> str:
    joined = "\n\n".join(b for b in text_blocks if b.strip())
    approx_tokens = len(joined) // 4
    if approx_tokens <= max_tokens:
        return joined
    max_chars = max_tokens * 4
    return joined[-max_chars:]


def compute_adaptive_k_single_pass(
    episodes: List[RetrievedEpisode],
    k_min_floor: int = K_MIN_FLOOR,
) -> Tuple[int, int, List[RetrievedEpisode]]:
    if not episodes:
        return 0, 0, []
    if len(episodes) == 1:
        return 1, 1, list(episodes)
    scores = [float(ep.similarity) for ep in episodes]
    gaps = [scores[i] - scores[i + 1] for i in range(len(scores) - 1)]
    steepest_idx = max(range(len(gaps)), key=lambda i: gaps[i])
    k_star = steepest_idx + 1
    selected = truncate_adaptive_k(episodes, min_k=k_min_floor)
    k_final = len(selected)
    assert k_final == min(len(episodes), max(k_star, k_min_floor))
    return k_star, k_final, selected


def load_jsonl(path: str) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    records.append(json.loads(line))
    return records


def save_jsonl_atomic(path: str, records: List[Dict[str, Any]]) -> None:
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp_path, path)


def run_dry_check(
    questions: List[Dict[str, Any]],
    locomo_store: EpisodicStoreManager,
    longmem_store: EpisodicStoreManager,
    c5_map: Dict[str, Dict[str, Any]],
) -> None:
    print("=" * 95)
    print("C9 CUT 1 DRY-RUN CHECK (0 LLM CALL, 0 JUDGE CALL) — KIỂM TRA KHỚP GATING VỚI C5 (N=1.782)")
    print("=" * 95)
    t2_missing = 0
    gate_mismatch = 0
    ret_cnt = 0
    k_finals = []
    k_stars = []
    max_ctx_chars = 0

    for q in questions:
        uid = q["uid"]
        query = q["question"]
        bench = q.get("benchmark", "locomo")
        if bench == "longmemeval":
            store = longmem_store
            sid = uid.replace("longmem_", "")
        else:
            store = locomo_store
            sid = q.get("sample_id", "default_session")
        scope = {"sample_id": sid}

        p5 = store.retrieve_episodic(query, top_k=5, filter_dict=scope)
        s1 = float(p5[0].similarity) if p5 else 0.0
        s5 = float(p5[-1].similarity) if p5 else 0.0
        ds = s1 - s5
        c5_rec = c5_map.get(uid, {})

        if s1 >= 0.48 and ds < 0.02:
            tier = 2
            if c5_rec.get("tier_used") != 2:
                t2_missing += 1
            dec = c5_rec.get("gating_decision", "RETRIEVE")
        elif s1 >= 0.48 and ds >= 0.02:
            tier = 1
            dec = "RETRIEVE"
        elif s1 <= 0.44:
            tier = 1
            dec = "SKIP"
        else:
            tier = 2
            if c5_rec.get("tier_used") != 2:
                t2_missing += 1
            dec = c5_rec.get("gating_decision", "RETRIEVE")

        if dec != c5_rec.get("gating_decision"):
            gate_mismatch += 1

        if dec == "RETRIEVE":
            ret_cnt += 1
            p20 = store.retrieve_episodic(query, top_k=POOL_N, filter_dict=scope)
            ks, kf, sel = compute_adaptive_k_single_pass(p20, k_min_floor=K_MIN_FLOOR)
            k_stars.append(ks)
            k_finals.append(kf)
            ctx_len = sum(len(ep.content) + 45 for ep in sel)
            if ctx_len > max_ctx_chars:
                max_ctx_chars = ctx_len
        else:
            k_finals.append(0)

    print(f"[*] Tổng câu: {len(questions)} | RETRIEVE: {ret_cnt} | SKIP: {len(questions) - ret_cnt}")
    print(f"[*] Gate mismatch vs C5: {gate_mismatch} | Tier 2 ngoài cache C5: {t2_missing}")
    print(f"[*] Avg k* (RET): {sum(k_stars)/max(1,len(k_stars)):.3f} | Avg k_final (All): {sum(k_finals)/len(k_finals):.3f}")
    print(f"[*] Max context chars (trước budget 14,000): {max_ctx_chars} (~{max_ctx_chars//4} tokens)")
    print("=" * 95)


def compute_full_comparison_and_save(c9_records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Chạy đúng pipeline Cluster Bootstrap (B=1.000, seed=42) và Paired Exact McNemar Test
    giữa C9 và toàn bộ C1-C6 trên cùng N=1.782 câu Lát cắt 1.
    """
    ordered_configs = [
        "C1_FULL_CONTEXT",
        "C2_ALWAYS_RETRIEVE_TOP_K",
        "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF",
        "C4_SINGLE_THRESHOLD",
        "C5_PROPOSED_V1_STRICT",
        "C6_PROPOSED_V2_MACRO",
        CONFIG_NAME,
    ]

    cfg_records: Dict[str, Dict[str, Dict[str, Any]]] = {c: {} for c in ordered_configs}
    for r in load_jsonl(RUN1_PATH) + load_jsonl(RUN2_PATH):
        cfg = r.get("config")
        uid = r.get("uid")
        if cfg in cfg_records and uid:
            cfg_records[cfg][uid] = r
    for r in c9_records:
        cfg_records[CONFIG_NAME][r["uid"]] = r

    # 1. Cluster Bootstrap đúng y hệt scratch/run_full_cut1_mcnemar_and_bootstrap.py (B=1000, seed=42)
    def cluster_bootstrap_single(recs_map: Dict[str, Dict[str, Any]], num_bootstrap: int = 1000, seed: int = 42) -> Dict[str, Any]:
        rng = random.Random(seed)
        clusters: Dict[str, List[Dict[str, Any]]] = {}
        for uid, r in recs_map.items():
            if "_qa_" in uid:
                cid = uid.split("_qa_")[0]
            elif uid.startswith("longmem"):
                cid = "longmemeval"
            else:
                cid = "other"
            clusters.setdefault(cid, []).append(r)

        cluster_keys = list(clusters.keys())
        acc_samples = []
        f1_samples = []
        for _ in range(num_bootstrap):
            sampled_c = rng.choices(cluster_keys, k=len(cluster_keys))
            boot_recs = []
            for c in sampled_c:
                boot_recs.extend(clusters[c])
            acc = sum(1 for r in boot_recs if r.get("judge_decision") == "YES") / len(boot_recs) * 100.0
            f1 = sum(float(r.get("f1", 0.0)) for r in boot_recs) / len(boot_recs)
            acc_samples.append(acc)
            f1_samples.append(f1)

        n_tot = len(recs_map)
        n_judged = sum(1 for r in recs_map.values() if r.get("judge_decision") in ("YES", "NO"))
        n_yes = sum(1 for r in recs_map.values() if r.get("judge_decision") == "YES")
        direct_acc = (n_yes / n_tot * 100.0) if n_tot else 0.0
        direct_f1 = sum(float(r.get("f1", 0.0)) for r in recs_map.values()) / n_tot if n_tot else 0.0
        avg_prompt_tok = sum(float(r.get("prompt_tokens", 0.0)) for r in recs_map.values()) / n_tot
        avg_gate_tok = sum(float(r.get("gating_tokens", 0.0)) for r in recs_map.values()) / n_tot
        avg_comp_tok = sum(float(r.get("completion_tokens", 0.0)) for r in recs_map.values()) / n_tot
        avg_total_prompt_plus_gate = avg_prompt_tok + avg_gate_tok
        avg_chunks = sum(float(r.get("episodes_retrieved", 0.0)) for r in recs_map.values()) / n_tot
        avg_lat = sum(float(r.get("latency_ms", 0.0)) for r in recs_map.values()) / n_tot

        return {
            "n_total": n_tot,
            "n_judged": n_judged,
            "correct": n_yes,
            "direct_acc_pct": round(direct_acc, 2),
            "bootstrap_acc_mean": round(float(np.mean(acc_samples)), 2),
            "bootstrap_acc_std": round(float(np.std(acc_samples)), 2),
            "bootstrap_acc_ci_low": round(float(np.percentile(acc_samples, 2.5)), 2),
            "bootstrap_acc_ci_high": round(float(np.percentile(acc_samples, 97.5)), 2),
            "direct_f1": round(direct_f1, 4),
            "bootstrap_f1_mean": round(float(np.mean(f1_samples)), 4),
            "avg_chunks_all": round(avg_chunks, 2),
            "avg_prompt_tokens": round(avg_prompt_tok, 1),
            "avg_gating_tokens": round(avg_gate_tok, 1),
            "avg_completion_tokens": round(avg_comp_tok, 1),
            "avg_prompt_plus_gating_tokens": round(avg_total_prompt_plus_gate, 1),
            "acc_per_100_prompt_tokens": round(direct_acc / (avg_prompt_tok / 100.0), 2) if avg_prompt_tok > 0 else 0.0,
            "acc_per_100_total_tokens": round(direct_acc / (avg_total_prompt_plus_gate / 100.0), 2) if avg_total_prompt_plus_gate > 0 else 0.0,
            "avg_turn_latency_ms": round(avg_lat, 1),
            "num_clusters": len(cluster_keys),
            "clusters": sorted(cluster_keys),
        }

    # Chạy bootstrap độc lập cho C9 (seed=42) và đọc thống kê cho C1-C6
    metrics_by_cfg = {cfg: cluster_bootstrap_single(cfg_records[cfg], num_bootstrap=1000, seed=SEED) for cfg in ordered_configs}

    # 2. Paired Exact McNemar giữa C9 và từng baseline C1..C6
    def pairwise_mcnemar(cfg_a: str, cfg_b: str) -> Dict[str, Any]:
        ma, mb = cfg_records[cfg_a], cfg_records[cfg_b]
        uids = [u for u in ma if u in mb and ma[u].get("judge_decision") in ("YES", "NO") and mb[u].get("judge_decision") in ("YES", "NO")]
        a = b = c = d = 0
        for u in uids:
            ra = (ma[u]["judge_decision"] == "YES")
            rb = (mb[u]["judge_decision"] == "YES")
            if ra and rb:
                a += 1
            elif ra and not rb:
                b += 1
            elif not ra and rb:
                c += 1
            else:
                d += 1
        nd = b + c
        p_exact = float(stats.binomtest(b, nd, 0.5, alternative="two-sided").pvalue) if nd > 0 else 1.0
        chi2_edw = ((abs(b - c) - 1.0) ** 2 / nd) if nd > 0 else 0.0
        p_edw = float(1.0 - stats.chi2.cdf(chi2_edw, df=1)) if nd > 0 else 1.0
        acc_a = (a + b) / len(uids) * 100.0
        acc_b = (a + c) / len(uids) * 100.0
        return {
            "cfg_a": cfg_a,
            "cfg_b": cfg_b,
            "n": len(uids),
            "acc_a_pct": round(acc_a, 2),
            "acc_b_pct": round(acc_b, 2),
            "delta_acc_pct": round(acc_a - acc_b, 2),
            "both_yes": a,
            "a_wins_b": b,
            "b_wins_c": c,
            "both_no": d,
            "p_exact": round(p_exact, 6),
            "chi2_edwards": round(chi2_edw, 4),
            "p_chi2_edwards": round(p_edw, 6),
        }

    mcnemar_results = {
        f"C9_vs_{b.split('_')[0]}": pairwise_mcnemar(CONFIG_NAME, b)
        for b in ordered_configs[:-1]
    }

    # 3. Phân nhóm chi tiết (LoCoMo Cat 1..5 + LongMemEval) cho C2, C3, C4, C5, C6, C9
    def category_breakdown(recs_map: Dict[str, Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        buckets: Dict[str, List[Dict[str, Any]]] = {}
        for uid, r in recs_map.items():
            if uid.startswith("longmem"):
                key = "longmemeval_all"
            else:
                key = f"locomo_cat_{r.get('category')}"
            buckets.setdefault(key, []).append(r)
        out = {}
        for k in sorted(buckets.keys()):
            sub = buckets[k]
            cor = sum(1 for r in sub if r.get("judge_decision") == "YES")
            out[k] = {
                "correct": cor,
                "total": len(sub),
                "accuracy_pct": round(cor / len(sub) * 100.0, 2),
            }
        return out

    cat_breakdowns = {
        cfg: category_breakdown(cfg_records[cfg])
        for cfg in ("C2_ALWAYS_RETRIEVE_TOP_K", "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF", "C4_SINGLE_THRESHOLD", "C5_PROPOSED_V1_STRICT", "C6_PROPOSED_V2_MACRO", CONFIG_NAME)
    }

    # 4. Thống kê riêng của C9 (zone, decision, k_star, judge_source)
    c9_ret = [r for r in c9_records if r["gating_decision"] == "RETRIEVE"]
    c9_extra = {
        "retrieve_count": len(c9_ret),
        "skip_count": len(c9_records) - len(c9_ret),
        "avg_k_star_on_retrieve": round(sum(r["k_star"] for r in c9_ret) / max(1, len(c9_ret)), 3),
        "avg_k_final_on_retrieve": round(sum(r["episodes_retrieved"] for r in c9_ret) / max(1, len(c9_ret)), 3),
        "k_star_gt_6_count": sum(1 for r in c9_ret if r["k_star"] > 6),
        "zone_distribution": dict(Counter(r["gating_zone"] for r in c9_records)),
        "tier_distribution": dict(Counter(r["tier_used"] for r in c9_records)),
        "judge_source_distribution": dict(Counter(r["judge_source"] for r in c9_records)),
        "vietnamese_leak_count": sum(1 for r in c9_records if r.get("is_vietnamese")),
        "avg_latency_probe_ms": round(sum(r["latency_probe_ms"] for r in c9_records) / len(c9_records), 2),
        "avg_latency_gen_ms": round(sum(r["latency_gen_ms"] for r in c9_records) / len(c9_records), 2),
    }

    summary = {
        "experiment": "C9_OFFICIAL_CUT1_SINGLE_SHOT",
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "seed": SEED,
        "dataset": CUT1_QUESTIONS_PATH,
        "n_questions": len(c9_records),
        "frozen_config": {
            "config_name": CONFIG_NAME,
            "variant": "V1_STRICT_SKIP",
            "k_probe_locked": 5,
            "tau_low": 0.44,
            "tau_high": 0.48,
            "delta_margin": 0.02,
            "pool_depth_N": POOL_N,
            "k_min_floor": K_MIN_FLOOR,
            "adaptive_k_single_pass_fix": True,
            "core_code_unmodified": True,
            "top_k_semantic": 2,
            "generator": "gemma2:9b (Ollama local, num_ctx=4096, temperature=0.0, num_predict=512)",
            "arbitrator": "gemini-3.5-flash-lite (Google Direct, 210 verified C5 Cut1 cache)",
            "judge": "gemini-3.5-flash-lite (temperature=0.0, CombinedPool Google Direct + Proxy Shopaikey)",
            "generator_matches_dev_and_official_c1_c6": True,
        },
        "c9_diagnostics": c9_extra,
        "metrics_all_configs": metrics_by_cfg,
        "mcnemar_c9_vs_baselines": mcnemar_results,
        "category_breakdowns": cat_breakdowns,
    }

    with open(OUT_SUMMARY_PATH, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Chạy chính thức 1 lần duy nhất C9 trên Lát cắt 1 (N=1.782).")
    parser.add_argument("--dry-run", action="store_true", help="Kiểm tra khớp Gating với C5 và phân bố k_final (0 LLM call).")
    args = parser.parse_args()

    random.seed(SEED)
    np.random.seed(SEED)

    # 1. Nạp câu hỏi Lát cắt 1 (N = 1.782)
    with open(CUT1_QUESTIONS_PATH, "r", encoding="utf-8") as f:
        questions = json.load(f)
    assert len(questions) == 1782, f"Kỳ vọng 1.782 câu Lát cắt 1, thực tế {len(questions)}"

    # 2. Nạp bản ghi C5 chính thức (để lấy 210 phán quyết Tầng 2 đã thẩm định + exact Judge cache)
    run1_records = load_jsonl(RUN1_PATH)
    run2_records = load_jsonl(RUN2_PATH)
    c5_map: Dict[str, Dict[str, Any]] = {}
    t2_cache_by_uid: Dict[str, str] = {}
    judge_exact_cache: Dict[Tuple[str, str], Tuple[bool, str, str]] = {}

    for r in run1_records + run2_records:
        uid = r.get("uid")
        pred = str(r.get("prediction", "")).strip()
        jdec = r.get("judge_decision")
        if uid and jdec in ("YES", "NO"):
            # Chỉ nạp exact-prediction cache (ưu tiên bản ghi C5/C6 sau cùng)
            judge_exact_cache[(uid, pred)] = (
                jdec == "YES",
                jdec,
                f"cached_cut1_{r.get('judge_source', 'verified')}",
            )
        if r.get("config") == "C5_PROPOSED_V1_STRICT" and uid:
            c5_map[uid] = r
            if r.get("tier_used") == 2:
                t2_cache_by_uid[uid] = "YES" if r.get("gating_decision") == "RETRIEVE" else "NO"

    print(f"[*] Cut 1 questions: {len(questions)} | C5 verified map: {len(c5_map)} | T2 cache: {len(t2_cache_by_uid)} | Judge exact cache: {len(judge_exact_cache)}")

    # 3. Khởi tạo Embedding & 2 Episodic Stores (LoCoMo + LongMemEval) + Semantic Store
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    locomo_store = EpisodicStoreManager(
        persist_directory=r"c:\ncTLCN\data\benchmark_stage_c_store",
        collection_name="locomo_stage_c_traces",
        backend="chroma",
        embedding_provider=embedder,
    )
    longmem_store = EpisodicStoreManager(
        persist_directory=r"c:\ncTLCN\data\benchmark_longmemeval_store",
        collection_name="longmemeval_stage_c_traces",
        backend="chroma",
        embedding_provider=embedder,
    )
    semantic_cfg = SemanticMemoryConfig(
        persist_directory=r"c:\ncTLCN\data\benchmark_semantic_store",
        decay_rate=0.05,
        prune_threshold=0.15,
        summary_model="gemini-3.5-flash-lite",
    )
    semantic_store = SemanticStoreManager(config=semantic_cfg, embedding_provider=embedder)
    print(f"[*] LoCoMo Store: {locomo_store.count()} traces | LongMemEval Store: {longmem_store.count()} traces")

    if args.dry_run:
        run_dry_check(questions, locomo_store, longmem_store, c5_map)
        return

    # 4. Khởi tạo Generator (gemma2:9b, num_ctx=4096, T=0.0) và Arbitrator (210 cache + Google Direct)
    generator_client = OllamaGeneratorClient(
        model="gemma2:9b",
        default_num_ctx=4096,
        num_gpu=999,
        timeout_sec=120.0,
    )
    raw_arb = GeminiArbitratorClient(model_name="gemini-3.5-flash-lite")
    assert raw_arb.base_url == "https://generativelanguage.googleapis.com", (
        f"VI PHẠM: Arbitrator base_url={raw_arb.base_url}"
    )
    arb_client = UidCachedArbitratorClient(cache_by_uid=t2_cache_by_uid, fallback=raw_arb)

    gating_cfg = RetrievalGatingConfig(
        tau_low=0.44,
        tau_high=0.48,
        delta_margin=0.02,
        k_probe=5,  # KHÓA CỨNG k_probe=5
        min_k=K_MIN_FLOOR,
        variant=LowZoneVariant.V1_STRICT_SKIP,
        enable_logging=False,
    )
    gating_locomo = RetrievalGatingEngine(locomo_store, gating_cfg, arb_client)
    gating_longmem = RetrievalGatingEngine(longmem_store, gating_cfg, arb_client)

    # 5. Nạp checkpoint C9 nếu resume
    c9_records = load_jsonl(OUT_RESULTS_PATH)
    done_uids = {r["uid"] for r in c9_records}
    print(f"[*] Checkpoint C9 hiện có: {len(done_uids)}/{len(questions)} câu.")

    # ==========================================================================
    # GIAI ĐOẠN 1: GENERATOR C9 (1.782 CÂU, LOCAL GEMMA2:9B, NUM_CTX=4096)
    # ==========================================================================
    if len(done_uids) < len(questions):
        print("\n" + "=" * 95)
        print(f"GIAI ĐOẠN 1/3: CHẠY GENERATOR {CONFIG_NAME} (N=1.782, gemma2:9b, num_ctx=4096, K_min=6, Pool N=20)")
        print("=" * 95)
        t_gen_start = time.time()
        processed_new = 0

        for idx, q in enumerate(questions, 1):
            uid = q["uid"]
            if uid in done_uids:
                continue

            query = q["question"]
            gold_ans = str(q["ground_truth"])
            cat = q["category"]
            bench = q.get("benchmark", "locomo")
            if bench == "longmemeval":
                store = longmem_store
                g_eng = gating_longmem
                sid = uid.replace("longmem_", "")
            else:
                store = locomo_store
                g_eng = gating_locomo
                sid = q.get("sample_id", "default_session")
            scope_filter = {"sample_id": sid}

            arb_client.set_current_uid(uid)
            t_turn_0 = time.perf_counter()

            # 1) Gating với k_probe=5 khóa cứng, tắt truncation bên trong
            g_res = g_eng.evaluate(
                query=query,
                filter_dict=scope_filter,
                apply_adaptive_truncation=False,
            )

            # 2) Hậu-RETRIEVE: lấy pool N=20 và cắt Adaptive-k single-pass với K_min=6
            selected_eps: List[RetrievedEpisode] = []
            semantic_gists: List[Any] = []
            k_star = 0
            k_final = 0
            pool_ms = 0.0
            scores_N: List[float] = []

            if g_res.decision == GateDecision.RETRIEVE:
                if g_res.target_store in (TargetMemoryStore.EPISODIC, TargetMemoryStore.BOTH):
                    t_p0 = time.perf_counter()
                    pool_eps = store.retrieve_episodic(query, top_k=POOL_N, filter_dict=scope_filter)
                    pool_ms = (time.perf_counter() - t_p0) * 1000.0
                    scores_N = [round(float(ep.similarity), 5) for ep in pool_eps]
                    k_star, k_final, selected_eps = compute_adaptive_k_single_pass(pool_eps, k_min_floor=K_MIN_FLOOR)

                if g_res.target_store in (TargetMemoryStore.SEMANTIC, TargetMemoryStore.BOTH):
                    scored_gists = semantic_store.retrieve_semantic(
                        query=query, top_k=2, session_id=sid, update_hebbian=False
                    )
                    semantic_gists = [g for g, _ in scored_gists]

            lat_probe_ms = g_res.latency_total_ms + pool_ms

            # 3) Ghép ngữ cảnh chuẩn DualMemoryAgent (English eval_mode)
            context_blocks: List[str] = []
            if semantic_gists:
                gist_texts = [f"- [General Knowledge] {g.content}" for g in semantic_gists]
                context_blocks.append("### LONG-TERM SUMMARY CONTEXT:\n" + "\n".join(gist_texts))
            if selected_eps:
                ep_texts = [
                    f"- [Memory Date: {ep.timestamp}] {ep.role.upper()}: {ep.content}"
                    for ep in selected_eps
                ]
                context_blocks.append("### RETRIEVED MEMORY SEGMENTS:\n" + "\n".join(ep_texts))

            bounded_context = truncate_to_budget(context_blocks, MAX_PROMPT_BUDGET_TOKENS)
            user_prompt = f"Reference Context:\n{bounded_context}\n\nQuestion: {query}\nAnswer:"

            # 4) Sinh câu trả lời bằng gemma2:9b (num_ctx=4096, T=0.0)
            pred, tok_p, tok_c, lat_gen_ms = generator_client.generate_response(
                system_prompt=SYSTEM_PROMPT_EN,
                user_prompt=user_prompt,
                max_tokens=512,
                temperature=0.0,
            )
            turn_lat_ms = (time.perf_counter() - t_turn_0) * 1000.0
            f1 = compute_token_f1(pred, gold_ans)

            rec = {
                "experiment": "C9_OFFICIAL_CUT1_SINGLE_SHOT",
                "seed": SEED,
                "config": CONFIG_NAME,
                "variant": "V1_STRICT_SKIP",
                "k_probe_locked": 5,
                "pool_depth_N": POOL_N,
                "k_min_floor": K_MIN_FLOOR,
                "adaptive_k_single_pass_fix": True,
                "uid": uid,
                "benchmark": bench,
                "sample_id": sid,
                "category": cat,
                "query": query,
                "ground_truth": gold_ans,
                "prediction": pred,
                "judge_decision": "PENDING_OFFLINE_EVAL",
                "is_correct": False,
                "judge_source": "PENDING",
                "judge_latency_ms": 0.0,
                "is_vietnamese": check_vietnamese(pred),
                "f1": round(f1, 4),
                "latency_ms": round(turn_lat_ms, 1),
                "latency_probe_ms": round(lat_probe_ms, 2),
                "latency_gen_ms": round(lat_gen_ms, 1),
                "prompt_tokens": tok_p,
                "completion_tokens": tok_c,
                "gating_tokens": g_res.probe_tokens_in + g_res.probe_tokens_out,
                "gating_decision": g_res.decision.value,
                "gating_zone": g_res.zone.value,
                "tier_used": g_res.tier_used,
                "gating_s1": round(float(g_res.s_1), 4),
                "gating_delta_s": round(float(g_res.delta_s), 4),
                "k_star": k_star,
                "episodes_retrieved": k_final,
                "scores_pool_N": scores_N,
                "model": "gemma2:9b",
                "num_ctx": 4096,
            }
            c9_records.append(rec)
            done_uids.add(uid)
            processed_new += 1

            if processed_new % 20 == 0 or len(done_uids) == len(questions):
                save_jsonl_atomic(OUT_RESULTS_PATH, c9_records)
            if processed_new % 50 == 0 or len(done_uids) == len(questions):
                elapsed_m = (time.time() - t_gen_start) / 60.0
                rpm = processed_new / elapsed_m if elapsed_m > 0 else 0.0
                eta_m = (len(questions) - len(done_uids)) / rpm if rpm > 0 else 0.0
                print(
                    f"  [C9 GEN] {len(done_uids):4d}/1782 ({len(done_uids)/1782*100:5.1f}%) | "
                    f"T2(cache/live)={arb_client.cache_hits}/{arb_client.live_calls} | "
                    f"Last k*={k_star}, k_fin={k_final}, tok={tok_p} | {rpm:4.1f} req/m | ETA: {eta_m:4.1f}m",
                    flush=True,
                )

        save_jsonl_atomic(OUT_RESULTS_PATH, c9_records)
        print(f"[DONE GEN] Hoàn tất 1.782/1.782 câu Generator C9 sau {(time.time() - t_gen_start)/60.0:.2f} phút!")

    # ==========================================================================
    # GIAI ĐOẠN 2: LLM JUDGE C9 (GEMINI-3.5-FLASH-LITE, COMBINED POOL + EXACT CACHE)
    # ==========================================================================
    pending_idx = [i for i, r in enumerate(c9_records) if r.get("judge_decision") not in ("YES", "NO")]
    print("\n" + "=" * 95)
    print(f"GIAI ĐOẠN 2/3: CHẤM LLM JUDGE {CONFIG_NAME} | Cần chấm: {len(pending_idx)}/1782")
    print("=" * 95)

    if pending_idx:
        google_keys: List[str] = []
        for i in range(1, 11):
            k = os.getenv(f"GEMINI_API_KEY_{i}")
            if k and k.strip() and k.strip() not in google_keys:
                google_keys.append(k.strip())
        base_k = os.getenv("GEMINI_API_KEY")
        if base_k and base_k.strip() and base_k.strip() not in google_keys:
            google_keys.append(base_k.strip())

        print(f"[*] Google Direct keys loaded: {len(google_keys)} | Proxy Shopaikey enabled.")
        pool = ResilientCombinedJudgePool(google_keys=google_keys, timeout_sec=25.0)

        t_j_start = time.time()
        cache_hits_j = 0
        live_calls_j = 0

        for step_i, rec_idx in enumerate(pending_idx, 1):
            rec = c9_records[rec_idx]
            uid = rec["uid"]
            pred_clean = str(rec["prediction"]).strip()
            j_key = (uid, pred_clean)

            if j_key in judge_exact_cache:
                is_cor, verdict, src = judge_exact_cache[j_key]
                rec["judge_decision"] = verdict
                rec["is_correct"] = is_cor
                rec["judge_source"] = src
                rec["judge_latency_ms"] = 0.0
                cache_hits_j += 1
            else:
                time.sleep(0.30)
                is_cor, verdict, lat_j, src = pool.judge_single(
                    question=rec["query"],
                    ground_truth=str(rec["ground_truth"]),
                    prediction=pred_clean,
                )
                rec["judge_decision"] = verdict
                rec["is_correct"] = is_cor
                rec["judge_source"] = src
                rec["judge_latency_ms"] = round(lat_j, 1)
                judge_exact_cache[j_key] = (is_cor, verdict, src)
                live_calls_j += 1

            if step_i % 20 == 0 or step_i == len(pending_idx):
                save_jsonl_atomic(OUT_RESULTS_PATH, c9_records)
            if step_i % 100 == 0 or step_i == len(pending_idx):
                judged_so_far = sum(1 for r in c9_records if r.get("judge_decision") in ("YES", "NO"))
                yes_so_far = sum(1 for r in c9_records if r.get("judge_decision") == "YES")
                acc_now = yes_so_far / judged_so_far * 100.0
                el_m = (time.time() - t_j_start) / 60.0
                rpm = live_calls_j / el_m if el_m > 0 else 0.0
                print(
                    f"  [C9 JUDGE] {judged_so_far:4d}/1782 ({judged_so_far/1782*100:5.1f}%) | "
                    f"Acc: {acc_now:5.2f}% ({yes_so_far}/{judged_so_far}) | "
                    f"Cache={cache_hits_j}, Live={live_calls_j} (G:{pool.stats['google_direct']['success']}/P:{pool.stats['proxy_shopaikey']['success']}) | "
                    f"{rpm:4.1f} live req/m",
                    flush=True,
                )

        save_jsonl_atomic(OUT_RESULTS_PATH, c9_records)
        print(f"[DONE JUDGE] Hoàn tất 1.782/1.782 câu Judge C9 sau {(time.time() - t_j_start)/60.0:.2f} phút!")

    # ==========================================================================
    # GIAI ĐOẠN 3: CLUSTER BOOTSTRAP (B=1.000, SEED=42) & PAIRED EXACT MCNEMAR
    # ==========================================================================
    print("\n" + "=" * 115)
    print("GIAI ĐOẠN 3/3: TỔNG HỢP THỐNG KÊ CHÍNH THỨC LÁT CẮT 1 (C1-C6 + C9, N = 1.782)")
    print("=" * 115)
    summary = compute_full_comparison_and_save(c9_records)

    print(f"{'Cấu hình':28s} | {'Direct':7s} | {'Bootstrap (Mean±Std [95% CI])':30s} | {'F1':6s} | {'K_avg':5s} | {'Prompt':7s} | {'Gate':5s} | {'Acc/100P':8s} | {'Acc/100T':8s} | {'Lat(ms)':7s}")
    print("-" * 115)
    for cfg, m in summary["metrics_all_configs"].items():
        boot_str = f"{m['bootstrap_acc_mean']:5.2f}% ± {m['bootstrap_acc_std']:4.2f}% [{m['bootstrap_acc_ci_low']:5.2f}%, {m['bootstrap_acc_ci_high']:5.2f}%]"
        print(
            f"{cfg:28s} | {m['direct_acc_pct']:6.2f}% | {boot_str:30s} | {m['direct_f1']:6.4f} | "
            f"{m['avg_chunks_all']:5.2f} | {m['avg_prompt_tokens']:7.1f} | {m['avg_gating_tokens']:5.1f} | "
            f"{m['acc_per_100_prompt_tokens']:8.2f} | {m['acc_per_100_total_tokens']:8.2f} | {m['avg_turn_latency_ms']:7.1f}"
        )

    print("\n--- PAIRED EXACT MCNEMAR: C9 VS TỪNG BASELINE (N = 1.782) ---")
    for label, mc in summary["mcnemar_c9_vs_baselines"].items():
        sig = "p < 0.001" if mc["p_exact"] < 0.001 else ("p < 0.01" if mc["p_exact"] < 0.01 else ("p < 0.05" if mc["p_exact"] < 0.05 else "p >= 0.05 (NS)"))
        print(
            f"  {label:12s} | ΔAcc = {mc['delta_acc_pct']:+6.2f}% ({mc['acc_a_pct']:.2f}% vs {mc['acc_b_pct']:.2f}%) | "
            f"b(C9 win)={mc['a_wins_b']:3d}, c(base win)={mc['b_wins_c']:3d} | "
            f"Exact p = {mc['p_exact']:.5f} ({sig}) | Edwards χ² = {mc['chi2_edwards']:.2f}"
        )

    print(f"\nSaved C9 logs   : {OUT_RESULTS_PATH}")
    print(f"Saved C9 summary: {OUT_SUMMARY_PATH}")
    print("=" * 115)


if __name__ == "__main__":
    main()
