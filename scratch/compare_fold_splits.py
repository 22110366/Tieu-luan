import json
import collections
import sys

sys.stdout.reconfigure(encoding='utf-8')

q_path = r"c:\ncTLCN\data\stage_c_cut1_questions.json"
with open(q_path, "r", encoding="utf-8") as f:
    questions = json.load(f)

conv_stats = collections.defaultdict(lambda: collections.defaultdict(int))
for q in questions:
    cid = q.get("sample_id", q.get("conversation_id", "unknown"))
    cat = str(q.get("category", "other"))
    conv_stats[cid][cat] += 1
    conv_stats[cid]["total"] += 1

# LongMemEval 100 câu: 30 abstention, 70 factual
# Phân chia đều LongMemEval: 33 câu Fold 1, 33 câu Fold 2, 34 câu Fold 3 (hoặc giữ LongMemEval là 1 benchmark độc lập theo đúng Mục 5 QUY_TAC)

print("--- THỬ NGHIỆM PHÂN CHIA 3 FOLD TRÊN 8 CUỘC HỘI THOẠI LOCOMO (1.682 CÂU) ---")

# Plan A (Gợi ý của user: 41-43, 44-47, 48-50):
# F1: 41, 42, 43 -> 193 + 260 + 242 = 695 câu (41.3%)
# F2: 44, 47 -> 158 + 190 = 348 câu (20.7%) -> Lệch!
# F3: 48, 49, 50 -> 239 + 196 + 204 = 639 câu (38.0%)

# Plan B (Cân bằng hơn: 3-3-2):
# F1: conv-41, conv-42, conv-44 -> 193 + 260 + 158 = 611 câu (36.3%)
# F2: conv-43, conv-47, conv-49 -> 242 + 190 + 196 = 628 câu (37.3%)
# F3: conv-48, conv-50 (+ 100 LongMemEval) -> 239 + 204 (+ 100) = 543 câu (32.3%)

# Plan C (Tuần tự tối ưu: 3 conv - 2 conv + 1 conv - 2 conv):
# F1: conv-41, conv-42 (193 + 260 = 453) + conv-44 (158) = 611
# F2: conv-43 (242) + conv-47 (190) + conv-49 (196) = 628
# F3: conv-48 (239) + conv-50 (204) = 443 (+ 100 LongMem = 543)

# Plan D (Chuẩn tắc cân đối 3 Fold LoCoMo):
# Fold 1: conv-41, conv-42 (193 + 260 = 453) + 33 LongMem = 486
# Fold 2: conv-43, conv-47 (242 + 190 = 432) + 33 LongMem = 465
# Fold 3: conv-44, conv-48 (158 + 239 = 397) + 34 LongMem = 431
# Fold 4?? Chúng ta cần 3 Fold.

# Hãy kiểm tra phân bố của Plan 1:
# Fold 1: {conv-41, conv-42} -> 453 câu
# Fold 2: {conv-43, conv-44, conv-47} -> 242 + 158 + 190 = 590 câu
# Fold 3: {conv-48, conv-49, conv-50} -> 239 + 196 + 204 = 639 câu
# Nếu cộng 100 câu LongMemEval đều vào 3 fold:
# Fold 1 (+33): 486
# Fold 2 (+33): 623
# Fold 3 (+34): 673

splits = {
    "Split_A (conv-41..43 / 44..47 / 48..50)": [
        ["conv-41", "conv-42", "conv-43"],
        ["conv-44", "conv-47"],
        ["conv-48", "conv-49", "conv-50"]
    ],
    "Split_B_Balanced (41,42 / 43,44,47 / 48,49,50)": [
        ["conv-41", "conv-42"],
        ["conv-43", "conv-44", "conv-47"],
        ["conv-48", "conv-49", "conv-50"]
    ],
    "Split_C_Optimized (41,47,49 / 42,44,50 / 43,48)": [
        ["conv-41", "conv-47", "conv-49"], # 193 + 190 + 196 = 579
        ["conv-42", "conv-44", "conv-50"], # 260 + 158 + 204 = 622
        ["conv-43", "conv-48"]              # 242 + 239 = 481 (+100 LM = 581)
    ]
}

for sname, folds in splits.items():
    print(f"\n=== {sname} ===")
    for f_idx, fold_convs in enumerate(folds, 1):
        f_total = sum(conv_stats[c]["total"] for c in fold_convs)
        cats = {str(k): sum(conv_stats[c][str(k)] for c in fold_convs) for k in range(1, 6)}
        print(f"  Fold {f_idx} ({', '.join(fold_convs)}): Total = {f_total:3d} | Cat1: {cats['1']:2d}, Cat2: {cats['2']:2d}, Cat3: {cats['3']:2d}, Cat4: {cats['4']:3d}, Cat5: {cats['5']:2d}")
