import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

print("=== INSPECTING LOCOMO RAW ===")
with open("data/locomo10_raw.json", "r", encoding="utf-8") as f:
    locomo = json.load(f)

print(f"Tổng số conversations trong locomo10_raw.json: {len(locomo)}")
for idx, conv in enumerate(locomo):
    sid = conv.get("sample_id", f"idx_{idx}")
    qa_list = conv.get("qa", [])
    conv_turns = conv.get("conversation", [])
    # count turns
    total_turns = 0
    if isinstance(conv_turns, list):
        total_turns = len(conv_turns)
    elif isinstance(conv_turns, dict):
        total_turns = sum(len(v) if isinstance(v, list) else 1 for v in conv_turns.values())
    print(f"  [{idx}] sample_id: {sid} | qa_count: {len(qa_list)} | sessions/turns: {total_turns}")

print("\n=== INSPECTING LONGMEMEVAL RAW ===")
with open("data/longmemeval_s_raw.json", "r", encoding="utf-8") as f:
    longmem = json.load(f)

print(f"Tổng số questions trong longmemeval_s_raw.json: {len(longmem)}")
qtypes = {}
abs_count = 0
for it in longmem:
    qid = str(it.get("question_id", ""))
    qtype = str(it.get("question_type", "unknown"))
    if "_abs" in qid:
        abs_count += 1
    qtypes[qtype] = qtypes.get(qtype, 0) + 1

print(f"LongMemEval question types: {qtypes}")
print(f"LongMemEval abstention count: {abs_count}")

# Check which ones were used in Cut 1
with open("data/stage_c_cut1_questions.json", "r", encoding="utf-8") as f:
    cut1_q = json.load(f)

cut1_uids = set(q["uid"] for q in cut1_q)
print(f"\nTổng số câu trong Cut 1: {len(cut1_q)} (unique: {len(cut1_uids)})")
cut1_benchmarks = {}
cut1_convs = {}
for q in cut1_q:
    bm = q.get("benchmark")
    cut1_benchmarks[bm] = cut1_benchmarks.get(bm, 0) + 1
    sid = q.get("sample_id")
    cut1_convs[sid] = cut1_convs.get(sid, 0) + 1

print(f"Cut 1 by benchmark: {cut1_benchmarks}")
print(f"Cut 1 by sample_id: {cut1_convs}")
