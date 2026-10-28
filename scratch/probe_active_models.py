import os
import sys
import requests

sys.stdout.reconfigure(encoding='utf-8')

api_key = None
with open(".env", "r", encoding="utf-8") as f:
    for line in f:
        if line.strip().startswith("GEMINI_API_KEY="):
            api_key = line.strip().split("=", 1)[1].strip().strip('"').strip("'")
            break

models_to_test = [
    "gemini-3.8-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-flash-latest",
    "gemini-flash-lite-latest",
    "gemini-3.1-flash-lite"
]

payload = {
    "contents": [{"parts": [{"text": "Hello, respond with PONG only."}]}],
    "generationConfig": {"maxOutputTokens": 10, "temperature": 0.0}
}

print("="*80)
print("KIỂM THỬ GỌI THẬT CÁC MODEL FLASH ĐANG HOẠT ĐỘNG:")
print("="*80)

for m in models_to_test:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={api_key}"
    try:
        r = requests.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=12)
        if r.status_code == 200:
            txt = r.json().get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
            usage = r.json().get("usageMetadata", {})
            print(f"[PASS] {m:25s} -> Response: \"{txt}\" | Usage: {usage}")
        else:
            print(f"[FAIL] {m:25s} -> HTTP {r.status_code}: {r.text[:140]}")
    except Exception as e:
        print(f"[ERR]  {m:25s} -> {e}")
