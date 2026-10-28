# -*- coding: utf-8 -*-
with open('BANG_TRUY_VET_CO_SO.md', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find where "## 2. Tổng kết tiến độ hoàn thiện cơ sở học thuật" starts
split_idx = -1
for i, line in enumerate(lines):
    if "## 2. Tổng kết tiến độ hoàn thiện cơ sở học thuật" in line:
        split_idx = i
        break

if split_idx == -1:
    print("Could not find section 2")
    exit(1)

part1 = lines[:split_idx]

rows_34_36 = """### Dòng 34. Cơ chế tự phản ánh và sinh token kiểm soát truy xuất thích ứng (Self-RAG)
- **Quyết định thiết kế / Đối sánh**: Căn cứ đối sánh học thuật cho cơ chế Adaptive Retrieval; làm rõ ranh giới giữa hướng tiếp cận can thiệp trọng số mô hình (fine-tuning) và cơ chế Zero-shot Gating qua API của đề tài.
- **Nguồn cơ sở học thuật (Paper / arXiv)**:
  - *Akari Asai, Zeqiu Wu, Yizhong Wang, Avirup Sil, Hannaneh Hajishirzi (University of Washington, Allen Institute for AI, IBM Research AI)*: "Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection", *The Twelfth International Conference on Learning Representations (ICLR 2024)*, **arXiv:2310.11511**.
- **File gốc trên đĩa**: `Self-RAG (Asai et al., ICLR 2024).pdf` (30 trang, đã lưu trữ và xác minh toàn văn ngày 28/10/2026).
- **Trạng thái**: Đã đọc toàn văn.
- **Mức liên quan**: Tương tự / Đối sánh học thuật.
- **Khác biệt bối cảnh & Đóng góp riêng**: Self-RAG yêu cầu huấn luyện lại (supervised fine-tuning) toàn bộ mô hình LLM với tập từ vựng bổ sung (reflection tokens như `[Retrieve]`, `[IsREL]`, `[IsSUP]`), hoàn toàn không thể áp dụng cho các mô hình đóng qua API thương mại và chỉ áp dụng cho hỏi đáp đơn lượt. Đề tài phát triển cơ chế Dual-Signal Cascade Gating 2 tầng hoàn toàn Zero-shot qua API trên mô hình đóng băng, áp dụng chuyên biệt cho bộ nhớ tác tử AI dài hạn.

### Dòng 35. Cơ chế truy xuất chủ động dự đoán tương lai trong quá trình sinh (FLARE)
- **Quyết định thiết kế / Đối sánh**: Căn cứ đối sánh học thuật cho nhóm phương pháp Active Retrieval; làm nổi bật sự đánh đổi giữa độ trễ decoding và chi phí tài nguyên.
- **Nguồn cơ sở học thuật (Paper / arXiv)**:
  - *Zhengbao Jiang, Frank F. Xu, Luyu Gao, Zhiqing Sun, Qian Liu, Jane Dwivedi-Yu, Yiming Yang, Jamie Callan, Graham Neubig (Carnegie Mellon University, Sea AI Lab, FAIR Meta)*: "Active Retrieval Augmented Generation", *Empirical Methods in Natural Language Processing (EMNLP 2023)*, **arXiv:2305.06983**.
- **File gốc trên đĩa**: `FLARE (Jiang et al., EMNLP 2023).pdf` (24 trang, đã lưu trữ và xác minh toàn văn ngày 28/10/2026).
- **Trạng thái**: Đã đọc toàn văn.
- **Mức liên quan**: Tương tự / Đối sánh học thuật.
- **Khác biệt bối cảnh & Đóng góp riêng**: FLARE can thiệp ở cấp độ giải mã token (token-level decoding) trong quá trình sinh (khi xác suất token $p(w_t) < \\theta$ thì dừng lại, lấy câu dự đoán làm query để tìm kiếm và sinh lại câu), đòi hỏi truy cập phân bố logprob của token (vốn bị hạn chế hoặc không cung cấp trên nhiều API thương mại) và gây bùng nổ độ trễ do sinh đi sinh lại nhiều lần. Đề tài thực hiện kiểm soát phân tầng ngay tại cổng đọc (Read-Path Gate) trước khi bước vào pha sinh, đưa ra quyết định tức thì chỉ sau 5–15 ms ở Tầng 1 mà không cần can thiệp vào bộ giải mã token.

### Dòng 36. Cơ chế điều phối truy xuất dựa trên độ phức tạp của câu hỏi (Adaptive-RAG)
- **Quyết định thiết kế / Đối sánh**: Căn cứ đối sánh học thuật cho việc phân nhánh xử lý theo độ khó của truy vấn (không truy xuất vs truy xuất đơn bước vs truy xuất đa bước).
- **Nguồn cơ sở học thuật (Paper / arXiv)**:
  - *Soyeong Jeong, Jinheon Baek, Sukmin Cho, Sung Ju Hwang, Jong C. Park (KAIST)*: "Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models through Question Complexity", *North American Chapter of the Association for Computational Linguistics (NAACL 2024)*, **arXiv:2403.14403**.
- **File gốc trên đĩa**: `Adaptive-RAG (Jeong et al., NAACL 2024).pdf` (15 trang, đã tải và xác minh toàn văn ngày 28/10/2026).
- **Trạng thái**: Đã đọc toàn văn.
- **Mức liên quan**: Tương tự / Đối sánh học thuật.
- **Khác biệt bối cảnh & Đóng góp riêng**: Adaptive-RAG đòi hỏi phải thu thập dữ liệu và huấn luyện một mô hình phân loại nơ-ron riêng biệt (như T5-large hay RoBERTa-large) để dự đoán độ phức tạp truy vấn, hoàn toàn bỏ qua phân bố hình học của điểm tương đồng trong không gian vector (không có cơ chế Zero-Cost Dual Probe $s_1$ và $\\Delta s$), và chỉ áp dụng cho văn bản tài liệu tĩnh Open-domain. Đề tài tận dụng trực tiếp đặc trưng hình học của vector store ở Tầng 1 và trọng tài LLM siêu nhẹ TA-ARE ở Tầng 2, không cần huấn luyện thêm bất kỳ thành phần nào và vận hành trên kiến trúc bộ nhớ kép mô phỏng nhận thức não bộ.

---

## 2. Tổng kết tiến độ hoàn thiện cơ sở học thuật

* **Hiện có 36 dòng truy vết tương ứng cho các quyết định kỹ thuật cốt lõi trong Kiến trúc V3, phạm vi thực nghiệm hai lát cắt, đóng cấu hình ngoài phạm vi và các phát hiện thực nghiệm then chốt, đối chiếu từ 28 tài liệu nghiên cứu đã đọc toàn văn, kiểm chứng môi trường API thực tế và dữ liệu benchmark thực nghiệm.**
* Trong đó, **27/36 dòng** đã có cơ sở học thuật trực tiếp hoặc tương tự được kiểm chứng từ các công trình đã xuất bản; **9/36 dòng (Dòng 19, 20, 21, 22, 23, 24, 26, 28, 31)** là phương pháp luận ánh xạ benchmark, phát hiện thực nghiệm, cập nhật phiên bản mô hình, chuẩn hóa đo lường token API, loại bỏ confounder ngôn ngữ, thay thế mô hình cục bộ, giải pháp proxy tạm thời, bằng chứng thực nghiệm định lượng về Gating 2 tầng và quyết định dừng cấu hình ngoài phạm vi của riêng đề tài có nêu rõ bằng chứng và Limitations.
* Riêng **4/36 dòng (Dòng 7: Tốc độ suy giảm $\\lambda$ của Semantic Store; Dòng 18: Chính sách cắt tỉa theo mốc thời gian `prune_before_timestamp`; Dòng 24: Thay thế gemma2:9b cục bộ do hạn ngạch API; Dòng 26: Dùng proxy tạm thời cho 1.557 câu C3)** được gắn nhãn minh bạch là **GIẢ THUYẾT/HEURISTIC TẠM THỜI** (không tự nhận là kiến thức đã có hay hoàn tất 100%).
* Giá trị cặp ngưỡng $(\\tau_{\\text{low}}, \\tau_{\\text{high}})$ cùng biên phân kỳ $\\delta_{\\text{margin}}$ và sàn cắt tỉa $K_{\\text{min}}=3$ được chính thức xác định là tham số cần quét thực nghiệm $\\arg\\max F_1$ trên dev set theo đúng quy trình chuẩn mực của Loghmani (Salesforce, 2026) và Roychowdhury et al. (Ericsson R&D, 2024/2025).
* Toàn bộ cơ sở lý luận, bảng đối chiếu và mã nguồn đều tuân thủ nghiêm ngặt 11 điều luật nghiên cứu tại [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md).
"""

# Let's remove old lines from split_idx onwards and append rows_34_36
new_content = "".join(part1) + rows_34_36

with open('BANG_TRUY_VET_CO_SO.md', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("Updated BANG_TRUY_VET_CO_SO.md successfully with 36 rows!")

