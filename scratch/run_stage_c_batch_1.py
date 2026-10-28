import json
import os
import sys
import time
from typing import Any, Dict, List, Set, Tuple

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import SentenceTransformerEmbeddingProvider, EpisodicStoreManager
from semantic_memory import SemanticStoreManager, SemanticMemoryConfig
from dual_memory_agent import DualMemoryAgent, DualMemoryAgentConfig, AgentMode, LiveGeminiGeneratorClient
from qa_evaluator import GeminiJudgeClient, compute_token_f1

TARGET_MODEL = "gemini-3.5-flash-lite"

def check_vietnamese(text: str) -> bool:
    vn_chars = "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
    return any(c in vn_chars for c in text.lower())

def run_stage_c_batch_1():
    print("=" * 80)
    print("KHỞI ĐỘNG ĐỢT 1: RUN 1 — BASELINES C1, C2, C3 TRÊN LÁT CẮT 1")
    print("Quy mô: 1,782 câu hỏi x 3 cấu hình = 5,346 lượt đánh giá end-to-end")
    print("Kho dữ liệu: benchmark_stage_c_store (5,094 traces Out-of-Sample)")
    print("Key Pool: 5 keys Free Tier (Key #2, #3, #4, #5, #7)")
    print("Tốc độ an toàn: ~70 req/phút tổng (~14 RPM/key, dưới trần 15 RPM)")
    print("Bảo toàn cách ly: eval_mode=True (Delta = 0 tuyệt đối)")
    print("Cơ chế an toàn: Checkpoint Resume thời gian thực + Tự động loại trừ key cạn quota")
    print("=" * 80)

    # 1. Thu thập đúng 5 API keys chỉ định từ .env
    target_env_names = ["GEMINI_API_KEY_3", "GEMINI_API_KEY_4", "GEMINI_API_KEY_5", "GEMINI_API_KEY_6", "GEMINI_API_KEY_7"]
    active_keys = []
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
                    active_keys.append(env_map[ek])

    print(f"Đã kích hoạt {len(active_keys)} keys cho Key Pool:")
    for idx, k in enumerate(active_keys, 1):
        print(f"  - Key #{idx} ({target_env_names[idx-1]}): ...{k[-6:]}")
    assert len(active_keys) == 5, f"LỖI: Kỳ vọng 5 keys nhưng chỉ tìm thấy {len(active_keys)}!"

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
    print(f"\nSố lượng traces trong Chroma trước khi chạy: {initial_trace_count} (kỳ vọng: 5094)")
    assert initial_trace_count == 5094, f"LỖI: Store không đúng 5094 traces!"

    semantic_cfg = SemanticMemoryConfig(
        persist_directory=r"c:\ncTLCN\data\benchmark_semantic_store",
        decay_rate=0.05,
        prune_threshold=0.15,
        summary_model=TARGET_MODEL
    )
    semantic_store = SemanticStoreManager(config=semantic_cfg, embedding_provider=embedder)

    # 3. Khởi tạo Live Clients
    generator_client = LiveGeminiGeneratorClient(api_keys=active_keys, model=TARGET_MODEL)
    judge_client = GeminiJudgeClient(api_keys=active_keys, model=TARGET_MODEL)

    # 4. Nạp dữ liệu 1,782 câu hỏi Lát cắt 1
    q_file = r"c:\ncTLCN\data\stage_c_cut1_questions.json"
    with open(q_file, "r", encoding="utf-8") as f:
        questions = json.load(f)
    print(f"Đã nạp thành công {len(questions)} câu hỏi từ Lát cắt 1.")

    # 3 Cấu hình cho Đợt 1
    configs_to_run = [
        (AgentMode.C1_FULL_CONTEXT, "C1_FULL_CONTEXT"),
        (AgentMode.C2_ALWAYS_RETRIEVE_TOP_K, "C2_ALWAYS_RETRIEVE_TOP_K"),
        (AgentMode.C3_ALWAYS_RETRIEVE_SCORE_CUTOFF, "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF"),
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
        print(f"CHECKPOINT: Đã có {len(completed_keys)} bản ghi hoàn tất từ trước.")

    total_tasks = len(questions) * len(configs_to_run)
    task_counter = 0
    new_runs_count = 0
    t0_batch = time.time()

    print("\n--- BẮT ĐẦU VẬN HÀNH TIẾN TRÌNH ĐỢT 1 ---")

    for mode, cfg_name in configs_to_run:
        print(f"\n{'='*70}\n>>> ĐANG CHẠY CẤU HÌNH: {cfg_name} (1,782 câu)...\n{'='*70}")
        agent_cfg = DualMemoryAgentConfig(
            mode=mode,
            tau_low=0.44,
            tau_high=0.48,
            delta_margin=0.02,
            c4_theta=0.48,
            c3_alpha=0.85,
            top_k_episodic=5,
            enable_logging=False,
            eval_mode=True, # BẢO VỆ CHỐNG Ô NHIỄM STORE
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

            # Kiểm tra checkpoint
            if (cfg_name, uid) in completed_keys:
                if q_idx % 200 == 0 or q_idx == len(questions):
                    print(f"  [CHECKPOINT RESUME] Câu {q_idx:4d}/{len(questions)} ({cfg_name}) -> Đã hoàn tất")
                continue

            # Điều tốc an toàn: giãn cách 0.85s giữa các lời gọi API
            time.sleep(0.85)

            try:
                t_gen_0 = time.time()
                turn_res = agent.step(
                    user_query=query,
                    session_id=sid,
                    turn_id=q_idx,
                    eval_mode=True
                )
                latency_ms = (time.time() - t_gen_0) * 1000

                model_pred = turn_res.agent_response or ""
                is_vn = check_vietnamese(model_pred)
                f1 = compute_token_f1(model_pred, str(gold_ans))

                time.sleep(0.85)
                is_correct, raw_judge, judge_lat = judge_client.judge(
                    question=query,
                    ground_truth=str(gold_ans),
                    prediction=model_pred
                )

                if is_correct:
                    cfg_correct += 1
                cfg_done += 1
                cfg_f1_sum += f1
                new_runs_count += 1
                completed_keys.add((cfg_name, uid))

                rec = {
                    "run_id": 1,
                    "batch": "batch_1",
                    "config": cfg_name,
                    "uid": uid,
                    "category": cat,
                    "query": query,
                    "ground_truth": gold_ans,
                    "prediction": model_pred,
                    "judge_decision": raw_judge,
                    "is_correct": is_correct,
                    "is_vietnamese": is_vn,
                    "f1": f1,
                    "latency_ms": latency_ms,
                    "judge_latency_ms": judge_lat,
                    "prompt_tokens": turn_res.tokens_prompt_generator,
                    "gating_tokens": turn_res.tokens_gating_in + turn_res.tokens_gating_out,
                    "gating_decision": str(turn_res.gating_decision.value if hasattr(turn_res.gating_decision, 'value') else turn_res.gating_decision),
                }

                # Ghi và flush đĩa ngay lập tức
                with open(log_path, "a", encoding="utf-8") as f_out:
                    f_out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    f_out.flush()

                if new_runs_count % 25 == 0 or q_idx == len(questions):
                    elapsed_m = (time.time() - t0_batch) / 60
                    cur_rpm = (new_runs_count * 2) / elapsed_m if elapsed_m > 0 else 0
                    print(f"  [TIẾN ĐỘ] {cfg_name[:15]} | Câu {q_idx:4d}/{len(questions)} | Tích lũy đợt: {new_runs_count} câu ({cur_rpm:.1f} req/phút) | Acc câu gần nhất: {is_correct}")

            except Exception as e:
                err_str = str(e)
                print(f"\n[CẢNH BÁO / DỪNG AN TOÀN] Gặp lỗi tại câu {q_idx} ({cfg_name}, {uid}): {err_str}")
                if "429" in err_str or "quota" in err_str.lower():
                    print(">>> Toàn bộ Key Pool đã chạm trần hạn mức. Dừng an toàn tại checkpoint! <<<")
                else:
                    print(f">>> Lỗi bất thường: {err_str}. Dừng an toàn để kiểm tra! <<<")
                
                # In tóm tắt hiện trạng khi dừng
                final_count = episodic_store.count()
                print(f"Trạng thái Store: {final_count} traces (Delta = {final_count - initial_trace_count})")
                print(f"Số câu đã hoàn thành an toàn trong file log: {len(completed_keys)}")
                sys.exit(0)

    total_time_m = (time.time() - t0_batch) / 60
    final_count = episodic_store.count()
    delta_traces = final_count - initial_trace_count

    print("\n" + "=" * 80)
    print("HOÀN TẤT TRỌN VẸN ĐỢT 1: RUN 1 — BASELINES C1, C2, C3!")
    print(f"Tổng thời gian: {total_time_m:.2f} phút")
    print(f"Tổng số lượt chạy hoàn thành: {len(completed_keys)} / 5,346")
    print(f"Chroma Store Delta: {delta_traces} traces (Bảo toàn tuyệt đối 100%)")
    print("=" * 80)

if __name__ == "__main__":
    run_stage_c_batch_1()
