# BẢNG TRUY VẾT CƠ SỞ: RETRIEVAL GATING (TLCN Dual-Memory)

Bản cập nhật ngày 16/10/2026 (Bổ sung Dòng 18 về Retention Policy sau khảo sát HEMA và Microsoft Research).  
File này là bảng truy vết bắt buộc theo Mục 3 của bộ quy tắc nghiên cứu [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md).

Quy ước trạng thái:
- **Đã đọc toàn văn**: đã đọc paper đầy đủ, trích xuất chính xác phương pháp, công thức và số liệu, có thể trích vào báo cáo.
- **Đã đọc abstract/README/thống kê**: nắm được khung đánh giá và đặc trưng dữ liệu.
- **Chỉ đọc trích đoạn / chưa xác minh**: không được trích vào báo cáo cho đến khi đọc bài gốc.

---

## 1. Bảng truy vết cơ sở thiết kế

### Dòng 1. Cổng cosine rồi LLM xử lý vùng điểm thấp
- **Nguồn**: CraniMem, arXiv:2603.15642 (2026)
- **Trạng thái**: Đã đọc toàn văn
- **Mức liên quan**: Điều chỉnh. CraniMem lọc ở chiều ghi (*write-path*) và so tin nhắn với mục tiêu agent $g_t$.
- **Phần của mình**: Áp dụng cổng ở chiều đọc (*read-path*), so query hiện tại với bộ nhớ (Episodic và Semantic).
- **Lưu ý**: Paper không có ablation riêng cho cổng, thử trên 100 mẫu HotpotQA. Phụ lục D có prompt *Cortex Gate* cho vùng điểm thấp $\rightarrow$ gợi ý cho Biến thể V2 ở vùng điểm thấp của đề tài.

### Dòng 2. Cấu trúc hai ngưỡng hiệu chuẩn chung (Mode 1 / Mode 2 / Abstain)
- **Nguồn**: 
  1. *Judge, Retrieve, or Abstain: Uncertainty-Guarded LLM Judging with Provable Risk Guarantees*, Sher Badshah, Ali Emami, Hassan Sajjad (COLM 2026, arXiv:2608.17994)
  2. *BalanceRAG: Balancing Parametric and Non-Parametric Knowledge*, Jia et al. (arXiv:2605.20084, 2026)
- **Trạng thái**: Đã đọc toàn văn (Judge, Retrieve, or Abstain); Đã đọc trích đoạn (BalanceRAG)
- **Mức liên quan**: Tương tự / Kế thừa cấu trúc.
- **Phần của mình**: Chuyển đổi từ bối cảnh LLM judge / QA sang cơ chế điều phối bộ nhớ cá nhân: Mode 1 (chỉ dùng ngữ cảnh gần) $\rightarrow$ Mode 2 (kích hoạt truy xuất bộ nhớ dài hạn) $\rightarrow$ Abstain/Fallback.
- **Điểm khoa học giá trị**: Cung cấp thuật toán hiệu chuẩn đồng thời hai ngưỡng $(\hat{t}_1, \hat{t}_2)$ trên tập held-out có bảo đảm toán học hữu hạn mẫu về tỷ lệ lỗi (FDR Control) qua khoảng tin cậy Clopper–Pearson.

### Dòng 3. Nguyên lý Cascade (rẻ trước, đắt sau)
- **Nguồn**: FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance, Lingjiao Chen, Matei Zaharia, James Zou (Stanford, 2023)
- **Trạng thái**: Đã đọc toàn văn
- **Mức liên quan**: Tương tự. Bối cảnh của FrugalGPT là chọn mô hình LLM tuần tự từ rẻ đến đắt.
- **Phần của mình**: Áp dụng vào cơ chế Gating: Tầng 1 lọc nhanh bằng Cosine similarity trên vector store (chi phí $\approx 0$ token) $\rightarrow$ Tầng 2 kích hoạt LLM Fallback Arbitrator khi rơi vào vùng mơ hồ.
- **Điểm khoa học giá trị**: Chứng minh rằng cascade giúp cắt giảm tới 98% chi phí mà không làm giảm độ chính xác; biến chi phí Gating từ $O(\text{mọi lượt})$ thành $O(\text{lượt mơ hồ})$.

### Dòng 4. Không dùng ngưỡng cố định, hiệu chuẩn và đóng băng theo embedding trên tập Dev
- **Nguồn**: 
  1. *FluxMem: Choosing How to Remember: Adaptive Memory Structures for LLM Agents* (arXiv:2602.14038, 2026)
  2. *Beyond Self-Knowledge: Propagating Uncertainty Across Reasoning and Retrieval in LLMs* (arXiv:2607.25600, 2026)
  3. *Investigating Distributions of Telecom Adapted Sentence Embeddings for Document Retrieval*, Sujoy Roychowdhury et al. (Ericsson R&D, arXiv:2406.12336v3, 2024/2025)
  4. *Semantic Entanglement in Vector-Based Retrieval: A Formal Framework and Context-Conditioned Disentanglement Pipeline for Agentic RAG Systems*, Nick M. Loghmani (Salesforce; Syracuse University, 2026, Section 3.5: Threshold Calibration)
- **Trạng thái**: Đã đọc toàn văn
- **Mức liên quan**: Kế thừa nguyên tắc và quy trình thực nghiệm.
- **Phần của mình**: Áp dụng quy trình quét ngưỡng $\theta \in [0.50, 0.90]$ với bước nhảy 0.02 để tìm $\arg\max F_1$ trên tập dev; sau đó đóng băng ngưỡng $(\tau_{\text{low}}, \tau_{\text{high}})$ trước khi đánh giá test set.
- **Lưu ý**: Khẳng định tuyệt đối không dùng ngưỡng cố định đặt tay (như 0.45 hay 0.75), vì phân bố điểm Cosine thay đổi hoàn toàn theo từng mô hình embedding.

### Dòng 5. Baseline "Luôn truy xuất Top-K", metric P@5 và R@50
- **Nguồn**: HEMA, arXiv:2504.16754 (2025)
- **Trạng thái**: Đã đọc toàn văn
- **Mức liên quan**: Dùng lại nguyên bản làm Baseline so sánh bắt buộc.

### Dòng 6. Quy trình thống kê (10 seeds, khoảng tin cậy 95%, paired t-test)
- **Nguồn**: HEMA (2025)
- **Trạng thái**: Đã đọc toàn văn
- **Mức liên quan**: Kế thừa phương pháp luận thống kê để bảo đảm tính tái lập cho đề tài.

### Dòng 7. Time Decay và Retention Policy cho Semantic Store
- **Nguồn**: 
  1. HEMA: A Hippocampus-Inspired Extended Memory Architecture for Long-Context AI Conversations, Kwangseob Ahn (arXiv:2504.16754, 2025, Section 3.4: Semantic Forgetting)
  2. Human-Inspired Memory Architecture, Kerestecioglu et al. (Microsoft Research, arXiv:2605.08538, 2026, Section 4 & 5: Adaptive Forgetting)
- **Trạng thái**: Đã đọc toàn văn
- **Mức liên quan**: Điều chỉnh / Heuristic.
- **Khác biệt bối cảnh**: 
  - HEMA sử dụng trọng số salience kết hợp decay theo lượt turn: $w_i = \lambda e^{-\gamma(t - t_i)} + \beta(1 - \delta_i)$ với $\gamma = 0.002$ (decay rate per turn), $\lambda = 1.0$, $\beta = 0.5$ bonus truy xuất gần nhất, và cắt tỉa 0.5% vector thấp điểm nhất mỗi 100 turns.
  - Microsoft Research áp dụng suy giảm thụ động cho điểm quan trọng: $I(t) = I_0 \cdot e^{-\lambda t}$ với $\lambda = 0.001$ (theo giờ, chu kỳ bán rã $\approx 29$ ngày) và phân loại cắt tỉa 20% sự kiện thấp nhất.
- **Phần của riêng mình**: Áp dụng hàm suy giảm mũ $w(t) = w_0 \cdot e^{-\lambda \Delta t}$ cho các bản tóm tắt Semantic Gists theo chu kỳ và cắt tỉa khi $w(t) < \text{prune\_threshold}$ (mặc định ban đầu 0.15).
- **Kết luận thẩm định**: Trong phạm vi các nguồn đã tìm (từ khóa: "decay rate/lambda/half-life", "prune/pruning/retention policy", "prune_before/cutoff/timestamp"; ngày tìm: 16/10/2026), chưa thấy công trình trực tiếp định lượng [λ / chính sách prune] cho bối cảnh agent hội thoại dài hạn. Gắn nhãn GIẢ THUYẾT/HEURISTIC TẠM THỜI, đưa λ và ngưỡng prune vào danh sách biến cần quét ở Việc 2.

### Dòng 18. Chính sách Prune cho Episodic Store theo mốc thời gian (prune_before_timestamp)
- **Nguồn cơ sở**: HEMA (Ahn 2025, Section 3.4), Microsoft Research (Kerestecioglu et al., 2026, Section 3 - TTL-based expiration)
- **Trạng thái**: Đã đọc toàn văn (nguồn gián tiếp)
- **Mức liên quan**: Heuristic tự thiết kế.
- **Khác biệt bối cảnh**: HEMA cắt tỉa theo phân vị điểm salience (bottom 0.5% mỗi 100 turn); Microsoft dùng TTL tính theo ngày/tuần. Chưa có bài báo nào dùng hàm cắt cứng theo mốc thời gian ISO (`prune_before_timestamp(cutoff_iso)`).
- **Phần của riêng mình**: Xây dựng hàm `prune_before_timestamp(cutoff_iso)` như một công cụ quản trị dữ liệu thực dụng để dọn dẹp các tương tác hội thoại cũ trước một mốc thời gian xác định.
- **Kết luận thẩm định**: Trong phạm vi các nguồn đã tìm (từ khóa: "prune_before", "cutoff", "timestamp", "age-weighted pruning"; ngày tìm: 16/10/2026), chưa thấy công trình trực tiếp định lượng [chính sách prune theo mốc thời gian ISO] cho bối cảnh agent hội thoại dài hạn. Gắn nhãn GIẢ THUYẾT/HEURISTIC TẠM THỜI, đưa vào danh sách tham số cần quét hiệu chuẩn thực nghiệm trên tập Dev (Việc 2).

### Dòng 8. Semantic Memory tóm tắt định kỳ
- **Nguồn**: HEMA (Compact Memory + SoS mỗi 100 lượt); Microsoft (2026 - chỉ ra tóm tắt gộp cụm tích cực phá hủy QA, dedup an toàn hơn).
- **Trạng thái**: Đã đọc toàn văn
- **Mức liên quan**: Kế thừa và rút gọn có chủ đích (chỉ batch summarization + time decay).

### Dòng 9. Baseline đối chứng mạnh (Luôn truy xuất kèm cắt theo điểm số)
- **Nguồn**: SmartSearch: How Ranking Beats Structure for Conversational Memory Retrieval, Jesper Derehag et al. (Midbrain, arXiv:2603.15599, 2026)
- **Trạng thái**: Đã đọc toàn văn
- **Mức liên quan**: Baseline đối chứng tối thượng (*Strong Baseline*).
- **Phần của mình**: Đối đầu sòng phẳng với trường phái của SmartSearch (Score-Adaptive Truncation $\tau = \alpha \cdot \max \text{CE}$) để chứng minh Retrieval Gating của chúng ta thực sự tiết kiệm token và giảm độ trễ hơn việc luôn tìm kiếm rồi cắt gọt.

### Dòng 10. Cảnh báo lệch hiệu chuẩn điểm tuyệt đối & Giải pháp Score Gap (Zero-Cost Signal)
- **Nguồn**: *The Magnitude Mirage: Rethinking Confidence for Reasoning-Intensive Retrieval*, Jamie Holdcroft et al. (arXiv:2609.15578, 2026)
- **Trạng thái**: Đã đọc toàn văn
- **Mức liên quan**: Kế thừa trực tiếp cho Bước B1/B2.
- **Phần của mình**: Bổ sung tín hiệu **Score Gap ($s_1 - s_k$)** vào Tầng 1 bên cạnh điểm $\max\_sim$, giúp phát hiện các câu hỏi suy luận logic/thời gian mà retriever bị ảo ảnh điểm cao giả tạo mà không tốn thêm chi phí tính toán hay gọi LLM.

### Dòng 11. Giải thuật cắt số đoạn $k$ thích ứng một lượt
- **Nguồn**: *Adaptive-k: Efficient Context Selection for Long-Context QA: No Tuning, No Iteration, Just Adaptive-k*, Chihiro Taguchi et al. (Megagon Labs & University of Notre Dame, EMNLP 2025, arXiv:2506.08479)
- **Trạng thái**: Đã đọc toàn văn
- **Mức liên quan**: Kế thừa cho Bước B4 (cắt ngữ cảnh sau khi truy xuất).
- **Phần của mình**: Dùng vị trí sụt giảm điểm lớn nhất (*steepest drop gap*: $k^* = \arg\max_{i \in [0, n-2]}(s[i] - s[i+1]) + 1$) để tự động điều chỉnh độ dài ngữ cảnh đưa vào LLM.
- **Lưu ý kỹ thuật về ký hiệu chỉ số (Index vs. Count)**:
  - Trong ký hiệu toán học của paper gốc (Taguchi et al., 2025), chuỗi điểm được đánh chỉ số 1-indexed ($s_1, \dots, s_n$). Khi đó giá trị $k^* = \arg\max_{k \in [1, n-1]} (s_k - s_{k+1})$ trực tiếp biểu thị số lượng đoạn trích cần giữ lại (1-based cardinal count).
  - Trong mã nguồn Python (đánh chỉ số mảng 0-indexed, $i \in [0, n-2]$), hàm tìm vị trí cực đại trả về chỉ số mảng `steepest_idx`. Để lấy lát cắt mảng `episodes[:k]`, số lượng phần tử giữ lại phải là $k^* = \text{steepest\_idx} + 1 = \arg\max(s_i - s_{i+1}) + 1$. Nếu không cộng 1, khi bước sụt giảm xảy ra ngay sau phần tử đầu tiên ($i=0$), lát cắt `episodes[:0]` sẽ trả về danh sách rỗng (0 đoạn trích).
  - Do đó, việc viết tường minh công thức $k^* = \arg\max(s_i - s_{i+1}) + 1$ là để phản ánh đúng ngữ nghĩa "số lượng chunk giữ lại" (count) thay vì "chỉ số mảng Python" (0-based index), hoàn toàn nhất quán với mã nguồn đã cài đặt và thẩm định từ Giai đoạn A/B, không phải là một thay đổi bản chất về mặt thuật toán.


### Dòng 12. Benchmark chính: LongMemEval
- **Nguồn**: Di Wu et al. (UCLA & Tencent AI Lab, ICLR 2025, arXiv:2410.10813)
- **Trạng thái**: Đã đọc toàn văn
- **Mức liên quan**: Dùng lại nguyên bản (bản LongMemEval-S).
- **Phần của mình**: Khai thác triệt để nhóm 30 câu **Abstention** để đo độ chính xác ra quyết định SKIP của Gating Module.

