# CHƯƠNG 3. CÀI ĐẶT VÀ PHƯƠNG PHÁP THỰC NGHIỆM

## 3.1. Bộ dữ liệu benchmark và Phân chia chống rò rỉ

Để đánh giá công bằng cả năng lực hội thoại dài liên tục (*In-Domain Sequential Memory*) lẫn khả năng tổng quát hóa ngoài phân phối trên kho nhật ký đa phiên rời rạc (*Cross-Dataset Out-of-Distribution* — OOD), đề tài sử dụng phiên bản chính thức của hai benchmark chuẩn mực là **LoCoMo** [24] và **LongMemEval** (*LongMemEval-S*) [25], đồng thời tuân thủ nghiêm ngặt quy tắc cô lập dữ liệu kiểm thử (Mục 5 `QUY_TAC_NGHIEN_CUU_AGENT.md`).

### 3.1.1. Quy tắc ánh xạ LoCoMo sang nhãn nhị phân Gating và Cảnh báo Adversarial
Vì *LoCoMo* [24] vốn là benchmark hỏi đáp (QA) phân chia thành 5 loại câu hỏi (*Category 1–5*) mà không gán sẵn nhãn cho bài toán *Retrieval Gating*, đề tài thiết lập quy tắc ánh xạ 5 $\rightarrow$ 2 (Dòng 19 `BANG_TRUY_VET_CO_SO.md`) như sau:
- **Gán nhãn `1` (`RETRIEVE`):** Category 1 (*Multi-hop Reasoning* — suy luận đa bước), Category 2 (*Temporal Reasoning* — suy luận mốc thời gian) và Category 4 (*Single-hop Factual Recall* — hồi tưởng sự kiện đơn bước).
- **Gán nhãn `0` (`SKIP`):** Category 3 (*Open-domain / General Knowledge* — kiến thức tổng quát) và Category 5 (*Adversarial / False-Premise* — câu hỏi đánh lạc hướng hoặc chứa tiền đề sai sự thật).
- **Giới hạn giả định:** Việc gán *Category 3* thành `SKIP` dựa trên giả định xấp xỉ rằng câu hỏi kiến thức phổ quát có thể giải quyết bằng tri thức tham số của LLM; tuy nhiên trong thực tế một số câu hỏi *open-domain* vẫn có thể hưởng lợi từ ngữ cảnh sở thích cá nhân của người dùng. Bên cạnh đó, theo cảnh báo từ *EpiCache* [26] (Dòng 15), khi hệ thống từ chối truy xuất hoặc né trả lời, LLM có xu hướng trả lời *"không có thông tin"*, làm điểm *Category 5* / *Abstention* có thể tăng ảo; do đó mọi kết quả đều bắt buộc tách riêng nhóm *Adversarial/Abstention* và báo cáo song song với các nhóm hỏi đáp sự thật.

### 3.1.2. Phân chia tập Dev và hai Lát cắt kiểm thử độc lập
Toàn bộ siêu tham số cổng truy xuất $(\tau_{\text{low}}, \tau_{\text{high}}, \delta_{\text{margin}}, K_{\min})$ được quét và đóng băng hoàn toàn trên tập Dev, không nhìn hay tinh chỉnh trên bất kỳ lát cắt Test nào. Phân bố chi tiết dữ liệu được trình bày ở `Bảng 3.1`.

**Bảng 3.1. Phân bố tập dữ liệu thực nghiệm và kho lưu trữ vector tương ứng**

