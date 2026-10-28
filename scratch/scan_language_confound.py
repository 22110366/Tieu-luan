import json
import re
import sys

if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

vn_chars_pattern = re.compile(r'[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđĐ]')
keyword_patterns = ["Dựa trên", "Thông tin", "không có", "không được", "cung cấp", "ngữ cảnh", "ký ức", "đoạn", "nhắc đến"]

with open('data/benchmark_stage_b_runs.jsonl', 'r', encoding='utf-8') as f:
    lines = [json.loads(line) for line in f]

print(f"Tổng số bản ghi đọc được: {len(lines)}")

configs = {}
for item in lines:
    cfg = item['config']
    if cfg not in configs:
        configs[cfg] = []
    configs[cfg].append(item)

print("\n--- PHÂN LOẠI NGÔN NGỮ THEO TỪNG CẤU HÌNH ---")
for cfg, records in configs.items():
    has_vn_char = 0
    has_keyword = 0
    pure_en = 0
    
    for r in records:
        pred = r.get('prediction_text', '')
        has_vn = bool(vn_chars_pattern.search(pred))
        has_kw = any(w in pred for w in keyword_patterns)
        
        if has_vn:
            has_vn_char += 1
        if has_kw:
            has_keyword += 1
        if not has_vn:
            pure_en += 1
            
    pct_vn = (has_vn_char / len(records)) * 100
    pct_kw = (has_keyword / len(records)) * 100
    pct_en = (pure_en / len(records)) * 100
    print(f"Cấu hình {cfg:30s}: N={len(records)} | Có dấu TV={has_vn_char:3d} ({pct_vn:5.1f}%) | Trùng Keyword={has_keyword:3d} ({pct_kw:5.1f}%) | Thuần EN={pure_en:3d} ({pct_en:5.1f}%)")

