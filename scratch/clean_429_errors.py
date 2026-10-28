import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

master_path = r"c:\ncTLCN\data\stage_c_run1_results.jsonl"
with open(master_path, "r", encoding="utf-8") as f:
    records = [json.loads(line) for line in f if line.strip()]

cleaned_count = 0
for r in records:
    dec = str(r.get("judge_decision", ""))
    if dec.startswith("ERROR: HTTP 429") or dec.startswith("ERROR"):
        r["judge_decision"] = "PENDING_OFFLINE_EVAL"
        r["is_correct"] = False
        r["judge_latency_ms"] = None
        cleaned_count += 1

tmp_path = master_path + ".tmp"
with open(tmp_path, "w", encoding="utf-8") as f:
    for r in records:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

os.replace(tmp_path, master_path)
print(f"Đã dọn sạch {cleaned_count} bản ghi bị gán nhãn 429 error về lại PENDING_OFFLINE_EVAL.")

# Thống kê lại
yes_no = sum(1 for r in records if r.get("judge_decision") in ["YES", "NO"])
pending = sum(1 for r in records if r.get("judge_decision") not in ["YES", "NO"])
print(f"Tổng bản ghi: {len(records)} | Sạch có nhãn YES/NO: {yes_no} | Chờ chấm: {pending}")
