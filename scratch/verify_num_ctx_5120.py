import json
import os
import sys
import time
import requests

sys.stdout.reconfigure(encoding='utf-8')

samples_path = r"c:\ncTLCN\data\sanity_check_10_samples.json"
old_results_path = r"c:\ncTLCN\data\sanity_check_10_results.json"
out_comparison_path = r"c:\ncTLCN\data\sanity_check_5120_comparison.json"

samples = json.load(open(samples_path, "r", encoding="utf-8"))
old_results = json.load(open(old_results_path, "r", encoding="utf-8"))
old_by_uid = {r["uid"]: r for r in old_results}

print("=" * 80)
print("KIỂM CHỨNG TƯƠNG ĐỒNG NUM_CTX=5120 VS NUM_CTX=8192 TRÊN 10 CÂU PILOT C1")
print("Mô hình: gemma2:9b | num_gpu=999 | temperature=0.0 | num_predict=64")
print("=" * 80)

comparison_results = []
all_match = True

for idx, s in enumerate(samples, 1):
    uid = s["uid"]
    old_rec = old_by_uid[uid]
    old_ans = old_rec["gemma2_response"].strip()
    
    print(f"\n[{idx}/10] Đang chạy với num_ctx=5120: {uid} (Cat {s['cat_num']})...")
    
    payload = {
        "model": "gemma2:9b",
        "prompt": s["prompt"],
        "stream": False,
        "options": {
            "num_gpu": 999,
            "temperature": 0.0,
            "num_ctx": 5120,
            "num_predict": 64,
        }
    }
    
    t0 = time.perf_counter()
    res = requests.post("http://localhost:11434/api/generate", json=payload, timeout=120.0)
    dur = time.perf_counter() - t0
    
    if res.status_code != 200:
        print(f"  [LỖI HTTP {res.status_code}]: {res.text}")
        all_match = False
        continue
        
    d = res.json()
    new_ans = d.get("response", "").strip()
    p_cnt = d.get("prompt_eval_count", 0)
    e_cnt = d.get("eval_count", 0)
    
    is_identical = (new_ans == old_ans)
    if not is_identical:
        all_match = False
        print("  [KHÁC BIỆT PHÁT HIỆN]:")
        print(f"    - Cũ (8192): {old_ans}")
        print(f"    - Mới (5120): {new_ans}")
    else:
        print(f"  [MATCH 100%] Đáp án trùng khớp từng ký tự ({p_cnt} in, {e_cnt} out, {dur:.2f}s)")
        print(f"    - Nội dung: {new_ans[:80]}...")
        
    comparison_results.append({
        "sample_index": idx,
        "uid": uid,
        "cat_num": s["cat_num"],
        "question": s["question"],
        "ground_truth": s["ground_truth_answer"],
        "prompt_tokens": p_cnt,
        "eval_tokens_5120": e_cnt,
        "eval_tokens_8192": old_rec.get("tokens_out", 0),
        "response_8192": old_ans,
        "response_5120": new_ans,
        "is_identical": is_identical,
        "duration_s": round(dur, 2),
    })

with open(out_comparison_path, "w", encoding="utf-8") as f:
    json.dump(comparison_results, f, indent=2, ensure_ascii=False)

print("\n" + "=" * 80)
print(f"TỔNG KẾT: {'10/10 CÂU KHỚP TUYỆT ĐỐI 100%' if all_match else 'CÓ CÂU BỊ LỆCH'}")
print(f"Kết quả chi tiết đã lưu vào: {out_comparison_path}")
print("=" * 80)
