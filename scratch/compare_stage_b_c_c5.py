import json

stage_b_file = 'data/benchmark_stage_b_runs.jsonl'
stage_c_file = 'data/stage_c_run2_results.jsonl'

# 1. Stage B C5
b_c5 = []
with open(stage_b_file, 'r', encoding='utf-8') as f:
    for line in f:
        r = json.loads(line)
        if r.get('config') == 'C5_PROPOSED_V1_STRICT':
            b_c5.append(r)

print('Stage B C5 total records:', len(b_c5))
b_tiers = {}
for r in b_c5:
    k = (r.get('tier_used'), r.get('gating_decision'), r.get('gating_zone'))
    b_tiers[k] = b_tiers.get(k, 0) + 1
print('Stage B C5 (tier_used, gating_decision, gating_zone):')
for k, v in sorted(b_tiers.items()):
    print(' ', k, ':', v)

# 2. Stage C C5
c_c5 = []
with open(stage_c_file, 'r', encoding='utf-8') as f:
    for line in f:
        r = json.loads(line)
        if r.get('config') == 'C5_PROPOSED_V1_STRICT':
            c_c5.append(r)

print('\nStage C C5 total records:', len(c_c5))
c_tiers = {}
for r in c_c5:
    s1 = r.get('gating_s1')
    dec = r.get('gating_decision')
    tier = 2 if (s1 is not None and 0.35 <= s1 < 0.58) else 1
    k = (tier, dec)
    c_tiers[k] = c_tiers.get(k, 0) + 1
print('Stage C C5 (tier, gating_decision):')
for k, v in sorted(c_tiers.items()):
    print(' ', k, ':', v)

# 3. UID analysis
b_uids = {r['uid'] for r in b_c5}
c_uids = {r['uid'] for r in c_c5}
common_uids = b_uids.intersection(c_uids)
print('\nTotal UIDs in Stage B:', len(b_uids))
print('Total UIDs in Stage C:', len(c_uids))
print('Common UIDs between Stage B and Stage C:', len(common_uids))

b_tier2_uids = {r['uid'] for r in b_c5 if r.get('tier_used') == 2 or r.get('gating_zone') == 'AMBIGUOUS'}
c_tier2_uids = {r['uid'] for r in c_c5 if 0.35 <= r.get('gating_s1', 0) < 0.58}
print('Stage B Tier 2 UIDs count:', len(b_tier2_uids))
print('Stage C Tier 2 UIDs count:', len(c_tier2_uids))
overlap_tier2 = b_tier2_uids.intersection(c_tier2_uids)
print('Overlap Tier 2 UIDs count:', len(overlap_tier2))

if overlap_tier2:
    print('\nSample overlapping UIDs:')
    for uid in list(overlap_tier2)[:5]:
        b_rec = next(r for r in b_c5 if r['uid'] == uid)
        c_rec = next(r for r in c_c5 if r['uid'] == uid)
        print(f'UID {uid}:')
        print(f"  Stage B: decision={b_rec.get('gating_decision')}, tier={b_rec.get('tier_used')}, zone={b_rec.get('gating_zone')}")
        print(f"  Stage C: decision={c_rec.get('gating_decision')}, s1={c_rec.get('gating_s1')}, tokens={c_rec.get('gating_tokens')}")
