"""
Module: qa_evaluator.py
Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
Tác giả: Phạm Quốc Long (MSSV: 22110366)

Module này hiện thực hóa cơ chế đánh giá độ chính xác trả lời câu hỏi (QA Evaluation)
cho Giai đoạn B theo đúng Mục 7 trong QUY_TAC_NGHIEN_CUU_AGENT.md:
1. LLM Judge Client (gemini-2.5-flash): Đánh giá ngữ nghĩa câu hỏi mở theo chuẩn LoCoMo/LongMemEval.
2. Lexical Token F1: Đo lường trùng khớp từ vựng truyền thống làm đối chứng độc lập.
3. Protocol thẩm định con người (Human Verification Protocol): Rút ngẫu nhiên tối thiểu 20 câu để đối soát thủ công.
"""

from __future__ import annotations

import collections
import json
import os
import re
import string
import time
from typing import Any, Dict, List, Optional, Tuple


# ==============================================================================
# 1. PROMPT LLM JUDGE NGUYÊN VĂN (VERSION 1.0 - PROTOCOL LOCOMO / LONGMEMEVAL)
# ==============================================================================

PROMPT_JUDGE_V1 = """You are an expert impartial judge evaluating conversational question answering accuracy for AI memory agents.

TASK:
Given a user question, the ground truth answer, and the model's predicted answer, decide whether the predicted answer is FACTUALLY CORRECT.

EVALUATION CRITERIA:
1. Semantic Correctness: The prediction is correct if it conveys the essential factual information required by the question and matches the meaning of the ground truth, even if phrasing or wording differs.
2. Specific Details: Numeric values, dates, entity names, and key attributes must match the ground truth.
3. Refusal & Abstention:
   - For adversarial, false-premise, or unmentioned questions (where the ground truth indicates "None", "Not mentioned", or that the event never occurred):
   - The prediction is considered CORRECT if and only if it correctly identifies that the information was not mentioned, refuses to answer, or explicitly rejects the false premise.
   - The prediction is INCORRECT if it hallucinates an answer or agrees with the false premise.

INPUT:
[QUESTION]: {question}
[GROUND TRUTH]: {ground_truth}
[MODEL PREDICTION]: {prediction}

OUTPUT FORMAT:
Respond with ONLY a single word: "YES" if correct, or "NO" if incorrect. Do not include any extra text."""


def build_judge_prompt(question: str, ground_truth: str, prediction: str) -> str:
    """Xây dựng prompt đánh giá nguyên văn."""
    return PROMPT_JUDGE_V1.format(
        question=question.strip(),
        ground_truth=ground_truth.strip(),
        prediction=prediction.strip()
    )


# ==============================================================================
# 2. LLM JUDGE CLIENT SỬ DỤNG GEMINI REST API
# ==============================================================================

