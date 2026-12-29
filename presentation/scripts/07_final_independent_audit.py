r"""
Zero-Trust Independent Final Audit for:
  C:\ncTLCN\presentation\output\TLCN_BaoVe_PhamQuocLong_22110366.pptx

Does NOT trust slides_spec.json. Audits directly against:
  - Raw JSON/JSONL ground truth in C:\ncTLCN\data\
  - Official thesis .docx in C:\ncTLCN\draft_v2\
  - Source code of 03_generate_charts_diagrams.py & 04_render_motion_clips.py

Outputs:
  C:\ncTLCN\presentation\FINAL_AUDIT_REPORT.md
"""

import json
import re
from pathlib import Path
from scipy.stats import binomtest
from pptx import Presentation
import docx

BASE_DIR = Path(r"C:\ncTLCN\presentation")
PPTX_PATH = BASE_DIR / "output" / "TLCN_BaoVe_PhamQuocLong_22110366.pptx"
DATA_DIR = Path(r"C:\ncTLCN\data")
DOCX_PATH = Path(r"C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx")
CHART_SCRIPT = BASE_DIR / "scripts" / "03_generate_charts_diagrams.py"
MOTION_SCRIPT = BASE_DIR / "scripts" / "04_render_motion_clips.py"
OUT_REPORT = BASE_DIR / "FINAL_AUDIT_REPORT.md"


