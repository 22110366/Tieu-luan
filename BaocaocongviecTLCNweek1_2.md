**CHƯƠNG 1. BÁO CÁO TỔNG QUAN LÝ THUYẾT VÀ THIẾT KẾ RÚT GỌN SEMANTIC MEMORY**

**1.1. Đặt vấn đề và tổng quan lý thuyết nền tảng**

**1.1.1. Bài toán bộ nhớ dài hạn trong AI Agent**

Trong bối cảnh các tác tử thông minh (AI Agent) dựa trên mô hình ngôn ngữ lớn (LLM) ngày càng được triển khai trong các quy trình dài hạn — từ hỗ trợ khách hàng, quản lý dự án đến trợ lý cá nhân hoạt động liên tục trong nhiều ngày, nhiều tuần — nhu cầu về một hệ thống ghi nhớ ngoài cửa sổ ngữ cảnh (context window) trở nên cấp thiết. Một tác tử không có bộ nhớ dài hạn buộc phải xử lý mỗi tương tác như một phiên độc lập, dẫn đến việc mất hoàn toàn ngữ cảnh đã thiết lập giữa các phiên, người dùng phải lặp lại thông tin và tác tử không thể học hỏi từ lịch sử tương tác.

Tuy nhiên, việc tích lũy thông tin một cách thụ động cũng không giải quyết được vấn đề. Khi lượng hồi thoại lưu trữ tăng lên, hai vấn đề then chốt xuất hiện: **(i) chi phí và độ trễ** khi đưa toàn bộ lịch sử vào prompt tăng phi tuyến; và **(ii) hiện tượng quên thảm họa (catastrophic forgetting)** — thông tin mới ghi đè, làm suy giảm tri thức đã học trước đó. Chính hai thách thức này dẫn em đến câu hỏi nghiên cứu của đề tài: _liệu có thể mượn nguyên lý sinh học từ khoa học thần kinh để thiết kế một kiến trúc bộ nhớ vừa linh hoạt (học nhanh sự kiện mới), vừa bền vững (củng cố tri thức dài hạn) cho AI Agent?_

**1.1.2. Lý thuyết Hệ thống học tập bổ sung (Complementary Learning Systems — CLS)**

Nền tảng lý thuyết của đề tài là mô hình **Complementary Learning Systems (CLS)** được McClelland, McNaughton và O'Reilly đề xuất năm 1995. Điểm cốt lõi của CLS là giải thích tại sao não bộ động vật có vú cần **hai hệ thống học tập tách biệt về cấu trúc**, thay vì một hệ thống duy nhất:

- **Hippocampus — hệ thống học nhanh:** cho phép mã hóa các sự kiện mới chỉ sau một lần trải nghiệm (one-shot learning). Các biểu diễn ở đây là **thưa (sparse), tách biệt tối đa (pattern separation)** — hai sự kiện tương tự nhau vẫn được mã hóa bởi các tập neuron gần như không chồng lấp, nhờ đó tránh xung đột ghi (interference) giữa ký ức mới và ký ức cũ.
- **Neocortex — hệ thống học chậm:** học dần qua nhiều lần lặp lại, trích xuất **cấu trúc thống kê, khái niệm tổng quát (semantic knowledge)** từ hàng loạt trải nghiệm riêng lẻ. Các biểu diễn ở đây là **phân tán, chồng lấp (overlapping)** — chính đặc điểm này cho phép hệ thống tổng quát hóa và suy luận.

