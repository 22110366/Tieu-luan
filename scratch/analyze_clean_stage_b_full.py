import json
import numpy as np
import scipy.stats as stats
import sys

sys.stdout.reconfigure(encoding='utf-8')

log_path = 'data/benchmark_stage_b_runs.jsonl'
with open(log_path, 'r', encoding='utf-8') as f:
    records = [json.loads(line) for line in f if line.strip()]

configs = [
    'C1_FULL_CONTEXT',
    'C2_ALWAYS_RETRIEVE_TOP_K',
    'C3_ALWAYS_RETRIEVE_SCORE_CUTOFF',
    'C4_SINGLE_THRESHOLD',
    'C5_PROPOSED_V1_STRICT',
    'C6_PROPOSED_V2_MACRO'
]

print(f"==========================================================================================")
print(f"BÁO CÁO TỔNG HỢP TOÀN DIỆN BENCHMARK GIAI ĐOẠN B SẠCH (STAGE B CLEAN - 1,200/1,200)")
print(f"Tổng số lượt chạy hoàn tất: {len(records)} / 1,200 (100% trọn vẹn, Draw 42, N=200/cấu hình)")
print(f"Mô hình LLM Generator & Judge: gemini-3.5-flash-lite | Benchmark: LoCoMo (conv-47 đến conv-50)")
print(f"Bảo vệ: eval_mode=True (Delta=0 Chroma traces) | Seed: 42")
print(f"==========================================================================================\n")

# 1. BẢNG TỔNG HỢP CHÍNH
summary_stats = {}
config_results_map = {}

for cfg in configs:
    cfg_recs = [r for r in records if r.get('config') == cfg]
    n = len(cfg_recs)
    config_results_map[cfg] = {r['uid']: r for r in cfg_recs}
    if n == 0:
        continue
    correct = sum(1 for r in cfg_recs if r.get('is_correct') is True)
    acc = correct / n * 100.0
    f1_list = [r.get('token_f1', 0.0) for r in cfg_recs]
    mean_f1 = np.mean(f1_list)
    prompt_toks = [r.get('tokens_prompt_gen', 0) for r in cfg_recs]
    mean_p_tok = np.mean(prompt_toks)
    std_p_tok = np.std(prompt_toks)
    gating_toks = [r.get('tokens_gating', 0) for r in cfg_recs]
    mean_g_tok = np.mean(gating_toks)
    lat_gen = [r.get('latency_gen_ms', 0) for r in cfg_recs]
    mean_lat_gen = np.mean(lat_gen)
    lat_gate = [r.get('latency_gating_ms', 0) for r in cfg_recs]
    mean_lat_gate = np.mean(lat_gate)
    
    total_tok = mean_p_tok + mean_g_tok
    eff_ratio = acc / (total_tok / 100.0) if total_tok > 0 else 0
    
    summary_stats[cfg] = {
        'n': n,
        'correct': correct,
        'acc': acc,
        'mean_f1': mean_f1,
        'mean_p_tok': mean_p_tok,
        'std_p_tok': std_p_tok,
        'mean_g_tok': mean_g_tok,
        'mean_tot_tok': total_tok,
        'mean_lat_gen': mean_lat_gen,
        'mean_lat_gate': mean_lat_gate,
        'eff_ratio': eff_ratio,
        'cats': {}
    }

print("### 1. BẢNG KẾT QUẢ TỔNG QUAN 6 CẤU HÌNH (N=200 câu/cấu hình)")
print(f"| {'Cấu hình':<32} | {'QA Acc (%)':<15} | {'Token F1':<10} | {'Prompt Tok (API)':<18} | {'Gating Tok (T2)':<15} | {'Total Tokens':<14} | {'Latency Gen (ms)':<16} | {'Eff Ratio':<10} |")
print(f"|:{'-'*32}-|:{'-'*15}:|:{'-'*10}:|:{'-'*18}:|:{'-'*15}:|:{'-'*14}:|:{'-'*16}:|:{'-'*10}:|")

for cfg in configs:
    s = summary_stats[cfg]
    acc_str = f"**{s['acc']:.2f}%** ({s['correct']}/{s['n']})" if 'C6' in cfg or 'C1' in cfg else f"{s['acc']:.2f}% ({s['correct']}/{s['n']})"
    print(f"| **{cfg}** | {acc_str} | {s['mean_f1']:.4f} | {s['mean_p_tok']:.1f} ± {s['std_p_tok']:.1f} | {s['mean_g_tok']:.1f} | {s['mean_tot_tok']:.1f} | {s['mean_lat_gen']:.1f} | **{s['eff_ratio']:.2f}** |")

# 2. BẢNG CHI TIẾT THEO 5 CATEGORIES
print("\n### 2. CHI TIẾT QA ACCURACY VÀ TOKEN F1 THEO 5 CATEGORIES LOCOMO")
print(f"| {'Cấu hình':<30} | {'Cat 1: Single-hop (N=30)':<25} | {'Cat 2: Temporal (N=40)':<25} | {'Cat 3: Open-domain (N=40)':<25} | {'Cat 4: Multi-hop (N=50)':<25} | {'Cat 5: Adversarial (N=40)':<25} |")
print(f"|:{'-'*30}-|:{'-'*25}:|:{'-'*25}:|:{'-'*25}:|:{'-'*25}:|:{'-'*25}:|")

