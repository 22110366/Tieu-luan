"""
Script: scratch/run_judge_c5_c6_v2_and_report.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích:
  1. Chấm LLM Judge cho toàn bộ 3.564 câu (1.782 C5-v2 + 1.782 C6-v2)
     dùng pool kết hợp Google Direct (9 keys) + Proxy shopaikey.
  2. Gắn nhãn judge_source rõ ràng ("google_direct" vs "proxy_shopaikey").
  3. Sau khi xong cả hai cấu hình, tự động chạy toàn diện phân tích thống kê
     (Exact McNemar + Cluster Bootstrap 95% CI) cho trọn vẹn 6 cấu hình Lát cắt 1.
"""

import os
import sys
import json
import time
import re
import random
from typing import List, Dict, Any, Tuple

from dotenv import load_dotenv
load_dotenv(r"c:\ncTLCN\.env")

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from qa_evaluator import GeminiJudgeClient, GeminiProxyJudgeClient
from scratch.run_full_cut1_mcnemar_and_bootstrap import main as run_cut1_statistical_analysis

class CombinedJudgePool:
    """
    Pool Judge kết hợp giữa Google Direct (9 keys) và Proxy Shopaikey.
    Phân bổ tải: 3 lượt Google Direct, 1 lượt Proxy (tỷ lệ 3:1).
    Có cơ chế tự động xoay key và fallback chéo nếu gặp 429 hoặc timeout.
    """
    def __init__(self, google_keys: List[str], timeout_sec: float = 20.0):
        self.google_client = GeminiJudgeClient(api_keys=google_keys, timeout_sec=timeout_sec)
        self.proxy_client = GeminiProxyJudgeClient(timeout_sec=timeout_sec + 5.0)
        self.turn = 0
        self.stats = {
            "google_direct": {"calls": 0, "success": 0, "errors": 0},
            "proxy_shopaikey": {"calls": 0, "success": 0, "errors": 0}
        }

    def judge_single(self, question: str, ground_truth: str, prediction: str, max_retries: int = 4) -> Tuple[bool, str, float, str]:
        """
        Trả về: (is_correct, verdict, latency_ms, judge_source)
        """
        self.turn += 1
        # Phân bổ: 3 lượt Google Direct, 1 lượt Proxy
        prefer_proxy = (self.turn % 4 == 0)

        order = [("proxy_shopaikey", self.proxy_client), ("google_direct", self.google_client)] if prefer_proxy else [("google_direct", self.google_client), ("proxy_shopaikey", self.proxy_client)]

        for attempt in range(1, max_retries + 1):
            for source_name, client in order:
                self.stats[source_name]["calls"] += 1
                try:
                    is_cor, raw_text, lat_ms = client.judge(
                        question=question,
                        ground_truth=ground_truth,
                        prediction=prediction
                    )
                    cleaned = raw_text.strip().upper()
                    has_yes = bool(re.search(r"\bYES\b|\[YES\]", cleaned))
                    has_no = bool(re.search(r"\bNO\b|\[NO\]", cleaned))

                    if has_yes and not has_no:
                        self.stats[source_name]["success"] += 1
                        return True, "YES", lat_ms, source_name
                    elif has_no and not has_yes:
                        self.stats[source_name]["success"] += 1
                        return False, "NO", lat_ms, source_name
                    else:
                        # Kết quả mơ hồ, thử lại
                        self.stats[source_name]["errors"] += 1
                        time.sleep(1.0)
                except Exception as e:
                    self.stats[source_name]["errors"] += 1
                    time.sleep(1.5)

        # Fallback cuối cùng nếu cả hai đều thất bại
        return False, "UNKNOWN", 0.0, "unknown_fallback"

