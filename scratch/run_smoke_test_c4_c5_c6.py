import os
import sys
import json
import time

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import EpisodicStoreManager, SentenceTransformerEmbeddingProvider
from semantic_memory import SemanticMemoryConfig, SemanticStoreManager
from dual_memory_agent import (
    DualMemoryAgent,
    DualMemoryAgentConfig,
    AgentMode,
    OllamaGeneratorClient,
    MAX_PROMPT_BUDGET_TOKENS
)
from retrieval_gating import GeminiArbitratorClient

print("=" * 90)
print("KHỞI ĐỘNG SMOKE TEST CHUẨN HÓA CHO C4, C5, C6 (TRƯỚC KHI CHẠY FULL ĐỢT 2)")
print("=" * 90)

# 1. Khởi tạo Stores
store_path = r"c:\ncTLCN\data\benchmark_stage_c_store"
embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
episodic_store = EpisodicStoreManager(
    persist_directory=store_path,
    collection_name="locomo_stage_c_traces",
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

# 2. Khởi tạo Generator cục bộ (RTX 4060, gemma2:9b)
generator_client = OllamaGeneratorClient(
    model="gemma2:9b",
    default_num_ctx=2048
)

# 3. Khởi tạo Arbitrator Tầng 2 với Key riêng biệt (GEMINI_ARBITRATOR_API_KEY)
arbitrator_client = GeminiArbitratorClient()
print(f"[*] Cấu hình Arbitrator Tầng 2:")
print(f"    - Model: {arbitrator_client.model_name}")
print(f"    - Base URL: {arbitrator_client.base_url}")
print(f"    - Key: ...{arbitrator_client.api_key[-8:] if arbitrator_client.api_key else 'None'}")

# ==============================================================================
# PHẦN 1: SMOKE TEST C4 (5 CÂU)
# ==============================================================================
print("\n" + "=" * 90)
print("PHẦN 1: SMOKE TEST C4_SINGLE_THRESHOLD (5 CÂU, THETA = 0.48)")
print("=" * 90)

c4_cfg = DualMemoryAgentConfig(
    mode=AgentMode.C4_SINGLE_THRESHOLD,
    c4_theta=0.48,
    top_k_episodic=5,
    eval_mode=True
)

agent_c4 = DualMemoryAgent(
    episodic_store=episodic_store,
    semantic_store=semantic_store,
    generator_client=generator_client,
    arbitrator_client=arbitrator_client,
    config=c4_cfg
)

# 5 câu kiểm thử C4 có chủ đích:
# Câu 1 & 2: s1 cao (>0.48) -> kỳ vọng RETRIEVE
# Câu 3 & 4: s1 thấp (<0.48) -> kỳ vọng SKIP
# Câu 5: Ca ranh giới gần 0.48
c4_test_items = [
    {"uid": "conv-41_qa_0000_cat2", "sid": "conv-41", "q": "Who did Maria have dinner with on May 3, 2023?", "desc": "s1 cao (~0.53) -> RETRIEVE"},
    {"uid": "conv-41_qa_0001_cat2", "sid": "conv-41", "q": "When did Maria donate her car?", "desc": "s1 cao (~0.54) -> RETRIEVE"},
    {"uid": "conv-41_qa_0002_cat1", "sid": "conv-41", "q": "What martial arts has John done?", "desc": "s1 thấp (~0.38) -> SKIP"},
    {"uid": "conv-41_qa_0004_cat2", "sid": "conv-41", "q": "When did John join the online support group?", "desc": "s1 sát ngưỡng (~0.465 < 0.48) -> SKIP"},
    {"uid": "conv-42_qa_0051_cat1", "sid": "conv-42", "q": "When did Nate get Tilly for Joanna?", "desc": "s1 cao (>0.48) -> RETRIEVE"}
]

c4_smoke_results = []
for idx, item in enumerate(c4_test_items, 1):
    t0 = time.time()
    turn_res = agent_c4.step(user_query=item["q"], session_id=item["sid"], turn_id=idx, eval_mode=True)
    lat = (time.time() - t0) * 1000
    
    print(f"\n[C4 Câu #{idx}] {item['uid']} | {item['desc']}")
    print(f"  Query: {item['q']}")
    print(f"  Gating: s1={turn_res.s_1:.4f} (theta=0.48) -> {turn_res.gating_decision.value} | Episodes trích xuất: {turn_res.episodes_retrieved_count}")
    print(f"  Generator ({lat:.1f}ms): {turn_res.agent_response[:100]}...")
    print(f"  Prompt tokens: {turn_res.tokens_prompt_generator} | Completion tokens: {turn_res.tokens_completion_generator}")
    
    # Kiểm tra tính toàn vẹn
    has_eos = any(turn_res.agent_response.strip().endswith(p) for p in [".", "!", "?", '."'])
    print(f"  -> Kết thúc câu chuẩn xác (không bị cắt cụt): {'ĐẠT' if has_eos else 'CẢNH BÁO CẮT CỤT'}")
    
    c4_smoke_results.append({
        "uid": item["uid"],
        "s_1": turn_res.s_1,
        "decision": turn_res.gating_decision.value,
        "episodes": turn_res.episodes_retrieved_count,
        "tokens_in": turn_res.tokens_prompt_generator,
        "tokens_out": turn_res.tokens_completion_generator,
        "latency_ms": lat,
        "has_eos": has_eos,
        "response": turn_res.agent_response
    })

# ==============================================================================
# PHẦN 2: SMOKE TEST C5 & C6 (KIỂM TRA CẢ 3 VÙNG VÀ CALL ARBITRATOR THẬT)
# ==============================================================================
print("\n" + "=" * 90)
print("PHẦN 2: SMOKE TEST C5 & C6 (KIỂM TRA CẢ 3 VÙNG: TỰ TIN CAO, MƠ HỒ/MIRAGE, ĐIỂM THẤP)")
print("=" * 90)

# Mẫu 4 câu bao phủ hoàn hảo 4 trường hợp rủi ro
zone_test_items = [
    {
        "zone_name": "HIGH CONFIDENCE (s1 >= 0.48 và ds >= 0.02)",
        "uid": "conv-41_qa_0000_cat2",
        "sid": "conv-41",
        "q": "Who did Maria have dinner with on May 3, 2023?",
        "expected_zone": "HIGH_CONFIDENCE",
        "expected_tier": 1
    },
    {
        "zone_name": "AMBIGUOUS ZONE (0.44 < s1 < 0.48 -> Cần Tầng 2 LLM Arbitrator)",
        "uid": "conv-41_qa_0004_cat2",
        "sid": "conv-41",
        "q": "When did John join the online support group?",
        "expected_zone": "AMBIGUOUS_FALLBACK",
        "expected_tier": 2
    },
    {
        "zone_name": "MIRAGE DOWNGRADE (s1 >= 0.48 nhưng ds < 0.02 -> Cần Tầng 2 LLM Arbitrator)",
        "uid": "conv-41_qa_0009_cat1",
        "sid": "conv-41",
        "q": "Who gave Maria's family money when she was younger and her family was going through tough times?",
        "expected_zone": "MIRAGE_DOWNGRADE",
        "expected_tier": 2
    },
    {
        "zone_name": "LOW CONFIDENCE (s1 <= 0.44 -> V1 Strict SKIP / V2 kiểm tra Macro)",
        "uid": "conv-41_qa_0002_cat1",
        "sid": "conv-41",
        "q": "What martial arts has John done?",
        "expected_zone": "LOW_CONFIDENCE",
        "expected_tier": 1
    }
]

# Thử nghiệm C5
print("\n--- [KIỂM TRA C5_PROPOSED_V1_STRICT] ---")
c5_cfg = DualMemoryAgentConfig(
    mode=AgentMode.C5_PROPOSED_V1_STRICT,
    tau_low=0.44,
    tau_high=0.48,
    delta_margin=0.02,
    top_k_episodic=5,
    eval_mode=True
)
agent_c5 = DualMemoryAgent(
    episodic_store=episodic_store,
    semantic_store=semantic_store,
    generator_client=generator_client,
    arbitrator_client=arbitrator_client,
    config=c5_cfg
)

c5_results = []
for idx, z_item in enumerate(zone_test_items, 1):
    t0 = time.time()
    turn_res = agent_c5.step(user_query=z_item["q"], session_id=z_item["sid"], turn_id=idx, eval_mode=True)
    lat = (time.time() - t0) * 1000
    print(f"\n[C5 - Mẫu #{idx}] {z_item['zone_name']}")
    print(f"  Query: {z_item['q']}")
    print(f"  Vùng: {turn_res.gating_zone.value} (Kỳ vọng: {z_item['expected_zone']})")
    print(f"  Tầng sử dụng: Tầng {turn_res.tier_used} (Kỳ vọng: Tầng {z_item['expected_tier']})")
    print(f"  Quyết định: {turn_res.gating_decision.value} | Tokens T2 Gating: {turn_res.tokens_gating_in} in / {turn_res.tokens_gating_out} out | Độ trễ Gating: {turn_res.latency_gating_ms:.1f}ms")
    print(f"  Response: {turn_res.agent_response[:100]}...")
    c5_results.append(turn_res)

# Thử nghiệm C6
print("\n--- [KIỂM TRA C6_PROPOSED_V2_MACRO] ---")
c6_cfg = DualMemoryAgentConfig(
    mode=AgentMode.C6_PROPOSED_V2_MACRO,
    tau_low=0.44,
    tau_high=0.48,
    delta_margin=0.02,
    top_k_episodic=5,
    eval_mode=True
)
agent_c6 = DualMemoryAgent(
    episodic_store=episodic_store,
    semantic_store=semantic_store,
    generator_client=generator_client,
    arbitrator_client=arbitrator_client,
    config=c6_cfg
)

c6_results = []
for idx, z_item in enumerate(zone_test_items, 1):
    t0 = time.time()
    turn_res = agent_c6.step(user_query=z_item["q"], session_id=z_item["sid"], turn_id=idx, eval_mode=True)
    lat = (time.time() - t0) * 1000
    print(f"\n[C6 - Mẫu #{idx}] {z_item['zone_name']}")
    print(f"  Query: {z_item['q']}")
    print(f"  Vùng: {turn_res.gating_zone.value} | Kho đích: {turn_res.target_store.value}")
    print(f"  Tầng sử dụng: Tầng {turn_res.tier_used} | Quyết định: {turn_res.gating_decision.value}")
    print(f"  Response: {turn_res.agent_response[:100]}...")
    c6_results.append(turn_res)

# Lưu kết quả smoke test
smoke_report = {
    "c4_smoke": c4_smoke_results,
    "c5_sample_count": len(c5_results),
    "c6_sample_count": len(c6_results)
}
with open(r"c:\ncTLCN\scratch\smoke_test_c4_c5_c6_report.json", "w", encoding="utf-8") as f_out:
    json.dump(smoke_report, f_out, indent=2, ensure_ascii=False)

print("\n" + "=" * 90)
print("HOÀN TẤT SMOKE TEST TOÀN DIỆN CHO C4, C5, C6! SẴN SÀNG BÁO CÁO.")
print("=" * 90)
