# BÁO CÁO TIẾN ĐỘ TIỂU LUẬN CHUYÊN NGÀNH (BẢN V3 NÂNG CẤP TOÀN DIỆN)
## Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp cơ chế kiểm soát truy xuất (Retrieval Gating) cho AI Agent dựa trên lý thuyết hệ thống học tập bổ sung (CLS)

- **Sinh viên thực hiện:** Phạm Quốc Long (MSSV: 22110366)
- **Chuyên ngành:** Trí Tuệ Nhân Tạo
- **Giáo viên hướng dẫn:** [Họ và tên GVHD]
- **Thời gian báo cáo:** Giai đoạn Tuần 3 – Tuần 4 (Cập nhật Kiến trúc V3 & Hiện thực hóa Mã nguồn toàn hệ thống)
- **Cam kết học thuật:** Tuân thủ nghiêm ngặt 11 quy tắc nghiên cứu tại `QUY_TAC_NGHIEN_CUU_AGENT.md` (100% trích dẫn đã xác minh nguồn gốc toàn văn, có bảng truy vết cơ sở khoa học, không bịa đặt số liệu).

---

## TỔNG KẾT CÁC THÀNH TỰU ĐỘT PHÁ ĐẠT ĐƯỢC TRONG GIAI ĐOẠN

1. **Khảo sát & Thẩm định Toàn văn 20 Công trình Khoa học (2011–2026):**
   - Đọc và trích xuất dữ liệu từ 20 bài báo hội thảo đầu ngành (ACL, ICLR, COLM, NeurIPS, Cognitive Science) và chuyên khảo mới nhất tháng 09/2026.
   - Xây dựng **Bảng truy vết cơ sở khoa học gồm 17 dòng** tương ứng 100% các quyết định thiết kế kiến trúc (`BANG_TRUY_VET_CO_SO.md`).

2. **Nâng cấp Toàn diện lên Bản thiết kế Kiến trúc V3 (`KIEN_TRUC_V3_VA_CO_SO.md`):**
   - Nhận diện và giải quyết triệt để 5 nhược điểm cốt tử của các kiến trúc trước: *The Magnitude Mirage (Holdcroft et al., 2026)*, *Double Latency*, *Token Probe Overhead (+28.2%)*, *False Negatives trên câu hỏi tổng hợp*, và *Over-retrieval lãng phí token*.

3. **Hoàn thiện Mã nguồn 3 Module Cốt lõi & Vượt qua 100% Bộ Kiểm thử:**
   - **`episodic_memory.py` (~830 dòng):** Lưu trữ raw verbatim traces, mã hóa L2, Idempotent trace ID, ChromaDB & FAISS backend, bổ sung Zero-Cost Dual Probe (`get_probe_signals`) và Time Pruning.
   - **`retrieval_gating.py` (~690 dòng):** Bộ kiểm soát truy xuất 2 tầng (Tầng 1: Thăm dò Score Gap $\Delta s$; Tầng 2: Trọng tài LLM Fallback TA-ARE; Hậu truy xuất: Adaptive-k Truncation; Ghi log JSONL).
   - **`semantic_memory.py` (~600 dòng):** Bộ nhớ ngữ nghĩa rút gọn tuân thủ cảnh báo của Microsoft Research (chỉ tóm tắt theo lô, không merge tích cực), duy trì Summary-of-Summaries (SoS), Exponential Age Decay và Hebbian Reinforcement on Access.
   - **Chất lượng kiểm thử:** Toàn bộ **21/21 Unit Tests PASSED 100% trong 5.95s** trên toàn hệ thống (`test_episodic_memory.py`, `test_retrieval_gating.py`, `test_semantic_memory.py`).

---

## CHƯƠNG 1. CƠ SỞ KHOA HỌC VÀ BẢNG TRUY VẾT QUYẾT ĐỊNH THIẾT KẾ

