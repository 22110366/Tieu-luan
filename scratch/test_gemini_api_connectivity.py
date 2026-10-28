import json
import os
import sys
import requests

sys.stdout.reconfigure(encoding='utf-8')

# Đọc API key từ .env
api_key = None
if os.path.exists(".env"):
    with open(".env", "r", encoding="utf-8") as f:
        for line in f:
            if line.strip().startswith("GEMINI_API_KEY="):
                api_key = line.strip().split("=", 1)[1].strip().strip('"').strip("'")
                break

if not api_key:
    api_key = os.environ.get("GEMINI_API_KEY")

if not api_key:
    print("LỖI: Không tìm thấy GEMINI_API_KEY trong .env hoặc biến môi trường!")
    sys.exit(1)

# Mask key khi in
masked_key = api_key[:6] + "..." + api_key[-4:] if len(api_key) > 10 else "***"
print(f"Đã nạp API Key thành công: {masked_key}")

# 1. Gọi thử model 'gemini-2.5-flash'
print("\n" + "="*80)
print("1. THỬ NGHIỆM GỌI MODEL 'gemini-2.5-flash':")
print("="*80)
url_25 = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
payload = {
    "contents": [{"parts": [{"text": "Hello, respond with 'PONG'"}]}],
    "generationConfig": {"maxOutputTokens": 10, "temperature": 0.0}
}

try:
    res = requests.post(url_25, json=payload, headers={"Content-Type": "application/json"}, timeout=15)
    print(f"Status Code: {res.status_code}")
    if res.status_code == 200:
        data = res.json()
        cand = data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
        print(f"Phản hồi thành công từ gemini-2.5-flash: {cand.strip()}")
    else:
        print(f"Lỗi phản hồi: {res.text[:300]}")
except Exception as e:
    print(f"Lỗi kết nối / exception: {e}")

# 2. Truy vấn danh sách models khả dụng từ Google AI Studio
print("\n" + "="*80)
print("2. TRUY VẤN ENDPOINT LIST MODELS (v1beta/models):")
print("="*80)
url_list = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"

available_content_models = []
try:
    res_list = requests.get(url_list, timeout=15)
    print(f"Status Code List Models: {res_list.status_code}")
    if res_list.status_code == 200:
        models_data = res_list.json().get("models", [])
        print(f"Tổng số models trả về từ API: {len(models_data)}")
        print("\nCác models hỗ trợ phương thức 'generateContent':")
        for m in models_data:
            m_name = m.get("name", "")
            methods = m.get("supportedGenerationMethods", [])
            disp_name = m.get("displayName", "")
            if "generateContent" in methods:
                clean_id = m_name.replace("models/", "")
                available_content_models.append(clean_id)
                print(f"  • {clean_id:35s} | Tên hiển thị: {disp_name}")
    else:
        print(f"Lỗi truy vấn list models: {res_list.text[:300]}")
except Exception as e:
    print(f"Lỗi kết nối list models: {e}")

# 3. Thử nghiệm các models thay thế tiềm năng (ví dụ gemini-1.5-flash, gemini-2.0-flash, gemini-1.5-flash-8b...)
test_candidates = ["gemini-1.5-flash", "gemini-2.0-flash", "gemini-1.5-flash-8b", "gemini-2.5-flash"]
print("\n" + "="*80)
print("3. KIỂM THỬ THỰC TẾ CÁC MODEL ỨNG VIÊN KHẢ DỤNG:")
print("="*80)

working_models = []
for model_id in test_candidates:
    test_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={api_key}"
    try:
        r = requests.post(test_url, json=payload, headers={"Content-Type": "application/json"}, timeout=10)
        if r.status_code == 200:
            resp_txt = r.json().get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
            print(f"  [PASS] {model_id:25s} -> Trả lời: \"{resp_txt}\"")
            working_models.append(model_id)
        else:
            print(f"  [FAIL] {model_id:25s} -> HTTP {r.status_code}: {r.text[:150]}")
    except Exception as ex:
        print(f"  [ERR]  {model_id:25s} -> Exception: {ex}")

print("\n" + "="*80)
print(f"KẾT LUẬN: Các model Flash thực sự gọi được thành công: {working_models}")
print("="*80)
