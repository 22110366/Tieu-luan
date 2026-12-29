"""
Script: scratch/run_phase1a_single_pass_c5_c6.py
Nhiệm vụ 1A: Chạy lại C5 và C6 (Single-Pass Adaptive-k, K_min=3, N=5) sau khi fix lỗi
Double-Truncation trong dual_memory_agent.py, trên cả:
  - Cut 1 (LoCoMo + LongMemEval, N = 1.782) -> data/stage_c_cut1_c5_c6_single_pass_results.jsonl
  - Cut 2 OOD (LongMemEval Factual, N = 400) -> data/stage_c_cut2_c5_c6_single_pass_results.jsonl

Nguyên tắc bảo toàn & tối ưu:
- KHÔNG ghi đè bất kỳ file archive/log cũ nào (stage_c_run2_results.jsonl, stage_c_cut2_results.jsonl).
- Tái sử dụng 100% cache Tầng 1/Tầng 2 và kết quả cũ cho các turn có danh sách đoạn nhớ KHÔNG đổi
  (SKIP hoặc k_single_pass == k_old == 3).
- CHỈ chạy lại gemma2:9b (num_ctx=2048, T=0.0, khớp 100% với C2-C6 gốc) và LLM Judge
  (gemini-3.5-flash-lite, kiểm tra exact-prediction cache trước rồi mới gọi live) cho đúng tập
  turn có k thay đổi (k=4 hoặc k=5 sau khi bỏ cắt lần 2).
- Chạy đầy đủ kiểm định thống kê Cluster Bootstrap (B=1.000, seed=42) + Paired Exact McNemar
  so sánh C5/C6 Single-Pass mới với C1, C2, C3, C4, C9 và chính C5/C6 Double-Truncation cũ.
"""

from __future__ import annotations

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
    SentenceTransformerEmbeddingProvider,
)
from semantic_memory import SemanticMemoryConfig, SemanticStoreManager
from retrieval_gating import (
    ArbitratorLLMClient,
    truncate_adaptive_k,
)
from dual_memory_agent import (
    AgentMode,
    DualMemoryAgent,
    DualMemoryAgentConfig,
    OllamaGeneratorClient,
)
from qa_evaluator import (
    GeminiJudgeClient,
    GeminiProxyJudgeClient,
    compute_token_f1,
)

SEED = 42

CUT1_Q_PATH = r"c:\ncTLCN\data\stage_c_cut1_questions.json"
CUT1_RUN1_PATH = r"c:\ncTLCN\data\stage_c_run1_results.jsonl"
CUT1_RUN2_PATH = r"c:\ncTLCN\data\stage_c_run2_results.jsonl"
CUT1_C9_PATH = r"c:\ncTLCN\data\stage_c_c9_cut1_results.jsonl"
CUT1_OUT_JSONL = r"c:\ncTLCN\data\stage_c_cut1_c5_c6_single_pass_results.jsonl"
CUT1_OUT_SUMMARY = r"c:\ncTLCN\data\stage_c_cut1_single_pass_summary.json"

CUT2_Q_PATH = r"c:\ncTLCN\data\stage_c_cut2_questions.json"
CUT2_OLD_PATH = r"c:\ncTLCN\data\stage_c_cut2_results.jsonl"
CUT2_OUT_JSONL = r"c:\ncTLCN\data\stage_c_cut2_c5_c6_single_pass_results.jsonl"
CUT2_OUT_SUMMARY = r"c:\ncTLCN\data\stage_c_cut2_single_pass_summary.json"


def load_jsonl(path: str) -> List[Dict[str, Any]]:
    out = []
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    out.append(json.loads(line))
    return out


def save_jsonl_atomic(path: str, records: List[Dict[str, Any]]) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def check_vietnamese(text: str) -> bool:
    vn = "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
    return any(c in vn for c in text.lower())


class FixedDecisionArbitrator(ArbitratorLLMClient):
    """Tái sử dụng chính xác phán quyết Tầng 2 đã thẩm định từ log gốc để giữ bất biến Gating 100%."""

    def __init__(self) -> None:
        self.decision_str: str = "YES"
        self.cached_tokens_in: int = 345

    def set_decision(self, gating_decision: str, gating_tokens: int) -> None:
        self.decision_str = "YES" if gating_decision == "RETRIEVE" else "NO"
        self.cached_tokens_in = int(gating_tokens) if gating_tokens else 345

    def evaluate(self, prompt: str) -> Tuple[str, int, int, float]:
        return self.decision_str, self.cached_tokens_in, 1, 15.0


