# SƯỜN BÁO CÁO CHI TIẾT & BẢN ĐỒ PHẢN BIỆN (GIAI ĐOẠN 1 — BẢN ĐÃ KIỂM TOÁN)
## Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent

> **Chuẩn trình bày:** Khoa Công nghệ Thông tin – Trường Đại học Công nghệ Kỹ thuật TP.HCM (HCMUTE)  
> **Loại hình báo cáo:** **Tiểu luận Chuyên ngành (TLCN)** *(đã chuẩn hóa toàn bộ nhãn hành chính từ mẫu KLTN sang TLCN; thực hiện cá nhân: Phạm Quốc Long – MSSV: 22110366)*  
> **Chuẩn trích dẫn:** IEEE (`[1]`, `[2]` theo đúng thứ tự xuất hiện đầu tiên)  
> **Quy ước số liệu chính thức (Dòng 27):** Mọi bảng kết quả chính thức CHỈ công bố **Cluster Bootstrap Mean ± Std [95% CI]** ($B = 1.000$, `seed = 42`) làm chỉ số QA Accuracy chính. Kiểm định **Paired Exact McNemar** (`b`, `c`, $\Delta\text{Acc}$ trên tập mẫu ghép cặp, $p$-value) và các tỷ số hiệu suất tài nguyên (**`Acc / 100 Prompt Tok`**, **`Acc / 100 Total Tok`**) được tính trên tập mẫu thực đo ($N = 1.782$ / $N = 400$); luôn phân biệt rạch ròi với giá trị Bootstrap Mean (độ lệch cấu trúc Cluster Ratio Estimator $\le 0,08\%$ điểm phần trăm).  
> **Nguyên tắc thư mục:** Không ghi đè thư mục `draft/` cũ (bản thảo V1 ngày 28/10/2026); toàn bộ bản thảo V2 lưu tại `draft_v2/`.

---

## 1. CẤU TRÚC ĐẦY ĐỦ BÁO CÁO TIỂU LUẬN CHUYÊN NGÀNH (CHUẨN HCMUTE)

### A. Phần hành chính đầu bài (đánh số trang La Mã `i, ii, iii...`)
1. **Trang bìa chính & Trang bìa phụ:**
   - Trường Đại học Công nghệ Kỹ thuật TP. Hồ Chí Minh – Khoa Công nghệ Thông tin.
   - **TIỂU LUẬN CHUYÊN NGÀNH** *(tuyệt đối không để sót chữ "Khóa luận tốt nghiệp")*.
   - Tên đề tài: *Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent*.
   - Giảng viên hướng dẫn: `[Họ và tên GVHD]`.
   - Sinh viên thực hiện: Phạm Quốc Long – MSSV: 22110366 – Chuyên ngành: Trí Tuệ Nhân Tạo.
2. **Phiếu nhận xét của Giảng viên hướng dẫn** (theo mẫu Khoa CNTT – HCMUTE).
3. **Phiếu nhận xét của Giảng viên phản biện** (theo mẫu Khoa CNTT – HCMUTE).
4. **Lời cảm ơn.**
5. **Đề cương Tiểu luận Chuyên ngành:**
   - Thông tin sinh viên, tên đề tài, thời gian thực hiện, chuyên ngành.
   - **1. Lý thuyết:** Khảo sát lý thuyết CLS, bộ nhớ Agent dài hạn (*Write–Manage–Read*), các cơ chế Adaptive/Active Retrieval, Cascade & Uncertainty Quantification, và cắt ngữ cảnh (*Adaptive-k*, *Cumulative Threshold*).
   - **2. Thực hành:** Xây dựng kiến trúc Dual-Memory + Retrieval Gating V3; hiệu chuẩn trên tập Dev (`182` câu); triển khai kiểm thử đối chứng trên Lát cắt 1 (`1.782` câu) và Lát cắt 2 OOD (`400` câu); thực hiện chuỗi thí nghiệm B1/B1.5/B2 và kiểm chứng single-shot C9.
   - **Kế hoạch thực hiện theo tuần** *(không có bảng phân công công việc nhóm vì thực hiện cá nhân)*.
6. **Mục lục** (phân cấp tối đa 3–4 cấp số).
7. **Danh mục hình ảnh** (`Hình X.Y. <Tên hình>` – nhãn đặt **dưới hình**).
8. **Danh mục bảng biểu** (`Bảng X.Y. <Tên bảng>` – nhãn đặt **trên bảng**).
9. **Danh mục từ viết tắt** (`CLS`, `RAG`, `LLM`, `UQ`, `FDR`, `TA-ARE`, `ICL`, `OOD`, `PPR`, `HNSW`, `API`, `CI`, `TLCN`).

---

