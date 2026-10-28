import json
import sys

# Set stdout to UTF-8
if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

with open('data/stage_b_human_verification_sample.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print(f"Tổng số mẫu: {len(data)}")
matches = sum(1 for item in data if item.get('human_verdict') == item.get('judge_verdict'))
print(f"Độ đồng thuận Human - Judge: {matches}/{len(data)} ({matches/len(data)*100:.1f}%)")

mixed_count = 0
for i, item in enumerate(data, 1):
    pred = item['prediction']
    is_mixed = any(w in pred for w in ["Dựa trên", "Thông tin", "không có", "không được", "cung cấp", "ngữ cảnh"])
    if is_mixed:
        mixed_count += 1

print(f"Số câu lẫn lộn ngôn ngữ (Câu hỏi TA, trả lời TV): {mixed_count}/{len(data)} ({mixed_count/len(data)*100:.1f}%)")

print("\n--- CHI TIẾT 2 CA KHÔNG ĐỒNG THUẬN (MISMATCH) ---")
for i, item in enumerate(data, 1):
    hv = item.get('human_verdict')
    jv = item.get('judge_verdict')
    if hv != jv:
        print(f"\nMẫu #{i}: ID={item['id']} | Cấu hình={item['config']} | Category={item['cat_num']}")
        print(f"  Câu hỏi: {item['question']}")
        print(f"  Ground Truth: {item['ground_truth']}")
        print(f"  Agent sinh: {item['prediction']}")
        print(f"  Judge: {jv} | Human: {hv}")
        print(f"  Ghi chú: {item['human_notes']}")
