# CHƯƠNG 2. THIẾT KẾ KIẾN TRÚC DUAL-MEMORY VÀ CƠ CHẾ RETRIEVAL GATING V3

## 2.1. Tổng quan Kiến trúc V3

Kiến trúc đề xuất của đề tài (**Kiến trúc V3**) được xây dựng dựa trên chu trình *Write–Manage–Read* [2] kết hợp nguyên lý phân tầng học nhanh–học chậm của Thuyết CLS [3], [4]. Trọng tâm thiết kế của phiên bản V3 là tách bạch hoàn toàn hai luồng xử lý nhằm tránh xung đột giữa tốc độ tiếp nhận thông tin mới và chi phí suy luận khi trả lời:

1. **Đường Ghi (*Write-Path*):** Tiếp nhận lượt hội thoại mới theo thời gian thực, mã hóa vector và lưu trữ nguyên bản vào kho **Episodic Store** (`episodic_memory.py`), đồng thời định kỳ gom lô tóm tắt cô đọng sang kho **Semantic Store** (`semantic_memory.py`).
2. **Đường Đọc (*Read-Path*):** Đóng vai trò **Cổng kiểm soát truy xuất chủ động** (*Retrieval Gating Module*, `retrieval_gating.py`) gồm hai tầng theo nguyên lý *Cascade* [12]: Tầng 1 thăm dò song tín hiệu không tốn token LLM, phân định ba miền rủi ro [13] có bảo vệ chống ảo ảnh điểm số [18]; Tầng 2 kích hoạt Trọng tài LLM siêu nhẹ chuẩn *TA-ARE* [23] đối với các ca mơ hồ; và bước hậu truy xuất cắt ngữ cảnh trước khi ghép prompt gửi vào LLM tạo sinh (`dual_memory_agent.py`).

Toàn bộ luồng dữ liệu giữa hai đường xử lý được mô tả trực quan qua khung sơ đồ chuẩn bị cho `Hình 2.1`.

> `[CHÈN HÌNH 2.1: Sơ đồ tổng thể Kiến trúc Dual-Memory + Retrieval Gating V3 gồm hai khối tách biệt: (Trên) Đường Ghi Write-Path với Episodic Store ChromaDB/FAISS và Batch Consolidation sang Semantic Store; (Dưới) Đường Đọc Read-Path gồm B1 Dual Probe (s1, Δs với k_probe=5), B2 Phân định 3 miền rủi ro, B3 Tầng 2 TA-ARE Arbitrator, B4 Cắt ngữ cảnh Adaptive-k, B5 Ghép prompt <=3.500 tokens và B6 Ghi log JSONL. Nguồn tham chiếu: KIEN_TRUC_V3_VA_CO_SO.md Mục 1 và retrieval_gating.py]`

**Hình 2.1. Sơ đồ tổng thể Kiến trúc Dual-Memory tích hợp Retrieval Gating V3 (Write-Path & Read-Path)**

## 2.2. Đường Ghi (Write-Path): Episodic Store và Semantic Store rút gọn

### 2.2.1. Kho ký ức sự kiện (Episodic Store)
Kho *Episodic Store* đóng vai trò tương đương vùng Hải mã (*Hippocampus*) [3], [4], chịu trách nhiệm ghi nhớ chính xác từng lượt tương tác nguyên bản (*verbatim turns*) nhằm bảo toàn chi tiết thực thể, mốc thời gian và số liệu:
- **Biểu diễn và Chỉ mục:** Mỗi lượt hội thoại (`user` hoặc `assistant`) được đóng gói thành cấu trúc `EpisodicTrace` mang định danh đơn nhất bất biến (*idempotent*) tạo bởi hàm `EpisodicTrace.make_trace_id(session_id, turn_id, role)`, kèm dấu thời gian chuẩn ISO 8601 (`timestamp`). Nội dung văn bản được nhúng thành vector 384 chiều chuẩn hóa $L_2$ bằng mô hình `sentence-transformers/all-MiniLM-L6-v2` và lưu trữ trên cơ sở dữ liệu vector *ChromaDB* (sử dụng chỉ mục *HNSW* với không gian khoảng cách cosine) hoặc *FAISS*.
- **Quản trị vòng đời dữ liệu:** Hỗ trợ công cụ dọn dẹp vết tương tác cũ theo mốc thời gian `prune_before_timestamp(cutoff_iso)`. Do chưa có công trình trực tiếp định lượng ngưỡng thời gian cắt cứng theo chuẩn ISO trong bối cảnh hội thoại dài hạn (Dòng 18 `BANG_TRUY_VET_CO_SO.md`), phương thức này được gắn nhãn **giả thuyết/heuristic tạm thời** phục vụ quản trị dữ liệu thực dụng và chưa đưa vào đánh giá cắt bỏ chính thức của TLCN.

