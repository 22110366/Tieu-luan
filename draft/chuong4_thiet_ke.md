# CHƯƠNG 4: THIẾT KẾ THỰC NGHIỆM

Chương này trình bày toàn diện thiết kế thực nghiệm nhằm kiểm chứng hiệu năng, độ chính xác và mức độ tiết kiệm tài nguyên của kiến trúc bộ nhớ kép (Dual-Memory) tích hợp cơ chế kiểm soát truy xuất hai tầng (Dual-Signal Cascade Retrieval Gating) đề xuất trong đề tài. Toàn bộ thiết kế thực nghiệm, lựa chọn mô hình, phân chia tập dữ liệu và tham số vận hành đều tuân thủ nghiêm ngặt nguyên tắc trung thực học thuật, có truy vết nguồn gốc cơ sở lý thuyết rõ ràng theo Bảng truy vết cơ sở (bảng đối chiếu 31 dòng) và bộ quy tắc nghiên cứu bắt buộc của đề tài.

---

## 4.1. MỤC TIÊU VÀ CÂU HỎI THỰC NGHIỆM

Hệ thống thực nghiệm được thiết kế nhằm trả lời trực diện bốn câu hỏi nghiên cứu (Research Questions - RQ) cốt lõi:

* **Câu hỏi nghiên cứu 1 (RQ1 - Hiệu năng đánh đổi tài nguyên và độ chính xác):** Cơ chế Retrieval Gating hai tầng đề xuất (C5/C6) có thể cắt giảm đáng kể chi phí token ngữ cảnh đầu vào (*prompt tokens*) và độ trễ phản hồi (*turn latency*) hay không, và sự đánh đổi về độ chính xác hỏi đáp (QA Accuracy) so với các baseline luôn truy xuất (*Always-Retrieve*) có nằm trong tầm kiểm soát chấp nhận được trên đường biên Pareto (*Pareto frontier*) hay không?
* **Câu hỏi nghiên cứu 2 (RQ2 - Giá trị thực nghiệm của Tầng 2 Arbitrator và xử lý Magnitude Mirage):** Việc kết hợp tín hiệu khoảng cách phân bố điểm số ($\Delta s$) nhằm phòng chống hiện tượng "ảo ảnh độ lớn điểm số" (*The Magnitude Mirage*) và cơ chế Trọng tài LLM thích ứng thời gian (*TA-ARE Arbitrator*) tại Tầng 2 có thực sự cải thiện độ chính xác tại vùng cận ngưỡng mơ hồ (*near-threshold*) so với cơ chế lọc tĩnh một ngưỡng (*Single Threshold*) hay không?
* **Câu hỏi nghiên cứu 3 (RQ3 - Vai trò của giải thuật cắt gọt ngữ cảnh Adaptive-k có ràng buộc sàn):** Giải thuật cắt tỉa ngữ cảnh thích ứng (*Adaptive-k Truncation*) khi được bổ sung ràng buộc sàn tối thiểu $K_{\text{min}} = 3$ (khắc phục bẫy cắt tỉa quá mức - *over-pruning trap*) có bảo toàn được thông tin cần thiết cho các tác vụ suy luận đa bước (*multi-hop reasoning*) và quan hệ thời gian (*temporal reasoning*) đồng thời duy trì hiệu quả tiết kiệm token hay không?
* **Câu hỏi nghiên cứu 4 (RQ4 - Khả năng tổng quát hóa ngoài phân phối dữ liệu):** Bộ tham số Gating đã được quét hiệu chuẩn và đóng băng vĩnh viễn trên tập dữ liệu phát triển (Dev set) có duy trì được tính ổn định và khả năng khái quát hóa khi đánh giá trên tập kiểm thử ngoài phân phối (*Cross-Dataset Out-of-Distribution - OOD*) với cấu trúc kho dữ liệu tìm kim đáy bể (*haystack memory*) đa phiên rời rạc hay không?

---

## 4.2. MÔI TRƯỜNG VÀ THIẾT LẬP KỸ THUẬT

Để bảo đảm tính minh bạch và khả năng tái lập (*reproducibility*) tuyệt đối theo quy định nghiên cứu, toàn bộ cấu hình phần cứng, phiên bản phần mềm, mô hình ngôn ngữ và siêu tham số thực nghiệm được chuẩn hóa và ghi nhận chi tiết dưới đây:

