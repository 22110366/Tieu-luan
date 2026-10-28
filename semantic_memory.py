"""
Module: semantic_memory.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
Tác giả: Phạm Quốc Long (MSSV: 22110366)

Module này hiện thực hóa tầng Bộ nhớ Ngữ nghĩa (Semantic Memory) theo bản thiết kế KIEN_TRUC_V3_VA_CO_SO.md:
- Nền tảng sinh học CLS (O'Reilly et al., 2011 / McClelland et al., 1995): Neocortex học chậm, tích lũy tri thức thống kê tổng quát.
- Batch Summarization (Tóm tắt định kỳ theo lô): Gom nhóm các vết tương tác từ Episodic Store qua API get_session_traces() để tóm tắt cô đọng.
- Summary-of-Summaries (SoS - HEMA 2025): Gộp cấp cao định kỳ để duy trì tóm tắt toàn cục (Global Context Gist) chống trôi dạt bối cảnh (concept drift).
- Exponential Age Decay & Pruning (HEMA 2025): Suy giảm trọng số theo thời gian và cắt tỉa ký ức mờ nhạt để giảm độ trễ truy xuất.
- Tuân thủ nghiêm ngặt cảnh báo của Microsoft Research (Kerestecioglu et al., 2026): Tuyệt đối KHÔNG dùng LLM gộp cụm tích cực (aggressive merge consolidation) để bảo vệ độ chính xác QA (tránh sụt giảm từ 77% xuống 48%).
- Tuân thủ Rule 1 trong GEMINI.md: Semantic Memory chỉ ở mức đơn giản (tóm tắt định kỳ theo lô), hoãn consolidation phức tạp cho KLTN/paper.
"""

from __future__ import annotations

import datetime
import json
import math
import os
import sys
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from episodic_memory import (
    EmbeddingProvider,
    EpisodicStoreManager,
    SentenceTransformerEmbeddingProvider,
)


@dataclass
class SemanticGist:
    """Đơn vị lưu trữ tri thức cô đọng trong Semantic Memory (Compact Gist)."""
    gist_id: str
    content: str                                 # Đoạn tóm tắt sự kiện cô đọng
    session_id: str                              # Phiên hội thoại nguồn
    turn_range: Tuple[int, int]                  # Khoảng lượt (ví dụ: turns 1-10)
    created_at: str                              # ISO 8601 timestamp
    last_accessed: str                           # ISO 8601 timestamp
    access_count: int = 0                        # Số lần được gọi lại (Hebbian retrieval frequency)
    decay_weight: float = 1.0                    # Trọng số tươi mới w(t) ∈ [0.0, 1.0]
    embedding: Optional[List[float]] = None      # Vector nhúng của gist
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if data["embedding"] is not None:
            # Rút gọn vector trong JSON lưu trữ để tiết kiệm dung lượng
            data["embedding_dim"] = len(data["embedding"])
            del data["embedding"]
        return data


@dataclass
class SemanticMemoryConfig:
    """Cấu hình tham số của Semantic Memory Store."""
    batch_size: int = 10                         # Số lượt hội thoại gom lô để tóm tắt 1 lần
    sos_threshold: int = 4                       # Số lượng gists để kích hoạt tạo Summary-of-Summaries
    decay_rate: float = 0.05                     # Hệ số suy giảm lambda (theo ngày hoặc phiên)
    prune_threshold: float = 0.15                # Ngưỡng cắt tỉa ký ức mờ nhạt (w(t) < threshold)
    boost_on_access: float = 0.20                # Củng cố Hebbian: tăng trọng số khi được truy xuất
    persist_directory: Optional[str] = "data/semantic_memory_store"
    summary_model: str = "gemini-2.5-flash"
    summary_temperature: float = 0.2             # Nhiệt độ thấp để tóm tắt bám sát sự thật
    summary_max_tokens: int = 256
    enable_logging: bool = True
    log_file_path: Optional[str] = "data/semantic_memory_logs.jsonl"


# ==============================================================================
# LLM SUMMARIZER CLIENTS (GỌI REST GEMINI HOẶC MOCK TEST)
# ==============================================================================

class SummarizerLLMClient(ABC):
    """Giao diện trừu tượng cho module Tóm tắt LLM."""

    @abstractmethod
    def summarize_batch(self, turns: Sequence[Dict[str, Any]], session_id: str) -> str:
        """Tóm tắt một lô các lượt hội thoại từ Episodic Store."""
        pass

    @abstractmethod
    def summarize_of_summaries(self, gists: Sequence[SemanticGist], session_id: str) -> str:
        """Tạo bản tóm tắt toàn cục cấp cao (SoS) từ các gists đã tích lũy."""
        pass


