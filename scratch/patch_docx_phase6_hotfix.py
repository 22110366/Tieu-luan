"""
Phase 6 Hotfix (in-place) on:
  draft_v2/22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx

Backup:
  draft_v2/22110366_BACKUP_BEFORE_PHASE6_HOTFIX.docx

Tasks:
1. Fix Danh mục Hình ảnh & Danh mục Bảng biểu using locale-independent TC fields
   (\f H \l 1 for 4 CaptionHinh, \f B \l 1 for 22 CaptionBang) and TOC \f H \h \z / TOC \f B \h \z,
   plus TOC1 style formatting (Times New Roman 12pt, non-bold, #000000, right dot tab at 8778 twips).
2. Sync Phiếu nhận xét GVPB (doc.tables[1] cell(0,0)): TP. HCM -> TP.HCM.
3. Remove blank page 4 by moving <w:sectPr> from empty P[65] to P[64] "(Ký và ghi rõ họ tên)"
   and removing P[65].
4. Replace 2 small phrases:
   - Bảng 4.5: "Quán quân hiệu suất trên cả 2 tập" -> "Hiệu suất biên cao nhất trên cả 2 tập"
   - Mục 4.1.1: "giữ vững cực tối ưu tài nguyên" -> "đạt cực tối ưu tài nguyên"
5. Set black color (#000000, no themeColor) on styles Caption, CaptionHinh, CaptionBang
   and on every run in all 4 CaptionHinh + 22 CaptionBang paragraphs.
"""

import shutil
from copy import deepcopy
from pathlib import Path
from lxml import etree
import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

BASE_DIR = Path(r"C:\ncTLCN\draft_v2")
TARGET_DOCX = BASE_DIR / "22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx"
BACKUP_DOCX = BASE_DIR / "22110366_BACKUP_BEFORE_PHASE6_HOTFIX.docx"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


def make_rpr(font_name="Times New Roman", sz_half_pts="24", bold=False, color="000000"):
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


def set_black_color_on_rpr(rPr):
    for old_c in rPr.findall(qn("w:color")):
        rPr.remove(old_c)
    c = OxmlElement("w:color")
    c.set(qn("w:val"), "000000")
    rPr.append(c)


def replace_text_in_paragraph_runs(paragraph, old_str, new_str):
    """Replace old_str with new_str safely across runs without touching non-text XML."""
    full_text = "".join(t.text or "" for t in paragraph._p.findall(".//" + qn("w:t")))
    if old_str not in full_text:
        return False

    # Try single-run replacement first
    for r in paragraph.runs:
        if old_str in r.text:
            r.text = r.text.replace(old_str, new_str)
            return True

    # Cross-run replacement: map character positions to w:t nodes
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


def append_tc_field(paragraph, caption_text, flag_letter):
    """Append hidden Word TC field at end of paragraph: begin + instrText + end (no separate/text)."""
    escaped = caption_text.replace("\\", "\\\\").replace('"', '\\"')
    instr = f' TC "{escaped}" \\f {flag_letter} \\l 1 '

    r_begin = OxmlElement("w:r")
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    r_begin.append(fld_begin)

    r_instr = OxmlElement("w:r")
    instr_el = OxmlElement("w:instrText")
    instr_el.set(XML_SPACE, "preserve")
    instr_el.text = instr
    r_instr.append(instr_el)

    r_end = OxmlElement("w:r")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r_end.append(fld_end)

    paragraph._p.append(r_begin)
    paragraph._p.append(r_instr)
    paragraph._p.append(r_end)


