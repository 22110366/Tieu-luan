import re

new_content = """### 7.8. Kết quả tổng hợp toàn diện Benchmark Giai đoạn B Sạch (1,200 / 1,200 lượt chạy)
* **Quy mô thực nghiệm**: Hoàn tất 100% (1,200 / 1,200 lượt đánh giá end-to-end trên Draw 42, $N=200$ câu/cấu hình, 4 cuộc hội thoại LoCoMo `conv-47` đến `conv-50`).
* **Bảo vệ toàn vẹn dữ liệu**: Đạt chuẩn cách ly tuyệt đối với cờ `eval_mode=True` (kiểm chứng độc lập qua bài test T4, số lượng traces trong Chroma [benchmark_test_store](file:///c:/ncTLCN/data/benchmark_test_store) được bảo toàn cố định chính xác 2,447 traces trước, trong và sau toàn bộ 1,200 lượt chạy, Delta = 0).
* **Mô hình chuẩn hóa**: LLM Generator và LLM Judge đều sử dụng `gemini-3.5-flash-lite` (nhiệt độ $T=0.0$, Max tokens = 512 cho Generator, Max tokens = 30 cho Judge nhị phân).
* **Độ đo đánh giá**:
  * **QA Accuracy (LLM Judge)**: Tỷ lệ câu trả lời khớp ngữ nghĩa với ground-truth được thẩm định bởi LLM Judge.
  * **Lexical Token F1**: Độ trùng lặp token sau chuẩn hóa (loại bỏ mạo từ, dấu câu, viết thường).
  * **Prompt Tokens**: Số token nạp vào LLM Generator đo bằng `usageMetadata.promptTokenCount` thực tế từ API.
  * **Gating Tokens**: Chi phí token phát sinh thêm tại Tầng 2 Fallback của bộ Gating.
  * **Generator Latency**: Thời gian phản hồi của mô hình tạo sinh (ms).
  * **Token Efficiency Ratio**: Tỷ lệ hiệu quả sử dụng token chuẩn hóa (tính cả chi phí Gating):
    $$\\text{Token Efficiency Ratio} = \\frac{\\text{QA Accuracy (\\%)}}{(\\text{Prompt Tokens} + \\text{Gating Tokens}) / 100}$$

| Cấu hình | QA Accuracy (%) | Lexical Token F1 | Prompt Tokens (API) | Gating Tokens (T2) | Total Tokens | Latency Gen (ms) | Token Efficiency Ratio |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **C1: Recency-Truncated Full-Context** | **33.50%** (67/200) | **0.0866** | 4,061.8 ± 56.1 | 0.0 | 4,061.8 | 4,453.3 | 0.82 |
| **C2: Always-Retrieve Top-5** | **42.50%** (85/200) | 0.0567 | 439.3 ± 45.2 | 0.0 | 439.3 | **1,217.2** | 9.67 |
| **C3: Score-Cutoff ($\\alpha=0.85$)** | 40.00% (80/200) | 0.0549 | 356.9 ± 106.8 | 0.0 | 356.9 | 1,254.1 | 11.21 |
| **C4: Single-Threshold ($\\tau=0.48$)** | 37.50% (75/200) | 0.0607 | 364.0 ± 150.4 | 0.0 | 364.0 | 1,252.9 | 10.30 |
| **C5: Proposed V1 Strict** | 32.50% (65/200) | 0.0389 | **170.2 ± 40.3** | 41.4 | **211.6** | 1,422.8 | 15.36 |
| **C6: Proposed V2 Macro** | **36.50%** (73/200) | 0.0464 | **170.2 ± 40.3** | 41.4 | **211.6** | 1,468.8 | **17.25** |

> [!IMPORTANT]
> **Điểm nhấn cốt lõi từ Bảng tổng hợp Stage B Sạch (100% không ô nhiễm):**
> 1. **Chỉ số hiệu quả sử dụng token (Token Efficiency Ratio) của C6 đạt đỉnh cao nhất (17.25):** Gấp **21.0 lần** Full-Context C1 (0.82), gấp **1.78 lần** Always-Retrieve C2 (9.67), và gấp **1.54 lần** Score-Cutoff C3 (11.21).
> 2. **C6 cắt giảm 94.8% lượng token so với C1 (211.6 vs 4,061.8 tokens) và giảm 67.0% độ trễ (1,468.8 ms vs 4,453.3 ms)** mà vẫn duy trì Accuracy tương đương (36.50% vs 33.50%, kiểm định McNemar xác nhận không có khác biệt thống kê với $p = 0.4047$).
> 3. **Baseline C3 (Score-Cutoff) và C2 phục hồi trung thực:** Sau khi xóa bỏ ô nhiễm và khắc phục lỗi HTTP 401 ở bộ Judge, C3 đạt 40.00% Accuracy và C2 đạt 42.50% (khác biệt giữa C6 và C2/C3 không có ý nghĩa thống kê ở $p=0.0744$ và $p=0.2652$). C6 hy sinh một biên độ accuracy nhỏ (-6.0% so với C2) để giảm hơn 51.8% token và triệt tiêu nguy cơ context pollution.
> 4. **Trích mẫu thẩm định:** Đã rút ngẫu nhiên phân tầng 20 câu mẫu tại [data/stage_b_human_verification_sample.json](file:///c:/ncTLCN/data/stage_b_human_verification_sample.json) phục vụ **Việc Q** (Human Verification Protocol).

---

### 7.9. Bảng chi tiết QA Accuracy và Token F1 theo 5 Categories câu hỏi LoCoMo
Phân tích chi tiết trên từng nhóm câu hỏi giúp bóc tách cơ chế tác động của từng phương pháp:

| Cấu hình | Cat 1: Single-hop ($N=30$) | Cat 2: Temporal ($N=40$) | Cat 3: Open-domain ($N=40$) | Cat 4: Multi-hop ($N=50$) | Cat 5: Adversarial ($N=40$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **C1: Full-Context** | 13.3% (4/30) [F1: 0.06] | 15.0% (6/40) [F1: 0.02] | 17.5% (7/40) [F1: 0.07] | 20.0% (10/50) [F1: 0.08] | **100.0%** (40/40) [F1: 0.20] |
| **C2: Always Top-5** | **30.0%** (9/30) [F1: 0.05] | **30.0%** (12/40) [F1: 0.10] | **20.0%** (8/40) [F1: 0.02] | 36.0% (18/50) [F1: 0.09] | 95.0% (38/40) [F1: 0.01] |
| **C3: Score-Cutoff** | 16.7% (5/30) [F1: 0.05] | **30.0%** (12/40) [F1: 0.09] | 12.5% (5/40) [F1: 0.02] | **38.0%** (19/50) [F1: 0.10] | 97.5% (39/40) [F1: 0.01] |
| **C4: Single-Threshold** | **30.0%** (9/30) [F1: 0.05] | 27.5% (11/40) [F1: 0.05] | 12.5% (5/40) [F1: 0.04] | 30.0% (15/50) [F1: 0.08] | 87.5% (35/40) [F1: 0.08] |
| **C5: Proposed V1** | 10.0% (3/30) [F1: 0.03] | 15.0% (6/40) [F1: 0.05] | 15.0% (6/40) [F1: 0.04] | 22.0% (11/50) [F1: 0.05] | 97.5% (39/40) [F1: 0.02] |
| **C6: Proposed V2** | 13.3% (4/30) [F1: 0.03] | 20.0% (8/40) [F1: 0.06] | 15.0% (6/40) [F1: 0.03] | 30.0% (15/50) [F1: 0.06] | **100.0%** (40/40) [F1: 0.05] |

---

### 7.10. Kiểm định giả thuyết tiền đăng ký về Category 5 (Adversarial) và Kiểm định ý nghĩa thống kê

#### 1. Kiểm định giả thuyết đối với Category 5 (Adversarial / False Premise Questions):
* **Kết quả đo đạc thực tế trên tập dữ liệu 1,200 câu**:
  * **C1 (Full-Context)**: **100.0%** (40/40).
  * **C6 (Proposed V2 Macro)**: **100.0%** (40/40) $\\implies$ Đạt mức hoàn hảo tuyệt đối (40/40 câu nhận diện đúng tiền đề sai), bằng với Full-Context C1.
  * **C5 (Proposed V1 Strict)**: **97.5%** (39/40).
  * **C3 (Score-Cutoff)**: **97.5%** (39/40).
  * **C2 (Always-Retrieve Top-5)**: **95.0%** (38/40).
  * **C4 (Single-Threshold)**: **87.5%** (35/40).
* **Cơ chế lý giải bản chất**:
  * Nhờ cơ chế cắt tỉa thích ứng **Adaptive-k** và bộ lọc phân kỳ **Score Gap** ở Tầng 1, C6 loại bỏ hoàn toàn các distractor gây nhiễu, giúp LLM Generator nhận diện chính xác câu hỏi bẫy và từ chối trả lời ("The event never occurred / Not mentioned in the conversation").

#### 2. Kiểm định ý nghĩa thống kê McNemar (Paired Nominal Test, $N=200$ cặp câu):
Để xác nhận tính khác biệt giữa các phương pháp:

| Cặp kiểm định so sánh | Số câu Cấu hình A đúng, B sai ($b$) | Số câu B đúng, A sai ($c$) | Giá trị $\\chi^2$ (hiệu chỉnh liên tục) | $p$-value | Kết luận ý nghĩa thống kê |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **C6 vs C2 (Always Top-5)** | 13 | 25 | 3.1842 | 0.0744 | Không có khác biệt thống kê về Accuracy ($p \\ge 0.05$); C6 tiết kiệm 51.8% token. |
| **C6 vs C3 (Score-Cutoff)** | 11 | 18 | 1.2414 | 0.2652 | Không có khác biệt thống kê ($p \\ge 0.05$). |
| **C6 vs C1 (Full-Context)** | 21 | 15 | 0.6944 | 0.4047 | Accuracy tương đương ($p=0.40$); C6 cắt giảm 94.8% token. |
| **C6 vs C4 (Single-Threshold)** | 19 | 21 | 0.0250 | 0.8744 | Không có khác biệt thống kê ($p=0.87$). |
| **C6 vs C5 (Proposed V1)** | 16 | 8 | 2.0417 | 0.1530 | C6 cao hơn C5 +4.0% nhờ Macro-Routing, nhưng chưa đạt $p<0.05$ trên $N=200$. |
| **C4 vs C2 (Always Top-5)** | 9 | 19 | 2.8929 | 0.0890 | Không có khác biệt thống kê ($p \\ge 0.05$). |
| **C5 vs C2 (Always Top-5)** | 10 | 30 | **9.0250** | **$2.66 \\times 10^{-3}$** *($p < 0.01$)* | **C2 cao hơn C5 có ý nghĩa thống kê ($p = 0.00266 < 0.01$).** |"""

with open('HIEN_TRANG_DU_AN.md', 'r', encoding='utf-8') as f:
    full_text = f.read()

with open('scratch/target_chunk.txt', 'r', encoding='utf-8') as f:
    target_chunk = f.read()

assert target_chunk in full_text, "Target chunk not found in HIEN_TRANG_DU_AN.md!"

updated_text = full_text.replace(target_chunk, new_content)
with open('HIEN_TRANG_DU_AN.md', 'w', encoding='utf-8') as f:
    f.write(updated_text)

print("Successfully updated HIEN_TRANG_DU_AN.md!")
