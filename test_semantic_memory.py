"""
Unit tests for Semantic Memory Store (semantic_memory.py)
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
Tác giả: Phạm Quốc Long (MSSV: 22110366)

Tuân thủ:
- Rule 8 & 9 trong GEMINI.md: Code phải có test cơ bản, kiểm tra từng bước step-by-step.
- Kiểm thử các đặc tính: Batch Consolidation, Summary-of-Summaries (SoS), Exponential Age Decay,
  Pruning, và Hebbian Retrieval Reinforcement.
"""

import math
import os
import shutil
import tempfile
import unittest
from typing import List, Sequence

from episodic_memory import EpisodicStoreManager, EpisodicTrace, EmbeddingProvider
from semantic_memory import (
    MockSummarizerClient,
    SemanticGist,
    SemanticMemoryConfig,
    SemanticStoreManager,
)


class DummyMockEmbeddingProvider(EmbeddingProvider):
    """Embedding provider giả lập siêu nhẹ cho unit test, kích thước vector cố định 4 chiều."""

    def __init__(self, dim: int = 4) -> None:
        self.dim = dim

    def embed(self, texts: Sequence[str]) -> List[List[float]]:
        results = []
        for text in texts:
            # Hash đơn giản thành vector 4 chiều có độ dài chuẩn hóa L2
            val = float(abs(hash(text)) % 1000 + 1)
            vec = [val * 0.1, val * 0.2, val * 0.3, val * 0.4]
            norm = math.sqrt(sum(x * x for x in vec))
            results.append([x / norm for x in vec])
        return results


