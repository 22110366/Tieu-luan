import requests
import json
import sys
import os

sys.stdout.reconfigure(encoding='utf-8')

with open(".env", "r", encoding="utf-8") as f:
    for line in f:
        if line.startswith("GEMINI_API_KEY_1="):
            key = line.split("=", 1)[1].strip()
            break

url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={key}"
prompt = "Please read the following question and answers, and output only YES or NO.\nQuestion: Where is Hanoi?\nGround Truth: Vietnam\nPrediction: It is located in Vietnam.\nDecision:"
payload = {
    "contents": [{"parts": [{"text": prompt}]}],
    "generationConfig": {"temperature": 0.0, "maxOutputTokens": 30}
}
r = requests.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=15)
print("GOOGLE DIRECT STATUS:", r.status_code)
if r.status_code == 200:
    print(json.dumps(r.json(), indent=2, ensure_ascii=False))
else:
    print(r.text)
