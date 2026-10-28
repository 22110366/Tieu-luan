import json

logs = [json.loads(line) for line in open('c:/ncTLCN/data/endurance_test_logs.jsonl', 'r', encoding='utf-8')]
w1 = [r for r in logs if r['window_idx'] == 1]

print(f"Total calls in Window 2 (index 1): {len(w1)}")

outliers = [r for r in w1 if r['total_duration_s'] > 1.5 or r['wall_time_s'] > 3.5]
print(f"Number of outliers with high duration in W2: {len(outliers)}")
print("-" * 100)
for o in outliers:
    diff = o['total_duration_s'] - (o['prompt_eval_duration_s'] + o['eval_duration_s'])
    wall_diff = o['wall_time_s'] - o['total_duration_s']
    print(f"Iter {o['iteration']:3d} | Elapsed {o['elapsed_s']:6.1f}s | Wall: {o['wall_time_s']:6.2f}s | OllamaTot: {o['total_duration_s']:6.2f}s | Prefill: {o['prompt_eval_duration_s']:6.3f}s | Eval: {o['eval_duration_s']:6.3f}s | Unaccounted_in_Ollama: {diff:6.2f}s | HTTP_Overhead: {wall_diff:6.2f}s")

print("-" * 100)
# Check all iterations around the biggest outlier
if outliers:
    max_o = max(outliers, key=lambda x: x['wall_time_s'])
    idx = max_o['iteration']
    print(f"\nContext around max outlier Iteration {idx}:")
    for r in logs:
        if abs(r['iteration'] - idx) <= 3:
            print(f"  Iter {r['iteration']:3d} (Win {r['window_idx']}) | Elapsed {r['elapsed_s']:6.1f}s | Wall: {r['wall_time_s']:6.2f}s | OllamaTot: {r['total_duration_s']:6.2f}s | TPS: {r['tok_per_sec']}")