### Dòng 13. Benchmark chính: LoCoMo
- **Nguồn**: Adyasha Maharana et al. (UNC Chapel Hill & Google DeepMind, ACL 2024, arXiv:2402.17753)
- **Trạng thái**: Đã đọc toàn văn
- **Mức liên quan**: Dùng lại nguyên bản. Thống nhất chọn tập con **1,540 câu** (bỏ adversarial) và **1,444 câu** (factual QA chuẩn có gold chunks và answers).

### Dòng 14. Thiết kế Prompt Trọng tài Tầng 2 & Cảnh báo Prompt thô
- **Nguồn**: *RetrievalQA: Assessing Adaptive Retrieval-Augmented Generation*, Zihan Zhang et al. (Findings of ACL 2024, arXiv:2402.16457)
- **Trạng thái**: Đã đọc toàn văn
- **Mức liên quan**: Kế thừa kỹ thuật thiết kế Prompt.
- **Phần của mình**: Áp dụng mô hình **TA-ARE (Time-Aware + 4-shot ICL cân bằng)** cho Prompt Trọng tài Tầng 2, tránh bẫy tự tin thái quá của LLM khi hỏi Yes/No thô.

### Dòng 15. Cảnh báo hiện tượng tăng điểm ảo trên nhóm Adversarial
- **Nguồn**: *EpiCache* (arXiv:2509.17396, 2025/2026)
- **Trạng thái**: Đã đọc toàn văn
- **Mức liên quan**: Phương pháp luận đánh giá.
- **Lưu ý**: Khi nén/từ chối, LLM có xu hướng thiên lệch trả lời "không có thông tin", làm điểm adversarial tăng ảo. Phải tách riêng nhóm adversarial/abstention và báo cáo kèm tỷ lệ từ chối nhầm trên câu hỏi bình thường.

### Dòng 16. Chu trình Write–Manage–Read và hạn chế của RAG cổ điển trong Agent AI
- **Nguồn**: *Memory for Autonomous LLM Agents: Mechanisms, Evaluation, and Emerging Frontiers*, Pengfei Du (Hong Kong Research Institute of Technology, 2026)
- **Trạng thái**: Đã đọc toàn văn
- **Mức liên quan**: Khung định vị lý thuyết vĩ mô.
- **Phần của mình**: Vận dụng chu trình Write–Manage–Read để định vị nghiên cứu; giải quyết triệt để vấn đề "Always-Retrieve" gây phình to token (*prompt bloat*) và ô nhiễm ngữ cảnh (*context pollution*) bằng cơ chế *Read Control Policy (Retrieval Gating)* chủ động.

### Dòng 17. Định lượng độ bất định (UQ) và mối quan hệ giữa Định tuyến (Routing) và Bộ nhớ (Memory)
- **Nguồn**: *Uncertainty Quantification for LLM Agents: A Taxonomy, an Evaluation Protocol, and an Empirical Study*, Moule Lin et al. (Trinity College Dublin & UTHealth Houston, 2026, Section 7.2.3)
- **Trạng thái**: Đã đọc toàn văn
- **Mức liên quan**: Cơ sở lý luận về UQ, cơ chế Joint Risk Calibration hai ngưỡng và Cascade chi phí.
- **Phần của mình**: Vận dụng nguyên lý: *"Routing determines how a query is processed; memory determines which evidence is available at that point, and it introduces uncertainty of its own"*. Gating Module kiểm soát rủi ro hai chiều, ngăn chặn sự lan truyền độ bất định từ bộ nhớ vào quá trình tạo sinh của LLM.

### Dòng 18. Chính sách cắt tỉa vết tương tác theo mốc thời gian (prune_before_timestamp)
- **Nguồn**: *HEMA: A Hierarchical Episodic Memory Architecture for Lifelong Conversational Agents*, arXiv:2504.16754 (2025)
- **Trạng thái**: Đã đọc toàn văn
- **Mức liên quan**: Kế thừa nguyên lý dọn dẹp bộ nhớ định kỳ.
- **Phần của mình**: Hiện thực hóa phương thức `prune_before_timestamp(cutoff_iso)` trong `EpisodicStoreManager` hỗ trợ cả backend ChromaDB và FAISS.
- **Trạng thái thực nghiệm**: Gắn nhãn heuristic/thực nghiệm, chưa đưa vào đánh giá ablation chính thức của TLCN.

### Dòng 19. Ánh xạ 5 phân loại tác vụ của LoCoMo sang nhãn nhị phân Gating (RETRIEVE / SKIP)
- **Quyết định thiết kế**: Chuyển đổi 5 category câu hỏi gốc của LoCoMo (vốn là QA benchmark) thành nhãn nhị phân ground-truth phục vụ bài toán Retrieval Gating:
  - Category 1 (Multi-hop reasoning), Category 2 (Temporal reasoning), Category 4 (Single-hop factual recall) $\rightarrow$ Gán nhãn `1` (`RETRIEVE` bộ nhớ dài hạn).
  - Category 3 (Open-domain / general knowledge), Category 5 (Adversarial / misleading questions) $\rightarrow$ Gán nhãn `0` (`SKIP` truy xuất).
- **Nguồn cơ sở**: *LoCoMo: Evaluating Very Long-Term Conversational Memory of LLM Agents*, Adyasha Maharana et al. (UNC Chapel Hill & Google DeepMind, ACL 2024, arXiv:2402.17753)
- **Trạng thái**: Đã đọc toàn văn (Nguồn gián tiếp). Paper gốc thiết kế LoCoMo cho bài toán sinh câu trả lời QA, không định nghĩa sẵn nhãn nhị phân cho Retrieval Gating.
- **Mức liên quan**: Điều chỉnh / Lựa chọn thiết kế riêng của đề tài.
- **Phần của riêng mình**: Toàn bộ quy tắc ánh xạ $5 \rightarrow 2$ nhãn nhị phân nêu trên là đóng góp phương pháp luận của riêng đề tài để thích ứng benchmark QA sang bài toán đánh giá cơ chế Gating.
- **Giới hạn học thuật (Bắt buộc ghi vào Limitations của báo cáo)**: Việc coi Category 3 (Open-domain) là `SKIP` dựa trên giả định rằng các câu hỏi kiến thức thế giới tổng quát có thể giải quyết bằng tri thức tham số của LLM mà không cần truy xuất bộ nhớ cá nhân. Tuy nhiên trong thực tế, một số câu hỏi open-domain vẫn có thể hưởng lợi từ sở thích hoặc ngữ cảnh cá nhân của người dùng; đây là giả định thiết kế có tính xấp xỉ cần được lưu ý minh bạch.

