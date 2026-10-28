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

print(f"Tìm thấy {len(api_keys)} API keys.")
if not api_keys:
    print("LỖI: Không tìm thấy API key nào!")
    sys.exit(1)

TARGET_MODEL = "gemini-3.5-flash-lite"

# Test key đầu tiên hoặc test từng key để tìm key Pay-as-you-go
# Người dùng yêu cầu: gửi 20 request liên tiếp trong vòng dưới 1 phút (vượt ngưỡng 15 RPM free tier)
primary_key = api_keys[0]
print(f"--- BẮT ĐẦU KIỂM TRA THROUGHOUT 20 REQUESTS LIÊN TIẾP TRÊN KEY ĐẦU TIÊN (...{primary_key[-6:]}) ---")
success_count = 0
status_codes = []
start_time = time.time()

for i in range(1, 21):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{TARGET_MODEL}:generateContent?key={primary_key}"
    payload = {"contents": [{"parts": [{"text": f"Ping request {i}"}]}]}
    t0 = time.time()
    try:
        r = requests.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=15.0)
        dt = time.time() - t0
        status_codes.append(r.status_code)
        if r.status_code == 200:
            success_count += 1
            print(f"  Req {i:2d}/20: HTTP 200 OK ({dt*1000:.0f} ms)")
        else:
            print(f"  Req {i:2d}/20: HTTP {r.status_code} ({r.text[:120]})")
    except Exception as e:
        print(f"  Req {i:2d}/20: EXCEPTION: {e}")
        status_codes.append(-1)
    
    # Nghỉ 500ms giữa các request -> 20 requests mất ~12-15 giây (< 60 giây)
    time.sleep(0.5)

total_duration = time.time() - start_time
print("\n--- KẾT QUẢ KIỂM TRA BILLING THROUGHPUT ---")
print(f"Tổng thời gian: {total_duration:.2f} giây (tốc độ: {20 / (total_duration / 60):.1f} req/phút)")
print(f"Thành công: {success_count}/20 (HTTP 200)")
print(f"Mã lỗi gặp phải: {[c for c in set(status_codes) if c != 200]}")

if 429 in status_codes:
    print("\n[CẢNH BÁO / DỪNG LẠI]: ĐÃ GẶP HTTP 429 RATE LIMIT! Key vẫn ở giới hạn 15 RPM của Free Tier hoặc chưa kích hoạt Billing thành công!")
    sys.exit(2)
elif success_count == 20:
    print("\n[XÁC NHẬN THÀNH CÔNG]: 20/20 requests thành công trong < 1 phút không gặp 429! Xác nhận Billing Tier 1 đã có hiệu lực!")
    sys.exit(0)
else:
    print("\n[CẢNH BÁO]: Có lỗi khác không phải 429, cần kiểm tra lại.")
    sys.exit(3)
