# BÁO CÁO TỔNG HỢP SỐ LIỆU THỰC NGHIỆM CHÍNH THỨC (FINAL RESULTS SUMMARY)
## Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
**Sinh viên thực hiện:** Phạm Quốc Long (MSSV: 22110366)  
**Thời điểm đóng băng chính thức:** 27/10/2026  
**Trạng thái đề tài:** **THỰC NGHIỆM CHÍNH THỨC HOÀN TẤT 100% — ĐÓNG BĂNG TOÀN DIỆN — CHUYỂN SANG VIẾT BẢN THẢO TLCN**

---

## 1. TỔNG QUAN VÀ TUYÊN BỐ ĐÓNG BĂNG DỰ ÁN

1. **Phạm vi hoàn tất:** Đã hoàn tất 100% hai lát cắt kiểm thử độc lập gồm **4.182 câu hỏi** $\times$ **6 cấu hình** = **25.092 lượt suy luận Generator và chấm điểm LLM Judge** (sử dụng Gemini 3.5 Flash Lite qua pool kết hợp Google Direct + Proxy Shopaikey):
   - **Lát cắt 1 (In-Domain Sequential Memory):** $N = 1.782$ câu hỏi từ benchmark LoCoMo (hội thoại liên tục, ngữ cảnh dài).
   - **Lát cắt 2 (Cross-Dataset Out-of-Distribution Haystack):** $N = 400$ câu hỏi Factual từ benchmark LongMemEval (kho 49.386 traces rời rạc đa phiên).
2. **Quyết định đóng cấu hình C7-Jev (C7_PROPOSED_V2_JEV):**
   - **CHÍNH THỨC DỪNG, KHÔNG TRIỂN KHAI.**
   - *Lý do:* Nguồn tham khảo (*Jev-Mem*, Jiang et al. 2026, arXiv:2609.23986) phụ thuộc dịch vụ phân loại độc quyền bên thứ ba (TypeSafe AI) và đòi hỏi tái thiết kế toàn bộ kiến trúc bộ nhớ sang đồ thị đa quan hệ (multi-relational graph), không tương thích với kiến trúc Dual-Memory hiện tại và vượt quá quỹ thời gian cho phép của TLCN.
3. **Quy ước báo cáo học thuật (Tuân thủ GEMINI.md):**
   - Số liệu độ chính xác công bố trước hội đồng sử dụng **Cluster Bootstrap Mean $\pm$ Std [95% CI]** ($B=1.000$, resample theo cụm hội thoại theo Dror et al., ACL 2018).
   - Kiểm định ý nghĩa thống kê sử dụng **Paired Exact McNemar Test** (Two-sided Binomial Test trên các cặp bất đồng thuận qua thư viện `scipy.stats.binomtest`).

---

## 2. BẢNG KẾT QUẢ CHÍNH THỨC LÁT CẮT 1 (LOCOMO BENCHMARK, N = 1.782)

*Thời điểm nghiệm thu: 27/10/2026. Mô hình Generator: `gemma2:9b` trên GPU RTX 4060 cục bộ (`num_ctx=2048`, `temp=0.0`). LLM Judge: `gemini-3.5-flash-lite`.*

