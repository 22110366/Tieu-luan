# KỊCH BẢN BÁO CÁO TIỂU LUẬN CHUYÊN NGÀNH VỚI GIẢNG VIÊN HƯỚNG DẪN

- **Giảng viên hướng dẫn:** ThS. Đoàn Minh Trí
- **Sinh viên thực hiện:** Phạm Quốc Long — MSSV: `22110366`
- **Đề tài:** Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
- **Thời lượng dự kiến:** `10–12 phút` trình bày + hỏi đáp phản biện

---

## PHẦN 1. KỊCH BẢN TRÌNH BÀY THEO MỐC THỜI GIAN (10–12 PHÚT)

### Mốc 1 (`0:00 – 1:30`): Đặt vấn đề và Phạm vi TLCN
> *"Em xin kính chào Thầy Đoàn Minh Trí. Hôm nay em xin phép trình bày kết quả Tiểu luận Chuyên ngành với đề tài: Kiến trúc bộ nhớ kép tích hợp Retrieval Gating cho AI Agent."*
> *"Bài toán xuất phát từ thực tế khi tác tử AI trò chuyện dài hạn: nếu nhồi toàn bộ lịch sử vào cửa sổ ngữ cảnh như cấu hình C1, độ phức tạp tính toán của cơ chế tự chú ý tăng theo bậc hai $O(L^2)$ theo độ dài đầu vào $L$, dung lượng bộ nhớ KV Cache tăng tuyến tính $O(L)$, tổng chi phí token API tích lũy qua nhiều lượt tăng nhanh và hệ thống buộc phải cắt bỏ (truncate) các lượt cũ khi vượt trần dung lượng, đồng thời còn dính hiệu ứng Lost in the Middle — thực nghiệm của em trên tập LongMemEval OOD cho thấy C1 rớt xuống chỉ còn 4,26%. Còn nếu áp dụng RAG truyền thống luôn truy xuất ở mọi lượt (Always-Retrieve), câu hỏi xã giao bị phình prompt còn câu nhiễu dễ gây ô nhiễm ngữ cảnh."*
> *"Do phạm vi là Tiểu luận Chuyên ngành, em khóa chặt trọng tâm vào **Retrieval Gating ở đường đọc** trên mô hình đóng băng (không fine-tune), còn tầng Semantic Memory giữ ở mức tóm tắt theo lô đơn giản kèm suy giảm theo thời gian, đúng như khuyến nghị giữ nguyên chi tiết sự kiện của nhóm nghiên cứu Microsoft Research."*

### Mốc 2 (`1:30 – 3:30`): Kiến trúc V3 và 3 cơ chế chính
> *"Thưa Thầy, trên `Hình 2.1` là sơ đồ tổng thể Kiến trúc V3 gồm hai đường ghi–đọc tách biệt. Trọng tâm nằm ở đường đọc hai tầng trên `Hình 2.2`:"*
> - **Cơ chế 1 (`Zero-Cost Dual Probe`, 0 token):** Truy vấn Top-5 trong Episodic Store (`all-MiniLM-L6-v2`) lấy độ tương đồng cao nhất $s_1$ và hiệu số suy giảm $\Delta s = s_1 - s_5$ để nhận diện bẫy *Magnitude Mirage* (điểm $s_1$ cao nhưng phân bố top-5 phẳng).
> - **Cơ chế 2 (`Bộ phân định 3 miền & Trọng tài Tầng 2 TA-ARE`):** Dùng bộ tham số khóa cứng trên tập Dev (`182` câu): $\tau_{\text{low}}=0,44, \tau_{\text{high}}=0,48, \delta_{\text{margin}}=0,02$. Vùng cao ($\ge 0,48$ và $\Delta s \ge 0,02$) truy xuất thẳng; vùng điểm thấp ($\le 0,44$) đi nhánh `V1 Strict SKIP` (`C5`) hoặc `V2 Macro-Intent` (`C6`); riêng vùng mơ hồ và vùng nghi Mirage chuyển qua Trọng tài `gemini-3.5-flash-lite` với prompt *No-Document Probe* 4-shot có neo thời gian (`TA-ARE`).
> - **Cơ chế 3 (`Cắt ngữ cảnh hậu truy xuất`):** Áp dụng *Adaptive-k* cộng sàn $K_{\min} = 3$ ở `C5/C6`, và mở rộng kiểm chứng trọn gói (bundled evaluation) lên $N = 20, K_{\min} = 6$ ở `C9`.

