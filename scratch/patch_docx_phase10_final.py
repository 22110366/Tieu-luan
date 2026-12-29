r"""
Phase 10 Final Polish before PDF Submission (in-place) on:
  C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx

Backup:
  C:\ncTLCN\draft_v2\22110366_BACKUP_BEFORE_PHASE10_FINAL.docx

Items:
1. Update Kết luận Về RQ3 (P[479]) to separate C5 vs C4 paired McNemar p-value from C6 descriptive Bootstrap Acc
   while preserving the [3] internal hyperlink.
2. Append 1 methodological limitation sentence to Mục 3.5 ý 2 (P[371]) clarifying C2 (Always Top-5) vs C5
   (Adaptive-k, K_min = 3 with real subscript).
3. Standardize "điểm phần trăm" for QA Accuracy deltas (ΔAcc) in P[371], P[383], P[384], P[404], P[405],
   P[430], P[445], P[477], keeping "%" untouched for relative token/latency/efficiency ratios.
4. Compact Bảng 4.14 (T[22]) + P[472] to pull 2 orphan lines from page 49 back onto page 48.
5. Compact the 4 Appendix A prompt boxes (T[23..26], 9.5pt, ls=1.0, sa=1pt, pad=40dxa, remove cantSplit)
   and set keepNext on A.1/A.1.1/A.1.2/A.2/A.3 headings + metadata lines.
"""

import shutil
from copy import deepcopy
from pathlib import Path
import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

BASE_DIR = Path(r"C:\ncTLCN\draft_v2")
TARGET_DOCX = BASE_DIR / "22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx"
BACKUP_DOCX = BASE_DIR / "22110366_BACKUP_BEFORE_PHASE10_FINAL.docx"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


