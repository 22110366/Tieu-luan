"""
Unit tests for Episodic Memory Store (episodic_memory.py)
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
Tác giả: Phạm Quốc Long (MSSV: 22110366)

Tuân thủ:
- Rule 8 & 9 trong GEMINI.md: Code phải có test cơ bản, kiểm tra từng bước step-by-step.
- Kiểm thử các đặc tính: Idempotency Trace ID, ChromaDB/FAISS operations, L2 Cosine Similarity,
  Get Session Traces chronological sort, V3 Dual-Signal Probe, Pruning by timestamp.
"""

import math
import os
import shutil
import tempfile
import unittest
from typing import List, Sequence

from episodic_memory import (
    EmbeddingProvider,
    EpisodicStoreManager,
    EpisodicTrace,
)


class DummyMockEmbeddingProvider(EmbeddingProvider):
    """Embedding provider giả lập siêu nhẹ cho unit test, vector cố định 4 chiều chuẩn hóa L2."""

    def __init__(self, dim: int = 4) -> None:
        self.dim = dim

    def embed(self, texts: Sequence[str]) -> List[List[float]]:
        results = []
        for text in texts:
            val = float(abs(hash(text)) % 1000 + 1)
            vec = [val * 0.1, val * 0.2, val * 0.3, val * 0.4]
            norm = math.sqrt(sum(x * x for x in vec))
            results.append([x / norm for x in vec])
        return results


class TestEpisodicMemory(unittest.TestCase):

    def setUp(self) -> None:
        self.temp_dir = tempfile.mkdtemp(prefix="test_epi_store_")
        self.embedder = DummyMockEmbeddingProvider()
        self.store = EpisodicStoreManager(
            persist_directory=self.temp_dir,
            collection_name="test_traces",
            backend="chroma",
            embedding_provider=self.embedder,
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_idempotent_trace_id(self) -> None:
        """Kiểm tra make_trace_id sinh ra ID có tính xác định chống duplicate."""
        tid1 = EpisodicTrace.make_trace_id("session-A", 1, "user")
        tid2 = EpisodicTrace.make_trace_id("session-A", 1, "user")
        self.assertEqual(tid1, tid2)
        self.assertEqual(tid1, "session-A__turn_1__user")

    def test_write_and_count(self) -> None:
        """Kiểm tra ghi trace đơn và kiểm tra số lượng count trong store."""
        trace = EpisodicTrace(
            session_id="session-01",
            turn_id=1,
            role="user",
            content="Xin chào AI Agent",
            timestamp="2026-09-28T10:00:00+07:00",
        )
        self.store.write_event(trace)
        self.assertEqual(self.store.count(), 1)

    def test_get_session_traces_chronological(self) -> None:
        """Kiểm tra get_session_traces trả về danh sách theo đúng thứ tự thời gian turn_id."""
        session_id = "session-chronological"
        traces = [
            EpisodicTrace(session_id=session_id, turn_id=3, role="user", content="Turn 3"),
            EpisodicTrace(session_id=session_id, turn_id=1, role="user", content="Turn 1"),
            EpisodicTrace(session_id=session_id, turn_id=2, role="assistant", content="Turn 2"),
        ]
        self.store.batch_write(traces)

        results = self.store.get_session_traces(session_id)
        self.assertEqual(len(results), 3)
        turn_ids = [r["turn_id"] for r in results]
        self.assertEqual(turn_ids, [1, 2, 3])

    def test_get_probe_signals_v3(self) -> None:
        """Kiểm tra helper Tầng 1 Kiến trúc V3: trích xuất s_1 và delta_s (Score Gap)."""
        session_id = "session-probe"
        traces = [
            EpisodicTrace(session_id=session_id, turn_id=1, role="user", content="Học tập máy tính"),
            EpisodicTrace(session_id=session_id, turn_id=2, role="user", content="Nghiên cứu khoa học"),
            EpisodicTrace(session_id=session_id, turn_id=3, role="user", content="Thể thao bóng đá"),
        ]
        self.store.batch_write(traces)

        s_1, delta_s, matches = self.store.get_probe_signals("Học tập máy tính", k_probe=3)
        self.assertGreaterEqual(s_1, -1.0)
        self.assertLessEqual(s_1, 1.0)
        self.assertGreaterEqual(delta_s, 0.0)
        self.assertEqual(len(matches), 3)
        self.assertAlmostEqual(delta_s, s_1 - matches[-1].similarity, places=5)

    def test_prune_before_timestamp(self) -> None:
        """Kiểm tra cắt tỉa các traces cũ hơn cutoff_iso."""
        session_id = "session-prune"
        traces = [
            EpisodicTrace(
                session_id=session_id, turn_id=1, role="user", content="Cũ 1",
                timestamp="2026-09-01T10:00:00+07:00"
            ),
            EpisodicTrace(
                session_id=session_id, turn_id=2, role="user", content="Cũ 2",
                timestamp="2026-09-02T10:00:00+07:00"
            ),
            EpisodicTrace(
                session_id=session_id, turn_id=3, role="user", content="Mới 3",
                timestamp="2026-09-28T10:00:00+07:00"
            ),
        ]
        self.store.batch_write(traces)
        self.assertEqual(self.store.count(), 3)

        cutoff = "2026-09-15T00:00:00+07:00"
        pruned_count = self.store.prune_before_timestamp(cutoff)
        self.assertEqual(pruned_count, 2)
        self.assertEqual(self.store.count(), 1)

        remaining = self.store.get_session_traces(session_id)
        self.assertEqual(remaining[0]["turn_id"], 3)

    def test_delete_session_and_clear(self) -> None:
        """Kiểm tra xóa theo session_id và dọn sạch clear()."""
        self.store.batch_write([
            EpisodicTrace(session_id="session-A", turn_id=1, role="user", content="Msg A"),
            EpisodicTrace(session_id="session-B", turn_id=1, role="user", content="Msg B"),
        ])
        self.assertEqual(self.store.count(), 2)

        self.store.delete_session("session-A")
        self.assertEqual(self.store.count(), 1)

        self.store.clear()
        self.assertEqual(self.store.count(), 0)


if __name__ == "__main__":
    unittest.main()
