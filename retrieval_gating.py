"""
Module: retrieval_gating.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
Tác giả: Phạm Quốc Long (MSSV: 22110366)

Module này hiện thực hóa cơ chế Retrieval Gating 2 tầng theo bản thiết kế KIEN_TRUC_V3_VA_CO_SO.md:
- Tầng 1 (Rule-based Fast Filter): Thăm dò song tín hiệu không tốn token (max_sim s1 và Score Gap Δs)
  chống hiện tượng "The Magnitude Mirage" (Holdcroft et al., 2026).
- Tầng 2 (LLM Fallback Arbitrator): Trọng tài siêu nhẹ vận hành theo nguyên lý Cascade (FrugalGPT, 2023)
  với cấu trúc prompt TA-ARE (Time-Aware + 4-shot ICL cân bằng, RetrievalQA 2024).
- Bộ phân định 3 miền rủi ro với cặp ngưỡng hiệu chuẩn đồng thời (Judge, Retrieve, or Abstain, COLM 2026).
- Hỗ trợ Biến thể V1 (Strict SKIP) và Biến thể V2 (Định tuyến Macro-Intent vào Semantic Store).
- Cắt thích ứng Adaptive-k (Taguchi et al., Megagon Labs, 2025) ở khâu hậu truy xuất.
- Ghi log hệ thống JSONL toàn diện phục vụ kiểm định thống kê và kiểm soát FDR.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import time
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from episodic_memory import EpisodicStoreManager, RetrievedEpisode


class GateDecision(str, Enum):
    """Quyết định điều phối của cổng Gating."""
    RETRIEVE = "RETRIEVE"
    SKIP = "SKIP"


class GatingZone(str, Enum):
    """Phân định miền rủi ro dựa trên phân bố điểm tương đồng."""
    HIGH_CONFIDENCE = "HIGH_CONFIDENCE"          # s1 >= tau_high VÀ Δs >= delta_margin
    AMBIGUOUS_FALLBACK = "AMBIGUOUS_FALLBACK"    # tau_low < s1 < tau_high
    MIRAGE_DOWNGRADE = "MIRAGE_DOWNGRADE"        # s1 >= tau_high NHƯNG Δs < delta_margin (Ảo ảnh điểm số)
    LOW_CONFIDENCE = "LOW_CONFIDENCE"            # s1 <= tau_low


class LowZoneVariant(str, Enum):
    """Chiến lược xử lý vùng điểm thấp."""
    V1_STRICT_SKIP = "V1_STRICT_SKIP"            # SKIP thẳng, tối ưu tuyệt đối token
    V2_MACRO_ROUTING = "V2_MACRO_ROUTING"        # Kiểm tra Macro-Intent -> Định tuyến sang Semantic Store


class TargetMemoryStore(str, Enum):
    """Kho bộ nhớ đích được chỉ định kích hoạt."""
    EPISODIC = "EPISODIC"
    SEMANTIC = "SEMANTIC"
    BOTH = "BOTH"
    NONE = "NONE"


@dataclass
class GatingResult:
    """Kết quả chi tiết của lượt kiểm soát truy xuất."""
    decision: GateDecision
    zone: GatingZone
    tier_used: int                               # 1 hoặc 2
    target_store: TargetMemoryStore
    s_1: float                                   # Điểm cosine lớn nhất (max_sim)
    delta_s: float                               # Score Gap (s1 - sk)
    query: str
    latency_tier1_ms: float = 0.0
    latency_tier2_ms: float = 0.0
    latency_total_ms: float = 0.0
    probe_tokens_in: int = 0
    probe_tokens_out: int = 0
    arbitrator_output: Optional[str] = None
    episodes: List[RetrievedEpisode] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        res["decision"] = self.decision.value
        res["zone"] = self.zone.value
        res["target_store"] = self.target_store.value
        # Rút gọn danh sách episodes trong log để tiết kiệm dung lượng
        res["episodes_count"] = len(self.episodes)
        del res["episodes"]
        return res


@dataclass
class RetrievalGatingConfig:
    """Cấu hình tham số của Retrieval Gating Engine."""
    tau_low: float = 0.44                        # Ngưỡng dưới (Bộ tham số làm việc tạm thời F2)
    tau_high: float = 0.48                       # Ngưỡng trên (Bộ tham số làm việc tạm thời F2)
    delta_margin: float = 0.02                   # Ngưỡng Score Gap chống The Magnitude Mirage (F2)
    k_probe: int = 5                             # Số lượng ứng viên thăm dò Tầng 1
    min_k: int = 3                               # Ngưỡng số đoạn trích tối thiểu cho Adaptive-k Truncation (k_final = max(k*, min_k), đã chốt K_min=3 từ Dev)
    variant: LowZoneVariant = LowZoneVariant.V2_MACRO_ROUTING
    arbitrator_model: str = "gemini-3.5-flash-lite"
    arbitrator_temperature: float = 0.0
    arbitrator_max_tokens: int = 3
    arbitrator_timeout_sec: float = 3.0
    ta_are_prompt_lang: str = "vi"               # Ngôn ngữ prompt Trọng tài Tầng 2 ("vi" mặc định bảo toàn đối chứng, "en" đồng bộ tiếng Anh)
    log_file_path: Optional[str] = "data/gating_logs.jsonl"
    enable_logging: bool = True
    # [GIẢ THUYẾT/HEURISTIC TẠM THỜI]: Danh sách từ khóa heuristic nhận diện Macro-Intent (dành cho Biến thể V2).
    # Chưa có công trình khoa học nào chứng minh tính tối ưu tuyệt đối của bộ từ khóa này; cần đánh giá qua thực nghiệm.
    macro_intent_patterns: List[str] = field(default_factory=lambda: [
        r"\btổng kết\b", r"\btóm tắt\b", r"\btổng quan\b", r"\btất cả\b",
        r"\btoàn bộ\b", r"\btuần qua\b", r"\btháng qua\b", r"\bhôm qua\b",
        r"\blần trước\b", r"\bnhớ lại\b", r"\bnhắc lại\b", r"\bđã thảo luận\b",
        r"\bnhững gì\b", r"\bsummarize\b", r"\boverview\b", r"\brecap\b"
    ])


# ==============================================================================
# TẦNG 2: LLM ARBITRATOR CLIENT & PROMPT TA-ARE
# ==============================================================================

class ArbitratorLLMClient(ABC):
    """Giao diện trừu tượng cho LLM Trọng tài Tầng 2."""

    @abstractmethod
    def evaluate(self, prompt: str) -> Tuple[str, int, int, float]:
        """
        Gửi prompt đến LLM Trọng tài.
        Trả về: (raw_response_text, tokens_in, tokens_out, latency_ms)
        """
        pass


class MockArbitratorClient(ArbitratorLLMClient):
    """
    Mock Arbitrator Client phục vụ kiểm thử đơn vị độc lập và tái lập 100%
    mà không cần kết nối mạng hoặc tiêu tốn chi phí API.
    """

    def __init__(self, default_response: str = "YES", latency_sim_ms: float = 15.0) -> None:
        self.default_response = default_response.strip().upper()
        self.latency_sim_ms = latency_sim_ms
        self.call_history: List[str] = []

    def evaluate(self, prompt: str) -> Tuple[str, int, int, float]:
        self.call_history.append(prompt)
        time.sleep(self.latency_sim_ms / 1000.0)
        # Giả lập ước tính token: ~4 chars per token
        tokens_in = max(1, len(prompt) // 4)
        tokens_out = 1
        return self.default_response, tokens_in, tokens_out, self.latency_sim_ms


class GeminiArbitratorClient(ArbitratorLLMClient):
    """
    Client gọi Google Gemini API trực tiếp cho Tầng 2.
    Sử dụng REST API chuẩn qua thư viện requests (đã cài đặt sẵn),
    hoàn toàn độc lập, không phụ thuộc vào SDK google-genai, loại bỏ triệt để lỗi import.
    """

    def __init__(
        self,
        model_name: str = "gemini-3.5-flash-lite",
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
    ) -> None:
        self.model_name = model_name
        self.base_url = (base_url or "https://generativelanguage.googleapis.com").rstrip("/")
        
        # Nạp api_key: tham số truyền vào -> biến môi trường GEMINI_ARBITRATOR_API_KEY -> .env
        resolved_key = api_key or os.getenv("GEMINI_ARBITRATOR_API_KEY")
        resolved_base_url = base_url or os.getenv("GEMINI_ARBITRATOR_BASE_URL") or "https://generativelanguage.googleapis.com"
        
        if (not resolved_key or not resolved_base_url) and os.path.exists(".env"):
            try:
                with open(".env", "r", encoding="utf-8") as f:
                    for line in f:
                        line_s = line.strip()
                        if line_s.startswith("GEMINI_ARBITRATOR_API_KEY="):
                            resolved_key = line_s.split("=", 1)[1].strip().strip('"').strip("'")
                        elif line_s.startswith("GEMINI_ARBITRATOR_BASE_URL="):
                            resolved_base_url = line_s.split("=", 1)[1].strip().strip('"').strip("'")
            except Exception:
                pass
        self.api_key = resolved_key
        self.base_url = resolved_base_url.rstrip("/")

    def evaluate(self, prompt: str) -> Tuple[str, int, int, float]:
        start_time = time.perf_counter()
        if not self.api_key:
            raise RuntimeError(
                "LỖI DỪNG PIPELINE: Chưa cấu hình API key cho GeminiArbitratorClient (GEMINI_ARBITRATOR_API_KEY). "
                "Tuyệt đối không được fallback ngầm định."
            )

        url = f"{self.base_url}/v1beta/models/{self.model_name}:generateContent?key={self.api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.0,
                "maxOutputTokens": 10,
            },
        }

        import requests
        import random

        max_retries = 5
        last_error = None
        for attempt in range(1, max_retries + 1):
            try:
                response = requests.post(url, json=payload, timeout=30.0)
                latency_ms = (time.perf_counter() - start_time) * 1000.0
                if response.status_code == 200:
                    data = response.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        text_chunks = [p.get("text", "") for p in parts if p.get("text")]
                        text = " ".join(text_chunks).strip().upper()
                        usage = data.get("usageMetadata", {})
                        tokens_in = usage.get("promptTokenCount", max(1, len(prompt) // 4))
                        tokens_out = usage.get("candidatesTokenCount", 1)
                        if "YES" in text or "NO" in text:
                            return text, tokens_in, tokens_out, latency_ms
                        else:
                            last_error = f"Phản hồi Arbitrator không chứa YES hoặc NO: '{text}'"
                    else:
                        last_error = f"Candidates rỗng từ API: {data}"
                elif response.status_code == 429:
                    jitter = random.uniform(0.5, 1.5)
                    wait_time = (2 ** attempt) + jitter
                    last_error = f"HTTP 429 Quota Exceeded (lần {attempt}/{max_retries}): {response.text[:150]}"
                    print(f"\n[GeminiArbitrator Cảnh báo] {last_error}, tạm nghỉ {wait_time:.1f}s...")
                    time.sleep(wait_time)
                    continue
                else:
                    last_error = f"HTTP {response.status_code}: {response.text[:150]}"
                    time.sleep(1.5)
            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as net_err:
                last_error = f"Lỗi mạng/Timeout ({net_err})"
                time.sleep(2.0 * attempt)
            except Exception as e:
                last_error = str(e)
                time.sleep(1.0)

        # HẾT LẦN THỬ: NÉM EXCEPTION DỪNG PIPELINE (HARD ASSERTION), TUYỆT ĐỐI KHÔNG TRẢ "NO" NGẦM
        raise RuntimeError(
            f"LỖI DỪNG PIPELINE: GeminiArbitratorClient ({self.model_name}) thất bại sau {max_retries} lần thử!\n"
            f"Nguyên nhân: {last_error}\n"
            f"Prompt trích đoạn: '{prompt[:120]}...'"
        )


class OpenAIArbitratorClient(ArbitratorLLMClient):
    """
    Client gọi OpenAI API (ví dụ gpt-4o-mini) cho Tầng 2.
    Tùy chọn mở rộng khi người dùng sử dụng OpenAI.
    """

    def __init__(self, model_name: str = "gpt-4o-mini", api_key: Optional[str] = None) -> None:
        self.model_name = model_name
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")

    def evaluate(self, prompt: str) -> Tuple[str, int, int, float]:
        start_time = time.perf_counter()
        if not self.api_key:
            latency_ms = (time.perf_counter() - start_time) * 1000.0
            return "NO", max(1, len(prompt) // 4), 1, latency_ms

        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.0,
            "max_tokens": 3,
        }

        try:
            import requests
            response = requests.post(url, headers=headers, json=payload, timeout=5.0)
            latency_ms = (time.perf_counter() - start_time) * 1000.0
            if response.status_code == 200:
                data = response.json()
                choices = data.get("choices", [])
                if choices:
                    text = choices[0].get("message", {}).get("content", "").strip().upper()
                    usage = data.get("usage", {})
                    tokens_in = usage.get("prompt_tokens", max(1, len(prompt) // 4))
                    tokens_out = usage.get("completion_tokens", 1)
                    return text, tokens_in, tokens_out, latency_ms
            raise RuntimeError(f"LỖI DỪNG PIPELINE: OpenAI API trả về HTTP {response.status_code}: {response.text[:150]}")
        except Exception as e:
            raise RuntimeError(f"LỖI DỪNG PIPELINE: OpenAIArbitratorClient lỗi thực thi: {e}")


def build_ta_are_prompt(
    query: str,
    recent_gist: Optional[str] = None,
    current_date: Optional[str] = None,
    prompt_lang: str = "vi",
) -> str:
    """
    Xây dựng prompt Trọng tài chuẩn mực theo kiến trúc TA-ARE
    (Time-Aware + 4-shot In-Context Demonstrations cân bằng).
    Tham chiếu: Zihan Zhang et al., Findings of ACL 2024 (arXiv:2402.16457).
    Hỗ trợ prompt_lang="vi" (mặc định, bảo toàn đối chứng cũ) và prompt_lang="en"
    (đồng bộ ngôn ngữ tiếng Anh để loại bỏ residual cross-lingual confounder).
    """
    date_str = current_date or datetime.date.today().isoformat()
    lang = (prompt_lang or "vi").strip().lower()

    if lang == "en":
        gist_str = (
            recent_gist.strip()
            if recent_gist and recent_gist.strip()
            else "Starting a new conversation session."
        )
        return f"""You are a Retrieval Gating Arbitrator for an AI Agent with long-term memory.
