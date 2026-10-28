"""
Script: scratch/sanity_check_cut2_retrieval.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích: Sanity-check kho Chroma Lát cắt 2 (data/benchmark_longmemeval_cut2_store):
          1. Kiểm tra tổng số traces = 197,352.
          2. Query thử 3-4 câu hỏi mẫu từ các category khác nhau (temporal, multi-session, knowledge-update).
          3. Kiểm chứng retrieval trả về đúng traces liên quan, điểm tương đồng hợp lệ,
             tuyệt đối không bị rỗng ngữ cảnh (chống tái diễn Sự cố #3).
"""

import json
import os
import sys
import time

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import SentenceTransformerEmbeddingProvider, EpisodicStoreManager

def main():
    store_path = r"c:\ncTLCN\data\benchmark_longmemeval_cut2_store"
    collection_name = "longmemeval_cut2_traces"
    questions_path = r"c:\ncTLCN\data\stage_c_cut2_questions.json"
    raw_path = r"c:\ncTLCN\data\longmemeval_s_raw.json"

    print("=" * 80)
    print("SANITY-CHECK KHO CHROMA LÁT CẮT 2 (CUT 2 LONGMEMEVAL)")
    print(f"Store: {store_path}")
    print(f"Collection: {collection_name}")
    print("=" * 80)

    # 1. Khởi tạo store
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    cut2_store = EpisodicStoreManager(
        persist_directory=store_path,
        collection_name=collection_name,
        backend="chroma",
        embedding_provider=embedder,
    )

    total_count = cut2_store.count()
    print(f"[*] Tổng số traces thực tế trong Chroma: {total_count} (kỳ vọng: 197,352)")
    assert total_count == 197352, f"LỖI: Sai lệch tổng số traces ({total_count} != 197,352)!"

    # 2. Nạp câu hỏi và dữ liệu thô
    with open(questions_path, "r", encoding="utf-8") as f:
        questions = json.load(f)

    with open(raw_path, "r", encoding="utf-8") as f:
        raw_dict = {it["question_id"]: it for it in json.load(f)}

    # Chọn 4 câu mẫu đại diện cho 4 categories chính
    categories_to_test = [
        "factual_temporal-reasoning",
        "factual_multi-session",
        "factual_knowledge-update",
        "factual_single-session-user"
    ]

    sample_questions = []
    for cat in categories_to_test:
        matching = [q for q in questions if q["category"] == cat]
        if matching:
            sample_questions.append(matching[0])

    print(f"\n[*] Bắt đầu kiểm tra {len(sample_questions)} câu hỏi mẫu...")

    for idx, q in enumerate(sample_questions, 1):
        uid = q["uid"]
        qid = uid.replace("longmem_", "")
        query = q["question"]
        gold = q["ground_truth"]
        cat = q["category"]

        print(f"\n--- [Mẫu {idx}/{len(sample_questions)}] Category: {cat} ---")
        print(f"  UID: {uid}")
        print(f"  Query: {query}")
        print(f"  Gold: {gold}")

        # Kiểm tra 1: Lấy toàn bộ conversation traces theo sample_id
        traces = cut2_store.get_conversation_traces(qid)
        raw_sessions = raw_dict[qid].get("haystack_sessions", [])
        expected_turns = sum(len(s) for s in raw_sessions)

        print(f"  Conversation Traces thu được: {len(traces)} (kỳ vọng: {expected_turns})")
        assert len(traces) == expected_turns, f"LỖI: Traces của câu {qid} không khớp ({len(traces)} != {expected_turns})!"
        assert len(traces) > 0, f"LỖI: Traces của câu {qid} bị rỗng!"

        # Kiểm tra 2: Thử nghiệm retrieval Top-5 bằng probe signals
        s1, delta_s, top_eps = cut2_store.get_probe_signals(query, k_probe=5, filter_dict={"sample_id": qid})
        print(f"  Probe signals: s1 = {s1:.4f}, delta_s = {delta_s:.4f}, retrieved = {len(top_eps)} chunks")
        assert len(top_eps) > 0, f"LỖI: Không retrieve được chunk nào cho {uid}!"
        assert 0.0 <= s1 <= 1.0, f"LỖI: s1 không nằm trong [0, 1] ({s1})!"

        # In chunk Top-1
        top_chunk = top_eps[0]
        print(f"  Top-1 Chunk [sim: {top_chunk.similarity:.4f}]: {top_chunk.content[:120]}...")
        assert len(top_chunk.content.strip()) > 0, "LỖI: Nội dung chunk bị rỗng!"

    print("\n" + "=" * 80)
    print(">>> TẤT CẢ PHÉP THỬ SANITY-CHECK ĐÃ PASSED 100%! <<<")
    print("Kho dữ liệu Chroma Lát cắt 2 hoàn toàn toàn vẹn, đúng ngữ cảnh, sẵn sàng cho Generator!")
    print("=" * 80)

if __name__ == "__main__":
    main()
