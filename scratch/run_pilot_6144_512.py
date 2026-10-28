import json
import sys
import time
import requests

sys.stdout.reconfigure(encoding='utf-8')

samples = json.load(open('c:/ncTLCN/data/sanity_check_10_samples.json', 'r', encoding='utf-8'))
old_results = json.load(open('c:/ncTLCN/data/sanity_check_10_results.json', 'r', encoding='utf-8'))
old_by_uid = {r["uid"]: r for r in old_results}

url = "http://localhost:11434/api/generate"

print("=" * 90)
print("CHẠY 10 CÂU PILOT VỚI CẤU HÌNH CHÍNH THỨC C1: NUM_CTX=6144 & NUM_PREDICT=512")
print("=" * 90)

new_results = []

for idx, s in enumerate(samples, 1):
    uid = s["uid"]
    cat = s["cat_num"]
    old_rec = old_by_uid[uid]
    old_ans = old_rec["gemma2_response"].strip()
    
    t0 = time.perf_counter()
    res = requests.post(
        url,
        json={
            "model": "gemma2:9b",
            "prompt": s["prompt"],
            "stream": False,
            "options": {
                "num_gpu": 999,
                "temperature": 0.0,
                "num_ctx": 6144,
                "num_predict": 512,
            }
        },
        timeout=120.0
    )
    dur = time.perf_counter() - t0
    
    d = res.json()
    new_ans = d.get("response", "").strip()
    p_cnt = d.get("prompt_eval_count", 0)
    e_cnt = d.get("eval_count", 0)
    
    # Check if ends properly (with punctuation)
    has_proper_ending = new_ans.endswith(('.', '!', '?', '"', "'"))
    
    print(f"\n[{idx:02d}/10] Cat {cat} | {uid} (Prompt: {p_cnt} tok, Gen: {e_cnt} tok, {dur:.2f}s)")
    print(f"      Q: {s['question'][:65]}...")
    print(f"      Ans mới (6144/512): {new_ans[:85]}...")
    print(f"      -> Kết thúc hoàn chỉnh (không cụt): {has_proper_ending}")
    
    new_results.append({
        "sample_index": idx,
        "uid": uid,
        "cat_num": cat,
        "question": s["question"],
        "ground_truth": s["ground_truth_answer"],
        "prompt_tokens": p_cnt,
        "eval_tokens": e_cnt,
        "old_ans_8192": old_ans,
        "new_ans_6144": new_ans,
        "has_proper_ending": has_proper_ending,
        "duration_s": round(dur, 2),
    })

with open('c:/ncTLCN/data/sanity_check_6144_results.json', 'w', encoding='utf-8') as f:
    json.dump(new_results, f, indent=2, ensure_ascii=False)

print("\n" + "=" * 90)
all_complete = all(r["has_proper_ending"] for r in new_results)
print(f"KẾT QUẢ: 10/10 CÂU HOÀN THÀNH TRỌN VẸN KHÔNG CỤT: {all_complete}")
print("=" * 90)
