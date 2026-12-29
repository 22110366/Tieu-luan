r"""
Script: scratch/patch_docx_phase5_final.py
Pha 5 (Vá dứt điểm cuối cùng trước khi xuất PDF nộp GVHD):
  1. Xóa sạch toàn bộ trường SEQ Hình / SEQ Bảng ở cuối các caption (hết lỗi dính số 1..22);
     tạo 2 style CaptionHinh và CaptionBang kế thừa Caption, gán cho 4 Hình & 22 Bảng;
     đặt TOC \t "CaptionHinh,1" \h \z \u và TOC \t "CaptionBang,1" \h \z \u (w:dirty="true").
  2. Sửa tiêu đề Mục 2.3.3 & 2.3.4; sửa mốc 39/39 (GĐ1) vs 41/41 (GĐ6) ở Kế hoạch thực hiện;
     sửa "ĐH CÔNG NGHỆ KỸ THUẬT TP. HCM" -> "TRƯỜNG ĐH CÔNG NGHỆ KỸ THUẬT TP. HCM" (9.5pt) ở 2 Phiếu nhận xét.
  3. Thay ảnh Hình 2.1 (rId14) bằng bản vẽ 300 DPI mới (mũi tên nét liền + nhánh Top-2 Gists C6 + Sinh câu trả lời & Ghi log).
  4. Gỡ toàn bộ in đậm ở Mục 6 Bố cục báo cáo; rút gọn Phần 3 Kết luận còn đúng 2 câu ngắn/RQ;
     tiết chế 2 cụm từ còn sót; chuyển toàn bộ K_min thô trong bảng sang subscript thật;
     sửa Acc / 100 Prompt Tok ở ghi chú Bảng 4.1 & temperature = 0,0 ở Phụ lục A;
     đặt page_break_before=True cho caption Bảng 4.1; đồng nhất thụt lề bullet Mục 2.3.3.
"""

from __future__ import annotations

import os
import re
import shutil
import sys
from copy import deepcopy
from typing import Any, List, Optional, Tuple

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from lxml import etree

sys.stdout.reconfigure(encoding="utf-8")

TARGET = r"C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx"
BACKUP = r"C:\ncTLCN\draft_v2\22110366_BACKUP_BEFORE_PHASE5_FINAL.docx"
FIG_2_1 = r"C:\ncTLCN\draft_v2\figures\fig_2_1_architecture_v3.png"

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


def replace_in_p_safe(p_el, old: str, new: str) -> int:
    if not old or old == new:
        return 0
    count = 0
    for r in xp(p_el, "./w:r"):
        for t in xp(r, "./w:t"):
            txt = t.text or ""
            if old in txt:
                set_t_text(t, txt.replace(old, new))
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


def strip_seq_fields_from_p(p_el) -> int:
    """Remove all complex field runs belonging to SEQ Hình / SEQ Bảng from a caption paragraph."""
    children = list(p_el)
    removed = 0
    in_field = False
    field_nodes = []
    for ch in children:
        if etree.QName(ch).localname != "r":
            continue
        fcs = xp(ch, "./w:fldChar/@w:fldCharType")
        if "begin" in fcs:
            in_field = True
            field_nodes = [ch]
        elif in_field:
            field_nodes.append(ch)
            if "end" in fcs:
                # Check if this field is a SEQ field
                instr = "".join("".join(xp(n, "./w:instrText/text()")) for n in field_nodes)
                if "SEQ" in instr:
                    for n in field_nodes:
                        if n.getparent() is not None:
                            n.getparent().remove(n)
                    removed += 1
                in_field = False
                field_nodes = []
    return removed


def ensure_caption_style(doc, style_name: str, italic: bool = False):
    if style_name in [s.name for s in doc.styles]:
        return doc.styles[style_name]
    st = doc.styles.add_style(style_name, WD_STYLE_TYPE.PARAGRAPH)
    if "Caption" in [s.name for s in doc.styles]:
        st.base_style = doc.styles["Caption"]
    # Keep Times New Roman black, clean centering
    st.font.name = "Times New Roman"
    st.font.bold = True
    st.font.italic = italic
    return st


