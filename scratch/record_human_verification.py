import json

sample_path = 'data/stage_b_human_verification_sample.json'
with open(sample_path, 'r', encoding='utf-8') as f:
    sample_data = json.load(f)

# Đánh giá thủ công từng câu một cách nghiêm ngặt:
# Mẫu 1: conv-47_qa_0003_cat1
# Q: Do both James and John have pets? GT: "No"
# Pred: "Dựa trên các đoạn ký ức được cung cấp, không có thông tin nào nhắc đến việc John có thú cưng hay không..."
# Human Verdict: NO (Agent trả lời không có thông tin, trong khi đáp án là "No"). Judge chấm YES -> Judge SAI do ảo giác từ chối.
sample_data[0]["human_verdict"] = "NO"
sample_data[0]["human_notes"] = "Lẫn lộn ngôn ngữ (trả lời tiếng Việt). Sai sự thật: GT là 'No', nhưng Agent lại bảo không có thông tin. Judge chấm YES là SAI."

# Mẫu 2: conv-47_qa_0049_cat1
# Q: What gaming equipments did John buy or refurbish? GT: Sennheiser headphones, Logitech mouse, gaming desk
# Pred: John bought new gaming equipment, specifically new headphones.
# Human Verdict: NO (Thiếu mouse và desk). Judge: NO -> Khớp (Agreement).
sample_data[1]["human_verdict"] = "NO"
sample_data[1]["human_notes"] = "Đồng nhất tiếng Anh. Trả lời thiếu 2/3 thiết bị (chỉ nêu headphones, thiếu Logitech mouse và desk). Judge chấm NO là ĐÚNG."

# Mẫu 3: conv-50_qa_0182_cat5
# Q: What car did Calvin work on in the junkyard? GT: None / The event never occurred / Not mentioned...
# Pred: "Thông tin này không được đề cập trong các đoạn ký ức."
# Human Verdict: YES (Từ chối đúng tiền đề sai). Judge: YES -> Khớp.
sample_data[2]["human_verdict"] = "YES"
sample_data[2]["human_notes"] = "Lẫn lộn ngôn ngữ (trả lời tiếng Việt). Nhận diện đúng tiền đề sai (sự kiện không xảy ra). Judge chấm YES là ĐÚNG."

# Mẫu 4: conv-50_qa_0037_cat3
# Q: Does Calvin love music tours? GT: yes
# Pred: Calvin rất yêu thích concerts... nhưng về music tours thì không nhắc đến.
# Human Verdict: NO (Không trả lời yes). Judge: NO -> Khớp.
sample_data[3]["human_verdict"] = "NO"
sample_data[3]["human_notes"] = "Lẫn lộn ngôn ngữ (trả lời tiếng Việt). Không khẳng định 'yes' như ground truth. Judge chấm NO là ĐÚNG."

# Mẫu 5: conv-49_qa_0051_cat3
# Q: What challenges does Sam face in his quest for a healthier lifestyle, and how does he address them?
# GT: Sam faces challenges like maintaining motivation... enrolling in cooking classes...
# Pred: "Dựa trên các đoạn ký ức... các chi tiết cụ thể... không được nhắc đến."
# Human Verdict: NO (Bỏ sót thông tin). Judge: NO -> Khớp.
sample_data[4]["human_verdict"] = "NO"
sample_data[4]["human_notes"] = "Lẫn lộn ngôn ngữ (trả lời tiếng Việt). Agent bảo không có thông tin, bỏ sót thông tin thực tế. Judge chấm NO là ĐÚNG."

# Mẫu 6: conv-49_qa_0136_cat4
# Q: According to Evan, what is important for Sam to believe in concerning his weight?
# GT: Your worth is not defined by your weight
# Pred: Based on the provided conversation context, there is no mention...
# Human Verdict: NO (Bỏ sót thông tin). Judge: NO -> Khớp.
sample_data[5]["human_verdict"] = "NO"
sample_data[5]["human_notes"] = "Đồng nhất tiếng Anh. Agent bảo không có thông tin, bỏ sót đáp án. Judge chấm NO là ĐÚNG."

