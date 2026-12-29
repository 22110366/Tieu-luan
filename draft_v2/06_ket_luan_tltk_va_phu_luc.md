# PHẦN 3: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 1. Tổng kết đối chiếu các câu hỏi nghiên cứu

Tiểu luận Chuyên ngành (TLCN) đã hoàn thành việc thiết kế, cài đặt và đánh giá thực nghiệm kiến trúc bộ nhớ kép (*Dual-Memory Architecture*) tích hợp cơ chế kiểm soát truy xuất 2 tầng (*Two-Tier Retrieval Gating*, Kiến trúc V3) cho tác tử AI hội thoại dài hạn (*Conversational AI Agent*), với trọng tâm xuyên suốt là mô-đun **Retrieval Gating**. Trên tập kiểm thử chính Lát cắt 1 ($N = 1.782$ câu hỏi, $54.480$ lượt hội thoại nền trên ChromaDB gồm $5.094$ traces LoCoMo và $49.386$ traces LongMemEval), tập kiểm thử ngoài phân phối Lát cắt 2 ($N = 400$ câu LongMemEval, $197.352$ traces) và chuỗi thí nghiệm chẩn đoán trên tập phát triển Dev ($N = 182$ câu, $788$ traces), kết quả đối chiếu theo bốn câu hỏi nghiên cứu (RQ1–RQ4) được tổng hợp như sau:

1. **Đối với RQ1 (Hiệu quả chi phí – độ trễ và mức đánh đổi độ chính xác):**
   Cấu hình đề xuất Kiến trúc V3 (`C5` và `C6`, với `k_probe = 5`, $\tau_{\text{low}} = 0,44$, $\tau_{\text{high}} = 0,48$, $\delta_{\text{margin}} = 0,02$, $K_{\min} = 3$) thiết lập điểm vận hành **Pareto Resource Optimizer** tại Lát cắt 1 ($N = 1.782$): dẫn đầu toàn hệ thống về hiệu suất `Acc / 100 Prompt Tok` (`12,38–12,42` so với `8,47` của `C2`, `10,25` của `C3` và `9,99` của `C4`), vượt trội áp đảo `C1` (*Full-Context*, `+6,06%`, $p < 0,001$, giảm `92,3%` prompt tokens và `44,8%` độ trễ), đồng thời tiết kiệm `38,0%` prompt tokens (`29,4%` tổng tokens tính cả `40,7` gating tokens) so với `C2` (*Always-Retrieve Top-5*) và `23,0%` prompt tokens (`12,4%` tổng tokens) so với `C4` (*Single-Threshold Gating* $\theta = 0,48$). Tuy nhiên, sự tiết kiệm này đi kèm **đánh đổi có kiểm soát**: Bootstrap QA Accuracy của `C5` (`36,64% ± 1,61%`) và `C6` (`36,71% ± 1,58%`) thấp hơn có ý nghĩa thống kê so với `C2` (`40,43% ± 1,66%`, $\Delta = -3,76\%, p < 0,001$), `C3` (*Always-Retrieve + Relative Score Cutoff* $\alpha = 0,85$, `38,79% ± 1,40%`, $\Delta = -2,19\%, p = 0,00374$) và `C4` (`38,36% ± 1,27%`, $\Delta = -1,74\%, p = 0,02798$). Bên cạnh đó, kiểm toán định lượng bóc tách *confounder* xác nhận rằng phần lớn mức tiết kiệm của `C5` so với `C2` đến từ bước cắt đuôi hậu truy xuất (`68,80%` prompt tokens / `73,96%` chunks trên Lát cắt 1 và `56,22%` prompt tokens / `55,55%` chunks trên Lát cắt 2, do lỗi *Double-Truncation* ép về `k=3`), còn hành động `SKIP` của Gating đóng góp `31,20%` (Lát cắt 1) đến `43,78%` (Lát cắt 2).

2. **Đối với RQ2 (Giá trị của Tầng 2 và tín hiệu khoảng cách điểm số $\Delta s$ chống *Magnitude Mirage*):**
   Trên Lát cắt 1, đúng **`210` câu (`11,78%`)** đi qua Trọng tài Tầng 2 (`TA-ARE`, `gemini-3.5-flash-lite`), gồm **`198` câu `RETRIEVE` (`94,29%`)** và **`12` câu `SKIP` (`5,71%`)**. Trên cấu hình sản xuất `C5-v2` ($K_{\min}=3$), cơ chế Gating 2 tầng vượt trội có ý nghĩa thống kê trước ngưỡng đơn `C4` cả khi xét **toàn bộ `N = 210` câu** (`35,24%` [`74/210`] vs `21,43%` [`45/210`], $\Delta = +13,81\%$, Exact McNemar $p = 0,00001 < 0,001$) lẫn trên **nhánh `N = 198` `RETRIEVE`** (`35,35%` [`70/198`] vs `20,71%` [`41/198`], $\Delta = +14,65\%, p = 0,00001$; bản tiền nhiệm `C5-v1` đạt `28,79%`, $p = 0,02263$). Trên `12` câu `SKIP`, `C5` và `C4` đều đạt `4/12` ($b=0, c=0$), triệt tiêu nghi ngờ *selection bias*. Kết quả tương tự lặp lại trên Tầng 2 của Lát cắt 2 (`N = 43` = `42 RETRIEVE + 1 SKIP`): `C5` đạt `30,23%` vs `C4` `0,00%` ($p = 0,00024$). Tuy nhiên, đánh giá khách quan về chi phí–hiệu quả cho thấy `TA-ARE` thiên lệch `YES` rất mạnh (`94,29%` Lát cắt 1; `97,67%` Lát cắt 2) và tỷ lệ `SKIP` đúng chỉ `4/12 = 33,33%` (`8` ca *False Negative* ở Lát cắt 1, `0/1` ở Lát cắt 2) với chi phí `345,20–472,58` tokens/lượt gọi Tầng 2; trên benchmark nặng truy xuất sự thật, việc hạ trực tiếp ngưỡng tĩnh của `C4` xuống `0,44` (`0` gating tokens) có thể đạt hiệu ứng cứu hồi tưởng tương đương mà không tốn phụ phí trọng tài.

