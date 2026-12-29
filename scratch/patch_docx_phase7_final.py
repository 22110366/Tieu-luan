r"""
Phase 7 Final Polish (in-place) on:
  C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx

Backup:
  C:\ncTLCN\draft_v2\22110366_BACKUP_BEFORE_PHASE7_FINAL.docx

Items:
1. Cover page (Page 1): "Thành phố Hồ Chí Minh,...tháng…năm 2026" -> "Thành phố Hồ Chí Minh, tháng 12 năm 2026".
2. DANH MỤC BẢNG BIỂU & TOC1 style: space_before=0pt, space_after=1pt, line_spacing=1.05, font 11pt TNR,
   tab right dot leader at pos=8778, w:dirty="true" on TOC \f B so Bảng PL.C2 fits on 1 page and Bảng 4.12
   has clear dot leader before page number.
3. Mục 6. Bố cục báo cáo: tighten space_after=2pt, space_before=0pt, line_spacing=1.15 to pull 2 orphan lines up.
4. Mục 1. Kết luận: add 1 concise academic sentence clarifying large-scale benchmarks (N=1.782, N=400) evaluate
   Retrieval Gating on Episodic Store, while Semantic Routing (0/1.782 on main benchmark) is verified separately
   via Controlled Empirical Probe (8/8 PASS).
5. Bảng 1.1 (T[4]) & Bảng 2.1 (T[5]):
   - Bảng 1.1: widen Adaptive-RAG column so "T5/RoBERTa" does not break; convert s_1 -> s with subscript 1.
   - Bảng 2.1: widen col 0 so "macro_intent_patterns" does not break; convert L_2 -> L with subscript 2.
   - Preserve first_line_indent=0, left_indent=0, right_indent=0 on all table cells.
"""

import shutil
from copy import deepcopy
from pathlib import Path
import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

BASE_DIR = Path(r"C:\ncTLCN\draft_v2")
TARGET_DOCX = BASE_DIR / "22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx"
BACKUP_DOCX = BASE_DIR / "22110366_BACKUP_BEFORE_PHASE7_FINAL.docx"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


def make_rpr(font_name="Times New Roman", sz_half_pts="22", bold=False, color="000000"):
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), font_name)
    rFonts.set(qn("w:hAnsi"), font_name)
    rFonts.set(qn("w:cs"), font_name)
    rFonts.set(qn("w:eastAsia"), font_name)
    rPr.append(rFonts)
    b = OxmlElement("w:b")
    b.set(qn("w:val"), "1" if bold else "0")
    rPr.append(b)
    bCs = OxmlElement("w:bCs")
    bCs.set(qn("w:val"), "1" if bold else "0")
    rPr.append(bCs)
    c = OxmlElement("w:color")
    c.set(qn("w:val"), color)
    rPr.append(c)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), sz_half_pts)
    rPr.append(sz)
    szCs = OxmlElement("w:szCs")
    szCs.set(qn("w:val"), sz_half_pts)
    rPr.append(szCs)
    return rPr


def replace_text_in_paragraph_runs(paragraph, old_str, new_str):
    full_text = "".join(t.text or "" for t in paragraph._p.findall(".//" + qn("w:t")))
    if old_str not in full_text:
        return False

    for r in paragraph.runs:
        if old_str in r.text:
            r.text = r.text.replace(old_str, new_str)
            return True

    t_nodes = paragraph._p.findall(".//" + qn("w:t"))
    spans = []
    pos = 0
    for node in t_nodes:
        txt = node.text or ""
        spans.append((node, pos, pos + len(txt)))
        pos += len(txt)

    idx = full_text.find(old_str)
    if idx == -1:
        return False
    end_idx = idx + len(old_str)

    first_done = False
    for node, s, e in spans:
        if e <= idx or s >= end_idx:
            continue
        txt = node.text or ""
        local_start = max(0, idx - s)
        local_end = min(len(txt), end_idx - s)
        if not first_done:
            node.text = txt[:local_start] + new_str + txt[local_end:]
            node.set(XML_SPACE, "preserve")
            first_done = True
        else:
            node.text = txt[:local_start] + txt[local_end:]
            node.set(XML_SPACE, "preserve")
    return first_done


