import json
import statistics

logs = [json.loads(line) for line in open('c:/ncTLCN/data/endurance_test_logs.jsonl', 'r', encoding='utf-8')]
by_win = {}
for r in logs:
    by_win.setdefault(r['window_idx'], []).append(r)

def percentile(data, p):
    s = sorted(data)
    k = (len(s) - 1) * p
    f = int(k)
    c = f + 1
    if c < len(s):
        return s[f] + (k - f) * (s[c] - s[f])
    return s[f]

print("WINDOW TIME DISTRIBUTION BREAKDOWN:")
print("-" * 120)
print(f"{'Window':<10} | {'Calls':<6} | {'Wall Mean (s)':<14} | {'Wall Std':<10} | {'Wall Min':<9} | {'Wall P50':<9} | {'Wall P95':<9} | {'Wall Max':<9} | {'Outliers (>4s)':<14}")
print("-" * 120)

for w_idx in range(4):
    recs = by_win[w_idx]
    walls = [r['wall_time_s'] for r in recs]
    outliers = [w for w in walls if w > 4.0]
    w_label = f"W{w_idx+1} ({(w_idx)*5}-{(w_idx+1)*5}m)"
    print(f"{w_label:<10} | {len(recs):<6} | {statistics.mean(walls):<14.3f} | {statistics.stdev(walls):<10.3f} | {min(walls):<9.3f} | {percentile(walls, 0.5):<9.3f} | {percentile(walls, 0.95):<9.3f} | {max(walls):<9.3f} | {len(outliers):<14}")
print("-" * 120)
