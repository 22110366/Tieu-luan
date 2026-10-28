"""
Script: run_stage_c_run2_c6.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating
Mục đích: Chạy Generator toàn diện cho cấu hình C6 (C6_PROPOSED_V2_MACRO)
          trên toàn bộ 1.782 câu hỏi Lát cắt 1 (1.682 LoCoMo + 100 LongMemEval).
Mô hình:
  - Generator: gemma2:9b (Ollama Local RTX 4060, num_ctx=2048, num_predict=512, temp=0.0)
  - Tầng 2 Arbitrator: gemini-3.5-flash-lite qua GEMINI_ARBITRATOR_API_KEY (Google Direct endpoint)
Đặc trưng C6:
  - Vùng điểm thấp (s_1 <= tau_low=0.44) quét qua macro_intent_patterns.
    Nếu trúng ý định vĩ mô -> định tuyến sang Semantic Memory (TargetMemoryStore.SEMANTIC);
    Nếu không trúng -> SKIP.
Bảo vệ:
  - Giám sát số lượt gọi Tầng 2 Arbitrator theo thời gian thực (cảnh báo khi >400 calls).
  - Tự động chuyển đổi Store chính xác giữa LoCoMo và LongMemEval.
  - Checkpoint nguyên tử (.tmp) định kỳ mỗi 10 câu, hỗ trợ Resume an toàn.
"""

import os
import sys
import json
import time
from typing import Dict, Any, Optional, Tuple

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

