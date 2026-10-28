# -*- coding: utf-8 -*-
import json
import sys
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')

def audit_cut2():
    path = "data/stage_c_cut2_results.jsonl"
    configs = [
        "C1_FULL_CONTEXT",
        "C2_ALWAYS_RETRIEVE_TOP_K",
        "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF",
        "C4_SINGLE_THRESHOLD",
        "C5_PROPOSED_V1_STRICT",
        "C6_PROPOSED_V2_MACRO"
    ]
    stats = {c: {
        "count": 0,
        "f1_sum": 0.0,
        "prompt_tokens_sum": 0,
        "gating_tokens_sum": 0,
        "latency_sum": 0.0,
        "chunks_sum": 0,
        "gating_decisions": Counter(),
        "gating_zones": Counter(),
        "tiers": Counter()
    } for c in configs}

    total_records = 0
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip(): continue
            rec = json.loads(line)
            cfg = rec["config"]
            total_records += 1
            s = stats[cfg]
            s["count"] += 1
            s["f1_sum"] += rec.get("f1", 0.0)
            s["prompt_tokens_sum"] += rec.get("prompt_tokens", 0)
            s["gating_tokens_sum"] += rec.get("gating_tokens", 0)
            s["latency_sum"] += rec.get("latency_ms", 0.0)
            s["chunks_sum"] += rec.get("episodes_retrieved", 0)
            s["gating_decisions"][rec.get("gating_decision")] += 1
            s["gating_zones"][rec.get("gating_zone")] += 1
            s["tiers"][rec.get("tier_used")] += 1

    print(f"[*] TỔNG SỐ BẢN GHI: {total_records} / 2.400")
    print("=" * 110)
    print(f"{'Cấu hình':<35} | {'N câu':<6} | {'Token F1':<10} | {'Chunks TB':<10} | {'Prompt Tok':<12} | {'Gating Tok':<12} | {'Latency (ms)':<12}")
    print("-" * 110)
    for cfg in configs:
        s = stats[cfg]
        n = s["count"]
        f1 = s["f1_sum"] / n if n else 0
        chunks = s["chunks_sum"] / n if n else 0
        p_tok = s["prompt_tokens_sum"] / n if n else 0
        g_tok = s["gating_tokens_sum"] / n if n else 0
        lat = s["latency_sum"] / n if n else 0
        print(f"{cfg:<35} | {n:<6} | {f1:<10.4f} | {chunks:<10.2f} | {p_tok:<12.1f} | {g_tok:<12.1f} | {lat:<12.1f}")
    print("=" * 110)

    print("\n--- PHÂN BỐ GATING CHI TIẾT (C4, C5, C6) ---")
    for cfg in ["C4_SINGLE_THRESHOLD", "C5_PROPOSED_V1_STRICT", "C6_PROPOSED_V2_MACRO"]:
        s = stats[cfg]
        print(f"\n{cfg} (N = {s['count']}):")
        print(f"  Quyết định Gating: {dict(s['gating_decisions'])}")
        print(f"  Vùng Gating:       {dict(s['gating_zones'])}")
        print(f"  Tầng sử dụng:      {dict(s['tiers'])}")

if __name__ == "__main__":
    audit_cut2()
