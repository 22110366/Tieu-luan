import time
import requests
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
for _ in range(30):
    try:
        r = requests.get(f"{BASE}/api/health", timeout=35)
        if r.status_code == 200:
            break
    except Exception:
        time.sleep(1)

resp = requests.post(
    f"{BASE}/api/query",
    json={
        "query": "What programming languages has James worked with?",
        "config": "C9",
        "session_id": "conv-47",
        "mode": "live",
        "preset_id": "P07",
    },
    timeout=90,
)
assert resp.status_code == 200, resp.text
d = resp.json()
print(
    "API C9 LIVE:",
    {
        "source_badge": d["source_badge"],
        "config": d["config"],
        "scores_len": len(d["scores"]),
        "s_1": d["s_1"],
        "delta_s": d["delta_s"],
        "k_star": d["k_star"],
        "k_final": d["k_final"],
        "kept_len": len(d["kept_chunks"]),
        "dropped_len": len(d["dropped_chunks"]),
        "pool_total": len(d["kept_chunks"]) + len(d["dropped_chunks"]),
        "prompt_tokens": d["prompt_tokens"],
        "db_delta": d["db_delta"],
    },
)
assert d["source_badge"] == "LIVE"
assert len(d["scores"]) == 5
assert d["k_final"] >= 6
assert len(d["kept_chunks"]) == d["k_final"]
assert len(d["kept_chunks"]) + len(d["dropped_chunks"]) == 20
assert d["db_delta"] == 0

errs = []
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    page = b.new_page(viewport={"width": 1920, "height": 1080})
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.goto(BASE, wait_until="networkidle")
    page.get_by_role("button", name="B2 P07 RETRIEVE").click()
    page.wait_for_load_state("networkidle")
    page.get_by_role("button", name="C9", exact=True).click()
    page.get_by_role("button", name="Chạy truy vấn").click()
    page.wait_for_function(
        "() => document.body.innerText.includes('Nguồn: LIVE') && document.body.innerText.includes('K_min=6, N=20')",
        timeout=60000,
    )
    page.wait_for_timeout(500)
    txt = page.inner_text("body")
    assert "NGỮ CẢNH HẬU TRUY XUẤT (ADAPTIVE-K, K_MIN = 6, POOL N = 20)" in txt
    assert "Δ = 0 bản ghi" in txt
    page.screenshot(path=r"C:\ncTLCN\demo\qa_renders\test_c9_p07_live.png", full_page=False)
    b.close()

print("PLAYWRIGHT UI C9 LIVE: console_errors =", len(errs))
assert len(errs) == 0
print("ALL C9 LIVE CHECKS PASSED 100%!")