### Mốc 3 (`3:30 – 5:30`): Thiết lập công bằng và Kiểm soát sự cố kỹ thuật
> *"Về thiết lập thực nghiệm, em tách hoàn toàn tập Dev (`182` câu) để chốt ngưỡng, sau đó chạy đối chứng công bằng trên hai lát cắt độc lập: **Lát cắt 1 (`1.782` câu)** gồm `1.682` LoCoMo và `100` LongMemEval, và **Lát cắt 2 OOD (`400` câu)** LongMemEval trên kho `197.352` traces."*
> *"Cả 7 cấu hình `C1–C6` và `C9` dùng chung embedding `all-MiniLM-L6-v2`, chung generator cục bộ `gemma2:9b` (`T = 0,0`, riêng `num_ctx = 6144` cho `C1`, `2048` cho `C2–C6`, `4096` cho `B1–B2/C9`) và chung bộ chấm `PROMPT_JUDGE_V1`. Trong quá trình làm, em đã phát hiện và khắc phục triệt để ba lỗi lớn: khóa ghi ChromaDB bằng `eval_mode = True`, chuẩn hóa 100% prompt Generator sang tiếng Anh để hết nhiễu ngôn ngữ, sửa lỗi nuốt ngoại lệ API Tầng 2 sang `Fail-Fast`, đồng thời kiểm định thủ công mù `20` mẫu mỗi đợt đạt đồng thuận `100%` (Stage B) và `95,0%` (Stage C)."*

### Mốc 4 (`5:30 – 9:30`): Kết quả trung thực (Cut 1, Cut 2 OOD, B1–B1.5–B2 & C9)
> *"Thưa Thầy, em xin báo cáo thẳng cả mặt đạt được lẫn các hạn chế thực tế từ số liệu đã kiểm toán:"*
> 1. **Trên Lát cắt 1 (`Bảng 4.1`, `Hình 4.1`):** `C5/C6` thắng `C1` `+6,06%` ($p < 0,001$) và giảm `92,3%` prompt tokens, đạt hiệu suất `Acc / 100 Prompt Tokens` cao nhất toàn hệ thống (`12,38–12,42` vs `8,47` của `C2`). Tuy nhiên, Bootstrap Accuracy của `C5` (`36,64%`) vẫn thấp hơn `C2` (`40,43%`, $\Delta = -3,76\%, p < 0,001$), `C3` (`38,79%`, $p = 0,00374$) và `C4` (`38,36%`, $p = 0,02798$). Điểm trung thực em tự kiểm toán được là: trong phần tiết kiệm prompt token so với `C2`, khoảng **`68,80%` đến từ bước cắt hậu truy xuất về 3 đoạn** (do lỗi *Double-Truncation* làm `8,32%` lượt bị ép từ `4→3`), còn hành động `SKIP` của Gating đóng góp **`31,20%`**.
> 2. **Trên Lát cắt 2 OOD (`Bảng 4.4–4.5`):** Lưu lượng Tầng 2 vẫn giữ an toàn ở `10,75%` ($\le 15\%$). `C5` (`28,99%`) đạt mức tương đương thống kê với `C4` (`31,23%`, $p = 0,32843$) nhưng tiếp tục giảm `24,5%` prompt tokens (`18,4%` tổng tokens), trong khi `C1` sụp đổ còn `4,26%`.
> 3. **Vùng Tầng 2 (`N = 210` câu):** Trên `C5-v2`, `C5` thắng áp đảo `C4` (`35,24%` vs `21,43%`, $p = 0,00001$), chứng minh vùng giao thoa và Mirage chứa nhiều bằng chứng có ích. Nhưng `TA-ARE` thiên lệch `YES` tới `94,29%` (Cut 2 là `97,67%`) và chỉ `SKIP` đúng `4/12` câu.
> 4. **Để trả lời RQ4 về cải thiện độ chính xác hậu truy xuất (`B1`, `B1.5`, `B2` & `C9`):**
>    - Quét `N ∈ {10, 15, 20}` với `K_min = 1` (`B1`) bão hòa tại `N = 15` (`30,77%`), 50% câu vẫn bị cắt ở `k* = 1`.
>    - Nâng sàn `K_min ∈ [6, 10]` (`B1.5`) đạt mốc cân bằng biên tại `K_min* = 6` (`42,31%`).
>    - Thử thay bằng *Cumulative Threshold* `TIGRAG` (`B2`, `Hình 4.2`) cho **kết quả âm hợp lệ**: không vượt `K_min` floor ở cùng mức token vì phân bố cosine quá phẳng (`Std = 0,000` ở `th_ρ = 0,80/0,90`).
>    - Đem mốc đóng băng `C9` ($K_{\min} = 6, N = 20$) chạy đúng 1 lần trên Lát cắt 1 (`Bảng 4.10–4.12`, `Hình 4.3`): Accuracy lên **`41,43%` Bootstrap (`41,47%` Direct)** — **thắng `C3`, `C4` và đóng hoàn toàn khoảng cách với `C2` (`+1,12%`, $p = 0,15422$)**, nhưng đổi lại tổng token tăng lên `547,1` (đắt hơn `C2` `+14,8%`) và mất lợi thế tiết kiệm token ban đầu.

