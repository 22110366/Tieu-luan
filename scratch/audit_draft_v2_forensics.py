"""
Read-only offline forensic audit script for draft_v2 (0 API calls, 0 file mutations).
Reads source code and frozen JSONL logs directly to verify 6 audit metrics:
  1. Actual C3 score-cutoff mechanism and num_ctx settings per config
  2. Exact judge_source counts and two-proportion z-tests (Cut 1, Cut 2, C9)
  3. Confounder decomposition (Gating SKIP vs Adaptive-k)
  4. Full Tier-2 evaluation (N=210 vs N=198 vs N=12 SKIP; Cut 2 Tier-2 N=43)
  5. Double-Truncation impact on C5/C6 (K_min=3, N=5) on Cut 1 and Dev
  6. Actual measured TA-ARE prompt token length on Tier-2 calls
"""

import json
import math
import os
from collections import Counter, defaultdict

BASE_DIR = r"c:\ncTLCN"


def load_jsonl(rel_path: str):
    path = os.path.join(BASE_DIR, rel_path)
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def two_prop_ztest(k1: int, n1: int, k2: int, n2: int):
    if n1 == 0 or n2 == 0:
        return None
    p1 = k1 / n1
    p2 = k2 / n2
    p_pool = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n1 + 1.0 / n2))
    if se == 0.0:
        return (p1, p2, 0.0, 1.0)
    z = (p1 - p2) / se
    p_val = math.erfc(abs(z) / math.sqrt(2.0))
    return (p1, p2, z, p_val)


def exact_mcnemar(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2.0 * sum(math.comb(n, i) for i in range(k + 1)) * (0.5 ** n))


def edwards_chi2(b: int, c: int):
    n = b + c
    if n == 0:
        return 0.0, 1.0
    chi2 = ((abs(b - c) - 1) ** 2) / n if abs(b - c) > 1 else 0.0
    p_val = math.erfc(math.sqrt(chi2 / 2.0))
    return chi2, p_val


def truncate_adaptive_k_scores(scores, min_k: int = 3):
    """Exact replica of retrieval_gating.truncate_adaptive_k (lines 363-380)."""
    if not scores:
        return []
    if len(scores) <= min_k:
        return list(scores)
    gaps = [scores[i] - scores[i + 1] for i in range(len(scores) - 1)]
    if not gaps:
        return list(scores)
    steepest_idx = max(range(len(gaps)), key=lambda i: gaps[i])
    k_star = steepest_idx + 1
    k_final = max(k_star, min_k)
    return list(scores[:k_final])


def check_1_c3_and_num_ctx(r1, r2, cut2, c9):
    print("=" * 72)
    print("1. C3 MECHANISM & ACTUAL num_ctx PER CONFIG")
    print("=" * 72)
    with open(os.path.join(BASE_DIR, "dual_memory_agent.py"), "r", encoding="utf-8") as f:
        dma = f.readlines()
    for ln in [546, 547, 761, 762, 773, 774]:
        print(f"  dual_memory_agent.py:L{ln}: {dma[ln - 1].rstrip()}")

    for script_rel in [
        "scratch/run_stage_c_batch_1.py",
        "scratch/run_stage_c_longmemeval_full.py",
        "scratch/run_stage_c_cut2_generator.py",
        "scratch/run_c9_cut1_official.py",
    ]:
        p = os.path.join(BASE_DIR, script_rel)
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                hits = [
                    f"L{i}: {l.strip()}"
                    for i, l in enumerate(f, 1)
                    if "c3_alpha" in l
                ]
            if hits:
                print(f"  {script_rel}: {', '.join(hits)}")

    c3_sim_ks = [
        sum(1 for s in d["scores_pool_N"][:5] if s >= 0.85 * d["scores_pool_N"][0])
        for d in c9
        if d.get("scores_pool_N")
    ]
    print(
        f"  Cut 1 simulated C3 (alpha=0.85 on top-5 of N=1782): "
        f"avg_k={sum(c3_sim_ks)/len(c3_sim_ks):.4f}, dist={dict(sorted(Counter(c3_sim_ks).items()))}"
    )

    for label, rows in [("Cut1_Run1", r1), ("Cut1_Run2", r2), ("Cut2", cut2), ("Cut1_C9", c9)]:
        by_cfg = defaultdict(Counter)
        for d in rows:
            by_cfg[d["config"]][d.get("num_ctx")] += 1
        print(f"  num_ctx [{label}]: { {k: dict(v) for k, v in sorted(by_cfg.items())} }")


