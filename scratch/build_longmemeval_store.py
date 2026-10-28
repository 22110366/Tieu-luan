"""
Script: build_longmemeval_store.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích: Khởi tạo CHROMA STORE ĐỘC LẬP HOÀN TOÀN cho LongMemEval tại benchmark_longmemeval_store.
         Tuyệt đối không dùng chung hay trùng biến với benchmark_stage_c_store của LoCoMo.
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

def build_longmemeval_store(limit_questions: int = None):
    store_path = r"c:\ncTLCN\data\benchmark_longmemeval_store"
    collection_name = "longmemeval_stage_c_traces"

    print("=" * 80)
    print(f"KHỞI TẠO CHROMA STORE ĐỘC LẬP CHO LONGMEMEVAL: {store_path}")
    print(f"Collection Name: {collection_name}")
    print("=" * 80)

    # 1. Nạp danh sách câu hỏi LongMemEval từ Lát cắt 1
    cut1_path = r"c:\ncTLCN\data\stage_c_cut1_questions.json"
    with open(cut1_path, "r", encoding="utf-8") as f:
        cut1_questions = json.load(f)

    lm_questions = [q for q in cut1_questions if q.get("benchmark") == "longmemeval"]
    if limit_questions:
        lm_questions = lm_questions[:limit_questions]
    print(f"Số lượng câu hỏi LongMemEval cần nạp haystack: {len(lm_questions)}")

    # 2. Nạp dữ liệu thô từ longmemeval_s_raw.json
    raw_path = r"c:\ncTLCN\data\longmemeval_s_raw.json"
    with open(raw_path, "r", encoding="utf-8") as f:
        raw_items = json.load(f)

    raw_dict = {it["question_id"]: it for it in raw_items}

    # 3. Chuẩn bị danh sách EpisodicTrace
    traces = []
    question_stats = {}

    for q in lm_questions:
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
                # Làm sạch chuỗi date nếu có thứ trong ngoặc: 2023/05/20 (Sat) 02:21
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
                trace_id = f"{qid}__{s_name}__t{t_idx:03d}__{role}"

                traces.append(EpisodicTrace(
                    trace_id=trace_id,
                    content=f"[{s_name} {role}]: {txt}",
                    role=role,
                    session_id=f"{qid}_{s_name}",
                    turn_id=q_turn_count,
                    timestamp=dt_iso,
                    metadata={
                        "sample_id": qid,
                        "question_id": qid,
                        "uid": uid,
                        "session": s_name
                    }
                ))

        question_stats[qid] = q_turn_count

    print(f"Tổng số traces hội thoại trích xuất: {len(traces)} traces cho {len(lm_questions)} câu hỏi.")
    print(f"Trung bình: {len(traces)/len(lm_questions):.1f} traces/câu hỏi.")

    # 4. Khởi tạo Chroma store độc lập
    if os.path.exists(store_path) and not limit_questions:
        print(f"Xóa store cũ trước khi build mới: {store_path}...")
        shutil.rmtree(store_path)

    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    longmem_store = EpisodicStoreManager(
        persist_directory=store_path,
        collection_name=collection_name,
        backend="chroma",
        embedding_provider=embedder,
    )

    # 5. Ghi theo batch 500 traces
    print("Bắt đầu mã hóa và nạp traces vào Chroma độc lập theo từng batch...")
    t0 = time.time()
    batch_size = 500
    for i in range(0, len(traces), batch_size):
        b = traces[i:i + batch_size]
        longmem_store.batch_write(b)
        elapsed = time.time() - t0
        speed = (i + len(b)) / elapsed if elapsed > 0 else 0
        print(f"  Đã nạp {i + len(b)}/{len(traces)} traces ({speed:.0f} traces/giây)...")

    print("=" * 80)
    print(f"HOÀN TẤT NẠP STORE LONGMEMEVAL trong {time.time() - t0:.2f}s!")
    print(f"Tổng traces hiện có trong Chroma: {longmem_store.count()}")
    print("=" * 80)

    # 6. Kiểm định tính toàn vẹn (Assertion Check)
    sample_qid = lm_questions[0]["uid"].replace("longmem_", "")
    sample_traces = longmem_store.get_conversation_traces(sample_qid)
    print(f"Kiểm tra câu hỏi mẫu '{sample_qid}':")
    print(f"  Traces kỳ vọng: {question_stats[sample_qid]}")
    print(f"  Traces lấy ra được: {len(sample_traces)}")
    assert len(sample_traces) > 0, f"ASSERTION FAILED: Traces rỗng cho câu mẫu {sample_qid}!"
    assert len(sample_traces) == question_stats[sample_qid], f"ASSERTION FAILED: Sai lệch số traces ({len(sample_traces)} != {question_stats[sample_qid]})!"
    print(">>> ASSERTION PASSED: Store LongMemEval hoàn toàn toàn vẹn và độc lập! <<<")
    return store_path, collection_name

if __name__ == "__main__":
    build_longmemeval_store()
