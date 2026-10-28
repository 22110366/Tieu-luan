# CHƯƠNG 1: MỞ ĐẦU

Chương này trình bày tổng quan bối cảnh nghiên cứu, tính cấp thiết của đề tài, các hạn chế cốt tử của kiến trúc RAG truyền thống trong hệ thống AI Agent dài hạn, từ đó xác lập mục tiêu, phạm vi nghiên cứu, các đóng góp khoa học chủ đạo và bố cục tổng thể của bản Tiểu luận Chuyên ngành.

---

## 1.1. ĐẶT VẤN ĐỀ VÀ BỐI CẢNH NGHIÊN CỨU

Trong những năm gần đây, sự phát triển vượt bậc của Mô hình Ngôn ngữ Lớn (Large Language Models - LLM) đã mở ra một kỷ nguyên mới cho các Tác tử Trí tuệ Nhân tạo tự chủ (Autonomous AI Agents). Khác với các mô hình hỏi đáp một lượt (single-turn QA), AI Agent hiện đại được kỳ vọng có khả năng tương tác liên tục, đồng hành suốt đời (*lifelong interaction*) và tích lũy kinh nghiệm qua hàng nghìn lượt trò chuyện với người dùng. 

Tuy nhiên, mọi mô hình ngôn ngữ lớn đều bị ràng buộc bởi hai rào cản căn bản:
1. **Giới hạn tri thức tham số tĩnh (Static Parametric Knowledge):** Tri thức của LLM bị đóng băng tại thời điểm hoàn tất tiền huấn luyện, không thể tự cập nhật thông tin cá nhân hóa của từng người dùng nếu không có cơ chế ghi nhớ bên ngoài.
2. **Chi phí và hiện tượng suy thoái ngữ cảnh dài (Long-Context Degradation):** Mặc dù các LLM thế hệ mới đã mở rộng cửa sổ ngữ cảnh lên hàng trăm nghìn hoặc hàng triệu token, việc nhồi toàn bộ lịch sử tương tác dài hạn vào prompt làm chi phí tính toán tăng vọt theo cấp số bậc hai, độ trễ phản hồi kéo dài và đặc biệt là làm phát sinh hiện tượng suy thoái chú ý nghiêm trọng mang tên *"Lost in the Middle"* (Liu et al., 2023/2024; truy vết cơ sở: Dòng 33) hay *"Haystack Dilution"*.

Để khắc phục rào cản trên, kiến trúc Tạo sinh Tăng cường Truy xuất (Retrieval-Augmented Generation - RAG) và các hệ thống quản trị bộ nhớ cho AI Agent (như MemGPT, HippoRAG, HEMA) đã được đề xuất. Dù vậy, phần lớn các hệ thống agent hội thoại dài hạn hiện nay vẫn vận hành theo phương thức thụ động: **"Luôn luôn truy xuất" (Always-Retrieve)**. Phương thức này làm bộc lộ bốn nhược điểm cốt tử trong môi trường ứng dụng thực tế:

* **Phình to ngữ cảnh và lãng phí chi phí (Prompt Bloat & Cost Explosion):** Mọi câu hỏi đơn giản, mang tính chất xã giao (*chit-chat*) hoặc suy luận kiến thức phổ quát đều kích hoạt cơ chế tìm kiếm vector và nhồi hàng nghìn token tài liệu vào prompt của LLM, gây lãng phí từ 45% đến 65% ngân sách API.
* **Ô nhiễm ngữ cảnh và sinh ảo giác (Context Pollution & Hallucination):** Việc truy xuất mù quáng đưa các đoạn tài liệu có độ trùng khớp từ khóa bề mặt nhưng sai lệch về mặt ngữ cảnh logic vào prompt, gây phân tâm cho cơ chế chú ý của LLM và kích hoạt các câu trả lời ảo giác.
* **Độ trễ phản hồi kéo dài (Latency Overhead):** Mỗi lượt hội thoại đều phải chịu thêm độ trễ tìm kiếm tương đồng trên cơ sở dữ liệu vector lớn, làm giảm tính tự nhiên trong trải nghiệm giao tiếp của người dùng.
* **Ảo ảnh độ lớn điểm số (The Magnitude Mirage):** Các nghiên cứu gần đây nhất về độ tin cậy của bộ truy xuất (Holdcroft et al., 09/2026) chỉ ra rằng điểm tương đồng Cosine cực đại ($s_1 = \max\_sim$) bị sụp đổ khả năng phân định khi gặp các câu hỏi suy luận logic phức tạp hoặc biến đổi theo thời gian. Retriever bị "lừa" gán điểm rất cao cho các đoạn văn bản chứa từ khóa bề mặt nhưng sai bản chất, khiến hệ thống tin cậy mù quáng vào các tài liệu rác.

