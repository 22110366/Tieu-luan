# PHẦN 2: NỘI DUNG

# CHƯƠNG 1. CƠ SỞ LÝ THUYẾT VÀ TỔNG QUAN NGHIÊN CỨU

## 1.1. Thuyết Hệ thống Học tập Bổ sung (CLS Theory)

Bài toán duy trì bộ nhớ dài hạn cho tác tử AI (*AI Agent*) có nguồn gốc sâu xa từ một nghịch lý kinh điển trong khoa học nhận thức và mạng nơ-ron nhân tạo mang tên **nghịch lý ổn định–dẻo** (*Stability–Plasticity Dilemma*). Trong công trình nền tảng của McClelland *et al.* [3] và hệ thống hóa sau đó bởi O’Reilly *et al.* [4], các tác giả chỉ ra rằng một hệ thống học tập đơn khối (*monolithic system*) sử dụng biểu diễn phân bố trùng lặp không thể đồng thời vừa tiếp thu nhanh chóng các sự kiện mới riêng lẻ (*rapid one-shot memorization*) vừa bảo toàn cấu trúc tri thức tổng quát đã tích lũy (*slow statistical generalization*). Khi cố gắng cập nhật liên tiếp các sự kiện mới lên cùng một tập trọng số, hệ thống sẽ rơi vào hiện tượng **quên thảm họa** (*catastrophic forgetting*), làm ghi đè và phá hủy tri thức nền tảng cũ.

Để giải quyết nghịch lý này, **Thuyết Hệ thống Học tập Bổ sung** (*Complementary Learning Systems* — CLS) [3], [4] chứng minh rằng não bộ động vật có vú phân tách chức năng ghi nhớ thành hai cấu trúc tương tác bổ sung:

1. **Hải mã (*Hippocampus* — Hệ thống học nhanh):** Lưu trữ các vết trải nghiệm rời rạc (*episodic traces*) thông qua biểu diễn thưa (*sparse representations*). Tại vùng *Dentate Gyrus* (DG), cơ chế **phân tách mẫu** (*Pattern Separation*) biến đổi các đầu vào tương đồng thành các mã ký ức trực giao ít chồng lấn, giúp ghi nhận sự kiện tức thời mà không gây can nhiễu chéo; trong khi mạng hồi quy CA3/CA1 thực hiện **hoàn thiện mẫu** (*Pattern Completion*) để khôi phục toàn bộ ký ức từ một tín hiệu gợi ý cục bộ.
2. **Vỏ não mới (*Neocortex* — Hệ thống học chậm):** Sử dụng biểu diễn phân bố chồng lấn (*overlapping distributed representations*) với tốc độ học chậm để trích xuất quy luật thống kê dài hạn và cấu trúc ngữ nghĩa tổng quát (*semantic gist*).
3. **Củng cố qua phát lại xen kẽ (*Interleaved Replay*) và điều phối pha (*Theta Gating*):** Trong trạng thái nghỉ (*slow-wave sleep*), Hải mã phát lại các trải nghiệm gần đây sang Vỏ não mới theo từng lô xen kẽ với tri thức cũ để củng cố trí nhớ dài hạn; đồng thời nhịp sóng Theta (4–8 Hz) đóng vai trò điều phối chuyển mạch giữa pha **Ghi** (*Encoding*) và pha **Đọc** (*Retrieval*) [4].

Việc ánh xạ Thuyết CLS [3], [4] sang kiến trúc AI Agent dẫn đến nguyên lý thiết kế bộ nhớ kép (*Dual-Memory*): tách biệt kho lưu trữ nguyên bản (**Episodic Store**) phục vụ tra cứu chi tiết chính xác với kho tóm tắt tri thức định kỳ (**Semantic Store**) phục vụ khái quát hóa ngữ nghĩa, đi kèm một cơ chế kiểm soát cổng truy xuất ở pha Đọc.

## 1.2. Bộ nhớ dài hạn cho AI Agent và Chu trình Write–Manage–Read

