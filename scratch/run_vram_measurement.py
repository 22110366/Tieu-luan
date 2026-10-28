import json
import os
import subprocess
import sys
import time
import requests

sys.stdout.reconfigure(encoding='utf-8')

# Load prompt (a) exactly as in test_ollama_latency.py
raw_path = os.path.join(r"c:\ncTLCN", "data", "locomo10_raw.json")
data = json.load(open(raw_path, "r", encoding="utf-8"))
all_turns = []
for c in data:
    conv = c.get("conversation", {})
    for k, v in conv.items():
        if k.startswith("session_") and not k.endswith("_date_time") and isinstance(v, list):
            dt = conv.get(k + "_date_time", "2023-01-01")
            for t in v:
                all_turns.append(f"- [Memory Date: {dt}] {t.get('speaker', 'USER').upper()}: {t.get('text', '')}")

joined = "\n\n".join(all_turns)
bounded = joined[-27500:]

prompt_a = (
    "You are an AI assistant with access to conversational long-term memory. "
    "Answer the user's question accurately and concisely based on the provided context. "
    "Always respond strictly in English. "
    "If the context does not contain the answer, or if the question has a false premise, state clearly that it is not mentioned.\n\n"
    "Reference Context:\n"
    "### RETRIEVED MEMORY SEGMENTS:\n"
    f"{bounded}\n\n"
    "Question: How did Jolene feel after receiving positive feedback at the virtual conference?\n"
    "Answer:"
)

vram_log_file = r"c:\ncTLCN\vram_log.csv"

# Start nvidia-smi logger
print(f"Bắt đầu ghi log nvidia-smi vào {vram_log_file}...")
cmd = [
    "nvidia-smi",
    "--query-gpu=memory.used,memory.total,utilization.gpu",
    "--format=csv",
    "-l", "1"
]
log_f = open(vram_log_file, "w", encoding="utf-8")
proc = subprocess.Popen(cmd, stdout=log_f, stderr=subprocess.STDOUT)

try:
    time.sleep(2) # Đợi 2s để ghi baseline
    print("Bắt đầu thực hiện 5 lần gọi Prompt (a) tới Ollama (localhost:11434)...")
    for i in range(1, 6):
        t0 = time.perf_counter()
        res = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "gemma2:9b",
                "prompt": prompt_a,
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
        print(f"  [Lần {i}/5] Token in={d.get('prompt_eval_count')}, out={d.get('eval_count')} | Prefill={d.get('prompt_eval_duration', 0)/1e9:.3f}s | Gen={d.get('eval_duration', 0)/1e9:.3f}s | Total API={dur:.3f}s")
        time.sleep(0.5)

    time.sleep(2) # Đợi thêm 2s để bắt trạng thái sau khi gọi
finally:
    proc.terminate()
    try:
        proc.wait(timeout=3)
    except Exception:
        proc.kill()
    log_f.close()
    print("Đã dừng tiến trình nvidia-smi và hoàn tất vram_log.csv.")

# Đọc lại và hiển thị nội dung vram_log.csv
with open(vram_log_file, "r", encoding="utf-8") as f:
    lines = [line.strip() for line in f if line.strip()]

print("\n" + "=" * 60)
print(f"NỘI DUNG LOG THÔ ({len(lines)} dòng từ vram_log.csv):")
print("=" * 60)
for idx, l in enumerate(lines):
    print(f"  [{idx:02d}] {l}")