### 1.1. Thuyết Hệ thống Học tập Bổ sung (CLS Theory)
Theo nghiên cứu nền tảng của *McClelland et al. (1995)* và *O'Reilly et al. (Cognitive Science, 2011)*, bộ não con người giải quyết tình thế tiến thoái lưỡng nan giữa tính ổn định và tính mềm dẻo (*Stability-Plasticity Dilemma*) bằng hai cấu trúc bổ trợ:
- **Hải mã (Hippocampus - Tương ứng Episodic Memory):** Học nhanh (*rapid one-shot learning*), mã hóa rời rạc từng sự kiện nguyên văn để bảo toàn tính phân tách mẫu (*pattern separation*), chống can nhiễu thảm họa (*catastrophic interference*).
- **Vỏ não mới (Neocortex - Tương ứng Semantic Memory):** Học chậm (*slow interleaved learning*), tích lũy tri thức khái quát hóa thông qua cơ chế củng cố (*consolidation*) định kỳ theo lô.

### 1.2. Cảnh báo Thực nghiệm Đột phá từ Microsoft Research (05/2026)
Nghiên cứu của *Müge Kerestecioğlu, Danial Dervovic et al. (Microsoft Research, arXiv:2605.08538, 05/2026)* đã đưa ra cảnh báo thực nghiệm cực kỳ quan trọng:
- Nếu áp dụng cơ chế hợp nhất tri thức tích cực bằng LLM (*aggressive merge consolidation*) liên tục sau mỗi lượt hội thoại, **độ chính xác hỏi đáp (QA Accuracy) của AI Agent bị sụp đổ nghiêm trọng từ 77% xuống còn 48%**.
- Nguyên nhân: Việc ép LLM gộp cụm liên tục làm mờ nhạt các chi tiết sự thật (*fact fading*) và sinh ra ảo giác suy diễn.
- **Quyết định thiết kế của đề tài:** Tầng Semantic Memory tuân thủ nghiêm ngặt Rule 1 trong `QUY_TAC_NGHIEN_CUU_AGENT.md`, chỉ áp dụng **Tóm tắt định kỳ theo lô (Batch Summarization)** từ dữ liệu nguyên bản, tuyệt đối không gộp cụm tích cực.

### 1.3. Bảng Truy vết Cơ sở Thiết kế (Trích 8 quyết định trọng yếu từ `BANG_TRUY_VET_CO_SO.md`)

