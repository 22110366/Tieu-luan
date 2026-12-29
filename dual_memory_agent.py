"""
Module: dual_memory_agent.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
Tác giả: Phạm Quốc Long (MSSV: 22110366)

Module này tích hợp hoàn chỉnh hệ thống AI Agent hội thoại đa lượt, kết nối 3 thành phần cốt lõi:
1. Episodic Memory (episodic_memory.py): Lưu vết tương tác nguyên bản (Hải mã).
2. Semantic Memory (semantic_memory.py): Tóm tắt tri thức sự kiện định kỳ (Vỏ não mới).
3. Retrieval Gating Module (retrieval_gating.py): Điều phối truy xuất 2 tầng (Cổng đọc chủ động).

Hỗ trợ 7 cấu hình đối chứng thực nghiệm (Mục 5.1 KIEN_TRUC_V3_VA_CO_SO.md và nhánh C7-Jev):
- (C1) Full-Context Baseline: Nhồi toàn bộ lịch sử hội thoại (giới hạn prompt budget 3,500 tokens).
- (C2) Always-Retrieve Top-K: Luôn tìm kiếm Top-K cố định, không dùng Gating (HEMA 2025).
- (C3) Always-Retrieve + Score-Cutoff: Luôn tìm kiếm nhưng lọc theo ngưỡng s_i >= alpha * s_1 (SmartSearch 2026).
- (C4) Single-Threshold Gating: Chỉ dùng 1 ngưỡng Cosine theta hiệu chuẩn trên Dev (s_1 >= theta -> RETRIEVE).
- (C5) Proposed Dual-Memory + Gating V3 (Biến thể V1 - Strict SKIP): Dùng bộ F2 (0.44, 0.48, 0.02).
- (C6) Proposed Dual-Memory + Gating V3 (Biến thể V2 - Macro Routing): Dùng bộ F2 (0.44, 0.48, 0.02).
- (C7) Proposed Dual-Memory + Gating V3 (Nhánh C7-Jev): Giống hệt C6, CHỈ thay LLM Trọng tài Tầng 2
      bằng mô hình Jev (jev-1.13.0, TypeSafe AI).
      GHI CHÚ BẮT BUỘC: Jev là mô hình thương mại đóng (09/2026), thử nghiệm bổ sung, không phải cốt lõi.

Tuân thủ nghiêm ngặt 11 quy tắc nghiên cứu trong QUY_TAC_NGHIEN_CUU_AGENT.md.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sys
import time
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple
import urllib.request
import urllib.error

from episodic_memory import (
    EmbeddingProvider,
    EpisodicStoreManager,
    EpisodicTrace,
    RetrievedEpisode,
    SentenceTransformerEmbeddingProvider,
)
from semantic_memory import (
    MockSummarizerClient,
    SemanticGist,
    SemanticMemoryConfig,
    SemanticStoreManager,
    SummarizerLLMClient,
)
from retrieval_gating import (
    ArbitratorLLMClient,
    GateDecision,
    GatingResult,
    GatingZone,
    LowZoneVariant,
    MockArbitratorClient,
    GeminiArbitratorClient,
    RetrievalGatingConfig,
    RetrievalGatingEngine,
    TargetMemoryStore,
    build_ta_are_prompt,
    truncate_adaptive_k,
)

# Cố định ngân sách prompt nhất quán giữa toàn bộ các cấu hình theo B4 KIEN_TRUC_V3
MAX_PROMPT_BUDGET_TOKENS = 3500


# ==============================================================================
# 1. ENUM CÁC CẤU HÌNH ĐỐI CHỨNG (C1 ĐẾN C7)
# ==============================================================================

class AgentMode(str, Enum):
    """Bảy cấu hình thử nghiệm chuẩn hóa của đề tài."""
    C1_FULL_CONTEXT = "C1_FULL_CONTEXT"
    C2_ALWAYS_RETRIEVE_TOP_K = "C2_ALWAYS_RETRIEVE_TOP_K"
    C3_ALWAYS_RETRIEVE_SCORE_CUTOFF = "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF"
    C4_SINGLE_THRESHOLD = "C4_SINGLE_THRESHOLD"
    C5_PROPOSED_V1_STRICT = "C5_PROPOSED_V1_STRICT"
    C6_PROPOSED_V2_MACRO = "C6_PROPOSED_V2_MACRO"
    C7_PROPOSED_V2_JEV = "C7_PROPOSED_V2_JEV"


# ==============================================================================
# 2. CLIENT TRỌNG TÀI JEV (TYPESAFE AI - MODEL JEV-1.13.0)
# ==============================================================================

class JevArbitratorClient(ArbitratorLLMClient):
    """
    LLM Trọng tài Tầng 2 sử dụng mô hình Jev (TypeSafe AI, model jev-1.13.0).
    API Endpoint: https://api.typesafe.ai/v1/systemone
    
    [GHI CHÚ HỌC THUẬT BẮT BUỘC]:
    Jev là mô hình thương mại đóng (ra mắt 09/2026), được đưa vào như nhánh thử nghiệm
    đối chứng bổ sung (C7) để so sánh riêng Acc_gate, latency Tầng 2 và chi phí token
    với LLM Trọng tài thông thường; Jev KHÔNG phải thành phần cốt lõi của TLCN.
    
    Hỗ trợ 2 chế độ tách biệt hoàn toàn (theo Điều kiện 4):
    - LIVE API: Gọi API thực tế khi có TYPESAFE_API_KEY.
    - MOCK: Giả lập khi chưa cấu hình key (chỉ dùng test luồng, không tính vào số liệu báo cáo).
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        endpoint_url: str = "https://api.typesafe.ai/v1/systemone",
        model: str = "jev-1.13.0",
        timeout_sec: float = 3.0,
        is_mock: bool = False,
    ) -> None:
        self.api_key = api_key or os.environ.get("TYPESAFE_API_KEY")
        self.endpoint_url = endpoint_url
        self.model = model
        self.timeout_sec = timeout_sec
        self.is_mock = is_mock or (not bool(self.api_key))
        self.call_history: List[Dict[str, Any]] = []

    def evaluate(self, prompt: str) -> Tuple[str, int, int, float]:
        tokens_in = max(1, len(prompt) // 4)
        tokens_out = 1
        
        # CHẾ ĐỘ MOCK: Dùng để test luồng dữ liệu, không tính vào số liệu khoa học
        if self.is_mock:
            t0 = time.perf_counter()
            # Giả lập logic phán đoán theo heuristic ngữ cảnh TA-ARE
            lower_prompt = prompt.lower()
            query_part = lower_prompt.split("[câu hỏi cần phán xử]")[-1] if "[câu hỏi cần phán xử]" in lower_prompt else lower_prompt
            # Nhận diện các câu kiến thức phổ quát / chit-chat / open-domain -> NO
            if any(w in query_part for w in [
                "thời tiết", "chào bạn", "quicksort", "pháp", "pytago", "văn hóa",
                "mergesort", "mặt trời", "paris", "thủ đô", "công thức", "thơ"
            ]):
                decision = "NO"
            else:
                decision = "YES"
            elapsed_ms = (time.perf_counter() - t0) * 1000.0 + 8.5 # Jev latency mô phỏng ~8-15ms
            
            record = {
                "timestamp": datetime.datetime.now().isoformat(),
                "mode": "MOCK",
                "model": self.model,
                "prompt": prompt,
                "decision": decision,
                "latency_ms": elapsed_ms,
                "tokens_in": tokens_in,
                "tokens_out": tokens_out,
                "warning": "[CHẾ ĐỘ MOCK - DÙNG CHO KIỂM THỬ LUỒNG DỮ LIỆU, KHÔNG TÍNH VÀO SỐ LIỆU KHOA HỌC BÁO CÁO]",
            }
            self.call_history.append(record)
            return decision, tokens_in, tokens_out, elapsed_ms

        # CHẾ ĐỘ LIVE API: Gọi API thực tế
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        payload = {
            "model": self.model,
            "prompt": prompt,
            "max_tokens": 3,
            "temperature": 0.0,
        }
        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(self.endpoint_url, data=data_bytes, headers=headers, method="POST")

        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                status = resp.status
                body = resp.read().decode("utf-8")
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                resp_json = json.loads(body)
                text = resp_json.get("choices", [{}])[0].get("text", "").strip()
                t_in = resp_json.get("usage", {}).get("prompt_tokens", tokens_in)
                t_out = resp_json.get("usage", {}).get("completion_tokens", tokens_out)
                
                decision = "YES" if "YES" in text.upper() else "NO"
                record = {
                    "timestamp": datetime.datetime.now().isoformat(),
                    "mode": "LIVE_API",
                    "model": self.model,
                    "prompt": prompt,
                    "decision": decision,
                    "latency_ms": elapsed_ms,
                    "tokens_in": t_in,
                    "tokens_out": t_out,
                }
                self.call_history.append(record)
                return decision, t_in, t_out, elapsed_ms
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            # Fallback an toàn (Mục 7 QUY_TAC)
            record = {
                "timestamp": datetime.datetime.now().isoformat(),
                "mode": "LIVE_API_ERROR_FALLBACK",
                "model": self.model,
                "error": str(exc),
                "decision": "YES",
                "latency_ms": elapsed_ms,
            }
            self.call_history.append(record)
            return "YES", tokens_in, 1, elapsed_ms


# ==============================================================================
# 3. LLM GENERATOR INTERFACE & MOCK/LIVE IMPLEMENTATIONS
# ==============================================================================

class LLMGeneratorClient(ABC):
    """Giao diện trừu tượng cho LLM Tạo sinh câu trả lời (Bước B5)."""

    @abstractmethod
    def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 512,
        temperature: float = 0.0,
    ) -> Tuple[str, int, int, float]:
        """Trả về: (câu trả lời, input_tokens, output_tokens, latency_ms)."""
        pass