def check_2_judge_sources(r1, r2, cut2, c9):
    print("\n" + "=" * 72)
    print("2. JUDGE_SOURCE COUNTS & TWO-PROPORTION Z-TEST (OFFLINE)")
    print("=" * 72)

    def summarize(label, rows):
        print(f"\n  [{label}] TOTAL: {dict(Counter(d.get('judge_source') for d in rows))}")
        by_cfg = defaultdict(list)
        for d in rows:
            by_cfg[d["config"]].append(d)
        for cfg in sorted(by_cfg.keys()):
            lst = by_cfg[cfg]
            src_cnt = Counter(d.get("judge_source") for d in lst)
            g = [d for d in lst if d.get("judge_source") == "google_direct"]
            p = [d for d in lst if d.get("judge_source") == "proxy_shopaikey"]
            line = f"    {cfg}: {dict(src_cnt)}"
            if g and p:
                gk, pk = sum(d["is_correct"] for d in g), sum(d["is_correct"] for d in p)
                p1, p2, z, pv = two_prop_ztest(gk, len(g), pk, len(p))
                line += f" | G={gk}/{len(g)} ({p1*100:.2f}%) vs P={pk}/{len(p)} ({p2*100:.2f}%) | z={z:.4f}, p={pv:.4f}"
            print(line)
        g_all = [d for d in rows if d.get("judge_source") == "google_direct"]
        p_all = [d for d in rows if d.get("judge_source") == "proxy_shopaikey"]
        if g_all and p_all:
            gk, pk = sum(d["is_correct"] for d in g_all), sum(d["is_correct"] for d in p_all)
            p1, p2, z, pv = two_prop_ztest(gk, len(g_all), pk, len(p_all))
            print(f"    POOLED: G={gk}/{len(g_all)} ({p1*100:.2f}%) vs P={pk}/{len(p_all)} ({p2*100:.2f}%) | z={z:.4f}, p={pv:.4f}")

    summarize("Cut 1 Run 1 (C1-C3)", r1)
    summarize("Cut 1 Run 2 (C4-C6)", r2)
    summarize("Cut 2 (C1-C6)", cut2)
    summarize("Cut 1 C9 (live only)", c9)
    c9_g = [d for d in c9 if "google_direct" in (d.get("judge_source") or "")]
    c9_p = [d for d in c9 if "proxy_shopaikey" in (d.get("judge_source") or "")]
    gk, pk = sum(d["is_correct"] for d in c9_g), sum(d["is_correct"] for d in c9_p)
    p1, p2, z, pv = two_prop_ztest(gk, len(c9_g), pk, len(c9_p))
    print(f"    C9 COMBINED (live+cached): G={gk}/{len(c9_g)} ({p1*100:.2f}%) vs P={pk}/{len(c9_p)} ({p2*100:.2f}%) | z={z:.4f}, p={pv:.4f}")


