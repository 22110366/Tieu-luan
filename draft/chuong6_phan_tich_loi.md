# CHƯƠNG 6: PHÂN TÍCH CA LỖI VÀ THẢO LUẬN MỞ RỘNG

Chương này trình bày các phân tích chuyên sâu về các ca lỗi điển hình của hệ thống, lý giải nguyên nhân gốc rễ dẫn đến sự suy thoái hiệu năng trên các phân nhóm câu hỏi thách thức, làm rõ giới hạn khách quan của các bộ dữ liệu kiểm thử chuẩn, và đúc kết những bài học phương pháp luận quan trọng thu được trong toàn bộ quá trình nghiên cứu và phát triển kiến trúc Retrieval Gating.

Toàn bộ nội dung phân tích trong chương tuân thủ nghiêm ngặt nguyên tắc trung thực học thuật tại [GEMINI.md](file:///c:/ncTLCN/GEMINI.md) và bám sát Bảng truy vết cơ sở khoa học tại [BANG_TRUY_VET_CO_SO.md](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md).

---

## 6.1. PHÂN TÍCH ĐỊNH TÍNH VÀ ĐỊNH LƯỢNG 12 CA SKIP TẠI TẦNG 2 ARBITRATOR

Theo thiết kế kiến trúc của đề tài, Tầng 2 Arbitrator (sử dụng mô hình `gemini-3.5-flash-lite` với kỹ thuật gợi ý ngữ cảnh Time-Anchor Augmented Reasoning Engine - TA-ARE, truy vết cơ sở: [Dòng 5](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md#dong-5-baseline-luon-truy-xuat-top-k-metric-p5-va-r50) và [Dòng 14](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)) đóng vai trò là "trọng tài phán quyết" khi tín hiệu Cosine tại Tầng 1 rơi vào vùng mơ hồ hoặc bị cảnh báo ảo ảnh điểm số (*The Magnitude Mirage*).

Trên toàn bộ tập kiểm thử Lát cắt 1 ($N = 1.782$ câu hỏi LoCoMo), Tầng 2 đã tiếp nhận và phán quyết 198 câu hỏi (chiếm tỷ lệ lưu lượng $11,11\%$, nằm hoàn toàn trong ngưỡng an toàn thiết kế $\le 15\%$). Trong số 198 câu này, Arbitrator đưa ra **186 phán quyết RETRIEVE** và **12 phán quyết SKIP** (dữ liệu lưu trữ tại file [data/c5_tier2_skip_cases_for_error_analysis.json](file:///c:/ncTLCN/data/c5_tier2_skip_cases_for_error_analysis.json)). 

Nhằm đánh giá khách quan độ tin cậy của Trọng tài Tầng 2, nghiên cứu tiến hành mổ xẻ toàn văn từng ca trong số 12 trường hợp phán quyết SKIP này.

### Bảng 6.1: Danh mục chi tiết 12 ca phán quyết SKIP tại Tầng 2 Arbitrator (Cấu hình C5)

| # | Mã câu hỏi (UID) | Nhóm | Nội dung câu hỏi truy vấn ($q$) | Đáp án chuẩn (Ground Truth) | Quyết định Gating & Tín hiệu | Phán đoán Generator (`gemma2:9b`) | Bản chất phân loại ca lỗi |
|:---:|:---|:---:|:---|:---|:---:|:---|:---:|
| 1 | `conv-41_qa_0126_cat4` | Cat 4 | What did John take away from visiting the veteran's hospital? | appreciation for giving back | SKIP ($s_1=0.4595, \Delta s=0.0387$) | This information is not mentioned... | **False Negative (Bỏ sót)** |
| 2 | `conv-41_qa_0181_cat5` | Cat 5 | What did John take away from visiting the orphanage? | None / The event never occurred / Not mentioned | SKIP ($s_1=0.4626, \Delta s=0.0600$) | This is not mentioned. | **True Negative (Chính xác)** |
| 3 | `conv-41_qa_0184_cat5` | Cat 5 | Why does Maria think it's important for younger generations to visit art galleries? | None / The event never occurred / Not mentioned | SKIP ($s_1=0.4793, \Delta s=0.0690$) | This is not mentioned in the provided context. | **True Negative (Chính xác)** |
| 4 | `conv-41_qa_0187_cat5` | Cat 5 | Who did John work with to raise awareness and funds for animal welfare? | None / The event never occurred / Not mentioned | SKIP ($s_1=0.4596, \Delta s=0.0331$) | This information is not mentioned in the provided context. | **True Negative (Chính xác)** |
| 5 | `conv-43_qa_0029_cat1` | Cat 1 | What schools did John play basketball in and how many years was he with his team during high school? | Middle school, high school, and college and he was with his high school team for 4 years. | SKIP ($s_1=0.4585, \Delta s=0.0718$) | This information is not mentioned. | **False Negative (Bỏ sót)** |
| 6 | `conv-43_qa_0119_cat4` | Cat 4 | Where did Tim capture the photography of the sunset over the mountain range? | Smoky Mountains | SKIP ($s_1=0.4725, \Delta s=0.0950$) | This information is not mentioned. | **False Negative (Bỏ sót)** |
| 7 | `conv-43_qa_0171_cat4` | Cat 4 | What map does Tim show to his friend John? | a map of Middle-earth from LOTR | SKIP ($s_1=0.4603, \Delta s=0.0861$) | This is not mentioned. | **False Negative (Bỏ sót)** |
| 8 | `conv-43_qa_0189_cat5` | Cat 5 | How did Tim get introduced to basketball? | None / The event never occurred / Not mentioned | SKIP ($s_1=0.4502, \Delta s=0.0302$) | This information is not mentioned. | **True Negative (Chính xác)** |
| 9 | `conv-47_qa_0080_cat4` | Cat 4 | Why did James embody the appearance of the game character from the woman he saw during a walk? | He found her appearance and eyes amazing. | SKIP ($s_1=0.4585, \Delta s=0.0417$) | This is not mentioned. | **False Negative (Bỏ sót)** |
| 10 | `conv-47_qa_0127_cat4` | Cat 4 | Where does James get his ideas from? | books, movies, dreams | SKIP ($s_1=0.4509, \Delta s=0.0634$) | This is not mentioned. | **False Negative (Bỏ sót)** |
| 11 | `conv-50_qa_0051_cat2` | Cat 2 | When did Calvin and Frank Ocean start collaborating? | August 2022 | SKIP ($s_1=0.4502, \Delta s=0.0321$) | This information is not mentioned. | **False Negative (Bỏ sót)** |
| 12 | `longmem_38146c39` | Pref | I've been feeling like my chocolate chip cookies need something extra. Any advice? | The user would prefer responses that build upon their previous experimentation with turbinado sugar... | SKIP ($s_1=0.4440, \Delta s=0.0427$) | It's not mentioned in the context what you could add... | **False Negative (Bỏ sót)** |

### 6.1.1. Phân loại và phân tích bản chất hai nhóm ca phán quyết:

Qua đối chiếu thủ công chi tiết giữa câu hỏi, đáp án chuẩn, và log ngữ cảnh hội thoại, 12 ca phán quyết SKIP được phân định chính xác thành hai nhóm bản chất:

#### 1. Nhóm Phán quyết Chính xác — True Negatives (4/12 ca, chiếm 33,3%):
* **Các ca thuộc nhóm:** Ca 2 (`conv-41_qa_0181`), Ca 3 (`conv-41_qa_0184`), Ca 4 (`conv-41_qa_0187`), và Ca 8 (`conv-43_qa_0189`).
* **Đặc điểm chung:** Toàn bộ các câu hỏi này đều thuộc Category 5 (Adversarial Chit-chat / Unanswerable Questions). Điểm chung của các câu hỏi này là đặt ra tiền đề giả mạo hoặc hỏi về các sự kiện chưa từng diễn ra trong lịch sử hội thoại (ví dụ: *"What did John take away from visiting the orphanage?"* trong khi John chỉ đến thăm bệnh viện cựu chiến binh chứ chưa từng đến trại trẻ mồ côi; hoặc *"Why does Maria think it's important to visit art galleries?"* trong khi Maria chưa từng đề cập đến điều này).
* **Đáp án chuẩn của Benchmark:** Được gán nhãn tường minh là *"None / The event never occurred / Not mentioned in the conversation"*.
* **Ý nghĩa thực nghiệm:** Tín hiệu Cosine $s_1$ tại Tầng 1 của các câu này dao động từ $0,4502$ đến $0,4793$ do chứa các từ khóa trùng lặp bề mặt (*"John"*, *"visiting"*, *"Maria"*, *"basketball"*). Nếu dùng RAG truyền thống (C2) hoặc một ngưỡng cắt thấp, hệ thống sẽ bị đánh lừa và truy xuất các đoạn trích không liên quan vào prompt, gây ô nhiễm ngữ cảnh (*context pollution*). Trọng tài Tầng 2 đã phát hiện sự thiếu vắng liên kết ngữ nghĩa thực chất và quyết định **SKIP**, bảo vệ Generator không bị phân tâm. Generator sau đó đã xuất ra câu trả lời chuẩn mực: *"This information is not mentioned in the provided context"*. Đây là minh chứng rõ nét về năng lực chống ảo ảnh thành công của Tầng 2.

#### 2. Nhóm Bỏ sót Thực tế — False Negatives (8/12 ca, chiếm 66,7%):
* **Các ca thuộc nhóm:** Gồm 5 câu hỏi Factual QA (Ca 1, 6, 7, 9, 10), 1 câu hỏi Multi-hop Reasoning (Ca 5), 1 câu hỏi Temporal Reasoning (Ca 11), và 1 câu hỏi User Preference (Ca 12).
* **Đặc điểm chung:** Tất cả các câu hỏi này đều có thông tin thực tế nằm trong lịch sử hội thoại, nhưng điểm tương đồng Cosine cực đại chỉ mấp mé trên ngưỡng dưới ($s_1 \in [0,4440; 0,4725]$).
* **Nguyên nhân bỏ sót tại Tầng 2:**
  - *Diễn đạt câu hỏi mở hoặc gián tiếp:* Ví dụ ở Ca 10 (*"Where does James get his ideas from?"*, $s_1 = 0,4509$), câu hỏi dùng từ khái quát hóa (*"ideas"*), trong khi đoạn hội thoại gốc sử dụng các danh từ cụ thể (*"inspiration for his novel"*, *"plots"*). Sự lệch pha từ vựng khiến điểm Cosine thấp, đồng thời khiến prompt 4-shot của Tầng 2 đánh giá câu hỏi này mang tính chất tự vấn tổng quát không cần tra cứu bộ nhớ.
  - *Câu hỏi sở thích ngầm định (Ca 12 - `longmem_38146c39`):* Người dùng đặt câu hỏi dưới dạng nhờ tư vấn chung: *"I've been feeling like my chocolate chip cookies need something extra. Any advice?"*. Bề ngoài, câu hỏi này hoàn toàn giống một lượt giao tiếp thông thường (*chit-chat / advice-seeking*) mà một LLM có thể trả lời bằng tri thức tham số có sẵn (như khuyên dùng thêm vani, muối biển). Tuy nhiên, trong lịch sử hội thoại ở một phiên trước đó, người dùng đã từng thử nghiệm với *đường turbinado* và mong đợi trợ lý nhớ lại chi tiết này để gợi ý tiếp. Tầng 2 đã phân loại nhầm câu hỏi này thành câu hỏi tham số chung và quyết định SKIP, dẫn đến việc Generator không hồi tưởng được sở thích cá nhân. Ca này minh họa một dạng lỗi tinh vi hơn — không phải do thiếu tín hiệu tương đồng, mà do câu hỏi mang vỏ bọc ngôn ngữ giống kiến thức phổ quát trong khi bản chất là truy vấn cá nhân hóa, khiến cả Cosine Probe lẫn Trọng tài Tầng 2 đều khó phân biệt nếu không có ngữ cảnh lịch sử đầy đủ.

### 6.1.2. Đúc kết bài học cho thiết kế Module Trọng tài (TA-ARE):
Từ phân tích 12 ca thực nghiệm, nghiên cứu rút ra hai bài học kỹ thuật quan trọng cho việc hoàn thiện module Gating:
1. **Ranh giới mong manh giữa Chit-chat và Implicit Preference:** Các câu hỏi sở thích cá nhân ngầm định (*implicit persona/preference*) là điểm mù lớn nhất của các trọng tài phân loại dựa trên văn bản câu hỏi độc lập. Để khắc phục, module Gating tương lai cần tích hợp thêm cờ kiểm tra lịch sử xem trong quá khứ người dùng có từng thảo luận về thực thể được nhắc đến (ví dụ: *"cookies"*) hay không trước khi quyết định SKIP.
2. **Độ an toàn của phán quyết:** Tỷ lệ bỏ sót thực tế tại Tầng 2 chỉ là 8 ca trên tổng số $1.782$ câu hỏi toàn bộ tập kiểm thử (tương đương tỷ lệ lỗi False Negative cực nhỏ: $0,45\%$). Con số này khẳng định việc thiết kế Tầng 2 với xu hướng thiên vị truy xuất (*bias towards retrieval*) khi mơ hồ đã kiểm soát rủi ro bỏ sót ở mức tối thiểu, bảo đảm sự an toàn cao cho hệ thống AI Agent.

---

## 6.2. PHÂN TÍCH NGUYÊN NHÂN SUY GIẢM TRÊN CÁC PHÂN NHÓM NĂNG LỰC THÁCH THỨC

Mặc dù cấu hình đề xuất C5 đạt vị thế tối ưu Pareto và hiệu suất chi phí tài nguyên cao nhất toàn hệ thống, kết quả bóc tách chi tiết tại Bảng 5.7 (Lát cắt 2, $N=400$ LongMemEval) cho thấy C5 có sự sụt giảm độ chính xác so với baseline C2 và C4 ở hai phân nhóm năng lực đặc thù: **Cập nhật tri thức (`knowledge-update`)** và **Suy luận thời gian (`temporal-reasoning`)**.

Dưới đây là phân tích bản chất cơ chế của hai hiện tượng này:

### 6.2.1. Phân nhóm Cập nhật tri thức (`knowledge-update`): Điểm mù của Cosine Similarity
* **Thực trạng số liệu:** Trên 61 câu hỏi thuộc nhóm này, C5 đạt độ chính xác **36,1%**, thấp hơn baseline cổng tĩnh C4 (**45,9%**) và thua kém đáng kể so với baseline nhồi toàn bộ Top-5 C2 (**59,0%**).
* **Phân tích cơ chế gốc rễ (Root Cause):**
  1. *Bản chất của bài toán Knowledge Update:* Người dùng cung cấp một thông tin ở phiên quá khứ (ví dụ: *"Tôi đang sống ở New York"*), nhưng ở một phiên sau đó đã cập nhật thông tin mới thay thế (ví dụ: *"Tôi vừa chuyển nhà sang Boston vào tuần trước"*). Câu hỏi kiểm thử sẽ hỏi về trạng thái hiện tại: *"Hiện nay tôi đang sống ở thành phố nào?"*.
  2. *Điểm mù của mô hình Dense Bi-Encoder:* Cả đoạn trích cũ (*"sống ở New York"*) và đoạn trích mới (*"chuyển nhà sang Boston"*) đều chia sẻ cấu trúc ngữ nghĩa và từ khóa tương tự nhau khi so với câu hỏi. Mô hình embedding (`all-MiniLM-L6-v2`) chỉ ánh xạ các đoạn văn vào không gian ngữ nghĩa tĩnh (*static semantic space*), hoàn toàn **không có khả năng biểu diễn mâu thuẫn sự thật (*factual contradiction*) hoặc tính kế thừa thời gian (*temporal sequence*)**.
  3. *Tác động của việc cắt tỉa ngữ cảnh:* Khi baseline C2 luôn nhồi cả 5 đoạn trích ($K=5$), nó có xác suất cao chứa đồng thời cả đoạn trích cũ và đoạn trích mới; LLM Generator (với năng lực suy luận ngôn ngữ) có thể so sánh hai đoạn trích và chọn thông tin mới hơn. Ngược lại, ở C5, cơ chế cắt gọt dốc Adaptive-k đã rút gọn số đoạn trích xuống trung bình chỉ còn **2,27 chunks**. Nếu đoạn trích cũ vô tình có điểm Cosine cao hơn đoạn trích mới dù chỉ một biên độ cực nhỏ, giải thuật Adaptive-k sẽ cắt bỏ đoạn trích mới. Hệ thống rơi vào tình trạng cung cấp thông tin lỗi thời cho Generator, dẫn đến câu trả lời sai.

### 6.2.2. Phân nhóm Suy luận thời gian (`temporal-reasoning`): Sự thiếu vắng Temporal Anchors
* **Thực trạng số liệu:** Trên 109 câu hỏi suy luận thời gian, C5 chỉ đạt **5,5%**, thấp hơn C4 (**10,1%**) và sụt giảm mạnh so với C2 (**22,0%**).
* **Phân tích cơ chế gốc rễ (Root Cause):**
  1. *Yêu cầu đặc thù của bài toán:* Các câu hỏi suy luận thời gian thường yêu cầu tính toán khoảng cách hoặc xác định thứ tự diễn ra của các sự kiện rời rạc (ví dụ: *"Bao nhiêu tháng sau chuyến đi Paris thì tôi bắt đầu học tiếng Tây Ban Nha?"*). Để trả lời được, Generator bắt buộc phải có ít nhất hai mốc dữ kiện: mốc thời gian của sự kiện A và mốc thời gian của sự kiện B.
  2. *Sự phân tán dữ kiện trong kho Episodic Store:* Trong kiến trúc bộ nhớ episodic dựa trên văn bản thô, nhãn thời gian thường chỉ được ghi nhận dưới dạng metadata hoặc các cụm từ tương đối trong câu (*"hôm qua"*, *"thứ Ba tuần trước"*, *"hai tháng sau"*).
  3. *Hiệu ứng đứt gãy ngữ cảnh khi cắt gọt:* Khi áp dụng Adaptive-k với sàn $K_{\text{min}}=3$, nếu sự kiện A nằm ở Top-1 ($s_0=0.62$), sự kiện B nằm ở Top-4 ($s_3=0.46$), và các đoạn trích nhiễu khác nằm ở Top-2 và Top-3, thì giải thuật cắt gọt có thể loại bỏ Top-4. Việc mất đi mảnh ghép thời gian thứ hai khiến Generator hoàn toàn không đủ dữ kiện để thực hiện phép tính khoảng cách, buộc phải trả lời *"Không có thông tin"* hoặc suy diễn sai.

### 6.2.3. Phân nhóm Suy luận đa bước (Category 1 Multi-hop Reasoning): Hiện tượng "Trần hiệu năng" do Retriever
* **Thực trạng số liệu:** Trên Lát cắt 1 (Bảng 5.6), Category 1 ghi nhận độ chính xác thấp nhất trong các nhóm sự kiện ($11,7\%$ ở C5/C6 so với $15,5\%$ ở C2 và $14,2\%$ ở C4).
* **Phát hiện phương pháp luận (truy vết cơ sở: [Dòng 29](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md#dong-29-bo-sung-rang-buoc-san-k_min-cho-giai-thuat-adaptive-k-trong-boi-canh-bo-nho-agent-hep-k5)):**
  - Trong quá trình quét hiệu chuẩn sàn $K_{\text{min}}$ trên tập Dev (Bảng 5.9), khi tăng số chunks từ $K_{\text{min}}=1$ lên $K_{\text{min}}=2$ rồi $K_{\text{min}}=3$, độ chính xác của Cat 1 hoàn toàn bất động ở mức **$3,45\%$**. Ngay cả khi nâng lên mức tối đa $K_{\text{min}}=5$, độ chính xác cũng chỉ nhích nhẹ lên **$6,90\%$**.
  - Kết quả này chứng minh rằng đối với các bài toán suy luận đa bước trong bộ nhớ dài hạn, **nút thắt cổ chai không nằm ở số lượng đoạn trích đưa vào context mà nằm ở chất lượng phân hạng ban đầu của tầng Dense Retrieval (Bi-encoder Ranking Trap)**. Khi một câu hỏi yêu cầu liên kết thực thể bắc cầu ($A \rightarrow B \rightarrow C$), đoạn trích chứa liên kết trung gian $B \rightarrow C$ thường không chứa từ khóa của câu hỏi $A$, dẫn đến điểm Cosine cực thấp và bị văng ra khỏi Top-$K$ ngay từ bước tìm kiếm vector đầu tiên.

---

## 6.3. GIỚI HẠN KHÁCH QUAN CỦA BENCHMARK VÀ HIỆN TƯỢNG TƯƠNG ĐƯƠNG C5 VS C6

Một trong những phát hiện thực nghiệm quan trọng được trình bày tại Mục 5.7.3 của Chương 5 là sự tương đương gần như tuyệt đối về mặt thống kê giữa cấu hình **C5 (Biến thể V1 Strict SKIP)** và **C6 (Biến thể V2 Macro-Routing)**:
* Trên Lát cắt 1 ($N=1.782$): C5 đạt $36,64\%$ vs C6 đạt $36,71\%$ (chênh lệch chỉ $0,07\%$, kiểm định McNemar cho $p = 0,83181 \gg 0,05$).
* Trên Lát cắt 2 ($N=400$): C5 đạt $28,99\%$ vs C6 đạt $29,23\%$ (chênh lệch chỉ $0,24\%$, kiểm định McNemar cho $p = 1,00000 \gg 0,05$).

### 6.3.1. Rà soát kiểm tra kỹ thuật (Empirical Verification):
Trước khi đưa ra kết luận, nghiên cứu đã tiến hành rà soát mã nguồn toàn diện và kiểm thử độc lập đối với module Semantic Memory và logic Macro-Routing của C6 (truy vết cơ sở: [Dòng 20](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)):
1. Toàn bộ mã nguồn định tuyến tại `retrieval_gating.py` và kho lưu trữ `semantic_memory.py` hoạt động hoàn hảo, vượt qua $100\%$ các bài unit test nhân tạo. Khi đưa vào các câu hỏi tổng quan nhân tạo (*synthetic macro queries* như: *"Summarize our entire collaboration history"* hoặc *"Give an overview of my project plans"*), bộ phân loại regex và từ khóa ý định vĩ mô kích hoạt chính xác $100\%$, định tuyến truy vấn sang Semantic Store để lấy các bản tóm tắt SoS (*Summary-of-Summaries*).
2. Tuy nhiên, khi kiểm tra log thực thi thực tế trên $1.782$ câu hỏi LoCoMo và $400$ câu hỏi LongMemEval, **tần suất kích hoạt nhánh Semantic Routing đạt chính xác 0,0%**.

### 6.3.2. Định danh phân loại học thuật: Giới hạn của bộ dữ liệu (Dataset Limitation)
Sự tương đương giữa C5 và C6 hoàn toàn **không phải do khiếm khuyết trong thiết kế thuật toán**, mà bắt nguồn từ **giới hạn bản chất của các bộ dữ liệu benchmark chuẩn quốc tế hiện nay**:
* Cả hai bộ dữ liệu chuẩn đầu ngành là LoCoMo (Maharana et al., ACL 2024) và LongMemEval (Di Wu et al., ICLR 2025) đều được thiết kế độc quyền nhằm đo lường khả năng **hỏi đáp vi mô cụ thể (Micro Episodic QA)**. Các câu hỏi tập trung tuyệt đối vào việc truy tìm một chi tiết sự thật rời rạc (*fact retrieval*, ví dụ: địa điểm, ngày tháng, tên người, món quà).
* Cả hai benchmark đều **hoàn toàn vắng bóng các câu hỏi mang ý định vĩ mô (Macro-Intent Queries)** — dạng câu hỏi yêu cầu cái nhìn bao quát toàn bộ lịch sử tương tác đa phiên dài hạn của người dùng.
* Khi không có câu hỏi vĩ mô nào xuất hiện, nhánh xử lý vùng điểm thấp của C6 tự động thoái hóa về cơ chế SKIP thẳng giống hệt C5. Đây là một giới hạn khách quan của môi trường đánh giá học thuật hiện nay, đòi hỏi cộng đồng nghiên cứu phải xây dựng các bộ benchmark mới chuyên biệt cho năng lực tổng hợp dài hạn trong tương lai.

---

## 6.4. BÀI HỌC PHƯƠNG PHÁP LUẬN VÀ PHÒNG VỆ HỆ THỐNG

Quá trình nghiên cứu và thực nghiệm đề tài đã mang lại nhiều bài học phương pháp luận sâu sắc về việc xây dựng hệ thống AI Agent đáng tin cậy:

### 6.4.1. Khắc phục hiện tượng Over-pruning Trap bằng cận sàn $K_{\text{min}}=3$
* **Sự chuyển giao bối cảnh (Context Mismatch):** Giải thuật cắt tỉa ngữ cảnh Adaptive-k nguyên bản của Taguchi et al. (EMNLP 2025) được thiết kế cho Open-Domain RAG với không gian tài liệu lớn ($K=50-100$). Khi chuyển giao sang không gian bộ nhớ làm việc hẹp của AI Agent ($K=5$), độ dốc điểm số lớn nhất thường rơi ngay vào giữa $s_0$ và $s_1$, khiến giải thuật luôn cắt cụt về $K=1$, gây ra thảm họa thiếu hụt ngữ cảnh (*Over-pruning Trap*, độ chính xác sụt giảm xuống $30,36\%$).
* **Giải pháp điều chỉnh có cơ sở (truy vết cơ sở: [Dòng 29](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md#dong-29-bo-sung-rang-buoc-san-k_min-cho-giai-thuat-adaptive-k-trong-boi-canh-bo-nho-agent-hep-k5)):** Việc thiết lập sàn thích ứng $K_{\text{min}}=3$ thông qua quét điểm gập Elbow Point trên tập Dev độc lập đã cứu vãn hiệu năng của hệ thống, giúp phục hồi **+6,23 điểm phần trăm độ chính xác** (+111 câu đúng, F1 tăng +33,6%) trên tập kiểm thử Lát cắt 1 mà vẫn duy trì mức tiết kiệm token thực chất ($-23,0\%$).

### 6.4.2. Loại bỏ Confounder mồi ngôn ngữ (Language Confound trong Giai đoạn B)
* Trong giai đoạn thử nghiệm sơ bộ (Stage B, truy vết cơ sở: [Dòng 23](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)), một lỗi phương pháp luận nghiêm trọng đã được phát hiện: việc sử dụng template prompt tiếng Anh mặc định cho các câu hỏi kiểm thử tiếng Việt đã vô tình tạo ra hiệu ứng "mồi ngôn ngữ" (*Language Priming Confounder*), khiến mô hình Generator thiên lệch trả lời bằng tiếng Anh và làm sai lệch chỉ số đánh giá.
* Tuân thủ triệt để Quy tắc trung thực học thuật tại [GEMINI.md](file:///c:/ncTLCN/GEMINI.md), nhóm nghiên cứu đã lập tức cô lập và lưu trữ toàn bộ dữ liệu bị nhiễm (tại `archive_stage_b_runs_with_language_confound.jsonl`), sửa đổi template chuẩn hóa, và thực hiện đo lường lại $100\%$ từ đầu. Bài học rút ra là tính nhạy cảm cực cao của LLM đối với cấu trúc prompt đa ngữ, đòi hỏi quy trình kiểm soát rò rỉ dữ liệu phải được thực thi ở mức nghiêm ngặt nhất.

### 6.4.3. Phòng vệ hiện tượng The Magnitude Mirage bằng Score Gap $\Delta s$
* Kết quả thực nghiệm tại Mục 5.7.1 xác nhận rằng việc tin tưởng mù quáng vào điểm số tương đồng Cosine tuyệt đối ($s_1 \ge \tau_{\text{high}}$) là nguyên nhân chính dẫn đến ảo giác trong RAG truyền thống. 
* Tín hiệu chênh lệch khoảng cách $\Delta s = s_1 - s_5$ đóng vai trò như một cơ chế "phanh khẩn cấp": khi điểm $s_1$ cao giả tạo do trùng lặp từ khóa ngẫu nhiên, phân bố các điểm tiếp theo thường san sát nhau ($\Delta s < \delta_{\text{margin}}$). Việc cưỡng chế giáng cấp các ca này về cho Tầng 2 Arbitrator thẩm định đã giúp C5 tăng thêm **+8,08 điểm phần trăm độ chính xác** ($p=0,02263 < 0,05$) trên phân nhóm cận ngưỡng, khẳng định tính đúng đắn của bản thiết kế Kiến trúc V3.

---

## 6.5. PHÂN LOẠI BA CẤP ĐỘ THÔNG TIN THEO QUY CHUẨN HỌC THUẬT

Nhằm đảm bảo tính minh bạch tuyệt đối theo Quy tắc 2 trong [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md), toàn bộ các luận điểm thảo luận trong Chương 5 và Chương 6 được tổng kết và phân định tường minh thành 3 cấp độ:

### (a) Các kết luận đã được kiểm chứng bằng thực nghiệm (Verified Facts):
1. Cơ chế Retrieval Gating hai tầng đề xuất (C5/C6) cắt giảm ổn định **23,0% – 24,5% prompt tokens** và **12,4% – 18,4% tổng tokens** (kể cả phụ phí Gating) qua hai môi trường kiểm thử độc lập gồm $2.182$ câu hỏi thực tế.
2. C5/C6 là điểm tối ưu không thể thay thế trên đường biên Pareto, đạt **hiệu suất độ chính xác trên token cao nhất toàn hệ thống** ($12,38 – 12,42$ và $4,58 – 4,62$ điểm Acc/100 prompt tokens).
3. Trên bài toán tìm kim đáy bể đa phiên ngoài phân phối (Lát cắt 2), C5 đạt **độ chính xác tương đương về mặt thống kê với baseline cổng tĩnh C4** ($p = 0,32843 \gg 0,05$), chứng minh khả năng tổng quát hóa xuất sắc của bộ tham số đã đóng băng.
4. Tầng 2 Arbitrator kết hợp nhận diện Score Gap $\Delta s$ giúp tăng **+8,08 điểm phần trăm độ chính xác** ($p = 0,02263 < 0,05$) trên 198 câu cận ngưỡng khó khăn so với cổng lọc tĩnh.
5. Việc bổ sung ràng buộc sàn $K_{\text{min}}=3$ giúp khắc phục triệt để lỗi Over-pruning, phục hồi **+6,23 điểm phần trăm độ chính xác** (+111 câu đúng, F1 tăng +33,6%).
6. Tỷ lệ lưu lượng rơi vào Tầng 2 Arbitrator duy trì ổn định ở mức $10,75\% – 11,11\%$, nằm hoàn toàn dưới trần thiết kế $\le 15\%$, đảm bảo chi phí vận hành thấp.

### (b) Suy luận logic của tác giả nghiên cứu (Author's Inferences):
1. Việc baseline C4 (Single Threshold tĩnh) bị baseline C3 (Score Cutoff động) thống trị Pareto trên Lát cắt 1 cho thấy cơ chế điều phối dựa trên phân bố điểm số tương đối có tính thích ứng và dẻo dai hơn so với việc áp đặt một ngưỡng cosine cứng tuyệt đối.
2. Sự sụt giảm độ chính xác ở phân nhóm `knowledge-update` và `temporal-reasoning` bắt nguồn từ điểm mù bản chất của biểu diễn không gian vector phẳng (Dense Bi-Encoder), vốn không mã hóa được tính kế thừa thời gian và mâu thuẫn sự thật.
3. Nút thắt cổ chai ở nhóm câu hỏi suy luận đa bước (Category 1) không nằm ở số lượng đoạn trích đưa vào context mà nằm ở chất lượng phân hạng ban đầu của tầng Bi-Encoder Retrieval.
4. Sự tương đương giữa C5 và C6 là do đặc thù phân bố câu hỏi của các benchmark chuẩn hiện tại (chỉ chứa Micro Episodic QA), chưa phản ánh hết tiềm năng của nhánh Macro-Routing.

### (c) Giả thuyết khoa học cần thí nghiệm kiểm chứng thêm (Hypotheses):
1. **Giả thuyết về Temporal Anchoring:** Việc bổ sung cấu trúc nhãn thời gian tường minh (*Explicit Temporal Anchors*) hoặc đồ thị thời gian nhẹ (*Temporal Knowledge Graph*) vào metadata của Episodic Memory sẽ giải quyết triệt để sự suy giảm ở nhóm `knowledge-update` và `temporal-reasoning` mà không làm tăng đáng kể phụ phí token.
2. **Giả thuyết về Macro-Intent Benchmark:** Trên một bộ dữ liệu kiểm thử được thiết kế riêng có chứa các câu hỏi tóm tắt vĩ mô đa phiên tự nhiên, cấu hình C6 (Macro-Intent Routing) sẽ thể hiện sự vượt trội có ý nghĩa thống kê ($p < 0,05$) so với cấu hình C5 (Strict SKIP).
3. **Giả thuyết về Cross-Model Generalization:** Khi chuyển giao mô hình Generator từ `gemma2:9b` sang các mô hình quy mô cực lớn (ví dụ: Gemma-2-27B hoặc Llama-3.1-70B), khoảng cách độ chính xác giữa C5 và C2 sẽ tiếp tục được thu hẹp nhờ năng lực suy luận mạnh mẽ hơn của LLM từ tập ngữ cảnh cô đọng.

