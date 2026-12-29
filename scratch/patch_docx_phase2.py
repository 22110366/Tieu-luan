"""
Script: scratch/patch_docx_phase2.py
Pha 2: Cập nhật số liệu Single-Pass mới (Pha 1) và sửa toàn bộ 8 hạng mục chuyên môn,
cấu trúc, diễn đạt bị GVHD góp ý trực tiếp (in-place) trên file Word chính thức:
  draft_v2/22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx

Quy tắc an toàn:
- Đọc từ bản backup 22110366_BACKUP_BEFORE_PHASE2_GVHD_FIX.docx để đảm bảo tái lập 100%.
- Bảo toàn tuyệt đối bìa, header/footer, style, đánh số, hình ảnh (5 drawings), bookmark/hyperlink [1..27].
- KHÔNG bật bold=True tùy tiện trong thân đoạn biện luận.
- Dùng chỉ số dưới thật (subscript) cho K_min, s_1, s_K, L_2, τ_low, τ_high, δ_margin.
"""

from __future__ import annotations

import os
import re
import sys
from copy import deepcopy
from typing import Any, List, Optional, Tuple

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from lxml import etree

sys.stdout.reconfigure(encoding="utf-8")

BACKUP = r"C:\ncTLCN\draft_v2\22110366_BACKUP_BEFORE_PHASE2_GVHD_FIX.docx"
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


def make_run(
    text: str,
    bold: bool = False,
    italic: bool = False,
    subscript: bool = False,
    rPr_template=None,
    size_half_pt: Optional[str] = None,
):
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
    if size_half_pt is not None:
        for tag in ("sz", "szCs"):
            for old_el in rPr.findall(W + tag):
                rPr.remove(old_el)
            s = OxmlElement(f"w:{tag}")
            s.set(W + "val", size_half_pt)
            rPr.append(s)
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
    # Keep black color, no underline
    rPr = r.find(W + "rPr")
    for c in rPr.findall(W + "color"):
        rPr.remove(c)
    col = OxmlElement("w:color")
    col.set(W + "val", "000000")
    rPr.append(col)
    hl.append(r)
    return hl


def parse_rich_tokens(text: str) -> List[Tuple[str, Any]]:
    """
    Parse lightweight markup for clean scientific prose:
      - `_{sub}` -> subscript run
      - `[[N]]` -> internal IEEE hyperlink [N] -> ref_N
      - `*italic*` -> italic run (NEVER bold in body prose!)
    """
    token_pat = re.compile(r"(_\{[^}]+\}|\[\[\d+\]\]|\*[^*]+\*)")
    parts = []
    pos = 0
    for m in token_pat.finditer(text):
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
    """Replace content of paragraph p_el cleanly with rich tokens (no bold, preserves pPr and font)."""
    first_r = p_el.find(W + "r")
    rPr_tpl = (
        deepcopy(first_r.find(W + "rPr"))
        if (first_r is not None and first_r.find(W + "rPr") is not None)
        else deepcopy(rPr_fallback)
    )
    pPr = p_el.find(W + "pPr")
    for ch in list(p_el):
        if ch is not pPr:
            p_el.remove(ch)
    for kind, val in parse_rich_tokens(rich_text):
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


def set_cell_text(cell, new_text: str, bold: bool = False) -> None:
    p_el = cell.paragraphs[0]._p
    first_r = p_el.find(W + "r")
    rPr_tpl = deepcopy(first_r.find(W + "rPr")) if (first_r is not None and first_r.find(W + "rPr") is not None) else None
    pPr = p_el.find(W + "pPr")
    for ch in list(p_el):
        if ch is not pPr:
            p_el.remove(ch)
    for kind, val in parse_rich_tokens(new_text):
        if kind == "text":
            p_el.append(make_run(val, bold=bold, rPr_template=rPr_tpl))
        elif kind == "sub":
            p_el.append(make_run(val, bold=bold, subscript=True, rPr_template=rPr_tpl))
        elif kind == "italic":
            p_el.append(make_run(val, bold=bold, italic=True, rPr_template=rPr_tpl))
        elif kind == "ref":
            p_el.append(make_hyperlink(val, rPr_template=rPr_tpl))
    for extra in cell.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)


def build_academic_table(headers: List[str], rows_data: List[List[str]], col_widths_twips: List[int]) -> Any:
    """Create a clean white-background academic table matching HCMUTE style (Times New Roman 10pt, 0.5pt black borders)."""
    tbl = OxmlElement("w:tbl")
    tblPr = OxmlElement("w:tblPr")
    tblW = OxmlElement("w:tblW")
    tblW.set(W + "w", str(sum(col_widths_twips)))
    tblW.set(W + "type", "dxa")
    tblPr.append(tblW)
    jc = OxmlElement("w:jc")
    jc.set(W + "val", "center")
    tblPr.append(jc)
    borders = OxmlElement("w:tblBorders")
    for bname in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = OxmlElement(f"w:{bname}")
        b.set(W + "val", "single")
        b.set(W + "sz", "4")
        b.set(W + "space", "0")
        b.set(W + "color", "000000")
        borders.append(b)
    tblPr.append(borders)
    cellMar = OxmlElement("w:tblCellMar")
    for side, val in (("top", "60"), ("bottom", "60"), ("left", "80"), ("right", "80")):
        m = OxmlElement(f"w:{side}")
        m.set(W + "w", val)
        m.set(W + "type", "dxa")
        cellMar.append(m)
    tblPr.append(cellMar)
    tbl.append(tblPr)

    tblGrid = OxmlElement("w:tblGrid")
    for w in col_widths_twips:
        gc = OxmlElement("w:gridCol")
        gc.set(W + "w", str(w))
        tblGrid.append(gc)
    tbl.append(tblGrid)

    def add_row(vals: List[str], is_header: bool = False):
        tr = OxmlElement("w:tr")
        trPr = OxmlElement("w:trPr")
        trPr.append(OxmlElement("w:cantSplit"))
        if is_header:
            trPr.append(OxmlElement("w:tblHeader"))
        tr.append(trPr)
        for ci, txt in enumerate(vals):
            tc = OxmlElement("w:tc")
            tcPr = OxmlElement("w:tcPr")
            tcW = OxmlElement("w:tcW")
            tcW.set(W + "w", str(col_widths_twips[ci]))
            tcW.set(W + "type", "dxa")
            tcPr.append(tcW)
            shd = OxmlElement("w:shd")
            shd.set(W + "val", "clear")
            shd.set(W + "color", "auto")
            shd.set(W + "fill", "FFFFFF")
            tcPr.append(shd)
            vAlign = OxmlElement("w:vAlign")
            vAlign.set(W + "val", "center")
            tcPr.append(vAlign)
            tc.append(tcPr)

            p = OxmlElement("w:p")
            pPr = OxmlElement("w:pPr")
            pjc = OxmlElement("w:jc")
            pjc.set(W + "val", "center" if (is_header or ci in (0, 3, 4)) else "left")
            pPr.append(pjc)
            sp = OxmlElement("w:spacing")
            sp.set(W + "before", "20")
            sp.set(W + "after", "20")
            sp.set(W + "line", "240")
            sp.set(W + "lineRule", "auto")
            pPr.append(sp)
            p.append(pPr)
            for kind, val in parse_rich_tokens(txt):
                if kind == "text":
                    p.append(make_run(val, bold=is_header, size_half_pt="20"))
                elif kind == "sub":
                    p.append(make_run(val, bold=is_header, subscript=True, size_half_pt="20"))
                elif kind == "italic":
                    p.append(make_run(val, bold=is_header, italic=True, size_half_pt="20"))
                elif kind == "ref":
                    p.append(make_hyperlink(val))
            tc.append(p)
            tr.append(tc)
        tbl.append(tr)

    add_row(headers, is_header=True)
    for row in rows_data:
        add_row(row, is_header=False)
    return tbl


def find_para(doc, substr: str, style_prefix: Optional[str] = None) -> int:
    for i, p in enumerate(doc.paragraphs):
        if style_prefix and not p.style.name.startswith(style_prefix):
            continue
        ft = "".join(xp(p._p, ".//w:t/text() | .//m:t/text()"))
        if substr in ft:
            return i
    raise ValueError(f"Paragraph not found: {substr!r} (style={style_prefix})")