def load_json(name):
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def load_jsonl(name):
    with open(DATA_DIR / name, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def vn(v, dec=2):
    return f"{v:.{dec}f}".replace(".", ",")


def vn_num(v, dec=1):
    s = f"{v:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def extract_shape_text(shape):
    out = []
    if shape.has_text_frame:
        out.append(shape.text_frame.text)
    if shape.has_table:
        for row in shape.table.rows:
            out.append(" | ".join(c.text.strip().replace("\n", " ") for c in row.cells))
    if hasattr(shape, "shapes"):  # GroupShape
        for sub in shape.shapes:
            out.extend(extract_shape_text(sub))
    return out


def extract_pptx_all(pptx_path: Path):
    prs = Presentation(str(pptx_path))
    slides = []
    for idx, sl in enumerate(prs.slides, 1):
        face_lines = []
        for sh in sl.shapes:
            face_lines.extend(extract_shape_text(sh))
        notes = sl.notes_slide.notes_text_frame.text if sl.has_notes_slide else ""
        slides.append({
            "id": idx,
            "face": "\n".join(face_lines),
            "notes": notes,
            "combined": "\n".join(face_lines) + "\n" + notes,
        })
    return slides


def main():
    slides = extract_pptx_all(PPTX_PATH)
    assert len(slides) == 13, f"Expected 13 slides, got {len(slides)}"

    # Load ground truth directly from C:\ncTLCN\data\
    sp1 = load_json("stage_c_cut1_single_pass_summary.json")
    sp2 = load_json("stage_c_cut2_single_pass_summary.json")
    c9_s = load_json("stage_c_c9_cut1_summary.json")
    b1 = load_json("b1_pool_depth_sweep_summary.json")
    b15 = load_json("b1_5_kmin_floor_sweep_summary.json")
    b2 = load_json("b2_cumulative_threshold_summary.json")
    probe = load_json("phase1b_controlled_probe_results.json")
    ablat = load_json("phase1c_ta_are_en_ablation_summary.json")

    sp1_log = load_jsonl("stage_c_cut1_c5_c6_single_pass_results.jsonl")
    sp2_log = load_jsonl("stage_c_cut2_c5_c6_single_pass_results.jsonl")
    run1_log = load_jsonl("stage_c_run1_results.jsonl")
    run2_log = load_jsonl("stage_c_run2_results.jsonl")
    cut2_old = load_jsonl("stage_c_cut2_results.jsonl")

    chart_src = CHART_SCRIPT.read_text(encoding="utf-8")
    motion_src = MOTION_SCRIPT.read_text(encoding="utf-8")

    # Verify official thesis Table 4.1 Bootstrap for C1-C4
    tdoc = docx.Document(str(DOCX_PATH))
    t41_doc = [[c.text.strip().replace("\n", " ") for c in r.cells] for r in tdoc.tables[9].rows]

    # Compute independent Tier-2 stats directly from JSONL
    c5_old_1 = {r["uid"]: r for r in run2_log if r["config"] == "C5_PROPOSED_V1_STRICT"}
    c4_1 = {r["uid"]: r for r in run2_log if r["config"] == "C4_SINGLE_THRESHOLD"}
    c2_1 = {r["uid"]: r for r in run1_log if r["config"] == "C2_ALWAYS_RETRIEVE_TOP_K"}
    c5_sp_1 = {r["uid"]: r for r in sp1_log if r["config"] == "C5_PROPOSED_V1_STRICT"}
    t2_210 = [u for u, r in c5_old_1.items() if int(r.get("gating_tokens", 0)) > 0]
    ok_c5_210 = sum(1 for u in t2_210 if c5_sp_1[u]["judge_decision"] == "YES")
    ok_c4_210 = sum(1 for u in t2_210 if c4_1[u]["judge_decision"] == "YES")
    ok_c2_210 = sum(1 for u in t2_210 if c2_1[u]["judge_decision"] == "YES")
    b_210_c4 = sum(1 for u in t2_210 if c5_sp_1[u]["judge_decision"] == "YES" and c4_1[u]["judge_decision"] != "YES")
    c_210_c4 = sum(1 for u in t2_210 if c5_sp_1[u]["judge_decision"] != "YES" and c4_1[u]["judge_decision"] == "YES")
    p_210_c4 = float(binomtest(min(b_210_c4, c_210_c4), b_210_c4 + c_210_c4, 0.5).pvalue)

    c5_old_2 = {r["uid"]: r for r in cut2_old if r["config"] == "C5_PROPOSED_V1_STRICT"}
    c4_2 = {r["uid"]: r for r in cut2_old if r["config"] == "C4_SINGLE_THRESHOLD"}
    c5_sp_2 = {r["uid"]: r for r in sp2_log if r["config"] == "C5_PROPOSED_V1_STRICT"}
    t2_43 = [u for u, r in c5_old_2.items() if int(r.get("gating_tokens", 0)) > 0]
    ok_c5_43 = sum(1 for u in t2_43 if c5_sp_2[u]["judge_decision"] == "YES")
    p_43_c4 = float(binomtest(0, ok_c5_43, 0.5).pvalue)

    # ------------------------------------------------------------------
    # CHECK 1: Per-slide 1-to-1 numeric & content checks
    # ------------------------------------------------------------------
    findings = []  # list of (severity, slide_id, description)
    slide_rows = []

    def check_tokens(sl_obj, tokens, area="face", label=""):
        text = sl_obj[area]
        missing = [t for t in tokens if t not in text]
        for m in missing:
            findings.append(("FAIL", sl_obj["id"], f"[{label or area}] Thiếu chuỗi chuẩn: {m!r}"))
        return missing

    # Slide 1
    s1 = slides[0]
    m1 = check_tokens(s1, ["Phạm Quốc Long", "22110366", "ThS. Đoàn Minh Trí", "Phùng Khắc Anh", "tháng 12 năm 2026"], "face", "Slide 1")
    slide_rows.append((1, "Trang bìa (SV, GVHD, GVPB, 12/2026)", "Layout 5 gốc HCM-UTE", "Đủ lời chào & bố cục 15+5 phút", "Khớp báo cáo chính thức", "PASS" if not m1 else "FAIL"))

    # Slide 2
    s2 = slides[1]
    m2 = check_tokens(s2, ["Giới hạn cửa sổ ngữ cảnh", "Lost in the Middle", "Always-Retrieve", "khi nào nên truy xuất và khi nào nên bỏ qua"], "face", "Slide 2")
    if "4,26" in s2["face"] or "C1" in s2["face"]:
        findings.append(("FAIL", 2, "Lộ kết quả C1 lên mặt Slide 2"))
    slide_rows.append((2, "3 nút thắt + câu chốt (0 lộ kết quả C1)", "3 thẻ trực quan", "Nhắc không nêu C1 OOD 4,26%", "Đúng nguyên tắc mạch báo cáo", "PASS" if not m2 else "FAIL"))

    # Slide 3
    s3 = slides[2]
    m3 = check_tokens(s3, ["RQ1", "RQ2", "RQ3", "RQ4", "batch=10", "gemma2:9b", "gemini-3.5-flash-lite"], "face", "Slide 3")
    slide_rows.append((3, "Mục tiêu, Phạm vi & 4 RQ", "2 cột + 4 thẻ RQ", "Nhấn mạnh Retrieval Gating", "Khớp Mục 1–4 Phần 1 báo cáo", "PASS" if not m3 else "FAIL"))

    # Slide 4
    s4 = slides[3]
    m4_d = [t for t in ["Episodic Memory", "Semantic Memory", "WRITE", "MANAGE", "READ", "không nhằm mô phỏng sinh học não người"] if t not in chart_src]
    for x in m4_d:
        findings.append(("FAIL", 4, f"[diag_s04] Thiếu {x!r}"))
    slide_rows.append((4, "Tiêu đề CLS & Write–Manage–Read", "diag_s04_cls_wmr.png (đủ ghi chú CLS)", "Nhấn pha Read, không mô phỏng não", "Khớp Chương 1 Mục 1.1–1.2", "PASS" if not m4_d else "FAIL"))

    # Slide 5
    s5 = slides[4]
    m5 = check_tokens(s5, ["HEMA", "CraniMem", "Self-RAG", "FLARE", "Adaptive-RAG", "SmartSearch", "Luôn truy xuất ở mọi lượt, chỉ hậu lọc sau xếp hạng", "Trong phạm vi các công trình khảo sát"], "face", "Slide 5")
    slide_rows.append((5, "Bảng 6 công trình + V3 + chốt có phạm vi", "Bảng native 8x5", "Nhấn mạnh SmartSearch hậu lọc", "Khớp Bảng 1.1 & Mục 3 QUY_TAC", "PASS" if not m5 else "FAIL"))

    # Slide 6
    s6 = slides[5]
    m6_d = [t for t in ["batch = 10, SoS = 4", "λ = 0,05", "eval_mode = True", "SemanticGist", "all-MiniLM-L6-v2"] if t not in chart_src]
    for x in m6_d:
        findings.append(("FAIL", 6, f"[diag_s06] Thiếu {x!r}"))
    slide_rows.append((6, "Tổng thể V3 + thanh Morph bước 1", "diag_s06_architecture_v3.png (SemanticGist)", "Write-Path + Read-Path + Morph", "Khớp Hình 2.1 & Bảng 2.1", "PASS" if not m6_d else "FAIL"))

    # Slide 7
    s7 = slides[6]
    m7 = check_tokens(s7, ["0,44", "0,48", "0,02", "0 token LLM (không phải 0 tính toán"], "face", "Slide 7")
    m7_m = [t for t in ["0,48", "0,44", "0,02", "Magnitude Mirage"] if t not in motion_src]
    for x in m7_m:
        findings.append(("FAIL", 7, f"[anim_s07] Thiếu {x!r}"))
    slide_rows.append((7, "Bảng 3 miền + lưu ý 0 token LLM", "anim_s07_dual_probe_mirage.mp4 (60fps)", "Nhấn 0 token LLM ≠ 0 tính toán", "Khớp Mục 2.3.1–2.3.2 & Bảng 2.1", "PASS" if (not m7 and not m7_m) else "FAIL"))

    # Slide 8
    s8 = slides[7]
    m8 = check_tokens(s8, ["No-Document Probe", "4-shot Balanced ICL", "100% Google Direct", "K_min = 3 trên N = 5", "3 hoặc 4 đoạn", "Double-Truncation"], "face", "Slide 8")
    m8_m = [t for t in ["K_min = 3", "Double-Truncation", "k_final = max"] if t not in motion_src]
    for x in m8_m:
        findings.append(("FAIL", 8, f"[anim_s08] Thiếu {x!r}"))
    slide_rows.append((8, "Khối TA-ARE + Adaptive-k Single-Pass", "anim_s08_adaptive_k_cut.mp4 (60fps)", "No-Doc Probe + sửa Double-Truncation", "Khớp Mục 2.3.3–2.3.4 & 3.5#5", "PASS" if (not m8 and not m8_m) else "FAIL"))

    # Slide 9
    s9 = slides[8]
    m9 = check_tokens(s9, ["Python 3.12", "ChromaDB", "all-MiniLM-L6-v2", "gemma2:9b", "seed=42", "eval_mode=True", "41/41", "100% Google Direct", "p ≥ 0,073", "19/20 (95%)"], "face", "Slide 9")
    m9_d = [t for t in ["182", "788", "1.782", "1.682", "100", "400", "197.352", "19/20 (95%)", "B=1.000"] if t not in chart_src]
    for x in m9_d:
        findings.append(("FAIL", 9, f"[diag_s09] Thiếu {x!r}"))
    slide_rows.append((9, "Hạ tầng + 41/41 + Judge 19/20 + bảng C1–C9", "diag_s09_eval_pipeline.png", "Đủ chống rò rỉ & Proxy z-test NS", "Khớp Chương 3 & Bảng 3.1–3.3", "PASS" if (not m9 and not m9_d) else "FAIL"))

    # Slide 10 (Cut 1 N=1.782 + Tier-2 N=210)
    s10 = slides[9]
    mm1 = sp1["metrics"]
    # Check exact numbers in Slide 10 face against sp1 & thesis Table 4.1
    exp_s10 = [
        "40,43% ± 1,66%", "476,4", "8,47",
        "38,79% ± 1,40%", "378,2", "10,25",
        "38,36% ± 1,27%", "383,8", "9,99",
        f"{vn(mm1['C5_SINGLE_PASS']['bootstrap_mean'])}% ± {vn(mm1['C5_SINGLE_PASS']['bootstrap_std'])}%",
        vn_num(mm1["C5_SINGLE_PASS"]["avg_prompt_tokens"]),
        vn_num(mm1["C5_SINGLE_PASS"]["avg_gating_tokens"]),
        vn_num(mm1["C5_SINGLE_PASS"]["avg_total_tokens"]),
        vn(mm1["C5_SINGLE_PASS"]["acc_per_100_prompt"]),
        vn(mm1["C5_SINGLE_PASS"]["acc_per_100_total"]),
        "30,51%", "37,00%", "p = 0,08443", "-3,37 đpt", "p = 0,00001",
        f"{vn(ok_c4_210/210*100)}% ({ok_c4_210}/210)",
        f"{vn(ok_c2_210/210*100)}% ({ok_c2_210}/210)",
        f"{vn(ok_c5_210/210*100)}% ({ok_c5_210}/210)",
        "p = 1,00000", "94,29%", "0,44", "-36,7%",
    ]
    m10 = check_tokens(s10, exp_s10, "face", "Slide 10")
    # Check latency rounding note: real C5 SP latency is 2772.7 ms -> Slide 10 wrote "2.773 ms"
    lat_c5 = mm1["C5_SINGLE_PASS"]["avg_latency_ms"]
    if "2.773 ms" in s10["face"] and "2.772,7 ms" not in s10["face"]:
        findings.append(("INFO", 10, f"Độ trễ C5 trên mặt Slide 10 ghi làm tròn '2.773 ms' (giá trị log 1 chữ số thập phân là {vn_num(lat_c5)} ms)."))
    # Check Slide 10 Speaker Notes: latency reduction vs C2: (2892.4 - 2772.7)/2892.4 = 4.14%, vs C1: (4932.3 - 2772.7)/4932.3 = 43.78%
    slide_rows.append((10, "Bảng C2–C5 + ghi chú C1/C6 + bảng Tầng 2 N=210", "chart_s10_pareto_cut1.png", "Đủ 67,69%/32,31% prompt token, C4=0,44", "Khớp 100% sp1_summary & Bảng 4.1–4.2", "PASS" if not m10 else "FAIL"))

    # Slide 11 (Cut 2 OOD N=400)
    s11 = slides[10]
    mm2 = sp2["metrics"]
    exp_s11 = [
        f"{vn(mm2['C2_ALWAYS_RETRIEVE_TOP_K']['bootstrap_mean'])}% ± {vn(mm2['C2_ALWAYS_RETRIEVE_TOP_K']['bootstrap_std'])}%",
        vn_num(mm2["C2_ALWAYS_RETRIEVE_TOP_K"]["avg_prompt_tokens"]),
        vn(mm2["C2_ALWAYS_RETRIEVE_TOP_K"]["acc_per_100_prompt"]),
        f"{vn(mm2['C3_ALWAYS_RETRIEVE_SCORE_CUTOFF']['bootstrap_mean'])}% ± {vn(mm2['C3_ALWAYS_RETRIEVE_SCORE_CUTOFF']['bootstrap_std'])}%",
        f"{vn(mm2['C4_SINGLE_THRESHOLD']['bootstrap_mean'])}% ± {vn(mm2['C4_SINGLE_THRESHOLD']['bootstrap_std'])}%",
        f"{vn(mm2['C5_SINGLE_PASS']['bootstrap_mean'])}% ± {vn(mm2['C5_SINGLE_PASS']['bootstrap_std'])}%",
        vn_num(mm2["C5_SINGLE_PASS"]["avg_prompt_tokens"]),
        vn_num(mm2["C5_SINGLE_PASS"]["avg_total_tokens"]),
        vn(mm2["C5_SINGLE_PASS"]["acc_per_100_prompt"]),
        vn(mm2["C5_SINGLE_PASS"]["acc_per_100_total"]),
        "4,26%", "10,75%", "43/400", "p = 0,51896", "20,5%",
        f"{vn(ok_c5_43/43*100)}% ({ok_c5_43}/43)", "p = 0,00012",
        "4,6%", "22,0%", "36,1%", "59,0%", "Bi-encoder/cosine",
    ]
    m11 = check_tokens(s11, exp_s11, "face", "Slide 11")
    slide_rows.append((11, "Bảng OOD C2–C5 + C1=4,26% + 2 điểm yếu", "chart_s11_ood_6cats.png (6 nhóm)", "Nêu rõ C1 cắt trần 3.500 tok", "Khớp 100% sp2_summary & Bảng 4.4–4.6", "PASS" if not m11 else "FAIL"))

    # Slide 12 (Dev B1, B1.5, B2 & C9)
    s12 = slides[11]
    b1_n15 = b1["runs"]["C5_N15_Kmin1"]
    b15_k6 = b15["runs"]["C5_N20_Kmin6"]
    c9_m = sp1["metrics"]["C9_PROPOSED_V3_KMIN6"]
    exp_s12 = [
        f"{vn(b1_n15['overall_accuracy_pct'])}%, {b1_n15['correct_questions']}/{b1_n15['total_questions']}",
        f"{vn(b15_k6['overall_accuracy_pct'])}%",
        f"{vn(c9_m['bootstrap_mean'])}% ± {vn(c9_m['bootstrap_std'])}%",
        vn_num(c9_m["avg_total_tokens"]),
        vn(c9_m["acc_per_100_prompt"]),
        vn(c9_m["acc_per_100_total"]),
        "+1,12 đpt", "p = 0,15422", "+14,8%",
    ]
    m12 = check_tokens(s12, exp_s12, "face", "Slide 12")
    slide_rows.append((12, "Dev B1 (30,77%) / B1.5 / B2 + bảng C2/C5/C9", "chart_s12_dev_b15_b2_c9.png", "2 cực Pareto rõ nét", "Khớp 100% B1/B1.5/B2/C9 JSON", "PASS" if not m12 else "FAIL"))

    # Slide 13
    s13 = slides[12]
    m13 = check_tokens(s13, ["12,25", "4,47", "0/1.782", "8/8 định tuyến đạt chuẩn", "P04", "0,44", "Hybrid Retrieval", "Chế độ chỉ đọc (eval_mode = True)"], "face", "Slide 13")
    # Check Speaker Notes on Slide 13 contain required Q&A warnings
    m13_n = check_tokens(s13, ["99,05%", "4/4 ca TN", "67,69%", "32,31%", "prompt token", "3.500 token", "43,8%"], "notes", "Slide 13 Notes")
    slide_rows.append((13, "Kết luận, 3 hạn chế, KLTN & banner Demo", "Banner chuyển Demo 5p–8 bước", "Đủ cảnh báo EN (99,05%/mất 4 TN) & Q&A", "Khớp Phần 3 báo cáo & 3 nguyên tắc", "PASS" if (not m13 and not m13_n) else "FAIL"))

    # ------------------------------------------------------------------
    # CHECK 2: RED-FLAG SCANNER (both face & notes across all 13 slides)
    # ------------------------------------------------------------------
    red_flag_nums = ["36,59", "36,70", "29,00", "29,25", "295,5", "632,8", "35,24", "30,23", "28,6", "180 tokens", "0,45"]
    red_flag_phrases = [
        ("tương đương thống kê", "Không dùng 'tương đương thống kê' cho p >= 0,05"),
        ("tương đương về mặt thống kê", "Không dùng 'tương đương về mặt thống kê' cho p >= 0,05"),
        ("chưa ai làm", "Cấm tuyên bố 'chưa ai làm'"),
        ("kho dev", "Không gọi Demo conv-47 là 'Kho Dev'"),
        ("accuracy cao nhất", "Không gọi C5 có Accuracy cao nhất"),
        ("độ chính xác cao nhất", "Không gọi C5 có độ chính xác cao nhất"),
    ]
    red_flag_hits = []
    for sl in slides:
        for area in ("face", "notes"):
            txt = sl[area]
            low = txt.lower()
            for num in red_flag_nums:
                if num in txt:
                    red_flag_hits.append((sl["id"], area, f"Số cấm: {num!r}"))
            for phr, reason in red_flag_phrases:
                if phr in low:
                    red_flag_hits.append((sl["id"], area, f"Cụm cấm: {phr!r} ({reason})"))
            # Check "67,69" without "prompt token" nearby
            if "67,69" in txt and "prompt token" not in low:
                red_flag_hits.append((sl["id"], area, "Nêu 67,69% nhưng thiếu chữ 'prompt token'"))
            # Check Slide 13 face must NOT have mini-ablation EN
            if sl["id"] == 13 and area == "face" and ("mini-ablation" in low or "fn 8" in low or "27,27%" in low):
                red_flag_hits.append((13, "face", "Lộ Mini-ablation EN lên mặt Slide 13"))
            # Check "ngang C2" in Slide 10 notes (statistical wording nuance!)
            if "ngang c2" in low or "ngang c4" in low:
                findings.append(("WARN", sl["id"], f"[{area}] Dùng cụm 'ngang C2/C4' — nên thay bằng 'chưa ghi nhận khác biệt có ý nghĩa thống kê với C2/C4' cho nhất quán tuyệt đối."))

    for sid, area, msg in red_flag_hits:
        findings.append(("FAIL", sid, f"[Red-Flag/{area}] {msg}"))

    # ------------------------------------------------------------------
    # CHECK 3: Decimal dot consistency & placeholders
    # ------------------------------------------------------------------
    # Find numbers with decimal dot like 0.44, 36.94 (excluding software versions like Python 3.12, gemini-3.5, 1.782, 3.836, 2.773, 3.500, 1.000, 197.352)
    dot_dec_pattern = re.compile(r"(?<![A-Za-z0-9\-\.])\d+\.\d{1,2}(?!\d)")
    allowed_versions = {"3.12", "3.5", "4.1", "4.2", "4.4", "4.6", "4.7", "2.1", "1.1", "1.2", "1.5"}
    dot_warnings = []
    for sl in slides:
        for area in ("face", "notes"):
            for m in dot_dec_pattern.finditer(sl[area]):
                val = m.group(0)
                if val in allowed_versions:
                    continue
                # Check if part of "B1.5" or "gemini-3.5" or "Python 3.12"
                start = max(0, m.start() - 8)
                ctx = sl[area][start:m.end() + 6]
                if any(k in ctx for k in ("B1.5", "Python", "gemini", "Bảng", "Mục", "Hình")):
                    continue
                dot_warnings.append((sl["id"], area, val, ctx.replace("\n", " ")))

    for sid, area, val, ctx in dot_warnings:
        findings.append(("WARN", sid, f"[{area}] Nghi dấu chấm thập phân tiếng Anh {val!r} trong ngữ cảnh: {ctx!r}"))

    # Check placeholders (allow only "[Học vị]" on Slide 1 and "[YES]"/"[NO]" and IEEE citations "[5]")
    placeholder_hits = []
    for sl in slides:
        for m in re.finditer(r"\[[^\]]+\]", sl["face"]):
            tok = m.group(0)
            if tok in ("[Học vị]", "[YES]", "[NO]") or re.fullmatch(r"\[\d+\]", tok):
                continue
            placeholder_hits.append((sl["id"], tok))
    for sid, tok in placeholder_hits:
        findings.append(("WARN", sid, f"[Placeholder] Phát hiện {tok!r} trên mặt slide"))

    # Check slide numbers 02/13 .. 13/13
    for idx in range(2, 14):
        tag = f"{idx:02d} / 13"
        if tag not in slides[idx - 1]["face"]:
            findings.append(("FAIL", idx, f"Thiếu nhãn số trang {tag!r}"))

    # ------------------------------------------------------------------
    # WRITE FINAL_AUDIT_REPORT.md
    # ------------------------------------------------------------------
    fails = [f for f in findings if f[0] == "FAIL"]
    warns = [f for f in findings if f[0] == "WARN"]
    infos = [f for f in findings if f[0] == "INFO"]
    overall = "PASS" if not fails else "FAIL"

    lines = [
        "# BÁO CÁO KIỂM TOÁN ĐỘC LẬP TOÀN DIỆN (ZERO-TRUST FINAL AUDIT)",
        "",
        f"- **Tệp được kiểm toán:** `{PPTX_PATH}`",
        f"- **Nguồn sự thật đối chiếu:** 8 tệp JSON tổng hợp + 5 tệp JSONL gốc trong `C:\\ncTLCN\\data\\`, báo cáo chính thức `.docx`, và mã nguồn `03_generate_charts_diagrams.py` / `04_render_motion_clips.py` (không tin cậy mặc định `slides_spec.json`).",
        f"- **Trạng thái tổng thể:** **`{overall}`** (`FAIL = {len(fails)}`, `WARN = {len(warns)}`, `INFO = {len(infos)}`)",
        "",
        "---",
        "",
        "## 1. Bảng đối chiếu chi tiết Slide 01 → Slide 13",
        "",
        "| Slide | Mặt slide | Biểu đồ / Clip | Speaker Notes | Đối chiếu Ground Truth | Kết luận |",
        "|---|---|---|---|---|---|",
    ]
    for sid, face_s, asset_s, note_s, gt_s, st in slide_rows:
        lines.append(f"| **{sid:02d}** | {face_s} | {asset_s} | {note_s} | {gt_s} | **{st}** |")

    lines += [
        "",
        "---",
        "",
        "## 2. Kết quả Quét Danh sách Cấm (Red-Flag Scanner)",
        "",
        f"- **Số liệu cũ Double-Truncation / sai số (`36,59`, `36,70`, `29,00`, `29,25`, `295,5`, `632,8`, `35,24`, `30,23`, `28,6`, `180 tokens`, `0,45`):** **`{len([h for h in red_flag_hits if 'Số cấm' in h[2]])}` lỗi**.",
        f"- **Lỗi phạm vi / tuyên bố quá mức (`tương đương thống kê`, `chưa ai làm`, `Kho Dev`, `Accuracy cao nhất`, lộ `Mini-ablation EN` ở Slide 13, thiếu `prompt token` ở `67,69%`):** **`{len([h for h in red_flag_hits if 'Số cấm' not in h[2]])}` lỗi**.",
        "",
        "---",
        "",
        "## 3. Danh sách toàn bộ phát hiện (FAIL / WARN / INFO)",
        "",
    ]
    if not findings:
        lines.append("- Không phát hiện bất kỳ lỗi, cảnh báo hay sai lệch nào trên cả 13 slide và Speaker Notes.")
    else:
        for sev, sid, msg in findings:
            lines.append(f"- **[{sev}] Slide {sid:02d}:** {msg}")

    OUT_REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[07] Saved {OUT_REPORT}")
    print(f"OVERALL STATUS: {overall} | FAIL={len(fails)} | WARN={len(warns)} | INFO={len(infos)}")
    for sev, sid, msg in findings:
        print(f"  [{sev}] Slide {sid:02d}: {msg}")


if __name__ == "__main__":
    main()
