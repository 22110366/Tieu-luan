"""
Script: scratch/re_evaluate_c5_tier2.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích: Phán xử lại chính xác 210 câu hỏi rơi vào Tầng 2 của cấu hình C5_PROPOSED_V1_STRICT
          bằng Gemini Arbitrator chính thức (Google Direct Key) sau khi quota reset lúc 14:00.
          Cập nhật lại quyết định gating và sinh lại câu trả lời (Gemma 2 9B) cho các ca RETRIEVE.
"""

import os
import sys
import json
import time
import shutil
from typing import Dict, Any, List

from dotenv import load_dotenv
load_dotenv(r"c:\ncTLCN\.env")

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import EpisodicStoreManager, SentenceTransformerEmbeddingProvider
from semantic_memory import SemanticMemoryConfig, SemanticStoreManager
from dual_memory_agent import (
    DualMemoryAgent,
    DualMemoryAgentConfig,
    AgentMode,
    OllamaGeneratorClient,
    truncate_adaptive_k,
)
from retrieval_gating import (
    GeminiArbitratorClient,
    build_ta_are_prompt,
)

def main():
    print("=" * 80)
    print("CHƯƠNG TRÌNH PHÁN XỬ LẠI 210 CA TẦNG 2 CỦA C5 (C5_PROPOSED_V1_STRICT)")
    print("=" * 80)

    results_file = r"c:\ncTLCN\data\stage_c_run2_results.jsonl"
    backup_file = r"c:\ncTLCN\data\stage_c_run2_results_before_c5_t2_reval.jsonl"

    if not os.path.exists(results_file):
        print(f"LỖI: Không tìm thấy file {results_file}!")
        return

    # 1. Khởi tạo Arbitrator Client Google Direct
    arbitrator_client = GeminiArbitratorClient()
    print(f"[*] Cấu hình Arbitrator:")
    print(f"    - Base URL: {arbitrator_client.base_url}")
    print(f"    - Model   : {arbitrator_client.model_name}")
    print(f"    - Key đuôi: ...{arbitrator_client.api_key[-8:] if arbitrator_client.api_key else 'None'}")

    assert arbitrator_client.base_url == "https://generativelanguage.googleapis.com", (
        f"LỖI VI PHẠM: Arbitrator đang trỏ '{arbitrator_client.base_url}', không phải Google gốc!"
    )

    # 2. Health check 1 câu thử nghiệm
    print("\n[*] Thực hiện Health Check kết nối Google API...")
    try:
        test_resp, t_in, t_out, lat = arbitrator_client.evaluate(build_ta_are_prompt("What sports does John play?"))
        print(f"    -> Health check THÀNH CÔNG: response='{test_resp}', tokens={t_in}+{t_out}, latency={lat:.1f}ms")
    except Exception as e:
        print(f"\n[HEALTH CHECK THẤT BẠI] Không thể kết nối hoặc Quota chưa reset:")
        print(f"    Lỗi: {e}")
        print("    Vui lòng chờ đến 14:00 (sau khi quota Google tự động reset) rồi chạy lại script này!")
        return

    # 3. Tạo bản backup an toàn trước khi xử lý
    if not os.path.exists(backup_file):
        shutil.copy2(results_file, backup_file)
        print(f"\n[*] Đã tạo bản backup an toàn tại: {backup_file}")

    # 4. Nạp tất cả các bản ghi
    all_records: List[Dict[str, Any]] = []
    with open(results_file, "r", encoding="utf-8") as f:
        for line in f:
            line_s = line.strip()
            if line_s:
                all_records.append(json.loads(line_s))

    print(f"[*] Tổng số bản ghi trong file: {len(all_records)}")

    # 5. Xác định 210 chỉ số Tầng 2 của C5
    t2_indices = []
    for idx, r in enumerate(all_records):
        if r.get("config") == "C5_PROPOSED_V1_STRICT" and r.get("gating_tokens", 0) > 0:
            t2_indices.append(idx)

    print(f"[*] Số ca Tầng 2 C5 cần phán xử lại: {len(t2_indices)} ca")
    if len(t2_indices) == 0:
        print("[!] Không tìm thấy bản ghi nào cần phán xử lại.")
        return

    # 6. Khởi tạo Stores và Generator cho các ca cần sinh lại câu trả lời
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    locomo_store = EpisodicStoreManager(
        persist_directory=r"c:\ncTLCN\data\benchmark_stage_c_store",
        collection_name="locomo_stage_c_traces",
        backend="chroma",
        embedding_provider=embedder,
    )
    longmem_store = EpisodicStoreManager(
        persist_directory=r"c:\ncTLCN\data\benchmark_longmemeval_store",
        collection_name="longmemeval_stage_c_traces",
        backend="chroma",
        embedding_provider=embedder,
    )
    generator_client = OllamaGeneratorClient(
        model="gemma2:9b",
        default_num_ctx=2048,
        timeout_sec=120.0
    )

    retrieve_count = 0
    skip_count = 0
    start_total = time.time()

    # 7. Tiến hành phán xử và cập nhật từng câu
    for count, rec_idx in enumerate(t2_indices, 1):
        rec = all_records[rec_idx]
        uid = rec.get("uid", "")
        query = rec.get("query", "")
        cat = rec.get("category")
        session_id = uid.split("_qa_")[0] if "_qa_" in uid else "longmem_session"

        # Xây dựng prompt TA-ARE
        prompt = build_ta_are_prompt(query=query)

        # Gọi Arbitrator thật (Fail-Fast: sẽ crash nếu quota lỗi)
        raw_text, tokens_in, tokens_out, lat_t2 = arbitrator_client.evaluate(prompt)
        is_yes = ("YES" in raw_text.upper())

        rec["gating_tokens"] = tokens_in + tokens_out

        if is_yes:
            retrieve_count += 1
            rec["gating_decision"] = "RETRIEVE"

            # Xác định Store phù hợp
            store = longmem_store if "longmem_" in uid else locomo_store
            scope_filter = None if "longmem_" in uid else {"sample_id": session_id}

            # Truy xuất episodic chunks và cắt tỉa Adaptive-k
            raw_eps = store.retrieve_episodic(query, top_k=5, filter_dict=scope_filter)
            selected_eps = truncate_adaptive_k(raw_eps)
            rec["episodes_retrieved"] = [ep.trace_id for ep in selected_eps]

            # Ghép prompt và sinh câu trả lời mới bằng gemma2:9b
            ep_texts = [f"[{ep.metadata.get('role', 'user')}]: {ep.content}" for ep in selected_eps]
            context_block = "### EPISODIC RECALLED EXPERIENCES:\n" + "\n".join(ep_texts)

            system_prompt = (
                "You are an accurate AI assistant with access to the user's episodic conversation history. "
                "Answer the user's question accurately using ONLY the provided memories if relevant. "
                "Be direct, concise, and truthful."
            )
            user_prompt = f"{context_block}\n\nQuestion: {query}\nConcise Answer:"

            pred_text, p_in, p_out, gen_lat = generator_client.generate_response(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                max_tokens=512,
                temperature=0.0
            )

            rec["prediction"] = pred_text
            rec["prompt_tokens"] = p_in
            rec["latency_ms"] = lat_t2 + gen_lat
            # Reset judge decision để LLM Judge chấm lại sau
            rec["judge_decision"] = None
            rec["is_correct"] = None
        else:
            skip_count += 1
            rec["gating_decision"] = "SKIP"
            rec["episodes_retrieved"] = []
            rec["latency_ms"] = rec.get("latency_ms", 0.0) + lat_t2

        print(f"[{count:03d}/210] UID={uid} | Dec={rec['gating_decision']} | Tokens={rec['gating_tokens']} | Raw={raw_text[:15]}", flush=True)

        # Checkpoint an toàn định kỳ mỗi 10 câu
        if count % 10 == 0 or count == len(t2_indices):
            tmp_file = results_file + ".tmp"
            with open(tmp_file, "w", encoding="utf-8") as f_out:
                for r in all_records:
                    f_out.write(json.dumps(r, ensure_ascii=False) + "\n")
            shutil.move(tmp_file, results_file)

        time.sleep(0.5)

    elapsed_total = (time.time() - start_total) / 60.0
    print("\n" + "=" * 80)
    print("HOÀN TẤT PHÁN XỬ LẠI 210 CA TẦNG 2 CỦA C5!")
    print(f"- Thời gian thực thi: {elapsed_total:.2f} phút")
    print(f"- Số ca RETRIEVE: {retrieve_count} / 210 ({retrieve_count/210*100:.1f}%)")
    print(f"- Số ca SKIP    : {skip_count} / 210 ({skip_count/210*100:.1f}%)")
    print(f"- File kết quả đã cập nhật: {results_file}")
    print("=" * 80)

if __name__ == "__main__":
    main()
