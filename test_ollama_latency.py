"""
Script: test_ollama_latency.py
Mục đích: Đo benchmark độ trễ thực tế của mô hình local Ollama (gemma2:9b)
với 3 loại prompt mô phỏng sát thực tế 3 cấu hình trong đề tài TLCN:
  (a) Prompt dài ~4.000 tokens (C1 Recency-Truncated Full-Context)
  (b) Prompt ngắn ~500-800 ký tự (C3 Always-Retrieve Score-Cutoff)
  (c) Prompt cực ngắn Trọng tài Tầng 2 (TA-ARE Gating Arbitrator từ retrieval_gating.py)

Tham số gọi Ollama API:
  - Endpoint: http://localhost:11434/api/generate
  - Model: gemma2:9b
  - options: num_gpu=999, temperature=0.0, num_ctx=8192
  - num_predict:
      * Type (a): 64 (câu trả lời súc tích)
      * Type (b): 64 (câu trả lời súc tích)
      * Type (c): 3 (phán quyết nhị phân YES/NO)

Quy trình:
  - 1 lượt warm-up cho mỗi loại prompt (loại bỏ, không tính vào thống kê).
  - 5 lượt đo chính thức cho từng loại prompt khi model đã ở trong VRAM.
  - Ghi nhận chi tiết: prompt_eval_count, prompt_eval_duration, eval_count, eval_duration, total_duration.
  - Tính toán trung bình, độ lệch chuẩn, và suy diễn ETA cho 1.200 lượt Giai đoạn B và 71.000 lượt Giai đoạn C.
"""

import json
import math
import os
import statistics
import sys
import time
from typing import Any, Dict, List, Tuple
import requests

# Đảm bảo UTF-8 cho Windows Console
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from retrieval_gating import build_ta_are_prompt

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "gemma2:9b"
NUM_RUNS = 5


def build_prompts() -> Tuple[str, str, str]:
    """Khởi tạo 3 loại prompt sát thực tế."""
    # --------------------------------------------------------------------------
    # (a) Prompt dài ~4.000 tokens giống C1 Full-Context
    # --------------------------------------------------------------------------
    raw_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "locomo10_raw.json")
    if os.path.exists(raw_path):
        with open(raw_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        all_turns = []
        for c in data:
            conv = c.get("conversation", {})
            for k, v in conv.items():
                if k.startswith("session_") and not k.endswith("_date_time") and isinstance(v, list):
                    dt = conv.get(k + "_date_time", "2023-01-01")
                    for t in v:
                        speaker = t.get("speaker", "USER").upper()
                        text = t.get("text", "")
                        all_turns.append(f"- [Memory Date: {dt}] {speaker}: {text}")
        joined = "\n\n".join(all_turns)
        bounded = joined[-27500:]  # ~27,500 ký tự tương đương ~4,000-4,100 tokens trong Gemma 2
    else:
        # Fallback tổng hợp nếu không tìm thấy file raw
        dummy_turns = [
            f"- [Memory Date: 2023-05-{i%28+1:02d}T10:00:00] USER: Turn {i} discussion regarding project progress and daily routine."
            for i in range(1, 400)
        ]
        joined = "\n\n".join(dummy_turns)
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

    # --------------------------------------------------------------------------
    # (b) Prompt ngắn ~500-800 ký tự giống C3 Score-Cutoff (3 đoạn ký ức trích xuất)
    # --------------------------------------------------------------------------
    context_b = (
        "### RETRIEVED MEMORY SEGMENTS:\n"
        "- [Memory Date: 2023-05-12T14:30:00] USER: I am planning to visit my aunt in Chicago next month.\n"
        "- [Memory Date: 2023-05-12T14:32:00] ASSISTANT: That sounds like a wonderful trip. Have you booked tickets?\n"
        "- [Memory Date: 2023-06-01T09:15:00] USER: My aunt gave our family some financial support during tough times years ago."
    )
    prompt_b = (
        "You are an AI assistant with access to conversational long-term memory. "
        "Answer the user's question accurately and concisely based on the provided context. "
        "Always respond strictly in English. "
        "If the context does not contain the answer, or if the question has a false premise, state clearly that it is not mentioned.\n\n"
        "Reference Context:\n"
        f"{context_b}\n\n"
        "Question: Who gave Maria's family money when she was younger and her family was going through tough times?\n"
        "Answer:"
    )

    # --------------------------------------------------------------------------
    # (c) Prompt cực ngắn dùng cho Trọng tài Tầng 2 (TA-ARE từ retrieval_gating.py)
    # --------------------------------------------------------------------------
    prompt_c = build_ta_are_prompt(
        query="Did James have a girlfriend during April 2022?",
        recent_gist="Thảo luận về đời sống cá nhân và công việc.",
        current_date="2026-10-25",
    )

    return prompt_a, prompt_b, prompt_c


def call_ollama(prompt: str, num_predict: int) -> Dict[str, Any]:
    """Gửi một request tới endpoint generate của Ollama."""
    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False,
        "options": {
            "num_gpu": 999,
            "temperature": 0.0,
            "num_ctx": 8192,
            "num_predict": num_predict,
        },
    }
    t0 = time.perf_counter()
    resp = requests.post(OLLAMA_URL, json=payload, timeout=120.0)
    wall_ms = (time.perf_counter() - t0) * 1000.0

    if resp.status_code != 200:
        raise RuntimeError(f"Ollama error {resp.status_code}: {resp.text}")

    data = resp.json()
    data["wall_latency_ms"] = wall_ms
    return data