def check_3_confounder(r1, r2, cut2, c9):
    print("\n" + "=" * 72)
    print("3. CONFOUNDER DECOMPOSITION: GATING SKIP vs ADAPTIVE-K")
    print("=" * 72)

    def decomp(label, rows):
        print(f"\n  [{label}]")
        by_cfg = defaultdict(list)
        for d in rows:
            by_cfg[d["config"]].append(d)
        for cfg in sorted(by_cfg.keys()):
            lst = by_cfg[cfg]
            n = len(lst)
            ret = [d for d in lst if d.get("gating_decision") == "RETRIEVE"]
            skp = [d for d in lst if d.get("gating_decision") == "SKIP"]
            ep_all = sum(d.get("episodes_retrieved", 0) for d in lst) / n
            ep_ret = sum(d.get("episodes_retrieved", 0) for d in ret) / len(ret) if ret else 0.0
            pt_all = sum(d.get("prompt_tokens", 0) for d in lst) / n
            print(
                f"    {cfg}: RET={len(ret)}/{n} ({len(ret)/n*100:.2f}%) | "
                f"SKIP={len(skp)}/{n} ({len(skp)/n*100:.2f}%) | "
                f"ep_all={ep_all:.4f}, ep_ret={ep_ret:.4f}, pt_all={pt_all:.2f}"
            )
        c2_by_uid = {d["uid"]: d for d in by_cfg["C2_ALWAYS_RETRIEVE_TOP_K"]}
        c5_rows = by_cfg["C5_PROPOSED_V1_STRICT"]
        n = len(c5_rows)
        ret_cnt = sum(1 for d in c5_rows if d["gating_decision"] == "RETRIEVE")
        skp_cnt = n - ret_cnt
        ep_ret_c5 = sum(d["episodes_retrieved"] for d in c5_rows if d["gating_decision"] == "RETRIEVE") / ret_cnt
        ep_all_c5 = sum(d["episodes_retrieved"] for d in c5_rows) / n
        tot_k_save = 5.0 - ep_all_c5
        skip_k_save = (skp_cnt / n) * 5.0
        adk_k_save = (ret_cnt / n) * (5.0 - ep_ret_c5)
        pt_c2 = sum(c2_by_uid[d["uid"]]["prompt_tokens"] for d in c5_rows) / n
        pt_c5 = sum(d["prompt_tokens"] for d in c5_rows) / n
        tot_pt_save = pt_c2 - pt_c5
        skip_pt_save = sum(c2_by_uid[d["uid"]]["prompt_tokens"] - d["prompt_tokens"] for d in c5_rows if d["gating_decision"] == "SKIP") / n
        ret_pt_save = sum(c2_by_uid[d["uid"]]["prompt_tokens"] - d["prompt_tokens"] for d in c5_rows if d["gating_decision"] == "RETRIEVE") / n
        print(
            f"    C5 vs C2 Chunks Saved: {tot_k_save:.4f}/turn ({tot_k_save/5.0*100:.2f}%) = "
            f"SKIP {skip_k_save:.4f} ({skip_k_save/tot_k_save*100:.2f}%) + "
            f"Adaptive-k {adk_k_save:.4f} ({adk_k_save/tot_k_save*100:.2f}%)"
        )
        print(
            f"    C5 vs C2 Prompt Tok Saved: {tot_pt_save:.2f}/turn ({tot_pt_save/pt_c2*100:.2f}%) = "
            f"SKIP {skip_pt_save:.2f} ({skip_pt_save/tot_pt_save*100:.2f}%) + "
            f"Adaptive-k {ret_pt_save:.2f} ({ret_pt_save/tot_pt_save*100:.2f}%)"
        )

    decomp("Cut 1 (N=1782)", r1 + r2 + c9)
    decomp("Cut 2 (N=400)", cut2)


def check_4_tier2_full(r1, r2, cut2, v1_arch):
    print("\n" + "=" * 72)
    print("4. FULL TIER-2 EVALUATION (N=210 vs N=198 vs N=12 SKIP; CUT 2 N=43)")
    print("=" * 72)

    def run_t2(label, rows):
        print(f"\n  [{label}]")
        by_cfg = defaultdict(dict)
        for d in rows:
            by_cfg[d["config"]][d["uid"]] = d
        c5 = by_cfg["C5_PROPOSED_V1_STRICT"]
        t2_all = [u for u, d in c5.items() if d.get("gating_tokens", 0) > 0]
        t2_ret = [u for u in t2_all if c5[u]["gating_decision"] == "RETRIEVE"]
        t2_skp = [u for u in t2_all if c5[u]["gating_decision"] == "SKIP"]
        print(f"    T2 total={len(t2_all)}, RETRIEVE={len(t2_ret)}, SKIP={len(t2_skp)}")
        for sub_name, uids in [("ALL T2", t2_all), ("T2 RETRIEVE", t2_ret), ("T2 SKIP", t2_skp)]:
            print(f"    -- {sub_name} (n={len(uids)}) --")
            for base_cfg in ["C4_SINGLE_THRESHOLD", "C2_ALWAYS_RETRIEVE_TOP_K", "C1_FULL_CONTEXT"]:
                if base_cfg not in by_cfg:
                    continue
                bmap = by_cfg[base_cfg]
                a_cor = sum(c5[u]["is_correct"] for u in uids)
                b_cor = sum(bmap[u]["is_correct"] for u in uids)
                b = sum(1 for u in uids if c5[u]["is_correct"] and not bmap[u]["is_correct"])
                c = sum(1 for u in uids if not c5[u]["is_correct"] and bmap[u]["is_correct"])
                p_ex = exact_mcnemar(b, c)
                chi2, p_ed = edwards_chi2(b, c)
                print(
                    f"      C5 vs {base_cfg[:2]}: C5={a_cor}/{len(uids)} ({a_cor/len(uids)*100:.2f}%) vs "
                    f"{base_cfg[:2]}={b_cor}/{len(uids)} ({b_cor/len(uids)*100:.2f}%) | "
                    f"diff={(a_cor-b_cor)/len(uids)*100:+.2f}% | b={b}, c={c} | Exact p={p_ex:.5f} | Edwards chi2={chi2:.2f} (p={p_ed:.5f})"
                )

    run_t2("Cut 1 Production (C5-v2, K_min=3)", r1 + r2)
    run_t2("Cut 1 Archive (C5-v1, K_min=1)", r1 + [d for d in r2 if d["config"] != "C5_PROPOSED_V1_STRICT"] + [d for d in v1_arch if d["config"] == "C5_PROPOSED_V1_STRICT"])
    run_t2("Cut 2 Production (C5-v2, K_min=3)", cut2)


