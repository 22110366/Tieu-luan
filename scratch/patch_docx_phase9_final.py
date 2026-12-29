r"""
Phase 9 Academic Final Polish (in-place) on:
  C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx

Backup:
  C:\ncTLCN\draft_v2\22110366_BACKUP_BEFORE_PHASE9_FINAL.docx

Items:
1. Sync Mục 4.6.1 (P[457]) with TA-ARE English mini-ablation (insert clarifying paragraph right before P[457]).
2. Add verbatim TA-ARE English prompt (prompt_lang="en") into Phụ lục A.1 (split into A.1.1 & A.1.2)
   and sync exact line range of build_ta_are_prompt() (dòng 299–390) in both Phụ lục A.1 and Bảng PL.C2.
3. Explain exact indirect estimation of +0,22% (4/1.782) and +0,25% (1/400) in Mục 3.5 ý 2 (P[371])
   verified directly from data/phase1c_ta_are_en_ablation_summary.json & scratch/run_phase1c_ta_are_lang_ablation.py.
4. Standardize statistical terminology for p >= 0.05 (remove "tương đương thống kê", "tương đương về mặt thống kê",
   "đóng hoàn toàn khoảng cách") across paragraphs and tables (Bảng 4.2, 4.5, 4.11).
5. Keep Bảng PL.C & Bảng PL.C2 compact with cantSplit + keep_with_next + compact cell margins so Bảng PL.C2
   does not spill an orphan row onto a trailing page.
"""

import shutil
from copy import deepcopy
from pathlib import Path
import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

BASE_DIR = Path(r"C:\ncTLCN\draft_v2")
TARGET_DOCX = BASE_DIR / "22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx"
BACKUP_DOCX = BASE_DIR / "22110366_BACKUP_BEFORE_PHASE9_FINAL.docx"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

PROMPT_TA_ARE_EN_VERBATIM = """You are a Retrieval Gating Arbitrator for an AI Agent with long-term memory.
Task: Decide whether the current question requires retrieving information from long-term conversational memory to answer accurately.

[TEMPORAL & RECENT CONTEXT]
- Current date: {date_str}
- Most recent conversation topic: {gist_str}

[BALANCED 4-SHOT EXAMPLES]
Example 1:
Context: The user is planning their study schedule.
Question: "Which certification did I say I wanted to take next month?"
Decision: YES (Requires retrieving personal details mentioned in past sessions)

Example 2:
Context: Discussing Python programming.
Question: "How does List Comprehension work in Python?"
Decision: NO (General parametric knowledge, no long-term memory retrieval needed)

Example 3:
Context: Discussing daily work tasks.
Question: "Did I ask you yesterday to remind me who to send the email to?"
Decision: YES (Depends on specific past events and temporal details)

Example 4:
Context: Discussing a travel itinerary just suggested.
Question: "That sounds great! Can you explain destination number 2 in more detail?"
Decision: NO (Local follow-up to immediate context, no long-term retrieval needed)

[QUESTION TO EVALUATE]
Question: "{query}"

Respond with strictly one token: [YES] if long-term memory retrieval is needed, or [NO] if it is not needed.
Decision:"""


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