Khảo sát toàn diện của Du [2] về bộ nhớ cho tác tử LLM tự chủ đã chuẩn hóa vòng đời vận hành của bộ nhớ thành chu trình ba pha khép kín **Write–Manage–Read** (*Ghi – Quản trị – Đọc*). Trong pha *Write*, tương tác hội thoại thô được mã hóa kèm siêu dữ liệu; trong pha *Manage*, hệ thống tổ chức lại, nén hoặc loại bỏ dữ liệu suy giảm giá trị theo thời gian; và trong pha *Read*, tác tử quyết định thời điểm và phương thức gọi lại ký ức vào bộ nhớ làm việc (*working memory*) của LLM. Đáng chú ý, Du [2] nhấn mạnh rằng các hệ thống RAG thụ động theo chính sách "luôn truy xuất ở mọi lượt" (*always-retrieve*) chịu tổn thất nặng nề về phình ngữ cảnh (*prompt bloat*), ô nhiễm ngữ cảnh (*context pollution*), và độ đo truy xuất truyền thống như Recall@K không phản ánh đúng năng lực suy luận cuối cùng của tác tử.

Trong giai đoạn 2025–2026, nhiều kiến trúc bộ nhớ lấy cảm hứng sinh học đã được đề xuất:

- **HEMA (*Hippocampus-Inspired Extended Memory Architecture*):** Ahn [5] chia ngữ cảnh thành *Compact Memory* (bản tóm tắt toàn cục liên tục, sử dụng cơ chế tóm tắt bậc hai *Summary-of-Summaries* — SoS mỗi 100 lượt để chống trôi dạt ngữ nghĩa) và *Vector Memory* (lưu vết nguyên bản truy vấn bằng khoảng cách cosine qua FAISS). HEMA áp dụng cơ chế quên ngữ nghĩa (*Semantic Forgetting*) kết hợp ngưỡng ngân sách ngữ cảnh `< 3.500` tokens, giúp cắt giảm 34% độ trễ truy xuất với tổn thất recall dưới 2 điểm phần trăm. Tuy nhiên, HEMA vẫn mặc định kích hoạt truy xuất Vector Memory ở mọi lượt hội thoại mà thiếu cơ chế *Retrieval Gating* chủ động.
- **CraniMem:** Mody *et al.* [6] đề xuất kiến trúc bộ nhớ có giới hạn gồm *Bounded Episodic Buffer* và đồ thị tri thức, nổi bật với bộ lọc *RAS Filter* tính độ tương đồng cosine giữa thông điệp đầu vào $u_t$ và mục tiêu tác tử $g_t$ để sàng lọc nhiễu ở **chiều ghi (*write-path*)**, cùng phân loại *Cortex Gate* ở Phụ lục để lọc vùng điểm thấp. Mặc dù giảm độ sụt giảm hiệu năng do nhiễu xuống `0,011` (thấp hơn mức `0,027` của Vanilla RAG), công trình này không tiến hành nghiên cứu cắt bỏ (*ablation*) riêng cho thành phần cổng lọc và chỉ thử nghiệm trên quy mô 100 mẫu *HotpotQA* ở chiều ghi, chưa giải quyết bài toán kiểm soát truy xuất ở **chiều đọc (*read-path*)**.
- **Human-Inspired Memory Architecture (Microsoft Research):** Kerestecioglu *et al.* [7] xây dựng hệ thống ba tầng mô phỏng sáu cơ chế nhận thức sinh học (củng cố theo lô, suy giảm thích ứng theo hàm mũ $I(t) = I_0 e^{-\lambda t}$ với $\lambda = 0,001$ theo giờ, trưởng thành *engram*, tái củng cố, đồ thị thực thể và truy xuất lai). Một bằng chứng thực nghiệm cốt lõi của công trình [7] là **việc hợp nhất bộ nhớ bằng tóm tắt gộp cụm tích cực (*aggressive summarization consolidation*) phá hủy các chi tiết thực thể cần cho hỏi đáp (làm độ chính xác QA sụt giảm từ ~77% xuống ~48%)**, trong khi khử trùng lặp có kiểm soát lại an toàn hơn. Phát hiện này là cơ sở khoa học trực tiếp để đề tài TLCN giữ tầng *Semantic Memory* ở mức tóm tắt định kỳ đơn giản, không tự ý gộp cụm tóm tắt tích cực.
- **FluxMem:** Lu *et al.* [8] khắc phục giả định một cấu trúc bộ nhớ cố định bằng cách sử dụng bộ chọn cấu trúc thích ứng theo ngữ cảnh và thay ngưỡng cosine tĩnh bằng mô hình hỗn hợp Beta (*Beta Mixture Model* — BMM Gate) kèm ràng buộc giữ tối thiểu (*minimum-keep fallback* $m_{\min} = 1$). Dù đạt kết quả cao trên *PersonaMem* và *LoCoMo*, FluxMem yêu cầu dữ liệu giám sát ngoại tuyến để huấn luyện bộ chọn MLP đa cấu trúc.

