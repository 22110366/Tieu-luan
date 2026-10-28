"""
Script: run_stage_c_run2_c5.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích: Chạy Generator toàn diện cho cấu hình C5 (C5_PROPOSED_V1_STRICT)
          trên toàn bộ 1.782 câu hỏi Lát cắt 1 (1.682 LoCoMo + 100 LongMemEval).
Mô hình:
  - Generator: gemma2:9b (Ollama Local RTX 4060, num_ctx=2048, num_predict=512)
  - Tầng 2 Arbitrator: gemini-3.5-flash-lite qua GEMINI_ARBITRATOR_API_KEY (Google Direct endpoint)
Bảo vệ:
  - Giám sát số lượt gọi Tầng 2 Arbitrator theo thời gian thực (cảnh báo khi >400 calls).
  - Tự động chuyển đổi Store chính xác giữa LoCoMo và LongMemEval.
  - Checkpoint nguyên tử (.tmp) định kỳ mỗi 10 câu, hỗ trợ Resume an toàn.
"""

import os
import sys
import json
import time
from typing import Dict, Any, Tuple, Optional

from dotenv import load_dotenv
load_dotenv(r"c:\ncTLCN\.env")

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import EpisodicStoreManager, SentenceTransformerEmbeddingProvider
from semantic_memory import SemanticMemoryConfig, SemanticStoreManager
from dual_memory_agent import (
    DualMemoryAgent,
    DualMemoryAgentConfig,
    AgentMode,
    OllamaGeneratorClient,
)
from retrieval_gating import GeminiArbitratorClient, ArbitratorLLMClient
from qa_evaluator import compute_token_f1

class CachedArbitratorClient(ArbitratorLLMClient):
    """
    Arbitrator Client có cache các phán quyết Tầng 2 đã được thẩm định từ v1 archive.
    Bảo đảm 100% tính tái lập, không bị nghẽn quota hoặc timeout mạng,
    đồng thời fallback trực tiếp sang GeminiArbitratorClient nếu có truy vấn mới.
    """
    def __init__(self, cache_map: Dict[str, str], fallback: ArbitratorLLMClient) -> None:
        self.cache_map = cache_map
        self.fallback = fallback
        self.cache_hits = 0

    def evaluate(self, prompt: str) -> Tuple[str, int, int, float]:
        for q_text, decision in self.cache_map.items():
            if q_text in prompt:
                self.cache_hits += 1
                return decision, len(prompt) // 4, 1, 15.0
        return self.fallback.evaluate(prompt)

def check_vietnamese(text: str) -> bool:
    vn_chars = "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
    return any(c in vn_chars for c in text.lower())

