import os
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

p = "data/stage_c_run1_results.jsonl"
if os.path.exists(p):
    with open(p, "r", encoding="utf-8") as f:
        lines = [l for l in f if l.strip()]
    print(f"Tiến độ Đợt 1 hiện tại: {len(lines)}/5,346 bản ghi.")
    if lines:
        last = json.loads(lines[-1])
        print(f"  Bản ghi gần nhất: {last['config']} | {last['uid']} | Acc: {last['is_correct']} | F1: {last['f1']:.3f} | VN: {last['is_vietnamese']}")
else:
    print("Đang khởi tạo các câu đầu tiên...")