class ResilientCombinedJudgePool:
    """Pool Judge Google Direct + Proxy Shopaikey (3:1 + Circuit-Breaker), không bao giờ trả UNKNOWN."""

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
            raise RuntimeError("Không có Judge client nào khả dụng!")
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
        for _ in range(max_retries):
            for src, client in order:
                self.stats[src]["calls"] += 1
                try:
                    _, raw_text, lat_ms = client.judge(question=question, ground_truth=ground_truth, prediction=prediction)
                    cleaned = raw_text.strip().upper()
                    has_yes = bool(re.search(r"\bYES\b|\[YES\]", cleaned))
                    has_no = bool(re.search(r"\bNO\b|\[NO\]", cleaned))
                    if has_yes and not has_no:
                        self.stats[src]["success"] += 1
                        if src == "google_direct":
                            self.google_consec_fails = 0
                        return True, "YES", lat_ms, src
                    if has_no and not has_yes:
                        self.stats[src]["success"] += 1
                        if src == "google_direct":
                            self.google_consec_fails = 0
                        return False, "NO", lat_ms, src
                    self.stats[src]["errors"] += 1
                    last_err = f"{src} ambiguous: {cleaned[:50]}"
                    time.sleep(1.0)
                except Exception as e:
                    self.stats[src]["errors"] += 1
                    last_err = f"{src}: {e}"
                    if src == "google_direct":
                        self.google_consec_fails += 1
                        if self.google_consec_fails >= 3:
                            self.google_cooldown_until = time.time() + 180.0
                    time.sleep(1.2)
        raise RuntimeError(f"Judge pool failed: {last_err}")


def get_google_keys() -> List[str]:
    keys = []
    for kname in [f"GEMINI_API_KEY_{i}" for i in range(1, 15)] + ["GEMINI_API_KEY", "GEMINI_ARBITRATOR_API_KEY"]:
        val = os.getenv(kname, "").strip()
        if val and val not in keys:
            keys.append(val)
    return keys


def build_exact_judge_cache(paths: List[str]) -> Dict[Tuple[str, str], Tuple[bool, str, str]]:
    cache: Dict[Tuple[str, str], Tuple[bool, str, str]] = {}
    for p in paths:
        for r in load_jsonl(p):
            uid = r.get("uid")
            pred = r.get("prediction")
            jd = r.get("judge_decision")
            if uid and pred is not None and jd in ("YES", "NO"):
                cache[(uid, str(pred).strip())] = (jd == "YES", jd, r.get("judge_source", "cache"))
    return cache


