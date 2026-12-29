"""
Bộ kiểm thử đơn vị độc lập cho Module Retrieval Gating (test_retrieval_gating.py)
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
Tuân thủ Rule 8 trong QUY_TAC_NGHIEN_CUU_AGENT.md: Mọi code phải có test cơ bản kiểm tra được.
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
    RetrievedEpisode,
)
from retrieval_gating import (
    GateDecision,
    GatingZone,
    LowZoneVariant,
    MockArbitratorClient,
    RetrievalGatingConfig,
    RetrievalGatingEngine,
    TargetMemoryStore,
    build_ta_are_prompt,
    truncate_adaptive_k,
)


class DeterministicMockEmbeddingProvider(EmbeddingProvider):
    """
    Mock Embedding Provider sinh vector xác định để kiểm thử logic
    mà không cần tải model sentence-transformers nặng.
    """

    def __init__(self, vector_map: dict[str, list[float]]) -> None:
        self.vector_map = vector_map
        self.default_vector = [0.0, 0.0, 0.0, 0.0, 0.0, 1.0]

    def embed(self, texts):
        return [self.vector_map.get(t, self.default_vector) for t in texts]


class TestRetrievalGatingEngine(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.log_file = os.path.join(self.temp_dir, "test_gating_logs.jsonl")

        # Cấu hình vector xác định (6 chiều, đã chuẩn hóa L2 trên các trục trực giao)
        # Doc 1: [1.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        # Doc 2: [0.8, 0.6, 0.0, 0.0, 0.0, 0.0]
        # Doc 3: [0.0, 0.0, 1.0, 0.0, 0.0, 0.0]
        # Doc 4: [0.0, 0.0, 0.0, 1.0, 0.0, 0.0]
        self.provider = DeterministicMockEmbeddingProvider({
            "User likes machine learning": [1.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            "User discussed deep learning models": [0.8, 0.6, 0.0, 0.0, 0.0, 0.0],
            "User discussed random topics": [0.0, 0.0, 1.0, 0.0, 0.0, 0.0],
            "Something completely unrelated": [0.0, 0.0, 0.0, 1.0, 0.0, 0.0],
            "query_high": [1.0, 0.0, 0.0, 0.0, 0.0, 0.0],        # max_sim = 1.0, min_sim = 0.0
            "query_ambiguous": [0.6, 0.0, 0.0, 0.0, 0.8, 0.0],   # max_sim = 0.60
            "query_low": [0.0, 0.0, 0.0, 0.0, 0.0, 1.0],         # max_sim = 0.00
        })

        self.store = EpisodicStoreManager(
            backend="chroma",
            persist_directory=self.temp_dir,
            embedding_provider=self.provider,
        )

        # Nạp dữ liệu mẫu
        self.store.write_event(
            EpisodicTrace(
                content="User likes machine learning",
                role="user",
                session_id="s1",
                turn_id=1,
            )
        )
        self.store.write_event(
            EpisodicTrace(
                content="User discussed deep learning models",
                role="user",
                session_id="s1",
                turn_id=2,
            )
        )
        self.store.write_event(
            EpisodicTrace(
                content="User discussed random topics",
                role="user",
                session_id="s1",
                turn_id=3,
            )
        )
        self.store.write_event(
            EpisodicTrace(
                content="Something completely unrelated",
                role="user",
                session_id="s1",
                turn_id=4,
            )
        )

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_tier1_high_confidence_retrieval(self):
        """Kiểm tra trường hợp s1 >= tau_high và Δs >= delta_margin -> RETRIEVE trực tiếp ở Tầng 1."""
        config = RetrievalGatingConfig(
            tau_low=0.45,
            tau_high=0.75,
            delta_margin=0.05,
            log_file_path=self.log_file,
        )
        engine = RetrievalGatingEngine(
            episodic_store=self.store,
            config=config,
            arbitrator_client=MockArbitratorClient(),
        )

        res = engine.evaluate(query="query_high")
        self.assertEqual(res.decision, GateDecision.RETRIEVE)
        self.assertEqual(res.zone, GatingZone.HIGH_CONFIDENCE)
        self.assertEqual(res.tier_used, 1)
        self.assertEqual(res.target_store, TargetMemoryStore.EPISODIC)
        self.assertGreaterEqual(res.s_1, 0.75)
        self.assertGreaterEqual(res.delta_s, 0.05)
        self.assertTrue(len(res.episodes) > 0)

    def test_the_magnitude_mirage_downgrade(self):
        """
        Kiểm tra hiện tượng The Magnitude Mirage:
        Khi s1 >= tau_high nhưng Score Gap Δs < delta_margin (phân bố điểm phẳng, không có đỉnh nhọn)
        -> Hệ thống phải GIÁNG CẤP xuống Tầng 2 LLM Arbitrator thay vì tin cậy mù quáng.
        """
        # Cấu hình delta_margin lớn hơn delta_s (1.0) để mô phỏng điều kiện gap không đủ an toàn
        config = RetrievalGatingConfig(
            tau_low=0.45,
            tau_high=0.75,
            delta_margin=1.05,  # delta_s (1.0) < delta_margin (1.05) -> Mirage Downgrade
            log_file_path=self.log_file,
        )
        mock_client = MockArbitratorClient(default_response="YES")
        engine = RetrievalGatingEngine(
            episodic_store=self.store,
            config=config,
            arbitrator_client=mock_client,
        )

        res = engine.evaluate(query="query_high")
        # Phải phát hiện ra MIRAGE_DOWNGRADE và leo thang sang Tầng 2
        self.assertEqual(res.zone, GatingZone.MIRAGE_DOWNGRADE)
        self.assertEqual(res.tier_used, 2)
        self.assertEqual(len(mock_client.call_history), 1)
        self.assertEqual(res.decision, GateDecision.RETRIEVE)

    def test_ambiguous_zone_tier2_arbitrator(self):
        """Kiểm tra vùng mơ hồ tau_low < s1 < tau_high kích hoạt Tầng 2 Trọng tài."""
        config = RetrievalGatingConfig(
            tau_low=0.50,
            tau_high=0.85,
            log_file_path=self.log_file,
        )
        # Giả lập Trọng tài phán xét NO
        mock_client = MockArbitratorClient(default_response="NO")
        engine = RetrievalGatingEngine(
            episodic_store=self.store,
            config=config,
            arbitrator_client=mock_client,
        )

        res = engine.evaluate(query="query_ambiguous")
        self.assertEqual(res.zone, GatingZone.AMBIGUOUS_FALLBACK)
        self.assertEqual(res.tier_used, 2)
        self.assertEqual(res.decision, GateDecision.SKIP)
        self.assertEqual(res.target_store, TargetMemoryStore.NONE)

    def test_low_zone_variant_v1_strict_skip(self):
        """Kiểm tra Biến thể V1: Điểm thấp s1 <= tau_low thì SKIP thẳng lập tức ở Tầng 1."""
        config = RetrievalGatingConfig(
            tau_low=0.45,
            tau_high=0.75,
            variant=LowZoneVariant.V1_STRICT_SKIP,
            log_file_path=self.log_file,
        )
        mock_client = MockArbitratorClient()
        engine = RetrievalGatingEngine(
            episodic_store=self.store,
            config=config,
            arbitrator_client=mock_client,
        )

        res = engine.evaluate(query="query_low")
        self.assertEqual(res.zone, GatingZone.LOW_CONFIDENCE)
        self.assertEqual(res.decision, GateDecision.SKIP)
        self.assertEqual(res.tier_used, 1)
        self.assertEqual(len(mock_client.call_history), 0)  # Không gọi Tầng 2

    def test_low_zone_variant_v2_macro_intent_routing(self):
        """
        Kiểm tra Biến thể V2: Khi s1 <= tau_low (0.44) nhưng câu hỏi có ý định tổng hợp (Macro-Intent)
        -> Định tuyến sang SEMANTIC STORE thay vì SKIP thẳng.
        """
        config = RetrievalGatingConfig(
            tau_low=0.44,
            tau_high=0.48,
            variant=LowZoneVariant.V2_MACRO_ROUTING,
            log_file_path=self.log_file,
        )
        engine = RetrievalGatingEngine(
            episodic_store=self.store,
            config=config,
            arbitrator_client=MockArbitratorClient(),
        )

        # Câu hỏi có từ khóa vĩ mô "tóm tắt tuần qua"
        res = engine.evaluate(query="Hãy tóm tắt những gì chúng ta đã thảo luận trong tuần qua")
        self.assertEqual(res.zone, GatingZone.LOW_CONFIDENCE)
        self.assertEqual(res.decision, GateDecision.RETRIEVE)
        self.assertEqual(res.target_store, TargetMemoryStore.SEMANTIC)

    def test_adaptive_k_truncation(self):
        """Kiểm tra giải thuật cắt Adaptive-k tại vị trí dốc nhất."""
        episodes = [
            RetrievedEpisode(trace_id="1", content="Chunk 1", similarity=0.92, metadata={}),
            RetrievedEpisode(trace_id="2", content="Chunk 2", similarity=0.89, metadata={}),
            RetrievedEpisode(trace_id="3", content="Chunk 3", similarity=0.87, metadata={}),
            # Sụt giảm lớn: 0.87 -> 0.40 (khoảng cách 0.47)
            RetrievedEpisode(trace_id="4", content="Chunk 4", similarity=0.40, metadata={}),
            RetrievedEpisode(trace_id="5", content="Chunk 5", similarity=0.35, metadata={}),
        ]

        truncated = truncate_adaptive_k(episodes)
        # Phải cắt đúng 3 đoạn trích đầu tiên trước cú rơi dốc
        self.assertEqual(len(truncated), 3)
        self.assertEqual(truncated[-1].trace_id, "3")

    def test_ta_are_prompt_structure(self):
        """Kiểm tra cấu trúc prompt TA-ARE đầy đủ Time Anchor và 4-shot ICL."""
        prompt = build_ta_are_prompt(
            query="Ngày mai tôi có hẹn gặp ai không?",
            recent_gist="Đang sắp xếp lịch công tác tuần tới.",
            current_date="2026-09-28",
        )
        self.assertIn("2026-09-28", prompt)
        self.assertIn("Đang sắp xếp lịch công tác tuần tới.", prompt)
        self.assertIn("Ví dụ 1:", prompt)
        self.assertIn("Ví dụ 4:", prompt)
        self.assertIn("YES", prompt)
        self.assertIn("NO", prompt)

    def test_ta_are_prompt_english_structure(self):
        """Kiểm tra biến thể prompt TA-ARE tiếng Anh (prompt_lang='en') đồng bộ ngôn ngữ."""
        prompt = build_ta_are_prompt(
            query="What did I say about my certification exam?",
            recent_gist="Discussing study schedule.",
            current_date="2026-10-25",
            prompt_lang="en",
        )
        self.assertIn("2026-10-25", prompt)
        self.assertIn("Discussing study schedule.", prompt)
        self.assertIn("Example 1:", prompt)
        self.assertIn("Example 4:", prompt)
        self.assertIn("[YES]", prompt)
        self.assertIn("[NO]", prompt)
        # Xác nhận không còn ký tự tiếng Việt có dấu
        vn_chars = "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
        self.assertFalse(any(c in vn_chars for c in prompt.lower()))

    def test_jsonl_logging(self):
        """Kiểm tra tính năng ghi log hệ thống JSONL theo chuẩn Rule 6 & 7."""
        config = RetrievalGatingConfig(
            log_file_path=self.log_file,
            enable_logging=True,
        )
        engine = RetrievalGatingEngine(
            episodic_store=self.store,
            config=config,
            arbitrator_client=MockArbitratorClient(),
        )

        engine.evaluate(query="query_high")
        self.assertTrue(os.path.exists(self.log_file))

        with open(self.log_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
            self.assertEqual(len(lines), 1)
            record = json.loads(lines[0])
            self.assertIn("timestamp", record)
            self.assertIn("decision", record)
            self.assertIn("zone", record)
            self.assertIn("s_1", record)
            self.assertIn("delta_s", record)
            self.assertIn("latency_total_ms", record)


if __name__ == "__main__":
    unittest.main()