def set_toc_field_paragraph(paragraph, instr_str, placeholder_text):
    """Replace contents of paragraph with a clean TOC field + dot-leader tab + non-bold TNR 12pt."""
    p = paragraph._p
    # Remove all children except w:pPr
    for child in list(p):
        if child.tag != qn("w:pPr"):
            p.remove(child)

    pPr = p.find(qn("w:pPr"))
    if pPr is None:
        pPr = OxmlElement("w:pPr")
        p.insert(0, pPr)

    # Set pStyle = TOC1
    for el in list(pPr):
        if el.tag in (qn("w:pStyle"), qn("w:tabs"), qn("w:ind"), qn("w:rPr"), qn("w:spacing")):
            pPr.remove(el)

    pStyle = OxmlElement("w:pStyle")
    pStyle.set(qn("w:val"), "TOC1")
    pPr.append(pStyle)

    tabs = OxmlElement("w:tabs")
    tab = OxmlElement("w:tab")
    tab.set(qn("w:val"), "right")
    tab.set(qn("w:leader"), "dot")
    tab.set(qn("w:pos"), "8778")
    tabs.append(tab)
    pPr.append(tabs)

    spacing = OxmlElement("w:spacing")
    spacing.set(qn("w:before"), "60")
    spacing.set(qn("w:after"), "60")
    pPr.append(spacing)

    ind = OxmlElement("w:ind")
    ind.set(qn("w:left"), "0")
    ind.set(qn("w:firstLine"), "0")
    pPr.append(ind)

    pPr.append(make_rpr(font_name="Times New Roman", sz_half_pts="24", bold=False, color="000000"))

    # Complex field with dirty="true"
    r1 = OxmlElement("w:r")
    r1.append(make_rpr())
    fc1 = OxmlElement("w:fldChar")
    fc1.set(qn("w:fldCharType"), "begin")
    fc1.set(qn("w:dirty"), "true")
    r1.append(fc1)

    r2 = OxmlElement("w:r")
    r2.append(make_rpr())
    it = OxmlElement("w:instrText")
    it.set(XML_SPACE, "preserve")
    it.text = instr_str
    r2.append(it)

    r3 = OxmlElement("w:r")
    r3.append(make_rpr())
    fc2 = OxmlElement("w:fldChar")
    fc2.set(qn("w:fldCharType"), "separate")
    r3.append(fc2)

    r4 = OxmlElement("w:r")
    r4.append(make_rpr())
    t = OxmlElement("w:t")
    t.text = placeholder_text
    r4.append(t)

    r5 = OxmlElement("w:r")
    r5.append(make_rpr())
    fc3 = OxmlElement("w:fldChar")
    fc3.set(qn("w:fldCharType"), "end")
    r5.append(fc3)

    for r in (r1, r2, r3, r4, r5):
        p.append(r)


def configure_toc1_style(doc):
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
            spacing.set(qn("w:after"), "100")
            pPr.append(spacing)

            ind = OxmlElement("w:ind")
            ind.set(qn("w:left"), "0")
            ind.set(qn("w:firstLine"), "0")
            pPr.append(ind)

            old_rPr = st.find(qn("w:rPr"))
            if old_rPr is not None:
                st.remove(old_rPr)
            st.append(make_rpr(font_name="Times New Roman", sz_half_pts="24", bold=False, color="000000"))
            return True
    return False


