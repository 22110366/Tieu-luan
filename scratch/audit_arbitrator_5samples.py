import os
import requests
import json
import sys
import time
from dotenv import load_dotenv

load_dotenv(r"c:\ncTLCN\.env")
sys.path.insert(0, r"c:\ncTLCN")

from retrieval_gating import build_ta_are_prompt

path = r"c:\ncTLCN\data\stage_c_run2_results.jsonl"
with open(path, "r", encoding="utf-8") as f:
    records = [json.loads(line) for line in f if line.strip()]

c5_t2 = [r for r in records if r.get("config") == "C5_PROPOSED_V1_STRICT" and r.get("tier_used") == 2]

# 5 mẫu đại diện từ 210 ca Tầng 2 của C5
selected_uids = [
    "conv-41_qa_0004_cat2",
    "conv-41_qa_0009_cat1",
    "conv-48_qa_0175_cat4",
    "conv-49_qa_0057_cat3",
    "longmem_80ec1f4f_abs"
]

samples = [r for r in c5_t2 if r.get("uid") in selected_uids]
k = os.getenv("GEMINI_PROXY_API_KEY")
base_url = os.getenv("GEMINI_PROXY_BASE_URL")
url = f"{base_url}/v1beta/models/gemini-3.5-flash-lite:generateContent?key={k}"

print(f"Bắt đầu kiểm toán chi tiết 5 mẫu Tầng 2 với Gemini API...")

results = []
for idx, s in enumerate(samples, 1):
    q = s["query"]
    uid = s["uid"]
    zone = s.get("gating_zone")
    s1 = s.get("gating_s1")
    ds = s.get("gating_delta_s")
    cat = s.get("category")
    
    prompt_official = build_ta_are_prompt(q)
    
    # Lượt 1: Phán quyết nguyên văn
    payload1 = {
        "contents": [{"parts": [{"text": prompt_official}]}],
        "generationConfig": {"temperature": 0.0, "maxOutputTokens": 10}
    }
    t0 = time.time()
    try:
        r1 = requests.post(url, json=payload1, timeout=25.0)
        lat1 = (time.time() - t0) * 1000.0
        if r1.status_code == 200:
            parts = r1.json()["candidates"][0]["content"]["parts"]
            res_official = parts[-1]["text"].strip()
        else:
            res_official = f"ERR_{r1.status_code}: {r1.text[:100]}"
    except Exception as e:
        lat1 = 0
        res_official = f"EXC: {e}"

    time.sleep(1.0)

    # Lượt 2: Yêu cầu giải thích lý do cụ thể
    prompt_explain = prompt_official + "\nSau quyết định, hãy giải thích ngắn gọn 1-2 câu lý do tại sao chọn YES hoặc NO dựa trên nội dung cụ thể của câu hỏi."
    payload2 = {
        "contents": [{"parts": [{"text": prompt_explain}]}],
        "generationConfig": {"temperature": 0.0, "maxOutputTokens": 200}
    }
    t1 = time.time()
    try:
        r2 = requests.post(url, json=payload2, timeout=25.0)
        lat2 = (time.time() - t1) * 1000.0
        if r2.status_code == 200:
            parts2 = r2.json()["candidates"][0]["content"]["parts"]
            res_explain = parts2[-1]["text"].strip()
        else:
            res_explain = f"ERR_{r2.status_code}: {r2.text[:100]}"
    except Exception as e:
        lat2 = 0
        res_explain = f"EXC: {e}"

    print(f"\n--- [MẪU {idx}/5] UID: {uid} (Cat: {cat}) ---")
    print(f"Câu hỏi: {q}")
    print(f"Zone: {zone} | s1: {s1} | delta_s: {ds}")
    print(f"Phán quyết thô (maxOutputTokens=10): '{res_official}' ({lat1:.1f}ms)")
    print(f"Giải thích chi tiết: '{res_explain}' ({lat2:.1f}ms)")
    
    results.append({
        "sample_index": idx,
        "uid": uid,
        "category": cat,
        "zone": zone,
        "s1": s1,
        "delta_s": ds,
        "query": q,
        "official_response": res_official,
        "explain_response": res_explain,
        "prompt_sent": prompt_official
    })
    time.sleep(1.0)

out_file = r"c:\ncTLCN\scratch\audit_arbitrator_5samples_results.json"
with open(out_file, "w", encoding="utf-8") as f_out:
    json.dump(results, f_out, indent=2, ensure_ascii=False)

print(f"\nHoàn tất kiểm toán 5 mẫu! Đã lưu kết quả vào {out_file}")
