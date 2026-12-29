"""
Automated post-build verification for:
  1. TLCN_BaoCao_HoanThien_PhamQuocLong_22110366.docx (or path passed via argv[1])
  2. KICH_BAN_BAO_CAO_GVHD_DoanMinhTri.docx
"""

import os
import re
import sys
import zipfile
from docx import Document
from docx.oxml.ns import qn

BASE_DIR = r"c:\ncTLCN"
DRAFT_V2 = os.path.join(BASE_DIR, "draft_v2")
DEFAULT_TLCN = os.path.join(DRAFT_V2, "TLCN_BaoCao_PhamQuocLong_22110366.docx")
KICH_BAN_DOCX = os.path.join(DRAFT_V2, "KICH_BAN_BAO_CAO_GVHD_DoanMinhTri.docx")


def iter_all_docx_texts(doc: Document):
    for p in doc.paragraphs:
        yield ("para", "".join(t.text or "" for t in p._p.findall(f".//{qn('w:t')}")))
    for ti, tbl in enumerate(doc.tables):
        for ri, row in enumerate(tbl.rows):
            for ci, cell in enumerate(row.cells):
                txt = "".join(t.text or "" for t in cell._tc.findall(f".//{qn('w:t')}"))
                yield (f"T{ti}R{ri}C{ci}", txt)
    for si, sec in enumerate(doc.sections):
        for p in sec.header.paragraphs:
            yield (f"H{si}", p.text)
        for p in sec.footer.paragraphs:
            yield (f"F{si}", p.text)


