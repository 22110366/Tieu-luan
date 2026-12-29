# Kết quả Phép thử Đối chứng Có Kiểm Soát (Controlled Empirical Probe — Mục 4.6.2)

- **Kho dữ liệu:** `benchmark_stage_c_store` (`session_id = conv-47`) + `benchmark_semantic_store` (`43` gists thuộc `conv-47..50`), `eval_mode = True`.
- **Tham số đóng băng:** $\tau_{\text{low}} = 0.44$, $\tau_{\text{high}} = 0.48$, $\delta_{\text{margin}} = 0.02$, `top_k_episodic = 5`, `top_k_semantic = 2`, `K_min = 3`, `gemma2:9b` (`num_ctx = 2048, T = 0.0`).
- **Kết quả xác minh:** **8/8** truy vấn định tuyến khớp 100% kỳ vọng thiết kế.

| Mã | Nhóm | Câu hỏi thử nghiệm | $s_1$ | Tầng / Miền | C5 (Strict SKIP) | C6 (Macro Routing) | Prompt Tok (C5 vs C6) | Đánh giá phản hồi |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| P01 | Macro-Intent (Low s1) | Hãy tóm tắt những gì chúng ta đã thảo luận trong tuần qua | 0.1796 | T1 / `LOW_CONFIDENCE` | SKIP / `NONE` (0 ep) | RETRIEVE / `SEMANTIC` (2 gist) | 95 vs 340 | PASS: C5 bỏ sót (SKIP), C6 nạp 2 Semantic Gists và sinh tóm tắt. |
| P02 | Macro-Intent (Low s1) | Cho tôi một bản tóm tắt tổng quan về tất cả các phiên thảo luận | 0.1323 | T1 / `LOW_CONFIDENCE` | SKIP / `NONE` (0 ep) | RETRIEVE / `SEMANTIC` (2 gist) | 97 vs 343 | PASS: C5 bỏ sót (SKIP), C6 nạp 2 Semantic Gists và sinh tóm tắt. |
| P03 | Macro-Intent (Low s1) | Please summarize the overall high-level trends across everything. | 0.3037 | T1 / `LOW_CONFIDENCE` | SKIP / `NONE` (0 ep) | RETRIEVE / `SEMANTIC` (2 gist) | 92 vs 338 | PASS: C5 bỏ sót (SKIP), C6 nạp 2 Semantic Gists và sinh tóm tắt. |
| P04 | Macro-Intent (Low s1) | What is a general recap of all previous months? | 0.3212 | T1 / `LOW_CONFIDENCE` | SKIP / `NONE` (0 ep) | RETRIEVE / `SEMANTIC` (2 gist) | 91 vs 336 | PASS: C5 bỏ sót (SKIP), C6 nạp 2 Semantic Gists và sinh tóm tắt. |
| P05 | Control: Non-Macro (Low s1) | How does quicksort partition an array in computer science? | 0.2119 | T1 / `LOW_CONFIDENCE` | SKIP / `NONE` (0 ep) | SKIP / `NONE` (0 ep) | 92 vs 92 | PASS: Cả C5 & C6 cùng SKIP (0 kích hoạt thừa). |
| P06 | Control: Non-Macro (Low s1) | Xin chào, công thức tính diện tích hình tròn là gì? | 0.2038 | T1 / `LOW_CONFIDENCE` | SKIP / `NONE` (0 ep) | SKIP / `NONE` (0 ep) | 94 vs 94 | PASS: Cả C5 & C6 cùng SKIP (0 kích hoạt thừa). |
| P07 | Control: Micro Episodic (High s1) | What programming languages has James worked with? | 0.5800 | T1 / `HIGH_CONFIDENCE` | RETRIEVE / `EPISODIC` (3 ep) | RETRIEVE / `EPISODIC` (3 ep) | 263 vs 263 | PASS: Cả C5 & C6 cùng RETRIEVE EPISODIC. |
| P08 | Control: Micro Episodic (High s1) | How does James plan to make his dog-sitting app unique? | 0.5279 | T1 / `HIGH_CONFIDENCE` | RETRIEVE / `EPISODIC` (3 ep) | RETRIEVE / `EPISODIC` (3 ep) | 284 vs 284 | PASS: Cả C5 & C6 cùng RETRIEVE EPISODIC. |
