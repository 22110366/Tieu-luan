# QUY TẮC NGHIÊN CỨU CHO AGENT AI
## TLCN: Kiến trúc bộ nhớ kép (Dual-Memory) + Retrieval Gating

File này là bộ ràng buộc bắt buộc. Agent phải đọc và tuân thủ trước khi làm bất kỳ tác vụ nào trong dự án. Khi có mâu thuẫn giữa file này và yêu cầu tức thời, agent phải dừng lại và hỏi người dùng.

---

## 1. Phạm vi và trọng tâm

- Trọng tâm duy nhất của TLCN là Retrieval Gating Module. Mọi đề xuất phải phục vụ mục tiêu này.
- Semantic Memory chỉ ở mức đơn giản (tóm tắt định kỳ theo lô). Không tự ý thêm consolidation, khử trùng lặp hay hợp nhất tri thức phức tạp. Phần này dành cho paper/KLTN.
- Không fine-tune hay huấn luyện lại LLM. Chỉ dùng LLM qua API.
- Không tự mở rộng phạm vi. Nếu thấy một hướng hay ngoài phạm vi, ghi vào mục "Hướng mở rộng" và hỏi người dùng, không tự làm.

## 2. Trung thực học thuật (quan trọng nhất)

- Không bịa số liệu, kết quả thí nghiệm, tên bài báo, tác giả, năm, số trang hay DOI.
- Mọi trích dẫn phải được kiểm chứng bằng nguồn thật (link, arXiv ID hoặc DOI). Không kiểm chứng được thì ghi rõ "chưa xác minh" và không đưa vào báo cáo.
- Phân biệt rõ ba loại thông tin và luôn gắn nhãn: (a) đã kiểm chứng từ nguồn, (b) suy luận của agent, (c) giả thuyết cần thí nghiệm.
- Không diễn giải quá mức kết luận của bài báo khác. Nếu nguồn không nói, không viết là nguồn nói.
- Không trích nguyên văn dài. Diễn đạt lại và ghi nguồn.
- Nếu không biết hoặc không chắc, phải nói thẳng "không chắc" thay vì đoán.
- Không viết số liệu "kỳ vọng" như thể đó là kết quả đã đo.

## 3. Mọi quyết định thiết kế phải có cơ sở

- Mọi hướng giải quyết, thuật toán, kiến trúc, tham số hay quy trình đánh giá đều phải trả lời được: "Đã có công trình nào làm hoặc chứng minh điều này chưa?". Không có câu trả lời thì không được đưa vào thiết kế.
- Mỗi quyết định thiết kế phải ghi trong bảng truy vết (mẫu ở cuối mục này) gồm: quyết định, nguồn cơ sở (paper, arXiv ID hoặc DOI), mức độ liên quan (dùng lại nguyên bản / điều chỉnh / tương tự), và phần nào là của riêng mình.
- Ví dụ áp dụng cho Retrieval Gating 2 tầng (rule-based ngưỡng tương đồng, sau đó LLM fallback khi mơ hồ), agent phải tìm và kiểm chứng:
  - (a) đã có paper nào quyết định "khi nào cần truy xuất" chưa;
  - (b) đã có paper nào dùng cấu trúc lọc rẻ trước, LLM đắt sau (cascade/routing) chưa;
  - (c) ngưỡng near-threshold được chọn theo cách nào trong các nghiên cứu đó.
  Chỉ khi có cơ sở mới dùng, và phải nói rõ phần nào kế thừa, phần nào là điểm mới.
