r"""
Phase 11B Visual Audit Hotfix (in-place) on:
  C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx

Backup:
  C:\ncTLCN\draft_v2\22110366_BACKUP_BEFORE_PHASE11B.docx

Items:
1. Sync Judge source numbers in Mục 3.5 (P[374]) and Hạn chế #3 (P[488]) with Bảng 3.3 Single-Pass.
2. Remove <w:numPr> from P[372] so Mục 3.5 has exactly 5 numbered items (1..5).
3. Fix all glued-text cases after <w:hyperlink> and <m:oMath> across body and tables (0 remaining, 0 double spaces).
4. Compact Bảng 4.14 (pad=10 dxa, 8.5pt) + P[472]/P[473]/P[474] so Bảng 4.14 + analysis fit on 1 page.
5. Replace 3 delta "%" with "điểm phần trăm" in Mục 4.3 (P[417] & P[419]).
"""

import shutil
from copy import deepcopy
from pathlib import Path
import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

BASE_DIR = Path(r"C:\ncTLCN\draft_v2")
TARGET_DOCX = BASE_DIR / "22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx"
BACKUP_DOCX = BASE_DIR / "22110366_BACKUP_BEFORE_PHASE11B.docx"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
M_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

PUNCT_NO_SPACE = set(' \t\n.,;:)]–—/"”’?!-…')


def replace_text_in_paragraph_runs(paragraph, old_str, new_str):
    full_text = "".join(t.text or "" for t in paragraph._p.findall(".//" + qn("w:t")))
    if old_str not in full_text:
        return False
    for r in paragraph.runs:
        if old_str in r.text:
            r.text = r.text.replace(old_str, new_str, 1)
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
        ls = max(0, idx - s)
        le = min(len(txt), end_idx - s)
        if not first_done:
            node.text = txt[:ls] + new_str + txt[le:]
            node.set(XML_SPACE, "preserve")
            first_done = True
        else:
            node.text = txt[:ls] + txt[le:]
            node.set(XML_SPACE, "preserve")
    return first_done


def replace_in_omml(paragraph, old_str, new_str):
    cnt = 0
    for mt in paragraph._p.findall(".//" + M_NS + "t"):
        if mt.text and old_str in mt.text:
            mt.text = mt.text.replace(old_str, new_str)
            cnt += 1
    return cnt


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


def fix_glued_after_special(p_el):
    """Add 1 leading space to the next visible w:r after w:hyperlink or m:oMath if glued to a word."""
    fixed_hl = 0
    fixed_om = 0
    children = list(p_el)
    for idx, ch in enumerate(children):
        if ch.tag not in (qn("w:hyperlink"), M_NS + "oMath"):
            continue
        # Check if special element already ends with whitespace
        sp_txt = "".join(
            el.text or "" for el in ch.iter() if el.tag in (W_NS + "t", M_NS + "t")
        )
        if sp_txt.endswith((" ", "\t")):
            continue
        # Find next non-proofErr/non-bookmark sibling
        nxt = None
        for k in range(idx + 1, len(children)):
            cand = children[k]
            if cand.tag in (qn("w:proofErr"), qn("w:bookmarkStart"), qn("w:bookmarkEnd")):
                continue
            nxt = cand
            break
        if nxt is None or nxt.tag != qn("w:r"):
            continue
        # Skip field runs
        if nxt.find(qn("w:fldChar")) is not None or nxt.find(qn("w:instrText")) is not None:
            continue
        t_el = nxt.find(qn("w:t"))
        if t_el is None or not t_el.text:
            continue
        if t_el.text[0] not in PUNCT_NO_SPACE:
            t_el.text = " " + t_el.text
            t_el.set(XML_SPACE, "preserve")
            if ch.tag == qn("w:hyperlink"):
                fixed_hl += 1
            else:
                fixed_om += 1
    return fixed_hl, fixed_om


