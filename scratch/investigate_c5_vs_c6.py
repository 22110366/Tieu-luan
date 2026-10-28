import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

log_path = 'data/benchmark_stage_b_runs.jsonl'
with open(log_path, 'r', encoding='utf-8') as f:
    records = [json.loads(line) for line in f if line.strip()]

c5_recs = {r['uid']: r for r in records if r.get('config') == 'C5_PROPOSED_V1_STRICT'}
c6_recs = {r['uid']: r for r in records if r.get('config') == 'C6_PROPOSED_V2_MACRO'}

print("=" * 80)
print(f"ĐIỀU TRA CHI TIẾT MẪU ĐỐI CHỨNG C5 vs C6 (N={len(c5_recs)} câu)")
print("=" * 80)

# 1. So sánh ở tầng Gating
gating_diffs = []
prompt_tokens_diffs = []
gating_tokens_diffs = []

common_uids = list(c5_recs.keys())

for uid in common_uids:
    r5 = c5_recs[uid]
    r6 = c6_recs[uid]
    
    diff_fields = []
    for f_name in ['gating_decision', 'gating_zone', 'target_store', 'tier_used']:
        v5 = r5.get(f_name)
        v6 = r6.get(f_name)
        if v5 != v6:
            diff_fields.append((f_name, v5, v6))
            
    if diff_fields:
        gating_diffs.append((uid, diff_fields))
        
    p_tok5 = r5.get('tokens_prompt_gen')
    p_tok6 = r6.get('tokens_prompt_gen')
    if p_tok5 != p_tok6:
        prompt_tokens_diffs.append((uid, p_tok5, p_tok6))
        
    g_tok5 = r5.get('tokens_gating')
    g_tok6 = r6.get('tokens_gating')
    if g_tok5 != g_tok6:
        gating_tokens_diffs.append((uid, g_tok5, g_tok6))

print(f"\n1. KẾT QUẢ SO SÁNH TẦNG GATING:")
print(f"   - Số câu có Gating khác nhau (decision, zone, target_store, tier_used): {len(gating_diffs)} / {len(common_uids)}")
if gating_diffs:
    print("   -> CÁC CÂU CÓ GATING KHÁC NHAU:")
    for uid, diffs in gating_diffs:
        print(f"      + UID: {uid} -> {diffs}")
else:
    print("   -> XÁC NHẬN: 100% (200/200) QUYẾT ĐỊNH GATING CỦA C5 VÀ C6 HOÀN TOÀN GIỐNG HỆT NHAU!")

print(f"   - Số câu có tokens_prompt_gen khác nhau: {len(prompt_tokens_diffs)} / {len(common_uids)}")
if prompt_tokens_diffs:
    print("   -> CÁC CÂU CÓ PROMPT TOKENS KHÁC NHAU:")
    for uid, t5, t6 in prompt_tokens_diffs:
        print(f"      + UID: {uid} -> C5={t5}, C6={t6}")
else:
    print("   -> XÁC NHẬN: 100% (200/200) tokens_prompt_gen GIỐNG HỆT NHAU!")

print(f"   - Số câu có tokens_gating khác nhau: {len(gating_tokens_diffs)} / {len(common_uids)}")
if gating_tokens_diffs:
    for uid, g5, g6 in gating_tokens_diffs:
        print(f"      + UID: {uid} -> C5={g5}, C6={g6}")

# 2. So sánh ở tầng Generator & Judge
exact_pred_match = 0
diff_pred_count = 0
verdict_diffs = []
diff_details = []

for uid in common_uids:
    r5 = c5_recs[uid]
    r6 = c6_recs[uid]
    
    pred5 = r5.get('prediction_text', '').strip()
    pred6 = r6.get('prediction_text', '').strip()
    
    if pred5 == pred6:
        exact_pred_match += 1
    else:
        diff_pred_count += 1
        
    v5 = r5.get('is_correct')
    v6 = r6.get('is_correct')
    
    if v5 != v6:
        verdict_diffs.append((uid, r5.get('cat_num'), r5.get('question'), r5.get('ground_truth_answer'), pred5, pred6, v5, v6))

