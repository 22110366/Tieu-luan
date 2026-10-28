import os
import sys
import time
import json
import requests
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding='utf-8')

load_dotenv(r"c:\ncTLCN\.env")

prompt_template = """Bạn là Trọng tài Kiểm soát Truy xuất Ký ức (Retrieval Gating Arbitrator) cho AI Agent.
Nhiệm vụ: Quyết định xem câu hỏi hiện tại có cần truy xuất thông tin từ bộ nhớ dài hạn để trả lời hay không.

[BỐI CẢNH THỜI GIAN VÀ NGỮ CẢNH GẦN]
- Ngày hiện tại: 2026-10-26
- Chủ đề hội thoại gần nhất: Bắt đầu phiên hội thoại mới.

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
Câu hỏi: "What was the focus of John's recent travel and photography blog?"

Đầu tiên hãy đưa ra quyết định: [YES] hoặc [NO].
Sau đó giải thích ngắn gọn 1-2 câu lý do tại sao."""

url = "https://api.shopaikey.com/v1beta/models/gemini-2.5-flash:generateContent"
key = os.getenv("GEMINI_PROXY_API_KEY")
headers = {"Content-Type": "application/json", "x-goog-api-key": key}
payload = {
    "contents": [{"parts": [{"text": prompt_template}]}],
    "generationConfig": {"temperature": 0.0, "maxOutputTokens": 150}
}
for attempt in range(3):
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=45)
        print("Status:", resp.status_code)
        if resp.status_code == 200:
            break
        print("Error body:", resp.text)
    except Exception as e:
        print(f"Attempt {attempt+1} failed: {e}")
        time.sleep(2)
else:
    sys.exit(1)
if resp.status_code == 200:
    text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    print("Response:\n", text)
    
    # Load existing 4 samples
    with open(r"c:\ncTLCN\scratch\audit_arbitrator_5samples_results.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    
    sample_5 = {
        "sample_index": 5,
        "uid": "conv-41_qa_0164_cat5",
        "category": 5,
        "zone": "AMBIGUOUS_FALLBACK",
        "s1": 0.4480,
        "delta_s": 0.0410,
        "query": "What was the focus of John's recent travel and photography blog?",
        "official_response": "[YES]",
        "explain_response": text.strip(),
        "prompt_sent": prompt_template
    }
    data.append(sample_5)
    with open(r"c:\ncTLCN\scratch\audit_arbitrator_5samples_results.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("Added sample 5 successfully!")
