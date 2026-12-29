# CHƯƠNG 4. KẾT QUẢ THỰC NGHIỆM VÀ PHÂN TÍCH CHUYÊN SÂU

> **Quy ước trình bày số liệu (Dòng 27):** Mọi bảng kết quả chính thức sử dụng **Cluster Bootstrap Mean ± Std [95% CI]** ($B = 1.000$, `seed = 42`) làm chỉ số QA Accuracy chính. Các phép kiểm định **Paired Exact McNemar** ($\Delta\text{Acc}$ trên tập mẫu ghép cặp, $b$, $c$, $p$-value) và các tỷ số hiệu suất tài nguyên (`Acc / 100 Prompt Tok`, `Acc / 100 Total Tok`) được tính trực tiếp trên tập mẫu thực đo ($N = 1.782$ hoặc $N = 400$), có thể chênh lệch rất nhỏ ($\le 0,08\%$ điểm phần trăm) so với *Bootstrap Mean* do đặc tính *Cluster Ratio Estimator*.

## 4.1. Kết quả Lát cắt 1 (In-Domain, $N = 1.782$): Cấu hình C1–C6 và Đánh đổi có kiểm soát

### 4.1.1. Hiệu năng tổng thể và Vị thế trên Đường biên Pareto
`Bảng 4.1` tổng hợp kết quả thực nghiệm chính thức của sáu cấu hình `C1–C6` trên Lát cắt 1 ($N = 1.782$ câu hỏi, `1.682` *LoCoMo* + `100` *LongMemEval*). Kết quả chấm điểm *LLM Judge* được bảo chứng qua đối soát thủ công độc lập đạt độ đồng thuận `19/20 (95,0%)` (Mục 3.4).

**Bảng 4.1. Kết quả thực nghiệm chính thức Lát cắt 1 ($N = 1.782$, cấu hình `C1–C6`)**

| Cấu hình | Bootstrap QA Acc (Mean ± Std [95% CI]) | Token F1 | Chunks TB ($K_{\text{avg}}$) | Prompt Tokens | Gating Tokens | Total (P+G) | Acc / 100 Prompt Tok | Acc / 100 Total Tok | Turn Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **C1** (Full-Context) | `30,51% ± 0,96%` [`28,75%`, `32,47%`] | `0,1258` | `—` | `3.836,2` | `0,0` | `3.836,2` | `0,80` | `0,80` | `4.932,3` |
| **C2** (Always Top-5) | **`40,43% ± 1,66%`** [`37,62%`, `43,99%`] | **`0,1652`** | `5,00` | `476,4` | `0,0` | `476,4` | `8,47` | `8,47` | `2.892,4` |
| **C3** (Relative Cutoff `α=0,85`) | `38,79% ± 1,40%` [`36,39%`, `41,65%`] | `0,1585` | `3,89` ¹ | `378,2` | `0,0` | `378,2` | `10,25` | `10,25` | `2.796,0` |
| **C4** (Single Threshold `0,48`) | `38,36% ± 1,27%` [`36,04%`, `40,85%`] | `0,1590` | `3,89` | `383,8` | `0,0` | `383,8` | `9,99` | `9,99` | `2.843,2` |
| **C5** (Proposed V1, $K_{\min}=3$) | `36,64% ± 1,61%` [`33,77%`, `39,92%`] | `0,1552` | **`2,63`** | **`295,5`** | `40,7` | **`336,2`** | `12,38` | `10,88` | `2.724,0` |
| **C6** (Proposed V2, $K_{\min}=3$) | `36,71% ± 1,58%` [`34,10%`, `40,07%`] | `0,1543` | **`2,63`** | **`295,5`** | `40,7` | **`336,2`** | **`12,42`** | **`10,92`** | **`2.722,8`** |

*(Ghi chú: Giá trị `Acc / 100 Tok` tính trên tỷ lệ mẫu thực đo của Lát cắt 1: `C1: 30,53%`, `C2: 40,35%`, `C3: 38,78%`, `C4: 38,33%`, `C5: 36,59%`, `C6: 36,70%`. `C1` không dùng truy xuất vector top-$K$ nên cột `Chunks TB` ký hiệu `—` [N/A]. ¹ `stage_c_run1_results.jsonl` không lưu cột `episodes_retrieved` cho `C3`, nên giá trị `3,89` giữ theo `data/FINAL_RESULTS_SUMMARY.md`; mô phỏng offline quy tắc `s_i ≥ 0,85 · s_1` trên `1.782` câu từ bảng điểm của `C9` cho `avg_k = 3,62`.)*

Các số liệu trong `Bảng 4.1` và ma trận kiểm định *Paired Exact McNemar* tại `Bảng 4.2` cho thấy rõ bản chất đánh đổi đa mục tiêu:

**Bảng 4.2. Ma trận kiểm định *Paired Exact McNemar* trên Lát cắt 1 (`C5` đối đầu `C1–C4`, `C6`; $N = 1.782$)**

| Cặp so sánh (A vs B) | $\Delta\text{Acc}$ mẫu ghép cặp | A thắng ($b$) | B thắng ($c$) | Đồng thuận ($a+d$) | Exact McNemar ($p$-value) | $\chi^2$ Edwards ($p$) | Kết luận thống kê |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **C5 vs C1** (Full-Context) | **`+6,06%`** | `271` | `163` | `1.348` | **`0,00000` ($p < 0,001$)** | `26,38` (`0,00000`) | **C5 thắng C1 áp đảo** |
| **C5 vs C4** (Single Threshold) | `-1,74%` | `78` | `109` | `1.595` | **`0,02798` ($p < 0,05$)** | `4,81` (`0,02825`) | C4 cao hơn C5 có ý nghĩa nhẹ |
| **C5 vs C3** (Score Cutoff) | `-2,19%` | `67` | `106` | `1.609` | **`0,00374` ($p < 0,01$)** | `8,35` (`0,00386`) | C3 cao hơn C5 có ý nghĩa |
| **C5 vs C2** (Always Top-5) | `-3,76%` | `56` | `123` | `1.603` | **`0,00000` ($p < 0,001$)** | `24,34` (`0,00000`) | C2 cao hơn C5 có ý nghĩa |
| **C6 vs C5** (V2 vs V1) | `+0,11%` | `12` | `10` | `1.760` | **`0,83181` ($p > 0,05$)** | `0,05` (`0,83117`) | **Tương đương thống kê** |

1. **Vượt trội toàn diện trước Full-Context (`C1`):** `C5` đạt Bootstrap QA Acc `36,64%` so với `30,51%` của `C1` ($\Delta = +6,06\%$ trên mẫu ghép cặp, $p < 0,001$), đồng thời cắt giảm **`92,3%` prompt tokens** (`295,5` vs `3.836,2` — và **`91,2%`** ngay cả khi tính gộp `40,7` gating tokens thành `336,2`) và giảm **`44,8%` độ trễ trung bình** (`2.724,0 ms` vs `4.932,3 ms`).
2. **Đánh đổi có kiểm soát trước các baseline có retrieval (`C2`, `C3`, `C4`):** Khi đối đầu các cấu hình luôn truy xuất hoặc ngưỡng tĩnh, `C5` có độ chính xác mẫu thấp hơn `C2` (`-3,76%`, $p < 0,001$), `C3` (`-2,19%`, $p = 0,00374$) và `C4` (`-1,74%`, $p = 0,02798$). Tuy nhiên, đổi lại `C5/C6` cắt giảm **`38,0%` prompt tokens** so với `C2` (`295,5` vs `476,4`; tổng token vẫn tiết kiệm `-29,4%`), **`21,9%` prompt tokens** so với `C3` (`-11,1%` tổng token), và **`23,0%` prompt tokens** so với `C4` (`-12,4%` tổng token).
3. **Vị thế trên Đường biên Pareto (`Hình 4.1`):** Trong không gian 2 trục (*Accuracy vs Chi phí Token*), `C1` bị cả 5 cấu hình còn lại *dominate*; `C4` (`38,36%`, `383,8` tok) bị `C3` (`38,79%`, `378,2` tok) *dominate* hoàn toàn (vừa kém Accuracy vừa tốn nhiều token hơn). Không có cấu hình baseline nào vừa đạt Accuracy cao hơn vừa tốn ít token hơn `C5/C6`, do đó `C5/C6` đứng vững tại cực **Pareto Resource Optimizer** với chỉ số `Acc / 100 Prompt Tok` đạt **`12,38–12,42`** (và `10,88–10,92` tính gộp cả phụ phí Gating), cao nhất trong nhóm `C1–C6`.
4. **Phân tách Confounder giữa `Gating SKIP` và cắt đuôi `Adaptive-k` (`audit_draft_v2_forensics.py`):** Kiểm toán trực tiếp trên log chỉ ra rằng `C5` thực chất **truy xuất trên tỷ lệ câu cao hơn `C4`** ở cả hai lát cắt: `87,65%` (`1.562/1.782` `RETRIEVE`, `12,35%` `SKIP`) so với `77,72%` của `C4` trên Lát cắt 1, và `75,75%` (`303/400` `RETRIEVE`, `24,25%` `SKIP`) so với `65,25%` của `C4` trên Lát cắt 2. Lý do `C5` tốn ít chunks (`2,63` vs `3,89`) và ít prompt tokens hơn `C4` lẫn `C2` chủ yếu nằm ở bước cắt hậu truy xuất trên nhánh `RETRIEVE` (nơi `C2` và `C4` giữ đủ `5,00` chunks còn `C5` chỉ giữ `3,00` chunks do lỗi *Double-Truncation* ép `Adaptive-k` thành Fixed Top-3). Cụ thể, khi bóc tách mức tiết kiệm của `C5` so với `C2`:
   - **Trên Lát cắt 1:** Mức giảm `2,3704` chunks/câu (`47,41%`) gồm **`26,04%`** (`0,6173` chunks) đến từ quyết định `SKIP` của Gating và **`73,96%`** (`1,7531` chunks) đến từ cắt đuôi `Adaptive-k (k=3)`; tương ứng theo ghép cặp prompt tokens (`180,89` tok/câu tiết kiệm = `37,97%`), **`31,20%`** (`56,43` tok từ `220` câu `SKIP`) đến từ Gating và **`68,80%`** (`124,46` tok từ `1.562` câu `RETRIEVE`) đến từ cắt đuôi hậu truy xuất.
   - **Trên Lát cắt 2 OOD:** Mức giảm `2,7275` chunks/câu (`54,55%`) gồm **`44,45%`** từ Gating `SKIP` (`97` câu) và **`55,55%`** từ cắt đuôi `Adaptive-k (k=3)` (`303` câu); theo prompt tokens (`585,54` tok/câu tiết kiệm = `48,06%`), **`43,78%`** (`256,34` tok) đến từ `SKIP` và **`56,22%`** (`329,20` tok) đến từ cắt đuôi. Vì ma trận thực nghiệm hiện tại chưa có cấu hình ablation tách riêng `C4 + Adaptive-k (K_min=3)`, phần đóng góp tiết kiệm tài nguyên của `C5` phải được hiểu trung thực là **tổng hợp đồng thời của Retrieval Gating 2 tầng và bước cắt hậu truy xuất**.

