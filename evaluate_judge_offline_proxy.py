"""
Script: evaluate_judge_offline_proxy.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích: Chấm bù LLM Judge cho đúng 1.557 bản ghi C3 còn lại của Đợt 1 qua GeminiProxyJudgeClient.
Tuân thủ 3 điều kiện phê duyệt:
  1. Ghi nhận nhãn "judge_source": "proxy_shopaikey" vào từng bản ghi để bảo đảm tính truy vết (Mục 6).
  2. Cô lập hoàn toàn với pool 10 key Google gốc, chỉ dùng biến GEMINI_PROXY_API_KEY.
  3. Sau khi hoàn thành 1.557 câu, tự động kích hoạt đối soát toàn diện 20/20 câu sanity-check.
"""

import os
import sys
import json
import time
from typing import List, Dict, Any

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from qa_evaluator import GeminiProxyJudgeClient

def evaluate_judge_offline_proxy(input_path: str = r"c:\ncTLCN\data\stage_c_run1_results.jsonl"):
    print("=" * 80)
    print("KHỞI ĐỘNG CHẤM BÙ LLM JUDGE QUA PROXY ĐỘC LẬP (GEMINI PROXY CLIENT)")
    print(f"File kết quả: {input_path}")
    print("=" * 80)

    # 1. Khởi tạo Client Proxy riêng biệt
    try:
        judge_client = GeminiProxyJudgeClient(timeout_sec=35.0)
        print(f"[*] Đã nạp thành công GeminiProxyJudgeClient:")
        print(f"    - Base URL: {judge_client.base_url}")
        print(f"    - Model: {judge_client.model}")
        print(f"    - API Key: ...{judge_client.api_key[-8:] if judge_client.api_key else 'None'}")
    except Exception as e:
        print(f"[LỖI KHỞI TẠO] {e}")
        return

    # 2. Đọc toàn bộ bản ghi
    if not os.path.exists(input_path):
        print(f"LỖI: Không tìm thấy file {input_path}!")
        return

    with open(input_path, "r", encoding="utf-8") as f:
        records = [json.loads(line) for line in f if line.strip()]

    print(f"Tổng số bản ghi trong master file: {len(records)}")
    
    # Tìm tất cả các bản ghi chưa có nhãn YES/NO (cần chấm bù)
    pending_indices = [
        idx for idx, r in enumerate(records)
        if r.get("judge_decision") not in ["YES", "NO"]
    ]
    print(f"Số bản ghi cần chấm bù (chưa có nhãn YES/NO): {len(pending_indices)}")

    if not pending_indices:
        print("Tất cả bản ghi đã được chấm hoàn tất!")
        return

    # 3. Tiến hành chấm bù từng câu qua Proxy
    updated_count = 0
    correct_count = 0
    t0 = time.time()

    for count, idx in enumerate(pending_indices, 1):
        rec = records[idx]
        query = rec["query"]
        gold = str(rec["ground_truth"])
        pred = str(rec["prediction"])
        cfg = rec.get("config", "")
        uid = rec.get("uid", "")

        time.sleep(0.5)  # Nhịp gọi mượt mà ~40 RPM
        try:
            is_correct, raw_judge, judge_lat = judge_client.judge(
                question=query,
                ground_truth=gold,
                prediction=pred
            )

            # Rào chắn bảo vệ dữ liệu: Chỉ chấp nhận YES hoặc NO sạch
            if raw_judge not in ["YES", "NO"]:
                print(f"\n[DỪNG AN TOÀN DO PHẢN HỒI BẤT THƯỜNG] Câu {count} ({uid}): {raw_judge}")
                break

            rec["is_correct"] = is_correct
            rec["judge_decision"] = raw_judge
            rec["judge_latency_ms"] = judge_lat
            rec["judge_source"] = "proxy_shopaikey"  # Ghi rõ nguồn theo Điều kiện 1
            updated_count += 1
            if is_correct:
                correct_count += 1

            if count % 10 == 0 or count == len(pending_indices):
                elapsed_m = (time.time() - t0) / 60
                rpm = count / elapsed_m if elapsed_m > 0 else 0
                running_acc = (correct_count / updated_count) * 100 if updated_count > 0 else 0.0
                print(f"  [PROXY JUDGE] {count:4d}/{len(pending_indices)} | {cfg[:7]} | {uid} -> {raw_judge} (Acc: {running_acc:.1f}%) | {rpm:.1f} req/m", flush=True)

            # Lưu checkpoint tạm an toàn mỗi 10 câu
            if count % 10 == 0:
                tmp_path = input_path + ".tmp"
                with open(tmp_path, "w", encoding="utf-8") as f_tmp:
                    for r in records:
                        f_tmp.write(json.dumps(r, ensure_ascii=False) + "\n")
                os.replace(tmp_path, input_path)

        except Exception as e:
            print(f"  [LỖI/DỪNG PROXY JUDGE] Câu {count} ({uid}): {e}. Tạm dừng để bảo toàn.")
            break

    # Lưu checkpoint lần cuối
    tmp_path = input_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f_tmp:
        for r in records:
            f_tmp.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp_path, input_path)

    print("=" * 80)
    print(f"KẾT THÚC ĐỢT CHẤM BÙ: Đã hoàn tất {updated_count}/{len(pending_indices)} bản ghi.")
    print("=" * 80)

    # 4. Tự động kiểm tra đối soát 20 câu Sanity-Check
    print("\n" + "=" * 80)
    print("TỰ ĐỘNG CHẠY ĐỐI SOÁT 20 CÂU SANITY-CHECK CHÍNH THỨC (20/20)")
    print("=" * 80)
    try:
        from scratch.verify_official_sanity_check import verify_official_sanity_check
        verify_official_sanity_check(master_path=input_path)
    except Exception as e:
        print(f"[CẢNH BÁO] Không thể chạy script đối soát: {e}")

if __name__ == "__main__":
    evaluate_judge_offline_proxy()