### B. PHẦN 1: MỞ ĐẦU *(đánh số `1., 2., 3., ...`, không dùng `1.1.` để tránh trùng với Chương 1)*
- **1. Lý do chọn đề tài:** Giới hạn cửa sổ ngữ cảnh và hiện tượng suy thoái chú ý *"Lost in the Middle"* [1]; chi phí và ô nhiễm ngữ cảnh (*context pollution*) của mô hình *"Always-Retrieve"* trong các hệ thống bộ nhớ Agent dài hạn [2].
- **2. Mục tiêu nghiên cứu:** Tập trung duy nhất vào **Retrieval Gating Module** trên nền kiến trúc Dual-Memory (Semantic Memory chỉ giữ ở mức tóm tắt định kỳ theo lô, không fine-tune LLM).
- **3. Câu hỏi nghiên cứu (RQ1–RQ4):**
  - **RQ1:** Cơ chế Retrieval Gating 2 tầng (`Zero-Cost Dual Probe` + `TA-ARE Arbitrator`) có giúp cắt giảm đáng kể chi phí token và độ trễ so với *Always-Retrieve* mà vẫn duy trì độ chính xác ở mức đánh đổi có kiểm soát không?
  - **RQ2:** Tín hiệu *Score Gap* ($\Delta s = s_1 - s_5$) kết hợp Tầng 2 Arbitrator có cải thiện độ chính xác trên vùng mơ hồ / *Magnitude Mirage* so với *Single-Threshold Gating* (C4) không?
  - **RQ3:** Các tham số đóng băng trên Dev có tổng quát hóa sang tập kiểm thử ngoài phân phối (OOD LongMemEval) mà không cần tinh chỉnh lại không?
  - **RQ4:** Việc mở rộng độ sâu pool ($N$), nâng sàn $K_{\min}$, hoặc thay cơ chế cắt cuối sang *Cumulative Threshold* (TIGRAG) có giúp đóng khoảng cách Accuracy với *Always-Retrieve Top-5* (C2) mà vẫn giữ được lợi thế tiết kiệm token không?
- **4. Đối tượng và Phạm vi nghiên cứu:** Nêu rõ phạm vi TLCN tập trung vào Read-Path Retrieval Gating; loại trừ C7-Jev (đồ thị đa quan hệ / dịch vụ độc quyền), consolidation gộp cụm phức tạp và fine-tuning LLM.
- **5. Phương pháp nghiên cứu & Đóng góp chính.**
- **6. Bố cục báo cáo.**

---

### C. PHẦN 2: NỘI DUNG *(gồm Chương 1 đến Chương 4)*

#### Chương 1. Cơ sở lý thuyết và Tổng quan nghiên cứu
- **1.1. Thuyết Hệ thống Học tập Bổ sung (CLS Theory):** Hải mã (*Episodic*) vs Vỏ não mới (*Semantic*) [3], [4].
- **1.2. Bộ nhớ dài hạn cho AI Agent:** Chu trình *Write–Manage–Read* [2]; HEMA [5], CraniMem [6], cảnh báo suy giảm QA khi gộp cụm tóm tắt tích cực của Microsoft Research [7], FluxMem [8].
- **1.3. Truy xuất thích ứng và Định tuyến chi phí (Adaptive Retrieval & Cascade):**
  - Nhóm can thiệp trọng số/decoding/classifier: Self-RAG [9], FLARE [10], Adaptive-RAG [11].
  - Nhóm Cascade & Hiệu chuẩn ngưỡng / UQ: FrugalGPT [12], *Judge, Retrieve, or Abstain* [13], *Beyond Self-Knowledge* [14], UQ Survey [15], Loghmani [16], Roychowdhury et al. [17].
  - Nhóm chống ảo ảnh điểm số & Cắt ngữ cảnh: *The Magnitude Mirage* [18], Adaptive-k [19], SmartSearch [20], TIGRAG [21], Nucleus Sampling [22].
- **1.4. Khoảng trống nghiên cứu & Định vị đề tài** (`Bảng 1.1` so sánh với Self-RAG, FLARE, Adaptive-RAG, HEMA, CraniMem).

#### Chương 2. Thiết kế Kiến trúc Dual-Memory và Cơ chế Retrieval Gating V3
- **2.1. Tổng quan Kiến trúc V3** (`Hình 2.1` sơ đồ Write-Path & Read-Path).
- **2.2. Đường Ghi (Write-Path):** Episodic Store (`all-MiniLM-L6-v2`, ChromaDB/FAISS) và Semantic Store rút gọn (Batch Summarization + Age Decay $w(t) = w_0 e^{-\lambda \Delta t}$ — gắn nhãn *heuristic tạm thời* theo Dòng 7 & 18).
- **2.3. Đường Đọc (Read-Path) – Retrieval Gating 2 tầng:**
  - *B1 – Zero-Cost Dual Probe:* $s_1 = \max_i s_i$ và $\Delta s = s_1 - s_5$ (`k_probe = 5` khóa cứng).
  - *B2 – Bộ phân định 3 miền rủi ro & Chống Magnitude Mirage:* $(\tau_{\text{low}}, \tau_{\text{high}}, \delta_{\text{margin}}) = (0.44, 0.48, 0.02)$.
  - *B3 – Tầng 2 Trọng tài TA-ARE:* Prompt Time-Aware + 4-shot ICL cân bằng [23], `max_tokens = 3`, `T = 0.0`.
  - *B4 – Hậu truy xuất & Cắt thích ứng:* `top_k_episodic = 5`, `top_k_semantic = 2`, Adaptive-k $k_{\text{final}} = \max(k^*, K_{\min})$ (`K_min = 3` cho C5/C6, `K_min = 6, N = 20` cho C9), trần prompt `3.500` tokens.
