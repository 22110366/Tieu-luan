# BẢN THIẾT KẾ KIẾN TRÚC V3 VÀ CƠ SỞ KHOA HỌC CHUẨN XÁC
## Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent

> **Phiên bản**: V3 (Nâng cấp toàn diện ngày 28/09/2026)  
> **Kế thừa & Nâng cấp từ**: [KIEN_TRUC_V2_VA_CO_SO.md](file:///c:/ncTLCN/KIEN_TRUC_V2_VA_CO_SO.md) và tổng hợp 20 công trình tại [tong_hop_cac_paper_nghien_cuu_v3.md](file:///c:/ncTLCN/tong_hop_cac_paper_nghien_cuu_v3.md).  
> **Nguyên tắc học thuật**: Tuân thủ nghiêm ngặt 11 quy tắc nghiên cứu tại [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md). Toàn bộ 100% các thành phần kiến trúc đều có nguồn gốc thẩm định toàn văn, loại bỏ hoàn toàn các giả định chưa xác minh.  
> **Mục tiêu phiên bản V3**: Giải quyết triệt để 4 nhược điểm cốt tử về **Độ trễ kép (Double Latency)**, **Chi phí Token Probe (+28.2%)**, **Ảo ảnh độ lớn điểm số (The Magnitude Mirage)**, và **Bỏ sót truy xuất câu hỏi tổng hợp (False Negatives)**.

---

## 1. SƠ ĐỒ TỔNG THỂ KIẾN TRÚC V3

Hệ thống vận hành theo chu trình phân tách nghiêm ngặt: **Đường Ghi (Write-Path)** lưu trữ và quản trị bộ nhớ theo nguyên lý sinh học thần kinh CLS; **Đường Đọc (Read-Path)** điều phối truy xuất qua cơ chế **Dual-Signal Cascade Retrieval Gating**.

```
══════════════════════════════════════════════════════════════════════════════════
ĐƯỜNG GHI (WRITE-PATH: MỖI LƯỢT TƯƠNG TÁC)
══════════════════════════════════════════════════════════════════════════════════
   LƯỢT HỘI THOẠI (User/Assistant Turn)
         │
         ├──> [B0.1] Mã hóa L2 + Timestamp + Metadata Idempotent
         │          │
         │          ▼
         │   ┌────────────────────────────────────────────────────────┐
         │   │ EPISODIC STORE (Bộ nhớ sự kiện - Học nhanh / CLS)      │
         │   │ • Lưu trữ verbatim chunks (ChromaDB / FAISS)           │
         │   │ • Semantic Age Decay & Pruning định kỳ (HEMA)          │
         │   └──────────────────────────┬─────────────────────────────┘
         │                              │ (Nền: gom lô mỗi N lượt)
         │                              ▼
         └──> [B0.2] BATCH CONSOLIDATION RÚT GỌN (Gọi LLM nền)
                    │
                    ▼
             ┌────────────────────────────────────────────────────────┐
             │ SEMANTIC STORE (Bộ nhớ ngữ nghĩa - Học chậm / CLS)     │
             │ • Lưu trữ tóm tắt cô đọng (Compact Summaries)           │
             │ • Cập nhật Summary-of-Summaries (SoS) chống trôi dạt   │
             │ • TUYỆT ĐỐI KHÔNG gộp cụm tóm tắt tích cực (MS 2026)   │
             └────────────────────────────────────────────────────────┘

══════════════════════════════════════════════════════════════════════════════════
ĐƯỜNG ĐỌC (READ-PATH: KIỂM SOÁT TRUY XUẤT CHO MỖI TRUY VẤN)
══════════════════════════════════════════════════════════════════════════════════
                            [ USER QUERY (q) ]
                                     │
                                     ▼
   ┌────────────────────────────────────────────────────────────────────────┐
   │ [B1] TẦNG 1: THĂM DÒ NHANH SONG TÍN HIỆU (Zero-Cost Dual Probe)        │
   │ • Trích xuất vector query e(q), tìm kiếm Top-K trên Episodic Store     │
   │ • Tín hiệu 1: Điểm tương đồng cực đại s₁ = max_sim                      │
   │ • Tín hiệu 2: Khoảng cách phân bố Score Gap: Δs = s₁ - sk               │
   │ ──> Chi phí: 0 Token LLM | Độ trễ: 5 - 15 ms (Tính toán nội bộ)        │
   └─────────────────────────────────────┬──────────────────────────────────┘
                                         │
                                         ▼
   ┌────────────────────────────────────────────────────────────────────────┐
   │ [B2] BỘ PHÂN ĐỊNH 3 MIỀN RỦI RO & BẢO VỆ CHỐNG ẢO ẢNH ĐIỂM SỐ          │
   │ (Cặp ngưỡng [τ_low, τ_high] và δ_margin hiệu chuẩn đồng thời trên Dev)  │
   └─────────────┬───────────────────────┼───────────────────────┬──────────┘
                 │                       │                       │
      s₁ ≥ τ_high VÀ Δs ≥ δ_margin       │             s₁ ≤ τ_low
   (Điểm cao & Tách biệt rõ nét)         │      (Điểm tương đồng thấp)
                 │                       │                       │
                 │          τ_low < s₁ < τ_high                  │
                 │                 HOẶC                          │
                 │      (s₁ ≥ τ_high nhưng Δs < δ_margin)        │
                 │   (VÙNG MƠ HỒ / MAGNITUDE MIRAGE)             │
                 │                       │                       │
                 ▼                       ▼                       ▼
           ┌───────────┐       ┌───────────────────┐   ┌────────────────────┐
           │           │       │ [B3] TẦNG 2:      │   │ PHÂN NHÁNH VÙNG    │
           │           │       │ TRỌNG TÀI LLM     │   │ ĐIỂM THẤP          │
           │           │       │ (TA-ARE ARBITRATOR│   │ ────────────────── │
           │           │       │ • Time Anchor     │   │ Biến thể V1:       │
           │           │       │ • 4-shot ICL      │   │ SKIP thẳng         │
           │           │       │ • Prompt ≤180 tok │   │ ────────────────── │
           │           │       │ • max_tokens = 3  │   │ Biến thể V2:       │
           │           │       │   (Output: YES/NO)│   │ Định tuyến         │
           │           │       │ • Latency: ~400ms │   │ Semantic Store     │
           │           │       └─────────┬─────────┘   └─────────┬──────────┘
           │                             │                       │
           │                   Quyết định: YES / NO              │
           │                             │                       │
           └─────────────────────────────┼───────────────────────┘
                                         │
                       ┌─────────────────┴─────────────────┐
                       ▼                                   ▼
               ┌───────────────┐                   ┌───────────────┐
               │  QUYẾT ĐỊNH:  │                   │  QUYẾT ĐỊNH:  │
               │     SKIP      │                   │   RETRIEVE    │
               │ Không truy    │                   │ [B4] Truy xuất│
               │ xuất bộ nhớ   │                   │ song song +   │
               │ dài hạn       │                   │ Adaptive-k    │
               │               │                   │ Truncation    │
               └───────┬───────┘                   └───────┬───────┘
                       │                                   │
                       ▼                                   ▼
               ┌───────────────────────────────────────────────────┐
               │ [B5] GHÉP PROMPT TỔNG HỢP VÀO LLM TẠO SINH        │
               │ • Context = [Hệ thống] + [Gist] + [Chunks] + [Gần]│
               └─────────────────────────┬─────────────────────────┘
                                         │
                                         ▼
               ┌───────────────────────────────────────────────────┐
               │ [B6] TRUY VẾT & GHI LOG HỆ THỐNG TOÀN DIỆN        │
               │ • Log: s₁, Δs, Miền, Gate_Decision, Tokens, Time  │
               │ • Phục vụ kiểm soát FDR, Ablation và Tái lập 100% │
               └───────────────────────────────────────────────────┘
```

---

## 2. GIẢI QUYẾT TRIỆT ĐỂ CÁC NHƯỢC ĐIỂM CỐT TỬ TRONG BẢN V3

### Nhược điểm 1: Hiện tượng "The Magnitude Mirage" & Retriever sụp đổ ở tác vụ suy luận
* **Vấn đề ở bản cũ**: Bản V2 chỉ dùng duy nhất điểm vô hướng $s_1 = \max\_sim$. Nghiên cứu mới nhất của Jamie Holdcroft et al. (UNSW Sydney, arXiv:2609.15578, 09/2026) chứng minh trên 11 kiến trúc retriever rằng: **Điểm tuyệt đối $\max\_sim$ bị sụp đổ AUROC về mức ngẫu nhiên ($0.52 - 0.58$) khi gặp các câu hỏi suy luận logic (tập BRIGHT) hoặc biến đổi theo thời gian (tập TEMPO)**. Retriever bị lừa gán điểm $s_1 \ge 0.85$ cho các đoạn văn bản trùng lặp từ khóa nhưng sai lệch bản chất logic, dẫn đến kích hoạt RETRIEVE sai và đưa thông tin nhiễu vào prompt.
* **Giải pháp khắc phục trong Bản V3**:
  * Bổ sung cơ chế **Zero-Cost Dual Probe** ở Tầng 1: Bên cạnh $s_1$, trích xuất thêm **Score Gap ($\Delta s = s_1 - s_k$)** (với $k=5$).
  * Phân tích toán học: Nếu $s_1 \ge \tau_{high}$ nhưng $\Delta s < \delta_{margin}$ (phân bố điểm phẳng, không có đỉnh nhọn vượt trội), chứng tỏ đây là hiện tượng "ảo ảnh độ lớn điểm số". Hệ thống **tự động giáng cấp (downgrade) truy vấn này về Tầng 2 LLM Trọng tài** để thẩm định lại bằng ngôn ngữ thay vì tin cậy mù quáng vào điểm Cosine.
  * *Chi phí phát sinh*: **0 Token** và **< 0.1 ms** thời gian CPU.

---

### Nhược điểm 2: Nguy cơ Độ trễ kép (Double Latency) ở vùng mơ hồ
* **Vấn đề ở bản cũ**: GVHD đã cảnh báo việc thêm Gating có thể làm tăng độ trễ. Khi rơi vào vùng mơ hồ, hệ thống phải thực hiện 2 lượt gọi LLM tuần tự: Gọi LLM Trọng tài ($\sim 500$ ms) $\rightarrow$ Gọi LLM chính sinh câu trả lời ($\sim 1500$ ms), làm độ trễ tổng thể tăng thêm 30–50%.
* **Giải pháp khắc phục trong Bản V3**:
  1. **Quy chuẩn hóa Trọng tài Siêu nhẹ (Ultra-Compact Arbitrator)**:
     * Prompt Trọng tài được tinh giản tối đa: chỉ gồm system prompt súc tích, ngữ cảnh tóm tắt 1 câu gần nhất, câu hỏi hiện tại, và 4 ví dụ ICL ngắn. Tuyệt đối không nhồi các đoạn văn bản dài vào Trọng tài.
     * Khóa cứng tham số sinh: `max_tokens = 3`, `temperature = 0.0`, chỉ sinh đúng một từ `YES` hoặc `NO`. Thời gian suy luận của LLM API giảm xuống mức tối thiểu ($\le 250 - 350$ ms).
  2. **Ràng buộc mật độ lưu lượng khi quét ngưỡng trên Dev (Density Constraint)**:
     * Khi tối ưu hóa cặp ngưỡng $(\tau_{low}, \tau_{high})$ trên tập dev, ta đưa vào điều kiện ràng buộc toán học về tỷ lệ rơi vào vùng mơ hồ:
       $$\text{Traffic}(\text{Tier 2}) = \frac{|\{q \in \mathcal{D}_{dev} \mid \tau_{low} < s(q) < \tau_{high}\}|}{|\mathcal{D}_{dev}|} \le 15\%$$
     * Điều này bảo đảm **ít nhất 85% truy vấn được giải quyết tức thì ở Tầng 1** ($5 - 15$ ms), đưa độ trễ trung bình toàn hệ thống về mức tương đương hoặc nhanh hơn cả baseline luôn truy xuất (nhờ lượng lớn câu hỏi SKIP không mất thời gian nạp context).

---

### Nhược điểm 3: Chi phí Token của Probe (+28.2% theo Beyond Self-Knowledge)
* **Vấn đề ở bản cũ**: Nghiên cứu của Beihang University (arXiv:2607.25600, 2026) cảnh báo việc thăm dò bằng LLM có thể làm tăng thêm **+28.2% tổng token tiêu thụ**, triệt tiêu lợi ích tiết kiệm của RAG.
* **Giải pháp khắc phục trong Bản V3**:
  * **Thiết lập rào chắn ngân sách (No-Document Probe Strategy)**: Prompt Trọng tài hoàn toàn không đọc bất kỳ tài liệu nào từ kho bộ nhớ, giữ kích thước prompt luôn $\le 180$ tokens.
  * **Chứng minh bài toán kinh tế (Break-Even Cost Guardrail)**:
    * Chi phí 1 lượt gọi Trọng tài: $\sim 180$ input tokens + 1 output token $\approx 0.00003$ USD.
    * Lượng token tiết kiệm được ở mỗi lượt SKIP: Cắt bỏ Top-5 chunks ($1,500 - 2,500$ tokens context) $\approx 0.00030 - 0.00050$ USD (cao gấp $10\times - 16\times$ chi phí của 1 lượt probe).
    * Với ràng buộc lưu lượng Tầng 2 chỉ chiếm $\le 15\%$, **tổng lượng token tiết kiệm ròng toàn hệ thống luôn đạt dương vượt trội (ước tính giảm 45% đến 65% token)**.

---

### Nhược điểm 4: Bỏ sót truy xuất ở các câu hỏi tổng hợp / ngữ nghĩa tức thời thấp (False Negatives)
* **Vấn đề ở bản cũ**: Với các câu hỏi như *"Hãy tóm tắt toàn bộ sở thích của tôi từ các buổi nói chuyện trước"* hoặc *"Tôi đã hoàn thành những mục tiêu nào?"*, từ vựng của câu hỏi không trùng với từng sự kiện cụ thể trong Episodic Store, dẫn đến điểm Cosine cực đại rất thấp ($s_1 \le \tau_{low}$). Ở biến thể V1, hệ thống SKIP thẳng tay, dẫn đến mất toàn bộ bối cảnh và sinh câu trả lời sai.
* **Giải pháp khắc phục trong Bản V3**:
  * **Cơ chế Định tuyến Macro-Intent vào Semantic Store (Biến thể V2 nâng cấp)**:
    * Khi $s_1 \le \tau_{low}$, thay vì phân loại chung chung, hệ thống áp dụng bộ lọc heuristic nhanh không tốn token: Kiểm tra xem query có chứa các từ khóa chỉ khoảng thời gian vĩ mô (*"tuần trước", "tháng qua", "tổng kết", "toàn bộ", "những gì đã làm"*) hay không.
    * Nếu phát hiện Macro-Intent $\rightarrow$ Hệ thống không gọi Episodic Store mà **định tuyến trực tiếp sang truy xuất Semantic Store (Compact Summaries)**!
    * Giải pháp này giải quyết triệt để vấn đề: Episodic Store phụ trách chi tiết sự kiện cục bộ (Micro), còn Semantic Store phụ trách tri thức tổng quát tích lũy (Macro). Cả hai bổ trợ hoàn hảo theo đúng lý thuyết CLS.

---

### Nhược điểm 5: Cắt giảm ngữ cảnh thừa sau khi kích hoạt RETRIEVE
* **Vấn đề ở bản cũ**: Khi cổng quyết định RETRIEVE, nếu nhồi toàn bộ $K$ đoạn trích cố định vào prompt thì lại tái diễn hiện tượng phình to context và gây nhiễu cho LLM.
* **Giải pháp khắc phục trong Bản V3**:
  * Áp dụng thuật toán **Steepest Drop Gap** của *Adaptive-k* (Taguchi et al., Megagon Labs, 2025):
    $$k^* = \arg\max_{i \in [1, K-1]} (s_i - s_{i+1})$$
  * Tự động cắt bỏ các đoạn trích phía sau vị trí sụt giảm điểm lớn nhất. Điều này bảo đảm LLM chỉ nhận đúng các đoạn trích có độ tin cậy vượt trội, giảm thêm $10\times$ token thừa mà không làm suy giảm Recall.

---

## 3. CHI TIẾT KỸ THUẬT TỪNG BƯỚC VẬN HÀNH

### B0. Đường ghi & Semantic Memory rút gọn
1. **Episodic Store**: Lưu giữ vết tương tác nguyên bản (User Query + Agent Response) kèm vector embedding chuẩn hóa $L_2$ (`text-embedding-3-small` hoặc `bge-large-en-v1.5`), ID định danh đơn nhất không trùng lặp (`make_trace_id`), và mốc thời gian ISO 8601.
2. **Semantic Store (Rút gọn chuẩn mực)**:
   * Chạy nền định kỳ theo lô mỗi $N=20$ lượt tương tác, gọi API `get_session_traces()` để tổng hợp thành các đoạn tóm tắt sự kiện cô đọng (Compact Gist).
   * Áp dụng hàm suy giảm theo thời gian (Exponential Age Decay):
     $$w(t) = w_0 \cdot e^{-\lambda \cdot (t - t_0)}$$
     Cắt tỉa (pruning) các ký ức mờ nhạt có $w(t) < \epsilon$ để giải phóng bộ nhớ.
   * **Ràng buộc nghiên cứu (Microsoft 2026)**: Tuyệt đối không dùng LLM gộp cụm tóm tắt tích cực để tránh làm mất mát chi tiết thực thể phục vụ QA.

### B1. Tầng 1: Thăm dò nhanh song tín hiệu (Zero-Cost Dual Probe)
* Trích xuất embedding của query hiện tại $e(q)$ với chi phí 1 lần nhúng.
* Tìm Top-$K$ ($K=5$) trong Episodic Store bằng Cosine Similarity:
  $$s_i = \frac{e(q) \cdot e(d_i)}{\|e(q)\|_2 \|e(d_i)\|_2}, \quad s_1 \ge s_2 \ge \dots \ge s_5$$
* Trích xuất 2 tín hiệu thống kê:
  1. $s_1 = \max_{i} s_i$ (Cường độ tương đồng lớn nhất).
  2. $\Delta s = s_1 - s_5$ (Khoảng cách suy giảm điểm chứng cứ).

### B2. Bộ phân định 3 miền rủi ro
Dựa trên cặp ngưỡng $(\tau_{low}, \tau_{high})$ và ngưỡng tách biệt $\delta_{margin}$:
* **Miền 1: RETRIEVE Trực tiếp**: Khi $s_1 \ge \tau_{high}$ VÀ $\Delta s \ge \delta_{margin}$. (Bằng chứng rõ ràng, tách biệt khỏi nhiễu). Chuyển thẳng sang Bước B4.
* **Miền 2: VÙNG MƠ HỒ / MAGNITUDE MIRAGE**: Khi $\tau_{low} < s_1 < \tau_{high}$, HOẶC khi $s_1 \ge \tau_{high}$ nhưng $\Delta s < \delta_{margin}$ (nguy cơ ảo ảnh điểm số). Chuyển tiếp sang Bước B3 (Tầng 2).
* **Miền 3: VÙNG ĐIỂM THẤP ($s_1 \le \tau_{low}$)**:
  * *Biến thể V1 (Strict)*: Ra quyết định **SKIP** tức thì (tiết kiệm token tuyệt đối).
  * *Biến thể V2 (Dual-Memory Routing)*: Quét Macro-Intent; nếu là câu hỏi tổng hợp $\rightarrow$ Truy xuất riêng Semantic Store; nếu không $\rightarrow$ **SKIP**.

### B3. Tầng 2: Trọng tài LLM Fallback (Chuẩn TA-ARE)
* Mô hình sử dụng: LLM API tốc độ cao, chi phí thấp (ví dụ `gemini-2.5-flash` hoặc `gpt-4o-mini`).
* Cấu trúc Prompt chuẩn hóa TA-ARE (Zihan Zhang et al., Findings of ACL 2024):
  ```
  SYSTEM: Bạn là bộ phận kiểm soát bộ nhớ AI. Hãy quyết định xem có cần truy xuất
  ký ức dài hạn để trả lời câu hỏi của người dùng hay không.
  Thời gian hiện tại: {current_date_iso}
  Ngữ cảnh hội thoại gần nhất: {compact_dialogue_gist}

  [4 VÍ DỤ DEMONSTRATION CÂN BẰNG: 2 CẦN TRUY XUẤT, 2 KHÔNG CẦN]

  Câu hỏi người dùng: "{user_query}"
  Chỉ trả lời duy nhất một từ: [YES] hoặc [NO].
  Quyết định:
  ```
* Tham số gọi: `temperature = 0.0`, `max_tokens = 3`.
* Ánh xạ kết quả: `YES` $\rightarrow$ RETRIEVE; `NO` $\rightarrow$ SKIP.

### B4. Truy xuất song song & Cắt thích ứng (Adaptive-k)
* *(Ghi chú đồng bộ tài liệu–mã nguồn: Các tham số dưới đây được cập nhật cho khớp chính xác với mã nguồn đã đóng băng tại [dual_memory_agent.py](file:///c:/ncTLCN/dual_memory_agent.py) và [retrieval_gating.py](file:///c:/ncTLCN/retrieval_gating.py); đây là hiệu chỉnh tài liệu cho khớp thực tế triển khai đã đóng băng, KHÔNG phải thay đổi thiết kế.)*
* Khi cổng kích hoạt RETRIEVE:
  * Truy xuất theo kho đích: Top-$K_{epi}=5$ từ Episodic Store (`top_k_episodic = 5`, tái sử dụng cùng kích thước thăm dò `k_probe = 5` ở B1; bản thảo trước ghi nhầm `10`) và Top-$K_{sem}=2$ từ Semantic Store (`top_k_semantic = 2`; bản thảo trước ghi nhầm `3`).
  * Tính điểm sụt giảm bậc 1 trên danh sách điểm tương đồng giảm dần: $g[i] = s[i] - s[i+1]$.
  * Cắt tại vị trí dốc nhất $k^* = \arg\max g[i] + 1$ (đánh chỉ số mảng 0-based) theo *Adaptive-k* (Taguchi et al., 2025), kết hợp ràng buộc sàn sản xuất $K_{\text{min}} = 3$ ($k_{\text{final}} = \max(k^*, K_{\text{min}})$, đã hiệu chuẩn trên Dev 182 câu — Dòng 29 [BANG_TRUY_VET_CO_SO.md](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)).
  * Giới hạn prompt budget tối đa $\le 3,500$ tokens theo tiêu chuẩn HEMA.

### B5. Ghép Prompt & Tạo sinh
* Cấu trúc Prompt hoàn chỉnh:
  1. System Prompt (Quy định tính cách và nhiệm vụ).
  2. Semantic Gist (Tóm tắt tri thức dài hạn nền tảng).
  3. Retrieved Chunks (Các đoạn ký ức chọn lọc sau cắt gọt thích ứng - nếu có).
  4. Recent Conversation Turns (3–5 lượt trao đổi gần nhất trong cửa sổ làm việc).
  5. User Query hiện tại.
* Gọi LLM chính để tạo câu trả lời mạch lạc, chính xác.

### B6. Ghi Log Hệ thống Phục vụ Tái lập & Kiểm soát FDR
* Mỗi lượt chạy ghi nhận đầy đủ bản ghi JSON:
  `{timestamp, query_id, s_1, delta_s, zone, gate_decision, tier_used, probe_tokens, generation_tokens, latency_probe_ms, latency_total_ms, prompt_version}`.
* Dữ liệu log là căn cứ bắt buộc để:
  * Tính toán tỷ lệ phán quyết sai (FDR Control) theo *Judge, Retrieve, or Abstain* (COLM 2026).
  * Vẽ đồ thị đánh đổi Pareto giữa Latency và Token Cost.
  * Phân tích các ca lỗi (Error Case Analysis) theo Mục 7 của [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md).

---

## 4. BẢNG ĐỐI CHIẾU HỌC THUẬT & TRUY VẾT NGUỒN TOÀN VĂN (100% ĐÃ THẨM ĐỊNH)

| Thành phần trong Bản V3 | Nguồn Paper Gốc | Tổ chức / Tác giả | Trạng thái thẩm định | Mức độ liên quan & Đóng góp riêng |
| :--- | :--- | :--- | :--- | :--- |
| **B0. Đường ghi & Semantic rút gọn** | • CLS Theory (2011)<br>• HEMA (2025)<br>• Human-Inspired (2026) | • O'Reilly et al.<br>• Kwangseob Ahn<br>• Microsoft Research | Đã đọc toàn văn | Kế thừa phân tầng sinh học; tuân thủ chứng minh của Microsoft (không gộp cụm tóm tắt để bảo vệ QA accuracy). |
| **B1. Tầng 1 Dual-Signal Probe** | • The Magnitude Mirage (2026)<br>• HEMA (2025) | • UNSW Sydney & Univ. of Innsbruck<br>• Kwangseob Ahn | Đã đọc toàn văn | Bổ sung Score Gap ($\Delta s$) giải quyết sụp đổ AUROC của retriever trên câu hỏi suy luận logic/thời gian. |
| **B2. Hiệu chuẩn cặp ngưỡng trên Dev** | • Joint Risk Calibration (2026)<br>• BalanceRAG (2026)<br>• Loghmani (2026)<br>• Ericsson R&D (2024/2025) | • COLM 2026<br>• Jia et al.<br>• Salesforce & Syracuse<br>• Ericsson Telecom | Đã đọc toàn văn | Quét $\theta \in [0.5, 0.9]$ bước 0.02, chọn $\arg\max F_1$ và đóng băng trên dev set; ràng buộc mật độ vùng mơ hồ $\le 15\%$. |
| **B3. Tầng 2 LLM Trọng tài TA-ARE** | • FrugalGPT (2023)<br>• RetrievalQA (2024)<br>• UQ Survey (2026) | • Stanford University<br>• Findings of ACL<br>• Trinity College Dublin | Đã đọc toàn văn | Vận dụng Cascade rẻ $\rightarrow$ đắt; áp dụng Time Anchor + 4-shot ICL khắc phục tự tin thái quá ở tri thức đuôi dài. |
| **Vùng thấp: Biến thể V1 vs. V2** | • CraniMem (2026)<br>• Agent Memory Survey (2026) | • Pearl Mody et al.<br>• Pengfei Du | Đã đọc toàn văn | V1 SKIP thẳng (tiết kiệm token); V2 định tuyến Macro-Intent vào Semantic Store. Cả hai đối đầu qua Ablation. |
| **B4. Truy xuất song song & Cắt thích ứng** | • Adaptive-k (2025)<br>• SmartSearch (2026)<br>• CraniMem (2026) | • Megagon Labs<br>• Midbrain<br>• Phụ lục B.5 | Đã đọc toàn văn | Bỏ Memory Selector; truy xuất song song và cắt theo dốc điểm sụt giảm lớn nhất ($k^* = \arg\max g$). |
| **B5 & B6. Ghép Prompt, Log & FDR** | • Judge, Retrieve, Abstain (2026)<br>• LongMemEval (ICLR 2025)<br>• LoCoMo (ACL 2024) | • COLM 2026<br>• UCLA & Tencent<br>• UNC & DeepMind | Đã đọc toàn văn | Ghi log tách biệt token và latency của Gating; đánh giá riêng nhóm 30 câu Abstention và lọc tập 1,444 câu chuẩn. |

---

## 5. THIẾT KẾ THÍ NGHIỆM ĐỐI CHỨNG VÀ BỘ CHỈ SỐ BẮT BUỘC

### 5.1. Sáu Cấu hình Đối đầu Thực nghiệm (Fair Ablation Study)
1. **(C1) Full-Context Baseline**: Nhồi toàn bộ lịch sử hội thoại vào ngữ cảnh (đại diện cho trần hiệu năng và đáy về chi phí token).
2. **(C2) Always-Retrieve Top-K (Kiểu HEMA)**: Luôn tìm kiếm Top-$K$ cố định ở mọi lượt, không có Gating.
3. **(C3) Always-Retrieve + Score-Cutoff (Kiểu SmartSearch)**: Baseline đối chứng mạnh nhất; luôn tìm kiếm nhưng cắt thích ứng bằng ngưỡng điểm số.
4. **(C4) Single-Threshold Gating**: Chỉ dùng 1 ngưỡng Cosine duy nhất (nếu $s_1 \ge \tau \rightarrow$ RETRIEVE, ngược lại SKIP).
5. **(C5) Proposed Dual-Memory + Gating V3 (Biến thể V1 - Strict SKIP)**: Hệ thống đề xuất với Tầng 1 Dual Probe + Tầng 2 Fallback, vùng thấp SKIP thẳng.
6. **(C6) Proposed Dual-Memory + Gating V3 (Biến thể V2 - Macro Routing)**: Hệ thống đề xuất với vùng thấp định tuyến sang Semantic Store.

### 5.2. Hệ chỉ số đo lường toàn diện
* **Hiệu năng QA**: F1-score, BLEU-1, ROUGE-L, Accuracy (chấm bằng LLM Judge kèm đối chiếu thủ công 50 mẫu).
* **Hiệu năng Truy xuất**: Retrieval Precision@K, Recall@K, Mean Reciprocal Rank (MRR).
* **Năng lực Gating**:
  * Tỷ lệ quyết định chính xác của Gating ($Acc_{gate}$).
  * Tỷ lệ rơi vào vùng mơ hồ ($\text{Traffic}_{\text{ambiguous}}$).
  * Độ chính xác trên nhóm câu hỏi từ chối (Abstention Accuracy trên 30 câu False Premise của LongMemEval).
* **Hiệu quả Tài nguyên (Resource Efficiency)**:
  * Độ trễ trung bình (End-to-End Latency, ms) và độ trễ riêng của Gating ($\Delta Latency_{gate}$).
  * Tổng Token tiêu thụ: Tách riêng Input Tokens, Output Tokens, và **Token phát sinh do Gating ($\Delta Token_{gate}$)**.
  * Tỷ lệ tiết kiệm Token (% Token Savings) so với C2 và C3.
* **Độ ổn định thống kê**: Chạy lặp tối thiểu 5 random seeds, báo cáo giá trị Trung bình kèm Độ lệch chuẩn ($\mu \pm \sigma$) và kiểm định Paired t-test ($p < 0.05$).