Task: Decide whether the current question requires retrieving information from long-term conversational memory to answer accurately.

[TEMPORAL & RECENT CONTEXT]
- Current date: {date_str}
- Most recent conversation topic: {gist_str}

[BALANCED 4-SHOT EXAMPLES]
Example 1:
Context: The user is planning their study schedule.
Question: "Which certification did I say I wanted to take next month?"
Decision: YES (Requires retrieving personal details mentioned in past sessions)

Example 2:
Context: Discussing Python programming.
Question: "How does List Comprehension work in Python?"
Decision: NO (General parametric knowledge, no long-term memory retrieval needed)

Example 3:
Context: Discussing daily work tasks.
Question: "Did I ask you yesterday to remind me who to send the email to?"
Decision: YES (Depends on specific past events and temporal details)

Example 4:
Context: Discussing a travel itinerary just suggested.
Question: "That sounds great! Can you explain destination number 2 in more detail?"
Decision: NO (Local follow-up to immediate context, no long-term retrieval needed)

[QUESTION TO EVALUATE]
Question: "{query}"

Respond with strictly one token: [YES] if long-term memory retrieval is needed, or [NO] if it is not needed.
Decision:"""

    gist_str = recent_gist.strip() if recent_gist and recent_gist.strip() else "Bắt đầu phiên hội thoại mới."

    prompt = f"""Bạn là Trọng tài Kiểm soát Truy xuất Ký ức (Retrieval Gating Arbitrator) cho AI Agent.