- **2.4. Biến thể vùng điểm thấp:** V1 (*Strict SKIP* – C5) vs V2 (*Macro-Intent Routing* – C6).

#### Chương 3. Cài đặt và Phương pháp Thực nghiệm
- **3.1. Bộ dữ liệu & Phân chia chống rò rỉ:**
  - *Tập Dev:* `182` câu LoCoMo (`conv-26`, `conv-30`, kho `788` traces tại `data/benchmark_dev_store`) [24].
  - *Lát cắt 1 (In-Domain Test):* `1.782` câu gồm `1.682` câu LoCoMo (`conv-41..50`, kho `5.094` traces tại `data/benchmark_stage_c_store`) + `100` câu LongMemEval (gồm `30` Abstention [25], [26], kho **`49.386` traces** tại `data/benchmark_longmemeval_store`).
  - *Lát cắt 2 (Cross-Dataset OOD Test):* `400` câu LongMemEval Factual trên kho **`197.352` haystack traces** (`data/benchmark_longmemeval_cut2_store`, đã xác minh từ ChromaDB và Phiên 23).
- **3.2. Các cấu hình đối chứng (C1–C6, C9) và Quyết định dừng C7-Jev:**
  - Mô tả công bằng C1, C2, C3 (*Relative Score Cutoff*: $s_i \ge \alpha \cdot s_1$, $\alpha = 0,85$ ở Cut 1 / $0,80$ ở Cut 2), C4, C5, C6, C9 và lý do dừng C7-Jev (`Jev-Mem`, Dòng 31).
- **3.3. Hạ tầng mô hình & Kiểm soát tái lập:**
  - Generator `gemma2:9b` (Ollama local RTX 4060, `T = 0.0`, `num_ctx = 6144` cho C1, `2048` cho C2–C6, `4096` cho B1/B1.5/B2/C9).
  - Tầng 2 Arbitrator: `gemini-3.5-flash-lite` (**100% Google Direct**, 0% Proxy).
  - LLM Judge: `gemini-3.5-flash-lite` (`T = 0.0`), `seed = 42`.
- **3.4. Giao thức đo lường, Kiểm định thống kê & Thẩm định thủ công:**
  - Quy ước báo cáo chính thức (Dòng 27): Bảng chính dùng **Cluster Bootstrap Mean ± Std [95% CI]** ($B = 1.000$, `seed = 42`, Dror et al. [27]); kiểm định cặp dùng **Paired Exact McNemar** (`scipy.stats.binomtest`) và tỷ số `Acc / 100 Prompt Tok`, `Acc / 100 Total Tok` tính trên tập mẫu thực đo (ghi chú độ lệch cấu trúc $\le 0,08\%$ của Cluster Ratio Estimator).
  - **Thẩm định thủ công LLM Judge (Human Verification):** Stage B sạch đạt **`20/20 = 100%`** đồng thuận (Phiên 15); Stage C chính thức đạt **`19/20 = 95,0%`** đồng thuận (Phiên 18, vượt ngưỡng $\ge 90\%$ Mục 7 QUY_TAC, log `data/stage_c_judge_sanity_check_sheet.md`).
- **3.5. Nhật ký kiểm soát chất lượng & Khắc phục sự cố thực nghiệm:**
  - Cô lập `eval_mode=True` chống ô nhiễm Chroma.
  - Khắc phục *Language Priming Confounder* (ép tiếng Anh, tỷ lệ lẫn tiếng Việt `0,0%`, Dòng 23).
  - Khắc phục sự cố **Silent Fallback → Fail-Fast** ở Tầng 2 Arbitrator (Phiên 17: C5 ban đầu rơi vào `210/210` SKIP do nuốt lỗi API key; đã sửa thành hard `RuntimeError` Fail-Fast và chạy lại sạch) và ghi nhận **API non-determinism `2/210 (0,95%)`** ở Tầng 2 tại `T = 0.0`.
  - **Khai báo đầy đủ phạm vi dùng Proxy Judge (`api.shopaikey.com`):** sử dụng tại Cut 1 Đợt 1 C3 (`1.557/1.782`, Two-proportion z-test $z = -1,7928, p = 0,0730 > 0,05$ vs Google Direct), Cut 1 Đợt 2 (`C4: 1.782/1.782` 100% Proxy không có mẫu đối chứng nội bộ; `C5: 458/1.782` [$z=-0,8358, p=0,4033$], `C6: 448/1.782` [$z=-0,7457, p=0,4558$] trong pool 3:1), Cut 2 (`1.227/2.400` [`51,1%`] Proxy vs `1.173/2.400` [`48,9%`] Google Direct — từng cấu hình `C1–C6` đều $p \ge 0,2229$; gộp toàn Cut 2 $z = -3,2268, p = 0,0013$ do Nghịch lý Simpson từ lệch phân bổ `C1` vs `C3/C4`), và C9 (`116` live Proxy + `348` live Google Direct [$z=-0,5982, p=0,5497$] + `1.318` exact cache [`715 G + 603 P`]); ghi nhận lỗi biên `0,09%` (`1/1.080` câu `conv-48_qa_0032_cat2`) CoT preamble khắc phục bằng Question-level Retry (tối đa 3 lần). Nhấn mạnh: **Tầng 2 Arbitrator dùng 100% Google Direct, 0% Proxy.**
  - Phát hiện lỗi **Double-Truncation** trong `retrieval_gating.py` + `dual_memory_agent.py` (giữ nguyên code lõi để bảo toàn tái lập C1–C6, cô lập sửa single-pass ở B1/B1.5/B2/C9, Dòng 39).

