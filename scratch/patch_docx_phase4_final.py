r"""
Script: scratch/patch_docx_phase4_final.py
Pha 4 (Chốt hạ cuối cùng trước khi xuất PDF nộp GVHD):
  1. Khắc phục 2 lỗi lệch số liệu & mô tả (Mục 4.6.2 Cat 5 85,87%; Hạn chế ý 2 C9 thay đổi 3 yếu tố)
  2. Chỉnh sửa câu văn (RQ1, viết lại toàn bộ Mục 1.4, rút gọn Kết luận còn ~0.6-0.8 trang,
     tiết chế từ ngữ cường điệu toàn bài, bổ sung câu minh bạch phạm vi nhiễu đa ngữ ở Mục 3.5 ý 2)
  3. Vá các lỗi nhỏ (subscript K_min ở 4.4.1/4.4.2/4.5 & caption & thân bài; bỏ retrieval_gating.py:evaluate();
     gỡ bold "Bảng 4.7" ở Mục 4.4.1 & quét sạch bold thừa; sửa viết hoa "Thuyết Hệ Thống...", "Xây Dựng";
     nới cột F1 ở Bảng 4.1, 4.4, 4.10 chống rớt chữ số cuối)
  4. Chuẩn hóa Mục lục cấp 2 (TOC \o "1-2") và chuyển Danh mục Hình ảnh / Bảng biểu sang Word Field tự động
     (TOC \c "Hình" và TOC \c "Bảng" kèm w:dirty="true" + SEQ \h chuẩn Word XML trên các caption).
"""

from __future__ import annotations

import os
import re
import sys
from copy import deepcopy
from typing import Any, List, Optional, Tuple

from docx import Document
from docx.oxml import OxmlElement
from lxml import etree

sys.stdout.reconfigure(encoding="utf-8")

BACKUP = r"C:\ncTLCN\draft_v2\22110366_BACKUP_BEFORE_PHASE4_FINAL.docx"
TARGET = r"C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
XML_NS = "http://www.w3.org/XML/1998/namespace"
NS = {"w": W_NS, "m": M_NS}
W = f"{{{W_NS}}}"


def xp(el, expr):
    return etree._Element.xpath(el, expr, namespaces=NS)


def set_t_text(t_el, text: str) -> None:
    t_el.text = text
    if text and (text[0].isspace() or text[-1].isspace()):
        t_el.set(f"{{{XML_NS}}}space", "preserve")
    elif f"{{{XML_NS}}}space" in t_el.attrib:
        del t_el.attrib[f"{{{XML_NS}}}space"]


def make_run(text: str, bold: bool = False, italic: bool = False, subscript: bool = False, rPr_template=None):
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
    if bold:
        rPr.append(OxmlElement("w:b"))
    if italic:
        rPr.append(OxmlElement("w:i"))
    if subscript:
        va = OxmlElement("w:vertAlign")
        va.set(W + "val", "subscript")
        rPr.append(va)
    r.append(rPr)
    t = OxmlElement("w:t")
    set_t_text(t, text)
    r.append(t)
    return r


def make_hyperlink(num: int, rPr_template=None):
    hl = OxmlElement("w:hyperlink")
    hl.set(W + "anchor", f"ref_{num}")
    hl.set(W + "history", "1")
    r = make_run(f"[{num}]", bold=False, italic=False, rPr_template=rPr_template)
    rPr = r.find(W + "rPr")
    for c in rPr.findall(W + "color"):
        rPr.remove(c)
    col = OxmlElement("w:color")
    col.set(W + "val", "000000")
    rPr.append(col)
    hl.append(r)
    return hl


