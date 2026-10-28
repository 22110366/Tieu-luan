import json
import sys
import time
import requests

sys.stdout.reconfigure(encoding='utf-8')

samples = json.load(open('c:/ncTLCN/data/sanity_check_10_samples.json', 'r', encoding='utf-8'))
url = "http://localhost:11434/api/generate"

print("=" * 90)
print("SO SÁNH 10 CÂU PILOT C1 GIỮA NUM_CTX=8192 VÀ NUM_CTX=5120 (VỚI NUM_PREDICT=128 ĐỦ DÀI)")
print("=" * 90)

results = []

for idx, s in enumerate(samples, 1):
    uid = s["uid"]
    cat = s["cat_num"]
    q = s["question"]
    gt = s["ground_truth_answer"]
    
    # 1. Call 8192
    r1 = requests.post(url, json={
        "model": "gemma2:9b",
        "prompt": s["prompt"],
        "stream": False,
        "options": {"num_gpu": 999, "temperature": 0.0, "num_ctx": 8192, "num_predict": 128}
    }).json()
    ans_8192 = r1.get("response", "").strip()
    tok_8192 = r1.get("eval_count", 0)
    p_cnt = r1.get("prompt_eval_count", 0)
    
    # 2. Call 5120
    r2 = requests.post(url, json={
        "model": "gemma2:9b",
        "prompt": s["prompt"],
        "stream": False,
        "options": {"num_gpu": 999, "temperature": 0.0, "num_ctx": 5120, "num_predict": 128}
    }).json()
    ans_5120 = r2.get("response", "").strip()
    tok_5120 = r2.get("eval_count", 0)
    
    is_match = (ans_8192 == ans_5120)
    print(f"\n[{idx:02d}/10] Cat {cat} | {uid} (Prompt: {p_cnt} tok)")
    print(f"      Q: {q[:70]}...")
    print(f"      Ans 8192 ({tok_8192} tok): {ans_8192[:75]}...")
    print(f"      Ans 5120 ({tok_5120} tok): {ans_5120[:75]}...")
    print(f"      -> Trùng khớp 100%: {is_match}")
    if not is_match:
        print(f"         [DIFF 8192]: {ans_8192}")
        print(f"         [DIFF 5120]: {ans_5120}")
        
    results.append({
        "sample_index": idx,
        "uid": uid,
        "cat_num": cat,
        "question": q,
        "ground_truth": gt,
        "prompt_tokens": p_cnt,
        "tok_8192": tok_8192,
        "tok_5120": tok_5120,
        "ans_8192": ans_8192,
        "ans_5120": ans_5120,
        "is_match": is_match,
    })

with open('c:/ncTLCN/data/full_production_10_comparison.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, indent=2, ensure_ascii=False)

match_count = sum(1 for r in results if r["is_match"])
print("\n" + "=" * 90)
print(f"KẾT QUẢ ĐỐI CHIẾU: {match_count}/10 CÂU TRÙNG KHỚP TUYỆT ĐỐI TỪNG KÝ TỰ")
print("=" * 90)
