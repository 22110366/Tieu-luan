"""
episodic_memory.py

Episodic Memory module for Dual-Memory AI Agents inspired by
Complementary Learning Systems (CLS).

Install dependencies:
    pip install pydantic chromadb sentence-transformers numpy
Optional FAISS backend:
    pip install faiss-cpu
Optional OpenAI embedding provider:
    pip install openai
"""

from __future__ import annotations

import json
import re
import sys
import time
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal, Optional, Sequence

import numpy as np
from pydantic import BaseModel, Field, field_validator

import os
import warnings

# Suppress noisy library logs & warnings
os.environ["TOKENIZERS_PARALLELISM"] = "false"
warnings.filterwarnings("ignore")

if sys.platform == "win32":
    # Ensure UTF-8 output encoding for Vietnamese characters on Windows
    try:
        if sys.stdout and hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        if sys.stderr and hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Fix Python 3.12 bug in multiprocess.resource_tracker where RLock has no _recursion_count
try:
    import multiprocess.resource_tracker as _rt

    def _safe_stop_locked(self, *args, **kwargs):
        if (
            getattr(self._lock, "_recursion_count", None)
            and self._lock._recursion_count() > 1
        ):
            return self._reentrant_call_error()
        if self._fd is None or self._pid is None:
            return
        import os

        try:
            os.close(self._fd)
        except OSError:
            pass
        self._fd = None
        try:
            os.waitpid(self._pid, 0)
        except OSError:
            pass
        self._pid = None

    _rt.ResourceTracker._stop_locked = _safe_stop_locked
except Exception:
    pass

# Silence verbose transformer loading logs
try:
    import transformers.utils.logging as _tr_logging

    _tr_logging.set_verbosity_error()
except Exception:
    pass

try:
    import huggingface_hub.utils.logging as _hfh_logging

    _hfh_logging.set_verbosity_error()
except Exception:
    pass


def estimate_token_count(text: str) -> int:
    """Simple dependency-free approximation, suitable for metadata."""
    return len(re.findall(r"\w+|[^\w\s]", text, flags=re.UNICODE))


Role = Literal["user", "assistant", "system"]


class EpisodicTrace(BaseModel):
    """
    A single, raw conversational interaction.

    CLS principle:
    Each trace is encoded independently. This module intentionally does not
    summarize or merge turns during storage, preserving pattern separation.
    """

    trace_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    turn_id: int = Field(ge=0)
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    role: Role
    content: str = Field(min_length=1)
    embedding: Optional[list[float]] = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("timestamp")
    @classmethod
    def validate_iso_timestamp(cls, value: str) -> str:
        try:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as error:
            raise ValueError("timestamp must be a valid ISO-8601 string") from error
        return value

    @classmethod
    def make_trace_id(cls, session_id: str, turn_id: int, role: str) -> str:
        """Generate a deterministic trace_id to prevent duplicates on retries."""
        return f"{session_id}__turn_{turn_id}__{role}"

    def storage_metadata(self) -> dict[str, Any]:
        """
        Flatten metadata into values accepted by ChromaDB.

        Complex values such as entities are JSON-encoded. The original text is
        retained verbatim in `content`, not replaced by a summary.
        """
        try:
            dt_val = datetime.fromisoformat(self.timestamp.replace("Z", "+00:00"))
            epoch_val = float(dt_val.timestamp())
        except Exception:
            epoch_val = 0.0

        result: dict[str, Any] = {
            "session_id": self.session_id,
            "turn_id": self.turn_id,
            "timestamp": self.timestamp,
            "timestamp_epoch": epoch_val,
            "role": self.role,
            "token_count": self.metadata.get(
                "token_count", estimate_token_count(self.content)
            ),
        }

        for key, value in self.metadata.items():
            if key == "token_count":
                continue

            if value is None:
                continue
            if isinstance(value, (str, int, float, bool)):
                result[key] = value
            else:
                result[key] = json.dumps(value, ensure_ascii=False)

        return result


