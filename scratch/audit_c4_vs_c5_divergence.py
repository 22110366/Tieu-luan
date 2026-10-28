import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

with open('data/stage_c_run2_results.jsonl', 'r', encoding='utf-8') as f:
    recs = [json.loads(line) for line in f if line.strip()]

c5_map = {r['uid']: r for r in recs if r.get('config') == 'C5_PROPOSED_V1_STRICT'}
c4_map = {r['uid']: r for r in recs if r.get('config') == 'C4_SINGLE_THRESHOLD'}

t1_ret_uids = [uid for uid, r in c5_map.items() if r.get('gating_decision') == 'RETRIEVE' and r.get('gating_tokens', 0) == 0]

c4_yes_c5_no = [u for u in t1_ret_uids if c4_map[u].get('judge_decision') == 'YES' and c5_map[u].get('judge_decision') == 'NO']

print(f'Total C4=YES and C5=NO in Tier 1 RETRIEVE: {len(c4_yes_c5_no)}')
print('=' * 80)
for u in c4_yes_c5_no[:6]:
    r4 = c4_map[u]
    r5 = c5_map[u]
    k5 = r5.get('episodes_retrieved')
    if isinstance(k5, list): k5 = len(k5)
    print(f"UID: {u} | Category: {r4.get('category')}")
    print(f"Query: {r4.get('query')}")
    print(f"Ground Truth: {r4.get('ground_truth')}")
    print(f"C4 (K=5): Pred: \"{r4.get('prediction')}\"")
    print(f"C5 (K={k5}): Pred: \"{r5.get('prediction')}\"")
    print('-' * 80)
