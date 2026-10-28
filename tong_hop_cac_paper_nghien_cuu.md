Dưới đây là tổng hợp chi tiết, có hệ thống về 6 bài báo nghiên cứu cốt lõi trong lĩnh vực **bộ nhớ kép (dual-memory systems)** và **kiến trúc bộ nhớ mô phỏng sinh học cho Agent AI**.

---

### 1. Complementary Learning Systems (CLS) — O'Reilly et al. (2011)

* **Tên bài báo & Thông tin chung**: **"Complementary Learning Systems"**, Randall C. O’Reilly, Rajan Bhattacharyya, Michael D. Howard, Nicholas Ketz (Công bố trên tạp chí *Cognitive Science*, 2011 / cập nhật năm 2014, rà soát lại lý thuyết gốc MMO95 của McClelland, McNaughton & O'Reilly năm 1995) [1, 2].
* **Vấn đề / Thách thức cốt lõi**:
  * Hiện tượng **quên thảm khốc (catastrophic interference)** trong các mạng thần kinh nhân tạo truyền thống khi học liên tục các chuỗi dữ liệu có biểu diễn phân bố trùng lặp cao (overlapping distributed representations) [3, 4].
  * Mẫu thuẫn nội tại giữa khả năng **ghi nhớ nhanh các sự kiện cụ thể** (memorization) và khả năng **trích xuất cấu trúc thống kê/khái quát hóa** (generalization/inference) [5, 6].
* **Cơ sở sinh học & Kiến trúc bộ nhớ**:
  * Đưa ra nguyên lý hai hệ thống học tập bổ trợ nhau trong não bộ con người: **Hippocampus (Hải mã)** và **Neocortex (Vỏ não mới)** [5, 7].
  * **Hippocampus**: Hệ thống biểu diễn thưa (sparse representations), thực hiện **Phân tách mẫu (Pattern Separation)** để mã hóa nhanh chóng các ký ức sự kiện (episodic memories) mà không làm chồng lấp thông tin [5, 8]. Kiến trúc chia rõ: **Dentate Gyrus (DG)** chịu trách nhiệm phân tách mẫu cực đại [8]; **CA3** thực hiện **Hoàn thiện mẫu (Pattern Completion)** [9, 10]; **CA1** xây dựng mã hóa đảo ngược thưa (sparse invertible mapping) kết nối lại với vỏ não [11, 12].
  * **Neocortex**: Hệ thống biểu diễn phân bố trùng lặp (overlapping representations), thực hiện học chậm (slow learning) qua thời gian để trích xuất cấu trúc ngữ nghĩa tổng quát (semantic structure/gist) từ nhiều trải nghiệm đơn lẻ [5, 13].
* **Phương pháp kỹ thuật & Cơ chế hoạt động**:
  * *Lưu trữ/Mã hóa*: Thông tin từ các vùng vỏ nơ-ron được hội tụ qua Entorhinal Cortex (EC) vào DG và CA3 để ghi nhớ tức thì [14, 15].
  * *Trích xuất*: Tín hiệu gợi ý khôi phục mẫu đầy đủ tại CA3 (Pattern Completion), kích hoạt CA1 và tái kích hoạt lại mẫu hoạt động ban đầu ở Neocortex [9, 10].
  * *Hợp nhất (Consolidation)*: Cơ chế **phát lại thần kinh (neuronal replay / interleaved replay)** trong giấc ngủ sóng chậm (Slow-Wave Sleep - SWS thông qua sharp waves/ripples) phát lại các ký ức từ Hippocampus lên Neocortex giúp Neocortex học từ từ mà không xóa đè thông tin cũ [16-19].
  * *Đóng mở/Điều phối (Gating & Dynamics)*: Tần số **sóng Theta (4–8 Hz)** đóng vai trò cổng chuyển đổi linh hoạt giữa chế độ Mã hóa (Encoding - EC áp đảo CA3) và Trích xuất (Retrieval - CA3 áp đảo EC) [20, 21].
  * *Chống quên*: Biểu diễn thưa ở DG/CA1 kết hợp với giải thuật học dựa trên sai số (error-driven learning) giúp tối ưu hóa ranh giới can thiệp [8, 22, 23].
* **Kết quả thực nghiệm & Điểm vượt trội**:
  * Giải thích thành công suy giảm trí nhớ ngược chiều (retrograde amnesia gradients) ở sinh vật [16, 24].
  * Thực nghiệm trên tác vụ **AB-AC (dueling associations)** chứng minh mô hình tích hợp (Neocortex + Hippocampus) học nhanh hơn và giữ lại 70–80%+ ký ức cũ AB, vượt trội hoàn toàn so với mô hình chỉ có Neocortex [25-28].
* **Ý nghĩa đối với đề tài Tiểu luận**: Đây là **nền tảng lý thuyết sinh học thần kinh kinh điển (Foundational Paradigm)** giải thích lý do tại sao một Agent AI thông minh bắt buộc phải có kiến trúc bộ nhớ kép (kết hợp đệm ngắn hạn/episodic và kho dài hạn/semantic) thay vì chỉ trông chờ vào một mô hình đơn lẻ.

---

### 2. CraniMem — Mody et al. (2026)

* **Tên bài báo & Thông tin chung**: **"CraniMem: Cranial Inspired Gated and Bounded Memory for Agentic Systems"**, Pearl Mody, Mihir Panchal, Rishit Kar, Kiran Bhowmick, Ruhina Karani (2026) [29].
* **Vấn đề / Thách thức cốt lõi**:
  * Các hệ thống bộ nhớ Agent hiện tại thường hoạt động như cơ sở dữ liệu bên ngoài với quy tắc đọc/ghi ad-hoc, dẫn đến lưu trữ thiếu ổn định, hợp nhất kém, dễ bị tiêm nhiễm thông tin gẫu/nhiễu (distractor content/noise) và bùng nổ kích thước bộ nhớ [29, 30].
* **Cơ sở sinh học & Kiến trúc bộ nhớ**:
  * Mô phỏng cơ chế điều phối thần kinh não bộ (đồi thị & đồi thị não sau điều hòa đường truyền Hippocampal-Cortical) [31, 32].
  * Kiến trúc kho đôi có giới hạn (**Dual-store Bounded Architecture**):
    1. **Bounded Episodic Buffer**: Bộ nhớ episodic đệm ngắn hạn/trung hạn có giới hạn dung lượng [29, 32].
    2. **Structured Knowledge Graph (KG)**: Đồ thị tri thức lưu trữ bộ nhớ semantic lâu dài [29, 32].
* **Phương pháp kỹ thuật & Cơ chế hoạt động**:
  * *Cổng kiểm soát (Gating & Utility Tagging)*: Sử dụng bộ lọc **RAS Filter** tính độ tương đồng Cosine giữa đầu vào \\(u_t\\) và mục tiêu Agent \\(g_t\\); hủy bỏ thông tin dưới ngưỡng \\(\tau_{noise}\\) [33]. Tương tác hợp lệ được **Utility Tagger** gán điểm dựa trên độ quan trọng (\\(I\\)), độ bất ngờ (\\(S\\)) và cảm xúc (\\(E\\)) để tính \\(BaseUtility\\) [33, 34].
  * *Lưu trữ*: Đầu vào hợp lệ được đưa vào Episodic Buffer dạng FIFO (hàng đợi giới hạn \\(N\\) lượt) [32, 35].
  * *Hợp nhất (Consolidation)*: Định kỳ mỗi \\(N\\) lượt, chạy vòng lặp **Prioritized Replay**. Điểm tái hiện \\(ReplayScore(m) = BaseUtility(m) \times (1 + \alpha FreqBonus(m))\\) [35, 36]. Các item có \\(ReplayScore > \tau_{consolidation}\\) được **Linkage Engine** trích xuất thực thể/quan hệ để chèn/hợp nhất vào Knowledge Graph [34, 36].
  * *Trích xuất & Cắt tỉa (Pruning)*: Truy xuất đường kép (Dual-Path Retrieval) kết hợp cả Episodic Buffer (cho bối cảnh ngắn hạn) và Knowledge Graph (cho truy vấn đa chặng semantic) [34, 37]. Thông tin có giá trị sử dụng thấp bị loại bỏ trực tiếp vào Trash để giữ bộ nhớ không bùng nổ [34].
* **Kết quả thực nghiệm & Điểm vượt trội**:
  * Đánh giá trên benchmark **HotpotQA** (truy vấn đa chặng) dưới điều kiện sạch (Clean) và bị tiêm nhiễu (Noisy) [38].
  * CraniMem đạt F1 Noisy 0.312 / Clean 0.323 với **độ sụt giảm do nhiễu (\\(\Delta_{noise}\\)) cực thấp (chỉ 0.011)**, vượt trội so với Vanilla RAG (\\(\Delta_{noise} = 0.027\\), F1 Noisy 0.068) và Mem0 (\\(\Delta_{noise} = 0.036\\), F1 Noisy 0.198) [39]. Bảo vệ khả năng truy xuất chính xác ngay cả khi bối cảnh bị nhiễm bẩn nặng [40, 41].
* **Ý nghĩa đối với đề tài Tiểu luận**: Cung cấp giải pháp kỹ thuật cụ thể về **Cổng kiểm soát đầu vào (Gating)** và **Cơ chế hợp nhất có giới hạn (Bounded Consolidation)** giúp Agent duy trì sự ổn định, chống nhiễu và kiểm soát dung lượng bộ nhớ trong các nhiệm vụ dài hạn.

---

### 3. HEMA — Ahn (2025)

* **Tên bài báo & Thông tin chung**: **"HEMA: A Hippocampus-Inspired Extended Memory Architecture for Long-Context AI Conversations"**, Kwangseob Ahn (2025) [42].
* **Vấn đề / Thách thức cốt lõi**:
  * Mô hình ngôn ngữ lớn (LLM) bị suy giảm hiệu năng nghiêm trọng trong các cuộc hội thoại kéo dài hàng trăm/hàng nghìn lượt turn, do vướng phải giới hạn context window và hiện tượng mất bối cảnh [42, 43].
* **Cơ sở sinh học & Kiến trúc bộ nhớ**:
  * Mô phỏng Hippocampus trong việc liên tục cô đọng trải nghiệm hội thoại ngắn hạn thành cấu trúc dài hạn [44, 45].
  * Kiến trúc bộ nhớ kép gồm:
    1. **Compact Memory**: Bộ nhớ tóm tắt liên tục thành 1 câu, giữ vai trò nắm bắt diễn biến ngữ nghĩa toàn cục (global narrative/gist) [42, 46, 47].
    2. **Vector Memory**: Bộ nhớ vector lưu trữ nguyên văn các đoạn hội thoại gốc (episodic chunks) [42, 46, 48].
* **Phương pháp kỹ thuật & Cơ chế hoạt động**:
  * *Lưu trữ & Mã hóa*: Phân đoạn hội thoại \\(c\\), dùng Sentence-Transformer mã hóa thành vector \\(e\\) (\\(d=1536\\)), lưu vào chỉ mục FAISS IVF-4096 + OPQ-16 [48, 49].
  * *Hợp nhất & Chống trôi (Cascade Error Prevention)*: Compact Memory cập nhật liên tục \\(S_t = Summarizer(S_{t-1}, u_t)\\) [47]. Để tránh hiện tượng trôi lệch nội dung (summary drift) khi hội thoại quá dài, hệ thống áp dụng cơ chế **Summary-of-Summaries (SoS)** định kỳ mỗi 100 lượt [47].
  * *Quên ngữ nghĩa (Semantic Forgetting)*: Tính điểm nổi bật \\(w_i = \lambda e^{-\gamma(t - t_i)} + \beta (1 - \delta_i)\\) dựa trên độ tươi (freshness) và lịch sử truy xuất [50]. Định kỳ 100 lượt, loại bỏ 0.5% vector có điểm thấp nhất [50].
  * *Trích xuất & Tổng hợp Prompt*: Tìm kiếm Top-K vector bằng Cosine Similarity từ Vector Memory [49]. Tạo Prompt tổng hợp gồm: các lượt gần nhất + Compact Memory (\\(s_t\\)) + Top-K Episodic Chunks [49, 51].
* **Kết quả thực nghiệm & Điểm vượt trội**:
  * Thử nghiệm trên các cuộc hội thoại >300–500 lượt (>250K tokens), duy trì kích thước Prompt luôn dưới **3,500 tokens** [42, 52, 53].
  * Nâng độ chính xác truy xuất thực tế (Factual-Recall Accuracy) từ **41% lên 87%** và độ tự nhiên/nhất quán hội thoại (Human-rated Coherence) từ **2.7 lên 4.3/5** [54, 55].
  * Đạt Precision@5 \\(\ge\\) 0.80, Recall@50 \\(\ge\\) 0.74, tăng gấp đôi chỉ số AUPRC [54-56]. Semantic Forgetting giúp giảm 34% độ trễ truy xuất mà chỉ mất <2 pp độ recall [52, 54].
* **Ý nghĩa đối với đề tài Tiểu luận**: Minh chứng tính hiệu quả của mô hình kết hợp **Tóm tắt nén toàn cục (Compact Summary)** và **Bộ nhớ Vector nguyên văn (Verbatim Vector Store)**, giải bài toán tối ưu Prompt budget cho Agent hội thoại dài hạn.

---

### 4. HippoRAG — Gutiérrez et al. (2024)

* **Tên bài báo & Thông tin chung**: **"HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models"**, Bernal Jiménez Gutiérrez, Yiheng Shu, Yu Gu, Michihiro Yasunaga, Yu Su (Công bố tại *NeurIPS 2024*) [57, 58].
* **Vấn đề / Thách thức cốt lõi**:
  * Các hệ thống RAG thông thường (Dense Retrieval/Bi-encoders hoặc BM25) gặp thất bại khi xử lý các truy vấn phức tạp yêu cầu **suy luận đa chặng (multi-hop reasoning)** và liên kết các tri thức nằm rải rác ở nhiều văn bản khác nhau không chứa từ khóa trùng lặp trực tiếp [58].
* **Cơ sở sinh học & Kiến trúc bộ nhớ**:
  * Dựa trên **Lý thuyết chỉ mục Hippocampus (Hippocampal Indexing Theory)**: Hippocampus đóng vai trò như một chỉ mục liên tưởng (associative index) kết nối các vùng vỏ não lưu trữ chi tiết giác quan ở Neocortex [45, 58, 59].
  * Đồ thị Tri thức (OpenIE Knowledge Graph) đóng vai trò là **Hippocampal Index**, còn tập văn bản gốc đóng vai trò là **Neocortex**.
* **Phương pháp kỹ thuật & Cơ chế hoạt động**:
  * *Lưu trữ & Xây dựng chỉ mục*: Sử dụng LLM (OpenIE) để trích xuất các bộ ba tri thức (triples: subject-predicate-object) từ văn bản nguồn, xây dựng nên Đồ thị Tri thức (KG) liên kết các thực thể [58].
  * *Trích xuất dựa trên lan truyền kích hoạt (Personalized PageRank - PPR)*: Khi nhận câu hỏi truy vấn, các thực thể trong câu hỏi được ánh xạ thành các nút hạt giống (seed nodes) trên KG. Hệ thống chạy thuật toán **Personalized PageRank (PPR)** để lan truyền dòng kích hoạt qua các cạnh đồ thị, tìm ra các đoạn văn bản có liên kết ngữ nghĩa sâu nhất [58].
  * *Hợp nhất (Consolidation)*: Tích hợp thông tin mới bằng cách thêm các đỉnh và cạnh mới vào KG một cách linh hoạt mà không cần huấn luyện lại (retraining) mô hình ngôn ngữ [58].
* **Kết quả thực nghiệm & Điểm vượt trội**:
  * Trên các tập dữ liệu hỏi đáp đa chặng phức tạp (HotpotQA, MuSiQue), HippoRAG cải thiện độ chính xác truy xuất lên tới **12 điểm phần trăm (12 pp precision gains)** so với các phương pháp RAG chuẩn [58].
  * Khả năng liên tưởng tri thức vượt trội nhờ cơ chế lan truyền tín hiệu trên đồ thị thay vì chỉ so khớp vector độc lập.
* **Ý nghĩa đối với đề tài Tiểu luận**: Cung cấp cơ chế **Truy xuất liên tưởng (Associative Retrieval)** thông qua chỉ mục đồ thị và giải thuật PPR, mô phỏng chính xác khả năng "nhớ lại nhờ liên tưởng" của Hippocampus cho Agent AI.

---

### 5. Human-Inspired Memory Architecture — Kerestecioglu et al. (Microsoft, 2026)

* **Tên bài báo & Thông tin chung**: **"Human-Inspired Memory Architecture for LLM Agents"**, Doga Kerestecioglu, Alexei Robsky, Clemens Vasters, Anshul Sharma, Yitzhak Kesselman (Microsoft, 2026) [60].
* **Vấn đề / Thách thức cốt lõi**:
  * Agent AI vắng bóng cơ chế quản lý bộ nhớ kiên trì và thích ứng; việc mở rộng context window gây tốn chi phí mà không tăng trí thông minh, trong khi RAG thông thường đối xử bình đẳng với mọi dữ liệu, thiếu cơ chế quên/hợp nhất dẫn đến nhiễu và sai lệch thực tế [61, 62].
* **Cơ sở sinh học & Kiến trúc bộ nhớ**:
  * Tích hợp trọn vẹn **6 cơ chế sinh học thần kinh**: (1) Sleep-phase consolidation, (2) Interference-based forgetting, (3) Engram maturation, (4) Reconsolidation upon retrieval, (5) Entity Knowledge Graphs, (6) Hybrid multi-cue retrieval [60, 63, 64].
  * Phân tầng 3 cấp độ bộ nhớ (3 Tiers):
    1. **Short-term** (Prefrontal Cortex \\(\rightarrow\\) Hot cache: lưu bộ nhớ phiên làm việc subsecond, TTL phút-giờ) [65].
    2. **Medium-term** (Hippocampus \\(\rightarrow\\) Warm episodic vector store: lưu vết sự kiện nguyên bản, TTL ngày-tuần) [65].
    3. **Long-term** (Neocortex \\(\rightarrow\\) Semantic Knowledge Graph: lưu quan hệ thực thể lâu dài, vĩnh viễn) [65].
* **Phương pháp kỹ thuật & Cơ chế hoạt động**:
  * *Hợp nhất (Consolidation)*: Chạy offline định kỳ (Sleep-phase, ví dụ 6 giờ/lần). Đánh giá điểm tầm quan trọng (Importance scoring dựa trên recency, frequency, surprise, sentiment, authority) [66]. Khử trùng lặp (deduplication) và trích xuất tóm tắt ngữ nghĩa để đưa vào Knowledge Graph [67].
  * *Quên thích ứng (Adaptive Forgetting)*: Kết hợp Quên thụ động (\\(I(t) = I_0 \cdot e^{-\lambda t}\\) với \\(\lambda = 0.001\\), chu kỳ bán rã \\(\approx 29\\) ngày) và Quên do can thiệp (Interference-based) [68, 69]. Giảm cấp độ chi tiết (Graceful degradation) qua 6 mức (L0: 100% full record \\(\rightarrow\\) L5: Tombstone 0%) [69].
  * *Sự trưởng thành vệt trí nhớ (Engram Maturation)*: Trí nhớ mới hợp nhất nằm ở KG ở trạng thái "im lặng" (\\(A \approx 0.03\\)), tăng dần theo hàm Sigmoid và đạt trưởng thành (\\(A > 0.9\\)) sau 2 tuần [70, 71].
  * *Tái hợp nhất (Reconsolidation)*: Trí nhớ khi được truy xuất sẽ đi vào trạng thái biến đổi (labile state) trong 60 phút; nếu phát hiện mâu thuẫn/thông tin mới, hệ thống sẽ sửa đổi và cập nhật lại bộ nhớ [72, 73].
  * *Truy xuất hỗn hợp (Hybrid Retrieval)*: Ưu tiên Hot cache \\(\rightarrow\\) Warm episodic store \\(\rightarrow\\) Knowledge Graph traversal [72, 74].
* **Kết quả thực nghiệm & Điểm vượt trội**:
  * Trên dữ liệu VSCode issue-tracking (120K events): Hợp nhất khử trùng lặp đạt **độ chính xác giữ lại (retention precision) 97.2%**, giảm **58% dung lượng lưu trữ** (+21.8 pp so với baseline) [60, 75].
  * Trên benchmark LongMemEval M-tier (475 sessions, ~540K turns): Ở ngân sách 200K tokens, đạt độ chính xác tương đương RAG thô (70.1% vs 71.2%) nhưng tiết kiệm tài nguyên lưu trữ tối đa [60, 76]. Ở S-tier, tăng **+13.3 pp** độ chính xác gợi nhớ sở thích (preference recall) [60, 77].
* **Ý nghĩa đối với đề tài Tiểu luận**: Cung cấp một **khung kiến trúc hệ thống quản lý vòng đời bộ nhớ toàn diện nhất** (từ Mã hóa, Trưởng thành, Tái hợp nhất đến Suy giảm 6 cấp độ), rất phù hợp để tham khảo xây dựng sơ đồ kiến trúc tổng quan cho tiểu luận.

---

### 6. ScrapMem — Ren et al. (2026)

* **Tên bài báo & Thông tin chung**: **"ScrapMem: Bio-inspired Personalized Multimodal Memory Framework for Edge Devices via Optical Forgetting"**, Yuxiang Ren et al. (2026) [78, 79].
* **Vấn đề / Thách thức cốt lõi**:
  * Quản lý bộ nhớ **đa phương thức (multimodal: văn bản, hình ảnh, video)** cho Agent trên thiết bị biên (edge devices) vấp phải rào cản lớn về dung lượng lưu trữ, chi phí tính toán và sự lệch pha ngữ nghĩa giữa các phương thức [78, 80].
* **Cơ sở sinh học & Kiến trúc bộ nhớ**:
  * Mô phỏng lý thuyết CLS kết hợp với hành vi làm sổ lưu niệm (Scrapbook): Gom các dữ liệu đa phương thức rải rác trong ngày thành từng trang sổ (Scrapbook pages) để liên kết nhanh (Hippocampus encoding) [81-83].
  * Hiện tượng **"Quên quang học" (Optical Forgetting)**: Giống như trang sổ phai màu theo thời gian, chi tiết hình ảnh bị mờ đi nhưng cấu trúc sự kiện cốt lõi vẫn được Neocortex lưu giữ [82, 84, 85].
  * Cấu trúc: Scrapbook Pages (lưu bằng chứng đa phương thức) + Episodic Memory Graph (EM-Graph) tổ chức các đường dẫn sự kiện (EM-Paths) [79, 86, 87].
* **Phương pháp kỹ thuật & Cơ chế hoạt động**:
  * *Hợp nhất & Nhận thức Quang học*: Tích hợp dữ liệu ngày thành trang Scrapbook \\(S_t\\). Dùng OCR và mô hình Vision-to-Text (\\(g(Z_t)\\)) tạo chuỗi ngữ nghĩa làm giàu \\(\tilde{T}_t\\), trích xuất thành tập Node lai \\(V_t\\) (gồm cả node văn bản và node thị giác) [83, 86, 88].
  * *EM-Graph & Ma trận Q-matrix*: Xây dựng EM-Graph \\(G=(V,P)\\) với các đường dẫn sự kiện (EM-Paths). Sử dụng **ma trận sự cố nhị phân Q-matrix** (\\(Q \in \{0,1\}^{|P| \times |V|}\\)) giúp truy xuất cực nhanh bằng phép nhân ma trận [87, 89, 90].
  * *Quên quang học (Optical Forgetting)*: Phân rã chất lượng/độ phân giải ảnh theo thời gian \\(\tau\\) (giảm JPEG quality factor Q và scaling S) [85, 91]. Các chi tiết nhỏ biến mất, tập node thu hẹp còn \\(V_t^{(\tau)}\\), các EM-Path không còn mạch lạc sẽ bị cắt tỉa (prune) [92, 93].
* **Kết quả thực nghiệm & Điểm vượt trội**:
  * Đánh giá trên **ATM-Bench** (4 năm dữ liệu cá nhân đa phương thức) [94].
  * ScrapMem (No-Forget) đạt **Joint@10 51.0%, R@10 70.3%** (SOTA trên ATM-Bench, vượt xa ATM-RAG 48.6% và HippoRAG2 46.9%) [95, 96].
  * Bật Optical Forgetting (Timed-Gentle) giúp **cắt giảm 93.0% dung lượng lưu trữ** (từ 4302.9 MiB xuống 299.5 MiB) mà vẫn giữ được trên 90% hiệu năng SOTA (Joint@10 đạt 46.3%) [97, 98].
* **Ý nghĩa đối với đề tài Tiểu luận**: Mở ra hướng đi tiên phong cho **Agent AI đa phương thức trên thiết bị biên**, chứng minh cơ chế "Quên quang học" và chỉ mục ma trận Q-matrix giúp tối ưu hóa dung lượng lưu trữ cực kỳ hiệu quả mà không làm mất khả năng suy luận nguyên nhân - kết quả.

---

### Bảng So Sánh Tổng Hợp Đối Chiếu 6 Kiến Trúc Bộ Nhớ Kép

| Kiến trúc | Loại bộ nhớ (Memory Types) | Backend / Thuật toán chủ đạo | Cơ chế Hợp nhất (Consolidation Mechanism) | Ưu điểm cốt lõi | Nhược điểm / Hạn chế |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **CLS (O'Reilly et al., 2011)** [1, 5] | Hippocampal Episodic & Neocortical Semantic [5] | Mạng Neural Leabra, Pattern Separation (DG) & Completion (CA3) [8, 9, 23] | Interleaved Replay trong giấc ngủ SWS (Sharp-wave ripples) [16, 18, 19] | Đặt nền tảng sinh học thần kinh vững chắc; chống quên thảm khốc [3, 16] | Nghiên cứu ở cấp độ mô phỏng mạng nơ-ron sinh học, chưa phải framework cho LLM Agent [1, 99] |
| **CraniMem (2026)** [29] | Bounded Episodic Buffer & Semantic Knowledge Graph [29, 32] | Cổng RAS Filter, Utility Tagging, Graph Linkage Engine [33, 34, 36] | Prioritized Replay dựa trên Utility Score & Tần suất truy cập [34, 36] | Khả năng chống tiêm nhiễu (\\(\Delta_{noise}\\)) cực tốt; bộ nhớ có giới hạn [29, 39] | Độ trễ (latency) tăng do chu kỳ hợp nhất đồ thị tri thức [39, 100] |
| **HEMA (2025)** [42] | Compact Memory (1 câu) & Vector Memory (Verbatim Chunks) [42, 46] | Distil-PEGASUS Summarizer, FAISS IVF-4096, Cosine Similarity [48, 49, 101] | Summary-of-Summaries (SoS) định kỳ 100 turns & Age-weighted Forgetting [47, 50] | Giữ Prompt budget < 3.5K tokens cho hội thoại hàng trăm lượt; recall đạt 87% [42, 55] | Tóm tắt có nguy cơ bỏ sót chi tiết nhỏ nếu truy vấn sau này không có từ khóa gợi mở [102] |
| **HippoRAG (2024)** [57, 58] | OpenIE Knowledge Graph (Hippocampal Index) & Text Corpus [58] | OpenIE Triple Extraction, Personalized PageRank (PPR) [58] | Bổ sung linh hoạt các đỉnh/cạnh mới vào Đồ thị Tri thức không cần retraining [58] | Trích xuất liên tưởng xuất sắc; suy luận đa chặng (multi-hop) vượt trội [58] | Phụ thuộc vào chất lượng trích xuất OpenIE; chi phí dựng đồ thị ban đầu cao [58] |
| **Human-Inspired (2026)** [60] | 3 Tiers: Short-term Hot Cache, Warm Episodic Vector, Long-term KG [65] | Importance Scoring, Exponential Decay, Hybrid GraphRAG, Engram Maturation [66, 68, 71, 72] | Offline Batch Consolidation (Sleep-phase) & Reconsolidation khi trích xuất [66, 72] | Khung vòng đời bộ nhớ hoàn chỉnh nhất (6 cơ chế sinh học); quản lý 6 cấp độ quên [60, 69] | Phức tạp trong cài đặt; một số cơ chế (như Maturation) cần thời gian dài để phát huy [103, 104] |
| **ScrapMem (2026)** [78, 79] | Scrapbook Multimodal Pages & Episodic Memory Graph (EM-Graph) [79, 83, 87] | OCR, Vision-to-Text, Node Lai (Text+Vision), Q-matrix Matching [86, 88-90] | Nén ảnh quang học theo thời gian (Optical Forgetting) & Cắt tỉa EM-Path [79, 85, 93] | Cắt giảm 93% dung lượng lưu trữ đa phương thức; tối ưu cho thiết bị biên [79, 97] | Phụ thuộc vào chất lượng mô hình nhận thức thị giác/OCR; dễ mất chi tiết rất nhỏ khi nén sâu [105, 106] |

---

💡 **Gợi ý bước tiếp theo**: Bạn có muốn tôi giúp lập dàn ý chi tiết cho bài **Tiểu luận chuyên ngành** dựa trên sự kết hợp giữa khung lý thuyết của CLS/Human-Inspired và các cơ chế kỹ thuật thực thi của CraniMem, HEMA, HippoRAG, ScrapMem không?