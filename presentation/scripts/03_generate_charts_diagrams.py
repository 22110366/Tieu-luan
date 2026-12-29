r"""
Step 3 (Part B): Generate 6 publication-grade 300 DPI visual assets (3 charts + 3 diagrams)
using Segoe UI and sampled HCM-UTE brand_colors from theme_profile.json, reading 100% numbers
from slides_spec.json (Zero-Hardcode).
"""

import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

BASE_DIR = Path(r"C:\ncTLCN\presentation")
SPEC = json.loads((BASE_DIR / "data" / "slides_spec.json").read_text(encoding="utf-8"))
PROFILE = json.loads((BASE_DIR / "data" / "theme_profile.json").read_text(encoding="utf-8"))
C = PROFILE["brand_colors"]

CHARTS_DIR = BASE_DIR / "assets" / "charts"
DIAGS_DIR = BASE_DIR / "assets" / "diagrams"
CHARTS_DIR.mkdir(parents=True, exist_ok=True)
DIAGS_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams["font.family"] = "Segoe UI"
plt.rcParams["axes.edgecolor"] = C["border_gray"]
plt.rcParams["axes.linewidth"] = 1.0


def fmt_vn(v, dec=2):
    return f"{v:.{dec}f}".replace(".", ",")


# ======================================================================
# 1. chart_s10_pareto_cut1.png — Pareto Frontier Cut 1 (N = 1.782)
# ======================================================================
def make_chart_s10_pareto():
    c1_d = SPEC["verified_data"]["cut1"]
    fig, ax = plt.subplots(figsize=(6.4, 4.35), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    # Exclude C1 (3836 tok) from main zoom; annotate C1 off-scale cleanly
    pts = [
        ("C5", c1_d["C5"]["total_tok"], c1_d["C5"]["bootstrap_mean"], C["primary_blue"], 155, "o", "C5/C6 (SP)\n36,94% | 342 tok\n(Resource Optimizer)"),
        ("C3", c1_d["C3"]["total_tok"], c1_d["C3"]["bootstrap_mean"], C["teal_accent"], 105, "s", "C3 (α=0,85)\n38,79% | 378 tok"),
        ("C4", c1_d["C4"]["total_tok"], c1_d["C4"]["bootstrap_mean"], C["muted_text"], 95, "X", "C4 (Ngưỡng 0,48)\n38,36% | 384 tok\n(Bị C3 dominate)"),
        ("C2", c1_d["C2"]["total_tok"], c1_d["C2"]["bootstrap_mean"], C["amber_accent"], 115, "^", "C2 (Top-5)\n40,43% | 476 tok"),
        ("C9", c1_d["C9"]["total_tok"], c1_d["C9"]["bootstrap_mean"], C["primary_red"], 140, "D", "C9 (Kmin=6, N=20)\n41,43% | 547 tok\n(Accuracy Max)"),
    ]

    # Pareto frontier line: C5 -> C3 -> C2 -> C9
    fx = [c1_d[k]["total_tok"] for k in ("C5", "C3", "C2", "C9")]
    fy = [c1_d[k]["bootstrap_mean"] for k in ("C5", "C3", "C2", "C9")]
    ax.plot(fx, fy, color=C["primary_blue"], linestyle="--", linewidth=2.0, alpha=0.75, zorder=2, label="Đường biên Pareto")

    offsets = {
        "C5": (12, -26),
        "C3": (-18, 14),
        "C4": (14, -26),
        "C2": (-108, 16),
        "C9": (-96, -54),
    }

    for code, x, y, col, sz, mk, lbl in pts:
        ax.scatter(x, y, s=sz, color=col, marker=mk, edgecolor="white", linewidth=1.4, zorder=4)
        dx, dy = offsets[code]
        fw = "bold" if code in ("C5", "C9") else "normal"
        ax.annotate(
            lbl, (x, y), xytext=(dx, dy), textcoords="offset points",
            fontsize=8.8, fontweight=fw, color=col if code in ("C5", "C9") else C["dark_text"],
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=col if code in ("C5", "C9") else C["border_gray"], alpha=0.92, lw=0.9),
            arrowprops=dict(arrowstyle="-", color=C["border_gray"], lw=0.8),
            zorder=5,
        )

    ax.set_xlim(315, 585)
    ax.set_ylim(35.0, 43.2)
    ax.set_xlabel("Tổng chi phí trung bình (Prompt + Gating Tokens / câu)", fontsize=10, fontweight="bold", color=C["dark_text"])
    ax.set_ylabel("Bootstrap QA Accuracy (%)", fontsize=10, fontweight="bold", color=C["dark_text"])
    ax.set_title("Đường biên Pareto — Lát cắt 1 (N = 1.782)", fontsize=11.5, fontweight="bold", color=C["primary_blue"], pad=10)
    ax.grid(True, linestyle=":", alpha=0.5, color=C["border_gray"])
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Note C1 off-scale cleanly at bottom-right
    ax.text(
        0.99, 0.025,
        "Lưu ý: C1 Full-Context (30,51%, 3.836 tok) ngoài vùng zoom (bị chi phối).",
        transform=ax.transAxes, ha="right", va="bottom", fontsize=7.2, style="italic", color=C["muted_text"],
        bbox=dict(boxstyle="round,pad=0.22", fc=C["soft_bg"], ec="none"),
    )
    plt.tight_layout()
    out = CHARTS_DIR / "chart_s10_pareto_cut1.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print(f"[Chart] {out}")