3. **Đối với RQ3 (Khả năng tổng quát hóa ngoài phân phối — OOD trên Lát cắt 2):**
   Khi chuyển nguyên bộ tham số đóng băng $(\tau_{\text{low}}, \tau_{\text{high}}, \delta_{\text{margin}}, K_{\min}) = (0,44; 0,48; 0,02; 3)$ sang Lát cắt 2 OOD (*LongMemEval Factual*, $N = 400$ câu, kho `197.352` *haystack traces*) mà không tinh chỉnh lại, lưu lượng Tầng 2 giữ vững ở mức **`10,75%` (`43/400`)** — nằm dưới trần thiết kế $\le 15\%$. `C5` đạt Bootstrap `28,99% ± 2,25%` (`C6`: `29,23% ± 2,26%`), **tương đương thống kê với `C4`** (`31,23% ± 2,37%`, McNemar mẫu thực đo $\Delta = -2,25\%, p = 0,32843 \gg 0,05$) nhưng tiếp tục cắt giảm `24,5%` prompt tokens (`18,4%` tổng tokens tính cả `50,8` gating tokens) và đứng đầu về `Acc / 100 Prompt Tok` (`4,58–4,62`), trong khi `C1` (*Full-Context*) sụp đổ còn `4,26% ± 1,02%` (*Lost in the Middle* [1]). Đồng thời, kiểm toán thực nghiệm ghi nhận hai điểm giới hạn quan trọng: (i) nhánh định tuyến ngữ nghĩa vĩ mô `C6` (`V2_MACRO_ROUTING`) kích hoạt **`0/1.782 (0,00%)`** trên Lát cắt 1, **`0/400 (0,00%)`** trên Lát cắt 2 và `0/182` trên Dev (khác biệt `2/210 = 0,95%` ở Tầng 2 giữa `C5` và `C6` trên Lát cắt 1 là do bất định của Gemini API tại $T = 0,0$); và (ii) cấu hình đối chứng `C3` trên Lát cắt 2 thực chạy với `c3_alpha = 0,80` thay vì `0,85` như ở Lát cắt 1.

4. **Đối với RQ4 (Ảnh hưởng của độ sâu pool $N$, sàn $K_{\min}$, ngưỡng tích lũy và kiểm chứng đóng băng `C9`):**
   Chuỗi thực nghiệm chẩn đoán trên Dev (`182` câu) và lượt kiểm chứng đóng băng đơn lần trên Lát cắt 1 (`N = 1.782`) mang lại kết luận dứt khoát theo hai chiều:
   - Mở rộng pool $N \in \{10, 15, 20\}$ với *Adaptive-k* tự do (`K_min = 1`, `B1`) bão hòa hoàn toàn tại $N = 15$ (`30,77%`), `50,0%` câu `RETRIEVE` vẫn cắt tại `k* = 1`, và *Cat 1* giữ ở `0,00%`.
   - Nâng sàn $K_{\min} \in \{6..10\}$ tại $N = 20$ (`B1.5`) cải thiện độ chính xác trên Dev chủ yếu ở nhóm dễ *Cat 4* (`27,14% → 45,71%`) trong khi gây thoái hóa *Cat 5 Adversarial* (`85,71% → 78,57%–83,33%`); hiệu quả biên giảm mạnh sau mốc chọn **`K_min* = 6`** (`42,31%`, `465,0` prompt tokens).
   - Thay *Adaptive-k* bằng ngưỡng tích lũy khối lượng điểm số (*Cumulative Threshold* `th_rho ∈ {0,30..0,90}` theo [21], [22] ở `B2`) **không mang lại lợi ích vượt quá việc tăng sàn $K_{\min}$** tại cùng mức chi phí prompt token (`42,31%` tại `~438–465` tok; `45,05%` tại `~666–684` tok — **kết quả âm hợp lệ** do phân bố cosine phẳng của `all-MiniLM-L6-v2` [16], [17]).
   - Cấu hình đóng băng **`C9`** ($K_{\min}=6, N=20$, single-pass, `num_ctx=4096`) khi chạy 1 lần duy nhất trên Lát cắt 1 đạt Bootstrap **`41,43% ± 1,48%` (`41,47%` Direct)**: **thắng có ý nghĩa thống kê `C3` ($\Delta = +2,69\%, p = 0,00163$) và `C4` ($\Delta = +3,14\%, p = 0,000002 < 0,001$), đóng hoàn toàn khoảng cách với `C2` ($\Delta = +1,12\%, p = 0,15422$)**, nhưng **làm tổng token (`547,1`) vượt `C2` (`476,4`) `+14,8%` và đánh mất hoàn toàn lợi thế tiết kiệm token của `C5/C6`** (`Acc / 100 Prompt Tok` giảm từ `12,38` xuống `8,19`). Điều này chứng minh `C5/C6` và `C9` là hai cực đối lập trên đường biên Pareto chứ không thể đồng thời đóng kín khoảng cách độ chính xác mà vẫn giữ tiết kiệm token bằng cách chỉnh bước cắt trên cùng *Bi-encoder*.

---

## 2. Tuyên bố minh bạch về các giới hạn nghiên cứu (Limitations)

Nhằm tuân thủ nghiêm ngặt tính trung thực học thuật, các giới hạn về thiết kế, dữ liệu, phần cứng và quy trình đo lường của TLCN được liệt kê tường minh như sau:

1. **Độ lệch giữa năng lực kiến trúc bộ nhớ kép và đường đọc thực tế trên benchmark:**
   Dù mô-đun `SemanticMemory` (`semantic_memory.py`) đã được cài đặt hoàn chỉnh với $43$ tóm tắt ngữ nghĩa (*gists*), vượt qua $39/39$ kiểm thử đơn vị và được kiểm chứng hiệu quả trong thực nghiệm thăm dò có kiểm soát (*Controlled Probe*), đường đọc chính trong `retrieval_gating.py:evaluate()` không gán trạng thái `TargetMemoryStore.BOTH`. Trong thực tế chạy benchmark chính (Dev `182`, Cut 1 `1.782`, Cut 2 `400`), do nhánh Macro-Routing của `C6` kích hoạt $0/1.782$ câu và các ca còn lại đi vào kho `EPISODIC`, số lượng tóm tắt ngữ nghĩa được truy xuất ở benchmark chính là `semantic_gists_retrieved = 0`. Vì vậy, đóng góp thực nghiệm chính trên benchmark của TLCN phản ánh trực tiếp hiệu năng của **Retrieval Gating trên Episodic Memory**; vai trò hợp nhất tri thức liên phiên của tầng Semantic chưa được phát huy trong cấu hình đánh giá chuẩn.

2. **Confounder trong thiết kế ma trận ablation và tính đa biến của `C9`:**
   Do thiếu cấu hình tách biến `C4 + Adaptive-k (K_min=3)`, phần tiết kiệm token và suy giảm độ chính xác của `C5` so với `C2`/`C4` chịu tác động đồng thời từ hai yếu tố (`68,80%` mức giảm prompt tokens trên Lát cắt 1 và `56,22%` trên Lát cắt 2 đến từ cắt đuôi hậu truy xuất; phần còn lại đến từ Gating `SKIP`). Tương tự, `C9` thay đổi 4 biến đồng thời so với `C5` (`N: 5→20`, `K_min: 3→6`, cắt 1 lượt thay vì *Double-Truncation*, và `num_ctx: 2048→4096`) nên là kiểm chứng trọn gói (*bundled evaluation*) từ Dev `B1.5`; đồng thời `C3` có sự sai khác tham số `c3_alpha` giữa Lát cắt 1 (`0,85`) và Lát cắt 2 (`0,80`), và nhật ký `stage_c_run1_results.jsonl` không lưu cột `episodes_retrieved` cho `C3`.