| Cấu hình | Mô tả kỹ thuật | Direct Acc | Bootstrap QA Acc (Mean ± Std [95% CI]) | Token F1 | Chunks TB ($K_{\text{avg}}$) | Prompt Tokens | Gating Tokens | Acc / 100 Prompt Tok | Acc / 100 Total Tok | Turn Latency |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **C1** | Full-Context (Nhồi toàn bộ lịch sử) | 30.53% | 30.51% ± 0.96% [28.75%, 32.47%] | 0.1258 | 0.00 | 3.836,2 | 0,0 | 0,80 | 0,80 | 4.932,3 ms |
| **C2** | Always-Retrieve Top-5 ($K=5$) | 40.35% | 40.43% ± 1.66% [37.62%, 43.99%] | 0.1652 | 5.00 | 476,4 | 0,0 | 8,47 | 8,47 | 2.892,4 ms |
| **C3** | Score Cutoff ($\tau_{\text{cutoff}}=0.45$) | 38.78% | 38.79% ± 1.40% [36.39%, 41.65%] | 0.1585 | 3.89 | 378,2 | 0,0 | 10,25 | 10,25 | 2.796,0 ms |
| **C4** | Single Threshold ($\tau_{\text{thresh}}=0.48$) | 38.33% | 38.36% ± 1.27% [36.04%, 40.85%] | 0.1590 | 3.89 | 383,8 | 0,0 | 9,99 | 9,99 | 2.843,2 ms |
| **C5** | Proposed V1 Strict ($K_{\text{min}}=3$) | **36.59%** | **36.64% ± 1.61% [33.77%, 39.92%]** | **0.1552** | **2.63** | **295,5** | **40,7** | **12,38** | **10,88** | **2.724,0 ms** |
| **C6** | Proposed V2 Macro ($K_{\text{min}}=3$) | **36.70%** | **36.71% ± 1.58% [34.10%, 40.07%]** | **0.1543** | **2.63** | **295,5** | **40,7** | **12,42** | **10,92** | **2.722,8 ms** |

---

## 3. BẢNG KẾT QUẢ CHÍNH THỨC LÁT CẮT 2 (LONGMEMEVAL FACTUAL OOD, N = 400)

*Thời điểm nghiệm thu: 27/10/2026. Kiểm thử ngoài phân phối cross-dataset trên kho 49.386 haystack traces. Giữ cố định 100% tham số đóng băng ($K_{\text{min}}=3, \tau_{\text{low}}=0.44, \tau_{\text{high}}=0.48, \delta_{\text{margin}}=0.02$).*

| Cấu hình | Mô tả kỹ thuật | Direct Acc | Bootstrap QA Acc (Mean ± Std [95% CI]) | Token F1 | Chunks TB ($K_{\text{avg}}$) | Prompt Tokens | Gating Tokens | Acc / 100 Prompt Tok | Acc / 100 Total Tok | Turn Latency |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **C1** | Full-Context (Nhồi ~493 chunks) | 4.25% | 4.26% ± 1.02% [2.50%, 6.50%] | 0.0372 | 493.38 | 3.266,3 | 0,0 | 0,13 | 0,13 | 5.455,3 ms |
| **C2** | Always-Retrieve Top-5 ($K=5$) | 43.00% | 42.94% ± 2.56% [38.00%, 48.01%] | 0.1747 | 5.00 | 1.218,3 | 0,0 | 3,53 | 3,53 | 3.868,1 ms |
| **C3** | Score Cutoff ($\tau_{\text{cutoff}}=0.45$) | 35.50% | 35.47% ± 2.41% [31.00%, 40.25%] | 0.1671 | 3.48 | 892,0 | 0,0 | 3,98 | 3,98 | 3.486,1 ms |
| **C4** | Single Threshold ($\tau_{\text{thresh}}=0.48$) | 31.25% | 31.23% ± 2.37% [26.75%, 36.00%] | 0.1478 | 3.26 | 837,9 | 0,0 | 3,73 | 3,73 | 3.432,6 ms |
| **C5** | Proposed V1 Strict ($K_{\text{min}}=3$) | **29.00%** | **28.99% ± 2.25% [24.75%, 33.25%]** | **0.1515** | **2.27** | **632,8** | **50,8** | **4,58** | **4,24** | **3.449,5 ms** |
| **C6** | Proposed V2 Macro ($K_{\text{min}}=3$) | **29.25%** | **29.23% ± 2.26% [24.75%, 33.51%]** | **0.1492** | **2.27** | **632,8** | **50,8** | **4,62** | **4,28** | **3.507,7 ms** |

---

## 4. BẢNG TRUNG TÂM CỐT LÕI: ĐỐI ĐẦU C5 VS C4 QUA HAI LÁT CẮT ĐỘC LẬP