Từ những thách thức trên, bài toán cấp thiết đặt ra cho các hệ thống AI Agent dài hạn là: **"Làm thế nào để tác tử tự động quyết định một cách chính xác khi nào NÊN truy xuất bộ nhớ dài hạn, khi nào KHÔNG CẦN, và NÊN truy xuất kho bộ nhớ nào với chi phí token và độ trễ phát sinh tối thiểu?"**

---

## 1.2. MỤC TIÊU VÀ ĐÓNG GÓP KHOA HỌC CỦA ĐỀ TÀI

### 1.2.1. Mục tiêu nghiên cứu
Đề tài tập trung giải quyết bài toán kiểm soát truy xuất chủ động cho AI Agent thông qua việc dung hòa giữa cảm hứng sinh học thần kinh và các kỹ thuật tối ưu hóa chi phí hiện đại:
1. Xây dựng kiến trúc bộ nhớ kép (Dual-Memory) mô phỏng lý thuyết Hệ thống Học tập Bổ sung (Complementary Learning Systems - CLS), phân tách rành mạch giữa **Bộ nhớ sự kiện (Episodic Store - học nhanh, bảo toàn chi tiết sự kiện)** và **Bộ nhớ ngữ nghĩa (Semantic Store - học chậm, tích lũy tri thức tóm tắt cô đọng)**.
2. Thiết kế và hiện thực hóa đóng góp khoa học trọng tâm: **Cơ chế Retrieval Gating hai tầng (Dual-Signal Cascade Retrieval Gating)** ở đường đọc (Read-Path), tự động điều phối khi nào cần truy xuất, ngăn chặn hiện tượng Magnitude Mirage và cắt gọt ngữ cảnh tối ưu trước khi nạp vào LLM tạo sinh.
3. Thẩm định thực nghiệm toàn diện trên các bộ benchmark chuẩn quốc tế, chứng minh sự ưu việt của phương pháp trên đường biên Pareto (*Pareto Frontier*) thông qua việc cắt giảm đáng kể chi phí token và độ trễ trong khi duy trì độ chính xác hỏi đáp tương đương hoặc vượt trội so với các baseline chuẩn.

### 1.2.2. Các đóng góp khoa học và kỹ thuật cốt lõi
1. **Thiết kế Cơ chế Retrieval Gating hai tầng (Dual-Signal Cascade Gating):**
   * **Tầng 1 (Zero-Cost Dual Probe):** Kết hợp đồng thời hai tín hiệu thống kê: Điểm tương đồng cực đại ($s_1$) và Khoảng cách phân bố điểm chứng cứ (Score Gap $\Delta s = s_1 - s_k$). Cơ chế này phát hiện tức thời hiện tượng Magnitude Mirage và xử lý phần lớn các câu hỏi rõ ràng với chi phí **0 token LLM** và độ trễ chỉ **5–15 ms**.
   * **Tầng 2 (TA-ARE Arbitrator):** Áp dụng Trọng tài LLM siêu nhẹ có cấu trúc nhận thức thời gian (*Time-Aware*) và học theo ngữ cảnh 4 mẫu cân bằng (*Balanced 4-shot In-Context Learning*), phân định chính xác vùng cận ngưỡng mơ hồ mà không phát sinh hiện tượng tự tin thái quá.
2. **Khắc phục bẫy cắt tỉa quá mức bằng thuật toán Adaptive-k có ràng buộc sàn ($K_{\text{min}}=3$):**
   * Phát hiện hiện tượng bẫy cắt tỉa quá mức (*Over-pruning Trap*) của giải thuật Adaptive-k nguyên bản khi áp dụng vào không gian bộ nhớ hẹp ($K=5$) của Agent.
   * Đề xuất bổ sung tham số sàn thích ứng tối ưu $K_{\text{min}}=3$ (chọn tại điểm gập Elbow Point trên tập Dev độc lập), giúp tăng vọt **+6,23 điểm % QA Accuracy (+111 câu đúng, F1 tăng +33,6%)** trên tập kiểm thử Lát cắt 1.