def replace_text_in_paragraph_runs(paragraph, old_str, new_str, replace_all=False):
    count = 0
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
                local_start = max(0, idx - s)
                local_end = min(len(txt), end_idx - s)
                if not first_done:
                    node.text = txt[:local_start] + new_str + txt[local_end:]
                    node.set(XML_SPACE, "preserve")
                    first_done = True
                else:
                    node.text = txt[:local_start] + txt[local_end:]
                    node.set(XML_SPACE, "preserve")

        count += 1
        if not replace_all:
            break
    return count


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
    assert TARGET_DOCX.exists(), f"Missing {TARGET_DOCX}"
    shutil.copy2(TARGET_DOCX, BACKUP_DOCX)
    print(f"[Backup] {BACKUP_DOCX} ({BACKUP_DOCX.stat().st_size:,} bytes)")

    doc = docx.Document(str(TARGET_DOCX))
    stats = {}

    # ------------------------------------------------------------------
    # ITEM 1: Update Kết luận Về RQ3 (P[479]), keeping hyperlink [3] intact
    # ------------------------------------------------------------------
    rq3_old = (
        "Về RQ3: Khi áp dụng nguyên bộ tham số đóng băng sang Lát cắt 2 OOD, tỷ lệ chuyển lên Tầng 2 "
        "ổn định ở 10,75% (≤ 15%) và C5/C6 chưa ghi nhận khác biệt độ chính xác có ý nghĩa thống kê "
        "so với C4 (29,70% so với 31,23%, p = 0,51896) nhưng tiết kiệm 20,5% prompt tokens."
    )
    rq3_new = (
        "Về RQ3: Khi áp dụng nguyên bộ tham số đóng băng sang Lát cắt 2 OOD, tỷ lệ truy vấn chuyển lên "
        "Tầng 2 ổn định ở 10,75% (≤ 15%). Cấu hình C5 đạt Bootstrap QA Accuracy 29,70% ± 2,25%, chưa ghi "
        "nhận khác biệt có ý nghĩa thống kê so với C4 (31,23% ± 2,37%, Paired Exact McNemar p = 0,51896), "
        "trong khi tiết kiệm 20,5% prompt tokens; cấu hình C6 cũng đạt mức Bootstrap QA Accuracy tương "
        "ứng là 29,70% (kết quả mô tả, tách biệt với kiểm định cặp C5 vs C4)."
    )
    rq3_fixed = False
    rq3_final_text = ""
    for p in doc.paragraphs:
        if p.text.startswith("Về RQ3:"):
            if replace_text_in_paragraph_runs(p, rq3_old, rq3_new) > 0:
                rq3_fixed = True
                rq3_final_text = p.text
                break
    stats["item1_rq3_updated"] = rq3_fixed

    # ------------------------------------------------------------------
    # ITEM 2: Append methodological limitation sentence in Mục 3.5 ý 2 (P[371])
    # ------------------------------------------------------------------
    m35_anchor = "và số ca bỏ sót truy xuất (8 xuống 2 ca)."
    m35_addition = (
        "và số ca bỏ sót truy xuất (8 xuống 2 ca). "
        "Ngoài ra, do cấu hình C2 sử dụng cơ chế Always Top-5 khác với cơ chế cắt thích ứng "
        "Adaptive-k (K_min = 3) của C5, các mức cải thiện ước lượng này chỉ mang tính tham khảo "
        "từ kết quả đối chứng sẵn có chứ không thay thế cho phép chạy lại đầy đủ toàn bộ pipeline "
        "C5 với prompt tiếng Anh."
    )
    m35_p = None
    m35_lim_added = False
    for p in doc.paragraphs:
        if "Biến nhiễu ngôn ngữ (Language Priming Confounder)" in p.text:
            m35_p = p
            if replace_text_in_paragraph_runs(p, m35_anchor, m35_addition) > 0:
                convert_kmin_in_element(p._p)
                m35_lim_added = True
            break
    stats["item2_m35_limitation_added"] = m35_lim_added

    # ------------------------------------------------------------------
    # ITEM 3: Standardize "điểm phần trăm" for QA Accuracy deltas (ΔAcc)
    # ------------------------------------------------------------------
    delta_count = 0

    # P[371]
    if m35_p is not None:
        delta_count += replace_text_in_paragraph_runs(m35_p, "+0,22%", "+0,22 điểm phần trăm", replace_all=True)
        delta_count += replace_text_in_paragraph_runs(m35_p, "+0,25%", "+0,25 điểm phần trăm", replace_all=True)

    # Other target paragraphs by exact anchor matching
    targeted_subs = [
        ("ΔAcc = +6,45%", "ΔAcc = +6,45%", "ΔAcc = +6,45 điểm phần trăm"),
        ("vượt C1 tới +25,50%", "vượt C1 tới +25,50%", "vượt C1 tới +25,50 điểm phần trăm"),
        ("ΔAcc = -1,50%", "ΔAcc = -1,50%", "ΔAcc = -1,50 điểm phần trăm"),
        ("(+2,74% độ chính xác", "(+2,74% độ chính xác", "(+2,74 điểm phần trăm độ chính xác"),
        ("vượt C1 (+6,45%)", "vượt C1 (+6,45%)", "vượt C1 (+6,45 điểm phần trăm)"),
    ]
    for p in doc.paragraphs:
        for anchor, old_s, new_s in targeted_subs:
            if anchor in p.text:
                delta_count += replace_text_in_paragraph_runs(p, old_s, new_s)

        # P[384]
        if "C5 vẫn thấp hơn có ý nghĩa thống kê so với C2 (-3,37%" in p.text:
            for old_s, new_s in [
                ("-3,37%", "-3,37 điểm phần trăm"),
                ("-1,80%", "-1,80 điểm phần trăm"),
                ("-1,35%", "-1,35 điểm phần trăm"),
                ("-1,29%", "-1,29 điểm phần trăm"),
                ("+0,06%", "+0,06 điểm phần trăm"),
            ]:
                delta_count += replace_text_in_paragraph_runs(p, old_s, new_s)

        # P[445]
        if "C9 vượt trội có ý nghĩa thống kê trước C1 (+10,94%" in p.text:
            for old_s, new_s in [
                ("+10,94%", "+10,94 điểm phần trăm"),
                ("+4,49%", "+4,49 điểm phần trăm"),
                ("+4,43%", "+4,43 điểm phần trăm"),
                ("+3,14%", "+3,14 điểm phần trăm"),
                ("+2,69%", "+2,69 điểm phần trăm"),
                ("+1,12%", "+1,12 điểm phần trăm"),
            ]:
                delta_count += replace_text_in_paragraph_runs(p, old_s, new_s)

    stats["item3_delta_pp_replacements"] = delta_count

    # ------------------------------------------------------------------
    # ITEM 4: Compact Bảng 4.14 (T[22]) & P[472] so P[472] stays on page 48
    # ------------------------------------------------------------------
    b414_fixed = False
    for t in doc.tables:
        if t.rows[0].cells[0].text.strip() == "Mã" and len(t.columns) == 9:
            set_cell_margins(t, top=25, bottom=25, left=50, right=50)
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
                        ind = pPr.find(qn("w:ind"))
                        if ind is None:
                            ind = OxmlElement("w:ind")
                            pPr.append(ind)
                        ind.set(qn("w:left"), "0")
                        ind.set(qn("w:right"), "0")
                        ind.set(qn("w:firstLine"), "0")
                        for r in p._p.findall(qn("w:r")):
                            rPr = r.find(qn("w:rPr"))
                            if rPr is None:
                                rPr = OxmlElement("w:rPr")
                                r.insert(0, rPr)
                            for tag in (qn("w:sz"), qn("w:szCs")):
                                for old in rPr.findall(tag):
                                    rPr.remove(old)
                            sz = OxmlElement("w:sz")
                            sz.set(qn("w:val"), "16")  # 8 pt
                            rPr.append(sz)
                            szCs = OxmlElement("w:szCs")
                            szCs.set(qn("w:val"), "16")
                            rPr.append(szCs)
            b414_fixed = True
            break

    p472_fixed = False
    for i, p in enumerate(doc.paragraphs):
        if p.text.startswith("Số liệu tại Bảng 4.14 xác nhận tỷ lệ định tuyến đúng 8/8"):
            pPr = p._p.find(qn("w:pPr"))
            if pPr is None:
                pPr = OxmlElement("w:pPr")
                p._p.insert(0, pPr)
            for old_sp in pPr.findall(qn("w:spacing")):
                pPr.remove(old_sp)
            sp = OxmlElement("w:spacing")
            sp.set(qn("w:before"), "40")   # 2 pt
            sp.set(qn("w:after"), "40")    # 2 pt
            sp.set(qn("w:line"), "276")    # 1.15x
            sp.set(qn("w:lineRule"), "auto")
            pPr.append(sp)
            p472_fixed = True
            # Shrink trailing empty paragraph right before PHẦN 3
            if i + 1 < len(doc.paragraphs) and doc.paragraphs[i + 1].text.strip() == "":
                ep = doc.paragraphs[i + 1]
                epPr = ep._p.find(qn("w:pPr"))
                if epPr is None:
                    epPr = OxmlElement("w:pPr")
                    ep._p.insert(0, epPr)
                for old_sp in epPr.findall(qn("w:spacing")):
                    epPr.remove(old_sp)
                esp = OxmlElement("w:spacing")
                esp.set(qn("w:before"), "0")
                esp.set(qn("w:after"), "0")
                epPr.append(esp)
            break

    stats["item4_b414_compacted"] = b414_fixed
    stats["item4_p472_tightened"] = p472_fixed

    # ------------------------------------------------------------------
    # ITEM 5: Compact 4 Appendix A prompt boxes (#FAFAFA) & keepNext on headers
    # ------------------------------------------------------------------
    prompt_boxes_fixed = 0
    for t in doc.tables:
        fills = {
            (shd.get(qn("w:fill")) or "").upper()
            for r in t.rows for c in r.cells
            for shd in c._tc.findall(qn("w:tcPr") + "/" + qn("w:shd"))
        }
        if "FAFAFA" in fills:
            set_cell_margins(t, top=40, bottom=40, left=100, right=100)
            for tr in t._tbl.findall(qn("w:tr")):
                trPr = tr.find(qn("w:trPr"))
                if trPr is not None:
                    for cs in trPr.findall(qn("w:cantSplit")):
                        trPr.remove(cs)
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
                        sp.set(qn("w:after"), "20")   # 1 pt
                        sp.set(qn("w:line"), "240")   # 1.0x
                        sp.set(qn("w:lineRule"), "auto")
                        pPr.append(sp)
                        for r in p._p.findall(qn("w:r")):
                            rPr = r.find(qn("w:rPr"))
                            if rPr is None:
                                rPr = OxmlElement("w:rPr")
                                r.insert(0, rPr)
                            for tag in (qn("w:sz"), qn("w:szCs")):
                                for old in rPr.findall(tag):
                                    rPr.remove(old)
                            sz = OxmlElement("w:sz")
                            sz.set(qn("w:val"), "19")  # 9.5 pt
                            rPr.append(sz)
                            szCs = OxmlElement("w:szCs")
                            szCs.set(qn("w:val"), "19")
                            rPr.append(szCs)
            prompt_boxes_fixed += 1

    app_a_keepnext = 0
    for p in doc.paragraphs:
        if p.text.startswith((
            "A.1.", "A.1.1.", "A.1.2.", "A.2.", "A.3.",
            "Nguồn mã lệnh:", "Tham số gọi API:", "Tham số gọi mô hình:",
        )):
            pPr = p._p.find(qn("w:pPr"))
            if pPr is None:
                pPr = OxmlElement("w:pPr")
                p._p.insert(0, pPr)
            if pPr.find(qn("w:keepNext")) is None:
                pPr.append(OxmlElement("w:keepNext"))
            app_a_keepnext += 1

    stats["item5_prompt_boxes_compacted"] = prompt_boxes_fixed
    stats["item5_appendix_a_keepnext"] = app_a_keepnext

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

    rem_kmin = sum(
        1 for r in vdoc.element.body.findall(".//" + qn("w:r"))
        if r.find(qn("w:instrText")) is None and r.find(qn("w:fldChar")) is None
        and r.find(qn("w:t")) is not None and r.find(qn("w:t")).text
        and ("Kmin" in r.find(qn("w:t")).text or "K_min" in r.find(qn("w:t")).text)
    )

    m35_final_text = next(p.text for p in vdoc.paragraphs if "Biến nhiễu ngôn ngữ (Language Priming Confounder)" in p.text)
    rq3_verify_text = next(p.text for p in vdoc.paragraphs if p.text.startswith("Về RQ3:"))

    print(f"Valid docx reopened! paragraphs={len(vdoc.paragraphs)}, tables={len(vdoc.tables)}")
    print(f"Bookmarks ref_1..ref_27: {len(bm_names)}/27, ref hyperlinks: {len(ref_links)}")
    print(f"TC fields: {tc_h} H + {tc_b} B (expected 4 + 22), SEQ fields: {seq_cnt} (expected 0)")
    print(f"Blue caption runs: {blue_caps} (expected 0), Tables #E6E6E6: {rem_e6} (expected 0)")
    print(f"Remaining non-subscript Kmin/K_min runs: {rem_kmin} (expected 0)")
    print(f"\n[Về RQ3 (full)]:\n  {rq3_verify_text}")
    print(f"\n[Mục 3.5 ý 2 (tail)]:\n  ...{m35_final_text[m35_final_text.find('Cụ thể về cách tính'):]}")

    assert len(bm_names) == 27
    assert len(ref_links) == 152
    assert tc_h == 4 and tc_b == 22 and seq_cnt == 0
    assert blue_caps == 0 and rem_e6 == 0 and rem_kmin == 0
    assert rq3_fixed and m35_lim_added and b414_fixed and p472_fixed and prompt_boxes_fixed == 4
    print("\nALL PHASE 10 FINAL ASSERTIONS PASSED!")


if __name__ == "__main__":
    main()