def run_single_pass_for_cut(
    cut_name: str,
    questions: List[Dict[str, Any]],
    old_records_all: List[Dict[str, Any]],
    out_jsonl_path: str,
    locomo_store: Optional[EpisodicStoreManager],
    longmem_store: EpisodicStoreManager,
    semantic_store: SemanticStoreManager,
    generator_client: OllamaGeneratorClient,
    judge_pool: ResilientCombinedJudgePool,
    judge_exact_cache: Dict[Tuple[str, str], Tuple[bool, str, str]],
) -> Tuple[Dict[str, Dict[str, Dict[str, Any]]], Dict[str, Any]]:
    print("\n" + "=" * 95)
    print(f"CHẠY SINGLE-PASS C5 & C6 TRÊN {cut_name} (N={len(questions)}, K_min=3, N=5, num_ctx=2048)")
    print("=" * 95)

    old_by_cfg: Dict[str, Dict[str, Dict[str, Any]]] = {
        "C5_PROPOSED_V1_STRICT": {},
        "C6_PROPOSED_V2_MACRO": {},
    }
    for r in old_records_all:
        cfg = r.get("config")
        if cfg in old_by_cfg:
            old_by_cfg[cfg][r["uid"]] = r

    # Nạp checkpoint nếu có
    existing = load_jsonl(out_jsonl_path)
    out_by_cfg: Dict[str, Dict[str, Dict[str, Any]]] = {
        "C5_PROPOSED_V1_STRICT": {},
        "C6_PROPOSED_V2_MACRO": {},
    }
    for r in existing:
        cfg = r.get("config")
        if cfg in out_by_cfg:
            out_by_cfg[cfg][r["uid"]] = r

    arb = FixedDecisionArbitrator()
    shared_gen_cache: Dict[Tuple[str, Tuple[str, ...]], Dict[str, Any]] = {}

    run_stats: Dict[str, Any] = {}

    for cfg_name, mode in [
        ("C5_PROPOSED_V1_STRICT", AgentMode.C5_PROPOSED_V1_STRICT),
        ("C6_PROPOSED_V2_MACRO", AgentMode.C6_PROPOSED_V2_MACRO),
    ]:
        agent_cfg = DualMemoryAgentConfig(
            mode=mode,
            tau_low=0.44,
            tau_high=0.48,
            delta_margin=0.02,
            top_k_episodic=5,
            top_k_semantic=2,
            adaptive_k_min=3,
            eval_mode=True,
            enable_logging=False,
        )
        agent_locomo = (
            DualMemoryAgent(locomo_store, semantic_store, generator_client, arb, agent_cfg)
            if locomo_store is not None
            else None
        )
        agent_longmem = DualMemoryAgent(longmem_store, semantic_store, generator_client, arb, agent_cfg)

        c_reuse_skip = 0
        c_reuse_same_k = 0
        c_rerun_live_gen = 0
        c_rerun_shared_gen = 0
        c_judge_cache = 0
        c_judge_live = 0
        k_dist: Counter = Counter()

        t0 = time.time()
        for idx, q in enumerate(questions, 1):
            uid = q["uid"]
            if uid in out_by_cfg[cfg_name]:
                rec = out_by_cfg[cfg_name][uid]
                k_dist[int(rec.get("episodes_retrieved", 0))] += 1
                continue

            old_rec = old_by_cfg[cfg_name][uid]
            query = q["question"]
            gold = str(q["ground_truth"])
            bench = q.get("benchmark", "locomo" if locomo_store is not None else "longmemeval")

            if bench == "longmemeval":
                store = longmem_store
                agent = agent_longmem
                sid = uid.replace("longmem_", "")
            else:
                store = locomo_store
                agent = agent_locomo
                sid = q.get("sample_id", "default_session")

            old_dec = old_rec.get("gating_decision", "SKIP")
            old_k = int(old_rec.get("episodes_retrieved", 0))

            if old_dec == "SKIP":
                new_rec = dict(old_rec)
                new_rec["version"] = "single_pass_v3"
                new_rec["single_pass_source"] = "cache_skip_unchanged"
                new_rec["k_star_raw"] = 0
                new_rec["k_final"] = 0
                out_by_cfg[cfg_name][uid] = new_rec
                c_reuse_skip += 1
                k_dist[0] += 1
                continue

            # RETRIEVE: kiểm tra k Single-Pass thực tế trên đúng top-5 ChromaDB
            raw_eps = store.retrieve_episodic(query, top_k=5, filter_dict={"sample_id": sid})
            assert len(raw_eps) > 0, f"Empty retrieval on RETRIEVE uid={uid}, sid={sid}!"
            scores = [float(ep.similarity) for ep in raw_eps]
            if len(scores) >= 2:
                gaps = [scores[i] - scores[i + 1] for i in range(len(scores) - 1)]
                k_star = max(range(len(gaps)), key=lambda i: gaps[i]) + 1
            else:
                k_star = len(raw_eps)
            selected_sp = truncate_adaptive_k(raw_eps, min_k=3)
            k_sp = len(selected_sp)
            k_dist[k_sp] += 1

            if k_sp == old_k:
                new_rec = dict(old_rec)
                new_rec["version"] = "single_pass_v3"
                new_rec["single_pass_source"] = "cache_same_k_unchanged"
                new_rec["k_star_raw"] = k_star
                new_rec["k_final"] = k_sp
                out_by_cfg[cfg_name][uid] = new_rec
                c_reuse_same_k += 1
                continue

            # k thay đổi (ví dụ 3 -> 4): CHẠY LẠI gemma2:9b + Judge!
            ep_sig = (uid, tuple(ep.trace_id for ep in selected_sp))
            if ep_sig in shared_gen_cache:
                g = shared_gen_cache[ep_sig]
                pred = g["prediction"]
                prompt_tok = g["prompt_tokens"]
                comp_tok = g["completion_tokens"]
                lat_ms = g["latency_ms"]
                f1 = g["f1"]
                c_rerun_shared_gen += 1
                sp_src = "rerun_shared_prompt_cache"
            else:
                arb.set_decision(old_dec, int(old_rec.get("gating_tokens", 0)))
                res = agent.step(user_query=query, session_id=sid, eval_mode=True)
                assert res.episodes_retrieved_count == k_sp, (
                    f"Single-Pass mismatch on {uid}: agent={res.episodes_retrieved_count} vs expected={k_sp}"
                )
                pred = res.agent_response
                prompt_tok = int(res.tokens_prompt_generator)
                comp_tok = int(res.tokens_completion_generator)
                lat_ms = round(float(res.latency_total_ms), 2)
                f1 = round(float(compute_token_f1(pred, gold)), 4)
                shared_gen_cache[ep_sig] = {
                    "prediction": pred,
                    "prompt_tokens": prompt_tok,
                    "completion_tokens": comp_tok,
                    "latency_ms": lat_ms,
                    "f1": f1,
                }
                c_rerun_live_gen += 1
                sp_src = "rerun_live_gemma2_9b"

            # Judge: kiểm tra exact cache trước, nếu mới hoàn toàn thì gọi live Judge
            cache_key = (uid, str(pred).strip())
            if cache_key in judge_exact_cache:
                is_corr, j_dec, j_src_orig = judge_exact_cache[cache_key]
                j_src = f"exact_cache_{j_src_orig}"
                j_lat = 0.0
                c_judge_cache += 1
            else:
                is_corr, j_dec, j_lat, j_src = judge_pool.judge_single(query, gold, pred)
                judge_exact_cache[cache_key] = (is_corr, j_dec, j_src)
                c_judge_live += 1

            new_rec = dict(old_rec)
            new_rec.update({
                "episodes_retrieved": k_sp,
                "k_star_raw": k_star,
                "k_final": k_sp,
                "prediction": pred,
                "prompt_tokens": prompt_tok,
                "completion_tokens": comp_tok,
                "latency_ms": lat_ms,
                "f1": f1,
                "is_vietnamese": check_vietnamese(pred),
                "is_correct": is_corr,
                "judge_decision": j_dec,
                "judge_latency_ms": round(j_lat, 2),
                "judge_source": j_src,
                "version": "single_pass_v3",
                "single_pass_source": sp_src,
                "old_k_double_trunc": old_k,
                "old_is_correct": bool(old_rec.get("is_correct", False)),
            })
            out_by_cfg[cfg_name][uid] = new_rec

            if (c_rerun_live_gen + c_rerun_shared_gen) % 20 == 0 and (c_rerun_live_gen + c_rerun_shared_gen) > 0:
                all_flat = list(out_by_cfg["C5_PROPOSED_V1_STRICT"].values()) + list(out_by_cfg["C6_PROPOSED_V2_MACRO"].values())
                save_jsonl_atomic(out_jsonl_path, all_flat)
                print(f"  [{cfg_name}] {idx}/{len(questions)} | live_gen={c_rerun_live_gen}, shared_gen={c_rerun_shared_gen}, live_judge={c_judge_live} | elapsed={time.time()-t0:.1f}s")

        # Lưu checkpoint cuối mỗi config
        all_flat = list(out_by_cfg["C5_PROPOSED_V1_STRICT"].values()) + list(out_by_cfg["C6_PROPOSED_V2_MACRO"].values())
        save_jsonl_atomic(out_jsonl_path, all_flat)

        elapsed = time.time() - t0
        run_stats[cfg_name] = {
            "total": len(questions),
            "reused_skip": c_reuse_skip,
            "reused_same_k": c_reuse_same_k,
            "reused_total": c_reuse_skip + c_reuse_same_k,
            "rerun_live_gen": c_rerun_live_gen,
            "rerun_shared_gen": c_rerun_shared_gen,
            "rerun_total": c_rerun_live_gen + c_rerun_shared_gen,
            "judge_exact_cache": c_judge_cache,
            "judge_live": c_judge_live,
            "k_distribution": {str(k): int(v) for k, v in sorted(k_dist.items())},
            "elapsed_sec": round(elapsed, 2),
        }
        print(f"[DONE {cfg_name}] reused={c_reuse_skip+c_reuse_same_k} (skip={c_reuse_skip}, same_k={c_reuse_same_k}) | "
              f"rerun={c_rerun_live_gen+c_rerun_shared_gen} (live_gen={c_rerun_live_gen}, shared={c_rerun_shared_gen}) | "
              f"judge_cache={c_judge_cache}, judge_live={c_judge_live} | k_dist={dict(sorted(k_dist.items()))} | {elapsed:.1f}s")

    return out_by_cfg, run_stats


