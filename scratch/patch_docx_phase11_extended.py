r"""
Phase 11 Extended (Items 1, 2, 9b, 9c, 10, 11, 12 — completing the full 12-item Phase 11 checklist
on top of items 3–8 & 9a already applied; original backup preserved at 22110366_BACKUP_BEFORE_PHASE11_FINAL.docx).

Target:
  C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx
"""

import json
import math
import re
from copy import deepcopy
from pathlib import Path
from scipy.stats import binomtest, norm
import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

TARGET_DOCX = Path(r"C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx")
DATA_DIR = Path(r"C:\ncTLCN\data")
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
M_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"


def load_jsonl(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def replace_text_in_paragraph_runs(paragraph, old_str, new_str, replace_all=False):
    cnt = 0
    while True:
        full_text = "".join(t.text or "" for t in paragraph._p.findall(".//" + qn("w:t")))
        if old_str not in full_text:
            break
        done_single = False
        for r in paragraph.runs:
            if old_str in r.text:
                r.text = r.text.replace(old_str, new_str, 1)
                done_single = True
                break
        if not done_single:
            t_nodes = paragraph._p.findall(".//" + qn("w:t"))
            spans = []
            pos = 0
            for node in t_nodes:
                txt = node.text or ""
                spans.append((node, pos, pos + len(txt)))
                pos += len(txt)
            idx = full_text.find(old_str)
            if idx == -1:
                break
            end_idx = idx + len(old_str)
            first_done = False
            for node, s, e in spans:
                if e <= idx or s >= end_idx:
                    continue
                txt = node.text or ""
                ls = max(0, idx - s)
                le = min(len(txt), end_idx - s)
                if not first_done:
                    node.text = txt[:ls] + new_str + txt[le:]
                    node.set(XML_SPACE, "preserve")
                    first_done = True
                else:
                    node.text = txt[:ls] + txt[le:]
                    node.set(XML_SPACE, "preserve")
        cnt += 1
        if not replace_all:
            break
    return cnt


def replace_text_in_omml(paragraph, old_str, new_str):
    changed = 0
    for mt in paragraph._p.findall(".//" + M_NS + "t"):
        if mt.text and old_str in mt.text:
            mt.text = mt.text.replace(old_str, new_str)
            changed += 1
    return changed


def replace_text_in_instr_runs(paragraph, old_str, new_str):
    nodes = paragraph._p.findall(".//" + qn("w:instrText"))
    full = "".join(n.text or "" for n in nodes)
    if old_str not in full:
        return False
    spans = []
    pos = 0
    for n in nodes:
        t = n.text or ""
        spans.append((n, pos, pos + len(t)))
        pos += len(t)
    idx = full.find(old_str)
    end_idx = idx + len(old_str)
    first_done = False
    for n, s, e in spans:
        if e <= idx or s >= end_idx:
            continue
        t = n.text or ""
        ls = max(0, idx - s)
        le = min(len(t), end_idx - s)
        if not first_done:
            n.text = t[:ls] + new_str + t[le:]
            n.set(XML_SPACE, "preserve")
            first_done = True
        else:
            n.text = t[:ls] + t[le:]
            n.set(XML_SPACE, "preserve")
    return first_done


def convert_kmin_in_element(container_el):
    converted = 0
    for r in list(container_el.findall(".//" + qn("w:r"))):
        if r.find(qn("w:instrText")) is not None or r.find(qn("w:fldChar")) is not None:
            continue
        t_el = r.find(qn("w:t"))
        if t_el is None or not t_el.text:
            continue
        txt = t_el.text
        token = "K_min" if "K_min" in txt else ("Kmin" if "Kmin" in txt else None)
        if token is None:
            continue
        parts = txt.split(token)
        orig_rPr = r.find(qn("w:rPr"))
        parent = r.getparent()
        insert_pos = list(parent).index(r)

        def build_run(val, is_sub=False):
            nr = OxmlElement("w:r")
            nrPr = deepcopy(orig_rPr) if orig_rPr is not None else OxmlElement("w:rPr")
            if is_sub:
                va = nrPr.find(qn("w:vertAlign"))
                if va is None:
                    va = OxmlElement("w:vertAlign")
                    nrPr.append(va)
                va.set(qn("w:val"), "subscript")
            nr.append(nrPr)
            nt = OxmlElement("w:t")
            nt.set(XML_SPACE, "preserve")
            nt.text = val
            nr.append(nt)
            return nr

        new_runs = []
        for idx, part in enumerate(parts):
            if part:
                new_runs.append(build_run(part, False))
            if idx < len(parts) - 1:
                new_runs.append(build_run("K", False))
                new_runs.append(build_run("min", True))
                converted += 1

        for off, nr in enumerate(new_runs):
            parent.insert(insert_pos + off, nr)
        parent.remove(r)
    return converted


def set_cell_text_preserve_format(cell, new_text):
    p = cell.paragraphs[0]
    runs = p._p.findall(qn("w:r"))
    if runs:
        first_r = runs[0]
        for extra in runs[1:]:
            p._p.remove(extra)
        t_el = first_r.find(qn("w:t"))
        if t_el is None:
            t_el = OxmlElement("w:t")
            first_r.append(t_el)
        t_el.set(XML_SPACE, "preserve")
        t_el.text = new_text
    else:
        p.text = new_text


def make_paragraph_like(ref_p, text):
    new_p = OxmlElement("w:p")
    ref_pPr = ref_p._p.find(qn("w:pPr"))
    if ref_pPr is not None:
        new_p.append(deepcopy(ref_pPr))
    r = OxmlElement("w:r")
    ref_runs = ref_p._p.findall(qn("w:r"))
    if ref_runs and ref_runs[0].find(qn("w:rPr")) is not None:
        rPr = deepcopy(ref_runs[0].find(qn("w:rPr")))
        for tag in (qn("w:b"), qn("w:bCs")):
            for old in rPr.findall(tag):
                rPr.remove(old)
    else:
        rPr = OxmlElement("w:rPr")
    r.append(rPr)
    t = OxmlElement("w:t")
    t.set(XML_SPACE, "preserve")
    t.text = text
    r.append(t)
    new_p.append(r)
    return new_p


def main():
    # Compute exact Cut 2 Tier-2 SP vs C2 p-value from JSONL
    sp2 = load_jsonl(DATA_DIR / "stage_c_cut2_c5_c6_single_pass_results.jsonl")
    c2_old = load_jsonl(DATA_DIR / "stage_c_cut2_results.jsonl")
    c5_old_2 = {r["uid"]: r for r in c2_old if r["config"] == "C5_PROPOSED_V1_STRICT"}
    c2_2 = {r["uid"]: r for r in c2_old if r["config"] == "C2_ALWAYS_RETRIEVE_TOP_K"}
    c5_sp_2 = {r["uid"]: r for r in sp2 if r["config"] == "C5_PROPOSED_V1_STRICT"}
    t2_uids_2 = [u for u, r in c5_old_2.items() if int(r.get("gating_tokens", 0)) > 0]
    b_c2 = sum(1 for u in t2_uids_2 if c5_sp_2[u]["judge_decision"] == "YES" and c2_2[u]["judge_decision"] != "YES")
    c_c2 = sum(1 for u in t2_uids_2 if c5_sp_2[u]["judge_decision"] != "YES" and c2_2[u]["judge_decision"] == "YES")
    p_t2_cut2_vs_c2 = binomtest(min(b_c2, c_c2), b_c2 + c_c2, 0.5).pvalue
    print(f"[Cut 2 Tier-2 N=43 SP vs C2]: b={b_c2}, c={c_c2}, p={p_t2_cut2_vs_c2:.5f}")

    doc = docx.Document(str(TARGET_DOCX))
    stats = {}

    # ------------------------------------------------------------------
    # ITEM 1: Sync Bảng 3.3 (doc.tables[8]) with Single-Pass Judge sources
    # ------------------------------------------------------------------
    t33 = doc.tables[8]
    assert "Cut 1 – Đợt 2 (C5)" in t33.rows[4].cells[0].text, "T[8] is not Bảng 3.3"
    # Row 4: Cut 1 - C5 SP (N=1782: 1240 live G, 430 live P, 112 cache [72 G + 40 P] -> 1312 G vs 470 P)
    set_cell_text_preserve_format(t33.rows[4].cells[0], "Cut 1 – Đợt 2 (C5 Single-Pass)")
    set_cell_text_preserve_format(t33.rows[4].cells[2], "1.240 live (69,6%)")
    set_cell_text_preserve_format(t33.rows[4].cells[3], "430 live (24,1%)")
    set_cell_text_preserve_format(t33.rows[4].cells[4], "112 (6,3%: 72 G + 40 P)")
    set_cell_text_preserve_format(t33.rows[4].cells[5], "Gộp G (36,13%) vs P (39,36%): z = -1,2458, p = 0,2128 (NS)")

    # Row 5: Cut 1 - C6 SP (N=1782: 1233 live G, 419 live P, 130 cache [86 G + 44 P] -> 1319 G vs 463 P)
    set_cell_text_preserve_format(t33.rows[5].cells[0], "Cut 1 – Đợt 2 (C6 Single-Pass)")
    set_cell_text_preserve_format(t33.rows[5].cells[2], "1.233 live (69,2%)")
    set_cell_text_preserve_format(t33.rows[5].cells[3], "419 live (23,5%)")
    set_cell_text_preserve_format(t33.rows[5].cells[4], "130 (7,3%: 86 G + 44 P)")
    set_cell_text_preserve_format(t33.rows[5].cells[5], "Gộp G (36,32%) vs P (39,09%): z = -1,0647, p = 0,2870 (NS)")

    # Row 6: Cut 2 OOD (C1-C6 SP) (N=2400: 1130 live G + 1201 live P + 69 cache [27 G + 42 P] -> 1157 G vs 1243 P)
    set_cell_text_preserve_format(t33.rows[6].cells[2], "1.130 live (47,1%)")
    set_cell_text_preserve_format(t33.rows[6].cells[3], "1.201 live (50,0%)")
    set_cell_text_preserve_format(t33.rows[6].cells[4], "69 (2,9%: 27 G + 42 P)")
    set_cell_text_preserve_format(
        t33.rows[6].cells[5],
        "Từng cấu hình C1–C6 đều NS (p ∈ [0,3380; 0,9956]); gộp toàn Cut 2: z = -3,0236, p = 0,0025 (do lệch phân bổ C1 vs C3/C4)",
    )
    stats["item1_b33_synced_single_pass"] = True

    # ------------------------------------------------------------------
    # ITEM 2: Update Tier-2 Single-Pass numbers (75/210, 71/198, 14/43) & rename C5-v2 -> C5 (Single-Pass, Kmin = 3)
    # ------------------------------------------------------------------
    item2_updates = 0
    for p in doc.paragraphs:
        if "trên bản sản xuất C5-v2" in p.text and "N = 210 câu Tầng 2" in p.text:
            item2_updates += replace_text_in_paragraph_runs(p, "C5-v2 (", "C5 (Single-Pass, ")
        elif "hiệu năng của Tầng 2 được phân tích trên toàn bộ 210 câu hỏi" in p.text:
            item2_updates += replace_text_in_paragraph_runs(p, "C5-v2 (", "C5 (Single-Pass, ")
            item2_updates += replace_text_in_paragraph_runs(p, "35,24% (74/210)", "35,71% (75/210)")
            item2_updates += replace_text_in_omml(p, "=+13,81%", "=+14,29%")
            item2_updates += replace_text_in_omml(p, "b=36", "b=37")
            item2_updates += replace_text_in_omml(p, "=18,23", "=19,11")
            item2_updates += replace_text_in_omml(p, "+8,57%", "+9,05%")
            item2_updates += replace_text_in_omml(p, "p=0,01328", "p=0,00940")
        elif "Nhánh RETRIEVE (" in p.text and "C5-v2 đạt 35,35%" in p.text:
            item2_updates += replace_text_in_paragraph_runs(p, "C5-v2 đạt 35,35% (70/198)", "C5 (Single-Pass, K_min = 3) đạt 35,86% (71/198)")
            item2_updates += replace_text_in_omml(p, "+14,65%", "+15,15%")
            item2_updates += replace_text_in_omml(p, "p=0,60724", "p=0,42395")
            convert_kmin_in_element(p._p)
        elif "Vùng Tầng 2 trên Lát cắt 2 OOD" in p.text and "C5-v2 đạt 30,23%" in p.text:
            item2_updates += replace_text_in_paragraph_runs(p, "C5-v2 đạt 30,23% (13/43)", "C5 (Single-Pass, K_min = 3) đạt 32,56% (14/43)")
            item2_updates += replace_text_in_omml(p, "b=13", "b=14")
            item2_updates += replace_text_in_omml(p, "p=0,00024<0,001", "p=0,00012<0,001")
            p_c2_str = f"p={p_t2_cut2_vs_c2:.5f}".replace(".", ",")
            item2_updates += replace_text_in_omml(p, "p=0,22656", p_c2_str)
            convert_kmin_in_element(p._p)
        elif p.text.startswith("Về RQ2:"):
            item2_updates += replace_text_in_paragraph_runs(
                p,
                "35,24% so với 21,43% ở Lát cắt 1; 30,23% so với 0,00% ở Lát cắt 2",
                "35,71% so với 21,43% ở Lát cắt 1; 32,56% so với 0,00% ở Lát cắt 2",
            )

    # PL.B Row 28
    for t in doc.tables:
        if t.rows[0].cells[0].text.strip() == "Dòng":
            for r in t.rows:
                if r.cells[0].text.strip() == "28":
                    for p in r.cells[2].paragraphs:
                        item2_updates += replace_text_in_paragraph_runs(
                            p,
                            "C5-v2 vs C4: p=0,00001",
                            "C5 Single-Pass vs C4: p=0,00001",
                        )
    stats["item2_tier2_sp_updates"] = item2_updates

    # ------------------------------------------------------------------
    # ITEM 9b & 9c: "cột Chunks TB" -> "cột Avg k"; Bảng 4.10 caption + TC
    # ------------------------------------------------------------------
    item9_updates = 0
    for p in doc.paragraphs:
        if "cột Chunks TB" in p.text:
            item9_updates += replace_text_in_paragraph_runs(p, "cột Chunks TB", "cột Avg k")
        if "Đối chiếu cấu hình đóng băng C9" in p.text and "với C1–C6" in p.text:
            item9_updates += replace_text_in_paragraph_runs(p, "với C1–C6", "với các cấu hình đối chứng chính (C2–C5)")
            if p.style and p.style.name == "CaptionBang":
                if replace_text_in_instr_runs(p, "với C1–C6", "với các cấu hình đối chứng chính (C2–C5)"):
                    item9_updates += 1
    stats["item9_bc_updates"] = item9_updates

    # ------------------------------------------------------------------
    # ITEM 10: Repeated title P[298], punctuation P[210]/P[302], P[183], 36,7%, double spaces
    # ------------------------------------------------------------------
    item10_updates = 0
    for p in doc.paragraphs:
        # P[298]: remove duplicated leading "Bước B1: Thăm dò nhanh tín hiệu kép [oMath]. "
        if p.text.startswith("Bước B1: Thăm dò nhanh tín hiệu kép") and "Với một truy vấn" in p.text:
            # Remove children before the run containing "Với một truy vấn"
            for child in list(p._p):
                if child.tag == qn("w:pPr"):
                    continue
                txt = "".join(t.text or "" for t in child.findall(".//" + qn("w:t")))
                if "Với một truy vấn" in txt:
                    # Strip leading ". " or space before "Với"
                    for t_el in child.findall(".//" + qn("w:t")):
                        if t_el.text and "Với một truy vấn" in t_el.text:
                            idx_v = t_el.text.find("Với một truy vấn")
                            t_el.text = t_el.text[idx_v:]
                            t_el.set(XML_SPACE, "preserve")
                    break
                p._p.remove(child)
            item10_updates += 1

        if "(Acc / 100 Prompt Tok, đồng thời" in p.text:
            item10_updates += replace_text_in_paragraph_runs(p, "(Acc / 100 Prompt Tok, đồng thời", "(Acc / 100 Prompt Tok), đồng thời")

        if p.text.startswith("BỎ QUA (SKIP") and p.text.endswith("(đưa ra quyết định ở Tầng 1)"):
            item10_updates += replace_text_in_paragraph_runs(p, "(đưa ra quyết định ở Tầng 1)", "(đưa ra quyết định ở Tầng 1).")

        if "như HEMA [5] hay kiến trúc của Microsoft [12]" in p.text:
            item10_updates += replace_text_in_paragraph_runs(
                p,
                "như HEMA [5] hay kiến trúc của Microsoft [12]",
                "như Ahn (HEMA) [5] hay Kerestecioglu et al. [12]",
            )

        if "cắt giảm 36,6% lượng prompt tokens so với C2" in p.text:
            item10_updates += replace_text_in_paragraph_runs(p, "36,6%", "36,7%")
        if "tương đương 36,66%" in p.text:
            item10_updates += replace_text_in_paragraph_runs(p, "36,66%", "36,7%")
        if "để tiết kiệm 36,6% prompt tokens" in p.text:
            item10_updates += replace_text_in_paragraph_runs(p, "36,6%", "36,7%")

    stats["item10_editorial_fixes"] = item10_updates

    # ------------------------------------------------------------------
    # ITEM 11: Replace code identifiers / file paths in main body (Chapters 3–5, before PHỤ LỤC)
    # ------------------------------------------------------------------
    item11_hits = 0
    body_code_subs = [
        ("lưu tại thư mục data/benchmark_dev_store (788 traces)", "lưu tại kho dữ liệu chuẩn hóa của tập Dev (788 traces, xem Phụ lục C)"),
        ("5.094 traces tại data/benchmark_stage_c_store", "5.094 traces thuộc tệp dữ liệu chuẩn hóa của Lát cắt 1 (xem Phụ lục C)"),
        ("49.386 traces tại data/benchmark_longmemeval_store", "49.386 traces bổ sung của Lát cắt 1 (xem Phụ lục C)"),
        ("(data/benchmark_longmemeval_cut2_store)", "(tệp dữ liệu chuẩn hóa của Lát cắt 2, xem Phụ lục C)"),
        ("(data/stage_c_judge_sanity_check_sheet.md)", "(bảng đối chứng kiểm tra chéo trọng tài, xem Phụ lục C)"),
        ("(scipy.stats.binomtest với các tham số b và c)", "(kiểm định nhị thức chính xác — Exact Binomial Test — với các tham số b và c)"),
        ("trong hàm build_ta_are_prompt() ban đầu", "trong hàm khởi tạo câu lệnh trọng tài ban đầu"),
        ("bằng tham số prompt_lang", "bằng tham số ngôn ngữ câu lệnh"),
        ("(prompt_lang = en)", "(chế độ đồng bộ tiếng Anh)"),
        ("cập nhật GeminiArbitratorClient sang cơ chế Fail-Fast (ném RuntimeError dừng tiến trình", "cập nhật module gọi trọng tài Tầng 2 sang cơ chế Fail-Fast (ném ngoại lệ dừng thực thi"),
        ("hàm truncate_adaptive_k bị gọi lặp", "hàm cắt đuôi hậu truy xuất Adaptive-k bị gọi lặp"),
        ("; semantic_gists_retrieved = 0)", "; số bản ghi ngữ nghĩa được truy xuất bằng 0)"),
        ("(semantic_gists_retrieved = 0)", "(số bản ghi ngữ nghĩa được truy xuất bằng 0)"),
        ("chế độ TargetMemoryStore.BOTH", "chế độ truy xuất đồng thời cả hai kho"),
        ("đọc phối hợp TargetMemoryStore.BOTH", "đọc phối hợp cả hai kho"),
        ("tệp nhật ký run1 chưa ghi nhận trường episodes_retrieved cho C3", "tệp nhật ký đợt đánh giá đầu tiên chưa ghi nhận số đoạn ký ức sự kiện được truy xuất cho C3"),
    ]
    for i, p in enumerate(doc.paragraphs):
        if p.style and p.style.name == "Heading 1" and p.text.strip() == "PHỤ LỤC":
            break
        for old_s, new_s in body_code_subs:
            if old_s in p.text:
                item11_hits += replace_text_in_paragraph_runs(p, old_s, new_s)

    # Also clean data/benchmark_* in T[6] (Bảng 3.1)
    t31 = doc.tables[6]
    t31_subs = [
        ("data/benchmark_dev_store (788 traces)", "Kho chuẩn hóa tập Dev (788 traces, xem Phụ lục C)"),
        ("data/benchmark_stage_c_store (5.094 traces) + data/benchmark_longmemeval_store (49.386 traces)", "Kho chuẩn hóa Lát cắt 1 (5.094 + 49.386 traces, xem Phụ lục C)"),
        ("data/benchmark_longmemeval_cut2_store (197.352 traces)", "Kho chuẩn hóa Lát cắt 2 (197.352 traces, xem Phụ lục C)"),
    ]
    for r in t31.rows:
        for c in r.cells:
            for p in c.paragraphs:
                for old_s, new_s in t31_subs:
                    if old_s in p.text:
                        item11_hits += replace_text_in_paragraph_runs(p, old_s, new_s)
    stats["item11_code_ids_hidden"] = item11_hits

    # ------------------------------------------------------------------
    # ITEM 12: Split Mục 3.5 #2 into 2 concise paragraphs (remove duplicate +0,22/+0,25)
    # ------------------------------------------------------------------
    item12_split = False
    for p in doc.paragraphs:
        if "Biến nhiễu ngôn ngữ (Language Priming Confounder)" in p.text:
            # Remove redundant parenthetical in part (b)
            replace_text_in_paragraph_runs(
                p,
                " (tác động ước lượng gián tiếp +0,22 điểm phần trăm ở Lát cắt 1 và +0,25 điểm phần trăm ở Lát cắt 2)",
                "",
            )
            # Split at "Cần làm rõ rằng toàn bộ các bảng kết quả chính"
            split_marker = "Cần làm rõ rằng toàn bộ các bảng kết quả chính"
            full_t = p.text
            idx_sp = full_t.find(split_marker)
            if idx_sp > 0:
                second_half = full_t[idx_sp:].strip()
                # Remove second_half from p
                replace_text_in_paragraph_runs(p, " " + second_half, "")
                # Insert new paragraph right after p with second_half & restore K_min subscript
                second_half_k = second_half.replace("Adaptive-k (Kmin = 3)", "Adaptive-k (K_min = 3)")
                new_p2 = make_paragraph_like(p, second_half_k)
                convert_kmin_in_element(new_p2)
                p._p.addnext(new_p2)
                item12_split = True
            break
    stats["item12_m35_split"] = item12_split

    # ------------------------------------------------------------------
    # ITEM 10 (final pass): Clean ALL double spaces ("  " -> " ") in main text runs
    # ------------------------------------------------------------------
    double_spaces_cleaned = 0
    for i, p in enumerate(doc.paragraphs):
        if p.style and p.style.name == "Heading 1" and p.text.strip() == "PHỤ LỤC":
            break
        # Collapse double spaces inside each visible w:t node
        for r in p._p.findall(".//" + qn("w:r")):
            if r.find(qn("w:instrText")) is not None or r.find(qn("w:fldChar")) is not None:
                continue
            t_el = r.find(qn("w:t"))
            if t_el is not None and t_el.text and "  " in t_el.text:
                new_t = re.sub(r" {2,}", " ", t_el.text)
                if new_t != t_el.text:
                    t_el.text = new_t
                    t_el.set(XML_SPACE, "preserve")
                    double_spaces_cleaned += 1
        # Also collapse boundary double spaces across adjacent runs
        t_nodes = [
            r.find(qn("w:t"))
            for r in p._p.findall(qn("w:r"))
            if r.find(qn("w:instrText")) is None and r.find(qn("w:fldChar")) is None and r.find(qn("w:t")) is not None
        ]
        for k in range(len(t_nodes) - 1):
            a, b_n = t_nodes[k], t_nodes[k + 1]
            if a.text and b_n.text and a.text.endswith(" ") and b_n.text.startswith(" "):
                b_n.text = b_n.text.lstrip(" ")
                b_n.set(XML_SPACE, "preserve")
                double_spaces_cleaned += 1

    stats["item10_double_spaces_cleaned"] = double_spaces_cleaned

    # Save
    doc.save(str(TARGET_DOCX))
    print(f"[Saved] {TARGET_DOCX} ({TARGET_DOCX.stat().st_size:,} bytes)")
    for k, v in stats.items():
        print(f"  {k}: {v}")

    # ------------------------------------------------------------------
    # POST-SAVE VERIFICATION
    # ------------------------------------------------------------------
    print("\n=== POST-SAVE VERIFICATION ===")
    vdoc = docx.Document(str(TARGET_DOCX))

    rem_e6 = sum(
        1 for t in vdoc.tables
        if any(
            (shd.get(qn("w:fill")) or "").upper() == "E6E6E6"
            for r in t.rows for c in r.cells
            for shd in c._tc.findall(qn("w:tcPr") + "/" + qn("w:shd"))
        )
    )
    tc_h = tc_b = seq_cnt = 0
    for p in vdoc.paragraphs:
        joined_instr = "".join(it.text or "" for it in p._p.findall(".//" + qn("w:instrText")))
        if " TC " in joined_instr and "\\f H" in joined_instr:
            tc_h += 1
        if " TC " in joined_instr and "\\f B" in joined_instr:
            tc_b += 1
        if "SEQ " in joined_instr:
            seq_cnt += 1

    blue_caps = 0
    for p in vdoc.paragraphs:
        if p.style and p.style.name in ("CaptionHinh", "CaptionBang"):
            for r in p._p.findall(qn("w:r")):
                if r.find(qn("w:fldChar")) is not None or r.find(qn("w:instrText")) is not None:
                    continue
                rPr = r.find(qn("w:rPr"))
                c_el = rPr.find(qn("w:color")) if rPr is not None else None
                if c_el is not None and (c_el.get(qn("w:val")) != "000000" or c_el.get(qn("w:themeColor")) is not None):
                    blue_caps += 1

    bm_names = {
        bm.get(qn("w:name"))
        for bm in vdoc.element.body.findall(".//" + qn("w:bookmarkStart"))
        if bm.get(qn("w:name"), "").startswith("ref_")
    }
    ref_links = [
        hl for hl in vdoc.element.body.findall(".//" + qn("w:hyperlink"))
        if (hl.get(qn("w:anchor")) or "").startswith("ref_")
    ]

    rem_dbl = 0
    for p in vdoc.paragraphs:
        if p.style and p.style.name == "Heading 1" and p.text.strip() == "PHỤ LỤC":
            break
        # Check visible text runs only (excluding OMML math spacing)
        vis = "".join(
            r.find(qn("w:t")).text or ""
            for r in p._p.findall(qn("w:r"))
            if r.find(qn("w:instrText")) is None and r.find(qn("w:fldChar")) is None and r.find(qn("w:t")) is not None
        )
        if "  " in vis:
            rem_dbl += 1

    # Check OMML status of Mục 2.2.2 formula
    omml_222 = 0
    for p in vdoc.paragraphs:
        if "lần lượt biểu thị tầm quan trọng trước và sau" in p.text:
            omml_222 = len(p._p.findall(".//" + M_NS + "oMath"))
            break

    print(f"Valid docx reopened! paragraphs={len(vdoc.paragraphs)}, tables={len(vdoc.tables)}")
    print(f"Bookmarks ref_1..ref_27: {len(bm_names)}/27, ref hyperlinks: {len(ref_links)}")
    print(f"TC fields: {tc_h} H + {tc_b} B (expected 4 + 22), SEQ fields: {seq_cnt} (expected 0)")
    print(f"Blue caption runs: {blue_caps} (expected 0), Tables #E6E6E6: {rem_e6} (expected 0)")
    print(f"Remaining double-space paragraphs in main text: {rem_dbl}")
    print(f"OMML equations in Mục 2.2.2 formula paragraph: {omml_222} (expected > 0)")

    assert len(bm_names) == 27
    assert len(ref_links) == 152
    assert tc_h == 4 and tc_b == 22 and seq_cnt == 0
    assert blue_caps == 0 and rem_e6 == 0 and omml_222 > 0
    assert item12_split
    print("\nALL PHASE 11 EXTENDED ASSERTIONS PASSED!")


if __name__ == "__main__":
    main()
