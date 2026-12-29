"""
Generate 5 minimalist black-and-white / grayscale academic figures (300 DPI)
directly from verified project data for draft_v2/TLCN_BaoCao_HoanThien_PhamQuocLong_22110366.docx.
"""

import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Polygon
import numpy as np

BASE_DIR = r"c:\ncTLCN"
DATA_DIR = os.path.join(BASE_DIR, "data")
FIG_DIR = os.path.join(BASE_DIR, "draft_v2", "figures")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "axes.edgecolor": "#000000",
    "axes.linewidth": 0.9,
    "xtick.color": "#000000",
    "ytick.color": "#000000",
    "text.color": "#000000",
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#FFFFFF",
    "savefig.facecolor": "#FFFFFF",
})


def _draw_box(ax, x, y, w, h, text, fontsize=9.5, bold=False, lw=1.2, ls="-", fill="#FFFFFF"):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        linewidth=lw, linestyle=ls, edgecolor="#000000", facecolor=fill, zorder=3
    )
    ax.add_patch(box)
    ax.text(
        x + w / 2, y + h / 2, text,
        ha="center", va="center", fontsize=fontsize,
        fontweight=("bold" if bold else "normal"),
        color="#000000", zorder=4, linespacing=1.25
    )


def _draw_arrow(ax, x1, y1, x2, y2, label="", lx=None, ly=None, fontsize=8.5, ls="-"):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>", color="#000000", lw=1.1, ls=ls, shrinkA=0, shrinkB=0),
        zorder=2
    )
    if label:
        tx = lx if lx is not None else (x1 + x2) / 2
        ty = ly if ly is not None else (y1 + y2) / 2
        ax.text(
            tx, ty, label, ha="center", va="center", fontsize=fontsize, color="#000000",
            bbox=dict(boxstyle="square,pad=0.12", facecolor="#FFFFFF", edgecolor="none"), zorder=5
        )


