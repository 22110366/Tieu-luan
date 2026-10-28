import json
import collections
import sys

sys.stdout.reconfigure(encoding='utf-8')

q_path = r"c:\ncTLCN\data\stage_c_cut1_questions.json"
with open(q_path, "r", encoding="utf-8") as f:
    questions = json.load(f)

print(f"Tổng số câu hỏi trong Lát cắt 1: {len(questions)}")

# Thống kê theo conversation / sample_id
conv_stats = collections.defaultdict(lambda: collections.defaultdict(int))
for q in questions:
    cid = q.get("sample_id", q.get("conversation_id", "unknown"))
    cat = str(q.get("category", "other"))
    conv_stats[cid][cat] += 1
    conv_stats[cid]["total"] += 1

print("\n" + "=" * 90)
print(f"{'Conversation ID':<25} | {'Cat 1':<6} | {'Cat 2':<6} | {'Cat 3':<6} | {'Cat 4':<6} | {'Cat 5':<6} | {'Others':<8} | {'Total':<6}")
print("=" * 90)

for cid in sorted(conv_stats.keys()):
    d = conv_stats[cid]
    others = sum(v for k, v in d.items() if k not in ["1", "2", "3", "4", "5", "total"])
    print(f"{cid:<25} | {d['1']:<6} | {d['2']:<6} | {d['3']:<6} | {d['4']:<6} | {d['5']:<6} | {others:<8} | {d['total']:<6}")

print("=" * 90)

# Đánh giá 3-Fold split theo gợi ý của người dùng:
# Fold 1: conv-41, conv-42, conv-43
# Fold 2: conv-44, conv-47 (+ LongMemEval 1-50?)
# Fold 3: conv-48, conv-49, conv-50 (+ LongMemEval 51-100?)
# Hoặc chia đều:
print("\n--- THỬ NGHIỆM PHÂN CHIA 3 FOLD ---")

# Thử nghiệm Option A:
# F1: conv-41, conv-42, conv-43 + 33 câu LongMem
# F2: conv-44, conv-47, conv-48 + 33 câu LongMem
# F3: conv-49, conv-50 + 34 câu LongMem
# Hoặc nhóm thuần conv:
# F1: conv-41, conv-42, conv-43 (3 convs)
# F2: conv-44, conv-47 (2 convs dài)
# F3: conv-48, conv-49, conv-50 (3 convs)
