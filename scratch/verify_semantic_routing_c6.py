import os
import sys
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import EpisodicStoreManager, SentenceTransformerEmbeddingProvider
from semantic_memory import SemanticMemoryConfig, SemanticStoreManager
from dual_memory_agent import DualMemoryAgent, DualMemoryAgentConfig, AgentMode, OllamaGeneratorClient, GateDecision, TargetMemoryStore

print("=" * 80)
print("XÁC MINH NHÁNH SEMANTIC ROUTING CỦA C6 TRÊN DUALMEMORYAGENT")
print("=" * 80)

embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
locomo_store = EpisodicStoreManager(
    persist_directory=r"c:\ncTLCN\data\benchmark_stage_c_store",
    collection_name="locomo_stage_c_traces",
    backend="chroma",
    embedding_provider=embedder,
)
semantic_cfg = SemanticMemoryConfig(
    persist_directory=r"c:\ncTLCN\data\benchmark_semantic_store",
    decay_rate=0.05,
    prune_threshold=0.15,
)
semantic_store = SemanticStoreManager(config=semantic_cfg, embedding_provider=embedder)
generator_client = OllamaGeneratorClient(model="gemma2:9b", default_num_ctx=2048)

cfg = DualMemoryAgentConfig(
    mode=AgentMode.C6_PROPOSED_V2_MACRO,
    tau_low=0.44,
    tau_high=0.48,
    delta_margin=0.02,
    eval_mode=True
)
agent = DualMemoryAgent(
    episodic_store=locomo_store,
    semantic_store=semantic_store,
    generator_client=generator_client,
    config=cfg
)

# 4 câu hỏi có s1 <= tau_low (0.44) VÀ chứa từ khóa thuộc macro_intent_patterns
test_queries = [
    "Hãy tóm tắt những gì chúng ta đã thảo luận trong tuần qua",
    "Cho tôi một bản tóm tắt tổng quan về tất cả các phiên thảo luận",
    "Please summarize the overall high-level trends across everything.",
    "What is a general recap of all previous months?"
]

all_passed = True
for q in test_queries:
    res = agent.step(user_query=q, session_id="conv-41", eval_mode=True)
    is_low = (res.s_1 <= 0.44)
    is_semantic = (res.target_store == TargetMemoryStore.SEMANTIC)
    is_retrieve = (res.gating_decision == GateDecision.RETRIEVE)
    is_t1 = (res.tier_used == 1)
    
    print(f"Query: '{q}'")
    print(f"  -> s1: {res.s_1:.4f} (<= 0.44: {is_low})")
    print(f"  -> Gating Decision: {res.gating_decision.value} (Expected: RETRIEVE)")
    print(f"  -> Target Store   : {res.target_store.value} (Expected: SEMANTIC)")
    print(f"  -> Tier Used      : {res.tier_used} (Expected: 1)")
    print(f"  -> Semantic Gists : {res.semantic_gists_count}")
    print(f"  -> Response Trunc : {repr(res.agent_response[:60])}")
    
    if is_low and is_semantic and is_retrieve and is_t1:
        print("  -> ĐÁNH GIÁ: THÀNH CÔNG (PASS: Đã định tuyến chính xác sang SEMANTIC STORE!)\n")
    else:
        print(f"  -> ĐÁNH GIÁ: THẤT BẠI (FAIL: is_low={is_low}, is_semantic={is_semantic})\n")
        all_passed = False

print("=" * 80)
if all_passed:
    print("XÁC MINH HOÀN TẤT THÀNH CÔNG 100%:")
    print("Nhánh Semantic Memory Routing trong C6 hoạt động chính xác tuyệt đối, KHÔNG PHẢI DEAD CODE!")
else:
    print("XÁC MINH CÓ LỖI: Vui lòng kiểm tra lại cấu hình!")
print("=" * 80)
