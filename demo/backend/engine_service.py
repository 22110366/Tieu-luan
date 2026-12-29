r"""
Strict Read-Only Engine Service (eval_mode = True) for TLCN Defense Web Demo.
Wraps core modules WITHOUT modifying them:
  - EpisodicStoreManager (data/benchmark_stage_c_store, collection='locomo_stage_c_traces', filter key='sample_id')
  - SemanticStoreManager (data/benchmark_semantic_store, collection='semantic_gist_collection', filter key='session_id')
  - RetrievalGatingEngine (frozen V3 params: tau_low=0.44, tau_high=0.48, delta_margin=0.02, k_probe=5, k_min=3)
  - GeminiArbitratorClient (100% Google Direct, Fail-Fast)
  - OllamaGeneratorClient (gemma2:9b, T=0.0, num_ctx=2048)

Guarantees db_delta == 0 on BOTH ChromaDB collections after every single request.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
from dotenv import load_dotenv

ROOT_DIR = Path(r"C:\ncTLCN")
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv(ROOT_DIR / ".env")

from dual_memory_agent import OllamaGeneratorClient
from episodic_memory import EpisodicStoreManager, SentenceTransformerEmbeddingProvider
from retrieval_gating import (
    GateDecision,
    GeminiArbitratorClient,
    LowZoneVariant,
    RetrievalGatingConfig,
    RetrievalGatingEngine,
    TargetMemoryStore,
    truncate_adaptive_k,
)
from semantic_memory import SemanticMemoryConfig, SemanticStoreManager

from data_loader import DemoDataLoader

STAGE_C_STORE_DIR = str(ROOT_DIR / "data" / "benchmark_stage_c_store")
STAGE_C_COLLECTION = "locomo_stage_c_traces"
SEMANTIC_STORE_DIR = str(ROOT_DIR / "data" / "benchmark_semantic_store")
SEMANTIC_COLLECTION = "semantic_gist_collection"

SYSTEM_PROMPT_EN = (
    "You are an AI assistant with access to conversational long-term memory. "
    "Answer the user's question accurately and concisely based on the provided context. "
    "Always respond strictly in English. "
    "If the context does not contain the answer, or if the question has a false premise, "
    "state clearly that it is not mentioned."
)


def _get_google_api_key() -> str:
    for name in ["GEMINI_ARBITRATOR_API_KEY"] + [f"GEMINI_API_KEY_{i}" for i in range(1, 15)] + ["GEMINI_API_KEY"]:
        val = os.getenv(name, "").strip()
        if val:
            return val
    return ""


class ReadOnlyDemoEngineService:
    """Strictly read-only (eval_mode=True) inference & replay service."""

    def __init__(self, loader: DemoDataLoader) -> None:
        self.loader = loader
        self._embedder: Optional[SentenceTransformerEmbeddingProvider] = None
        self._epi_store: Optional[EpisodicStoreManager] = None
        self._sem_store: Optional[SemanticStoreManager] = None
        self._ollama = OllamaGeneratorClient(model="gemma2:9b", default_num_ctx=2048)
        self._ollama_c9 = OllamaGeneratorClient(model="gemma2:9b", default_num_ctx=4096)
        self._google_key = _get_google_api_key()

    def _ensure_stores(self) -> None:
        if self._embedder is None:
            self._embedder = SentenceTransformerEmbeddingProvider(model_name="all-MiniLM-L6-v2")
        if self._epi_store is None:
            self._epi_store = EpisodicStoreManager(
                persist_directory=STAGE_C_STORE_DIR,
                collection_name=STAGE_C_COLLECTION,
                embedding_provider=self._embedder,
            )
        if self._sem_store is None:
            self._sem_store = SemanticStoreManager(
                config=SemanticMemoryConfig(
                    persist_directory=SEMANTIC_STORE_DIR,
                ),
                embedding_provider=self._embedder,
            )

    def get_db_counts(self) -> Tuple[int, int]:
        self._ensure_stores()
        return int(self._epi_store._collection.count()), int(self._sem_store._chroma_collection.count())

    def check_ollama_health(self) -> Tuple[bool, str]:
        try:
            r = requests.get("http://127.0.0.1:11434/api/tags", timeout=2.5)
            if r.status_code == 200:
                models = [m.get("name", "") for m in r.json().get("models", [])]
                has_gemma = any("gemma2:9b" in m for m in models)
                return has_gemma, "gemma2:9b ready" if has_gemma else f"Ollama online (models={models[:3]})"
            return False, f"HTTP {r.status_code}"
        except Exception as e:
            return False, f"Offline ({type(e).__name__})"

    def health(self) -> Dict[str, Any]:
        epi_cnt, sem_cnt = self.get_db_counts()
        ol_ok, ol_msg = self.check_ollama_health()
        return {
            "status": "ok",
            "eval_mode": True,
            "chromadb": {
                "episodic_collection": STAGE_C_COLLECTION,
                "episodic_count": epi_cnt,
                "semantic_collection": SEMANTIC_COLLECTION,
                "semantic_count": sem_cnt,
            },
            "ollama": {"available": ol_ok, "detail": ol_msg},
            "google_direct_key_configured": bool(self._google_key),
        }

    def warmup(self) -> Dict[str, Any]:
        t0 = time.perf_counter()
        epi_before, sem_before = self.get_db_counts()
        # Warm up embedder with 1 read-only vector encode
        _ = self._embedder.embed(["warmup ping"])
        ol_ok, ol_msg = self.check_ollama_health()
        ol_lat_ms = 0.0
        if ol_ok:
            t1 = time.perf_counter()
            try:
                self._ollama.generate_response(
                    system_prompt="Reply with one word: OK.",
                    user_prompt="Ping",
                    temperature=0.0,
                    max_tokens=4,
                )
                ol_lat_ms = round((time.perf_counter() - t1) * 1000.0, 1)
            except Exception as e:
                ol_ok = False
                ol_msg = str(e)[:120]
        epi_after, sem_after = self.get_db_counts()
        return {
            "warmed_up": True,
            "embedder_ready": True,
            "ollama_ready": ol_ok,
            "ollama_detail": ol_msg,
            "ollama_warmup_ms": ol_lat_ms,
            "total_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "db_delta": (epi_after - epi_before) + (sem_after - sem_before),
        }

    def _probe_top5_and_semantic(self, query: str, session_id: str) -> Tuple[List[Any], List[Any], float]:
        self._ensure_stores()
        t0 = time.perf_counter()
        top5 = self._epi_store.retrieve_episodic(
            query=query,
            top_k=5,
            filter_dict={"sample_id": session_id},
        )
        probe_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        gists = self._sem_store.retrieve_semantic(
            query=query,
            top_k=2,
            session_id=session_id,
            update_hebbian=False,  # STRICT READ-ONLY
        )
        return top5, gists, probe_ms

    @staticmethod
    def _serialize_episode(ep: Any, rank: int, kept: bool) -> Dict[str, Any]:
        return {
            "rank": rank,
            "score": round(float(getattr(ep, "similarity", getattr(ep, "similarity_score", 0.0))), 4),
            "role": getattr(ep, "role", "user"),
            "timestamp": getattr(ep, "timestamp", ""),
            "content": getattr(ep, "text", getattr(ep, "content", "")),
            "kept": kept,
        }

    @staticmethod
    def _serialize_gist(g: Any, rank: int) -> Dict[str, Any]:
        if isinstance(g, tuple) and len(g) >= 2:
            gist_obj, score_val = g[0], float(g[1])
        else:
            gist_obj = g
            score_val = float(getattr(g, "similarity", getattr(g, "similarity_score", 0.0)))
        return {
            "rank": rank,
            "score": round(score_val, 4),
            "session_id": getattr(gist_obj, "session_id", ""),
            "content": getattr(gist_obj, "content", getattr(gist_obj, "gist_text", getattr(gist_obj, "summary", ""))),
        }

    def run_query(
        self,
        query: str,
        config: str = "C5",
        session_id: str = "conv-47",
        mode: str = "live",
        preset_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        epi_before, sem_before = self.get_db_counts()
        top5, gists, probe_ms = self._probe_top5_and_semantic(query, session_id)

        scores = [round(float(getattr(ep, "similarity", getattr(ep, "similarity_score", 0.0))), 4) for ep in top5]
        s1 = scores[0] if scores else 0.0
        s5 = scores[-1] if scores else 0.0
        delta_s = round(s1 - s5, 4) if len(scores) >= 2 else 0.0

        # Determine adaptive-k Single-Pass cut on top5 (min_k = 3)
        if config == "C2":
            k_star = len(top5)
            k_final = len(top5)
        else:
            kept_eps = truncate_adaptive_k(top5, min_k=3)
            k_final = len(kept_eps)
            # Compute raw steepest-drop k_star for transparency
            if len(scores) >= 2:
                gaps = [scores[i] - scores[i + 1] for i in range(len(scores) - 1)]
                k_star = int(gaps.index(max(gaps)) + 1)
            else:
                k_star = len(scores)

        # --------------------------------------------------------------
        # REPLAY LOG MODE (Zero fabrication — exact saved benchmark logs)
        # C9 always executes LIVE (pool N=20, K_min=6, num_ctx=4096)
        # --------------------------------------------------------------
        if mode == "replay" and preset_id and config != "C9":
            presets = self.loader.get_presets()["presets"]
            pinfo = presets.get(preset_id)
            if pinfo is not None:
                if preset_id in ("P07", "P05", "P01"):
                    rec = pinfo["replay_c6"] if config == "C6" else pinfo["replay_c5"]
                    dec = rec["decision"]
                    target = rec["target_store"]
                    k_used = int(rec["episodes_count"])
                    kept_list = [self._serialize_episode(ep, i + 1, True) for i, ep in enumerate(top5[:k_used])]
                    drop_list = [self._serialize_episode(ep, i + 1 + k_used, False) for i, ep in enumerate(top5[k_used:])]
                    sem_list = [self._serialize_gist(g, i + 1) for i, g in enumerate(gists[: int(rec["semantic_gists_count"])])]
                    epi_after, sem_after = self.get_db_counts()
                    return {
                        "source_badge": "LOG REPLAY",
                        "live_warning": None,
                        "preset_id": preset_id,
                        "config": config,
                        "session_id": session_id,
                        "query": query,
                        "scores": scores,
                        "s_1": pinfo["expected_s1"],
                        "delta_s": pinfo["expected_delta_s"],
                        "zone": pinfo["expected_zone"],
                        "tier_used": 1,
                        "decision": dec,
                        "target_store": target,
                        "k_star": k_star,
                        "k_final": k_used,
                        "kept_chunks": kept_list,
                        "dropped_chunks": drop_list,
                        "semantic_gists": sem_list,
                        "matched_macro_patterns": pinfo.get("matched_macro_patterns", []),
                        "answer": rec["response"],
                        "prompt_tokens": int(rec["prompt_tokens"]),
                        "gating_tokens": 0,
                        "latency_probe_ms": probe_ms,
                        "latency_tier2_ms": 0.0,
                        "latency_gen_ms": float(rec["latency_ms"]),
                        "latency_total_ms": round(probe_ms + float(rec["latency_ms"]), 1),
                        "comparison": {
                            "c5": pinfo["replay_c5"],
                            "c6": pinfo["replay_c6"],
                        } if preset_id == "P01" else None,
                        "caveat": pinfo.get("caveat"),
                        "db_count_before": {"episodic": epi_before, "semantic": sem_before},
                        "db_count_after": {"episodic": epi_after, "semantic": sem_after},
                        "db_delta": (epi_after - epi_before) + (sem_after - sem_before),
                    }
                elif preset_id in ("STEP4_MAIN", "STEP4_MIRAGE"):
                    c5r = pinfo["c5_replay"]
                    k_used = int(c5r["k_final"])
                    kept_list = [self._serialize_episode(ep, i + 1, True) for i, ep in enumerate(top5[:k_used])]
                    drop_list = [self._serialize_episode(ep, i + 1 + k_used, False) for i, ep in enumerate(top5[k_used:])]
                    epi_after, sem_after = self.get_db_counts()
                    return {
                        "source_badge": "LOG REPLAY",
                        "live_warning": None,
                        "preset_id": preset_id,
                        "config": "C5",
                        "session_id": pinfo["session_id"],
                        "query": pinfo["query"],
                        "ground_truth": pinfo["ground_truth"],
                        "scores": scores,
                        "s_1": pinfo["s_1"],
                        "delta_s": pinfo["delta_s"],
                        "zone": pinfo["zone"],
                        "tier_used": 2,
                        "decision": c5r["decision"],
                        "target_store": "EPISODIC",
                        "k_star": k_star,
                        "k_final": k_used,
                        "kept_chunks": kept_list,
                        "dropped_chunks": drop_list,
                        "semantic_gists": [],
                        "matched_macro_patterns": [],
                        "answer": c5r["answer"],
                        "prompt_tokens": int(c5r["prompt_tokens"]),
                        "gating_tokens": int(c5r["gating_tokens"]),
                        "latency_probe_ms": probe_ms,
                        "latency_tier2_ms": 0.0,
                        "latency_gen_ms": float(c5r["latency_ms"]),
                        "latency_total_ms": round(probe_ms + float(c5r["latency_ms"]), 1),
                        "c4_reference": pinfo["c4_reference"],
                        "caveat": "Ví dụ minh họa từ Lát cắt 1 (N = 210 câu vùng Tầng 2); kết luận thống kê dựa trên toàn bộ 210 câu (C5 35,71% vs C4 21,43%, p = 0,00001).",
                        "db_count_before": {"episodic": epi_before, "semantic": sem_before},
                        "db_count_after": {"episodic": epi_after, "semantic": sem_after},
                        "db_delta": (epi_after - epi_before) + (sem_after - sem_before),
                    }

        # --------------------------------------------------------------
        # LIVE MODE (Real Dual Probe + Real Tier-2 Google Direct + Real Ollama)
        # --------------------------------------------------------------
        live_warning: Optional[str] = None
        tier_used = 1
        gating_tokens = 0
        tier2_ms = 0.0
        matched_patterns: List[str] = []

        candidate_pool: List[Any] = list(top5)
        if config == "C2":
            zone = "ALWAYS_RETRIEVE"
            decision = "RETRIEVE"
            target_store = "EPISODIC"
            k_used = len(top5)
            sem_used: List[Any] = []
        else:
            variant = LowZoneVariant.V2_MACRO_ROUTING if config == "C6" else LowZoneVariant.V1_STRICT_SKIP
            arb_client = (
                GeminiArbitratorClient(api_key=self._google_key, model_name="gemini-3.5-flash-lite")
                if self._google_key
                else None
            )
            gcfg = RetrievalGatingConfig(
                tau_low=0.44,
                tau_high=0.48,
                delta_margin=0.02,
                k_probe=5,
                min_k=3,
                variant=variant,
                enable_logging=False,
                log_file_path=None,
            )
            engine = RetrievalGatingEngine(
                episodic_store=self._epi_store,
                config=gcfg,
                arbitrator_client=arb_client,
            )
            try:
                gres = engine.evaluate(query=query, filter_dict={"sample_id": session_id}, apply_adaptive_truncation=True)
                zone = gres.zone.value
                tier_used = int(gres.tier_used)
                decision = gres.decision.value
                target_store = gres.target_store.value
                gating_tokens = int(gres.probe_tokens_in + gres.probe_tokens_out)
                tier2_ms = round(float(gres.latency_tier2_ms), 1)
                matched_patterns = list((gres.metadata or {}).get("matched_macro_patterns", []))
                if config == "C9" and target_store == "EPISODIC" and decision == "RETRIEVE":
                    pool20 = self._epi_store.retrieve_episodic(
                        query=query,
                        top_k=20,
                        filter_dict={"sample_id": session_id},
                    )
                    candidate_pool = list(pool20)
                    kept_eps_c9 = truncate_adaptive_k(candidate_pool, min_k=6)
                    k_used = len(kept_eps_c9)
                    pool_scores = [
                        float(getattr(ep, "similarity", getattr(ep, "similarity_score", 0.0)))
                        for ep in candidate_pool
                    ]
                    if len(pool_scores) >= 2:
                        pool_gaps = [pool_scores[i] - pool_scores[i + 1] for i in range(len(pool_scores) - 1)]
                        k_star = int(pool_gaps.index(max(pool_gaps)) + 1)
                    else:
                        k_star = len(pool_scores)
                else:
                    k_used = len(gres.episodes) if target_store == "EPISODIC" and decision == "RETRIEVE" else 0
                sem_used = gists[:2] if target_store == "SEMANTIC" and decision == "RETRIEVE" else []
            except Exception as e:
                live_warning = f"Tầng 2 Google Direct API lỗi/timeout ({str(e)[:120]}). Khuyến nghị bấm chuyển sang chế độ REPLAY LOG."
                epi_after, sem_after = self.get_db_counts()
                return {
                    "source_badge": "LIVE_ERROR",
                    "live_warning": live_warning,
                    "preset_id": preset_id,
                    "config": config,
                    "session_id": session_id,
                    "query": query,
                    "scores": scores,
                    "s_1": s1,
                    "delta_s": delta_s,
                    "zone": "TIER2_API_ERROR",
                    "tier_used": 2,
                    "decision": "ERROR",
                    "target_store": "NONE",
                    "k_star": k_star,
                    "k_final": 0,
                    "kept_chunks": [],
                    "dropped_chunks": [self._serialize_episode(ep, i + 1, False) for i, ep in enumerate(top5)],
                    "semantic_gists": [],
                    "matched_macro_patterns": [],
                    "answer": "",
                    "prompt_tokens": 0,
                    "gating_tokens": 0,
                    "latency_probe_ms": probe_ms,
                    "latency_tier2_ms": 0.0,
                    "latency_gen_ms": 0.0,
                    "latency_total_ms": probe_ms,
                    "db_count_before": {"episodic": epi_before, "semantic": sem_before},
                    "db_count_after": {"episodic": epi_after, "semantic": sem_after},
                    "db_delta": (epi_after - epi_before) + (sem_after - sem_before),
                }

        kept_list = [self._serialize_episode(ep, i + 1, True) for i, ep in enumerate(candidate_pool[:k_used])]
        drop_list = [self._serialize_episode(ep, i + 1 + k_used, False) for i, ep in enumerate(candidate_pool[k_used:])]
        sem_list = [self._serialize_gist(g, i + 1) for i, g in enumerate(sem_used)]

        # Build prompt context & invoke Ollama gemma2:9b
        ctx_parts: List[str] = []
        if kept_list:
            ctx_parts.append("[EPISODIC MEMORY]\n" + "\n".join(f"- ({c['timestamp']}) {c['role']}: {c['content']}" for c in kept_list))
        if sem_list:
            ctx_parts.append("[SEMANTIC MEMORY GISTS]\n" + "\n".join(f"- {g['content']}" for g in sem_list))
        user_prompt = (("\n\n".join(ctx_parts) + "\n\n") if ctx_parts else "") + f"Question: {query}\nAnswer:"

        gen_ms = 0.0
        prompt_tokens = 0
        answer = ""
        ol_ok, ol_msg = self.check_ollama_health()
        if ol_ok:
            t_gen = time.perf_counter()
            try:
                gen_client = self._ollama_c9 if config == "C9" else self._ollama
                resp = gen_client.generate_response(
                    system_prompt=SYSTEM_PROMPT_EN,
                    user_prompt=user_prompt,
                    temperature=0.0,
                    max_tokens=256,
                )
                gen_ms = round((time.perf_counter() - t_gen) * 1000.0, 1)
                if isinstance(resp, tuple):
                    answer = str(resp[0]).strip()
                    prompt_tokens = int(resp[1]) if len(resp) > 1 else max(1, len(user_prompt) // 4)
                else:
                    answer = str(resp).strip()
                    prompt_tokens = max(1, len(user_prompt) // 4)
            except Exception as e:
                live_warning = f"Ollama generate lỗi ({str(e)[:120]}). Có thể bật REPLAY LOG dự phòng."
        else:
            live_warning = f"Ollama chưa chạy ({ol_msg}) — Dual Probe & Gating đã chạy LIVE thật; bật Ollama hoặc chuyển REPLAY LOG để xem câu trả lời."

        # Attach reference comparisons for Step 4 & P01 presets
        c4_ref = None
        comp_p01 = None
        caveat = None
        ground_truth = None
        if preset_id:
            pinfo = self.loader.get_presets()["presets"].get(preset_id)
            if pinfo:
                c4_ref = pinfo.get("c4_reference")
                ground_truth = pinfo.get("ground_truth")
                caveat = pinfo.get("caveat")
                if preset_id == "P01":
                    comp_p01 = {"c5": pinfo["replay_c5"], "c6": pinfo["replay_c6"]}
                elif preset_id in ("STEP4_MAIN", "STEP4_MIRAGE"):
                    caveat = "Ví dụ minh họa từ Lát cắt 1 (N = 210 câu vùng Tầng 2); kết luận thống kê dựa trên toàn bộ 210 câu (C5 35,71% vs C4 21,43%, p = 0,00001)."

        epi_after, sem_after = self.get_db_counts()
        return {
            "source_badge": "LIVE",
            "live_warning": live_warning,
            "preset_id": preset_id,
            "config": config,
            "session_id": session_id,
            "query": query,
            "ground_truth": ground_truth,
            "scores": scores,
            "s_1": s1,
            "delta_s": delta_s,
            "zone": zone,
            "tier_used": tier_used,
            "decision": decision,
            "target_store": target_store,
            "k_star": k_star,
            "k_final": k_used,
            "kept_chunks": kept_list,
            "dropped_chunks": drop_list,
            "semantic_gists": sem_list,
            "matched_macro_patterns": matched_patterns,
            "answer": answer,
            "prompt_tokens": prompt_tokens,
            "gating_tokens": gating_tokens,
            "latency_probe_ms": probe_ms,
            "latency_tier2_ms": tier2_ms,
            "latency_gen_ms": gen_ms,
            "latency_total_ms": round(probe_ms + tier2_ms + gen_ms, 1),
            "c4_reference": c4_ref,
            "comparison": comp_p01,
            "caveat": caveat,
            "db_count_before": {"episodic": epi_before, "semantic": sem_before},
            "db_count_after": {"episodic": epi_after, "semantic": sem_after},
            "db_delta": (epi_after - epi_before) + (sem_after - sem_before),
        }
