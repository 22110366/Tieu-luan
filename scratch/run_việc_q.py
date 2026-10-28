import json
import sys

sample_path = 'data/stage_b_human_verification_sample.json'
with open(sample_path, 'r', encoding='utf-8') as f:
    sample_data = json.load(f)

lines = []
lines.append("=" * 80)
lines.append("BẢNG ĐỐI CHIẾU THẨM ĐỊNH THỦ CÔNG 20 CÂU MẪU (VIỆC Q)")
lines.append(f"Tổng số mẫu: {len(sample_data)} câu | Phân tầng theo Category & Configuration")
lines.append("=" * 80)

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
        
    lines.append(f"\n--- [MẪU {idx:02d}/20] ID: {q_id} | Cấu hình: {cfg} | Cat {cat} ---")
    lines.append(f"  Câu hỏi: {q}")
    lines.append(f"  Ground Truth: {gt}")
    lines.append(f"  Dự đoán Agent: {pred}")
    lines.append(f"  Lẫn lộn ngôn ngữ: {'CÓ (Câu hỏi Anh, trả lời Việt)' if is_lang_mixed else 'KHÔNG (Tiếng Anh đồng nhất)'}")
    lines.append(f"  LLM Judge: {judge}")

lines.append("\n" + "=" * 80)
lines.append("TỔNG KẾT TIÊU CHÍ LẪN LỘN NGÔN NGỮ:")
lines.append(f"  - Số câu bị lẫn lộn ngôn ngữ: {len(language_mix_cases)} / {len(sample_data)} ({len(language_mix_cases)/len(sample_data)*100:.1f}%)")
lines.append(f"  - Các mẫu bị lẫn lộn ngôn ngữ (Mẫu số): {language_mix_cases}")
lines.append("=" * 80)

with open('scratch/việc_q_output_utf8.txt', 'w', encoding='utf-8') as f:
    f.write("\n".join(lines))

print("Successfully written to scratch/việc_q_output_utf8.txt")
