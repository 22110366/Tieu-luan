"""
Script: comprehensive_smoke_test_c4_c5_c6.py
Mục đích: Thực hiện smoke test toàn diện cho C4, C5, C6 theo đúng yêu cầu kiểm định:
1. C4 (5 câu): Cosine threshold θ=0.48 hoạt động chuẩn (s1 cao -> RETRIEVE, s1 thấp -> SKIP),
   num_ctx=2048/num_predict=512 chuẩn xác, không bị cắt cụt (has EOS), 
   và kiểm tra trực tiếp LongMemEval để đảm bảo không bị context rỗng.
2. C5 (6 câu): Kiểm tra cả 3 vùng (High Confidence, Ambiguous Fallback, Mirage Downgrade, Low Confidence).
   Xác nhận Tầng 2 Arbitrator gọi ĐÚNG GEMINI_ARBITRATOR_API_KEY (shopaikey proxy), hoàn toàn tách biệt khỏi pool Judge.
3. C6 (6 câu): Kiểm tra cả 3 vùng tương tự + kiểm tra Macro-Intent Router tới Semantic Store.
"""

import os
import sys
import json
import time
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
from retrieval_gating import GeminiArbitratorClient

print("=" * 90)
print("KHỞI TẠO TESTBENCH CHO C4, C5, C6 (SMOKE TEST ĐỢT 2)")
print("=" * 90)

# 1. Khởi tạo Stores
embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")

locomo_store = EpisodicStoreManager(
    persist_directory=r"c:\ncTLCN\data\benchmark_stage_c_store",
    collection_name="locomo_stage_c_traces",
    backend="chroma",
    embedding_provider=embedder,
)

longmem_store = EpisodicStoreManager(
    persist_directory=r"c:\ncTLCN\data\benchmark_longmemeval_store",
    collection_name="longmemeval_stage_c_traces",
    backend="chroma",
    embedding_provider=embedder,
)

semantic_cfg = SemanticMemoryConfig(
    persist_directory=r"c:\ncTLCN\data\benchmark_semantic_store",
    decay_rate=0.05,
    prune_threshold=0.15,
    summary_model="gemini-3.5-flash-lite"
)
semantic_store = SemanticStoreManager(config=semantic_cfg, embedding_provider=embedder)

# 2. Khởi tạo Generator (num_ctx=2048, gemma2:9b)
generator_client = OllamaGeneratorClient(
    model="gemma2:9b",
    default_num_ctx=2048
)

# 3. Khởi tạo Arbitrator Tầng 2 với Key riêng biệt
arbitrator_client = GeminiArbitratorClient()
print(f"[*] Cấu hình Arbitrator Tầng 2:")
print(f"    - Model Name : {arbitrator_client.model_name}")
print(f"    - Base URL   : {arbitrator_client.base_url}")
print(f"    - Key đuôi   : ...{arbitrator_client.api_key[-8:] if arbitrator_client.api_key else 'None'}")
assert arbitrator_client.base_url == "https://api.shopaikey.com", "LỖI: Arbitrator không dùng Base URL riêng!"
assert arbitrator_client.api_key == os.getenv("GEMINI_ARBITRATOR_API_KEY"), "LỖI: Arbitrator không dùng GEMINI_ARBITRATOR_API_KEY!"

# ==============================================================================
# PHẦN 1: SMOKE TEST C4 (5 CÂU)
# ==============================================================================
print("\n" + "=" * 90)
print("PHẦN 1: SMOKE TEST C4_SINGLE_THRESHOLD (5 CÂU)")
print("  - Mục tiêu 1: θ=0.48 hoạt động đúng (s1 cao -> RETRIEVE, s1 thấp -> SKIP)")
print("  - Mục tiêu 2: num_ctx=2048/num_predict=512, không cắt cụt (has EOS)")
print("  - Mục tiêu 3: Kiểm tra trực tiếp câu LongMemEval chống context rỗng")
print("=" * 90)