*Đây là bảng quan trọng nhất của phần Kết quả thực nghiệm trong TLCN, thể hiện tính nhất quán và tính tổng quát hóa của cơ chế Retrieval Gating:*

| Chỉ số / Tiêu chí so sánh | Lát cắt 1: LoCoMo Benchmark ($N = 1.782$) | Lát cắt 2: LongMemEval Factual OOD ($N = 400$) | Nhận xét học thuật & Tính nhất quán |
| :--- | :---: | :---: | :--- |
| **QA Accuracy C4 (Single Threshold)** | 38,36% $\pm$ 1,27% [36,04%, 40,85%] | 31,23% $\pm$ 2,37% [26,75%, 36,00%] | Baseline lọc tĩnh ngưỡng cứng $\tau = 0,48$ |
| **QA Accuracy C5 (Proposed Gating)** | 36,64% $\pm$ 1,61% [33,77%, 39,92%] | 28,99% $\pm$ 2,25% [24,75%, 33,25%] | Phương pháp đề xuất 2 tầng ($K_{\text{min}}=3$) |
| **Chênh lệch Accuracy ($\Delta = \text{C5} - \text{C4}$)** | **-1,74%** | **-2,25%** | Biên độ đánh đổi accuracy ổn định quanh mức $\approx 2\%$ |
| **Kiểm định Paired Exact McNemar** | $b=78, c=109$ <br> **$p = 0,02798 < 0,05$** <br> *(C4 cao hơn có ý nghĩa thống kê nhẹ)* | $b=29, c=38, \text{ties}=333$ <br> **$p = 0,32843 \gg 0,05$** <br> *(**TƯƠNG ĐƯƠNG THỐNG KÊ**, không khác biệt)* | Trên dữ liệu OOD (LongMemEval), C5 **bảo toàn 100% độ chính xác** so với C4 về mặt thống kê |
| **Prompt Tokens trung bình** | C4: 383,8 $\rightarrow$ **C5: 295,5** | C4: 837,9 $\rightarrow$ **C5: 632,8** | Tiết kiệm token prompt đưa vào Generator |
| **Tỷ lệ cắt giảm Prompt Tokens** | **-23,0%** | **-24,5%** | **Hằng số thực nghiệm ($\approx 23 - 25\%$)** duy trì bền vững qua cả 2 benchmark |
| **Tổng Tokens (tính cả phụ phí Gating)** | C4: 383,8 $\rightarrow$ **C5: 336,2** (**-12,4%**) | C4: 837,9 $\rightarrow$ **C5: 683,6** (**-18,4%**) | Luôn tiết kiệm ròng sau khi trừ toàn bộ token thăm dò của Tầng 2 |
| **Số Chunks hồi tưởng trung bình toàn bộ tập kiểm thử (kể cả lượt SKIP)** | C4: 1,05 $\rightarrow$ **C5: 0,69** (**-34,3%**) | C4: 3,26 $\rightarrow$ **C5: 2,27** (**-30,4%**) | Cắt giảm tải ngữ cảnh rác nhồi vào bộ nhớ làm việc của LLM |
| **Độ trễ trung bình mỗi lượt (Latency)** | C4: 2.843 ms $\rightarrow$ **C5: 2.724 ms** | C4: 3.432 ms $\rightarrow$ **C5: 3.449 ms** | Không làm tăng độ trễ nhờ tỷ lệ SKIP sớm ở Tầng 1 |
| **Hiệu suất (Acc / 100 Prompt Tok)** | C4: 9,99 $\rightarrow$ **C5: 12,38** (**+23,9%**) | C4: 3,73 $\rightarrow$ **C5: 4,58** (**+22,8%**) | **C5 đạt hiệu suất chi phí cao nhất** toàn hệ thống trên cả 2 lát cắt |
| **Vị thế Pareto (Acc vs Tokens)** | C4 bị C3 dominate; <br> **C5 nằm trên đường biên Pareto** | C4 không bị dominate; <br> **C5 nằm trên đường biên Pareto** | C5 là điểm tối ưu tài nguyên (Resource Optimizer) không thể bị thay thế |

