# BÁO CÁO KIỂM TOÁN TỔNG THỂ BẢN THẢO LÀM VIỆC V2 (`draft_v2/00..06` — BẢN AUDIT V2)

**Ngày kiểm toán (V2):** 10/12/2026  
**Phương thức kiểm toán:** Đọc trực tiếp mã nguồn lõi (`dual_memory_agent.py`, `retrieval_gating.py`, `qa_evaluator.py`, `semantic_memory.py`), kịch bản chạy (`scratch/run_stage_c_*.py`, `scratch/run_c9_cut1_official.py`) và tệp log gốc (`data/*.jsonl`), chạy script kiểm toán ngoại tuyến **`0` LLM API call** (`scratch/audit_draft_v2_forensics.py`) và rà soát tự động toàn bộ `draft_v2/00..06`.  
**Bảo toàn dữ liệu gốc:** Thư mục `draft/` cũ (V1), mã nguồn lõi và toàn bộ tệp `.jsonl`/`.json` gốc được giữ nguyên 100%, không chỉnh sửa.

---

## 1. Tóm tắt 6 kết quả kiểm toán ngoại tuyến từ `scratch/audit_draft_v2_forensics.py`

Chạy lệnh: `python scratch/audit_draft_v2_forensics.py` (0 API call, chỉ đọc mã nguồn và JSONL):

| # | Hạng mục kiểm toán | Kết quả thực đo trực tiếp từ mã nguồn & JSONL | Tác động tới `draft_v2/` |
| :---: | :--- | :--- | :--- |
| **1** | **Cơ chế thật của `C3` & `num_ctx`** | `dual_memory_agent.py` L547, L761–774 cắt ngưỡng **tương đối** `cutoff = c3_alpha * s_1`: **Cut 1** dùng `c3_alpha = 0,85` (mô phỏng offline trên `1.782` câu cho `avg_k = 3,6197`; `run1` không lưu `episodes_retrieved`, giữ `3,89` theo `FINAL_RESULTS_SUMMARY.md`), **Cut 2** dùng `c3_alpha = 0,80` (`avg_k = 3,48`). Giá trị `num_ctx` thực đo: `C1 = 6144`, `C2–C6 = 2048`, `B1/B1.5/B2/C9 = 4096`. | Sửa đồng bộ `00`, `04`, `05`, `06`; xóa hoàn toàn cụm `"Score Cutoff 0,45"` và nhận định chung `"num_ctx = 4096"`. |
| **2** | **Đếm `judge_source` & Two-proportion z-test offline** | **Cut 1 Run 1:** `C1, C2` `100%` Google Direct (`3.564 G`); `C3`: `225 G` (`33,33%`) vs `1.557 P` (`39,56%`), $z = -1,7928, p = 0,0730$. **Cut 1 Run 2:** `C4`: `1.782 P` (`100%` proxy — không có mẫu G nội bộ); `C5`: `1.324 G` (`36,03%`) vs `458 P` (`38,21%`), $z = -0,8358, p = 0,4033$; `C6`: `1.334 G` (`36,21%`) vs `448 P` (`38,17%`), $z = -0,7457, p = 0,4558$. **Cut 2 (`2.400`):** **`1.173 G` (`48,88%`) vs `1.227 P` (`51,13%`)**; từng cấu hình `C1–C6` đều $p \ge 0,2229$; gộp toàn Cut 2 cho $z = -3,2268, p = 0,0013$ (Nghịch lý Simpson do `C1` Acc ~4% nhận `300 G/100 P`, còn `C3/C4` Acc 31–36% nhận `376–385 P`). **Cut 1 `C9`:** live `348 G` (`40,80%`) vs `116 P` (`43,97%`), $z = -0,5982, p = 0,5497$; gộp live+cache `1.063 G` vs `719 P`, $z = -0,6693, p = 0,5033$. | Sửa lỗi `1.158/1.242` ở `00`; cập nhật `Bảng 3.3` (`04`) và `Limitations` (`06`). |
| **3** | **Bóc tách Confounder `Gating SKIP` vs `Adaptive-k`** | `C5` truy xuất trên tỷ lệ câu **cao hơn** `C4` (`87,65%` vs `77,72%` Cut 1; `75,75%` vs `65,25%` Cut 2). So `C5` vs `C2`: tiết kiệm của `C5` trên Cut 1 (`2,3704` chunks / `180,89` prompt tok) gồm **`26,04%` chunks / `31,20%` prompt tok (`56,43` tok) từ `SKIP`** và **`73,96%` chunks / `68,80%` prompt tok (`124,46` tok) từ cắt đuôi `Adaptive-k (k=3)`**; trên Cut 2 (`2,7275` chunks / `585,54` prompt tok) gồm **`44,45%` / `43,78%` từ `SKIP`** và **`55,55%` / `56,22%` từ cắt đuôi**. | Bổ sung vào `04` (3.2), `05` (4.1.1) và `06` (RQ1, Limitations). |
| **4** | **Kiểm định đủ vùng Tầng 2 (`N = 210` & `N = 198`)** | Trên `C5-v2` (`K_min=3`): đủ **`N = 210`** đạt **`35,24%` (`74/210`)** vs `C4 21,43%` (`45/210`, $\Delta = +13,81\%, b=36, c=7$, **Exact $p = 0,00001$**); nhánh **`N = 198` `RETRIEVE`** đạt **`35,35%` (`70/198`)** vs `C4 20,71%` (`41/198`, $p = 0,00001$); nhánh **`N = 12` `SKIP`** đều đạt `4/12` (`b=0, c=0`, không có *selection bias* với `C4`, nhưng thua `C2 8/12`). Cut 2 `N = 43` đạt `30,23%` vs `C4 0,00%` ($p = 0,00024$). *(Số `28,79% [57/198], p = 0,02263` ở Dòng 28 là của bản cũ `C5-v1` [`K_min=1`].)* | Viết lại `05` (4.3), cập nhật `00`, `01`, `06` (RQ2, Phụ lục B). |
| **5** | **Tác động thật của *Double-Truncation* trên `C5/C6`** | Với `N=5, K_min=3`, Pass 2 trong `dual_memory_agent.py` L816 hạ **`130/1.562 (8,32%)`** lượt `RETRIEVE` Cut 1 (`avg_k: 3,0832 → 3,0000`) và **`10/162 (6,17%)`** lượt Dev (`avg_k: 3,0617 → 3,0000`) từ `4 → 3`, **làm `C5/C6` thoái hóa hoàn toàn thành Fixed Top-3** (`1.562/1.562` Cut 1 & `303/303` Cut 2). | Cập nhật `03` (2.3.4), `04` (3.5), `05` (4.5), `06` (Limitations). |
| **6** | **Độ dài thực đo Prompt `TA-ARE` Tầng 2** | **Cut 1 (`210` lượt = `11,78%`):** **`345,20` tokens/lượt** (`min=336, max=371`; bình quân `40,68` tok/câu); tỷ lệ `YES = 198/210 (94,29%)`, `NO = 12/210 (5,71%)`. **Cut 2 (`43` lượt = `10,75%`):** **`472,58` (`C5`) / `472,72` (`C6`) tokens/lượt** (`min=463, max=483`; bình quân `50,80–50,82` tok/câu); `YES = 42/43 (97,67%)`, `NO = 1/43 (2,33%)`. | Xóa lỗi bịa `≤ 180 tokens` ở `05` (4.6.1), cập nhật `03`, `06`. |

