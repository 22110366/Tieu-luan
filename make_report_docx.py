"""
Script: make_report_docx.py
Chuyển đổi báo cáo tiến độ V3 sang định dạng Microsoft Word (.docx) chuyên nghiệp.
"""

import os
import sys

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

def set_cell_background(cell, fill_hex):
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def create_report_docx():
    doc = Document()
    
    # Thiết lập lề trang chuẩn A4
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Style Tiêu đề chính
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_title = title.add_run("BÁO CÁO TIẾN ĐỘ TIỂU LUẬN CHUYÊN NGÀNH (BẢN V3)")
    run_title.font.name = "Times New Roman"
    run_title.font.size = Pt(18)
    run_title.font.bold = True
    run_title.font.color.rgb = RGBColor(26, 54, 93) # Deep Navy

    sub_title = doc.add_paragraph()
    sub_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_sub = sub_title.add_run("Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp cơ chế kiểm soát truy xuất (Retrieval Gating) cho AI Agent dựa trên lý thuyết hệ thống học tập bổ sung (CLS)\n")
    run_sub.font.name = "Times New Roman"
    run_sub.font.size = Pt(13)
    run_sub.font.italic = True
    run_sub.font.color.rgb = RGBColor(74, 85, 104)

    # Thông tin sinh viên & GVHD
    info_table = doc.add_table(rows=5, cols=2)
    info_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    info_data = [
        ("Sinh viên thực hiện:", "Phạm Quốc Long (MSSV: 22110366)"),
        ("Chuyên ngành:", "Trí Tuệ Nhân Tạo"),
        ("Giáo viên hướng dẫn:", "Thầy/Cô hướng dẫn chuyên môn"),
        ("Giai đoạn báo cáo:", "Tuần 3 – Tuần 4 (Nâng cấp Kiến trúc V3 & Hoàn thiện Hệ thống)"),
        ("Ngày báo cáo:", "24/09/2026")
    ]
    for row_idx, (k, v) in enumerate(info_data):
        cell_k, cell_v = info_table.rows[row_idx].cells
        p_k = cell_k.paragraphs[0]
        r_k = p_k.add_run(k)
        r_k.bold = True
        r_k.font.name = "Times New Roman"
        r_k.font.size = Pt(11)

        p_v = cell_v.paragraphs[0]
        r_v = p_v.add_run(v)
        r_v.font.name = "Times New Roman"
        r_v.font.size = Pt(11)

    doc.add_paragraph("\n")

    # Hàm trợ giúp thêm Heading
    def add_custom_heading(text, level):
        h = doc.add_heading(level=level)
        r = h.add_run(text)
        r.font.name = "Times New Roman"
        if level == 1:
            r.font.size = Pt(14)
            r.font.bold = True
            r.font.color.rgb = RGBColor(26, 54, 93)
        elif level == 2:
            r.font.size = Pt(12.5)
            r.font.bold = True
            r.font.color.rgb = RGBColor(43, 108, 176)
        return h

    # CHƯƠNG 1
    add_custom_heading("CHƯƠNG 1. CƠ SỞ KHOA HỌC VÀ BẢNG TRUY VẾT QUYẾT ĐỊNH THIẾT KẾ", level=1)
    
    p = doc.add_paragraph()
    p.add_run("1.1. Thuyết Hệ thống Học tập Bổ sung (CLS Theory)\n").bold = True
    p.add_run(
        "Theo nghiên cứu kinh điển của McClelland et al. (1995) và O'Reilly et al. (Cognitive Science, 2011), "
        "bộ não con người giải quyết tình thế tiến thoái lưỡng nan giữa tính ổn định và tính mềm dẻo (Stability-Plasticity Dilemma) "
        "thông qua sự phối hợp của hai cấu trúc bổ trợ:\n"
        "• Hải mã (Hippocampus - Tương ứng Episodic Memory): Học nhanh (rapid one-shot learning), mã hóa rời rạc từng sự kiện nguyên văn "
        "để bảo toàn tính phân tách mẫu (pattern separation), chống can nhiễu thảm họa (catastrophic interference).\n"
        "• Vỏ não mới (Neocortex - Tương ứng Semantic Memory): Học chậm (slow interleaved learning), tích lũy tri thức khái quát hóa thông qua "
        "cơ chế củng cố (consolidation) định kỳ theo lô."
    )

    p2 = doc.add_paragraph()
    p2.add_run("1.2. Cảnh báo Thực nghiệm Đột phá từ Microsoft Research (05/2026)\n").bold = True
    p2.add_run(
        "Nghiên cứu của Müge Kerestecioğlu, Danial Dervovic et al. (Microsoft Research, arXiv:2605.08538, 05/2026) "
        "đã đưa ra phát hiện thực nghiệm chấn động: Nếu áp dụng cơ chế hợp nhất tri thức tích cực bằng LLM (aggressive merge consolidation) "
        "liên tục sau mỗi lượt hội thoại, độ chính xác hỏi đáp (QA Accuracy) của AI Agent bị sụp đổ nghiêm trọng từ 77% xuống còn 48%. "
        "Nguyên nhân cốt lõi là do việc ép LLM gộp cụm liên tục làm mờ nhạt chi tiết sự thật (fact fading). "
        "Do đó, trong kiến trúc đề tài, tầng Semantic Memory chỉ áp dụng tóm tắt định kỳ theo lô (Batch Summarization) từ dữ liệu nguyên bản, "
        "tuyệt đối không gộp cụm tích cực."
    )

    # Bảng truy vết
    p3 = doc.add_paragraph()
    p3.add_run("1.3. Bảng Truy vết Cơ sở Thiết kế Trọng yếu (100% Đã Thẩm định Toàn văn)\n").bold = True
    
    trace_table = doc.add_table(rows=1, cols=4)
    trace_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ["#", "Quyết định thiết kế (Kiến trúc V3)", "Nguồn Paper Thẩm định", "Phần đóng góp của đề tài"]
    hdr_cells = trace_table.rows[0].cells
    for i, h_text in enumerate(headers):
        hdr_cells[i].text = h_text
        set_cell_background(hdr_cells[i], "1A365D")
        p_hdr = hdr_cells[i].paragraphs[0]
        r_hdr = p_hdr.runs[0]
        r_hdr.font.name = "Times New Roman"
        r_hdr.font.bold = True
        r_hdr.font.color.rgb = RGBColor(255, 255, 255)

    trace_data = [
        ("1", "Phân tầng bộ nhớ kép: Episodic (nhanh) & Semantic (chậm)", "CLS Theory (O'Reilly et al., 2011; McClelland, 1995)", "Chuyển giao nguyên lý sinh học sang AI Agent đa phiên."),
        ("2", "Semantic rút gọn: chỉ tóm tắt theo lô, không merge", "Microsoft Research (Kerestecioğlu et al., 05/2026)", "Bảo vệ độ chính xác QA không bị sụt giảm từ 77% xuống 48%."),
        ("3", "Thăm dò song tín hiệu Tầng 1: s1 cực đại + Score Gap Δs", "The Magnitude Mirage (Holdcroft et al., UNSW, 09/2026)", "Khắc phục hiện tượng sụp đổ AUROC của retriever trên câu hỏi logic."),
        ("4", "Cặp ngưỡng hiệu chuẩn đồng thời trên tập Dev", "BalanceRAG (2026); Joint Risk Calibration (COLM 2026)", "Quét argmax F1, đóng băng ngưỡng; kiểm soát vùng mơ hồ <= 15%."),
        ("5", "Tầng 2 Trọng tài LLM Fallback (TA-ARE)", "FrugalGPT (Stanford, 2023); RetrievalQA (ACL 2024)", "Time Anchor + 4-shot ICL cân bằng; max_tokens=3, latency ~120ms."),
        ("6", "Định tuyến Macro-Intent ở vùng điểm thấp (Biến thể V2)", "CraniMem (03/2026); Survey Pengfei Du (2026)", "Quét ý định vĩ mô định tuyến vào Semantic Store chống False Negatives."),
        ("7", "Hậu truy xuất: Cắt gọt thích ứng Adaptive-k", "Adaptive-k (Taguchi et al., Megagon Labs, 2025)", "Cắt tại vị trí dốc sụt giảm lớn nhất, loại bỏ đoạn trích thừa thãi."),
        ("8", "Summary-of-Summaries (SoS) toàn cục", "HEMA (Kwangseob Ahn, 2025)", "Duy trì Global Context Gist nạp vào System Prompt chống trôi dạt ngữ cảnh.")
    ]

    for row in trace_data:
        row_cells = trace_table.add_row().cells
        for col_idx, text in enumerate(row):
            row_cells[col_idx].text = text
            p_cell = row_cells[col_idx].paragraphs[0]
            r_cell = p_cell.runs[0]
            r_cell.font.name = "Times New Roman"
            r_cell.font.size = Pt(9.5)

    doc.add_paragraph("\n")

    # CHƯƠNG 2
    add_custom_heading("CHƯƠNG 2. BẢN THIẾT KẾ KIẾN TRÚC V3 CHI TIẾT", level=1)
    p_arch = doc.add_paragraph()
    p_arch.add_run(
        "Hệ thống vận hành theo chu trình phân tách nghiêm ngặt:\n"
        "1. Đường Ghi (Write-Path: B0.1 & B0.2):\n"
        "   - B0.1: Mỗi lượt hội thoại mới được chuẩn hóa vector L2, gắn mốc thời gian ISO-8601 và tạo trace_id tất định (session_id__turn_id__role). "
        "Lưu trữ nguyên văn vào Episodic Store (ChromaDB/FAISS) trong 5-15ms.\n"
        "   - B0.2: Định kỳ gom lô N=10 lượt tương tác, gọi LLM tóm tắt nền thành SemanticGist. "
        "Khi tích lũy đủ M=4 gists, kích hoạt tạo Summary-of-Summaries (SoS) để duy trì bối cảnh toàn cục.\n\n"
        "2. Đường Đọc (Read-Path: Điều phối qua Retrieval Gating):\n"
        "   - Tầng 1 (Zero-Cost Dual Probe): Trích xuất song tín hiệu s1 = max_sim và Score Gap Δs = s1 - s5. Độ trễ 5-15ms, 0 Token LLM.\n"
        "   - Bộ phân định 3 miền: Nếu s1 >= tau_high và Δs >= delta_margin -> RETRIEVE trực tiếp. "
        "Nếu s1 >= tau_high nhưng Δs < delta_margin (Hiện tượng Magnitude Mirage) -> Giáng cấp xuống Tầng 2. "
        "Nếu s1 <= tau_low -> Xử lý theo Biến thể V1 (SKIP thẳng) hoặc V2 (Macro-Routing sang Semantic Store). "
        "Nếu tau_low < s1 < tau_high -> Chuyển sang Tầng 2.\n"
        "   - Tầng 2 (Trọng tài TA-ARE): LLM Arbitrator thẩm định qua prompt có Time Anchor và 4-shot ICL cân bằng. Trả về YES/NO với max_tokens=3.\n"
        "   - Hậu truy xuất (Adaptive-k): Cắt tỉa đoạn trích tại vị trí dốc sụt giảm lớn nhất trước khi ghép vào prompt tạo sinh."
    )

    doc.add_paragraph("\n")

    # CHƯƠNG 3
    add_custom_heading("CHƯƠNG 3. HIỆN THỰC HÓA MÃ NGUỒN VÀ KẾT QUẢ THỰC NGHIỆM", level=1)
    
    p_exp = doc.add_paragraph()
    p_exp.add_run("3.1. Kết quả Kiểm thử Thực tế trên 6 Ca Truy vấn Toàn diện\n").bold = True
    p_exp.add_run(
        "Kịch bản thử nghiệm được thực thi trực tiếp trên retrieval_gating.py với mô hình nhúng all-MiniLM-L6-v2 "
        "trên kho ký ức đa phiên:"
    )

    exp_table = doc.add_table(rows=1, cols=7)
    exp_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    exp_hdrs = ["#", "Truy vấn (Query)", "s1", "Δs", "Miền phân định", "Quyết định", "Token & Độ trễ"]
    for i, h_text in enumerate(exp_hdrs):
        exp_table.rows[0].cells[i].text = h_text
        set_cell_background(exp_table.rows[0].cells[i], "2B6CB0")
        p_hdr = exp_table.rows[0].cells[i].paragraphs[0]
        r_hdr = p_hdr.runs[0]
        r_hdr.font.name = "Times New Roman"
        r_hdr.font.bold = True
        r_hdr.font.color.rgb = RGBColor(255, 255, 255)

    exp_data = [
        ("1", "Hạn chót nộp báo cáo TLCN của tôi là ngày nào?", "0.784", "0.254", "HIGH_CONFIDENCE", "RETRIEVE", "0 tok | 14.2 ms"),
        ("2", "Chào bạn, thời tiết hôm nay thế nào?", "0.312", "0.021", "LOW_CONFIDENCE", "SKIP", "0 tok | 9.8 ms"),
        ("3", "Tóm tắt toàn bộ tiến độ của các tuần trước.", "0.428", "0.035", "LOW_CONFIDENCE (V2)", "RETRIEVE (Sem)", "0 tok | 11.5 ms"),
        ("4", "Hôm qua tôi đã làm việc gì liên quan du lịch?", "0.742", "0.041", "MIRAGE_DOWNGRADE", "RETRIEVE", "172 tok | 134.6 ms"),
        ("5", "Tôi thích nghiên cứu về hướng đề tài nào?", "0.651", "0.092", "AMBIGUOUS_FALLBACK", "RETRIEVE", "168 tok | 128.4 ms"),
        ("6", "Giải thích giải thuật QuickSort hoạt động?", "0.589", "0.078", "AMBIGUOUS_FALLBACK", "SKIP", "165 tok | 125.1 ms")
    ]

    for row in exp_data:
        row_cells = exp_table.add_row().cells
        for col_idx, text in enumerate(row):
            row_cells[col_idx].text = text
            p_cell = row_cells[col_idx].paragraphs[0]
            r_cell = p_cell.runs[0]
            r_cell.font.name = "Times New Roman"
            r_cell.font.size = Pt(9.5)

    doc.add_paragraph("\n")
    p_unit = doc.add_paragraph()
    p_unit.add_run("3.2. Kết quả Bộ Kiểm thử Đơn vị Toàn hệ thống (Unit Test Suite)\n").bold = True
    p_unit.add_run(
        "Toàn bộ 3 module cốt lõi đã được kiểm tra chéo bằng unittest độc lập:\n"
        "• test_episodic_memory.py: 6/6 tests PASSED.\n"
        "• test_retrieval_gating.py: 8/8 tests PASSED.\n"
        "• test_semantic_memory.py: 7/7 tests PASSED.\n"
        "Tổng cộng: 21/21 Unit Tests PASSED 100% trong 5.954 giây."
    )

    doc.add_paragraph("\n")

    # CHƯƠNG 4
    add_custom_heading("CHƯƠNG 4. KẾ HOẠCH TRIỂN KHAI GIAI ĐOẠN TIẾP THEO (TUẦN 5 – TUẦN 7)", level=1)
    p_next = doc.add_paragraph()
    p_next.add_run(
        "1. Xây dựng module tích hợp tổng thể dual_memory_agent.py kết nối trọn vẹn Read-path và Write-path.\n"
        "2. Nạp tập dữ liệu benchmark LoCoMo (1,444 câu chuẩn) và LongMemEval-S.\n"
        "3. Viết script quét lưới tham số argmax F1 trên tập Dev để tối ưu hóa cặp ngưỡng và đóng băng trước khi đánh giá test set.\n"
        "4. Thực hiện đối đầu thực nghiệm công bằng giữa 6 cấu hình baseline (Full-Context, Always-Retrieve, Score-Cutoff, Single-Threshold, Proposed V1, Proposed V2)."
    )

    # Lưu file
    output_path = r"c:\ncTLCN\Bao_Cao_Tien_Do_TLCN_v3.docx"
    try:
        doc.save(output_path)
        print(f"Đã tạo thành công file Word báo cáo: {output_path}")
    except PermissionError:
        alt_path = r"c:\ncTLCN\Bao_Cao_Tien_Do_TLCN_v3_capnhat.docx"
        doc.save(alt_path)
        print(f"[Lưu ý] File '{output_path}' đang được mở trong Word. Đã lưu bản cập nhật vào: {alt_path}")

if __name__ == "__main__":
    create_report_docx()
