"""
Reproducible Script: Exact McNemar Analysis for Tier 2 Cohort (N=198)
Comparing C5 (Two-tier Gating) vs C4 (Single Threshold 0.48), C1 (Full-Context), C2 (Always-Retrieve)

Usage:
    python scratch/run_mcnemar_analysis_batch1.py
"""
import json
import os
import sys
from scipy import stats

# Ensure UTF-8 output on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

RUN1_PATH = "data/stage_c_run1_results.jsonl"
RUN2_PATH = "data/stage_c_run2_results.jsonl"

def load_data():
    # 1. Get 198 judged UIDs from C5 Tier 2 (gating_tokens > 0 and gating_decision == 'RETRIEVE')
    c5_batch1 = {}
    with open(RUN2_PATH, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            if (rec.get("config") == "C5_PROPOSED_V1_STRICT" 
                and rec.get("gating_tokens", 0) > 0 
                and rec.get("gating_decision") == "RETRIEVE"):
                c5_batch1[rec["uid"]] = rec.get("judge_decision")
    
    target_uids = list(c5_batch1.keys())
    assert len(target_uids) == 198, f"Expected 198 UIDs, found {len(target_uids)}"

    # 2. Get C4 decisions for these 198 UIDs from Run 2
    c4_records = {}
    with open(RUN2_PATH, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            if rec.get("config") == "C4_SINGLE_THRESHOLD" and rec.get("uid") in c5_batch1:
                c4_records[rec["uid"]] = rec.get("judge_decision")

    # 3. Get C1, C2, C3 decisions for these 198 UIDs from Run 1
    c1_records = {}
    c2_records = {}
    c3_records = {}
    with open(RUN1_PATH, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            uid = rec.get("uid")
            if uid in c5_batch1:
                cfg = rec.get("config")
                if cfg == "C1_FULL_CONTEXT":
                    c1_records[uid] = rec.get("judge_decision")
                elif cfg == "C2_ALWAYS_RETRIEVE_TOP_K":
                    c2_records[uid] = rec.get("judge_decision")
                elif cfg == "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF":
                    c3_records[uid] = rec.get("judge_decision")

    return target_uids, c5_batch1, c4_records, c1_records, c2_records, c3_records

def compute_mcnemar(target_uids, baseline_dict, proposal_dict, baseline_name, proposal_name):
    # a: both correct (1, 1)
    # b: proposal correct, baseline incorrect (proposal=1, baseline=0) -> Proposal wins
    # c: proposal incorrect, baseline correct (proposal=0, baseline=1) -> Baseline wins
    # d: both incorrect (0, 0)
    a = b = c = d = 0
    for uid in target_uids:
        y_prop = 1 if proposal_dict.get(uid) == "YES" else 0
        y_base = 1 if baseline_dict.get(uid) == "YES" else 0
        if y_prop == 1 and y_base == 1:
            a += 1
        elif y_prop == 1 and y_base == 0:
            b += 1
        elif y_prop == 0 and y_base == 1:
            c += 1
        else:
            d += 1

    n_discordant = b + c
    # 1. Exact Binomial Test (scipy.stats.binomtest)
    exact_res = stats.binomtest(b, n_discordant, 0.5, alternative="two-sided")
    p_exact = exact_res.pvalue

    # 2. Asymptotic Chi-square with Edwards continuity correction:
    chi2_corr = (abs(b - c) - 1.0)**2 / n_discordant if n_discordant > 0 else 0.0
    p_chi2_corr = 1.0 - stats.chi2.cdf(chi2_corr, df=1)

    # 3. Asymptotic Chi-square without correction:
    chi2_uncorr = (b - c)**2 / n_discordant if n_discordant > 0 else 0.0
    p_chi2_uncorr = 1.0 - stats.chi2.cdf(chi2_uncorr, df=1)

    acc_base = (a + c) / len(target_uids) * 100
    acc_prop = (a + b) / len(target_uids) * 100
    diff = acc_prop - acc_base

    return {
        "comparison": f"{proposal_name} vs {baseline_name}",
        "n": len(target_uids),
        "a_both_yes": a,
        "b_prop_wins": b,
        "c_base_wins": c,
        "d_both_no": d,
        "acc_baseline": acc_base,
        "acc_proposal": acc_prop,
        "diff_pct": diff,
        "b_wins": b,
        "c_wins": c,
        "n_discordant": n_discordant,
        "p_exact_binomial": p_exact,
        "chi2_edwards": chi2_corr,
        "p_chi2_edwards": p_chi2_corr,
        "chi2_uncorrected": chi2_uncorr,
        "p_chi2_uncorrected": p_chi2_uncorr
    }

def main():
    target_uids, c5, c4, c1, c2, c3 = load_data()
    print("=" * 82)
    print(f"BÁO CÁO TÁI LẬP: EXACT MCNEMAR TEST TRÊN NHÓM TẦNG 2 (N = {len(target_uids)})")
    print("=" * 82)

    comparisons = [
        ("C4 (Single Threshold 0.48)", c4),
        ("C1 (Full-Context)", c1),
        ("C2 (Always-Retrieve Top-5)", c2),
        ("C3 (Score Cutoff 0.45)", c3),
    ]

    for base_name, base_dict in comparisons:
        res = compute_mcnemar(target_uids, base_dict, c5, base_name, "C5 (Two-Tier Gating)")
        print(f"\n--- So sánh: {res['comparison']} ---")
        print(f"Bảng tiếp liên 2x2 (Hàng: C5 | Cột: Baseline):")
        print(f"             Baseline ĐÚNG (YES)   Baseline SAI (NO)    Tổng C5")
        print(f"  C5 ĐÚNG  :         {res['a_both_yes']:<20} {res['b_prop_wins']:<20} {res['a_both_yes'] + res['b_prop_wins']}")
        print(f"  C5 SAI   :         {res['c_base_wins']:<20} {res['d_both_no']:<20} {res['c_base_wins'] + res['d_both_no']}")
        print(f"  Tổng Base:         {res['a_both_yes'] + res['c_base_wins']:<20} {res['b_prop_wins'] + res['d_both_no']:<20} {res['n']}")
        print(f"Accuracy : C5 = {res['acc_proposal']:.2f}% ({res['a_both_yes'] + res['b_prop_wins']}/{res['n']}) vs {base_name} = {res['acc_baseline']:.2f}% ({res['a_both_yes'] + res['c_base_wins']}/{res['n']}) [Chênh lệch: {res['diff_pct']:+.2f}%]")
        print(f"Cặp bất đồng thuận (Discordant pairs): b (C5 đúng, Base sai) = {res['b_wins']}, c (Base đúng, C5 sai) = {res['c_wins']}, b+c = {res['n_discordant']}")
        print(f"  1. Exact Binomial Test (scipy.stats.binomtest) : p = {res['p_exact_binomial']:.5f} ({'Ý nghĩa p < 0.05' if res['p_exact_binomial'] < 0.05 else 'KHÔNG có ý nghĩa (p >= 0.05)'})")
        print(f"  2. Chi-square với hiệu chỉnh Edwards           : chi2 = {res['chi2_edwards']:.4f}, p = {res['p_chi2_edwards']:.5f}")
        print(f"  3. Chi-square không hiệu chỉnh                 : chi2 = {res['chi2_uncorrected']:.4f}, p = {res['p_chi2_uncorrected']:.5f}")

if __name__ == "__main__":
    main()