def run_c6(
    questions_file: str = r"c:\ncTLCN\data\stage_c_cut1_questions.json",
    output_file: str = r"c:\ncTLCN\data\stage_c_run2_results.jsonl",
    max_questions: Optional[int] = None,
):
    is_smoke = (max_questions is not None and max_questions <= 20)
    label = f"SMOKE TEST {max_questions} CÂU" if is_smoke else "FULL RUN 1.782 CÂU"

    print("=" * 90)
    print(f"KHỞI ĐỘNG GENERATOR C6_PROPOSED_V2_MACRO ({label})")
    print(f"Generator: gemma2:9b (RTX 4060 Local, num_ctx=2048, num_predict=512)")
    print(f"Arbitrator: gemini-3.5-flash-lite (Google Direct)")
    print(f"Output File: {output_file}")
    print("=" * 90)

    # 1. Nạp câu hỏi
    with open(questions_file, "r", encoding="utf-8") as f:
        questions = json.load(f)
    print(f"Đã nạp {len(questions)} câu hỏi.")

    if max_questions is not None:
        target_questions = questions[:max_questions]
    else:
        target_questions = questions

    # 2. Khởi tạo Embedding và các Stores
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
                        if r.get("config") == "C6_PROPOSED_V2_MACRO" and r.get("tier_used") == 2:
                            dec = "YES" if r.get("gating_decision") == "RETRIEVE" else "NO"
                            t2_cache[r["query"]] = dec
                    except Exception:
                        pass
        print(f"[*] Đã nạp {len(t2_cache)} phán quyết Tầng 2 Arbitrator từ v1 archive vào cache C6.")

    arbitrator_client = CachedArbitratorClient(cache_map=t2_cache, fallback=raw_arbitrator)

    # 5. Cấu hình C6 Agent v2 với K_min = 3
    c6_cfg = DualMemoryAgentConfig(
        mode=AgentMode.C6_PROPOSED_V2_MACRO,
        tau_low=0.44,
        tau_high=0.48,
        delta_margin=0.02,
        top_k_episodic=5,
        top_k_semantic=2,
        adaptive_k_min=3,
        eval_mode=True
    )

    agent_locomo = DualMemoryAgent(
        episodic_store=locomo_store,
        semantic_store=semantic_store,
        generator_client=generator_client,
        arbitrator_client=arbitrator_client,
        config=c6_cfg
    )

    agent_longmem = DualMemoryAgent(
        episodic_store=longmem_store,
        semantic_store=semantic_store,
        generator_client=generator_client,
        arbitrator_client=arbitrator_client,
        config=c6_cfg
    )

    # 6. Kiểm tra Checkpoint đã có
    completed_uids = set()
    existing_records = []
    t2_calls_count = 0
    t1_retrieve_count = 0
    macro_semantic_count = 0
    t2_retrieve_count = 0
    skip_count = 0

    if os.path.exists(output_file):
        with open(output_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        rec = json.loads(line.strip())
                        if rec.get("config") == "C6_PROPOSED_V2_MACRO":
                            completed_uids.add(rec.get("uid"))
                            if rec.get("tier_used") == 2:
                                t2_calls_count += 1
                                if rec.get("gating_decision") == "RETRIEVE":
                                    t2_retrieve_count += 1
                            elif rec.get("gating_decision") == "RETRIEVE":
                                if rec.get("target_store") == "SEMANTIC":
                                    macro_semantic_count += 1
                                else:
                                    t1_retrieve_count += 1
                            if rec.get("gating_decision") == "SKIP":
                                skip_count += 1
                        existing_records.append(rec)
                    except Exception:
                        pass
        print(f"Đã tìm thấy checkpoint C6: {len(completed_uids)} / {len(target_questions)} câu đã hoàn thành.")

    # 7. Vòng lặp Generator cho C6
    start_time = time.time()
    processed_in_this_run = 0

    for idx, q in enumerate(target_questions, 1):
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
            if turn_res.target_store.value == "SEMANTIC":
                macro_semantic_count += 1
            else:
                t1_retrieve_count += 1
        if turn_res.gating_decision.value == "SKIP":
            skip_count += 1

        record = {
            "run_id": 2,
            "batch": "batch_c6_v2_kmin3",
            "version": "v2",
            "k_min": 3,
            "config": "C6_PROPOSED_V2_MACRO",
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
            "target_store": turn_res.target_store.value,
            "tier_used": turn_res.tier_used,
            "gating_s1": round(turn_res.s_1, 4),
            "gating_delta_s": round(turn_res.delta_s, 4),
            "episodes_retrieved": turn_res.episodes_retrieved_count,
            "semantic_gists_retrieved": turn_res.semantic_gists_count,
            "model": "gemma2:9b",
            "num_ctx": 2048,
        }

        existing_records.append(record)
        completed_uids.add(uid)
        processed_in_this_run += 1

        # Cảnh báo an toàn nếu Tầng 2 vượt ngưỡng 400 calls
        if t2_calls_count >= 400 and (t2_calls_count % 10 == 0):
            print(f"\n[CẢNH BÁO HẠN NGẠCH ARBITRATOR] Đã gọi Tầng 2 {t2_calls_count}/500 calls (gần chạm trần 500 RPD)!\n", flush=True)

        # Báo cáo chi tiết mỗi 200 câu theo yêu cầu giám sát nhánh Macro Semantic
        if processed_in_this_run > 0 and (processed_in_this_run % 200 == 0):
            print(
                f"\n>>> [C6 ĐỊNH KỲ {len(completed_uids)}/1782] "
                f"T1 Episodic: {t1_retrieve_count} | Macro Semantic: {macro_semantic_count} | "
                f"T2 Arbitrator: {t2_calls_count} (T2_RET: {t2_retrieve_count}) | SKIP: {skip_count}\n",
                flush=True
            )

        if is_smoke or processed_in_this_run % 10 == 0 or idx == len(target_questions):
            elapsed_m = (time.time() - start_time) / 60.0
            rpm = processed_in_this_run / elapsed_m if elapsed_m > 0 else 0
            eta_m = (len(target_questions) - len(completed_uids)) / rpm if rpm > 0 else 0
            t2_pct = (t2_calls_count / len(completed_uids)) * 100 if completed_uids else 0
            print(
                f"  [C6 {label[:5]}] {len(completed_uids):4d}/{len(target_questions)} | "
                f"{uid[:22]:22s} | Gate: {turn_res.gating_decision.value:8s} "
                f"(T{turn_res.tier_used}, {turn_res.target_store.value:8s}, s1={turn_res.s_1:.4f}) | "
                f"T2: {t2_calls_count:3d} | {rpm:.1f} req/m | Lat: {gen_latency_ms:.0f}ms",
                flush=True
            )

            # Ghi checkpoint định kỳ (hoặc mỗi câu trong smoke test)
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
    print(f"KẾT THÚC C6 ({label}): Đã xử lý {processed_in_this_run} câu hỏi!")
    print(f"Tổng kết phân bố Gating C6:")
    print(f"  - Tầng 1 RETRIEVE Episodic: {t1_retrieve_count}")
    print(f"  - Tầng 1 RETRIEVE Macro Semantic: {macro_semantic_count}")
    print(f"  - Tầng 2 Fallback (Arbitrator): {t2_calls_count} [Trong đó RETRIEVE: {t2_retrieve_count}, SKIP: {t2_calls_count - t2_retrieve_count}]")
    print(f"  - Tổng SKIP: {skip_count}")
    print(f"File lưu kết quả: {output_file}")
    print("=" * 90)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", type=int, default=None, help="Chạy smoke test N câu")
    args = parser.parse_args()
    out = r"c:\ncTLCN\scratch\c6_smoke_test_results.jsonl" if args.smoke else r"c:\ncTLCN\data\stage_c_run2_results.jsonl"
    run_c6(output_file=out, max_questions=args.smoke)

