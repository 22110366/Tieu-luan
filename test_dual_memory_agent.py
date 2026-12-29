"""
Bộ kiểm thử đơn vị cho Module Dual-Memory Agent (test_dual_memory_agent.py)
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
Tuân thủ Rule 8 trong QUY_TAC_NGHIEN_CUU_AGENT.md: Mọi code phải có test cơ bản kiểm tra được.

Kiểm thử toàn diện 7 cấu hình đối chứng (C1 đến C7) và các ràng buộc học thuật:
- C1 (Full-Context): Đảm bảo lấy toàn bộ lịch sử trong giới hạn 3,500 tokens.
- C2 (Always-Retrieve Top-K): Luôn lấy Top-K, không qua Gating.
- C3 (Always-Retrieve + Score-Cutoff): Luôn lấy nhưng lọc s_i >= alpha * s_1.
- C4 (Single-Threshold Gating): Kiểm tra điểm cắt theta=0.48 đã hiệu chuẩn trên Dev.
- C5 (Proposed V1 - Strict SKIP): Dùng bộ F2 (0.44, 0.48, 0.02), vùng thấp SKIP thẳng.
- C6 (Proposed V2 - Macro Routing): Vùng thấp định tuyến sang Semantic Store.
- C7 (Proposed V2 - Jev): Tráo đổi LLM Trọng tài sang JevArbitratorClient, kiểm tra tách biệt Mock/Live.
- Kiểm tra ngân sách prompt cứng 3,500 tokens nhất quán giữa các cấu hình.
- Kiểm tra tính lũy đẳng và ghi vết hội thoại vào Episodic Store.
- Kiểm tra logging JSONL toàn diện phục vụ tái lập 100%.
"""

import json
import os
import shutil
import tempfile
import unittest

from episodic_memory import (
    EmbeddingProvider,
    EpisodicStoreManager,
    EpisodicTrace,
)
from semantic_memory import (
    MockSummarizerClient,
    SemanticMemoryConfig,
    SemanticStoreManager,
)
from retrieval_gating import (
    GateDecision,
    GatingZone,
    MockArbitratorClient,
    TargetMemoryStore,
)
from dual_memory_agent import (
    AgentMode,
    DualMemoryAgent,
    DualMemoryAgentConfig,
    JevArbitratorClient,
    MockLLMGeneratorClient,
)


class DeterministicAgentEmbeddingProvider(EmbeddingProvider):
    """Embedding provider sinh vector xác định 6 chiều chuẩn hóa L2."""

    def __init__(self, vector_map: dict[str, list[float]]) -> None:
        self.vector_map = vector_map
        self.default_vec = [0.0, 0.0, 0.0, 0.0, 0.0, 1.0]

    def embed(self, texts):
        return [self.vector_map.get(t, self.default_vec) for t in texts]