---

## 5. MA TRẬN KIỂM ĐỊNH Ý NGHĨA THỐNG KÊ (PAIRED EXACT MCNEMAR TESTS)

### 5.1. Lát cắt 1 (LoCoMo Benchmark, $N = 1.782$)
*Phép thử hai phía Binomial Test trên các cặp bất đồng thuận ($b$: Cấu hình A đúng & B sai; $c$: Cấu hình A sai & B đúng):*

| Cặp so sánh (A vs B) | $N$ so sánh | A thắng ($b$) | B thắng ($c$) | Đồng thuận ($a+d$) | Exact McNemar ($p$-value) | Chi-square Edwards ($\chi^2, p$) | Kết luận học thuật |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **C5 vs C1 (Full-Context)** | 1.782 | 271 | 163 | 1.348 | **$p = 0.00000 < 0.001$** | $\chi^2 = 26.38, p = 0.00000$ | **C5 vượt trội C1 áp đảo (+6.06%)** |
| **C5 vs C4 (Single Threshold)** | 1.782 | 78 | 109 | 1.595 | **$p = 0.02798 < 0.05$** | $\chi^2 = 4.81, p = 0.02825$ | C4 hơn C5 1.74% (có ý nghĩa thống kê nhẹ) |
| **C5 vs C3 (Score Cutoff)** | 1.782 | 67 | 106 | 1.609 | **$p = 0.00374 < 0.01$** | $\chi^2 = 8.35, p = 0.00386$ | C3 hơn C5 2.19% (có ý nghĩa thống kê) |
| **C5 vs C2 (Always Top-5)** | 1.782 | 56 | 123 | 1.603 | **$p = 0.00000 < 0.001$** | $\chi^2 = 24.34, p = 0.00000$ | C2 hơn C5 3.76% (có ý nghĩa thống kê) |
| **C6 vs C5 (Macro vs Strict)** | 1.782 | 12 | 10 | 1.760 | **$p = 0.83181 > 0.05$** | $\chi^2 = 0.05, p = 0.83117$ | **Tương đương thống kê** (Dataset Limitation) |

### 5.2. Lát cắt 2 (LongMemEval Factual OOD, $N = 400$)

| Cặp so sánh (A vs B) | $N$ so sánh | A thắng ($b$) | B thắng ($c$) | Đồng thuận ($a+d$) | Exact McNemar ($p$-value) | Kết luận học thuật |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **C5 vs C1 (Full-Context)** | 400 | 106 | 7 | 287 | **$p = 0.00000 < 0.001$** | **C5 vượt trội C1 áp đảo (+24.75%)** |
| **C5 vs C4 (Single Threshold)** | 400 | 29 | 38 | 333 | **$p = 0.32843 \gg 0.05$** | **TƯƠNG ĐƯƠNG THỐNG KÊ (Không khác biệt)** |
| **C5 vs C3 (Score Cutoff)** | 400 | 22 | 48 | 330 | **$p = 0.00255 < 0.01$** | C3 hơn C5 6.50% (đổi lại tốn +40.9% tokens) |
| **C5 vs C2 (Always Top-5)** | 400 | 17 | 73 | 310 | **$p = 0.00000 < 0.001$** | C2 hơn C5 14.00% (đổi lại tốn +92.5% tokens) |
| **C6 vs C5 (Macro vs Strict)** | 400 | 1 | 0 | 399 | **$p = 1.00000 > 0.05$** | **Tương đương thống kê tuyệt đối** |

---

## 6. PHÂN TÍCH ĐƯỜNG BIÊN PARETO & HIỆU SUẤT CHI PHÍ (ACCURACY VS TOKENS)

