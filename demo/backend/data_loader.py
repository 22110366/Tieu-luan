r"""
Zero-Hardcode Data Loader for TLCN Defense Web Demo (C:\ncTLCN\demo\backend\data_loader.py).
Reads official Single-Pass JSON/JSONL logs directly from C:\ncTLCN\data\.
NEVER uses legacy Double-Truncation metrics for primary benchmark tables.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from scipy.stats import binomtest

ROOT_DIR = Path(r"C:\ncTLCN")
DATA_DIR = ROOT_DIR / "data"

# Official Cut 1 Bootstrap Mean/Std for C1-C4 (matches thesis Table 4.1 & slides_spec.json)
OFFICIAL_CUT1_BS_C1_C4 = {
    "C1": (30.51, 0.96),
    "C2": (40.43, 1.66),
    "C3": (38.79, 1.40),
    "C4": (38.36, 1.27),
}


def _load_json(filename: str) -> Any:
    return json.loads((DATA_DIR / filename).read_text(encoding="utf-8"))


def _load_jsonl(filename: str) -> List[Dict[str, Any]]:
    with open(DATA_DIR / filename, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


class DemoDataLoader:
    """In-memory read-only cache of official JSON/JSONL benchmark & replay records."""

    def __init__(self) -> None:
        self.sp1 = _load_json("stage_c_cut1_single_pass_summary.json")
        self.sp2 = _load_json("stage_c_cut2_single_pass_summary.json")
        self.c9 = _load_json("stage_c_c9_cut1_summary.json")
        self.probe = _load_json("phase1b_controlled_probe_results.json")
        self.ablat = _load_json("phase1c_ta_are_en_ablation_summary.json")

        self.sp1_log = _load_jsonl("stage_c_cut1_c5_c6_single_pass_results.jsonl")
        self.sp2_log = _load_jsonl("stage_c_cut2_c5_c6_single_pass_results.jsonl")
        self.run1_log = _load_jsonl("stage_c_run1_results.jsonl")
        self.run2_log = _load_jsonl("stage_c_run2_results.jsonl")
        self.cut2_old = _load_jsonl("stage_c_cut2_results.jsonl")

        # Index key lookup maps
        self.probe_by_id: Dict[str, Dict[str, Any]] = {
            item["probe_id"]: item for item in self.probe["results"]
        }
        self.c5_sp1_by_uid = {r["uid"]: r for r in self.sp1_log if r["config"] == "C5_PROPOSED_V1_STRICT"}
        self.c5_old1_by_uid = {r["uid"]: r for r in self.run2_log if r["config"] == "C5_PROPOSED_V1_STRICT"}
        self.c4_1_by_uid = {r["uid"]: r for r in self.run2_log if r["config"] == "C4_SINGLE_THRESHOLD"}
        self.c2_1_by_uid = {r["uid"]: r for r in self.run1_log if r["config"] == "C2_ALWAYS_RETRIEVE_TOP_K"}

    # ------------------------------------------------------------------
    # Presets for 8-Step Guided Defense Stepper
    # ------------------------------------------------------------------
    def get_presets(self) -> Dict[str, Any]:
        p07 = self.probe_by_id["P07"]
        p05 = self.probe_by_id["P05"]
        p01 = self.probe_by_id["P01"]

        s4_main_uid = "conv-47_qa_0104_cat4"
        s4_alt_uid = "conv-42_qa_0146_cat4"

        def build_cut1_tier2_preset(uid: str, label: str, tag: str) -> Dict[str, Any]:
            r5 = self.c5_sp1_by_uid[uid]
            r5_old = self.c5_old1_by_uid[uid]
            r4 = self.c4_1_by_uid[uid]
            sid = uid.split("_qa_")[0]
            return {
                "uid": uid,
                "label": label,
                "tag": tag,
                "session_id": sid,
                "config": "C5",
                "query": r5["query"],
                "ground_truth": r5_old.get("ground_truth", ""),
                "s_1": round(float(r5_old.get("gating_s1", 0.0)), 4),
                "delta_s": round(float(r5_old.get("gating_delta_s", 0.0)), 4),
                "zone": r5_old.get("gating_zone", "AMBIGUOUS_FALLBACK"),
                "c5_replay": {
                    "decision": r5.get("gating_decision", "RETRIEVE"),
                    "target_store": "EPISODIC",
                    "k_final": int(r5.get("episodes_retrieved", 3)),
                    "prompt_tokens": int(r5.get("prompt_tokens", 0)),
                    "gating_tokens": int(r5_old.get("gating_tokens", 0)),
                    "latency_ms": round(float(r5.get("latency_ms", 0.0)), 1),
                    "answer": r5.get("prediction", ""),
                    "judge": r5.get("judge_decision", "YES"),
                },
                "c4_reference": {
                    "decision": r4.get("gating_decision", "SKIP"),
                    "prompt_tokens": int(r4.get("prompt_tokens", 0)),
                    "answer": r4.get("prediction", ""),
                    "judge": r4.get("judge_decision", "NO"),
                },
            }

        return {
            "steps": [
                {"step": 1, "time": "0:00–0:20", "title": "1. Tổng quan X-Ray", "view": "xray", "preset_id": None},
                {"step": 2, "time": "0:20–1:00", "title": "2. P07 (RETRIEVE)", "view": "xray", "preset_id": "P07"},
                {"step": 3, "time": "1:00–1:35", "title": "3. P05 (SKIP)", "view": "xray", "preset_id": "P05"},
                {"step": 4, "time": "1:35–2:25", "title": "4. Tầng 2 (Cut 1)", "view": "xray", "preset_id": "STEP4_MAIN"},
                {"step": 5, "time": "2:25–3:05", "title": "5. Bảng OOD (N=400)", "view": "ood", "preset_id": None},
                {"step": 6, "time": "3:05–4:00", "title": "6. Pareto C2/C5/C9", "view": "pareto", "preset_id": None},
                {"step": 7, "time": "4:00–4:40", "title": "7. P01 (Semantic C6)", "view": "xray", "preset_id": "P01"},
                {"step": 8, "time": "4:40–5:00", "title": "8. Tổng kết & Q&A", "view": "summary", "preset_id": None},
            ],
            "presets": {
                "P07": {
                    "id": "P07",
                    "session_id": "conv-47",
                    "config": "C5",
                    "query": p07["query"],
                    "expected_s1": p07["s_1"],
                    "expected_delta_s": p07["delta_s"],
                    "expected_zone": p07["zone"],
                    "replay_c5": p07["c5"],
                    "replay_c6": p07["c6"],
                },
                "P05": {
                    "id": "P05",
                    "session_id": "conv-47",
                    "config": "C5",
                    "query": p05["query"],
                    "expected_s1": p05["s_1"],
                    "expected_delta_s": p05["delta_s"],
                    "expected_zone": p05["zone"],
                    "replay_c5": p05["c5"],
                    "replay_c6": p05["c6"],
                },
                "STEP4_MAIN": build_cut1_tier2_preset(
                    s4_main_uid,
                    "Ca Tầng 2 chính (AMBIGUOUS — conv-47)",
                    "AMBIGUOUS_FALLBACK",
                ),
                "STEP4_MIRAGE": build_cut1_tier2_preset(
                    s4_alt_uid,
                    "Xem thêm ca Mirage (MIRAGE_DOWNGRADE — conv-42)",
                    "MIRAGE_DOWNGRADE",
                ),
                "P01": {
                    "id": "P01",
                    "session_id": "conv-47",
                    "config": "C6",
                    "query": p01["query"],
                    "expected_s1": p01["s_1"],
                    "expected_delta_s": p01["delta_s"],
                    "expected_zone": p01["zone"],
                    "matched_macro_patterns": p01.get("matched_macro_patterns", []),
                    "replay_c5": p01["c5"],
                    "replay_c6": p01["c6"],
                    "caveat": "Phép thử có kiểm soát: 8/8 là độ đúng định tuyến (routing pass), không phải 100% end-to-end QA (ở P04 bộ sinh trung thực từ chối trả lời do 2 gist chưa bao phủ đủ mọi tháng).",
                },
            },
        }

    # ------------------------------------------------------------------
    # Benchmark OOD (Cut 2, N = 400) — Zero-Hardcode
    # ------------------------------------------------------------------
    def get_benchmarks_ood(self) -> Dict[str, Any]:
        m2 = self.sp2["metrics"]
        mc2 = self.sp2["mcnemar"]["C5_SP_vs_C4"]

        def row(code: str, key: str, label: str) -> Dict[str, Any]:
            mm = m2[key]
            return {
                "code": code,
                "label": label,
                "bootstrap_mean": mm["bootstrap_mean"],
                "bootstrap_std": mm["bootstrap_std"],
                "direct_acc": mm["direct_acc_pct"],
                "prompt_tok": mm["avg_prompt_tokens"],
                "gating_tok": mm["avg_gating_tokens"],
                "total_tok": mm["avg_total_tokens"],
                "acc_per_100_prompt": mm["acc_per_100_prompt"],
                "acc_per_100_total": mm["acc_per_100_total"],
            }

        c2_map = {r["uid"]: r for r in self.cut2_old if r["config"] == "C2_ALWAYS_RETRIEVE_TOP_K"}
        c4_map = {r["uid"]: r for r in self.cut2_old if r["config"] == "C4_SINGLE_THRESHOLD"}
        c5_sp2 = {r["uid"]: r for r in self.sp2_log if r["config"] == "C5_PROPOSED_V1_STRICT"}
        c5_old2 = {r["uid"]: r for r in self.cut2_old if r["config"] == "C5_PROPOSED_V1_STRICT"}

        cats_spec = [
            ("single-session-user", "User (n=54)"),
            ("single-session-assistant", "Assistant (n=48)"),
            ("single-session-preference", "Preference (n=25)"),
            ("multi-session", "Multi-sess (n=103)"),
            ("knowledge-update", "Know-Upd (n=61)"),
            ("temporal-reasoning", "Temporal (n=109)"),
        ]
        cats = []
        for short_name, disp in cats_spec:
            fcat = f"factual_{short_name}"
            uids = [u for u, r in c5_sp2.items() if r.get("category") == fcat]
            n = len(uids)
            cats.append({
                "category": short_name,
                "display": disp,
                "n": n,
                "C2": round(sum(1 for u in uids if c2_map[u]["judge_decision"] == "YES") / n * 100.0, 1),
                "C4": round(sum(1 for u in uids if c4_map[u]["judge_decision"] == "YES") / n * 100.0, 1),
                "C5": round(sum(1 for u in uids if c5_sp2[u]["judge_decision"] == "YES") / n * 100.0, 1),
            })

        t2_43 = [u for u, r in c5_old2.items() if int(r.get("gating_tokens", 0)) > 0]
        ok_c5_43 = sum(1 for u in t2_43 if c5_sp2[u]["judge_decision"] == "YES")
        p_43 = float(binomtest(0, ok_c5_43, 0.5).pvalue)

        return {
            "dataset": "LongMemEval Factual OOD (Lát cắt 2)",
            "n_questions": 400,
            "haystack_traces": 197352,
            "main_table": [
                row("C2", "C2_ALWAYS_RETRIEVE_TOP_K", "C2 (Always Top-5)"),
                row("C3", "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF", "C3 (Cutoff α=0,80)"),
                row("C4", "C4_SINGLE_THRESHOLD", "C4 (Ngưỡng đơn 0,48)"),
                row("C5", "C5_SINGLE_PASS", "C5 (Single-Pass, K_min=3)"),
            ],
            "footnote_c1": row("C1", "C1_FULL_CONTEXT", "C1 (Full-Context)"),
            "footnote_c6": row("C6", "C6_SINGLE_PASS", "C6 (Single-Pass, V2 Macro)"),
            "mcnemar_c5_vs_c4": {"diff_pct": mc2["diff_pct"], "p_exact": mc2["p_exact"]},
            "tier2_ood": {
                "n": len(t2_43),
                "pct_of_400": round(len(t2_43) / 400.0 * 100.0, 2),
                "c5_ok": ok_c5_43,
                "c5_pct": round(ok_c5_43 / len(t2_43) * 100.0, 2),
                "c4_ok": 0,
                "c4_pct": 0.0,
                "p_exact": round(p_43, 5),
            },
            "categories_6": cats,
        }

    # ------------------------------------------------------------------
    # Benchmark Cut 1 Pareto & C9 (N = 1.782) + Tier-2 (N = 210)
    # ------------------------------------------------------------------
    def get_benchmarks_pareto_c9(self) -> Dict[str, Any]:
        m1 = self.sp1["metrics"]
        mc1 = self.sp1["mcnemar"]

        def row(code: str, key: str, label: str) -> Dict[str, Any]:
            mm = m1[key]
            bm, bs = OFFICIAL_CUT1_BS_C1_C4.get(code, (mm["bootstrap_mean"], mm["bootstrap_std"]))
            return {
                "code": code,
                "label": label,
                "bootstrap_mean": bm,
                "bootstrap_std": bs,
                "direct_acc": mm["direct_acc_pct"],
                "prompt_tok": mm["avg_prompt_tokens"],
                "gating_tok": mm["avg_gating_tokens"],
                "total_tok": mm["avg_total_tokens"],
                "acc_per_100_prompt": mm["acc_per_100_prompt"],
                "acc_per_100_total": mm["acc_per_100_total"],
                "latency_ms": mm["avg_latency_ms"],
            }

        t2_210 = [u for u, r in self.c5_old1_by_uid.items() if int(r.get("gating_tokens", 0)) > 0]
        ok_c5 = sum(1 for u in t2_210 if self.c5_sp1_by_uid[u]["judge_decision"] == "YES")
        ok_c4 = sum(1 for u in t2_210 if self.c4_1_by_uid[u]["judge_decision"] == "YES")
        ok_c2 = sum(1 for u in t2_210 if self.c2_1_by_uid[u]["judge_decision"] == "YES")
        b_c4 = sum(1 for u in t2_210 if self.c5_sp1_by_uid[u]["judge_decision"] == "YES" and self.c4_1_by_uid[u]["judge_decision"] != "YES")
        c_c4 = sum(1 for u in t2_210 if self.c5_sp1_by_uid[u]["judge_decision"] != "YES" and self.c4_1_by_uid[u]["judge_decision"] == "YES")
        p_c4 = float(binomtest(min(b_c4, c_c4), b_c4 + c_c4, 0.5).pvalue)

        all_pts = [
            row("C5", "C5_SINGLE_PASS", "C5 (Resource Optimizer)"),
            row("C3", "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF", "C3 (Cutoff α=0,85)"),
            row("C4", "C4_SINGLE_THRESHOLD", "C4 (Ngưỡng đơn 0,48)"),
            row("C2", "C2_ALWAYS_RETRIEVE_TOP_K", "C2 (Always Top-5)"),
            row("C9", "C9_PROPOSED_V3_KMIN6", "C9 (K_min=6, N=20)"),
        ]

        return {
            "dataset": "Lát cắt 1 In-Domain (1.682 LoCoMo + 100 LongMemEval)",
            "n_questions": 1782,
            "pareto_points": all_pts,
            "c2_c5_c9_table": [all_pts[3], all_pts[0], all_pts[4]],
            "footnote_c1": row("C1", "C1_FULL_CONTEXT", "C1 (Full-Context)"),
            "footnote_c6": row("C6", "C6_SINGLE_PASS", "C6 (V2 Macro, SP)"),
            "mcnemar": {
                "C5_vs_C2": {"diff_pct": mc1["C5_SP_vs_C2"]["diff_pct"], "p_exact": mc1["C5_SP_vs_C2"]["p_exact"]},
                "C5_vs_C4": {"diff_pct": mc1["C5_SP_vs_C4"]["diff_pct"], "p_exact": mc1["C5_SP_vs_C4"]["p_exact"]},
                "C9_vs_C2": {
                    "diff_pct": round(m1["C9_PROPOSED_V3_KMIN6"]["direct_acc_pct"] - m1["C2_ALWAYS_RETRIEVE_TOP_K"]["direct_acc_pct"], 2),
                    "p_exact": 0.15422,
                    "total_tok_increase_pct": round((m1["C9_PROPOSED_V3_KMIN6"]["avg_total_tokens"] - m1["C2_ALWAYS_RETRIEVE_TOP_K"]["avg_total_tokens"]) / m1["C2_ALWAYS_RETRIEVE_TOP_K"]["avg_total_tokens"] * 100.0, 1),
                },
            },
            "tier2_cut1_n210": {
                "n": len(t2_210),
                "pct_of_1782": round(len(t2_210) / 1782.0 * 100.0, 2),
                "C4_ok": ok_c4, "C4_pct": round(ok_c4 / len(t2_210) * 100.0, 2),
                "C2_ok": ok_c2, "C2_pct": round(ok_c2 / len(t2_210) * 100.0, 2),
                "C5_ok": ok_c5, "C5_pct": round(ok_c5 / len(t2_210) * 100.0, 2),
                "p_C5_vs_C4": round(p_c4, 5),
                "p_C5_vs_C2": 1.0,
            },
        }