## 1.3. Truy xuất thích ứng, Phân tầng chi phí, Hiệu chuẩn độ bất định và Cắt ngữ cảnh

Các công trình liên quan trực tiếp đến bài toán quyết định **"khi nào truy xuất"** và **"giữ lại bao nhiêu ngữ cảnh"** có thể phân thành ba nhóm chính:

### 1.3.1. Nhóm truy xuất thích ứng và chủ động (Adaptive & Active Retrieval)
1. **Self-RAG:** Asai *et al.* [9] huấn luyện mô hình ngôn ngữ sinh thêm các token phản ánh đặc biệt (*reflection tokens* như `[Retrieve]`, `[IsREL]`, `[IsSUP]`) để tự quyết định nhu cầu truy xuất và tự kiểm chứng độ liên quan. Hạn chế lớn nhất khi triển khai thực tế là Self-RAG đòi hỏi tinh chỉnh có giám sát (*supervised fine-tuning*) toàn bộ trọng số LLM và mở rộng từ vựng — điều không khả thi với các mô hình thương mại đóng qua API hoặc trong phạm vi không fine-tune.
2. **FLARE (*Forward-Looking Active REtrieval*):** Jiang *et al.* [10] can thiệp ở cấp độ giải mã token trong quá trình tạo sinh: mô hình sinh thử câu tiếp theo, kiểm tra xác suất token $p(w_t) < \theta$, và dùng câu dự đoán làm truy vấn tìm kiếm lại rồi tái sinh câu. Cơ chế này đòi hỏi quyền truy cập phân bố xác suất *logprob* từng token (thường bị hạn chế trên nhiều API) và làm bùng nổ độ trễ khi phải dừng sinh nhiều vòng.
3. **Adaptive-RAG:** Jeong *et al.* [11] phân loại độ phức tạp truy vấn thành ba nhánh (không truy xuất, truy xuất đơn bước, truy xuất đa bước), nhưng đòi hỏi phải thu thập nhãn và huấn luyện một bộ phân loại nơ-ron riêng biệt (như T5-large hoặc RoBERTa-large), đồng thời bỏ qua hoàn toàn tín hiệu phân bố hình học từ kho vector.

### 1.3.2. Nhóm phân tầng Cascade, Hiệu chuẩn ngưỡng và Định lượng độ bất định (UQ)
1. **Nguyên lý Cascade (*FrugalGPT*):** Chen *et al.* [12] chứng minh rằng việc sắp xếp các bộ xử lý theo thứ tự chi phí tăng dần (từ bộ lọc rẻ đến LLM đắt) và chỉ leo thang khi độ tin cậy rơi vào vùng không chắc chắn giúp cắt giảm tới `98,3%` chi phí trên tập *HEADLINES* mà vẫn bảo toàn độ chính xác tương đương mô hình lớn nhất. Đây là tiền đề kiến trúc cho mô hình cổng hai tầng: lọc nhanh bằng độ tương đồng cosine (`0` token LLM) ở Tầng 1 và chỉ chuyển các ca mơ hồ sang LLM Trọng tài ở Tầng 2.
2. **Cấu trúc hiệu chuẩn đồng thời hai ngưỡng (*Judge, Retrieve, or Abstain*):** Badshah *et al.* [13] thiết lập khung điều phối ba nhánh (*Mode 1* dùng tri thức tham số $\rightarrow$ *Mode 2* truy xuất bổ sung $\rightarrow$ *Abstain* từ chối) với hai ngưỡng $(\hat{t}_1, \hat{t}_2)$ được hiệu chuẩn đồng thời trên tập kiểm chứng giữ lại (*held-out calibration set*) thông qua khoảng tin cậy *Clopper–Pearson*, mang lại bảo đảm hữu hạn mẫu về kiểm soát tỷ lệ phát hiện sai (*False Discovery Rate* — FDR Control).
3. **Cảnh báo chi phí thăm dò LLM và quy trình đóng băng ngưỡng:** Sah *et al.* [14] (*Beyond Self-Knowledge*) chỉ ra rằng việc thăm dò độ bất định bằng LLM có thể làm tăng thêm `+28,2%` tổng lượng token tiêu thụ nếu không kiểm soát kích thước prompt thăm dò, đồng thời chuẩn hóa quy trình chọn ngưỡng trên tập Dev và **đóng băng hoàn toàn** trước khi đánh giá tập Test. Lin *et al.* [15] (*UQ Survey*) nhấn mạnh mối quan hệ hai chiều giữa định tuyến và bộ nhớ: định tuyến quyết định cách xử lý truy vấn, còn bộ nhớ quyết định bằng chứng khả dụng và tự nó cũng đưa vào độ bất định riêng.
4. **Hiệu chuẩn ngưỡng theo không gian nhúng:** Loghmani [16] (Section 3.5) và Roychowdhury *et al.* [17] chứng minh phân bố điểm cosine thay đổi mạnh tùy thuộc mô hình *embedding* và miền dữ liệu; do đó tuyệt đối không được dùng ngưỡng đặt tay cố định mà phải quét lưới thực nghiệm (ví dụ bước nhảy `0,02`) để chọn cực đại $F_1$ trên tập Dev.

