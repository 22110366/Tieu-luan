import json
from collections import Counter, defaultdict

with open('data/stage_c_run2_results.jsonl', 'r', encoding='utf-8') as f:
    c5_recs = [json.loads(line) for line in f if json.loads(line).get('config') == 'C5_PROPOSED_V1_STRICT']

print(f'Total C5 records: {len(c5_recs)}')

# Identify Tier 1 vs Tier 2
t2_recs = [r for r in c5_recs if r.get('gating_tokens', 0) > 0]
t1_recs = [r for r in c5_recs if r.get('gating_tokens', 0) == 0]

print(f'Tier 1 records: {len(t1_recs)}')
t1_ret = [r for r in t1_recs if r.get('gating_decision') == 'RETRIEVE']
t1_skip = [r for r in t1_recs if r.get('gating_decision') == 'SKIP']
print(f'  - Tier 1 RETRIEVE (s1 > 0.48): {len(t1_ret)} ({len(t1_ret)/len(c5_recs)*100:.2f}%)')
print(f'  - Tier 1 SKIP (s1 < 0.44): {len(t1_skip)} ({len(t1_skip)/len(c5_recs)*100:.2f}%)')

print(f'\nTier 2 records (0.44 <= s1 <= 0.48): {len(t2_recs)}')
t2_ret = [r for r in t2_recs if r.get('gating_decision') == 'RETRIEVE']
t2_skip = [r for r in t2_recs if r.get('gating_decision') == 'SKIP']
print(f'  - Tier 2 RETRIEVE (YES): {len(t2_ret)} ({len(t2_ret)/len(t2_recs)*100:.2f}%)')
print(f'  - Tier 2 SKIP (NO): {len(t2_skip)} ({len(t2_skip)/len(t2_recs)*100:.2f}%)')

# Total C5 Gating distribution now:
all_ret = [r for r in c5_recs if r.get('gating_decision') == 'RETRIEVE']
all_skip = [r for r in c5_recs if r.get('gating_decision') == 'SKIP']
print(f'\nOverall C5 Gating Distribution:')
print(f'  - Total RETRIEVE: {len(all_ret)} ({len(all_ret)/len(c5_recs)*100:.2f}%)')
print(f'  - Total SKIP: {len(all_skip)} ({len(all_skip)/len(c5_recs)*100:.2f}%)')

# Category breakdown of the 210 Tier 2 records:
cat_counts = Counter(str(r.get('category')) for r in t2_recs)
print('\nCategory breakdown of Tier 2 (210 questions):')
for cat, count in sorted(cat_counts.items()):
    cat_ret = sum(1 for r in t2_recs if str(r.get('category')) == cat and r.get('gating_decision') == 'RETRIEVE')
    cat_skip = sum(1 for r in t2_recs if str(r.get('category')) == cat and r.get('gating_decision') == 'SKIP')
    print(f'  Category {cat:32s}: Total={count:3d} | RETRIEVE={cat_ret:3d} ({cat_ret/count*100:.1f}%) | SKIP={cat_skip:2d} ({cat_skip/count*100:.1f}%)')

# List the 12 NO cases:
print('\nList of all 12 NO cases in Tier 2:')
for r in t2_skip:
    q = r.get('query', '')
    uid = r.get('uid', '')
    cat = r.get('category', '')
    s1 = r.get('gating_s1', 0.0)
    print(f'  UID: {uid} | Cat: {cat} | s1={s1:.4f} | Query: "{q}"')

# Overlap with Stage B 24 Tier 2 questions:
with open('data/benchmark_stage_b_runs.jsonl', 'r', encoding='utf-8') as f:
    b_recs = [json.loads(line) for line in f if json.loads(line).get('config') == 'C5_PROPOSED_V1_STRICT']

b_t2 = [r for r in b_recs if r.get('tier_used') == 2]
b_t2_uids = set(r.get('uid') for r in b_t2)
print(f'\nStage B Tier 2 overlap:')
print(f'  Total Stage B Tier 2 UIDs: {len(b_t2_uids)}')
matched_in_c = [r for r in t2_recs if r.get('uid') in b_t2_uids]
print(f'  Matched in Stage C Tier 2: {len(matched_in_c)} / {len(b_t2_uids)}')
b_ret = sum(1 for r in matched_in_c if r.get('gating_decision') == 'RETRIEVE')
b_skip = sum(1 for r in matched_in_c if r.get('gating_decision') == 'SKIP')
print(f'  Decisions on Stage B overlap in Stage C: RETRIEVE={b_ret} ({b_ret/len(matched_in_c)*100:.1f}%), SKIP={b_skip} ({b_skip/len(matched_in_c)*100:.1f}%)')
for r in matched_in_c:
    uid_val = r.get('uid')
    dec_val = r.get('gating_decision')
    cat_val = r.get('category')
    q_val = r.get('query', '')[:50]
    print(f'    - {uid_val}: Decision={dec_val}, Cat={cat_val}, Query="{q_val}..."')
