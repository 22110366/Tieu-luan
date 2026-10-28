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
from qa_evaluator import GeminiJudgeClient, compute_token_f1, sample_for_human_verification

TARGET_MODEL = "gemini-3.5-flash-lite"

def run_stage_b():
    api_keys = []
    env_keys = ["GEMINI_API_KEY", "GEMINI_API_KEY_1", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GEMINI_API_KEY_4", "GEMINI_API_KEY_5", "GEMINI_API_KEY_6"]
    for ek in env_keys:
        v = os.environ.get(ek)
        if v and v.strip() and v.strip() not in api_keys:
            api_keys.append(v.strip())

    if os.path.exists(".env"):
        with open(".env", "r", encoding="utf-8") as f:
            for line in f:
                line_s = line.strip()
                if "=" in line_s and any(line_s.startswith(ek + "=") for ek in env_keys):
                    val = line_s.split("=", 1)[1].strip().strip('"').strip("'")
                    if val and val not in api_keys:
                        api_keys.append(val)

    if not api_keys:
        print("LỖI: Chưa có GEMINI_API_KEY hợp lệ nào được cấu hình trong .env hoặc môi trường!")
        print("Vui lòng cấu hình GEMINI_API_KEY (hoặc GEMINI_API_KEY_1, _2, ...) trong .env trước khi chạy.")
        sys.exit(1)

    # Tiền kiểm tra nhanh: LOẠI BỎ HẲN các key bị lỗi (429, 403) ra khỏi vòng xoay
    print("Đang tiền kiểm tra xác nhận trạng thái hoạt động của các Key...")
    import requests
    active_keys = []
    for idx, k in enumerate(api_keys, 1):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{TARGET_MODEL}:generateContent?key={k}"
        try:
            r = requests.post(
                url,
                json={"contents": [{"parts": [{"text": "OK"}]}]},
                headers={"Content-Type": "application/json"},
                timeout=15.0
            )
            if r.status_code == 200:
                print(f"  [XÁC NHẬN OK] Key #{idx} (...{k[-6:]}): HTTP 200 -> Đưa vào Key Pool")
                active_keys.append(k)
            else:
                print(f"  [LOẠI BỎ] Key #{idx} (...{k[-6:]}): HTTP {r.status_code} -> Loại khỏi vòng xoay")
        except Exception as e:
            print(f"  [LOẠI BỎ] Key #{idx} (...{k[-6:]}): Exception ({e}) -> Loại khỏi vòng xoay")

    if not active_keys:
        print("LỖI: Không có API key nào hoạt động được để chạy benchmark!")
        sys.exit(1)

    print(f"Tổng số Key thực sự khả dụng sẵn sàng vận hành: {len(active_keys)} keys.")
    api_keys = active_keys

    print("=" * 80)
    print("KHỞI ĐỘNG GIAI ĐOẠN B: END-TO-END QA GENERATION & BENCHMARK")
    print(f"Phạm vi chính thức: 6 Cấu hình trên Draw 42 (N=200 câu)")
    print(f"Mô hình Generator & Judge đã chuẩn hóa: {TARGET_MODEL}")
    print("Cơ chế an toàn: Checkpoint Resume từng câu + Exponential Backoff")
    print("=" * 80)

    # 1. Nạp dữ liệu Draw 42
    meta_path = r"c:\ncTLCN\data\benchmark_test_draws_metadata.json"
    with open(meta_path, "r", encoding="utf-8") as f:
        meta_data = json.load(f)

    draw_42 = meta_data["draws"]["draw_seed_42"]
    questions = draw_42["questions"]
    print(f"Đã nạp thành công {len(questions)} câu hỏi từ Draw 42.")

    # Nạp dataset gốc để lấy câu trả lời ground-truth
    with open(r"c:\ncTLCN\data\locomo10_raw.json", "r", encoding="utf-8") as f:
        locomo = json.load(f)
    
    answer_map = {}
    for conv in locomo[6:10]:
        sid = conv.get("sample_id", "")
        for q_idx, qa in enumerate(conv.get("qa", [])):
            cat = qa.get("category")
            uid = f"{sid}_qa_{q_idx:04d}_cat{cat}"
            ans = qa.get("answer", "")
            if cat == 5 and (not ans or str(ans).strip().lower() in ["none", "null"]):
                ans = "None / The event never occurred / Not mentioned in the conversation."
            answer_map[uid] = str(ans)

    # 2. Khởi tạo Stores
    store_path = r"c:\ncTLCN\data\benchmark_test_store"
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    episodic_store = EpisodicStoreManager(
        persist_directory=store_path,
        collection_name="locomo_test_traces",
        backend="chroma",
        embedding_provider=embedder,
    )
    semantic_cfg = SemanticMemoryConfig(
        persist_directory=r"c:\ncTLCN\data\benchmark_semantic_store",
        decay_rate=0.05,
        prune_threshold=0.15,
        summary_model=TARGET_MODEL
    )
    semantic_store = SemanticStoreManager(config=semantic_cfg, embedding_provider=embedder)

    # 3. Khởi tạo Clients với Key Pool tự động xoay vòng
    generator_client = LiveGeminiGeneratorClient(api_keys=api_keys, model=TARGET_MODEL)
    judge_client = GeminiJudgeClient(api_keys=api_keys, model=TARGET_MODEL)

    # 6 Cấu hình chính thức
    configs_to_run = [
        (AgentMode.C1_FULL_CONTEXT, "C1_FULL_CONTEXT"),
        (AgentMode.C2_ALWAYS_RETRIEVE_TOP_K, "C2_ALWAYS_RETRIEVE_TOP_K"),
        (AgentMode.C3_ALWAYS_RETRIEVE_SCORE_CUTOFF, "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF"),
        (AgentMode.C4_SINGLE_THRESHOLD, "C4_SINGLE_THRESHOLD"),
        (AgentMode.C5_PROPOSED_V1_STRICT, "C5_PROPOSED_V1_STRICT"),
        (AgentMode.C6_PROPOSED_V2_MACRO, "C6_PROPOSED_V2_MACRO"),
    ]

    log_path = r"c:\ncTLCN\data\benchmark_stage_b_runs.jsonl"
    
    # --- CHECKPOINT RESUME: Đọc lại toàn bộ tiến độ đã hoàn thành ---
    completed_records: Dict[Tuple[str, str], Dict[str, Any]] = {}
    if os.path.exists(log_path):
        with open(log_path, "r", encoding="utf-8") as f_in:
            for line in f_in:
                line_str = line.strip()
                if line_str:
                    try:
                        rec = json.loads(line_str)
                        k = (rec["config"], rec["uid"])
                        completed_records[k] = rec
                    except Exception:
                        pass
        print(f"Đã phát hiện Checkpoint: Đã hoàn thành {len(completed_records)} / 1,200 lượt chạy trước đó.")
    else:
        print("Chưa có checkpoint cũ. Bắt đầu từ lượt chạy đầu tiên.")

    # Mở file log ở chế độ append
    f_log = open(log_path, "a", encoding="utf-8")

    all_stage_b_results: List[Dict[str, Any]] = []
    summary_by_config: Dict[str, Any] = {}

    t0_all = time.perf_counter()

    for mode_enum, mode_name in configs_to_run:
        print(f"\n{'='*70}\n>>> XỬ LÝ CẤU HÌNH: {mode_name} (200 câu)...\n{'='*70}")
        t0_cfg = time.perf_counter()

        agent_cfg = DualMemoryAgentConfig(
            mode=mode_enum,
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

        cfg_records = []
        for idx, q_item in enumerate(questions, 1):
            uid = q_item["uid"]
            q_text = q_item["question"]
            cat_num = q_item["cat_num"]
            sid = q_item["sample_id"]
            gt_ans = answer_map.get(uid, "None")
            key = (mode_name, uid)

            # Kiểm tra Checkpoint
            if key in completed_records:
                rec = completed_records[key]
                cfg_records.append(rec)
                all_stage_b_results.append(rec)
                if idx % 50 == 0 or idx == len(questions):
                    print(f"  [RESUME] Câu {idx:3d}/{len(questions)} ({uid}) -> Đã có checkpoint (Acc={rec['is_correct']})")
                continue

            # Nếu chưa có -> Gọi API sinh câu trả lời với cơ chế tự phục hồi cấp câu
            turn_success = False
            pred_ans = ""
            is_correct = False
            raw_judge = ""
            judge_lat = 0.0
            turn_res = None

            for step_retry in range(1, 6):
                try:
                    turn_res = agent.step(
                        user_query=q_text,
                        session_id=sid,
                        turn_id=idx,
                        eval_mode=True
                    )
                    pred_ans = turn_res.agent_response

                    # Giãn cách an toàn tránh 429
                    time.sleep(1.0)

                    # Gọi LLM Judge đánh giá ngữ nghĩa
                    is_correct, raw_judge, judge_lat = judge_client.judge(
                        question=q_text,
                        ground_truth=gt_ans,
                        prediction=pred_ans
                    )
                    turn_success = True
                    break
                except Exception as step_err:
                    print(f"    [Cảnh báo] Câu {idx} gặp sự cố ({step_err}). Đang tạm nghỉ 15s để thử lại lần {step_retry}/5...", flush=True)
                    time.sleep(15.0)

            if not turn_success or turn_res is None:
                print(f"LỖI: Câu {idx} ({uid}) không thể hoàn thành sau 5 lần thử lại. Tạm dừng để bảo toàn checkpoint.")
                sys.exit(1)

            # Tính Lexical Token F1
            tok_f1 = compute_token_f1(pred_ans, gt_ans)

            rec = {
                "config": mode_name,
                "uid": uid,
                "cat_num": cat_num,
                "sample_id": sid,
                "question": q_text,
                "ground_truth_answer": gt_ans,
                "prediction_text": pred_ans,
                "is_correct": is_correct,
                "judge_raw_verdict": raw_judge,
                "token_f1": tok_f1,
                "gating_decision": turn_res.gating_decision.value,
                "gating_zone": turn_res.gating_zone.value,
                "target_store": turn_res.target_store.value,
                "tier_used": turn_res.tier_used,
                "tokens_gating": turn_res.tokens_gating_in + turn_res.tokens_gating_out,
                "tokens_prompt_gen": turn_res.tokens_prompt_generator,
                "tokens_comp_gen": turn_res.tokens_completion_generator,
                "latency_gating_ms": turn_res.latency_gating_ms,
                "latency_gen_ms": turn_res.latency_generation_ms,
                "latency_judge_ms": judge_lat,
            }
            cfg_records.append(rec)
            all_stage_b_results.append(rec)
            completed_records[key] = rec
            
            # Ghi đĩa ngay lập tức để checkpoint bền vững
            f_log.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f_log.flush()

            if idx % 10 == 0 or idx == len(questions):
                curr_acc = sum(1 for r in cfg_records if r['is_correct']) / len(cfg_records) * 100.0
                curr_f1 = sum(r['token_f1'] for r in cfg_records) / len(cfg_records)
                print(f"  [RUN] Câu {idx:3d}/{len(questions)} | Acc: {curr_acc:5.1f}% | Lexical F1: {curr_f1:.4f} ({time.perf_counter()-t0_cfg:.1f}s)", flush=True)

        # Thống kê tổng hợp cho từng cấu hình
        cat_accuracies = {}
        for c in [1, 2, 3, 4, 5]:
            c_recs = [r for r in cfg_records if r["cat_num"] == c]
            acc = sum(1 for r in c_recs if r["is_correct"]) / len(c_recs) * 100.0 if c_recs else 0.0
            f1_mean = sum(r["token_f1"] for r in c_recs) / len(c_recs) if c_recs else 0.0
            cat_accuracies[f"Cat_{c}"] = {
                "accuracy": round(acc, 2),
                "f1_lexical": round(f1_mean, 4),
                "count": len(c_recs)
            }

        overall_acc = sum(1 for r in cfg_records if r["is_correct"]) / len(cfg_records) * 100.0
        overall_f1 = sum(r["token_f1"] for r in cfg_records) / len(cfg_records)
        mean_prompt_tok = sum(r["tokens_prompt_gen"] for r in cfg_records) / len(cfg_records)

        summary_by_config[mode_name] = {
            "overall_qa_accuracy": round(overall_acc, 2),
            "overall_token_f1": round(overall_f1, 4),
            "mean_prompt_tokens": round(mean_prompt_tok, 1),
            "category_breakdown": cat_accuracies,
            "elapsed_sec": round(time.perf_counter() - t0_cfg, 1)
        }
        print(f"\n{'='*70}\n>>> ĐÃ HOÀN TẤT CẤU HÌNH: {mode_name} | Accuracy: {overall_acc:.2f}% | F1: {overall_f1:.4f} | Thời gian: {time.perf_counter() - t0_cfg:.1f}s\n{'='*70}\n", flush=True)

    f_log.close()

    # 4. Rút ngẫu nhiên 20 câu để thẩm định chéo thủ công
    sample_20 = sample_for_human_verification(all_stage_b_results, sample_size=20, seed=42)
    sample_file = r"c:\ncTLCN\data\stage_b_human_verification_sample.json"
    with open(sample_file, "w", encoding="utf-8") as f:
        json.dump(sample_20, f, ensure_ascii=False, indent=2)

    # Lưu tóm tắt
    summary_file = r"c:\ncTLCN\data\benchmark_stage_b_summary.json"
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump({
            "model_used": TARGET_MODEL,
            "configurations": summary_by_config,
            "human_verification_sample_path": sample_file,
            "total_elapsed_sec": round(time.perf_counter() - t0_all, 1)
        }, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 80)
    print("HOÀN TẤT TOÀN DIỆN GIAI ĐOẠN B (1,200 LƯỢT CHẠY)!")
    print(f"File log chi tiết: {log_path}")
    print(f"File tóm tắt: {summary_file}")
    print(f"File mẫu thẩm định thủ công: {sample_file}")
    print("=" * 80)

if __name__ == "__main__":
    run_stage_b()