Lập luận then chốt của McClelland et al. (1995) chỉ ra một **nghịch lý thiết kế**: nếu chỉ dùng biểu diễn chồng lấp (như Neocortex), việc học tuần tự sẽ gây quên thảm họa — học trải nghiệm mới ghi đè các trọng số cũ; nhưng nếu chỉ dùng biểu diễn tách biệt (như Hippocampus), hệ thống sẽ chỉ là một "máy ghi nhớ máy móc" (như trường hợp người mắc chứng savant tự kỷ được McClelland (2000) mô tả), không tổng quát hóa được. Hai hệ thống **bổ sung lẫn nhau**: Hippocampus ghi nhanh từng sự kiện, sau đó — qua cơ chế "phát lại" (replay, đặc biệt trong giấc ngủ — như phát hiện của Wilson & McNaughton, 1994) — luyện lại Neocortex bằng cách xen kẽ (interleaving) các trải nghiệm cũ và mới, giúp Neocortex tích hợp tri thức mới mà không phá hủy tri thức cũ. Các mô hình PDP (Parallel Distributed Processing) về sau đã xác nhận nguyên lý này, và nghiên cứu điện sinh lý cũng ủng hộ: ký ức gần dễ bị tổn thương bởi tổn thương Hippocampus, còn ký ức xa — đã được củng cố vào Neocortex — thì tương đối được bảo toàn (retrograde gradient).

Trong bài toán AI Agent, tương ứng trực tiếp của mô hình CLS là:

**Table**

| **Hệ thống sinh học**       | **Vai trò**                                     | **Tương ứng trong AI Agent**                                             |
| --------------------------- | ----------------------------------------------- | ------------------------------------------------------------------------ |
| Hippocampus                 | Học nhanh, sự kiện riêng lẻ, pattern separation | **Episodic Memory**: lưu từng lượt tương tác/sự kiện dưới dạng embedding |
| Neocortex                   | Học chậm, tri thức tổng quát, tích hợp          | **Semantic Memory**: tầng tri thức đã tổng hợp, củng cố theo thời gian   |
| Replay trong giấc ngủ       | Củng cố, xen kẽ học lại                         | **Consolidation pipeline**: xử lý định kỳ theo lô (batch)                |
| Suy giảm/tranh chấp ghi nhớ | Quên                                            | **Forgetting**: time decay, pruning thông tin ít giá trị                 |

**1.1.3. Cơ chế Hebbian Learning**

Bên cạnh CLS, cơ chế **Hebbian Learning** (Hebb, 1949) cung cấp nền tảng vi mô cho việc hình thành ký ức. Nguyên lý được tóm gọn thành câu nổi tiếng: _"Neurons that fire together, wire together"_ — khi một neuron A lặp lại việc tham gia kích hoạt neuron B, quá trình trao đổi chất/growth tại synapse giữa chúng làm hiệu quả kích hoạt của A lên B tăng lên (Hebb mô tả là sự hình thành/phát triển synaptic knobs, tương ứng với giảm "điện trở synapse" trong lý thuyết kết nối của ông).

Ý nghĩa đối với đề tài của em là hai mặt:

1. **Cơ sở cho độ đo mức độ quan trọng (importance):** tần suất đồng xuất hiện và đồng kích hoạt là chỉ báo tự nhiên của giá trị ký ức. Các hệ thống agent memory hiện đại như Human-Inspired Memory Architecture (2026) vẫn dùng "frequency" — trực tiếp lấy cảm hứng từ Hebbian learning — làm một trong các yếu tố chấm điểm giữ lại ký ức (cùng recency, Bayesian surprise, salience, reward outcome).
2. **Giải thích sự suy giảm theo thời gian:** ký ức không được kích hoạt lại sẽ dần suy yếu — cơ sở sinh học cho chiến lược **time decay** mà em áp dụng ở tầng Semantic Memory phiên bản rút gọn.

**1.1.4. Hạn chế của các phương pháp hiện tại**

Qua khảo sát, em nhận thấy ba hướng tiếp cận phổ biến hiện nay đều tồn tại điểm yếu cấu trúc:

- **(a) Full-context / Context window:** dựa vào cửa sổ ngữ cảnh ngày càng dài (hàng trăm nghìn đến triệu token). Hạn chế: chi phí token tăng tuyến tính theo độ dài lịch sử, độ trễ tăng, và — quan trọng hơn — _chi phí tăng mà trí tuệ không tăng theo_: tác tử vẫn không phân biệt được thông tin quan trọng và nhiễu, không biết quên, không biết ưu tiên. Các nghiên cứu thực nghiệm cũng cho thấy độ chính xác truy xuất suy giảm đáng kể khi phải nhồi nhét ngữ cảnh thô (ví dụ mô hình thô chỉ còn ~20% recall ở hội thoại 500 lượt trong HEMA, 2025).
- **(b) RAG đơn tầng (single-store RAG):** lưu toàn bộ lịch sử dưới dạng embedding vào một vector store duy nhất, truy xuất theo cosine similarity. Hạn chế: **thiếu khả năng tổng hợp dài hạn** — mọi thông tin dù đã lặp lại, đã lỗi thời hay đã được xác nhận vẫn nằm nguyên dạng rời rạc, không có tầng tri thức đã củng cố; đồng thời hầu hết hệ thống **truy xuất mặc định ở mọi bước** (retrieve at every turn), gây lãng phí token và độ trễ ngay cả khi câu hỏi hiện tại hoàn toàn không cần bộ nhớ dài hạn (ví dụ câu hỏi chào hỏi, câu hỏi chỉ liên quan ngữ cảnh gần).
- **(c) Tóm tắt tuần tự (rolling summarization):** nén lịch sử thành tóm tắt cập nhật dần. Hạn chế: **lỗi tích lũy (compounding error)** — sai lệch ở lần tóm tắt thứ nhất bị kế thừa và khuếch đại qua hàng trăm lượt, chi tiết cụ thể bị pha loãng dần. HEMA (2025) cho thấy tầng Compact Memory (tóm tắt một câu) kết hợp Vector Memory hoạt động hiệu quả hơn hẳn summarization-only, nhưng vẫn là kiến trúc đơn giản chưa có cơ chế gating.

Ba hướng trên cho thấy: vấn đề không chỉ là _lưu gì_ mà còn là **_khi nào_ cần dùng bộ nhớ** và **_làm sao_ tổng hợp tri thức theo thời gian** — đúng với tinh thần của lý thuyết CLS.

**1.2. Khảo sát các công trình liên quan (2024–2026)**

**1.2.1. HippoRAG — đánh chỉ mục kiểu hippocampus (NeurIPS 2024)**

**HippoRAG** (Jimenez Gutierrez et al., 2024) là công trình tiên phong mở đường cho việc ứng dụng trực tiếp nguyên lý Hippocampus vào bộ nhớ LLM. Ý tưởng cốt lõi: thay vì chỉ lưu embedding phẳng, HippoRAG xây dựng **chỉ mục đồ thị kiểu hippocampus** — các thực thể (người, địa điểm, tổ chức...) được trích xuất bằng LLM và liên kết thành **knowledge graph**; việc truy xuất được mô phỏng theo cơ chế **pattern completion** của Hippocampus bằng thuật toán **Personalized PageRank** lan truyền trên đồ thị từ các nút kích hoạt bởi truy vấn. Điều này cho phép truy xuất đa bước (multi-hop) — ví dụ truy vấn hai chặng vượt qua giới hạn của cosine similarity đơn thuần.

**Nhận xét:** HippoRAG chứng minh lợi ích rõ rệt của cấu trúc đồ thị cho truy xuất dài hạn (cải thiện đáng kể trên các benchmark long-horizon QA), nhưng hệ thống **truy xuất mặc định ở mọi lượt** và chưa phân tách rõ tầng học nhanh/học chậm theo nghĩa CLS đầy đủ — đồ thị vừa đóng vai trò chỉ mục vừa đóng vai trò kho tri thức, chưa có cơ chế củng cố/quên theo chu kỳ.

**1.2.2. HEMA — kiến trúc bộ nhớ kép cho hội thoại dài (2025)**

**HEMA** (Ahn, 2025) là một trong những công trình gần nhất với định hướng dual-memory của em. Kiến trúc gồm hai kho tách biệt:

- **Compact Memory:** một câu tóm tắt liên tục cập nhật, giữ "bức tranh tổng thể" của hội thoại (vai trò gần với neocortical gist). Mỗi 100 lượt áp dụng cơ chế **summary-of-summaries** để chống trôi tóm tắt và nở kích thước.
- **Vector Memory:** kho episodic gồm các chunk embedding (sentence-transformer, lưu trên FAISS IVF), truy xuất bằng cosine similarity khi cần nhớ chi tiết nguyên văn.

