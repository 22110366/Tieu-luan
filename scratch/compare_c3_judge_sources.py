import json
import math
import sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding='utf-8')

path = r"c:\ncTLCN\data\stage_c_run1_results.jsonl"
with open(path, "r", encoding="utf-8") as f:
    records = [json.loads(line) for line in f if line.strip()]

c3_records = [r for r in records if r["config"] == "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF"]
print(f"Tổng số bản ghi C3: {len(c3_records)}")

g_direct = [r for r in c3_records if r.get("judge_source") == "google_direct"]
p_shop = [r for r in c3_records if r.get("judge_source") == "proxy_shopaikey"]

print(f"Số lượng google_direct: {len(g_direct)}")
print(f"Số lượng proxy_shopaikey: {len(p_shop)}")

def wilson_ci(k, n, z=1.96):
    if n == 0:
        return 0, 0, 0
    p = k / n
    denom = 1 + (z**2) / n
    center = (p + (z**2) / (2 * n)) / denom
    margin = z * math.sqrt((p * (1 - p) + (z**2) / (4 * n)) / n) / denom
    return p * 100, (center - margin) * 100, (center + margin) * 100

g_correct = sum(1 for r in g_direct if r["is_correct"])
p_correct = sum(1 for r in p_shop if r["is_correct"])

g_p, g_low, g_high = wilson_ci(g_correct, len(g_direct))
p_p, p_low, p_high = wilson_ci(p_correct, len(p_shop))

print(f"\n1. RAW ACCURACY VÀ WILSON 95% CI:")
print(f"  - google_direct:   {g_correct}/{len(g_direct)} = {g_p:.2f}% (95% CI: [{g_low:.2f}%, {g_high:.2f}%])")
print(f"  - proxy_shopaikey: {p_correct}/{len(p_shop)} = {p_p:.2f}% (95% CI: [{p_low:.2f}%, {p_high:.2f}%])")
print(f"  - Chênh lệch thô: {abs(g_p - p_p):.2f}%")

# Kiểm tra phân bố Category giữa 2 nhóm
print(f"\n2. PHÂN BỐ CATEGORY GIỮA 2 NHÓM:")
g_cats = Counter(str(r["category"]) for r in g_direct)
p_cats = Counter(str(r["category"]) for r in p_shop)

all_cats = sorted(list(set(list(g_cats.keys()) + list(p_cats.keys()))))
print(f"{'Category':<25} | {'google_direct':<20} | {'proxy_shopaikey':<20}")
print("-" * 70)
for c in all_cats:
    gc = g_cats.get(c, 0)
    pc = p_cats.get(c, 0)
    g_acc = (sum(1 for r in g_direct if str(r['category'])==c and r['is_correct']) / gc * 100) if gc else 0
    p_acc = (sum(1 for r in p_shop if str(r['category'])==c and r['is_correct']) / pc * 100) if pc else 0
    print(f"{c:<25} | {gc:>4} ({g_acc:5.1f}%)         | {pc:>4} ({p_acc:5.1f}%)")

# Chi-squared test / 2-proportion z-test
p1 = g_correct / len(g_direct)
p2 = p_correct / len(p_shop)
p_pool = (g_correct + p_correct) / (len(g_direct) + len(p_shop))
se_diff = math.sqrt(p_pool * (1 - p_pool) * (1/len(g_direct) + 1/len(p_shop)))
z_score = (p1 - p2) / se_diff if se_diff > 0 else 0
# Two-tailed p-value xấp xỉ
from math import erfc
p_value = erfc(abs(z_score) / math.sqrt(2))

print(f"\n3. KIỂM ĐỊNH THỐNG KÊ (Two-proportion z-test):")
print(f"  - Z-score: {z_score:.4f}")
print(f"  - P-value: {p_value:.4f}")
if p_value > 0.05:
    print(f"  => KẾT LUẬN: p-value = {p_value:.4f} > 0.05. KHÔNG có khác biệt có ý nghĩa thống kê giữa 2 nguồn Judge!")
else:
    print(f"  => CÓ khác biệt thống kê (p < 0.05).")