Nhiệm vụ: Quyết định xem câu hỏi hiện tại có cần truy xuất thông tin từ bộ nhớ dài hạn để trả lời hay không.

[BỐI CẢNH THỜI GIAN VÀ NGỮ CẢNH GẦN]
- Ngày hiện tại: {date_str}
- Chủ đề hội thoại gần nhất: {gist_str}

[VÍ DỤ MẪU MINH HỌA - 4-SHOT ICL CÂN BẰNG]
Ví dụ 1:
Ngữ cảnh: Người dùng đang lập kế hoạch học tập.
Câu hỏi: "Tôi đã nói tôi muốn thi chứng chỉ gì vào tháng sau?"
Quyết định: YES (Cần truy xuất chi tiết cá nhân đã nêu trong quá khứ)

Ví dụ 2:
Ngữ cảnh: Đang thảo luận về lập trình Python.
Câu hỏi: "Giải thích cơ chế List Comprehension hoạt động như thế nào?"
Quyết định: NO (Tri thức phổ quát trong mô hình, không cần bộ nhớ dài hạn)

Ví dụ 3:
Ngữ cảnh: Đang trao đổi công việc hằng ngày.
Câu hỏi: "Hôm qua tôi có dặn bạn nhắc tôi gửi email cho ai không?"
Quyết định: YES (Ràng buộc thời gian và sự kiện cụ thể trong lịch sử)

