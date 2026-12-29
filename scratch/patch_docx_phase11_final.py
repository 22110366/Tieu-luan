r"""
Phase 11 Final Polish before Submission (in-place) on:
  C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx

Backup:
  C:\ncTLCN\draft_v2\22110366_BACKUP_BEFORE_PHASE11_FINAL.docx

Items:
1. Mục 4.3 (P[415]): Replace "selection bias" phrasing with precise conditioning explanation.
2. Mục 4.6.2 (P[472]) & Kết luận (P[476]): Clarify "8/8 PASS" is routing/retrieval pass (noting P04
   honest abstention), compact Bảng 4.14 padding to keep Bảng 4.14 + P[472] on 1 page.
3. Mục 3.4 (P[365]): Soften "seed variance bằng 0" claim without duplicating Cluster-level Bootstrap.
4. Bảng 4.2 (T[10]): Append verified C6 vs C4 row from stage_c_cut1_single_pass_summary.json
   (b=80, c=103, a+d=1.599, ΔAcc=-1,29%, p=0,10363, χ² Edwards=2,64 (0,10389)) & sync caption + TC field;
   Bảng 4.6 (T[14]): Change 4 delta values in last column to "đpt" + add footnote "Ghi chú: đpt = điểm phần trăm."
5. Soften causal wording in Mục 4.2 (P[404]), Kết luận Về RQ3 (P[479]), and Mục 4.6.2 (P[468]).
6. Update references [4], [6], [13], [18], [19], [26] in-place while preserving 27/27 bookmarks.
"""

import json
import shutil
from copy import deepcopy
from pathlib import Path
from scipy.stats import chi2, binomtest
import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

