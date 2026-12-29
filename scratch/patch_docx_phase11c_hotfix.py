r"""
Phase 11C Final 2-Item Hotfix (in-place) on:
  C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx

Items:
1. Fix stray blue 'ref_5ref_12' hyperlinks in P[183], cleanly linking [5] -> ref_5 and [12] -> ref_12.
2. Pull 3 spilled lines of P[471] back onto page 47 (compact Bảng 4.13 + P[464..471]),
   raise Bảng 4.14 font back to 9pt, and keep P[472] + Bảng 4.14 + P[474] cleanly on page 48.
"""

from copy import deepcopy
from pathlib import Path
import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

TARGET_DOCX = Path(r"C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx")
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


def make_cit_hyperlink(anchor, label, ref_rPr=None):
    hl = OxmlElement("w:hyperlink")
    hl.set(qn("w:anchor"), anchor)
    hl.set(qn("w:history"), "1")
    r = OxmlElement("w:r")
    if ref_rPr is not None:
        r.append(deepcopy(ref_rPr))
    else:
        rPr = OxmlElement("w:rPr")
        szCs = OxmlElement("w:szCs")
        szCs.set(qn("w:val"), "26")
        rPr.append(szCs)
        r.append(rPr)
    t = OxmlElement("w:t")
    t.text = label
    r.append(t)
    hl.append(r)
    return hl


def set_cell_margins(table, top, bottom, left, right):
    tblPr = table._tbl.find(qn("w:tblPr"))
    if tblPr is None:
        tblPr = OxmlElement("w:tblPr")
        table._tbl.insert(0, tblPr)
    for old_cm in tblPr.findall(qn("w:tblCellMar")):
        tblPr.remove(old_cm)
    cm = OxmlElement("w:tblCellMar")
    for side, val in (("top", str(top)), ("bottom", str(bottom)), ("left", str(left)), ("right", str(right))):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), val)
        el.set(qn("w:type"), "dxa")
        cm.append(el)
    tblPr.append(cm)


