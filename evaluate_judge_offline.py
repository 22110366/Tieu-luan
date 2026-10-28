"""
Script: evaluate_judge_offline.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích: Chấm bù LLM Judge cho toàn bộ các bản ghi Generator trong stage_c_run1_results.jsonl
         (Phục vụ cơ chế Generator Offline-first theo phê duyệt Phương án 1).
"""

import os
import sys
import json
import time
from typing import List, Dict, Any

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from qa_evaluator import GeminiJudgeClient

def evaluate_judge_offline(input_path: str = r"c:\ncTLCN\data\stage_c_run1_results.jsonl"):
    print("=" * 80)
    print("KHỞI ĐỘNG CHẤM BÙ LLM JUDGE OFFLINE (GIAI ĐOẠN C — ĐỢT 1)")
    print(f"File kết quả đầu vào: {input_path}")
    print("=" * 80)

    # 1. Thu thập toàn bộ API keys từ .env cho LLM Judge Key Pool
    judge_keys = []
    if os.path.exists(".env"):
        with open(".env", "r", encoding="utf-8") as f:
            for line in f:
                line_s = line.strip()
                if line_s.startswith("GEMINI_API_KEY_") and "=" in line_s:
                    k, v = line_s.split("=", 1)
                    val = v.strip().strip('"').strip("'")
                    if val and val not in judge_keys:
                        judge_keys.append(val)

    print(f"Đã tìm thấy {len(judge_keys)} keys trong .env. Đang kiểm tra trạng thái quota...")
    active_keys = []
    import requests
    for idx, k in enumerate(judge_keys, 1):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={k}"
        try:
            r = requests.post(url, json={"contents": [{"parts": [{"text": "hi"}]}]}, timeout=10.0)
            if r.status_code == 200:
                print(f"  [200 OK] Key #{idx} (...{k[-6:]}) -> SẴN SÀNG (còn quota)")
                active_keys.append(k)
            else:
                print(f"  [{r.status_code}] Key #{idx} (...{k[-6:]}) -> Tạm bỏ qua (chạm trần daily quota)")
        except Exception as e:
            print(f"  [ERR] Key #{idx} (...{k[-6:]}) -> {e}")

    print(f"=> Kích hoạt {len(active_keys)} keys HOẠT ĐỘNG cho round-robin.")
    if not active_keys:
        print("[DỪNG] Không có key nào còn quota hôm nay. Vui lòng chờ reset hoặc bổ sung key mới!")
        return

    judge_client = GeminiJudgeClient(api_keys=active_keys, model="gemini-3.5-flash-lite", timeout_sec=35.0)

    # 2. Đọc toàn bộ bản ghi
    if not os.path.exists(input_path):
        print(f"LỖI: Không tìm thấy file {input_path}!")
        return

    with open(input_path, "r", encoding="utf-8") as f:
        records = [json.loads(line) for line in f if line.strip()]

    print(f"Tổng số bản ghi trong file: {len(records)}")
    # HÀNG ĐỢI HỢP NHẤT: Chấm toàn bộ bản ghi chưa có nhãn YES/NO (LoCoMo + LongMemEval sạch)
    pending_indices = [
        idx for idx, r in enumerate(records)
        if r.get("judge_decision") not in ["YES", "NO"]
    ]
    print(f"Số bản ghi cần chấm bù (chưa có nhãn YES/NO): {len(pending_indices)}")

    if not pending_indices:
        print("Tất cả bản ghi đã được chấm hoàn tất!")
        return

    # 3. Tiến hành chấm bù từng câu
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

        time.sleep(0.85)
        try:
            is_correct, raw_judge, judge_lat = judge_client.judge(
                question=query,
                ground_truth=gold,
                prediction=pred
            )
            if raw_judge not in ["YES", "NO"]:
                print(f"\n[DỪNG JUDGE DO CẠN QUOTA/LỖI] Câu {count} ({uid}): {raw_judge}. Tạm dừng an toàn.")
                break

            rec["is_correct"] = is_correct
            rec["judge_decision"] = raw_judge
            rec["judge_latency_ms"] = judge_lat
            updated_count += 1
            if is_correct:
                correct_count += 1

            # Luân chuyển round-robin sang key tiếp theo trong pool
            judge_client._rotate_key()

            if count % 10 == 0 or count == len(pending_indices):
                elapsed_m = (time.time() - t0) / 60
                rpm = count / elapsed_m if elapsed_m > 0 else 0
                running_acc = (correct_count / updated_count) * 100 if updated_count > 0 else 0.0
                print(f"  [JUDGE PHASE 2] {count:4d}/{len(pending_indices)} | {cfg[:7]} | {uid} -> {raw_judge} (Acc: {running_acc:.1f}%) | {rpm:.1f} req/m", flush=True)

            # Lưu checkpoint tạm định kỳ mỗi 10 câu
            if count % 10 == 0:
                tmp_path = input_path + ".tmp"
                with open(tmp_path, "w", encoding="utf-8") as f_tmp:
                    for r in records:
                        f_tmp.write(json.dumps(r, ensure_ascii=False) + "\n")
                os.replace(tmp_path, input_path)

        except Exception as e:
            print(f"  [LỖI/DỪNG JUDGE] Câu {count} ({uid}): {e}. Tạm dừng chấm bù để bảo toàn.")
            break

    # Lưu bản ghi cuối cùng
    tmp_path = input_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f_tmp:
        for r in records:
            f_tmp.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp_path, input_path)

    print("=" * 80)
    print(f"HOÀN TẤT ĐỢT CHẤM BÙ: Đã cập nhật thành công {updated_count}/{len(pending_indices)} bản ghi.")
    print("=" * 80)

if __name__ == "__main__":
    evaluate_judge_offline()