| Tập dữ liệu | Nguồn & Phạm vi hội thoại | Kho Vector (ChromaDB) | Số câu hỏi | Phân bố chi tiết theo nhóm | Mục đích sử dụng |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **Tập Dev** | *LoCoMo* [24]: `conv-26`, `conv-30` | `data/benchmark_dev_store` (`788` traces) | `182` | Cat 1: `29`, Cat 2: `33`, Cat 3: `8`, Cat 4: `70`, Cat 5: `42` | Hiệu chuẩn `F2`, `K_min=3`, chuỗi `B1`, `B1.5`, `B2` |
| **Lát cắt 1** (*In-Domain Test*) | *LoCoMo* [24]: `conv-41..50` (`1.682` câu) + *LongMemEval* [25] (`100` câu) | `data/benchmark_stage_c_store` (`5.094` traces) + `data/benchmark_longmemeval_store` (**`49.386` traces**) | `1.782` | Cat 1: `239`, Cat 2: `258`, Cat 3: `83`, Cat 4: `727`, Cat 5: `375`, Abstention: `30`, LongMem sample: `70` | Đánh giá chính thức `C1–C6` và single-shot `C9` |
| **Lát cắt 2** (*Cross-Dataset OOD*) | *LongMemEval Factual* [25] (`400` câu rời rạc đa phiên) | `data/benchmark_longmemeval_cut2_store` (**`197.352` traces**) | `400` | `temporal-reasoning`: `109`, `multi-session`: `103`, `knowledge-update`: `61`, `single-session-user`: `54`, `single-session-assistant`: `48`, `single-session-preference`: `25` | Kiểm chứng tổng quát hóa OOD (`C1–C6`, tham số đóng băng) |

## 3.2. Ma trận cấu hình đối chứng và Quyết định dừng C7-Jev

Để bảo đảm tính công bằng theo Mục 4 `QUY_TAC_NGHIEN_CUU_AGENT.md`, toàn bộ các cấu hình đối chứng sử dụng chung một mô hình nhúng (`all-MiniLM-L6-v2`), chung kho *ChromaDB* theo từng lát cắt, chung mô hình tạo sinh (`gemma2:9b`, `temperature = 0,0`), chung prompt tạo sinh tiếng Anh, chung ngân sách prompt danh nghĩa `3.500` tokens và chung bộ chấm điểm *LLM Judge*. `Bảng 3.2` mô tả cụ thể 7 cấu hình được triển khai.

**Bảng 3.2. Ma trận các cấu hình đối chứng thực nghiệm (`C1–C6`, `C9`)**

| Mã cấu hình | Tên định danh trong mã nguồn | Cơ chế điều phối / cắt ngữ cảnh | Tham số áp dụng | Vai trò đối chứng |
| :---: | :--- | :--- | :--- | :--- |
| **C1** | `C1_FULL_CONTEXT` | Không gating; nhồi toàn bộ lịch sử phiên, cắt theo trần ngân sách | `max_prompt_budget_tokens = 3500`, `num_ctx = 6144` | Baseline toàn ngữ cảnh |
| **C2** | `C2_ALWAYS_RETRIEVE_TOP_K` | Không gating; luôn truy xuất cố định Top-$K$ (theo HEMA [5]) | `top_k_episodic = 5`, `num_ctx = 2048` | Baseline *Always-Retrieve* |
| **C3** | `C3_ALWAYS_RETRIEVE_SCORE_CUTOFF` | Không gating; luôn tìm Top-5 rồi lọc theo **ngưỡng tương đối** $s_i \ge \alpha \cdot s_1$ (`dual_memory_agent.py` L761–774, theo SmartSearch [20]) | `top_k = 5`, **`c3_alpha = 0,85`** (Lát cắt 1) và **`c3_alpha = 0,80`** (Lát cắt 2) | Strong Baseline hậu lọc |
| **C4** | `C4_SINGLE_THRESHOLD` | Gating 1 tầng duy nhất theo ngưỡng cosine tĩnh (hiệu chuẩn Dev) | `theta = 0,48`, `top_k = 5` | Ablation bỏ Tầng 2 & $\Delta s$ |
| **C5** | `C5_PROPOSED_V1_STRICT` | Gating 2 tầng + $\Delta s$ + V1 *Strict SKIP* + *Adaptive-k* + sàn $K_{\min}$ | $(\tau_{\text{low}}, \tau_{\text{high}}, \delta) = (0,44; 0,48; 0,02)$, `K_min = 3`, `N = 5` | **Cấu hình đề xuất lõi (V1)** |
| **C6** | `C6_PROPOSED_V2_MACRO` | Giống hệt `C5`, thay vùng thấp bằng định tuyến *Macro-Intent* sang Semantic | Giống `C5`, `variant = V2_MACRO_ROUTING`, `top_k_sem = 2` | **Ablation vùng điểm thấp (V2)** |
| **C9** | `C9_PROPOSED_V3_KMIN6` | Giống `C5` (`V1_STRICT_SKIP`), kiểm chứng trọn gói (*bundled*) nới pool, nâng sàn $K_{\min}$ và cắt 1 lượt | `k_probe = 5` khóa cứng, `N = 20`, `K_min = 6`, single-pass, `num_ctx = 4096` | **Kiểm chứng đóng băng 1 lần từ Dev `B1.5`** |

