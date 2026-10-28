"""
Script: test_endurance.py
Mục đích: Test độ bền (endurance test) liên tục trong 20 phút không nghỉ
cho mô hình Ollama / gemma2:9b trên GPU laptop RTX 4060.

Yêu cầu kỹ thuật:
- Lặp lại prompt loại (a) (~4.000 tokens) liên tục trong 20 phút (khoảng 1.200-1.400 lượt gọi).
- Không nghỉ giữa các lần gọi (stress test tải tối đa).
- Ghi nhận chi tiết từng lần gọi: eval_duration, eval_count, tokens_per_sec, prompt_eval_duration, total_duration.
- Đồng thời ghi log GPU telemetry (nhiệt độ, xung nhịp SM, VRAM, GPU util) mỗi 5 giây qua nvidia-smi.
- Tổng hợp thống kê mỗi 5 phút một lần (Window 1: 0-5m, Window 2: 5-10m, Window 3: 10-15m, Window 4: 15-20m).
- Đánh giá: Có hiện tượng thermal throttling làm sụt giảm tốc độ sinh token > 20% hay không.
"""

import json
import math
import os
import statistics
import subprocess
import sys
import time
from typing import Any, Dict, List
import requests

sys.stdout.reconfigure(encoding='utf-8')

DURATION_MINUTES = 20
DURATION_SECONDS = DURATION_MINUTES * 60
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "gemma2:9b"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

GPU_LOG_FILE = os.path.join(DATA_DIR, "endurance_gpu_telemetry.csv")
CALLS_LOG_FILE = os.path.join(DATA_DIR, "endurance_test_logs.jsonl")
SUMMARY_FILE = os.path.join(DATA_DIR, "endurance_test_summary.json")

# 1. Chuẩn bị prompt loại (a)
raw_path = os.path.join(DATA_DIR, "locomo10_raw.json")
data = json.load(open(raw_path, "r", encoding="utf-8"))
all_turns = []
for c in data:
    conv = c.get("conversation", {})
    for k, v in conv.items():
        if k.startswith("session_") and not k.endswith("_date_time") and isinstance(v, list):
            dt = conv.get(k + "_date_time", "2023-01-01")
            for t in v:
                all_turns.append(f"- [Memory Date: {dt}] {t.get('speaker', 'USER').upper()}: {t.get('text', '')}")

joined = "\n\n".join(all_turns)
bounded = joined[-27500:]

prompt_a = (
    "You are an AI assistant with access to conversational long-term memory. "
    "Answer the user's question accurately and concisely based on the provided context. "
    "Always respond strictly in English. "
    "If the context does not contain the answer, or if the question has a false premise, state clearly that it is not mentioned.\n\n"
    "Reference Context:\n"
    "### RETRIEVED MEMORY SEGMENTS:\n"
    f"{bounded}\n\n"
    "Question: How did Jolene feel after receiving positive feedback at the virtual conference?\n"
    "Answer:"
)


def start_gpu_logger(log_path: str) -> subprocess.Popen:
    """Khởi động nvidia-smi ghi log telemetry mỗi 5 giây."""
    cmd = [
        "nvidia-smi",
        "--query-gpu=timestamp,temperature.gpu,clocks.current.sm,memory.used,utilization.gpu",
        "--format=csv",
        "-l", "5"
    ]
    f = open(log_path, "w", encoding="utf-8")
    proc = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT)
    return proc, f


