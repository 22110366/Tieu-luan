"""
Script: scratch/patch_docx_phase3_hotfix.py
Vá nhanh 4 lỗi nhỏ cuối cùng (in-place) trên:
  draft_v2/22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx
"""

from __future__ import annotations

import os
import re
import sys
from copy import deepcopy

from docx import Document
from docx.oxml import OxmlElement
from lxml import etree

sys.stdout.reconfigure(encoding="utf-8")

TARGET = r"C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx"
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


def replace_in_p_safe(p_el, old: str, new: str) -> int:
    if not old or old == new:
        return 0
    count = 0
    for r in xp(p_el, "./w:r"):
        for t in xp(r, "./w:t"):
            txt = t.text or ""
            if old in txt:
                set_t_text(t, txt.replace(old, new))
                count += 1
    return count


def set_cell_header(cell, new_txt: str) -> None:
    p_el = cell.paragraphs[0]._p
    fr = p_el.find(W + "r")
    rPr_tpl = deepcopy(fr.find(W + "rPr")) if (fr is not None and fr.find(W + "rPr") is not None) else None
    pPr = p_el.find(W + "pPr")
    for ch in list(p_el):
        if ch is not pPr:
            p_el.remove(ch)
    r = OxmlElement("w:r")
    if rPr_tpl is not None:
        r.append(rPr_tpl)
    t = OxmlElement("w:t")
    set_t_text(t, new_txt)
    r.append(t)
    p_el.append(r)


def set_table_widths_cm(tbl, widths_cm, font_pt=8.5, pad_lr=28):
    tbl.autofit = False
    tblPr = tbl._tbl.find(W + "tblPr")
    if tblPr is None:
        tblPr = OxmlElement("w:tblPr")
        tbl._tbl.insert(0, tblPr)
    widths_twips = [int(round(w * 567.0)) for w in widths_cm]
    for old in tblPr.findall(W + "tblW"):
        tblPr.remove(old)
    tw = OxmlElement("w:tblW")
    tw.set(W + "w", str(sum(widths_twips)))
    tw.set(W + "type", "dxa")
    tblPr.append(tw)
    for old in tblPr.findall(W + "tblCellMar"):
        tblPr.remove(old)
    cm = OxmlElement("w:tblCellMar")
    for side, val in (("top", 40), ("bottom", 40), ("left", pad_lr), ("right", pad_lr)):
        m = OxmlElement(f"w:{side}")
        m.set(W + "w", str(val))
        m.set(W + "type", "dxa")
        cm.append(m)
    tblPr.append(cm)
    old_grid = tbl._tbl.find(W + "tblGrid")
    if old_grid is not None:
        tbl._tbl.remove(old_grid)
    ng = OxmlElement("w:tblGrid")
    for w_tw in widths_twips:
        gc = OxmlElement("w:gridCol")
        gc.set(W + "w", str(w_tw))
        ng.append(gc)
    tblPr.addnext(ng)
    half_pt = str(int(round(font_pt * 2)))
    for row in tbl.rows:
        for ci, cell in enumerate(row.cells):
            if ci >= len(widths_twips):
                continue
            tcPr = cell._tc.find(W + "tcPr")
            if tcPr is None:
                tcPr = OxmlElement("w:tcPr")
                cell._tc.insert(0, tcPr)
            for old in tcPr.findall(W + "tcW"):
                tcPr.remove(old)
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
                        for osz in rPr.findall(W + tag):
                            rPr.remove(osz)
                        s = OxmlElement(f"w:{tag}")
                        s.set(W + "val", half_pt)
                        rPr.append(s)


