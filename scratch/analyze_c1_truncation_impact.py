import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

# Load Stage B runs
with open('data/benchmark_stage_b_runs.jsonl', 'r', encoding='utf-8') as f:
    records = [json.loads(line) for line in f if line.strip() and '"config": "C1_FULL_CONTEXT"' in line]

print(f"Total C1 records analyzed: {len(records)}")

with open('data/locomo10_raw.json', 'r', encoding='utf-8') as f:
    locomo = json.load(f)

qa_evidence_map = {}
for conv in locomo[6:10]:
    sid = conv.get('sample_id', '')
    conv_dict = conv.get('conversation', {})
    sessions = [k for k in conv_dict.keys() if k.startswith('session_') and not k.endswith('_date_time')]
    total_sessions = len(sessions)
    
    for q_idx, qa in enumerate(conv.get('qa', [])):
        cat = qa.get('category')
        uid = f"{sid}_qa_{q_idx:04d}_cat{cat}"
        ev = qa.get('evidence', [])
        qa_evidence_map[uid] = {
            'evidence': ev,
            'category': cat,
            'total_sessions': total_sessions
        }

wrong_recs = [r for r in records if r.get('is_correct') is False]
correct_recs = [r for r in records if r.get('is_correct') is True]

print(f"Total correct: {len(correct_recs)}, Total incorrect: {len(wrong_recs)}")

first_half_wrong = 0
second_half_wrong = 0
first_80_pct_wrong = 0
last_20_pct_wrong = 0
valid_factual_wrong = 0

for r in wrong_recs:
    uid = r['uid']
    ev_info = qa_evidence_map.get(uid, {})
    ev = ev_info.get('evidence', [])
    cat = r['cat_num']
    if cat == 5:
        continue  # Adversarial / Unanswerable
    if not ev:
        continue
    
    # Parse session index from evidence format e.g. "D1:27" or "D12:5"
    sess_nums = []
    for item in ev:
        m = re.search(r"D(\d+):", str(item))
        if m:
            sess_nums.append(int(m.group(1)))
    
    if not sess_nums:
        continue
        
    avg_sess = sum(sess_nums) / len(sess_nums)
    tot_sess = ev_info.get('total_sessions', 30)
    rel_pos = avg_sess / tot_sess
    valid_factual_wrong += 1
    
    if rel_pos <= 0.5:
        first_half_wrong += 1
    else:
        second_half_wrong += 1
        
    if rel_pos <= 0.8:
        first_80_pct_wrong += 1
    else:
        last_20_pct_wrong += 1

print(f"\nPhân tích {valid_factual_wrong} câu hỏi Factual (Categories 1-4) mà C1 trả lời SAI:")
print(f"  - Bằng chứng nằm ở NỬA ĐẦU hội thoại (Session <= 50% thời gian): {first_half_wrong} / {valid_factual_wrong} ({first_half_wrong/max(1, valid_factual_wrong)*100:.1f}%)")
print(f"  - Bằng chứng nằm ở NỬA SAU hội thoại (Session > 50% thời gian): {second_half_wrong} / {valid_factual_wrong} ({second_half_wrong/max(1, valid_factual_wrong)*100:.1f}%)")
print(f"  - Bằng chứng nằm ngoài cửa sổ ngữ cảnh (80% Session đầu bị CẮT BỎ): {first_80_pct_wrong} / {valid_factual_wrong} ({first_80_pct_wrong/max(1, valid_factual_wrong)*100:.1f}%)")
print(f"  - Bằng chứng nằm trong cửa sổ ngữ cảnh giữ lại (20% Session cuối): {last_20_pct_wrong} / {valid_factual_wrong} ({last_20_pct_wrong/max(1, valid_factual_wrong)*100:.1f}%)")