### Mốc 5 (`9:30 – 11:30`): Hạn chế minh bạch và Hướng mở rộng lên KLTN
> *"Tóm lại thưa Thầy, TLCN đã định vị rõ hai cực trên đường biên Pareto (`C5` tiết kiệm tài nguyên vs `C9` tối đa hóa độ chính xác) và chứng minh bằng thực nghiệm rằng không thể đóng khoảng cách Accuracy bằng cách chỉnh bước cắt trên cùng bộ truy xuất Bi-encoder. Đồng thời em cũng báo cáo rõ 3 giới hạn thực tế: nhánh Macro-Routing `C6` kích hoạt `0%` trên benchmark vi mô nên `semantic_gists_retrieved = 0`, nút thắt Bi-encoder giữ Cat 1 dưới `18%`, và việc dùng Proxy Judge ở một số đợt. Hướng KLTN sắp tới em đề xuất nâng cấp Hybrid Retrieval + Reranker, kích hoạt luồng đọc phối hợp `BOTH` và Memory Consolidation giải quyết xung đột thời gian. Em xin lắng nghe góp ý của Thầy ạ."*

---

## PHẦN 2. GỢI Ý KHUNG SLIDE NGẮN GỌN (11 SLIDE)

| Slide | Tiêu đề Slide | Hình / Bảng đưa vào | 2–3 ý nói chốt |
| :---: | :--- | :--- | :--- |
| **1** | Trang bìa & Mục tiêu đề tài | — | Giới thiệu đề tài, nhấn mạnh trọng tâm Read-Path Retrieval Gating (không fine-tune). |
| **2** | Vấn đề thực tế & Khoảng trống | Số liệu `C1` Cut 2 (`4,26%`), `Bảng 1.1` tóm tắt | Hai cực bất lợi: Full-Context (*Lost in the Middle*) vs Always-Retrieve (phình/nhiễu prompt). |
| **3** | Kiến trúc tổng thể Dual-Memory V3 | **`Hình 2.1`** | Tách Write-Path (Episodic + Semantic lô 10) và Read-Path Cascade 2 tầng. |
| **4** | Cơ chế Retrieval Gating & Chống Mirage | **`Hình 2.2`**, Công thức `(2.2)–(2.6)`, `Bảng 2.1` tóm tắt | Song tín hiệu $(s_1, \Delta s)$, 3 miền rủi ro (`0,44 / 0,48 / 0,02`), TA-ARE & hậu truy xuất. |
| **5** | Thiết lập thực nghiệm & Kiểm soát lỗi | `Bảng 3.1`, `Bảng 3.2` rút gọn | Dev `182` chốt ngưỡng; Cut 1 `1.782` + Cut 2 `400`; `eval_mode`, Fail-Fast, Human Verify `95%–100%`. |
| **6** | Kết quả Lát cắt 1 & Đường biên Pareto | `Bảng 4.1`, `Bảng 4.2`, **`Hình 4.1`** | `C5` thắng `C1` `+6,06%`, đỉnh `Acc/100P = 12,38`; đánh đổi `-3,76%` vs `C2` & bóc confounder `68,8%` vs `31,2%`. |
| **7** | Tổng quát hóa OOD trên Lát cắt 2 | `Bảng 4.4`, `Bảng 4.5`, `Bảng 4.6` | Lưu lượng Tầng 2 `10,75%` ($\le 15\%$); `C5` ngang `C4` ($p=0,328$) nhưng giảm `24,5%` prompt tokens; `C1` sụp `4,26%`. |
| **8** | Giá trị Tầng 2 (`N=210`) & Phân tích `SKIP` | Số liệu `N=210` & `N=198`, `Bảng 4.13` | `C5-v2` thắng `C4` (`35,24%` vs `21,43%`, $p=0,00001$); thẳng thắn hạn chế `94,3% YES` & `8 FN`. |
| **9** | Chuỗi chẩn đoán Dev (`B1, B1.5, B2`) | `Bảng 4.7`, `Bảng 4.9`, **`Hình 4.2`** | `B1` bão hòa ở `N=15`; `B1.5` chốt `K_min*=6`; `B2` kết quả âm do cosine phẳng; Cat 5 thoái hóa. |
| **10** | Kiểm chứng đóng băng `C9` trên Test Cut 1 | `Bảng 4.10`, `Bảng 4.11`, **`Hình 4.3`** | `C9` (`41,43%`) đóng kín gap với `C2` ($p=0,154$), nhưng tổng token `547,1` đắt hơn `C2` `+14,8%`. |
| **11** | Kết luận, Giới hạn & Hướng lên KLTN | Bảng 4 RQ & 4 hướng KLTN | Chốt bài học Bi-encoder trap & kế hoạch Hybrid Retrieval + Reranker + đọc phối hợp `BOTH`. |