def main():
    doc = Document(TARGET)

    # 1. Zero out first_line_indent / left_indent / right_indent on ALL paragraphs inside ALL 29 tables
    zeroed_cell_paras = 0
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    pPr = p._p.find(W + "pPr")
                    if pPr is None:
                        pPr = OxmlElement("w:pPr")
                        p._p.insert(0, pPr)
                    for old_ind in pPr.findall(W + "ind"):
                        pPr.remove(old_ind)
                    ind = OxmlElement("w:ind")
                    ind.set(W + "left", "0")
                    ind.set(W + "right", "0")
                    ind.set(W + "firstLine", "0")
                    pPr.append(ind)
                    zeroed_cell_paras += 1

    # Re-tune Bảng 4.14 (T22, 9 cols, total 15.5 cm, 8.5 pt) so Mã/P01/0,1796/95 vs 340 NEVER wrap!
    t22 = doc.tables[22]
    set_table_widths_cm(
        t22,
        [0.85, 1.55, 2.85, 1.15, 1.25, 1.70, 2.00, 1.40, 2.75],
        font_pt=8.5,
        pad_lr=24,
    )

    # 2. Gỡ nốt in đậm thừa ở Mục 4.6.1 ("Bảng 4.13 thống kê toàn bộ 12 trường hợp...")
    bold_461_cleared = 0
    for p in doc.paragraphs:
        if p.text.strip().startswith("Bảng 4.13 thống kê"):
            for r in xp(p._p, ".//w:r"):
                rPr = r.find(W + "rPr")
                if rPr is not None:
                    bs = rPr.findall(W + "b") + rPr.findall(W + "bCs")
                    for b in bs:
                        rPr.remove(b)
                        bold_461_cleared += 1

    # 3a. Mục 2.3.1 đoạn 2: "khoảng cách điểm số (Score Gap)" -> "Khoảng cách điểm số (Score Gap)"
    c_231_cap = 0
    for p in doc.paragraphs:
        if p.text.strip().startswith("khoảng cách điểm số (Score Gap)"):
            c_231_cap += replace_in_p_safe(p._p, "khoảng cách điểm số (Score Gap)", "Khoảng cách điểm số (Score Gap)")

    # 3b. Kế hoạch thực hiện (Giai đoạn 5): "Bảng truy vết 43 dòng" -> "Bảng truy vết 46 dòng"
    c_kh_46 = 0
    for r in doc.tables[2].rows:
        for c in r.cells:
            for cp in c.paragraphs:
                c_kh_46 += replace_in_p_safe(cp._p, "Bảng truy vết 43 dòng", "Bảng truy vết 46 dòng")

    # 3c. Bảng 4.1 (T9), Bảng 4.4 (T12), Bảng 4.10 (T18): K_avg -> Avg k, Prompt Tok -> Prompt + widen slightly
    for ti in (9, 12, 18):
        t = doc.tables[ti]
        set_cell_header(t.rows[0].cells[3], "Avg k")
        set_cell_header(t.rows[0].cells[4], "Prompt")
        set_table_widths_cm(
            t,
            [2.65, 3.25, 1.05, 1.05, 1.30, 1.10, 1.25, 1.15, 1.15, 1.55],
            font_pt=8.5,
            pad_lr=24,
        )

    # 3d. Check section breaks & blank page between Phiếu nhận xét GVPB and Lời cảm ơn
    sect_fixes = 0
    for sp in xp(doc.element, "//w:sectPr"):
        t_el = sp.find(W + "type")
        if t_el is not None and t_el.get(W + "val") in ("oddPage", "evenPage"):
            t_el.set(W + "val", "nextPage")
            sect_fixes += 1
    # Also check empty paragraphs right before sectPr at P65/P66 (after Phiếu GVPB signature)
    removed_empty_gvpb = 0
    for i, p in enumerate(list(doc.paragraphs)):
        if p.text.strip() == "Giảng viên phản biện":
            # Look at paragraphs between this and LỜI CẢM ƠN
            p_el = p._p
            nxt = p_el.getnext()
            while nxt is not None:
                if etree.QName(nxt).localname == "p":
                    txt = "".join(xp(nxt, ".//w:t/text()")).strip()
                    has_sect = bool(xp(nxt, "./w:pPr/w:sectPr"))
                    if txt == "LỜI CẢM ƠN":
                        break
                    if not txt and not has_sect:
                        to_del = nxt
                        nxt = nxt.getnext()
                        to_del.getparent().remove(to_del)
                        removed_empty_gvpb += 1
                        continue
                nxt = nxt.getnext()
            break

    # 4. Check Danh mục bảng biểu for Bảng 4.14 (static list vs Word field)
    lot_idx = None
    lot_items = []
    lot_has_field = False
    for i, p in enumerate(doc.paragraphs[:200]):
        if p.style.name == "Heading 1" and "DANH MỤC BẢNG BIỂU" in p.text.upper():
            lot_idx = i
            continue
        if lot_idx is not None:
            if p.style.name == "Heading 1":
                break
            if xp(p._p, ".//w:fldChar | .//w:instrText"):
                lot_has_field = True
            if p.text.strip():
                lot_items.append((i, p.text.strip()))

    doc.save(TARGET)

    # Reopen & verify
    doc2 = Document(TARGET)
    n_bms = len([n for n in xp(doc2.element, "//w:bookmarkStart/@w:name") if n.startswith("ref_")])
    n_hls = len([a for a in xp(doc2.element, "//w:hyperlink/@w:anchor") if a.startswith("ref_")])

    print(f"[SAVED] {TARGET} ({os.path.getsize(TARGET):,} bytes)")
    print(f"[VERIFY] Valid docx reopened! paragraphs={len(doc2.paragraphs)}, tables={len(doc2.tables)}, bookmarks={n_bms}/27, hyperlinks={n_hls}")
    print(f"  1. Zeroed first_line/left/right indent on {zeroed_cell_paras} table cell paragraphs + re-tuned Bảng 4.14 (8.5pt, 15.5cm)")
    print(f"  2. Cleared {bold_461_cleared} bold tags in Mục 4.6.1 opening paragraph")
    print(f"  3a. Fixed Mục 2.3.1 'Khoảng cách điểm số (Score Gap)': {c_231_cap}")
    print(f"  3b. Fixed Kế hoạch thực hiện 'Bảng truy vết 46 dòng': {c_kh_46}")
    print(f"  3c. Shortened headers (Avg k, Prompt) & re-tuned widths on Bảng 4.1, 4.4, 4.10")
    print(f"  3d. Section break oddPage->nextPage fixes={sect_fixes}, empty paras removed after Phiếu GVPB={removed_empty_gvpb}")
    print(f"  4. Danh mục bảng biểu: static_list={not lot_has_field}, total_items={len(lot_items)}, last 3 items:")
    for idx, txt in lot_items[-3:]:
        print(f"       [P{idx}] {txt}")


if __name__ == "__main__":
    main()