def parse_rich(text: str) -> List[Tuple[str, Any]]:
    pat = re.compile(r"(_\{[^}]+\}|\[\[\d+\]\]|\*[^*]+\*)")
    parts, pos = [], 0
    for m in pat.finditer(text):
        if m.start() > pos:
            parts.append(("text", text[pos:m.start()]))
        tok = m.group(0)
        if tok.startswith("_{"):
            parts.append(("sub", tok[2:-1]))
        elif tok.startswith("[["):
            parts.append(("ref", int(tok[2:-2])))
        elif tok.startswith("*"):
            parts.append(("italic", tok[1:-1]))
        pos = m.end()
    if pos < len(text):
        parts.append(("text", text[pos:]))
    return parts


def set_para_rich(p_el, rich_text: str, rPr_fallback=None) -> None:
    fr = p_el.find(W + "r")
    rPr_tpl = deepcopy(fr.find(W + "rPr")) if (fr is not None and fr.find(W + "rPr") is not None) else deepcopy(rPr_fallback)
    pPr = p_el.find(W + "pPr")
    for ch in list(p_el):
        if ch is not pPr:
            p_el.remove(ch)
    for kind, val in parse_rich(rich_text):
        if kind == "text":
            p_el.append(make_run(val, rPr_template=rPr_tpl))
        elif kind == "sub":
            p_el.append(make_run(val, subscript=True, rPr_template=rPr_tpl))
        elif kind == "italic":
            p_el.append(make_run(val, italic=True, rPr_template=rPr_tpl))
        elif kind == "ref":
            p_el.append(make_hyperlink(val, rPr_template=rPr_tpl))


def get_text_segments(p_el):
    segments, cur = [], []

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


def replace_in_p_safe(p_el, old: str, new: str) -> int:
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
            si = ei = None
            so = eo = 0
            for idx, txt in enumerate(texts):
                nxt = cum + len(txt)
                if si is None and pos < nxt:
                    si, so = idx, pos - cum
                if si is not None and end <= nxt:
                    ei, eo = idx, end - cum
                    break
                cum = nxt
            if si is None or ei is None:
                break
            if si == ei:
                t = texts[si]
                set_t_text(seg[si], t[:so] + new + t[eo:])
            else:
                set_t_text(seg[si], texts[si][:so] + new)
                for mid in range(si + 1, ei):
                    set_t_text(seg[mid], "")
                set_t_text(seg[ei], texts[ei][eo:])
            search_from = pos + len(new)
            count += 1
    return count


def replace_with_subscript_in_p(p_el, pattern_str: str, base_txt: str, sub_txt: str) -> int:
    replaced = 0
    for r in list(p_el):
        if etree.QName(r).localname != "r":
            continue
        if xp(r, ".//w:drawing | .//w:br | .//w:tab | .//w:fldChar | .//w:instrText"):
            continue
        ts = xp(r, "./w:t")
        if len(ts) != 1:
            continue
        txt = ts[0].text or ""
        if pattern_str not in txt:
            continue
        rPr_tpl = deepcopy(r.find(W + "rPr")) if r.find(W + "rPr") is not None else None
        is_b = rPr_tpl is not None and rPr_tpl.find(W + "b") is not None
        is_i = rPr_tpl is not None and rPr_tpl.find(W + "i") is not None
        parts = txt.split(pattern_str)
        anchor = r
        new_nodes = []
        for idx, part in enumerate(parts):
            if part:
                new_nodes.append(make_run(part, bold=is_b, italic=is_i, rPr_template=rPr_tpl))
            if idx < len(parts) - 1:
                new_nodes.append(make_run(base_txt, bold=is_b, italic=is_i, rPr_template=rPr_tpl))
                new_nodes.append(make_run(sub_txt, bold=is_b, italic=is_i, subscript=True, rPr_template=rPr_tpl))
                replaced += 1
        for node in new_nodes:
            anchor.addnext(node)
            anchor = node
        r.getparent().remove(r)
    return replaced