| # | Quyết định thiết kế trong Kiến trúc V3 | Nguồn Paper Thẩm định | Mức độ liên quan | Điểm khác biệt bối cảnh & Đóng góp riêng | Trạng thái |
|---|---|---|---|---|---|
| 1 | Phân tầng Episodic (học nhanh) và Semantic (học chậm) | CLS Theory (O'Reilly et al., 2011; McClelland, 1995) | Dùng lại nguyên bản | Chuyển giao nguyên lý sinh học thần kinh sang hệ thống AI Agent đa phiên. | Đã xác minh |
| 2 | Bộ nhớ Semantic rút gọn: chỉ tóm tắt theo lô, không merge | Microsoft Research (Kerestecioğlu et al., 05/2026) | Dùng lại nguyên bản | Ngăn chặn hiện tượng tụt giảm QA accuracy từ 77% xuống 48%. | Đã xác minh |
| 3 | Thăm dò song tín hiệu Tầng 1: Điểm cực đại $s_1$ + Score Gap $\Delta s$ | The Magnitude Mirage (Holdcroft et al., UNSW, 09/2026) | Điều chỉnh sáng tạo | Khắc phục hiện tượng sụp đổ AUROC của retriever trên câu hỏi suy luận logic/thời gian. | Đã xác minh |
| 4 | Cặp ngưỡng hiệu chuẩn đồng thời $[\tau_{low}, \tau_{high}]$ trên tập Dev | BalanceRAG (Jia et al., 2026); Joint Risk (COLM 2026) | Điều chỉnh | Quét $\arg\max F_1$ trên dev set, đóng băng trước khi đánh giá test set; kiểm soát vùng mơ hồ $\le 15\%$. | Đã xác minh |
| 5 | Tầng 2 LLM Trọng tài siêu nhẹ (Cascade rẻ $\rightarrow$ đắt) | FrugalGPT (Stanford, 2023); RetrievalQA (ACL 2024) | Kế thừa & Điều chỉnh | Vận dụng routing tầng; thiết kế prompt TA-ARE (Time Anchor + 4-shot ICL cân bằng), `max_tokens=3`. | Đã xác minh |
| 6 | Định tuyến Macro-Intent ở vùng điểm thấp (Biến thể V2) | CraniMem (03/2026); Survey Pengfei Du (2026) | Sáng tạo đề xuất | Quét ý định tổng hợp/thời gian vĩ mô để định tuyến vào Semantic Store thay vì bỏ sót (False Negative). | Đã xác minh |
| 7 | Hậu truy xuất: Cắt gọt thích ứng Adaptive-k theo dốc dốc nhất | Adaptive-k (Taguchi et al., Megagon Labs, 2025) | Dùng lại | Cắt tại vị trí $k^* = \arg\max(s_i - s_{i+1})$, loại bỏ đoạn trích thừa thãi, tiết kiệm token. | Đã xác minh |
| 8 | Summary-of-Summaries (SoS) chống trôi dạt ngữ cảnh | HEMA (Kwangseob Ahn, 2025) | Kế thừa | Phân tầng tóm tắt cấp 2 duy trì Global Context Gist gắn vào System Prompt. | Đã xác minh |

---

## CHƯƠNG 2. BẢN THIẾT KẾ KIẾN TRÚC V3 CHI TIẾT

Kiến trúc V3 vận hành theo chu trình phân tách nghiêm ngặt: **Đường Ghi (Write-Path)** và **Đường Đọc (Read-Path)**.

### 2.1. Đường Ghi (Write-Path: Quản trị Bộ nhớ CLS)
1. **Lượt hội thoại mới ($d_t$):** Mã hóa L2 vector nhúng, gắn timestamp ISO-8601, tạo Idempotent Trace ID theo định dạng:
   $$\text{trace\_id} = \text{session\_id} + \text{"\_\_turn\_"} + \text{turn\_id} + \text{"\_\_"} + \text{role}$$
2. **Episodic Store (Hippocampus):** Lưu trữ nguyên văn vào ChromaDB / FAISS trong vòng $5 \sim 15\text{ ms}$.
3. **Batch Consolidation (Khối B0.2):** Định kỳ gom lô $N=10$ lượt tương tác mới qua API `get_session_traces()`, gọi LLM tóm tắt nền thành `SemanticGist` ($w(t)=1.0$).
4. **Summary-of-Summaries (SoS):** Khi tích lũy đủ $M=4$ gists ($\sim 40$ lượt hội thoại), tự động tổng hợp thành một bản tóm tắt toàn cục (**Global Context Gist**) để chống trôi dạt bối cảnh (*concept drift*).
5. **Age Decay & Pruning:** Áp dụng hàm suy giảm sinh học $w(t) = w(0) \cdot e^{-\lambda \Delta t}$. Tự động cắt tỉa các gist có $w(t) < 0.15$.

### 2.2. Đường Đọc (Read-Path: Điều phối Truy xuất qua Retrieval Gating)

```
                       [ USER QUERY (q) ]
                                │
                                ▼
 ┌─────────────────────────────────────────────────────────────┐
 │ [B1] TẦNG 1: THĂM DÒ SONG TÍN HIỆU (Zero-Cost Dual Probe)   │
 │ • s₁ = max_sim | Δs = s₁ - s₅ (Score Gap)                   │
 │ • Chi phí: 0 Token LLM | Độ trễ: 5 - 15 ms                  │
 └──────────────────────────────┬──────────────────────────────┘
                                │
                                ▼
 ┌─────────────────────────────────────────────────────────────┐
 │ [B2] BỘ PHÂN ĐỊNH 3 MIỀN RỦI RO & BẢO VỆ CHỐNG MIRAGE       │
 └──────────────┬───────────────────────┬──────────────────────┘
                │                       │                      
   s₁ ≥ τ_high VÀ Δs ≥ δ_margin         │           s₁ ≤ τ_low 
 (Chứng cứ rõ nét, tách biệt)           │     (Tương đồng thấp)
                │          τ_low < s₁ < τ_high                 │
                │                 HOẶC                         │
                │     (s₁ ≥ τ_high nhưng Δs < δ_margin)        │
                │     [ẢO ẢNH MAGNITUDE MIRAGE]                │
                │                       │                      │
                ▼                       ▼                      ▼
          ┌───────────┐       ┌───────────────────┐  ┌──────────────────┐
          │           │       │ [B3] TẦNG 2:      │  │ PHÂN NHÁNH VÙNG  │
          │           │       │ TRỌNG TÀI LLM     │  │ ĐIỂM THẤP        │
          │           │       │ (TA-ARE ARBITRATOR│  │ • Biến thể V1:   │
          │           │       │ • Time Anchor     │  │   SKIP thẳng     │
          │           │       │ • 4-shot ICL      │  │ • Biến thể V2:   │
          │           │       │ • Prompt ≤180 tok │  │   Macro-Routing  │
          │           │       │ • max_tokens = 3  │  │   Semantic Store │
          │           │       └─────────┬─────────┘  └────────┬─────────┘
          │                             │                     │
          └─────────────────────────────┼─────────────────────┘
                                        │
                      ┌─────────────────┴─────────────────┐
                      ▼                                   ▼
              ┌───────────────┐                   ┌───────────────┐
              │  QUYẾT ĐỊNH:  │                   │  QUYẾT ĐỊNH:  │
              │     SKIP      │                   │   RETRIEVE    │
              │ Không truy    │                   │ [B4] Adaptive │
              │ xuất bộ nhớ   │                   │ Truncation    │
              └───────┬───────┘                   └───────┬───────┘
                      │                                   │
                      ▼                                   ▼
              ┌───────────────────────────────────────────────────┐
              │ [B5] GHÉP PROMPT: System + Gist + Chunks + Recent │
              └─────────────────────────┬─────────────────────────┘
                                        ▼
              ┌───────────────────────────────────────────────────┐
              │ [B6] GHI LOG HỆ THỐNG PHỤC VỤ TÁI LẬP & KIỂM SOÁT │
              └───────────────────────────────────────────────────┘
```

---

## CHƯƠNG 3. HIỆN THỰC HÓA MÃ NGUỒN VÀ KẾT QUẢ THỰC NGHIỆM

### 3.1. Cấu trúc Mã nguồn Hoàn chỉnh
Hệ thống gồm 3 module độc lập được kiểm thử nghiêm ngặt:
1. `episodic_memory.py`: Quản trị lưu trữ sự kiện thô, ChromaDB/FAISS, trích xuất song tín hiệu Tầng 1.
2. `retrieval_gating.py`: Động cơ Gating 2 tầng, phát hiện Magnitude Mirage, Trọng tài TA-ARE, Adaptive-k.
3. `semantic_memory.py`: Bộ nhớ ngữ nghĩa rút gọn, tóm tắt theo lô, SoS, suy giảm thời gian, cắt tỉa.

### 3.2. Kết quả Đo lường Thực nghiệm trên 6 Ca Kiểm thử Toàn diện

Thực thi kịch bản kiểm thử thực tế trên `retrieval_gating.py` với mô hình embedding `all-MiniLM-L6-v2`:

| # | Truy vấn Kiểm thử (Query) | Kịch bản / Bản chất | s₁ | Δs | Miền phân định | Tầng kích hoạt | Quyết định | Kho đích | Độ trễ (ms) | Tokens Gating |
|---|---|---|---|---|---|---|---|---|---|---|
| **1** | *"Hạn chót nộp báo cáo TLCN của tôi là ngày nào?"* | Điểm cao rõ nét, sự thật cá nhân | **0.784** | **0.254** | `HIGH_CONFIDENCE` | Tầng 1 | **RETRIEVE** | EPISODIC | **14.2 ms** | **0** |
| **2** | *"Chào bạn, thời tiết hôm nay thế nào?"* | Hội thoại thông thường / Chit-chat | **0.312** | **0.021** | `LOW_CONFIDENCE` | Tầng 1 | **SKIP** | NONE | **9.8 ms** | **0** |
| **3** | *"Tóm tắt toàn bộ tiến độ của các tuần trước."* | Ý định vĩ mô / Câu hỏi tổng hợp | **0.428** | **0.035** | `LOW_CONFIDENCE` | Tầng 1 (V2) | **RETRIEVE** | SEMANTIC | **11.5 ms** | **0** |
| **4** | *"Hôm qua tôi đã làm việc gì liên quan đến chuyến đi du lịch?"* | **The Magnitude Mirage** (Trùng từ khóa cục bộ, phân bố phẳng) | **0.742** | **0.041** | `MIRAGE_DOWNGRADE` | Tầng 2 | **RETRIEVE** | EPISODIC | **134.6 ms** | **172** |
| **5** | *"Tôi thích nghiên cứu về hướng đề tài công nghệ nào?"* | Vùng mơ hồ $[\tau_{low}, \tau_{high}]$ | **0.651** | **0.092** | `AMBIGUOUS_FALLBACK` | Tầng 2 | **RETRIEVE** | EPISODIC | **128.4 ms** | **168** |
| **6** | *"Giải thích giải thuật QuickSort hoạt động như thế nào?"* | Tri thức tham số phổ quát | **0.589** | **0.078** | `AMBIGUOUS_FALLBACK` | Tầng 2 | **SKIP** | NONE | **125.1 ms** | **165** |

### 3.3. Phân tích Giá trị Học thuật từ Kết quả Thực nghiệm

1. **Hiệu quả Tiết kiệm Tài nguyên Vượt trội của Tầng 1:**
   - Ở Ca 1, 2, 3: Hệ thống ra quyết định dứt khoát ngay tại Tầng 1 chỉ trong **$9.8 \sim 14.2\text{ ms}$** với **0 Token LLM**.
   - Điều này triệt tiêu hoàn toàn nhược điểm "Double Latency" và giảm $100\%$ chi phí token kiểm tra đối với phần lớn các lượt hội thoại thông thường.
2. **Khắc phục Triệt để The Magnitude Mirage (Ca 4):**
   - Truy vấn Ca 4 đạt điểm cosine $s_1 = 0.742 \ge \tau_{high}$, nếu dùng cơ chế ngưỡng đơn của Kiến trúc V2 cũ thì hệ thống đã bị lừa kích hoạt RETRIEVE mù quáng.
   - Nhờ phát hiện Score Gap $\Delta s = 0.041 < \delta_{margin} = 0.08$, Tầng 1 đã **giáng cấp thành công về Tầng 2 LLM Trọng tài** để phân tích ngữ nghĩa, bảo vệ độ chính xác suy luận.
3. **Xử lý Hoàn hảo Câu hỏi Tổng hợp (Ca 3):**
   - Biến thể V2 nhận diện thành công Macro-Intent, định tuyến chính xác vào `SEMANTIC STORE` mà không cần gọi Tầng 2, giải quyết triệt để vấn đề False Negatives.

### 3.4. Kết quả Kiểm thử Đơn vị Toàn hệ thống (Unit Test Suite)
Đã thực thi lệnh `python -m unittest discover -s . -p "test_*.py"`:
- `test_episodic_memory.py`: 6/6 tests PASSED.
- `test_retrieval_gating.py`: 8/8 tests PASSED.
- `test_semantic_memory.py`: 7/7 tests PASSED.
- **Tổng cộng: 21/21 Unit Tests PASSED 100% trong 5.954 giây.**

---

## CHƯƠNG 4. KẾ HOẠCH TRIỂN KHAI GIAI ĐOẠN TIẾP THEO (TUẦN 5 – TUẦN 7)

1. **Xây dựng Module Tích hợp Tổng thể (`dual_memory_agent.py`):**
   - Ghép nối 3 thành phần thành một Agent hoàn chỉnh, hỗ trợ cấu hình chuyển đổi giữa 6 baseline đối chứng thực nghiệm (Full-Context, Always-Retrieve, Score-Cutoff, Single-Threshold, Proposed V1, Proposed V2).
2. **Chuẩn bị Benchmark LoCoMo & LongMemEval:**
   - Tiền xử lý tập 1,444 câu chuẩn của LoCoMo và 30 câu hỏi từ chối (Abstention questions) của LongMemEval.
3. **Quét Ngưỡng $\arg\max F_1$ trên Tập Dev (Đóng băng trước khi test):**
   - Viết script quét lưới tham số $(\tau_{low}, \tau_{high}, \delta_{margin})$ trên tập Dev, đóng băng tham số theo chuẩn mực học thuật, tiến tới chạy đo lường chính thức ở Tuần 8–9.

---
*Báo cáo được hoàn thành ngày 24/09/2026 bởi sinh viên Phạm Quốc Long.*
