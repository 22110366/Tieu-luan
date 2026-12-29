"""
Script: scratch/run_b2_cumulative_threshold.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Nhiệm vụ B2: Cumulative Threshold Truncation (Eq 3.9 TIGRAG áp lên cosine score) trên Dev 182 câu

Ràng buộc thực nghiệm (giữ nguyên 100% thiết lập B1 & B1.5, CHỈ đổi cơ chế cắt cuối):
- k_probe = 5 khóa cứng cho quyết định Gating Tầng 1/2 (Δs = s_1 - s_5 bất biến 100%).
- τ_low = 0.44, τ_high = 0.48, δ_margin = 0.02, top_k_semantic = 2.
- Pool depth cố định N = 20 (giống B1.5).
- Cơ chế cắt cuối thay thế Adaptive-k gap-based bằng Cumulative Threshold (Eq 3.9 TIGRAG, Dòng 37):
    α = min_m( Σ_{k=1..m} ρ(c_k, μ) / ρ_total ≥ th_ρ )
  với ρ(c_k, μ) = max(0.0, cosine_similarity(c_k, μ)), ρ_total = Σ_{k=1..N} ρ(c_k, μ).
- Quét th_ρ ∈ {0.5, 0.6, 0.7, 0.8, 0.9} (hỗ trợ --extra-thresholds để thêm mốc khớp token nếu cần).
- Generator: gemma2:9b (Ollama local, num_ctx=4096, num_predict=512, temperature=0.0).
- Arbitrator: gemini-3.5-flash-lite (Google Direct + 22/22 phán quyết Dev cache).
- Judge: gemini-3.5-flash-lite (temperature=0.0, ưu tiên proxy_shopaikey / google_direct fallback).
- Dữ liệu: CHỈ data/benchmark_dev_182_questions.json (conv-26, conv-30) + data/benchmark_dev_store.
  Tuyệt đối không chạm Test set. Seed = 42 cố định.
- Checkpoint nguyên tử mỗi 20 câu vào data/b2_cumulative_threshold_logs.jsonl.
- Tổng hợp tại data/b2_cumulative_threshold_summary.json.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import random
import re
import sys
import time
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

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
DEFAULT_THRESHOLDS = [0.5, 0.6, 0.7, 0.8, 0.9]

DEV_QUESTIONS_PATH = r"c:\ncTLCN\data\benchmark_dev_182_questions.json"
DEV_STORE_DIR = r"c:\ncTLCN\data\benchmark_dev_store"
SEMANTIC_STORE_DIR = r"c:\ncTLCN\data\benchmark_semantic_store"
OLD_DEV_DETAILS_PATH = r"c:\ncTLCN\data\dev_kmin_sweep_details.jsonl"
B1_LOGS_PATH = r"c:\ncTLCN\data\b1_pool_depth_sweep_logs.jsonl"
B1_5_LOGS_PATH = r"c:\ncTLCN\data\b1_5_kmin_floor_sweep_logs.jsonl"

OUT_LOG_PATH = r"c:\ncTLCN\data\b2_cumulative_threshold_logs.jsonl"
OUT_SUMMARY_PATH = r"c:\ncTLCN\data\b2_cumulative_threshold_summary.json"

SYSTEM_PROMPT_EN = (
    "You are an AI assistant with access to conversational long-term memory. "
    "Answer the user's question accurately and concisely based on the provided context. "
    "Always respond strictly in English. "
    "If the context does not contain the answer, or if the question has a false premise, "
    "state clearly that it is not mentioned."
)


class CachedArbitratorClient(ArbitratorLLMClient):
    """Cache phán quyết Tầng 2 đã thẩm định trên Dev (k_probe=5) để bảo đảm bất biến 100%."""

    def __init__(self, cache_map: Dict[str, str], fallback: ArbitratorLLMClient) -> None:
        self.cache_map = cache_map
        self.fallback = fallback
        self.cache_hits = 0
        self.live_calls = 0

    def evaluate(self, prompt: str) -> Tuple[str, int, int, float]:
        for q_text, decision in self.cache_map.items():
            if f'"{q_text}"' in prompt or q_text in prompt:
                self.cache_hits += 1
                return decision, max(1, len(prompt) // 4), 1, 0.0
        self.live_calls += 1
        decision, t_in, t_out, lat_ms = self.fallback.evaluate(prompt)
        m = re.search(r'Câu hỏi:\s*"(.+)"', prompt)
        if m:
            self.cache_map[m.group(1)] = "YES" if "YES" in decision.upper() else "NO"
        return decision, t_in, t_out, lat_ms


def truncate_to_budget(text_blocks: List[str], max_tokens: int = MAX_PROMPT_BUDGET_TOKENS) -> str:
    joined = "\n\n".join(b for b in text_blocks if b.strip())
    approx_tokens = len(joined) // 4
    if approx_tokens <= max_tokens:
        return joined
    max_chars = max_tokens * 4
    return joined[-max_chars:]


def truncate_cumulative_threshold(
    episodes: List[RetrievedEpisode],
    th_rho: float,
) -> Tuple[int, float, List[RetrievedEpisode]]:
    """
    Cơ chế cắt Cumulative Threshold theo Eq (3.9) TIGRAG (arXiv:2606.30093v1, Dòng 37),
    áp trực tiếp lên cosine similarity của Episodic Store:
        α = min_m ( Σ_{k=1..m} ρ(c_k, μ) / ρ_total ≥ th_ρ )
    với ρ(c_k, μ) = max(0.0, similarity).
    Trả về: (k_final, achieved_mass_ratio, selected_episodes).
    """
    if not episodes:
        return 0, 0.0, []

    scores = [max(0.0, float(ep.similarity)) for ep in episodes]
    rho_total = sum(scores)
    if rho_total <= 0.0:
        return 1, 0.0, list(episodes[:1])

    cum = 0.0
    for idx, sc in enumerate(scores, 1):
        cum += sc
        ratio = cum / rho_total
        if ratio >= th_rho - 1e-12:
            return idx, ratio, list(episodes[:idx])

    return len(episodes), 1.0, list(episodes)


def build_judge_clients() -> List[Tuple[str, Any]]:
    clients: List[Tuple[str, Any]] = []
    try:
        proxy_client = GeminiProxyJudgeClient(model="gemini-3.5-flash-lite", timeout_sec=35.0, max_retries=4)
        clients.append(("proxy_shopaikey", proxy_client))
    except Exception:
        pass
    try:
        direct_client = GeminiJudgeClient(model="gemini-3.5-flash-lite", timeout_sec=30.0, max_retries=4)
        if direct_client.api_keys:
            clients.append(("google_direct", direct_client))
    except Exception:
        pass
    return clients


def evaluate_judge_safe(
    judge_clients: List[Tuple[str, Any]],
    question: str,
    ground_truth: str,
    prediction: str,
    max_retries: int = 3,
) -> Tuple[bool, str, float, str]:
    last_err = None
    for source_name, client in judge_clients:
        for attempt in range(1, max_retries + 1):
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
                    return True, "YES", lat_ms, source_name
                if has_no and not has_yes:
                    return False, "NO", lat_ms, source_name
                time.sleep(1.0)
            except Exception as e:
                last_err = f"{source_name} attempt {attempt}: {e}"
                time.sleep(1.5)
    raise RuntimeError(f"Tất cả Judge clients đều thất bại (có thể hết quota): {last_err}")


def load_dev_t2_cache() -> Dict[str, str]:
    t2_cache: Dict[str, str] = {}
    if os.path.exists(OLD_DEV_DETAILS_PATH):
        with open(OLD_DEV_DETAILS_PATH, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                if r.get("k_min") == 1 and r.get("tier_used") == 2:
                    dec = "YES" if r.get("gating_decision") == "RETRIEVE" else "NO"
                    t2_cache[r["query"]] = dec
    return t2_cache


def load_jsonl(path: str) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    records.append(json.loads(line))
    return records


def save_logs_atomic(path: str, records: List[Dict[str, Any]]) -> None:
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp_path, path)


def run_dry_diagnostic(
    dev_questions: List[Dict[str, Any]],
    episodic_store: EpisodicStoreManager,
    t2_cache: Dict[str, str],
) -> None:
    print("=" * 95)
    print("B2 DRY-RUN DIAGNOSTIC (0 LLM CALL) — PHÂN BỐ k_final THEO th_ρ TRÊN N=20 (DEV 182 CÂU)")
    print("=" * 95)
    test_ths = [0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.60, 0.70, 0.80, 0.90]
    k_by_th: Dict[float, List[int]] = {t: [] for t in test_ths}
    neg_score_count = 0
    min_score = 1.0
    ret_count = 0

    for q in dev_questions:
        query = q["question"]
        sid = q["sample_id"]
        scope = {"sample_id": sid}
        probe5 = episodic_store.retrieve_episodic(query, top_k=5, filter_dict=scope)
        s1 = float(probe5[0].similarity) if probe5 else 0.0
        s5 = float(probe5[-1].similarity) if probe5 else 0.0
        ds = s1 - s5
        if s1 >= 0.48 and ds >= 0.02:
            will_ret = True
        elif s1 <= 0.44:
            will_ret = False
        else:
            will_ret = (t2_cache.get(query, "YES") == "YES")

        if not will_ret:
            for t in test_ths:
                k_by_th[t].append(0)
            continue

        ret_count += 1
        pool20 = episodic_store.retrieve_episodic(query, top_k=POOL_N, filter_dict=scope)
        for ep in pool20:
            sc = float(ep.similarity)
            if sc < min_score:
                min_score = sc
            if sc <= 0.0:
                neg_score_count += 1
        for t in test_ths:
            kf, _, _ = truncate_cumulative_threshold(pool20, t)
            k_by_th[t].append(kf)

    print(f"[*] RETRIEVE count: {ret_count}/182 | Min cosine score in pool-20: {min_score:.6f} | <=0 count: {neg_score_count}")
    print(f"{'th_ρ':>6s} | {'Avg k_fin (All)':>15s} | {'Avg k_fin (RET)':>15s} | {'Min..Max (RET)':>15s} | {'Std (RET)':>10s} | {'Dist (top 5)':s}")
    print("-" * 95)
    for t in test_ths:
        ks_all = k_by_th[t]
        ks_ret = [k for k in ks_all if k > 0]
        mean_all = sum(ks_all) / len(ks_all)
        mean_ret = sum(ks_ret) / len(ks_ret)
        var_ret = sum((k - mean_ret) ** 2 for k in ks_ret) / len(ks_ret)
        std_ret = var_ret ** 0.5
        dist = Counter(ks_ret).most_common(5)
        print(f"{t:6.2f} | {mean_all:15.3f} | {mean_ret:15.3f} | {min(ks_ret):6d}..{max(ks_ret):<7d} | {std_ret:10.3f} | {dist}")
    print("=" * 95)
    print("Mốc đối chiếu B1.5: K_min*=6 -> Avg k_fin (All) = 5.610 (~465 tok); K_min=9 -> 8.126 (~630 tok); K_min=10 -> 8.984 (~684 tok)")


def summarize_run(records: List[Dict[str, Any]], config_key: str) -> Dict[str, Any]:
    total = len(records)
    correct = sum(1 for r in records if r["is_correct"])
    cat_stats: Dict[str, Dict[str, Any]] = {}
    for c in (1, 2, 3, 4, 5):
        sub = [r for r in records if r["category"] == c]
        sub_cor = sum(1 for r in sub if r["is_correct"])
        cat_stats[f"cat_{c}"] = {
            "correct": sub_cor,
            "total": len(sub),
            "accuracy_pct": round((sub_cor / len(sub) * 100.0) if sub else 0.0, 2),
        }

    ret_recs = [r for r in records if r["gate_decision"] == "RETRIEVE"]
    k_final_all = [r["k_final"] for r in records]
    k_final_ret = [r["k_final"] for r in ret_recs]
    mean_ret = sum(k_final_ret) / max(1, len(k_final_ret))
    std_ret = (sum((k - mean_ret) ** 2 for k in k_final_ret) / max(1, len(k_final_ret))) ** 0.5

    avg_prompt_tok = sum(r["tokens_prompt_generator"] for r in records) / total
    avg_comp_tok = sum(r["tokens_completion_generator"] for r in records) / total
    avg_gate_in = sum(r["tokens_gating_in"] for r in records) / total
    avg_gate_out = sum(r["tokens_gating_out"] for r in records) / total
    avg_total_tok = sum(r["tokens_total"] for r in records) / total
    avg_probe_ms = sum(r["latency_probe_ms"] for r in records) / total
    avg_gen_ms = sum(r["latency_generation_ms"] for r in records) / total
    avg_total_ms = sum(r["latency_total_ms"] for r in records) / total
    avg_f1 = sum(r["token_f1"] for r in records) / total

    return {
        "config_key": config_key,
        "agent_config": records[0]["agent_config"],
        "pool_depth_N": records[0]["pool_depth_N"],
        "k_probe_locked": records[0]["k_probe_locked"],
        "th_rho": records[0]["th_rho"],
        "seed": SEED,
        "total_questions": total,
        "correct_questions": correct,
        "overall_accuracy_pct": round(correct / total * 100.0, 2),
        "avg_token_f1": round(avg_f1, 4),
        "retrieve_count": len(ret_recs),
        "skip_count": total - len(ret_recs),
        "avg_k_final_on_retrieve": round(mean_ret, 3),
        "std_k_final_on_retrieve": round(std_ret, 3),
        "min_k_final_on_retrieve": min(k_final_ret) if k_final_ret else 0,
        "max_k_final_on_retrieve": max(k_final_ret) if k_final_ret else 0,
        "avg_k_final_all_questions": round(sum(k_final_all) / total, 3),
        "k_final_distribution_on_retrieve": {str(k): v for k, v in sorted(Counter(k_final_ret).items())},
        "avg_tokens_gating_in": round(avg_gate_in, 2),
        "avg_tokens_gating_out": round(avg_gate_out, 2),
        "avg_tokens_prompt_generator": round(avg_prompt_tok, 2),
        "avg_tokens_completion_generator": round(avg_comp_tok, 2),
        "avg_tokens_total": round(avg_total_tok, 2),
        "avg_latency_probe_ms": round(avg_probe_ms, 2),
        "avg_latency_generation_ms": round(avg_gen_ms, 2),
        "avg_latency_total_ms": round(avg_total_ms, 2),
        "acc_per_100_prompt_tokens": round((correct / total * 100.0) / (avg_prompt_tok / 100.0), 3),
        "acc_per_100_total_tokens": round((correct / total * 100.0) / (avg_total_tok / 100.0), 3),
        "zone_distribution": dict(Counter(r["zone"] for r in records)),
        "decision_distribution": dict(Counter(r["gate_decision"] for r in records)),
        "target_store_distribution": dict(Counter(r["target_store"] for r in records)),
        "judge_source_distribution": dict(Counter(r["judge_source"] for r in records)),
        "category_accuracy": cat_stats,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="B2: Cumulative Threshold Truncation trên Dev 182 câu.")
    parser.add_argument("--dry-run", action="store_true", help="Kiểm tra phân bố k_final theo th_ρ (0 LLM call).")
    parser.add_argument(
        "--thresholds",
        type=str,
        default="0.5,0.6,0.7,0.8,0.9",
        help="Danh sách th_ρ phân tách bằng dấu phẩy (mặc định: 0.5,0.6,0.7,0.8,0.9).",
    )
    args = parser.parse_args()

    thresholds = [round(float(x.strip()), 4) for x in args.thresholds.split(",") if x.strip()]
    random.seed(SEED)

    # 1. Nạp tập Dev 182 câu
    with open(DEV_QUESTIONS_PATH, "r", encoding="utf-8") as f:
        dev_questions = json.load(f)
    sample_ids = sorted({q["sample_id"] for q in dev_questions})
    assert set(sample_ids) == {"conv-26", "conv-30"}, f"VI PHẠM TẬP DỮ LIỆU: {sample_ids}!"
    assert len(dev_questions) == 182, f"Số câu Dev kỳ vọng 182, thực tế {len(dev_questions)}"

    # 2. Khởi tạo Embedder & Stores
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    episodic_store = EpisodicStoreManager(
        persist_directory=DEV_STORE_DIR,
        collection_name="dev_episodic_traces",
        backend="chroma",
        embedding_provider=embedder,
    )
    semantic_cfg = SemanticMemoryConfig(persist_directory=SEMANTIC_STORE_DIR)
    semantic_store = SemanticStoreManager(config=semantic_cfg, embedding_provider=embedder)

    t2_cache = load_dev_t2_cache()
    print(f"[*] Dev Store traces: {episodic_store.count()} | Dev questions: {len(dev_questions)} ({sample_ids})")
    print(f"[*] Tầng 2 Dev cache: {len(t2_cache)} | Pool N={POOL_N} | th_ρ={thresholds} | Seed={SEED}")

    if args.dry_run:
        run_dry_diagnostic(dev_questions, episodic_store, t2_cache)
        return

    # 3. Khởi tạo Generator, Arbitrator, Judge
    generator_client = OllamaGeneratorClient(
        model="gemma2:9b",
        default_num_ctx=4096,
        num_gpu=999,
        timeout_sec=120.0,
    )
    raw_arbitrator = GeminiArbitratorClient(model_name="gemini-3.5-flash-lite")
    assert raw_arbitrator.base_url == "https://generativelanguage.googleapis.com", (
        f"VI PHẠM: Arbitrator base_url={raw_arbitrator.base_url}"
    )
    arbitrator_client = CachedArbitratorClient(cache_map=t2_cache, fallback=raw_arbitrator)

    judge_clients = build_judge_clients()
    if not judge_clients:
        raise RuntimeError("Không có Judge client nào khả dụng.")
    print(f"[*] Generator: {generator_client.model} (num_ctx=4096, T=0.0)")
    print(f"[*] Judge clients: {[n for n, _ in judge_clients]}")

    # 4. Nạp cache Generator (chỉ num_ctx=4096 từ B1, B1.5, B2) & Judge (ưu tiên mới nhất)
    gen_cache_4096: Dict[Tuple[str, str], Tuple[str, int, int, float]] = {}
    judge_cache: Dict[Tuple[str, str], Tuple[bool, str, str]] = {}

    if os.path.exists(OLD_DEV_DETAILS_PATH):
        for r in load_jsonl(OLD_DEV_DETAILS_PATH):
            if r.get("judge_decision") in ("YES", "NO"):
                judge_cache[(r["uid"], r["prediction"].strip())] = (
                    bool(r["is_correct"]),
                    r["judge_decision"],
                    "cached_dev_kmin_sweep",
                )

    for prev_path, tag in ((B1_LOGS_PATH, "b1"), (B1_5_LOGS_PATH, "b1_5")):
        if os.path.exists(prev_path):
            for r in load_jsonl(prev_path):
                if r.get("generator_num_ctx") == 4096:
                    gen_cache_4096[(r["uid"], r["context_sha256"])] = (
                        r["prediction"],
                        r["tokens_prompt_generator"],
                        r["tokens_completion_generator"],
                        r["latency_generation_ms"],
                    )
                if r.get("judge_decision") in ("YES", "NO"):
                    src = str(r["judge_source"])
                    judge_cache[(r["uid"], r["prediction"].strip())] = (
                        bool(r["is_correct"]),
                        r["judge_decision"],
                        src if src.startswith("cached_") else f"cached_{tag}_{src}",
                    )

    all_records = load_jsonl(OUT_LOG_PATH)
    completed_keys = {(r["config_key"], r["uid"]) for r in all_records}
    for r in all_records:
        gen_cache_4096[(r["uid"], r["context_sha256"])] = (
            r["prediction"],
            r["tokens_prompt_generator"],
            r["tokens_completion_generator"],
            r["latency_generation_ms"],
        )
        if r.get("judge_decision") in ("YES", "NO"):
            judge_cache[(r["uid"], r["prediction"].strip())] = (
                bool(r["is_correct"]),
                r["judge_decision"],
                r["judge_source"],
            )

    print(
        f"[*] Existing B2 records: {len(all_records)} | "
        f"Gen4096 exact-ctx cache: {len(gen_cache_4096)} | Judge exact-pred cache: {len(judge_cache)}"
    )

    # 5. Danh sách cấu hình chạy: mỗi th_ρ × {C5, C6}
    run_specs: List[Tuple[str, str, LowZoneVariant, float]] = []
    for th in thresholds:
        th_tag = f"{int(round(th * 100)):02d}"
        run_specs.append((f"C5_N20_Th{th_tag}", "C5_PROPOSED_V1_STRICT", LowZoneVariant.V1_STRICT_SKIP, th))
        run_specs.append((f"C6_N20_Th{th_tag}", "C6_PROPOSED_V2_MACRO", LowZoneVariant.V2_MACRO_ROUTING, th))

    def save_summary(halted_reason: Optional[str] = None) -> Dict[str, Any]:
        by_key: Dict[str, Dict[str, Dict[str, Any]]] = {}
        for r in all_records:
            by_key.setdefault(r["config_key"], {})[r["uid"]] = r

        diffs_map: Dict[str, int] = {}
        completed_ths: List[float] = []
        for th in thresholds:
            th_tag = f"{int(round(th * 100)):02d}"
            k5, k6 = f"C5_N20_Th{th_tag}", f"C6_N20_Th{th_tag}"
            if len(by_key.get(k5, {})) == 182 and len(by_key.get(k6, {})) == 182:
                completed_ths.append(th)
                diffs = [
                    uid for uid in by_key[k5]
                    if (
                        by_key[k5][uid]["gate_decision"] != by_key[k6][uid]["gate_decision"]
                        or by_key[k5][uid]["target_store"] != by_key[k6][uid]["target_store"]
                        or by_key[k5][uid]["context_sha256"] != by_key[k6][uid]["context_sha256"]
                    )
                ]
                diffs_map[f"N20_Th{th_tag}"] = len(diffs)

        payload: Dict[str, Any] = {
            "experiment": "B2_CUMULATIVE_THRESHOLD",
            "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "seed": SEED,
            "dataset": DEV_QUESTIONS_PATH,
            "dataset_size": len(dev_questions),
            "sample_ids": sample_ids,
            "pool_depth_N": POOL_N,
            "thresholds_requested": thresholds,
            "thresholds_completed": completed_ths,
            "halted_reason": halted_reason,
            "notes": {
                "k_probe_locked": 5,
                "delta_s_formula": "s_1 - s_5 (invariant)",
                "truncation_formula": "Eq (3.9) TIGRAG on cosine: alpha = min_m(sum(rho_1..m)/rho_total >= th_rho)",
                "top_k_semantic": 2,
                "generator": "gemma2:9b (Ollama local, num_ctx=4096, temperature=0.0, num_predict=512)",
                "arbitrator": "gemini-3.5-flash-lite (Google Direct + Dev cache)",
                "judge": "gemini-3.5-flash-lite (temperature=0.0)",
                "core_code_unmodified": True,
            },
            "c5_vs_c6_branch_diff_counts": diffs_map,
            "runs": {},
        }
        # Bao gồm toàn bộ config_key đã hoàn tất 182/182 trong all_records (kể cả từ đợt chạy trước)
        seen_keys: List[str] = []
        for r in all_records:
            if r["config_key"] not in seen_keys:
                seen_keys.append(r["config_key"])
        for ck in seen_keys:
            sub = [r for r in all_records if r["config_key"] == ck]
            if len(sub) == len(dev_questions):
                payload["runs"][ck] = summarize_run(sub, ck)

        with open(OUT_SUMMARY_PATH, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return payload

    halted_err: Optional[str] = None
    total_live_gen = 0
    total_live_judge = 0

    for config_key, agent_cfg_name, variant, th_rho in run_specs:
        existing_for_cfg = sum(1 for r in all_records if r["config_key"] == config_key)
        if existing_for_cfg == len(dev_questions):
            print(f"[SKIP] {config_key} đã hoàn tất 182/182 câu trước đó.")
            continue

        print("\n" + "=" * 95)
        print(f"BẮT ĐẦU: {config_key} | Mode={agent_cfg_name} | k_probe=5 (LOCKED) | N={POOL_N} | th_ρ={th_rho}")
        print("=" * 95)

        gating_cfg = RetrievalGatingConfig(
            tau_low=0.44,
            tau_high=0.48,
            delta_margin=0.02,
            k_probe=5,
            min_k=1,
            variant=variant,
            enable_logging=False,
        )
        gating_engine = RetrievalGatingEngine(
            episodic_store=episodic_store,
            config=gating_cfg,
            arbitrator_client=arbitrator_client,
        )

        t_run_start = time.time()
        new_in_run = 0
        run_live_gen = 0
        run_live_judge = 0

        try:
            for idx, q_item in enumerate(dev_questions, 1):
                uid = q_item["uid"]
                if (config_key, uid) in completed_keys:
                    continue

                query = q_item["question"]
                gold = str(q_item["ground_truth"])
                cat = int(q_item["category"])
                sid = q_item["sample_id"]
                turn_id = int(q_item.get("turn_id", idx))
                scope_filter = {"sample_id": sid}

                # 1. Gating Tầng 1/2 với k_probe=5 khóa cứng
                gating_res = gating_engine.evaluate(
                    query=query,
                    filter_dict=scope_filter,
                    apply_adaptive_truncation=False,
                )

                # 2. Hậu-RETRIEVE: pool N=20 -> Cumulative Threshold (Eq 3.9 TIGRAG)
                scores_N: List[float] = []
                selected_eps: List[RetrievedEpisode] = []
                semantic_gists: List[Any] = []
                k_final = 0
                achieved_mass = 0.0
                pool_retrieve_ms = 0.0

                if gating_res.decision == GateDecision.RETRIEVE:
                    if gating_res.target_store in (TargetMemoryStore.EPISODIC, TargetMemoryStore.BOTH):
                        t_pool_0 = time.perf_counter()
                        pool_eps = episodic_store.retrieve_episodic(
                            query=query,
                            top_k=POOL_N,
                            filter_dict=scope_filter,
                        )
                        pool_retrieve_ms = (time.perf_counter() - t_pool_0) * 1000.0
                        scores_N = [round(float(ep.similarity), 6) for ep in pool_eps]
                        k_final, achieved_mass, selected_eps = truncate_cumulative_threshold(
                            pool_eps, th_rho=th_rho
                        )

                    if gating_res.target_store in (TargetMemoryStore.SEMANTIC, TargetMemoryStore.BOTH):
                        scored_gists = semantic_store.retrieve_semantic(
                            query=query,
                            top_k=2,
                            session_id=sid,
                            update_hebbian=False,
                        )
                        semantic_gists = [g for g, _ in scored_gists]

                latency_probe_ms = gating_res.latency_total_ms + pool_retrieve_ms

                # 3. Ghép ngữ cảnh chuẩn DualMemoryAgent (English eval_mode)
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
                ctx_sha = hashlib.sha256(bounded_context.encode("utf-8")).hexdigest()[:16]

                # 4. Sinh câu trả lời qua gemma2:9b (num_ctx=4096, T=0.0)
                g_key = (uid, ctx_sha)
                if g_key in gen_cache_4096:
                    pred, tok_p, tok_c, lat_gen_ms = gen_cache_4096[g_key]
                    gen_cache_hit = True
                else:
                    pred, tok_p, tok_c, lat_gen_ms = generator_client.generate_response(
                        system_prompt=SYSTEM_PROMPT_EN,
                        user_prompt=user_prompt,
                        max_tokens=512,
                        temperature=0.0,
                    )
                    gen_cache_4096[g_key] = (pred, tok_p, tok_c, lat_gen_ms)
                    gen_cache_hit = False
                    run_live_gen += 1
                    total_live_gen += 1

                latency_total_ms = latency_probe_ms + lat_gen_ms
                tok_total = gating_res.probe_tokens_in + gating_res.probe_tokens_out + tok_p + tok_c
                token_f1 = compute_token_f1(pred, gold)

                # 5. Chấm Judge
                j_key = (uid, pred.strip())
                if j_key in judge_cache:
                    is_correct, verdict, j_source = judge_cache[j_key]
                    lat_judge_ms = 0.0
                else:
                    time.sleep(0.25)
                    is_correct, verdict, lat_judge_ms, j_source = evaluate_judge_safe(
                        judge_clients=judge_clients,
                        question=query,
                        ground_truth=gold,
                        prediction=pred,
                    )
                    judge_cache[j_key] = (is_correct, verdict, j_source)
                    run_live_judge += 1
                    total_live_judge += 1

                record = {
                    "experiment": "B2_CUMULATIVE_THRESHOLD",
                    "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "seed": SEED,
                    "config_key": config_key,
                    "agent_config": agent_cfg_name,
                    "pool_depth_N": POOL_N,
                    "k_probe_locked": 5,
                    "th_rho": th_rho,
                    "achieved_score_mass": round(achieved_mass, 6),
                    "top_k_semantic": 2,
                    "generator_model": "gemma2:9b",
                    "generator_num_ctx": 4096,
                    "generator_temperature": 0.0,
                    "uid": uid,
                    "sample_id": sid,
                    "turn_id": turn_id,
                    "category": cat,
                    "query": query,
                    "ground_truth": gold,
                    "prediction": pred,
                    "s_1": round(float(gating_res.s_1), 6),
                    "delta_s_probe5": round(float(gating_res.delta_s), 6),
                    "scores_pool_N": scores_N,
                    "zone": gating_res.zone.value,
                    "tier_used": gating_res.tier_used,
                    "gate_decision": gating_res.decision.value,
                    "target_store": gating_res.target_store.value,
                    "k_final": k_final,
                    "semantic_gists_count": len(semantic_gists),
                    "selected_trace_ids": [ep.trace_id for ep in selected_eps],
                    "context_sha256": ctx_sha,
                    "gen_cache_hit_4096": gen_cache_hit,
                    "tokens_gating_in": gating_res.probe_tokens_in,
                    "tokens_gating_out": gating_res.probe_tokens_out,
                    "tokens_prompt_generator": tok_p,
                    "tokens_completion_generator": tok_c,
                    "tokens_total": tok_total,
                    "latency_probe_ms": round(latency_probe_ms, 2),
                    "latency_generation_ms": round(lat_gen_ms, 2),
                    "latency_total_ms": round(latency_total_ms, 2),
                    "latency_judge_ms": round(lat_judge_ms, 2),
                    "token_f1": round(token_f1, 4),
                    "judge_decision": verdict,
                    "judge_source": j_source,
                    "is_correct": is_correct,
                }

                all_records.append(record)
                completed_keys.add((config_key, uid))
                new_in_run += 1

                if new_in_run % 20 == 0 or idx == len(dev_questions):
                    save_logs_atomic(OUT_LOG_PATH, all_records)
                    sub = [r for r in all_records if r["config_key"] == config_key]
                    acc_now = sum(1 for r in sub if r["is_correct"]) / len(sub) * 100.0
                    avg_k_now = sum(r["k_final"] for r in sub) / len(sub)
                    print(
                        f"  [{config_key}] {len(sub):3d}/182 | Acc: {acc_now:5.2f}% | "
                        f"Avg_k: {avg_k_now:.2f} | GenLive: {run_live_gen:3d} | JudgeLive: {run_live_judge:3d}",
                        flush=True,
                    )

            save_logs_atomic(OUT_LOG_PATH, all_records)
            elapsed_min = (time.time() - t_run_start) / 60.0
            sub_recs = [r for r in all_records if r["config_key"] == config_key]
            summ = summarize_run(sub_recs, config_key)
            print(
                f"[DONE {config_key}] Acc={summ['overall_accuracy_pct']}% ({summ['correct_questions']}/182) | "
                f"Cat1={summ['category_accuracy']['cat_1']['accuracy_pct']}% | "
                f"Cat2={summ['category_accuracy']['cat_2']['accuracy_pct']}% | "
                f"Cat4={summ['category_accuracy']['cat_4']['accuracy_pct']}% | "
                f"Cat5={summ['category_accuracy']['cat_5']['accuracy_pct']}% | "
                f"Avg_k(All)={summ['avg_k_final_all_questions']} | "
                f"PromptTok={summ['avg_tokens_prompt_generator']} | "
                f"GenLive={run_live_gen}, JudgeLive={run_live_judge} | Time={elapsed_min:.2f}m"
            )
            save_summary(halted_reason=None)

        except Exception as e:
            save_logs_atomic(OUT_LOG_PATH, all_records)
            halted_err = f"Dừng sớm tại {config_key} do lỗi API/Quota: {e}"
            print(f"\n[CẢNH BÁO DỪNG SỚM] {halted_err}\n", flush=True)
            save_summary(halted_reason=halted_err)
            break

    summary_payload = save_summary(halted_reason=halted_err)

    print("\n" + "=" * 118)
    print("TỔNG KẾT B2 — CUMULATIVE THRESHOLD (EQ 3.9 TIGRAG) TRÊN N=20, DEV 182 CÂU (k_probe=5 LOCKED)")
    print("=" * 118)
    print(f"{'Config':15s} | {'Acc Tổng':14s} | {'Cat1':12s} | {'Cat2':12s} | {'Cat4':12s} | {'Cat5':12s} | {'Avg k_fin':9s} | {'Tok(In/Out)':11s} | {'Acc/100Tok':10s}")
    print("-" * 118)
    for k, s in summary_payload["runs"].items():
        c = s["category_accuracy"]
        print(
            f"{k:15s} | "
            f"{s['overall_accuracy_pct']:5.2f}% ({s['correct_questions']:3d}/182) | "
            f"{c['cat_1']['accuracy_pct']:5.2f}% ({c['cat_1']['correct']:2d}/{c['cat_1']['total']:2d}) | "
            f"{c['cat_2']['accuracy_pct']:5.2f}% ({c['cat_2']['correct']:2d}/{c['cat_2']['total']:2d}) | "
            f"{c['cat_4']['accuracy_pct']:5.2f}% ({c['cat_4']['correct']:2d}/{c['cat_4']['total']:2d}) | "
            f"{c['cat_5']['accuracy_pct']:5.2f}% ({c['cat_5']['correct']:2d}/{c['cat_5']['total']:2d}) | "
            f"{s['avg_k_final_all_questions']:9.3f} | "
            f"{s['avg_tokens_prompt_generator']:5.1f}/{s['avg_tokens_completion_generator']:4.1f} | "
            f"{s['acc_per_100_prompt_tokens']:10.3f}"
        )
    print("-" * 118)
    print(f"Completed th_ρ  : {summary_payload['thresholds_completed']} | Halted: {halted_err}")
    print(f"C5 vs C6 diffs  : {summary_payload['c5_vs_c6_branch_diff_counts']}")
    print(f"Total live calls: Gen={total_live_gen}, Judge={total_live_judge}")
    print(f"Saved logs      : {OUT_LOG_PATH}")
    print(f"Saved summary   : {OUT_SUMMARY_PATH}")
    print("=" * 118)


if __name__ == "__main__":
    main()