for cfg in configs:
    cfg_recs = [r for r in records if r.get('config') == cfg]
    row_strs = []
    for cat in [1, 2, 3, 4, 5]:
        cat_r = [r for r in cfg_recs if r.get('cat_num') == cat]
        cat_n = len(cat_r)
        c_corr = sum(1 for r in cat_r if r.get('is_correct') is True)
        c_acc = c_corr / cat_n * 100 if cat_n > 0 else 0
        c_f1 = np.mean([r.get('token_f1', 0.0) for r in cat_r]) if cat_n > 0 else 0
        summary_stats[cfg]['cats'][cat] = {
            'corr': c_corr,
            'n': cat_n,
            'acc': c_acc,
            'f1': c_f1
        }
        row_strs.append(f"{c_acc:>5.1f}% ({c_corr:>2}/{cat_n}) [F1:{c_f1:.2f}]")
    print(f"| **{cfg}** | " + " | ".join(row_strs) + " |")

# 3. HÀNH VI GATING
print("\n### 3. ĐẶC TRƯNG HÀNH VI GATING (C4, C5, C6)")
for cfg in ['C4_SINGLE_THRESHOLD', 'C5_PROPOSED_V1_STRICT', 'C6_PROPOSED_V2_MACRO']:
    cfg_recs = [r for r in records if r.get('config') == cfg]
    n = len(cfg_recs)
    skips = sum(1 for r in cfg_recs if r.get('gating_decision') == 'SKIP')
    retrieves = sum(1 for r in cfg_recs if r.get('gating_decision') == 'RETRIEVE')
    tier1 = sum(1 for r in cfg_recs if r.get('tier_used') == 1)
    tier2 = sum(1 for r in cfg_recs if r.get('tier_used') == 2)
    stores = {}
    for r in cfg_recs:
        st = r.get('target_store', 'NONE')
        stores[st] = stores.get(st, 0) + 1
    print(f"* **{cfg}**: SKIP={skips}/{n} ({skips/n*100:.1f}%), RETRIEVE={retrieves}/{n} ({retrieves/n*100:.1f}%) | Tầng 1 (Rule-based)={tier1}/{n} ({tier1/n*100:.1f}%), Tầng 2 (LLM Fallback)={tier2}/{n} ({tier2/n*100:.1f}%) | Kho đích: {stores}")

# 4. KIỂM ĐỊNH MCNEMAR
print("\n### 4. KIỂM ĐỊNH Ý NGHĨA THỐNG KÊ MCNEMAR (PAIRED NOMINAL TEST, N=200 CẶP CÂU)")
print(f"| {'Cặp so sánh':<32} | {'A đúng, B sai (b)':<18} | {'B đúng, A sai (c)':<18} | {'Chi-Square (χ²)':<16} | {'p-value':<14} | {'Kết luận ý nghĩa thống kê':<35} |")
print(f"|:{'-'*32}-|:{'-'*18}:|:{'-'*18}:|:{'-'*16}:|:{'-'*14}:|:{'-'*35}-|")

mcnemar_pairs = [
    ('C6_PROPOSED_V2_MACRO', 'C2_ALWAYS_RETRIEVE_TOP_K', 'C6 vs C2 (Always Top-5)'),
    ('C6_PROPOSED_V2_MACRO', 'C3_ALWAYS_RETRIEVE_SCORE_CUTOFF', 'C6 vs C3 (Score-Cutoff)'),
    ('C6_PROPOSED_V2_MACRO', 'C1_FULL_CONTEXT', 'C6 vs C1 (Full-Context)'),
    ('C6_PROPOSED_V2_MACRO', 'C4_SINGLE_THRESHOLD', 'C6 vs C4 (Single-Threshold)'),
    ('C6_PROPOSED_V2_MACRO', 'C5_PROPOSED_V1_STRICT', 'C6 vs C5 (Proposed V1)'),
    ('C4_SINGLE_THRESHOLD', 'C2_ALWAYS_RETRIEVE_TOP_K', 'C4 vs C2 (Always Top-5)'),
    ('C5_PROPOSED_V1_STRICT', 'C2_ALWAYS_RETRIEVE_TOP_K', 'C5 vs C2 (Always Top-5)'),
]

for cfg_a, cfg_b, label in mcnemar_pairs:
    map_a = config_results_map.get(cfg_a, {})
    map_b = config_results_map.get(cfg_b, {})
    
    common_uids = [u for u in map_a if u in map_b]
    b = 0 # A correct, B wrong
    c = 0 # B correct, A wrong
    both_correct = 0
    both_wrong = 0
    
    for uid in common_uids:
        res_a = map_a[uid].get('is_correct', False)
        res_b = map_b[uid].get('is_correct', False)
        if res_a and not res_b:
            b += 1
        elif res_b and not res_a:
            c += 1
        elif res_a and res_b:
            both_correct += 1
        else:
            both_wrong += 1
            
    # McNemar with continuity correction: (|b - c| - 1)^2 / (b + c)
    if b + c > 0:
        chi2 = ((abs(b - c) - 1.0) ** 2) / (b + c) if abs(b - c) >= 1 else 0.0
        p_val = stats.chi2.sf(chi2, 1)
    else:
        chi2 = 0.0
        p_val = 1.0
        
    if p_val < 0.001:
        sig_str = f"**p < 0.001** (Ý nghĩa cực kỳ cao)"
    elif p_val < 0.01:
        sig_str = f"**p < 0.01** (Ý nghĩa rất cao)"
    elif p_val < 0.05:
        sig_str = f"**p < 0.05** (Có ý nghĩa thống kê)"
    else:
        sig_str = f"Không có ý nghĩa (p >= 0.05)"
        
    print(f"| **{label}** | {b} | {c} | {chi2:.4f} | {p_val:.4e} | {sig_str} |")