class MockLLMGeneratorClient(LLMGeneratorClient):
    """
    Mock Generator phục vụ kiểm thử luồng nội bộ (Unit Tests).
    [CẢNH BÁO]: Không dùng số liệu từ client này làm kết quả khoa học.
    """

    def __init__(self, fixed_answer: Optional[str] = None) -> None:
        self.fixed_answer = fixed_answer
        self.call_history: List[Dict[str, Any]] = []

    def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 512,
        temperature: float = 0.0,
    ) -> Tuple[str, int, int, float]:
        t0 = time.perf_counter()
        full_text = f"{system_prompt}\n{user_prompt}"
        tokens_in = max(1, len(full_text) // 4)
        tokens_out = 20
        elapsed_ms = (time.perf_counter() - t0) * 1000.0 + 25.0

        if self.fixed_answer:
            ans = self.fixed_answer
        else:
            ans = f"Mock response based on context with {tokens_in} input tokens."

        self.call_history.append({
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "answer": ans,
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "latency_ms": elapsed_ms,
            "is_mock": True,
        })
        return ans, tokens_in, tokens_out, elapsed_ms


class LiveGeminiGeneratorClient(LLMGeneratorClient):
    """
    Client gọi Google Gemini REST API thật cho LLM Generator.
    Sử dụng model 'gemini-3.5-flash-lite' (thế hệ Gemini 3.x tối ưu độ trễ và ổn định).
    Đọc biến môi trường GEMINI_API_KEY hoặc file .env cục bộ.
    Xử lý tự động lỗi quá tải máy chủ (HTTP 503 / High traffic), giới hạn tần suất (HTTP 429)
    và Timeout bằng cơ chế Exponential Backoff với Jitter, tối đa 8 lần thử.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_keys: Optional[List[str]] = None,
        model: str = "gemini-3.5-flash-lite",
        max_retries: int = 8,
        timeout_sec: float = 35.0,
    ) -> None:
        self.api_keys: List[str] = []
        if api_keys:
            self.api_keys.extend([k.strip() for k in api_keys if k and k.strip()])
        elif api_key and api_key.strip():
            self.api_keys.append(api_key.strip())
        else:
            # Chỉ nạp từ .env và biến môi trường khi caller KHÔNG truyền api_keys cụ thể
            env_keys = ["GEMINI_API_KEY", "GEMINI_API_KEY_1", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GEMINI_API_KEY_4", "GEMINI_API_KEY_5", "GEMINI_API_KEY_6"]
            for ek in env_keys:
                v = os.environ.get(ek)
                if v and v.strip() and v.strip() not in self.api_keys:
                    self.api_keys.append(v.strip())

            if os.path.exists(".env"):
                try:
                    with open(".env", "r", encoding="utf-8") as f:
                        for line in f:
                            line_s = line.strip()
                            if "=" in line_s and any(line_s.startswith(ek + "=") for ek in env_keys):
                                val = line_s.split("=", 1)[1].strip().strip('"').strip("'")
                                if val and val not in self.api_keys:
                                    self.api_keys.append(val)
                except Exception:
                    pass

        self.api_key = self.api_keys[0] if self.api_keys else None
        self.current_key_idx = 0
        self.model = model
        self.max_retries = max_retries
        self.timeout_sec = timeout_sec
        self.call_history: List[Dict[str, Any]] = []

    def _get_active_key(self) -> Optional[str]:
        if not self.api_keys:
            return None
        return self.api_keys[self.current_key_idx % len(self.api_keys)]

    def _rotate_key(self) -> str:
        if len(self.api_keys) > 1:
            self.current_key_idx = (self.current_key_idx + 1) % len(self.api_keys)
        return self._get_active_key() or ""

    def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 512,
        temperature: float = 0.0,
    ) -> Tuple[str, int, int, float]:
        active_key = self._get_active_key()
        if not active_key:
            raise RuntimeError(
                "LỖI: Chưa có GEMINI_API_KEY hợp lệ nào được cấu hình trong .env hoặc môi trường!"
            )

        import requests
        import random

        payload: Dict[str, Any] = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": user_prompt}]
                }
            ],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            }
        }
        if system_prompt.strip():
            payload["system_instruction"] = {
                "parts": [{"text": system_prompt}]
            }

        headers = {"Content-Type": "application/json"}
        start_time = time.perf_counter()

        last_error = None
        for attempt in range(1, self.max_retries + 1):
            cur_key = self._get_active_key()
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={cur_key}"
            try:
                response = requests.post(url, json=payload, headers=headers, timeout=self.timeout_sec)
                elapsed_ms = (time.perf_counter() - start_time) * 1000.0

                if response.status_code == 200:
                    data = response.json()
                    candidates = data.get("candidates", [])
                    ans_text = ""
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        if parts:
                            ans_text = parts[0].get("text", "").strip()

                    usage = data.get("usageMetadata", {})
                    tokens_in = usage.get("promptTokenCount", max(1, (len(system_prompt) + len(user_prompt)) // 4))
                    tokens_out = usage.get("candidatesTokenCount", max(1, len(ans_text) // 4))

                    self.call_history.append({
                        "system_prompt": system_prompt,
                        "user_prompt": user_prompt,
                        "answer": ans_text,
                        "tokens_in": tokens_in,
                        "tokens_out": tokens_out,
                        "latency_ms": elapsed_ms,
                        "is_mock": False,
                    })
                    return ans_text, tokens_in, tokens_out, elapsed_ms

                elif response.status_code == 401:
                    # Lỗi 401: API key không hợp lệ vĩnh viễn -> loại bỏ ngay lập tức khỏi pool
                    bad_key = cur_key
                    if bad_key in self.api_keys:
                        self.api_keys.remove(bad_key)
                    if len(self.api_keys) > 0:
                        self.current_key_idx = self.current_key_idx % len(self.api_keys)
                        err_label = f"HTTP 401 Generator -> Key không hợp lệ, đã LOẠI KHỎI POOL. Còn lại {len(self.api_keys)} keys."
                        last_error = err_label
                        continue
                    else:
                        raise RuntimeError("Toàn bộ API keys trong Generator Client đều bị lỗi HTTP 401 (UNAUTHENTICATED).")

                elif response.status_code in [403, 429, 503, 500, 502, 504]:
                    # Nếu gặp 429 hoặc 403 và có nhiều key trong pool -> xoay key lập tức
                    if response.status_code in [403, 429] and len(self.api_keys) > 1:
                        old_idx = self.current_key_idx
                        self._rotate_key()
                        err_label = f"HTTP {response.status_code} (Key {old_idx+1}) -> Đã xoay sang Key {self.current_key_idx+1}/{len(self.api_keys)}"
                        last_error = err_label
                        time.sleep(1.0)
                        continue

                    err_label = "HTTP 429 (Rate Limit)" if response.status_code == 429 else f"HTTP {response.status_code} (High Traffic / Server Busy)"
                    jitter = random.uniform(0.5, 2.0)
                    wait_time = min(60.0, (2 ** attempt) + jitter)
                    last_error = f"{err_label} (lần {attempt}/{self.max_retries}), đang tạm nghỉ {wait_time:.1f}s..."
                    time.sleep(wait_time)
                    continue
                else:
                    err_msg = f"HTTP {response.status_code}: {response.text[:200]}"
                    last_error = err_msg
                    time.sleep(1.5)

            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as net_err:
                wait_time = min(60.0, (2 ** attempt) + random.uniform(1.0, 3.0))
                last_error = f"Lỗi mạng / Timeout ({net_err}) - lần {attempt}/{self.max_retries}, nghỉ {wait_time:.1f}s..."
                time.sleep(wait_time)
            except Exception as e:
                last_error = str(e)
                time.sleep(2.0)
                time.sleep(2.0)

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        raise RuntimeError(f"Gọi Gemini Generator ({self.model}) thất bại sau {self.max_retries} lần thử: {last_error}")


class OllamaGeneratorClient(LLMGeneratorClient):
    """
    Client gọi Ollama API cục bộ (Local LLM Generator) cho gemma2:9b.
    Được thiết kế theo Dòng 24 BANG_TRUY_VET_CO_SO.md.
    Hỗ trợ dynamic context window (num_ctx), num_predict, temperature=0.0 và timeout 120s.
    """

    def __init__(
        self,
        endpoint_url: str = "http://localhost:11434/api/generate",
        model: str = "gemma2:9b",
        default_num_ctx: int = 2048,
        num_gpu: int = 999,
        max_retries: int = 3,
        timeout_sec: float = 120.0,
    ) -> None:
        self.endpoint_url = endpoint_url
        self.model = model
        self.default_num_ctx = default_num_ctx
        self.num_gpu = num_gpu
        self.max_retries = max_retries
        self.timeout_sec = timeout_sec
        self.current_num_ctx = default_num_ctx
        self.call_history: List[Dict[str, Any]] = []

    def set_num_ctx(self, num_ctx: int) -> None:
        """Thiết lập động context window (ví dụ: 6144 cho C1, 2048 cho C2-C6)."""
        self.current_num_ctx = num_ctx

    def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 512,
        temperature: float = 0.0,
    ) -> Tuple[str, int, int, float]:
        import requests

        full_prompt = f"{system_prompt}\n\n{user_prompt}" if system_prompt else user_prompt
        payload = {
            "model": self.model,
            "prompt": full_prompt,
            "stream": False,
            "options": {
                "num_gpu": self.num_gpu,
                "temperature": temperature,
                "num_ctx": self.current_num_ctx,
                "num_predict": max_tokens,
            },
        }

        last_error = ""
        for attempt in range(1, self.max_retries + 1):
            t0 = time.perf_counter()
            try:
                resp = requests.post(self.endpoint_url, json=payload, timeout=self.timeout_sec)
                elapsed_ms = (time.perf_counter() - t0) * 1000.0

                if resp.status_code == 200:
                    d = resp.json()
                    ans_text = d.get("response", "").strip()
                    tokens_in = d.get("prompt_eval_count", max(1, len(full_prompt) // 4))
                    tokens_out = d.get("eval_count", max(1, len(ans_text) // 4))

                    self.call_history.append({
                        "system_prompt": system_prompt,
                        "user_prompt": user_prompt,
                        "answer": ans_text,
                        "tokens_in": tokens_in,
                        "tokens_out": tokens_out,
                        "latency_ms": elapsed_ms,
                        "model": self.model,
                        "num_ctx": self.current_num_ctx,
                        "is_mock": False,
                    })
                    return ans_text, tokens_in, tokens_out, elapsed_ms
                else:
                    last_error = f"HTTP {resp.status_code}: {resp.text[:200]}"
                    time.sleep(2.0 * attempt)
            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as net_err:
                last_error = f"Ollama Connection/Timeout error: {net_err}"
                time.sleep(5.0 * attempt)
            except Exception as exc:
                last_error = str(exc)
                time.sleep(2.0)

        raise RuntimeError(f"Gọi Ollama Generator ({self.model}) thất bại sau {self.max_retries} lần thử: {last_error}")



# ==============================================================================
# 4. CẤU HÌNH AGENT & BẢN GHI NHẬT KÝ LƯỢT CHẠY (TURN LOG)
# ==============================================================================

@dataclass
class DualMemoryAgentConfig:
    """Cấu hình vận hành toàn diện của DualMemoryAgent."""
    mode: AgentMode = AgentMode.C6_PROPOSED_V2_MACRO
    # Bộ tham số làm việc tạm thời F2 đã được phê duyệt ở Việc G2
    tau_low: float = 0.44
    tau_high: float = 0.48
    delta_margin: float = 0.02
    # Baseline C4: Single-Threshold hiệu chuẩn công bằng trên cùng Dev set 182 câu
    c4_theta: float = 0.48
    # Baseline C3: SmartSearch Score-Cutoff hiệu chuẩn thực nghiệm trên Dev set
    c3_alpha: float = 0.85
    # Giới hạn ngân sách prompt cứng nhất quán cho C1 đến C7
    max_prompt_budget_tokens: int = MAX_PROMPT_BUDGET_TOKENS
    # Tham số số đoạn truy xuất
    top_k_episodic: int = 5
    top_k_semantic: int = 2
    # Ngưỡng số đoạn trích tối thiểu của Adaptive-k Truncation (Stage B4)
    # k_final = max(k*, adaptive_k_min) — Đã chính thức chốt K_min=3 từ quét thực nghiệm Dev
    adaptive_k_min: int = 3
    # Chu kỳ củng cố Semantic Memory (Batch Consolidation)
    consolidation_turn_interval: int = 10
    # Ngôn ngữ prompt Trọng tài Tầng 2 ("vi" mặc định đối chứng, "en" đồng bộ tiếng Anh)
    ta_are_prompt_lang: str = "vi"
    # Đường dẫn lưu log JSONL
    log_file_path: Optional[str] = "data/agent_evaluation_logs.jsonl"
    enable_logging: bool = True
    # Cờ chế độ đánh giá tĩnh (eval_mode): khi True, KHÔNG ghi trace vào Episodic/Semantic store và không cập nhật recent_turns
    eval_mode: bool = False


@dataclass
class AgentTurnResult:
    """Kết quả chi tiết một lượt tương tác của Agent."""
    session_id: str
    turn_id: int
    user_query: str
    agent_response: str
    mode: AgentMode
    # Gating signals
    gating_decision: GateDecision
    gating_zone: GatingZone
    tier_used: int
    s_1: float
    delta_s: float
    target_store: TargetMemoryStore
    # Latency breakdown (ms)
    latency_gating_ms: float
    latency_generation_ms: float
    latency_total_ms: float
    # Token breakdown
    tokens_gating_in: int
    tokens_gating_out: int
    tokens_prompt_generator: int
    tokens_completion_generator: int
    tokens_total: int
    # Context retrieval metrics
    episodes_retrieved_count: int
    semantic_gists_count: int
    is_mock_run: bool
    timestamp: str = field(default_factory=lambda: datetime.datetime.now().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["mode"] = self.mode.value
        d["gating_decision"] = self.gating_decision.value
        d["gating_zone"] = self.gating_zone.value
        d["target_store"] = self.target_store.value
        return d


# ==============================================================================
# 5. LỚP AGENT TỔNG HỢP: DUAL-MEMORY AGENT
# ==============================================================================

class DualMemoryAgent:
    """
    AI Agent hội thoại tích hợp Kiến trúc Dual-Memory và Retrieval Gating.
    Hỗ trợ luân chuyển đầy đủ giữa 7 cấu hình thực nghiệm C1-C7.
    """

    def __init__(
        self,
        episodic_store: EpisodicStoreManager,
        semantic_store: SemanticStoreManager,
        generator_client: LLMGeneratorClient,
        arbitrator_client: Optional[ArbitratorLLMClient] = None,
        config: Optional[DualMemoryAgentConfig] = None,
    ) -> None:
        self.episodic_store = episodic_store
        self.semantic_store = semantic_store
        self.generator_client = generator_client
        self.config = config or DualMemoryAgentConfig()

        # Khởi tạo LLM Trọng tài Tầng 2 theo mode
        if self.config.mode == AgentMode.C7_PROPOSED_V2_JEV:
            self.arbitrator = arbitrator_client or JevArbitratorClient()
        else:
            self.arbitrator = arbitrator_client or GeminiArbitratorClient()

        # Khởi tạo Retrieval Gating Engine dùng lại nguyên vẹn logic đã fix
        variant = (
            LowZoneVariant.V1_STRICT_SKIP
            if self.config.mode == AgentMode.C5_PROPOSED_V1_STRICT
            else LowZoneVariant.V2_MACRO_ROUTING
        )
        gating_cfg = RetrievalGatingConfig(
            tau_low=self.config.tau_low,
            tau_high=self.config.tau_high,
            delta_margin=self.config.delta_margin,
            k_probe=self.config.top_k_episodic,
            min_k=self.config.adaptive_k_min,
            variant=variant,
            ta_are_prompt_lang=self.config.ta_are_prompt_lang,
            enable_logging=False, # Logging tập trung ở Agent level
        )
        self.gating_engine = RetrievalGatingEngine(
            episodic_store=self.episodic_store,
            config=gating_cfg,
            arbitrator_client=self.arbitrator,
        )

        # Lịch sử hội thoại cục bộ của phiên hiện tại (Recent Context Window)
        self.recent_turns: List[Dict[str, str]] = []
        self.turn_counter = 0

    def set_mode(self, new_mode: AgentMode) -> None:
        """Chuyển đổi cấu hình đối chứng (C1 -> C7)."""
        self.config.mode = new_mode
        # Cập nhật variant và min_k tương ứng cho Gating Engine
        if new_mode == AgentMode.C5_PROPOSED_V1_STRICT:
            self.gating_engine.config.variant = LowZoneVariant.V1_STRICT_SKIP
        else:
            self.gating_engine.config.variant = LowZoneVariant.V2_MACRO_ROUTING
        self.gating_engine.config.min_k = self.config.adaptive_k_min

    def _truncate_to_budget(self, text_blocks: List[str], max_tokens: int) -> str:
        """Cắt gọt các khối ngữ cảnh sao cho không vượt quá ngân sách token."""
        joined = "\n\n".join(b for b in text_blocks if b.strip())
        approx_tokens = len(joined) // 4
        if approx_tokens <= max_tokens:
            return joined
        # Cắt gọt bớt từ đầu nếu vượt ngân sách
        max_chars = max_tokens * 4
        return joined[-max_chars:]

    def step(
        self,
        user_query: str,
        session_id: str = "default_session",
        turn_id: Optional[int] = None,
        timestamp_iso: Optional[str] = None,
        eval_mode: Optional[bool] = None,
    ) -> AgentTurnResult:
        """
        Thực hiện một lượt hội thoại end-to-end:
        1. Gating & Retrieval theo Mode cấu hình (C1-C7).
        2. Ghép ngữ cảnh với trần ngân sách 3,500 tokens.
        3. Sinh câu trả lời qua LLM Generator.
        4. Ghi vết tương tác vào Episodic Store (Write) [CHỈ KHI KHÔNG PHẢI EVAL_MODE].
        5. Kích hoạt củng cố Semantic Store theo chu kỳ (Manage) [CHỈ KHI KHÔNG PHẢI EVAL_MODE].
        6. Ghi log JSONL chi tiết.
        """
        self.turn_counter += 1
        curr_turn_id = turn_id or self.turn_counter
        ts_now = timestamp_iso or datetime.datetime.now().isoformat()
        is_mock = isinstance(self.generator_client, MockLLMGeneratorClient)
        is_eval = self.config.eval_mode if eval_mode is None else eval_mode

        # Khởi tạo các biến đo lường
        gate_decision = GateDecision.SKIP
        gate_zone = GatingZone.LOW_CONFIDENCE
        tier_used = 1
        s_1 = 0.0
        delta_s = 0.0
        target_store = TargetMemoryStore.NONE
        lat_gating_ms = 0.0
        tokens_gate_in = 0
        tokens_gate_out = 0
        retrieved_episodes: List[RetrievedEpisode] = []
        semantic_gists: List[SemanticGist] = []

        # ======================================================================
        # GIAI ĐOẠN 1: GATING & RETRIEVAL DỰA TRÊN 7 CẤU HÌNH
        # ======================================================================
        t_gate_start = time.perf_counter()

        scope_filter = None
        if session_id and session_id != "default_session":
            # Ưu tiên lọc theo sample_id (chuẩn benchmark đa phiên LoCoMo/LongMemEval);
            # nếu kho không đánh chỉ mục sample_id (hội thoại đơn phiên / unit tests), dùng session_id.
            has_sample_id = False
            if self.episodic_store.backend == "chroma" and getattr(self.episodic_store, "_collection", None) is not None:
                try:
                    probe_meta = self.episodic_store._collection.get(
                        where={"sample_id": session_id}, limit=1, include=[]
                    )
                    has_sample_id = bool(probe_meta and probe_meta.get("ids"))
                except Exception:
                    has_sample_id = False
            scope_filter = {"sample_id": session_id} if has_sample_id else {"session_id": session_id}

        # (C1) Full-Context Baseline
        if self.config.mode == AgentMode.C1_FULL_CONTEXT:
            gate_decision = GateDecision.RETRIEVE
            gate_zone = GatingZone.HIGH_CONFIDENCE
            tier_used = 1
            target_store = TargetMemoryStore.EPISODIC
            # Lấy toàn bộ lịch sử từ Episodic Store (không qua Gating)
            get_conv_fn = getattr(self.episodic_store, "get_conversation_traces", None)
            all_traces = get_conv_fn(session_id) if get_conv_fn else self.episodic_store.get_session_traces(session_id)
            if not all_traces:
                all_traces = self.episodic_store.get_session_traces(session_id)
            for tr in all_traces:
                t_id = tr.get("trace_id") if isinstance(tr, dict) else getattr(tr, "trace_id", "")
                content = tr.get("content") if isinstance(tr, dict) else getattr(tr, "content", "")
                meta = tr if isinstance(tr, dict) else (getattr(tr, "metadata", {}) or {})
                retrieved_episodes.append(
                    RetrievedEpisode(
                        trace_id=t_id,
                        content=content,
                        metadata=meta,
                        similarity=1.0,
                    )
                )
            lat_gating_ms = (time.perf_counter() - t_gate_start) * 1000.0

        # (C2) Always-Retrieve Top-K (HEMA style)
        elif self.config.mode == AgentMode.C2_ALWAYS_RETRIEVE_TOP_K:
            gate_decision = GateDecision.RETRIEVE
            gate_zone = GatingZone.HIGH_CONFIDENCE
            tier_used = 1
            target_store = TargetMemoryStore.EPISODIC
            retrieved_episodes = self.episodic_store.retrieve_episodic(
                user_query, top_k=self.config.top_k_episodic, filter_dict=scope_filter
            )
            if retrieved_episodes:
                s_1 = retrieved_episodes[0].similarity
                delta_s = s_1 - retrieved_episodes[-1].similarity
            lat_gating_ms = (time.perf_counter() - t_gate_start) * 1000.0

        # (C3) Always-Retrieve + Score-Cutoff (SmartSearch style: score >= alpha * s_1)
        elif self.config.mode == AgentMode.C3_ALWAYS_RETRIEVE_SCORE_CUTOFF:
            gate_decision = GateDecision.RETRIEVE
            gate_zone = GatingZone.HIGH_CONFIDENCE
            tier_used = 1
            target_store = TargetMemoryStore.EPISODIC
            raw_episodes = self.episodic_store.retrieve_episodic(
                user_query, top_k=self.config.top_k_episodic, filter_dict=scope_filter
            )
            if raw_episodes:
                s_1 = raw_episodes[0].similarity
                delta_s = s_1 - raw_episodes[-1].similarity
                cutoff = self.config.c3_alpha * s_1
                retrieved_episodes = [ep for ep in raw_episodes if ep.similarity >= cutoff]
            lat_gating_ms = (time.perf_counter() - t_gate_start) * 1000.0

        # (C4) Single-Threshold Gating (s_1 >= theta -> RETRIEVE, else SKIP)
        elif self.config.mode == AgentMode.C4_SINGLE_THRESHOLD:
            probe_episodes = self.episodic_store.retrieve_episodic(
                user_query, top_k=self.config.top_k_episodic, filter_dict=scope_filter
            )
            s_1 = float(probe_episodes[0].similarity) if probe_episodes else 0.0
            s_k = float(probe_episodes[-1].similarity) if probe_episodes else 0.0
            delta_s = float(s_1 - s_k)
            tier_used = 1
            if s_1 >= self.config.c4_theta:
                gate_decision = GateDecision.RETRIEVE
                gate_zone = GatingZone.HIGH_CONFIDENCE
                target_store = TargetMemoryStore.EPISODIC
                retrieved_episodes = probe_episodes
            else:
                gate_decision = GateDecision.SKIP
                gate_zone = GatingZone.LOW_CONFIDENCE
                target_store = TargetMemoryStore.NONE
            lat_gating_ms = (time.perf_counter() - t_gate_start) * 1000.0

        # (C5, C6, C7) Proposed Dual-Memory + Gating V3 (V1, V2 Macro, và V2 Jev)
        else:
            gating_res: GatingResult = self.gating_engine.evaluate(user_query, filter_dict=scope_filter)
            gate_decision = gating_res.decision
            gate_zone = gating_res.zone
            tier_used = gating_res.tier_used
            target_store = gating_res.target_store
            s_1 = gating_res.s_1
            delta_s = gating_res.delta_s
            lat_gating_ms = gating_res.latency_total_ms
            tokens_gate_in = gating_res.probe_tokens_in
            tokens_gate_out = gating_res.probe_tokens_out

            if gate_decision == GateDecision.RETRIEVE:
                # Cắt gọt thích ứng Adaptive-k đúng 1 lượt (Single-Pass):
                # gating_engine.evaluate() đã thực hiện truncate_adaptive_k(min_k=self.config.adaptive_k_min)
                # ở bước B4 nội bộ nên KHÔNG gọi lại truncate_adaptive_k lần 2 (khắc phục lỗi Double-Truncation).
                if target_store in [TargetMemoryStore.EPISODIC, TargetMemoryStore.BOTH]:
                    if gating_res.episodes:
                        retrieved_episodes = list(gating_res.episodes)
                    else:
                        raw_eps = self.episodic_store.retrieve_episodic(
                            user_query, top_k=self.config.top_k_episodic, filter_dict=scope_filter
                        )
                        retrieved_episodes = truncate_adaptive_k(raw_eps, min_k=self.config.adaptive_k_min)

                # Truy xuất Semantic Memory nếu định tuyến trúng (chỉ cập nhật Hebbian nếu không phải eval_mode)
                if target_store in [TargetMemoryStore.SEMANTIC, TargetMemoryStore.BOTH]:
                    scored_gists = self.semantic_store.retrieve_semantic(
                        user_query,
                        top_k=self.config.top_k_semantic,
                        session_id=session_id,
                        update_hebbian=(not is_eval),
                    )
                    semantic_gists = [g for g, _ in scored_gists]

        # ======================================================================
        # ======================================================================
        # GIAI ĐOẠN 2: GHÉP NGỮ CẢNH & KHÓA CỨNG NGÂN SÁCH (3,500 TOKENS)
        # ======================================================================
        is_english = is_eval or not any(c in "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđĐ" for c in user_query.lower())
        context_blocks: List[str] = []

        # 1. Semantic Gists nền tảng (nếu có)
        if semantic_gists:
            if is_english:
                gist_texts = [f"- [General Knowledge] {g.content}" for g in semantic_gists]
                context_blocks.append("### LONG-TERM SUMMARY CONTEXT:\n" + "\n".join(gist_texts))
            else:
                gist_texts = [f"- [Tri thức khái quát] {g.content}" for g in semantic_gists]
                context_blocks.append("### THÔNG TIN TÓM TẮT DÀI HẠN:\n" + "\n".join(gist_texts))

        # 2. Episodic Chunks trích xuất
        if retrieved_episodes:
            if is_english:
                ep_texts = [
                    f"- [Memory Date: {ep.timestamp}] {ep.role.upper()}: {ep.content}"
                    for ep in retrieved_episodes
                ]
                context_blocks.append("### RETRIEVED MEMORY SEGMENTS:\n" + "\n".join(ep_texts))
            else:
                ep_texts = [
                    f"- [Ký ức ngày {ep.timestamp}] {ep.role.upper()}: {ep.content}"
                    for ep in retrieved_episodes
                ]
                context_blocks.append("### RETRIEVED MEMORY SEGMENTS:\n" + "\n".join(ep_texts))

        # 3. Lịch sử hội thoại gần nhất (3-5 lượt) - CHỈ dùng trong hội thoại sống, KHÔNG dùng trong eval_mode
        if not is_eval and self.recent_turns:
            recent_texts = [f"{t['role'].upper()}: {t['content']}" for t in self.recent_turns[-4:]]
            if is_english:
                context_blocks.append("### RECENT CONVERSATION TURNS:\n" + "\n".join(recent_texts))
            else:
                context_blocks.append("### DIỄN BIẾN HỘI THOẠI GẦN NHẤT:\n" + "\n".join(recent_texts))

        # Cắt gọt đảm bảo không vượt quá ngân sách 3,500 tokens
        bounded_context = self._truncate_to_budget(
            context_blocks, max_tokens=self.config.max_prompt_budget_tokens
        )

        if is_english:
            system_prompt = (
                "You are an AI assistant with access to conversational long-term memory. "
                "Answer the user's question accurately and concisely based on the provided context. "
                "Always respond strictly in English. "
                "If the context does not contain the answer, or if the question has a false premise, state clearly that it is not mentioned."
            )
            user_prompt = f"Reference Context:\n{bounded_context}\n\nQuestion: {user_query}\nAnswer:"
        else:
            system_prompt = (
                "Bạn là trợ lý AI thông minh tích hợp bộ nhớ dài hạn. Hãy trả lời câu hỏi của người dùng "
                "một cách chính xác, tự nhiên dựa trên ngữ cảnh được cung cấp (nếu có). "
                "Luôn trả lời bằng tiếng Việt. "
                "Nếu câu hỏi chứa tiền đề sai hoặc không có thông tin, hãy thẳng thắn nêu rõ."
            )
            user_prompt = f"Ngữ cảnh tham chiếu:\n{bounded_context}\n\nCâu hỏi: {user_query}\nTrả lời:"

        # ======================================================================
        # GIAI ĐOẠN 3: GỌI LLM GENERATOR TẠO SINH CÂU TRẢ LỜI
        # ======================================================================
        ans_text, gen_tok_in, gen_tok_out, lat_gen_ms = self.generator_client.generate_response(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_tokens=512,
            temperature=0.0,
        )

        # ======================================================================
        # GIAI ĐOẠN 4: GHI KÝ ỨC (WRITE) & CỦNG CỐ SEMANTIC (MANAGE)
        # ======================================================================
        # Khi is_eval=True (đánh giá tĩnh / benchmark), TUYỆT ĐỐI KHÔNG ghi vào Episodic Store,
        # không ghi recent_turns và không củng cố Semantic Store để tránh làm ô nhiễm dữ liệu!
        if not is_eval:
            user_trace = EpisodicTrace(
                content=user_query,
                role="user",
                session_id=session_id,
                turn_id=curr_turn_id,
                timestamp=ts_now,
            )
            assistant_trace = EpisodicTrace(
                content=ans_text,
                role="assistant",
                session_id=session_id,
                turn_id=curr_turn_id + 1,
                timestamp=ts_now,
            )
            self.episodic_store.write_event(user_trace)
            self.episodic_store.write_event(assistant_trace)

            # Cập nhật cửa sổ ngữ cảnh gần nhất
            self.recent_turns.append({"role": "user", "content": user_query})
            self.recent_turns.append({"role": "assistant", "content": ans_text})

            # Củng cố định kỳ theo lô (Batch Consolidation) cho Semantic Store
            if self.turn_counter % self.config.consolidation_turn_interval == 0:
                self.semantic_store.consolidate_session(
                    session_id=session_id,
                    episodic_store=self.episodic_store,
                    force=False,
                )

        # ======================================================================
        # GIAI ĐOẠN 5: TỔNG HỢP KẾT QUẢ & GHI LOG JSONL
        # ======================================================================
        total_lat_ms = lat_gating_ms + lat_gen_ms
        total_tokens = tokens_gate_in + tokens_gate_out + gen_tok_in + gen_tok_out

        turn_result = AgentTurnResult(
            session_id=session_id,
            turn_id=curr_turn_id,
            user_query=user_query,
            agent_response=ans_text,
            mode=self.config.mode,
            gating_decision=gate_decision,
            gating_zone=gate_zone,
            tier_used=tier_used,
            s_1=round(s_1, 4),
            delta_s=round(delta_s, 4),
            target_store=target_store,
            latency_gating_ms=round(lat_gating_ms, 2),
            latency_generation_ms=round(lat_gen_ms, 2),
            latency_total_ms=round(total_lat_ms, 2),
            tokens_gating_in=tokens_gate_in,
            tokens_gating_out=tokens_gate_out,
            tokens_prompt_generator=gen_tok_in,
            tokens_completion_generator=gen_tok_out,
            tokens_total=total_tokens,
            episodes_retrieved_count=len(retrieved_episodes),
            semantic_gists_count=len(semantic_gists),
            is_mock_run=is_mock or (self.config.mode == AgentMode.C7_PROPOSED_V2_JEV and getattr(self.arbitrator, "is_mock", False)),
            timestamp=ts_now,
        )

        if self.config.enable_logging and self.config.log_file_path:
            os.makedirs(os.path.dirname(self.config.log_file_path) or ".", exist_ok=True)
            with open(self.config.log_file_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(turn_result.to_dict(), ensure_ascii=False) + "\n")

        return turn_result
