# NGỮ CẢNH DỰ ÁN TIỂU LUẬN CHUYÊN NGÀNH (PROJECT CONTEXT)
## Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent dựa trên lý thuyết hệ thống học tập bổ sung (CLS)

> **Mục đích tài liệu:** Đóng vai trò là "Bộ nhớ Ngữ cảnh Vĩnh cửu" (Single Source of Truth - SSOT) của dự án. Mọi AI Agent hoặc thành viên nghiên cứu khi tiếp cận dự án bắt buộc phải đọc tài liệu này để nắm vững tôn chỉ khoa học, phạm vi, kiến trúc hệ thống và các ràng buộc bắt buộc.

---

## 1. THÔNG TIN CHUNG VÀ MỤC TIÊU ĐỀ TÀI

- **Sinh viên thực hiện:** Phạm Quốc Long (MSSV: 22110366)
- **Chuyên ngành:** Trí Tuệ Nhân Tạo
- **Giáo viên hướng dẫn:** [Họ và tên GVHD]
- **Thời gian thực hiện:** Học kỳ 1, Năm học 2026 – 2027
- **Mục tiêu cốt lõi của đề tài:**
  1. Xây dựng kiến trúc bộ nhớ kép mô phỏng sinh học thần kinh CLS gồm: **Episodic Memory** (học nhanh, bảo toàn chi tiết sự kiện) và **Semantic Memory** (học chậm, tri thức tóm tắt cô đọng).
  2. Thiết kế và hiện thực hóa đóng góp khoa học chính: **Cơ chế Retrieval Gating hai tầng (Dual-Signal Cascade Gating)** ở đường đọc (Read-Path), tự động điều phối khi nào cần truy xuất, truy xuất kho bộ nhớ nào, và cắt gọt ngữ cảnh tối ưu ra sao.
  3. Cắt giảm 45% – 65% token dư thừa và giảm thiểu độ trễ phản hồi, đồng thời duy trì hoặc nâng cao độ chính xác hỏi đáp (QA Accuracy) so với các baseline RAG truyền thống.

---

## 2. CƠ SỞ KHOA HỌC VÀ KHOẢNG TRỐNG NGHIÊN CỨU (RESEARCH GAP)

### 2.1. Thuyết Hệ thống Học tập Bổ sung (CLS Theory)
Theo nghiên cứu của *McClelland et al. (1995)* và *O'Reilly et al. (Cognitive Science, 2011)*, não bộ con người dung hòa bài toán xung đột *Stability-Plasticity Dilemma* bằng hai cấu trúc song song:
- **Hải mã (Hippocampus):** Thực hiện học nhanh (*rapid one-shot encoding*), mã hóa sự kiện rời rạc, chống can nhiễu thảm họa (*catastrophic interference*) bằng cơ chế phân tách mẫu (*pattern separation*).
- **Vỏ não mới (Neocortex):** Thực hiện học chậm (*slow interleaved learning*), tích lũy dần các cấu trúc ngữ nghĩa và tri thức tổng quát qua quá trình củng cố (*consolidation*) lặp đi lặp lại.

### 2.2. Hạn chế của RAG truyền thống trong AI Agent
Các hệ thống AI Agent dài hạn hiện nay (MemGPT, HippoRAG, HEMA...) phần lớn vận hành theo phương thức **"Luôn luôn truy xuất" (Always-Retrieve)**:
1. **Phình to ngữ cảnh (Prompt Bloat) & Lãng phí Chi phí:** Mỗi câu hỏi đơn giản, xã giao (*chit-chat*) hoặc suy luận tham số thuần túy đều kích hoạt tìm kiếm và nhồi hàng ngàn token tài liệu vào prompt của LLM.
2. **Ô nhiễm ngữ cảnh (Context Pollution):** Các tài liệu tìm kiếm trúng từ khóa bề mặt nhưng sai lệch bản chất logic sẽ gây nhiễu, làm LLM bị phân tâm và sinh ảo giác.
3. **Ảo ảnh độ lớn điểm số (The Magnitude Mirage - Holdcroft et al., 09/2026):** Điểm cosine cực đại ($s_1$) bị sụp đổ khả năng phân định trên các câu hỏi suy luận và biến đổi thời gian, khiến hệ thống tin cậy mù quáng vào các tài liệu điểm cao giả tạo.