#### Chương 4. Kết quả Thực nghiệm và Phân tích Chuyên sâu
- **4.1. Kết quả Lát cắt 1 ($N = 1.782$): C1–C6 và Đánh đổi có kiểm soát** (`Bảng 4.1` công bố Cluster Bootstrap Mean ± Std [95% CI] kèm McNemar trên mẫu thực đo, `Hình 4.1` Pareto Frontier; dẫn chứng độ tin cậy Judge 95,0% từ Human Verification).
- **4.2. Kết quả Lát cắt 2 ($N = 400$ OOD): Tổng quát hóa ngoài phân phối** (`Bảng 4.2`, C5 Bootstrap `28,99% ± 2,25%` vs C4 `31,23% ± 2,37%`, McNemar mẫu thực đo $p = 0,32843$, tiết kiệm `24,5%` prompt token; C1 sụp đổ còn `4,26% ± 1,02%` trên kho `197.352` traces).
- **4.3. Bằng chứng Tầng 2 & Vùng Near-Threshold (`N = 210` toàn vùng và `N = 198` nhánh RETRIEVE):** Trên `C5-v2` (`K_min=3`), đủ `N = 210`: `35,24%` (`74/210`) vs `C4 21,43%` (`45/210`, `+13,81%`, Exact $p = 0,00001$); nhánh `N = 198`: `35,35%` vs `20,71%` (`+14,65%`, $p = 0,00001$); `12` ca `SKIP`: `4/12` vs `C4 4/12` (không có *selection bias*, nhưng thua `C2 8/12`). Ghi chú bản `C5-v1` cũ (`K_min=1`, Dòng 28) là `28,79%` vs `20,71%` (`+8,08%`, $p = 0,02263$).
- **4.4. Chuỗi thí nghiệm chẩn đoán & tối ưu hậu-truy xuất trên Dev (B1, B1.5, B2):**
  - *B1 (`N ∈ {10, 15, 20}`, `K_min = 1`):* Bão hòa từ `N = 15` (`30,77%`), `50%` vẫn cắt tại `k* = 1`.
  - *B1.5 (`K_min ∈ {6..10}`, `N = 20`):* `K_min* = 6` (`42,31%`), hiệu quả biên giảm mạnh sau `6`, tăng chủ yếu từ Cat 4, thoái hóa Cat 5 (`85,71% → 78,57%–83,33%`), lưu ý nhiễu cỡ mẫu nhỏ Cat 1 (`n=29`) / Cat 3 (`n=8`).
  - *B2 (Cumulative Threshold TIGRAG `th_ρ ∈ {0.30..0.90}`):* **Kết quả âm hợp lệ** — không vượt `K_min` floor tại cùng mức token (`42,31%` tại `~438–465` tok; `45,05%` tại `~666–684` tok); thoái hóa thành Fixed Top-$k$ khi `th_ρ ≥ 0.80` (`Std = 0,000`).
- **4.5. Kiểm chứng đóng băng 1 lần duy nhất cấu hình C9 ($K_{\min}=6, N=20$) trên Lát cắt 1 ($N = 1.782$):**
  - Bootstrap QA Acc đạt **`41,43% ± 1,48% [38,68%, 44,40%]`** (trên mẫu ghép cặp thực đo `41,47%`: thắng có ý nghĩa thống kê C1/C5/C6/C4/C3 với $p \le 0,00163$, và đóng hoàn toàn khoảng cách với C2 `p = 0,15422`), nhưng **đánh mất lợi thế tiết kiệm token** (`506,5` prompt / `547,1` total tok, `Acc/100P = 8,19` < C2 `8,47`).
- **4.6. Phân tích ca lỗi (Failure Case Analysis) & Kiểm toán phạm vi Dual-Memory:**
  - 12 ca SKIP Tầng 2 (4 TN vs 8 FN); nút thắt *Bi-encoder Ranking Trap* trên Cat 1 Multi-hop; thoái hóa Cat 5 khi ngữ cảnh dài; audit hoạt động thực tế của Semantic Store (`0` lượt truy xuất trên benchmark chính).

---

### D. PHẦN 3: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN *(tách riêng khỏi Chương 4 theo chuẩn HCMUTE, đánh số `1., 2., 3.`)*
- **1. Tổng kết đối chiếu 4 Câu hỏi nghiên cứu (RQ1–RQ4).**
- **2. Tuyên bố minh bạch các Giới hạn của TLCN (Limitations):** Benchmark vi mô khiến Semantic Routing đạt `0%`; giới hạn phần cứng `gemma2:9b` & Proxy Judge (`0,09%` CoT preamble); lỗi Double-Truncation giữ nguyên trong code lõi để bảo toàn tái lập C1–C6; giả định `LoCoMo Cat 3 = SKIP`.
- **3. Hướng phát triển cho Khóa luận Tốt nghiệp (KLTN) / Công bố khoa học:** Temporal Knowledge Graph, Detail-preserving Consolidation, Cross-encoder Reranking cho Cat 1, Benchmark đa phiên có Macro-Intent thực sự.