> `[CHÈN HÌNH 4.1: Biểu đồ phân tán đường biên Pareto (Trục hoành: Prompt Tokens và Total Prompt+Gating Tokens; Trục tung: Bootstrap QA Accuracy %) cho C1–C6 và điểm đối chiếu C9 trên Lát cắt 1 (N = 1.782). Nguồn dữ liệu: data/FINAL_RESULTS_SUMMARY.md và data/stage_c_c9_cut1_summary.json]`

**Hình 4.1. Đường biên Pareto (Accuracy vs Chi phí Token) của các cấu hình trên Lát cắt 1 ($N = 1.782$)**

### 4.1.2. Hiệu quả khắc phục lỗi Over-Pruning (`C5-v1` vs `C5-v2`) và Phân rã Category
Trước khi hiệu chuẩn sàn $K_{\min} = 3$ trên tập Dev `182` câu (`K_min=1`: `26,37%` $\rightarrow$ `K_min=2`: `31,87%` $\rightarrow$ `K_min=3`: `35,71%` $\rightarrow$ `K_min=5`: `40,66%`), phiên bản `C5-v1` ($K_{\min} = 1$, chịu thêm tác động của lỗi *Double-Truncation* làm `avg_k = 1,01`) chỉ đạt `30,36%` (`541/1.782`, `F1 = 0,1162`). Việc áp dụng sàn $K_{\min} = 3$ ở `C5-v2` nâng kết quả lên `36,59%` (`652/1.782`, `F1 = 0,1552`, `+6,23` điểm %), kéo *Cat 4* tăng từ `18,71%` lên `29,57%` và *Cat 1* từ `7,11%` lên `11,72%`. `Bảng 4.3` trình bày phân rã chi tiết từng nhóm năng lực trên Lát cắt 1.

**Bảng 4.3. Phân rã độ chính xác (%) theo nhóm câu hỏi trên Lát cắt 1 ($N = 1.782$)**

| Nhóm câu hỏi | Mô tả chuẩn xác (Dòng 19) | $N$ | C1 | C2 | C3 | C4 | C5 | C6 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **LoCoMo Cat 1** | *Multi-hop Reasoning* (Suy luận đa bước) | `239` | `13,4%` | **`15,5%`** | `13,0%` | `14,2%` | `11,7%` | `11,7%` |
| **LoCoMo Cat 2** | *Temporal Reasoning* (Suy luận thời gian) | `258` | `3,1%` | **`16,3%`** | `14,3%` | `13,2%` | `10,1%` | `9,3%` |
| **LoCoMo Cat 3** | *Open-domain / General Knowledge* (Kiến thức mở) | `83` | **`18,1%`** | `15,7%` | `15,7%` | `15,7%` | `14,5%` | `12,0%` |
| **LoCoMo Cat 4** | *Single-hop Factual Recall* (Hồi tưởng sự kiện đơn) | `727` | `16,1%` | **`35,1%`** | `31,6%` | `32,9%` | `29,6%` | `30,1%` |
| **LoCoMo Cat 5** | *Adversarial / False-Premise* (Đánh lạc hướng) | `375` | **`90,7%`** | `83,7%` | `86,4%` | `83,2%` | `85,3%` | `85,9%` |
| **LongMem Abstention** | Câu hỏi không có đáp án trong lịch sử | `30` | `93,3%` | **`96,7%`** | **`96,7%`** | `93,3%` | **`96,7%`** | **`96,7%`** |
| **LongMem sample** | Mẫu con *LongMemEval* còn lại trong Lát cắt 1 | `70` | `7,1%` | **`45,7%`** | `41,4%` | `38,6%` | `34,3%` | `34,3%` |

*(Ghi chú: Trên nhóm `Abstention` 30 câu, `C5/C6` đạt `96,7%`, ngang bằng `C2/C3` và cao hơn `C1/C4`; nhưng theo cảnh báo EpiCache [26], cần đối chiếu đồng thời với điểm `Cat 4` chứ không đánh giá tách rời nhóm từ chối.)*

## 4.2. Kết quả Lát cắt 2 (Cross-Dataset OOD, $N = 400$): Tổng quát hóa ngoài phân phối

Khi mang nguyên vẹn bộ tham số đã đóng băng từ *LoCoMo* sang tập *LongMemEval Factual* ($N = 400$ câu hỏi, kho `197.352` *haystack traces* đa phiên rời rạc — cấu trúc dữ liệu hoàn toàn khác Lát cắt 1) mà **không tinh chỉnh lại bất kỳ tham số nào**, kết quả thực nghiệm được ghi nhận tại `Bảng 4.4`, `Bảng 4.5` và `Bảng 4.6`.

**Bảng 4.4. Kết quả thực nghiệm ngoài phân phối Lát cắt 2 ($N = 400$ *LongMemEval Factual OOD*)**

| Cấu hình | Bootstrap QA Acc (Mean ± Std [95% CI]) | Token F1 | Chunks TB ($K_{\text{avg}}$) | Prompt Tokens | Gating Tokens | Total (P+G) | Acc / 100 Prompt Tok | Acc / 100 Total Tok | Turn Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **C1** (Full-Context) | `4,26% ± 1,02%` [`2,50%`, `6,50%`] | `0,0372` | `—` | `3.266,3` | `0,0` | `3.266,3` | `0,13` | `0,13` | `5.455,3` |
| **C2** (Always Top-5) | **`42,94% ± 2,56%`** [`38,00%`, `48,01%`] | **`0,1747`** | `5,00` | `1.218,3` | `0,0` | `1.218,3` | `3,53` | `3,53` | `3.868,1` |
| **C3** (Relative Cutoff `α=0,80`) | `35,47% ± 2,41%` [`31,00%`, `40,25%`] | `0,1671` | `3,48` | `892,0` | `0,0` | `892,0` | `3,98` | `3,98` | `3.486,1` |
| **C4** (Single Threshold `0,48`) | `31,23% ± 2,37%` [`26,75%`, `36,00%`] | `0,1478` | `3,26` | `837,9` | `0,0` | `837,9` | `3,73` | `3,73` | `3.432,6` |
| **C5** (Proposed V1, $K_{\min}=3$) | `28,99% ± 2,25%` [`24,75%`, `33,25%`] | `0,1515` | **`2,27`** | **`632,8`** | `50,8` | **`683,6`** | `4,58` | `4,24` | **`3.449,5`** |
| **C6** (Proposed V2, $K_{\min}=3$) | `29,23% ± 2,26%` [`24,75%`, `33,51%`] | `0,1492` | **`2,27`** | **`632,8`** | `50,8` | **`683,6`** | **`4,62`** | **`4,28`** | `3.507,7` |