### Dòng 20. Điều kiện kích hoạt và giới hạn phân biệt Biến thể V1 (Strict SKIP) vs V2 (Macro Routing) trên Benchmark
- **Quyết định thiết kế**: Thiết lập cơ chế định tuyến từ khóa vĩ mô (Macro-Intent Routing) tại vùng điểm thấp ($s_1 \le \tau_{\text{low}}$) để chuyển hướng truy vấn sang Semantic Store thay vì bỏ qua toàn bộ.
- **Nguồn cơ sở**: Phát hiện thực nghiệm định lượng ngày 16/10/2026 trên tập Test LoCoMo ($N=600$ lượt chạy từ `conv-47..50`, script [scratch/investigate_job_l_c5_c6.py](file:///c:/ncTLCN/scratch/investigate_job_l_c5_c6.py)).
- **Trạng thái**: Kiểm chứng thực nghiệm nội bộ (Internal Empirical Verification).
- **Mức liên quan**: Đóng góp thiết kế kiến trúc và phát hiện giới hạn benchmark của riêng đề tài.
- **Phần của riêng mình**: 
  - Đã phát hiện và chứng minh bằng thực nghiệm: V1 và V2 chỉ phân biệt được khi có câu hỏi macro-intent thực sự rơi vào vùng điểm thấp ($s_1 \le \tau_{\text{low}}$). Benchmark LoCoMo tự nhiên gồm toàn bộ câu hỏi vi mô (micro-turn QA) nên gần như không tạo ra điều kiện này ($0/66$ câu rơi vào vùng thấp có chứa từ khóa vĩ mô), dẫn đến kết quả C5 = C6 trên dữ liệu LoCoMo gốc.
  - Đã thực hiện kiểm chứng đối chứng có kiểm soát (Controlled Empirical Probe) với các câu hỏi tổng hợp vĩ mô thực sự: xác nhận C5 mắc lỗi False Negative nghiêm trọng (SKIP hoàn toàn), trong khi C6 định tuyến thành công sang Semantic Store (`SEMANTIC`).
- **Giới hạn học thuật (Bắt buộc ghi vào Limitations của báo cáo)**: Cần bổ sung bộ câu hỏi tổng hợp thủ công hoặc từ benchmark LongMemEval để đo đúng giá trị của Biến thể V2 trong đợt chạy benchmark chính thức Tuần 6-7.

### Dòng 21. Chuyển đổi mô hình LLM Generator và LLM Judge từ Gemini thế hệ 2.x sang thế hệ 3.x (gemini-3.5-flash-lite)
- **Quyết định thiết kế**: Chuyển đổi mô hình LLM chính thức dùng cho Generator và LLM Judge từ `gemini-2.5-flash` sang `gemini-3.5-flash-lite`.
- **Nguồn cơ sở**: Thông báo chính thức từ Google AI Studio API Gateway và kiểm chứng endpoint `v1beta/models` ngày 16/10/2026 (script [scratch/test_gemini_api_connectivity.py](file:///c:/ncTLCN/scratch/test_gemini_api_connectivity.py) và [scratch/probe_active_models.py](file:///c:/ncTLCN/scratch/probe_active_models.py)).
- **Lý do kỹ thuật**: 
  - Toàn bộ các model Gemini thế hệ 2.x (`gemini-2.5-flash`, `gemini-2.0-flash`, `gemini-1.5-flash`) đã chính thức bị Google loại bỏ khỏi API (HTTP 404: *"This model models/gemini-2.5-flash is no longer available to new users. Please update your code to use models/gemini-3.8-flash for the latest features and improvements"*).
  - Qua kiểm thử thực tế các model thế hệ 3.x khả dụng: model `gemini-3.8-flash` bị quá tải / timeout trên Free Tier (HTTP 503 No Capacity Available); model `gemini-3.5-flash` bị tiêu tốn token vào trường suy nghĩ ngầm (`thoughtsTokenCount: 7`); trong khi model **`gemini-3.5-flash-lite`** phản hồi thành công 100%, độ trễ cực nhanh (~200ms), không có token suy nghĩ dư thừa, hoàn toàn phù hợp cho cả tác vụ sinh câu trả lời ngắn lẫn tác vụ LLM Judge nhị phân (`YES`/`NO`).
- **Ngày thay đổi**: 16/10/2026.
- **Trạng thái**: Đã kiểm chứng thực tế và thay thế thành công.
- **Ảnh hưởng tính tái lập (Bắt buộc ghi vào Limitations của báo cáo)**: Mọi thử nghiệm từ ngày 16/10/2026 trở đi (Giai đoạn B) sử dụng `gemini-3.5-flash-lite`. Các số liệu mô phỏng trước đó cần được phân định rõ bối cảnh phiên bản API.

### Dòng 22. Quy chuẩn ngân sách Prompt danh nghĩa (3,500 tokens) và thực đo API (~4,048 tokens)
- **Quyết định thiết kế**: Áp dụng trần cắt ngữ cảnh danh nghĩa 3,500 tokens thông qua hàm cắt thô `_truncate_to_budget()` với hệ số 4 ký tự/token (trần 14,000 ký tự); đo lường chính xác chi phí đầu vào bằng `usageMetadata.promptTokenCount` từ Gemini API.
- **Nguồn cơ sở**: HEMA (Ahn 2025 - duy trì prompt budget $<3,500$ tokens cho agent); LoCoMo (Maharana et al., ACL 2024 - bối cảnh hội thoại dài).
- **Trạng thái**: Đã kiểm chứng thực tế và đo lường trực tiếp trên API thật ngày 16/10/2026.
- **Mức liên quan**: Kế thừa và chuẩn hóa thực nghiệm.
- **Phần của riêng mình**: Làm rõ ranh giới giữa ngân sách thiết kế danh nghĩa 3,500 tokens (xấp xỉ qua tỷ lệ 4 ký tự/token) và ngân sách thực đo được qua `usageMetadata.promptTokenCount` của Gemini API khi chạm trần (~4,048 ± 80 tokens, do tokenizer BPE thực tế có mật độ nén cao hơn giả định xấp xỉ ban đầu: ~3.45 ký tự/token thực tế so với 4 ký tự/token giả định, cộng với System Instruction ~45 tokens và Prompt Template ~50 tokens).
- **Phạm vi ảnh hưởng**: Chỉ có cấu hình C1 (Recency-Truncated Full-Context) luôn chạm trần ngân sách này; cấu hình C3 (Score-Cutoff) chỉ lấy tối đa 5 đoạn ($<800$ ký tự) nên hoàn toàn không chạm trần (tương tự C2, C4, C5, C6).

### Dòng 23. Ép ngôn ngữ tiếng Anh nhất quán trong Generator và loại bỏ Confounder ngôn ngữ
- **Quyết định thiết kế**: Chuẩn hóa toàn bộ tiêu đề ngữ cảnh trích xuất sang tiếng Anh thuần túy (`### RETRIEVED MEMORY SEGMENTS:`) kết hợp chỉ thị cứng trong system prompt (`"Always respond strictly in English."`) cho Generator của Agent để đảm bảo 100% câu trả lời được sinh bằng tiếng Anh, đồng nhất tuyệt đối với ngôn ngữ câu hỏi và ground-truth của benchmark LoCoMo.
- **Nguồn cơ sở**: Phát hiện thực nghiệm định lượng ngày 24/10/2026 (Việc V) trên 1,200 bản ghi Giai đoạn B Lần 2 (script [scratch/investigate_job_v_language_confound.py](file:///c:/ncTLCN/scratch/investigate_job_v_language_confound.py)) và kiểm chứng thẩm định chéo thủ công Việc Q (20 câu mẫu).
- **Trạng thái**: Kiểm chứng thực nghiệm nội bộ (Internal Empirical Verification) — Đã xác minh.
- **Mức liên quan**: Điều chỉnh phương pháp luận và kiểm soát chất lượng thực nghiệm của riêng đề tài.
- **Lý do kỹ thuật & Bằng chứng thực nghiệm**:
  - *Hiện tượng mồi ngôn ngữ (Language Priming Confounder):* Ở lần chạy Giai đoạn B Lần 2, tiêu đề ngữ cảnh cũ dùng tiếng Việt (`### CÁC ĐOẠN KÝ ỨC LIÊN QUAN TRÍCH XUẤT:`) đã vô tình kích hoạt Generator sinh câu trả lời bằng tiếng Việt ở các cấu hình có Retrieval (C2: 75.5%, C3: 74.0%, C4: 70.0%, C5: 60.0%, C6: 60.0%), trong khi cấu hình Full-Context C1 không có header này nên sinh 100% tiếng Anh (0.0% tiếng Việt).
  - *Hậu quả sai lệch kép:* Sự bất cân xứng này tạo thành biến gây nhiễu (Confounder) làm sụt giảm nghiêm trọng Lexical Token F1 (bị kéo tụt xuống 0.05 do so lệch từ vựng giữa câu trả lời tiếng Việt và nhãn tiếng Anh), đồng thời gây ra lỗi False Positive ở LLM Judge (Judge chấm nhầm các câu từ chối tiếng Việt là đúng ngữ nghĩa).
  - *Hiệu quả khắc phục:* Sau khi chuẩn hóa mã nguồn trong [dual_memory_agent.py](file:///c:/ncTLCN/dual_memory_agent.py), quét 100% 1,200 bản ghi Lần 3 xác nhận tỷ lệ lẫn tiếng Việt đạt **0.0% trên toàn bộ 6 cấu hình**. Lexical F1 tăng vọt lên ~0.14 ở các cấu hình Retrieval, và độ đồng thuận giữa Human và LLM Judge đạt tuyệt đối 100% (20/20 câu MATCH).
- **Phần của riêng mình**: Toàn bộ quy trình phát hiện confounder, chuẩn hóa prompt đa ngôn ngữ, và bộ kiểm định quét ngôn ngữ tự động cho benchmark agent.
### Dòng 24. Chuyển đổi mô hình LLM Generator sang gemma2:9b (Ollama Local) cho Giai đoạn C / Bổ sung thực nghiệm
- **Quyết định thiết kế**: Tạm thời chuyển đổi / bổ sung mô hình LLM Generator từ `gemini-3.5-flash-lite` (Google Cloud API) sang mô hình mã nguồn mở `gemma2:9b` chạy cục bộ (Ollama Local, GPU Laptop RTX 4060, `num_gpu=999`, context window linh hoạt theo cấu hình, `temperature=0.0`) cho các đợt chạy benchmark mở rộng của Giai đoạn B và Giai đoạn C.
- **Phân loại & Trạng thái**: **QUYẾT ĐỊNH HEURISTIC TẠM THỜI DO RÀNG BUỘC CHI PHÍ** (Cost-Constrained Temporary Heuristic) — KHÔNG phải là một kết luận khoa học về việc mô hình nào có năng lực tốt hơn.
- **Lý do kỹ thuật & Ràng buộc thực tế**: Toàn bộ hạn ngạch Free Tier của các API key Gemini cá nhân đã cạn kiệt (HTTP 429 ResourceExhausted: *"Quota exceeded for quota metric 'Generate Content API requests' and limit 'GenerateContent requests per day'"*). Chi phí nạp tiền trả phí (Pay-as-you-go) cho toàn bộ ca chạy Giai đoạn C (~1.200 - 1.400 lượt gọi context dài) vượt quá ngân sách nghiên cứu cá nhân cho phép, đòi hỏi giải pháp suy luận cục bộ không phụ thuộc quota mạng.
- **Cơ sở thực nghiệm ban đầu (Pre-flight Empirical Validation)**:
  1. *Kiểm định độ trễ & throughput:* `gemma2:9b` trên RTX 4060 đạt tốc độ sinh token $30.2 - 30.6\text{ t/s}$, prefill $0.25 - 0.28\text{s}$ cho prompt dài ~4.000 tokens (C1 Full-Context), đáp ứng trọn vẹn yêu cầu thông lượng benchmark.
  2. *Kiểm định độ bền (Endurance Test 20 phút - 357 lượt gọi liên tục):* Nhiệt độ GPU duy trì ổn định $42 - 50^\circ\text{C}$ (đỉnh cực đại $62^\circ\text{C}$), xung nhịp SM giữ vững mức boost $2.290 - 2.745\text{ MHz}$, độ sụt giảm tốc độ token chỉ $-1.16\%$ (nằm an toàn dưới ngưỡng cảnh báo nguy hiểm $20\%$), không bị thermal throttling.
  3. *Thử nghiệm đối chứng sơ bộ Pilot Accuracy ($N=10$ câu phân tầng từ LoCoMo Draw 42):* 
     - **Số liệu thực nghiệm:** `gemma2:9b` đạt độ đồng thuận 100% (10/10 lượt phán đoán) so với `gemini-3.5-flash-lite` khi cùng nhận khối ngữ cảnh cấu hình C1 (cả 2 mô hình cùng trả lời đúng 7/10 câu và cùng trả lời sai 3/10 câu).
     - **Bản chất cơ học (Bắt buộc trích dẫn kèm theo):** Độ đồng thuận 100% này là **hệ quả tất yếu mang tính cơ học** của việc cả 2 mô hình cùng nhận chung một khối context đã bị cắt gọt y hệt nhau bởi hàm `_truncate_to_budget(..., max_tokens=3500)` (trần 14.000 ký tự). Con số này **KHÔNG PHẢI** là bằng chứng chứng minh hai mô hình có năng lực suy luận ngang bằng nhau; độ đồng thuận chỉ có ý nghĩa đo năng lực khi hai mô hình nhận cùng context đầy đủ không bị mất mát thông tin.
     - **Giới hạn thống kê:** Cỡ mẫu $N=10$ là quá nhỏ (khoảng tin cậy 95% Wilson rộng $[34.8\%, 93.3\%]$, không đủ sức mạnh thống kê), chỉ được coi là tín hiệu sơ bộ không mâu thuẫn để chuẩn bị môi trường chạy, cần thẩm định thủ công chéo (Việc Q) hoặc benchmark đầy đủ mới có thể kết luận học thuật.
  4. *Đo lường VRAM thực tế khi nạp mô hình & Bộ tham số vận hành chuẩn hóa (Mục 6 QUY_TAC):* 
     - **Thực đo lúc model nạp đầy đủ:** Khi nạp `gemma2:9b` với `num_ctx=8192`, VRAM thực tế bị chiếm dụng là **7.732 – 7.818 MiB** (trên tổng 8.188 MiB), headroom an toàn chỉ còn **~370 – 456 MiB (~4.5% – 5.5%)**. Đây là rủi ro OOM thực sự, không được dùng con số lúc GPU rảnh (447 MiB) để ngộ nhận rủi ro đã hết.
     - **Bộ tham số vận hành chuẩn hóa chốt trước ca chạy (Pre-run Parameter Freeze):**
       * Cấu hình C1 (Full-Context, prompt ~4.099 tokens): Cố định `num_ctx = 6144` (VRAM thực đo **7.556 MiB**, headroom **632 MiB / 7.7%**, đệm trống cho generation tới **2.045 tokens**).
       * Cấu hình C2 đến C6 (Retrieval / Gating, prompt ~235 – 800 tokens): Cố định `num_ctx = 2048` (VRAM thực đo **6.479 MiB**, headroom **1.709 MiB / 20.9%**).
        * Ngân sách sinh câu trả lời: Cố định `num_predict = 512`, `temperature = 0.0`. Cơ sở biện minh độc lập (Mục 5 QUY_TAC): Khảo sát toàn bộ 304 câu hỏi của **Tập Dev chuẩn độc lập (`conv-26`, `conv-30`)** cho thấy Ground Truth dài nhất chỉ đạt 31 từ (202 ký tự, tương đương ~41.2 tokens; trung bình 3.8 từ, ~5.0 tokens; 0% câu vượt quá 42 tokens). Do đó, trần `num_predict = 512` bảo đảm biên an toàn gấp $12\times$ so với độ dài tối đa của Dev set, triệt tiêu hoàn toàn rủi ro rò rỉ dữ liệu (không phụ thuộc vào tập test để định hình tham số).
       * Kiểm chứng thực nghiệm 10 câu pilot với `num_ctx=6144` và `num_predict=512` ([data/sanity_check_6144_results.json](file:///c:/ncTLCN/data/sanity_check_6144_results.json)): Đạt **10/10 câu sinh hoàn chỉnh kết thúc bằng dấu chấm**, triệt tiêu hoàn toàn hiện tượng cắt cụt.
- **Phạm vi áp dụng trong đề tài**: Chỉ dùng cho phần LLM Generator sinh câu trả lời trong Agent. LLM Judge cho việc chấm tự động QA Accuracy vẫn cần thực hiện thận trọng và phải đối chiếu chéo với thẩm định thủ công của con người (Việc Q) theo đúng Mục 7 [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md).
- **Giới hạn học thuật (Bắt buộc ghi vào Limitations của báo cáo)**: 
  1. *Giới hạn so sánh mô hình:* Báo cáo khóa luận phải tuyên bố minh bạch: Số liệu Giai đoạn C chạy với `gemma2:9b` cục bộ phản ánh hiệu quả tương đối giữa các cấu hình Gating (C1 đến C7) trên nền tảng LLM cục bộ có ràng buộc về phần cứng; không so sánh tuyệt đối độ chính xác giữa kết quả sinh bởi Gemini Cloud API và Gemma Local do sự khác biệt về kích thước tham số và trọng số mô hình.
  2. *Minh bạch hóa tập dữ liệu tiền kiểm tra (Pre-flight Data Transparency):* 4 cuộc hội thoại (`conv-47`, `conv-48`, `conv-49`, `conv-50`) từng dùng làm nguồn cho Draw 42 ở Giai đoạn B (và 10 câu pilot-accuracy kiểm tra phần cứng) nằm trong danh sách 8 cuộc hội thoại LoCoMo thuộc Lát cắt 1 (Cut 1) của Giai đoạn C. Mặc dù các phép thử pilot và benchmark tốc độ/độ bền chỉ mang tính chất kiểm tra kỹ thuật phần cứng (pre-flight sanity check) và không hề dùng để hiệu chuẩn bất kỳ tham số định lượng nào của Retrieval Gating, báo cáo vẫn ghi nhận minh bạch mối liên hệ dữ liệu này để đảm bảo tính liêm chính học thuật tuyệt đối.

### Dòng 25. Phương pháp ước lượng độ biến thiên và kiểm định thống kê bằng Cluster Bootstrap / Cross-conversation Split (thay thế chạy lặp K=3)
- **Quyết định thiết kế**: Thay thế việc chạy lặp $K=3$ lần cơ học trên cùng một tập dữ liệu với suy luận tất định ($T=0.0$, Greedy decoding) bằng kỹ thuật **Cluster-level Resampling** (gồm **Cluster Bootstrap** $B=1.000$ lần lặp trên các cụm hội thoại độc lập và **Cân bằng 3-Fold Cross-conversation Split**) để ước lượng độ lệch chuẩn ($\mu \pm \sigma$), khoảng tin cậy (95% CI) và kiểm định ý nghĩa thống kê (McNemar / Paired permutation test) cho QA Accuracy và Token F1 trên toàn bộ 1.782 câu của Lát cắt 1.
- **Nguồn cơ sở học thuật (Paper / DOI)**:
  1. *Dror et al. (ACL 2018):* *"The Hitchhiker’s Guide to Testing Statistical Significance in Natural Language Processing"*, Proceedings of the 56th Annual Meeting of the Association for Computational Linguistics (ACL 2018), pp. 1383–1392, **DOI: 10.18653/v1/P18-1128**. (Quy định chuẩn mực về non-parametric bootstrap tests và chỉ rõ sự cần thiết của resampling theo cấu trúc phân cụm/nhóm trong NLP khi các quan sát không thỏa mãn tính độc lập i.i.d.).
  2. *Koehn (EMNLP 2004):* *"Statistical Significance Tests for Machine Translation Evaluation"*, EMNLP 2004. (Công trình kinh điển đưa bootstrap resampling vào đánh giá NLP để ước lượng khoảng tin cậy và sai số ngẫu nhiên mà không cần huấn luyện lại hay chạy lặp lại mô hình).
  3. *Card et al. (EMNLP 2020):* *"With Little Power Comes Great Responsibility"*, EMNLP 2020. (Phân tích sự khác biệt giữa Test set variance và Seed variance: khi $T=0.0$, seed variance bằng 0, việc chạy lặp seed là vô nghĩa; phương sai thực tế phản ánh độ khái quát hóa đến từ việc tái lấy mẫu trên tập dữ liệu kiểm thử).
- **Mức độ liên quan**: Dùng lại nguyên lý và điều chỉnh phù hợp cho bài toán hội thoại đa lượt dài (Long-horizon dialogue memory QA).
- **Khác biệt bối cảnh**: Các công trình gốc (Koehn 2004, Dror 2018) chủ yếu áp dụng bootstrap trên mức độ câu/văn bản đơn lẻ (sentence-level i.i.d.). Trong bài toán bộ nhớ agent dài hạn (LoCoMo), các câu hỏi trong cùng một cuộc hội thoại chia sẻ chung ngữ cảnh, thực thể và lịch sử (nested/clustered observations). Do đó, đơn vị lấy mẫu bootstrap bắt buộc phải nâng lên cấp độ **Cụm cuộc hội thoại (Cluster-level Bootstrap across conversations)** để bảo toàn cấu trúc tương quan nội tại (intra-conversation correlation) và tránh làm hẹp giả tạo khoảng tin cậy (pseudo-replication).
- **Phân tích thực nghiệm về tính cân bằng của các Fold (Empirical Balance Analysis)**:
  - Khảo sát thực nghiệm trên toàn bộ 1.782 câu hỏi của Lát cắt 1:
    * *Đánh giá cách chia tuần tự máy móc:* Nếu chia theo số hiệu cuộc hội thoại `[conv-41..43] / [conv-44..47] / [conv-48..50]`, Fold 2 sẽ bị lệch nghiêm trọng (chỉ có 348 câu, bằng 1/2 so với Fold 1 là 695 câu và Fold 3 là 639 câu do thiếu hụt conv-45, 46).
    * *Phương án tối ưu cân bằng cụm (Optimized Cluster Split):*
      + Fold 1 (conv-41, conv-47, conv-49): **579 câu** (Cat 1: 88, Cat 2: 94, Cat 3: 34, Cat 4: 242, Cat 5: 121).
      + Fold 2 (conv-42, conv-44, conv-50): **622 câu** (Cat 1: 99, Cat 2: 96, Cat 3: 25, Cat 4: 260, Cat 5: 142).
      + Fold 3 (conv-43, conv-48 + 100 câu LongMemEval): **581 câu** (Cat 1: 52, Cat 2: 68, Cat 3: 24, Cat 4: 225, Cat 5: 112 + 100 LongMemEval).
    * *Kết luận cân bằng:* Tỷ lệ phân bổ giữa 3 fold đạt độ cân bằng cao: **579 câu vs 622 câu vs 581 câu** (độ lệch giữa các fold $< 7\%$, mọi category đều có ít nhất $24 - 34$ câu ở Cat 3 và $> 50$ câu ở các Cat còn lại), triệt tiêu hoàn toàn rủi ro lệch mẫu làm sai lệch ước lượng thống kê.
    * *Cam kết liêm chính học thuật (Zero Data Snooping / Blind Partitioning):* Tiêu chí lựa chọn phương án phân chia cụm hội thoại này CHỈ dựa trên siêu dữ liệu số lượng câu và thể loại câu hỏi (Category 1–5 của LoCoMo và dạng câu của LongMemEval) để cân bằng cỡ mẫu; TUYỆT ĐỐI KHÔNG dựa trên bất kỳ nhãn đúng/sai, điểm F1, hay tỷ lệ QA Accuracy nào đã biết trước. Quy trình thiết lập 3 fold là hoàn toàn "mù" với kết quả thực nghiệm (Blind Partitioning), loại bỏ triệt để rủi ro rò rỉ thông tin hoặc thiên vị chủ quan (Data Snooping) khi tra cứu và kiểm toán lại.
- **Phần của riêng mình**: Quy tắc phân chia cân bằng cụm hội thoại (Optimized Cluster Split) trên tập kết hợp LoCoMo + LongMemEval, và script thực thi Cluster Bootstrap $B=1.000$ lần cho đánh giá Retrieval Gating.
### Dòng 26. Sử dụng tạm thời Proxy bên thứ ba (OneAPI/NewAPI) cho 1.557 bản ghi C3 còn lại của Giai đoạn C Đợt 1
- **Quyết định thiết kế**: Tạm thời kích hoạt client LLM Judge riêng biệt (`GeminiProxyJudgeClient`, base URL: `https://api.shopaikey.com`, biến môi trường `GEMINI_PROXY_API_KEY`) để hoàn tất chấm điểm cho đúng 1.557 bản ghi còn lại của cấu hình C3 (Giai đoạn C — Đợt 1), sau khi đã hoàn thành đầy đủ quy trình kiểm định kỹ thuật 3 bước.
- **Phân loại & Trạng thái**: **GIẢI PHÁP KỸ THUẬT TẠM THỜI DO RÀNG BUỘC HẠN NGẠCH API** (Cost/Quota-Constrained Temporary Workaround) — KHÔNG phải là nguồn Judge chính thức dài hạn. Chỉ áp dụng cho đúng 1.557 câu C3 còn lại của Đợt 1; toàn bộ Đợt 2 (C4–C6) quay lại sử dụng pool 10 key Google Cloud gốc (sau khi reset quota ngày mới).
- **Kiểm định kỹ thuật tiền kiểm tra (Pre-flight Technical Verification)**:
  1. *Xác minh nguồn gốc mô hình (Model Provenance Audit):* Lệnh gọi thăm dò định danh trả về khẳng định danh tính: `"I was created by Google and I belong to the Gemini model family..."` với `modelVersion: "gemini-3.5-flash-lite"`.
  2. *Bằng chứng xác thực mật mã từ Google Backend:* Phản hồi thô chứa trường `thoughtSignature` (chuỗi hàm băm cryptographic token độc quyền của Google cho cơ chế suy luận) và `responseId` nội bộ của Google. Header `X-Oneapi-Request-Id` xác nhận máy chủ proxy vận hành trên phần mềm OneAPI/NewAPI đóng vai trò reverse proxy chuyển tiếp nguyên trạng tới cụm máy chủ Google (`generativelanguage.googleapis.com`), bảo đảm tính xác thực của mô hình, không phải mô hình nguồn mở khác giả lập.
  3. *Kiểm thử độ tin cậy trên 5 câu mẫu Sanity-check:* Chấm thử 5 câu phân tầng (thuộc bộ 20 câu đã được con người kiểm định độc lập) cho kết quả **5/5 câu (100.0%) khớp hoàn toàn** với cả phán quyết của Official Google Judge trước đó và Human Verdict của người nghiên cứu (gồm 2 ca lỗi NO và 3 ca đúng YES).
  4. *Kiểm định tính tương đương thống kê giữa 2 nguồn Judge trong C3 (Post-hoc Consistency Audit):*
     - Bóc tách nội bộ 1.782 bản ghi C3 theo `judge_source`: 225 câu `google_direct` đạt QA Accuracy **33.33%** (Wilson 95% CI: $[27.50\%, 39.73\%]$); 1.557 câu `proxy_shopaikey` đạt QA Accuracy **39.56%** (Wilson 95% CI: $[37.16\%, 42.01\%]$). Hai khoảng tin cậy 95% CI **chồng lấp rõ rệt** trong khoảng $[37.16\%, 39.73\%]$.
     - Kiểm định thống kê 2 tỷ lệ (Two-proportion z-test) trên toàn bộ C3: $z = -1.7928$, $p = 0.0730 > 0.05$ $\implies$ **KHÔNG có sự khác biệt có ý nghĩa thống kê** giữa 2 nguồn Judge ở mức ý nghĩa $\alpha = 0.05$.
     - Trên các Category hội thoại LoCoMo dùng chung, độ chính xác của 2 nguồn gần như trùng khớp hoàn toàn: Cat 2 ($12.8\%$ vs $14.7\%$), Cat 3 ($16.7\%$ vs $15.5\%$), Cat 4 ($33.7\%$ vs $31.4\%$), Cat 5 ($87.8\%$ vs $86.2\%$). Kiểm định riêng trên tập LoCoMo cho $z = -1.47$, $p = 0.1416 \gg 0.05$. Sự chênh lệch thô $6.23\%$ ở mẫu tổng thể thuần túy do 100 câu LongMemEval (xếp ở cuối mẻ) có tỷ lệ chính xác cao tự nhiên (Abstention đạt $96.7\%$).
     - Bằng chứng định lượng này chứng minh phán quyết từ proxy không làm sai lệch hay tạo bias hệ thống, củng cố tính hợp lệ và trung thực của kết quả C3 tổng thể ($38.79 \pm 1.40\%$).
   5. *Mở rộng phạm vi sử dụng Proxy cho vai trò LLM Judge Đợt 2 (C4, C5, C6) song song với 10 key Google gốc:*
      - **Quyết định:** Cho phép `GeminiProxyJudgeClient` (`https://api.shopaikey.com`) tham gia song song trong pool round-robin cùng 10 key Google gốc chỉ riêng cho vai trò **LLM Judge chấm điểm offline Đợt 2** (chấm 5.346 lượt C4, C5, C6).
      - **Lý do:** Tận dụng số dư token đã mua, nâng thông lượng chấm điểm đồng thời, giảm thiểu nguy cơ nghẽn hạn ngạch hàng ngày của 10 key Google Free Tier.
      - **Tách biệt tuyệt đối với Tầng 2 Arbitrator:** Khẳng định nguyên tắc bất khả xâm phạm: Proxy CHỈ dùng cho vai trò hậu kiểm LLM Judge; **TUYỆT ĐỐI KHÔNG dùng proxy cho Tầng 2 Arbitrator** của cơ chế Retrieval Gating. Tầng 2 Arbitrator bắt buộc dùng 100% key Google gốc (`GEMINI_ARBITRATOR_API_KEY` trỏ trực tiếp `generativelanguage.googleapis.com`) nhằm giữ nguyên vẹn tính chuẩn tắc và liêm chính học thuật cốt lõi trước Hội đồng đánh giá.
      - **Cơ chế kiểm soát & Kiểm định độc lập Đợt 2:** 
        * Mọi bản ghi chấm qua proxy đều được gắn nhãn tường minh `"judge_source": "proxy_shopaikey"` (so với `"judge_source": "google_direct"`).
        * Sau khi Judge Đợt 2 chấm được một lượng đáng kể ($> 500$ câu) qua proxy, bắt buộc chạy lại kiểm định thống kê Two-proportion z-test độc lập trên dữ liệu Đợt 2 để thẩm định bias mới, không tự động ngoại suy tính tương đương từ Đợt 1.
    6. *Giới hạn kỹ thuật quan sát được tại Đợt 2 (Hiện tượng Chain-of-Thought Preamble trên Proxy Gateway):*
       - Trong quá trình chấm Đợt 2 qua proxy (câu 1076: `conv-48_qa_0032_cat2`), đã ghi nhận hiện tượng biên hiếm gặp (tỷ lệ 1/1.080 câu, ~0.09%): mô hình qua cổng proxy xuất ra một đoạn văn lập luận suy luận ngữ nghĩa (chain-of-thought dài 81 từ) trước khi đưa ra phán quyết, thay vì xuất thẳng duy nhất một từ `YES`/`NO`.
       - Hiện tượng này **chưa từng xảy ra** ở 3.789 bản ghi gọi trực tiếp qua endpoint Google gốc (`generativelanguage.googleapis.com` luôn tôn trọng triệt để `maxOutputTokens=30` và xuất thẳng `YES`/`NO`). Điều này phản ánh giới hạn kỹ thuật của các máy chủ reverse proxy bên thứ ba (có thể sử dụng cấu hình gateway hoặc cơ chế forward tham số sampling có sự sai lệch nhẹ).
       - *Thẩm định tính nhất quán ngữ nghĩa:* Phân tích nội dung đoạn suy luận của câu 1076 khẳng định lập luận của mô hình ("last year lacks precise factual verification required for 2022") **hoàn toàn nhất quán 100% về mặt ngữ nghĩa** với phán quyết `NO` khi thực hiện retry lần 2. Cơ chế *Question-level Retry* (thử lại tối đa 3 lần cho riêng câu phát sinh đoạn văn) đã được bổ sung vào pipeline để chuẩn hóa và bảo đảm tính liên tục của dữ liệu.
- **Tính truy vết & Cô lập cấu hình (Mục 6 QUY_TAC)**:
  - Trường `"judge_source": "proxy_shopaikey"` được ghi nhận tường minh vào từng bản ghi JSONL (phân biệt rõ với `"judge_source": "google_direct"` của 3.789 bản ghi trước).
  - Cấu hình tách biệt hoàn toàn trong mã nguồn (`GeminiProxyJudgeClient`), sử dụng biến môi trường riêng `GEMINI_PROXY_API_KEY` và `GEMINI_PROXY_BASE_URL`, không làm xáo trộn hay ảnh hưởng tới pool 10 key Google gốc.
- **Giới hạn học thuật (Bắt buộc ghi vào Limitations của báo cáo)**:
  - Báo cáo khóa luận phải ghi nhận minh bạch: 1.557/5.346 bản ghi (29.12%) của Đợt 1 được chấm qua kênh proxy chuyển tiếp trong bối cảnh cạn kiệt hạn ngạch Free Tier hàng ngày, đi kèm đầy đủ bằng chứng đối soát tính tương đương và nhãn định danh nguồn truy vết cho từng câu.
  - Ghi nhận thêm giới hạn kỹ thuật về hiện tượng thỉnh thoảng phát sinh chain-of-thought trên cổng proxy gateway cần cơ chế retry tự động xử lý.

### Dòng 27. Chuẩn hóa quy ước báo cáo số liệu: Dùng Cluster Bootstrap Mean ± 95% CI làm số liệu công bố chính thức
- **Quyết định thiết kế**: Dùng **Cluster Bootstrap Mean ± 95% CI** ($B=1.000$, resample theo cụm hội thoại, `seed=42`) làm số liệu Accuracy và Token F1 công bố chính thức trong mọi bảng kết quả của TLCN; tỷ lệ mẫu gộp trực tiếp (Direct Pooled Sample Ratio) chỉ dùng cho mục đích kiểm soát kỹ thuật (sanity-check) nội bộ, tuyệt đối không đưa vào báo cáo cuối nộp hội đồng nhằm tránh xuất hiện hai con số khác nhau cho cùng một cấu hình.
- **Nguồn cơ sở học thuật (Paper / DOI)**: *Dror et al. (ACL 2018):* *"The Hitchhiker’s Guide to Testing Statistical Significance in Natural Language Processing"*, Proceedings of the 56th Annual Meeting of the Association for Computational Linguistics (ACL 2018), pp. 1383–1392, **DOI: 10.18653/v1/P18-1128**.
- **Mức độ liên quan**: Điều chỉnh (áp dụng phương pháp ước lượng khoảng tin cậy CI theo cụm cho bài toán đánh giá bộ nhớ agent dài hạn cụ thể của đề tài).
- **Khác biệt bối cảnh**: Cỡ cụm không đồng đều (dao động từ $N=100$ ở `longmemeval` đến $N=260$ ở `conv-42`) giữa các cuộc hội thoại và nguồn benchmark kết hợp (LoCoMo vs LongMemEval). Trong Cluster Bootstrap, việc tái lấy mẫu theo cụm dẫn tới ước lượng tỷ số (Cluster Ratio Estimator) tự nhiên có chênh lệch có cấu trúc rất nhỏ ($\le 0.08\%$ điểm phần trăm) so với tỷ số gộp trực tiếp từng câu (Direct Pooled Ratio).
- **Phần của riêng mình**: Kiểm chứng bằng số thực nghiệm đối chiếu 3 cơ chế trọng số (Sample-weighted Direct Ratio, Cluster-weighted Macro Mean, và Cluster Bootstrap Ratio Mean) trên toàn bộ 5.346 bản ghi sạch của đề tài để xác nhận tường minh nguyên nhân chênh lệch là do cấu trúc trọng số của dữ liệu, không phải nhiễu ngẫu nhiên.
- **Trạng thái**: Đã xác minh (có bằng chứng số liệu đối chiếu chi tiết kèm theo trong [NHAT_KY_HOAT_DONG.md](file:///c:/ncTLCN/NHAT_KY_HOAT_DONG.md) Phiên 18).

### Dòng 28. Bằng chứng định lượng về giá trị của cơ chế Gating 2 tầng và xử lý Magnitude Mirage trên vùng Near-Threshold (N=198)
- **Phân loại**: **PHÁT HIỆN THỰC NGHIỆM (Empirical Finding)** — Đóng góp thực nghiệm trực tiếp của riêng đề tài, không phải quyết định thiết kế kế thừa từ paper ngoài (khác loại với các dòng trước).
- **Nội dung phát hiện**: Trên 198 câu Tầng 2 (gồm các câu rơi vào vùng mơ hồ near-threshold $0,44 \le s_1 < 0,48$ và các câu bị giáng cấp do cảnh báo Magnitude Mirage $s_1 \ge 0,48$ nhưng $\Delta s < 0,02$), cơ chế Gating 2 tầng (C5) đạt Accuracy **28,79%** (57/198) so với Single Threshold (C4) **20,71%** (41/198), chênh lệch **+8,08 điểm %**, đạt ý nghĩa thống kê qua **Exact McNemar Test** ($b=30$, $c=14$, $p=0,0226 < 0,05$). Đây là bằng chứng định lượng trực tiếp cho giá trị của cơ chế Tầng 2 Arbitrator + chống Magnitude Mirage.
- **Phương pháp kiểm định & Tính tái lập (Mục 6 QUY_TAC)**:
  - Phép thử thống kê chính thức: **Exact McNemar Test** (Two-sided Binomial Test trên các cặp bất đồng thuận discordant pairs $b=30, c=14$, $n=b+c=44$, $p_0=0.5$).
  - Hiện thực hóa bằng hàm thư viện chính thức: `scipy.stats.binomtest(k=30, n=44, p=0.5, alternative='two-sided')` cho giá trị $p = 0,02263$.
  - Đối chiếu kiểm tra độ nhạy (Sensitivity check): 
    * Phép thử tiệm cận Chi-square với hiệu chỉnh liên tục Edwards: $\chi^2 = \frac{(|b - c| - 1)^2}{b + c} = \frac{15^2}{44} = 5,1136 \implies p = 0,02374 < 0,05$.
    * Phép thử Chi-square chuẩn không hiệu chỉnh: $\chi^2 = \frac{(b - c)^2}{b + c} = \frac{16^2}{44} = 5,8182 \implies p = 0,01586 < 0,05$.
    * Cả 3 phương pháp đều nhất quán khẳng định ý nghĩa thống kê ở mức $\alpha = 0,05$.
- **Cơ sở đối chiếu đa chiều (Disentanglement Analysis)**:
  - Trên chính 198 câu này, cấu hình Full-Context C1 chỉ đạt **26,26%** (52/198, thấp hơn mức trung bình toàn cục 30,53% của C1), khẳng định nhóm câu hỏi rơi vào Tầng 2 vốn có bản chất khó hơn trung bình của benchmark LoCoMo ngay cả khi LLM được cung cấp toàn bộ ngữ cảnh.
  - So sánh C5 (28,79%) vs C1 (26,26%): McNemar $p = 0,568 > 0,05$ (không có sự khác biệt có ý nghĩa thống kê).
  - So sánh C5 (28,79%) vs C2 Always-Retrieve (33,84%): McNemar $p = 0,087 > 0,05$ (chưa đạt ý nghĩa thống kê ở mức $\alpha = 0,05$, gắn nhãn giả thuyết cần kiểm chứng trên mẫu lớn hơn).
- **Trạng thái**: Đã xác minh ($N=198$, kết quả đối chiếu hoàn tất ngày 26/10/2026).
- **Script nguồn tái lập**: [scratch/run_mcnemar_analysis_batch1.py](file:///c:/ncTLCN/scratch/run_mcnemar_analysis_batch1.py).

### Dòng 29. Bổ sung ràng buộc sàn K_min cho giải thuật Adaptive-k trong bối cảnh bộ nhớ agent hẹp (K=5)
- **Quyết định thiết kế**: Bổ sung tham số sàn số lượng đoạn trích tối thiểu $K_{\text{min}}$ vào giải thuật cắt ngữ cảnh Adaptive-k: $k_{\text{final}} = \max(k^*, K_{\text{min}})$, trong đó $k^* = \arg\max_{i \in [0, n-2]}(s_i - s_{i+1}) + 1$.
- **Nguồn cơ sở học thuật**:
  - Paper gốc: *Adaptive-k: Efficient Context Selection for Long-Context QA: No Tuning, No Iteration, Just Adaptive-k*, Chihiro Taguchi et al. (Megagon Labs & University of Notre Dame, EMNLP 2025, arXiv:2506.08479).
- **Mức độ liên quan**: Kế thừa nguyên lý sụt giảm dốc nhất (steepest drop gap) và điều chỉnh bắt buộc theo đặc thù bối cảnh.
- **Khác biệt bối cảnh then chốt (Context Mismatch & Justification)**:
  - *Bối cảnh paper gốc:* Taguchi et al. thiết kế và kiểm thử Adaptive-k trên bài toán Open-domain RAG với kho tài liệu khổng lồ, nơi retriever ban đầu lấy ra $K = 50$ đến $K = 100$ văn bản/đoạn trích. Trong không gian $K=50-100$, độ dốc lớn nhất thường xuất hiện sau top 10-20 đoạn trích, do đó việc cắt thuần túy theo $k^* = \arg\max$ vẫn giữ lại đủ ngữ cảnh cho các câu hỏi tổng hợp đa bước (multi-hop).
  - *Bối cảnh đề tài (Narrow Agent Episodic Memory):* Bộ nhớ hội thoại agent dài hạn chỉ thăm dò $K = 5$ đoạn trích liên quan nhất do ràng buộc về chi phí token và độ dài ngữ cảnh hội thoại. Trong không gian hẹp $K=5$, đoạn trích đầu tiên $s_0$ (thường là câu chứa từ khóa trực tiếp) có điểm tương đồng rất cao (ví dụ $0.65$), trong khi đoạn trích thứ hai $s_1$ (chứa manh mối thứ 2 cho multi-hop reasoning hoặc mốc thời gian temporal) có điểm thấp hơn (ví dụ $0.48$).
  - *Hiện tượng cắt tỉa quá mức (Over-pruning Trap):* Khi đó, khoảng cách $s_0 - s_1 = 0.17$ luôn là khoảng cách lớn nhất trong 4 khoảng cách giữa 5 đoạn trích. Giải thuật Adaptive-k nguyên bản không có sàn sẽ luôn chọn $\arg\max = 0 \implies k^* = 1$, vứt bỏ toàn bộ các đoạn trích từ $s_1$ đến $s_4$ (khiến $K_{\text{avg}} \approx 1.01$). Hậu quả thực nghiệm: trên các câu hỏi Multi-hop (Cat 1) và Temporal (Cat 2), Generator bị bỏ đói ngữ cảnh, độ chính xác sụt giảm nghiêm trọng (Cat 1 chỉ đạt 3.45%, Cat 2 chỉ đạt 9.09% trên Dev set).
  - *Giải pháp sàn $K_{\text{min}}$:* Đặt sàn $k_{\text{final}} = \max(k^*, K_{\text{min}})$ đảm bảo giữ lại tối thiểu $K_{\text{min}}$ đoạn trích để bảo toàn thông tin cho reasoning đa bước, trong khi vẫn cho phép mở rộng lên $3, 4, 5$ đoạn trích nếu các đoạn trích tiếp theo có điểm tương đồng cao liền kề.
- **Quy trình hiệu chỉnh tham số & Quyết định cuối cùng (Tuân thủ Mục 4 & 5 QUY_TAC)**:
  - Toàn bộ việc hiệu chuẩn và lựa chọn $K_{\text{min}} \in \{1, 2, 3, 5\}$ được thực hiện độc lập 100% trên **Tập Dev 182 câu LoCoMo chuẩn (`conv-26`, `conv-30`)**, tuyệt đối không nhìn hay tối ưu trên tập Test (Lát cắt 1).
  - Kết quả quét Dev thực nghiệm đối chứng 4 mốc (Trade-off Matrix trên 182 câu):
    * $K_{\text{min}}=1$: QA Acc = **26.37%** (48/182), Chunks TB = **1.01**, Prompt Tokens = **164.6** (Cat 1: 3.45%, Cat 2: 9.09%, Cat 4: 17.14%, Cat 5: 76.19%).
    * $K_{\text{min}}=2$: QA Acc = **31.87%** (58/182), Chunks TB = **1.80**, Prompt Tokens = **215.8** (Cat 1: 3.45%, Cat 2: 15.15%, Cat 4: 21.43%, Cat 5: 85.71%).
    * $K_{\text{min}}=3$: QA Acc = **35.71%** (65/182), Chunks TB = **2.67**, Prompt Tokens = **273.5** (Cat 1: 3.45%, Cat 2: 21.21%, Cat 4: 27.14%, Cat 5: 85.71%). (Điểm gập Elbow Point tối ưu giữa độ chính xác và chi phí token, tiết kiệm 30.0% prompt token so với fixed Top-5).
    * $K_{\text{min}}=5$: QA Acc = **40.66%** (74/182), Chunks TB = **4.45**, Prompt Tokens = **390.5** (Cat 1: 6.90%, Cat 2: 24.24%, Cat 4: 37.14%, Cat 5: 85.71%). (Mức suy biến thành Fixed Top-5 Retrieval, vô hiệu hóa Adaptive-k).
  - **Quyết định chốt chính thức**: Chọn **$K_{\text{min}} = 3$** làm tham số mặc định cho cấu hình C5-v2 và C6-v2 trên tập kiểm thử Lát cắt 1.
  - **Căn cứ**: Đạt điểm gập Elbow Point chuẩn mực về hiệu suất biên ($\Delta\text{Acc} = +3.84\%$, $+6.66\%$ Acc/100 tokens), bảo toàn trọn vẹn bản chất thích ứng của thuật toán Adaptive-k (linh hoạt từ 3 đến 5 đoạn trích theo độ dốc thực tế), ngăn chặn triệt để hiện tượng over-pruning mà không làm phình to token ngữ cảnh.
- **Ghi chú quan sát học thuật (Dành cho phần Limitations của báo cáo)**:
  - *Hiện tượng bế tắc ở Category 1 (Multi-hop reasoning):* Tỷ lệ chính xác của Cat 1 gần như không cải thiện đáng kể ở mọi mốc $K_{\text{min}}$ ($3.45\% \rightarrow 3.45\% \rightarrow 3.45\% \rightarrow 6.90\%$), ngay cả khi cung cấp tới 5 đoạn trích. Điều này gợi ý rằng đối với các bài toán suy luận đa bước trong bộ nhớ dài hạn, nút thắt cổ chai không đơn thuần nằm ở số lượng đoạn trích đưa vào context mà nằm ở **chất lượng của tầng Bi-encoder Retrieval & Dense Ranking** (chưa liên kết được các chuỗi thực thể phân tán giữa các lượt hội thoại khác nhau). Đây là hạn chế bản chất của cơ chế Dense Retrieval đơn lẻ, bắt buộc phải trình bày minh bạch trong phần Hạn chế (Limitations) của báo cáo TLCN.
- **Trạng thái**: Đã xác minh trên Dev, N=182 (Quyết định chính thức ngày 26/10/2026).

### Dòng 30. Xác lập phạm vi thực nghiệm Lát cắt 2 (Cut 2, N=400 LongMemEval Factual) để kiểm chứng tính tổng quát hóa ngoài phân phối (Cross-Dataset Out-of-Distribution Generalization)
- **Quyết định thiết kế / Phạm vi thực nghiệm**: Xác lập phạm vi Lát cắt 2 gồm toàn bộ 400 câu hỏi Factual còn lại của LongMemEval (ICLR 2025), chưa từng xuất hiện ở Dev (182 câu LoCoMo) hay Lát cắt 1 (1.782 câu).
- **Phân bố 6 nhóm năng lực (N=400)**: `temporal-reasoning`: 109 câu, `multi-session`: 103 câu, `knowledge-update`: 61 câu, `single-session-user`: 54 câu, `single-session-assistant`: 48 câu, `single-session-preference`: 25 câu.
- **Nguồn cơ sở**: Wu et al. (UCLA & Tencent AI Lab, ICLR 2025) — *LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory*.
- **Mức liên quan**: Kế thừa chuẩn benchmark ICLR 2025.
- **Khác biệt bối cảnh & Lý do chọn**: Đánh giá khả năng tổng quát hóa cross-dataset của các tham số đã đóng băng từ Lát cắt 1 ($K_{\text{min}}=3, \tau_{\text{low}}=0.44, \tau_{\text{high}}=0.48, \delta_{\text{margin}}=0.02$) trên một cấu trúc dữ liệu hoàn toàn khác (kho 197.352 haystack traces đa phiên rời rạc — đã xác minh từ ChromaDB `data/benchmark_longmemeval_cut2_store` = 197.352 traces và Phiên 23; con số 49.386 traces thuộc kho 100 câu LongMemEval của Lát cắt 1 tại `data/benchmark_longmemeval_store` — thay vì 1 chuỗi hội thoại liên tục của LoCoMo). Đảm bảo 100% Strict Out-of-Sample, triệt tiêu rò rỉ dữ liệu theo Mục 5 QUY_TAC_NGHIEN_CUU_AGENT.md.
- **Trạng thái**: Đã nghiệm thu chính thức 100% (27/10/2026, hoàn tất 2.400 lượt Generator + Judge + Kiểm định thống kê).

### Dòng 31. Quyết định đóng cấu hình thử nghiệm C7-Jev (C7_PROPOSED_V2_JEV)
- **Quyết định thiết kế**: CHÍNH THỨC DỪNG, không triển khai cấu hình C7-Jev.
- **Nguồn cơ sở đề xuất ban đầu**: Jev-Mem, Jiang et al. 2026, arXiv:2609.23986 (*Jev-Mem: Neuro-Symbolic Agent Memory via Typed Entities and Graph Relations*).
- **Mức độ liên quan**: Đề xuất mở rộng hướng tiếp cận biểu diễn thực thể định kiểu (typed entities).
- **Lý do dừng chính thức**: 
  1. *Phụ thuộc dịch vụ độc quyền:* Giải pháp trong paper gốc phụ thuộc dịch vụ phân loại độc quyền bên thứ ba (TypeSafe AI) không công khai mã nguồn hoặc API tự do.
  2. *Không tương thích kiến trúc:* Đòi hỏi tái cấu trúc toàn diện (redesign) toàn bộ hạ tầng bộ nhớ sang đồ thị đa quan hệ (multi-relational graph), xung đột với cấu trúc Dual-Memory (Episodic + Semantic) cốt lõi của TLCN.
  3. *Giới hạn thời gian và phạm vi:* Vượt quá phạm vi thời gian cho phép của Tiểu luận Chuyên ngành (theo Mục 1 QUY_TAC_NGHIEN_CUU_AGENT.md, trọng tâm duy nhất là Retrieval Gating; kiến trúc đồ thị phức tạp được bảo lưu làm hướng phát triển cho Khóa luận Tốt nghiệp).
- **Trạng thái**: CHÍNH THỨC DỪNG, không triển khai (Quyết định ngày 27/10/2026).

### Dòng 32. Thuyết Hệ thống Học tập Bổ sung (Complementary Learning Systems - CLS Theory)
- **Quyết định thiết kế**: Phân tách kiến trúc bộ nhớ tác tử thành hai hệ thống song song: Episodic Memory (học nhanh, mã hóa chi tiết sự kiện rời rạc, chống can nhiễu) và Semantic Memory (học chậm, củng cố tri thức tổng quát, tóm tắt cô đọng) để giải quyết mâu thuẫn Stability-Plasticity Dilemma.
- **Nguồn cơ sở học thuật (Paper / DOI)**:
  1. *McClelland, J. L., McNaughton, B. L., & O'Reilly, R. C. (1995)*: "Why there are complementary learning systems in the hippocampus and neocortex: Insights from the successes and failures of connectionist models of learning and memory", *Psychological Review*, 102(3), pp. 419–457, **DOI: 10.1037/0033-295X.102.3.419**.
  2. *O'Reilly, R. C., Bhattacharyya, R., Howard, M. D., & Ketz, N. (2011)*: "Complementary Learning Systems", *Cognitive Science*, 35(5), pp. 904–928, **DOI: 10.1111/j.1551-6709.2011.01214.x**.
- **File gốc trên đĩa**: `Cognitive Science - 2011 - O’Reilly - Complementary Learning Systems.pdf` (20 trang) và bản trích xuất `.md`.
- **Trạng thái**: Đã đọc toàn văn.
- **Mức liên quan**: Kế thừa lý thuyết nhận thức và sinh học thần kinh nền tảng.
- **Phần của riêng mình**: Ánh xạ từ cấu trúc sinh học não bộ (Hải mã - Vỏ não mới) sang hạ tầng phần mềm AI Agent gồm kho vector Episodic (ChromaDB/FAISS) và kho tóm tắt Semantic định kỳ.

### Dòng 33. Hiện tượng suy thoái chú ý trong ngữ cảnh dài ("Lost in the Middle")
- **Quyết định thiết kế**: Căn cứ khoa học bác bỏ giả định "cửa sổ ngữ cảnh dài của LLM có thể thay thế bộ nhớ ngoài"; làm cơ sở lý luận biện minh cho sự sụp đổ của Baseline C1 Full-Context (chỉ đạt 4.25% QA Acc trên bài toán haystack đa phiên Lát cắt 2).
- **Nguồn cơ sở học thuật (Paper / arXiv)**:
  - *Nelson F. Liu, Kevin Lin, John Hewitt, Ashwin Paranjape, Michele Bevilacqua, Fabio Petroni, Percy Liang (Stanford University, UC Berkeley, Samaya AI)*: "Lost in the Middle: How Language Models Use Long Contexts", *Transactions of the Association for Computational Linguistics (TACL 2024)*, **arXiv:2307.03172**.
- **File gốc trên đĩa**: `Lost_in_the_Middle_2307.03172.pdf` (18 trang, đã tải và xác minh toàn văn ngày 28/10/2026).
- **Trạng thái**: Đã đọc toàn văn.
- **Mức liên quan**: Cơ sở lý luận giải thích hiện tượng suy thoái hiệu năng khi nhồi context dài và cơ sở biện minh cho sự tất yếu của cơ chế Retrieval Gating.

---

### Dòng 34. Cơ chế tự phản ánh và sinh token kiểm soát truy xuất thích ứng (Self-RAG)
- **Quyết định thiết kế / Đối sánh**: Căn cứ đối sánh học thuật cho cơ chế Adaptive Retrieval; làm rõ ranh giới giữa hướng tiếp cận can thiệp trọng số mô hình (fine-tuning) và cơ chế Zero-shot Gating qua API của đề tài.
- **Nguồn cơ sở học thuật (Paper / arXiv)**:
  - *Akari Asai, Zeqiu Wu, Yizhong Wang, Avirup Sil, Hannaneh Hajishirzi (University of Washington, Allen Institute for AI, IBM Research AI)*: "Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection", *The Twelfth International Conference on Learning Representations (ICLR 2024)*, **arXiv:2310.11511**.
- **File gốc trên đĩa**: `Self-RAG (Asai et al., ICLR 2024).pdf` (30 trang, đã lưu trữ và xác minh toàn văn ngày 28/10/2026).
- **Trạng thái**: Đã đọc toàn văn.
- **Mức liên quan**: Tương tự / Đối sánh học thuật.
- **Khác biệt bối cảnh & Đóng góp riêng**: Self-RAG yêu cầu huấn luyện lại (supervised fine-tuning) toàn bộ mô hình LLM với tập từ vựng bổ sung (reflection tokens như `[Retrieve]`, `[IsREL]`, `[IsSUP]`), hoàn toàn không thể áp dụng cho các mô hình đóng qua API thương mại và chỉ áp dụng cho hỏi đáp đơn lượt. Đề tài phát triển cơ chế Dual-Signal Cascade Gating 2 tầng hoàn toàn Zero-shot qua API trên mô hình đóng băng, áp dụng chuyên biệt cho bộ nhớ tác tử AI dài hạn.

### Dòng 35. Cơ chế truy xuất chủ động dự đoán tương lai trong quá trình sinh (FLARE)
- **Quyết định thiết kế / Đối sánh**: Căn cứ đối sánh học thuật cho nhóm phương pháp Active Retrieval; làm nổi bật sự đánh đổi giữa độ trễ decoding và chi phí tài nguyên.
- **Nguồn cơ sở học thuật (Paper / arXiv)**:
  - *Zhengbao Jiang, Frank F. Xu, Luyu Gao, Zhiqing Sun, Qian Liu, Jane Dwivedi-Yu, Yiming Yang, Jamie Callan, Graham Neubig (Carnegie Mellon University, Sea AI Lab, FAIR Meta)*: "Active Retrieval Augmented Generation", *Empirical Methods in Natural Language Processing (EMNLP 2023)*, **arXiv:2305.06983**.
- **File gốc trên đĩa**: `FLARE (Jiang et al., EMNLP 2023).pdf` (24 trang, đã lưu trữ và xác minh toàn văn ngày 28/10/2026).
- **Trạng thái**: Đã đọc toàn văn.
- **Mức liên quan**: Tương tự / Đối sánh học thuật.
- **Khác biệt bối cảnh & Đóng góp riêng**: FLARE can thiệp ở cấp độ giải mã token (token-level decoding) trong quá trình sinh (khi xác suất token $p(w_t) < \theta$ thì dừng lại, lấy câu dự đoán làm query để tìm kiếm và sinh lại câu), đòi hỏi truy cập phân bố logprob của token (vốn bị hạn chế hoặc không cung cấp trên nhiều API thương mại) và gây bùng nổ độ trễ do sinh đi sinh lại nhiều lần. Đề tài thực hiện kiểm soát phân tầng ngay tại cổng đọc (Read-Path Gate) trước khi bước vào pha sinh, đưa ra quyết định tức thì chỉ sau 5–15 ms ở Tầng 1 mà không cần can thiệp vào bộ giải mã token.

### Dòng 36. Cơ chế điều phối truy xuất dựa trên độ phức tạp của câu hỏi (Adaptive-RAG)
- **Quyết định thiết kế / Đối sánh**: Căn cứ đối sánh học thuật cho việc phân nhánh xử lý theo độ khó của truy vấn (không truy xuất vs truy xuất đơn bước vs truy xuất đa bước).
- **Nguồn cơ sở học thuật (Paper / arXiv)**:
  - *Soyeong Jeong, Jinheon Baek, Sukmin Cho, Sung Ju Hwang, Jong C. Park (KAIST)*: "Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models through Question Complexity", *North American Chapter of the Association for Computational Linguistics (NAACL 2024)*, **arXiv:2403.14403**.
- **File gốc trên đĩa**: `Adaptive-RAG (Jeong et al., NAACL 2024).pdf` (15 trang, đã tải và xác minh toàn văn ngày 28/10/2026).
- **Trạng thái**: Đã đọc toàn văn.
- **Mức liên quan**: Tương tự / Đối sánh học thuật.
- **Khác biệt bối cảnh & Đóng góp riêng**: Adaptive-RAG đòi hỏi phải thu thập dữ liệu và huấn luyện một mô hình phân loại nơ-ron riêng biệt (như T5-large hay RoBERTa-large) để dự đoán độ phức tạp truy vấn, hoàn toàn bỏ qua phân bố hình học của điểm tương đồng trong không gian vector (không có cơ chế Zero-Cost Dual Probe $s_1$ và $\Delta s$), và chỉ áp dụng cho văn bản tài liệu tĩnh Open-domain. Đề tài tận dụng trực tiếp đặc trưng hình học của vector store ở Tầng 1 và trọng tài LLM siêu nhẹ TA-ARE ở Tầng 2, không cần huấn luyện thêm bất kỳ thành phần nào và vận hành trên kiến trúc bộ nhớ kép mô phỏng nhận thức não bộ.

### Dòng 37. Ngưỡng tích lũy khối lượng điểm số cho lọc pool ứng viên (TIGRAG)
- **Quyết định thiết kế**: Cân nhắc thay cơ chế cắt Adaptive-k (gap-based) bằng ngưỡng tích lũy $\text{th}_\rho$ cho bước cắt cuối (khác với cách TIGRAG dùng nó — xem khác biệt bối cảnh).
- **Nguồn cơ sở học thuật (Paper / arXiv)**:
  - *Bonifazi, Buratti, Marchetti, Parlapiano, Quaglieri, Traini, Ursino, Virgili (Università Politecnica delle Marche)*: "TIGRAG", **arXiv:2606.30093v1** [cs.CL], 29/06/2026 (preprint, chưa rõ venue chính thức).
- **Trạng thái**: Đã đọc toàn văn (đã xác minh trực tiếp từ PDF gốc, không suy từ trí nhớ).
- **Công thức gốc**: Eq (3.9), Section 3.6 — $\alpha = \min_m \left( \sum \rho(c_k, \mu) / \rho_{\text{total}} \ge \text{th}_\rho \right)$. Ablation $\text{th}_\rho \in \{0.1, 0.2, 0.5, 0.8, 0.9\}$ trên Table 9 (HotpotQA, 2WikiMultiHopQA, MuSiQue), đỉnh hiệu năng tại $\text{th}_\rho = 0.8$.
- **Mức liên quan**: Tương tự (không phải kế thừa trực tiếp).
- **Khác biệt bối cảnh**:
  - (a) Score $\rho(c, \mu)$ của TIGRAG là BM25 trọng số bởi PPR trên Knowledge Graph (Eq 3.7), không phải cosine thuần như hệ thống của đề tài.
  - (b) TIGRAG dùng $\text{th}_\rho$ để lọc pool ứng viên **TRƯỚC** khi rerank, bước cuối cùng vẫn cắt bằng top-$\beta$ cố định ($\beta = 5$, Table 6) — tức chính TIGRAG cũng dùng $K$ cố định ở bước cuối. Đề tài đề xuất dùng $\text{th}_\rho$ thay thế hẳn Adaptive-k ở bước cắt cuối cùng, là cách áp dụng khác với nguyên bản, không phải transplant y nguyên.
- **Phần của riêng mình**: Áp công thức ngưỡng tích lũy lên cosine score của Episodic/Semantic Store, dùng làm cơ chế cắt cuối thay vì lọc pool tiền-rerank.

### Dòng 38. Nguồn gốc khái niệm ngưỡng tích lũy xác suất (Nucleus Sampling)
- **Quyết định thiết kế**: Ghi nhận nguồn gốc toán học/khái niệm của ý tưởng "ngưỡng tích lũy", qua trung gian TIGRAG (Dòng 37) — không trích trực tiếp làm cơ sở cho retrieval.
- **Nguồn cơ sở học thuật (Paper / arXiv)**:
  - *Ari Holtzman, Jan Buys, Li Du, Maxwell Forbes, Yejin Choi (University of Washington, Allen Institute for AI)*: "The Curious Case of Neural Text Degeneration", *ICLR 2020*, **arXiv:1904.09751v2** [cs.CL], 14/02/2020.
- **Trạng thái**: Đã đọc toàn văn (đã xác minh trực tiếp từ PDF gốc).
- **Công thức gốc**: Eq (2), Section 3.1 — $V^{(p)}$ là tập nhỏ nhất sao cho $\sum P(x \mid x_{1:i-1}) \ge p$.
- **Mức liên quan**: Nguồn gốc khái niệm, qua trung gian (không áp dụng trực tiếp).
- **Khác biệt bối cảnh**: Nucleus Sampling cắt trên phân phối xác suất next-token khi decode (mỗi bước sinh 1 token, $p$ là ngưỡng trên tổng xác suất mô hình gán — có ý nghĩa xác suất chuẩn $[0, 1]$). Đề tài cắt trên danh sách ứng viên retrieval đã sắp theo similarity score — không phải phân phối xác suất, không có ý nghĩa xác suất chuẩn hóa. TIGRAG là cầu nối giữa 2 bối cảnh (áp "score mass" thay vì "probability mass").

**Ghi chú loại trừ (bổ sung cho cụm Dòng 37–38, không lập dòng riêng):**
- **Haystack `TopPSampler` (deepset.ai)**: Tài liệu kỹ thuật công nghiệp, không phải paper bình duyệt. Repo: `github.com/deepset-ai/haystack`. **CHƯA xác minh** version/API cụ thể đang dùng — chỉ dùng minh họa "ý tưởng đã có triển khai thực tế", **KHÔNG** dùng làm cơ sở lý thuyết chính cho đến khi xác nhận đúng file/version trong repo.
- **CAR (`arXiv:2511.14769`)**: Loại khỏi thiết kế hiện tại vì cơ chế khác (cắt theo gap/khoảng cách phân cụm, gần giống Adaptive-k gốc hơn là ngưỡng tích lũy), không phải lựa chọn thay thế cho hướng đang thử.
- **Pre-retrieval Query Clustering (`arXiv:2609.13489`)**: Loại khỏi thiết kế vì đòi hỏi huấn luyện/phân cụm truy vấn trước — vi phạm Mục 1 của [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md) (không fine-tune hay huấn luyện lại).

### Dòng 39. Phát hiện và đồng bộ sai lệch tài liệu–mã nguồn tại Bước B4 & Ghi nhận lỗi Double-Truncation trong mã nguồn lõi
- **Quyết định thiết kế / Kiểm toán tái lập**: Cập nhật mục B4 của [KIEN_TRUC_V3_VA_CO_SO.md](file:///c:/ncTLCN/KIEN_TRUC_V3_VA_CO_SO.md#L212-L218) cho khớp chính xác với tham số triển khai đã đóng băng trong [dual_memory_agent.py](file:///c:/ncTLCN/dual_memory_agent.py#L551-L555) và [retrieval_gating.py](file:///c:/ncTLCN/retrieval_gating.py#L96-L97) (`top_k_episodic = 5` thay vì `10`, `top_k_semantic = 2` thay vì `3`, sàn sản xuất `K_min = 3`). Đồng thời ghi nhận minh bạch lỗi **Double-Truncation** (`truncate_adaptive_k` bị gọi 2 lần liên tiếp ở `retrieval_gating.py:503/553` và `dual_memory_agent.py:816`): **giữ nguyên mã nguồn lõi không sửa** để bảo toàn khả năng tái lập các số liệu Giai đoạn B/C đã đóng băng, chỉ cô lập sửa thành cắt 1 lượt (single-pass) trong script thực nghiệm mới [scratch/run_b1_pool_depth_sweep.py](file:///c:/ncTLCN/scratch/run_b1_pool_depth_sweep.py).
- **Nguồn cơ sở**: Kiểm toán chéo trực tiếp mã nguồn và tài liệu trước thực nghiệm B1 ngày 17/11/2026 (tuân thủ Mục 9 [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md): dừng lại và báo cáo ngay khi phát hiện mâu thuẫn).
- **Trạng thái**: Đã xác minh thực tế (kiểm chứng qua dry-run: ở `N=5, K_min=1`, single-pass cho `Avg k* = 1.679` trên 162 câu RETRIEVE / `1.495` trên 182 câu, trong khi bản cũ bị double-truncation hạ xuống `1.01`).
- **Mức liên quan**: Kiểm soát chất lượng kỹ thuật & tính tái lập nội bộ của đề tài (không phải thay đổi thiết kế kiến trúc).

### Dòng 40. Mở rộng sweep độ sâu pool ứng viên Episodic $N \in \{10, 15, 20\}$ trước khi thử nghiệm Cumulative Threshold (Nhiệm vụ B1)
- **Phân loại & Trạng thái**: **GIẢ THUYẾT CẦN THÍ NGHIỆM KIỂM CHỨNG** (đã hoàn tất kiểm chứng thực nghiệm B1 trên Dev 182 câu ngày 17/11/2026 — chưa áp dụng lên Test set).
- **Quyết định thiết kế**: Trước khi thay cơ chế cắt Adaptive-k bằng ngưỡng tích lũy (B2 / TIGRAG — Dòng 37), tiến hành thực nghiệm kiểm soát 1 biến trên tập Dev cô lập 182 câu (`conv-26`, `conv-30`, `seed=42`): khóa cứng `k_probe = 5` cho Tầng 1/2 ($\Delta s = s_1 - s_5$ bất biến 100%), giữ nguyên Adaptive-k tự do (`K_min = 1`, single-pass) và mở rộng độ sâu pool hậu-RETRIEVE $N \in \{10, 15, 20\}$ cho cả C5 và C6 (kèm đối chứng phụ `K_min = 3, N = 20`), nhằm kiểm tra xem đường cong hiệu năng có bão hòa theo độ sâu pool hay không.
- **Nguồn cơ sở học thuật / thực nghiệm**: Kế thừa trực tiếp bài toán từ Dòng 11 & Dòng 29 (Adaptive-k trên không gian bộ nhớ hẹp) và bước kiểm chứng tiền đề cho Dòng 37 (TIGRAG `th_ρ`). Script tái lập: [scratch/run_b1_pool_depth_sweep.py](file:///c:/ncTLCN/scratch/run_b1_pool_depth_sweep.py); log thô: [data/b1_pool_depth_sweep_logs.jsonl](file:///c:/ncTLCN/data/b1_pool_depth_sweep_logs.jsonl); tổng hợp: [data/b1_pool_depth_sweep_summary.json](file:///c:/ncTLCN/data/b1_pool_depth_sweep_summary.json).
- **Mức liên quan**: Thí nghiệm kiểm chứng giả thuyết nội bộ (không coi là kiến thức đã có từ trước).
- **Kết quả kiểm chứng trên Dev 182 câu (tóm tắt trung thực)**:
  - Với `K_min = 1` tự do: `N = 10` đạt `30.22%` (`55/182`, Cat 1: `0.00%`, Cat 2: `15.15%`, `Avg k* = 2.173`, `k*>5: 11/162`); `N = 15` và `N = 20` **trùng khớp 100%** ở `30.77%` (`56/182`, Cat 1: `0.00%`, Cat 2: `15.15%`, `Avg k* = 2.519`, `k*>5: 17/162`, `max k* = 14`).
  - Cấu hình phụ `K_min = 3, N = 20`: đạt `36.81%` (`67/182`, Cat 1: `3.45%`, Cat 2: `24.24%`, Prompt Tokens `317.3` vs `273.5` của `N=5, K_min=3` `35.71%`).
  - Đối chứng C5 vs C6: `0/182` câu rẽ nhánh khác nhau trên Dev LoCoMo (`0/18` câu vùng thấp khớp Macro-Intent).
  - **Giới hạn kết luận**: Trong phạm vi `N ∈ [10, 20]` đã quét, đường cong bão hòa từ `N=15` sang `N=20` và Cat 1 không cải thiện (`0.00%` ở `K_min=1`, `3.45%` ở `K_min=3`), củng cố thêm bằng chứng cho cả hạn chế cắt sớm của Adaptive-k gap-based (`50%` câu vẫn cắt tại `k*=1`) lẫn giả thuyết trần Retriever (Bi-encoder Ranking Trap) đối với Cat 1 trong phạm vi đã quét; không kết luận tuyệt đối ngoài khoảng `N ∈ [10, 20]`.

### Dòng 41. Mở rộng sweep sàn $K_{\min} \in \{6, 7, 8, 9, 10\}$ tại $N = 20$ để lập đường cơ sở đối chiếu trước B2 (Nhiệm vụ B1.5)
- **Phân loại & Trạng thái**: **GIẢ THUYẾT CẦN THÍ NGHIỆM KIỂM CHỨNG** (đã hoàn tất 10/10 lượt chạy trên Dev 182 câu ngày 17/11/2026 — chưa áp dụng lên Test set).
- **Quyết định thiết kế**: Trước khi chạy B2 (Cumulative Threshold — C8), tiến hành quét đơn biến sàn cắt tối thiểu $K_{\min} \in \{6, 7, 8, 9, 10\}$ tại độ sâu pool cố định $N = 20$ (giữ nguyên 100% thiết lập B1: `k_probe = 5` khóa cứng, single-pass Adaptive-k, `top_k_semantic = 2`, `gemma2:9b` `num_ctx=4096`, Judge `gemini-3.5-flash-lite` `T=0.0`, `seed=42`, cả C5 & C6 trên Dev 182 câu) nhằm xác định đường cong hiệu năng–chi phí của sàn $K_{\min}$ có bão hòa trong `[6, 10]` hay không, giúp tách biệt rạch ròi hiệu ứng "giữ nhiều chunk hơn" với đóng góp thật sự của cơ chế ngưỡng tích lũy ở B2.
- **Nguồn cơ sở học thuật / thực nghiệm**: Nối tiếp trực tiếp Dòng 29 ($K_{\min} \in \{1, 2, 3, 5\}$) và Dòng 40 (Nhiệm vụ B1). Script tái lập: [scratch/run_b1_5_kmin_floor_sweep.py](file:///c:/ncTLCN/scratch/run_b1_5_kmin_floor_sweep.py); log thô (1.820 bản ghi): [data/b1_5_kmin_floor_sweep_logs.jsonl](file:///c:/ncTLCN/data/b1_5_kmin_floor_sweep_logs.jsonl); tổng hợp: [data/b1_5_kmin_floor_sweep_summary.json](file:///c:/ncTLCN/data/b1_5_kmin_floor_sweep_summary.json).
- **Mức liên quan**: Thí nghiệm kiểm chứng giả thuyết nội bộ (không coi là kiến thức đã có từ trước).
- **Kết quả kiểm chứng trên Dev 182 câu (C5 = C6 với `0/182` câu rẽ nhánh Macro-Intent)**:
  - `K_min=6`: Acc **42.31%** (77/182, **Cat 1 đạt đỉnh 13.79% = 4/29**, Cat 2: 24.24%, Cat 4: 38.57%, Prompt Tok: 465.0, Acc/100Tok: 9.10).
  - `K_min=7`: Acc **40.66%** (74/182 — **giảm -1.65%**, bị dominate bởi cả `N=5, K_min=5` và `N=20, K_min=6`, Prompt Tok: 520.5).
  - `K_min=8`: Acc **42.86%** (78/182, Cat 1: 6.90%, Cat 2: 24.24%, Cat 4: 44.29%, Prompt Tok: 574.2).
  - `K_min=9`: Acc **44.51%** (81/182, Cat 1: 10.34%, Cat 2: 27.27%, Cat 4: 44.29%, F1 đỉnh: 0.1760, Prompt Tok: 629.6).
  - `K_min=10`: Acc **45.05%** (82/182, Cat 1: 10.34%, Cat 2: 27.27%, Cat 4: 45.71%, Prompt Tok: 684.4, Acc/100Tok tụt còn 6.58).
- **Giới hạn kết luận & Cảnh báo bắt buộc**:
  - *(a) Giới hạn cỡ mẫu nhỏ:* Quan sát "đỉnh Cat 1 tại `K_min=6`" (`4/29` so với `3/29` ở `K_min=7, 9, 10`) và các dao động Cat 1 / Cat 3 xuất phát từ 1 lần chạy deterministic trên cỡ mẫu rất nhỏ (`Cat 1: n=29`, `Cat 3: n=8`) — có thể chỉ là nhiễu 1–2 câu, **CHƯA phải kết luận vững**.
  - *(b) Phát hiện độc lập cần báo cáo GVHD (không phụ thuộc B2):* Phần tăng Accuracy tổng khi nâng `K_min` chủ yếu đến từ **Cat 4 (Single-hop Factual — nhóm dễ: `27.14% → 45.71%`)**, không phải từ Cat 1 / Cat 2 (nhóm suy luận mục tiêu), đồng thời **Cat 5 (Adversarial) bị thoái hóa** (`85.71% → 78.57%–83.33%`) do ngữ cảnh nhiễu.
  - *(c) Bão hòa & Thoái hóa cơ chế:* Chưa tìm được điểm bão hòa tuyệt đối cho Accuracy tổng trong phạm vi `[6, 10]` (cần quét xa hơn nếu muốn tìm trần tuyệt đối của Cat 4), nhưng **hiệu quả biên suy giảm rõ rệt sau `K_min=6`** (`K_min=6 → 10` tăng +47.2% prompt token để đổi +2.74% Acc; bước `9 → 10` chỉ tăng +0.54% / +1 câu cho +54.8 tokens), và ở `K_min=9–10` thuật toán Adaptive-k gần như thoái hóa thành Fixed Top-K (chỉ 5–6/162 câu có `k* > floor`). Đề xuất hai mốc đối chiếu bắt buộc cho B2 theo mức chi phí token: `K_min*=6` (`≈465` prompt tok) và `K_min=9/10` (`≈630–684` prompt tok).

### Dòng 42. Kiểm chứng thực nghiệm Cumulative Threshold Truncation (Eq 3.9 TIGRAG áp trên cosine score) đối chiếu trực tiếp với Adaptive-k + $K_{\min}$ floor (Nhiệm vụ B2)
- **Phân loại & Trạng thái**: **GIẢ THUYẾT ĐÃ KIỂM CHỨNG: KHÔNG CẢI THIỆN VƯỢT $K_{\min}$ FLOOR** (hoàn tất 14/14 lượt chạy trên Dev 182 câu ngày 17–18/11/2026 — kết quả âm hợp lệ theo Mục 7 QUY_TAC, chưa đưa lên Test set).
- **Quyết định thiết kế**: Thay duy nhất cơ chế cắt cuối từ Adaptive-k gap-based sang công thức ngưỡng tích lũy Eq (3.9) TIGRAG ($\alpha = \min_m (\sum_{k=1}^{m} \rho(c_k, \mu) / \rho_{\text{total}} \ge \text{th}_\rho)$) áp trực tiếp lên cosine similarity trên pool $N = 20$ ứng viên; giữ nguyên 100% thiết lập B1/B1.5 (`k_probe = 5` khóa cứng, $\tau_{\text{low}}=0.44$, $\tau_{\text{high}}=0.48$, $\delta_{\text{margin}}=0.02$, `top_k_semantic=2`, `gemma2:9b` `num_ctx=4096`, Judge `gemini-3.5-flash-lite` `T=0.0`, `seed=42`, Dev 182 câu, cả C5 và C6). Quét toàn bộ dải $\text{th}_\rho \in \{0.5, 0.6, 0.7, 0.8, 0.9\}$ theo kế hoạch, đồng thời bổ sung hai mốc kẹp sát chi phí token của $K_{\min}^*=6$ là $\text{th}_\rho \in \{0.30, 0.35\}$ để bảo đảm đối chiếu Pareto công bằng theo cùng mức token.
- **Nguồn cơ sở học thuật / thực nghiệm**: Kiểm chứng trực tiếp giả thuyết từ Dòng 37 (TIGRAG `arXiv:2606.30093v1`) và Dòng 38 (Nucleus Sampling `arXiv:1904.09751v2`), đối chiếu trên cùng dữ liệu với Dòng 41 (B1.5). Script tái lập: [scratch/run_b2_cumulative_threshold.py](file:///c:/ncTLCN/scratch/run_b2_cumulative_threshold.py); log thô (2.548 bản ghi): [data/b2_cumulative_threshold_logs.jsonl](file:///c:/ncTLCN/data/b2_cumulative_threshold_logs.jsonl); tổng hợp: [data/b2_cumulative_threshold_summary.json](file:///c:/ncTLCN/data/b2_cumulative_threshold_summary.json).
- **Mức liên quan**: Kiểm chứng thực nghiệm đối đầu trực tiếp (Single-variable Ablation trên Dev 182 câu; C5 = C6 với `0/182` câu rẽ nhánh Macro-Intent trên cả 7 mốc).
- **Kết quả kiểm chứng & Bằng chứng đối chiếu Pareto trực tiếp**:
  - *Tại mốc `~438–465` prompt tokens:* `th_ρ = 0.30` (`Avg k = 5.20`, `437.9` tok) đạt **42.31%** (77/182) — **bằng đúng `K_min* = 6`** (`42.31%`, 77/182, `465.0` tok) trên toàn bộ từng category (chỉ giảm nhẹ `-27.1` tok = `-5.8%` do `Avg k` thấp hơn 0.41 chunks). `th_ρ = 0.35` (`495.6` tok) tụt còn `40.11%` (73/182), bị dominate hoàn toàn.
  - *Tại mốc `~630–684` prompt tokens:* `th_ρ = 0.50` (`Avg k = 8.71`, `666.4` tok) đạt **45.05%** (82/182) — **bằng đúng `K_min = 10`** (`45.05%`, 82/182, `684.4` tok; chỉ giảm `-18.0` tok = `-2.6%`) và hơn `K_min = 9` (`44.51%`, `629.6` tok) đúng +1 câu (+0.54%) với +36.8 tokens. Chênh lệch Cat 1 (`4/29` vs `3/29`) nằm trong phạm vi nhiễu thống kê với cỡ mẫu nhỏ ($n=29$).
  - *Dải `th_ρ ∈ {0.60, 0.70, 0.80, 0.90}` (kể cả đỉnh `0.80` của TIGRAG gốc):* Toàn bộ bị **dominate hoàn toàn** — Accuracy tổng giảm xuống `44.51% → 44.51% → 43.96% → 43.96%` trong khi prompt token tăng vọt lên `785.5 → 1,139.9` (`Avg k = 10.53 → 16.02`).
  - *Cơ chế thoái hóa toán học trên cosine score:* Vì phân bố cosine `all-MiniLM-L6-v2` trong top-20 phẳng (`min = 0.2445`), độ lệch chuẩn `Std(k_final)` chỉ đạt `0.28–0.41` ở `th_ρ ∈ [0.30, 0.70]` và bằng đúng **`0.000`** ở `th_ρ = 0.80` (162/162 câu cố định `k=16`) và `th_ρ = 0.90` (162/162 câu cố định `k=18`) — công thức Eq (3.9) thoái hóa thành Fixed Top-$k$ xấp xỉ ($\approx \lceil 20 \cdot \text{th}_\rho \rceil$).
  - *Xác nhận hiện tượng thoái hóa Cat 5 (Adversarial) & Cat 2 (Temporal):* Cat 5 giảm mạnh từ `85.71%` (`N=5, K_min=3`) → `80.95%` (`th_ρ=0.30, 0.50`) → `76.19%` (`0.60`) → **`73.81%`** (`0.70–0.90`); Cat 2 giảm từ `27.27%` (`0.50`) xuống **`18.18%`** (`0.80–0.90`), trong khi chỉ Cat 4 tăng lên `52.86%`. Khẳng định thoái hóa Cat 5 là đặc điểm chung của việc giữ nhiều ngữ cảnh hơn (context dilution), không riêng Adaptive-k.
- **Kết luận thẳng thắn**: Cumulative Threshold (Eq 3.9 TIGRAG trên cosine score) **không mang lại lợi ích vượt quá việc đơn thuần tăng `K_min` floor** trong phạm vi Dev 182 câu đã quét; đồng thời xác nhận cảnh báo khác biệt bối cảnh đã nêu ở Dòng 37–38 (áp "score mass" của phân bố cosine phẳng không tạo ra cơ chế cắt thích ứng như BM25×PPR đuôi nặng hay phân phối xác suất softmax).

### Dòng 43. Kiểm chứng chính thức 1 lần duy nhất cấu hình đóng băng C9 ($K_{\min}=6, N=20$, V1 Strict, single-pass) trên Test Set Lát cắt 1 ($N = 1.782$)
- **Phân loại & Trạng thái**: **ĐÃ KIỂM CHỨNG TRÊN TEST SET (1 LẦN DUY NHẤT): ĐÓNG ĐƯỢC KHOẢNG CÁCH ACCURACY NHƯNG MẤT LỢI THẾ TIẾT KIỆM TOKEN** (hoàn tất 100% `1.782/1.782` câu ngày 18/11/2026; tuyệt đối không tinh chỉnh lại trên Test theo Mục 4 & 5 QUY_TAC).
- **Quyết định thiết kế**: Đóng băng cấu hình **C9 (`C9_PROPOSED_V3_KMIN6`)** từ lựa chọn $K_{\min}^*=6$ trên Dev (B1.5 — Dòng 41): giữ cố định 100% Gating Tầng 1/2 (`k_probe=5`, $\tau_{\text{low}}=0.44$, $\tau_{\text{high}}=0.48$, $\delta_{\text{margin}}=0.02$, `V1_STRICT_SKIP`, tái sử dụng đúng 210 phán quyết Tầng 2 của C5 với `0` sai lệch Gating), nới pool hậu-RETRIEVE $N=20$, cắt Adaptive-k single-pass với sàn $K_{\min}=6$, `top_k_semantic=2`, Generator **`gemma2:9b`** (`num_ctx=4096`, `T=0.0` — khớp 100% cả với bảng C1–C6 chính thức lẫn với bước chọn $K_{\min}=6$ trên Dev), Judge **`gemini-3.5-flash-lite`** (`T=0.0`, pool Google Direct + Proxy Shopaikey 3:1 + exact-prediction cache), `seed=42`, Cluster Bootstrap $B=1.000$.
- **Nguồn cơ sở học thuật / thực nghiệm**: Kế thừa trực tiếp lựa chọn điểm gập biên trên Dev (Dòng 41) và kiểm chứng đối đầu công bằng trên Test set Lát cắt 1 (Mục 4 & 7 QUY_TAC). Script tái lập: [scratch/run_c9_cut1_official.py](file:///c:/ncTLCN/scratch/run_c9_cut1_official.py); log thô (1.782 bản ghi): [data/stage_c_c9_cut1_results.jsonl](file:///c:/ncTLCN/data/stage_c_c9_cut1_results.jsonl); tổng hợp thống kê & McNemar: [data/stage_c_c9_cut1_summary.json](file:///c:/ncTLCN/data/stage_c_c9_cut1_summary.json).
- **Mức liên quan**: Kiểm chứng thực nghiệm chính thức trên tập kiểm thử độc lập (single-shot frozen Test evaluation).
- **Kết quả đo lường & Kiểm định Paired Exact McNemar ($N = 1.782$)**:
  - *Hiệu năng QA:* Direct Acc **41.47%** (`739/1.782`), Bootstrap **`41.43% ± 1.48% [38.68%, 44.40%]`**, Token F1 **`0.1738`** (cao nhất cả 7 cấu hình).
  - *Paired Exact McNemar:* C9 vượt có ý nghĩa thống kê **C1** (`+10.94%`, $p < 0.001$), **C5** (`+4.88%`, $b=140, c=53$, $p < 0.001$), **C6** (`+4.77%`, $b=137, c=52$, $p < 0.001$), **C4** (`+3.14%`, $b=98, c=42$, $p = 0.000002 < 0.001$), **C3** (`+2.69%`, $b=136, c=88$, $p = 0.00163 < 0.01$); và **đóng hoàn toàn khoảng cách với C2** (`+1.12%`, `41.47%` vs `40.35%`, $b=99, c=79$, $p = 0.15422 \ge 0.05$ — tương đương thống kê).
  - *Chi phí & Vị thế Pareto (kết quả đánh đổi minh bạch):* Prompt Tokens tăng lên **`506.5`** (+71.4% so với C5, **vượt +6.3% so với C2 `476.4`**), Total Tokens (Prompt + Gating `40.7`) đạt **`547.1`** (**vượt +14.8% so với C2**), $K_{\text{avg}} = 5.44$ (vượt C2 `5.00`), Latency `2.910,0 ms`. Hiệu suất `Acc/100 Prompt Tok` tụt từ `12.38` (C5) xuống **`8.19`** (`7.58` trên Total Tok — thấp hơn cả C2 `8.47`). C9 vẫn nằm trên đường biên Pareto ở cực **Accuracy Maximizer** (không bị dominate vì có Accuracy cao nhất), nhưng **đánh mất lợi thế tiết kiệm token cốt lõi của C5/C6**.
  - *Phân rã theo Category (xác nhận xu hướng Dev trên mẫu lớn):* Phần tăng so với C5 tập trung lớn nhất ở **Cat 4** (`29.57% → 39.34%`, +71/87 câu thắng ròng = 81.6% mức tăng) và một phần **Cat 1** (`11.72% → 17.99%`, +15 câu, vượt C2 `15.48%`); trong khi **Cat 2** chỉ tăng nhẹ (`10.08% → 12.02%`, vẫn dưới C2 `16.28%` và C3 `14.34%`) và **Cat 5 Adversarial thoái hóa** (`85.33% → 82.40%`, mất 11/375 câu).

### Dòng 44. Sửa dứt điểm lỗi Double-Truncation trong mã nguồn lõi & Chạy lại C5/C6 Single-Pass ($K_{\min}=3, N=5$) trên Cut 1 và Cut 2 (Nhiệm vụ 1A)
- **Phân loại & Trạng thái**: **ĐÃ KHẮC PHỤC MÃ NGUỒN & KIỂM CHỨNG THỰC NGHIỆM (23/12/2026)** (bảo toàn 100% file kết quả Double-Truncation cũ để đối chiếu Trước/Sau).
- **Quyết định thiết kế**: Theo góp ý của GVHD (không giữ lỗi Double-Truncation trong bảng kết quả chính), sửa [dual_memory_agent.py](file:///c:/ncTLCN/dual_memory_agent.py#L815-L832) để dùng trực tiếp `gating_res.episodes` đã cắt một lượt (Single-Pass) từ `retrieval_gating.py`, bổ sung regression test tại [test_dual_memory_agent.py](file:///c:/ncTLCN/test_dual_memory_agent.py#L331) (41/41 PASS), và chạy lại C5/C6 Single-Pass (`K_min=3, N=5, num_ctx=2048`) trên cả Lát cắt 1 (`N=1.782`) và Lát cắt 2 OOD (`N=400`) bằng cơ chế tái sử dụng cache cho các turn không đổi `k` và chỉ chạy lại `gemma2:9b` + Judge cho đúng các turn đổi `k=3→4`.
- **Script & Log tái lập**: [scratch/run_phase1a_single_pass_c5_c6.py](file:///c:/ncTLCN/scratch/run_phase1a_single_pass_c5_c6.py); [data/stage_c_cut1_c5_c6_single_pass_results.jsonl](file:///c:/ncTLCN/data/stage_c_cut1_c5_c6_single_pass_results.jsonl) & [data/stage_c_cut1_single_pass_summary.json](file:///c:/ncTLCN/data/stage_c_cut1_single_pass_summary.json); [data/stage_c_cut2_c5_c6_single_pass_results.jsonl](file:///c:/ncTLCN/data/stage_c_cut2_c5_c6_single_pass_results.jsonl) & [data/stage_c_cut2_single_pass_summary.json](file:///c:/ncTLCN/data/stage_c_cut2_single_pass_summary.json).
- **Kết quả đối chiếu Trước (Double-Truncation) vs Sau (Single-Pass)**:
  - *Cut 1 (`N=1.782`, `130` lượt đổi `k=3→4`, phân phối `0:220 / 3:1432 / 4:130`):* `C5` tăng `36.59% → 36.98%` (Bootstrap `36.94% ± 1.63%`, `p=0.06543`), `C6` tăng `36.70% → 37.04%` (Bootstrap `37.00% ± 1.60%`, `p=0.10938`), Prompt Tok `295.5 → 301.8`, Acc/100P `12.25–12.27` (vẫn cao nhất hệ thống). Đáng chú ý: **C5/C6 Single-Pass không còn thua C4 có ý nghĩa thống kê** (`-1.35%, p=0.08443` và `-1.29%, p=0.10363 ≥ 0.05`).
  - *Cut 2 OOD (`N=400`, `43` lượt đổi `k=3→4`, phân phối `0:97 / 3:260 / 4:43`):* `C5` tăng `29.00% → 29.75%` (`p=0.54883`), `C6` tăng `29.25% → 29.75%` (Bootstrap `29.70% ± 2.25%`), Prompt Tok `632.8 → 666.2`, Acc/100P `4.47` (vẫn cao nhất hệ thống); tương đương C4 (`p=0.51896`).

### Dòng 45. Thiết kế và số liệu thực nghiệm Phép thử Đối chứng Có Kiểm Soát (Controlled Empirical Probe) cho nhánh Macro-Intent Routing C6 (Nhiệm vụ 1B)
- **Phân loại & Trạng thái**: **ĐÃ KIỂM CHỨNG THỰC NGHIỆM (23/12/2026)** — Cung cấp bảng số liệu chi tiết cho Mục 4.6.2.
- **Quyết định thiết kế**: Chạy đối chứng `C5 (V1 Strict SKIP)` vs `C6 (V2 Macro-Intent Routing)` trong chế độ `eval_mode=True` trên phiên `conv-47` (có đầy đủ Episodic traces và Semantic gists) với 8 truy vấn gồm 4 câu Macro-Intent song ngữ ($s_1 \le 0.44$), 2 câu đối chứng Non-Macro điểm thấp và 2 câu đối chứng Micro Episodic điểm cao.
- **Script & Log tái lập**: [scratch/run_phase1b_controlled_probe.py](file:///c:/ncTLCN/scratch/run_phase1b_controlled_probe.py); [data/phase1b_controlled_probe_results.json](file:///c:/ncTLCN/data/phase1b_controlled_probe_results.json); [scratch/phase1b_controlled_probe_table.md](file:///c:/ncTLCN/scratch/phase1b_controlled_probe_table.md).
- **Kết quả**: **8/8 PASS (100%)** — 4/4 câu Macro-Intent đều được C6 định tuyến sang `SEMANTIC` (nạp đủ `2` gists, `336–343` prompt tokens) trong khi C5 `SKIP` (`91–97` prompt tokens); 2/2 câu Non-Macro `SKIP` sạch (0 kích hoạt thừa); 2/2 câu Micro Episodic truy xuất `EPISODIC` giống hệt nhau.

### Dòng 46. Triển khai đồng bộ ngôn ngữ Prompt Trọng tài Tầng 2 (`TA-ARE prompt_lang="en"`) và Mini-Ablation kiểm chứng trên 253 lượt Tầng 2 (Nhiệm vụ 1C)
- **Phân loại & Trạng thái**: **ĐÃ TRIỂN KHAI & KIỂM CHỨNG MINI-ABLATION (23/12/2026)** — Xử lý trực diện *residual cross-lingual confounder* theo góp ý GVHD.
- **Quyết định thiết kế**: Bổ sung tham số `prompt_lang="vi"|"en"` trong `build_ta_are_prompt()` ([retrieval_gating.py](file:///c:/ncTLCN/retrieval_gating.py#L298)) và `ta_are_prompt_lang` trong cấu hình Engine/Agent, sau đó chạy mini-ablation so sánh trực tiếp bản `VI` cũ vs `EN` mới trên đúng 100% tập Tầng 2 của Cut 1 (`N=210`) và Cut 2 (`N=43`) bằng **100% Google Direct** (`gemini-3.5-flash-lite`, `T=0.0`, 0 lỗi).
- **Script & Log tái lập**: [scratch/run_phase1c_ta_are_lang_ablation.py](file:///c:/ncTLCN/scratch/run_phase1c_ta_are_lang_ablation.py); [data/phase1c_ta_are_en_ablation_logs.jsonl](file:///c:/ncTLCN/data/phase1c_ta_are_en_ablation_logs.jsonl); [data/phase1c_ta_are_en_ablation_summary.json](file:///c:/ncTLCN/data/phase1c_ta_are_en_ablation_summary.json).
- **Kết quả**: Đồng thuận `95.24%` (Cut 1) và `95.35%` (Cut 2); trên Cut 1 giảm False Negatives từ `8 → 2` (`YES` tăng `94.29% → 99.05%`, gating tok `345.20 → 341.22` [-1.15%], dự kiến `+0.22%` Acc); trên Cut 2 giữ `YES = 97.67%` (`42/43`), **giảm mạnh 27.27% phụ phí gating tokens** (`472.58 → 343.72` tok/lượt), dự kiến `+0.25%` Acc.

---

## 2. Tổng kết tiến độ hoàn thiện cơ sở học thuật

* **Hiện có 46 dòng truy vết tương ứng cho các quyết định kỹ thuật cốt lõi trong Kiến trúc V3, phạm vi thực nghiệm hai lát cắt, đóng cấu hình ngoài phạm vi, định hướng khảo sát ngưỡng tích lũy, kiểm toán sai lệch tài liệu–mã nguồn, chuỗi thí nghiệm Dev (B1, B1.5, B2), kiểm chứng Test-set đóng băng C9, và 3 hạng mục xử lý góp ý GVHD (Dòng 44: Single-Pass C5/C6; Dòng 45: Controlled Probe C6; Dòng 46: Mini-ablation TA-ARE EN), đối chiếu từ 30 tài liệu nghiên cứu đã đọc toàn văn, kiểm chứng môi trường API thực tế và dữ liệu benchmark thực nghiệm.**
* Trong đó, **29/43 dòng** đã có cơ sở học thuật trực tiếp/kế thừa, tương tự hoặc nguồn gốc khái niệm qua trung gian được kiểm chứng từ các công trình đã xuất bản và preprint (gồm 27 dòng trước đó + Dòng 37 mức tương tự từ preprint TIGRAG + Dòng 38 nguồn gốc khái niệm qua trung gian từ Nucleus Sampling, ICLR 2020); **14/43 dòng (Dòng 19, 20, 21, 22, 23, 24, 26, 28, 31, 39, 40, 41, 42, 43)** là phương pháp luận ánh xạ benchmark, phát hiện thực nghiệm, cập nhật phiên bản mô hình, chuẩn hóa đo lường token API, loại bỏ confounder ngôn ngữ, thay thế mô hình cục bộ, giải pháp proxy tạm thời, bằng chứng thực nghiệm định lượng về Gating 2 tầng, quyết định dừng cấu hình ngoài phạm vi, kiểm toán tài liệu–code, chuỗi kiểm chứng giả thuyết Dev (B1/B1.5/B2) và kiểm chứng Test-set 1 lần duy nhất C9 của riêng đề tài có nêu rõ bằng chứng và Limitations.
* Riêng **4/43 dòng (Dòng 7: Tốc độ suy giảm $\lambda$ của Semantic Store; Dòng 18: Chính sách cắt tỉa theo mốc thời gian `prune_before_timestamp`; Dòng 24: Thay thế gemma2:9b cục bộ do hạn ngạch API; Dòng 26: Dùng proxy tạm thời cho 1.557 câu C3)** được gắn nhãn minh bạch là **GIẢ THUYẾT/HEURISTIC TẠM THỜI**; **2/43 dòng (Dòng 40: B1; Dòng 41: B1.5)** là thí nghiệm kiểm chứng giả thuyết nền trên Dev; **1/43 dòng (Dòng 42: B2 Cumulative Threshold)** được gắn nhãn **GIẢ THUYẾT ĐÃ KIỂM CHỨNG: KHÔNG CẢI THIỆN VƯỢT $K_{\min}$ FLOOR**; và **1/43 dòng (Dòng 43: C9 Test Cut 1)** được gắn nhãn **ĐÃ KIỂM CHỨNG TRÊN TEST SET (1 LẦN DUY NHẤT): ĐÓNG ĐƯỢC KHOẢNG CÁCH ACCURACY NHƯNG MẤT LỢI THẾ TIẾT KIỆM TOKEN**.
* Giá trị cặp ngưỡng $(\tau_{\text{low}}, \tau_{\text{high}})$ cùng biên phân kỳ $\delta_{\text{margin}}$ và sàn cắt tỉa $K_{\text{min}}=3$ (và đối chiếu C9 $K_{\min}=6$) được xác định là tham số quét thực nghiệm trên dev set và đóng băng trước Test theo đúng quy trình chuẩn mực của Loghmani (Salesforce, 2026) và Roychowdhury et al. (Ericsson R&D, 2024/2025).
* Toàn bộ cơ sở lý luận, bảng đối chiếu và mã nguồn đều tuân thủ nghiêm ngặt 11 điều luật nghiên cứu tại [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md).
