import requests
import sys

sys.stdout.reconfigure(encoding='utf-8')

with open('.env', 'r', encoding='utf-8') as f:
    lines = [line.strip() for line in f if line.startswith('GEMINI_API_KEY_')]

print("--- KIỂM TRA TRẠNG THÁI TOÀN BỘ KEYS TRONG .ENV ---")
active_keys = []
exhausted_keys = []

for l in lines:
    name, key = l.split('=', 1)
    name = name.strip()
    key = key.strip()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={key}"
    try:
        r = requests.post(url, json={"contents": [{"parts": [{"text": "hi"}]}]}, timeout=10.0)
        status = r.status_code
        if status == 200:
            print(f"  [200 OK] {name:<17} (...{key[-6:]}) -> HOẠT ĐỘNG (còn quota)")
            active_keys.append((name, key))
        else:
            err_msg = r.json().get('error', {}).get('message', '')[:60]
            print(f"  [{status}] {name:<17} (...{key[-6:]}) -> HẾT QUOTA / LỖI ({err_msg}...)")
            exhausted_keys.append((name, key))
    except Exception as e:
        print(f"  [ERR] {name:<17} (...{key[-6:]}) -> {e}")

print(f"\nTổng kết: {len(active_keys)} keys hoạt động (200 OK), {len(exhausted_keys)} keys đã chạm trần (429).")