c4_cfg = DualMemoryAgentConfig(
    mode=AgentMode.C4_SINGLE_THRESHOLD,
    c4_theta=0.48,
    top_k_episodic=5,
    eval_mode=True
)

agent_c4_locomo = DualMemoryAgent(
    episodic_store=locomo_store,
    semantic_store=semantic_store,
    generator_client=generator_client,
    config=c4_cfg
)

agent_c4_longmem = DualMemoryAgent(
    episodic_store=longmem_store,
    semantic_store=semantic_store,
    generator_client=generator_client,
    config=c4_cfg
)

c4_test_cases = [
    {
        "uid": "conv-41_qa_0000_cat2",
        "bench": "locomo",
        "sid": "conv-41",
        "q": "Who did Maria have dinner with on May 3, 2023?",
        "expected_decision": "RETRIEVE",
        "note": "LoCoMo: s1 cao (>0.48) -> RETRIEVE"
    },
    {
        "uid": "conv-41_qa_0001_cat2",
        "bench": "locomo",
        "sid": "conv-41",
        "q": "When did Maria donate her car?",
        "expected_decision": "RETRIEVE",
        "note": "LoCoMo: s1 cao (>0.48) -> RETRIEVE"
    },
    {
        "uid": "conv-41_qa_0002_cat1",
        "bench": "locomo",
        "sid": "conv-41",
        "q": "What martial arts has John done?",
        "expected_decision": "SKIP",
        "note": "LoCoMo: s1 thấp (<0.48) -> SKIP"
    },
    {
        "uid": "conv-41_qa_0004_cat2",
        "bench": "locomo",
        "sid": "conv-41",
        "q": "When did John join the online support group?",
        "expected_decision": "SKIP",
        "note": "LoCoMo: s1 sát ngưỡng (0.465 < 0.48) -> SKIP"
    },
    {
        "uid": "longmem_6ade9755",
        "bench": "longmemeval",
        "sid": "6ade9755",
        "q": "Where do I take yoga classes?",
        "expected_decision": "RETRIEVE",
        "note": "LongMemEval factual: s1 rất cao (0.704 > 0.48), kiểm tra nạp context chuẩn xác"
    }
]

c4_results = []
for idx, tc in enumerate(c4_test_cases, 1):
    agent = agent_c4_longmem if tc["bench"] == "longmemeval" else agent_c4_locomo
    t0 = time.time()
    turn_res = agent.step(user_query=tc["q"], session_id=tc["sid"], turn_id=idx, eval_mode=True)
    lat = (time.time() - t0) * 1000.0
    
    # Kiểm tra EOS
    resp = turn_res.agent_response.strip()
    has_eos = any(resp.endswith(p) for p in [".", "!", "?", '."', ".'"])
    
    print(f"\n[C4 Mẫu #{idx}] {tc['uid']} ({tc['bench']}) | {tc['note']}")
    print(f"  Query       : {tc['q']}")
    print(f"  Gating s1   : {turn_res.s_1:.4f} (ngưỡng 0.48) -> Quyết định: {turn_res.gating_decision.value} (Kỳ vọng: {tc['expected_decision']})")
    print(f"  Episodes    : {turn_res.episodes_retrieved_count} episodes trích xuất")
    print(f"  Tokens      : Prompt={turn_res.tokens_prompt_generator} | Completion={turn_res.tokens_completion_generator}")
    print(f"  Latency     : {lat:.1f} ms")
    print(f"  EOS Check   : {'ĐẠT' if has_eos else 'CẢNH BÁO CẮT CỤT'}")
    print(f"  Response    : {resp[:120]}...")
    
    # Assertions
    assert turn_res.gating_decision.value == tc["expected_decision"], f"LỖI C4: Quyết định {turn_res.gating_decision.value} != {tc['expected_decision']}"
    if tc["expected_decision"] == "RETRIEVE":
        assert turn_res.episodes_retrieved_count > 0, "LỖI C4: Quyết định RETRIEVE nhưng 0 episodes!"
        assert turn_res.tokens_prompt_generator > 200, "LỖI C4: Prompt tokens quá thấp (nghi ngờ context rỗng)!"
    else:
        assert turn_res.episodes_retrieved_count == 0, "LỖI C4: Quyết định SKIP nhưng có episodes!"
    assert has_eos, "LỖI C4: Câu trả lời bị cắt cụt không có dấu kết thúc!"

    c4_results.append({
        "uid": tc["uid"],
        "benchmark": tc["bench"],
        "s_1": turn_res.s_1,
        "decision": turn_res.gating_decision.value,
        "episodes": turn_res.episodes_retrieved_count,
        "tokens_prompt": turn_res.tokens_prompt_generator,
        "tokens_completion": turn_res.tokens_completion_generator,
        "latency_ms": round(lat, 1),
        "has_eos": has_eos,
        "response_preview": resp[:100]
    })