def find_para(doc, substr: str, style_prefix: Optional[str] = None) -> int:
    for i, p in enumerate(doc.paragraphs):
        if style_prefix and not p.style.name.startswith(style_prefix):
            continue
        ft = "".join(xp(p._p, ".//w:t/text() | .//m:t/text()"))
        if substr in ft:
            return i
    raise ValueError(f"Paragraph not found: {substr!r}")


def main():
    if not os.path.exists(BACKUP):
        shutil.copy2(TARGET, BACKUP)
        print(f"[BACKUP] Created {BACKUP} ({os.path.getsize(BACKUP):,} bytes)")
    else:
        print(f"[BACKUP] Using existing {BACKUP} ({os.path.getsize(BACKUP):,} bytes)")

    doc = Document(BACKUP)
    ref_p = doc.paragraphs[find_para(doc, "Để hoàn thành mục tiêu")]
    ref_rPr = deepcopy(ref_p._p.find(W + "r").find(W + "rPr"))
    stats = {}

    # =========================================================================
    # ITEM 1 — XÓA SẠCH SEQ FIELDS, TẠO STYLE CaptionHinh & CaptionBang + TOC \t
    # =========================================================================
    ensure_caption_style(doc, "CaptionHinh", italic=True)
    ensure_caption_style(doc, "CaptionBang", italic=False)

    seq_removed = 0
    hinh_styled = 0
    bang_styled = 0
    for i, p in enumerate(doc.paragraphs):
        seq_removed += strip_seq_fields_from_p(p._p)
        if i < 175:
            continue
        t = p.text.strip()
        if re.match(r"^Hình \d+\.\d+\.", t):
            p.style = doc.styles["CaptionHinh"]
            hinh_styled += 1
        elif re.match(r"^Bảng (\d+\.\d+|PL\.[A-Z0-9]+)\.", t):
            p.style = doc.styles["CaptionBang"]
            bang_styled += 1

    # Update TOF fields at DANH MỤC HÌNH ẢNH and DANH MỤC BẢNG BIỂU to TOC \t "CaptionHinh,1" / "CaptionBang,1"
    tof_updated = 0
    for it in xp(doc.element, "//w:instrText"):
        if not it.text:
            continue
        if 'TOC \\c "Hình"' in it.text:
            it.text = ' TOC \\t "CaptionHinh,1" \\h \\z \\u '
            tof_updated += 1
        elif 'TOC \\c "Bảng"' in it.text:
            it.text = ' TOC \\t "CaptionBang,1" \\h \\z \\u '
            tof_updated += 1
    stats["item1_seq_removed"] = seq_removed
    stats["item1_CaptionHinh_assigned"] = hinh_styled
    stats["item1_CaptionBang_assigned"] = bang_styled
    stats["item1_tof_fields_updated"] = tof_updated

    # =========================================================================
    # ITEM 2 — TIÊU ĐỀ 2.3.3, 2.3.4, MỐC 39/39 vs 41/41 ĐỀ CƯƠNG, PHIẾU NHẬN XÉT
    # =========================================================================
    i_233 = find_para(doc, "2.3.3. Bước B3:", style_prefix="Heading")
    set_para_rich(doc.paragraphs[i_233]._p, "2.3.3. Bước B3: Trọng tài LLM nhỏ cho các trường hợp mơ hồ (TA-ARE)", ref_rPr)

    i_234 = find_para(doc, "2.3.4. Bước B4:", style_prefix="Heading")
    set_para_rich(doc.paragraphs[i_234]._p, "2.3.4. Bước B4: Truy xuất, cắt thích ứng (Adaptive-k) và ghi nhận nhật ký thực thi", ref_rPr)

    # Kế hoạch thực hiện (Table 2): GĐ1 -> 39/39 unit tests, GĐ6 -> bổ sung Single-Pass, 41/41, Controlled Probe
    t2 = doc.tables[2]
    for r in t2.rows:
        if "Giai đoạn 1" in r.cells[0].text:
            for cp in r.cells[2].paragraphs:
                replace_in_p_safe(cp._p, "41/41 unit tests", "39/39 unit tests")
        if "Giai đoạn 6" in r.cells[0].text:
            cp = r.cells[2].paragraphs[0]
            set_para_rich(
                cp._p,
                "Khắc phục lỗi cắt hai lượt sang Single-Pass, nâng bộ kiểm thử lên 41/41, bổ sung Controlled Empirical Probe, kiểm toán toàn diện số liệu/trích dẫn và hoàn thiện báo cáo theo quy chuẩn Khoa CNTT – HCMUTE.",
                ref_rPr,
            )
            # Keep 9.5pt font size matching table
            for run in xp(cp._p, ".//w:r"):
                rPr = run.find(W + "rPr")
                for tag in ("sz", "szCs"):
                    for old_s in rPr.findall(W + tag):
                        rPr.remove(old_s)
                    s = OxmlElement(f"w:{tag}")
                    s.set(W + "val", "19")
                    rPr.append(s)

    # Phiếu nhận xét GVHD & GVPB (T0, T1): ĐH CÔNG NGHỆ -> TRƯỜNG ĐH CÔNG NGHỆ (9.5pt, 7.6cm + 7.9cm)
    c_truong = 0
    for ti in (0, 1):
        tbl = doc.tables[ti]
        for cell in tbl.rows[0].cells:
            for cp in cell.paragraphs:
                if "TRƯỜNG ĐH CÔNG NGHỆ" not in cp.text:
                    c_truong += replace_in_p_safe(cp._p, "ĐH CÔNG NGHỆ KỸ THUẬT TP. HCM", "TRƯỜNG ĐH CÔNG NGHỆ KỸ THUẬT TP. HCM")
                for run in xp(cp._p, ".//w:r"):
                    rPr = run.find(W + "rPr")
                    if rPr is None:
                        rPr = OxmlElement("w:rPr")
                        run.insert(0, rPr)
                    for tag in ("sz", "szCs"):
                        for old_s in rPr.findall(W + tag):
                            rPr.remove(old_s)
                        s = OxmlElement(f"w:{tag}")
                        s.set(W + "val", "19")  # 9.5 pt -> fits cleanly on 1 line!
                        rPr.append(s)
        # Widen left col slightly to 7.7 cm, right col 7.8 cm (total 15.5 cm)
        w_tw = [int(round(7.7 * 567)), int(round(7.8 * 567))]
        old_grid = tbl._tbl.find(W + "tblGrid")
        if old_grid is not None:
            tbl._tbl.remove(old_grid)
        ng = OxmlElement("w:tblGrid")
        for wv in w_tw:
            gc = OxmlElement("w:gridCol")
            gc.set(W + "w", str(wv))
            ng.append(gc)
        tbl._tbl.find(W + "tblPr").addnext(ng)
        for ci, cell in enumerate(tbl.rows[0].cells):
            tcPr = cell._tc.find(W + "tcPr")
            for old_cw in tcPr.findall(W + "tcW"):
                tcPr.remove(old_cw)
            tcW = OxmlElement("w:tcW")
            tcW.set(W + "w", str(w_tw[ci]))
            tcW.set(W + "type", "dxa")
            tcPr.append(tcW)
    stats["item2_truong_dh_updated"] = c_truong

    # =========================================================================
    # ITEM 3 — THAY ẢNH HÌNH 2.1 MỚI (rId14)
    # =========================================================================
    with open(FIG_2_1, "rb") as f:
        doc.part.rels["rId14"].target_part._blob = f.read()
    stats["item3_fig21_replaced"] = "rId14 <- fig_2_1_architecture_v3.png"

    # =========================================================================
    # ITEM 4 — MỤC 6 GỠ IN ĐẬM, RÚT GỌN KẾT LUẬN, TIẾT CHẾ, K_MIN BẢNG, BỐ CỤC
    # =========================================================================
    # 4a. Mục 6 Bố cục báo cáo: gỡ toàn bộ bold ở các dòng gạch đầu dòng
    i_m6 = find_para(doc, "6. Bố cục báo cáo", style_prefix="Heading")
    c_m6_bold = 0
    for j in range(i_m6 + 1, i_m6 + 12):
        if j >= len(doc.paragraphs) or doc.paragraphs[j].style.name.startswith("Heading"):
            break
        for r in xp(doc.paragraphs[j]._p, ".//w:r"):
            rPr = r.find(W + "rPr")
            if rPr is not None:
                for b in rPr.findall(W + "b") + rPr.findall(W + "bCs"):
                    rPr.remove(b)
                    c_m6_bold += 1
    stats["item4_m6_bold_cleared"] = c_m6_bold

    # 4b. Rút gọn Phần 3 — 1. Kết luận (mỗi RQ đúng 2 câu ngắn gọn, bỏ "giữ cực tối ưu")
    i_kl = find_para(doc, "Kết luận", style_prefix="Heading")
    set_para_rich(
        doc.paragraphs[i_kl + 1]._p,
        "Tiểu luận đã thiết kế, cài đặt và đánh giá kiến trúc Dual-Memory tích hợp Retrieval Gating hai tầng (V3) ở chế độ không huấn luyện lại trên tập phát triển Dev và hai lát cắt kiểm thử độc lập (N = 1.782 và N = 400 OOD), kèm 41/41 bài kiểm thử đạt. Kết quả đối chiếu bốn câu hỏi nghiên cứu được tóm lược như sau:",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_kl + 2]._p,
        "Về RQ1: Trên Lát cắt 1, cấu hình C5/C6 bản Single-Pass (K_{min} = 3) đạt hiệu suất chi phí cao nhất toàn hệ thống (12,25–12,27 Acc / 100 Prompt Tok), vượt C1 (+6,45%) và tương đương thống kê với C4 (p = 0,08443) trong khi cắt giảm 21,4% prompt tokens. So với Always Top-5 (C2), C5 đánh đổi 3,37 điểm phần trăm độ chính xác để tiết kiệm 36,6% prompt tokens nhờ sự kết hợp giữa cắt đuôi Adaptive-k và quyết định SKIP.",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_kl + 3]._p,
        "Về RQ2: Trên nhóm truy vấn mơ hồ và nghi ngờ ảo ảnh điểm số, cơ chế hai tầng giúp C5 vượt có ý nghĩa thống kê so với ngưỡng đơn C4 trên cả hai lát cắt (35,24% so với 21,43% ở Lát cắt 1; 30,23% so với 0,00% ở Lát cắt 2). Thực nghiệm đối chứng đồng bộ tiếng Anh cho prompt Tầng 2 cũng giảm 27,27% phụ phí token ở Lát cắt 2 và giảm False Negative ở Lát cắt 1 từ 8 xuống 2 ca.",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_kl + 4]._p,
        "Về RQ3: Khi áp dụng nguyên bộ tham số đóng băng sang Lát cắt 2 OOD, lưu lượng Tầng 2 ổn định ở 10,75% (≤ 15%) và C5/C6 đạt độ chính xác tương đương C4 (29,70% so với 31,23%, p = 0,51896) nhưng tiết kiệm 20,5% prompt tokens. Ngược lại, C1 suy giảm mạnh xuống còn 4,26%, khẳng định hiện tượng suy thoái chú ý trên ngữ cảnh dài của Liu et al. [[3]].",
        ref_rPr,
    )
    set_para_rich(
        doc.paragraphs[i_kl + 5]._p,
        "Về RQ4: Thí nghiệm trên tập Dev cho thấy ngưỡng tích lũy khối lượng điểm số của Bonifazi et al. [[23]] không vượt trội sàn K_{min} do phân bố cosine phẳng của Bi-encoder. Cấu hình C9 (K_{min} = 6, N = 20) trên Lát cắt 1 đạt 41,43% và san lấp khoảng cách với C2 (p = 0,15422), nhưng tiêu thụ nhiều hơn C2 14,8% tổng tokens, qua đó cho thấy hai lựa chọn đánh đổi rõ nét giữa tiết kiệm tài nguyên (C5/C6) và tối đa hóa độ chính xác (C9).",
        ref_rPr,
    )

    # 4c. Tiết chế 2 cụm từ còn sót
    c_mod = 0
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                for cp in c.paragraphs:
                    c_mod += replace_in_p_safe(cp._p, "C5 thắng C1 áp đảo", "C5 cao hơn C1 có ý nghĩa")
    for p in doc.paragraphs:
        c_mod += replace_in_p_safe(p._p, "khắc phục dứt điểm", "khắc phục hoàn toàn")
    stats["item4_two_phrases_moderated"] = c_mod

    # 4d. Chuyển toàn bộ K_min thô trong TẤT CẢ các bảng sang K + subscript min
    c_tbl_kmin = 0
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                for cp in c.paragraphs:
                    if "K_min" in cp.text:
                        c_tbl_kmin += replace_with_subscript_in_p(cp._p, "K_min", "K", "min")
    stats["item4_table_kmin_subscript"] = c_tbl_kmin

    # 4e. Ghi chú Bảng 4.1: "Acc / 100 Tok" -> "Acc / 100 Prompt Tok" & Phụ lục A: "temperature = 0.0" -> "temperature = 0,0"
    c_note_tok = 0
    c_temp_vn = 0
    for p in doc.paragraphs:
        c_note_tok += replace_in_p_safe(p._p, "Giá trị Acc / 100 Tok được tính", "Giá trị Acc / 100 Prompt Tok và Acc / 100 Total Tok được tính")
        c_temp_vn += replace_in_p_safe(p._p, "temperature = 0.0", "temperature = 0,0")
        c_temp_vn += replace_in_p_safe(p._p, "T = 0.0", "T = 0,0")
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                for cp in c.paragraphs:
                    c_temp_vn += replace_in_p_safe(cp._p, "temperature = 0.0", "temperature = 0,0")
                    c_temp_vn += replace_in_p_safe(cp._p, "T=0.0", "T=0,0")
    stats["item4_b41_note_tok"] = c_note_tok
    stats["item4_temp_comma"] = c_temp_vn

    # 4f. Đặt page_break_before = True cho caption Bảng 4.1. để toàn bộ Bảng 4.1 nằm trọn trên 1 trang
    i_b41_cap = find_para(doc, "Bảng 4.1. Kết quả thực nghiệm chính thức Lát cắt 1")
    pPr_41 = doc.paragraphs[i_b41_cap]._p.find(W + "pPr")
    if pPr_41 is None:
        pPr_41 = OxmlElement("w:pPr")
        doc.paragraphs[i_b41_cap]._p.insert(0, pPr_41)
    for old_pbb in pPr_41.findall(W + "pageBreakBefore"):
        pPr_41.remove(old_pbb)
    pPr_41.append(OxmlElement("w:pageBreakBefore"))
    if pPr_41.find(W + "keepNext") is None:
        pPr_41.append(OxmlElement("w:keepNext"))
    stats["item4_b41_page_break"] = True

    # 4g. Chuẩn hóa thụt lề danh sách bullet ở Mục 2.3.3 khớp với danh sách bullet Chương 2 (left=720, hanging=360)
    c_233_ind = 0
    for j in range(i_233 + 2, i_233 + 5):
        p_el = doc.paragraphs[j]._p
        pPr = p_el.find(W + "pPr")
        if pPr is None:
            pPr = OxmlElement("w:pPr")
            p_el.insert(0, pPr)
        for old_ind in pPr.findall(W + "ind"):
            pPr.remove(old_ind)
        ind = OxmlElement("w:ind")
        ind.set(W + "left", "720")
        ind.set(W + "hanging", "360")
        pPr.append(ind)
        c_233_ind += 1
    stats["item4_233_bullets_aligned"] = c_233_ind

    # Save
    doc.save(TARGET)

    # Verify
    doc2 = Document(TARGET)
    root2 = doc2.element
    n_bms = len([n for n in xp(root2, "//w:bookmarkStart/@w:name") if n.startswith("ref_")])
    n_hls = len([a for a in xp(root2, "//w:hyperlink/@w:anchor") if a.startswith("ref_")])
    n_draw = len(xp(root2, ".//w:drawing"))
    n_seq_left = sum(1 for it in xp(root2, "//w:instrText") if it.text and "SEQ" in it.text)
    all_tbl = "\n".join("".join(xp(c._tc, ".//w:t/text() | .//m:t/text()")) for t in doc2.tables for r in t.rows for c in r.cells)

    print(f"[SAVED] {TARGET} ({os.path.getsize(TARGET):,} bytes)")
    print(f"[VERIFY] Valid docx reopened! paragraphs={len(doc2.paragraphs)}, tables={len(doc2.tables)}, drawings={n_draw}, bookmarks={n_bms}/27, hyperlinks={n_hls}")
    print(f"[VERIFY] Remaining SEQ fields = {n_seq_left} (must be 0)")
    print(f"[VERIFY] Remaining raw 'K_min' in tables = {all_tbl.count('K_min')}")
    for k, v in stats.items():
        print(f"  {k:32s}: {v}")


if __name__ == "__main__":
    main()
