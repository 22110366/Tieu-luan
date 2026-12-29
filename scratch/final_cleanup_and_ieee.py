import os
import re
import shutil
import sys
from copy import deepcopy
from docx import Document
from docx.oxml import OxmlElement
from lxml import etree

sys.stdout.reconfigure(encoding="utf-8")

SRC = r"C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx"
BACKUP = r"C:\ncTLCN\draft_v2\22110366_BACKUP_BEFORE_FINAL_CLEANUP.docx"
CITE_MD = r"C:\ncTLCN\draft_v2\BANG_TRA_CITE_KEY_IEEE.md"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
XML_NS = "http://www.w3.org/XML/1998/namespace"
NS = {"w": W_NS, "m": M_NS}
W = f"{{{W_NS}}}"


def xp(el, expr):
    return etree._Element.xpath(el, expr, namespaces=NS)


def set_t_text(t_el, text):
    t_el.text = text
    if text and (text[0].isspace() or text[-1].isspace()):
        t_el.set(f"{{{XML_NS}}}space", "preserve")
    elif f"{{{XML_NS}}}space" in t_el.attrib:
        del t_el.attrib[f"{{{XML_NS}}}space"]


def get_text_segments(p_el):
    segments = []
    cur = []

    def flush():
        nonlocal cur
        if cur:
            segments.append(cur)
            cur = []

    for child in p_el:
        tag = etree.QName(child).localname
        if tag == "r":
            for sub in child:
                stag = etree.QName(sub).localname
                if stag == "t":
                    cur.append(sub)
                elif stag in ("br", "cr", "tab", "drawing", "pict", "object", "sym"):
                    flush()
        elif tag in ("bookmarkStart", "bookmarkEnd", "proofErr", "pPr", "permStart", "permEnd"):
            continue
        else:
            flush()
    flush()
    return segments


def replace_in_element_safe(p_el, old, new):
    """Safe replacement with search_from advancement (never infinite-loops)."""
    if not old or old == new:
        return 0
    count = 0
    for seg in get_text_segments(p_el):
        search_from = 0
        while True:
            texts = [t.text or "" for t in seg]
            joined = "".join(texts)
            pos = joined.find(old, search_from)
            if pos == -1:
                break
            end = pos + len(old)
            cum = 0
            start_i = end_i = None
            start_off = end_off = 0
            for idx, txt in enumerate(texts):
                nxt = cum + len(txt)
                if start_i is None and pos < nxt:
                    start_i = idx
                    start_off = pos - cum
                if start_i is not None and end <= nxt:
                    end_i = idx
                    end_off = end - cum
                    break
                cum = nxt
            if start_i is None or end_i is None:
                break
            if start_i == end_i:
                t = texts[start_i]
                set_t_text(seg[start_i], t[:start_off] + new + t[end_off:])
            else:
                set_t_text(seg[start_i], texts[start_i][:start_off] + new)
                for mid in range(start_i + 1, end_i):
                    set_t_text(seg[mid], "")
                set_t_text(seg[end_i], texts[end_i][end_off:])
            search_from = pos + len(new)
            count += 1
    return count


def make_run(text, bold=False, italic=False, subscript=False, rPr_template=None, color=None):
    r = OxmlElement("w:r")
    if rPr_template is not None:
        rPr = deepcopy(rPr_template)
        for tag in ("b", "bCs", "i", "iCs", "vertAlign", "u"):
            for old_el in rPr.findall(W + tag):
                rPr.remove(old_el)
    else:
        rPr = OxmlElement("w:rPr")
        rFonts = OxmlElement("w:rFonts")
        for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
            rFonts.set(W + attr, "Times New Roman")
        rPr.append(rFonts)
        sz = OxmlElement("w:sz")
        sz.set(W + "val", "26")
        szCs = OxmlElement("w:szCs")
        szCs.set(W + "val", "26")
        rPr.append(sz)
        rPr.append(szCs)
    if bold:
        rPr.append(OxmlElement("w:b"))
    if italic:
        rPr.append(OxmlElement("w:i"))
    if subscript:
        va = OxmlElement("w:vertAlign")
        va.set(W + "val", "subscript")
        rPr.append(va)
    if color is not None:
        for old_c in rPr.findall(W + "color"):
            rPr.remove(old_c)
        c = OxmlElement("w:color")
        c.set(W + "val", color)
        rPr.append(c)
    r.append(rPr)
    t = OxmlElement("w:t")
    set_t_text(t, text)
    r.append(t)
    return r