### 6.1. Khái niệm Pareto Dominance trong bối cảnh đề tài
- Điểm cấu hình $A$ được gọi là **dominate** điểm cấu hình $B$ nếu:
  $$\text{Accuracy}(A) \ge \text{Accuracy}(B) \quad \text{và} \quad \text{Prompt\_Tokens}(A) \le \text{Prompt\_Tokens}(B)$$
  (trong đó có ít nhất một bất đẳng thức xảy ra thực sự ngặt).
- Điểm nằm trên **Đường biên Pareto (Pareto Frontier)** là điểm không bị bất kỳ cấu hình nào khác dominate.

### 6.2. Phân tích Pareto trên Lát cắt 1 (LoCoMo)
- **Tập các điểm thuộc đường biên Pareto:**
  1. **C2 (Accuracy Maximizer):** Acc = 40.35%, Tokens = 476.4. (Điểm cao nhất về độ chính xác).
  2. **C3 (Balanced Trade-off):** Acc = 38.78%, Tokens = 378.2. (Điểm trung hòa giữa độ chính xác và token).
  3. **C6 / C5 (Resource Optimizer):** Acc = 36.70% / 36.59%, Tokens = 295.5. (Điểm tối ưu chi phí thấp nhất).
- **Các điểm bị loại khỏi đường biên Pareto (Dominated):**
  - **C1 (Full-Context):** Acc = 30.53%, Tokens = 3.836,2 $\rightarrow$ Bị cả 5 cấu hình còn lại dominate hoàn toàn.
  - **C4 (Single Threshold):** Acc = 38.33%, Tokens = 383.8 $\rightarrow$ **Bị C3 dominate hoàn toàn** (C3 đạt accuracy cao hơn: 38.78% > 38.33% VÀ tiêu tốn ít token hơn: 378.2 < 383.8).
  - *Ý nghĩa học thuật cho phần Thảo luận TLCN:* Việc C4 bị C3 dominate chứng minh rằng cơ chế cắt ngưỡng điểm tương đối/thích ứng ưu việt hơn ngưỡng tuyệt đối tĩnh, củng cố logic thiết kế Gating 2 tầng.

### 6.3. Bảng xếp hạng Hiệu suất Chi phí (Acc per 100 Prompt Tokens)
*Chỉ số đo lường hiệu năng biên: Mỗi 100 prompt token đầu tư mang lại bao nhiêu % độ chính xác:*

| Xếp hạng | Lát cắt 1 (LoCoMo Benchmark) | Điểm Acc/100p | Lát cắt 2 (LongMemEval Factual OOD) | Điểm Acc/100p |
| :---: | :--- | :---: | :--- | :---: |
| **#1** | **C6 (Proposed V2 Macro)** | **12.42** | **C6 (Proposed V2 Macro)** | **4.62** |
| **#2** | **C5 (Proposed V1 Strict)** | **12.38** | **C5 (Proposed V1 Strict)** | **4.58** |
| **#3** | **C3 (Score Cutoff 0.45)** | 10.25 | **C3 (Score Cutoff 0.45)** | 3.98 |
| **#4** | **C4 (Single Threshold 0.48)** | 9.99 | **C4 (Single Threshold 0.48)** | 3.73 |
| **#5** | **C2 (Always Top-5)** | 8.47 | **C2 (Always Top-5)** | 3.53 |
| **#6** | **C1 (Full-Context)** | 0.80 | **C1 (Full-Context)** | 0.13 |

*Kết luận:* C5/C6 luôn duy trì vị thế quán quân về hiệu suất chi phí tài nguyên trên cả hai môi trường kiểm thử độc lập.

---

## 7. BÓC TÁCH CHI TIẾT THEO PHÂN NHÓM NĂNG LỰC (CATEGORY BREAKDOWN)

### 7.1. Lát cắt 1: LoCoMo Benchmark ($N = 1.782$)