def make_word_field_runs(instr_str: str, placeholder_text: str = "", rPr_template=None, dirty: bool = True):
    """Build standard Word XML complex field: begin -> instrText -> separate -> [placeholder] -> end."""
    runs = []
    r1 = OxmlElement("w:r")
    fc1 = OxmlElement("w:fldChar")
    fc1.set(W + "fldCharType", "begin")
    if dirty:
        fc1.set(W + "dirty", "true")
    r1.append(fc1)
    runs.append(r1)

    r2 = OxmlElement("w:r")
    it = OxmlElement("w:instrText")
    it.set(f"{{{XML_NS}}}space", "preserve")
    it.text = instr_str
    r2.append(it)
    runs.append(r2)

    r3 = OxmlElement("w:r")
    fc2 = OxmlElement("w:fldChar")
    fc2.set(W + "fldCharType", "separate")
    r3.append(fc2)
    runs.append(r3)

    if placeholder_text:
        runs.append(make_run(placeholder_text, italic=True, rPr_template=rPr_template))

    r4 = OxmlElement("w:r")
    fc3 = OxmlElement("w:fldChar")
    fc3.set(W + "fldCharType", "end")
    r4.append(fc3)
    runs.append(r4)
    return runs


def find_para(doc, substr: str, style_prefix: Optional[str] = None) -> int:
    for i, p in enumerate(doc.paragraphs):
        if style_prefix and not p.style.name.startswith(style_prefix):
            continue
        ft = "".join(xp(p._p, ".//w:t/text() | .//m:t/text()"))
        if substr in ft:
            return i
    raise ValueError(f"Paragraph not found: {substr!r}")


def set_table_widths_cm(tbl, widths_cm):
    widths_twips = [int(round(w * 567.0)) for w in widths_cm]
    tblPr = tbl._tbl.find(W + "tblPr")
    if tblPr is not None:
        for old in tblPr.findall(W + "tblW"):
            tblPr.remove(old)
        tw = OxmlElement("w:tblW")
        tw.set(W + "w", str(sum(widths_twips)))
        tw.set(W + "type", "dxa")
        tblPr.append(tw)
    old_grid = tbl._tbl.find(W + "tblGrid")
    if old_grid is not None:
        tbl._tbl.remove(old_grid)
    ng = OxmlElement("w:tblGrid")
    for w_tw in widths_twips:
        gc = OxmlElement("w:gridCol")
        gc.set(W + "w", str(w_tw))
        ng.append(gc)
    tblPr.addnext(ng)
    for row in tbl.rows:
        for ci, cell in enumerate(row.cells):
            if ci >= len(widths_twips):
                continue
            tcPr = cell._tc.find(W + "tcPr")
            if tcPr is None:
                tcPr = OxmlElement("w:tcPr")
                cell._tc.insert(0, tcPr)
            for old in tcPr.findall(W + "tcW"):
                tcPr.remove(old)
            tcW = OxmlElement("w:tcW")
            tcW.set(W + "w", str(widths_twips[ci]))
            tcW.set(W + "type", "dxa")
            tcPr.append(tcW)