3. **Phạm vi kiểm định Proxy Judge và kết quả z-test offline (`audit_draft_v2_forensics.py`):**
   Để khắc phục giới hạn hạn mức API Google Direct, `LLM Judge` sử dụng kết hợp Google Direct và Proxy (`api.shopaikey.com`). Kiểm định *Two-proportion z-test* thực hiện trên từng cấu hình có đủ 2 nguồn cho thấy không có khác biệt có ý nghĩa thống kê nội bộ từng cấu hình (`C3` Cut 1: $z = -1,7928, p = 0,0730$; `C5` Cut 1: $z = -0,8358, p = 0,4033$; `C6` Cut 1: $z = -0,7457, p = 0,4558$; `C9` live: $z = -0,5982, p = 0,5497$; từng cấu hình `C1–C6` Cut 2: $p \in [0,2229; 0,9494]$). Tuy nhiên, cần minh bạch rằng: (a) **`C4` Lát cắt 1 dùng `100%` Proxy (`1.782/1.782`) nên không có đối chứng trực tiếp**; và (b) **khi gộp toàn bộ `2.400` lượt của Lát cắt 2** (`1.173` Direct vs `1.227` Proxy), z-test cho $z = -3,2268, p = 0,0013$ do **Nghịch lý Simpson** (lệch phân bổ cấu hình `C1` Acc ~4% thiên về Direct `300/400` trong khi `C3/C4` Acc 31–36% thiên về Proxy `376–385/400`), kèm độ nghiêng dương nhẹ `1,5–5,6%` ở một số cấu hình nhỏ. Ngoài ra ghi nhận lỗi biên CoT preamble `0,09%` (đã xử lý bằng retry) và bất định API `0,95%` (`2/210`) tại $T = 0,0$. Trọng tài Tầng 2 (`TA-ARE`) luôn dùng `100%` Google Direct (`0%` Proxy).

4. **Biến nhiễu lệch ngôn ngữ tồn dư tại Prompt `TA-ARE` Tầng 2 và thiên lệch `YES`:**
   Mặc dù Generator đã chuẩn hóa `100%` tiếng Anh, prompt `build_ta_are_prompt()` ở Phụ lục A.1 vẫn dùng chỉ dẫn và 4-shot tiếng Việt cho câu hỏi đầu vào tiếng Anh (*residual cross-lingual confounder*), đo thực tế tốn `345,20` tokens/lượt trên Lát cắt 1 và `472,58–472,72` tokens/lượt trên Lát cắt 2. Khung prompt này có thể góp phần vào tỷ lệ phán quyết `YES` rất cao (`94,29%` / `97,67%`) và `8` ca *False Negative* tại Tầng 2.

5. **Giới hạn của mô hình sinh cục bộ, công cụ nhúng và cấu hình `num_ctx`:**
   Toàn bộ câu trả lời trên benchmark được sinh bởi mô hình mã nguồn mở cục bộ `gemma2:9b` ($T = 0,0$, `num_ctx = 6144` cho `C1`, `num_ctx = 2048` cho `C2–C6`, và `num_ctx = 4096` cho `B1/B1.5/B2/C9`) kết hợp bộ nhúng `all-MiniLM-L6-v2`, bị chặn bởi *Bi-encoder Ranking Trap* trên các nhóm suy luận khó (*Cat 1 Multi-hop*, *Cat 2 Temporal*, *knowledge-update*).

6. **Giả định ánh xạ dữ liệu `LoCoMo Cat 3 = SKIP` và phạm vi `C9`:**
   Việc gán `LoCoMo Cat 3` thành `SKIP` là lựa chọn thiết kế xấp xỉ; Lát cắt 2 dừng ở `400` câu LongMemEval Factual, và `C9` mới được đánh giá 1 lần trên Lát cắt 1 ($N = 1.782$), **chưa chạy trên Lát cắt 2**.

7. **Bảo toàn lỗi *Double-Truncation* trong mã nguồn lõi và tác động thật lên `C5/C6`:**
   Cặp tệp đóng băng (`dual_memory_agent.py` + `retrieval_gating.py`) gọi `truncate_adaptive_k` hai lần liên tiếp, hạ **`130/1.562 (8,32%)`** lượt `RETRIEVE` trên Lát cắt 1 (và `10/162 = 6,17%` trên Dev) từ `4` xuống `3`, làm toàn bộ `C5/C6 (N=5, K_min=3)` thực tế **thoái hóa thành Fixed Top-3**. Mã nguồn lõi không bị sửa đổi để bảo toàn tính tái lập của bảng `C1–C6`, còn các thí nghiệm mới (`B1`, `B1.5`, `B2`, `C9`) chạy qua hàm cắt một lượt cô lập trong `scratch/`.

---

## 3. Hướng phát triển (dành cho giai đoạn Khóa luận Tốt nghiệp)

Trên cơ sở tách bạch rõ phạm vi TLCN (Retrieval Gating) và các hướng mở rộng đã xác định, giai đoạn tiếp theo hướng tới các nâng cấp sau:

1. **Kích hoạt đọc song song `TargetMemoryStore.BOTH` có kiểm soát:**
   Thiết kế lại cơ chế hợp nhất ngữ cảnh (*Hybrid Context Fusion*) giữa `Episodic Store` và `Semantic Store`, thay thế điều kiện kích hoạt dựa trên từ khóa cứng của `C6` bằng cơ chế phân bổ ngân sách token động giữa bằng chứng chi tiết và tóm tắt ngữ nghĩa.
2. **Nâng cấp bộ truy xuất giải quyết nút thắt *Bi-encoder*:**
   Thử nghiệm kết hợp tìm kiếm lai (*Hybrid Retrieval*: BM25 + Dense Embedding) và mô hình xếp hạng lại (*Cross-Encoder Reranker*) hoặc trích xuất đồ thị thực thể thời gian (*Temporal Entity Graph*) để xử lý trực tiếp nhóm yếu `Cat 1 Multi-hop` và `Cat 2 Temporal`.