### 4.2.1. Cấu hình phần cứng và hạ tầng thực thi
* **Bộ xử lý đồ họa (GPU):** NVIDIA GeForce RTX 4060 Laptop GPU (8GB GDDR6 VRAM, kiến trúc Ada Lovelace, hỗ trợ Tensor Cores thế hệ 4).
* **Bộ xử lý trung tâm (CPU):** Intel Core i7 thế hệ mới, 16 luồng xử lý.
* **Bộ nhớ hệ thống (RAM):** 32GB DDR5 Bus 4800MHz.
* **Lưu trữ:** 1TB SSD NVMe PCIe Gen 4 (tốc độ đọc tuần tự > 5.000 MB/s).
* **Hệ điều hành:** Microsoft Windows 11 Home 64-bit, môi trường thực thi PowerShell và Python 3.12.

### 4.2.2. Khung phần mềm và các thư viện cốt lõi
* **Ngôn ngữ lập trình:** Python phiên bản 3.12 (chuẩn hóa mã hóa ký tự UTF-8 cho toàn bộ luồng dữ liệu).
* **Quản trị lược đồ dữ liệu:** `pydantic>=2.0` (xác thực dữ liệu tĩnh, cấu trúc hóa nghiêm ngặt toàn bộ đối tượng `TraceRecord`, `SemanticGist`, `GatingDecision`).
* **Hệ cơ sở dữ liệu vector (Vector Database):** `chromadb>=0.5.0` (lưu trữ và tìm kiếm vector tương đồng cục bộ cho kho Episodic Store) kết hợp `faiss-cpu>=1.8.0` làm backend đối chứng.
* **Mô hình nhúng ngữ nghĩa (Embedding Model):** `sentence-transformers/all-MiniLM-L6-v2` (chiều vector biểu diễn $d = 384$, chuẩn hóa khoảng cách $L_2$ cosine). Mô hình được chạy cục bộ trên PyTorch nhằm triệt tiêu hoàn toàn chi phí mạng và bảo đảm tính nhất quán của không gian vector.
* **Nền tảng phục vụ LLM cục bộ:** Ollama phiên bản mới nhất, quản lý nạp và suy luận mô hình mở trên GPU laptop.

### 4.2.3. Mô hình ngôn ngữ lớn (LLM) và các vai trò phân định
Nghiên cứu phân định độc lập ba vai trò mô hình ngôn ngữ lớn nhằm triệt tiêu hiện tượng tự đánh giá thiên vị (*self-evaluation bias*) và bảo đảm tính khách quan:

1. **Mô hình tạo sinh câu trả lời (Agent Generator):**
   * Sử dụng mô hình mã nguồn mở **`gemma2:9b`** (Google, 9 tỷ tham số) chạy cục bộ thông qua Ollama trên GPU RTX 4060 Laptop (truy vết cơ sở: Dòng 24 trong Bảng truy vết).
   * **Cơ sở chuyển đổi kỹ thuật (Cost-Constrained Temporary Heuristic):** Quyết định sử dụng `gemma2:9b` cục bộ nhằm vượt qua rào cản cạn kiệt hạn ngạch mạng (Free Tier Quota 429) của các API thương mại khi phải chạy hàng nghìn lượt suy luận ngữ cảnh dài, bảo đảm môi trường thực thi khép kín và có thể kiểm tra thực tế.
   * **Bộ tham số vận hành chuẩn hóa (Pre-run Parameter Freeze):**
     * Nhiệt độ lấy mẫu: `temperature = 0.0` (Greedy decoding nhằm tối đa hóa tính tất định).
     * Ngân sách sinh từ tối đa: `num_predict = 512`. Cơ sở biện minh: khảo sát toàn bộ 304 câu hỏi của tập Dev độc lập cho thấy câu trả lời mẫu (*ground truth*) dài nhất chỉ đạt 31 từ (~41.2 tokens, trung bình 3.8 từ), do đó trần 512 tokens bảo đảm biên an toàn gấp $12\times$ mà không gây cắt cụt văn bản.
     * Cửa sổ ngữ cảnh cho cấu hình Full-Context C1: `num_ctx = 6144` (VRAM thực đo chiếm dụng $7.556$ MiB / $8.188$ MiB, vùng đệm an toàn còn $632$ MiB, tránh hoàn toàn lỗi tràn bộ nhớ đồ họa Out-Of-Memory).
     * Cửa sổ ngữ cảnh cho các cấu hình truy xuất C2 đến C6: `num_ctx = 2048` (VRAM thực đo $6.479$ MiB, vùng đệm an toàn $1.709$ MiB).
   * **Chuẩn hóa ngôn ngữ sinh câu trả lời:** System prompt áp dụng chỉ thị cứng *"Always respond strictly in English."* kết hợp tiêu đề ngữ cảnh tiếng Anh thuần túy (`### RETRIEVED MEMORY SEGMENTS:`) nhằm loại bỏ triệt để hiện tượng mồi ngôn ngữ (*Language Priming Confounder*) từng phát hiện ở các phiên bản thử nghiệm ban đầu (truy vết cơ sở: Dòng 23).

