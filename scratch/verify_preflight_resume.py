import os
import sys
import requests
import chromadb

if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

print("=" * 80)
print("KIỂM TRA TIỀN TRẠM 3 BƯỚC TRƯỚC KHI RESUME GIAI ĐOẠN B LẦN 3")
print("=" * 80)

# Bước 1: Test cả 5 key
model = "gemini-3.5-flash-lite"
keys = []
with open(".env", "r", encoding="utf-8") as f:
    for line in f:
        if line.startswith("GEMINI_API_KEY"):
            k = line.strip().split("=", 1)[1].strip('"').strip("'")
            if k and k not in keys:
                keys.append(k)

print(f"\n[BƯỚC 1] Kiểm tra {len(keys)} API keys với mô hình {model}:")
all_keys_ok = True
for i, k in enumerate(keys, 1):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={k}"
    try:
        r = requests.post(url, json={"contents": [{"parts": [{"text": "Hello"}]}]}, timeout=10.0)
        status_ok = (r.status_code == 200)
        if not status_ok:
            all_keys_ok = False
        print(f"  - Key #{i} (...{k[-6:]}): HTTP {r.status_code} -> {'OK' if status_ok else 'FAIL: ' + r.text[:120]}")
    except Exception as e:
        all_keys_ok = False
        print(f"  - Key #{i} (...{k[-6:]}): EXCEPTION -> {e}")

# Bước 2: Đếm số dòng trong file JSONL
log_path = "data/benchmark_stage_b_runs.jsonl"
line_count = 0
if os.path.exists(log_path):
    with open(log_path, "r", encoding="utf-8") as f:
        line_count = sum(1 for _ in f)

print(f"\n[BƯỚC 2] Đếm số dòng trong file checkpoint ({log_path}):")
print(f"  - Số dòng hiện tại: {line_count} câu (Yêu cầu: đúng 84 câu)")
step2_ok = (line_count == 84)

# Bước 3: Đếm traces trong Chroma Store
store_path = "data/benchmark_test_store"
client = chromadb.PersistentClient(path=store_path)
coll = client.get_collection("locomo_test_traces")
chroma_count = coll.count()

print(f"\n[BƯỚC 3] Đếm traces trong Chroma Store ({store_path}):")
print(f"  - Số traces hiện tại: {chroma_count} traces (Yêu cầu: đúng 2,447 traces)")
step3_ok = (chroma_count == 2447)

print("\n" + "=" * 80)
if all_keys_ok and step2_ok and step3_ok:
    print("TỔNG KẾT: CẢ 3 BƯỚC ĐỀU ĐẠT CHUẨN 100% -> SẴN SÀNG KHỞI ĐỘNG RESUME BƯỚC 4!")
else:
    print("TỔNG KẾT: CÓ BƯỚC KHÔNG ĐẠT YÊU CẦU -> DỪNG LẠI!")
print("=" * 80)
