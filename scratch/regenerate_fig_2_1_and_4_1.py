"""
Script: scratch/regenerate_fig_2_1_and_4_1.py
Vẽ lại Hình 2.1 (Sơ đồ Kiến trúc V3 với mũi tên 2 chiều rõ ràng, không cắt chữ,
cập nhật Adaptive-k Single-Pass) và Hình 4.1 (Đường biên Pareto Cut 1 cập nhật
số liệu C5/C6 Single-Pass mới từ data/stage_c_cut1_single_pass_summary.json).
"""

import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch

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


def _draw_box(ax, x, y, w, h, text, fontsize=9.2, bold=False, lw=1.2, ls="-", fill="#FFFFFF"):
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


def _draw_arrow(ax, x1, y1, x2, y2, ls="-", lw=1.15):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>", color="#000000", lw=lw, ls=ls, shrinkA=0, shrinkB=0),
        zorder=2
    )


def _draw_label(ax, x, y, text, fontsize=8.2, bold=False):
    ax.text(
        x, y, text, ha="center", va="center", fontsize=fontsize,
        fontweight=("bold" if bold else "normal"), color="#000000",
        bbox=dict(boxstyle="square,pad=0.16", facecolor="#FFFFFF", edgecolor="none"),
        zorder=6
    )