def replace_token_with_subscript(paragraph, token, base_char, sub_char):
    """Replace literal e.g. 's_1' or 'L_2' in a paragraph with base_char + subscript sub_char."""
    # First consolidate or locate the run containing token
    for r in list(paragraph._p.findall(qn("w:r"))):
        t_el = r.find(qn("w:t"))
        if t_el is None or not t_el.text or token not in t_el.text:
            continue
        txt = t_el.text
        parts = txt.split(token)
        orig_rPr = r.find(qn("w:rPr"))
        parent = r.getparent()
        insert_pos = list(parent).index(r)

        def build_run(text_val, is_sub=False):
            nr = OxmlElement("w:r")
            if orig_rPr is not None:
                nrPr = deepcopy(orig_rPr)
            else:
                nrPr = OxmlElement("w:rPr")
            if is_sub:
                va = nrPr.find(qn("w:vertAlign"))
                if va is None:
                    va = OxmlElement("w:vertAlign")
                    nrPr.append(va)
                va.set(qn("w:val"), "subscript")
            nr.append(nrPr)
            nt = OxmlElement("w:t")
            nt.set(XML_SPACE, "preserve")
            nt.text = text_val
            nr.append(nt)
            return nr

        new_runs = []
        for idx, part in enumerate(parts):
            if part:
                new_runs.append(build_run(part, is_sub=False))
            if idx < len(parts) - 1:
                new_runs.append(build_run(base_char, is_sub=False))
                new_runs.append(build_run(sub_char, is_sub=True))

        for offset, nr in enumerate(new_runs):
            parent.insert(insert_pos + offset, nr)
        parent.remove(r)
        return True

    # Fallback if token is split across multiple runs: merge into single run first then split
    full = "".join(t.text or "" for t in paragraph._p.findall(".//" + qn("w:t")))
    if token not in full:
        return False
    # Replace token across runs with a single placeholder in first run, then re-run
    if replace_text_in_paragraph_runs(paragraph, token, token):
        return replace_token_with_subscript(paragraph, token, base_char, sub_char)
    return False


def set_table_col_widths(table, widths_twips):
    tbl = table._tbl
    grid = tbl.find(qn("w:tblGrid"))
    if grid is not None:
        gcols = grid.findall(qn("w:gridCol"))
        if len(gcols) == len(widths_twips):
            for gc, w in zip(gcols, widths_twips):
                gc.set(qn("w:w"), str(w))

    # Update tblW to sum
    tblPr = tbl.find(qn("w:tblPr"))
    if tblPr is not None:
        tblW = tblPr.find(qn("w:tblW"))
        if tblW is not None:
            tblW.set(qn("w:w"), str(sum(widths_twips)))
            tblW.set(qn("w:type"), "dxa")

    for tr in tbl.findall(qn("w:tr")):
        tcs = tr.findall(qn("w:tc"))
        if len(tcs) == len(widths_twips):
            for tc, w in zip(tcs, widths_twips):
                tcPr = tc.find(qn("w:tcPr"))
                if tcPr is None:
                    tcPr = OxmlElement("w:tcPr")
                    tc.insert(0, tcPr)
                tcW = tcPr.find(qn("w:tcW"))
                if tcW is None:
                    tcW = OxmlElement("w:tcW")
                    tcPr.insert(0, tcW)
                tcW.set(qn("w:w"), str(w))
                tcW.set(qn("w:type"), "dxa")

    # Ensure zero indents on all paragraphs in this table
    for row in table.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                pPr = p._p.find(qn("w:pPr"))
                if pPr is None:
                    pPr = OxmlElement("w:pPr")
                    p._p.insert(0, pPr)
                ind = pPr.find(qn("w:ind"))
                if ind is None:
                    ind = OxmlElement("w:ind")
                    pPr.append(ind)
                ind.set(qn("w:left"), "0")
                ind.set(qn("w:right"), "0")
                ind.set(qn("w:firstLine"), "0")


