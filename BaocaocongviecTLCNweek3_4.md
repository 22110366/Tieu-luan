# BÁO CÁO TIẾN ĐỘ TIỂU LUẬN CHUYÊN NGÀNH (TUẦN 3 & 4)

**Đề tài:** Nghiên cứu và phát triển kiến trúc bộ nhớ kép tích hợp cơ chế kiểm soát truy xuất (Retrieval Gating) cho AI Agent dựa trên lý thuyết hệ thống học tập bổ sung (CLS)  
**Sinh viên thực hiện:** [Họ và tên sinh viên]  
**Giáo viên hướng dẫn:** [Họ và tên GVHD]  
**Giai đoạn báo cáo:** Tuần 3 – Tuần 4  

---

## CHƯƠNG 2. HIỆN THỰC HÓA VÀ ĐÁNH GIÁ THỰC NGHIỆM TẦNG BỘ NHỚ TRẢI NGHIỆM (EPISODIC MEMORY)

---

### 2.1. Mục tiêu và phạm vi công việc Tuần 3 & 4

Theo kế hoạch nghiên cứu đã thống nhất ở Chương 1 ([BaocaocongviecTLCNweek1_2.md](file:///c:/ncTLCN/BaocaocongviecTLCNweek1_2.md)), trọng tâm của Tuần 3 và Tuần 4 là hiện thực hóa tầng **Episodic Memory (tương ứng với cấu trúc Hippocampus trong lý thuyết CLS)** và chuẩn bị khung thực nghiệm. Cụ thể, các mục tiêu đề ra gồm:

1. **Hiện thực hóa mã nguồn tầng Episodic Memory:** Xây dựng module lưu trữ vector hỗ trợ hai backend (ChromaDB làm mặc định, FAISS làm tùy chọn mở rộng) với khả năng ghi nhận sự kiện độc lập, bảo toàn nguyên tắc tách biệt mẫu (*pattern separation*).
2. **Thiết kế cấu trúc dữ liệu chuẩn hóa:** Định nghĩa lược đồ dữ liệu `EpisodicTrace` đầy đủ thông tin thời gian thực (`timestamp` ISO-8601), định danh phiên (`session_id`), số thứ tự lượt thoại (`turn_id`), vai trò (`role`) và metadata định lượng.
3. **Xử lý các bài toán kỹ thuật thực tế:**
   * Cơ chế chống trùng lặp bản ghi (*Idempotency*) khi hệ thống thử nghiệm hoặc chạy lại.
   * Xử lý tương thích môi trường Windows (mã hóa tiếng Việt UTF-8, triệt tiêu lỗi tương thích đa luồng/đa tiến trình trên Python 3.12).
   * Cơ chế lọc dữ liệu theo ngữ cảnh thời gian và phiên làm việc.
4. **Bổ sung các API liên kết cho giai đoạn tiếp theo (Tuần 5–7):** Cung cấp hàm trích xuất chuỗi lịch sử theo thứ tự thời gian (`get_session_traces`) để phục vụ củng cố tri thức (Consolidation) và hàm lấy điểm tương đồng cực đại (`get_max_similarity`) phục vụ cơ chế Retrieval Gating.
5. **Đo lường định lượng và phân tích chất lượng thực nghiệm:** Đánh giá tốc độ ghi (*Write Latency*), độ trễ truy xuất (*Retrieval Latency*), độ chính xác xếp hạng (*Ranking Precision*) và khảo sát hạn chế của mô hình biểu diễn.

---

### 2.2. Thiết kế kỹ thuật và Hiện thực hóa mã nguồn (`episodic_memory.py`)

Toàn bộ mã nguồn cốt lõi được đóng gói hoàn chỉnh trong tệp [episodic_memory.py](file:///c:/ncTLCN/episodic_memory.py).

#### 2.2.1. Lược đồ dữ liệu `EpisodicTrace` (Bảo toàn Pattern Separation)

Theo lý thuyết Hệ thống học tập bổ sung (CLS - McClelland et al., 1995; O'Reilly et al., 2011), Hippocampus mã hóa sự kiện một cách rời rạc và thưa nhằm triệt tiêu xung đột ghi (*catastrophic interference*). Trong hệ thống AI Agent, tính chất này đòi hỏi mỗi lượt tương tác phải được lưu trữ nguyên văn, không được tóm tắt cuốn chiếu hay gộp cụm ngay tại khâu ghi.

Lớp `EpisodicTrace` được mô hình hóa bằng thư viện `Pydantic` nhằm đảm bảo kiểm tra kiểu dữ liệu nghiêm ngặt:

```python
class EpisodicTrace(BaseModel):
    trace_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    turn_id: int = Field(ge=0)
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    role: Literal["user", "assistant", "system"]
    content: str = Field(min_length=1)
    embedding: Optional[list[float]] = None
    metadata: dict[str, Any] = Field(default_factory=dict)
```

* **Định danh tất định (Deterministic ID):** Để giải quyết triệt để vấn đề nhân bản ký ức khi agent retry hoặc chạy lại phiên làm việc, phương thức `make_trace_id(session_id, turn_id, role)` được tích hợp:
  $$\text{trace\_id} = \text{session\_id} + \text{"\_\_turn\_"} + \text{turn\_id} + \text{"\_\_"} + \text{role}$$
  Cơ chế này biến thao tác ghi thành `Upsert` mang tính chất lũy đẳng (*idempotent*), bảo đảm tính nhất quán dữ liệu.
* **Chuẩn hóa Metadata:** Hàm `storage_metadata()` tự động làm phẳng (*flatten*) các cấu trúc phức tạp (như danh sách thực thể `entities`) thành chuỗi JSON, đồng thời tự động tính toán số lượng token ước tính (`token_count`) để phục vụ việc kiểm soát ngân sách ngữ cảnh sau này.

#### 2.2.2. Lớp trừu tượng hóa mô hình nhúng (`EmbeddingProvider`)

Nhằm tách biệt logic lưu trữ với nhà cung cấp mô hình embedding, hệ thống áp dụng mẫu thiết kế Strategy thông qua lớp trừu tượng `EmbeddingProvider`:
1. **`SentenceTransformerEmbeddingProvider` (Mặc định - Cục bộ):** Sử dụng `sentence-transformers` trên CPU/GPU cục bộ. Mặc định chạy `all-MiniLM-L6-v2` (dimension $d = 384$), có khả năng linh hoạt chuyển đổi sang các mô hình đa ngôn ngữ lớn hơn.
2. **`OpenAIEmbeddingProvider` (API đám mây):** Hỗ trợ `text-embedding-3-small` ($d = 1536$), chuẩn bị sẵn cho các thực nghiệm yêu cầu ngữ nghĩa sâu rộng trên không gian vector lớn.
* Các vector embedding sau khi sinh ra đều được chuẩn hóa độ dài Euclidean ($L_2$-norm) về độ dài 1:
  $$\hat{\mathbf{v}} = \frac{\mathbf{v}}{\max(\|\mathbf{v}\|_2, 10^{-12})}$$
  Nhờ đó, tích vô hướng giữa hai vector đã chuẩn hóa chính là độ tương đồng Cosine: $\cos(\mathbf{u}, \mathbf{v}) = \hat{\mathbf{u}} \cdot \hat{\mathbf{v}}$.

#### 2.2.3. Quản trị kho vector `EpisodicStoreManager`

Module cung cấp cơ chế lưu trữ bền vững (*persistence*) với hai backend:
* **ChromaDB (`backend="chroma"`):** Sử dụng `chromadb.PersistentClient`. Với các vector đã chuẩn hóa $L_2$, khoảng cách bình phương Euclidean ($d^2 = \|\hat{\mathbf{u}} - \hat{\mathbf{v}}\|^2 = 2 - 2\cos(\mathbf{u}, \mathbf{v})$) được ánh xạ chính xác về độ tương đồng Cosine theo công thức:
  $$\text{sim}(\mathbf{u}, \mathbf{v}) = 1 - \frac{d^2}{2}$$
* **FAISS (`backend="faiss"`):** Sử dụng `IndexFlatIP` (Exact Inner Product Search) hoặc `IndexIVFFlat` (Inverted File Index cho tập dữ liệu lớn) kết hợp tệp chỉ mục JSON đồng bộ metadata.

#### 2.2.4. Bổ sung các API hỗ trợ cho Tuần 5–7

Để chuẩn bị liên kết liền mạch với tầng Semantic Memory và module Retrieval Gating, các phương thức sau đã được hiện thực hóa và kiểm thử:
1. **`get_session_traces(session_id: str) -> list[dict]`:** Lấy toàn bộ các lượt thoại thuộc về một phiên làm việc, tự động sắp xếp tăng dần theo `turn_id`. Đây là đầu vào cốt lõi cho pipeline củng cố định kỳ theo lô (**Batch Consolidation**) của Tuần 5–7.
2. **`get_max_similarity(query: str, filter_dict) -> float`:** Truy vấn nhanh điểm tương đồng lớn nhất giữa câu hỏi và kho bộ nhớ. Đây là tín hiệu quyết định cho **Tầng 1 (Rule-based Fast Filter)** của Retrieval Gating.
3. **`count()` và `clear()` / `delete_session()`:** Quản lý vòng đời dữ liệu, cho phép dọn dẹp và cô lập môi trường thực nghiệm.

---

### 2.3. Kết quả thử nghiệm và Đánh giá kỹ thuật khách quan

#### 2.3.1. Kịch bản thử nghiệm đa lượt (Multi-turn Demo Scenario)

Hệ thống được kiểm thử với kịch bản hội thoại chuẩn hóa gồm 8 lượt tương tác giữa người dùng (Minh) và trợ lý ảo về đề tài nghiên cứu hệ thống bộ nhớ kép:

```text
[Turn 1 - User]     : Tôi tên là Minh, sinh viên năm cuối Công nghệ Thông tin.
[Turn 2 - Assistant]: Chào Minh. Tôi sẽ hỗ trợ bạn xây dựng hệ thống bộ nhớ kép cho AI Agent.
[Turn 3 - User]     : Đề tài của tôi áp dụng lý thuyết Complementary Learning Systems.
[Turn 4 - Assistant]: CLS phân biệt học nhanh theo từng trải nghiệm và học chậm để khái quát kiến thức.
[Turn 5 - User]     : Tuần này tôi cần xây dựng Episodic Memory bằng ChromaDB.
[Turn 6 - Assistant]: Tôi đề xuất lưu từng lượt hội thoại nguyên văn cùng timestamp và embedding riêng biệt.
[Turn 7 - User]     : Hôm nay tôi muốn hoàn thành mô-đun lưu trữ trước 17 giờ.
[Turn 8 - Assistant]: Tôi đã ghi nhớ mục tiêu hoàn thành mô-đun Episodic Memory trước 17 giờ hôm nay.
```

Sau khi ghi toàn bộ 8 lượt vào ChromaDB, thực hiện truy vấn kiểm tra với câu hỏi:
$$\text{Query: } \text{"Mục tiêu nào cần hoàn thành trước 17 giờ?"}$$

#### 2.3.2. Bảng kết quả định lượng

**Bảng 2.1: Kết quả đo lường hiệu năng thực thi của Episodic Memory**

| Chỉ số kỹ thuật | Giá trị thực tế | Nhận xét chi tiết |
| :--- | :--- | :--- |
| **Tổng số lượt ghi (Batch Size)** | 8 traces | Ghi nhận độc lập từng lượt thoại |
| **Thời gian ghi (Batch Write Latency)** | **101.63 ms** | Trung bình ~12.7 ms / lượt (CPU Intel/AMD cá nhân) |
| **Độ trễ truy xuất (Retrieval Latency)** | **8.56 ms** | Bao gồm thời gian embed query + tìm kiếm vector trên ChromaDB |
| **Số lượng kết quả lấy ra ($k$)** | 3 episodes | Lọc theo `session_id = "tlcn-session-2026-001"` |
| **Điểm tương đồng cực đại ($\max \text{sim}$)** | **0.7520** | Tương ứng với kết quả tại Rank 1 |

#### 2.3.3. Phân tích chất lượng xếp hạng (Ranking Quality)

Kết quả trả về từ hệ thống:

```text
[Rank 1] Similarity: 0.7520
    Trace ID : tlcn-session-2026-001__turn_7__user
    Timestamp: 2026-09-10T08:37:00+07:00
    Role     : user
    Content  : Hôm nay tôi muốn hoàn thành mô-đun lưu trữ trước 17 giờ.

[Rank 2] Similarity: 0.5906
    Trace ID : tlcn-session-2026-001__turn_8__assistant
    Timestamp: 2026-09-10T08:38:00+07:00
    Role     : assistant
    Content  : Tôi đã ghi nhớ mục tiêu hoàn thành mô-đun Episodic Memory trước 17 giờ hôm nay.

[Rank 3] Similarity: 0.4772
    Trace ID : tlcn-session-2026-001__turn_2__assistant
    Timestamp: 2026-09-10T08:32:00+07:00
    Role     : assistant
    Content  : Chào Minh. Tôi sẽ hỗ trợ bạn xây dựng hệ thống bộ nhớ kép cho AI Agent.
```

**Nhận xét khoa học:**
1. **Tính chính xác của Rank 1 (Ground Truth):** Turn 7 đạt điểm tương đồng cao nhất ($0.7520$). Đây chính là thông tin nguồn gốc chứa ràng buộc thời gian ("17 giờ") và ý định ("muốn hoàn thành"), chứng minh khả năng định vị chính xác chi tiết sự kiện của tầng Episodic.
2. **Tính liên đới của Rank 2:** Turn 8 đạt điểm tương đồng $0.5906$, là câu phản hồi trực tiếp xác nhận mục tiêu từ phía trợ lý.
3. **Hiện tượng nhiễu ngữ cảnh tại Rank 3 (Phát hiện quan trọng):**
   * Turn 2 là câu chào hỏi ban đầu, hoàn toàn không mang thông tin giải quyết cho câu hỏi "17 giờ", nhưng vẫn bị kéo vào Top-3 với điểm $0.4772$ do sự trùng lặp một số từ dừng và đặc tính biểu diễn tổng quát của mô hình embedding.
   * **Ý nghĩa đối với đề tài:** Nếu hệ thống RAG truyền thống nhồi toàn bộ Top-$k$ vào context window của LLM mà không có bộ lọc ngưỡng, Turn 2 sẽ trở thành **nhiễu (distractor)** gây lãng phí token và tiềm ẩn nguy cơ làm loãng sự chú ý của LLM. Đây là minh chứng thực nghiệm thực tế khẳng định sự cần thiết của **Retrieval Gating** (sẽ phát triển ở Tuần 5–7).

---

### 2.4. Đánh giá những hạn chế kỹ thuật hiện tại và giải pháp điều chỉnh

Qua quá trình cài đặt thực tế, em ghi nhận 2 hạn chế kỹ thuật cần được giải quyết khi chuyển sang môi trường benchmark quy mô lớn:

1. **Vấn đề độ chi tiết lưu trữ (Granularity: Single Turn vs. Turn Pair):**
   * *Hiện trạng:* Mỗi bản ghi hiện tại lưu một lượt đơn lẻ (User riêng, Assistant riêng).
   * *Hạn chế:* Trong một số ngữ cảnh hỏi đáp phức tạp, câu nói của User chỉ có nghĩa đầy đủ khi đi kèm câu trả lời của Assistant (hoặc ngược lại).
   * *Giải pháp cho giai đoạn sau:* Cân nhắc bổ sung tùy chọn lưu trữ theo cặp trao đổi (*Turn-Pair Chunking*) hoặc khi truy xuất trúng một turn thì tự động kéo kèm turn liền kề trong cùng một phiên thông qua metadata `turn_id`.
2. **Mô hình nhúng cho ngữ cảnh tiếng Việt:**
   * *Hiện trạng:* Thử nghiệm đang sử dụng `all-MiniLM-L6-v2` (huấn luyện chủ yếu trên ngữ liệu tiếng Anh).
   * *Giải pháp điều chỉnh:* Khi tiến hành chạy thực nghiệm chính thức trên các bộ benchmark đa ngữ hoặc hội thoại tiếng Việt, em sẽ cấu hình `EmbeddingProvider` sang `paraphrase-multilingual-MiniLM-L12-v2` hoặc mô hình `BAAI/bge-m3` để đảm bảo độ chính xác phân tách ngữ nghĩa.

---

### 2.5. Kế hoạch triển khai giai đoạn tiếp theo (Tuần 5 – Tuần 7)

Dựa trên nền tảng module Episodic Memory đã hoàn thiện vững chắc, kế hoạch công việc cho Tuần 5 đến Tuần 7 sẽ tập trung vào **đóng góp cốt lõi của đề tài**:

1. **Xây dựng module Retrieval Gating hai tầng:**
   * **Tầng 1 (Rule-based Fast Filter):** Cài đặt logic kiểm tra với hai ngưỡng $(\tau_{\text{low}}, \tau_{\text{high}})$. Nếu $\max \text{sim} \ge \tau_{\text{high}} \rightarrow$ Truy xuất; nếu $\max \text{sim} \le \tau_{\text{low}} \rightarrow$ Bỏ qua (Skip); nếu nằm trong khoảng giữa $\rightarrow$ Chuyển xuống Tầng 2.
   * **Tầng 2 (LLM Fallback Arbitrator):** Xây dựng prompt ngắn cho LLM thẩm định các trường hợp mơ hồ gần ngưỡng (*near-threshold*).
2. **Hiện thực hóa Semantic Memory (Phiên bản rút gọn):**
   * Xây dựng pipeline **Batch Summarization**: định kỳ đọc các sự kiện từ Episodic Memory thông qua hàm `get_session_traces()`, gọi LLM tóm tắt cấp phiên/chủ đề và lưu trữ vào kho Semantic.
   * Cài đặt cơ chế **Time Decay**: suy giảm điểm số theo hàm mũ dựa trên thời gian và tần suất kích hoạt, tự động cắt tỉa (*pruning*) các mục có điểm thấp.
3. **Chuẩn bị dữ liệu và kịch bản thực nghiệm:**
   * Tải và tiền xử lý tập dữ liệu **LongMemEval** (hoặc **LoCoMo**), thiết lập luồng nạp dữ liệu tuần tự mô phỏng tương tác nhiều ngày để chuẩn bị cho giai đoạn đo lường ở Tuần 8–9.

---

### 2.6. Bảng theo dõi tiến độ tổng thể

| Hạng mục công việc | Kế hoạch ban đầu | Tình trạng thực tế | Đánh giá |
| :--- | :---: | :---: | :---: |
| **Tổng quan lý thuyết CLS & Hebbian** | Tuần 1–2 | Hoàn thành | Đạt chuẩn báo cáo Chương 1 |
| **Khảo sát tài liệu liên quan (2024–2026)** | Tuần 1–2 | Hoàn thành | Làm rõ Research Gap về Gating |
| **Xây dựng module Episodic Memory** | Tuần 3–4 | **Hoàn thành 100%** | Mã nguồn chạy ổn định trên ChromaDB & FAISS |
| **Kiểm thử tính Idempotency & Lọc thời gian** | Tuần 3–4 | **Hoàn thành 100%** | Không trùng lặp, hỗ trợ truy xuất theo session/timestamp |
| **Đo lường định lượng và phân tích lỗi** | Tuần 3–4 | **Hoàn thành 100%** | Ghi nhận latency và hiện tượng nhiễu Rank 3 |
| **Xây dựng Retrieval Gating Module** | Tuần 5–7 | Đang chuẩn bị | Bắt đầu triển khai đúng tiến độ |
| **Xây dựng Semantic Memory rút gọn** | Tuần 5–7 | Đang chuẩn bị | Đã có sẵn hàm `get_session_traces` làm đầu vào |