def make_fig_2_1():
    fig, ax = plt.subplots(figsize=(11.2, 6.8), dpi=300)
    ax.set_xlim(0, 11.2)
    ax.set_ylim(0, 6.8)
    ax.axis("off")

    # Outer Write-Path group
    wp = patches.Rectangle((0.2, 4.45), 10.8, 2.15, linewidth=1.0, linestyle="--", edgecolor="#555555", facecolor="#FFFFFF", zorder=1)
    ax.add_patch(wp)
    ax.text(0.4, 6.38, "ĐƯỜNG GHI (Write-Path — Khóa cứng khi eval_mode = True)", fontsize=10, fontweight="bold", color="#000000")

    _draw_box(ax, 0.45, 4.82, 2.05, 1.2, "Lượt hội thoại mới\n(User / Assistant)", fontsize=9.3, bold=True)
    _draw_box(ax, 3.05, 4.82, 2.85, 1.2, "Episodic Store\n(all-MiniLM-L6-v2, 384d)\nChromaDB HNSW Cosine", fontsize=9.0)
    _draw_box(ax, 6.5, 4.82, 1.55, 1.2, "Gom lô\nbatch = 10\nSoS = 4", fontsize=9.0)
    _draw_box(ax, 8.65, 4.82, 2.1, 1.2, "Semantic Store\n(SemanticGist)\nAge Decay $\\lambda=0,05$", fontsize=9.0)

    _draw_arrow(ax, 2.5, 5.42, 3.05, 5.42)
    _draw_arrow(ax, 5.9, 5.42, 6.5, 5.42)
    _draw_arrow(ax, 8.05, 5.42, 8.65, 5.42)

    # Outer Read-Path group
    rp = patches.Rectangle((0.2, 0.15), 10.8, 3.75, linewidth=1.0, linestyle="--", edgecolor="#555555", facecolor="#FFFFFF", zorder=1)
    ax.add_patch(rp)
    ax.text(0.4, 3.68, "ĐƯỜNG ĐỌC (Read-Path)", fontsize=10, fontweight="bold", color="#000000")

    # Top row of Read-Path
    _draw_box(ax, 0.45, 2.25, 1.55, 1.05, "Truy vấn\nhiện tại ($q$)", fontsize=9.3, bold=True)
    _draw_box(ax, 2.45, 2.25, 2.25, 1.05, "B1: Dual Probe\nk_probe = 5 (0 tok)\nTrích $s_1$ và $\\Delta s = s_1 - s_5$", fontsize=8.8)
    _draw_box(ax, 5.2, 2.25, 2.45, 1.05, "B2: Phân định 3 miền\n$\\tau_{\\mathrm{low}}=0,44$; $\\tau_{\\mathrm{high}}=0,48$\n$\\delta_{\\mathrm{margin}}=0,02$ (Mirage)", fontsize=8.7)
    _draw_box(ax, 8.35, 2.25, 2.4, 1.05, "B3: Tầng 2 TA-ARE\ngemini-3.5-flash-lite\n4-shot No-Doc (YES/NO)", fontsize=8.7)

    # Bottom row of Read-Path (wide vertical gap 2.25 -> 1.55 so labels NEVER collide)
    _draw_box(ax, 2.35, 0.62, 2.45, 0.96, "Vùng thấp ($s_1 \\leq 0,44$)\nV1: Strict SKIP (C5/C9)\nV2: Macro-Intent (C6)", fontsize=8.5)
    _draw_box(ax, 5.25, 0.62, 2.65, 0.96, "B4: Hậu truy xuất\nAdaptive-$k$ (Single-Pass) + sàn $K_{\\min}$\n(C5/C6: $K_{\\min}=3$; C9: $K_{\\min}=6, N=20$)", fontsize=8.2)
    _draw_box(ax, 8.45, 0.62, 2.3, 0.96, "Sinh câu trả lời & Ghi log\nPrompt $\\leq$ 3.500 tok\ngemma2:9b $\\rightarrow$ JSONL", fontsize=8.6, bold=True)

    # Bidirectional SOLID arrows between B1: Dual Probe and Episodic Store (2 parallel solid arrows)
    # Upward arrow: Truy vấn q (x = 3.45)
    _draw_arrow(ax, 3.45, 3.30, 3.45, 4.82, ls="-", lw=1.15)
    _draw_label(ax, 2.86, 4.18, "Truy vấn $q$", fontsize=8.0)
    # Downward arrow: Top-5 (s1, Δs) (x = 4.25) — SOLID line
    _draw_arrow(ax, 4.25, 4.82, 4.25, 3.30, ls="-", lw=1.15)
    _draw_label(ax, 5.05, 4.18, "Top-5 ($s_1, \\Delta s$)", fontsize=8.0)

    # Semantic Store -> Vùng thấp (V2: Macro-Intent C6): clean orthogonal route through corridor y=4.18 -> right edge x=10.90 -> bottom corridor y=0.22 -> Vùng thấp
    # Even cleaner: route right from bottom of Semantic Store (x=9.7) -> y=4.18 -> down x=10.92 -> y=0.22 -> x=2.85 -> up to Vùng thấp (y=0.62)
    # Wait: let's route Semantic Store (x=9.7, y=4.82) -> down to y=4.18 -> left to x=7.85 -> wait, crosses? No!
    # Best zero-crossing route: Semantic Store bottom (x=9.70, y=4.82) -> down to y=4.18 -> left to x=1.22 (between Write-Path and Read-Path!) -> down to y=1.10 -> right into Vùng thấp left edge (x=2.35, y=1.10)!
    # Check crossings on x=1.22: Truy vấn hiện tại (q) is at x=0.45..2.00, y=2.25..3.30! So route at x=0.30? Or x=2.18 (right between Truy vấn [x=2.00] and B1 [x=2.45])!
    # Let's check x=2.18: Truy vấn ends at 2.00, B1 starts at 2.45, Vùng thấp starts at 2.35!
    # At y=2.77 there's the short arrow (2.00 -> 2.45). To avoid ANY crossing at all, route along right side:
    # Semantic Store bottom (x=10.45, y=4.82) -> down outside right of B3 & Sinh (x=10.90) -> bottom corridor y=0.24 -> left to x=2.85 -> up to Vùng thấp (y=0.62)!
    # Wait: let's put V1 SKIP at y=0.42 and Semantic C6 at y=0.22 so ZERO lines cross anywhere!
    ax.plot([10.35, 10.35, 10.90, 10.90, 2.85, 2.85], [4.82, 4.18, 4.18, 0.20, 0.20, 0.62], color="#000000", lw=1.15, ls="-", zorder=2)
    _draw_arrow(ax, 2.85, 0.45, 2.85, 0.62, ls="-", lw=1.15)
    _draw_label(ax, 9.65, 4.18, "Top-2 Gists (C6)", fontsize=8.0)

    # Horizontal arrows in top row
    _draw_arrow(ax, 2.0, 2.77, 2.45, 2.77)
    _draw_arrow(ax, 4.7, 2.77, 5.2, 2.77)
    _draw_arrow(ax, 7.65, 2.77, 8.35, 2.77)
    _draw_label(ax, 8.0, 3.06, "Mơ hồ /\nMirage", fontsize=7.6)

    # B2 -> Vùng thấp (orthogonal step so label sits cleanly on white space)
    ax.plot([5.65, 5.65, 3.58, 3.58], [2.25, 1.92, 1.92, 1.58], color="#000000", lw=1.15, zorder=2)
    _draw_arrow(ax, 3.58, 1.72, 3.58, 1.58)
    _draw_label(ax, 4.55, 1.92, "Điểm thấp", fontsize=8.0)

    # B2 -> B4 (Tin cậy cao, vertical at x=6.42)
    _draw_arrow(ax, 6.42, 2.25, 6.42, 1.58)
    _draw_label(ax, 6.42, 1.92, "Tin cậy cao", fontsize=8.0)

    # B3 -> B4 (YES, orthogonal step to x=7.45)
    ax.plot([8.85, 8.85, 7.45, 7.45], [2.25, 1.92, 1.92, 1.58], color="#000000", lw=1.15, zorder=2)
    _draw_arrow(ax, 7.45, 1.72, 7.45, 1.58)
    _draw_label(ax, 8.15, 1.92, "YES", fontsize=8.0, bold=True)

    # B3 -> Sinh & Log (NO SKIP, vertical at x=9.85)
    _draw_arrow(ax, 9.85, 2.25, 9.85, 1.58)
    _draw_label(ax, 9.85, 1.92, "NO (SKIP)", fontsize=8.0, bold=True)

    # B4 -> Sinh & Log
    _draw_arrow(ax, 7.9, 1.10, 8.45, 1.10)

    # Vùng thấp -> Sinh & Log (V1 SKIP dashed orthogonal at y=0.40, cleanly above Semantic C6 line at y=0.20)
    ax.plot([4.05, 4.05, 9.25, 9.25], [0.62, 0.40, 0.40, 0.62], color="#000000", lw=1.1, ls="--", zorder=2)
    _draw_arrow(ax, 9.25, 0.48, 9.25, 0.62, ls="--")
    _draw_label(ax, 6.65, 0.40, "V1 SKIP (0 đoạn ngữ cảnh)", fontsize=7.8)

    out = os.path.join(FIG_DIR, "fig_2_1_architecture_v3.png")
    fig.savefig(out, dpi=300, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print(f"[OK] {out}")


def make_fig_4_1():
    d_sp = json.load(open(os.path.join(DATA_DIR, "stage_c_cut1_single_pass_summary.json"), encoding="utf-8"))
    d_c9 = json.load(open(os.path.join(DATA_DIR, "stage_c_c9_cut1_summary.json"), encoding="utf-8"))
    m_c9 = d_c9["metrics_all_configs"]
    m_sp = d_sp["metrics"]

    # Official Cut 1 table values (Single-Pass C5/C6 + verified C1..C4, C9)
    pts = {
        "C1": (3836.2, 3836.2, 30.51, "x", "#555555"),
        "C2": (476.4, 476.4, 40.43, "s", "#000000"),
        "C3": (378.2, 378.2, 38.79, "^", "#333333"),
        "C4": (383.8, 383.8, 38.36, "v", "#666666"),
        "C5": (m_sp["C5_SINGLE_PASS"]["avg_prompt_tokens"], m_sp["C5_SINGLE_PASS"]["avg_total_tokens"], m_sp["C5_SINGLE_PASS"]["bootstrap_mean"], "o", "#000000"),
        "C6": (m_sp["C6_SINGLE_PASS"]["avg_prompt_tokens"], m_sp["C6_SINGLE_PASS"]["avg_total_tokens"], m_sp["C6_SINGLE_PASS"]["bootstrap_mean"], "D", "#444444"),
        "C9": (m_c9["C9_PROPOSED_V3_KMIN6"]["avg_prompt_tokens"], m_c9["C9_PROPOSED_V3_KMIN6"]["avg_prompt_plus_gating_tokens"], m_c9["C9_PROPOSED_V3_KMIN6"]["bootstrap_acc_mean"], "*", "#000000"),
    }

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.5), dpi=300, gridspec_kw={"width_ratios": [1.35, 1.0]})

    # Left subplot: retrieval & gating zoom
    for k in ["C2", "C3", "C4", "C5", "C6", "C9"]:
        pt, tot, acc, mk, col = pts[k]
        ms = 11 if mk == "*" else 7.5
        ax1.plot(pt, acc, marker=mk, markersize=ms, color=col, linestyle="none",
                 markerfacecolor=("#FFFFFF" if mk in ("D", "v") else col), markeredgecolor="#000000", markeredgewidth=1.0, zorder=4)
        if tot > pt + 1.0:
            ax1.plot([pt, tot], [acc, acc], linestyle=":", color="#666666", lw=1.1, zorder=3)
            ax1.plot(tot, acc, marker=mk, markersize=ms * 0.85, color="#777777", linestyle="none",
                     markerfacecolor="#FFFFFF", markeredgecolor="#555555", markeredgewidth=1.0, zorder=4)

    # Pareto frontier (Prompt Tokens): C5/C6 -> C3 -> C2 -> C9
    pf = [pts["C5"], pts["C3"], pts["C2"], pts["C9"]]
    ax1.plot([p[0] for p in pf], [p[2] for p in pf], linestyle="--", color="#000000", lw=1.2, label="Đường biên Pareto (Prompt Tok)", zorder=2)

    ann = {
        "C5": (-10, -1.15, f"C5 SP (301,8 / 342,4)\n36,94%"),
        "C6": (-12, 0.55, f"C6 SP (37,00%)"),
        "C3": (-32, 0.65, "C3 (378,2; 38,79%)"),
        "C4": (10, -0.78, "C4 (383,8; 38,36%) — bị dominate"),
        "C2": (-68, 0.52, "C2 (476,4; 40,43%)"),
        "C9": (-12, 0.58, "C9 (506,5 / 547,1)\n41,43%"),
    }
    for k, (dx, dy, txt) in ann.items():
        pt, _, acc, _, _ = pts[k]
        ax1.text(pt + dx, acc + dy, txt, fontsize=8.2, color="#000000")

    ax1.set_xlim(270, 600)
    ax1.set_ylim(34.8, 43.2)
    ax1.set_xlabel("Tokens trung bình mỗi lượt (Prompt / Tổng P+G)", fontsize=9.5, fontweight="bold")
    ax1.set_ylabel("Bootstrap QA Accuracy (%)", fontsize=9.5, fontweight="bold")
    ax1.set_title("(a) Vùng Retrieval & Gating (Single-Pass, Prompt vs P+G)", fontsize=9.8, fontweight="bold")
    ax1.grid(True, linestyle="--", linewidth=0.5, color="#D0D0D0")
    ax1.legend(loc="lower right", fontsize=8, frameon=True, edgecolor="#888888")

    # Right subplot: full scale including C1
    for k in ["C1", "C2", "C3", "C4", "C5", "C6", "C9"]:
        pt, _, acc, mk, col = pts[k]
        ms = 10 if mk == "*" else 6.5
        ax2.plot(pt, acc, marker=mk, markersize=ms, color=col, linestyle="none",
                 markerfacecolor=("#FFFFFF" if mk in ("D", "v") else col), markeredgecolor="#000000", markeredgewidth=1.0, zorder=4)
    ax2.text(pts["C1"][0] - 950, pts["C1"][2] + 0.9, "C1 Full-Context\n(3.836,2 tok; 30,51%)", fontsize=8.2, color="#000000")
    ax2.text(680, 39.8, "Nhóm Retrieval &\nGating (302–547 tok)", fontsize=8.2, color="#000000")
    ax2.add_patch(patches.Rectangle((220, 35.3), 420, 7.3, fill=False, linestyle="--", edgecolor="#555555", lw=0.9))

    ax2.set_xlim(0, 4250)
    ax2.set_ylim(28.5, 43.5)
    ax2.set_xlabel("Prompt Tokens trung bình mỗi lượt", fontsize=9.5, fontweight="bold")
    ax2.set_title("(b) Đối chiếu toàn dải với C1 Full-Context", fontsize=9.8, fontweight="bold")
    ax2.grid(True, linestyle="--", linewidth=0.5, color="#D0D0D0")

    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig_4_1_pareto_cut1.png")
    fig.savefig(out, dpi=300, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print(f"[OK] {out}")


if __name__ == "__main__":
    make_fig_2_1()
    make_fig_4_1()