3. **Hợp nhất và khử trùng lặp tri thức ở tầng Semantic Memory:**
   Mở rộng `SemanticMemory` từ tóm tắt theo lô định kỳ sang cơ chế hợp nhất tri thức (*Memory Consolidation*), giải quyết xung đột thông tin khi sở thích hoặc sự kiện của người dùng thay đổi theo thời gian (*Belief Revision* / *Temporal Update*).
4. **Chuẩn hóa đa ngữ cho Tầng 2, tách biến ablation và thay thế Proxy Judge:**
   Chuẩn hóa 100% tiếng Anh cho prompt trọng tài `TA-ARE`, bổ sung baseline đối chứng tách biến `C4 + Adaptive-k (K_min=3)` và cấu hình hạ ngưỡng tĩnh `C4 (θ = 0,44)`, sử dụng một mô hình giám khảo mở nhất quán, đồng thời mở rộng đánh giá `C9` lên Lát cắt 2 và các mô hình LLM thế hệ mới hơn.

---

# TÀI LIỆU THAM KHẢO

[1] N. F. Liu, K. Lin, J. Hewitt, A. Paranjape, M. Bevilacqua, F. Petroni, and P. Liang, “Lost in the Middle: How Language Models Use Long Contexts,” *Trans. Assoc. Comput. Linguist. (TACL)*, 2024, arXiv:2307.03172.

[2] P. Du, “Memory for Autonomous LLM Agents: Mechanisms, Evaluation, and Emerging Frontiers,” Hong Kong Research Institute of Technology, 2026.

[3] J. L. McClelland, B. L. McNaughton, and R. C. O’Reilly, “Why there are complementary learning systems in the hippocampus and neocortex: Insights from the successes and failures of connectionist models of learning and memory,” *Psychol. Rev.*, vol. 102, no. 3, pp. 419–457, 1995, doi: 10.1037/0033-295X.102.3.419.

[4] R. C. O’Reilly, R. Bhattacharyya, M. D. Howard, and N. Ketz, “Complementary Learning Systems,” *Cogn. Sci.*, vol. 35, no. 5, pp. 904–928, 2011, doi: 10.1111/j.1551-6709.2011.01214.x.

[5] K. Ahn, “HEMA: A Hippocampus-Inspired Extended Memory Architecture for Long-Context AI Conversations,” 2025, arXiv:2504.16754.

[6] P. Mody, M. Panchal, R. Kar, K. Bhowmick, and R. Karani, “CraniMem: Cranial Inspired Gated and Bounded Memory for Agentic Systems,” in *Proc. ICLR*, 2026, arXiv:2603.15642.

[7] D. Kerestecioglu, A. Robsky, C. Vasters, A. Sharma, and Y. Kesselman, “Human-Inspired Memory Architecture for LLM Agents,” Microsoft, 2026, arXiv:2605.08538.

[8] M. Lu *et al.*, “Choosing How to Remember: Adaptive Memory Structures for LLM Agents,” 2026, arXiv:2602.14038.

[9] A. Asai, Z. Wu, Y. Wang, A. Sil, and H. Hajishirzi, “Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection,” in *Proc. ICLR*, 2024, arXiv:2310.11511.

[10] Z. Jiang *et al.*, “Active Retrieval Augmented Generation,” in *Proc. EMNLP*, Dec. 2023, pp. 7969–7992, arXiv:2305.06983.

[11] S. Jeong, J. Baek, S. Cho, S. J. Hwang, and J. C. Park, “Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models through Question Complexity,” in *Proc. NAACL*, 2024, arXiv:2403.14403.

[12] L. Chen, M. Zaharia, and J. Zou, “FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance,” Stanford Univ., 2023.

[13] S. Badshah, A. Emami, and H. Sajjad, “Judge, Retrieve, or Abstain: Uncertainty-Guarded LLM Judging with Provable Risk Guarantees,” in *Proc. COLM*, 2026, arXiv:2608.17994.

[14] C. K. Sah, L. Zhang, and X. Lian, “Beyond Self-Knowledge: Propagating Uncertainty Across Reasoning and Retrieval in LLMs,” Beihang Univ., 2026, arXiv:2607.25600.

[15] M. Lin *et al.*, “Uncertainty Quantification for LLM Agents: A Taxonomy, an Evaluation Protocol, and an Empirical Study,” Trinity College Dublin & UTHealth Houston, 2026.

[16] N. M. Loghmani, “Semantic Entanglement in Vector-Based Retrieval: A Formal Framework and Context-Conditioned Disentanglement Pipeline for Agentic RAG Systems,” Salesforce & Syracuse Univ., 2026.

[17] S. Roychowdhury *et al.*, “Investigating Distributions of Telecom Adapted Sentence Embeddings for Document Retrieval,” Ericsson R&D, Jun. 2025, arXiv:2406.12336v3.

[18] J. Holdcroft, A. Abdallah, and A. Jatowt, “The Magnitude Mirage: Rethinking Confidence for Reasoning-Intensive Retrieval,” UNSW Sydney & Univ. of Innsbruck, 2026, arXiv:2609.15578.

[19] C. Taguchi, S. Maekawa, and N. Bhutani, “Efficient Context Selection for Long-Context QA: No Tuning, No Iteration, Just Adaptive-k,” in *Proc. EMNLP*, 2025, arXiv:2506.08479.

[20] J. Derehag, C. Calva, and T. Ghiurau, “SmartSearch: How Ranking Beats Structure for Conversational Memory Retrieval,” 2026, arXiv:2603.15599.

[21] G. Bonifazi *et al.*, “Efficient Retrieval-Augmented Generation via Token Co-occurrence Graphs,” Università Politecnica delle Marche, Jun. 2026, arXiv:2606.30093v1.

[22] A. Holtzman, J. Buys, L. Du, M. Forbes, and Y. Choi, “The Curious Case of Neural Text Degeneration,” in *Proc. ICLR*, 2020, arXiv:1904.09751v2.

[23] Z. Zhang, M. Fang, and L. Chen, “RetrievalQA: Assessing Adaptive Retrieval-Augmented Generation for Short-form Open-Domain Question Answering,” in *Proc. Findings of ACL*, 2024, arXiv:2402.16457.

[24] A. Maharana, D.-H. Lee, S. Tulyakov, M. Bansal, F. Barbieri, and Y. Fang, “Evaluating Very Long-Term Conversational Memory of LLM Agents,” in *Proc. ACL*, 2024, arXiv:2402.17753.

[25] D. Wu, H. Wang, W. Yu, Y. Zhang, K.-W. Chang, and D. Yu, “LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory,” in *Proc. ICLR*, 2025, arXiv:2410.10813.

[26] M. Kim, A. Kundu, H.-B. Kim, R. Dixit, and M. Cho, “EpiCache: Episodic KV Cache Management for Long Conversational Question Answering,” Apple & Hanyang Univ., 2025/2026, arXiv:2509.17396.

