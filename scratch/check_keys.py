import os
import requests

model = "gemini-3.5-flash-lite"
keys = []
with open(".env", "r", encoding="utf-8") as f:
    for line in f:
        if line.startswith("GEMINI_API_KEY"):
            k = line.strip().split("=", 1)[1].strip('"').strip("'")
            if k and k not in keys:
                keys.append(k)

print(f"Total keys: {len(keys)}")
for i, k in enumerate(keys, 1):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={k}"
    try:
        r = requests.post(url, json={"contents": [{"parts": [{"text": "OK"}]}]}, timeout=10.0)
        print(f"Key #{i} (...{k[-6:]}): HTTP {r.status_code}")
        if r.status_code != 200:
            print(f"   Error details: {r.text}")
    except Exception as e:
        print(f"Key #{i}: {e}")
