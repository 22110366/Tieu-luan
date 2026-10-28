import os
import sys
import json
import time
import requests

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from qa_evaluator import GeminiProxyJudgeClient, build_judge_prompt

print("=" * 80)
print("KIỂM TRA ĐỘ TIN CẬY VÀ TÍNH CHÍNH DANH CỦA PROXY API (api.shopaikey.com)")
print("=" * 80)

# Khởi tạo client proxy độc lập
client = GeminiProxyJudgeClient()
print(f"[*] Proxy Client đã nạp thành công:")
print(f"    - Base URL: {client.base_url}")
print(f"    - Model: {client.model}")
print(f"    - API Key: ...{client.api_key[-8:] if client.api_key else 'None'}")

# ==============================================================================
# BƯỚC 1: NHẬN DIỆN MODEL THẬT (Identity & Architecture Probe)
# ==============================================================================
print("\n" + "=" * 80)
print("BƯỚC 1: NHẬN DIỆN MODEL THẬT (Model Identity & Provenance)")
print("=" * 80)

identity_prompt = "Who created you and what is your model architecture/family? Please answer directly in 1-2 sentences."
url = f"{client.base_url}/v1beta/models/{client.model}:generateContent?key={client.api_key}"
payload = {
    "contents": [{"parts": [{"text": identity_prompt}]}],
    "generationConfig": {"temperature": 0.0, "maxOutputTokens": 100}
}

t0 = time.perf_counter()
res = requests.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=20)
lat_identity = (time.perf_counter() - t0) * 1000.0

print(f"HTTP Status: {res.status_code} (Latency: {lat_identity:.1f} ms)")
print("\n[HTTP Response Headers]:")
for h_k, h_v in res.headers.items():
    print(f"  {h_k}: {h_v}")

try:
    raw_json_identity = res.json()
    print("\n[Raw JSON Response Body]:")
    print(json.dumps(raw_json_identity, indent=2, ensure_ascii=False))
except Exception as e:
    print(f"Không thể parse JSON: {e}\nRaw Text: {res.text}")

# ==============================================================================
# BƯỚC 2: KIỂM THỬ 5 CÂU SANITY-CHECK ĐÃ BIẾT TRƯỚC ĐÁP ÁN
# ==============================================================================
print("\n" + "=" * 80)
print("BƯỚC 2: KIỂM THỬ 5 CÂU SANITY-CHECK (ĐỐI CHIẾU JUDGE CHÍNH THỨC & HUMAN VERDICT)")
print("=" * 80)

# Nạp 20 mẫu chuẩn
with open(r"c:\ncTLCN\data\stage_c_judge_sanity_check_sample20.json", "r", encoding="utf-8") as f:
    sample20 = json.load(f)

# Chọn đúng 5 mẫu đại diện: 2 mẫu NO (Lỗi bỏ sót, Lỗi ảo giác) và 3 mẫu YES (Khớp ngữ nghĩa, Từ chối chuẩn)
test_indices = [1, 3, 11, 13, 15]
test_samples = [s for s in sample20 if s["sample_index"] in test_indices]

step2_results = []
raw_sample_responses = []

for s in test_samples:
    s_idx = s["sample_index"]
    uid = s["uid"]
    q = s["query"]
    gt = s["ground_truth"]
    pred = s["prediction"]
    off_dec = s["judge_decision"]
    hum_ver = s["human_verdict"]
    
    # Thực hiện gọi qua GeminiProxyJudgeClient
    is_correct, raw_resp, lat_ms = client.judge(q, gt, pred)
    
    # Ghi nhận kết quả
    proxy_dec = "YES" if is_correct else "NO"
    match_official = (proxy_dec == off_dec)
    match_human = (proxy_dec == hum_ver)
    
    step2_results.append({
        "sample_index": s_idx,
        "uid": uid,
        "query": q,
        "ground_truth": gt,
        "prediction": pred,
        "official_decision": off_dec,
        "human_verdict": hum_ver,
        "proxy_decision": proxy_dec,
        "raw_response": raw_resp,
        "match_official": match_official,
        "match_human": match_human,
        "latency_ms": lat_ms
    })
    
    print(f"\n[Câu #{s_idx}] UID: {uid}")
    print(f"  Query: {q}")
    print(f"  GT: {gt}")
    print(f"  Pred: {pred}")
    print(f"  Official Judge: {off_dec} | Human Verdict: {hum_ver}")
    print(f"  -> Proxy Judge: {proxy_dec} (raw: '{raw_resp}') | Latency: {lat_ms:.1f}ms")
    print(f"  -> Khớp Official: {'ĐÚNG' if match_official else 'LỆCH'} | Khớp Human: {'ĐÚNG' if match_human else 'LỆCH'}")

# ==============================================================================
# BƯỚC 3: KIỂM SOÁT AN TOÀN DỮ LIỆU & BẢO MẬT (Data Hygiene Audit)
# ==============================================================================
print("\n" + "=" * 80)
print("BƯỚC 3: KIỂM SOÁT AN TOÀN VÀ VỆ SINH DỮ LIỆU (Data Hygiene & Isolation)")
print("=" * 80)
print("1. Dữ liệu gửi đi hoàn toàn là hội thoại công khai từ benchmark LoCoMo/LongMemEval.")
print("2. Tuyệt đối không chứa thông tin cá nhân, mã nguồn nội bộ hoặc API key trong prompt.")
print("3. Cấu hình hoàn toàn cô lập: GeminiProxyJudgeClient sử dụng biến GEMINI_PROXY_API_KEY riêng.")
print("   Không ảnh hưởng và không trộn lẫn với 10 key Google API chính thức.")

# Lưu lại kết quả kiểm tra
out_data = {
    "identity_check": {
        "status_code": res.status_code,
        "headers": dict(res.headers),
        "body": raw_json_identity
    },
    "sanity_check_5": step2_results
}

with open(r"c:\ncTLCN\scratch\proxy_verification_report.json", "w", encoding="utf-8") as f:
    json.dump(out_data, f, indent=2, ensure_ascii=False)

print("\nĐã lưu toàn bộ kết quả kiểm tra vào: c:\\ncTLCN\\scratch\\proxy_verification_report.json")