def main():
    assert TARGET_DOCX.exists(), f"Missing {TARGET_DOCX}"
    shutil.copy2(TARGET_DOCX, BACKUP_DOCX)
    print(f"[Backup] {BACKUP_DOCX} ({BACKUP_DOCX.stat().st_size:,} bytes)")

    doc = docx.Document(str(TARGET_DOCX))
    stats = {}

    # ------------------------------------------------------------------
    # ITEM 1: Cover page date placeholder
    # ------------------------------------------------------------------
    cover_fixed = 0
    for i in range(min(30, len(doc.paragraphs))):
        p = doc.paragraphs[i]
        if "Thành phố Hồ Chí Minh" in p.text and "tháng" in p.text and "2026" in p.text:
            old_txt = p.text
            if replace_text_in_paragraph_runs(p, old_txt, "Thành phố Hồ Chí Minh, tháng 12 năm 2026"):
                cover_fixed += 1
                stats["item1_cover_new_text"] = p.text
    stats["item1_cover_fixed"] = cover_fixed

    # ------------------------------------------------------------------
    # ITEM 2: DANH MỤC BẢNG BIỂU & TOC1 style (11pt, sa=1pt, ls=1.05, tab 8778 dot)
    # ------------------------------------------------------------------
    toc1_updated = False
    for s in doc.styles:
        if s.style_id == "TOC1":
            st = s._element
            pPr = st.find(qn("w:pPr"))
            if pPr is None:
                pPr = OxmlElement("w:pPr")
                st.append(pPr)
            for tag in (qn("w:tabs"), qn("w:ind"), qn("w:spacing")):
                for old in pPr.findall(tag):
                    pPr.remove(old)
            tabs = OxmlElement("w:tabs")
            tab = OxmlElement("w:tab")
            tab.set(qn("w:val"), "right")
            tab.set(qn("w:leader"), "dot")
            tab.set(qn("w:pos"), "8778")
            tabs.append(tab)
            pPr.append(tabs)

            spacing = OxmlElement("w:spacing")
            spacing.set(qn("w:before"), "0")
            spacing.set(qn("w:after"), "20")       # 1 pt
            spacing.set(qn("w:line"), "252")       # 1.05x
            spacing.set(qn("w:lineRule"), "auto")
            pPr.append(spacing)

            ind = OxmlElement("w:ind")
            ind.set(qn("w:left"), "0")
            ind.set(qn("w:firstLine"), "0")
            pPr.append(ind)

            old_rPr = st.find(qn("w:rPr"))
            if old_rPr is not None:
                st.remove(old_rPr)
            st.append(make_rpr(font_name="Times New Roman", sz_half_pts="22", bold=False, color="000000"))
            toc1_updated = True
            break
    stats["item2_toc1_style_updated"] = toc1_updated

    # Format all paragraphs inside DANH MỤC BẢNG BIỂU directly & mark TOC \f B dirty
    lot_paras_updated = 0
    lot_dirty_set = False
    for i, p in enumerate(doc.paragraphs):
        if p.style and p.style.name == "Heading 1" and p.text.strip() == "DANH MỤC BẢNG BIỂU":
            for j in range(i + 1, len(doc.paragraphs)):
                pj = doc.paragraphs[j]
                if pj.style and pj.style.name == "Heading 1":
                    break
                pPr = pj._p.find(qn("w:pPr"))
                if pPr is None:
                    pPr = OxmlElement("w:pPr")
                    pj._p.insert(0, pPr)
                for tag in (qn("w:tabs"), qn("w:ind"), qn("w:spacing"), qn("w:rPr")):
                    for old in pPr.findall(tag):
                        pPr.remove(old)

                tabs = OxmlElement("w:tabs")
                tab = OxmlElement("w:tab")
                tab.set(qn("w:val"), "right")
                tab.set(qn("w:leader"), "dot")
                tab.set(qn("w:pos"), "8778")
                tabs.append(tab)
                pPr.append(tabs)

                spacing = OxmlElement("w:spacing")
                spacing.set(qn("w:before"), "0")
                spacing.set(qn("w:after"), "20")   # 1 pt
                spacing.set(qn("w:line"), "252")   # 1.05x
                spacing.set(qn("w:lineRule"), "auto")
                pPr.append(spacing)

                ind = OxmlElement("w:ind")
                ind.set(qn("w:left"), "0")
                ind.set(qn("w:firstLine"), "0")
                pPr.append(ind)

                pPr.append(make_rpr(font_name="Times New Roman", sz_half_pts="22", bold=False, color="000000"))

                # Format all runs (including inside hyperlinks) to 11pt TNR black non-bold
                for r in pj._p.findall(".//" + qn("w:r")):
                    # Check if this is the TOC \f B begin fldChar -> set dirty="true"
                    fc = r.find(qn("w:fldChar"))
                    if fc is not None and fc.get(qn("w:fldCharType")) == "begin":
                        # Only mark the outer TOC begin (in P[i+1], first fldChar)
                        if j == i + 1 and not lot_dirty_set:
                            fc.set(qn("w:dirty"), "true")
                            lot_dirty_set = True
                    rPr = r.find(qn("w:rPr"))
                    if rPr is None:
                        rPr = OxmlElement("w:rPr")
                        r.insert(0, rPr)
                    for tag in (qn("w:rFonts"), qn("w:sz"), qn("w:szCs"), qn("w:color"), qn("w:b"), qn("w:bCs")):
                        for old in rPr.findall(tag):
                            rPr.remove(old)
                    rFonts = OxmlElement("w:rFonts")
                    rFonts.set(qn("w:ascii"), "Times New Roman")
                    rFonts.set(qn("w:hAnsi"), "Times New Roman")
                    rFonts.set(qn("w:cs"), "Times New Roman")
                    rFonts.set(qn("w:eastAsia"), "Times New Roman")
                    rPr.append(rFonts)
                    b = OxmlElement("w:b")
                    b.set(qn("w:val"), "0")
                    rPr.append(b)
                    bCs = OxmlElement("w:bCs")
                    bCs.set(qn("w:val"), "0")
                    rPr.append(bCs)
                    c = OxmlElement("w:color")
                    c.set(qn("w:val"), "000000")
                    rPr.append(c)
                    sz = OxmlElement("w:sz")
                    sz.set(qn("w:val"), "22")
                    rPr.append(sz)
                    szCs = OxmlElement("w:szCs")
                    szCs.set(qn("w:val"), "22")
                    rPr.append(szCs)

                lot_paras_updated += 1
            break
    stats["item2_lot_paras_updated"] = lot_paras_updated
    stats["item2_lot_dirty_set"] = lot_dirty_set

    # ------------------------------------------------------------------
    # ITEM 3: Mục 6. Bố cục báo cáo (tighten spacing to pull 2 orphan lines)
    # ------------------------------------------------------------------
    m6_updated = 0
    for i, p in enumerate(doc.paragraphs):
        if p.style and "Heading" in p.style.name and "Bố cục báo cáo" in p.text:
            for j in range(i + 1, len(doc.paragraphs)):
                pj = doc.paragraphs[j]
                if pj.style and pj.style.name == "Heading 1":
                    break
                pPr = pj._p.find(qn("w:pPr"))
                if pPr is None:
                    pPr = OxmlElement("w:pPr")
                    pj._p.insert(0, pPr)
                for old in pPr.findall(qn("w:spacing")):
                    pPr.remove(old)
                spacing = OxmlElement("w:spacing")
                spacing.set(qn("w:before"), "0")
                spacing.set(qn("w:after"), "40")   # 2 pt
                spacing.set(qn("w:line"), "276")   # 1.15x
                spacing.set(qn("w:lineRule"), "auto")
                pPr.append(spacing)
                m6_updated += 1
            break
    stats["item3_m6_paras_tightened"] = m6_updated

    # ------------------------------------------------------------------
    # ITEM 4: Mục 1. Kết luận — clarify Episodic vs Semantic scope
    # ------------------------------------------------------------------
    kl_fixed = False
    kl_new_text = ""
    anchor_old = "kèm 41/41 bài kiểm thử đạt. Kết quả đối chiếu bốn câu hỏi nghiên cứu được tóm lược như sau:"
    anchor_new = (
        "kèm 41/41 bài kiểm thử đạt. "
        "Trong phạm vi đánh giá này, hai lát cắt benchmark quy mô lớn (N = 1.782 và N = 400) "
        "kiểm chứng cơ chế Retrieval Gating trên kho sự kiện (Episodic Store), còn nhánh định tuyến "
        "ngữ nghĩa (Semantic Routing, ghi nhận 0/1.782 lượt kích hoạt trên tập benchmark chính) "
        "được kiểm chứng riêng qua phép thử thăm dò có kiểm soát (Controlled Empirical Probe, đạt 8/8 PASS). "
        "Kết quả đối chiếu bốn câu hỏi nghiên cứu được tóm lược như sau:"
    )
    for p in doc.paragraphs:
        if anchor_old in p.text:
            if replace_text_in_paragraph_runs(p, anchor_old, anchor_new):
                kl_fixed = True
                kl_new_text = p.text
                break
    stats["item4_ket_luan_updated"] = kl_fixed

    # ------------------------------------------------------------------
    # ITEM 5: Bảng 1.1 (T[4]) & Bảng 2.1 (T[5])
    # ------------------------------------------------------------------
    t11 = doc.tables[4]
    assert any("RoBERTa" in c.text for r in t11.rows for c in r.cells), "T[4] is not Bảng 1.1"
    # Original: [1361, 992, 992, 1049, 992, 1049, 1134, 1219] (sum=8788)
    # Widen col 3 (Adaptive-RAG) to 1209 so T5/RoBERTa fits cleanly
    set_table_col_widths(t11, [1281, 992, 992, 1209, 992, 1049, 1134, 1139])
    s1_sub_ok = False
    for r in t11.rows:
        for c in r.cells:
            for p in c.paragraphs:
                if "s_1" in p.text:
                    if replace_token_with_subscript(p, "s_1", "s", "1"):
                        s1_sub_ok = True
    stats["item5_bang11_widths_updated"] = True
    stats["item5_bang11_s1_subscript"] = s1_sub_ok

    t21 = doc.tables[5]
    assert any("macro_intent" in c.text for r in t21.rows for c in r.cells), "T[5] is not Bảng 2.1"
    # Original: [1814, 2041, 2665, 2268] (sum=8788)
    # Widen col 0 to 2114 (~3.73 cm) so macro_intent_patterns fits on 1 line
    set_table_col_widths(t21, [2114, 2041, 2485, 2148])
    l2_sub_ok = False
    for r in t21.rows:
        for c in r.cells:
            for p in c.paragraphs:
                if "L_2" in p.text:
                    if replace_token_with_subscript(p, "L_2", "L", "2"):
                        l2_sub_ok = True
    stats["item5_bang21_widths_updated"] = True
    stats["item5_bang21_l2_subscript"] = l2_sub_ok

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

    tc_h = tc_b = seq_cnt = 0
    for p in vdoc.paragraphs:
        joined_instr = "".join(it.text or "" for it in p._p.findall(".//" + qn("w:instrText")))
        if " TC " in joined_instr and "\\f H" in joined_instr:
            tc_h += 1
        if " TC " in joined_instr and "\\f B" in joined_instr:
            tc_b += 1
        if "SEQ " in joined_instr:
            seq_cnt += 1

    non_black_caps = 0
    for s in vdoc.styles:
        if s.style_id in ("Caption", "CaptionHinh", "CaptionBang"):
            rPr = s._element.find(qn("w:rPr"))
            c = rPr.find(qn("w:color")) if rPr is not None else None
            if c is None or c.get(qn("w:val")) != "000000" or c.get(qn("w:themeColor")) is not None:
                non_black_caps += 1
    for p in vdoc.paragraphs:
        if p.style and p.style.name in ("CaptionHinh", "CaptionBang"):
            for r in p._p.findall(qn("w:r")):
                if r.find(qn("w:fldChar")) is not None or r.find(qn("w:instrText")) is not None:
                    continue
                rPr = r.find(qn("w:rPr"))
                c = rPr.find(qn("w:color")) if rPr is not None else None
                # Inheriting #000000 from CaptionHinh/CaptionBang style is valid; flag only explicit non-black or themeColor
                if c is not None and (c.get(qn("w:val")) != "000000" or c.get(qn("w:themeColor")) is not None):
                    non_black_caps += 1

    bm_names = {
        bm.get(qn("w:name"))
        for bm in vdoc.element.body.findall(".//" + qn("w:bookmarkStart"))
        if bm.get(qn("w:name"), "").startswith("ref_")
    }
    ref_links = [
        hl for hl in vdoc.element.body.findall(".//" + qn("w:hyperlink"))
        if (hl.get(qn("w:anchor")) or "").startswith("ref_")
    ]

    rem_s1 = sum(1 for r in vdoc.tables[4].rows for c in r.cells if "s_1" in c.text)
    rem_l2 = sum(1 for r in vdoc.tables[5].rows for c in r.cells if "L_2" in c.text)

    print(f"Valid docx reopened! paragraphs={len(vdoc.paragraphs)}, tables={len(vdoc.tables)}")
    print(f"Bookmarks ref_1..ref_27: {len(bm_names)}/27")
    print(f"Internal citation hyperlinks: {len(ref_links)}")
    print(f"TC fields: {tc_h} H + {tc_b} B (expected 4 + 22)")
    print(f"SEQ fields: {seq_cnt} (expected 0)")
    print(f"Non-black caption runs: {non_black_caps} (expected 0)")
    print(f"Remaining raw s_1 in Bang 1.1: {rem_s1}, L_2 in Bang 2.1: {rem_l2}")
    print(f"\n[Cover P[16]]:\n  {vdoc.paragraphs[16].text}")
    print(f"\n[Ket luan opening]:\n  {kl_new_text}")

    assert len(bm_names) == 27
    assert tc_h == 4 and tc_b == 22
    assert seq_cnt == 0
    assert non_black_caps == 0
    assert rem_s1 == 0 and rem_l2 == 0
    assert cover_fixed == 1 and kl_fixed
    print("\nALL PHASE 7 FINAL ASSERTIONS PASSED!")


if __name__ == "__main__":
    main()