def parse_gpu_telemetry_for_window(log_path: str, t_start_iso: str, t_end_iso: str) -> Dict[str, Any]:
    """Phân tích nhiệt độ và xung nhịp GPU trong khoảng thời gian cửa sổ."""
    temps = []
    clocks = []
    vrams = []
    utils = []
    if not os.path.exists(log_path):
        return {"mean_temp": None, "max_temp": None, "mean_sm_clock": None}

    try:
        with open(log_path, "r", encoding="utf-8") as f:
            lines = [l.strip() for l in f if l.strip()]
        for l in lines[1:]:  # Bỏ header
            parts = [p.strip() for p in l.split(",")]
            if len(parts) >= 5:
                # parts[0]: timestamp, parts[1]: temp, parts[2]: clock, parts[3]: vram, parts[4]: util
                try:
                    temp_val = float(parts[1].replace("C", "").strip())
                    clock_val = float(parts[2].replace("MHz", "").strip())
                    vram_val = float(parts[3].replace("MiB", "").strip())
                    util_val = float(parts[4].replace("%", "").strip())
                    temps.append(temp_val)
                    clocks.append(clock_val)
                    vrams.append(vram_val)
                    utils.append(util_val)
                except ValueError:
                    continue
    except Exception as exc:
        print(f"Lỗi đọc telemetry: {exc}")

    return {
        "mean_temp": statistics.mean(temps) if temps else None,
        "max_temp": max(temps) if temps else None,
        "mean_sm_clock": statistics.mean(clocks) if clocks else None,
        "mean_vram_mib": statistics.mean(vrams) if vrams else None,
        "mean_gpu_util": statistics.mean(utils) if utils else None,
    }