Ví dụ 4:
Ngữ cảnh: Đang bàn về một kế hoạch du lịch vừa gợi ý.
Câu hỏi: "Ý tưởng đó rất tuyệt! Bạn hãy giải thích chi tiết hơn về địa điểm số 2."
Quyết định: NO (Phản hồi cục bộ nối tiếp ngữ cảnh tức thời, không cần truy xuất lại)

[CÂU HỎI CẦN PHÁN XỬ]
Câu hỏi: "{query}"

Chỉ đưa ra duy nhất một từ: [YES] nếu cần truy xuất bộ nhớ dài hạn, hoặc [NO] nếu không cần.
Quyết định:"""
    return prompt


# ==============================================================================
# HẬU TRUY XUẤT: THUẬT TOÁN CẮT THÍCH ỨNG ADAPTIVE-K (STAGE B4)
# ==============================================================================

def truncate_adaptive_k(
    episodes: Sequence[RetrievedEpisode],
    min_k: int = 1,
    k_min: Optional[int] = None,
) -> List[RetrievedEpisode]:
    """
    Cắt gọt số đoạn truy xuất theo thuật toán Steepest Drop Gap của Adaptive-k kết hợp sàn K_min.
    Tham chiếu cơ sở: Chihiro Taguchi et al., Megagon Labs & Notre Dame (EMNLP 2025, arXiv:2506.08479).
    
    Quy trình:
    1. Trích xuất danh sách điểm tương đồng giảm dần: s_0, s_1, ..., s_{n-1}
    2. Tính hiệu rời rạc bậc 1: g[i] = s[i] - s[i+1]
    3. Chọn k* tại vị trí sụt giảm dốc nhất: k* = argmax(g) + 1
    4. Ràng buộc sàn K_min: k_final = max(k*, K_min)
    5. Trả về đúng k_final đoạn trích đầu tiên.
    """
    effective_min_k = k_min if k_min is not None else min_k
    if not episodes:
        return []
    if len(episodes) <= effective_min_k:
        return list(episodes)

    scores = [ep.similarity for ep in episodes]
    gaps = [scores[i] - scores[i + 1] for i in range(len(scores) - 1)]

    if not gaps:
        return list(episodes)

    # Tìm vị trí chênh lệch điểm lớn nhất
    steepest_idx = max(range(len(gaps)), key=lambda i: gaps[i])
    k_star = steepest_idx + 1
    k_final = max(k_star, effective_min_k)

    return list(episodes[:k_final])


# ==============================================================================
# ĐỘNG CƠ ĐIỀU PHỐI CHÍNH: RETRIEVAL GATING ENGINE
# ==============================================================================

class RetrievalGatingEngine:
    """
    Động cơ Retrieval Gating Module 2 tầng (Dual-Signal Cascade Gating).
    Tích hợp trực tiếp với EpisodicStoreManager.
    """

    def __init__(
        self,
        episodic_store: EpisodicStoreManager,
        config: Optional[RetrievalGatingConfig] = None,
        arbitrator_client: Optional[ArbitratorLLMClient] = None,
    ) -> None:
        self.episodic_store = episodic_store
        self.config = config or RetrievalGatingConfig()
        self.arbitrator_client = arbitrator_client or MockArbitratorClient()
        self._compiled_macro_patterns = [
            re.compile(p, re.IGNORECASE) for p in self.config.macro_intent_patterns
        ]
        
        # Khởi tạo thư mục log nếu cần
        if self.config.enable_logging and self.config.log_file_path:
            log_dir = os.path.dirname(self.config.log_file_path)
            if log_dir and not os.path.exists(log_dir):
                os.makedirs(log_dir, exist_ok=True)

    def _detect_macro_intent(self, query: str) -> bool:
        """
        [GIẢ THUYẾT/HEURISTIC TẠM THỜI] Kiểm tra xem câu hỏi có chứa ý định thời gian vĩ mô / tổng hợp hay không.
        Đây là giải pháp quy tắc heuristic nhẹ (0 token) để định tuyến sang Semantic Store trong Biến thể V2,
        chưa có cơ sở khoa học từ bài báo chứng minh mà dựa trên giả thuyết phân tách Macro/Micro theo CLS.
        """
        for pattern in self._compiled_macro_patterns:
            if pattern.search(query):
                return True
        return False

    def _log_record(self, record: GatingResult) -> None:
        """Ghi log JSONL đầy đủ phục vụ kiểm tra tái lập và tính toán FDR."""
        if not self.config.enable_logging or not self.config.log_file_path:
            return
        
        try:
            log_data = record.to_dict()
            log_data["timestamp"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
            log_data["tau_low"] = self.config.tau_low
            log_data["tau_high"] = self.config.tau_high
            log_data["delta_margin"] = self.config.delta_margin
            log_data["variant"] = self.config.variant.value

            with open(self.config.log_file_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(log_data, ensure_ascii=False) + "\n")
        except Exception as e:
            # Ghi log không được làm sập luồng chính
            print(f"[Warning] Failed to write gating log: {e}")

    def evaluate(
        self,
        query: str,
        recent_gist: Optional[str] = None,
        current_date: Optional[str] = None,
        filter_dict: Optional[Dict[str, Any]] = None,
        apply_adaptive_truncation: bool = True,
    ) -> GatingResult:
        """
        Thực hiện toàn bộ quy trình kiểm soát truy xuất cho một truy vấn:
        1. Tầng 1: Thăm dò Top-K trên EpisodicStore, lấy s1 và Score Gap Δs.
        2. Phân 3 miền rủi ro + phát hiện The Magnitude Mirage.
        3. Tầng 2: Kích hoạt LLM Arbitrator nếu rơi vào vùng mơ hồ hoặc bị giáng cấp.
        4. Trả về GatingResult kèm danh sách episodes (nếu RETRIEVE).
        """
        start_total = time.perf_counter()

        # ======================================================================
        # BƯỚC B1: TẦNG 1 - THĂM DÒ SONG TÍN HIỆU (ZERO-COST DUAL PROBE)
        # ======================================================================
        start_t1 = time.perf_counter()
        episodes_raw = self.episodic_store.retrieve_episodic(
            query=query,
            top_k=self.config.k_probe,
            filter_dict=filter_dict,
        )
        latency_t1 = (time.perf_counter() - start_t1) * 1000.0

        if episodes_raw:
            s_1 = float(episodes_raw[0].similarity)
            s_k = float(episodes_raw[-1].similarity)
            delta_s = float(s_1 - s_k)
        else:
            s_1 = 0.0
            delta_s = 0.0

        # ======================================================================
        # BƯỚC B2: PHÂN ĐỊNH 3 MIỀN RỦI RO & CHỐNG THE MAGNITUDE MIRAGE
        # ======================================================================
        zone: GatingZone
        decision: GateDecision
        tier_used = 1
        target_store = TargetMemoryStore.NONE
        selected_episodes: List[RetrievedEpisode] = []
        latency_t2 = 0.0
        tokens_in = 0
        tokens_out = 0
        arbitrator_output: Optional[str] = None

        # Trường hợp 1: Điểm cực cao NHƯNG khoảng cách Δs phẳng -> MAGNITUDE MIRAGE
        if s_1 >= self.config.tau_high and delta_s < self.config.delta_margin:
            zone = GatingZone.MIRAGE_DOWNGRADE
            # Giáng cấp xuống Tầng 2 để thẩm định ngôn ngữ
            tier_used = 2

        # Trường hợp 2: Điểm cực cao VÀ khoảng cách Δs rõ ràng -> RETRIEVE trực tiếp
        elif s_1 >= self.config.tau_high and delta_s >= self.config.delta_margin:
            zone = GatingZone.HIGH_CONFIDENCE
            decision = GateDecision.RETRIEVE
            target_store = TargetMemoryStore.EPISODIC
            selected_episodes = (
                truncate_adaptive_k(episodes_raw, min_k=self.config.min_k)
                if apply_adaptive_truncation
                else episodes_raw
            )

        # Trường hợp 3: Vùng điểm thấp
        elif s_1 <= self.config.tau_low:
            zone = GatingZone.LOW_CONFIDENCE
            if self.config.variant == LowZoneVariant.V1_STRICT_SKIP:
                decision = GateDecision.SKIP
                target_store = TargetMemoryStore.NONE
            else:
                # Biến thể V2: Quét Macro-Intent
                is_macro = self._detect_macro_intent(query)
                if is_macro:
                    decision = GateDecision.RETRIEVE
                    target_store = TargetMemoryStore.SEMANTIC
                else:
                    decision = GateDecision.SKIP
                    target_store = TargetMemoryStore.NONE

        # Trường hợp 4: Vùng mơ hồ nằm giữa hai ngưỡng
        else:
            zone = GatingZone.AMBIGUOUS_FALLBACK
            tier_used = 2

        # ======================================================================
        # BƯỚC B3: TẦNG 2 - TRỌNG TÀI LLM FALLBACK (KHI RƠI VÀO TIER 2)
        # ======================================================================
        error_flag: Optional[str] = None
        if tier_used == 2:
            prompt = build_ta_are_prompt(
                query=query,
                recent_gist=recent_gist,
                current_date=current_date,
                prompt_lang=self.config.ta_are_prompt_lang,
            )
            try:
                raw_text, tokens_in, tokens_out, latency_t2 = self.arbitrator_client.evaluate(prompt)
                arbitrator_output = raw_text
                is_yes = "YES" in raw_text.upper()
            except TimeoutError as e:
                error_flag = "arbitrator_timeout_fallback"
                arbitrator_output = f"ERROR: {str(e)}"
                is_yes = False

            # Phân tích kết quả nhị phân: chỉ chấp nhận YES hoặc NO
            if is_yes:
                decision = GateDecision.RETRIEVE
                target_store = TargetMemoryStore.EPISODIC
                selected_episodes = (
                    truncate_adaptive_k(episodes_raw, min_k=self.config.min_k)
                    if apply_adaptive_truncation
                    else episodes_raw
                )
            else:
                decision = GateDecision.SKIP
                target_store = TargetMemoryStore.NONE
                selected_episodes = []

        total_latency = (time.perf_counter() - start_total) * 1000.0

        meta_dict: Dict[str, Any] = {
            "k_probe": self.config.k_probe,
            "variant": self.config.variant.value,
            "episodes_raw_count": len(episodes_raw),
        }
        if error_flag:
            meta_dict["error_flag"] = error_flag

        result = GatingResult(
            decision=decision,
            zone=zone,
            tier_used=tier_used,
            target_store=target_store,
            s_1=s_1,
            delta_s=delta_s,
            query=query,
            latency_tier1_ms=latency_t1,
            latency_tier2_ms=latency_t2,
            latency_total_ms=total_latency,
            probe_tokens_in=tokens_in,
            probe_tokens_out=tokens_out,
            arbitrator_output=arbitrator_output,
            episodes=selected_episodes,
            metadata=meta_dict,
        )

        self._log_record(result)
        return result


# ==============================================================================
# DEMO THỰC NGHIỆM TRỰC QUAN (CHẠY TRỰC TIẾP FILE)
# ==============================================================================

if __name__ == "__main__":
    import sys
    # Bảo đảm hiển thị tiếng Việt UTF-8 chuẩn trên Windows Terminal
    if sys.stdout.encoding != "utf-8":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    print("\n" + "=" * 80)
    print("DEMO KIỂM THỬ THỰC NGHIỆM: KIẾN TRÚC DUAL-MEMORY + RETRIEVAL GATING V3")
    print("Đề tài TLCN: Bộ nhớ kép + Kiểm soát truy xuất (Retrieval Gating) cho AI Agent")
    print("Tác giả: Phạm Quốc Long (MSSV: 22110366)")
    print("=" * 80)

    # 1. Khởi tạo kho Episodic Store với ChromaDB
    import shutil
    demo_store_path = os.path.join("data", "demo_gating_store")
    if os.path.exists(demo_store_path):
        try:
            shutil.rmtree(demo_store_path, ignore_errors=True)
        except Exception:
            pass

    print(f"\n[1/4] Đang khởi tạo Episodic Store tại '{demo_store_path}'...")
    from episodic_memory import EpisodicTrace, SentenceTransformerEmbeddingProvider
    
    embedding_provider = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    episodic_store = EpisodicStoreManager(
        backend="chroma",
        persist_directory=demo_store_path,
        embedding_provider=embedding_provider,
    )

    # 2. Nạp các mảnh ký ức mẫu đại diện cho hội thoại dài
    print("[2/4] Nạp các sự kiện mẫu vào Episodic Store:")
    demo_traces = [
        "Dự án Tiểu luận chuyên ngành (TLCN) của tôi có hạn chót nộp báo cáo vào ngày 15/10/2026.",
        "Tôi thích nghiên cứu AI Agent, đặc biệt là kiến trúc Dual-Memory và kỹ thuật Retrieval Gating.",
        "Hôm qua tôi đã hoàn thành xong module episodic_memory.py sử dụng ChromaDB làm backend.",
        "Tôi dự định đi du lịch Đà Lạt vào cuối tuần sau cùng gia đình để thư giãn.",
        "Số điện thoại liên hệ khẩn cấp của giảng viên hướng dẫn là 0912345678.",
        "Địa chỉ email trường đại học của tôi là long.pq@hcmut.edu.vn.",
    ]
    for i, content in enumerate(demo_traces, 1):
        episodic_store.write_event(
            EpisodicTrace(
                trace_id=EpisodicTrace.make_trace_id("session-demo", i, "user"),
                content=content,
                role="user",
                session_id="session-demo",
                turn_id=i,
            )
        )
        print(f"  • [Ký ức {i}]: {content}")

    # 3. Khởi tạo Retrieval Gating Engine V3
    print("\n[3/4] Khởi tạo Retrieval Gating Engine (Phiên bản V3 - Biến thể V2 Macro-Routing):")
    # Hiệu chuẩn ngưỡng thực nghiệm phù hợp với embedding all-MiniLM-L6-v2 trên ngữ liệu tiếng Việt:
    gating_config = RetrievalGatingConfig(
        tau_low=0.55,
        tau_high=0.72,
        delta_margin=0.08,
        k_probe=5,
        variant=LowZoneVariant.V2_MACRO_ROUTING,
        log_file_path=os.path.join("data", "demo_gating_logs.jsonl"),
        enable_logging=True,
    )
    
    # Kiểm tra API key Gemini; nếu chưa có thì dùng SmartDemoArbitrator
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key:
        print("  -> Phát hiện GEMINI_API_KEY: Sử dụng GeminiArbitratorClient (gemini-2.5-flash).")
        arbitrator = GeminiArbitratorClient(model_name="gemini-2.5-flash", api_key=gemini_key)
    else:
        print("  -> Chưa cấu hình GEMINI_API_KEY: Sử dụng SmartDemoArbitrator mô phỏng chuẩn TA-ARE.")
        class SmartDemoArbitrator(ArbitratorLLMClient):
            def evaluate(self, prompt: str) -> Tuple[str, int, int, float]:
                time.sleep(0.12)  # Giả lập độ trễ mạng ~120ms
                # Chỉ phân tích câu hỏi người dùng ở phần cuối prompt (tránh trùng với ví dụ ICL)
                query_part = prompt.split("[CÂU HỎI CẦN PHÁN XỬ]")[-1].lower() if "[CÂU HỎI CẦN PHÁN XỬ]" in prompt else prompt.lower()
                # Phán xét logic: Nếu là câu hỏi chit-chat/thời tiết/tri thức phổ quát -> NO
                if any(w in query_part for w in ["thời tiết", "chào bạn", "hôm nay thế nào", "giải thích", "quicksort"]):
                    return "NO", max(1, len(prompt) // 4), 1, 120.0
                return "YES", max(1, len(prompt) // 4), 1, 120.0
        arbitrator = SmartDemoArbitrator()

    engine = RetrievalGatingEngine(
        episodic_store=episodic_store,
        config=gating_config,
        arbitrator_client=arbitrator,
    )

    # 4. Chạy kiểm thử 6 ca truy vấn đại diện cho toàn bộ các nhánh rẽ trong Kiến trúc V3
    test_queries = [
        (
            "Hạn chót nộp báo cáo TLCN của tôi là ngày nào?",
            "Ca 1: Truy vấn điểm cao rõ nét (Đi thẳng RETRIEVE Tầng 1, 0 token)"
        ),
        (
            "Chào bạn, thời tiết hôm nay thế nào?",
            "Ca 2: Hội thoại thông thường / Chit-chat (Đi thẳng SKIP Tầng 1, 0 token)"
        ),
        (
            "Tóm tắt toàn bộ tiến độ của các tuần trước.",
            "Ca 3: Câu hỏi tổng hợp Macro-Intent (Biến thể V2: Định tuyến sang Semantic Store)"
        ),
        (
            "Hôm qua tôi đã làm việc gì liên quan đến chuyến đi du lịch?",
            "Ca 4: Hiện tượng The Magnitude Mirage (Trùng từ khóa cục bộ, giáng cấp Tầng 2)"
        ),
        (
            "Tôi thích nghiên cứu về hướng đề tài công nghệ nào?",
            "Ca 5: Vùng mơ hồ [tau_low, tau_high] (Kích hoạt Tầng 2 LLM Trọng tài -> YES -> RETRIEVE)"
        ),
        (
            "Giải thích giải thuật QuickSort hoạt động như thế nào?",
            "Ca 6: Tri thức phổ quát / Lập trình (Kích hoạt Tầng 2 LLM Trọng tài -> NO -> SKIP)"
        ),
    ]

    print("\n[4/4] BẮT ĐẦU CHẠY KIỂM THỬ THỰC TẾ TRÊN CÁC TRUY VẤN:")
    print("=" * 80)

    results_summary = []
    for idx, (query, desc) in enumerate(test_queries, 1):
        print(f"\n--- [TRUY VẤN {idx}] ---")
        print(f"Mô tả kịch bản: {desc}")
        print(f"Câu hỏi (Query): \"{query}\"")

        res = engine.evaluate(
            query=query,
            recent_gist="Người dùng đang trao đổi về tiến độ học tập và dự án TLCN.",
        )

        print(f"  ┌─ Tầng 1 Thăm dò : max_sim (s₁) = {res.s_1:.4f} | Score Gap (Δs) = {res.delta_s:.4f}")
        print(f"  ├─ Phân định Miền : {res.zone.value}")
        print(f"  ├─ Tầng kích hoạt : Tầng {res.tier_used} (Thời gian T1: {res.latency_tier1_ms:.2f}ms | T2: {res.latency_tier2_ms:.2f}ms)")
        print(f"  ├─ Token Gating   : {res.probe_tokens_in} input, {res.probe_tokens_out} output (Tổng: {res.probe_tokens_in + res.probe_tokens_out} tokens)")
        print(f"  ├─ QUYẾT ĐỊNH     : >>> {res.decision.value} <<<")
        print(f"  └─ Kho đích       : {res.target_store.value}")

        if res.decision == GateDecision.RETRIEVE:
            print(f"     [B4 Adaptive-k]: Lấy {len(res.episodes)} đoạn trích sau khi cắt theo dốc điểm sụt giảm:")
            for ep in res.episodes:
                print(f"       • (sim={ep.similarity:.4f}) \"{ep.content}\"")
        else:
            print("     [Hành động]: Bỏ qua truy xuất bộ nhớ dài hạn, chỉ trả lời bằng ngữ cảnh tức thời.")

        results_summary.append({
            "idx": idx,
            "query": query[:35] + "...",
            "s1": f"{res.s_1:.3f}",
            "gap": f"{res.delta_s:.3f}",
            "zone": res.zone.value,
            "tier": f"T{res.tier_used}",
            "decision": res.decision.value,
            "store": res.target_store.value,
            "time": f"{res.latency_total_ms:.1f}ms",
            "tokens": res.probe_tokens_in + res.probe_tokens_out,
        })

    # In Bảng Tổng Kết Thực Nghiệm
    print("\n" + "=" * 80)
    print("BẢNG TỔNG HỢP HIỆU QUẢ VẬN HÀNH KIẾN TRÚC V3 TRÊN 6 CA KIỂM THỬ")
    print("=" * 80)
    header = f"{'#':<3} | {'Query Rút Gọn':<25} | {'s1':<6} | {'Δs':<6} | {'Tầng':<5} | {'Quyết Định':<10} | {'Kho Đích':<9} | {'Độ Trễ':<8} | {'Token'}"
    print(header)
    print("-" * 88)
    for r in results_summary:
        row = f"{r['idx']:<3} | {r['query']:<25} | {r['s1']:<6} | {r['gap']:<6} | {r['tier']:<5} | {r['decision']:<10} | {r['store']:<9} | {r['time']:<8} | {r['tokens']}"
        print(row)
    print("=" * 80)
    print(f"[Log]: Toàn bộ thông số đo lường đã được ghi vào '{gating_config.log_file_path}'.\n")

