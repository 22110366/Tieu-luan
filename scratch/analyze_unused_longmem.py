import json

with open("data/longmemeval_s_raw.json", "r", encoding="utf-8") as f:
    longmem = json.load(f)

with open("data/stage_c_cut1_questions.json", "r", encoding="utf-8") as f:
    cut1_q = json.load(f)

cut1_uids = set(q["uid"] for q in cut1_q)

unused_longmem = []
used_longmem = []
for it in longmem:
    qid = str(it.get("question_id", ""))
    uid = f"longmem_{qid}"
    if uid in cut1_uids:
        used_longmem.append(it)
    else:
        unused_longmem.append(it)

print(f"LongMemEval total: {len(longmem)}")
print(f"LongMemEval used in Cut 1: {len(used_longmem)}")
print(f"LongMemEval unused: {len(unused_longmem)}")

types_unused = {}
for it in unused_longmem:
    t = it.get("question_type", "unknown")
    types_unused[t] = types_unused.get(t, 0) + 1

print(f"Unused LongMemEval by type: {types_unused}")