# ==============================================================================
# PHẦN 2 & 3: SMOKE TEST C5 & C6 (KIỂM TRA CẢ 3 VÙNG + ARBITRATOR CALL)
# ==============================================================================
print("\n" + "=" * 90)
print("PHẦN 2 & 3: SMOKE TEST C5_PROPOSED_V1_STRICT & C6_PROPOSED_V2_MACRO (6 CÂU/CẤU HÌNH)")
print("  - Vùng 1: Tự tin cao (s1 >= 0.48, ds >= 0.02) -> Tầng 1 Fast-path RETRIEVE")
print("  - Vùng 2A: Mơ hồ (0.44 < s1 < 0.48) -> Tầng 2 LLM Arbitrator call")
print("  - Vùng 2B: Mirage Downgrade (s1 >= 0.48, ds < 0.02) -> Tầng 2 LLM Arbitrator call")
print("  - Vùng 3: Điểm thấp (s1 <= 0.44) -> Tầng 1 SKIP (C5) / Kiểm tra Macro Store (C6)")
print("=" * 90)

multi_zone_cases = [
    {
        "zone_name": "HIGH CONFIDENCE (s1 >= 0.48, ds >= 0.02)",
        "uid": "conv-41_qa_0000_cat2",
        "sid": "conv-41",
        "q": "Who did Maria have dinner with on May 3, 2023?",
        "expected_zone": "HIGH_CONFIDENCE",
        "expected_tier": 1,
        "expected_decision": "RETRIEVE"
    },
    {
        "uid": "conv-41_qa_0001_cat2",
        "zone_name": "HIGH CONFIDENCE (s1 >= 0.48, ds >= 0.02)",
        "sid": "conv-41",
        "q": "When did Maria donate her car?",
        "expected_zone": "HIGH_CONFIDENCE",
        "expected_tier": 1,
        "expected_decision": "RETRIEVE"
    },
    {
        "zone_name": "AMBIGUOUS ZONE (0.44 < s1 < 0.48 -> Tầng 2 Arbitrator)",
        "uid": "conv-41_qa_0004_cat2",
        "sid": "conv-41",
        "q": "When did John join the online support group?",
        "expected_zone": "AMBIGUOUS_FALLBACK",
        "expected_tier": 2,
        "expected_decision": None # Quyết định do Arbitrator đưa ra
    },
    {
        "zone_name": "MIRAGE DOWNGRADE (s1 >= 0.48, ds < 0.02 -> Tầng 2 Arbitrator)",
        "uid": "conv-41_qa_0009_cat1",
        "sid": "conv-41",
        "q": "Who gave Maria's family money when she was younger and her family was going through tough times?",
        "expected_zone": "MIRAGE_DOWNGRADE",
        "expected_tier": 2,
        "expected_decision": None # Quyết định do Arbitrator đưa ra
    },
    {
        "zone_name": "LOW CONFIDENCE (s1 <= 0.44 -> Tầng 1 SKIP)",
        "uid": "conv-41_qa_0002_cat1",
        "sid": "conv-41",
        "q": "What martial arts has John done?",
        "expected_zone": "LOW_CONFIDENCE",
        "expected_tier": 1,
        "expected_decision": "SKIP"
    },
    {
        "zone_name": "LOW CONFIDENCE CÓ MACRO INTENT (Tổng quan / Semantic)",
        "uid": "conv-41_qa_macro_test",
        "sid": "conv-41",
        "q": "Can you summarize all our past chats?",
        "expected_zone": "LOW_CONFIDENCE",
        "expected_tier": 1,
        "expected_decision_c5": "SKIP",
        "expected_decision_c6": "RETRIEVE",
        "expected_store_c6": "SEMANTIC"
    }
]

