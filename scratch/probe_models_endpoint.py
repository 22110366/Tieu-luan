import os
import requests
import json

api_key = None
with open(".env", "r", encoding="utf-8") as f:
    for line in f:
        if line.strip().startswith("GEMINI_API_KEY="):
            api_key = line.strip().split("=", 1)[1].strip().strip('"').strip("'")
            break

url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
r = requests.get(url)
print(f"GET /v1beta/models HTTP Status: {r.status_code}")
if r.status_code == 200:
    data = r.json()
    models = [m.get("name", "") for m in data.get("models", [])]
    print(f"Total models available: {len(models)}")
    gemini_models = [m for m in models if "gemini" in m.lower()]
    print("All Gemini models found:")
    for m in gemini_models:
        print(f"  - {m}")
    
    # Check 404 old model
    old_test = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}",
        json={"contents": [{"parts": [{"text": "hi"}]}]}
    )
    print(f"Testing old model gemini-2.5-flash: HTTP {old_test.status_code} - {old_test.text[:150]}")
    
    # Check new model
    new_test = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={api_key}",
        json={"contents": [{"parts": [{"text": "hi"}]}]}
    )
    print(f"Testing new model gemini-3.5-flash-lite: HTTP {new_test.status_code} - {new_test.text[:150]}")