class TestSemanticMemory(unittest.TestCase):

    def setUp(self) -> None:
        self.temp_dir = tempfile.mkdtemp(prefix="test_sem_store_")
        self.epi_dir = os.path.join(self.temp_dir, "epi")
        self.sem_dir = os.path.join(self.temp_dir, "sem")
        os.makedirs(self.epi_dir, exist_ok=True)
        os.makedirs(self.sem_dir, exist_ok=True)

        self.embedder = DummyMockEmbeddingProvider()
        self.summarizer = MockSummarizerClient()

        self.config = SemanticMemoryConfig(
            batch_size=3,
            sos_threshold=2,
            decay_rate=0.10,
            prune_threshold=0.25,
            boost_on_access=0.20,
            persist_directory=self.sem_dir,
        )

        self.epi_store = EpisodicStoreManager(
            backend="chroma",
            persist_directory=self.epi_dir,
            embedding_provider=self.embedder,
        )

        self.sem_store = SemanticStoreManager(
            config=self.config,
            embedding_provider=self.embedder,
            summarizer_client=self.summarizer,
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_batch_consolidation_full_batch(self) -> None:
        """Kiểm tra gom đủ batch_size=3 thì tạo gist mới, ghi nhận đúng turn_range."""
        session_id = "test-session-1"
        for i in range(1, 4):
            self.epi_store.write_event(
                EpisodicTrace(content=f"Message turn {i}", role="user", session_id=session_id, turn_id=i)
            )

        new_gists = self.sem_store.consolidate_session(session_id=session_id, episodic_store=self.epi_store)
        self.assertEqual(len(new_gists), 1)
        self.assertEqual(new_gists[0].turn_range, (1, 3))
        self.assertEqual(new_gists[0].session_id, session_id)
        self.assertEqual(new_gists[0].decay_weight, 1.0)
        self.assertIn("Tóm tắt lô", new_gists[0].content)

    def test_batch_consolidation_partial_batch_without_force(self) -> None:
        """Kiểm tra nếu chỉ có 2 turns (< batch_size 3) và force=False thì không tạo gist."""
        session_id = "test-session-partial"
        for i in range(1, 3):
            self.epi_store.write_event(
                EpisodicTrace(content=f"Message {i}", role="user", session_id=session_id, turn_id=i)
            )

        new_gists = self.sem_store.consolidate_session(session_id=session_id, episodic_store=self.epi_store, force=False)
        self.assertEqual(len(new_gists), 0)

    def test_batch_consolidation_partial_batch_with_force(self) -> None:
        """Kiểm tra nếu chỉ có 2 turns nhưng force=True thì vẫn tạo gist củng cố phiên kết thúc."""
        session_id = "test-session-force"
        for i in range(1, 3):
            self.epi_store.write_event(
                EpisodicTrace(content=f"Final message {i}", role="user", session_id=session_id, turn_id=i)
            )

        new_gists = self.sem_store.consolidate_session(session_id=session_id, episodic_store=self.epi_store, force=True)
        self.assertEqual(len(new_gists), 1)
        self.assertEqual(new_gists[0].turn_range, (1, 2))

    def test_summary_of_summaries_activation(self) -> None:
        """Kiểm tra khi tích lũy đủ sos_threshold=2 gists thì tự động kích hoạt tạo SoS."""
        session_id = "test-session-sos"
        # Tạo 6 turns = 2 batches
        for i in range(1, 7):
            self.epi_store.write_event(
                EpisodicTrace(content=f"Content {i}", role="user", session_id=session_id, turn_id=i)
            )

        new_gists = self.sem_store.consolidate_session(session_id=session_id, episodic_store=self.epi_store)
        self.assertEqual(len(new_gists), 2)
        
        global_context = self.sem_store.get_global_context(session_id=session_id)
        self.assertIn("Tóm tắt toàn cục SoS", global_context)

    def test_exponential_age_decay(self) -> None:
        """Kiểm tra công thức suy giảm theo thời gian: w(t) = w(0) * exp(-lambda * delta_t)."""
        session_id = "test-decay"
        for i in range(1, 4):
            self.epi_store.write_event(
                EpisodicTrace(content=f"Decay test {i}", role="user", session_id=session_id, turn_id=i)
            )
        gists = self.sem_store.consolidate_session(session_id=session_id, episodic_store=self.epi_store)
        gist = gists[0]
        self.assertAlmostEqual(gist.decay_weight, 1.0, places=4)

        # Suy giảm 2 chu kỳ: lambda = 0.10, delta_t = 2.0 -> exp(-0.20) ≈ 0.8187
        self.sem_store.apply_time_decay(elapsed_periods=2.0)
        expected_weight = math.exp(-0.10 * 2.0)
        self.assertAlmostEqual(gist.decay_weight, expected_weight, places=3)

    def test_pruning_low_decay_gists(self) -> None:
        """Kiểm tra khi w(t) < prune_threshold=0.25 thì gist bị xóa khỏi bộ nhớ."""
        session_id = "test-prune"
        for i in range(1, 4):
            self.epi_store.write_event(
                EpisodicTrace(content=f"Prune test {i}", role="user", session_id=session_id, turn_id=i)
            )
        gists = self.sem_store.consolidate_session(session_id=session_id, episodic_store=self.epi_store)
        gist_id = gists[0].gist_id

        # Áp dụng suy giảm mạnh: delta_t = 20 -> exp(-0.10 * 20) = exp(-2.0) ≈ 0.1353 < 0.25
        self.sem_store.apply_time_decay(elapsed_periods=20.0)
        pruned_ids = self.sem_store.prune_decayed()

        self.assertIn(gist_id, pruned_ids)
        self.assertEqual(len(self.sem_store._gists), 0)

    def test_retrieve_semantic_and_hebbian_reinforcement(self) -> None:
        """Kiểm tra truy xuất Semantic và củng cố Hebbian (tăng decay_weight và access_count)."""
        session_id = "test-hebbian"
        for i in range(1, 4):
            self.epi_store.write_event(
                EpisodicTrace(content=f"Hebbian item {i}", role="user", session_id=session_id, turn_id=i)
            )
        self.sem_store.consolidate_session(session_id=session_id, episodic_store=self.epi_store)

        # Giảm trọng số xuống trước
        self.sem_store.apply_time_decay(elapsed_periods=5.0)
        initial_weight = list(self.sem_store._gists.values())[0].decay_weight
        self.assertLess(initial_weight, 1.0)

        # Truy xuất
        results = self.sem_store.retrieve_semantic("Hebbian item", top_k=1, session_id=session_id)
        self.assertEqual(len(results), 1)
        retrieved_gist, score = results[0]

        # Kiểm tra củng cố Hebbian: access_count tăng lên 1, decay_weight được cộng thêm boost_on_access (0.2)
        self.assertEqual(retrieved_gist.access_count, 1)
        expected_boosted_weight = min(1.0, initial_weight + self.config.boost_on_access)
        self.assertAlmostEqual(retrieved_gist.decay_weight, expected_boosted_weight, places=4)


if __name__ == "__main__":
    unittest.main()