Kết quả báo cáo: nâng độ chính xác trả lời câu hỏi dài hạn từ 41% lên 87%; P@5 ≥ 0.80 và R@50 ≥ 0.74 với 10K chunk; cơ chế **semantic forgetting** (cắt tỉa theo tuổi và mức độ quan trọng) giảm 34% độ trễ truy xuất với chênh lệch recall < 2 điểm phần trăm.

**Nhận xét:** HEMA xác nhận tính khả thi của phân tách gist/detail (semantic/episodic) — cũng là một phát biểu mềm của nguyên lý CLS. Tuy nhiên, Compact Memory của HEMA là tóm tắt tuyến tính tuần tự (mỗi lượt gọi summarizer với tóm tắt trước đó), chưa có **giai đoạn củng cố theo lô độc lập**, và quan trọng nhất: **không có cơ chế quyết định khi nào cần truy xuất** — Vector Memory được gọi ngầm định ở mọi lượt hội thoại.

**1.2.3. Human-Inspired Memory Architecture (Microsoft, 2026)**

Công trình này là đại diện tiên tiến nhất về mức độ "bám sinh học". Hệ thống ánh xạ **sáu cơ chế thần kinh** sang kiến trúc bộ nhớ agent:

1. **Consolidation theo pha ngủ:** xử lý hàng loạt định kỳ (~6 giờ), chấm điểm quan trọng theo 5 yếu tố (recency 0.25, frequency 0.25, Bayesian surprise 0.20, entity salience 0.15, outcome 0.15), **khử trùng lặp (dedup) thay vì tóm tắt hợp nhất** — điểm được ablation chứng minh là then chốt.
2. **Quên thích ứng:** decay hàm mũ (λ = 0.001, half-life ≈ 29 ngày) kết hợp quên dựa tranh chấp ghi nhớ (retroactive/proactive interference).
3. **Trưởng thành ký ức (engram maturation):** ký ức semantic mới bắt đầu ở trạng thái "silent" (activation ≈ 0), trưởng thành theo hàm sigmoid sau ~1 tuần.
4. **Tái củng cố (reconsolidation):** ký ức được truy xuất sẽ ở trạng thái dễ sửa đổi trong cửa sổ ~60 phút, cho phép cập nhật thông tin mâu thuẫn.
5. **Knowledge graph** cho semantic memory (mô phỏng mạng semantic).
6. **Hybrid multi-cue retrieval:** kết hợp episodic (vector + bộ lọc thời gian) và semantic (graph traversal — GraphRAG).

Kết quả: trên bộ dữ liệu VSCode (13K issues, 120K sự kiện), consolidation + forgetting đạt **97.2% retention precision với giảm 58% dung lượng lưu trữ** (+21.8 điểm phần trăm so với baseline giữ tất cả); trên LongMemEval M-tier (~475 phiên), pipeline đạt tương đương raw RAG ở ngân sách 200K token (70.1% vs 71.2%, CI chồng lấp).

**Nhận xét:** Công trình này chứng minh bộ đôi consolidation + forgetting là "động cơ chính" của chất lượng, và — rất đáng chú ý cho đề tài của em — họ **chủ động _hạn chế_ tóm tắt hợp nhất**: ablation cho thấy aggressive consolidation (gộp cụm bằng tóm tắt) phá hủy chi tiết cần cho QA (accuracy tụt từ ~77% xuống ~48%), trong khi **dedup-based consolidation thì an toàn**. Đây là bằng chứng thực nghiệm ủng hộ trực tiếp quyết định của em về việc rút gọn Semantic Memory trong phạm vi TLCN (mục 1.3.3).

**1.2.4. Bảng so sánh tổng hợp**

**Table**

