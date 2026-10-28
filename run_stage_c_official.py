"""
Script: run_stage_c_official.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
Thực hiện: Giai đoạn C — Đợt 1 (Run 1: C1, C2, C3)
Mô hình Generator: gemma2:9b (Ollama Local, GPU Laptop RTX 4060)
Mô hình Judge: gemini-3.5-flash-lite (Rotated Key Pool)
Tuân thủ nghiêm ngặt 11 quy tắc nghiên cứu trong QUY_TAC_NGHIEN_CUU_AGENT.md.
"""

import argparse
import json
import os
import sys
import time
from typing import Any, Dict, List, Set, Tuple

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import SentenceTransformerEmbeddingProvider, EpisodicStoreManager
from semantic_memory import SemanticStoreManager, SemanticMemoryConfig
from dual_memory_agent import DualMemoryAgent, DualMemoryAgentConfig, AgentMode, OllamaGeneratorClient
from qa_evaluator import GeminiJudgeClient, compute_token_f1

TARGET_GENERATOR_MODEL = "gemma2:9b"
TARGET_JUDGE_MODEL = "gemini-3.5-flash-lite"

def check_vietnamese(text: str) -> bool:
    vn_chars = "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
    return any(c in vn_chars for c in text.lower())

def run_stage_c_official(smoke_limit: int = 0, skip_judge: bool = True):
    print("=" * 80)
    print("KHỞI ĐỘNG GIAI ĐOẠN C: ĐỢT 1 (RUN 1 — C1, C2, C3)")
    if smoke_limit > 0:
        print(f"*** CHẾ ĐỘ SMOKE TEST KIỂM ĐỊNH QUY TRÌNH: Giới hạn {smoke_limit} câu đầu ***")
    else:
        print("QUY MÔ CHÍNH THỨC: 1,782 câu hỏi x 3 cấu hình = 5,346 lượt đánh giá end-to-end")
    if skip_judge:
        print("*** CHIẾN LƯỢC: CHẠY GENERATOR OFFLINE TRƯỚC (Bỏ qua LLM Judge để tránh HTTP 429) ***")
        print("    -> Toàn bộ câu trả lời sẽ được lưu và chấm LLM Judge bù sau khi quota reset.")
    print(f"Mô hình Generator: {TARGET_GENERATOR_MODEL} (Ollama Local | C1: num_ctx=6144 | C2-C3: num_ctx=2048 | num_predict=512)")
    print(f"Mô hình Judge: {TARGET_JUDGE_MODEL} ({'TẮT TẠM THỜI' if skip_judge else 'Google AI Studio Key Pool'})")
    print("Kho dữ liệu: benchmark_stage_c_store (5,094 traces Out-of-Sample)")
    print("Bảo toàn cách ly: eval_mode=True (Delta = 0 tuyệt đối)")
    print("Checkpoint: data/stage_c_run1_results.jsonl (Ghi đĩa & Flush tức thời từng câu)")
    print("=" * 80)

    # 1. Thu thập API keys từ .env cho LLM Judge
    target_env_names = ["GEMINI_API_KEY_3", "GEMINI_API_KEY_4", "GEMINI_API_KEY_5", "GEMINI_API_KEY_6", "GEMINI_API_KEY_7"]
    judge_keys = []
    if os.path.exists(".env"):
        with open(".env", "r", encoding="utf-8") as f:
            env_map = {}
            for line in f:
                line_s = line.strip()
                if "=" in line_s:
                    k, v = line_s.split("=", 1)
                    env_map[k.strip()] = v.strip().strip('"').strip("'")
            for ek in target_env_names:
                if ek in env_map and env_map[ek]:
                    judge_keys.append(env_map[ek])

    print(f"Đã kích hoạt {len(judge_keys)} keys cho LLM Judge Key Pool:")
    for idx, k in enumerate(judge_keys, 1):
        print(f"  - Judge Key #{idx} ({target_env_names[idx-1]}): ...{k[-6:]}")
    assert len(judge_keys) >= 2, "LỖI: Không đủ keys khả dụng cho Judge!"

    # 2. Khởi tạo Stores
    store_path = r"c:\ncTLCN\data\benchmark_stage_c_store"
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    episodic_store = EpisodicStoreManager(
        persist_directory=store_path,
        collection_name="locomo_stage_c_traces",
        backend="chroma",
        embedding_provider=embedder,
    )
    initial_trace_count = episodic_store.count()
    print(f"\nSố lượng traces ban đầu trong Chroma: {initial_trace_count} (kỳ vọng: 5094)")
    assert initial_trace_count == 5094, f"LỖI: Store có {initial_trace_count} traces, không phải 5094!"

    semantic_cfg = SemanticMemoryConfig(
        persist_directory=r"c:\ncTLCN\data\benchmark_semantic_store",
        decay_rate=0.05,
        prune_threshold=0.15,
        summary_model=TARGET_JUDGE_MODEL
    )
    semantic_store = SemanticStoreManager(config=semantic_cfg, embedding_provider=embedder)

    # 3. Khởi tạo Generator (Ollama Local) và Judge (Gemini)
    generator_client = OllamaGeneratorClient(
        endpoint_url="http://localhost:11434/api/generate",
        model=TARGET_GENERATOR_MODEL,
        default_num_ctx=2048,
        num_gpu=999,
        max_retries=3,
        timeout_sec=120.0,
    )
    judge_client = GeminiJudgeClient(api_keys=judge_keys, model=TARGET_JUDGE_MODEL, timeout_sec=35.0)

    # 4. Nạp 1,782 câu hỏi Lát cắt 1
    q_file = r"c:\ncTLCN\data\stage_c_cut1_questions.json"
    with open(q_file, "r", encoding="utf-8") as f:
        questions = json.load(f)
    print(f"Đã nạp thành công {len(questions)} câu hỏi từ Lát cắt 1.")

    if smoke_limit > 0:
        questions = questions[:smoke_limit]
        print(f"-> Chế độ Smoke Test: Chỉ lấy {len(questions)} câu hỏi.")

    # 3 Cấu hình chính thức của Đợt 1
    configs_to_run = [
        (AgentMode.C1_FULL_CONTEXT, "C1_FULL_CONTEXT", 6144),
        (AgentMode.C2_ALWAYS_RETRIEVE_TOP_K, "C2_ALWAYS_RETRIEVE_TOP_K", 2048),
        (AgentMode.C3_ALWAYS_RETRIEVE_SCORE_CUTOFF, "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF", 2048),
    ]

    log_path = r"c:\ncTLCN\data\stage_c_run1_results.jsonl"
    completed_keys: Set[Tuple[str, str]] = set()

    if os.path.exists(log_path):
        with open(log_path, "r", encoding="utf-8") as f_in:
            for line in f_in:
                if line.strip():
                    try:
                        rec = json.loads(line.strip())
                        completed_keys.add((rec["config"], rec["uid"]))
                    except Exception:
                        pass
        print(f"CHECKPOINT: Đã có {len(completed_keys)} bản ghi hoàn tất hợp lệ trong file mới.")

    total_tasks = len(questions) * len(configs_to_run)
    task_counter = 0
    new_runs_count = 0
    t0_batch = time.time()

    print("\n--- BẮT ĐẦU VẬN HÀNH TIẾN TRÌNH ĐỢT 1 ---")

    for mode, cfg_name, num_ctx in configs_to_run:
        print(f"\n{'='*75}\n>>> ĐANG CHẠY CẤU HÌNH: {cfg_name} (num_ctx={num_ctx}, {len(questions)} câu)...\n{'='*75}")
        
        # Thiết lập đúng num_ctx cho cấu hình (6144 cho C1, 2048 cho C2-C3)
        generator_client.set_num_ctx(num_ctx)

        agent_cfg = DualMemoryAgentConfig(
            mode=mode,
            tau_low=0.44,
            tau_high=0.48,
            delta_margin=0.02,
            c4_theta=0.48,
            c3_alpha=0.85,
            top_k_episodic=5,
            enable_logging=False,
            eval_mode=True,  # BẢO VỆ CHỐNG Ô NHIỄM STORE
        )
        agent = DualMemoryAgent(
            episodic_store=episodic_store,
            semantic_store=semantic_store,
            generator_client=generator_client,
            config=agent_cfg
        )

        cfg_correct = 0
        cfg_done = 0
        cfg_f1_sum = 0.0

        for q_idx, q in enumerate(questions, 1):
            task_counter += 1
            uid = q["uid"]
            query = q["question"]
            gold_ans = q["ground_truth"]
            cat = q["category"]
            sid = q.get("sample_id", "conv-41")

            # 1. Kiểm tra checkpoint resume
            if (cfg_name, uid) in completed_keys:
                if q_idx % 50 == 0 or q_idx == len(questions):
                    print(f"  [CHECKPOINT RESUME] Câu {q_idx:4d}/{len(questions)} ({cfg_name}) -> Đã hoàn tất từ trước")
                continue

            # 2. Sinh câu trả lời qua Agent (Ollama gemma2:9b)
            # Cơ chế retry tại chỗ tối đa 3 lần
            turn_res = None
            pred_ans = ""
            latency_ms = 0.0
            
            for gen_attempt in range(1, 4):
                try:
                    t_gen_0 = time.time()
                    turn_res = agent.step(
                        user_query=query,
                        session_id=sid,
                        turn_id=q_idx,
                        eval_mode=True
                    )
                    latency_ms = (time.time() - t_gen_0) * 1000
                    pred_ans = turn_res.agent_response or ""
                    break
                except Exception as gen_err:
                    print(f"    [Retry Generator] Câu {q_idx} ({cfg_name}) lỗi: {gen_err}. Thử lại lần {gen_attempt}/3 sau 5s...")
                    time.sleep(5.0)

            if turn_res is None or not pred_ans:
                print(f"    [CẢNH BÁO] Câu {q_idx} ({cfg_name}) không thể sinh sau 3 lần. Ghi nhận lỗi rỗng an toàn.")
                pred_ans = "ERROR: GENERATION_FAILED"

            is_vn = check_vietnamese(pred_ans)
            f1 = compute_token_f1(pred_ans, str(gold_ans))

            # 3. Đánh giá ngữ nghĩa qua LLM Judge
            is_correct, raw_judge, judge_lat = False, "PENDING_OFFLINE_EVAL", 0.0
            if not skip_judge:
                # Nghỉ 0.5s để bảo vệ RPM của Gemini Judge Key Pool
                time.sleep(0.5)
                try:
                    is_correct, raw_judge, judge_lat = judge_client.judge(
                        question=query,
                        ground_truth=str(gold_ans),
                        prediction=pred_ans
                    )
                except Exception as judge_err:
                    print(f"    [Judge Warning] Lỗi Judge tại câu {q_idx}: {judge_err}")
                    raw_judge = f"ERROR: {judge_err}"
            else:
                # Chế độ chạy Offline-first: Tạm thời không gọi Judge qua mạng, để chấm sau
                pass

            if is_correct:
                cfg_correct += 1
            cfg_done += 1
            cfg_f1_sum += f1
            new_runs_count += 1
            completed_keys.add((cfg_name, uid))

            # 4. Ghi bản ghi chuẩn hóa vào checkpoint
            rec = {
                "run_id": 1,
                "batch": "batch_1",
                "config": cfg_name,
                "uid": uid,
                "category": cat,
                "query": query,
                "ground_truth": gold_ans,
                "prediction": pred_ans,
                "judge_decision": raw_judge,
                "is_correct": is_correct,
                "is_vietnamese": is_vn,
                "f1": f1,
                "latency_ms": latency_ms,
                "judge_latency_ms": judge_lat,
                "prompt_tokens": turn_res.tokens_prompt_generator if turn_res else 0,
                "gating_tokens": (turn_res.tokens_gating_in + turn_res.tokens_gating_out) if turn_res else 0,
                "gating_decision": str(turn_res.gating_decision.value if hasattr(turn_res.gating_decision, 'value') else turn_res.gating_decision) if turn_res else "ERROR",
                "model": TARGET_GENERATOR_MODEL,
                "num_ctx": num_ctx,
            }

            # Ghi và flush đĩa ngay lập tức
            with open(log_path, "a", encoding="utf-8") as f_out:
                f_out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f_out.flush()

            curr_acc = (cfg_correct / cfg_done) * 100.0 if cfg_done > 0 else 0.0
            curr_f1 = (cfg_f1_sum / cfg_done) if cfg_done > 0 else 0.0
            elapsed_m = (time.time() - t0_batch) / 60
            cur_rpm = new_runs_count / elapsed_m if elapsed_m > 0 else 0

            print(f"  [{cfg_name[:7]}] #{q_idx:4d}/{len(questions)} | Acc: {curr_acc:5.1f}% | F1: {curr_f1:.4f} | Tok: {rec['prompt_tokens']} | {dur_str(latency_ms)} | {rec['prediction'][:45]}... ({cur_rpm:.1f} câu/phút)")

    total_time_m = (time.time() - t0_batch) / 60
    final_count = episodic_store.count()
    delta_traces = final_count - initial_trace_count

    print("\n" + "=" * 80)
    print("HOÀN TẤT TIẾN TRÌNH!")
    print(f"Tổng thời gian: {total_time_m:.2f} phút")
    print(f"Tổng số bản ghi hoàn tất: {len(completed_keys)}")
    print(f"Chroma Store Delta: {delta_traces} traces (Bảo toàn cách ly 100%)")
    print("=" * 80)

def dur_str(ms: float) -> str:
    return f"{ms/1000.0:.2f}s"

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke-test", type=int, default=0, help="Số câu chạy smoke test (0 = chạy full)")
    parser.add_argument("--enable-judge", action="store_true", help="Bật LLM Judge trực tiếp (mặc định tắt để chạy Generator offline trước)")
    args = parser.parse_args()
    run_stage_c_official(smoke_limit=args.smoke_test, skip_judge=not args.enable_judge)
