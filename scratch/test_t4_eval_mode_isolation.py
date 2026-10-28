import os
import sys
import json
import time

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import SentenceTransformerEmbeddingProvider, EpisodicStoreManager, EpisodicTrace
from semantic_memory import SemanticStoreManager, SemanticMemoryConfig
from dual_memory_agent import DualMemoryAgent, DualMemoryAgentConfig, AgentMode, MockLLMGeneratorClient

def run_t4_isolation_test():
    print("=" * 80)
    print("BÀI TEST XÁC NHẬN T4: CƠ CHẾ CÁCH LY TUYỆT ĐỐI CỦA EVAL_MODE")
    print("=" * 80)

    store_path = r"c:\ncTLCN\data\benchmark_test_store"
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    episodic_store = EpisodicStoreManager(
        persist_directory=store_path,
        collection_name="locomo_test_traces",
        backend="chroma",
        embedding_provider=embedder,
    )

    # 1. Đo lường trạng thái ban đầu của store
    initial_count = episodic_store.count()
    print(f"1. Số lượng trace ban đầu trong store: {initial_count}")
    assert initial_count == 2447, f"LỖI: Store không đạt chuẩn 2,447 traces ban đầu (hiện tại: {initial_count})!"

    # 2. Khởi tạo Semantic Store và Agent với eval_mode=True
    sem_cfg = SemanticMemoryConfig(persist_directory=r"c:\ncTLCN\data\test_semantic_store")
    semantic_store = SemanticStoreManager(config=sem_cfg, embedding_provider=embedder)
    mock_gen = MockLLMGeneratorClient(fixed_answer="Mock answer for isolation test")

    agent_cfg = DualMemoryAgentConfig(
        mode=AgentMode.C6_PROPOSED_V2_MACRO,
        eval_mode=True, # BẬT CHẾ ĐỘ ĐÁNH GIÁ TĨNH
        enable_logging=False
    )
    agent = DualMemoryAgent(
        episodic_store=episodic_store,
        semantic_store=semantic_store,
        generator_client=mock_gen,
        config=agent_cfg
    )

    test_query = "What hobby did Evan start practicing a few years ago that he enjoys?"
    test_session = "conv-49"

    print(f"\n2. Thực hiện 5 lượt agent.step() liên tiếp với eval_mode=True:")
    print(f"   Câu hỏi test: '{test_query}'")

    for i in range(1, 6):
        res = agent.step(
            user_query=test_query,
            session_id=test_session,
            turn_id=i,
            eval_mode=True
        )
        current_cnt = episodic_store.count()
        print(f"   - Lượt {i}/5: Gating={res.gating_decision.value}, Decision Store={res.target_store.value} | Store count = {current_cnt}")

    # 3. Đo lường trạng thái sau 5 lượt test
    final_count = episodic_store.count()
    print(f"\n3. Kiểm tra số lượng trace sau 5 lượt step():")
    print(f"   - Ban đầu: {initial_count} traces")
    print(f"   - Hiện tại: {final_count} traces")
    print(f"   - Độ chênh lệch (Delta): {final_count - initial_count} traces")

    # Kiểm tra điều kiện tiên quyết: Delta phải bằng 0 tuyệt đối
    assert final_count == initial_count, f"LỖI T4: Store bị tăng thêm {final_count - initial_count} traces!"

    # 4. Kiểm tra sâu trong Chroma: Tìm kiếm xem có trace nào chứa chính xác câu hỏi test không
    print("\n4. Kiểm tra tính toàn vẹn nội dung bên trong Chroma:")
    retrieved = episodic_store.retrieve_episodic(test_query, top_k=5)
    print("   Top-5 đoạn trích được kéo về cho câu hỏi:")
    has_question_in_memory = False
    for idx, ep in enumerate(retrieved, 1):
        content_clean = ep.content.strip()
        is_exact_match = (content_clean == test_query or ep.content.startswith(f"USER: {test_query}"))
        if is_exact_match:
            has_question_in_memory = True
        print(f"     [{idx}] Sim={ep.similarity:.4f} | Role={ep.role} | Content={content_clean[:80]}...")

    assert not has_question_in_memory, "LỖI T4: Phát hiện câu hỏi bị rò rỉ vào trong memory!"
    print("   -> XÁC NHẬN: Không có bất kỳ trace nào là câu hỏi kiểm thử trong Top-5!")

    # 5. Kiểm tra recent_turns của Agent
    print(f"\n5. Kiểm tra recent_turns của Agent: {len(agent.recent_turns)} turns (phải là 0)")
    assert len(agent.recent_turns) == 0, f"LỖI T4: recent_turns không rỗng ({len(agent.recent_turns)})!"

    print("\n" + "=" * 80)
    print(">>> KẾT QUẢ: TẤT CẢ CÁC ĐIỀU KIỆN T4 ĐỀU PASS 100%!")
    print(f">>> SỐ LƯỢNG TRACE TRƯỚC VÀ SAU 5 LƯỢT TEST: {initial_count} -> {final_count} (Delta = 0)")
    print("=" * 80)

if __name__ == "__main__":
    run_t4_isolation_test()
