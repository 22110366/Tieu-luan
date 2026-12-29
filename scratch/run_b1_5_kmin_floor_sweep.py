"""
Script: scratch/run_b1_5_kmin_floor_sweep.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Nhiệm vụ B1.5: Sweep K_min floor mở rộng ∈ {6, 7, 8, 9, 10} tại N=20 trên tập Dev 182 câu LoCoMo

Ràng buộc thực nghiệm (giữ nguyên 100% thiết lập B1):
- k_probe = 5 khóa cứng cho quyết định Gating Tầng 1/2 (Δs = s_1 - s_5 bất biến 100%).
- τ_low = 0.44, τ_high = 0.48, δ_margin = 0.02, top_k_semantic = 2.
- Cơ chế cắt: Adaptive-k (Steepest Drop Gap) single-pass (gọi truncate_adaptive_k ĐÚNG 1 LẦN;
  không sửa dual_memory_agent.py / retrieval_gating.py để bảo toàn tái lập kết quả cũ).
- Cố định pool depth N = 20; chỉ thay đổi 1 biến: k_min_floor ∈ {6, 7, 8, 9, 10}.
- Chạy đủ cả C5 và C6 cho từng k_min_floor (5 × 2 = 10 lượt), log tách riêng & đếm số câu rẽ nhánh.
- Generator: gemma2:9b (Ollama local, num_ctx=4096, num_predict=512, temperature=0.0).
- Arbitrator: gemini-3.5-flash-lite (Google Direct + 22/22 phán quyết Dev cache).
- Judge: gemini-3.5-flash-lite (temperature=0.0, ưu tiên proxy_shopaikey / google_direct fallback).
  Tái sử dụng cache Judge & Generator (chỉ với đúng num_ctx=4096 và context_sha256 trùng khớp 100%)
  để tiết kiệm quota; chỉ gọi mới cho các câu có k_final/prediction thay đổi.
- Dữ liệu: CHỈ data/benchmark_dev_182_questions.json (conv-26, conv-30) + data/benchmark_dev_store.
  Tuyệt đối không chạm Test set. Seed cố định = 42.
- Checkpoint nguyên tử mỗi 20 câu vào data/b1_5_kmin_floor_sweep_logs.jsonl.
- Nếu quota Judge/Arbitrator cạn giữa chừng: dừng an toàn, lưu toàn bộ kết quả đã hoàn thành,
  ghi rõ trạng thái partial vào data/b1_5_kmin_floor_sweep_summary.json, không suy diễn phần chưa chạy.
"""

from __future__ import annotations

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
K_MIN_FLOORS = [6, 7, 8, 9, 10]

DEV_QUESTIONS_PATH = r"c:\ncTLCN\data\benchmark_dev_182_questions.json"
DEV_STORE_DIR = r"c:\ncTLCN\data\benchmark_dev_store"
SEMANTIC_STORE_DIR = r"c:\ncTLCN\data\benchmark_semantic_store"
OLD_DEV_DETAILS_PATH = r"c:\ncTLCN\data\dev_kmin_sweep_details.jsonl"
B1_LOGS_PATH = r"c:\ncTLCN\data\b1_pool_depth_sweep_logs.jsonl"

OUT_LOG_PATH = r"c:\ncTLCN\data\b1_5_kmin_floor_sweep_logs.jsonl"
OUT_SUMMARY_PATH = r"c:\ncTLCN\data\b1_5_kmin_floor_sweep_summary.json"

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