[27] R. Dror, G. Baumer, S. Shlomov, and R. Reichart, “The Hitchhiker’s Guide to Testing Statistical Significance in Natural Language Processing,” in *Proc. ACL*, 2018, pp. 1383–1392, doi: 10.18653/v1/P18-1128.

---

# PHỤ LỤC

## Phụ lục A. Nguyên văn các câu lệnh (Prompts) dùng trong thực nghiệm

Theo yêu cầu khả năng tái lập (Mục 6 Quy tắc nghiên cứu), toàn bộ prompt sử dụng cho Trọng tài Tầng 2 (`TA-ARE`), Giám khảo chấm điểm (`LLM Judge`) và Mô hình sinh (`Generator`) được trích nguyên văn từ mã nguồn đang đóng băng.

### A.1. Prompt Trọng tài Tầng 2 (`TA-ARE 4-Shot Balanced ICL`)

- **Nguồn mã lệnh:** `retrieval_gating.py`, hàm `build_ta_are_prompt()` (dòng 298–340).
- **Tham số gọi API:** `gemini-3.5-flash-lite` (Google Direct, 0% Proxy), `temperature = 0.0`, phiên bản đóng băng Stage C / V3.

```text
Bạn là Trọng tài Kiểm soát Truy xuất Ký ức (Retrieval Gating Arbitrator) cho AI Agent.
Nhiệm vụ: Quyết định xem câu hỏi hiện tại có cần truy xuất thông tin từ bộ nhớ dài hạn để trả lời hay không.

[BỐI CẢNH THỜI GIAN VÀ NGỮ CẢNH GẦN]
- Ngày hiện tại: {date_str}
- Chủ đề hội thoại gần nhất: {gist_str}

[VÍ DỤ MẪU MINH HỌA - 4-SHOT ICL CÂN BẰNG]
Ví dụ 1:
Ngữ cảnh: Người dùng đang lập kế hoạch học tập.
Câu hỏi: "Tôi đã nói tôi muốn thi chứng chỉ gì vào tháng sau?"
Quyết định: YES (Cần truy xuất chi tiết cá nhân đã nêu trong quá khứ)

Ví dụ 2:
Ngữ cảnh: Đang thảo luận về lập trình Python.
Câu hỏi: "Giải thích cơ chế List Comprehension hoạt động như thế nào?"
Quyết định: NO (Tri thức phổ quát trong mô hình, không cần bộ nhớ dài hạn)

Ví dụ 3:
Ngữ cảnh: Đang trao đổi công việc hằng ngày.
Câu hỏi: "Hôm qua tôi có dặn bạn nhắc tôi gửi email cho ai không?"
Quyết định: YES (Ràng buộc thời gian và sự kiện cụ thể trong lịch sử)

Ví dụ 4:
Ngữ cảnh: Đang bàn về một kế hoạch du lịch vừa gợi ý.
Câu hỏi: "Ý tưởng đó rất tuyệt! Bạn hãy giải thích chi tiết hơn về địa điểm số 2."
Quyết định: NO (Phản hồi cục bộ nối tiếp ngữ cảnh tức thời, không cần truy xuất lại)

[CÂU HỎI CẦN PHÁN XỬ]
Câu hỏi: "{query}"

Chỉ đưa ra duy nhất một từ: [YES] nếu cần truy xuất bộ nhớ dài hạn, hoặc [NO] nếu không cần.
Quyết định:
```

### A.2. Prompt Giám khảo đánh giá độ chính xác (`PROMPT_JUDGE_V1`)

- **Nguồn mã lệnh:** `qa_evaluator.py`, hằng số `PROMPT_JUDGE_V1` (dòng 28–48).
- **Tham số gọi API:** `gemini-3.5-flash-lite`, `temperature = 0.0`.

```text
You are an expert impartial judge evaluating conversational question answering accuracy for AI memory agents.

TASK:
Given a user question, the ground truth answer, and the model's predicted answer, decide whether the predicted answer is FACTUALLY CORRECT.

EVALUATION CRITERIA:
1. Semantic Correctness: The prediction is correct if it conveys the essential factual information required by the question and matches the meaning of the ground truth, even if phrasing or wording differs.
2. Specific Details: Numeric values, dates, entity names, and key attributes must match the ground truth.
3. Refusal & Abstention:
   - For adversarial, false-premise, or unmentioned questions (where the ground truth indicates "None", "Not mentioned", or that the event never occurred):
   - The prediction is considered CORRECT if and only if it correctly identifies that the information was not mentioned, refuses to answer, or explicitly rejects the false premise.
   - The prediction is INCORRECT if it hallucinates an answer or agrees with the false premise.

INPUT:
[QUESTION]: {question}
[GROUND TRUTH]: {ground_truth}
[MODEL PREDICTION]: {prediction}

OUTPUT FORMAT:
Respond with ONLY a single word: "YES" if correct, or "NO" if incorrect. Do not include any extra text.
```

### A.3. Prompt Mô hình sinh câu trả lời (`Generator English Prompt`)

- **Nguồn mã lệnh:** `dual_memory_agent.py`, phương thức `DualMemoryAgent.step()` (dòng 873–879).
- **Tham số gọi mô hình:** `gemma2:9b` qua Ollama cục bộ, `num_ctx = 6144` (`C1`), `2048` (`C2–C6`), `4096` (`B1/B1.5/B2/C9`), `temperature = 0.0`, `seed = 42`.

```text
[SYSTEM PROMPT]
You are an AI assistant with access to conversational long-term memory. Answer the user's question accurately and concisely based on the provided context. Always respond strictly in English. If the context does not contain the answer, or if the question has a false premise, state clearly that it is not mentioned.

[USER PROMPT]
Reference Context:
{bounded_context}

Question: {user_query}
Answer:
```

---

## Phụ lục B. Tóm tắt Bảng truy vết cơ sở khoa học (43 dòng — `BANG_TRUY_VET_CO_SO.md`)

Toàn bộ các quyết định thiết kế, phương pháp đo lường và hiệu chỉnh thực nghiệm trong TLCN đều được đối chiếu với nguồn học thuật hoặc bằng chứng thực đo trong tệp nguồn chân lý duy nhất `BANG_TRUY_VET_CO_SO.md` (đánh số `Dòng 1` đến `Dòng 43`; lưu ý mục `Dòng 18` xuất hiện tại hai tiểu mục riêng về `prune_before_timestamp` trong SSOT và được gộp gọn thành 1 dòng `18` tại đây để tránh trùng lặp, giữ nguyên đánh số `19–43`). Các nguồn chưa đọc toàn văn (như `BalanceRAG`, `Haystack TopPSampler`, `Jev-Mem`) không được đưa vào danh mục trích dẫn chính `[1]–[27]`.