2. **Trọng tài phân định Tầng 2 (Gating Arbitrator - TA-ARE):**
   * Sử dụng mô hình **`gemini-3.5-flash-lite`** thông qua Google Cloud API chính thức (Google Direct, endpoint `generativelanguage.googleapis.com`).
   * **Nguyên tắc bảo toàn tính chuẩn tắc:** 100% lượt gọi Arbitrator Tầng 2 bắt buộc sử dụng khóa API Google gốc (`GEMINI_ARBITRATOR_API_KEY`), tuyệt đối không thông qua proxy trung gian (truy vết cơ sở: Dòng 26).
   * Cấu hình suy luận: `temperature = 0.0`, `max_output_tokens = 3` (chỉ xuất phán quyết nhị phân `"YES"` hoặc `"NO"`).
   * Kỹ thuật thiết kế prompt: Áp dụng cấu trúc **TA-ARE (Time-Aware Arbitrator with Balanced 4-shot In-Context Learning)** kế thừa từ Zhang et al. (RetrievalQA, ACL 2024, Dòng 14), cung cấp mốc thời gian hội thoại và 4 ví dụ mẫu cân bằng nhằm loại bỏ xu hướng tự tin thái quá của LLM.

3. **Mô hình giám định độc lập (LLM Judge):**
   * Sử dụng mô hình **`gemini-3.5-flash-lite`** làm trọng tài đánh giá tự động độ chính xác ngữ nghĩa (Semantic QA Accuracy).
   * Cấu hình giám định: `temperature = 0.0`, `max_output_tokens = 30` (trích xuất nhãn nhị phân `"YES"`/`"NO"` qua bộ tách biểu thức chính quy `\bYES\b` vs `\bNO\b`).
   * **Cơ chế phân tải và kiểm định tính tương đương:** Trong giai đoạn chấm điểm ngoại tuyến quy mô lớn hàng nghìn bản ghi, hệ thống sử dụng kết hợp khóa Google Direct và dịch vụ Reverse Proxy chuyển tiếp. Để kiểm soát rủi ro sai lệch hệ thống, nghiên cứu đã thực hiện kiểm định tính tương đương thống kê hai tỷ lệ (*Two-proportion z-test*) giữa hai nguồn chấm trên 1.782 bản ghi của cấu hình C3 (đối chiếu 225 câu Google Direct vs 1.557 câu Proxy), xác nhận hai khoảng tin cậy 95% CI chồng lấp và $z = -1.7928, p = 0.0730 > 0.05$ (không có sự khác biệt có ý nghĩa thống kê, truy vết cơ sở: Dòng 26). Căn cứ vào kết quả đối soát này, hệ thống triển khai cơ chế điều phối tải (pool kết hợp tỷ lệ 3:1 kèm rào chắn ngắt mạch *Circuit-Breaker*) cho các đợt chấm tiếp theo. Toàn bộ bản ghi đều được gắn thẻ truy vết nguồn gốc `"judge_source"` minh bạch.

---

## 4.3. TẬP DỮ LIỆU BENCHMARK VÀ QUY TRÌNH PHÂN CHIA KIỂM THỬ

Thực nghiệm được triển khai trên hai tập dữ liệu benchmark chuẩn quốc tế đại diện cho hai mô hình tương tác hội thoại dài hạn khác nhau, bảo đảm nguyên tắc cô lập hoàn toàn giữa tập phát triển (Dev set) và tập kiểm thử (Test set):

```
                                  TOÀN BỘ DỮ LIỆU THỰC NGHIỆM
                                               │
               ┌───────────────────────────────┴───────────────────────────────┐
               ▼                                                               ▼
        TẬP PHÁT TRIỂN (DEV SET)                                    TẬP KIỂM THỬ (TEST SETS)
   • N = 182 câu hỏi LoCoMo chuẩn                                              │
   • conv-26, conv-30 (cô lập 100%)                                            ├───────────────────────────────┐
   • Mục đích: Quét argmax F1 cặp ngưỡng                                       ▼                               ▼
     (τ_low=0.44, τ_high=0.48, δ_margin=0.02)                         LÁT CẮT 1 (IN-DOMAIN)           LÁT CẮT 2 (OOD HAYSTACK)
     và chọn sàn K_min = 3                                      • N = 1.782 câu hỏi LoCoMo      • N = 400 câu hỏi LongMemEval
                                                                • 8 hội thoại dài liên tục      • Kho 49.386 haystack traces
                                                                • 6 cấu hình (C1 - C6)          • 6 cấu hình (C1 - C6)
                                                                • 100% THAM SỐ ĐÓNG BĂNG        • 100% THAM SỐ ĐÓNG BĂNG
```