### 2.2.2. Kho ký ức ngữ nghĩa rút gọn (Semantic Store)
Tuân thủ phạm vi của TLCN (chỉ giữ *Semantic Memory* ở mức tóm tắt định kỳ theo lô) và cảnh báo thực nghiệm của Kerestecioglu *et al.* [7] về việc gộp cụm tóm tắt tích cực làm sụt giảm mạnh độ chính xác QA, tầng *Semantic Store* (`SemanticStoreManager`) chỉ thực hiện ba cơ chế cô đọng có kiểm soát:
1. **Tóm tắt định kỳ theo lô (*Batch Summarization*):** Cứ mỗi `batch_size = 10` lượt tương tác mới (chu kỳ `consolidation_turn_interval = 10` trong `DualMemoryAgentConfig`), hệ thống gọi API `get_session_traces()` để tóm tắt thành một đơn vị `SemanticGist`. Khi số lượng *gist* tích lũy đạt `sos_threshold = 4`, hệ thống tạo một bản tóm tắt bậc hai (*Summary-of-Summaries* — SoS) kế thừa cơ chế chống trôi dạt bối cảnh của HEMA [5].
2. **Củng cố khi truy xuất (*Hebbian boost-on-access*):** Khi một *gist* được gọi lại trong chế độ hội thoại sống (`eval_mode = False`), trọng số tươi mới được cộng thêm `boost_on_access = 0,20` (chặn trần `1,0`). Trong chế độ đánh giá tĩnh (`eval_mode = True`), cơ chế ghi và cập nhật trọng số bị khóa hoàn toàn để chống ô nhiễm dữ liệu giữa các câu hỏi.
3. **Suy giảm theo thời gian (*Exponential Age Decay*):** Trọng số duy trì $w(t)$ của mỗi `SemanticGist` suy giảm theo hàm mũ kế thừa khung của HEMA [5] và Microsoft Research [7]:

$$w(t) = w_0 \cdot e^{-\lambda \cdot \Delta t} \qquad (2.1)$$

**Trong đó:**
- $w_0 \in [0, 1]$ là trọng số ban đầu của bản tóm tắt *gist* tại thời điểm tạo hoặc lần củng cố gần nhất;
- $\Delta t$ là khoảng thời gian trôi qua tính từ lần truy xuất gần nhất đến thời điểm hiện tại $t$;
- $\lambda$ là hệ số suy giảm theo thời gian (cấu hình mặc định $\lambda = 0,05$);
- Các *gist* có $w(t) < \text{prune\_threshold}$ (mặc định `0,15`) bị loại bỏ. Các giá trị $\lambda = 0,05$ và `prune_threshold = 0,15` được gắn nhãn **giả thuyết/heuristic tạm thời** (Dòng 7 `BANG_TRUY_VET_CO_SO.md`).

## 2.3. Đường Đọc (Read-Path): Retrieval Gating hai tầng

Đường Đọc được thực thi tại `RetrievalGatingEngine.evaluate()` qua bốn bước tuần tự từ `B1` đến `B4` trước khi bước vào pha ghép ngữ cảnh `B5` và ghi log `B6`.

