"""
Script: scratch/run_stage_c_cut2_generator.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích: Chạy Generator cho toàn bộ LÁT CẮT 2 (Cut 2, N=400 câu LongMemEval Factual)
          trên trọn vẹn 6 cấu hình (C1 đến C6) = 2.400 lượt sinh.
          Sử dụng kho dữ liệu độc lập: data/benchmark_longmemeval_cut2_store.
          Tham số đóng băng chuẩn: K_min=3, tau_low=0.44, tau_high=0.48, delta_margin=0.02.
"""

import json
import os
import sys
import time
import random
import requests
from typing import List, Dict, Any, Set, Tuple

from dotenv import load_dotenv
load_dotenv(r"c:\ncTLCN\.env")

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import SentenceTransformerEmbeddingProvider, EpisodicStoreManager
from semantic_memory import SemanticStoreManager, SemanticMemoryConfig
from dual_memory_agent import (
    DualMemoryAgent,
    DualMemoryAgentConfig,
    AgentMode,
    OllamaGeneratorClient,
)
from qa_evaluator import compute_token_f1

class RotatingArbitratorClient:
    """
    Arbitrator Tầng 2 xoay vòng các Google Direct keys và fallback Proxy Shopaikey.
    Bảo đảm không bị gián đoạn do 429 trên 400 câu hỏi mới của Cut 2.
    """
    def __init__(self, google_keys: List[str], proxy_url: str = "https://api.shopaikey.com", proxy_key: str = None):
        self.google_keys = google_keys
        self.proxy_url = proxy_url.rstrip("/")
        self.proxy_key = proxy_key or os.getenv("SHOPAIKEY_PROXY_KEY", "")
        self.model_name = "gemini-3.5-flash-lite"
        self.key_idx = 0
        self.stats = {"google": 0, "proxy": 0, "errors": 0}

    def evaluate(self, prompt: str) -> Tuple[str, int, int, float]:
        return self.evaluate_intent(prompt)

    def evaluate_intent(self, prompt: str) -> Tuple[str, int, int, float]:
        t0 = time.perf_counter()
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.0, "maxOutputTokens": 10}
        }

        # Thử lần lượt qua Google Direct keys
        max_attempts = 4
        for attempt in range(max_attempts):
            cur_key = self.google_keys[self.key_idx % len(self.google_keys)]
            self.key_idx += 1
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model_name}:generateContent?key={cur_key}"
            try:
                resp = requests.post(url, json=payload, timeout=20.0)
                lat_ms = (time.perf_counter() - t0) * 1000.0
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        text = " ".join(p.get("text", "") for p in parts if p.get("text")).strip().upper()
                        usage = data.get("usageMetadata", {})
                        tin = usage.get("promptTokenCount", max(1, len(prompt) // 4))
                        tout = usage.get("candidatesTokenCount", 1)
                        if "YES" in text or "NO" in text:
                            self.stats["google"] += 1
                            return text, tin, tout, lat_ms
                elif resp.status_code == 429:
                    time.sleep(1.0)
                    continue
            except Exception:
                time.sleep(1.0)

        # Fallback sang Proxy Shopaikey nếu các Google keys đều bận
        if self.proxy_key:
            proxy_endpoint = f"{self.proxy_url}/v1beta/models/{self.model_name}:generateContent"
            headers = {"Authorization": f"Bearer {self.proxy_key}", "Content-Type": "application/json"}
            try:
                resp = requests.post(proxy_endpoint, headers=headers, json=payload, timeout=25.0)
                lat_ms = (time.perf_counter() - t0) * 1000.0
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        text = " ".join(p.get("text", "") for p in parts if p.get("text")).strip().upper()
                        usage = data.get("usageMetadata", {})
                        tin = usage.get("promptTokenCount", max(1, len(prompt) // 4))
                        tout = usage.get("candidatesTokenCount", 1)
                        if "YES" in text or "NO" in text:
                            self.stats["proxy"] += 1
                            return text, tin, tout, lat_ms
            except Exception as e:
                self.stats["errors"] += 1

        raise RuntimeError(f"Arbitrator failed after Google & Proxy attempts! Prompt: '{prompt[:100]}'")

def run_cut2_generator():
    store_path = r"c:\ncTLCN\data\benchmark_longmemeval_cut2_store"
    collection_name = "longmemeval_cut2_traces"
    questions_path = r"c:\ncTLCN\data\stage_c_cut2_questions.json"
    results_path = r"c:\ncTLCN\data\stage_c_cut2_results.jsonl"

    print("=" * 90)
    print("KHỞI ĐỘNG GENERATOR TOÀN DIỆN CHO LÁT CẮT 2 (CUT 2, N=400 CÂU LONGMEMEVAL)")
    print(f"Store: {store_path} | Collection: {collection_name}")
    print(f"Questions: {questions_path} | Results: {results_path}")
    print("=" * 90)

    # 1. Nạp câu hỏi
    with open(questions_path, "r", encoding="utf-8") as f:
        questions = json.load(f)
    print(f"[*] Đã nạp {len(questions)} câu hỏi Lát cắt 2 (Kỳ vọng: 400).")
    assert len(questions) == 400, f"Sai số câu: {len(questions)}"

    # 2. Khởi tạo Episodic & Semantic Store
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    episodic_store = EpisodicStoreManager(
        persist_directory=store_path,
        collection_name=collection_name,
        backend="chroma",
        embedding_provider=embedder,
    )
    total_traces = episodic_store.count()
    print(f"[*] Chroma Store Cut 2: {total_traces} traces (Kỳ vọng: 197,352).")
    assert total_traces == 197352, f"Sai lệch traces: {total_traces} != 197352"

    semantic_cfg = SemanticMemoryConfig(
        persist_directory=r"c:\ncTLCN\data\benchmark_semantic_store",
        decay_rate=0.05,
        prune_threshold=0.15,
        summary_model="gemini-3.5-flash-lite"
    )
    semantic_store = SemanticStoreManager(config=semantic_cfg, embedding_provider=embedder)

    # 3. Nạp Google Direct keys
    google_keys = []
    for i in range(1, 11):
        k = os.getenv(f"GEMINI_API_KEY_{i}")
        if k and k.strip():
            google_keys.append(k.strip())
    print(f"[*] Đã nạp {len(google_keys)} Google Direct API keys cho Arbitrator.")
    arbitrator_client = RotatingArbitratorClient(google_keys=google_keys)

    # 4. Kiểm tra Checkpoint
    completed_keys: Set[Tuple[str, str]] = set()
    records: List[Dict[str, Any]] = []
    if os.path.exists(results_path):
        with open(results_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        rec = json.loads(line)
                        completed_keys.add((rec["config"], rec["uid"]))
                        records.append(rec)
                    except Exception:
                        pass
        print(f"[*] CHECKPOINT: Đã có {len(completed_keys)} / 2.400 lượt hoàn tất từ trước.")

    # 5. Danh sách 6 cấu hình cần chạy
    configs_to_run = [
        (AgentMode.C1_FULL_CONTEXT, "C1_FULL_CONTEXT", 6144),
        (AgentMode.C2_ALWAYS_RETRIEVE_TOP_K, "C2_ALWAYS_RETRIEVE_TOP_K", 2048),
        (AgentMode.C3_ALWAYS_RETRIEVE_SCORE_CUTOFF, "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF", 2048),
        (AgentMode.C4_SINGLE_THRESHOLD, "C4_SINGLE_THRESHOLD", 2048),
        (AgentMode.C5_PROPOSED_V1_STRICT, "C5_PROPOSED_V1_STRICT", 2048),
        (AgentMode.C6_PROPOSED_V2_MACRO, "C6_PROPOSED_V2_MACRO", 2048),
    ]

    t0_all = time.time()
    for mode, cfg_name, n_ctx in configs_to_run:
        print("\n" + "=" * 80)
        print(f">>> BẮT ĐẦU CHẠY CẤU HÌNH: {cfg_name} (num_ctx={n_ctx}, N=400) <<<")
        print("=" * 80)

        generator_client = OllamaGeneratorClient(
            model="gemma2:9b",
            default_num_ctx=n_ctx,
            timeout_sec=120.0
        )
        agent_cfg = DualMemoryAgentConfig(
            mode=mode,
            tau_low=0.44,
            tau_high=0.48,
            delta_margin=0.02,
            adaptive_k_min=3,
            c4_theta=0.48,
            c3_alpha=0.80,
            top_k_episodic=5,
            enable_logging=False,
            eval_mode=True
        )
        agent = DualMemoryAgent(
            episodic_store=episodic_store,
            semantic_store=semantic_store,
            generator_client=generator_client,
            arbitrator_client=arbitrator_client,
            config=agent_cfg
        )

        cfg_done = sum(1 for (c, u) in completed_keys if c == cfg_name)
        if cfg_done == 400:
            print(f"[*] Cấu hình {cfg_name} đã hoàn tất 400/400 câu từ trước!")
            continue

        t0_cfg = time.time()
        for q_idx, q in enumerate(questions, 1):
            uid = q["uid"]
            qid = uid.replace("longmem_", "")
            query = q["question"]
            gold = str(q["ground_truth"])
            cat = q["category"]

            if (cfg_name, uid) in completed_keys:
                continue

            time.sleep(0.35)  # Pacing an toàn

            t_step0 = time.time()
            turn_res = agent.step(
                user_query=query,
                session_id=qid,
                turn_id=q_idx,
                eval_mode=True
            )
            step_lat_ms = (time.time() - t_step0) * 1000.0
            pred = turn_res.agent_response.strip()
            f1 = compute_token_f1(pred, gold)

            rec = {
                "run_id": f"stage_c_cut2_{cfg_name[:2].lower()}_{uid}",
                "batch": "cut2_longmemeval",
                "config": cfg_name,
                "uid": uid,
                "category": cat,
                "query": query,
                "ground_truth": gold,
                "prediction": pred,
                "judge_decision": "PENDING_OFFLINE_EVAL",
                "is_correct": False,
                "is_vietnamese": False,
                "f1": round(f1, 4),
                "latency_ms": round(step_lat_ms, 1),
                "judge_latency_ms": 0.0,
                "prompt_tokens": turn_res.tokens_prompt_generator,
                "gating_tokens": turn_res.tokens_gating_in + turn_res.tokens_gating_out,
                "gating_decision": turn_res.gating_decision.value if hasattr(turn_res.gating_decision, "value") else str(turn_res.gating_decision),
                "gating_zone": turn_res.gating_zone.value if hasattr(turn_res.gating_zone, "value") else str(turn_res.gating_zone),
                "tier_used": turn_res.tier_used,
                "gating_s1": round(turn_res.s_1, 4),
                "gating_delta_s": round(turn_res.delta_s, 4),
                "episodes_retrieved": turn_res.episodes_retrieved_count,
                "model": "gemma2:9b",
                "num_ctx": n_ctx,
                "benchmark": "longmemeval_cut2",
                "sample_id": qid,
                "turn_id": q_idx,
                "judge_source": None,
                "version": "cut2_v1",
                "k_min": 3
            }

            records.append(rec)
            completed_keys.add((cfg_name, uid))

            # Checkpoint nguyên tử sau mỗi 10 câu
            if len(records) % 10 == 0 or q_idx == len(questions):
                tmp_path = results_path + ".tmp"
                with open(tmp_path, "w", encoding="utf-8") as f_tmp:
                    for r in records:
                        f_tmp.write(json.dumps(r, ensure_ascii=False) + "\n")
                os.replace(tmp_path, results_path)

            # In tiến độ định kỳ mỗi 20 câu
            done_in_cfg = sum(1 for (c, u) in completed_keys if c == cfg_name)
            if done_in_cfg % 20 == 0 or done_in_cfg == len(questions):
                elapsed_m = (time.time() - t0_cfg) / 60.0
                speed = done_in_cfg / elapsed_m if elapsed_m > 0 else 0
                eta_m = (len(questions) - done_in_cfg) / speed if speed > 0 else 0
                avg_f1 = sum(float(r.get("f1", 0.0)) for r in records if r.get("config") == cfg_name) / done_in_cfg
                print(f"  [{cfg_name[:8]:8s}] {done_in_cfg:3d}/400 ({done_in_cfg/400*100:5.1f}%) | "
                      f"F1: {avg_f1:.4f} | {speed:4.1f} req/m | ETA: {eta_m:4.1f}m", flush=True)

        print(f"\n[HOÀN TẤT] Xong Generator cho {cfg_name}!")

    print("\n" + "=" * 90)
    print(f"HOÀN TẤT TOÀN BỘ 2.400 LƯỢT GENERATOR LÁT CẮT 2 SAU {(time.time()-t0_all)/60:.1f} PHÚT!")
    print(f"Kết quả lưu tại: {results_path}")
    print("=" * 90)

if __name__ == "__main__":
    run_cut2_generator()
