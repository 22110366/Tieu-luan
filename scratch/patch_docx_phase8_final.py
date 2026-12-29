r"""
Phase 8 Final Consistency Polish (in-place) on:
  C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx

Backup:
  C:\ncTLCN\draft_v2\22110366_BACKUP_BEFORE_PHASE8_FINAL.docx

Items:
1. Remove gray header shading (#E6E6E6) from all 20 data tables (keep #FAFAFA prompt boxes in Appendix A).
2. Clarify TA-ARE English mini-ablation nature in Mục 3.5 ý 2 (P[371]) and Kết luận Về RQ2 (P[477]).
3. Refine academic phrasing:
   - "lưu lượng leo thang lên Tầng 2" (P[196]) -> "tỷ lệ truy vấn chuyển lên Tầng 2"
   - "lưu lượng leo thang Tầng 2" (P[405]) -> "tỷ lệ truy vấn chuyển lên Tầng 2"
   - "lưu lượng Tầng 2" (P[478]) -> "tỷ lệ chuyển lên Tầng 2"
   - "khắc phục hoàn toàn" (P[370], P[374]) -> "khắc phục"; (P[489]) -> "sửa"
   - "Đã khắc phục triệt để sang Single-Pass (Dòng 44)" (Bảng PL.B) -> "Đã sửa sang Single-Pass (Dòng 44)"
4. Convert any remaining non-subscript Kmin / K_min runs to K + subscript min.
"""

import shutil
from copy import deepcopy
from pathlib import Path
import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

BASE_DIR = Path(r"C:\ncTLCN\draft_v2")
TARGET_DOCX = BASE_DIR / "22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx"
BACKUP_DOCX = BASE_DIR / "22110366_BACKUP_BEFORE_PHASE8_FINAL.docx"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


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


def convert_kmin_in_element(container_el):
    """Convert non-subscript 'Kmin' or 'K_min' inside visible w:r elements (including inside hyperlinks)."""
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