3. **Quy trình đóng băng tham số nghiêm ngặt và kiểm chứng năng lực tổng quát hóa ngoài phân phối (Cross-Dataset OOD Generalization):**
   * 100% các siêu tham số Gating $(\tau_{\text{low}}=0.44, \tau_{\text{high}}=0.48, \delta_{\text{margin}}=0.02, K_{\text{min}}=3)$ được tối ưu hóa trên tập phát triển độc lập (Dev set 182 câu) và **đóng băng vĩnh viễn**.
   * Kiểm chứng thành công tính ổn định trên kho tìm kim đáy bể đa phiên 49.386 traces của LongMemEval (Lát cắt 2, $N=400$): lưu lượng Tầng 2 duy trì hoàn hảo dưới trần thiết kế ($10,75\% \le 15\%$), và độ chính xác đạt **tương đương thống kê tuyệt đối với baseline lọc cứng ($p = 0,32843 \gg 0,05$)**.
4. **Xác lập vị thế Điểm tối ưu Pareto (Pareto-Optimal Point) về hiệu suất chi phí tài nguyên:**
   * Hệ thống đề xuất (C5/C6) cắt giảm bền vững **23,0% – 24,5% prompt tokens**, tiết kiệm ròng **12,4% – 18,4% tổng tokens** (sau khi bù trừ toàn bộ phụ phí Gating Tầng 2), và cắt giảm **30,4% – 34,3% số lượng chunks hồi tưởng**.
   * C5/C6 đạt **hiệu suất độ chính xác trên token cao nhất toàn hệ thống** ($12,38 – 12,42$ điểm Acc/100p trên Lát cắt 1 và $4,58 – 4,62$ điểm Acc/100p trên Lát cắt 2), vượt trội hơn toàn bộ các baseline RAG cổ điển và đánh bại áp đảo cấu hình Full-Context C1.

---

## 1.3. ĐỐI TƯỢNG VÀ PHẠM VI NGHIÊN CỨU

Nhằm bảo đảm tính tập trung và chuẩn mực học thuật theo quy tắc nghiên cứu bắt buộc của đề tài ([QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md)), đối tượng và phạm vi nghiên cứu được xác định rõ ràng:

* **Đối tượng nghiên cứu:** Cơ chế chính sách kiểm soát truy xuất bộ nhớ (*Read-Path Control Policy / Retrieval Gating*) và cấu trúc lưu trữ bộ nhớ kép (*Dual-Memory Architecture*) trong hệ thống tác tử AI hội thoại dài hạn.
* **Phạm vi nghiên cứu:**
  * **Trọng tâm duy nhất:** Thiết kế, hiện thực hóa và đánh giá thực nghiệm Module **Retrieval Gating**.
  * **Phạm vi của Semantic Memory:** Chỉ dừng ở mức độ chuẩn mực rút gọn: thực hiện tóm tắt định kỳ theo lô (*periodic batch summarization*) và suy giảm theo thời gian (*exponential age decay*). Tuyệt đối không mở rộng sang các cơ chế gộp cụm hợp nhất phức tạp (*aggressive merge consolidation*) hay khử trùng lặp đa tác nhân (phần này được bảo lưu cho Khóa luận Tốt nghiệp).
  * **Mô hình ngôn ngữ lớn:** Sử dụng LLM thuần túy qua giao diện suy luận API (`gemini-3.5-flash-lite`) và mô hình mã nguồn mở chạy cục bộ (`gemma2:9b` trên GPU RTX 4060). **Tuyệt đối không fine-tune hay huấn luyện lại trọng số LLM**.
  * **Phạm vi dữ liệu:** Đánh giá trên hai bộ benchmark hội thoại dài chuẩn quốc tế: LoCoMo (ACL 2024, ngữ cảnh chuỗi liên tục) và LongMemEval (ICLR 2025, tập haystack đa phiên rời rạc).

---

## 1.4. PHƯƠNG PHÁP NGHIÊN CỨU

