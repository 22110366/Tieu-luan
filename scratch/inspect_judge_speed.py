# -*- coding: utf-8 -*-
import json
import sys
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')

sources = Counter()
latencies = []
errors = 0
recent_records = []

with open('data/stage_c_cut2_results.jsonl', 'r', encoding='utf-8') as f:
    for line in f:
        d = json.loads(line)
        if d.get('judge_decision') in ['YES', 'NO']:
            sources[d.get('judge_source')] += 1
            lat = d.get('judge_latency_ms', 0)
            if lat > 0:
                latencies.append(lat)
            recent_records.append(d)

print(f"Total judged: {len(recent_records)}")
print(f"Sources: {dict(sources)}")
if latencies:
    print(f"Latency: Avg={sum(latencies)/len(latencies):.1f}ms | Min={min(latencies):.1f}ms | Max={max(latencies):.1f}ms")
    print(f"Last 20 latencies: {[round(x, 1) for x in latencies[-20:]]}")
    print(f"Last 20 sources: {[r.get('judge_source') for r in recent_records[-20:]]}")
