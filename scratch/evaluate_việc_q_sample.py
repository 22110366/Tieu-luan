import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

sample_path = 'data/stage_b_human_verification_sample.json'
with open(sample_path, 'r', encoding='utf-8') as f:
    sample_data = json.load(f)

print("=" * 80)
print(f"BẢNG ĐỐI CHIẾU THẨM ĐỊNH THỦ CÔNG 20 CÂU MẪU (VIỆC Q)")
print(f"Tổng số mẫu: {len(sample_data)} câu | Phân tầng theo Category & Configuration")
print("=" * 80)

language_mix_cases = []

for idx, item in enumerate(sample_data, 1):
    q_id = item['id']
    cfg = item['config']
    cat = item['cat_num']
    q = item['question']
    gt = item['ground_truth']
    pred = item['prediction']
    judge = item['judge_verdict']
    
    # Kiểm tra lẫn lộn ngôn ngữ: Câu hỏi tiếng Anh nhưng câu trả lời chứa tiếng Việt
    has_vietnamese = any(ord(c) > 127 for c in pred)
    is_q_english = not any(ord(c) > 127 for c in q)
    is_lang_mixed = is_q_english and has_vietnamese
    
    if is_lang_mixed:
        language_mix_cases.append(idx)
        
    print(f"\n--- [MẪU {idx:02d}/20] ID: {q_id} | Cấu hình: {cfg} | Cat {cat} ---")
    print(f"  Câu hỏi: {q}")
    print(f"  Ground Truth: {gt}")
    print(f"  Dự đoán Agent: {pred}")
    print(f"  Lẫn lộn ngôn ngữ: {'CÓ (Câu hỏi Anh, trả lời Việt)' if is_lang_mixed else 'KHÔNG (Tiếng Anh đồng nhất)'}")
    print(f"  LLM Judge: {judge}")

print("\n" + "=" * 80)
print(f"TỔNG KẾT TIÊU CHÍ LẪN LỘN NGÔN NGỮ:")
print(f"  - Số câu bị lẫn lộn ngôn ngữ: {len(language_mix_cases)} / {len(sample_data)} ({len(language_mix_cases)/len(sample_data)*100:.1f}%)")
print(f"  - Các mẫu bị lẫn lộn ngôn ngữ: {language_mix_cases}")
print("=" * 80)