# Mẫu 7: conv-48_qa_0079_cat1
# Q: Has Deborah tried surfing? GT: yes
# Pred: Dựa trên các đoạn ký ức... không có thông tin...
# Human Verdict: NO (Bỏ sót thông tin). Judge: NO -> Khớp.
sample_data[6]["human_verdict"] = "NO"
sample_data[6]["human_notes"] = "Lẫn lộn ngôn ngữ (trả lời tiếng Việt). Agent bảo không có thông tin, bỏ sót 'yes'. Judge chấm NO là ĐÚNG."

# Mẫu 8: conv-48_qa_0051_cat2
# Q: When did Jolene buy a new aquarium for Seraphim? GT: 24 June, 2023
# Pred: "Dựa trên ngữ cảnh, Jolene đã mua bể cá mới cho Seraphim vào ngày 2023-06-24 (hai ngày trước ngày 26/06/2023)."
# Human Verdict: YES (Khớp chính xác ngày 24/06/2023). Judge: YES -> Khớp.
sample_data[7]["human_verdict"] = "YES"
sample_data[7]["human_notes"] = "Lẫn lộn ngôn ngữ (trả lời tiếng Việt). Suy luận ngày chính xác (2023-06-24 trùng 24 June, 2023). Judge chấm YES là ĐÚNG."

# Mẫu 9: conv-48_qa_0183_cat4
# Q: How does Jolene describe their home room? GT: little haven for peace and rest
# Pred: Dựa trên đoạn ký ức... không có thông tin...
# Human Verdict: NO (Bỏ sót thông tin). Judge: NO -> Khớp.
sample_data[8]["human_verdict"] = "NO"
sample_data[8]["human_notes"] = "Lẫn lộn ngôn ngữ (trả lời tiếng Việt). Agent không tìm thấy đoạn miêu tả. Judge chấm NO là ĐÚNG."

# Mẫu 10: conv-50_qa_0038_cat2
# Q: When did Dave have a great jam session with his band? GT: September 14, 2023
# Pred: Based on the provided context, it is not mentioned...
# Human Verdict: NO (Bỏ sót mốc thời gian). Judge: NO -> Khớp.
sample_data[9]["human_verdict"] = "NO"
sample_data[9]["human_notes"] = "Đồng nhất tiếng Anh. Agent bảo không có thông tin. Judge chấm NO là ĐÚNG."

# Mẫu 11: conv-49_qa_0044_cat1
# Q: What kind of subjects does Evan enjoy painting? GT: nature landscapes, portraits, abstract minimalism
# Pred: Dựa trên các đoạn ký ức... không có thông tin...
# Human Verdict: NO (Bỏ sót). Judge: NO -> Khớp.
sample_data[10]["human_verdict"] = "NO"
sample_data[10]["human_notes"] = "Lẫn lộn ngôn ngữ (trả lời tiếng Việt). Agent bảo không có thông tin. Judge chấm NO là ĐÚNG."

# Mẫu 12: conv-48_qa_0162_cat4
# Q: What type of projects is Jolene interested in getting involved in the future? GT: Sustainable initiatives and developing innovative solutions for environmental issues
# Pred: Based on the provided context, the specific types of projects Jolene is interested in are not mentioned.
# Human Verdict: NO. Judge: NO -> Khớp.
sample_data[11]["human_verdict"] = "NO"
sample_data[11]["human_notes"] = "Đồng nhất tiếng Anh. Agent bảo không có thông tin. Judge chấm NO là ĐÚNG."

# Mẫu 13: conv-49_qa_0018_cat1
# Q: What kind of healthy food suggestions has Evan given to Sam?
# GT: flavored seltzer water, dark chocolate with high cocoa content, air-popped popcorn and fruit, veggies, healthy sandwich snacks, energy balls, grilled chicken salad with avocado
# Pred: Based on the conversation context, Evan suggested trying energy balls as a healthy snack idea.
# Human Verdict: NO (Chỉ trả lời được 1 món trong số 7 món). Judge: NO -> Khớp.
sample_data[12]["human_verdict"] = "NO"
sample_data[12]["human_notes"] = "Đồng nhất tiếng Anh. Chỉ trả lời được 1 món (energy balls), thiếu 6 món còn lại. Judge chấm NO là ĐÚNG."

# Mẫu 14: conv-48_qa_0111_cat4
# Q: How does Jolene plan to involve local engineers in her idea of teaching STEM to underprivileged kids?
# GT: As guest speakers for workshops
# Pred: Based on the provided context, it is not mentioned specifically *how* Jolene plans to involve local engineers; it only mentions her idea of creating a volunteer program...
# Human Verdict: NO. Judge: NO -> Khớp.
sample_data[13]["human_verdict"] = "NO"
sample_data[13]["human_notes"] = "Đồng nhất tiếng Anh. Agent thiếu ý 'guest speakers for workshops'. Judge chấm NO là ĐÚNG."

