"""
Script: scratch/sweep_dev_kmin.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích:
- Hiệu chuẩn K_min của thuật toán Adaptive-k Truncation trên tập Dev 182 câu LoCoMo
- Đánh giá end-to-end QA Accuracy thật bằng Gemma 2 9B (Generator) và Gemini 3.5 Flash Lite (Judge)
- Quét các giá trị K_min in {1, 2, 3, 5} (K_min=1 là baseline cũ; K_min=5 là mốc trần không cắt gọt)
- Đo lường chi tiết: QA Accuracy tổng thể, Accuracy từng Category (1 đến 5),
  số đoạn trích trung bình (K_avg), số lượng token prompt trung bình, và độ trễ.
- Tuân thủ Mục 4 QUY_TAC: Hiệu chuẩn trên Dev, không nhìn dữ liệu Test, cố định mọi biến khác.
"""

import json
import os
import re
import sys
import time
from typing import Dict, List, Any, Tuple

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import SentenceTransformerEmbeddingProvider, EpisodicStoreManager
from semantic_memory import SemanticStoreManager, SemanticMemoryConfig
from dual_memory_agent import DualMemoryAgent, DualMemoryAgentConfig, AgentMode, OllamaGeneratorClient
from retrieval_gating import ArbitratorLLMClient, GeminiArbitratorClient
from qa_evaluator import GeminiProxyJudgeClient

class CachedArbitratorClient(ArbitratorLLMClient):
    """
    Arbitrator Client sử dụng cache phán quyết Tầng 2 đã đánh giá chuẩn xác ở K_min=1
    để bảo đảm 100% tính nhất quán (Mục 4 QUY_TAC: chỉ thay đổi K_min, giữ nguyên quyết định Gating)
    và triệt tiêu hoàn toàn rủi ro nghẽn mạng/timeout của API bên ngoài.
    """
    def __init__(self, cache_map: Dict[str, str], fallback: ArbitratorLLMClient):
        self.cache_map = cache_map
        self.fallback = fallback

    def evaluate(self, prompt: str) -> Tuple[str, int, int, float]:
        for q_text, decision in self.cache_map.items():
            if q_text in prompt:
                return decision, len(prompt) // 4, 1, 15.0
        return self.fallback.evaluate(prompt)

def evaluate_judge_safe(judge_client: GeminiProxyJudgeClient, question: str, ground_truth: str, prediction: str, max_retries: int = 4):
    """Chấm câu trả lời với regex word-boundary và retry an toàn."""
    for attempt in range(1, max_retries + 1):
        try:
            _, raw_text, lat_ms = judge_client.judge(
                question=question,
                ground_truth=ground_truth,
                prediction=prediction
            )
            cleaned = raw_text.strip().upper()
            has_yes = bool(re.search(r"\bYES\b|\[YES\]", cleaned))
            has_no = bool(re.search(r"\bNO\b|\[NO\]", cleaned))
            if has_yes and not has_no:
                return True, "YES", lat_ms
            elif has_no and not has_yes:
                return False, "NO", lat_ms
            else:
                time.sleep(1.5)
        except Exception as e:
            time.sleep(2.0)
    return False, "UNKNOWN", 0.0

