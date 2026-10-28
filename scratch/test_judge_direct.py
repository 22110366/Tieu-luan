import os
import sys
import requests

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

api_key = None
with open(".env", "r", encoding="utf-8") as f:
    for line in f:
        if line.strip().startswith("GEMINI_API_KEY="):
            api_key = line.strip().split("=", 1)[1].strip().strip('"').strip("'")
            break

from qa_evaluator import build_judge_prompt

q = "How did Jolene feel after receiving positive feedback?"
gt = "thrilled and rewarded"
pred = "She felt thrilled and rewarded."

prompt = build_judge_prompt(q, gt, pred)

url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={api_key}"
payload = {
    "contents": [{"parts": [{"text": prompt}]}],
    "generationConfig": {
        "temperature": 0.0,
        "maxOutputTokens": 30,
    }
}

r = requests.post(url, json=payload, headers={"Content-Type": "application/json"})
print("Status:", r.status_code)
if r.status_code == 200:
    data = r.json()
    print("Full Candidate:", data.get("candidates", []))
else:
    print("Error:", r.text)
