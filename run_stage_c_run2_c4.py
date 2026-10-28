"""
Script: run_stage_c_run2_c4.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích: Chạy Generator toàn diện cho cấu hình C4 (C4_SINGLE_THRESHOLD, theta=0.48)
          trên toàn bộ 1.782 câu hỏi Lát cắt 1 (1.682 LoCoMo + 100 LongMemEval)
          sử dụng mô hình gemma2:9b cục bộ trên GPU RTX 4060.
Bảo vệ:
  - Tự động chuyển đổi Store chính xác giữa LoCoMo (locomo_stage_c_traces) và LongMemEval (longmemeval_stage_c_traces).
  - Khóa tham số chuẩn hóa: num_ctx=2048, num_predict=512, temperature=0.0.
  - Checkpoint nguyên tử (.tmp) lưu định kỳ mỗi 10 câu, hỗ trợ Resume liền mạch.
"""

import os
import sys
import json
import time
from typing import Dict, Any

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import EpisodicStoreManager, SentenceTransformerEmbeddingProvider
from semantic_memory import SemanticMemoryConfig, SemanticStoreManager
from dual_memory_agent import (
    DualMemoryAgent,
    DualMemoryAgentConfig,
    AgentMode,
    OllamaGeneratorClient,
)
from qa_evaluator import compute_token_f1

def check_vietnamese(text: str) -> bool:
    vn_chars = "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
    return any(c in vn_chars for c in text.lower())