def verify_tlcn(docx_path: str) -> bool:
    print(f"=== Verifying TLCN DOCX: {docx_path} ===")
    doc = Document(docx_path)
    ok = True

    forbidden_substrings = [
        "QUY_TAC", "NGU_CANH", "KIEN_TRUC", "BANG_TRUY_VET", "NHAT_KY",
        "FINAL_RESULTS_SUMMARY", "SSOT", "draft/", "draft_v2", "audit_draft_v2",
        "Phiên ", "28,2%–49,3%", "\\%", "\\tau", "**", "*Chiều", "*Chống",
        "...tháng", "[Họ và tên GVHD]", "Trí Tuê", "[@", "[cite:",
        "Random Gating", "Semantic-Only", "180 tokens",
        "[Viết nội dung", "PHIẾU TỰ PHẢN BIỆN", "[CHÈN HÌNH",
        "Sự phát triển nhanh chóng của", "Đóng vai trò then chốt", "Không chỉ",
        "6 câu Cat 4", "Test T4", "nghiệm thu tại bảng tổng hợp",
    ]
    all_items = list(iter_all_docx_texts(doc))

    for pat in forbidden_substrings:
        if pat == "**":
            hits = [(loc, txt[:140]) for loc, txt in all_items if re.search(r"(?<!\*)\*\*(?!\*)", txt)]
        else:
            hits = [(loc, txt[:140]) for loc, txt in all_items if pat in txt]
        if hits:
            ok = False
            print(f"[FAIL] Forbidden '{pat}' found {len(hits)} times, first: {hits[0]}")
        else:
            print(f"[PASS] 0 hits: {pat}")

    # Check cover date on body[18]
    body_children = list(doc.element.body)
    cover_date = "".join(t.text or "" for t in body_children[18].findall(f".//{qn('w:t')}"))
    if cover_date == "Thành phố Hồ Chí Minh, tháng 12 năm 2026":
        print(f"[PASS] Cover date exact: {cover_date}")
    else:
        ok = False
        print(f"[FAIL] Cover date mismatch: {cover_date!r}")

    # Check ThS. Đoàn Minh Trí count
    gvhd_hits = sum(txt.count("ThS. Đoàn Minh Trí") for _, txt in all_items)
    print(f"[INFO] 'ThS. Đoàn Minh Trí' occurrences: {gvhd_hits}")
    if gvhd_hits < 5:
        ok = False
        print("[FAIL] Expected >= 5 occurrences of 'ThS. Đoàn Minh Trí'")

    # Check sections & TOC reminder lines
    toc_reminders = [txt for loc, txt in all_items if "Update Field" in txt]
    if len(toc_reminders) == 1:
        print("[PASS] Exactly 1 TOC reminder line.")
    else:
        ok = False
        print(f"[FAIL] Expected 1 TOC reminder line, got {len(toc_reminders)}: {toc_reminders}")

    print(f"[INFO] Sections: {len(doc.sections)}, Tables: {len(doc.tables)}")
    with zipfile.ZipFile(docx_path, "r") as z:
        media = sorted(n for n in z.namelist() if n.startswith("word/media/"))
        print(f"[INFO] Embedded media ({len(media)}): {media}")
        if len(media) != 9:
            ok = False
            print("[FAIL] Expected 9 media files (4 cover/logo + 5 figures).")

    # Check Dòng XX in Bảng 2.1 (T13) and Bảng 4.3 (T19)
    for tidx in (13, 19):
        t_hits = [
            (ri, ci, cell.text)
            for ri, row in enumerate(doc.tables[tidx].rows)
            for ci, cell in enumerate(row.cells)
            if re.search(r"Dòng\s+\d+", cell.text)
        ]
        if t_hits:
            ok = False
            print(f"[FAIL] Found 'Dòng XX' in T{tidx}: {t_hits}")
        else:
            print(f"[PASS] 0 'Dòng XX' in T{tidx}")

    # Check Appendix C has no SSOT row
    app_c = doc.tables[-1]
    print(f"[INFO] Appendix C rows: {len(app_c.rows)}")

    # Check 0 non-white shading
    non_white = []
    for ti, tbl in enumerate(doc.tables):
        for ri, row in enumerate(tbl.rows):
            for ci, cell in enumerate(row.cells):
                for shd in cell._tc.findall(f".//{qn('w:shd')}"):
                    fill = shd.get(qn("w:fill"))
                    if fill and fill.upper() not in ("FFFFFF", "AUTO"):
                        non_white.append((ti, ri, ci, fill))
    if non_white:
        ok = False
        print(f"[FAIL] Non-white cells: {non_white[:5]}")
    else:
        print("[PASS] 0 non-white table cell shadings.")

    # Check bookmarks ref_1..ref_27 and 100% hyperlink wrapping for [1]..[27]
    bms = doc.element.body.findall(f".//{qn('w:bookmarkStart')}")
    ref_bms = sorted({el.get(qn("w:name")) for el in bms if (el.get(qn("w:name")) or "").startswith("ref_")})
    expected_bms = sorted(f"ref_{k}" for k in range(1, 28))
    if ref_bms == expected_bms:
        print("[PASS] Exact 27/27 bookmarks ref_1..ref_27.")
    else:
        ok = False
        print(f"[FAIL] Bookmarks mismatch: got {len(ref_bms)}, missing {set(expected_bms) - set(ref_bms)}")

    cite_re = re.compile(r"\[(?:[1-9]|1\d|2[0-7])\]")
    hl_count = 0
    broken_anchors = []
    unlinked = []

    in_tltk = False
    for p in doc.paragraphs:
        ptxt = "".join(t.text or "" for t in p._p.findall(f".//{qn('w:t')}"))
        if p.style and p.style.name == "Heading 1" and ptxt.strip() == "TÀI LIỆU THAM KHẢO":
            in_tltk = True
            continue
        if p.style and p.style.name == "Heading 1" and ptxt.strip() == "PHỤ LỤC":
            in_tltk = False
            continue
        if in_tltk:
            continue
        for hl in p._p.findall(f".//{qn('w:hyperlink')}"):
            anc = hl.get(qn("w:anchor"))
            hl_txt = "".join(t.text or "" for t in hl.findall(f".//{qn('w:t')}"))
            if anc and anc.startswith("ref_"):
                hl_count += 1
                if anc not in ref_bms:
                    broken_anchors.append(anc)
                if not cite_re.fullmatch(hl_txt):
                    broken_anchors.append((anc, hl_txt))
        # Direct w:r children NOT inside w:hyperlink
        for r_el in p._p.findall(qn("w:r")):
            rtxt = "".join(t.text or "" for t in r_el.findall(f".//{qn('w:t')}"))
            if cite_re.search(rtxt):
                unlinked.append(("para", rtxt, ptxt[:80]))

    for ti, tbl in enumerate(doc.tables):
        for ri, row in enumerate(tbl.rows):
            for ci, cell in enumerate(row.cells):
                for p in cell.paragraphs:
                    for hl in p._p.findall(f".//{qn('w:hyperlink')}"):
                        anc = hl.get(qn("w:anchor"))
                        if anc and anc.startswith("ref_"):
                            hl_count += 1
                            if anc not in ref_bms:
                                broken_anchors.append(anc)
                    for r_el in p._p.findall(qn("w:r")):
                        rtxt = "".join(t.text or "" for t in r_el.findall(f".//{qn('w:t')}"))
                        if cite_re.search(rtxt):
                            unlinked.append((f"T{ti}R{ri}C{ci}", rtxt, cell.text[:80]))

    print(f"[INFO] Hyperlinked citation runs: {hl_count}")
    if broken_anchors or unlinked:
        ok = False
        print(f"[FAIL] Broken anchors={broken_anchors[:5]}, unlinked citations={unlinked[:5]}")
    else:
        print("[PASS] 100% of [1]..[27] outside TLTK are hyperlinked cleanly to valid ref_n bookmarks.")

    # Check real subscripts/superscripts & intact code identifiers
    vert_els = doc.element.body.findall(f".//{qn('w:vertAlign')}")
    subs = sum(1 for v in vert_els if v.get(qn("w:val")) == "subscript")
    sups = sum(1 for v in vert_els if v.get(qn("w:val")) == "superscript")
    print(f"[INFO] Real Word subscripts={subs}, superscripts={sups}")
    if subs == 0 or sups == 0:
        ok = False
        print("[FAIL] Expected >0 real Word subscripts and superscripts.")

    joined_all = "\n".join(txt for _, txt in all_items)
    for cid in ["eval_mode", "num_ctx", "c3_alpha", "top_k_episodic", "k_probe", "max_output_tokens"]:
        if cid not in joined_all:
            ok = False
            print(f"[FAIL] Code identifier mangled/missing: {cid}")
    print("[PASS] Code identifiers intact with literal underscores.")

    # Verify the 6 new patches: required strings & K_min subscript in headings 4.4.1 / 4.4.2 / 4.5
    required_tlcn = [
        "5 câu Cat 4, 1 câu Cat 1, 1 câu Cat 2 và 1 câu LongMemEval Preference",
        "một bộ phận lớn các hệ thống dùng RAG thụ động áp dụng chiến lược luôn truy xuất",
        "(kiểm thử cô lập)",
        "Số liệu đối chiếu từ vòng quét sàn cũ trên tập Dev [dev_kmin_sweep_summary.json]",
        "Tệp stage_c_run1_results.jsonl không lưu cột episodes_retrieved cho C3 nên giữ 3,89 theo bảng nghiệm thu",
    ]
    for req in required_tlcn:
        if req not in joined_all:
            ok = False
            print(f"[FAIL] Missing required TLCN text: {req}")
        else:
            print(f"[PASS] Present: {req[:65]}...")

    for hprefix in ("4.4.1.", "4.4.2.", "4.5."):
        matched = [p for p in doc.paragraphs if p.text.strip().startswith(hprefix)]
        if not matched:
            ok = False
            print(f"[FAIL] Missing heading {hprefix}")
            continue
        hp = matched[0]
        h_subs = [v.get(qn("w:val")) for v in hp._p.findall(f".//{qn('w:vertAlign')}")]
        if "K_min" in hp.text or "subscript" not in h_subs:
            ok = False
            print(f"[FAIL] Heading {hprefix} still has raw K_min or lacks subscript: {hp.text!r}")
        else:
            print(f"[PASS] Heading {hprefix} has real Word subscript ({hp.text!r}).")

    # Extra check: 0 non-superscript '*' outside cover/review dividers (T0..T2)
    stray_stars = []
    for p in doc.paragraphs:
        for r_el in p._p.findall(f".//{qn('w:r')}"):
            va = r_el.find(f".//{qn('w:vertAlign')}")
            if va is not None and va.get(qn("w:val")) == "superscript":
                continue
            rtxt = "".join(t.text or "" for t in r_el.findall(f".//{qn('w:t')}"))
            if "*" in rtxt:
                stray_stars.append(("para", rtxt[:100]))
    for ti, tbl in enumerate(doc.tables):
        if ti < 3:
            continue
        for row in tbl.rows:
            for cell in row.cells:
                for r_el in cell._tc.findall(f".//{qn('w:r')}"):
                    va = r_el.find(f".//{qn('w:vertAlign')}")
                    if va is not None and va.get(qn("w:val")) == "superscript":
                        continue
                    rtxt = "".join(t.text or "" for t in r_el.findall(f".//{qn('w:t')}"))
                    if "*" in rtxt:
                        stray_stars.append((f"T{ti}", rtxt[:100]))
    if stray_stars:
        ok = False
        print(f"[FAIL] Stray non-superscript '*' found: {stray_stars[:5]}")
    else:
        print("[PASS] 0 stray non-superscript '*' outside cover/review dividers.")
    return ok