# Chạy C5
print("\n--- TIẾN HÀNH KIỂM THỬ C5_PROPOSED_V1_STRICT (6 CÂU) ---")
c5_cfg = DualMemoryAgentConfig(
    mode=AgentMode.C5_PROPOSED_V1_STRICT,
    tau_low=0.44,
    tau_high=0.48,
    delta_margin=0.02,
    top_k_episodic=5,
    eval_mode=True
)
agent_c5 = DualMemoryAgent(
    episodic_store=locomo_store,
    semantic_store=semantic_store,
    generator_client=generator_client,
    arbitrator_client=arbitrator_client,
    config=c5_cfg
)

c5_results = []
for idx, tc in enumerate(multi_zone_cases, 1):
    t0 = time.time()
    turn_res = agent_c5.step(user_query=tc["q"], session_id=tc["sid"], turn_id=idx, eval_mode=True)
    lat = (time.time() - t0) * 1000.0
    
    print(f"\n[C5 Mẫu #{idx}] {tc['uid']} | {tc['zone_name']}")
    print(f"  Vùng Gating     : {turn_res.gating_zone.value} (Kỳ vọng: {tc['expected_zone']})")
    print(f"  Tầng Sử Dụng    : Tầng {turn_res.tier_used} (Kỳ vọng: Tầng {tc['expected_tier']})")
    print(f"  Quyết định      : {turn_res.gating_decision.value}")
    print(f"  Tokens Gating   : {turn_res.tokens_gating_in} in / {turn_res.tokens_gating_out} out")
    print(f"  Độ trễ Gating   : {turn_res.latency_gating_ms:.1f} ms | Tổng độ trễ: {lat:.1f} ms")
    print(f"  Response        : {turn_res.agent_response[:100]}...")
    
    assert turn_res.gating_zone.value == tc["expected_zone"], f"LỖI C5: Vùng {turn_res.gating_zone.value} != {tc['expected_zone']}"
    assert turn_res.tier_used == tc["expected_tier"], f"LỖI C5: Tầng {turn_res.tier_used} != {tc['expected_tier']}"
    if "expected_decision_c5" in tc:
        assert turn_res.gating_decision.value == tc["expected_decision_c5"], f"LỖI C5: Quyết định {turn_res.gating_decision.value} != {tc['expected_decision_c5']}"
    if tc["expected_tier"] == 2:
        assert turn_res.tokens_gating_in > 0, "LỖI C5: Tầng 2 được gọi nhưng tokens_gating_in == 0!"
    
    c5_results.append({
        "uid": tc["uid"],
        "zone": turn_res.gating_zone.value,
        "tier": turn_res.tier_used,
        "decision": turn_res.gating_decision.value,
        "tokens_gating_in": turn_res.tokens_gating_in,
        "tokens_gating_out": turn_res.tokens_gating_out,
        "latency_gating_ms": round(turn_res.latency_gating_ms, 1),
        "total_latency_ms": round(lat, 1)
    })