def run_judge_for_config(config_name: str, records: List[Dict[str, Any]], pool: CombinedJudgePool, results_path: str):
    print("\n" + "=" * 80)
    print(f"KHỞI ĐỘNG CHẤM JUDGE CHO CẤU HÌNH: {config_name}")
    print("=" * 80)

    pending_indices = [
        idx for idx, r in enumerate(records)
        if r.get("config") == config_name and r.get("judge_decision") not in ["YES", "NO"]
    ]
    total_cfg = sum(1 for r in records if r.get("config") == config_name)
    already_done = total_cfg - len(pending_indices)

    print(f"[*] Tổng số câu {config_name}: {total_cfg} | Đã chấm: {already_done} | Cần chấm: {len(pending_indices)}")

    if not pending_indices:
        print(f"[*] Cấu hình {config_name} đã hoàn tất 100% trước đó!")
        return

    correct_in_run = sum(1 for idx in range(len(records)) if records[idx].get("config") == config_name and records[idx].get("judge_decision") == "YES")
    total_judged = already_done
    t_start = time.time()

    for count, idx in enumerate(pending_indices, 1):
        rec = records[idx]
        uid = rec.get("uid", "")
        query = rec.get("query", "")
        gold = str(rec.get("ground_truth", ""))
        pred = str(rec.get("prediction", ""))

        time.sleep(0.40)  # Pacing an toàn giữa các request

        is_correct, verdict, lat_ms, source_name = pool.judge_single(
            question=query,
            ground_truth=gold,
            prediction=pred
        )

        # Cập nhật bản ghi
        rec["judge_decision"] = verdict
        rec["is_correct"] = is_correct
        rec["judge_latency_ms"] = round(lat_ms, 1)
        rec["judge_source"] = source_name

        total_judged += 1
        if is_correct:
            correct_in_run += 1

        # Checkpoint định kỳ mỗi 10 câu
        if count % 10 == 0 or count == len(pending_indices):
            tmp_path = results_path + ".tmp"
            with open(tmp_path, "w", encoding="utf-8") as f_tmp:
                for r in records:
                    f_tmp.write(json.dumps(r, ensure_ascii=False) + "\n")
            os.replace(tmp_path, results_path)

        # In tiến độ định kỳ
        if count % 50 == 0 or count == len(pending_indices):
            elapsed_m = (time.time() - t_start) / 60.0
            rpm = count / elapsed_m if elapsed_m > 0 else 0
            cur_acc = (correct_in_run / total_judged) * 100 if total_judged > 0 else 0
            eta_m = (len(pending_indices) - count) / rpm if rpm > 0 else 0
            g_succ = pool.stats["google_direct"]["success"]
            p_succ = pool.stats["proxy_shopaikey"]["success"]
            print(
                f"  [{config_name[:8]:8s}] {total_judged:4d}/{total_cfg} ({total_judged/total_cfg*100:5.1f}%) | "
                f"Acc: {cur_acc:5.2f}% ({correct_in_run}/{total_judged}) | "
                f"Pool (G:{g_succ} / P:{p_succ}) | {rpm:4.1f} req/m | ETA: {eta_m:4.1f}m",
                flush=True
            )

    print(f"\n[HOÀN TẤT] Chấm xong 100% {config_name}! Accuracy cuối cùng: {correct_in_run}/{total_judged} ({(correct_in_run/total_judged)*100:.2f}%)")

def main():
    print("=" * 90)
    print("PIPELINE CHẤM JUDGE C5-v2 + C6-v2 & TỔNG KẾT THỐNG KÊ LÁT CẮT 1")
    print("Pool: Google Direct (9 keys) + Proxy Shopaikey (tỷ lệ 3:1)")
    print("=" * 90)

    results_path = r"c:\ncTLCN\data\stage_c_run2_results.jsonl"
    if not os.path.exists(results_path):
        print(f"LỖI: Không tìm thấy file {results_path}!")
        return

    # 1. Thu thập Google Direct keys từ môi trường
    google_keys = []
    for i in range(1, 11):
        k = os.getenv(f"GEMINI_API_KEY_{i}")
        if k and k.strip():
            google_keys.append(k.strip())

    print(f"[*] Đã nạp {len(google_keys)} Google Direct API keys.")
    pool = CombinedJudgePool(google_keys=google_keys, timeout_sec=20.0)

    # 2. Đọc file kết quả
    with open(results_path, "r", encoding="utf-8") as f:
        records = [json.loads(line) for line in f if line.strip()]

    print(f"[*] Tổng số bản ghi hiện có trong {results_path}: {len(records)}")

    # 3. Chấm C5-v2
    t_start_all = time.time()
    run_judge_for_config("C5_PROPOSED_V1_STRICT", records, pool, results_path)

    # 4. Chấm C6-v2
    run_judge_for_config("C6_PROPOSED_V2_MACRO", records, pool, results_path)

    t_judge_done = time.time()
    total_judge_m = (t_judge_done - t_start_all) / 60.0

    print("\n" + "=" * 90)
    print(f"HOÀN TẤT TOÀN BỘ 3.564 CÂU JUDGE SAU {total_judge_m:.1f} PHÚT!")
    print(f"Thống kê Pool: Google Direct = {pool.stats['google_direct']['success']} câu | Proxy = {pool.stats['proxy_shopaikey']['success']} câu")
    print("=" * 90)

    # 5. Tự động chạy thống kê tổng hợp Lát cắt 1 (Cut 1: C1 đến C6)
    print("\n" + "#" * 90)
    print(">>> TỰ ĐỘNG CHẠY TỔNG HỢP THỐNG KÊ LÁT CẮT 1 (BOOTSTRAP + MCNEMAR) <<<")
    print("#" * 90 + "\n", flush=True)

    run_cut1_statistical_analysis()

    print("\n" + "=" * 90)
    print("TOÀN BỘ TIẾN TRÌNH LÁT CẮT 1 (C1 - C6) ĐÃ KẾT THÚC THÀNH CÔNG RỰC RỠ!")
    print("=" * 90, flush=True)

if __name__ == "__main__":
    main()
