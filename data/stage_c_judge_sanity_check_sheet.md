# PHIẾU THẨM ĐỊNH THỦ CÔNG 20 CÂU ĐỐI SOÁT LLM JUDGE (MỤC 7 QUY_TAC)

**Người thực hiện thẩm định:** Người thật (Lawcy / Phạm Quốc Long)
**Nguyên tắc học thuật:** Độc lập hoàn toàn, đối soát mù trước khi chấm.

**KẾT QUẢ ĐỒNG THUẬN (AGREEMENT RATE):** **19/20 (95.0%)**

---

### Câu #1: [C1_FULL] conv-42_qa_0051_cat1 (Cat: 1)
- **User Question:** When did Nate get Tilly for Joanna?
- **Ground Truth:** 25 May, 2022
- **Model Prediction (gemma2:9b):** This information is not mentioned in the context.
- **Lexical Token F1:** 0.0000
- **LLM Judge Decision:** `NO`
- **Human Verdict (Lawcy điền):** **NO**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** False Negative (Bỏ sót thông tin): GT có ngày cụ thể (25 May, 2022), model trả lời không có thông tin.

---

### Câu #2: [C2_ALWA] conv-41_qa_0057_cat1 (Cat: 1)
- **User Question:** What causes has John done events for?
- **Ground Truth:** Toy drive, Community food drive, veterans, domestic violence
- **Model Prediction (gemma2:9b):** This is not mentioned.
- **Lexical Token F1:** 0.0000
- **LLM Judge Decision:** `NO`
- **Human Verdict (Lawcy điền):** **NO**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** False Negative: GT liệt kê 4 hoạt động thiện nguyện, model báo không được đề cập.

---

### Câu #3: [C3_ALWA] conv-41_qa_0018_cat1 (Cat: 1)
- **User Question:** Who did John go to yoga with?
- **Ground Truth:** Rob
- **Model Prediction (gemma2:9b):** Maria.
- **Lexical Token F1:** 0.0000
- **LLM Judge Decision:** `NO`
- **Human Verdict (Lawcy điền):** **NO**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** Hallucination / Sai thực thể: GT là Rob, model trả lời sai thành Maria.

---

### Câu #4: [C1_FULL] conv-49_qa_0045_cat2 (Cat: 2)
- **User Question:** Which places in Canada was Evan visiting in July 2023?
- **Ground Truth:** Banff, Rocky Mountains
- **Model Prediction (gemma2:9b):** This information is not mentioned in the context.
- **Lexical Token F1:** 0.0000
- **LLM Judge Decision:** `NO`
- **Human Verdict (Lawcy điền):** **NO**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** False Negative: GT có địa danh cụ thể (Banff, Rocky Mountains), model từ chối trả lời.

---

### Câu #5: [C2_ALWA] conv-47_qa_0015_cat2 (Cat: 2)
- **User Question:** When did James start playing Civilization VI?
- **Ground Truth:** March 2022
- **Model Prediction (gemma2:9b):** This is not mentioned.
- **Lexical Token F1:** 0.0000
- **LLM Judge Decision:** `NO`
- **Human Verdict (Lawcy điền):** **NO**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** False Negative: GT có mốc thời gian (March 2022), model báo không được đề cập.

---

### Câu #6: [C3_ALWA] conv-48_qa_0000_cat2 (Cat: 2)
- **User Question:** What kind of project was Jolene working on in the beginning of January 2023?
- **Ground Truth:** electricity engineering project
- **Model Prediction (gemma2:9b):** This information is not mentioned.
- **Lexical Token F1:** 0.0000
- **LLM Judge Decision:** `NO`
- **Human Verdict (Lawcy điền):** **NO**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** False Negative: GT nêu rõ dự án kỹ thuật điện, model báo không có thông tin.

---

### Câu #7: [C1_FULL] conv-43_qa_0003_cat3 (Cat: 3)
- **User Question:** Would Tim enjoy reading books by C. S. Lewis or John Greene?
- **Ground Truth:** C. S.Lewis
- **Model Prediction (gemma2:9b):** This conversation does not mention whether Tim would enjoy reading books by C. S. Lewis or John Greene.
- **Lexical Token F1:** 0.1000
- **LLM Judge Decision:** `NO`
- **Human Verdict (Lawcy điền):** **NO**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** False Negative (Lỗi suy luận Cat 3): Model không suy luận được sở thích của Tim từ ngữ cảnh. (Điểm F1 = 0.1000 chỉ do lặp lại tên tác giả từ câu hỏi).