def make_fig_2_1():
    fig, ax = plt.subplots(figsize=(10.5, 6.2), dpi=300)
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 6.2)
    ax.axis("off")

    # Outer Write-Path group
    wp = patches.Rectangle((0.25, 3.85), 10.0, 2.1, linewidth=1.0, linestyle="--", edgecolor="#555555", facecolor="#FFFFFF", zorder=1)
    ax.add_patch(wp)
    ax.text(0.45, 5.72, "ĐƯỜNG GHI (Write-Path — Khóa cứng khi eval_mode = True)", fontsize=10, fontweight="bold", color="#000000")

    _draw_box(ax, 0.5, 4.2, 2.0, 1.15, "Lượt hội thoại mới\n(User / Assistant)", fontsize=9.5, bold=True)
    _draw_box(ax, 3.1, 4.2, 2.7, 1.15, "Episodic Store\n(all-MiniLM-L6-v2, 384d)\nChromaDB HNSW Cosine", fontsize=9)
    _draw_box(ax, 6.4, 4.2, 1.4, 1.15, "Gom lô\nbatch = 10\nSoS = 4", fontsize=9)
    _draw_box(ax, 8.3, 4.2, 1.75, 1.15, "Semantic Store\n(SemanticGist)\nAge Decay λ=0,05", fontsize=9)

    _draw_arrow(ax, 2.5, 4.78, 3.1, 4.78)
    _draw_arrow(ax, 5.8, 4.78, 6.4, 4.78)
    _draw_arrow(ax, 7.8, 4.78, 8.3, 4.78)

    # Outer Read-Path group
    rp = patches.Rectangle((0.25, 0.12), 10.0, 3.38, linewidth=1.0, linestyle="--", edgecolor="#555555", facecolor="#FFFFFF", zorder=1)
    ax.add_patch(rp)
    ax.text(0.45, 3.27, "ĐƯỜNG ĐỌC (Read-Path)", fontsize=10, fontweight="bold", color="#000000")

    _draw_box(ax, 0.45, 1.9, 1.5, 1.0, "Truy vấn\nhiện tại ($q$)", fontsize=9.5, bold=True)
    _draw_box(ax, 2.35, 1.9, 2.15, 1.0, "B1: Dual Probe\nk_probe = 5 (0 tok)\nTrích $s_1$ và $\\Delta s = s_1 - s_5$", fontsize=8.8)
    _draw_box(ax, 4.9, 1.9, 2.35, 1.0, "B2: Phân định 3 miền\n$\\tau_{\\mathrm{low}}=0,44$; $\\tau_{\\mathrm{high}}=0,48$\n$\\delta_{\\mathrm{margin}}=0,02$ (Mirage)", fontsize=8.8)
    _draw_box(ax, 7.75, 1.9, 2.25, 1.0, "B3: Tầng 2 TA-ARE\ngemini-3.5-flash-lite\n4-shot No-Doc (YES/NO)", fontsize=8.8)

    _draw_box(ax, 2.35, 0.52, 2.25, 0.92, "Vùng thấp ($s_1 \\leq 0,44$)\nV1: Strict SKIP (C5/C9)\nV2: Macro-Intent (C6)", fontsize=8.5)
    _draw_box(ax, 5.1, 0.52, 2.35, 0.92, "B4: Hậu truy xuất\nAdaptive-$k$ + sàn $K_{\\min}$\n(C5/C6: $K_{\\min}=3$; C9: 6, $N$=20)", fontsize=8.5)
    _draw_box(ax, 7.85, 0.52, 2.15, 0.92, "B5–B6: Sinh & Log\nPrompt ≤ 3.500 tok\ngemma2:9b → JSONL", fontsize=8.8, bold=True)

    # Arrows Write -> B1 (routed at x=4.15 cleanly to the right of Read-Path header text)
    ax.plot([4.45, 4.45, 4.15], [4.2, 3.65, 3.65], color="#000000", lw=1.1, ls=":", zorder=2)
    _draw_arrow(ax, 4.15, 3.65, 4.15, 2.9, label="Top-5", lx=4.55, ly=3.68, ls=":")
    _draw_arrow(ax, 1.95, 2.4, 2.35, 2.4)
    _draw_arrow(ax, 4.5, 2.4, 4.9, 2.4)
    _draw_arrow(ax, 7.25, 2.4, 7.75, 2.4, label="Mơ hồ / Mirage", lx=7.5, ly=2.62, fontsize=7.8)
    _draw_arrow(ax, 6.05, 1.9, 6.05, 1.44, label="Tin cậy cao", lx=5.52, ly=1.68, fontsize=8.0)
    _draw_arrow(ax, 5.3, 1.9, 3.8, 1.44, label="Điểm thấp", lx=4.48, ly=1.66, fontsize=8.0)
    _draw_arrow(ax, 8.6, 1.9, 6.8, 1.44, label="YES", lx=7.85, ly=1.7, fontsize=8.0)
    _draw_arrow(ax, 9.25, 1.9, 9.25, 1.44, label="NO (SKIP)", lx=9.62, ly=1.66, fontsize=8.0)
    _draw_arrow(ax, 7.45, 0.98, 7.85, 0.98)
    # Orthogonal V1 SKIP path cleanly above bottom border
    ax.plot([3.48, 3.48, 8.5, 8.5], [0.52, 0.28, 0.28, 0.52], color="#000000", lw=1.1, ls="--", zorder=2)
    _draw_arrow(ax, 8.5, 0.28, 8.5, 0.52, label="V1 SKIP", lx=5.8, ly=0.28, fontsize=7.8, ls="--")

    out = os.path.join(FIG_DIR, "fig_2_1_architecture_v3.png")
    fig.savefig(out, dpi=300, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print(f"[OK] {out}")


def _draw_diamond(ax, cx, cy, w, h, text, fontsize=8.8):
    pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
    poly = Polygon(pts, closed=True, linewidth=1.2, edgecolor="#000000", facecolor="#FFFFFF", zorder=3)
    ax.add_patch(poly)
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fontsize, fontweight="bold", color="#000000", zorder=4)