def main():
    assert TARGET_DOCX.exists(), f"Missing target: {TARGET_DOCX}"
    shutil.copy2(TARGET_DOCX, BACKUP_DOCX)
    print(f"[Backup] Saved to {BACKUP_DOCX} ({BACKUP_DOCX.stat().st_size:,} bytes)")

    doc = docx.Document(str(TARGET_DOCX))
    stats = {}

    # ------------------------------------------------------------------
    # ITEM 1: TC fields on CaptionHinh (4) & CaptionBang (22) + TOC \f H/B
    # ------------------------------------------------------------------
    tc_h_count = 0
    tc_b_count = 0
    for p in doc.paragraphs:
        sn = p.style.name if p.style else ""
        if sn == "CaptionHinh":
            # Strip any pre-existing TC field just in case
            cap_text = p.text.strip()
            append_tc_field(p, cap_text, "H")
            tc_h_count += 1
        elif sn == "CaptionBang":
            cap_text = p.text.strip()
            append_tc_field(p, cap_text, "B")
            tc_b_count += 1

    stats["item1_tc_h_inserted"] = tc_h_count
    stats["item1_tc_b_inserted"] = tc_b_count

    # Update DANH MỤC HÌNH ẢNH & DANH MỤC BẢNG BIỂU field paragraphs
    tof_updated = 0
    for i, p in enumerate(doc.paragraphs):
        if p.style and p.style.name == "Heading 1":
            txt = p.text.strip()
            if txt == "DANH MỤC HÌNH ẢNH" and i + 1 < len(doc.paragraphs):
                set_toc_field_paragraph(
                    doc.paragraphs[i + 1],
                    " TOC \\f H \\h \\z ",
                    "(Nhấn Ctrl+A rồi F9 để cập nhật Danh mục hình ảnh)",
                )
                tof_updated += 1
            elif txt == "DANH MỤC BẢNG BIỂU" and i + 1 < len(doc.paragraphs):
                set_toc_field_paragraph(
                    doc.paragraphs[i + 1],
                    " TOC \\f B \\h \\z ",
                    "(Nhấn Ctrl+A rồi F9 để cập nhật Danh mục bảng biểu)",
                )
                tof_updated += 1

    stats["item1_tof_fields_updated"] = tof_updated
    stats["item1_toc1_style_updated"] = configure_toc1_style(doc)

    # ------------------------------------------------------------------
    # ITEM 2: Sync Phiếu nhận xét GVPB (doc.tables[1], cell(0,0))
    # ------------------------------------------------------------------
    gvpb_updated = False
    cell0 = doc.tables[1].cell(0, 0)
    for p in cell0.paragraphs:
        if "TP. HCM" in p.text:
            if replace_text_in_paragraph_runs(p, "TP. HCM", "TP.HCM"):
                gvpb_updated = True
    stats["item2_gvpb_tphcm_synced"] = gvpb_updated

    # ------------------------------------------------------------------
    # ITEM 3: Remove blank Page 4 (move sectPr from P[65] to P[64], delete P[65])
    # ------------------------------------------------------------------
    page4_fixed = False
    for i in range(len(doc.paragraphs) - 1):
        p_curr = doc.paragraphs[i]
        p_next = doc.paragraphs[i + 1]
        if "(Ký và ghi rõ họ tên)" in p_curr.text and p_next.text.strip() == "":
            next_pPr = p_next._p.find(qn("w:pPr"))
            sectPr = next_pPr.find(qn("w:sectPr")) if next_pPr is not None else None
            if sectPr is not None:
                # Verify following paragraph is LỜI CẢM ƠN
                if i + 2 < len(doc.paragraphs) and "LỜI CẢM ƠN" in doc.paragraphs[i + 2].text:
                    curr_pPr = p_curr._p.find(qn("w:pPr"))
                    if curr_pPr is None:
                        curr_pPr = OxmlElement("w:pPr")
                        p_curr._p.insert(0, curr_pPr)
                    curr_pPr.append(deepcopy(sectPr))
                    p_next._p.getparent().remove(p_next._p)
                    page4_fixed = True
                    stats["item3_moved_from_idx"] = i + 1
                    stats["item3_moved_to_idx"] = i
                    break
    stats["item3_blank_page4_removed"] = page4_fixed

    # ------------------------------------------------------------------
    # ITEM 4: Fix 2 small phrases
    # ------------------------------------------------------------------
    phrase1_fixed = False
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    if "Quán quân hiệu suất trên cả 2 tập" in p.text:
                        if replace_text_in_paragraph_runs(
                            p,
                            "Quán quân hiệu suất trên cả 2 tập",
                            "Hiệu suất biên cao nhất trên cả 2 tập",
                        ):
                            phrase1_fixed = True
    stats["item4_bang45_phrase_fixed"] = phrase1_fixed

    phrase2_fixed = False
    for p in doc.paragraphs:
        if "giữ vững cực tối ưu tài nguyên" in p.text:
            if replace_text_in_paragraph_runs(
                p,
                "giữ vững cực tối ưu tài nguyên",
                "đạt cực tối ưu tài nguyên",
            ):
                phrase2_fixed = True
    stats["item4_muc411_phrase_fixed"] = phrase2_fixed

    # ------------------------------------------------------------------
    # ITEM 5: Set pure black (#000000) on Caption, CaptionHinh, CaptionBang
    #         styles and on every run of the 26 caption paragraphs
    # ------------------------------------------------------------------
    styles_fixed = 0
    for s in doc.styles:
        if s.style_id in ("Caption", "CaptionHinh", "CaptionBang"):
            st = s._element
            rPr = st.find(qn("w:rPr"))
            if rPr is None:
                rPr = OxmlElement("w:rPr")
                st.append(rPr)
            set_black_color_on_rpr(rPr)
            styles_fixed += 1
    stats["item5_caption_styles_black"] = styles_fixed

    runs_blackened = 0
    for p in doc.paragraphs:
        sn = p.style.name if p.style else ""
        if sn in ("CaptionHinh", "CaptionBang"):
            pPr = p._p.find(qn("w:pPr"))
            if pPr is not None:
                pr_rPr = pPr.find(qn("w:rPr"))
                if pr_rPr is not None:
                    set_black_color_on_rpr(pr_rPr)
            for r in p._p.findall(qn("w:r")):
                # Only format visible runs (skip TC field runs if desired, or set black harmlessly)
                if r.find(qn("w:fldChar")) is not None or r.find(qn("w:instrText")) is not None:
                    continue
                rPr = r.find(qn("w:rPr"))
                if rPr is None:
                    rPr = OxmlElement("w:rPr")
                    r.insert(0, rPr)
                set_black_color_on_rpr(rPr)
                runs_blackened += 1
    stats["item5_caption_runs_black"] = runs_blackened

    # Ensure updateFields is enabled in settings.xml
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is None:
        uf = OxmlElement("w:updateFields")
        uf.set(qn("w:val"), "true")
        settings.append(uf)

    # Save in-place
    doc.save(str(TARGET_DOCX))
    print(f"[Saved] {TARGET_DOCX} ({TARGET_DOCX.stat().st_size:,} bytes)")
    for k, v in stats.items():
        print(f"  {k}: {v}")

    # ------------------------------------------------------------------
    # VERIFICATION: Re-open and audit everything
    # ------------------------------------------------------------------
    print("\n=== POST-SAVE VERIFICATION ===")
    vdoc = docx.Document(str(TARGET_DOCX))

    # Count TC fields
    tc_h_found = 0
    tc_b_found = 0
    toc_h_found = 0
    toc_b_found = 0
    for it in vdoc.element.body.findall(".//" + qn("w:instrText")):
        txt = it.text or ""
        if " TC " in txt and "\\f H" in txt:
            tc_h_found += 1
        elif " TC " in txt and "\\f B" in txt:
            tc_b_found += 1
        elif "TOC \\f H" in txt:
            toc_h_found += 1
        elif "TOC \\f B" in txt:
            toc_b_found += 1

    # Check non-black runs on the 26 captions
    non_black_runs = 0
    caption_count = 0
    for p in vdoc.paragraphs:
        sn = p.style.name if p.style else ""
        if sn in ("CaptionHinh", "CaptionBang"):
            caption_count += 1
            for r in p._p.findall(qn("w:r")):
                if r.find(qn("w:fldChar")) is not None or r.find(qn("w:instrText")) is not None:
                    continue
                rPr = r.find(qn("w:rPr"))
                c = rPr.find(qn("w:color")) if rPr is not None else None
                if c is None or c.get(qn("w:val")) != "000000" or c.get(qn("w:themeColor")) is not None:
                    non_black_runs += 1

    # Check style colors
    bad_style_colors = []
    for s in vdoc.styles:
        if s.style_id in ("Caption", "CaptionHinh", "CaptionBang"):
            rPr = s._element.find(qn("w:rPr"))
            c = rPr.find(qn("w:color")) if rPr is not None else None
            if c is None or c.get(qn("w:val")) != "000000" or c.get(qn("w:themeColor")) is not None:
                bad_style_colors.append(s.style_id)

    # Check Bookmarks ref_1..ref_27 and internal citation hyperlinks
    bm_names = {
        bm.get(qn("w:name"))
        for bm in vdoc.element.body.findall(".//" + qn("w:bookmarkStart"))
        if bm.get(qn("w:name"), "").startswith("ref_")
    }
    ref_hyperlinks = [
        hl for hl in vdoc.element.body.findall(".//" + qn("w:hyperlink"))
        if (hl.get(qn("w:anchor")) or "").startswith("ref_")
    ]

    # Check remaining old phrases
    old_p1 = sum(
        1 for t in vdoc.tables for r in t.rows for c in r.cells
        if "Quán quân hiệu suất trên cả 2 tập" in c.text
    )
    old_p2 = sum(1 for p in vdoc.paragraphs if "giữ vững cực tối ưu tài nguyên" in p.text)
    gvpb_t0 = vdoc.tables[1].cell(0, 0).text.splitlines()[0]

    print(f"Valid docx reopened! paragraphs={len(vdoc.paragraphs)}, tables={len(vdoc.tables)}")
    print(f"TC \\f H fields: {tc_h_found} (expected 4)")
    print(f"TC \\f B fields: {tc_b_found} (expected 22)")
    print(f"TOC \\f H fields: {toc_h_found} (expected 1), TOC \\f B fields: {toc_b_found} (expected 1)")
    print(f"Caption paragraphs checked: {caption_count} (expected 26)")
    print(f"Non-black runs in 26 captions: {non_black_runs} (expected 0)")
    print(f"Bad style colors in Caption/CaptionHinh/CaptionBang: {bad_style_colors} (expected [])")
    print(f"GVPB table[1] header line 1: {gvpb_t0!r}")
    print(f"Old phrases remaining: Bang4.5={old_p1}, Muc4.1.1={old_p2} (expected 0, 0)")
    print(f"Bookmarks ref_1..ref_27: {len(bm_names)}/27, ref hyperlinks: {len(ref_hyperlinks)}")

    assert tc_h_found == 4
    assert tc_b_found == 22
    assert toc_h_found == 1 and toc_b_found == 1
    assert non_black_runs == 0
    assert len(bad_style_colors) == 0
    assert old_p1 == 0 and old_p2 == 0
    assert len(bm_names) == 27
    assert "TP.HCM" in gvpb_t0 and "TP. HCM" not in gvpb_t0
    assert page4_fixed
    print("\nALL PHASE 6 HOTFIX ASSERTIONS PASSED!")


if __name__ == "__main__":
    main()