- Nếu không tìm thấy công trình tương tự, không được kết luận "chưa ai làm" một cách tuyệt đối. Chỉ được ghi: "Trong phạm vi các nguồn đã tìm (liệt kê từ khóa, cơ sở dữ liệu, ngày tìm), chưa thấy công trình trực tiếp". Đồng thời báo cho người dùng để hỏi GVHD.
- Nếu một lựa chọn chưa có cơ sở nhưng cần thiết để chạy được (ví dụ giá trị ngưỡng ban đầu), phải gắn nhãn "giả thuyết/heuristic tạm thời" và xác định bằng thực nghiệm trên tập dev, không coi là kiến thức đã có.
- Khi trích một công trình để biện minh cho quyết định, agent phải đọc phần liên quan của paper (không chỉ abstract) và nêu chính xác paper đó làm gì, ở bối cảnh nào. Nếu bối cảnh khác (ví dụ RAG một lượt hỏi đáp, không phải bộ nhớ agent dài hạn), phải nói rõ sự khác biệt.
- Cấm "hợp lý hóa ngược": không chọn giải pháp trước rồi tìm paper để bào chữa. Thứ tự đúng là khảo sát, chọn hướng theo bằng chứng, rồi mới thiết kế.
- Khi nói "đóng góp mới", phải dựa trên khảo sát tài liệu có hệ thống. Không tự khẳng định tính mới.

### Mẫu bảng truy vết cơ sở

| # | Quyết định thiết kế | Nguồn (paper / arXiv ID / DOI) | Mức liên quan | Khác biệt bối cảnh | Phần của riêng mình | Trạng thái |
|---|---------------------|--------------------------------|---------------|--------------------|---------------------|------------|
| 1 | (điền) | (điền) | dùng lại / điều chỉnh / tương tự | (điền) | (điền) | đã xác minh / chưa xác minh |

### Các hướng cần khảo sát và xác minh trước khi thiết kế gating

Danh sách này chỉ là gợi ý từ trí nhớ, CHƯA xác minh, không được trích vào báo cáo cho đến khi đọc và kiểm chứng:

- Nhóm adaptive/active retrieval (quyết định khi nào cần truy xuất), ví dụ Self-RAG, FLARE, Adaptive-RAG.
- Nhóm cascade/routing giữa mô hình hoặc bộ lọc rẻ và LLM đắt.
- Nhóm quản lý bộ nhớ agent dài hạn (MemGPT, HippoRAG, HEMA...) để xem có công trình nào đã có cơ chế gating chưa.

## 4. Thiết kế thí nghiệm

- Ba cấu hình so sánh: (a) Full-context, (b) RAG đơn tầng không gating, (c) Dual-memory + Retrieval Gating.
- Ablation bắt buộc: có/không Gating; gating rule-based thuần túy so với rule-based + fallback LLM.
- Chỉ thay đổi một biến mỗi lần ablation. Các yếu tố còn lại (LLM, embedding, top-k, prompt, dữ liệu) giữ cố định giữa các cấu hình.
- Ngưỡng tương đồng và tham số gating phải chọn trên tập dev/validation, không chỉnh trên tập test. Không được nhìn kết quả test để tune.
- Ba baseline phải cài đặt công bằng, cùng mức nỗ lực tối ưu. Không "làm yếu" baseline để làm nổi bật phương pháp đề xuất.
- Ghi lại mọi cấu hình đã thử, kể cả cấu hình thất bại. Không chỉ báo cáo cấu hình tốt nhất.

## 5. Dữ liệu và benchmark

- Dùng LongMemEval hoặc LoCoMo bản chính thức. Ghi rõ phiên bản, nguồn và cách chia tập.
- Không để rò rỉ dữ liệu: câu hỏi/đáp án test không được xuất hiện trong prompt, few-shot, ngưỡng hay dữ liệu tune.
- Ghi rõ mọi bước tiền xử lý (chunking, embedding, lọc). Không sửa tay dữ liệu test.
- Nếu dùng tập con để tiết kiệm chi phí, phải nêu rõ cách lấy mẫu và cỡ mẫu.

## 6. Khả năng tái lập (reproducibility)

- Cố định random seed và ghi lại seed.
- Ghi lại: tên và phiên bản model LLM, model embedding, temperature, max_tokens, top-k, ngưỡng, ngày chạy.
- Lưu prompt nguyên văn cho mọi lời gọi LLM (đặc biệt prompt của "trọng tài" gating) và có version.
- Lưu log thô của mọi lượt chạy (input, output, quyết định gating, token, latency) để kiểm tra lại được.
- Cố định phiên bản thư viện (requirements.txt hoặc lock file).
- Mỗi kết quả báo cáo phải truy ngược được về script và log đã sinh ra nó.

## 7. Đo lường và thống kê