def replace_plain_p(p_el, runs_spec):
    first_r = p_el.find(W + "r")
    rPr_tpl = deepcopy(first_r.find(W + "rPr")) if (first_r is not None and first_r.find(W + "rPr") is not None) else None
    pPr = p_el.find(W + "pPr")
    for ch in list(p_el):
        if ch is not pPr:
            p_el.remove(ch)
    for spec in runs_spec:
        text = spec[0]
        bold = spec[1] if len(spec) > 1 else False
        italic = spec[2] if len(spec) > 2 else False
        sub = spec[3] if len(spec) > 3 else False
        p_el.append(make_run(text, bold=bold, italic=italic, subscript=sub, rPr_template=rPr_tpl))


def set_cell_plain_text(cell, new_text):
    """Replace text of a table cell while preserving paragraph/run formatting."""
    first_p = cell.paragraphs[0]._p
    replace_plain_p(first_p, [(new_text, False, False)])
    for extra_p in cell.paragraphs[1:]:
        extra_p._p.getparent().remove(extra_p._p)


def parse_cite_key_md(path):
    """Parse 27 valid [@key] -> IEEE citation string from BANG_TRA_CITE_KEY_IEEE.md."""
    cite_map = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line.startswith("|"):
                continue
            parts = [c.strip() for c in line.split("|")[1:-1]]
            if len(parts) < 5:
                continue
            key_col = parts[1].strip("` ")
            if key_col.startswith("[@") and key_col.endswith("]"):
                cite_map[key_col] = parts[4]
    assert len(cite_map) == 27, f"Expected 27 cite keys in {path}, got {len(cite_map)}"
    return cite_map


def parse_italic_markdown(text):
    """Split text with *italic* spans into list of (segment, is_italic)."""
    out = []
    pos = 0
    for m in re.finditer(r"\*([^*]+)\*", text):
        if m.start() > pos:
            out.append((text[pos:m.start()], False))
        out.append((m.group(1), True))
        pos = m.end()
    if pos < len(text):
        out.append((text[pos:], False))
    return out


def convert_cite_keys_in_p(p_el, key_to_num):
    """
    Replace every [@key] in paragraph p_el (which may span multiple w:r runs)
    with <w:hyperlink w:anchor="ref_i" w:history="1"><w:r>...</w:r></w:hyperlink>,
    NEVER touching m:oMath, m:oMathPara, w:drawing, or existing hyperlinks.
    """
    replaced = 0
    # Process contiguous runs (not inside hyperlinks/oMath/drawing)
    # Repeat until no [@key] remains in direct w:r children of p_el
    while True:
        # Build list of contiguous w:r groups
        groups = []
        cur = []
        for ch in list(p_el):
            tag = etree.QName(ch).localname
            if tag == "r" and not xp(ch, ".//w:drawing | .//w:br | .//w:tab | .//w:cr"):
                cur.append(ch)
            elif tag in ("bookmarkStart", "bookmarkEnd", "proofErr"):
                continue
            else:
                if cur:
                    groups.append(cur)
                    cur = []
        if cur:
            groups.append(cur)

        found_any = False
        for grp in groups:
            # Flatten (run_el, t_el, text)
            items = []
            for r in grp:
                ts = xp(r, "./w:t")
                if not ts:
                    continue
                for t in ts:
                    items.append((r, t, t.text or ""))
            joined = "".join(x[2] for x in items)
            m = re.search(r"\[@[a-zA-Z0-9_]+\]", joined)
            if not m:
                continue
            key = m.group(0)
            if key not in key_to_num:
                raise ValueError(f"Unknown cite key found: {key!r} in text: {joined[:120]!r}")
            num = key_to_num[key]
            start_pos, end_pos = m.start(), m.end()

            # Locate start and end items
            cum = 0
            s_idx = e_idx = None
            s_off = e_off = 0
            for idx, (_, _, txt) in enumerate(items):
                nxt = cum + len(txt)
                if s_idx is None and start_pos < nxt:
                    s_idx = idx
                    s_off = start_pos - cum
                if s_idx is not None and end_pos <= nxt:
                    e_idx = idx
                    e_off = end_pos - cum
                    break
                cum = nxt

            start_r, start_t, start_txt = items[s_idx]
            end_r, end_t, end_txt = items[e_idx]
            prefix = start_txt[:s_off]
            suffix = end_txt[e_off:]
            rPr_tpl = deepcopy(start_r.find(W + "rPr")) if start_r.find(W + "rPr") is not None else None

            # Build hyperlink element
            hl = OxmlElement("w:hyperlink")
            hl.set(W + "anchor", f"ref_{num}")
            hl.set(W + "history", "1")
            hl_run = make_run(f"[{num}]", bold=False, italic=False, rPr_template=rPr_tpl, color="000000")
            hl.append(hl_run)

            if s_idx == e_idx:
                # Single run split into: [prefix_run?] + hl + [suffix_run?]
                if prefix:
                    set_t_text(start_t, prefix)
                    start_r.addnext(hl)
                else:
                    start_r.addnext(hl)
                    start_r.getparent().remove(start_r)
                if suffix:
                    suf_r = make_run(suffix, rPr_template=rPr_tpl)
                    hl.addnext(suf_r)
            else:
                # Spans multiple runs
                if prefix:
                    set_t_text(start_t, prefix)
                    start_r.addnext(hl)
                else:
                    start_r.addnext(hl)
                    start_r.getparent().remove(start_r)
                # Empty or remove middle runs
                for mid_i in range(s_idx + 1, e_idx):
                    mid_r, mid_t, _ = items[mid_i]
                    set_t_text(mid_t, "")
                # Handle end_r
                if suffix:
                    set_t_text(end_t, suffix)
                else:
                    set_t_text(end_t, "")

            replaced += 1
            found_any = True
            break  # restart while loop for this paragraph cleanly

        if not found_any:
            break
    return replaced


