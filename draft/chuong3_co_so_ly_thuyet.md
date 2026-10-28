# CHƯƠNG 3: CƠ SỞ LÝ THUYẾT VÀ KIẾN TRÚC ĐỀ XUẤT

Chương này trình bày toàn diện nền tảng lý thuyết khoa học và thiết kế kiến trúc kỹ thuật của hệ thống đề tài. Mọi quyết định thiết kế từ cấu trúc lưu trữ bộ nhớ kép đến cơ chế kiểm soát truy xuất hai tầng (Dual-Signal Cascade Retrieval Gating) đều được xây dựng dựa trên các công trình nghiên cứu đã được thẩm định toàn văn, có truy vết nguồn gốc minh bạch trong Bảng truy vết cơ sở ([BANG_TRUY_VET_CO_SO.md](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)) và tuân thủ nghiêm ngặt 11 quy tắc nghiên cứu học thuật của đề tài.

---

## 3.1. CƠ SỞ KHOA HỌC VÀ LÝ THUYẾT NỀN TẢNG

### 3.1.1. Thuyết Hệ thống Học tập Bổ sung (Complementary Learning Systems - CLS Theory)
Trong khoa học thần kinh nhận thức, não bộ con người giải quyết bài toán mâu thuẫn giữa độ ổn định và tính khả biến (*Stability-Plasticity Dilemma*) thông qua sự phối hợp nhịp nhàng giữa hai hệ thống học tập bổ sung (McClelland et al., 1995; O'Reilly et al., *Cognitive Science*, 2011; truy vết cơ sở: Dòng 32):

* **Hải mã (Hippocampus):** Đóng vai trò là hệ thống học nhanh (*rapid one-shot learning*). Hải mã mã hóa các sự kiện tương tác rời rạc, tức thời vào các dấu vết trí nhớ độc lập thông qua cơ chế phân tách mẫu (*pattern separation*). Nhờ đó, não bộ có thể ghi nhớ ngay lập tức một sự kiện mới xảy ra mà không làm xáo trộn hoặc xóa bỏ các ký ức cũ (ngăn chặn hiện tượng can nhiễu thảm họa - *catastrophic interference*).
* **Vỏ não mới (Neocortex):** Đóng vai trò là hệ thống học chậm (*slow interleaved learning*). Vỏ não mới không ghi nhận chi tiết cơ học của từng sự kiện đơn lẻ mà tích lũy dần dần các cấu trúc thống kê, tri thức ngữ nghĩa và quy luật tổng quát. Quá trình này diễn ra thông qua sự củng cố lặp đi lặp lại (*memory consolidation*) từ các trải nghiệm được phát lại từ hải mã.

**Ánh xạ vào kiến trúc AI Agent:** Đề tài vận dụng trực tiếp nguyên lý CLS để phân tách hệ thống bộ nhớ thành hai kho lưu trữ chuyên biệt:
1. **Episodic Store (mô phỏng Hải mã):** Lưu trữ toàn văn các vết tương tác hội thoại nguyên bản (*verbatim interaction chunks*) kèm vector nhúng và mốc thời gian, phục vụ việc tra cứu chính xác từng sự kiện chi tiết.
2. **Semantic Store (mô phỏng Vỏ não mới):** Lưu trữ các bản tóm tắt tri thức cô đọng (*compact gists*) được tổng hợp định kỳ từ các chuỗi hội thoại, phục vụ việc định hướng ngữ cảnh dài hạn và trả lời các câu hỏi tổng hợp vĩ mô.

### 3.1.2. Hiện tượng "Ảo ảnh độ lớn điểm số" (The Magnitude Mirage)
Trong các hệ thống RAG truyền thống, quyết định truy xuất thường phụ thuộc hoàn toàn vào một đại lượng vô hướng duy nhất: điểm tương đồng Cosine cực đại ($s_1 = \max_{i} s_i$). Tuy nhiên, công trình nghiên cứu đột phá của Jamie Holdcroft et al. (*The Magnitude Mirage: Rethinking Confidence for Reasoning-Intensive Retrieval*, arXiv:2609.15578, 09/2026; truy vết cơ sở: Dòng 10) trên 11 kiến trúc retriever tiên tiến đã chứng minh một phát hiện đáng báo động:
* **Sự sụp đổ của điểm Cosine tuyệt đối:** Trên các tác vụ đòi hỏi suy luận logic phức tạp (tập dữ liệu BRIGHT) hoặc biến đổi theo dòng thời gian (tập dữ liệu TEMPO), năng lực phân định độ tin cậy (AUROC) của điểm $s_1$ bị sụp đổ hoàn toàn về mức ngẫu nhiên ($0.52 - 0.58$).
* **Cơ chế gây lỗi:** Retriever dày đặc (*Dense Bi-Encoder*) có xu hướng gán điểm tương đồng rất cao ($s_1 \ge 0.85$) cho các đoạn văn bản có độ trùng lặp từ vựng bề mặt cao với câu hỏi, nhưng hoàn toàn sai lệch về mối quan hệ nhân quả hoặc mốc thời gian. 

**Giải pháp đề xuất của đề tài:** Để khắc phục bẫy "ảo ảnh độ lớn điểm số" mà không phát sinh thêm chi phí gọi mô hình ngôn ngữ lớn, đề tài thiết kế cơ chế **Zero-Cost Dual Probe**: trích xuất đồng thời tín hiệu cường độ cực đại ($s_1$) và tín hiệu khoảng cách phân bố điểm chứng cứ (**Score Gap $\Delta s = s_1 - s_k$** với $k=5$). Nếu $s_1$ cao nhưng $\Delta s$ quá nhỏ (phân bố điểm phẳng, không có tài liệu nào vượt trội), hệ thống nhận diện đây là nguy cơ Magnitude Mirage và tự động giáng cấp truy vấn sang Tầng 2 để thẩm định lại bằng ngôn ngữ.

### 3.1.3. Nguyên lý Cascade chi phí thấp đến cao (Cost-Effective Cascading)
Theo nghiên cứu kinh điển về FrugalGPT (Lingjiao Chen, Matei Zaharia, James Zou - Stanford University, 2023; truy vết cơ sở: Dòng 3) và lý thuyết Hiệu chuẩn rủi ro chung (*Joint Risk Calibration*, Badshah et al., COLM 2026; truy vết cơ sở: Dòng 2):
* Việc gọi các mô hình LLM đắt đỏ cho mọi yêu cầu kiểm tra là một sự lãng phí tài nguyên cực kỳ lớn. Một hệ thống cascade hiệu quả phải sắp xếp các bộ lọc theo thứ tự chi phí tăng dần: giải quyết tối đa các trường hợp rõ ràng bằng bộ lọc rẻ tiền trước, và chỉ chuyển tiếp các trường hợp thực sự mơ hồ lên mô hình đắt tiền phía sau.
* **Vận dụng trong đề tài:** Cơ chế Retrieval Gating hai tầng biến chi phí kiểm soát truy xuất từ $O(\text{mọi lượt})$ thành $O(\text{lượt mơ hồ})$. Tầng 1 sử dụng phép tính Cosine trên vector store (chi phí **0 token**, độ trễ $5–15$ ms) để giải quyết dứt điểm $\ge 85\%$ số truy vấn; chỉ có $\le 15\%$ số truy vấn rơi vào vùng cận ngưỡng mơ hồ mới kích hoạt Trọng tài LLM ở Tầng 2.

### 3.1.4. Cơ chế Cắt gọt thích ứng (Adaptive-k Context Truncation)
Sau khi cổng kích hoạt quyết định RETRIEVE, việc nhồi cố định toàn bộ $K=5$ đoạn trích vào ngữ cảnh thường gây lãng phí token và làm loãng sự tập trung của LLM. Nghiên cứu của Taguchi et al. (*Adaptive-k: Efficient Context Selection for Long-Context QA: No Tuning, No Iteration, Just Adaptive-k*, Megagon Labs & University of Notre Dame, EMNLP 2025; truy vết cơ sở: Dòng 11) chỉ ra rằng:
* Thay vì cắt theo ngưỡng điểm cố định (vốn phụ thuộc mạnh vào từng mô hình embedding), việc cắt theo **vị trí sụt giảm điểm dốc nhất (Steepest Drop Gap)** giữa các đoạn trích kế tiếp nhau:
  $$k^* = \arg\max_{i \in [0, n-2]} (s_i - s_{i+1}) + 1$$
  cho phép tự động phân tách nhóm tài liệu chứa bằng chứng thực sự khỏi nhóm tài liệu nhiễu phía sau một cách thích ứng và không cần tinh chỉnh tham số.

---

## 3.2. THIẾT KẾ KIẾN TRÚC TỔNG THỂ HỆ THỐNG V3

Kiến trúc tổng thể của hệ thống được thiết kế theo mô hình hai chiều phân lập nghiêm ngặt: **Đường Ghi (Write-Path)** chịu trách nhiệm tích lũy và quản trị vòng đời bộ nhớ; **Đường Đọc (Read-Path)** điều phối truy xuất và cắt gọt ngữ cảnh tối ưu:

```
══════════════════════════════════════════════════════════════════════════════════
ĐƯỜNG GHI (WRITE-PATH: LƯỢT HỘI THOẠI MỚI)
══════════════════════════════════════════════════════════════════════════════════
    User / Assistant Turn
         │
         ├──> [B0.1] Mã hóa L2 + Metadata Idempotent (Trace ID, Timestamp ISO)
         │          │
         │          ▼
         │   ┌────────────────────────────────────────────────────────┐
         │   │ EPISODIC STORE (Hải mã - Học nhanh / CLS)             │
         │   │ • Lưu trữ verbatim chunks (ChromaDB / FAISS)           │
         │   │ • Phân tách mẫu, lưu trữ sự kiện rời rạc               │
         │   └──────────────────────────┬─────────────────────────────┘
         │                              │ (Chạy nền định kỳ mỗi N=10 lượt)
         │                              ▼
         └──> [B0.2] BATCH CONSOLIDATION RÚT GỌN (Gọi LLM nền)
                     │
                     ▼
             ┌────────────────────────────────────────────────────────┐
             │ SEMANTIC STORE (Vỏ não mới - Học chậm / CLS)          │
             │ • Lưu trữ SemanticGist (tóm tắt sự kiện cô đọng)       │
             │ • Tự động tạo Summary-of-Summaries (SoS) chống trôi dạt│
             │ • Suy giảm thời gian e^-λt & Cắt tỉa (HEMA / MS 2026)  │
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
              │               │                   │ (K_min = 3)   │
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

### 3.2.1. Thiết kế Đường Ghi và Quản trị Bộ nhớ kép (Write-Path)
1. **Quản trị Episodic Store (Bộ nhớ sự kiện):**
   * Mỗi lượt hội thoại mới bao gồm cặp câu hỏi - câu trả lời được đóng gói vào một đối tượng bản ghi `TraceRecord` chuẩn hóa.
   * Bản ghi được gán định danh đơn nhất không trùng lặp `trace_id` (kết hợp băm nội dung và mốc thời gian ISO 8601), vector nhúng ngữ nghĩa $e(d) \in \mathbb{R}^{384}$ chuẩn hóa độ dài Euclidean ($L_2$-normalized), và được lưu trữ vào cơ sở dữ liệu vector ChromaDB (kèm backend FAISS đối chứng).
   * Cơ chế dọn dẹp theo mốc thời gian `prune_before_timestamp(cutoff_iso)` cho phép loại bỏ các bản ghi quá hạn khi cần thiết (truy vết cơ sở: Dòng 18).
2. **Quản trị Semantic Store rút gọn chuẩn mực (Bộ nhớ ngữ nghĩa):**
   * Tuân thủ nghiêm ngặt Mục 1 trong Quy tắc nghiên cứu, Semantic Store chỉ hiện thực hóa cơ chế rút gọn chuẩn mực nhằm phục vụ đối sánh kiến trúc, không tự ý mở rộng sang các giải thuật gộp cụm phức tạp.
   * **Cơ chế gom lô định kỳ (Batch Summarization):** Định kỳ mỗi $N = 10$ lượt tương tác mới, hệ thống kích hoạt tiến trình chạy nền gọi LLM để tóm tắt các sự kiện nổi bật thành một bản ghi ngữ nghĩa cô đọng (`SemanticGist`).
   * **Cấu trúc Summary-of-Summaries (SoS):** Khi số lượng Gist tích lũy đạt ngưỡng $M = 4$, hệ thống tự động tổng hợp thành một bản tóm tắt cấp cao hơn nhằm ngăn chặn hiện tượng trôi dạt ngữ cảnh (*context drift*) theo khuyến nghị của HEMA (Ahn, 2025; truy vết cơ sở: Dòng 8).
   * **Hàm suy giảm thời gian (Exponential Age Decay):** Điểm nổi bật của mỗi bản tóm tắt suy giảm theo quy luật hàm mũ:
     $$w(t) = w_0 \cdot e^{-\lambda \cdot \Delta t}$$
     với $w_0$ là trọng số ban đầu, $\lambda$ là tốc độ suy giảm theo thời gian, và $\Delta t$ là khoảng cách thời gian kể từ lần cập nhật gần nhất. Các bản ghi có $w(t)$ rơi xuống dưới ngưỡng $\epsilon_{\text{prune}} = 0.15$ sẽ được đưa vào diện cắt tỉa.
   * **Cảnh báo bắt buộc từ Microsoft Research (05/2026):** Hệ thống **tuyệt đối không áp dụng cơ chế gộp cụm tóm tắt tích cực (aggressive merge consolidation)**. Nghiên cứu của Kerestecioglu et al. (Microsoft Research, 2026; truy vết cơ sở: Dòng 8) đã chỉ ra rằng việc gộp cụm liên tục sẽ làm biến dạng các chi tiết thực thể cụ thể và khiến độ chính xác hỏi đáp QA sụt giảm nghiêm trọng từ 77% xuống 48%.

---

## 3.3. MODULE RETRIEVAL GATING HAI TẦNG (DUAL-SIGNAL CASCADE GATING)

Module Retrieval Gating ở đường đọc (Read-Path) là đóng góp khoa học trọng tâm của đề tài, được vận hành tuần tự qua 4 bước kỹ thuật:

### 3.3.1. Tầng 1: Thăm dò nhanh song tín hiệu (Zero-Cost Dual Probe)
Khi nhận câu hỏi $q$ từ người dùng, hệ thống mã hóa $q$ thành vector nhúng $e(q)$ và thực hiện tìm kiếm Top-$K$ ($K=5$) đoạn trích có độ tương đồng Cosine cao nhất trong Episodic Store:
$$s_i = \cos(e(q), e(d_i)) = \frac{e(q) \cdot e(d_i)}{\|e(q)\|_2 \|e(d_i)\|_2}, \quad s_1 \ge s_2 \ge \dots \ge s_5$$
Thay vì chỉ lấy một điểm số duy nhất, Tầng 1 đồng thời trích xuất **hai tín hiệu thống kê bổ trợ**:
1. **Cường độ tương đồng cực đại ($s_1 = \max_{i} s_i$):** Đo lường mức độ trùng khớp ngữ nghĩa bề mặt của đoạn trích liên quan nhất.
2. **Khoảng cách phân bố điểm chứng cứ (Score Gap $\Delta s = s_1 - s_5$):** Đo lường mức độ dốc (độ nhọn) của phân bố điểm số giữa đoạn trích đầu tiên và đoạn trích thứ 5.
* **Chi phí vận hành:** Toàn bộ bước này chỉ sử dụng phép nhân ma trận trên vector store cục bộ, tiêu tốn **đúng 0 token LLM** và có độ trễ cực nhanh chỉ **$5 - 15$ ms**.

### 3.3.2. Bộ phân định 3 miền rủi ro và Cơ chế phòng chống Magnitude Mirage
Dựa trên bộ ba tham số đóng băng được tối ưu hóa trên tập Dev: ngưỡng dưới $\tau_{\text{low}} = 0.44$, ngưỡng trên $\tau_{\text{high}} = 0.48$ và biên phân kỳ $\delta_{\text{margin}} = 0.02$, Tầng 1 phân chia không gian câu hỏi thành ba miền quyết định:

1. **Miền 1: RETRIEVE Trực tiếp (High-Confidence Zone):**
   * **Điều kiện:** $s_1 \ge \tau_{\text{high}} \; (0.48)$ **VÀ** $\Delta s \ge \delta_{\text{margin}} \; (0.02)$.
   * **Bản chất logic:** Câu hỏi vừa có điểm tương đồng cao, vừa có khoảng cách điểm vượt trội so với các đoạn trích nhiễu phía sau (phân bố điểm có đỉnh nhọn rõ rệt). Hệ thống khẳng định độ tin cậy cao, ra quyết định `RETRIEVE` ngay lập tức mà không cần gọi LLM Trọng tài (chi phí 0 token).
2. **Miền 2: VÙNG MƠ HỒ VÀ PHÒNG CHỐNG MAGNITUDE MIRAGE (Ambiguous & Mirage Zone):**
   * **Điều kiện kích hoạt:**
     $$\tau_{\text{low}} < s_1 < \tau_{\text{high}} \quad (0.44 < s_1 < 0.48)$$
     $$\text{HOẶC} \quad \left(s_1 \ge \tau_{\text{high}} \quad \text{nhưng} \quad \Delta s < \delta_{\text{margin}}\right)$$
   * **Bản chất logic:** 
     * Trường hợp thứ nhất đại diện cho các câu hỏi cận ngưỡng mơ hồ (*near-threshold*), nơi bằng chứng chưa đủ mạnh để khẳng định cần truy xuất hay không.
     * Trường hợp thứ hai là cơ chế phòng chống **The Magnitude Mirage**: mặc dù điểm số rất cao ($s_1 \ge 0.48$), nhưng phân bố điểm lại phẳng lì ($\Delta s < 0.02$, nghĩa là đoạn trích thứ 5 cũng có điểm cao xấp xỉ đoạn trích thứ nhất). Điều này cảnh báo retriever đang bị đánh lừa bởi các từ khóa lặp lại bề mặt trong câu hỏi suy luận logic hoặc biến đổi thời gian.
   * **Hành động:** Hệ thống tự động chuyển tiếp truy vấn sang **Tầng 2 (LLM Trọng tài TA-ARE)** để thẩm định ngữ nghĩa chuyên sâu.
3. **Miền 3: VÙNG ĐIỂM THẤP (Low-Confidence Zone - $s_1 \le \tau_{\text{low}} = 0.44$):**
   * **Biến thể V1 (Strict SKIP):** Ra quyết định `SKIP` tức thì, triệt để không truy xuất bộ nhớ dài hạn, dựa trên giả định rằng các câu hỏi điểm thấp là hội thoại xã giao hoặc thuộc về tri thức tham số nội tại của LLM.
   * **Biến thể V2 (Macro-Intent Routing):** Bổ sung bộ lọc từ khóa định tuyến ý định vĩ mô. Nếu câu hỏi chứa các từ khóa tổng quan (như *"overall"*, *"summary"*, *"all discussions"*), hệ thống kích hoạt truy xuất riêng vào Semantic Store thay vì bỏ qua toàn bộ (truy vết cơ sở: Dòng 20).

### 3.3.3. Tầng 2: Trọng tài LLM thích ứng thời gian (TA-ARE Arbitrator)
Khi một truy vấn bị rơi vào Miền 2, hệ thống kích hoạt mô hình ngôn ngữ lớn siêu nhẹ (`gemini-3.5-flash-lite`, gọi trực tiếp qua Google Cloud API chính thức) đóng vai trò Trọng tài phân định nhị phân.

Nhằm giải quyết triệt để vấn đề tự tin thái quá (*overconfidence*) của LLM khi hỏi trực tiếp Yes/No (RetrievalQA, Zhang et al., ACL 2024; truy vết cơ sở: Dòng 14), đề tài thiết kế cấu trúc prompt chuẩn hóa **TA-ARE (Time-Aware Arbitrator with Balanced In-Context Learning)**:
* **Mốc tham chiếu thời gian (Temporal Anchor):** Đưa mốc ngày giờ hiện tại của phiên hội thoại vào đầu prompt giúp Trọng tài phân biệt câu hỏi đang ám chỉ sự kiện trong quá khứ hay sự kiện hiện hành.
* **Ngữ cảnh tóm tắt ngắn (Dialogue Gist):** Chỉ cung cấp 1 câu tóm tắt chủ đề hội thoại gần nhất, **tuyệt đối không nhồi bất kỳ đoạn trích tài liệu dài nào vào prompt Trọng tài** nhằm giữ kích thước prompt luôn $\le 180$ tokens.
* **4 mẫu ví dụ cân bằng (Balanced 4-shot ICL):** Cung cấp đúng 2 ví dụ cần truy xuất (`YES`) và 2 ví dụ không cần truy xuất (`NO`) bao quát các dạng câu hỏi khác nhau.
* **Cấu hình suy luận tất định:** Khóa cứng `temperature = 0.0` và `max_output_tokens = 3`. Trọng tài chỉ được phép xuất ra duy nhất một từ nhị phân: `[YES]` (cần truy xuất $\implies$ `RETRIEVE`) hoặc `[NO]` (không cần truy xuất $\implies$ `SKIP`).

### 3.3.4. Cải tiến giải thuật cắt gọt Adaptive-k có ràng buộc sàn ($K_{\text{min}}=3$)
Khi quyết định Gating là `RETRIEVE`, thay vì đưa toàn bộ $K=5$ đoạn trích vào prompt của mô hình tạo sinh, hệ thống kích hoạt thuật toán cắt tỉa thích ứng.

**Phát hiện bẫy cắt tỉa quá mức (Over-pruning Trap) trong không gian hẹp:**
* Giải thuật Adaptive-k nguyên bản (Taguchi et al., 2025) được thiết kế cho bài toán Open-domain RAG lấy ra $K = 50 - 100$ tài liệu. 
* Tuy nhiên, trong không gian bộ nhớ hẹp của AI Agent ($K=5$), đoạn trích đầu tiên $s_0$ (chứa từ khóa bề mặt trùng khớp trực tiếp) thường có điểm số rất cao (ví dụ $0.65$), trong khi đoạn trích thứ hai $s_1$ (chứa manh mối bổ trợ thứ hai cho suy luận đa bước multi-hop hoặc mốc thời gian) có điểm thấp hơn (ví dụ $0.48$).
* Khi đó, khoảng cách $s_0 - s_1 = 0.17$ luôn là khoảng cách lớn nhất trong 4 khoảng cách giữa 5 đoạn trích. Giải thuật không có sàn sẽ luôn chọn $\arg\max = 0 \implies k^* = 1$, vứt bỏ toàn bộ các đoạn trích từ $s_1$ đến $s_4$ (khiến $K_{\text{avg}} \approx 1.01$). Hậu quả thực nghiệm trên phiên bản C5-v1 cũ: các câu hỏi suy luận đa bước (Cat 1) và thời gian (Cat 2) bị bỏ đói ngữ cảnh, độ chính xác sụt giảm nghiêm trọng.

**Công thức giải thuật cải tiến có ràng buộc sàn tối thiểu:**
Để khắc phục triệt để bẫy cắt tỉa quá mức, nghiên cứu bổ sung tham số sàn số lượng đoạn trích tối thiểu $K_{\text{min}} = 3$ (đã được hiệu chuẩn độc lập trên tập Dev tại điểm gập Elbow Point; truy vết cơ sở: Dòng 29):
$$k_{\text{final}} = \max\left(\arg\max_{i \in [0, n-2]}(s_i - s_{i+1}) + 1, \; K_{\text{min}}\right)$$
* Khi $K_{\text{min}} = 3$, giải thuật bảo đảm giữ lại tối thiểu 3 đoạn trích nhằm cung cấp đủ ngữ cảnh cho các tác vụ suy luận đa bước, đồng thời vẫn bảo toàn trọn vẹn tính linh hoạt thích ứng khi cho phép mở rộng lên 4 hoặc 5 đoạn trích nếu các đoạn trích tiếp theo có điểm số cao san sát nhau.

---

## 3.4. TỔNG HỢP VÀ ĐÓNG GÓI LUỒNG THI CÔNG (PROMPT ASSEMBLY & TRACE LOGGING)

### 3.4.1. Quy chuẩn ghép Prompt cho Generator
Sau khi hoàn tất bước kiểm soát truy xuất và cắt gọt ngữ cảnh, hệ thống tổng hợp prompt đầu vào hoàn chỉnh đưa vào mô hình tạo sinh `gemma2:9b`:
1. **Chỉ thị hệ thống (System Prompt):** Định nghĩa vai trò trợ lý cá nhân, bắt buộc áp dụng chỉ thị cứng *"Always respond strictly in English."* nhằm triệt tiêu hoàn toàn biến gây nhiễu mồi ngôn ngữ (Language Priming Confounder; truy vết cơ sở: Dòng 23).
2. **Ký ức ngữ nghĩa nền tảng (Semantic Gist):** Khối tri thức tóm tắt cô đọng đại diện cho các sở thích hoặc đặc điểm lâu dài của người dùng.
3. **Các đoạn ký ức hồi tưởng (Retrieved Memory Segments):** Khối $k_{\text{final}}$ đoạn trích sự kiện từ Episodic Store được gán nhãn rõ ràng theo tiêu đề chuẩn hóa (`### RETRIEVED MEMORY SEGMENTS:`) — khối này hoàn toàn bị lược bỏ nếu quyết định Gating là `SKIP`.
4. **Cửa sổ đối thoại gần nhất (Recent Conversation Turns):** 3 đến 5 lượt trao đổi gần nhất trong phiên hiện tại nhằm bảo đảm tính liền mạch tự nhiên.
5. **Truy vấn người dùng hiện tại (User Query $q$).**

### 3.4.2. Cơ chế ghi log vết quyết định phục vụ tính tái lập (Reproducibility Logging)
Nhằm tuân thủ tuyệt đối Mục 6 trong Quy tắc nghiên cứu, mọi lượt tương tác của hệ thống đều ghi nhận một bản ghi log thô nguyên tử định dạng JSON Lines (.jsonl) lưu trữ đầy đủ các trường thông tin:
* `uid`: Mã định danh duy nhất của câu hỏi trong benchmark.
* `s_1` & `delta_s`: Giá trị thực đo của hai tín hiệu thăm dò Tầng 1.
* `zone`: Miền rủi ro được phân định (`HIGH_CONFIDENCE`, `AMBIGUOUS_FALLBACK`, `MIRAGE_DOWNGRADE`, `LOW_CONFIDENCE`).
* `gate_decision`: Phán quyết cuối cùng của module Gating (`RETRIEVE` hoặc `SKIP`).
* `tier_used`: Tầng ra quyết định (`TIER_1` hoặc `TIER_2_ARBITRATOR`).
* `gating_tokens`: Chi phí token phát sinh của Tầng 2 (nếu có).
* `k_selected`: Số lượng đoạn trích được giữ lại sau khi cắt thích ứng Adaptive-k.
* `prompt_tokens`: Số lượng token đầu vào thực tế nhồi vào LLM Generator.
* `latency_breakdown`: Độ trễ chi tiết bóc tách cho từng khâu (Vector Search, Arbitrator LLM, Context Assembly, Generator Inference).

Toàn bộ dữ liệu log thô này là cơ sở bất biến để phục vụ việc tính toán các độ đo độ chính xác, phân tích đường biên Pareto, đối soát kiểm định thống kê và truy vết khoa học minh bạch trước Hội đồng đánh giá.

