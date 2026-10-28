import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

# 1. Nạp LoCoMo (8 cuộc hội thoại Out-of-Sample: conv-41..50)
with open("data/locomo10_raw.json", "r", encoding="utf-8") as f:
    locomo = json.load(f)

oos_convs = locomo[2:10]
locomo_questions = []

for conv in oos_convs:
    sid = conv.get("sample_id", "")
    for q_idx, qa in enumerate(conv.get("qa", [])):
        cat = qa.get("category")
        uid = f"{sid}_qa_{q_idx:04d}_cat{cat}"
        ans = qa.get("answer", "")
        if cat == 5 and (not ans or str(ans).strip().lower() in ["none", "null"]):
            ans = "None / The event never occurred / Not mentioned in the conversation."
        locomo_questions.append({
            "uid": uid,
            "question": qa.get("question", ""),
            "ground_truth": str(ans),
            "category": cat,
            "benchmark": "locomo",
            "sample_id": sid,
            "turn_id": q_idx + 1
        })

print(f"Tổng số câu hỏi LoCoMo Out-of-Sample (8 hội thoại): {len(locomo_questions)} (kỳ vọng: 1682)")
assert len(locomo_questions) == 1682, f"Sai số câu LoCoMo: {len(locomo_questions)}"

# 2. Nạp LongMemEval (100 câu: 30 Abstention + 70 Factual phân tầng)
with open("data/longmemeval_s_raw.json", "r", encoding="utf-8") as f:
    longmem = json.load(f)

abs_list = []
factual_list = []

for it in longmem:
    qid = str(it.get("question_id", ""))
    qtype = str(it.get("question_type", ""))
    q = it.get("question", "")
    ans = it.get("answer", "")
    
    if "_abs" in qid:
        abs_list.append({
            "uid": f"longmem_{qid}",
            "question": q,
            "ground_truth": str(ans),
            "category": "abstention",
            "benchmark": "longmemeval",
            "sample_id": "longmemeval",
            "turn_id": len(abs_list) + 1
        })
    else:
        factual_list.append({
            "uid": f"longmem_{qid}",
            "question": q,
            "ground_truth": str(ans),
            "category": f"factual_{qtype}",
            "benchmark": "longmemeval",
            "sample_id": "longmemeval",
            "turn_id": len(factual_list) + 1
        })

print(f"LongMemEval: tìm thấy {len(abs_list)} câu Abstention, {len(factual_list)} câu Factual.")
assert len(abs_list) == 30, f"Số câu Abstention không đúng 30: {len(abs_list)}"

# Lấy phân tầng 70 câu Factual theo tỷ lệ các loại (multi-session, temporal, knowledge-update, single-session)
# Lấy đều đặn bằng bước nhảy
step = len(factual_list) / 70.0
selected_factual = [factual_list[int(i * step)] for i in range(70)]
assert len(selected_factual) == 70

longmem_100 = abs_list + selected_factual
print(f"LongMemEval đã chọn: {len(longmem_100)} câu (30 Abstention + 70 Factual).")

all_cut1_questions = locomo_questions + longmem_100
print(f"\n>>> TỔNG CỘNG LÁT CẮT 1: {len(all_cut1_questions)} câu hỏi (kỳ vọng: 1782 câu) <<<")
assert len(all_cut1_questions) == 1782, f"Sai lệch tổng số câu Lát cắt 1: {len(all_cut1_questions)}"

# Lưu vào file JSON chuẩn
out_path = "data/stage_c_cut1_questions.json"
with open(out_path, "w", encoding="utf-8") as f_out:
    json.dump(all_cut1_questions, f_out, ensure_ascii=False, indent=2)

print(f"Đã lưu thành công 1,782 câu hỏi Lát cắt 1 vào {out_path}!")
