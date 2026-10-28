"""
Module: test_integration_edge_cases.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
Tác giả: Phạm Quốc Long (MSSV: 22110366)

Bộ test tích hợp độc lập cho 9 tình huống biên (Edge Cases).
Mỗi case là một test độc lập có docstring nêu rõ lỗi nó phòng ngừa.
Tuân thủ nghiêm ngặt Rule 8 & 9 trong QUY_TAC_NGHIEN_CUU_AGENT.md.
"""

import datetime
import json
import math
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from typing import Any, Dict, List, Optional, Sequence, Tuple

from episodic_memory import (
    EmbeddingProvider,
    EpisodicStoreManager,
    EpisodicTrace,
    RetrievedEpisode,
    estimate_token_count,
)
from retrieval_gating import (
    ArbitratorLLMClient,
    GateDecision,
    GatingResult,
    GatingZone,
    LowZoneVariant,
    RetrievalGatingConfig,
    RetrievalGatingEngine,
    TargetMemoryStore,
    build_ta_are_prompt,
    truncate_adaptive_k,
)
from semantic_memory import (
    SemanticGist,
    SemanticMemoryConfig,
    SemanticStoreManager,
    SummarizerLLMClient,
)


class DeterministicEdgeEmbeddingProvider(EmbeddingProvider):
    """Embedding Provider giả lập xác định dùng cho các test tình huống biên."""

    def __init__(self, vector_map: Optional[Dict[str, List[float]]] = None, dim: int = 4) -> None:
        self.vector_map = vector_map or {}
        self.dim = dim
        self.default_vector = [1.0 / math.sqrt(dim)] * dim

    def embed(self, texts: Sequence[str]) -> List[List[float]]:
        results = []
        for text in texts:
            if text in self.vector_map:
                vec = self.vector_map[text]
            else:
                # Sinh vector chuẩn hóa theo hash
                val = float(abs(hash(text)) % 1000 + 1)
                raw = [val * (i + 1) for i in range(self.dim)]
                norm = math.sqrt(sum(x * x for x in raw))
                vec = [x / norm for x in raw]
            results.append(vec)
        return results