*(Ghi chú: `C1` không dùng cơ chế truy xuất top-$K$ nên cột `Chunks TB` ký hiệu `—` [N/A]; toàn bộ lịch sử phiên nền của Lát cắt 2 chứa trung bình `493,38` lượt hội thoại trước khi cắt gọt theo trần ngân sách `3.500` tokens. Ở Lát cắt 2, `C3` chạy với `c3_alpha = 0,80` [Mục 3.2].)*

**Bảng 4.5. Bảng đối đầu trung tâm `C5` vs `C4` qua hai lát cắt độc lập**

| Chỉ số so sánh | Lát cắt 1: *LoCoMo* ($N = 1.782$) | Lát cắt 2: *LongMemEval OOD* ($N = 400$) | Ý nghĩa nhất quán |
| :--- | :---: | :---: | :--- |
| **Bootstrap QA Acc: C4** | `38,36% ± 1,27%` | `31,23% ± 2,37%` | Baseline 1 ngưỡng tĩnh ($\theta = 0,48$) |
| **Bootstrap QA Acc: C5** | `36,64% ± 1,61%` | `28,99% ± 2,25%` | Kiến trúc đề xuất 2 tầng ($K_{\min} = 3$) |
| **$\Delta\text{Acc}$ mẫu ghép cặp (`C5 - C4`)** | `-1,74%` ($b=78, c=109$) | `-2,25%` ($b=29, c=38$, ties=`333`) | Chênh lệch nhỏ quanh mức `~2%` |
| **Kiểm định Paired Exact McNemar** | $p = 0,02798 < 0,05$ | **$p = 0,32843 \gg 0,05$ (Tương đương)** | **Trên OOD, C5 bảo toàn Accuracy ngang C4** |
| **Cắt giảm Prompt Tokens (`C5` vs `C4`)** | `-23,0%` (`295,5` vs `383,8`) | **`-24,5%`** (`632,8` vs `837,9`) | Mức tiết kiệm ổn định `23–25%` |
| **Cắt giảm Tổng Tokens (kể cả Gating)** | `-12,4%` (`336,2` vs `383,8`) | **`-18,4%`** (`683,6` vs `837,9`) | Tiết kiệm ròng dương rõ rệt sau khi trừ probe |
| **Hiệu suất `Acc / 100 Prompt Tok`** | `9,99` $\rightarrow$ **`12,38`** (`+23,9%`) | `3,73` $\rightarrow$ **`4,58`** (`+22,8%`) | Quán quân hiệu suất trên cả 2 tập |

Các điểm nổi bật từ Lát cắt 2 OOD:
1. **Sự sụp đổ của Full-Context (`C1`):** Khi nhồi trung bình `493,38` chunks (`3.266,3` tokens) vào ngữ cảnh, `C1` sụp đổ xuống còn **`4,26% ± 1,02%`** (`F1 = 0,0372`; xác minh ngẫu nhiên 15/15 câu không bị cắt cụt dưới trần `num_ctx=6144`, Phiên 26) — minh họa thực chứng cho *"Lost in the Middle"* [1]. `C5` vượt trội `C1` tới **`+24,75%`** trên mẫu ghép cặp ($b=106, c=7$, $p < 0,001$).
2. **Ổn định lưu lượng Tầng 2 ngoài phân phối:** Trên kho haystack mới hoàn toàn, phân bố của `C5/C6` gồm `261` câu `HIGH_CONFIDENCE` (`65,25%`), `96` câu `LOW_CONFIDENCE` (`24,00%`), và `43` câu Tầng 2 (`10,75%`: `42` RETRIEVE, `1` SKIP) — duy trì dưới trần thiết kế $\le 15\%$ `(2.4)` mà không phải tái hiệu chuẩn.
3. **Phân rã 6 nhóm năng lực (`Bảng 4.6`):** Trong khi `C5/C6` vượt trội `C4` mạnh ở nhóm `single-session-user` (`57,4% / 59,3%` vs `44,4%`, `+13,0%` đến `+14,9%`) nhờ cắt bỏ nhiễu ngoài phiên, hai nhóm `knowledge-update` (`36,1%` vs `59,0%` của `C2`) và `temporal-reasoning` (`5,5%` vs `22,0%` của `C2`) suy giảm rõ rệt do cosine similarity không nhận diện được sự mâu thuẫn ghi đè thời gian giữa sự kiện cũ và mới, đồng thời việc giảm số chunks xuống `2,27` làm mất bớt các mốc tham chiếu ngày tháng rải rác.

**Bảng 4.6. Phân rã độ chính xác (%) theo 6 nhóm năng lực *LongMemEval* (Lát cắt 2, $N = 400$)**

| Nhóm năng lực | $N$ | C1 | C2 | C3 | C4 | C5 | C6 | Nhận xét `C5` vs `C4` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `single-session-user` | `54` | `3,7%` | `68,5%` | **`70,4%`** | `44,4%` | `57,4%` | `59,3%` | **`C5` thắng `+13,0%`** |
| `single-session-assistant` | `48` | `8,3%` | **`85,4%`** | `72,9%` | `83,3%` | `79,2%` | `79,2%` | Thua nhẹ `-4,1%` |
| `single-session-preference` | `25` | `8,0%` | **`48,0%`** | `40,0%` | `32,0%` | `20,0%` | `20,0%` | Thua `-12,0%` |
| `multi-session` | `103` | `1,0%` | **`21,4%`** | `19,4%` | `13,6%` | `13,6%` | `13,6%` | Bằng nhau (`13,6%`) |
| `knowledge-update` | `61` | `8,2%` | **`59,0%`** | `44,3%` | `45,9%` | `36,1%` | `36,1%` | Thua `-9,8%` |
| `temporal-reasoning` | `109` | `2,8%` | **`22,0%`** | `11,0%` | `10,1%` | `5,5%` | `5,5%` | Thua `-4,6%` |

## 4.3. Bằng chứng định lượng Tầng 2 & Vùng Near-Threshold / Mirage (`N = 210` toàn vùng và `N = 198` nhánh `RETRIEVE`)

Để trả lời trực tiếp **RQ2** và loại bỏ hoàn toàn rủi ro thiên lệch chọn mẫu (*selection bias* khi chỉ nhìn tập con `198` câu `RETRIEVE`), đề tài đối chiếu đồng thời trên **toàn bộ `N = 210` câu đi vào Tầng 2** (`11,78%` Lát cắt 1) lẫn phân tách riêng nhánh **`N = 198` `RETRIEVE`** (`94,29%`) và **`N = 12` `SKIP`** (`5,71%`) cho cấu hình sản xuất `C5-v2` (`K_min = 3`, `stage_c_run2_results.jsonl`, `scratch/audit_draft_v2_forensics.py`):

1. **Trên toàn bộ vùng Tầng 2 (`N = 210` — triệt tiêu *selection bias*):** Cơ chế Gating 2 tầng (`C5-v2`) đạt QA Accuracy **`35,24%` (`74/210`)**, vượt trội rõ rệt so với ngưỡng đơn `C4` (`21,43% = 45/210`, **$\Delta = +13,81\%$**, $b = 36, c = 7$, **Exact McNemar $p = 0,00001 < 0,001$**, $\chi^2$ Edwards $= 18,23$) và `Full-Context` `C1` (`26,67% = 56/210`, $\Delta = +8,57\%$, $b = 33, c = 15$, $p = 0,01328$). Đồng thời `C5-v2` đạt mức tương đương thống kê với `Always Top-5` `C2` (`35,71% = 75/210`, $b = 9, c = 10$, $p = 1,00000$).
2. **Phân tách nhánh `RETRIEVE` (`N = 198`) và nhánh `SKIP` (`N = 12`):**
   - Trên **`N = 198` câu `RETRIEVE`**, `C5-v2` đạt **`35,35%` (`70/198`)** so với `C4` `20,71%` (`41/198`, **$\Delta = +14,65\%$**, $b = 36, c = 7$, Exact $p = 0,00001$) và `C2` `33,84%` (`67/198`, $p = 0,60724$). *(Ghi chú truy vết: số liệu `28,79%` [`57/198`] vs `20,71%`, $\Delta = +8,08\%, p = 0,02263$ từng ghi nhận ở Dòng 28 và `scratch/run_mcnemar_analysis_batch1.py` là của phiên bản tiền nhiệm `C5-v1` [`K_min = 1`] trong `stage_c_run2_results_v1_archive.jsonl`; ngay cả ở `C5-v1`, kết quả trên đủ `N = 210` là `29,05%` [`61/210`] vs `21,43%`, $p = 0,02263$.)*
   - Trên **`N = 12` câu `SKIP`**, cả `C5` và `C4` đều `SKIP` đúng `12/12` câu này và đạt kết quả trùng khít **`4/12` (`33,33%`)** ($b = 0, c = 0$, $p = 1,00000$), xác nhận **không tồn tại *selection bias* có lợi cho `C5` khi đối chiếu `C4`**; tuy nhiên `C5` thua `C2` (`8/12 = 66,67%`, $b = 0, c = 4$, $p = 0,12500$) do `4` ca `Cat 4` bị bỏ sót truy xuất.
   - Trên **Lát cắt 2 OOD (`N = 43` câu vào Tầng 2: `42 RETRIEVE + 1 SKIP`)**: `C5-v2` đạt **`30,23%` (`13/43`)** so với `C4` **`0,00%` (`0/43`)** ($b = 13, c = 0$, Exact **$p = 0,00024 < 0,001$**), trong khi `C2` đạt `41,86%` (`18/43`, $p = 0,22656$).