### 1.3.3. Nhóm chống ảo ảnh điểm số và Cắt ngữ cảnh hậu truy xuất
1. **Ảo ảnh độ lớn điểm số (*The Magnitude Mirage*):** Holdcroft *et al.* [18] chứng minh trên 11 kiến trúc *retriever* và 28 bộ dữ liệu rằng độ đo cực đại $\max\_sim$ ($s_1$) bị sụp đổ năng lực phân định xuống mức gần ngẫu nhiên ($\text{AUROC} \approx 0,52 - 0,58$) đối với các truy vấn đòi hỏi suy luận logic hoặc biến đổi thời gian, do *retriever* gán điểm tương đồng rất cao cho các văn bản trùng lặp từ khóa nhưng vi phạm ràng buộc logic. Tín hiệu chênh lệch điểm số (*Score Gap*) là một đặc trưng không tốn chi phí giúp phát hiện phân bố điểm phẳng giả tạo.
2. **Cắt ngữ cảnh thích ứng một lượt (*Adaptive-k*):** Taguchi *et al.* [19] đề xuất thuật toán *Steepest Drop Gap*, cắt danh sách ứng viên ngay sau bước sụt giảm điểm tương đồng bậc một lớn nhất $k^* = \arg\max(s_i - s_{i+1})$ trên tập ứng viên $K = 50 - 100$ của bài toán *Open-domain RAG*. Tuy nhiên, trong bối cảnh bộ nhớ tác tử có pool hẹp ($K = 5$), khoảng cách lớn nhất thường rơi ngay sau phần tử đầu tiên, dễ dẫn đến bẫy cắt tỉa quá mức (*over-pruning*).
3. **Baseline cắt theo ngưỡng tương đối (*SmartSearch*):** Derehag *et al.* [20] cho thấy một đường ống luôn truy xuất hoàn toàn xác định kết hợp tái xếp hạng (*CrossEncoder+ColBERT*) và cắt theo ngưỡng tỷ lệ điểm $\tau = \alpha \cdot \max \text{score}$ đạt hiệu năng rất cao trên *LoCoMo* và *LongMemEval-S*, tạo thành đối trọng mạnh (*Strong Baseline*) để kiểm tra xem *Retrieval Gating* có thực sự tiết kiệm hơn việc luôn tìm kiếm rồi cắt gọt hay không.
4. **Ngưỡng tích lũy khối lượng điểm số (*TIGRAG* và *Nucleus Sampling*):** Bonifazi *et al.* [21] đề xuất khung *TIGRAG* trên đồ thị đồng xuất hiện token, trong đó Mục 3.6 (Eq 3.9) sử dụng ngưỡng tích lũy $\text{th}_\rho$ để lọc tập ứng viên $\alpha = \min_m (\sum_{k=1}^m \rho(c_k, \mu)/\rho_{\text{total}} \ge \text{th}_\rho)$ với đỉnh thực nghiệm tại $\text{th}_\rho = 0,80$ (Table 9). Khái niệm ngưỡng tích lũy này bắt nguồn về mặt toán học từ kỹ thuật *Nucleus Sampling* (Eq 2, Holtzman *et al.* [22]) trong giải mã sinh văn bản. Tuy nhiên, có **hai khác biệt bối cảnh cốt tử**: (i) *Nucleus Sampling* cắt trên phân phối xác suất chuẩn hóa $\sum P(x \mid x_{1:i-1}) \ge p$, còn truy xuất vector làm việc trên điểm tương đồng không mang ý nghĩa xác suất; (ii) *TIGRAG* tính $\rho$ từ BM25 trọng số bởi *Personalized PageRank* (PPR) trên đồ thị tri thức và chỉ dùng $\text{th}_\rho$ để lọc pool **trước khi tái xếp hạng**, sau đó bước cuối vẫn cắt cố định top-$\beta$ ($\beta = 5$). Do đó, việc áp dụng ngưỡng tích lũy trực tiếp lên điểm cosine làm bước cắt cuối là một giả thuyết cần kiểm chứng thực nghiệm thay vì mặc định chuyển giao nguyên bản.