*(Lưu ý kiểm toán ma trận đối chứng — Confounder & Tham số `C3`/`C9`: Thứ nhất, trong script chạy Lát cắt 2 [`run_stage_c_cut2_generator.py` L198], `c3_alpha` được truyền là `0,80` thay vì `0,85` như ở Lát cắt 1 [`run_stage_c_batch_1.py` L119]; đồng thời bảng tổng hợp `FINAL_RESULTS_SUMMARY.md` trước đây gắn nhãn hiển thị nhầm là `τ_cutoff = 0,45` dù mã nguồn `dual_memory_agent.py` L773 thực chất cắt theo ngưỡng tương đối `cutoff = c3_alpha * s_1`. Thứ hai, `C5` khác `C4` đồng thời ở cơ chế Gating 2 tầng lẫn bước cắt hậu truy xuất `Adaptive-k (K_min=3)` — chưa có cấu hình ablation tách riêng `C4 + Adaptive-k (K_min=3)`; confounder này được bóc tách định lượng trong Chương 4 Mục 4.1. Thứ ba, `C9` thay đổi đồng thời 4 yếu tố so với `C5` gồm `N: 5→20`, `K_min: 3→6`, cắt 1 lượt thay vì `Double-Truncation`, và `num_ctx: 2048→4096`, nên được diễn giải như kiểm chứng trọn gói từ Dev `B1.5` chứ không phải ablation đơn biến.)*

**Quyết định dừng chính thức cấu hình `C7-Jev` (`C7_PROPOSED_V2_JEV`):** Ban đầu dự án dự kiến thử nghiệm cấu hình `C7-Jev` thay thế Trọng tài Tầng 2 bằng mô hình từ công trình *Jev-Mem* (`arXiv:2609.23986`, Dòng 31 `BANG_TRUY_VET_CO_SO.md`). Tuy nhiên, sau thẩm định phạm vi ngày 27/10/2026 (Phiên 26), cấu hình này được **chính thức dừng, không triển khai** vì ba lý do: (1) phụ thuộc dịch vụ phân loại độc quyền bên thứ ba (`TypeSafe AI`) không công khai mã nguồn hoặc API tự do; (2) đòi hỏi tái cấu trúc toàn diện hạ tầng bộ nhớ sang đồ thị đa quan hệ (*multi-relational graph*), xung đột với kiến trúc Dual-Memory của TLCN; và (3) vượt quá phạm vi thời gian cho phép của TLCN. *(Ghi chú: Do không có tệp PDF toàn văn của Jev-Mem trên đĩa, báo cáo chỉ ghi nhận lý do dừng trong văn bản theo Dòng 31, không đưa vào danh mục Tài liệu tham khảo chính thức.)*

## 3.3. Hạ tầng mô hình, Tham số vận hành và Kiểm soát tái lập

1. **Hạ tầng phần mềm và Mô hình nhúng:** Python 3.12 trên Windows; chỉ mục vector *ChromaDB* (`>= 0.5.0`); mô hình nhúng `sentence-transformers/all-MiniLM-L6-v2` (vector 384 chiều chuẩn hóa $L_2$).
2. **Mô hình Tạo sinh (*LLM Generator*):** `gemma2:9b` vận hành cục bộ qua *Ollama* (`num_gpu = 999`) trên GPU NVIDIA GeForce RTX 4060 Laptop (8.188 MiB VRAM), với `temperature = 0,0` (suy luận tất định *greedy decoding*) và `num_predict = 512`. Quyết định chuyển từ Gemini Cloud API sang `gemma2:9b` cục bộ được gắn nhãn **quyết định heuristic tạm thời do ràng buộc chi phí/hạn ngạch** (Dòng 24 `BANG_TRUY_VET_CO_SO.md`). Trước khi chạy toàn bộ, hệ thống đã qua kiểm định độ bền GPU 20 phút (`357` lượt gọi liên tục, nhiệt độ duy trì $42\text{–}50^\circ\text{C}$, độ suy giảm tốc độ `-1,16%`, không *thermal throttling*) và kiểm định phân bổ VRAM thực tế:
   - `C1` (Full-Context, prompt thực đo ~`4.048 ± 80` tokens tại ngưỡng trần `3.500` danh nghĩa): `num_ctx = 6144` (VRAM `7.556 MiB`, dư `632 MiB`).
   - `C2–C6` (Retrieval / Gating): `num_ctx = 2048` (VRAM `6.479 MiB`, dư `1.709 MiB`).
   - Chuỗi thí nghiệm `B1`, `B1.5`, `B2` và cấu hình `C9` ($N = 20$, $K_{\min} \in [6, 10]$): `num_ctx = 4096` để bảo đảm không bị cắt cụt ngữ cảnh ở các ca hồi tưởng nhiều đoạn trên *LongMemEval*.