def main():
    assert os.path.exists(BACKUP), f"Backup missing: {BACKUP}"
    doc = Document(BACKUP)

    # Grab standard body rPr template from a clean Normal paragraph
    ref_p = doc.paragraphs[find_para(doc, "Để hoàn thành mục tiêu")]
    ref_rPr = deepcopy(ref_p._p.find(W + "r").find(W + "rPr"))
    ref_normal_pPr = deepcopy(ref_p._p.find(W + "pPr"))

    # =========================================================================
    # ITEM 8a: MỞ ĐẦU — RQ3, RQ4 (P215, P216) & ĐÓNG GÓP CHÍNH Ý 1 (P227, P225)
    # =========================================================================
    i_rq3 = find_para(doc, "RQ3 – khả năng tổng quát hóa")
    set_para_rich(
        doc.paragraphs[i_rq3]._p,
        "RQ3 – Khả năng tổng quát hóa ngoài phân phối: Bộ tham số (τ_{low}, τ_{high}, δ_{margin}, K_{min}) sau khi hiệu chuẩn và đóng băng trên tập Dev có duy trì được lưu lượng leo thang lên Tầng 2 dưới trần thiết kế (≤ 15%) và bảo toàn lợi thế hiệu suất khi chuyển sang bộ dữ liệu kiểm thử khác biệt hoàn toàn về cấu trúc mà không cần tinh chỉnh lại hay không?",
        ref_rPr,
    )
    i_rq4 = find_para(doc, "RQ4 – khả năng đóng khoảng cách")
    set_para_rich(
        doc.paragraphs[i_rq4]._p,
        "RQ4 – Khả năng thu hẹp khoảng cách độ chính xác ở khâu hậu truy xuất: Việc mở rộng độ sâu tập ứng viên (N), nâng sàn số đoạn trích giữ lại tối thiểu (K_{min}), hoặc thay cơ chế cắt bằng ngưỡng tích lũy khối lượng điểm số có thể thu hẹp khoảng cách độ chính xác so với Always-Retrieve Top-5 mà vẫn duy trì được lợi thế tiết kiệm token cốt lõi hay không?",
        ref_rPr,
    )

    # Mục 5 Mở đầu: cập nhật 41/41 tests và viết lại Đóng góp ý 1 bỏ lặp từ "và"
    i_m5_intro = find_para(doc, "39/39 bài kiểm thử đạt")
    replace_in_p_safe(doc.paragraphs[i_m5_intro]._p, "39/39 bài kiểm thử đạt", "41/41 bài kiểm thử đạt")

    i_dg1 = find_para(doc, "Hiện thực hóa kiến trúc Dual Memory Retrieval Gating V3")
    set_para_rich(
        doc.paragraphs[i_dg1]._p,
        "Hiện thực hóa kiến trúc Dual-Memory tích hợp Retrieval Gating V3 vận hành hoàn toàn không cần tinh chỉnh mô hình, kết hợp cơ chế thăm dò song tín hiệu (s_{1}, Δs) ở Tầng 1 (0 token LLM), trọng tài TA-ARE ở Tầng 2 cùng bước cắt ngữ cảnh hậu truy xuất Adaptive-k một lượt (Single-Pass).",
        ref_rPr,
    )

    # Bỏ nhắc C7-Jev ở Mở đầu Mục 4 (P222) và Mục 6 (P238)
    i_m4_c7 = find_para(doc, "Thứ ba là cấu hình C7-Jev")
    set_para_rich(
        doc.paragraphs[i_m4_c7]._p,
        "Thứ ba, các cơ chế mở rộng đòi hỏi tái cấu trúc kho lưu trữ sang đồ thị đa quan hệ hoặc phụ thuộc dịch vụ phân loại độc quyền bên thứ ba được đặt ngoài phạm vi tiểu luận và bảo lưu cho hướng phát triển ở giai đoạn Khóa luận Tốt nghiệp.",
        ref_rPr,
    )
    i_m6_ch3 = find_para(doc, "và quyết định dừng C7-Jev")
    replace_in_p_safe(doc.paragraphs[i_m6_ch3]._p, " và quyết định dừng C7-Jev", "")

    # =========================================================================
    # ITEM 8b: CHƯƠNG 1 — CUỐI MỤC 1.2 (P258) CHUYỂN SANG VĂN PHONG KHOA HỌC
    # =========================================================================
    i_ch1_12_end = find_para(doc, "Từ bốn nghiên cứu trên bài tiểu luận rút ra hai định hướng thiết kế")
    set_para_rich(
        doc.paragraphs[i_ch1_12_end]._p,
        "Tổng hợp bốn công trình trên cho thấy hai định hướng thiết kế trực tiếp cho tiểu luận. Thứ nhất, tầng Semantic Store cần được giới hạn ở cơ chế tóm tắt định kỳ theo lô đơn giản nhằm tránh hiện tượng suy giảm độ chính xác hỏi đáp do nén gộp quá mức như cảnh báo của Kerestecioglu et al. [[12]]. Thứ hai, khoảng trống trọng tâm cần giải quyết là xây dựng cơ chế kiểm soát truy xuất chủ động ở chiều đọc (Read-Path) vận hành hoàn toàn ở chế độ không huấn luyện lại (training-free).",
        ref_rPr,
    )

    # =========================================================================
    # ITEM 8c: CHƯƠNG 2 — MỤC 2.3.3 (P329..P333) VIẾT LẠI SÁNG NGHĨA, MẠCH LẠC
    # =========================================================================
    i_233 = find_para(doc, "2.3.3. Bước B3:", style_prefix="Heading")
    set_para_rich(
        doc.paragraphs[i_233 + 1]._p,
        "Bước B3 chỉ được kích hoạt cho các truy vấn được chuyển lên từ Bước B2, bao gồm hai trường hợp: truy vấn rơi vào miền mơ hồ (τ_{low} < s_{1} < τ_{high}) hoặc truy vấn có điểm tương đồng cao nhưng bị cảnh báo ảo ảnh độ lớn điểm số do khoảng cách điểm quá hẹp (s_{1} ≥ τ_{high} và Δs < δ_{margin}). Trọng tài Tầng 2 (TA-ARE) sử dụng một mô hình LLM đóng băng (temperature = 0,0, max_tokens = 3) kết hợp nhắc lệnh bốn ví dụ cân bằng (4-shot ICL). Trong đối thoại tương tác thực tế, cơ chế có thể mở rộng thêm nhánh yêu cầu làm rõ (CLARIFY); tuy nhiên, đối với giao thức đánh giá ngoại tuyến trên benchmark tĩnh (Phụ lục A.1), bộ phân loại TA-ARE được thu gọn trực tiếp thành hai nhãn nhị phân:",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_233 + 2]._p,
        "Nhãn [YES] (RETRIEVE): Truy vấn phụ thuộc vào các sự kiện cá nhân, sở thích hoặc thông tin đã xuất hiện trong các phiên hội thoại trước, đòi hỏi phải truy xuất bộ nhớ dài hạn trước khi chuyển sang Bước B4.",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_233 + 3]._p,
        "Nhãn [NO] (SKIP): Truy vấn mang tính kiến thức phổ thông hoặc phản hồi nối tiếp ngữ cảnh tức thời, có thể trả lời trực tiếp bằng tri thức tham số của mô hình mà không cần truy cập bộ nhớ dài hạn.",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_233 + 4]._p,
        "Xử lý nhánh làm rõ (CLARIFY) trong đánh giá ngoại tuyến: Do các bộ benchmark chuẩn không hỗ trợ lượt hỏi lại người dùng, mọi truy vấn thiếu quy chiếu hoặc còn mơ hồ đều được quy về nhánh [YES] (RETRIEVE) nhằm ưu tiên bảo toàn độ phủ bằng chứng và hạn chế sai sót bỏ sót truy xuất (False Negative).",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_233 + 5]._p,
        "Tuân theo giao thức thăm dò không tài liệu (No-Document Probe), ngữ cảnh gửi cho trọng tài TA-ARE chỉ gồm truy vấn q và tóm tắt chủ đề gần nhất (nếu có), tuyệt đối không đính kèm K đoạn văn bản ứng viên từ Bước B1. Cách thiết kế này vừa khống chế chi phí token phát sinh ở Tầng 2, vừa ngăn ngừa nguy cơ trọng tài bị đánh lạc hướng bởi các đoạn văn bản trùng khớp từ vựng bề mặt nhưng sai lệch ngữ nghĩa.",
        ref_rPr,
    )

    # =========================================================================
    # ITEM 5 & 6: CHƯƠNG 3 — MỤC 3.2 (XÓA C7-JEV, BỎ ĐƯỜNG DẪN FILE/SỐ DÒNG)
    # =========================================================================
    i_32 = find_para(doc, "3.2. Ma trận cấu hình đối chứng", style_prefix="Heading")
    set_para_rich(doc.paragraphs[i_32]._p, "3.2. Ma trận cấu hình đối chứng thực nghiệm", ref_rPr)
    # Also update TOC entry if cached text exists
    for p in doc.paragraphs[:170]:
        replace_in_p_safe(p._p, "3.2. Ma trận cấu hình đối chứng và Quyết định dừng C7-Jev", "3.2. Ma trận cấu hình đối chứng thực nghiệm")

    i_32_c3 = find_para(doc, "Thực chất của cơ chế đối chứng cơ sở C3")
    set_para_rich(
        doc.paragraphs[i_32_c3]._p,
        "Thực chất của cấu hình đối chứng cơ sở C3 (SmartSearch baseline): Cấu hình C3 kế thừa nguyên lý lọc theo ngưỡng tương đối (relative-threshold filtering) của Derehag et al. [[22]], nhưng dùng chung một mô hình Bi-encoder nhằm cô lập biến số điều phối truy xuất. Trong mô-đun tác tử (chi tiết vị trí cài đặt liệt kê tại Phụ lục C), các ứng viên thỏa điều kiện s_{i} ≥ α · s_{1} được giữ lại, với hệ số ngưỡng tương đối α = 0,85 trên Lát cắt 1 và α = 0,80 trên Lát cắt 2.",
        ref_rPr,
    )
    i_32_c9 = find_para(doc, "Tính trọn gói (bundled evaluation) của cấu hình C9")
    set_para_rich(
        doc.paragraphs[i_32_c9]._p,
        "Tính trọn gói (bundled evaluation) của cấu hình C9: Cấu hình C9 khác C5 (bản Single-Pass) đồng thời ở ba yếu tố gồm độ sâu tập ứng viên (N: 5 → 20), sàn số đoạn giữ lại tối thiểu (K_{min}: 3 → 6) và cửa sổ ngữ cảnh (num_ctx: 2048 → 4096). Vì vậy, C9 được dùng để kiểm chứng trọn gói một lần duy nhất cấu hình đã đóng băng từ thí nghiệm B1.5 trên tập Dev, không phải thí nghiệm cắt bỏ đơn biến.",
        ref_rPr,
    )
    # Delete P368 (đoạn "dừng triển khai cấu hình C7-Jev")
    i_32_c7 = find_para(doc, "Ngoài các cấu hình đối chứng chính thức, đề tài quyết định dừng triển khai cấu hình C7-Jev")
    doc.paragraphs[i_32_c7]._p.getparent().remove(doc.paragraphs[i_32_c7]._p)

    # =========================================================================
    # ITEM 2, 3, 6: CHƯƠNG 3 — MỤC 3.5 (BỎ ĐƯỜNG DẪN FILE, FIX Ý 2 & Ý 5)
    # =========================================================================
    i_35_1 = find_para(doc, "Chống ô nhiễm kho vector khi đánh giá")
    set_para_rich(
        doc.paragraphs[i_35_1]._p,
        "Chống ô nhiễm kho vector khi đánh giá (eval_mode = True): Trong giai đoạn chạy thử ban đầu, thao tác xử lý lượt hỏi đáp vô tình ghi ngược dữ liệu đánh giá vào ChromaDB. Sự cố đã được khắc phục triệt để bằng cơ chế chỉ đọc (eval_mode = True) và xác nhận qua bài kiểm thử cách ly chuyên biệt (Phụ lục C) với kết quả Δ = 0 bản ghi ghi thêm.",
        ref_rPr,
    )

    # Item 3: Mục 3.5 ý 2 (Nhiễu đa ngữ Tầng 2 + kết quả mini-ablation 253 turns)
    i_35_2 = find_para(doc, "Biến nhiễu ngôn ngữ (Language Priming Confounder)")
    set_para_rich(
        doc.paragraphs[i_35_2]._p,
        "Biến nhiễu ngôn ngữ (Language Priming Confounder) và khắc phục nhiễu đa ngữ tại Tầng 2: Việc chuẩn hóa toàn bộ ngữ cảnh đầu vào của mô hình tạo sinh sang tiếng Anh đã kéo tỷ lệ lẫn tiếng Việt từ mức 60,0%–75,5% xuống 0,0%. Đối với nhiễu đa ngữ tồn dư ở Trọng tài Tầng 2 (khi chỉ dẫn và bốn ví dụ mẫu trong hàm build_ta_are_prompt() ban đầu viết bằng tiếng Việt cho câu hỏi tiếng Anh), tiểu luận đã triển khai cơ chế đồng bộ ngôn ngữ bằng tham số prompt_lang (hỗ trợ hai chế độ tiếng Anh và tiếng Việt, kèm bài kiểm thử đơn vị xác nhận) và tiến hành thực nghiệm đối chứng (mini-ablation) trên toàn bộ 253 lượt đi vào Tầng 2 của hai lát cắt (210 lượt Lát cắt 1 và 43 lượt Lát cắt 2, gọi trực tiếp 100% qua Google Direct API với gemini-3.5-flash-lite, temperature = 0,0). Kết quả ghi nhận ba điểm chính: (a) mức đồng thuận quyết định giữa bản tiếng Việt và tiếng Anh đạt 95,24% (200/210) ở Lát cắt 1 và 95,35% (41/43) ở Lát cắt 2; (b) đồng bộ sang tiếng Anh giúp cắt giảm 27,27% phụ phí token trọng tài trên Lát cắt 2 (từ 472,58 xuống còn 343,72 tokens/lượt, và từ 345,20 xuống 341,22 tokens/lượt trên Lát cắt 1) đồng thời kéo số ca bỏ sót truy xuất (False Negative) ở Lát cắt 1 từ 8 xuống còn 2 ca (tác động dự kiến +0,22% ở Lát cắt 1 và +0,25% ở Lát cắt 2); và (c) phân tích trung thực cho thấy tỷ lệ chọn nhãn [YES] ở bản tiếng Anh vẫn rất cao (99,05% trên Lát cắt 1 và 97,67% trên Lát cắt 2), chứng tỏ thiên lệch ưu tiên truy xuất bắt nguồn chủ yếu từ đặc tính bảo thủ của bộ phân loại LLM trên benchmark nặng sự kiện cá nhân chứ không chỉ do nhiễu ngôn ngữ.",
        ref_rPr,
    )

    # Item 2: Mục 3.5 ý 5 (Lỗi Double-Truncation -> ĐÃ KHẮC PHỤC TRIỆT ĐỂ, 41/41 tests PASS)
    i_35_5 = find_para(doc, "Lỗi Double-Truncation trong mã nguồn lõi")
    set_para_rich(
        doc.paragraphs[i_35_5]._p,
        "Phát hiện và khắc phục triệt để lỗi cắt hai lượt (Double-Truncation): Trong quá trình kiểm toán mã nguồn lõi, đề tài phát hiện hàm truncate_adaptive_k bị gọi lặp hai lần liên tiếp giữa mô-đun cổng truy xuất và mô-đun tác tử (chi tiết dòng lệnh tại Phụ lục C), làm hạ số đoạn giữ lại từ 4 xuống 3 đoạn ở 130/1.562 lượt truy xuất (8,32%) trên Lát cắt 1 và 43/303 lượt (14,19%) trên Lát cắt 2, khiến C5 và C6 bị ép thành cố định 3 đoạn (Fixed Top-3). Thay vì giữ nguyên lỗi này, tiểu luận đã khắc phục dứt điểm về cơ chế cắt một lượt duy nhất (Single-Pass), bổ sung kiểm thử hồi quy xác nhận mô hình trả về đúng k = 4 khi bước sụt giảm điểm lớn nhất nằm sau ứng viên thứ tư (nâng tổng bộ kiểm thử lên 41/41 bài kiểm thử đạt), và chạy lại toàn bộ các lượt bị ảnh hưởng trên cả hai lát cắt. Toàn bộ số liệu chính thức của C5 và C6 trong Bảng 4.1 và Bảng 4.4 phản ánh kết quả trên bản Single-Pass đã sửa lỗi; so với bản Double-Truncation cũ (được lưu trữ tách biệt để đối chiếu), bản Single-Pass cải thiện nhẹ độ chính xác trực tiếp +0,39 điểm phần trăm ở C5 (36,59% → 36,98%) và +0,34 điểm phần trăm ở C6 (36,70% → 37,04%) trên Lát cắt 1, cũng như +0,75 điểm phần trăm ở C5 (29,00% → 29,75%) và +0,50 điểm phần trăm ở C6 (29,25% → 29,75%) trên Lát cắt 2.",
        ref_rPr,
    )

    # =========================================================================
    # ITEM 1 & 8d: CHƯƠNG 4 — CẬP NHẬT SINGLE-PASS TOÀN BỘ BẢNG & BIỆN GIẢI
    # =========================================================================

    # 4.1.1 prose (P402..P406)
    i_411_1 = find_para(doc, "Bảng 4.1 và Bảng 4.2 tổng hợp kết quả đánh giá chính thức")
    set_para_rich(
        doc.paragraphs[i_411_1]._p,
        "Bảng 4.1 và Bảng 4.2 tổng hợp kết quả đánh giá chính thức của sáu cấu hình C1–C6 trên toàn bộ 1.782 câu hỏi thuộc Lát cắt 1 (gồm 1.682 câu LoCoMo và 100 câu LongMemEval), trong đó C5 và C6 sử dụng bản Adaptive-k cắt một lượt (Single-Pass) đã khắc phục lỗi cắt hai lượt, chấm bằng bộ giám khảo LLM Judge đạt độ đồng thuận thẩm định thủ công 19/20 (95,0%). Lưu ý rằng trong bảng tổng hợp, cấu hình C3 dùng cơ chế lọc ngưỡng tương đối (α = 0,85), còn cột số đoạn trung bình của C1 ký hiệu — (N/A) vì mô hình nạp trực tiếp lịch sử hội thoại theo trần ngân sách thay vì truy xuất đoạn rời.",
        ref_rPr,
    )

    i_411_2 = find_para(doc, "So với cấu hình nạp toàn bộ ngữ cảnh (C1 — Full-Context)")
    set_para_rich(
        doc.paragraphs[i_411_2]._p,
        "So với cấu hình nạp toàn bộ ngữ cảnh (C1 — Full-Context), C5 vượt trội rõ rệt trên cả ba phương diện độ chính xác, chi phí token và độ trễ. Cụ thể, C5 đạt Bootstrap QA Accuracy 36,94% ± 1,63% [33,94%, 40,24%] (tỷ lệ mẫu thực đo 36,98% = 659/1.782) so với 30,51% ± 0,96% của C1 (ΔAcc = +6,45% trên tập mẫu ghép cặp, b = 276, c = 161, p < 0,001). Đồng thời, C5 cắt giảm 92,1% lượng prompt tokens (301,8 so với 3.836,2 tokens; tính gộp 40,7 gating tokens thành 342,4 tokens vẫn giảm 91,1%) và rút ngắn 43,8% độ trễ trung bình mỗi lượt (2.772,7 ms so với 4.932,3 ms).",
        ref_rPr,
    )

    i_411_3 = find_para(doc, "Khi đặt cạnh các cấu hình đối chứng cơ sở (baseline) có truy xuất")
    set_para_rich(
        doc.paragraphs[i_411_3]._p,
        "Khi đối chiếu với các cấu hình đối chứng cơ sở có truy xuất (C2, C3, C4), bản C5/C6 Single-Pass thể hiện rõ đặc trưng đánh đổi có kiểm soát giữa độ chính xác và chi phí tài nguyên. Trên tập mẫu ghép cặp, C5 vẫn thấp hơn có ý nghĩa thống kê so với C2 (-3,37%, p = 0,00001) và C3 (-1,80%, p = 0,01920), nhưng đã thu hẹp khoảng cách với cổng ngưỡng đơn C4 xuống còn -1,35% (b = 77, c = 101, Exact McNemar p = 0,08443 ≥ 0,05 — tương đương về mặt thống kê; kết quả tương tự ở C6 so với C4 là -1,29%, p = 0,10363 ≥ 0,05). C5 và C6 gần như trùng khớp nhau (+0,06%, p = 1,00000). Đổi lại, C5/C6 cắt giảm 36,6% lượng prompt tokens so với C2 (-28,1% tổng tokens), 20,2% so với C3 (-9,5% tổng tokens) và 21,4% so với C4 (-10,8% tổng tokens). Về phân phối số đoạn thực tế sau khi sửa Single-Pass, trên 1.562 lượt truy xuất của Lát cắt 1, hệ thống giữ k = 3 ở 1.432 lượt và mở rộng lên k = 4 ở 130 lượt (8,32%; trung bình toàn tập đạt 2,70 đoạn). Lưu ý về mặt toán học: với tập ứng viên N = 5, thuật toán Steepest Drop Gap chỉ xét bốn khoảng cách kề nhau nên vị trí cắt tự nhiên k* thuộc tập {1, 2, 3, 4}; kết hợp với sàn K_{min} = 3, số đoạn giữ lại hợp lệ chỉ nằm trong tập {3, 4} (không sinh k = 5).",
        ref_rPr,
    )

    i_411_4 = find_para(doc, "Xét vị thế trên đường biên Pareto (Hình 4.1)")
    set_para_rich(
        doc.paragraphs[i_411_4]._p,
        "Xét vị thế trên đường biên Pareto (Hình 4.1), C1 bị cả năm cấu hình còn lại chiếm ưu thế, còn C4 (38,36%, 383,8 tokens) bị C3 (38,79%, 378,2 tokens) chiếm ưu thế hoàn toàn. Không có cấu hình đối chứng cơ sở nào vừa đạt độ chính xác cao hơn vừa tiêu thụ ít token hơn C5/C6. Nhờ đó, C5/C6 giữ vững cực tối ưu tài nguyên (Resource Optimizer) trên đường biên Pareto với hiệu suất biên Acc / 100 Prompt Tok đạt 12,25–12,27 (tương ứng 10,80–10,82 trên tổng tokens), cao nhất toàn hệ thống.",
        ref_rPr,
    )

    i_411_5 = find_para(doc, "Tuy nhiên, để diễn giải trung thực nguồn gốc mức tiết kiệm tài nguyên")
    set_para_rich(
        doc.paragraphs[i_411_5]._p,
        "Để diễn giải minh bạch nguồn gốc mức tiết kiệm tài nguyên, cần bóc tách đóng góp giữa hành động bỏ qua (SKIP) của cổng truy xuất và bước cắt đuôi hậu truy xuất Adaptive-k. Thực tế, C5 có tỷ lệ truy xuất cao hơn C4 (87,65% so với 77,72% trên Lát cắt 1; 75,75% so với 65,25% trên Lát cắt 2). Khi đối chiếu C5 Single-Pass với C2 trên Lát cắt 1 (tiết kiệm trung bình 174,65 prompt tokens/câu, tương đương 36,66%), có 67,69% lượng prompt tokens tiết kiệm (118,21 tokens) đến từ bước cắt đuôi Adaptive-k (k ∈ {3, 4}), còn hành động SKIP của cổng truy xuất đóng góp 32,31% (56,43 tokens); trên Lát cắt 2 (tiết kiệm 552,18 prompt tokens/câu, tương đương 45,32%), tỷ trọng tương ứng là 53,58% từ cắt đuôi và 46,42% từ SKIP. Do chưa triển khai cấu hình tách biến C4 + Adaptive-k (K_{min} = 3), mức tiết kiệm ở C5 được ghi nhận là hiệu ứng cộng hưởng của cả hai cơ chế.",
        ref_rPr,
    )

    # Ghi chú dưới Bảng 4.1 (Item 8d & 6)
    i_b41_note = find_para(doc, "(Ghi chú: Giá trị Acc / 100 Tok tính trên tỷ lệ mẫu thực đo")
    set_para_rich(
        doc.paragraphs[i_b41_note]._p,
        "(Ghi chú: Giá trị Acc / 100 Tok được tính trên tỷ lệ mẫu thực đo của Lát cắt 1: C1 đạt 30,53%, C2 đạt 40,35%, C3 đạt 38,78%, C4 đạt 38,33%, C5 (Single-Pass) đạt 36,98% và C6 (Single-Pass) đạt 37,04%. Cấu hình C1 không dùng truy xuất vector top-K nên cột Chunks TB ký hiệu — [N/A]. ¹ Tệp nhật ký Đợt 1 không lưu trường số đoạn truy xuất cho C3 nên giá trị 3,89 được giữ theo bảng nghiệm thu gốc tại Phụ lục C; kết quả mô phỏng ngoại tuyến theo quy tắc s_{i} ≥ 0,85 · s_{1} trên 1.782 câu cho trung bình 3,62 đoạn.)",
        ref_rPr,
    )

    # 4.1.2 prose (P414 & P417 & P418)
    i_412_1 = find_para(doc, "Kết quả quét sàn Kmin trên 182 câu tập Dev")
    set_para_rich(
        doc.paragraphs[i_412_1]._p,
        "Kết quả quét sàn K_{min} trên 182 câu tập Dev cho thấy độ chính xác cải thiện đều khi nới sàn cắt hậu truy xuất: từ 26,37% tại K_{min} = 1, lên 31,87% tại K_{min} = 2, 35,71% tại K_{min} = 3 và đạt 40,66% tại K_{min} = 5. Xu hướng này được xác nhận rõ trên Lát cắt 1: phiên bản tiền nhiệm C5-v1 (K_{min} = 1, trung bình 1,01 đoạn) chỉ đạt 30,36% (541/1.782, F1 = 0,1162). Khi nâng sàn lên K_{min} = 3 kết hợp sửa lỗi cắt một lượt (Single-Pass), C5 đạt 36,98% (659/1.782, F1 = 0,1571), tăng +6,62 điểm phần trăm (+118 câu trả lời đúng), kéo Category 4 từ 18,71% lên 29,85% và Category 1 từ 7,11% lên 12,13%.",
        ref_rPr,
    )
    i_412_c4 = find_para(doc, "Category 4 (Single-hop, 727 câu) là khu vực chính")
    replace_in_p_safe(doc.paragraphs[i_412_c4]._p, "C5 (29,6%)", "C5 (29,8%)")
    i_412_c5 = find_para(doc, "Category 5 (Adversarial, 375 câu) đạt")
    replace_in_p_safe(doc.paragraphs[i_412_c5]._p, "85,3%–85,9%", "85,9%–86,1%")

    # 4.2 prose (P423..P426 & P429 note) — Item 1 & 8d
    i_42_1 = find_para(doc, "Để kiểm tra khả năng tổng quát hóa ngoài phân phối, toàn bộ bộ tham số")
    set_para_rich(
        doc.paragraphs[i_42_1]._p,
        "Để kiểm tra khả năng tổng quát hóa ngoài phân phối, toàn bộ bộ tham số đã đóng băng từ tập Dev là (τ_{low}, τ_{high}, δ_{margin}, K_{min}) = (0,44; 0,48; 0,02; 3) được áp dụng trực tiếp lên 400 câu hỏi LongMemEval Factual trên kho đa phiên rời rạc gồm 197.352 đoạn hội thoại mà không tinh chỉnh lại. Trên lát cắt này, cấu hình đối chứng cơ sở C3 sử dụng hệ số ngưỡng tương đối α = 0,80, C5 và C6 chạy bản Adaptive-k cắt một lượt (Single-Pass), còn cột số đoạn trung bình của C1 tiếp tục ký hiệu — (N/A).",
        ref_rPr,
    )
    i_42_2 = find_para(doc, "Kết quả tại Bảng 4.4 ghi nhận sự sụp đổ hoàn toàn")
    set_para_rich(
        doc.paragraphs[i_42_2]._p,
        "Kết quả tại Bảng 4.4 ghi nhận sự sụp đổ hoàn toàn của cấu hình Full-Context (C1). Khi phải nạp lịch sử nền trung bình 493,38 lượt hội thoại (cắt theo trần ngân sách còn 3.266,3 prompt tokens), độ chính xác của C1 tụt xuống còn 4,26% ± 1,02% (F1 = 0,0372). Kiểm tra ngẫu nhiên 15/15 câu xác nhận không xảy ra cắt cụt cú pháp dưới cửa sổ num_ctx = 6144, qua đó cung cấp minh chứng thực nghiệm rõ nét cho hiện tượng suy thoái chú ý giữa ngữ cảnh dài (Lost in the Middle) của Liu et al. [[3]]. Trên tập mẫu ghép cặp, C5 Single-Pass vượt C1 tới +25,50% (b = 109, c = 7, p < 0,001).",
        ref_rPr,
    )
    i_42_3 = find_para(doc, "Về độ ổn định điều phối (Bảng 4.4, Bảng 4.5)")
    set_para_rich(
        doc.paragraphs[i_42_3]._p,
        "Về độ ổn định điều phối (Bảng 4.4, Bảng 4.5), dù chuyển sang miền dữ liệu mới với quy mô kho lớn hơn nhiều, lưu lượng leo thang Tầng 2 của C5 vẫn giữ ổn định ở mức 10,75% (43/400 câu, gồm 42 RETRIEVE và 1 SKIP), nằm gọn dưới trần thiết kế ≤ 15% (nhánh HIGH_CONFIDENCE chiếm 261 câu = 65,25%; nhánh LOW_CONFIDENCE chiếm 96 câu = 24,00%). Trên 303 lượt truy xuất của bản Single-Pass, thuật toán giữ k = 3 ở 260 lượt và mở rộng lên k = 4 ở 43 lượt (14,19%, trung bình toàn tập 2,38 đoạn). Trong cặp đối đầu trung tâm giữa C5 và C4, C5 đạt 29,70% ± 2,25% (tỷ lệ mẫu thực đo 29,75% = 119/400), tương đương về mặt thống kê với C4 (31,23% ± 2,37%; ΔAcc = -1,50%, b = 27, c = 33, Exact McNemar p = 0,51896 ≫ 0,05). Đổi lại, C5 cắt giảm 20,5% lượng prompt tokens (666,2 so với 837,9) và 14,4% tổng tokens (717,0 gồm 50,8 gating tokens so với 837,9). C5/C6 tiếp tục dẫn đầu cả sáu cấu hình về hiệu suất biên Acc / 100 Prompt Tok ở mức 4,47 (tương ứng 4,15 khi tính gộp phụ phí Gating).",
        ref_rPr,
    )
    i_42_4 = find_para(doc, "Phân rã theo sáu nhóm năng lực tại Bảng 4.6")
    set_para_rich(
        doc.paragraphs[i_42_4]._p,
        "Phân rã theo sáu nhóm năng lực tại Bảng 4.6 cho thấy sự phân hóa rõ rệt giữa các loại suy luận: C5/C6 Single-Pass vượt trội C4 trên nhóm single-session-user (59,3% so với 44,4%, tăng +14,8 điểm phần trăm) và ngang bằng ở cả single-session-assistant (83,3%) lẫn multi-session (13,6%). Ngược lại, C5 suy giảm ở knowledge-update (36,1% so với 45,9% của C4 và 59,0% của C2), temporal-reasoning (4,6% so với 10,1% của C4 và 22,0% của C2) và single-session-preference (24,0% so với 32,0% của C4). Nguyên nhân chính là độ tương đồng cosine không nhận diện được quan hệ mâu thuẫn hay ghi đè sự kiện theo dòng thời gian, đồng thời số đoạn trung bình 2,38 đoạn vẫn còn hẹp so với các mốc thời gian nằm rải rác qua nhiều phiên.",
        ref_rPr,
    )
    i_b44_note = find_para(doc, "Ở Lát cắt 2, C3 chạy với c3_alpha = 0,80")
    set_para_rich(
        doc.paragraphs[i_b44_note]._p,
        "(Ghi chú: Cấu hình C1 không dùng cơ chế truy xuất top-K nên cột Chunks TB ký hiệu — [N/A]; toàn bộ lịch sử phiên nền của Lát cắt 2 chứa trung bình 493,38 lượt hội thoại trước khi cắt theo trần ngân sách 3.500 tokens. Trên Lát cắt 2, C3 sử dụng hệ số ngưỡng tương đối α = 0,80 [Mục 3.2], còn C5 và C6 là kết quả chính thức trên bản Single-Pass với K_{min} = 3.)",
        ref_rPr,
    )

    # 4.5 prose (P464..P467) — đồng bộ đối chiếu C9 với C5 Single-Pass mới
    i_45_1 = find_para(doc, "Từ mốc Kmin*=6 chốt trên tập Dev")
    set_para_rich(
        doc.paragraphs[i_45_1]._p,
        "Từ mốc K_{min}* = 6 chốt trên tập Dev (B1.5), đề tài khóa cứng cấu hình trọn gói C9 (chế độ V1_STRICT_SKIP, giữ nguyên k_probe = 5 với 0 sai lệch quyết định Gating so với C5) và chạy kiểm chứng đúng một lần duy nhất trên Lát cắt 1 (N = 1.782). Như đã làm rõ ở Chương 3, C9 mang tính đánh giá trọn gói do thay đổi đồng thời ba yếu tố so với C5 bản Single-Pass: độ sâu tập ứng viên (N: 5 → 20), sàn cắt tối thiểu (K_{min}: 3 → 6) và cửa sổ ngữ cảnh (num_ctx: 2048 → 4096).",
        ref_rPr,
    )
    i_45_2 = find_para(doc, "Kết quả tại Bảng 4.10 và Bảng 4.11 cho thấy C9")
    set_para_rich(
        doc.paragraphs[i_45_2]._p,
        "Kết quả tại Bảng 4.10 và Bảng 4.11 cho thấy C9 đóng hoàn toàn khoảng cách độ chính xác. C9 đạt Bootstrap QA Accuracy 41,43% ± 1,48% [38,68%, 44,40%] (tỷ lệ mẫu thực đo đạt 41,47% = 739/1.782 và Token F1 = 0,1738, cao nhất trong cả bảy cấu hình). Theo kiểm định McNemar, C9 vượt trội có ý nghĩa thống kê trước C1 (+10,94%, p < 0,001), C5 Single-Pass (+4,49%, p < 0,001), C6 Single-Pass (+4,43%, p < 0,001), C4 (+3,14%, p = 0,000002), C3 (+2,69%, p = 0,00163), và san lấp hoàn toàn khoảng cách với C2 (+1,12%, b = 99, c = 79, p = 0,15422 — tương đương thống kê).",
        ref_rPr,
    )
    i_45_3 = find_para(doc, "Tuy vậy, cải thiện độ chính xác này đi kèm đánh đổi rõ rệt")
    set_para_rich(
        doc.paragraphs[i_45_3]._p,
        "Tuy vậy, cải thiện độ chính xác này đi kèm đánh đổi rõ rệt về tài nguyên: lượng prompt tokens của C9 tăng lên 506,5 tokens (+67,8% so với C5 Single-Pass và vượt C2 476,4 tokens tới +6,3%); tính cả Gating, tổng lượng tokens đạt 547,1 tokens, cao hơn C2 tới +14,8% (+70,7 tokens). Hiệu suất biên Acc / 100 Prompt Tok giảm từ 12,25 (C5) xuống còn 8,19 (và 7,58 trên tổng tokens, thấp hơn mức 8,47 của C2). Qua đó, thực nghiệm định vị rõ hai cực đối lập trên đường biên Pareto: C5/C6 đại diện cho cực tối ưu tài nguyên (Resource Optimizer), còn C9 đại diện cho cực tối đa hóa độ chính xác (Accuracy Maximizer).",
        ref_rPr,
    )
    i_45_4 = find_para(doc, "Phân rã theo nhóm câu hỏi tại Bảng 4.12")
    set_para_rich(
        doc.paragraphs[i_45_4]._p,
        "Phân rã theo nhóm câu hỏi tại Bảng 4.12 cho thấy 86,3% phần tăng ròng so với C5 Single-Pass (+69 trên tổng +80 câu đúng tăng thêm) đến từ Category 4 (tăng từ 29,85% lên 39,34%). Category 1 tăng lên 17,99% (+14 câu), nhưng Category 2 (12,02%) vẫn thấp hơn C2 (16,28%), còn Category 5 (Adversarial) suy giảm từ 85,87% xuống 82,40% (mất 13 câu), khớp nhất quán với xu hướng quan sát được ở B1.5 và B2.",
        ref_rPr,
    )

    # =========================================================================
    # UPDATE TABLES: T9 (B4.1), T10 (B4.2), T11 (B4.3), T12 (B4.4),
    #                T13 (B4.5), T14 (B4.6), T18 (B4.10), T19 (B4.11), T20 (B4.12)
    # =========================================================================
    # T9: Bảng 4.1
    t9 = doc.tables[9]
    for ci, val in enumerate(["C5 (Proposed V1, K_{min}=3)", "36,94% ± 1,63% [33,94%, 40,24%]", "0,1571", "2,70", "301,8", "40,7", "342,4", "12,25", "10,80", "2.772,7"]):
        set_cell_text(t9.rows[5].cells[ci], val)
    for ci, val in enumerate(["C6 (Proposed V2, K_{min}=3)", "37,00% ± 1,60% [34,13%, 40,22%]", "0,1559", "2,70", "301,8", "40,7", "342,4", "12,27", "10,82", "2.771,4"]):
        set_cell_text(t9.rows[6].cells[ci], val)

    # T10: Bảng 4.2 (McNemar Cut 1 — Single-Pass)
    t10 = doc.tables[10]
    b42_rows = [
        ["C5 vs C1 (Full-Context)", "+6,45%", "276", "161", "1.345", "0,00000 (p < 0,001)", "29,74 (0,00000)", "C5 thắng C1 áp đảo"],
        ["C5 vs C4 (Single Threshold)", "-1,35%", "77", "101", "1.604", "0,08443 (p ≥ 0,05)", "2,97 (0,08472)", "Tương đương thống kê"],
        ["C5 vs C3 (Relative Cutoff α=0,85)", "-1,80%", "72", "104", "1.606", "0,01920 (p < 0,05)", "5,46 (0,01945)", "C3 cao hơn C5 có ý nghĩa"],
        ["C5 vs C2 (Always Top-5)", "-3,37%", "57", "117", "1.608", "0,00001 (p < 0,001)", "20,01 (0,00001)", "C2 cao hơn C5 có ý nghĩa"],
        ["C6 vs C5 (V2 vs V1)", "+0,06%", "11", "10", "1.761", "1,00000 (p ≥ 0,05)", "0,00 (1,00000)", "Tương đương thống kê"],
    ]
    for ri, rvals in enumerate(b42_rows, start=1):
        for ci, val in enumerate(rvals):
            set_cell_text(t10.rows[ri].cells[ci], val)

    # T11: Bảng 4.3 (Category Cut 1 — Single-Pass C5/C6)
    t11 = doc.tables[11]
    c5_c6_b43 = [
        (1, "12,1%", "12,1%"),
        (2, "10,1%", "9,3%"),
        (3, "14,5%", "12,0%"),
        (4, "29,8%", "30,4%"),
        (5, "85,9%", "86,1%"),
        (6, "96,7%", "96,7%"),
        (7, "34,3%", "34,3%"),
    ]
    for ri, v5, v6 in c5_c6_b43:
        set_cell_text(t11.rows[ri].cells[7], v5)
        set_cell_text(t11.rows[ri].cells[8], v6)

    # T12: Bảng 4.4 (Cut 2 OOD — Single-Pass)
    t12 = doc.tables[12]
    for ci, val in enumerate(["C5 (Proposed V1, K_{min}=3)", "29,70% ± 2,25% [25,50%, 34,00%]", "0,1538", "2,38", "666,2", "50,8", "717,0", "4,47", "4,15", "3.446,1"]):
        set_cell_text(t12.rows[5].cells[ci], val)
    for ci, val in enumerate(["C6 (Proposed V2, K_{min}=3)", "29,70% ± 2,25% [25,50%, 34,00%]", "0,1511", "2,38", "666,2", "50,8", "717,0", "4,47", "4,15", "3.499,1"]):
        set_cell_text(t12.rows[6].cells[ci], val)

    # T13: Bảng 4.5 (C5 vs C4 across 2 cuts — Single-Pass)
    t13 = doc.tables[13]
    set_cell_text(t13.rows[2].cells[1], "36,94% ± 1,63%")
    set_cell_text(t13.rows[2].cells[2], "29,70% ± 2,25%")
    set_cell_text(t13.rows[4].cells[1], "p = 0,08443 ≥ 0,05 (Tương đương)")
    set_cell_text(t13.rows[4].cells[2], "p = 0,51896 ≫ 0,05 (Tương đương)")
    set_cell_text(t13.rows[4].cells[3], "C5 bảo toàn độ chính xác ngang C4 trên cả 2 lát cắt")
    set_cell_text(t13.rows[5].cells[1], "-21,4% (301,8 vs 383,8)")
    set_cell_text(t13.rows[5].cells[2], "-20,5% (666,2 vs 837,9)")
    set_cell_text(t13.rows[5].cells[3], "Mức tiết kiệm ổn định ~21%")
    set_cell_text(t13.rows[6].cells[1], "-10,8% (342,4 vs 383,8)")
    set_cell_text(t13.rows[6].cells[2], "-14,4% (717,0 vs 837,9)")
    set_cell_text(t13.rows[7].cells[1], "9,99 → 12,25 (+22,6%)")
    set_cell_text(t13.rows[7].cells[2], "3,73 → 4,47 (+19,8%)")

    # T14: Bảng 4.6 (Cut 2 category breakdown — Single-Pass)
    t14 = doc.tables[14]
    b46_updates = [
        (1, "59,3%", "59,3%", "C5 thắng +14,8%"),
        (2, "83,3%", "83,3%", "Bằng nhau (83,3%)"),
        (3, "24,0%", "24,0%", "Thua -8,0%"),
        (4, "13,6%", "13,6%", "Bằng nhau (13,6%)"),
        (5, "36,1%", "36,1%", "Thua -9,8%"),
        (6, "4,6%", "4,6%", "Thua -5,5%"),
    ]
    for ri, v5, v6, note in b46_updates:
        set_cell_text(t14.rows[ri].cells[6], v5)
        set_cell_text(t14.rows[ri].cells[7], v6)
        set_cell_text(t14.rows[ri].cells[8], note)

    # T18: Bảng 4.10 (C9 vs C1-C6 — update row C5)
    t18 = doc.tables[18]
    for ci, val in enumerate(["C5 (Proposed V1, K_{min}=3)", "36,94% ± 1,63% [33,94%, 40,24%]", "0,1571", "2,70", "301,8", "40,7", "342,4", "12,25", "10,80", "2.772,7"]):
        set_cell_text(t18.rows[4].cells[ci], val)

    # T19: Bảng 4.11 (McNemar C9 vs C5/C6 Single-Pass)
    t19 = doc.tables[19]
    for ci, val in enumerate(["C9 vs C5", "+4,49% (41,47% vs 36,98%)", "136", "56", "0,00000 (p < 0,001)", "32,51 (0,00000)", "C9 tăng mạnh vs C5 (+80 câu ròng)"]):
        set_cell_text(t19.rows[5].cells[ci], val)
    for ci, val in enumerate(["C9 vs C6", "+4,43% (41,47% vs 37,04%)", "133", "54", "0,00000 (p < 0,001)", "32,53 (0,00000)", "C9 tăng mạnh vs C6 (+79 câu ròng)"]):
        set_cell_text(t19.rows[6].cells[ci], val)

    # T20: Bảng 4.12 (Category C9 vs C5 Single-Pass)
    t20 = doc.tables[20]
    b412_updates = [
        (1, "12,13% (29)", "+5,86% (+14)"),
        (2, "10,08% (26)", "+1,94% (+5)"),
        (3, "14,46% (12)", "+4,82% (+4)"),
        (4, "29,85% (217)", "+9,49% (+69)"),
        (5, "85,87% (322)", "-3,47% (-13)"),
        (6, "53,00% (53)", "+1,00% (+1)"),
    ]
    for ri, v5, diff in b412_updates:
        set_cell_text(t20.rows[ri].cells[2], v5)
        set_cell_text(t20.rows[ri].cells[4], diff)

    # =========================================================================
    # ITEM 4: BỔ SUNG TIỂU MỤC & BẢNG CONTROLLED EMPIRICAL PROBE (CUỐI 4.6.2)
    # =========================================================================
    i_462_last = find_para(doc, "Cuối cùng, đề tài thực hiện kiểm toán trung thực phạm vi hoạt động")
    # Also remove raw path data/benchmark_semantic_store in prose
    replace_in_p_safe(doc.paragraphs[i_462_last]._p, "kho data/benchmark_semantic_store", "kho Semantic Store")

    anchor_probe = doc.paragraphs[i_462_last]._p

    # Insert intro paragraph for Controlled Empirical Probe
    p_probe_intro = OxmlElement("w:p")
    if ref_normal_pPr is not None:
        p_probe_intro.append(deepcopy(ref_normal_pPr))
    set_para_rich(
        p_probe_intro,
        "Để kiểm chứng trực tiếp rằng nhánh định tuyến Macro-Intent của C6 hoạt động đúng thiết kế và không phải mã chết, tiểu luận thực hiện phép thử đối chứng có kiểm soát (Controlled Empirical Probe) trên phiên hội thoại conv-47 (nơi tồn tại đầy đủ cả Episodic traces lẫn 43 Semantic Gists trong kho bộ nhớ ngữ nghĩa, chế độ chỉ đọc eval_mode = True, mô hình tạo sinh gemma2:9b với num_ctx = 2048, temperature = 0,0). Bộ kiểm thử gồm tám truy vấn chia ba nhóm: bốn truy vấn tổng hợp vĩ mô song ngữ có điểm tương đồng thấp (P01–P04, s_{1} ≤ 0,44), hai truy vấn kiến thức phổ thông ngoài bộ nhớ không chứa từ khóa vĩ mô nhằm kiểm soát kích hoạt thừa (P05–P06), và hai truy vấn sự kiện vi mô điểm cao trích từ conv-47 (P07–P08). Kết quả đối chứng trực tiếp giữa C5 và C6 được trình bày trong Bảng 4.14.",
        ref_rPr,
    )
    anchor_probe.addnext(p_probe_intro)

    # Caption Bảng 4.14 (matching style of other table captions)
    p_b414_cap = OxmlElement("w:p")
    cap_pPr = OxmlElement("w:pPr")
    cap_jc = OxmlElement("w:jc")
    cap_jc.set(W + "val", "center")
    cap_pPr.append(cap_jc)
    cap_pPr.append(OxmlElement("w:keepNext"))
    cap_sp = OxmlElement("w:spacing")
    cap_sp.set(W + "before", "120")
    cap_sp.set(W + "after", "60")
    cap_pPr.append(cap_sp)
    p_b414_cap.append(cap_pPr)
    p_b414_cap.append(make_run("Bảng 4.14. Kết quả phép thử đối chứng có kiểm soát (Controlled Empirical Probe) giữa C5 và C6 trên phiên conv-47", bold=True, rPr_template=ref_rPr))
    p_probe_intro.addnext(p_b414_cap)

    probe_headers = [
        "Mã", "Nhóm", "Câu hỏi thử nghiệm", "s_{1}", "Tầng / Miền",
        "C5 (Strict SKIP)", "C6 (Macro Routing)", "Prompt Tok (C5 vs C6)", "Đánh giá phản hồi"
    ]
    probe_rows = [
        ["P01", "Macro-Intent (Low s_{1})", "Hãy tóm tắt những gì chúng ta đã thảo luận trong tuần qua", "0,1796", "T1 / LOW", "SKIP / NONE (0)", "RETRIEVE / SEMANTIC (2 gists)", "95 vs 340", "Đạt: C5 bỏ sót; C6 nạp 2 gists và tóm tắt đúng chủ đề John & James"],
        ["P02", "Macro-Intent (Low s_{1})", "Cho tôi một bản tóm tắt tổng quan về tất cả các phiên thảo luận", "0,1323", "T1 / LOW", "SKIP / NONE (0)", "RETRIEVE / SEMANTIC (2 gists)", "97 vs 343", "Đạt: C5 báo thiếu ngữ cảnh; C6 liệt kê các mốc John & James từ 2 gists"],
        ["P03", "Macro-Intent (Low s_{1})", "Please summarize the overall high-level trends across everything.", "0,3037", "T1 / LOW", "SKIP / NONE (0)", "RETRIEVE / SEMANTIC (2 gists)", "92 vs 338", "Đạt: C5 yêu cầu thêm ngữ cảnh; C6 tổng hợp xu hướng chính về John & James"],
        ["P04", "Macro-Intent (Low s_{1})", "What is a general recap of all previous months?", "0,3212", "T1 / LOW", "SKIP / NONE (0)", "RETRIEVE / SEMANTIC (2 gists)", "91 vs 336", "Đạt: C6 định tuyến đúng SEMANTIC (2 gists); mô hình từ chối trung thực do 2 gists không phủ hết nhiều tháng"],
        ["P05", "Đối chứng Non-Macro (Low s_{1})", "How does quicksort partition an array in computer science?", "0,2119", "T1 / LOW", "SKIP / NONE (0)", "SKIP / NONE (0)", "92 vs 92", "Đạt: Cả hai SKIP và trả lời từ tri thức tham số (0 kích hoạt thừa)"],
        ["P06", "Đối chứng Non-Macro (Low s_{1})", "Xin chào, công thức tính diện tích hình tròn là gì?", "0,2038", "T1 / LOW", "SKIP / NONE (0)", "SKIP / NONE (0)", "94 vs 94", "Đạt: Cả hai SKIP sạch (0 kích hoạt thừa)"],
        ["P07", "Đối chứng Micro (High s_{1})", "What programming languages has James worked with?", "0,5800", "T1 / HIGH", "RETRIEVE / EPISODIC (3 ep)", "RETRIEVE / EPISODIC (3 ep)", "263 vs 263", "Đạt: C5 và C6 truy xuất giống hệt nhau"],
        ["P08", "Đối chứng Micro (High s_{1})", "How does James plan to make his dog-sitting app unique?", "0,5279", "T1 / HIGH", "RETRIEVE / EPISODIC (3 ep)", "RETRIEVE / EPISODIC (3 ep)", "284 vs 284", "Đạt: C5 và C6 truy xuất giống hệt nhau"],
    ]
    tbl_probe = build_academic_table(
        probe_headers,
        probe_rows,
        col_widths_twips=[520, 1050, 1750, 620, 820, 1050, 1180, 780, 1580],
    )
    p_b414_cap.addnext(tbl_probe)

    p_probe_note = OxmlElement("w:p")
    if ref_normal_pPr is not None:
        p_probe_note.append(deepcopy(ref_normal_pPr))
    set_para_rich(
        p_probe_note,
        "Số liệu tại Bảng 4.14 xác nhận tỷ lệ định tuyến đúng 8/8 trường hợp (100%): toàn bộ 4/4 truy vấn tổng hợp vĩ mô (P01–P04) đều được C6 chuyển hướng chính xác sang Semantic Store (nạp đủ 2 Semantic Gists với 336–343 prompt tokens, trong khi C5 bỏ qua hoàn toàn ở mức 91–97 tokens); 2/2 câu hỏi ngoài bộ nhớ không có từ khóa vĩ mô (P05–P06) đều bị bỏ qua ở cả hai cấu hình (không phát sinh kích hoạt thừa); và 2/2 câu hỏi sự kiện vi mô (P07–P08) đều truy xuất Episodic Store đồng nhất.",
        ref_rPr,
    )
    tbl_probe.addnext(p_probe_note)

    # =========================================================================
    # ITEM 7 & 5 & 1: PHẦN 3 — TIÊU ĐỀ "1. Kết luận", "2. Hạn chế", VIẾT GỌN SẠCH
    # =========================================================================
    i_p3_h1 = find_para(doc, "Tổng kết đối chiếu các câu hỏi nghiên cứu", style_prefix="Heading")
    set_para_rich(doc.paragraphs[i_p3_h1]._p, "1. Kết luận", ref_rPr)

    # Rewrite P492..P496 concisely, cleanly, NO arbitrary bold, updated Single-Pass numbers!
    set_para_rich(
        doc.paragraphs[i_p3_h1 + 1]._p,
        "Tiểu luận đã thiết kế, cài đặt và đánh giá thực nghiệm kiến trúc Dual-Memory tích hợp Retrieval Gating hai tầng (V3) vận hành không cần huấn luyện lại trên tập phát triển Dev (182 câu, 788 đoạn) và hai lát cắt kiểm thử độc lập gồm Lát cắt 1 (In-Domain, N = 1.782, 54.480 đoạn) và Lát cắt 2 (Cross-Dataset OOD, N = 400, 197.352 đoạn), hoàn thiện bộ kiểm thử hồi quy 41/41 bài đạt. Kết quả đối chiếu bốn câu hỏi nghiên cứu được tóm lược như sau:",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_p3_h1 + 2]._p,
        "Về RQ1 (Đánh đổi chi phí và độ chính xác): Trên Lát cắt 1, cấu hình C5/C6 bản Single-Pass (K_{min} = 3) giữ vững cực tối ưu tài nguyên trên đường biên Pareto với hiệu suất Acc / 100 Prompt Tok đạt 12,25–12,27 (10,80–10,82 trên tổng tokens), cao nhất toàn hệ thống. C5 vượt trội C1 (+6,45%, p < 0,001; giảm 92,1% prompt tokens và 43,8% độ trễ), đạt tương đương thống kê với C4 (-1,35%, p = 0,08443 ≥ 0,05; tương tự C6 với p = 0,10363) trong khi cắt giảm 21,4% prompt tokens (10,8% tổng tokens), và chấp nhận đánh đổi có kiểm soát so với C2 (-3,37%, p = 0,00001; tiết kiệm 36,6% prompt tokens) và C3 (-1,80%, p = 0,01920). Phân tích bóc tách xác nhận 67,69% mức tiết kiệm prompt tokens ở Lát cắt 1 (53,58% ở Lát cắt 2) đến từ cắt đuôi Adaptive-k và 32,31% (46,42% ở Lát cắt 2) đến từ quyết định SKIP của cổng truy xuất.",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_p3_h1 + 3]._p,
        "Về RQ2 (Giá trị Tầng 2 và tín hiệu Δs): Trên 210 câu hỏi rơi vào vùng leo thang Tầng 2 của Lát cắt 1 (11,78%, gồm 198 RETRIEVE và 12 SKIP), C5 vượt trội có ý nghĩa thống kê so với ngưỡng đơn C4 trên cả toàn vùng N = 210 (35,24% so với 21,43%, p = 0,00001) lẫn nhánh RETRIEVE N = 198 (35,35% so với 20,71%, p = 0,00001), và tiếp tục vượt C4 trên Lát cắt 2 (30,23% so với 0,00%, p = 0,00024). Tuy nhiên, thực nghiệm mini-ablation đồng bộ ngôn ngữ TA-ARE cho thấy dù chuyển sang tiếng Anh giúp giảm 27,27% phụ phí token ở Lát cắt 2 và giảm False Negative ở Lát cắt 1 từ 8 xuống 2, tỷ lệ chọn [YES] vẫn rất cao (99,05% / 97,67%) do tính bảo thủ của bộ phân loại LLM trên benchmark nặng sự kiện cá nhân.",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_p3_h1 + 4]._p,
        "Về RQ3 (Tổng quát hóa ngoài phân phối OOD): Khi chuyển nguyên bộ tham số đóng băng sang Lát cắt 2 OOD, lưu lượng Tầng 2 giữ ổn định ở 10,75% (≤ 15%). C5 và C6 Single-Pass cùng đạt Bootstrap QA Accuracy 29,70% ± 2,25% (29,75% thực đo), tương đương thống kê với C4 (31,23% ± 2,37%, p = 0,51896) nhưng tiết kiệm 20,5% prompt tokens (14,4% tổng tokens) và dẫn đầu hiệu suất biên (4,47 Acc / 100 Prompt Tok), trong khi C1 sụp đổ còn 4,26% ± 1,02% đúng như hiện tượng Lost in the Middle của Liu et al. [[3]].",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_p3_h1 + 5]._p,
        "Về RQ4 (Mở rộng hậu truy xuất và kiểm chứng C9): Chuỗi thí nghiệm Dev (B1, B1.5, B2) chỉ ra kết quả âm hợp lệ của ngưỡng tích lũy khối lượng điểm số (Bonifazi et al. [[23]], Holtzman et al. [[24]]) do phân bố cosine phẳng của all-MiniLM-L6-v2, phù hợp với phân tích của Loghmani [[19]] và Roychowdhury et al. [[20]]. Khi kiểm chứng đóng băng một lần cấu hình C9 (K_{min} = 6, N = 20, num_ctx = 4096) trên Lát cắt 1, hệ thống đạt 41,43% ± 1,48% (41,47% thực đo), san lấp hoàn toàn khoảng cách với C2 (+1,12%, p = 0,15422) nhưng làm tổng token tăng lên 547,1 (+14,8% so với C2) và kéo hiệu suất biên giảm từ 12,25 xuống 8,19, định vị rõ hai cực đối lập C5/C6 và C9 trên đường biên Pareto.",
        ref_rPr,
    )

    # Item 7: Đổi tiêu đề Mục 2 Phần 3 thành "2. Hạn chế" & cập nhật các ý Hạn chế cho khớp Pha 1
    i_p3_h2 = find_para(doc, "Tuyên bố minh bạch về các giới hạn nghiên cứu", style_prefix="Heading")
    set_para_rich(doc.paragraphs[i_p3_h2]._p, "2. Hạn chế", ref_rPr)

    # Update Limitations bullets:
    # - 39/39 -> 41/41
    replace_in_p_safe(doc.paragraphs[i_p3_h2 + 2]._p, "39/39 bài kiểm thử đơn vị", "41/41 bài kiểm thử đơn vị")
    # - Confounder percentages updated to Single-Pass (67,69% and 53,58%)
    replace_in_p_safe(doc.paragraphs[i_p3_h2 + 3]._p, "68,80% ở Lát cắt 1 và 56,22% ở Lát cắt 2", "67,69% ở Lát cắt 1 và 53,58% ở Lát cắt 2")
    replace_in_p_safe(doc.paragraphs[i_p3_h2 + 3]._p, "c3_alpha", "α")
    # - Nhiễu đa ngữ Tầng 2 limitation updated to reflect mini-ablation done
    set_para_rich(
        doc.paragraphs[i_p3_h2 + 5]._p,
        "Thiên lệch truy xuất tại Trọng tài Tầng 2: Dù cơ chế đồng bộ ngôn ngữ tiếng Anh (prompt_lang = en) đã được triển khai và xác nhận qua mini-ablation trên 253 lượt Tầng 2 (giảm 27,27% phụ phí token ở Lát cắt 2 và giảm False Negative ở Lát cắt 1 từ 8 xuống 2), bộ phân loại vẫn duy trì tỷ lệ chọn [YES] rất cao (99,05% / 97,67%), khiến lợi ích tiết kiệm từ nhánh SKIP của Tầng 2 còn hạn chế trên các bộ benchmark thiên về sự kiện cá nhân.",
        ref_rPr,
    )
    # - Replace old "Bảo toàn lỗi Double-Truncation" bullet with honest note on residual scope of Single-Pass (N=5 -> k in {3,4})
    set_para_rich(
        doc.paragraphs[i_p3_h2 + 8]._p,
        "Giới hạn khoảng biến thiên của Adaptive-k trên tập ứng viên hẹp (N = 5): Sau khi khắc phục triệt để lỗi cắt hai lượt về cơ chế cắt một lượt (Single-Pass) và chạy lại toàn bộ các lượt bị ảnh hưởng trên cả hai lát cắt, do công thức Steepest Drop Gap với N = 5 và K_{min} = 3 chỉ cho phép k ∈ {3, 4}, biên độ co giãn thích ứng vẫn còn hẹp so với thiết kế gốc trên tập ứng viên lớn (N = 50–100) của Taguchi et al. [[21]].",
        ref_rPr,
    )

    # Item 5: Hướng phát triển (Mục 3 Phần 3) — bổ sung tự nhiên hướng đồ thị đa quan hệ / thực thể định kiểu (thay cho đoạn C7-Jev đã xóa ở Mục 3.2)
    i_p3_h3 = find_para(doc, "Hướng phát triển", style_prefix="Heading")
    set_para_rich(doc.paragraphs[i_p3_h3]._p, "3. Hướng phát triển", ref_rPr)
    # Update bullet 2 of Hướng phát triển (Temporal Entity Graph / Multi-relational Typed-Entity Memory)
    set_para_rich(
        doc.paragraphs[i_p3_h3 + 3]._p,
        "Nâng cấp tầng truy xuất và cấu trúc lưu trữ đa quan hệ nhằm tháo gỡ nút thắt Bi-encoder: Tích hợp tìm kiếm lai (Hybrid Retrieval kết hợp BM25 và Dense Embedding), bổ sung mô hình tái xếp hạng (Cross-Encoder Reranker) và mở rộng hạ tầng lưu trữ sang mô hình đồ thị đa quan hệ có thực thể định kiểu theo thời gian (Typed-Entity Multi-Relational / Temporal Graph) để nâng cao năng lực suy luận đa bước trên Category 1 và truy vết mốc thời gian trên Category 2.",
        ref_rPr,
    )
    # Update bullet 4 of Hướng phát triển (không cần nói "chuẩn hóa tiếng Anh TA-ARE" như việc chưa làm nữa vì đã triển khai rồi)
    set_para_rich(
        doc.paragraphs[i_p3_h3 + 5]._p,
        "Hoàn thiện hạ tầng đối chứng thực nghiệm: Bổ sung cấu hình tách biến C4 + Adaptive-k (K_{min} = 3) cùng phương án hạ ngưỡng tĩnh C4 (θ = 0,44) vào ma trận đánh giá, thay thế Proxy Judge bằng một mô hình giám khảo mã nguồn mở đồng nhất, và mở rộng kiểm chứng cấu hình C9 sang Lát cắt 2 trên các thế hệ mô hình LLM mới hơn.",
        ref_rPr,
    )

    # Also update TOC cached text for Part 3 headings if present
    for p in doc.paragraphs[:170]:
        replace_in_p_safe(p._p, "Tổng kết đối chiếu các câu hỏi nghiên cứu", "1. Kết luận")
        replace_in_p_safe(p._p, "Tuyên bố minh bạch về các giới hạn nghiên cứu (Limitations)", "2. Hạn chế")
        replace_in_p_safe(p._p, "Hướng phát triển (dành cho giai đoạn Khóa luận Tốt nghiệp)", "3. Hướng phát triển")

    # =========================================================================
    # ITEM 6: PHỤ LỤC C — BỔ SUNG BẢNG ÁNH XẠ FILE & SỐ DÒNG MÃ NGUỒN
    # =========================================================================
    i_plc = find_para(doc, "Phụ lục C.", style_prefix="Heading")
    # Find Phụ lục C table (header contains 'Tệp mã nguồn / Kịch bản') and Phụ lục B table ('Nội dung quyết định thiết kế')
    t26 = next(t for t in doc.tables if len(t.rows[0].cells) >= 2 and "Tệp mã nguồn / Kịch bản" in t.rows[0].cells[1].text)
    t25 = next(t for t in doc.tables if len(t.rows[0].cells) >= 2 and "Nội dung quyết định thiết kế" in t.rows[0].cells[1].text)
    # Add row for Phase 1 Single-Pass + Probe + TA-ARE EN ablation in T26
    new_tr = deepcopy(t26.rows[-1]._tr)
    t26._tbl.append(new_tr)
    set_cell_text(t26.rows[-1].cells[0], "Sửa Single-Pass, Probe & TA-ARE EN")
    set_cell_text(t26.rows[-1].cells[1], "scratch/run_phase1a_single_pass_c5_c6.py, scratch/run_phase1b_controlled_probe.py, scratch/run_phase1c_ta_are_lang_ablation.py")
    set_cell_text(t26.rows[-1].cells[2], "data/stage_c_cut1_c5_c6_single_pass_results.jsonl, data/stage_c_cut2_c5_c6_single_pass_results.jsonl, data/phase1b_controlled_probe_results.json, data/phase1c_ta_are_en_ablation_logs.jsonl")

    # Append Bảng PL.C2: Bảng ánh xạ chức năng – tệp mã nguồn – số dòng tham chiếu
    p_plc_cap = OxmlElement("w:p")
    p_plc_cap.append(deepcopy(cap_pPr))
    p_plc_cap.append(make_run("Bảng PL.C2. Ánh xạ các cơ chế kỹ thuật được đề cập trong thân bài với vị trí tệp mã nguồn và dòng lệnh", bold=True, rPr_template=ref_rPr))
    t26._tbl.addnext(p_plc_cap)

    map_headers = ["Cơ chế / Chức năng đề cập trong thân bài", "Tệp mã nguồn / Kịch bản", "Vị trí dòng / Hàm chính"]
    map_rows = [
        ["Lọc ngưỡng tương đối C3 (s_{i} ≥ α · s_{1})", "dual_memory_agent.py", "Dòng 761–774 (AgentMode.C3)"],
        ["Cắt thích ứng Adaptive-k Single-Pass (đã sửa Double-Truncation)", "retrieval_gating.py; dual_memory_agent.py", "truncate_adaptive_k() dòng 372–406; bước đọc dòng 815–832"],
        ["Prompt Trọng tài Tầng 2 song ngữ (TA-ARE prompt_lang='en'|'vi')", "retrieval_gating.py", "build_ta_are_prompt() dòng 298–367"],
        ["Kiểm thử cách ly chống ô nhiễm kho vector (eval_mode = True)", "scratch/test_t4_eval_mode_isolation.py", "Kiểm chứng Δ = 0 bản ghi ghi thêm vào ChromaDB"],
        ["Kiểm thử hồi quy Single-Pass & TA-ARE tiếng Anh (41/41 PASS)", "test_dual_memory_agent.py; test_retrieval_gating.py", "test_adaptive_k_single_pass_no_double_truncation(); test_ta_are_prompt_english_structure()"],
        ["Phép thử đối chứng Controlled Empirical Probe (C5 vs C6)", "scratch/run_phase1b_controlled_probe.py", "8 truy vấn trên phiên conv-47 (eval_mode = True)"],
    ]
    tbl_map = build_academic_table(map_headers, map_rows, col_widths_twips=[3400, 2900, 3050])
    p_plc_cap.addnext(tbl_map)

    # Also update Phụ lục B (Table 25): update row 39 + add rows 44-46!
    # Update row 39 to reflect fix
    set_cell_text(t25.rows[39].cells[3], "Đã khắc phục triệt để sang Single-Pass (Dòng 44)")
    for row_vals in [
        ["44", "Khắc phục lỗi Double-Truncation & chạy lại C5/C6 Single-Pass (Cut 1 & Cut 2)", "41/41 unit tests PASS; Cut 1: 36,98%/37,04% (vs C4 p=0,08443); Cut 2: 29,75%", "Đã xác minh thực nghiệm"],
        ["45", "Phép thử Controlled Empirical Probe (8 truy vấn C5 vs C6 trên conv-47)", "Bảng 4.14 (8/8 PASS; 4/4 Macro-Intent định tuyến SEMANTIC 2 gists)", "Đã xác minh thực nghiệm"],
        ["46", "Đồng bộ ngôn ngữ TA-ARE (prompt_lang='en') & Mini-ablation 253 lượt T2", "100% Google Direct: -27,27% gating tok Cut 2; FN Cut 1 giảm 8→2", "Đã xác minh thực nghiệm"],
    ]:
        ntr = deepcopy(t25.rows[-1]._tr)
        t25._tbl.append(ntr)
        for ci, val in enumerate(row_vals):
            set_cell_text(t25.rows[-1].cells[ci], val)
    # Update Phụ lục B heading count 43 -> 46
    for p in doc.paragraphs:
        replace_in_p_safe(p._p, "Phụ lục B. Tóm tắt Bảng truy vết cơ sở khoa học (43 dòng)", "Phụ lục B. Tóm tắt Bảng truy vết cơ sở khoa học (46 dòng)")
        replace_in_p_safe(p._p, "tổng hợp 43 quyết định", "tổng hợp 46 quyết định")
        replace_in_p_safe(p._p, "43 dòng Bảng truy vết", "46 dòng Bảng truy vết")

    # Replace any remaining c3_alpha -> α in Bảng 3.2 (and any other table)
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                for cp in c.paragraphs:
                    replace_in_p_safe(cp._p, "c3_alpha", "α")

    # Add Bảng 4.14 to DANH MỤC BẢNG BIỂU right after Bảng 4.13
    for p in doc.paragraphs[:190]:
        if p.text.strip().startswith("Bảng 4.13."):
            p_lot = OxmlElement("w:p")
            if p._p.find(W + "pPr") is not None:
                p_lot.append(deepcopy(p._p.find(W + "pPr")))
            fr = p._p.find(W + "r")
            rPr_lot = deepcopy(fr.find(W + "rPr")) if (fr is not None and fr.find(W + "rPr") is not None) else ref_rPr
            p_lot.append(make_run("Bảng 4.14. Kết quả phép thử đối chứng có kiểm soát (Controlled Empirical Probe) giữa C5 và C6 trên phiên conv-47", rPr_template=rPr_lot))
            p._p.addnext(p_lot)
            break

    # Save modified document
    doc.save(TARGET)
    print(f"[SAVED] {TARGET} ({os.path.getsize(TARGET):,} bytes)")

    # =========================================================================
    # VERIFICATION CHECKS
    # =========================================================================
    doc2 = Document(TARGET)
    root2 = doc2.element
    n_omath = len(xp(root2, ".//m:oMath"))
    n_draw = len(xp(root2, ".//w:drawing"))
    n_bms = len([n for n in xp(root2, "//w:bookmarkStart/@w:name") if n.startswith("ref_")])
    n_hls = len([a for a in xp(root2, "//w:hyperlink/@w:anchor") if a.startswith("ref_")])
    print(f"[VERIFY] Valid docx reopened! paragraphs={len(doc2.paragraphs)}, tables={len(doc2.tables)}, oMath={n_omath}, drawings={n_draw}, ref_bookmarks={n_bms}, ref_hyperlinks={n_hls}")

    # Check zero leftover old C5/C6 numbers or removed items in body
    all_txt = "\n".join("".join(xp(p._p, ".//w:t/text() | .//m:t/text()")) for p in doc2.paragraphs)
    all_tbl_txt = "\n".join("".join(xp(c._tc, ".//w:t/text() | .//m:t/text()")) for t in doc2.tables for r in t.rows for c in r.cells)
    combined = all_txt + "\n" + all_tbl_txt

    checks = [
        ("36,64%", all_txt.count("36,64%"), all_tbl_txt.count("36,64%")),
        ("36,71%", all_txt.count("36,71%"), all_tbl_txt.count("36,71%")),
        ("28,99%", all_txt.count("28,99%"), all_tbl_txt.count("28,99%")),
        ("29,23%", all_txt.count("29,23%"), all_tbl_txt.count("29,23%")),
        ("295,5", all_txt.count("295,5"), all_tbl_txt.count("295,5")),
        ("632,8", all_txt.count("632,8"), all_tbl_txt.count("632,8")),
        ("0,02798", all_txt.count("0,02798"), all_tbl_txt.count("0,02798")),
        ("c3_alpha", all_txt.count("c3_alpha"), all_tbl_txt.count("c3_alpha")),
        ("dòng 761", all_txt.count("dòng 761"), all_tbl_txt.count("dòng 761")),
        ("giữ nguyên mã nguồn lõi cho C1–C6", all_txt.count("giữ nguyên mã nguồn lõi cho C1–C6"), 0),
        ("dừng triển khai cấu hình C7-Jev", all_txt.count("dừng triển khai cấu hình C7-Jev"), 0),
        ("Bảng 4.14.", all_txt.count("Bảng 4.14."), 0),
        ("36,94%", all_txt.count("36,94%"), all_tbl_txt.count("36,94%")),
        ("29,70%", all_txt.count("29,70%"), all_tbl_txt.count("29,70%")),
        ("0,08443", all_txt.count("0,08443"), all_tbl_txt.count("0,08443")),
    ]
    print("\n--- Post-Patch Audit Counts (para_hits | table_hits) ---")
    for label, ph, th in checks:
        print(f"  {label:36s} : para={ph:2d} | tbl={th:2d}")


if __name__ == "__main__":
    main()