---

## 2. Nhật ký khắc phục 10 lỗi Pha 2 và 4 lỗ hổng phản biện Pha 3

### A. 10 lỗi sai sự thật & vênh số liệu (Pha 2)
1. **Lỗi bịa tên cấu hình (`06` Mục 1 – RQ1):** Đã xóa `"C3 (Random Gating) và C4 (Semantic-Only)"`, thay bằng `C2 (Always-Retrieve Top-5)`, `C3 (Always-Retrieve + Relative Score Cutoff α=0,85)` và `C4 (Single-Threshold Gating θ=0,48)`.
2. **Lỗi bịa số liệu Tầng 2 (`06` Mục 1 – RQ1 & RQ3):** Đã sửa `N = 198 (186 RETRIEVE + 12 SKIP)` thành đúng **`210` câu (`11,78%`)**, gồm **`198` `RETRIEVE` (`94,29%`)** và **`12` `SKIP` (`5,71%`)**.
3. **Lệch `RQ1–RQ4` giữa `01` và `06`:** Đã viết lại toàn bộ Mục 1 trong `06` khớp đúng nội dung và thứ tự 4 câu hỏi `RQ1–RQ4` ở `01`.
4. **Con số ước lượng sai `≤ 180 tokens` (`05` Mục 4.6.1):** Đã xóa và thay bằng con số thực đo **`345,20` tokens/lượt** (Cut 1) và **`472,58–472,72` tokens/lượt** (Cut 2) dưới chiến lược *No-Document Probe*.
5. **Vênh `num_ctx` (`04`, `06`, `99`):** Đã đồng bộ chính xác `num_ctx = 6144` (`C1`), `2048` (`C2–C6`), `4096` (`B1/B1.5/B2/C9`) trong `06` (Limitations, Phụ lục A.3, Phụ lục B Dòng 24) khớp với `04`.
6. **Vênh mô tả `C3` (`00`, `04`, `05`, `06`):** Thống nhất `C3` là cắt ngưỡng **tương đối** $s_i \ge \alpha \cdot s_1$ với `c3_alpha = 0,85` (Cut 1) và `0,80` (Cut 2), ghi chú rõ sai khác nhãn cũ `"0,45"` và việc `run1` không lưu `episodes_retrieved`.
7. **Mâu thuẫn đếm Proxy Judge & z-test (`00`, `04` Bảng 3.3, `06`):** Sửa Cut 2 thành **`1.173 G / 1.227 P`**, cập nhật kết quả Two-proportion z-test offline cho từng cấu hình (`C3/C5/C6/C9` và từng cấu hình Cut 2 đều $p \ge 0,0730$) và công bố thẳng z-test gộp toàn Cut 2 ($z = -3,2268, p = 0,0013$, Nghịch lý Simpson) cùng việc `C4` Cut 1 `100%` Proxy.
8. **Cột `Chunks TB` của `C1` (`05` Bảng 4.1 & 4.4):** Đổi sang `—` (*N/A*) ở cả hai bảng, chuyển thông tin `493,38` lượt lịch sử nền xuống dòng ghi chú dưới `Bảng 4.4`.
9. **Nhận định về `C9` (`06` Mục 1 – RQ4):** Sửa thành **thắng có ý nghĩa `C3` ($p = 0,00163$) và `C4` ($p < 0,001$), đóng kín khoảng cách với `C2` (`+1,12%`, $p = 0,15422$), nhưng làm tổng token (`547,1`) vượt `C2` (`476,4`) `+14,8%` và mất lợi thế tiết kiệm token của `C5/C6`**.
10. **Tham chiếu Phụ lục B (`06`) & Checklist (`99`):** Sửa Phụ lục B Dòng 4 $\rightarrow$ `[8], [14], [16], [17]`; Dòng 7 $\rightarrow$ `[5], [7]`; gộp gọn `Dòng 18` trùng nhãn thành 1 dòng; sửa Checklist #5 trong `99` từ `Phiên 18` $\rightarrow$ **`Phiên 22`** cho mốc chốt `K_min = 3`.