---

## PHẦN 3. BỘ 10 CÂU HỎI XOÁY KHÓ NHẤT & ĐÁP ÁN BẢO VỆ CÓ SỐ LIỆU THẬT

### Câu 1: *"Vì sao `C5/C6` thua Accuracy `C2` tới `-3,76%` ở Cut 1 ($p < 0,001$)?"*
- **Trả lời:** Thưa Thầy, nguyên nhân chính không phải do Tầng 2 gating bỏ sót nhiều (trên `210` câu Tầng 2, `C5` ngang `C2`: `74/210` vs `75/210`, chỉ thua ròng 4 câu ở `12` ca `SKIP`), mà chủ yếu do `C5/C6` giữ **`3,00` chunks** trên mỗi lượt truy xuất so với `5,00` chunks của `C2` (bị ép về 3 do lỗi *Double-Truncation*), làm hụt bằng chứng ở nhóm `Cat 4 Single-hop` (`29,6%` vs `35,1%`) và `Cat 2 Temporal` (`10,1%` vs `16,3%`). Bằng chứng trực tiếp là khi giữ nguyên quy tắc Gating của `C5` nhưng nâng sàn lên `K_min = 6` (`C9`), khoảng cách `-3,76%` biến mất hoàn toàn (`+1,12%`, $p = 0,15422$).

### Câu 2: *"Tên đề tài là Dual-Memory nhưng `semantic_gists_retrieved = 0` trên benchmark?"*
- **Trả lời:** Em tách bạch rõ hai phần: về mặt cài đặt kiến trúc, kho Semantic (`43` gists) và luồng tóm tắt/suy giảm đều đã chạy và kiểm chứng qua `39/39` unit tests cùng phép thử thăm dò câu hỏi vĩ mô V2. Tuy nhiên trên benchmark chính (`Dev`, `Cut 1`, `Cut 2`), kiểm toán mã nguồn cho thấy `evaluate()` không gán trạng thái `BOTH`, còn bộ câu hỏi LoCoMo và LongMemEval Factual toàn bộ là hỏi chi tiết sự kiện nên nhánh từ khóa vĩ mô `C6` kích hoạt `0%`. Do đó em công bố minh bạch trong báo cáo rằng kết quả thực nghiệm benchmark phản ánh trực tiếp hiệu quả của Gating trên Episodic Store.