---

### E. Phần cuối bài
- **Tài liệu tham khảo:** Danh mục chuẩn IEEE `[1]..[27]`.
- **Phụ lục:**
  - *Phụ lục A:* Prompt nguyên văn (TA-ARE Arbitrator v1, LLM Judge v1, System Prompt Generator).
  - *Phụ lục B:* Tóm tắt Bảng truy vết cơ sở (43 dòng).
  - *Phụ lục C:* Danh mục script tái lập và tệp log/summary trong repository.

---

## 2. BẢNG ÁNH XẠ NHẤT QUÁN (CONSISTENCY MATRIX)

| RQ | Chương / Mục giải quyết | Cấu hình đối chứng | File Script / Log bằng chứng | Kết luận thực tế (Trung thực) |
| :--- | :--- | :--- | :--- | :--- |
| **RQ1** (Hiệu quả token/latency vs đánh đổi Acc) | Phần 2 – Ch. 4 (4.1, 4.2) | C1, C2, C3, C4 vs C5, C6 (Lát cắt 1 & 2) | `run_stage_c_run2_c5.py`, `run_full_cut1_mcnemar_and_bootstrap.py`, `data/FINAL_RESULTS_SUMMARY.md` | **Đạt mục tiêu tối ưu tài nguyên:** C5/C6 giảm 23–25% prompt token vs C4, 38–48% vs C2, đạt `Acc/100P` cao nhất (`12,38–12,42` Cut 1; `4,58–4,62` Cut 2). **Chưa đạt** nếu xét Accuracy tuyệt đối trên Cut 1 (C5 Bootstrap `36,64% ± 1,61%` vs C2 `40,43% ± 1,66%`; trên mẫu ghép cặp $\Delta = -3,76\%, p < 0,001$). |
| **RQ2** (Giá trị Tầng 2 + $\Delta s$ chống Mirage) | Phần 2 – Ch. 4 (4.3) | C5 vs C4 trên vùng Tầng 2 (`N=210` & `N=198`, Cut 1) | `scratch/audit_draft_v2_forensics.py`, `scratch/run_mcnemar_analysis_batch1.py`, `BANG_TRUY_VET_CO_SO.md` (Dòng 28) | **Đạt với ghi nhận rõ chi phí–hiệu quả:** Trên `C5-v2` (`K_min=3`), đủ `N=210` đạt `35,24%` vs `C4 21,43%` (`+13,81%`, $p = 0,00001$) và `N=198` đạt `35,35%` vs `20,71%` ($p = 0,00001$; bản cũ `C5-v1` là `28,79%`, $p = 0,02263$). Tuy nhiên `TA-ARE` thiên lệch `YES` (`94,29%`) và chỉ đúng `4/12` ca `SKIP` (`8` FN). |
| **RQ3** (Tổng quát hóa OOD không tune lại) | Phần 2 – Ch. 4 (4.2) | C1–C6 trên Lát cắt 2 ($N=400$, kho `197.352` traces) | `data/stage_c_cut2_results.jsonl`, `data/FINAL_RESULTS_SUMMARY.md` | **Đạt:** Lưu lượng Tầng 2 giữ ở `10,75%` ($\le 15\%$); C5 (`28,99% ± 2,25%`) tương đương thống kê C4 (`31,23% ± 2,37%`, McNemar $p = 0,32843$) nhưng tiết kiệm `24,5%` prompt token; C1 sụp đổ còn `4,26% ± 1,02%`. |
| **RQ4** (Mở rộng $N$, $K_{\min}$, Cumulative Threshold & C9) | Phần 2 – Ch. 4 (4.4, 4.5) | B1, B1.5, B2 (Dev 182) & C9 (Test Cut 1, $N=1.782$) | `scratch/run_b1_pool_depth_sweep.py`, `run_b1_5_kmin_floor_sweep.py`, `run_b2_cumulative_threshold.py`, `run_c9_cut1_official.py` | **Kết quả hai chiều rõ ràng:** (1) B2 Cumulative Threshold **không vượt** `K_min` floor trên cosine (kết quả âm hợp lệ); (2) C9 Bootstrap `41,43% ± 1,48%` **đóng hoàn toàn** khoảng cách Acc trên mẫu ghép cặp vs C2 ($\Delta = +1,12\%, p = 0,15422$), nhưng **mất lợi thế token** (`506,5` prompt / `547,1` total tok > C2 `476,4`). |

---

## 3. BẢN ĐỒ ADVERSARIAL STRESS-TEST (TOP 6 ĐIỂM YẾU CHÍ MẠNG)

