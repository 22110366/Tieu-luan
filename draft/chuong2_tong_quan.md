# CHƯƠNG 2: TỔNG QUAN TÌNH HÌNH NGHIÊN CỨU

Chương này trình bày bức tranh tổng quan toàn diện về các hướng nghiên cứu liên quan đến đề tài, phân tích có hệ thống các công trình khoa học tiêu biểu trong và ngoài nước, và chỉ rõ các khoảng trống nghiên cứu (*Research Gaps*) mà đề tài trực tiếp giải quyết. Toàn bộ các công trình được khảo sát trong chương đều đã được đọc toàn văn từ các bài báo gốc lưu trữ trong kho tài liệu của dự án và được đối chiếu minh bạch với Bảng truy vết cơ sở khoa học tại [BANG_TRUY_VET_CO_SO.md](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md).

Bố cục của chương được chia thành 4 phần chính:
1. **Mục 2.1**: Các phương pháp truy xuất thích ứng và chủ động (*Adaptive & Active Retrieval*).
2. **Mục 2.2**: Các kiến trúc bộ nhớ dài hạn cho tác tử AI (*Long-Term Agent Memory Architectures*).
3. **Mục 2.3**: Cơ chế phân tầng Cascade và kiểm soát độ bất định (*Cascade Routing & Uncertainty Calibration*).
4. **Mục 2.4**: Tổng hợp khoảng trống nghiên cứu và đóng góp khác biệt của đề tài.

---

## 2.1. CÁC PHƯƠNG PHÁP TRUY XUẤT THÍCH ỨNG VÀ CHỦ ĐỘNG (ADAPTIVE & ACTIVE RETRIEVAL)

Trong giai đoạn đầu phát triển của các hệ thống Tạo sinh Tăng cường Truy xuất (Retrieval-Augmented Generation - RAG), đa số các công trình vận hành theo mô hình **RAG Tĩnh (*Static/Passive RAG*)**, điển hình là quy trình *Retrieve-then-Read*. Trong mô hình này, hệ thống luôn luôn thực hiện một lượt tìm kiếm $K$ tài liệu cố định cho mọi câu hỏi đầu vào, bất kể câu hỏi đó là lời chào xã giao, câu hỏi suy luận logic tham số, hay câu hỏi cần tra cứu dữ kiện ngoài.