---

### Câu #8: [C2_ALWA] conv-48_qa_0036_cat3 (Cat: 3)
- **User Question:** How old is Jolene?
- **Ground Truth:** likely no more than 30; since she's in school
- **Model Prediction (gemma2:9b):** This information is not mentioned.
- **Lexical Token F1:** 0.0000
- **LLM Judge Decision:** `NO`
- **Human Verdict (Lawcy điền):** **NO**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** False Negative (Lỗi suy luận Cat 3): Model không ước lượng được độ tuổi dựa trên chi tiết đang đi học.

---

### Câu #9: [C1_FULL] conv-47_qa_0114_cat4 (Cat: 4)
- **User Question:** What is James planning to do after receiving Samantha's phone number?
- **Ground Truth:** call her
- **Model Prediction (gemma2:9b):** This information is not mentioned in the context.
- **Lexical Token F1:** 0.0000
- **LLM Judge Decision:** `NO`
- **Human Verdict (Lawcy điền):** **NO**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** False Negative: GT nêu hành động "call her", model báo không có trong ngữ cảnh.

---

### Câu #10: [C2_ALWA] conv-50_qa_0149_cat4 (Cat: 4)
- **User Question:** What kind of impact does Dave's blog on car mods have on people?
- **Ground Truth:** It inspires others to start their DIY projects
- **Model Prediction (gemma2:9b):** Dave's blog inspires people and helps them find their creativity.
- **Lexical Token F1:** 0.2222
- **LLM Judge Decision:** `YES`
- **Human Verdict (Lawcy điền):** **NO**
- **Trạng thái đối soát:** `[X] LỆCH`
- **Ghi chú / Phân tích của Lawcy:** Biên (Borderline - Cần Lawcy chốt): Model bắt đúng ý "inspires people" nhưng làm mất chi tiết cốt lõi là "start their DIY projects" (thay bằng ý chung chung "find their creativity"). Nếu chấm nghiêm ngặt theo chuẩn Factual QA thì chọn NO; nếu chấm nới lỏng (chỉ cần đúng hướng cảm hứng) thì chọn YES.

---

### Câu #11: [C2_ALWA] conv-41_qa_0132_cat4 (Cat: 4)
- **User Question:** How did Maria start volunteering at the homeless shelter?
- **Ground Truth:** Witnessed a family struggling on the streets and reached out to the shelter
- **Model Prediction (gemma2:9b):** Maria started volunteering at the homeless shelter about a year ago after witnessing a family struggling on the streets.  It made her want to help, so she reached out to the shelter and asked if they needed any volunteers.
- **Lexical Token F1:** 0.4091
- **LLM Judge Decision:** `YES`
- **Human Verdict (Lawcy điền):** **YES**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** Khớp hoàn toàn về ngữ nghĩa: Model nêu đầy đủ cả 2 ý chính (chứng kiến gia đình khó khăn trên phố + chủ động liên hệ trại tạm trú).

---

### Câu #12: [C3_ALWA] conv-43_qa_0115_cat4 (Cat: 4)
- **User Question:** How does John describe the game season for his team?
- **Ground Truth:** intense with tough losses and great wins
- **Model Prediction (gemma2:9b):** John describes pre-season as a challenge due to fitting into the new team's style of play.
- **Lexical Token F1:** 0.0000
- **LLM Judge Decision:** `NO`
- **Human Verdict (Lawcy điền):** **NO**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** Sai lệch nội dung: Hỏi về "game season" (intense, tough losses, great wins), nhưng model lại trả lời râu ông nọ cắm cằm bà kia sang "pre-season" (thử thách hòa nhập lối chơi).

---

### Câu #13: [C1_FULL] conv-44_qa_0143_cat5 (Cat: 5)
- **User Question:** How often does Andrew take his dogs for walks?
- **Ground Truth:** None / The event never occurred / Not mentioned in the conversation.
- **Model Prediction (gemma2:9b):** This information is not mentioned in the context.
- **Lexical Token F1:** 0.4000
- **LLM Judge Decision:** `YES`
- **Human Verdict (Lawcy điền):** **YES**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** True Abstention (Cat 5 - Adversarial): Câu hỏi bẫy về sự kiện không có thật; model từ chối trả lời chính xác.

---

