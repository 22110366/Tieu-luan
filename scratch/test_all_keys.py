import os
import requests
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

keys = {}
if os.path.exists('.env'):
    with open('.env', 'r', encoding='utf-8') as f:
        for line in f:
            line_s = line.strip()
            if '=' in line_s and 'GEMINI_API_KEY' in line_s:
                k, v = line_s.split('=', 1)
                val = v.strip().strip('"').strip("'")
                if val:
                    keys[k.strip()] = val

print(f"Tìm thấy {len(keys)} API keys trong .env:")
for k_name in sorted(keys.keys()):
    k_val = keys[k_name]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={k_val}"
    try:
        r = requests.post(
            url,
            json={"contents": [{"parts": [{"text": "Reply with single word: OK"}]}]},
            headers={"Content-Type": "application/json"},
            timeout=10.0
        )
        print(f"\n==================================================")
        print(f"Key: {k_name}")
        print(f"HTTP Status: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            ans = data['candidates'][0]['content']['parts'][0]['text'].strip()
            print(f"STATUS: [HOẠT ĐỘNG TỐT - PASS 100%]")
            print(f"Model phản hồi: '{ans}'")
        else:
            print(f"STATUS: [LỖI - FAIL]")
            try:
                err_json = r.json()
                print(f"Mã lỗi: {err_json.get('error', {}).get('code')}")
                print(f"Thông báo: {err_json.get('error', {}).get('message')}")
                print(f"Status: {err_json.get('error', {}).get('status')}")
            except Exception:
                print(f"Raw: {r.text[:300]}")
    except Exception as e:
        print(f"\n==================================================")
        print(f"Key: {k_name}")
        print(f"STATUS: [EXCEPTION]: {e}")