def main():
    print("=" * 80)
    print("KHỞI ĐỘNG TEST ĐỘ BỀN (ENDURANCE TEST) - 20 PHÚT LIÊN TỤC KHÔNG NGHỈ")
    print(f"Mô hình: {MODEL_NAME} | Device: GPU (RTX 4060, num_gpu=999)")
    print(f"Prompt: Loại (a) Full-Context (~4.000 tokens) | Context window: 8192")
    print(f"Thời gian test dự kiến: {DURATION_MINUTES} phút ({DURATION_SECONDS} giây)")
    print(f"Theo dõi định kỳ: Báo cáo kết quả mỗi 5 phút một lần (4 cửa sổ)")
    print("=" * 80)

    # 1. Khởi động logger telemetry
    gpu_proc, gpu_file_handle = start_gpu_logger(GPU_LOG_FILE)
    print(f"Đã kích hoạt GPU telemetry logger tại: {GPU_LOG_FILE}")

    # Mở file log JSONL
    calls_log_f = open(CALLS_LOG_FILE, "w", encoding="utf-8")

    window_records: List[List[Dict[str, Any]]] = [[], [], [], []]
    window_start_times: List[float] = []

    t_test_start = time.perf_counter()
    current_window_idx = 0
    window_start_times.append(t_test_start)

    iter_count = 0
    payload = {
        "model": MODEL_NAME,
        "prompt": prompt_a,
        "stream": False,
        "options": {
            "num_gpu": 999,
            "temperature": 0.0,
            "num_ctx": 8192,
            "num_predict": 64,
        },
    }

    print("\nBắt đầu chạy stress-test liên tục không nghỉ...")

    try:
        while True:
            t_now = time.perf_counter()
            elapsed_total = t_now - t_test_start
            if elapsed_total >= DURATION_SECONDS:
                break

            # Kiểm tra xem có chuyển sang cửa sổ 5 phút tiếp theo không
            win_idx = min(3, int(elapsed_total // 300))
            if win_idx > current_window_idx:
                # Đóng và in thống kê cửa sổ vừa hoàn thành
                w_completed = current_window_idx
                w_recs = window_records[w_completed]
                w_time = time.perf_counter() - window_start_times[w_completed]

                w_tps = [r["tok_per_sec"] for r in w_recs if r["tok_per_sec"] > 0]
                w_eval_dur = [r["eval_duration_s"] for r in w_recs]
                w_prefill_dur = [r["prompt_eval_duration_s"] for r in w_recs]
                w_tot_dur = [r["total_duration_s"] for r in w_recs]

                mean_tps = statistics.mean(w_tps) if w_tps else 0.0
                mean_eval = statistics.mean(w_eval_dur) if w_eval_dur else 0.0
                mean_tot = statistics.mean(w_tot_dur) if w_tot_dur else 0.0

                print("\n" + "-" * 75)
                print(f">>> HOÀN THÀNH CỬA SỔ {w_completed + 1} (Phút {w_completed*5} - {(w_completed+1)*5}):")
                print(f"    - Số lượt hoàn thành: {len(w_recs)} lượt ({len(w_recs)/w_time*60:.1f} lượt/phút)")
                print(f"    - Tốc độ sinh token: {mean_tps:.2f} tokens/s (eval_duration tb: {mean_eval:.3f}s)")
                print(f"    - Tổng thời gian tb: {mean_tot:.3f}s/lượt")
                print("-" * 75 + "\n")

                current_window_idx = win_idx
                window_start_times.append(time.perf_counter())

            # Thực hiện lời gọi API
            iter_count += 1
            t_call_0 = time.perf_counter()
            try:
                resp = requests.post(OLLAMA_URL, json=payload, timeout=120.0)
                call_wall_s = time.perf_counter() - t_call_0

                if resp.status_code == 200:
                    d = resp.json()
                    p_cnt = d.get("prompt_eval_count", 0)
                    p_dur_s = d.get("prompt_eval_duration", 0) / 1e9
                    e_cnt = d.get("eval_count", 0)
                    e_dur_s = d.get("eval_duration", 0) / 1e9
                    tot_dur_s = d.get("total_duration", 0) / 1e9
                    tps = e_cnt / e_dur_s if e_dur_s > 0 else 0.0

                    rec = {
                        "iteration": iter_count,
                        "window_idx": current_window_idx,
                        "elapsed_s": round(time.perf_counter() - t_test_start, 2),
                        "prompt_eval_count": p_cnt,
                        "prompt_eval_duration_s": round(p_dur_s, 4),
                        "eval_count": e_cnt,
                        "eval_duration_s": round(e_dur_s, 4),
                        "total_duration_s": round(tot_dur_s, 4),
                        "wall_time_s": round(call_wall_s, 4),
                        "tok_per_sec": round(tps, 2),
                    }
                    window_records[current_window_idx].append(rec)
                    calls_log_f.write(json.dumps(rec) + "\n")
                    calls_log_f.flush()

                    if iter_count % 50 == 0:
                        print(f"  [Đã chạy {iter_count:4d} lượt | {elapsed_total/60:.1f}/{DURATION_MINUTES} phút] Lượt gần nhất: {tps:.1f} t/s | Tot={tot_dur_s:.3f}s")
                else:
                    print(f"  [LỖI API iter {iter_count}]: HTTP {resp.status_code}")
            except Exception as exc:
                print(f"  [NGOẠI LỆ iter {iter_count}]: {exc}")

    finally:
        # Dọn dẹp tiến trình telemetry và file handle
        try:
            gpu_proc.terminate()
            gpu_proc.wait(timeout=3)
        except Exception:
            gpu_proc.kill()
        gpu_file_handle.close()
        calls_log_f.close()
        print("Đã dừng telemetry logger và đóng file log.")

    total_time_taken = time.perf_counter() - t_test_start
    print(f"\nStress-test hoàn tất: {iter_count} lượt chạy trong {total_time_taken:.1f}s ({total_time_taken/60:.2f} phút).")

    # 2. Tổng hợp số liệu theo 4 cửa sổ 5 phút
    windows_summary = []
    base_tps = None

    print("\n" + "=" * 95)
    print("BẢNG TỔNG HỢP KIỂM ĐỊNH ĐỘ BỀN (ENDURANCE TEST BREAKDOWN THEO CỬA SỔ 5 PHÚT)")
    print("=" * 95)
    print(f"{'Cửa sổ':<16} | {'Số lượt':<10} | {'Tốc độ sinh (t/s)':<22} | {'Eval Duration (s)':<20} | {'Prefill (s)':<14} | {'Độ lệch so với W1':<18}")
    print("-" * 95)

    for w_idx in range(4):
        w_recs = window_records[w_idx]
        if not w_recs:
            continue
        tps_list = [r["tok_per_sec"] for r in w_recs if r["tok_per_sec"] > 0]
        eval_list = [r["eval_duration_s"] for r in w_recs]
        p_dur_list = [r["prompt_eval_duration_s"] for r in w_recs]

        mean_tps = statistics.mean(tps_list)
        std_tps = statistics.stdev(tps_list) if len(tps_list) > 1 else 0.0
        mean_eval = statistics.mean(eval_list)
        std_eval = statistics.stdev(eval_list) if len(eval_list) > 1 else 0.0
        mean_p = statistics.mean(p_dur_list)

        if w_idx == 0:
            base_tps = mean_tps
            pct_change_str = "0.0% (Gốc / Baseline)"
            pct_change = 0.0
        else:
            pct_change = ((mean_tps - base_tps) / base_tps) * 100.0 if base_tps else 0.0
            pct_change_str = f"{pct_change:+.2f}%"

        win_label = f"W{w_idx+1} ({w_idx*5}-{(w_idx+1)*5}m)"
        tps_str = f"{mean_tps:.2f} ± {std_tps:.2f}"
        eval_str = f"{mean_eval:.3f} ± {std_eval:.3f}"
        p_str = f"{mean_p:.3f}s"

        print(f"{win_label:<16} | {len(w_recs):<10} | {tps_str:<22} | {eval_str:<20} | {p_str:<14} | {pct_change_str:<18}")

        windows_summary.append({
            "window": w_idx + 1,
            "label": win_label,
            "num_calls": len(w_recs),
            "tokens_per_sec_mean": mean_tps,
            "tokens_per_sec_std": std_tps,
            "eval_duration_mean_s": mean_eval,
            "eval_duration_std_s": std_eval,
            "prompt_eval_duration_mean_s": mean_p,
            "pct_change_vs_w1": pct_change,
        })

    # Phân tích toàn bộ file GPU telemetry
    telemetry_data = parse_gpu_telemetry_for_window(GPU_LOG_FILE, "", "")
    print("\nTHÔNG SỐ PHẦN CỨNG GPU TRUNG BÌNH TOÀN ĐỢT TEST:")
    print(f"  - Nhiệt độ GPU trung bình: {telemetry_data.get('mean_temp', 0):.1f} °C (Đỉnh cực đại: {telemetry_data.get('max_temp', 0):.1f} °C)")
    print(f"  - Xung nhịp SM trung bình: {telemetry_data.get('mean_sm_clock', 0):.1f} MHz")
    print(f"  - Dung lượng VRAM chiếm dụng trung bình: {telemetry_data.get('mean_vram_mib', 0):.1f} MiB")
    print(f"  - Tải GPU Utilization: {telemetry_data.get('mean_gpu_util', 0):.1f} %")

    # Kiểm tra điều kiện dừng / cảnh báo Thermal Throttling
    max_drop = 0.0
    for w in windows_summary[1:]:
        if w["pct_change_vs_w1"] < max_drop:
            max_drop = w["pct_change_vs_w1"]

    has_thermal_throttling = abs(max_drop) >= 20.0 and max_drop < 0
    print("\n" + "=" * 80)
    print("KẾT LUẬN KIỂM ĐỊNH THERMAL THROTTLING:")
    if has_thermal_throttling:
        print(f"  [CẢNH BÁO NGUY HIỂM]: Tốc độ sinh token sụt giảm {abs(max_drop):.2f}% (vượt ngưỡng cho phép 20%)!")
        print("  => KHÔNG ĐƯỢC PHÉP CHẠY GIAI ĐOẠN C QUA ĐÊM KHÔNG GIÁM SÁT TRÊN GPU NÀY.")
    else:
        print(f"  [ĐẠT TIÊU CHUẨN ĐỘ BỀN]: Độ biến thiên tốc độ qua 4 cửa sổ chỉ là {max_drop:+.2f}% (nằm trong giới hạn < 20%).")
        print("  => Không xuất hiện hiện tượng sụt giảm hiệu năng nhiệt nghiêm trọng trong 20 phút chạy liên tục.")
    print("=" * 80)

    # Lưu kết quả tóm tắt
    final_output = {
        "model": MODEL_NAME,
        "duration_minutes": DURATION_MINUTES,
        "total_calls": iter_count,
        "total_time_seconds": total_time_taken,
        "has_thermal_throttling": has_thermal_throttling,
        "max_speed_drop_pct": max_drop,
        "windows": windows_summary,
        "gpu_telemetry": telemetry_data,
    }
    with open(SUMMARY_FILE, "w", encoding="utf-8") as f:
        json.dump(final_output, f, indent=2, ensure_ascii=False)
    print(f"\nĐã lưu báo cáo tổng hợp vào: {SUMMARY_FILE}\n")


if __name__ == "__main__":
    main()
