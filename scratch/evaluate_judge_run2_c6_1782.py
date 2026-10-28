"""
Script: scratch/evaluate_judge_run2_c6_1782.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích: Chấm toàn bộ 1.782 câu của cấu hình C6_PROPOSED_V2_MACRO (Giai đoạn C — Đợt 2)
Mô hình Judge: Gemini 3.5 Flash Lite qua Proxy shopaikey
Kỷ luật:
  - Parser siêu bền với Regex Word-Boundary (\bYES\b vs \bNO\b).
  - Checkpoint nguyên tử (.tmp) định kỳ mỗi 10 câu.
  - Báo cáo định kỳ mỗi 200 câu.
  - Question-level retry (tối đa 3 lần).
  - Resumable: tự động bỏ qua các câu đã có nhãn YES/NO.
"""

import os
import sys
import json
import re
import time
from typing import List, Dict, Any

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from qa_evaluator import GeminiProxyJudgeClient

def run_judge_c6_all(results_path: str = r"c:\ncTLCN\data\stage_c_run2_results.jsonl"):
    print("=" * 85)
    print("KHỞI ĐỘNG CHẤM TOÀN BỘ 1.782 CÂU C6 (C6_PROPOSED_V2_MACRO)")
    print(f"File kết quả: {results_path}")
    print("=" * 85)

    judge_client = GeminiProxyJudgeClient(timeout_sec=35.0)
    print(f"[*] Cấu hình Judge Proxy:")
    print(f"    - Base URL: {judge_client.base_url}")
    print(f"    - Model   : {judge_client.model}")
    print(f"    - Key đuôi: ...{judge_client.api_key[-8:] if judge_client.api_key else 'None'}")

    if not os.path.exists(results_path):
        print(f"LỖI: Không tìm thấy file {results_path}!")
        return

    with open(results_path, "r", encoding="utf-8") as f:
        records = [json.loads(line) for line in f if line.strip()]

    print(f"[*] Tổng số bản ghi trong file: {len(records)}")

    # Lọc danh sách các câu C6 cần chấm (chưa có nhãn YES/NO)
    target_indices = [
        idx for idx, r in enumerate(records)
        if r.get("config") == "C6_PROPOSED_V2_MACRO" and r.get("judge_decision") not in ["YES", "NO"]
    ]
    print(f"[*] Số câu C6 cần chấm: {len(target_indices)} câu (Kỳ vọng: 1782 nếu chạy mới)")

    existing_c6_judged = sum(
        1 for r in records
        if r.get("config") == "C6_PROPOSED_V2_MACRO" and r.get("judge_decision") in ["YES", "NO"]
    )
    existing_c6_yes = sum(
        1 for r in records
        if r.get("config") == "C6_PROPOSED_V2_MACRO" and r.get("judge_decision") == "YES"
    )
    if existing_c6_judged > 0:
        print(f"[*] Đã có sẵn {existing_c6_judged} câu C6 có nhãn (YES: {existing_c6_yes})")

    if len(target_indices) == 0:
        print("[*] Toàn bộ 1.782 câu C6 đã được chấm hoàn tất!")
        return

    updated_count = 0
    correct_count = 0
    t0 = time.time()

    for count, rec_idx in enumerate(target_indices, 1):
        rec = records[rec_idx]
        uid = rec.get("uid", "")
        query = rec.get("query", "")
        gold = str(rec.get("ground_truth", ""))
        pred = str(rec.get("prediction", ""))

        time.sleep(0.8)  # Rate limiting an toàn

        success = False
        final_verdict = ""
        judge_lat = 0.0

        for attempt in range(1, 4):
            try:
                is_correct_raw, raw_judge, judge_lat = judge_client.judge(
                    question=query,
                    ground_truth=gold,
                    prediction=pred
                )
                cleaned = raw_judge.strip().upper()

                has_yes = bool(re.search(r"\bYES\b|\[YES\]", cleaned))
                has_no = bool(re.search(r"\bNO\b|\[NO\]", cleaned))

                if has_yes and not has_no:
                    final_verdict = "YES"
                    success = True
                    break
                elif has_no and not has_yes:
                    final_verdict = "NO"
                    success = True
                    break
                else:
                    print(f"  [Thử lại #{attempt}/3] Phán quyết không xác định ('{raw_judge[:50]}...'), thử lại...")
                    time.sleep(2.0)
            except Exception as e:
                print(f"  [Thử lại #{attempt}/3] Lỗi mạng/API ({e}), thử lại...")
                time.sleep(2.0)

        if not success:
            print(f"\n[DỪNG AN TOÀN DO LỖI JUDGE SAU 3 LẦN THỬ] Câu {count} ({uid}): {raw_judge}")
            break

        is_correct = (final_verdict == "YES")
        rec["is_correct"] = is_correct
        rec["judge_decision"] = final_verdict
        rec["judge_latency_ms"] = judge_lat
        rec["judge_source"] = "proxy_shopaikey"

        updated_count += 1
        if is_correct:
            correct_count += 1

        # Báo cáo định kỳ mỗi 200 câu
        if updated_count % 200 == 0:
            elapsed_m = (time.time() - t0) / 60.0
            rpm = updated_count / elapsed_m if elapsed_m > 0 else 0
            cur_acc = (correct_count / updated_count) * 100 if updated_count > 0 else 0
            total_yes = existing_c6_yes + correct_count
            total_done = existing_c6_judged + updated_count
            total_acc = (total_yes / total_done) * 100
            print(
                f"\n>>> [C6 JUDGE ĐỊNH KỲ {updated_count}/{len(target_indices)}] "
                f"Lượt hiện tại: {cur_acc:5.2f}% ({correct_count}/{updated_count}) | "
                f"Toàn C6: {total_acc:5.2f}% ({total_yes}/{total_done}) | "
                f"{rpm:.1f} req/m\n",
                flush=True
            )

        if count % 10 == 0 or count == len(target_indices):
            elapsed_m = (time.time() - t0) / 60.0
            rpm = updated_count / elapsed_m if elapsed_m > 0 else 0
            cur_acc = (correct_count / updated_count) * 100 if updated_count > 0 else 0
            print(
                f"  [C6 Judge] {count:4d}/{len(target_indices)} | {uid[:22]:22s} | "
                f"Judge: {final_verdict:3s} | Acc: {cur_acc:5.2f}% ({correct_count}/{updated_count}) | "
                f"{rpm:.1f} req/m | Lat: {judge_lat:.0f}ms",
                flush=True
            )

            # Checkpoint nguyên tử
            tmp_path = results_path + ".tmp"
            with open(tmp_path, "w", encoding="utf-8") as f_tmp:
                for r in records:
                    f_tmp.write(json.dumps(r, ensure_ascii=False) + "\n")
            os.replace(tmp_path, results_path)

    # Ghi lần cuối
    tmp_path = results_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f_tmp:
        for r in records:
            f_tmp.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp_path, results_path)

    total_m = (time.time() - t0) / 60.0
    final_cur_acc = (correct_count / updated_count) * 100 if updated_count > 0 else 0
    total_yes = existing_c6_yes + correct_count
    total_done = existing_c6_judged + updated_count
    final_c6_acc = (total_yes / total_done) * 100 if total_done > 0 else 0

    print("=" * 85)
    print(f"KẾT THÚC C6 JUDGE: Đã chấm xong {updated_count}/{len(target_indices)} câu trong {total_m:.1f} phút!")
    print(f"  - TOÀN C6 ACCURACY : {final_c6_acc:.2f}% ({total_yes}/{total_done})")
    print(f"File kết quả cập nhật: {results_path}")
    print("=" * 85)

if __name__ == "__main__":
    run_judge_c6_all()