| **Tiêu chí**                              | **HippoRAG (2024)**                       | **HEMA (2025)**         | **Human-Inspired (Microsoft, 2026)**                               | **Đề tài của em (TLCN)**                              |
| ----------------------------------------- | ----------------------------------------- | ----------------------- | ------------------------------------------------------------------ | ----------------------------------------------------- |
| Nền tảng sinh học                         | Hippocampal indexing (pattern completion) | Hippocampus (gợi ý)     | CLS đầy đủ: consolidation, forgetting, maturation, reconsolidation | CLS (McClelland et al., 1995) + Hebbian               |
| Phân tách Episodic/Semantic               | Không rõ (đồ thị thống nhất)              | Có (Compact + Vector)   | Có (vector store + knowledge graph)                                | **Có (Episodic + Semantic rút gọn)**                  |
| Consolidation theo lô                     | Không                                     | Không (tóm tắt tuần tự) | Có (sleep-phase, dedup)                                            | **Có (batch summarization đơn giản + time decay)**    |
| Hợp nhất/khử trùng lặp tri thức LLM       | Trích xuất đồ thị                         | Không                   | Dedup (có kiểm soát)                                               | **Chưa cài đặt (hướng mở rộng)**                      |
| Retrieval gating                          | Không                                     | Không                   | Không (truy xuất theo tầng TTL)                                    | **Có — trọng tâm đề tài (rule-based + LLM fallback)** |
| Đánh giá chi phí token/latency của gating | —                                         | —                       | —                                                                  | **Trọng tâm ablation**                                |
| Benchmark                                 | Multi-hop QA                              | Long-form QA, 500 lượt  | VSCode, LongMemEval                                                | LongMemEval / LoCoMo                                  |

**1.2.5. Khoảng trống nghiên cứu (Research Gap)**

Từ bảng so sánh, khoảng trống nghiên cứu mà đề tài hướng tới được phát biểu rõ:

**Các công trình 2024–2026 chủ yếu tập trung vào _cấu trúc lưu trữ và củng cố_ (store/consolidate), trong khi cơ chế _agent tự quyết định khi nào cần truy xuất bộ nhớ dài hạn_ (Retrieval Gating) — cùng với việc đánh giá có kiểm soát chi phí token và độ trễ phát sinh từ gating — vẫn chưa được khảo sát chặt chẽ. Hầu hết hệ thống hiện tại truy xuất mặc định ở mọi bước, dù câu hỏi hiện tại không liên quan bộ nhớ dài hạn.**

Có thể lập luận thêm từ góc độ sinh học: trong hệ thần kinh, việc kích hoạt ký ức dài hạn cũng chịu sự **kiểm soát có chọn lọc** (attentional gating — chính CraniMem, ICLR 2026, dùng hình ảnh "cranial gate" với RAS/cortex gate hai tầng để lọc nhiễu trước khi vào bộ nhớ, và ghi nhận noise drop chỉ 0.011–0.015 so với 0.027–0.160 của RAG thường). Tuy nhiên CraniMem dùng gating ở khâu **ghi (write-path)**, còn đóng góp của em nằm ở khâu **đọc (read-path)**: quyết định có truy xuất hay không trước mỗi lượt tạo câu trả lời. Hai hướng này bổ sung nhau và cùng chỉ ra rằng "gating" là chiều thiết kế còn bỏ ngỏ của các kiến trúc dual-memory hiện nay.

**1.3. Thiết kế kiến trúc tổng quan hệ thống Dual-Memory (phiên bản rút gọn cho TLCN)**

**1.3.1. Nguyên tắc thiết kế**

Kiến trúc của em tuân theo bốn nguyên tắc:

1. **Bám nguyên lý CLS:** tách biệt học nhanh (Episodic) và học chậm (Semantic), với quá trình củng cố định kỳ chuyển dữ liệu từ tầng nhanh sang tầng chậm.
2. **Rút gọn có chủ đích:** trong phạm vi một học kỳ, Semantic Memory chỉ cài đặt ở mức **tóm tắt định kỳ theo lô + suy giảm theo thời gian**; cơ chế hợp nhất/khử trùng lặp tri thức bằng LLM (consolidation đầy đủ) được _lược bỏ có kiểm soát_ — quyết định này không chỉ do giới hạn thời gian mà còn có cơ sở thực nghiệm (mục 1.2.3: tổng hợp tích cực dễ gây mất chi tiết; và consolidation LLM có nguy cơ ảo giác khi "bịa" mối liên hệ giữa các sự kiện).
3. **Trọng tâm đóng góp tập trung:** module được đầu tư làm kỹ nhất là **Retrieval Gating**, nơi chứa điểm mới và khả thi của đề tài.
4. **Đo lường song song:** mọi thiết kế đều gắn với độ đo định lượng (retrieval precision/recall, QA accuracy, latency, token cost) để ablation có ý nghĩa.

