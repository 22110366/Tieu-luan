import os
import requests

api_key = None
with open(".env", "r", encoding="utf-8") as f:
    for line in f:
        if line.strip().startswith("GEMINI_API_KEY="):
            api_key = line.strip().split("=", 1)[1].strip().strip('"').strip("'")
            break

print("Testing Bearer token format...")
url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}
payload = {
    "contents": [{"parts": [{"text": "Hello"}]}]
}
r = requests.post(url, json=payload, headers=headers)
print("Bearer Status:", r.status_code)
print("Bearer Response:", r.text[:300])

# Thử thêm Vertex AI endpoint nếu là Google Cloud Token
print("\nTesting Vertex AI / other headers...")
url_v1 = "https://generativelanguage.googleapis.com/v1/models/gemini-1.5-flash:generateContent"
r_v1 = requests.post(url_v1, json=payload, headers=headers)
print("v1 Bearer Status:", r_v1.status_code)
print("v1 Bearer Response:", r_v1.text[:300])