Đề tài kết hợp chặt chẽ giữa phương pháp mô hình hóa lý thuyết và phương pháp kiểm chứng thực nghiệm nghiêm ngặt:

1. **Phương pháp mô hình hóa và thiết kế kiến trúc:**
   * Kế thừa nguyên lý phân tách chức năng của thuyết CLS (McClelland et al., 1995; O'Reilly et al., 2011).
   * Vận dụng nguyên lý Cascade chi phí thấp đến cao từ FrugalGPT (Chen et al., 2023) để thiết kế kiến trúc Gating 2 tầng.
   * Xây dựng giải thuật cắt dốc thích ứng dựa trên Adaptive-k (Taguchi et al., 2025) và chuẩn hóa prompt Trọng tài dựa trên TA-ARE (Zhang et al., 2024).
2. **Phương pháp thực nghiệm và kiểm định thống kê chuẩn mực:**
   * Thiết lập ma trận so sánh đối đầu công bằng giữa 6 cấu hình (C1 đến C6) dưới cùng điều kiện tài nguyên và siêu tham số cố định.
   * Đo lường toàn diện các chỉ số chất lượng sinh câu trả lời (Semantic QA Accuracy qua LLM Judge độc lập, Token Lexical F1), chi phí tài nguyên (Prompt Tokens, Gating Tokens, Total Tokens, Turn Latency) và hiệu suất chi phí (Acc/100p).
   * Áp dụng phương pháp tái lấy mẫu phân cụm **Cluster Bootstrap Resampling ($B=1.000$, 95% CI)** theo Dror et al. (ACL 2018) nhằm lượng hóa chính xác độ biến thiên trên dữ liệu hội thoại lồng ghép.
   * Sử dụng **Phép thử chính xác hai phía Paired Exact McNemar** (`scipy.stats.binomtest`) để xác định ý nghĩa thống kê của mọi tuyên bố so sánh hiệu năng.

---

## 1.5. BỐ CỤC TIỂU LUẬN

Bản Tiểu luận Chuyên ngành được tổ chức thành 7 chương với nội dung tuần tự:

* **Chương 1: Mở đầu:** Trình bày bối cảnh, tính cấp thiết, mục tiêu, đối tượng, phạm vi nghiên cứu, các đóng góp khoa học chính và bố cục tài liệu.
* **Chương 2: Tổng quan tài liệu:** Khảo sát có hệ thống các công trình nghiên cứu liên quan về kiến trúc bộ nhớ cho AI Agent, các phương pháp RAG thích ứng (*Adaptive RAG*), các cơ chế kiểm soát truy xuất và khoảng trống nghiên cứu hiện hành.
* **Chương 3: Cơ sở lý thuyết và Kiến trúc đề xuất:** Trình bày cơ sở lý luận nền tảng (Thuyết CLS, The Magnitude Mirage, Nguyên lý Cascade) và mô tả chi tiết thiết kế kỹ thuật của Kiến trúc Dual-Memory tích hợp Module Retrieval Gating hai tầng đề xuất.
* **Chương 4: Thiết kế thực nghiệm:** Chi tiết hóa môi trường phần cứng, phần mềm, bộ tham số vận hành, tập dữ liệu kiểm thử (Lát cắt 1 LoCoMo và Lát cắt 2 LongMemEval), hệ thống 6 cấu hình đối chứng và các quy chuẩn kiểm định thống kê.
* **Chương 5: Kết quả thực nghiệm và Thảo luận:** Trình bày toàn bộ số liệu thực nghiệm chính thức đã đóng băng, đối đầu trung tâm C5 vs C4, phân tích đường biên Pareto, ma trận kiểm định McNemar, bóc tách phân nhóm nhiệm vụ và các phát hiện thực nghiệm chuyên sâu.
* **Chương 6: Phân tích ca lỗi và Đánh giá mở rộng:** Bóc tách định tính và định lượng các ca phán quyết sai của Gating (False Positives, False Negatives), nguyên nhân suy thoái ở nhóm tri thức thời gian và các bài học kỹ thuật rút ra.
* **Chương 7: Kết luận và Hướng phát triển:** Tổng kết các kết quả đạt được so với mục tiêu ban đầu, tuyên bố minh bạch các giới hạn học thuật (*Limitations*) và định hướng các bước mở rộng cho Khóa luận Tốt nghiệp.