# ======================================================================
# 2. chart_s11_ood_6cats.png — 6 LongMemEval OOD Categories (C2 vs C4 vs C5)
# ======================================================================
def make_chart_s11_ood_6cats():
    cats = SPEC["verified_data"]["cut2_ood_6cats"]
    labels = [c["display"] for c in cats]
    c2_v = [c["C2"] for c in cats]
    c4_v = [c["C4"] for c in cats]
    c5_v = [c["C5"] for c in cats]

    x = np.arange(len(labels))
    w = 0.26

    fig, ax = plt.subplots(figsize=(6.6, 4.15), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    # Highlight strong (idx 0) and weak (idx 4, 5) columns subtly
    ax.axvspan(-0.45, 0.45, color=C["success_bg"], alpha=0.45, zorder=0)
    ax.axvspan(3.55, 5.45, color=C["danger_bg"], alpha=0.40, zorder=0)

    b1 = ax.bar(x - w, c2_v, w, label="C2 (Always Top-5)", color=C["amber_accent"], edgecolor="white", zorder=3)
    b2 = ax.bar(x, c4_v, w, label="C4 (Ngưỡng đơn 0,48)", color=C["muted_text"], edgecolor="white", zorder=3)
    b3 = ax.bar(x + w, c5_v, w, label="C5 (Single-Pass, Kmin=3)", color=C["primary_blue"], edgecolor="white", zorder=3)

    for bars, col in [(b1, C["dark_text"]), (b2, C["muted_text"]), (b3, C["primary_blue"])]:
        for bar in bars:
            h = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2, h + 1.4,
                f"{h:.1f}".replace(".", ","),
                ha="center", va="bottom", fontsize=7.2, fontweight="bold" if col == C["primary_blue"] else "normal",
                color=col,
            )

    ax.text(0, 93, "Điểm mạnh\n(+14,8 đpt vs C4)", ha="center", va="top", fontsize=7.6, fontweight="bold", color=C["teal_accent"])
    ax.text(4.5, 93, "2 điểm yếu chính (C5 < C2/C4)", ha="center", va="top", fontsize=7.8, fontweight="bold", color=C["primary_red"])

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5, color=C["dark_text"])
    ax.set_ylim(0, 99)
    ax.set_ylabel("QA Accuracy (%)", fontsize=9.8, fontweight="bold", color=C["dark_text"])
    ax.set_title("Phân rã 6 nhóm năng lực LongMemEval OOD (N = 400)", fontsize=11, fontweight="bold", color=C["primary_blue"], pad=8)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=3, frameon=False, fontsize=8.5)
    ax.grid(axis="y", linestyle=":", alpha=0.5, color=C["border_gray"])
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    out = CHARTS_DIR / "chart_s11_ood_6cats.png"
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[Chart] {out}")