def make_paragraph_like(ref_p, text, bold=False, italic=False, sz_half_pts=None):
    new_p = OxmlElement("w:p")
    ref_pPr = ref_p._p.find(qn("w:pPr"))
    if ref_pPr is not None:
        new_p.append(deepcopy(ref_pPr))
    r = OxmlElement("w:r")
    ref_runs = ref_p._p.findall(qn("w:r"))
    if ref_runs and ref_runs[0].find(qn("w:rPr")) is not None:
        rPr = deepcopy(ref_runs[0].find(qn("w:rPr")))
    else:
        rPr = OxmlElement("w:rPr")
        rFonts = OxmlElement("w:rFonts")
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rFonts.set(qn(attr), "Times New Roman")
        rPr.append(rFonts)
    for tag in (qn("w:b"), qn("w:bCs"), qn("w:i"), qn("w:iCs")):
        for old in rPr.findall(tag):
            rPr.remove(old)
    if bold:
        rPr.append(OxmlElement("w:b"))
        rPr.append(OxmlElement("w:bCs"))
    if italic:
        rPr.append(OxmlElement("w:i"))
        rPr.append(OxmlElement("w:iCs"))
    if sz_half_pts is not None:
        for tag in (qn("w:sz"), qn("w:szCs")):
            for old in rPr.findall(tag):
                rPr.remove(old)
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), sz_half_pts)
        rPr.append(sz)
        szCs = OxmlElement("w:szCs")
        szCs.set(qn("w:val"), sz_half_pts)
        rPr.append(szCs)
    r.append(rPr)
    t = OxmlElement("w:t")
    t.set(XML_SPACE, "preserve")
    t.text = text
    r.append(t)
    new_p.append(r)
    return new_p


def set_cant_split(table):
    for tr in table._tbl.findall(qn("w:tr")):
        trPr = tr.find(qn("w:trPr"))
        if trPr is None:
            trPr = OxmlElement("w:trPr")
            tr.insert(0, trPr)
        if trPr.find(qn("w:cantSplit")) is None:
            trPr.append(OxmlElement("w:cantSplit"))