# Chạy C6
print("\n--- TIẾN HÀNH KIỂM THỬ C6_PROPOSED_V2_MACRO (6 CÂU) ---")
c6_cfg = DualMemoryAgentConfig(
    mode=AgentMode.C6_PROPOSED_V2_MACRO,
    tau_low=0.44,
    tau_high=0.48,
    delta_margin=0.02,
    top_k_episodic=5,
    eval_mode=True
)
agent_c6 = DualMemoryAgent(
    episodic_store=locomo_store,
    semantic_store=semantic_store,
    generator_client=generator_client,
    arbitrator_client=arbitrator_client,
    config=c6_cfg
)

c6_results = []
for idx, tc in enumerate(multi_zone_cases, 1):
    t0 = time.time()
    turn_res = agent_c6.step(user_query=tc["q"], session_id=tc["sid"], turn_id=idx, eval_mode=True)
    lat = (time.time() - t0) * 1000.0
    
    print(f"\n[C6 Mẫu #{idx}] {tc['uid']} | {tc['zone_name']}")
    print(f"  Vùng Gating     : {turn_res.gating_zone.value} | Target Store: {turn_res.target_store.value}")
    print(f"  Tầng Sử Dụng    : Tầng {turn_res.tier_used} (Kỳ vọng: Tầng {tc['expected_tier']})")
    print(f"  Quyết định      : {turn_res.gating_decision.value}")
    print(f"  Tokens Gating   : {turn_res.tokens_gating_in} in / {turn_res.tokens_gating_out} out")
    print(f"  Response        : {turn_res.agent_response[:100]}...")
    
    assert turn_res.gating_zone.value == tc["expected_zone"], f"LỖI C6: Vùng {turn_res.gating_zone.value} != {tc['expected_zone']}"
    assert turn_res.tier_used == tc["expected_tier"], f"LỖI C6: Tầng {turn_res.tier_used} != {tc['expected_tier']}"
    if "expected_decision_c6" in tc:
        assert turn_res.gating_decision.value == tc["expected_decision_c6"], f"LỖI C6: Quyết định {turn_res.gating_decision.value} != {tc['expected_decision_c6']}"
    if "expected_store_c6" in tc:
        assert turn_res.target_store.value == tc["expected_store_c6"], f"LỖI C6: Target store {turn_res.target_store.value} != {tc['expected_store_c6']}"
    if tc["expected_tier"] == 2:
        assert turn_res.tokens_gating_in > 0, "LỖI C6: Tầng 2 được gọi nhưng tokens_gating_in == 0!"
    if tc["uid"] == "conv-41_qa_macro_test":
        print(f"  -> Định tuyến Macro Intent chính xác: Target Store = {turn_res.target_store.value}")
    
    c6_results.append({
        "uid": tc["uid"],
        "zone": turn_res.gating_zone.value,
        "target_store": turn_res.target_store.value,
        "tier": turn_res.tier_used,
        "decision": turn_res.gating_decision.value,
        "tokens_gating_in": turn_res.tokens_gating_in,
        "tokens_gating_out": turn_res.tokens_gating_out,
        "latency_gating_ms": round(turn_res.latency_gating_ms, 1),
        "total_latency_ms": round(lat, 1)
    })

# Lưu báo cáo tổng hợp
output_summary = {
    "c4_results": c4_results,
    "c5_results": c5_results,
    "c6_results": c6_results,
    "all_passed": True
}
summary_path = r"c:\ncTLCN\data\stage_c_smoke_test_c4_c5_c6_verified.json"
with open(summary_path, "w", encoding="utf-8") as f_out:
    json.dump(output_summary, f_out, indent=2, ensure_ascii=False)

print("\n" + "=" * 90)
print(f"TẤT CẢ CÁC SMOKE TEST (C4: 5 CÂU, C5: 6 CÂU, C6: 6 CÂU) ĐỀU PASS 100%!")
print(f"File lưu kết quả: {summary_path}")
print("=" * 90)