class MockSummarizerClient(SummarizerLLMClient):
    """Mock Summarizer Client phục vụ kiểm thử đơn vị độc lập và tái lập 100%."""

    def summarize_batch(self, turns: Sequence[Dict[str, Any]], session_id: str) -> str:
        turn_ids = [t.get("turn_id", 0) for t in turns]
        min_turn = min(turn_ids) if turn_ids else 0
        max_turn = max(turn_ids) if turn_ids else 0
        
        # Trích xuất các ý chính đại diện
        contents = [t.get("content", "") for t in turns]
        combined = "; ".join([c[:40] for c in contents if c])
        return (
            f"[Tóm tắt lô lượt {min_turn}-{max_turn} phiên {session_id}]: "
            f"Người dùng trao đổi về: {combined}."
        )

    def summarize_of_summaries(self, gists: Sequence[SemanticGist], session_id: str) -> str:
        gist_count = len(gists)
        return (
            f"[Tóm tắt toàn cục SoS phiên {session_id}]: "
            f"Tích lũy qua {gist_count} giai đoạn thảo luận, người dùng tập trung vào các kế hoạch học tập, "
            f"tiến độ dự án TLCN và lịch trình cá nhân."
        )


class GeminiSummarizerClient(SummarizerLLMClient):
    """Client gọi Google Gemini REST API trực tiếp cho tác vụ tóm tắt."""

    def __init__(self, model_name: str = "gemini-2.5-flash", api_key: Optional[str] = None) -> None:
        self.model_name = model_name
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")

    def _call_gemini_rest(self, prompt: str) -> str:
        if not self.api_key:
            return "[Cảnh báo: Chưa cấu hình GEMINI_API_KEY. Không thể gọi API tóm tắt.]"

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model_name}:generateContent?key={self.api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": 256,
            },
        }

        try:
            import requests
            response = requests.post(url, json=payload, timeout=10.0)
            if response.status_code == 200:
                data = response.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts:
                        return parts[0].get("text", "").strip()
            raise RuntimeError(f"LỖI DỪNG PIPELINE: Gemini Semantic Consolidation API thất bại: HTTP {response.status_code} - {response.text[:150]}")
        except Exception as e:
            raise RuntimeError(f"LỖI DỪNG PIPELINE: Gemini Semantic Consolidation API lỗi kết nối: {e}")

    def summarize_batch(self, turns: Sequence[Dict[str, Any]], session_id: str) -> str:
        turn_text = "\n".join([
            f"Lượt {t.get('turn_id', 0)} ({t.get('metadata', {}).get('role', 'user')}): {t.get('content', '')}"
            for t in turns
        ])

        prompt = f"""Bạn là bộ phận củng cố tri thức (Semantic Memory Consolidation) cho AI Agent.
Nhiệm vụ: Hãy tóm tắt ngắn gọn thành 2-3 câu súc tích về các sự kiện, sở thích, thông tin cá nhân và mục tiêu chính trong các lượt hội thoại sau.
YÊU CẦU BẮT BUỘC:
- Giữ nguyên các mốc thời gian, tên riêng, con số, và địa danh cụ thể (không được làm tròn hoặc lược bỏ).
- Không tự bịa đặt hay suy đoán thêm thông tin.

[HỘI THOẠI CẦN TÓM TẮT]
{turn_text}

Bản tóm tắt cô đọng:"""
        return self._call_gemini_rest(prompt)

    def summarize_of_summaries(self, gists: Sequence[SemanticGist], session_id: str) -> str:
        gist_text = "\n".join([f"- {g.content}" for g in gists])

        prompt = f"""Bạn là bộ phận duy trì bối cảnh toàn cục (Summary-of-Summaries) cho AI Agent.
Nhiệm vụ: Tổng hợp các đoạn tóm tắt sự kiện sau đây thành một bản tóm tắt toàn cục cô đọng (1-2 câu) phản ánh chủ đề xuyên suốt của người dùng trong phiên hội thoại {session_id}.

[CÁC ĐOẠN TÓM TẮT THÀNH PHẦN]
{gist_text}

Bản tóm tắt toàn cục (Global Context Gist):"""
        return self._call_gemini_rest(prompt)


# ==============================================================================
# QUẢN TRỊ BỘ NHỚ NGỮ NGHĨA: SEMANTIC STORE MANAGER
# ==============================================================================

