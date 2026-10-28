# -*- coding: utf-8 -*-
"""
Script: scratch/synthesize_stage_c_cut2_final.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích:
  Tổng hợp kết quả thống kê chính thức của Lát cắt 2 (Cut 2, N=400 LongMemEval Factual):
  1. QA Accuracy trực tiếp và Bootstrap 95% CI (B=1.000).
  2. Ma trận Paired Exact McNemar cho các cặp so sánh cốt lõi (C5 vs C1, C2, C3, C4, C6).
  3. Bóc tách chi tiết theo 6 nhóm năng lực LongMemEval.
  4. Phân tích Pareto và chỉ số hiệu suất chi phí (Acc per 100 tokens).
"""

import json
import os
import sys
import numpy as np
from collections import defaultdict, Counter
from scipy.stats import binomtest

sys.stdout.reconfigure(encoding='utf-8')

def compute_bootstrap_ci(scores, n_resamples=1000, seed=42):
    rng = np.random.default_rng(seed)
    n = len(scores)
    boot_means = []
    for _ in range(n_resamples):
        sample = rng.choice(scores, size=n, replace=True)
        boot_means.append(np.mean(sample))
    mean_val = np.mean(boot_means)
    std_val = np.std(boot_means)
    ci_lower = np.percentile(boot_means, 2.5)
    ci_upper = np.percentile(boot_means, 97.5)
    return mean_val * 100.0, std_val * 100.0, ci_lower * 100.0, ci_upper * 100.0

def run_exact_mcnemar(results_a, results_b):
    b = sum(1 for a, b_val in zip(results_a, results_b) if a and not b_val)
    c = sum(1 for a, b_val in zip(results_a, results_b) if not a and b_val)
    n_disc = b + c
    if n_disc == 0:
        return b, c, 1.0
    res = binomtest(k=b, n=n_disc, p=0.5, alternative='two-sided')
    return b, c, res.pvalue

