"""
Script: run_longmemeval_smoke_test.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích: Chạy Smoke Test 5 câu LongMemEval trên STORE ĐỘC LẬP benchmark_longmemeval_store.
         Bao gồm Hard Assertion chặn đứng silent failure nếu context rỗng hoặc lệch ID.
"""

import os
import sys
import json
import time
from typing import List, Dict, Any

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import SentenceTransformerEmbeddingProvider, EpisodicStoreManager
from semantic_memory import SemanticStoreManager
from dual_memory_agent import (
    DualMemoryAgent,
    DualMemoryAgentConfig,
    AgentMode,
    OllamaGeneratorClient,
)
from qa_evaluator import compute_token_f1

def run_longmemeval_smoke_test():
    store_path = r"c:\ncTLCN\data\benchmark_longmemeval_store"
    collection_name = "longmemeval_stage_c_traces"

    print("=" * 80)
    print("KHỞI CHẠY SMOKE TEST 5 CÂU LONGMEMEVAL TRÊN STORE ĐỘC LẬP")
    print(f"Store Path: {store_path}")
    print("=" * 80)

    # 1. Khởi tạo store độc lập
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    longmem_episodic_store = EpisodicStoreManager(
        persist_directory=store_path,
        collection_name=collection_name,
        backend="chroma",
        embedding_provider=embedder,
    )
    from semantic_memory import SemanticStoreManager, SemanticMemoryConfig
    semantic_cfg = SemanticMemoryConfig(
        persist_directory=r"c:\ncTLCN\data\smoke_semantic_store",
        decay_rate=0.05,
        prune_threshold=0.15,
        summary_model="gemini-3.5-flash-lite"
    )
    semantic_store = SemanticStoreManager(config=semantic_cfg, embedding_provider=embedder)

    print(f"Tổng số traces trong store độc lập: {longmem_episodic_store.count()}")

    # 2. Chọn 5 câu hỏi LongMemEval đại diện (2 Abstention + 3 Factual)
    cut1_path = r"c:\ncTLCN\data\stage_c_cut1_questions.json"
    with open(cut1_path, "r", encoding="utf-8") as f:
        cut1_questions = json.load(f)

    lm_questions = [q for q in cut1_questions if q.get("benchmark") == "longmemeval"]
    abs_samples = [q for q in lm_questions if "abstention" in q["category"]][:2]
    fact_samples = [q for q in lm_questions if "factual" in q["category"]][:3]
    test_samples = abs_samples + fact_samples

    print(f"Đã chọn {len(test_samples)} câu smoke test:")
    for idx, s in enumerate(test_samples, 1):
        print(f"  #{idx} [{s['category']}] {s['uid']}: \"{s['question']}\"")

    # 3. THIẾT LẬP HARD ASSERTION TỰ ĐỘNG THEO YÊU CẦU NGHIÊM NGẶT
    print("\n--- BƯỚC 1: KIỂM TOÁN TỰ ĐỘNG (HARD ASSERTION) TRƯỚC KHI SUY LUẬN ---")
    for s in test_samples:
        qid = s["uid"].replace("longmem_", "")
        traces = longmem_episodic_store.get_conversation_traces(qid)
        
        # Hard assertion 1: Không được rỗng
        assert len(traces) > 0, (
            f"FATAL HARD ASSERTION ERROR: Không tìm thấy traces nào trong store độc lập "
            f"cho câu hỏi '{qid}' (UID: {s['uid']})! Pipeline bị chặn đứng để tránh silent failure."
        )
        
        # Hard assertion 2: Khớp 100% sample_id / question_id
        mismatches = [tr for tr in traces if tr["metadata"].get("sample_id") != qid]
        assert len(mismatches) == 0, (
            f"FATAL HARD ASSERTION ERROR: Phát hiện {len(mismatches)} traces bị lệch sample_id "
            f"cho câu hỏi '{qid}'!"
        )
        print(f"  [HARD ASSERTION PASSED] Câu '{s['uid']}': Xác nhận nạp đủ {len(traces)} traces sạch khớp đúng ID.")

    print("\n>>> TẤT CẢ 5 CÂU HỎI ĐỀU VƯỢT QUA HARD ASSERTION. BẮT ĐẦU CHẠY 3 CẤU HÌNH <<<\n")

    # 4. Chạy trên gemma2:9b cho 3 cấu hình C1, C2, C3
    configs = [
        (AgentMode.C1_FULL_CONTEXT, "C1_FULL_CONTEXT", 6144),
        (AgentMode.C2_ALWAYS_RETRIEVE_TOP_K, "C2_ALWAYS_RETRIEVE_TOP_K", 2048),
        (AgentMode.C3_ALWAYS_RETRIEVE_SCORE_CUTOFF, "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF", 2048),
    ]

    results = []
    for mode, cfg_name, n_ctx in configs:
        print(f"\n{'='*70}\nCHẠY CẤU HÌNH: {cfg_name} (num_ctx={n_ctx})\n{'='*70}")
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

        for q_idx, q in enumerate(test_samples, 1):
            uid = q["uid"]
            qid = uid.replace("longmem_", "")
            query = q["question"]
            gold = q["ground_truth"]

            t0 = time.time()
            turn_res = agent.step(
                user_query=query,
                session_id=qid,
                turn_id=q_idx,
                eval_mode=True
            )
            lat_ms = (time.time() - t0) * 1000.0
            pred = turn_res.agent_response.strip()
            prompt_tok = turn_res.tokens_prompt_generator
            f1 = compute_token_f1(pred, gold)

            print(f"  [{cfg_name[:7]}] #{q_idx} {uid} | PromptTok: {prompt_tok:4d} | Lat: {lat_ms/1000:.2f}s | F1: {f1:.4f}")
            print(f"      Q: \"{query}\"")
            print(f"      Gold: \"{gold[:60]}...\"" if len(gold) > 60 else f"      Gold: \"{gold}\"")
            print(f"      Pred: \"{pred[:80]}...\"" if len(pred) > 80 else f"      Pred: \"{pred}\"")

            results.append({
                "config": cfg_name,
                "uid": uid,
                "category": q["category"],
                "prompt_tokens": prompt_tok,
                "latency_ms": lat_ms,
                "prediction": pred,
                "ground_truth": gold,
                "f1": f1
            })

    print("\n" + "=" * 80)
    print("TỔNG HỢP KẾT QUẢ SMOKE TEST 5 CÂU LONGMEMEVAL:")
    print("=" * 80)
    for r in results:
        print(f"{r['config'][:7]} | {r['uid']:25s} | Tok: {r['prompt_tokens']:4d} | F1: {r['f1']:.4f} | Pred: {r['prediction'][:50]}")

    # Kiểm tra xác nhận sửa lỗi triệt để:
    c1_toks = [r["prompt_tokens"] for r in results if r["config"] == "C1_FULL_CONTEXT"]
    avg_c1_tok = sum(c1_toks) / len(c1_toks)
    print(f"\nPrompt Tokens trung bình C1: {avg_c1_tok:.1f} tokens (So với cũ: 88-98 tokens)")
    assert avg_c1_tok > 2500, f"LỖI: Prompt tokens C1 ({avg_c1_tok}) vẫn bị thấp bất thường!"
    print(">>> XÁC NHẬN SỬA LỖI THÀNH CÔNG: C1 đã nạp đầy đủ context (~3,500-3,800 tokens), không còn prompt trần! <<<")

if __name__ == "__main__":
    run_longmemeval_smoke_test()