| # | Điểm yếu Reviewer có thể xoáy sâu | Bản chất & Bằng chứng thực đo | Chiến lược trình bày trung thực trước Hội đồng |
| :--- | :--- | :--- | :--- |
| **1** | **C5/C6 thua Accuracy tuyệt đối so với C2/C3/C4 trên Lát cắt 1** | Cut 1: C5 Bootstrap `36,64% ± 1,61%` (mẫu thực đo `36,59%`) thua C2 (`-3,76%`, $p<0,001$), C3 (`-2,19%`, $p=0,00374$), C4 (`-1,74%`, $p=0,02798$). | Không che giấu; định vị đúng là **Pareto Resource Optimizer** (`Acc/100P = 12,38–12,42` cao nhất) và đối chiếu Lát cắt 2 OOD nơi C5 tương đương thống kê C4 ($p=0,32843$) mà vẫn giảm `24,5%` prompt token. |
| **2** | **C9 đóng được gap Accuracy nhưng đánh mất lợi thế tiết kiệm token** | C9 Bootstrap `41,43% ± 1,48%` (mẫu thực đo `41,47%`) tốn `506,5` prompt / `547,1` total tok (đắt hơn C2 `476,4` tới `+14,8%` total tok); `Acc/100P` tụt còn `8,19`. | Trình bày C5/C6 và C9 như **2 cực đối lập trên đường biên Pareto** (*Resource Optimizer* vs *Accuracy Maximizer*); nêu rõ `81,6%` mức tăng đến từ Cat 4 dễ, trong khi Cat 5 giảm (`85,33% → 82,40%`). |
| **3** | **C6 Macro Semantic Routing kích hoạt 0% trên benchmark thật (và diễn giải đúng 2 câu khác C5)** | Kiểm tra trực tiếp log `stage_c_run2_results.jsonl` & `stage_c_cut2_results.jsonl`: C6 kích hoạt Macro Semantic Routing đúng **`0/1.782 (0,00%)`** ở Cut 1 (`208/208` `LOW_CONFIDENCE` là `SKIP`, `target_store = EPISODIC: 1.562, NONE: 220`, `semantic_gists_retrieved = 0`), `0/400` ở Cut 2 và `0/182` ở Dev. Con số **`2/210 (0,95%)`** khác biệt Gating với C5 (`conv-41_qa_0014_cat3`, `conv-47_qa_0080_cat4` ở `AMBIGUOUS_FALLBACK`) là do **non-determinism của Gemini API ở Tầng 2 Arbitrator tại `T=0.0`**, KHÔNG phải Macro-Routing kích hoạt. | Thừa nhận thẳng cả 2 sự thật: (a) **Dataset Limitation** của LoCoMo/LongMemEval Factual (0% câu hỏi vĩ mô rơi vào vùng thấp), dẫn chứng Dòng 20 Controlled Probe chứng minh nhánh V2 hoạt động đúng khi có query Macro-Intent; (b) ghi nhận khách quan tỷ lệ `0,95%` non-determinism của API cloud tại `T=0.0`. |
| **4** | **B2 Cumulative Threshold cho kết quả âm & Nút thắt Cat 1 Multi-hop** | B2 (`th_ρ ∈ [0.30..0.90]`) không vượt `K_min` floor; Cat 1 vẫn dưới `18%` ngay cả ở C9 (`17,99%`). | Báo cáo B2 là **kết quả âm hợp lệ** (Mục 7 QUY_TAC) và giải thích toán học (cosine phẳng của `all-MiniLM-L6-v2` làm Eq 3.9 thoái hóa thành Fixed Top-$k$); ghi nhận *Bi-encoder Ranking Trap* là giới hạn bản chất của tầng retriever. |
| **5** | **Lỗi Double-Truncation trong code lõi, Proxy Judge & `gemma2:9b` local** | `truncate_adaptive_k` bị gọi 2 lần trong `retrieval_gating.py` + `dual_memory_agent.py` (hạ `8,32%` lượt Cut 1 từ `4->3`, làm `C5/C6` thoái hóa thành Fixed Top-3); Proxy Judge dùng ở C3 Đợt 1 (`1.557`), Đợt 2 (`C4: 1.782`, `C5: 458`, `C6: 448`), Cut 2 (`1.227/2.400`), C9 (`116` live) với `0,09%` CoT preamble; Generator local `gemma2:9b`. | Giải thích minh bạch: giữ nguyên code lõi để bảo toàn tái lập C1–C6, cô lập sửa single-pass ở B1/B1.5/B2/C9 (Dòng 39); công bố đầy đủ z-test offline cho Cut 1 C3/C5/C6, C9 (từng cấu hình đều $p > 0,07$) và Cut 2 (từng cấu hình $p \ge 0,22$; gộp $p=0,0013$ do Nghịch lý Simpson; riêng `C4` Cut 1 100% Proxy không có mẫu đối chứng nội bộ), Tầng 2 Arbitrator dùng **100% Google Direct**, Human Verification đạt `19/20 (95,0%)` (Stage C) và `20/20 (100%)` (Stage B). |
| **6** | **"Tên là Dual-Memory nhưng thực nghiệm chỉ chạy Episodic?"** | Kiểm toán trực tiếp `retrieval_gating.py` và log Cut 1/Cut 2: `TargetMemoryStore.BOTH` **không bao giờ được gán** trong `evaluate()`; `TargetMemoryStore.SEMANTIC` chỉ gán ở `LOW_CONFIDENCE` khi khớp từ khóa Macro-Intent của `V2_MACRO_ROUTING`. Thực tế toàn bộ `182` Dev, `1.782` Cut 1 và `400` Cut 2 có **`semantic_gists_retrieved = 0`** (dù `data/benchmark_semantic_store` có `43` gists). | Tách bạch minh bạch giữa **Kiến trúc triển khai đầy đủ** (module Dual-Memory Write/Manage/Read đã cài đặt, kiểm thử unit test `test_retrieval_gating.py` và Controlled Macro-Intent Probe Dòng 20) với **Phạm vi đo lường thực nghiệm trên benchmark** (do bản chất câu hỏi vi mô của LoCoMo/LongMemEval và ràng buộc Mục 1 QUY_TAC giữ Semantic Store đơn giản, thực nghiệm cô lập đúng hiệu quả Read-Path Gating trên Episodic Store; phần đánh giá Dual-Store phối hợp dành cho KLTN). |

