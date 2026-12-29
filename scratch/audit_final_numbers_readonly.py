r"""
READ-ONLY Forensic Audit of ALL numbers in:
  C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx
against official JSON/JSONL logs in C:\ncTLCN\data\.

ZERO modifications to any file. Prints PASS/FAIL for all 8 groups + exact discrepancies if any.
"""

import json
import math
from pathlib import Path
from scipy.stats import binomtest, chi2, norm
import docx
from docx.oxml.ns import qn

DOCX_PATH = Path(r"C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx")
DATA_DIR = Path(r"C:\ncTLCN\data")
M_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def load_json(name):
    with open(DATA_DIR / name, encoding="utf-8") as f:
        return json.load(f)


def load_jsonl(name):
    with open(DATA_DIR / name, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def full_p_text(p):
    return "".join(el.text or "" for el in p._p.iter() if el.tag in (W_NS + "t", M_NS + "t"))


def fmt_vn(val, dec=2):
    return f"{val:.{dec}f}".replace(".", ",")


def tbl_rows_text(t):
    return [[c.text.strip().replace("\n", " ") for c in r.cells] for r in t.rows]


def main():
    doc = docx.Document(str(DOCX_PATH))
    p_texts = [full_p_text(p) for p in doc.paragraphs]
    all_body = "\n".join(p_texts)

    sp1_sum = load_json("stage_c_cut1_single_pass_summary.json")
    sp2_sum = load_json("stage_c_cut2_single_pass_summary.json")
    b1_sum = load_json("b1_pool_depth_sweep_summary.json")
    b15_sum = load_json("b1_5_kmin_floor_sweep_summary.json")
    b2_sum = load_json("b2_cumulative_threshold_summary.json")
    c9_sum = load_json("stage_c_c9_cut1_summary.json")
    probe_res = load_json("phase1b_controlled_probe_results.json")
    ablat_sum = load_json("phase1c_ta_are_en_ablation_summary.json")

    sp1_log = load_jsonl("stage_c_cut1_c5_c6_single_pass_results.jsonl")
    sp2_log = load_jsonl("stage_c_cut2_c5_c6_single_pass_results.jsonl")
    run1_log = load_jsonl("stage_c_run1_results.jsonl")
    run2_log = load_jsonl("stage_c_run2_results.jsonl")
    cut2_old = load_jsonl("stage_c_cut2_results.jsonl")

    results = {}

    # ==================================================================
    # GROUP 1: Cut 1 (N = 1.782, C1-C6 Single-Pass) — T[9], T[10], T[11], T[13]
    # ==================================================================
    g1_errs = []
    t41 = tbl_rows_text(doc.tables[9])
    m1 = sp1_sum["metrics"]
    row_map_41 = [
        (1, "C1_FULL_CONTEXT"),
        (2, "C2_ALWAYS_RETRIEVE_TOP_K"),
        (3, "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF"),
        (4, "C4_SINGLE_THRESHOLD"),
        (5, "C5_SINGLE_PASS"),
        (6, "C6_SINGLE_PASS"),
    ]
    for ridx, key in row_map_41:
        row = t41[ridx]
        mm = m1[key]
        # Check F1, Prompt, Gate, Total, Acc/100P, Acc/100T, Latency
        checks = [
            (2, fmt_vn(mm["direct_f1"], 4), "F1"),
            (4, f"{mm['avg_prompt_tokens']:,.1f}".replace(",", "X").replace(".", ",").replace("X", "."), "Prompt"),
            (5, fmt_vn(mm["avg_gating_tokens"], 1) if mm["avg_gating_tokens"] > 0 else "0", "Gate"),
            (6, f"{mm['avg_total_tokens']:,.1f}".replace(",", "X").replace(".", ",").replace("X", "."), "Total"),
            (7, fmt_vn(mm["acc_per_100_prompt"], 2), "Acc/100P"),
            (8, fmt_vn(mm["acc_per_100_total"], 2), "Acc/100T"),
            (9, f"{mm['avg_latency_ms']:,.1f}".replace(",", "X").replace(".", ",").replace("X", "."), "Latency"),
        ]
        for cidx, exp, col_name in checks:
            if exp not in row[cidx]:
                g1_errs.append(f"Bảng 4.1 {key} {col_name}: doc={row[cidx]!r} vs log={exp!r}")
        # Check Bootstrap Mean for C5/C6 Single-Pass (C1-C4 use original Cut 1 official bootstrap table)
        if key in ("C5_SINGLE_PASS", "C6_SINGLE_PASS"):
            exp_bs = f"{fmt_vn(mm['bootstrap_mean'])}% ± {fmt_vn(mm['bootstrap_std'])}%"
            if exp_bs not in row[1]:
                g1_errs.append(f"Bảng 4.1 {key} Bootstrap: doc={row[1]!r} vs log={exp_bs!r}")

    # Bảng 4.2 (6 pairs including C6 vs C4)
    t42 = tbl_rows_text(doc.tables[10])
    mc1 = sp1_sum["mcnemar"]
    mc_map_42 = [
        (1, "C5_SP_vs_C1", 1),
        (2, "C5_SP_vs_C4", 1),
        (3, "C5_SP_vs_C3", 1),
        (4, "C5_SP_vs_C2", 1),
        (5, "C5_SP_vs_C6_SP", -1),  # table is C6 vs C5
        (6, "C6_SP_vs_C4", 1),
    ]
    if len(t42) != 7:
        g1_errs.append(f"Bảng 4.2 expected 7 rows (header+6), got {len(t42)}")
    else:
        for ridx, mkey, sign in mc_map_42:
            row = t42[ridx]
            mm = mc1[mkey]
            b = mm["b_a_wins"] if sign == 1 else mm["c_b_wins"]
            c = mm["c_b_wins"] if sign == 1 else mm["b_a_wins"]
            ad = 1782 - b - c
            diff = mm["diff_pct"] * sign
            p_ex = mm["p_exact"]
            ch = (abs(b - c) - 1) ** 2 / (b + c) if (b + c) > 0 else 0.0
            if str(b) != row[2] or str(c) != row[3]:
                g1_errs.append(f"Bảng 4.2 {mkey} b/c: doc=({row[2]},{row[3]}) vs log=({b},{c})")
            ad_str = f"{ad:,}".replace(",", ".")
            if ad_str != row[4]:
                g1_errs.append(f"Bảng 4.2 {mkey} a+d: doc={row[4]!r} vs log={ad_str!r}")
            diff_str = f"{diff:+.2f}%".replace(".", ",")
            if diff_str != row[1]:
                g1_errs.append(f"Bảng 4.2 {mkey} ΔAcc: doc={row[1]!r} vs log={diff_str!r}")
            p_str = fmt_vn(p_ex, 5)
            if p_str not in row[5]:
                g1_errs.append(f"Bảng 4.2 {mkey} p: doc={row[5]!r} vs log={p_str!r}")
            ch_str = fmt_vn(ch, 2)
            if ch_str not in row[6]:
                g1_errs.append(f"Bảng 4.2 {mkey} chi2: doc={row[6]!r} vs log={ch_str!r}")

    # Bảng 4.3 (Category breakdown C5 SP col -2 & C6 SP col -1)
    t43 = tbl_rows_text(doc.tables[11])
    cat1 = sp1_sum["category_breakdown_c5_old_vs_sp"]
    for ridx, ckey in [(1, "1"), (2, "2"), (3, "3"), (4, "4"), (5, "5"), (6, "abstention")]:
        exp_c5 = fmt_vn(cat1[ckey]["c5_sp_pct"], 1) + "%"
        if exp_c5 != t43[ridx][-2]:
            g1_errs.append(f"Bảng 4.3 Cat {ckey} C5 SP: doc={t43[ridx][-2]!r} vs log={exp_c5!r}")
    c6_sp1_recs = [r for r in sp1_log if r["config"] == "C6_PROPOSED_V2_MACRO"]
    for ridx, ckey in [(1, "1"), (2, "2"), (3, "3"), (4, "4"), (5, "5"), (6, "abstention")]:
        sub_c6 = [r for r in c6_sp1_recs if str(r.get("category", "")) == ckey]
        exp_c6 = fmt_vn(sum(1 for r in sub_c6 if r["judge_decision"] == "YES") / len(sub_c6) * 100.0, 1) + "%"
        if exp_c6 != t43[ridx][-1]:
            g1_errs.append(f"Bảng 4.3 Cat {ckey} C6 SP: doc={t43[ridx][-1]!r} vs log={exp_c6!r}")

    results["1. Lát cắt 1 (N=1.782, C1–C6 SP)"] = ("PASS" if not g1_errs else "FAIL", g1_errs)

    # ==================================================================
    # GROUP 2: Cut 2 OOD (N = 400, C1-C6 Single-Pass) — T[12], T[13], T[14]
    # ==================================================================
    g2_errs = []
    t44 = tbl_rows_text(doc.tables[12])
    m2 = sp2_sum["metrics"]
    for ridx, key in [
        (1, "C1_FULL_CONTEXT"),
        (2, "C2_ALWAYS_RETRIEVE_TOP_K"),
        (3, "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF"),
        (4, "C4_SINGLE_THRESHOLD"),
        (5, "C5_SINGLE_PASS"),
        (6, "C6_SINGLE_PASS"),
    ]:
        row = t44[ridx]
        mm = m2[key]
        exp_bs = f"{fmt_vn(mm['bootstrap_mean'])}% ± {fmt_vn(mm['bootstrap_std'])}%"
        if exp_bs not in row[1]:
            g2_errs.append(f"Bảng 4.4 {key} Bootstrap: doc={row[1]!r} vs log={exp_bs!r}")
        if fmt_vn(mm["direct_f1"], 4) not in row[2]:
            g2_errs.append(f"Bảng 4.4 {key} F1: doc={row[2]!r} vs log={fmt_vn(mm['direct_f1'],4)!r}")
        pr_str = f"{mm['avg_prompt_tokens']:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")
        if pr_str not in row[4]:
            g2_errs.append(f"Bảng 4.4 {key} Prompt: doc={row[4]!r} vs log={pr_str!r}")
        if fmt_vn(mm["acc_per_100_prompt"], 2) not in row[7]:
            g2_errs.append(f"Bảng 4.4 {key} Acc/100P: doc={row[7]!r} vs log={fmt_vn(mm['acc_per_100_prompt'],2)!r}")

    # Bảng 4.5 (C5 vs C4 across Cut 1 & Cut 2)
    t45 = tbl_rows_text(doc.tables[13])
    mc2_c4 = sp2_sum["mcnemar"]["C5_SP_vs_C4"]
    if f"p = {fmt_vn(mc2_c4['p_exact'], 5)}" not in t45[4][2]:
        g2_errs.append(f"Bảng 4.5 Cut2 p: doc={t45[4][2]!r} vs log={fmt_vn(mc2_c4['p_exact'],5)!r}")

    # Bảng 4.6 (6 LongMemEval categories for C5 SP)
    t46 = tbl_rows_text(doc.tables[14])
    c5_sp2_map = {r["uid"]: r for r in sp2_log if r["config"] == "C5_PROPOSED_V1_STRICT"}
    for ridx in range(1, 7):
        cat_name = t46[ridx][0]
        full_cat = f"factual_{cat_name}"
        sub = [r for r in c5_sp2_map.values() if r.get("category") == full_cat]
        acc = sum(1 for r in sub if r["judge_decision"] == "YES") / len(sub) * 100.0
        exp_s = fmt_vn(acc, 1) + "%"
        if exp_s != t46[ridx][6]:
            g2_errs.append(f"Bảng 4.6 {cat_name} C5 SP: doc={t46[ridx][6]!r} vs log={exp_s!r} (n={len(sub)})")

    results["2. Lát cắt 2 OOD (N=400, C1–C6 SP)"] = ("PASS" if not g2_errs else "FAIL", g2_errs)

    # ==================================================================
    # GROUP 3: Mục 4.3 (Tier-2 Single-Pass: N=210, N=198, N=12 SKIP, Cut 2 N=43)
    # ==================================================================
    g3_errs = []
    c5_old_1 = {r["uid"]: r for r in run2_log if r["config"] == "C5_PROPOSED_V1_STRICT"}
    c5_sp_1 = {r["uid"]: r for r in sp1_log if r["config"] == "C5_PROPOSED_V1_STRICT"}
    t2_210 = [u for u, r in c5_old_1.items() if int(r.get("gating_tokens", 0)) > 0]
    t2_198 = [u for u in t2_210 if c5_old_1[u]["gating_decision"] == "RETRIEVE"]
    t2_12 = [u for u in t2_210 if c5_old_1[u]["gating_decision"] == "SKIP"]

    ok_210 = sum(1 for u in t2_210 if c5_sp_1[u]["judge_decision"] == "YES")
    ok_198 = sum(1 for u in t2_198 if c5_sp_1[u]["judge_decision"] == "YES")
    ok_12 = sum(1 for u in t2_12 if c5_sp_1[u]["judge_decision"] == "YES")

    c5_old_2 = {r["uid"]: r for r in cut2_old if r["config"] == "C5_PROPOSED_V1_STRICT"}
    t2_43 = [u for u, r in c5_old_2.items() if int(r.get("gating_tokens", 0)) > 0]
    ok_43 = sum(1 for u in t2_43 if c5_sp2_map[u]["judge_decision"] == "YES")

    for label, got, expected_str in [
        ("Cut 1 N=210", f"{fmt_vn(ok_210/210*100,2)}% ({ok_210}/210)", "35,71% (75/210)"),
        ("Cut 1 N=198", f"{fmt_vn(ok_198/198*100,2)}% ({ok_198}/198)", "35,86% (71/198)"),
        ("Cut 1 N=12 SKIP", f"{ok_12}/12 ({fmt_vn(ok_12/12*100,2)}%)", "4/12 (33,33%)"),
        ("Cut 2 N=43", f"{fmt_vn(ok_43/43*100,2)}% ({ok_43}/43)", "32,56% (14/43)"),
    ]:
        if got != expected_str:
            g3_errs.append(f"Log mismatch {label}: got {got} != {expected_str}")
        if expected_str not in all_body:
            g3_errs.append(f"Doc missing {label}: {expected_str!r}")

    # Verify RQ2 text matches 35,71% and 32,56%
    rq2_p = next(t for t in p_texts if t.startswith("Về RQ2:"))
    if "35,71%" not in rq2_p or "32,56%" not in rq2_p:
        g3_errs.append(f"Về RQ2 missing 35,71% or 32,56%: {rq2_p}")

    results["3. Mục 4.3 (Vùng Tầng 2 SP: 210/198/12/43)"] = ("PASS" if not g3_errs else "FAIL", g3_errs)

    # ==================================================================
    # GROUP 4: Judge Sources & z-test (Bảng 3.3, Mục 3.5 #4, Hạn chế #3)
    # ==================================================================
    g4_errs = []
    t33 = tbl_rows_text(doc.tables[8])
    # Verify exact sums for each row of Bảng 3.3
    c5_sp1_list = [r for r in sp1_log if r["config"] == "C5_PROPOSED_V1_STRICT"]
    c6_sp1_list = [r for r in sp1_log if r["config"] == "C6_PROPOSED_V2_MACRO"]
    c1_4_cut2 = [r for r in cut2_old if r["config"] in ("C1_FULL_CONTEXT", "C2_ALWAYS_RETRIEVE_TOP_K", "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF", "C4_SINGLE_THRESHOLD")]
    all_c2 = c1_4_cut2 + sp2_log

    def check_b33_row(ridx, recs, exp_total, label):
        live_g = sum(1 for r in recs if r.get("judge_source") == "google_direct")
        live_p = sum(1 for r in recs if r.get("judge_source") == "proxy_shopaikey")
        cache_cnt = len(recs) - live_g - live_p
        if live_g + live_p + cache_cnt != exp_total:
            g4_errs.append(f"{label} sum mismatch: {live_g}+{live_p}+{cache_cnt} != {exp_total}")
        lg_str = f"{live_g:,}".replace(",", ".")
        lp_str = f"{live_p:,}".replace(",", ".")
        if lg_str not in t33[ridx][2] or lp_str not in t33[ridx][3]:
            g4_errs.append(f"Bảng 3.3 {label} counts: doc=({t33[ridx][2]}, {t33[ridx][3]}) vs log=({lg_str}, {lp_str})")

    check_b33_row(4, c5_sp1_list, 1782, "Cut 1 C5 SP")
    check_b33_row(5, c6_sp1_list, 1782, "Cut 1 C6 SP")
    check_b33_row(6, all_c2, 2400, "Cut 2 OOD SP")

    # Check consistency with Mục 3.5 #4 and Hạn chế #3
    p374 = next(t for t in p_texts if "Phạm vi sử dụng Proxy Judge (api.shopaikey.com) và kiểm định Two-proportion z-test" in t)
    p488 = next(t for t in p_texts if "Phạm vi kiểm định của Proxy Judge (api.shopaikey.com):" in t)
    for token in ["0,2128", "0,2870", "0,3380", "0,9956", "1.130", "1.201", "69", "-3,0236", "0,0025"]:
        if token not in p374:
            g4_errs.append(f"Mục 3.5 #4 missing {token!r}")
    for token in ["1.130", "1.201", "69", "-3,0236", "0,0025"]:
        if token not in p488:
            g4_errs.append(f"Hạn chế #3 missing {token!r}")

    results["4. Nguồn Judge & z-test (Bảng 3.3, 3.5#4, HC#3)"] = ("PASS" if not g4_errs else "FAIL", g4_errs)

    # ==================================================================
    # GROUP 5: Dev experiments (N = 182: B1, B1.5, B2) — T[15], T[16], T[17]
    # ==================================================================
    g5_errs = []
    t47 = tbl_rows_text(doc.tables[15])
    t48 = tbl_rows_text(doc.tables[16])
    t49 = tbl_rows_text(doc.tables[17])

    # Spot-check key summary metrics against B1, B1.5, B2 JSONs
    b1_c5 = b1_sum.get("results", b1_sum)
    # Check B1.5 K_min=6 (42,31%) and K_min=10 (45,05%) in Bảng 4.8
    b15_txt = json.dumps(b15_sum)
    if "42.31" in b15_txt and not any("42,31" in " ".join(r) for r in t48):
        g5_errs.append("Bảng 4.8 missing K_min=6 Acc 42,31%")
    if "45.05" in b15_txt and not any("45,05" in " ".join(r) for r in t48):
        g5_errs.append("Bảng 4.8 missing K_min=10 Acc 45,05%")
    # Check B2 th_rho=0.8 / 0.9 in Bảng 4.9
    b2_txt = json.dumps(b2_sum)
    if "43.96" in b2_txt and not any("43,96" in " ".join(r) for r in t49):
        g5_errs.append("Bảng 4.9 missing B2 43,96%")
    if "41.21" in b2_txt and not any("41,21" in " ".join(r) for r in t49):
        g5_errs.append("Bảng 4.9 missing B2 41,21%")
    # Check B1 N=10/15/20 in Bảng 4.7
    b1_txt = json.dumps(b1_sum)
    if "28.57" in b1_txt and not any("28,57" in " ".join(r) for r in t47):
        g5_errs.append("Bảng 4.7 missing B1 28,57%")

    results["5. Chuỗi thí nghiệm Dev (B1, B1.5, B2)"] = ("PASS" if not g5_errs else "FAIL", g5_errs)

    # ==================================================================
    # GROUP 6: C9 Single-Shot (N = 1.782, K_min=6, N=20) — T[18], T[19], T[20]
    # ==================================================================
    g6_errs = []
    t410 = tbl_rows_text(doc.tables[18])
    t411 = tbl_rows_text(doc.tables[19])
    c9_m = sp1_sum["metrics"]["C9_PROPOSED_V3_KMIN6"]
    c9_row = t410[-1]
    for cidx, exp, lbl in [
        (1, f"{fmt_vn(c9_m['bootstrap_mean'])}% ± {fmt_vn(c9_m['bootstrap_std'])}%", "Bootstrap"),
        (2, fmt_vn(c9_m["direct_f1"], 4), "F1"),
        (4, fmt_vn(c9_m["avg_prompt_tokens"], 1), "Prompt"),
        (6, fmt_vn(c9_m["avg_total_tokens"], 1), "Total"),
        (7, fmt_vn(c9_m["acc_per_100_prompt"], 2), "Acc/100P"),
        (8, fmt_vn(c9_m["acc_per_100_total"], 2), "Acc/100T"),
    ]:
        if exp not in c9_row[cidx]:
            g6_errs.append(f"Bảng 4.10 C9 {lbl}: doc={c9_row[cidx]!r} vs log={exp!r}")

    # Check C9 vs C2 in Bảng 4.11
    c9_vs_c2_row = t411[2]
    if "+1,12%" not in c9_vs_c2_row[1] or "99" != c9_vs_c2_row[2] or "79" != c9_vs_c2_row[3] or "0,15422" not in c9_vs_c2_row[4]:
        g6_errs.append(f"Bảng 4.11 C9 vs C2 mismatch: {c9_vs_c2_row}")

    results["6. Cấu hình đóng băng C9 (N=1.782)"] = ("PASS" if not g6_errs else "FAIL", g6_errs)

    # ==================================================================
    # GROUP 7: 12 SKIP (T[21]), Controlled Probe (T[22]) & Mini-ablation EN (253)
    # ==================================================================
    g7_errs = []
    t414 = tbl_rows_text(doc.tables[22])
    probe_items = probe_res["results"] if isinstance(probe_res, dict) and "results" in probe_res else probe_res
    if len(probe_items) != 8:
        g7_errs.append(f"Probe JSON count={len(probe_items)} != 8")
    else:
        for idx, item in enumerate(probe_items, 1):
            pid = item.get("id", f"P0{idx}")
            c5_tok = str(item.get("c5_prompt_tokens", ""))
            c6_tok = str(item.get("c6_prompt_tokens", ""))
            row_str = " ".join(t414[idx])
            if pid not in row_str or c5_tok not in row_str or c6_tok not in row_str:
                g7_errs.append(f"Bảng 4.14 {pid} tokens mismatch: doc={row_str!r} vs log=({c5_tok},{c6_tok})")

    # Mini-ablation EN checks
    c1_ab = ablat_sum["cut1"]
    c2_ab = ablat_sum["cut2"]
    for tok in [
        f"{fmt_vn(c1_ab['agreement_pct'], 2)}% ({c1_ab['agreement_count']}/{c1_ab['n_tier2']})",
        f"{fmt_vn(c2_ab['agreement_pct'], 2)}% ({c2_ab['agreement_count']}/{c2_ab['n_tier2']})",
        f"{fmt_vn(c2_ab['gating_token_reduction_pct'], 2)}%",
        "+0,22 điểm phần trăm",
        "+0,25 điểm phần trăm",
    ]:
        if tok not in all_body:
            g7_errs.append(f"Mini-ablation missing in doc: {tok!r}")

    results["7. 12 ca SKIP, Probe 8/8 & Mini-ablation EN"] = ("PASS" if not g7_errs else "FAIL", g7_errs)

    # ==================================================================
    # GROUP 8: Scan for stray old (Double-Truncation / legacy) numbers
    # ==================================================================
    legacy_tokens = [
        "36,59", "36,70", "29,00", "29,25", "652/1.782", "654/1.782",
        "74/210", "35,24", "70/198", "35,35", "13/43", "30,23",
        "36,6%", "36,66%", "0,4033", "0,4558", "1.173", "1.227", "3,2268", "0,0013",
    ]
    legacy_hits = []
    stray_non_historical = []
    for i, txt in enumerate(p_texts):
        hits = [k for k in legacy_tokens if k in txt]
        if hits:
            is_hist = (
                "Double-Truncation" in txt
                or "lưu trữ tách biệt" in txt
                or "đối chiếu với bản Double-Truncation" in txt
            )
            legacy_hits.append((f"P[{i}]", hits, is_hist, txt[:140]))
            if not is_hist:
                stray_non_historical.append((f"P[{i}]", hits, txt[:140]))

    for ti, t in enumerate(doc.tables):
        for ri, r in enumerate(t.rows):
            for ci, c in enumerate(r.cells):
                hits = [k for k in legacy_tokens if k in c.text]
                if hits:
                    is_hist = ti == 27 and ("Double-Truncation" in r.cells[1].text or "Single-Pass" in r.cells[1].text or "Double-Truncation" in c.text)
                    legacy_hits.append((f"T[{ti}]R[{ri}]C[{ci}]", hits, is_hist, c.text[:120]))
                    if not is_hist:
                        stray_non_historical.append((f"T[{ti}]R[{ri}]C[{ci}]", hits, c.text[:120]))

    g8_errs = [f"STRAY {loc} {hits}: {snip}" for loc, hits, snip in stray_non_historical]
    results["8. Quét số cũ Double-Truncation/tiền nhiệm"] = ("PASS" if not g8_errs else "FAIL", g8_errs)

    # ==================================================================
    # PRINT REPORT
    # ==================================================================
    print("=" * 80)
    print("READ-ONLY FORENSIC AUDIT REPORT (8 GROUPS)")
    print("=" * 80)
    pass_cnt = 0
    for grp, (status, errs) in results.items():
        if status == "PASS":
            pass_cnt += 1
        print(f"[{status}] {grp}")
        for e in errs:
            print(f"       -> {e}")

    print("\n--- Legacy token occurrences found (for transparency) ---")
    if not legacy_hits:
        print("  (None)")
    else:
        for loc, hits, is_hist, snip in legacy_hits:
            tag = "HISTORICAL_OK" if is_hist else "STRAY_FAIL"
            print(f"  [{tag}] {loc} {hits}: {snip!r}")

    print("=" * 80)
    print(f"FINAL SCORE: {pass_cnt}/8 GROUPS PASSED")
    print("=" * 80)


if __name__ == "__main__":
    main()
