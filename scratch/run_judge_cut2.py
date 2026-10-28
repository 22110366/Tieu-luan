# -*- coding: utf-8 -*-
"""
Script: scratch/run_judge_cut2.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích:
  1. Chấm LLM Judge cho toàn bộ 2.400 câu Generator Lát cắt 2 (6 cấu hình x 400 câu LongMemEval Factual)
     sử dụng pool kết hợp Google Direct (9 keys) + Proxy Shopaikey với Circuit-Breaker thông minh.
  2. Circuit-Breaker: Khi phát hiện pool Google chạm 429 toàn bộ, tự động ngắt Google và chuyển thẳng
     100% sang Proxy Shopaikey trong 3 phút (không retry 15-20s lãng phí). Định kỳ 3 phút tự động dò lại
     Google (đặc biệt sau 14:00 khi quota reset) để khôi phục tỷ lệ 3:1.
  3. Gắn nhãn judge_source rõ ràng ("google_direct" vs "proxy_shopaikey").
  4. Checkpoint nguyên tử mỗi 10 câu, có cơ chế resume tự động (bảo toàn 1.590 câu đã chấm).
  5. Sau khi hoàn tất 6 cấu hình, tự động chạy tổng hợp thống kê (Exact McNemar + Bootstrap 95% CI).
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

class CombinedJudgePool:
    """
    Pool Judge kết hợp giữa Google Direct (9 keys) và Proxy Shopaikey kèm Circuit-Breaker.
    - Bình thường: Phân bổ tải 3 Google Direct, 1 Proxy (tỷ lệ 3:1).
    - Khi Google chạm 429: Circuit-Breaker kích hoạt -> 100% Proxy Shopaikey (tốc độ cao).
    - Sau mỗi 3 phút (cooldown): Tự động thử lại 1 câu qua Google để dò xem quota đã reset chưa.
    """
    def __init__(self, google_keys: List[str], timeout_sec: float = 15.0):
        self.google_client = GeminiJudgeClient(api_keys=google_keys, timeout_sec=timeout_sec)
        self.proxy_client = GeminiProxyJudgeClient(timeout_sec=timeout_sec + 5.0)
        self.turn = 0
        self.stats = {
            "google_direct": {"calls": 0, "success": 0, "errors": 0},
            "proxy_shopaikey": {"calls": 0, "success": 0, "errors": 0}
        }
        # Circuit Breaker state
        self.google_circuit_open = False
        self.google_cooldown_until = 0.0
        self.consecutive_google_errors = 0

    def judge_single(self, question: str, ground_truth: str, prediction: str, max_retries: int = 3) -> Tuple[bool, str, float, str]:
        now = time.time()

        # Kiểm tra Circuit Breaker cho Google
        google_available = True
        if self.google_circuit_open:
            if now < self.google_cooldown_until:
                # Vẫn đang trong thời gian cooldown: bỏ qua hoàn toàn Google, gọi thẳng Proxy
                google_available = False
            else:
                # Hết cooldown: Thử nghiệm dò lại Google (Half-Open state)
                print(f"\n[CIRCUIT-BREAKER] Hết thời gian chờ -> Dò lại Google Direct xem quota đã reset chưa...", flush=True)
                google_available = True

        self.turn += 1

        if not google_available:
            order = [("proxy_shopaikey", self.proxy_client)]
        else:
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
                        if source_name == "google_direct":
                            self.consecutive_google_errors = 0
                            self.google_circuit_open = False
                        return True, "YES", lat_ms, source_name
                    elif has_no and not has_yes:
                        self.stats[source_name]["success"] += 1
                        if source_name == "google_direct":
                            self.consecutive_google_errors = 0
                            self.google_circuit_open = False
                        return False, "NO", lat_ms, source_name
                    else:
                        self.stats[source_name]["errors"] += 1
                        time.sleep(0.5)
                except Exception as e:
                    self.stats[source_name]["errors"] += 1
                    if source_name == "google_direct":
                        self.consecutive_google_errors += 1
                        # Nếu Google lỗi 2 câu liên tiếp (429 chạm trần) -> mở Circuit Breaker trong 180s (3 phút)
                        if self.consecutive_google_errors >= 2:
                            self.google_circuit_open = True
                            self.google_cooldown_until = time.time() + 180.0
                            print(f"\n[CIRCUIT-BREAKER KÍCH HOẠT] Google Direct chạm trần 429 ({self.consecutive_google_errors} lỗi liên tiếp) -> Tạm ngắt Google, chuyển thẳng 100% sang Proxy Shopaikey trong 3 phút!", flush=True)
                    time.sleep(0.8)

        # Fallback an toàn nếu cả vòng lặp max_retries thất bại
        return False, "UNKNOWN", 0.0, "unknown_fallback"

def run_judge_for_config(config_name: str, records: List[Dict[str, Any]], pool: CombinedJudgePool, results_path: str):
    print("\n" + "=" * 80, flush=True)
    print(f"KHỞI ĐỘNG CHẤM JUDGE CHO CẤU HÌNH LÁT CẮT 2: {config_name}", flush=True)
    print("=" * 80, flush=True)

    pending_indices = [
        idx for idx, r in enumerate(records)
        if r.get("config") == config_name and r.get("judge_decision") not in ["YES", "NO"]
    ]
    total_cfg = sum(1 for r in records if r.get("config") == config_name)
    already_done = total_cfg - len(pending_indices)

    print(f"[*] Tổng số câu {config_name}: {total_cfg} | Đã chấm: {already_done} | Cần chấm: {len(pending_indices)}", flush=True)

    if not pending_indices:
        print(f"[*] Cấu hình {config_name} đã hoàn tất 100% trước đó!", flush=True)
        return

    t0 = time.time()
    correct_count = sum(1 for r in records if r.get("config") == config_name and r.get("judge_decision") == "YES")

    for step, idx in enumerate(pending_indices, 1):
        rec = records[idx]
        q = rec["query"]
        gold = rec["ground_truth"]
        pred = rec["prediction"]

        is_cor, verdict, lat_ms, src = pool.judge_single(
            question=q,
            ground_truth=gold,
            prediction=pred
        )

        rec["judge_decision"] = verdict
        rec["is_correct"] = is_cor
        rec["judge_latency_ms"] = round(lat_ms, 1)
        rec["judge_source"] = src

        if is_cor:
            correct_count += 1

        # Checkpoint nguyên tử mỗi 10 câu hoặc câu cuối
        if step % 10 == 0 or step == len(pending_indices):
            tmp_path = results_path + ".tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                for r in records:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            os.replace(tmp_path, results_path)

            elapsed = time.time() - t0
            rate = step / (elapsed / 60.0) if elapsed > 0 else 0
            eta_m = (len(pending_indices) - step) / rate if rate > 0 else 0
            cur_acc = (correct_count / (already_done + step)) * 100.0
            g_state = "[CB: 100% PROXY]" if pool.google_circuit_open else "[POOL: 3:1 DUAL]"
            print(f"  [{config_name[:8]}] {already_done + step:4d}/{total_cfg} ({(already_done + step)/total_cfg*100:5.1f}%) | "
                  f"Acc: {cur_acc:5.2f}% | {rate:4.1f} req/m | ETA: {eta_m:4.1f}m | {g_state} ({pool.stats['google_direct']['success']} G / {pool.stats['proxy_shopaikey']['success']} P)", flush=True)

    print(f"\n[HOÀN TẤT] Cấu hình {config_name}: Acc = {(correct_count / total_cfg)*100:.2f}% ({correct_count}/{total_cfg})", flush=True)

def main():
    results_path = r"c:\ncTLCN\data\stage_c_cut2_results.jsonl"
    assert os.path.exists(results_path), f"Không tìm thấy file kết quả: {results_path}"

    # 1. Nạp toàn bộ records
    records = []
    with open(results_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))
    print(f"[*] Đã nạp {len(records)} bản ghi từ {results_path} (Kỳ vọng: 2.400).", flush=True)

    # 2. Chuẩn bị Google keys
    google_keys = []
    for i in range(1, 11):
        k = os.getenv(f"GEMINI_API_KEY_{i}")
        if k and k.strip():
            google_keys.append(k.strip())
    print(f"[*] Đã nạp {len(google_keys)} Google Direct API keys cho Judge pool.", flush=True)

    pool = CombinedJudgePool(google_keys=google_keys)

    # 3. Chấm lần lượt 6 cấu hình
    configs_to_judge = [
        "C1_FULL_CONTEXT",
        "C2_ALWAYS_RETRIEVE_TOP_K",
        "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF",
        "C4_SINGLE_THRESHOLD",
        "C5_PROPOSED_V1_STRICT",
        "C6_PROPOSED_V2_MACRO",
    ]

    t_all_start = time.time()
    for cfg in configs_to_judge:
        run_judge_for_config(config_name=cfg, records=records, pool=pool, results_path=results_path)

    total_time_m = (time.time() - t_all_start) / 60.0
    print("\n" + "=" * 90, flush=True)
    print(f"HOÀN TẤT TOÀN BỘ 2.400 LƯỢT CHẤM JUDGE LÁT CẮT 2 SAU {total_time_m:.1f} PHÚT!", flush=True)
    print(f"Thống kê Pool: Google Direct = {pool.stats['google_direct']['success']} | Proxy = {pool.stats['proxy_shopaikey']['success']}", flush=True)
    print("=" * 90, flush=True)

    # 4. Tự động chạy thống kê tổng hợp Lát cắt 2
    from scratch.synthesize_stage_c_cut2_final import main as run_cut2_statistical_analysis
    run_cut2_statistical_analysis()

if __name__ == "__main__":
    main()
