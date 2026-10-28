import os
import requests
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

proxy_key = os.getenv("GEMINI_PROXY_API_KEY", "")
base_url = "https://api.shopaikey.com".rstrip("/")

# 1. Native Google endpoint via ?key=...
url = f"{base_url}/v1beta/models/gemini-3.5-flash-lite:generateContent?key={proxy_key}"
prompt = "Please read the following question and answers, and output only YES or NO.\nQuestion: Where is Hanoi?\nGround Truth: Vietnam\nPrediction: It is located in Vietnam.\nDecision:"
payload = {
    "contents": [{"parts": [{"text": prompt}]}],
    "generationConfig": {"temperature": 0.0, "maxOutputTokens": 30}
}

headers = {"Content-Type": "application/json"}
r = requests.post(url, json=payload, headers=headers, timeout=15)

print("STATUS CODE:", r.status_code)
print("\n--- RESPONSE HEADERS ---")
for k, v in r.headers.items():
    print(f"{k}: {v}")

print("\n--- RAW JSON BODY ---")
try:
    data = r.json()
    print(json.dumps(data, indent=2, ensure_ascii=False))
except Exception as e:
    print(r.text)