### 4.3.1. Tập phát triển (Held-out Dev Set) và quy trình quét tham số đóng băng
Nhằm tuân thủ tuyệt đối quy định không dùng ngưỡng cố định đặt tay và không nhìn trước dữ liệu kiểm thử (Mục 3 và Mục 5 trong quy tắc nghiên cứu), nghiên cứu trích xuất một tập dữ liệu phát triển độc lập gồm **182 câu hỏi** từ 2 cuộc hội thoại riêng biệt của benchmark LoCoMo (`conv-26` và `conv-30`).

* **Quy trình quét ngưỡng Tầng 1:** Thực hiện quét lưới không gian tham số $(\tau_{\text{low}}, \tau_{\text{high}}) \in [0.40, 0.60]$ với bước nhảy $0.02$ và biên phân kỳ $\delta_{\text{margin}} \in [0.01, 0.05]$ nhằm tìm cấu hình đạt cực đại $\arg\max F_1$ của quyết định Gating (so với nhãn truy xuất ground-truth). Cặp tham số tối ưu thu được gồm:
  $$\tau_{\text{low}} = 0.44, \quad \tau_{\text{high}} = 0.48, \quad \delta_{\text{margin}} = 0.02$$
  (kế thừa nguyên tắc từ Loghmani, 2026 và Roychowdhury et al., 2024/2025; Dòng 4 trong Bảng truy vết).
* **Quy trình quét sàn thích ứng $K_{\text{min}}$ của Adaptive-k:** Thực hiện chạy kiểm thử đối chứng 4 mốc sàn $K_{\text{min}} \in \{1, 2, 3, 5\}$ trên 182 câu Dev để tìm điểm gập (*Elbow Point*) tối ưu giữa độ chính xác và số lượng token tiêu thụ. Kết quả quét thực nghiệm thu được:
  * $K_{\text{min}} = 1$: QA Acc = 26.37%, Chunks TB = 1.01, Prompt Tokens = 164.6 (mắc bẫy cắt tỉa quá mức, 89.7% câu bị cắt cụt về $K=1$).
  * $K_{\text{min}} = 2$: QA Acc = 31.87% (+5.50%), Chunks TB = 1.80, Prompt Tokens = 215.8.
  * **$K_{\text{min}} = 3$ (Điểm gập Elbow Point tối ưu):** QA Acc = **35.71% (+3.84%)**, Chunks TB = **2.67**, Prompt Tokens = **273.5** (bảo toàn thông tin suy luận đa bước, tiết kiệm 30.0% token so với Top-5 cố định).
  * $K_{\text{min}} = 5$: QA Acc = 40.66% (+4.95%), Chunks TB = 4.45, Prompt Tokens = 390.5 (suy biến thành cơ chế Top-5 cố định).
* **Đóng băng tham số vĩnh viễn:** Toàn bộ bộ tham số $\{\tau_{\text{low}}=0.44, \tau_{\text{high}}=0.48, \delta_{\text{margin}}=0.02, K_{\text{min}}=3\}$ được **đóng băng vĩnh viễn** trước khi triển khai sang bất kỳ tập kiểm thử Test set nào.

### 4.3.2. Lát cắt 1: Kiểm thử trong phân phối (In-Domain Sequential Memory)
* **Nguồn dữ liệu:** Benchmark **LoCoMo** (*Evaluating Very Long-Term Conversational Memory of LLM Agents*, Maharana et al., ACL 2024; truy vết cơ sở: Dòng 13).
* **Quy mô mẫu:** **$N = 1.782$ câu hỏi** phân bố trên 8 cuộc hội thoại dài hạn độc lập (`conv-41` đến `conv-44`, `conv-47` đến `conv-50`) kết hợp 100 câu mẫu LongMemEval kiểm tra tính tương thích.
* **Đặc trưng cấu trúc:** Hội thoại liên tục nhiều phiên tương tác, ngữ cảnh dài tích lũy hàng nghìn lượt tương tác theo dòng thời gian.
* **Quy tắc phân loại và ánh xạ nhãn Gating:** Dựa trên 5 nhóm năng lực gốc của LoCoMo, nghiên cứu thiết lập quy tắc ánh xạ nhị phân sang nhãn quyết định Gating (truy vết cơ sở: Dòng 19):
  * **Category 1 (Multi-hop reasoning - 239 câu):** Suy luận đa bước, đòi hỏi xâu chuỗi thông tin từ nhiều lượt $\rightarrow$ Nhãn `RETRIEVE`.
  * **Category 2 (Temporal reasoning - 258 câu):** Suy luận quan hệ và mốc thời gian $\rightarrow$ Nhãn `RETRIEVE`.
  * **Category 3 (Multi-turn persona - 83 câu):** Đặc điểm nhân vật dài hạn qua nhiều phiên $\rightarrow$ Nhãn `RETRIEVE` (kèm lưu ý xấp xỉ thiết kế).
  * **Category 4 (Factual QA - 727 câu):** Truy hồi sự kiện và thông tin thực tế đơn bước $\rightarrow$ Nhãn `RETRIEVE`.
  * **Category 5 (Single-hop persona / Chit-chat - 375 câu):** Tương tác xã giao hoặc thông tin ngắn hạn $\rightarrow$ Nhãn `SKIP`.
  * **Abstention Set (30 câu):** Câu hỏi không có câu trả lời trong ngữ cảnh nhằm đo lường khả năng từ chối truy xuất $\rightarrow$ Nhãn `SKIP`.
  * **LongMem sample (70 câu):** Mẫu bổ trợ đính kèm trong phân phối.

