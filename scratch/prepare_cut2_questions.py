import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

# 1. Đọc dữ liệu Cut 1 để lấy danh sách UIDs đã dùng
with open("data/stage_c_cut1_questions.json", "r", encoding="utf-8") as f:
    cut1_questions = json.load(f)

cut1_uids = set(q["uid"] for q in cut1_questions)
print(f"Tổng số câu Cut 1: {len(cut1_questions)} (Unique UIDs: {len(cut1_uids)})")

# 2. Đọc toàn bộ 500 câu LongMemEval gốc
with open("data/longmemeval_s_raw.json", "r", encoding="utf-8") as f:
    raw_longmem = json.load(f)

print(f"Tổng số câu LongMemEval gốc: {len(raw_longmem)}")

# 3. Lọc ra các câu chưa từng dùng trong Cut 1
cut2_questions = []
for idx, it in enumerate(raw_longmem, 1):
    qid = str(it.get("question_id", ""))
    uid = f"longmem_{qid}"
    if uid in cut1_uids:
        continue  # Bỏ qua các câu đã thuộc Cut 1
    
    qtype = str(it.get("question_type", ""))
    q = it.get("question", "")
    ans = it.get("answer", "")
    
    cut2_questions.append({
        "uid": uid,
        "question": q,
        "ground_truth": str(ans),
        "category": f"factual_{qtype}",
        "benchmark": "longmemeval",
        "sample_id": "longmemeval",
        "turn_id": len(cut2_questions) + 1
    })

print(f"Số câu LongMemEval trích xuất cho Lát cắt 2: {len(cut2_questions)} (Kỳ vọng: 400)")
assert len(cut2_questions) == 400, f"Sai lệch số câu Lát cắt 2: {len(cut2_questions)} != 400!"

# Kiểm tra tính toàn vẹn và Strict Out-of-Sample
cut2_uids = set(q["uid"] for q in cut2_questions)
overlap = cut1_uids.intersection(cut2_uids)
assert len(overlap) == 0, f"LỖI RÒ RỈ DỮ LIỆU: Phát hiện {len(overlap)} câu trùng giữa Cut 1 và Cut 2!"

# Thống kê phân bố theo category
cat_dist = {}
for q in cut2_questions:
    c = q["category"]
    cat_dist[c] = cat_dist.get(c, 0) + 1

print("\nPhân bố 6 nhóm năng lực của Lát cắt 2 (N=400):")
for c, cnt in sorted(cat_dist.items()):
    print(f"  - {c}: {cnt} câu ({cnt/400*100:.1f}%)")

# 4. Ghi ra file JSON chuẩn
out_path = "data/stage_c_cut2_questions.json"
with open(out_path, "w", encoding="utf-8") as f_out:
    json.dump(cut2_questions, f_out, ensure_ascii=False, indent=2)

print(f"\n>>> ĐÃ LƯU THÀNH CÔNG 400 CÂU HỎI LÁT CẮT 2 VÀO {out_path}! <<<")
