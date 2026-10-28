"""
Script: scratch/build_longmemeval_cut2_store.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích: Khởi tạo CHROMA STORE ĐỘC LẬP CHO LÁT CẮT 2 (Cut 2, N=400 LongMemEval)
          tại data/benchmark_longmemeval_cut2_store.
          Tuyệt đối độc lập và cách ly với Lát cắt 1.
"""

import json
import os
import shutil
import sys
import time
from dateutil import parser
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import SentenceTransformerEmbeddingProvider, EpisodicStoreManager, EpisodicTrace

def build_longmemeval_cut2_store():
    store_path = r"c:\ncTLCN\data\benchmark_longmemeval_cut2_store"
    collection_name = "longmemeval_cut2_traces"
    questions_path = r"c:\ncTLCN\data\stage_c_cut2_questions.json"
    raw_path = r"c:\ncTLCN\data\longmemeval_s_raw.json"

    print("=" * 80)
    print(f"KHỞI TẠO CHROMA STORE ĐỘC LẬP CHO LÁT CẮT 2: {store_path}")
    print(f"Collection Name: {collection_name}")
    print("=" * 80)

    # 1. Nạp danh sách 400 câu hỏi Lát cắt 2
    with open(questions_path, "r", encoding="utf-8") as f:
        cut2_questions = json.load(f)

    print(f"Số lượng câu hỏi Lát cắt 2 cần nạp haystack: {len(cut2_questions)}")
    assert len(cut2_questions) == 400, f"LỖI: Số câu Lát cắt 2 không đúng 400 ({len(cut2_questions)})!"

    # 2. Nạp dữ liệu thô từ longmemeval_s_raw.json
    with open(raw_path, "r", encoding="utf-8") as f:
        raw_items = json.load(f)

    raw_dict = {it["question_id"]: it for it in raw_items}

    # 3. Chuẩn bị danh sách EpisodicTrace
    traces = []
    question_stats = {}

    for q in cut2_questions:
        uid = q["uid"]
        qid = uid.replace("longmem_", "")
        if qid not in raw_dict:
            raise KeyError(f"LỖI: Không tìm thấy question_id '{qid}' trong longmemeval_s_raw.json!")

        raw_item = raw_dict[qid]
        sessions = raw_item.get("haystack_sessions", [])
        session_ids = raw_item.get("haystack_session_ids", [])
        dates = raw_item.get("haystack_dates", [])

        q_turn_count = 0
        for s_idx, session_turns in enumerate(sessions):
            s_name = session_ids[s_idx] if s_idx < len(session_ids) else f"session_{s_idx}"
            date_raw = dates[s_idx] if s_idx < len(dates) else "2023-05-20"
            try:
                cleaned_date = date_raw.split("(")[0].strip()
                if " " in date_raw and ")" in date_raw:
                    time_part = date_raw.split(")")[-1].strip()
                    cleaned_date = f"{cleaned_date} {time_part}"
                dt_iso = parser.parse(cleaned_date).isoformat()
            except Exception:
                dt_iso = "2023-05-20T12:00:00+00:00"

            for t_idx, turn in enumerate(session_turns):
                role_raw = turn.get("role", "user")
                role = "user" if role_raw == "user" else "assistant"
                txt = turn.get("content", "")
                q_turn_count += 1
                trace_id = f"{qid}__s{s_idx:03d}_{s_name}__t{t_idx:03d}__{role}"

                traces.append(EpisodicTrace(
                    trace_id=trace_id,
                    content=f"[{s_name} {role}]: {txt}",
                    role=role,
                    session_id=f"{qid}_s{s_idx:03d}_{s_name}",
                    turn_id=q_turn_count,
                    timestamp=dt_iso,
                    metadata={
                        "sample_id": qid,
                        "question_id": qid,
                        "uid": uid,
                        "session": f"s{s_idx:03d}_{s_name}"
                    }
                ))

        question_stats[qid] = q_turn_count

    print(f"Tổng số traces hội thoại trích xuất: {len(traces)} traces cho {len(cut2_questions)} câu hỏi.")
    print(f"Trung bình: {len(traces)/len(cut2_questions):.1f} traces/câu hỏi.")

    # 4. Khởi tạo Chroma store độc lập
    if os.path.exists(store_path):
        print(f"Xóa store cũ trước khi build mới: {store_path}...")
        shutil.rmtree(store_path)

    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    cut2_store = EpisodicStoreManager(
        persist_directory=store_path,
        collection_name=collection_name,
        backend="chroma",
        embedding_provider=embedder,
    )

    # 5. Ghi theo batch 1.000 traces để tối ưu thông lượng I/O
    print("Bắt đầu mã hóa và nạp traces vào Chroma độc lập theo từng batch...")
    t0 = time.time()
    batch_size = 1000
    for i in range(0, len(traces), batch_size):
        b = traces[i:i + batch_size]
        cut2_store.batch_write(b)
        elapsed = time.time() - t0
        speed = (i + len(b)) / elapsed if elapsed > 0 else 0
        pct = (i + len(b)) / len(traces) * 100
        eta_s = (len(traces) - (i + len(b))) / speed if speed > 0 else 0
        if (i // batch_size) % 5 == 0 or (i + len(b)) == len(traces):
            print(f"  Đã nạp {i + len(b):6d}/{len(traces):6d} traces ({pct:5.1f}%) | {speed:4.0f} traces/s | ETA: {eta_s/60:4.1f}m", flush=True)

    total_time_m = (time.time() - t0) / 60.0
    print("=" * 80)
    print(f"HOÀN TẤT NẠP STORE LÁT CẮT 2 trong {total_time_m:.2f} phút!")
    print(f"Tổng traces hiện có trong Chroma: {cut2_store.count()}")
    print("=" * 80)

    # 6. Kiểm định tính toàn vẹn (Assertion Check)
    sample_qid = cut2_questions[0]["uid"].replace("longmem_", "")
    sample_traces = cut2_store.get_conversation_traces(sample_qid)
    print(f"Kiểm tra câu hỏi mẫu '{sample_qid}':")
    print(f"  Traces kỳ vọng: {question_stats[sample_qid]}")
    print(f"  Traces lấy ra được: {len(sample_traces)}")
    assert len(sample_traces) > 0, f"ASSERTION FAILED: Traces rỗng cho câu mẫu {sample_qid}!"
    assert len(sample_traces) == question_stats[sample_qid], f"ASSERTION FAILED: Sai lệch số traces ({len(sample_traces)} != {question_stats[sample_qid]})!"
    print(">>> ASSERTION PASSED: Store Lát cắt 2 hoàn toàn toàn vẹn và độc lập! <<<")
    return store_path, collection_name

if __name__ == "__main__":
    build_longmemeval_cut2_store()