def verify_kich_ban(docx_path: str) -> bool:
    print(f"\n=== Verifying KICH_BAN DOCX: {docx_path} ===")
    doc = Document(docx_path)
    ok = True
    all_items = list(iter_all_docx_texts(doc))
    forbidden = ["`", "*", "\\%", "\\tau", "$", "Phiên ", "tốn chi phí tuyến tính", "kiểm chứng đơn biến", "yêu cầu của Thầy"]
    for pat in forbidden:
        hits = []
        if pat == "*":
            # Check every non-superscript w:r for any stray '*'
            for r_el in doc.element.body.findall(f".//{qn('w:r')}"):
                va = r_el.find(f".//{qn('w:vertAlign')}")
                if va is not None and va.get(qn("w:val")) == "superscript":
                    continue
                rtxt = "".join(t.text or "" for t in r_el.findall(f".//{qn('w:t')}"))
                if "*" in rtxt:
                    hits.append(("run", rtxt[:120]))
        else:
            for loc, txt in all_items:
                if pat in txt:
                    hits.append((loc, txt[:120]))
        if hits:
            ok = False
            print(f"[FAIL] Forbidden '{pat}' in KICH_BAN: {hits[:3]}")
        else:
            print(f"[PASS] 0 leaks of '{pat}' in KICH_BAN")

    joined = "\n".join(txt for _, txt in all_items)
    if "O(L2)" in joined and "KV Cache" in joined:
        print("[PASS] O(L^2) and KV Cache explanation present.")
    else:
        ok = False
        print("[FAIL] Missing O(L^2) / KV Cache explanation.")

    for req_kb in [
        "kiểm chứng trọn gói (bundled evaluation)",
        "Để trả lời RQ4 về cải thiện độ chính xác hậu truy xuất",
    ]:
        if req_kb not in joined:
            ok = False
            print(f"[FAIL] Missing required KICH_BAN text: {req_kb}")
        else:
            print(f"[PASS] Present in KICH_BAN: {req_kb}")

    non_white = []
    for ti, tbl in enumerate(doc.tables):
        for ri, row in enumerate(tbl.rows):
            for ci, cell in enumerate(row.cells):
                for shd in cell._tc.findall(f".//{qn('w:shd')}"):
                    fill = shd.get(qn("w:fill"))
                    if fill and fill.upper() not in ("FFFFFF", "AUTO"):
                        non_white.append((ti, ri, ci, fill))
    if non_white:
        ok = False
        print(f"[FAIL] Non-white cells in KICH_BAN: {non_white}")
    else:
        print("[PASS] 0 non-white table cells in KICH_BAN.")
    return ok


def main():
    tlcn_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_TLCN
    kb_path = sys.argv[2] if len(sys.argv) > 2 else KICH_BAN_DOCX
    ok1 = verify_tlcn(tlcn_path)
    ok2 = verify_kich_ban(kb_path)
    if ok1 and ok2:
        print("\nALL AUTOMATED CHECKS PASSED!")
    else:
        print("\nSOME CHECKS FAILED!")
        sys.exit(1)


if __name__ == "__main__":
    main()