**1.3.2. Thành phần 1 — Episodic Memory (Tầng Hippocampus)**

- **Chức năng:** ghi lại trung thực từng lượt tương tác/sự kiện mới ngay khi xảy ra, tương ứng đặc tính one-shot learning của Hippocampus.
- **Cài đặt dự kiến:** Vector Database (**Chroma** hoặc **FAISS**). Mỗi sự kiện được lưu gồm: (i) embedding (mô hình embedding có sẵn qua API, ví dụ text-embedding-3); (ii) văn bản gốc; (iii) metadata: timestamp, session_id, turn_id.
- **Đặc điểm:** biểu diễn thưa, tách biệt giữa các sự kiện (đúng pattern separation) — không gộp, không sửa, đảm bảo độ trung thực cao cho truy xuất ngắn hạn.

**1.3.3. Thành phần 2 — Semantic Memory (Tầng Neocortex, bản rút gọn)**

- **Chức năng (phạm vi TLCN):** giữ "bức tranh tổng quát" của hội thoại thay vì toàn bộ chi tiết.
- **Cơ chế cài đặt:**
  1. **Tóm tắt định kỳ theo lô (batch summarization):** sau mỗi N phiên (hoặc mỗi K lượt), hệ thống lấy một lô sự kiện từ Episodic Memory, gọi LLM tạo bản tóm tắt cấp phiên/cấp chủ đề, lưu vào Semantic Memory kèm thời gian tạo.
  2. **Suy giảm theo thời gian (time decay):** mỗi entry semantic có điểm mức độ quan trọng suy giảm theo hàm mũ theo tuổi và tần suất truy cập — cảm hứng trực tiếp từ đường cong quên Ebbinghaus và nguyên lý Hebbian (ký ức không được kích hoạt lại sẽ suy yếu); entry dưới ngưỡng sẽ bị loại bỏ (pruning), kiểm soát dung lượng tầng semantic.
- **Phạm vi _chưa_ cài đặt (lý do và hướng mở rộng):** em **chưa** triển khai cơ chế **hợp nhất/khử trùng lặp tri thức phức tạp bằng LLM** (ví dụ: hợp nhất hai tri thức "anh Long thích cà phê sữa đá" và "Long uống cà phê sữa đá mỗi sáng" thành một entry duy nhất có cập nhật; phát hiện mâu thuẫn và giải quyết; cập nhật tri thức kiểu knowledge graph). Quyết định này dựa trên hai lập luận:
  1. **Rủi ro ảo giác (hallucination):** bước hợp nhất tri thức bằng LLM đòi hỏi mô hình _suy luận ra_ mối liên hệ giữa các sự kiện — hoạt động có xác suất sinh thông tin sai cao nhất trong toàn pipeline; một lỗi ở bước này sẽ bị ghi vĩnh viễn vào tầng "tri thức đã củng cố" và lan sang mọi câu trả lời sau đó (lỗi có tính hệ thống), thay vì lỗi cục bộ như retrieval sai.
  2. **Căn cứ thực nghiệm từ related work:** Microsoft (2026) cho thấy consolidation kiểu "tóm tắt/gộp cụm tích cực" phá hủy chi tiết cần thiết cho QA (accuracy giảm ~29 điểm phần trăm), trong khi chiến lược an toàn là dedup có kiểm soát — vốn là hướng cần kỹ thuật tinh chỉnh đáng kể mới đạt độ tin cậy tốt.

Phần này được xác định là **hướng mở rộng cho bài báo khoa học và Khóa luận tốt nghiệp (KLTN)**, với tên đề tài mở rộng đã thống nhất: _"Nghiên cứu và phát triển kiến trúc bộ nhớ kép tích hợp cơ chế kiểm soát truy xuất (Retrieval Gating) cho AI Agent dựa trên lý thuyết hệ thống học tập bổ sung"_.

**1.3.4. Thành phần 3 — Retrieval Gating Module (trọng tâm và đóng góp chính của TLCN)**

