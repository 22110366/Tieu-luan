import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

with open("data/stage_c_cut2_questions.json", "r", encoding="utf-8") as f:
    cut2_q = json.load(f)

with open("data/longmemeval_s_raw.json", "r", encoding="utf-8") as f:
    raw_dict = {it["question_id"]: it for it in json.load(f)}

total_turns = 0
for q in cut2_q:
    qid = q["uid"].replace("longmem_", "")
    raw_item = raw_dict[qid]
    sessions = raw_item.get("haystack_sessions", [])
    for s in sessions:
        total_turns += len(s)

print(f"Tổng số turns/traces cho 400 câu Lát cắt 2: {total_turns}")