### 4.3.3. Lát cắt 2: Kiểm thử ngoài phân phối (Cross-Dataset Out-of-Distribution Haystack)
* **Nguồn dữ liệu:** Benchmark **LongMemEval** (*Benchmarking Chat Assistants on Long-Term Interactive Memory*, Di Wu et al., ICLR 2025; truy vết cơ sở: Dòng 12, Dòng 30).
* **Quy mô mẫu:** **$N = 400$ câu hỏi Factual** hoàn toàn độc lập, chưa từng xuất hiện trong tập Dev hay Lát cắt 1.
* **Đặc trưng cấu trúc:** Khác biệt hoàn toàn với cấu trúc hội thoại liên tục của LoCoMo, LongMemEval kiểm thử trên một kho dữ liệu **49.386 vết tương tác rời rạc (haystack traces)** phân bố qua hàng chục phiên đối thoại đa chủ đề. Đây là bài toán tìm kim đáy bể đa phiên (*multi-session haystack retrieval*), nơi các đoạn trích nhiễu có độ tương đồng bề mặt rất cao xuất hiện dày đặc.
* **Phân bố 6 nhóm năng lực kiểm thử ($N = 400$):**
  * `temporal-reasoning`: 109 câu (suy luận mốc thời gian và tính toán khoảng cách ngày tháng).
  * `multi-session`: 103 câu (tổng hợp thông tin phân tán qua nhiều phiên làm việc khác nhau).
  * `knowledge-update`: 61 câu (nhận diện sự thay đổi trạng thái thông tin theo thời gian, giải quyết mâu thuẫn tri thức).
  * `single-session-user`: 54 câu (truy hồi sự kiện do người dùng cung cấp trong 1 phiên duy nhất).
  * `single-session-assistant`: 48 câu (truy hồi thông tin do trợ lý phản hồi trong 1 phiên).
  * `single-session-preference`: 25 câu (suy luận sở thích ngầm định của người dùng).
* **Nguyên tắc kiểm thử OOD nghiêm ngặt:** Toàn bộ tham số đóng băng từ Lát cắt 1 được giữ nguyên trạng 100%, không tinh chỉnh hay tối ưu lại bất kỳ hệ số nào, nhằm thẩm định chính xác năng lực tổng quát hóa của giải thuật trong môi trường dữ liệu hoàn toàn mới.

---

## 4.4. HỆ THỐNG CÁC CẤU HÌNH ĐỐI CHỨNG (EXPERIMENTAL CONFIGURATIONS)

Để phân tích bóc tách (*ablation*) công bằng và toàn diện vai trò của từng thành phần kiến trúc, nghiên cứu thiết lập ma trận thực nghiệm gồm **6 cấu hình đối chứng chuẩn mực** chạy đồng thời trên cả hai lát cắt dữ liệu:

```
┌───────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                              MA TRẬN 6 CẤU HÌNH THỰC NGHIỆM ĐỐI CHỨNG                                 │
├────────────┬─────────────────────────────┬──────────────────────────┬─────────────────────────────────┤
│ Cấu hình   │ Cơ chế Kiểm soát Truy xuất  │ Xử lý Hậu truy xuất      │ Ý nghĩa / Vai trò Học thuật     │
├────────────┼─────────────────────────────┼──────────────────────────┼─────────────────────────────────┤
│ **C1**     │ Full-Context (Nhồi toàn bộ) │ Cắt ngân sách 3.500 tok  │ Baseline cận trên ngữ cảnh      │
│ **C2**     │ Always-Retrieve Top-5       │ Giữ nguyên K = 5 chunks  │ Baseline RAG truyền thống (HEMA)│
│ **C3**     │ Always-Retrieve Cutoff      │ Cắt lọc điểm s_i ≥ 0.45  │ Baseline lọc điểm (SmartSearch) │
│ **C4**     │ Single Threshold Gate       │ Top-5 nếu s_1 ≥ 0.48     │ Baseline Cổng tĩnh 1 ngưỡng     │
│ **C5**     │ Proposed V1 (Strict SKIP)   │ Adaptive-k (K_min = 3)   │ Đề xuất: 2 tầng + Strict SKIP   │
│ **C6**     │ Proposed V2 (Macro Routing) │ Adaptive-k (K_min = 3)   │ Đề xuất: 2 tầng + Macro-Routing │
└────────────┴─────────────────────────────┴──────────────────────────┴─────────────────────────────────┘
```

### Chi tiết kỹ thuật từng cấu hình:
1. **Cấu hình C1 (Full-Context Baseline):**
   * Mô phỏng cơ chế không dùng bộ nhớ ngoài: toàn bộ lịch sử hội thoại được nhồi thẳng vào prompt của mô hình tạo sinh `gemma2:9b`.
   * Áp dụng trần cắt ngữ cảnh danh nghĩa 3.500 tokens (thực đo qua tokenizer đạt trung bình $3.836,2$ tokens ở Lát cắt 1 và $3.266,3$ tokens ở Lát cắt 2; cấu hình `num_ctx = 6144`). Cấu hình này đại diện cho cách tiếp cận brute-force khi phụ thuộc hoàn toàn vào cửa sổ ngữ cảnh dài của LLM.
2. **Cấu hình C2 (Always-Retrieve Top-5 Baseline):**
   * Kế thừa nguyên bản kiến trúc RAG truyền thống trong các agent hội thoại hiện hành (như HEMA, Ahn 2025; Dòng 5 trong Bảng truy vết).
   * Mọi câu hỏi bất kể tính chất đều kích hoạt truy xuất vector và nhồi cố định đúng $K = 5$ đoạn trích có cosine similarity cao nhất vào prompt.
3. **Cấu hình C3 (Always-Retrieve Score-Cutoff Baseline):**
   * Kế thừa trường phái xếp hạng và cắt tỉa theo ngưỡng điểm tương đối từ SmartSearch (Derehag et al., 2026; Dòng 9 trong Bảng truy vết).
   * Mọi câu hỏi đều kích hoạt truy xuất, nhưng chỉ giữ lại các đoạn trích có điểm tương đồng thỏa mãn $s_i \ge \tau_{\text{cutoff}} = 0.45$ (tối đa lấy 5 đoạn trích). Cấu hình này giúp giảm bớt token rác nhưng vẫn phát sinh chi phí vector search trên mọi lượt hỏi.
4. **Cấu hình C4 (Single Threshold Static Gating Baseline):**
   * Cổng kiểm soát truy xuất tĩnh một tầng dựa trên ngưỡng tương đồng cực đại ($s_1 = \max\_sim$):
     * Nếu $s_1 \ge \tau_{\text{thresh}} = 0.48 \implies$ Kích hoạt `RETRIEVE`, lấy Top-5 đoạn trích.
     * Nếu $s_1 < 0.48 \implies$ Kích hoạt `SKIP`, không truy xuất bộ nhớ dài hạn.
   * Cấu hình này đại diện cho các giải pháp rule-based đơn giản hiện có trong tài liệu nghiên cứu.
5. **Cấu hình C5 (Proposed V1 Strict Gating):**
   * Phương pháp đề xuất chính của đề tài tích hợp cơ chế Dual-Signal Cascade Gating:
     * **Tầng 1 (Zero-Cost Dual Probe):** Thăm dò tức thời $s_1$ và Score Gap $\Delta s = s_1 - s_5$. Nếu $s_1 \ge 0.48$ và $\Delta s \ge 0.02 \implies$ `RETRIEVE` ngay (chi phí 0 token LLM). Nếu $s_1 \le 0.44 \implies$ `SKIP` ngay (Biến thể V1 - Strict SKIP).
     * **Tầng 2 (Arbitrator Fallback):** Nếu rơi vào vùng mơ hồ $0.44 < s_1 < 0.48$ hoặc phát hiện ảo ảnh điểm số ($s_1 \ge 0.48$ nhưng $\Delta s < 0.02$) $\implies$ Kích hoạt Trọng tài LLM siêu nhẹ TA-ARE phân định nhị phân.
     * **Hậu xử lý:** Nếu quyết định là `RETRIEVE`, áp dụng thuật toán cắt ngữ cảnh thích ứng Adaptive-k có sàn $K_{\text{min}} = 3$:
       $$k_{\text{final}} = \max\left(\arg\max_{i \in [0, n-2]}(s_i - s_{i+1}) + 1, \; 3\right)$$