Đây là module trả lời câu hỏi: _"Lượt tương tác hiện tại có cần đến bộ nhớ dài hạn không?"_ Thiết kế hai tầng nhằm cân bằng giữa độ chính xác và chi phí:

- **Tầng 1 — Lọc nhanh rule-based (chi phí ≈ 0 token LLM):** tính độ tương đồng cosine giữa embedding của truy vấn hiện tại với (i) nội dung Semantic Memory và (ii) các candidate từ Episodic Memory (hoặc kiểm tra tín hiệu đơn giản như loại câu hỏi, sự xuất hiện thực thể lạ). Ba miền quyết định:
  - sim ≥ τ_high → **retrieve**: truy xuất và đưa vào context (trường hợp rõ ràng liên quan bộ nhớ).
  - sim ≤ τ_low → **skip**: không truy xuất, trả lời chỉ với ngữ cảnh gần (trường hợp rõ ràng không liên quan — chào hỏi, hỏi vừa xảy ra...).
  - τ_low < sim < τ_high (**near-threshold, trường hợp mơ hồ**) → chuyển tầng 2.
- **Tầng 2 — LLM fallback (phán đoán bằng trọng tài LLM):** chỉ với các trường hợp mơ hồ, gọi một lượt LLM với prompt ngắn đánh giá: "thông tin này có cần bộ nhớ dài hạn để trả lời không?" kèm top-k candidate để quyết định retrieve/skip và chọn nguồn (Episodic hay Semantic).

**Vì sao thiết kế này tối ưu chi phí:** LLM chỉ được gọi trên tập con near-threshold, được kỳ vọng chiếm tỷ lệ nhỏ (tham khảo CraniMem, 2026: ngưỡng tương tự giúp loại bỏ phần lớn nhiễu ở write-path). Điều này biến chi phí gating từ _O(mọi lượt)_ thành _O(lượt mơ hồ)_, và tạo ra **điểm trade-off tinh chỉnh được** bằng cách dịch (τ_low, τ_high): dãi càng hẹp → LLM fallback càng ít → token/latency càng thấp nhưng rủi ro quyết định sai tăng. Việc đo lường đường cong trade-off này là một phần của ablation.

**1.3.5. Sơ đồ kiến trúc tổng quan**

**plain**

┌─────────────────────────────────────────────────────┐

│ DUAL-MEMORY ARCHITECTURE │

└─────────────────────────────────────────────────────┘

USER TURN LLM RESPONSE

│ ▲

▼ │

┌──────────────────┐ ┌──────────────────────────────────────────────┐

│ RETRIEVAL GATING │ │ LLM (API, frozen) │

│ MODULE │───►│ nhận: \[ngữ cảnh gần\] + \[memory nếu gated-in\] │

│ (trọng tâm TLCN) │ └──────────────────────────────────────────────┘

└───────┬──────────┘

│ quyết định retrieve/skip + chọn nguồn

▼

┌─────────────────────────────────────────────────────────────────────────┐

│ TẦNG BỘ NHỚ KÉP (CLS) │

│ │

│ ┌──────────────────────────┐ consolidation định kỳ (theo lô) │

│ │ EPISODIC MEMORY │ ───────────────────────────────────────┐ │

│ │ "Hippocampus" │ │ │

│ │ • Vector DB (Chroma/ │ ┌──────────────────────────────┐ │ │

│ │ FAISS) │ │ SEMANTIC MEMORY (rút gọn) │ ◄───┘ │

│ │ • Sự kiện/thông tin mới │ │ "Neocortex" │ │

│ │ nguyên văn + embedding│ │ • Tóm tắt theo lô (LLM) │ │

│ │ • Metadata: timestamp, │ │ • Time decay + pruning │ │

│ │ session_id, turn_id │ │ • Chưa có: hợp nhất/khử │ │

│ │ • Truy xuất: cosine sim │ │ trùng lặp tri thức (KLTN) │ │

│ └──────────────────────────┘ └──────────────────────────────┘ │

└─────────────────────────────────────────────────────────────────────────┘

GATING DETAIL (2 tầng):

