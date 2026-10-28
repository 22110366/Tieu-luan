import os
import sys

if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.abspath('.'))

import json
from episodic_memory import SentenceTransformerEmbeddingProvider, EpisodicStoreManager
from semantic_memory import SemanticStoreManager, SemanticMemoryConfig
from dual_memory_agent import DualMemoryAgent, DualMemoryAgentConfig, AgentMode, LiveGeminiGeneratorClient

# Load API keys from .env
api_keys = []
if os.path.exists(".env"):
    with open(".env", "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("GEMINI_API_KEY"):
                val = line.strip().split("=", 1)[1].strip('"').strip("'")
                if val:
                    api_keys.append(val)

TARGET_MODEL = "gemini-3.5-flash-lite"
embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
episodic_store = EpisodicStoreManager(
    persist_directory="data/benchmark_test_store",
    collection_name="locomo_test_traces",
    backend="chroma",
    embedding_provider=embedder,
)
semantic_cfg = SemanticMemoryConfig(
    persist_directory="data/benchmark_semantic_store",
    decay_rate=0.05,
    prune_threshold=0.15,
    summary_model=TARGET_MODEL
)
semantic_store = SemanticStoreManager(config=semantic_cfg, embedding_provider=embedder)
generator_client = LiveGeminiGeneratorClient(api_keys=api_keys, model=TARGET_MODEL)

# 8 câu hỏi bất kỳ từ Draw 42 trải rộng 5 Category và 4 Hội thoại
test_indices = [5, 18, 33, 52, 77, 95, 120, 155]
with open('data/benchmark_test_draws_metadata.json', 'r', encoding='utf-8') as f:
    draw_data = json.load(f)
questions_pool = draw_data['draws']['draw_seed_42']['questions']
sample_queries = [questions_pool[i] for i in test_indices]

print("=" * 80)
print("KIỂM CHỨNG MỞ RỘNG TIÊU CHÍ ÉP TIẾNG ANH (8 CÂU HỎI BẤT KỲ TRÊN C2 VÀ C3)")
print("=" * 80)

vn_chars_list = "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđĐ"

for mode in [AgentMode.C2_ALWAYS_RETRIEVE_TOP_K, AgentMode.C3_ALWAYS_RETRIEVE_SCORE_CUTOFF]:
    agent_cfg = DualMemoryAgentConfig(mode=mode, eval_mode=True)
    agent = DualMemoryAgent(
        episodic_store=episodic_store,
        semantic_store=semantic_store,
        generator_client=generator_client,
        config=agent_cfg
    )
    print(f"\n>>> ĐANG KIỂM TRA CẤU HÌNH: {mode.value} (8 câu) <<<")
    cfg_pass = 0
    for idx, q_item in enumerate(sample_queries, 1):
        q_id = q_item['uid']
        sess_id = q_item['sample_id']
        q_text = q_item['question']
        cat = q_item['cat_num']
        
        turn = agent.step(user_query=q_text, session_id=sess_id, eval_mode=True)
        pred = turn.agent_response
        has_vn = any(c in vn_chars_list for c in pred)
        
        status = "FAIL (LẪN TIẾNG VIỆT)" if has_vn else "PASS (100% TIẾNG ANH)"
        if not has_vn:
            cfg_pass += 1
            
        print(f"  [{idx}/8] {q_id} (Cat {cat}): {status}")
        print(f"       Q: {q_text}")
        print(f"       Ans: {pred[:120].strip()}...")
    
    print(f"\n=> KẾT QUẢ {mode.value}: {cfg_pass}/8 câu PASS (100% tiếng Anh thuần túy).")

print("=" * 80)