def main():
    doc = docx.Document(str(TARGET_DOCX))

    # ------------------------------------------------------------------
    # ITEM 1: Fix P[183] stray ref_5 / ref_12 hyperlinks & link [5], [12] cleanly
    # ------------------------------------------------------------------
    p183 = doc.paragraphs[183]
    removed_stray = 0
    for hl in list(p183._p.findall(qn("w:hyperlink"))):
        txt = "".join(t.text or "" for t in hl.findall(".//" + qn("w:t")))
        if txt in ("ref_5", "ref_12"):
            p183._p.remove(hl)
            removed_stray += 1

    # Now wrap literal "[5]" and "[12]" inside the run containing "như Ahn (HEMA) [5] hay Kerestecioglu et al. [12]"
    linked_5_12 = False
    for r in list(p183._p.findall(qn("w:r"))):
        t_el = r.find(qn("w:t"))
        if t_el is not None and t_el.text and "Ahn (HEMA) [5] hay Kerestecioglu et al. [12]" in t_el.text:
            orig_txt = t_el.text
            orig_rPr = r.find(qn("w:rPr"))
            parent = r.getparent()
            pos = list(parent).index(r)

            before, rest = orig_txt.split("[5]", 1)
            mid, after = rest.split("[12]", 1)

            def mk_run(val):
                nr = OxmlElement("w:r")
                if orig_rPr is not None:
                    nr.append(deepcopy(orig_rPr))
                nt = OxmlElement("w:t")
                nt.set(XML_SPACE, "preserve")
                nt.text = val
                nr.append(nt)
                return nr

            elems = []
            if before:
                elems.append(mk_run(before))
            elems.append(make_cit_hyperlink("ref_5", "[5]", orig_rPr))
            if mid:
                elems.append(mk_run(mid))
            elems.append(make_cit_hyperlink("ref_12", "[12]", orig_rPr))
            if after:
                elems.append(mk_run(after))

            for off, el in enumerate(elems):
                parent.insert(pos + off, el)
            parent.remove(r)
            linked_5_12 = True
            break

    print(f"[Item 1] Removed stray hyperlinks={removed_stray}, cleanly linked [5]&[12]={linked_5_12}")

    # ------------------------------------------------------------------
    # ITEM 2: Pull 3 spilled lines of P[471] onto Page 47 & raise Bảng 4.14 to 9pt
    # ------------------------------------------------------------------
    # Compact Bảng 4.13 (T[21])
    b413_ok = False
    for t in doc.tables:
        if t.rows[0].cells[0].text.strip() == "Phân loại" and len(t.columns) >= 3:
            set_cell_margins(t, top=25, bottom=25, left=60, right=60)
            for row in t.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        pPr = p._p.find(qn("w:pPr"))
                        if pPr is None:
                            pPr = OxmlElement("w:pPr")
                            p._p.insert(0, pPr)
                        for old_sp in pPr.findall(qn("w:spacing")):
                            pPr.remove(old_sp)
                        sp = OxmlElement("w:spacing")
                        sp.set(qn("w:before"), "0")
                        sp.set(qn("w:after"), "0")
                        sp.set(qn("w:line"), "240")
                        sp.set(qn("w:lineRule"), "auto")
                        pPr.append(sp)
            b413_ok = True
            break

    # Tighten empty paragraphs P[464], P[466] and 4.6.2 paragraphs P[467..471]
    for idx in (464, 466):
        p = doc.paragraphs[idx]
        if p.text.strip() == "":
            pPr = p._p.find(qn("w:pPr"))
            if pPr is None:
                pPr = OxmlElement("w:pPr")
                p._p.insert(0, pPr)
            for old_sp in pPr.findall(qn("w:spacing")):
                pPr.remove(old_sp)
            sp = OxmlElement("w:spacing")
            sp.set(qn("w:before"), "0")
            sp.set(qn("w:after"), "0")
            pPr.append(sp)
            rPr = pPr.find(qn("w:rPr"))
            if rPr is None:
                rPr = OxmlElement("w:rPr")
                pPr.append(rPr)
            for tag in (qn("w:sz"), qn("w:szCs")):
                for old in rPr.findall(tag):
                    rPr.remove(old)
            sz = OxmlElement("w:sz")
            sz.set(qn("w:val"), "4")  # 2 pt
            rPr.append(sz)

    for idx in (467, 468, 469, 470, 471):
        p = doc.paragraphs[idx]
        pPr = p._p.find(qn("w:pPr"))
        if pPr is None:
            pPr = OxmlElement("w:pPr")
            p._p.insert(0, pPr)
        for old_sp in pPr.findall(qn("w:spacing")):
            pPr.remove(old_sp)
        sp = OxmlElement("w:spacing")
        sp.set(qn("w:before"), "40")   # 2 pt
        sp.set(qn("w:after"), "40")    # 2 pt
        if idx >= 468:
            sp.set(qn("w:line"), "276")  # 1.15x
            sp.set(qn("w:lineRule"), "auto")
        pPr.append(sp)

    # Raise Bảng 4.14 font back to 9pt (sz=18) with clean 15 dxa padding
    b414_ok = False
    for t in doc.tables:
        if t.rows[0].cells[0].text.strip() == "Mã" and len(t.columns) == 9:
            set_cell_margins(t, top=15, bottom=15, left=45, right=45)
            for row in t.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        for r in p._p.findall(qn("w:r")):
                            rPr = r.find(qn("w:rPr"))
                            if rPr is None:
                                rPr = OxmlElement("w:rPr")
                                r.insert(0, rPr)
                            for tag in (qn("w:sz"), qn("w:szCs")):
                                for old in rPr.findall(tag):
                                    rPr.remove(old)
                            sz = OxmlElement("w:sz")
                            sz.set(qn("w:val"), "18")  # 9 pt
                            rPr.append(sz)
                            szCs = OxmlElement("w:szCs")
                            szCs.set(qn("w:val"), "18")
                            rPr.append(szCs)
            b414_ok = True
            break

    print(f"[Item 2] Bảng 4.13 compacted={b413_ok}, Bảng 4.14 set to 9pt={b414_ok}")

    doc.save(str(TARGET_DOCX))
    print(f"[Saved] {TARGET_DOCX} ({TARGET_DOCX.stat().st_size:,} bytes)")

    # Verify
    vdoc = docx.Document(str(TARGET_DOCX))
    vis_ref = [
        i for i, p in enumerate(vdoc.paragraphs) if "ref_" in p.text
    ] + [
        f"T[{ti}]" for ti, t in enumerate(vdoc.tables) for r in t.rows for c in r.cells if "ref_" in c.text
    ]
    bm_names = {
        bm.get(qn("w:name"))
        for bm in vdoc.element.body.findall(".//" + qn("w:bookmarkStart"))
        if bm.get(qn("w:name"), "").startswith("ref_")
    }
    ref_links = [
        hl for hl in vdoc.element.body.findall(".//" + qn("w:hyperlink"))
        if (hl.get(qn("w:anchor")) or "").startswith("ref_")
    ]
    tc_h = tc_b = seq_cnt = 0
    for p in vdoc.paragraphs:
        joined = "".join(it.text or "" for it in p._p.findall(".//" + qn("w:instrText")))
        if " TC " in joined and "\\f H" in joined:
            tc_h += 1
        if " TC " in joined and "\\f B" in joined:
            tc_b += 1
        if "SEQ " in joined:
            seq_cnt += 1

    print("\n=== POST-SAVE VERIFICATION ===")
    print(f"Visible 'ref_' occurrences in entire doc: {len(vis_ref)} (expected 0)")
    print(f"Bookmarks ref_1..ref_27: {len(bm_names)}/27, ref hyperlinks: {len(ref_links)}")
    print(f"TC fields: {tc_h} H + {tc_b} B (expected 4 + 22), SEQ fields: {seq_cnt} (expected 0)")
    print(f"P[183] snippet: ...{vdoc.paragraphs[183].text[320:470]}...")

    assert len(vis_ref) == 0
    assert len(bm_names) == 27
    assert tc_h == 4 and tc_b == 22 and seq_cnt == 0
    print("\nALL PHASE 11C HOTFIX ASSERTIONS PASSED!")


if __name__ == "__main__":
    main()