def cluster_bootstrap_cut1(recs_map: Dict[str, Dict[str, Any]], num_bootstrap: int = 1000, seed: int = 42) -> Dict[str, Any]:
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
    acc_samples, f1_samples = [], []
    for _ in range(num_bootstrap):
        sampled = rng.choices(cluster_keys, k=len(cluster_keys))
        boot = []
        for c in sampled:
            boot.extend(clusters[c])
        acc_samples.append(sum(1 for r in boot if r.get("judge_decision") == "YES") / len(boot) * 100.0)
        f1_samples.append(sum(float(r.get("f1", 0.0)) for r in boot) / len(boot))

    n = len(recs_map)
    n_yes = sum(1 for r in recs_map.values() if r.get("judge_decision") == "YES")
    direct_acc = n_yes / n * 100.0
    direct_f1 = sum(float(r.get("f1", 0.0)) for r in recs_map.values()) / n
    avg_p = sum(float(r.get("prompt_tokens", 0.0)) for r in recs_map.values()) / n
    avg_g = sum(float(r.get("gating_tokens", 0.0)) for r in recs_map.values()) / n
    avg_t = avg_p + avg_g
    avg_k = sum(float(r.get("episodes_retrieved", 0.0)) for r in recs_map.values()) / n
    avg_lat = sum(float(r.get("latency_ms", 0.0)) for r in recs_map.values()) / n
    k_counts = Counter(int(r.get("episodes_retrieved", 0)) for r in recs_map.values())

    return {
        "n": n,
        "correct": n_yes,
        "direct_acc_pct": round(direct_acc, 2),
        "bootstrap_mean": round(float(np.mean(acc_samples)), 2),
        "bootstrap_std": round(float(np.std(acc_samples)), 2),
        "ci_low": round(float(np.percentile(acc_samples, 2.5)), 2),
        "ci_high": round(float(np.percentile(acc_samples, 97.5)), 2),
        "direct_f1": round(direct_f1, 4),
        "avg_chunks": round(avg_k, 3),
        "avg_prompt_tokens": round(avg_p, 1),
        "avg_gating_tokens": round(avg_g, 1),
        "avg_total_tokens": round(avg_t, 1),
        "acc_per_100_prompt": round(direct_acc / (avg_p / 100.0), 2) if avg_p > 0 else 0.0,
        "acc_per_100_total": round(direct_acc / (avg_t / 100.0), 2) if avg_t > 0 else 0.0,
        "avg_latency_ms": round(avg_lat, 1),
        "k_distribution": {str(k): int(v) for k, v in sorted(k_counts.items())},
    }