def main():
    assert TARGET_DOCX.exists(), f"Missing {TARGET_DOCX}"
    shutil.copy2(TARGET_DOCX, BACKUP_DOCX)
    print(f"[Backup] {BACKUP_DOCX} ({BACKUP_DOCX.stat().st_size:,} bytes)")

    doc = docx.Document(str(TARGET_DOCX))
    stats = {}

    # ------------------------------------------------------------------
    # ITEM 1: Sync Judge numbers in P[374] and P[488] with Bảng 3.3
    # ------------------------------------------------------------------
    p374_ok = False
    p488_ok = False
    for p in doc.paragraphs:
        if "Phạm vi sử dụng Proxy Judge (api.shopaikey.com) và kiểm định Two-proportion z-test" in p.text:
            replace_text_in_paragraph_runs(p, "C5 là 0,4033", "C5 là 0,2128")
            replace_text_in_paragraph_runs(p, "C6 là 0,4558", "C6 là 0,2870")
            replace_text_in_paragraph_runs(
                p,
                "1.173 lượt Google Direct, chiếm 48,9%, so với 1.227 lượt Proxy, chiếm 51,1%",
                "1.130 lượt live Google Direct (47,1%), 1.201 lượt live Proxy (50,0%) và 69 lượt cache (2,9%)",
            )
            replace_in_omml(p, "0,2229", "0,3380")
            replace_in_omml(p, "0,9494", "0,9956")
            replace_in_omml(p, "-3,2268", "-3,0236")
            replace_in_omml(p, "0,0013", "0,0025")
            p374_ok = True
        elif "Phạm vi kiểm định của Proxy Judge (api.shopaikey.com):" in p.text:
            replace_text_in_paragraph_runs(
                p,
                "1.173 Direct so với 1.227 Proxy",
                "1.130 live Direct, 1.201 live Proxy và 69 cache",
            )
            replace_in_omml(p, "-3,2268", "-3,0236")
            replace_in_omml(p, "0,0013", "0,0025")
            p488_ok = True
    stats["item1_p374_synced"] = p374_ok
    stats["item1_p488_synced"] = p488_ok

    # ------------------------------------------------------------------
    # ITEM 2: Remove <w:numPr> from P[372] so Mục 3.5 has exactly 5 items (1..5)
    # ------------------------------------------------------------------
    p372_fixed = False
    for p in doc.paragraphs:
        if p.text.startswith("Cần làm rõ rằng toàn bộ các bảng kết quả chính (Bảng 4.1 và Bảng 4.4)"):
            pPr = p._p.find(qn("w:pPr"))
            if pPr is not None:
                for np_el in pPr.findall(qn("w:numPr")):
                    pPr.remove(np_el)
                for ind_el in pPr.findall(qn("w:ind")):
                    pPr.remove(ind_el)
                ind = OxmlElement("w:ind")
                ind.set(qn("w:left"), "720")
                ind.set(qn("w:firstLine"), "0")
                pPr.append(ind)
                p372_fixed = True
                break
    stats["item2_p372_numpr_removed"] = p372_fixed

    # ------------------------------------------------------------------
    # ITEM 5 (run before Item 3 so spacing after OMML is also verified by Item 3):
    # Replace 3 "%" with "điểm phần trăm" in Mục 4.3 (P[417] & P[419])
    # ------------------------------------------------------------------
    m43_pp_hits = 0
    for p in doc.paragraphs:
        if "hiệu năng của Tầng 2 được phân tích trên toàn bộ 210 câu hỏi" in p.text or (
            "Nhánh RETRIEVE (" in p.text and "35,86% (71/198)" in p.text
        ):
            for om in list(p._p.findall(M_NS + "oMath")):
                for mt in om.findall(".//" + M_NS + "t"):
                    if mt.text in ("=+14,29%", "+9,05%", "+15,15%"):
                        mt.text = mt.text.rstrip("%")
                        # Insert run " điểm phần trăm" right after this oMath
                        nr = OxmlElement("w:r")
                        rPr = OxmlElement("w:rPr")
                        rFonts = OxmlElement("w:rFonts")
                        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                            rFonts.set(qn(attr), "Times New Roman")
                        rPr.append(rFonts)
                        nr.append(rPr)
                        nt = OxmlElement("w:t")
                        nt.set(XML_SPACE, "preserve")
                        nt.text = " điểm phần trăm"
                        nr.append(nt)
                        om.addnext(nr)
                        m43_pp_hits += 1
    stats["item5_m43_pp_fixed"] = m43_pp_hits

    # ------------------------------------------------------------------
    # ITEM 3: Fix glued text after <w:hyperlink> and <m:oMath>
    # ------------------------------------------------------------------
    hl_fixed_total = 0
    om_fixed_total = 0
    for p in doc.paragraphs:
        h, o = fix_glued_after_special(p._p)
        hl_fixed_total += h
        om_fixed_total += o
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                for p in c.paragraphs:
                    h, o = fix_glued_after_special(p._p)
                    hl_fixed_total += h
                    om_fixed_total += o
    stats["item3_glued_after_hyperlink_fixed"] = hl_fixed_total
    stats["item3_glued_after_omath_fixed"] = om_fixed_total

    # ------------------------------------------------------------------
    # ITEM 4: Compact Bảng 4.14 (10 dxa, 8.5pt) + P[472], P[473], P[474]
    # ------------------------------------------------------------------
    b414_ok = False
    for t in doc.tables:
        if t.rows[0].cells[0].text.strip() == "Mã" and len(t.columns) == 9:
            set_cell_margins(t, top=10, bottom=10, left=45, right=45)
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
                            sz.set(qn("w:val"), "17")  # 8.5 pt
                            rPr.append(sz)
                            szCs = OxmlElement("w:szCs")
                            szCs.set(qn("w:val"), "17")
                            rPr.append(szCs)
            b414_ok = True
            break

    p472_474_ok = 0
    for p in doc.paragraphs:
        if (
            p.text.startswith("Để kiểm chứng trực tiếp rằng nhánh định tuyến Macro-Intent của C6")
            or p.text.startswith("Bảng 4.14.")
            or p.text.startswith("Số liệu tại Bảng 4.14 xác nhận tỷ lệ định tuyến đúng 8/8")
        ):
            pPr = p._p.find(qn("w:pPr"))
            if pPr is None:
                pPr = OxmlElement("w:pPr")
                p._p.insert(0, pPr)
            for old_sp in pPr.findall(qn("w:spacing")):
                pPr.remove(old_sp)
            sp = OxmlElement("w:spacing")
            sp.set(qn("w:before"), "40")   # 2 pt
            sp.set(qn("w:after"), "40")    # 2 pt
            sp.set(qn("w:line"), "264")    # 1.10x
            sp.set(qn("w:lineRule"), "auto")
            pPr.append(sp)
            p472_474_ok += 1

    stats["item4_b414_compacted"] = b414_ok
    stats["item4_p472_474_tightened"] = p472_474_ok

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

    old_kws = ["0,4033", "0,4558", "0,2229", "1.173", "1.227", "3,2268", "0,0013"]
    rem_old = []
    for i, p in enumerate(vdoc.paragraphs):
        full = "".join(el.text or "" for el in p._p.iter() if el.tag in (W_NS + "t", M_NS + "t"))
        for k in old_kws:
            if k in full:
                rem_old.append((f"P[{i}]", k))
    for ti, t in enumerate(vdoc.tables):
        for ri, r in enumerate(t.rows):
            for ci, c in enumerate(r.cells):
                for k in old_kws:
                    if k in c.text:
                        rem_old.append((f"T[{ti}]R[{ri}]C[{ci}]", k))

    # Check P[370..375] numPr
    m35_numpr = []
    for idx in range(370, 376):
        pPr = vdoc.paragraphs[idx]._p.find(qn("w:pPr"))
        has_n = pPr is not None and pPr.find(qn("w:numPr")) is not None
        m35_numpr.append((idx, has_n))

    # Check remaining glued after hyperlink / oMath
    rem_hl = rem_om = 0
    for p in vdoc.paragraphs:
        h, o = fix_glued_after_special(p._p)
        rem_hl += h
        rem_om += o
    for t in vdoc.tables:
        for r in t.rows:
            for c in r.cells:
                for p in c.paragraphs:
                    h, o = fix_glued_after_special(p._p)
                    rem_hl += h
                    rem_om += o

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
        joined_instr = "".join(it.text or "" for it in p._p.findall(".//" + qn("w:instrText")))
        if " TC " in joined_instr and "\\f H" in joined_instr:
            tc_h += 1
        if " TC " in joined_instr and "\\f B" in joined_instr:
            tc_b += 1
        if "SEQ " in joined_instr:
            seq_cnt += 1

    print(f"Valid docx reopened! paragraphs={len(vdoc.paragraphs)}, tables={len(vdoc.tables)}")
    print(f"Remaining old Judge strings: {len(rem_old)} -> {rem_old}")
    print(f"Mục 3.5 P[370..375] numPr flags: {m35_numpr} (count True = {sum(1 for _, x in m35_numpr if x)})")
    print(f"Remaining glued after hyperlink={rem_hl}, after oMath={rem_om} (expected 0, 0)")
    print(f"Bookmarks ref_1..ref_27: {len(bm_names)}/27, ref hyperlinks: {len(ref_links)}")
    print(f"TC fields: {tc_h} H + {tc_b} B (expected 4 + 22), SEQ fields: {seq_cnt} (expected 0)")

    assert len(rem_old) == 0
    assert sum(1 for _, x in m35_numpr if x) == 5 and not m35_numpr[2][1]
    assert rem_hl == 0 and rem_om == 0
    assert len(bm_names) == 27 and len(ref_links) == 152
    assert tc_h == 4 and tc_b == 22 and seq_cnt == 0
    assert m43_pp_hits == 3
    print("\nALL PHASE 11B HOTFIX ASSERTIONS PASSED!")


if __name__ == "__main__":
    main()