### Câu 3: *"Tiền tiết kiệm token của `C5` đến từ Gating `SKIP` hay từ `Adaptive-k`?"*
- **Trả lời:** Em đã viết script kiểm toán bóc tách thẳng con số này: so với `C2`, trên **Lát cắt 1**, trong `180,89` prompt tokens tiết kiệm được mỗi lượt (`37,97%`), chỉ có **`31,20%`** (`56,43` tok từ `220` câu `SKIP`) đến từ hành động `SKIP` của Gating, còn **`68,80%`** (`124,46` tok từ `1.562` câu `RETRIEVE`) đến từ bước cắt hậu truy xuất xuống 3 đoạn. Trên **Lát cắt 2 OOD**, tỷ lệ tương ứng là **`43,78%`** (`SKIP` `97` câu) so với **`56,22%`** (cắt hậu truy xuất `303` câu). Đây cũng là lý do em ghi nhận rõ thiếu một baseline `C4 + Adaptive-k (K_min=3)` trong phần Limitations.

### Câu 4: *"Trọng tài Tầng 2 `TA-ARE` nói `YES` tới `94,3%–97,7%`, sao không hạ thẳng ngưỡng `C4` xuống `0,44` cho đỡ tốn `345–473` tokens/lượt?"*
- **Trả lời:** Đây là nhận xét rất trúng thực tế mà em đã chủ động đưa vào Mục 4.3 ạ. Trên Cut 1 (`210` câu Tầng 2), `TA-ARE` cho `RETRIEVE` `198` câu (`94,29%`) và chỉ `SKIP` đúng `4/12` (`33,33%`, bỏ sót `8` câu sai), tiêu tốn trung bình `345,20` tokens/lượt (Cut 2 là `472,58` tok/lượt và `97,67%` `YES`). Vì vậy, trên các benchmark nặng truy xuất sự thật như LoCoMo/LongMemEval, việc hạ ngưỡng tĩnh của `C4` xuống `0,44` (`0` gating token) thực sự cạnh tranh hơn về chi phí; Tầng 2 chỉ xứng đáng chi phí khi triển khai trong hội thoại đời thực có nhiều câu xã giao rơi vào vùng mơ hồ.

### Câu 5: *"Tại sao để lỗi Double-Truncation trong code lõi mà không sửa rồi chạy lại `C5/C6`?"*
- **Trả lời:** Em phát hiện lỗi `truncate_adaptive_k` bị gọi 2 lần sau khi bảng `C1–C6` đã nghiệm thu xong. Mô phỏng kiểm toán cho thấy lỗi này hạ **`130/1.562 (8,32%)`** lượt Cut 1 và **`10/162 (6,17%)`** lượt Dev từ `4` xuống `3`, làm `C5/C6` thành Fixed Top-3. Để giữ tính toàn vẹn và khả năng tái lập nguyên trạng cho bảng số liệu `C1–C6` đã khóa theo quy tắc nghiên cứu, em giữ nguyên code lõi và cô lập sửa *single-pass* sạch ở toàn bộ chuỗi `B1`, `B1.5`, `B2` và `C9`.

### Câu 6: *"Vì sao `B2` (*Cumulative Threshold* của TIGRAG) không thắng được `K_min` floor?"*
- **Trả lời:** Do khác biệt phân phối điểm số giữa hai bài toán. Trong TIGRAG gốc, điểm `BM25 × PPR` có đuôi giảm nhanh và `th_ρ` chỉ dùng để lọc pool trước khi rerank. Còn trên kho vector của đề tài (`all-MiniLM-L6-v2`), điểm cosine trong top-20 rất phẳng (thấp nhất vẫn khoảng `0,2445`), nên tổng khối lượng tích lũy tăng gần như tuyến tính theo hạng: tại `th_ρ = 0,80` và `0,90`, độ lệch chuẩn số đoạn giữ lại bằng đúng `0,000` (cố định `k=16` và `k=18` cho `162/162` câu). Kết quả âm này chứng minh `Cumulative Threshold` thoái hóa về *Fixed Top-K* trên điểm cosine phẳng.