### 2.3.1. Bước B1: Thăm dò nhanh song tín hiệu (Zero-Cost Dual Probe)
Khi nhận truy vấn người dùng $q$, hệ thống mã hóa $q$ thành vector $\mathbf{e}(q)$ và truy vấn Top-$K_{\text{probe}}$ ứng viên trong *Episodic Store* (với $K_{\text{probe}} = 5$ được khóa cứng trong `RetrievalGatingConfig.k_probe = 5`). Độ tương đồng cosine giữa truy vấn và mỗi ứng viên $d_i$ chuẩn hóa $L_2$ được tính theo công thức:

$$s_i = \frac{\mathbf{e}(q) \cdot \mathbf{e}(d_i)}{\|\mathbf{e}(q)\|_2 \, \|\mathbf{e}(d_i)\|_2}, \quad s_1 \ge s_2 \ge \dots \ge s_5 \qquad (2.2)$$

**Trong đó:**
- $\mathbf{e}(q) \in \mathbb{R}^{384}$ là vector nhúng của câu hỏi hiện tại $q$;
- $\mathbf{e}(d_i) \in \mathbb{R}^{384}$ là vector nhúng của đoạn ký ức xếp hạng thứ $i$ trong kho *Episodic Store*;
- $s_1 = \max_i s_i$ là tín hiệu độ tương đồng cực đại.

Nhằm khắc phục hiện tượng *The Magnitude Mirage* đã được Holdcroft *et al.* [18] chỉ ra (trình truy xuất gán điểm $s_1$ cao giả tạo cho nhiều đoạn trùng từ khóa nhưng sai logic), Tầng 1 trích xuất đồng thời tín hiệu thứ hai là khoảng cách suy giảm điểm số (**Score Gap**):

$$\Delta s = s_1 - s_5 \qquad (2.3)$$

**Trong đó:**
- $s_1$ là điểm cosine cao nhất (hạng 1);
- $s_5$ là điểm cosine tại vị trí cuối của cửa sổ thăm dò `k_probe = 5` (trường hợp kho chứa ít hơn 5 đoạn, $s_5$ lấy bằng điểm của ứng viên cuối cùng trả về). Toàn bộ Bước B1 tiêu tốn `0` token LLM với độ trễ nội bộ chỉ `5–25 ms`.

### 2.3.2. Bước B2: Bộ phân định ba miền rủi ro và bảo vệ chống Mirage
Kế thừa cấu trúc định tuyến ba chế độ của Badshah *et al.* [13] và quy trình quét ngưỡng theo không gian nhúng trên tập Dev của Loghmani [16] và Roychowdhury *et al.* [17], bộ phân định sử dụng cặp ngưỡng tương đồng $(\tau_{\text{low}}, \tau_{\text{high}})$ và biên phân kỳ $\delta_{\text{margin}}$ để phân loại truy vấn vào bốn trạng thái thuộc ba miền rủi ro:

1. **Miền tin cậy cao (`HIGH_CONFIDENCE`):** Khi $s_1 \ge \tau_{\text{high}}$ **VÀ** $\Delta s \ge \delta_{\text{margin}}$. Bằng chứng vừa có độ tương đồng cao vừa tách biệt rõ rệt khỏi các ứng viên nhiễu liền kề $\rightarrow$ quyết định `RETRIEVE` trực tiếp tại Tầng 1 (`EPISODIC`).
2. **Miền giáng cấp do ảo ảnh điểm số (`MIRAGE_DOWNGRADE`):** Khi $s_1 \ge \tau_{\text{high}}$ **NHƯNG** $\Delta s < \delta_{\text{margin}}$. Phân bố điểm top-5 phẳng bất thường (dấu hiệu của *Magnitude Mirage* [18]) $\rightarrow$ không tin cậy điểm $s_1$, chuyển xuống **Tầng 2** để thẩm định ngữ nghĩa.
3. **Miền mơ hồ (`AMBIGUOUS_FALLBACK`):** Khi $\tau_{\text{low}} < s_1 < \tau_{\text{high}}$. Điểm tương đồng nằm trong vùng giao thoa chưa đủ chắc chắn $\rightarrow$ chuyển xuống **Tầng 2**.
4. **Miền điểm thấp (`LOW_CONFIDENCE`):** Khi $s_1 \le \tau_{\text{low}}$. Tùy biến thể V1 hoặc V2 sẽ quyết định `SKIP` hoặc định tuyến sang *Semantic Store* (Mục 2.4).

