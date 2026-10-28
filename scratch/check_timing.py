import json
import os
import datetime

logs = [json.loads(line) for line in open('c:/ncTLCN/data/endurance_test_logs.jsonl', 'r', encoding='utf-8')]
telemetry = [line.strip().split(',') for line in open('c:/ncTLCN/data/endurance_gpu_telemetry.csv', 'r', encoding='utf-8') if line.strip()]

t0_str = telemetry[1][0].strip() # first record timestamp
t0_dt = datetime.datetime.strptime(t0_str, "%Y/%m/%d %H:%M:%S.%f")

print(f"Endurance Test started around: {t0_dt}")

for it in [1, 94, 95, 105, 117, 125, 155, 156, 256, 257, 357]:
    r = logs[it-1]
    est_dt = t0_dt + datetime.timedelta(seconds=r['elapsed_s'])
    print(f"Iter {r['iteration']:3d} | Win {r['window_idx']} | elapsed: {r['elapsed_s']:6.1f}s | Wall: {r['wall_time_s']:5.2f}s | OllamaTot: {r['total_duration_s']:5.2f}s | Est Time: {est_dt.strftime('%H:%M:%S')}")

stat_sanity = os.stat('c:/ncTLCN/data/sanity_check_10_results.json')
mtime_sanity = datetime.datetime.fromtimestamp(stat_sanity.st_mtime)
print(f"\nSanity check 10 results file modified at: {mtime_sanity.strftime('%H:%M:%S')}")