## 1.4. Khoảng trống nghiên cứu và Định vị đề tài

Tổng hợp từ các nhóm công trình trên cho thấy ba khoảng trống thực tiễn đối với một tác tử AI vận hành qua mô hình đóng băng: (1) Các phương pháp *Adaptive Retrieval* tiên tiến [9]–[11] đòi hỏi tinh chỉnh mô hình, truy cập *logprob* hoặc huấn luyện bộ phân loại riêng, không phù hợp khi chỉ gọi LLM qua API/cục bộ đóng băng; (2) Các kiến trúc bộ nhớ dài hạn như *HEMA* [5] hay *SmartSearch* [20] vẫn truy xuất ở mọi lượt, bỏ qua khả năng tiết kiệm token bằng cổng hai tầng kết hợp chống *Magnitude Mirage* [18]; (3) Chưa có đối chứng định lượng rõ ràng giữa hiệu quả cắt của *Adaptive-k* [19] (và sàn $K_{\min}$) so với ngưỡng tích lũy *TIGRAG* [21] trên phân bố điểm cosine phẳng của bộ nhớ hội thoại dài hạn.

`Bảng 1.1` dưới đây đối vị kiến trúc đề xuất với các công trình tiêu biểu nhất.

**Bảng 1.1. So sánh tổng hợp đề tài với các công trình liên quan tiêu biểu**

| Tiêu chí so sánh | Self-RAG [9] | FLARE [10] | Adaptive-RAG [11] | HEMA [5] | CraniMem [6] | SmartSearch [20] | **Đề tài (V3)** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Bộ nhớ kép (Episodic + Semantic)** | Không | Không | Không | Có | Có | Không (chỉ lịch sử thô) | **Có (CLS rút gọn)** |
| **Vị trí cổng kiểm soát truy xuất** | Trong quá trình sinh | Giải mã token | Tiền truy xuất | Không có | Chiều ghi (*Write-path*) | Hậu xếp hạng (*Cutoff*) | **Chiều đọc (*Read-path*)** |
| **Không cần fine-tune / classifier riêng** | Không (SFT) | Có (cần *logprob*) | Không (train T5/RoBERTa) | Có | Có | Có (dùng CrossEncoder+ColBERT sẵn) | **Có (100% Zero-shot)** |
| **Chống *Magnitude Mirage* ($\Delta s$)** | Không | Không | Không | Không | Không | Một phần (rerank) | **Có (Dual Probe $s_1, \Delta s$)** |
| **Cơ chế phân tầng chi phí (Cascade)** | Không | Không | 3 nhánh độ khó | Không | Không | Không | **Có (2 tầng + TA-ARE)** |
| **Cắt ngữ cảnh hậu truy xuất** | Top-$K$ | Top-$K$ | Top-$K$ | Top-$K$ | Bounded | Score-Cutoff ($\tau = \alpha \cdot s_1$) | **Adaptive-k + $K_{\min}$** |

---