def main():
    assert TARGET_DOCX.exists(), f"Missing {TARGET_DOCX}"
    shutil.copy2(TARGET_DOCX, BACKUP_DOCX)
    print(f"[Backup] {BACKUP_DOCX} ({BACKUP_DOCX.stat().st_size:,} bytes)")

    doc = docx.Document(str(TARGET_DOCX))
    stats = {}

    # ------------------------------------------------------------------
    # ITEM 1: Sync Mục 4.6.1 (insert clarifying paragraph right before P[457])
    # ------------------------------------------------------------------
    item1_done = False
    m461_note = (
        "Cần lưu ý rằng phân tích 12 trường hợp SKIP tại mục này phản ánh hành vi của cấu hình "
        "TA-ARE tiếng Việt đã đóng băng trong đợt đánh giá chính thức (Stage C). Ở thí nghiệm kiểm "
        "tra độ nhạy theo ngôn ngữ (mini-ablation) bằng prompt đồng bộ tiếng Anh tại Mục 3.5, số ca "
        "bỏ sót truy xuất (False Negative) giảm từ 8 xuống còn 2 ca; do đó các nguyên nhân dưới đây "
        "được trình bày cho cấu hình đánh giá gốc và cần đọc trong tương quan với kết quả đối chứng "
        "ở Mục 3.5."
    )
    for p in doc.paragraphs:
        if p.text.startswith("Bảng 4.13 thống kê toàn bộ 12 trường hợp"):
            new_p = make_paragraph_like(p, m461_note, bold=False, italic=False)
            p._p.addprevious(new_p)
            item1_done = True
            break
    stats["item1_m461_note_inserted"] = item1_done

    # ------------------------------------------------------------------
    # ITEM 3: Explain indirect estimation +0,22% & +0,25% in Mục 3.5 ý 2
    # ------------------------------------------------------------------
    item3_done = False
    m35_new_text = ""
    old_35_tail = (
        "tác động dự kiến +0,22% ở Lát cắt 1 và +0,25% ở Lát cắt 2); và (c)"
    )
    new_35_tail = (
        "tác động ước lượng gián tiếp +0,22% ở Lát cắt 1 và +0,25% ở Lát cắt 2); và (c)"
    )
    old_35_end = (
        "không cần chạy lại toàn bộ hệ thống do tỷ lệ đồng thuận quyết định vượt trên 95% và "
        "tác động dự kiến lên độ chính xác tổng chỉ khoảng 0,22%–0,25%."
    )
    new_35_end = (
        "không chạy lại toàn bộ hệ thống do tỷ lệ đồng thuận quyết định vượt trên 95%. "
        "Cụ thể về cách tính tác động ước lượng gián tiếp: trên Lát cắt 1 (210 lượt Tầng 2), "
        "có 0 ca đảo YES → NO và 10 ca đảo NO → YES, trong đó đối chiếu với kết quả sẵn có "
        "của cấu hình C2 cho thấy 4 ca chuyển từ sai sang đúng (ước lượng +4/1.782 ≈ +0,22%); "
        "trên Lát cắt 2 (43 lượt Tầng 2), có 1 ca đảo YES → NO (đối chiếu C4 đều sai, Δ = 0) "
        "và 1 ca đảo NO → YES (đối chiếu C2 chuyển từ sai sang đúng, ước lượng +1/400 = +0,25%). "
        "Các con số +0,22% và +0,25% này là ước lượng gián tiếp từ các ca đảo nhãn (không phải "
        "kết quả chạy lại toàn bộ benchmark), trong khi số liệu đo trực tiếp của mini-ablation "
        "là tỷ lệ đồng thuận quyết định (95,24% và 95,35%), mức giảm phụ phí token (-27,27% trên "
        "Lát cắt 2) và số ca bỏ sót truy xuất (8 xuống 2 ca)."
    )
    for p in doc.paragraphs:
        if "Biến nhiễu ngôn ngữ (Language Priming Confounder)" in p.text:
            ok1 = replace_text_in_paragraph_runs(p, old_35_tail, new_35_tail)
            ok2 = replace_text_in_paragraph_runs(p, old_35_end, new_35_end)
            item3_done = ok1 and ok2
            m35_new_text = p.text
            break
    stats["item3_m35_estimation_explained"] = item3_done

    # ------------------------------------------------------------------
    # ITEM 4: Standardize statistical terminology for p >= 0.05
    # ------------------------------------------------------------------
    para_subs = [
        ("tương đương về mặt thống kê với C4", "chưa ghi nhận khác biệt có ý nghĩa thống kê so với C4"),
        ("tương đương về mặt thống kê", "chưa ghi nhận khác biệt có ý nghĩa thống kê"),
        ("tương đương thống kê với C2", "chưa ghi nhận khác biệt có ý nghĩa thống kê so với C2"),
        ("và tương đương C2 (", "và chưa ghi nhận khác biệt có ý nghĩa thống kê so với C2 ("),
        ("đóng hoàn toàn khoảng cách độ chính xác", "thu hẹp khoảng cách độ chính xác với C2"),
        (
            "san lấp hoàn toàn khoảng cách với C2 (+1,12%, b = 99, c = 79, p = 0,15422 — tương đương thống kê)",
            "không còn thấp hơn C2 (+1,12%, b = 99, c = 79, p = 0,15422 — chưa ghi nhận khác biệt có ý nghĩa thống kê)",
        ),
        (
            "tương đương thống kê với C4 (p = 0,08443)",
            "chưa ghi nhận khác biệt có ý nghĩa thống kê so với C4 (C5: p = 0,08443; C6: p = 0,10363)",
        ),
        (
            "đạt độ chính xác tương đương C4",
            "chưa ghi nhận khác biệt độ chính xác có ý nghĩa thống kê so với C4",
        ),
        (
            "san lấp khoảng cách với C2 (p = 0,15422)",
            "vượt nhẹ C2 về điểm số mẫu nhưng chưa có ý nghĩa thống kê (p = 0,15422)",
        ),
    ]
    item4_para_hits = 0
    rq1_new_text = ""
    for p in doc.paragraphs:
        for old_s, new_s in para_subs:
            if old_s in p.text:
                if replace_text_in_paragraph_runs(p, old_s, new_s):
                    item4_para_hits += 1
        if p.text.startswith("Về RQ1:"):
            rq1_new_text = p.text
    stats["item4_para_replacements"] = item4_para_hits

    table_subs = [
        ("Tương đương thống kê", "Không khác biệt có ý nghĩa (NS)"),
        ("(Tương đương)", "(NS)"),
        ("C5 bảo toàn độ chính xác ngang C4 trên cả 2 lát cắt", "Chưa ghi nhận suy giảm có ý nghĩa so với C4 trên cả 2 lát cắt"),
        ("Đóng hoàn toàn khoảng cách; tương đương thống kê", "Không khác biệt có ý nghĩa so với C2 (NS)"),
    ]
    item4_tbl_hits = 0
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                for p in c.paragraphs:
                    for old_s, new_s in table_subs:
                        if old_s in p.text:
                            if replace_text_in_paragraph_runs(p, old_s, new_s):
                                item4_tbl_hits += 1
    stats["item4_table_replacements"] = item4_tbl_hits

    # ------------------------------------------------------------------
    # ITEM 2: Split Phụ lục A.1 into A.1.1 & A.1.2 (verbatim EN prompt)
    #         and sync line numbers (dòng 299–390) in A.1 and Bảng PL.C2
    # ------------------------------------------------------------------
    line_sync_a1 = False
    line_sync_plc2 = False
    a1_split_done = False

    # 2a. Sync line range in Bảng PL.C2
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                for p in c.paragraphs:
                    if "build_ta_are_prompt() dòng 298–367" in p.text:
                        if replace_text_in_paragraph_runs(
                            p,
                            "build_ta_are_prompt() dòng 298–367",
                            "build_ta_are_prompt() dòng 299–390",
                        ):
                            line_sync_plc2 = True

    # 2b. Locate A.1 metadata & Vietnamese prompt box table
    a1_src_p = None
    a1_param_p = None
    for p in doc.paragraphs:
        if "retrieval_gating.py, hàm build_ta_are_prompt()" in p.text:
            if replace_text_in_paragraph_runs(p, "dòng 298–340", "dòng 299–390"):
                line_sync_a1 = True
            a1_src_p = p
        elif "gemini-3.5-flash-lite (Google Direct, 0% Proxy), temperature = 0,0, phiên bản đóng băng Stage C / V3." in p.text:
            replace_text_in_paragraph_runs(
                p,
                "temperature = 0,0, phiên bản đóng băng Stage C / V3.",
                "temperature = 0,0, 4-shot balanced ICL, phiên bản đóng băng Stage C / V3.",
            )
            a1_param_p = p

    vi_prompt_tbl = None
    for t in doc.tables:
        if len(t.rows) == 1 and len(t.columns) == 1 and "Bạn là Trọng tài Kiểm soát Truy xuất Ký ức" in t.cell(0, 0).text:
            vi_prompt_tbl = t
            break

    if a1_src_p is not None and a1_param_p is not None and vi_prompt_tbl is not None:
        # Insert A.1.1 subheading right before a1_param_p (after a1_src_p)
        p_a11 = make_paragraph_like(
            a1_param_p,
            'A.1.1. Prompt TA-ARE tiếng Việt (prompt_lang="vi" — bản đóng băng đánh giá chính thức Stage C / V3)',
            bold=True,
            italic=False,
        )
        a1_param_p._p.addprevious(p_a11)

        # Clone vi_prompt_tbl for A.1.2 English prompt
        en_tbl_el = deepcopy(vi_prompt_tbl._tbl)
        tc = en_tbl_el.find(".//" + qn("w:tc"))
        # Grab template paragraph inside cell to preserve exact monospace/font styling
        existing_ps = tc.findall(qn("w:p"))
        tpl_p = deepcopy(existing_ps[0])
        for old_p in existing_ps:
            tc.remove(old_p)

        # Extract run rPr from tpl_p
        tpl_rPr = None
        first_r = tpl_p.find(qn("w:r"))
        if first_r is not None and first_r.find(qn("w:rPr")) is not None:
            tpl_rPr = deepcopy(first_r.find(qn("w:rPr")))
        tpl_pPr = tpl_p.find(qn("w:pPr"))

        for line in PROMPT_TA_ARE_EN_VERBATIM.splitlines():
            np = OxmlElement("w:p")
            if tpl_pPr is not None:
                np.append(deepcopy(tpl_pPr))
            nr = OxmlElement("w:r")
            if tpl_rPr is not None:
                nr.append(deepcopy(tpl_rPr))
            nt = OxmlElement("w:t")
            nt.set(XML_SPACE, "preserve")
            nt.text = line
            nr.append(nt)
            np.append(nr)
            tc.append(np)

        # Insert A.1.2 subheading, metadata line, and EN prompt table right after vi_prompt_tbl
        p_a12 = make_paragraph_like(
            a1_param_p,
            'A.1.2. Prompt TA-ARE tiếng Anh (prompt_lang="en" — bản mini-ablation kiểm tra độ nhạy ngôn ngữ trên 253 lượt Tầng 2)',
            bold=True,
            italic=False,
        )
        # Add slight space_before on A.1.2 subheading
        pPr_a12 = p_a12.find(qn("w:pPr"))
        if pPr_a12 is None:
            pPr_a12 = OxmlElement("w:pPr")
            p_a12.insert(0, pPr_a12)
        for old_sp in pPr_a12.findall(qn("w:spacing")):
            pPr_a12.remove(old_sp)
        sp = OxmlElement("w:spacing")
        sp.set(qn("w:before"), "120")
        sp.set(qn("w:after"), "40")
        pPr_a12.append(sp)

        p_a12_param = make_paragraph_like(
            a1_param_p,
            "Tham số gọi API: gemini-3.5-flash-lite (Google Direct, 0% Proxy), temperature = 0,0, 4-shot balanced ICL.",
            bold=False,
            italic=False,
        )

        vi_prompt_tbl._tbl.addnext(en_tbl_el)
        vi_prompt_tbl._tbl.addnext(p_a12_param)
        vi_prompt_tbl._tbl.addnext(p_a12)
        a1_split_done = True

    stats["item2_line_sync_a1"] = line_sync_a1
    stats["item2_line_sync_plc2"] = line_sync_plc2
    stats["item2_a1_en_prompt_added"] = a1_split_done

    # ------------------------------------------------------------------
    # ITEM 5: Keep Bảng PL.C & Bảng PL.C2 compact (no orphan row on last page)
    # ------------------------------------------------------------------
    plc_tables_fixed = 0
    for t in doc.tables:
        h0 = t.rows[0].cells[0].text.strip()
        if h0 == "Thành phần":
            set_cant_split(t)
            plc_tables_fixed += 1
        elif h0.startswith("Cơ chế / Chức năng"):
            set_cant_split(t)
            # Compact cell margins top/bottom = 30 twips (~1.5 pt)
            tblPr = t._tbl.find(qn("w:tblPr"))
            if tblPr is None:
                tblPr = OxmlElement("w:tblPr")
                t._tbl.insert(0, tblPr)
            for old_cm in tblPr.findall(qn("w:tblCellMar")):
                tblPr.remove(old_cm)
            cm = OxmlElement("w:tblCellMar")
            for side, val in (("top", "30"), ("bottom", "30"), ("left", "70"), ("right", "70")):
                el = OxmlElement(f"w:{side}")
                el.set(qn("w:w"), val)
                el.set(qn("w:type"), "dxa")
                cm.append(el)
            tblPr.append(cm)

            # Compact cell paragraph spacing & keepNext on rows 0..N-2 so table stays together
            for r_idx, row in enumerate(t.rows):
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
                        sp.set(qn("w:after"), "20")
                        sp.set(qn("w:line"), "240")
                        sp.set(qn("w:lineRule"), "auto")
                        pPr.append(sp)
                        if r_idx < len(t.rows) - 1:
                            if pPr.find(qn("w:keepNext")) is None:
                                pPr.append(OxmlElement("w:keepNext"))
            plc_tables_fixed += 1

    # Set keep_with_next & tighter spacing on Bảng PL.C2 caption
    plc2_cap_fixed = False
    for p in doc.paragraphs:
        if p.text.startswith("Bảng PL.C2."):
            pPr = p._p.find(qn("w:pPr"))
            if pPr is None:
                pPr = OxmlElement("w:pPr")
                p._p.insert(0, pPr)
            if pPr.find(qn("w:keepNext")) is None:
                pPr.append(OxmlElement("w:keepNext"))
            for old_sp in pPr.findall(qn("w:spacing")):
                pPr.remove(old_sp)
            sp = OxmlElement("w:spacing")
            sp.set(qn("w:before"), "60")
            sp.set(qn("w:after"), "40")
            pPr.append(sp)
            plc2_cap_fixed = True
            break

    # Shrink trailing empty paragraph after Bảng PL.C2 so it never pushes a blank page
    last_p = doc.paragraphs[-1]
    if last_p.text.strip() == "":
        pPr = last_p._p.find(qn("w:pPr"))
        if pPr is None:
            pPr = OxmlElement("w:pPr")
            last_p._p.insert(0, pPr)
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

    stats["item5_plc_tables_fixed"] = plc_tables_fixed
    stats["item5_plc2_caption_keepnext"] = plc2_cap_fixed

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

    all_texts = [p.text for p in vdoc.paragraphs] + [
        c.text for t in vdoc.tables for r in t.rows for c in r.cells
    ]
    rem_stat = sum(
        1 for txt in all_texts
        if any(k in txt.lower() for k in ("tương đương thống kê", "tương đương về mặt thống kê", "đóng hoàn toàn khoảng cách"))
    )

    rem_e6_tables = sum(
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

    en_prompt_found = any(
        "You are a Retrieval Gating Arbitrator for an AI Agent with long-term memory." in t.cell(0, 0).text
        for t in vdoc.tables if len(t.rows) == 1 and len(t.columns) == 1
    )

    print(f"Valid docx reopened! paragraphs={len(vdoc.paragraphs)}, tables={len(vdoc.tables)}")
    print(f"Remaining prohibited statistical phrases: {rem_stat} (expected 0)")
    print(f"Line range build_ta_are_prompt() synced (299–390): A.1={line_sync_a1}, PL.C2={line_sync_plc2}")
    print(f"Verbatim EN TA-ARE prompt table present: {en_prompt_found}")
    print(f"Tables with #E6E6E6 shading: {rem_e6_tables} (expected 0)")
    print(f"Bookmarks ref_1..ref_27: {len(bm_names)}/27, ref hyperlinks: {len(ref_links)}")
    print(f"TC fields: {tc_h} H + {tc_b} B (expected 4 + 22), SEQ fields: {seq_cnt} (expected 0)")
    print(f"Blue caption runs: {blue_caps} (expected 0)")

    print(f"\n[Mục 3.5 ý 2 (full)]:\n  {m35_new_text}")
    print(f"\n[Đầu Mục 4.6.1 (new paragraph)]:\n  {m461_note}")
    print(f"\n[Kết luận — Về RQ1]:\n  {rq1_new_text}")

    assert rem_stat == 0
    assert rem_e6_tables == 0
    assert len(bm_names) == 27
    assert tc_h == 4 and tc_b == 22 and seq_cnt == 0
    assert blue_caps == 0
    assert item1_done and item3_done and line_sync_a1 and line_sync_plc2 and a1_split_done and en_prompt_found
    print("\nALL PHASE 9 FINAL ASSERTIONS PASSED!")


if __name__ == "__main__":
    main()