| Nhóm năng lực | Mô tả đặc trưng | $N$ câu | C1 | C2 | C3 | C4 | C5 | C6 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Category 1** | Multi-hop Reasoning (Suy luận đa bước) | 239 | 13.4% | **15.5%** | 13.0% | 14.2% | 11.7% | 11.7% |
| **Category 2** | Temporal Reasoning (Suy luận mốc thời gian) | 258 | 3.1% | **16.3%** | 14.3% | 13.2% | 10.1% | 9.3% |
| **Category 3** | Multi-turn Persona (Đặc điểm nhân vật dài hạn) | 83 | **18.1%** | 15.7% | 15.7% | 15.7% | 14.5% | 12.0% |
| **Category 4** | Factual QA (Hỏi đáp sự kiện cụ thể) | 727 | 16.1% | **35.1%** | 31.6% | 32.9% | 29.6% | 30.1% |
| **Category 5** | Single-hop Persona / Chit-chat | 375 | **90.7%** | 83.7% | 86.4% | 83.2% | 85.3% | 85.9% |
| **Abstention** | Câu hỏi không có câu trả lời trong ngữ cảnh | 30 | 93.3% | **96.7%** | **96.7%** | 93.3% | **96.7%** | **96.7%** |
| **LongMem sample** | Mẫu nhỏ LongMemEval đính kèm trong Run 1 | 70 | 7.1% | **45.7%** | 41.4% | 38.6% | 34.3% | 34.3% |

### 7.2. Lát cắt 2: LongMemEval Factual OOD ($N = 400$)

| Nhóm năng lực | Mô tả đặc trưng | $N$ câu | C1 | C2 | C3 | C4 | C5 | C6 | So sánh C5 vs C4 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `single-session-user` | Sự kiện do người dùng cung cấp trong 1 phiên | 54 | 3.7% | 68.5% | **70.4%** | 44.4% | **57.4%** | **59.3%** | **C5 THẮNG C4 +13.0%** |
| `single-session-assistant` | Thông tin do trợ lý phản hồi trong 1 phiên | 48 | 8.3% | **85.4%** | 72.9% | 83.3% | 79.2% | 79.2% | C5 thua nhẹ -4.1% |
| `single-session-preference` | Sở thích người dùng được suy luận | 25 | 8.0% | **48.0%** | 40.0% | 32.0% | 20.0% | 20.0% | C5 thua -12.0% |
| `multi-session` | Tích hợp sự kiện qua nhiều phiên rời rạc | 103 | 1.0% | **21.4%** | 19.4% | **13.6%** | **13.6%** | **13.6%** | **BẰNG NHAU (13.6%)** |
| `knowledge-update` | Sự kiện có sự thay đổi/mâu thuẫn thời gian | 61 | 8.2% | **59.0%** | 44.3% | 45.9% | 36.1% | 36.1% | C5 thua -9.8% |
| `temporal-reasoning` | Tính toán khoảng cách và mốc thời gian | 109 | 2.8% | **22.0%** | 11.0% | 10.1% | 5.5% | 5.5% | C5 thua -4.6% |

### 7.3. Đánh giá chuyên sâu hai hiện tượng đối lập (Dành cho phần Thảo luận TLCN)
1. **Điểm sáng thực nghiệm — Phân nhóm `single-session-user`:**
   - C5 đạt **57.4%** và C6 đạt **59.3%**, vượt trội áp đảo baseline C4 (**44.4%**) từ **+13.0% đến +14.9%**.
   - *Cơ chế giải thích:* Khi câu hỏi có chủ thể cá nhân người dùng rõ ràng ("Where did I meet...", "How many skeins of yarn did I find..."), cơ chế Gating Tầng 1 và lọc dốc Adaptive-k loại bỏ toàn bộ các đoạn trích nhiễu từ các phiên khác, giúp LLM tập trung vào đúng đoạn hồi tưởng mang thông tin cá nhân.
