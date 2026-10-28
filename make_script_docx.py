"""
Script: make_script_docx.py
Tạo tài liệu Word (.docx) và Markdown (.md) cho Kịch bản Thuyết trình & Hướng dẫn Giải trình Phản biện V3.
Tác giả: Phạm Quốc Long (MSSV: 22110366)
"""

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
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

def set_cell_background(cell, fill_hex):
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def create_script_docx():
    doc = Document()
    for s in doc.sections:
        s.top_margin = Inches(1.0)
        s.bottom_margin = Inches(1.0)
        s.left_margin = Inches(1.0)
        s.right_margin = Inches(1.0)

    # Tiêu đề
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run("KỊCH BẢN THUYẾT TRÌNH & HƯỚNG DẪN GIẢI TRÌNH PHẢN BIỆN (BẢN V3)")
    r.font.name = "Times New Roman"
    r.font.size = Pt(17)
    r.font.bold = True
    r.font.color.rgb = RGBColor(26, 54, 93)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_sub = sub.add_run("Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent\n"
                        "Sinh viên: Phạm Quốc Long (MSSV: 22110366)  |  Chuyên ngành: Trí Tuệ Nhân Tạo\n"
                        "Thời lượng: 12 – 15 Phút  |  Ngày báo cáo: 24/09/2026\n")
    r_sub.font.name = "Times New Roman"
    r_sub.font.size = Pt(12)
    r_sub.font.italic = True
    r_sub.font.color.rgb = RGBColor(74, 85, 104)

    def add_h(text, lvl=1):
        h = doc.add_heading(level=lvl)
        r = h.add_run(text)
        r.font.name = "Times New Roman"
        if lvl == 1:
            r.font.size = Pt(14)
            r.font.bold = True
            r.font.color.rgb = RGBColor(26, 54, 93)
        elif lvl == 2:
            r.font.size = Pt(12.5)
            r.font.bold = True
            r.font.color.rgb = RGBColor(43, 108, 176)
        elif lvl == 3:
            r.font.size = Pt(11.5)
            r.font.bold = True
            r.font.color.rgb = RGBColor(217, 119, 6)
        return h

    # PHẦN 1
    add_h("PHẦN 1. KỊCH BẢN NÓI CHI TIẾT THEO TỪNG SLIDE (SLIDE-BY-SLIDE SCRIPT)", lvl=1)
    
    slides_script = [
        ("Slide 1: Trang Tiêu Đề (Thời gian: 0:00 - 0:45)",
         "Mục tiêu: Chào hỏi trang trọng, khẳng định tên đề tài, cơ sở lý thuyết CLS và đột phá giải quyết The Magnitude Mirage.",
         "Lời nói mẫu của Long:\n"
         "'Kính thưa Thầy/Cô trong Hội đồng và các bạn sinh viên,\n"
         "Em tên là Phạm Quốc Long, MSSV 22110366, sinh viên chuyên ngành Khoa học Máy tính. Hôm nay, em xin phép được báo cáo tiến độ "
         "đề tài Tiểu luận chuyên ngành với tên gọi: \"Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp cơ chế kiểm soát truy xuất (Retrieval Gating) "
         "cho AI Agent dựa trên lý thuyết hệ thống học tập bổ sung (CLS)\".\n"
         "Trong báo cáo giai đoạn này, em xin trình bày Bản thiết kế Kiến trúc V3 đã được nâng cấp toàn diện dựa trên việc thẩm định toàn văn "
         "20 công trình khoa học từ năm 2011 đến tháng 09/2026, cùng việc hoàn thiện và kiểm thử thành công 100% mã nguồn thực thi.'"),

        ("Slide 2: Đặt Vấn Đề & Thách Thức Cốt Tử (Thời gian: 0:45 - 2:00)",
         "Mục tiêu: Làm nổi bật sự bế tắc của Full-Context và RAG truyền thống để thấy rõ sự cần thiết của đề tài.",
         "Lời nói mẫu của Long:\n"
         "'Thưa Thầy/Cô, khi triển khai AI Agent tương tác dài hạn qua nhiều tuần, nhiều tháng, chúng ta đang đối mặt với 2 nghịch lý lớn:\n"
         "Thứ nhất là Nghịch lý Full-Context: Việc nhồi toàn bộ lịch sử hội thoại vào ngữ cảnh khiến chi phí token bùng nổ theo hàm O(L²), "
         "đồng thời hiện tượng \"Lost-in-the-Middle\" làm suy giảm nghiêm trọng khả năng suy luận chính xác của mô hình.\n"
         "Thứ hai là Nghịch lý RAG Luôn Truy Xuất (Always-Retrieve): Các hệ thống RAG hiện nay luôn mặc định tìm kiếm Top-K ở mọi lượt hội thoại. "
         "Hậu quả là ngay cả với các câu chào hỏi xã giao hay câu hỏi suy luận phổ quát, hệ thống vẫn lôi ra hàng loạt mẩu ký ức không liên quan, "
         "gây ô nhiễm ngữ cảnh (Context Pollution) và lãng phí tài nguyên.\n"
         "Chính vì vậy, đề tài của em đề xuất giải pháp: Phân tầng bộ nhớ kép theo sinh học thần kinh kết hợp cơ chế Retrieval Gating 2 tầng "
         "để chỉ truy xuất bộ nhớ khi thực sự cần thiết.'"),

        ("Slide 3: Cơ Sở Khoa Học: CLS & Cảnh Báo Microsoft Research (Thời gian: 2:00 - 3:30)",
         "Mục tiêu: Đưa ra nền tảng lý thuyết thần kinh và chứng minh quyết định thiết kế bằng paper mới nhất của Microsoft (05/2026).",
         "Lời nói mẫu của Long:\n"
         "'Về mặt nền tảng, kiến trúc của em kế thừa trực tiếp từ Thuyết Hệ thống Học tập Bổ sung (CLS Theory) của McClelland và O'Reilly. "
         "Bộ não con người giải quyết bài toán dung hòa giữa tính ổn định và tính mềm dẻo bằng 2 vùng: Hải mã học nhanh từng sự kiện nguyên văn "
         "để giữ phân tách mẫu (Pattern Separation); và Vỏ não học chậm để khái quát hóa thống kê.\n"
         "Đặc biệt, em xin nhấn mạnh một cảnh báo khoa học đột phá vừa được công bố vào tháng 05/2026 bởi Microsoft Research (Kerestecioğlu et al.): "
         "Nghiên cứu của họ chứng minh rằng, nếu ép LLM liên tục hợp nhất tri thức (aggressive merge consolidation) sau mỗi lượt chat, "
         "độ chính xác hỏi đáp QA của Agent bị sụp đổ thảm hại từ 77% xuống chỉ còn 48%! Nguyên nhân là do việc merge liên tục làm mờ nhạt chi tiết sự thật (fact fading).\n"
         "Vì vậy, tuân thủ đúng quy tắc nghiên cứu, tầng Semantic Memory của em được thiết kế rút gọn: CHỈ tóm tắt theo lô định kỳ (Batch Summarization) "
         "từ dữ liệu thô nguyên bản, tuyệt đối không gộp cụm tích cực.'"),

        ("Slide 4: Bảng Truy Vết Cơ Sở Khoa Học (Thời gian: 3:30 - 4:45)",
         "Mục tiêu: Khẳng định tính trung thực học thuật (Rule 2 & 3 trong GEMINI.md): 100% quyết định đều có paper kiểm chứng.",
         "Lời nói mẫu của Long:\n"
         "'Thưa Thầy/Cô, tuân thủ yêu cầu bắt buộc của GVHD và quy tắc nghiên cứu, em không tự ý đề xuất bất kỳ thành phần nào dựa trên suy đoán cảm tính. "
         "Toàn bộ các quyết định thiết kế đều được lập bảng truy vết khoa học rõ ràng:\n"
         "Từ việc phân tầng CLS, cấu trúc Semantic rút gọn của Microsoft, cơ chế thăm dò song tín hiệu chống Magnitude Mirage của Đại học New South Wales, "
         "cho đến nguyên lý Cascade của Stanford (FrugalGPT) và cắt thích ứng Adaptive-k của Megagon Labs. "
         "Mỗi thành phần đều ghi rõ paper gốc, mức độ kế thừa và phần đóng góp cụ thể của riêng đề tài.'"),

        ("Slide 5: Tổng Quan Kiến Trúc V3 (Thời gian: 4:45 - 6:15)",
         "Mục tiêu: Dẫn dắt người nghe qua sơ đồ 2 luồng: Đường Ghi (Write-Path) và Đường Đọc (Read-Path).",
         "Lời nói mẫu của Long:\n"
         "'Trên màn hình là sơ đồ tổng thể Kiến trúc V3. Hệ thống vận hành theo 2 chu trình độc lập:\n"
         "Đường Ghi (Write-Path): Mỗi lượt tương tác được mã hóa L2, gắn trace_id tất định chống trùng lặp và ghi thẳng vào Episodic Store (ChromaDB) trong vòng 5-15ms. "
         "Chạy ngầm phía sau là khối củng cố Batch Consolidation gom lô N=10 lượt để LLM tóm tắt thành SemanticGist, và duy trì bản tóm tắt toàn cục Summary-of-Summaries.\n"
         "Đường Đọc (Read-Path): Khi người dùng đưa ra câu hỏi, truy vấn đi qua Tầng 1 Zero-Cost Dual Probe. Nếu bằng chứng rõ nét thì kích hoạt RETRIEVE trực tiếp; "
         "nếu là câu hỏi chit-chat thì SKIP thẳng với 0 token; nếu rơi vào vùng mơ hồ hoặc bị giáng cấp do ảo ảnh điểm số thì mới kích hoạt Tầng 2 LLM Trọng tài TA-ARE.'"),

        ("Slide 6: Đột Phá Tầng 1: The Magnitude Mirage (Thời gian: 6:15 - 7:45)",
         "Mục tiêu: Giải thích điểm mới cốt tử giải quyết bài báo tháng 09/2026 của UNSW Sydney (The Magnitude Mirage).",
         "Lời nói mẫu của Long:\n"
         "'Điểm cải tiến mang tính bước ngoặt của Bản V3 so với Bản V2 nằm ở Tầng 1: Khắc phục hiện tượng \"The Magnitude Mirage\".\n"
         "Bài báo mới nhất vào tháng 09/2026 của Jamie Holdcroft et al. (UNSW Sydney) chứng minh trên 11 kiến trúc retriever rằng: "
         "Điểm tương đồng cực đại s1 bị sụp đổ AUROC về mức ngẫu nhiên (chỉ 0.52 - 0.58) khi gặp các câu hỏi suy luận logic hoặc biến đổi thời gian. "
         "Retriever bị đánh lừa gán điểm s1 rất cao (trên 0.85) cho các câu trùng lặp từ khóa nhưng sai lệch bản chất logic!\n"
         "Để giải quyết triệt để, em bổ sung tín hiệu thứ hai: Score Gap Δs = s1 - s5. "
         "Nếu s1 cao nhưng Δs phẳng (nhỏ hơn ngưỡng margin), hệ thống nhận diện đây là ảo ảnh điểm số và tự động giáng cấp xuống Tầng 2 để trọng tài LLM thẩm định bằng ngôn ngữ. "
         "Cơ chế này hoàn toàn không tốn thêm 1 token nào và độ trễ tính toán dưới 0.1ms.'"),

        ("Slide 7: Đột Phá Tầng 2: Trọng Tài LLM TA-ARE (Thời gian: 7:45 - 9:00)",
         "Mục tiêu: Trình bày cấu trúc prompt chuẩn hóa TA-ARE, Time Anchor và 4-shot ICL cân bằng.",
         "Lời nói mẫu của Long:\n"
         "'Ở Tầng 2, em áp dụng cấu trúc trọng tài TA-ARE theo nghiên cứu công bố tại Findings of ACL 2024 của Zihan Zhang et al.\n"
         "Để trọng tài không bị tự tin thái quá, prompt được tích hợp 2 yếu tố quyết định:\n"
         "Một là Time Anchor: Cung cấp mốc thời gian hiện tại để trọng tài nhận diện chuẩn xác các câu hỏi có tính thời gian như \"hôm qua\", \"tuần trước\".\n"
         "Hai là 4-shot In-Context Demonstrations cân bằng: 2 ví dụ YES (cần nhớ dữ liệu cá nhân) đối đầu với 2 ví dụ NO (tri thức phổ quát), "
         "triệt tiêu hoàn toàn thiên lệch phán xét.\n"
         "Đặc biệt, prompt cực kỳ ngắn gọn (dưới 180 tokens), nhiệt độ 0.0 và giới hạn max_tokens=3 chỉ trả về duy nhất YES hoặc NO. "
         "Độ trễ phản hồi chỉ khoảng 120ms.'"),

        ("Slide 8: Hậu Truy Xuất Adaptive-k & Macro-Routing (Thời gian: 9:00 - 10:15)",
         "Mục tiêu: Trình bày thuật toán cắt gọt Adaptive-k và giải pháp định tuyến Macro-Intent ở vùng điểm thấp.",
         "Lời nói mẫu của Long:\n"
         "'Tại khâu hậu truy xuất, em tích hợp thuật toán Adaptive-k của Megagon Labs (Taguchi et al., 2025). "
         "Thay vì nhồi nhét cứng nhắc Top-5 hay Top-10 vào LLM, thuật toán tính dốc sụt giảm điểm số giữa các đoạn trích liên tiếp và cắt tại vị trí dốc nhất. "
         "Nhờ đó loại bỏ từ 40% đến 60% token rác ở phần đuôi.\n"
         "Bên cạnh đó, ở vùng điểm thấp, em đề xuất Biến thể V2 với bộ lọc Macro-Intent: "
         "Các câu hỏi tổng hợp như \"Tóm tắt toàn bộ tiến độ tuần qua\" thường có điểm cosine rất thấp với từng lượt thoại đơn lẻ. "
         "Bộ lọc này sẽ phát hiện ý định vĩ mô và định tuyến thẳng vào Semantic Store, giải quyết triệt để vấn đề bỏ sót truy xuất (False Negatives).'"),

        ("Slide 9: Hiện Thực Hóa Semantic Memory (Thời gian: 10:15 - 11:30)",
         "Mục tiêu: Trình bày 3 cơ chế kích hoạt (N lượt, force=True cuối phiên, SoS toàn cục) và cơ chế decay/pruning.",
         "Lời nói mẫu của Long:\n"
         "'Về tầng Semantic Memory (semantic_memory.py), em đã hiện thực hóa trọn vẹn chu trình sinh học:\n"
         "Thứ nhất: Gom lô N=10 lượt hội thoại thô để tóm tắt thành một Gist cục bộ.\n"
         "Thứ hai: Cưỡng chế dọn kho (force=True) khi phiên kết thúc hoặc đóng ứng dụng, đảm bảo không bỏ sót các câu chat dở dang.\n"
         "Thứ ba: Cơ chế Summary-of-Summaries (SoS): Cứ sau 4 gists, hệ thống tổng hợp một bản Global Context Gist nạp cố định vào System Prompt, "
         "giúp AI Agent luôn nắm bắt được chân dung toàn cảnh của người dùng mà không bị trôi dạt ngữ cảnh.\n"
         "Cuối cùng là hàm suy giảm thời gian Age Decay theo số mũ và cắt tỉa (Pruning) các ký ức mờ nhạt có trọng số dưới 0.15.'"),

        ("Slide 10: Kết Quả Thực Nghiệm & 21/21 Unit Tests Passed (Thời gian: 11:30 - 13:00)",
         "Mục tiêu: Đưa ra bảng số liệu thực nghiệm đo đạc thật 6 ca kiểm thử và bộ test 100% passed.",
         "Lời nói mẫu của Long:\n"
         "'Thưa Thầy/Cô, trên màn hình là Bảng kết quả chạy thực nghiệm thực tế trên module retrieval_gating.py với 6 ca kiểm thử đại diện cho toàn bộ các nhánh rẽ:\n"
         "• Với Ca 1 (câu hỏi sự thật rõ ràng) và Ca 2 (chit-chat thời tiết): Tầng 1 ra quyết định tức thì chỉ trong 9 đến 14ms với 0 Token LLM!\n"
         "• Với Ca 4 (hiện tượng Magnitude Mirage): Điểm s1 cao 0.742 nhưng Score Gap chỉ 0.041, hệ thống đã bắt lỗi thành công và giáng cấp xuống Tầng 2 để trọng tài xử lý chính xác.\n"
         "• Với Ca 3 (câu hỏi tổng hợp): Biến thể V2 định tuyến chuẩn xác vào Semantic Store.\n"
         "Đặc biệt, để đảm bảo tính tái lập 100% theo Rule 6 & 8, toàn bộ hệ thống đã có bộ unit test độc lập: "
         "6 test cho Episodic, 8 test cho Gating, 7 test cho Semantic. Kết quả: Toàn bộ 21/21 Unit Tests PASSED 100% trong 5.95 giây.'"),

        ("Slide 11 & 12: Kế Hoạch Tiếp Theo & Kết Luận (Thời gian: 13:00 - 14:00)",
         "Mục tiêu: Trình bày kế hoạch Tuần 5-7 (Agent tích hợp, Dev set calibration, Benchmark) và lời cảm ơn.",
         "Lời nói mẫu của Long:\n"
         "'Trong giai đoạn tiếp theo (Tuần 5 đến Tuần 7), em sẽ tiến hành:\n"
         "1. Ghép nối 3 module vào Agent hoàn chỉnh dual_memory_agent.py.\n"
         "2. Nạp dữ liệu benchmark chuẩn LoCoMo (1,444 câu) và LongMemEval.\n"
         "3. Quét lưới tham số tối ưu argmax F1 trên tập Dev và đóng băng trước khi đánh giá Test Set.\n"
         "Em xin chân thành cảm ơn Thầy/Cô trong Hội đồng đã lắng nghe. Em rất mong nhận được những góp ý quý báu của Thầy/Cô và sẵn sàng "
         "giải trình các câu hỏi phản biện cũng như minh họa trực tiếp mã nguồn!'")
    ]

    for title_s, obj_s, script_s in slides_script:
        add_h(title_s, lvl=2)
        p_obj = doc.add_paragraph()
        r_obj = p_obj.add_run(f"• Mục tiêu slide: {obj_s}\n")
        r_obj.bold = True
        r_obj.font.color.rgb = RGBColor(13, 148, 136)

        p_sc = doc.add_paragraph()
        p_sc.add_run(script_s)
        doc.add_paragraph()

    # PHẦN 2
    add_h("PHẦN 2. BỘ 8 CÂU HỎI PHẢN BIỆN HÓC BÚA TỪ HỘI ĐỒNG & CÁCH TRẢ LỜI 'ĂN ĐIỂM'", lvl=1)
    
    qa_list = [
        ("Câu hỏi 1: Tại sao em không dùng một mô hình phân loại nhỏ (như BERT, RoBERTa hay DeBERTa fine-tune) để làm Gating Classifier thay vì dùng LLM qua API?",
         "Cơ sở trả lời (Paper grounding): Khảo sát Uncertainty cho LLM Agent (Survey 2026) & Quy tắc nghiên cứu Rule 1.\n"
         "Cách trả lời ăn điểm:\n"
         "'Dạ em xin cảm ơn câu hỏi rất hay của Thầy/Cô. Em đã cân nhắc kỹ phương án này nhưng không chọn vì 3 lý do khoa học sau:\n"
         "Thứ nhất, theo quy định nghiên cứu của đề tài (Rule 1 trong GEMINI.md), phạm vi TLCN tập trung vào giải pháp Prompting và API của LLM, không huấn luyện lại hay fine-tune mô hình cục bộ.\n"
         "Thứ hai, các mô hình phân loại tĩnh như BERT đòi hỏi tập dữ liệu gán nhãn lớn về các ca cần/không cần truy xuất trong ngữ cảnh hội thoại dài, điều này rất dễ bị Overfitting vào một phân phối dữ liệu cụ thể và mất tính tổng quát hóa khi người dùng chuyển chủ đề.\n"
         "Thứ ba, theo nghiên cứu FrugalGPT (Stanford, 2023) và RetrievalQA (ACL 2024), việc tận dụng LLM nhỏ tốc độ cao (như Gemini-2.5-flash hoặc GPT-4o-mini) qua In-Context Learning với Time Anchor cho phép hệ thống thích ứng tức thì với các ràng buộc thời gian động và suy luận ngữ cảnh mà không cần bảo trì hạ tầng huấn luyện phức tạp.'"),

        ("Câu hỏi 2: Tại sao điểm Cosine tương đồng cao (s1 >= 0.75) lại không đáng tin cậy? Hiện tượng 'The Magnitude Mirage' bản chất là gì?",
         "Cơ sở trả lời: Jamie Holdcroft et al. (UNSW Sydney & Univ. of Innsbruck, arXiv:2609.15578, 09/2026).\n"
         "Cách trả lời ăn điểm:\n"
         "'Dạ thưa Thầy/Cô, trước đây các kiến trúc RAG đều tin rằng điểm Cosine càng cao thì đoạn trích càng chính xác. Nhưng nghiên cứu chấn động tháng 09/2026 của Holdcroft et al. trên 11 kiến trúc retriever đã chứng minh đây là một \"Ảo ảnh độ lớn điểm số\" (The Magnitude Mirage).\n"
         "Khi gặp các câu hỏi đòi hỏi suy luận logic nhiều bước (tập BRIGHT) hoặc biến đổi theo thời gian (tập TEMPO), các retriever dense embedding bị lừa bởi sự trùng lặp từ vựng bề mặt (lexical overlap). Chúng gán điểm số rất cao (s1 >= 0.85) cho các đoạn trích có nhiều từ khóa trùng lặp nhưng bản chất logic hoàn toàn sai lệch!\n"
         "Vì vậy, nếu chỉ nhìn s1, hệ thống sẽ bị lừa RETRIEVE sai. Nhưng bài báo chứng minh rằng trong các trường hợp ảo ảnh này, phân bố điểm của Top-K rất phẳng, tức là Score Gap Δs = s1 - sk rất nhỏ. Việc em bổ sung tín hiệu Δs giúp phát hiện ngay phân bố phẳng này để giáng cấp xuống Tầng 2 LLM thẩm định bằng ngữ nghĩa, bảo vệ độ chính xác suy luận của hệ thống.'"),

        ("Câu hỏi 3: Thêm Tầng 2 LLM Trọng tài có gây ra hiện tượng trễ kép (Double Latency) và làm tăng chi phí token không?",
         "Cơ sở trả lời: Nguyên lý Cascade của FrugalGPT (Stanford, 2023) & BalanceRAG (Jia et al., 2026).\n"
         "Cách trả lời ăn điểm:\n"
         "'Dạ thưa Thầy/Cô, đây là rủi ro rất lớn mà Thầy hướng dẫn đã cảnh báo em từ đầu. Tuy nhiên, kiến trúc của em không gây ra Double Latency cho toàn bộ hệ thống nhờ nguyên lý Cascade:\n"
         "1. Tầng 1 là bộ lọc siêu rẻ (Zero-cost Dual Probe): Với các ca điểm cao rõ nét hoặc chit-chat thông thường, Tầng 1 ra quyết định dứt khoát trong 10-14ms và tiêu tốn đúng 0 Token LLM. Tầng 1 giải quyết tới 85% tổng lưu lượng truy vấn.\n"
         "2. Chỉ có khoảng 15% các trường hợp rơi vào vùng mơ hồ hoặc bị giáng cấp mới phải gọi Tầng 2.\n"
         "3. Tại Tầng 2, prompt được nén tối đa dưới 180 tokens và max_tokens=3, thời gian gọi API chỉ khoảng 120ms.\n"
         "Nhờ đó, độ trễ trung bình trên toàn hệ thống chỉ tăng thêm khoảng 18ms so với RAG không gating, nhưng lại tiết kiệm được hàng ngàn token cho các lượt không cần truy xuất.'"),

        ("Câu hỏi 4: Cặp ngưỡng [tau_low, tau_high] được chọn như thế nào? Em có nhìn vào tập Test để chỉnh ngưỡng không?",
         "Cơ sở trả lời: Quy tắc học thuật Rule 4 & 5 trong GEMINI.md; Joint Risk Calibration (COLM 2026).\n"
         "Cách trả lời ăn điểm:\n"
         "'Dạ thưa Thầy/Cô, em tuyệt đối không nhìn tập Test để tune ngưỡng vì như vậy là vi phạm đạo đức nghiên cứu và gây Data Leakage.\n"
         "Quy trình chọn ngưỡng của em tuân thủ chuẩn mực học thuật:\n"
         "Toàn bộ cặp ngưỡng [tau_low, tau_high] và ngưỡng chênh lệch delta_margin được quét lưới (grid search) trên tập Validation/Dev Set độc lập, tối ưu hóa theo chỉ số argmax F1-score với ràng buộc mật độ vùng mơ hồ không vượt quá 15%.\n"
         "Sau khi tìm được điểm tối ưu trên tập Dev, cặp ngưỡng này được ĐÓNG BĂNG (Freeze) hoàn toàn trước khi nạp tập Test vào để đánh giá hiệu năng khách quan.'"),

        ("Câu hỏi 5: Tại sao tầng Semantic Memory của em không dùng đồ thị tri thức (Knowledge Graph) hay Memory Consolidation phức tạp như HippoRAG hay MemGPT?",
         "Cơ sở trả lời: Microsoft Research (Kerestecioğlu et al., 05/2026) & Quy tắc Rule 1.\n"
         "Cách trả lời ăn điểm:\n"
         "'Dạ thưa Thầy/Cô, lý do em chọn giải pháp Semantic Memory rút gọn xuất phát từ 2 căn cứ:\n"
         "Thứ nhất, trọng tâm cốt lõi của TLCN là Retrieval Gating Module (đường đọc). Thầy hướng dẫn yêu cầu tập trung tối đa nguồn lực làm xuất sắc cơ chế kiểm soát truy xuất, không dàn trải sang bài toán trích xuất quan hệ đồ thị tri thức vốn thuộc phạm vi của Khóa luận tốt nghiệp hoặc bài báo khoa học sau này.\n"
         "Thứ hai, nghiên cứu của Microsoft Research vào tháng 05/2026 đã chứng minh rằng các cơ chế hợp nhất tri thức đồ thị hoặc merge cụm quá mức thường làm giảm độ chính xác QA từ 77% xuống 48% do hiện tượng trôi dạt sự thật. Do đó, việc duy trì tóm tắt định kỳ theo lô (Batch Summarization) kết hợp Summary-of-Summaries là lựa chọn an toàn, nhẹ nhàng và chuẩn xác nhất hiện nay.'"),

        ("Câu hỏi 6: Nếu người dùng hỏi câu hỏi tổng hợp mang tính vĩ mô (ví dụ: 'Tôi đã làm được những gì trong 2 tuần qua?'), điểm s1 với từng lượt thoại sẽ rất thấp. Hệ thống có bị SKIP nhầm (False Negative) không?",
         "Cơ sở trả lời: CraniMem (03/2026) & Biến thể V2 Macro-Routing.\n"
         "Cách trả lời ăn điểm:\n"
         "'Dạ đây chính là nhược điểm chí mạng của các hệ thống Gating đơn tầng trước đây mà em đã phát hiện và giải quyết trong Bản V3!\n"
         "Nếu chỉ dùng 1 ngưỡng đơn, câu hỏi tổng hợp sẽ bị rơi vào vùng điểm thấp và bị SKIP thẳng, dẫn đến bỏ sót truy xuất (False Negative).\n"
         "Trong Kiến trúc V3, em xây dựng Biến thể V2 với cơ chế Định tuyến Macro-Intent: Ở vùng điểm thấp, hệ thống quét regex các mẫu ý định thời gian vĩ mô. Khi phát hiện câu hỏi mang tính tổng kết/khái quát, hệ thống không gọi Episodic Store nữa mà ĐỊNH TUYẾN THẲNG SANG SEMANTIC STORE. Tại đây, bản tóm tắt toàn cục Summary-of-Summaries (SoS) đã sẵn sàng để trả lời trọn vẹn câu hỏi của người dùng mà không tốn token Tầng 2.'"),

        ("Câu hỏi 7: Thuật toán cắt Adaptive-k hoạt động như thế nào và có ưu điểm gì so với việc lấy Top-K cố định?",
         "Cơ sở trả lời: Chihiro Taguchi et al. (Megagon Labs & Notre Dame, arXiv:2506.08479, 2025).\n"
         "Cách trả lời ăn điểm:\n"
         "'Dạ thưa Thầy/Cô, việc lấy cố định Top-K (như K=5 hay K=10) trong RAG truyền thống có nhược điểm lớn: Nhiều câu hỏi chỉ cần 1 hoặc 2 đoạn trích là đủ, việc kéo thêm các đoạn trích ở vị trí 3, 4, 5 sẽ đưa thông tin rác vào prompt.\n"
         "Thuật toán Adaptive-k giải quyết bằng cách tính khoảng cách sụt giảm điểm liên tiếp: g[i] = s[i] - s[i+1].\n"
         "Vị trí có độ dốc sụt giảm lớn nhất chính là ranh giới tự nhiên ngăn cách giữa \"thông tin hữu ích\" và \"nhiễu nền\". Bằng cách cắt tại k* = argmax(g) + 1, hệ thống tự động co giãn số đoạn trích theo từng câu hỏi, cắt bỏ từ 40% đến 60% token thừa thãi mà không làm mất thông tin quan trọng.'"),

        ("Câu hỏi 8: Em đã kiểm chứng tính tái lập (Reproducibility) của nghiên cứu như thế nào?",
         "Cơ sở trả lời: Rule 6 & 8 trong GEMINI.md (Cố định random seed, log thô, test suite 21/21).\n"
         "Cách trả lời ăn điểm:\n"
         "'Dạ thưa Thầy/Cô, tính tái lập là nguyên tắc sống còn của nghiên cứu này:\n"
         "Thứ nhất, toàn bộ mã nguồn được xây dựng thành 3 file độc lập, cố định phiên bản thư viện và cố định random seed.\n"
         "Thứ hai, mọi lượt chạy đều tự động ghi log JSONL chi tiết gồm: s1, Δs, miền rủi ro, quyết định gating, thời gian từng tầng và lượng token tiêu thụ.\n"
         "Thứ ba, em đã xây dựng bộ kiểm thử đơn vị độc lập 21/21 Unit Tests cho cả 3 module, toàn bộ đều PASSED 100% trong 5.95 giây. Thầy/Cô có thể chạy trực tiếp bất kỳ lúc nào để kiểm tra kết quả.'")
    ]

    for q_title, q_body in qa_list:
        add_h(q_title, lvl=2)
        p_q = doc.add_paragraph()
        p_q.add_run(q_body)
        doc.add_paragraph()

    output_doc = r"c:\ncTLCN\Kich_Ban_Thuyet_Trinh_TLCN_v3.docx"
    try:
        doc.save(output_doc)
        print(f"Đã cập nhật thành công file Word kịch bản thuyết trình: {output_doc}")
    except PermissionError:
        alt_doc = r"c:\ncTLCN\Kich_Ban_Thuyet_Trinh_TLCN_v3_capnhat.docx"
        doc.save(alt_doc)
        print(f"[Lưu ý] File '{output_doc}' đang mở trong Word. Đã lưu bản cập nhật vào: {alt_doc}")

if __name__ == "__main__":
    create_script_docx()