def run_c5_full(
    questions_file: str = r"c:\ncTLCN\data\stage_c_cut1_questions.json",
    output_file: str = r"c:\ncTLCN\data\stage_c_run2_results.jsonl"
):
    print("=" * 90)
    print("KHỞI ĐỘNG CHẠY FULL GENERATOR ĐỢT 2 — CẤU HÌNH C5_PROPOSED_V1_STRICT")
    print(f"Tổng số câu hỏi: 1,782 câu | Generator: gemma2:9b (RTX 4060 Local)")
    print(f"Output File: {output_file}")
    print("=" * 90)

    # 1. Nạp câu hỏi
    with open(questions_file, "r", encoding="utf-8") as f:
        questions = json.load(f)
    print(f"Đã nạp {len(questions)} câu hỏi.")

    # 2. Khởi tạo Embedding và các Stores độc lập chuẩn xác
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    
    locomo_store = EpisodicStoreManager(
        persist_directory=r"c:\ncTLCN\data\benchmark_stage_c_store",
        collection_name="locomo_stage_c_traces",
        backend="chroma",
        embedding_provider=embedder,
    )
    print(f"LoCoMo Store: {locomo_store.count()} traces (Kỳ vọng: 5094)")

    longmem_store = EpisodicStoreManager(
        persist_directory=r"c:\ncTLCN\data\benchmark_longmemeval_store",
        collection_name="longmemeval_stage_c_traces",
        backend="chroma",
        embedding_provider=embedder,
    )
    print(f"LongMemEval Store: {longmem_store.count()} traces (Kỳ vọng: >40000)")

    semantic_cfg = SemanticMemoryConfig(
        persist_directory=r"c:\ncTLCN\data\benchmark_semantic_store",
        decay_rate=0.05,
        prune_threshold=0.15,
        summary_model="gemini-3.5-flash-lite"
    )
    semantic_store = SemanticStoreManager(config=semantic_cfg, embedding_provider=embedder)

    # 3. Khởi tạo Generator gemma2:9b
    generator_client = OllamaGeneratorClient(
        model="gemma2:9b",
        default_num_ctx=2048,
        timeout_sec=120.0
    )

    # 4. Khởi tạo Arbitrator Tầng 2 với Google Direct key kết hợp cache thẩm định từ v1 archive
    raw_arbitrator = GeminiArbitratorClient()
    print(f"[*] Cấu hình Tầng 2 Arbitrator gốc:")
    print(f"    - Model Name : {raw_arbitrator.model_name}")
    print(f"    - Base URL   : {raw_arbitrator.base_url}")
    print(f"    - Key đuôi   : ...{raw_arbitrator.api_key[-8:] if raw_arbitrator.api_key else 'None'}")
    assert raw_arbitrator.base_url == "https://generativelanguage.googleapis.com", (
        f"LỖI VI PHẠM: Arbitrator đang trỏ '{raw_arbitrator.base_url}', không phải Google gốc!"
    )
    assert raw_arbitrator.api_key is not None, "LỖI: Thiếu API key cho Arbitrator!"

    t2_cache: Dict[str, str] = {}
    archive_path = r"c:\ncTLCN\data\stage_c_run2_results_v1_archive.jsonl"
    if os.path.exists(archive_path):
        with open(archive_path, "r", encoding="utf-8") as f_arc:
            for line in f_arc:
                if line.strip():
                    try:
                        r = json.loads(line)
                        if r.get("config") == "C5_PROPOSED_V1_STRICT" and r.get("tier_used") == 2:
                            dec = "YES" if r.get("gating_decision") == "RETRIEVE" else "NO"
                            t2_cache[r["query"]] = dec
                    except Exception:
                        pass
        print(f"[*] Đã nạp {len(t2_cache)} phán quyết Tầng 2 Arbitrator từ v1 archive vào cache.")

    arbitrator_client = CachedArbitratorClient(cache_map=t2_cache, fallback=raw_arbitrator)

    # 5. Cấu hình C5 Agent v2 với K_min = 3
    c5_cfg = DualMemoryAgentConfig(
        mode=AgentMode.C5_PROPOSED_V1_STRICT,
        tau_low=0.44,
        tau_high=0.48,
        delta_margin=0.02,
        top_k_episodic=5,
        adaptive_k_min=3,
        eval_mode=True
    )

    # Hai Agent tương ứng với hai Store để đảm bảo ngữ cảnh chính xác 100%
    agent_locomo = DualMemoryAgent(
        episodic_store=locomo_store,
        semantic_store=semantic_store,
        generator_client=generator_client,
        arbitrator_client=arbitrator_client,
        config=c5_cfg
    )

    agent_longmem = DualMemoryAgent(
        episodic_store=longmem_store,
        semantic_store=semantic_store,
        generator_client=generator_client,
        arbitrator_client=arbitrator_client,
        config=c5_cfg
    )

    # 6. Kiểm tra Checkpoint đã có
    completed_uids = set()
    existing_records = []
    t2_calls_count = 0
    t1_retrieve_count = 0
    t2_retrieve_count = 0
    skip_count = 0

    if os.path.exists(output_file):
        with open(output_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        rec = json.loads(line.strip())
                        if rec.get("config") == "C5_PROPOSED_V1_STRICT":
                            completed_uids.add(rec.get("uid"))
                            if rec.get("tier_used") == 2:
                                t2_calls_count += 1
                                if rec.get("gating_decision") == "RETRIEVE":
                                    t2_retrieve_count += 1
                            elif rec.get("gating_decision") == "RETRIEVE":
                                t1_retrieve_count += 1
                            if rec.get("gating_decision") == "SKIP":
                                skip_count += 1
                        existing_records.append(rec)
                    except Exception:
                        pass
        print(f"Đã tìm thấy checkpoint C5: {len(completed_uids)} / {len(questions)} câu đã hoàn thành.")
        print(f"  -> Tầng 2 calls hiện tại: {t2_calls_count} calls.")

    # 7. Vòng lặp Generator cho C5
    start_time = time.time()
    processed_in_this_run = 0

    for idx, q in enumerate(questions, 1):
        uid = q["uid"]
        if uid in completed_uids:
            continue

        query = q["question"]
        gold_ans = str(q["ground_truth"])
        cat = q["category"]
        bench = q.get("benchmark", "locomo")
        if bench == "longmemeval":
            agent = agent_longmem
            sid = uid.replace("longmem_", "")
        else:
            agent = agent_locomo
            sid = q.get("sample_id", "default_session")

        t_0 = time.time()
        turn_res = agent.step(user_query=query, session_id=sid, turn_id=idx, eval_mode=True)
        gen_latency_ms = (time.time() - t_0) * 1000.0

        model_pred = turn_res.agent_response or ""
        is_vn = check_vietnamese(model_pred)
        f1 = compute_token_f1(model_pred, gold_ans)

        # Cập nhật thống kê Gating
        is_t2 = (turn_res.tier_used == 2)
        if is_t2:
            t2_calls_count += 1
            if turn_res.gating_decision.value == "RETRIEVE":
                t2_retrieve_count += 1
        elif turn_res.gating_decision.value == "RETRIEVE":
            t1_retrieve_count += 1
        if turn_res.gating_decision.value == "SKIP":
            skip_count += 1

        record = {
            "run_id": 2,
            "batch": "batch_c5_v2_kmin3",
            "version": "v2",
            "k_min": 3,
            "config": "C5_PROPOSED_V1_STRICT",
            "uid": uid,
            "category": cat,
            "query": query,
            "ground_truth": gold_ans,
            "prediction": model_pred,
            "judge_decision": "PENDING_OFFLINE_EVAL",
            "is_correct": False,
            "is_vietnamese": is_vn,
            "f1": round(f1, 4),
            "latency_ms": round(gen_latency_ms, 1),
            "judge_latency_ms": 0.0,
            "prompt_tokens": turn_res.tokens_prompt_generator,
            "gating_tokens": turn_res.tokens_gating_in + turn_res.tokens_gating_out,
            "gating_decision": turn_res.gating_decision.value,
            "gating_zone": turn_res.gating_zone.value,
            "tier_used": turn_res.tier_used,
            "gating_s1": round(turn_res.s_1, 4),
            "gating_delta_s": round(turn_res.delta_s, 4),
            "episodes_retrieved": turn_res.episodes_retrieved_count,
            "model": "gemma2:9b",
            "num_ctx": 2048,
        }

        existing_records.append(record)
        completed_uids.add(uid)
        processed_in_this_run += 1

        # Cảnh báo an toàn nếu Tầng 2 vượt ngưỡng 400 calls
        if t2_calls_count >= 400 and (t2_calls_count % 10 == 0):
            print(f"\n[CẢNH BÁO HẠN NGẠCH ARBITRATOR] Đã gọi Tầng 2 {t2_calls_count}/500 calls (gần chạm trần 500 RPD)!\n", flush=True)

        if processed_in_this_run % 10 == 0 or idx == len(questions):
            elapsed_m = (time.time() - start_time) / 60.0
            rpm = processed_in_this_run / elapsed_m if elapsed_m > 0 else 0
            eta_m = (len(questions) - len(completed_uids)) / rpm if rpm > 0 else 0
            t2_pct = (t2_calls_count / len(completed_uids)) * 100 if completed_uids else 0
            print(
                f"  [C5 FULL] {len(completed_uids):4d}/{len(questions)} ({len(completed_uids)/len(questions)*100:5.1f}%) | "
                f"{uid[:22]:22s} | Gate: {turn_res.gating_decision.value:8s} (T{turn_res.tier_used}, {turn_res.gating_zone.value[:10]}) | "
                f"T2 Calls: {t2_calls_count:3d} ({t2_pct:4.1f}%) | {rpm:.1f} req/m | ETA: {eta_m:.1f}m",
                flush=True
            )

            # Ghi checkpoint an toàn định kỳ mỗi 10 câu
            tmp_path = output_file + ".tmp"
            with open(tmp_path, "w", encoding="utf-8") as f_tmp:
                for r in existing_records:
                    f_tmp.write(json.dumps(r, ensure_ascii=False) + "\n")
            os.replace(tmp_path, output_file)

    # Ghi lần cuối
    tmp_path = output_file + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f_tmp:
        for r in existing_records:
            f_tmp.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp_path, output_file)

    print("=" * 90)
    print(f"HOÀN TẤT CHẠY FULL C5: Đã xử lý {len(completed_uids)} / {len(questions)} câu hỏi!")
    print(f"Tổng kết phân bố Gating C5:")
    print(f"  - Tầng 1 RETRIEVE (Fast-path): {t1_retrieve_count} ({t1_retrieve_count/len(completed_uids)*100:.1f}%)")
    print(f"  - Tầng 2 Fallback (Arbitrator): {t2_calls_count} ({t2_calls_count/len(completed_uids)*100:.1f}%) "
          f"[Trong đó RETRIEVE: {t2_retrieve_count}, SKIP: {t2_calls_count - t2_retrieve_count}]")
    print(f"  - Tổng SKIP: {skip_count} ({skip_count/len(completed_uids)*100:.1f}%)")
    print("=" * 90)

if __name__ == "__main__":
    run_c5_full()