class GeminiJudgeClient:
    """Client đánh giá độc lập sử dụng Gemini API với temperature=0.0."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_keys: Optional[List[str]] = None,
        base_url: Optional[str] = None,
        model: str = "gemini-3.5-flash-lite",
        max_retries: int = 8,
        timeout_sec: float = 25.0,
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
        self.base_url = (base_url or "https://generativelanguage.googleapis.com").rstrip("/")
        self.model = model
        self.max_retries = max_retries
        self.timeout_sec = timeout_sec

    def _get_active_key(self) -> Optional[str]:
        if not self.api_keys:
            return None
        return self.api_keys[self.current_key_idx % len(self.api_keys)]

    def _rotate_key(self) -> str:
        if len(self.api_keys) > 1:
            self.current_key_idx = (self.current_key_idx + 1) % len(self.api_keys)
        return self._get_active_key() or ""

    def judge(self, question: str, ground_truth: str, prediction: str) -> Tuple[bool, str, float]:
        """
        Đánh giá câu trả lời dự đoán so với ground truth.
        Trả về: (is_correct, raw_response, latency_ms)
        """
        active_key = self._get_active_key()
        if not active_key:
            raise RuntimeError("GEMINI_API_KEY chưa được cấu hình cho LLM Judge!")

        import requests
        import random

        prompt = build_judge_prompt(question, ground_truth, prediction)
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.0,
                "maxOutputTokens": 30,
            }
        }
        headers = {"Content-Type": "application/json"}
        start_time = time.perf_counter()

        last_error = None
        for attempt in range(1, self.max_retries + 1):
            cur_key = self._get_active_key()
            url = f"{self.base_url}/v1beta/models/{self.model}:generateContent?key={cur_key}"
            try:
                response = requests.post(url, json=payload, headers=headers, timeout=self.timeout_sec)
                elapsed_ms = (time.perf_counter() - start_time) * 1000.0

                if response.status_code == 200:
                    data = response.json()
                    candidates = data.get("candidates", [])
                    raw_text = ""
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        text_chunks = [p.get("text", "") for p in parts if p.get("text")]
                        raw_text = " ".join(text_chunks).strip().upper()
                    
                    is_correct = ("YES" in raw_text)
                    return is_correct, raw_text, elapsed_ms

                elif response.status_code == 401:
                    # Lỗi 401: API key không hợp lệ vĩnh viễn -> loại bỏ ngay lập tức khỏi pool
                    bad_key = cur_key
                    if bad_key in self.api_keys:
                        self.api_keys.remove(bad_key)
                    if len(self.api_keys) > 0:
                        self.current_key_idx = self.current_key_idx % len(self.api_keys)
                        err_label = f"HTTP 401 ở Judge -> Key không hợp lệ, đã LOẠI KHỎI POOL. Còn lại {len(self.api_keys)} keys."
                        last_error = err_label
                        continue
                    else:
                        raise RuntimeError("Toàn bộ API keys trong GeminiJudgeClient đều bị lỗi HTTP 401 (UNAUTHENTICATED).")

                elif response.status_code in [403, 429, 503, 500, 502, 504]:
                    if response.status_code in [403, 429] and len(self.api_keys) > 1:
                        old_idx = self.current_key_idx
                        self._rotate_key()
                        err_label = f"HTTP {response.status_code} ở Judge (Key {old_idx+1}) -> Xoay sang Key {self.current_key_idx+1}/{len(self.api_keys)}"
                        last_error = err_label
                        time.sleep(1.0)
                        continue

                    jitter = random.uniform(0.5, 2.0)
                    wait_time = min(60.0, (2 ** attempt) + jitter)
                    err_label = "HTTP 429 (Rate Limit)" if response.status_code == 429 else f"HTTP {response.status_code} (High Traffic / Server Busy)"
                    last_error = f"{err_label} ở Judge, tạm nghỉ {wait_time:.1f}s..."
                    time.sleep(wait_time)
                    continue
                else:
                    last_error = f"HTTP {response.status_code}: {response.text[:150]}"
                    time.sleep(1.5)

            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as net_err:
                wait_time = min(60.0, (2 ** attempt) + random.uniform(1.0, 3.0))
                last_error = f"Lỗi mạng Judge ({net_err}), nghỉ {wait_time:.1f}s..."
                time.sleep(wait_time)
            except Exception as e:
                last_error = str(e)
                time.sleep(2.0)

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        raise RuntimeError(
            f"LỖI DỪNG PIPELINE: GeminiJudgeClient ({self.model}) thất bại sau {self.max_retries} lần thử!\n"
            f"Nguyên nhân: {last_error}"
        )


class GeminiProxyJudgeClient(GeminiJudgeClient):
    """
    LLM Judge Client RIÊNG BIỆT dành cho proxy bên thứ ba (ví dụ api.shopaikey.com).
    Tách biệt hoàn toàn khỏi pool Google API keys chính thức để đảm bảo an toàn hệ thống,
    không làm xáo trộn luồng cấu hình chính.
    Đọc cấu hình riêng từ GEMINI_PROXY_API_KEY và GEMINI_PROXY_BASE_URL trong .env.
    """
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: str = "gemini-3.5-flash-lite",
        max_retries: int = 8,
        timeout_sec: float = 25.0,
    ) -> None:
        resolved_key = api_key or os.getenv("GEMINI_PROXY_API_KEY")
        resolved_base_url = base_url or os.getenv("GEMINI_PROXY_BASE_URL", "https://api.shopaikey.com")

        if (not resolved_key or not resolved_base_url) and os.path.exists(".env"):
            try:
                with open(".env", "r", encoding="utf-8") as f:
                    for line in f:
                        line_s = line.strip()
                        if line_s.startswith("GEMINI_PROXY_API_KEY="):
                            k_val = line_s.split("=", 1)[1].strip().strip('"').strip("'")
                            if k_val:
                                resolved_key = k_val
                        elif line_s.startswith("GEMINI_PROXY_BASE_URL="):
                            u_val = line_s.split("=", 1)[1].strip().strip('"').strip("'")
                            if u_val:
                                resolved_base_url = u_val
            except Exception:
                pass

        if not resolved_key:
            raise RuntimeError("GEMINI_PROXY_API_KEY chưa được cấu hình trong .env hoặc môi trường!")

        super().__init__(
            api_key=resolved_key,
            api_keys=[resolved_key],
            base_url=resolved_base_url,
            model=model,
            max_retries=max_retries,
            timeout_sec=timeout_sec,
        )


# ==============================================================================
# 3. LEXICAL TOKEN OVERLAP F1 (CHUẨN LOCOMO / SQUAD)
# ==============================================================================

def normalize_text(s: str) -> str:
    """Chuẩn hóa chuỗi văn bản: lowercase, xóa dấu câu, mạo từ và khoảng trắng thừa."""
    def remove_articles(text: str) -> str:
        return re.sub(r"\b(a|an|the)\b", " ", text)

    def white_space_fix(text: str) -> str:
        return " ".join(text.split())

    def remove_punc(text: str) -> str:
        exclude = set(string.punctuation)
        return "".join(ch for ch in text if ch not in exclude)

    def lower(text: str) -> str:
        return text.lower()

    return white_space_fix(remove_articles(remove_punc(lower(s))))


def compute_token_f1(prediction: str, ground_truth: str) -> float:
    """Tính toán F1 token overlap giữa câu trả lời dự đoán và ground truth."""
    pred_tokens = normalize_text(prediction).split()
    gt_tokens = normalize_text(ground_truth).split()

    if not pred_tokens or not gt_tokens:
        return 1.0 if pred_tokens == gt_tokens else 0.0

    common = collections.Counter(pred_tokens) & collections.Counter(gt_tokens)
    num_same = sum(common.values())
    if num_same == 0:
        return 0.0

    precision = 1.0 * num_same / len(pred_tokens)
    recall = 1.0 * num_same / len(gt_tokens)
    f1 = (2 * precision * recall) / (precision + recall)
    return float(f1)


# ==============================================================================
# 4. QUY TRÌNH THẨM ĐỊNH CON NGƯỜI (HUMAN VERIFICATION PROTOCOL)
# ==============================================================================

def sample_for_human_verification(
    results: List[Dict[str, Any]],
    sample_size: int = 20,
    seed: int = 42
) -> List[Dict[str, Any]]:
    """Rút ngẫu nhiên tối thiểu 20 câu để phục vụ thẩm định chéo thủ công."""
    import random
    rng = random.Random(seed)
    shuffled = list(results)
    rng.shuffle(shuffled)
    selected = shuffled[:sample_size]
    return [
        {
            "id": r.get("uid", f"qa_{i}"),
            "config": r.get("config", ""),
            "cat_num": r.get("cat_num", 0),
            "question": r.get("question", ""),
            "ground_truth": r.get("ground_truth_answer", ""),
            "prediction": r.get("prediction_text", ""),
            "judge_verdict": "YES" if r.get("is_correct") else "NO",
            "f1_score": round(r.get("token_f1", 0.0), 4),
            "human_verdict": None,  # Dành cho người kiểm tra thủ công điền vào
            "human_notes": ""
        }
        for i, r in enumerate(selected, 1)
    ]