def check_5_double_truncation(c9, dev_logs):
    print("\n" + "=" * 72)
    print("5. DOUBLE-TRUNCATION IMPACT ON C5/C6 (K_min=3, N=5)")
    print("=" * 72)

    def sim(label, score_lists):
        p1_dist, p2_dist, down = Counter(), Counter(), 0
        for sc5 in score_lists:
            o1 = truncate_adaptive_k_scores(sc5, min_k=3)
            o2 = truncate_adaptive_k_scores(o1, min_k=3)
            p1_dist[len(o1)] += 1
            p2_dist[len(o2)] += 1
            if len(o2) < len(o1):
                down += 1
        n = len(score_lists)
        avg1 = sum(k * v for k, v in p1_dist.items()) / n
        avg2 = sum(k * v for k, v in p2_dist.items()) / n
        print(
            f"  [{label} | N_ret={n}]: Single-pass={dict(sorted(p1_dist.items()))} (avg={avg1:.4f}) -> "
            f"Double-pass={dict(sorted(p2_dist.items()))} (avg={avg2:.4f}) | "
            f"Downgraded 4->3: {down}/{n} ({down/n*100:.2f}%)"
        )

    c9_ret_scores5 = [d["scores_pool_N"][:5] for d in c9 if d.get("gating_decision") == "RETRIEVE"]
    sim("Cut 1 (N=5, K_min=3)", c9_ret_scores5)

    dev_seen = {}
    for d in dev_logs:
        if d.get("gate_decision") == "RETRIEVE" and d.get("scores_pool_N") and d["uid"] not in dev_seen:
            dev_seen[d["uid"]] = d["scores_pool_N"][:5]
    sim("Dev 182 (N=5, K_min=3)", list(dev_seen.values()))


def check_6_ta_are_prompt_tokens(r2, cut2):
    print("\n" + "=" * 72)
    print("6. ACTUAL TA-ARE PROMPT TOKENS ON TIER-2 CALLS")
    print("=" * 72)
    for label, rows in [
        ("Cut 1 C5", [d for d in r2 if d["config"] == "C5_PROPOSED_V1_STRICT"]),
        ("Cut 1 C6", [d for d in r2 if d["config"] == "C6_PROPOSED_V2_MACRO"]),
        ("Cut 2 C5", [d for d in cut2 if d["config"] == "C5_PROPOSED_V1_STRICT"]),
        ("Cut 2 C6", [d for d in cut2 if d["config"] == "C6_PROPOSED_V2_MACRO"]),
    ]:
        t2 = [d["gating_tokens"] for d in rows if d.get("gating_tokens", 0) > 0]
        t2_ret = [d for d in rows if d.get("gating_tokens", 0) > 0 and d["gating_decision"] == "RETRIEVE"]
        t2_skp = [d for d in rows if d.get("gating_tokens", 0) > 0 and d["gating_decision"] == "SKIP"]
        print(
            f"  {label}: calls={len(t2)}/{len(rows)} ({len(t2)/len(rows)*100:.2f}%) "
            f"[RET={len(t2_ret)} ({len(t2_ret)/len(t2)*100:.2f}%), SKIP={len(t2_skp)} ({len(t2_skp)/len(t2)*100:.2f}%)] | "
            f"avg_per_call={sum(t2)/len(t2):.2f} tok (min={min(t2)}, max={max(t2)}) | "
            f"amortized={sum(d.get('gating_tokens', 0) for d in rows)/len(rows):.2f} tok/Q"
        )


def main():
    r1 = load_jsonl("data/stage_c_run1_results.jsonl")
    r2 = load_jsonl("data/stage_c_run2_results.jsonl")
    cut2 = load_jsonl("data/stage_c_cut2_results.jsonl")
    c9 = load_jsonl("data/stage_c_c9_cut1_results.jsonl")
    v1_arch = load_jsonl("data/stage_c_run2_results_v1_archive.jsonl")
    dev_logs = load_jsonl("data/b1_pool_depth_sweep_logs.jsonl")

    check_1_c3_and_num_ctx(r1, r2, cut2, c9)
    check_2_judge_sources(r1, r2, cut2, c9)
    check_3_confounder(r1, r2, cut2, c9)
    check_4_tier2_full(r1, r2, cut2, v1_arch)
    check_5_double_truncation(c9, dev_logs)
    check_6_ta_are_prompt_tokens(r2, cut2)


if __name__ == "__main__":
    main()