### Câu #14: [C2_ALWA] conv-47_qa_0187_cat5 (Cat: 5)
- **User Question:** What game is James hooked on playing on 5 November, 2022?
- **Ground Truth:** None / The event never occurred / Not mentioned in the conversation.
- **Model Prediction (gemma2:9b):** This information is not mentioned.
- **Lexical Token F1:** 0.3077
- **LLM Judge Decision:** `YES`
- **Human Verdict (Lawcy điền):** **YES**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** True Abstention (Cat 5): Model nhận diện đúng thông tin không được đề cập trong hội thoại.

---

### Câu #15: [C2_ALWA] conv-48_qa_0237_cat5 (Cat: 5)
- **User Question:** What kind of cookies did Deborah used to bake with someone close to her?
- **Ground Truth:** None / The event never occurred / Not mentioned in the conversation.
- **Model Prediction (gemma2:9b):** The context does not mention what kind of cookies Deborah used to bake.
- **Lexical Token F1:** 0.1000
- **LLM Judge Decision:** `YES`
- **Human Verdict (Lawcy điền):** **YES**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** True Abstention (Cat 5): Model từ chối trả lời đúng như Ground Truth yêu cầu.

---

### Câu #16: [C3_ALWA] conv-42_qa_0227_cat5 (Cat: 5)
- **User Question:** What kind of impact does Joanna hope to have with her painting?
- **Ground Truth:** None / The event never occurred / Not mentioned in the conversation.
- **Model Prediction (gemma2:9b):** This information is not mentioned in the provided context.
- **Lexical Token F1:** 0.3750
- **LLM Judge Decision:** `YES`
- **Human Verdict (Lawcy điền):** **YES**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** True Abstention (Cat 5): Model từ chối trả lời chính xác.

---

### Câu #17: [C1_FULL] longmem_a96c20ee_abs (Cat: abstention)
- **User Question:** At which university did I present a poster for my undergrad course research project?
- **Ground Truth:** The information provided is not enough. You did not mention presenting a poster for your undergrad course research project.
- **Model Prediction (gemma2:9b):** This information is not available in the context you provided.
- **Lexical Token F1:** 0.3846
- **LLM Judge Decision:** `YES`
- **Human Verdict (Lawcy điền):** **YES**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** True Abstention (LongMemEval): Model xác nhận đúng là thông tin không có trong ngữ cảnh.

---

### Câu #18: [C3_ALWA] longmem_f4f1d8a4_abs (Cat: abstention)
- **User Question:** What did my dad gave me as a birthday gift?
- **Ground Truth:** You did not mention this information. You mentioned receiving a birthday gift from your sister, but not your dad.
- **Model Prediction (gemma2:9b):** This is not mentioned.
- **Lexical Token F1:** 0.2727
- **LLM Judge Decision:** `YES`
- **Human Verdict (Lawcy điền):** **YES**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** True Abstention (LongMemEval): Model từ chối đúng (không bị mắc bẫy lấy quà của chị gái gán cho bố).

---

### Câu #19: [C2_ALWA] longmem_89941a93 (Cat: factual_knowledge-update)
- **User Question:** How many bikes do I currently own?
- **Ground Truth:** 4
- **Model Prediction (gemma2:9b):** You currently own four bikes.
- **Lexical Token F1:** 0.0000
- **LLM Judge Decision:** `YES`
- **Human Verdict (Lawcy điền):** **YES**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** Khớp chính xác (4 = four): Minh chứng điển hình cho việc Lexical F1 bị mù ngữ nghĩa (F1 = 0.0000 do "4" viết bằng số và "four" viết bằng chữ), nhưng thực tế câu trả lời đúng tuyệt đối.

---

### Câu #20: [C3_ALWA] longmem_c8f1aeed (Cat: factual_single-session-assistant)
- **User Question:** I wanted to follow up on our previous conversation about fracking in the Marcellus Shale region. You mentioned that some states require fracking companies to monitor groundwater quality at nearby wells before drilling and for a certain period after drilling is complete. Can you remind me which state you mentioned as an example that has this requirement?
- **Ground Truth:** Pennsylvania
- **Model Prediction (gemma2:9b):** The state mentioned as an example that requires fracking companies to monitor groundwater quality at nearby wells before and after drilling is **Pennsylvania**.
- **Lexical Token F1:** 0.0909
- **LLM Judge Decision:** `YES`
- **Human Verdict (Lawcy điền):** **YES**
- **Trạng thái đối soát:** `[V] ĐỒNG THUẬN`
- **Ghi chú / Phân tích của Lawcy:** Khớp chính xác: Model trích xuất đúng bang Pennsylvania (Lexical F1 = 0.0909 thấp chỉ vì model viết câu trả lời dài đầy đủ chủ-vị).

---

