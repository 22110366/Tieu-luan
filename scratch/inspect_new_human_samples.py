import json
import sys

if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

with open('data/stage_b_human_verification_sample.json', 'r', encoding='utf-8') as f:
    samples = json.load(f)

print(f"Tổng số mẫu cần thẩm định: {len(samples)}")
for i, s in enumerate(samples, 1):
    print(f"\n--- MẪU #{i} ---")
    print(f"ID: {s['id']} | Config: {s['config']} | Category: {s['cat_num']}")
    print(f"Question: {s['question']}")
    print(f"Ground Truth: {s['ground_truth']}")
    print(f"Prediction: {s['prediction']}")
    print(f"Judge Verdict: {s['judge_verdict']} | F1: {s['f1_score']}")
