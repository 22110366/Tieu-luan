"""
Script: scratch/patch_docx_phase3.py
Pha 3: Hoàn thiện toàn diện file Word chính thức trước khi xuất PDF nộp GVHD:
  1. Vá 5 lỗi sót sau Pha 2 (lặp số Phần 3, Bảng 4.5, 39/39->41/41, Bảng 3.2, Bảng PL.B, trang trắng thừa)
  2. Sửa Phiếu nhận xét GVHD & GVPB (Giáo viên -> Giảng viên, chỉnh cột Quốc hiệu/Trường không rớt chữ)
  3. Quét sạch 100% in đậm thừa trong các đoạn biện luận (Mở đầu -> Kết luận)
  4. Đồng nhất cách gọi nguồn trích dẫn IEEE theo tên tác giả (bảo toàn 100% 27 Bookmark & 155 Hyperlink)
  5. Chuẩn hóa ký hiệu toán học (subscript thật) & lỗi viết hoa giữa câu
  6. Căn lại độ rộng cột & cỡ chữ cho TẤT CẢ các bảng (autofit=False, 15.5 cm, chống vỡ chữ/số)
  7. Thay thế trực tiếp ảnh Hình 2.1 (rId14) và Hình 4.1 (rId16) bằng bản vẽ 300 DPI mới
  8. Đồng bộ & cô đọng Mục lục, Danh mục bảng biểu
"""

from __future__ import annotations

import os
import re
import sys
from copy import deepcopy
from typing import Dict, List, Optional, Tuple

from docx import Document
from docx.oxml import OxmlElement
from docx.shared import Cm, Pt
from lxml import etree

sys.stdout.reconfigure(encoding="utf-8")

BACKUP = r"C:\ncTLCN\draft_v2\22110366_BACKUP_BEFORE_PHASE3_FINAL_POLISH.docx"
TARGET = r"C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx"
FIG_2_1 = r"C:\ncTLCN\draft_v2\figures\fig_2_1_architecture_v3.png"
FIG_4_1 = r"C:\ncTLCN\draft_v2\figures\fig_4_1_pareto_cut1.png"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
XML_NS = "http://www.w3.org/XML/1998/namespace"
NS = {"w": W_NS, "m": M_NS}
W = f"{{{W_NS}}}"


def xp(el, expr):
    return etree._Element.xpath(el, expr, namespaces=NS)


def set_t_text(t_el, text: str) -> None:
    t_el.text = text
    if text and (text[0].isspace() or text[-1].isspace()):
        t_el.set(f"{{{XML_NS}}}space", "preserve")
    elif f"{{{XML_NS}}}space" in t_el.attrib:
        del t_el.attrib[f"{{{XML_NS}}}space"]


def get_text_segments(p_el):
    segments, cur = [], []

    def flush():
        nonlocal cur
        if cur:
            segments.append(cur)
            cur = []

    for child in p_el:
        tag = etree.QName(child).localname
        if tag == "r":
            for sub in child:
                stag = etree.QName(sub).localname
                if stag == "t":
                    cur.append(sub)
                elif stag in ("br", "cr", "tab", "drawing", "pict", "object", "sym"):
                    flush()
        elif tag in ("bookmarkStart", "bookmarkEnd", "proofErr", "pPr", "permStart", "permEnd"):
            continue
        else:
            flush()
    flush()
    return segments


def replace_in_p_safe(p_el, old: str, new: str) -> int:
    if not old or old == new:
        return 0
    count = 0
    for seg in get_text_segments(p_el):
        search_from = 0
        while True:
            texts = [t.text or "" for t in seg]
            joined = "".join(texts)
            pos = joined.find(old, search_from)
            if pos == -1:
                break
            end = pos + len(old)
            cum = 0
            si = ei = None
            so = eo = 0
            for idx, txt in enumerate(texts):
                nxt = cum + len(txt)
                if si is None and pos < nxt:
                    si, so = idx, pos - cum
                if si is not None and end <= nxt:
                    ei, eo = idx, end - cum
                    break
                cum = nxt
            if si is None or ei is None:
                break
            if si == ei:
                t = texts[si]
                set_t_text(seg[si], t[:so] + new + t[eo:])
            else:
                set_t_text(seg[si], texts[si][:so] + new)
                for mid in range(si + 1, ei):
                    set_t_text(seg[mid], "")
                set_t_text(seg[ei], texts[ei][eo:])
            search_from = pos + len(new)
            count += 1
    return count


