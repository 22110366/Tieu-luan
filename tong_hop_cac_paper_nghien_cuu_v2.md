# TỔNG HỢP CÁC CÔNG TRÌNH NGHIÊN CỨU CỐT LÕI (PHIÊN BẢN V2)
## Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent

> **Phiên bản**: V2 (Cập nhật ngày 28/09/2026)  
> **Phạm vi tổng hợp**: 12 công trình khoa học nền tảng và cập nhật (2011 – 2026), bao gồm lý thuyết sinh học thần kinh, các kiến trúc bộ nhớ kép tiên tiến, nguyên lý Cascade/Routing cho Retrieval Gating, baseline đối chứng và các benchmark chuẩn mực.  
> **Nguyên tắc học thuật**: Tuân thủ nghiêm ngặt bộ quy tắc nghiên cứu [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md). Mọi số liệu, tác giả, năm và kết quả thực nghiệm đều được trích xuất và kiểm chứng trực tiếp từ toàn văn tài liệu gốc.

---

## MỤC LỤC

1. [NHÓM 1: NỀN TẢNG SINH HỌC THẦN KINH](#nhóm-1-nền-tảng-sinh-học-thần-kinh)
   - 1.1. Complementary Learning Systems (CLS) — O'Reilly et al. (2011 / McClelland et al., 1995)
2. [NHÓM 2: CÁC KIẾN TRÚC BỘ NHỚ KÉP VÀ DÀI HẠN CHO AI AGENT (2024–2026)](#nhóm-2-các-kiến-trúc-bộ-nhớ-kép-và-dài-hạn-cho-ai-agent-20242026)
   - 2.1. HippoRAG — Jiménez Gutiérrez et al. (NeurIPS 2024)
   - 2.2. HEMA — Kwangseob Ahn (2025)
   - 2.3. Human-Inspired Memory Architecture — Kerestecioglu et al. (Microsoft, 2026)
   - 2.4. CraniMem — Mody et al. (2026)
   - 2.5. ScrapMem — Ren et al. (2026)
   - 2.6. FluxMem — Lu et al. (arXiv:2602.14038, 2026)
3. [NHÓM 3: CƠ SỞ CHO RETRIEVAL GATING & ĐỊNH TUYẾN CASCADE](#nhóm-3-cơ-sở-cho-retrieval-gating--định-tuyến-cascade)
   - 3.1. FrugalGPT — Chen, Zaharia, Zou (Stanford, 2023)
   - 3.2. RetrievalQA & TA-ARE — Zhang, Fang, Chen (Findings of ACL 2024, arXiv:2402.16457)
4. [NHÓM 4: BASELINE ĐỐI CHỨNG VÀ PHƯƠNG PHÁP CẮT THÍCH ỨNG THEO ĐIỂM](#nhóm-4-baseline-đối-chứng-và-phương-pháp-cắt-thích-ứng-theo-điểm)
   - 4.1. SmartSearch — Derehag, Calva, Ghiurau (Midbrain, arXiv:2603.15599, 2026)
5. [NHÓM 5: CÁC BỘ BENCHMARK CHUẨN MỰC CHO ĐÁNH GIÁ BỘ NHỚ DÀI HẠN & GATING](#nhóm-5-các-bộ-benchmark-chuẩn-mực-cho-đánh-giá-bộ-nhớ-dài-hạn--gating)
   - 5.1. LongMemEval — Wu et al. (UCLA & Tencent AI Lab, ICLR 2025 / arXiv:2410.10813)
   - 5.2. LoCoMo — Maharana et al. (UNC Chapel Hill & Google DeepMind, ACL 2024 / arXiv:2402.17753)
6. [BẢNG TỔNG HỢP VÀ ĐỐI CHIẾU 12 CÔNG TRÌNH](#bảng-tổng-hợp-và-đối-chiếu-12-công-trình)
7. [TỔNG KẾT VÀ BÀI HỌC ÁP DỤNG TRỰC TIẾP CHO TIỂU LUẬN CHUYÊN NGÀNH](#tổng-kết-và-bài-học-áp-dụng-trực-tiếp-cho-tiểu-luận-chuyên-ngành)

---

## NHÓM 1: NỀN TẢNG SINH HỌC THẦN KINH

### 1.1. Complementary Learning Systems (CLS) — O'Reilly et al. (2011 / McClelland et al., 1995)

* **Tên bài báo & Thông tin chung**: *"Complementary Learning Systems"*, Randall C. O’Reilly, Rajan Bhattacharyya, Michael D. Howard, Nicholas Ketz (*Cognitive Science*, 2011 / cập nhật năm 2014, kế thừa mô hình kinh điển McClelland, McNaughton & O'Reilly năm 1995 - MMO95).
* **Vấn đề / Thách thức cốt lõi**:
  * Hiện tượng **quên thảm họa (*catastrophic interference / forgetting*)** trong mạng nơ-ron nhân tạo khi học tuần tự các biểu diễn phân bố trùng lặp.
  * Mâu thuẫn cấu trúc giữa khả năng **ghi nhớ nhanh từng sự kiện cụ thể** (*one-shot memorization*) và khả năng **khái quát hóa cấu trúc thống kê** (*generalization/inference*).
* **Cơ sở sinh học & Phân tách hai hệ thống**:
  1. **Hippocampus (Hải mã - Hệ thống học nhanh)**: Sử dụng biểu diễn thưa (*sparse representations*), thực hiện **Phân tách mẫu (*Pattern Separation*)** qua Dentate Gyrus (DG) và **Hoàn thiện mẫu (*Pattern Completion*)** qua vùng CA3/CA1. Ký ức được lưu trữ tách biệt, không bị chồng đè.
  2. **Neocortex (Vỏ não mới - Hệ thống học chậm)**: Sử dụng biểu diễn phân bố trùng lặp (*overlapping distributed representations*), tích lũy tri thức từ từ qua thời gian để tạo ra cấu trúc ngữ nghĩa tổng quát (*semantic gist*).
  3. **Củng cố qua phát lại (*Neuronal Replay / Interleaved Replay*)**: Trong giấc ngủ sóng chậm (Slow-Wave Sleep - SWS), Hippocampus phát lại các xung sóng nhọn (*sharp-wave ripples*) sang Neocortex, giúp Neocortex học xen kẽ thông tin cũ và mới mà không làm hỏng tri thức cũ.
  4. **Cơ chế điều phối (Gating Dynamics)**: Dao động sóng Theta (4–8 Hz) đóng vai trò cổng chuyển đổi pha giữa Mã hóa (Encoding) và Truy xuất (Retrieval).
* **Ý nghĩa đối với đề tài TLCN**: Đây là **nền tảng lý thuyết tối thượng (Theoretical Foundation)** chứng minh rằng một Agent AI dài hạn bắt buộc phải có kiến trúc bộ nhớ kép (kết hợp Episodic Buffer học nhanh, lưu nguyên bản và Semantic Memory học chậm, tóm tắt tổng quát) thay vì chỉ sử dụng một kho vector đơn lẻ hay cửa sổ ngữ cảnh mở rộng.

---

## NHÓM 2: CÁC KIẾN TRÚC BỘ NHỚ KÉP VÀ DÀI HẠN CHO AI AGENT (2024–2026)

### 2.1. HippoRAG — Jiménez Gutiérrez et al. (NeurIPS 2024)

* **Tên bài báo & Thông tin chung**: *"HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models"*, Bernal Jiménez Gutiérrez, Yiheng Shu, Yu Gu, Michihiro Yasunaga, Yu Su (NeurIPS 2024, arXiv:2404.16789).
* **Vấn đề cốt lõi**: Các hệ thống RAG thông thường (Dense Retrieval / BM25) thất bại ở các truy vấn suy luận đa chặng (*multi-hop reasoning*) khi không có từ khóa trùng lặp trực tiếp giữa các đoạn văn bản rời rạc.
* **Cơ chế hoạt động**:
  * Dựa trên **Lý thuyết chỉ mục Hippocampus (*Hippocampal Indexing Theory*)**: OpenIE Knowledge Graph đóng vai trò là chỉ mục liên tưởng (*Hippocampal Index*), còn kho văn bản thô đóng vai trò là Neocortex.
  * Khi truy vấn đến, các thực thể được ánh xạ thành các nút hạt giống (*seed nodes*). Thuật toán **Personalized PageRank (PPR)** lan truyền dòng kích hoạt qua các cạnh đồ thị để tìm các đoạn văn bản liên quan sâu sắc nhất.
* **Kết quả thực nghiệm**: Trên HotpotQA và MuSiQue, HippoRAG tăng độ chính xác truy xuất lên tới **12 điểm phần trăm (12 pp)** so với RAG chuẩn.
* **Hạn chế đối với TLCN**: HippoRAG **truy xuất mặc định ở mọi lượt** (không có Gating), chi phí xây dựng đồ thị ban đầu cao và chưa phân tách rõ ràng pha học nhanh/chậm.

### 2.2. HEMA — Kwangseob Ahn (2025)

* **Tên bài báo & Thông tin chung**: *"HEMA: A Hippocampus-Inspired Extended Memory Architecture for Long-Context AI Conversations"*, Kwangseob Ahn (arXiv:2504.16754, 2025).
* **Vấn đề cốt lõi**: Hội thoại kéo dài hàng trăm/hàng nghìn lượt gây bùng nổ token vượt context window và làm suy giảm độ chính xác khôi phục sự kiện (*factual recall*).
* **Cơ chế hoạt động**:
  * Kiến trúc kép: **Compact Memory** (tóm tắt ngữ nghĩa toàn cục 1 câu, áp dụng cơ chế *Summary-of-Summaries - SoS* mỗi 100 lượt để chống trôi nội dung) + **Vector Memory** (lưu verbatim chunks, nhúng qua sentence-transformers, tìm kiếm FAISS IVF).
  * **Semantic Forgetting**: Cắt tỉa 0.5% vector có điểm nổi bật thấp nhất định kỳ 100 lượt dựa trên độ tươi (*freshness*) và tần suất truy xuất.
* **Kết quả thực nghiệm**: Duy trì prompt budget luôn dưới **3,500 tokens** cho hội thoại >500 lượt (>250K tokens). Tăng Factual Recall từ **41% lên 87%**, giảm 34% độ trễ nhờ Forgetting với mức suy giảm recall < 2 pp. Quy trình thực nghiệm nghiêm ngặt: 10 random seeds, khoảng tin cậy 95%, paired t-test.
* **Hạn chế đối với TLCN**: **Không có Retrieval Gating** — Vector Memory bị gọi ngầm định ở mọi lượt hội thoại.

### 2.3. Human-Inspired Memory Architecture — Kerestecioglu et al. (Microsoft, 2026)

* **Tên bài báo & Thông tin chung**: *"Human-Inspired Memory Architecture for LLM Agents"*, Doga Kerestecioglu, Alexei Robsky, Clemens Vasters, Anshul Sharma, Yitzhak Kesselman (Microsoft, arXiv:2605.08538, 2026).
* **Vấn đề cốt lõi**: Agent thiếu vòng đời quản lý bộ nhớ kiên trì; việc mở rộng context window gây tốn chi phí nhưng không tăng trí tuệ; RAG thô thiếu cơ chế quên dẫn đến nhiễu và sai lệch thực tế.
* **Cơ chế hoạt động**:
  * Tích hợp 6 cơ chế thần kinh qua hệ thống 3 tầng: **Hot Cache** (ngắn hạn, TTL phút) $\rightarrow$ **Warm Episodic Vector Store** (trung hạn, TTL tuần) $\rightarrow$ **Long-term Semantic Knowledge Graph** (vĩnh viễn).
  * **Sleep-phase Consolidation**: Chạy offline định kỳ (~6 giờ), chấm điểm quan trọng theo 5 thành phần (recency 0.25, frequency 0.25, Bayesian surprise 0.20, entity salience 0.15, outcome 0.15).
  * **Adaptive Forgetting**: Suy giảm hàm mũ ($\lambda = 0.001$, chu kỳ bán rã $\approx 29$ ngày) qua 6 mức chi tiết (L0: 100% full record $\rightarrow$ L5: Tombstone 0%).
  * **Engram Maturation & Reconsolidation**: Ký ức mới nằm ở trạng thái im lặng, trưởng thành sau 2 tuần; khi truy xuất sẽ vào trạng thái biến đổi (*labile state*) trong 60 phút để sửa đổi mâu thuẫn.
* **Kết quả thực nghiệm & Phát hiện cực kỳ quan trọng cho TLCN**:
  * Trên bộ dữ liệu VSCode (120K events): Đạt **97.2% retention precision, giảm 58% dung lượng lưu trữ**.
  * **Bằng chứng thực nghiệm cốt tử**: Ablation của paper chứng minh rằng **hợp nhất bằng cách tóm tắt/gộp cụm tích cực (aggressive summarization consolidation) phá hủy nghiêm trọng chi tiết cần cho QA (accuracy tụt từ ~77% xuống ~48%)**, trong khi **khử trùng lặp có kiểm soát (dedup-based consolidation) thì an toàn**.
* **Ý nghĩa đối với đề tài TLCN**: Đây là bằng chứng khoa học vững chắc biện minh cho quyết định của đề tài: **chủ động rút gọn Semantic Memory** (chỉ batch summarization + time decay đơn giản, hoãn hợp nhất/khử trùng lặp tri thức phức tạp sang KLTN/paper) nhằm bảo toàn độ chính xác và tránh ảo giác hệ thống.

### 2.4. CraniMem — Mody et al. (2026)

* **Tên bài báo & Thông tin chung**: *"CraniMem: Cranial Inspired Gated and Bounded Memory for Agentic Systems"*, Pearl Mody, Mihir Panchal, Rishit Kar, Kiran Bhowmick, Ruhina Karani (arXiv:2603.15642, 2026).
* **Vấn đề cốt lõi**: Bộ nhớ Agent dạng cơ sở dữ liệu mở rộng vô hạn dễ bị tiêm nhiễm thông tin gẫu/nhiễu (*distractor/noise injection*) và bùng nổ kích thước.
* **Cơ chế hoạt động**:
  * Kiến trúc kép có giới hạn: **Bounded Episodic Buffer** (hàng đợi FIFO giới hạn $N$ lượt) + **Structured Knowledge Graph** (Semantic).
  * **RAS Filter (Cổng kiểm soát)**: Tính độ tương đồng Cosine giữa đầu vào $u_t$ và mục tiêu agent $g_t$; loại bỏ nếu dưới ngưỡng $\tau_{\text{noise}}$.
  * **Utility Tagger**: Chấm điểm dựa trên tầm quan trọng ($I$), bất ngờ ($S$) và cảm xúc ($E$).
  * **Prioritized Replay Consolidation**: Sau mỗi $N$ lượt, tính $ReplayScore = BaseUtility \times (1 + \alpha FreqBonus)$. Nếu vượt $\tau_{\text{consolidation}}$, Linkage Engine trích xuất thực thể đưa vào Knowledge Graph.
* **Kết quả thực nghiệm**: Trên HotpotQA (điều kiện Noisy), CraniMem đạt F1 Noisy 0.312 với **độ sụt giảm do nhiễu ($\Delta_{\text{noise}}$) chỉ 0.011**, vượt trội so với Vanilla RAG ($\Delta_{\text{noise}} = 0.027$) và Mem0 ($\Delta_{\text{noise}} = 0.036$).
* **Mối liên hệ & Khác biệt bối cảnh với đề tài TLCN**:
  * *CraniMem*: Áp dụng Gating ở **chiều ghi (*write-path*)** nhằm ngăn rác lọt vào bộ nhớ.
  * *Đề tài của chúng ta*: Áp dụng Gating ở **chiều đọc (*read-path*)** nhằm quyết định khi nào cần gọi bộ nhớ dài hạn ra context. Hai cơ chế bổ trợ hoàn hảo cho nhau, khẳng định tầm quan trọng của "Gating" trong kiến trúc bộ nhớ Agent.

### 2.5. ScrapMem — Ren et al. (2026)

* **Tên bài báo & Thông tin chung**: *"ScrapMem: Bio-inspired Personalized Multimodal Memory Framework for Edge Devices via Optical Forgetting"*, Yuxiang Ren et al. (arXiv:2605.03804, 2026).
* **Vấn đề cốt lõi**: Bộ nhớ đa phương thức (text, image, video) trên thiết bị biên đối mặt với rào cản khổng lồ về dung lượng lưu trữ và chi phí tính toán.
* **Cơ chế hoạt động**:
  * Mô phỏng hành vi làm sổ lưu niệm (Scrapbook): Gom dữ liệu thành Scrapbook Pages (lưu bằng chứng) + Episodic Memory Graph (EM-Graph).
  * **Ma trận sự cố nhị phân Q-matrix** ($Q \in \{0, 1\}^{|P| \times |V|}$): Tăng tốc độ truy xuất đường dẫn sự kiện (EM-Paths) bằng phép nhân ma trận nhị phân cực nhanh.
  * **Optical Forgetting (Quên quang học)**: Phân rã độ phân giải và chất lượng ảnh JPEG theo thời gian $\tau$. Chi tiết vụn biến mất, chỉ giữ lại cấu trúc sự kiện nòng cốt.
* **Kết quả thực nghiệm**: Trên ATM-Bench, ScrapMem cắt giảm **93.0% dung lượng lưu trữ** (từ 4.3 GB xuống 299 MB) mà vẫn duy trì trên 90% hiệu năng SOTA (Joint@10 đạt 46.3% vs. No-Forget 51.0%).
* **Ý nghĩa đối với đề tài TLCN**: Minh chứng cho hướng mở rộng đa phương thức trên thiết bị biên; bổ sung góc nhìn về cơ chế "quên có chủ đích" để kiểm soát dung lượng bộ nhớ.

### 2.6. FluxMem — Lu et al. (arXiv:2602.14038, 2026)

* **Tên bài báo & Thông tin chung**: *"Choosing How to Remember: Adaptive Memory Structures for LLM Agents"*, Mingfei Lu, Mengjia Wu, Feng Liu, Jiawei Xu, Weikai Li, Haoyang Wang, Zhengdong Hu, Ying Ding, Yizhou Sun, Jie Lu, Yi Zhang (UTS, Uni of Melbourne, UT Austin, UCLA - Preprint tháng 02/2026).
* **Vấn đề cốt lõi**:
  * Các hệ thống bộ nhớ hiện tại mặc định ép buộc **duy nhất một cấu trúc** (chỉ Linear, chỉ Graph hoặc chỉ Hierarchy) cho mọi tình huống (*Single-structure assumption*).
  * Thiếu cơ chế **lựa chọn cấu trúc thích ứng theo hội thoại** (*Conversation-adaptive selection*).
  * **Ngưỡng tương đồng cố định rất giòn (*Brittle Similarity Thresholds*)**: Việc đặt một ngưỡng Cosine cứng (ví dụ $\ge 0.8$) để quyết định hợp nhất ký ức rất dễ bị nhiễu và thất bại khi phân bố điểm số thay đổi qua các giai đoạn hội thoại.
* **Cơ chế hoạt động**:
  * **Phân tầng 3 cấp độ**: Short-Term Interaction Memory (STIM - giới hạn nghiêm ngặt 4 pages theo tâm lý học nhận thức Cowan, eviction theo LRU) $\rightarrow$ Mid-Term Episodic Memory (MTEM - hỗ trợ 3 cấu trúc: Linear, Graph, Hierarchical) $\rightarrow$ Long-Term Semantic Memory (LTSM - cắt tỉa theo eligibility: usage, recency, confidence).
  * **Bộ chọn Cấu trúc Thích ứng (Context-Aware Selector)**: Dùng mạng MLP 2 lớp nhận đầu vào 12 đặc trưng hiển ngôn nhẹ (page count, entity density, relation indicators, topic diversity, topic transitions, is_qna_pattern, is_decision_tree, time span...) để dự đoán xác suất chọn Linear, Graph hay Hierarchical. Huấn luyện qua giám sát ngoại tuyến (*offline supervision*) trên tập Multi-Session Chat (MSC).
  * **Cổng xác suất BMM Gate (*Beta Mixture Model Gating*)**: Thay thế ngưỡng cứng bằng mô hình hỗn hợp Beta 2 thành phần (low vs. high compatibility):
    $$p(x) = \pi_0 \text{Beta}(x; \alpha_0, \beta_0) + \pi_1 \text{Beta}(x; \alpha_1, \beta_1)$$
    Ước lượng qua thuật toán EM. Tính xác suất hậu kỳ $g(x) = P(z = \text{high} \mid x)$. Hợp nhất ký ức khi $g(x) \ge \tau_{\text{BMM}} = 0.5$, kết hợp cơ chế an toàn **minimum-keep fallback** ($m_{\text{min}} = 1$) để chống lọc quá tay (*over-filtering*).
* **Kết quả thực nghiệm**: Trên PERSONAMEM đạt **72.43%** (+9.18% so với baseline mạnh nhất). Trên LoCoMo đạt SOTA với **F1 = 51.16%, ROUGE-L = 49.51%** (+6.14% F1).
* **Ý nghĩa đối với đề tài TLCN**:
  * Là minh chứng học thuật đanh thép khẳng định: **Ngưỡng cố định là giòn, tham số ngưỡng không được chọn tùy tiện mà phải được hiệu chuẩn hoặc mô hình hóa theo phân bố xác suất trên tập dev**.
  * Cung cấp cơ sở lý thuyết cho việc kết hợp cơ chế bảo vệ an toàn (*minimum-keep fallback*) khi thiết kế Gating.

---

## NHÓM 3: CƠ SỞ CHO RETRIEVAL GATING & ĐỊNH TUYẾN CASCADE

### 3.1. FrugalGPT — Chen, Zaharia, Zou (Stanford, 2023)

* **Tên bài báo & Thông tin chung**: *"FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance"*, Lingjiao Chen, Matei Zaharia, James Zou (Đại học Stanford, 2023).
* **Vấn đề cốt lõi**: Chi phí API khi gọi các LLM hàng đầu (như GPT-4) quá đắt đỏ trong các ứng dụng thông lượng cao. Giá thành giữa các LLM chênh lệch tới 2 cấp độ đại lượng (~100 lần), trong khi mô hình đắt tiền nhất không phải lúc nào cũng vượt trội ở mọi truy vấn.
* **Cơ chế kỹ thuật cốt lõi — LLM Cascade (Nguyên lý Rẻ trước, Đắt sau)**:
  * Chuỗi mô hình tuần tự từ rẻ đến đắt: $L = [L_1, L_2, \dots, L_m]$.
  * **Hàm chấm điểm độ tin cậy (*Generation Scoring Function*)** $g(q, a) \in [0, 1]$: Đánh giá chất lượng câu trả lời bằng một bộ phân loại/hồi quy nhẹ (như DistilBERT).
  * **Bộ định tuyến & Ngưỡng leo thang (*Router & Escalation Thresholds*)**: Gọi mô hình rẻ $L_i$. Nếu $g(q, f_{L_i}(q)) \ge \tau_i$, chấp nhận câu trả lời và dừng lại. Nếu $g < \tau_i$, leo thang gọi mô hình đắt hơn tiếp theo.
  * Tối ưu hóa chuỗi mô hình và vector ngưỡng $\tau$ bằng bài toán quy hoạch nguyên có ràng buộc ngân sách (*budget-constrained optimization*).
* **Kết quả thực nghiệm**: Trên HEADLINES, FrugalGPT cắt giảm **98.3% chi phí** so với GPT-4 mà vẫn đạt độ chính xác tương đương; hoặc tăng **1.5% độ chính xác** với chi phí chỉ bằng 1/5 GPT-4. Trên OVERRULING, tiết kiệm **73.3% chi phí** và tăng **1.0% độ chính xác**.
* **Ý nghĩa và Đóng góp trực tiếp cho Đề tài TLCN**:
  * **Tiền lệ học thuật trực tiếp (Foundational Precedent) cho nguyên lý Cascade trong Gating**: Thay vì gọi một LLM đắt tiền ở mọi lượt để phán đoán, hệ thống của chúng ta áp dụng mô hình Cascade 2 tầng: **Tầng 1 lọc nhanh bằng Cosine Similarity (chi phí $\approx 0$ token LLM)** $\rightarrow$ Chỉ khi rơi vào vùng mơ hồ gần ngưỡng (*near-threshold*) mới leo thang kích hoạt **Tầng 2 (LLM Fallback Arbitrator)**.
  * Giúp biến chi phí Gating từ $O(\text{mọi lượt})$ thành $O(\text{lượt mơ hồ})$, tạo ra đường cong đánh đổi (*trade-off curve*) có thể tinh chỉnh giữa chi phí token, độ trễ và độ chính xác.

### 3.2. RetrievalQA & TA-ARE — Zhang, Fang, Chen (Findings of ACL 2024)

* **Tên bài báo & Thông tin chung**: *"RetrievalQA: Assessing Adaptive Retrieval-Augmented Generation for Short-form Open-Domain Question Answering"*, Zihan Zhang, Meng Fang, Ling Chen (UTS & Uni of Liverpool, Findings of ACL 2024 / arXiv:2402.16457).
* **Vấn đề cốt lõi**:
  * Standard RAG thực hiện truy xuất bừa bãi (*indiscriminate retrieval*) ở mọi câu hỏi, làm tăng độ trễ, tốn chi phí và đưa ngữ cảnh nhiễu làm phân tâm LLM.
  * Các phương pháp Adaptive RAG (ARAG) hiện tại thiếu benchmark đánh giá ranh giới giữa tri thức tham số nội tại và tri thức bắt buộc phải truy xuất.
* **Phát hiện thực nghiệm quan trọng**:
  * **Phương pháp hiệu chuẩn ngưỡng (Calibration-based methods, ví dụ Self-RAG)**: Phụ thuộc cực kỳ nặng nề vào việc tinh chỉnh ngưỡng. Ngưỡng thấp ($t=0.25$) dẫn đến truy xuất 100%; ngưỡng cao ($t=0.75$) dẫn đến hoàn toàn không truy xuất (0%).
  * **Phương pháp Prompt thô (Vanilla Prompting)**: Hỏi trực tiếp LLM *"Có cần truy xuất không? [Yes]/[No]"* **hoàn toàn thất bại và không tăng theo quy mô mô hình** (GPT-3.5 chỉ đạt 49.3% accuracy). Nguyên nhân: LLM bị **tự tin thái quá (*overconfident*)** đối với tri thức hiếm/đuôi dài (*long-tail knowledge*), tưởng mình biết nên chọn "No", dẫn đến sinh ra câu trả lời sai hoặc ảo giác.
* **Giải pháp đề xuất — TA-ARE (*Time-Aware Adaptive REtrieval*)**:
  * **Nhận thức thời gian (*Time Awareness*)**: Đưa chỉ dẫn mốc thời gian thực `Today is {current_date()}` vào prompt.
  * **Minh họa ngữ cảnh (4-shot ICL)**: Cung cấp 2 ví dụ `[Yes]` (câu hỏi tri thức đuôi dài mà mô hình dễ sai) và 2 ví dụ `[No]` (câu hỏi tri thức phổ biến hiển nhiên).
  * Kết quả: Tăng trung bình **+14.9% độ chính xác truy xuất** và **+6.7% độ chính xác trả lời**; với GPT-3.5, độ chính xác truy xuất tăng ngoạn mục từ **49.3% lên 86.3%**.
* **Ý nghĩa và Đóng góp trực tiếp cho Đề tài TLCN**:
  * **Cảnh báo thiết kế**: Tuyệt đối không dùng prompt thô Yes/No đơn giản cho Trọng tài Gating Tầng 2, vì LLM sẽ ảo giác tự tin khi đối mặt với các ký ức cá nhân đuôi dài.
  * **Chỉ dẫn thiết kế Prompt Tầng 2 (LLM Fallback Arbitrator)**: Prompt của trọng tài Gating bắt buộc phải có **mốc thời gian thực (Time Anchor)** và **bộ ví dụ mẫu cân bằng (Few-shot Demonstrations)** để LLM phán đoán chính xác trường hợp nào cần gọi bộ nhớ dài hạn.

---

## NHÓM 4: BASELINE ĐỐI CHỨNG VÀ PHƯƠNG PHÁP CẮT THÍCH ỨNG THEO ĐIỂM

### 4.1. SmartSearch — Derehag, Calva, Ghiurau (Midbrain, arXiv:2603.15599, 2026)

* **Tên bài báo & Thông tin chung**: *"SmartSearch: How Ranking Beats Structure for Conversational Memory Retrieval"*, Jesper Derehag, Carlos Calva, Timmy Ghiurau (Midbrain, Preprint tháng 03/2026).
* **Vấn đề cốt lõi & Luận điểm phản biện**:
  * Các hệ thống bộ nhớ hội thoại hiện đại (như EverMemOS, Memora, Mem0) tiêu tốn chi phí tính toán khổng lồ vào việc dùng LLM để nén và cấu trúc hóa bộ nhớ ở thời điểm nạp (*ingestion time*), tạo ảo tưởng tiết kiệm token ở thời điểm truy vấn.
  * Phân tích Oracle chỉ ra hiện tượng **"Nút thắt cổ chai biên dịch" (*Compilation Bottleneck*)**: Recall thô ban đầu đạt tới **98.6%**, nhưng nếu không có khâu xếp hạng thông minh, **chỉ có 22.5% bằng chứng chuẩn sống sót** sau khi cắt gọt theo ngân sách token. Do đó, xếp hạng và cắt gọt post-retrieval quyết định hiệu năng hơn là cấu trúc bộ nhớ phức tạp.
* **Cơ chế kỹ thuật**:
  * Pipeline hoàn toàn không dùng LLM trong vòng lặp tìm kiếm: Phân tích truy vấn bằng SpaCy POS/NER $\rightarrow$ Khớp chuỗi con (grep) + Mở rộng thực thể đa chặng $\rightarrow$ Reranking song song trên CPU (~650 ms) bằng CrossEncoder (mxbai-rerank-large-v1) + ColBERT qua Reciprocal Rank Fusion (RRF).
  * **Cắt thích ứng theo điểm số (*Score-Adaptive Truncation / Score-Cutoff*)**:
    $$\tau = \alpha \cdot \max_{d} (\text{CE}(q, d)) \quad (\text{với } \alpha = 0.03, \text{ áp dụng sau Top-60})$$
    Loại bỏ toàn bộ các đoạn có điểm dưới $\tau$ trước khi áp dụng trần ngân sách. Câu hỏi dễ (1 đoạn khớp mạnh) nhận context ngắn; câu hỏi khó (điểm phẳng) giữ lại nhiều đoạn hơn.
* **Kết quả thực nghiệm**: Trên LoCoMo đạt **93.5%** (vượt EverMemOS 92.3% và Full-context 91.2%, tiết kiệm 8.5× token). Trên LongMemEval-S đạt **88.4%** (dẫn đầu toàn bộ các hệ thống đã công bố như Memora 87.4%, EverMemOS 83.0%, MemOS 77.8%, Mem0 66.4%, tiết kiệm 34× token).
* **Ý nghĩa đối với đề tài TLCN**:
  * **Baseline đối chứng tối thượng (*Strongest Baseline*)**: SmartSearch đại diện cho trường phái *"Luôn truy xuất kèm cắt theo điểm số (Always-Retrieve + Score-Cutoff)"*. 
  * Để bảo vệ tính thuyết phục của cơ chế **Retrieval Gating (quyết định SKIP/RETRIEVE trước khi truy xuất)**, chúng ta bắt buộc phải đặt phương pháp đề xuất vào thế đối đầu sòng phẳng với baseline kiểu SmartSearch nhằm đo lường xem Gating có thực sự tiết kiệm token và giảm độ trễ hơn việc luôn tìm kiếm rồi cắt tỉa hay không.

---

## NHÓM 5: CÁC BỘ BENCHMARK CHUẨN MỰC CHO ĐÁNH GIÁ BỘ NHỚ DÀI HẠN & GATING

### 5.1. LongMemEval — Wu et al. (UCLA & Tencent AI Lab, ICLR 2025 / arXiv:2410.10813)

* **Tên bài báo & Thông tin chung**: *"LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory"*, Di Wu, Hongwei Wang, Wenhao Yu, Yuwei Zhang, Kai-Wei Chang, Dong Yu (ICLR 2025, arXiv:2410.10813).
* **Đặc trưng dữ liệu**:
  * 500 câu hỏi được kiểm định thủ công, ẩn trong chuỗi hội thoại dài dựa trên ontology 164 thuộc tính người dùng.
  * Hai thiết lập chuẩn: **LongMemEval-S** (~115K tokens / câu hỏi, ~50 sessions) và **LongMemEval-M** (~1.5 triệu tokens / câu hỏi, 500 sessions).
* **5 Khả năng bộ nhớ cốt lõi (7 dạng câu hỏi)**:
  1. *Information Extraction (IE)*: Single-session-user, single-session-assistant, single-session-preference.
  2. *Multi-Session Reasoning (MR)*: Tổng hợp thông tin từ tối đa 6 sessions.
  3. *Knowledge Updates (KU)*: Nhận biết sự thay đổi trạng thái cá nhân theo thời gian.
  4. *Temporal Reasoning (TR)*: Suy luận mốc thời gian qua metadata và nội dung.
  5. *Abstention (ABS)*: Nhận biết câu hỏi có giả định sai (*false premise*) hoặc hỏi về thông tin chưa từng được đề cập, trả lời từ chối (*"I don't know"*) thay vì ảo giác.
* **Lưu ý đặc biệt cho Đánh giá Gating**:
  * Đánh giá bằng LLM-as-a-Judge (`gpt-4o-2024-08-06`), đạt độ tương đồng >97% với con người.
  * **Nhóm Abstention (ABS)**: Khi đánh giá truy xuất thông thường, tác giả bỏ 30 câu ABS vì không có vị trí bằng chứng chuẩn. Tuy nhiên, đối với đề tài TLCN, nhóm ABS chính là tập thử nghiệm tự nhiên tuyệt vời để kiểm tra xem **Gating Module có đưa ra quyết định SKIP chính xác hay không**, tránh việc nhồi thông tin rác vào prompt khiến LLM bị ảo giác.

### 5.2. LoCoMo — Maharana et al. (UNC Chapel Hill & Google DeepMind, ACL 2024 / arXiv:2402.17753)

* **Tên bài báo & Thông tin chung**: *"Evaluating Very Long-Term Conversational Memory of LLM Agents"*, Adyasha Maharana, Dong-Ho Lee, Nikolay Savinov, Serge Belongie, Mark Yatskar (ACL 2024, arXiv:2402.17753).
* **Đặc trưng dữ liệu**:
  * 10 cuộc hội thoại siêu dài (300+ turns, ~10,000 từ/tokens mỗi cuộc hội thoại).
  * Tổng cộng 1,980 câu hỏi kiểm định thủ công kèm nhãn vị trí chứng cứ chuẩn (*gold evidence spans*), chia thành 5 dạng: Single-hop, Multi-hop, Temporal, Open-domain, và Adversarial (440 câu hỏi bẫy).
* **Các tập con chuẩn hóa trong cộng đồng nghiên cứu (Lưu ý phương pháp luận)**:
  1. **Tập 1,540 câu (LoCoMo 1.5k)**: Lọc bỏ 440 câu Adversarial, chỉ giữ lại các câu hỏi factual có câu trả lời trong văn bản.
  2. **Tập 1,444 câu (Factual QA Subset tinh lọc)**: Tập chuẩn có đầy đủ gold chunks và gold answers, dùng để đo F1, BLEU-1, ROUGE-L và Recall@k.
* **Quy tắc trích dẫn & So sánh**: Nghiên cứu phải nêu rõ đang chạy trên tập 1,980 câu gốc, tập 1,540 câu hay tập 1,444 câu để đảm bảo tính khách quan và khả năng tái lập kết quả.

---

## BẢNG TỔNG HỢP VÀ ĐỐI CHIẾU 12 CÔNG TRÌNH

| # | Công trình | Loại hình / Năm | Trọng tâm chính | Cơ chế Điều phối / Gating | Cơ chế Củng cố / Quên | Điểm mạnh nổi bật | Hạn chế đối với TLCN |
|---|---|---|---|---|---|---|---|
| 1 | **CLS (O'Reilly et al.)** | Khoa học thần kinh (2011) | Lý thuyết bộ nhớ bổ trợ | Sóng Theta (4–8 Hz) điều phối Encoding vs Retrieval | Interleaved Replay trong giấc ngủ SWS qua Hippocampus | Đặt nền tảng lý thuyết thần kinh vững chắc | Chưa phải framework kỹ thuật cho LLM Agent |
| 2 | **HippoRAG (NeurIPS)** | Conference (2024) | Chỉ mục Hippocampus trên KG | Không có (Truy xuất ở mọi lượt) | Thêm nút/cạnh vào KG không cần retraining | Suy luận đa chặng (multi-hop) vượt trội (+12 pp) | Chi phí xây dựng đồ thị cao; truy xuất mặc định |
| 3 | **HEMA (Preprint)** | Preprint (2025) | Bộ nhớ kép cho hội thoại dài | Không có (Gọi Vector Store ngầm định) | Summary-of-Summaries (SoS) mỗi 100 turns + Age decay | Prompt budget <3.5K tokens; Factual Recall 87% | Tóm tắt tuần tự dễ trôi; không có Gating |
| 4 | **Human-Inspired (Microsoft)** | Preprint (2026) | Vòng đời bộ nhớ 3 tầng (6 cơ chế) | Không có (Truy xuất phân tầng theo TTL) | Sleep-phase batch consolidation; Dedup; Decay bán rã 29 ngày | Khung vòng đời hoàn chỉnh nhất; chứng minh dedup an toàn hơn tóm tắt gộp | Cấu trúc cài đặt rất phức tạp; Maturation cần thời gian dài |
| 5 | **CraniMem (Preprint)** | Preprint (2026) | Bộ nhớ kép có giới hạn (Bounded) | **RAS Filter (Gating ở Write-Path)** qua Cosine sim | Prioritized Replay dựa trên Utility Score & Tần suất | Chống tiêm nhiễu cực tốt ($\Delta_{\text{noise}} = 0.011$); bộ nhớ không phình | Gating ở khâu ghi, chưa có Gating ở khâu đọc |
| 6 | **ScrapMem (Preprint)** | Preprint (2026) | Bộ nhớ đa phương thức thiết bị biên | Q-matrix matching (nhân ma trận nhị phân) | Optical Forgetting (nén ảnh JPEG theo thời gian) | Cắt giảm 93% dung lượng đa phương thức; SOTA ATM-Bench | Phụ thuộc OCR/Vision-to-Text; chỉ cho thiết bị biên |
| 7 | **FluxMem (Preprint)** | Preprint (2026) | Bộ nhớ đa cấu trúc (Linear/Graph/Tree) | **BMM Gate (Beta Mixture Model)** với posterior $g(x) \ge 0.5$ | STIM chuyển MTEM qua LRU; LTSM cắt tỉa theo eligibility | Giải quyết bài toán ngưỡng giòn; SOTA trên LoCoMo & PersonaMem | Tập trung vào hợp nhất bộ nhớ đa cấu trúc |
| 8 | **FrugalGPT (Stanford)** | Paper (2023) | Tối ưu hóa chi phí API LLM | **LLM Cascade Router (Rẻ trước, Đắt sau)** qua Scoring Function | Cache phản hồi cục bộ; Prompt adaptation | Giảm tới 98% chi phí; tăng độ chính xác nhờ MPI | Bối cảnh là chọn model LLM, chưa áp cho memory retrieval |
| 9 | **RetrievalQA (ACL Findings)** | Conference (2024) | Đánh giá Adaptive RAG (Khi nào truy xuất) | **TA-ARE (Time-Aware + 4-shot ICL)** | Không áp dụng (tập trung vào khâu query) | Chỉ ra prompt thô Yes/No thất bại; tăng +14.9% accuracy truy xuất | Bối cảnh là tri thức thế giới, chưa áp cho bộ nhớ cá nhân |
| 10 | **SmartSearch (Preprint)** | Preprint (2026) | Truy xuất hội thoại không dùng LLM | **Score-Adaptive Truncation** ($\tau = \alpha \cdot \max \text{CE}$) | Không nén/không cấu trúc ở khâu ghi | Đánh bại các hệ thống LLM-structured trên LoCoMo & LME-S | Không có cơ chế lưu vết dài hạn theo thời gian |
| 11 | **LongMemEval (ICLR)** | Conference (2025) | Benchmark bộ nhớ dài hạn tương tác | Đánh giá 5 khả năng cốt lõi (có Abstention) | Phân rã theo Round, mở rộng Key/Query theo thời gian | Chuẩn hóa 3 giai đoạn & 4 control points; test set 500 câu | README ghi bỏ 30 câu Abstention khi tính retrieval recall |
| 12 | **LoCoMo (ACL)** | Conference (2024) | Benchmark hội thoại siêu dài | 1,980 câu hỏi (có 440 câu Adversarial) | Lưu trữ chuỗi hội thoại >300 turns | Benchmark kinh điển nhất; có nhãn gold evidence chunks | Cần thống nhất tập con (1,540 hay 1,444 câu) |

---

## TỔNG KẾT VÀ BÀI HỌC ÁP DỤNG TRỰC TIẾP CHO TIỂU LUẬN CHUYÊN NGÀNH

Từ việc nghiên cứu và đối chiếu 12 công trình trên, 5 bài học thiết kế mang tính nguyên tắc cho đề tài được đúc kết như sau:

1. **Khẳng định tính đúng đắn của việc Rút gọn Semantic Memory**:
   * Kết quả ablation từ **Microsoft (2026)** và **SmartSearch (2026)** chỉ ra rằng việc cố gắng dùng LLM để tóm tắt gộp cụm tích cực ở khâu nạp (*aggressive consolidation*) làm mất mát nghiêm trọng các chi tiết ngữ cảnh, khiến độ chính xác QA sụt giảm nặng nề.
   * Quyết định giữ Semantic Memory ở mức rút gọn (**Batch Summarization + Time Decay**) và tập trung nguồn lực vào **Retrieval Gating** là hoàn toàn đúng đắn cả về mặt khoa học lẫn tính khả thi của một học kỳ TLCN.
2. **Cơ sở cho Kiến trúc Gating 2 Tầng (Cascade)**:
   * **FrugalGPT (2023)** cung cấp nền tảng toán học và thực nghiệm cho nguyên lý *"Lọc rẻ trước, Leo thang đắt sau"*.
   * Tầng 1 sử dụng Cosine Similarity giữa câu hỏi và Episodic/Semantic memory (chi phí $\approx 0$ token). Tầng 2 chỉ kích hoạt LLM Fallback khi điểm số rơi vào vùng mơ hồ gần ngưỡng (*near-threshold*), đảm bảo tối ưu hóa đồng thời cả độ trễ và ngân sách API.
3. **Cảnh báo về Ngưỡng cố định & Thiết kế Prompt Tầng 2**:
   * **FluxMem (2026)** và **RetrievalQA (2024)** cảnh báo rằng các ngưỡng cố định rất giòn, còn prompt thô Yes/No khiến LLM bị tự tin thái quá ở tri thức đuôi dài.
   * Do đó:
     * Bộ tham số ngưỡng $(\tau_{\text{low}}, \tau_{\text{high}})$ của đề tài **bắt buộc phải được hiệu chuẩn thực nghiệm trên tập dev**, không chọn tùy tiện theo cảm tính.
     * Prompt của Trọng tài Tầng 2 phải học hỏi mô hình **TA-ARE (RetrievalQA)**: có **mốc thời gian thực (Time Anchor)** và **bộ ví dụ mẫu ít lượt cân bằng (Few-shot Demonstrations)** để kích hoạt khả năng nhận diện ranh giới tri thức của LLM.
4. **Xây dựng Hệ thống Baseline Đối chứng Công bằng**:
   * Cấu hình 3 baseline so sánh: *(a) Full-context*, *(b) RAG đơn tầng không gating (luôn truy xuất Top-$K$ kiểu HEMA)*, và *(c) Always-retrieve kèm cắt theo điểm số (Score-Cutoff kiểu SmartSearch)*.
   * Tiến hành ablation riêng cho Gating (có/không Gating; Tầng 1 thuần túy vs. Tầng 1 + Tầng 2) và đo lường độc lập chi phí token/độ trễ phát sinh.
5. **Phương pháp luận Đánh giá trên Benchmark**:
   * Thử nghiệm trên **LongMemEval** và **LoCoMo** (chọn tập con 1,444 / 1,540 câu được chuẩn hóa).
   * Khai thác triệt để nhóm câu hỏi **Abstention / Adversarial** để kiểm chứng khả năng ra quyết định SKIP chuẩn xác của Retrieval Gating Module, ngăn ngừa triệt để hiện tượng đưa nhiễu vào context gây ảo giác cho LLM.