Lưu đồ phân định các miền được minh họa tại khung `Hình 2.2`.

> `[CHÈN HÌNH 2.2: Lưu đồ quyết định Bước B2 và Bước B3 của RetrievalGatingEngine.evaluate() chỉ rõ 4 nhánh zone (HIGH_CONFIDENCE, MIRAGE_DOWNGRADE, AMBIGUOUS_FALLBACK, LOW_CONFIDENCE), điều kiện chuyển sang Tầng 2 TA-ARE và nhánh phân biệt V1_STRICT_SKIP vs V2_MACRO_ROUTING. Nguồn: retrieval_gating.py dòng 491-561]`

**Hình 2.2. Lưu đồ phân định ba miền rủi ro và nhánh xử lý vùng điểm thấp (V1 vs V2)**

Khi hiệu chuẩn cặp ngưỡng $(\tau_{\text{low}}, \tau_{\text{high}})$ trên tập Dev `182` câu, hệ thống áp đặt ràng buộc mật độ lưu lượng Tầng 2 nhằm tránh rủi ro độ trễ kép do GVHD lưu ý:

$$\text{Traffic}(\text{Tier 2}) = \frac{\left|\left\{q \in \mathcal{D}_{\text{dev}} \mid (\tau_{\text{low}} < s_1(q) < \tau_{\text{high}}) \lor (s_1(q) \ge \tau_{\text{high}} \land \Delta s(q) < \delta_{\text{margin}})\right\}\right|}{\left|\mathcal{D}_{\text{dev}}\right|} \le 15\% \qquad (2.4)$$

**Trong đó:**
- $\mathcal{D}_{\text{dev}}$ là tập phát triển độc lập gồm `182` câu hỏi;
- Bộ tham số làm việc đóng băng thu được sau hiệu chuẩn (tổ hợp `F2`) là $\tau_{\text{low}} = 0,44$, $\tau_{\text{high}} = 0,48$, $\delta_{\text{margin}} = 0,02$ (đạt lưu lượng Tầng 2 `11,70%` $\le 15\%$ trên tập kiểm chứng ngoài mẫu sơ bộ 453 câu).

### 2.3.3. Bước B3: Tầng 2 Trọng tài LLM siêu nhẹ (TA-ARE Arbitrator)
Các truy vấn thuộc miền `AMBIGUOUS_FALLBACK` hoặc `MIRAGE_DOWNGRADE` được chuyển sang Trọng tài Tầng 2 (`GeminiArbitratorClient` dùng `gemini-3.5-flash-lite`, `temperature = 0,0`). Để tránh hai bẫy đã được chứng minh trong y văn:
- **Bẫy chi phí thăm dò `+28,2%` token** (*Beyond Self-Knowledge* [14]): Áp dụng chiến lược *No-Document Probe* — tuyệt đối không chèn các đoạn tài liệu truy xuất từ kho vào prompt Trọng tài, chỉ giữ khung chỉ dẫn 4-shot, ngữ cảnh gần 1 câu và câu hỏi (kích thước thực đo trên các lượt Tầng 2 đạt trung bình **`345,20` tokens/lượt** trên Lát cắt 1 và **`472,58–472,72` tokens/lượt** trên Lát cắt 2, quy đổi bình quân toàn tập còn `40,68–50,82` gating tokens/câu).
- **Bẫy tự tin thái quá của prompt Yes/No thô** (*RetrievalQA* [23]): Áp dụng nguyên lý **TA-ARE** (*Time-Aware + 4-shot In-Context Learning* cân bằng gồm 2 ví dụ `YES` và 2 ví dụ `NO`), ép đầu ra đúng 1 từ `[YES]` hoặc `[NO]`.

