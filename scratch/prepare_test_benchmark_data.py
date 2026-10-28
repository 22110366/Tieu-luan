import json
import os
import random
import sys
import time
from dateutil import parser

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")
from episodic_memory import SentenceTransformerEmbeddingProvider, EpisodicStoreManager, EpisodicTrace

def prepare_data():
    raw_path = r"c:\ncTLCN\data\locomo10_raw.json"
    with open(raw_path, "r", encoding="utf-8") as f:
        locomo = json.load(f)

    # 4 hội thoại kiểm thử chính thức: conv-47, conv-48, conv-49, conv-50 (index 6, 7, 8, 9)
    test_convs = [locomo[6], locomo[7], locomo[8], locomo[9]]
    test_traces = []
    all_test_questions = []

    for c_idx, conv in enumerate(test_convs):
        sample_id = conv.get("sample_id", f"conv_{c_idx+6}")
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
                test_traces.append(EpisodicTrace(
                    content=f"[{s_name} {spk}]: {txt}",
                    role=role,
                    session_id=f"{sample_id}_{s_name}",
                    turn_id=idx + 1,
                    timestamp=dt_iso,
                    metadata={"sample_id": sample_id, "session": s_name}
                ))

        for q_idx, qa in enumerate(conv.get("qa", [])):
            cat = qa.get("category")
            q_text = qa.get("question")
            gt = 1 if cat in [1, 2, 4] else 0
            # Tạo UID duy nhất bất biến
            uid = f"{sample_id}_qa_{q_idx:04d}_cat{cat}"
            all_test_questions.append({
                "uid": uid,
                "sample_id": sample_id,
                "cat_num": cat,
                "question": q_text,
                "ground_truth": gt,
                "evidence": qa.get("evidence", []),
                "adversarial_answer": qa.get("adversarial_answer", "")
            })

    print(f"Tổng số traces thu thập từ 4 cuộc hội thoại Test: {len(test_traces)}")
    print(f"Tổng số câu hỏi nguồn Test (conv-47..50): {len(all_test_questions)}")

    # Thống kê phân bố gốc theo category
    cat_counts = {}
    for q in all_test_questions:
        c = q["cat_num"]
        cat_counts[c] = cat_counts.get(c, 0) + 1
    print(f"Phân bố gốc 829 câu hỏi Test theo Category: {cat_counts}")

    # Index vào test store Chroma
    store_path = r"c:\ncTLCN\data\benchmark_test_store"
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    episodic_store = EpisodicStoreManager(
        persist_directory=store_path,
        collection_name="locomo_test_traces",
        backend="chroma",
        embedding_provider=embedder,
    )

    existing_count = episodic_store.count()
    print(f"Hiện trạng store Chroma ({store_path}): đã có {existing_count} traces.")
    if existing_count < len(test_traces):
        print(f"Đang nạp {len(test_traces)} traces vào ChromaDB...")
        t0 = time.perf_counter()
        # Nạp theo lô để tối ưu tốc độ
        batch_size = 200
        for i in range(0, len(test_traces), batch_size):
            batch = test_traces[i:i+batch_size]
            for tr in batch:
                episodic_store.write_event(tr)
            print(f"  - Đã nạp {min(i+batch_size, len(test_traces))}/{len(test_traces)} traces...")
        print(f"Đã hoàn thành nạp {len(test_traces)} traces trong {time.perf_counter() - t0:.2f}s!")
    else:
        print("Store đã có đầy đủ traces, bỏ qua bước ghi đè.")

    # 3 Stratified Random Draws: N=200/draw
    # Tỷ lệ phân tầng đã thống nhất:
    # Cat 1: 30, Cat 2: 40, Cat 3: 40, Cat 4: 50, Cat 5: 40
    quota = {1: 30, 2: 40, 3: 40, 4: 50, 5: 40}
    seeds = [42, 100, 2026]

    draws_data = {}
    cat3_uids_by_draw = {}

    for s in seeds:
        rng = random.Random(s)
        # Tách danh sách theo category
        by_cat = {1: [], 2: [], 3: [], 4: [], 5: []}
        for q in all_test_questions:
            by_cat[q["cat_num"]].append(q)

        draw_items = []
        for cat_num, needed in quota.items():
            pool = list(by_cat[cat_num])
            rng.shuffle(pool)
            selected = pool[:needed]
            draw_items.extend(selected)

        # Shuffle toàn bộ draw
        rng.shuffle(draw_items)
        draw_name = f"draw_seed_{s}"
        draws_data[draw_name] = {
            "seed": s,
            "total_questions": len(draw_items),
            "quota": quota,
            "questions": draw_items,
            "cat3_uids": [q["uid"] for q in draw_items if q["cat_num"] == 3]
        }
        cat3_uids_by_draw[draw_name] = set(draws_data[draw_name]["cat3_uids"])
        print(f"Draw {draw_name}: Đã rút {len(draw_items)} câu. Cat 3 UIDs: {len(cat3_uids_by_draw[draw_name])}")

    # Tính độ chồng lấp Category 3 giữa các draws
    d_names = list(draws_data.keys())
    overlap_report = {}
    for i in range(len(d_names)):
        for j in range(i + 1, len(d_names)):
            d1, d2 = d_names[i], d_names[j]
            s1, s2 = cat3_uids_by_draw[d1], cat3_uids_by_draw[d2]
            inter = s1.intersection(s2)
            union = s1.union(s2)
            jaccard = len(inter) / len(union) if union else 0.0
            overlap_report[f"{d1}_vs_{d2}"] = {
                "d1_count": len(s1),
                "d2_count": len(s2),
                "intersection_count": len(inter),
                "jaccard_similarity": round(jaccard, 4),
                "overlap_pct_of_d1": round(len(inter) / len(s1) * 100.0, 2),
            }
            print(f"Độ chồng lấp Cat 3 {d1} vs {d2}: {len(inter)}/{len(s1)} câu ({round(len(inter)/len(s1)*100, 2)}%), Jaccard={jaccard:.4f}")

    meta_file = r"c:\ncTLCN\data\benchmark_test_draws_metadata.json"
    with open(meta_file, "w", encoding="utf-8") as f:
        json.dump({
            "total_test_pool_size": len(all_test_questions),
            "cat_distribution_pool": cat_counts,
            "quota_per_draw": quota,
            "seeds": seeds,
            "cat3_overlap_analysis": overlap_report,
            "draws": draws_data
        }, f, ensure_ascii=False, indent=2)

    print(f"Đã lưu toàn bộ metadata và 3 draws vào: {meta_file}")

if __name__ == "__main__":
    prepare_data()
