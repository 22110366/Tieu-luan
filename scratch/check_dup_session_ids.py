import json

with open("data/stage_c_cut2_questions.json", "r", encoding="utf-8") as f:
    cut2_questions = json.load(f)

with open("data/longmemeval_s_raw.json", "r", encoding="utf-8") as f:
    raw_dict = {it["question_id"]: it for it in json.load(f)}

for q in cut2_questions[:10]:
    qid = q["uid"].replace("longmem_", "")
    raw_item = raw_dict[qid]
    s_ids = raw_item.get("haystack_session_ids", [])
    if len(s_ids) != len(set(s_ids)):
        print(f"Question {qid} has duplicate session_ids: total {len(s_ids)}, unique {len(set(s_ids))}")
        # print duplicates
        seen = set()
        dups = set()
        for s in s_ids:
            if s in seen:
                dups.add(s)
            seen.add(s)
        print(f"  Duplicates: {dups}")