3. **Trọng tài Tầng 2 (`TA-ARE`) và Bộ chấm điểm (`LLM Judge`):** Đều sử dụng `gemini-3.5-flash-lite` ở `temperature = 0,0`. Đặc biệt, **Trọng tài Tầng 2 sử dụng 100% endpoint Google Direct gốc** (`https://generativelanguage.googleapis.com`), tuyệt đối `0%` qua proxy trung gian. Toàn bộ hệ thống cố định `seed = 42` và vượt qua bộ `39/39` bài kiểm thử đơn vị độc lập (`unittest` với `MockArbitratorClient`, `MockLLMGeneratorClient`, `MockSummarizerClient`).

## 3.4. Giao thức đo lường, Kiểm định thống kê và Thẩm định thủ công

1. **Bộ độ đo bắt buộc:**
   - **Chất lượng hỏi đáp:** *QA Accuracy* (chấm ngữ nghĩa nhị phân `YES`/`NO` qua `PROMPT_JUDGE_V1` trong `qa_evaluator.py`) và *Lexical Token F1* (chuẩn *LoCoMo* / *SQuAD*).
   - **Tài nguyên và Độ trễ:** `Prompt Tokens` (đo bằng `prompt_eval_count` / `promptTokenCount`), `Gating Tokens` (tách riêng input + output của Tầng 2 Arbitrator), `Completion Tokens`, `Turn Latency (ms)` (gồm `latency_gating_ms` + `latency_generation_ms`), và chỉ số hiệu suất biên `Acc / 100 Prompt Tok`, `Acc / 100 Total Tok`.
2. **Quy ước báo cáo số liệu và Kiểm định thống kê (Dòng 25, Dòng 27):**
   - Vì *Generator* chạy ở `temperature = 0,0` (tất định), phương sai giữa các seed ngẫu nhiên khi sinh bằng `0`. Kế thừa Dror *et al.* [27], đề tài sử dụng **Cluster-level Bootstrap** ($B = 1.000$ lần tái lấy mẫu có hoàn lại theo 9 cụm hội thoại độc lập: `conv-41..44`, `conv-47..50` và `longmemeval` trên Lát cắt 1, `seed = 42`) để báo cáo **`Bootstrap QA Acc (Mean ± Std [95% CI])`** làm chỉ số Accuracy chính thức trong mọi bảng kết quả.
   - Kiểm định ý nghĩa thống kê từng cặp cấu hình sử dụng **Paired Exact McNemar Test** hai phía (`scipy.stats.binomtest` trên các cặp bất đồng thuận $b, c$) kèm $\chi^2$ hiệu chỉnh liên tục *Edwards*, cùng các tỷ số `Acc / 100 Prompt Tok` và `Acc / 100 Total Tok` được tính trực tiếp trên **tập mẫu thực đo** ($N = 1.782$ hoặc $N = 400$). Sự chênh lệch rất nhỏ ($\le 0,08\%$ điểm phần trăm) giữa tỷ lệ mẫu gộp thực đo (*Direct Pooled Ratio*) và *Bootstrap Mean* là hệ quả tất yếu của *Cluster Ratio Estimator* khi cỡ các cụm không đồng đều (Dòng 27).