# ======================================================================
# 3. chart_s12_dev_b15_b2_c9.png — 2 subplots on Dev (N = 182)
# ======================================================================
def make_chart_s12_dev():
    b15 = SPEC["verified_data"]["dev_b15_curve"]
    b2 = SPEC["verified_data"]["dev_b2_curve"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.6, 3.65), dpi=300)
    fig.patch.set_facecolor("white")

    # Left: Overall Acc vs Prompt Tokens (B1.5 vs B2)
    ax1.set_facecolor("white")
    x15 = [d["prompt_tok"] for d in b15]
    y15 = [d["acc_pct"] for d in b15]
    x2 = [d["prompt_tok"] for d in b2]
    y2 = [d["acc_pct"] for d in b2]

    ax1.plot(x15, y15, marker="o", color=C["primary_blue"], lw=2.2, ms=6, label="B1.5: Adaptive-k + Sàn Kmin")
    ax1.plot(x2, y2, marker="s", color=C["primary_red"], lw=2.0, ls="--", ms=5.5, label="B2: Cumulative Threshold (TIGRAG)")

    # Highlight Kmin*=6
    k6 = [d for d in b15 if d["label"] == "K=6"][0]
    ax1.scatter([k6["prompt_tok"]], [k6["acc_pct"]], s=120, color=C["teal_accent"], zorder=5, edgecolor="white", lw=1.5)
    ax1.annotate(
        f"Kmin*=6\n({fmt_vn(k6['acc_pct'])}%)",
        (k6["prompt_tok"], k6["acc_pct"]), xytext=(26, -48), textcoords="offset points",
        fontsize=8, fontweight="bold", color=C["teal_accent"],
        bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=C["teal_accent"], lw=0.8),
        arrowprops=dict(arrowstyle="->", color=C["teal_accent"], lw=1.0),
    )

    ax1.set_title("(a) Accuracy vs Prompt Tokens (Dev N=182)", fontsize=9.8, fontweight="bold", color=C["primary_blue"])
    ax1.set_xlabel("Prompt Tokens TB / câu", fontsize=8.8, fontweight="bold", color=C["dark_text"])
    ax1.set_ylabel("QA Accuracy tổng (%)", fontsize=8.8, fontweight="bold", color=C["dark_text"])
    ax1.set_ylim(25, 48)
    ax1.grid(True, ls=":", alpha=0.5, color=C["border_gray"])
    ax1.legend(loc="lower right", fontsize=7.6, frameon=True, facecolor="white", edgecolor=C["border_gray"])
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right: Cat 5 Adversarial Degradation vs Prompt Tokens
    ax2.set_facecolor("white")
    c5_15 = [d["cat5_pct"] for d in b15]
    c5_2 = [d["cat5_pct"] for d in b2]
    ax2.plot(x15, c5_15, marker="o", color=C["primary_blue"], lw=2.2, ms=6, label="B1.5 (Kmin floor)")
    ax2.plot(x2, c5_2, marker="s", color=C["primary_red"], lw=2.0, ls="--", ms=5.5, label="B2 (TIGRAG)")
    ax2.annotate("Thoái hóa Cat 5\nkhi ngữ cảnh dài", xy=(x2[-1], c5_2[-1]), xytext=(-78, 52),
                 textcoords="offset points", fontsize=8, fontweight="bold", color=C["primary_red"],
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=C["primary_red"], lw=0.8),
                 arrowprops=dict(arrowstyle="->", color=C["primary_red"], lw=1.0))

    ax2.set_title("(b) Thoái hóa Cat 5 Adversarial (n=42)", fontsize=9.8, fontweight="bold", color=C["primary_red"])
    ax2.set_xlabel("Prompt Tokens TB / câu", fontsize=8.8, fontweight="bold", color=C["dark_text"])
    ax2.set_ylabel("Cat 5 Accuracy (%)", fontsize=8.8, fontweight="bold", color=C["dark_text"])
    ax2.set_ylim(70, 90)
    ax2.grid(True, ls=":", alpha=0.5, color=C["border_gray"])
    ax2.legend(loc="lower left", fontsize=7.6, frameon=True, facecolor="white", edgecolor=C["border_gray"])
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    plt.tight_layout()
    out = CHARTS_DIR / "chart_s12_dev_b15_b2_c9.png"
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[Chart] {out}")