def make_run(text: str, bold: bool = False, italic: bool = False, subscript: bool = False, rPr_template=None):
    r = OxmlElement("w:r")
    if rPr_template is not None:
        rPr = deepcopy(rPr_template)
        for tag in ("b", "bCs", "i", "iCs", "vertAlign"):
            for old_el in rPr.findall(W + tag):
                rPr.remove(old_el)
    else:
        rPr = OxmlElement("w:rPr")
        rFonts = OxmlElement("w:rFonts")
        for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
            rFonts.set(W + attr, "Times New Roman")
        rPr.append(rFonts)
    if bold:
        rPr.append(OxmlElement("w:b"))
    if italic:
        rPr.append(OxmlElement("w:i"))
    if subscript:
        va = OxmlElement("w:vertAlign")
        va.set(W + "val", "subscript")
        rPr.append(va)
    r.append(rPr)
    t = OxmlElement("w:t")
    set_t_text(t, text)
    r.append(t)
    return r


def replace_with_subscript_in_p(p_el, pattern_str: str, base_txt: str, sub_txt: str) -> int:
    """Replace literal `pattern_str` in direct w:r children with `base_txt` + subscript `sub_txt`."""
    replaced = 0
    for r in list(p_el):
        if etree.QName(r).localname != "r":
            continue
        if xp(r, ".//w:drawing | .//w:br | .//w:tab"):
            continue
        ts = xp(r, "./w:t")
        if len(ts) != 1:
            continue
        txt = ts[0].text or ""
        if pattern_str not in txt:
            continue
        rPr_tpl = deepcopy(r.find(W + "rPr")) if r.find(W + "rPr") is not None else None
        is_b = rPr_tpl is not None and rPr_tpl.find(W + "b") is not None
        is_i = rPr_tpl is not None and rPr_tpl.find(W + "i") is not None
        parts = txt.split(pattern_str)
        anchor = r
        new_nodes = []
        for idx, part in enumerate(parts):
            if part:
                new_nodes.append(make_run(part, bold=is_b, italic=is_i, rPr_template=rPr_tpl))
            if idx < len(parts) - 1:
                new_nodes.append(make_run(base_txt, bold=is_b, italic=is_i, rPr_template=rPr_tpl))
                new_nodes.append(make_run(sub_txt, bold=is_b, italic=is_i, subscript=True, rPr_template=rPr_tpl))
                replaced += 1
        for node in new_nodes:
            anchor.addnext(node)
            anchor = node
        r.getparent().remove(r)
    return replaced


def set_cell_text_clean(cell, text: str) -> None:
    p_el = cell.paragraphs[0]._p
    fr = p_el.find(W + "r")
    rPr_tpl = deepcopy(fr.find(W + "rPr")) if (fr is not None and fr.find(W + "rPr") is not None) else None
    pPr = p_el.find(W + "pPr")
    for ch in list(p_el):
        if ch is not pPr:
            p_el.remove(ch)
    is_b = rPr_tpl is not None and rPr_tpl.find(W + "b") is not None
    p_el.append(make_run(text, bold=is_b, rPr_template=rPr_tpl))
    for extra in cell.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)


def format_table_widths(tbl, widths_cm: List[float], font_pt: float = 9.5, pad_lr_twips: int = 45, pad_tb_twips: int = 40) -> None:
    """Apply fixed table layout (autofit=False), exact column widths in Cm, compact margins, and clean font size."""
    tbl.autofit = False
    tblPr = tbl._tbl.find(W + "tblPr")
    if tblPr is None:
        tblPr = OxmlElement("w:tblPr")
        tbl._tbl.insert(0, tblPr)

    # Fixed layout
    for old_l in tblPr.findall(W + "tblLayout"):
        tblPr.remove(old_l)
    lay = OxmlElement("w:tblLayout")
    lay.set(W + "type", "fixed")
    tblPr.append(lay)

    # Total width
    widths_twips = [int(round(w * 567.0)) for w in widths_cm]
    for old_w in tblPr.findall(W + "tblW"):
        tblPr.remove(old_w)
    tw = OxmlElement("w:tblW")
    tw.set(W + "w", str(sum(widths_twips)))
    tw.set(W + "type", "dxa")
    tblPr.append(tw)

    # Compact cell margins
    for old_m in tblPr.findall(W + "tblCellMar"):
        tblPr.remove(old_m)
    cm = OxmlElement("w:tblCellMar")
    for side, val in (("top", pad_tb_twips), ("bottom", pad_tb_twips), ("left", pad_lr_twips), ("right", pad_lr_twips)):
        m = OxmlElement(f"w:{side}")
        m.set(W + "w", str(val))
        m.set(W + "type", "dxa")
        cm.append(m)
    tblPr.append(cm)

    # Update tblGrid
    old_grid = tbl._tbl.find(W + "tblGrid")
    if old_grid is not None:
        tbl._tbl.remove(old_grid)
    new_grid = OxmlElement("w:tblGrid")
    for w_tw in widths_twips:
        gc = OxmlElement("w:gridCol")
        gc.set(W + "w", str(w_tw))
        new_grid.append(gc)
    tblPr.addnext(new_grid)

    half_pt = str(int(round(font_pt * 2)))
    for ri, row in enumerate(tbl.rows):
        # Ensure cantSplit & tblHeader on row 0
        trPr = row._tr.find(W + "trPr")
        if trPr is None:
            trPr = OxmlElement("w:trPr")
            row._tr.insert(0, trPr)
        if trPr.find(W + "cantSplit") is None:
            trPr.append(OxmlElement("w:cantSplit"))
        if ri == 0 and trPr.find(W + "tblHeader") is None:
            trPr.append(OxmlElement("w:tblHeader"))

        for ci, cell in enumerate(row.cells):
            if ci >= len(widths_twips):
                continue
            tcPr = cell._tc.find(W + "tcPr")
            if tcPr is None:
                tcPr = OxmlElement("w:tcPr")
                cell._tc.insert(0, tcPr)
            for old_cw in tcPr.findall(W + "tcW"):
                tcPr.remove(old_cw)
            tcW = OxmlElement("w:tcW")
            tcW.set(W + "w", str(widths_twips[ci]))
            tcW.set(W + "type", "dxa")
            tcPr.append(tcW)

            for p in cell.paragraphs:
                for r in xp(p._p, ".//w:r"):
                    rPr = r.find(W + "rPr")
                    if rPr is None:
                        rPr = OxmlElement("w:rPr")
                        r.insert(0, rPr)
                    for tag in ("sz", "szCs"):
                        for old_s in rPr.findall(W + tag):
                            rPr.remove(old_s)
                        s = OxmlElement(f"w:{tag}")
                        s.set(W + "val", half_pt)
                        rPr.append(s)


