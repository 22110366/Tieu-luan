# BÁO CÁO TỔNG HỢP TOÀN BỘ QUÁ TRÌNH NGHIÊN CỨU & THỰC NGHIỆM
## Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
* **Sinh viên thực hiện:** Phạm Quốc Long — MSSV: 22110366
* **Chuyên ngành:** Trí Tuệ Nhân Tạo
* **Thời điểm báo cáo:** 24/10/2026 (Nghiệm thu toàn diện Giai đoạn B sạch & Chuẩn bị Benchmark Tuần 6-7)
* **Quy chuẩn tuân thủ:** 11 điều luật nghiên cứu trung thực tại [GEMINI.md](file:///c:/ncTLCN/GEMINI.md)

---

## 1. TỔNG QUAN TIẾN ĐỘ THEO 6 HẠNG MỤC LỚN

| # | Hạng mục lớn | Trọng số | Tình trạng | Tiến độ (%) | Đánh giá tóm lược |
|:-:|:---|:---:|:---:|:---:|:---|
| **1** | **Cơ sở lý thuyết & Khảo sát tài liệu** | 20% | Hoàn thành | **100%** | Khảo sát toàn văn 20+ công trình (2011–2026); xây dựng 23 dòng truy vết có đối chiếu bối cảnh tại [BANG_TRUY_VET_CO_SO.md](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md). |
| **2** | **Bản thiết kế Kiến trúc V3** | 20% | Hoàn thành | **100%** | Hoàn thiện [KIEN_TRUC_V3_VA_CO_SO.md](file:///c:/ncTLCN/KIEN_TRUC_V3_VA_CO_SO.md), khắc phục 5 nhược điểm cố hữu (Magnitude Mirage, Double Latency, Token Probe, False Negatives, Over-retrieval). |
| **3** | **Hiện thực hóa mã nguồn các module** | 30% | Hoàn thành | **100%** | Xong 5 module hoàn chỉnh: [episodic_memory.py](file:///c:/ncTLCN/episodic_memory.py), [semantic_memory.py](file:///c:/ncTLCN/semantic_memory.py), [retrieval_gating.py](file:///c:/ncTLCN/retrieval_gating.py), [dual_memory_agent.py](file:///c:/ncTLCN/dual_memory_agent.py), [qa_evaluator.py](file:///c:/ncTLCN/qa_evaluator.py). |
| **4** | **Kiểm thử đơn vị & Tái lập (Unit Tests)** | 10% | Hoàn thành | **100%** | **39/39 Unit Tests PASSED 100%**; bổ sung bài test cách ly đánh giá tĩnh T4 ([test_t4_eval_mode_isolation.py](file:///c:/ncTLCN/scratch/test_t4_eval_mode_isolation.py)) đạt chuẩn bảo toàn dữ liệu tuyệt đối (Delta = 0). |
| **5** | **Tài liệu báo cáo, Slide & Cẩm nang** | 10% | Hoàn thành | **100%** | Đã hoàn tất báo cáo Tuần 1-2, Tuần 3-4, Bản mô tả V3, Slide thuyết trình, Kịch bản bảo vệ và Cẩm nang giải thích thuật toán. |
| **6** | **Đóng gói Agent tích hợp & Benchmark** | 10% | Hoàn thành | **100%** | Đã hoàn tất Giai đoạn A (4,200 lượt offline); hoàn tất Giai đoạn B Lần 3 sạch 100% (1,200 lượt end-to-end, Chroma bảo toàn tuyệt đối Delta = 0, 0.0% lẫn tiếng Việt, Human-Judge Agreement 100%). Bảng số liệu chính thức đóng băng tại [HIEN_TRANG_DU_AN.md (Mục 7.8)](file:///c:/ncTLCN/HIEN_TRANG_DU_AN.md#L248). |

---

## 2. DÒNG THỜI GIAN CÁC PHÁT HIỆN KHOA HỌC CHÍNH

1. **Xây dựng Bảng Truy vết Cơ sở Thiết kế (Phiên 1–4):**
   Khảo sát có hệ thống từ lý thuyết sinh học thần kinh CLS (*O'Reilly et al., 2011*) và Hebbian (*1949*) đến các công trình RAG thích ứng hiện đại (*FrugalGPT, Adaptive-RAG, HEMA, HippoRAG*). Trải qua 2 lần rà soát nghiêm ngặt theo Mục 2 [GEMINI.md](file:///c:/ncTLCN/GEMINI.md), loại bỏ triệt để các trích dẫn suy đoán từ trí nhớ và chuẩn hóa 23 dòng truy vết có cơ sở xác minh nguồn thật.
2. **Khảo sát Retention Policy và gắn nhãn Giả thuyết / Heuristic tạm thời (Phiên 3–4):**
   Khảo sát cơ chế Time Decay và cắt tỉa từ HEMA (*Ahn 2025*) và Microsoft Research (*Kerestecioglu et al., 2026*); kết luận chưa có công trình trực tiếp định lượng tốc độ suy giảm $\lambda$ và hàm cắt tỉa theo mốc thời gian (`prune_before_timestamp`) trong bối cảnh agent hội thoại dài hạn. Tuân thủ nghiêm ngặt Mục 2 & 3 [GEMINI.md](file:///c:/ncTLCN/GEMINI.md), nghiên cứu gắn nhãn minh bạch là **GIẢ THUYẾT/HEURISTIC TẠM THỜI** và đưa vào danh sách tham số cần quét hiệu chuẩn thực nghiệm trên tập Dev (Dòng 7, Dòng 18 trong [BANG_TRUY_VET_CO_SO.md](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)).
3. **Hiện tượng lệch ngưỡng phân bố embedding (Phiên 5–6):**
   Khi chuyển từ bộ dữ liệu đồ chơi (toy set 24 câu) sang tập Dev chuẩn hóa 182 câu của benchmark LoCoMo (*ACL 2024*), nghiên cứu phát hiện phân bố cosine thực tế trên hội thoại dài tập trung ở dải thấp hơn nhiều so với dự đoán lý thuyết. Cặp ngưỡng đã được tái hiệu chuẩn thực nghiệm từ $(0.66, 0.68)$ về $(\tau_{\text{low}}=0.44, \tau_{\text{high}}=0.48, \delta_{\text{margin}}=0.02)$ để tối đa hóa $F_1$-score.
4. **Phát hiện giới hạn tự nhiên của Gating trên Category 5 (Phiên 8):**
   Thực nghiệm định lượng (Việc E & F) chứng minh các câu hỏi bẫy có tiền đề sai (False-Premise / Adversarial) mang đặc trưng cú pháp giống hệt câu hỏi ký ức thật, khiến bộ Gating Tầng 1 và Tầng 2 luôn ra quyết định `RETRIEVE`. Nghiên cứu làm rõ ranh giới kiến trúc: việc phát hiện bẫy và từ chối trả lời (Abstention) thuộc về tầng LLM Generator sau khi đọc ngữ cảnh, không thể giải quyết ở tầng Pre-Retrieval Gating.
5. **Phân biệt thực nghiệm giữa Biến thể V1 (Strict) và V2 (Macro Routing) (Phiên 9–10):**
   Trên tập dữ liệu LoCoMo tự nhiên, V1 và V2 cho kết quả giống hệt nhau do LoCoMo chỉ gồm câu hỏi vi mô ($0/66$ câu điểm thấp chứa từ khóa vĩ mô). Nghiên cứu đã thiết kế phép thử đối chứng có kiểm soát (*Controlled Empirical Probe*) với câu hỏi tổng hợp dài hạn để chứng minh V1 mắc lỗi False Negative nghiêm trọng (SKIP hoàn toàn), trong khi V2 định tuyến chính xác sang Semantic Store.
6. **Đóng gói `dual_memory_agent.py` và Cố định Ngân sách Prompt (Phiên 11):**
   Tích hợp trọn vẹn 6 cấu hình đối chứng (C1: Full-Context, C2: Always Top-5, C3: Score-Cutoff, C4: Single-Threshold, C5: Proposed V1, C6: Proposed V2) cùng nhánh thử nghiệm **C7-Jev** (thay thế LLM Trọng tài Tầng 2 bằng mô hình Jev của TypeSafe AI, không liên quan nghịch lý Jevons). Khóa cứng trần ngân sách prompt danh nghĩa 3,500 tokens (thực đo API ~4,048 tokens do tokenizer BPE và system instruction).
7. **Hành trình 3 lần chạy Giai đoạn B — Case Study điển hình về Kiểm soát chất lượng & Trung thực học thuật (Phiên 13–15):**
   Quá trình thực nghiệm Giai đoạn B (1,200 lượt đánh giá end-to-end trên Draw 42) là minh chứng mẫu mực cho việc thực thi nghiêm ngặt 11 điều luật [GEMINI.md](file:///c:/ncTLCN/GEMINI.md), kiên quyết không che giấu lỗi hay làm đẹp số liệu qua 3 chặng:
   * **Lần 1 (Sự cố ô nhiễm Chroma Store & Mã lỗi 401 $\rightarrow$ HỦY BỎ 100%):** Sau khi hoàn tất 1,200 lượt chạy đầu tiên, khâu kiểm tra chéo thủ công (Việc Q) phát hiện C3 bị 0% ở Cat 1/2 và sinh câu trả lời bất thường *(only the question itself is recorded in memory)*. Điều tra truy vết phát hiện `agent.step()` ghi câu hỏi test vào DB làm store phình từ 2,447 lên 4,859 traces, đồng thời Judge bị sót mã lỗi 401 gây auto-fail 153 câu. Dù số liệu C5/C6 lúc đó đạt kết quả bề ngoài rất đẹp, nghiên cứu đã **hủy bỏ toàn bộ 1,200 bản ghi** để làm sạch lại từ đầu.
   * **Lần 2 (Sự cố Confounder ngôn ngữ & Language Priming $\rightarrow$ HỦY BỎ 100%):** Đã khắc phục triệt để lỗi ô nhiễm bằng cờ `eval_mode=True` (pass test cách ly T4). Tuy nhiên, khi đối chiếu thủ công 20 câu (Việc Q) và quét toàn bộ 1,200 bản ghi (Việc V), phát hiện tiêu đề ngữ cảnh cũ dùng tiếng Việt (`### CÁC ĐOẠN KÝ ỨC LIÊN QUAN TRÍCH XUẤT:`) đã vô tình đóng vai trò "mồi ngôn ngữ", kích hoạt Generator ở các cấu hình Retrieval C2-C6 sinh tiếng Việt (chiếm 60.0%–75.5%), trong khi C1 Full-Context không có header này nên sinh 100% tiếng Anh. Confounder bất đối xứng này kéo tụt F1 xuống ~0.05 và gây lỗi False Positive ở Judge. Dù tốn thêm ~2,400 lời gọi API, nghiên cứu tiếp tục **hủy bỏ toàn bộ kết quả Lần 2**.
   * **Lần 3 (Chuẩn hóa tiếng Anh toàn diện, Sạch 100%, Đóng băng chính thức):** Chuẩn hóa header `### RETRIEVED MEMORY SEGMENTS:` và ép chỉ thị tiếng Anh cứng trong code (Dòng 23 [BANG_TRUY_VET_CO_SO.md](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)). Dù gặp sự cố Quota Free Tier (2,500 req/ngày), script đã tự resume an toàn tại câu 85 và hoàn tất trọn vẹn 1,200 câu. Kết quả: Tỷ lệ lẫn tiếng Việt đạt **0.0% trên cả 6 cấu hình**, Chroma bảo toàn 2,447 traces (Delta = 0), Human-Judge Agreement đạt **20/20 câu (100.0%)**, và C6 xác lập đỉnh cao Token Efficiency Ratio (14.93, gấp 18.9 lần C1). Toàn bộ số liệu Lần 3 được **nghiệm thu và đóng băng chính thức**.

---

## 3. CÁC QUYẾT ĐỊNH THIẾT KẾ QUAN TRỌNG VÀ CƠ SỞ TRUY VẾT

| Quyết định thiết kế cốt lõi | Lý do kỹ thuật & Bối cảnh | Tham chiếu trong [BANG_TRUY_VET_CO_SO.md](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md) |
| :--- | :--- | :---: |
| **Kiến trúc bộ nhớ kép (Dual-Memory)** | Phân tách Episodic (học nhanh, chi tiết) và Semantic (học chậm, khái quát) theo thuyết CLS (*O'Reilly 2011*), chu trình Write–Manage–Read (*Du 2026*), và tóm tắt Semantic định kỳ (*HEMA 2025, Microsoft 2026*). | Dòng 8, Dòng 16 |
| **Cơ chế Cascade 2 tầng (Rẻ trước, Đắt sau)** | Tầng 1 lọc Cosine không tốn token; chỉ dùng LLM Tầng 2 khi rơi vào vùng mơ hồ, kế thừa nguyên lý Cascade chi phí (*FrugalGPT, Chen et al. 2023*) kết hợp cổng Cosine (*CraniMem 2026*) và cấu trúc 2 ngưỡng (*Badshah et al., COLM 2026*). | Dòng 1, Dòng 2, Dòng 3 |
| **Hiệu chuẩn và đóng băng ngưỡng trên Dev Set** | Tuyệt đối không dùng ngưỡng cố định; quét $\arg\max F_1$ và đóng băng theo phân bố embedding trên tập Dev (*FluxMem 2026, Beyond Self-Knowledge 2026, Loghmani 2026*). | Dòng 4 |
| **Bảo vệ chống The Magnitude Mirage** | Bổ sung Score Gap $\Delta s = s_1 - s_k < \delta_{\text{margin}}$ phát hiện phân bố điểm phẳng, tránh ảo ảnh điểm tuyệt đối (*Holdcroft et al., 09/2026*). | Dòng 10 |
| **Hậu truy xuất thích ứng Adaptive-k** | Cắt gọt tại điểm sụt giảm tương đồng dốc nhất $k = \arg\max(s[i] - s[i+1])$ thay vì cố định Top-K (*Chihiro Taguchi et al., 2025*). | Dòng 11 |
| **Prompt Trọng tài Tầng 2 cân bằng (TA-ARE)** | Thiết kế Prompt Time-Aware kết hợp 4-shot ICL cân bằng để chống thiên lệch tự tin thái quá (*RetrievalQA, Zhang et al. ACL 2024*). | Dòng 14 |
| **Macro Routing (Biến thể V2)** | Định tuyến sang Semantic Store khi $s_1 \le \tau_{\text{low}}$ nhưng câu hỏi chứa ý định vĩ mô; phát hiện giới hạn benchmark LoCoMo tự nhiên và chứng minh bằng thực nghiệm đối chứng (*CraniMem Phụ lục D, Du 2026, Thực nghiệm đối chứng ngày 16/10/2026*). | Dòng 1, Dòng 16, Dòng 20 |
| **Chính sách Retention & Time Decay** | Khảo sát HEMA (*Ahn 2025*) và Microsoft Research (*2026*); gắn nhãn GIẢ THUYẾT/HEURISTIC TẠM THỜI cho tốc độ suy giảm $\lambda$ và hàm cắt tỉa `prune_before_timestamp`, đưa vào lưới quét hiệu chuẩn trên tập Dev. | Dòng 7, Dòng 18 |
| **Ánh xạ nhị phân benchmark LoCoMo** | Chuyển đổi 5 phân loại tác vụ của LoCoMo sang nhãn nhị phân Gating (Cat 1, 2, 4 $\rightarrow$ RETRIEVE; Cat 3, 5 $\rightarrow$ SKIP) kèm giới hạn thiết kế minh bạch (*LoCoMo ACL 2024*). | Dòng 19 |
| **Chuẩn hóa Ngân sách Prompt** | Giới hạn trần 3,500 tokens danh nghĩa và đo lường trực tiếp bằng `usageMetadata.promptTokenCount` từ API (*HEMA, Ahn 2025*). | Dòng 22 |
| **Chuyển đổi sang `gemini-3.5-flash-lite`** | Khắc phục sự cố Google khai tử toàn bộ dòng Gemini 2.x (HTTP 404); bản 3.5 Lite phản hồi cực nhanh, không suy hao token ngầm. | Dòng 21 |
| **Chế độ đánh giá tĩnh `eval_mode=True`** | Đóng băng hoàn toàn trạng thái store trong lúc benchmark, giải quyết triệt để sự cố ô nhiễm database (đạt chuẩn bảo toàn qua bài test cách ly T4). | Giải pháp kỹ thuật Việc T (Pass 100% test T4) |
| **Ép ngôn ngữ tiếng Anh nhất quán trong Generator** | Chuẩn hóa header `### RETRIEVED MEMORY SEGMENTS:` và chỉ thị system prompt cứng `"Always respond strictly in English."` để loại bỏ triệt để Confounder ngôn ngữ (tỷ lệ lẫn tiếng Việt giảm từ 60-75% về 0.0%), đảm bảo Lexical F1 phản ánh đúng thực thể và triệt tiêu False Positive ở LLM Judge. | Dòng 23 |

---

## 4. CÁC SỰ CỐ KỸ THUẬT VÀ BÀI HỌC RÚT RA

1. **Sự cố Google deprecate Gemini 2.x (HTTP 404):**
   * *Nguyên nhân:* Google AI Studio đột ngột ngừng phục vụ các model 2.x (`gemini-2.5-flash`, `2.0-flash`, `1.5-flash`) vào ngày 16/10/2026.
   * *Khắc phục:* Viết script thăm dò endpoint thực tế, chuyển đổi toàn bộ Generator và Judge sang `gemini-3.5-flash-lite` hoạt động ổn định 100%.
2. **Sự cố ô nhiễm Chroma Memory Store (Sự cố nghiêm trọng nhất):**
   * *Nguyên nhân:* Nhầm lẫn giữa luồng agent đàm thoại tương tác sống (cần ghi nhớ lượt chat) và luồng benchmark đánh giá tĩnh (phải giữ nguyên database).
   * *Khắc phục:* Thêm cờ `eval_mode=True` chặn toàn bộ lệnh ghi vào Episodic, Semantic và Recent Turns; xóa sạch và rebuild lại kho Chroma gốc 2,447 traces.
3. **Sự cố cạn kiệt Quota API Free Tier:**
   * *Nguyên nhân:* Hạn mức miễn phí 500 requests/ngày/key và 15 RPM khiến benchmark lớn bị nghẽn và timeout.
   * *Khắc phục:* Thiết kế hệ thống Key Pool tự động nhận diện, xoay vòng nhiều API key và cơ chế Exponential Backoff tự phục hồi khi gặp 429/503.
4. **Sự cố bỏ sót mã lỗi HTTP 401 ở LLM Judge:**
   * *Nguyên nhân:* Danh sách retry của Judge chỉ bắt `[403, 429, 503...]` mà bỏ quên `401` (Key không hợp lệ), khiến script retry vô ích trên key chết và auto-fail 83 câu C2, 70 câu C3.
   * *Khắc phục:* Bổ sung mã 401 kèm cơ chế loại bỏ vĩnh viễn key hỏng ra khỏi pool ngay lập tức, chuyển quyền thực thi sang key khỏe mạnh kế tiếp.
5. **Sự cố Confounder ngôn ngữ (Language Priming Confounder):**
   * *Nguyên nhân:* Tiêu đề ngữ cảnh trích xuất dùng tiếng Việt (`### CÁC ĐOẠN KÝ ỨC LIÊN QUAN TRÍCH XUẤT:`) vô tình kích hoạt Generator sinh tiếng Việt ở các cấu hình Retrieval C2-C6 (60.0%–75.5%), trong khi C1 Full-Context không có header nên sinh 100% tiếng Anh. Confounder bất đối xứng này kéo tụt F1 xuống ~0.05 và gây lỗi False Positive ở LLM Judge.
   * *Khắc phục:* Chuẩn hóa header sang tiếng Anh thuần túy (`### RETRIEVED MEMORY SEGMENTS:`) kết hợp chỉ thị `"Always respond strictly in English."` trong prompt Generator; đưa tỷ lệ lẫn tiếng Việt về đúng 0.0% trên toàn bộ 6 cấu hình, nâng Human-Judge Agreement lên tuyệt đối 100% (20/20 câu MATCH).

---

## 5. GIỚI HẠN HẠ TẦNG THỰC NGHIỆM VÀ ĐỀ XUẤT NÂNG CẤP

* **Rào cản hạ tầng hiện tại:**
  * Toàn bộ các thử nghiệm hiện tại đang vận hành trên tầng **Free Tier** của Google AI Studio (500 RPD và 15 RPM mỗi key).
  * Việc chạy 1,200 lượt đánh giá end-to-end tiêu tốn ~2,400 lời gọi API (Generator + Judge), vượt quá sức chứa trong ngày của một tài khoản đơn lẻ, buộc phải sử dụng giải pháp tình thế là xoay vòng Key Pool nhiều tài khoản.
  * Tốc độ benchmark bị kéo dài do phải duy trì giãn cách an toàn 1.0–1.5s/câu để tránh lỗi 429 Rate Limit.
* **Đề xuất nâng cấp cho Benchmark chính thức (Tuần 6-7):**
  * Đề xuất sinh viên/GVHD kích hoạt gói trả phí **Pay-as-you-go (Tier 1 Billing)** trên Google Cloud Console cho 1 tài khoản chính thức trước đợt benchmark toàn diện Tuần 6-7 (trên 1,444 câu hỏi đầy đủ của LoCoMo).
  * Chi phí ước tính với `gemini-3.5-flash-lite` rất thấp (~$0.50 – $1.00 cho toàn bộ benchmark), nhưng sẽ gỡ bỏ hoàn toàn giới hạn 500 RPD và tăng tốc độ xử lý lên gấp 5–10 lần mà không sợ rủi ro gián đoạn hạn mức.

---

## 6. CÁC VIỆC CẦN HOÀN TẤT TRƯỚC KHI VIẾT BÁO CÁO TLCN CHÍNH THỨC

```mermaid
graph LR
    A["Việc U & Việc Q: Stage B Sạch 100% - [HOÀN TẤT]"] --> B["Nghiệm thu Số liệu Stage B Sạch & Đóng băng - [HOÀN TẤT]"]
    B --> C["Chuẩn bị Giai đoạn C: Benchmark Tuần 6-7 (1,444 câu) - [TRỌNG TÂM DUY NHẤT]"]
    C --> D["Viết Bản thảo Khóa luận TLCN Hoàn chỉnh"]
```

1. **Hoàn tất Giai đoạn B Sạch 100% (Việc U & Việc Q — ĐÃ HOÀN TẤT):**
   * Đã hoàn tất 1,200 / 1,200 lượt đánh giá end-to-end trên Draw 42 ($N=200$/cấu hình).
   * Cơ sở dữ liệu Chroma [benchmark_test_store](file:///c:/ncTLCN/data/benchmark_test_store) được bảo toàn tuyệt đối 2,447 traces (Delta = 0).
   * Quét toàn bộ 1,200 bản ghi xác nhận 0.0% lẫn tiếng Việt trên cả 6 cấu hình (100% Pure English).
   * Thẩm định chéo thủ công Việc Q trên 20 câu mẫu đạt độ đồng thuận tuyệt đối: **20 / 20 câu MATCH (100.0% Agreement)**.
2. **Đóng băng Số liệu Chính thức Giai đoạn B (ĐÃ HOÀN TẤT):**
   * Đã cập nhật bảng số liệu 6 cấu hình, F1, độ trễ, chi phí token, Token Efficiency Ratio và kiểm định McNemar chính thức tại [HIEN_TRANG_DU_AN.md (Mục 7.8–7.13)](file:///c:/ncTLCN/HIEN_TRANG_DU_AN.md#L248).
   * Đã bổ sung cơ sở khoa học loại bỏ Confounder ngôn ngữ vào Dòng 23 của [BANG_TRUY_VET_CO_SO.md](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md).
3. **Chuẩn bị Giai đoạn C: Benchmark chính thức Tuần 6-7 quy mô 1,444 câu (NHIỆM VỤ DUY NHẤT CÒN LẠI):**
   * Mở rộng quy mô từ tập con Draw 42 ($N=200$) lên toàn bộ 1,444 câu hỏi của 10 cuộc hội thoại LoCoMo đầy đủ để đạt ý nghĩa thống kê cao nhất.
   * Kích hoạt Tier 1 Pay-as-you-go trên Google Cloud Console để mở rộng hạn mức API, nâng tốc độ benchmark và loại trừ rủi ro cạn Quota.
   * Lên phương án chạy lặp $K \ge 3$ để ước lượng chính thức phương sai non-determinism của Gemini API ở `temperature=0.0`.

---
*Báo cáo được lưu trữ chính thức tại [data/BAO_CAO_TONG_HOP_TOAN_BO_QUA_TRINH.md](file:///c:/ncTLCN/data/BAO_CAO_TONG_HOP_TOAN_BO_QUA_TRINH.md).*