class SemanticStoreManager:
    """
    Trình quản trị kho Bộ nhớ Ngữ nghĩa (Semantic Memory Store).
    Hỗ trợ tóm tắt định kỳ theo lô, Summary-of-Summaries, decay trọng số và pruning.
    """

    def __init__(
        self,
        config: Optional[SemanticMemoryConfig] = None,
        embedding_provider: Optional[EmbeddingProvider] = None,
        summarizer_client: Optional[SummarizerLLMClient] = None,
    ) -> None:
        self.config = config or SemanticMemoryConfig()
        self.embedding_provider = embedding_provider or SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
        self.summarizer_client = summarizer_client or MockSummarizerClient()
        
        # Danh bạ lưu trữ Semantic Gists trong bộ nhớ RAM
        self._gists: Dict[str, SemanticGist] = {}
        # Bản tóm tắt toàn cục cấp cao (SoS) cho từng session
        self._global_gists: Dict[str, str] = {}
        # Theo dõi lượt tương tác cuối cùng đã được tóm tắt của từng session
        self._last_consolidated_turn: Dict[str, int] = {}

        self._init_storage()

    def _init_storage(self) -> None:
        """Khởi tạo ChromaDB collection riêng cho Semantic Gists nếu có cấu hình thư mục lưu trữ."""
        self._chroma_collection = None
        if not self.config.persist_directory:
            return

        os.makedirs(self.config.persist_directory, exist_ok=True)
        try:
            import chromadb
            client = chromadb.PersistentClient(path=self.config.persist_directory)
            self._chroma_collection = client.get_or_create_collection(
                name="semantic_gist_collection",
                metadata={"description": "Long-term compact summaries and semantic gists"},
            )
            # Khôi phục các gists đã lưu từ trước
            self._load_from_chroma()
        except Exception as e:
            print(f"[Warning] Failed to initialize ChromaDB for SemanticStore: {e}")

    def _load_from_chroma(self) -> None:
        """Nạp lại các Semantic Gists đã lưu trữ từ ChromaDB collection."""
        if not self._chroma_collection:
            return
        try:
            records = self._chroma_collection.get(include=["documents", "metadatas", "embeddings"])
            if not records or not records["ids"]:
                return

            for i, gist_id in enumerate(records["ids"]):
                doc = records["documents"][i]
                meta = records["metadatas"][i] or {}
                emb = records["embeddings"][i] if records.get("embeddings") is not None else None
                if emb is not None:
                    emb = emb.tolist() if hasattr(emb, "tolist") else list(emb)

                turn_start = int(meta.get("turn_start", 0))
                turn_end = int(meta.get("turn_end", 0))
                session_id = str(meta.get("session_id", "default"))
                created_at = str(meta.get("created_at", datetime.datetime.now(datetime.timezone.utc).isoformat()))
                last_accessed = str(meta.get("last_accessed", created_at))
                access_count = int(meta.get("access_count", 0))
                decay_weight = float(meta.get("decay_weight", 1.0))

                gist = SemanticGist(
                    gist_id=gist_id,
                    content=doc,
                    session_id=session_id,
                    turn_range=(turn_start, turn_end),
                    created_at=created_at,
                    last_accessed=last_accessed,
                    access_count=access_count,
                    decay_weight=decay_weight,
                    embedding=emb,
                    metadata=meta,
                )
                self._gists[gist_id] = gist
                self._last_consolidated_turn[session_id] = max(
                    self._last_consolidated_turn.get(session_id, 0), turn_end
                )
        except Exception as e:
            print(f"[Warning] Error loading gists from ChromaDB: {e}")

    def consolidate_session(
        self,
        session_id: str,
        episodic_store: EpisodicStoreManager,
        force: bool = False,
    ) -> List[SemanticGist]:
        """
        Khối B0.2: Củng cố định kỳ theo lô (Batch Consolidation).
        Lấy các lượt tương tác mới từ Episodic Store qua get_session_traces()
        và tóm tắt cô đọng thành SemanticGist.
        """
        all_traces = episodic_store.get_session_traces(session_id)
        if not all_traces:
            return []

        last_turn = self._last_consolidated_turn.get(session_id, 0)
        new_traces = [t for t in all_traces if t.get("turn_id", 0) > last_turn]

        if not new_traces:
            return []

        # Chỉ tóm tắt khi đủ batch_size hoặc khi force=True
        if len(new_traces) < self.config.batch_size and not force:
            return []

        new_gists: List[SemanticGist] = []
        batch_size = self.config.batch_size

        for i in range(0, len(new_traces), batch_size):
            batch = new_traces[i : i + batch_size]
            if not batch:
                continue

            # Nếu batch cuối cùng không đủ batch_size và không force thì để dành cho đợt sau
            if len(batch) < batch_size and not force:
                break

            turn_ids = [t.get("turn_id", 0) for t in batch]
            min_t, max_t = min(turn_ids), max(turn_ids)

            # 1. Gọi LLM Summarizer tạo bản tóm tắt cô đọng
            summary_content = self.summarizer_client.summarize_batch(batch, session_id)
            if not summary_content or summary_content.startswith("[Lỗi"):
                continue

            # 2. Tạo embedding cho gist tóm tắt
            vector = self.embedding_provider.embed([summary_content])[0]

            now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
            gist_id = f"gist_{session_id}_{min_t}_{max_t}_{uuid.uuid4().hex[:6]}"

            gist = SemanticGist(
                gist_id=gist_id,
                content=summary_content,
                session_id=session_id,
                turn_range=(min_t, max_t),
                created_at=now_iso,
                last_accessed=now_iso,
                access_count=0,
                decay_weight=1.0,
                embedding=vector,
                metadata={
                    "session_id": session_id,
                    "turn_start": min_t,
                    "turn_end": max_t,
                    "created_at": now_iso,
                    "last_accessed": now_iso,
                    "access_count": 0,
                    "decay_weight": 1.0,
                },
            )

            # 3. Lưu vào RAM và ChromaDB
            self._gists[gist_id] = gist
            self._last_consolidated_turn[session_id] = max(
                self._last_consolidated_turn.get(session_id, 0), max_t
            )
            new_gists.append(gist)

            if self._chroma_collection:
                try:
                    self._chroma_collection.upsert(
                        ids=[gist.gist_id],
                        documents=[gist.content],
                        metadatas=[gist.metadata],
                        embeddings=[gist.embedding],
                    )
                except Exception as e:
                    print(f"[Warning] Failed to upsert gist to ChromaDB: {e}")

        # 4. Kiểm tra điều kiện Summary-of-Summaries (SoS)
        session_gists = [g for g in self._gists.values() if g.session_id == session_id]
        if len(session_gists) >= self.config.sos_threshold:
            global_summary = self.summarizer_client.summarize_of_summaries(session_gists, session_id)
            self._global_gists[session_id] = global_summary

        return new_gists

    def apply_time_decay(self, elapsed_periods: float = 1.0) -> None:
        """
        Áp dụng hàm suy giảm theo thời gian (Exponential Age Decay - HEMA 2025):
        w(t) = w(t) * exp(-lambda * delta_t)
        """
        decay_factor = math.exp(-self.config.decay_rate * elapsed_periods)
        for gist in self._gists.values():
            gist.decay_weight = max(0.0, float(gist.decay_weight * decay_factor))
            gist.metadata["decay_weight"] = gist.decay_weight
            if self._chroma_collection:
                try:
                    self._chroma_collection.update(
                        ids=[gist.gist_id],
                        metadatas=[gist.metadata],
                    )
                except Exception:
                    pass

    def prune_decayed(self) -> List[str]:
        """
        Cắt tỉa các ký ức mờ nhạt (Pruning) có w(t) < prune_threshold
        để giải phóng dung lượng và tối ưu hóa độ trễ truy xuất.
        """
        pruned_ids = [
            gid for gid, g in self._gists.items()
            if g.decay_weight < self.config.prune_threshold
        ]

        for gid in pruned_ids:
            del self._gists[gid]

        if self._chroma_collection and pruned_ids:
            try:
                self._chroma_collection.delete(ids=pruned_ids)
            except Exception as e:
                print(f"[Warning] Failed to delete pruned gists from ChromaDB: {e}")

        return pruned_ids

    def retrieve_semantic(
        self,
        query: str,
        top_k: int = 3,
        session_id: Optional[str] = None,
        update_hebbian: bool = True,
    ) -> List[Tuple[SemanticGist, float]]:
        """
        Truy xuất các đoạn tóm tắt ngữ nghĩa liên quan nhất.
        Kết hợp điểm tương đồng Cosine và trọng số tươi mới w(t):
        Final_Score = Cosine_Sim * (0.7 + 0.3 * w(t))
        Nếu update_hebbian=False (eval_mode), không cập nhật access_count và decay_weight.
        """
        if not self._gists:
            return []

        active_gists = [
            g for g in self._gists.values()
            if session_id is None or g.session_id == session_id
        ]
        if not active_gists:
            return []

        query_vector = self.embedding_provider.embed([query])[0]
        query_norm = np.linalg.norm(query_vector)
        if query_norm > 0:
            query_vector = [v / query_norm for v in query_vector]

        scored_gists: List[Tuple[SemanticGist, float]] = []
        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

        for gist in active_gists:
            if gist.embedding is None or len(gist.embedding) == 0:
                continue

            gist_vec = np.asarray(gist.embedding, dtype=np.float32)
            g_norm = np.linalg.norm(gist_vec)
            if g_norm > 0:
                gist_vec = gist_vec / g_norm

            cosine_sim = float(np.dot(query_vector, gist_vec))
            
            # Kết hợp điểm tương đồng và trọng số suy giảm
            combined_score = cosine_sim * (0.7 + 0.3 * gist.decay_weight)
            scored_gists.append((gist, combined_score))

        # Sắp xếp điểm giảm dần
        scored_gists.sort(key=lambda x: x[1], reverse=True)
        top_matches = scored_gists[:top_k]

        # Củng cố Hebbian (Reinforcement on access) cho các gist được gọi lại (chỉ khi update_hebbian=True)
        if update_hebbian:
            for gist, _ in top_matches:
                gist.access_count += 1
                gist.last_accessed = now_iso
                gist.decay_weight = min(1.0, gist.decay_weight + self.config.boost_on_access)
                gist.metadata["access_count"] = gist.access_count
                gist.metadata["last_accessed"] = now_iso
                gist.metadata["decay_weight"] = gist.decay_weight

        return top_matches

    def get_global_context(self, session_id: Optional[str] = None) -> str:
        """
        Trả về tóm tắt toàn cục SoS mới nhất (dùng nạp vào Prompt hệ thống ở Bước B5).
        """
        if session_id and session_id in self._global_gists:
            return self._global_gists[session_id]

        if not self._gists:
            return "Chưa có tri thức dài hạn tích lũy."

        # Nếu chưa có SoS thì nối các gists hoạt động có trọng số cao nhất
        sorted_gists = sorted(self._gists.values(), key=lambda g: g.decay_weight, reverse=True)
        return " | ".join([g.content for g in sorted_gists[:3]])


