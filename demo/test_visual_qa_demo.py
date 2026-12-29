r"""
Automated Visual QA & Functional E2E Audit for TLCN Web Demo (1920x1080 Full HD).
Starts FastAPI uvicorn on 127.0.0.1:8000, runs Playwright Chromium across all 8 steps + #5 Mirage + LIVE P07/P05,
verifies 0 console/network errors, eval_mode=True & Δ=0, zero outer page scroll, and zero legacy Double-Truncation numbers.
Captures 9 screenshots into C:\ncTLCN\demo\qa_renders\ and shuts down uvicorn cleanly.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import List

import requests
from playwright.sync_api import sync_playwright

DEMO_DIR = Path(r"C:\ncTLCN\demo")
BACKEND_DIR = DEMO_DIR / "backend"
QA_DIR = DEMO_DIR / "qa_renders"
QA_DIR.mkdir(parents=True, exist_ok=True)

BASE_URL = "http://127.0.0.1:8000"
LEGACY_FORBIDDEN = [
    "36,59",
    "29,00",
    "295,5",
    "632,8",
    "-29,4%",
    "−29,4%",
    "thanh tra",
    "zero-hardcode",
    "ai research workbench",
    "bàn làm việc trực quan",
    "trung thực",
    "minh bạch",
    "cứu hồi",
    "x-ray",
]


def wait_for_server(timeout_s: float = 90.0) -> dict:
    t0 = time.time()
    last_err = ""
    while time.time() - t0 < timeout_s:
        try:
            r = requests.get(f"{BASE_URL}/api/health", timeout=35)
            if r.status_code == 200:
                return r.json()
        except Exception as e:
            last_err = str(e)
        time.sleep(1.0)
    raise RuntimeError(f"Server did not become ready in {timeout_s}s: {last_err}")


def main() -> int:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    print("[1/4] Starting FastAPI uvicorn server on 127.0.0.1:8000 ...")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=str(BACKEND_DIR),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    console_errors: List[str] = []
    failed_requests: List[str] = []
    page_reports: List[dict] = []

    try:
        health = wait_for_server(90.0)
        print(f"      Health OK: eval_mode={health['eval_mode']}, epi={health['chromadb']['episodic_count']}, sem={health['chromadb']['semantic_count']}")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1920, "height": 1080})
            page = context.new_page()

            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            page.on(
                "response",
                lambda res: failed_requests.append(f"{res.status} {res.url}")
                if res.status >= 400
                else None,
            )

            print("[2/4] Opening http://127.0.0.1:8000/ at 1920x1080 ...")
            page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(800)

            def audit_and_capture(tag: str, filename: str) -> None:
                page.wait_for_timeout(700)
                body_text = page.inner_text("body")
                scroll_h = page.evaluate("document.documentElement.scrollHeight")
                client_h = page.evaluate("document.documentElement.clientHeight")
                has_eval = ("eval_mode = True" in body_text) and ("Δ = 0 bản ghi" in body_text)
                body_lower = body_text.lower()
                forbidden_hits = [s for s in LEGACY_FORBIDDEN if s in body_lower]

                out_path = QA_DIR / filename
                page.screenshot(path=str(out_path), full_page=False)
                rep = {
                    "tag": tag,
                    "file": str(out_path),
                    "scrollHeight": scroll_h,
                    "clientHeight": client_h,
                    "no_outer_scroll": scroll_h <= client_h + 5,
                    "has_eval_delta_zero": has_eval,
                    "forbidden_hits": forbidden_hits,
                }
                page_reports.append(rep)
                print(
                    f"      [CAPTURE] {tag:16s} -> {filename:20s} | scroll={scroll_h}/{client_h} | evalΔ0={has_eval} | forbidden={forbidden_hits}"
                )

            # Step 1 (default view)
            audit_and_capture("Step 1", "step_01.png")

            # Steps 2..8
            step_clicks = [
                ("Step 2", "B2 P07 RETRIEVE", "step_02.png"),
                ("Step 3", "B3 P05 SKIP", "step_03.png"),
                ("Step 4 (Main)", "B4 Tầng 2 Cut 1", "step_04.png"),
                ("Step 5", "B5 OOD N=400", "step_05.png"),
                ("Step 6", "B6 Pareto C2/C5/C9", "step_06.png"),
                ("Step 7", "B7 P01 Semantic", "step_07.png"),
                ("Step 8", "B8 Tổng kết", "step_08.png"),
            ]

            for tag, btn_text, fname in step_clicks:
                page.get_by_role("button", name=btn_text).click()
                page.wait_for_load_state("networkidle")
                audit_and_capture(tag, fname)
                if tag == "Step 4 (Main)":
                    page.get_by_role("button", name="#5 Xem thêm: MIRAGE (conv-42)").click()
                    page.wait_for_load_state("networkidle")
                    audit_and_capture("Step 4 (Mirage)", "step_04_mirage.png")

            # [3/4] Verify LIVE mode on P07 & P05
            print("[3/4] Testing LIVE mode on P07 (RETRIEVE) and P05 (SKIP) ...")
            page.get_by_role("button", name="B2 P07 RETRIEVE").click()
            page.wait_for_load_state("networkidle")
            page.get_by_role("button", name="LIVE", exact=True).click()
            page.wait_for_function(
                "() => document.body.innerText.includes('Nguồn: LIVE') || document.body.innerText.includes('Nguồn: LIVE_ERROR')",
                timeout=45000,
            )
            live_p07_text = page.inner_text("body")
            live_p07_ok = ("Nguồn: LIVE" in live_p07_text) and ("Δ = 0 bản ghi" in live_p07_text)
            print(f"      [LIVE P07] ok={live_p07_ok}")

            page.get_by_role("button", name="B3 P05 SKIP").click()
            page.wait_for_function(
                "() => document.body.innerText.includes('SKIP (0 đoạn)') && document.body.innerText.includes('Nguồn: LIVE')",
                timeout=45000,
            )
            live_p05_text = page.inner_text("body")
            live_p05_ok = ("Nguồn: LIVE" in live_p05_text) and ("Δ = 0 bản ghi" in live_p05_text)
            print(f"      [LIVE P05] ok={live_p05_ok}")

            browser.close()

        summary = {
            "console_errors": console_errors,
            "failed_requests": failed_requests,
            "live_p07_ok": live_p07_ok,
            "live_p05_ok": live_p05_ok,
            "pages": page_reports,
        }
        (QA_DIR / "visual_qa_report.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        print("[4/4] Summary:")
        print(f"      Console errors : {len(console_errors)}")
        print(f"      Failed requests: {len(failed_requests)}")
        all_no_scroll = all(r["no_outer_scroll"] for r in page_reports)
        all_eval = all(r["has_eval_delta_zero"] for r in page_reports)
        all_clean_num = all(len(r["forbidden_hits"]) == 0 for r in page_reports)
        print(f"      All no-scroll  : {all_no_scroll}")
        print(f"      All eval_mode  : {all_eval}")
        print(f"      Zero legacy num: {all_clean_num}")
        print(f"      LIVE P07/P05   : {live_p07_ok} / {live_p05_ok}")

        if console_errors:
            print("CONSOLE ERRORS:", console_errors)
        if failed_requests:
            print("FAILED REQUESTS:", failed_requests)

        ok = (
            len(console_errors) == 0
            and len(failed_requests) == 0
            and all_no_scroll
            and all_eval
            and all_clean_num
            and live_p07_ok
            and live_p05_ok
        )
        return 0 if ok else 1

    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        print("      Uvicorn server stopped cleanly.")


if __name__ == "__main__":
    raise SystemExit(main())
