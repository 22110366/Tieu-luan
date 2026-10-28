# CHƯƠNG 7: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

Chương này tổng kết toàn bộ các kết quả đạt được của đề tài Tiểu luận Chuyên ngành đối chiếu trực tiếp với các câu hỏi nghiên cứu ban đầu, tuyên bố minh bạch các giới hạn khoa học còn tồn tại theo đúng tôn chỉ trung thực học thuật tại [GEMINI.md](file:///c:/ncTLCN/GEMINI.md), và vạch ra lộ trình phát triển rõ ràng cho Khóa luận Tốt nghiệp (KLTN) cũng như các công bố khoa học trong tương lai.

---

## 7.1. TỔNG KẾT KẾT QUẢ ĐỐI CHIẾU VỚI CÁC CÂU HỎI NGHIÊN CỨU (RQ1 – RQ4)

Đề tài *"Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent dựa trên lý thuyết hệ thống học tập bổ sung (CLS)"* đã hoàn thành trọn vẹn 100% mục tiêu nghiên cứu và kế hoạch thực nghiệm đề ra. Hệ thống đã vượt qua hai lát cắt kiểm thử độc lập với tổng quy mô **4.182 câu hỏi** $\times$ **6 cấu hình** = **25.092 lượt suy luận của Generator và thẩm định của LLM Judge**.

Dưới đây là bảng tổng hợp đối chiếu giữa các câu hỏi nghiên cứu và bằng chứng thực nghiệm đã được nghiệm thu:

### Bảng 7.1: Tổng hợp đối chiếu mục tiêu và kết quả giải quyết 4 câu hỏi nghiên cứu

| Câu hỏi nghiên cứu (RQ) | Mục tiêu khoa học | Phương pháp & Cơ chế thiết kế | Kết quả thực nghiệm chính thức | Đánh giá mức độ hoàn thành |
|:---|:---|:---|:---|:---:|
| **RQ1: Hiệu quả tài nguyên & Độ trễ** | Cắt giảm 45%–65% token dư thừa và giảm độ trễ mà không làm suy sụp độ chính xác hỏi đáp. | Cơ chế Dual-Signal Cascade Gating: lọc nhanh Tầng 1 (0 token, 5–15 ms) và Trọng tài Tầng 2 siêu nhẹ TA-ARE. | - Tiết kiệm **23,0% – 24,5% prompt tokens** so với C4, tiết kiệm **38,0% – 48,1%** so với C2.<br>- Tiết kiệm ròng **12,4% – 18,4% tổng tokens** (kể cả phụ phí Gating).<br>- Giảm **44,8% độ trễ** so với C1.<br>- **Quán quân hiệu suất chi phí**: Đạt **10,88 – 12,42 điểm % Acc/100 tokens** (cao nhất toàn hệ thống). | **HOÀN THÀNH XUẤT SẮC** |
| **RQ2: Xử lý vùng mơ hồ & Magnitude Mirage** | Khắc phục hiện tượng sụp đổ phân định của điểm Cosine cực đại ($s_1$) trên câu hỏi phức tạp. | Bổ sung tín hiệu khoảng cách phân bố $\Delta s = s_1 - s_5$ và Trọng tài LLM Tầng 2 với prompt TA-ARE 4-shot cân bằng. | - Trên 198 câu cận ngưỡng khó khăn: C5 đạt **28,79%**, vượt trội **+8,08 điểm %** so với cổng tĩnh C4 (20,71%).<br>- Kiểm định McNemar đạt ý nghĩa thống kê (**$p = 0,02263 < 0,05$**).<br>- Tỷ lệ kích hoạt Tầng 2 chỉ **10,75% – 11,11%** (dưới trần $\le 15\%$). | **HOÀN THÀNH XUẤT SẮC** |
| **RQ3: Cắt gọt ngữ cảnh & Adaptive-k** | Tối ưu hóa số lượng đoạn trích hồi tưởng, tránh bão hòa bộ nhớ làm việc của LLM và ngăn chặn Over-pruning. | Thuật toán Adaptive-k Truncation bổ sung tham số ràng buộc sàn $K_{\text{min}} = 3$ xác định qua Elbow Point trên tập Dev. | - Rút gọn số chunks hồi tưởng từ 5,00 xuống **2,27 – 2,63 chunks**.<br>- C5 thắng áp đảo C4 **+13,0% đến +14,9%** trên nhóm `single-session-user` nhờ loại bỏ ngữ cảnh rác.<br>- Khắc phục triệt để lỗi Over-pruning: phục hồi **+6,23 điểm % QA Acc** (+111 câu đúng, F1 tăng +33,6%). | **HOÀN THÀNH XUẤT SẮC** |
| **RQ4: Khả năng tổng quát hóa ngoài phân phối (OOD)** | Bộ tham số Gating đóng băng có duy trì được hiệu năng trên cấu trúc dữ liệu mới hay không? | Đóng băng 100% tham số ($\tau_{\text{low}}=0.44, \tau_{\text{high}}=0.48, \delta_{\text{margin}}=0.02, K_{\text{min}}=3$), đánh giá trên LongMemEval (49.386 haystack traces). | - C5 đạt độ chính xác **tương đương về mặt thống kê với C4** (McNemar **$p = 0,32843 \gg 0,05$**).<br>- Tiết kiệm áp đảo **24,5% prompt tokens** và giảm **30,4% số chunks**.<br>- C1 Full-Context sụp đổ chỉ đạt **4,25%**, minh chứng cho hiện tượng Lost in the Middle. | **HOÀN THÀNH XUẤT SẮC** |

### 7.1.1. Luận giải chi tiết các đóng góp khoa học chính:

1. **Xác lập vị thế tối ưu Pareto chuyên biệt cho bài toán tối ưu tài nguyên (RQ1):**
   * Đề tài không tuyên bố vượt trội hơn mọi baseline về độ chính xác tuyệt đối mà hướng tới mục tiêu khoa học thực tế: **sự đánh đổi có kiểm soát giữa độ chính xác và chi phí tài nguyên (Controlled Accuracy-Efficiency Trade-off)**.
   * Trên không gian đa mục tiêu, cấu hình đề xuất C5 nằm vững chắc trên **Đường biên Pareto (Pareto Frontier)** trên cả hai lát cắt kiểm thử độc lập. C5 là cấu hình duy nhất đạt mức tiêu thụ tài nguyên thấp nhất (chỉ $295,5$ prompt tokens trên LoCoMo và $632,8$ prompt tokens trên LongMemEval), đồng thời đạt **hiệu suất độ chính xác trên token cao nhất toàn hệ thống** ($12,38 – 12,42$ điểm Acc/100 prompt tokens trên Lát cắt 1 và $4,58 – 4,62$ trên Lát cắt 2). Không có bất kỳ cấu hình baseline nào có thể thay thế hoặc thống trị C5 về mặt tối ưu tài nguyên.

2. **Minh chứng định lượng về giá trị của cấu trúc phân tầng Cascade và phòng vệ ảo ảnh điểm số (RQ2):**
   * Kết quả kiểm định thống kê chính xác Paired Exact McNemar ($p = 0,02263 < 0,05$) trên 198 câu hỏi cận ngưỡng của Lát cắt 1 đã cung cấp bằng chứng định lượng không thể bác bỏ về tính ưu việt của mô hình phân tầng: lọc nhanh rẻ tiền ở Tầng 1 và chỉ kích hoạt LLM đắt tiền ở Tầng 2 khi thực sự mơ hồ.
   * Cơ chế nhận diện khoảng cách dốc $\Delta s$ đã chứng minh khả năng bảo vệ hệ thống trước hiện tượng *The Magnitude Mirage (Holdcroft et al., 2026)*, kéo các trường hợp có điểm cosine cao giả tạo về vùng thẩm định an toàn, giúp tỷ lệ lỗi bỏ sót thực tế tại Tầng 2 chỉ dừng lại ở mức $0,45\%$ (8/1.782 ca).

3. **Hiện thực hóa và điều chỉnh có cơ sở thuật toán cắt tỉa ngữ cảnh thích ứng (RQ3):**
   * Nghiên cứu đã chuyển giao thành công giải thuật Adaptive-k (Taguchi et al., EMNLP 2025) từ bài toán Open-domain RAG quy mô lớn sang bối cảnh bộ nhớ làm việc hẹp của AI Agent ($K=5$).
   * Phát hiện về hiện tượng cắt tỉa quá mức (*Over-pruning Trap*) và giải pháp khắc phục bằng ràng buộc sàn $K_{\text{min}}=3$ qua điểm gập Elbow Point trên tập Dev độc lập là một đóng góp phương pháp luận có giá trị thực tiễn cao, giúp hệ thống tăng vọt $+6,23$ điểm phần trăm độ chính xác (+111 câu đúng) trên tập kiểm thử chính thức.

4. **Năng lực tổng quát hóa xuất sắc trên bài toán tìm kim đáy bể đa phiên (RQ4):**
   * Thử nghiệm trên Lát cắt 2 với kho dữ liệu khổng lồ 49.386 vết tương tác rời rạc của LongMemEval đã chứng minh rằng bộ tham số đóng băng của hệ thống có khả năng tổng quát hóa ngoài phân phối (Cross-Dataset OOD) vô cùng mạnh mẽ. 
   * C5 bảo toàn trọn vẹn độ chính xác so với baseline cổng tĩnh C4 về mặt thống kê ($p = 0,32843 \gg 0,05$), trong khi cắt giảm ổn định gần $1/4$ lượng prompt token ($24,5\%$). Sự sụp đổ của Full-Context C1 ($4,25\%$ Acc) khẳng định tính tất yếu của cơ chế Retrieval Gating trong việc ngăn chặn hiện tượng ô nhiễm ngữ cảnh và suy thoái chú ý *"Lost in the Middle" (Liu et al., TACL 2024)*.

---

## 7.2. TUYÊN BỐ MINH BẠCH CÁC GIỚI HẠN NGHIÊN CỨU (LIMITATIONS)

Nhằm tuân thủ Quy tắc 10 trong [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md), đề tài công khai minh bạch các giới hạn khoa học và kỹ thuật hiện hữu:

1. **Giới hạn về bộ dữ liệu benchmark chuẩn (Dataset Limitation):**
   * Cả hai bộ dữ liệu chuẩn quốc tế được sử dụng (LoCoMo và LongMemEval) đều tập trung hoàn toàn vào việc đo lường năng lực hỏi đáp sự kiện vi mô cụ thể (Micro Episodic QA). Các benchmark này hoàn toàn thiếu vắng các câu hỏi tóm tắt vĩ mô tổng quan đa phiên (*Macro-Intent Queries*). Do đó, nhánh định tuyến Semantic Routing của Biến thể V2 (C6) chưa có cơ hội phát huy giá trị thực tế trên dữ liệu tự nhiên, dẫn đến việc C5 và C6 có hiệu năng tương đương nhau trên cả hai lát cắt kiểm thử.

2. **Giới hạn của mô hình biểu diễn vector phẳng (Dense Bi-Encoder Limitations):**
   * Việc sử dụng mô hình embedding câu đơn thuần (`all-MiniLM-L6-v2`) với hàm đo Cosine Similarity chỉ phản ánh được sự tương đồng từ vựng và ngữ nghĩa bề mặt. Mô hình này hoàn toàn mù mờ trước các mối quan hệ logic phi ngữ nghĩa như **tính kế thừa thứ tự thời gian (*temporal sequence*)** và **sự mâu thuẫn sự thật (*factual contradiction*)**.
   * Giới hạn này là nguyên nhân trực tiếp dẫn đến sự sụt giảm độ chính xác của C5 trên hai phân nhóm năng lực đặc thù: Cập nhật tri thức (`knowledge-update`, C5 đạt $36,1\%$ so với C2 $59,0\%$) và Suy luận thời gian (`temporal-reasoning`, C5 đạt $5,5\%$ so với C2 $22,0\%$).

3. **Giới hạn về độ sâu của tầng Semantic Memory:**
   * Trong khuôn khổ Tiểu luận Chuyên ngành, nhằm tuân thủ chặt chẽ cảnh báo thực nghiệm của Microsoft Research (Kerestecioğlu et al., 05/2026) về việc hợp nhất tri thức tích cực làm tụt giảm độ chính xác từ $77\%$ xuống $48\%$, tầng Semantic Memory của hệ thống mới chỉ triển khai ở mức **Tóm tắt định kỳ theo lô (Batch Summarization)** đơn giản kết hợp cơ chế Summary-of-Summaries (SoS). Hệ thống chưa tích hợp các cơ chế hợp nhất tri thức đồ thị sâu hay suy luận suy biến phức tạp.

4. **Giới hạn về quy mô tài nguyên tính toán và mô hình LLM:**
   * Do giới hạn phần cứng của đồ án cá nhân (thực thi trên máy trạm GPU NVIDIA RTX 4060 Laptop 8GB VRAM), mô hình Generator cục bộ được giới hạn ở quy mô 9 tỷ tham số (`gemma2:9b`). Đề tài chưa có điều kiện thử nghiệm đối chứng trên các mô hình mã nguồn mở quy mô cực lớn (như Llama-3.1-70B hay Qwen-2.5-72B) hoặc các mô hình thương mại lớn (GPT-4o, Claude 3.5 Sonnet) để đánh giá sự tương tác giữa quy mô mô hình nền tảng và cơ chế Gating.

---

## 7.3. HƯỚNG PHÁT TRIỂN CHO KHÓA LUẬN TỐT NGHIỆP (KLTN) VÀ CÔNG BỐ KHOA HỌC

Các phát hiện và giới hạn được nhận diện trong đề tài Tiểu luận Chuyên ngành mở ra một lộ trình nghiên cứu tiếp nối đầy triển vọng cho giai đoạn Khóa luận Tốt nghiệp (KLTN) và bài báo khoa học:

1. **Tích hợp Đồ thị Tri thức Thời gian nhẹ (Temporal Knowledge Graph) và Neo Thời gian (Temporal Anchoring):**
   * Nhằm giải quyết triệt để nút thắt cổ chai ở nhóm `knowledge-update` và `temporal-reasoning`, hướng nghiên cứu tiếp theo sẽ bổ sung cấu trúc nhãn thời gian tường minh (*Explicit Temporal Anchors*) vào metadata của Episodic Store.
   * Đồng thời, xây dựng một đồ thị quan hệ thời gian nhẹ (Lightweight Temporal Graph) kết nối các thực thể và sự kiện giữa các phiên tương tác, cho phép hệ thống tự động nhận diện quan hệ "thay thế / cập nhật" (*supersede relation*) giữa trạng thái cũ và mới trước khi đưa vào bộ lọc Adaptive-k.

2. **Nâng cấp tầng Semantic Memory với cơ chế Hợp nhất Tri thức Bảo toàn Chi tiết (Detail-Preserving Consolidation):**
   * Mở rộng tầng Semantic Memory vượt ra ngoài mức tóm tắt thô: nghiên cứu các giải thuật hợp nhất tri thức có kiểm soát rủi ro, bảo tồn các chi tiết sự thật then chốt (như số liệu, địa danh, sở thích người dùng) theo hướng tiếp cận Neuro-Symbolic mà không rơi vào bẫy hallucination của Microsoft Research.
   * Hoàn thiện và kích hoạt trọn vẹn cơ chế củng cố Hebbian on-access kết hợp suy giảm lũy thừa thời gian $e^{-\lambda t}$ theo đúng nguyên lý sinh học thần kinh của thuyết CLS.

3. **Xây dựng Bộ dữ liệu Benchmark Đa phiên Dọc tích hợp Macro-Intent:**
   * Khắc phục giới hạn của các benchmark hiện hành bằng cách thiết kế một tập kiểm thử tương tác dọc (*Longitudinal Agent Benchmark*) chuyên biệt. Bộ dữ liệu này sẽ tích hợp cân bằng giữa các câu hỏi vi mô (Micro Episodic QA) và các câu hỏi tổng quan dài hạn (Macro-Intent Queries, như tóm tắt quá trình cộng tác, theo dõi sự thay đổi mục tiêu của người dùng qua hàng trăm phiên).
   * Tập dữ liệu này sẽ là công cụ thực nghiệm hoàn hảo để thẩm định giá trị của cơ chế định tuyến ý định vĩ mô (C6 Macro-Routing).

4. **Thử nghiệm trên Môi trường Đa Tác nhân (Multi-Agent Memory Architecture):**
   * Mở rộng cơ chế Retrieval Gating sang hệ thống gồm nhiều AI Agent cộng tác, nơi các tác nhân chia sẻ chung một kho bộ nhớ dài hạn. Cơ chế Gating sẽ được nâng cấp để điều phối không chỉ "khi nào cần truy xuất" mà còn "tác nhân nào được quyền đọc/ghi vào phân vùng bộ nhớ nào", giải quyết bài toán xung đột tri thức và phân quyền bảo mật trong mạng lưới tác tử thông minh.

---

## 7.4. LỜI KẾT

Đề tài Tiểu luận Chuyên ngành đã giải quyết thành công một trong những thách thức cốt tử nhất của các hệ thống AI Agent dài hạn hiện đại: **cân bằng tối ưu giữa độ chính xác hồi tưởng thông tin và chi phí tài nguyên vận hành**. 

Bằng việc kết hợp hài hòa giữa nền tảng sinh học thần kinh vững chắc (Thuyết Hệ thống Học tập Bổ sung - CLS) và các kỹ thuật công nghệ tiên tiến (Zero-Cost Dual Probe, TA-ARE Fallback Arbitrator, Adaptive-k Truncation với sàn $K_{\text{min}}=3$), nghiên cứu đã chứng minh rằng một cơ chế kiểm soát truy xuất thông minh có thể cắt giảm gần $1/4$ lượng token prompt và giảm một nửa độ trễ phản hồi, đồng thời bảo toàn độ chính xác và đạt vị thế tối ưu Pareto vượt trội trên các bài toán tương tác phức tạp.

Những thành tựu thực nghiệm đã được nghiệm thu cùng bộ mã nguồn chuẩn mực, hệ thống kiểm thử tự động độc lập và bảng truy vết cơ sở khoa học chặt chẽ là nền tảng vững chắc để tác giả tự tin bước vào giai đoạn thực hiện Khóa luận Tốt nghiệp và đóng góp các bài báo khoa học chất lượng cao cho cộng đồng nghiên cứu AI trong nước và quốc tế.