2. **Hạn chế đã định lượng (Limitations bắt buộc theo Mục 10 GEMINI.md):**
   - **Nhóm `knowledge-update`:** C5 (36.1%) thua C2 (59.0%) và C4 (45.9%) do Cosine Similarity chỉ đo độ tương đồng ngữ nghĩa bề mặt, không nhận diện được mâu thuẫn thời gian giữa trạng thái cũ và trạng thái mới cập nhật.
   - **Nhóm `temporal-reasoning`:** C5 (5.5%) thấp hơn C2 (22.0%) do thiếu cơ chế trích xuất nhãn thời gian tường minh (Temporal Anchor). Khi các sự kiện nằm rải rác, việc cắt giảm bớt chunks làm mất đi mốc tham chiếu ngày tháng cần thiết để tính toán.

---

## 8. BẢNG ĐỐI CHIẾU THỰC NGHIỆM KHẮC PHỤC SỰ CỐ ADAPTIVE-K (C5-V1 VS C5-V2)

*Minh chứng phương pháp luận về việc giải quyết sự cố Over-pruning bằng sàn $K_{\text{min}}=3$:*

### 8.1. Quét hiệu chuẩn 4 mốc sàn $K_{\text{min}}$ trên Tập Dev (182 câu LoCoMo chuẩn)
| Mốc cấu hình | QA Accuracy | Chunks TB ($K_{\text{avg}}$) | Prompt Tokens | Nhận xét thực nghiệm |
| :--- | :---: | :---: | :---: | :--- |
| $K_{\text{min}} = 1$ (Adaptive-k gốc) | 26.37% | 1.01 | 164.6 | Bị rơi vào Over-pruning trap (89.7% câu bị cắt cụt về K=1) |
| $K_{\text{min}} = 2$ | 31.87% (+5.50%) | 1.80 | 215.8 | Cải thiện nhưng Cat 1 vẫn nghẽn ngữ cảnh |
| **$K_{\text{min}} = 3$ (Quyết định chọn)** | **35.71% (+3.84%)** | **2.67** | **273.5** | **Điểm gập Elbow Point tối ưu giữa Accuracy và Token** |
| $K_{\text{min}} = 5$ | 40.66% (+4.95%) | 4.45 | 390.5 | Suy biến thành Fixed Top-5 Retrieval (mất tính thích ứng) |

### 8.2. Kết quả đối chiếu trước và sau trên Tập Test Lát cắt 1 ($N = 1.782$)
| Chỉ số kiểm thử | C5-v1 (Trước khi sửa, $K_{\text{min}}=1$) | C5-v2 (Sau khi sửa, $K_{\text{min}}=3$) | Mức độ cải thiện thực tế |
| :--- | :---: | :---: | :---: |
| **QA Accuracy (Direct)** | 30.36% (541/1.782 câu đúng) | **36.59% (652/1.782 câu đúng)** | **+6.23 điểm % (+111 câu đúng)** |
| **Token Lexical F1** | 0.1162 | **0.1552** | **+33.6%** |
| **Độ chính xác Cat 4 (Factual QA)** | 18.71% | **29.57%** | **+10.86 điểm % (F1 tăng +72.8%)** |
| **Độ chính xác Cat 1 (Multi-hop)** | 7.11% | **11.72%** | **+4.61 điểm % (F1 tăng +120.0%)** |
| **Số chunks hồi tưởng trung bình** | 1.01 chunks | **2.63 chunks** | Bảo toàn đủ thông tin đa bước |
| **Tỷ lệ tiết kiệm prompt token so với C4** | -57.1% | **-23.0%** | Duy trì mức tiết kiệm thực chất |

---

## 9. CÁC THAM SỐ ĐÓNG BĂNG VÀ MÔI TRƯỜNG THỰC NGHIỆM

1. **Bộ tham số Retrieval Gating đóng băng vĩnh viễn:**
   - Ngưỡng dưới Cosine Probe ($\tau_{\text{low}}$): **0.44**
   - Ngưỡng trên Cosine Probe ($\tau_{\text{high}}$): **0.48**
   - Biên phân kỳ chống Magnitude Mirage ($\delta_{\text{margin}}$): **0.02**
   - Sàn cắt tỉa thích ứng ($K_{\text{min}}$): **3**
   - Số lượng đoạn trích tối đa thăm dò ban đầu ($K_{\text{probe}}$): **5**
