import json
import scipy.stats as stats
import sys

if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

log_path = 'data/benchmark_stage_b_runs.jsonl'
with open(log_path, 'r', encoding='utf-8') as f:
    records = [json.loads(line) for line in f if line.strip()]

# Lọc các bản ghi thuộc Category 5 (N=40 mỗi cấu hình)
cat5_records = [r for r in records if r.get('cat_num') == 5]

config_maps = {}
for r in cat5_records:
    cfg = r['config']
    if cfg not in config_maps:
        config_maps[cfg] = {}
    config_maps[cfg][r['uid']] = r

print(f"Tổng số bản ghi Cat 5: {len(cat5_records)}")
for cfg, qmap in config_maps.items():
    corr = sum(1 for r in qmap.values() if r.get('is_correct'))
    print(f"  {cfg:32s}: {corr}/{len(qmap)} ({corr/len(qmap)*100:.1f}%)")

pairs = [
    ('C6_PROPOSED_V2_MACRO', 'C1_FULL_CONTEXT', 'C6 vs C1'),
    ('C6_PROPOSED_V2_MACRO', 'C4_SINGLE_THRESHOLD', 'C6 vs C4'),
    ('C6_PROPOSED_V2_MACRO', 'C2_ALWAYS_RETRIEVE_TOP_K', 'C6 vs C2'),
    ('C6_PROPOSED_V2_MACRO', 'C3_ALWAYS_RETRIEVE_SCORE_CUTOFF', 'C6 vs C3'),
    ('C6_PROPOSED_V2_MACRO', 'C5_PROPOSED_V1_STRICT', 'C6 vs C5'),
]

print("\n" + "=" * 80)
print("KIỂM ĐỊNH MCNEMAR RIÊNG CHO CATEGORY 5 (ADVERSARIAL / FALSE-PREMISE, N=40 CẶP CÂU)")
print("=" * 80)
print(f"{'Cặp so sánh':<25} | {'b (A đúng, B sai)':<18} | {'c (B đúng, A sai)':<18} | {'Chi2':<8} | {'p-value':<12} | {'Ý nghĩa thống kê'}")
print("-" * 80)

for cfg_a, cfg_b, label in pairs:
    map_a = config_maps[cfg_a]
    map_b = config_maps[cfg_b]
    
    common_uids = [u for u in map_a if u in map_b]
    b = 0
    c = 0
    both_correct = 0
    both_wrong = 0
    
    for uid in common_uids:
        ra = map_a[uid].get('is_correct', False)
        rb = map_b[uid].get('is_correct', False)
        if ra and not rb:
            b += 1
        elif rb and not ra:
            c += 1
        elif ra and rb:
            both_correct += 1
        else:
            both_wrong += 1
            
    # McNemar with continuity correction: (|b - c| - 1)^2 / (b + c)
    if b + c > 0:
        chi2 = ((abs(b - c) - 1.0) ** 2) / (b + c) if abs(b - c) >= 1 else 0.0
        p_val = stats.chi2.sf(chi2, 1)
        # Exact binomial test for small b+c (recommended when b+c < 25)
        # Two-sided binomial test with p=0.5
        binom_res = stats.binomtest(b, b + c, 0.5, alternative='two-sided')
        p_exact = binom_res.pvalue
    else:
        chi2 = 0.0
        p_val = 1.0
        p_exact = 1.0
        
    sig = "Có ý nghĩa (p < 0.05)" if p_exact < 0.05 else "KHÔNG có ý nghĩa (p >= 0.05)"
    print(f"{label:<25} | {b:<18} | {c:<18} | {chi2:<8.4f} | {p_exact:<12.4e} | {sig} (Exact p={p_exact:.4f})")

print("=" * 80)
