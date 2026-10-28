"""
Script: scratch/prepare_dev_182_benchmark.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích:
1. Chuẩn bị tập Dev 182 câu LoCoMo chính thức (conv-26 & conv-30, seed=42)
2. Xây dựng Chroma store cho tập Dev tại data/benchmark_dev_store (788 traces)
3. Kiểm tra cách ly 100% với 1.782 câu Test Lát cắt 1 (Zero Data Leakage)
"""

import json
import os
import random
import shutil
import sys
import time
from dateutil import parser

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import SentenceTransformerEmbeddingProvider, EpisodicStoreManager, EpisodicTrace

def prepare_dev_data_and_store():
    print("=" * 80)
    print("CHUẨN BỊ TẬP DEV 182 CÂU LOCOMO & XÂY DỰNG DEV CHROMA STORE")
    print("=" * 80)

    raw_path = r"c:\ncTLCN\data\locomo10_raw.json"
    with open(raw_path, "r", encoding="utf-8") as f:
        locomo = json.load(f)

    # conv-26 (index 0) và conv-30 (index 1) là tập Dev chuẩn
    dev_convs = [locomo[0], locomo[1]]
    traces = []
    all_dev_pool_questions = []

    for conv in dev_convs:
        sample_id = conv.get("sample_id", "")
        c_dict = conv["conversation"]
        spk_a = c_dict.get("speaker_a", "UserA")
        sessions = [k for k in c_dict.keys() if k.startswith("session_") and not k.endswith("_date_time")]

        for s_name in sessions:
            dt_raw = c_dict.get(f"{s_name}_date_time", "8 May, 2023")
            try:
                dt_iso = parser.parse(dt_raw.replace("on ", "")).isoformat()
            except Exception:
                dt_iso = "2023-05-08T12:00:00+00:00"

            turn_list = c_dict[s_name]
            for idx, turn in enumerate(turn_list):
                spk = turn.get("speaker", "user")
                role = "user" if spk == spk_a else "assistant"
                txt = turn.get("text", "")
                traces.append(EpisodicTrace(
                    content=f"[{s_name} {spk}]: {txt}",
                    role=role,
                    session_id=f"{sample_id}_{s_name}",
                    turn_id=idx + 1,
                    timestamp=dt_iso,
                    metadata={"sample_id": sample_id, "session": s_name}
                ))

        for q_idx, qa in enumerate(conv.get("qa", [])):
            cat = qa.get("category")
            uid = f"{sample_id}_qa_{q_idx:04d}_cat{cat}"
            ans = qa.get("answer", "")
            if cat == 5 and (not ans or str(ans).strip().lower() in ["none", "null"]):
                ans = "None / The event never occurred / Not mentioned in the conversation."
            all_dev_pool_questions.append({
                "uid": uid,
                "question": qa.get("question", ""),
                "ground_truth": str(ans),
                "category": cat,
                "benchmark": "locomo",
                "sample_id": sample_id,
                "turn_id": q_idx + 1
            })

    print(f"[*] Tổng số traces hội thoại Dev: {len(traces)} (kỳ vọng: 788)")
    assert len(traces) == 788, f"Sai số traces: {len(traces)}"
    print(f"[*] Tổng số câu hỏi nguồn Dev pool: {len(all_dev_pool_questions)} (kỳ vọng: 304)")
    assert len(all_dev_pool_questions) == 304, f"Sai số câu hỏi pool: {len(all_dev_pool_questions)}"

    # Phân chia với seed=42 để lấy đúng 182 câu Dev chuẩn
    rng = random.Random(42)
    shuffled_questions = list(all_dev_pool_questions)
    rng.shuffle(shuffled_questions)

    dev_182_questions = shuffled_questions[:182]
    print(f"[*] Đã trích xuất đúng tập Dev: {len(dev_182_questions)} câu")

    # Kiểm tra phân bố Category của tập Dev 182 câu
    cat_dist = {}
    for q in dev_182_questions:
        c = q["category"]
        cat_dist[c] = cat_dist.get(c, 0) + 1
    print(f"[*] Phân bố Category Dev 182 câu: {dict(sorted(cat_dist.items()))}")
    # Kỳ vọng: {1: 29, 2: 33, 3: 8, 4: 70, 5: 42}
    assert cat_dist == {1: 29, 2: 33, 3: 8, 4: 70, 5: 42}, f"Lệch phân bố category: {cat_dist}"

    # Kiểm tra cách ly 100% với tập Test 1.782 câu của Lát cắt 1 (Zero Data Leakage)
    cut1_path = r"c:\ncTLCN\data\stage_c_cut1_questions.json"
    with open(cut1_path, "r", encoding="utf-8") as f:
        cut1_questions = json.load(f)
    test_uids = set(q["uid"] for q in cut1_questions)
    dev_uids = set(q["uid"] for q in dev_182_questions)
    leak_uids = dev_uids.intersection(test_uids)
    print(f"[*] Kiểm tra rò rỉ dữ liệu Dev vs Test: {len(leak_uids)} câu trùng (Kỳ vọng: 0)")
    assert len(leak_uids) == 0, f"LỖI RÒ RỈ DỮ LIỆU: Phát hiện {len(leak_uids)} câu giao thoa!"

    # Lưu file JSON tập Dev 182 câu
    dev_out_path = r"c:\ncTLCN\data\benchmark_dev_182_questions.json"
    with open(dev_out_path, "w", encoding="utf-8") as f:
        json.dump(dev_182_questions, f, ensure_ascii=False, indent=2)
    print(f"[*] Đã lưu {len(dev_182_questions)} câu Dev vào: {dev_out_path}")

    # Xây dựng Chroma Store cho Dev tại data/benchmark_dev_store
    store_dir = r"c:\ncTLCN\data\benchmark_dev_store"
    if os.path.exists(store_dir):
        print(f"[*] Xóa Chroma Dev store cũ nếu có...")
        shutil.rmtree(store_dir)

    print(f"[*] Khởi tạo SentenceTransformerEmbeddingProvider('all-MiniLM-L6-v2')...")
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    episodic_store = EpisodicStoreManager(
        persist_directory=store_dir,
        collection_name="dev_episodic_traces",
        backend="chroma",
        embedding_provider=embedder,
    )

    print(f"[*] Bắt đầu nhúng và nạp {len(traces)} traces vào Chroma Dev store...")
    t0 = time.time()
    for i, tr in enumerate(traces):
        episodic_store.write_event(tr)
        if (i + 1) % 200 == 0 or (i + 1) == len(traces):
            print(f"    Đã nạp {i + 1}/{len(traces)} traces...")
    print(f"[+] Hoàn tất nạp store trong {time.time() - t0:.2f}s! Tổng traces: {episodic_store.count()} tại {store_dir}")
    print("=" * 80)

if __name__ == "__main__":
    prepare_dev_data_and_store()