def main():
    assert TARGET_DOCX.exists(), f"Missing {TARGET_DOCX}"
    shutil.copy2(TARGET_DOCX, BACKUP_DOCX)
    print(f"[Backup] {BACKUP_DOCX} ({BACKUP_DOCX.stat().st_size:,} bytes)")

    doc = docx.Document(str(TARGET_DOCX))
    stats = {}

    # ------------------------------------------------------------------
    # ITEM 1: Remove #E6E6E6 gray header shading across all tables
    # ------------------------------------------------------------------
    tables_unshaded = 0
    cells_unshaded = 0
    for t in doc.tables:
        t_had = False
        for r in t.rows:
            for c in r.cells:
                tcPr = c._tc.find(qn("w:tcPr"))
                if tcPr is None:
                    continue
                for shd in list(tcPr.findall(qn("w:shd"))):
                    fill = (shd.get(qn("w:fill")) or "").upper()
                    if fill == "E6E6E6":
                        tcPr.remove(shd)
                        cells_unshaded += 1
                        t_had = True
        if t_had:
            tables_unshaded += 1
    stats["item1_tables_unshaded"] = tables_unshaded
    stats["item1_cells_unshaded"] = cells_unshaded

    # ------------------------------------------------------------------
    # ITEM 2: Clarify TA-ARE English mini-ablation in 3.5 ý 2 & Về RQ2
    # ------------------------------------------------------------------
    m35_fixed = False
    m35_new_text = ""
    old_35 = "Biến nhiễu ngôn ngữ (Language Priming Confounder) và khắc phục nhiễu đa ngữ tại Tầng 2:"
    new_35 = "Biến nhiễu ngôn ngữ (Language Priming Confounder) và kiểm tra ảnh hưởng đa ngữ tại Tầng 2:"
    for p in doc.paragraphs:
        if old_35 in p.text:
            if replace_text_in_paragraph_runs(p, old_35, new_35):
                m35_fixed = True
                m35_new_text = p.text
                break
    stats["item2_m35_heading_fixed"] = m35_fixed

    rq2_fixed = False
    rq2_new_text = ""
    old_rq2 = (
        "Thực nghiệm đối chứng đồng bộ tiếng Anh cho prompt Tầng 2 cũng giảm 27,27% "
        "phụ phí token ở Lát cắt 2 và giảm False Negative ở Lát cắt 1 từ 8 xuống 2 ca."
    )
    new_rq2 = (
        "Thực nghiệm đối chứng bổ sung (mini-ablation) đồng bộ tiếng Anh trên 253 lượt Tầng 2 "
        "cho thấy có thể giảm thêm 27,27% phụ phí token ở Lát cắt 2 và giảm False Negative ở "
        "Lát cắt 1 từ 8 xuống 2 ca, trong khi các bảng kết quả chính (Bảng 4.1, Bảng 4.4) "
        "vẫn sử dụng bản prompt tiếng Việt đã đóng băng."
    )
    for p in doc.paragraphs:
        if "Về RQ2:" in p.text and old_rq2 in p.text:
            if replace_text_in_paragraph_runs(p, old_rq2, new_rq2):
                rq2_fixed = True
                rq2_new_text = p.text
                break
    stats["item2_rq2_fixed"] = rq2_fixed

    # ------------------------------------------------------------------
    # ITEM 3: Natural academic phrasing & moderate absolute claims
    # ------------------------------------------------------------------
    p_replacements = [
        ("lưu lượng leo thang lên Tầng 2", "tỷ lệ truy vấn chuyển lên Tầng 2"),
        ("lưu lượng leo thang Tầng 2", "tỷ lệ truy vấn chuyển lên Tầng 2"),
    ]
    luu_luong_fixed = 0
    for p in doc.paragraphs:
        for old_s, new_s in p_replacements:
            if old_s in p.text:
                if replace_text_in_paragraph_runs(p, old_s, new_s):
                    luu_luong_fixed += 1
        if "Về RQ3:" in p.text and "lưu lượng Tầng 2" in p.text:
            if replace_text_in_paragraph_runs(p, "lưu lượng Tầng 2", "tỷ lệ chuyển lên Tầng 2"):
                luu_luong_fixed += 1
    stats["item3_luu_luong_fixed"] = luu_luong_fixed

    khac_phuc_fixed = 0
    for p in doc.paragraphs:
        if "khắc phục hoàn toàn" in p.text:
            if "Sau khi khắc phục hoàn toàn lỗi cắt hai lượt" in p.text:
                if replace_text_in_paragraph_runs(p, "Sau khi khắc phục hoàn toàn lỗi cắt hai lượt", "Sau khi sửa lỗi cắt hai lượt"):
                    khac_phuc_fixed += 1
            else:
                if replace_text_in_paragraph_runs(p, "khắc phục hoàn toàn", "khắc phục"):
                    khac_phuc_fixed += 1

    plb_fixed = False
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                for p in c.paragraphs:
                    if "Đã khắc phục triệt để sang Single-Pass (Dòng 44)" in p.text:
                        if replace_text_in_paragraph_runs(
                            p,
                            "Đã khắc phục triệt để sang Single-Pass (Dòng 44)",
                            "Đã sửa sang Single-Pass (Dòng 44)",
                        ):
                            plb_fixed = True
    stats["item3_khac_phuc_fixed"] = khac_phuc_fixed
    stats["item3_plb_d39_fixed"] = plb_fixed

    # ------------------------------------------------------------------
    # ITEM 4: Convert remaining non-subscript Kmin / K_min runs
    # ------------------------------------------------------------------
    kmin_converted = 0
    for p in doc.paragraphs:
        kmin_converted += convert_kmin_in_element(p._p)
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                for p in c.paragraphs:
                    kmin_converted += convert_kmin_in_element(p._p)
    stats["item4_kmin_subscript_converted"] = kmin_converted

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

    rem_e6_tables = 0
    for t in vdoc.tables:
        if any(
            (shd.get(qn("w:fill")) or "").upper() == "E6E6E6"
            for r in t.rows for c in r.cells
            for shd in c._tc.findall(qn("w:tcPr") + "/" + qn("w:shd"))
        ):
            rem_e6_tables += 1

    all_texts = [p.text for p in vdoc.paragraphs] + [
        c.text for t in vdoc.tables for r in t.rows for c in r.cells
    ]
    rem_ll_leo_thang = sum(1 for txt in all_texts if "lưu lượng leo thang" in txt)
    rem_kp_ht = sum(1 for txt in all_texts if "khắc phục hoàn toàn" in txt or "khắc phục triệt để" in txt)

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
                c = rPr.find(qn("w:color")) if rPr is not None else None
                if c is not None and (c.get(qn("w:val")) != "000000" or c.get(qn("w:themeColor")) is not None):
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

    rem_kmin = 0
    for r in vdoc.element.body.findall(".//" + qn("w:r")):
        if r.find(qn("w:instrText")) is not None or r.find(qn("w:fldChar")) is not None:
            continue
        t_el = r.find(qn("w:t"))
        if t_el is not None and t_el.text and ("Kmin" in t_el.text or "K_min" in t_el.text):
            rem_kmin += 1

    print(f"Valid docx reopened! paragraphs={len(vdoc.paragraphs)}, tables={len(vdoc.tables)}")
    print(f"Tables remaining with #E6E6E6 header shading: {rem_e6_tables} (expected 0)")
    print(f"Remaining 'lưu lượng leo thang': {rem_ll_leo_thang} (expected 0)")
    print(f"Remaining 'khắc phục hoàn toàn'/'khắc phục triệt để': {rem_kp_ht} (expected 0)")
    print(f"Remaining non-subscript Kmin/K_min runs: {rem_kmin} (expected 0)")
    print(f"Bookmarks ref_1..ref_27: {len(bm_names)}/27, ref hyperlinks: {len(ref_links)}")
    print(f"TC fields: {tc_h} H + {tc_b} B (expected 4 + 22), SEQ fields: {seq_cnt} (expected 0)")
    print(f"Blue caption runs: {blue_caps} (expected 0)")

    print(f"\n[Mục 3.5 ý 2 (first 220 chars)]:\n  {m35_new_text[:220]}...")
    print(f"\n[Về RQ2 (full)]:\n  {rq2_new_text}")

    assert rem_e6_tables == 0
    assert rem_ll_leo_thang == 0
    assert rem_kp_ht == 0
    assert rem_kmin == 0
    assert len(bm_names) == 27
    assert tc_h == 4 and tc_b == 22 and seq_cnt == 0
    assert blue_caps == 0
    assert m35_fixed and rq2_fixed and plb_fixed
    print("\nALL PHASE 8 FINAL ASSERTIONS PASSED!")


if __name__ == "__main__":
    main()
