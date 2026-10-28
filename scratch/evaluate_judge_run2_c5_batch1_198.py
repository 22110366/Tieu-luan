"""
Script: scratch/evaluate_judge_run2_c5_batch1_198.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích: Chấm LLM Judge cho Batch 1 của C5: đúng 198 câu Tầng 2 vừa được sinh lại
          (có judge_decision is None).
Mô hình Judge: Gemini 3.5 Flash Lite qua Proxy shopaikey
Kỷ luật:
  - Bộ phân tích cú pháp (Parser) siêu bền với Word-Boundary Regex (\bYES\b vs \bNO\b).
  - Checkpoint nguyên tử (.tmp) định kỳ mỗi 10 câu.
  - Fail-Fast: Dừng an toàn nếu gặp lỗi sau 3 lần retry.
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

def run_judge_c5_batch1(results_path: str = r"c:\ncTLCN\data\stage_c_run2_results.jsonl"):
    print("=" * 85)
    print("KHỞI ĐỘNG CHẤM LLM JUDGE CHO C5 — BATCH 1 (198 CÂU TẦNG 2 VỪA SINH LẠI)")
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

    # Lọc danh sách 198 câu C5 cần chấm
    target_indices = [
        idx for idx, r in enumerate(records)
        if r.get("config") == "C5_PROPOSED_V1_STRICT" and r.get("judge_decision") is None
    ]
    print(f"[*] Số câu C5 Batch 1 cần chấm: {len(target_indices)} câu (Kỳ vọng: 198)")

    if len(target_indices) == 0:
        print("[*] Không còn câu nào cần chấm trong Batch 1!")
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

                # Bộ phân tích cú pháp siêu bền với Regex Word-Boundary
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

        if count % 10 == 0 or count == len(target_indices):
            elapsed_m = (time.time() - t0) / 60.0
            rpm = updated_count / elapsed_m if elapsed_m > 0 else 0
            cur_acc = (correct_count / updated_count) * 100 if updated_count > 0 else 0
            print(
                f"  [C5 Batch 1] {count:3d}/{len(target_indices)} | {uid[:22]:22s} | "
                f"Judge: {final_verdict:3s} | Running Acc: {cur_acc:5.2f}% ({correct_count}/{updated_count}) | "
                f"{rpm:.1f} req/m | Lat: {judge_lat:.0f}ms",
                flush=True
            )

            # Ghi checkpoint nguyên tử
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
    final_acc = (correct_count / updated_count) * 100 if updated_count > 0 else 0
    print("=" * 85)
    print(f"KẾT THÚC C5 BATCH 1: Đã chấm xong {updated_count}/{len(target_indices)} câu trong {total_m:.1f} phút!")
    print(f"  - Số câu ĐÚNG (YES): {correct_count}")
    print(f"  - Số câu SAI  (NO) : {updated_count - correct_count}")
    print(f"  - Batch 1 Accuracy : {final_acc:.2f}%")
    print(f"File kết quả cập nhật: {results_path}")
    print("=" * 85)

if __name__ == "__main__":
    run_judge_c5_batch1()