> **[PHIẾU TỰ PHẢN BIỆN & KIỂM TOÁN DÀNH CHO TÁC GIẢ — XÓA TRƯỚC KHI NỘP]**
>
> **A. Adversarial Stress-Test (Câu hỏi xoáy từ Hội đồng):**
> 1. *Reviewer:* “Trong `Bảng 1.1`, bạn ghi SmartSearch chỉ đạt kết quả cao nhờ CrossEncoder+ColBERT, vậy tại sao baseline `C3` trong thực nghiệm của bạn lại dùng công thức Score-Cutoff trên Bi-encoder chứ không cài nguyên pipeline NER+ColBERT của SmartSearch?”
>    → *Hướng trả lời:* Cần giải thích thẳng ở Chương 3 rằng theo Mục 4 `QUY_TAC_NGHIEN_CUU_AGENT.md` (chỉ thay đổi một biến tại một thời điểm, giữ cố định mô hình *embedding* và *retriever* giữa mọi cấu hình), `C3` kế thừa **cơ chế cắt điểm tương đối** ($\tau = \alpha \cdot s_1$) của SmartSearch trên cùng kho Bi-encoder để cô lập công bằng hiệu quả của *Retrieval Gating*, không đánh tráo sang so sánh sức mạnh *retriever*.
> 2. *Reviewer:* “Bạn nói TIGRAG [21] dùng $\text{th}_\rho = 0,80$ cho kết quả tốt, tại sao khi đưa sang đề tài lại dự đoán khác biệt bối cảnh? Có phải bạn đang tìm lý do bào chữa cho kết quả âm của B2 không?”
>    → *Hướng trả lời:* Khác biệt bối cảnh đã được xác định **trước khi chạy B2** và ghi rõ ở Dòng 37 `BANG_TRUY_VET_CO_SO.md` dựa trên văn bản gốc Section 3.6 & Table 6 của TIGRAG (`BM25×PPR` + lọc pool tiền-rerank + cắt cuối cố định $\beta=5$). Thực nghiệm B2 là phép kiểm chứng trực tiếp giả thuyết đó, không phải hợp lý hóa ngược.
>
> **B. Claim-to-Evidence Audit:**
> | Khẳng định trong Chương 1 | Nguồn bằng chứng trực tiếp | Nhãn | Nguy cơ suy diễn quá mức |
> | :--- | :--- | :---: | :--- |
> | Hợp nhất tóm tắt tích cực làm QA sụt giảm (~77% xuống ~48%) | Kerestecioglu *et al.* [7], Dòng 7 & 8 `BANG_TRUY_VET_CO_SO.md` | `(a)` Đã kiểm chứng | Không khẳng định tỷ lệ sụt giảm này tự động lặp lại y hệt trên `LoCoMo` nếu chưa tự chạy ablation consolidation. |
> | Prompt thô khiến độ chính xác quyết định truy xuất chỉ đạt 49,3%, TA-ARE nâng lên 86,3% | Zhang *et al.* [23] (xuất hiện ở Ch. 2), Dòng 14 & `tong_hop_cac_paper_nghien_cuu_v3.md` Mục 3.4 | `(a)` Đã kiểm chứng | Đây là số liệu của paper gốc trên bài toán Open-domain QA, không phải số đo trên Tầng 2 Arbitrator của đề tài. |
> | `Self-RAG`, `FLARE`, `Adaptive-RAG` không áp dụng trực tiếp được cho LLM API đóng băng không train thêm | Asai *et al.* [9], Jiang *et al.* [10], Jeong *et al.* [11], Dòng 34–36 | `(a)` Đã kiểm chứng | Chỉ nói về yêu cầu kỹ thuật của 3 paper gốc (SFT, token logprob, classifier T5/RoBERTa). |
> | `TIGRAG` dùng $\text{th}_\rho = 0,80$ tiền-rerank và bước cuối vẫn dùng top-$\beta = 5$ | Bonifazi *et al.* [21] (Eq 3.9, Table 6, Table 9), Dòng 37 | `(a)` Đã kiểm chứng | Đọc trực tiếp từ PDF `2606.30093v1.pdf`. |
>
> **C. Giả định ẩn & Điều kiện gãy:**
> - Toàn bộ Chương 1 giả định một hệ sinh thái vận hành với LLM đóng băng gọi qua suy luận (*inference-only*) và bộ nhúng *dense bi-encoder* đơn lẻ. Nếu hệ thống thực tế có quyền fine-tune mô hình hoặc gắn thêm bộ tái xếp hạng *CrossEncoder*, ranh giới đánh đổi giữa độ chính xác và chi phí tính toán sẽ dịch chuyển đáng kể.
>
> **D. Checklist chốt mục:**
> - [x] Tuyệt đối không trích `BalanceRAG`, `Haystack TopPSampler`, `Jev-Mem`.
> - [x] Thứ tự trích dẫn xuất hiện lần đầu liên tục từ `[3], [4]` đến `[5]–[22]` (tiếp nối `[1], [2]` từ Phần 1).
> - [x] `Bảng 1.1.` đặt trên bảng; không viết tắt lướt; phân biệt rõ bối cảnh của từng paper gốc.