sim(query, memory) ──► ≥ τ_high ──────────► RETRIEVE ngay (rule-based)

──► ≤ τ_low ──────────► SKIP (rule-based)

──► near-threshold ────► LLM FALLBACK phán đoát ──► RETRIEVE / SKIP

**1.3.6. Luồng xử lý dữ liệu tổng thể**

1. **Tiền xử lý:** phân đoạn hội thoại theo lượt/phiên → sinh embedding → ghi vào Episodic Memory kèm timestamp.
2. **Củng cố định kỳ (bản rút gọn):** mỗi N phiên → batch summarization bằng LLM → ghi Semantic Memory → áp time decay → pruning entry cũ ít giá trị.
3. **Vận hành mỗi lượt:** Gating Module chấm điểm → nếu cần, truy xuất song song Episodic (chi tiết gần) và Semantic (bức tranh dài hạn) → hợp nhất thành context block gọn → LLM sinh câu trả lời.
4. **Đánh giá:** ba cấu hình so sánh trên LongMemEval/LoCoMo — (a) full-context; (b) RAG đơn tầng (không phân tầng, không gating); (c) kiến trúc đề xuất — kèm ablation riêng cho Gating (có/không; rule-based thuần vs. rule + LLM fallback) và đo token/latency phát sinh.

**1.4. Tổng kết chương và hướng triển khai tiếp theo**

**1.4.1. Tóm tắt**

Chương này đã: (i) trình bày nền tảng lý thuyết CLS (McClelland et al., 1995) và Hebbian Learning (Hebb, 1949) — cơ sở sinh học cho kiến trúc bộ nhớ kép học nhanh/học chậm; (ii) khảo sát ba công trình tiên tiến 2024–2026 (HippoRAG, HEMA, Human-Inspired Memory Architecture) và chỉ ra khoảng trống nghiên cứu về Retrieval Gating cùng chi phí token/latency; (iii) đề xuất kiến trúc Dual-Memory rút gọn gồm Episodic Memory (vector DB), Semantic Memory bản đơn giản (batch summarization + time decay, _chưa_ hợp nhất tri thức để kiểm soát ảo giác LLM) và Retrieval Gating Module hai tầng (rule-based + LLM fallback) làm trọng tâm đóng góp.

Việc **rút gọn Semantic Memory là một quyết định thiết kế có chủ đích**, không đơn thuần là cắt giảm phạm vi: nó tập trung nguồn lực một học kỳ vào điểm đóng góp mới và khả thi nhất (gating), đồng thời tránh rủi ro ảo giác mang tính hệ thống của bước hợp nhất tri thức — rủi ro được chính các nghiên cứu gần nhất cảnh báo (consolidation tích cực phá hủy chi tiết; lỗi củng cố bị khuếch đại vĩnh viễn). Phiên bản rút gọn vẫn giữ đúng "xương sống" của CLS: phân tách hai tốc độ học + củng cố định kỳ + quên có chọn lọc, nên vẫn đủ sức kiểm chứng giả thuyết trung tâm của đề tài.

**1.4.2. Hướng triển khai các tuần tiếp theo**

Theo kế hoạch đã điều chỉnh với GVHD, sau chương lý thuyết và thiết kế này, em triển khai lần lượt:

- **Tuần 3–4:** xây dựng Episodic Memory (Chroma/FAISS) và pipeline ghi sự kiện kèm timestamp; chuẩn bị dữ liệu LongMemEval/LoCoMo.
- **Tuần 5–7:** trọng tâm — cài đặt Retrieval Gating Module (ngưỡng similarity, vùng near-threshold, LLM fallback) đồng thời hoàn thiện Semantic Memory bản rút gọn (batch summarization + time decay).
- **Tuần 8–9:** cài đặt baseline (full-context, RAG đơn tầng); đo và tinh chỉnh chi phí token/latency do gating sinh ra.
- **Tuần 10–11:** chạy thực nghiệm, ablation cho riêng gating, phân tích định tính các ca quyết định đúng/sai.
- **Tuần 12–13:** hoàn thiện báo cáo, ghi nhận rõ hướng mở rộng consolidation đầy đủ cho bài báo khoa học và KLTN.