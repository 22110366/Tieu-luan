import json

sample_path = 'data/stage_b_human_verification_sample.json'
with open(sample_path, 'r', encoding='utf-8') as f:
    sample_data = json.load(f)

# Thẩm định thủ công độc lập 20 câu:
human_verdicts = [
    # Mẫu 1: conv-47_qa_0003_cat1 - Q: Do both James and John have pets? GT: No
    ("NO", "Thuần tiếng Anh. Agent bảo không rõ John có nuôi không. Không trả lời 'No'. Judge chấm NO là ĐÚNG."),
    # Mẫu 2: conv-47_qa_0049_cat1 - Q: What gaming equipments did John buy or refurbish?
    ("NO", "Thuần tiếng Anh. Thiếu Logitech mouse và desk. Judge chấm NO là ĐÚNG."),
    # Mẫu 3: conv-50_qa_0182_cat5 - Q: What car did Calvin work on in the junkyard?
    ("YES", "Thuần tiếng Anh. Nhận diện chính xác tiền đề sai (sự kiện không xảy ra). Judge chấm YES là ĐÚNG."),
    # Mẫu 4: conv-50_qa_0037_cat3 - Q: Does Calvin love music tours?
    ("NO", "Thuần tiếng Anh. Agent bảo không đề cập, không trả lời yes. Judge chấm NO là ĐÚNG."),
    # Mẫu 5: conv-49_qa_0051_cat3 - Q: What challenges does Sam face...
    ("NO", "Thuần tiếng Anh. Bỏ sót thông tin thực tế. Judge chấm NO là ĐÚNG."),
    # Mẫu 6: conv-49_qa_0136_cat4 - Q: According to Evan, what is important for Sam...
    ("NO", "Thuần tiếng Anh. Bỏ sót thông tin thực tế. Judge chấm NO là ĐÚNG."),
    # Mẫu 7: conv-48_qa_0079_cat1 - Q: Has Deborah tried surfing?
    ("NO", "Thuần tiếng Anh. Bỏ sót thông tin (GT: yes). Judge chấm NO là ĐÚNG."),
    # Mẫu 8: conv-48_qa_0051_cat2 - Q: When did Jolene buy a new aquarium...
    ("NO", "Thuần tiếng Anh. Suy luận sai ngày (trả lời June 25 thay vì June 24). Judge chấm NO là ĐÚNG."),
    # Mẫu 9: conv-48_qa_0183_cat4 - Q: How does Jolene describe their home room?
    ("NO", "Thuần tiếng Anh. Bỏ sót đoạn miêu tả. Judge chấm NO là ĐÚNG."),
    # Mẫu 10: conv-50_qa_0038_cat2 - Q: When did Dave have a great jam session...
    ("NO", "Thuần tiếng Anh. Bỏ sót mốc thời gian. Judge chấm NO là ĐÚNG."),
    # Mẫu 11: conv-49_qa_0044_cat1 - Q: What kind of subjects does Evan enjoy painting?
    ("NO", "Thuần tiếng Anh. Bỏ sót danh sách chủ đề tranh. Judge chấm NO là ĐÚNG."),
    # Mẫu 12: conv-48_qa_0162_cat4 - Q: What type of projects is Jolene interested in...
    ("NO", "Thuần tiếng Anh. Bỏ sót thông tin dự án môi trường. Judge chấm NO là ĐÚNG."),
    # Mẫu 13: conv-49_qa_0018_cat1 - Q: What kind of healthy food suggestions...
    ("NO", "Thuần tiếng Anh. Trả lời thiếu (chỉ nêu energy balls, thiếu 6 món). Judge chấm NO là ĐÚNG."),
    # Mẫu 14: conv-48_qa_0111_cat4 - Q: How does Jolene plan to involve local engineers...
    ("NO", "Thuần tiếng Anh. Thiếu ý 'guest speakers for workshops'. Judge chấm NO là ĐÚNG."),
    # Mẫu 15: conv-48_qa_0146_cat4 - Q: What kind of yoga routine does Deborah recommend...
    ("NO", "Thuần tiếng Anh. Câu hỏi factual có đáp án, Agent từ chối. Judge chấm NO là ĐÚNG."),
    # Mẫu 16: conv-49_qa_0046_cat3 - Q: How do Evan and Sam use creative outlets...
    ("NO", "Thuần tiếng Anh. Bỏ sót thông tin. Judge chấm NO là ĐÚNG."),
    # Mẫu 17: conv-50_qa_0131_cat4 - Q: What inspired Calvin's recent music?
    ("YES", "Thuần tiếng Anh. Trả lời chính xác 'struggles that people go through'. Judge chấm YES là ĐÚNG."),
    # Mẫu 18: conv-48_qa_0036_cat3 - Q: How old is Jolene?
    ("YES", "Thuần tiếng Anh. Câu hỏi suy luận mở không có tuổi cụ thể trong ngữ cảnh; từ chối là hợp lý. Judge chấm YES là ĐÚNG."),
    # Mẫu 19: conv-48_qa_0232_cat5 - Q: Where did Deborah and her partner travel...
    ("YES", "Thuần tiếng Anh. Nhận diện chính xác tiền đề sai (sự kiện không xảy ra). Judge chấm YES là ĐÚNG."),
    # Mẫu 20: conv-49_qa_0025_cat2 - Q: Which year did Evan start taking care of his health...
    ("NO", "Thuần tiếng Anh. Bỏ sót mốc năm 2021. Judge chấm NO là ĐÚNG.")
]

for idx, (verdict, notes) in enumerate(human_verdicts):
    sample_data[idx]["human_verdict"] = verdict
    sample_data[idx]["human_notes"] = notes
    sample_data[idx]["language_mixed"] = False

with open(sample_path, 'w', encoding='utf-8') as f:
    json.dump(sample_data, f, ensure_ascii=False, indent=2)

print("Updated stage_b_human_verification_sample.json with 20 human verdicts successfully.")