def main():
    assert os.path.exists(BACKUP), f"Backup missing: {BACKUP}"
    doc = Document(BACKUP)
    ref_p = doc.paragraphs[find_para(doc, "Để hoàn thành mục tiêu")]
    ref_rPr = deepcopy(ref_p._p.find(W + "r").find(W + "rPr"))
    stats = {}

    # =========================================================================
    # ITEM 1 — KHẮC PHỤC 2 LỖI LỆCH SỐ LIỆU & MÔ TẢ
    # =========================================================================
    # 1a. Mục 4.6.2: C9 (85,33% -> 82,40%) => C9 (85,87% -> 82,40%)
    c_cat5 = 0
    for p in doc.paragraphs:
        if "Thoái hóa nhóm Adversarial" in p.text:
            for om in xp(p._p, ".//m:oMath"):
                for mt in xp(om, ".//m:t"):
                    if mt.text and "85,33%" in mt.text:
                        mt.text = mt.text.replace("85,33%", "85,87%")
                        c_cat5 += 1
            c_cat5 += replace_in_p_safe(p._p, "85,33%", "85,87%")
    stats["item1_cat5_c9_synced"] = c_cat5

    # 1b. Phần 3 Hạn chế ý 2: bốn yếu tố -> ba yếu tố
    c_c9_3 = 0
    for p in doc.paragraphs:
        c_c9_3 += replace_in_p_safe(p._p, "C9 thay đổi đồng thời bốn yếu tố so với C5", "C9 thay đổi đồng thời ba yếu tố so với C5")
    stats["item1_c9_three_factors"] = c_c9_3

    # =========================================================================
    # ITEM 2 — CHỈNH SỬA CÂU VĂN, RÚT GỌN KẾT LUẬN & CHỐT RÕ NHIỄU ĐA NGỮ
    # =========================================================================
    # 2a. RQ1 (Phần 1 Mục 3)
    i_rq1 = find_para(doc, "RQ1 – đánh đổi giữa chi phí")
    set_para_rich(
        doc.paragraphs[i_rq1]._p,
        "RQ1 – Đánh đổi giữa chi phí, độ trễ và độ chính xác: Cơ chế Retrieval Gating hai tầng kết hợp cắt ngữ cảnh hậu truy xuất có giúp giảm đáng kể lượng token và độ trễ phản hồi so với chiến lược Always-Retrieve, trong khi vẫn giữ mức suy giảm độ chính xác trong phạm vi chấp nhận được hay không?",
        ref_rPr,
    )

    # 2b. Viết lại hoàn toàn 3 gạch đầu dòng Mục 1.4 (xóa sạch cụm dịch máy, giữ đủ hyperlinks [7],[8],[9],[6],[13],[22],[21],[23])
    i_14 = find_para(doc, "Khoảng trống nghiên cứu và Định vị đề tài", style_prefix="Heading")
    set_para_rich(
        doc.paragraphs[i_14 + 2]._p,
        "Các phương pháp truy xuất thích ứng như Jiang et al. (FLARE) [[8]] và Asai et al. (Self-RAG) [[7]] đều yêu cầu tinh chỉnh tham số mô hình hoặc truy cập phân bố xác suất token (logprob) khi giải mã, trong khi Jeong et al. (Adaptive-RAG) [[9]] đòi hỏi huấn luyện riêng một bộ phân loại truy vấn. Do đó, việc thiết kế cơ chế kiểm soát truy xuất vận hành hoàn toàn trên các mô hình LLM đóng băng mà không cần huấn luyện lại vẫn là một thách thức mở.",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_14 + 3]._p,
        "Khác với Derehag et al. (SmartSearch) [[22]] (luôn truy xuất ở mọi lượt hội thoại) và Mody et al. (CraniMem) [[13]] (chỉ đặt bộ lọc nhiễu ở đường ghi), hiệu quả của việc tích hợp cổng kiểm soát hai tầng trực tiếp trên đường đọc kết hợp tín hiệu khoảng cách điểm chống ảo ảnh độ lớn điểm số của Holdcroft et al. [[6]] chưa được kiểm chứng đầy đủ trên bộ nhớ hội thoại dài hạn.",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_14 + 4]._p,
        "Trước đặc trưng phân bố điểm cosine phẳng của các mô hình Bi-encoder, câu hỏi liệu kỹ thuật cắt ngữ cảnh theo ngưỡng tích lũy khối lượng điểm số của Bonifazi et al. [[23]] có vượt trội hơn giải thuật Adaptive-k theo bước sụt giảm dốc nhất của Taguchi et al. [[21]] (khi có ràng buộc sàn K_{min} để tránh cắt quá mức trên tập ứng viên hẹp) hay không vẫn cần được đối chứng trực tiếp bằng thực nghiệm.",
        ref_rPr,
    )

    # 2c. Rút gọn Phần 3 — Mục 1 (Kết luận) còn ~0,6–0,8 trang (mỗi RQ 2-3 câu súc tích)
    i_kl = find_para(doc, "Kết luận", style_prefix="Heading")
    set_para_rich(
        doc.paragraphs[i_kl + 1]._p,
        "Tiểu luận đã thiết kế, cài đặt và đánh giá thực nghiệm kiến trúc Dual-Memory tích hợp Retrieval Gating hai tầng (V3) vận hành ở chế độ không huấn luyện lại trên tập phát triển Dev (182 câu) và hai lát cắt kiểm thử độc lập gồm Lát cắt 1 (N = 1.782) và Lát cắt 2 ngoài phân phối (N = 400), kèm bộ kiểm thử hồi quy 41/41 bài đạt. Kết quả đối chiếu bốn câu hỏi nghiên cứu được tóm lược như sau:",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_kl + 2]._p,
        "Về RQ1 (Đánh đổi chi phí và độ chính xác): Trên Lát cắt 1, C5/C6 bản Single-Pass (K_{min} = 3) giữ cực tối ưu tài nguyên trên đường biên Pareto với hiệu suất biên đạt 12,25–12,27 Acc / 100 Prompt Tok, vượt trội C1 (+6,45%, giảm 92,1% prompt tokens) và tương đương thống kê với cổng ngưỡng đơn C4 (36,94% so với 38,36%, p = 0,08443) trong khi tiết kiệm 21,4% prompt tokens. So với C2 Always Top-5, C5 chấp nhận đánh đổi có kiểm soát (-3,37%) để cắt giảm 36,6% prompt tokens nhờ tác động kết hợp của cắt đuôi Adaptive-k (67,69%) và quyết định SKIP (32,31%).",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_kl + 3]._p,
        "Về RQ2 (Giá trị Tầng 2 và tín hiệu Δs): Trên nhóm truy vấn rơi vào vùng mơ hồ và cảnh báo ảo ảnh điểm số (N = 210 trên Lát cắt 1; N = 43 trên Lát cắt 2), cơ chế hai tầng giúp C5 vượt trội có ý nghĩa thống kê so với ngưỡng đơn C4 (35,24% so với 21,43% ở Lát cắt 1; 30,23% so với 0,00% ở Lát cắt 2). Thí nghiệm đối chứng phụ đồng bộ prompt Tầng 2 sang tiếng Anh cũng giảm 27,27% phụ phí token ở Lát cắt 2 và giảm False Negative từ 8 xuống 2 ở Lát cắt 1, dù bộ phân loại vẫn giữ xu hướng thiên lệch chọn truy xuất trên benchmark sự kiện cá nhân.",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_kl + 4]._p,
        "Về RQ3 (Tổng quát hóa ngoài phân phối OOD): Chuyển nguyên bộ tham số đóng băng sang Lát cắt 2 (197.352 đoạn), lưu lượng leo thang Tầng 2 ổn định ở 10,75% (≤ 15%). C5/C6 Single-Pass đạt 29,70% ± 2,25%, tương đương thống kê với C4 (p = 0,51896) nhưng tiết kiệm 20,5% prompt tokens và dẫn đầu hiệu suất biên (4,47 Acc / 100 Prompt Tok), trong khi C1 suy giảm mạnh còn 4,26% đúng như hiện tượng suy thoái chú ý giữa ngữ cảnh dài của Liu et al. [[3]].",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_kl + 5]._p,
        "Về RQ4 (Mở rộng hậu truy xuất và kiểm chứng C9): Chuỗi thí nghiệm Dev (B1, B1.5, B2) ghi nhận kết quả âm hợp lệ của ngưỡng tích lũy khối lượng điểm số (Bonifazi et al. [[23]]) do phân bố cosine phẳng của all-MiniLM-L6-v2. Cấu hình đóng băng C9 (K_{min} = 6, N = 20) trên Lát cắt 1 đạt 41,43% ± 1,48%, san lấp khoảng cách với C2 (+1,12%, p = 0,15422) nhưng đẩy tổng token lên 547,1 (+14,8% so với C2), xác nhận hai cực đối lập C5/C6 và C9 trên đường biên Pareto.",
        ref_rPr,
    )

    # 2d. Mục 3.5 ý 2 (Nhiễu đa ngữ Tầng 2): thêm câu minh bạch phạm vi bảng chính vs mini-ablation
    i_35_2 = find_para(doc, "Biến nhiễu ngôn ngữ (Language Priming Confounder)")
    extra_note = " Cần làm rõ rằng toàn bộ các bảng kết quả chính (Bảng 4.1 và Bảng 4.4) sử dụng phiên bản prompt tiếng Việt đã đóng băng từ giai đoạn đánh giá chính thức, còn phiên bản đồng bộ tiếng Anh được triển khai dưới dạng thí nghiệm đối chứng phụ (mini-ablation) trên toàn bộ 253 lượt Tầng 2 và không cần chạy lại toàn bộ hệ thống do tỷ lệ đồng thuận quyết định vượt trên 95% và tác động dự kiến lên độ chính xác tổng chỉ khoảng 0,22%–0,25%."
    if "không cần chạy lại toàn bộ hệ thống" not in doc.paragraphs[i_35_2].text:
        doc.paragraphs[i_35_2]._p.append(make_run(extra_note, rPr_template=ref_rPr))

    # 2e. Tiết chế từ ngữ cường điệu toàn bài (trong thân bài từ Phần 1 -> hết Phần 3)
    tone_rules = [
        ("khắc phục triệt để", "khắc phục hoàn toàn"),
        ("triệt để", "hoàn toàn"),
        ("Mổ xẻ ", "Phân tích chi tiết "),
        ("mổ xẻ ", "phân tích chi tiết "),
        ("được bảo chứng", "được xác minh"),
        ("bảo chứng", "xác minh"),
        ("trung thực khoa học", "minh bạch"),
        ("sụp đổ hoàn toàn", "suy giảm mạnh"),
        ("Sự sụp đổ của", "Sự suy giảm mạnh của"),
        ("sự sụp đổ", "sự suy giảm mạnh"),
        ("áp đảo", "rõ rệt"),
        ("sống còn", "then chốt"),
    ]
    c_tone = 0
    in_main = False
    for p in doc.paragraphs:
        if p.style.name == "Heading 1" and p.text.strip() == "PHẦN 1: MỞ ĐẦU":
            in_main = True
        if p.style.name == "Heading 1" and p.text.strip() == "TÀI LIỆU THAM KHẢO":
            in_main = False
        if not in_main:
            continue
        for old, new in tone_rules:
            c_tone += replace_in_p_safe(p._p, old, new)
    stats["item2_tone_moderated"] = c_tone

    # =========================================================================
    # ITEM 3 — VÁ KÝ HIỆU, TÊN FILE, IN ĐẬM THỪA, VIẾT HOA & CỘT F1
    # =========================================================================
    # 3a. Ký hiệu K_min -> K + subscript min ở tiêu đề 4.4.1, 4.4.2, 4.5, caption bảng và thân bài
    c_kmin = 0
    for p in doc.paragraphs:
        if "K_min" in p.text:
            c_kmin += replace_with_subscript_in_p(p._p, "K_min", "K", "min")
    stats["item3_kmin_subscript"] = c_kmin

    # 3b. Phần 3 Hạn chế ý 1: bỏ retrieval_gating.py:evaluate()
    c_rg_eval = 0
    for p in doc.paragraphs:
        c_rg_eval += replace_in_p_safe(
            p._p,
            "hàm retrieval_gating.py:evaluate()",
            "hàm đánh giá định tuyến của mô-đun cổng truy xuất (chi tiết tại Phụ lục C)",
        )
    stats["item3_rg_eval_removed"] = c_rg_eval

    # 3c. Gỡ bold thừa trên "Bảng 4.7" (Mục 4.4.1) và quét lại 100% đoạn biện luận Phần 1 -> Phần 3
    c_bold_extra = 0
    in_prose = False
    caption_re = re.compile(r"^(Bảng|Hình)\s+(\d+\.\d+|PL\.[A-Z0-9]+)\.")
    for p in doc.paragraphs:
        t = p.text.strip()
        if p.style.name == "Heading 1" and t == "PHẦN 1: MỞ ĐẦU":
            in_prose = True
            continue
        if p.style.name == "Heading 1" and t == "TÀI LIỆU THAM KHẢO":
            in_prose = False
            break
        if not in_prose or p.style.name.startswith("Heading") or not t:
            continue
        if caption_re.match(t):
            continue
        keep_leading = t.startswith("- ") or t.startswith("+ ")
        passed_colon = False
        for r in xp(p._p, ".//w:r"):
            if r.getparent() is not None and etree.QName(r.getparent()).namespace == M_NS:
                continue
            rtxt = "".join(xp(r, "./w:t/text()"))
            if keep_leading and not passed_colon:
                if ":" in rtxt:
                    passed_colon = True
                continue
            rPr = r.find(W + "rPr")
            if rPr is not None:
                bs = rPr.findall(W + "b") + rPr.findall(W + "bCs")
                for b in bs:
                    rPr.remove(b)
                    c_bold_extra += 1
    stats["item3_extra_bold_cleared"] = c_bold_extra

    # 3d. Lỗi viết hoa: "Thuyết Hệ Thống Học..." & "Xây Dựng"
    c_cap2 = 0
    for p in doc.paragraphs:
        c_cap2 += replace_in_p_safe(p._p, "Thuyết Hệ Thống Học Tập Bổ sung", "thuyết Hệ thống Học tập Bổ sung")
        c_cap2 += replace_in_p_safe(p._p, "Thuyết Hệ Thống Học tập bổ sung", "thuyết Hệ thống Học tập Bổ sung")
        c_cap2 += replace_in_p_safe(p._p, "Xây Dựng", "Xây dựng")
    stats["item3_cap_fixes"] = c_cap2

    # 3e. Nới cột F1 thêm 0.30 cm (1.05 -> 1.35 cm) ở Bảng 4.1 (T9), Bảng 4.4 (T12), Bảng 4.10 (T18)
    for ti in (9, 12, 18):
        set_table_widths_cm(
            doc.tables[ti],
            [2.50, 3.10, 1.35, 1.05, 1.30, 1.10, 1.25, 1.15, 1.15, 1.55],
        )
    stats["item3_f1_col_widened"] = ["Bảng 4.1 (T9)", "Bảng 4.4 (T12)", "Bảng 4.10 (T18)"]

    # =========================================================================
    # ITEM 4 — CHUẨN HÓA MỤC LỤC (CẤP 2) & CHUYỂN DANH MỤC HÌNH/BẢNG SANG WORD FIELD
    # =========================================================================
    # 4a. TOC field -> \o "1-2" + w:dirty="true"
    c_toc_lvl = 0
    for it in xp(doc.element, "//w:instrText"):
        if it.text and "TOC" in it.text and '\\o "1-3"' in it.text:
            it.text = it.text.replace('\\o "1-3"', '\\o "1-2"')
            c_toc_lvl += 1
            # Mark preceding fldChar begin as dirty="true"
            r_el = it.getparent()
            prev = r_el.getprevious() if r_el is not None else None
            while prev is not None:
                fcs = xp(prev, "./w:fldChar[@w:fldCharType='begin']")
                if fcs:
                    fcs[0].set(W + "dirty", "true")
                    break
                prev = prev.getprevious()
    stats["item4_toc_level2_updated"] = c_toc_lvl

    # 4b. Gắn trường ẩn SEQ Hình / SEQ Bảng (\h) vào mọi caption Hình x.y. / Bảng x.y. trong thân bài
    c_seq_hinh = 0
    c_seq_bang = 0
    for i, p in enumerate(doc.paragraphs):
        if i < 200:
            continue
        t = p.text.strip()
        if re.match(r"^Hình \d+\.\d+\.", t):
            for node in make_word_field_runs(' SEQ Hình \\* ARABIC \\h ', "", dirty=False):
                p._p.append(node)
            c_seq_hinh += 1
        elif re.match(r"^Bảng (\d+\.\d+|PL\.[A-Z0-9]+)\.", t):
            for node in make_word_field_runs(' SEQ Bảng \\* ARABIC \\h ', "", dirty=False):
                p._p.append(node)
            c_seq_bang += 1
    stats["item4_seq_hinh_tagged"] = c_seq_hinh
    stats["item4_seq_bang_tagged"] = c_seq_bang

    # 4c. Thay danh sách tĩnh ở DANH MỤC HÌNH ẢNH và DANH MỤC BẢNG BIỂU bằng Word Field TOC \c "Hình" / TOC \c "Bảng"
    def replace_static_list_with_tof(heading_title: str, seq_label: str, placeholder: str) -> int:
        h_idx = find_para(doc, heading_title, style_prefix="Heading 1")
        h_el = doc.paragraphs[h_idx]._p
        removed = 0
        nxt = h_el.getnext()
        while nxt is not None:
            if etree.QName(nxt).localname == "p":
                pStyle = xp(nxt, "./w:pPr/w:pStyle/@w:val")
                if pStyle and pStyle[0] == "Heading1":
                    break
                to_del = nxt
                nxt = nxt.getnext()
                to_del.getparent().remove(to_del)
                removed += 1
            else:
                break
        tof_p = OxmlElement("w:p")
        pPr = OxmlElement("w:pPr")
        sp = OxmlElement("w:spacing")
        sp.set(W + "before", "60")
        sp.set(W + "after", "60")
        pPr.append(sp)
        tof_p.append(pPr)
        for node in make_word_field_runs(f' TOC \\c "{seq_label}" \\h \\z \\u ', placeholder, rPr_template=ref_rPr, dirty=True):
            tof_p.append(node)
        h_el.addnext(tof_p)
        return removed

    stats["item4_lof_static_removed"] = replace_static_list_with_tof(
        "DANH MỤC HÌNH ẢNH",
        "Hình",
        "[Nhấn Ctrl+A → F9 trong Word để tự động cập nhật Danh mục hình ảnh có số trang]",
    )
    stats["item4_lot_static_removed"] = replace_static_list_with_tof(
        "DANH MỤC BẢNG BIỂU",
        "Bảng",
        "[Nhấn Ctrl+A → F9 trong Word để tự động cập nhật Danh mục bảng biểu có số trang]",
    )

    # Save
    doc.save(TARGET)

    # Verify reopen
    doc2 = Document(TARGET)
    root2 = doc2.element
    n_bms = len([n for n in xp(root2, "//w:bookmarkStart/@w:name") if n.startswith("ref_")])
    n_hls = len([a for a in xp(root2, "//w:hyperlink/@w:anchor") if a.startswith("ref_")])
    n_draw = len(xp(root2, ".//w:drawing"))
    n_omath = len(xp(root2, ".//m:oMath"))
    all_txt = "\n".join("".join(xp(p._p, ".//w:t/text() | .//m:t/text()")) for p in doc2.paragraphs)

    print(f"[SAVED] {TARGET} ({os.path.getsize(TARGET):,} bytes)")
    print(f"[VERIFY] Valid docx reopened! paragraphs={len(doc2.paragraphs)}, tables={len(doc2.tables)}, oMath={n_omath}, drawings={n_draw}, bookmarks={n_bms}/27, hyperlinks={n_hls}")
    for k, v in stats.items():
        print(f"  {k:30s}: {v}")
    print("\n--- Zero-Leftover Sanity Checks ---")
    for s in ["85,33% → 82,40%", "bốn yếu tố so với C5", "không tầm thường", "giai đoạn viết", "retrieval_gating.py:evaluate()", "Thuyết Hệ Thống", "Xây Dựng", "K_min"]:
        print(f"  {s!r:34s} -> para={all_txt.count(s)}")


if __name__ == "__main__":
    main()
