import json
import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding='utf-8')

path = r"c:\ncTLCN\data\stage_c_run1_results.jsonl"
with open(path, "r", encoding="utf-8") as f:
    records = [json.loads(line) for line in f if line.strip()]

print(f"Tổng số bản ghi: {len(records)}")

configs = ["C1_FULL_CONTEXT", "C2_ALWAYS_RETRIEVE_TOP_K", "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF"]

for cfg in configs:
    cfg_recs = [r for r in records if r["config"] == cfg]
    n = len(cfg_recs)
    acc = sum(1 for r in cfg_recs if r["is_correct"]) / n * 100 if n else 0
    f1 = sum(r["f1"] for r in cfg_recs) / n if n else 0
    avg_prompt_tokens = sum(r.get("prompt_tokens", 0) for r in cfg_recs) / n if n else 0
    avg_gen_lat = sum(r.get("latency_ms", 0) for r in cfg_recs) / n if n else 0
    avg_judge_lat = sum(r.get("judge_latency_ms", 0) for r in cfg_recs) / n if n else 0
    
    # Judge source breakdown
    sources = defaultdict(int)
    for r in cfg_recs:
        sources[r.get("judge_source", "unknown")] += 1
        
    # Category breakdown
    cat_acc = {}
    cats = sorted(list(set(str(r["category"]) for r in cfg_recs)))
    for c in cats:
        c_recs = [r for r in cfg_recs if str(r["category"]) == c]
        c_acc = sum(1 for r in c_recs if r["is_correct"]) / len(c_recs) * 100 if c_recs else 0
        cat_acc[c] = (c_acc, len(c_recs))

    print(f"\n=======================================================")
    print(f"CẤU HÌNH: {cfg} (N = {n})")
    print(f"=======================================================")
    print(f"  - QA Accuracy: {acc:.2f}%")
    print(f"  - Lexical F1:  {f1:.4f}")
    print(f"  - Prompt Tokens TB: {avg_prompt_tokens:.1f}")
    print(f"  - Generator Latency TB: {avg_gen_lat:.1f} ms")
    print(f"  - Judge Latency TB:     {avg_judge_lat:.1f} ms")
    print(f"  - Nguồn Judge: {dict(sources)}")
    print(f"  - Phân rã theo Category:")
    for c, (c_acc, c_n) in cat_acc.items():
        print(f"      + Cat {c:>11}: {c_acc:5.1f}% (N = {c_n})")
