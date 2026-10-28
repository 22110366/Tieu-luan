import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

path = r"c:\ncTLCN\data\stage_c_run1_results.jsonl"
with open(path, "r", encoding="utf-8") as f:
    lines = [json.loads(line) for line in f if line.strip()]

updated_count = 0
for r in lines:
    if r.get("judge_decision") in ["YES", "NO"]:
        if "judge_source" not in r:
            r["judge_source"] = "google_direct"
            updated_count += 1

with open(path, "w", encoding="utf-8") as f:
    for r in lines:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

print(f"Đã cập nhật nhãn 'judge_source': 'google_direct' cho {updated_count} bản ghi đã chấm trước đó.")