def bootstrap_cut2(recs_map: Dict[str, Dict[str, Any]], uids: List[str], num_bootstrap: int = 1000, seed: int = 42) -> Dict[str, Any]:
    rng = np.random.default_rng(seed)
    scores = [1 if recs_map[u].get("judge_decision") == "YES" else 0 for u in uids]
    n = len(scores)
    boot_means = [float(np.mean(rng.choice(scores, size=n, replace=True))) * 100.0 for _ in range(num_bootstrap)]
    direct_acc = sum(scores) / n * 100.0
    direct_f1 = float(np.mean([float(recs_map[u].get("f1", 0.0)) for u in uids]))
    avg_p = float(np.mean([float(recs_map[u].get("prompt_tokens", 0.0)) for u in uids]))
    avg_g = float(np.mean([float(recs_map[u].get("gating_tokens", 0.0)) for u in uids]))
    avg_t = avg_p + avg_g
    avg_k = float(np.mean([float(recs_map[u].get("episodes_retrieved", 0.0)) for u in uids]))
    avg_lat = float(np.mean([float(recs_map[u].get("latency_ms", 0.0)) for u in uids]))
    k_counts = Counter(int(recs_map[u].get("episodes_retrieved", 0)) for u in uids)
    return {
        "n": n,
        "correct": sum(scores),
        "direct_acc_pct": round(direct_acc, 2),
        "bootstrap_mean": round(float(np.mean(boot_means)), 2),
        "bootstrap_std": round(float(np.std(boot_means)), 2),
        "ci_low": round(float(np.percentile(boot_means, 2.5)), 2),
        "ci_high": round(float(np.percentile(boot_means, 97.5)), 2),
        "direct_f1": round(direct_f1, 4),
        "avg_chunks": round(avg_k, 3),
        "avg_prompt_tokens": round(avg_p, 1),
        "avg_gating_tokens": round(avg_g, 1),
        "avg_total_tokens": round(avg_t, 1),
        "acc_per_100_prompt": round(direct_acc / (avg_p / 100.0), 2) if avg_p > 0 else 0.0,
        "acc_per_100_total": round(direct_acc / (avg_t / 100.0), 2) if avg_t > 0 else 0.0,
        "avg_latency_ms": round(avg_lat, 1),
        "k_distribution": {str(k): int(v) for k, v in sorted(k_counts.items())},
    }


