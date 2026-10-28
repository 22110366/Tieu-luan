import os
import sys
import requests

sys.stdout.reconfigure(encoding='utf-8')

TARGET_MODEL = "gemini-3.5-flash-lite"

# Đọc key 7 từ .env
key7 = None
with open(".env", "r", encoding="utf-8") as f:
    for line in f:
        if line.startswith("GEMINI_API_KEY_7="):
            key7 = line.split("=", 1)[1].strip()

print(f"Key 7 tìm thấy: ...{key7[-6:] if key7 else 'None'}")
assert key7, "Không tìm thấy GEMINI_API_KEY_7 trong .env!"

url = f"https://generativelanguage.googleapis.com/v1beta/models/{TARGET_MODEL}:generateContent?key={key7}"
payload = {"contents": [{"parts": [{"text": "Hello test ping"}]}]}

r = requests.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=15.0)
print(f"Kết quả Key 7: HTTP {r.status_code}")
if r.status_code == 200:
    print("XÁC NHẬN KEY 7 HOẠT ĐỘNG HOÀN HẢO (HTTP 200) -> ĐƯA VÀO POOL!")
else:
    print(f"LỖI KEY 7: {r.text}")
