import os
import re
import shutil
import sys
from copy import deepcopy
from docx import Document
from docx.oxml import OxmlElement
from docx.shared import Pt
from lxml import etree

sys.stdout.reconfigure(encoding="utf-8")

SRC = r"C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx"
BACKUP = r"C:\ncTLCN\draft_v2\22110366_BACKUP_BEFORE_FIX_N2_N3.docx"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
XML_NS = "http://www.w3.org/XML/1998/namespace"
NS = {"w": W_NS, "m": M_NS}
W = f"{{{W_NS}}}"
M = f"{{{M_NS}}}"


def xp(el, expr):
    return etree._Element.xpath(el, expr, namespaces=NS)


def set_t_text(t_el, text):
    t_el.text = text
    if text and (text[0].isspace() or text[-1].isspace()):
        t_el.set(f"{{{XML_NS}}}space", "preserve")
    elif f"{{{XML_NS}}}space" in t_el.attrib:
        del t_el.attrib[f"{{{XML_NS}}}space"]


def get_text_segments(p_el):
    """
    Return list of segments; each segment is a list of w:t elements that are
    contiguous in visual text (not separated by m:oMath, m:oMathPara, w:drawing,
    w:br, w:tab, w:cr, etc.).
    """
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
        elif tag == "hyperlink":
            for hchild in child:
                htag = etree.QName(hchild).localname
                if htag == "r":
                    for sub in hchild:
                        stag = etree.QName(sub).localname
                        if stag == "t":
                            cur.append(sub)
                        elif stag in ("br", "cr", "tab", "drawing"):
                            flush()
                else:
                    flush()
        else:
            # oMath, oMathPara, etc.
            flush()
    flush()
    return segments


def replace_in_element_safe(p_el, old, new):
    """Replace all occurrences of `old` with `new` inside contiguous w:t segments without touching oMath/drawing."""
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
            # Map character positions to (seg_idx, local_offset)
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


def make_run(text, bold=False, italic=False, rPr_template=None):
    r = etree.Element(W + "r")
    if rPr_template is not None:
        rPr = deepcopy(rPr_template)
        # remove existing b/i before setting
        for tag in ("b", "bCs", "i", "iCs"):
            for old_el in rPr.findall(W + tag):
                rPr.remove(old_el)
    else:
        rPr = etree.Element(W + "rPr")
        rFonts = etree.SubElement(rPr, W + "rFonts")
        for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
            rFonts.set(W + attr, "Times New Roman")
    if bold:
        etree.SubElement(rPr, W + "b")
    if italic:
        etree.SubElement(rPr, W + "i")
    r.append(rPr)
    t = etree.SubElement(r, W + "t")
    set_t_text(t, text)
    return r


def replace_plain_paragraph(p, runs_spec):
    """
    Replace contents of a paragraph that has NO oMath and NO drawing (or intentionally replaced like 2.4).
    runs_spec: list of (text, bold, italic)
    Preserves pPr and copies rPr font template from first run if present.
    """
    first_r = p._p.find(W + "r")
    rPr_tpl = first_r.find(W + "rPr") if first_r is not None else None
    pPr = p._p.find(W + "pPr")
    for child in list(p._p):
        if child is not pPr:
            p._p.remove(child)
    for text, bold, italic in runs_spec:
        p._p.append(make_run(text, bold=bold, italic=italic, rPr_template=rPr_tpl))


def insert_paragraph_after(ref_p, runs_spec, pPr_template=None, rPr_template=None):
    new_p = OxmlElement("w:p")
    if pPr_template is not None:
        new_p.append(deepcopy(pPr_template))
    else:
        pPr = ref_p._p.find(W + "pPr")
        if pPr is not None:
            new_p.append(deepcopy(pPr))
    if rPr_template is None:
        first_r = ref_p._p.find(W + "r")
        rPr_template = first_r.find(W + "rPr") if first_r is not None else None
    for text, bold, italic in runs_spec:
        new_p.append(make_run(text, bold=bold, italic=italic, rPr_template=rPr_template))
    ref_p._p.addnext(new_p)
    return new_p


def find_heading_index(doc, prefix):
    for i, p in enumerate(doc.paragraphs):
        if p.style.name.startswith("Heading") and p.text.strip().startswith(prefix):
            return i
    return None


