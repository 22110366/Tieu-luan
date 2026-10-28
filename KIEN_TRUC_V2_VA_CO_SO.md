# KIẾN TRÚC ĐỀ XUẤT V2 VÀ CƠ SỞ TỪ CÁC PAPER
## TLCN: Dual-Memory + Retrieval Gating

Bản nháp lập ngày 28/09/2026.

**Lưu ý quan trọng:** đây là **giả thuyết cần kiểm chứng bằng thực nghiệm**, không phải kiến trúc đã được chứng minh là ưu việt. Mọi số liệu về hiệu quả chỉ được nêu sau khi có kết quả chạy thật. Các nguồn dưới đây mới được đọc ở mức abstract, trích đoạn hoặc toàn văn như ghi trong bảng ở mục 4. Không trích vào báo cáo những nguồn chưa đọc toàn văn.

Nhãn dùng trong file:
- **[Có cơ sở]**: có paper làm hoặc gợi ý điều tương tự, đã ghi nguồn.
- **[Có cơ sở một phần]**: có nguồn nhưng khác bối cảnh hoặc chưa đọc bài gốc.
- **[Gợi ý của mình]**: chưa có nguồn, phải xác định bằng thực nghiệm.

---

## 1. Tổng thể kiến trúc

Có hai đường chạy: **đường ghi** (mỗi lượt hội thoại) và **đường đọc** (mỗi truy vấn, có cổng).

```
ĐƯỜNG GHI (mỗi lượt)
  lượt hội thoại -> chunk + embedding + timestamp -> EPISODIC STORE
  (nền, định kỳ) tóm tắt theo lô + time decay/pruning -> SEMANTIC STORE

ĐƯỜNG ĐỌC (mỗi truy vấn)
  USER QUERY
     |
  [B1] Tầng 1: tìm nhanh top-K trong Episodic, lấy max_sim (không gọi LLM)
     |
  [B2] chia 3 vùng theo (tau_low, tau_high), chọn trên tập dev
     |-- max_sim >= tau_high ----------------------> RETRIEVE
     |-- tau_low < max_sim < tau_high --> [B3] Tầng 2: LLM trọng tài --> SKIP hoặc RETRIEVE
     |-- max_sim <= tau_low -----------> biến thể V1: SKIP
     |                                   biến thể V2: LLM phân loại nhanh --> SKIP hoặc RETRIEVE
     |
  SKIP: chỉ dùng hội thoại gần
  RETRIEVE: [B4] truy xuất song song Episodic + Semantic, gộp, cắt theo điểm và ngân sách token
     |
  [B5] ghép prompt -> LLM sinh câu trả lời
  [B6] ghi log mọi quyết định (điểm, vùng, token, latency)
```

---

## 2. Giải thích từng bước và cơ sở

### B0. Đường ghi và Semantic Memory bản đơn giản
- Lưu chunk kèm embedding và timestamp vào vector store (Chroma hoặc FAISS). Nền: tóm tắt định kỳ theo lô, kèm time decay và pruning. Không làm consolidation phức tạp (để cho paper/KLTN).
- **[Có cơ sở]** HEMA (arXiv 2504.16754): Vector Memory (chunk embedding, truy xuất bằng cosine) và Compact Memory (tóm tắt liên tục), có summary-of-summaries mỗi 100 lượt.
- **[Có cơ sở]** HEMA, phần ablation: semantic forgetting theo tuổi giảm độ trễ truy xuất từ 21.4 xuống 14.1 ms, recall giảm chưa tới 2 điểm. Các tham số mặc định của họ (như decay 0.002) là heuristic, không được chứng minh. Tham số của mình phải tự xác định trên dev.

### B1. Tầng 1: thăm dò nhanh bằng cosine
- Luôn tìm top-K trong Episodic Store và lấy max_sim. Không gọi LLM ở bước này.
- **[Có cơ sở]** HEMA dùng top-K theo cosine. Chi phí thấp, và max_sim làm tín hiệu cho cổng.
- Cảnh báo: bài "The Magnitude Mirage" (2609.15578) lập luận điểm tuyệt đối của retriever bị lệch hiệu chuẩn với truy vấn thiên về suy luận, nên max_sim không phải độ tin cậy tuyệt đối.