BASE_DIR = Path(r"C:\ncTLCN\draft_v2")
TARGET_DOCX = BASE_DIR / "22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx"
BACKUP_DOCX = BASE_DIR / "22110366_BACKUP_BEFORE_PHASE11_FINAL.docx"
SUMMARY_JSON = Path(r"C:\ncTLCN\data\stage_c_cut1_single_pass_summary.json")
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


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
    assert SUMMARY_JSON.exists(), f"Missing {SUMMARY_JSON}"
    shutil.copy2(TARGET_DOCX, BACKUP_DOCX)
    print(f"[Backup] {BACKUP_DOCX} ({BACKUP_DOCX.stat().st_size:,} bytes)")

    # Read verified C6 vs C4 numbers from official summary JSON
    with open(SUMMARY_JSON, "r", encoding="utf-8") as f:
        sdata = json.load(f)
    c6_c4 = sdata["mcnemar"]["C6_SP_vs_C4"]
    b = int(c6_c4["b_a_wins"])
    c = int(c6_c4["c_b_wins"])
    n = int(c6_c4["n"])
    ad = n - b - c
    diff_pct = float(c6_c4["diff_pct"])
    p_exact = float(c6_c4["p_exact"])
    chi2_ed = (abs(b - c) - 1) ** 2 / (b + c)
    p_ed = float(chi2.sf(chi2_ed, df=1))
    assert abs(binomtest(min(b, c), b + c, 0.5).pvalue - p_exact) < 1e-4

    c6_c4_row_vals = [
        "C6 vs C4 (Single Threshold)",
        f"{diff_pct:+.2f}%".replace(".", ","),
        str(b),
        str(c),
        f"{ad:,}".replace(",", "."),
        f"{p_exact:.5f}".replace(".", ",") + " (p ≥ 0,05)",
        f"{chi2_ed:.2f}".replace(".", ",") + f" ({p_ed:.5f})".replace(".", ","),
        "Không khác biệt có ý nghĩa (NS)",
    ]
    print(f"[Verified C6 vs C4 from JSON]: {c6_c4_row_vals}")

    doc = docx.Document(str(TARGET_DOCX))
    stats = {}

    # ------------------------------------------------------------------
    # ITEM 1: Mục 4.3 (P[415]) — fix "selection bias" phrasing
    # ------------------------------------------------------------------
    old_415 = (
        "Để loại bỏ thiên lệch chọn mẫu (selection bias), hiệu năng của Tầng 2 được đánh giá "
        "trước hết trên toàn bộ 210 câu hỏi rơi vào vùng leo thang của Lát cắt 1"
    )
    new_415 = (
        "Để tránh việc chỉ đánh giá điều kiện hóa trên nhánh 198 câu hỏi được quyết định RETRIEVE, "
        "hiệu năng của Tầng 2 được phân tích trên toàn bộ 210 câu hỏi rơi vào vùng leo thang của Lát cắt 1"
    )
    item1_ok = False
    for p in doc.paragraphs:
        if old_415 in p.text:
            item1_ok = replace_text_in_paragraph_runs(p, old_415, new_415)
            break
    stats["item1_m43_selection_bias_fixed"] = item1_ok

    # ------------------------------------------------------------------
    # ITEM 2: Mục 4.6.2 (P[472]) & Kết luận (P[476]) — clarify 8/8 routing pass
    # ------------------------------------------------------------------
    old_472_end = "và 2/2 câu hỏi sự kiện vi mô (P07–P08) đều truy xuất Episodic Store đồng nhất."
    new_472_end = (
        "và 2/2 câu hỏi sự kiện vi mô (P07–P08) đều truy xuất Episodic Store đồng nhất. "
        "Cần lưu ý kết quả 8/8 PASS (100%) xác nhận độ chính xác ở tầng định tuyến và truy hồi "
        "(routing/retrieval pass), không đồng nghĩa 100% câu trả lời cuối (end-to-end QA) đều trọn vẹn; "
        "cụ thể ở P04, hệ thống định tuyến đúng sang Semantic Store (nạp 2 gist) nhưng bộ sinh trung thực "
        "từ chối trả lời do 2 gist rút gọn chưa bao phủ đủ mốc thời gian của tất cả các tháng."
    )
    item2_p472_ok = False
    for p in doc.paragraphs:
        if old_472_end in p.text:
            if replace_text_in_paragraph_runs(p, old_472_end, new_472_end):
                pPr = p._p.find(qn("w:pPr"))
                if pPr is None:
                    pPr = OxmlElement("w:pPr")
                    p._p.insert(0, pPr)
                for old_sp in pPr.findall(qn("w:spacing")):
                    pPr.remove(old_sp)
                sp = OxmlElement("w:spacing")
                sp.set(qn("w:before"), "20")   # 1 pt
                sp.set(qn("w:after"), "20")    # 1 pt
                sp.set(qn("w:line"), "264")    # 1.10x
                sp.set(qn("w:lineRule"), "auto")
                pPr.append(sp)
                item2_p472_ok = True
                break

    # Slightly tighten Bảng 4.14 top/bottom padding to 15 dxa so Bảng 4.14 + P[472] stay on 1 page
    for t in doc.tables:
        if t.rows[0].cells[0].text.strip() == "Mã" and len(t.columns) == 9:
            set_cell_margins(t, top=15, bottom=15, left=50, right=50)
            break

    item2_kl_ok = False
    for p in doc.paragraphs:
        if "(Controlled Empirical Probe, đạt 8/8 PASS)" in p.text:
            item2_kl_ok = replace_text_in_paragraph_runs(
                p,
                "(Controlled Empirical Probe, đạt 8/8 PASS)",
                "(Controlled Empirical Probe, đạt 8/8 trường hợp định tuyến đạt chuẩn)",
            )
            break
    stats["item2_p472_routing_pass_ok"] = item2_p472_ok
    stats["item2_kl_8of8_ok"] = item2_kl_ok

    # ------------------------------------------------------------------
    # ITEM 3: Mục 3.4 (P[365]) — soften "seed variance bằng 0"
    # ------------------------------------------------------------------
    old_365 = (
        "Do mô hình tạo sinh vận hành ở temperature = 0,0 (giải mã tất định), "
        "phương sai giữa các lần chạy lặp theo seed (seed variance) bằng 0."
    )
    new_365 = (
        "Mô hình tạo sinh được cố định ở temperature = 0,0 và seed = 42 nhằm giảm thiểu phương sai "
        "thực thi giữa các lần gọi suy luận; độ bất định thống kê của chênh lệch hiệu năng được "
        "ước lượng ở cấp độ cụm hội thoại."
    )
    item3_ok = False
    for p in doc.paragraphs:
        if old_365 in p.text:
            item3_ok = replace_text_in_paragraph_runs(p, old_365, new_365)
            break
    stats["item3_seed_variance_fixed"] = item3_ok

    # ------------------------------------------------------------------
    # ITEM 4: Bảng 4.2 (add C6 vs C4 row + update caption/TC) & Bảng 4.6 (đpt + note)
    # ------------------------------------------------------------------
    t42 = doc.tables[10]
    assert "C6 vs C5" in t42.rows[-1].cells[0].text, "T[10] is not Bảng 4.2"
    new_tr = deepcopy(t42.rows[-1]._tr)
    t42._tbl.append(new_tr)
    new_row = t42.rows[-1]
    for ci, val in enumerate(c6_c4_row_vals):
        set_cell_text_preserve_format(new_row.cells[ci], val)
    stats["item4_b42_c6_c4_added"] = True

    # Update Bảng 4.2 caption & TC field & cached TOC entry
    old_b42_cap = "Bảng 4.2. Ma trận kiểm định Paired Exact McNemar trên Lát cắt 1 (C5 đối đầu C1–C4, C6; N = 1.782)"
    new_b42_cap = "Bảng 4.2. Kết quả kiểm định Paired Exact McNemar (kèm hiệu chỉnh Edwards) trên Lát cắt 1 (N = 1.782)"
    b42_cap_ok = False
    b42_tc_ok = False
    for p in doc.paragraphs:
        if old_b42_cap in p.text:
            replace_text_in_paragraph_runs(p, old_b42_cap, new_b42_cap)
            if p.style and p.style.name == "CaptionBang":
                b42_cap_ok = True
                b42_tc_ok = replace_text_in_instr_runs(p, old_b42_cap, new_b42_cap)
    stats["item4_b42_caption_ok"] = b42_cap_ok
    stats["item4_b42_tc_synced"] = b42_tc_ok

    # Bảng 4.6 (T[14]): 4 delta strings -> đpt + footnote
    t46 = doc.tables[14]
    assert "single-session-user" in t46.rows[1].cells[0].text, "T[14] is not Bảng 4.6"
    b46_subs = [
        ("C5 thắng +14,8%", "C5 thắng +14,8 đpt"),
        ("Thua -8,0%", "Thua -8,0 đpt"),
        ("Thua -9,8%", "Thua -9,8 đpt"),
        ("Thua -5,5%", "Thua -5,5 đpt"),
    ]
    b46_hits = 0
    for r in t46.rows:
        cell = r.cells[-1]
        for p in cell.paragraphs:
            for old_s, new_s in b46_subs:
                if old_s in p.text:
                    if replace_text_in_paragraph_runs(p, old_s, new_s):
                        b46_hits += 1

    # Add footnote right after Bảng 4.6
    note_p = OxmlElement("w:p")
    pPr = OxmlElement("w:pPr")
    sp = OxmlElement("w:spacing")
    sp.set(qn("w:before"), "40")
    sp.set(qn("w:after"), "100")
    pPr.append(sp)
    ind = OxmlElement("w:ind")
    ind.set(qn("w:firstLine"), "0")
    pPr.append(ind)
    note_p.append(pPr)
    nr = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), "Times New Roman")
    rPr.append(rFonts)
    rPr.append(OxmlElement("w:i"))
    rPr.append(OxmlElement("w:iCs"))
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "22")  # 11 pt
    rPr.append(sz)
    szCs = OxmlElement("w:szCs")
    szCs.set(qn("w:val"), "22")
    rPr.append(szCs)
    col = OxmlElement("w:color")
    col.set(qn("w:val"), "000000")
    rPr.append(col)
    nr.append(rPr)
    nt = OxmlElement("w:t")
    nt.text = "Ghi chú: đpt = điểm phần trăm."
    nr.append(nt)
    note_p.append(nr)
    t46._tbl.addnext(note_p)
    stats["item4_b46_dpt_hits"] = b46_hits

    # ------------------------------------------------------------------
    # ITEM 5: Soften causal wording in P[404], P[479], P[468]
    # ------------------------------------------------------------------
    causal_subs = [
        (
            "cung cấp minh chứng thực nghiệm rõ nét cho hiện tượng suy thoái chú ý giữa ngữ cảnh dài (Lost in the Middle) của Liu et al.",
            "ghi nhận mức suy giảm phù hợp với hiện tượng suy thoái hiệu năng trên ngữ cảnh dài (Lost in the Middle) của Liu et al.",
        ),
        (
            "khẳng định hiện tượng suy thoái chú ý trên ngữ cảnh dài của Liu et al.",
            "phù hợp với hiện tượng suy thoái hiệu năng trên ngữ cảnh dài của Liu et al.",
        ),
        (
            "khẳng định việc nạp thêm nhiều đoạn trích kém liên quan làm tăng nguy cơ mô hình tạo sinh bị nhiễu",
            "gợi ý rằng việc mở rộng ngữ cảnh bằng nhiều đoạn trích kém liên quan có thể làm tăng nguy cơ mô hình tạo sinh bị nhiễu",
        ),
    ]
    item5_hits = 0
    for p in doc.paragraphs:
        for old_s, new_s in causal_subs:
            if old_s in p.text:
                if replace_text_in_paragraph_runs(p, old_s, new_s):
                    item5_hits += 1
    stats["item5_causal_softened"] = item5_hits

    # ------------------------------------------------------------------
    # ITEM 6: Update 6 references [4], [6], [13], [18], [19], [26] in-place
    # ------------------------------------------------------------------
    ref_updates = {
        "ref_4": (
            "P. Du, “Memory for Autonomous LLM Agents: Mechanisms, Evaluation, and Emerging Frontiers,” Hong Kong Research Institute of Technology, 2026.",
            "P. Du, “Memory for Autonomous LLM Agents: Mechanisms, Evaluation, and Emerging Frontiers,” arXiv:2603.07670, 2026.",
        ),
        "ref_6": (
            "J. Holdcroft, A. Abdallah, and A. Jatowt, “The Magnitude Mirage: Rethinking Confidence for Reasoning-Intensive Retrieval,” UNSW Sydney & Univ. of Innsbruck, 2026, arXiv:2609.15578.",
            "J. Holdcroft, A. Abdallah, and A. Jatowt, “The Magnitude Mirage: Rethinking Confidence for Reasoning-Intensive Retrieval,” in Proc. EMNLP, 2026, pp. 11872–11892, doi: 10.18653/2026.emnlp-main.517, arXiv:2609.15578.",
        ),
        "ref_13": (
            "P. Mody, M. Panchal, R. Kar, K. Bhowmick, and R. Karani, “CraniMem: Cranial Inspired Gated and Bounded Memory for Agentic Systems,” in Proc. ICLR, 2026, arXiv:2603.15642.",
            "P. Mody, M. Panchal, R. Kar, K. Bhowmick, and R. Karani, “CraniMem: Cranial Inspired Gated and Bounded Memory for Agentic Systems,” in ICLR 2026 Workshop on Memory for LLM-Based Agentic Systems (MemAgents), 2026, arXiv:2603.15642.",
        ),
        "ref_18": (
            "M. Lin et al., “Uncertainty Quantification for LLM Agents: A Taxonomy, an Evaluation Protocol, and an Empirical Study,” Trinity College Dublin & UTHealth Houston, 2026.",
            "M. Lin et al., “Uncertainty Quantification for LLM Agents: A Taxonomy, an Evaluation Protocol, and an Empirical Study,” arXiv:2609.07395, 2026.",
        ),
        "ref_19": (
            "N. M. Loghmani, “Semantic Entanglement in Vector-Based Retrieval: A Formal Framework and Context-Conditioned Disentanglement Pipeline for Agentic RAG Systems,” Salesforce & Syracuse Univ., 2026.",
            "N. M. Loghmani, “Semantic Entanglement in Vector-Based Retrieval: A Formal Framework and Context-Conditioned Disentanglement Pipeline for Agentic RAG Systems,” arXiv:2604.17677, 2026.",
        ),
        "ref_26": (
            "M. Kim, A. Kundu, H.-B. Kim, R. Dixit, and M. Cho, “EpiCache: Episodic KV Cache Management for Long Conversational Question Answering,” Apple & Hanyang Univ., 2025/2026, arXiv:2509.17396.",
            "M. Kim, A. Kundu, H.-B. Kim, R. Dixit, and M. Cho, “EpiCache: Episodic KV Cache Management for Long-Term Conversation on Resource-Constrained Environments,” in Proc. ICML, 2026, arXiv:2509.17396.",
        ),
    }
    ref_hits = 0
    for p in doc.paragraphs:
        bms = [bm.get(qn("w:name")) for bm in p._p.findall(".//" + qn("w:bookmarkStart"))]
        for bm_name in bms:
            if bm_name in ref_updates:
                old_s, new_s = ref_updates[bm_name]
                if replace_text_in_paragraph_runs(p, old_s, new_s):
                    ref_hits += 1
    stats["item6_refs_updated"] = ref_hits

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

    print(f"Valid docx reopened! paragraphs={len(vdoc.paragraphs)}, tables={len(vdoc.tables)}")
    print(f"Bookmarks ref_1..ref_27: {len(bm_names)}/27, ref hyperlinks: {len(ref_links)}")
    print(f"TC fields: {tc_h} H + {tc_b} B (expected 4 + 22), SEQ fields: {seq_cnt} (expected 0)")
    print(f"Blue caption runs: {blue_caps} (expected 0), Tables #E6E6E6: {rem_e6} (expected 0)")
    print("\n[Bảng 4.2 last row]:")
    print("  " + " | ".join(c.text.strip() for c in vdoc.tables[10].rows[-1].cells))

    assert len(bm_names) == 27
    assert len(ref_links) == 152
    assert tc_h == 4 and tc_b == 22 and seq_cnt == 0
    assert blue_caps == 0 and rem_e6 == 0
    assert item1_ok and item2_p472_ok and item2_kl_ok and item3_ok
    assert b42_cap_ok and b42_tc_ok and b46_hits == 4 and item5_hits == 3 and ref_hits == 6
    print("\nALL PHASE 11 FINAL ASSERTIONS PASSED!")


if __name__ == "__main__":
    main()
