"""
Build a comprehensive, black-and-white academic Word guide for presenting
the local Streamlit defense demo (demo_app.py) to the thesis advisor:
  draft_v2/HUONG_DAN_DEMO_TRUC_TIEP_GVHD.docx

Zero LLM API calls; zero edits to core code, draft/, draft_v2/01..06, or data/.
"""

import os
import sys
from typing import List, Optional

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_final_report_docx import (  # noqa: E402
    DRAFT_V2_DIR,
    add_h1,
    add_h2,
    add_h3,
    add_rich_runs,
    clean_inline_math_and_md,
    configure_style,
    set_cell_margins,
    set_cell_white,
    set_row_cant_split,
    set_row_header,
    set_section_page_numbering,
    set_table_borders,
    setup_a4_margins,
)

OUT_DOCX = os.path.join(DRAFT_V2_DIR, "HUONG_DAN_DEMO_TRUC_TIEP_GVHD.docx")


def gp(doc: Document, text: str, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
       indent_cm=0.8, size_pt=12.5, space_after=5, keep_with_next=False):
    p = doc.add_paragraph(style="Normal")
    pf = p.paragraph_format
    pf.alignment = align
    pf.first_line_indent = Cm(indent_cm)
    pf.line_spacing = 1.25
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    pf.keep_with_next = keep_with_next
    add_rich_runs(p, clean_inline_math_and_md(text, keep_emphasis=True),
                  size_pt=size_pt, base_bold=bold, base_italic=italic,
                  color_hex="000000", link_citations=False)
    return p


def gbullet(doc: Document, text: str, space_after=4, indent_cm=0.8):
    p = doc.add_paragraph(style="Normal")
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.left_indent = Cm(indent_cm)
    pf.first_line_indent = Cm(-0.4)
    pf.line_spacing = 1.25
    pf.space_after = Pt(space_after)
    add_rich_runs(p, "• " + clean_inline_math_and_md(text, keep_emphasis=True),
                  size_pt=12.5, color_hex="000000", link_citations=False)
    return p


def gquote(doc: Document, label: str, spoken_text: str):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl, val="single", sz="4", color="000000")
    set_row_cant_split(tbl.rows[0])
    cell = tbl.cell(0, 0)
    cell.width = Cm(15.5)
    set_cell_white(cell)
    set_cell_margins(cell, top_dxa=75, bottom_dxa=75, left_dxa=110, right_dxa=110)

    p0 = cell.paragraphs[0]
    p0.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p0.paragraph_format.first_line_indent = Cm(0)
    p0.paragraph_format.line_spacing = 1.2
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(3)
    add_rich_runs(p0, clean_inline_math_and_md(f"**{label}:**", keep_emphasis=True),
                  size_pt=11.5, color_hex="000000", link_citations=False)

    p1 = cell.add_paragraph()
    p1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p1.paragraph_format.first_line_indent = Cm(0)
    p1.paragraph_format.line_spacing = 1.2
    p1.paragraph_format.space_before = Pt(0)
    p1.paragraph_format.space_after = Pt(0)
    add_rich_runs(p1, clean_inline_math_and_md(spoken_text, keep_emphasis=True),
                  size_pt=11.5, base_italic=True, color_hex="000000", link_citations=False)

    sp = doc.add_paragraph(style="Normal")
    sp.paragraph_format.first_line_indent = Cm(0)
    sp.paragraph_format.space_after = Pt(3)