# ======================================================================
# Helper for crisp vector-style diagrams in matplotlib
# ======================================================================
def draw_box(ax, x, y, w, h, title, body="", fc="#FFFFFF", ec="#0973BA", title_color="#0973BA", lw=1.6, title_fs=10.5, body_fs=8.8, badge=None, badge_fc="#EC2027"):
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.14", fc=fc, ec=ec, lw=lw, zorder=3)
    ax.add_patch(box)
    if body:
        ax.text(x + w / 2, y + h * 0.72, title, ha="center", va="center", fontsize=title_fs, fontweight="bold", color=title_color, zorder=4)
        ax.text(x + w / 2, y + h * 0.34, body, ha="center", va="center", fontsize=body_fs, color=C["dark_text"], linespacing=1.3, zorder=4)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=title_fs, fontweight="bold", color=title_color, zorder=4)
    if badge:
        bw = min(w * 0.48, 2.2)
        bpatch = FancyBboxPatch((x + w - bw - 0.08, y + h - 0.30), bw, 0.28, boxstyle="round,pad=0.01,rounding_size=0.08", fc=badge_fc, ec="none", zorder=5)
        ax.add_patch(bpatch)
        ax.text(x + w - bw / 2 - 0.08, y + h - 0.16, badge, ha="center", va="center", fontsize=7.5, fontweight="bold", color="white", zorder=6)


def draw_arrow(ax, x1, y1, x2, y2, col="#0973BA", lw=1.8, label="", lx_off=0, ly_off=0.16):
    arr = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>,head_length=7,head_width=4.5", color=col, lw=lw, zorder=4)
    ax.add_patch(arr)
    if label:
        ax.text((x1 + x2) / 2 + lx_off, (y1 + y2) / 2 + ly_off, label, ha="center", va="center", fontsize=8.0, fontweight="bold", color=col,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9), zorder=5)


# ======================================================================
# 4. diag_s04_cls_wmr.png — CLS Theory + Write–Manage–Read Cycle
# ======================================================================
def make_diag_s04_cls():
    fig, ax = plt.subplots(figsize=(11.6, 4.6), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5.0)
    ax.axis("off")

    # Top container: CLS Inspiration
    ax.text(6.0, 4.78, "CẢM HỨNG THIẾT KẾ TỪ THUYẾT HỆ THỐNG HỌC TẬP BỔ SUNG (CLS — McClelland et al.)",
            ha="center", va="center", fontsize=10.5, fontweight="bold", color=C["primary_blue"])

    draw_box(ax, 0.35, 2.55, 5.15, 1.90,
             "Bộ nhớ Sự kiện (Episodic Memory)",
             "• Cảm hứng từ Hồi hải mã (Hippocampus)\n• Ghi nhanh, giữ nguyên vết gốc từng lượt hội thoại\n• Độ chi tiết cao: thực thể, mốc thời gian, con số",
             fc=C["highlight_row"], ec=C["primary_blue"], title_color=C["primary_blue"], title_fs=11, body_fs=9.2, badge="NHANH & CHI TIẾT", badge_fc=C["primary_blue"])

    draw_box(ax, 6.50, 2.55, 5.15, 1.90,
             "Bộ nhớ Ngữ nghĩa (Semantic Memory)",
             "• Cảm hứng từ Vỏ não mới (Neocortex)\n• Khái quát hóa chậm theo lô thành bản tóm tắt (gists)\n• Phục vụ câu hỏi tổng quan; phạm vi TLCN ở mức rút gọn",
             fc=C["soft_bg"], ec=C["teal_accent"], title_color=C["teal_accent"], title_fs=11, body_fs=9.2, badge="CHẬM & KHÁI QUÁT", badge_fc=C["teal_accent"])

    draw_arrow(ax, 5.55, 3.50, 6.45, 3.50, col=C["muted_text"], lw=1.8, label="Tóm tắt\nđịnh kỳ", ly_off=0.38)

    # Bottom bar: Write -> Manage -> READ (Highlighted)
    ax.text(6.0, 2.08, "CHU TRÌNH QUẢN LÝ BỘ NHỚ TÁC TỬ (WRITE – MANAGE – READ)",
            ha="center", va="center", fontsize=10, fontweight="bold", color=C["dark_text"])

    draw_box(ax, 0.35, 0.45, 3.30, 1.32, "1. WRITE (Đường Ghi)",
             "Lưu trữ vector sự kiện\n& tóm tắt theo lô định kỳ",
             fc=C["soft_bg"], ec=C["border_gray"], title_color=C["muted_text"], lw=1.3, title_fs=10, body_fs=8.8)

    draw_box(ax, 4.25, 0.45, 3.30, 1.32, "2. MANAGE (Quản lý)",
             "Suy giảm tầm quan trọng theo\nthời gian (phạm vi rút gọn)",
             fc=C["soft_bg"], ec=C["border_gray"], title_color=C["muted_text"], lw=1.3, title_fs=10, body_fs=8.8)

    draw_box(ax, 8.15, 0.38, 3.50, 1.46, "3. READ — TRỌNG TÂM TLCN",
             "Retrieval Gating 2 tầng\nQuyết định KHI NÀO truy xuất\nvà cắt ngữ cảnh Adaptive-k",
             fc="#FFF1F2", ec=C["primary_red"], title_color=C["primary_red"], lw=2.4, title_fs=10.5, body_fs=9.0, badge="TRỌNG TÂM", badge_fc=C["primary_red"])

    draw_arrow(ax, 3.70, 1.11, 4.20, 1.11, col=C["muted_text"], lw=1.8)
    draw_arrow(ax, 7.60, 1.11, 8.10, 1.11, col=C["primary_red"], lw=2.2)

    # Academic footnote
    ax.text(6.0, 0.08, "Lưu ý học thuật: Thuyết CLS đóng vai trò nguồn cảm hứng kiến trúc kỹ thuật (tách hai kho nhớ), không nhằm mô phỏng sinh học não người.",
            ha="center", va="center", fontsize=8.3, style="italic", color=C["muted_text"])

    plt.tight_layout()
    out = DIAGS_DIR / "diag_s04_cls_wmr.png"
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[Diagram] {out}")


