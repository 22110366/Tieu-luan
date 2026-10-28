import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

RUN1_PATH = r"c:\ncTLCN\data\stage_c_run1_results.jsonl"
RUN2_PATH = r"c:\ncTLCN\data\stage_c_run2_results.jsonl"
V1_ARCHIVE = r"c:\ncTLCN\data\stage_c_run2_results_v1_archive.jsonl"

all_recs = []
for p in [RUN1_PATH, RUN2_PATH]:
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    all_recs.append(json.loads(line))

cfgs = [
    "C1_FULL_CONTEXT",
    "C2_ALWAYS_RETRIEVE_TOP_K",
    "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF",
    "C4_SINGLE_THRESHOLD",
    "C5_PROPOSED_V1_STRICT",
    "C6_PROPOSED_V2_MACRO"
]

by_cfg = {c: {} for c in cfgs}
for r in all_recs:
    c = r.get("config")
    u = r.get("uid")
    if c in by_cfg and u:
        by_cfg[c][u] = r

# Load C5-v1 for comparison
c5_v1_recs = {}
if os.path.exists(V1_ARCHIVE):
    with open(V1_ARCHIVE, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                if r.get("config") == "C5_PROPOSED_V1_STRICT":
                    c5_v1_recs[r["uid"]] = r

print("=== TỔNG HỢP CHI TIẾT TOÀN DIỆN LÁT CẮT 1 ===")
print(f"{'Config':<18} | {'N':<5} | {'QA Acc':<7} | {'Token F1':<8} | {'Chunks':<6} | {'Prompt Tok':<10} | {'Gating Tok':<10} | {'Turn Lat (ms)':<13}")
print("-" * 95)

for c in cfgs:
    recs = list(by_cfg[c].values())
    n = len(recs)
    acc = sum(1 for r in recs if r.get("judge_decision") == "YES") / n * 100.0 if n > 0 else 0
    f1 = sum(float(r.get("f1", 0.0)) for r in recs) / n if n > 0 else 0
    chunks = sum(float(r.get("episodes_retrieved", 0) or 0) for r in recs) / n if n > 0 else 0
    prompt_tok = sum(float(r.get("prompt_tokens", 0) or 0) for r in recs) / n if n > 0 else 0
    gate_tok = sum(float(r.get("gating_tokens", 0) or 0) for r in recs) / n if n > 0 else 0
    lat = sum(float(r.get("latency_ms", 0) or 0) for r in recs) / n if n > 0 else 0
    print(f"{c[:18]:<18} | {n:<5d} | {acc:6.2f}% | {f1:8.4f} | {chunks:6.2f} | {prompt_tok:10.1f} | {gate_tok:10.1f} | {lat:13.1f}")

# C5-v1 stats
if c5_v1_recs:
    recs = list(c5_v1_recs.values())
    n = len(recs)
    acc = sum(1 for r in recs if r.get("judge_decision") == "YES") / n * 100.0 if n > 0 else 0
    f1 = sum(float(r.get("f1", 0.0)) for r in recs) / n if n > 0 else 0
    chunks = sum(len(r.get("episodes_retrieved", [])) if isinstance(r.get("episodes_retrieved"), list) else float(r.get("episodes_retrieved", 0) or 0) for r in recs) / n if n > 0 else 0
    prompt_tok = sum(float(r.get("prompt_tokens", 0) or 0) for r in recs) / n if n > 0 else 0
    gate_tok = sum(float(r.get("gating_tokens", 0) or 0) for r in recs) / n if n > 0 else 0
    lat = sum(float(r.get("latency_ms", 0) or 0) for r in recs) / n if n > 0 else 0
    print(f"{'C5-v1 (Archive)':<18} | {n:<5d} | {acc:6.2f}% | {f1:8.4f} | {chunks:6.2f} | {prompt_tok:10.1f} | {gate_tok:10.1f} | {lat:13.1f}")

print("\n=== ĐỐI CHIẾU C5-v2 vs C5-v1 THEO TỪNG CATEGORY ===")
cats = ["1", "2", "3", "4", "5", "abstention"]
print(f"{'Category':<15} | {'N':<5} | {'C5-v1 Acc':<9} | {'C5-v2 Acc':<9} | {'Delta Acc':<10} | {'C5-v1 F1':<8} | {'C5-v2 F1':<8}")
print("-" * 80)

for cat in cats:
    cat_v1 = [r for r in c5_v1_recs.values() if str(r.get("category")) == cat or (cat == "abstention" and "abstention" in str(r.get("category")))]
    cat_v2 = [r for r in by_cfg["C5_PROPOSED_V1_STRICT"].values() if str(r.get("category")) == cat or (cat == "abstention" and "abstention" in str(r.get("category")))]
    if not cat_v2:
        continue
    n = len(cat_v2)
    acc_v1 = sum(1 for r in cat_v1 if r.get("judge_decision") == "YES") / len(cat_v1) * 100 if cat_v1 else 0
    acc_v2 = sum(1 for r in cat_v2 if r.get("judge_decision") == "YES") / len(cat_v2) * 100 if cat_v2 else 0
    f1_v1 = sum(float(r.get("f1", 0)) for r in cat_v1) / len(cat_v1) if cat_v1 else 0
    f1_v2 = sum(float(r.get("f1", 0)) for r in cat_v2) / len(cat_v2) if cat_v2 else 0
    diff_acc = acc_v2 - acc_v1
    print(f"{cat:<15} | {n:<5d} | {acc_v1:8.2f}% | {acc_v2:8.2f}% | {diff_acc:+9.2f}% | {f1_v1:8.4f} | {f1_v2:8.4f}")