def main():
    results_path = r"c:\ncTLCN\data\stage_c_cut2_results.jsonl"
    if not os.path.exists(results_path):
        print(f"[!] Không tìm thấy file: {results_path}")
        return

    data = defaultdict(dict)
    with open(results_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip(): continue
            rec = json.loads(line)
            cfg = rec["config"]
            uid = rec["uid"]
            data[cfg][uid] = rec

    configs = [
        "C1_FULL_CONTEXT",
        "C2_ALWAYS_RETRIEVE_TOP_K",
        "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF",
        "C4_SINGLE_THRESHOLD",
        "C5_PROPOSED_V1_STRICT",
        "C6_PROPOSED_V2_MACRO",
    ]

    print("\n" + "=" * 115)
    print("BÁO CÁO TỔNG HỢP THỐNG KÊ TOÀN DIỆN LÁT CẮT 2 (CUT 2, N=400 LONGMEMEVAL FACTUAL)")
    print("=" * 115)

    uids = list(data[configs[0]].keys())
    n_total = len(uids)

    summary_rows = []
    correct_arrays = {}

    for cfg in configs:
        cfg_data = data[cfg]
        correct_list = [1 if cfg_data[u].get("is_correct", False) else 0 for u in uids]
        correct_arrays[cfg] = correct_list

        direct_acc = (sum(correct_list) / n_total) * 100.0
        boot_mean, boot_std, ci_l, ci_u = compute_bootstrap_ci(correct_list)

        f1_list = [cfg_data[u].get("f1", 0.0) for u in uids]
        mean_f1 = np.mean(f1_list)

        prompt_tok_list = [cfg_data[u].get("prompt_tokens", 0) for u in uids]
        mean_prompt_tok = np.mean(prompt_tok_list)

        gating_tok_list = [cfg_data[u].get("gating_tokens", 0) for u in uids]
        mean_gating_tok = np.mean(gating_tok_list)

        chunks_list = [cfg_data[u].get("episodes_retrieved", 0) for u in uids]
        mean_chunks = np.mean(chunks_list)

        lat_list = [cfg_data[u].get("latency_ms", 0.0) for u in uids]
        mean_lat = np.mean(lat_list)

        acc_per_100_prompt = (direct_acc / mean_prompt_tok * 100.0) if mean_prompt_tok > 0 else 0
        total_tok = mean_prompt_tok + mean_gating_tok
        acc_per_100_total = (direct_acc / total_tok * 100.0) if total_tok > 0 else 0

        summary_rows.append({
            "cfg": cfg,
            "direct_acc": direct_acc,
            "boot_str": f"{boot_mean:.2f}% ± {boot_std:.2f}% [{ci_l:.2f}%, {ci_u:.2f}%]",
            "f1": mean_f1,
            "chunks": mean_chunks,
            "prompt_tok": mean_prompt_tok,
            "gating_tok": mean_gating_tok,
            "acc_100_p": acc_per_100_prompt,
            "acc_100_t": acc_per_100_total,
            "lat": mean_lat
        })

    print(f"\n{'Cấu hình':<32} | {'Direct Acc':<11} | {'Bootstrap 95% CI':<32} | {'Token F1':<9} | {'Chunks':<7} | {'Prompt Tok':<11} | {'Acc/100p':<9} | {'Acc/100t':<9} | {'Latency':<8}")
    print("-" * 145)
    for r in summary_rows:
        print(f"{r['cfg']:<32} | {r['direct_acc']:6.2f}%    | {r['boot_str']:<32} | {r['f1']:<9.4f} | {r['chunks']:<7.2f} | {r['prompt_tok']:<11.1f} | {r['acc_100_p']:<9.2f} | {r['acc_100_t']:<9.2f} | {r['lat']:6.1f}ms")
    print("=" * 145)

    print("\n--- KIỂM ĐỊNH PAIRED EXACT MCNEMAR TESTS (N=400) ---")
    c5_arr = correct_arrays["C5_PROPOSED_V1_STRICT"]
    comparisons = [
        ("C5 vs C1 (Full-Context)", c5_arr, correct_arrays["C1_FULL_CONTEXT"]),
        ("C5 vs C4 (Single Threshold)", c5_arr, correct_arrays["C4_SINGLE_THRESHOLD"]),
        ("C5 vs C3 (Score Cutoff)", c5_arr, correct_arrays["C3_ALWAYS_RETRIEVE_SCORE_CUTOFF"]),
        ("C5 vs C2 (Always Top-5)", c5_arr, correct_arrays["C2_ALWAYS_RETRIEVE_TOP_K"]),
        ("C6 vs C5 (Macro vs Strict)", correct_arrays["C6_PROPOSED_V2_MACRO"], c5_arr),
    ]

    for label, arr_a, arr_b in comparisons:
        b, c, p_val = run_exact_mcnemar(arr_a, arr_b)
        sig = "CÓ Ý NGHĨA (p < 0.05)" if p_val < 0.05 else "KHÔNG có ý nghĩa (p >= 0.05)"
        print(f"[*] {label:<32}: A thắng {b:3d}, B thắng {c:3d} | p = {p_val:.5f} ({sig})")

    # Bóc tách theo Category
    print("\n" + "=" * 115)
    print("BÓC TÁCH ĐỘ CHÍNH XÁC THEO 6 NHÓM NĂNG LỰC LONGMEMEVAL")
    print("=" * 115)
    categories = sorted(list(set(data[configs[0]][u]["category"] for u in uids)))
    
    header = f"{'Category':<30} | {'N câu':<6} | " + " | ".join([f"{c[:8]:<8}" for c in configs])
    print(header)
    print("-" * len(header))
    
    for cat in categories:
        cat_uids = [u for u in uids if data[configs[0]][u]["category"] == cat]
        n_cat = len(cat_uids)
        cat_accs = []
        for c in configs:
            acc = sum(1 for u in cat_uids if data[c][u].get("is_correct", False)) / n_cat * 100.0
            cat_accs.append(f"{acc:6.1f}%")
        print(f"{cat:<30} | {n_cat:<6} | " + " | ".join([f"{a:<8}" for a in cat_accs]))
    print("=" * 115)

if __name__ == "__main__":
    main()
