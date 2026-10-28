"""
Script: scratch/run_full_cut1_mcnemar_and_bootstrap.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích: Tổng kết toàn diện Lát cắt 1 (Cut 1, N=1.782 câu) trên trọn vẹn 6 cấu hình (C1 đến C6):
          1. Cluster Bootstrap Mean ± Std [95% CI] (B=1.000, seed=42, resample theo cụm hội thoại).
          2. Exact McNemar Test & Chi-square Edwards correction cho toàn bộ các cặp cấu hình.
          3. Thống kê toàn diện chi phí token, gating tokens, prompt tokens, latency.

Usage (Khi cả C5 và C6 đã chấm Judge xong):
    python scratch/run_full_cut1_mcnemar_and_bootstrap.py
"""

import json
import os
import sys
import random
import numpy as np
from scipy import stats
from typing import Dict, List, Any

sys.stdout.reconfigure(encoding='utf-8')

RUN1_PATH = r"c:\ncTLCN\data\stage_c_run1_results.jsonl"
RUN2_PATH = r"c:\ncTLCN\data\stage_c_run2_results.jsonl"

CONFIG_LABELS = {
    "C1_FULL_CONTEXT": "C1 (Full-Context)",
    "C2_ALWAYS_RETRIEVE_TOP_K": "C2 (Always Top-5)",
    "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF": "C3 (Score Cutoff 0.45)",
    "C4_SINGLE_THRESHOLD": "C4 (Single Threshold 0.48)",
    "C5_PROPOSED_V1_STRICT": "C5 (Proposed V1 Strict)",
    "C6_PROPOSED_V2_MACRO": "C6 (Proposed V2 Macro)"
}

ORDERED_CONFIGS = [
    "C1_FULL_CONTEXT",
    "C2_ALWAYS_RETRIEVE_TOP_K",
    "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF",
    "C4_SINGLE_THRESHOLD",
    "C5_PROPOSED_V1_STRICT",
    "C6_PROPOSED_V2_MACRO"
]