def compute_adaptive_k_single_pass(
    episodes: List[RetrievedEpisode],
    k_min_floor: int,
) -> Tuple[int, int, List[RetrievedEpisode]]:
    """Cắt Adaptive-k (Steepest Drop Gap) ĐÚNG 1 LẦN với sàn k_min_floor."""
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
    expected_final = min(len(episodes), max(k_star, k_min_floor))
    assert k_final == expected_final, (
        f"Lệch logic Adaptive-k: len(selected)={k_final} != expected={expected_final}"
    )
    return k_star, k_final, selected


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
    k_star_ret = [r["k_star"] for r in ret_recs]
    k_final_all = [r["k_final"] for r in records]
    k_final_ret = [r["k_final"] for r in ret_recs]

    avg_prompt_tok = sum(r["tokens_prompt_generator"] for r in records) / total
    avg_comp_tok = sum(r["tokens_completion_generator"] for r in records) / total
    avg_gate_in = sum(r["tokens_gating_in"] for r in records) / total
    avg_gate_out = sum(r["tokens_gating_out"] for r in records) / total
    avg_total_tok = sum(r["tokens_total"] for r in records) / total
    avg_probe_ms = sum(r["latency_probe_ms"] for r in records) / total
    avg_gen_ms = sum(r["latency_generation_ms"] for r in records) / total
    avg_total_ms = sum(r["latency_total_ms"] for r in records) / total
    avg_f1 = sum(r["token_f1"] for r in records) / total

    k_min_val = records[0]["k_min_floor"]
    k_above_floor = sum(1 for k in k_star_ret if k > k_min_val)

    return {
        "config_key": config_key,
        "agent_config": records[0]["agent_config"],
        "pool_depth_N": records[0]["pool_depth_N"],
        "k_probe_locked": records[0]["k_probe_locked"],
        "k_min_floor": k_min_val,
        "seed": SEED,
        "total_questions": total,
        "correct_questions": correct,
        "overall_accuracy_pct": round(correct / total * 100.0, 2),
        "avg_token_f1": round(avg_f1, 4),
        "retrieve_count": len(ret_recs),
        "skip_count": total - len(ret_recs),
        "avg_k_star_on_retrieve": round(sum(k_star_ret) / max(1, len(k_star_ret)), 3),
        "avg_k_final_on_retrieve": round(sum(k_final_ret) / max(1, len(k_final_ret)), 3),
        "avg_k_final_all_questions": round(sum(k_final_all) / total, 3),
        "k_star_gt_floor_count": k_above_floor,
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
    random.seed(SEED)

    # 1. Nạp tập Dev 182 câu (chỉ conv-26, conv-30)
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
    print(f"[*] Tầng 2 Dev cache loaded: {len(t2_cache)} queries | Pool N={POOL_N} | Floors={K_MIN_FLOORS} | Seed={SEED}")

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

    # 4. Nạp cache Generator (CHỈ từ các lượt cùng num_ctx=4096 trên B1 / B1.5)
    #    và cache Judge (từ dev cũ -> B1 -> B1.5; ưu tiên phán quyết mới nhất của B1/B1.5)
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

    if os.path.exists(B1_LOGS_PATH):
        for r in load_jsonl(B1_LOGS_PATH):
            if r.get("generator_num_ctx") == 4096:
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
                    f"cached_b1_{r['judge_source']}" if not str(r["judge_source"]).startswith("cached_") else r["judge_source"],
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
        f"[*] Existing B1.5 records: {len(all_records)} | "
        f"Gen4096 exact-ctx cache: {len(gen_cache_4096)} | Judge exact-pred cache: {len(judge_cache)}"
    )

    # 5. Danh sách 10 lượt chạy: K_min_floor ∈ {6, 7, 8, 9, 10} × {C5, C6}
    run_specs: List[Tuple[str, str, LowZoneVariant, int]] = []
    for kf in K_MIN_FLOORS:
        run_specs.append((f"C5_N20_Kmin{kf}", "C5_PROPOSED_V1_STRICT", LowZoneVariant.V1_STRICT_SKIP, kf))
        run_specs.append((f"C6_N20_Kmin{kf}", "C6_PROPOSED_V2_MACRO", LowZoneVariant.V2_MACRO_ROUTING, kf))

    def save_summary(halted_reason: Optional[str] = None) -> Dict[str, Any]:
        by_key: Dict[str, Dict[str, Dict[str, Any]]] = {}
        for r in all_records:
            by_key.setdefault(r["config_key"], {})[r["uid"]] = r

        diffs_map: Dict[str, int] = {}
        for kf in K_MIN_FLOORS:
            k5, k6 = f"C5_N20_Kmin{kf}", f"C6_N20_Kmin{kf}"
            if k5 in by_key and k6 in by_key and len(by_key[k5]) == 182 and len(by_key[k6]) == 182:
                diffs = [
                    uid for uid in by_key[k5]
                    if (
                        by_key[k5][uid]["gate_decision"] != by_key[k6][uid]["gate_decision"]
                        or by_key[k5][uid]["target_store"] != by_key[k6][uid]["target_store"]
                        or by_key[k5][uid]["context_sha256"] != by_key[k6][uid]["context_sha256"]
                    )
                ]
                diffs_map[f"N20_Kmin{kf}"] = len(diffs)

        completed_floors = [
            kf for kf in K_MIN_FLOORS
            if len(by_key.get(f"C5_N20_Kmin{kf}", {})) == 182
            and len(by_key.get(f"C6_N20_Kmin{kf}", {})) == 182
        ]

        payload: Dict[str, Any] = {
            "experiment": "B1_5_KMIN_FLOOR_SWEEP",
            "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "seed": SEED,
            "dataset": DEV_QUESTIONS_PATH,
            "dataset_size": len(dev_questions),
            "sample_ids": sample_ids,
            "pool_depth_N": POOL_N,
            "k_min_floors_requested": K_MIN_FLOORS,
            "k_min_floors_completed": completed_floors,
            "halted_reason": halted_reason,
            "notes": {
                "k_probe_locked": 5,
                "delta_s_formula": "s_1 - s_5 (invariant across K_min)",
                "top_k_semantic": 2,
                "generator": "gemma2:9b (Ollama local, num_ctx=4096, temperature=0.0, num_predict=512)",
                "arbitrator": "gemini-3.5-flash-lite (Google Direct + Dev cache)",
                "judge": "gemini-3.5-flash-lite (temperature=0.0)",
                "adaptive_k_single_pass_fix": True,
                "core_code_unmodified": True,
            },
            "c5_vs_c6_branch_diff_counts": diffs_map,
            "runs": {},
        }
        for ck, *_ in run_specs:
            sub = [r for r in all_records if r["config_key"] == ck]
            if len(sub) == len(dev_questions):
                payload["runs"][ck] = summarize_run(sub, ck)

        with open(OUT_SUMMARY_PATH, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return payload

    halted_err: Optional[str] = None
    total_live_gen = 0
    total_live_judge = 0

    for config_key, agent_cfg_name, variant, k_min_floor in run_specs:
        existing_for_cfg = sum(1 for r in all_records if r["config_key"] == config_key)
        if existing_for_cfg == len(dev_questions):
            print(f"[SKIP] {config_key} đã hoàn tất 182/182 câu trước đó.")
            continue

        print("\n" + "=" * 95)
        print(f"BẮT ĐẦU: {config_key} | Mode={agent_cfg_name} | k_probe=5 (LOCKED) | N={POOL_N} | k_min_floor={k_min_floor}")
        print("=" * 95)

        gating_cfg = RetrievalGatingConfig(
            tau_low=0.44,
            tau_high=0.48,
            delta_margin=0.02,
            k_probe=5,
            min_k=k_min_floor,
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

                # 1. Gating Tầng 1/2 với k_probe=5 khóa cứng, tắt truncation bên trong
                gating_res = gating_engine.evaluate(
                    query=query,
                    filter_dict=scope_filter,
                    apply_adaptive_truncation=False,
                )

                # 2. Hậu-RETRIEVE: lấy pool N=20 và cắt Adaptive-k single-pass với sàn k_min_floor
                scores_N: List[float] = []
                selected_eps: List[RetrievedEpisode] = []
                semantic_gists: List[Any] = []
                k_star = 0
                k_final = 0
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
                        k_star, k_final, selected_eps = compute_adaptive_k_single_pass(
                            pool_eps, k_min_floor=k_min_floor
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
                #    Tái sử dụng cache chỉ khi trùng chính xác (uid, context_sha256) ở cùng num_ctx=4096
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

                # 5. Chấm Judge (cache theo cặp chính xác uid + prediction text)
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
                    "experiment": "B1_5_KMIN_FLOOR_SWEEP",
                    "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "seed": SEED,
                    "config_key": config_key,
                    "agent_config": agent_cfg_name,
                    "pool_depth_N": POOL_N,
                    "k_probe_locked": 5,
                    "k_min": k_min_floor,
                    "k_min_floor": k_min_floor,
                    "top_k_semantic": 2,
                    "adaptive_k_single_pass_fix": True,
                    "core_code_double_truncation_unmodified": True,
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
                    "k_star": k_star,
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

    print("\n" + "=" * 110)
    print("TỔNG KẾT B1.5 — SWEEP K_MIN FLOOR ∈ {6, 7, 8, 9, 10} TẠI N=20 TRÊN DEV 182 CÂU (k_probe=5 LOCKED)")
    print("=" * 110)
    print(f"{'Config':16s} | {'Acc Tổng':14s} | {'Cat1':12s} | {'Cat2':12s} | {'Cat4':12s} | {'Avg k_fin':9s} | {'Tok(In/Out)':13s} | {'Acc/100Tok':10s}")
    print("-" * 110)
    for k, s in summary_payload["runs"].items():
        c = s["category_accuracy"]
        print(
            f"{k:16s} | "
            f"{s['overall_accuracy_pct']:5.2f}% ({s['correct_questions']:3d}/182) | "
            f"{c['cat_1']['accuracy_pct']:5.2f}% ({c['cat_1']['correct']:2d}/{c['cat_1']['total']:2d}) | "
            f"{c['cat_2']['accuracy_pct']:5.2f}% ({c['cat_2']['correct']:2d}/{c['cat_2']['total']:2d}) | "
            f"{c['cat_4']['accuracy_pct']:5.2f}% ({c['cat_4']['correct']:2d}/{c['cat_4']['total']:2d}) | "
            f"{s['avg_k_final_all_questions']:9.3f} | "
            f"{s['avg_tokens_prompt_generator']:5.1f}/{s['avg_tokens_completion_generator']:4.1f} | "
            f"{s['acc_per_100_prompt_tokens']:10.3f}"
        )
    print("-" * 110)
    print(f"Floors completed: {summary_payload['k_min_floors_completed']} | Halted reason: {halted_err}")
    print(f"C5 vs C6 diffs  : {summary_payload['c5_vs_c6_branch_diff_counts']}")
    print(f"Total live calls: Gen={total_live_gen}, Judge={total_live_judge}")
    print(f"Saved logs      : {OUT_LOG_PATH}")
    print(f"Saved summary   : {OUT_SUMMARY_PATH}")
    print("=" * 110)


if __name__ == "__main__":
    main()