### B. 4 lỗ hổng phản biện Tầng 2 (Pha 3)
1. **Confounder `Gating SKIP` vs `Adaptive-k`:** Đã bổ sung phân tách định lượng chi tiết vào `04` (3.2), `05` (4.1.1) và `06` (RQ1, Limitations), thừa nhận thiếu ablation tách biến `C4 + Adaptive-k (K_min=3)`.
2. **Hiệu lực thật của `TA-ARE` trên đủ `N = 210` & `N = 198`:** Đã viết lại `05` (4.3) với cả `N = 210` (`35,24%` vs `21,43%`, $p = 0,00001$) lẫn `N = 198`, triệt tiêu *selection bias* ở `N = 12` `SKIP` (`4/12` vs `4/12`), và đối sánh thẳng thiên lệch `YES` (`94,29%` / `97,67%`) + chi phí `345,2–472,6` tok/lượt với phương án hạ ngưỡng tĩnh `C4` xuống `0,44`.
3. **Nhiễu lệch ngôn ngữ tồn dư tại `TA-ARE`:** Đã chỉ rõ prompt `build_ta_are_prompt()` vẫn dùng chỉ dẫn & 4-shot tiếng Việt trên câu hỏi tiếng Anh trong `04` (3.5), `05` (4.6.1) và `06` (Limitations, Hướng phát triển).
4. **Tính đa biến của `C9` & tác động thật *Double-Truncation*:** Đã nêu rõ 4 biến thay đổi đồng thời của `C9` và tỷ lệ `8,32%` Cut 1 / `6,17%` Dev bị hạ `4 → 3` làm `C5/C6` thoái hóa thành Fixed Top-3 (`03` 2.3.4, `04` 3.2 & 3.5, `05` 4.5, `06` Limitations).

---

## 3. Kết quả kiểm toán tự động bằng Python trên `draft_v2/00..06` (Sau chỉnh sửa cuối)

Chạy kiểm tra tự động qua Python trên toàn bộ 7 tệp `00_SUON...md` và `01..06`:

```text
AUDIT_1_FIRST_SEEN_1_27: True [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27]
AUDIT_2_TLTK_1_27: True forbidden: []
AUDIT_3_BANNED_STRINGS: {'Random Gating': [], 'Semantic-Only': [], '180 tokens': [], '186 (non-DOI)': [], 'Score Cutoff 0,45': [], '1.158': [], '1.242': [], 'C1 table chunk 0,00/493,38': []}
AUDIT_4_PATHS: checked=33, missing=[]
AUDIT_TOC_TABLES_EXACT: total=18, diffs=0
AUDIT_6_ADMIN_NO_KLTN: True
AUDIT_7_REVIEW_BOXES: {'01': True, '02': True, '03': True, '04': True, '05': True, '06': True}
AUDIT_8_APPENDIX_B: rows_1_43=True (n=43), row4_ok=True, row7_ok=True
AUDIT_9_KEY_FORENSIC_FACTS: {'num_ctx_6144_2048_4096_in_06': True, 'proxy_cut2_1173_1227_in_04': True, 'tier2_210_in_05': True, 'double_trunc_8_32_in_03_05_06': True, 'ta_are_345_472_in_03_05_06': True}
```

- **Ánh xạ xuất hiện đầu tiên `[1]–[27]`:** `[1]–[4]` tại `01`, `[5]–[22]` tại `02`, `[23]` tại `03`, `[24]–[27]` tại `04`; `05` và `06` chỉ tái sử dụng trong `[1]–[27]`; `0` nguồn cấm (`BalanceRAG`, `Haystack`, `TopPSampler`, `Jev-Mem`) trong TLTK.

---

## 4. Đối chiếu nhất quán số liệu liên chương (`00`, `01`, `03`, `04`, `05`, `06`) — Sai số `0,00%`

| Thực thể / Chỉ số đo | Giá trị chuẩn từ mã nguồn & JSONL | Xuất hiện nhất quán tại |
|---|---|---|
| **Tập Dev / Cut 1 / Cut 2 / Semantic** | Dev `182` (`788` traces); Cut 1 `1.782` (`5.094` LoCoMo + `49.386` LongMemEval); Cut 2 `400` (`197.352` traces); Semantic `43` gists (`semantic_gists_retrieved = 0`) | `00`, `01`, `04`, `05`, `06` |
| **Lát cắt 1 `C1–C6` (Bootstrap Mean ± Std)** | `C1: 30,51% ± 0,96%`; `C2: 40,43% ± 1,66%`; `C3: 38,79% ± 1,40%`; `C4: 38,36% ± 1,27%`; `C5: 36,64% ± 1,61%`; `C6: 36,71% ± 1,58%` | `00`, `05` |
| **Lát cắt 1 `C5` vs Baseline (McNemar)** | `C5 vs C1: +6,06%` ($p < 0,001$); `C5 vs C4: -1,74%` ($p = 0,02798$); `C5 vs C3: -2,19%` ($p = 0,00374$); `C5 vs C2: -3,76%` ($p < 0,001$); `C6 vs C5: +0,11%` ($p = 0,83181$) | `00`, `05`, `06` |
| **Lát cắt 2 OOD (`C1–C6`)** | `C1: 4,26%`; `C2: 42,94%`; `C3 (α=0,80): 35,47%`; `C4: 31,23%`; `C5: 28,99%`; `C6: 29,23%`; `C5` vs `C4` ($p = 0,32843$, `-24,5%` prompt / `-18,4%` tổng tokens) | `00`, `05`, `06` |
| **Lát cắt 1 `C9` ($K_{\min}=6, N=20$, 1 lần)** | Bootstrap `41,43% ± 1,48%` (`41,47%` Direct); Prompt `506,5`, Total `547,1` (`+14,8%` tổng tok vs `C2`); `C9 vs C2: +1,12%` ($p = 0,15422$); `C9 vs C3: +2,69%` ($p = 0,00163$); `C9 vs C4: +3,14%` ($p = 0,000002$); chưa chạy Cut 2 | `00`, `05`, `06` |
| **Vùng Tầng 2 Cut 1 (`C5-v2`) & Cut 2** | Cut 1 `N=210`: `35,24%` vs `C4 21,43%` ($p=0,00001$); `N=198`: `35,35%` vs `20,71%` ($p=0,00001$); `12 SKIP`: `4/12` vs `C4 4/12`; Cut 2 `N=43`: `30,23%` vs `C4 0,00%` ($p=0,00024$) | `00`, `01`, `05`, `06` |
| **Confounder, Double-Truncation & `TA-ARE`** | Tiết kiệm prompt tok `C5 vs C2`: `68,80%` Cut 1 / `56,22%` Cut 2 từ `Adaptive-k (k=3)`; `8,32%` Cut 1 / `6,17%` Dev hạ `4→3`; `TA-ARE` `345,20` (Cut 1) / `472,58–472,72` (Cut 2) tok/lượt; `YES` `94,29%`/`97,67%` | `03`, `04`, `05`, `06` |
| **Proxy Judge & Human Verification** | Human Verify: `20/20 (100%)` Stage B, `19/20 (95,0%)` Stage C; Cut 2 `1.173 G / 1.227 P` (từng cấu hình $p \ge 0,2229$, gộp $p=0,0013$); `C3/C5/C6/C9` Cut 1 đều $p \ge 0,0730$; `C4` Cut 1 `100%` Proxy; Arbitrator `100%` Direct | `00`, `04`, `06` |