def run_c4_full(
    questions_file: str = r"c:\ncTLCN\data\stage_c_cut1_questions.json",
    output_file: str = r"c:\ncTLCN\data\stage_c_run2_results.jsonl"
):
    print("=" * 90)
    print("KHỞI ĐỘNG CHẠY FULL GENERATOR ĐỢT 2 — CẤU HÌNH C4_SINGLE_THRESHOLD")
    print(f"Tổng số câu hỏi: 1,782 câu | Mô hình: gemma2:9b (Ollama Local RTX 4060)")
    print(f"Output File: {output_file}")
    print("=" * 90)

    # 1. Nạp câu hỏi
    with open(questions_file, "r", encoding="utf-8") as f:
        questions = json.load(f)
    print(f"Đã nạp {len(questions)} câu hỏi.")

    # 2. Khởi tạo Embedding và các Stores độc lập chuẩn xác
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    
    # Store cho LoCoMo (5,094 traces)
    locomo_store = EpisodicStoreManager(
        persist_directory=r"c:\ncTLCN\data\benchmark_stage_c_store",
        collection_name="locomo_stage_c_traces",
        backend="chroma",
        embedding_provider=embedder,
    )
    print(f"LoCoMo Store: {locomo_store.count()} traces (Kỳ vọng: 5094)")

    # Store cho LongMemEval (~49,386 traces)
    longmem_store = EpisodicStoreManager(
        persist_directory=r"c:\ncTLCN\data\benchmark_longmemeval_store",
        collection_name="longmemeval_stage_c_traces",
        backend="chroma",
        embedding_provider=embedder,
    )
    print(f"LongMemEval Store: {longmem_store.count()} traces (Kỳ vọng: >40000)")

    semantic_cfg = SemanticMemoryConfig(
        persist_directory=r"c:\ncTLCN\data\benchmark_semantic_store",
        decay_rate=0.05,
        prune_threshold=0.15,
        summary_model="gemini-3.5-flash-lite"
    )
    semantic_store = SemanticStoreManager(config=semantic_cfg, embedding_provider=embedder)

    # 3. Khởi tạo Generator gemma2:9b
    generator_client = OllamaGeneratorClient(
        model="gemma2:9b",
        default_num_ctx=2048,
        timeout_sec=120.0
    )

    # 4. Cấu hình C4 Agent
    c4_cfg = DualMemoryAgentConfig(
        mode=AgentMode.C4_SINGLE_THRESHOLD,
        c4_theta=0.48,
        top_k_episodic=5,
        eval_mode=True
    )

    # Hai Agent tương ứng với hai Store để đảm bảo ngữ cảnh chính xác 100%
    agent_locomo = DualMemoryAgent(
        episodic_store=locomo_store,
        semantic_store=semantic_store,
        generator_client=generator_client,
        config=c4_cfg
    )

    agent_longmem = DualMemoryAgent(
        episodic_store=longmem_store,
        semantic_store=semantic_store,
        generator_client=generator_client,
        config=c4_cfg
    )

    # 5. Kiểm tra Checkpoint đã có
    completed_uids = set()
    existing_records = []
    if os.path.exists(output_file):
        with open(output_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        rec = json.loads(line.strip())
                        if rec.get("config") == "C4_SINGLE_THRESHOLD":
                            completed_uids.add(rec.get("uid"))
                        existing_records.append(rec)
                    except Exception:
                        pass
        print(f"Đã tìm thấy checkpoint C4: {len(completed_uids)} / {len(questions)} câu đã hoàn thành.")

    # 6. Vòng lặp Generator cho C4
    start_time = time.time()
    processed_in_this_run = 0

    for idx, q in enumerate(questions, 1):
        uid = q["uid"]
        if uid in completed_uids:
            continue

        query = q["question"]
        gold_ans = str(q["ground_truth"])
        cat = q["category"]
        bench = q.get("benchmark", "locomo")
        if bench == "longmemeval":
            agent = agent_longmem
            sid = uid.replace("longmem_", "")
        else:
            agent = agent_locomo
            sid = q.get("sample_id", "default_session")

        t_0 = time.time()
        turn_res = agent.step(user_query=query, session_id=sid, turn_id=idx, eval_mode=True)
        gen_latency_ms = (time.time() - t_0) * 1000.0

        model_pred = turn_res.agent_response or ""
        is_vn = check_vietnamese(model_pred)
        f1 = compute_token_f1(model_pred, gold_ans)

        record = {
            "run_id": 2,
            "batch": "batch_c4_full",
            "config": "C4_SINGLE_THRESHOLD",
            "uid": uid,
            "category": cat,
            "query": query,
            "ground_truth": gold_ans,
            "prediction": model_pred,
            "judge_decision": "PENDING_OFFLINE_EVAL",
            "is_correct": False,
            "is_vietnamese": is_vn,
            "f1": round(f1, 4),
            "latency_ms": round(gen_latency_ms, 1),
            "judge_latency_ms": 0.0,
            "prompt_tokens": turn_res.tokens_prompt_generator,
            "gating_tokens": 0,
            "gating_decision": turn_res.gating_decision.value,
            "gating_s1": round(turn_res.s_1, 4),
            "episodes_retrieved": turn_res.episodes_retrieved_count,
            "model": "gemma2:9b",
            "num_ctx": 2048,
        }

        existing_records.append(record)
        completed_uids.add(uid)
        processed_in_this_run += 1

        if processed_in_this_run % 10 == 0 or idx == len(questions):
            elapsed_m = (time.time() - start_time) / 60.0
            rpm = processed_in_this_run / elapsed_m if elapsed_m > 0 else 0
            eta_m = (len(questions) - len(completed_uids)) / rpm if rpm > 0 else 0
            print(f"  [C4 FULL] {len(completed_uids):4d}/{len(questions)} ({len(completed_uids)/len(questions)*100:5.1f}%) | {uid[:22]:22s} | Gate: {turn_res.gating_decision.value} (s1={turn_res.s_1:.3f}) | {rpm:.1f} req/m | ETA: {eta_m:.1f}m", flush=True)

            # Ghi checkpoint an toàn định kỳ mỗi 10 câu
            tmp_path = output_file + ".tmp"
            with open(tmp_path, "w", encoding="utf-8") as f_tmp:
                for r in existing_records:
                    f_tmp.write(json.dumps(r, ensure_ascii=False) + "\n")
            os.replace(tmp_path, output_file)

    # Ghi lần cuối
    tmp_path = output_file + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f_tmp:
        for r in existing_records:
            f_tmp.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp_path, output_file)

    print("=" * 90)
    print(f"HOÀN TẤT CHẠY FULL C4: Đã xử lý {len(completed_uids)} / {len(questions)} câu hỏi!")
    print("=" * 90)

if __name__ == "__main__":
    run_c4_full()
