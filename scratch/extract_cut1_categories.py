import json
from collections import defaultdict

data = defaultdict(dict)
for p in ['data/stage_c_run1_results.jsonl', 'data/stage_c_run2_results.jsonl']:
    with open(p, 'r', encoding='utf-8') as f:
        for l in f:
            if not l.strip():
                continue
            r = json.loads(l)
            cfg = r.get('config')
            uid = r.get('uid')
            data[cfg][uid] = r

cfgs = [
    'C1_FULL_CONTEXT',
    'C2_ALWAYS_RETRIEVE_TOP_K',
    'C3_ALWAYS_RETRIEVE_SCORE_CUTOFF',
    'C4_SINGLE_THRESHOLD',
    'C5_PROPOSED_V1_STRICT',
    'C6_PROPOSED_V2_MACRO'
]
uids = list(data[cfgs[0]].keys())
cats = sorted(list(set(str(data[cfgs[0]][u].get('category')) for u in uids)))

print(f"{'Cat':<8} | {'N':<6} | " + " | ".join([f"{c[:8]:<8}" for c in cfgs]))
print("-" * 75)
for c in cats:
    cu = [u for u in uids if str(data[cfgs[0]][u].get('category')) == c]
    accs = []
    for cfg in cfgs:
        yes_cnt = sum(1 for u in cu if data[cfg][u].get('judge_decision') == 'YES')
        acc = yes_cnt / len(cu) * 100.0
        accs.append(f"{acc:6.1f}%")
    print(f"{c:<8} | {len(cu):<6} | " + " | ".join(accs))