3. **Thảo luận trung thực về hiệu lực thật và chi phí của Trọng tài `TA-ARE`:** Mặc dù chiến thắng áp đảo trước `C4` ($p \le 0,00024$) chứng minh các truy vấn trong vùng $s_1 \in [0,44; 0,48)$ và vùng Mirage mang rất nhiều bằng chứng hợp lệ mà ngưỡng cứng $\theta = 0,48$ của `C4` đã bỏ sót, việc nhìn thẳng vào cơ chế quyết định của `TA-ARE` bộc lộ một giới hạn thực dụng lớn: trọng tài thiên lệch **`YES` rất mạnh (`198/210 = 94,29%` ở Lát cắt 1 và `42/43 = 97,67%` ở Lát cắt 2)**, trong khi phán quyết `SKIP` chỉ đúng **`4/12 = 33,33%`** (`8` ca *False Negative* ở Cut 1 và `0/1` ở Cut 2). Nếu xét thuần túy trên các benchmark nặng truy xuất sự thật này, một phương án **hạ trực tiếp ngưỡng tĩnh của `C4` xuống $\theta = 0,44$** (cho `RETRIEVE` toàn bộ 210 câu với `0` gating tokens) có thể đạt hiệu ứng cứu hồi tưởng tương đương hoặc cao hơn `C5` ở vùng `N=12` mà không mất phụ phí **`345,20–472,58` gating tokens cho mỗi lượt gọi Tầng 2**. Do đó, đóng góp của Tầng 2 `TA-ARE` trên bộ dữ liệu hiện tại chủ yếu mang ý nghĩa chẩn đoán vùng rủi ro, và chỉ thực sự phát huy lợi thế chi phí trong hội thoại đời thực có tỷ lệ câu xã giao/ngoài bộ nhớ cao hơn trong vùng mơ hồ.

## 4.4. Chuỗi thí nghiệm chẩn đoán và tối ưu hậu truy xuất trên Dev (B1, B1.5, B2)

Do `C5/C6` ($K_{\min}=3$) tuy tối ưu tài nguyên nhưng có độ chính xác thấp hơn `C2/C3/C4` trên Lát cắt 1, tác giả tiến hành chuỗi ba thí nghiệm có kiểm soát trên **tập Dev 182 câu** (`conv-26`, `conv-30`, `seed = 42`, `k_probe = 5` khóa cứng cho `162 RETRIEVE / 20 SKIP`, `gemma2:9b` `num_ctx = 4096`, `0/18` câu `LOW_CONFIDENCE` khớp *Macro-Intent* nên `C5 = C6` trên mọi mốc Dev) để tìm hiểu nguyên nhân và giải pháp.

### 4.4.1. Thí nghiệm B1: Quét độ sâu pool $N \in \{10, 15, 20\}$ với Adaptive-k tự do (`K_min = 1`)
Giữ nguyên cơ chế *Adaptive-k* không ép sàn (`K_min = 1`, bản sửa một lượt *single-pass*), mở rộng pool ứng viên hậu-`RETRIEVE` sang $N \in \{10, 15, 20\}$ (kèm cấu hình phụ `N = 20, K_min = 3`). Kết quả tổng hợp tại `Bảng 4.7` (`data/b1_pool_depth_sweep_summary.json`).

**Bảng 4.7. Kết quả thí nghiệm `B1` — Quét độ sâu pool $N \in \{10, 15, 20\}$ trên tập Dev ($N = 182$)**

