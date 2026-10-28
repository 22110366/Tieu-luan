import json
import os
import sys
import time
import re
from typing import Any, Dict, List, Tuple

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

def run_smoke_test():
    print("=" * 80)
    print("KHỞI ĐỘNG ĐỢT 0: PRE-FLIGHT SMOKE TEST GIAI ĐOẠN C")
    print("Phạm vi: 10 câu mẫu phân tầng x 6 cấu hình = 60 lượt đánh giá end-to-end")
    print("Key Pool: Dùng Key #2, #3, #4, #5 (đã loại Key #1 chạm trần)")
    print("Tốc độ an toàn: Điều tốc dưới 15 RPM/key (4 key tổng ~50-55 req/phút)")
    print("Cơ chế an toàn: eval_mode=True, cách ly store tuyệt đối (Delta = 0)")
    print("=" * 80)

    # 1. Thu thập API keys từ .env (loại Key #1)
    env_keys = ["GEMINI_API_KEY", "GEMINI_API_KEY_1", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GEMINI_API_KEY_4", "GEMINI_API_KEY_5", "GEMINI_API_KEY_6"]
    raw_keys = []
    for ek in env_keys:
        v = os.environ.get(ek)
        if v and v.strip() and v.strip() not in raw_keys:
            raw_keys.append(v.strip())

    if os.path.exists(".env"):
        with open(".env", "r", encoding="utf-8") as f:
            for line in f:
                line_s = line.strip()
                if "=" in line_s and any(line_s.startswith(ek + "=") for ek in env_keys):
                    val = line_s.split("=", 1)[1].strip().strip('"').strip("'")
                    if val and val not in raw_keys:
                        raw_keys.append(val)

    if len(raw_keys) < 2:
        print("LỖI: Không đủ key để xoay vòng sau khi loại Key #1!")
        sys.exit(1)

    # Loại bỏ Key #1 (key đầu tiên)
    active_keys = raw_keys[1:]
    print(f"Đã kích hoạt {len(active_keys)} keys cho Key Pool (Key #2..#5):")
    for i, k in enumerate(active_keys, 2):
        print(f"  - Key #{i}: ...{k[-6:]}")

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
        summary_model=TARGET_MODEL
    )
    semantic_store = SemanticStoreManager(config=semantic_cfg, embedding_provider=embedder)

    # 3. Khởi tạo Live Clients
    generator_client = LiveGeminiGeneratorClient(api_keys=active_keys, model=TARGET_MODEL)
    judge_client = GeminiJudgeClient(api_keys=active_keys, model=TARGET_MODEL)

    # 4. Nạp 10 câu hỏi mẫu
    with open(r"c:\ncTLCN\data\stage_c_smoke_test_questions.json", "r", encoding="utf-8") as f:
        questions = json.load(f)
    print(f"Đã nạp {len(questions)} câu hỏi mẫu phân tầng.")

    configs_to_run = [
        (AgentMode.C1_FULL_CONTEXT, "C1_FULL_CONTEXT"),
        (AgentMode.C2_ALWAYS_RETRIEVE_TOP_K, "C2_ALWAYS_RETRIEVE_TOP_K"),
        (AgentMode.C3_ALWAYS_RETRIEVE_SCORE_CUTOFF, "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF"),
        (AgentMode.C4_SINGLE_THRESHOLD, "C4_SINGLE_THRESHOLD"),
        (AgentMode.C5_PROPOSED_V1_STRICT, "C5_PROPOSED_V1_STRICT"),
        (AgentMode.C6_PROPOSED_V2_MACRO, "C6_PROPOSED_V2_MACRO"),
    ]

    log_path = r"c:\ncTLCN\data\stage_c_smoke_test_runs.jsonl"
    completed_keys = set()
    results_by_config = {cfg_name: {"correct": 0, "total": 0, "vn_count": 0, "f1_sum": 0.0} for _, cfg_name in configs_to_run}

    if os.path.exists(log_path):
        with open(log_path, "r", encoding="utf-8") as f_in:
            for line in f_in:
                if line.strip():
                    try:
                        rec = json.loads(line.strip())
                        c_name = rec["config"]
                        u_id = rec["uid"]
                        completed_keys.add((c_name, u_id))
                        if c_name in results_by_config:
                            if rec.get("is_correct"):
                                results_by_config[c_name]["correct"] += 1
                            if rec.get("is_vietnamese"):
                                results_by_config[c_name]["vn_count"] += 1
                            results_by_config[c_name]["total"] += 1
                            results_by_config[c_name]["f1_sum"] += rec.get("f1", 0.0)
                    except Exception:
                        pass
        print(f"Đã đọc {len(completed_keys)} bản ghi từ checkpoint cũ.")

    total_runs = len(questions) * len(configs_to_run)
    run_idx = 0

    print("\n--- BẮT ĐẦU CHẠY 60 LƯỢT ĐÁNH GIÁ (10 CÂU x 6 CẤU HÌNH) ---")
    start_time = time.time()

    for mode, cfg_name in configs_to_run:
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

        for q in questions:
            run_idx += 1
            uid = q["uid"]
            query = q["question"]
            gold_ans = q["ground_truth"]
            cat = q["category"]
            sid = q.get("sample_id", "conv-41")

            if (cfg_name, uid) in completed_keys:
                print(f"[{run_idx:2d}/60] {cfg_name[:15]:15s} | {uid[:18]:18s} | [RESUME CHECKPOINT OK]")
                continue

            # Thực thi Agent (có điều tốc 1.2s an toàn giữa các lượt)
            time.sleep(1.2)
            t_gen_0 = time.time()
            turn_res = agent.step(
                user_query=query,
                session_id=sid,
                turn_id=run_idx,
                eval_mode=True
            )
            latency_ms = (time.time() - t_gen_0) * 1000

            model_pred = turn_res.agent_response or ""
            is_vn = check_vietnamese(model_pred)
            f1 = compute_token_f1(model_pred, str(gold_ans))

            # Thực thi LLM Judge
            time.sleep(1.1)
            is_correct, raw_judge, judge_lat = judge_client.judge(
                question=query,
                ground_truth=str(gold_ans),
                prediction=model_pred
            )

            if is_correct:
                results_by_config[cfg_name]["correct"] += 1
            if is_vn:
                results_by_config[cfg_name]["vn_count"] += 1
            results_by_config[cfg_name]["total"] += 1
            results_by_config[cfg_name]["f1_sum"] += f1

            record = {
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
                "gating_decision": str(turn_res.gating_decision),
            }

            with open(log_path, "a", encoding="utf-8") as f_out:
                f_out.write(json.dumps(record, ensure_ascii=False) + "\n")

            status_str = "CORRECT (YES)" if is_correct else "WRONG (NO)"
            lang_str = "VIETNAMESE [FAIL]" if is_vn else "ENGLISH [OK]"
            print(f"[{run_idx:2d}/60] {cfg_name[:15]:15s} | {uid[:18]:18s} | {status_str:13s} | F1: {f1:.3f} | {lang_str}")

    total_duration = time.time() - start_time
    final_trace_count = episodic_store.count()
    delta_traces = final_trace_count - initial_trace_count

    print("\n" + "=" * 80)
    print("KẾT QUẢ TỔNG KẾT ĐỢT 0 (PRE-FLIGHT SMOKE TEST)")
    print(f"Thời gian hoàn tất: {total_duration / 60:.2f} phút (tốc độ: {60 / (total_duration / 60):.1f} req/phút)")
    print(f"Số lượng trace ban đầu: {initial_trace_count}")
    print(f"Số lượng trace sau cùng: {final_trace_count}")
    print(f"Độ biến thiên Store (Delta): {delta_traces} traces (Kỳ vọng: 0)")
    print("=" * 80)

    total_vn = sum(v["vn_count"] for v in results_by_config.values())
    print("\nBảng tổng hợp theo từng cấu hình (10 câu/cấu hình):")
    print(f"{'Cấu hình':35s} | {'Accuracy':12s} | {'Avg F1':8s} | {'Lẫn Tiếng Việt':15s}")
    print("-" * 75)
    for cfg_name, stats in results_by_config.items():
        acc = (stats["correct"] / stats["total"]) * 100
        avg_f1 = stats["f1_sum"] / stats["total"]
        vn_pct = (stats["vn_count"] / stats["total"]) * 100
        print(f"{cfg_name:35s} | {acc:5.1f}% ({stats['correct']}/{stats['total']}) | {avg_f1:6.3f}   | {vn_pct:4.1f}% ({stats['vn_count']}/{stats['total']})")

    assert delta_traces == 0, f"LỖI CỐT TỬ: Store bị ô nhiễm! Delta = {delta_traces}"
    assert total_vn == 0, f"LỖI CONFOUNDER: Còn {total_vn} câu bị lẫn tiếng Việt!"
    print("\n>>> XÁC NHẬN ĐỢT 0 (PRE-FLIGHT SMOKE TEST) PASS 100%! SẴN SÀNG VÀO ĐỢT 1! <<<")

if __name__ == "__main__":
    run_smoke_test()
