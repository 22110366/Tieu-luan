import json
import requests

samples = json.load(open('c:/ncTLCN/data/sanity_check_10_samples.json', 'r', encoding='utf-8'))
s5 = samples[4] # Sample 5
s6 = samples[5] # Sample 6

url = "http://localhost:11434/api/generate"

def call(s, num_ctx, num_predict=128):
    res = requests.post(url, json={
        "model": "gemma2:9b",
        "prompt": s["prompt"],
        "stream": False,
        "options": {
            "num_gpu": 999,
            "temperature": 0.0,
            "num_ctx": num_ctx,
            "num_predict": num_predict,
        }
    })
    d = res.json()
    return d.get("response", "").strip(), d.get("eval_count", 0)

print("TEST SAMPLE 5 (Cat 3):")
ans_8192_a, c1 = call(s5, 8192)
ans_8192_b, c2 = call(s5, 8192)
ans_5120_a, c3 = call(s5, 5120)
ans_5120_b, c4 = call(s5, 5120)

print(f"8192 Run A ({c1} tok): {ans_8192_a}")
print(f"8192 Run B ({c2} tok): {ans_8192_b}")
print(f"5120 Run A ({c3} tok): {ans_5120_a}")
print(f"5120 Run B ({c4} tok): {ans_5120_b}")
print(f"Match 8192 A vs B: {ans_8192_a == ans_8192_b}")
print(f"Match 5120 A vs B: {ans_5120_a == ans_5120_b}")

print("\n" + "=" * 80)
print("TEST SAMPLE 6 (Cat 3) with num_predict=256 (no truncation):")
ans6_8192, c6_1 = call(s6, 8192, 256)
ans6_5120, c6_2 = call(s6, 5120, 256)
print(f"\nSample 6 (8192, {c6_1} tok):\n{ans6_8192}")
print(f"\nSample 6 (5120, {c6_2} tok):\n{ans6_5120}")
