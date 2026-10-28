import json
import sys
sys.stdout.reconfigure(encoding='utf-8')

# Nạp LoCoMo Out-of-sample (locomo[2:10])
with open("data/locomo10_raw.json", "r", encoding="utf-8") as f:
    locomo = json.load(f)

# Nạp LongMemEval
with open("data/longmemeval_s_raw.json", "r", encoding="utf-8") as f:
    longmem = json.load(f)

# Phân loại câu hỏi LoCoMo out-of-sample theo category
oos_convs = locomo[2:10]
by_cat = {1: [], 2: [], 3: [], 4: [], 5: []}

for conv in oos_convs:
    sid = conv.get("sample_id", "")
    for q_idx, qa in enumerate(conv.get("qa", [])):
        cat = qa.get("category")
        if cat in by_cat:
            uid = f"{sid}_qa_{q_idx:04d}_cat{cat}"
            ans = qa.get("answer", "")
            if cat == 5 and (not ans or str(ans).strip().lower() in ["none", "null"]):
                ans = "None / The event never occurred / Not mentioned in the conversation."
            by_cat[cat].append({
                "uid": uid,
                "question": qa.get("question", ""),
                "ground_truth": ans,
                "category": cat,
                "benchmark": "locomo",
                "sample_id": sid
            })

# Lấy 1 câu LongMemEval Abstention
abs_longmem = [it for it in longmem if "_abs" in str(it.get("question_id", ""))][0]
longmem_sample = {
    "uid": f"longmem_{abs_longmem['question_id']}",
    "question": abs_longmem["question"],
    "ground_truth": abs_longmem["answer"],
    "category": "abstention",
    "benchmark": "longmemeval",
    "sample_id": "longmemeval"
}

# Chọn 10 câu đại diện
selected_10 = [
    by_cat[1][0], by_cat[1][1],  # 2 câu Cat 1
    by_cat[2][0], by_cat[2][1],  # 2 câu Cat 2
    by_cat[4][0], by_cat[4][1],  # 2 câu Cat 4
    by_cat[3][0],                # 1 câu Cat 3
    by_cat[5][0], by_cat[5][1],  # 2 câu Cat 5
    longmem_sample               # 1 câu LongMemEval Abstention
]

print(f"Đã chọn {len(selected_10)} câu mẫu phân tầng:")
for idx, q in enumerate(selected_10, 1):
    print(f"  {idx}. [{q['benchmark']} - Cat {q['category']}] {q['uid']}: {q['question']}")

with open("data/stage_c_smoke_test_questions.json", "w", encoding="utf-8") as f:
    json.dump(selected_10, f, ensure_ascii=False, indent=2)

print("Đã lưu vào data/stage_c_smoke_test_questions.json thành công!")