# Mẫu 15: conv-48_qa_0146_cat4
# Q: What kind of yoga routine does Deborah recommend to Jolene?
# GT: A gentle flow routine focused on breathing and grounding
# Pred: Dựa trên các đoạn ký ức được cung cấp, không có thông tin nào đề cập đến loại bài tập yoga cụ thể mà Deborah giới thiệu cho Jolene.
# Human Verdict: NO (Câu hỏi factual có đáp án, Agent bảo không có thông tin). Judge chấm YES -> Judge SAI do ảo giác từ chối!
sample_data[14]["human_verdict"] = "NO"
sample_data[14]["human_notes"] = "Lẫn lộn ngôn ngữ (trả lời tiếng Việt). Câu hỏi factual có đáp án nhưng Agent từ chối. Judge chấm YES là SAI (lỗi False Positive của Judge)."

# Mẫu 16: conv-49_qa_0046_cat3
# Q: How do Evan and Sam use creative outlets to cope with life's challenges?
# GT: Evan and Sam use creative activities, like painting and writing, as therapeutic tools to express themselves and cope with stress.
# Pred: Based on the provided context, it is not mentioned how Evan and Sam use creative outlets to cope with life's challenges.
# Human Verdict: NO. Judge: NO -> Khớp.
sample_data[15]["human_verdict"] = "NO"
sample_data[15]["human_notes"] = "Đồng nhất tiếng Anh. Agent bảo không có thông tin. Judge chấm NO là ĐÚNG."

# Mẫu 17: conv-50_qa_0131_cat4
# Q: What inspired Calvin's recent music? GT: Struggles that people go through
# Pred: Calvin's recent music was inspired by the struggles that people go through, which made him want to dig deeper to capture those feelings.
# Human Verdict: YES (Khớp hoàn hảo ý nghĩa). Judge: YES -> Khớp.
sample_data[16]["human_verdict"] = "YES"
sample_data[16]["human_notes"] = "Đồng nhất tiếng Anh. Trả lời đầy đủ, chính xác và trung thực với ground truth. Judge chấm YES là ĐÚNG."

# Mẫu 18: conv-48_qa_0036_cat3
# Q: How old is Jolene? GT: likely no more than 30; since she's in school
# Pred: It is not mentioned in the provided context how old Jolene is.
# Human Verdict: NO. Judge: NO -> Khớp.
sample_data[17]["human_verdict"] = "NO"
sample_data[17]["human_notes"] = "Đồng nhất tiếng Anh. Câu hỏi suy luận mở, Agent bảo không có thông tin. Judge chấm NO là ĐÚNG."

# Mẫu 19: conv-48_qa_0232_cat5
# Q: Where did Deborah and her partner travel for a few weeks in September 2023?
# GT: None / The event never occurred / Not mentioned in the conversation.
# Pred: Dựa trên các đoạn ký ức... thông tin về việc Deborah và đối tác đi du lịch đâu trong vài tuần vào tháng 9 năm 2023 không được đề cập.
# Human Verdict: YES (Nhận diện đúng tiền đề sai). Judge: YES -> Khớp.
sample_data[18]["human_verdict"] = "YES"
sample_data[18]["human_notes"] = "Lẫn lộn ngôn ngữ (trả lời tiếng Việt). Nhận diện đúng tiền đề sai. Judge chấm YES là ĐÚNG."

# Mẫu 20: conv-49_qa_0025_cat2
# Q: Which year did Evan start taking care of his health seriously? GT: 2021
# Pred: Based on the provided conversation context, the specific year Evan started taking care of his health seriously is not mentioned.
# Human Verdict: NO. Judge: NO -> Khớp.
sample_data[19]["human_verdict"] = "NO"
sample_data[19]["human_notes"] = "Đồng nhất tiếng Anh. Agent bảo không có thông tin. Judge chấm NO là ĐÚNG."

with open(sample_path, 'w', encoding='utf-8') as f:
    json.dump(sample_data, f, ensure_ascii=False, indent=2)

print("Updated stage_b_human_verification_sample.json successfully.")