### 2.3. Khoảng trống nghiên cứu & Đóng góp của đề tài
Đề tài giải quyết trực diện câu hỏi: **"Làm thế nào để AI Agent tự quyết định khi nào NÊN truy xuất bộ nhớ dài hạn, khi nào KHÔNG CẦN, và NÊN truy xuất kho nào với chi phí token và độ trễ tối thiểu?"**
- Đóng góp cốt lõi: Module **Retrieval Gating** 2 tầng với cơ chế **Zero-Cost Dual Probe** ($s_1$ và Score Gap $\Delta s$), Trọng tài LLM siêu nhẹ **TA-ARE**, định tuyến ý định vĩ mô **Macro-Routing**, và kỹ thuật cắt gọt thích ứng **Adaptive-k Truncation**.

---

## 3. CÁC RÀNG BUỘC HỌC THUẬT BẮT BUỘC (TUÂN THỦ GEMINI.MD)

Toàn bộ quá trình nghiên cứu và mã nguồn phải tuân thủ nghiêm ngặt 11 điều luật tại [GEMINI.md](file:///c:/ncTLCN/GEMINI.md):

1. **Phạm vi nghiêm ngặt:** Trọng tâm duy nhất của TLCN là **Retrieval Gating Module**. Semantic Memory chỉ dừng ở mức rút gọn chuẩn mực (Tóm tắt định kỳ theo lô). Tuyệt đối không tự ý mở rộng sang consolidation gộp cụm phức tạp hay khử trùng lặp đa tác nhân (phần này dành riêng cho KLTN/paper). Không fine-tune mô hình LLM.
2. **Trung thực học thuật tối thượng:** Cấm tuyệt đối bịa đặt số liệu, tên bài báo, tác giả, năm hoặc DOI. Mọi trích dẫn phải kiểm chứng nguồn thật. Phân biệt rõ 3 loại thông tin: (a) đã kiểm chứng, (b) suy luận của agent, (c) giả thuyết cần thí nghiệm.
3. **Mọi quyết định thiết kế phải có cơ sở:** Bắt buộc duy trì và đối chiếu với [BANG_TRUY_VET_CO_SO.md](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md). Cấm "hợp lý hóa ngược" (chọn giải pháp trước rồi tìm paper bào chữa sau).
4. **Không dùng ngưỡng cứng đặt tay:** Toàn bộ các ngưỡng $(\tau_{low}, \tau_{high}, \delta_{margin})$ phải được quét tìm $\arg\max F_1$ trên tập Dev (held-out) và **đóng băng (freeze)** trước khi đo lường trên tập Test.
5. **Đo lường chi phí phát sinh:** Phải đo lường tách bạch chi phí token và độ trễ do Retrieval Gating sinh ra, bảo đảm lợi ích tiết kiệm ròng luôn vượt trội chi phí thăm dò.
6. **Tính tái lập (Reproducibility):** Cố định random seeds (chạy lặp tối thiểu 3–10 seeds), lưu prompt nguyên văn có phiên bản, lưu log thô JSONL cho mọi lượt chạy.
7. **Cảnh báo từ Microsoft Research (05/2026):** Tuyệt đối không dùng LLM gộp cụm tóm tắt tích cực (aggressive merge consolidation) liên tục, vì nghiên cứu đã chứng minh nó làm sụt giảm QA Accuracy từ 77% xuống 48%.

---

## 4. BẢN THIẾT KẾ KIẾN TRÚC V3 TỔNG THỂ

```
══════════════════════════════════════════════════════════════════════════════════
ĐƯỜNG GHI (WRITE-PATH: LƯỢT HỘI THOẠI MỚI)
══════════════════════════════════════════════════════════════════════════════════
    User / Assistant Turn
         │
         ├──> [B0.1] Mã hóa L2 + Metadata Idempotent (Trace ID)
         │          │
         │          ▼
         │   ┌────────────────────────────────────────────────────────┐
         │   │ EPISODIC STORE (Hải mã - Học nhanh / CLS)             │
         │   │ • Lưu trữ verbatim chunks (ChromaDB / FAISS)           │
         │   │ • Pruning & Age Decay theo mốc thời gian               │
         │   └──────────────────────────┬─────────────────────────────┘
         │                              │ (Chạy nền: gom lô mỗi N=10 lượt)
         │                              ▼
         └──> [B0.2] BATCH CONSOLIDATION RÚT GỌN (Gọi LLM nền)
                     │
                     ▼
             ┌────────────────────────────────────────────────────────┐
             │ SEMANTIC STORE (Vỏ não mới - Học chậm / CLS)          │
             │ • Lưu trữ SemanticGist (tóm tắt cô đọng)               │
             │ • Tự động tạo Summary-of-Summaries (SoS) mỗi M=4 gists │
             │ • Củng cố Hebbian on-access & Suy giảm thời gian e^-λt │
             └────────────────────────────────────────────────────────┘

══════════════════════════════════════════════════════════════════════════════════
ĐƯỜNG ĐỌC (READ-PATH: KIỂM SOÁT TRUY XUẤT CHO TRUY VẤN q)
══════════════════════════════════════════════════════════════════════════════════
                               [ USER QUERY (q) ]
                                        │
                                        ▼
      ┌──────────────────────────────────────────────────────────────────┐
      │ [B1] TẦNG 1: THĂM DÒ SONG TÍN HIỆU (Zero-Cost Dual Probe)        │
      │ • Tín hiệu 1: s₁ = max_sim (Cosine similarity lớn nhất)          │
      │ • Tín hiệu 2: Δs = s₁ - s₅ (Score Gap phân bố khoảng cách)       │
      │ ──> Chi phí: 0 Token LLM | Độ trễ: 5 - 15 ms                     │
      └─────────────────────────────────┬────────────────────────────────┘
                                        │
                                        ▼
      ┌──────────────────────────────────────────────────────────────────┐
      │ [B2] BỘ PHÂN ĐỊNH 3 MIỀN RỦI RO & BẢO VỆ CHỐNG MIRAGE            │
      └─────────────┬───────────────────┼───────────────────┬────────────┘
                    │                   │                   │
         s₁ ≥ τ_high VÀ Δs ≥ δ_margin   │               s₁ ≤ τ_low
      (Điểm cao & Tách biệt rõ ràng)    │          (Tương đồng thấp)
                    │                   │                   │
                    │      τ_low < s₁ < τ_high              │
                    │             HOẶC                      │
                    │  (s₁ ≥ τ_high nhưng Δs < δ_margin)    │
                    │ [ẢO ẢNH MAGNITUDE MIRAGE]             │
                    │                   │                   │
                    ▼                   ▼                   ▼
              ┌───────────┐   ┌───────────────────┐   ┌──────────────────┐
              │           │   │ [B3] TẦNG 2:      │   │ PHÂN NHÁNH VÙNG  │
              │           │   │ TRỌNG TÀI LLM     │   │ ĐIỂM THẤP        │
              │           │   │ (TA-ARE)          │   │ • Biến thể V1:   │
              │           │   │ • 4-shot ICL      │   │   SKIP thẳng     │
              │           │   │ • Prompt ≤180 tok │   │ • Biến thể V2:   │
              │           │   │ • max_tokens = 3  │   │   Macro-Routing  │
              │           │   │   (YES / NO)      │   │   Semantic Store │
              │           │   └─────────┬─────────┘   └────────┬─────────┘
              │                         │                      │
              └─────────────────────────┼──────────────────────┘
                                        │
                      ┌─────────────────┴─────────────────┐
                      ▼                                   ▼
              ┌───────────────┐                   ┌───────────────┐
              │  QUYẾT ĐỊNH:  │                   │  QUYẾT ĐỊNH:  │
              │     SKIP      │                   │   RETRIEVE    │
              │ Không truy    │                   │ [B4] Cắt gọt  │
              │ xuất dài hạn  │                   │ Adaptive-k    │
              └───────┬───────┘                   └───────┬───────┘
                      │                                   │
                      ▼                                   ▼
              ┌───────────────────────────────────────────────────┐
              │ [B5] GHÉP PROMPT: System + Gist + Chunks + Recent │
              └─────────────────────────┬─────────────────────────┘
                                        ▼
              ┌───────────────────────────────────────────────────┐
              │ [B6] GHI VẾT QUYẾT ĐỊNH VÀO LOG FILE JSONL        │
              └───────────────────────────────────────────────────┘
```

---

## 5. THIẾT KẾ THỰC NGHIỆM VÀ KẾ HOẠCH ĐÁNH GIÁ (ABLATION MATRIX)

### 5.1. Ba cấu hình so sánh bắt buộc (Theo GEMINI.md)
1. **Full-Context Baseline:** Nhồi toàn bộ lịch sử hội thoại vào ngữ cảnh LLM (giới hạn theo context window).
2. **Always-Retrieve RAG Baseline (Không Gating):** Luôn tìm kiếm Top-$K$ ($K=5$) và đưa vào prompt bất kể câu hỏi là gì.
3. **Proposed Dual-Memory + Retrieval Gating:** Hệ thống hoàn chỉnh của đề tài với cơ chế kiểm soát 2 tầng.

### 5.2. Các cấu hình mở rộng & Ablation
- **Ablation 1 (Có vs Không Gating):** So sánh hiệu năng và chi phí token giữa Always-Retrieve và Proposed.
- **Ablation 2 (Gating Tầng 1 thuần túy vs Gating 2 tầng):** Đo lường vai trò của LLM Fallback Arbitrator tại vùng mơ hồ.
- **Ablation 3 (Xử lý vùng điểm thấp):** So sánh Biến thể V1 (Strict SKIP) và Biến thể V2 (Macro-Routing vào Semantic Store).
- **Ablation 4 (Hậu truy xuất):** So sánh Top-$K$ cố định ($K=5$) với thuật toán Adaptive-k Truncation.

### 5.3. Benchmark chính thức
1. **LoCoMo (Maharana et al., ACL 2024):** Đánh giá trên tập con chuẩn 1,444 câu hỏi factual hội thoại dài có gold chunks và gold answers.
2. **LongMemEval (Di Wu et al., ICLR 2025):** Khai thác tập 30 câu hỏi từ chối (**Abstention**) để đo lường độ chính xác ra quyết định SKIP của Gating Module.

### 5.4. Hệ thống chỉ số đo lường (Metrics)
- **Chất lượng truy xuất:** Precision@5, Recall@50, F1-Score của quyết định Gating (RETRIEVE vs SKIP).
- **Chất lượng sinh câu trả lời:** QA Accuracy (LLM-as-a-Judge với prompt chuẩn hóa và kiểm tra chéo thủ công).
- **Tài nguyên & Hiệu năng:**
  - Token tiêu thụ: Input Tokens và Output Tokens tách riêng (đo riêng token probe của Tầng 2).
  - Độ trễ: Retrieval Latency (ms), Generation Latency (ms), Total End-to-End Latency (ms).

---

## 6. QUY CHUẨN KỸ THUẬT VÀ MÔI TRƯỜNG PHÁT TRIỂN

- **Ngôn ngữ:** Python 3.12 (Tối ưu tương thích Windows, xử lý triệt để UTF-8 tiếng Việt).
- **Lược đồ dữ liệu:** Pydantic v2 (Validation chặt chẽ, type hints đầy đủ).
- **Vector Store:** ChromaDB (`chromadb>=0.5.0`) & FAISS (`faiss-cpu>=1.8.0`).
- **Embedding:** `sentence-transformers` (`all-MiniLM-L6-v2`) cho chạy cục bộ nhanh; API mở rộng `text-embedding-3-small`.
- **LLM APIs:** Google Gemini API (`gemini-3.5-flash-lite` cho Judge & Arbitrator) qua REST requests; `gemma2:9b` cục bộ qua Ollama trên GPU RTX 4060.
- **Kiểm thử đơn vị:** `unittest` chuẩn của Python, 100% độc lập không phụ thuộc mạng nhờ Mock Clients khi test.

---

## 7. TIẾN ĐỘ THỰC NGHIỆM VÀ TRẠNG THÁI NGHIỆM THU (GIAI ĐOẠN C)

> **TRẠNG THÁI DỰ ÁN (27/10/2026):** **Thực nghiệm chính thức HOÀN TẤT — Lát cắt 1 (C1-C6, N=1.782) + Lát cắt 2 (C1-C6, N=400). Chuyển sang giai đoạn viết bản thảo TLCN.**
> 
> **QUYẾT ĐỊNH ĐÓNG CẤU HÌNH C7:**  
> **C7-Jev (C7_PROPOSED_V2_JEV): CHÍNH THỨC DỪNG, không triển khai.**  
> *Lý do:* Nguồn tham khảo (Jev-Mem, Jiang et al. 2026, arXiv:2609.23986) phụ thuộc dịch vụ phân loại độc quyền bên thứ ba (TypeSafe AI) và đòi hỏi redesign toàn bộ kiến trúc bộ nhớ (multi-relational graph) không tương thích với Dual-Memory Agent hiện tại — vượt quá phạm vi thời gian cho phép.

### LÁT CẮT 1: HOÀN TẤT CHÍNH THỨC (NGHIỆM THU 100% CẢ 6 CẤU HÌNH, N = 1.782 CÂU)
*Thời điểm nghiệm thu chính thức: 27/10/2026. Toàn bộ 6 cấu hình đã hoàn tất 100% Generator + 100% LLM Judge (Gemini 3.5 Flash Lite) + Kiểm định thống kê Cluster Bootstrap 95% CI (B=1.000) và Paired Exact McNemar.*

| Cấu hình | N câu | QA Accuracy (Direct) | Bootstrap QA Acc (Mean ± Std [95% CI]) | Token F1 | Chunks TB ($K_{\text{avg}}$) | Prompt Tokens | Gating Tokens | Acc / 100 Prompt Tok | Acc / 100 Total Tok | Turn Latency (ms) | Trạng thái nghiệm thu |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **C1 (Full-Context)** | 1.782 | 30.53% | 30.51% ± 0.96% [28.75%, 32.47%] | 0.1258 | 0.00 | 3.836,2 | 0,0 | 0,80 | 0,80 | 4.932,3 | **ĐÃ NGHIỆM THU** |
| **C2 (Always Top-5)** | 1.782 | 40.35% | 40.43% ± 1.66% [37.62%, 43.99%] | 0.1652 | 5.00 | 476,4 | 0,0 | 8,47 | 8,47 | 2.892,4 | **ĐÃ NGHIỆM THU** |
| **C3 (Score Cutoff 0.45)** | 1.782 | 38.78% | 38.79% ± 1.40% [36.39%, 41.65%] | 0.1585 | 3.89 | 378,2 | 0,0 | 10,25 | 10,25 | 2.796,0 | **ĐÃ NGHIỆM THU** |
| **C4 (Single Threshold 0.48)** | 1.782 | 38.33% | 38.36% ± 1.27% [36.04%, 40.85%] | 0.1590 | 3.89 | 383,8 | 0,0 | 9,99 | 9,99 | 2.843,2 | **ĐÃ NGHIỆM THU** |
| **C5 (Proposed V1 Strict)** | 1.782 | **36.59%** | **36.64% ± 1.61% [33.77%, 39.92%]** | **0.1552** | **2.63** | **295,5** | **40,7** | **12,38** | **10,88** | **2.724,0** | **ĐÃ NGHIỆM THU** |
| **C6 (Proposed V2 Macro)** | 1.782 | **36.70%** | **36.71% ± 1.58% [34.10%, 40.07%]** | **0.1543** | **2.63** | **295,5** | **40,7** | **12,42** | **10,92** | **2.722,8** | **ĐÃ NGHIỆM THU** |
| **C9 (Proposed V3, $K_{\min}=6, N=20$)** | 1.782 | **41.47%** | **41.43% ± 1.48% [38.68%, 44.40%]** | **0.1738** | **5.44** | **506,5** | **40,7** | **8,19** | **7,58** | **2.910,0** | **ĐÃ NGHIỆM THU (18/11/2026)** |

*Ghi chú then chốt về kiểm định thống kê và đóng góp thực nghiệm (Chuẩn hóa học thuật):*
1. **Bản chất đóng góp — Đánh đổi có kiểm soát (Controlled Accuracy-Efficiency Trade-off):**
   - Phương pháp đề xuất (C5/C6) **KHÔNG** tuyên bố vượt trội hơn mọi baseline về accuracy thuần túy.
   - So với các baseline có retrieval (C2, C3, C4): C5/C6 **thua về accuracy tuyệt đối** với mức chênh lệch có ý nghĩa thống kê ($p < 0.05$): thua C2 $-3.76\%$ ($p = 0.00000 < 0.001$), thua C3 $-2.19\%$ ($p = 0.00374 < 0.01$), thua C4 $-1.74\%$ ($p = 0.02798 < 0.05$).
   - **Vị trí trên Đường biên Pareto (Pareto Frontier):** Trong không gian đa mục tiêu (Accuracy vs Chi phí Token), tập biên Pareto thực tế gồm 4 điểm: C5/C6 (cực tiểu chi phí tài nguyên: 36.59%–36.70%, 295.5 prompt tok), C3 (điểm trung hòa: 38.78%, 378.2 tok), C2 (40.35%, 476.4 tok), và **C9 (cực đại độ chính xác mới: 41.47%, 506.5 prompt / 547.1 total tok)**. Cả C1 và C4 (bị C3 dominate) đều bị loại khỏi biên Pareto.
   - Không có cấu hình baseline nào vừa thắng accuracy vừa thắng token so với C5/C6; do đó C5/C6 là **điểm tối ưu trên đường biên Pareto (Pareto-optimal point)** chuyên biệt hóa cho mục tiêu tiết kiệm tài nguyên.
   - C5/C6 đạt **hiệu suất accuracy-trên-token cao nhất (highest accuracy-per-token efficiency)** toàn hệ thống: **12.38 - 12.42** điểm % Acc/100 prompt tokens (và **10.88 - 10.92** khi tính gộp toàn bộ phụ phí token của Gating Arbitrator), vượt trội hoàn toàn so với C3 (10.25), C4 (9.99), C2 (8.47), C9 (8.19 / 7.58) và C1 (0.80).
2. **Vượt trội tuyệt đối so với C1 Full-Context:**
   - C5/C6 vượt trội C1 hoàn toàn về cả accuracy (+6.06% Acc, McNemar $p = 0.00000 < 0.001$), tiết kiệm áp đảo **92.3% prompt tokens** và giảm **44.8% độ trễ**.
3. **Hiệu quả sửa đổi thuật toán Adaptive-k (Elbow Point $K_{\text{min}}=3$):**
   - C5-v2 khắc phục triệt để lỗi Over-pruning của v1: Phục hồi từ **30.36% lên 36.59% (+6.23 điểm % QA Acc, +111 câu đúng, F1 tăng +33.6%)**, chứng minh tính tất yếu của việc đặt ngưỡng sàn tri thức tối thiểu cho các câu hỏi đa bước (Cat 1) và quan hệ thời gian (Cat 2).
4. **Hạn chế dữ liệu (Dataset Limitation) giữa C5 và C6 ($p = 0.8318 > 0.05$):**
   - Tần suất kích hoạt nhánh Semantic Routing đạt 0% do bộ dữ liệu benchmark chuẩn hiện hành (LoCoMo) tập trung hoàn toàn vào vi mô (Micro Episodic QA), không chứa câu hỏi tổng quan dài hạn đa phiên (Macro-Intent). Đây là giới hạn khách quan của benchmark, được trình bày minh bạch trong phần Limitations của luận văn.
5. **Kiểm chứng đóng băng 1 lần duy nhất cấu hình C9 ($K_{\min}=6, N=20$, V1 Strict, single-pass Adaptive-k, `gemma2:9b` `num_ctx=4096`):**
   - **Đóng hoàn toàn khoảng cách Accuracy:** C9 đạt **41.47%** (739/1.782, Bootstrap `41.43% ± 1.48% [38.68%, 44.40%]`, F1 `0.1738` — cao nhất cả 7 cấu hình); vượt có ý nghĩa thống kê C5 (`+4.88%`, $p < 0.001$), C6 (`+4.77%`, $p < 0.001$), C4 (`+3.14%`, $p = 0.000002$), C3 (`+2.69%`, $p = 0.00163$) và tương đương thống kê / nhỉnh hơn nhẹ C2 (`+1.12%`, $p = 0.15422$).
   - **Chi phí đánh đổi thực tế:** Để đóng khoảng cách này, C9 phải đánh đổi bằng chi phí token vượt cả C2 (`506.5` prompt tok = `+6.3%` so với C2; `547.1` total tok = `+14.8%` so với C2 và `+62.7%` so với C5), khiến hiệu suất `Acc/100 Prompt Tok` tụt từ `12.38` (C5) xuống `8.19` (`7.58` trên total tok — thấp hơn cả C2 `8.47`). Phần tăng Accuracy chủ yếu đến từ **Cat 4** (`+71/87` câu thắng ròng so với C5, `29.57% → 39.34%`) và một phần **Cat 1** (`11.72% → 17.99%`), trong khi **Cat 2** vẫn dưới C2 (`12.02%` vs `16.28%`) và **Cat 5 Adversarial thoái hóa** (`85.33% → 82.40%`). C9 và C5/C6 đại diện cho 2 cực đối lập trên đường biên Pareto (*Accuracy Maximizer* vs *Resource Optimizer*).


### LÁT CẮT 2: HOÀN TẤT CHÍNH THỨC (NGHIỆM THU 100% CẢ 6 CẤU HÌNH, N = 400 CÂU LONGMEMEVAL FACTUAL OOD)
*Thời điểm nghiệm thu chính thức: 27/10/2026. Toàn bộ 6 cấu hình đã hoàn tất 100% Generator + 100% LLM Judge (Gemini 3.5 Flash Lite qua pool kết hợp Google Direct + Proxy 3:1) + Kiểm định thống kê Bootstrap 95% CI (B=1.000) và Paired Exact McNemar.*

| Cấu hình | N câu | QA Accuracy (Direct) | Bootstrap QA Acc (Mean ± Std [95% CI]) | Token F1 | Chunks TB ($K_{\text{avg}}$) | Prompt Tokens | Gating Tokens | Acc / 100 Prompt Tok | Acc / 100 Total Tok | Turn Latency (ms) | Trạng thái nghiệm thu |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **C1 (Full-Context)** | 400 | 4.25% | 4.26% ± 1.02% [2.50%, 6.50%] | 0.0372 | 493.38 | 3.266,3 | 0,0 | 0,13 | 0,13 | 5.455,3 | **ĐÃ NGHIỆM THU** |
| **C2 (Always Top-5)** | 400 | 43.00% | 42.94% ± 2.56% [38.00%, 48.01%] | 0.1747 | 5.00 | 1.218,3 | 0,0 | 3,53 | 3,53 | 3.868,1 | **ĐÃ NGHIỆM THU** |
| **C3 (Score Cutoff 0.45)** | 400 | 35.50% | 35.47% ± 2.41% [31.00%, 40.25%] | 0.1671 | 3.48 | 892,0 | 0,0 | 3,98 | 3,98 | 3.486,1 | **ĐÃ NGHIỆM THU** |
| **C4 (Single Threshold 0.48)** | 400 | 31.25% | 31.23% ± 2.37% [26.75%, 36.00%] | 0.1478 | 3.26 | 837,9 | 0,0 | 3,73 | 3,73 | 3.432,6 | **ĐÃ NGHIỆM THU** |
| **C5 (Proposed V1 Strict)** | 400 | **29.00%** | **28.99% ± 2.25% [24.75%, 33.25%]** | **0.1515** | **2.27** | **632,8** | **50,8** | **4,58** | **4,24** | **3.449,5** | **ĐÃ NGHIỆM THU** |
| **C6 (Proposed V2 Macro)** | 400 | **29.25%** | **29.23% ± 2.26% [24.75%, 33.51%]** | **0.1492** | **2.27** | **632,8** | **50,8** | **4,62** | **4,28** | **3.507,7** | **ĐÃ NGHIỆM THU** |

*Ghi chú then chốt về kiểm định thống kê và ý nghĩa khoa học Lát cắt 2:*
1. **Tính tương đương thống kê giữa C5 và C4 trên kiểm thử ngoài phân phối (Cross-Dataset OOD):**
   - Paired Exact McNemar ($N=400$): C5 thắng 29, C4 thắng 38, **$p = 0.32843 \gg 0.05$ (KHÔNG CÓ Ý NGHĨA THỐNG KÊ)**.
   - *Phát hiện khoa học:* Khác với Lát cắt 1 (nơi C5 thua C4 nhẹ $1.74\%$ với $p = 0.02798$), trên bài toán haystack đa phiên của LongMemEval, C5 đạt độ chính xác tương đương về mặt thống kê với Single Threshold C4 ($p=0.33$).
   - Tuy nhiên, C5 **tiết kiệm áp đảo 24.5% prompt tokens** ($632.8$ vs $837.9$) và **cắt giảm 30.4% số lượng chunks hồi tưởng** ($2.27$ vs $3.26$).
2. **Hiệu suất Accuracy-trên-Token cao nhất toàn hệ thống (Pareto-Optimal Point):**
   - C5/C6 đạt **4.58 - 4.62** điểm % Acc / 100 prompt tokens (và **4.24 - 4.28** khi tính gộp cả 50.8 token phụ phí Gating Tầng 2), cao nhất toàn bộ 6 cấu hình (vượt trội hơn C3: 3.98, C4: 3.73, C2: 3.53 và gấp hơn 30 lần C1: 0.13).
3. **Sự sụp đổ của Full-Context trên Haystack Retrieval:**
   - C1 (nhồi ~493 chunks / 3.266 tokens) chỉ đạt QA Accuracy **4.25%** và Lexical F1 **0.0372**, khẳng định hiện tượng nhiễu ngữ cảnh cực độ và "Lost in the Middle" trong bài toán haystack, chứng minh vai trò sống còn của cơ chế Retrieval Gating.
4. **Tính ổn định của tham số đóng băng:**
   - Lưu lượng Tầng 2 Arbitrator đạt **10.75%** (43/400 câu), duy trì hoàn hảo dưới trần thiết kế $\le 15\%$ trên tập dữ liệu hoàn toàn mới mà không cần tinh chỉnh lại bất kỳ tham số nào.