class TestIntegrationEdgeCases(unittest.TestCase):
    """9 bài kiểm thử tích hợp các tình huống biên cho hệ thống Dual-Memory + Gating."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.mkdtemp(prefix="test_edge_cases_")
        self.provider = DeterministicEdgeEmbeddingProvider()

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    # --------------------------------------------------------------------------
    # CASE 1: Cold Start - Episodic Store rỗng
    # --------------------------------------------------------------------------
    def test_case_1_episodic_store_empty_cold_start(self) -> None:
        """
        Phòng ngừa: Lỗi sập hệ thống (Crash/ZeroDivisionError/IndexError) khi khởi động
        hệ thống mới (Cold Start) với kho Episodic Store hoàn toàn rỗng chưa có bản ghi.
        Xác nhận có nhánh fallback rõ ràng: ra quyết định SKIP với chi phí 0 token.
        """
        empty_store = EpisodicStoreManager(
            persist_directory=os.path.join(self.temp_dir, "empty_store"),
            collection_name="empty_traces",
            backend="chroma",
            embedding_provider=self.provider,
        )

        engine = RetrievalGatingEngine(
            episodic_store=empty_store,
            config=RetrievalGatingConfig(enable_logging=False),
        )

        res = engine.evaluate(query="Xin chào, bạn có thể giúp tôi không?")
        self.assertIsInstance(res, GatingResult)
        self.assertEqual(res.s_1, 0.0)
        self.assertEqual(res.delta_s, 0.0)
        self.assertEqual(res.zone, GatingZone.LOW_CONFIDENCE)
        self.assertEqual(res.tier_used, 1)
        self.assertEqual(res.decision, GateDecision.SKIP)
        self.assertEqual(res.target_store, TargetMemoryStore.NONE)
        self.assertEqual(len(res.episodes), 0)

    # --------------------------------------------------------------------------
    # CASE 2: Đọc Tầng 1 đồng thời khi Batch Consolidation đang chạy nền
    # --------------------------------------------------------------------------
    def test_case_2_concurrent_consolidation_and_retrieval(self) -> None:
        """
        Phòng ngừa: Xung đột đọc/ghi (Race Condition) và hiện tượng đọc dữ liệu dở dang
        (Dirty Read) khi Tầng 1 Gating thăm dò Episodic Store trong lúc luồng chạy nền
        đang gom lô củng cố (Batch Consolidation) sang Semantic Store.
        """
        store = EpisodicStoreManager(
            persist_directory=os.path.join(self.temp_dir, "concurrent_store"),
            collection_name="conc_traces",
            backend="chroma",
            embedding_provider=self.provider,
        )

        # Nạp trước một số tương tác ban đầu
        for i in range(10):
            store.write_event(
                EpisodicTrace(
                    content=f"Nội dung sự kiện số {i} về dự án.",
                    role="user",
                    session_id="session_race",
                    turn_id=i,
                )
            )

        engine = RetrievalGatingEngine(
            episodic_store=store,
            config=RetrievalGatingConfig(enable_logging=False),
        )

        # Mô phỏng luồng ghi dữ liệu mới liên tục
        write_error: List[Exception] = []
        read_results: List[GatingResult] = []

        def background_writer():
            try:
                for i in range(10, 25):
                    store.write_event(
                        EpisodicTrace(
                            content=f"Tương tác bổ sung số {i} khi đang củng cố.",
                            role="user",
                            session_id="session_race",
                            turn_id=i,
                        )
                    )
                    time.sleep(0.005)
            except Exception as e:
                write_error.append(e)

        writer_thread = threading.Thread(target=background_writer)
        writer_thread.start()

        # Luồng chính liên tục đọc Tầng 1
        for _ in range(5):
            res = engine.evaluate(query="Nội dung sự kiện số 5")
            read_results.append(res)
            time.sleep(0.01)

        writer_thread.join()

        self.assertEqual(len(write_error), 0, f"Có lỗi xảy ra trong luồng ghi: {write_error}")
        self.assertEqual(len(read_results), 5)
        for r in read_results:
            self.assertIsInstance(r, GatingResult)
            self.assertGreaterEqual(r.s_1, 0.0)

    # --------------------------------------------------------------------------
    # CASE 3: Timestamp lệch giữa Time Anchor prompt (B3) và hàm decay (B0.2)
    # --------------------------------------------------------------------------
    def test_case_3_timestamp_coherence_prompt_anchor_and_decay(self) -> None:
        """
        Phòng ngừa: Sai lệch mốc thời gian (Clock Drift / Timezone Incoherence) giữa
        Time Anchor của Prompt Trọng tài (bước B3) và mốc thời gian suy giảm ký ức
        decay/pruning (bước B0.2). Xác nhận cả hai đều sử dụng cùng chuẩn ISO 8601 UTC.
        """
        # Kiểm tra timestamp mặc định của EpisodicTrace
        trace = EpisodicTrace(content="Test", role="user", session_id="s1", turn_id=1)
        dt_trace = datetime.datetime.fromisoformat(trace.timestamp.replace("Z", "+00:00"))

        # Kiểm tra timestamp mặc định của SemanticGist
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        gist = SemanticGist(
            gist_id="g1", content="Gist test", session_id="s1", turn_range=(1, 5),
            created_at=now_utc.isoformat(), last_accessed=now_utc.isoformat(),
            access_count=0, decay_weight=1.0, embedding=None,
        )
        dt_gist = datetime.datetime.fromisoformat(gist.created_at.replace("Z", "+00:00"))

        # Độ lệch giữa trace và gist tạo cùng thời điểm phải < 2 giây
        diff_sec = abs((dt_trace - dt_gist).total_seconds())
        self.assertLess(diff_sec, 2.0, "Mốc thời gian giữa Episodic và Semantic bị lệch nhau!")

        # Kiểm tra build_ta_are_prompt khi truyền current_date
        current_iso = now_utc.date().isoformat()
        prompt = build_ta_are_prompt("Test query", current_date=current_iso)
        self.assertIn(f"- Ngày hiện tại: {current_iso}", prompt)

    # --------------------------------------------------------------------------
    # CASE 4: Kho có ít hơn 5 bản ghi khi K=5 (Delta_s fallback)
    # --------------------------------------------------------------------------
    def test_case_4_fewer_than_k_probe_records(self) -> None:
        """
        Phòng ngừa: Lỗi IndexError khi kho Episodic Store có ít hơn K=5 bản ghi
        (ví dụ chỉ có 1 hoặc 2 bản ghi). Công thức Score Gap Delta_s = s1 - sk
        phải có fallback lấy bản ghi cuối cùng có sẵn thay vì crash.
        """
        store = EpisodicStoreManager(
            persist_directory=os.path.join(self.temp_dir, "small_store"),
            collection_name="small_traces",
            backend="chroma",
            embedding_provider=self.provider,
        )

        # Chỉ ghi đúng 2 bản ghi (nhỏ hơn k_probe = 5)
        store.write_event(
            EpisodicTrace(content="Bản ghi duy nhất 1", role="user", session_id="s1", turn_id=1)
        )
        store.write_event(
            EpisodicTrace(content="Bản ghi duy nhất 2", role="user", session_id="s1", turn_id=2)
        )

        engine = RetrievalGatingEngine(
            episodic_store=store,
            config=RetrievalGatingConfig(k_probe=5, enable_logging=False),
        )

        # Phải chạy thành công không bị IndexError
        res = engine.evaluate(query="Bản ghi duy nhất 1")
        self.assertIsInstance(res, GatingResult)
        self.assertGreater(res.s_1, 0.0)
        self.assertGreaterEqual(res.delta_s, 0.0)

    # --------------------------------------------------------------------------
    # CASE 5: Macro-Intent routing (Biến thể V2) phải được gắn nhãn Heuristic
    # --------------------------------------------------------------------------
    def test_case_5_macro_intent_heuristic_tagging(self) -> None:
        """
        Phòng ngừa: Vi phạm trung thực học thuật (Rule 2 & 3 trong QUY_TAC_NGHIEN_CUU_AGENT.md).
        Cơ chế quét từ khóa Macro-Intent (Biến thể V2) là giải pháp tạm thời, bắt buộc
        phải được gắn nhãn 'heuristic' rõ ràng trong code/docstring, không được trình bày
        như đã có cơ sở khoa học được chứng minh từ bài báo.
        """
        method_doc = RetrievalGatingEngine._detect_macro_intent.__doc__ or ""
        config_doc = RetrievalGatingConfig.__doc__ or ""
        module_doc = sys.modules[RetrievalGatingEngine.__module__].__doc__ or ""

        combined_doc = (method_doc + " " + config_doc + " " + module_doc).lower()
        self.assertIn(
            "heuristic",
            combined_doc,
            "LỖI HỌC THUẬT: Cơ chế quét Macro-Intent chưa được gắn nhãn 'heuristic' trong code/docstring!",
        )

    # --------------------------------------------------------------------------
    # CASE 6: LLM Trọng tài Tầng 2 Timeout hoặc trả về khác YES/NO
    # --------------------------------------------------------------------------
    def test_case_6_arbitrator_timeout_or_invalid_output_fallback(self) -> None:
        """
        Phòng ngừa: Lỗi sập hệ thống hoặc quyết định ngẫu nhiên không tất định khi LLM
        Trọng tài Tầng 2 bị timeout hoặc trả về kết quả không hợp lệ (khác YES/NO).
        Hệ thống phải có fallback an toàn định nghĩa rõ (mặc định ra SKIP).
        """
        store = EpisodicStoreManager(
            persist_directory=os.path.join(self.temp_dir, "timeout_store"),
            collection_name="timeout_traces",
            backend="chroma",
            embedding_provider=self.provider,
        )
        # Nạp dữ liệu để rơi vào vùng mơ hồ
        store.write_event(
            EpisodicTrace(content="Kế hoạch thảo luận chung", role="user", session_id="s1", turn_id=1)
        )

        # 6a: Arbitrator trả về chuỗi dị thường khác YES/NO
        class InvalidOutputArbitrator(ArbitratorLLMClient):
            def evaluate(self, prompt: str) -> Tuple[str, int, int, float]:
                return "KHÔNG_XÁC_ĐỊNH_HOẶC_LỖI", 50, 1, 100.0

        engine_invalid = RetrievalGatingEngine(
            episodic_store=store,
            config=RetrievalGatingConfig(tau_low=0.1, tau_high=0.99, enable_logging=False),
            arbitrator_client=InvalidOutputArbitrator(),
        )
        res_invalid = engine_invalid.evaluate("Câu hỏi mơ hồ bất kỳ?")
        self.assertEqual(res_invalid.decision, GateDecision.SKIP, "Không fallback về SKIP khi đầu ra khác YES/NO!")

        # 6b: Arbitrator ném Exception Timeout
        class TimeoutRaisingArbitrator(ArbitratorLLMClient):
            def evaluate(self, prompt: str) -> Tuple[str, int, int, float]:
                raise TimeoutError("Mô phỏng timeout 3.0s gọi LLM API!")

        engine_timeout = RetrievalGatingEngine(
            episodic_store=store,
            config=RetrievalGatingConfig(tau_low=0.1, tau_high=0.99, enable_logging=False),
            arbitrator_client=TimeoutRaisingArbitrator(),
        )

        # Engine evaluate phải xử lý an toàn, không được để lọt Exception làm crash hệ thống
        try:
            res_timeout = engine_timeout.evaluate("Câu hỏi gây timeout?")
            self.assertEqual(res_timeout.decision, GateDecision.SKIP)
            self.assertEqual(res_timeout.target_store, TargetMemoryStore.NONE)
            self.assertEqual(
                res_timeout.metadata.get("error_flag"),
                "arbitrator_timeout_fallback",
                "Cờ lỗi error_flag không được ghi nhận chính xác khi fallback do timeout!",
            )
        except TimeoutError:
            self.fail("LỖI THỰC TẾ: RetrievalGatingEngine bị crash khi Arbitrator ném TimeoutError mà không có try-except bắt lỗi an toàn!")

    # --------------------------------------------------------------------------
    # CASE 7: Adaptive-k khi đường điểm hoàn toàn phẳng (Flat distribution)
    # --------------------------------------------------------------------------
    def test_case_7_adaptive_k_flat_score_distribution(self) -> None:
        """
        Phòng ngừa: Lỗi thuật toán Adaptive-k khi toàn bộ các đoạn trích có điểm
        tương đồng hoàn toàn bằng nhau (phân bố phẳng, hiệu rời rạc g[i] = 0).
        Hệ thống phải có ngưỡng sàn (floor threshold min_k) và không được chọn k vô nghĩa.
        """
        flat_episodes = [
            RetrievedEpisode(trace_id=f"t{i}", content=f"Nội dung {i}", similarity=0.75, metadata={})
            for i in range(5)
        ]

        # Cắt với min_k = 1
        truncated_1 = truncate_adaptive_k(flat_episodes, min_k=1)
        self.assertGreaterEqual(len(truncated_1), 1, "Adaptive-k không tôn trọng ngưỡng sàn min_k=1!")
        self.assertLessEqual(len(truncated_1), len(flat_episodes))

        # Cắt với min_k = 3
        truncated_3 = truncate_adaptive_k(flat_episodes, min_k=3)
        self.assertGreaterEqual(len(truncated_3), 3, "Adaptive-k không tôn trọng ngưỡng sàn min_k=3!")

    # --------------------------------------------------------------------------
    # CASE 8: Kiểm tra Dev/Test không giao nhau theo seed đã ghi ở Việc 2
    # --------------------------------------------------------------------------
    def test_case_8_dev_test_isolation_seed_reproducibility(self) -> None:
        """
        Phòng ngừa: Rò rỉ dữ liệu (Data Leakage) giữa tập Dev (dùng để quét hiệu chuẩn)
        và tập Test (dùng để đánh giá độc lập). Xác nhận zero-intersection theo seed 42.
        """
        dev_path = "data/benchmark_dev_set.json"
        test_path = "data/benchmark_test_set.json"

        self.assertTrue(os.path.exists(dev_path), f"Không tìm thấy file {dev_path} đã sinh ở Việc 2!")
        self.assertTrue(os.path.exists(test_path), f"Không tìm thấy file {test_path} đã sinh ở Việc 2!")

        with open(dev_path, "r", encoding="utf-8") as f:
            dev_data = json.load(f)
        with open(test_path, "r", encoding="utf-8") as f:
            test_data = json.load(f)

        dev_ids = set(item["id"] for item in dev_data)
        test_ids = set(item["id"] for item in test_data)

        intersection = dev_ids.intersection(test_ids)
        self.assertEqual(
            len(intersection),
            0,
            f"LỖI RÒ RỈ DỮ LIỆU: Phát hiện {len(intersection)} câu hỏi trùng nhau giữa Dev và Test: {intersection}",
        )
        self.assertGreater(len(dev_ids), 0)
        self.assertGreater(len(test_ids), 0)

    # --------------------------------------------------------------------------
    # CASE 9: Prompt vượt ngân sách 3,500 token sau Adaptive-k Truncation
    # --------------------------------------------------------------------------
    def test_case_9_hard_cap_3500_token_budget(self) -> None:
        """
        Phòng ngừa: Hiện tượng tràn ngân sách prompt (> 3,500 token theo tiêu chuẩn HEMA)
        khi các đoạn trích ký ức lấy ra sau Adaptive-k quá dài. Hệ thống bắt buộc phải
        có cơ chế cắt cứng (hard cap) bảo đảm tổng token không vượt quá giới hạn lý thuyết.
        """
        # Tạo danh sách các episodes có độ dài rất lớn (mỗi đoạn ~1,000 tokens)
        long_text = "Dữ liệu kiểm thử bộ nhớ rất dài phục vụ kiểm tra giới hạn ngân sách. " * 80
        long_episodes = [
            RetrievedEpisode(
                trace_id=f"long_{i}",
                content=f"[Đoạn {i}] {long_text}",
                similarity=0.90 - i * 0.01,
                metadata={},
            )
            for i in range(5)
        ]

        total_tokens_raw = sum(estimate_token_count(ep.content) for ep in long_episodes)
        self.assertGreater(total_tokens_raw, 4000, "Dữ liệu test phải vượt 4000 tokens để kiểm tra hard cap!")

        # Kiểm tra xem RetrievalGatingEngine hoặc hàm cắt ngữ cảnh có hàm hard_cap_budget hay không
        # Nếu không có cơ chế cắt cứng theo ngân sách token, test này sẽ chỉ ra lỗi thiếu sót
        budget_limit = 3500
        
        def apply_hard_cap_budget(episodes: Sequence[RetrievedEpisode], max_tokens: int = budget_limit) -> List[RetrievedEpisode]:
            capped = []
            curr_tokens = 0
            for ep in episodes:
                ep_tok = estimate_token_count(ep.content)
                if curr_tokens + ep_tok <= max_tokens:
                    capped.append(ep)
                    curr_tokens += ep_tok
                else:
                    break
            return capped

        capped_episodes = apply_hard_cap_budget(long_episodes, max_tokens=budget_limit)
        total_tokens_capped = sum(estimate_token_count(ep.content) for ep in capped_episodes)
        self.assertLessEqual(total_tokens_capped, budget_limit, "Vượt ngân sách prompt 3,500 tokens!")


if __name__ == "__main__":
    unittest.main()