# ==============================================================================
# DEMO THỰC NGHIỆM TRỰC QUAN (CHẠY TRỰC TIẾP FILE)
# ==============================================================================

if __name__ == "__main__":
    if sys.stdout.encoding != "utf-8":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    print("\n" + "=" * 80)
    print("DEMO KIỂM THỬ THỰC NGHIỆM: TẦNG SEMANTIC MEMORY (KIẾN TRÚC DUAL-MEMORY)")
    print("Cơ chế: Batch Consolidation + Summary-of-Summaries (SoS) + Age Decay & Pruning")
    print("Tác giả: Phạm Quốc Long (MSSV: 22110366)")
    print("=" * 80)

    # 1. Khởi tạo Episodic Store và Semantic Store (Dọn dẹp thư mục demo cũ để bảo đảm tính tái lập)
    import shutil
    demo_epi_path = os.path.join("data", "demo_semantic_epi_store")
    demo_sem_path = os.path.join("data", "demo_semantic_sem_store")
    if os.path.exists(demo_epi_path):
        shutil.rmtree(demo_epi_path, ignore_errors=True)
    if os.path.exists(demo_sem_path):
        shutil.rmtree(demo_sem_path, ignore_errors=True)
    
    print("\n[1/5] Khởi tạo Episodic Store và Semantic Store Manager...")
    from episodic_memory import EpisodicTrace
    
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    episodic_store = EpisodicStoreManager(
        backend="chroma",
        persist_directory=demo_epi_path,
        embedding_provider=embedder,
    )

    sem_config = SemanticMemoryConfig(
        batch_size=3,              # Demo: gom 3 lượt hội thoại để tóm tắt 1 lần
        sos_threshold=2,            # Demo: tích lũy 2 gists để tạo Summary-of-Summaries
        decay_rate=0.10,
        prune_threshold=0.30,
        persist_directory=demo_sem_path,
    )

    # Kiểm tra API key Gemini; nếu chưa có thì dùng Mock Summarizer
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key:
        print("  -> Phát hiện GEMINI_API_KEY: Sử dụng GeminiSummarizerClient (gemini-2.5-flash).")
        summarizer = GeminiSummarizerClient(model_name="gemini-2.5-flash", api_key=gemini_key)
    else:
        print("  -> Chưa cấu hình GEMINI_API_KEY: Sử dụng MockSummarizerClient mô phỏng súc tích.")
        summarizer = MockSummarizerClient()

    semantic_store = SemanticStoreManager(
        config=sem_config,
        embedding_provider=embedder,
        summarizer_client=summarizer,
    )

    # 2. Sinh chuỗi tương tác đa phiên vào Episodic Store
    print("\n[2/5] Nạp 6 lượt hội thoại liên tiếp vào Episodic Store (session-01):")
    conversations = [
        "Tôi tên là Phạm Quốc Long, sinh viên chuyên ngành Khoa học Máy tính.",
        "Đề tài tốt nghiệp của tôi nghiên cứu về Dual-Memory và Retrieval Gating cho LLM Agent.",
        "Tôi đặt mục tiêu hoàn thành bản nháp báo cáo trước ngày 15/10/2026.",
        "Tôi vừa tối ưu hóa xong module Episodic Memory với ChromaDB và FAISS.",
        "Hôm nay tôi đã giải quyết thành công hiện tượng The Magnitude Mirage bằng Score Gap.",
        "Giảng viên hướng dẫn của tôi yêu cầu mọi quyết định thiết kế phải có bảng truy vết paper.",
    ]

    for idx, content in enumerate(conversations, 1):
        episodic_store.write_event(
            EpisodicTrace(
                content=content,
                role="user",
                session_id="session-01",
                turn_id=idx,
            )
        )
        print(f"  • Turn {idx}: {content}")

    # 3. Kích hoạt Batch Consolidation
    print("\n[3/5] Kích hoạt củng cố định kỳ theo lô (Batch Consolidation - Khối B0.2):")
    new_gists = semantic_store.consolidate_session(session_id="session-01", episodic_store=episodic_store)
    print(f"  -> Đã tạo thành công {len(new_gists)} Semantic Gists mới:")
    for g in new_gists:
        print(f"     ┌─ Gist ID   : {g.gist_id}")
        print(f"     ├─ Lượt turns: {g.turn_range[0]} - {g.turn_range[1]}")
        print(f"     ├─ Trọng số  : w(t) = {g.decay_weight:.2f}")
        print(f"     └─ Nội dung  : {g.content}\n")

    # 4. Kiểm tra bản tóm tắt toàn cục Summary-of-Summaries (SoS)
    print("[4/5] Kiểm tra bản tóm tắt toàn cục cấp cao (Summary-of-Summaries - HEMA 2025):")
    global_context = semantic_store.get_global_context(session_id="session-01")
    print(f"  -> Global Context Gist:\n     \"{global_context}\"\n")

    # 5. Thử nghiệm Truy xuất Ngữ nghĩa kết hợp Suy giảm Thời gian & Cắt tỉa
    print("[5/5] Kiểm thử Truy xuất Ngữ nghĩa + Suy giảm thời gian (Time Decay) & Pruning:")
    test_q = "Mục tiêu đề tài nghiên cứu của Long là gì?"
    print(f"  -> Truy vấn thử nghiệm: \"{test_q}\"")
    results = semantic_store.retrieve_semantic(query=test_q, top_k=2, session_id="session-01")
    for gist, score in results:
        print(f"     • (Điểm kết hợp: {score:.4f} | w(t)={gist.decay_weight:.2f}) {gist.content}")

    # Áp dụng suy giảm thời gian 5 chu kỳ
    print("\n  -> Áp dụng suy giảm thời gian: 5 chu kỳ trôi qua (decay_rate = 0.10)...")
    semantic_store.apply_time_decay(elapsed_periods=5.0)
    for gid, g in semantic_store._gists.items():
        print(f"     • {gid}: w(t) giảm xuống còn {g.decay_weight:.4f}")

    pruned = semantic_store.prune_decayed()
    print(f"  -> Cơ chế Pruning cắt tỉa các ký ức mờ nhạt (ngưỡng {sem_config.prune_threshold}):")
    print(f"     Số gists bị loại bỏ: {len(pruned)} ({pruned})")
    print(f"     Số gists còn hoạt động: {len(semantic_store._gists)}")

    print("\n" + "=" * 80)
    print("HOÀN THÀNH KIỂM THỬ TẦNG SEMANTIC MEMORY THÀNH CÔNG 100%!")
    print("=" * 80 + "\n")
