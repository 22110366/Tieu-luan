import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

master_path = r"c:\ncTLCN\data\stage_c_run1_results.jsonl"
with open(master_path, "r", encoding="utf-8") as f:
    records = [json.loads(line) for line in f if line.strip()]

configs = {}
for r in records:
    cfg = r.get("config", "UNKNOWN")
    if cfg not in configs:
        configs[cfg] = {"total": 0, "judged": 0, "correct": 0, "f1_sum": 0.0, "latency_sum": 0.0, "cats": {}}
    configs[cfg]["total"] += 1

    dec = r.get("judge_decision")
    if dec in ["YES", "NO"]:
        configs[cfg]["judged"] += 1
        if dec == "YES":
            configs[cfg]["correct"] += 1
        configs[cfg]["f1_sum"] += float(r.get("f1", 0.0))
        lat = r.get("judge_latency_ms")
        if lat:
            configs[cfg]["latency_sum"] += float(lat)
        
        cat = str(r.get("category", "other"))
        if cat not in configs[cfg]["cats"]:
            configs[cfg]["cats"][cat] = {"total": 0, "correct": 0}
        configs[cfg]["cats"][cat]["total"] += 1
        if dec == "YES":
            configs[cfg]["cats"][cat]["correct"] += 1

print("=" * 80)
print("THỐNG KÊ TIẾN ĐỘ & HIỆU NĂNG PHA 2 JUDGE TRÊN 2.793 BẢN GHI SẠCH ĐÃ CHẤM")
print("=" * 80)

for cfg, d in configs.items():
    tot = d["total"]
    jd = d["judged"]
    pct = (jd / tot) * 100.0 if tot > 0 else 0
    acc = (d["correct"] / jd) * 100.0 if jd > 0 else 0
    f1 = (d["f1_sum"] / jd) if jd > 0 else 0
    avg_lat = (d["latency_sum"] / jd) if jd > 0 else 0
    print(f"\n[{cfg}]")
    print(f"  - Tiến độ: {jd}/{tot} câu ({pct:.1f}%)")
    if jd > 0:
        print(f"  - LLM Judge Accuracy: {acc:.2f}% ({d['correct']}/{jd})")
        print(f"  - Lexical Token F1: {f1:.4f}")
        print(f"  - Avg Judge Latency: {avg_lat:.1f} ms")
        print("  - Accuracy theo Category:")
        for cat, cd in sorted(d["cats"].items()):
            c_acc = (cd["correct"] / cd["total"]) * 100.0 if cd["total"] > 0 else 0
            print(f"    + Cat {cat}: {c_acc:.1f}% ({cd['correct']}/{cd['total']})")

print("=" * 80)
