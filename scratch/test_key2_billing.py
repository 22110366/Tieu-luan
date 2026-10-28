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

# Kiểm tra Key #2 (...Ga75qg) xem có billing hay vẫn là free tier 15 RPM
k2 = api_keys[1]
print(f"--- BẮT ĐẦU KIỂM TRA THROUGHOUT 20 REQUESTS TRÊN KEY #2 (...{k2[-6:]}) ---")
success = 0
codes = []
for i in range(1, 21):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{TARGET_MODEL}:generateContent?key={k2}"
    payload = {"contents": [{"parts": [{"text": f"Ping request {i}"}]}]}
    t0 = time.time()
    try:
        r = requests.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=15.0)
        codes.append(r.status_code)
        if r.status_code == 200:
            success += 1
            print(f"  Req {i:2d}/20: HTTP 200 OK ({(time.time()-t0)*1000:.0f} ms)")
        else:
            print(f"  Req {i:2d}/20: HTTP {r.status_code} ({r.text[:100]})")
    except Exception as e:
        print(f"  Req {i:2d}/20: Error {e}")
        codes.append(-1)
    time.sleep(0.5)

print(f"\nKết quả Key #2: Thành công {success}/20. Các mã lỗi: {[c for c in set(codes) if c != 200]}")