def run_dev_kmin_sweep():
    print("=" * 90)
    print("QUÉT HIỆU CHUẨN K_MIN TRÊN TẬP DEV 182 CÂU LOCOMO (END-TO-END QA ACCURACY)")
    print("=" * 90)

    # 1. Nạp 182 câu Dev
    dev_path = r"c:\ncTLCN\data\benchmark_dev_182_questions.json"
    with open(dev_path, "r", encoding="utf-8") as f:
        dev_questions = json.load(f)
    print(f"[*] Đã nạp {len(dev_questions)} câu hỏi tập Dev.")

    # 2. Khởi tạo Episodic Dev Store và Semantic Store
    dev_store_dir = r"c:\ncTLCN\data\benchmark_dev_store"
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    episodic_store = EpisodicStoreManager(
        persist_directory=dev_store_dir,
        collection_name="dev_episodic_traces",
        backend="chroma",
        embedding_provider=embedder,
    )
    semantic_cfg = SemanticMemoryConfig(persist_directory=r"c:\ncTLCN\data\benchmark_semantic_store")
    semantic_store = SemanticStoreManager(config=semantic_cfg, embedding_provider=embedder)

    print(f"[*] Chroma Dev store có {episodic_store.count()} traces.")

    # 3. Nạp kết quả chi tiết đã có của K_min=1 từ data/dev_kmin_sweep_details.jsonl nếu có
    out_details_path = r"c:\ncTLCN\data\dev_kmin_sweep_details.jsonl"
    out_summary_path = r"c:\ncTLCN\data\dev_kmin_sweep_summary.json"

    detailed_records: List[Dict[str, Any]] = []
    summary_results: Dict[str, Any] = {}
    t2_cache: Dict[str, str] = {}
    skip_cache: Dict[str, Dict[str, Any]] = {}

    if os.path.exists(out_summary_path):
        with open(out_summary_path, "r", encoding="utf-8") as f:
            summary_results = json.load(f)
        print(f"[*] Đã nạp summary có sẵn: {list(summary_results.keys())}")

    if os.path.exists(out_details_path):
        with open(out_details_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    detailed_records.append(r)
                    if r.get("k_min") == 1:
                        if r.get("tier_used") == 2:
                            dec = "YES" if r.get("gating_decision") == "RETRIEVE" else "NO"
                            t2_cache[r["query"]] = dec
                        if r.get("gating_decision") == "SKIP":
                            skip_cache[r["uid"]] = {
                                "is_correct": r["is_correct"],
                                "verdict": r["judge_decision"],
                                "prediction": r["prediction"],
                                "lat_judge": 0.0,
                                "p_tokens": r["prompt_tokens"],
                                "lat_gen": r["latency_gen_ms"],
                            }

        print(f"[*] Đã nạp {len(detailed_records)} bản ghi chi tiết từ file.")
        print(f"[*] Đã trích xuất {len(t2_cache)} phán quyết Tầng 2 Arbitrator chuẩn vào cache.")
        print(f"[*] Đã trích xuất {len(skip_cache)} phán quyết câu SKIP vào cache.")

    # 4. Khởi tạo LLM Generator (Ollama gemma2:9b) và Trọng tài / Judge
    generator_client = OllamaGeneratorClient(model="gemma2:9b", default_num_ctx=2048)
    raw_arbitrator = GeminiArbitratorClient()
    cached_arbitrator = CachedArbitratorClient(cache_map=t2_cache, fallback=raw_arbitrator)
    judge_client = GeminiProxyJudgeClient(timeout_sec=35.0)

    print(f"[*] Generator Model: {generator_client.model} (local GPU RTX 4060)")
    print(f"[*] Judge Model: {judge_client.model} (Proxy shopaikey)")

    # 5. Danh sách các giá trị K_min cần quét: 1, 2, 3, 5
    k_min_candidates = [1, 2, 3, 5]

    for k_val in k_min_candidates:
        k_key = f"K_min_{k_val}"
        if k_key in summary_results:
            print(f"\n[*] Bỏ qua {k_key} vì đã hoàn tất trước đó: Acc = {summary_results[k_key]['overall_accuracy_pct']}%.")
            continue

        print("\n" + "#" * 90)
        print(f"--- ĐANG CHẠY C5_PROPOSED_V1_STRICT VỚI K_MIN = {k_val} (182 CÂU DEV) ---")
        print("#" * 90)

        cfg = DualMemoryAgentConfig(
            mode=AgentMode.C5_PROPOSED_V1_STRICT,
            tau_low=0.44,
            tau_high=0.48,
            delta_margin=0.02,
            adaptive_k_min=k_val,
            top_k_episodic=5,
            eval_mode=True,
            enable_logging=False,
        )
        agent = DualMemoryAgent(
            episodic_store=episodic_store,
            semantic_store=semantic_store,
            generator_client=generator_client,
            arbitrator_client=cached_arbitrator,
            config=cfg,
        )

        correct_count = 0
        total_count = 0
        cat_correct = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
        cat_total = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
        retrieved_counts: List[int] = []
        prompt_tokens_list: List[int] = []
        latencies_gen: List[float] = []

        t_start_k = time.time()

        for idx, q_item in enumerate(dev_questions, 1):
            uid = q_item["uid"]
            query = q_item["question"]
            gold = q_item["ground_truth"]
            cat = q_item["category"]
            sid = q_item["sample_id"]
            turn_id = q_item["turn_id"]

            cat_total[cat] += 1
            total_count += 1

            # Kiểm tra nếu câu này đã biết là SKIP từ cache K_min=1
            if uid in skip_cache:
                c_data = skip_cache[uid]
                is_correct = c_data["is_correct"]
                verdict = c_data["verdict"]
                pred = c_data["prediction"]
                k_retrieved = 0
                p_tokens = c_data["p_tokens"]
                lat_gen = c_data["lat_gen"]
                gate_dec = "SKIP"
                s1_val = 0.0
                delta_s_val = 0.0
                t_used = 1
            else:
                # Chạy Agent Step thật cho các câu RETRIEVE
                step_res = agent.step(
                    user_query=query,
                    session_id=sid,
                    turn_id=turn_id,
                    eval_mode=True,
                )

                gate_dec = step_res.gating_decision.value
                pred = step_res.agent_response
                k_retrieved = step_res.episodes_retrieved_count
                p_tokens = step_res.tokens_prompt_generator
                lat_gen = step_res.latency_generation_ms
                s1_val = step_res.s_1
                delta_s_val = step_res.delta_s
                t_used = step_res.tier_used

                # Chấm Judge
                time.sleep(0.35) # Rate-limiting an toàn cho Judge Proxy
                is_correct, verdict, lat_judge = evaluate_judge_safe(
                    judge_client=judge_client,
                    question=query,
                    ground_truth=gold,
                    prediction=pred,
                )

            retrieved_counts.append(k_retrieved)
            prompt_tokens_list.append(p_tokens)
            latencies_gen.append(lat_gen)

            if is_correct:
                correct_count += 1
                cat_correct[cat] += 1

            # Ghi log chi tiết bản ghi
            detailed_records.append({
                "k_min": k_val,
                "uid": uid,
                "category": cat,
                "sample_id": sid,
                "query": query,
                "ground_truth": gold,
                "prediction": pred,
                "gating_decision": gate_dec,
                "tier_used": t_used,
                "s_1": round(s1_val, 4),
                "delta_s": round(delta_s_val, 4),
                "episodes_retrieved": k_retrieved,
                "prompt_tokens": p_tokens,
                "latency_gen_ms": round(lat_gen, 1),
                "judge_decision": verdict,
                "is_correct": is_correct,
            })

            if idx % 20 == 0 or idx == len(dev_questions):
                cur_acc = (correct_count / total_count) * 100
                avg_k = sum(retrieved_counts) / len(retrieved_counts)
                print(
                    f"  [K_min={k_val}] {idx:3d}/182 | "
                    f"Acc: {cur_acc:5.2f}% ({correct_count}/{total_count}) | "
                    f"Avg_K: {avg_k:.2f} | Last K: {k_retrieved} | "
                    f"Gate: {gate_dec:8s} | Judge: {verdict:3s}",
                    flush=True
                )

        # Tổng kết cho cấu hình K_min hiện tại
        elapsed_min = (time.time() - t_start_k) / 60.0
        final_acc = (correct_count / total_count) * 100
        avg_k = sum(retrieved_counts) / len(retrieved_counts)
        avg_tokens = sum(prompt_tokens_list) / len(prompt_tokens_list)
        avg_lat = sum(latencies_gen) / len(latencies_gen)

        cat_acc_breakdown = {}
        for c in sorted(cat_total.keys()):
            tot_c = cat_total[c]
            cor_c = cat_correct[c]
            acc_c = (cor_c / tot_c) * 100 if tot_c > 0 else 0.0
            cat_acc_breakdown[f"cat_{c}"] = {
                "correct": cor_c,
                "total": tot_c,
                "accuracy_pct": round(acc_c, 2),
            }

        summary_results[k_key] = {
            "k_min": k_val,
            "total_questions": total_count,
            "correct_questions": correct_count,
            "overall_accuracy_pct": round(final_acc, 2),
            "avg_retrieved_episodes": round(avg_k, 2),
            "avg_prompt_tokens": round(avg_tokens, 1),
            "avg_generation_latency_ms": round(avg_lat, 1),
            "elapsed_minutes": round(elapsed_min, 2),
            "category_accuracy": cat_acc_breakdown,
        }

        print("\n" + "-" * 70)
        print(f"KẾT QUẢ K_MIN = {k_val}:")
        print(f"  - Overall QA Accuracy : {final_acc:5.2f}% ({correct_count}/{total_count})")
        print(f"  - Chunks trung bình   : {avg_k:.2f} đoạn trích")
        print(f"  - Prompt Tokens TB    : {avg_tokens:.1f} tokens")
        print(f"  - Thời gian chạy      : {elapsed_min:.2f} phút")
        for c in sorted(cat_total.keys()):
            c_info = cat_acc_breakdown[f"cat_{c}"]
            print(f"    * Category {c}: {c_info['accuracy_pct']:5.2f}% ({c_info['correct']}/{c_info['total']})")
        print("-" * 70)

        # Lưu checkpoint kết quả sau mỗi K_min
        with open(out_summary_path, "w", encoding="utf-8") as f:
            json.dump(summary_results, f, ensure_ascii=False, indent=2)

        with open(out_details_path, "w", encoding="utf-8") as f:
            for r in detailed_records:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print("\n" + "=" * 90)
    print("HOÀN TẤT TOÀN BỘ QUÁ TRÌNH QUÉT K_MIN TRÊN TẬP DEV!")
    print("BẢNG ĐỐI CHIẾU ĐÁNH ĐỔI (TRADE-OFF MATRIX):")
    print("-" * 90)
    print(f"{'Cấu hình':12s} | {'Overall Acc':12s} | {'Avg Chunks':10s} | {'Prompt Tokens':14s} | {'Cat 1 (Multi)':14s} | {'Cat 2 (Time)':13s} | {'Cat 4 (Fact)':13s} | {'Cat 5 (Adv)':12s}")
    print("-" * 90)
    for k_val in k_min_candidates:
        s = summary_results.get(f"K_min_{k_val}")
        if not s:
            continue
        c = s["category_accuracy"]
        print(
            f"K_min = {k_val:<5d} | "
            f"{s['overall_accuracy_pct']:5.2f}% ({s['correct_questions']:3d}/{s['total_questions']:3d}) | "
            f"{s['avg_retrieved_episodes']:5.2f}     | "
            f"{s['avg_prompt_tokens']:6.1f} tokens  | "
            f"{c['cat_1']['accuracy_pct']:5.2f}% ({c['cat_1']['correct']:2d}/{c['cat_1']['total']:2d})  | "
            f"{c['cat_2']['accuracy_pct']:5.2f}% ({c['cat_2']['correct']:2d}/{c['cat_2']['total']:2d}) | "
            f"{c['cat_4']['accuracy_pct']:5.2f}% ({c['cat_4']['correct']:2d}/{c['cat_4']['total']:2d}) | "
            f"{c['cat_5']['accuracy_pct']:5.2f}% ({c['cat_5']['correct']:2d}/{c['cat_5']['total']:2d})"
        )
    print("=" * 90)

if __name__ == "__main__":
    run_dev_kmin_sweep()