def exact_mcnemar(map_a: Dict[str, Dict[str, Any]], map_b: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    uids = sorted(set(map_a.keys()) & set(map_b.keys()))
    a = b = c = d = 0
    for u in uids:
        ra = map_a[u].get("judge_decision") == "YES"
        rb = map_b[u].get("judge_decision") == "YES"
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
    acc_a = (a + b) / len(uids) * 100.0
    acc_b = (a + c) / len(uids) * 100.0
    return {
        "n": len(uids),
        "acc_a_pct": round(acc_a, 2),
        "acc_b_pct": round(acc_b, 2),
        "diff_pct": round(acc_a - acc_b, 2),
        "b_a_wins": b,
        "c_b_wins": c,
        "p_exact": round(p_exact, 5),
        "significant_005": p_exact < 0.05,
    }


def main():
    t_all = time.time()
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    semantic_store = SemanticStoreManager(
        config=SemanticMemoryConfig(
            persist_directory=r"c:\ncTLCN\data\benchmark_semantic_store",
            decay_rate=0.05,
            prune_threshold=0.15,
            summary_model="gemini-3.5-flash-lite",
        ),
        embedding_provider=embedder,
    )
    generator_client = OllamaGeneratorClient(
        model="gemma2:9b",
        default_num_ctx=2048,
        num_gpu=999,
        timeout_sec=120.0,
    )
    judge_pool = ResilientCombinedJudgePool(google_keys=get_google_keys())

    # ========================== CUT 1 (N=1.782) ==========================
    with open(CUT1_Q_PATH, "r", encoding="utf-8") as f:
        cut1_questions = json.load(f)
    cut1_run1 = load_jsonl(CUT1_RUN1_PATH)
    cut1_run2 = load_jsonl(CUT1_RUN2_PATH)
    cut1_c9 = load_jsonl(CUT1_C9_PATH)
    cut1_judge_cache = build_exact_judge_cache([CUT1_RUN1_PATH, CUT1_RUN2_PATH, CUT1_C9_PATH])

    locomo_store = EpisodicStoreManager(
        persist_directory=r"c:\ncTLCN\data\benchmark_stage_c_store",
        collection_name="locomo_stage_c_traces",
        backend="chroma",
        embedding_provider=embedder,
    )
    longmem_cut1_store = EpisodicStoreManager(
        persist_directory=r"c:\ncTLCN\data\benchmark_longmemeval_store",
        collection_name="longmemeval_stage_c_traces",
        backend="chroma",
        embedding_provider=embedder,
    )

    cut1_sp_by_cfg, cut1_run_stats = run_single_pass_for_cut(
        cut_name="LÁT CẮT 1 (IN-DOMAIN)",
        questions=cut1_questions,
        old_records_all=cut1_run2,
        out_jsonl_path=CUT1_OUT_JSONL,
        locomo_store=locomo_store,
        longmem_store=longmem_cut1_store,
        semantic_store=semantic_store,
        generator_client=generator_client,
        judge_pool=judge_pool,
        judge_exact_cache=cut1_judge_cache,
    )

    # Thống kê Cut 1 (so sánh với C1, C2, C3, C4, C5_old, C6_old, C9)
    cut1_maps: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for r in cut1_run1 + cut1_run2:
        cut1_maps.setdefault(r["config"], {})[r["uid"]] = r
    cut1_maps["C9_PROPOSED_V3_KMIN6"] = {r["uid"]: r for r in cut1_c9}
    cut1_maps["C5_SINGLE_PASS"] = cut1_sp_by_cfg["C5_PROPOSED_V1_STRICT"]
    cut1_maps["C6_SINGLE_PASS"] = cut1_sp_by_cfg["C6_PROPOSED_V2_MACRO"]

    cut1_metrics = {
        k: cluster_bootstrap_cut1(v, num_bootstrap=1000, seed=SEED)
        for k, v in cut1_maps.items()
    }
    cut1_mcnemar = {
        "C5_SP_vs_C5_OLD": exact_mcnemar(cut1_maps["C5_SINGLE_PASS"], cut1_maps["C5_PROPOSED_V1_STRICT"]),
        "C6_SP_vs_C6_OLD": exact_mcnemar(cut1_maps["C6_SINGLE_PASS"], cut1_maps["C6_PROPOSED_V2_MACRO"]),
        "C5_SP_vs_C6_SP": exact_mcnemar(cut1_maps["C5_SINGLE_PASS"], cut1_maps["C6_SINGLE_PASS"]),
        "C5_SP_vs_C1": exact_mcnemar(cut1_maps["C5_SINGLE_PASS"], cut1_maps["C1_FULL_CONTEXT"]),
        "C5_SP_vs_C2": exact_mcnemar(cut1_maps["C5_SINGLE_PASS"], cut1_maps["C2_ALWAYS_RETRIEVE_TOP_K"]),
        "C5_SP_vs_C3": exact_mcnemar(cut1_maps["C5_SINGLE_PASS"], cut1_maps["C3_ALWAYS_RETRIEVE_SCORE_CUTOFF"]),
        "C5_SP_vs_C4": exact_mcnemar(cut1_maps["C5_SINGLE_PASS"], cut1_maps["C4_SINGLE_THRESHOLD"]),
        "C5_SP_vs_C9": exact_mcnemar(cut1_maps["C5_SINGLE_PASS"], cut1_maps["C9_PROPOSED_V3_KMIN6"]),
        "C6_SP_vs_C2": exact_mcnemar(cut1_maps["C6_SINGLE_PASS"], cut1_maps["C2_ALWAYS_RETRIEVE_TOP_K"]),
        "C6_SP_vs_C4": exact_mcnemar(cut1_maps["C6_SINGLE_PASS"], cut1_maps["C4_SINGLE_THRESHOLD"]),
    }

    # Category breakdown for Cut 1 C5_OLD vs C5_SP
    cat_breakdown_cut1: Dict[str, Dict[str, Any]] = {}
    for cat in sorted({str(r["category"]) for r in cut1_maps["C5_SINGLE_PASS"].values()}):
        c_uids = [u for u, r in cut1_maps["C5_SINGLE_PASS"].items() if str(r["category"]) == cat]
        n_c = len(c_uids)
        old_yes = sum(1 for u in c_uids if cut1_maps["C5_PROPOSED_V1_STRICT"][u]["judge_decision"] == "YES")
        sp_yes = sum(1 for u in c_uids if cut1_maps["C5_SINGLE_PASS"][u]["judge_decision"] == "YES")
        cat_breakdown_cut1[cat] = {
            "n": n_c,
            "c5_old_pct": round(old_yes / n_c * 100.0, 2),
            "c5_sp_pct": round(sp_yes / n_c * 100.0, 2),
            "delta_pct": round((sp_yes - old_yes) / n_c * 100.0, 2),
            "delta_count": sp_yes - old_yes,
        }

    cut1_summary = {
        "timestamp": datetime.datetime.now().isoformat(),
        "seed": SEED,
        "run_stats": cut1_run_stats,
        "metrics": cut1_metrics,
        "mcnemar": cut1_mcnemar,
        "category_breakdown_c5_old_vs_sp": cat_breakdown_cut1,
        "judge_pool_stats": judge_pool.stats,
    }
    with open(CUT1_OUT_SUMMARY, "w", encoding="utf-8") as f:
        json.dump(cut1_summary, f, ensure_ascii=False, indent=2)

    # ========================== CUT 2 (N=400) ==========================
    with open(CUT2_Q_PATH, "r", encoding="utf-8") as f:
        cut2_questions = json.load(f)
    cut2_old_all = load_jsonl(CUT2_OLD_PATH)
    cut2_judge_cache = build_exact_judge_cache([CUT2_OLD_PATH])

    longmem_cut2_store = EpisodicStoreManager(
        persist_directory=r"c:\ncTLCN\data\benchmark_longmemeval_cut2_store",
        collection_name="longmemeval_cut2_traces",
        backend="chroma",
        embedding_provider=embedder,
    )

    cut2_sp_by_cfg, cut2_run_stats = run_single_pass_for_cut(
        cut_name="LÁT CẮT 2 OOD (LONGMEMEVAL FACTUAL)",
        questions=cut2_questions,
        old_records_all=cut2_old_all,
        out_jsonl_path=CUT2_OUT_JSONL,
        locomo_store=None,
        longmem_store=longmem_cut2_store,
        semantic_store=semantic_store,
        generator_client=generator_client,
        judge_pool=judge_pool,
        judge_exact_cache=cut2_judge_cache,
    )

    cut2_maps: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for r in cut2_old_all:
        cut2_maps.setdefault(r["config"], {})[r["uid"]] = r
    cut2_maps["C5_SINGLE_PASS"] = cut2_sp_by_cfg["C5_PROPOSED_V1_STRICT"]
    cut2_maps["C6_SINGLE_PASS"] = cut2_sp_by_cfg["C6_PROPOSED_V2_MACRO"]

    cut2_uids = [q["uid"] for q in cut2_questions]
    cut2_metrics = {
        k: bootstrap_cut2(v, cut2_uids, num_bootstrap=1000, seed=SEED)
        for k, v in cut2_maps.items()
    }
    cut2_mcnemar = {
        "C5_SP_vs_C5_OLD": exact_mcnemar(cut2_maps["C5_SINGLE_PASS"], cut2_maps["C5_PROPOSED_V1_STRICT"]),
        "C6_SP_vs_C6_OLD": exact_mcnemar(cut2_maps["C6_SINGLE_PASS"], cut2_maps["C6_PROPOSED_V2_MACRO"]),
        "C5_SP_vs_C6_SP": exact_mcnemar(cut2_maps["C5_SINGLE_PASS"], cut2_maps["C6_SINGLE_PASS"]),
        "C5_SP_vs_C1": exact_mcnemar(cut2_maps["C5_SINGLE_PASS"], cut2_maps["C1_FULL_CONTEXT"]),
        "C5_SP_vs_C2": exact_mcnemar(cut2_maps["C5_SINGLE_PASS"], cut2_maps["C2_ALWAYS_RETRIEVE_TOP_K"]),
        "C5_SP_vs_C3": exact_mcnemar(cut2_maps["C5_SINGLE_PASS"], cut2_maps["C3_ALWAYS_RETRIEVE_SCORE_CUTOFF"]),
        "C5_SP_vs_C4": exact_mcnemar(cut2_maps["C5_SINGLE_PASS"], cut2_maps["C4_SINGLE_THRESHOLD"]),
        "C6_SP_vs_C2": exact_mcnemar(cut2_maps["C6_SINGLE_PASS"], cut2_maps["C2_ALWAYS_RETRIEVE_TOP_K"]),
        "C6_SP_vs_C4": exact_mcnemar(cut2_maps["C6_SINGLE_PASS"], cut2_maps["C4_SINGLE_THRESHOLD"]),
    }

    cat_breakdown_cut2: Dict[str, Dict[str, Any]] = {}
    for cat in sorted({str(r["category"]) for r in cut2_maps["C5_SINGLE_PASS"].values()}):
        c_uids = [u for u, r in cut2_maps["C5_SINGLE_PASS"].items() if str(r["category"]) == cat]
        n_c = len(c_uids)
        old_yes = sum(1 for u in c_uids if cut2_maps["C5_PROPOSED_V1_STRICT"][u]["judge_decision"] == "YES")
        sp_yes = sum(1 for u in c_uids if cut2_maps["C5_SINGLE_PASS"][u]["judge_decision"] == "YES")
        cat_breakdown_cut2[cat] = {
            "n": n_c,
            "c5_old_pct": round(old_yes / n_c * 100.0, 2),
            "c5_sp_pct": round(sp_yes / n_c * 100.0, 2),
            "delta_pct": round((sp_yes - old_yes) / n_c * 100.0, 2),
            "delta_count": sp_yes - old_yes,
        }

    cut2_summary = {
        "timestamp": datetime.datetime.now().isoformat(),
        "seed": SEED,
        "run_stats": cut2_run_stats,
        "metrics": cut2_metrics,
        "mcnemar": cut2_mcnemar,
        "category_breakdown_c5_old_vs_sp": cat_breakdown_cut2,
        "judge_pool_stats": judge_pool.stats,
    }
    with open(CUT2_OUT_SUMMARY, "w", encoding="utf-8") as f:
        json.dump(cut2_summary, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 95)
    print(f"HOÀN TẤT NHIỆM VỤ 1A TRONG {(time.time() - t_all)/60:.2f} PHÚT!")
    print(f"  - Cut 1 Summary: {CUT1_OUT_SUMMARY}")
    print(f"  - Cut 2 Summary: {CUT2_OUT_SUMMARY}")
    print("=" * 95)


if __name__ == "__main__":
    main()