---

## 5. Kiểm tra 11 mục `Checklist trước khi nộp` (`QUY_TAC_NGHIEN_CUU_AGENT.md` — Mục 11)

| # | Tiêu chí bắt buộc | Trạng thái sau Audit V2 |
| :---: | :--- | :--- |
| 1 | Mọi trích dẫn đã kiểm chứng nguồn thật | **[x] Đạt:** `[1]–[27]` đã đọc toàn văn (hoặc xác minh DOI/arXiv) trong `BANG_TRUY_VET_CO_SO.md`; loại trừ hoàn toàn `BalanceRAG`, `Haystack TopPSampler`, `Jev-Mem`. |
| 2 | Mọi quyết định thiết kế có dòng tương ứng trong bảng truy vết | **[x] Đạt:** Đủ `Dòng 1–43` tại Phụ lục B (`06`, sửa chuẩn xác Dòng 4 và Dòng 7) và `Bảng 2.1` (`03`). |
| 3 | Không tuyên bố "chưa ai làm" thiếu phạm vi | **[x] Đạt:** Luôn kèm phạm vi nguồn khảo sát (`02`). |
| 4 | Mọi số liệu truy ngược được về log/script | **[x] Đạt:** Toàn bộ `33/33` đường dẫn `scratch/*.py` và `data/*` (kể cả `scratch/audit_draft_v2_forensics.py`) tồn tại thật trên ổ đĩa. |
| 5 | Tham số chọn trên dev, không phải test | **[x] Đạt:** `τ_low, τ_high, δ_margin`, `K_min=3` (**Phiên 22**) và `K_min*=6` (`B1.5`) đều chốt trên Dev `182` trước khi đóng băng chạy Test (`C1–C6`, `C9`). |
| 6 | Baseline công bằng, cùng điều kiện | **[x] Đạt:** Cùng `gemma2:9b`, `all-MiniLM-L6-v2`, `PROMPT_JUDGE_V1`, `seed=42`; ghi rõ `num_ctx` từng nhóm (`6144`/`2048`/`4096`) và sai khác `c3_alpha` (`0,85` vs `0,80`). |
| 7 | Có ablation Retrieval Gating và đo token/latency riêng | **[x] Đạt:** Tách riêng `Prompt Tokens`, `Gating Tokens`, `Total Tokens`, `Turn Latency`, kèm bóc tách rõ confounder `Gating SKIP` vs `Adaptive-k`. |
| 8 | Kết quả có chạy lặp và có độ biến thiên | **[x] Đạt:** Công bố Cluster Bootstrap `Mean ± Std [95% CI]` ($B=1.000$) và Paired Exact McNemar ($p$-value). |
| 9 | Có phân tích ca lỗi và mục Limitations | **[x] Đạt:** Mục `4.6` + Phần 3 Mục `2` (đủ 7 giới hạn trọng yếu, công bố thẳng kết quả âm `B2`, `C9` mất lợi thế token, thiên lệch `YES` của `TA-ARE` và z-test gộp Cut 2). |
| 10 | Không có nội dung ngoài phạm vi làm đóng góp chính | **[x] Đạt:** Tách rõ `semantic_gists_retrieved=0`, dừng `C7-Jev`, đẩy phần mở rộng sang KLTN. |
| 11 | Tuân thủ quy định sử dụng AI của trường/khoa | **[ ] Tác giả tự hoàn thiện trước khi nộp:** Xóa các khối `[PHIẾU TỰ PHẢN BIỆN]`, điền `[Họ và tên GVHD]`, tự viết lại Lời cảm ơn, xuất & chèn ảnh thật cho `Hình 2.1, 2.2, 4.1, 4.2`. |