---

## 4. DANH SÁCH KIỂM TOÁN TRÍCH DẪN (CHUẨN IEEE)

> **Quy tắc kiểm toán:** Chỉ các nguồn **Đã đọc toàn văn** (đã xác minh trực tiếp từ file PDF gốc trong `C:\ncTLCN\`) mới được đưa vào danh sách `[1]`–`[27]` bên dưới. Mọi tên bài báo và chữ cái đầu tác giả đều đã kiểm tra từ trang đầu của PDF gốc.

### 4.1. Danh mục Tài liệu Tham khảo chính thức (`[1]`–`[27]`, theo thứ tự xuất hiện dự kiến)
1. `[1]` N. F. Liu, K. Lin, J. Hewitt, A. Paranjape, M. Bevilacqua, F. Petroni, and P. Liang, “Lost in the Middle: How Language Models Use Long Contexts,” *Trans. Assoc. Comput. Linguist. (TACL)*, 2024, arXiv:2307.03172. *(Dòng 33)*
2. `[2]` P. Du, “Memory for Autonomous LLM Agents: Mechanisms, Evaluation, and Emerging Frontiers,” Hong Kong Research Institute of Technology, 2026. *(Dòng 16)*
3. `[3]` J. L. McClelland, B. L. McNaughton, and R. C. O’Reilly, “Why there are complementary learning systems in the hippocampus and neocortex: Insights from the successes and failures of connectionist models of learning and memory,” *Psychol. Rev.*, vol. 102, no. 3, pp. 419–457, 1995, doi: 10.1037/0033-295X.102.3.419. *(Dòng 32)*
4. `[4]` R. C. O’Reilly, R. Bhattacharyya, M. D. Howard, and N. Ketz, “Complementary Learning Systems,” *Cogn. Sci.*, vol. 35, no. 5, pp. 904–928, 2011, doi: 10.1111/j.1551-6709.2011.01214.x. *(Dòng 32)*
5. `[5]` K. Ahn, “HEMA: A Hippocampus-Inspired Extended Memory Architecture for Long-Context AI Conversations,” 2025, arXiv:2504.16754. *(Dòng 5, 6, 7, 18)*
6. `[6]` P. Mody, M. Panchal, R. Kar, K. Bhowmick, and R. Karani, “CraniMem: Cranial Inspired Gated and Bounded Memory for Agentic Systems,” in *Proc. ICLR*, 2026, arXiv:2603.15642. *(Dòng 1)*
7. `[7]` D. Kerestecioglu, A. Robsky, C. Vasters, A. Sharma, and Y. Kesselman, “Human-Inspired Memory Architecture for LLM Agents,” Microsoft, 2026, arXiv:2605.08538. *(Dòng 7, 8)*
8. `[8]` M. Lu *et al.*, “Choosing How to Remember: Adaptive Memory Structures for LLM Agents,” 2026, arXiv:2602.14038. *(FluxMem, Dòng 4)*
9. `[9]` A. Asai, Z. Wu, Y. Wang, A. Sil, and H. Hajishirzi, “Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection,” in *Proc. ICLR*, 2024, arXiv:2310.11511. *(Dòng 34)*
10. `[10]` Z. Jiang *et al.*, “Active Retrieval Augmented Generation,” in *Proc. EMNLP*, Dec. 2023, pp. 7969–7992, arXiv:2305.06983. *(FLARE, Dòng 35)*
11. `[11]` S. Jeong, J. Baek, S. Cho, S. J. Hwang, and J. C. Park, “Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models through Question Complexity,” in *Proc. NAACL*, 2024, arXiv:2403.14403. *(Dòng 36)*
12. `[12]` L. Chen, M. Zaharia, and J. Zou, “FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance,” Stanford Univ., 2023. *(Dòng 3)*
13. `[13]` S. Badshah, A. Emami, and H. Sajjad, “Judge, Retrieve, or Abstain: Uncertainty-Guarded LLM Judging with Provable Risk Guarantees,” in *Proc. COLM*, 2026, arXiv:2608.17994. *(Dòng 2)*
14. `[14]` C. K. Sah, L. Zhang, and X. Lian, “Beyond Self-Knowledge: Propagating Uncertainty Across Reasoning and Retrieval in LLMs,” Beihang Univ., 2026, arXiv:2607.25600. *(Dòng 4)*
15. `[15]` M. Lin *et al.*, “Uncertainty Quantification for LLM Agents: A Taxonomy, an Evaluation Protocol, and an Empirical Study,” Trinity College Dublin & UTHealth Houston, 2026. *(Dòng 17)*
16. `[16]` N. M. Loghmani, “Semantic Entanglement in Vector-Based Retrieval: A Formal Framework and Context-Conditioned Disentanglement Pipeline for Agentic RAG Systems,” Salesforce & Syracuse Univ., 2026. *(Dòng 4)*
17. `[17]` S. Roychowdhury *et al.*, “Investigating Distributions of Telecom Adapted Sentence Embeddings for Document Retrieval,” Ericsson R&D, Jun. 2025, arXiv:2406.12336v3. *(Dòng 4)*
18. `[18]` J. Holdcroft, A. Abdallah, and A. Jatowt, “The Magnitude Mirage: Rethinking Confidence for Reasoning-Intensive Retrieval,” UNSW Sydney & Univ. of Innsbruck, 2026, arXiv:2609.15578. *(Dòng 10)*
19. `[19]` C. Taguchi, S. Maekawa, and N. Bhutani, “Efficient Context Selection for Long-Context QA: No Tuning, No Iteration, Just Adaptive-k,” in *Proc. EMNLP*, 2025, arXiv:2506.08479. *(Dòng 11, 29)*
20. `[20]` J. Derehag, C. Calva, and T. Ghiurau, “SmartSearch: How Ranking Beats Structure for Conversational Memory Retrieval,” 2026, arXiv:2603.15599. *(Dòng 9)*
21. `[21]` G. Bonifazi *et al.*, “Efficient Retrieval-Augmented Generation via Token Co-occurrence Graphs,” Università Politecnica delle Marche, Jun. 2026, arXiv:2606.30093v1. *(TIGRAG, Dòng 37)*
22. `[22]` A. Holtzman, J. Buys, L. Du, M. Forbes, and Y. Choi, “The Curious Case of Neural Text Degeneration,” in *Proc. ICLR*, 2020, arXiv:1904.09751v2. *(Nucleus Sampling, Dòng 38)*
23. `[23]` Z. Zhang, M. Fang, and L. Chen, “RetrievalQA: Assessing Adaptive Retrieval-Augmented Generation for Short-form Open-Domain Question Answering,” in *Proc. Findings of ACL*, 2024, arXiv:2402.16457. *(Dòng 14)*
24. `[24]` A. Maharana, D.-H. Lee, S. Tulyakov, M. Bansal, F. Barbieri, and Y. Fang, “Evaluating Very Long-Term Conversational Memory of LLM Agents,” in *Proc. ACL*, 2024, arXiv:2402.17753. *(LoCoMo, Dòng 13, 19)*
25. `[25]` D. Wu, H. Wang, W. Yu, Y. Zhang, K.-W. Chang, and D. Yu, “LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory,” in *Proc. ICLR*, 2025, arXiv:2410.10813. *(Dòng 12, 30)*
26. `[26]` M. Kim, A. Kundu, H.-B. Kim, R. Dixit, and M. Cho, “EpiCache: Episodic KV Cache Management for Long Conversational Question Answering,” Apple & Hanyang Univ., 2025/2026, arXiv:2509.17396. *(Dòng 15)*
27. `[27]` R. Dror, G. Baumer, S. Shlomov, and R. Reichart, “The Hitchhiker’s Guide to Testing Statistical Significance in Natural Language Processing,” in *Proc. ACL*, 2018, pp. 1383–1392, doi: 10.18653/v1/P18-1128. *(Dòng 25, 27)*

*(Lưu ý: Trong danh sách `[1]` và `[27]`, nếu tổng số tác giả $\le 6$ sẽ liệt kê đầy đủ theo quy tắc IEEE; các tác giả `[27]` đã được kiểm chứng từ metadata chuẩn ACL 2018 và `BANG_TRUY_VET_CO_SO.md` Dòng 25, riêng số lượng tác giả của `[1]` là 7 người nên có thể dùng *et al.* theo chuẩn IEEE.)*

### 4.2. Nguồn CẢNH BÁO — CHƯA ĐỌC TOÀN VĂN / CHƯA CÓ PDF TRÊN ĐĨA
- **`BalanceRAG` (`arXiv:2605.20084`, Dòng 2):** Hiện ở trạng thái *"Đã đọc trích đoạn"* → **KHÔNG trích trực tiếp** (hoặc đánh dấu `[CẦN XÁC MINH TOÀN VĂN TRƯỚC KHI TRÍCH]`).
- **`Haystack TopPSampler` (`deepset.ai`, Dòng 37–38):** Tài liệu kỹ thuật công nghiệp, *"CHƯA xác minh version/API"* → **KHÔNG đưa vào TLTK lý thuyết chính thức**.
- **`Jev-Mem` (`arXiv:2609.23986`, Jiang et al., 2026, Dòng 31):** Không tìm thấy file PDF toàn văn trên đĩa trong `C:\ncTLCN\` → chỉ ghi chú lý do dừng cấu hình `C7-Jev` trong văn bản và gắn nhãn **`[CHƯA CÓ PDF TOÀN VĂN TRÊN ĐĨA — CẦN XÁC MINH NẾU MUỐN ĐƯA VÀO TLTK IEEE CHÍNH THỨC]`**, không tự ý đưa vào danh mục `[1]`–`[27]` (tuân thủ Mục 2 QUY_TAC).