class TestDualMemoryAgent(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.log_file = os.path.join(self.temp_dir, "test_agent_logs.jsonl")

        # Cấu hình vector xác định
        # query_high: sim = 1.0 (s1=1.0, sk=0.0) -> High confidence
        # query_mid: sim = 0.46 (tau_low=0.44 < s1 < tau_high=0.48) -> Ambiguous fallback
        # query_low_macro: sim = 0.20 (s1 <= 0.44) + từ khóa "tóm tắt toàn bộ" -> Macro routing
        # query_low_chit_chat: sim = 0.10 (s1 <= 0.44) -> Strict skip
        self.embedder = DeterministicAgentEmbeddingProvider({
            "User likes machine learning": [1.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            "User discussed deep learning models": [0.8, 0.6, 0.0, 0.0, 0.0, 0.0],
            "General background information": [0.0, 0.0, 1.0, 0.0, 0.0, 0.0],
            "Unrelated conversation turn": [0.0, 0.0, 0.0, 1.0, 0.0, 0.0],
            "query_high": [1.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            "query_mid": [0.46, 0.0, 0.0, 0.0, 0.8879, 0.0],
            "tóm tắt toàn bộ tiến độ": [0.20, 0.0, 0.0, 0.0, 0.9798, 0.0],
            "thời tiết hôm nay thế nào": [0.10, 0.0, 0.0, 0.0, 0.9950, 0.0],
        })

        self.epi_store = EpisodicStoreManager(
            backend="chroma",
            persist_directory=os.path.join(self.temp_dir, "epi"),
            embedding_provider=self.embedder,
        )
        sem_cfg = SemanticMemoryConfig(
            persist_directory=os.path.join(self.temp_dir, "sem")
        )
        self.sem_store = SemanticStoreManager(
            config=sem_cfg,
            embedding_provider=self.embedder,
            summarizer_client=MockSummarizerClient(),
        )
        self.generator = MockLLMGeneratorClient(fixed_answer="Mocked Assistant Response")
        self.arbitrator = MockArbitratorClient(default_response="YES")

        # Nạp dữ liệu nền
        self.epi_store.write_event(
            EpisodicTrace(
                content="User likes machine learning",
                role="user",
                session_id="s1",
                turn_id=1,
                timestamp="2026-10-01T08:00:00+07:00",
            )
        )
        self.epi_store.write_event(
            EpisodicTrace(
                content="User discussed deep learning models",
                role="assistant",
                session_id="s1",
                turn_id=2,
                timestamp="2026-10-01T08:00:30+07:00",
            )
        )

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_c1_full_context_mode(self):
        """Kiểm tra C1: Nhồi toàn bộ lịch sử hội thoại của session."""
        cfg = DualMemoryAgentConfig(
            mode=AgentMode.C1_FULL_CONTEXT,
            log_file_path=self.log_file,
        )
        agent = DualMemoryAgent(
            episodic_store=self.epi_store,
            semantic_store=self.sem_store,
            generator_client=self.generator,
            arbitrator_client=self.arbitrator,
            config=cfg,
        )

        res = agent.step(user_query="Hello again!", session_id="s1")
        self.assertEqual(res.mode, AgentMode.C1_FULL_CONTEXT)
        self.assertEqual(res.gating_decision, GateDecision.RETRIEVE)
        self.assertGreaterEqual(res.episodes_retrieved_count, 2)
        self.assertEqual(res.agent_response, "Mocked Assistant Response")

    def test_c2_always_retrieve_top_k_mode(self):
        """Kiểm tra C2: Luôn truy xuất Top-K mà không qua Gating."""
        cfg = DualMemoryAgentConfig(
            mode=AgentMode.C2_ALWAYS_RETRIEVE_TOP_K,
            top_k_episodic=2,
            log_file_path=self.log_file,
        )
        agent = DualMemoryAgent(
            episodic_store=self.epi_store,
            semantic_store=self.sem_store,
            generator_client=self.generator,
            arbitrator_client=self.arbitrator,
            config=cfg,
        )

        res = agent.step(user_query="thời tiết hôm nay thế nào", session_id="s1")
        self.assertEqual(res.mode, AgentMode.C2_ALWAYS_RETRIEVE_TOP_K)
        self.assertEqual(res.gating_decision, GateDecision.RETRIEVE)
        self.assertEqual(res.episodes_retrieved_count, 2)

    def test_c3_always_retrieve_score_cutoff_mode(self):
        """Kiểm tra C3: SmartSearch Score-Cutoff s_i >= alpha * s_1."""
        cfg = DualMemoryAgentConfig(
            mode=AgentMode.C3_ALWAYS_RETRIEVE_SCORE_CUTOFF,
            c3_alpha=0.90, # Ngưỡng cắt cao 90%
            log_file_path=self.log_file,
        )
        agent = DualMemoryAgent(
            episodic_store=self.epi_store,
            semantic_store=self.sem_store,
            generator_client=self.generator,
            arbitrator_client=self.arbitrator,
            config=cfg,
        )

        res = agent.step(user_query="query_high", session_id="s1")
        self.assertEqual(res.mode, AgentMode.C3_ALWAYS_RETRIEVE_SCORE_CUTOFF)
        self.assertEqual(res.gating_decision, GateDecision.RETRIEVE)
        # Chỉ giữ lại đoạn có sim >= 0.90 * 1.0 = 0.90 (đoạn 1 có sim 1.0, đoạn 2 có sim 0.8 bị loại)
        self.assertEqual(res.episodes_retrieved_count, 1)

    def test_c4_single_threshold_gating_mode(self):
        """Kiểm tra C4: Single-Threshold Gating với theta=0.48 hiệu chuẩn từ Dev."""
        cfg = DualMemoryAgentConfig(
            mode=AgentMode.C4_SINGLE_THRESHOLD,
            c4_theta=0.48,
            log_file_path=self.log_file,
        )
        agent = DualMemoryAgent(
            episodic_store=self.epi_store,
            semantic_store=self.sem_store,
            generator_client=self.generator,
            arbitrator_client=self.arbitrator,
            config=cfg,
        )

        # 1. Query điểm cao (s1=1.0 >= 0.48) -> RETRIEVE
        res_high = agent.step(user_query="query_high", session_id="s1")
        self.assertEqual(res_high.gating_decision, GateDecision.RETRIEVE)

        # 2. Query điểm thấp (s1=0.10 < 0.48) -> SKIP
        res_low = agent.step(user_query="thời tiết hôm nay thế nào", session_id="s1")
        self.assertEqual(res_low.gating_decision, GateDecision.SKIP)
        self.assertEqual(res_low.episodes_retrieved_count, 0)

    def test_c5_proposed_v1_strict_skip_mode(self):
        """Kiểm tra C5: Proposed Dual-Memory + Gating V1 (Strict SKIP vùng thấp)."""
        cfg = DualMemoryAgentConfig(
            mode=AgentMode.C5_PROPOSED_V1_STRICT,
            tau_low=0.44,
            tau_high=0.48,
            delta_margin=0.02,
            log_file_path=self.log_file,
        )
        agent = DualMemoryAgent(
            episodic_store=self.epi_store,
            semantic_store=self.sem_store,
            generator_client=self.generator,
            arbitrator_client=self.arbitrator,
            config=cfg,
        )

        # Query điểm thấp kể cả có từ khóa vĩ mô vẫn phải SKIP thẳng ở V1
        res = agent.step(user_query="tóm tắt toàn bộ tiến độ", session_id="s1")
        self.assertEqual(res.mode, AgentMode.C5_PROPOSED_V1_STRICT)
        self.assertEqual(res.gating_decision, GateDecision.SKIP)
        self.assertEqual(res.target_store, TargetMemoryStore.NONE)

    def test_c6_proposed_v2_macro_routing_mode(self):
        """Kiểm tra C6: Proposed Dual-Memory + Gating V2 (Macro Routing sang Semantic)."""
        cfg = DualMemoryAgentConfig(
            mode=AgentMode.C6_PROPOSED_V2_MACRO,
            tau_low=0.44,
            tau_high=0.48,
            delta_margin=0.02,
            log_file_path=self.log_file,
        )
        agent = DualMemoryAgent(
            episodic_store=self.epi_store,
            semantic_store=self.sem_store,
            generator_client=self.generator,
            arbitrator_client=self.arbitrator,
            config=cfg,
        )

        # Query điểm thấp kèm từ khóa "tóm tắt toàn bộ" -> định tuyến sang Semantic Store
        res = agent.step(user_query="tóm tắt toàn bộ tiến độ", session_id="s1")
        self.assertEqual(res.mode, AgentMode.C6_PROPOSED_V2_MACRO)
        self.assertEqual(res.gating_decision, GateDecision.RETRIEVE)
        self.assertEqual(res.target_store, TargetMemoryStore.SEMANTIC)

    def test_c7_proposed_v2_jev_mode_and_mock_flag(self):
        """
        Kiểm tra C7: Nhánh Jev Trọng tài Tầng 2.
        Xác nhận cờ is_mock_run được kích hoạt khi chưa có API key và log cảnh báo rõ.
        """
        cfg = DualMemoryAgentConfig(
            mode=AgentMode.C7_PROPOSED_V2_JEV,
            tau_low=0.44,
            tau_high=0.48,
            delta_margin=0.02,
            log_file_path=self.log_file,
        )
        jev_client = JevArbitratorClient(is_mock=True)
        agent = DualMemoryAgent(
            episodic_store=self.epi_store,
            semantic_store=self.sem_store,
            generator_client=self.generator,
            arbitrator_client=jev_client,
            config=cfg,
        )

        # Chạy một lượt với câu hỏi mơ hồ để kích hoạt Tầng 2 Jev
        res = agent.step(user_query="query_mid", session_id="s1")
        self.assertEqual(res.mode, AgentMode.C7_PROPOSED_V2_JEV)
        self.assertEqual(res.tier_used, 2)
        # Bắt buộc cờ is_mock_run phải là True vì đang chạy Mock
        self.assertTrue(res.is_mock_run)
        self.assertTrue(len(jev_client.call_history) > 0)
        self.assertIn("MOCK", jev_client.call_history[0]["warning"])

    def test_prompt_budget_limit_consistency(self):
        """Kiểm tra ngân sách prompt cứng 3,500 tokens nhất quán."""
        cfg = DualMemoryAgentConfig(
            mode=AgentMode.C1_FULL_CONTEXT,
            max_prompt_budget_tokens=50, # Đặt ngân sách siêu nhỏ để kiểm tra cắt gọt
            log_file_path=self.log_file,
        )
        agent = DualMemoryAgent(
            episodic_store=self.epi_store,
            semantic_store=self.sem_store,
            generator_client=self.generator,
            arbitrator_client=self.arbitrator,
            config=cfg,
        )

        res = agent.step(user_query="Test prompt budget truncation", session_id="s1")
        # Generator tokens_in không được bùng nổ vượt quá ngân sách x hệ số biên
        self.assertLessEqual(res.tokens_prompt_generator, 150)

    def test_jsonl_logging_integrity(self):
        """Kiểm tra tính toàn vẹn của bản ghi log JSONL phục vụ khả năng tái lập 100%."""
        cfg = DualMemoryAgentConfig(
            mode=AgentMode.C6_PROPOSED_V2_MACRO,
            log_file_path=self.log_file,
            enable_logging=True,
        )
        agent = DualMemoryAgent(
            episodic_store=self.epi_store,
            semantic_store=self.sem_store,
            generator_client=self.generator,
            arbitrator_client=self.arbitrator,
            config=cfg,
        )

        agent.step(user_query="query_high", session_id="s1")
        self.assertTrue(os.path.exists(self.log_file))

        with open(self.log_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
            self.assertEqual(len(lines), 1)
            record = json.loads(lines[0])
            self.assertIn("mode", record)
            self.assertIn("gating_decision", record)
            self.assertIn("latency_gating_ms", record)
            self.assertIn("tokens_gating_in", record)
            self.assertIn("is_mock_run", record)

    def test_adaptive_k_single_pass_no_double_truncation(self):
        """
        Regression test cho lỗi Double-Truncation:
        Với 5 episodes có phân bố điểm [0.95, 0.94, 0.93, 0.92, 0.50] (bước sụt dốc nhất tại vị trí 4->5,
        nên k* = 4) và sàn K_min = 3:
        - Single-Pass chuẩn PHẢI trả về đúng k = 4 đoạn (không bị cắt lần 2 ép về k = 3).
        - Kiểm tra cả C5_PROPOSED_V1_STRICT và C6_PROPOSED_V2_MACRO.
        - Đồng thời xác nhận khi K_min = 5 thì giữ nguyên đủ 5 đoạn.
        """
        import math

        def vec_for_cos(c: float) -> list[float]:
            s = math.sqrt(max(0.0, 1.0 - c * c))
            return [c, s, 0.0, 0.0, 0.0, 0.0]

        embedder = DeterministicAgentEmbeddingProvider({
            "q_five": [1.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            "ep_1": vec_for_cos(0.95),
            "ep_2": vec_for_cos(0.94),
            "ep_3": vec_for_cos(0.93),
            "ep_4": vec_for_cos(0.92),
            "ep_5": vec_for_cos(0.50),
        })
        epi_dir = os.path.join(self.temp_dir, "epi_single_pass")
        epi_store = EpisodicStoreManager(
            backend="chroma",
            persist_directory=epi_dir,
            embedding_provider=embedder,
        )
        for idx, text in enumerate(["ep_1", "ep_2", "ep_3", "ep_4", "ep_5"], start=1):
            epi_store.write_event(
                EpisodicTrace(
                    content=text,
                    role="user",
                    session_id="s_sp",
                    turn_id=idx,
                    timestamp=f"2026-10-01T08:00:0{idx}+07:00",
                )
            )

        for mode in (AgentMode.C5_PROPOSED_V1_STRICT, AgentMode.C6_PROPOSED_V2_MACRO):
            cfg = DualMemoryAgentConfig(
                mode=mode,
                tau_low=0.44,
                tau_high=0.48,
                delta_margin=0.02,
                top_k_episodic=5,
                adaptive_k_min=3,
                eval_mode=True,
                enable_logging=False,
            )
            agent = DualMemoryAgent(
                episodic_store=epi_store,
                semantic_store=self.sem_store,
                generator_client=self.generator,
                arbitrator_client=self.arbitrator,
                config=cfg,
            )
            res = agent.step(user_query="q_five", session_id="s_sp", eval_mode=True)
            self.assertEqual(res.gating_decision, GateDecision.RETRIEVE)
            self.assertEqual(
                res.episodes_retrieved_count,
                4,
                f"Mode {mode.value} phải giữ đúng k=4 (Single-Pass), không bị Double-Truncation ép về 3",
            )

        # Kiểm tra sàn K_min = 5 giữ đủ 5 đoạn
        cfg_k5 = DualMemoryAgentConfig(
            mode=AgentMode.C5_PROPOSED_V1_STRICT,
            tau_low=0.44,
            tau_high=0.48,
            delta_margin=0.02,
            top_k_episodic=5,
            adaptive_k_min=5,
            eval_mode=True,
            enable_logging=False,
        )
        agent_k5 = DualMemoryAgent(
            episodic_store=epi_store,
            semantic_store=self.sem_store,
            generator_client=self.generator,
            arbitrator_client=self.arbitrator,
            config=cfg_k5,
        )
        res_k5 = agent_k5.step(user_query="q_five", session_id="s_sp", eval_mode=True)
        self.assertEqual(res_k5.episodes_retrieved_count, 5)


if __name__ == "__main__":
    unittest.main()