### Câu 7: *"`C9` đóng được gap Accuracy nhưng đắt hơn `C2` `+14,8%` tổng token thì có ý nghĩa gì?"*
- **Trả lời:** Về mặt vận hành tiết kiệm, `C9` không thay thế được `C5` hay `C2` (`Acc/100P` tụt từ `12,38` xuống `8,19`, thấp hơn `C2` `8,47`). Ý nghĩa khoa học của `C9` nằm ở câu trả lời dứt khoát cho GVHD: một là xác nhận khoảng cách `-3,76%` trước đó không phải do cơ chế gating sai mà do giữ quá ít chunks; hai là chứng minh rằng nếu chỉ chỉnh `N` và `K_min` trên cùng Bi-encoder `all-MiniLM-L6-v2` thì không thể vừa nâng Accuracy lên đỉnh vừa giữ được lợi thế tiết kiệm token, đồng thời `81,6%` mức tăng vẫn chỉ đến từ `Cat 4` dễ còn `Cat 5` giảm `-2,93%`.

### Câu 8: *"Tại sao dùng `gemma2:9b` cục bộ và Proxy Judge? Giải thích kết quả z-test gộp Cut 2 ($p = 0,0013$) và `C4` 100% Proxy?"*
- **Trả lời:** Dùng `gemma2:9b` (`T=0,0`) là quyết định bắt buộc do giới hạn chi phí/hạn ngạch API, và dùng đồng nhất trên tất cả cấu hình nên so sánh giữa `C1–C6, C9` vẫn công bằng. Với Proxy Judge (cùng model `gemini-3.5-flash-lite`), em đã chạy kiểm định z-test nội bộ từng cấu hình có cả hai nguồn (`C3/C5/C6/C9` Cut 1 và từng cấu hình `C1–C6` Cut 2) thì tất cả đều không có khác biệt ý nghĩa ($p \ge 0,0730$). Riêng khi gộp không phân tầng toàn bộ `2.400` lượt Cut 2 cho $p = 0,0013$ là do **Nghịch lý Simpson**: `C1` (chỉ đúng ~`4,3%`) nhận `300` Direct / `100` Proxy, còn `C3/C4` (đúng `31–36%`) nhận tới `376–385` Proxy. Riêng `C4` Cut 1 dùng `100%` Proxy nên em ghi thẳng vào Limitations là không có mẫu Direct đối chứng nội bộ, tuyệt đối không suy diễn.

### Câu 9: *"Vì sao Generator đã ép 100% tiếng Anh mà Prompt `TA-ARE` Tầng 2 vẫn còn tiếng Việt?"*
- **Trả lời:** Đây là sót lịch sử từ giai đoạn thiết kế V3 ban đầu khi viết prompt tiếng Việt cho bộ khung dự án; khi phát hiện *Language Priming Confounder* ở Giai đoạn B, em ưu tiên chuẩn hóa 100% tiếng Anh cho Generator trước (giảm tỷ lệ lẫn tiếng Việt từ `60–75%` về `0,0%`). Khi kiểm toán toàn bộ prompt ở bản thảo cuối, em ghi nhận thẳng prompt `TA-ARE` dùng chỉ dẫn tiếng Việt cho câu hỏi tiếng Anh là một *residual cross-lingual confounder* có thể góp phần vào thiên lệch `YES` và `8` ca `FN`, và đưa việc dịch chuẩn 100% tiếng Anh cho Tầng 2 vào danh sách việc cần làm ngay ở KLTN.

### Câu 10: *"Từ kết quả TLCN này, lên KLTN em sẽ sửa cụ thể những gì?"*
- **Trả lời:** Dựa đúng trên 4 nút thắt đã đo được, sang KLTN em tập trung 4 nâng cấp cụ thể: (1) Sửa nút thắt Bi-encoder bằng **Hybrid Retrieval (BM25 + Dense) + Cross-Encoder Reranker + Temporal Graph** để kéo nhóm `Cat 1` (hiện `< 18%`) và `Cat 2/knowledge-update`; (2) Mở luồng đọc phối hợp **`TargetMemoryStore.BOTH`** với phân bổ token động giữa chi tiết Episodic và tóm tắt Semantic; (3) Triển khai **Memory Consolidation** có xử lý xung đột cập nhật thông tin theo thời gian (*Belief Revision*); và (4) Chuẩn hóa **100% tiếng Anh cho prompt Tầng 2**, bổ sung cấu hình **`C4 + Adaptive-k (K_min=3)`** và dùng bộ giám khảo mở đồng nhất thay thế hoàn toàn Proxy.