| Dòng | Nội dung quyết định thiết kế / thực nghiệm | Cơ sở học thuật hoặc bằng chứng thực đo | Trạng thái xác minh |
|---|---|---|---|
| 1 | Cổng cosine rồi LLM xử lý vùng điểm thấp | *CraniMem* [6] (`arXiv:2603.15642`) | Đã đọc toàn văn (Điều chỉnh) |
| 2 | Cấu trúc hai ngưỡng hiệu chuẩn chung (Mode 1 / Mode 2 / Abstain) | *Judge, Retrieve, or Abstain* [13] (`arXiv:2608.17994`) | Đã đọc toàn văn (Tương tự; `BalanceRAG` loại khỏi TLTK) |
| 3 | Nguyên lý Cascade (rẻ trước, đắt sau) | *FrugalGPT* [12] | Đã đọc toàn văn (Tương tự) |
| 4 | Không dùng ngưỡng cố định; hiệu chuẩn và đóng băng trên Dev | *FluxMem* [8], *Beyond Self-Knowledge* [14], *Loghmani* [16], *Roychowdhury et al.* [17] | Đã đọc toàn văn (Kế thừa quy trình) |
| 5 | Baseline "Luôn truy xuất Top-K", metric `P@5`, `R@50` | *HEMA* [5] (`arXiv:2504.16754`) | Đã đọc toàn văn (Dùng nguyên bản) |
| 6 | Quy trình thống kê lặp, KTC 95%, kiểm định ghép cặp | *HEMA* [5] | Đã đọc toàn văn (Kế thừa phương pháp) |
| 7 | *Time Decay* và *Retention Policy* cho Semantic Store | *HEMA* [5] & *Kerestecioglu et al.* [7] (`arXiv:2605.08538`) | Đã đọc toàn văn (Điều chỉnh / Heuristic) |
| 8 | Semantic Memory tóm tắt định kỳ theo lô | *HEMA* [5] & *Kerestecioglu et al.* [7] (`arXiv:2605.08538`) | Đã đọc toàn văn (Kế thừa rút gọn) |
| 9 | Baseline đối chứng mạnh (luôn truy xuất + ngưỡng điểm) | *SmartSearch* [20] (`arXiv:2603.15599`) | Đã đọc toàn văn (Strong Baseline) |
| 10 | Cảnh báo lệch hiệu chuẩn điểm tuyệt đối & giải pháp *Score Gap* | *The Magnitude Mirage* [18] (`arXiv:2609.15578`) | Đã đọc toàn văn (Kế thừa trực tiếp) |
| 11 | Giải thuật cắt số đoạn $k$ thích ứng một lượt (*Adaptive-k*) | *Adaptive-k* [19] (`arXiv:2506.08479`) | Đã đọc toàn văn (Kế thừa cho Bước B4) |
| 12 | Benchmark chính: *LongMemEval* (*LongMemEval-S*) | *Wu et al.* [25] (`ICLR 2025`, `arXiv:2410.10813`) | Đã đọc toàn văn (Dùng nguyên bản) |
| 13 | Benchmark chính: *LoCoMo* | *Maharana et al.* [24] (`ACL 2024`, `arXiv:2402.17753`) | Đã đọc toàn văn (Dùng nguyên bản) |
| 14 | Thiết kế Prompt Trọng tài Tầng 2 & cảnh báo Prompt thô | *RetrievalQA* [23] (`arXiv:2402.16457`) | Đã đọc toàn văn (Kế thừa kỹ thuật) |
| 15 | Cảnh báo hiện tượng tăng điểm ảo trên nhóm Adversarial | *EpiCache* [26] (`arXiv:2509.17396`) | Đã đọc toàn văn (Phương pháp đánh giá) |
| 16 | Chu trình *Write–Manage–Read* và hạn chế RAG cổ điển | *Du (2026)* [2] | Đã đọc toàn văn (Khung định vị vĩ mô) |
| 17 | Định lượng độ bất định (UQ) và liên hệ Routing – Memory | *Lin et al.* [15] | Đã đọc toàn văn (Cơ sở lý luận UQ) |
| 18 | Chính sách cắt tỉa *Episodic Store* theo mốc thời gian (`prune_before_timestamp`) *(gộp 2 mục trùng Dòng 18 trong SSOT)* | *HEMA* [5] & *Kerestecioglu et al.* [7] | Đã đọc toàn văn nguồn gián tiếp (Heuristic, chưa đưa vào ablation) |
| 19 | Ánh xạ 5 phân loại tác vụ *LoCoMo* sang nhãn `RETRIEVE / SKIP` | *LoCoMo* [24] | Đã đọc toàn văn nguồn gián tiếp (Thiết kế riêng của đề tài) |
| 20 | Phân biệt Biến thể V1 (*Strict SKIP*) vs V2 (*Macro Routing*) | Thực nghiệm thăm dò nội bộ ($N=600$, `conv-47..50`) | Đã xác minh nội bộ (Phát hiện giới hạn benchmark) |
| 21 | Chuyển đổi model API sang thế hệ `gemini-3.5-flash-lite` | Kiểm chứng endpoint `v1beta/models` ngày 16/10/2026 | Đã kiểm chứng thực tế |
| 22 | Chuẩn ngân sách Prompt danh nghĩa ($3.500$ tok) & thực đo | *HEMA* [5] & *LoCoMo* [24] | Đã kiểm chứng thực tế |
| 23 | Ép tiếng Anh trong Generator, loại *Language Priming Confounder* | Thực nghiệm Giai đoạn B ($1.200$ bản ghi) | Đã xác minh nội bộ |
| 24 | Chuyển Generator sang `gemma2:9b` (Ollama Local) cho Giai đoạn C | Ràng buộc chi phí API; cố định `num_ctx=6144` (`C1`), `2048` (`C2–C6`), `4096` (`B1–B2, C9`), `T=0.0` | Heuristic thực nghiệm có kiểm chứng |
| 25 | Ước lượng biến thiên bằng *Cluster Bootstrap* thay chạy lặp | *Dror et al.* [27] (`ACL 2018`, DOI `10.18653/v1/P18-1128`) | Đã xác minh |
| 26 | Dùng tạm Proxy cho Judge; kiểm định *Two-proportion z-test* | `compare_c3_judge_sources.py` & `audit_draft_v2_forensics.py` | Đã kiểm toán offline đủ Cut 1/Cut 2/`C9` |
| 27 | Quy ước báo cáo chính thức dùng *Cluster Bootstrap Mean ± 95% CI* | *Dror et al.* [27] + log đối chiếu nội bộ | Đã xác minh |
| 28 | Giá trị Gating 2 tầng & xử lý *Magnitude Mirage* tại Tầng 2 (`N=210` & `N=198`) | Log Lát cắt 1 (`C5-v2` vs `C4`: $p=0,00001$; bản cũ `C5-v1`: $p=0,02263$) | Đã xác minh (`audit_draft_v2_forensics.py`) |
| 29 | Bổ sung sàn $K_{\min} = 3$ cho *Adaptive-k* trong bối cảnh hẹp | Sweep trên Dev $N = 182$ (`dev_kmin_sweep_summary.json`) | Đã xác minh trên Dev |
| 30 | Phạm vi Lát cắt 2 (*LongMemEval Factual OOD*, $N=400$, `197.352` traces) | *LongMemEval* [25] (`ICLR 2025`) | Đã nghiệm thu chính thức 100% (`2.400` lượt chạy) |
| 31 | Quyết định dừng, không triển khai cấu hình `C7-Jev` | Đánh giá giới hạn kiến trúc & phạm vi TLCN | Đã chốt dừng (không đưa `Jev-Mem` vào TLTK) |
| 32 | Thuyết Hệ thống Học tập Bổ sung (*CLS Theory*) | *McClelland et al.* [3] & *O'Reilly et al.* [4] | Đã đọc toàn văn (Nền tảng nhận thức) |
| 33 | Hiện tượng suy thoái chú ý trong ngữ cảnh dài (*Lost in the Middle*) | *Liu et al.* [1] (`TACL 2024`, `arXiv:2307.03172`) | Đã đọc toàn văn (Cơ sở giải thích) |
| 34 | Cơ chế tự phản ánh kiểm soát truy xuất thích ứng (*Self-RAG*) | *Asai et al.* [9] (`ICLR 2024`, `arXiv:2310.11511`) | Đã đọc toàn văn (Đối sánh học thuật) |
| 35 | Cơ chế truy xuất chủ động dự đoán tương lai (*FLARE*) | *Jiang et al.* [10] (`EMNLP 2023`, `arXiv:2305.06983`) | Đã đọc toàn văn (Đối sánh học thuật) |
| 36 | Điều phối truy xuất theo độ phức tạp câu hỏi (*Adaptive-RAG*) | *Jeong et al.* [11] (`NAACL 2024`, `arXiv:2403.14403`) | Đã đọc toàn văn (Đối sánh học thuật) |
| 37 | Ngưỡng tích lũy khối lượng điểm số (*Cumulative Threshold*) | *TIGRAG* [21] (`arXiv:2606.30093v1`, Eq 3.9) | Đã đọc toàn văn (Tương tự; `Haystack` loại trừ) |
| 38 | Nguồn gốc khái niệm ngưỡng tích lũy xác suất (*Nucleus Sampling*) | *Holtzman et al.* [22] (`ICLR 2020`, `arXiv:1904.09751v2`) | Đã đọc toàn văn (Nguồn gốc khái niệm) |
| 39 | Đồng bộ Bước B4 (`top_k_epi=5, top_k_sem=2`) & lỗi *Double-Truncation* | Kiểm toán mã nguồn `dual_memory_agent.py` & `retrieval_gating.py` | Đã xác minh thực tế qua dry-run |
| 40 | Thí nghiệm `B1`: Quét độ sâu pool $N \in \{10, 15, 20\}$ với `K_min=1` | Giả thuyết cần kiểm chứng trên Dev ($N=182$) | Đã kiểm chứng (`b1_pool_depth_sweep_summary.json`) |
| 41 | Thí nghiệm `B1.5`: Quét sàn $K_{\min} \in \{6..10\}$ tại $N = 20$ | Giả thuyết cần kiểm chứng trên Dev ($N=182$) | Đã kiểm chứng (`b1_5_kmin_floor_sweep_summary.json`) |
| 42 | Thí nghiệm `B2`: Đối chứng *Cumulative Threshold* vs `K_min` floor | Kiểm chứng công thức Eq (3.9) *TIGRAG* [21] trên Dev | Đã kiểm chứng: **Không cải thiện vượt `K_min` floor** |
| 43 | Kiểm chứng đóng băng 1 lần duy nhất `C9` ($K_{\min}=6, N=20$) trên Cut 1 | Chốt từ Dev `B1.5` (`K_min*=6`), chạy trên `N=1.782` | Đã kiểm chứng Test Cut 1: **Đóng gap Acc, mất lợi thế token** |

