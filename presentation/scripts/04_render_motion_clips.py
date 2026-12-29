r"""
Step 3 (Part C): Render 2 smooth 60fps MP4 motion clips (PowerPoint Windows H.264 yuv420p)
using HTML/SVG + Playwright headless Chromium + FFmpeg, plus representative PNG posters:
  1. assets/motion/anim_s07_dual_probe_mirage.mp4 (+ _poster.png)
  2. assets/motion/anim_s08_adaptive_k_cut.mp4 (+ _poster.png)
"""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_DIR = Path(r"C:\ncTLCN\presentation")
PROFILE = json.loads((BASE_DIR / "data" / "theme_profile.json").read_text(encoding="utf-8"))
C = PROFILE["brand_colors"]
MOTION_DIR = BASE_DIR / "assets" / "motion"
MOTION_DIR.mkdir(parents=True, exist_ok=True)
QA_DIR = BASE_DIR / "qa_renders" / "motion_frames"
QA_DIR.mkdir(parents=True, exist_ok=True)

FFMPEG = shutil.which("ffmpeg")
assert FFMPEG, "ffmpeg not found on PATH"

# Deterministic 60fps virtual-clock renderer (crisp vector SVG, exact 510 frames = 8.5s)
FPS = 60
DURATION_S = 8.5
TOTAL_FRAMES = int(FPS * DURATION_S)  # 510 frames
W, H = 960, 540  # 16:9 HD clean aspect matching slide right-column / content box