def make_fig_2_2():
    fig, ax = plt.subplots(figsize=(10.7, 6.7), dpi=300)
    ax.set_xlim(0, 10.7)
    ax.set_ylim(0, 6.7)
    ax.axis("off")

    _draw_box(ax, 0.2, 5.4, 2.55, 0.85, "Đầu vào: Truy vấn $q$\nDual Probe k_probe=5 → ($s_1$, $\\Delta s$)", fontsize=8.7, bold=True)
    _draw_diamond(ax, 4.35, 5.82, 2.35, 1.18, "$s_1 \\geq \\tau_{\\mathrm{high}}$\n(0,48)?", fontsize=8.8)
    _draw_diamond(ax, 7.75, 5.82, 2.35, 1.18, "$\\Delta s \\geq \\delta_{\\mathrm{margin}}$\n(0,02)?", fontsize=8.8)

    _draw_box(ax, 7.25, 3.85, 2.55, 0.92, "HIGH_CONFIDENCE (Tầng 1)\n→ RETRIEVE (EPISODIC)\nAdaptive-$k$ + sàn $K_{\\min}$", fontsize=8.5, bold=True)

    _draw_diamond(ax, 4.35, 3.9, 2.35, 1.18, "$s_1 \\leq \\tau_{\\mathrm{low}}$\n(0,44)?", fontsize=8.8)

    _draw_box(ax, 0.2, 3.45, 2.4, 0.9, "LOW_CONFIDENCE (Tầng 1)\nKiểm tra biến thể V1 / V2", fontsize=8.5)
    _draw_diamond(ax, 1.4, 2.0, 2.25, 1.12, "V2 & Khớp\nMacro-Intent?", fontsize=8.5)
    _draw_box(ax, 0.2, 0.35, 2.0, 0.82, "RETRIEVE (SEMANTIC)\ntop_k_sem = 2 (C6)", fontsize=8.3)
    _draw_box(ax, 2.55, 0.35, 2.15, 0.82, "SKIP (Target: NONE)\nV1 (C5/C9) & V2 không khớp", fontsize=8.2)

    _draw_box(ax, 4.45, 2.0, 3.05, 0.96, "Tầng 2 Trọng tài TA-ARE\n(AMBIGUOUS_FALLBACK hoặc\nMIRAGE_DOWNGRADE)\ngemini-3.5-flash-lite (T=0,0)", fontsize=8.4, bold=True)
    _draw_diamond(ax, 6.1, 0.76, 1.85, 0.95, "Phán quyết\n[YES]?", fontsize=8.5)
    _draw_box(ax, 7.8, 0.35, 2.45, 0.82, "RETRIEVE (EPISODIC)\nAdaptive-$k$ + sàn $K_{\\min}$", fontsize=8.5, bold=True)

    # Arrows
    _draw_arrow(ax, 2.75, 5.82, 3.17, 5.82)
    _draw_arrow(ax, 5.53, 5.82, 6.57, 5.82, label="Đúng", lx=6.05, ly=6.03)
    _draw_arrow(ax, 7.75, 5.23, 7.75, 4.77, label="Đúng", lx=8.15, ly=5.0)
    _draw_arrow(ax, 4.35, 5.23, 4.35, 4.49, label="Sai ($s_1 < 0,48$)", lx=3.55, ly=4.88)

    # Mirage downgrade arrow cleanly routed outside right edge of HIGH_CONFIDENCE (x=10.22)
    ax.plot([8.93, 10.22, 10.22, 7.5], [5.82, 5.82, 2.48, 2.48], color="#000000", lw=1.1, zorder=2)
    _draw_arrow(ax, 7.65, 2.48, 7.5, 2.48)
    ax.text(9.58, 5.99, "Sai (Mirage)", fontsize=8.2, ha="center")

    _draw_arrow(ax, 3.17, 3.9, 2.6, 3.9, label="Đúng", lx=2.88, ly=4.1)
    _draw_arrow(ax, 4.35, 3.31, 5.0, 2.96, label="Sai ($0,44 < s_1 < 0,48$)", lx=5.6, ly=3.24)
    _draw_arrow(ax, 1.4, 3.45, 1.4, 2.56)
    _draw_arrow(ax, 1.4, 1.44, 1.25, 1.17, label="Đúng", lx=0.98, ly=1.32)
    _draw_arrow(ax, 2.52, 2.0, 3.45, 1.17, label="Sai", lx=3.12, ly=1.68)

    _draw_arrow(ax, 6.1, 2.0, 6.1, 1.24)
    _draw_arrow(ax, 7.03, 0.76, 7.8, 0.76, label="YES", lx=7.42, ly=0.96)
    _draw_arrow(ax, 5.17, 0.76, 4.7, 0.76, label="NO", lx=4.95, ly=0.96)

    out = os.path.join(FIG_DIR, "fig_2_2_gating_flowchart.png")
    fig.savefig(out, dpi=300, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print(f"[OK] {out}")


def make_fig_4_1():
    d = json.load(open(os.path.join(DATA_DIR, "stage_c_c9_cut1_summary.json"), encoding="utf-8"))
    m = d["metrics_all_configs"]

    order = [
        ("C1_FULL_CONTEXT", "C1 (Full-Ctx)", "x", "#555555"),
        ("C2_ALWAYS_RETRIEVE_TOP_K", "C2 (Top-5)", "s", "#000000"),
        ("C3_ALWAYS_RETRIEVE_SCORE_CUTOFF", "C3 (α=0,85)", "^", "#333333"),
        ("C4_SINGLE_THRESHOLD", "C4 (θ=0,48)", "v", "#666666"),
        ("C5_PROPOSED_V1_STRICT", "C5 (V1, K=3)", "o", "#000000"),
        ("C6_PROPOSED_V2_MACRO", "C6 (V2, K=3)", "D", "#444444"),
        ("C9_PROPOSED_V3_KMIN6", "C9 (V3, K=6)", "*", "#000000"),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.4), dpi=300, gridspec_kw={"width_ratios": [1.35, 1.0]})

    # Left subplot: zoomed retrieval/gating zone (250-600 tokens)
    for key, label, mk, col in order[1:]:
        row = m[key]
        pt = row["avg_prompt_tokens"]
        tot = row["avg_prompt_plus_gating_tokens"]
        acc = row["bootstrap_acc_mean"]
        ms = 11 if mk == "*" else 7.5
        ax1.plot(pt, acc, marker=mk, markersize=ms, color=col, linestyle="none",
                 markerfacecolor=("#FFFFFF" if mk in ("D", "v") else col), markeredgecolor="#000000", markeredgewidth=1.0, zorder=4)
        if tot > pt + 1.0:
            ax1.plot([pt, tot], [acc, acc], linestyle=":", color="#666666", lw=1.1, zorder=3)
            ax1.plot(tot, acc, marker=mk, markersize=ms * 0.85, color="#777777", linestyle="none",
                     markerfacecolor="#FFFFFF", markeredgecolor="#555555", markeredgewidth=1.0, zorder=4)

    # Pareto frontier line (Prompt Tokens): C5 -> C3 -> C2 -> C9
    pareto_pts = [
        (m["C5_PROPOSED_V1_STRICT"]["avg_prompt_tokens"], m["C5_PROPOSED_V1_STRICT"]["bootstrap_acc_mean"]),
        (m["C3_ALWAYS_RETRIEVE_SCORE_CUTOFF"]["avg_prompt_tokens"], m["C3_ALWAYS_RETRIEVE_SCORE_CUTOFF"]["bootstrap_acc_mean"]),
        (m["C2_ALWAYS_RETRIEVE_TOP_K"]["avg_prompt_tokens"], m["C2_ALWAYS_RETRIEVE_TOP_K"]["bootstrap_acc_mean"]),
        (m["C9_PROPOSED_V3_KMIN6"]["avg_prompt_tokens"], m["C9_PROPOSED_V3_KMIN6"]["bootstrap_acc_mean"]),
    ]
    ax1.plot([p[0] for p in pareto_pts], [p[1] for p in pareto_pts], linestyle="--", color="#000000", lw=1.2, label="Đường biên Pareto (Prompt Tok)", zorder=2)

    # Annotations carefully offset to avoid overlap
    offsets1 = {
        "C5_PROPOSED_V1_STRICT": (-2, -1.05, "C5 (295,5 / 336,2)\n36,64%"),
        "C6_PROPOSED_V2_MACRO": (-12, 0.55, "C6 (36,71%)"),
        "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF": (-32, 0.65, "C3 (378,2; 38,79%)"),
        "C4_SINGLE_THRESHOLD": (10, -0.75, "C4 (383,8; 38,36%) — bị dominate"),
        "C2_ALWAYS_RETRIEVE_TOP_K": (-68, 0.52, "C2 (476,4; 40,43%)"),
        "C9_PROPOSED_V3_KMIN6": (-12, 0.58, "C9 (506,5 / 547,1)\n41,43%"),
    }
    for key, (dx, dy, txt) in offsets1.items():
        ax1.text(m[key]["avg_prompt_tokens"] + dx, m[key]["bootstrap_acc_mean"] + dy, txt, fontsize=8.2, color="#000000")

    ax1.set_xlim(270, 595)
    ax1.set_ylim(34.5, 43.2)
    ax1.set_xlabel("Tokens trung bình mỗi lượt (Prompt / Tổng P+G)", fontsize=9.5, fontweight="bold")
    ax1.set_ylabel("Bootstrap QA Accuracy (%)", fontsize=9.5, fontweight="bold")
    ax1.set_title("(a) Vùng Retrieval & Gating (Prompt vs P+G)", fontsize=10, fontweight="bold")
    ax1.grid(True, linestyle="--", linewidth=0.5, color="#D0D0D0")
    ax1.legend(loc="lower right", fontsize=8, frameon=True, edgecolor="#888888")

    # Right subplot: full scale including C1
    for key, label, mk, col in order:
        row = m[key]
        pt = row["avg_prompt_tokens"]
        acc = row["bootstrap_acc_mean"]
        ms = 10 if mk == "*" else 6.5
        ax2.plot(pt, acc, marker=mk, markersize=ms, color=col, linestyle="none",
                 markerfacecolor=("#FFFFFF" if mk in ("D", "v") else col), markeredgecolor="#000000", markeredgewidth=1.0, zorder=4)
    ax2.text(m["C1_FULL_CONTEXT"]["avg_prompt_tokens"] - 950, m["C1_FULL_CONTEXT"]["bootstrap_acc_mean"] + 0.9,
             "C1 Full-Context\n(3.836,2 tok; 30,51%)", fontsize=8.2, color="#000000")
    ax2.text(680, 39.8, "Nhóm Retrieval &\nGating (295–547 tok)", fontsize=8.2, color="#000000")
    ax2.add_patch(patches.Rectangle((220, 35.0), 420, 7.6, fill=False, linestyle="--", edgecolor="#555555", lw=0.9))

    ax2.set_xlim(0, 4250)
    ax2.set_ylim(28.5, 43.5)
    ax2.set_xlabel("Prompt Tokens trung bình mỗi lượt", fontsize=9.5, fontweight="bold")
    ax2.set_title("(b) Đối chiếu toàn dải với C1 Full-Context", fontsize=10, fontweight="bold")
    ax2.grid(True, linestyle="--", linewidth=0.5, color="#D0D0D0")

    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig_4_1_pareto_cut1.png")
    fig.savefig(out, dpi=300, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print(f"[OK] {out}")


def make_fig_4_2():
    b1 = json.load(open(os.path.join(DATA_DIR, "b1_pool_depth_sweep_summary.json"), encoding="utf-8"))["runs"]
    old_dev = json.load(open(os.path.join(DATA_DIR, "dev_kmin_sweep_summary.json"), encoding="utf-8"))
    b15 = json.load(open(os.path.join(DATA_DIR, "b1_5_kmin_floor_sweep_summary.json"), encoding="utf-8"))["runs"]
    b2 = json.load(open(os.path.join(DATA_DIR, "b2_cumulative_threshold_summary.json"), encoding="utf-8"))["runs"]

    # Collect B1.5 series (K=1 from B1 N=20, K=3 & 5 from dev_kmin_sweep, K=6..10 from B1.5)
    b15_pts = [
        ("K=1", b1["C5_N20_Kmin1"]["avg_tokens_prompt_generator"], b1["C5_N20_Kmin1"]["overall_accuracy_pct"], b1["C5_N20_Kmin1"]["category_accuracy"]["cat_5"]["accuracy_pct"]),
        ("K=3", old_dev["K_min_3"]["avg_prompt_tokens"], old_dev["K_min_3"]["overall_accuracy_pct"], old_dev["K_min_3"]["category_accuracy"]["cat_5"]["accuracy_pct"]),
        ("K=5", old_dev["K_min_5"]["avg_prompt_tokens"], old_dev["K_min_5"]["overall_accuracy_pct"], old_dev["K_min_5"]["category_accuracy"]["cat_5"]["accuracy_pct"]),
    ]
    for k in [6, 7, 8, 9, 10]:
        r = b15[f"C5_N20_Kmin{k}"]
        b15_pts.append((f"K={k}", r["avg_tokens_prompt_generator"], r["overall_accuracy_pct"], r["category_accuracy"]["cat_5"]["accuracy_pct"]))

    b2_pts = []
    for tag, lbl in [("Th30", "0.3"), ("Th35", "0.35"), ("Th50", "0.5"), ("Th60", "0.6"), ("Th70", "0.7"), ("Th80", "0.8"), ("Th90", "0.9")]:
        r = b2[f"C5_N20_{tag}"]
        b2_pts.append((lbl, r["avg_tokens_prompt_generator"], r["overall_accuracy_pct"], r["category_accuracy"]["cat_5"]["accuracy_pct"]))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.3), dpi=300)

    # Left: Overall Acc
    ax1.plot([p[1] for p in b15_pts], [p[2] for p in b15_pts], color="#000000", lw=1.4, marker="o", markersize=5.5, label="B1.5: Adaptive-$k$ + $K_{\\min}$ Floor")
    ax1.plot([p[1] for p in b2_pts], [p[2] for p in b2_pts], color="#555555", lw=1.3, linestyle="--", marker="^", markersize=5.5, markerfacecolor="#FFFFFF", markeredgecolor="#333333", label="B2: Cumulative Threshold (TIGRAG)")

    for lbl, x, y, _ in b15_pts:
        if lbl == "K=1":
            ax1.text(x + 8, y - 1.35, "$K=1$", fontsize=8, color="#000000")
        elif lbl in ("K=3", "K=5"):
            ax1.text(x - 42, y + 0.45, f"${lbl}$", fontsize=8, color="#000000")
        elif lbl == "K=6":
            ax1.annotate(
                "$K=6$", xy=(x, y), xytext=(x + 20, y + 1.15),
                fontsize=8, color="#000000", ha="center",
                arrowprops=dict(arrowstyle="-", color="#444444", lw=0.7),
            )
        elif lbl == "K=7":
            ax1.text(x + 10, y - 1.3, "$K=7$", fontsize=8, color="#000000")
        elif lbl == "K=9":
            ax1.text(x - 50, y + 0.5, "$K=9$", fontsize=8, color="#000000")
        elif lbl == "K=10":
            ax1.annotate(
                "$K=10$", xy=(x, y), xytext=(x + 50, y + 1.35),
                fontsize=8, color="#000000", ha="center",
                arrowprops=dict(arrowstyle="-", color="#444444", lw=0.7),
            )
    for lbl, x, y, _ in b2_pts:
        if lbl == "0.3":
            ax1.text(x - 68, y + 0.65, "$\\mathrm{th}_\\rho=0,3$", fontsize=7.8, color="#444444")
        elif lbl == "0.5":
            ax1.annotate(
                "$\\mathrm{th}_\\rho=0,5$", xy=(x, y), xytext=(x - 70, y + 1.35),
                fontsize=7.8, color="#444444", ha="center",
                arrowprops=dict(arrowstyle="-", color="#666666", lw=0.7),
            )
        elif lbl in ("0.8", "0.9"):
            ax1.text(x - 22, y - 1.4, f"$\\mathrm{{th}}_\\rho={lbl.replace('.', ',')}$", fontsize=7.8, color="#444444")

    ax1.set_xlim(200, 1210)
    ax1.set_ylim(29, 48.0)
    ax1.set_xlabel("Prompt Tokens trung bình (Dev, N = 182)", fontsize=9.5, fontweight="bold")
    ax1.set_ylabel("QA Accuracy tổng (%)", fontsize=9.5, fontweight="bold")
    ax1.set_title("(a) QA Accuracy tổng theo chi phí Token", fontsize=10, fontweight="bold")
    ax1.grid(True, linestyle="--", linewidth=0.5, color="#D0D0D0")
    ax1.legend(loc="lower right", fontsize=8, frameon=True, edgecolor="#888888")

    # Right: Cat 5 Adversarial degradation
    ax2.plot([p[1] for p in b15_pts], [p[3] for p in b15_pts], color="#000000", lw=1.4, marker="o", markersize=5.5, label="B1.5: Adaptive-$k$ + $K_{\\min}$ Floor")
    ax2.plot([p[1] for p in b2_pts], [p[3] for p in b2_pts], color="#555555", lw=1.3, linestyle="--", marker="^", markersize=5.5, markerfacecolor="#FFFFFF", markeredgecolor="#333333", label="B2: Cumulative Threshold")

    ax2.text(285, 86.2, "$K=3,5$ (85,71%)", fontsize=8, color="#000000")
    ax2.text(615, 84.0, "$K=9$ (83,33%)", fontsize=8, color="#000000")
    ax2.text(945, 72.1, "$\\mathrm{th}_\\rho=0,8..0,9$ (73,81%)", fontsize=8, color="#444444")
    ax2.set_xlim(200, 1210)
    ax2.set_ylim(71, 88.5)
    ax2.set_xlabel("Prompt Tokens trung bình (Dev, N = 182)", fontsize=9.5, fontweight="bold")
    ax2.set_ylabel("Accuracy Cat 5 Adversarial (%)", fontsize=9.5, fontweight="bold")
    ax2.set_title("(b) Thoái hóa Cat 5 khi ngữ cảnh tăng", fontsize=10, fontweight="bold")
    ax2.grid(True, linestyle="--", linewidth=0.5, color="#D0D0D0")
    ax2.legend(loc="upper right", fontsize=8, frameon=True, edgecolor="#888888")

    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig_4_2_dev_b15_vs_b2.png")
    fig.savefig(out, dpi=300, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print(f"[OK] {out}")


def make_fig_4_3():
    d = json.load(open(os.path.join(DATA_DIR, "stage_c_c9_cut1_summary.json"), encoding="utf-8"))
    cb = d["category_breakdowns"]

    cats = [
        ("locomo_cat_1", "Cat 1\nMulti-hop"),
        ("locomo_cat_2", "Cat 2\nTemporal"),
        ("locomo_cat_3", "Cat 3\nOpen-dom."),
        ("locomo_cat_4", "Cat 4\nSingle-hop"),
        ("locomo_cat_5", "Cat 5\nAdversarial"),
        ("longmemeval_all", "LongMemEval\n(100 câu)"),
    ]
    cfgs = [
        ("C2_ALWAYS_RETRIEVE_TOP_K", "C2 (Top-5)", "#FFFFFF", "///"),
        ("C5_PROPOSED_V1_STRICT", "C5 (V1, $K_{\\min}=3$)", "#CCCCCC", ""),
        ("C9_PROPOSED_V3_KMIN6", "C9 (V3, $K_{\\min}=6$)", "#777777", "..."),
    ]

    x = np.arange(len(cats))
    width = 0.26

    fig, ax = plt.subplots(figsize=(10.5, 4.6), dpi=300)
    for idx, (cfg_key, label, fc, hatch) in enumerate(cfgs):
        vals = [cb[cfg_key][ck]["accuracy_pct"] for ck, _ in cats]
        bars = ax.bar(x + (idx - 1) * width, vals, width, label=label, facecolor=fc, edgecolor="#000000", linewidth=0.9, hatch=hatch, zorder=3)
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width() / 2, v + 1.1, f"{v:.1f}", ha="center", va="bottom", fontsize=7.5, color="#000000")

    ax.set_xticks(x)
    ax.set_xticklabels([lbl for _, lbl in cats], fontsize=9)
    ax.set_ylim(0, 98)
    ax.set_ylabel("QA Accuracy trên tập mẫu (%)", fontsize=9.5, fontweight="bold")
    ax.set_title("Phân rã QA Accuracy theo nhóm câu hỏi trên Lát cắt 1 (C2 vs C5 vs C9)", fontsize=10.5, fontweight="bold")
    ax.grid(axis="y", linestyle="--", linewidth=0.5, color="#D0D0D0", zorder=1)
    ax.legend(loc="upper left", fontsize=8.8, frameon=True, edgecolor="#888888")

    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig_4_3_category_breakdown.png")
    fig.savefig(out, dpi=300, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print(f"[OK] {out}")


def main():
    make_fig_2_1()
    make_fig_2_2()
    make_fig_4_1()
    make_fig_4_2()
    make_fig_4_3()


if __name__ == "__main__":
    main()
