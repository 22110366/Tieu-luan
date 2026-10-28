import json
import sys

if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

with open('data/stage_b_human_verification_sample.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print("| # | ID | Config | Cat | Question | Ground Truth | Prediction (trích) | Judge | Human | Đồng thuận? | Lẫn lộn NN? |")
print("|---|---|---|---|---|---|---|---|---|---|---|")

for i, item in enumerate(data, 1):
    q_short = item['question'][:30] + '...' if len(item['question']) > 30 else item['question']
    gt_short = item['ground_truth'][:25] + '...' if len(item['ground_truth']) > 25 else item['ground_truth']
    pred_clean = item['prediction'].replace('\n', ' ')
    pred_short = pred_clean[:35] + '...' if len(pred_clean) > 35 else pred_clean
    jv = item['judge_verdict']
    hv = item['human_verdict']
    agree = "MATCH" if jv == hv else "**MISMATCH**"
    lang = "CÓ (TV)" if item.get('language_mixed') else "Không (EN)"
    cfg_short = item['config'].replace('ALWAYS_RETRIEVE_', '').replace('PROPOSED_', '')
    print(f"| {i} | `{item['id']}` | {cfg_short} | {item['cat_num']} | {q_short} | {gt_short} | {pred_short} | {jv} | {hv} | {agree} | {lang} |")
