import json
import re
import sys

if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

vn_chars_pattern = re.compile(r'[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđĐ]')
keyword_patterns = ["Dựa trên", "Thông tin", "không có", "không được", "cung cấp", "ngữ cảnh", "ký ức", "đoạn", "nhắc đến"]

with open('data/benchmark_stage_b_runs.jsonl', 'r', encoding='utf-8') as f:
    records = [json.loads(line) for line in f]

configs = {}
for r in records:
    cfg = r['config']
    if cfg not in configs:
        configs[cfg] = []
    configs[cfg].append(r)

print("=" * 80)
print("BÁO CÁO PHÂN TÍCH CHUYÊN SÂU VIỆC V: CONFOUNDING BIAS VỀ NGÔN NGỮ TRÊN 1,200 RUNS")
print("=" * 80)

print(f"{'Cấu hình':<32} | {'Tổng':<4} | {'Thuần EN':<12} | {'Lẫn TV (Dấu)':<14} | {'Keyword Match':<14}")
print("-" * 80)

summary_table = []

for cfg, r_list in configs.items():
    total = len(r_list)
    en_cnt = 0
    vn_cnt = 0
    kw_cnt = 0
    
    acc_en = []
    acc_vn = []
    
    for r in r_list:
        pred = r.get('prediction_text', '')
        has_vn = bool(vn_chars_pattern.search(pred))
        has_kw = any(w in pred for w in keyword_patterns)
        is_corr = 1 if r.get('is_correct') else 0
        
        if has_vn:
            vn_cnt += 1
            acc_vn.append(is_corr)
        else:
            en_cnt += 1
            acc_en.append(is_corr)
            
        if has_kw:
            kw_cnt += 1
            
    pct_en = (en_cnt / total) * 100
    pct_vn = (vn_cnt / total) * 100
    pct_kw = (kw_cnt / total) * 100
    
    acc_en_val = (sum(acc_en) / len(acc_en) * 100) if acc_en else 0.0
    acc_vn_val = (sum(acc_vn) / len(acc_vn) * 100) if acc_vn else 0.0
    acc_total = (sum(acc_en + acc_vn) / total) * 100
    
    summary_table.append({
        'config': cfg,
        'total': total,
        'en_cnt': en_cnt,
        'pct_en': pct_en,
        'vn_cnt': vn_cnt,
        'pct_vn': pct_vn,
        'kw_cnt': kw_cnt,
        'pct_kw': pct_kw,
        'acc_en': acc_en_val,
        'acc_vn': acc_vn_val,
        'acc_total': acc_total
    })
    
    print(f"{cfg:<32} | {total:<4} | {en_cnt:3d} ({pct_en:5.1f}%) | {vn_cnt:3d} ({pct_vn:5.1f}%) | {kw_cnt:3d} ({pct_kw:5.1f}%)")

print("=" * 80)
print("\nTÁC ĐỘNG CỦA LẪN LỘN NGÔN NGỮ ĐẾN ĐỘ CHÍNH XÁC (ACCURACY) THEO PHÁN QUYẾT JUDGE:")
print(f"{'Cấu hình':<32} | {'Acc Tổng':<10} | {'Acc Thuần EN':<14} | {'Acc Lẫn TV':<14} | {'Delta (VN - EN)':<15}")
print("-" * 80)

for s in summary_table:
    diff = s['acc_vn'] - s['acc_en'] if s['vn_cnt'] > 0 and s['en_cnt'] > 0 else 0.0
    print(f"{s['config']:<32} | {s['acc_total']:5.2f}%    | {s['acc_en']:5.2f}% ({s['en_cnt']:2d})   | {s['acc_vn']:5.2f}% ({s['vn_cnt']:3d})  | {diff:+6.2f}%")

print("=" * 80)