print(f"\n2. KẾT QUẢ SO SÁNH TẦNG GENERATOR & JUDGE:")
print(f"   - Số câu Generator sinh ra text CHÍNH XÁC TỪNG TỪ (Exact Match): {exact_pred_match} / 200 ({exact_pred_match/200*100:.1f}%)")
print(f"   - Số câu Generator sinh ra text KHÁC NHAU (Dù context và prompt giống hệt, temp=0.0): {diff_pred_count} / 200 ({diff_pred_count/200*100:.1f}%)")
print(f"   - Số câu Judge phán quyết phán quyết KHÁC NHAU (is_correct khác nhau): {len(verdict_diffs)} / 200 ({len(verdict_diffs)/200*100:.1f}%)")
print(f"     + C6 đúng, C5 sai (b): {sum(1 for _, _, _, _, _, _, v5, v6 in verdict_diffs if v6 and not v5)}")
print(f"     + C5 đúng, C6 sai (c): {sum(1 for _, _, _, _, _, _, v5, v6 in verdict_diffs if v5 and not v6)}")

print(f"\n3. CHI TIẾT CÁC CÂU CÓ PHÁN QUYẾT KHÁC NHAU GIỮA C5 VÀ C6 ({len(verdict_diffs)} câu):")
for idx, (uid, cat, q, gt, p5, p6, v5, v6) in enumerate(verdict_diffs, 1):
    print(f"\n--- [Ca #{idx}] UID: {uid} (Cat {cat}) ---")
    print(f"  Câu hỏi: {q}")
    print(f"  Ground Truth: {gt}")
    print(f"  C5 Pred (Acc={v5}): '{p5}'")
    print(f"  C6 Pred (Acc={v6}): '{p6}'")

# 4. Kiểm tra C1 giữa 2 đợt chạy (contaminated run cũ vs clean run mới)
backup_path = 'data/benchmark_stage_b_runs_contaminated_backup.jsonl'
with open(backup_path, 'r', encoding='utf-8') as f:
    old_records = [json.loads(line) for line in f if line.strip()]
c1_old = {r['uid']: r for r in old_records if r.get('config') == 'C1_FULL_CONTEXT'}
c1_new = {r['uid']: r for r in records if r.get('config') == 'C1_FULL_CONTEXT'}

c1_diff_pred = 0
c1_diff_verdict = 0
for uid in c1_old:
    if uid in c1_new:
        p_old = c1_old[uid].get('prediction_text', '').strip()
        p_new = c1_new[uid].get('prediction_text', '').strip()
        if p_old != p_new:
            c1_diff_pred += 1
        if c1_old[uid].get('is_correct') != c1_new[uid].get('is_correct'):
            c1_diff_verdict += 1

print("\n" + "=" * 80)
print(f"4. BẰNG CHỨNG BỔ SUNG TỪ C1 (RECENCY-TRUNCATED FULL-CONTEXT):")
print(f"   C1 không dùng Gating, nạp toàn bộ lịch sử hội thoại cắt theo budget.")
print(f"   - Số câu C1 sinh text khác nhau giữa 2 lần chạy: {c1_diff_pred} / {len(c1_old)} ({c1_diff_pred/len(c1_old)*100:.1f}%)")
print(f"   - Số câu C1 có Judge phán quyết khác nhau giữa 2 lần chạy: {c1_diff_verdict} / {len(c1_old)} ({c1_diff_verdict/len(c1_old)*100:.1f}%)")
print(f"   - C1 đợt 1 (16/10): 60/200 (30.0%) -> C1 đợt 2 (24/10): 67/200 (33.5%) (+3.5%)")
print("=" * 80)