3. **Thẩm định thủ công *LLM Judge* (Human Verification Protocol):**
   Nhằm xác minh độ tin cậy của `gemini-3.5-flash-lite` trong vai trò giám khảo tự động (Mục 7 `QUY_TAC_NGHIEN_CUU_AGENT.md`), tác giả thực hiện đối soát mù thủ công trên 20 câu hỏi rút ngẫu nhiên phân tầng:
   - Trên tập kiểm thử Giai đoạn B (bản sạch 100% tiếng Anh, Phiên 15): tỷ lệ đồng thuận giữa *Human Verdict* và *LLM Judge* đạt **`20/20 = 100,0%`**.
   - Trên tập kiểm thử chính thức Giai đoạn C (Phiên 18, lưu vết tại `data/stage_c_judge_sanity_check_sheet.md`): tỷ lệ đồng thuận đạt **`19/20 = 95,0%`** (vượt ngưỡng yêu cầu $\ge 90\%$), và độ nhất quán giữa hai lần chấm *spot-check* vs *master file* đạt `20/20 = 100,0%`.

## 3.5. Nhật ký kiểm soát chất lượng, Sự cố kỹ thuật và Minh bạch Proxy Judge

Trong quá trình triển khai, năm sự cố và rủi ro kỹ thuật đã được phát hiện, kiểm toán và ghi nhận công khai theo đúng quy chuẩn trung thực học thuật:

1. **Ô nhiễm kho vector trong chế độ đánh giá (*Test T4*):** Ở lần chạy thử sớm (Phiên 11–12), việc gọi `agent.step()` đã tự động ghi câu hỏi và câu trả lời kiểm thử vào *ChromaDB*, làm sai lệch ngữ cảnh cho các câu hỏi sau. Khắc phục bằng cờ `eval_mode = True` khóa cứng mọi thao tác ghi *Episodic*, *recent_turns* và củng cố *Semantic* trong quá trình benchmark (xác nhận qua bài test cô lập `scratch/test_t4_eval_mode_isolation.py`).
2. **Biến gây nhiễu ngôn ngữ (*Language Priming Confounder*, Dòng 23) và Nhiễu đa ngữ tồn dư tại Tầng 2:** Ở Giai đoạn B Lần 2, tiêu đề ngữ cảnh tiếng Việt (*"### CÁC ĐOẠN KÝ ỨC LIÊN QUAN TRÍCH XUẤT:"*) vô tình kích hoạt mô hình sinh câu trả lời bằng tiếng Việt ở các cấu hình có Retrieval (`60,0%–75,5%` lẫn tiếng Việt), trong khi `C1` không có tiêu đề này nên sinh `100%` tiếng Anh. Sau khi chuẩn hóa 100% prompt và tiêu đề sang tiếng Anh, tỷ lệ lẫn tiếng Việt ở *Generator* trên `1.200` bản ghi Lần 3 và toàn bộ Giai đoạn C giảm về **`0,0%`**. Tuy nhiên, kiểm toán toàn bộ prompt ở Phụ lục A.1 cho thấy **prompt `build_ta_are_prompt()` của Trọng tài Tầng 2 vẫn sử dụng chỉ dẫn và 4-shot tiếng Việt trên câu hỏi đầu vào tiếng Anh**. Đây là một **biến nhiễu đa ngữ còn tồn dư (*residual cross-lingual confounder*)** có thể tác động tới độ nhạy `YES` rất cao hoặc một phần các ca bỏ sót (`False Negative`) ở Tầng 2 và cần được chuẩn hóa sang 100% tiếng Anh trong các thử nghiệm tiếp theo.
3. **Sự cố *Silent Fallback* và *API Non-determinism* ở Tầng 2 Arbitrator (Phiên 17 & Phiên 20):** Khi chạy lần đầu cấu hình `C5` trên Lát cắt 1, toàn bộ `210/210` câu Tầng 2 đều rơi về `SKIP` do lỗi xác thực API bị bắt và nuốt ngầm thành trả về `NO`. Mã nguồn `GeminiArbitratorClient` đã được sửa sang cơ chế **Fail-Fast** (ném `RuntimeError` dừng pipeline sau 5 lần thử lại) và chạy lại toàn bộ `210` câu bằng Google Direct API (lưu vết Phiên 19). Đồng thời, khi đối chiếu giữa `C5` và `C6` trên cùng `210` câu Tầng 2 tại `temperature = 0,0`, ghi nhận có **`2/210` câu (`0,95%`)** bị đảo phán quyết do tính bất định nội tại (*API non-determinism*) của dịch vụ đám mây.
4. **Khai báo đầy đủ phạm vi sử dụng *Proxy Judge* (`api.shopaikey.com`, Dòng 26) và kết quả kiểm định z-test offline:** Do cạn kiệt hạn ngạch Free Tier hàng ngày của các khóa Google Cloud trong quá trình chấm hơn 14.000 lượt *LLM Judge*, đề tài sử dụng bổ sung cổng reverse proxy `OneAPI/NewAPI` trỏ về cùng mô hình `gemini-3.5-flash-lite` (được xác minh trước qua `thoughtSignature` mật mã của Google và `5/5` câu đối chứng mẫu). `Bảng 3.3` tổng hợp chính xác số lượng bản ghi chấm qua từng nguồn và kết quả kiểm định *Two-proportion z-test* tính trực tiếp trên các cấu hình có cả hai nguồn (`scratch/audit_draft_v2_forensics.py`). Ngoài ra, ở Đợt 2 phát hiện lỗi biên hiếm gặp **`0,09%`** (`1/1.080` câu — `conv-48_qa_0032_cat2`) khi cổng proxy xuất ra chuỗi lập luận *Chain-of-Thought* (CoT preamble 81 từ) trước nhãn `NO` thay vì xuất duy nhất một từ; lỗi này đã được xử lý triệt để bằng cơ chế *Question-level Retry* (tối đa 3 lần) kết hợp bộ phân tích regex ranh giới từ (`\bYES\b` / `\bNO\b`).
   - **Phân tích trung thực kết quả kiểm định Proxy Judge:** Trên từng cấu hình riêng lẻ có đủ cả hai nguồn (`C3`, `C5`, `C6`, `C9` của Lát cắt 1 và từng cấu hình `C1–C6` của Lát cắt 2), **không có cấu hình nào xuất hiện sai khác có ý nghĩa thống kê** (tất cả $p \ge 0,0730$; riêng Đợt 2 Cut 1 gồm `C5` $p = 0,4033$, `C6` $p = 0,4558$, `C9` $p = 0,5497$ live / $0,5033$ gộp; Cut 2 từng cấu hình đều $p \ge 0,2229$). Tuy nhiên, hai điểm bắt buộc phải công bố minh bạch là: (a) **`C4` Lát cắt 1 dùng `100%` Proxy Judge (`1.782/1.782`) nên không có mẫu `Google Direct` nội bộ để đối chứng trực tiếp**; và (b) **nếu gộp không phân tầng (*unstratified pooled*) toàn bộ `2.400` lượt của Lát cắt 2** (`G = 301/1.173 = 25,66%` vs `P = 388/1.227 = 31,62%`), phép z-test cho **`z = -3,2268, p = 0,0013 < 0,01`**. Nguyên nhân chính của độ lệch gộp này là **Nghịch lý Simpson do lệch phân bổ cấu hình**: `C1` (độ chính xác chỉ ~`4,3%`) nhận `300` lượt Direct so với `100` Proxy, trong khi `C3` và `C4` (độ chính xác `31–36%`) nhận tới `376/400` và `385/400` lượt qua Proxy — dù vậy cũng ghi nhận khách quan độ nghiêng dương nhất quán `~1,5–5,6%` của Proxy ở phần mẫu nhỏ của `C2–C5`. Nhấn mạnh lại rằng **Trọng tài Tầng 2 của Retrieval Gating vẫn dùng 100% Google Direct, 0% Proxy.**

**Bảng 3.3. Thống kê phạm vi nguồn chấm điểm *LLM Judge* (`gemini-3.5-flash-lite`) và kiểm định z-test**