6. **Cấu hình C6 (Proposed V2 Macro-Intent Gating):**
   * Tương tự cấu hình C5 nhưng tại nhánh điểm thấp ($s_1 \le 0.44$) của Tầng 1, hệ thống không bỏ qua hoàn toàn mà bổ sung bộ lọc định tuyến ý định vĩ mô (Macro-Intent Routing): nếu câu hỏi chứa các từ khóa tổng quan dài hạn (ví dụ: *"overall"*, *"summary"*, *"all sessions"*), hệ thống kích hoạt truy xuất vào kho tri thức Semantic Store thay vì bỏ qua (truy vết cơ sở: Dòng 20).
7. **Tuyên bố chính thức về Cấu hình C7-Jev:**
   * Cấu hình đề xuất mở rộng C7-Jev (*Jev-Mem via Typed Entities and Graph Relations*, Jiang et al., 2026, arXiv:2609.23986) **CHÍNH THỨC DỪNG VÀ ĐÓNG BĂNG, KHÔNG TRIỂN KHAI** (truy vết cơ sở: Dòng 31).
   * *Lý do dừng:* Nghiên cứu nguồn phụ thuộc dịch vụ phân loại độc quyền bên thứ ba (TypeSafe AI) và đòi hỏi tái thiết kế toàn bộ hạ tầng bộ nhớ sang đồ thị đa quan hệ (multi-relational graph), xung đột với cấu trúc Dual-Memory (Episodic + Semantic) và vượt quá phạm vi quỹ thời gian cho phép của Tiểu luận Chuyên ngành.

---

## 4.5. HỆ THỐNG CHỈ SỐ ĐO LƯỜNG VÀ PHƯƠNG PHÁP KIỂM ĐỊNH THỐNG KÊ

Mọi tuyên bố định lượng trong đề tài đều được lượng hóa qua hệ thống chỉ số đo lường toàn diện và các phép kiểm định thống kê nghiêm ngặt theo chuẩn mực học thuật quốc tế:

### 4.5.1. Hệ thống chỉ số đo lường (Evaluation Metrics)
1. **Chỉ số chất lượng câu trả lời:**
   * **Semantic QA Accuracy (Tỷ lệ chính xác ngữ nghĩa):** Tỷ lệ câu trả lời được LLM Judge độc lập (`gemini-3.5-flash-lite`) thẩm định là đạt độ chính xác ngữ nghĩa so với câu trả lời mẫu (*ground truth*).
   * **Token Lexical F1-Score:** Độ đo trùng khớp từ vựng cấp độ token giữa câu trả lời sinh ra và nhãn ground truth (đo lường sau khi đã loại bỏ từ dừng và chuẩn hóa ký tự).
2. **Chỉ số chi phí tài nguyên và độ trễ:**
   * **Prompt Tokens:** Số lượng token đầu vào thực tế nhồi vào mô hình tạo sinh `gemma2:9b` trong mỗi lượt hỏi.
   * **Gating Tokens:** Số lượng token tiêu thụ bởi Trọng tài Tầng 2 TA-ARE (phụ phí kiểm soát truy xuất).
   * **Total Tokens:** Tổng chi phí token toàn hệ thống ($\text{Total} = \text{Prompt Tokens} + \text{Gating Tokens}$).
   * **Average Chunks ($K_{\text{avg}}$):** Số lượng đoạn trích bộ nhớ hồi tưởng trung bình được đưa vào ngữ cảnh.
   * **Turn Latency (ms):** Tổng thời gian phản hồi trung bình từ lúc nhận câu hỏi đến khi hoàn tất câu trả lời (bao gồm độ trễ thăm dò vector, độ trễ Trọng tài Tầng 2 nếu có, và thời gian tạo sinh của LLM).
3. **Chỉ số hiệu suất chi phí tài nguyên (Cost-Efficiency Metrics):**
   * **Accuracy per 100 Prompt Tokens (Acc/100p):** Đo lường hiệu năng biên của việc sử dụng token ngữ cảnh:
     $$\text{Acc/100p} = \frac{\text{QA Accuracy (\%)}}{\text{Prompt Tokens} / 100}$$
   * **Accuracy per 100 Total Tokens (Acc/100t):** Hiệu suất tính gộp toàn bộ phụ phí token của hệ thống:
     $$\text{Acc/100t} = \frac{\text{QA Accuracy (\%)}}{\text{Total Tokens} / 100}$$

