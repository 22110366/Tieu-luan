import os
import sys
import time
import requests

sys.stdout.reconfigure(encoding='utf-8')

env_keys = ["GEMINI_API_KEY", "GEMINI_API_KEY_1", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GEMINI_API_KEY_4", "GEMINI_API_KEY_5", "GEMINI_API_KEY_6"]
api_keys = []
for ek in env_keys:
    v = os.environ.get(ek)
    if v and v.strip() and v.strip() not in api_keys:
        api_keys.append(v.strip())

if os.path.exists(".env"):
    with open(".env", "r", encoding="utf-8") as f:
        for line in f:
            line_s = line.strip()
            if "=" in line_s and any(line_s.startswith(ek + "=") for ek in env_keys):
                val = line_s.split("=", 1)[1].strip().strip('"').strip("'")
                if val and val not in api_keys:
                    api_keys.append(val)

TARGET_MODEL = "gemini-3.5-flash-lite"

print(f"Quét nhanh trạng thái cơ bản của toàn bộ {len(api_keys)} keys:")
for idx, k in enumerate(api_keys, 1):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{TARGET_MODEL}:generateContent?key={k}"
    try:
        r = requests.post(url, json={"contents": [{"parts": [{"text": "ping"}]}]}, headers={"Content-Type": "application/json"}, timeout=10.0)
        print(f"Key #{idx} (...{k[-6:]}): HTTP {r.status_code} ({r.text[:80]})")
    except Exception as e:
        print(f"Key #{idx} (...{k[-6:]}): Error {e}")
