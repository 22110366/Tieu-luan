# TỔNG HỢP CÁC CÔNG TRÌNH NGHIÊN CỨU CỐT LÕI (PHIÊN BẢN V3)
## Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent

> **Phiên bản**: V3 (Cập nhật toàn diện ngày 28/09/2026)  
> **Phạm vi tổng hợp**: 20 công trình và tài liệu nghiên cứu toàn diện (2011 – 2026). Bao gồm: nền tảng sinh học thần kinh, các khảo sát chuẩn mực SOTA về bộ nhớ agent và định lượng độ bất định (UQ), các kiến trúc bộ nhớ kép SOTA, lý thuyết định tuyến Cascade và kiểm soát rủi ro hai ngưỡng, các hiện tượng lệch hiệu chuẩn điểm số (The Magnitude Mirage), phương pháp cắt thích ứng (Adaptive-k, Score-Cutoff), các baseline đối chứng và hướng dẫn benchmark chuẩn mực.  
> **Nguyên tắc học thuật**: Tuân thủ tuyệt đối [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md) và kết nối trực tiếp với bản thiết kế [KIEN_TRUC_V2_VA_CO_SO.md](file:///c:/ncTLCN/KIEN_TRUC_V2_VA_CO_SO.md). Mọi số liệu, tác giả, năm, công thức toán và kết quả thực nghiệm đều được trích xuất và xác thực trực tiếp từ các file tài liệu gốc trong kho nghiên cứu.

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
   - 2.7. Khảo sát Toàn diện về Bộ nhớ Agent — Pengfei Du (2026)
3. [NHÓM 3: CƠ SỞ CHO RETRIEVAL GATING & ĐỊNH TUYẾN CASCADE](#nhóm-3-cơ-sở-cho-retrieval-gating--định-tuyến-cascade)
   - 3.1. FrugalGPT — Chen, Zaharia, Zou (Stanford, 2023)
   - 3.2. Judge, Retrieve, or Abstain — Badshah, Emami, Sajjad (COLM 2026 / arXiv:2608.17994)
   - 3.3. BalanceRAG — Jia et al. (arXiv:2605.20084, 2026)
   - 3.4. RetrievalQA & TA-ARE — Zhang, Fang, Chen (Findings of ACL 2024)
   - 3.5. Beyond Self-Knowledge — Sah, Zhang, Lian (arXiv:2607.25600, 2026)
   - 3.6. Khảo sát Định lượng Độ bất định (UQ) & Routing — Moule Lin et al. (Trinity College Dublin, 2026)
   - 3.7. Self-RAG — Asai et al. (University of Washington & Allen AI, ICLR 2024)
   - 3.8. Adaptive-RAG — Jeong et al. (KAIST, NAACL 2024)
   - 3.9. FLARE — Jiang et al. (CMU & FAIR Meta, EMNLP 2023)
4. [NHÓM 4: CẢNH BÁO HIỆU CHUẨN ĐIỂM SỐ & KỸ THUẬT PHÂN BỐ TÍN HIỆU (ZERO-COST SIGNALS)](#nhóm-4-cảnh-báo-hiệu-chuẩn-điểm-số--kỹ-thuật-phân-bố-tín-hiệu-zero-cost-signals)
   - 4.1. The Magnitude Mirage — Holdcroft, Abdallah, Jatowt (arXiv:2609.15578, 2026)
   - 4.2. Adaptive-k — Taguchi, Maekawa, Bhutani (arXiv:2506.08479, 2025)
   - 4.3. Quy trình quét ngưỡng thực nghiệm trên tập Dev — Loghmani (Salesforce, 2026) & Ericsson R&D (2024/2025)
5. [NHÓM 5: BASELINE ĐỐI CHỨNG VÀ PHƯƠNG PHÁP CẮT THEO ĐIỂM](#nhóm-5-baseline-đối-chứng-và-phương-pháp-cắt-theo-điểm)
   - 5.1. SmartSearch — Derehag, Calva, Ghiurau (Midbrain, arXiv:2603.15599, 2026)
6. [NHÓM 6: BENCHMARK CHUẨN MỰC & LƯU Ý PHƯƠNG PHÁP LUẬN ĐÁNH GIÁ](#nhóm-6-benchmark-chuẩn-mực--lưu-ý-phương-pháp-luận-đánh-giá)
   - 6.1. LongMemEval — Wu et al. (UCLA & Tencent AI Lab, ICLR 2025)
   - 6.2. LoCoMo — Maharana et al. (UNC Chapel Hill & Google DeepMind, ACL 2024)
   - 6.3. EpiCache & Hiện tượng điểm ảo Adversarial — (arXiv:2509.17396)
7. [BẢNG TỔNG HỢP VÀ ĐỐI CHIẾU TOÀN DIỆN CÁC CÔNG TRÌNH](#bảng-tổng-hợp-và-đối-chiếu-toàn-diện-các-công-trình)
8. [ÁNH XẠ VÀO BẢN THIẾT KẾ KIẾN TRÚC V2 (KIEN_TRUC_V2_VA_CO_SO.MD)](#ánh-xạ-vào-bản-thiết-kế-kiến-trúc-v2-kien_truc_v2_va_co_somd)

---

## NHÓM 1: NỀN TẢNG SINH HỌC THẦN KINH

### 1.1. Complementary Learning Systems (CLS) — O'Reilly et al. (2011 / McClelland et al., 1995)

* **Tác giả & Công bố**: Randall C. O’Reilly, Rajan Bhattacharyya, Michael D. Howard, Nicholas Ketz (*Cognitive Science*, 2011 / 2014, rà soát mô hình gốc McClelland et al., 1995).
* **Vấn đề cốt lõi**: Nghịch lý giữa khả năng **ghi nhớ nhanh từng sự kiện riêng lẻ** (*memorization*) và **tổng quát hóa cấu trúc ngữ nghĩa** (*generalization*); hiện tượng **quên thảm họa (*catastrophic forgetting*)** khi mạng nơ-ron học tuần tự trên các biểu diễn phân bố trùng lặp.
* **Cơ chế thần kinh học**:
  1. **Hippocampus (Hải mã - Học nhanh)**: Biểu diễn thưa (*sparse representations*), thực hiện *Pattern Separation* tại Dentate Gyrus (DG) và *Pattern Completion* tại CA3/CA1. Ký ức được lưu trữ độc lập, triệt tiêu xung đột ghi.
  2. **Neocortex (Vỏ não mới - Học chậm)**: Biểu diễn phân bố trùng lặp (*overlapping distributed representations*), tích hợp cấu trúc thống kê tổng quát qua thời gian dài (*semantic gist*).
  3. **Hợp nhất qua phát lại (Interleaved Replay)**: Trong giấc ngủ sóng chậm (Slow-Wave Sleep), Hippocampus phát lại các xung sóng nhọn (*sharp-wave ripples*) sang Neocortex, giúp Neocortex học xen kẽ thông tin cũ và mới mà không phá hủy tri thức cũ.
  4. **Cơ chế điều phối pha (Theta Gating)**: Nhịp sóng Theta (4–8 Hz) đóng vai trò cổng chuyển đổi nhịp nhàng giữa chế độ Mã hóa (Encoding) và Truy xuất (Retrieval).
* **Ý nghĩa đối với đề tài TLCN**: Đây là **nền tảng lý thuyết sinh học thần kinh kinh điển**, chứng minh rằng Agent AI bắt buộc phải phân tách thành hai tầng bộ nhớ: **Episodic Store** (học nhanh, bảo toàn nguyên bản) và **Semantic Store** (học chậm, củng cố định kỳ).

---

## NHÓM 2: CÁC KIẾN TRÚC BỘ NHỚ KÉP VÀ DÀI HẠN CHO AI AGENT (2024–2026)

### 2.1. HippoRAG — Jiménez Gutiérrez et al. (NeurIPS 2024)
* **Trọng tâm**: Chỉ mục đồ thị tri thức OpenIE đóng vai trò *Hippocampal Index*, kho văn bản thô đóng vai trò *Neocortex*.
* **Cơ chế**: Khi nhận truy vấn, ánh xạ thực thể thành seed nodes và chạy thuật toán **Personalized PageRank (PPR)** lan truyền kích hoạt trên đồ thị, giải quyết xuất sắc bài toán suy luận đa chặng (*multi-hop* tăng +12 pp).
* **Hạn chế**: Truy xuất mặc định ở mọi bước, không có cơ chế Gating; chi phí trích xuất OpenIE đồ thị lớn.

### 2.2. HEMA — Kwangseob Ahn (2025)
* **Trọng tâm**: Phân tách **Compact Memory** (tóm tắt toàn cục 1 câu, áp dụng *Summary-of-Summaries - SoS* mỗi 100 lượt để chống trôi) và **Vector Memory** (lưu verbatim chunks, tìm kiếm FAISS).
* **Cơ chế quên**: *Semantic Forgetting* cắt tỉa định kỳ 100 lượt dựa trên độ tươi và tần suất truy xuất, giảm 34% độ trễ với độ sụt giảm recall < 2 pp. Duy trì prompt budget < 3,500 tokens.
* **Hạn chế**: Không có Retrieval Gating — Vector Memory bị kích hoạt ngầm định ở mọi lượt hội thoại.

### 2.3. Human-Inspired Memory Architecture — Kerestecioglu et al. (Microsoft, 2026)
* **Trọng tâm**: Khung 3 tầng (*Hot Cache* $\rightarrow$ *Warm Episodic* $\rightarrow$ *Long-term Semantic KG*) mô phỏng 6 cơ chế sinh học: Sleep-phase batch consolidation, Adaptive forgetting (bán rã ~29 ngày), Engram maturation, Reconsolidation, KG, Hybrid retrieval.
* **Bằng chứng thực nghiệm cốt tử cho TLCN**: Ablation của paper chỉ ra rằng **hợp nhất bằng cách tóm tắt/gộp cụm tích cực (aggressive summarization consolidation) phá hủy chi tiết cần cho QA (accuracy giảm từ ~77% xuống ~48%)**, trong khi **khử trùng lặp có kiểm soát (dedup-based consolidation) thì an toàn**.
* **Ý nghĩa**: Biện minh cho quyết định **rút gọn Semantic Memory** của đề tài (chỉ batch summarization + time decay; hoãn hợp nhất/khử trùng lặp phức tạp cho KLTN/paper).

### 2.4. CraniMem — Mody et al. (2026)
* **Trọng tâm**: Bộ nhớ kép có giới hạn (*Bounded Episodic Buffer* + *Structured Knowledge Graph*).
* **Cơ chế**: Dùng bộ lọc **RAS Filter** tính Cosine similarity giữa đầu vào $u_t$ và mục tiêu $g_t$ để lọc rác ở **chiều ghi (*write-path*)**; Utility Tagger chấm điểm ($I, S, E$); Prioritized Replay chuyển thông tin lên KG.
* **Kết quả**: Độ sụt giảm do nhiễu $\Delta_{\text{noise}}$ chỉ 0.011 (so với Vanilla RAG 0.027 và Mem0 0.036).
* **Ý nghĩa**: Gợi ý ý tưởng cho biến thể V2 của đề tài: dùng prompt phân loại nhanh (*Cortex Gate*) ở vùng điểm thấp.

### 2.5. ScrapMem — Ren et al. (2026)
* **Trọng tâm**: Bộ nhớ đa phương thức (text, image, video) trên thiết bị biên. Dùng Scrapbook Pages + Episodic Memory Graph (EM-Graph) và ma trận sự cố nhị phân **Q-matrix** ($Q \in \{0, 1\}^{|P| \times |V|}$) giúp truy xuất đường dẫn sự kiện cực nhanh.
* **Cơ chế**: *Optical Forgetting* nén giảm độ phân giải ảnh JPEG theo thời gian, cắt giảm 93% dung lượng mà vẫn giữ >90% hiệu năng SOTA.

### 2.6. FluxMem — Lu et al. (arXiv:2602.14038, 2026)
* **Trọng tâm**: Giải quyết hai khoảng trống: giả định một cấu trúc bộ nhớ duy nhất (*Single-structure assumption*) và việc thiếu bộ chọn cấu trúc thích ứng theo ngữ cảnh.
* **Cơ chế**:
  * Phân tầng 3 cấp: STIM (giới hạn nghiêm ngặt 4 pages theo Cowan, eviction theo LRU) $\rightarrow$ MTEM (hỗ trợ 3 cấu trúc: Linear, Graph, Hierarchical với bộ chọn MLP 2 lớp nhận 12 đặc trưng hiển ngôn) $\rightarrow$ LTSM (cắt tỉa theo eligibility).
  * **Cổng xác suất BMM Gate (*Beta Mixture Model*)**: Thay thế ngưỡng Cosine cố định giòn bằng phân bố Beta 2 thành phần (low vs. high compatibility) ước lượng qua EM:
    $$g(x) = P(z = \text{high} \mid x) \ge \tau_{\text{BMM}} = 0.5$$
    Kết hợp cơ chế an toàn **minimum-keep fallback** ($m_{\text{min}} = 1$) để ngăn lọc quá tay.
* **Kết quả**: SOTA trên PersonaMem (72.43%) và LoCoMo (F1 51.16%).
### 2.7. Khảo sát Toàn diện về Bộ nhớ Agent — Pengfei Du (2026)
* **Tác giả & Công bố**: Pengfei Du (Hong Kong Research Institute of Technology, 2026) — *Memory for Autonomous LLM Agents: Mechanisms, Evaluation, and Emerging Frontiers*.
* **Trọng tâm**: Khảo sát có hệ thống và định hình khung lý thuyết cho toàn bộ các cơ chế thiết kế, hiện thực và đánh giá bộ nhớ của AI Agent tự chủ từ năm 2022 đến đầu 2026.
* **Chu trình vòng lặp cốt lõi (The Write–Manage–Read Loop)**:
  * Khảo sát chuẩn hóa bộ nhớ của Agent thành một chu trình 3 pha tương tác chặt chẽ với môi trường:
    1. **Write (Ghi)**: Thu nhận vết tương tác, chuyển đổi trạng thái quan sát thành biểu diễn ký ức (ngắn hạn/dài hạn).
    2. **Manage (Quản trị)**: Nén, tổ chức lại cấu trúc, củng cố (*consolidation*), và quên có chọn lọc (*selective forgetting*) theo mô hình đường cong quên Ebbinghaus để ngăn chặn bùng nổ dữ liệu.
    3. **Read (Đọc / Truy xuất)**: Quyết định khi nào và làm thế nào để gọi lại các ký ức liên quan đưa vào bối cảnh làm việc (*working memory*) của LLM.
* **Cảnh báo học thuật về sự sụp đổ của RAG cổ điển trong Agent AI**:
  * Các hệ thống RAG thụ động áp dụng chính sách luôn truy xuất ở mọi lượt (*always-retrieve on every turn*) gặp thất bại nặng nề trong môi trường agent tương tác dài hạn:
    * **Ô nhiễm ngữ cảnh (*Context Pollution*)**: Nhồi nhét các đoạn ký ức tương đồng bề mặt nhưng sai lệch bối cảnh nhiệm vụ, dẫn đến ảo giác và suy giảm khả năng bám sát chỉ dẫn (*instruction drift*).
    * **Phình to chi phí và độ trễ (*Prompt Bloat & Latency*)**: Tích lũy token không cần thiết, làm gia tăng chi phí API và kéo dài thời gian phản hồi.
    * **Thước đo cổ điển không còn phù hợp (*Classical retrieval metrics fall short*)**: Các độ đo thông tin truyền thống (Recall@K, Hit@K) không đại diện cho năng lực agent (*agentic competence*). Một hệ thống có Recall@K cao vẫn có thể khiến Agent thất bại nếu đưa vào ngữ cảnh gây nhiễu phán đoán.
* **Phân loại chính sách điều khiển truy xuất (*Control Policy Taxonomy*)**:
  * Khảo sát phân loại cơ chế quyết định truy xuất thành 4 cấp độ: *Static/Always-Retrieve* (thụ động) $\rightarrow$ *Heuristic/Rule-based* (dựa trên quy tắc/ngưỡng) $\rightarrow$ *LLM-driven (Tool calling)* $\rightarrow$ *Policy-learned (RL end-to-end)*.
* **Ý nghĩa đối với đề tài TLCN**:
  * Cung cấp **khung định vị lý thuyết vĩ mô** vững chắc: Đề tài TLCN tập trung giải quyết chính xác nút thắt lớn nhất ở pha **Read** bằng một cơ chế **Retrieval Gating chủ động**.
  * Chứng minh hướng tiếp cận kết hợp Cascade (Heuristic Tầng 1 $\rightarrow$ LLM Tầng 2) là giải pháp tối ưu và thực tiễn nhất, khắc phục triệt để nhược điểm của RAG thụ động mà không đòi hỏi chi phí huấn luyện RL đắt đỏ.

---

## NHÓM 3: CƠ SỞ CHO RETRIEVAL GATING & ĐỊNH TUYẾN CASCADE

### 3.1. FrugalGPT — Chen, Zaharia, Zou (Stanford, 2023)
* **Tác giả & Năm**: Lingjiao Chen, Matei Zaharia, James Zou (Đại học Stanford, 2023).
* **Vấn đề**: Chi phí API suy luận quá đắt đỏ và giá thành giữa các LLM chênh lệch tới 100 lần.
* **Cơ chế kỹ thuật cốt lõi**:
  * **LLM Cascade**: Gửi câu hỏi qua chuỗi mô hình từ rẻ đến đắt $L = [L_1, L_2, \dots, L_m]$.
  * **Hàm chấm điểm độ tin cậy $g(q, a)$** dùng mô hình hồi quy nhẹ (DistilBERT). Nếu $g(q, f_{L_i}(q)) \ge \tau_i$, chấp nhận câu trả lời; nếu dưới ngưỡng, leo thang sang mô hình đắt hơn tiếp theo.
  * Tối ưu hóa chuỗi mô hình và vector ngưỡng $\tau$ qua bài toán quy hoạch nguyên có ràng buộc ngân sách.
* **Kết quả**: Cắt giảm 98.3% chi phí trên HEADLINES mà vẫn đạt độ chính xác tương đương GPT-4; hoặc tăng 1.5% độ chính xác với 1/5 chi phí.
* **Ý nghĩa đối với TLCN**: **Nền tảng lý thuyết trực tiếp cho nguyên lý Cascade trong Gating**: Tầng 1 lọc nhanh bằng Cosine ($\approx 0$ token) $\rightarrow$ Vùng mơ hồ (*near-threshold*) mới leo thang gọi Tầng 2 LLM Fallback Arbitrator, tối ưu hóa ngân sách token và độ trễ.

### 3.2. Judge, Retrieve, or Abstain — Badshah, Emami, Sajjad (COLM 2026 / arXiv:2608.17994)
* **Tác giả & Năm**: Sher Badshah (Dalhousie/NYU Abu Dhabi), Ali Emami (Emory), Hassan Sajjad (Dalhousie/NYU Abu Dhabi) — Công bố năm 2026 (COLM 2026).
* **Vấn đề**: LLM-as-a-judge trong đánh giá khách quan (*reference-free*) bị giới hạn bởi tri thức tham số và ảo giác tự tin (*confident hallucination*). Các ngưỡng heuristic không có bảo đảm toán học về tỷ lệ lỗi.
* **Cơ chế kỹ thuật**:
  * **Kiến trúc Routing 2 chế độ**:
    * Mode 1 (Parametric Mode): LLM đánh giá bằng tri thức nội tại với độ không chắc chắn $U_1$ (Predictive Entropy).
    * Mode 2 (Retrieval-Augmented Mode): Nếu $U_1 > \hat{t}_1$, kích hoạt web search lấy bằng chứng ($k=3$), đánh giá lại với độ không chắc chắn $U_2$.
    * Abstain (Từ chối): Nếu $U_2 > \hat{t}_2$, hệ thống từ chối và chuyển giao cho con người.
  * **Hiệu chuẩn đồng thời hai ngưỡng (Joint Calibration)**: Sử dụng khoảng tin cậy Clopper–Pearson trên tập calibration $D_{cal}$ có nhãn:
    $$\hat{R}^{1-\delta}_{\text{upper}}(t_1, t_2) = \text{BetaInv}(1-\delta; \hat{w}_{cal} + 1, \hat{m}_{cal} - \hat{w}_{cal}) \le \alpha$$
  * **Bảo đảm hữu hạn mẫu (Finite-Sample FDR Guarantee - Lemma 1)**: Chứng minh rằng các chỉ báo lỗi trên tập chọn lọc vẫn tuân theo phân bổ Bernoulli, bảo đảm tỷ lệ phán quyết sai (FDR) luôn bị chặn dưới mức rủi ro $\alpha$ (với độ tin cậy $1-\delta$).
* **Kết quả**: FDR thực nghiệm được kiểm soát $\le \alpha$ trên toàn bộ 32/32 cấu hình; Mode 2 giúp tăng coverage từ 7% lên 82% trên NQ-Open; ~45% câu hỏi được giải quyết ngay ở Mode 1 không tốn chi phí search.
* **Ý nghĩa đối với TLCN**: **Cơ sở toán học vững chắc nhất cho việc hiệu chuẩn đồng thời hai ngưỡng** trong cơ chế Gating; chứng minh tính khả thi của việc phân tách Mode 1 (không truy xuất) $\rightarrow$ Mode 2 (truy xuất) $\rightarrow$ Abstain (từ chối).

### 3.3. BalanceRAG — (arXiv:2605.20084, 2026)
* **Trọng tâm**: Cân bằng thích ứng giữa tri thức tham số nội tại và tri thức phi tham số bên ngoài.
* **Cơ chế**: Áp dụng cấu trúc 2 ngưỡng: nếu độ bất định nội tại thấp $\rightarrow$ trả lời trực tiếp; nếu vượt ngưỡng $t_1 \rightarrow$ kích hoạt RAG dự phòng; nếu cả hai không đạt ngưỡng tin cậy $t_2 \rightarrow$ từ chối.
* **Ý nghĩa**: Cung cấp thêm tiền lệ học thuật cho cấu trúc 2 ngưỡng hiệu chuẩn chung để quyết định khi nào cần bổ sung tri thức bộ nhớ.

### 3.4. RetrievalQA & TA-ARE — Zhang, Fang, Chen (Findings of ACL 2024)
* **Trọng tâm**: Đánh giá khả năng Adaptive RAG (khi nào cần truy xuất).
* **Phát hiện quan trọng**:
  * Hiệu chuẩn ngưỡng token (như Self-RAG) rất nhạy cảm ($t=0.25$ truy xuất 100%, $t=0.75$ truy xuất 0%).
  * **Prompt thô (Vanilla Prompting) hoàn toàn thất bại**: Hỏi LLM *"Có cần truy xuất không? [Yes]/[No]"* dẫn đến việc LLM bị **tự tin thái quá (*overconfident*)** ở tri thức đuôi dài (*long-tail knowledge*), dẫn đến chọn nhầm "No" và gây ảo giác (GPT-3.5 chỉ đạt 49.3% accuracy truy xuất).
* **Giải pháp TA-ARE**: Bổ sung mốc thời gian thực `Today is {current_date()}` + 4-shot ICL cân bằng (2 ví dụ [Yes] và 2 ví dụ [No]) giúp tăng độ chính xác truy xuất từ 49.3% lên 86.3%.
* **Ý nghĩa đối với TLCN**: **Chỉ dẫn thiết kế Prompt Trọng tài Tầng 2**: Bắt buộc phải có **Time Anchor** và **Few-shot Demonstrations cân bằng**, tuyệt đối không dùng prompt Yes/No thô.

### 3.5. Beyond Self-Knowledge — Sah, Zhang, Lian (arXiv:2607.25600, 2026)
* **Tác giả & Năm**: Chandan Kumar Sah, Li Zhang, Xiaoli Lian (Đại học Beihang, 2026).
* **Vấn đề**: Đánh giá khả năng dùng độ tự tin ngôn ngữ (*verbalized confidence*) từ LLM black-box để định tuyến truy xuất (*BeyondUncertainty*).
* **Quy trình đóng băng ngưỡng trên Dev (Freezing on Dev Set)**:
  * Ngưỡng độ tự tin $\tau_m$ được tối ưu trên tập validation (dev set) theo metric F1, sau đó **đóng băng cố định (frozen)** trước khi chạy trên tập test. Tuyệt đối không chỉnh sửa tham số sau khi chạy test.
  * Chỉ ra rằng ngưỡng phụ thuộc vào từng mô hình: cùng $\tau_m = 1.0$, OpenAI truy xuất 98.5% nhưng Gemini chỉ truy xuất 62.8%.
* **Cảnh báo về chi phí Token của Probe**: Lượt gọi probe ban đầu làm **tổng token tiêu thụ tăng thêm +28.2%**, làm triệt tiêu hiệu quả tiết kiệm token nếu không thiết kế cẩn thận.
### 3.6. Khảo sát Định lượng Độ bất định (UQ) & Routing — Moule Lin et al. (Trinity College Dublin, 2026)
* **Tác giả & Công bố**: Moule Lin (Trinity College Dublin), Qizhen Lan (UTHealth Houston), Shuhao Guan, Weipeng Jing, Jiexin Fan, David Gregg, Goetz Botterweck (2026) — *Uncertainty Quantification for LLM Agents: A Taxonomy, an Evaluation Protocol, and an Empirical Study* (Chuyên khảo 119 trang).
* **Trọng tâm**: Hệ thống hóa toàn diện lý thuyết và thực nghiệm về Định lượng độ bất định (Uncertainty Quantification - UQ), cơ chế kiểm soát rủi ro, và định tuyến hành động (routing/gating) trong các hệ thống LLM Agent tương tác dài hạn.
* **Cơ chế Định tuyến & Kiểm soát Rủi ro (Mục 7.2.3: Escalation, Memory, and Infrastructure)**:
  * Khảo sát phân tích sâu các cơ chế định tuyến truy xuất dựa trên độ bất định:
    * **Kiến trúc hai nhánh kết hợp hai ngưỡng hiệu chuẩn đồng thời (*Jointly Calibrated Cascades*)**: Trả lời trực tiếp bằng ngữ cảnh gần khi ước lượng rủi ro nội tại $\hat{r}_{\text{LM}}(q)$ thấp; leo thang sang nhánh truy xuất bộ nhớ (*retrieval branch*) khi độ bất định vượt ngưỡng thứ nhất; và từ chối trả lời (*abstain*) hoặc chuyển giao trọng tài khi cả hai nhánh đều không vượt qua ngưỡng tin cậy thứ hai (Jia et al., 2026; Badshah et al., 2026).
    * Khảo sát nhấn mạnh: Hai ngưỡng này **bắt buộc phải hiệu chuẩn đồng thời** vì phân bố dữ liệu đi vào nhánh truy xuất đã bị biến dạng (chỉ bao gồm các ca khó mà nhánh trực tiếp bỏ qua).
    * Kết nối cơ chế này trực tiếp với nguyên lý chuỗi mô hình phân tầng chi phí (*cost-aware cascades*) khởi xướng bởi FrugalGPT (Chen et al., 2023).
* **Định đề về mối quan hệ giữa Định tuyến (Routing) và Bộ nhớ (Memory)**:
  * Khảo sát đưa ra nhận định mang tính nguyên lý:
    $$\text{"Routing determines how a query is processed; memory determines which evidence is available at that point, and it introduces uncertainty of its own."}$$
  * Bộ nhớ dài hạn của agent không phải là nguồn sự thật tuyệt đối (*ground truth*), mà bản thân nó cũng mang theo độ bất định riêng (ký ức mâu thuẫn thời gian, nhiễu trích xuất, vết hồi ức lỗi thời). Một cơ chế Gating thông minh không chỉ quyết định *khi nào cần truy xuất*, mà còn phải bảo vệ agent trước độ bất định do chính các mảnh ký ức kém tin cậy gây ra.
* **Ý nghĩa đối với đề tài TLCN**:
  * Là **nguồn khảo sát học thuật bách khoa uy tín nhất** biện minh cho sự kết hợp giữa kiến trúc Cascade phân tầng chi phí (FrugalGPT) và cấu trúc hai ngưỡng kiểm soát rủi ro (Judge, Retrieve, or Abstain; BalanceRAG).
  * Khẳng định việc tích hợp **Retrieval Gating** là đòi hỏi cốt lõi để triệt tiêu việc lan truyền độ bất định (*uncertainty propagation*) từ bộ nhớ vào tiến trình suy luận của LLM Agent.

---

### 3.7. Self-RAG — Asai et al. (University of Washington & Allen AI, ICLR 2024)
* **Tác giả & Công bố**: Akari Asai, Zeqiu Wu, Yizhong Wang, Avirup Sil, Hannaneh Hajishirzi (ICLR 2024 / arXiv:2310.11511).
* **Trọng tâm**: Giới thiệu khung làm việc *Self-Reflective Retrieval-Augmented Generation (Self-RAG)* huấn luyện mô hình ngôn ngữ tự quyết định truy xuất thích ứng theo nhu cầu và tự phê phán chất lượng đoạn trích thông qua các token phản tư (*reflection tokens*).
* **Cơ chế**:
  * Bổ sung 4 loại reflection tokens vào từ vựng: [Retrieve] ({yes, no, continue}), [IsREL] ({relevant, irrelevant}), [IsSUP] ({fully supported, partially supported, no support}), và [IsUSE] ({5, 4, 3, 2, 1}).
  * Trong quá trình suy luận, mô hình tự dự đoán token [Retrieve]. Nếu là yes, hệ thống truy xuất tài liệu, sinh các đoạn văn song song và dùng các token phê bình để xếp hạng lựa chọn đoạn văn tốt nhất.
* **Hạn chế & Khác biệt với TLCN**:
  * Đòi hỏi **huấn luyện lại/tinh chỉnh mô hình (supervised fine-tuning)** trên tập dữ liệu tổng hợp lớn tạo bởi Critic model; không thể áp dụng trực tiếp cho các mô hình thương mại đóng qua API (Gemini, GPT-4).
  * Tập trung vào bài toán hỏi đáp văn bản đơn lẻ, không giải quyết bài toán bộ nhớ dài hạn đa phiên của AI Agent.

### 3.8. Adaptive-RAG — Jeong et al. (KAIST, NAACL 2024)
* **Tác giả & Công bố**: Soyeong Jeong, Jinheon Baek, Sukmin Cho, Sung Ju Hwang, Jong C. Park (KAIST, NAACL 2024 / arXiv:2403.14403).
* **Trọng tâm**: Đề xuất phương pháp tự động điều phối chiến lược truy xuất dựa trên độ phức tạp của câu hỏi (*Question Complexity*).
* **Cơ chế**:
  * Phân loại câu hỏi thành 3 mức độ phức tạp: Đơn giản (Simple - không cần truy xuất), Trung bình (Moderate - truy xuất đơn bước), và Phức tạp (Complex - truy xuất đa bước).
  * Sử dụng một bộ phân loại nơ-ron chuyên biệt (huấn luyện trên T5-large hoặc RoBERTa-large) từ dữ liệu gán nhãn độ phức tạp để định tuyến truy vấn đến chiến lược phù hợp.
* **Hạn chế & Khác biệt với TLCN**:
  * Đòi hỏi **thu thập dữ liệu và huấn luyện thêm một mạng phân loại bên ngoài (classifier)**; hoàn toàn bỏ qua phân bố điểm tương đồng trong không gian vector (không có cơ chế Zero-Cost Dual Probe $ và $\Delta s$).
  * Thiết kế cho Open-domain QA trên tài liệu tĩnh (Wikipedia), không xử lý cấu trúc bộ nhớ kép (Episodic + Semantic) trong tương tác tác tử.

### 3.9. FLARE — Jiang et al. (CMU & FAIR Meta, EMNLP 2023)
* **Tác giả & Công bố**: Zhengbao Jiang, Frank F. Xu, Luyu Gao, Zhiqing Sun, Qian Liu, Jane Dwivedi-Yu, Yiming Yang, Jamie Callan, Graham Neubig (EMNLP 2023 / arXiv:2305.06983).
* **Trọng tâm**: Giới thiệu phương pháp truy xuất chủ động dự đoán tương lai (*Forward-Looking Active REtrieval - FLARE*) trong quá trình sinh văn bản dài.
* **Cơ chế**:
  * Trong khi sinh văn bản, mô hình tạo ra câu dự kiến tiếp theo. Nếu câu này chứa các token có xác suất thấp ((w_t) < \theta$), hệ thống coi đó là tín hiệu bất định, sử dụng câu dự kiến (hoặc các token có độ tin cậy thấp bị che) làm truy vấn tìm kiếm tài liệu bên ngoài, sau đó sinh lại câu đó với ngữ cảnh được bổ sung.
* **Hạn chế & Khác biệt với TLCN**:
  * Can thiệp ở cấp độ **giải mã token (token-level decoding)**, đòi hỏi quyền truy cập sâu vào phân bố xác suất token (logprobs), vốn không khả thi với nhiều API LLM thương mại hộp đen.
  * Việc liên tục sinh thử, kiểm tra token, truy xuất và sinh lại gây ra **độ trễ tích lũy cực lớn (latency overhead)**, không phù hợp cho AI Agent cần phản hồi nhanh theo từng lượt hội thoại.

---

## NHÓM 4: CẢNH BÁO HIỆU CHUẨN ĐIỂM SỐ & KỸ THUẬT PHÂN BỐ TÍN HIỆU (ZERO-COST SIGNALS)

### 4.1. The Magnitude Mirage — Holdcroft, Abdallah, Jatowt (arXiv:2609.15578, 2026)
* **Tác giả & Năm**: Jamie Holdcroft (UNSW Sydney), Abdelrahman Abdallah, Adam Jatowt (Univ. of Innsbruck) — Công bố tháng 09/2026.
* **Phát hiện chấn động — Hiện tượng "Magnitude Mirage"**:
  * Các hệ thống RAG thực tế thường dùng ngưỡng điểm tuyệt đối $s_1$ / $\max\_sim$ để quyết định truy xuất/từ chối.
  * Tác giả chứng minh trên 11 kiến trúc retriever và 28 tập dữ liệu rằng: **Điểm tuyệt đối $\max\_sim$ bị sụp đổ hoàn toàn về mức phân loại ngẫu nhiên khi tác vụ đòi hỏi suy luận logic (BRIGHT) hoặc suy luận thời gian (TEMPO)**.
  * Nguyên nhân: Dense retriever được tối ưu bằng contrastive loss để đo độ gần gũi chủ đề (semantic proximity), nên sẵn sàng gán điểm rất cao ($s_1 \ge 0.85$) cho các đoạn văn bản khớp từ vựng nhưng vi phạm hoàn toàn ràng buộc logic/thời gian. Trên BRIGHT, AUROC của $\max\_sim$ chỉ đạt **0.52–0.58**; riêng mô hình Qwen2 đạt **0.429** (điểm số bị tỷ lệ nghịch với độ đúng).
* **Giải pháp thay thế miễn phí (Zero-Cost Distributional Signals)**:
  * Thay vì dùng độ lớn tuyệt đối $\max\_sim$, sử dụng **Score Gap ($s_1 - s_k$)** hoặc **LSMV (Linearized Score Magnitude & Variance)**.
  * Khoảng cách sụt giảm giữa điểm cao nhất và điểm thứ $k$ phản ánh khả năng tách biệt chứng cứ ra khỏi nhiễu. Score Gap giúp khôi phục AUROC thêm **+0.05 đến +0.16** mà **hoàn toàn không tốn thêm chi phí tính toán hay gọi LLM**.
* **Ý nghĩa trực tiếp cho Bước B1/B2 trong Kiến trúc V2**:
  * Không nên chỉ tin cậy vào một giá trị vô hướng $\max\_sim$ đơn thuần. Ở Tầng 1, có thể kết hợp bổ sung tín hiệu **Score Gap ($s_1 - s_k$)** làm điều kiện phụ trợ để phát hiện các trường hợp "ảo ảnh cường độ điểm số".

### 4.2. Adaptive-k — Taguchi, Maekawa, Bhutani (arXiv:2506.08479, 2025)
* **Tác giả & Năm**: Chihiro Taguchi (Notre Dame), Seiji Maekawa, Nikita Bhutani (Megagon Labs) — Công bố năm 2025.
* **Phương pháp**: Thuật toán xác định $k$ thích ứng trong một lượt duyệt duy nhất (*single-pass, non-iterative*), không cần tuning và không gọi LLM:
  1. Trích xuất danh sách điểm Cosine giữa query và các ứng viên, sắp xếp giảm dần: $s_0, s_1, \dots, s_{n-1}$.
  2. Tính hiệu rời rạc bậc 1 (first discrete difference): $g[i] = s[i] - s[i+1]$.
  3. Chọn $k$ tại vị trí sụt giảm điểm lớn nhất (*steepest drop*): $k = \arg\max(g)$.
* **Kết quả**: Cắt giảm token từ **10× đến 100×** mà vẫn giữ 70% context recall và đạt độ chính xác tương đương hoặc cao hơn baseline full-context.
* **Ý nghĩa đối với Bước B4 (Cắt theo điểm)**: Cung cấp giải pháp kỹ thuật cụ thể để tự động xác định số lượng chunk cần lấy ra khi kích hoạt RETRIEVE thay vì cố định một con số $k$ cứng nhắc.

### 4.3. Quy trình quét ngưỡng thực nghiệm trên tập Dev — Loghmani (Salesforce, 2026) & Ericsson R&D (2024/2025)
* **Ericsson R&D — Roychowdhury et al. (arXiv:2406.12336v3, 2024/2025)**:
  * *Tác phẩm*: *Investigating Distributions of Telecom Adapted Sentence Embeddings for Document Retrieval*.
  * *Phát hiện cốt lõi*: Chứng minh **không tồn tại một ngưỡng Cosine vạn năng cho mọi mô hình embedding**; hình dạng phân bố điểm số và độ dịch chuyển khoảng cách thay đổi hoàn toàn tùy thuộc vào kiến trúc (MiniLM $d=384$ vs. text-embedding-3 $d=1536$ vs. bge-large $d=1024$).
  * *Phương pháp*: Đề xuất phân tích Bootstrapping đo khoảng chồng lấp giữa phân bố đúng (Correct Order of Evidence - COE) và phân bố ngẫu nhiên (Random Order of Evidence - ROE) để xác định ngưỡng tách biệt tối ưu.
* **Salesforce & Syracuse University — Nick M. Loghmani (2026)**:
  * *Tác phẩm*: *Semantic Entanglement in Vector-Based Retrieval: A Formal Framework and Context-Conditioned Disentanglement Pipeline for Agentic RAG Systems*.
  * *Quy trình hiệu chuẩn ngưỡng chuẩn mực (Mục 3.5: Threshold Calibration)*:
    1. Trích xuất phân bố điểm tương đồng trên tập dữ liệu đại diện (calibration/dev set).
    2. Quét ngưỡng $\theta$ dọc theo dải giá trị $[0.50, 0.90]$ với bước nhảy đều $0.02$.
    3. Tại mỗi bước quét, đo lường chính xác các chỉ số Precision, Recall và $F_1(\theta)$.
    4. Xác định giá trị ngưỡng tối ưu: $\theta^* = \arg\max_{\theta} F_1(\theta)$.
    5. Đóng băng $\theta^*$ và kiểm chứng độc lập trên tập test riêng biệt.
* **Ý nghĩa đối với Bước B2 trong Kiến trúc V2**: Khẳng định giá trị cặp ngưỡng $(\tau_{\text{low}}, \tau_{\text{high}})$ trong đề tài **bắt buộc phải được xác định qua quy trình quét $\arg\max F_1$ trên dev set**, loại bỏ triệt để việc gán cứng các con số cảm tính (0.45 và 0.75 tạm thời) và bảo đảm tính hợp thức khoa học cao nhất trước Hội đồng bảo vệ.

---

## NHÓM 5: BASELINE ĐỐI CHỨNG VÀ PHƯƠNG PHÁP CẮT THEO ĐIỂM

### 5.1. SmartSearch — Derehag, Calva, Ghiurau (Midbrain, arXiv:2603.15599, 2026)
* **Trọng tâm**: Chứng minh việc cấu trúc hóa bộ nhớ phức tạp ở thời điểm nạp (*ingestion*) là không cần thiết. Yếu tố quyết định là khâu xếp hạng (*reranking*) và cắt gọt thích ứng (*adaptive truncation*).
* **Cơ chế**: Grep chuỗi con + Mở rộng thực thể đa chặng $\rightarrow$ Reranking song song CPU bằng CrossEncoder + ColBERT $\rightarrow$ **Score-Adaptive Truncation**:
  $$\tau = \alpha \cdot \max_{d}(\text{CE}(q, d)) \quad (\alpha = 0.03, \text{ áp dụng sau Top-60})$$
* **Kết quả**: Vượt qua toàn bộ các hệ thống có cấu trúc (EverMemOS, Memora, Mem0) trên LoCoMo (93.5%) và LongMemEval-S (88.4%), tiết kiệm 8.5× đến 34× token so với full-context.
* **Ý nghĩa đối với TLCN**: **Baseline đối chứng mạnh nhất (*Strongest Baseline*)**. Cơ chế Gating của chúng ta phải chứng minh được giá trị vượt trội (về độ trễ và token) khi so sánh với một hệ thống luôn tìm kiếm rồi cắt theo điểm kiểu SmartSearch.

---

## NHÓM 6: BENCHMARK CHUẨN MỰC & LƯU Ý PHƯƠNG PHÁP LUẬN ĐÁNH GIÁ

### 6.1. LongMemEval — Wu et al. (UCLA & Tencent AI Lab, ICLR 2025)
* **Cấu trúc**: 500 câu hỏi, ontology 164 thuộc tính; hai thiết lập: LongMemEval-S (~115K tokens) và LongMemEval-M (~1.5M tokens).
* **5 năng lực**: Information Extraction, Multi-Session Reasoning, Knowledge Updates, Temporal Reasoning, **Abstention**.
* **Lưu ý cho Gating**: Nhóm **Abstention (30 câu false premise)** là thước đo trực tiếp để đánh giá xem Gating Module có đưa ra quyết định SKIP chính xác hay không, ngăn chặn hiện tượng đưa thông tin không liên quan vào bối cảnh làm LLM bị ảo giác.

### 6.2. LoCoMo — Maharana et al. (UNC Chapel Hill & Google DeepMind, ACL 2024)
* **Cấu trúc**: 10 cuộc hội thoại dài (>300 turns, ~10K tokens mỗi cuộc), 1,980 câu hỏi kèm gold evidence spans.
* **Phân chia tập con chuẩn hóa**:
  * **Tập 1,540 câu**: Lọc bỏ 440 câu Adversarial, chỉ giữ lại câu hỏi factual có câu trả lời trong văn bản.
  * **Tập 1,444 câu**: Tập factual QA chuẩn có đầy đủ gold chunks và gold answers, dùng để đo F1, BLEU-1, ROUGE-L.
* **Lưu ý**: Phải ghi rõ phiên bản tập con sử dụng trong báo cáo để bảo đảm tính tái lập.

### 6.3. EpiCache & Hiện tượng điểm ảo Adversarial — (arXiv:2509.17396)
* **Phát hiện phương pháp luận**: Khi nén bộ nhớ/KV cache, LLM bị mất bối cảnh và có xu hướng **thiên lệch dự đoán từ chối ngẫu nhiên (over-predict "no information")**, làm điểm số ở subtask Adversarial vọt lên ảo (ví dụ LLaMA-3.2-3B tăng từ 12.11 lên 49.78).
* **Khuyến nghị cho TLCN**: Khi đánh giá trên nhóm câu hỏi Adversarial/Abstention, phải báo cáo riêng biệt và kiểm tra chéo với tỷ lệ từ chối nhầm trên các câu hỏi bình thường để tránh ngộ nhận hiệu năng.

---

## BẢNG TỔNG HỢP VÀ ĐỐI CHIẾU TOÀN DIỆN CÁC CÔNG TRÌNH

| # | Công trình / Paper | Năm | Trọng tâm chính | Cơ chế Điều phối / Gating | Cơ chế Củng cố / Quên | Đóng góp trực tiếp cho Đề tài TLCN | Trạng thái thẩm định |
|---|---|---|---|---|---|---|---|
| 1 | **CLS (O'Reilly et al.)** | 2011 | Bộ nhớ bổ trợ não bộ | Sóng Theta (4–8 Hz) | Interleaved Replay (giấc ngủ SWS) | Nền tảng sinh học cho kiến trúc Dual-Memory | Đã đọc toàn văn |
| 2 | **HippoRAG (NeurIPS)** | 2024 | Chỉ mục Hippocampus trên KG | Không có (Luôn truy xuất) | Cập nhật đỉnh/cạnh KG động | Bằng chứng suy luận đa chặng; minh chứng cần Gating | Đã đọc toàn văn |
| 3 | **HEMA** | 2025 | Bộ nhớ kép hội thoại dài | Không có (Gọi ngầm định) | Summary-of-Summaries; Age decay | Mô hình Compact + Vector; baseline luôn truy xuất | Đã đọc toàn văn |
| 4 | **Human-Inspired (MS)** | 2026 | Vòng đời 3 tầng (6 cơ chế) | Không có (Phân tầng TTL) | Sleep-phase batch consolidation; Dedup | Chứng minh gộp tóm tắt phá hủy QA, dedup an toàn | Đã đọc toàn văn |
| 5 | **CraniMem** | 2026 | Bộ nhớ kép có giới hạn | **RAS Filter (Gating ở Write-Path)** | Prioritized Replay theo Utility | Gợi ý prompt phân loại nhanh (Cortex Gate) vùng thấp | Đã đọc toàn văn |
| 6 | **ScrapMem** | 2026 | Bộ nhớ đa phương thức biên | Q-matrix matching | Optical Forgetting (nén JPEG) | Hướng mở rộng đa phương thức và nén suy giảm | Đã đọc toàn văn |
| 7 | **FluxMem** | 2026 | Bộ nhớ đa cấu trúc (3 tầng) | **BMM Gate (Beta Mixture Model)** | STIM $\rightarrow$ MTEM (LRU); Eligibility | Chứng minh ngưỡng cứng rất giòn; cơ chế fallback | Đã đọc toàn văn |
| 8 | **FrugalGPT (Stanford)** | 2023 | Tối ưu chi phí API LLM | **LLM Cascade Router (Rẻ $\rightarrow$ Đắt)** | Cache phản hồi; Prompt adaptation | Cơ sở toán học cho Gating 2 tầng (Cosine $\rightarrow$ LLM) | Đã đọc toàn văn |
| 9 | **Judge, Retrieve, Abstain** | 2026 | Đánh giá kiểm soát rủi ro | **Dual-Threshold Routing (Mode 1/2)** | Không áp dụng (meta-eval) | Thuật toán hiệu chuẩn 2 ngưỡng kèm bảo đảm FDR | Đã đọc toàn văn |
| 10 | **BalanceRAG (Jia et al.)** | 2026 | Cân bằng tri thức tham số | Cấu trúc hai ngưỡng | Không áp dụng | Precedent cho cấu trúc 2 ngưỡng hiệu chuẩn chung | Đã đọc trích đoạn |
| 11 | **RetrievalQA (ACL)** | 2024 | Đánh giá Adaptive RAG | **TA-ARE (Time-Aware + 4-shot ICL)** | Không áp dụng | Cảnh báo prompt Yes/No thô; chỉ dẫn prompt Tầng 2 | Đã đọc toàn văn |
| 12 | **Beyond Self-Knowledge** | 2026 | Retrieval Routing qua Confidence | Ngưỡng $\tau_m$ đóng băng trên dev | Không áp dụng | Quy trình đóng băng ngưỡng dev; cảnh báo token probe | Đã đọc toàn văn |
| 13 | **The Magnitude Mirage** | 2026 | Lệch hiệu chuẩn retriever | **Score Gap ($s_1 - s_k$), LSMV** | Không áp dụng | Cảnh báo $\max\_sim$ sụp đổ ở suy luận; bổ sung Score Gap | Đã đọc toàn văn |
| 14 | **Adaptive-k** | 2025 | Chọn $k$ thích ứng một lượt | **Steepest Drop Gap ($\arg\max g$)** | Không áp dụng | Giải thuật chọn số đoạn $k$ thích ứng ở Bước B4 | Đã đọc toàn văn |
| 15 | **Loghmani / Ericsson** | 2024/26 | Hiệu chuẩn ngưỡng thực nghiệm | Quét $\theta \in [0.5, 0.9]$, bước 0.02 | Không áp dụng | Quy trình quét $\arg\max F_1$ trên dev theo từng embedding | Đã đọc toàn văn |
| 16 | **SmartSearch** | 2026 | Reranking thay vì Structuring | **Score-Adaptive Truncation** | Không cấu trúc hóa lúc ghi | Baseline đối chứng mạnh nhất (Always-Retrieve+Cutoff) | Đã đọc toàn văn |
| 17 | **LongMemEval (ICLR)** | 2025 | Benchmark tương tác dài hạn | 5 khả năng cốt lõi (có Abstention) | Phân rã Round, mở rộng Key/Query | Khung đánh giá chuẩn; khai thác nhóm Abstention | Đã đọc toàn văn |
| 18 | **LoCoMo (ACL)** | 2024 | Benchmark hội thoại siêu dài | 1,980 QA pairs (có Adversarial) | Lưu trữ chuỗi hội thoại >300 turns | Benchmark kinh điển; thống nhất tập 1,444/1,540 câu | Đã đọc toàn văn |
| 19 | **Memory Survey (Du)** | 2026 | Khảo sát bộ nhớ Agent | **Read Control Policy** (chống bloat) | Write–Manage–Read loop | Khung định vị: RAG thụ động gây context pollution | Đã đọc toàn văn |
| 20 | **UQ Survey (Lin et al.)** | 2026 | Khảo sát UQ cho Agent | **Joint Risk Calibration & Cascade** | Quản lý bất định bộ nhớ | Cơ sở UQ: Bộ nhớ tự sinh ra độ bất định cần Gating | Đã đọc toàn văn |
| 21 | **Self-RAG (ICLR)** | 2024 | Tự phản ánh & Kiểm soát truy xuất | Reflection Tokens ([Retrieve], [IsREL], [IsSUP]) | Không áp dụng (RAG đơn lượt) | Mô hình mẫu cho cơ chế adaptive retrieval; minh chứng hạn chế của fine-tuning LLM | Đã đọc toàn văn |
| 22 | **Adaptive-RAG (NAACL)** | 2024 | Điều phối theo độ phức tạp truy vấn | Phân loại độ phức tạp (Simple/Moderate/Complex) qua Classifier | Không áp dụng (RAG đa bước) | Minh chứng việc phân tầng chiến lược retrieval; chỉ ra nhu cầu phân loại không cần train classifier | Đã đọc toàn văn |
| 23 | **FLARE (EMNLP)** | 2023 | Truy xuất chủ động khi sinh văn bản | Ngưỡng xác suất token ((w_t) < \theta$) khi decoding | Không áp dụng (Active RAG) | Tiên phong trong active retrieval; đối sánh hạn chế về độ trễ và sự phụ thuộc logprob token | Đã đọc toàn văn |

---

## ÁNH XẠ VÀO BẢN THIẾT KẾ KIẾN TRÚC V2 (KIEN_TRUC_V2_VA_CO_SO.MD)

Dựa trên toàn bộ 20 công trình nghiên cứu đã được thẩm định, từng bước trong bản thiết kế [KIEN_TRUC_V2_VA_CO_SO.md](file:///c:/ncTLCN/KIEN_TRUC_V2_VA_CO_SO.md) được ánh xạ cơ sở khoa học chặt chẽ như sau:

```
                           [ USER QUERY ]
                                  │
                                  ▼
      ┌────────────────────────────────────────────────────────┐
      │ [B1] TẦNG 1: THĂM DÒ NHANH KHÔNG GỌI LLM (Chi phí ≈ 0)  │
      │ • Tìm Top-K trong Episodic Store                       │
      │ • Trích xuất max_sim (s₁)                              │
      │ • Bổ sung Score Gap (s₁ - sk) chống Magnitude Mirage   │
      └───────────────────────────┬────────────────────────────┘
                                  │
                                  ▼
      ┌────────────────────────────────────────────────────────┐
      │ [B2] PHÂN ĐỊNH 3 VÙNG THEO (τ_low, τ_high)             │
      │ (Ngưỡng quét argmax F₁ và đóng băng trên tập dev)      │
      └───────┬───────────────────┼────────────────────┬───────┘
              │                   │                    │
   max_sim ≥ τ_high      τ_low < sim < τ_high     max_sim ≤ τ_low
              │                   │                    │
              ▼                   ▼                    ▼
        ┌───────────┐   ┌───────────────────┐   ┌──────────────────────┐
        │ RETRIEVE  │   │ [B3] TẦNG 2:      │   │ Biến thể V1: SKIP    │
        │           │   │ TRỌNG TÀI LLM     │   │ ───────────────────  │
        │           │   │ • Prompt TA-ARE   │   │ Biến thể V2:         │
        │           │   │   (Time + 4-shot) │   │ Phân loại nhanh LLM  │
        │           │   │ • Ra quyết định:  │   │ (Cortex Gate)        │
        │           │   │   SKIP / RETRIEVE │   │ $\rightarrow$ SKIP / RETRIEVE│
        │           │   └─────────┬─────────┘   └──────────┬───────────┘
        │                         │                        │
        └─────────────────────────┼────────────────────────┘
                                  │
                ┌─────────────────┴─────────────────┐
                ▼                                   ▼
        ┌───────────────┐                   ┌───────────────┐
        │     SKIP      │                   │   RETRIEVE    │
        │ Trả lời thuần │                   │ [B4] Truy xuất│
        │ bằng ngữ cảnh │                   │ song song     │
        │ gần           │                   │ Episodic +    │
        └───────┬───────┘                   │ Semantic; Cắt │
                │                           │ Adaptive-k    │
                │                           └───────┬───────┘
                │                                   │
                ▼                                   ▼
        ┌───────────────────────────────────────────────────┐
        │ [B5] GHÉP PROMPT & SINH CÂU TRẢ LỜI               │
        │ • Hướng dẫn hệ thống + Semantic Gist + Evidence   │
        └─────────────────────────┬─────────────────────────┘
                                  │
                                  ▼
        ┌───────────────────────────────────────────────────┐
        │ [B6] GHI LOG HỆ THỐNG TOÀN DIỆN                   │
        │ • Lưu max_sim, Score Gap, vùng, gate_decision,    │
        │   token in/out, latency (Phục vụ đo lường & FDR)  │
        └───────────────────────────────────────────────────┘
```

### Chi tiết ánh xạ cơ sở cho từng khối:

1. **Khối B0 (Đường ghi & Semantic rút gọn)**:
   * Kế thừa nguyên lý *Pattern Separation* của CLS (1995/2011) cho Episodic Store.
   * Áp dụng Compact Memory và Forgetting của HEMA (2025).
   * Tuân thủ cảnh báo từ Microsoft (2026): không gộp cụm tóm tắt tích cực để bảo toàn chi tiết cho QA.
2. **Khối B1 (Tầng 1 - Thăm dò nhanh)**:
   * Tìm kiếm Top-$K$ bằng Cosine similarity trên vector chuẩn hóa $L_2$ (HEMA, 2025).
   * **Cải tiến học thuật theo The Magnitude Mirage (2026)**: Không chỉ dùng $\max\_sim$, trích xuất thêm **Score Gap ($s_1 - s_k$)** để phát hiện các câu hỏi suy luận có điểm tương đồng giả tạo.
3. **Khối B2 (Phân định 3 vùng ngưỡng)**:
   * Cơ cấu 3 vùng lấy cảm hứng từ cấu trúc 2 chế độ của *Judge, Retrieve, or Abstain* (COLM 2026) và *BalanceRAG* (2026).
   * Áp dụng nguyên tắc từ *Beyond Self-Knowledge* (2026) và *Nghiên cứu viễn thông* (2024): **Quét ngưỡng $\arg\max F_1$ và đóng băng cố định trên tập dev theo từng embedding model**, loại bỏ hoàn toàn các con số cảm tính.
4. **Khối B3 (Tầng 2 - Trọng tài LLM Fallback)**:
   * Vận hành theo nguyên lý Cascade (Rẻ trước, Đắt sau) của *FrugalGPT* (Stanford, 2023).
   * Cấu trúc Prompt của Trọng tài bắt buộc tuân theo chuẩn **TA-ARE (RetrievalQA, 2024)** gồm **Time Anchor** (`Today is...`) và **4-shot ICL cân bằng** để triệt tiêu hiện tượng tự tin thái quá ở tri thức đuôi dài.
5. **Khối Vùng điểm thấp (Biến thể V1 vs. V2)**:
   * *Biến thể V1*: SKIP thẳng (tối ưu token tối đa).
   * *Biến thể V2*: Gọi LLM phân loại nhanh theo gợi ý *Cortex Gate* của CraniMem (2026) để cứu các câu hỏi tổng hợp/gián tiếp có điểm Cosine thấp. Cả hai biến thể sẽ được đối đầu sòng phẳng qua Ablation Study.
6. **Khối B4 (Truy xuất song song & Cắt thích ứng)**:
   * Bỏ khối Memory Selector chưa có cơ sở, chuyển sang truy xuất song song Episodic + Semantic (CraniMem B.5; HEMA).
   * Cắt gọt số đoạn thích ứng theo thuật toán *Steepest Drop Gap* của **Adaptive-k (2025)** hoặc *Score-Cutoff* của **SmartSearch (2026)**.
7. **Khối B5 & B6 (Ghép Prompt & Ghi Log)**:
   * Ghép prompt theo cấu trúc HEMA (2025).
   * Ghi log toàn bộ thông số kỹ thuật phục vụ việc kiểm soát FDR (theo *Judge, Retrieve, or Abstain*) và phân tích lỗi theo đúng [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md).