HTML_S07_MIRAGE = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8"/>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', sans-serif; }}
  body {{ width: {W}px; height: {H}px; background: #FFFFFF; overflow: hidden; display: flex; flex-direction: column; padding: 20px 28px; }}
  .hdr {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }}
  .title {{ font-size: 22px; font-weight: 700; color: {C['primary_blue']}; }}
  .pill {{ padding: 6px 16px; border-radius: 999px; font-size: 15px; font-weight: 700; color: #FFFFFF; background: {C['primary_blue']}; }}
  .main {{ flex: 1; display: flex; gap: 24px; align-items: stretch; }}
  .chart-wrap {{ flex: 1.55; position: relative; border: 1.5px solid {C['border_gray']}; border-radius: 14px; background: #FAFBFD; padding: 16px; }}
  .info-wrap {{ flex: 1; display: flex; flex-direction: column; justify-content: space-between; gap: 12px; }}
  .card {{ border: 1.5px solid {C['border_gray']}; border-radius: 12px; padding: 14px 16px; background: #FFFFFF; }}
  .card-lbl {{ font-size: 13px; color: {C['muted_text']}; font-weight: 600; text-transform: uppercase; letter-spacing: 0.4px; }}
  .card-val {{ font-size: 28px; font-weight: 800; color: {C['dark_text']}; margin-top: 4px; }}
  .card-sub {{ font-size: 13.5px; color: {C['muted_text']}; margin-top: 4px; }}
  .verdict {{ border-radius: 14px; padding: 16px; color: #FFFFFF; font-weight: 700; font-size: 17px; line-height: 1.38; text-align: center; }}
  .foot {{ margin-top: 10px; font-size: 13px; color: {C['muted_text']}; text-align: center; }}
</style>
</head>
<body>
  <div class="hdr">
    <div class="title" id="hdrTitle">Kịch bản 1: Đỉnh cao, dốc rõ (Truy xuất tin cậy)</div>
    <div class="pill" id="hdrPill">TẦNG 1 — 0 TOKEN LLM</div>
  </div>
  <div class="main">
    <div class="chart-wrap">
      <svg id="svg" viewBox="0 0 620 370" width="100%" height="100%">
        <!-- Grid lines -->
        <line x1="55" y1="315" x2="495" y2="315" stroke="#CBD5E1" stroke-width="1.5"/>
        <line x1="55" y1="225" x2="495" y2="225" stroke="#E2E8F0" stroke-dasharray="4 4"/>
        <line x1="55" y1="135" x2="495" y2="135" stroke="#E2E8F0" stroke-dasharray="4 4"/>
        <!-- Threshold tau_high = 0.48 (y = 315 - 0.48/0.70*260 = 136.7) -->
        <line x1="55" y1="136.7" x2="498" y2="136.7" stroke="{C['primary_blue']}" stroke-width="2" stroke-dasharray="6 4"/>
        <text x="504" y="138" text-anchor="start" font-size="13.5" font-weight="700" fill="{C['primary_blue']}">τ_high = 0,48</text>
        <!-- Threshold tau_low = 0.44 (y = 315 - 0.44/0.70*260 = 151.6) -->
        <line x1="55" y1="151.6" x2="498" y2="151.6" stroke="{C['muted_text']}" stroke-width="1.5" stroke-dasharray="3 4"/>
        <text x="504" y="159" text-anchor="start" font-size="12.5" font-weight="600" fill="{C['muted_text']}">τ_low = 0,44</text>
        <!-- Y axis labels -->
        <text x="46" y="319" text-anchor="end" font-size="12" fill="#475569">0,00</text>
        <text x="46" y="140" text-anchor="end" font-size="12" fill="#475569">0,48</text>
        <text x="46" y="60" text-anchor="end" font-size="12" fill="#475569">0,70</text>

        <!-- 5 bars s1..s5 -->
        <g id="bars"></g>
        <!-- Delta s bracket between bar 1 and bar 5 -->
        <line id="dsTop" x1="108" y1="100" x2="478" y2="100" stroke="{C['teal_accent']}" stroke-width="2" stroke-dasharray="4 3"/>
        <line id="dsVert" x1="478" y1="100" x2="478" y2="150" stroke="{C['teal_accent']}" stroke-width="3"/>
        <line id="dsLead" x1="360" y1="54" x2="360" y2="100" stroke="{C['teal_accent']}" stroke-width="1.5" stroke-dasharray="3 2"/>
        <rect id="dsBg" x="296" y="24" width="128" height="30" rx="7" fill="#FFFFFF" stroke="{C['teal_accent']}" stroke-width="1.8"/>
        <text id="dsTxt" x="360" y="44" text-anchor="middle" font-size="14.5" font-weight="800" fill="{C['teal_accent']}">Δs = 0,14</text>
      </svg>
    </div>
    <div class="info-wrap">
      <div class="card">
        <div class="card-lbl">Độ tương đồng đỉnh (s₁)</div>
        <div class="card-val" id="valS1">0,58</div>
        <div class="card-sub" id="subS1">Vượt ngưỡng τ_high = 0,48</div>
      </div>
      <div class="card">
        <div class="card-lbl">Biên phân tách (Δs = s₁ − s₅)</div>
        <div class="card-val" id="valDs">0,14</div>
        <div class="card-sub" id="subDs">≥ δ_margin (0,02) → Không phẳng</div>
      </div>
      <div class="verdict" id="verdictBox" style="background:{C['teal_accent']}">
        ✓ TẦNG 1: RETRIEVE NGAY<br/><span style="font-size:13.5px;font-weight:500;">0 token LLM trọng tài</span>
      </div>
    </div>
  </div>
  <div class="foot">Dual Probe Top-5: Kết hợp độ lớn đỉnh (s₁) và biên phân tách (Δs) để phát hiện ảo ảnh Magnitude Mirage</div>

<script>
const C_BLUE = "{C['primary_blue']}";
const C_RED = "{C['primary_red']}";
const C_TEAL = "{C['teal_accent']}";
const C_MUTED = "#94A3B8";

const sA = [0.58, 0.50, 0.47, 0.45, 0.44]; // Sharp peak: ds = 0.14
const sB = [0.52, 0.518, 0.515, 0.512, 0.510]; // Flat Mirage: ds = 0.01

const barsG = document.getElementById('bars');
const xs = [85, 168, 251, 334, 417];
const bw = 54;
const baseY = 315;
const maxH = 260; // maps 0.70

// Build SVG bars once
for (let i = 0; i < 5; i++) {{
  const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
  rect.setAttribute('id', 'bar' + i);
  rect.setAttribute('x', xs[i]);
  rect.setAttribute('width', bw);
  rect.setAttribute('rx', 7);
  barsG.appendChild(rect);

  const vt = document.createElementNS('http://www.w3.org/2000/svg', 'text');
  vt.setAttribute('id', 'val' + i);
  vt.setAttribute('x', xs[i] + bw/2);
  vt.setAttribute('text-anchor', 'middle');
  vt.setAttribute('font-size', '14');
  vt.setAttribute('font-weight', '700');
  barsG.appendChild(vt);

  const lt = document.createElementNS('http://www.w3.org/2000/svg', 'text');
  lt.setAttribute('x', xs[i] + bw/2);
  lt.setAttribute('y', baseY + 24);
  lt.setAttribute('text-anchor', 'middle');
  lt.setAttribute('font-size', '14');
  lt.setAttribute('font-weight', '700');
  lt.setAttribute('fill', '#1E293B');
  lt.textContent = 's' + (i + 1);
  barsG.appendChild(lt);
}}

function ease(x) {{ return x < 0.5 ? 2*x*x : 1 - Math.pow(-2*x+2, 2)/2; }}
function fmt(v) {{ return v.toFixed(2).replace('.', ','); }}

window.renderAt = function(t) {{
  // t in [0, 8.5]
  // 0.0-0.8: grow Scenario 1; 0.8-3.5: hold Scenario 1; 3.5-4.7: morph to Scenario 2; 4.7-8.5: hold Scenario 2
  let grow = Math.min(1, t / 0.75);
  grow = ease(grow);
  let morph = 0;
  if (t > 3.5) morph = ease(Math.min(1, (t - 3.5) / 1.1));

  const cur = sA.map((v, i) => (v + (sB[i] - v) * morph) * grow);
  const isMirage = morph > 0.5;
  const colMain = isMirage ? C_RED : C_BLUE;
  const colAcc = isMirage ? C_RED : C_TEAL;

  for (let i = 0; i < 5; i++) {{
    const h = Math.max(2, (cur[i] / 0.70) * maxH);
    const y = baseY - h;
    const r = document.getElementById('bar' + i);
    r.setAttribute('y', y);
    r.setAttribute('height', h);
    r.setAttribute('fill', i === 0 ? colMain : (isMirage ? '#FCA5A5' : '#93C5FD'));

    const vt = document.getElementById('val' + i);
    vt.setAttribute('y', y - 8);
    vt.setAttribute('fill', i === 0 ? colMain : '#334155');
    vt.textContent = fmt(cur[i]);
  }}

  const y1 = baseY - (cur[0] / 0.70) * maxH;
  const y5 = baseY - (cur[4] / 0.70) * maxH;
  const ds = Math.max(0, cur[0] - cur[4]);

  document.getElementById('dsTop').setAttribute('y1', y1);
  document.getElementById('dsTop').setAttribute('y2', y1);
  document.getElementById('dsTop').setAttribute('stroke', colAcc);
  document.getElementById('dsVert').setAttribute('y1', y1);
  document.getElementById('dsVert').setAttribute('y2', Math.max(y1 + 6, y5));
  document.getElementById('dsVert').setAttribute('stroke', colAcc);

  document.getElementById('dsLead').setAttribute('y2', y1);
  document.getElementById('dsLead').setAttribute('stroke', colAcc);
  document.getElementById('dsBg').setAttribute('stroke', colAcc);
  document.getElementById('dsTxt').setAttribute('fill', colAcc);
  document.getElementById('dsTxt').textContent = 'Δs = ' + fmt(ds);

  document.getElementById('valS1').textContent = fmt(cur[0]);
  document.getElementById('valS1').style.color = colMain;
  document.getElementById('valDs').textContent = fmt(ds);
  document.getElementById('valDs').style.color = colAcc;

  if (!isMirage) {{
    document.getElementById('hdrTitle').textContent = 'Kịch bản 1: Đỉnh cao, dốc rõ (Truy xuất tin cậy)';
    document.getElementById('hdrTitle').style.color = C_BLUE;
    document.getElementById('hdrPill').textContent = 'TẦNG 1 — 0 TOKEN LLM';
    document.getElementById('hdrPill').style.background = C_TEAL;
    document.getElementById('subDs').textContent = '≥ δ_margin (0,02) → Phân tách rõ';
    const vb = document.getElementById('verdictBox');
    vb.style.background = C_TEAL;
    vb.innerHTML = '✓ TẦNG 1: RETRIEVE NGAY<br/><span style="font-size:13.5px;font-weight:500;">Chốt trực tiếp, 0 token LLM</span>';
  }} else {{
    document.getElementById('hdrTitle').textContent = 'Kịch bản 2: Đỉnh cao nhưng PHẲNG (Magnitude Mirage)';
    document.getElementById('hdrTitle').style.color = C_RED;
    document.getElementById('hdrPill').textContent = 'CẢNH BÁO MIRAGE → TẦNG 2';
    document.getElementById('hdrPill').style.background = C_RED;
    document.getElementById('subDs').textContent = '< δ_margin (0,02) → Nhiễu đỉnh phẳng';
    const vb = document.getElementById('verdictBox');
    vb.style.background = C_RED;
    vb.innerHTML = '⚠ CHUYỂN TẦNG 2: TA-ARE<br/><span style="font-size:13.5px;font-weight:500;">Trọng tài LLM xác minh lại</span>';
  }}
}};
window.renderAt(2.0);
</script>
</body>
</html>
"""


HTML_S08_ADAPTIVE_K = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8"/>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', sans-serif; }}
  body {{ width: {W}px; height: {H}px; background: #FFFFFF; overflow: hidden; display: flex; flex-direction: column; padding: 20px 28px; }}
  .hdr {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }}
  .title {{ font-size: 21px; font-weight: 700; color: {C['primary_blue']}; }}
  .pill {{ padding: 6px 16px; border-radius: 999px; font-size: 14.5px; font-weight: 700; color: #FFFFFF; background: {C['primary_blue']}; }}
  .stage {{ flex: 1; border: 1.5px solid {C['border_gray']}; border-radius: 14px; background: #FAFBFD; padding: 18px 22px; display: flex; flex-direction: column; justify-content: space-between; }}
  .formula {{ font-size: 15px; font-weight: 700; color: {C['dark_text']}; text-align: center; background: #FFFFFF; border: 1px solid {C['border_gray']}; border-radius: 10px; padding: 8px 14px; }}
  .foot {{ margin-top: 10px; font-size: 13px; color: {C['muted_text']}; text-align: center; }}
</style>
</head>
<body>
  <div class="hdr">
    <div class="title" id="hdrTitle">Bước 1: Steepest Drop cắt tại k* = 1 (Nguy cơ cắt quá tay)</div>
    <div class="pill" id="hdrPill">ADAPTIVE-K SINGLE-PASS</div>
  </div>
  <div class="stage">
    <svg id="svg" viewBox="0 0 860 325" width="100%" height="100%">
      <!-- 5 candidate chunk cards -->
      <g id="chunks"></g>
      <!-- Cut line k* (red dashed) -->
      <line id="cutKstar" x1="172" y1="25" x2="172" y2="275" stroke="{C['primary_red']}" stroke-width="3.5" stroke-dasharray="8 5"/>
      <rect id="lblKstarBg" x="108" y="4" width="128" height="26" rx="6" fill="{C['primary_red']}"/>
      <text id="lblKstar" x="172" y="21" text-anchor="middle" font-size="13" font-weight="800" fill="#FFFFFF">k* = 1 (Drop max)</text>

      <!-- Floor shield K_min = 3 (blue solid, badge cleanly at top matching k* = 1) -->
      <line id="cutFloor" x1="514" y1="34" x2="514" y2="275" stroke="{C['primary_blue']}" stroke-width="4.5"/>
      <rect id="lblFloorBg" x="434" y="4" width="160" height="28" rx="7" fill="{C['primary_blue']}"/>
      <text id="lblFloor" x="514" y="23" text-anchor="middle" font-size="13.5" font-weight="800" fill="#FFFFFF">Sàn K_min = 3 khóa lại</text>
    </svg>
    <div class="formula" id="statusBar">
      k_final = max(k*, K_min) — Với N = 5, K_min = 3 ⇒ chỉ giữ 3 hoặc 4 đoạn (không cắt 2 lượt)
    </div>
  </div>
  <div class="foot">Cơ chế Adaptive-k Single-Pass: Bảo vệ bằng chứng đa bước khỏi bẫy Over-Pruning mà vẫn cắt gọn đoạn dư thừa</div>

<script>
const C_BLUE = "{C['primary_blue']}";
const C_RED = "{C['primary_red']}";
const C_TEAL = "{C['teal_accent']}";

const g = document.getElementById('chunks');
const xs = [18, 189, 360, 531, 702];
const cw = 140;
const baseY = 262;
const maxH = 195;

// Case A (0..5.2s): sharp drop after chunk 1 -> k*=1 -> floor K_min=3 saves chunks 1..3
const scoresA = [0.64, 0.49, 0.47, 0.45, 0.44];
// Case B (5.2..8.5s): sharp drop after chunk 4 -> k*=4 -> keeps chunks 1..4 (Single-Pass!)
const scoresB = [0.62, 0.60, 0.58, 0.56, 0.42];

for (let i = 0; i < 5; i++) {{
  const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
  rect.setAttribute('id', 'ck' + i);
  rect.setAttribute('x', xs[i]);
  rect.setAttribute('width', cw);
  rect.setAttribute('rx', 10);
  g.appendChild(rect);

  const st = document.createElementNS('http://www.w3.org/2000/svg', 'text');
  st.setAttribute('id', 'sc' + i);
  st.setAttribute('x', xs[i] + cw/2);
  st.setAttribute('text-anchor', 'middle');
  st.setAttribute('font-size', '16');
  st.setAttribute('font-weight', '800');
  g.appendChild(st);

  const lb = document.createElementNS('http://www.w3.org/2000/svg', 'text');
  lb.setAttribute('x', xs[i] + cw/2);
  lb.setAttribute('y', baseY + 22);
  lb.setAttribute('text-anchor', 'middle');
  lb.setAttribute('font-size', '14');
  lb.setAttribute('font-weight', '700');
  lb.setAttribute('fill', '#1E293B');
  lb.textContent = 'Đoạn #' + (i + 1);
  g.appendChild(lb);

  const tag = document.createElementNS('http://www.w3.org/2000/svg', 'text');
  tag.setAttribute('id', 'tg' + i);
  tag.setAttribute('x', xs[i] + cw/2);
  tag.setAttribute('text-anchor', 'middle');
  tag.setAttribute('font-size', '12.5');
  tag.setAttribute('font-weight', '700');
  g.appendChild(tag);
}}

function ease(x) {{ return x < 0.5 ? 2*x*x : 1 - Math.pow(-2*x+2, 2)/2; }}
function fmt(v) {{ return v.toFixed(2).replace('.', ','); }}

window.renderAt = function(t) {{
  // Phase 1 (0..2.2s): k*=1 warning (Over-Pruning)
  // Phase 2 (2.2..5.0s): Floor K_min=3 slides in -> keeps 3 chunks
  // Phase 3 (5.0..8.5s): Morph to Case B where k*=4 -> keeps 4 chunks (Single-Pass)
  let p3 = t > 5.0 ? ease(Math.min(1, (t - 5.0) / 0.9)) : 0;
  let floorIn = t > 2.2 ? ease(Math.min(1, (t - 2.2) / 0.7)) : 0;
  const cur = scoresA.map((v, i) => v + (scoresB[i] - v) * p3);

  const isCaseB = p3 > 0.5;
  const kept = isCaseB ? 4 : (floorIn > 0.5 ? 3 : 1);

  for (let i = 0; i < 5; i++) {{
    const h = (cur[i] / 0.72) * maxH;
    const y = baseY - h;
    const r = document.getElementById('ck' + i);
    r.setAttribute('y', y);
    r.setAttribute('height', h);
    const isKept = i < kept;
    r.setAttribute('fill', isKept ? (isCaseB ? C_TEAL : C_BLUE) : '#E2E8F0');

    const st = document.getElementById('sc' + i);
    st.setAttribute('y', y - 8);
    st.setAttribute('fill', isKept ? (isCaseB ? C_TEAL : C_BLUE) : '#94A3B8');
    st.textContent = fmt(cur[i]);

    const tg = document.getElementById('tg' + i);
    tg.setAttribute('y', y + h/2 + 5);
    tg.setAttribute('fill', isKept ? '#FFFFFF' : '#64748B');
    tg.textContent = isKept ? 'GIỮ LẠI' : 'CẮT BỎ';
  }}

  // k* line x position: between chunk 1 & 2 (x=172) in Case A, between chunk 4 & 5 (x=685) in Case B
  const kx = 172 + (685 - 172) * p3;
  document.getElementById('cutKstar').setAttribute('x1', kx);
  document.getElementById('cutKstar').setAttribute('x2', kx);
  document.getElementById('lblKstarBg').setAttribute('x', kx - 64);
  document.getElementById('lblKstar').setAttribute('x', kx);
  document.getElementById('lblKstar').textContent = isCaseB ? 'k* = 4 (Drop max)' : 'k* = 1 (Drop max)';
  document.getElementById('lblKstarBg').setAttribute('fill', isCaseB ? C_TEAL : C_RED);
  document.getElementById('cutKstar').setAttribute('stroke', isCaseB ? C_TEAL : C_RED);

  // Floor shield K_min=3 at x=514
  const flOp = floorIn;
  document.getElementById('cutFloor').setAttribute('opacity', flOp);
  document.getElementById('lblFloorBg').setAttribute('opacity', flOp);
  document.getElementById('lblFloor').setAttribute('opacity', flOp);

  if (t <= 2.2) {{
    document.getElementById('hdrTitle').textContent = 'Nguy cơ Over-Pruning: Steepest Drop cắt quá sớm tại k* = 1';
    document.getElementById('hdrTitle').style.color = C_RED;
    document.getElementById('hdrPill').textContent = 'MẤT BẰNG CHỨNG ĐA BƯỚC';
    document.getElementById('hdrPill').style.background = C_RED;
    document.getElementById('statusBar').textContent = 'Không có sàn K_min ⇒ chỉ giữ 1 đoạn duy nhất (dễ mất ngữ cảnh bổ trợ)';
  }} else if (!isCaseB) {{
    document.getElementById('hdrTitle').textContent = 'Sàn K_min = 3 khóa bảo vệ: Giữ an toàn 3 đoạn, cắt 2 đoạn dư';
    document.getElementById('hdrTitle').style.color = C_BLUE;
    document.getElementById('hdrPill').textContent = 'k_final = max(1, 3) = 3';
    document.getElementById('hdrPill').style.background = C_BLUE;
    document.getElementById('statusBar').textContent = 'Sàn K_min = 3 chặn bẫy Over-Pruning, đồng thời tiết kiệm 40% đoạn so với Top-5';
  }} else {{
    document.getElementById('hdrTitle').textContent = 'Bản Single-Pass: Khi bước sụt nằm sau đoạn #4 ⇒ tự động giữ 4 đoạn';
    document.getElementById('hdrTitle').style.color = C_TEAL;
    document.getElementById('hdrPill').textContent = 'k_final = max(4, 3) = 4';
    document.getElementById('hdrPill').style.background = C_TEAL;
    document.getElementById('statusBar').textContent = 'Đã sửa lỗi Double-Truncation: trên N = 5, K_min = 3 cho phép giữ linh hoạt k ∈ {{3, 4}} đoạn';
  }}
}};
window.renderAt(3.5);
</script>
</body>
</html>
"""


def render_clip(html_content: str, out_mp4: Path, out_poster: Path, keyframe_prefix: str, poster_t: float):
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        html_path = tmp / "scene.html"
        html_path.write_text(html_content, encoding="utf-8")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
            page.goto(html_path.as_uri())

            # Capture 510 frames at 60fps
            for fidx in range(TOTAL_FRAMES):
                t = fidx / FPS
                page.evaluate(f"window.renderAt({t:.4f})")
                frame_file = tmp / f"frame_{fidx:04d}.png"
                page.screenshot(path=str(frame_file))

            # Save poster frame & 3 QA keyframes (start, mid, end)
            for tag, kt in [("start", 1.5), ("mid", 4.0), ("end", 7.5)]:
                page.evaluate(f"window.renderAt({kt:.4f})")
                page.screenshot(path=str(QA_DIR / f"{keyframe_prefix}_{tag}.png"))
            page.evaluate(f"window.renderAt({poster_t:.4f})")
            page.screenshot(path=str(out_poster))
            browser.close()

        # Encode H.264 yuv420p 60fps PowerPoint-compatible MP4
        cmd = [
            FFMPEG, "-y",
            "-framerate", str(FPS),
            "-i", str(tmp / "frame_%04d.png"),
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-profile:v", "high",
            "-level", "4.1",
            "-crf", "18",
            "-movflags", "+faststart",
            "-r", str(FPS),
            str(out_mp4),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"[Motion] {out_mp4} ({out_mp4.stat().st_size:,} bytes) + poster {out_poster.name}")


if __name__ == "__main__":
    render_clip(
        HTML_S07_MIRAGE,
        MOTION_DIR / "anim_s07_dual_probe_mirage.mp4",
        MOTION_DIR / "anim_s07_dual_probe_mirage_poster.png",
        "s07",
        poster_t=6.5,
    )
    render_clip(
        HTML_S08_ADAPTIVE_K,
        MOTION_DIR / "anim_s08_adaptive_k_cut.mp4",
        MOTION_DIR / "anim_s08_adaptive_k_cut_poster.png",
        "s08",
        poster_t=3.5,
    )
    print("ALL 2 MOTION CLIPS (60FPS H.264) RENDERED SUCCESSFULLY!")