def benchmark_prompt_type(
    prompt_label: str,
    prompt_text: str,
    num_predict: int,
    num_runs: int = 5,
) -> Dict[str, Any]:
    """Chạy 1 lần warm-up + num_runs lần đo lường cho một loại prompt."""
    print(f"\n{'='*75}")
    print(f"BẮT ĐẦU ĐO: {prompt_label}")
    print(f"Độ dài ký tự: {len(prompt_text):,} ký tự | num_predict: {num_predict}")
    print(f"{'='*75}")

    # 1. Warm-up call (không tính vào thống kê)
    print(">>> Đang chạy Warm-up call (loại bỏ khỏi thống kê)...", end="", flush=True)
    t_warm_0 = time.perf_counter()
    warm_data = call_ollama(prompt_text, num_predict)
    t_warm_elapsed = time.perf_counter() - t_warm_0
    print(f" XONG ({t_warm_elapsed:.2f}s, tokens in={warm_data.get('prompt_eval_count')}, out={warm_data.get('eval_count')})")

    # 2. Chạy chính thức num_runs lần
    runs = []
    for i in range(1, num_runs + 1):
        print(f"  [Lần {i}/{num_runs}] Đang gọi API...", end="", flush=True)
        res = call_ollama(prompt_text, num_predict)
        prompt_eval_cnt = res.get("prompt_eval_count", 0)
        prompt_eval_dur_s = res.get("prompt_eval_duration", 0) / 1e9
        eval_cnt = res.get("eval_count", 0)
        eval_dur_s = res.get("eval_duration", 0) / 1e9
        total_dur_s = res.get("total_duration", 0) / 1e9
        wall_s = res["wall_latency_ms"] / 1000.0
        tok_per_sec = eval_cnt / eval_dur_s if eval_dur_s > 0 else 0.0

        run_stat = {
            "run_idx": i,
            "prompt_eval_count": prompt_eval_cnt,
            "prompt_eval_duration_s": prompt_eval_dur_s,
            "eval_count": eval_cnt,
            "eval_duration_s": eval_dur_s,
            "total_duration_s": total_dur_s,
            "wall_latency_s": wall_s,
            "tok_per_sec": tok_per_sec,
            "response": res.get("response", "").strip().replace("\n", " ")[:60],
        }
        runs.append(run_stat)
        print(
            f" Xong in={prompt_eval_cnt} tok ({prompt_eval_dur_s:.3f}s), "
            f"out={eval_cnt} tok ({eval_dur_s:.3f}s, {tok_per_sec:.1f} t/s) | "
            f"Total={total_dur_s:.3f}s"
        )

    # 3. Tổng hợp thống kê
    p_durs = [r["prompt_eval_duration_s"] for r in runs]
    e_durs = [r["eval_duration_s"] for r in runs]
    t_durs = [r["total_duration_s"] for r in runs]
    e_counts = [r["eval_count"] for r in runs]
    tps_list = [r["tok_per_sec"] for r in runs]

    summary = {
        "label": prompt_label,
        "char_len": len(prompt_text),
        "prompt_tokens_mean": statistics.mean([r["prompt_eval_count"] for r in runs]),
        "prompt_eval_duration_mean_s": statistics.mean(p_durs),
        "prompt_eval_duration_std_s": statistics.stdev(p_durs) if len(p_durs) > 1 else 0.0,
        "eval_count_mean": statistics.mean(e_counts),
        "eval_count_std": statistics.stdev(e_counts) if len(e_counts) > 1 else 0.0,
        "eval_duration_mean_s": statistics.mean(e_durs),
        "eval_duration_std_s": statistics.stdev(e_durs) if len(e_durs) > 1 else 0.0,
        "total_duration_mean_s": statistics.mean(t_durs),
        "total_duration_std_s": statistics.stdev(t_durs) if len(t_durs) > 1 else 0.0,
        "tok_per_sec_mean": statistics.mean(tps_list),
        "tok_per_sec_std": statistics.stdev(tps_list) if len(tps_list) > 1 else 0.0,
        "runs": runs,
    }
    return summary