### B2. Chia vùng bằng hai ngưỡng
- Ba vùng theo (tau_low, tau_high). Vùng điểm cao đi thẳng RETRIEVE, không gọi LLM.
- **[Có cơ sở một phần]** Cấu trúc hai ngưỡng hiệu chuẩn chung:
  - BalanceRAG (arXiv 2605.20084): nhánh LLM-only, rồi RAG dự phòng nếu độ bất định vượt ngưỡng t1, rồi từ chối nếu cả hai không đạt. Hiệu chuẩn chung hai ngưỡng.
  - Judge, Retrieve, or Abstain (arXiv 2608.17994, COLM 2026): hai ngưỡng hiệu chuẩn chung trên tập held-out, có bảo đảm hữu hạn mẫu.
  - Khác bối cảnh: hai bài trên nói về hỏi đáp thực tế và LLM chấm điểm, nhánh "LLM tự trả lời bằng tri thức của nó". Ánh xạ sang bộ nhớ cá nhân là suy luận của mình.
- **Giá trị ngưỡng: không có nguồn.** Phải chọn bằng thực nghiệm trên dev, theo từng embedding. Giá trị 0.45 và 0.75 của bản cũ là heuristic tạm thời (hiện trùng với kết quả của một query demo duy nhất).
- **[Có cơ sở một phần]** Cách chọn ngưỡng:
  - Chọn và đóng băng ngưỡng trên dev trước khi chạy test: Beyond Self-Knowledge (arXiv 2607.25600).
  - Không có ngưỡng chung cho mọi embedding, phân phối khác nhau theo mô hình: nghiên cứu embedding viễn thông (arXiv 2406.12336).
  - Ngưỡng cố định đặt tay nhạy với nhiễu: FluxMem (arXiv 2602.14038, bối cảnh hợp nhất bộ nhớ).
  - Quét ngưỡng và chọn argmax F1 trên tập hiệu chuẩn: arXiv 2604.17677 (bối cảnh phân đoạn chủ đề, chỉ mượn quy trình).

### B3. Tầng 2: LLM trọng tài cho vùng mơ hồ
- Chỉ gọi LLM khi điểm nằm giữa hai ngưỡng.
- **[Có cơ sở một phần]** Nguyên lý cascade (rẻ trước, đắt sau): FrugalGPT. Chưa đọc bài gốc, chưa có link nguồn gốc trong tay.
- **[Có cơ sở một phần]** RetrievalQA (arXiv 2402.16457): các phương pháp dựa trên hiệu chuẩn phụ thuộc nặng vào chỉnh ngưỡng, và prompt thô chưa đủ để LLM quyết định truy xuất đáng tin cậy. Vì vậy prompt trọng tài phải có cấu trúc và được đo độ đúng trên dev. TA-ARE là hướng tham khảo, chưa đọc chi tiết.
- **[Gợi ý của mình]** Trọng tài có xem top-1 đoạn trích hay chỉ xem query. HiGMem (arXiv 2604.18349) lập luận vector similarity đơn thuần không đủ để đánh giá một ký ức có đáng đọc hay không, nhưng đó không phải bằng chứng trực tiếp. Xác định bằng ablation.
- Chi phí: tầng LLM chỉ có lời khi tỷ lệ truy vấn rơi vào vùng giữa đủ nhỏ. Phải đo tỷ lệ này.

### Vùng điểm thấp: biến thể V1 và V2
- **V1:** SKIP thẳng (như bản cũ).
- **V2:** LLM phân loại nhanh (lệnh, đổi mục tiêu, ngữ cảnh liên quan, nhiễu) rồi mới quyết SKIP hoặc RETRIEVE.
- **[Có cơ sở một phần]** CraniMem (arXiv 2603.15642), Phụ lục D có prompt "Cortex Gate" cho đầu vào có độ tương đồng vector thấp. Lưu ý: cổng đó nằm ở lúc ghi, so tin nhắn với mục tiêu agent. Paper không có ablation riêng cho cổng, không nêu giá trị τ_noise trong phần đã đọc, và Phụ lục B.1 nói bỏ hẳn khi dưới ngưỡng, không khớp hoàn toàn với Phụ lục D.
- **Lý do đưa V2:** câu tổng hợp/gián tiếp (ví dụ "tổng kết tháng qua") có thể có cosine thấp và bị SKIP nhầm. Đây là suy luận của mình, cần thực nghiệm xác nhận. Việc V1 hay V2 tốt hơn do ablation quyết định. Khảo sát bộ nhớ agent (arXiv 2603.07670) cũng ghi nhận input tức thời thường là truy vấn kém.

