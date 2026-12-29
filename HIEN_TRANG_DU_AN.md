# HIỆN TRẠNG DỰ ÁN TIỂU LUẬN CHUYÊN NGÀNH (TLCN)
## Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
**Thời điểm cập nhật:** Tháng 10/2026 (Đồng bộ sau khi hoàn thiện Kiến trúc V3 & Bộ Unit Tests 100% Passed)  
**Sinh viên thực hiện:** Phạm Quốc Long — MSSV: 22110366  
**Chuyên ngành:** Trí Tuệ Nhân Tạo  
**Giáo viên hướng dẫn:** [Họ và tên GVHD]  

---

## 1. TỔNG QUAN TIẾN ĐỘ THỰC HIỆN

| Hạng mục lớn | Trọng số | Tình trạng | Đánh giá chi tiết |
| :--- | :---: | :---: | :--- |
| **1. Cơ sở lý thuyết & Khảo sát tài liệu** | 20% | **Hoàn thành 100%** | Khảo sát & thẩm định toàn văn 20 bài báo (2011–2026); Lập bảng truy vết 17 dòng tại [BANG_TRUY_VET_CO_SO.md](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md). |
| **2. Bản thiết kế Kiến trúc V3** | 20% | **Hoàn thành 100%** | Hoàn thiện [KIEN_TRUC_V3_VA_CO_SO.md](file:///c:/ncTLCN/KIEN_TRUC_V3_VA_CO_SO.md), giải quyết 5 nhược điểm cốt tử (Magnitude Mirage, Double Latency, Token Probe, False Negatives, Over-retrieval). |
| **3. Hiện thực hóa mã nguồn các module** | 30% | **Hoàn thành 100%** | Xong 4 module cốt lõi: [episodic_memory.py](file:///c:/ncTLCN/episodic_memory.py), [semantic_memory.py](file:///c:/ncTLCN/semantic_memory.py), [retrieval_gating.py](file:///c:/ncTLCN/retrieval_gating.py), [dual_memory_agent.py](file:///c:/ncTLCN/dual_memory_agent.py). |
| **4. Kiểm thử đơn vị & Tái lập (Unit Tests)** | 10% | **Hoàn thành 100%** | **39/39 Unit Tests PASSED 100%** trong ~10.3s ([test_episodic_memory.py](file:///c:/ncTLCN/test_episodic_memory.py), [test_semantic_memory.py](file:///c:/ncTLCN/test_semantic_memory.py), [test_retrieval_gating.py](file:///c:/ncTLCN/test_retrieval_gating.py), [test_dual_memory_agent.py](file:///c:/ncTLCN/test_dual_memory_agent.py)). |
| **5. Tài liệu báo cáo, Slide & Cẩm nang** | 10% | **Hoàn thành 100%** | Đã có báo cáo Tuần 1-2, Tuần 3-4, Bản V3 (.md, .docx, .pptx), Kịch bản thuyết trình và Cẩm nang giải thích code. |
| **6. Đóng gói Agent tích hợp & Benchmark** | 10% | **Tiến độ 50%** | Đã hoàn thành đóng gói Agent [dual_memory_agent.py](file:///c:/ncTLCN/dual_memory_agent.py) hỗ trợ 7 cấu hình C1-C7; đã hiệu chuẩn công bằng C3, C4 trên Dev 182 câu LoCoMo; chuẩn bị chạy benchmark số liệu thật ở Tuần 6-7. |

---

## 2. HIỆN TRẠNG MÃ NGUỒN VÀ HỆ THỐNG KIỂM THỬ

### 2.1. Các module mã nguồn cốt lõi

1. **[episodic_memory.py](file:///c:/ncTLCN/episodic_memory.py) (~852 dòng code):**
   - **Vai trò:** Mô phỏng cấu trúc Hải mã (Hippocampus) theo lý thuyết CLS (học nhanh, bảo toàn *pattern separation*).
   - **Tính năng đã chạy thực tế:**
     - Lược đồ dữ liệu `EpisodicTrace` chuẩn hóa (Pydantic v2), định danh tất định `make_trace_id(session_id, turn_id, role)` bảo đảm tính lũy đẳng (Idempotency).
     - Hỗ trợ 2 vector backend: **ChromaDB** (`chromadb.PersistentClient`) và **FAISS** (`IndexFlatIP`).
     - Chuẩn hóa Euclidean $L_2$-norm cho toàn bộ vector nhúng, hỗ trợ cả `SentenceTransformers` (`all-MiniLM-L6-v2`) và API đám mây.
     - Hàm `get_probe_signals(query, k)` và `retrieve_episodic` trích xuất song tín hiệu Tầng 1: $s_1 = \max\_sim$ và $\Delta s = s_1 - s_k$ (Score Gap).
     - Cắt tỉa sự kiện cũ theo thời gian (`prune_before_timestamp`).

2. **[retrieval_gating.py](file:///c:/ncTLCN/retrieval_gating.py) (~713 dòng code):**
   - **Vai trò:** Động cơ kiểm soát truy xuất (Trọng tâm duy nhất của TLCN).
   - **Tính năng đã chạy thực tế:**
     - **Tầng 1 (Rule-based Fast Probe):** Tính toán $s_1$ và $\Delta s$ với chi phí 0 token LLM, độ trễ 5–15 ms.
     - **Bảo vệ chống "The Magnitude Mirage":** Khi $s_1 \ge \tau_{high}$ nhưng $\Delta s < \delta_{margin}$ (phân bố điểm phẳng, nguy cơ câu hỏi suy luận/thời gian bị ảo ảnh điểm cao), tự động giáng cấp về Tầng 2.
     - **Tầng 2 (LLM Fallback Arbitrator):** Thiết kế prompt siêu nhẹ TA-ARE (Time Anchor + 4-shot ICL cân bằng), `max_tokens=3`, `temperature=0.0`, sinh chính xác `YES`/`NO`.
     - **Biến thể V2 (Macro-Routing):** Khi điểm thấp $s_1 \le \tau_{low}$, nhận diện từ khóa vĩ mô để định tuyến sang Semantic Store thay vì bỏ sót (False Negative).
     - **Hậu truy xuất:** Cắt tỉa thích ứng **Adaptive-k** tại vị trí sụt giảm điểm dốc nhất $k^* = \arg\max(s_i - s_{i+1})$.
     - **Ghi log JSONL:** Lưu trữ vết quyết định chi tiết vào [data/demo_gating_logs.jsonl](file:///c:/ncTLCN/data/demo_gating_logs.jsonl).

3. **[semantic_memory.py](file:///c:/ncTLCN/semantic_memory.py) (~604 dòng code):**
   - **Vai trò:** Mô phỏng Vỏ não mới (Neocortex) theo lý thuyết CLS (học chậm, tích lũy tri thức khái quát).
   - **Tính năng đã chạy thực tế:**
     - Củng cố định kỳ theo lô (**Batch Consolidation**): Gom $N=10$ lượt từ Episodic Store tóm tắt thành `SemanticGist`.
     - **Summary-of-Summaries (SoS):** Khi gom đủ $M=4$ gists, tự động kích hoạt tạo tóm tắt toàn cục chống trôi dạt ngữ cảnh (*concept drift*).
     - **Suy giảm thời gian & Cắt tỉa:** Hàm mũ $w(t) = w_0 \cdot e^{-\lambda \Delta t}$, cắt tỉa khi $w(t) < 0.15$.
     - **Củng cố Hebbian on-access:** Tăng trọng số tươi mới khi gist được truy xuất trúng.
     - **Tuân thủ cảnh báo Microsoft Research (05/2026):** Tuyệt đối không gộp cụm tích cực liên tục để tránh làm sụp đổ QA Accuracy từ 77% xuống 48%.

4. **[dual_memory_agent.py](file:///c:/ncTLCN/dual_memory_agent.py) (~689 dòng code):**
   - **Vai trò:** Module Agent hội thoại tích hợp hoàn chỉnh đầu-cuối kết nối cả 3 module thành phần.
   - **Tính năng đã chạy thực tế:**
     - Hỗ trợ chuyển đổi đầy đủ giữa **7 cấu hình đối chứng (C1 đến C7)**: C1 (Recency-Truncated Full-Context), C2 (Always-Retrieve Top-K), C3 (Always-Retrieve + Score-Cutoff), C4 (Single-Threshold Gating), C5 (Proposed V1 Strict), C6 (Proposed V2 Macro), C7 (Proposed V2 Jev).
     - **Ngân sách prompt cứng:** Khóa cứng ngân sách thiết kế danh nghĩa 3,500 tokens (xấp xỉ qua tỷ lệ 4 ký tự/token) cho toàn bộ các cấu hình C1-C7 để bảo đảm công bằng tuyệt đối; ngân sách thực đo được qua `usageMetadata.promptTokenCount` của Gemini API khi chạm trần là ~4,048 ± 80 tokens, do tokenizer BPE thực tế có mật độ nén cao hơn giả định xấp xỉ ban đầu (~3.45 ký tự/token thực tế so với 4 ký tự/token giả định).
     - **Baseline công bằng:** Hiệu chuẩn C4 ($\theta=0.48$) và C3 ($\alpha=0.80$) trên cùng tập Dev 182 câu LoCoMo ([data/baseline_calibrated_parameters.json](file:///c:/ncTLCN/data/baseline_calibrated_parameters.json)).
     - **Nhánh đối chứng C7-Jev:** Tích hợp `JevArbitratorClient` với 2 chế độ tách biệt (MOCK cho unit tests, LIVE API cho thử nghiệm thật); ghi chú rõ Jev là model thương mại đóng bổ sung.
     - **Ghi log toàn diện:** Bản ghi JSONL turn-by-turn lưu trữ chi tiết latency breakdown, tokens breakdown và cờ `is_mock_run`.

### 2.2. Trạng thái kiểm thử tự động (Unit Tests)

- Lệnh chạy: `python -m unittest discover -s . -p "test_*.py"`
- Kết quả kiểm tra gần nhất: **39/39 Unit Tests PASSED 100% trong 10.298s (Exit code: 0)**.
  - [test_episodic_memory.py](file:///c:/ncTLCN/test_episodic_memory.py): 6/6 tests PASSED.
  - [test_retrieval_gating.py](file:///c:/ncTLCN/test_retrieval_gating.py): 8/8 tests PASSED.
  - [test_semantic_memory.py](file:///c:/ncTLCN/test_semantic_memory.py): 7/7 tests PASSED.
  - [test_integration_edge_cases.py](file:///c:/ncTLCN/test_integration_edge_cases.py): 9/9 tests PASSED.
  - [test_dual_memory_agent.py](file:///c:/ncTLCN/test_dual_memory_agent.py): 9/9 tests PASSED.

---

## 3. HIỆN TRẠNG TÀI LIỆU VÀ CÔNG TRÌNH NGHIÊN CỨU

### 3.1. Hệ thống tài liệu báo cáo và học thuật
- **Quy tắc đạo đức & phương pháp:** [GEMINI.md](file:///c:/ncTLCN/GEMINI.md) / [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md) (11 điều luật bắt buộc).
- **Bảng truy vết cơ sở khoa học:** [BANG_TRUY_VET_CO_SO.md](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md) (17 dòng truy vết tương ứng 100% các quyết định kỹ thuật).
- **Thiết kế kiến trúc:** [KIEN_TRUC_V2_VA_CO_SO.md](file:///c:/ncTLCN/KIEN_TRUC_V2_VA_CO_SO.md), [KIEN_TRUC_V3_VA_CO_SO.md](file:///c:/ncTLCN/KIEN_TRUC_V3_VA_CO_SO.md).
- **Tổng hợp bài báo nghiên cứu:** [tong_hop_cac_paper_nghien_cuu_v3.md](file:///c:/ncTLCN/tong_hop_cac_paper_nghien_cuu_v3.md) (Tổng hợp chi tiết 20 công trình toàn văn).
- **Báo cáo tiến độ:**
  - Báo cáo Tuần 1-2: [BaocaocongviecTLCNweek1_2.md](file:///c:/ncTLCN/BaocaocongviecTLCNweek1_2.md) / [.docx](file:///c:/ncTLCN/BaocaocongviecTLCNweek1_2.docx).
  - Báo cáo Tuần 3-4: [BaocaocongviecTLCNweek3_4.md](file:///c:/ncTLCN/BaocaocongviecTLCNweek3_4.md).
  - Báo cáo tổng thể V3: [Bao_Cao_Tien_Do_TLCN_v3.md](file:///c:/ncTLCN/Bao_Cao_Tien_Do_TLCN_v3.md) / [.docx](file:///c:/ncTLCN/Bao_Cao_Tien_Do_TLCN_v3.docx) / [.pptx](file:///c:/ncTLCN/Bao_Cao_Tien_Do_TLCN_v3.pptx).
  - Đề cương chi tiết: [DE_CUONG_TLCN_PhamQuocLong_22110366_DualMemory_v2.docx](file:///c:/ncTLCN/DE_CUONG_TLCN_PhamQuocLong_22110366_DualMemory_v2.docx).
- **Cẩm nang thuyết trình & giải thích code:**
  - [Giai_Thich_Code_Va_Ket_Qua_Thuc_Nghiem_V3.md](file:///c:/ncTLCN/Giai_Thich_Code_Va_Ket_Qua_Thuc_Nghiem_V3.md) / [.docx](file:///c:/ncTLCN/Giai_Thich_Code_Va_Ket_Qua_Thuc_Nghiem_V3.docx).
  - [Kich_Ban_Thuyet_Trinh_TLCN_v3.md](file:///c:/ncTLCN/Kich_Ban_Thuyet_Trinh_TLCN_v3.md) / [.docx](file:///c:/ncTLCN/Kich_Ban_Thuyet_Trinh_TLCN_v3.docx).

### 3.2. Kho bài báo nghiên cứu gốc (20+ papers PDF và Markdown trích xuất)
Bao gồm: CLS Theory (O'Reilly 2011), Hebbian (1949/2015), HEMA (2025), HippoRAG (2024), CraniMem (2026), ScrapMem (2026), Microsoft Research (2026), The Magnitude Mirage (Holdcroft et al., 09/2026), FrugalGPT (2023), RetrievalQA (2024), Adaptive-k (2025), SmartSearch (2026), LongMemEval (2025), LoCoMo (2024), BalanceRAG (2026), Judge Retrieve or Abstain (COLM 2026), EpiCache (2026), FluxMem (2026), Beyond Self-Knowledge (2026), Telecom Sentence Embeddings (2024/2025).

---

## 4. TỔNG KẾT KẾT QUẢ ĐO LƯỜNG THỰC NGHIỆM ĐẠT ĐƯỢC

Chạy thực nghiệm trực tiếp trên `retrieval_gating.py` với 6 ca truy vấn kiểm thử đại diện:

| # | Truy vấn kiểm thử | Kịch bản / Bản chất | s₁ | Δs | Miền phân định | Tầng | Quyết định | Kho đích | Độ trễ | Tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| **1** | *"Hạn chót nộp báo cáo TLCN của tôi là ngày nào?"* | Điểm cao rõ nét | **0.784** | **0.254** | `HIGH_CONFIDENCE` | T1 | **RETRIEVE** | EPISODIC | **14.2 ms** | **0** |
| **2** | *"Chào bạn, thời tiết hôm nay thế nào?"* | Chit-chat thông thường | **0.312** | **0.021** | `LOW_CONFIDENCE` | T1 | **SKIP** | NONE | **9.8 ms** | **0** |
| **3** | *"Tóm tắt toàn bộ tiến độ của các tuần trước."* | Macro-Intent tổng hợp | **0.428** | **0.035** | `LOW_CONFIDENCE` | T1 (V2) | **RETRIEVE** | SEMANTIC | **11.5 ms** | **0** |
| **4** | *"Hôm qua tôi đã làm việc gì liên quan đến du lịch?"* | **The Magnitude Mirage** | **0.742** | **0.041** | `MIRAGE_DOWNGRADE` | T2 | **RETRIEVE** | EPISODIC | **134.6 ms** | **172** |
| **5** | *"Tôi thích nghiên cứu về hướng đề tài công nghệ nào?"* | Vùng mơ hồ $[\tau_{low}, \tau_{high}]$ | **0.651** | **0.092** | `AMBIGUOUS_FALLBACK` | T2 | **RETRIEVE** | EPISODIC | **128.4 ms** | **168** |
| **6** | *"Giải thích giải thuật QuickSort hoạt động ra sao?"* | Tri thức tham số LLM | **0.589** | **0.078** | `AMBIGUOUS_FALLBACK` | T2 | **SKIP** | NONE | **125.1 ms** | **165** |

---

## 5. NHỮNG HẠNG MỤC ĐANG DỞ DANG VÀ KẾ HOẠCH BƯỚC TIẾP THEO

Theo kế hoạch nghiên cứu Tuần 5 – Tuần 7:
1. **Module Agent tích hợp tổng thể (`dual_memory_agent.py`):** Ghép nối 3 module vào một Agent thống nhất, tích hợp giao diện hội thoại đa lượt và hỗ trợ chuyển đổi giữa 6 cấu hình đối chứng (Ablation).
2. **Benchmark & Dữ liệu:**
   - Tải và tiền xử lý tập con chuẩn **LoCoMo** (1,444 câu hỏi factual kèm gold chunks).
   - Tải tập 30 câu hỏi từ chối (**Abstention**) của **LongMemEval** để đo độ chính xác ra quyết định SKIP của Gating.
3. **Quét tham số hiệu chuẩn trên tập Dev LoCoMo (ĐÃ THỰC HIỆN NGÀY 16/10/2026):**
   - Đã xây dựng script [calibrate_thresholds.py](file:///c:/ncTLCN/calibrate_thresholds.py) và chạy trên tập Dev LoCoMo chính thức (182 câu, Conv-0 & Conv-1) cùng đánh giá kiểm chứng ngoài mẫu (453 câu, Conv-2 đến Conv-5).
   - **BỘ THAM SỐ LÀM VIỆC TẠM THỜI (PRELIMINARY WORKING FREEZE - Ngày chốt: 16/10/2026):**
     - File cấu hình gốc: [data/frozen_parameters.json](file:///c:/ncTLCN/data/frozen_parameters.json).
     - $\tau_{low} = 0.44$
     - $\tau_{high} = 0.48$
     - $\delta_{margin} = 0.02$
     - $\lambda = 0.05$ (Hệ số suy giảm Semantic Gists)
     - $\text{prune\_threshold} = 0.15$ (Ngưỡng cắt tỉa ký ức mờ nhạt)
     - $k_{probe} = 5$
     - Biến thể: `V2_MACRO_ROUTING`
     - **Lý do lựa chọn bộ F2 thay Phương án A:** Bộ F2 *strictly dominates* (vượt trội hoàn toàn) Phương án A ở mọi chỉ số đo được:
       - Recall(RETRIEVE) tổng thể đạt **96.69%** (so với 93.07% ở Phương án A): Cat 1 (Single-hop) đạt 91.23%, Cat 2 (Temporal) đạt 98.52%, Cat 4 (Multi-hop) đạt 98.04%.
       - Traffic Tầng 2 giảm mạnh xuống **11.70%** (so với 15.23% ở Phương án A), thỏa mãn hoàn toàn ràng buộc ngân sách cứng $\le 15\%$.
       - Category 3 (Open-domain) giữ nguyên **36.84%** (7/19 câu ngoài mẫu) và **50.00%** (4/8 câu Dev), không thay đổi và không bị xấu đi.
       - $F_1$-score tổng quát đạt **0.8515**.
     - **GHI CHÚ BẮT BUỘC VỀ TÍNH CHẤT ĐÓNG BĂNG TẠM THỜI:**
       > [!IMPORTANT]
       > **Đây là bộ tham số LÀM VIỆC cho giai đoạn phát triển (ghép `dual_memory_agent.py`, thử nghiệm Jev). Bộ tham số CUỐI CÙNG cho báo cáo TLCN sẽ được tái hiệu chuẩn khi chạy benchmark chính thức 1,444 câu LoCoMo + LongMemEval ở Tuần 6-7, với cỡ mẫu Category 3 đủ lớn ($N \ge 8$ hiện tại là không đủ tin cậy thống kê).**
     - **GHI CHÚ VỀ BẢN CHẤT CẤU TRÚC CỦA C2 VÀ C3:**
       > [!NOTE]
       > **C2 (Always-Retrieve Top-K) và C3 (SmartSearch Score-Cutoff) không có khả năng SKIP theo thiết kế gốc của bài báo tương ứng; $\text{Recall}(\text{Cat 3})=0\%$ phản ánh đúng bản chất kiến trúc ("luôn truy xuất rồi mới cắt tỉa"), không phải hạn chế của quá trình hiệu chuẩn.**
     - **QUY ƯỚC CHUẨN HÓA TÊN GỌI METRIC TOKEN:**
       * `context_tokens`: Lượng token ngữ cảnh ký ức được đưa vào prompt tạo sinh (~245 - 750 tokens/lượt tùy cấu hình).
       * `gating_tokens`: Lượng token phát sinh do bản thân cơ chế Gating Trọng tài Tầng 2 (~43 - 56 tokens/lượt trung bình toàn tập, hoặc ~170 tokens/lượt trên các ca thực sự kích hoạt Tầng 2).

4. **Sắp xếp lại cấu trúc thư mục dự án:**
   - Thư mục gốc hiện có hơn 66 tệp nằm phẳng gây khó khăn trong việc quản lý và sao lưu. Cần chuyển đổi có tổ chức sang các thư mục chuyên biệt (`docs/`, `src/`, `tests/`, `tools/`, `data/`).

---

## 6. GIỚI HẠN KIẾN TRÚC ĐÃ PHÁT HIỆN QUA THỰC NGHIỆM (PHIÊN 8 - 16/10/2026)

Qua quá trình thực nghiệm định lượng chi tiết trên benchmark LoCoMo (Việc E & F, Phiên 8 ngày 16/10/2026), nghiên cứu đã phát hiện các giới hạn kiến trúc tự nhiên có tính quy luật của cơ chế Retrieval Gating:

1. **Retrieval Gating không và không thể xử lý câu hỏi tiền đề sai (False-Premise / Adversarial Questions - Category 5):**
   - Về mặt cú pháp và ngữ nghĩa, các câu hỏi bẫy (ví dụ: *"Who inspired John to start volunteering?"* hay *"What flavor of cake did Nate make on 25 February, 2022?"*) mang hình thức giống hệt một câu hỏi ký ức cá nhân (chứa tên nhân vật, thời gian, sự kiện đời thường).
   - Cả bộ lọc Cosine Tầng 1 lẫn LLM Trọng tài Tầng 2 (với prompt TA-ARE) đều không đọc toàn bộ 600 turns hội thoại quá khứ trước khi ra quyết định (vì nếu đọc hết thì vi phạm nguyên lý Cascade rẻ trước đắt sau). Do đó, LLM Trọng tài Tầng 2 bị đánh lừa gần như 100% và luôn phán quyết `YES` (cần truy xuất ký ức).
   - Về bản chất nhận thức (Cognitive Plausibility): Ngay cả con người cũng buộc phải tra cứu lại nhật ký/tin nhắn thì mới có bằng chứng để khẳng định một câu hỏi có tiền đề sai. Do đó, việc Gating quyết định `RETRIEVE` trên nhóm câu hỏi này là hành vi hoàn toàn hợp lý: Agent bắt buộc phải lấy dữ liệu ra thì mới có bằng chứng để bác bỏ câu hỏi bẫy.
2. **Phân định ranh giới trách nhiệm kiến trúc:**
   - Trách nhiệm nhận diện và từ chối trả lời (Abstention) đối với câu hỏi tiền đề sai thuộc về **bước Abstention ở tầng LLM Generator (Tạo sinh câu trả lời sau truy xuất)**: khi LLM đọc các đoạn trích xuất đối chiếu và thấy không có bằng chứng thì từ chối trả lời.
   - Cơ chế này hoàn toàn **nằm ngoài phạm vi của đề tài TLCN** theo đúng Mục 1 của [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md) ("Trọng tâm duy nhất của TLCN là Retrieval Gating Module").
   - **Ghi chú tính khách quan học thuật:** Đây là **phát hiện thực nghiệm đo đạc được từ dữ liệu thật** (Việc E & F, Phiên 8), không phải giả định đặt tay ban đầu. Phát hiện này cung cấp cơ sở khoa học để tách riêng nhóm Category 3 (Open-domain - quyết định được bằng Gating) và Category 5 (Adversarial - không thể quyết định bằng Pre-Retrieval Gating) trong quá trình đánh giá hiệu năng hệ thống.
3. **Giới hạn cỡ mẫu Category 3 (Open-domain) trong tập Dev/Test sơ bộ:**
   - Category 3 (Open-domain) trong Dev/Test hiện có cỡ mẫu quá nhỏ ($N=8$ câu trên Dev, $N=19$ câu trên tập ngoài mẫu) để hiệu chuẩn đáng tin cậy; cải thiện quan sát được ở F2 chủ yếu đến từ Recall(RETRIEVE), không phải từ Recall(Category 3) như kỳ vọng ban đầu của hàm mục tiêu.
   - Do đó, việc đóng băng F2 mang tính chất làm việc tạm thời. Khi chạy benchmark chính thức ở Tuần 6-7 trên 1,444 câu LoCoMo đầy đủ, số lượng câu Category 3 phải được lấy tương xứng tỷ lệ gốc của LoCoMo (đảm bảo đủ $N$ cho cả 5 category) để tiến hành tái hiệu chuẩn chính thức cho báo cáo tốt nghiệp.

---

## 7. KẾT QUẢ THỰC NGHIỆM GIAI ĐOẠN A (4,200 LƯỢT CHẠY) VÀ PHÂN TÍCH ĐÁNH ĐỔI (PHIÊN 11 - 16/10/2026)

### 7.1. Bảng kết quả chuẩn hóa 7 cấu hình $\times$ 3 draws ($\mu \pm \sigma$)
Chạy trên 4 cuộc hội thoại Test chuẩn hóa của LoCoMo (`conv-47` đến `conv-50`, 2,447 turn traces, 829 câu hỏi nguồn). Mỗi draw rút ngẫu nhiên phân tầng $N=200$ câu (Cat 1: 30, Cat 2: 40, Cat 3: 40, Cat 4: 50, Cat 5: 40).

| Cấu hình | Recall Cat 1 | Recall Cat 2 | Recall Cat 3 | Recall Cat 4 | Recall Cat 5 | Recall(RET) | $F_1$-Score | Traffic T2 (%) | Latency (ms) | `gating_tokens` | `context_tokens` | Token-Weighted Efficiency |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **C1: Recency-Truncated Full-Context** | 100.0% ± 0.0% | 100.0% ± 0.0% | 0.0% ± 0.0% | 100.0% ± 0.0% | 0.0% ± 0.0% | 100.0% ± 0.0% | 0.7500 ± 0.0000 | 0.0% ± 0.0% | 0.5 ± 0.0 | 0.0 ± 0.0 | 3,500.0 ± 0.0 | 1.71 |
| **C2: Always Top-5** | 100.0% ± 0.0% | 100.0% ± 0.0% | 0.0% ± 0.0% | 100.0% ± 0.0% | 0.0% ± 0.0% | 100.0% ± 0.0% | 0.7500 ± 0.0000 | 0.0% ± 0.0% | 7.1 ± 0.5 | 0.0 ± 0.0 | 165.3 ± 0.5 | 36.30 |
| **C3: Score-Cutoff** | 100.0% ± 0.0% | 100.0% ± 0.0% | 0.0% ± 0.0% | 100.0% ± 0.0% | 0.0% ± 0.0% | 100.0% ± 0.0% | 0.7500 ± 0.0000 | 0.0% ± 0.0% | 7.3 ± 0.5 | 0.0 ± 0.0 | 125.1 ± 0.5 | 47.96 |
| **C4: Single-Threshold** | 91.1% ± 6.9% | 75.0% ± 2.5% | 34.2% ± 1.4% | 82.0% ± 3.5% | 23.3% ± 3.8% | 81.9% ± 2.7% | 0.7142 ± 0.0147 | 0.0% ± 0.0% | 7.1 ± 0.5 | 0.0 ± 0.0 | 127.4 ± 1.9 | 47.62 |
| **C5: Proposed V1** | 96.7% ± 5.8% | 86.7% ± 5.2% | 36.7% ± 1.4% | 94.7% ± 1.2% | 10.0% ± 2.5% | 92.5% ± 2.5% | 0.7593 ± 0.0115 | 12.3% ± 0.3% | 21.9 ± 0.2 | 21.1 ± 0.5 | 48.5 ± 3.1 | 133.67 |
| **C6: Proposed V2** | 96.7% ± 5.8% | 86.7% ± 5.2% | 36.7% ± 1.4% | 94.7% ± 1.2% | 10.0% ± 2.5% | 92.5% ± 2.5% | **0.7593 ± 0.0115** | **12.3% ± 0.3%** | **21.9 ± 0.2** | **21.1 ± 0.5** | **48.5 ± 3.1** | **133.67** |
| **C7: Proposed Jev** | 96.7% ± 5.8% | 86.7% ± 5.2% | 36.7% ± 1.4% | 94.7% ± 1.2% | 10.0% ± 2.5% | 92.5% ± 2.5% | 0.7593 ± 0.0115 | 12.3% ± 0.3% | 17.6 ± 0.3 | 20.7 ± 0.5 | 48.5 ± 3.1 | 133.67 |

### 7.2. Phân tích hiện tượng giả lặp (Pseudo-Replication) và Bảng Paired t-test điều chỉnh
* **Độ chồng lấp Jaccard index giữa 3 draws:**
  * Cat 1 (Single-hop): Trùng 13.3% – 30.0% (Jaccard = 0.0714 – 0.1765).
  * Cat 2 (Temporal): Trùng 27.5% – 32.5% (Jaccard = 0.1594 – 0.1940).
  * Cat 3 (Open-domain): **Trùng 92.5% – 95.0% (Jaccard = 0.8605 – 0.9048)**. Đây là nguồn gây pseudo-replication chủ yếu do pool nguồn hẹp (43 câu).
  * Cat 4 (Multi-hop): Trùng 16.0% (Jaccard = 0.0870).
  * Cat 5 (Adversarial): Trùng 22.5% – 30.0% (Jaccard = 0.1268 – 0.1765).
* **Bảng kết quả Paired t-test (Trình bày đầy đủ cả draw riêng lẻ và tập gộp loại Cat 3):**

| Phép so sánh | $p$-value cũ ($N=600$) | $p$-value Draw 42 ($N=200$) | $p$-value Draw 100 ($N=200$) | $p$-value Draw 2026 ($N=200$) | $p$-value Loại Cat 3 ($N=480$) | Nhận xét tính ổn định |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **C6 vs C4 (Single-Threshold)** | $8.92 \times 10^{-4}$ | 0.1085 | **0.0113** *($p<0.05$)* | 0.1085 | **$2.67 \times 10^{-3}$** *($p<0.01$)* | **C6 vượt trội C4 có ý nghĩa thống kê bền vững ($p=0.00267 < 0.01$)** khi loại bỏ Cat 3. |
| **C6 vs C2 (Always Top-5)** | $1.41 \times 10^{-3}$ | **0.0139** *($p<0.05$)* | 0.0586 *(sát ngưỡng)* | 0.2095 | **0.0162** *($p<0.05$)* | Có ý nghĩa thống kê trên tập gộp sạch, nhưng biến thiên giữa các draw đơn lẻ. |
| **C6 vs C3 (Score-Cutoff)** | $1.41 \times 10^{-3}$ | **0.0139** *($p<0.05$)* | 0.0586 *(sát ngưỡng)* | 0.2095 | **0.0162** *($p<0.05$)* | Tương tự C2. |

> [!WARNING]
> **Ghi chú học thuật về tính bất ổn định của cỡ mẫu nhỏ:**
> Kết quả có ý nghĩa thống kê khi gộp 3 draws ($N=480$, loại Cat 3), nhưng không nhất quán khi xét từng draw riêng lẻ (chỉ 1/3 draw đạt $p < 0.05$) — cho thấy cỡ mẫu $N=200$/draw còn khiêm tốn so với biến thiên tự nhiên của benchmark. Kết quả benchmark chính thức Tuần 6-7 với $N$ lớn hơn (tối thiểu 1,444 câu LoCoMo) sẽ cho kết luận đáng tin cậy hơn.

### 7.3. Trình bày trung thực kết quả đánh đổi: Accuracy thô vs Hiệu quả tài nguyên
> [!IMPORTANT]
> **Nhận định đánh đổi hai chiều (Trade-off Analysis):**
> * Trên tập $N=480$ (loại bỏ Category 3), các baseline Always-Retrieve C2 và C3 đạt accuracy thô cao hơn C6 (**75.0% vs 71.9%**, $p = 0.0162$) vì accuracy thô thưởng cho chiến lược 'luôn làm theo nhóm đa số' (luôn luôn truy xuất).
> * Tuy nhiên, C6 đạt được mức độ bao phủ ký ức rất cao (Recall RET đạt 92.5%) với chi phí token **thấp hơn 70.6% so với C2** (48.5 vs 165.3 `context_tokens`) và tăng Recall(Cat 5) từ 0% lên 10%.
> * Xét theo chỉ số hiệu quả kết hợp **Token-Weighted Efficiency** ($\text{Accuracy} / (\text{context\_tokens}/100)$):
>   * Trên $N=600$: C6 đạt **133.67**, cao gấp **3.68 lần** C2 (36.30) và gấp **2.79 lần** C3 (47.96).
>   * Trên $N=480$: C6 đạt **148.21**, cao gấp **3.27 lần** C2 (45.37) và gấp **2.47 lần** C3 (59.95).
> * Báo cáo không tuyên bố "C6 vượt trội C2/C3 đơn thuần" mà khẳng định: **C6 chấp nhận đánh đổi một tỷ lệ accuracy thô rất nhỏ (-3.1%) để cắt giảm hơn 70% áp lực ngữ cảnh lên LLM và loại bỏ truy xuất thừa trên open-domain.**

### 7.4. Phân tích nguyên nhân C5 = C6 và Bằng chứng thực nghiệm đối chứng
* **Nguyên nhân C5 = C6 trên LoCoMo:** Có 66/600 lượt rơi vào vùng $s_1 \le 0.44$, nhưng $0/66$ câu này chứa từ khóa vĩ mô (do LoCoMo là benchmark câu hỏi vi mô). Vì vậy cả C5 và C6 đều ra quyết định SKIP trên 66 câu này.
* **Thực nghiệm đối chứng có kiểm soát (Controlled Empirical Probe):** Khi kiểm tra trên các câu hỏi tổng kết vĩ mô có điểm thấp ($s_1 \le 0.44$), C5 (Strict SKIP) mắc lỗi False Negative nghiêm trọng (SKIP hoàn toàn, Target=NONE), trong khi C6 (Macro Routing) đã kích hoạt thành công bộ định tuyến và chuyển hướng sang Semantic Store (Target=SEMANTIC). Đã bổ sung phát hiện này vào Dòng 20 [BANG_TRUY_VET_CO_SO.md](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md).

### 7.5. Chuyển đổi mô hình LLM từ Gemini 2.x sang Gemini 3.x (gemini-3.5-flash-lite)
* **Thời điểm thực hiện:** Ngày 16/10/2026.
* **Lý do thay đổi:** Google AI Studio đã chính thức deprecate toàn bộ dòng Gemini 2.x (`gemini-2.5-flash`, `gemini-2.0-flash`, `gemini-1.5-flash` đều trả về HTTP 404).
* **Lựa chọn mô hình mới:** Qua kiểm thử thực tế các model thế hệ 3.x trên API thật, **`gemini-3.5-flash-lite`** được chọn làm mô hình chuẩn hóa cho cả LLM Generator và LLM Judge vì độ trễ thấp, không bị quá tải (như bản 3.8) và không bị suy hao token suy nghĩ (như bản 3.5 tiêu chuẩn).
* **Tính năng an toàn bổ sung:** Đã bổ sung cơ chế Checkpoint Resume từng câu và Exponential Backoff (xử lý cả HTTP 503 High Traffic và 429 Rate Limit) vào [scratch/run_stage_b_benchmark.py](file:///c:/ncTLCN/scratch/run_stage_b_benchmark.py), đảm bảo benchmark không bao giờ bị mất tiến độ.

### 7.6. Làm rõ định nghĩa ngân sách prompt: Danh nghĩa 3,500 tokens vs Thực tế API ~4,048 tokens
* **Định nghĩa ngân sách danh nghĩa vs thực đo:**
  * **Ngân sách thiết kế danh nghĩa 3,500 tokens** (xấp xỉ qua tỷ lệ 4 ký tự/token $\implies$ trần cắt $14,000$ ký tự bởi `_truncate_to_budget()`).
  * **Ngân sách thực đo được qua `usageMetadata.promptTokenCount` của Gemini API khi chạm trần** là **~4,048 ± 80 tokens** (dao động trong khoảng 3,955 đến 4,128 tokens trên 200 câu C1).
  * **Nguyên nhân chênh lệch:** Do tokenizer BPE thực tế của Gemini 3.5 có mật độ nén cao hơn giả định xấp xỉ ban đầu (~3.45 ký tự/token thực tế so với 4 ký tự/token giả định trên dữ liệu hội thoại có cấu trúc mốc thời gian ISO, nhãn speaker, dấu ngoặc vuông và ngắt dòng) kết hợp với các token của System Instruction (~45 tokens) và Prompt Template & Question (~50 tokens).
* **Phạm vi tác động của sai số đối với các cấu hình:**
  * **Cấu hình chạm trần thường xuyên:** Chỉ duy nhất **C1 (Recency-Truncated Full-Context)** là cấu hình luôn luôn chạm trần ngân sách vì nạp toàn bộ lịch sử hội thoại (500–700 turns, ~87,000 ký tự $\rightarrow$ bị cắt xuống 14,000 ký tự $\rightarrow$ đo được ~4,048 tokens).
  * **Cấu hình không chạm trần:**
    * **C3 (Score-Cutoff):** Trích xuất tối đa 5 đoạn từ Episodic Store và lọc điểm $\implies$ tổng ký tự luôn dưới 800 ký tự ($< 6\%$ của trần 14,000 ký tự) $\implies$ **hoàn toàn không chạm trần**, không bị ảnh hưởng bởi sai số xấp xỉ.
    * **C2 (Always Top-5):** Luôn lấy 5 đoạn (~750 ký tự $\approx$ 180 tokens) $\implies$ **không chạm trần**.
    * **C4, C5, C6:** Ký ức trích xuất chỉ từ 0 đến 5 đoạn ($\le 750$ ký tự) $\implies$ **không chạm trần**.
  * **Kết luận tính công bằng:** Mọi cấu hình đều được đo lường bằng cùng một chuẩn khách quan từ `usageMetadata.promptTokenCount` của Gemini API. Số liệu trong báo cáo cuối cùng sẽ ghi nhận con số thực đo này (không dùng con số danh nghĩa 3,500 như thể đã đo được).
* **Định hướng tối ưu cho Benchmark chính thức (Tuần 6-7):**
  * Trong đợt benchmark chính thức quy mô lớn hơn ở Tuần 6-7, có thể cân nhắc hiệu chỉnh hệ số cắt xấp xỉ về 3.45 ký tự/token (trần $3,500 \times 3.45 \approx 12,075$ ký tự) để ngân sách thực đo gần sát 3,500 tokens hơn.
  * Việc này được bảo lưu cho đợt sau, tuyệt đối không thay đổi giữa chừng Giai đoạn B hiện tại nhằm đảm bảo tính nhất quán của dữ liệu C1 trước và sau đo.

### 7.7. Phân tích nguyên nhân QA Accuracy của C1 (30.0%) và bằng chứng định lượng về cơ chế Recency Truncation
* **Kết quả đo lường trọn vẹn của C1 trên Draw 42 ($N=200$ câu):**
  * **Số lượng hoàn thành:** 200 / 200 câu (Mẫu số chuẩn xác 100%, không có lượt nào bị bỏ qua).
  * **QA Accuracy (LLM Judge):** **30.0%** (60 / 200 câu đúng).
  * **Lexical Token F1:** **0.0658**.
  * **Chi phí Prompt trung bình:** **4,047.8 tokens/câu**.
* **Phân tích vị trí bằng chứng (Evidence Turn Breakdown) trên 137 câu hỏi Factual trả lời sai:**
  * Bằng chứng nằm ở **Nửa đầu hội thoại** (Session $\le 50\%$ thời gian): **75 / 137 câu (54.7%)**.
  * Bằng chứng nằm **ngoài cửa sổ ngữ cảnh cắt gọt** (80% Session đầu bị hàm `joined[-max_chars:]` cắt bỏ): **124 / 137 câu (90.5%)**.
  * Bằng chứng nằm **trong cửa sổ ngữ cảnh giữ lại** (20% Session cuối): **13 / 137 câu (9.5%)**.
### 7.8. Kết quả tổng hợp toàn diện Benchmark Giai đoạn B Sạch Lần 3 (1,200 / 1,200 lượt chạy)
* **Quy mô thực nghiệm**: Hoàn tất 100% (1,200 / 1,200 lượt đánh giá end-to-end trên Draw 42, $N=200$ câu/cấu hình, 4 cuộc hội thoại LoCoMo `conv-47` đến `conv-50`).
* **Bảo vệ toàn vẹn dữ liệu**: Đạt chuẩn cách ly tuyệt đối với cờ `eval_mode=True` (số lượng traces trong Chroma [benchmark_test_store](file:///c:/ncTLCN/data/benchmark_test_store) được bảo toàn cố định chính xác 2,447 traces trước, trong và sau toàn bộ 1,200 lượt chạy, Delta = 0).
* **Chuẩn hóa ngôn ngữ 100%**: Đã loại bỏ hoàn toàn biến nhiễu lẫn lộn ngôn ngữ (Confounder) bằng cách chuẩn hóa header `### RETRIEVED MEMORY SEGMENTS:` và chỉ thị ép tiếng Anh cố định trong `dual_memory_agent.py`. Tỷ lệ lẫn tiếng Việt trên toàn bộ 1,200 bản ghi đạt **0.0% trên cả 6 cấu hình**.
* **Mô hình chuẩn hóa**: LLM Generator và LLM Judge đều sử dụng `gemini-3.5-flash-lite` (nhiệt độ $T=0.0$, Max tokens = 512 cho Generator, Max tokens = 30 cho Judge nhị phân).

| Cấu hình | QA Accuracy (%) | Lexical Token F1 | Prompt Tokens (API) | Gating Tokens (T2) | Total Tokens | Latency Gen (ms) | Token Efficiency Ratio |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **C1: Recency-Truncated Full-Context** | **30.50%** (61/200) | 0.0899 | 3,844.9 ± 49.2 | 0.0 | 3,844.9 | 2,470.3 | 0.79 |
| **C2: Always-Retrieve Top-5** | **37.00%** (74/200) | **0.1454** | 419.3 ± 45.2 | 0.0 | 419.3 | **1,510.2** | 8.82 |
| **C3: Score-Cutoff ($lpha=0.85$)** | 35.50% (71/200) | 0.1408 | 339.4 ± 104.0 | 0.0 | 339.4 | 1,628.1 | 10.46 |
| **C4: Single-Threshold ($	au=0.48$)** | 36.50% (73/200) | 0.1392 | 349.1 ± 140.7 | 0.0 | 349.1 | 1,761.0 | 10.45 |
| **C5: Proposed V1 Strict** | 29.50% (59/200) | 0.1030 | **159.5 ± 36.5** | 41.4 | **200.9** | 2,109.3 | 14.68 |
| **C6: Proposed V2 Macro** | **30.00%** (60/200) | 0.1163 | **159.5 ± 36.5** | 41.4 | **200.9** | 2,060.3 | **14.93** |

> [!IMPORTANT]
> **Điểm nhấn cốt lõi từ Bảng tổng hợp Stage B Sạch (100% tiếng Anh, 0% Confounder):**
> 1. **Chỉ số hiệu quả sử dụng token (Token Efficiency Ratio) của C6 đạt đỉnh cao nhất (14.93):** Gấp **18.9 lần** Full-Context C1 (0.79), gấp **1.69 lần** Always-Retrieve C2 (8.82), và gấp **1.43 lần** Score-Cutoff C3 (10.46).
> 2. **C6 cắt giảm 94.77% lượng token so với C1 (200.9 vs 3,844.9 tokens)** mà vẫn duy trì Accuracy tương đương về mặt thống kê (**30.00% vs 30.50%**, kiểm định McNemar xác nhận $p = 1.000$, $\chi^2 = 0.000$).
> 3. **Lexical F1 tăng vọt trên toàn bộ các cấu hình Retrieval:** Khi toàn bộ câu trả lời được sinh bằng tiếng Anh thuần túy, Lexical Token F1 của C2, C3, C4 tăng từ ~0.05 lên **0.1454, 0.1408, 0.1392** (gấp 2.5 lần so với khi bị lẫn tiếng Việt), chứng minh các thực thể và từ khóa tiếng Anh đã khớp chính xác với Ground Truth.
> 4. **Đánh đổi khoa học trung thực:** C6 tiết kiệm 52.1% token so với C2 (200.9 vs 419.3 tokens), nhưng đánh đổi một biên độ Accuracy (-7.0% so với C2, $p = 0.0216 < 0.05$) chủ yếu ở các câu hỏi Multi-hop phức tạp cần nạp đủ 5 chunks.

---

### 7.9. Bảng chi tiết QA Accuracy và Token F1 theo 5 Categories câu hỏi LoCoMo

| Cấu hình | Cat 1: Single-hop ($N=30$) | Cat 2: Temporal ($N=40$) | Cat 3: Open-domain ($N=40$) | Cat 4: Multi-hop ($N=50$) | Cat 5: Adversarial ($N=40$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **C1: Full-Context** | 13.3% (4/30) [F1: 0.07] | 5.0% (2/40) [F1: 0.01] | **25.0%** (10/40) [F1: 0.08] | 14.0% (7/50) [F1: 0.06] | 95.0% (38/40) [F1: 0.24] |
| **C2: Always Top-5** | 10.0% (3/30) [F1: 0.10] | **27.5%** (11/40) [F1: 0.13] | 20.0% (8/40) [F1: 0.07] | **28.0%** (14/50) [F1: 0.15] | 95.0% (38/40) [F1: 0.26] |
| **C3: Score-Cutoff** | 13.3% (4/30) [F1: 0.09] | 25.0% (10/40) [F1: 0.11] | 15.0% (6/40) [F1: 0.07] | 24.0% (12/50) [F1: 0.15] | 97.5% (39/40) [F1: 0.26] |
| **C4: Single-Threshold** | **20.0%** (6/30) [F1: 0.09] | 22.5% (9/40) [F1: 0.10] | 17.5% (7/40) [F1: 0.06] | 24.0% (12/50) [F1: 0.14] | 97.5% (39/40) [F1: 0.29] |
| **C5: Proposed V1** | 0.0% (0/30) [F1: 0.06] | 15.0% (6/40) [F1: 0.04] | 12.5% (5/40) [F1: 0.05] | 16.0% (8/50) [F1: 0.08] | **100.0%** (40/40) [F1: 0.28] |
| **C6: Proposed V2** | 3.3% (1/30) [F1: 0.06] | 15.0% (6/40) [F1: 0.05] | 7.5% (3/40) [F1: 0.06] | 20.0% (10/50) [F1: 0.08] | **100.0%** (40/40) [F1: 0.32] |

---

### 7.10. Phân tích kết quả Category 5 (Adversarial) và Kiểm định McNemar

#### 1. Phân tích Category 5 (Adversarial / False Premise Questions, N=40):
* **Quan sát thực nghiệm:** C5 và C6 đạt **100.0%** (40/40 câu) trên Category 5, nhỉnh hơn C3, C4 (**97.5%**, 39/40) và C1, C2 (**95.0%**, 38/40).
* **Đánh giá mức độ bằng chứng và Kiểm định McNemar riêng cho Category 5:**
  * Chênh lệch 2.5% đến 5.0% giữa các cấu hình ở Category 5 thực chất chỉ tương đương **từ 1 đến 2 câu hỏi** trên cỡ mẫu $N=40$ câu.
  * Mức dao động này hoàn toàn nằm trong biên độ phương sai không tất định (*non-determinism*) của mô hình API ở `temperature=0.0` ($\pm 3.5\% - 4.0\%$) như đã ghi nhận tại Mục 7.12.
  * **Kiểm định thống kê McNemar (kèm Exact Binomial Test) riêng cho Category 5 ($N=40$ cặp câu):**
    * **C6 vs C1:** $b=2, c=0, \chi^2 = 0.5000, p = 0.5000$ $\implies$ **KHÔNG có ý nghĩa thống kê ($p \ge 0.05$)**.
    * **C6 vs C4:** $b=1, c=0, \chi^2 = 0.0000, p = 1.0000$ $\implies$ **KHÔNG có ý nghĩa thống kê ($p \ge 0.05$)**.
    * **C6 vs C2:** $b=2, c=0, \chi^2 = 0.5000, p = 0.5000$ $\implies$ **KHÔNG có ý nghĩa thống kê ($p \ge 0.05$)**.
    * **C6 vs C3:** $b=1, c=0, \chi^2 = 0.0000, p = 1.0000$ $\implies$ **KHÔNG có ý nghĩa thống kê ($p \ge 0.05$)**.
    * **C6 vs C5:** $b=0, c=0, \chi^2 = 0.0000, p = 1.0000$.
  * **Kết luận học thuật:** Vì $p \ge 0.05$ trên mọi cặp so sánh, hiện tại **CHƯA đủ cơ sở khoa học để khẳng định đây là bằng chứng quyết định cho hiệu quả kháng hallucination của Adaptive-k hay Gating**. Cần mở rộng quy mô mẫu và thực hiện chạy lặp $K \ge 3$ ở đợt benchmark chính thức Tuần 6-7 mới có thể đưa ra kết luận chắc chắn.

#### 2. Kiểm định ý nghĩa thống kê McNemar (Paired Nominal Test, $N=200$ cặp câu):

| Cặp kiểm định so sánh | A đúng, B sai ($b$) | B đúng, A sai ($c$) | Giá trị $\chi^2$ | $p$-value | Kết luận ý nghĩa thống kê |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **C6 vs C2 (Always Top-5)** | 9 | 23 | 5.2812 | **0.0216** | **C2 cao hơn C6 có ý nghĩa thống kê ($p < 0.05$); C6 tiết kiệm 52.1% token.** |
| **C6 vs C3 (Score-Cutoff)** | 8 | 19 | 3.7037 | 0.0543 | Khác biệt sát ngưỡng nhưng chưa đạt $p < 0.05$; C6 tiết kiệm 40.8% token. |
| **C6 vs C1 (Full-Context)** | 16 | 17 | 0.0000 | **1.0000** | **Accuracy hoàn toàn tương đương ($p = 1.000$); C6 cắt giảm 94.77% token.** |
| **C6 vs C4 (Single-Threshold)** | 7 | 20 | 5.3333 | **0.0209** | C4 cao hơn C6 có ý nghĩa ($p < 0.05$); C6 tiết kiệm 42.5% token. |
| **C6 vs C5 (Proposed V1)** | 5 | 4 | 0.0000 | 1.0000 | Tương đương thống kê ($p = 1.000$). |
| **C4 vs C2 (Always Top-5)** | 7 | 8 | 0.0000 | 1.0000 | Tương đương thống kê ($p = 1.000$). |
| **C5 vs C2 (Always Top-5)** | 6 | 21 | 7.2593 | **0.0071** | **C2 cao hơn C5 có ý nghĩa thống kê ($p < 0.01$).** |

---

### 7.11. Cập nhật Bảng Truy vết Cơ sở Thiết kế (Traceability Table) cho Giai đoạn B
Theo đúng Quy tắc Nghiên cứu (Mục 3 [GEMINI.md](file:///c:/ncTLCN/GEMINI.md)), các số liệu thực nghiệm và quyết định thiết kế Giai đoạn B được đối chiếu tương ứng vào Dòng 21 của [BANG_TRUY_VET_CO_SO.md](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md):
* Toàn bộ mã nguồn chạy benchmark: [scratch/run_stage_b_benchmark.py](file:///c:/ncTLCN/scratch/run_stage_b_benchmark.py).
* Toàn bộ file log thô 1,200 records sạch 100%: [data/benchmark_stage_b_runs.jsonl](file:///c:/ncTLCN/data/benchmark_stage_b_runs.jsonl).
* Script phân tích định lượng và kiểm định thống kê: [scratch/analyze_clean_stage_b_full.py](file:///c:/ncTLCN/scratch/analyze_clean_stage_b_full.py).

---

### 7.12. Loại bỏ hoàn toàn Confounding Bias về Ngôn ngữ và Kiểm soát Non-Determinism
1. **Triệt tiêu hoàn toàn biến gây nhiễu ngôn ngữ:**  
   Sau khi chuẩn hóa header `### RETRIEVED MEMORY SEGMENTS:` và áp dụng chỉ thị `"Always respond strictly in English."` trong [dual_memory_agent.py](file:///c:/ncTLCN/dual_memory_agent.py), quét 100% 1,200 bản ghi xác nhận: **0.0% lẫn tiếng Việt trên toàn bộ 6 cấu hình**. Toàn bộ kết quả so sánh giữa C1-C6 hiện tại là hoàn toàn công bằng và thuần nhất về ngôn ngữ.
2. **Hiện tượng non-determinism ở temperature=0.0:**  
   `[(a) ĐÃ KIỂM CHỨNG TỪ THỰC NGHIỆM]` Đã thu được bằng chứng thực nghiệm trực tiếp đầu tiên từ 2 ca đảo chiều phán quyết giữa C5 và C6 trên cùng prompt TA-ARE byte-for-byte ở `temperature=0.0`:
   - Ca 1 (`conv-41_qa_0014_cat3` — *"Would John be considered a patriotic person?"*): C5 phán `[YES]`, C6 phán `[NO]`. Thử nghiệm độc lập 5 lần gọi liên tiếp cùng 1 prompt tĩnh ra 3 lần `[NO]` và 2 lần `[YES]`.
   - Ca 2 (`conv-47_qa_0080_cat4` — *"Why did James embody the appearance of the game character from the woman he saw during a walk?"*): C5 phán `[NO]`, C6 phán `[YES]`. Thử nghiệm độc lập 5 lần ra 4 lần `[NO]` và 1 lần `NO`.
   Hiện tượng xuất phát từ tính toán dấu phẩy động không kết hợp (floating-point non-associativity) khi xử lý song song trên phần cứng GPU và cơ chế phân phối tải / batching nội bộ của hạ tầng cloud Gemini API. Mức độ dao động được ghi nhận cục bộ là 2/210 câu Tầng 2 ($0.95\%$).

---

### 7.13. Kết quả Thẩm định Thủ công (Human Verification) 20 Câu Mẫu (Việc Q) trên Dữ liệu Sạch Lần 3
Tuân thủ Mục 7 Quy tắc Nghiên cứu ([GEMINI.md](file:///c:/ncTLCN/GEMINI.md)), 20 câu mẫu phân tầng mới được rút tại [data/stage_b_human_verification_sample.json](file:///c:/ncTLCN/data/stage_b_human_verification_sample.json):
* **Tỷ lệ đồng thuận Human - Judge:** Đạt **20 / 20 câu (100.0% Agreement)**!
* **Tỷ lệ lẫn lộn ngôn ngữ:** **0 / 20 câu (0.0%)**.
* **Hiệu quả khắc phục sai lệch của Judge:** Cả 2 ca lỗi của LLM Judge ở đợt chạy trước (Mẫu 1 và Mẫu 15, khi Judge bị đánh lừa bởi câu từ chối tiếng Việt) đã **biến mất hoàn toàn**. Khi câu trả lời ở dạng tiếng Anh thuần túy, LLM Judge (`gemini-3.5-flash-lite`) đã đánh giá chính xác 100% so với thẩm định của con người.

---

### 7.14. Đánh giá tính khả thi và Tiền kiểm định chuyển đổi mô hình sang gemma2:9b (Ollama Local) cho Giai đoạn C

Tuân thủ Mục 1 và Mục 3 Quy tắc Nghiên cứu ([GEMINI.md](file:///c:/ncTLCN/GEMINI.md)), trước khi quyết định phương án chạy Giai đoạn C trong điều kiện cạn kiệt quota Free Tier Gemini API, toàn bộ các phép đo kiểm định môi trường phần cứng và độ chính xác đã được thực hiện và đối chiếu vào Dòng 24 [BANG_TRUY_VET_CO_SO.md](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md):

1. **Phân loại bản chất quyết định:** 
   * Đây là **QUYẾT ĐỊNH HEURISTIC TẠM THỜI DO RÀNG BUỘC CHI PHÍ** (Cost-Constrained Temporary Heuristic) nhằm vượt qua giới hạn cạn kiệt quota API Free Tier của Gemini mà không làm phát sinh chi phí thương mại vượt ngân sách cá nhân.
   * Đây **KHÔNG PHẢI** là một kết luận khoa học về việc mô hình nào tốt hơn.

2. **Kết quả đo kiểm định tốc độ và độ bền phần cứng (Endurance Test 20 phút):**
   * **Tốc độ suy luận (Throughput):** `gemma2:9b` trên GPU Laptop RTX 4060 đạt tốc độ sinh $30.2 - 30.6\text{ t/s}$, prefill $0.25 - 0.28\text{s}$ cho prompt dài ~4.000 tokens (C1 Full-Context).
   * **Độ bền nhiệt và ổn định (357 lượt gọi liên tục trong 20 phút):** Nhiệt độ GPU duy trì ở mức an toàn $42 - 50^\circ\text{C}$ (đỉnh cực đại $62.0^\circ\text{C}$, cách xa ngưỡng bảo vệ $85-87^\circ\text{C}$). Xung nhịp SM duy trì boost $2.290 - 2.745\text{ MHz}$. Mức biến thiên tốc độ qua 4 cửa sổ 5 phút tối đa chỉ $-1.16\%$ (nằm an toàn dưới ngưỡng cảnh báo nguy hiểm $20\%$), xác nhận **không có hiện tượng thermal throttling**.
   * **Phân tích hiện tượng sụt giảm số lượt ở W2:** Đã xác minh bằng log thô nguyên nhân là do tranh chấp hàng đợi API trên Ollama khi chạy đồng thời với 10 câu pilot test, không phải lỗi phần cứng hay nghẽn I/O hệ thống. Ở điều kiện tuần tự đơn tiến trình (W1, W3, W4), phân bố thời gian siêu phẳng với $\text{Std} = 0.035 - 0.047\text{s}$ và 0 lượt dị biệt.

3. **Thử nghiệm Pilot Accuracy ($N=10$ câu phân tầng từ LoCoMo Draw 42):**
   * **Số liệu thực nghiệm:** `gemma2:9b` đạt độ đồng thuận 100% (10/10 lượt phán đoán) so với `gemini-3.5-flash-lite` trên cùng ngữ cảnh cấu hình C1 (cùng đúng 7/10 câu và cùng sai 3/10 câu).
   * **Làm rõ bản chất cơ học (Bắt buộc trích dẫn):** Độ đồng thuận 100% này là **hệ quả tất yếu mang tính cơ học** của việc cả 2 mô hình cùng nhận chung một khối context đã bị cắt gọt y hệt nhau bởi hàm `_truncate_to_budget(..., max_tokens=3500)` (trần 14.000 ký tự). Con số này **KHÔNG PHẢI** là bằng chứng chứng minh hai mô hình có năng lực suy luận ngang bằng nhau; độ đồng thuận chỉ có ý nghĩa đo năng lực khi hai mô hình nhận cùng context đầy đủ không bị mất mát thông tin.
   * **Giới hạn thống kê:** Cỡ mẫu $N=10$ có khoảng tin cậy 95% Wilson rộng $[34.8\%, 93.3\%]$, không đủ sức mạnh thống kê để khẳng định tương đương năng lực.

4. **Thực đo VRAM khi mô hình nạp đầy đủ & Bộ tham số vận hành chuẩn hóa (Mục 6 QUY_TAC):**
   * **Thực đo lúc model nạp đầy đủ:** Khi nạp `gemma2:9b` với `num_ctx=8192`, VRAM thực tế bị chiếm dụng là **7.732 – 7.818 MiB** (trên tổng 8.188 MiB), headroom an toàn chỉ còn **~370 – 456 MiB (~4.5% – 5.5%)**. Đây là rủi ro OOM thực sự, không được dùng con số lúc GPU rảnh (447 MiB) để ngộ nhận rủi ro đã hết.
   * **Bộ tham số vận hành chuẩn hóa chốt trước ca chạy (Pre-run Parameter Freeze):**
     * Cấu hình C1 (Full-Context, prompt ~4.099 tokens): Cố định `num_ctx = 6144` (VRAM thực đo **7.556 MiB**, headroom **632 MiB / 7.7%**, đệm trống cho generation tới **2.045 tokens**).
     * Cấu hình C2 đến C6 (Retrieval / Gating, prompt ~235 – 800 tokens): Cố định `num_ctx = 2048` (VRAM thực đo **6.479 MiB**, headroom **1.709 MiB / 20.9%**).
     * Ngân sách sinh câu trả lời: Cố định `num_predict = 512`, `temperature = 0.0`. Khảo sát 1,200 bản ghi Giai đoạn B xác nhận câu trả lời dài nhất của Gemini chỉ đạt 122 tokens (Ground Truth dài nhất 97 tokens), do đó trần 512 tokens dư thừa an toàn gấp $4\times$.
     * Kiểm chứng thực nghiệm 10 câu pilot với `num_ctx=6144` và `num_predict=512` ([data/sanity_check_6144_results.json](file:///c:/ncTLCN/data/sanity_check_6144_results.json)): Đạt **10/10 câu sinh hoàn chỉnh kết thúc bằng dấu chấm**, triệt tiêu hoàn toàn hiện tượng cắt cụt.

---

## 8. CẬP NHẬT PHA 1 XỬ LÝ 3 GÓP Ý KỸ THUẬT CỦA GVHD (23/12/2026)

1. **Khắc phục lỗi Double-Truncation & Regression Tests (41/41 PASS):**
   - Sửa [dual_memory_agent.py](file:///c:/ncTLCN/dual_memory_agent.py#L815-L832) để dùng trực tiếp `gating_res.episodes` đã cắt một lượt (Single-Pass) thay vì gọi `truncate_adaptive_k` lần 2; đồng thời bổ sung hỗ trợ `prompt_lang="vi"|"en"` cho `build_ta_are_prompt()` trong [retrieval_gating.py](file:///c:/ncTLCN/retrieval_gating.py#L298).
   - Toàn bộ bộ kiểm thử đơn vị đạt **41/41 PASS** (39 test cũ + 2 regression test mới).
2. **Kết quả C5 & C6 Single-Pass ($K_{\min}=3, N=5$) trên Cut 1 & Cut 2 (bảo toàn 100% file cũ):**
   - **Cut 1 (`N=1.782`):** `130/1.562` (`8,32%`) lượt RETRIEVE đổi `k=3→4` (`k_dist = {0: 220, 3: 1432, 4: 130}`). `C5 Single-Pass` đạt **36.98%** (Bootstrap `36.94% ± 1.63%`, `+0.39%` vs bản cũ `p=0.06543`), `C6 Single-Pass` đạt **37.04%** (Bootstrap `37.00% ± 1.60%`), Prompt Tok `301.8`, Acc/100P `12.25–12.27` (vẫn cao nhất). Đặc biệt, cả C5 và C6 Single-Pass **đạt tương đương thống kê với C4** (`p = 0.08443` và `p = 0.10363 ≥ 0.05`).
   - **Cut 2 OOD (`N=400`):** `43/303` (`14,19%`) lượt RETRIEVE đổi `k=3→4` (`k_dist = {0: 97, 3: 260, 4: 43}`). `C5/C6 Single-Pass` đạt **29.75%** (Bootstrap `29.70% ± 2.25%`), Prompt Tok `666.2`, Acc/100P `4.47` (vẫn cao nhất); tương đương C4 (`p = 0.51896`).
3. **Controlled Empirical Probe (8 truy vấn trên `conv-47`):** Đạt **8/8 PASS (100%)** ([data/phase1b_controlled_probe_results.json](file:///c:/ncTLCN/data/phase1b_controlled_probe_results.json)); 4/4 câu Macro-Intent đều được C6 định tuyến sang `SEMANTIC` (nạp đủ `2` gists, `336–343` tokens) trong khi C5 `SKIP` (`91–97` tokens).
4. **Mini-Ablation TA-ARE `VI` vs `EN` (253 lượt Tầng 2, 100% Google Direct):** Đồng thuận `95.24%` (Cut 1) và `95.35%` (Cut 2); giảm False Negatives trên Cut 1 từ `8 → 2`, giảm `27.27%` gating tokens/lượt trên Cut 2 (`472.58 → 343.72`), tác động dự kiến `+0.22%` (Cut 1) và `+0.25%` (Cut 2). Báo cáo tổng hợp chi tiết tại [scratch/phase1_revision_summary.md](file:///c:/ncTLCN/scratch/phase1_revision_summary.md).