def main():
    print("=" * 80)
    print("THỬ NGHIỆM ĐO BENCHMARK TỐC ĐỘ OLLAMA / GEMMA2:9B (LOCAL GPU)")
    print(f"Target: {MODEL_NAME} | Device: GPU (RTX 4060, num_gpu=999) | Temp: 0.0")
    print("Mục đích: Đo lường tốc độ xử lý thực tế, KHÔNG chạy benchmark thật.")
    print("=" * 80)

    prompt_a, prompt_b, prompt_c = build_prompts()

    # Đo 3 cấu hình
    res_a = benchmark_prompt_type(
        prompt_label="(a) Prompt dài ~4.000 tokens (C1 Full-Context)",
        prompt_text=prompt_a,
        num_predict=64,
        num_runs=NUM_RUNS,
    )

    res_b = benchmark_prompt_type(
        prompt_label="(b) Prompt ngắn ~500-800 ký tự (C3 Score-Cutoff)",
        prompt_text=prompt_b,
        num_predict=64,
        num_runs=NUM_RUNS,
    )

    res_c = benchmark_prompt_type(
        prompt_label="(c) Prompt cực ngắn Trọng tài Tầng 2 (TA-ARE Arbitrator)",
        prompt_text=prompt_c,
        num_predict=3,
        num_runs=NUM_RUNS,
    )

    all_res = [res_a, res_b, res_c]

    # In Bảng tổng hợp chi tiết
    print("\n" + "=" * 95)
    print("BẢNG KẾT QUẢ THỰC ĐO CHI TIẾT (TRUNG BÌNH ± ĐỘ LỆCH CHUẨN, 5 LẦN CHẠY SAU WARM-UP)")
    print("=" * 95)
    header = (
        f"{'Loại Prompt':<38} | {'Prompt Tok':<10} | {'Prefill Time (s)':<18} | "
        f"{'Gen Tok':<8} | {'Gen Time (s)':<16} | {'Total Time (s)':<18} | {'Gen Speed':<12}"
    )
    print(header)
    print("-" * 95)

    for r in all_res:
        label = r["label"]
        p_tok = f"{r['prompt_tokens_mean']:.0f}"
        p_dur = f"{r['prompt_eval_duration_mean_s']:.3f} ± {r['prompt_eval_duration_std_s']:.3f}"
        g_tok = f"{r['eval_count_mean']:.1f}"
        g_dur = f"{r['eval_duration_mean_s']:.3f} ± {r['eval_duration_std_s']:.3f}"
        t_dur = f"{r['total_duration_mean_s']:.3f} ± {r['total_duration_std_s']:.3f}"
        speed = f"{r['tok_per_sec_mean']:.1f} t/s"
        print(f"{label:<38} | {p_tok:<10} | {p_dur:<18} | {g_tok:<8} | {g_dur:<16} | {t_dur:<18} | {speed:<12}")

    # Bảng chi tiết từng lần chạy
    print("\n" + "=" * 95)
    print("CHI TIẾT TỪNG LẦN CHẠY (RUN-BY-RUN BREAKDOWN):")
    print("=" * 95)
    for r in all_res:
        print(f"\n>>> {r['label']}:")
        for run in r["runs"]:
            print(
                f"    Lần {run['run_idx']}: Prefill = {run['prompt_eval_count']} tok in {run['prompt_eval_duration_s']:.3f}s | "
                f"Gen = {run['eval_count']} tok in {run['eval_duration_s']:.3f}s ({run['tok_per_sec']:.1f} t/s) | "
                f"Total = {run['total_duration_s']:.3f}s | Output: '{run['response']}'"
            )

    # --------------------------------------------------------------------------
    # SUY DIỄN ETA CHO 1.200 LƯỢT GIAI ĐOẠN B VÀ 71.000 LƯỢT GIAI ĐOẠN C
    # --------------------------------------------------------------------------
    t_a = res_a["total_duration_mean_s"]
    t_b = res_b["total_duration_mean_s"]
    t_c = res_c["total_duration_mean_s"]

    # Đơn vị giờ và phút
    def format_eta(seconds: float) -> str:
        hours = seconds / 3600.0
        minutes = seconds / 60.0
        if hours >= 24.0:
            days = hours / 24.0
            return f"{days:.2f} ngày ({hours:.1f} giờ)"
        elif hours >= 1.0:
            return f"{hours:.2f} giờ ({minutes:.1f} phút)"
        else:
            return f"{minutes:.2f} phút ({seconds:.1f} giây)"

    print("\n" + "=" * 95)
    print("SUY DIỄN ETA ƯỚC TÍNH (DỰA TRÊN TỔNG THỜI GIAN TRUNG BÌNH THỰC TẾ):")
    print("=" * 95)

    print("\n1. ETA NẾU CHẠY ĐỒNG NHẤT TỪNG LOẠI PROMPT RIÊNG BIỆT:")
    print(f"{'Loại Prompt':<38} | {'Độ trễ/lượt':<15} | {'ETA Giai đoạn B (1.200 lượt)':<28} | {'ETA Giai đoạn C (71.000 lượt)':<28}")
    print("-" * 115)
    print(f"{'(a) Dài ~4.000 tok (C1)':<38} | {t_a:<15.3f}s | {format_eta(1200 * t_a):<28} | {format_eta(71000 * t_a):<28}")
    print(f"{'(b) Ngắn ~500-800 ký tự (C3)':<38} | {t_b:<15.3f}s | {format_eta(1200 * t_b):<28} | {format_eta(71000 * t_b):<28}")
    print(f"{'(c) Trọng tài Tầng 2':<38} | {t_c:<15.3f}s | {format_eta(1200 * t_c):<28} | {format_eta(71000 * t_c):<28}")

    # 2. ETA PIPELINE HỖN HỢP THỰC TẾ TRONG BENCHMARK ĐỀ TÀI:
    # Giai đoạn B (1,200 câu chia 6 configs):
    # - C1: 200 câu dùng Type (a)
    # - C2, C3, C4: 600 câu dùng Type (b)
    # - C5, C6: 400 câu dùng Type (b) + ~49 lượt gọi Trọng tài Type (c) (12.3% traffic T2)
    # - LLM Judge: Cả 1.200 câu đều qua 1 lượt Judge (prompt ~300 tok, out 3 tok, tương đương Type c)
    stage_b_gen_time = (200 * t_a) + (1000 * t_b) + (49 * t_c)
    stage_b_judge_time = 1200 * t_c
    stage_b_total_pipeline = stage_b_gen_time + stage_b_judge_time

    # Giai đoạn C (71,000 lượt phân bổ tương đương):
    # Tỷ lệ 1/6 C1 (11,833 lượt a), 5/6 C2-C6 (59,167 lượt b), Gating Tầng 2 (~2,910 lượt c), Judge (71,000 lượt c)
    stage_c_gen_time = (71000 * (1/6) * t_a) + (71000 * (5/6) * t_b) + (71000 * (2/6) * 0.123 * t_c)
    stage_c_judge_time = 71000 * t_c
    stage_c_total_pipeline = stage_c_gen_time + stage_c_judge_time

    print("\n2. ETA PIPELINE BENCHMARK HỖN HỢP THỰC TẾ (BAO GỒM GENERATOR + GATING T2 + LLM JUDGE):")
    print(f"  * GIAI ĐOẠN B (1.200 lượt đánh giá end-to-end):")
    print(f"      - Thời gian sinh Generator (200 câu C1 + 1.000 câu C2..C6 + 49 câu T2): {format_eta(stage_b_gen_time)}")
    print(f"      - Thời gian chấm LLM Judge (1.200 lượt): {format_eta(stage_b_judge_time)}")
    print(f"      => TỔNG THỜI GIAN BENCHMARK GIAI ĐOẠN B: {format_eta(stage_b_total_pipeline)}")

    print(f"\n  * GIAI ĐOẠN C (71.000 lượt đánh giá end-to-end):")
    print(f"      - Thời gian sinh Generator (11.833 C1 + 59.167 C2..C6 + 2.910 T2): {format_eta(stage_c_gen_time)}")
    print(f"      - Thời gian chấm LLM Judge (71.000 lượt): {format_eta(stage_c_judge_time)}")
    print(f"      => TỔNG THỜI GIAN BENCHMARK GIAI ĐOẠN C: {format_eta(stage_c_total_pipeline)}")

    print("=" * 95)

    # Lưu kết quả ra file JSON
    out_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "ollama_latency_benchmark_results.json")
    save_data = {
        "model": MODEL_NAME,
        "date": "2026-10-25",
        "num_runs": NUM_RUNS,
        "results": all_res,
        "eta": {
            "per_type_1200": {
                "type_a": 1200 * t_a,
                "type_b": 1200 * t_b,
                "type_c": 1200 * t_c,
            },
            "per_type_71000": {
                "type_a": 71000 * t_a,
                "type_b": 71000 * t_b,
                "type_c": 71000 * t_c,
            },
            "mixed_pipeline_stage_b": {
                "gen_seconds": stage_b_gen_time,
                "judge_seconds": stage_b_judge_time,
                "total_seconds": stage_b_total_pipeline,
            },
            "mixed_pipeline_stage_c": {
                "gen_seconds": stage_c_gen_time,
                "judge_seconds": stage_c_judge_time,
                "total_seconds": stage_c_total_pipeline,
            },
        },
    }
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(save_data, f, indent=2, ensure_ascii=False)
    print(f"\nĐã lưu kết quả đo lường chính thức vào: {out_file}\n")


if __name__ == "__main__":
    main()
