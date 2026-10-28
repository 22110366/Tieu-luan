"""
Script: run_stage_c_longmemeval_full.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
Mục đích: Chạy full 300 lượt (100 câu x 3 cấu hình C1, C2, C3) cho LongMemEval trên STORE ĐỘC LẬP.
         Bảo đảm 100% Hard Assertion chống silent failure và nạp đủ context cho từng câu hỏi.
         Sau khi hoàn tất, hợp nhất kết quả sạch vào stage_c_run1_results.jsonl.
"""

import os
import sys
import json
import time
from typing import List, Dict, Any, Set, Tuple

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import SentenceTransformerEmbeddingProvider, EpisodicStoreManager
from semantic_memory import SemanticStoreManager, SemanticMemoryConfig
from dual_memory_agent import (
    DualMemoryAgent,
    DualMemoryAgentConfig,
    AgentMode,
    OllamaGeneratorClient,
)
from qa_evaluator import compute_token_f1

def run_stage_c_longmemeval_full():
    store_path = r"c:\ncTLCN\data\benchmark_longmemeval_store"
    collection_name = "longmemeval_stage_c_traces"
    checkpoint_path = r"c:\ncTLCN\data\stage_c_longmemeval_run1_results.jsonl"
    final_master_path = r"c:\ncTLCN\data\stage_c_run1_results.jsonl"

    print("=" * 80)
    print("BẮT ĐẦU CHẠY FULL 300 LƯỢT LONGMEMEVAL TRÊN STORE ĐỘC LẬP")
    print(f"Store Path: {store_path}")
    print(f"Checkpoint Path: {checkpoint_path}")
    print("=" * 80)

    # 1. Khởi tạo store độc lập
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    longmem_episodic_store = EpisodicStoreManager(
        persist_directory=store_path,
        collection_name=collection_name,
        backend="chroma",
        embedding_provider=embedder,
    )
    semantic_cfg = SemanticMemoryConfig(
        persist_directory=r"c:\ncTLCN\data\smoke_semantic_store",
        decay_rate=0.05,
        prune_threshold=0.15,
        summary_model="gemini-3.5-flash-lite"
    )
    semantic_store = SemanticStoreManager(config=semantic_cfg, embedding_provider=embedder)

    total_traces = longmem_episodic_store.count()
    print(f"Tổng số traces trong store độc lập: {total_traces} (kỳ vọng: ~49,386)")
    assert total_traces > 40000, f"LỖI: Store độc lập không đủ traces ({total_traces})!"

    # 2. Nạp 100 câu hỏi LongMemEval
    cut1_path = r"c:\ncTLCN\data\stage_c_cut1_questions.json"
    with open(cut1_path, "r", encoding="utf-8") as f:
        cut1_questions = json.load(f)

    lm_questions = [q for q in cut1_questions if q.get("benchmark") == "longmemeval"]
    print(f"Tổng số câu hỏi LongMemEval: {len(lm_questions)} câu (30 Abstention + 70 Factual).")
    assert len(lm_questions) == 100, f"LỖI: Số câu LongMemEval không đúng 100 mà là {len(lm_questions)}!"

    # 3. KIỂM TOÁN TỰ ĐỘNG TOÀN BỘ 100 CÂU (HARD ASSERTION TRƯỚC KHI CHẠY)
    print("\n--- BƯỚC 1: KIỂM TOÁN TỰ ĐỘNG TOÀN BỘ 100 CÂU (HARD ASSERTION) ---")
    t_audit_0 = time.time()
    for idx, q in enumerate(lm_questions, 1):
        qid = q["uid"].replace("longmem_", "")
        traces = longmem_episodic_store.get_conversation_traces(qid)
        assert len(traces) > 0, (
            f"FATAL HARD ASSERTION ERROR: Traces rỗng cho câu #{idx} '{qid}' ({q['uid']})! "
            f"Pipeline dừng ngay lập tức để tránh silent failure."
        )
        assert all(tr["metadata"].get("sample_id") == qid for tr in traces), (
            f"FATAL HARD ASSERTION ERROR: Traces bị lệch sample_id cho câu '{qid}'!"
        )
    print(f"  >>> 100/100 CÂU HỎI ĐÃ VƯỢT QUA HARD ASSERTION TRONG {time.time()-t_audit_0:.2f}s! <<<")

    # 4. Kiểm tra Checkpoint
    completed_keys: Set[Tuple[str, str]] = set()
    if os.path.exists(checkpoint_path):
        with open(checkpoint_path, "r", encoding="utf-8") as f_in:
            for line in f_in:
                if line.strip():
                    try:
                        rec = json.loads(line.strip())
                        completed_keys.add((rec["config"], rec["uid"]))
                    except Exception:
                        pass
        print(f"CHECKPOINT: Đã có {len(completed_keys)} / 300 lượt hoàn tất từ trước.")

    # 5. Cấu hình chạy 3 chế độ đối chứng
    configs_to_run = [
        (AgentMode.C1_FULL_CONTEXT, "C1_FULL_CONTEXT", 6144),
        (AgentMode.C2_ALWAYS_RETRIEVE_TOP_K, "C2_ALWAYS_RETRIEVE_TOP_K", 2048),
        (AgentMode.C3_ALWAYS_RETRIEVE_SCORE_CUTOFF, "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF", 2048),
    ]

    total_tasks = len(lm_questions) * len(configs_to_run)
    task_counter = 0
    t0_all = time.time()

    print("\n--- BƯỚC 2: TIẾN TRÌNH SUY LUẬN TRÊN GEMMA2:9B (300 LƯỢT) ---")

    for mode, cfg_name, n_ctx in configs_to_run:
        print(f"\n{'='*70}\n>>> ĐANG CHẠY CẤU HÌNH: {cfg_name} (num_ctx={n_ctx}, 100 câu)...\n{'='*70}")
        generator_client = OllamaGeneratorClient(
            model="gemma2:9b",
            default_num_ctx=n_ctx,
            timeout_sec=120.0
        )
        agent_cfg = DualMemoryAgentConfig(
            mode=mode,
            tau_low=0.44,
            tau_high=0.48,
            delta_margin=0.02,
            c4_theta=0.48,
            c3_alpha=0.85,
            top_k_episodic=5,
            enable_logging=False,
            eval_mode=True
        )
        agent = DualMemoryAgent(
            episodic_store=longmem_episodic_store,
            semantic_store=semantic_store,
            generator_client=generator_client,
            config=agent_cfg
        )

        for q_idx, q in enumerate(lm_questions, 1):
            task_counter += 1
            uid = q["uid"]
            qid = uid.replace("longmem_", "")
            query = q["question"]
            gold = str(q["ground_truth"])
            cat = q["category"]

            if (cfg_name, uid) in completed_keys:
                if q_idx % 20 == 0 or q_idx == len(lm_questions):
                    print(f"  [CHECKPOINT RESUME] Câu {q_idx:3d}/100 ({cfg_name[:7]}) -> Đã hoàn tất")
                continue

            # Giãn cách 0.5s giữa các lượt inference
            time.sleep(0.5)

            t_turn_0 = time.time()
            turn_res = agent.step(
                user_query=query,
                session_id=qid,
                turn_id=q_idx,
                eval_mode=True
            )
            lat_ms = (time.time() - t_turn_0) * 1000.0
            pred = turn_res.agent_response.strip()
            prompt_tok = turn_res.tokens_prompt_generator
            f1 = compute_token_f1(pred, gold)

            # Kiểm tra lẫn tiếng Việt
            import re
            has_vn = bool(re.search(r'[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]', pred.lower()))

            record = {
                "run_id": f"stage_c_run1_clean_{cfg_name[:2].lower()}_{uid}",
                "batch": "longmemeval_fixed",
                "config": cfg_name,
                "uid": uid,
                "category": cat,
                "query": query,
                "ground_truth": gold,
                "prediction": pred,
                "judge_decision": "PENDING",
                "is_correct": False,
                "is_vietnamese": has_vn,
                "f1": round(f1, 4),
                "latency_ms": round(lat_ms, 1),
                "judge_latency_ms": 0.0,
                "prompt_tokens": prompt_tok,
                "gating_tokens": turn_res.tokens_gating_in + turn_res.tokens_gating_out,
                "gating_decision": turn_res.gating_decision.value,
                "model": "gemma2:9b",
                "num_ctx": n_ctx
            }

            # Ghi ngay vào file checkpoint
            with open(checkpoint_path, "a", encoding="utf-8") as f_out:
                f_out.write(json.dumps(record, ensure_ascii=False) + "\n")
            completed_keys.add((cfg_name, uid))

            if q_idx % 10 == 0 or q_idx == len(lm_questions):
                elapsed_min = (time.time() - t0_all) / 60.0
                rpm = len(completed_keys) / elapsed_min if elapsed_min > 0 else 0
                print(f"  [{cfg_name[:7]}] {q_idx:3d}/100 | {uid} | Tok: {prompt_tok:4d} | Lat: {lat_ms/1000:.2f}s | F1: {f1:.4f} | {rpm:.1f} req/m")

    print("\n" + "=" * 80)
    print(f"HOÀN TẤT SUY LUẬN 300 LƯỢT LONGMEMEVAL TRONG {(time.time()-t0_all)/60:.2f} PHÚT!")
    print("=" * 80)

    # 6. HỢP NHẤT VÀO MASTER RESULTS FILE (stage_c_run1_results.jsonl)
    print("\n--- BƯỚC 3: HỢP NHẤT VÀO MASTER RESULTS FILE ---")
    with open(checkpoint_path, "r", encoding="utf-8") as f_clean:
        clean_lm_records = [json.loads(line) for line in f_clean if line.strip()]

    print(f"Tổng số bản ghi LongMemEval sạch mới: {len(clean_lm_records)}")
    assert len(clean_lm_records) == 300, f"LỖI: Bản ghi sạch không đủ 300 ({len(clean_lm_records)})!"

    clean_dict = {(r["config"], r["uid"]): r for r in clean_lm_records}

    with open(final_master_path, "r", encoding="utf-8") as f_master:
        master_records = [json.loads(line) for line in f_master if line.strip()]

    print(f"Tổng số bản ghi trong master hiện tại: {len(master_records)}")

    # ARCHIVE: Lưu lại 300 bản ghi LongMemEval lỗi cũ làm minh chứng kỹ thuật (Limitations)
    archive_path = r"c:\ncTLCN\data\stage_c_longmemeval_INVALID_no_context_ARCHIVED.jsonl"
    invalid_old = [r for r in master_records if "longmem" in r.get("uid", "")]
    if len(invalid_old) == 300:
        with open(archive_path, "w", encoding="utf-8") as f_arch:
            for r in invalid_old:
                f_arch.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"Đã lưu trữ thành công {len(invalid_old)} bản ghi lỗi sang {archive_path}")

    # Thay thế 300 bản ghi LongMemEval cũ bằng 300 bản ghi mới sạch
    replaced_count = 0
    final_records = []
    for r in master_records:
        key = (r["config"], r["uid"])
        if key in clean_dict:
            final_records.append(clean_dict[key])
            replaced_count += 1
        else:
            final_records.append(r)

    print(f"Đã thay thế thành công {replaced_count} bản ghi LongMemEval cũ bằng bản ghi mới!")
    assert replaced_count == 300, f"LỖI: Số bản ghi thay thế không đúng 300 mà là {replaced_count}!"
    assert len(final_records) == 5346, f"LỖI: Tổng số bản ghi cuối cùng không đúng 5,346 mà là {len(final_records)}!"

    # Lưu lại file master bằng atomic replace
    tmp_master = final_master_path + ".clean_tmp"
    with open(tmp_master, "w", encoding="utf-8") as f_out:
        for r in final_records:
            f_out.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp_master, final_master_path)

    print(f"Master file đã được cập nhật hoàn chỉnh: {final_master_path}")

    # 7. Phân tích chỉ số mới của LongMemEval sau khi sửa lỗi
    print("\n" + "=" * 80)
    print("CHỈ SỐ THỰC NGHIỆM MỚI CỦA LONGMEMEVAL (N = 300 LƯỢT CHẠY):")
    print("=" * 80)
    for cfg in ["C1_FULL_CONTEXT", "C2_ALWAYS_RETRIEVE_TOP_K", "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF"]:
        lm = [r for r in final_records if r["config"] == cfg and "longmem" in r["uid"]]
        toks = [r["prompt_tokens"] for r in lm]
        f1s = [r["f1"] for r in lm]
        lats = [r["latency_ms"] for r in lm]
        print(f"[{cfg[:7]}] N={len(lm)} | Avg Tok: {sum(toks)/len(toks):.1f} | Avg F1: {sum(f1s)/len(f1s):.4f} | Avg Lat: {sum(lats)/len(lats)/1000:.2f}s")

    print("\n>>> TOÀN BỘ 300 LƯỢT LONGMEMEVAL ĐÃ ĐƯỢC CẬP NHẬT CHUẨN XÁC 100%! <<<")

if __name__ == "__main__":
    run_stage_c_longmemeval_full()