def main():
    assert os.path.exists(BACKUP), f"Backup missing: {BACKUP}"
    doc = Document(BACKUP)
    stats = {}

    # =========================================================================
    # ITEM 1 — VÁ 5 LỖI SÓT SAU PHA 2
    # =========================================================================
    # 1a. Lặp số tiêu đề Phần 3 (có sẵn <w:numPr> nên bỏ "1. ", "2. ", "3. ")
    c_p3_fix = 0
    for p in doc.paragraphs:
        if p.style.name == "Heading 2" and xp(p._p, "./w:pPr/w:numPr"):
            for prefix, clean in [("1. Kết luận", "Kết luận"), ("2. Hạn chế", "Hạn chế"), ("3. Hướng phát triển", "Hướng phát triển")]:
                if p.text.strip() == prefix:
                    c_p3_fix += replace_in_p_safe(p._p, prefix, clean)
    stats["item1_p3_headings_fixed"] = c_p3_fix

    # 1b. Đồng bộ Bảng 4.5 (T13): dòng ΔAcc mẫu ghép cặp (C5 - C4)
    t13 = doc.tables[13]
    for ri, row in enumerate(t13.rows):
        if "ΔAcc" in row.cells[0].text or "ghép cặp" in row.cells[0].text:
            set_cell_text_clean(row.cells[1], "-1,35% (b=77, c=101)")
            set_cell_text_clean(row.cells[2], "-1,50% (b=27, c=33)")
            stats["item1_b45_row_updated"] = ri

    # 1c. Đổi 39/39 -> 41/41 ở Mục 3.3, Đề cương/Kế hoạch thực hiện (toàn bộ văn bản & bảng)
    c_39 = 0
    for p in doc.paragraphs:
        c_39 += replace_in_p_safe(p._p, "39/39", "41/41")
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                for cp in c.paragraphs:
                    c_39 += replace_in_p_safe(cp._p, "39/39", "41/41")
    stats["item1_39_to_41"] = c_39

    # 1d. Xóa (dual_memory_agent.py L761–774, ...) khỏi ô C3 trong Bảng 3.2 (T7)
    t7 = doc.tables[7]
    c_b32 = 0
    for r in t7.rows:
        for c in r.cells:
            for cp in c.paragraphs:
                c_b32 += replace_in_p_safe(cp._p, " (dual_memory_agent.py L761–774, s_i ≥ α·s_1)", " (s_i ≥ α · s_1)")
                c_b32 += replace_in_p_safe(cp._p, "dual_memory_agent.py L761–774, ", "")
                c_b32 += replace_in_p_safe(cp._p, "(dual_memory_agent.py L761–774)", "")
    stats["item1_b32_code_removed"] = c_b32

    # 1e. Caption Bảng PL.B (43 dòng -> 46 dòng) + Dòng 31 Bảng PL.B & Kế hoạch thực hiện (bỏ "dừng/đóng C7-Jev")
    c_plb_cap = 0
    for p in doc.paragraphs:
        c_plb_cap += replace_in_p_safe(p._p, "cơ sở khoa học (43 dòng)", "cơ sở khoa học (46 dòng)")
    stats["item1_plb_cap_fixed"] = c_plb_cap

    t2 = doc.tables[2]  # Kế hoạch thực hiện
    for r in t2.rows:
        for c in r.cells:
            for cp in c.paragraphs:
                replace_in_p_safe(cp._p, ", đóng C7-Jev.", ", xác lập ranh giới phạm vi TLCN.")
                replace_in_p_safe(cp._p, "đóng C7-Jev", "xác lập ranh giới phạm vi TLCN")
    t26 = next(t for t in doc.tables if len(t.rows[0].cells) >= 2 and "Nội dung quyết định thiết kế" in t.rows[0].cells[1].text)
    if len(t26.rows) > 31 and "C7-Jev" in t26.rows[31].cells[1].text:
        set_cell_text_clean(t26.rows[31].cells[1], "Bảo lưu phạm vi TLCN, chuyển hướng đồ thị đa quan hệ sang Hướng phát triển")
        set_cell_text_clean(t26.rows[31].cells[3], "Đã bảo lưu cho KLTN")

    # 1f. Xóa trang trắng thừa:
    # - Xóa đoạn trống chứa <w:br w:type="page"/> ngay sau section break Bìa ([P20])
    # - Đặt pageBreakBefore="0" cho LỜI CẢM ƠN (sau sect break [P66]) và PHẦN 1: MỞ ĐẦU (sau sect break [P196])
    c_blank = 0
    body_children = list(doc.element.body)
    for i, el in enumerate(body_children):
        if etree.QName(el).localname != "p":
            continue
        has_sect = bool(xp(el, "./w:pPr/w:sectPr"))
        if has_sect and i + 1 < len(body_children):
            nxt = body_children[i + 1]
            if etree.QName(nxt).localname == "p":
                nxt_txt = "".join(xp(nxt, ".//w:t/text()")).strip()
                if not nxt_txt and xp(nxt, ".//w:br[@w:type='page']"):
                    nxt.getparent().remove(nxt)
                    c_blank += 1
                else:
                    pPr = nxt.find(W + "pPr")
                    if pPr is None:
                        pPr = OxmlElement("w:pPr")
                        nxt.insert(0, pPr)
                    for old_pbb in pPr.findall(W + "pageBreakBefore"):
                        pPr.remove(old_pbb)
                    pbb = OxmlElement("w:pageBreakBefore")
                    pbb.set(W + "val", "0")
                    pPr.append(pbb)
                    c_blank += 1
    stats["item1_blank_pages_fixed"] = c_blank

    # =========================================================================
    # ITEM 2 — SỬA PHIẾU NHẬN XÉT GVHD & GVPB (GIÁO VIÊN -> GIẢNG VIÊN + CỘT)
    # =========================================================================
    c_gv = 0
    for p in doc.paragraphs:
        c_gv += replace_in_p_safe(p._p, "GIÁO VIÊN", "GIẢNG VIÊN")
        c_gv += replace_in_p_safe(p._p, "Giáo viên", "Giảng viên")
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                for cp in c.paragraphs:
                    c_gv += replace_in_p_safe(cp._p, "GIÁO VIÊN", "GIẢNG VIÊN")
                    c_gv += replace_in_p_safe(cp._p, "Giáo viên", "Giảng viên")
    stats["item2_giao_vien_to_giang_vien"] = c_gv

    # Fix T0 and T1 (Quốc hiệu & Trường/Khoa headers on both Phiếu nhận xét)
    for ti in (0, 1):
        format_table_widths(doc.tables[ti], [7.2, 8.3], font_pt=10.5, pad_lr_twips=30, pad_tb_twips=30)

    # =========================================================================
    # ITEM 3 — QUÉT SẠCH 100% IN ĐẬM THỪA TRONG ĐOẠN BIỆN LUẬN (PHẦN 1 -> PHẦN 3)
    # =========================================================================
    in_prose = False
    bold_runs_cleared = 0
    for p in doc.paragraphs:
        t = p.text.strip()
        if p.style.name == "Heading 1" and t == "PHẦN 1: MỞ ĐẦU":
            in_prose = True
            continue
        if p.style.name == "Heading 1" and t == "TÀI LIỆU THAM KHẢO":
            in_prose = False
            break
        if not in_prose:
            continue
        # Skip Headings, Captions (Bảng/Hình), and empty paragraphs
        if p.style.name.startswith("Heading"):
            continue
        if t.startswith("Bảng ") or t.startswith("Hình "):
            continue
        if not t:
            continue

        # Check if this is a structured branch bullet in Mục 6 Bố cục báo cáo (starts with "- " or "+ " and has short label before ":")
        keep_leading_label = t.startswith("- ") or t.startswith("+ ")
        passed_colon = False
        for r in xp(p._p, ".//w:r"):
            # Do not touch runs inside m:oMath
            if r.getparent() is not None and etree.QName(r.getparent()).namespace == M_NS:
                continue
            rtxt = "".join(xp(r, "./w:t/text()"))
            rPr = r.find(W + "rPr")
            if keep_leading_label and not passed_colon:
                if ":" in rtxt:
                    passed_colon = True
                continue
            if rPr is not None:
                b_els = rPr.findall(W + "b") + rPr.findall(W + "bCs")
                if b_els:
                    for b in b_els:
                        rPr.remove(b)
                    bold_runs_cleared += 1
    stats["item3_bold_runs_cleared"] = bold_runs_cleared

    # =========================================================================
    # ITEM 4 — ĐỒNG NHẤT TRÍCH DẪN IEEE THEO TÊN TÁC GIẢ (BẢO TOÀN HYPERLINK)
    # =========================================================================
    # Map anchor -> list of (old_suffix_before_hyperlink, new_suffix_before_hyperlink)
    # Carefully avoids double-adding author names if already present!
    cite_rules: Dict[str, List[Tuple[str, str]]] = {
        "ref_5": [
            ("của HEMA ", "của Ahn (HEMA) "),
            ("như HEMA ", "như Ahn (HEMA) "),
            ("HEMA ", "Ahn (HEMA) "),
        ],
        "ref_6": [
            ("trong The Magnitude Mirage ", "trong Holdcroft et al. (The Magnitude Mirage) "),
            ("The Magnitude Mirage ", "Holdcroft et al. (The Magnitude Mirage) "),
        ],
        "ref_7": [
            ("Self-RAG ", "Asai et al. (Self-RAG) "),
        ],
        "ref_8": [
            ("FLARE ", "Jiang et al. (FLARE) "),
        ],
        "ref_9": [
            ("Adaptive-RAG ", "Jeong et al. (Adaptive-RAG) "),
        ],
        "ref_12": [
            ("của Microsoft Research ", "của Kerestecioglu et al. (Microsoft Research) "),
        ],
        "ref_13": [
            ("CraniMem ", "Mody et al. (CraniMem) "),
        ],
        "ref_14": [
            ("FluxMem ", "Lu et al. (FluxMem) "),
        ],
        "ref_15": [
            ("FrugalGPT ", "Chen et al. (FrugalGPT) "),
        ],
        "ref_16": [
            ("Judge, Retrieve, or Abstain ", "Badshah et al. (Judge, Retrieve, or Abstain) "),
        ],
        "ref_17": [
            ("Beyond Self-Knowledge ", "Sah et al. (Beyond Self-Knowledge) "),
        ],
        "ref_18": [
            ("Khảo sát Định lượng độ bất định (UQ Survey) ", "Lin et al. (UQ Survey) "),
        ],
        "ref_21": [
            ("giải thuật Adaptive-k ", "giải thuật Adaptive-k của Taguchi et al. "),
            ("Adaptive-k ", "Taguchi et al. (Adaptive-k) "),
        ],
        "ref_22": [
            ("SmartSearch ", "Derehag et al. (SmartSearch) "),
        ],
        "ref_23": [
            ("trong TIGRAG ", "trong Bonifazi et al. (TIGRAG) "),
            ("từ TIGRAG ", "từ Bonifazi et al. (TIGRAG) "),
            ("TIGRAG ", "Bonifazi et al. (TIGRAG) "),
        ],
        "ref_24": [
            ("trong Nucleus Sampling ", "trong Holtzman et al. (Nucleus Sampling) "),
            ("Nucleus Sampling ", "Holtzman et al. (Nucleus Sampling) "),
        ],
        "ref_26": [
            ("cảnh báo EpiCache ", "cảnh báo của Kim et al. (EpiCache) "),
            ("EpiCache ", "Kim et al. (EpiCache) "),
        ],
    }

    author_already = {
        "ref_5": "Ahn", "ref_6": "Holdcroft", "ref_7": "Asai", "ref_8": "Jiang",
        "ref_9": "Jeong", "ref_12": "Kerestecioglu", "ref_13": "Mody", "ref_14": "Lu",
        "ref_15": "Chen", "ref_16": "Badshah", "ref_17": "Sah", "ref_18": "Lin",
        "ref_21": "Taguchi", "ref_22": "Derehag", "ref_23": "Bonifazi", "ref_24": "Holtzman",
        "ref_26": "Kim",
    }

    c_cite_norm = 0
    for p in doc.paragraphs:
        # Only normalize in body prose (from Phần 1 to before TLTK)
        children = list(p._p)
        for idx, ch in enumerate(children):
            if etree.QName(ch).localname != "hyperlink":
                continue
            anchor = ch.get(W + "anchor", "")
            if anchor not in cite_rules:
                continue
            # Look at the immediately preceding w:r
            if idx == 0:
                continue
            prev = children[idx - 1]
            if etree.QName(prev).localname != "r":
                continue
            ts = xp(prev, "./w:t")
            if not ts:
                continue
            t_el = ts[-1]
            txt = t_el.text or ""
            # Skip if author surname already appears right before hyperlink
            if author_already[anchor] in txt[-45:]:
                continue
            for old_suf, new_suf in cite_rules[anchor]:
                if txt.endswith(old_suf):
                    set_t_text(t_el, txt[:-len(old_suf)] + new_suf)
                    c_cite_norm += 1
                    break
    stats["item4_citations_standardized"] = c_cite_norm

    # =========================================================================
    # ITEM 5 — CHUẨN HÓA KÝ HIỆU TOÁN HỌC (SUBSCRIPT) & LỖI VIẾT HOA GIỮA CÂU
    # =========================================================================
    c_cap = 0
    cap_fixes = [
        ("AI Agent, Khảo sát của Du", "AI Agent, khảo sát của Du"),
        ("vùng Độ tin cậy thấp", "vùng độ tin cậy thấp"),
        ("vùng Độ tin cậy cao", "vùng độ tin cậy cao"),
        ("Khả năng phân biệt", "khả năng phân biệt"),
        ("Ảo ảnh Độ lớn", "ảo ảnh độ lớn"),
        ("Ảo ảnh", "ảo ảnh"),
        ("Khoảng cách điểm số (Score Gap)", "khoảng cách điểm số (Score Gap)"),
        ("Khoảng cách điểm số ", "khoảng cách điểm số "),
        ("Thử nghiệm Không Tài liệu", "thử nghiệm không tài liệu"),
    ]
    for p in doc.paragraphs:
        if p.style.name.startswith("Heading"):
            continue
        for old, new in cap_fixes:
            if old == "Khoảng cách điểm số (Score Gap)" and p.text.strip().startswith(old):
                continue
            c_cap += replace_in_p_safe(p._p, old, new)
    stats["item5_capitalization_fixes"] = c_cap

    # Subscript normalization in body paragraphs (NOT headings/code tables)
    c_sub = 0
    sub_patterns = [
        ("k_min", "K", "min"),
        ("K_min", "K", "min"),
        ("τ_low", "τ", "low"),
        ("τ_high", "τ", "high"),
        ("δ_margin", "δ", "margin"),
        ("s_K", "s", "K"),
        ("s_1", "s", "1"),
        ("L_2", "L", "2"),
        ("chuẩn hóa L2", "chuẩn hóa L", "2"),
    ]
    in_body_sub = False
    for p in doc.paragraphs:
        if p.style.name == "Heading 1" and p.text.strip() == "PHẦN 1: MỞ ĐẦU":
            in_body_sub = True
        if p.style.name == "Heading 1" and p.text.strip() == "TÀI LIỆU THAM KHẢO":
            in_body_sub = False
        if not in_body_sub or p.style.name.startswith("Heading"):
            continue
        for pat, base, sub in sub_patterns:
            c_sub += replace_with_subscript_in_p(p._p, pat, base, sub)
    stats["item5_subscript_fixes"] = c_sub

    # =========================================================================
    # ITEM 6 — CĂN LẠI ĐỘ RỘNG CỘT CHO TẤT CẢ CÁC BẢNG (15.5 cm = printable A4)
    # =========================================================================
    # Compact long header labels in multi-column tables so ZERO single-letter wraps occur
    def patch_hdr(tbl, col_idx, new_txt):
        if tbl.rows and col_idx < len(tbl.rows[0].cells):
            set_cell_text_clean(tbl.rows[0].cells[col_idx], new_txt)

    # T4: Bảng 1.1 (8 cols)
    format_table_widths(doc.tables[4], [2.4, 1.75, 1.75, 1.85, 1.75, 1.85, 2.0, 2.15], font_pt=8.5, pad_lr_twips=35)
    # T2: Kế hoạch thực hiện (4 cols)
    format_table_widths(doc.tables[2], [2.0, 2.8, 6.2, 4.5], font_pt=9.5, pad_lr_twips=45)
    # T3: Danh mục từ viết tắt (3 cols)
    format_table_widths(doc.tables[3], [2.6, 6.4, 6.5], font_pt=10.0, pad_lr_twips=50)
    # T5: Bảng 2.1 (4 cols)
    format_table_widths(doc.tables[5], [3.2, 3.6, 4.7, 4.0], font_pt=9.5, pad_lr_twips=45)
    # T6: Bảng 3.1 (6 cols)
    format_table_widths(doc.tables[6], [2.1, 3.0, 2.6, 1.4, 3.6, 2.8], font_pt=9.0, pad_lr_twips=40)
    # T7: Bảng 3.2 (5 cols)
    format_table_widths(doc.tables[7], [1.4, 3.1, 4.3, 3.5, 3.2], font_pt=9.0, pad_lr_twips=40)
    # T8: Bảng 3.3 (6 cols)
    format_table_widths(doc.tables[8], [2.7, 1.4, 2.1, 2.1, 2.2, 5.0], font_pt=8.8, pad_lr_twips=35)

    # T9 (Bảng 4.1), T12 (Bảng 4.4), T18 (Bảng 4.10): 10 cols -> shorten headers cleanly + exact widths summing to 15.5 cm
    for ti in (9, 12, 18):
        t = doc.tables[ti]
        patch_hdr(t, 1, "Bootstrap Acc (Mean±Std [95% CI])")
        patch_hdr(t, 2, "F1")
        patch_hdr(t, 3, "K_avg")
        patch_hdr(t, 4, "Prompt Tok")
        patch_hdr(t, 5, "Gate Tok")
        patch_hdr(t, 6, "Tổng P+G")
        patch_hdr(t, 7, "Acc/ 100P")
        patch_hdr(t, 8, "Acc/ 100T")
        patch_hdr(t, 9, "Độ trễ (ms)")
        format_table_widths(t, [2.75, 3.25, 1.10, 0.95, 1.25, 1.05, 1.25, 1.15, 1.15, 1.60], font_pt=8.5, pad_lr_twips=28)

    # T10: Bảng 4.2 (8 cols)
    format_table_widths(doc.tables[10], [2.9, 1.35, 1.2, 1.2, 1.4, 2.4, 2.25, 2.8], font_pt=8.5, pad_lr_twips=32)
    # T11: Bảng 4.3 (9 cols)
    format_table_widths(doc.tables[11], [2.1, 4.1, 0.9, 1.4, 1.4, 1.4, 1.4, 1.4, 1.4], font_pt=8.5, pad_lr_twips=30)
    # T13: Bảng 4.5 (4 cols)
    format_table_widths(doc.tables[13], [3.8, 3.8, 3.8, 4.1], font_pt=9.5, pad_lr_twips=45)
    # T14: Bảng 4.6 (9 cols)
    format_table_widths(doc.tables[14], [3.3, 0.8, 1.3, 1.3, 1.3, 1.3, 1.3, 1.3, 3.6], font_pt=8.5, pad_lr_twips=30)
    # T15: Bảng 4.7 (10 cols)
    format_table_widths(doc.tables[15], [2.6, 1.35, 1.35, 1.35, 1.35, 1.35, 1.65, 1.5, 1.5, 1.5], font_pt=8.2, pad_lr_twips=28)
    # T16: Bảng 4.8 (11 cols)
    patch_hdr(doc.tables[16], 8, "Prompt Tok")
    format_table_widths(doc.tables[16], [2.2, 1.25, 1.2, 1.2, 1.1, 1.2, 1.2, 1.25, 1.55, 1.35, 2.0], font_pt=8.0, pad_lr_twips=24)
    # T17: Bảng 4.9 (12 cols)
    patch_hdr(doc.tables[17], 4, "Prompt Tok")
    patch_hdr(doc.tables[17], 11, "Pareto")
    format_table_widths(doc.tables[17], [1.6, 1.85, 1.1, 1.45, 1.35, 1.15, 1.1, 1.1, 1.1, 1.1, 1.05, 1.55], font_pt=7.8, pad_lr_twips=22)
    # T19: Bảng 4.11 (7 cols)
    patch_hdr(doc.tables[19], 2, "C9 thắng")
    patch_hdr(doc.tables[19], 3, "Đối chứng thắng")
    format_table_widths(doc.tables[19], [1.85, 2.8, 1.3, 1.6, 2.4, 2.25, 3.3], font_pt=8.5, pad_lr_twips=32)
    # T20: Bảng 4.12 (6 cols)
    format_table_widths(doc.tables[20], [3.9, 2.1, 2.1, 2.4, 2.5, 2.5], font_pt=9.0, pad_lr_twips=38)
    # T21: Bảng 4.13 (6 cols)
    format_table_widths(doc.tables[21], [2.0, 1.1, 3.2, 1.9, 2.1, 5.2], font_pt=8.5, pad_lr_twips=35)
    # T22: Bảng 4.14 (Controlled Empirical Probe, 9 cols — fix broken columns!)
    t22 = doc.tables[22]
    patch_hdr(t22, 0, "Mã")
    patch_hdr(t22, 3, "s1")
    patch_hdr(t22, 4, "Tầng/ Miền")
    patch_hdr(t22, 7, "Tok (C5/C6)")
    format_table_widths(t22, [0.85, 1.65, 2.95, 1.15, 1.25, 1.75, 2.00, 1.25, 2.65], font_pt=8.2, pad_lr_twips=26)
    # T26: Bảng PL.B (4 cols — widen Dòng col so "Dòng" never wraps)
    format_table_widths(t26, [1.15, 5.35, 5.60, 3.40], font_pt=8.8, pad_lr_twips=35)
    # T27, T28: Phụ lục C tables (3 cols)
    for ti in (27, 28):
        if ti < len(doc.tables):
            format_table_widths(doc.tables[ti], [3.4, 5.6, 6.5], font_pt=8.8, pad_lr_twips=38)

    stats["item6_tables_formatted"] = len(doc.tables)

    # =========================================================================
    # ITEM 7 — THAY THẾ TRỰC TIẾP ẢNH HÌNH 2.1 (rId14) VÀ HÌNH 4.1 (rId16)
    # =========================================================================
    with open(FIG_2_1, "rb") as f:
        doc.part.rels["rId14"].target_part._blob = f.read()
    with open(FIG_4_1, "rb") as f:
        doc.part.rels["rId16"].target_part._blob = f.read()
    stats["item7_figures_replaced"] = ["rId14 (Hình 2.1)", "rId16 (Hình 4.1)"]

    # =========================================================================
    # ITEM 8 — ĐỒNG BỘ & CÔ ĐỌNG MỤC LỤC + DANH MỤC BẢNG BIỂU
    # =========================================================================
    c_toc_compacted = 0
    for p in doc.paragraphs[:195]:
        if p.style.name.lower().startswith("toc"):
            replace_in_p_safe(p._p, "Phụ lục B. Tóm tắt Bảng truy vết cơ sở khoa học (43 dòng)", "Phụ lục B. Tóm tắt Bảng truy vết cơ sở khoa học (46 dòng)")
            pPr = p._p.find(W + "pPr")
            if pPr is None:
                pPr = OxmlElement("w:pPr")
                p._p.insert(0, pPr)
            for old_sp in pPr.findall(W + "spacing"):
                pPr.remove(old_sp)
            sp = OxmlElement("w:spacing")
            sp.set(W + "before", "0")
            sp.set(W + "after", "25")
            sp.set(W + "line", "255")  # ~1.06x compact
            sp.set(W + "lineRule", "auto")
            pPr.append(sp)
            for r in xp(p._p, ".//w:r"):
                rPr = r.find(W + "rPr")
                if rPr is None:
                    rPr = OxmlElement("w:rPr")
                    r.insert(0, rPr)
                for tag in ("sz", "szCs"):
                    for old_s in rPr.findall(W + tag):
                        rPr.remove(old_s)
                    s = OxmlElement(f"w:{tag}")
                    s.set(W + "val", "23")  # 11.5 pt compact
                    rPr.append(s)
            c_toc_compacted += 1
    stats["item8_toc_lines_compacted"] = c_toc_compacted

    # Add Bảng PL.C2 to Danh mục bảng biểu right after Bảng 4.14 if not yet present
    has_plc2_lot = any("Bảng PL.C2." in p.text for p in doc.paragraphs[:195])
    if not has_plc2_lot:
        for p in doc.paragraphs[:195]:
            if p.text.strip().startswith("Bảng 4.14."):
                p_new = OxmlElement("w:p")
                if p._p.find(W + "pPr") is not None:
                    p_new.append(deepcopy(p._p.find(W + "pPr")))
                fr = p._p.find(W + "r")
                rPr_lot = deepcopy(fr.find(W + "rPr")) if (fr is not None and fr.find(W + "rPr") is not None) else None
                p_new.append(make_run("Bảng PL.C2. Ánh xạ các cơ chế kỹ thuật với vị trí tệp mã nguồn và dòng lệnh", rPr_template=rPr_lot))
                p._p.addnext(p_new)
                break

    # Save target
    doc.save(TARGET)
    print(f"[SAVED] {TARGET} ({os.path.getsize(TARGET):,} bytes)")

    # =========================================================================
    # FINAL VERIFICATION
    # =========================================================================
    doc2 = Document(TARGET)
    root2 = doc2.element
    n_bms = len([n for n in xp(root2, "//w:bookmarkStart/@w:name") if n.startswith("ref_")])
    n_hls = len([a for a in xp(root2, "//w:hyperlink/@w:anchor") if a.startswith("ref_")])
    n_draw = len(xp(root2, ".//w:drawing"))
    n_omath = len(xp(root2, ".//m:oMath"))

    all_txt = "\n".join("".join(xp(p._p, ".//w:t/text() | .//m:t/text()")) for p in doc2.paragraphs)
    all_tbl = "\n".join("".join(xp(c._tc, ".//w:t/text() | .//m:t/text()")) for t in doc2.tables for r in t.rows for c in r.cells)

    print("\n================ PHASE 3 VERIFICATION REPORT ================")
    print(f"Valid docx reopened : paragraphs={len(doc2.paragraphs)}, tables={len(doc2.tables)}, oMath={n_omath}, drawings={n_draw}")
    print(f"IEEE Integrity      : bookmarks={n_bms}/27, internal_hyperlinks={n_hls}")
    for k, v in stats.items():
        print(f"  {k:32s}: {v}")
    print("\n--- Zero-Leftover Sanity Checks ---")
    for s in ["GIÁO VIÊN", "Giáo viên", "39/39", "1. 1. Kết luận", "dual_memory_agent.py L761", "Khảo sát của Du", "cơ sở khoa học (43 dòng)"]:
        print(f"  {s!r:32s} -> para={all_txt.count(s)}, tbl={all_tbl.count(s)}")


if __name__ == "__main__":
    main()