def main():
    # 1. Mandatory backup
    if not os.path.exists(BACKUP):
        shutil.copy2(SRC, BACKUP)
        print(f"[BACKUP] Created: {BACKUP} ({os.path.getsize(BACKUP):,} bytes)")
    else:
        print(f"[BACKUP] Already exists: {BACKUP} ({os.path.getsize(BACKUP):,} bytes)")

    # Read cleanly from BACKUP so reruns are 100% deterministic and idempotent
    doc = Document(BACKUP)
    root = doc.element
    before_omath = len(xp(root, ".//m:oMath"))
    before_omathpara = len(xp(root, ".//m:oMathPara"))
    before_drawing = len(xp(root, ".//w:drawing"))
    print(f"[BEFORE] m:oMath={before_omath}, m:oMathPara={before_omathpara}, w:drawing={before_drawing}")

    # =========================================================================
    # PART A — TECHNICAL & CROSS-CHAPTER FIXES (NHOM 2)
    # =========================================================================

    # A1. Rewrite section 2.4 (P324)
    idx_24 = find_heading_index(doc, "2.4.")
    assert idx_24 is not None, "Heading 2.4 not found!"
    p_24 = doc.paragraphs[idx_24 + 1]
    assert "Biến thể V1" in p_24.text, f"Unexpected P after 2.4: {p_24.text[:80]}"
    omath_removed_24 = len(xp(p_24._p, ".//m:oMath"))
    # Capture rPr template from p_24 before clearing
    first_r_24 = p_24._p.find(W + "r")
    rPr_24 = deepcopy(first_r_24.find(W + "rPr")) if (first_r_24 is not None and first_r_24.find(W + "rPr") is not None) else None
    pPr_24 = deepcopy(p_24._p.find(W + "pPr")) if p_24._p.find(W + "pPr") is not None else None

    replace_plain_paragraph(p_24, [
        ("Để đánh giá riêng chiến lược xử lý tại miền điểm tương đồng thấp (s₁ ≤ τ_low), Kiến trúc V3 thiết kế hai biến thể cùng chia sẻ nguyên vẹn đường đọc hai tầng (gồm thăm dò song tín hiệu s₁, Δs, bảo vệ chống ", False, False),
        ("Magnitude Mirage", False, True),
        (", Trọng tài Tầng 2 ", False, False),
        ("TA-ARE", False, True),
        (" và cắt ngữ cảnh ", False, False),
        ("Adaptive-k", False, True),
        (" kết hợp sàn K_min), chỉ khác nhau ở nhánh rẽ tại vùng điểm thấp như minh họa trong Hình 2.2:", False, False),
    ])

    # Insert V1 and V2 bullet paragraphs right after p_24 (insert V2 first then V1, or chain)
    p_v1 = insert_paragraph_after(p_24, [
        ("• ", False, False),
        ("Biến thể V1 (", True, False),
        ("Strict SKIP", True, True),
        (" — cấu hình C5 và C9): ", True, False),
        ("Khi s₁ ≤ τ_low, hệ thống bỏ qua truy xuất bộ nhớ dài hạn ngay tại Tầng 1 (SKIP, kho đích NONE) và trả lời trực tiếp bằng tri thức tham số kết hợp ngữ cảnh hội thoại gần nhất, nhằm tối ưu triệt để chi phí token và độ trễ.", False, False),
    ], pPr_template=pPr_24, rPr_template=rPr_24)

    # Insert V2 after p_v1
    new_v2 = OxmlElement("w:p")
    if pPr_24 is not None:
        new_v2.append(deepcopy(pPr_24))
    for text, bold, italic in [
        ("• ", False, False),
        ("Biến thể V2 (", True, False),
        ("Macro-Intent Routing", True, True),
        (" — cấu hình C6): ", True, False),
        ("Khi s₁ ≤ τ_low, thay vì bỏ qua ngay, hệ thống kiểm tra nhanh truy vấn bằng bộ 16 biểu thức chính quy song ngữ (macro_intent_patterns, được gắn nhãn giả thuyết/heuristic tạm thời) nhận diện các câu hỏi tổng hợp vĩ mô (như “tổng kết”, “tóm tắt”, “summarize”, “overview”). Nếu khớp mẫu, hệ thống định tuyến truy xuất sang Kho ký ức ngữ nghĩa rút gọn (", False, False),
        ("Semantic Store", False, True),
        (", top_k_semantic = 2); ngược lại trả về quyết định SKIP.", False, False),
    ]:
        new_v2.append(make_run(text, bold=bold, italic=italic, rPr_template=rPr_24))
    p_v1.addnext(new_v2)
    print(f"[A1] Rewrote section 2.4 (removed {omath_removed_24} old oMath from obsolete V1 paragraph, added V1 & V2 bullets).")

    # A2. Sync TA-ARE classification in Section 2.3.3 and Table 2.1
    idx_233 = find_heading_index(doc, "2.3.3.")
    assert idx_233 is not None, "Heading 2.3.3 not found!"
    p_233_intro = doc.paragraphs[idx_233 + 1]
    c_a2_intro = replace_in_element_safe(
        p_233_intro._p,
        "bộ phân loại TA-ARE được thu gọn thành ba lớp:",
        "trong ngữ cảnh hội thoại tương tác có thể mở rộng thêm nhánh làm rõ (CLARIFY), nhưng trong giao thức đánh giá ngoại tuyến trên benchmark của đề tài (build_ta_are_prompt(), Phụ lục A.1), bộ phân loại TA-ARE được thu gọn trực tiếp thành hai nhãn nhị phân [YES] (RETRIEVE) và [NO] (SKIP) với max_tokens = 3, temperature = 0,0:"
    )
    # Also refine the CLARIFY bullet (P314) so it explicitly notes the binary offline collapse without contradiction
    p_233_clarify = doc.paragraphs[idx_233 + 4]
    c_a2_clarify = replace_in_element_safe(
        p_233_clarify._p,
        "đối với giao thức đánh giá ngoại tuyến của đề tài trên các bộ dữ liệu chuẩn (benchmark) có sẵn từ trước, vốn thiếu các lượt đối thoại làm rõ, đề tài thận trọng ánh xạ lại CLARIFY thành RETRIEVE nhằm giảm thiểu rủi ro bỏ qua các bằng chứng được truy xuất có thể rất quan trọng.",
        "đối với giao thức đánh giá ngoại tuyến trên benchmark của đề tài (Phụ lục A.1), vốn thiếu các lượt đối thoại làm rõ, nhánh này được gộp trực tiếp về hai nhãn nhị phân [YES] (RETRIEVE) và [NO] (SKIP) (tương đương thận trọng ánh xạ mọi ca mơ hồ cần làm rõ sang [YES]/RETRIEVE nhằm tránh bỏ sót bằng chứng)."
    )
    # Table 2.1 update
    c_a2_tbl = 0
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for cp in cell.paragraphs:
                    c_a2_tbl += replace_in_element_safe(
                        cp._p,
                        "Phân loại 3 nhãn (RETRIEVE/SKIP/CLARIFY) với No-Document Probe + 4-shot",
                        "Phân loại nhị phân [YES]/[NO] (RETRIEVE/SKIP) với No-Document Probe + 4-shot ICL",
                    )
    print(f"[A2] Synced TA-ARE in 2.3.3 (intro={c_a2_intro}, clarify={c_a2_clarify}) and Table 2.1 (tbl={c_a2_tbl}).")

    # A3. Sync threshold symbols in Chapter 2 (δ_gap -> δ_margin; boundary conditions in 2.3.2 & 2.3.3)
    c_gap_omath = 0
    for om in xp(root, ".//m:oMath"):
        for mt in xp(om, ".//m:t"):
            if mt.text == "gap":
                mt.text = "margin"
                c_gap_omath += 1
            elif mt.text and "gap" in mt.text and "δ" in "".join(xp(om, ".//m:t/text()")):
                mt.text = mt.text.replace("gap", "margin")
                c_gap_omath += 1
    # Also replace δ_gap / δgap in all paragraphs and tables
    c_gap_text = 0
    for p in doc.paragraphs:
        c_gap_text += replace_in_element_safe(p._p, "δ_gap", "δ_margin")
        c_gap_text += replace_in_element_safe(p._p, "δgap", "δ_margin")
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for cp in cell.paragraphs:
                    c_gap_text += replace_in_element_safe(cp._p, "δ_gap", "δ_margin")
                    c_gap_text += replace_in_element_safe(cp._p, "δgap", "δ_margin")

    # Boundary conditions in 2.3.2 (P303: s1 < τlow -> s1 ≤ τlow; P305 & P311: τlow ≤ s1 < τhigh -> τlow < s1 < τhigh)
    idx_232 = find_heading_index(doc, "2.3.2.")
    c_b2_low = 0
    c_b2_amb = 0
    for p in [doc.paragraphs[idx_232 + 2]]:  # P303
        for om in xp(p._p, ".//m:oMath"):
            joined_m = "".join(xp(om, ".//m:t/text()"))
            if joined_m == "s1<τlow":
                for mt in xp(om, ".//m:t"):
                    if mt.text == "<":
                        mt.text = "≤"
                        c_b2_low += 1
    for p in [doc.paragraphs[idx_232 + 4], doc.paragraphs[idx_233 + 1]]:  # P305, P311
        for om in xp(p._p, ".//m:oMath"):
            joined_m = "".join(xp(om, ".//m:t/text()"))
            if joined_m == "τlow≤s1<τhigh":
                for mt in xp(om, ".//m:t"):
                    if mt.text == "≤":
                        mt.text = "<"
                        c_b2_amb += 1
    print(f"[A3] δ_gap->δ_margin (oMath={c_gap_omath}, text={c_gap_text}); boundary (s1≤τlow={c_b2_low}, τlow<s1<τhigh={c_b2_amb}).")

    # A4. Replace first 3 paragraphs under 3.3
    idx_33 = find_heading_index(doc, "3.3.")
    assert idx_33 is not None, "Heading 3.3 not found!"
    p33_1 = doc.paragraphs[idx_33 + 1]
    p33_2 = doc.paragraphs[idx_33 + 2]
    p33_3 = doc.paragraphs[idx_33 + 3]
    assert "Python 3.12" in p33_1.text and "gemma2:9b" in p33_2.text and "ngân sách" in p33_3.text
    assert len(xp(p33_1._p, ".//m:oMath")) == 0 and len(xp(p33_2._p, ".//m:oMath")) == 0 and len(xp(p33_3._p, ".//m:oMath")) == 0
    replace_plain_paragraph(p33_1, [(
        "Phần mềm được triển khai bằng Python 3.12 trên Windows, sử dụng ChromaDB phiên bản >= 0.5.0 để tạo cơ sở dữ liệu vector, với các vector nhúng (embedding) được tạo bằng mô hình all-MiniLM-L6-v2 (384 chiều, chuẩn hóa L₂).",
        False, False
    )])
    replace_plain_paragraph(p33_2, [(
        "Mô hình tạo sinh (LLM Generator) sử dụng gemma2:9b qua Ollama (num_gpu = 999) trên GPU laptop NVIDIA GeForce RTX 4060 có 8.188 MiB VRAM. Trong quá trình sinh, nhiệt độ được đặt là temperature = 0,0, và num_predict được đặt là 512 để đảm bảo hệ số an toàn gấp 12 lần so với Ground Truth dài nhất trong tập Dev (41,2 tokens).",
        False, False
    )])
    replace_plain_paragraph(p33_3, [(
        "Lựa chọn chuyển sang mô hình cục bộ này được gắn nhãn là quyết định heuristic tạm thời do ràng buộc chi phí và hạn ngạch API miễn phí, không mang hàm ý so sánh năng lực giữa các mô hình LLM.",
        False, False
    )])
    print("[A4] Replaced 3 draft paragraphs under section 3.3.")

    # A5. Restore missing token-saving sentence in 4.2 (paragraph 3 under 4.2)
    idx_42 = find_heading_index(doc, "4.2.")
    assert idx_42 is not None, "Heading 4.2 not found!"
    p42_3 = doc.paragraphs[idx_42 + 3]
    c_a5 = replace_in_element_safe(
        p42_3._p,
        "). C5/C6 dẫn đầu cả sáu cấu hình",
        "). Tuy nhiên, C5 cắt giảm 24,5% lượng prompt tokens (632,8 so với 837,9) và 18,4% tổng tokens (683,6 gồm 50,8 gating tokens so với 837,9). C5/C6 dẫn đầu cả sáu cấu hình"
    )
    print(f"[A5] Restored token-saving sentence in 4.2 (hits={c_a5}).")

    # A6. Fix 4.4.3 min=0,2445 phrasing and missing closing parenthesis
    idx_443 = find_heading_index(doc, "4.4.3.")
    assert idx_443 is not None, "Heading 4.4.3 not found!"
    p443_2 = doc.paragraphs[idx_443 + 2]
    c_a6 = replace_in_element_safe(
        p443_2._p,
        "(điểm thấp nhất trung bình đạt min = 0,2445khác hẳn",
        "(giá trị thấp nhất trong top-20 đạt min = 0,2445), khác hẳn"
    )
    print(f"[A6] Fixed 4.4.3 phrasing (hits={c_a6}).")

    # =========================================================================
    # PART B — TYPOS, SPACING, TERMINOLOGY, LATEX & IEEE FIXES (NHOM 3)
    # =========================================================================

    # Global/targeted text replacements (applied safely across all paragraphs and table cells)
    text_rules = [
        # --- Phần 1: Mở đầu ---
        ("chiều dọc", "chiều đọc"),
        ("tương tác Như trên", "tương tác như trên"),
        ("(Như HEMA", "(như HEMA"),
        ("Liu et al.[@liu2024]", "Liu et al. [@liu2024]"),
        ("CraniMem[@cranimem]", "CraniMem [@cranimem]"),
        ("( read- path)", "(Read-Path)"),
        ("bộ phân loại riêng [@selfrag],[@flare],[@adaptiverag]",
         "bộ phân loại riêng như Self-RAG [@selfrag], FLARE [@flare], Adaptive-RAG [@adaptiverag]"),
        ("2 hạn chế  cơ bản", "2 hạn chế cơ bản"),
        ("Để giải  quyết", "Để giải quyết"),
        ("ngữ cảnh dài :", "ngữ cảnh dài:"),
        ("hệ quả :", "hệ quả:"),
        ("McClelland el al.", "McClelland et al."),
        ("O’Reilly el al.", "O’Reilly et al."),
        ("O'Reilly el al.", "O’Reilly et al."),
        ("retrieval gating modunle", "Retrieval Gating Module"),
        ("chi phi tính toán", "chi phí tính toán"),
        ("mô-dun Retrieval Gatting", "mô-đun Retrieval Gating"),
        ("quy tắc phần miền", "quy tắc phân miền"),
        ("QA Accrucy", "QA Accuracy"),
        ("( tính cả", "(tính cả"),
        ("ngững tích lũy", "ngưỡng tích lũy"),
        ("tránh rỏ rỉ", "tránh rò rỉ"),
        ("một lượt  đánh giá", "một lượt đánh giá"),
        ("Retriecal Gating", "Retrieval Gating"),
        ("Always Retrieval Top-5", "Always-Retrieve Top-5"),
        ("Always Retrieval", "Always-Retrieve"),
        ("miền ngưỡng mở hồ", "miền ngưỡng mơ hồ"),
        ("(<=15%)", "(≤ 15%)"),
        ("Always-Retrieve TOP-5", "Always-Retrieve Top-5"),
        ("vận ở cơ chế", "vận hành ở chế độ"),
        ("remperature= 0,0", "temperature = 0,0"),
        ("C7-JEV", "C7-Jev"),
        ("Sematic Store", "Semantic Store"),
        ("có kiếm soát", "có kiểm soát"),
        ("( như LoCoMo", "(như LoCoMo"),
        ("cho bộ chấm điểm LLM Judge\n", "cho bộ chấm điểm LLM Judge.\n"),
        ("than dò", "thăm dò"),
        ("tích lũy(Cumulative Threshold)", "tích lũy (Cumulative Threshold)"),
        ("không vượt trộc việc tang sàn", "không vượt trội việc tăng sàn"),
        (" .Chỉ ra", ". Chỉ ra"),
        (".Chỉ ra", ". Chỉ ra"),

        # --- Chương 1 ---
        ("dung chung", "dùng chung"),
        ("bổ sung chon nhau", "bổ sung cho nhau"),
        ("“củng cố qua phát lại xen kẽ (Interleaved Replay)", "“củng cố qua phát lại xen kẽ” (Interleaved Replay)"),
        ("tầng bổ não mới", "tầng vỏ não mới"),
        ("theo tầng lô", "theo từng lô"),
        ("nhịp song Theta", "nhịp sóng Theta"),
        ("dung LLM đóng băng", "dùng LLM đóng băng"),
        ("Du[@du2026]", "Du [@du2026]"),
        ("mõi hướng", "mỗi hướng"),
        ("dung LLM đóng bang", "dùng LLM đóng băng"),
        ("$F_1$", "F₁"),
        ("xây cở sở", "xây dựng cơ sở"),
        ("cở sở", "cơ sở"),
        ("đọ chênh điểm", "độ chênh điểm"),
        ("rủi của thí nghiệm", "rủi ro của thí nghiệm"),
        ("Các phương pháp truy xuất thích ứng [@flare, @selfrag]",
         "Các phương pháp truy xuất thích ứng như FLARE [@flare], Self-RAG [@selfrag]"),
        ("hoặc [@adaptiverag]", "hoặc Adaptive-RAG [@adaptiverag]"),
        ("Khác với [@smartsearch]", "Khác với SmartSearch [@smartsearch]"),
        ("và [@cranimem]", "và CraniMem [@cranimem]"),

        # --- Chương 2 ---
        ("Read Path", "Read-Path"),
        ("cài đặt cụ thể từ [@ms2026]", "cài đặt cụ thể từ Kerestecioglu et al. [@ms2026]"),
        (" .Sau đó", ". Sau đó"),
        ("tiếp theo:Độ", "tiếp theo: Độ"),
        ("$q$", "q"),
        ("$K$", "K"),

        # --- Chương 3 ---
        ("Nhãn 1 (RETRIEVE)::", "Nhãn 1 (RETRIEVE):"),
        ("Open domain", "Open-domain"),
        ("củaLoCoMo", "của LoCoMo"),
        ("num_ctx: 2048 -> 4096", "num_ctx: 2048 → 4096"),
        ("tập mẫu gộp thực đo N=1.782 hoặc N=400);", "tập mẫu gộp thực đo (N=1.782 hoặc N=400);"),
        ("z=-0,5982, p=0,5497", "z = -0,5982, p = 0,5497"),
        ("z=-0,6693, p=0,5033", "z = -0,6693, p = 0,5033"),

        # --- Chương 4 ---
        ("≤0,08% điểm phần trăm", "≤ 0,08 điểm phần trăm"),
        ("≤ 0,08% điểm phần trăm", "≤ 0,08 điểm phần trăm"),
        ("Không có đường cơ sở nào", "Không có cấu hình đối chứng cơ sở (baseline) nào"),
        ("ngưỡng sàn", "sàn"),
        ("đường cơ sở C3", "cấu hình đối chứng cơ sở C3"),
        ("single-session-preference (20,0% so với 32,0%)",
         "single-session-preference (20,0% so với 32,0% của C4)"),
        ("RETRIEVE )", "RETRIEVE)"),
        ("hạ bậc 8,32% lượt Lát cắt 1 từ 4 xuống 3 đoạn",
         "hạ số đoạn giữ lại từ 4 xuống 3 đoạn ở 8,32% lượt Lát cắt 1"),
        ("bộ tạo sinh", "mô hình tạo sinh"),

        # --- Phần 3: Kết luận ---
        ("tương tự ở C6 (29,23% ± 2,26%), nhưng giúp giảm 24,5%",
         "tương tự ở C6 (29,23% ± 2,26%), nhưng cả hai cấu hình đều giúp giảm 24,5%"),
    ]

    rule_hits = {}
    for old, new in text_rules:
        hits = 0
        for p in doc.paragraphs:
            hits += replace_in_element_safe(p._p, old, new)
        for tbl in doc.tables:
            for row in tbl.rows:
                for cell in row.cells:
                    for cp in cell.paragraphs:
                        hits += replace_in_element_safe(cp._p, old, new)
        rule_hits[old] = hits

    # Special targeted fixes that require paragraph-level context or oMath boundary inspection:

    # 1. Mục 5 Mở đầu: add period at end of "...cho bộ chấm điểm LLM Judge" if missing
    c_p1m5_dot = 0
    for p in doc.paragraphs:
        if "cho bộ chấm điểm LLM Judge" in p.text and not p.text.rstrip().endswith("LLM Judge."):
            c_p1m5_dot += replace_in_element_safe(p._p, "cho bộ chấm điểm LLM Judge", "cho bộ chấm điểm LLM Judge.")
    print(f"[SPECIAL] Mục 5 period after LLM Judge: {c_p1m5_dot}")

    # 2. Mục 1.3.3: merge accidentally split paragraph after ([MATH:max_sim])
    c_mirage_merge = 0
    for i, p in enumerate(doc.paragraphs):
        full_p = "".join(xp(p._p, ".//w:t/text() | .//m:t/text()"))
        if "The Magnitude Mirage" in full_p and "max_sim" in full_p and i + 1 < len(doc.paragraphs):
            nxt_p = doc.paragraphs[i + 1]
            if nxt_p.text.lstrip().startswith("tụt xuống gần mức ngẫu nhiên"):
                # Trim leading space on first w:t of nxt_p if p already ends with space
                if full_p.endswith(" "):
                    first_ts = xp(nxt_p._p, ".//w:t")
                    if first_ts and first_ts[0].text and first_ts[0].text.startswith(" "):
                        set_t_text(first_ts[0], first_ts[0].text.lstrip(" "))
                # Append all non-pPr children of nxt_p into p._p
                for ch in list(nxt_p._p):
                    if etree.QName(ch).localname != "pPr":
                        p._p.append(ch)
                nxt_p._p.getparent().remove(nxt_p._p)
                c_mirage_merge += 1
                break
    print(f"[SPECIAL] Mục 1.3.3 merged split paragraph after (max_sim): {c_mirage_merge}")

    # 3. Mục 1.4: K_min followed immediately by 'trong' without leading space
    c_14_kmin = 0
    idx_14 = find_heading_index(doc, "Khoảng trống nghiên cứu")
    if idx_14 is not None:
        for p in doc.paragraphs[idx_14:idx_14 + 10]:
            children = list(p._p)
            for ci, ch in enumerate(children):
                if etree.QName(ch).localname == "oMath":
                    mt = "".join(xp(ch, ".//m:t/text()"))
                    if "Kmin" in mt and ci + 1 < len(children):
                        nxt = children[ci + 1]
                        if etree.QName(nxt).localname == "r":
                            ts = xp(nxt, ".//w:t")
                            if ts and ts[0].text and ts[0].text.startswith("trong"):
                                set_t_text(ts[0], " " + ts[0].text)
                                c_14_kmin += 1
    print(f"[SPECIAL] Mục 1.4 space after K_min before 'trong': {c_14_kmin}")

    # 4. Mục 2.2.2 (P290): space before 'trong đó' and before 'lần lượt' around oMath/oMathPara
    c_222_sp = 0
    idx_222 = find_heading_index(doc, "2.2.2.")
    if idx_222 is not None:
        for p in doc.paragraphs[idx_222:idx_222 + 5]:
            children = list(p._p)
            for ci, ch in enumerate(children):
                if etree.QName(ch).localname in ("oMath", "oMathPara") and ci + 1 < len(children):
                    nxt = children[ci + 1]
                    if etree.QName(nxt).localname == "r":
                        ts = xp(nxt, ".//w:t")
                        if ts and ts[0].text and (ts[0].text.startswith("trong đó") or ts[0].text.startswith("lần lượt")):
                            set_t_text(ts[0], " " + ts[0].text)
                            c_222_sp += 1
    print(f"[SPECIAL] Mục 2.2.2 spaces after formulas: {c_222_sp}")

    # 5. Mục 2.3.1 (P300): add space/break before 'Được thúc đẩy' after MATHPARA Δs=s1-sK
    c_231_sp = 0
    idx_231 = find_heading_index(doc, "2.3.1.")
    if idx_231 is not None:
        for p in doc.paragraphs[idx_231:idx_231 + 4]:
            children = list(p._p)
            for ci, ch in enumerate(children):
                if etree.QName(ch).localname in ("oMath", "oMathPara") and ci + 1 < len(children):
                    nxt = children[ci + 1]
                    if etree.QName(nxt).localname == "r":
                        ts = xp(nxt, ".//w:t")
                        if ts and ts[0].text and ts[0].text.startswith("Được thúc đẩy"):
                            set_t_text(ts[0], " " + ts[0].text)
                            c_231_sp += 1
    print(f"[SPECIAL] Mục 2.3.1 space after Δs=s1-sK: {c_231_sp}")

    # 6. Mục 2.3.2 (P302, P303, P304): spacing around oMath
    c_232_sp = 0
    if idx_232 is not None:
        for p in doc.paragraphs[idx_232:idx_232 + 6]:
            c_232_sp += replace_in_element_safe(p._p, ")cho ", ") cho ")
            c_232_sp += replace_in_element_safe(p._p, "thấp(", "thấp (")
            children = list(p._p)
            for ci, ch in enumerate(children):
                if etree.QName(ch).localname == "oMath" and ci + 1 < len(children):
                    nxt = children[ci + 1]
                    if etree.QName(nxt).localname == "r":
                        ts = xp(nxt, ".//w:t")
                        if ts and ts[0].text and ts[0].text.startswith("rơi"):
                            set_t_text(ts[0], " " + ts[0].text)
                            c_232_sp += 1
    print(f"[SPECIAL] Mục 2.3.2 spacing fixes: {c_232_sp}")

    # 7. Table 2.1: trailing comma on "Magnitude Mirage [@mirage]," and "≤ 15" -> "≤ 15%"
    c_t21_comma = 0
    c_t21_pct = 0
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for cp in cell.paragraphs:
                    if cp.text.strip() == "Magnitude Mirage [@mirage],":
                        c_t21_comma += replace_in_element_safe(cp._p, "Magnitude Mirage [@mirage],", "Magnitude Mirage [@mirage]")
                    if cp.text.strip() == "≤ 15":
                        c_t21_pct += replace_in_element_safe(cp._p, "≤ 15", "≤ 15%")
    print(f"[SPECIAL] Table 2.1 comma={c_t21_comma}, ≤15%={c_t21_pct}")

    # 8. Also check Mục 4 (Đầu Chương 4) for "% điểm phần trăm" if separated from oMath
    c_ch4_pct = 0
    idx_ch4 = find_heading_index(doc, "4.1.")
    if idx_ch4 is not None:
        for p in doc.paragraphs[idx_ch4:idx_ch4 + 4]:
            c_ch4_pct += replace_in_element_safe(p._p, "% điểm phần trăm", " điểm phần trăm")
            # also check inside oMath for ≤0,08%
            for om in xp(p._p, ".//m:oMath"):
                for mt in xp(om, ".//m:t"):
                    if mt.text and "0,08%" in mt.text:
                        mt.text = mt.text.replace("0,08%", "0,08")
                        c_ch4_pct += 1
    print(f"[SPECIAL] Ch4 '% điểm phần trăm' fixes: {c_ch4_pct}")

    # 9. Mục 3.4: "ể đánh giá mức độ tin cậy" only when at start of paragraph (not preceded by Đ)
    c_34_de = 0
    for p in doc.paragraphs:
        if p.text.lstrip().startswith("ể đánh giá mức độ tin cậy"):
            c_34_de += replace_in_element_safe(p._p, "ể đánh giá mức độ tin cậy", "Để đánh giá mức độ tin cậy")
    print(f"[SPECIAL] Mục 3.4 'ể đánh giá' -> 'Để đánh giá': {c_34_de}")

    # 10. Mục 3.4: add missing '(' before [MATH:N=1.782] in "tập mẫu gộp thực đo [MATH:N=1.782] hoặc [MATH:N=400]);"
    c_34_paren = 0
    for p in doc.paragraphs:
        if "tập mẫu gộp thực đo " in p.text and "tập mẫu gộp thực đo (" not in p.text:
            c_34_paren += replace_in_element_safe(p._p, "tập mẫu gộp thực đo ", "tập mẫu gộp thực đo (")
    print(f"[SPECIAL] Mục 3.4 missing '(' before N=1.782: {c_34_paren}")

    # Save modified document
    doc.save(SRC)
    print(f"\n[SAVED] {SRC}")

    # =========================================================================
    # VERIFICATION REPORT
    # =========================================================================
    doc2 = Document(SRC)
    root2 = doc2.element
    after_omath = len(xp(root2, ".//m:oMath"))
    after_omathpara = len(xp(root2, ".//m:oMathPara"))
    after_drawing = len(xp(root2, ".//w:drawing"))
    print("\n================ VERIFICATION REPORT ================")
    print(f"m:oMath     : before={before_omath} -> after={after_omath} (diff={after_omath - before_omath}; expected -{omath_removed_24} from rewriting 2.4)")
    print(f"m:oMathPara : before={before_omathpara} -> after={after_omathpara}")
    print(f"w:drawing   : before={before_drawing} -> after={after_drawing}")

    # Build full searchable text (both w:t and m:t across paragraphs and tables)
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
        "el al.", "modunle", "Gatting", "Accrucy", "ngững", "Retriecal",
        "mở hồ", "remperature", "Sematic", "than dò", "vượt trộc", "bổ não",
        "cở sở", "đóng bang", "củaLoCoMo", "ể đánh giá", "0,2445khác",
        "$F_1$", "$q$", "$K$", "δ_gap", "δgap", "từ [@ms2026]",
        "[@flare, @selfrag]", "::",
    ]
    print("\n--- Forbidden Strings Check ---")
    leftovers = []
    for s in forbidden:
        # for "ể đánh giá", check specifically NOT preceded by "Đ", "đ", or "h" ("thể đánh giá")
        if s == "ể đánh giá":
            cnt = len(re.findall(r"(?<![Đđh])ể đánh giá", full_text))
        else:
            cnt = full_text.count(s)
        status = "OK (0)" if cnt == 0 else f"REMAINING ({cnt})!"
        if cnt > 0:
            leftovers.append((s, cnt))
        print(f"  {s!r:24s} -> {status}")

    print("\n--- Zero-hit Rules (check if missed due to split/formatting) ---")
    for old, hits in rule_hits.items():
        if hits == 0:
            print(f"  [0 HITS] {old!r}")


if __name__ == "__main__":
    main()
