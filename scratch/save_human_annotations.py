import json

json_path = r"c:\ncTLCN\data\stage_c_judge_sanity_check_sample20.json"
with open(json_path, "r", encoding="utf-8") as f:
    items = json.load(f)

human_annotations = [
    ("NO", "False Negative (Bỏ sót thông tin): GT có ngày cụ thể (25 May, 2022), model trả lời không có thông tin."),
    ("NO", "False Negative: GT liệt kê 4 hoạt động thiện nguyện, model báo không được đề cập."),
    ("NO", "Hallucination / Sai thực thể: GT là Rob, model trả lời sai thành Maria."),
    ("NO", "False Negative: GT có địa danh cụ thể (Banff, Rocky Mountains), model từ chối trả lời."),
    ("NO", "False Negative: GT có mốc thời gian (March 2022), model báo không được đề cập."),
    ("NO", "False Negative: GT nêu rõ dự án kỹ thuật điện, model báo không có thông tin."),
    ("NO", "False Negative (Lỗi suy luận Cat 3): Model không suy luận được sở thích của Tim từ ngữ cảnh. (Điểm F1 = 0.1000 chỉ do lặp lại tên tác giả từ câu hỏi)."),
    ("NO", "False Negative (Lỗi suy luận Cat 3): Model không ước lượng được độ tuổi dựa trên chi tiết đang đi học."),
    ("NO", "False Negative: GT nêu hành động \"call her\", model báo không có trong ngữ cảnh."),
    ("NO", "Biên (Borderline - Cần Lawcy chốt): Model bắt đúng ý \"inspires people\" nhưng làm mất chi tiết cốt lõi là \"start their DIY projects\" (thay bằng ý chung chung \"find their creativity\"). Nếu chấm nghiêm ngặt theo chuẩn Factual QA thì chọn NO; nếu chấm nới lỏng (chỉ cần đúng hướng cảm hứng) thì chọn YES."),
    ("YES", "Khớp hoàn toàn về ngữ nghĩa: Model nêu đầy đủ cả 2 ý chính (chứng kiến gia đình khó khăn trên phố + chủ động liên hệ trại tạm trú)."),
    ("NO", "Sai lệch nội dung: Hỏi về \"game season\" (intense, tough losses, great wins), nhưng model lại trả lời râu ông nọ cắm cằm bà kia sang \"pre-season\" (thử thách hòa nhập lối chơi)."),
    ("YES", "True Abstention (Cat 5 - Adversarial): Câu hỏi bẫy về sự kiện không có thật; model từ chối trả lời chính xác."),
    ("YES", "True Abstention (Cat 5): Model nhận diện đúng thông tin không được đề cập trong hội thoại."),
    ("YES", "True Abstention (Cat 5): Model từ chối trả lời đúng như Ground Truth yêu cầu."),
    ("YES", "True Abstention (Cat 5): Model từ chối trả lời chính xác."),
    ("YES", "True Abstention (LongMemEval): Model xác nhận đúng là thông tin không có trong ngữ cảnh."),
    ("YES", "True Abstention (LongMemEval): Model từ chối đúng (không bị mắc bẫy lấy quà của chị gái gán cho bố)."),
    ("YES", "Khớp chính xác (4 = four): Minh chứng điển hình cho việc Lexical F1 bị mù ngữ nghĩa (F1 = 0.0000 do \"4\" viết bằng số và \"four\" viết bằng chữ), nhưng thực tế câu trả lời đúng tuyệt đối."),
    ("YES", "Khớp chính xác: Model trích xuất đúng bang Pennsylvania (Lexical F1 = 0.0909 thấp chỉ vì model viết câu trả lời dài đầy đủ chủ-vị).")
]

for idx, (verdict, rationale) in enumerate(human_annotations):
    items[idx]["human_verdict"] = verdict
    items[idx]["human_rationale"] = rationale

with open(json_path, "w", encoding="utf-8") as f:
    json.dump(items, f, ensure_ascii=False, indent=2)

print(f"Đã cập nhật thành công 20 nhãn Human Verdict vào {json_path}")
