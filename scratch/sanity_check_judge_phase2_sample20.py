"""
Script: sanity_check_judge_phase2_sample20.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
Mục đích: Chuẩn bị sẵn bước kiểm tra nhanh (Sanity Check) sau khi Judge Pha 2 hoàn tất.
         Rút ngẫu nhiên 20 câu phân tầng (Stratified Sampling, Seed=42) qua các Category và Cấu hình,
         đối chiếu nhãn is_correct của LLM Judge với thẩm định ngữ nghĩa con người (Human/Agent Audit).
Tiêu chí Mục 7 QUY_TAC:
  - Đồng thuận >= 90% (>= 18/20): LLM Judge tin cậy tuyệt đối, hợp thức hóa kết quả Đợt 1.
  - Đồng thuận 80-90% (16-17/20): Báo cáo song song LLM Judge và Lexical Token F1.
  - Đồng thuận < 80% (< 16/20): Cảnh báo bias hệ thống, bắt buộc tinh chỉnh Prompt Judge.
"""

import json
import os
import random
import sys
from typing import List, Dict, Any

sys.stdout.reconfigure(encoding='utf-8')

def run_sanity_check(master_path: str = r"c:\ncTLCN\data\stage_c_run1_results.jsonl",
                     output_sample_path: str = r"c:\ncTLCN\data\stage_c_judge_sanity_check_sample20.json"):
    print("=" * 80)
    print("KHỞI TẠO SANITY-CHECK 20 CÂU ĐỐI CHIẾU LLM JUDGE PHA 2 (MỤC 7 QUY_TAC)")
    print(f"File nguồn đánh giá: {master_path}")
    print("=" * 80)

    if not os.path.exists(master_path):
        print(f"LỖI: Không tìm thấy file {master_path}!")
        return

    with open(master_path, "r", encoding="utf-8") as f:
        records = [json.loads(line) for line in f if line.strip()]

    print(f"Tổng số bản ghi trong master: {len(records)}")

    # Kiểm tra xem Phase 2 Judge đã chạy chưa
    judged_records = [r for r in records if r.get("judge_decision") in ["YES", "NO"]]
    print(f"Số bản ghi đã có nhãn Judge (YES/NO): {len(judged_records)} / {len(records)}")

    if len(judged_records) == 0:
        print("\n[CẢNH BÁO] Chưa có bản ghi nào được chấm bởi LLM Judge!")
        print("Script này được thiết kế để chạy NGAY SAU KHI Judge Pha 2 hoàn tất.")
        print("Đang tiến hành trích xuất trước danh sách 20 câu phân tầng cố định (Seed=42) sẵn sàng...")

    # Cố định random seed 42 để đảm bảo khả năng tái lập 100%
    rng = random.Random(42)

    # Phân tầng theo Category và Cấu hình để kiểm tra toàn diện:
    # Cat 1 (Multi-hop): 3 câu (C1, C2, C3)
    # Cat 2 (Temporal): 3 câu (C1, C2, C3)
    # Cat 3 (Open-domain/Inference): 2 câu (C1, C2)
    # Cat 4 (Single-hop factual): 4 câu (1 C1, 2 C2, 1 C3)
    # Cat 5 (Adversarial/Non-event): 4 câu (1 C1, 2 C2, 1 C3)
    # LongMemEval Abstention: 2 câu (1 C1, 1 C3)
    # LongMemEval Factual: 2 câu (1 C2, 1 C3)
    # Tổng cộng = 3 + 3 + 2 + 4 + 4 + 2 + 2 = 20 câu

    selected = []

    def sample_from_pool(pool: List[Dict[str, Any]], count: int, desc: str) -> List[Dict[str, Any]]:
        if len(pool) < count:
            print(f"[Cảnh báo] Pool cho {desc} chỉ có {len(pool)} câu (yêu cầu {count})")
            return pool
        p_copy = list(pool)
        rng.shuffle(p_copy)
        return p_copy[:count]

    # 1. Cat 1 (3 câu)
    for cfg in ["C1_FULL_CONTEXT", "C2_ALWAYS_RETRIEVE_TOP_K", "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF"]:
        pool = [r for r in records if r.get("config") == cfg and r.get("category") == 1]
        selected.extend(sample_from_pool(pool, 1, f"Cat 1 {cfg[:7]}"))

    # 2. Cat 2 (3 câu)
    for cfg in ["C1_FULL_CONTEXT", "C2_ALWAYS_RETRIEVE_TOP_K", "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF"]:
        pool = [r for r in records if r.get("config") == cfg and r.get("category") == 2]
        selected.extend(sample_from_pool(pool, 1, f"Cat 2 {cfg[:7]}"))

    # 3. Cat 3 (2 câu)
    for cfg in ["C1_FULL_CONTEXT", "C2_ALWAYS_RETRIEVE_TOP_K"]:
        pool = [r for r in records if r.get("config") == cfg and r.get("category") == 3]
        selected.extend(sample_from_pool(pool, 1, f"Cat 3 {cfg[:7]}"))

    # 4. Cat 4 (4 câu)
    c1_c4 = [r for r in records if r.get("config") == "C1_FULL_CONTEXT" and r.get("category") == 4]
    c2_c4 = [r for r in records if r.get("config") == "C2_ALWAYS_RETRIEVE_TOP_K" and r.get("category") == 4]
    c3_c4 = [r for r in records if r.get("config") == "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF" and r.get("category") == 4]
    selected.extend(sample_from_pool(c1_c4, 1, "Cat 4 C1"))
    selected.extend(sample_from_pool(c2_c4, 2, "Cat 4 C2"))
    selected.extend(sample_from_pool(c3_c4, 1, "Cat 4 C3"))

    # 5. Cat 5 (4 câu)
    c1_c5 = [r for r in records if r.get("config") == "C1_FULL_CONTEXT" and r.get("category") == 5]
    c2_c5 = [r for r in records if r.get("config") == "C2_ALWAYS_RETRIEVE_TOP_K" and r.get("category") == 5]
    c3_c5 = [r for r in records if r.get("config") == "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF" and r.get("category") == 5]
    selected.extend(sample_from_pool(c1_c5, 1, "Cat 5 C1"))
    selected.extend(sample_from_pool(c2_c5, 2, "Cat 5 C2"))
    selected.extend(sample_from_pool(c3_c5, 1, "Cat 5 C3"))

    # 6. LongMemEval Abstention (2 câu)
    lm_abs_c1 = [r for r in records if r.get("config") == "C1_FULL_CONTEXT" and "abstention" in str(r.get("category", "")).lower()]
    lm_abs_c3 = [r for r in records if r.get("config") == "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF" and "abstention" in str(r.get("category", "")).lower()]
    selected.extend(sample_from_pool(lm_abs_c1, 1, "LongMem Abs C1"))
    selected.extend(sample_from_pool(lm_abs_c3, 1, "LongMem Abs C3"))

    # 7. LongMemEval Factual (2 câu)
    lm_fact_c2 = [r for r in records if r.get("config") == "C2_ALWAYS_RETRIEVE_TOP_K" and "factual" in str(r.get("category", "")).lower()]
    lm_fact_c3 = [r for r in records if r.get("config") == "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF" and "factual" in str(r.get("category", "")).lower()]
    selected.extend(sample_from_pool(lm_fact_c2, 1, "LongMem Fact C2"))
    selected.extend(sample_from_pool(lm_fact_c3, 1, "LongMem Fact C3"))

    print(f"\nTổng số câu mẫu đã rút ra: {len(selected)} câu (kỳ vọng: đúng 20 câu)")
    assert len(selected) == 20, f"Sai số mẫu: {len(selected)} != 20!"

    # Định dạng dữ liệu mẫu thẩm định
    sample_data = []
    print("\n" + "=" * 100)
    print(f"{'#':<3} | {'Cấu hình':<10} | {'Category':<15} | {'UID':<25} | {'Token F1':<8} | {'Judge':<7}")
    print("=" * 100)

    for idx, r in enumerate(selected, 1):
        uid = r.get("uid", "")
        cfg = r.get("config", "")
        cat = str(r.get("category", ""))
        f1 = float(r.get("f1", 0.0))
        judge_dec = r.get("judge_decision", "PENDING")
        q = r.get("query", "")
        gold = r.get("ground_truth", "")
        pred = r.get("prediction", "")

        sample_data.append({
            "sample_index": idx,
            "uid": uid,
            "config": cfg,
            "category": cat,
            "query": q,
            "ground_truth": gold,
            "prediction": pred,
            "token_f1": f1,
            "prompt_tokens": r.get("prompt_tokens", 0),
            "judge_decision": judge_dec,
            "is_correct_judge": r.get("is_correct", False),
            "human_verdict": None, # Sẽ điền YES/NO khi đối chiếu
            "human_rationale": ""
        })

        print(f"{idx:<3} | {cfg[:10]:<10} | {cat[:15]:<15} | {uid[:25]:<25} | {f1:<8.4f} | {judge_dec:<7}")

    print("=" * 100)

    # Lưu ra file JSON mẫu (human_verdict luôn là None)
    with open(output_sample_path, "w", encoding="utf-8") as f_out:
        json.dump(sample_data, f_out, ensure_ascii=False, indent=2)

    # Xuất Phiếu Thẩm Định Thủ Công (Markdown Card Sheet) cho Người Đọc (Lawcy)
    md_sheet_path = r"c:\ncTLCN\data\stage_c_judge_sanity_check_sheet.md"
    with open(md_sheet_path, "w", encoding="utf-8") as f_md:
        f_md.write("# PHIẾU THẨM ĐỊNH THỦ CÔNG 20 CÂU ĐỐI SOÁT LLM JUDGE (MỤC 7 QUY_TAC)\n\n")
        f_md.write("**Người thực hiện thẩm định:** Người thật (Lawcy / Phạm Quốc Long)\n")
        f_md.write("**Nguyên tắc học thuật:** TUYỆT ĐỐI KHÔNG DÙNG AI ĐỂ TỰ ĐỘNG GÁN NHÃN CỘT NÀY. Người thật đọc kỹ Ground Truth và Prediction để cho điểm.\n\n")
        f_md.write("---\n\n")

        for s in sample_data:
            f_md.write(f"### Câu #{s['sample_index']}: [{s['config'][:7]}] {s['uid']} (Cat: {s['category']})\n")
            f_md.write(f"- **User Question:** {s['query']}\n")
            f_md.write(f"- **Ground Truth:** {s['ground_truth']}\n")
            f_md.write(f"- **Model Prediction (gemma2:9b):** {s['prediction']}\n")
            f_md.write(f"- **Lexical Token F1:** {s['token_f1']:.4f}\n")
            f_md.write(f"- **LLM Judge Decision:** `{s['judge_decision']}`\n")
            f_md.write(f"- **Human Verdict (Lawcy điền):** `[ ] YES  /  [ ] NO`\n")
            f_md.write(f"- **Ghi chú / Lý do:** \n\n")
            f_md.write("---\n\n")

    print(f"\nĐã lưu danh sách 20 câu kiểm toán dạng JSON vào: {output_sample_path}")
    print(f"Đã xuất PHIẾU CHẤM THỦ CÔNG MARKDOWN cho Lawcy tại: {md_sheet_path}")
    print("\n" + "=" * 80)
    print("CAM KẾT HỌC THUẬT: Cột 'Human Verdict' để TRỐNG 100% (None).")
    print("TUYỆT ĐỐI KHÔNG DÙNG BẤT KỲ LLM NÀO ĐỂ TỰ ĐỘNG GÁN NHÃN.")
    print("Khi Judge Pha 2 chạy xong, Lawcy sẽ đọc trực tiếp phiếu chấm trên và điền kết quả.")
    print("=" * 80)

if __name__ == "__main__":
    run_sanity_check()