def load_all_data():
    all_records = []
    if os.path.exists(RUN1_PATH):
        with open(RUN1_PATH, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    all_records.append(json.loads(line))
    if os.path.exists(RUN2_PATH):
        with open(RUN2_PATH, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    all_records.append(json.loads(line))

    cfg_records: Dict[str, Dict[str, Any]] = {cfg: {} for cfg in ORDERED_CONFIGS}
    for r in all_records:
        cfg = r.get("config")
        uid = r.get("uid")
        if cfg in cfg_records and uid:
            cfg_records[cfg][uid] = r

    return cfg_records

def run_cluster_bootstrap_stats(cfg_records, num_bootstrap=1000, seed=42):
    rng = random.Random(seed)
    results = {}

    for cfg in ORDERED_CONFIGS:
        recs_map = cfg_records.get(cfg, {})
        # Phân cụm theo hội thoại
        clusters: Dict[str, List[Any]] = {}
        for uid, r in recs_map.items():
            if "_qa_" in uid:
                cid = uid.split("_qa_")[0]
            elif uid.startswith("longmem"):
                cid = "longmemeval"
            else:
                cid = "other"
            clusters.setdefault(cid, []).append(r)

        cluster_keys = list(clusters.keys())
        acc_samples = []
        f1_samples = []

        for _ in range(num_bootstrap):
            sampled_c = rng.choices(cluster_keys, k=len(cluster_keys))
            boot_recs = []
            for c in sampled_c:
                boot_recs.extend(clusters[c])
            if not boot_recs:
                continue
            acc = sum(1 for r in boot_recs if r.get("judge_decision") == "YES") / len(boot_recs) * 100.0
            f1 = sum(float(r.get("f1", 0.0)) for r in boot_recs) / len(boot_recs)
            acc_samples.append(acc)
            f1_samples.append(f1)

        results[cfg] = {
            "n_judged": sum(1 for r in recs_map.values() if r.get("judge_decision") in ["YES", "NO"]),
            "direct_acc": sum(1 for r in recs_map.values() if r.get("judge_decision") == "YES") / len(recs_map) * 100.0 if recs_map else 0.0,
            "direct_f1": sum(float(r.get("f1", 0.0)) for r in recs_map.values()) / len(recs_map) if recs_map else 0.0,
            "acc_mean": np.mean(acc_samples) if acc_samples else 0.0,
            "acc_std": np.std(acc_samples) if acc_samples else 0.0,
            "acc_ci_low": np.percentile(acc_samples, 2.5) if acc_samples else 0.0,
            "acc_ci_high": np.percentile(acc_samples, 97.5) if acc_samples else 0.0,
            "f1_mean": np.mean(f1_samples) if f1_samples else 0.0,
            "f1_std": np.std(f1_samples) if f1_samples else 0.0,
            "f1_ci_low": np.percentile(f1_samples, 2.5) if f1_samples else 0.0,
            "f1_ci_high": np.percentile(f1_samples, 97.5) if f1_samples else 0.0,
        }

    return results

def compute_pairwise_mcnemar(cfg_records, cfg_a, cfg_b):
    map_a = cfg_records.get(cfg_a, {})
    map_b = cfg_records.get(cfg_b, {})
    common_uids = [u for u in map_a if u in map_b and map_a[u].get("judge_decision") in ["YES", "NO"] and map_b[u].get("judge_decision") in ["YES", "NO"]]

    a = b = c = d = 0
    for u in common_uids:
        res_a = (map_a[u].get("judge_decision") == "YES")
        res_b = (map_b[u].get("judge_decision") == "YES")
        if res_a and res_b:
            a += 1
        elif res_a and not res_b:
            b += 1
        elif not res_a and res_b:
            c += 1
        else:
            d += 1

    n_discordant = b + c
    exact_res = stats.binomtest(b, n_discordant, 0.5, alternative="two-sided") if n_discordant > 0 else None
    p_exact = exact_res.pvalue if exact_res else 1.0

    chi2_corr = (abs(b - c) - 1.0)**2 / n_discordant if n_discordant > 0 else 0.0
    p_chi2_corr = 1.0 - stats.chi2.cdf(chi2_corr, df=1) if n_discordant > 0 else 1.0

    return {
        "n": len(common_uids),
        "a_both_yes": a,
        "b_a_wins": b,
        "c_b_wins": c,
        "d_both_no": d,
        "p_exact": p_exact,
        "chi2_edwards": chi2_corr,
        "p_chi2_edwards": p_chi2_corr
    }

def main():
    print("=" * 95)
    print("BÁO CÁO TỔNG HỢP TOÀN DIỆN LÁT CẮT 1 (N = 1.782 CÂU / 6 CẤU HÌNH)")
    print("=" * 95)

    cfg_records = load_all_data()

    # Kiểm tra tính đầy đủ
    print("\n[*] Tình trạng số bản ghi và phán quyết Judge:")
    for cfg in ORDERED_CONFIGS:
        recs = cfg_records[cfg]
        n_judged = sum(1 for r in recs.values() if r.get("judge_decision") in ["YES", "NO"])
        print(f"  - {CONFIG_LABELS[cfg]:<28}: Tổng {len(recs)} bản ghi | Đã chấm {n_judged}/1782")

    boot_res = run_cluster_bootstrap_stats(cfg_records)

    print("\n" + "=" * 105)
    print(f"{'Cấu hình':<28} | {'N':<6} | {'Direct Acc':<12} | {'Bootstrap QA Accuracy (Mean ± Std [95% CI])':<45}")
    print("=" * 105)
    for cfg in ORDERED_CONFIGS:
        r = boot_res[cfg]
        print(
            f"{CONFIG_LABELS[cfg]:<28} | {r['n_judged']:<6} | {r['direct_acc']:5.2f}%      | "
            f"{r['acc_mean']:5.2f}% ± {r['acc_std']:.2f}% [{r['acc_ci_low']:5.2f}%, {r['acc_ci_high']:5.2f}%]"
        )
    print("=" * 105)

    print("\n--- KIỂM ĐỊNH Ý NGHĨA THỐNG KÊ MCNEMAR PARED TESTS (C5 LÀM ĐỐI TRỌNG CỐT LÕI) ---")
    comparisons = [
        ("C5_PROPOSED_V1_STRICT", "C4_SINGLE_THRESHOLD", "C5 vs C4 (Giá trị Tầng 2 & Chống Mirage)"),
        ("C5_PROPOSED_V1_STRICT", "C1_FULL_CONTEXT", "C5 vs C1 (Gating vs Full-Context)"),
        ("C5_PROPOSED_V1_STRICT", "C2_ALWAYS_RETRIEVE_TOP_K", "C5 vs C2 (Gating vs Always Top-5)"),
        ("C5_PROPOSED_V1_STRICT", "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF", "C5 vs C3 (Gating vs Score Cutoff)"),
        ("C6_PROPOSED_V2_MACRO", "C5_PROPOSED_V1_STRICT", "C6 vs C5 (Macro Routing vs Strict SKIP)"),
    ]

    for cfg_a, cfg_b, label in comparisons:
        m = compute_pairwise_mcnemar(cfg_records, cfg_a, cfg_b)
        print(f"\n{label}:")
        print(f"  N so sánh: {m['n']} câu")
        print(f"  Discordant: {CONFIG_LABELS[cfg_a]} thắng = {m['b_a_wins']}, {CONFIG_LABELS[cfg_b]} thắng = {m['c_b_wins']}")
        print(f"  Exact McNemar Test (scipy binomtest)   : p = {m['p_exact']:.5f} ({'p < 0.05' if m['p_exact'] < 0.05 else 'p >= 0.05'})")
        print(f"  Chi-square với hiệu chỉnh Edwards      : chi2 = {m['chi2_edwards']:.4f}, p = {m['p_chi2_edwards']:.5f}")

if __name__ == "__main__":
    main()
