"""
Ứng dụng Demo Cục Bộ Báo Cáo Tiểu Luận Chuyên Ngành (HCMUTE)
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
Tác giả: Phạm Quốc Long (MSSV: 22110366) — GVHD: ThS. Đoàn Minh Trí

Nguyên tắc an toàn & toàn vẹn dữ liệu:
  - Chỉ đọc (eval_mode = True): TUYỆT ĐỐI không gọi write_event, consolidate_session,
    apply_time_decay, prune_decayed, hay update_hebbian=True.
  - Không ghi log đè lên dữ liệu thí nghiệm (enable_logging = False).
  - Không chỉnh sửa bất kỳ module lõi hoặc tệp log/ChromaDB gốc nào.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import pandas as pd
import streamlit as st

from dual_memory_agent import MAX_PROMPT_BUDGET_TOKENS, MockLLMGeneratorClient, OllamaGeneratorClient
from episodic_memory import EpisodicStoreManager, RetrievedEpisode, SentenceTransformerEmbeddingProvider
from retrieval_gating import (
    GateDecision,
    GatingZone,
    GeminiArbitratorClient,
    LowZoneVariant,
    MockArbitratorClient,
    RetrievalGatingConfig,
    RetrievalGatingEngine,
    TargetMemoryStore,
    truncate_adaptive_k,
)
from semantic_memory import SemanticGist, SemanticMemoryConfig, SemanticStoreManager


# ---------------------------------------------------------------------------
# Constants & Page Configuration
# ---------------------------------------------------------------------------

DEV_STORE_DIR = os.path.join("data", "benchmark_dev_store")
DEV_COLLECTION = "dev_episodic_traces"
SEM_STORE_DIR = os.path.join("data", "benchmark_semantic_store")

CUT1_FILES = [
    os.path.join("data", "stage_c_run1_results.jsonl"),
    os.path.join("data", "stage_c_run2_results.jsonl"),
    os.path.join("data", "stage_c_c9_cut1_results.jsonl"),
]
CUT2_FILE = os.path.join("data", "stage_c_cut2_results.jsonl")

FROZEN_TAU_LOW = 0.44
FROZEN_TAU_HIGH = 0.48
FROZEN_DELTA_MARGIN = 0.02
FROZEN_K_PROBE = 5
FROZEN_TOP_K_SEMANTIC = 2

SYSTEM_PROMPT_EN = (
    "You are an AI assistant with access to conversational long-term memory. "
    "Answer the user's question accurately and concisely based on the provided context. "
    "Always respond strictly in English. "
    "If the context does not contain the answer, or if the question has a false premise, "
    "state clearly that it is not mentioned."
)

SAMPLE_QUERIES = [
    {
        "label": "1. HIGH_CONFIDENCE (Tầng 1)",
        "hint": "Sự kiện rõ ràng trên Dev (conv-30): s_1 >= 0,48 và Δs >= 0,02 -> RETRIEVE thẳng, 0 gating tokens.",
        "query": "What kind of flooring is Jon looking for in his dance studio?",
    },
    {
        "label": "2. LOW_CONFIDENCE (V1 SKIP)",
        "hint": "Tri thức phổ thông ngoài kho ký ức: s_1 <= 0,44 -> SKIP (0 chunks, 0 gating tokens).",
        "query": "What is the capital city of France and what is it famous for?",
    },
    {
        "label": "3. V2 Macro-Intent -> SEMANTIC",
        "hint": "Khớp từ khóa recap/summarize và s_1 <= 0,44: C6 chuyển sang SEMANTIC (2 gists), C5/C9 sẽ SKIP.",
        "query": "Can you give a quick recap and summarize everything we discussed?",
    },
    {
        "label": "4. MIRAGE / AMBIGUOUS (Tầng 2 TA-ARE)",
        "hint": "Ca Magnitude Mirage thật trên Dev (conv-30): s_1 = 0,5127 >= 0,48 nhưng Δs = 0,0178 < 0,02 -> Tầng 2 TA-ARE.",
        "query": "What does Gina say to Jon about the grand opening?",
    },
]

CURATED_REPLAY_SCENARIOS = [
    {
        "title": "Kịch bản 1 — Lost in the Middle (Cut 2 OOD): longmem_118b2229",
        "dataset": "Lát cắt 2 OOD (400 câu LongMemEval)",
        "uid": "longmem_118b2229",
        "summary": "C1 (Full-Context) nhồi 3.283 prompt tokens nhưng mất thông tin giữa ngữ cảnh nên trả lời sai; C5 giữ 3 đoạn (1.200 tokens) trả lời chính xác 45 minutes.",
    },
    {
        "title": "Kịch bản 2 — Tầng 2 TA-ARE cứu Recall (Cut 1): conv-41_qa_0072_cat4",
        "dataset": "Lát cắt 1 (1.782 câu LoCoMo + LongMemEval)",
        "uid": "conv-41_qa_0072_cat4",
        "summary": "Độ tương đồng s_1 = 0,4706 rơi vào vùng giao thoa [0,44; 0,48). Ngưỡng đơn C4 (0,48) ép SKIP và sai, còn C5 chuyển qua Trọng tài Tầng 2 TA-ARE phán YES và cứu đúng câu trả lời.",
    },
    {
        "title": "Kịch bản 3 — Đánh đổi Pareto C5 vs C9 (Cut 1): conv-41_qa_0015_cat1",
        "dataset": "Lát cắt 1 (1.782 câu LoCoMo + LongMemEval)",
        "uid": "conv-41_qa_0015_cat1",
        "summary": "C5 (K_min=3) chỉ giữ 3 đoạn (265 prompt tokens) nên thiếu bằng chứng và trả lời sai; C9 (N=20, K_min=6) mở rộng lên 6 đoạn (459 tokens) trả lời chính xác.",
    },
    {
        "title": "Kịch bản 4 — Phân tích ca lỗi False Negative (Cut 1): longmem_38146c39",
        "dataset": "Lát cắt 1 (1.782 câu LoCoMo + LongMemEval)",
        "uid": "longmem_38146c39",
        "summary": "Câu hỏi sở thích cá nhân ẩn dưới dạng xin lời khuyên nấu ăn (s_1 = 0,4440). Dưới No-Document Probe, Tầng 2 TA-ARE phán SKIP sai (tiêu tốn 351 gating tokens, Judge NO).",
    },
]


def _apply_minimal_light_css() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #FFFFFF;
            color: #111827;
        }
        [data-testid="stSidebar"] {
            background-color: #F8F9FA;
            border-right: 1px solid #E5E7EB;
        }
        .academic-header {
            border-bottom: 2px solid #111827;
            padding-bottom: 0.55rem;
            margin-bottom: 1rem;
        }
        .academic-title {
            font-size: 1.45rem;
            font-weight: 700;
            color: #111827;
            margin: 0;
        }
        .academic-subtitle {
            font-size: 0.92rem;
            color: #4B5563;
            margin-top: 0.25rem;
        }
        .card-box {
            background-color: #FFFFFF;
            border: 1px solid #D1D5DB;
            border-radius: 4px;
            padding: 0.85rem 1rem;
            margin-bottom: 0.75rem;
        }
        .card-title {
            font-size: 0.88rem;
            font-weight: 700;
            color: #374151;
            text-transform: uppercase;
            letter-spacing: 0.02em;
            margin-bottom: 0.45rem;
        }
        .pill {
            display: inline-block;
            padding: 0.15rem 0.5rem;
            font-size: 0.78rem;
            font-weight: 600;
            border-radius: 3px;
            border: 1px solid #9CA3AF;
            background-color: #F9FAFB;
            color: #111827;
        }
        .pill-pass {
            border-color: #166534;
            background-color: #F0FDF4;
            color: #166534;
        }
        .pill-fail {
            border-color: #991B1B;
            background-color: #FEF2F2;
            color: #991B1B;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Read-Only Store & Benchmark Log Loaders
# ---------------------------------------------------------------------------

@st.cache_resource(show_spinner="Đang nạp kho Dev (788 traces) & Semantic (43 gists) ở chế độ chỉ đọc...")
def load_readonly_stores() -> Tuple[SentenceTransformerEmbeddingProvider, EpisodicStoreManager, SemanticStoreManager]:
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    episodic_store = EpisodicStoreManager(
        persist_directory=DEV_STORE_DIR,
        collection_name=DEV_COLLECTION,
        backend="chroma",
        embedding_provider=embedder,
    )
    sem_cfg = SemanticMemoryConfig(
        persist_directory=SEM_STORE_DIR,
        enable_logging=False,
    )
    semantic_store = SemanticStoreManager(
        config=sem_cfg,
        embedding_provider=embedder,
    )
    return embedder, episodic_store, semantic_store


@st.cache_data(show_spinner="Đang nạp tệp log thực nghiệm Lát cắt 1 & Lát cắt 2 OOD...")
def load_benchmark_replay_logs() -> Dict[str, Dict[str, Dict[str, Dict[str, Any]]]]:
    """
    Trả về dict:
      logs[dataset_label][uid][config_name] = record_dict
    """
    cut1: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for path in CUT1_FILES:
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                rec = json.loads(line)
                uid = str(rec.get("uid", ""))
                cfg = str(rec.get("config", ""))
                if uid and cfg:
                    cut1.setdefault(uid, {})[cfg] = rec

    cut2: Dict[str, Dict[str, Dict[str, Any]]] = {}
    if os.path.exists(CUT2_FILE):
        with open(CUT2_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                rec = json.loads(line)
                uid = str(rec.get("uid", ""))
                cfg = str(rec.get("config", ""))
                if uid and cfg:
                    cut2.setdefault(uid, {})[cfg] = rec

    return {
        "Lát cắt 1 (1.782 câu LoCoMo + LongMemEval)": cut1,
        "Lát cắt 2 OOD (400 câu LongMemEval)": cut2,
    }


@st.cache_data(show_spinner="Đang nạp bảng tổng hợp Lát cắt 1 (C1–C6 & C9)...")
def load_cut1_summary_table() -> List[Dict[str, Any]]:
    path = os.path.join("data", "stage_c_c9_cut1_summary.json")
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    m = data.get("metrics_all_configs", {})
    cfg_labels = [
        ("C1_FULL_CONTEXT", "C1 (Full-Context)"),
        ("C2_ALWAYS_RETRIEVE_TOP_K", "C2 (Always Top-5)"),
        ("C3_ALWAYS_RETRIEVE_SCORE_CUTOFF", "C3 (Cutoff α=0,85)"),
        ("C4_SINGLE_THRESHOLD", "C4 (Threshold 0,48)"),
        ("C5_PROPOSED_V1_STRICT", "C5 (V1 Strict, K_min=3)"),
        ("C6_PROPOSED_V2_MACRO", "C6 (V2 Macro, K_min=3)"),
        ("C9_PROPOSED_V3_KMIN6", "C9 (V3 Single-pass, K_min=6)"),
    ]
    accepted_boot_c1_c6 = {
        "C1_FULL_CONTEXT": ("30.51 ± 0.96", "[28.75; 32.47]"),
        "C2_ALWAYS_RETRIEVE_TOP_K": ("40.43 ± 1.66", "[37.62; 43.99]"),
        "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF": ("38.79 ± 1.40", "[36.39; 41.65]"),
        "C4_SINGLE_THRESHOLD": ("38.36 ± 1.27", "[36.04; 40.85]"),
        "C5_PROPOSED_V1_STRICT": ("36.64 ± 1.61", "[33.77; 39.92]"),
        "C6_PROPOSED_V2_MACRO": ("36.71 ± 1.58", "[34.10; 40.07]"),
    }
    rows: List[Dict[str, Any]] = []
    for key, label in cfg_labels:
        r = m.get(key)
        if not r:
            continue
        boot_mean_std, boot_ci = accepted_boot_c1_c6.get(
            key,
            (
                f"{r['bootstrap_acc_mean']:.2f} ± {r['bootstrap_acc_std']:.2f}",
                f"[{r['bootstrap_acc_ci_low']:.2f}; {r['bootstrap_acc_ci_high']:.2f}]",
            ),
        )
        rows.append(
            {
                "Cấu hình": label,
                "Bootstrap Acc (%)": boot_mean_std,
                "95% CI": boot_ci,
                "Direct Acc (%)": f"{r['direct_acc_pct']:.2f}",
                "Token F1": f"{r['direct_f1']:.4f}",
                "Prompt Tok": round(r["avg_prompt_tokens"], 1),
                "Gating Tok": round(r["avg_gating_tokens"], 1),
                "Tổng (P+G)": round(r["avg_prompt_plus_gating_tokens"], 1),
                "Acc/100 Prompt": round(r["acc_per_100_prompt_tokens"], 2),
                "Acc/100 Total": round(r["acc_per_100_total_tokens"], 2),
                "Độ trễ (ms)": round(r["avg_turn_latency_ms"], 1),
            }
        )
    return rows


# ---------------------------------------------------------------------------
# Tab 1 Core Execution Logic (Read-Only, Mirrors Production Architecture V3)
# ---------------------------------------------------------------------------

@dataclass
class XRayRunOutput:
    config_label: str
    answer: str
    s_1: float
    s_5: float
    delta_s: float
    zone: str
    tier_used: int
    decision: str
    target_store: str
    chunks_kept: int
    gists_kept: int
    prompt_tokens: int
    gating_tokens: int
    total_tokens: int
    latency_gating_ms: float
    latency_gen_ms: float
    latency_total_ms: float
    top5_probe: List[RetrievedEpisode]
    kept_episodes: List[RetrievedEpisode]
    kept_gists: List[Tuple[SemanticGist, float]]
    arbitrator_output: Optional[str]
    fallback_notices: List[str]
    is_mock_used: bool


def _build_prompt(episodes: List[RetrievedEpisode], gists: List[Tuple[SemanticGist, float]], query: str) -> Tuple[str, str]:
    context_blocks: List[str] = []
    if gists:
        gist_texts = [f"- [General Knowledge] {g.content}" for g, _ in gists]
        context_blocks.append("### LONG-TERM SUMMARY CONTEXT:\n" + "\n".join(gist_texts))
    if episodes:
        ep_texts = [f"- [Memory Date: {ep.timestamp}] {ep.role.upper()}: {ep.content}" for ep in episodes]
        context_blocks.append("### RETRIEVED MEMORY SEGMENTS:\n" + "\n".join(ep_texts))

    joined = "\n\n".join(b for b in context_blocks if b.strip())
    max_chars = MAX_PROMPT_BUDGET_TOKENS * 4
    if len(joined) // 4 > MAX_PROMPT_BUDGET_TOKENS:
        joined = joined[-max_chars:]
    user_prompt = f"Reference Context:\n{joined}\n\nQuestion: {query}\nAnswer:"
    return SYSTEM_PROMPT_EN, user_prompt


def _generate_with_safe_fallback(
    sys_prompt: str,
    user_prompt: str,
    num_ctx: int,
    live_mode: bool,
    kept_episodes: List[RetrievedEpisode],
    kept_gists: List[Tuple[SemanticGist, float]],
    decision: GateDecision,
) -> Tuple[str, int, int, float, bool, Optional[str]]:
    if live_mode:
        try:
            gen = OllamaGeneratorClient(
                model="gemma2:9b",
                default_num_ctx=num_ctx,
                max_retries=1,
                timeout_sec=25.0,
            )
            ans, tok_in, tok_out, lat_ms = gen.generate_response(
                system_prompt=sys_prompt,
                user_prompt=user_prompt,
                max_tokens=512,
                temperature=0.0,
            )
            return ans, tok_in, tok_out, lat_ms, False, None
        except Exception as exc:
            notice = f"Ollama cục bộ chưa sẵn sàng ({type(exc).__name__}); chuyển sang Mock Generator dự phòng."
    else:
        notice = None

    mock_gen = MockLLMGeneratorClient()
    _, tok_in, tok_out, lat_ms = mock_gen.generate_response(
        system_prompt=sys_prompt,
        user_prompt=user_prompt,
        max_tokens=512,
        temperature=0.0,
    )
    if decision == GateDecision.SKIP:
        ans = (
            "[Chế độ Dự phòng — Mock Generator] Truy vấn nhận quyết định SKIP (0 đoạn ngữ cảnh nạp vào prompt; "
            f"chi phí dự kiến {tok_in} prompt tokens)."
        )
    elif kept_gists:
        preview = kept_gists[0][0].content[:160]
        ans = (
            f"[Chế độ Dự phòng — Mock Generator] Truy xuất {len(kept_gists)} Semantic Gist(s) "
            f"(~{tok_in} prompt tokens). Đoạn tóm tắt đầu: \"{preview}...\""
        )
    else:
        preview = kept_episodes[0].content[:160] if kept_episodes else ""
        ans = (
            f"[Chế độ Dự phòng — Mock Generator] Truy xuất {len(kept_episodes)} Episodic chunk(s) "
            f"(~{tok_in} prompt tokens). Đoạn top-1: \"{preview}...\""
        )
    return ans, tok_in, tok_out, lat_ms, True, notice


def run_single_config_xray(
    query: str,
    config_choice: str,
    live_mode: bool,
    episodic_store: EpisodicStoreManager,
    semantic_store: SemanticStoreManager,
) -> XRayRunOutput:
    """Chạy 1 lượt Gating + Retrieval + Generation hoàn toàn chỉ đọc (eval_mode = True)."""
    notices: List[str] = []
    probe_5 = episodic_store.retrieve_episodic(query=query, top_k=FROZEN_K_PROBE, filter_dict=None)
    s_1 = float(probe_5[0].similarity) if probe_5 else 0.0
    s_5 = float(probe_5[-1].similarity) if probe_5 else 0.0
    delta_s = float(s_1 - s_5)

    # Cấu hình đối chứng C2 (Always-Retrieve Top-5)
    if config_choice == "C2":
        t0 = time.perf_counter()
        kept_eps = list(probe_5)
        lat_gate_ms = (time.perf_counter() - t0) * 1000.0
        sys_p, usr_p = _build_prompt(kept_eps, [], query)
        ans, tok_in, tok_out, lat_gen_ms, is_mock, gen_notice = _generate_with_safe_fallback(
            sys_p, usr_p, num_ctx=2048, live_mode=live_mode,
            kept_episodes=kept_eps, kept_gists=[], decision=GateDecision.RETRIEVE,
        )
        if gen_notice:
            notices.append(gen_notice)
        return XRayRunOutput(
            config_label="C2 (Always Top-5)",
            answer=ans,
            s_1=s_1,
            s_5=s_5,
            delta_s=delta_s,
            zone="ALWAYS_RETRIEVE",
            tier_used=1,
            decision="RETRIEVE",
            target_store="EPISODIC",
            chunks_kept=len(kept_eps),
            gists_kept=0,
            prompt_tokens=tok_in,
            gating_tokens=0,
            total_tokens=tok_in,
            latency_gating_ms=lat_gate_ms,
            latency_gen_ms=lat_gen_ms,
            latency_total_ms=lat_gate_ms + lat_gen_ms,
            top5_probe=probe_5,
            kept_episodes=kept_eps,
            kept_gists=[],
            arbitrator_output=None,
            fallback_notices=notices,
            is_mock_used=is_mock,
        )

    variant = LowZoneVariant.V2_MACRO_ROUTING if config_choice == "C6" else LowZoneVariant.V1_STRICT_SKIP
    min_k = 6 if config_choice == "C9" else 3
    pool_n = 20 if config_choice == "C9" else 5
    num_ctx = 4096 if config_choice == "C9" else 2048

    gating_cfg = RetrievalGatingConfig(
        tau_low=FROZEN_TAU_LOW,
        tau_high=FROZEN_TAU_HIGH,
        delta_margin=FROZEN_DELTA_MARGIN,
        k_probe=FROZEN_K_PROBE,
        min_k=min_k,
        variant=variant,
        enable_logging=False,
    )

    if live_mode:
        arbitrator: Any = GeminiArbitratorClient()
    else:
        arbitrator = MockArbitratorClient(default_response="YES", latency_sim_ms=12.0)

    engine = RetrievalGatingEngine(
        episodic_store=episodic_store,
        config=gating_cfg,
        arbitrator_client=arbitrator,
    )

    mock_arb_used = not live_mode
    try:
        gating_res = engine.evaluate(query=query, filter_dict=None, apply_adaptive_truncation=False)
    except Exception as exc:
        notices.append(f"Gemini Arbitrator Tầng 2 không khả dụng ({type(exc).__name__}); chuyển sang Mock Arbitrator dự phòng.")
        mock_arb_used = True
        engine = RetrievalGatingEngine(
            episodic_store=episodic_store,
            config=gating_cfg,
            arbitrator_client=MockArbitratorClient(default_response="YES", latency_sim_ms=12.0),
        )
        gating_res = engine.evaluate(query=query, filter_dict=None, apply_adaptive_truncation=False)

    kept_eps: List[RetrievedEpisode] = []
    kept_gists: List[Tuple[SemanticGist, float]] = []

    if gating_res.decision == GateDecision.RETRIEVE:
        if gating_res.target_store == TargetMemoryStore.EPISODIC:
            pool = (
                episodic_store.retrieve_episodic(query=query, top_k=pool_n, filter_dict=None)
                if pool_n > FROZEN_K_PROBE
                else list(probe_5)
            )
            kept_eps = truncate_adaptive_k(pool, min_k=min_k)
        elif gating_res.target_store == TargetMemoryStore.SEMANTIC:
            # TUYỆT ĐỐI CHỈ ĐỌC: update_hebbian=False
            kept_gists = semantic_store.retrieve_semantic(
                query=query,
                top_k=FROZEN_TOP_K_SEMANTIC,
                session_id=None,
                update_hebbian=False,
            )

    sys_p, usr_p = _build_prompt(kept_eps, kept_gists, query)
    ans, tok_in, tok_out, lat_gen_ms, mock_gen_used, gen_notice = _generate_with_safe_fallback(
        sys_p, usr_p, num_ctx=num_ctx, live_mode=live_mode,
        kept_episodes=kept_eps, kept_gists=kept_gists, decision=gating_res.decision,
    )
    if gen_notice:
        notices.append(gen_notice)

    gating_tokens = int(gating_res.probe_tokens_in + gating_res.probe_tokens_out)
    label_map = {
        "C5": "C5 (V1 Strict SKIP, K_min=3)",
        "C6": "C6 (V2 Macro-Intent, K_min=3)",
        "C9": "C9 (V3 Single-pass, K_min=6, N=20)",
    }
    return XRayRunOutput(
        config_label=label_map[config_choice],
        answer=ans,
        s_1=s_1,
        s_5=s_5,
        delta_s=delta_s,
        zone=gating_res.zone.value,
        tier_used=int(gating_res.tier_used),
        decision=gating_res.decision.value,
        target_store=gating_res.target_store.value,
        chunks_kept=len(kept_eps),
        gists_kept=len(kept_gists),
        prompt_tokens=tok_in,
        gating_tokens=gating_tokens,
        total_tokens=tok_in + gating_tokens,
        latency_gating_ms=float(gating_res.latency_total_ms),
        latency_gen_ms=float(lat_gen_ms),
        latency_total_ms=float(gating_res.latency_total_ms + lat_gen_ms),
        top5_probe=probe_5,
        kept_episodes=kept_eps,
        kept_gists=kept_gists,
        arbitrator_output=gating_res.arbitrator_output,
        fallback_notices=notices,
        is_mock_used=(mock_arb_used or mock_gen_used),
    )


# ---------------------------------------------------------------------------
# UI Rendering Helpers
# ---------------------------------------------------------------------------

def _render_judge_badge(judge_val: str) -> str:
    j = str(judge_val or "").strip().upper()
    if j == "YES":
        return '<span class="pill pill-pass">Judge: YES</span>'
    if j == "NO":
        return '<span class="pill pill-fail">Judge: NO</span>'
    return f'<span class="pill">Judge: {j or "—"}</span>'


def render_tab1_live_xray(episodic_store: EpisodicStoreManager, semantic_store: SemanticStoreManager) -> None:
    st.subheader("Tab 1: Live Gating X-Ray (Soi trực tiếp từng lượt hỏi đáp)")
    st.caption(
        "Kết nối chỉ đọc (`eval_mode = True`) tới kho Dev `data/benchmark_dev_store` (788 traces) và "
        "`data/benchmark_semantic_store` (43 gists) với tham số đóng băng: τ_low = 0,44 | τ_high = 0,48 | δ_margin = 0,02 | k_probe = 5."
    )

    with st.sidebar:
        st.markdown("### Cấu hình điều khiển Tab 1")
        cfg_map = {
            "C5 (V1 Strict SKIP, K_min=3)": "C5",
            "C6 (V2 Macro-Intent, K_min=3)": "C6",
            "C9 (V3 Single-pass, K_min=6, N=20)": "C9",
        }
        cfg_display = st.radio("Cấu hình chính:", list(cfg_map.keys()), index=0)
        cfg_code = cfg_map[cfg_display]

        compare_c2 = st.checkbox("So sánh song song với C2 (Always Top-5)", value=True)

        mode_opt = st.radio(
            "Chế độ chạy (Phòng bảo vệ):",
            [
                "Chế độ Dự phòng (Tầng 1 Dual Probe thật + Mock Generator)",
                "Chạy Live (Ollama gemma2:9b + Gemini API)",
            ],
            index=0,
        )
        live_mode = mode_opt.startswith("Chạy Live")

        st.markdown("---")
        st.markdown(
            f"**Trạng thái kho (Chỉ đọc):**\n"
            f"- Episodic traces: `{episodic_store.count()}`\n"
            f"- Semantic gists: `{len(semantic_store._gists)}`\n"
            f"- `eval_mode = True` (Khóa ghi ChromaDB)"
        )

    if "query_input" not in st.session_state:
        st.session_state["query_input"] = SAMPLE_QUERIES[0]["query"]
    if "trigger_run" not in st.session_state:
        st.session_state["trigger_run"] = False

    st.markdown("**4 Câu hỏi mẫu đại diện 4 nhánh Kiến trúc V3:**")
    btn_cols = st.columns(4)
    for idx, item in enumerate(SAMPLE_QUERIES):
        with btn_cols[idx]:
            if st.button(item["label"], key=f"sample_btn_{idx}", use_container_width=True, help=item["hint"]):
                st.session_state["query_input"] = item["query"]
                st.session_state["trigger_run"] = True

    with st.form(key="query_form", clear_on_submit=False):
        q_col, run_col = st.columns([5, 1])
        with q_col:
            user_query = st.text_input(
                "Câu hỏi kiểm tra (có thể chọn mẫu ở trên hoặc tự nhập câu hỏi bất kỳ):",
                key="query_input",
            )
        with run_col:
            st.markdown("<div style='height: 1.72rem;'></div>", unsafe_allow_html=True)
            submitted = st.form_submit_button("Chạy truy vấn", use_container_width=True)

    should_run = submitted or st.session_state.pop("trigger_run", False)

    if not should_run and "last_xray_result" not in st.session_state:
        st.info("Chọn một trong 4 nút câu hỏi mẫu hoặc nhập câu hỏi rồi nhấn **Chạy truy vấn** để xem X-Ray.")
        return

    if should_run and user_query.strip():
        with st.spinner("Đang thực thi Dual Probe & Gating Engine (eval_mode = True)..."):
            res_main = run_single_config_xray(
                query=user_query.strip(),
                config_choice=cfg_code,
                live_mode=live_mode,
                episodic_store=episodic_store,
                semantic_store=semantic_store,
            )
            res_c2 = (
                run_single_config_xray(
                    query=user_query.strip(),
                    config_choice="C2",
                    live_mode=live_mode,
                    episodic_store=episodic_store,
                    semantic_store=semantic_store,
                )
                if compare_c2
                else None
            )
        st.session_state["last_xray_result"] = (user_query.strip(), res_main, res_c2)

    if "last_xray_result" not in st.session_state:
        return

    active_query, res_main, res_c2 = st.session_state["last_xray_result"]

    all_notices = list(dict.fromkeys(res_main.fallback_notices + (res_c2.fallback_notices if res_c2 else [])))
    for n in all_notices:
        st.warning(n)

    left_col, right_col = st.columns([1.05, 1.15], gap="large")

    with left_col:
        st.markdown(f"#### Câu trả lời của {res_main.config_label}")
        st.markdown(
            f'<div class="card-box">'
            f'<div class="card-title">Truy vấn: {active_query}</div>'
            f'<p style="margin:0; line-height:1.5;">{res_main.answer}</p>'
            f'</div>',
            unsafe_allow_html=True,
        )

        if res_c2 is not None:
            st.markdown("#### Đối chiếu song song: C2 (Always Top-5)")
            st.markdown(
                f'<div class="card-box">'
                f'<div class="card-title">C2 Always-Retrieve Top-5 (0 Gating tokens)</div>'
                f'<p style="margin:0; line-height:1.5;">{res_c2.answer}</p>'
                f'</div>',
                unsafe_allow_html=True,
            )

    with right_col:
        st.markdown("#### Gating X-Ray Panel")
        signal_rows = [
            {"Chỉ số X-Ray": "s_1 (Độ tương đồng cao nhất)", "Giá trị": f"{res_main.s_1:.4f}"},
            {"Chỉ số X-Ray": "s_5 (Độ tương đồng hạng 5)", "Giá trị": f"{res_main.s_5:.4f}"},
            {"Chỉ số X-Ray": "Δs = s_1 - s_5 (Score Gap)", "Giá trị": f"{res_main.delta_s:.4f}"},
            {"Chỉ số X-Ray": "Miền phân định (Zone)", "Giá trị": res_main.zone},
            {
                "Chỉ số X-Ray": "Tầng quyết định (Tier)",
                "Giá trị": f"Tier {res_main.tier_used}" + (" (TA-ARE Arbitrator)" if res_main.tier_used == 2 else " (Rule-Based Probe)"),
            },
            {"Chỉ số X-Ray": "Quyết định cuối (Decision)", "Giá trị": res_main.decision},
            {"Chỉ số X-Ray": "Kho đích (Target Store)", "Giá trị": res_main.target_store},
        ]
        if res_main.arbitrator_output is not None:
            signal_rows.append({"Chỉ số X-Ray": "Phán quyết TA-ARE Tầng 2", "Giá trị": res_main.arbitrator_output})

        st.dataframe(pd.DataFrame(signal_rows), use_container_width=True, hide_index=True)

        st.markdown("#### Bảng tài nguyên & Hiệu quả tiết kiệm Token")
        res_rows = [
            {
                "Cấu hình": res_main.config_label,
                "Episodic / Semantic": f"{res_main.chunks_kept} / {res_main.gists_kept}",
                "Prompt Tok": res_main.prompt_tokens,
                "Gating Tok": res_main.gating_tokens,
                "Tổng (P+G)": res_main.total_tokens,
                "Độ trễ (ms)": round(res_main.latency_total_ms, 1),
                "% Tiết kiệm vs C2": "—",
            }
        ]
        if res_c2 is not None:
            saved_pct = (
                ((res_c2.total_tokens - res_main.total_tokens) / res_c2.total_tokens) * 100.0
                if res_c2.total_tokens > 0
                else 0.0
            )
            saved_prompt_pct = (
                ((res_c2.prompt_tokens - res_main.prompt_tokens) / res_c2.prompt_tokens) * 100.0
                if res_c2.prompt_tokens > 0
                else 0.0
            )
            res_rows[0]["% Tiết kiệm vs C2"] = f"{saved_pct:+.1f}% Tổng ({saved_prompt_pct:+.1f}% Prompt)"
            res_rows.append(
                {
                    "Cấu hình": res_c2.config_label,
                    "Episodic / Semantic": f"{res_c2.chunks_kept} / {res_c2.gists_kept}",
                    "Prompt Tok": res_c2.prompt_tokens,
                    "Gating Tok": 0,
                    "Tổng (P+G)": res_c2.total_tokens,
                    "Độ trễ (ms)": round(res_c2.latency_total_ms, 1),
                    "% Tiết kiệm vs C2": "Baseline (0,0%)",
                }
            )
        st.dataframe(pd.DataFrame(res_rows), use_container_width=True, hide_index=True)

        with st.expander("Chi tiết Top-5 điểm Cosine thăm dò & Ngữ cảnh thực tế đã nạp vào Prompt", expanded=False):
            st.markdown("**Top-5 ứng viên thăm dò Tầng 1 (`k_probe = 5`):**")
            probe_df = pd.DataFrame(
                [
                    {
                        "Hạng": idx + 1,
                        "Cosine": round(ep.similarity, 4),
                        "Sample / Session": ep.metadata.get("sample_id", ep.session_id),
                        "Turn": ep.turn_id,
                        "Nội dung": ep.content[:180] + ("..." if len(ep.content) > 180 else ""),
                    }
                    for idx, ep in enumerate(res_main.top5_probe)
                ]
            )
            st.dataframe(probe_df, use_container_width=True, hide_index=True)

            if res_main.kept_gists:
                st.markdown(f"**Semantic Gists được định tuyến nạp vào Prompt (`top_k_semantic = {len(res_main.kept_gists)}`):**")
                for idx, (g, score) in enumerate(res_main.kept_gists, 1):
                    st.markdown(f"- **Gist #{idx}** (`{g.session_id}`, score=`{score:.4f}`, w=`{g.decay_weight:.2f}`): {g.content}")
            elif res_main.kept_episodes:
                st.markdown(f"**Episodic Chunks giữ lại sau hậu truy xuất (`k_final = {len(res_main.kept_episodes)}`):**")
                for idx, ep in enumerate(res_main.kept_episodes, 1):
                    st.markdown(f"- **Chunk #{idx}** (cosine=`{ep.similarity:.4f}`, `{ep.timestamp}`): {ep.content}")
            else:
                st.markdown("**Ngữ cảnh nạp vào Prompt:** `0 đoạn` (Truy vấn nhận quyết định `SKIP`).")


def render_tab2_benchmark_replay(logs: Dict[str, Dict[str, Dict[str, Dict[str, Any]]]]) -> None:
    st.subheader("Tab 2: Benchmark Replay (Đối chiếu log thực nghiệm thật — 100% Offline)")
    st.caption(
        "Dữ liệu đọc trực tiếp từ 4 tệp log nghiệm thu: `stage_c_run1_results.jsonl`, "
        "`stage_c_run2_results.jsonl`, `stage_c_c9_cut1_results.jsonl`, `stage_c_cut2_results.jsonl`."
    )

    browse_mode = st.radio(
        "Chế độ chọn mẫu đối chứng:",
        ["4 Kịch bản đối chứng tiêu biểu", "Tìm kiếm / Lọc tự do trong toàn bộ log"],
        horizontal=True,
    )

    selected_dataset = ""
    selected_uid = ""
    scenario_note = ""

    if browse_mode == "4 Kịch bản đối chứng tiêu biểu":
        titles = [s["title"] for s in CURATED_REPLAY_SCENARIOS]
        chosen_title = st.selectbox("Chọn kịch bản tiêu biểu:", titles, index=0)
        sc = next(s for s in CURATED_REPLAY_SCENARIOS if s["title"] == chosen_title)
        selected_dataset = sc["dataset"]
        selected_uid = sc["uid"]
        scenario_note = sc["summary"]
    else:
        f_col1, f_col2, f_col3 = st.columns([1.4, 1.0, 1.3])
        with f_col1:
            selected_dataset = st.selectbox("Chọn tập kiểm thử:", list(logs.keys()), index=0)
        ds_map = logs[selected_dataset]

        # Collect categories safely
        all_cats = sorted(
            {
                str(next(iter(cfgs.values())).get("category", "unknown"))
                for cfgs in ds_map.values()
                if cfgs
            }
        )
        with f_col2:
            chosen_cat = st.selectbox("Lọc Category:", ["Tất cả"] + all_cats, index=0)
        with f_col3:
            keyword = st.text_input("Tìm theo uid hoặc từ khóa câu hỏi:", value="")

        matched_uids: List[str] = []
        kw = keyword.strip().lower()
        for uid, cfgs in ds_map.items():
            if not cfgs:
                continue
            sample_rec = next(iter(cfgs.values()))
            cat_str = str(sample_rec.get("category", ""))
            q_str = str(sample_rec.get("query", ""))
            if chosen_cat != "Tất cả" and cat_str != chosen_cat:
                continue
            if kw and (kw not in uid.lower() and kw not in q_str.lower()):
                continue
            matched_uids.append(uid)

        if not matched_uids:
            st.warning("Không có mẫu nào khớp bộ lọc hiện tại.")
            return

        selected_uid = st.selectbox(
            f"Chọn uid ({len(matched_uids)} mẫu khớp):",
            matched_uids,
            index=0,
        )

    uid_records = logs.get(selected_dataset, {}).get(selected_uid, {})
    if not uid_records:
        st.error(f"Không tìm thấy dữ liệu cho uid `{selected_uid}` trong `{selected_dataset}`.")
        return

    ref_rec = uid_records.get("C5_PROPOSED_V1_STRICT") or next(iter(uid_records.values()))
    if scenario_note:
        st.info(scenario_note)

    st.markdown(
        f'<div class="card-box">'
        f'<div class="card-title">Thông tin câu hỏi | UID: {selected_uid} | Category: {ref_rec.get("category", "—")} | Tập: {selected_dataset}</div>'
        f'<p style="margin:0 0 0.45rem 0;"><strong>Câu hỏi:</strong> {ref_rec.get("query", "")}</p>'
        f'<p style="margin:0;"><strong>Ground Truth:</strong> {ref_rec.get("ground_truth", "")}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )

    cfg_order = [
        ("C1_FULL_CONTEXT", "C1 (Full-Context)"),
        ("C2_ALWAYS_RETRIEVE_TOP_K", "C2 (Always Top-5)"),
        ("C3_ALWAYS_RETRIEVE_SCORE_CUTOFF", "C3 (Relative Cutoff)"),
        ("C4_SINGLE_THRESHOLD", "C4 (Single Threshold 0,48)"),
        ("C5_PROPOSED_V1_STRICT", "C5 (V1 Strict SKIP, K_min=3)"),
        ("C6_PROPOSED_V2_MACRO", "C6 (V2 Macro-Intent, K_min=3)"),
        ("C9_PROPOSED_V3_KMIN6", "C9 (V3 Single-pass, K_min=6)"),
    ]

    summary_rows = []
    present_cfgs = []
    for cfg_key, cfg_label in cfg_order:
        if cfg_key not in uid_records:
            continue
        r = uid_records[cfg_key]
        present_cfgs.append((cfg_key, cfg_label, r))
        ptok = int(r.get("prompt_tokens", 0) or 0)
        gtok = int(r.get("gating_tokens", 0) or 0)
        ep_raw = r.get("episodes_retrieved", None)
        ep_disp = str(ep_raw) if ep_raw is not None else "—"
        s1_raw = r.get("gating_s1", None)
        s1_disp = f"{float(s1_raw):.4f}" if s1_raw is not None else "—"
        summary_rows.append(
            {
                "Cấu hình": cfg_label,
                "Quyết định Gating": r.get("gating_decision", "—"),
                "s_1": s1_disp,
                "Chunks": ep_disp,
                "Prompt Tok": ptok,
                "Gating Tok": gtok,
                "Tổng (P+G)": ptok + gtok,
                "LLM Judge": r.get("judge_decision", "—"),
            }
        )

    st.markdown("#### Bảng tổng hợp các cấu hình trên cùng câu hỏi")
    st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)

    st.markdown("#### So sánh câu trả lời thực tế theo từng cấu hình")
    cols = st.columns(2)
    for idx, (_, cfg_label, r) in enumerate(present_cfgs):
        with cols[idx % 2]:
            ptok = int(r.get("prompt_tokens", 0) or 0)
            gtok = int(r.get("gating_tokens", 0) or 0)
            badge = _render_judge_badge(r.get("judge_decision", ""))
            pred_txt = str(r.get("prediction", "") or "")
            st.markdown(
                f'<div class="card-box">'
                f'<div class="card-title">{cfg_label} &nbsp; {badge}</div>'
                f'<div style="font-size:0.83rem; color:#4B5563; margin-bottom:0.4rem;">'
                f'Gating: <strong>{r.get("gating_decision", "—")}</strong> | '
                f'Prompt: <strong>{ptok}</strong> tok | Gating: <strong>{gtok}</strong> tok | '
                f'Source: {r.get("judge_source", "—")}'
                f'</div>'
                f'<p style="margin:0; font-size:0.93rem; line-height:1.45;">{pred_txt}</p>'
                f'</div>',
                unsafe_allow_html=True,
            )


def render_tab3_rq_summary(logs: Dict[str, Dict[str, Dict[str, Dict[str, Any]]]]) -> None:
    st.subheader("Tab 3: Tổng hợp Kết quả Thực nghiệm & Bảng Ánh xạ 4 Câu hỏi Nghiên cứu (RQ1–RQ4)")
    st.caption(
        "Toàn bộ số liệu bên dưới được nạp trực tiếp từ tệp kết quả nghiệm thu (`data/stage_c_c9_cut1_summary.json` "
        "và `data/stage_c_cut2_results.jsonl`) — dùng để đối chiếu bức tranh tổng thể khi trình diễn Tab 1 & Tab 2."
    )

    st.markdown("#### 1. Bảng ánh xạ 4 Câu hỏi nghiên cứu (RQ1–RQ4) sang vị trí chứng minh trên Demo")
    st.caption("Mục đích: Liên kết trực tiếp từng câu hỏi nghiên cứu ở Mở đầu với bằng chứng định lượng, màn hình trình diễn và kết luận khoa học tương ứng.")
    rq_rows = [
        {
            "Câu hỏi nghiên cứu": "RQ1 (Chi phí vs Độ chính xác)",
            "Số liệu kiểm định cốt lõi": "C5: 36,64% ± 1,61% (12,38 Acc/100P); thắng C1 +6,06% (p < 0,001), giảm 92,3% prompt tok; thua C2 -3,76% (p < 0,001); 68,8% tiết kiệm từ cắt đoạn, 31,2% từ SKIP.",
            "Vị trí chứng minh trên Demo": "Tab 1 (Nút 1 & Nút 2, bật so sánh C2) + Tab 2 (tìm kiếm tự do Cut 1)",
            "Kết luận khoa học rút ra": "C5/C6 giữ cực Pareto tối ưu tài nguyên với đánh đổi độ chính xác có kiểm soát; mức tiết kiệm đến từ cộng hưởng Gating SKIP và cắt hậu truy xuất.",
        },
        {
            "Câu hỏi nghiên cứu": "RQ2 (Giá trị Tầng 2 & Δs)",
            "Số liệu kiểm định cốt lõi": "N = 210 câu Tầng 2 (11,78%): C5-v2 đạt 35,24% vs C4 21,43% (p = 0,00001); TA-ARE phán YES 94,29% (345,2 tok/lượt); 4/12 SKIP đúng.",
            "Vị trí chứng minh trên Demo": "Tab 1 (Nút 4 — Mirage) + Tab 2 (Kịch bản 2: conv-41_qa_0072_cat4 & Kịch bản 4: longmem_38146c39)",
            "Kết luận khoa học rút ra": "Song tín hiệu + Tầng 2 cứu recall có ý nghĩa thống kê ở vùng mơ hồ/Mirage, nhưng thiên lệch YES cao khiến hạ ngưỡng tĩnh C4 = 0,44 là đối thủ thực dụng cần cân nhắc.",
        },
        {
            "Câu hỏi nghiên cứu": "RQ3 (Tổng quát hóa OOD)",
            "Số liệu kiểm định cốt lõi": "Cut 2 (N = 400, kho 197.352 traces): lưu lượng Tầng 2 10,75% (≤ 15%); C5 Bootstrap 28,99% ngang C4 31,23% (p = 0,32843), giảm 24,5% prompt tok; C1 rớt còn 4,26%.",
            "Vị trí chứng minh trên Demo": "Tab 2 (Kịch bản 1: longmem_118b2229 & lọc Tập Lát cắt 2 OOD)",
            "Kết luận khoa học rút ra": "Bộ tham số F2 đóng băng tổng quát hóa sang dữ liệu đa phiên dài mà không cần hiệu chỉnh lại, tránh được sự sụp đổ của Full-Context.",
        },
        {
            "Câu hỏi nghiên cứu": "RQ4 (Đóng gap Accuracy)",
            "Số liệu kiểm định cốt lõi": "Dev: B1 bão hòa N = 15; B1.5 chốt K_min* = 6; B2 kết quả âm (Std = 0,000 tại th_ρ = 0,8/0,9). Test C9: 41,43% đóng gap C2 (p = 0,15422), nhưng tổng tok 547,1 (+14,8% vs C2).",
            "Vị trí chứng minh trên Demo": "Tab 1 (chuyển C5 sang C9 ở Nút 1) + Tab 2 (Kịch bản 3: conv-41_qa_0015_cat1)",
            "Kết luận khoa học rút ra": "Không thể phá vỡ trần Cat 1 (< 18%) hay vừa đạt đỉnh Accuracy vừa tiết kiệm token bằng cách chỉnh ngưỡng cắt trên nền Bi-encoder; cần Hybrid Retrieval + Reranker cho KLTN.",
        },
    ]
    st.dataframe(pd.DataFrame(rq_rows), use_container_width=True, hide_index=True)
    with st.expander("Giải thích ý nghĩa các cột — Bảng 1 (RQ1–RQ4)", expanded=False):
        st.markdown(
            "- **Câu hỏi nghiên cứu:** Bốn câu hỏi nghiên cứu cốt lõi đã đặt ra ở Phần 1 Mở đầu của báo cáo.\n"
            "- **Số liệu kiểm định cốt lõi:** Các chỉ số định lượng đã kiểm toán từ Lát cắt 1 (`N=1.782`), Lát cắt 2 (`N=400`), chuỗi thí nghiệm Dev (`B1/B1.5/B2`) và lượt kiểm chứng `C9`, kèm `p-value` Exact McNemar.\n"
            "- **Vị trí chứng minh trên Demo:** Chỉ dẫn thao tác mở nhanh ví dụ trực quan tương ứng ở Tab 1 hoặc Tab 2 ngay trong buổi bảo vệ.\n"
            "- **Kết luận khoa học rút ra:** Ý nghĩa học thuật trung thực của từng phát hiện (bao gồm cả đánh đổi chi phí token và kết quả âm)."
        )

    st.markdown("#### 2. Bảng tổng hợp nghiệm thu Lát cắt 1 (N = 1.782 — C1–C6 và C9)")
    st.caption("Mục đích: Đối chiếu toàn diện 7 cấu hình trên tập In-Domain chính thức (1.682 câu LoCoMo + 100 câu LongMemEval, dùng chung `gemma2:9b` và `PROMPT_JUDGE_V1`).")
    cut1_rows = load_cut1_summary_table()
    if cut1_rows:
        st.dataframe(pd.DataFrame(cut1_rows), use_container_width=True, hide_index=True)
        st.caption(
            "Ghi chú: Bootstrap QA Acc của C1–C6 giữ nguyên theo bảng nghiệm thu chính thức Lát cắt 1 (khớp Bảng 4.1 & 4.10 trong báo cáo); "
            "C9 tính cùng phương pháp Cluster Bootstrap (B = 1.000, seed = 42) từ `data/stage_c_c9_cut1_summary.json`."
        )
        with st.expander("Giải thích ý nghĩa từng cột — Bảng 2 (Lát cắt 1)", expanded=False):
            st.markdown(
                "- **Cấu hình:** 7 biến thể từ 4 baseline (`C1` Full-Context, `C2` Always Top-5, `C3` Score Cutoff `α=0,85`, `C4` Single Threshold `0,48`) đến 3 cấu hình đề xuất (`C5` V1 Strict `K_min=3`, `C6` V2 Macro-Routing `K_min=3`, `C9` Single-pass `N=20, K_min=6`).\n"
                "- **Bootstrap Acc (%):** Độ chính xác hỏi đáp trung bình và độ lệch chuẩn ước lượng bằng *Cluster Bootstrap* (`B=1.000` lần tái lấy mẫu theo 9 cụm hội thoại độc lập để tránh thổi phồng cỡ mẫu).\n"
                "- **95% CI:** Khoảng tin cậy 95% của Bootstrap QA Accuracy (`[Cận dưới; Cận trên]`).\n"
                "- **Direct Acc (%):** Tỷ lệ câu trả lời đúng trực tiếp (`Số câu Judge YES / 1.782`) dùng để chạy kiểm định cặp *Exact McNemar*.\n"
                "- **Token F1:** Độ trùng khớp từ mức bề mặt (*unigram overlap*) giữa câu trả lời của mô hình và Ground Truth.\n"
                "- **Prompt Tok:** Số token đầu vào trung bình gửi tới mô hình tạo sinh `gemma2:9b` mỗi lượt.\n"
                "- **Gating Tok:** Phụ phí token trung bình phát sinh do gọi Trọng tài Tầng 2 (`TA-ARE`) tính trên toàn tập (bằng `0` cho `C1–C4`).\n"
                "- **Tổng (P+G):** Tổng chi phí token đầu vào thực tế (`Prompt Tok + Gating Tok`), dùng để so sánh công bằng trên đường biên Pareto.\n"
                "- **Acc/100 Prompt:** Số điểm Accuracy thu được trên mỗi `100 Prompt Tokens` — đo hiệu quả nén ngữ cảnh đầu vào.\n"
                "- **Acc/100 Total:** Số điểm Accuracy thu được trên mỗi `100 Tổng Tokens (P+G)` — đo hiệu quả chi phí toàn hệ thống sau khi đã tính cả phụ phí Tầng 2.\n"
                "- **Độ trễ (ms):** Thời gian phản hồi trung bình mỗi lượt tính theo mili-giây (gồm Tầng 1, Tầng 2 nếu có, và thời gian sinh của `gemma2:9b`)."
            )
    else:
        st.warning("Chưa tìm thấy tệp `data/stage_c_c9_cut1_summary.json`.")

    st.markdown("#### 3. Bảng tổng hợp Lát cắt 2 OOD (N = 400 LongMemEval Factual — Tính trực tiếp từ log JSONL)")
    st.caption("Mục đích: Kiểm tra khả năng tổng quát hóa ngoài phân phối (Cross-Dataset OOD) trên 400 câu hỏi đa phiên dài (kho 197.352 traces) khi giữ nguyên 100% tham số F2 đã chốt ở Dev.")
    cut2_map = logs.get("Lát cắt 2 OOD (400 câu LongMemEval)", {})
    cut2_cfgs = [
        ("C1_FULL_CONTEXT", "C1 (Full-Context)"),
        ("C2_ALWAYS_RETRIEVE_TOP_K", "C2 (Always Top-5)"),
        ("C3_ALWAYS_RETRIEVE_SCORE_CUTOFF", "C3 (Cutoff α=0,80)"),
        ("C4_SINGLE_THRESHOLD", "C4 (Threshold 0,48)"),
        ("C5_PROPOSED_V1_STRICT", "C5 (V1 Strict, K_min=3)"),
        ("C6_PROPOSED_V2_MACRO", "C6 (V2 Macro, K_min=3)"),
    ]
    cut2_rows = []
    for cfg_key, cfg_label in cut2_cfgs:
        recs = [m[cfg_key] for m in cut2_map.values() if cfg_key in m]
        if not recs:
            continue
        n = len(recs)
        correct = sum(1 for r in recs if r.get("is_correct"))
        ptok_avg = sum(int(r.get("prompt_tokens", 0) or 0) for r in recs) / n
        gtok_avg = sum(int(r.get("gating_tokens", 0) or 0) for r in recs) / n
        ep_avg = sum(int(r.get("episodes_retrieved", 0) or 0) for r in recs) / n
        tier2_cnt = sum(1 for r in recs if int(r.get("tier_used", 1) or 1) == 2 or int(r.get("gating_tokens", 0) or 0) > 0)
        cut2_rows.append(
            {
                "Cấu hình": cfg_label,
                "Số mẫu": n,
                "Direct Acc (%)": f"{(correct / n) * 100.0:.2f}",
                "Chunks TB": round(ep_avg, 2),
                "Prompt Tok": round(ptok_avg, 1),
                "Gating Tok": round(gtok_avg, 1),
                "Tổng (P+G)": round(ptok_avg + gtok_avg, 1),
                "Lưu lượng Tầng 2 (%)": f"{(tier2_cnt / n) * 100.0:.2f}%",
            }
        )
    if cut2_rows:
        st.dataframe(pd.DataFrame(cut2_rows), use_container_width=True, hide_index=True)
        st.caption(
            "Ghi chú: Theo ước lượng Cluster Bootstrap trên Lát cắt 2, C1 = 4,26% ± 1,02%, C4 = 31,23% ± 2,37%, "
            "C5 = 28,99% ± 2,25% (Exact McNemar C5 vs C4: p = 0,32843; C5 giảm 24,5% prompt tokens)."
        )
        with st.expander("Giải thích ý nghĩa từng cột — Bảng 3 (Lát cắt 2 OOD)", expanded=False):
            st.markdown(
                "- **Cấu hình:** 6 cấu hình đánh giá trên Lát cắt 2 (lưu ý `C3` dùng `c3_alpha = 0,80` trên script Lát cắt 2).\n"
                "- **Số mẫu:** Đủ `400` câu hỏi Factual trích từ LongMemEval trên mỗi cấu hình.\n"
                "- **Direct Acc (%):** Tỷ lệ trả lời đúng trên mẫu thực đo — minh họa sự sụp đổ của `C1` (`4,25%` do *Lost in the Middle*) và sự tương đương thống kê giữa `C5` (`29,00%`) với `C4` (`31,25%`, `p=0,32843`).\n"
                "- **Chunks TB:** Số đoạn hội thoại trung bình nạp vào ngữ cảnh Generator (`C1` nhồi tới `~493,38` lượt thoại nền; `C5/C6` chỉ giữ `2,27` đoạn).\n"
                "- **Prompt Tok / Gating Tok / Tổng (P+G):** Chi phí token tách riêng ở môi trường hội thoại dài OOD (`C5` giảm `24,5%` Prompt Tokens và `18,4%` tổng tokens so với `C4`).\n"
                "- **Lưu lượng Tầng 2 (%):** Tỷ lệ câu bị chuyển xuống Trọng tài `TA-ARE` — đạt `10,75%` (`43/400`), giữ vững dưới trần thiết kế `≤ 15%` dù chuyển sang bộ dữ liệu mới."
            )

    with st.expander("Xem 3 Biểu đồ kết quả chính từ Báo cáo (300 DPI)", expanded=False):
        fig_specs = [
            (
                os.path.join("draft_v2", "figures", "fig_4_1_pareto_cut1.png"),
                "Hình 4.1. Đường biên Pareto trên Lát cắt 1 (C1–C6 và C9)",
                "Ý chính khi trình bày: Trục hoành là chi phí Tokens (Prompt và Tổng P+G), trục tung là Bootstrap QA Accuracy (%). C5/C6 và C9 nằm ở hai cực đối lập trên đường biên Pareto, còn C1 và C4 bị lấn át.",
            ),
            (
                os.path.join("draft_v2", "figures", "fig_4_2_dev_b15_vs_b2.png"),
                "Hình 4.2. Đường cong Dev (N=182): B1.5 (Adaptive-k + Floor) đối chiếu B2 (Cumulative Threshold)",
                "Ý chính khi trình bày: (Trái) B2 không vượt được B1.5 ở cùng mức chi phí token do phân bố cosine phẳng; (Phải) Cả hai đều làm nhóm Adversarial Cat 5 thoái hóa khi nhồi thêm ngữ cảnh.",
            ),
            (
                os.path.join("draft_v2", "figures", "fig_4_3_category_breakdown.png"),
                "Hình 4.3. Phân rã QA Accuracy theo Category trên Lát cắt 1 (C2 vs C5 vs C9)",
                "Ý chính khi trình bày: 81,6% mức tăng của C9 so với C5 dồn vào Cat 4 đơn bước; Cat 1 vẫn dưới 18% (nút thắt Bi-encoder) và Cat 5 giảm nhẹ khi K_min tăng.",
            ),
        ]
        for fpath, fcap, fnote in fig_specs:
            if os.path.exists(fpath):
                st.image(fpath, caption=fcap, use_container_width=True)
                st.caption(fnote)


def main() -> None:
    st.set_page_config(
        page_title="Dual-Memory + Retrieval Gating V3 Demo",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _apply_minimal_light_css()

    st.markdown(
        '<div class="academic-header">'
        '<p class="academic-title">Kiến trúc Bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating V3</p>'
        '<p class="academic-subtitle">Demo báo cáo Tiểu luận Chuyên ngành (Khoa CNTT – HCMUTE) | '
        'SV: Phạm Quốc Long (22110366) — GVHD: ThS. Đoàn Minh Trí</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3 = st.tabs([
        "Live Gating X-Ray",
        "Benchmark Replay (Log thật)",
        "Tổng hợp Kết quả (RQ1–RQ4)",
    ])

    with tab1:
        _, episodic_store, semantic_store = load_readonly_stores()
        render_tab1_live_xray(episodic_store, semantic_store)

    with tab2:
        logs = load_benchmark_replay_logs()
        render_tab2_benchmark_replay(logs)

    with tab3:
        logs_t3 = load_benchmark_replay_logs()
        render_tab3_rq_summary(logs_t3)


if __name__ == "__main__":
    main()
