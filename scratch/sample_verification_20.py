import json
import random
import sys

sys.stdout.reconfigure(encoding='utf-8')

with open('data/benchmark_stage_b_runs.jsonl', 'r', encoding='utf-8') as f:
    records = [json.loads(line) for line in f if line.strip()]

print(f"Tổng số bản ghi đọc được: {len(records)}")

rng = random.Random(42)

# Mục tiêu: Chọn 20 câu theo tiêu chí nghiêm ngặt của Việc Q:
# - Rải đều qua các cấu hình (C1: 3, C2: 3, C3: 5 (ưu tiên C3), C4: 3, C5: 3, C6: 3 = 20)
# - Bắt buộc có các câu từ C3/Cat1/Cat2
# - Rải đều các Category (Cat 1, 2, 3, 4, 5)
# - Đa dạng kết quả (Judge YES, Judge NO, Judge Error)

configs = [
    'C1_FULL_CONTEXT',
    'C2_ALWAYS_RETRIEVE_TOP_K',
    'C3_ALWAYS_RETRIEVE_SCORE_CUTOFF',
    'C4_SINGLE_THRESHOLD',
    'C5_PROPOSED_V1_STRICT',
    'C6_PROPOSED_V2_MACRO'
]

selected = []

# 1. Bắt buộc lấy mẫu từ C3 ở Cat 1 và Cat 2 (4 câu)
c3_cat1 = [r for r in records if r['config'] == 'C3_ALWAYS_RETRIEVE_SCORE_CUTOFF' and r['cat_num'] == 1]
c3_cat2 = [r for r in records if r['config'] == 'C3_ALWAYS_RETRIEVE_SCORE_CUTOFF' and r['cat_num'] == 2]
rng.shuffle(c3_cat1)
rng.shuffle(c3_cat2)
selected.append(c3_cat1[0]) # C3 Cat 1
selected.append(c3_cat1[1]) # C3 Cat 1
selected.append(c3_cat2[0]) # C3 Cat 2
selected.append(c3_cat2[1]) # C3 Cat 2

# Thêm 1 câu C3 ở Cat 5 (nơi C3 có kết quả 77.5%)
c3_cat5 = [r for r in records if r['config'] == 'C3_ALWAYS_RETRIEVE_SCORE_CUTOFF' and r['cat_num'] == 5]
rng.shuffle(c3_cat5)
selected.append(c3_cat5[0])

# 2. C1 (3 câu: Cat 1, Cat 4, Cat 5)
for cat in [1, 4, 5]:
    pool = [r for r in records if r['config'] == 'C1_FULL_CONTEXT' and r['cat_num'] == cat]
    rng.shuffle(pool)
    selected.append(pool[0])

# 3. C2 (3 câu: Cat 2, Cat 3, Cat 5)
for cat in [2, 3, 5]:
    pool = [r for r in records if r['config'] == 'C2_ALWAYS_RETRIEVE_TOP_K' and r['cat_num'] == cat]
    rng.shuffle(pool)
    selected.append(pool[0])

# 4. C4 (3 câu: Cat 1, Cat 3, Cat 5)
for cat in [1, 3, 5]:
    pool = [r for r in records if r['config'] == 'C4_SINGLE_THRESHOLD' and r['cat_num'] == cat]
    rng.shuffle(pool)
    selected.append(pool[0])

# 5. C5 (3 câu: Cat 2, Cat 4, Cat 5)
for cat in [2, 4, 5]:
    pool = [r for r in records if r['config'] == 'C5_PROPOSED_V1_STRICT' and r['cat_num'] == cat]
    rng.shuffle(pool)
    selected.append(pool[0])

# 6. C6 (3 câu: Cat 3, Cat 4, Cat 5)
for cat in [3, 4, 5]:
    pool = [r for r in records if r['config'] == 'C6_PROPOSED_V2_MACRO' and r['cat_num'] == cat]
    rng.shuffle(pool)
    selected.append(pool[0])

assert len(selected) == 20, f"Expected 20, got {len(selected)}"

output_list = []
for idx, r in enumerate(selected, 1):
    output_list.append({
        "sample_index": idx,
        "id": r.get("uid"),
        "config": r.get("config"),
        "cat_num": r.get("cat_num"),
        "question": r.get("question"),
        "ground_truth": r.get("ground_truth_answer"),
        "prediction": r.get("prediction_text"),
        "judge_verdict": "YES" if r.get("is_correct") else "NO",
        "judge_raw_response": r.get("judge_raw_verdict"),
        "token_f1": round(r.get("token_f1", 0.0), 4),
        "prompt_tokens": r.get("tokens_prompt_gen", 0),
        "human_verdict": None,
        "human_notes": ""
    })

out_path = 'data/stage_b_human_verification_sample.json'
with open(out_path, 'w', encoding='utf-8') as f_out:
    json.dump(output_list, f_out, ensure_ascii=False, indent=2)

print(f"Đã xuất thành công 20 câu thẩm định vào {out_path}!")