class RetrievedEpisode(BaseModel):
    trace_id: str
    content: str
    metadata: dict[str, Any]
    similarity: float

    @property
    def session_id(self) -> str:
        return str(self.metadata.get("session_id", ""))

    @property
    def turn_id(self) -> int:
        return int(self.metadata.get("turn_id", 0))

    @property
    def timestamp(self) -> str:
        return str(self.metadata.get("timestamp", ""))

    @property
    def role(self) -> str:
        return str(self.metadata.get("role", "user"))


class EmbeddingProvider(ABC):
    """Abstract interface allowing local or remote embedding models."""

    @abstractmethod
    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """Return one embedding vector per input text."""


class SentenceTransformerEmbeddingProvider(EmbeddingProvider):
    """Local embedding provider using sentence-transformers."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as error:
            raise ImportError(
                "sentence-transformers is required. "
                "Install it with: pip install sentence-transformers"
            ) from error

        self.model_name = model_name
        self._model = SentenceTransformer(model_name)

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        vectors = self._model.encode(
            list(texts),
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(vectors, dtype=np.float32).tolist()


class OpenAIEmbeddingProvider(EmbeddingProvider):
    """
    Optional provider for OpenAI text-embedding-3-small.

    The caller must configure OPENAI_API_KEY in the environment.
    """

    def __init__(self, model_name: str = "text-embedding-3-small") -> None:
        try:
            # pyrefly: ignore [missing-import]
            from openai import OpenAI
        except ImportError as error:
            raise ImportError(
                "openai is required. Install it with: pip install openai"
            ) from error

        self.model_name = model_name
        self._client = OpenAI()

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        response = self._client.embeddings.create(
            model=self.model_name,
            input=list(texts),
        )
        return [item.embedding for item in response.data]


class EpisodicStoreManager:
    """
    Persistent episodic vector store.

    Backends:
    - chroma: PersistentClient, recommended default.
    - faiss: local FAISS index with JSON metadata persistence.

    Retrieval scores are cosine similarities because all embeddings are
    L2-normalized before indexing/search.
    """

    def __init__(
        self,
        persist_directory: str | Path = "./data/episodic_memory",
        collection_name: str = "episodic_traces",
        backend: Literal["chroma", "faiss"] = "chroma",
        embedding_provider: Optional[EmbeddingProvider] = None,
        faiss_index_type: Literal["flat", "ivf"] = "flat",
        faiss_nlist: int = 16,
    ) -> None:
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)

        self.collection_name = collection_name
        self.backend = backend.lower()
        self.embedding_provider = (
            embedding_provider or SentenceTransformerEmbeddingProvider()
        )

        self._faiss_index_type = faiss_index_type
        self._faiss_nlist = faiss_nlist
        self._faiss_index: Any = None
        self._faiss_records: dict[str, dict[str, Any]] = {}

        if self.backend == "chroma":
            self._initialize_chroma()
        elif self.backend == "faiss":
            self._initialize_faiss()
        else:
            raise ValueError("backend must be either 'chroma' or 'faiss'")

    def count(self) -> int:
        """Return the total number of episodic traces currently stored."""
        if self.backend == "chroma":
            return self._collection.count()
        return len(self._faiss_records)

    def clear(self) -> None:
        """Wipe all traces from the collection."""
        if self.backend == "chroma":
            self._chroma_client.delete_collection(self.collection_name)
            self._collection = self._chroma_client.get_or_create_collection(
                name=self.collection_name,
                metadata={"description": "Raw episodic traces for AI agent memory"},
            )
        else:
            self._faiss_records.clear()
            self._faiss_index = None
            if self._faiss_metadata_path.exists():
                self._faiss_metadata_path.unlink()
            if self._faiss_index_path.exists():
                self._faiss_index_path.unlink()

    def delete_session(self, session_id: str) -> None:
        """Delete all traces belonging to a specific session."""
        if self.backend == "chroma":
            self._collection.delete(where={"session_id": session_id})
        else:
            to_delete = [
                tid
                for tid, rec in self._faiss_records.items()
                if rec["metadata"].get("session_id") == session_id
            ]
            for tid in to_delete:
                del self._faiss_records[tid]
            self._rebuild_faiss_index()
            self._faiss_metadata_path.write_text(
                json.dumps(self._faiss_records, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            if self._faiss_index is not None:
                self._faiss.write_index(self._faiss_index, str(self._faiss_index_path))

    def get_session_traces(self, session_id: str) -> list[dict[str, Any]]:
        """
        Retrieve all episodic records for a session in chronological order (turn_id).
        Essential for downstream batch consolidation into Semantic Memory.
        """
        if self.backend == "chroma":
            res = self._collection.get(
                where={"session_id": session_id},
                include=["documents", "metadatas"],
            )
            traces: list[dict[str, Any]] = []
            for trace_id, doc, meta in zip(
                res.get("ids", []),
                res.get("documents", []),
                res.get("metadatas", []),
            ):
                traces.append(
                    {
                        "trace_id": trace_id,
                        "content": doc,
                        "metadata": meta,
                        "turn_id": int(meta.get("turn_id", 0)),
                    }
                )
            traces.sort(key=lambda x: x["turn_id"])
            return traces
        else:
            traces = []
            for trace_id, rec in self._faiss_records.items():
                if rec["metadata"].get("session_id") == session_id:
                    traces.append(
                        {
                            "trace_id": trace_id,
                            "content": rec["content"],
                            "metadata": rec["metadata"],
                            "turn_id": int(rec["metadata"].get("turn_id", 0)),
                        }
                    )
            traces.sort(key=lambda x: x["turn_id"])
            return traces

    def get_conversation_traces(self, conversation_id: str) -> list[dict[str, Any]]:
        """
        Lấy toàn bộ các traces thuộc về một conversation (sample_id, ví dụ 'conv-48').
        Hỗ trợ tìm kiếm theo metadata 'sample_id' hoặc prefix 'session_id'.
        Dùng riêng cho C1 (Full-Context Baseline) để nạp toàn bộ lịch sử đa phiên.
        """
        if self.backend == "chroma":
            res = self._collection.get(
                where={"sample_id": conversation_id},
                include=["documents", "metadatas"],
            )
            if not res or not res.get("ids"):
                # Fallback nếu metadata sample_id chưa được đánh chỉ mục riêng trong collection
                all_res = self._collection.get(include=["documents", "metadatas"])
                matched_ids, matched_docs, matched_metas = [], [], []
                for tid, doc, meta in zip(all_res.get("ids", []), all_res.get("documents", []), all_res.get("metadatas", [])):
                    sid = meta.get("session_id", "")
                    smp = meta.get("sample_id", "")
                    if smp == conversation_id or sid.startswith(f"{conversation_id}_") or sid == conversation_id:
                        matched_ids.append(tid)
                        matched_docs.append(doc)
                        matched_metas.append(meta)
                res = {"ids": matched_ids, "documents": matched_docs, "metadatas": matched_metas}

            traces: list[dict[str, Any]] = []
            for trace_id, doc, meta in zip(
                res.get("ids", []),
                res.get("documents", []),
                res.get("metadatas", []),
            ):
                traces.append(
                    {
                        "trace_id": trace_id,
                        "content": doc,
                        "metadata": meta,
                        "turn_id": int(meta.get("turn_id", 0)),
                    }
                )
            traces.sort(key=lambda x: (float(x["metadata"].get("timestamp_epoch", 0.0)), x["turn_id"]))
            return traces
        else:
            traces = []
            for trace_id, rec in self._faiss_records.items():
                sid = rec["metadata"].get("session_id", "")
                smp = rec["metadata"].get("sample_id", "")
                if smp == conversation_id or sid.startswith(f"{conversation_id}_") or sid == conversation_id:
                    traces.append(
                        {
                            "trace_id": trace_id,
                            "content": rec["content"],
                            "metadata": rec["metadata"],
                            "turn_id": int(rec["metadata"].get("turn_id", 0)),
                        }
                    )
            traces.sort(key=lambda x: (float(x["metadata"].get("timestamp_epoch", 0.0)), x["turn_id"]))
            return traces

    def write_event(self, trace: EpisodicTrace) -> None:
        """Encode and persist one independent episodic interaction."""
        self.batch_write([trace])

    def batch_write(self, traces: Sequence[EpisodicTrace]) -> None:
        """
        Encode and persist multiple traces.

        Every interaction receives its own embedding. No aggregation or
        summarization is performed at the episodic-storage layer.
        """
        if not traces:
            return

        embeddings = self.embedding_provider.embed(
            [trace.content for trace in traces]
        )

        if len(embeddings) != len(traces):
            raise RuntimeError("Embedding provider returned an invalid vector count")

        for trace, embedding in zip(traces, embeddings):
            trace.embedding = embedding

        if self.backend == "chroma":
            self._write_chroma(traces, embeddings)
        else:
            self._write_faiss(traces, embeddings)

    def retrieve_episodic(
        self,
        query: str,
        top_k: int = 5,
        filter_dict: Optional[dict[str, Any]] = None,
    ) -> list[RetrievedEpisode]:
        """
        Retrieve semantically similar episodes.

        Supported filter examples:
            {"session_id": "session-001"}
            {"timestamp_from": "2026-09-10T00:00:00+00:00"}
            {"timestamp_to": "2026-09-11T00:00:00+00:00"}
            {
                "session_id": "session-001",
                "timestamp_from": "2026-09-10T00:00:00+00:00",
            }
        """
        if not query.strip():
            raise ValueError("query must not be empty")
        if top_k < 1:
            raise ValueError("top_k must be at least 1")

        query_embedding = self.embedding_provider.embed([query])[0]

        if self.backend == "chroma":
            return self._retrieve_chroma(query_embedding, top_k, filter_dict)

        return self._retrieve_faiss(query_embedding, top_k, filter_dict)

    def get_max_similarity(
        self,
        query: str,
        filter_dict: Optional[dict[str, Any]] = None,
    ) -> float:
        """
        Helper for Retrieval Gating Tier 1 (Kiến trúc V2 cũ): lấy điểm cực đại.
        Returns 0.0 if memory is empty or no match is found.
        """
        matches = self.retrieve_episodic(query=query, top_k=1, filter_dict=filter_dict)
        return matches[0].similarity if matches else 0.0

    def get_probe_signals(
        self,
        query: str,
        k_probe: int = 5,
        filter_dict: Optional[dict[str, Any]] = None,
    ) -> tuple[float, float, list[RetrievedEpisode]]:
        """
        Helper cho Tầng 1 Dual-Signal Probe theo Kiến trúc V3 (KIEN_TRUC_V3_VA_CO_SO.md):
        Trích xuất song tín hiệu thống kê không tốn token LLM:
        - s_1: max_sim (điểm tương đồng cao nhất)
        - delta_s: Score Gap (s_1 - s_k) chống "The Magnitude Mirage" (Holdcroft et al., 2026)
        - matches: danh sách Top-K episodes phục vụ tiếp cho Tầng 2 hoặc Adaptive-k
        """
        matches = self.retrieve_episodic(query=query, top_k=k_probe, filter_dict=filter_dict)
        if not matches:
            return 0.0, 0.0, []
        s_1 = matches[0].similarity
        s_k = matches[-1].similarity
        delta_s = round(float(s_1 - s_k), 6)
        return s_1, delta_s, matches

    def prune_before_timestamp(self, cutoff_iso: str) -> int:
        """
        Cắt tỉa các vết tương tác sự kiện cũ hơn mốc thời gian cutoff_iso (HEMA 2025).
        Trả về số lượng traces đã được dọn dẹp.
        """
        if self.backend == "chroma":
            res = self._collection.get(include=["metadatas"])
            old_ids = [
                tid
                for tid, meta in zip(res.get("ids", []), res.get("metadatas", []))
                if str(meta.get("timestamp", "")) < cutoff_iso
            ]
            if old_ids:
                self._collection.delete(ids=old_ids)
            return len(old_ids)
        else:
            old_ids = [
                tid
                for tid, rec in self._faiss_records.items()
                if str(rec["metadata"].get("timestamp", "")) < cutoff_iso
            ]
            for tid in old_ids:
                del self._faiss_records[tid]
            if old_ids:
                self._rebuild_faiss_index()
                self._faiss_metadata_path.write_text(
                    json.dumps(self._faiss_records, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                if self._faiss_index is not None:
                    self._faiss.write_index(self._faiss_index, str(self._faiss_index_path))
            return len(old_ids)

    def _initialize_chroma(self) -> None:
        try:
            import chromadb
        except ImportError as error:
            raise ImportError(
                "chromadb is required for the Chroma backend. "
                "Install it with: pip install chromadb"
            ) from error

        self._chroma_client = chromadb.PersistentClient(
            path=str(self.persist_directory)
        )
        self._collection = self._chroma_client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "Raw episodic traces for AI agent memory"},
        )

    def _write_chroma(
        self,
        traces: Sequence[EpisodicTrace],
        embeddings: Sequence[list[float]],
    ) -> None:
        self._collection.upsert(
            ids=[trace.trace_id for trace in traces],
            documents=[trace.content for trace in traces],
            metadatas=[trace.storage_metadata() for trace in traces],
            embeddings=list(embeddings),
        )

    def _retrieve_chroma(
        self,
        query_embedding: list[float],
        top_k: int,
        filter_dict: Optional[dict[str, Any]],
    ) -> list[RetrievedEpisode]:
        total_items = self._collection.count()
        if total_items == 0:
            return []

        actual_k = min(top_k, total_items)
        where = build_chroma_filter(filter_dict)

        result = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=actual_k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        if not result.get("ids") or not result["ids"][0]:
            return []

        ids = result["ids"][0]
        documents = result["documents"][0]
        metadatas = result["metadatas"][0]
        distances = result["distances"][0]

        # Chroma's default distance for supplied embeddings is typically
        # squared L2. For normalized vectors: cosine_similarity = 1 - d / 2.
        return [
            RetrievedEpisode(
                trace_id=trace_id,
                content=document,
                metadata=metadata,
                similarity=round(max(-1.0, min(1.0, 1.0 - distance / 2.0)), 6),
            )
            for trace_id, document, metadata, distance in zip(
                ids, documents, metadatas, distances
            )
        ]

    def _initialize_faiss(self) -> None:
        try:
            # pyrefly: ignore [missing-import]
            import faiss
        except ImportError as error:
            raise ImportError(
                "faiss-cpu is required for the FAISS backend. "
                "Install it with: pip install faiss-cpu"
            ) from error

        self._faiss = faiss
        self._faiss_index_path = (
            self.persist_directory / f"{self.collection_name}.faiss"
        )
        self._faiss_metadata_path = (
            self.persist_directory / f"{self.collection_name}.json"
        )

        if self._faiss_metadata_path.exists():
            self._faiss_records = json.loads(
                self._faiss_metadata_path.read_text(encoding="utf-8")
            )

        if self._faiss_index_path.exists():
            self._faiss_index = faiss.read_index(str(self._faiss_index_path))

    def _write_faiss(
        self,
        traces: Sequence[EpisodicTrace],
        embeddings: Sequence[list[float]],
    ) -> None:
        for trace, embedding in zip(traces, embeddings):
            self._faiss_records[trace.trace_id] = {
                "content": trace.content,
                "metadata": trace.storage_metadata(),
                "embedding": embedding,
            }

        self._rebuild_faiss_index()
        self._faiss_metadata_path.write_text(
            json.dumps(self._faiss_records, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        self._faiss.write_index(self._faiss_index, str(self._faiss_index_path))

    def _rebuild_faiss_index(self) -> None:
        if not self._faiss_records:
            return

        vectors = np.asarray(
            [record["embedding"] for record in self._faiss_records.values()],
            dtype=np.float32,
        )
        vectors = normalize_vectors(vectors)
        dimension = vectors.shape[1]

        use_ivf = (
            self._faiss_index_type == "ivf"
            and len(vectors) >= max(self._faiss_nlist * 2, 32)
        )

        if use_ivf:
            quantizer = self._faiss.IndexFlatIP(dimension)
            index = self._faiss.IndexIVFFlat(
                quantizer,
                dimension,
                self._faiss_nlist,
                self._faiss.METRIC_INNER_PRODUCT,
            )
            index.train(vectors)
            index.nprobe = min(8, self._faiss_nlist)
        else:
            index = self._faiss.IndexFlatIP(dimension)

        index.add(vectors)
        self._faiss_index = index

    def _retrieve_faiss(
        self,
        query_embedding: list[float],
        top_k: int,
        filter_dict: Optional[dict[str, Any]],
    ) -> list[RetrievedEpisode]:
        if self._faiss_index is None or not self._faiss_records:
            return []

        records = list(self._faiss_records.items())
        # If filtering, examine all candidates to avoid dropping filtered matches
        candidate_count = (
            len(records) if filter_dict else min(len(records), max(top_k * 5, top_k))
        )

        query_vector = normalize_vectors(
            np.asarray([query_embedding], dtype=np.float32)
        )
        scores, positions = self._faiss_index.search(query_vector, candidate_count)

        results: list[RetrievedEpisode] = []
        for score, position in zip(scores[0], positions[0]):
            if position < 0:
                continue

            trace_id, record = records[position]
            if not metadata_matches(record["metadata"], filter_dict):
                continue

            results.append(
                RetrievedEpisode(
                    trace_id=trace_id,
                    content=record["content"],
                    metadata=record["metadata"],
                    similarity=round(float(score), 6),
                )
            )

            if len(results) == top_k:
                break

        return results


def normalize_vectors(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.clip(norms, 1e-12, None)


def build_chroma_filter(
    filter_dict: Optional[dict[str, Any]],
) -> Optional[dict[str, Any]]:
    """Convert friendly session/timestamp filters into a Chroma where clause."""
    if not filter_dict:
        return None

    conditions: list[dict[str, Any]] = []

    if session_id := filter_dict.get("session_id"):
        conditions.append({"session_id": {"$eq": session_id}})

    if timestamp_from := filter_dict.get("timestamp_from"):
        try:
            from_epoch = float(datetime.fromisoformat(timestamp_from.replace("Z", "+00:00")).timestamp())
            conditions.append({"timestamp_epoch": {"$gte": from_epoch}})
        except Exception:
            pass

    if timestamp_to := filter_dict.get("timestamp_to"):
        try:
            to_epoch = float(datetime.fromisoformat(timestamp_to.replace("Z", "+00:00")).timestamp())
            conditions.append({"timestamp_epoch": {"$lte": to_epoch}})
        except Exception:
            pass

    for key, value in filter_dict.items():
        if key not in {"session_id", "timestamp_from", "timestamp_to"}:
            if value is not None and isinstance(value, (str, int, float, bool)):
                conditions.append({key: {"$eq": value}})

    if not conditions:
        return None
    if len(conditions) == 1:
        return conditions[0]
    return {"$and": conditions}


def metadata_matches(
    metadata: dict[str, Any],
    filter_dict: Optional[dict[str, Any]],
) -> bool:
    """Apply identical filtering semantics for the FAISS fallback."""
    if not filter_dict:
        return True

    session_id = filter_dict.get("session_id")
    if session_id and metadata.get("session_id") != session_id:
        return False

    timestamp = str(metadata.get("timestamp", ""))
    timestamp_from = filter_dict.get("timestamp_from")
    timestamp_to = filter_dict.get("timestamp_to")

    if timestamp_from and timestamp < timestamp_from:
        return False
    if timestamp_to and timestamp > timestamp_to:
        return False

    reserved_keys = {"session_id", "timestamp_from", "timestamp_to"}
    return all(
        metadata.get(key) == value
        for key, value in filter_dict.items()
        if key not in reserved_keys
    )


def demo() -> None:
    """Test harness: writes eight turns and retrieves timestamped episodes."""
    store = EpisodicStoreManager(
        persist_directory="./data/demo_episodic_memory",
        collection_name="student_conversation",
        backend="chroma",  # Change to "faiss" if faiss-cpu is installed.
    )

    # Clean previous run to maintain test idempotency
    store.clear()

    session_id = "tlcn-session-2026-001"
    raw_turns = [
        (1, "user", "Tôi tên là Minh, sinh viên năm cuối Công nghệ Thông tin.", ["Minh", "Công nghệ Thông tin"]),
        (2, "assistant", "Chào Minh. Tôi sẽ hỗ trợ bạn xây dựng hệ thống bộ nhớ kép cho AI Agent.", []),
        (3, "user", "Đề tài của tôi áp dụng lý thuyết Complementary Learning Systems.", ["Complementary Learning Systems", "CLS"]),
        (4, "assistant", "CLS phân biệt học nhanh theo từng trải nghiệm và học chậm để khái quát kiến thức.", []),
        (5, "user", "Tuần này tôi cần xây dựng Episodic Memory bằng ChromaDB.", ["Episodic Memory", "ChromaDB"]),
        (6, "assistant", "Tôi đề xuất lưu từng lượt hội thoại nguyên văn cùng timestamp và embedding riêng biệt.", []),
        (7, "user", "Hôm nay tôi muốn hoàn thành mô-đun lưu trữ trước 17 giờ.", ["17 giờ"]),
        (8, "assistant", "Tôi đã ghi nhớ mục tiêu hoàn thành mô-đun Episodic Memory trước 17 giờ hôm nay.", []),
    ]

    traces = [
        EpisodicTrace(
            trace_id=EpisodicTrace.make_trace_id(session_id, turn_id, role),
            session_id=session_id,
            turn_id=turn_id,
            timestamp=f"2026-09-10T08:{30 + turn_id:02d}:00+07:00",
            role=role,
            content=content,
            metadata={"entities": entities} if entities else {},
        )
        for turn_id, role, content, entities in raw_turns
    ]

    start_write = time.perf_counter()
    store.batch_write(traces)
    write_latency_ms = (time.perf_counter() - start_write) * 1000

    print(f"Tổng số traces trong kho: {store.count()}")
    print(f"Đã ghi {len(traces)} episodic traces: {write_latency_ms:.2f} ms")

    query = "Mục tiêu nào cần hoàn thành trước 17 giờ?"
    start_query = time.perf_counter()
    matches = store.retrieve_episodic(
        query=query,
        top_k=3,
        filter_dict={"session_id": session_id},
    )
    query_latency_ms = (time.perf_counter() - start_query) * 1000

    print(f"\nQuery: {query}")
    print(f"Retrieval latency: {query_latency_ms:.2f} ms\n")

    for rank, match in enumerate(matches, start=1):
        print(f"[{rank}] Similarity: {match.similarity:.4f}")
        print(f"    Trace ID : {match.trace_id}")
        print(f"    Timestamp: {match.timestamp}")
        print(f"    Role     : {match.role}")
        print(f"    Content  : {match.content}\n")

    # Test get_session_traces (for upcoming batch consolidation)
    session_traces = store.get_session_traces(session_id)
    print(f"Kiểm tra get_session_traces cho {session_id}: lấy được {len(session_traces)} turns theo đúng thứ tự thời gian.")

    # Test get_max_similarity (Kiến trúc V2 cũ)
    max_sim = store.get_max_similarity(query, filter_dict={"session_id": session_id})
    print(f"Kiểm tra get_max_similarity (V2): max_sim = {max_sim:.4f}")

    # Test get_probe_signals (Kiến trúc V3: Zero-Cost Dual Probe)
    s_1, delta_s, probe_matches = store.get_probe_signals(query, k_probe=3, filter_dict={"session_id": session_id})
    print(f"Kiểm tra get_probe_signals (V3): s_1 = {s_1:.4f}, Score Gap (Δs) = {delta_s:.4f}, ứng viên = {len(probe_matches)}")

    # Test prune_before_timestamp (HEMA 2025 retention policy)
    prune_cutoff = "2026-09-10T08:33:00+07:00"
    pruned_count = store.prune_before_timestamp(prune_cutoff)
    print(f"Kiểm tra prune_before_timestamp (< {prune_cutoff}): đã cắt tỉa {pruned_count} traces cũ.")
    print(f"Số traces còn lại trong kho: {store.count()}")


if __name__ == "__main__":
    demo()