def gtable(doc: Document, caption: Optional[str], headers: List[str], rows: List[List[str]],
           col_widths_cm: List[float], font_size_pt: float = 10.5):
    if caption:
        p_cap = doc.add_paragraph(style="Normal")
        p_cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.first_line_indent = Cm(0)
        p_cap.paragraph_format.space_before = Pt(6)
        p_cap.paragraph_format.space_after = Pt(4)
        p_cap.paragraph_format.keep_with_next = True
        add_rich_runs(p_cap, clean_inline_math_and_md(caption, keep_emphasis=True),
                      size_pt=11.5, base_bold=True, color_hex="000000", link_citations=False)

    tbl = doc.add_table(rows=1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl, val="single", sz="4", color="000000")

    hdr_row = tbl.rows[0]
    set_row_header(hdr_row)
    set_row_cant_split(hdr_row)
    for c_idx, h_text in enumerate(headers):
        cell = hdr_row.cells[c_idx]
        cell.width = Cm(col_widths_cm[c_idx])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_white(cell)
        set_cell_margins(cell, top_dxa=65, bottom_dxa=65, left_dxa=75, right_dxa=75)
        p = cell.paragraphs[0]
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(0)
        add_rich_runs(p, clean_inline_math_and_md(h_text, keep_emphasis=False),
                      size_pt=font_size_pt, base_bold=True, color_hex="000000", link_citations=False)

    for r_vals in rows:
        row = tbl.add_row()
        set_row_cant_split(row)
        for c_idx, val in enumerate(r_vals):
            cell = row.cells[c_idx]
            cell.width = Cm(col_widths_cm[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_white(cell)
            set_cell_margins(cell, top_dxa=55, bottom_dxa=55, left_dxa=75, right_dxa=75)
            p = cell.paragraphs[0]
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(0)
            add_rich_runs(p, clean_inline_math_and_md(val, keep_emphasis=True),
                          size_pt=font_size_pt, color_hex="000000", link_citations=False)

    sp = doc.add_paragraph(style="Normal")
    sp.paragraph_format.first_line_indent = Cm(0)
    sp.paragraph_format.space_after = Pt(4)


def main() -> None:
    doc = Document()
    setup_a4_margins(doc.sections[0])
    set_section_page_numbering(doc.sections[0], fmt="decimal", start=1)

    configure_style(doc.styles["Normal"], size_pt=12.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                    line_spacing=1.25, space_before=0, space_after=5, first_indent_cm=0.8)
    configure_style(doc.styles["Heading 1"], size_pt=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
                    line_spacing=1.2, space_before=0, space_after=10, first_indent_cm=0.0, keep_with_next=True, page_break_before=True)
    configure_style(doc.styles["Heading 2"], size_pt=13, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
                    line_spacing=1.2, space_before=10, space_after=5, first_indent_cm=0.0, keep_with_next=True)
    configure_style(doc.styles["Heading 3"], size_pt=12.5, bold=True, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT,
                    line_spacing=1.2, space_before=8, space_after=4, first_indent_cm=0.0, keep_with_next=True)

    # Title Block
    p_t = doc.add_paragraph(style="Normal")
    p_t.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t.paragraph_format.first_line_indent = Cm(0)
    p_t.paragraph_format.space_after = Pt(4)
    add_rich_runs(p_t, "**HƯỚNG DẪN DEMO TRỰC TIẾP & GIẢI THÍCH THÔNG SỐ HỆ THỐNG**",
                  size_pt=14.5, color_hex="000000", link_citations=False)

    p_sub = doc.add_paragraph(style="Normal")
    p_sub.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.first_line_indent = Cm(0)
    p_sub.paragraph_format.space_after = Pt(8)
    add_rich_runs(p_sub, "Tiểu luận Chuyên ngành: Kiến trúc Bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent",
                  size_pt=12.5, base_italic=True, color_hex="000000", link_citations=False)

    gp(doc, "**Giảng viên hướng dẫn:** ThS. Đoàn Minh Trí   |   **Sinh viên:** Phạm Quốc Long — MSSV: 22110366",
       align=WD_ALIGN_PARAGRAPH.CENTER, indent_cm=0, size_pt=12, space_after=8)

    # =========================================================================
    # MỞ ĐẦU: CHUẨN BỊ & KHỞI CHẠY AN TOÀN
    # =========================================================================
    add_h2(doc, "0. Chuẩn bị trước khi mở Demo (Pre-flight Checklist)")
    gp(doc, "Ứng dụng demo cục bộ được đặt tại tệp demo_app.py (giao diện Streamlit nền trắng tối giản). Để buổi báo cáo trực tiếp với ThS. Đoàn Minh Trí diễn ra trơn tru và không làm thay đổi bất kỳ dữ liệu thí nghiệm nào đã đóng băng, cần kiểm tra ba điểm sau:")
    gbullet(doc, "**Lệnh khởi chạy chuẩn (tại thư mục gốc dự án):** Mở PowerShell, chạy `cd C:\\ncTLCN` rồi chạy `streamlit run demo_app.py`. Nếu mở lần đầu gặp dòng hỏi Email của Streamlit, chỉ cần để trống và bấm Enter.")
    gbullet(doc, "**Nguyên tắc an toàn dữ liệu (eval_mode = True):** Toàn bộ ứng dụng demo vận hành ở chế độ chỉ đọc trên kho Dev `data/benchmark_dev_store` (788 traces) và kho Semantic `data/benchmark_semantic_store` (43 gists), tắt ghi log (`enable_logging = False`) và tắt cập nhật trọng số Hebbian (`update_hebbian = False`). Thầy Trí có thể kiểm chứng ngay ở thanh bên trái: số lượng 788 / 43 luôn bất biến dù gõ bao nhiêu câu hỏi mới.")
    gbullet(doc, "**Hai chế độ chạy phòng ngừa sự cố phòng báo cáo:** Mặc định chọn **Chế độ Dự phòng** — vẫn chạy 100% thật bước nhúng vector `all-MiniLM-L6-v2`, truy vấn ChromaDB thật, tính đúng $s_1$, $s_5$, $\\Delta s$, phân 3 miền và cắt `Adaptive-k` thật; chỉ mô phỏng phần LLM Trọng tài/Tạo sinh nên tốc độ phản hồi dưới 100 ms và không bao giờ treo khi mất Wi-Fi. Nếu laptop đang bật Ollama (`gemma2:9b`) và có kết nối Gemini API Key, có thể chuyển sang **Chạy Live** (app tự động fallback về Mock kèm cảnh báo rõ ràng nếu API bị ngắt giữa chừng).")

    # =========================================================================
    # PHẦN 1: GIẢI THÍCH CHI TIẾT TỪNG THÀNH PHẦN & THÔNG SỐ TRÊN MÀN HÌNH
    # =========================================================================
    add_h1(doc, "PHẦN 1. GIẢI THÍCH TỪNG THÀNH PHẦN VÀ THÔNG SỐ TRÊN MÀN HÌNH", page_break_before=False)

    add_h2(doc, "1.1. Thanh bên (Sidebar) — Điều khiển cấu hình và Tham số đóng băng")
    gp(doc, "Thanh bên trái đóng vai trò bảng công tắc thực nghiệm của Tab 1, cho phép hoán đổi ngay cấu hình đang trình diễn và bật chế độ đối chiếu song song với baseline HEMA (`C2`). Bảng 1 giải thích đầy đủ ý nghĩa khoa học của từng mục trên thanh bên.")
    gtable(
        doc,
        "Bảng 1. Ý nghĩa từng tùy chọn và tham số hiển thị trên Thanh bên (Sidebar)",
        ["Mục trên màn hình", "Giá trị / Lựa chọn", "Ý nghĩa kỹ thuật & Cơ sở khoa học"],
        [
            ["Cấu hình chính: C5", "V1 Strict SKIP, $K_{\\min}=3$", "Cấu hình sản xuất cốt lõi của đề tài: vùng điểm thấp ($s_1 \\le 0,44$) sẽ `SKIP` ngay lập tức để tối ưu tuyệt đối chi phí token; khi `RETRIEVE` giữ tối thiểu $K_{\\min}=3$ đoạn trên pool thăm dò 5."],
            ["Cấu hình chính: C6", "V2 Macro-Intent, $K_{\\min}=3$", "Giống hệt `C5`, chỉ khác ở vùng điểm thấp ($s_1 \\le 0,44$): quét thêm 16 mẫu regex `macro_intent_patterns`. Nếu khớp ý định tóm tắt vĩ mô sẽ định tuyến sang Semantic Store (2 gists); ngược lại `SKIP`."],
            ["Cấu hình chính: C9", "V3 Single-pass, $K_{\\min}=6, N=20$", "Cấu hình kiểm chứng đóng băng trên Test sau khi quét `B1.5` trên Dev: giữ nguyên quy tắc Gating `k_probe = 5` như `C5`, nhưng nới pool hậu truy xuất lên $N=20$, sửa cắt một lượt (`single-pass`) và nâng sàn $K_{\\min}=6$."],
            ["So sánh song song với C2", "Checkbox (Bật/Tắt)", "Chạy kèm baseline Always-Retrieve Top-5 (`C2`, phong cách HEMA: luôn truy xuất 5 đoạn, 0 gating tokens) trên cùng một truy vấn để nhìn thấy ngay số đoạn cắt giảm và % tiết kiệm token."],
            ["Chế độ chạy", "Dự phòng vs Chạy Live", "**Dự phòng:** Tầng 1 Dual Probe chạy thật 100% trên ChromaDB, thay Trọng tài/Sinh bằng Mock để bảo đảm demo không treo. **Chạy Live:** Gọi thật Gemini API (Tầng 2) và `gemma2:9b` cục bộ qua Ollama (`num_ctx=2048` cho C2/C5/C6, `4096` cho C9)."],
            ["Trạng thái kho (Chỉ đọc)", "788 traces / 43 gists / eval_mode = True", "Chứng minh trực tiếp trước hội đồng rằng kho Dev (`dev_episodic_traces`) và kho tóm tắt (`semantic_gist_collection`) được mở ở chế độ bất biến, không bị ghi nhiễm câu hỏi demo."],
            ["Tham số F2 đóng băng", "$\\tau_{\\text{low}}=0,44$; $\\tau_{\\text{high}}=0,48$; $\\delta_{\\text{margin}}=0,02$; $k_{\\text{probe}}=5$", "Bộ tham số hiệu chuẩn đồng thời trên Dev (182 câu) và khóa cứng trước khi chạy Test để bảo đảm lưu lượng qua Tầng 2 luôn dưới trần thiết kế $\\le 15\\%$."]
        ],
        col_widths_cm=[3.5, 3.6, 8.4],
        font_size_pt=10.0,
    )

    add_h2(doc, "1.2. Màn hình Tab 1: Live Gating X-Ray (Soi trực tiếp từng lượt hỏi đáp)")
    gp(doc, "Tab 1 mô phỏng trực quan toàn bộ Đường Đọc (Read-Path) của Kiến trúc V3 theo thời gian thực. Sau khi bấm một trong 4 nút câu hỏi mẫu hoặc nhập câu hỏi tự do và bấm Chạy truy vấn, màn hình chia làm hai cột: cột trái trình bày câu trả lời (kèm câu trả lời của `C2` nếu bật so sánh), cột phải là Gating X-Ray Panel bóc tách toàn bộ tín hiệu quyết định và tài nguyên như ở Bảng 2.")
    gtable(
        doc,
        "Bảng 2. Giải thích chi tiết từng thông số trong Gating X-Ray Panel (Tab 1)",
        ["Thông số trên màn hình", "Cách tính / Ngưỡng", "Ý nghĩa khoa học & Cách giải thích khi demo"],
        [
            ["s_1 (Độ tương đồng cao nhất)", "$\\max_{i=1..5} \\cos(e(q), e(d_i))$", "Điểm cosine cao nhất trong 5 ứng viên gần nhất của Episodic Store (`all-MiniLM-L6-v2`, 384d). Dùng để phân vùng: $\\ge 0,48$ (cao), $(0,44; 0,48)$ (mơ hồ), $\\le 0,44$ (thấp)."],
            ["s_5 (Độ tương đồng hạng 5)", "$\\cos(e(q), e(d_5))$", "Điểm cosine của ứng viên đứng thứ 5 trong cửa sổ thăm dò `k_probe = 5`. Đóng vai trò mốc đáy cục bộ để đo độ dốc phân tách bằng chứng."],
            ["Δs = s_1 - s_5 (Score Gap)", "So với $\\delta_{\\text{margin}} = 0,02$", "Tín hiệu chi phí 0 (0 token LLM) phát hiện bẫy *The Magnitude Mirage*: nếu $s_1$ cao nhưng $\\Delta s < 0,02$, top-5 phẳng lì do trùng từ khóa bề mặt nên phải giáng cấp kiểm tra lại."],
            ["Miền phân định (Zone)", "4 giá trị rời rạc", "`HIGH_CONFIDENCE` ($s_1 \\ge 0,48, \\Delta s \\ge 0,02$); `LOW_CONFIDENCE` ($s_1 \\le 0,44$); `AMBIGUOUS_FALLBACK` ($0,44 < s_1 < 0,48$); `MIRAGE_DOWNGRADE` ($s_1 \\ge 0,48, \\Delta s < 0,02$)."],
            ["Tầng quyết định (Tier)", "Tier 1 vs Tier 2", "**Tier 1 (Rule-Based Probe):** Quyết định tức thì với 0 token gating (chiếm ~88% lưu lượng). **Tier 2 (TA-ARE Arbitrator):** Chỉ kích hoạt cho vùng mơ hồ và vùng Mirage (~11–12% lưu lượng)."],
            ["Quyết định cuối (Decision)", "RETRIEVE / SKIP", "Lệnh điều phối cuối cùng cho mô hình sinh: nạp thêm ngữ cảnh bộ nhớ (`RETRIEVE`) hay bỏ qua trả lời thẳng (`SKIP`)."],
            ["Kho đích (Target Store)", "EPISODIC / SEMANTIC / NONE", "Cho biết dữ liệu lấy từ kho sự kiện nguyên bản (`EPISODIC`), kho tóm tắt theo lô (`SEMANTIC`, chỉ có ở `C6`), hay không truy xuất (`NONE`)."],
            ["Phán quyết TA-ARE Tầng 2", "YES / NO (nếu qua Tier 2)", "Kết quả nhị phân (`max_output_tokens = 3`) của Trọng tài Tầng 2 khi dùng prompt No-Document Probe 4-shot có neo thời gian."],
            ["Episodic / Semantic", "Số chunks / Số gists", "Số đoạn Episodic giữ lại sau `Adaptive-k` + sàn $K_{\\min}$ (3 cho C5/C6, 6 cho C9, 5 cố định cho C2) và số Semantic Gists nạp vào prompt (0 hoặc 2)."],
            ["Prompt Tok / Gating Tok / Tổng (P+G)", "Đếm token tách riêng", "**Prompt Tok:** token đầu vào cho Generator. **Gating Tok:** phụ phí gọi Trọng tài Tầng 2 (bằng 0 ở Tier 1). **Tổng (P+G):** tổng chi phí đầu vào thật để đánh giá công bằng trên đường biên Pareto."],
            ["Độ trễ (ms) & % Tiết kiệm vs C2", "Tổng ms & chênh % vs C2", "Cho thấy trực tiếp đánh đổi độ trễ giữa Tier 1 (vài chục ms) và Tier 2, cùng mức tiết kiệm Prompt/Tổng token của cấu hình đang chọn so với Always Top-5 `C2`."],
            ["Expander (Top-5 & Ngữ cảnh)", "Bảng điểm & văn bản gốc", "Mở ra để chứng minh cho Thầy xem đúng 5 điểm cosine thực tế trong ChromaDB và chính xác đoạn ký ức/gist nào đã được đưa vào ngữ cảnh sinh câu trả lời."]
        ],
        col_widths_cm=[3.6, 3.2, 8.7],
        font_size_pt=9.5,
    )

    add_h2(doc, "1.3. Màn hình Tab 2: Benchmark Replay (Đối chiếu log thực nghiệm thật — 100% Offline)")
    gp(doc, "Tab 2 dùng để đối chứng bằng chứng thực nghiệm đã nghiệm thu trên tập Test thật (Lát cắt 1 gồm 1.782 câu và Lát cắt 2 OOD gồm 400 câu) mà không phụ thuộc trạng thái GPU hay mạng lúc báo cáo. Bảng 3 giải thích các thành phần hiển thị ở Tab 2.")
    gtable(
        doc,
        "Bảng 3. Giải thích các cột và trường dữ liệu trong Tab 2 (Benchmark Replay)",
        ["Thành phần / Cột", "Nguồn dữ liệu / Quy ước", "Ý nghĩa khi trình bày với GVHD"],
        [
            ["4 Kịch bản tiêu biểu", "Dropdown chọn nhanh", "4 lát cắt mẫu có giá trị chứng minh trực tiếp cho RQ2, RQ3, RQ4 và phần Phân tích ca lỗi (Failure Cases)."],
            ["Tìm kiếm / Lọc tự do", "Lát cắt 1 (1.782) / Lát cắt 2 (400)", "Cho phép Thầy Trí chọn bất kỳ `uid` hoặc category nào để kiểm tra tính minh bạch của toàn bộ dữ liệu log gốc."],
            ["Cột Quyết định Gating & s_1", "Từ log chạy từng cấu hình", "Hiển thị `RETRIEVE`/`SKIP` và giá trị cosine $s_1$ (riêng `C1` không dùng tìm kiếm vector nên $s_1 = 0,0000$)."],
            ["Cột Chunks", "Số đoạn nạp vào Generator", "Ở Lát cắt 2 có đủ cho cả `C1–C6`; riêng ở Lát cắt 1, `C1–C3` hiển thị dấu `—` vì kịch bản chạy đợt 1 ban đầu không ghi cột `episodes_retrieved` vào JSONL (đã báo cáo minh bạch trong Limitations)."],
            ["Prompt Tok / Gating Tok / Tổng (P+G)", "Đo trực tiếp từ API/Ollama", "Tách riêng chi phí sinh và chi phí Trọng tài Tầng 2 (`~345–357` tok khi kích hoạt Tầng 2 ở Cut 1) để đánh giá hiệu quả thực."],
            ["LLM Judge & Source", "`YES`/`NO` (`PROMPT_JUDGE_V1`)", "Phán quyết đúng/sai của giám khảo `gemini-3.5-flash-lite` kèm nguồn thực thi (`google_direct`, `proxy_shopaikey` hoặc cache tái sử dụng cho `C9`)."]
        ],
        col_widths_cm=[3.6, 3.5, 8.4],
        font_size_pt=10.0,
    )

    add_h2(doc, "1.4. Màn hình Tab 3: Tổng hợp Kết quả (RQ1–RQ4) và Ý nghĩa các cột")
    gp(doc, "Tab 3 đặt ở vị trí thứ ba trên thanh điều hướng, giúp bạn chiếu ngay bức tranh số liệu tổng thể trên toàn tập `1.782` câu Lát cắt 1 và `400` câu Lát cắt 2 OOD mà không cần mở file báo cáo Word song song. Tab 3 gồm ba bảng và một hộp mở rộng 3 biểu đồ:")
    gtable(
        doc,
        "Bảng 3B. Giải thích ý nghĩa các cột trong Bảng Lát cắt 1 (Bảng 2 web) và Bảng Lát cắt 2 OOD (Bảng 3 web)",
        ["Cột trên web (Tab 3)", "Xuất hiện ở Bảng", "Ý nghĩa kỹ thuật & Cách đọc khi báo cáo"],
        [
            ["Bootstrap Acc (%) & 95% CI", "Bảng 2 (Lát cắt 1)", "Độ chính xác trung bình ± độ lệch chuẩn và khoảng tin cậy 95% ước lượng bằng *Cluster Bootstrap* (`B=1.000` lần tái lấy mẫu theo 9 cụm hội thoại độc lập để tránh thổi phồng cỡ mẫu)."],
            ["Direct Acc (%)", "Bảng 2 & Bảng 3", "Tỷ lệ câu trả lời đúng trực tiếp (`Số câu Judge YES / N`). Là cơ sở tính toán phép kiểm định cặp *Exact McNemar* (lệch ≤ 0,08% so với Bootstrap là đặc tính tự nhiên khi cỡ cụm không đều)."],
            ["Token F1", "Bảng 2 (Lát cắt 1)", "Điểm trùng khớp từ mức bề mặt (*unigram overlap*) giữa câu trả lời của mô hình sinh và Ground Truth, dùng làm chỉ số tham khảo phụ cạnh LLM Judge."],
            ["Chunks TB", "Bảng 3 (Lát cắt 2 OOD)", "Số đoạn hội thoại trung bình nạp vào Generator: `C1` nhồi tới `493,38` lượt thoại nền gây *Lost in the Middle*, còn `C5/C6` chỉ giữ `2,27` đoạn."],
            ["Prompt Tok / Gating Tok / Tổng (P+G)", "Bảng 2 & Bảng 3", "Tách riêng token cho Generator (`Prompt Tok`) và phụ phí gọi Trọng tài Tầng 2 (`Gating Tok`). Cộng lại ra `Tổng (P+G)` để đánh giá công bằng trên đường biên Pareto."],
            ["Acc/100 Prompt & Acc/100 Total", "Bảng 2 (Lát cắt 1)", "Số điểm QA Accuracy thu được trên mỗi `100` token đầu vào (riêng Prompt hoặc gộp cả Gating). `C5/C6` đạt đỉnh `12,38–12,42` (`10,88–10,92` tổng)."],
            ["Độ trễ (ms)", "Bảng 2 (Lát cắt 1)", "Thời gian xử lý trung bình mỗi lượt (ms), cho thấy `C5/C6` giảm `44,8%` độ trễ so với `C1` (`2.724` vs `4.932` ms)."],
            ["Lưu lượng Tầng 2 (%)", "Bảng 3 (Lát cắt 2 OOD)", "Tỷ lệ câu bị chuyển xuống Trọng tài `TA-ARE` ở tập OOD: giữ ở mức `10,75%` (`43/400`), đạt đúng ràng buộc thiết kế $\\le 15\\%$ mà không chỉnh lại tham số."]
        ],
        col_widths_cm=[3.9, 3.0, 8.6],
        font_size_pt=9.5,
    )

    # =========================================================================
    # PHẦN 2: KỊCH BẢN VỪA DEMO VỪA GIẢI THÍCH TỪNG BƯỚC (6–8 PHÚT)
    # =========================================================================
    add_h1(doc, "PHẦN 2. KỊCH BẢN VỪA DEMO VỪA GIẢI THÍCH TỪNG BƯỚC")
    gp(doc, "Phần này cung cấp thứ tự bấm chuột chuẩn xác theo mạch câu chuyện khoa học của báo cáo (tổng thời gian 6–8 phút). Khi đang chiếu màn hình cho Thầy Trí, cần bấm theo đúng trình tự từ Chặng A sang Chặng B và đọc các thông số đối chứng then chốt.")

    add_h2(doc, "2.1. Chặng A — Tab 1 Live Gating X-Ray (Chứng minh cơ chế Kiến trúc V3)")

    add_h3(doc, "Bước 1: Nhánh Tin cậy cao (Nút 1 — C5 so sánh C2, rồi chuyển sang C9)")
    gp(doc, "**Thao tác:** Để mặc định cấu hình `C5 (V1 Strict SKIP, K_min=3)` và bật checkbox `So sánh song song với C2`, bấm nút **1. HIGH_CONFIDENCE (Tầng 1)**. Quan sát xong kết quả, giữ nguyên câu hỏi và chuyển thanh bên sang `C9` rồi bấm **Chạy truy vấn**.")
    gp(doc, "**Số liệu hiển thị thực tế:** Trên `C5`: $s_1 = 0,5884 \\ge 0,48$, $s_5 = 0,4813$, $\\Delta s = 0,1072 \\ge 0,02$ $\\rightarrow$ `HIGH_CONFIDENCE`, `Tier 1`, `RETRIEVE`, `EPISODIC`. C5 giữ `3` đoạn (`290` Prompt Tok, `0` Gating Tok), còn `C2` giữ `5` đoạn (`380` Prompt Tok) $\\rightarrow$ tiết kiệm `23,7%` tổng token. Khi chuyển sang `C9` ($N=20, K_{\\min}=6$), số đoạn tăng lên `6` (`420` Prompt Tok).")
    gquote(doc, "Lời giải thích & Kết luận khoa học nói với GVHD",
           "\"Thưa Thầy, ở câu hỏi sự kiện rõ ràng này, cặp tín hiệu Tầng 1 đo được s_1 = 0,5884 và độ dốc Δs = 0,1072 vượt ngưỡng nên cổng đi thẳng vào Episodic Store với 0 token gating. Bước cắt hậu truy xuất giữ 3 đoạn (290 tokens) thay vì nhồi đủ 5 đoạn như C2 (380 tokens), giúp giảm 23,7% chi phí ngay cả ở lượt có truy xuất. Tuy nhiên, nếu em chuyển sang C9 (K_min=6, N=20), số đoạn giữ lại tăng lên 6 đoạn (420 tokens) — lớn hơn cả C2 — cho thấy việc nâng K_min giúp tăng khả năng bao phủ bằng chứng nhưng làm mất lợi thế tiết kiệm token ban đầu.\"")

    add_h3(doc, "Bước 2: Nhánh Điểm thấp — Bỏ qua truy xuất (Nút 2 — C5 so sánh C2)")
    gp(doc, "**Thao tác:** Chuyển thanh bên về lại `C5 (V1 Strict SKIP, K_min=3)` (giữ checkbox `C2`), bấm nút **2. LOW_CONFIDENCE (V1 SKIP)**.")
    gp(doc, "**Số liệu hiển thị thực tế:** $s_1 = 0,3983 \\le 0,44$, $s_5 = 0,1897$ $\\rightarrow$ `LOW_CONFIDENCE`, `Tier 1`, `SKIP`, `NONE`. `C5` nạp `0` chunks (`103` Prompt Tok, `0` Gating Tok), trong khi `C2` vẫn ép tìm và nhồi `5` đoạn hội thoại không liên quan (`380` Prompt Tok) $\\rightarrow$ `C5` tiết kiệm `~72,9%` tokens.")
    gquote(doc, "Lời giải thích & Kết luận khoa học nói với GVHD",
           "\"Với câu hỏi tri thức phổ thông không có trong lịch sử trò chuyện, độ tương đồng tối đa s_1 chỉ đạt 0,3983 (dưới ngưỡng 0,44). Cấu hình Always-Retrieve C2 vẫn tốn công truy vấn và nhồi 5 đoạn ký ức nhiễu làm phình prompt lên 380 tokens, còn C5 chốt SKIP ngay ở Tầng 1, cắt giảm 72,9% token và ngăn ô nhiễm ngữ cảnh.\"")

    add_h3(doc, "Bước 3: Biến thể V2 Macro-Intent -> Semantic Store (Nút 3 — C5 rồi C6)")
    gp(doc, "**Thao tác:** Bấm nút **3. V2 Macro-Intent -> SEMANTIC** khi đang ở `C5` để xem nhánh `SKIP`. Sau đó chuyển thanh bên sang `C6 (V2 Macro-Intent, K_min=3)`, bấm **Chạy truy vấn** và mở hộp **Expander** ở cột phải.")
    gp(doc, "**Số liệu hiển thị thực tế:** $s_1 = 0,3382 \\le 0,44$, `LOW_CONFIDENCE`, `Tier 1`. Dưới `C5`, hệ thống `SKIP` (`0` gists, `104` Prompt Tok). Dưới `C6`, câu hỏi khớp từ khóa `recap` và `summarize` nên kích hoạt `RETRIEVE` vào `SEMANTIC Store`, lấy đúng `2` Semantic Gists thật từ `benchmark_semantic_store` (`362` Prompt Tok, `0` Gating Tok).")
    gquote(doc, "Lời giải thích & Kết luận khoa học nói với GVHD",
           "\"Nút này chứng minh tầng Semantic Memory (43 gists) và bộ định tuyến V2 hoàn toàn hoạt động thực tế trong kiến trúc. Tuy nhiên, em xin báo cáo trung thực một phát hiện kiểm toán: vì bộ câu hỏi chuẩn LoCoMo và LongMemEval chỉ hỏi chi tiết sự kiện nên trên toàn bộ 182 câu Dev, 1.782 câu Cut 1 và 400 câu Cut 2, nhánh từ khóa vĩ mô của C6 kích hoạt đúng 0%. Do đó các số liệu benchmark chính phản ánh đóng góp của Gating trên Episodic Store, còn việc mở rộng đọc phối hợp BOTH cho câu hỏi khái quát sẽ là nâng cấp trọng tâm ở KLTN.\"")

    add_h3(doc, "Bước 4: Phát hiện bẫy Magnitude Mirage & Trọng tài Tầng 2 (Nút 4 — C5)")
    gp(doc, "**Thao tác:** Giữ hoặc chuyển về `C5`, bấm nút **4. MIRAGE / AMBIGUOUS (Tầng 2 TA-ARE)** và mở **Expander** xem bảng điểm Top-5.")
    gp(doc, "**Số liệu hiển thị thực tế:** $s_1 = 0,5127 \\ge 0,48$ (rất cao, vượt ngưỡng trên!), nhưng $s_5 = 0,4949$ nên hiệu số suy giảm $\\Delta s = 0,0178 < 0,02$ $\\rightarrow$ `MIRAGE_DOWNGRADE`, chuyển sang `Tier 2 (TA-ARE Arbitrator)`, phát sinh `~343` Gating Tokens (`Prompt Tok = 210`, `Tổng = 553`).")
    gquote(doc, "Lời giải thích & Kết luận khoa học nói với GVHD",
           "\"Đây là minh họa trực quan nhất cho tín hiệu Δs: nếu chỉ nhìn s_1 = 0,5127, bộ lọc một ngưỡng đơn C4 sẽ tin tưởng tuyệt đối. Nhưng trên bảng Top-5 mở rộng, cả 5 đoạn đều đứng sát nhau quanh 0,495–0,513 (Δs chỉ 0,0178 < 0,02) — dấu hiệu phân bố phẳng của The Magnitude Mirage. Lúc này cổng tự giáng cấp sang Trọng tài Tầng 2 TA-ARE (No-Document Probe) để thẩm định. Về mặt khoa học, trên 210 câu Tầng 2 của Lát cắt 1, cơ chế này giúp C5 vượt trội C4 +13,81% (p = 0,00001); nhưng nhược điểm cần thẳng thắn ghi nhận là TA-ARE phán YES tới 94,3%–97,7% với chi phí 345–473 tokens/lượt.\"")

    add_h3(doc, "Bước 5: Kiểm thử tự do (Mời Thầy Trí tự nhập câu hỏi)")
    gp(doc, "**Thao tác:** Nếu Thầy muốn gõ câu hỏi mới vào ô nhập liệu, chỉ cần gõ và bấm **Chạy truy vấn**, sau đó đọc nhanh 3 con số đầu bảng X-Ray: $s_1$ (cao/mơ hồ/thấp), $\\Delta s$ (có dưới `0,02` không) và `% Tiết kiệm vs C2` để lý giải quyết định ngay tại chỗ.")

    add_h2(doc, "2.2. Chặng B — Tab 2 Benchmark Replay (Chứng minh kết luận khoa học trên log thật)")
    gp(doc, "Chuyển sang tab **Benchmark Replay (Log thật)**, giữ chế độ **4 Kịch bản đối chứng tiêu biểu** và lần lượt mở 4 kịch bản để gắn thẳng kết quả từng trường hợp đơn lẻ vào bức tranh thống kê tổng thể của đề tài.")

    gtable(
        doc,
        "Bảng 4. Kịch bản giải thích 4 ca đối chứng trên Tab 2 gắn với Kết luận khoa học",
        ["Kịch bản chọn trên Dropdown", "Số liệu thực tế hiện trên màn hình", "Kết luận khoa học rút ra để trình bày"],
        [
            [
                "Kịch bản 1 — Lost in the Middle (Cut 2 OOD): longmem_118b2229",
                "`C1`: 485 chunks, `3.283` tok, `NO`. `C3`: 2 chunks, `398` tok, `NO` (90 phút). `C5`/`C6`: 3 chunks, `1.200` tok, `YES` (45 phút).",
                "Minh họa trực quan RQ3: trên hội thoại dài OOD (kho 197.352 traces), nhồi toàn bộ lịch sử khiến `C1` dính *Lost in the Middle* (toàn tập `C1` rớt còn `4,26%`). Trong khi đó bộ tham số F2 đóng băng từ Dev chuyển sang OOD vẫn giữ lưu lượng Tầng 2 `10,75%` ($\\le 15\\%$), giúp `C5` ngang `C4` ($p=0,328$) mà giảm `24,5%` prompt tokens."
            ],
            [
                "Kịch bản 2 — Tầng 2 TA-ARE cứu Recall (Cut 1): conv-41_qa_0072_cat4",
                "`s_1 = 0,4706`. `C4`: `SKIP`, `102` tok, `NO`. `C5`: `RETRIEVE` qua TA-ARE, `328` prompt + `357` gating tok, `YES`.",
                "Minh họa RQ2: khẳng định vùng giao thoa `[0,44; 0,48)` và Mirage chứa nhiều bằng chứng thật. Toàn vùng Tầng 2 (`N=210`), `C5-v2` đạt `35,24%` thắng `C4` `21,43%` ($p=0,00001$), chứng minh giá trị của Tầng 2 về mặt chất lượng truy xuất; đồng thời cho thấy cái giá `357` gating tokens đi kèm."
            ],
            [
                "Kịch bản 3 — Đánh đổi Pareto C5 vs C9 (Cut 1): conv-41_qa_0015_cat1",
                "`C5`: 3 chunks, `265` tok, `NO`. `C9`: 6 chunks, `459` tok, `YES` (`Maria has taken a creative writing class.`).",
                "Minh họa RQ4: lý giải vì sao `C5` (`36,64%`) thua `C2` (`40,43%`, $-3,76\\%, p<0,001$) — không phải vì Gating hỏng mà vì giữ 3 đoạn (bị Double-Truncation ép `8,32%` lượt từ 4 xuống 3). Khi nâng sàn lên `K_min=6, N=20` ở `C9`, `C9` đạt `41,43%` đóng kín gap với `C2` ($p=0,15422$), nhưng toàn tập tổng token `547,1` lại đắt hơn `C2` `+14,8%`, xác lập hai cực đối lập trên đường biên Pareto."
            ],
            [
                "Kịch bản 4 — Ca lỗi False Negative (Cut 1): longmem_38146c39",
                "`s_1 = 0,4440`. `C5`: TA-ARE phán `SKIP`, `98` prompt + `351` gating tok, `NO` (bỏ sót sở thích đường turbinado). `C2` cũng `NO` (`2.043` tok).",
                "Minh họa Phân tích lỗi & Limitations: trong `12` ca Tầng 2 phán `SKIP` trên Lát cắt 1, chỉ có `4/12` chặn đúng (Cat 5) còn `8/12` là False Negative. Ca này cho thấy giới hạn tự nhiên của No-Document Probe khi câu hỏi cá nhân ẩn dưới dạng xin lời khuyên phổ thông (cộng nhiễu đa ngữ prompt Tầng 2 tiếng Việt), và khẳng định luôn giới hạn nút thắt Bi-encoder khi ngay cả `C2` nạp `2.043` tokens vẫn bỏ sót."
            ]
        ],
        col_widths_cm=[3.5, 4.3, 7.7],
        font_size_pt=9.5,
    )

    add_h2(doc, "2.3. Chặng C — Tab 3 Tổng hợp Kết quả (Kịch bản giải thích 2 Bảng Lát cắt 1, Lát cắt 2 và Biểu đồ)")
    gp(doc, "Sau khi cho Thầy Trí xem cơ chế từng câu ở Tab 1 và vài ca tiêu biểu ở Tab 2, bạn bấm sang Tab 3 (**Tổng hợp Kết quả (RQ1–RQ4)**) để chốt lại toàn bộ con số thống kê trên 2 tập kiểm thử lớn.")

    add_h3(doc, "Cách nói khi chỉ vào Bảng 2 trên web: Tổng hợp nghiệm thu Lát cắt 1 (N = 1.782 — C1–C6 và C9)")
    gp(doc, "**Thứ tự chỉ chuột từ trên xuống dưới trong Bảng 2:** Chỉ hàng `C1` $\\rightarrow$ chỉ khối `C2–C4` $\\rightarrow$ chỉ hàng `C5/C6` $\\rightarrow$ chốt ở hàng cuối `C9` (và bấm mở hộp *Giải thích ý nghĩa từng cột* nếu Thầy hỏi định nghĩa cột nào).")
    gquote(doc, "Lời giải thích chuẩn khi trình bày Bảng Lát cắt 1 (N = 1.782)",
           "\"Thưa Thầy, đây là bảng nghiệm thu chính thức trên 1.782 câu Lát cắt 1 (dùng chung gemma2:9b và PROMPT_JUDGE_V1). Em xin giải thích theo 4 nhóm chính:\n"
           "1. Nhìn hàng C1 (Full-Context): nhồi toàn bộ lịch sử tốn 3.836,2 tokens/lượt, độ trễ gần 5 giây (4.932,3 ms) nhưng Accuracy chỉ đạt 30,51%, chứng minh nhồi hết vào ngữ cảnh vừa đắt vừa bị pha loãng.\n"
           "2. Nhìn khối C5/C6 (hai cấu hình đề xuất K_min = 3): chỉ tốn 295,5 Prompt Tokens (và 336,2 tổng tokens sau khi cộng đúng 40,7 Gating Tokens của 210 câu Tầng 2). So với C1, C5 thắng +6,06% (p < 0,001), giảm 92,3% prompt tokens và giảm 44,8% độ trễ, đạt hiệu suất nén cao nhất bảng là 12,38 Acc/100 Prompt Tokens (10,88 trên tổng P+G).\n"
           "3. Đánh đổi trung thực của C5: so với nhóm truy xuất, Bootstrap Acc của C5 (36,64%) vẫn thấp hơn C2 (40,43%, chênh -3,76%), C3 (38,79%) và C4 (38,36%). Ngoài ra kiểm toán cho thấy trong phần tiết kiệm token so với C2, 68,8% đến từ cắt hậu truy xuất xuống 3 đoạn và 31,2% đến từ quyết định SKIP của Gating.\n"
           "4. Vì sao có thêm hàng C9 ở cuối bảng? Khi em giữ nguyên quy tắc Gating của C5 nhưng nới hậu truy xuất lên N = 20, K_min = 6 (cắt một lượt từ kết quả Dev B1.5) để chạy đóng băng đúng 1 lần trên Test, C9 đạt 41,43% (Direct 41,47%) — thắng có ý nghĩa thống kê C3 và C4, và đóng kín hoàn toàn khoảng cách với C2 (p = 0,15422). Nhưng đổi lại tổng token vọt lên 547,1 (đắt hơn C2 +14,8%), làm Acc/100 Prompt tụt còn 8,19. Như vậy C5 và C9 định vị rõ hai cực trên đường biên Pareto chứ không thể thắng cả hai trục bằng cách chỉnh ngưỡng cắt trên Bi-encoder.\"")

    add_h3(doc, "Cách nói khi chỉ vào Bảng 3 trên web: Tổng hợp Lát cắt 2 OOD (N = 400 LongMemEval Factual)")
    gp(doc, "**Thứ tự chỉ chuột trong Bảng 3:** Chỉ tổng số mẫu `400` $\\rightarrow$ chỉ hàng `C1` (`4,25%`, `493,38` chunks) $\\rightarrow$ chỉ cột cuối `Lưu lượng Tầng 2 (%)` của `C5/C6` (`10,75%`) $\\rightarrow$ so sánh `C4` với `C5` ở 3 cột `Direct Acc`, `Prompt Tok` và `Tổng (P+G)`.")
    gquote(doc, "Lời giải thích chuẩn khi trình bày Bảng Lát cắt 2 OOD (N = 400)",
           "\"Thưa Thầy, Bảng 3 kiểm tra khả năng tổng quát hóa ngoài phân phối: em mang nguyên bộ tham số F2 đã khóa cứng từ tập Dev LoCoMo sang chạy thẳng trên 400 câu LongMemEval đa phiên (kho 197.352 traces) mà không tinh chỉnh lại bất kỳ ngưỡng nào:\n"
           "1. Trước hết ở hàng C1 (Full-Context): khi lịch sử nền dài tới trung bình 493,38 chunks (3.266,3 tokens), C1 sụp đổ hoàn toàn xuống còn 4,25% Direct (4,26% Bootstrap) do hiệu ứng Lost in the Middle.\n"
           "2. Nhìn cột Lưu lượng Tầng 2 ở C5/C6: dù chuyển sang miền dữ liệu mới dài hơn hẳn, tỷ lệ câu phải gọi Trọng tài TA-ARE vẫn giữ nguyên ở mức 10,75% (43/400 câu), nằm gọn dưới trần thiết kế ≤ 15%.\n"
           "3. So sánh C5 vs C4: Direct Accuracy của C5 là 29,00% (Bootstrap 28,99%) tương đương thống kê với ngưỡng đơn C4 là 31,25% (Bootstrap 31,23%, Exact McNemar p = 0,32843 — không khác biệt có ý nghĩa), nhưng C5 tiếp tục tiết kiệm được 24,5% Prompt Tokens (632,8 vs 837,9) và 18,4% tổng tokens (683,6 vs 837,9).\n"
           "4. Điểm trung thực: trên tập OOD này, C2 (43,00% Direct) vẫn cao hơn đáng kể vì nhóm câu hỏi cập nhật kiến thức theo thời gian (knowledge-update) và suy luận thời gian (temporal) đòi hỏi nhiều đoạn ngữ cảnh và năng lực xếp hạng lại mà Bi-encoder + K_min = 3 chưa đáp ứng hết.\"")

    add_h3(doc, "Cách mở và giải thích nhanh 3 Biểu đồ trong Tab 3")
    gbullet(doc, "**Hình 4.1 (Đường biên Pareto Lát cắt 1):** Chỉ tay vào đường nét đứt nối `C5` $\\rightarrow$ `C3` $\\rightarrow$ `C2` $\\rightarrow$ `C9` để cho Thầy thấy `C1` và `C4` nằm dưới đường biên (bị lấn át), còn `C5` và `C9` là hai cực đánh đổi.")
    gbullet(doc, "**Hình 4.2 (Chuỗi Dev B1.5 vs B2):** Giải thích đường nét đứt `B2` (ngưỡng tích lũy TIGRAG) không vượt được đường nét liền `B1.5` ở cùng mức token (thậm chí tụt ở `th_ρ = 0,8/0,9` do cosine phẳng), và đồ thị bên phải cho thấy cả hai đều làm nhóm nhiễu `Cat 5` thoái hóa khi nhồi quá nhiều ngữ cảnh.")
    gbullet(doc, "**Hình 4.3 (Phân rã theo Category):** Chỉ thẳng `81,6%` phần tăng của `C9` so với `C5` đến từ nhóm dễ `Cat 4`; nhóm suy luận đa bước `Cat 1` vẫn bị trần dưới `18%` ở mọi cấu hình — là bằng chứng thực nghiệm chốt lại nhu cầu nâng cấp Hybrid Retrieval + Reranker ở KLTN.")

    # =========================================================================
    # PHẦN 3: BẢNG TỔNG HỢP KẾT LUẬN KHOA HỌC & ỨNG PHÓ HỎI ĐÁP DEMO
    # =========================================================================
    add_h1(doc, "PHẦN 3. BẢNG ÁNH XẠ KẾT LUẬN KHOA HỌC VÀ MẸO ỨNG PHÓ")

    add_h2(doc, "3.1. Ánh xạ 4 Câu hỏi nghiên cứu (RQ1–RQ4) sang vị trí chứng minh trên Demo")
    gtable(
        doc,
        "Bảng 5. Bảng tra cứu nhanh RQ — Số liệu báo cáo — Màn hình chứng minh",
        ["Câu hỏi nghiên cứu", "Số liệu kiểm định cốt lõi", "Vị trí chứng minh trên Demo", "Kết luận khoa học ngắn gọn"],
        [
            [
                "RQ1 (Chi phí vs Độ chính xác)",
                "`C5`: `36,64%` (`12,38 Acc/100P`); thắng `C1` `+6,06%` ($p<0,001$), giảm `92,3%` prompt tok; thua `C2` `-3,76%` ($p<0,001$); `68,8%` tiết kiệm từ cắt đoạn, `31,2%` từ SKIP.",
                "Tab 1 (Nút 1 & 2, so sánh `C2`) + Tab 2 (tìm kiếm tự do Cut 1)",
                "`C5/C6` giữ cực Pareto tối ưu tài nguyên với đánh đổi độ chính xác có kiểm soát; mức tiết kiệm đến từ cộng hưởng Gating SKIP và cắt hậu truy xuất."
            ],
            [
                "RQ2 (Giá trị Tầng 2 & Δs)",
                "`N=210` câu Tầng 2 (`11,78%`): `C5-v2` đạt `35,24%` vs `C4` `21,43%` ($p=0,00001$); `TA-ARE` phán `YES` `94,29%` (`345,2` tok/lượt); `4/12` SKIP đúng.",
                "Tab 1 (Nút 4 — Mirage) + Tab 2 (Kịch bản 2 & Kịch bản 4)",
                "Cơ chế song tín hiệu + Tầng 2 cứu recall có ý nghĩa thống kê ở vùng mơ hồ/Mirage, nhưng thiên lệch `YES` cao khiến hạ ngưỡng tĩnh `C4=0,44` là đối thủ thực dụng cần cân nhắc."
            ],
            [
                "RQ3 (Tổng quát hóa OOD)",
                "Cut 2 (`N=400`, kho `197.352` traces): lưu lượng Tầng 2 `10,75%` ($\\le 15\\%$); `C5` `28,99%` ngang `C4` `31,23%` ($p=0,32843$), giảm `24,5%` prompt tok; `C1` còn `4,26%`.",
                "Tab 2 (Kịch bản 1: `longmem_118b2229` & lọc Tập Lát cắt 2 OOD)",
                "Bộ tham số đóng băng tổng quát hóa sang dữ liệu đa phiên dài mà không cần hiệu chỉnh lại, tránh được sự sụp đổ của Full-Context."
            ],
            [
                "RQ4 (Đóng gap Accuracy)",
                "Dev: `B1` bão hòa `N=15`; `B1.5` chốt $K_{\\min}^*=6$; `B2` kết quả âm (`Std=0,000` tại `th_ρ=0,8/0,9`). Test `C9`: `41,43%` đóng gap `C2` ($p=0,154$), nhưng tổng tok `547,1` (`+14,8%` vs `C2`).",
                "Tab 1 (chuyển `C5` sang `C9` ở Nút 1) + Tab 2 (Kịch bản 3: `conv-41_qa_0015_cat1`)",
                "Không thể phá vỡ trần Cat 1 (`<18%`) hay vừa đạt đỉnh Accuracy vừa tiết kiệm token bằng cách chỉnh ngưỡng cắt trên nền Bi-encoder; cần Hybrid Retrieval + Reranker cho KLTN."
            ]
        ],
        col_widths_cm=[2.8, 4.4, 3.6, 4.7],
        font_size_pt=9.5,
    )

    add_h2(doc, "3.2. Năm tình huống hỏi đáp nhanh ngay trên màn hình Demo")
    gbullet(doc, "**Nếu Thầy hỏi \"Ở chế độ Dự phòng trên Tab 1 thì phần nào là thật, phần nào là giả lập?\":** Trả lời thẳng: Bước nhúng vector (`all-MiniLM-L6-v2`), truy vấn ChromaDB trên `788` traces thật và `43` gists thật, tính $s_1$, $s_5$, $\\Delta s$, phân chia 4 miền rủi ro và cắt `Adaptive-k` chạy 100% thật. Chế độ Dự phòng chỉ thay phần gọi LLM (`gemma2:9b` và `TA-ARE`) bằng Mock theo đúng công thức đếm ký tự của hệ thống để bảo đảm không treo khi mất mạng; toàn bộ câu trả lời LLM thật nằm ở Tab 2 (`Benchmark Replay`).")
    gbullet(doc, "**Nếu Thầy hỏi \"Tại sao Tab 1 dùng kho Dev (788 traces) mà không dùng kho Test?\":** Trả lời theo Mục 5 Quy tắc nghiên cứu: mọi thao tác trình diễn tương tác hoặc nhập câu hỏi tự do không được phép thực hiện trên tập Test nhằm giữ tính cô lập tuyệt đối cho số liệu nghiệm thu; tập Test được trình diễn nguyên trạng qua log đóng băng ở Tab 2.")
    gbullet(doc, "**Nếu Thầy hỏi \"Tại sao cột Chunks của C1–C3 trên Lát cắt 1 (Tab 2) hiện dấu gạch ngang `—`?\":** Trả lời minh bạch: tệp nhật ký đợt 1 (`stage_c_run1_results.jsonl`) chỉ ghi tổng `prompt_tokens` mà chưa xuất kèm trường `episodes_retrieved` như đợt 2 (`run2`) và `C9`. Em giữ nguyên bản log gốc không sửa tay để bảo toàn tính xác thực, và số lượng chunks trung bình (`5,00` của `C2`, `3,62` mô phỏng của `C3`) đã được giải trình rõ trong ghi chú Bảng 4.1 và Limitations.")
    gbullet(doc, "**Nếu Thầy hỏi \"Trên Tab 1, Nút 3 chỉ ra Semantic Store chạy được, sao trên Tab 2 cột Semantic lại bằng 0?\":** Giải thích ngắn gọn: Nút 3 chứa từ khóa tóm tắt vĩ mô (`recap`, `summarize`) khớp `macro_intent_patterns` của `C6`, còn toàn bộ `2.182` câu hỏi thực tế trong LoCoMo và LongMemEval là hỏi chi tiết sự kiện cụ thể nên `C6` khớp `0%` — chính khoảng lệch giữa dữ liệu benchmark và kịch bản người dùng thực tế này là điểm báo cáo nhấn mạnh trong phần Hạn chế và Hướng phát triển.")
    gbullet(doc, "**Nếu Thầy hỏi \"Vì sao C9 tốn nhiều token hơn C2 ở cả Kịch bản 3 lẫn khi bấm trên Tab 1?\":** Trả lời trực diện: `C9` ép sàn $K_{\\min}=6$ (trên pool $N=20$) khi `RETRIEVE`, tức mỗi lượt truy xuất lấy `6` đoạn so với `5` đoạn cố định của `C2`, cộng thêm `40,7` gating tokens trung bình ở Lát cắt 1 nên tổng token vượt `C2` `+14,8%`. Vì vậy `C9` không thay thế `C5` để tiết kiệm tài nguyên, mà chứng minh rằng khoảng cách `-3,76%` của `C5` hoàn toàn đến từ số lượng đoạn trích bị giữ ít chứ không phải do cổng Gating phân loại sai.")

    out_path = sys.argv[1] if len(sys.argv) > 1 else OUT_DOCX
    try:
        doc.save(out_path)
        print(f"[OK] Saved {out_path}")
        audit_generated_docx(out_path)
    except PermissionError:
        fallback_path = os.path.join(DRAFT_V2_DIR, "HUONG_DAN_DEMO_TRUC_TIEP_GVHD_UPDATED.docx")
        doc.save(fallback_path)
        print(f"[WARN] Original file locked by Word. Saved to {fallback_path}")
        audit_generated_docx(fallback_path)


def audit_generated_docx(path: str) -> None:
    import re
    from docx.oxml.ns import qn

    doc = Document(path)
    items = [p.text for p in doc.paragraphs] + [c.text for t in doc.tables for r in t.rows for c in r.cells]
    joined = "\n".join(items)
    forbidden = ["`", "\\%", "\\tau", "$", "SSOT", "Phiên ", "QUY_TAC", "NGU_CANH", "BANG_TRUY_VET", "NHAT_KY"]
    for pat in forbidden:
        if pat in joined:
            raise AssertionError(f"Forbidden token {pat!r} found in {path}")
    for x in items:
        if re.search(r"(?<!\*)\*\*(?!\*)", x):
            raise AssertionError(f"Leaked '**' found: {x[:100]}")

    stray_stars = []
    for r_el in doc.element.body.findall(f".//{qn('w:r')}"):
        va = r_el.find(f".//{qn('w:vertAlign')}")
        if va is not None and va.get(qn("w:val")) == "superscript":
            continue
        rtxt = "".join(t.text or "" for t in r_el.findall(f".//{qn('w:t')}"))
        if "*" in rtxt:
            stray_stars.append(rtxt[:80])
    if stray_stars:
        raise AssertionError(f"Stray '*' found: {stray_stars[:3]}")

    non_white = [
        (ti, ri, ci, s.get(qn("w:fill")))
        for ti, t in enumerate(doc.tables)
        for ri, r in enumerate(t.rows)
        for ci, c in enumerate(r.cells)
        for s in c._tc.findall(f".//{qn('w:shd')}")
        if s.get(qn("w:fill")) and s.get(qn("w:fill")).upper() not in ("FFFFFF", "AUTO")
    ]
    if non_white:
        raise AssertionError(f"Non-white cells: {non_white[:3]}")

    empty_rows = [
        (ti, ri)
        for ti, t in enumerate(doc.tables)
        for ri, r in enumerate(t.rows)
        if all(not c.text.strip() for c in r.cells)
    ]
    if empty_rows:
        raise AssertionError(f"Blank table rows found: {empty_rows[:5]}")

    vert = doc.element.body.findall(f".//{qn('w:vertAlign')}")
    subs = sum(1 for v in vert if v.get(qn("w:val")) == "subscript")
    sups = sum(1 for v in vert if v.get(qn("w:val")) == "superscript")
    print(f"[AUDIT PASS] Tables={len(doc.tables)}, Paras={len(doc.paragraphs)}, NonWhite=0, Subs={subs}, Sups={sups}")


if __name__ == "__main__":
    main()