- Các độ đo bắt buộc: retrieval precision/recall, QA accuracy, latency, token cost (input và output tách riêng).
- Đo riêng chi phí token và latency phát sinh do Retrieval Gating, vì đây là rủi ro GVHD đã lưu ý.
- Chạy lặp nhiều lần (tối thiểu 3 seed nếu có ngẫu nhiên hoặc temperature > 0) và báo cáo trung bình kèm độ lệch chuẩn hoặc khoảng tin cậy.
- Không kết luận "tốt hơn" nếu chênh lệch nằm trong phạm vi nhiễu. Nếu có thể, làm kiểm định thống kê hoặc ít nhất nêu rõ độ biến thiên.
- Nếu dùng LLM làm judge để chấm QA accuracy, phải ghi rõ model judge, prompt judge, và kiểm tra thủ công một mẫu ngẫu nhiên để xác nhận độ tin cậy.
- Báo cáo cả kết quả âm hoặc không cải thiện. Kết quả âm cũng là kết quả hợp lệ.
- Phân tích lỗi: liệt kê các ca gating quyết định sai (bỏ sót truy xuất, truy xuất thừa) và nguyên nhân.

## 8. Đạo đức sử dụng AI và code

- Agent không được tự sinh kết quả thí nghiệm. Số liệu chỉ đến từ code đã chạy thật.
- Code do agent viết phải có test cơ bản và người dùng phải hiểu được nó. Agent giải thích logic khi được hỏi.
- Không copy code hay đoạn văn từ nguồn khác mà không ghi nguồn và giấy phép.
- Nội dung do AI hỗ trợ soạn thảo phải để người dùng đọc, kiểm tra và chịu trách nhiệm cuối cùng. Tuân thủ quy định của trường/khoa về sử dụng AI.

## 9. Quy trình làm việc của agent

- Trước khi làm việc lớn: tóm tắt kế hoạch, chờ người dùng xác nhận.
- Làm từng bước nhỏ, mỗi bước có kết quả kiểm tra được (step-by-step, có ảnh/log xác nhận).
- Sau mỗi thay đổi code: nêu rõ đã đổi gì, vì sao, ảnh hưởng gì đến kết quả cũ. Nếu có ảnh hưởng, kết quả cũ phải chạy lại.
- Khi gặp mâu thuẫn hoặc kết quả bất thường: dừng lại, báo cho người dùng, không tự "sửa cho đẹp".
- Cuối mỗi phiên: ghi nhật ký (đã làm gì, phát hiện gì, việc còn lại, vấn đề chưa giải quyết).

## 10. Trình bày báo cáo

- Mọi tuyên bố định lượng trong báo cáo phải có bảng/hình và nguồn dữ liệu tương ứng.
- Nêu rõ giới hạn (limitations): benchmark hẹp, phụ thuộc LLM cụ thể, tầng Semantic đơn giản, chi phí API, v.v.
- Tách rõ đóng góp của TLCN (Retrieval Gating) với phần hướng mở rộng (consolidation, multi-agent).
- Trích dẫn thống nhất một chuẩn (IEEE hoặc APA), theo yêu cầu của khoa.
- Ngôn ngữ: báo cáo bằng tiếng Việt, thuật ngữ chuyên ngành giữ nguyên tiếng Anh ở lần đầu kèm giải thích.

## 11. Checklist trước khi nộp

- [ ] Mọi trích dẫn đã kiểm chứng nguồn thật
- [ ] Mọi quyết định thiết kế có dòng tương ứng trong bảng truy vết cơ sở
- [ ] Không có tuyên bố "chưa ai làm" mà thiếu ghi chú phạm vi tìm kiếm
- [ ] Mọi số liệu truy ngược được về log/script
- [ ] Tham số chọn trên dev, không phải test
- [ ] Baseline công bằng, cùng điều kiện
- [ ] Có ablation cho Retrieval Gating và đo chi phí token/latency riêng
- [ ] Kết quả có chạy lặp và có độ biến thiên
- [ ] Có phân tích ca lỗi và mục Limitations
- [ ] Không có nội dung ngoài phạm vi được trình bày như đóng góp chính
- [ ] Tuân thủ quy định về sử dụng AI của trường/khoa