| Giai đoạn / Cấu hình | Tổng lượt Judge | Google Direct | Proxy Shopaikey | Exact Cache | Kết quả *Two-proportion z-test* (G vs P) |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Cut 1 – Đợt 1 (`C1`, `C2`)** | `3.564` | `3.564` (`100%`) | `0` (`0%`) | `0` | Thuần Google Direct (không cần đối chứng) |
| **Cut 1 – Đợt 1 (`C3`)** | `1.782` | `225` (`12,6%`) | `1.557` (`87,4%`) | `0` | G `33,33%` vs P `39,56%`: $z = -1,7928, p = 0,0730$ (NS) |
| **Cut 1 – Đợt 2 (`C4`)** | `1.782` | `0` (`0%`) | `1.782` (`100%`) | `0` | **Không có mẫu G đối chứng nội bộ** (`100%` Proxy) |
| **Cut 1 – Đợt 2 (`C5`)** | `1.782` | `1.324` (`74,3%`) | `458` (`25,7%`) | `0` | G `36,03%` vs P `38,21%`: $z = -0,8358, p = 0,4033$ (NS) |
| **Cut 1 – Đợt 2 (`C6`)** | `1.782` | `1.334` (`74,9%`) | `448` (`25,1%`) | `0` | G `36,21%` vs P `38,17%`: $z = -0,7457, p = 0,4558$ (NS) |
| **Cut 2 OOD (`C1–C6`)** | `2.400` | `1.173` (`48,9%`) | `1.227` (`51,1%`) | `0` | Từng cấu hình `C1–C6` đều NS ($p \in [0,2229; 0,9494]$); **gộp toàn Cut 2**: $z = -3,2268, p = 0,0013$ (do lệch phân bổ `C1` vs `C3/C4`) |
| **Cut 1 – Single-shot (`C9`)** | `1.782` | `348` live (`19,5%`) | `116` live (`6,5%`) | `1.318` (`74,0%`: 715 G + 603 P) | Live: G `40,80%` vs P `43,97%` ($z=-0,5982, p=0,5497$); Gộp live+cache: $z=-0,6693, p=0,5033$ (NS) |

5. **Lỗi *Double-Truncation* trong mã nguồn lõi (Dòng 39):** Như đã phân tích ở Mục 2.3.4, mã nguồn đóng băng (`retrieval_gating.py` + `dual_memory_agent.py`) gọi `truncate_adaptive_k` hai lần liên tiếp, không chỉ ảnh hưởng `K_min=1` mà còn hạ `130/1.562 (8,32%)` lượt RETRIEVE Cut 1 (`10/162 = 6,17%` trên Dev) từ `4` xuống `3` — làm `C5/C6 (N=5, K_min=3)` thực tế thoái hóa thành Fixed Top-3 (`k_final = 3` ở 100% lượt RETRIEVE). Mã nguồn lõi được giữ nguyên không sửa để bảo toàn khả năng tái lập `C1–C6`, còn toàn bộ thí nghiệm mới (`B1`, `B1.5`, `B2`, `C9`) chạy qua hàm cắt một lượt (*single-pass*) độc lập.

---

