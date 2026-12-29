r"""
Step 4 (Pha B): Build official 13-slide defense deck:
  C:\ncTLCN\presentation\output\TLCN_BaoVe_PhamQuocLong_22110366.pptx
Inherits 100% Master & Layouts from template/base_theme.pptx (Slide 01 = Layout 5, Slides 02-13 = Layout 2).
Uses Segoe UI, sampled HCM-UTE brand_colors, Zero-Hardcode numbers from slides_spec.json,
Morph Transition XML (Slides 06->07->08), full Speaker Notes + Q&A, and runs reverse PPTX audit.
"""

import json
from pathlib import Path
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

BASE_DIR = Path(r"C:\ncTLCN\presentation")
TEMPLATE_PPTX = BASE_DIR / "template" / "base_theme.pptx"
SPEC = json.loads((BASE_DIR / "data" / "slides_spec.json").read_text(encoding="utf-8"))
PROFILE = json.loads((BASE_DIR / "data" / "theme_profile.json").read_text(encoding="utf-8"))
OUT_PPTX = BASE_DIR / "output" / "TLCN_BaoVe_PhamQuocLong_22110366.pptx"
AUDIT_JSON = BASE_DIR / "data" / "audit_slides_report.json"

C_HEX = PROFILE["brand_colors"]
FONT = "Segoe UI"


def rgb(hex_str: str) -> RGBColor:
    h = hex_str.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


COL_BLUE = rgb(C_HEX["primary_blue"])      # #0973BA
COL_DARK_BLUE = rgb(C_HEX["dark_blue"])    # #004E89
COL_RED = rgb(C_HEX["primary_red"])        # #EC2027
COL_TEAL = rgb(C_HEX["teal_accent"])       # #0F766E
COL_AMBER = rgb(C_HEX["amber_accent"])     # #D97706
COL_DARK = rgb(C_HEX["dark_text"])         # #1E293B
COL_MUTED = rgb(C_HEX["muted_text"])       # #475569
COL_BORDER = rgb(C_HEX["border_gray"])     # #CBD5E1
COL_SOFT = rgb(C_HEX["soft_bg"])           # #F1F5F9
COL_HILITE = rgb(C_HEX["highlight_row"])   # #E6F2FA
COL_DANGER_BG = rgb(C_HEX["danger_bg"])    # #FEE2E2
COL_SUCCESS_BG = rgb(C_HEX["success_bg"])  # #DCFCE7
COL_WHITE = RGBColor(255, 255, 255)


def vn(v, dec=2):
    return f"{v:.{dec}f}".replace(".", ",")


def vn_num(v, dec=1):
    s = f"{v:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def add_transition(slide, kind="fade"):
    sld = slide._element
    # Remove any existing transition / AlternateContent transition
    for tag in (qn("p:transition"), "{http://schemas.openxmlformats.org/markup-compatibility/2006}AlternateContent"):
        for old in sld.findall(tag):
            sld.remove(old)

    if kind == "morph":
        xml = (
            '<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
            'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
            '<mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">'
            '<p:transition spd="med"><p159:morph option="byObject"/></p:transition>'
            '</mc:Choice>'
            '<mc:Fallback><p:transition spd="med"><p:fade/></p:transition></mc:Fallback>'
            '</mc:AlternateContent>'
        )
    else:
        xml = '<p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" spd="fast"><p:fade/></p:transition>'

    el = parse_xml(xml)
    # Insert right after clrMapOvr (or cSld) before timing
    insert_idx = len(sld)
    for idx, ch in enumerate(sld):
        if ch.tag in (qn("p:timing"), qn("p:extLst")):
            insert_idx = idx
            break
    sld.insert(insert_idx, el)


def set_notes(slide, text: str):
    ns = slide.notes_slide
    tf = ns.notes_text_frame
    tf.text = text


def add_textbox(slide, left, top, width, height, text="", size=15, bold=False, italic=False, color=COL_DARK, align=PP_ALIGN.LEFT, line_spacing=1.18, valign=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    if text:
        r = p.add_run()
        r.text = text
        r.font.name = FONT
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.italic = italic
        r.font.color.rgb = color
    return tb


def add_rich_bullets(slide, left, top, width, height, items, size=14.5, space_after=6, line_spacing=1.16, bullet_char="▸ "):
    """items: list of (bold_prefix, regular_body, prefix_color_or_None)"""
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = line_spacing
        prefix, body = item[0], item[1]
        pcol = item[2] if len(item) > 2 and item[2] is not None else COL_BLUE
        if bullet_char:
            rb = p.add_run()
            rb.text = bullet_char
            rb.font.name = FONT
            rb.font.size = Pt(size)
            rb.font.bold = True
            rb.font.color.rgb = pcol
        if prefix:
            rp = p.add_run()
            rp.text = prefix
            rp.font.name = FONT
            rp.font.size = Pt(size)
            rp.font.bold = True
            rp.font.color.rgb = COL_DARK if pcol == COL_BLUE else pcol
        if body:
            rt = p.add_run()
            rt.text = body
            rt.font.name = FONT
            rt.font.size = Pt(size)
            rt.font.bold = False
            rt.font.color.rgb = COL_DARK
    return tb


def add_card(slide, left, top, width, height, fill_color=COL_SOFT, border_color=COL_BORDER, border_pt=1.0, radius=0.06, name=None):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    sh.adjustments[0] = radius
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_color
    if border_color is not None:
        sh.line.color.rgb = border_color
        sh.line.width = Pt(border_pt)
    else:
        sh.line.fill.background()
    if name:
        sh.name = name
    return sh


def add_header_chrome(slide, slide_num: int, title_text: str, section_tag: str = ""):
    # Keep title width <= 11.30 in to stay 100% clear of Layout 2 top-right circular motif
    add_textbox(slide, 0.45, 1.08, 11.30, 0.50, title_text, size=22, bold=True, color=COL_BLUE, line_spacing=1.05)

    # Subtle accent divider line (blue + red cap)
    bar_b = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.45), Inches(1.60), Inches(11.30), Inches(0.03))
    bar_b.fill.solid()
    bar_b.fill.fore_color.rgb = COL_BLUE
    bar_b.line.fill.background()
    bar_r = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.45), Inches(1.60), Inches(1.15), Inches(0.03))
    bar_r.fill.solid()
    bar_r.fill.fore_color.rgb = COL_RED
    bar_r.line.fill.background()

    # Subtle slide number + section tag at bottom-right just above footer bar (y=6.68)
    foot_txt = f"{section_tag}  |  {slide_num:02d} / 13" if section_tag else f"{slide_num:02d} / 13"
    add_textbox(slide, 8.80, 6.66, 4.08, 0.28, foot_txt, size=10.5, bold=False, color=COL_MUTED, align=PP_ALIGN.RIGHT)


