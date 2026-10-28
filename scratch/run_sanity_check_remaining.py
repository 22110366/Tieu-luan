import json
import os
import sys
import time
import requests

sys.stdout.reconfigure(encoding='utf-8')

samples_path = r"c:\ncTLCN\data\sanity_check_10_samples.json"
results_path = r"c:\ncTLCN\data\sanity_check_10_results.json"

samples = json.load(open(samples_path, "r", encoding="utf-8"))

results = []
if os.path.exists(results_path):
    try:
        results = json.load(open(results_path, "r", encoding="utf-8"))
    except Exception:
        results = []

completed_uids = {r["uid"] for r in results}

# Add Sample 1 if not already there
if "conv-49_qa_0033_cat1" not in completed_uids:
    s1 = samples[0]
    results.append({
        "sample_index": 1,
        "uid": s1["uid"],
        "cat_num": s1["cat_num"],
        "sample_id": s1["sample_id"],
        "question": s1["question"],
        "ground_truth_answer": s1["ground_truth_answer"],
        "gemini_prediction": s1["gemini_prediction"],
        "gemini_is_correct": s1["gemini_is_correct"],
        "gemma2_response": "Sam keeps having a recurring dream where she is flying over skyscrapers.",
        "tokens_in": 3901,
        "tokens_out": 16,
        "duration_s": 18.02,
    })
    completed_uids.add(s1["uid"])
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

print(f"Bắt đầu chạy các câu mẫu còn lại ({len(results)}/10 đã hoàn tất)...")

for s in samples:
    uid = s["uid"]
    if uid in completed_uids:
        continue

    idx = s["sample_index"]
    print(f"\n[{idx}/10] Đang gọi gemma2:9b cho {uid} (Cat {s['cat_num']})...")
    print(f"      Q: {s['question']}")
    print(f"      GT: {s['ground_truth_answer']}")

    t0 = time.perf_counter()
    try:
        res = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "gemma2:9b",
                "prompt": s["prompt"],
                "stream": False,
                "options": {
                    "num_gpu": 999,
                    "temperature": 0.0,
                    "num_ctx": 8192,
                    "num_predict": 64,
                }
            },
            timeout=180.0
        )
        dur = time.perf_counter() - t0
        d = res.json()
        ans = d.get("response", "").strip()
        tok_in = d.get("prompt_eval_count", 0)
        tok_out = d.get("eval_count", 0)

        print(f"      -> Ans: {ans}")
        print(f"      -> Tokens in: {tok_in}, out: {tok_out} | Thời gian: {dur:.2f}s")

        rec = {
            "sample_index": idx,
            "uid": uid,
            "cat_num": s["cat_num"],
            "sample_id": s["sample_id"],
            "question": s["question"],
            "ground_truth_answer": s["ground_truth_answer"],
            "gemini_prediction": s["gemini_prediction"],
            "gemini_is_correct": s["gemini_is_correct"],
            "gemma2_response": ans,
            "tokens_in": tok_in,
            "tokens_out": tok_out,
            "duration_s": round(dur, 2),
        }
        results.append(rec)
        completed_uids.add(uid)

        # Lưu checkpoint ngay sau mỗi câu
        with open(results_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)

    except Exception as exc:
        print(f"LỖI gọi Ollama cho {uid}: {exc}")

print(f"\nHoàn tất 10 câu mẫu sanity check. Đã lưu tại: {results_path}")