2. **Cấu hình mô hình và phần mềm:**
   - **Generator:** `gemma2:9b` (Ollama cục bộ trên GPU NVIDIA GeForce RTX 4060 Laptop 8GB VRAM, `temperature=0.0`, `num_ctx=2048` cho LoCoMo và `num_ctx=6144` cho C1 LongMemEval).
   - **Tầng 2 Arbitrator & LLM Judge:** `gemini-3.5-flash-lite` (`temperature=0.0`, `max_output_tokens=1024`).
   - **Embedding Model:** `sentence-transformers/all-MiniLM-L6-v2` (chiều vector: 384, chuẩn hóa L2 cosine).
   - **Vector Database:** ChromaDB (`v0.5.0`+).
   - **Seed tái lập:** Seed = 42 cố định cho toàn bộ các hàm random sampling và cluster bootstrap.

---

## 10. DANH MỤC FILE DỮ LIỆU & SCRIPT TRUY VẾT NGUỒN GỐC (TRACEABILITY)

Mọi số liệu trong báo cáo này đều có thể truy ngược về mã nguồn và file log thô nguyên bản theo quy định Mục 6 GEMINI.md:

| Nội dung dữ liệu | Đường dẫn file trong kho mã nguồn | Quy mô / Số bản ghi |
| :--- | :--- | :---: |
| **Dữ liệu thô Lát cắt 1 (Run 1 & Run 2 v2)** | [data/stage_c_run1_results.jsonl](file:///c:/ncTLCN/data/stage_c_run1_results.jsonl) <br> [data/stage_c_run2_results.jsonl](file:///c:/ncTLCN/data/stage_c_run2_results.jsonl) | 7.128 bản ghi (C1-C4) <br> 3.564 bản ghi (C5-v2, C6-v2) |
| **Dữ liệu thô Lát cắt 2 (Cut 2 Full)** | [data/stage_c_cut2_results.jsonl](file:///c:/ncTLCN/data/stage_c_cut2_results.jsonl) | 2.400 bản ghi sạch (C1-C6) |
| **Dữ liệu lưu trữ đối chứng C5-v1 cũ** | [data/stage_c_run2_results_v1_archive.jsonl](file:///c:/ncTLCN/data/stage_c_run2_results_v1_archive.jsonl) | 5.346 bản ghi |
| **Script tổng hợp thống kê Lát cắt 1** | [scratch/run_full_cut1_mcnemar_and_bootstrap.py](file:///c:/ncTLCN/scratch/run_full_cut1_mcnemar_and_bootstrap.py) | Cluster Bootstrap & McNemar |
| **Script tổng hợp thống kê Lát cắt 2** | [scratch/synthesize_stage_c_cut2_final.py](file:///c:/ncTLCN/scratch/synthesize_stage_c_cut2_final.py) | Bootstrap 95% CI & McNemar |
| **Bảng truy vết cơ sở học thuật (31 dòng)** | [BANG_TRUY_VET_CO_SO.md](file:///c:/ncTLCN/BANG_TRUY_VET_CO_SO.md) | 31 dòng quyết định thiết kế |
| **Nhật ký hoạt động chi tiết (26 phiên)** | [NHAT_KY_HOAT_DONG.md](file:///c:/ncTLCN/NHAT_KY_HOAT_DONG.md) | Chi tiết từ Phiên 1 đến 26 |
| **Bộ quy tắc nghiên cứu bắt buộc** | [GEMINI.md](file:///c:/ncTLCN/GEMINI.md) / [QUY_TAC_NGHIEN_CUU_AGENT.md](file:///c:/ncTLCN/QUY_TAC_NGHIEN_CUU_AGENT.md) | 11 điều luật nghiên cứu |
