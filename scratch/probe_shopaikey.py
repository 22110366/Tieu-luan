import os
import requests
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

proxy_key = os.getenv("GEMINI_PROXY_API_KEY", "")
base_url = "https://api.shopaikey.com".rstrip("/")

print("=" * 80)
print("KIỂM TRA ENDPOINT & GIAO THỨC CỦA PROXY API (api.shopaikey.com)")
print("=" * 80)

# 1. Thử xem endpoint có hỗ trợ /v1/models không (để xem danh sách model thực tế)
print("\n[THỬ NGHIỆM 1] Kiểm tra danh sách models qua GET /v1/models:")
try:
    headers = {"Authorization": f"Bearer {proxy_key}"}
    r = requests.get(f"{base_url}/v1/models", headers=headers, timeout=10)
    print(f"Status Code: {r.status_code}")
    if r.status_code == 200:
        models = [m.get("id") for m in r.json().get("data", [])]
        print(f"Tìm thấy {len(models)} models:")
        gemini_models = [m for m in models if "gemini" in m.lower()]
        print(f"Các model Gemini hỗ trợ: {gemini_models[:15]}")
    else:
        print(f"Response: {r.text[:200]}")
except Exception as e:
    print(f"Error: {e}")

# 2. Thử native Google Gemini REST format qua query param: ?key=...
print("\n[THỬ NGHIỆM 2] Thử Google Native Gemini format (?key=...):")
test_models = ["gemini-3.5-flash-lite", "gemini-2.5-flash", "gemini-1.5-flash"]
for m in test_models:
    url = f"{base_url}/v1beta/models/{m}:generateContent?key={proxy_key}"
    payload = {
        "contents": [{"parts": [{"text": "Hello, respond with ONLY the word PONG"}]}],
        "generationConfig": {"temperature": 0.0, "maxOutputTokens": 10}
    }
    try:
        r = requests.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=10)
        print(f"Model {m} -> Status: {r.status_code}")
        if r.status_code == 200:
            print(f"  Response Body: {r.text[:300]}")
            print(f"  Response Headers: {dict(r.headers)}")
            break
        else:
            print(f"  Response: {r.text[:200]}")
    except Exception as e:
        print(f"  Error: {e}")

# 3. Thử native Google Gemini format qua header: x-goog-api-key
print("\n[THỬ NGHIỆM 3] Thử Google Native format (x-goog-api-key):")
for m in test_models:
    url = f"{base_url}/v1beta/models/{m}:generateContent"
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": proxy_key
    }
    payload = {
        "contents": [{"parts": [{"text": "Hello, respond with ONLY the word PONG"}]}],
        "generationConfig": {"temperature": 0.0, "maxOutputTokens": 10}
    }
    try:
        r = requests.post(url, json=payload, headers=headers, timeout=10)
        print(f"Model {m} -> Status: {r.status_code}")
        if r.status_code == 200:
            print(f"  Response Body: {r.text[:300]}")
            break
        else:
            print(f"  Response: {r.text[:200]}")
    except Exception as e:
        print(f"  Error: {e}")

# 4. Thử OpenAI-compatible chat format (/v1/chat/completions)
print("\n[THỬ NGHIỆM 4] Thử OpenAI-compatible chat format (/v1/chat/completions):")
for m in test_models:
    url = f"{base_url}/v1/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {proxy_key}"
    }
    payload = {
        "model": m,
        "messages": [{"role": "user", "content": "Hello, respond with ONLY the word PONG"}],
        "temperature": 0.0,
        "max_tokens": 10
    }
    try:
        r = requests.post(url, json=payload, headers=headers, timeout=10)
        print(f"Model {m} -> Status: {r.status_code}")
        if r.status_code == 200:
            print(f"  Response Body: {r.text[:300]}")
            print(f"  Headers: {dict(r.headers)}")
            break
        else:
            print(f"  Response: {r.text[:200]}")
    except Exception as e:
        print(f"  Error: {e}")
