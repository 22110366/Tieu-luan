import json
import re
import sys
import numpy as np

sys.stdout.reconfigure(encoding='utf-8')

# 1. Đọc kết quả chạy Giai đoạn A từ benchmark_stage_a_runs.jsonl
runs_file = r"c:\ncTLCN\data\benchmark_stage_a_runs.jsonl"
runs_c5 = []
runs_c6 = []

with open(runs_file, "r", encoding="utf-8") as f:
    for line in f:
        r = json.loads(line)
        if r["config"] == "C5_PROPOSED_V1_STRICT":
            runs_c5.append(r)
        elif r["config"] == "C6_PROPOSED_V2_MACRO":
            runs_c6.append(r)

print(f"Tổng số bản ghi đọc được: C5={len(runs_c5)}, C6={len(runs_c6)}")

# Kiểm tra s1 <= 0.44 trên 3 draws (600 lượt của C5/C6)
TAU_LOW = 0.44
low_c5 = [r for r in runs_c5 if r["s1"] <= TAU_LOW]
low_c6 = [r for r in runs_c6 if r["s1"] <= TAU_LOW]

print(f"\n--- PHÂN BỐ VÙNG LOW_CONFIDENCE (s1 <= {TAU_LOW}) TRÊN 600 LƯỢT CHẠY ---")
print(f"Số câu có s1 <= {TAU_LOW}: {len(low_c5)} / 600 ({len(low_c5)/600*100:.2f}%)")

# Phân bổ theo từng draw
for d_name in ["draw_seed_42", "draw_seed_100", "draw_seed_2026"]:
    d_c5 = [r for r in runs_c5 if r["draw"] == d_name]
    d_low = [r for r in d_c5 if r["s1"] <= TAU_LOW]
    print(f"  • {d_name}: {len(d_low)} / {len(d_c5)} câu có s1 <= {TAU_LOW}")

# Thống kê s1 distribution trên toàn bộ 600 lượt
all_s1 = [r["s1"] for r in runs_c5]
print(f"\nPhân vị điểm s1 trên 600 lượt:")
print(f"  Min: {np.min(all_s1):.4f}")
print(f"  Percentile 1%: {np.percentile(all_s1, 1):.4f}")
print(f"  Percentile 5%: {np.percentile(all_s1, 5):.4f}")
print(f"  Percentile 10%: {np.percentile(all_s1, 10):.4f}")
print(f"  Percentile 25%: {np.percentile(all_s1, 25):.4f}")
print(f"  Median (50%): {np.percentile(all_s1, 50):.4f}")
print(f"  Percentile 75%: {np.percentile(all_s1, 75):.4f}")
print(f"  Max: {np.max(all_s1):.4f}")

# 2. Kiểm tra từ khóa Macro Intent
macro_patterns = [
    r"\btổng kết\b", r"\btóm tắt\b", r"\btổng quan\b", r"\btất cả\b",
    r"\btoàn bộ\b", r"\btuần qua\b", r"\btháng qua\b", r"\bhôm qua\b",
    r"\blần trước\b", r"\bnhớ lại\b", r"\bnhắc lại\b", r"\bđã thảo luận\b",
    r"\bnhững gì\b", r"\bsummarize\b", r"\boverview\b", r"\brecap\b"
]
macro_regex = re.compile("|".join(macro_patterns), re.IGNORECASE)

# Đọc metadata câu hỏi để lấy text gốc
meta_file = r"c:\ncTLCN\data\benchmark_test_draws_metadata.json"
with open(meta_file, "r", encoding="utf-8") as f:
    meta = json.load(f)

print("\n--- KIỂM TRA TỪ KHÓA MACRO INTENT TRÊN TOÀN BỘ CÂU HỎI CỦA 3 DRAWS ---")
macro_matched_in_draws = []
for d_name in ["draw_seed_42", "draw_seed_100", "draw_seed_2026"]:
    qs = meta["draws"][d_name]["questions"]
    for q in qs:
        txt = q["question"]
        if macro_regex.search(txt):
            macro_matched_in_draws.append({
                "draw": d_name,
                "uid": q["uid"],
                "cat": q["cat_num"],
                "question": txt,
                "matched": macro_regex.findall(txt)
            })

print(f"Số câu khớp regex macro_patterns trong 3 draws: {len(macro_matched_in_draws)}")
for m in macro_matched_in_draws[:10]:
    print(f"  - [{m['draw']}] Cat {m['cat']}: \"{m['question']}\" -> Khớp: {m['matched']}")

# Đối chiếu với s1 của các câu khớp regex này
if macro_matched_in_draws:
    print("\nĐiểm s1 của các câu khớp regex macro:")
    for m in macro_matched_in_draws:
        # Tìm trong runs_c5
        matching_runs = [r for r in runs_c5 if r["draw"] == m["draw"] and r["uid"] == m["uid"]]
        if matching_runs:
            r = matching_runs[0]
            print(f"  UID {m['uid']}: s1 = {r['s1']:.4f}, ds = {r['delta_s']:.4f}, zone = {r['zone']}, decision = {r['decision']}")

# Kiểm tra nếu s1 <= TAU_LOW có câu nào không
if len(low_c5) > 0:
    print(f"\nChi tiết {len(low_c5)} câu có s1 <= {TAU_LOW}:")
    for r in low_c5:
        print(f"  UID: {r['uid']}, draw: {r['draw']}, Cat: {r['cat_num']}, s1: {r['s1']:.4f}, GT: {r['ground_truth']}")
