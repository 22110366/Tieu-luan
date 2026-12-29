# BÁO CÁO TỔNG HỢP SỐ LIỆU PHA 1 — XỬ LÝ 3 GÓP Ý KỸ THUẬT CỦA GVHD
**Ngày thực hiện:** 23/12/2026  
**Phạm vi:** Code lõi + Unit Tests (41/41 PASS) + Thực nghiệm kiểm chứng 1A, 1B, 1C (chưa chỉnh sửa `draft_v2/`).  
**Nguyên tắc bảo toàn:** 100% tệp log/archive bản Double-Truncation cũ (`data/stage_c_run2_results.jsonl`, `data/stage_c_cut2_results.jsonl`) được giữ nguyên vẹn không ghi đè.

---

## 0. TÓM TẮT SỬA MÃ NGUỒN LÕI & KIỂM THỬ ĐƠN VỊ (41/41 PASS)

1. **Khắc phục lỗi Double-Truncation ([dual_memory_agent.py](file:///c:/ncTLCN/dual_memory_agent.py#L815-L832)):**
   - Trước đây, `retrieval_gating.py:evaluate()` đã cắt `truncate_adaptive_k(min_k=3)` một lần (Pass 1), sau đó `dual_memory_agent.py` gọi lại `truncate_adaptive_k(min_k=3)` lần 2 (Pass 2), khiến 100% lượt có `k_star = 4` bị ép tụt về `k = 3`.
   - Đã sửa `dual_memory_agent.py` để dùng trực tiếp `gating_res.episodes` (Single-Pass, chỉ gọi `truncate_adaptive_k` đúng 1 lần), đồng thời bổ sung cơ chế tự phân giải `scope_filter` (`sample_id` vs `session_id`) để tương thích cả kho benchmark lẫn hội thoại đơn phiên.
2. **Hỗ trợ đồng bộ ngôn ngữ Prompt Tầng 2 ([retrieval_gating.py](file:///c:/ncTLCN/retrieval_gating.py#L96-L98), `build_ta_are_prompt(..., prompt_lang="vi"|"en")`):**
   - Bổ sung tham số `prompt_lang` (mặc định `"vi"` bảo toàn đối chứng, `"en"` đồng bộ tiếng Anh) cùng trường `ta_are_prompt_lang` trong `RetrievalGatingConfig` và `DualMemoryAgentConfig`.
3. **Kiểm thử tự động (`python -m unittest discover -s . -p "test_*.py" -v`):**
   - **41/41 tests PASSED (100%) trong 10.998s** (39 test cũ + 2 regression test mới: `test_adaptive_k_single_pass_no_double_truncation` tại [test_dual_memory_agent.py](file:///c:/ncTLCN/test_dual_memory_agent.py#L331) và `test_ta_are_prompt_english_structure` tại [test_retrieval_gating.py](file:///c:/ncTLCN/test_retrieval_gating.py#L254)).

---

## 1. NHIỆM VỤ 1A — CHẠY LẠI C5 & C6 (SINGLE-PASS, $K_{\min}=3, N=5$) TRÊN CUT 1 & CUT 2

- **Script tái lập:** [scratch/run_phase1a_single_pass_c5_c6.py](file:///c:/ncTLCN/scratch/run_phase1a_single_pass_c5_c6.py)
- **Tệp kết quả mới (không ghi đè bản cũ):**
  - Cut 1: [data/stage_c_cut1_c5_c6_single_pass_results.jsonl](file:///c:/ncTLCN/data/stage_c_cut1_c5_c6_single_pass_results.jsonl) & [data/stage_c_cut1_single_pass_summary.json](file:///c:/ncTLCN/data/stage_c_cut1_single_pass_summary.json)
  - Cut 2: [data/stage_c_cut2_c5_c6_single_pass_results.jsonl](file:///c:/ncTLCN/data/stage_c_cut2_c5_c6_single_pass_results.jsonl) & [data/stage_c_cut2_single_pass_summary.json](file:///c:/ncTLCN/data/stage_c_cut2_single_pass_summary.json)
- **Thiết lập cố định:** `gemma2:9b` (`num_ctx=2048, T=0.0`, khớp 100% với C2–C6 gốc), `gemini-3.5-flash-lite` Judge (`T=0.0`), `seed=42`, `B=1.000` Bootstrap resamples.
- **Thống kê sử dụng cache vs chạy mới:**
  - **Cut 1 (`N = 1.782`):** `1.652` lượt giữ nguyên từ cache (`220` SKIP + `1.432` lượt có `k_single_pass = 3` không đổi); **chính xác `130` lượt** (`117` LoCoMo + `13` LongMemEval = `8,32%` số lượt RETRIEVE) đổi từ `k = 3 → 4` được chạy lại `gemma2:9b` và Judge.
  - **Cut 2 (`N = 400`):** `357` lượt giữ nguyên từ cache (`97` SKIP + `260` lượt `k = 3`); **chính xác `43` lượt** (`14,19%` số lượt RETRIEVE) đổi từ `k = 3 → 4` được chạy lại `gemma2:9b` (`43` live gen, `26` Judge exact cache + `17` live Judge).
  - *Ghi chú toán học về `k = 5`:* Do công thức Steepest Drop Gap trên `N = 5` ứng viên chỉ có 4 khoảng cách `g[0..3]` nên `k* = argmax(g) + 1 ∈ {1, 2, 3, 4}`. Do đó với `K_min = 3, N = 5`, phân phối `k` thực tế hợp lệ của Single-Pass là `{3, 4}` (không xuất hiện `k = 5`).

### 1.1. Bảng so sánh Cut 1 (In-Domain, N = 1.782) — C5/C6 Cũ (Double-Truncation) vs Mới (Single-Pass)

| Cấu hình | Direct Acc | Cluster Bootstrap Mean ± Std [95% CI] | Token F1 | Chunks TB | Phân phối `k` (`0 / 3 / 4`) | Prompt Tok | Gating Tok | Total Tok | Acc/100P | Acc/100T | Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| C1 (Full-Context) | 30.53% | 30.51% ± 0.96% [28.75%, 32.47%] | 0.1258 | — | — | 3.836,2 | 0,0 | 3.836,2 | 0.80 | 0.80 | 4.932,3 |
| C2 (Always Top-5) | 40.35% | 40.34% ± 1.55% [37.73%, 43.56%] | 0.1652 | 5.000 | — | 476,4 | 0,0 | 476,4 | 8.47 | 8.47 | 2.892,4 |
| C3 (Relative Cutoff α=0,85) | 38.78% | 38.77% ± 1.40% [36.38%, 41.92%] | 0.1585 | 3.890 | — | 378,2 | 0,0 | 378,2 | 10.25 | 10.25 | 2.796,0 |
| C4 (Single Threshold 0,48) | 38.33% | 38.30% ± 1.24% [36.02%, 40.89%] | 0.1590 | 3.886 | `397 / 0 / 0 (k=5: 1385)` | 383,8 | 0,0 | 383,8 | 9.99 | 9.99 | 2.843,2 |
| C5 Cũ (Double-Trunc) | 36.59% | 36.54% ± 1.53% [33.73%, 39.61%] | 0.1552 | 2.630 | `220 / 1562 / 0` | 295,5 | 40,7 | 336,2 | 12.38 | 10.88 | 2.724,0 |
| **C5 Mới (Single-Pass)** | **36.98%** | **36.94% ± 1.63% [33.94%, 40.24%]** | **0.1571** | **2.703** | **`220 / 1432 / 130`** | **301,8** | **40,7** | **342,4** | **12.25** | **10.80** | **2.772,7** |
| C6 Cũ (Double-Trunc) | 36.70% | 36.66% ± 1.49% [33.92%, 39.66%] | 0.1543 | 2.630 | `220 / 1562 / 0` | 295,5 | 40,7 | 336,2 | 12.42 | 10.92 | 2.722,8 |
| **C6 Mới (Single-Pass)** | **37.04%** | **37.00% ± 1.60% [34.13%, 40.22%]** | **0.1559** | **2.703** | **`220 / 1432 / 130`** | **301,8** | **40,7** | **342,4** | **12.27** | **10.82** | **2.771,4** |
| C9 (Single-Pass, K_min=6, N=20) | 41.47% | 41.43% ± 1.48% [38.68%, 44.40%] | 0.1738 | 5.441 | `0:220, 6..19:1562` | 506,5 | 40,7 | 547,1 | 8.19 | 7.58 | 2.910,0 |

**Kiểm định Paired Exact McNemar — Cut 1 ($N = 1.782$):**
- `C5 Single-Pass` vs `C5 Cũ`: `+0.39%` (`+7` câu ròng, `b=9, c=2`), **`p = 0.06543`** (xu hướng cải thiện nhẹ, chưa đạt $\alpha=0.05$).
- `C6 Single-Pass` vs `C6 Cũ`: `+0.34%` (`+6` câu ròng, `b=8, c=2`), **`p = 0.10938`** (NS).
- **`C5 Single-Pass` vs `C4`:** `-1.35%` (`b=77, c=101`), **`p = 0.08443 ≥ 0.05` (TƯƠNG ĐƯƠNG THỐNG KÊ — thay đổi đáng chú ý so với bản cũ từng thua có ý nghĩa $p = 0.02798$!)**; `C6 Single-Pass` vs `C4`: `-1.29%` (`b=80, c=103`), **`p = 0.10363`** (NS).
- `C5 Single-Pass` vs `C1`: `+6.45%` (`b=276, c=161`), **`p < 0.00001`** (thắng áp đảo).
- `C5 Single-Pass` vs `C2`: `-3.37%` (`b=57, c=117`), **`p = 0.00001`** (thua Acc, tiết kiệm 36.6% prompt tok / 28.1% total tok).
- `C5 Single-Pass` vs `C3`: `-1.80%` (`b=72, c=104`), **`p = 0.01920`** (thua Acc, tiết kiệm 20.2% prompt tok).
- `C5 Single-Pass` vs `C9`: `-4.49%` (`b=56, c=136`), **`p < 0.00001`**.
- `C5 Single-Pass` vs `C6 Single-Pass`: `-0.06%` (`b=10, c=11`), **`p = 1.00000`**.

### 1.2. Bảng so sánh Cut 2 OOD (LongMemEval Factual, N = 400) — C5/C6 Cũ vs Mới (Single-Pass)

| Cấu hình | Direct Acc | Bootstrap Mean ± Std [95% CI] | Token F1 | Chunks TB | Phân phối `k` (`0 / 3 / 4`) | Prompt Tok | Gating Tok | Total Tok | Acc/100P | Acc/100T | Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| C1 (Full-Context) | 4.25% | 4.26% ± 1.02% [2.50%, 6.50%] | 0.0372 | — | — | 3.266,3 | 0,0 | 3.266,3 | 0.13 | 0.13 | 5.455,3 |
| C2 (Always Top-5) | 43.00% | 42.94% ± 2.56% [38.00%, 48.01%] | 0.1747 | 5.000 | — | 1.218,3 | 0,0 | 1.218,3 | 3.53 | 3.53 | 3.868,1 |
| C3 (Relative Cutoff α=0,80) | 35.50% | 35.47% ± 2.41% [31.00%, 40.25%] | 0.1671 | 3.480 | — | 892,0 | 0,0 | 892,0 | 3.98 | 3.98 | 3.486,1 |
| C4 (Single Threshold 0,48) | 31.25% | 31.23% ± 2.37% [26.75%, 36.00%] | 0.1478 | 3.263 | `139 / 0 / 0 (k=5: 261)` | 837,9 | 0,0 | 837,9 | 3.73 | 3.73 | 3.432,6 |
| C5 Cũ (Double-Trunc) | 29.00% | 28.99% ± 2.25% [24.75%, 33.25%] | 0.1515 | 2.272 | `97 / 303 / 0` | 632,8 | 50,8 | 683,6 | 4.58 | 4.24 | 3.449,5 |
| **C5 Mới (Single-Pass)** | **29.75%** | **29.70% ± 2.25% [25.50%, 34.00%]** | **0.1538** | **2.380** | **`97 / 260 / 43`** | **666,2** | **50,8** | **717,0** | **4.47** | **4.15** | **3.446,1** |
| C6 Cũ (Double-Trunc) | 29.25% | 29.23% ± 2.26% [24.75%, 33.51%] | 0.1492 | 2.272 | `97 / 303 / 0` | 632,8 | 50,8 | 683,6 | 4.62 | 4.28 | 3.507,7 |
| **C6 Mới (Single-Pass)** | **29.75%** | **29.70% ± 2.25% [25.50%, 34.00%]** | **0.1511** | **2.380** | **`97 / 260 / 43`** | **666,2** | **50,8** | **717,0** | **4.47** | **4.15** | **3.499,1** |

**Kiểm định Paired Exact McNemar — Cut 2 ($N = 400$):**
- `C5 Single-Pass` vs `C5 Cũ`: `+0.75%` (`+3` câu ròng, `b=7, c=4`), **`p = 0.54883`** (NS).
- `C6 Single-Pass` vs `C6 Cũ`: `+0.50%` (`+2` câu ròng, `b=6, c=4`), **`p = 0.75391`** (NS).
- `C5 Single-Pass` vs `C4`: `-1.50%` (`b=27, c=33`), **`p = 0.51896`** (tương đương thống kê, tiết kiệm 20.5% prompt tokens / 14.4% total tokens).
- `C5 Single-Pass` vs `C1`: `+25.50%` (`b=109, c=7`), **`p < 0.00001`**.
- `C5 Single-Pass` vs `C2`: `-13.25%` (`b=13, c=66`), **`p < 0.00001`** (tiết kiệm 45.3% prompt tok).
- `C5 Single-Pass` vs `C3`: `-5.75%` (`b=18, c=41`), **`p = 0.00379`** (tiết kiệm 25.3% prompt tok).

---

## 2. NHIỆM VỤ 1B — CONTROLLED EMPIRICAL PROBE CHO CHƯƠNG 4 (MỤC 4.6.2)

- **Script tái lập:** [scratch/run_phase1b_controlled_probe.py](file:///c:/ncTLCN/scratch/run_phase1b_controlled_probe.py)
- **Tệp dữ liệu & bảng:** [data/phase1b_controlled_probe_results.json](file:///c:/ncTLCN/data/phase1b_controlled_probe_results.json), [scratch/phase1b_controlled_probe_table.md](file:///c:/ncTLCN/scratch/phase1b_controlled_probe_table.md)
- **Thiết kế phép thử:** Chạy đối chứng `C5 (V1 Strict SKIP)` vs `C6 (V2 Macro-Intent Routing)` trong chế độ chỉ đọc (`eval_mode=True`) trên phiên `conv-47` (có đủ cả Episodic traces trong `benchmark_stage_c_store` và Semantic gists trong `benchmark_semantic_store`, `top_k_semantic=2`, `gemma2:9b` `num_ctx=2048, T=0.0`) với **8 câu hỏi chia 3 nhóm**: 4 câu Macro-Intent song ngữ ($s_1 \le 0.44$), 2 câu Non-Macro điểm thấp (kiểm soát False Positive), và 2 câu Micro Episodic điểm cao từ `conv-47`.
- **Kết quả:** **8/8 PASS (100%)**:

| Mã | Nhóm | Câu hỏi thử nghiệm | $s_1$ | Tầng / Miền | C5 (Strict SKIP) | C6 (Macro Routing) | Prompt Tok (C5 vs C6) | Kết quả phản hồi thực tế |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| P01 | Macro-Intent (Low $s_1$) | *Hãy tóm tắt những gì chúng ta đã thảo luận trong tuần qua* | 0.1796 | T1 / `LOW_CONFIDENCE` | `SKIP / NONE` (0) | `RETRIEVE / SEMANTIC` (2 gists) | 95 vs 340 | C5 báo không có ngữ cảnh; C6 tóm tắt trúng các chủ đề John & James |
| P02 | Macro-Intent (Low $s_1$) | *Cho tôi một bản tóm tắt tổng quan về tất cả các phiên thảo luận* | 0.1323 | T1 / `LOW_CONFIDENCE` | `SKIP / NONE` (0) | `RETRIEVE / SEMANTIC` (2 gists) | 97 vs 343 | C5 báo thiếu ngữ cảnh; C6 liệt kê các mốc John & James từ 2 gists |
| P03 | Macro-Intent (Low $s_1$) | *Please summarize the overall high-level trends across everything.* | 0.3037 | T1 / `LOW_CONFIDENCE` | `SKIP / NONE` (0) | `RETRIEVE / SEMANTIC` (2 gists) | 92 vs 338 | C5 yêu cầu cung cấp ngữ cảnh; C6 tổng hợp xu hướng chính về John & James |
| P04 | Macro-Intent (Low $s_1$) | *What is a general recap of all previous months?* | 0.3212 | T1 / `LOW_CONFIDENCE` | `SKIP / NONE` (0) | `RETRIEVE / SEMANTIC` (2 gists) | 91 vs 336 | C6 định tuyến đúng `SEMANTIC` (2 gists); mô hình từ chối vì 2 gists không phủ hết nhiều tháng |
| P05 | Control: Non-Macro (Low $s_1$) | *How does quicksort partition an array in computer science?* | 0.2119 | T1 / `LOW_CONFIDENCE` | `SKIP / NONE` (0) | `SKIP / NONE` (0) | 92 vs 92 | Cả hai `SKIP` & trả lời đúng từ tri thức tham số (0 kích hoạt thừa) |
| P06 | Control: Non-Macro (Low $s_1$) | *Xin chào, công thức tính diện tích hình tròn là gì?* | 0.2038 | T1 / `LOW_CONFIDENCE` | `SKIP / NONE` (0) | `SKIP / NONE` (0) | 94 vs 94 | Cả hai `SKIP` sạch (0 kích hoạt thừa) |
| P07 | Control: Micro (High $s_1$) | *What programming languages has James worked with?* | 0.5800 | T1 / `HIGH_CONFIDENCE` | `RETRIEVE / EPISODIC` (3 ep) | `RETRIEVE / EPISODIC` (3 ep) | 263 vs 263 | Cả hai định tuyến giống nhau 100% |
| P08 | Control: Micro (High $s_1$) | *How does James plan to make his dog-sitting app unique?* | 0.5279 | T1 / `HIGH_CONFIDENCE` | `RETRIEVE / EPISODIC` (3 ep) | `RETRIEVE / EPISODIC` (3 ep) | 284 vs 284 | Cả hai định tuyến giống nhau 100% |

---

## 3. NHIỆM VỤ 1C — MINI-ABLATION ĐỒNG BỘ NGÔN NGỮ PROMPT TẦNG 2 (`TA-ARE VI vs EN`)

- **Script tái lập:** [scratch/run_phase1c_ta_are_lang_ablation.py](file:///c:/ncTLCN/scratch/run_phase1c_ta_are_lang_ablation.py)
- **Tệp dữ liệu & tổng hợp:** [data/phase1c_ta_are_en_ablation_logs.jsonl](file:///c:/ncTLCN/data/phase1c_ta_are_en_ablation_logs.jsonl), [data/phase1c_ta_are_en_ablation_summary.json](file:///c:/ncTLCN/data/phase1c_ta_are_en_ablation_summary.json)
- **Phạm vi:** 100% các lượt đi vào Tầng 2 của C5 trên **Cut 1 (`N = 210`)** và **Cut 2 (`N = 43`)** = **253/253 lượt gọi 100% Google Direct (`gemini-3.5-flash-lite`, `T = 0.0`, 0 lỗi, 0 Proxy)**.

| Lát cắt | Phiên bản Prompt | YES (RETRIEVE) | SKIP (NO) | SKIP: TN / FN | Đồng thuận VI–EN | Đảo nhãn (`VI→EN`) | Gating Tok / lượt | Độ trễ TB (ms) | Tác động dự kiến lên Acc tổng |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Cut 1** (`N=210` T2 / 1.782) | `VI` (cũ) | 198 (94.29%) | 12 (5.71%) | 4 TN / 8 FN | — | — | 345.20 | — | Mốc gốc |
| **Cut 1** (`N=210` T2 / 1.782) | **`EN` (đã fix)** | **208 (99.05%)** | **2 (0.95%)** | **0 TN / 2 FN** | **200/210 (95.24%)** | `0` (`YES→NO`), `10` (`NO→YES`) | **341.22 (-1.15%)** | 2.236,5 | **+0.22% (+4 câu)** |
| **Cut 2** (`N=43` T2 / 400) | `VI` (cũ) | 42 (97.67%) | 1 (2.33%) | 0 TN / 1 FN | — | — | 472.58 | — | Mốc gốc |
| **Cut 2** (`N=43` T2 / 400) | **`EN` (đã fix)** | **42 (97.67%)** | **1 (2.33%)** | **0 TN / 1 FN** | **41/43 (95.35%)** | `1` (`YES→NO`), `1` (`NO→YES`) | **343.72 (-27.27%)** | 2.129,0 | **+0.25% (+1 câu)** |

**Kết luận trung thực cho 1C:**
1. Việc đồng bộ prompt Tầng 2 sang tiếng Anh (`prompt_lang="en"`) loại bỏ triệt để *residual cross-lingual confounder* và **giảm 75% số ca False Negative trên Cut 1** (`8 → 2` ca, cứu được 6/8 ca FN cũ mà không phát sinh thêm bất kỳ ca `YES → NO` sai nào trên Cut 1), đồng thời **giảm 27.27% phụ phí gating tokens/lượt trên Cut 2** (`472.58 → 343.72`) nhờ hiệu quả mã hóa BPE đồng ngôn ngữ.
2. Tuy nhiên, tỷ lệ `YES` trên Cut 1 tăng từ `94.29%` lên `99.05%` (và `97.67%` trên Cut 2), với tác động lên QA Accuracy toàn cục chỉ mang tính biên (`+0.22%` đến `+0.25%`). Điều này củng cố nhận định rằng trên các bộ benchmark hỏi đáp sự kiện thuần túy, Tầng 2 thiên về bảo toàn Recall (`YES`) hơn là cắt giảm chi phí qua `SKIP`.