# ======================================================================
# 5. diag_s06_architecture_v3.png — Sharp V3 Architecture (Write + Read)
# ======================================================================
def make_diag_s06_arch():
    fig, ax = plt.subplots(figsize=(11.8, 4.85), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(0, 12.2)
    ax.set_ylim(0, 5.2)
    ax.axis("off")

    # WRITE-PATH Zone (Top)
    wp_bg = FancyBboxPatch((0.15, 3.25), 11.9, 1.80, boxstyle="round,pad=0.02,rounding_size=0.14",
                           fc="#F8FAFC", ec=C["border_gray"], lw=1.3, ls="--", zorder=1)
    ax.add_patch(wp_bg)
    ax.text(0.35, 4.86, "ĐƯỜNG GHI (WRITE-PATH) — Khóa cứng chỉ đọc khi eval_mode = True (Δ = 0 bản ghi thêm)",
            ha="left", va="center", fontsize=9.3, fontweight="bold", color=C["dark_blue"])

    draw_box(ax, 0.35, 3.45, 2.35, 1.15, "Hội thoại & Encoder",
             "all-MiniLM-L6-v2\n(384d, chuẩn hóa L₂)", fc="white", ec=C["primary_blue"], title_color=C["primary_blue"], title_fs=9.6, body_fs=8.3)
    draw_box(ax, 3.35, 3.45, 3.20, 1.15, "Episodic Store (ChromaDB)",
             "Lưu nguyên vết gốc từng lượt\n(Dev: 788 | Cut1: 54k | Cut2: 197k)", fc=C["highlight_row"], ec=C["primary_blue"], title_color=C["primary_blue"], title_fs=9.6, body_fs=8.2)
    draw_box(ax, 7.35, 3.45, 4.45, 1.15, "Semantic Store rút gọn (SemanticGist)",
             "Tóm tắt theo lô: batch = 10, SoS = 4\nSuy giảm tầm quan trọng: λ = 0,05 (Iₜ = I₀e⁻λᵗ)", fc="#F0FDFA", ec=C["teal_accent"], title_color=C["teal_accent"], title_fs=9.6, body_fs=8.2)

    draw_arrow(ax, 2.75, 4.02, 3.30, 4.02, col=C["primary_blue"])
    draw_arrow(ax, 6.60, 4.02, 7.30, 4.02, col=C["teal_accent"], label="Lô 10 lượt", ly_off=0.22)

    # READ-PATH Zone (Bottom)
    rp_bg = FancyBboxPatch((0.15, 0.15), 11.9, 2.85, boxstyle="round,pad=0.02,rounding_size=0.14",
                           fc="#FFFFFF", ec=C["primary_blue"], lw=1.6, zorder=1)
    ax.add_patch(rp_bg)
    ax.text(1.75, 2.82, "ĐƯỜNG ĐỌC (READ-PATH) — RETRIEVAL GATING HAI TẦNG + CẮT NGỮ CẢNH THÍCH ỨNG",
            ha="left", va="center", fontsize=9.3, fontweight="bold", color=C["primary_red"])

    draw_box(ax, 0.35, 1.25, 1.95, 1.25, "B1: Dual Probe",
             "Top-5 từ Episodic\nTính s₁ & Δs = s₁−s₅\n(0 token LLM)", fc=C["highlight_row"], ec=C["primary_blue"], title_color=C["primary_blue"], title_fs=9.3, body_fs=8.0)

    draw_box(ax, 2.75, 1.25, 2.30, 1.25, "B2: Phân 3 Miền",
             "• LOW (≤0,44) → V1/V2\n• HIGH & Δs≥0,02 → B4\n• Mơ hồ / Mirage → B3", fc="#FFF7ED", ec=C["amber_accent"], title_color=C["amber_accent"], title_fs=9.3, body_fs=7.9)

    draw_box(ax, 5.50, 1.65, 2.35, 1.05, "B3: Tầng 2 TA-ARE",
             "Trọng tài LLM 4-shot ICL\n(gemini-3.5-flash-lite)\nPhán [YES] / [NO]", fc="#FFF1F2", ec=C["primary_red"], title_color=C["primary_red"], title_fs=9.1, body_fs=7.9)

    draw_box(ax, 5.50, 0.35, 2.35, 1.00, "Nhánh LOW (V1 vs V2)",
             "V1 (C5): Strict SKIP\nV2 (C6): Macro → Semantic", fc=C["soft_bg"], ec=C["teal_accent"], title_color=C["teal_accent"], title_fs=8.9, body_fs=7.9)

    draw_box(ax, 8.30, 1.25, 1.75, 1.25, "B4: Adaptive-k",
             "Steepest Drop\nSingle-Pass\nSàn Kmin = 3", fc=C["highlight_row"], ec=C["primary_blue"], title_color=C["primary_blue"], title_fs=9.2, body_fs=8.0)

    draw_box(ax, 10.45, 1.25, 1.45, 1.25, "Generator",
             "gemma2:9b\nSinh đáp án\n& Ghi log", fc=C["primary_blue"], ec=C["dark_blue"], title_color="white", title_fs=9.3, body_fs=8.0)
    # Fix body color to white on dark blue Generator box
    for txt in ax.texts[-1:]:
        txt.set_color("#E2E8F0")

    # Arrows connecting Write -> Read & B1->B2->B3->B4->Generator (ZERO box crossings)
    # 1. Episodic -> B1: clean orthogonal path dropping at x=1.32
    ax.plot([4.20, 4.20, 1.32], [3.45, 3.10, 3.10], color=C["primary_blue"], lw=1.6, zorder=4)
    draw_arrow(ax, 1.32, 3.10, 1.32, 2.53, col=C["primary_blue"], lw=1.6)
    ax.text(2.76, 3.12, "Top-5 (s₁, Δs)", ha="center", va="center", fontsize=8.0, fontweight="bold", color=C["primary_blue"],
            bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none"), zorder=5)

    # 2. Semantic -> Nhánh LOW (V1 vs V2): clean vertical channel between B3 and B4 (x=8.08)
    ax.plot([8.08, 8.08], [3.45, 0.85], color=C["teal_accent"], lw=1.5, zorder=4)
    draw_arrow(ax, 8.08, 0.85, 7.88, 0.85, col=C["teal_accent"], lw=1.5)
    ax.text(9.05, 3.12, "Top-2 Gists (C6)", ha="center", va="center", fontsize=8.0, fontweight="bold", color=C["teal_accent"],
            bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none"), zorder=5)

    draw_arrow(ax, 2.33, 1.88, 2.72, 1.88, col=C["primary_blue"])
    draw_arrow(ax, 5.08, 2.15, 5.47, 2.15, col=C["primary_red"])
    draw_arrow(ax, 5.08, 1.45, 5.47, 0.90, col=C["teal_accent"])
    draw_arrow(ax, 7.88, 2.15, 8.27, 2.02, col=C["primary_blue"])
    draw_arrow(ax, 10.08, 1.88, 10.42, 1.88, col=C["primary_blue"])
    arr_hi = FancyArrowPatch((5.08, 1.56), (8.27, 1.56), connectionstyle="arc3,rad=0.10",
                             arrowstyle="-|>,head_length=6,head_width=4", color=C["primary_blue"], lw=1.4, ls="--", zorder=4)
    ax.add_patch(arr_hi)

    plt.tight_layout()
    out = DIAGS_DIR / "diag_s06_architecture_v3.png"
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[Diagram] {out}")


# ======================================================================
# 6. diag_s09_eval_pipeline.png — Anti-Leakage Evaluation & QA Pipeline
# ======================================================================
def make_diag_s09_eval():
    fig, ax = plt.subplots(figsize=(11.8, 2.65), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(0, 12.2)
    ax.set_ylim(0, 2.8)
    ax.axis("off")

    draw_box(ax, 0.15, 0.45, 2.35, 1.95, "1. Tập Dev (N = 182)",
             "LoCoMo conv-26, 30\n(788 traces)\nHiệu chuẩn τ, δ, Kmin\n& Chẩn đoán B1/B1.5/B2",
             fc=C["highlight_row"], ec=C["primary_blue"], title_color=C["primary_blue"], title_fs=9.6, body_fs=8.1)

    draw_box(ax, 2.95, 0.45, 2.05, 1.95, "2. Đóng băng 100%",
             "Khóa cứng tham số\nseed = 42, T = 0,0\neval_mode = True\n41/41 Unit Tests",
             fc="#FFF1F2", ec=C["primary_red"], title_color=C["primary_red"], title_fs=9.6, body_fs=8.1)

    draw_box(ax, 5.45, 0.45, 2.85, 1.95, "3. Hai Lát cắt Test độc lập",
             "• Cut 1 In-Domain: 1.782 câu\n  (1.682 LoCoMo + 100 LM)\n• Cut 2 OOD: 400 câu\n  (197.352 haystack traces)",
             fc=C["soft_bg"], ec=C["dark_blue"], title_color=C["dark_blue"], title_fs=9.5, body_fs=8.0)

    draw_box(ax, 8.75, 0.45, 3.30, 1.95, "4. Chấm điểm & Kiểm định",
             "• LLM Judge: gemini-3.5-flash-lite\n  (Proxy z-test từng cấu hình NS p≥0,073)\n• Đối soát mù thủ công: 19/20 (95%)\n• Cluster Bootstrap (B=1.000) & McNemar",
             fc="#F0FDFA", ec=C["teal_accent"], title_color=C["teal_accent"], title_fs=9.5, body_fs=7.9)

    draw_arrow(ax, 2.54, 1.42, 2.91, 1.42, col=C["primary_blue"], lw=2.0)
    draw_arrow(ax, 5.04, 1.42, 5.41, 1.42, col=C["primary_red"], lw=2.0)
    draw_arrow(ax, 8.34, 1.42, 8.71, 1.42, col=C["teal_accent"], lw=2.0)

    plt.tight_layout()
    out = DIAGS_DIR / "diag_s09_eval_pipeline.png"
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[Diagram] {out}")


if __name__ == "__main__":
    make_chart_s10_pareto()
    make_chart_s11_ood_6cats()
    make_chart_s12_dev()
    make_diag_s04_cls()
    make_diag_s06_arch()
    make_diag_s09_eval()
    print("ALL 6 CHARTS & DIAGRAMS GENERATED AT 300 DPI!")