### 4.5.2. Phương pháp ước lượng độ biến thiên bằng Cluster Bootstrap Resampling
Theo các nghiên cứu chuẩn mực về phương pháp luận đánh giá trong Xử lý Ngôn ngữ Tự nhiên (Dror et al., ACL 2018; Koehn, EMNLP 2004; Card et al., EMNLP 2020; truy vết cơ sở: Dòng 25), khi mô hình suy luận ở chế độ tất định (`temperature = 0.0`), phương sai giữa các lần chạy lặp cố định seed bằng $0$. Độ biến thiên thực sự phản ánh khả năng khái quát hóa bắt nguồn từ việc tái lấy mẫu trên tập dữ liệu kiểm thử.

Hơn nữa, trong bài toán bộ nhớ hội thoại dài hạn, các câu hỏi trong cùng một cuộc hội thoại chia sẻ chung ngữ cảnh và thực thể (dữ liệu phụ thuộc lồng ghép - *nested observations*). Do đó, nghiên cứu áp dụng **Cluster Bootstrap Resampling** với $B = 1.000$ lần lặp tái lấy mẫu ở cấp độ **Cụm cuộc hội thoại (Conversation Clusters)**, cố định `random_seed = 42`. Mọi số liệu độ chính xác công bố trước hội đồng đều được báo cáo dưới dạng:
$$\text{Cluster Bootstrap Mean} \pm \text{Std} \; [95\% \text{ CI}]$$
trong đó khoảng tin cậy 95% Confidence Interval được xác định bằng phương pháp phân vị thực nghiệm (*empirical percentile method*).

### 4.5.3. Phương pháp kiểm định ý nghĩa thống kê bằng Paired Exact McNemar Test
Để so sánh mức độ chênh lệch hiệu năng giữa hai cấu hình đối đầu $A$ và $B$ trên cùng một tập câu hỏi ghép cặp, nghiên cứu sử dụng **Phép thử chính xác hai phía McNemar (Paired Exact McNemar Test)** thông qua hàm `scipy.stats.binomtest` trên các cặp bất đồng thuận (*discordant pairs*):
* Gọi $b$ là số câu cấu hình $A$ trả lời đúng nhưng cấu hình $B$ trả lời sai.
* Gọi $c$ là số câu cấu hình $A$ trả lời sai nhưng cấu hình $B$ trả lời đúng.
* Giá trị thống kê $p$-value được tính toán chính xác thông qua phân phối nhị thức hai phía:
  $$p = 2 \cdot \sum_{i = \max(b, c)}^{b + c} \binom{b + c}{i} 0.5^{b + c}$$
  đi kèm kiểm tra độ nhạy bằng phép thử tiệm cận Chi-square có hiệu chỉnh liên tục Edwards:
  $$\chi^2 = \frac{(|b - c| - 1)^2}{b + c}$$
Mức ý nghĩa thống kê quy chuẩn: $p < 0.05$ (đạt ý nghĩa thống kê), $p < 0.01$ (rất có ý nghĩa), $p < 0.001$ (ý nghĩa cực kỳ cao), và $p \ge 0.05$ (không có ý nghĩa thống kê, tức hai cấu hình tương đương về mặt thống kê).

### 4.5.4. Khung phân tích Đa mục tiêu và Đường biên Pareto (Pareto Frontier Analysis)
Để đánh giá toàn diện bài toán tối ưu hóa đa mục tiêu giữa hai trục mâu thuẫn: **Độ chính xác (QA Accuracy - cực đại hóa)** và **Chi phí tài nguyên (Prompt Tokens - cực tiểu hóa)**, nghiên cứu vận dụng lý thuyết tối ưu hóa Pareto chuẩn tắc:
* Cấu hình $A$ được định nghĩa là **thống trị Pareto (Pareto-dominate)** cấu hình $B$ khi và chỉ khi:
  $$\text{Accuracy}(A) \ge \text{Accuracy}(B) \quad \text{VÀ} \quad \text{Prompt\_Tokens}(A) \le \text{Prompt\_Tokens}(B)$$
  với ít nhất một bất đẳng thức xảy ra thực sự ngặt ($>$ hoặc $<$).
* Một cấu hình được xác định là một **Điểm tối ưu Pareto (Pareto-optimal point)** nếu không tồn tại bất kỳ cấu hình nào khác trong không gian thực nghiệm thống trị nó.
* Tập hợp tất cả các điểm tối ưu Pareto hợp thành **Đường biên Pareto (Pareto Frontier)** đại diện cho các lựa chọn đánh đổi tốt nhất mà hệ thống có thể đạt được.