Ngoài ra, rút kinh nghiệm từ sự cố kỹ thuật thực tế (sẽ báo cáo ở Chương 3), Trọng tài Tầng 2 cài đặt cơ chế **Fail-Fast**: nếu API thất bại sau 5 lần thử lại, hàm `evaluate()` ném ngoại lệ `RuntimeError` để dừng tiến trình thay vì âm thầm trả về `NO`.

### 2.3.4. Bước B4: Truy xuất, Cắt thích ứng (Adaptive-k) và Kiểm toán triển khai thực tế
Khi quyết định cuối cùng là `RETRIEVE`, hệ thống thực hiện thu thập và cắt gọt ngữ cảnh theo ngân sách tối đa `3.500` tokens (`MAX_PROMPT_BUDGET_TOKENS = 3500`, theo chuẩn HEMA [5]):

1. **Đồng bộ thực tế mã nguồn và phân định kho đích (*Stress-Test #6*):**
   - Về mặt **triển khai kiến trúc đầy đủ**, hệ thống cài đặt đầy đủ cả hai kho (`EpisodicStoreManager` và `SemanticStoreManager`), hỗ trợ cả ba nhánh giá trị trong `TargetMemoryStore` (`EPISODIC`, `SEMANTIC`, `BOTH`), với các tham số đóng băng trong mã nguồn là `top_k_episodic = 5` và `top_k_semantic = 2` (đã được đồng bộ lại vào `KIEN_TRUC_V3_VA_CO_SO.md` theo Dòng 39 `BANG_TRUY_VET_CO_SO.md`).
   - Tuy nhiên, cần trình bày **trung thực tuyệt đối** hành vi thực thi trong `RetrievalGatingEngine.evaluate()` (`retrieval_gating.py`, dòng 491–561): khi `HIGH_CONFIDENCE` hoặc Tầng 2 phán quyết `YES`, `target_store` được gán trực tiếp là `TargetMemoryStore.EPISODIC`; nhánh `TargetMemoryStore.BOTH` **không bao giờ được gán** trong phiên bản mã nguồn đang đóng băng; còn `TargetMemoryStore.SEMANTIC` chỉ được gán tại vùng `LOW_CONFIDENCE` khi chạy biến thể V2 (`C6`) và câu hỏi khớp từ khóa *Macro-Intent*. Do đó, trong các thử nghiệm benchmark chính (vốn toàn bộ là câu hỏi sự kiện vi mô), đường đọc thực tế chỉ kích hoạt *Episodic Store* (`semantic_gists_retrieved = 0`).

2. **Thuật toán cắt thích ứng *Adaptive-k* và sàn $K_{\min}$:**
   Kế thừa Taguchi *et al.* [19], với danh sách $n$ đoạn ký ức có điểm tương đồng giảm dần $s_0 \ge s_1 \ge \dots \ge s_{n-1}$ (đánh chỉ số mảng 0-based như trong Python), vị trí sụt giảm dốc nhất và số lượng đoạn giữ lại cuối cùng được xác định bởi:

$$k^* = \arg\max_{i \in [0, n-2]} (s_i - s_{i+1}) + 1 \qquad (2.5)$$

$$k_{\text{final}} = \max(k^*, K_{\min}) \qquad (2.6)$$

**Trong đó:**
- $i \in [0, n-2]$ là chỉ số cặp điểm liên tiếp; phép cộng $+1$ chuyển từ chỉ số mảng 0-based sang số lượng đoạn trích 1-based cần giữ lại (`episodes[:k_final]`);
- $K_{\min}$ là sàn số đoạn tối thiểu để ngăn bẫy *over-pruning* khi $n$ nhỏ (được hiệu chuẩn là $K_{\min} = 3$ cho cấu hình `C5/C6`, và khảo sát mở rộng $K_{\min} = 6$ tại pool $N = 20$ cho cấu hình `C9`).
- *Ghi chú kiểm toán mã nguồn về lỗi Double-Truncation (Dòng 39 & `audit_draft_v2_forensics.py`):* Trong cặp tệp đóng băng `retrieval_gating.py` (dòng 503/553) và `dual_memory_agent.py` (dòng 816), hàm `truncate_adaptive_k` bị gọi hai lần liên tiếp (*Double-Truncation*). Trước đây, lỗi này từng kéo `avg_k` ở `N = 5, K_min = 1` xuống `1,01` thay vì `1,679`. **Kiểm toán trực tiếp cho thấy lỗi này cũng tác động đáng kể tới cấu hình sản xuất `C5/C6` (`N = 5, K_min = 3`)**: do lượt cắt đầu chỉ cho kết quả $k \in \{3, 4\}$, khi lượt cắt thứ hai chạy lại trên 4 đoạn sẽ chỉ còn 3 khoảng cách nên $\max(k^*, 3) = 3$ ở 100% số lượt. Mô phỏng offline xác nhận **`130/1.562 (8,32%)`** lượt `RETRIEVE` trên Lát cắt 1 (và **`10/162 = 6,17%`** trên Dev) bị hạ từ `4` xuống `3`, khiến toàn bộ `C5/C6` thực chất **thoái hóa thành Fixed Top-3** (`k_final = 3` trên `1.562/1.562` lượt Cut 1 và `303/303` lượt Cut 2). Nhằm bảo toàn khả năng tái lập nguyên vẹn cho bảng kết quả `C1–C6`, mã nguồn lõi được giữ nguyên không sửa, còn chuỗi thí nghiệm `B1`, `B1.5`, `B2` và cấu hình `C9` sử dụng hàm cắt một lượt (*single-pass*) cô lập trong script riêng.

3. **Công thức đối chứng *Cumulative Threshold* (thử nghiệm `B2`):**
   Nhằm kiểm tra giả thuyết thay thế *Adaptive-k* ở khâu hậu truy xuất bằng ngưỡng tích lũy khối lượng điểm số từ *TIGRAG* [21] (bắt nguồn khái niệm từ *Nucleus Sampling* [22]), đề tài áp dụng công thức Eq (3.9) của *TIGRAG* lên điểm cosine không âm $\rho(c_k, \mu) = \max(0, s_k)$ của $N = 20$ ứng viên:

$$\alpha = \min_{m \in [1, N]} \left\{ m \;\middle|\; \frac{\sum_{k=1}^{m} \rho(c_k, \mu)}{\rho_{\text{total}}} \ge \text{th}_\rho \right\}, \quad \rho_{\text{total}} = \sum_{k=1}^{N} \rho(c_k, \mu) \qquad (2.7)$$

**Trong đó:**
- $\text{th}_\rho \in (0, 1]$ là ngưỡng tỷ lệ khối lượng điểm tích lũy cần giữ lại;
- $\alpha$ là số lượng đoạn trích tối thiểu đạt hoặc vượt ngưỡng $\text{th}_\rho$.

## 2.4. Biến thể vùng điểm thấp: V1 (Strict SKIP) và V2 (Macro-Intent Routing)

Để đánh giá riêng xử lý vùng điểm tương đồng thấp ($s_1 \le \tau_{\text{low}}$), Kiến trúc V3 thiết kế hai biến thể:
- **Biến thể V1 (`V1_STRICT_SKIP` — cấu hình `C5` và `C9`):** Từ chối truy xuất ngay lập tức (`SKIP`, `TargetMemoryStore.NONE`), chỉ sử dụng câu hỏi và chỉ dẫn hệ thống để sinh câu trả lời, tối ưu triệt để chi phí token và độ trễ.
- **Biến thể V2 (`V2_MACRO_ROUTING` — cấu hình `C6`):** Khi $s_1 \le \tau_{\text{low}}$, hệ thống kiểm tra nhanh biểu thức chính quy không tốn token (`macro_intent_patterns`, gồm 16 cụm từ khóa tiếng Việt và tiếng Anh như *“tổng kết”*, *“tóm tắt”*, *“tuần qua”*, *“summarize”*, *“overview”*, *“recap”*). Nếu khớp mẫu, hệ thống chuyển hướng sang `TargetMemoryStore.SEMANTIC` (`top_k_semantic = 2`) để tận dụng tri thức tóm tắt tích lũy từ kho Semantic; ngược lại trả về `SKIP`. Bộ từ khóa này được gắn nhãn **giả thuyết/heuristic tạm thời** vì chưa có công trình ngoài chứng minh tính tối ưu của danh sách mẫu từ khóa này.

`Bảng 2.1` tổng hợp toàn bộ tham số thiết kế của Kiến trúc V3 cùng nguồn cơ sở đối chiếu.

**Bảng 2.1. Tóm tắt tham số thiết kế và nguồn truy vết cơ sở của Kiến trúc V3**

| Thành phần / Tham số | Giá trị đóng băng (Code) | Vai trò trong Kiến trúc V3 | Nguồn truy vết / Trạng thái |
| :--- | :---: | :--- | :--- |
| Embedding model | `all-MiniLM-L6-v2` (384d, $L_2$) | Biểu diễn vector cho Episodic & Semantic Store | HEMA [5], Loghmani [16] |
| `k_probe` (Tầng 1) | `5` (khóa cứng) | Thăm dò $s_1$ và $\Delta s = s_1 - s_5$ (0 token) | Magnitude Mirage [18], Dòng 10 |
| $(\tau_{\text{low}}, \tau_{\text{high}}, \delta_{\text{margin}})$ | `(0,44; 0,48; 0,02)` | Phân 3 miền rủi ro & phát hiện Mirage trên Dev | Joint Calibration [13], [16], [17], Dòng 2, 4 |
| Trần lưu lượng Tầng 2 | $\le 15\%$ | Kiểm soát độ trễ kép & chi phí Arbitrator | Thiết kế ràng buộc mật độ, Dòng 2, 3 |
| Trọng tài Tầng 2 (`TA-ARE`) | `gemini-3.5-flash-lite`, `T=0,0`, `max_tok=3` | Phán quyết `YES`/`NO` với Time-Anchor + 4-shot ICL | RetrievalQA [23], FrugalGPT [12], Dòng 3, 14 |
| `top_k_episodic` / `top_k_semantic` | `5` / `2` (`20` ở B1–B2–C9) | Số ứng viên truy xuất hậu-RETRIEVE | Đồng bộ code Dòng 39 |
| $K_{\min}$ (*Adaptive-k* floor) | `3` (`C5/C6`), `6` (`C9`) | Ngăn bẫy *over-pruning* trên pool hẹp | Adaptive-k [19], Dòng 11, 29, 41, 43 |
| Trần ngân sách prompt | `3.500` tokens danh nghĩa | Giới hạn chiều dài ngữ cảnh ghép vào Generator | HEMA [5], Dòng 22 |
| `decay_rate` $\lambda$ & `prune_threshold` | `0,05` & `0,15` | Suy giảm & cắt tỉa `SemanticGist` theo thời gian | *Heuristic tạm thời* (HEMA [5], MS [7]), Dòng 7 |
| `macro_intent_patterns` | 16 regex song ngữ | Định tuyến vùng điểm thấp sang `SEMANTIC` (V2) | *Heuristic tạm thời*, Dòng 20 |

---

> **[PHIẾU TỰ PHẢN BIỆN & KIỂM TOÁN DÀNH CHO TÁC GIẢ — XÓA TRƯỚC KHI NỘP]**
>
> **A. Adversarial Stress-Test (Câu hỏi xoáy từ Hội đồng):**
> 1. *Reviewer:* “Tại sao trong Chương 2 bạn giữ nguyên lỗi *Double-Truncation* trong `retrieval_gating.py` và `dual_memory_agent.py` mà không sửa thẳng vào code lõi?”
>    → *Hướng trả lời:* Việc giữ nguyên mã nguồn lõi sau khi phát hiện ở Phiên 29 là quyết định kiểm toán có chủ đích (Dòng 39 `BANG_TRUY_VET_CO_SO.md`) để bảo đảm mọi số liệu đã đóng băng và công bố của `C1–C6` vẫn có thể tái lập 100% từ cùng một bản commit/codebase. Toàn bộ các thí nghiệm mới sau đó (`B1`, `B1.5`, `B2`, `C9`) đều đã sử dụng phiên bản cắt một lượt (*single-pass*) sạch.
> 2. *Reviewer:* “Nếu `TargetMemoryStore.BOTH` không bao giờ được gán trong `evaluate()`, vậy tại sao vẫn gọi là kiến trúc *Dual-Memory*?”
>    → *Hướng trả lời:* Kiến trúc *Dual-Memory* là cấu trúc hai tầng lưu trữ (Đường Ghi `EpisodicStoreManager` + `SemanticStoreManager` và Đường Đọc có `V2_MACRO_ROUTING` định tuyến sang `SEMANTIC` ở vùng điểm thấp). Việc tách rẽ ròi `EPISODIC` (chi tiết vi mô) và `SEMANTIC` (tổng hợp vĩ mô) theo `LOW_CONFIDENCE` là lựa chọn thiết kế có chủ đích trong V3 chứ không bắt buộc lúc nào cũng gộp chung `BOTH`.
>
> **B. Claim-to-Evidence Audit:**
> | Khẳng định trong Chương 2 | Nguồn bằng chứng trực tiếp | Nhãn | Nguy cơ suy diễn quá mức |
> | :--- | :--- | :---: | :--- |
> | `k_probe=5`, `tau_low=0.44`, `tau_high=0.48`, `delta_margin=0.02`, `top_k_episodic=5`, `top_k_semantic=2`, `min_k=3` | `retrieval_gating.py` L93–98; `dual_memory_agent.py` L541–555; `frozen_parameters.json` | `(a)` Đã kiểm chứng | Không nhầm lẫn giữa giá trị cũ `10`/`3` trong tài liệu V3 ban đầu với giá trị thật đã đồng bộ ở Dòng 39. |
> | `TargetMemoryStore.BOTH` không được gán trong `evaluate()` | `retrieval_gating.py` L491–561 | `(a)` Đã kiểm chứng | Đã trình bày tường minh hai lớp kiến trúc vs thực thi. |
> | Bộ tham số `F2` đạt lưu lượng Tầng 2 `11,70%` trên tập kiểm chứng ngoài mẫu 453 câu | `data/frozen_parameters.json` L24 | `(a)` Đã kiểm chứng | Ghi rõ đây là kết quả sơ bộ trên 453 mẫu *LoCoMo* khi chọn `F2`, trước Lát cắt 1 và Lát cắt 2. |
> | `decay_rate=0.05`, `prune_threshold=0.15`, `prune_before_timestamp`, 16 regex `macro_intent_patterns` | `semantic_memory.py` L65–66; `retrieval_gating.py` L105–112; Dòng 7, 18 | `(c)` Giả thuyết / Heuristic | Bắt buộc giữ nhãn *heuristic tạm thời*, không coi là tham số tối ưu đã chứng minh. |
>
> **C. Giả định ẩn & Điều kiện gãy:**
> - Công thức `(2.3)` $\Delta s = s_1 - s_5$ giả định phân bố điểm trong top-5 phản ánh độ tách biệt giữa bằng chứng đúng và nhiễu. Nếu cả 5 đoạn đầu đều là nhiễu có điểm cosine phẳng cao, hệ thống phát hiện được nhờ $\Delta s < 0,02$ và đẩy xuống Tầng 2; nhưng nếu đúng 1 đoạn nhiễu nổi bật vượt hẳn 4 đoạn còn lại ($\Delta s \ge 0,02$ dù sai logic), Tầng 1 vẫn đi thẳng `RETRIEVE` (*False Positive* không qua Tầng 2).
>
> **D. Checklist chốt mục:**
> - [x] Công thức đánh số `(2.1)`–`(2.7)` canh phải, có `Trong đó:` giải thích đủ ký hiệu.
> - [x] `Hình 2.1.`, `Hình 2.2.` đặt dưới hình; `Bảng 2.1.` đặt trên bảng.
> - [x] Xuất hiện lần đầu `[23]` (Zhang *et al.*, RetrievalQA) ở Bước B3, khớp 100% thứ tự khóa cứng.
> - [x] Tuyệt đối trung thực theo Chốt kiểm soát #1 (không nói "truy xuất song song" ở benchmark).
