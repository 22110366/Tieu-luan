"""
Script: scratch/run_b1_pool_depth_sweep.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Nhiệm vụ B1: Sweep Pool Depth N ∈ {10, 15, 20} trên tập Dev 182 câu LoCoMo (conv-26, conv-30)

Ràng buộc thực nghiệm (đã chốt: 1A, 2A, 3A chính, 4A):
- Generator: gemma2:9b (Ollama local, num_ctx=4096, num_predict=512, temperature=0.0).
- Arbitrator (Tầng 2): gemini-3.5-flash-lite (Google Direct + cache Tầng 2 Dev đã thẩm định).
- Judge: gemini-3.5-flash-lite (temperature=0.0, ưu tiên Google Direct / Proxy theo cấu hình sẵn có, ghi rõ judge_source).
- KHÓA CỨNG k_probe = 5 cho quyết định Gating Tầng 1/2 (Δs = s_1 - s_5 bất biến 100% theo N).
- Chỉ nới pool ứng viên Episodic N ∈ {10, 15, 20} ở bước hậu-RETRIEVE trước khi gọi Adaptive-k.
- K_min = 1 (Adaptive-k hoàn toàn tự do, không ép sàn) cho 6 lượt chính (C5, C6 × N ∈ {10, 15, 20}).
- Cấu hình phụ tùy chọn (--include-optional-kmin3): C5/C6 với K_min=3, N=20 nếu còn quota.
- Sửa bug Double-Truncation CHỈ trong script này: gọi truncate_adaptive_k ĐÚNG 1 LẦN
  (không chỉnh sửa dual_memory_agent.py và retrieval_gating.py đã đóng băng để bảo toàn tái lập kết quả cũ).
- top_k_semantic = 2 (giữ nguyên mã nguồn đóng băng).
- Dữ liệu: CHỈ data/benchmark_dev_182_questions.json + data/benchmark_dev_store. Tuyệt đối không chạm Test set.
- Seed cố định: SEED = 42.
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
DEV_QUESTIONS_PATH = r"c:\ncTLCN\data\benchmark_dev_182_questions.json"
DEV_STORE_DIR = r"c:\ncTLCN\data\benchmark_dev_store"
SEMANTIC_STORE_DIR = r"c:\ncTLCN\data\benchmark_semantic_store"
OLD_DEV_DETAILS_PATH = r"c:\ncTLCN\data\dev_kmin_sweep_details.jsonl"
OLD_DEV_SUMMARY_PATH = r"c:\ncTLCN\data\dev_kmin_sweep_summary.json"

OUT_LOG_PATH = r"c:\ncTLCN\data\b1_pool_depth_sweep_logs.jsonl"
OUT_SUMMARY_PATH = r"c:\ncTLCN\data\b1_pool_depth_sweep_summary.json"

SYSTEM_PROMPT_EN = (
    "You are an AI assistant with access to conversational long-term memory. "
    "Answer the user's question accurately and concisely based on the provided context. "
    "Always respond strictly in English. "
    "If the context does not contain the answer, or if the question has a false premise, "
    "state clearly that it is not mentioned."
)


class CachedArbitratorClient(ArbitratorLLMClient):
    """
    Cache phán quyết Tầng 2 đã thẩm định trên tập Dev với k_probe=5 để bảo đảm
    quyết định Gating Tầng 2 bất biến 100% giữa mọi giá trị N (ablation 1 biến chuẩn Mục 4).
    Nếu có truy vấn chưa nằm trong cache, gọi trực tiếp GeminiArbitratorClient (Google Direct).
    """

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
        # Extract query between quotes after [CÂU HỎI CẦN PHÁN XỬ]
        m = re.search(r'Câu hỏi:\s*"(.+)"', prompt)
        if m:
            self.cache_map[m.group(1)] = "YES" if "YES" in decision.upper() else "NO"
        return decision, t_in, t_out, lat_ms


def truncate_to_budget(text_blocks: List[str], max_tokens: int = MAX_PROMPT_BUDGET_TOKENS) -> str:
    """Giữ nguyên logic cắt ngân sách prompt của DualMemoryAgent._truncate_to_budget."""
    joined = "\n\n".join(b for b in text_blocks if b.strip())
    approx_tokens = len(joined) // 4
    if approx_tokens <= max_tokens:
        return joined
    max_chars = max_tokens * 4
    return joined[-max_chars:]


def compute_adaptive_k_single_pass(
    episodes: List[RetrievedEpisode],
    k_min: int = 1,
) -> Tuple[int, int, List[RetrievedEpisode]]:
    """
    Gọi Adaptive-k (Steepest Drop Gap) ĐÚNG 1 LẦN duy nhất — khắc phục bug
    Double-Truncation tồn tại trong dual_memory_agent.py / retrieval_gating.py.
    Trả về: (k_star_raw, k_final, selected_episodes).
    """
    if not episodes:
        return 0, 0, []
    if len(episodes) == 1:
        return 1, 1, list(episodes)

    scores = [float(ep.similarity) for ep in episodes]
    gaps = [scores[i] - scores[i + 1] for i in range(len(scores) - 1)]
    steepest_idx = max(range(len(gaps)), key=lambda i: gaps[i])
    k_star = steepest_idx + 1

    # Gọi đúng hàm chuẩn truncate_adaptive_k ĐÚNG 1 LẦN và kiểm chứng nhất quán
    selected = truncate_adaptive_k(episodes, min_k=k_min)
    k_final = len(selected)
    expected_final = min(len(episodes), max(k_star, k_min))
    assert k_final == expected_final, (
        f"Lệch logic Adaptive-k: len(selected)={k_final} != expected={expected_final}"
    )
    return k_star, k_final, selected


def build_judge_clients() -> List[Tuple[str, Any]]:
    """
    Khởi tạo danh sách Judge client ưu tiên:
    1. GeminiProxyJudgeClient (giống sweep_dev_kmin.py, tránh cạn Free Tier Google)
    2. GeminiJudgeClient (Google Direct fallback nếu proxy không sẵn sàng)
    """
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
    """Chấm QA Accuracy với regex word-boundary nghiêm ngặt và fallback an toàn giữa các client."""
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
                # Nếu câu trả lời có CoT dài, lấy dòng/từ cuối hoặc retry
                time.sleep(1.0)
            except Exception as e:
                last_err = f"{source_name} attempt {attempt}: {e}"
                time.sleep(1.5)
    raise RuntimeError(f"Tất cả Judge clients đều thất bại: {last_err}")


def load_dev_t2_cache() -> Dict[str, str]:
    """Nạp cache phán quyết Tầng 2 từ data/dev_kmin_sweep_details.jsonl (k_probe=5)."""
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


def load_existing_logs(path: str) -> List[Dict[str, Any]]:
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
    """Kiểm tra 0-LLM-call: phân bố zone, C5 vs C6, và phân bố k* cho N ∈ {5, 10, 15, 20}."""
    print("=" * 90)
    print("CHẾ ĐỘ DRY-RUN DIAGNOSTIC (0 LLM CALL, 0 JUDGE CALL) — TẬP DEV 182 CÂU")
    print("=" * 90)
    raw_arb = GeminiArbitratorClient()
    cached_arb = CachedArbitratorClient(cache_map=dict(t2_cache), fallback=raw_arb)

    cfg_c5 = RetrievalGatingConfig(
        tau_low=0.44, tau_high=0.48, delta_margin=0.02,
        k_probe=5, min_k=1, variant=LowZoneVariant.V1_STRICT_SKIP, enable_logging=False,
    )
    cfg_c6 = RetrievalGatingConfig(
        tau_low=0.44, tau_high=0.48, delta_margin=0.02,
        k_probe=5, min_k=1, variant=LowZoneVariant.V2_MACRO_ROUTING, enable_logging=False,
    )
    eng_c5 = RetrievalGatingEngine(episodic_store, cfg_c5, cached_arb)
    eng_c6 = RetrievalGatingEngine(episodic_store, cfg_c6, cached_arb)

    zone_counts = Counter()
    c5_vs_c6_diffs = 0
    t2_missing_cache = 0
    k_star_by_N: Dict[int, Counter] = {5: Counter(), 10: Counter(), 15: Counter(), 20: Counter()}
    gt5_by_N: Dict[int, int] = {5: 0, 10: 0, 15: 0, 20: 0}
    retrieve_total = 0

    for q in dev_questions:
        query = q["question"]
        sid = q["sample_id"]
        scope = {"sample_id": sid}

        # Check zone without triggering live API if missing from cache
        probe5 = episodic_store.retrieve_episodic(query, top_k=5, filter_dict=scope)
        s1 = float(probe5[0].similarity) if probe5 else 0.0
        s5 = float(probe5[-1].similarity) if probe5 else 0.0
        ds = s1 - s5
        if s1 >= 0.48 and ds < 0.02:
            zone = "MIRAGE_DOWNGRADE"
            if query not in t2_cache:
                t2_missing_cache += 1
        elif s1 >= 0.48 and ds >= 0.02:
            zone = "HIGH_CONFIDENCE"
        elif s1 <= 0.44:
            zone = "LOW_CONFIDENCE"
        else:
            zone = "AMBIGUOUS_FALLBACK"
            if query not in t2_cache:
                t2_missing_cache += 1
        zone_counts[zone] += 1

        if zone == "LOW_CONFIDENCE":
            if eng_c6._detect_macro_intent(query):
                c5_vs_c6_diffs += 1

        # Determine if RETRIEVE (using cache for Tier 2)
        will_retrieve = False
        if zone == "HIGH_CONFIDENCE":
            will_retrieve = True
        elif zone in ("AMBIGUOUS_FALLBACK", "MIRAGE_DOWNGRADE"):
            will_retrieve = (t2_cache.get(query, "YES") == "YES")

        if will_retrieve:
            retrieve_total += 1
            pool20 = episodic_store.retrieve_episodic(query, top_k=20, filter_dict=scope)
            for N in (5, 10, 15, 20):
                k_star, _, _ = compute_adaptive_k_single_pass(pool20[:N], k_min=1)
                k_star_by_N[N][k_star] += 1
                if k_star > 5:
                    gt5_by_N[N] += 1

    print(f"[*] Tổng câu Dev: {len(dev_questions)} | Số câu RETRIEVE (k_probe=5): {retrieve_total}")
    print(f"[*] Phân bố Zone (k_probe=5): {dict(zone_counts)}")
    print(f"[*] Số câu Tier 2 chưa có trong cache Dev: {t2_missing_cache} (đã có cache: {len(t2_cache)})")
    print(f"[*] Số câu LOW_CONFIDENCE kích hoạt Macro-Intent (C6 khác C5): {c5_vs_c6_diffs}")
    print("\n[*] Phân bố k* tự do (K_min=1, single-pass Adaptive-k) trên các câu RETRIEVE:")
    for N in (5, 10, 15, 20):
        cnt = k_star_by_N[N]
        avg_k = sum(k * c for k, c in cnt.items()) / max(1, retrieve_total)
        top_dist = sorted(cnt.items())
        print(f"  - N={N:2d}: Avg k* (trên RETRIEVE) = {avg_k:.3f} | k*>5: {gt5_by_N[N]:3d}/{retrieve_total} | Dist: {top_dist}")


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
    gt5_count = sum(1 for k in k_star_ret if k > 5)

    avg_prompt_tok = sum(r["tokens_prompt_generator"] for r in records) / total
    avg_comp_tok = sum(r["tokens_completion_generator"] for r in records) / total
    avg_gate_in = sum(r["tokens_gating_in"] for r in records) / total
    avg_gate_out = sum(r["tokens_gating_out"] for r in records) / total
    avg_total_tok = sum(r["tokens_total"] for r in records) / total
    avg_probe_ms = sum(r["latency_probe_ms"] for r in records) / total
    avg_gen_ms = sum(r["latency_generation_ms"] for r in records) / total
    avg_total_ms = sum(r["latency_total_ms"] for r in records) / total
    avg_f1 = sum(r["token_f1"] for r in records) / total

    zone_dist = dict(Counter(r["zone"] for r in records))
    decision_dist = dict(Counter(r["gate_decision"] for r in records))
    store_dist = dict(Counter(r["target_store"] for r in records))
    k_star_dist = {str(k): v for k, v in sorted(Counter(k_star_ret).items())}
    judge_source_dist = dict(Counter(r["judge_source"] for r in records))

    return {
        "config_key": config_key,
        "agent_config": records[0]["agent_config"],
        "pool_depth_N": records[0]["pool_depth_N"],
        "k_probe_locked": records[0]["k_probe_locked"],
        "k_min": records[0]["k_min"],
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
        "k_star_gt_5_count": gt5_count,
        "k_star_gt_5_pct_of_retrieve": round(gt5_count / max(1, len(k_star_ret)) * 100.0, 2),
        "k_star_distribution_on_retrieve": k_star_dist,
        "avg_tokens_gating_in": round(avg_gate_in, 2),
        "avg_tokens_gating_out": round(avg_gate_out, 2),
        "avg_tokens_prompt_generator": round(avg_prompt_tok, 2),
        "avg_tokens_completion_generator": round(avg_comp_tok, 2),
        "avg_tokens_total": round(avg_total_tok, 2),
        "avg_latency_probe_ms": round(avg_probe_ms, 2),
        "avg_latency_generation_ms": round(avg_gen_ms, 2),
        "avg_latency_total_ms": round(avg_total_ms, 2),
        "zone_distribution": zone_dist,
        "decision_distribution": decision_dist,
        "target_store_distribution": store_dist,
        "judge_source_distribution": judge_source_dist,
        "category_accuracy": cat_stats,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="B1: Sweep Pool Depth N ∈ {10, 15, 20} trên Dev 182 câu.")
    parser.add_argument("--dry-run", action="store_true", help="Chỉ kiểm tra phân bố score & k* (0 LLM call).")
    parser.add_argument("--include-optional-kmin3", action="store_true", help="Chạy thêm cấu hình phụ K_min=3, N=20 sau khi 3A xong.")
    args = parser.parse_args()

    random.seed(SEED)

    # 1. Nạp tập Dev 182 câu (chỉ conv-26, conv-30)
    with open(DEV_QUESTIONS_PATH, "r", encoding="utf-8") as f:
        dev_questions = json.load(f)
    sample_ids = sorted({q["sample_id"] for q in dev_questions})
    assert set(sample_ids) == {"conv-26", "conv-30"}, f"VI PHẠM TẬP DỮ LIỆU: phát hiện sample_id lạ {sample_ids}!"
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
    print(f"[*] Tầng 2 Dev cache loaded: {len(t2_cache)} queries | Seed: {SEED}")

    if args.dry_run:
        run_dry_diagnostic(dev_questions, episodic_store, t2_cache)
        return

    # 3. Khởi tạo Generator (Ollama gemma2:9b, num_ctx=4096), Arbitrator (Google Direct), Judge
    generator_client = OllamaGeneratorClient(
        model="gemma2:9b",
        default_num_ctx=4096,
        num_gpu=999,
        timeout_sec=120.0,
    )
    raw_arbitrator = GeminiArbitratorClient(model_name="gemini-3.5-flash-lite")
    assert raw_arbitrator.base_url == "https://generativelanguage.googleapis.com", (
        f"VI PHẠM: Arbitrator base_url={raw_arbitrator.base_url}, phải là Google Direct!"
    )
    arbitrator_client = CachedArbitratorClient(cache_map=t2_cache, fallback=raw_arbitrator)

    judge_clients = build_judge_clients()
    if not judge_clients:
        raise RuntimeError("Không có Judge client nào (cần GEMINI_PROXY_API_KEY hoặc GEMINI_API_KEY).")
    print(f"[*] Generator: {generator_client.model} (num_ctx={generator_client.default_num_ctx}, T=0.0)")
    print(f"[*] Arbitrator: {raw_arbitrator.model_name} (Google Direct + cache)")
    print(f"[*] Judge clients ưu tiên: {[name for name, _ in judge_clients]}")

    # 4. Nạp log đã chạy để hỗ trợ Resume nguyên tử + cache Judge theo (uid, prediction)
    all_records = load_existing_logs(OUT_LOG_PATH)
    completed_keys = {(r["config_key"], r["uid"]) for r in all_records}
    judge_verdict_cache: Dict[Tuple[str, str], Tuple[bool, str, str]] = {}

    # Nạp thêm cache Judge từ old dev sweep (chỉ khớp chính xác cặp uid + prediction text)
    if os.path.exists(OLD_DEV_DETAILS_PATH):
        with open(OLD_DEV_DETAILS_PATH, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    if r.get("judge_decision") in ("YES", "NO"):
                        judge_verdict_cache[(r["uid"], r["prediction"].strip())] = (
                            bool(r["is_correct"]),
                            r["judge_decision"],
                            "cached_dev_kmin_sweep_proxy",
                        )
    for r in all_records:
        if r.get("judge_decision") in ("YES", "NO"):
            judge_verdict_cache[(r["uid"], r["prediction"].strip())] = (
                bool(r["is_correct"]),
                r["judge_decision"],
                r["judge_source"],
            )
    print(f"[*] Existing B1 records: {len(all_records)} | Judge exact-prediction cache: {len(judge_verdict_cache)}")

    # 5. Danh sách cấu hình chạy:
    # 6 lượt chính (3A): C5 & C6 × N ∈ {10, 15, 20} với K_min=1 (Adaptive-k tự do)
    run_specs: List[Tuple[str, str, LowZoneVariant, int, int]] = []
    for N in (10, 15, 20):
        run_specs.append((f"C5_N{N}_Kmin1", "C5_PROPOSED_V1_STRICT", LowZoneVariant.V1_STRICT_SKIP, N, 1))
        run_specs.append((f"C6_N{N}_Kmin1", "C6_PROPOSED_V2_MACRO", LowZoneVariant.V2_MACRO_ROUTING, N, 1))

    if args.include_optional_kmin3:
        run_specs.append(("C5_N20_Kmin3_OPT", "C5_PROPOSED_V1_STRICT", LowZoneVariant.V1_STRICT_SKIP, 20, 3))
        run_specs.append(("C6_N20_Kmin3_OPT", "C6_PROPOSED_V2_MACRO", LowZoneVariant.V2_MACRO_ROUTING, 20, 3))

    # Cache Generator cho (uid, context_hash) nhằm đo độ trễ thực lần đầu và tái sử dụng
    # khi C6 có ngữ cảnh giống hệt C5 (100% deterministic ở T=0.0), nhưng luôn đo probe thực!
    # LƯU Ý: Để có latency_gen_ms đo thực tế cho từng mốc N ở C5, key cache gồm cả (N, k_min, uid, context_hash)
    # đối với các mốc N khác nhau; chỉ chia sẻ giữa C5 và C6 cùng (N, k_min) khi ngữ cảnh giống hệt nhau 100%.
    gen_cache_same_N: Dict[Tuple[int, int, str, str], Tuple[str, int, int, float]] = {}
    for r in all_records:
        key_g = (r["pool_depth_N"], r["k_min"], r["uid"], r["context_sha256"])
        gen_cache_same_N[key_g] = (
            r["prediction"],
            r["tokens_prompt_generator"],
            r["tokens_completion_generator"],
            r["latency_generation_ms"],
        )

    c5_c6_branch_diff_counts: Dict[str, int] = {}

    def compute_and_save_summary(optional_error: Optional[str] = None) -> Dict[str, Any]:
        by_key: Dict[str, Dict[str, Dict[str, Any]]] = {}
        for r in all_records:
            by_key.setdefault(r["config_key"], {})[r["uid"]] = r

        diffs_map: Dict[str, int] = {}
        for N in (10, 15, 20):
            k5, k6 = f"C5_N{N}_Kmin1", f"C6_N{N}_Kmin1"
            if k5 in by_key and k6 in by_key:
                diffs = [
                    uid for uid in by_key[k5]
                    if (
                        by_key[k5][uid]["gate_decision"] != by_key[k6][uid]["gate_decision"]
                        or by_key[k5][uid]["target_store"] != by_key[k6][uid]["target_store"]
                        or by_key[k5][uid]["context_sha256"] != by_key[k6][uid]["context_sha256"]
                    )
                ]
                diffs_map[f"N{N}_Kmin1"] = len(diffs)

        if "C5_N20_Kmin3_OPT" in by_key and "C6_N20_Kmin3_OPT" in by_key:
            diffs = [
                uid for uid in by_key["C5_N20_Kmin3_OPT"]
                if (
                    by_key["C5_N20_Kmin3_OPT"][uid]["gate_decision"] != by_key["C6_N20_Kmin3_OPT"][uid]["gate_decision"]
                    or by_key["C5_N20_Kmin3_OPT"][uid]["target_store"] != by_key["C6_N20_Kmin3_OPT"][uid]["target_store"]
                    or by_key["C5_N20_Kmin3_OPT"][uid]["context_sha256"] != by_key["C6_N20_Kmin3_OPT"][uid]["context_sha256"]
                )
            ]
            diffs_map["N20_Kmin3_OPT"] = len(diffs)

        payload: Dict[str, Any] = {
            "experiment": "B1_POOL_DEPTH_SWEEP",
            "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "seed": SEED,
            "dataset": DEV_QUESTIONS_PATH,
            "dataset_size": len(dev_questions),
            "sample_ids": sample_ids,
            "notes": {
                "k_probe_locked": 5,
                "delta_s_formula": "s_1 - s_5 (invariant across N)",
                "top_k_semantic": 2,
                "generator": "gemma2:9b (Ollama local, num_ctx=4096, temperature=0.0, num_predict=512)",
                "arbitrator": "gemini-3.5-flash-lite (Google Direct + Dev cache)",
                "judge": "gemini-3.5-flash-lite (temperature=0.0)",
                "double_truncation_bug_note": (
                    "dual_memory_agent.py + retrieval_gating.py contains double truncation "
                    "(truncate_adaptive_k called twice). Kept unmodified in core code for "
                    "reproducibility of prior frozen runs; fixed to single-pass inside this B1 script."
                ),
                "optional_kmin3_error": optional_error,
            },
            "c5_vs_c6_branch_diff_counts": diffs_map,
            "runs": {},
        }
        for ck, *_ in run_specs:
            sub_recs = [r for r in all_records if r["config_key"] == ck]
            if len(sub_recs) == len(dev_questions):
                payload["runs"][ck] = summarize_run(sub_recs, ck)
        with open(OUT_SUMMARY_PATH, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return payload

    optional_err: Optional[str] = None

    for config_key, agent_cfg_name, variant, pool_N, k_min in run_specs:
        is_optional = config_key.endswith("_OPT")
        print("\n" + "=" * 90)
        print(f"BẮT ĐẦU: {config_key} | Mode={agent_cfg_name} | k_probe=5 (LOCKED) | Pool N={pool_N} | K_min={k_min}")
        print("=" * 90)

        gating_cfg = RetrievalGatingConfig(
            tau_low=0.44,
            tau_high=0.48,
            delta_margin=0.02,
            k_probe=5,  # KHÓA CỨNG k_probe=5 để Δs = s_1 - s_5 bất biến 100%
            min_k=k_min,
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
        judge_live_calls = 0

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

                # 1. Chạy Gating với k_probe=5 cố định, TẮT truncation bên trong engine để tránh double-truncation
                gating_res = gating_engine.evaluate(
                    query=query,
                    filter_dict=scope_filter,
                    apply_adaptive_truncation=False,
                )

                # 2. Hậu-RETRIEVE: nới pool Episodic lên N và cắt Adaptive-k ĐÚNG 1 LẦN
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
                            top_k=pool_N,
                            filter_dict=scope_filter,
                        )
                        pool_retrieve_ms = (time.perf_counter() - t_pool_0) * 1000.0
                        scores_N = [round(float(ep.similarity), 6) for ep in pool_eps]
                        k_star, k_final, selected_eps = compute_adaptive_k_single_pass(pool_eps, k_min=k_min)

                    if gating_res.target_store in (TargetMemoryStore.SEMANTIC, TargetMemoryStore.BOTH):
                        scored_gists = semantic_store.retrieve_semantic(
                            query=query,
                            top_k=2,  # top_k_semantic=2 khóa theo code đóng băng
                            session_id=sid,
                            update_hebbian=False,
                        )
                        semantic_gists = [g for g, _ in scored_gists]

                latency_probe_ms = gating_res.latency_total_ms + pool_retrieve_ms

                # 3. Ghép ngữ cảnh y hệt DualMemoryAgent.step() (English eval_mode)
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

                # 4. Sinh câu trả lời qua gemma2:9b (Ollama local, num_ctx=4096, T=0.0)
                gen_cache_key = (pool_N, k_min, uid, ctx_sha)
                gen_reused_from_identical_branch = False
                if gen_cache_key in gen_cache_same_N and agent_cfg_name == "C6_PROPOSED_V2_MACRO":
                    pred, tok_p, tok_c, lat_gen_ms = gen_cache_same_N[gen_cache_key]
                    gen_reused_from_identical_branch = True
                else:
                    pred, tok_p, tok_c, lat_gen_ms = generator_client.generate_response(
                        system_prompt=SYSTEM_PROMPT_EN,
                        user_prompt=user_prompt,
                        max_tokens=512,
                        temperature=0.0,
                    )
                    gen_cache_same_N[gen_cache_key] = (pred, tok_p, tok_c, lat_gen_ms)

                latency_total_ms = latency_probe_ms + lat_gen_ms
                tok_total = gating_res.probe_tokens_in + gating_res.probe_tokens_out + tok_p + tok_c
                token_f1 = compute_token_f1(pred, gold)

                # 5. Chấm điểm bằng LLM Judge (cache theo cặp chính xác uid + prediction)
                j_key = (uid, pred.strip())
                if j_key in judge_verdict_cache:
                    is_correct, verdict, j_source = judge_verdict_cache[j_key]
                    lat_judge_ms = 0.0
                else:
                    time.sleep(0.25)
                    is_correct, verdict, lat_judge_ms, j_source = evaluate_judge_safe(
                        judge_clients=judge_clients,
                        question=query,
                        ground_truth=gold,
                        prediction=pred,
                    )
                    judge_verdict_cache[j_key] = (is_correct, verdict, j_source)
                    judge_live_calls += 1

                record = {
                    "experiment": "B1_POOL_DEPTH_SWEEP",
                    "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "seed": SEED,
                    "config_key": config_key,
                    "agent_config": agent_cfg_name,
                    "pool_depth_N": pool_N,
                    "k_probe_locked": 5,
                    "k_min": k_min,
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
                    "gen_reused_identical_c5_branch": gen_reused_from_identical_branch,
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
                        f"Avg_k: {avg_k_now:.2f} | Last k*={k_star}, k_fin={k_final} | "
                        f"Gate: {gating_res.decision.value:8s} | JudgeLive: {judge_live_calls}",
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
                f"Avg k*(RET)={summ['avg_k_star_on_retrieve']} (k*>5: {summ['k_star_gt_5_count']}) | "
                f"PromptTok={summ['avg_tokens_prompt_generator']} | Time={elapsed_min:.2f}m"
            )
            compute_and_save_summary(optional_error=optional_err)
        except Exception as e:
            save_logs_atomic(OUT_LOG_PATH, all_records)
            if is_optional:
                optional_err = f"Bỏ qua cấu hình phụ {config_key} do lỗi API/Quota: {e}"
                print(f"\n[CẢNH BÁO TÙY CHỌN] {optional_err}\n", flush=True)
                compute_and_save_summary(optional_error=optional_err)
                break
            raise

    summary_payload = compute_and_save_summary(optional_error=optional_err)
    c5_c6_branch_diff_counts = summary_payload["c5_vs_c6_branch_diff_counts"]

    print("\n" + "=" * 105)
    print("TỔNG KẾT B1 — SWEEP POOL DEPTH N ∈ {10, 15, 20} TRÊN DEV 182 CÂU (k_probe=5 LOCKED)")
    print("=" * 105)
    print(f"{'Config':18s} | {'Acc Tổng':14s} | {'Cat1':12s} | {'Cat2':12s} | {'Cat4':12s} | {'Avg k*(RET)':11s} | {'k*>5':6s} | {'Tok(In/Out)':13s}")
    print("-" * 105)
    for k, s in summary_payload["runs"].items():
        c = s["category_accuracy"]
        print(
            f"{k:18s} | "
            f"{s['overall_accuracy_pct']:5.2f}% ({s['correct_questions']:3d}/182) | "
            f"{c['cat_1']['accuracy_pct']:5.2f}% ({c['cat_1']['correct']:2d}/{c['cat_1']['total']:2d}) | "
            f"{c['cat_2']['accuracy_pct']:5.2f}% ({c['cat_2']['correct']:2d}/{c['cat_2']['total']:2d}) | "
            f"{c['cat_4']['accuracy_pct']:5.2f}% ({c['cat_4']['correct']:2d}/{c['cat_4']['total']:2d}) | "
            f"{s['avg_k_star_on_retrieve']:11.3f} | "
            f"{s['k_star_gt_5_count']:6d} | "
            f"{s['avg_tokens_prompt_generator']:5.1f}/{s['avg_tokens_completion_generator']:4.1f}"
        )
    print("-" * 105)
    print(f"C5 vs C6 branch diffs (Macro-Intent): {c5_c6_branch_diff_counts}")
    print(f"Saved logs   : {OUT_LOG_PATH}")
    print(f"Saved summary: {OUT_SUMMARY_PATH}")
    print("=" * 105)


if __name__ == "__main__":
    main()
