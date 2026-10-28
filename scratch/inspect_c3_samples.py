import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

with open('data/benchmark_stage_b_runs.jsonl', 'r', encoding='utf-8') as f:
    records = [json.loads(line) for line in f if line.strip()]

c3_recs = [r for r in records if r.get('config') == 'C3_ALWAYS_RETRIEVE_SCORE_CUTOFF']
cat1_c3 = [r for r in c3_recs if r.get('cat_num') == 1]
cat2_c3 = [r for r in c3_recs if r.get('cat_num') == 2]

print("=== C3 Cat 1 Sample Predictions (First 5) ===")
for r in cat1_c3[:5]:
    print(f"UID: {r['uid']}")
    print(f"  Q: {r['question']}")
    print(f"  GT: {r['ground_truth_answer']}")
    print(f"  Pred: {r['prediction_text']}")
    print(f"  Judge: {r['judge_raw_verdict']}")
    print(f"  Correct: {r['is_correct']}, F1: {r['token_f1']}")
    print("-" * 50)

print("\n=== C3 Cat 2 Sample Predictions (First 5) ===")
for r in cat2_c3[:5]:
    print(f"UID: {r['uid']}")
    print(f"  Q: {r['question']}")
    print(f"  GT: {r['ground_truth_answer']}")
    print(f"  Pred: {r['prediction_text']}")
    print(f"  Judge: {r['judge_raw_verdict']}")
    print(f"  Correct: {r['is_correct']}, F1: {r['token_f1']}")
    print("-" * 50)