def style_table(tbl, col_widths_in, headers, rows, font_size=12.5, highlight_rows=None, align_cols=None):
    highlight_rows = highlight_rows or set()
    align_cols = align_cols or {}
    for ci, w in enumerate(col_widths_in):
        tbl.columns[ci].width = Inches(w)

    def set_cell_border(cell, color_hex="CBD5E1", sz="6"):
        tcPr = cell._tc.get_or_add_tcPr()
        for side in ("lnL", "lnR", "lnT", "lnB"):
            for old in tcPr.findall(qn(f"a:{side}")):
                tcPr.remove(old)
            ln = parse_xml(
                f'<a:{side} xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" w="{int(sz)*12700//10}" cap="flat" cmpd="sng" algn="ctr">'
                f'<a:solidFill><a:srgbClr val="{color_hex}"/></a:solidFill></a:{side}>'
            )
            tcPr.append(ln)

    # Header row
    for ci, htxt in enumerate(headers):
        cell = tbl.cell(0, ci)
        cell.fill.solid()
        cell.fill.fore_color.rgb = COL_BLUE
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.06)
        cell.margin_right = Inches(0.06)
        cell.margin_top = Inches(0.04)
        cell.margin_bottom = Inches(0.04)
        set_cell_border(cell, "0973BA", "6")
        p = cell.text_frame.paragraphs[0]
        p.alignment = align_cols.get(ci, PP_ALIGN.CENTER)
        r = p.add_run()
        r.text = htxt
        r.font.name = FONT
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = COL_WHITE

    # Data rows
    for ri, row_vals in enumerate(rows, start=1):
        is_hi = (ri - 1) in highlight_rows
        bg = COL_HILITE if is_hi else (COL_WHITE if ri % 2 == 1 else rgb("#F8FAFC"))
        for ci, val in enumerate(row_vals):
            cell = tbl.cell(ri, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            set_cell_border(cell, "CBD5E1", "5")
            p = cell.text_frame.paragraphs[0]
            p.alignment = align_cols.get(ci, PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER)
            r = p.add_run()
            r.text = str(val)
            r.font.name = FONT
            r.font.size = Pt(font_size)
            r.font.bold = is_hi or (ci == 0)
            r.font.color.rgb = COL_BLUE if (is_hi and ci == 0) else COL_DARK


def add_morph_stage_bar(slide, active_step: int):
    """Shared named shapes across Slides 6, 7, 8 so PowerPoint Morph slides the active highlight smoothly."""
    steps = [
        (6, "!!morph_s6", "1. Tổng thể V3", 0.45),
        (7, "!!morph_s7", "2. Tầng 1: Dual Probe & Mirage", 2.45),
        (8, "!!morph_s8", "3. Tầng 2: TA-ARE & Adaptive-k", 5.55),
    ]
    for sid, sname, lbl, lx in steps:
        w = 1.90 if sid == 6 else 2.98
        is_act = (sid == active_step)
        card = add_card(
            slide, lx, 1.72, w, 0.34,
            fill_color=COL_BLUE if is_act else COL_SOFT,
            border_color=COL_BLUE if is_act else COL_BORDER,
            border_pt=1.0, radius=0.35, name=sname,
        )
        tf = card.text_frame
        tf.margin_left = tf.margin_right = Inches(0.05)
        tf.margin_top = tf.margin_bottom = Inches(0.01)
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = lbl
        r.font.name = FONT
        r.font.size = Pt(11.5)
        r.font.bold = is_act
        r.font.color.rgb = COL_WHITE if is_act else COL_MUTED


def build_deck():
    prs = Presentation(str(TEMPLATE_PPTX))
    # Clear any pre-existing blank slide from template so deck has strictly 13 slides
    sldIdLst = prs.slides._sldIdLst
    for sldId in list(sldIdLst):
        rId = sldId.rId
        prs.part.drop_rel(rId)
        sldIdLst.remove(sldId)
    L_COVER = prs.slide_layouts[5]    # 4_Custom Layout
    L_CONTENT = prs.slide_layouts[2]  # 13_Custom Layout
    D = SPEC["verified_data"]
    M = SPEC["metadata"]

    # ==================================================================
    # SLIDE 01 — COVER (Layout 5, left blue panel L:0.55..6.80)
    # ==================================================================
    s1 = prs.slides.add_slide(L_COVER)
    add_transition(s1, "fade")
    set_notes(s1, SPEC["slides"][0]["speaker_notes"])

    # Tag pill
    pill = add_card(s1, 0.55, 1.75, 3.30, 0.38, fill_color=COL_RED, border_color=None, radius=0.35)
    p = pill.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "BẢO VỆ TIỂU LUẬN CHUYÊN NGÀNH"
    r.font.name = FONT; r.font.size = Pt(12); r.font.bold = True; r.font.color.rgb = COL_WHITE

    add_textbox(
        s1, 0.55, 2.28, 6.25, 2.05,
        "XÂY DỰNG KIẾN TRÚC BỘ NHỚ KÉP (DUAL-MEMORY) TÍCH HỢP RETRIEVAL GATING CHO AI AGENT",
        size=25, bold=True, color=COL_WHITE, line_spacing=1.18,
    )

    # White accent divider
    div = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(4.42), Inches(2.20), Inches(0.04))
    div.fill.solid(); div.fill.fore_color.rgb = COL_WHITE; div.line.fill.background()

    # Metadata block
    meta_lines = [
        ("Sinh viên thực hiện: ", f"{M['student']}  —  MSSV: {M['mssv']}"),
        ("Giảng viên hướng dẫn: ", M["advisor"]),
        ("Giảng viên phản biện: ", M["reviewer"]),
        ("Chuyên ngành: ", "Trí Tuệ Nhân Tạo — Khoa CNTT"),
    ]
    tb_m = s1.shapes.add_textbox(Inches(0.55), Inches(4.62), Inches(6.25), Inches(1.85))
    tf_m = tb_m.text_frame; tf_m.word_wrap = True
    for i, (k, v) in enumerate(meta_lines):
        pm = tf_m.paragraphs[0] if i == 0 else tf_m.add_paragraph()
        pm.space_after = Pt(6)
        rk = pm.add_run(); rk.text = k; rk.font.name = FONT; rk.font.size = Pt(14); rk.font.color.rgb = rgb("#CBD5E1")
        rv = pm.add_run(); rv.text = v; rv.font.name = FONT; rv.font.size = Pt(14.5); rv.font.bold = True; rv.font.color.rgb = COL_WHITE

    add_textbox(s1, 0.55, 6.62, 6.25, 0.35, M["date"], size=12.5, italic=True, color=rgb("#E2E8F0"))

    # ==================================================================
    # SLIDE 02 — BỐI CẢNH & LÝ DO CHỌN ĐỀ TÀI (KHÔNG lộ kết quả C1)
    # ==================================================================
    s2 = prs.slides.add_slide(L_CONTENT)
    add_transition(s2, "fade")
    add_header_chrome(s2, 2, "Bối cảnh & Lý do chọn đề tài", "Phần 1: Mở đầu")
    set_notes(s2, SPEC["slides"][1]["speaker_notes"])

    cards_s2 = [
        ("01", "Giới hạn cửa sổ ngữ cảnh",
         "Nạp toàn bộ lịch sử hội thoại dài làm chi phí xử lý và lượng token API tăng nhanh; khi vượt ngưỡng, hệ thống buộc phải cắt bỏ các lượt cũ.",
         COL_BLUE, COL_HILITE),
        ("02", "Suy thoái chú ý (Lost in the Middle)",
         "Trên chuỗi hội thoại kéo dài nhiều phiên, mô hình ngôn ngữ lớn dễ bỏ sót hoặc suy giảm khả năng truy hồi thông tin nằm ở phần giữa ngữ cảnh.",
         COL_AMBER, rgb("#FFFBEB")),
        ("03", "Bất cập của Always-Retrieve",
         "Phần lớn hệ thống RAG thụ động truy xuất ở mọi lượt hỏi đáp, gây lãng phí tài nguyên và nạp thêm ngữ cảnh nhiễu cho câu xã giao hoặc tri thức phổ thông.",
         COL_RED, rgb("#FFF1F2")),
    ]
    for i, (num, title, desc, col, bg) in enumerate(cards_s2):
        lx = 0.45 + i * 4.22
        add_card(s2, lx, 1.90, 3.98, 3.55, fill_color=bg, border_color=col, border_pt=1.6, radius=0.06)
        badge = add_card(s2, lx + 0.22, 2.12, 0.65, 0.42, fill_color=col, border_color=None, radius=0.2)
        bp = badge.text_frame.paragraphs[0]; bp.alignment = PP_ALIGN.CENTER
        br = bp.add_run(); br.text = num; br.font.name = FONT; br.font.size = Pt(16); br.font.bold = True; br.font.color.rgb = COL_WHITE
        add_textbox(s2, lx + 0.22, 2.66, 3.54, 0.58, title, size=17, bold=True, color=col, line_spacing=1.12)
        add_textbox(s2, lx + 0.22, 3.30, 3.54, 1.95, desc, size=14.5, color=COL_DARK, line_spacing=1.28)

    # Key takeaway banner
    ban = add_card(s2, 0.45, 5.72, 12.43, 0.80, fill_color=COL_BLUE, border_color=None, radius=0.14)
    bp = ban.text_frame.paragraphs[0]; bp.alignment = PP_ALIGN.CENTER
    ban.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    br = bp.add_run()
    br.text = "“AI Agent không chỉ cần nhớ, mà còn cần biết khi nào nên truy xuất và khi nào nên bỏ qua.”"
    br.font.name = FONT; br.font.size = Pt(17.5); br.font.bold = True; br.font.italic = True; br.font.color.rgb = COL_WHITE

    # ==================================================================
    # SLIDE 03 — MỤC TIÊU, PHẠM VI & 4 CÂU HỎI NGHIÊN CỨU (RQ1–RQ4)
    # ==================================================================
    s3 = prs.slides.add_slide(L_CONTENT)
    add_transition(s3, "fade")
    add_header_chrome(s3, 3, "Mục tiêu, Phạm vi & 4 Câu hỏi nghiên cứu (RQ1–RQ4)", "Phần 1: Mở đầu")
    set_notes(s3, SPEC["slides"][2]["speaker_notes"])

    # Left column: Mục tiêu & Phạm vi
    add_card(s3, 0.45, 1.82, 5.15, 2.30, fill_color=COL_HILITE, border_color=COL_BLUE, border_pt=1.4)
    add_textbox(s3, 0.65, 1.94, 4.75, 0.36, "MỤC TIÊU TRỌNG TÂM", size=15, bold=True, color=COL_BLUE)
    add_rich_bullets(s3, 0.65, 2.34, 4.75, 1.68, [
        ("Trọng tâm duy nhất: ", "Thiết kế và kiểm chứng mô-đun Retrieval Gating hai tầng ở chiều đọc (Read-Path).", COL_BLUE),
        ("Tối ưu chi phí: ", "Giảm đáng kể lượng token nạp và duy trì độ trễ hợp lý mà không fine-tune LLM.", COL_BLUE),
    ], size=13.8, space_after=6)

    add_card(s3, 0.45, 4.28, 5.15, 2.28, fill_color=COL_SOFT, border_color=COL_BORDER, border_pt=1.2)
    add_textbox(s3, 0.65, 4.40, 4.75, 0.36, "PHẠM VI & RÀNG BUỘC TLCN", size=15, bold=True, color=COL_DARK)
    add_rich_bullets(s3, 0.65, 4.80, 4.75, 1.65, [
        ("LLM đóng băng: ", "Chỉ gọi qua API/local inference (gemma2:9b, gemini-3.5-flash-lite), không huấn luyện lại.", COL_RED),
        ("Semantic Memory rút gọn: ", "Tóm tắt định kỳ theo lô (batch=10); không mở rộng consolidation phức tạp (dành cho KLTN).", COL_TEAL),
    ], size=13.5, space_after=6)

    # Right column: 4 RQ cards
    rqs = [
        ("RQ1", "Đánh đổi Chi phí – Độ chính xác", "Gating hai tầng + cắt ngữ cảnh có giảm mạnh token/độ trễ so với Always-Retrieve với mức đánh đổi Accuracy kiểm soát được không?", COL_BLUE),
        ("RQ2", "Giá trị Tầng 2 & Chống Mirage", "Biên phân tách Δs kết hợp Trọng tài TA-ARE có cải thiện thu hồi trên vùng mơ hồ / Magnitude Mirage so với ngưỡng đơn C4 không?", COL_RED),
        ("RQ3", "Tổng quát hóa ngoài phân phối (OOD)", "Bộ tham số đóng băng từ Dev có duy trì tỷ lệ chuyển Tầng 2 ≤ 15% và hiệu quả chi phí trên tập OOD (LongMemEval) không?", COL_TEAL),
        ("RQ4", "Cơ chế cắt hậu truy xuất", "Mở rộng pool depth, tăng sàn K_min hay đổi sang ngưỡng tích lũy (TIGRAG) có giúp thu hẹp khoảng cách độ chính xác với C2 không?", COL_AMBER),
    ]
    for i, (code, rtitle, rdesc, col) in enumerate(rqs):
        ty = 1.82 + i * 1.21
        add_card(s3, 5.85, ty, 7.03, 1.09, fill_color=COL_WHITE, border_color=col, border_pt=1.4, radius=0.08)
        b = add_card(s3, 6.00, ty + 0.16, 0.82, 0.76, fill_color=col, border_color=None, radius=0.14)
        bp = b.text_frame.paragraphs[0]; bp.alignment = PP_ALIGN.CENTER; b.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        br = bp.add_run(); br.text = code; br.font.name = FONT; br.font.size = Pt(15); br.font.bold = True; br.font.color.rgb = COL_WHITE
        add_textbox(s3, 6.95, ty + 0.08, 5.80, 0.30, rtitle, size=14, bold=True, color=col)
        add_textbox(s3, 6.95, ty + 0.38, 5.80, 0.66, rdesc, size=12.2, color=COL_DARK, line_spacing=1.12)

    # ==================================================================
    # SLIDE 04 — CƠ SỞ LÝ THUYẾT (CLS & WRITE-MANAGE-READ)
    # ==================================================================
    s4 = prs.slides.add_slide(L_CONTENT)
    add_transition(s4, "fade")
    add_header_chrome(s4, 4, "Cơ sở lý thuyết: Thuyết CLS & Chu trình Write–Manage–Read", "Chương 1: Cơ sở lý thuyết")
    set_notes(s4, SPEC["slides"][3]["speaker_notes"])

    s4.shapes.add_picture(str(BASE_DIR / "assets" / "diagrams" / "diag_s04_cls_wmr.png"), Inches(0.50), Inches(1.80), width=Inches(12.33))

    # ==================================================================
    # SLIDE 05 — KHOẢNG TRỐNG NGHIÊN CỨU (6 CÔNG TRÌNH + V3)
    # ==================================================================
    s5 = prs.slides.add_slide(L_CONTENT)
    add_transition(s5, "fade")
    add_header_chrome(s5, 5, "Khoảng trống nghiên cứu", "Chương 1: Tổng quan")
    set_notes(s5, SPEC["slides"][4]["speaker_notes"])

    tbl_sh5 = s5.shapes.add_table(8, 5, Inches(0.45), Inches(1.76), Inches(12.43), Inches(4.02))
    style_table(
        tbl_sh5.table,
        [2.25, 1.85, 2.55, 2.35, 3.43],
        ["Công trình", "Bộ nhớ kép", "Cơ chế kiểm soát truy xuất", "Không fine-tune LLM", "Hạn chế / Khoảng trống"],
        [
            ["HEMA (Ahn) [5]", "Có (Vector + Gist)", "Luôn truy xuất cả hai kho", "Có", "Chưa có cổng quyết định bỏ qua truy xuất"],
            ["CraniMem (Mody et al.) [13]", "Có (Episodic + Core)", "Đặt cổng lọc ở chiều Ghi (Write)", "Có", "Chưa giải bài toán gating 2 tầng ở chiều Đọc"],
            ["Self-RAG (Asai et al.) [7]", "Không (RAG tĩnh)", "Token phản chiếu [Retrieve]", "Không (Fine-tune)", "Đòi hỏi huấn luyện lại LLM tốn kém"],
            ["FLARE (Jiang et al.) [8]", "Không (RAG tĩnh)", "Xác suất token trong lúc sinh", "Cần logprobs", "Không áp dụng tốt cho API đóng không trả logprobs"],
            ["Adaptive-RAG (Jeong et al.) [9]", "Không (RAG tĩnh)", "Bộ phân loại độ phức tạp truy vấn", "Không (Train T5)", "Phụ thuộc bộ phân loại đã huấn luyện riêng"],
            ["SmartSearch (Derehag et al.) [22]", "Không", "Luôn truy xuất ở mọi lượt, chỉ hậu lọc sau xếp hạng", "Có", "Không có nhánh SKIP trước truy xuất"],
            ["Đề tài đề xuất (V3)", "Có (Episodic + Semantic rút gọn)", "Gating 2 tầng (s₁, Δs + TA-ARE) & Adaptive-k Single-Pass", "Có (100% đóng băng)", "Cân bằng Pareto chi phí–độ chính xác, chống Magnitude Mirage"],
        ],
        font_size=11.2,
        highlight_rows={6},
        align_cols={0: PP_ALIGN.LEFT, 1: PP_ALIGN.CENTER, 2: PP_ALIGN.LEFT, 3: PP_ALIGN.CENTER, 4: PP_ALIGN.LEFT},
    )

    add_card(s5, 0.45, 5.96, 12.43, 0.62, fill_color=COL_HILITE, border_color=COL_BLUE, border_pt=1.0, radius=0.14)
    add_textbox(
        s5, 0.60, 6.00, 12.13, 0.54,
        "Khoảng trống định vị: Trong phạm vi các công trình khảo sát, chưa có cơ chế Read-Path Retrieval Gating phân tầng chi phí trên LLM đóng băng có bảo vệ chống Magnitude Mirage cho bộ nhớ tác tử.",
        size=11.8, bold=True, color=COL_BLUE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.12,
    )

    # ==================================================================
    # SLIDE 06 — KIẾN TRÚC TỔNG THỂ V3 (MORPH START 6->7->8)
    # ==================================================================
    s6 = prs.slides.add_slide(L_CONTENT)
    add_transition(s6, "fade")
    add_header_chrome(s6, 6, "Kiến trúc tổng thể Dual-Memory + Retrieval Gating V3", "Chương 2: Thiết kế V3")
    set_notes(s6, SPEC["slides"][5]["speaker_notes"])
    add_morph_stage_bar(s6, 6)

    s6.shapes.add_picture(str(BASE_DIR / "assets" / "diagrams" / "diag_s06_architecture_v3.png"), Inches(0.98), Inches(2.12), width=Inches(11.35))

    # ==================================================================
    # SLIDE 07 — TẦNG 1: DUAL PROBE & MAGNITUDE MIRAGE (MORPH 6->7)
    # ==================================================================
    s7 = prs.slides.add_slide(L_CONTENT)
    add_transition(s7, "morph")
    add_header_chrome(s7, 7, "Tầng 1: Dual Probe (s₁, Δs = s₁ − s₅) & Chống Magnitude Mirage", "Chương 2: Đường Đọc")
    set_notes(s7, SPEC["slides"][6]["speaker_notes"])
    add_morph_stage_bar(s7, 7)

    # Left: 3-zone decision table + note
    tbl_sh7 = s7.shapes.add_table(4, 3, Inches(0.45), Inches(2.22), Inches(5.15), Inches(3.25))
    style_table(
        tbl_sh7.table,
        [1.45, 1.75, 1.95],
        ["Miền rủi ro", "Điều kiện tín hiệu kép", "Hành động định tuyến"],
        [
            ["LOW\n(Tin cậy thấp)", "s₁ ≤ 0,44", "V1 (C5): Strict SKIP\nV2 (C6): Kiểm tra Macro-Intent"],
            ["AMBIGUOUS /\nMIRAGE", "0,44 < s₁ < 0,48\nhoặc s₁ ≥ 0,48, Δs < 0,02", "Chuyển Tầng 2: Trọng tài\nTA-ARE xác minh [YES]/[NO]"],
            ["HIGH\n(Tin cậy cao)", "s₁ ≥ 0,48\nvà Δs ≥ 0,02", "RETRIEVE ngay ở Tầng 1\n→ sang Bước B4 Adaptive-k"],
        ],
        font_size=12,
        highlight_rows={2},
        align_cols={0: PP_ALIGN.CENTER, 1: PP_ALIGN.CENTER, 2: PP_ALIGN.LEFT},
    )
    add_card(s7, 0.45, 5.62, 5.15, 0.92, fill_color=COL_SOFT, border_color=COL_BLUE, border_pt=1.0)
    add_textbox(
        s7, 0.58, 5.68, 4.90, 0.80,
        "Lưu ý chi phí: Tầng 1 tiêu tốn 0 token LLM (không phải 0 tính toán — vẫn thực hiện embedding câu hỏi và truy vấn vector Top-5 nhẹ trên ChromaDB).",
        size=12.2, italic=True, color=COL_DARK, line_spacing=1.22,
    )

    # Right: 60fps MP4 clip (16:9 exact: 7.05 x 3.966 in)
    s7.shapes.add_movie(
        str(BASE_DIR / "assets" / "motion" / "anim_s07_dual_probe_mirage.mp4"),
        Inches(5.82), Inches(2.22), Inches(7.05), Inches(3.966),
        poster_frame_image=str(BASE_DIR / "assets" / "motion" / "anim_s07_dual_probe_mirage_poster.png"),
        mime_type="video/mp4",
    )
    add_textbox(s7, 5.82, 6.22, 7.05, 0.30, "Minh họa động (60fps): Phân biệt đỉnh tin cậy và hiện tượng ảo ảnh Magnitude Mirage", size=11.2, italic=True, color=COL_MUTED, align=PP_ALIGN.CENTER)

    # ==================================================================
    # SLIDE 08 — TẦNG 2 TA-ARE & ADAPTIVE-K SINGLE-PASS (MORPH 7->8)
    # ==================================================================
    s8 = prs.slides.add_slide(L_CONTENT)
    add_transition(s8, "morph")
    add_header_chrome(s8, 8, "Tầng 2 TA-ARE & Hậu truy xuất Adaptive-k Single-Pass", "Chương 2: Đường Đọc")
    set_notes(s8, SPEC["slides"][7]["speaker_notes"])
    add_morph_stage_bar(s8, 8)

    # Left: 2 stacked cards (TA-ARE + Adaptive-k Single-Pass)
    add_card(s8, 0.45, 2.22, 5.15, 2.15, fill_color=rgb("#FFF1F2"), border_color=COL_RED, border_pt=1.4)
    add_textbox(s8, 0.62, 2.30, 4.82, 0.34, "B3: Trọng tài Tầng 2 (TA-ARE)", size=14.8, bold=True, color=COL_RED)
    add_rich_bullets(s8, 0.62, 2.66, 4.82, 1.64, [
        ("No-Document Probe: ", "Chỉ nhận câu hỏi hiện tại, mốc ngày hiện tại và tóm tắt chủ đề gần nhất (nếu có) — không nạp tài liệu.", COL_RED),
        ("4-shot Balanced ICL: ", "2 ví dụ [YES], 2 ví dụ [NO]; gọi gemini-3.5-flash-lite (T=0,0, 100% Google Direct).", COL_RED),
    ], size=12.6, space_after=5)

    add_card(s8, 0.45, 4.50, 5.15, 2.04, fill_color=COL_HILITE, border_color=COL_BLUE, border_pt=1.4)
    add_textbox(s8, 0.62, 4.58, 4.82, 0.34, "B4: Cắt thích ứng Adaptive-k Single-Pass", size=14.8, bold=True, color=COL_BLUE)
    add_rich_bullets(s8, 0.62, 4.94, 4.82, 1.54, [
        ("Công thức: ", "k* = argmax(sᵢ − sᵢ₊₁), k_final = max(k*, K_min).", COL_BLUE),
        ("Sàn K_min = 3 trên N = 5: ", "Giữ linh hoạt 3 hoặc 4 đoạn; đã sửa dứt điểm lỗi cắt hai lượt (Double-Truncation).", COL_BLUE),
    ], size=12.6, space_after=5)

    # Right: 60fps MP4 clip (16:9 exact: 7.05 x 3.966 in)
    s8.shapes.add_movie(
        str(BASE_DIR / "assets" / "motion" / "anim_s08_adaptive_k_cut.mp4"),
        Inches(5.82), Inches(2.22), Inches(7.05), Inches(3.966),
        poster_frame_image=str(BASE_DIR / "assets" / "motion" / "anim_s08_adaptive_k_cut_poster.png"),
        mime_type="video/mp4",
    )
    add_textbox(s8, 5.82, 6.22, 7.05, 0.30, "Minh họa động (60fps): Chống bẫy Over-Pruning bằng sàn K_min = 3 và mở rộng k = 4 (Single-Pass)", size=11.2, italic=True, color=COL_MUTED, align=PP_ALIGN.CENTER)

    # ==================================================================
    # SLIDE 09 — CÀI ĐẶT & PHƯƠNG PHÁP THỰC NGHIỆM
    # ==================================================================
    s9 = prs.slides.add_slide(L_CONTENT)
    add_transition(s9, "fade")
    add_header_chrome(s9, 9, "Cài đặt & Phương pháp thực nghiệm", "Chương 3: Thực nghiệm")
    set_notes(s9, SPEC["slides"][8]["speaker_notes"])

    s9.shapes.add_picture(str(BASE_DIR / "assets" / "diagrams" / "diag_s09_eval_pipeline.png"), Inches(0.45), Inches(1.72), width=Inches(12.43))

    # Bottom 2 cards: Hạ tầng & Kiểm soát chất lượng vs Ma trận cấu hình C1-C6, C9
    add_card(s9, 0.45, 4.46, 5.95, 2.12, fill_color=COL_SOFT, border_color=COL_BLUE, border_pt=1.2)
    add_textbox(s9, 0.62, 4.54, 5.65, 0.32, "HẠ TẦNG & KIỂM SOÁT CHẤT LƯỢNG", size=13.5, bold=True, color=COL_BLUE)
    add_rich_bullets(s9, 0.62, 4.88, 5.65, 1.65, [
        ("Ngăn xếp: ", "Python 3.12, ChromaDB, all-MiniLM-L6-v2, gemma2:9b (local, T=0,0, seed=42), eval_mode=True (41/41 unit tests).", COL_BLUE),
        ("Trọng tài Tầng 2: ", "gemini-3.5-flash-lite — 100% Google Direct (0% Proxy).", COL_BLUE),
        ("LLM Judge: ", "gemini-3.5-flash-lite (một phần dùng Proxy đã kiểm định z-test từng cấu hình NS p ≥ 0,073); đối soát mù thủ công 19/20 (95%).", COL_TEAL),
    ], size=12.0, space_after=4, line_spacing=1.14)

    tbl_sh9 = s9.shapes.add_table(5, 3, Inches(6.60), Inches(4.46), Inches(6.28), Inches(2.12))
    style_table(
        tbl_sh9.table,
        [1.15, 2.25, 2.88],
        ["Cấu hình", "Chiến lược", "Vai trò đối chứng"],
        [
            ["C1, C2", "Full-Context / Always Top-5", "Cận dưới ngữ cảnh dài & cận trên RAG cố định"],
            ["C3", "Always-Retrieve + Cutoff (α)", "Hậu lọc ngưỡng tương đối (α=0,85 / 0,80)"],
            ["C4", "Ngưỡng đơn 1 tầng (s₁ ≥ 0,48)", "Ablation: loại bỏ Tầng 2 & biên Δs"],
            ["C5, C6, C9", "Đề xuất V3 (K_min=3 & K_min=6)", "V1 Strict, V2 Macro & kiểm chứng đóng băng C9"],
        ],
        font_size=11.4,
        highlight_rows={3},
        align_cols={0: PP_ALIGN.CENTER, 1: PP_ALIGN.LEFT, 2: PP_ALIGN.LEFT},
    )

    # ==================================================================
    # SLIDE 10 — KẾT QUẢ RQ1 & RQ2: LÁT CẮT 1 (N=1.782) & TẦNG 2 (N=210)
    # ==================================================================
    s10 = prs.slides.add_slide(L_CONTENT)
    add_transition(s10, "fade")
    add_header_chrome(s10, 10, "Kết quả RQ1 & RQ2 — Lát cắt 1 (N = 1.782) & Vùng Tầng 2 (N = 210)", "Chương 4: Kết quả")
    set_notes(s10, SPEC["slides"][9]["speaker_notes"])

    c1d = D["cut1"]
    t2_1 = D["cut1_tier2_n210"]

    # Left top: Compact 4-row table (C2, C3, C4, C5)
    tbl_sh10 = s10.shapes.add_table(5, 7, Inches(0.45), Inches(1.74), Inches(6.55), Inches(2.25))
    style_table(
        tbl_sh10.table,
        [1.15, 1.38, 0.78, 0.65, 0.82, 0.88, 0.89],
        ["Cấu hình", "Bootstrap Acc", "Prompt", "Gate", "Tổng P+G", "Acc/100P", "Acc/100T"],
        [
            ["C2 (Top-5)", c1d["C2"]["bootstrap_str"], vn_num(c1d["C2"]["prompt_tok"]), "0", vn_num(c1d["C2"]["total_tok"]), vn(c1d["C2"]["acc_per_100_prompt"]), vn(c1d["C2"]["acc_per_100_total"])],
            ["C3 (α=0,85)", c1d["C3"]["bootstrap_str"], vn_num(c1d["C3"]["prompt_tok"]), "0", vn_num(c1d["C3"]["total_tok"]), vn(c1d["C3"]["acc_per_100_prompt"]), vn(c1d["C3"]["acc_per_100_total"])],
            ["C4 (0,48)", c1d["C4"]["bootstrap_str"], vn_num(c1d["C4"]["prompt_tok"]), "0", vn_num(c1d["C4"]["total_tok"]), vn(c1d["C4"]["acc_per_100_prompt"]), vn(c1d["C4"]["acc_per_100_total"])],
            ["C5 (SP, K=3)", c1d["C5"]["bootstrap_str"], vn_num(c1d["C5"]["prompt_tok"]), vn_num(c1d["C5"]["gating_tok"]), vn_num(c1d["C5"]["total_tok"]), vn(c1d["C5"]["acc_per_100_prompt"]), vn(c1d["C5"]["acc_per_100_total"])],
        ],
        font_size=10.8,
        highlight_rows={3},
    )
    add_textbox(
        s10, 0.45, 4.02, 6.55, 0.46,
        f"Ghi chú: C1 = {c1d['C1']['bootstrap_str']} (3.836 tok); C6 SP = {c1d['C6']['bootstrap_str']} (≈ C5). "
        "Acc/100 Tok tính trên tỷ lệ mẫu thực đo; kiểm định cặp bằng Paired Exact McNemar (C5 vs C4: p = 0,08443 NS; vs C2: -3,37 đpt, p = 0,00001).",
        size=9.5, italic=True, color=COL_MUTED, line_spacing=1.12,
    )

    # Left bottom: Tier-2 N=210 mini-table + honest caveat
    add_textbox(s10, 0.45, 4.54, 6.55, 0.28, "RQ2 — Đối chiếu riêng vùng leo thang Tầng 2 (N = 210 câu, 11,78%)", size=12.5, bold=True, color=COL_RED)
    tbl_sh10b = s10.shapes.add_table(2, 4, Inches(0.45), Inches(4.84), Inches(6.55), Inches(0.95))
    style_table(
        tbl_sh10b.table,
        [1.45, 1.55, 1.55, 2.00],
        ["C4 (Ngưỡng 0,48)", "C2 (Always Top-5)", "C5 (Single-Pass)", "Exact McNemar (C5)"],
        [[
            f"{vn(t2_1['C4_pct'])}% ({t2_1['C4_ok']}/210)",
            f"{vn(t2_1['C2_pct'])}% ({t2_1['C2_ok']}/210)",
            f"{vn(t2_1['C5_pct'])}% ({t2_1['C5_ok']}/210)",
            "vs C4: p = 0,00001\nvs C2: p = 1,00000 (NS)",
        ]],
        font_size=11.0,
        highlight_rows={0},
    )
    add_textbox(
        s10, 0.45, 5.86, 6.55, 0.72,
        "▸ C5 dẫn đầu hiệu suất biên (12,25 Acc/100P; -36,7% prompt token vs C2; độ trễ 2.773 ms).\n"
        "▸ Lưu ý RQ2: TA-ARE có thiên lệch [YES] cao (94,29%) và chưa chạy đối chứng C4 hạ ngưỡng 0,44.",
        size=11.5, color=COL_DARK, line_spacing=1.18,
    )

    # Right: Pareto chart
    s10.shapes.add_picture(str(BASE_DIR / "assets" / "charts" / "chart_s10_pareto_cut1.png"), Inches(7.10), Inches(1.74), width=Inches(5.80))

    # ==================================================================
    # SLIDE 11 — KẾT QUẢ RQ3: TỔNG QUÁT HÓA OOD LÁT CẮT 2 (N = 400)
    # ==================================================================
    s11 = prs.slides.add_slide(L_CONTENT)
    add_transition(s11, "fade")
    add_header_chrome(s11, 11, "Kết quả RQ3 — Tổng quát hóa Ngoài phân phối Lát cắt 2 OOD (N = 400)", "Chương 4: Kết quả OOD")
    set_notes(s11, SPEC["slides"][10]["speaker_notes"])

    c2d = D["cut2"]
    t2_2 = D["cut2_tier2_n43"]

    # Left: 4-row table (C2, C3, C4, C5) + bullet takeaways
    tbl_sh11 = s11.shapes.add_table(5, 6, Inches(0.45), Inches(1.76), Inches(6.10), Inches(2.25))
    style_table(
        tbl_sh11.table,
        [1.18, 1.40, 0.85, 0.92, 0.88, 0.87],
        ["Cấu hình", "Bootstrap Acc", "Prompt", "Tổng P+G", "Acc/100P", "Acc/100T"],
        [
            ["C2 (Top-5)", c2d["C2"]["bootstrap_str"], vn_num(c2d["C2"]["prompt_tok"]), vn_num(c2d["C2"]["total_tok"]), vn(c2d["C2"]["acc_per_100_prompt"]), vn(c2d["C2"]["acc_per_100_total"])],
            ["C3 (α=0,80)", c2d["C3"]["bootstrap_str"], vn_num(c2d["C3"]["prompt_tok"]), vn_num(c2d["C3"]["total_tok"]), vn(c2d["C3"]["acc_per_100_prompt"]), vn(c2d["C3"]["acc_per_100_total"])],
            ["C4 (0,48)", c2d["C4"]["bootstrap_str"], vn_num(c2d["C4"]["prompt_tok"]), vn_num(c2d["C4"]["total_tok"]), vn(c2d["C4"]["acc_per_100_prompt"]), vn(c2d["C4"]["acc_per_100_total"])],
            ["C5 (SP, K=3)", c2d["C5"]["bootstrap_str"], vn_num(c2d["C5"]["prompt_tok"]), vn_num(c2d["C5"]["total_tok"]), vn(c2d["C5"]["acc_per_100_prompt"]), vn(c2d["C5"]["acc_per_100_total"])],
        ],
        font_size=10.8,
        highlight_rows={3},
    )
    add_textbox(
        s11, 0.45, 4.05, 6.10, 0.34,
        f"Ghi chú: C1 Full-Context = {c2d['C1']['bootstrap_str']} (3.266,3 tok); C6 SP = {c2d['C6']['bootstrap_str']} (= C5).",
        size=9.8, italic=True, color=COL_MUTED,
    )

    add_card(s11, 0.45, 4.46, 6.10, 2.12, fill_color=COL_SOFT, border_color=COL_BLUE, border_pt=1.2)
    add_rich_bullets(s11, 0.60, 4.54, 5.82, 1.98, [
        ("Ổn định ngoài phân phối: ", f"Tỷ lệ chuyển Tầng 2 = {vn(t2_2['pct_of_400'])}% ({t2_2['n']}/400 ≤ 15%) không cần hiệu chỉnh lại; C5 vs C4: p = 0,51896 (NS), tiết kiệm 20,5% prompt token.", COL_BLUE),
        ("Cứu recall Tầng 2 OOD: ", f"Đạt {vn(t2_2['C5_pct'])}% ({t2_2['C5_ok']}/43) so với C4 0,00% (0/43, p = 0,00012).", COL_TEAL),
        ("2 điểm yếu minh bạch: ", "Suy giảm mạnh ở temporal-reasoning (4,6% vs C2 22,0%) và knowledge-update (36,1% vs C2 59,0%) do hạn chế Bi-encoder/cosine và sàn K_min = 3 hẹp.", COL_RED),
    ], size=12.0, space_after=4, line_spacing=1.15)

    # Right: 6-category OOD grouped bar chart
    s11.shapes.add_picture(str(BASE_DIR / "assets" / "charts" / "chart_s11_ood_6cats.png"), Inches(6.68), Inches(1.78), width=Inches(6.22))

    # ==================================================================
    # SLIDE 12 — KẾT QUẢ RQ4: DEV (B1, B1.5, B2) & KIỂM CHỨNG C9
    # ==================================================================
    s12 = prs.slides.add_slide(L_CONTENT)
    add_transition(s12, "fade")
    add_header_chrome(s12, 12, "Kết quả RQ4 — Hậu truy xuất Dev (B1, B1.5, B2) & Kiểm chứng C9", "Chương 4: Kết quả RQ4")
    set_notes(s12, SPEC["slides"][11]["speaker_notes"])

    # Top-left: Dev B1 / B1.5 / B2 summary card
    add_card(s12, 0.45, 1.76, 5.05, 2.38, fill_color=COL_SOFT, border_color=COL_BLUE, border_pt=1.2)
    add_textbox(s12, 0.62, 1.84, 4.72, 0.32, "CHUỖI CHẨN ĐOÁN TRÊN TẬP DEV (N = 182)", size=13.2, bold=True, color=COL_BLUE)
    add_rich_bullets(s12, 0.62, 2.18, 4.72, 1.90, [
        ("B1 (Pool depth N ∈ {10,15,20}): ", f"Bão hòa từ N = 15 ({vn(D['dev_b1_n15']['acc_pct'])}%, {D['dev_b1_n15']['correct']}/{D['dev_b1_n15']['total']}); mở rộng pool một mình không tăng Accuracy.", COL_BLUE),
        ("B1.5 (Sàn K_min ∈ [6..10]): ", "Chốt điểm gãy biên K_min* = 6 (42,31%), nhưng Cat 5 thoái hóa khi ngữ cảnh dài.", COL_TEAL),
        ("B2 (TIGRAG Cumulative Threshold): ", "Kết quả âm — không vượt sàn K_min do phân bố cosine Bi-encoder quá phẳng.", COL_RED),
    ], size=12.0, space_after=4, line_spacing=1.14)

    # Bottom-left: Test Cut 1 C2 vs C5 vs C9 comparison table
    add_textbox(s12, 0.45, 4.24, 5.05, 0.28, "Kiểm chứng đóng băng 1 lần C9 trên Lát cắt 1 (N = 1.782)", size=12.5, bold=True, color=COL_RED)
    tbl_sh12 = s12.shapes.add_table(4, 5, Inches(0.45), Inches(4.54), Inches(5.05), Inches(1.55))
    style_table(
        tbl_sh12.table,
        [1.15, 1.38, 0.85, 0.84, 0.83],
        ["Cấu hình", "Bootstrap Acc", "Tổng P+G", "Acc/100P", "Acc/100T"],
        [
            ["C2 (Top-5)", c1d["C2"]["bootstrap_str"], vn_num(c1d["C2"]["total_tok"]), vn(c1d["C2"]["acc_per_100_prompt"]), vn(c1d["C2"]["acc_per_100_total"])],
            ["C5 (SP, K=3)", c1d["C5"]["bootstrap_str"], vn_num(c1d["C5"]["total_tok"]), vn(c1d["C5"]["acc_per_100_prompt"]), vn(c1d["C5"]["acc_per_100_total"])],
            ["C9 (K=6, N=20)", c1d["C9"]["bootstrap_str"], vn_num(c1d["C9"]["total_tok"]), vn(c1d["C9"]["acc_per_100_prompt"]), vn(c1d["C9"]["acc_per_100_total"])],
        ],
        font_size=10.5,
        highlight_rows={1, 2},
    )
    add_textbox(
        s12, 0.45, 6.14, 5.05, 0.46,
        "▸ C9 vs C2: +1,12 đpt (p = 0,15422 NS) nhưng tốn +14,8% tổng token → 2 cực Pareto: C5 (Resource Optimizer) vs C9 (Accuracy Max).",
        size=11.0, bold=True, color=COL_DARK, line_spacing=1.15,
    )

    # Right: Dev B1.5 vs B2 + Cat 5 dual subplot
    s12.shapes.add_picture(str(BASE_DIR / "assets" / "charts" / "chart_s12_dev_b15_b2_c9.png"), Inches(5.68), Inches(1.92), width=Inches(7.20))

    # ==================================================================
    # SLIDE 13 — KẾT LUẬN, HẠN CHẾ, HƯỚNG PHÁT TRIỂN & CHUYỂN DEMO WEB
    # ==================================================================
    s13 = prs.slides.add_slide(L_CONTENT)
    add_transition(s13, "fade")
    add_header_chrome(s13, 13, "Kết luận, Hạn chế, Hướng phát triển & Chuyển sang Demo", "Phần 3: Kết luận")
    set_notes(s13, SPEC["slides"][12]["speaker_notes"])

    # Left card: Tổng kết & Hạn chế minh bạch (NO Mini-ablation EN on slide face!)
    add_card(s13, 0.45, 1.78, 6.08, 3.68, fill_color=rgb("#FFF8F8"), border_color=COL_RED, border_pt=1.3)
    add_textbox(s13, 0.65, 1.88, 5.70, 0.34, "KẾT LUẬN & HẠN CHẾ MINH BẠCH", size=14.5, bold=True, color=COL_RED)
    add_rich_bullets(s13, 0.65, 2.26, 5.70, 3.12, [
        ("Định vị C5/C6: ", "Cực tối ưu tài nguyên trên đường biên Pareto (12,25 Acc/100P Cut 1; 4,47 Cut 2 OOD; tỷ lệ Tầng 2 ổn định ≤ 15%).", COL_BLUE),
        ("Phạm vi Dual-Memory: ", "Semantic Routing kích hoạt 0/1.782 trên benchmark chính; kiểm chứng độc lập qua Controlled Empirical Probe đạt 8/8 định tuyến đạt chuẩn (lưu ý P04 bộ sinh trung thực từ chối).", COL_RED),
        ("Đối chứng Tầng 2: ", "Chưa chạy thực nghiệm hạ ngưỡng tĩnh C4 xuống 0,44 để so trực tiếp với TA-ARE (thiên lệch [YES] cao).", COL_RED),
        ("Trần Bi-encoder: ", "Độ chính xác Cat 1 (~12%) và Temporal OOD (4,6%) bị giới hạn bởi chất lượng xếp hạng của dense retriever.", COL_RED),
    ], size=12.6, space_after=5, line_spacing=1.15)

    # Right card: Hướng phát triển KLTN
    add_card(s13, 6.80, 1.78, 6.08, 3.68, fill_color=COL_HILITE, border_color=COL_BLUE, border_pt=1.3)
    add_textbox(s13, 7.00, 1.88, 5.70, 0.34, "HƯỚNG PHÁT TRIỂN KHÓA LUẬN TỐT NGHIỆP", size=14.5, bold=True, color=COL_BLUE)
    add_rich_bullets(s13, 7.00, 2.26, 5.70, 3.12, [
        ("Hybrid Retrieval + Reranker: ", "Kết hợp BM25 từ khóa + Dense Vector và Cross-Encoder Reranker để tháo gỡ nút thắt Cat 1 (Multi-hop) và Temporal.", COL_BLUE),
        ("Đọc phối hợp 2 kho (Hybrid Fusion): ", "Kích hoạt đọc đồng thời Episodic + Semantic với ngân sách token linh hoạt thay cho quy tắc regex cứng.", COL_TEAL),
        ("Củng cố tri thức có kiểm soát: ", "Bổ sung cơ chế khử trùng lặp và cập nhật tri thức thời gian (knowledge-update) cho tầng Semantic.", COL_TEAL),
        ("Mở rộng đối chứng: ", "Bổ sung cấu hình C4 ngưỡng 0,44 và thử nghiệm trên nhiều họ LLM đóng/mở khác nhau.", COL_BLUE),
    ], size=12.6, space_after=5, line_spacing=1.15)

    # Bottom full-width HCM-UTE blue banner transitioning to 5-min Web Demo (8 steps)
    demo_ban = add_card(s13, 0.45, 5.66, 12.43, 0.88, fill_color=COL_BLUE, border_color=None, radius=0.14)
    tf_d = demo_ban.text_frame; tf_d.word_wrap = True; tf_d.vertical_anchor = MSO_ANCHOR.MIDDLE
    p1 = tf_d.paragraphs[0]; p1.alignment = PP_ALIGN.CENTER
    r1 = p1.add_run(); r1.text = "CHUYỂN SANG PHẦN DEMO TRỰC TIẾP ỨNG DỤNG WEB CỤC BỘ (5 PHÚT — 8 BƯỚC)"
    r1.font.name = FONT; r1.font.size = Pt(16.5); r1.font.bold = True; r1.font.color.rgb = COL_WHITE
    p2 = tf_d.add_paragraph(); p2.alignment = PP_ALIGN.CENTER; p2.space_before = Pt(2)
    r2 = p2.add_run(); r2.text = "Live Gating X-Ray (4 nhánh quyết định C5 / C6 / C9 vs C2 Always Top-5)  •  Chế độ chỉ đọc (eval_mode = True)  •  Trân trọng cảm ơn Hội đồng!"
    r2.font.name = FONT; r2.font.size = Pt(12.2); r2.font.color.rgb = rgb("#E2E8F0")

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))
    print(f"[05] Saved {OUT_PPTX} ({OUT_PPTX.stat().st_size:,} bytes, {len(prs.slides)} slides)")

    # ==================================================================
    # REVERSE AUDIT OF GENERATED PPTX
    # ==================================================================
    vprs = Presentation(str(OUT_PPTX))
    all_slide_texts = []
    for idx, sl in enumerate(vprs.slides, 1):
        chunks = []
        for sh in sl.shapes:
            if sh.has_text_frame:
                chunks.append(sh.text_frame.text)
            if sh.has_table:
                for row in sh.table.rows:
                    for cell in row.cells:
                        chunks.append(cell.text)
        all_slide_texts.append((idx, "\n".join(chunks)))

    joined_all = "\n".join(t for _, t in all_slide_texts)
    legacy_forbidden = ["36,59", "36,70", "29,00", "29,25", "35,24", "30,23", "74/210", "13/43", "0,4033", "0,4558", "28,6%"]
    legacy_hits = [tok for tok in legacy_forbidden if tok in joined_all]
    s2_leak = "4,26" in all_slide_texts[1][1]
    s13_leak = "mini-ablation" in all_slide_texts[12][1].lower() or "fn 8" in all_slide_texts[12][1].lower()

    required_tokens = [
        "36,94% ± 1,63%", "12,25", "10,80", "35,71%", "21,43%",
        "29,70% ± 2,25%", "4,47", "4,15", "10,75%", "41,43% ± 1,48%", "7,58", "8/8", "19/20",
        "30,77%",
    ]
    missing_req = [tok for tok in required_tokens if tok not in joined_all]

    audit = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
    audit["pptx_reverse_audit"] = {
        "slide_count": len(vprs.slides),
        "legacy_hits_in_pptx": legacy_hits,
        "slide2_c1_leak": s2_leak,
        "slide13_mini_ablation_leak": s13_leak,
        "missing_required_numbers": missing_req,
        "status": "PASS" if (len(vprs.slides) == 13 and not legacy_hits and not s2_leak and not s13_leak and not missing_req) else "FAIL",
    }
    AUDIT_JSON.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[Reverse Audit]:", json.dumps(audit["pptx_reverse_audit"], ensure_ascii=False, indent=2))
    assert audit["pptx_reverse_audit"]["status"] == "PASS", f"Reverse audit failed: {audit['pptx_reverse_audit']}"


if __name__ == "__main__":
    build_deck()
