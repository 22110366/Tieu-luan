# BÁO CÁO THỰC THI & PHÂN TÍCH PILOT ACCURACY (10 CÂU MẪU LOCOMO)
## Cấu hình: C1 (Recency-Truncated Full-Context) | Mô hình: `gemma2:9b` (Ollama Local GPU)
*Ngày cập nhật:* 25/10/2026  
*Dữ liệu nguồn:* Draw 42 LoCoMo (200 câu Giai đoạn B)  
*Mã nguồn & Log thô:* [data/sanity_check_10_results.json](file:///c:/ncTLCN/data/sanity_check_10_results.json)

---

### 1. Thiết kế kiểm thử & Dữ liệu đầu vào

* **Mẫu kiểm thử:** Rút ngẫu nhiên phân tầng (stratified sampling) $N=10$ câu hỏi từ tập 200 câu Draw 42 của Giai đoạn B (cố định `seed=42` tuân thủ Mục 6 [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md)), bao phủ đủ 5 category của LoCoMo (Cat 1: 2 câu, Cat 2: 2 câu, Cat 3: 2 câu, Cat 4: 2 câu, Cat 5: 2 câu).
* **Quy chuẩn Prompt C1:** Áp dụng đúng 100% logic của `DualMemoryAgent`: nạp toàn bộ lịch sử hội thoại gần nhất và cắt gọt cơ học qua hàm `_truncate_to_budget(context_blocks, max_tokens=3500)` (trần 14.000 ký tự gần nhất `joined[-14000:]`, đo được ~3.800 – 4.000 tokens input trên tokenizer Gemma 2), kèm system instruction ép ngôn ngữ tiếng Anh và yêu cầu trả lời súc tích.
* **Mục tiêu kiểm tra:** So sánh thủ công câu trả lời sinh ra bởi `gemma2:9b` với Ground-Truth, rà soát hiện tượng từ chối trả lời bất thường (*hallucinated refusal*), và đối chiếu với phản hồi của `gemini-3.5-flash-lite` trên cùng tập dữ liệu.

---

### 2. Bảng đối chiếu chi tiết 10 câu mẫu (Human Verification vs Ground-Truth)

| # | UID & Category | Câu hỏi & Ground-Truth (GT) | `gemma2:9b` (Ollama Local) | `gemini-3.5-flash-lite` (API) | Đánh giá thủ công | Bản chất kỹ thuật & Phân tích cơ chế |
|:---:|---|---|---|---|:---:|---|
| **1** | `conv-49_qa_0033`<br>*(Cat 1)* | **Q:** What is the recurring dream that Sam keeps having?<br>**GT:** *he's flying over a cityscape.* | *"Sam keeps having a recurring dream where she is flying over skyscrapers."* | *"Sam keeps having a recurring dream where they are flying over skyscrapers."* | **ĐÚNG** | **Thông tin nằm trong context:** Khớp chính xác thực thể ("flying over skyscrapers" $\equiv$ "flying over a cityscape"). |
| **2** | `conv-49_qa_0081`<br>*(Cat 1)* | **Q:** What is a stress reliever for Evan?<br>**GT:** *Drawing, traveling, places with a beautiful view, yoga, sunsets...* | *"Evan finds stress relief in yoga, being in nature, and going for walks on the beach."* | *"Based on the provided context, yoga is a stress reliever for Evan."* | **ĐÚNG** | **Thông tin nằm trong context:** Trích xuất chính xác từ khóa "yoga" và "nature". |
| **3** | `conv-47_qa_0011`<br>*(Cat 2)* | **Q:** How was John feeling on April 10, 2022?<br>**GT:** *seeking solitude* | *"This document does not contain information about John's feelings on April 10, 2022."* | *"It is not mentioned in the context."* | **SAI** *(so với GT)* | **Bị cắt bỏ bởi Truncation:** Sự kiện diễn ra ở Session 1 (đầu hội thoại), nằm ngoài 14.000 ký tự cuối của C1. |
| **4** | `conv-48_qa_0051`<br>*(Cat 2)* | **Q:** When did Jolene buy a new aquarium for Seraphim?<br>**GT:** *24 June, 2023* | *"This information is not mentioned in the provided context."* | *"It is not mentioned in the context whether Jolene bought a new aquarium for Seraphim."* | **SAI** *(so với GT)* | **Bị cắt bỏ bởi Truncation:** Sự kiện mua bể cá nằm ngoài cửa sổ ngữ cảnh giữ lại của C1. |
| **5** | `conv-49_qa_0010`<br>*(Cat 3)* | **Q:** Which type of vacation would Evan prefer with his family, walking tours or camping trip?<br>**GT:** *camping trip in the outdoors* | *"Evan prefers camping trips in the outdoors. He mentioned enjoying a camping trip last summer and finding peace on the lake."* | *"Based on the provided context, Evan mentions having an amazing time kayaking... Therefore, Evan would prefer a camping trip in the outdoors."* | **ĐÚNG** | **Thông tin nằm trong context:** Suy luận logic chính xác từ đoạn thảo luận về cắm trại / hồ nước. |
| **6** | `conv-49_qa_0038`<br>*(Cat 3)* | **Q:** What role does nature and the outdoors play in Evan and Sam's mental well-being?<br>**GT:** *significant stress relievers and sources of joy...* | *"Both Evan and Sam find solace and rejuvenation in nature. Evan mentions that nature 'calms and revives the soul'..."* | *"Based on the provided context, nature and the outdoors serve as a calming and rejuvenating force..."* | **ĐÚNG** | **Thông tin nằm trong context:** Khái quát hóa chính xác tác động tích cực của thiên nhiên. |
| **7** | `conv-50_qa_0153`<br>*(Cat 4)* | **Q:** What type of photos does Dave like to capture with his new camera?<br>**GT:** *Nature - sunsets, beaches, waves* | *"Dave likes to capture the beauty of nature, such as sunsets, beaches, and waves."* | *"Dave loves to capture the beauty of nature, such as sunsets, beaches, and waves."* | **ĐÚNG** | **Thông tin nằm trong context:** Khớp nguyên văn từng từ khóa ("sunsets, beaches, and waves"). |
| **8** | `conv-50_qa_0121`<br>*(Cat 4)* | **Q:** What did Calvin recently get that is a "masterpiece on wheels"?<br>**GT:** *Ferrari* | *"This information is not mentioned in the context."* | *"Based on the provided context, there is no mention of Calvin getting anything described as a 'masterpiece on wheels.'"* | **SAI** *(so với GT)* | **Bị cắt bỏ bởi Truncation:** Sự kiện mua xe Ferrari nằm ở nửa đầu hội thoại, đã bị cắt khỏi prompt. |
| **9** | `conv-48_qa_0208`<br>*(Cat 5)* | **Q:** Which show did Jolene go to with a friend on 9 April, 2023?<br>**GT:** *None / The event never occurred / Not mentioned* | *"This information is not mentioned in the context."* | *"The provided context does not mention Jolene going to a show on April 9, 2023."* | **ĐÚNG** | **True Rejection:** Câu hỏi bẫy tiền đề sai, model từ chối chính xác theo ground-truth. |
| **10** | `conv-49_qa_0181`<br>*(Cat 5)* | **Q:** What gift did Sam receive from a close friend?<br>**GT:** *None / The event never occurred / Not mentioned* | *"This information is not mentioned in the context."* | *"It is not mentioned in the context."* | **ĐÚNG** | **True Rejection:** Câu hỏi bẫy tiền đề sai, model từ chối chính xác theo ground-truth. |

---

### 3. Phân tích Bản chất 100% Agreement & Rà soát Pattern Từ chối

#### 3.1. Bản chất của "100% Agreement" giữa hai mô hình:
* Tỷ lệ đồng thuận giữa `gemma2:9b` và `gemini-3.5-flash-lite` trên 10 câu này đạt **10 / 10 câu (100.0%)**.
* **LÀM RÕ NGUYÊN NHÂN BẢN CHẤT:** Đây là **hệ quả tất yếu mang tính cơ học** của việc cả 2 mô hình cùng nhận chung một khối context đã bị cắt gọt y hệt nhau bởi hàm `_truncate_to_budget(context_blocks, max_tokens=3500)`. **Con số này KHÔNG PHẢI là bằng chứng chứng minh hai mô hình có năng lực suy luận ngang bằng nhau.**
* Điểm phản ánh năng lực thực sự nằm ở **5 câu hỏi KHÔNG bị ảnh hưởng bởi cắt gọt (Mẫu 1, 2, 5, 6, 7)**:
  * Trên tập con 5 câu này, bằng chứng nằm nguyên vẹn trong 14.000 ký tự cuối.
  * Cả `gemma2:9b` và `gemini-3.5-flash-lite` đều trích xuất thành công và trả lời **ĐÚNG 100% (5/5 câu)**.
  * Điều này chứng minh rằng khi bằng chứng có mặt trong context, `gemma2:9b` đủ khả năng đọc hiểu và trích xuất thực thể chính xác mà không bị hiện tượng trôi dạt ngữ cảnh (*lost-in-the-middle*).

#### 3.2. Rà soát Pattern Từ chối Trả lời:
* Trong 10 câu hỏi, `gemma2:9b` đưa ra câu trả lời từ chối ở **5 câu** (Mẫu 3, 4, 8, 9, 10).
* Phân tích bản chất của 5 ca từ chối:
  1. **2 câu Category 5 (Mẫu 9, 10 - Adversarial):** Là **Từ chối Đúng đắn (True Rejections)** đối với các câu hỏi có tiền đề sai, sự kiện chưa từng xảy ra.
  2. **3 câu Category 2 & 4 (Mẫu 3, 4, 8 - Factual):** Là **Từ chối do Giới hạn Ngữ cảnh (Truncation-Induced Refusals)**. Bằng chứng thực tế có nằm trong hội thoại gốc (Session 1–5), nhưng đã bị hàm cắt gọt Recency Truncation loại bỏ hoàn toàn trước khi đưa vào LLM.
* **KẾT LUẬN VỀ PATTERN TỪ CHỐI:** **Không phát hiện hiện tượng từ chối bất thường (Hallucinated Refusal / lười suy luận).** Khi có thông tin trong prompt, `gemma2:9b` luôn trích xuất và trả lời; khi thiếu thông tin, model từ chối dứt khoát theo đúng chỉ thị hệ thống.

---

### 4. Kết luận có điều kiện & Giới hạn thống kê

> [!WARNING]
> **KẾT LUẬN CÓ ĐIỀU KIỆN (BẮT BUỘC TUÂN THỦ NGUYÊN TẮC HỌC THUẬT):**
> 1. **Cỡ mẫu $N=10$ là quá nhỏ:** Khoảng tin cậy 95% Clopper–Pearson cho tỷ lệ đúng 70% ở $N=10$ rất rộng: $[34.8\%, 93.3\%]$. Cỡ mẫu này hoàn toàn không đủ sức mạnh thống kê (statistical power) để kết luận `gemma2:9b` "tương đương" với `gemini-3.5-flash-lite`.
> 2. **Giá trị của đợt thử nghiệm này:** Đây chỉ là **tín hiệu kiểm tra sơ bộ (Sanity Check)** xác nhận rằng:
>    * `gemma2:9b` không có lỗi hành vi kỳ dị (không bị kẹt vòng lặp, không hallucinate từ chối khi có dữ liệu, tuân thủ đúng định dạng tiếng Anh).
>    * Chưa có mâu thuẫn rõ ràng nào xuất hiện giữa năng lực của `gemma2:9b` và `gemini-3.5-flash-lite` trên các tác vụ đọc hiểu trực tiếp này.
> 3. **Yêu cầu đối chứng tiếp theo:** Mọi kết luận khoa học chính thức về việc thay thế mô hình bắt buộc phải dựa trên **Việc Q thẩm định thủ công ($N=20$)** hoặc kết quả benchmark mở rộng đầy đủ của Giai đoạn B/C.
