import sys

# Script cập nhật HIEN_TRANG_DU_AN.md và NHAT_KY_HOAT_DONG.md với số liệu sạch Giai đoạn B Lần 3

new_section_7_8_to_end = """### 7.8. Kết quả tổng hợp toàn diện Benchmark Giai đoạn B Sạch Lần 3 (1,200 / 1,200 lượt chạy)
* **Quy mô thực nghiệm**: Hoàn tất 100% (1,200 / 1,200 lượt đánh giá end-to-end trên Draw 42, $N=200$ câu/cấu hình, 4 cuộc hội thoại LoCoMo `conv-47` đến `conv-50`).
* **Bảo vệ toàn vẹn dữ liệu**: Đạt chuẩn cách ly tuyệt đối với cờ `eval_mode=True` (số lượng traces trong Chroma [benchmark_test_store](file:///c:/ncTLCN/data/benchmark_test_store) được bảo toàn cố định chính xác 2,447 traces trước, trong và sau toàn bộ 1,200 lượt chạy, Delta = 0).
* **Chuẩn hóa ngôn ngữ 100%**: Đã loại bỏ hoàn toàn biến nhiễu lẫn lộn ngôn ngữ (Confounder) bằng cách chuẩn hóa header `### RETRIEVED MEMORY SEGMENTS:` và chỉ thị ép tiếng Anh cố định trong `dual_memory_agent.py`. Tỷ lệ lẫn tiếng Việt trên toàn bộ 1,200 bản ghi đạt **0.0% trên cả 6 cấu hình**.
* **Mô hình chuẩn hóa**: LLM Generator và LLM Judge đều sử dụng `gemini-3.5-flash-lite` (nhiệt độ $T=0.0$, Max tokens = 512 cho Generator, Max tokens = 30 cho Judge nhị phân).

| Cấu hình | QA Accuracy (%) | Lexical Token F1 | Prompt Tokens (API) | Gating Tokens (T2) | Total Tokens | Latency Gen (ms) | Token Efficiency Ratio |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **C1: Recency-Truncated Full-Context** | **30.50%** (61/200) | 0.0899 | 3,844.9 ± 49.2 | 0.0 | 3,844.9 | 2,470.3 | 0.79 |
| **C2: Always-Retrieve Top-5** | **37.00%** (74/200) | **0.1454** | 419.3 ± 45.2 | 0.0 | 419.3 | **1,510.2** | 8.82 |
| **C3: Score-Cutoff ($\alpha=0.85$)** | 35.50% (71/200) | 0.1408 | 339.4 ± 104.0 | 0.0 | 339.4 | 1,628.1 | 10.46 |
| **C4: Single-Threshold ($\tau=0.48$)** | 36.50% (73/200) | 0.1392 | 349.1 ± 140.7 | 0.0 | 349.1 | 1,761.0 | 10.45 |
| **C5: Proposed V1 Strict** | 29.50% (59/200) | 0.1030 | **159.5 ± 36.5** | 41.4 | **200.9** | 2,109.3 | 14.68 |
| **C6: Proposed V2 Macro** | **30.00%** (60/200) | 0.1163 | **159.5 ± 36.5** | 41.4 | **200.9** | 2,060.3 | **14.93** |

> [!IMPORTANT]
> **Điểm nhấn cốt lõi từ Bảng tổng hợp Stage B Sạch (100% tiếng Anh, 0% Confounder):**
> 1. **Chỉ số hiệu quả sử dụng token (Token Efficiency Ratio) của C6 đạt đỉnh cao nhất (14.93):** Gấp **18.9 lần** Full-Context C1 (0.79), gấp **1.69 lần** Always-Retrieve C2 (8.82), và gấp **1.43 lần** Score-Cutoff C3 (10.46).
> 2. **C6 cắt giảm 94.77% lượng token so với C1 (200.9 vs 3,844.9 tokens)** mà vẫn duy trì Accuracy tương đương về mặt thống kê (**30.00% vs 30.50%**, kiểm định McNemar xác nhận $p = 1.000$, $\chi^2 = 0.000$).
> 3. **Lexical F1 tăng vọt trên toàn bộ các cấu hình Retrieval:** Khi toàn bộ câu trả lời được sinh bằng tiếng Anh thuần túy, Lexical Token F1 của C2, C3, C4 tăng từ ~0.05 lên **0.1454, 0.1408, 0.1392** (gấp 2.5 lần so với khi bị lẫn tiếng Việt), chứng minh các thực thể và từ khóa tiếng Anh đã khớp chính xác với Ground Truth.
> 4. **Đánh đổi khoa học trung thực:** C6 tiết kiệm 52.1% token so với C2 (200.9 vs 419.3 tokens), nhưng đánh đổi một biên độ Accuracy (-7.0% so với C2, $p = 0.0216 < 0.05$) chủ yếu ở các câu hỏi Multi-hop phức tạp cần nạp đủ 5 chunks.

---

### 7.9. Bảng chi tiết QA Accuracy và Token F1 theo 5 Categories câu hỏi LoCoMo

| Cấu hình | Cat 1: Single-hop ($N=30$) | Cat 2: Temporal ($N=40$) | Cat 3: Open-domain ($N=40$) | Cat 4: Multi-hop ($N=50$) | Cat 5: Adversarial ($N=40$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **C1: Full-Context** | 13.3% (4/30) [F1: 0.07] | 5.0% (2/40) [F1: 0.01] | **25.0%** (10/40) [F1: 0.08] | 14.0% (7/50) [F1: 0.06] | 95.0% (38/40) [F1: 0.24] |
| **C2: Always Top-5** | 10.0% (3/30) [F1: 0.10] | **27.5%** (11/40) [F1: 0.13] | 20.0% (8/40) [F1: 0.07] | **28.0%** (14/50) [F1: 0.15] | 95.0% (38/40) [F1: 0.26] |
| **C3: Score-Cutoff** | 13.3% (4/30) [F1: 0.09] | 25.0% (10/40) [F1: 0.11] | 15.0% (6/40) [F1: 0.07] | 24.0% (12/50) [F1: 0.15] | 97.5% (39/40) [F1: 0.26] |
| **C4: Single-Threshold** | **20.0%** (6/30) [F1: 0.09] | 22.5% (9/40) [F1: 0.10] | 17.5% (7/40) [F1: 0.06] | 24.0% (12/50) [F1: 0.14] | 97.5% (39/40) [F1: 0.29] |
| **C5: Proposed V1** | 0.0% (0/30) [F1: 0.06] | 15.0% (6/40) [F1: 0.04] | 12.5% (5/40) [F1: 0.05] | 16.0% (8/50) [F1: 0.08] | **100.0%** (40/40) [F1: 0.28] |
| **C6: Proposed V2** | 3.3% (1/30) [F1: 0.06] | 15.0% (6/40) [F1: 0.05] | 7.5% (3/40) [F1: 0.06] | 20.0% (10/50) [F1: 0.08] | **100.0%** (40/40) [F1: 0.32] |

---

### 7.10. Kiểm định giả thuyết tiền đăng ký về Category 5 và Kiểm định McNemar

#### 1. Kiểm định Category 5 (Adversarial / False Premise Questions):
* **C6 (Proposed V2 Macro)** và **C5 (Proposed V1 Strict)**: Đều đạt **100.0% Accuracy** (40/40 câu đúng tuyệt đối), nhận diện hoàn hảo tiền đề sai và từ chối sinh ảo giác.
* C3 đạt 97.5% (39/40), C2 và C1 đạt 95.0% (38/40), C4 đạt 97.5% (39/40).
* C6 và C5 dẫn đầu tuyệt đối ở khả năng kháng hallucination trên câu hỏi bẫy.

#### 2. Kiểm định ý nghĩa thống kê McNemar (Paired Nominal Test, $N=200$ cặp câu):

| Cặp kiểm định so sánh | A đúng, B sai ($b$) | B đúng, A sai ($c$) | Giá trị $\chi^2$ | $p$-value | Kết luận ý nghĩa thống kê |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **C6 vs C2 (Always Top-5)** | 9 | 23 | 5.2812 | **0.0216** | **C2 cao hơn C6 có ý nghĩa thống kê ($p < 0.05$); C6 tiết kiệm 52.1% token.** |
| **C6 vs C3 (Score-Cutoff)** | 8 | 19 | 3.7037 | 0.0543 | Khác biệt sát ngưỡng nhưng chưa đạt $p < 0.05$; C6 tiết kiệm 40.8% token. |
| **C6 vs C1 (Full-Context)** | 16 | 17 | 0.0000 | **1.0000** | **Accuracy hoàn toàn tương đương ($p = 1.000$); C6 cắt giảm 94.77% token.** |
| **C6 vs C4 (Single-Threshold)** | 7 | 20 | 5.3333 | **0.0209** | C4 cao hơn C6 có ý nghĩa ($p < 0.05$); C6 tiết kiệm 42.5% token. |
| **C6 vs C5 (Proposed V1)** | 5 | 4 | 0.0000 | 1.0000 | Tương đương thống kê ($p = 1.000$). |
| **C4 vs C2 (Always Top-5)** | 7 | 8 | 0.0000 | 1.0000 | Tương đương thống kê ($p = 1.000$). |
| **C5 vs C2 (Always Top-5)** | 6 | 21 | 7.2593 | **0.0071** | **C2 cao hơn C5 có ý nghĩa thống kê ($p < 0.01$).** |

---

### 7.11. Cập nhật Bảng Truy vết Cơ sở Thiết kế (Traceability Table) cho Giai đoạn B
Theo đúng Quy tắc Nghiên cứu (Mục 3 [GEMINI.md](file:///c:/ncTLCN/GEMINI.md)), các số liệu thực nghiệm và quyết định thiết kế Giai đoạn B được đối chiếu tương ứng vào Dòng 21 của [BANG_TRUY_VET_CO_SO.md](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md):
* Toàn bộ mã nguồn chạy benchmark: [scratch/run_stage_b_benchmark.py](file:///c:/ncTLCN/scratch/run_stage_b_benchmark.py).
* Toàn bộ file log thô 1,200 records sạch 100%: [data/benchmark_stage_b_runs.jsonl](file:///c:/ncTLCN/data/benchmark_stage_b_runs.jsonl).
* Script phân tích định lượng và kiểm định thống kê: [scratch/analyze_clean_stage_b_full.py](file:///c:/ncTLCN/scratch/analyze_clean_stage_b_full.py).

---

### 7.12. Loại bỏ hoàn toàn Confounding Bias về Ngôn ngữ và Kiểm soát Non-Determinism
1. **Triệt tiêu hoàn toàn biến gây nhiễu ngôn ngữ:**  
   Sau khi chuẩn hóa header `### RETRIEVED MEMORY SEGMENTS:` và áp dụng chỉ thị `"Always respond strictly in English."` trong [dual_memory_agent.py](file:///c:/ncTLCN/dual_memory_agent.py), quét 100% 1,200 bản ghi xác nhận: **0.0% lẫn tiếng Việt trên toàn bộ 6 cấu hình**. Toàn bộ kết quả so sánh giữa C1-C6 hiện tại là hoàn toàn công bằng và thuần nhất về ngôn ngữ.
2. **Hiện tượng non-determinism ở temperature=0.0:**  
   `[(b) SUY LUẬN CỦA AGENT]` Được giải thích bởi đặc tính dấu phẩy động không kết hợp và định tuyến cụm GPU đám mây. Đã xác lập đúng mức độ bằng chứng: Cần $K \ge 3$ lần chạy lặp ở benchmark Tuần 6-7 để ước lượng phương sai chính thức.

---

### 7.13. Kết quả Thẩm định Thủ công (Human Verification) 20 Câu Mẫu (Việc Q) trên Dữ liệu Sạch Lần 3
Tuân thủ Mục 7 Quy tắc Nghiên cứu ([GEMINI.md](file:///c:/ncTLCN/GEMINI.md)), 20 câu mẫu phân tầng mới được rút tại [data/stage_b_human_verification_sample.json](file:///c:/ncTLCN/data/stage_b_human_verification_sample.json):
* **Tỷ lệ đồng thuận Human - Judge:** Đạt **20 / 20 câu (100.0% Agreement)**!
* **Tỷ lệ lẫn lộn ngôn ngữ:** **0 / 20 câu (0.0%)**.
* **Hiệu quả khắc phục sai lệch của Judge:** Cả 2 ca lỗi của LLM Judge ở đợt chạy trước (Mẫu 1 và Mẫu 15, khi Judge bị đánh lừa bởi câu từ chối tiếng Việt) đã **biến mất hoàn toàn**. Khi câu trả lời ở dạng tiếng Anh thuần túy, LLM Judge (`gemini-3.5-flash-lite`) đã đánh giá chính xác 100% so với thẩm định của con người.
"""

with open('HIEN_TRANG_DU_AN.md', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace from ### 7.8 to end
split_marker = "### 7.8. Kết quả tổng hợp toàn diện Benchmark Giai đoạn B"
if split_marker in content:
    pre_content = content.split(split_marker)[0]
    new_content = pre_content.rstrip() + "\n" + new_section_7_8_to_end.strip() + "\n"
    with open('HIEN_TRANG_DU_AN.md', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("Updated HIEN_TRANG_DU_AN.md successfully.")
else:
    print("Split marker not found!")