def main():
    # 1. Backup
    if not os.path.exists(BACKUP):
        shutil.copy2(SRC, BACKUP)
        print(f"[BACKUP] Created: {BACKUP} ({os.path.getsize(BACKUP):,} bytes)")
    else:
        print(f"[BACKUP] Using existing: {BACKUP} ({os.path.getsize(BACKUP):,} bytes)")

    cite_map = parse_cite_key_md(CITE_MD)
    doc = Document(BACKUP)
    root = doc.element

    before_omath = len(xp(root, ".//m:oMath"))
    before_omathpara = len(xp(root, ".//m:oMathPara"))
    before_drawing = len(xp(root, ".//w:drawing"))
    print(f"[BEFORE] m:oMath={before_omath}, m:oMathPara={before_omathpara}, w:drawing={before_drawing}")

    # =========================================================================
    # TASK 1 — INSERT CONTENT FOR SECTION 6. BỐ CỤC BÁO CÁO
    # =========================================================================
    idx_m6 = None
    idx_m5 = None
    for i, p in enumerate(doc.paragraphs):
        if p.style.name == "Heading 2" and p.text.strip().startswith("6. Bố cục báo cáo"):
            idx_m6 = i
        if p.style.name == "Heading 2" and p.text.strip().startswith("5. Phương pháp nghiên cứu"):
            idx_m5 = i
    assert idx_m6 is not None and idx_m5 is not None, "Could not locate Mục 5/6!"

    ref_normal_p = doc.paragraphs[idx_m5 + 1]._p  # Normal intro paragraph under Mục 5
    pPr_normal = deepcopy(ref_normal_p.find(W + "pPr")) if ref_normal_p.find(W + "pPr") is not None else OxmlElement("w:pPr")
    first_r_m5 = ref_normal_p.find(W + "r")
    rPr_m5 = deepcopy(first_r_m5.find(W + "rPr")) if (first_r_m5 is not None and first_r_m5.find(W + "rPr") is not None) else None

    def make_bullet_pPr(level=0):
        pPr = deepcopy(pPr_normal)
        for old_ind in pPr.findall(W + "ind"):
            pPr.remove(old_ind)
        ind = OxmlElement("w:ind")
        if level == 0:
            ind.set(W + "left", "567")      # 1.0 cm
            ind.set(W + "hanging", "284")   # 0.5 cm
        else:
            ind.set(W + "left", "1020")     # 1.8 cm
            ind.set(W + "hanging", "284")   # 0.5 cm
        pPr.append(ind)
        return pPr

    m6_paras = [
        (deepcopy(pPr_normal), [
            ("Ngoài phần hành chính đầu bài, Tài liệu tham khảo và Phụ lục, nội dung chính của báo cáo được tổ chức thành ba phần như sau:", False, False, False)
        ]),
        (make_bullet_pPr(0), [
            ("- ", False, False, False),
            ("PHẦN 1: MỞ ĐẦU: ", True, False, False),
            ("Trình bày lý do chọn đề tài, mục tiêu nghiên cứu, bốn câu hỏi nghiên cứu (RQ1–RQ4), đối tượng và phạm vi nghiên cứu, phương pháp thực hiện cùng các đóng góp chính của tiểu luận.", False, False, False),
        ]),
        (make_bullet_pPr(0), [
            ("- ", False, False, False),
            ("PHẦN 2: NỘI DUNG: ", True, False, False),
            ("Gồm bốn chương triển khai lần lượt từ cơ sở lý thuyết đến đánh giá thực nghiệm:", False, False, False),
        ]),
        (make_bullet_pPr(1), [
            ("+ ", False, False, False),
            ("Chương 1. Cơ sở lý thuyết và Tổng quan nghiên cứu: ", True, False, False),
            ("Trình bày thuyết Hệ thống Học tập Bổ sung (CLS), bộ nhớ dài hạn cho AI Agent theo chu trình Write–Manage–Read, các hướng truy xuất thích ứng, cơ chế phân tầng chi phí (Cascade), hiệu chuẩn ngưỡng, hiện tượng ảo ảnh độ lớn điểm số (Magnitude Mirage), kỹ thuật cắt ngữ cảnh hậu truy xuất và định vị khoảng trống nghiên cứu.", False, False, False),
        ]),
        (make_bullet_pPr(1), [
            ("+ ", False, False, False),
            ("Chương 2. Thiết kế Kiến trúc Dual-Memory và Cơ chế Retrieval Gating V3: ", True, False, False),
            ("Mô tả tổng quan Kiến trúc V3, Đường Ghi (Write-Path gồm Episodic Store và Semantic Store rút gọn), Đường Đọc (Read-Path với Retrieval Gating hai tầng, Trọng tài LLM TA-ARE và cắt thích ứng Adaptive-k kết hợp sàn K", False, False, False),
            ("min", False, False, True),
            ("), các biến thể vùng điểm thấp (V1 và V2) cùng bảng tham số đóng băng.", False, False, False),
        ]),
        (make_bullet_pPr(1), [
            ("+ ", False, False, False),
            ("Chương 3. Cài đặt và Phương pháp Thực nghiệm: ", True, False, False),
            ("Trình bày hai bộ dữ liệu LoCoMo và LongMemEval-S, quy trình phân chia chống rò rỉ (tập Dev và hai lát cắt kiểm thử độc lập), ma trận cấu hình đối chứng (C1–C6, C9) và quyết định dừng C7-Jev, hạ tầng mô hình, giao thức đo lường thống kê (Cluster Bootstrap, Paired Exact McNemar, thẩm định thủ công) cùng nhật ký kiểm soát chất lượng và minh bạch Proxy Judge.", False, False, False),
        ]),
        (make_bullet_pPr(1), [
            ("+ ", False, False, False),
            ("Chương 4. Kết quả Thực nghiệm và Phân tích Chuyên sâu: ", True, False, False),
            ("Báo cáo và phân tích kết quả trên Lát cắt 1 (In-Domain) và Lát cắt 2 (Cross-Dataset OOD), bằng chứng định lượng vùng Tầng 2 (N = 210 và N = 198), chuỗi thí nghiệm chẩn đoán hậu truy xuất trên Dev (B1, B1.5, B2), lượt kiểm chứng đóng băng một lần cấu hình C9, phân tích 12 ca SKIP tại Tầng 2 và kiểm toán phạm vi Dual-Memory.", False, False, False),
        ]),
        (make_bullet_pPr(0), [
            ("- ", False, False, False),
            ("PHẦN 3: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN: ", True, False, False),
            ("Tổng kết đối chiếu bốn câu hỏi nghiên cứu (RQ1–RQ4), tuyên bố minh bạch các giới hạn nghiên cứu (Limitations) và đề xuất hướng phát triển cho giai đoạn Khóa luận Tốt nghiệp.", False, False, False),
        ]),
        (make_bullet_pPr(0), [
            ("- ", False, False, False),
            ("Tài liệu tham khảo và Phụ lục (A–C): ", True, False, False),
            ("Liệt kê danh mục tài liệu tham khảo theo chuẩn IEEE; Phụ lục A trích nguyên văn các prompt sử dụng trong thực nghiệm; Phụ lục B tóm tắt 43 dòng Bảng truy vết cơ sở khoa học; và Phụ lục C liệt kê danh mục mã nguồn, kịch bản chạy và tệp nhật ký phục vụ tái lập.", False, False, False),
        ]),
    ]

    anchor_el = doc.paragraphs[idx_m6]._p
    for pPr_el, specs in m6_paras:
        new_p = OxmlElement("w:p")
        new_p.append(pPr_el)
        for text, b, it, sub in specs:
            new_p.append(make_run(text, bold=b, italic=it, subscript=sub, rPr_template=rPr_m5))
        anchor_el.addnext(new_p)
        anchor_el = new_p
    print(f"[TASK 1] Inserted {len(m6_paras)} paragraphs under '6. Bố cục báo cáo'.")

    # =========================================================================
    # TASK 2 — MANUAL FIXES, INTERNAL CLEANUP & HCMUTE LAYOUT
    # =========================================================================

    # 2.1 Kế hoạch thực hiện table
    c_kh = 0
    for tbl in doc.tables:
        if len(tbl.rows) >= 7 and "Giai đoạn 1" in tbl.rows[1].cells[0].text:
            set_cell_plain_text(tbl.rows[1].cells[2], "Khảo sát tài liệu toàn văn, thiết lập quy chuẩn ghi chép và truy vết khoa học, thiết kế Kiến trúc V3, cài đặt các module lõi và 39/39 unit tests.")
            set_cell_plain_text(tbl.rows[3].cells[3], "Bảng tổng hợp kết quả thực nghiệm (Phụ lục C), Human Verification Stage C (19/20)")
            replace_in_element_safe(tbl.rows[4].cells[2].paragraphs[0]._p, "hoàn thiện bản thảo V1", "hoàn thiện bản thảo sơ bộ lần 1")
            set_cell_plain_text(tbl.rows[4].cells[3], "Bản thảo sơ bộ lần 1")
            set_cell_plain_text(tbl.rows[5].cells[3], "Log thô & tổng hợp B1, B1.5, B2, C9; Bảng truy vết 43 dòng")
            set_cell_plain_text(tbl.rows[6].cells[2], "Kiểm toán toàn diện số liệu, trích dẫn và biên tập hoàn chỉnh báo cáo theo quy chuẩn Khoa CNTT – HCMUTE.")
            set_cell_plain_text(tbl.rows[6].cells[3], "Báo cáo Tiểu luận Chuyên ngành hoàn chỉnh")
            c_kh = 1
            break
    print(f"[TASK 2.1] Updated Kế hoạch thực hiện table: {c_kh}")

    # 2.2 Remove TOC Update Field placeholder
    c_toc_del = 0
    for p in list(doc.paragraphs):
        if "Update Field" in p.text:
            p._p.getparent().remove(p._p)
            c_toc_del += 1
    print(f"[TASK 2.2] Removed TOC Update Field placeholder: {c_toc_del}")

    # 2.3 Mục 3.5 ý 1 duplicate phrase
    c_35 = 0
    for p in doc.paragraphs:
        c_35 += replace_in_element_safe(
            p._p,
            "Trong các lần chạy thử ban đầu (trong giai đoạn chạy thử ban đầu) ,thao tác",
            "Trong giai đoạn chạy thử ban đầu, thao tác"
        )
    print(f"[TASK 2.3] Fixed Mục 3.5 duplicate phrase: {c_35}")

    # 2.4 Chương 4: move convention paragraph above 4.1., fix B4.1 / B4.3 / B4.10
    ch4_h1 = None
    conv_p = None
    for p in doc.paragraphs:
        if p.style.name == "Heading 1" and p.text.strip().startswith("CHƯƠNG 4."):
            ch4_h1 = p
        if p.text.strip().startswith("Để bảo đảm tính nhất quán trong toàn bộ chương"):
            conv_p = p
    assert ch4_h1 is not None and conv_p is not None, "Ch4 heading or convention paragraph not found!"
    ch4_h1._p.addnext(conv_p._p)
    print("[TASK 2.4a] Moved Chương 4 convention paragraph immediately below CHƯƠNG 4 Heading 1.")

    c_b41 = c_b410 = c_b43 = 0
    for p in doc.paragraphs:
        c_b41 += replace_in_element_safe(
            p._p,
            "data/tổng hợp thực nghiệm Lát cắt 1 (Phụ lục C)",
            "bảng tổng hợp kết quả thực nghiệm Lát cắt 1 (Phụ lục C)"
        )
        c_b410 += replace_in_element_safe(
            p._p,
            "theo bảng Lát cắt 1 đã nghiệm thu tại tổng hợp thực nghiệm Lát cắt 1 (Phụ lục C)",
            "theo kết quả Lát cắt 1 đã nghiệm thu (Bảng 4.1)"
        )
    for tbl in doc.tables:
        if tbl.rows and len(tbl.rows[0].cells) >= 2 and "Mô tả chuẩn xác" in tbl.rows[0].cells[1].text:
            for cp in tbl.rows[0].cells[1].paragraphs:
                c_b43 += replace_in_element_safe(cp._p, "Mô tả chuẩn xác ", "Mô tả")
                c_b43 += replace_in_element_safe(cp._p, "Mô tả chuẩn xác", "Mô tả")
    print(f"[TASK 2.4b] B4.1 note={c_b41}, B4.3 col2={c_b43}, B4.10 note={c_b410}")

    # 2.5 Swap all 4 figure captions below their drawings
    swapped_figs = []
    body_children = list(doc.element.body)
    for i, el in enumerate(body_children):
        if etree.QName(el).localname != "p":
            continue
        txt = "".join(xp(el, ".//w:t/text()")).strip()
        if any(txt.startswith(h) for h in ("Hình 2.1.", "Hình 2.2.", "Hình 4.1.", "Hình 4.2.")):
            if i + 1 < len(body_children):
                nxt = body_children[i + 1]
                if etree.QName(nxt).localname == "p" and len(xp(nxt, ".//w:drawing")) > 0:
                    nxt.addnext(el)
                    # Add keepNext on image paragraph so caption stays with image
                    nxt_pPr = nxt.find(W + "pPr")
                    if nxt_pPr is None:
                        nxt_pPr = OxmlElement("w:pPr")
                        nxt.insert(0, nxt_pPr)
                    if nxt_pPr.find(W + "keepNext") is None:
                        nxt_pPr.append(OxmlElement("w:keepNext"))
                    swapped_figs.append(txt[:12])
    print(f"[TASK 2.5] Swapped figure captions below drawings ({len(swapped_figs)}): {swapped_figs}")

    # 2.6 Phụ lục A & Phụ lục B cleanup
    c_pla = c_plb_title = c_plb_intro = c_plb_rows = 0
    for p in doc.paragraphs:
        c_pla += replace_in_element_safe(
            p._p,
            "Theo yêu cầu khả năng tái lập Nhằm bảo đảm khả năng tái lập thực nghiệm toàn bộ prompt",
            "Nhằm bảo đảm khả năng tái lập thực nghiệm, toàn bộ prompt"
        )
        if p.style.name == "Heading 2" and p.text.strip().startswith("Phụ lục B."):
            replace_plain_p(p._p, [("Phụ lục B. Tóm tắt Bảng truy vết cơ sở khoa học (43 dòng)", False, False)])
            c_plb_title += 1
        if "Bảng tổng hợp đầy đủ Dòng 1–43 đã kiểm." in p.text:
            replace_plain_p(p._p, [(
                "Bảng PL.B tổng hợp 43 quyết định thiết kế, phương pháp đo lường và kiểm chứng thực nghiệm cốt lõi của đề tài cùng nguồn cơ sở học thuật hoặc bằng chứng thực đo tương ứng.",
                False, False
            )])
            c_plb_intro += 1

    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for cp in cell.paragraphs:
                    c_plb_rows += replace_in_element_safe(cp._p, "(audit_draft_v2_forensics.py)", "(kịch bản kiểm toán ngoại tuyến)")
                    c_plb_rows += replace_in_element_safe(cp._p, "; BalanceRAG loại khỏi TLTK", "")
                    c_plb_rows += replace_in_element_safe(cp._p, " (không đưa Jev-Mem vào TLTK)", "")
                    c_plb_rows += replace_in_element_safe(cp._p, "; Haystack loại trừ", "")
    print(f"[TASK 2.6] PL.A={c_pla}, PL.B title={c_plb_title}, PL.B intro={c_plb_intro}, PL.B rows={c_plb_rows}")

    # =========================================================================
    # TASK 3 — IEEE CITATIONS (FIRST-APPEARANCE SCAN, BOOKMARKS, HYPERLINKS)
    # =========================================================================

    # 3.1 Scan body from Heading1 "PHẦN 1: MỞ ĐẦU" to end
    in_main_body = False
    ordered_keys = []
    for child in doc.element.body:
        tag = etree.QName(child).localname
        if tag == "p":
            pStyle = xp(child, "./w:pPr/w:pStyle/@w:val")
            ptxt = "".join(xp(child, ".//w:t/text()")).strip()
            if pStyle and pStyle[0] == "Heading1" and ptxt == "PHẦN 1: MỞ ĐẦU":
                in_main_body = True
        if not in_main_body:
            continue
        t = "".join(xp(child, ".//w:t/text()"))
        for m in re.finditer(r"\[@[^\]]+\]", t):
            k = m.group(0)
            if k not in cite_map:
                raise ValueError(f"Invalid/unverified cite key in main body: {k!r}")
            if k not in ordered_keys:
                ordered_keys.append(k)

    # Also check if any valid cite key appeared ONLY before PHẦN 1: MỞ ĐẦU (unlikely, but check)
    for child in doc.element.body:
        t = "".join(xp(child, ".//w:t/text()"))
        for m in re.finditer(r"\[@[^\]]+\]", t):
            k = m.group(0)
            if k not in cite_map:
                raise ValueError(f"Invalid/unverified cite key in document: {k!r}")
            if k not in ordered_keys:
                ordered_keys.append(k)

    key_to_num = {k: idx + 1 for idx, k in enumerate(ordered_keys)}
    print(f"[TASK 3.1] Scanned {len(ordered_keys)} unique valid cite keys in IEEE first-appearance order.")

    # 3.2 Fill TÀI LIỆU THAM KHẢO with bookmarks ref_1..ref_N
    tltk_h1 = None
    tltk_placeholder = None
    for p in doc.paragraphs:
        if p.style.name == "Heading 1" and p.text.strip() == "TÀI LIỆU THAM KHẢO":
            tltk_h1 = p
        if "Sẽ tự động điền chuẩn IEEE" in p.text:
            tltk_placeholder = p
    assert tltk_h1 is not None, "Heading 'TÀI LIỆU THAM KHẢO' not found!"
    if tltk_placeholder is not None:
        tltk_placeholder._p.getparent().remove(tltk_placeholder._p)

    # Find max existing bookmark id
    existing_bm_ids = [int(x) for x in xp(root, "//w:bookmarkStart/@w:id") if str(x).isdigit()]
    next_bm_id = (max(existing_bm_ids) if existing_bm_ids else 0) + 1

    # Build IEEE reference paragraphs
    ref_anchor = tltk_h1._p
    for idx, key in enumerate(ordered_keys, start=1):
        ieee_str = cite_map[key]
        ref_p = OxmlElement("w:p")
        pPr = OxmlElement("w:pPr")
        jc = OxmlElement("w:jc")
        jc.set(W + "val", "both")
        pPr.append(jc)
        sp = OxmlElement("w:spacing")
        sp.set(W + "after", "100")
        sp.set(W + "line", "312")
        sp.set(W + "lineRule", "auto")
        pPr.append(sp)
        ind = OxmlElement("w:ind")
        ind.set(W + "left", "640")
        ind.set(W + "hanging", "640")
        pPr.append(ind)
        ref_p.append(pPr)

        bm_start = OxmlElement("w:bookmarkStart")
        bm_start.set(W + "id", str(next_bm_id))
        bm_start.set(W + "name", f"ref_{idx}")
        ref_p.append(bm_start)

        ref_p.append(make_run(f"[{idx}]\t", bold=False, italic=False, rPr_template=rPr_m5))
        for seg_txt, is_it in parse_italic_markdown(ieee_str):
            ref_p.append(make_run(seg_txt, bold=False, italic=is_it, rPr_template=rPr_m5))

        bm_end = OxmlElement("w:bookmarkEnd")
        bm_end.set(W + "id", str(next_bm_id))
        ref_p.append(bm_end)
        next_bm_id += 1

        ref_anchor.addnext(ref_p)
        ref_anchor = ref_p
    print(f"[TASK 3.2] Populated TÀI LIỆU THAM KHẢO with {len(ordered_keys)} bookmarked IEEE entries (ref_1..ref_{len(ordered_keys)}).")

    # 3.3 Replace all [@key] in all paragraphs and all table cells with internal hyperlinks
    total_hl = 0
    for p in doc.paragraphs:
        if "[@" in p.text:
            total_hl += convert_cite_keys_in_p(p._p, key_to_num)
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for cp in cell.paragraphs:
                    if "[@" in cp.text:
                        total_hl += convert_cite_keys_in_p(cp._p, key_to_num)
    print(f"[TASK 3.3] Replaced {total_hl} [@key] occurrences with internal hyperlinks.")

    # Save
    doc.save(SRC)
    print(f"[SAVED] {SRC}")

    # =========================================================================
    # VERIFICATION REPORT
    # =========================================================================
    doc2 = Document(SRC)
    root2 = doc2.element
    after_omath = len(xp(root2, ".//m:oMath"))
    after_omathpara = len(xp(root2, ".//m:oMathPara"))
    after_drawing = len(xp(root2, ".//w:drawing"))
    ref_bms = [n for n in xp(root2, "//w:bookmarkStart/@w:name") if n.startswith("ref_")]
    ref_hls = [a for a in xp(root2, "//w:hyperlink/@w:anchor") if a.startswith("ref_")]

    print("\n================ FINAL VERIFICATION REPORT ================")
    print(f"m:oMath     : before={before_omath} -> after={after_omath}")
    print(f"m:oMathPara : before={before_omathpara} -> after={after_omathpara}")
    print(f"w:drawing   : before={before_drawing} -> after={after_drawing}")
    print(f"Bookmarks   : {len(ref_bms)} (ref_1..ref_{len(ref_bms)})")
    print(f"Hyperlinks  : {len(ref_hls)} internal citation links")

    print("\n--- IEEE Citation Mapping [1]..[N] ---")
    for idx, k in enumerate(ordered_keys, start=1):
        print(f"  [{idx:2d}] {k:18s} -> {cite_map[k][:80]}...")

    # Full text check
    all_chunks = []
    for p in doc2.paragraphs:
        all_chunks.append("".join(xp(p._p, ".//w:t/text() | .//m:t/text()")))
    for tbl in doc2.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for cp in cell.paragraphs:
                    all_chunks.append("".join(xp(cp._p, ".//w:t/text() | .//m:t/text()")))
    full_text = "\n".join(all_chunks)

    forbidden = [
        "[@", "draft_v2", "audit_draft_v2_forensics", "Update Field",
        "Sẽ tự động điền", "Theo yêu cầu khả năng tái lập Nhằm",
        "data/tổng hợp", "ban đầu (trong giai đoạn", "đã kiểm.",
        "BalanceRAG", "Haystack", "không đưa Jev-Mem",
    ]
    print("\n--- Forbidden Strings Check ---")
    for s in forbidden:
        cnt = full_text.count(s)
        print(f"  {s!r:38s} -> {'OK (0)' if cnt == 0 else f'REMAINING ({cnt})!'}")

    # Layout checks
    print("\n--- Layout Verification ---")
    # Check Mục 6
    for i, p in enumerate(doc2.paragraphs):
        if p.style.name == "Heading 2" and p.text.strip().startswith("6. Bố cục báo cáo"):
            print(f"  Mục 6 [P{i}]: next para = {doc2.paragraphs[i+1].text[:80]!r}")
    # Check Ch4 convention before 4.1
    body2 = list(doc2.element.body)
    for i, el in enumerate(body2):
        if etree.QName(el).localname == "p":
            txt = "".join(xp(el, ".//w:t/text()")).strip()
            if txt.startswith("CHƯƠNG 4.") and xp(el, "./w:pPr/w:pStyle/@w:val") == ["Heading1"]:
                nxt1 = "".join(xp(body2[i+1], ".//w:t/text()")).strip()
                nxt2 = "".join(xp(body2[i+2], ".//w:t/text()")).strip()
                print(f"  CHƯƠNG 4 -> next1={nxt1[:55]!r} | next2={nxt2[:40]!r}")
    # Check 4 figures below drawings
    for i, el in enumerate(body2):
        if etree.QName(el).localname == "p":
            txt = "".join(xp(el, ".//w:t/text()")).strip()
            if any(txt.startswith(h) for h in ("Hình 2.1.", "Hình 2.2.", "Hình 4.1.", "Hình 4.2.")) and i > 170:
                prev_has_draw = len(xp(body2[i-1], ".//w:drawing")) > 0
                print(f"  {txt[:12]} prev_is_drawing={prev_has_draw}")


if __name__ == "__main__":
    main()
