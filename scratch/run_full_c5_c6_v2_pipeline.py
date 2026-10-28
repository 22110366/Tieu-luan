"""
Script: scratch/run_full_c5_c6_v2_pipeline.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích: Chạy liên hoàn full Generator cho C5-v2 và C6-v2 với tham số K_min=3 đã chốt.
Sau khi xong cả hai: DỪNG, KHÔNG chạy Judge, báo cáo để người dùng duyệt pool Judge.
"""

import sys
import time
import os

from dotenv import load_dotenv
load_dotenv(r"c:\ncTLCN\.env")

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from run_stage_c_run2_c5 import run_c5_full
from run_stage_c_run2_c6 import run_c6

def main():
    print("=" * 90)
    print("PIPELINE TỰ ĐỘNG CHẠY FULL GENERATOR C5-v2 & C6-v2 (K_min = 3)")
    print("Mô hình: gemma2:9b (Ollama Local RTX 4060) | Arbitrator: gemini-3.5-flash-lite")
    print("Bộ tham số: tau_low=0.44, tau_high=0.48, delta_margin=0.02, K_min=3")
    print("=" * 90)

    t_start = time.time()

    # Bước 1: Chạy toàn diện Generator C5-v2 (1.782 câu)
    print("\n" + "#" * 90)
    print(">>> BƯỚC 1: KHỞI CHẠY GENERATOR C5-v2 (1.782 CÂU) <<<")
    print("#" * 90 + "\n", flush=True)

    run_c5_full(
        questions_file=r"c:\ncTLCN\data\stage_c_cut1_questions.json",
        output_file=r"c:\ncTLCN\data\stage_c_run2_results.jsonl"
    )

    t_c5_done = time.time()
    c5_elapsed = (t_c5_done - t_start) / 60.0
    print(f"\n[THÀNH CÔNG] HOÀN TẤT GENERATOR C5-v2 SAU {c5_elapsed:.1f} PHÚT!\n", flush=True)

    # Bước 2: Chạy toàn diện Generator C6-v2 (1.782 câu)
    print("\n" + "#" * 90)
    print(">>> BƯỚC 2: KHỞI CHẠY GENERATOR C6-v2 (1.782 CÂU) <<<")
    print("#" * 90 + "\n", flush=True)

    run_c6(
        questions_file=r"c:\ncTLCN\data\stage_c_cut1_questions.json",
        output_file=r"c:\ncTLCN\data\stage_c_run2_results.jsonl"
    )

    t_all_done = time.time()
    c6_elapsed = (t_all_done - t_c5_done) / 60.0
    total_elapsed = (t_all_done - t_start) / 60.0

    print("\n" + "=" * 90)
    print("HOÀN TẤT TOÀN BỘ CẢ 2 BỘ DỮ LIỆU GENERATOR C5-v2 VÀ C6-v2!")
    print(f"  - Thời gian chạy C5-v2 : {c5_elapsed:.1f} phút")
    print(f"  - Thời gian chạy C6-v2 : {c6_elapsed:.1f} phút")
    print(f"  - Tổng thời gian       : {total_elapsed:.1f} phút")
    print("DỪNG PIPELINE THEO LỆNH: KHÔNG TỰ CHẠY JUDGE.")
    print("BÁO CÁO NGƯỜI DÙNG ĐỂ CHỐT POOL JUDGE (GOOGLE DIRECT + PROXY).")
    print("=" * 90, flush=True)

if __name__ == "__main__":
    main()
