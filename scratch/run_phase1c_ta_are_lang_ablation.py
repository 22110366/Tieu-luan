"""
Script: scratch/run_phase1c_ta_are_lang_ablation.py
Nhiệm vụ 1C: Mini-ablation kiểm chứng tác động của việc đồng bộ ngôn ngữ Prompt Trọng tài Tầng 2
(`build_ta_are_prompt(..., prompt_lang="en")` vs `"vi"` cũ) trên đúng toàn bộ tập turn đi vào
Tầng 2 của:
  - Cut 1 (N = 210 turns của C5 trên Lát cắt 1)
  - Cut 2 (N = 43 turns của C5 trên Lát cắt 2 OOD)

Đo lường:
  - Tỷ lệ dự đoán YES (RETRIEVE) vs NO (SKIP) giữa VI và EN
  - Mức độ đồng thuận và các ca đảo nhãn (VI=YES -> EN=NO và VI=NO -> EN=YES)
  - Số ca TN / FN trên nhánh SKIP (đối chiếu với nhãn thực tế và kết quả QA thực đo của C4/C5/C2)
  - Số gating tokens trung bình/turn (VI vs EN) và % tiết kiệm phụ phí Tầng 2
  - Độ trễ trung bình và tác động dự kiến lên QA Accuracy tổng thể trên Cut 1 & Cut 2.

Xuất:
  - data/phase1c_ta_are_en_ablation_logs.jsonl
  - data/phase1c_ta_are_en_ablation_summary.json
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sys
import time
from typing import Any, Dict, List, Tuple

import requests

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"c:\ncTLCN")

from dotenv import load_dotenv
load_dotenv(r"c:\ncTLCN\.env")

from retrieval_gating import build_ta_are_prompt

CUT1_RUN1_PATH = r"c:\ncTLCN\data\stage_c_run1_results.jsonl"
CUT1_RUN2_PATH = r"c:\ncTLCN\data\stage_c_run2_results.jsonl"
CUT2_PATH = r"c:\ncTLCN\data\stage_c_cut2_results.jsonl"

OUT_JSONL = r"c:\ncTLCN\data\phase1c_ta_are_en_ablation_logs.jsonl"
OUT_SUMMARY = r"c:\ncTLCN\data\phase1c_ta_are_en_ablation_summary.json"


def load_jsonl(path: str) -> List[Dict[str, Any]]:
    out = []
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    out.append(json.loads(line))
    return out


def save_jsonl_atomic(path: str, records: List[Dict[str, Any]]) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def get_google_keys() -> List[str]:
    keys = []
    for kname in ["GEMINI_ARBITRATOR_API_KEY"] + [f"GEMINI_API_KEY_{i}" for i in range(1, 15)] + ["GEMINI_API_KEY"]:
        val = os.getenv(kname, "").strip()
        if val and val not in keys:
            keys.append(val)
    return keys


class ResilientArbitratorCaller:
    """Ưu tiên 100% Google Direct keys (rotate + circuit breaker), chỉ fallback Proxy nếu cạn quota."""

    def __init__(self, google_keys: List[str]) -> None:
        self.google_keys = google_keys
        self.proxy_url = (os.getenv("GEMINI_PROXY_BASE_URL") or "https://api.shopaikey.com").rstrip("/")
        self.proxy_key = (os.getenv("GEMINI_PROXY_API_KEY") or os.getenv("SHOPAIKEY_PROXY_KEY") or "").strip()
        self.model = "gemini-3.5-flash-lite"
        self.key_idx = 0
        self.google_cooldown_until = 0.0
        self.google_consec_fails = 0
        self.stats = {"google_direct": 0, "proxy_shopaikey": 0, "errors": 0}

    def call(self, prompt: str) -> Tuple[str, int, int, float, str]:
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.0, "maxOutputTokens": 10},
        }
        now = time.time()
        # 1. Thử Google Direct trước
        if self.google_keys and now >= self.google_cooldown_until:
            for _ in range(min(4, len(self.google_keys))):
                key = self.google_keys[self.key_idx % len(self.google_keys)]
                self.key_idx += 1
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={key}"
                t0 = time.perf_counter()
                try:
                    resp = requests.post(url, json=payload, timeout=20.0)
                    lat_ms = (time.perf_counter() - t0) * 1000.0
                    if resp.status_code == 200:
                        data = resp.json()
                        cands = data.get("candidates", [])
                        if cands:
                            parts = cands[0].get("content", {}).get("parts", [])
                            raw = " ".join(p.get("text", "") for p in parts if p.get("text")).strip().upper()
                            has_yes = bool(re.search(r"\bYES\b|\[YES\]", raw))
                            has_no = bool(re.search(r"\bNO\b|\[NO\]", raw))
                            if has_yes != has_no:
                                usage = data.get("usageMetadata", {})
                                tin = int(usage.get("promptTokenCount", max(1, len(prompt) // 4)))
                                tout = int(usage.get("candidatesTokenCount", 1))
                                self.google_consec_fails = 0
                                self.stats["google_direct"] += 1
                                return ("YES" if has_yes else "NO"), tin, tout, lat_ms, "google_direct"
                    elif resp.status_code == 429:
                        self.google_consec_fails += 1
                        time.sleep(0.8)
                        continue
                except Exception:
                    self.google_consec_fails += 1
                    time.sleep(0.8)
            if self.google_consec_fails >= 4:
                self.google_cooldown_until = time.time() + 180.0

        # 2. Fallback Proxy Shopaikey nếu Google hết quota
        if self.proxy_key:
            url = f"{self.proxy_url}/v1beta/models/{self.model}:generateContent"
            headers = {"Authorization": f"Bearer {self.proxy_key}", "Content-Type": "application/json"}
            for _ in range(3):
                t0 = time.perf_counter()
                try:
                    resp = requests.post(url, headers=headers, json=payload, timeout=25.0)
                    lat_ms = (time.perf_counter() - t0) * 1000.0
                    if resp.status_code == 200:
                        data = resp.json()
                        cands = data.get("candidates", [])
                        if cands:
                            parts = cands[0].get("content", {}).get("parts", [])
                            raw = " ".join(p.get("text", "") for p in parts if p.get("text")).strip().upper()
                            has_yes = bool(re.search(r"\bYES\b|\[YES\]", raw))
                            has_no = bool(re.search(r"\bNO\b|\[NO\]", raw))
                            if has_yes != has_no:
                                usage = data.get("usageMetadata", {})
                                tin = int(usage.get("promptTokenCount", max(1, len(prompt) // 4)))
                                tout = int(usage.get("candidatesTokenCount", 1))
                                self.stats["proxy_shopaikey"] += 1
                                return ("YES" if has_yes else "NO"), tin, tout, lat_ms, "proxy_shopaikey"
                except Exception:
                    time.sleep(1.0)

        self.stats["errors"] += 1
        raise RuntimeError(f"Arbitrator failed on prompt: {prompt[:120]}")


def evaluate_cut_summary(cut_label: str, recs: List[Dict[str, Any]], total_cut_n: int) -> Dict[str, Any]:
    n = len(recs)
    vi_yes = sum(1 for r in recs if r["vi_decision"] == "YES")
    vi_no = n - vi_yes
    en_yes = sum(1 for r in recs if r["en_decision"] == "YES")
    en_no = n - en_yes

    both_yes = sum(1 for r in recs if r["vi_decision"] == "YES" and r["en_decision"] == "YES")
    both_no = sum(1 for r in recs if r["vi_decision"] == "NO" and r["en_decision"] == "NO")
    vi_yes_en_no = [r for r in recs if r["vi_decision"] == "YES" and r["en_decision"] == "NO"]
    vi_no_en_yes = [r for r in recs if r["vi_decision"] == "NO" and r["en_decision"] == "YES"]

    # TN / FN trên nhánh SKIP của VI và EN:
    # - Một ca SKIP được xem là True Negative (TN) nếu câu trả lời khi SKIP (C4/C5 SKIP) ĐÚNG (hoặc không kém RETRIEVE),
    #   và là False Negative (FN) nếu khi SKIP bị SAI (is_correct_skip == False).
    #   Lưu ý: trên Cut 1, 12 ca SKIP của VI có is_correct thật ở C5 (4 TN, 8 FN).
    #   Đối với các ca VI=YES -> EN=NO: nếu s1 < 0.48 thì C4 đã chạy SKIP thật trên chính câu đó (ta có nhãn đúng/sai thật của C4!).
    vi_skip_recs = [r for r in recs if r["vi_decision"] == "NO"]
    vi_skip_tn = sum(1 for r in vi_skip_recs if r["c5_vi_is_correct"])
    vi_skip_fn = len(vi_skip_recs) - vi_skip_tn

    en_skip_recs = [r for r in recs if r["en_decision"] == "NO"]
    en_skip_tn = 0
    en_skip_fn = 0
    en_skip_unknown = 0
    for r in en_skip_recs:
        if r["vi_decision"] == "NO":
            if r["c5_vi_is_correct"]:
                en_skip_tn += 1
            else:
                en_skip_fn += 1
        elif r["c4_decision"] == "SKIP":
            if r["c4_is_correct"]:
                en_skip_tn += 1
            else:
                en_skip_fn += 1
        else:
            en_skip_unknown += 1

    # Ước tính tác động Accuracy tổng thể trên toàn bộ lát cắt:
    # - Nếu VI=NO -> EN=YES: từ c5_vi_is_correct (SKIP) chuyển sang RETRIEVE (dùng c2_is_correct làm cận trên tham chiếu)
    # - Nếu VI=YES -> EN=NO: từ c5_vi_is_correct (RETRIEVE) chuyển sang SKIP (dùng c4_is_correct nếu C4 SKIP)
    delta_correct_est = 0
    for r in vi_yes_en_no:
        if r["c4_decision"] == "SKIP":
            delta_correct_est += (1 if r["c4_is_correct"] else 0) - (1 if r["c5_vi_is_correct"] else 0)
    for r in vi_no_en_yes:
        delta_correct_est += (1 if r["c2_is_correct"] else 0) - (1 if r["c5_vi_is_correct"] else 0)

    avg_vi_tok = sum(r["vi_gating_tokens"] for r in recs) / n
    avg_en_tok = sum(r["en_gating_tokens"] for r in recs) / n
    tok_saving_pct = (avg_vi_tok - avg_en_tok) / avg_vi_tok * 100.0 if avg_vi_tok > 0 else 0.0
    avg_en_lat = sum(r["en_latency_ms"] for r in recs) / n

    return {
        "cut": cut_label,
        "n_tier2": n,
        "total_cut_questions": total_cut_n,
        "vi_yes_count": vi_yes,
        "vi_yes_pct": round(vi_yes / n * 100.0, 2),
        "vi_skip_count": vi_no,
        "vi_skip_pct": round(vi_no / n * 100.0, 2),
        "en_yes_count": en_yes,
        "en_yes_pct": round(en_yes / n * 100.0, 2),
        "en_skip_count": en_no,
        "en_skip_pct": round(en_no / n * 100.0, 2),
        "agreement_count": both_yes + both_no,
        "agreement_pct": round((both_yes + both_no) / n * 100.0, 2),
        "both_yes": both_yes,
        "both_no": both_no,
        "flip_vi_yes_to_en_no": len(vi_yes_en_no),
        "flip_vi_no_to_en_yes": len(vi_no_en_yes),
        "vi_skip_tn": vi_skip_tn,
        "vi_skip_fn": vi_skip_fn,
        "en_skip_tn": en_skip_tn,
        "en_skip_fn": en_skip_fn,
        "en_skip_unobserved_mirage": en_skip_unknown,
        "avg_vi_gating_tokens": round(avg_vi_tok, 2),
        "avg_en_gating_tokens": round(avg_en_tok, 2),
        "gating_token_reduction_pct": round(tok_saving_pct, 2),
        "avg_en_latency_ms": round(avg_en_lat, 1),
        "projected_delta_correct_on_cut": delta_correct_est,
        "projected_delta_acc_pct_on_cut": round(delta_correct_est / total_cut_n * 100.0, 2),
        "flipped_cases_vi_yes_to_en_no": [
            {
                "uid": r["uid"],
                "category": r["category"],
                "query": r["query"],
                "c5_vi_correct": r["c5_vi_is_correct"],
                "c4_decision": r["c4_decision"],
                "c4_correct": r["c4_is_correct"],
            }
            for r in vi_yes_en_no
        ],
        "flipped_cases_vi_no_to_en_yes": [
            {
                "uid": r["uid"],
                "category": r["category"],
                "query": r["query"],
                "c5_vi_correct": r["c5_vi_is_correct"],
                "c2_correct": r["c2_is_correct"],
            }
            for r in vi_no_en_yes
        ],
    }


def main():
    print("=" * 95)
    print("NHIỆM VỤ 1C: MINI-ABLATION NGÔN NGỮ PROMPT TẦNG 2 (TA-ARE VI vs EN)")
    print("=" * 95)

    # Nạp log gốc Cut 1 & Cut 2
    run1 = load_jsonl(CUT1_RUN1_PATH)
    run2 = load_jsonl(CUT1_RUN2_PATH)
    cut2 = load_jsonl(CUT2_PATH)

    cut1_c2 = {r["uid"]: r for r in run1 if r["config"] == "C2_ALWAYS_RETRIEVE_TOP_K"}
    cut1_c4 = {r["uid"]: r for r in run2 if r["config"] == "C4_SINGLE_THRESHOLD"}
    cut1_c5 = [r for r in run2 if r["config"] == "C5_PROPOSED_V1_STRICT" and int(r.get("gating_tokens", 0)) > 0]

    cut2_c2 = {r["uid"]: r for r in cut2 if r["config"] == "C2_ALWAYS_RETRIEVE_TOP_K"}
    cut2_c4 = {r["uid"]: r for r in cut2 if r["config"] == "C4_SINGLE_THRESHOLD"}
    cut2_c5 = [r for r in cut2 if r["config"] == "C5_PROPOSED_V1_STRICT" and int(r.get("gating_tokens", 0)) > 0]

    print(f"[*] Tập Tầng 2 tìm thấy: Cut 1 = {len(cut1_c5)} turns | Cut 2 = {len(cut2_c5)} turns (Tổng = {len(cut1_c5) + len(cut2_c5)})")
    assert len(cut1_c5) == 210, f"Expected 210 Tier-2 turns in Cut 1, got {len(cut1_c5)}"
    assert len(cut2_c5) == 43, f"Expected 43 Tier-2 turns in Cut 2, got {len(cut2_c5)}"

    # Checkpoint resume
    existing = load_jsonl(OUT_JSONL)
    done_map: Dict[Tuple[str, str], Dict[str, Any]] = {(r["cut"], r["uid"]): r for r in existing}
    caller = ResilientArbitratorCaller(get_google_keys())

    work_items: List[Tuple[str, Dict[str, Any], Dict[str, Any], Dict[str, Any]]] = []
    for r in cut1_c5:
        work_items.append(("cut1", r, cut1_c4[r["uid"]], cut1_c2[r["uid"]]))
    for r in cut2_c5:
        work_items.append(("cut2", r, cut2_c4[r["uid"]], cut2_c2[r["uid"]]))

    t0 = time.time()
    all_records: List[Dict[str, Any]] = list(existing)
    new_calls = 0

    for idx, (cut_tag, r5, r4, r2) in enumerate(work_items, 1):
        uid = r5["uid"]
        if (cut_tag, uid) in done_map:
            continue

        query = r5["query"]
        prompt_en = build_ta_are_prompt(
            query=query,
            recent_gist=None,
            current_date="2026-10-25",
            prompt_lang="en",
        )
        en_dec, en_tin, en_tout, en_lat, api_src = caller.call(prompt_en)
        vi_dec = "YES" if r5["gating_decision"] == "RETRIEVE" else "NO"

        rec = {
            "cut": cut_tag,
            "uid": uid,
            "category": r5.get("category", ""),
            "query": query,
            "s_1": r5.get("gating_s1", 0.0),
            "vi_decision": vi_dec,
            "vi_gating_tokens": int(r5.get("gating_tokens", 0)),
            "en_decision": en_dec,
            "en_gating_tokens": int(en_tin + en_tout),
            "en_tokens_in": int(en_tin),
            "en_tokens_out": int(en_tout),
            "en_latency_ms": round(float(en_lat), 2),
            "en_api_source": api_src,
            "c5_vi_is_correct": r5.get("judge_decision") == "YES",
            "c4_decision": r4.get("gating_decision", ""),
            "c4_is_correct": r4.get("judge_decision") == "YES",
            "c2_is_correct": r2.get("judge_decision") == "YES",
        }
        all_records.append(rec)
        done_map[(cut_tag, uid)] = rec
        new_calls += 1

        if new_calls % 20 == 0:
            save_jsonl_atomic(OUT_JSONL, all_records)
            print(f"  [1C] {idx}/{len(work_items)} | new_calls={new_calls} | sources={caller.stats} | elapsed={time.time()-t0:.1f}s")

    save_jsonl_atomic(OUT_JSONL, all_records)

    cut1_recs = [r for r in all_records if r["cut"] == "cut1"]
    cut2_recs = [r for r in all_records if r["cut"] == "cut2"]

    summary = {
        "timestamp": datetime.datetime.now().isoformat(),
        "model": "gemini-3.5-flash-lite",
        "temperature": 0.0,
        "api_sources": caller.stats,
        "cut1": evaluate_cut_summary("Cut 1 (N=210 Tier-2 / 1.782 total)", cut1_recs, 1782),
        "cut2": evaluate_cut_summary("Cut 2 OOD (N=43 Tier-2 / 400 total)", cut2_recs, 400),
    }
    with open(OUT_SUMMARY, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 95)
    print("KẾT QUẢ MINI-ABLATION 1C (TA-ARE VI vs EN):")
    for tag in ("cut1", "cut2"):
        s = summary[tag]
        print(
            f"  [{s['cut']}] VI: YES={s['vi_yes_count']} ({s['vi_yes_pct']}%), SKIP={s['vi_skip_count']} (TN={s['vi_skip_tn']}, FN={s['vi_skip_fn']}), Tok={s['avg_vi_gating_tokens']} | "
            f"EN: YES={s['en_yes_count']} ({s['en_yes_pct']}%), SKIP={s['en_skip_count']} (TN={s['en_skip_tn']}, FN={s['en_skip_fn']}), Tok={s['avg_en_gating_tokens']} (-{s['gating_token_reduction_pct']}%), Lat={s['avg_en_latency_ms']}ms | "
            f"Agree={s['agreement_pct']}% | Est ΔAcc={s['projected_delta_acc_pct_on_cut']:+.2f}% ({s['projected_delta_correct_on_cut']:+d} câu)"
        )
    print(f"[SAVED] {OUT_JSONL}")
    print(f"[SAVED] {OUT_SUMMARY}")
    print("=" * 95)


if __name__ == "__main__":
    main()