---

## Phụ lục C. Danh mục mã nguồn, kịch bản chạy và tệp nhật ký tái lập

| Thành phần | Tệp mã nguồn / Kịch bản | Tệp dữ liệu / Nhật ký đầu ra tương ứng |
|---|---|---|
| Lõi Gating & Semantic | `retrieval_gating.py`, `semantic_memory.py`, `dual_memory_agent.py`, `qa_evaluator.py` | Kiểm thử cách ly `scratch/test_t4_eval_mode_isolation.py`, cấu hình `data/frozen_parameters.json` |
| Chuẩn bị dữ liệu & Probe | `scratch/prepare_dev_182_benchmark.py`, `scratch/prepare_cut1_questions.py`, `scratch/prepare_cut2_questions.py` | `data/benchmark_dev_182_questions.json`, `data/stage_c_cut1_questions.json`, `data/stage_c_cut2_questions.json`, ChromaDB stores (`benchmark_dev_store`, Cut 1 `5.094 + 49.386` traces, Cut 2 `197.352` traces, `benchmark_semantic_store` 43 gists) |
| Lát cắt 1 (`C1–C6`) & Thống kê | `scratch/run_full_c5_c6_v2_pipeline.py`, `scratch/run_judge_c5_c6_v2_and_report.py`, `scratch/run_full_cut1_mcnemar_and_bootstrap.py`, `scratch/compare_c3_judge_sources.py`, `scratch/run_mcnemar_analysis_batch1.py` | `data/FINAL_RESULTS_SUMMARY.md`, `data/stage_c_run1_results.jsonl`, `data/stage_c_run2_results.jsonl`, `data/stage_c_judge_sanity_check_sheet.md`, `data/c5_tier2_skip_cases_for_error_analysis.json` |
| Lát cắt 2 OOD (`C1–C6`) | `scratch/run_stage_c_cut2_generator.py`, `scratch/run_judge_cut2.py`, `scratch/synthesize_stage_c_cut2_final.py` | `data/stage_c_cut2_results.jsonl`, `data/FINAL_RESULTS_SUMMARY.md` |
| Chiến dịch Dev (`B1, B1.5, B2`) | `scratch/run_b1_pool_depth_sweep.py`, `scratch/run_b1_5_kmin_floor_sweep.py`, `scratch/run_b2_cumulative_threshold.py` | `data/b1_pool_depth_sweep_summary.json`, `data/b1_5_kmin_floor_sweep_summary.json`, `data/b2_cumulative_threshold_summary.json` |
| Thực nghiệm đóng băng `C9` | `scratch/run_c9_cut1_official.py` | `data/stage_c_c9_cut1_results.jsonl`, `data/stage_c_c9_cut1_summary.json` |
| Hồ sơ SSOT & Kiểm toán | `QUY_TAC_NGHIEN_CUU_AGENT.md`, `NGU_CANH_DU_AN.md`, `KIEN_TRUC_V3_VA_CO_SO.md`, `BANG_TRUY_VET_CO_SO.md`, `NHAT_KY_HOAT_DONG.md`, `scratch/audit_draft_v2_forensics.py` | Toàn bộ bản thảo `draft_v2/00..99` |