> **[PHIẾU TỰ PHẢN BIỆN & KIỂM TOÁN DÀNH CHO TÁC GIẢ — XÓA TRƯỚC KHI NỘP]**
>
> **A. Adversarial Stress-Test (Câu hỏi xoáy từ Hội đồng):**
> 1. *Reviewer:* “Tại sao trên Lát cắt 1, `C4` lại dùng `100%` Proxy Judge còn `C1/C2` dùng `100%` Google Direct? Liệu sự khác nguồn Judge này có làm méo phép so sánh `C5` vs `C4` không?”
>    → *Hướng trả lời:* Cả hai kênh đều gọi tới cùng một model `gemini-3.5-flash-lite` ở `T=0,0` (proxy là reverse proxy OneAPI chuyển tiếp kèm `thoughtSignature` gốc của Google); kiểm định trên 1.782 câu C3 ($z=-1,7928, p=0,0730$) và 5/5 sanity check không thấy sai lệch hệ thống. Tuy nhiên, đề tài thừa nhận thẳng ở Limitations rằng chưa chạy z-test riêng cho `C4` (do `C4` không có phần Google Direct nội bộ để đối chiếu trực tiếp).
> 2. *Reviewer:* “Trong Chương 3, nhóm `C1` dùng `num_ctx=6144`, `C2–C6` dùng `num_ctx=2048`, còn `C9` dùng `num_ctx=4096`. Việc đổi `num_ctx` có làm mất tính công bằng giữa `C9` và `C2–C6` không?”
>    → *Hướng trả lời:* `num_ctx` của Ollama là kích thước tối đa của bộ đệm ngữ cảnh (*context window allocation*) chứ không phải thay đổi trọng số mô hình; ở `C2–C6`, prompt chỉ dài `~295–1.218` tokens nên nằm thoải mái dưới ngưỡng `2048`. Với `C9` ($K_{\min}=6$, trên `100` câu LongMemEval có thể đạt `~1.900+` prompt tokens), tăng `num_ctx` lên `4096` là điều kiện kỹ thuật bắt buộc để không xảy ra cắt cụt im lặng (*silent truncation*), tương tự cách `C1` được cấp `num_ctx=6144` cho prompt `~3.836` tokens.
>
> **B. Claim-to-Evidence Audit:**
> | Khẳng định trong Chương 3 | Nguồn bằng chứng trực tiếp | Nhãn | Nguy cơ suy diễn quá mức |
> | :--- | :--- | :---: | :--- |
> | Lát cắt 1 có `5.094` LoCoMo traces + `49.386` LongMemEval traces; Lát cắt 2 có `197.352` traces | Truy vấn trực tiếp `chromadb.PersistentClient` trên 3 thư mục store; `NHAT_KY_HOAT_DONG.md` Phiên 17 & 23 | `(a)` Đã kiểm chứng | Đã sửa dứt điểm lỗi nhầm `49.386` sang Lát cắt 2 ở bản thảo V1/tài liệu cũ. |
> | Human Verification: `20/20 (100%)` Stage B & `19/20 (95,0%)` Stage C | `NHAT_KY_HOAT_DONG.md` Phiên 15 & 18; `data/stage_c_judge_sanity_check_sheet.md` | `(a)` Đã kiểm chứng | Cỡ mẫu thẩm định là 20 câu mỗi đợt; không suy rộng thành "LLM Judge đúng 95% trên mọi câu khó". |
> | Số lượng Google Direct vs Proxy trên từng cấu hình trong `Bảng 3.3` & z-test | Đếm trực tiếp từ 4 tệp JSONL + chạy z-test offline (`scratch/audit_draft_v2_forensics.py`) | `(a)` Đã kiểm chứng | Công bố đủ z-test từng cấu hình (`p ≥ 0,0730`), z-test gộp toàn Cut 2 (`p = 0,0013` do lệch phân bổ `C1` vs `C3/C4`), và ghi rõ `C4` Cut 1 dùng `100%` Proxy. |
> | Quy tắc gán LoCoMo Cat 3 = `SKIP` là giả định xấp xỉ | Dòng 19 `BANG_TRUY_VET_CO_SO.md` | `(b)` Suy luận / Lựa chọn thiết kế | Đã nêu thẳng giới hạn này ngay trong Mục 3.1.1. |
>
> **C. Giả định ẩn & Điều kiện gãy:**
> - Giả định rằng phép gán *Exact Cache* cho *LLM Judge* (tái sử dụng phán quyết cũ khi `(uid, prediction)` trùng khớp từng ký tự ở `C9`, `B1`, `B1.5`, `B2`) là ổn định theo thời gian. Nếu API Judge thay đổi phiên bản ngầm bên dưới giữa tháng 10 và tháng 11/2026, `464` câu chấm *live* của `C9` có thể chịu dao động nhẹ so với `1.318` câu lấy từ *cache* cũ.
>
> **D. Checklist chốt mục:**
> - [x] Đúng số lượng traces (`788` Dev; `5.094 + 49.386` Cut 1; `197.352` Cut 2).
> - [x] Nhãn LoCoMo Category chuẩn xác theo Dòng 19 (Cat 3 = Open-domain, Cat 4 = Single-hop, Cat 5 = Adversarial).
> - [x] Khai báo đầy đủ Human Verification, Silent Fallback -> Fail-Fast, non-determinism `0,95%`, Double-Truncation và phạm vi Proxy Judge theo Chốt #2.
> - [x] Xuất hiện lần đầu đúng thứ tự `[24]` (LoCoMo), `[25]` (LongMemEval), `[26]` (EpiCache) ở Mục 3.1 và `[27]` (Dror *et al.*) ở Mục 3.4; không đưa `Jev-Mem` vào `[1]–[27]`.