| Cấu hình (`C5 = C6`) | Acc Tổng | Cat 1 (`29`) | Cat 2 (`33`) | Cat 4 (`70`) | Cat 5 (`42`) | Avg $k^*$ (`162` RET) | `k* > 5` (`162` RET) | Prompt Tok | Lat Tổng (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| *Đối chiếu cũ: `N=5, K_min=1`* ¹ | `26,37%` (`48`) | `3,45%` (`1`) | `9,09%` (`3`) | `17,14%` (`12`) | `76,19%` (`32`) | `1,679` *(1-pass)* | `0` (`0,0%`) | `164,6` | `2.652,3` *(gen)* |
| **`N=10, K_min=1` (3A)** | `30,22%` (`55`) | **`0,00%`** (`0`) | `15,15%` (`5`) | `25,71%` (`18`) | `76,19%` (`32`) | `2,173` | `11` (`6,79%`) | `226,1` | `2.998,9` |
| **`N=15, K_min=1` (3A)** | **`30,77%`** (`56`) | **`0,00%`** (`0`) | `15,15%` (`5`) | `27,14%` (`19`) | `76,19%` (`32`) | `2,519` | `17` (`10,49%`) | `246,1` | `2.774,0` |
| **`N=20, K_min=1` (3A)** | **`30,77%`** (`56`) | **`0,00%`** (`0`) | `15,15%` (`5`) | `27,14%` (`19`) | `76,19%` (`32`) | `2,519` | `17` (`10,49%`) | `246,1` | `2.767,3` |
| *Mốc sản xuất cũ: `N=5, K_min=3`* ¹ | `35,71%` (`65`) | `3,45%` (`1`) | `21,21%` (`7`) | `27,14%` (`19`) | **`85,71%`** (`36`) | `1,679` *(1-pass)* | `0` (`0,0%`) | `273,5` | `2.729,3` *(gen)* |
| **`N=20, K_min=3` (Phụ)** | **`36,81%`** (`67`) | `3,45%` (`1`) | `24,24%` (`8`) | `31,43%` (`22`) | `83,33%` (`35`) | `2,519` | `17` (`10,49%`) | `317,3` | `2.837,1` |

*(¹ Nguồn đối chiếu cũ: `data/dev_kmin_sweep_summary.json`, có lỗi Double-Truncation ở bản cũ `N=5, K_min=1` nên `avg_k` chỉ đạt `1,01`; ở `N=10..20` kết quả Cat 3 là `0/8` ở `K_min=1` và `1/8` ở `N=20, K_min=3`.)*

**Kết luận từ `B1`:** Trong phạm vi $N \in [10, 20]$ đã quét, đường cong hiệu năng **bão hòa hoàn toàn ngay tại $N = 15$**: `N = 15` và `N = 20` cho phân bố $k^*$ và kết quả QA trùng khớp `100%` (`0/162` câu có bước sụt điểm lớn nhất tại vị trí `15..19`), trong khi **`81/162` (`50,0%`) câu vẫn bị Adaptive-k tự do cắt ngay tại `k* = 1`** và **Cat 1 giữ nguyên `0,00%`** (`0/29`) ở cả ba mốc `K_min = 1`. Kết quả này củng cố thêm bằng chứng cho hạn chế cắt sớm của *Adaptive-k* dựa trên hiệu điểm số khi không có sàn $K_{\min}$.

### 4.4.2. Thí nghiệm B1.5: Quét sàn $K_{\min} \in \{6, 7, 8, 9, 10\}$ tại $N = 20$
Cố định $N = 20$, quét đơn biến sàn $K_{\min} \in \{6, 7, 8, 9, 10\}$ (hoàn tất `10/10` lượt cho `C5` và `C6`, `data/b1_5_kmin_floor_sweep_summary.json`). `Bảng 4.8` hợp nhất toàn bộ đường cong $K_{\min} \in \{1, 3, 5, 6, 7, 8, 9, 10\}$.

**Bảng 4.8. Đường cong toàn cảnh thí nghiệm `B1.5` — Quét sàn $K_{\min} \in \{1, 3, 5, 6, 7, 8, 9, 10\}$ trên Dev ($N = 182$)**

| Cấu hình (`C5 = C6`) | Acc Tổng | Cat 1 (`29`) | Cat 2 (`33`) | Cat 3 (`8`) | Cat 4 (`70`) | Cat 5 (`42`) | Avg `k_fin` | Prompt Tok | Acc / 100 Prompt | Trạng thái Pareto |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `N=20, K_min=1` (`B1`) | `30,77%` (`56`) | `0,00%` (`0`) | `15,15%` (`5`) | `0,0%` (`0`) | `27,14%` (`19`) | `76,19%` (`32`) | `2,24` | `246,1` | `12,50` | Pareto |
| `N=5, K_min=3` (*Mốc cũ*) | `35,71%` (`65`) | `3,45%` (`1`) | `21,21%` (`7`) | `25,0%` (`2`) | `27,14%` (`19`) | **`85,71%`** (`36`) | `2,67` | `273,5` | **`13,06`** | **Pareto (Mốc gốc)** |
| `N=5, K_min=5` (*Mốc cũ*) | `40,66%` (`74`) | `6,90%` (`2`) | `24,24%` (`8`) | `25,0%` (`2`) | `37,14%` (`26`) | **`85,71%`** (`36`) | `4,45` | `390,5` | `10,41` | Pareto |
| **`N=20, K_min=6` (`B1.5`)** | **`42,31%`** (`77`) | **`13,79%`** (`4`) | `24,24%` (`8`) | `50,0%` (`4`) | `38,57%` (`27`) | `80,95%` (`34`) | `5,61` | **`465,0`** | `9,10` | **Pareto ($K_{\min}^*=6$)** |
| `N=20, K_min=7` (`B1.5`) | `40,66%` (`74`) | `10,34%` (`3`) | `21,21%` (`7`) | `37,5%` (`3`) | `40,00%` (`28`) | `78,57%` (`33`) | `6,43` | `520,5` | `7,81` | **Bị Dominate** |
| `N=20, K_min=8` (`B1.5`) | `42,86%` (`78`) | `6,90%` (`2`) | `24,24%` (`8`) | `50,0%` (`4`) | `44,29%` (`31`) | `78,57%` (`33`) | `7,28` | `574,2` | `7,46` | Pareto |
| `N=20, K_min=9` (`B1.5`) | `44,51%` (`81`) | `10,34%` (`3`) | **`27,27%`** (`9`) | `37,5%` (`3`) | `44,29%` (`31`) | `83,33%` (`35`) | `8,13` | `629,6` | `7,07` | Pareto (Đỉnh F1 `0,1760`) |
| `N=20, K_min=10` (`B1.5`) | **`45,05%`** (`82`) | `10,34%` (`3`) | **`27,27%`** (`9`) | `50,0%` (`4`) | **`45,71%`** (`32`) | `80,95%` (`34`) | `8,98` | `684,4` | `6,58` | Pareto (Trần Acc đo) |

Từ `Bảng 4.8`, báo cáo ghi nhận ba phát hiện quan trọng (kèm hai cảnh báo bắt buộc theo Dòng 41):
1. **Chưa bão hòa tuyệt đối nhưng hiệu quả biên suy giảm mạnh sau `K_min = 6`:** Accuracy tổng vẫn nhích từ `44,51%` (`K_min=9`) lên `45,05%` (`K_min=10`), do đó chưa thể khẳng định điểm bão hòa tuyệt đối trong `[6, 10]`. Tuy nhiên, đoạn `K_min = 3 → 6` mang lại `+3,45` điểm % Acc / +100 tokens, còn đoạn `K_min = 6 → 10` chỉ đạt `+1,25` điểm % Acc / +100 tokens (`+2,74%` Acc cho `+47,2%` prompt tokens); đồng thời `K_min = 7` (`40,66%`, `520,5` tok) bị *dominate* bởi cả `K_min = 5` và `K_min = 6`. Ở `K_min = 9–10`, chỉ còn `5–6/162` câu có $k^* > K_{\min}$, cho thấy cơ chế *Adaptive-k* gần như thoái hóa thành *Fixed Top-K*.
2. **Cảnh báo cỡ mẫu nhỏ *(a)*:** Quan sát đỉnh *Cat 1* tại `K_min = 6` (`4/29 = 13,79%` so với `3/29 = 10,34%`) và các dao động ở *Cat 3* (`n = 8`) đến từ một lần chạy tất định trên cỡ mẫu rất nhỏ, có thể là nhiễu `1–2` câu và chưa đủ làm kết luận vững chắc.
3. **Phát hiện độc lập báo cáo GVHD *(b)*:** Phần tăng Accuracy tổng khi nâng $K_{\min}$ chủ yếu đến từ **Cat 4** (*Single-hop* dễ: `27,14% → 45,71%`), không phải từ nhóm suy luận khó *Cat 1/Cat 2*, trong khi **Cat 5 (*Adversarial*) thoái hóa** từ `85,71%` xuống `78,57%–83,33%` do ngữ cảnh nhiễu tăng cao. Hai mốc `K_min* = 6` (`~465` tok) và `K_min = 9/10` (`~630–684` tok) được chọn làm chuẩn đối chiếu cho `B2`.

### 4.4.3. Thí nghiệm B2: Đối chứng *Cumulative Threshold* (TIGRAG) — Kết quả âm hợp lệ
Thay duy nhất cơ chế cắt cuối sang công thức `(2.7)` của *TIGRAG* [21] trên $N = 20$ ứng viên (`data/b2_cumulative_threshold_summary.json`). Bên cạnh dải kế hoạch $\text{th}_\rho \in \{0,50; 0,60; 0,70; 0,80; 0,90\}$, đề tài bổ sung hai mốc $\text{th}_\rho \in \{0,30; 0,35\}$ để kẹp sát chi phí token của `K_min* = 6` (`~465` tokens). `Bảng 4.9` đối chiếu Pareto trực tiếp tại cùng mức token, và `Hình 4.2` minh họa hai đường cong trên Dev.

**Bảng 4.9. Đối chiếu Pareto trực tiếp tại cùng mức token trên Dev ($N = 182$): `B2` (*Cumulative Threshold*) vs `B1.5` (*Adaptive-k + Floor*)**

| Nhóm chi phí | Phương pháp / Tham số | Avg `k_fin` (All) | Phân bố `k_fin` (RET: Min..Max / Std) | Prompt Tok | Acc Tổng | Cat 1 (`29`) | Cat 2 (`33`) | Cat 4 (`70`) | Cat 5 (`42`) | Acc / 100P | Vị thế Pareto |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Vùng `~465` tok** | **`B2`: `th_ρ = 0,30`** | `5,20` | `5..6` (`Std 0,37`) | **`437,9`** | **`42,31%`** (`77`) | `13,79%` (`4`) | `24,24%` (`8`) | `38,57%` (`27`) | `80,95%` (`34`) | `9,66` | Bằng Acc `K_min=6` |
| **Vùng `~465` tok** | **`B1.5`: `K_min* = 6`** | `5,61` | `6..14` | `465,0` | **`42,31%`** (`77`) | `13,79%` (`4`) | `24,24%` (`8`) | `38,57%` (`27`) | `80,95%` (`34`) | `9,10` | Mốc đối chiếu Dev |
| **Vùng `~465` tok** | `B2`: `th_ρ = 0,35` | `6,07` | `6..7` (`Std 0,39`) | `495,6` | `40,11%` (`73`) | `10,34%` (`3`) | `21,21%` (`7`) | `38,57%` (`27`) | `78,57%` (`33`) | `8,09` | **Bị Dominate** |
| **Vùng `~630–684`** | **`B1.5`: `K_min = 9`** | `8,13` | `9..14` | **`629,6`** | `44,51%` (`81`) | `10,34%` (`3`) | `27,27%` (`9`) | `44,29%` (`31`) | **`83,33%`** (`35`) | `7,07` | Pareto |
| **Vùng `~630–684`** | **`B2`: `th_ρ = 0,50`** | `8,71` | `9..10` (`Std 0,41`) | `666,4` | **`45,05%`** (`82`) | `13,79%` (`4`) | `27,27%` (`9`) | `44,29%` (`31`) | `80,95%` (`34`) | `6,76` | Bằng Acc `K_min=10` |
| **Vùng `~630–684`** | **`B1.5`: `K_min = 10`** | `8,98` | `10..14` | `684,4` | **`45,05%`** (`82`) | `10,34%` (`3`) | `27,27%` (`9`) | `45,71%` (`32`) | `80,95%` (`34`) | `6,58` | Mốc đối chiếu Dev |
| **Dải cao `B2`** | `B2`: `th_ρ = 0,60` | `10,53` | `11..12` (`Std 0,37`) | `785,5` | `44,51%` (`81`) | `13,79%` (`4`) | `24,24%` (`8`) | `47,14%` (`33`) | `76,19%` (`32`) | `5,67` | **Bị Dominate** |
| **Dải cao `B2`** | `B2`: `th_ρ = 0,70` | `12,39` | `13..14` (`Std 0,28`) | `904,8` | `44,51%` (`81`) | `13,79%` (`4`) | `21,21%` (`7`) | `51,43%` (`36`) | `73,81%` (`31`) | `4,92` | **Bị Dominate** |
| **Dải cao `B2`** | `B2`: `th_ρ = 0,80` | `14,24` | **`16..16` (`Std 0,000`)** | `1.025,1` | `43,96%` (`80`) | `10,34%` (`3`) | `18,18%` (`6`) | `52,86%` (`37`) | **`73,81%`** (`31`) | `4,29` | **Bị Dominate nặng** |
| **Dải cao `B2`** | `B2`: `th_ρ = 0,90` | `16,02` | **`18..18` (`Std 0,000`)** | `1.139,9` | `43,96%` (`80`) | `13,79%` (`4`) | `18,18%` (`6`) | `52,86%` (`37`) | **`73,81%`** (`31`) | `3,86` | **Bị Dominate nặng** |

> `[CHÈN HÌNH 4.2: Biểu đồ đường so sánh Accuracy tổng, Accuracy Cat 5 (Adversarial) và Prompt Tokens trên tập Dev (N = 182) giữa B1.5 (K_min floor 1..10) và B2 (th_ρ 0.30..0.90). Nguồn dữ liệu: data/b1_5_kmin_floor_sweep_summary.json và data/b2_cumulative_threshold_summary.json]`

**Hình 4.2. Đường cong đánh đổi Accuracy – Prompt Tokens trên tập Dev ($N = 182$): B1.5 (*Adaptive-k + Floor*) đối chiếu B2 (*Cumulative Threshold*)**

**Kết luận thẳng thắn từ `B2` (kết quả âm hợp lệ theo Mục 7 `QUY_TAC_NGHIEN_CUU_AGENT.md`):**
1. **Không mang lại lợi ích vượt quá việc tăng `K_min` floor:** Tại cả hai vùng đối chiếu token (`~438–465` và `~630–684` tokens), *Cumulative Threshold* đạt Accuracy trùng khớp hoàn toàn với *Adaptive-k + floor* (`42,31%` và `45,05%`), trong khi mọi ngưỡng từ `0,60` đến `0,90` (kể cả đỉnh `0,80` của *TIGRAG* gốc [21]) đều bị *dominate* nặng. Chênh lệch 1 câu ở *Cat 1* (`4/29` vs `3/29`) nằm trong phạm vi nhiễu thống kê với $n = 29$.
2. **Nguyên nhân toán học (Thoái hóa thành Fixed Top-$k$):** Do phân bố điểm cosine của `all-MiniLM-L6-v2` trong top-20 phẳng (`min = 0,2445`, không có phân bố đuôi nặng như BM25$\times$PPR của *TIGRAG* [21] hay phân phối xác suất softmax của *Nucleus Sampling* [22]), tỷ lệ khối lượng tích lũy tiến rất đều theo hạng (`Std(k_final) = 0,28–0,41` ở `0,30–0,70` và bằng đúng **`0,000`** ở `th_ρ = 0,80` [`k=16` cố định trên `162/162` câu] và `th_ρ = 0,90` [`k=18` cố định trên `162/162` câu]).
3. **Thoái hóa Cat 5 và Cat 2 là hệ quả chung của việc giữ nhiều ngữ cảnh hơn:** Khi tăng $\text{th}_\rho$ lên `0,70–0,90`, *Cat 5* tụt từ `85,71%` xuống **`73,81%`** (`-11,90%`) và *Cat 2* tụt từ `27,27%` xuống **`18,18%`**, xác nhận đây là hiện tượng pha loãng ngữ cảnh chung chứ không phải lỗi riêng của *Adaptive-k*.

## 4.5. Kiểm chứng đóng băng một lần duy nhất cấu hình `C9` ($K_{\min} = 6, N = 20$) trên Lát cắt 1

Vì `B2` không vượt trội `B1.5`, đề tài chọn mốc $K_{\min}^* = 6$ (điểm cân bằng hiệu quả biên từ Dev `B1.5`) để đóng băng cấu hình **`C9`** (`V1_STRICT_SKIP`, `k_probe = 5` khóa cứng với `0` sai lệch Gating so với `C5`: `1.562 RETRIEVE / 220 SKIP`, $N = 20$, single-pass *Adaptive-k*, `gemma2:9b` `num_ctx = 4096`) và chạy **đúng 1 lần duy nhất** trên tập Test Lát cắt 1 ($N = 1.782$, `data/stage_c_c9_cut1_summary.json`). Cần nhấn mạnh rằng so với `C5`, `C9` thay đổi đồng thời **4 yếu tố** (`N: 5→20`, `K_min: 3→6`, sửa *single-pass* thay *Double-Truncation* [vốn làm thoái hóa `8,32%` lượt Cut 1 từ `4→3` ở `C5/C6`], và `num_ctx: 2048→4096`), nên đóng vai trò **kiểm chứng trọn gói (*bundled evaluation*)** cho điểm tối ưu từ Dev `B1.5` chứ không phải ablation đơn biến. Kết quả được trình bày tại `Bảng 4.10`, `Bảng 4.11` và `Bảng 4.12`.

**Bảng 4.10. Đối chiếu cấu hình đóng băng `C9` ($K_{\min}=6, N=20$) với `C1–C6` trên Lát cắt 1 ($N = 1.782$)**

| Cấu hình | Bootstrap QA Acc (Mean ± Std [95% CI]) | Token F1 | Chunks TB ($K_{\text{avg}}$) | Prompt Tokens | Gating Tokens | Total (P+G) | Acc / 100 Prompt | Acc / 100 Total | Turn Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **C2** (Always Top-5) | `40,43% ± 1,66%` [`37,62%`, `43,99%`] | `0,1652` | `5,00` | `476,4` | `0,0` | `476,4` | `8,47` | `8,47` | `2.892,4` |
| **C3** (Relative Cutoff `α=0,85`) | `38,79% ± 1,40%` [`36,39%`, `41,65%`] | `0,1585` | `3,89` ¹ | `378,2` | `0,0` | `378,2` | `10,25` | `10,25` | `2.796,0` |
| **C4** (Single Threshold `0,48`) | `38,36% ± 1,27%` [`36,04%`, `40,85%`] | `0,1590` | `3,89` | `383,8` | `0,0` | `383,8` | `9,99` | `9,99` | `2.843,2` |
| **C5** (Proposed V1, $K_{\min}=3$) | `36,64% ± 1,61%` [`33,77%`, `39,92%`] | `0,1552` | **`2,63`** | **`295,5`** | `40,7` | **`336,2`** | **`12,38`** | **`10,88`** | **`2.724,0`** |
| **C9 (Proposed V3, $K_{\min}=6$)** | **`41,43% ± 1,48%`** [`38,68%`, `44,40%`] | **`0,1738`** | `5,44` | `506,5` | `40,7` | `547,1` | `8,19` | `7,58` | `2.910,0` |

*(Ghi chú: Số liệu `C1–C6` giữ nguyên theo bảng Lát cắt 1 đã nghiệm thu tại `FINAL_RESULTS_SUMMARY.md`; `C9` tính với cùng phương pháp Cluster Bootstrap `B=1.000, seed=42`, tỷ lệ mẫu thực đo của `C9` là `739/1.782 = 41,47%`, Completion tokens TB `13,5`.)*

**Bảng 4.11. Kiểm định *Paired Exact McNemar* của `C9` so với từng cấu hình `C1–C6` ($N = 1.782$)**

| Cặp so sánh | $\Delta\text{Acc}$ mẫu ghép cặp | `C9` thắng ($b$) | Baseline thắng ($c$) | Exact McNemar ($p$) | $\chi^2$ Edwards ($p$) | Kết luận |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **C9 vs C1** | **`+10,94%`** (`41,47%` vs `30,53%`) | `354` | `159` | **`0,00000` ($p < 0,001$)** | `73,36` (`0,00000`) | **C9 vượt trội C1** |
| **C9 vs C2** | **`+1,12%`** (`41,47%` vs `40,35%`) | `99` | `79` | **`0,15422` ($p \ge 0,05$)** | `2,03` (`0,15442`) | **Đóng hoàn toàn khoảng cách; tương đương thống kê** |
| **C9 vs C3** | **`+2,69%`** (`41,47%` vs `38,78%`) | `136` | `88` | **`0,00163` ($p < 0,01$)** | `9,86` (`0,00169`) | **C9 vượt C3 có ý nghĩa thống kê** |
| **C9 vs C4** | **`+3,14%`** (`41,47%` vs `38,33%`) | `98` | `42` | **`0,000002` ($p < 0,001$)** | `21,61` (`0,000003`) | **C9 vượt C4 có ý nghĩa thống kê** |
| **C9 vs C5** | **`+4,88%`** (`41,47%` vs `36,59%`) | `140` | `53` | **`0,00000` ($p < 0,001$)** | `38,32` (`0,00000`) | **C9 tăng mạnh vs C5 (`+87` câu ròng)** |
| **C9 vs C6** | **`+4,77%`** (`41,47%` vs `36,70%`) | `137` | `52` | **`0,00000` ($p < 0,001$)** | `37,33` (`0,00000`) | **C9 tăng mạnh vs C6 (`+85` câu ròng)** |

**Bảng 4.12. Phân rã theo nhóm câu hỏi của `C9` so với `C2` và `C5` trên Lát cắt 1 ($N = 1.782$)**

| Nhóm câu hỏi ($n$) | C2 (Top-5) | C5 ($K_{\min}=3$) | **C9 ($K_{\min}=6, N=20$)** | Chênh lệch `C9 − C5` | Chênh lệch `C9 − C2` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **LoCoMo Cat 1 – Multi-hop** (`239`) | `15,48%` (`37`) | `11,72%` (`28`) | **`17,99%`** (`43`) | `+6,27%` (`+15`) | `+2,51%` (`+6`) |
| **LoCoMo Cat 2 – Temporal** (`258`) | **`16,28%`** (`42`) | `10,08%` (`26`) | `12,02%` (`31`) | `+1,94%` (`+5`) | `-4,26%` (`-11`) |
| **LoCoMo Cat 3 – Open-domain** (`83`) | `15,66%` (`13`) | `14,46%` (`12`) | **`19,28%`** (`16`) | `+4,82%` (`+4`) | `+3,62%` (`+3`) |
| **LoCoMo Cat 4 – Single-hop** (`727`) | `35,08%` (`255`) | `29,57%` (`215`) | **`39,34%`** (`286`) | **`+9,77%` (`+71`)** | `+4,26%` (`+31`) |
| **LoCoMo Cat 5 – Adversarial** (`375`) | `83,73%` (`314`) | **`85,33%`** (`320`) | `82,40%` (`309`) | **`-2,93%` (`-11`)** | `-1,33%` (`-5`) |
| **LongMemEval subset** (`100`) | **`58,00%`** (`58`) | `51,00%` (`51`) | `54,00%` (`54`) | `+3,00%` (`+3`) | `-4,00%` (`-4`) |

**Phân tích trung thực về đánh đổi của `C9`:**
1. **Đóng hoàn toàn khoảng cách Accuracy:** `C9` đạt độ chính xác và `Token F1` cao nhất toàn bộ 7 cấu hình (`41,43% ± 1,48%`, `F1 = 0,1738`), đảo chiều thắng có ý nghĩa thống kê trước `C3` ($p = 0,00163$) và `C4` ($p < 0,001$), đồng thời tương đương / nhỉnh hơn nhẹ `C2` (`+1,12%`, $p = 0,15422$).
2. **Mất lợi thế tiết kiệm token cốt lõi:** Đổi lại, prompt tokens của `C9` (`506,5`) tăng `+71,4%` so với `C5` và **vượt `C2` (`476,4`) `+6,3%`**; tổng token tính cả Gating (`547,1`) **đắt hơn `C2` `+14,8%`** (`+70,7` tokens), kéo hiệu suất `Acc / 100 Prompt Tok` tụt từ `12,38` (`C5`) xuống **`8,19`** (`7,58` trên tổng token — thấp hơn cả `C2` `8,47`). Như vậy, trên đường biên Pareto, `C5/C6` (*Resource Optimizer*) và `C9` (*Accuracy Maximizer*) hình thành hai cực đánh đổi đối lập nhau.
3. **Xác nhận chéo xu hướng từ Dev:** `81,6%` phần tăng ròng của `C9` so với `C5` (`+71 / +87` câu) vẫn đến từ nhóm dễ *Cat 4*; *Cat 1* tăng lên `17,99%` nhưng vẫn bị giới hạn bởi trần truy xuất; *Cat 2* (`12,02%`) vẫn kém `C2` (`16,28%`); và *Cat 5 Adversarial* suy giảm (`85,33% → 82,40%`, mất `11` câu) đúng như dự báo từ `B1.5` và `B2`.

## 4.6. Phân tích ca lỗi (Failure Case Analysis) và Kiểm toán phạm vi Dual-Memory

### 4.6.1. Mổ xẻ 12 ca `SKIP` tại Tầng 2 Arbitrator của `C5` trên Lát cắt 1
Trong `210` câu đi qua Tầng 2 của `C5` (Lát cắt 1), Trọng tài *TA-ARE* phán quyết `RETRIEVE` `198` câu và `SKIP` đúng **`12` câu** (`data/c5_tier2_skip_cases_for_error_analysis.json`). Kiểm tra trực tiếp đối chiếu nhãn vàng và phán quyết cuối cùng từ `data/stage_c_run2_results.jsonl` được tổng hợp trong `Bảng 4.13`.

**Bảng 4.13. Tổng hợp phân tích 12 ca `SKIP` tại Tầng 2 Arbitrator của `C5` trên Lát cắt 1**

| Phân loại | Số lượng | Danh sách `uid` tiêu biểu & Category | Điểm $s_1$ / $\Delta s$ | Phán quyết Judge (`C5`) | Nguyên nhân gốc rễ |
| :--- | :---: | :--- | :---: | :---: | :--- |
| **True Negatives (TN)** — Chặn đúng nhiễu | **`4`** | `conv-41_qa_0181_cat5`, `0184_cat5`, `0187_cat5`, `conv-43_qa_0189_cat5` (đều Cat 5) | `0,450–0,479` / `0,030–0,069` | **`4/4 YES`** (Từ chối đúng sự kiện không có thật) | *TA-ARE* nhận diện đúng câu hỏi không có bằng chứng phù hợp ở ngữ cảnh gần, chặn đứng ô nhiễm ngữ cảnh |
| **False Negatives (FN)** — Bỏ sót truy xuất | **`8`** | `conv-41_qa_0126_cat4`, `conv-43_qa_0029_cat1`, `0119_cat4`, `0171_cat4`, `conv-47_qa_0080_cat4`, `0127_cat4`, `conv-50_qa_0051_cat2`, `longmem_38146c39` (`preference`) | `0,444–0,473` / `0,032–0,095` | **`8/8 NO`** (Generator báo *"not mentioned"*) | Xem phân tích 2 nguyên nhân gốc rễ bên dưới |

Hai nguyên nhân gây ra `8` ca *False Negatives* tại Tầng 2 gồm:
1. **Thiếu tín hiệu thực thể tóm tắt ở *No-Document Probe* và nhiễu đa ngữ tồn dư (`7` câu *LoCoMo*):** Theo chiến lược *No-Document Probe* (không nhồi đoạn văn bản từ kho; kích thước thực đo trung bình của prompt `TA-ARE` là **`345,20` tokens/lượt gọi** trên Lát cắt 1 [`min=336, max=371`] và **`472,58–472,72` tokens/lượt gọi** trên Lát cắt 2 [`min=463, max=483`] do khung 4-shot ICL tiếng Việt), với các câu hỏi chứa thực thể cụ thể nhưng không có từ khóa chỉ thời gian vĩ mô (như *"What map does Tim show to his friend John?"* hay *"Where does James get his ideas from?"*), Trọng tài dễ nhầm sang câu hỏi tri thức tổng quát. Đồng thời, sự lệch ngôn ngữ giữa chỉ dẫn/4-shot tiếng Việt trong `build_ta_are_prompt()` và câu hỏi tiếng Anh là biến nhiễu tiềm ẩn góp phần vào `8` ca `FN` này (trên chính 12 ca `SKIP` này, `C2` trả lời đúng tới `8/12` câu so với `4/12` của `C5`).
2. **Nhầm lẫn câu hỏi sở thích ẩn (*`longmem_38146c39`*):** Câu hỏi *"I've been feeling like my chocolate chip cookies need something extra. Any advice?"* mang hình thức hỏi xin lời khuyên nấu ăn phổ quát, nhưng nhãn vàng thuộc nhóm `single-session-preference` đòi hỏi hồi tưởng thói quen cũ của người dùng (*dùng đường turbinado*). Trọng tài đánh giá dựa trên ngữ nghĩa bề mặt đã phán quyết `SKIP`, làm *Generator* thiếu bằng chứng cá nhân và trả lời sai (`NO`).

### 4.6.2. Các nút thắt hệ thống và Kiểm toán phạm vi *Dual-Memory*
- **Nút thắt *Bi-encoder Ranking Trap* trên suy luận đa bước (*Cat 1*):** Dù đã loại bỏ cắt quá tay bằng `C9` ($K_{\min}=6, N=20$), *Cat 1* vẫn dừng ở mức `17,99%` (`43/239`), cho thấy khoảng trống lớn nằm ở chất lượng xếp hạng của mô hình nhúng đơn lẻ `all-MiniLM-L6-v2` (không nối kết được các thực thể phân tán qua nhiều lượt hội thoại).
- **Thoái hóa nhóm *Adversarial* (*Cat 5*) theo độ dài ngữ cảnh:** Xác nhận nhất quán qua cả `B1.5` (`85,71% → 78,57%`), `B2` (`85,71% → 73,81%`) và `C9` (`85,33% → 82,40%`): việc giữ thêm đoạn trích ít liên quan làm tăng nguy cơ LLM bị nhiễu và đồng thuận nhầm với tiền đề sai.
- **Kiểm toán trung thực phạm vi *Dual-Memory* và *API Non-determinism* (*Stress-Test #3 & #6*):** Kiểm toán trực tiếp mã nguồn `retrieval_gating.py` và các tệp nhật ký chạy `stage_c_run2_results.jsonl`, `stage_c_cut2_results.jsonl` xác nhận: dù `data/benchmark_semantic_store` lưu `43` *gists*, tần suất kích hoạt nhánh *Macro-Intent Semantic Routing* (`TargetMemoryStore.SEMANTIC`) đạt đúng **`0/182 (0,00%)`** trên Dev, **`0/1.782 (0,00%)`** trên Lát cắt 1 (`208/208` ca `LOW_CONFIDENCE` của `C6` đều là `SKIP`; `target_store` chỉ gồm `1.562 EPISODIC` và `220 NONE`; `semantic_gists_retrieved = 0`) và **`0/400 (0,00%)`** trên Lát cắt 2. Khác biệt `2/1.782` quyết định Gating giữa `C5` và `C6` trên Lát cắt 1 (`conv-41_qa_0014_cat3` và `conv-47_qa_0080_cat4`, cả hai đều nằm ở `AMBIGUOUS_FALLBACK`, `tier_used = 2`) hoàn toàn do **tính bất định (`0,95% = 2/210`) của Gemini API tại `T = 0,0`**, không phải do *Macro-Routing* kích hoạt. Do đó, kết luận thực nghiệm trên benchmark phản ánh trực tiếp hiệu năng *Read-Path Retrieval Gating* trên kho *Episodic*, còn nhánh *Semantic Routing* được bảo chứng ở mức kiểm thử đơn vị và *Controlled Empirical Probe* (Dòng 20).

---

> **[PHIẾU TỰ PHẢN BIỆN & KIỂM TOÁN DÀNH CHO TÁC GIẢ — XÓA TRƯỚC KHI NỘP]**
>
> **A. Adversarial Stress-Test (Câu hỏi xoáy từ Hội đồng):**
> 1. *Reviewer:* “Tại sao trên Lát cắt 1 (`Bảng 4.1`), `C5` có Bootstrap Mean `36,64%` còn trong `Bảng 4.2` lại ghi $\Delta = -1,74\%$ so với `C4` (`38,36%`), trong khi `36,64 - 38,36 = -1,72%`?”
>    → *Hướng trả lời:* Đã giải thích rõ ngay đầu Chương 4 (quy ước Dòng 27): `Bảng 4.1` trình bày **Cluster Bootstrap Mean** theo cụm hội thoại, còn `Bảng 4.2` (*Paired Exact McNemar*) tính trên **tập mẫu thực đo ghép cặp $N = 1.782$** (`36,59% - 38,33% = -1,74%`, $b=78, c=109$). Sự sai khác `0,02%` hoàn toàn minh bạch và truy vết được.
> 2. *Reviewer:* “Ở Lát cắt 1, `C9` thắng `C2` `+1,12%` ($p = 0,154$) nhưng đắt hơn `C2` `+14,8%` total tokens. Vậy có lý do gì để chọn `C9` thay vì giữ `C2` luôn cho đơn giản?”
>    → *Hướng trả lời:* Không có lý do để chọn `C9` nếu mục tiêu là tiết kiệm token — chính vì vậy Chương 4 báo cáo trung thực rằng `C9` **mất lợi thế tiết kiệm token của `C5/C6`**. Giá trị khoa học của `C9` là chứng minh: (1) khoảng cách Accuracy `-3,76%` của `C5` trước `C2` không phải do *Gating* bị hỏng mà do sàn `K_min = 3` giữ ít chunks; và (2) không thể đồng thời đóng kín khoảng cách Accuracy bằng cách tăng $K_{\min}$ mà không trả giá bằng chi phí token tương ứng.
> 3. *Reviewer:* “Trên 8 ca `False Negatives` ở Mục 4.6.1, lỗi nằm ở `TA-ARE Arbitrator` (`0` document context). Nếu đưa `top-1` snippet vào cho Trọng tài thì sao?”
>    → *Hướng trả lời:* Đưa nội dung tài liệu vào Trọng tài sẽ phá vỡ nguyên tắc *No-Document Probe* và tái diễn bẫy `+28,2%` token cảnh báo ở [14]; tuy nhiên đây là một hướng cải tiến tiềm năng (truyền tiêu đề/thực thể cô đọng) có thể đề xuất cho Khóa luận Tốt nghiệp.
>
> **B. Claim-to-Evidence Audit:**
> | Khẳng định trong Chương 4 | Nguồn bằng chứng trực tiếp | Nhãn | Nguy cơ suy diễn quá mức |
> | :--- | :--- | :---: | :--- |
> | Toàn bộ số liệu `Bảng 4.1`–`4.6` (Cut 1 & Cut 2 `C1–C6`) | `data/FINAL_RESULTS_SUMMARY.md`, `stage_c_run1_results.jsonl`, `stage_c_run2_results.jsonl`, `stage_c_cut2_results.jsonl` | `(a)` Đã kiểm chứng | Tách bạch rõ `Bootstrap Mean` vs `Direct Pooled` & McNemar. |
> | Kết quả vùng Tầng 2 (`N=210`: `35,24%` vs `21,43%`, $p=0,00001$; `N=198`: `35,35%` vs `20,71%`, $p=0,00001$; bản cũ `C5-v1`: `28,79%`, $p=0,02263$) | `scratch/audit_draft_v2_forensics.py`, `scratch/run_mcnemar_analysis_batch1.py`, Dòng 28 | `(a)` Đã kiểm chứng | Thừa nhận thẳng thiên lệch `YES` (`94,29%`/`97,67%`) và `SKIP` precision chỉ `4/12` so với hạ ngưỡng tĩnh `C4`. |
> | Chuỗi Dev `B1`, `B1.5`, `B2` (kết quả âm `Cumulative Threshold`) | `data/b1_pool_depth_sweep_summary.json`, `b1_5_kmin_floor_sweep_summary.json`, `b2_cumulative_threshold_summary.json` | `(a)` Đã kiểm chứng | Giữ nguyên cảnh báo cỡ mẫu nhỏ Cat 1 (`n=29`) và Cat 3 (`n=8`). |
> | Kết quả `C9` ($N=1.782$, Bootstrap `41,43%`, McNemar vs `C1–C6`) | `data/stage_c_c9_cut1_summary.json`, `stage_c_c9_cut1_results.jsonl` | `(a)` Đã kiểm chứng | Nêu thẳng mất lợi thế token và không thử biến thể khác trên Test. |
> | Phân tích 12 ca `SKIP` Tầng 2 (`4 TN`, `8 FN`) | `data/c5_tier2_skip_cases_for_error_analysis.json`, `data/stage_c_run2_results.jsonl` | `(a)` Đã kiểm chứng | Đã xác minh trực tiếp nhãn `judge_decision` cuối cho cả 12 câu. |
>
> **C. Giả định ẩn & Điều kiện gãy:**
> - Toàn bộ kết luận so sánh hiệu năng `C1–C6` và `C9` gắn liền với bộ tạo sinh cục bộ `gemma2:9b` và mô hình nhúng `all-MiniLM-L6-v2`. Khi nâng cấp lên mô hình tạo sinh mạnh hơn hoặc mô hình nhúng/tái xếp hạng chuyên sâu về suy luận đa bước, đường biên *Pareto* giữa *Always-Retrieve* và *Retrieval Gating* có thể dịch chuyển đáng kể.
>
> **D. Checklist chốt mục:**
> - [x] Công bố bảng chính bằng `Cluster Bootstrap Mean ± Std [95% CI]`, tách bạch `McNemar` và `Acc/100 Tok` theo mẫu thực đo.
> - [x] Đưa đầy đủ kết quả âm (`B2` không vượt `K_min` floor, `C9` mất lợi thế token, `C5/C6` thua Acc tuyệt đối ở Cut 1, `Cat 5` thoái hóa khi nhiều context).
> - [x] Đúng nhãn `LoCoMo Cat 1–5`, không sót phần `12 ca SKIP` hay `Stress-Test #3 & #6`.
> - [x] Không thêm trích dẫn mới ngoài `[1]–[27]`; `Bảng 4.1`–`4.13` đặt trên bảng, `Hình 4.1`–`4.2` đặt dưới hình.