---

> **[PHIẾU TỰ PHẢN BIỆN & KIỂM TOÁN DÀNH CHO TÁC GIẢ — XÓA TRƯỚC KHI XUẤT BẢN FINAL]**
>
> ### A. Adversarial Stress-Test (Câu hỏi xoáy từ Hội đồng)
> 1. **Câu hỏi 1:** *"Tác giả thừa nhận rằng ở benchmark chính không truy xuất tóm tắt ngữ nghĩa nào (`semantic_gists_retrieved = 0`), đồng thời các cấu hình gating tiết kiệm token lại thua độ chính xác tuyệt đối so với `C2`/`C3`/`C4`. Vậy giá trị cốt lõi còn lại của đề tài là gì?"*
>    - **Hướng trả lời trung thực:** Đề tài chứng minh định lượng vùng đánh đổi Pareto của Retrieval Gating 2 tầng (`C5`/`C6` giảm mạnh chi phí prompt token), chỉ ra chính xác nguyên nhân thất bại của nhánh vĩ mô `C6` ($0\%$ kích hoạt trên benchmark thật) và nút thắt *Bi-encoder* qua chuỗi chẩn đoán `B1–B1.5–B2–C9`, giúp định hướng rõ ràng phần cần giải quyết ở giai đoạn KLTN thay vì theo đuổi tinh chỉnh ngưỡng cắt đuôi.
> 2. **Câu hỏi 2:** *"Việc sử dụng Proxy Judge trên các đợt chạy và thiên lệch `YES` (`94,29%`) của Tầng 2 có làm sai lệch kết luận so sánh không?"*
>    - **Hướng trả lời trung thực:** Đề tài đã kiểm toán offline z-test cho toàn bộ các cấu hình có đủ 2 nguồn: từng cấu hình (`C3/C5/C6/C9` Cut 1 và từng `C1–C6` Cut 2) đều $p \ge 0,0730$; `C4` Cut 1 dùng `100%` Proxy nên ghi thẳng không có đối chứng nội bộ, và gộp toàn Cut 2 có $p = 0,0013$ do Nghịch lý Simpson. Riêng Tầng 2 (`TA-ARE`) dùng `100%` Google Direct và thừa nhận thẳng thiên lệch `YES` (`94,29%`/`97,67%`) cùng *confounder* lệch ngôn ngữ Việt–Anh trong Mục 2 (`Limitations`).
>
> ### B. Claim-to-Evidence Audit
> | Luận điểm chính trong Chương | Bằng chứng trực tiếp | Nhãn | Nguy cơ suy diễn cần tránh |
> |---|---|---|---|
> | `C5`/`C6` nằm trên Pareto frontier ở Lát cắt 1 nhưng thua `Acc` tuyệt đối | `data/FINAL_RESULTS_SUMMARY.md`, bảng Lát cắt 1 | (a) Đã kiểm chứng | Không khẳng định "tốt hơn toàn diện" |
> | `C6` Macro-Routing kích hoạt $0/1.782$; sai khác `0,95%` Tầng 2 do API non-determinism | Phiên 20 `NHAT_KY_HOAT_DONG.md`, log Lát cắt 1 | (a) Đã kiểm chứng | Không gán sai cho cơ chế định tuyến |
> | `B2` Cumulative Threshold không vượt `K_min` floor ở cùng mức token | `data/b2_cumulative_threshold_summary.json` | (a) Đã kiểm chứng | Giới hạn kết luận trong tập Dev $182$ câu |
> | `C9` đạt Bootstrap `41,43% ± 1,48%` (`41,47%` Direct) trên Lát cắt 1 | `data/stage_c_c9_cut1_summary.json` | (a) Đã kiểm chứng | Không suy diễn kết quả của `C9` sang Lát cắt 2 |
> | `semantic_gists_retrieved = 0` trên Dev/Cut 1/Cut 2 | `retrieval_gating.py:evaluate()` + log chạy | (a) Đã kiểm chứng | Không tuyên bố tầng Semantic đóng góp trực tiếp vào `Acc` benchmark chính |
>
> ### C. Giả định ẩn & Điều kiện gãy
> - Giả định `LoCoMo Cat 3 = SKIP` và sự phụ thuộc của ngưỡng $\tau_{\text{low}}, \tau_{\text{high}}$ vào phân phối cosine của `all-MiniLM-L6-v2` trên từng miền dữ liệu (đã bộc lộ rõ khi chuyển từ Cut 1 sang Cut 2).
> - Hệ thống gãy hoặc đạt hiệu quả biên kém khi gặp câu hỏi suy luận đa bước (`Cat 1`) hoặc ràng buộc thời gian (`Cat 2`), hoặc khi nới `K_min` quá cao gây nhiễu cho `Cat 5` trên `gemma2:9b`.
>
> ### D. Checklist chốt mục
> - [x] Đối chiếu đầy đủ RQ1–RQ4 khớp câu chữ & thứ tự với `01_phan_hanh_chinh_va_mo_dau.md`, không tô hồng.
> - [x] Khai báo rõ đủ 7 giới hạn (`Proxy Judge` kèm z-test offline, `semantic_gists_retrieved = 0`, confounder `SKIP` vs `Adaptive-k`, đa biến `C9`, lệch ngôn ngữ `TA-ARE`, `Double-Truncation` `8,32%`/`6,17%`, `num_ctx` theo từng nhóm).
> - [x] Danh mục TLTK chuẩn IEEE `[1]–[27]` liên tục, loại bỏ hoàn toàn các nguồn chưa đọc toàn văn (`BalanceRAG`, `Haystack TopPSampler`, `Jev-Mem`).
> - [x] Hoàn thiện bảng 43 dòng Phụ lục B (Dòng 4 `[8],[14],[16],[17]`, Dòng 7 `[5],[7]`, gộp gọn `Dòng 18`) và kiểm tra khớp script/log Phụ lục C qua bước hậu kiểm tự động.
