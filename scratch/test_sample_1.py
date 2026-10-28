import json
import requests
import time

samples = json.load(open("data/sanity_check_10_samples.json", "r", encoding="utf-8"))
s1 = samples[0]

print(f"Testing sample 1: {s1['uid']} | {s1['question']}")
t0 = time.perf_counter()
res = requests.post(
    "http://localhost:11434/api/generate",
    json={
        "model": "gemma2:9b",
        "prompt": s1["prompt"],
        "stream": False,
        "options": {
            "num_gpu": 999,
            "temperature": 0.0,
            "num_ctx": 8192,
            "num_predict": 64,
        }
    },
    timeout=120.0
)
dur = time.perf_counter() - t0
d = res.json()
print(f"Duration: {dur:.2f}s | Tokens in: {d.get('prompt_eval_count')} | Tokens out: {d.get('eval_count')}")
print(f"Response: {d.get('response')}")