### B4. Truy xuất song song và cắt theo điểm (thay cho Memory Selector)
- Bản cũ có khối "Memory Selector" chọn kho nào. Cho tới giờ chưa tìm được nguồn cho khối này. Đề xuất bỏ, thay bằng truy xuất cả Episodic và Semantic rồi gộp và cắt.
- **[Có cơ sở]** CraniMem, Phụ lục B.5: truy xuất từ hai đường (buffer và đồ thị) rồi gộp thành một khối ngữ cảnh gọn.
- **[Có cơ sở]** HEMA: cắt chunk theo cosine cao nhất để giữ prompt trong ngân sách token (dưới 3,500 token).
- **[Có cơ sở một phần]** SmartSearch (arXiv 2603.15599, mới đọc trích đoạn): cắt theo điểm thích ứng là bước có giá trị lớn, kèm tuyên bố không cần LLM lúc truy vấn. Cần đọc toàn văn.
- **[Có cơ sở một phần]** Adaptive-k (arXiv 2506.08479): chọn số đoạn truy xuất theo phân phối điểm tương đồng.

### B5. Ghép prompt
- Hướng dẫn hệ thống, tóm tắt Compact/Semantic, các chunk truy xuất, các lượt gần nhất.
- **[Có cơ sở]** Cấu trúc prompt của HEMA.

### B6. Ghi log
- Ghi điểm, vùng, quyết định gate, token, latency cho mọi truy vấn. Bắt buộc theo quy tắc tái lập và phân tích lỗi.

---

## 3. Khác gì bản cũ

1. Ngưỡng là tham số chọn trên dev theo từng embedding, không phải hằng số cố định.
2. Vùng điểm thấp có biến thể LLM phân loại thay vì SKIP thẳng, để tránh bỏ sót câu tổng hợp.
3. Bỏ Memory Selector, thay bằng truy xuất song song rồi gộp và cắt theo điểm.
4. Prompt trọng tài phải được thiết kế và đo độ đúng, không mặc định là đúng.

---

## 4. Danh mục nguồn và trạng thái đã đọc

| Nguồn | Link | Dùng cho | Trạng thái |
|---|---|---|---|
| HEMA | https://arxiv.org/abs/2504.16754 | B0, B1, B4, B5, baseline luôn truy xuất | Đã đọc toàn văn (preprint một tác giả, chưa xác minh bình duyệt) |
| CraniMem | https://arxiv.org/html/2603.15642v1 | vùng điểm thấp V2, B4 | Đã đọc toàn văn (thử trên 100 mẫu HotpotQA, không có ablation cho cổng) |
| BalanceRAG | https://arxiv.org/pdf/2605.20084 | B2 (hai ngưỡng chung) | Chỉ đọc trích đoạn. Chưa xác nhận đây là "Jia et al. 2026" của khảo sát |
| Judge, Retrieve, or Abstain | https://arxiv.org/abs/2608.17994 | B2 (hiệu chuẩn hai ngưỡng) | Chỉ đọc abstract và trích đoạn |
| Beyond Self-Knowledge | https://arxiv.org/pdf/2607.25600 | B2 (đóng băng ngưỡng trên dev) | Chỉ đọc trích đoạn |
| Khảo sát uncertainty cho LLM agent | https://arxiv.org/pdf/2609.07395 | B2 (nhắc Jia et al. 2026 và cascade) | Chỉ đọc trích đoạn |
| RetrievalQA | https://arxiv.org/abs/2402.16457 | B3 (prompt trọng tài) | Chỉ đọc abstract |
| FrugalGPT (Chen, Zaharia, Zou, 2023) | chưa có link nguồn gốc | B3 (cascade) | Chưa đọc bài gốc, chỉ thấy qua tóm tắt |
| HiGMem | https://arxiv.org/pdf/2604.18349 | B3 (trọng tài xem đoạn trích) | Chỉ đọc trích đoạn |
| SmartSearch | https://arxiv.org/pdf/2603.15599 | B4, baseline mạnh | Chỉ đọc trích đoạn |
| Adaptive-k | https://arxiv.org/pdf/2506.08479 | B4 | Chỉ đọc trích đoạn |
| FluxMem | https://arxiv.org/html/2602.14038v1 | B2 (ngưỡng cố định kém tin cậy) | Chỉ đọc trích đoạn |
| Nghiên cứu embedding viễn thông | https://arxiv.org/pdf/2406.12336 | B2 (ngưỡng phụ thuộc embedding) | Chỉ đọc trích đoạn |
| Bài quét ngưỡng argmax F1 | https://arxiv.org/pdf/2604.17677 | B2 (quy trình hiệu chuẩn) | Chỉ đọc trích đoạn, khác bối cảnh |
| The Magnitude Mirage | https://arxiv.org/pdf/2609.15578 | B1 (cảnh báo max_sim) | Chỉ đọc trích đoạn |
| Khảo sát bộ nhớ agent | https://arxiv.org/html/2603.07670v1 | vùng điểm thấp (input tức thời là truy vấn kém) | Chỉ đọc trích đoạn |
| LongMemEval | https://arxiv.org/abs/2410.10813 | benchmark | Đã đọc abstract và README |
| LoCoMo | https://arxiv.org/abs/2402.17753 | benchmark | Đã đọc phần thống kê |
| EpiCache | https://arxiv.org/pdf/2509.17396v2 | cách xử lý adversarial khi đánh giá | Đã đọc toàn văn (paper về KV cache, không phải về gating) |

