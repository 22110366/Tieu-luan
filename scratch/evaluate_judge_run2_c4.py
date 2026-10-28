"""
Script: scratch/evaluate_judge_run2_c4.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích: Chấm LLM Judge (Gemini 3.5 Flash Lite qua Proxy shopaikey)
          cho toàn bộ 1.782 câu của cấu hình C4_SINGLE_THRESHOLD (Đợt 2).
Tuân thủ:
  - Gắn nhãn judge_source: "proxy_shopaikey" cho từng bản ghi.
  - Lưu checkpoint nguyên tử mỗi 10 câu.
  - Rào chắn an toàn: chỉ nhận "YES" hoặc "NO", nếu có lỗi dừng an toàn bảo toàn dữ liệu.
"""

import os
import sys
import json
import time
from typing import List, Dict, Any

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from qa_evaluator import GeminiProxyJudgeClient

def evaluate_c4_judge(results_path: str = r"c:\ncTLCN\data\stage_c_run2_results.jsonl"):
    print("=" * 80)
    print("KHỞI ĐỘNG CHẤM LLM JUDGE CHO CẤU HÌNH C4_SINGLE_THRESHOLD (ĐỢT 2)")
    print(f"File kết quả: {results_path}")
    print("=" * 80)

    # 1. Khởi tạo Client Proxy
    judge_client = GeminiProxyJudgeClient(timeout_sec=35.0)
    print(f"[*] Cấu hình Judge Proxy:")
    print(f"    - Base URL: {judge_client.base_url}")
    print(f"    - Model   : {judge_client.model}")
    print(f"    - Key đuôi: ...{judge_client.api_key[-8:] if judge_client.api_key else 'None'}")

    # 2. Đọc file kết quả
    if not os.path.exists(results_path):
        print(f"LỖI: Không tìm thấy file {results_path}!")
        return

    with open(results_path, "r", encoding="utf-8") as f:
        records = [json.loads(line) for line in f if line.strip()]

    print(f"[*] Tổng số bản ghi trong file: {len(records)}")

    # 3. Lọc danh sách các câu C4 cần chấm (chưa có nhãn YES/NO)
    pending_indices = [
        idx for idx, r in enumerate(records)
        if r.get("config") == "C4_SINGLE_THRESHOLD" and r.get("judge_decision") not in ["YES", "NO"]
    ]
    print(f"[*] Số câu C4 cần chấm: {len(pending_indices)} / 1,782 câu")

    if not pending_indices:
        print("[*] Toàn bộ câu C4 đã có kết quả chấm hoàn tất!")
        return

    # 4. Chấm lần lượt từng câu
    updated_count = 0
    correct_count = 0
    t0 = time.time()

    for count, idx in enumerate(pending_indices, 1):
        rec = records[idx]
        uid = rec.get("uid", "")
        query = rec.get("query", "")
        gold = str(rec.get("ground_truth", ""))
        pred = str(rec.get("prediction", ""))

        time.sleep(0.85)  # Giữ tốc độ gọi ổn định ~50 RPM bảo vệ kết nối

        success = False
        is_correct = False
        raw_judge = ""
        judge_lat = 0.0

        for attempt in range(1, 4):
            try:
                is_correct, raw_judge, judge_lat = judge_client.judge(
                    question=query,
                    ground_truth=gold,
                    prediction=pred
                )
                # Chuẩn hóa nếu có khoảng trắng hoặc dấu ngoặc
                cleaned = raw_judge.strip().upper()
                if cleaned in ["YES", "NO"]:
                    raw_judge = cleaned
                    success = True
                    break
                elif cleaned.startswith("[YES]") or cleaned == "YES.":
                    raw_judge = "YES"
                    is_correct = True
                    success = True
                    break
                elif cleaned.startswith("[NO]") or cleaned == "NO.":
                    raw_judge = "NO"
                    is_correct = False
                    success = True
                    break
                else:
                    print(f"  [Thử lại #{attempt}/3] Phán quyết chưa chuẩn ('{raw_judge[:50]}...'), thử lại...")
                    time.sleep(2.0)
            except Exception as e:
                print(f"  [Thử lại #{attempt}/3] Lỗi ({e}), thử lại...")
                time.sleep(2.0)

        if not success:
            print(f"\n[DỪNG AN TOÀN DO LỖI JUDGE SAU 3 LẦN THỬ] Câu {count} ({uid}): {raw_judge}")
            break

        rec["is_correct"] = is_correct
        rec["judge_decision"] = raw_judge
        rec["judge_latency_ms"] = judge_lat
        rec["judge_source"] = "proxy_shopaikey"
        updated_count += 1
        if is_correct:
            correct_count += 1

        if count % 10 == 0 or count == len(pending_indices):
            elapsed_m = (time.time() - t0) / 60.0
            rpm = count / elapsed_m if elapsed_m > 0 else 0
            running_acc = (correct_count / updated_count) * 100.0 if updated_count > 0 else 0.0
            print(
                f"  [C4 JUDGE] {count:4d}/{len(pending_indices)} | {uid} -> {raw_judge} "
                f"(Acc: {running_acc:.2f}%) | {rpm:.1f} req/m",
                flush=True
            )

        # Lưu checkpoint tạm an toàn mỗi 10 câu
        if count % 10 == 0 or count == len(pending_indices):
            tmp_path = results_path + ".tmp"
            with open(tmp_path, "w", encoding="utf-8") as f_tmp:
                for r in records:
                    f_tmp.write(json.dumps(r, ensure_ascii=False) + "\n")
            os.replace(tmp_path, results_path)

    total_m = (time.time() - t0) / 60.0
    print("\n" + "=" * 80)
    print("KẾT THÚC ĐỢT CHẤM C4 JUDGE!")
    print(f"- Số câu đã chấm thành công: {updated_count} / {len(pending_indices)}")
    if updated_count > 0:
        final_acc = (correct_count / updated_count) * 100.0
        print(f"- QA Accuracy tạm tính: {final_acc:.2f}% ({correct_count}/{updated_count})")
    print(f"- Tổng thời gian: {total_m:.2f} phút")
    print("=" * 80)

if __name__ == "__main__":
    evaluate_c4_judge()
