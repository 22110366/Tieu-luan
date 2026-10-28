import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

with open('data/benchmark_stage_b_runs.jsonl', 'r', encoding='utf-8') as f:
    records = [json.loads(line) for line in f if line.strip()]

c5 = {r['uid']: r for r in records if r.get('config') == 'C5_PROPOSED_V1_STRICT'}
c6 = {r['uid']: r for r in records if r.get('config') == 'C6_PROPOSED_V2_MACRO'}

diffs = []
for u in c5:
    if c5[u]['is_correct'] != c6[u]['is_correct']:
        diffs.append((u, c5[u], c6[u]))

print(f"Tổng số ca có phán quyết khác nhau: {len(diffs)} / 200")
for idx, (u, r5, r6) in enumerate(diffs[:6], 1):
    print(f"\n--- [VÍ DỤ {idx}] UID: {u} (Cat {r5['cat_num']}) ---")
    print(f"  Câu hỏi: {r5['question']}")
    print(f"  Ground Truth: {r5['ground_truth_answer']}")
    print(f"  C5 (Acc={r5['is_correct']}, Judge={r5['judge_raw_verdict']}):")
    print(f"     \"{r5['prediction_text']}\"")
    print(f"  C6 (Acc={r6['is_correct']}, Judge={r6['judge_raw_verdict']}):")
    print(f"     \"{r6['prediction_text']}\"")