---

## 5. Thí nghiệm để kiểm chứng (bắt buộc trước khi nói "ưu việt")

Các cấu hình so sánh:
- (a) full-context
- (b) luôn truy xuất top-K (kiểu HEMA)
- (c) luôn truy xuất kèm cắt theo điểm (kiểu SmartSearch)
- (d) gate một ngưỡng
- (e) gate hai tầng, vùng thấp V1
- (f) gate hai tầng, vùng thấp V2

Quy tắc:
- Chỉ đổi một biến mỗi lần. Giữ cố định LLM, embedding, top-K, prompt.
- Chọn ngưỡng trên dev, đóng băng, chạy test một lần.
- Chạy nhiều seed, báo cáo trung bình kèm độ lệch chuẩn hoặc khoảng tin cậy.
- Chỉ số: độ chính xác truy xuất (P@k, R@k), độ chính xác trả lời, độ trễ, token (input và output tách riêng), chi phí riêng của gate, độ đúng của quyết định gate, tỉ lệ vùng mơ hồ.
- Nhóm abstention/adversarial: báo cáo riêng, kèm tỉ lệ từ chối nhầm trên câu có đáp án. EpiCache ghi nhận hệ thống từ chối nhiều hơn có thể làm điểm adversarial tăng ảo.
- Benchmark chính: LongMemEval (bản S) hoặc LoCoMo, ghi rõ phần dùng. Phép thử phụ cho prompt trọng tài: RetrievalQA (khác bối cảnh).
- Nếu (e) hoặc (f) không hơn (c), báo cáo đúng kết quả đó.

---

## 6. Giữ ngoài phạm vi TLCN (dành cho paper/KLTN)

- Hiệu chuẩn có bảo đảm thống kê (Clopper-Pearson).
- Học chính sách truy xuất bằng bandit hoặc RL (MemCon, AgeMem).
- Cổng ở lúc ghi (CraniMem) và consolidation phức tạp cho Semantic Memory.

---

## 7. Việc cần làm trước khi trích vào báo cáo

1. Đọc toàn văn BalanceRAG, Judge-Retrieve-Abstain, Beyond Self-Knowledge. Đối chiếu danh mục tham khảo của khảo sát để xác nhận Jia et al. 2026 chính là BalanceRAG.
2. Tìm và đọc bài gốc FrugalGPT.
3. Đọc toàn văn SmartSearch, FluxMem, HiGMem, RetrievalQA (TA-ARE).
4. Mở repo CraniMem (github.com/PearlMody05/Cranimem) xem giá trị mặc định của τ_noise.
5. Hỏi GVHD về việc gate xử lý câu abstention/adversarial và phạm vi V2.