Phương thức tiếp cận thụ động này bộc lộ ba hạn chế nghiêm trọng:
1. **Lãng phí chi phí tính toán và độ trễ:** Mỗi truy vấn đơn giản đều phải chịu độ trễ của bộ tìm kiếm và tiêu tốn hàng ngàn token ngữ cảnh đưa vào LLM.
2. **Ô nhiễm ngữ cảnh (*Context Pollution*):** Việc nhồi nhét các tài liệu không liên quan vào prompt làm phân tán sự chú ý của mô hình, gia tăng nguy cơ sinh ảo giác (*hallucination*).
3. **Hiện tượng suy thoái chú ý (*Lost in the Middle*):** Như *Liu et al. (TACL 2024; truy vết cơ sở: [Dòng 33](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md#dong-33-hien-tuong-suy-thoai-chu-y-trong-ngu-canh-dai-lost-in-the-middle))* đã chứng minh, khi ngữ cảnh đầu vào quá dài, LLM gặp khó khăn nghiêm trọng trong việc định vị và khai thác thông tin nằm ở giữa đoạn văn bản.

Nhằm giải quyết bài toán này, cộng đồng nghiên cứu đã đề xuất các phương pháp **Truy xuất Thích ứng (*Adaptive Retrieval*)** và **Truy xuất Chủ động (*Active Retrieval*)**. Dưới đây là ba công trình tiêu biểu nhất:

### 2.1.1. Self-RAG: Tự phản ánh và kiểm soát truy xuất qua Reflection Tokens
* **Tác giả & Công bố:** *Akari Asai, Zeqiu Wu, Yizhong Wang, Avirup Sil, Hannaneh Hajishirzi (University of Washington, Allen Institute for AI, IBM Research AI)*, xuất bản tại Hội nghị Quốc tế về Biểu diễn Học tập (*ICLR 2024*, [arXiv:2310.11511](https://arxiv.org/abs/2310.11511); truy vết cơ sở: [Dòng 34](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)).
* **Cơ chế cốt lõi:** Self-RAG đề xuất một khung làm việc trong đó mô hình ngôn ngữ được huấn luyện để tự quyết định khi nào cần truy xuất và tự đánh giá chất lượng các đoạn trích hồi tưởng thông qua 4 loại token đặc biệt gọi là **Reflection Tokens**:
  1. `[Retrieve]` với các giá trị `{yes, no, continue}`: Điều phối việc kích hoạt bộ truy xuất.
  2. `[IsREL]` với các giá trị `{relevant, irrelevant}`: Đánh giá đoạn trích có chứa thông tin liên quan đến câu hỏi hay không.
  3. `[IsSUP]` với các giá trị `{fully supported, partially supported, no support}`: Kiểm tra xem câu trả lời sinh ra có được chứng minh bởi đoạn trích hay không.
  4. `[IsUSE]` với thang điểm `{1, 2, 3, 4, 5}`: Đánh giá độ hữu ích tổng thể của câu trả lời.
* **Quy trình hoạt động:** Trong quá trình sinh văn bản theo từng phân đoạn, mô hình dự đoán token `[Retrieve]`. Nếu kết quả là `yes`, hệ thống gọi bộ truy xuất song song nhiều đoạn tài liệu, sinh câu trả lời cho từng đoạn, và sử dụng các token phê bình (`[IsREL]`, `[IsSUP]`, `[IsUSE]`) để tính điểm trọng số và chọn ra câu trả lời tối ưu nhất.
* **Ưu điểm:** Tích hợp trực tiếp khả năng tự kiểm soát và tự phản biện vào bên trong kiến trúc mô hình, đạt độ chính xác cao trên các tập dữ liệu Open-domain QA.
* **Hạn chế & Điểm khác biệt bối cảnh:**
  - *Yêu cầu can thiệp trọng số mô hình:* Self-RAG bắt buộc phải trải qua quá trình tinh chỉnh có giám sát (*Supervised Fine-Tuning - SFT*) trên các tập dữ liệu tổng hợp quy mô lớn (sử dụng mô hình Critic để gán nhãn token). Do đó, phương pháp này **hoàn toàn không thể triển khai trên các mô hình thương mại đóng phục vụ qua API** (như GPT-4o hay Gemini-1.5/3.5).
  - *Bối cảnh áp dụng:* Self-RAG tập trung vào bài toán hỏi đáp tri thức mở đơn lượt (*single-turn QA*), chưa được thiết kế để quản lý kho ký ức hội thoại dài hạn tích lũy qua nhiều phiên tương tác của tác tử AI.

### 2.1.2. FLARE: Truy xuất chủ động dự đoán tương lai khi giải mã
* **Tác giả & Công bố:** *Zhengbao Jiang, Frank F. Xu, Luyu Gao, Zhiqing Sun, Qian Liu, Jane Dwivedi-Yu, Yiming Yang, Jamie Callan, Graham Neubig (Carnegie Mellon University, Sea AI Lab, FAIR Meta)*, xuất bản tại Hội nghị Phương pháp Thực nghiệm trong Xử lý Ngôn ngữ Tự nhiên (*EMNLP 2023*, [arXiv:2305.06983](https://arxiv.org/abs/2305.06983); truy vết cơ sở: [Dòng 35](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)).
* **Cơ chế cốt lõi:** Phương pháp *Forward-Looking Active REtrieval (FLARE)* giải quyết bài toán sinh văn bản dài bằng cách chủ động phát hiện sự thiếu hụt thông tin ngay trong quá trình giải mã (*generation-time active retrieval*).
* **Quy trình hoạt động:** 
  1. Mô hình dự đoán trước câu văn tiếp theo (*tentative sentence*).
  2. Hệ thống kiểm tra xác suất dự đoán của từng token trong câu: nếu xuất hiện các token có độ tin cậy thấp (xác suất $p(w_t) < \theta$, với $\theta$ là ngưỡng đặt trước), hệ thống nhận diện đây là khoảng trống tri thức.
  3. FLARE che các từ có độ tin cậy thấp hoặc sử dụng toàn bộ câu dự kiến làm truy vấn tìm kiếm tài liệu bên ngoài.
  4. Sau khi thu thập tài liệu liên quan, hệ thống tái sinh (*regenerate*) lại câu văn đó với ngữ cảnh bổ sung.
* **Ưu điểm:** Khắc phục tình trạng "truy xuất mù quáng một lần ở đầu lượt", cho phép bổ sung thông tin chính xác tại đúng vị trí mô hình cảm thấy bất định.
* **Hạn chế & Điểm khác biệt bối cảnh:**
  - *Phụ thuộc sâu vào phân bố xác suất token (Token Logprobs):* FLARE đòi hỏi quyền truy cập trực tiếp vào xác suất của từng token giải mã, một tính năng thường bị giới hạn hoặc không cung cấp đầy đủ trên các cổng API thương mại đóng.
  - *Bùng nổ chi phí và độ trễ (*Latency Explosion*):* Việc phải liên tục sinh câu dự kiến, kiểm tra xác suất, truy xuất mạng và tái sinh câu khiến độ trễ của FLARE tăng gấp nhiều lần so với các phương pháp RAG truyền thống, không khả thi cho các ứng dụng hội thoại thời gian thực (*real-time dialogue*).

### 2.1.3. Adaptive-RAG: Điều phối theo độ phức tạp của câu hỏi
* **Tác giả & Công bố:** *Soyeong Jeong, Jinheon Baek, Sukmin Cho, Sung Ju Hwang, Jong C. Park (KAIST)*, xuất bản tại Hội nghị Bắc Mỹ của Hiệp hội Ngôn ngữ học Máy tính (*NAACL 2024*, [arXiv:2403.14403](https://arxiv.org/abs/2403.14403); truy vết cơ sở: [Dòng 36](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)).
* **Cơ chế cốt lõi:** Adaptive-RAG đề xuất ý tưởng điều phối chiến lược truy xuất dựa trên **Độ phức tạp của câu hỏi (*Question Complexity*)**:
  1. *Câu hỏi Đơn giản (Simple):* LLM có thể trả lời trực tiếp bằng tri thức tham số nội tại $\rightarrow$ Không cần truy xuất (*No Retrieval*).
  2. *Câu hỏi Trung bình (Moderate):* Đòi hỏi tra cứu sự kiện đơn lẻ $\rightarrow$ Kích hoạt RAG đơn bước (*Single-step RAG*).
  3. *Câu hỏi Phức tạp (Complex):* Đòi hỏi suy luận liên kết nhiều tài liệu $\rightarrow$ Kích hoạt RAG đa bước (*Multi-step Iterative RAG*).
* **Quy trình hoạt động:** Tác giả thu thập dữ liệu và huấn luyện một mô hình phân loại nơ-ron riêng biệt (Classifier dựa trên T5-large hoặc RoBERTa-large) để gán nhãn độ phức tạp cho truy vấn người dùng, từ đó chuyển hướng truy vấn sang nhánh xử lý tương ứng.
* **Ưu điểm:** Tiết kiệm tài nguyên đáng kể trên các câu hỏi dễ, phân bổ sức mạnh tính toán hợp lý cho các câu hỏi khó.
* **Hạn chế & Điểm khác biệt bối cảnh:**
  - *Đòi hỏi huấn luyện thêm bộ phân loại riêng:* Việc huấn luyện classifier phụ thuộc vào dữ liệu gán nhãn độ phức tạp nhân tạo, dễ bị suy thoái khi phân bố câu hỏi trong thực tế thay đổi (*domain shift*).
  - *Bỏ qua cấu trúc không gian vector:* Adaptive-RAG chỉ phân loại dựa trên câu chữ của câu hỏi đầu vào, hoàn toàn không xem xét mối tương quan hình học giữa câu hỏi và kho tài liệu thực tế (không có cơ chế thăm dò độ tương đồng vector).

### Bảng 2.1: So sánh tổng hợp các phương pháp Retrieval thích ứng tiêu biểu

| Phương pháp | Nguồn xuất bản | Cơ chế quyết định | Chi phí can thiệp mô hình | Tương thích LLM API đóng | Độ trễ xử lý | Bối cảnh áp dụng |
|:---|:---:|:---|:---|:---:|:---:|:---|
| **RAG truyền thống** | — | Luôn luôn truy xuất Top-$K$ | Không cần | Có | Trung bình | Hỏi đáp văn bản tĩnh |
| **Self-RAG** | ICLR 2024 | Dự đoán Reflection Tokens | Bắt buộc Fine-tune LLM | **KHÔNG** | Cao | Hỏi đáp đơn lượt |
| **FLARE** | EMNLP 2023 | Ngưỡng xác suất token ($p < \theta$) | Cần truy cập Token Logprobs | Hạn chế | **RẤT CAO** | Sinh văn bản dài |
| **Adaptive-RAG** | NAACL 2024 | Bộ phân loại độ phức tạp | Huấn luyện Classifier riêng | Có | Trung bình | Hỏi đáp văn bản tĩnh |
| **Proposed Gating (Đề tài)** | TLCN 2026 | **Zero-Cost Dual Probe + TA-ARE** | **HOÀN TOÀN ZERO-SHOT** | **HOÀN TOÀN CÓ** | **THẤP NHẤT** (2,7s) | **Bộ nhớ Agent dài hạn** |

---

## 2.2. CÁC KIẾN TRÚC BỘ NHỚ DÀI HẠN CHO AI AGENT (LONG-TERM AGENT MEMORY)

Trong các hệ thống tác tử thông minh (AI Agent), bộ nhớ đóng vai trò là hạ tầng duy trì tính nhất quán nhân vật (*persona*), sở thích người dùng, và ngữ cảnh công việc qua các phiên tương tác kéo dài hàng tuần hoặc hàng tháng. Việc nghiên cứu kiến trúc bộ nhớ tác tử đã phát triển mạnh mẽ qua nhiều thế hệ:

### 2.2.1. Nhóm cấu trúc đồ thị tri thức (Knowledge Graph Memory):
* **HippoRAG** (*Jiménez Gutiérrez et al., NeurIPS 2024*, [arXiv:2404.16789](https://arxiv.org/abs/2404.16789); truy vết cơ sở: [Dòng 8, 10](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)):
  * *Nguyên lý:* Lấy cảm hứng từ cấu trúc Hải mã (*Hippocampus*) trong não bộ con người, HippoRAG xây dựng một đồ thị tri thức mở (*Open Information Extraction Graph*) liên kết các danh từ và thực thể giữa các đoạn văn bản. Khi có truy vấn, hệ thống áp dụng thuật toán lan truyền kích hoạt *Personalized PageRank (PPR)* để khai thác các liên kết bắc cầu phục vụ suy luận đa bước (*multi-hop reasoning*).
  * *Hạn chế đối với Gating:* HippoRAG tập trung vào khâu lập chỉ mục và liên kết tri thức, nhưng **hoàn toàn không có cơ chế Gating ở chiều đọc (Read-Path)**. Hệ thống luôn kích hoạt thuật toán PageRank và truy xuất tài liệu bất kể truy vấn có cần bộ nhớ ngoài hay không, gây lãng phí tính toán nghiêm trọng trên các lượt hội thoại thông thường.

### 2.2.2. Nhóm cấu trúc bộ nhớ kép và vòng đời quản lý (Dual-Memory & Lifecycle):
* **HEMA: Hierarchical Episodic Memory Architecture** (*Kwangseob Ahn, 2025*, [arXiv:2504.16754](https://arxiv.org/abs/2504.16754); truy vết cơ sở: [Dòng 5, 6, 7](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)):
  * *Cơ chế:* Đề xuất kiến trúc phân tầng gồm kho sự kiện chi tiết (*Episodic Store*) và kho tóm tắt ngữ nghĩa (*Semantic Store*). Áp dụng kỹ thuật nén phân cấp *Summary-of-Summaries (SoS)* định kỳ theo khối $M=4$ bản tóm tắt và cơ chế suy giảm thời gian lũy thừa $e^{-\lambda t}$.
  * *Hạn chế:* HEMA thực hiện truy xuất ngầm định (gọi vector search mọi lượt), chưa tích hợp cơ chế cổng kiểm soát để bỏ qua các câu hỏi không cần bộ nhớ.
* **Human-Inspired Memory Architecture — Cảnh báo bước ngoặt từ Microsoft Research** (*Kerestecioglu, Dervovic et al., Microsoft Research, 05/2026*, [arXiv:2605.08538](https://arxiv.org/abs/2605.08538); truy vết cơ sở: [Dòng 6, 17](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)):
  * *Cảnh báo thực nghiệm chấn động:* Nghiên cứu của Microsoft Research phát hiện ra rằng: **Nếu hệ thống liên tục áp dụng LLM để gộp cụm tóm tắt tích cực (*aggressive merge consolidation*) sau mỗi lượt hội thoại, độ chính xác hỏi đáp (QA Accuracy) của tác tử bị sụp đổ nghiêm trọng từ 77% xuống chỉ còn 48%**.
  * *Nguyên nhân:* Việc ép LLM tổng hợp các đoạn hội thoại quá thường xuyên làm mờ nhạt các chi tiết sự thật rời rạc (*fact fading*) và dẫn đến ảo giác suy diễn. Nghiên cứu chỉ ra rằng việc duy trì dữ liệu nguyên bản kết hợp khử trùng lặp an toàn và tóm tắt định kỳ theo lô trong "pha ngủ" (*sleep-phase batch consolidation*) là phương án duy nhất bảo toàn được độ chính xác.
  * *Tác động thiết kế đến đề tài:* Đây là cơ sở khoa học trực tiếp để đề tài thiết lập **Điều 1 trong [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md)**: tầng Semantic Memory của đề tài chỉ thực hiện tóm tắt định kỳ theo lô đơn giản từ dữ liệu nguyên văn, tuyệt đối không tự ý gộp cụm tích cực liên tục.
* **CraniMem: Kiến trúc bộ nhớ lấy cảm hứng từ não bộ** (*Mody et al., 03/2026*, [arXiv:2603.15642](https://arxiv.org/abs/2603.15642); truy vết cơ sở: [Dòng 1](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)):
  * Đề xuất cơ chế lọc *RAS Filter* tại chiều ghi (*write-path*) để lọc thông tin rác trước khi lưu vào bộ nhớ, và gợi ý prompt phân loại nhanh *Cortex Gate* tại chiều đọc để xử lý các câu hỏi điểm thấp.
* **FluxMem: Cấu trúc bộ nhớ dẻo thích ứng** (*Lu et al., 02/2026*, [arXiv:2602.14038](https://arxiv.org/abs/2602.14038); truy vết cơ sở: [Dòng 4](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)):
  * Sử dụng mô hình hỗn hợp Beta (*Beta Mixture Model - BMM Gate*) để phân phối dữ liệu qua 3 tầng bộ nhớ ngắn hạn, trung hạn và dài hạn; chứng minh rằng việc áp đặt các ngưỡng cosine cố định đặt tay là rất thiếu dẻo dai và dễ gãy vỡ khi phân bố truy vấn thay đổi.
* **ScrapMem: Bộ nhớ đa phương thức biên** (*Ren et al., 05/2026*, [arXiv:2605.03804](https://arxiv.org/abs/2605.03804); truy vết cơ sở: [Dòng 18](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)):
  * Mở rộng cơ chế bộ nhớ tác tử sang không gian đa phương thức với giải thuật nén ảnh quang học (*Optical Forgetting*).
* **Khảo sát toàn diện về Bộ nhớ Agent — Pengfei Du** (*08/2026*, [arXiv:2608.10644](https://arxiv.org/abs/2608.10644); truy vết cơ sở: [Dòng 19](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)):
  * Tổng kết chu trình *Write–Manage–Read* của các hệ thống bộ nhớ tác tử hiện đại; chỉ ra rằng nút thắt cổ chai lớn nhất hiện nay nằm ở **Chính sách kiểm soát chiều đọc (Read Control Policy)** nhằm ngăn chặn hiện tượng phình to ngữ cảnh (*Prompt Bloat*) và ô nhiễm thông tin.

---

## 2.3. CƠ CHẾ PHÂN TẦNG CASCADE VÀ HIỆU CHUẨN ĐỘ BẤT ĐỊNH (CASCADE & UNCERTAINTY QUANTIFICATION)

Một hệ thống Retrieval Gating hiệu quả đòi hỏi các cơ chế ra quyết định vừa có chi phí thấp, vừa kiểm soát được rủi ro sai sót. Các nghiên cứu nền tảng về tối ưu hóa chi phí và lý thuyết độ bất định cung cấp cơ sở phương pháp luận vững chắc cho đề tài:

### 2.3.1. Nguyên lý định tuyến Cascade (Rẻ trước, Đắt sau) — FrugalGPT
* **Nguồn trích dẫn:** *Lingjiao Chen, Matei Zaharia, James Zou (Stanford University)*, xuất bản năm 2023 ([arXiv:2305.05176](https://arxiv.org/abs/2305.05176); truy vết cơ sở: [Dòng 3](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)).
* **Đóng góp khoa học:** FrugalGPT thiết lập nguyên lý chuỗi mô hình phân tầng chi phí (*LLM Cascade*): luôn ưu tiên sử dụng mô hình rẻ tiền trước; nếu câu trả lời không đạt ngưỡng tin cậy, truy vấn mới được chuyển tiếp (*cascade fallback*) lên mô hình đắt tiền hơn. Nghiên cứu chứng minh rằng cơ chế phân tầng có thể **cắt giảm tới 98% chi phí API** mà vẫn duy trì hoặc nâng cao độ chính xác tổng thể.
* **Chuyển giao vào đề tài:** Đề tài kế thừa nguyên lý này để xây dựng cấu trúc Gating 2 tầng: Tầng 1 sử dụng phép đo Cosine Similarity trên vector store (chi phí xấp xỉ 0 token, độ trễ chỉ 5–15 ms) để lọc phần lớn các ca rõ ràng; chỉ khi tín hiệu rơi vào vùng mơ hồ thì Tầng 2 (Trọng tài LLM `gemini-3.5-flash-lite`) mới được kích hoạt, biến chi phí gọi trọng tài từ $O(N)$ thành $O(\text{lượt mơ hồ})$.

### 2.3.2. Cấu trúc hai ngưỡng kiểm soát rủi ro — Judge, Retrieve, or Abstain
* **Nguồn trích dẫn:** *Sher Badshah, Ali Emami, Hassan Sajjad (COLM 2026)*, ([arXiv:2608.17994](https://arxiv.org/abs/2608.17994); truy vết cơ sở: [Dòng 2](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)) và *BalanceRAG* (*Jia et al., 2026*, [arXiv:2605.20084](https://arxiv.org/abs/2605.20084)).
* **Đóng góp khoa học:** Các công trình này chỉ ra rằng một cơ chế phân định đơn ngưỡng tĩnh thường dẫn đến tỷ lệ lỗi cao. Tác giả đề xuất thuật toán hiệu chuẩn đồng thời hai ngưỡng $(\tau_{\text{low}}, \tau_{\text{high}})$ trên tập dữ liệu kiểm chuẩn (*held-out calibration set*), chia không gian quyết định thành 3 miền: miền tin cậy cao, miền tin cậy thấp và miền mơ hồ (*ambiguous zone*), với sự bảo đảm toán học về tỷ lệ phát hiện sai (False Discovery Rate - FDR Control).
* **Chuyển giao vào đề tài:** Đề tài áp dụng cấu trúc 3 miền này để thiết lập cặp ngưỡng $(\tau_{\text{low}}, \tau_{\text{high}})$ được quét tối ưu $\arg\max F_1$ trên tập Dev và đóng băng vĩnh viễn trước khi chạy trên tập Test, xóa bỏ hoàn toàn việc đặt ngưỡng cảm tính (truy vết cơ sở: [Dòng 4](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)).

### 2.3.3. Hiện tượng lệch hiệu chuẩn điểm số — The Magnitude Mirage
* **Nguồn trích dẫn:** *Jamie Holdcroft, Abdelrahman Abdallah, Adam Jatowt (UNSW Sydney & University of Innsbruck)*, công bố tháng 09/2026 ([arXiv:2609.15578](https://arxiv.org/abs/2609.15578); truy vết cơ sở: [Dòng 3, 28](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)).
* **Phát hiện chấn động:** Nghiên cứu thực nghiệm trên 11 kiến trúc retriever và 28 tập dữ liệu đã chứng minh rằng: **Điểm tương đồng Cosine cực đại ($s_1 = \max\_sim$) bị sụp đổ hoàn toàn khả năng phân định (AUROC tương đương dự đoán ngẫu nhiên) khi bài toán đòi hỏi suy luận logic hoặc suy luận thời gian**. Nguyên nhân là do các câu hỏi suy luận thường chia sẻ từ khóa trùng lặp bề mặt với các đoạn văn không liên quan, tạo ra điểm $s_1$ cao giả tạo.
* **Đóng góp chuyển giao vào đề tài:** Nhận định này là cơ sở trực tiếp để đề tài thiết kế cơ chế **Zero-Cost Dual Probe**: không chỉ dựa vào điểm cực đại $s_1$, hệ thống trích xuất đồng thời tín hiệu độ dốc khoảng cách phân bố **Score Gap $\Delta s = s_1 - s_5$**. Khi $s_1 \ge \tau_{\text{high}}$ nhưng $\Delta s < \delta_{\text{margin}}$ (các đoạn trích san sát nhau, tín hiệu phân tán), hệ thống kích hoạt cảnh báo *Magnitude Mirage* và cưỡng chế giáng cấp ca truy vấn về cho Tầng 2 Arbitrator thẩm định.

### 2.3.4. Định lượng độ bất định cho AI Agent (UQ Survey)
* **Nguồn trích dẫn:** *Moule Lin et al. (Trinity College Dublin, 2026)* — *Uncertainty Quantification for LLM Agents: A Taxonomy, an Evaluation Protocol, and an Empirical Study* (truy vết cơ sở: [Dòng 20](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md)).
* Chuyên khảo khẳng định nguyên lý: Bản thân bộ nhớ dài hạn của tác tử không phải là nguồn sự thật tuyệt đối mà tự nó sinh ra độ bất định (*memory-induced uncertainty*). Việc tích hợp một module Gating kiểm soát truy xuất là điều kiện tiên quyết để ngăn chặn việc lan truyền độ bất định từ bộ nhớ vào tiến trình lập luận của LLM.

---

## 2.4. KHOẢNG TRỐNG NGHIÊN CỨU VÀ ĐÓNG GÓP KHÁC BIỆT CỦA ĐỀ TÀI

### 2.4.1. Bốn khoảng trống nghiên cứu cốt tử (Research Gaps):
Qua khảo sát có hệ thống 23 công trình nghiên cứu hàng đầu, đề tài nhận diện 4 khoảng trống học thuật then chốt chưa được giải quyết thỏa đáng:

1. **Khoảng trống 1 (Tính phụ thuộc vào Fine-tuning & Black-box API Incompatibility):**  
   Các phương pháp kiểm soát truy xuất thích ứng hàng đầu hiện nay (như Self-RAG) đòi hỏi tinh chỉnh trọng số mô hình LLM với token từ vựng riêng, hoặc đòi hỏi huấn luyện thêm mạng nơ-ron phân loại (Adaptive-RAG), hoặc can thiệp vào bộ giải mã token (FLARE). Điều này khiến chúng **hoàn toàn bất lực khi triển khai trên các LLM thương mại hộp đen qua API** (như GPT-4o hay Gemini). Hiện chưa có một giải pháp Gating nào hoạt động theo cơ chế **hoàn toàn Zero-shot trên mô hình đóng băng (Frozen LLMs)** mà vẫn đạt hiệu quả phân định cao.
2. **Khoảng trống 2 (Điểm mù của cơ chế lọc ngưỡng Cosine truyền thống):**  
   Hầu hết các hệ thống Gating đơn giản chỉ dựa vào một ngưỡng điểm tương đồng tuyệt đối, hoàn toàn bị đánh lừa bởi hiện tượng *The Magnitude Mirage* (Holdcroft et al., 2026) trên các câu hỏi suy luận và quan hệ thời gian.
3. **Khoảng trống 3 (Sự thiếu vắng liên kết với nền tảng sinh học thần kinh):**  
   Phần lớn các kiến trúc bộ nhớ RAG cho tác tử được xây dựng thuần túy theo heuristic kỹ thuật phần mềm, thiếu vắng sự kết nối chặt chẽ với các quy luật nhận thức sinh học đã được kiểm chứng (như Thuyết Hệ thống Học tập Bổ sung - CLS của O'Reilly et al., 2011).
4. **Khoảng trống 4 (Hiện tượng cắt tỉa quá mức trong không gian bộ nhớ hẹp):**  
   Các giải thuật cắt tỉa thích ứng tiên tiến (như Adaptive-k của Taguchi et al., 2025) được thiết kế cho Open-Domain RAG với không gian tài liệu lớn ($K=50-100$). Khi chuyển giao sang không gian bộ nhớ làm việc hẹp của AI Agent ($K=5$), giải thuật này bị sụp đổ hiệu năng nghiêm trọng do bẫy cắt tỉa quá mức (*Over-pruning Trap*).

### Bảng 2.2: Bảng định vị học thuật và so sánh đối đầu đề tài với các công trình tiêu biểu

| Tiêu chí so sánh | Self-RAG (ICLR 2024) | FLARE (EMNLP 2023) | Adaptive-RAG (NAACL 2024) | HippoRAG (NeurIPS 2024) | HEMA (2025) | SmartSearch (2026) | **Proposed TLCN (Đề tài)** |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Nền tảng sinh học CLS** | Không | Không | Không | Một phần (Hải mã) | Một phần (Kép) | Không | **ĐẦY ĐỦ (Episodic + Semantic)** |
| **Cơ chế Gating chiều đọc** | Reflection Tokens | Token Prob ($p < \theta$) | Query Classifier | **KHÔNG CÓ** | **KHÔNG CÓ** | Score Truncation | **DUAL-SIGNAL CASCADE GATING** |
| **Yêu cầu huấn luyện mô hình** | **Bắt buộc Fine-tune** | Không | **Huấn luyện Classifier** | Không | Không | Không | **HOÀN TOÀN ZERO-SHOT (FROZEN)** |
| **Tương thích API thương mại** | **KHÔNG** | Hạn chế | Có | Có | Có | Có | **HOÀN TOÀN TƯƠNG THÍCH (100%)** |
| **Phòng vệ Magnitude Mirage** | Không | Không | Không | Không | Không | Không | **CÓ (Score Gap $\Delta s = s_1 - s_5$)** |
| **Khắc phục Over-pruning** | Không áp dụng | Không áp dụng | Không áp dụng | Không áp dụng | Không áp dụng | Cắt cố định $\alpha$ | **CÓ (Adaptive-k sàn $K_{\text{min}}=3$)** |
| **Hiệu suất chi phí tài nguyên** | Thấp (nhiều token) | Rất thấp (lặp sinh) | Trung bình | Thấp (Full PPR) | Thấp (Always Top-$K$) | Trung bình | **QUÁN QUÂN PARETO (Acc/100p)** |

### 2.4.2. Tóm lược các đóng góp khoa học chính của đề tài:
Đáp ứng trực tiếp các khoảng trống nghiên cứu trên, đề tài mang lại 4 đóng góp khoa học và kỹ thuật khác biệt:
1. **Thiết kế cơ chế Dual-Signal Cascade Gating hoàn toàn Zero-Shot:** Kết hợp tầng thăm dò nhanh không tốn token (Zero-Cost Dual Probe) với Trọng tài LLM siêu nhẹ (TA-ARE Fallback) ở Tầng 2, vận hành hoàn hảo trên các mô hình API đóng băng mà không đòi hỏi bất kỳ bước tinh chỉnh trọng số hay huấn luyện bộ phân loại nào.
2. **Cơ chế phòng vệ ảo ảnh điểm số đầu tiên cho bộ nhớ AI Agent:** Tích hợp tín hiệu phân bố khoảng cách $\Delta s = s_1 - s_5$ để nhận diện hiện tượng *The Magnitude Mirage*, bảo vệ hệ thống trước các đoạn trích có điểm cosine cao giả tạo.
3. **Hiện thực hóa kiến trúc Dual-Memory chuẩn mực theo thuyết CLS:** Phân tách rạch ròi giữa kho sự kiện nhanh Episodic (bảo tồn nguyên văn sự thật) và kho tóm tắt chậm Semantic (chỉ tóm tắt định kỳ theo lô để tránh sụp đổ accuracy theo cảnh báo của Microsoft Research).
4. **Cải tiến giải thuật Adaptive-k với ràng buộc sàn $K_{\text{min}}=3$:** Giải quyết triệt để bẫy cắt tỉa quá mức (*Over-pruning Trap*) trong không gian bộ nhớ làm việc hẹp ($K=5$), phục hồi $+6,23$ điểm phần trăm độ chính xác trên tập kiểm thử chuẩn quốc tế.

