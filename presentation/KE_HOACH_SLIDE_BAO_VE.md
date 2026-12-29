# KẾ HOẠCH XÂY DỰNG BỘ SLIDE BẢO VỆ TIỂU LUẬN CHUYÊN NGÀNH

- **Đề tài:** Xây dựng kiến trúc bộ nhớ kép (*Dual-Memory*) tích hợp *Retrieval Gating* cho AI Agent
- **Sinh viên thực hiện:** Phạm Quốc Long — MSSV: `22110366`
- **Giảng viên hướng dẫn:** ThS. Đoàn Minh Trí (Khoa CNTT – Trường ĐH Công nghệ Kỹ thuật TP.HCM)
- **Thư mục triển khai:** `C:\ncTLCN\presentation\`
- **Trạng thái:** Bản kế hoạch trình duyệt (chưa cài đặt thêm gói, chưa sinh file slide — tuân thủ Mục 9 `QUY_TAC_NGHIEN_CUU_AGENT.md`).

---

## 1. Tóm tắt mục tiêu & Ràng buộc bất biến

### 1.1. Mục tiêu thời lượng & cấu trúc bảo vệ (20 phút)
- **Phần 1 — Trình bày PowerPoint (15 phút, đúng 13 slide):** Dẫn dắt mạch lạc từ bài toán bối cảnh → khoảng trống nghiên cứu → Kiến trúc Dual-Memory + Retrieval Gating V3 → Thiết kế thực nghiệm & kiểm soát chất lượng → Kết quả RQ1–RQ4 → Hạn chế & Hướng phát triển.
- **Phần 2 — Demo trực tiếp ứng dụng web cục bộ `demo_app.py` (5 phút, 8 bước):** Minh họa trực quan X-Ray 4 nhánh quyết định (Tầng 1 HIGH, Tầng 1 LOW/SKIP, C6 Macro-Intent → Semantic Store, Tầng 2 TA-ARE Ambiguous/Mirage) và đối chiếu trực tiếp với `C2 (Always Top-5)` + bảng tổng hợp thực nghiệm.

### 1.2. Ràng buộc nhận diện thương hiệu (`Theme_CNKT_chinhthuc_lite.thmx`)
- Bắt buộc giữ nguyên **100%** Master, 6 Layout (`Custom Layout`, `5_Custom Layout`, `13_Custom Layout`, `12_Custom Layout`, `8_Custom Layout`, `4_Custom Layout`), đồ họa nền và bảng màu gốc của tệp `C:\ncTLCN\presentation\Theme_CNKT_chinhthuc_lite.thmx` (`35,6 MB`).
- Quy trình chuyển đổi an toàn: Dùng **PowerPoint COM (`pywin32`)** mở bản trình chiếu trắng, áp trực tiếp `Theme_CNKT_chinhthuc_lite.thmx` qua `ApplyTheme()` và lưu thành `template/base_theme.pptx` (tuyệt đối không giải nén/lắp ghép XML thủ công gây hỏng `slideMaster`/`slideLayout`).
- Bảng màu thực trích từ `theme1.xml` (đã xác minh trực tiếp từ tệp `.thmx`):
  - Nền sáng (`lt1`): `#FFFFFF` | Nhấn chính xanh CNKT (`dk1`): `#0432FF` | Nhấn cảnh báo đỏ CNKT (`dk2`): `#FF2600` | Xanh nhạt (`lt2`): `#ACCBF9`
  - Bảng phụ cho biểu đồ & sơ đồ: `accent1 = #4A66AC`, `accent2 = #629DD1`, `accent3 = #297FD5`, `accent4 = #7F8FA9`, `accent5 = #5AA2AE`, `accent6 = #9D90A0`.
  - Font scheme gốc: `9Slide Fonts` (`#9Slide02 Tieu de dai` / `#9Slide02 Noi dung dai`).

### 1.3. Ba nguyên tắc học thuật nhất quán (bắt buộc xuyên suốt 13 slide)
1. **Định vị đúng `C5/C6`:** `C5/C6 (Single-Pass, K_min = 3)` là **cực tối ưu tài nguyên (*Resource Optimizer*)** trên đường biên Pareto (hiệu suất biên `12,25–12,27 Acc / 100 Prompt Tok`), **KHÔNG** phải cấu hình có QA Accuracy cao nhất (`C5` thấp hơn `C2` `-3,37` điểm phần trăm, `p = 0,00001`; `C9` đạt đỉnh `41,43%` nhưng tốn `+14,8%` tổng tokens so với `C2`).
2. **Minh bạch thiếu đối chứng `C4` ở ngưỡng `0,44`:** Khi phân tích Tầng 2 (`N = 210` Lát cắt 1, `N = 43` Lát cắt 2), nêu rõ đối thủ thực dụng chưa chạy đối chứng là hạ ngưỡng tĩnh `C4` xuống `0,44` (tốn `0` gating token) và thiên lệch `[YES]` cao (`94,29%`–`99,05%`) của TA-ARE.
3. **Minh bạch phạm vi Dual-Memory:** Trên toàn bộ các tập benchmark chính (`Dev`, `Cut 1`, `Cut 2`), nhánh định tuyến ngữ nghĩa (`Macro-Intent Semantic Routing`) kích hoạt **`0` lần (`0/1.782`, `0/400`)**; hiệu năng định lượng benchmark phản ánh trực tiếp `Retrieval Gating` trên `Episodic Store`, còn nhánh `Semantic Routing` được kiểm chứng riêng qua **Controlled Empirical Probe (`8/8` trường hợp định tuyến đạt chuẩn — lưu ý `P04` định tuyến đúng nhưng bộ sinh trung thực từ chối trả lời)**.

### 1.4. Các điểm kiểm toán đã tích hợp vào thiết kế 13 slide
- Có mặt đầy đủ **`C3 (Relative Cutoff)`** tại cả Slide 10 (Lát cắt 1) và Slide 11 (Lát cắt 2 OOD).
- Hiển thị đồng thời cả **`Acc / 100 Prompt Tok`** và **`Acc / 100 Total Tok`** (tính gộp phụ phí gating tokens).
- Bổ sung rõ dòng **LLM-as-a-Judge (`gemini-3.5-flash-lite`, `T = 0,0`) + Đối soát mù thủ công `19/20 = 95,0%` (Stage C) / `20/20 = 100%` (Stage B)** tại Slide 9.
- **Tách Slide 11 thành 2 slide riêng biệt:** Slide 11 dành riêng cho **RQ3 (Tổng quát hóa Lát cắt 2 OOD, `N = 400`)** và Slide 12 dành riêng cho **RQ4 (Chuỗi Dev B1/B1.5/B2 kết quả âm & C9 đóng băng)** để tránh quá tải thông tin, nâng tổng số lên **13 slide** (Slide 13: Hạn chế, Đóng góp & Chuyển sang Demo).

---

## 2. Kiến trúc thư mục `C:\ncTLCN\presentation\`

```text
C:\ncTLCN\presentation\
├── Theme_CNKT_chinhthuc_lite.thmx      # Tệp theme gốc (chỉ đọc, không sửa đổi)
├── KE_HOACH_SLIDE_BAO_VE.md            # Tài liệu kế hoạch này
├── template/
│   └── base_theme.pptx                 # Khởi tạo từ .thmx qua PowerPoint COM (giữ 100% Master/6 Layout)
├── data/
│   ├── slides_spec.json                # Nguồn dữ liệu cấu trúc duy nhất cho cả 13 slide (trích từ C:\ncTLCN\data\)
│   └── audit_slides_report.json        # Báo cáo tự động đối chiếu 100% số liệu slides_spec vs log gốc
├── assets/
│   ├── charts/                         # Biểu đồ matplotlib 300 DPI (PNG nền trong suốt/trắng chuẩn #FFFFFF)
│   │   ├── chart_s10_pareto_cut1.png
│   │   ├── chart_s11_ood_6cats.png
│   │   └── chart_s12_dev_b15_b2_c9.png
│   ├── diagrams/                       # Sơ đồ kỹ thuật SVG/PNG 300 DPI khớp màu theme CNKT
│   │   ├── diag_s04_cls_wmr.png
│   │   ├── diag_s06_architecture_v3.png
│   │   └── diag_s09_eval_pipeline.png
│   └── motion/                         # Video minh họa động .mp4 (H.264, yuv420p, 60fps, nền #FFFFFF)
│       ├── anim_s07_dual_probe_mirage.mp4
│       └── anim_s08_adaptive_k_cut.mp4
├── scripts/
│   ├── 01_build_base_template.py       # Chuyển .thmx -> template/base_theme.pptx + theme_profile.json + 6 ảnh layout
│   ├── 02_extract_and_audit_data.py    # Trích số liệu từ C:\ncTLCN\data\ -> slides_spec.json + kiểm toán 100%
│   ├── 03_generate_charts_diagrams.py  # Sinh toàn bộ biểu đồ matplotlib & sơ đồ 300 DPI
│   ├── 04_render_motion_clips.py       # Sinh 2 clip động .mp4 (HTML/SVG + Playwright + FFmpeg)
│   ├── 05_build_deck.py                # Dựng 13 slide vào output/TLCN_BaoVe_PhamQuocLong_22110366.pptx (kèm Morph XML)
│   └── 06_export_qa_renders.py         # Xuất 13 ảnh PNG chất lượng cao qua PowerPoint COM -> qa_renders/
├── output/
│   ├── TLCN_BaoVe_PhamQuocLong_22110366.pptx
│   └── TLCN_BaoVe_PhamQuocLong_22110366.pdf
└── qa_renders/
    ├── layouts/                        # Ảnh preview 6 layout gốc từ Theme_CNKT_chinhthuc_lite.thmx
    │   └── layout_0.png ... layout_5.png
    └── slide_01.png ... slide_13.png   # Ảnh kiểm tra trực quan từng slide (chống tràn chữ, lệch bố cục)
```

---

## 3. Hiện trạng môi trường máy & Phương án chọn Animation Engine

### 3.1. Kết quả kiểm tra trực tiếp trên máy (ngày 30/12/2026)

| Thành phần | Trạng thái trên máy | Phiên bản / Đường dẫn thực đo | Hành động cần làm (sau khi duyệt) |
|---|---|---|---|
| **Python** | Đã có | `3.12.0` (`...\Python312\python.exe`) | Giữ nguyên |
| `python-pptx` | Đã cài | `1.0.2` | Giữ nguyên |
| `lxml` | Đã cài | `6.1.3` | Giữ nguyên |
| `matplotlib` | Đã cài | `3.10.8` | Giữ nguyên |
| `Pillow` | Đã cài | `12.3.0` | Giữ nguyên |
| `pywin32` | Đã cài | Installed | Giữ nguyên (chạy COM ngoài sandbox khi xuất/chuyển `.thmx`) |
| `imageio-ffmpeg` | Đã cài | `0.6.0` | Giữ nguyên |
| **`playwright` (Python)** | **Chưa cài** | `ModuleNotFoundError` | Cài `pip install playwright` + `playwright install chromium` (nếu chọn Phương án A) |
| **`ffmpeg`** | Đã có | `9.0.2` (`Gyan.FFmpeg` via WinGet) | Giữ nguyên |
| **`node` / `npm`** | Đã có | `Node v24.21.0` (`C:\Program Files\nodejs\`) | Có sẵn nếu chọn Phương án B |
| **Microsoft PowerPoint** | Đã cài (COM CLSID tồn tại) | `{91493441-...}` (bị chặn `E_ACCESSDENIED` trong sandbox) | Chạy script COM ở chế độ cho phép ngoài sandbox |
| **LibreOffice (`soffice`)** | Chưa cài | Missing | Không cần cài vì máy đã có Microsoft PowerPoint bản thật |

*(Toàn bộ 8 tệp JSON nguồn trong `C:\ncTLCN\data\` và tệp `Theme_CNKT_chinhthuc_lite.thmx` đều đã xác minh tồn tại đầy đủ.)*

### 3.2. So sánh & Đề xuất chọn Animation Engine cho 2 clip minh họa động

| Tiêu chí | **Phương án A (KHUYẾN NGHỊ): HTML/SVG/CSS/JS + Playwright + FFmpeg** | **Phương án B: Remotion (Node.js / React)** |
|---|---|---|
| Cài đặt bổ sung | Chỉ cần `pip install playwright` + `playwright install chromium` (~150 MB) | Cần khởi tạo dự án Node, cài `remotion`, `@remotion/cli`, React, TypeScript (~400–600 MB `node_modules`) |
| Độ ổn định trên Windows | Rất cao; tách khung hình xác định theo thời gian ảo hoặc quay 60fps rồi mã hóa trực tiếp bằng `ffmpeg 9.0.2` có sẵn | Tốt, nhưng đôi khi xung đột phiên bản với `Node v24` mới nhất hoặc tải thêm Chromium riêng |
| Tốc độ lặp & đồng bộ mã màu | Rất nhanh: 1 file HTML/SVG tự chứa, khớp tuyệt đối nền `#FFFFFF` và bảng màu `#0432FF` / `#FF2600` / `#4A66AC` | Cần thiết lập bundler + JSX cho mỗi scene |
| Phù hợp phạm vi TLCN | **Tối ưu** cho 2 clip học thuật ngắn (8–12 giây/clip): (1) Cơ chế Dual Probe chống Magnitude Mirage; (2) Cắt đuôi Adaptive-k Single-Pass | Dư thừa hạ tầng cho 2 clip ngắn |

→ **Đề xuất:** Chọn **Phương án A (HTML/SVG/JS + Playwright + FFmpeg)** để giữ quy trình 100% Python, gọn nhẹ, dễ tái lập.

### 3.3. Quy trình Visual QA (Kiểm tra trực quan tự động)
- **Ưu tiên 1 (duy nhất cần dùng):** Dùng **PowerPoint COM (`pywin32`)** mở `output/TLCN_BaoVe_PhamQuocLong_22110366.pptx` và gọi `Slide.Export(..., "PNG", 1920, 1080)` xuất toàn bộ 13 slide sang `qa_renders/slide_01.png`…`slide_13.png`. Cách này bảo toàn **100%** font 9Slide, hiệu ứng nền `.thmx`, công thức/ký hiệu tiếng Việt và độ rộng bảng thực tế.
- **Tự kiểm định từng ảnh:** Agent đọc trực tiếp từng ảnh PNG trong `qa_renders/` để kiểm tra tràn chữ, đè khung, khoảng trắng bất thường, và chỉnh sửa ngay trong `05_build_deck.py` đến khi 13/13 slide sạch hoàn toàn.

---

## 4. Bản đồ nội dung & hiệu ứng cho 13 Slide (15 phút trình bày)

| Slide | Tiêu đề chính | Thời lượng | Số liệu & nội dung cốt lõi (đồng bộ 100% kịch bản thuyết trình & `C:\ncTLCN\data\`) | Tài sản trực quan | Hiệu ứng / Chuyển cảnh |
|---|---|---|---|---|---|
| **01** | **Giới thiệu đề tài:** Kiến trúc Bộ nhớ kép (*Dual-Memory*) tích hợp *Retrieval Gating* cho AI Agent | 0,5 phút | SVTH: Phạm Quốc Long (`22110366`); GVHD: ThS. Đoàn Minh Trí; GVPB: `[Học vị] Phùng Khắc Anh`; HCMUTE – 12/2026 | Layout bìa gốc `Theme_CNKT_chinhthuc_lite.thmx` | Fade nhẹ |
| **02** | **Bối cảnh & Lý do chọn đề tài** | 1,0 phút | 3 nút thắt tổng quát: (1) Giới hạn *context window* (`O(L²)` attention, KV Cache `O(L)`), (2) Suy thoái chú ý trên ngữ cảnh dài (*Lost in the Middle*), (3) Lãng phí & nhiễu của chiến lược *Always-Retrieve* + câu chốt định hướng (*KHÔNG đưa số liệu `C1 OOD 4,26%` lên Slide 2*) | 3 thẻ trực quan nút thắt + sơ đồ so sánh khái niệm (có thể kèm clip gọn nếu render nhanh) | Fade / Appear theo ý |
| **03** | **Mục tiêu, Phạm vi nghiên cứu & 4 Câu hỏi nghiên cứu (RQ1–RQ4)** | 1,0 phút | Mục tiêu trọng tâm: thiết kế & kiểm chứng *Retrieval Gating* không fine-tune LLM; Phạm vi: Semantic rút gọn (không consolidation phức tạp); **4 câu hỏi nghiên cứu (RQ1–RQ4)** | 2 cột: Mục tiêu/Phạm vi + 4 thẻ RQ1–RQ4 | Fade |
| **04** | **Cơ sở lý thuyết: Thuyết CLS & Chu trình Write–Manage–Read** | 1,0 phút | *Complementary Learning Systems (CLS)*: Episodic (nhanh, chi tiết) vs Semantic (chậm, khái quát) + chu trình **Write–Manage–Read** (nhấn mạnh pha **Read**). Ghi chú học thuật rõ: *CLS là nguồn cảm hứng thiết kế kiến trúc, không mô phỏng não người* | Sơ đồ `diag_s04_cls_wmr.png` (300 DPI, chuẩn màu CNKT) | Fade |
| **05** | **Khoảng trống nghiên cứu** | 1,0 phút | Bảng so sánh 6 công trình tiêu biểu: **HEMA, CraniMem, Self-RAG, FLARE, Adaptive-RAG, SmartSearch** (ghi rõ SmartSearch: *"Luôn truy xuất ở mọi lượt, chỉ hậu lọc sau xếp hạng"*) → định vị khoảng trống đề tài | Bảng native so sánh 6 công trình + dòng đề tài (V3) | Fade |
| **06** | **Kiến trúc tổng thể Dual-Memory + Retrieval Gating V3** | 1,25 phút | Vẽ lại sắc nét Hình 2.1: **Write-Path** gồm Episodic + Semantic (`batch=10`, `SoS=4`, `λ=0,05`, khóa cứng khi `eval_mode=True`); **Read-Path** (`B1 → B2 → B3 → B4 → Generator`) | Sơ đồ `diag_s06_architecture_v3.png` (300 DPI) | **Morph (bắt đầu cụm 6→7→8)** |
| **07** | **Tầng 1: Dual Probe (`s₁`, `Δs = s₁ − s₅`) & Chống *Magnitude Mirage*** | 1,25 phút | Bảng 3 miền (`τ_low = 0,44`, `τ_high = 0,48`, `δ_margin = 0,02`); lưu ý rõ Tầng 1 tốn **`0` token LLM** (không phải `0` tính toán, vẫn tốn vector probe nhẹ) | Bảng 3 miền native + clip động `anim_s07_dual_probe_mirage.mp4` (60fps) | **Morph (6→7)** |
| **08** | **Tầng 2 *TA-ARE* & Hậu truy xuất *Adaptive-k* Single-Pass** | 1,25 phút | **TA-ARE:** *No-Document Probe* nhận câu hỏi, mốc ngày hiện tại và tóm tắt chủ đề gần nhất (nếu có), 4-shot balanced ICL; **Adaptive-k Single-Pass:** `k_final = max(k*, K_min)`, với `K_min = 3` trên `N = 5` giữ 3 hoặc 4 đoạn (đã sửa lỗi Double-Truncation) | Khối TA-ARE + clip động `anim_s08_adaptive_k_cut.mp4` (60fps) | **Morph (7→8)** |
| **09** | **Cài đặt & Phương pháp thực nghiệm** | 1,25 phút | Python 3.12, ChromaDB, `all-MiniLM-L6-v2`, `gemma2:9b` (`T = 0,0`, `seed = 42`, `eval_mode = True`), `gemini-3.5-flash-lite` (100% Google Direct cho Arbitrator); **Dev 182 → Cut 1 `1.782` & Cut 2 OOD `400`**; cấu hình `C1–C6, C9`; **`41/41` unit tests**; **LLM Judge `gemini-3.5-flash-lite` (có một phần dùng Proxy đã kiểm định z-test từng cấu hình NS `p ≥ 0,073`, đối soát mù thủ công `19/20 = 95,0%`)** | Sơ đồ `diag_s09_eval_pipeline.png` + bảng tóm tắt cấu hình & giao thức đo | Fade |
| **10** | **Kết quả RQ1 & RQ2 — Lát cắt 1 (`N = 1.782`) & Vùng Tầng 2 (`N = 210`)** | 1,75 phút | Bảng chính gọn 4 cấu hình **`C2, C3 (α=0,85), C4, C5`** (đủ `Acc/100P`, `Acc/100T`, `Prompt/Gating/Total Tok`, `Latency`; ghi chú `C1` và `C6 ≈ C5` 1 dòng dưới bảng); **`C5 SP`:** `36,94% ± 1,63%`, `12,25 Acc/100P`, `10,80 Acc/100T`, `-36,7%` prompt vs `C2`, `p = 0,08443` NS vs `C4`; **Bảng nhỏ Tầng 2 (`N = 210`):** `C5` đạt **`35,71% (75/210)`** vs `C4` **`21,43% (45/210)`** (`p = 0,00001`), lưu ý chưa có đối chứng `C4` ngưỡng `0,44` | Biểu đồ Pareto `chart_s10_pareto_cut1.png` + bảng gọn 4 dòng (`C2, C3, C4, C5`) + bảng nhỏ `N = 210` | Fade |
| **11** | **Kết quả RQ3 — Tổng quát hóa Ngoài phân phối Lát cắt 2 OOD (`N = 400`)** | 1,25 phút | Bảng gọn **`C2, C3 (α=0,80), C4, C5`** (đủ `Acc/100P`, `Acc/100T`; ghi chú `C1 = 4,26%` và `C6 = C5` dưới bảng); tỷ lệ Tầng 2 **`10,75% ≤ 15%`**; `C5 SP = 29,70%` (`p = 0,51896` NS vs `C4`, `-20,5%` prompt tok, `4,47 Acc/100P`, `4,15 Acc/100T`); nêu thẳng hạn chế **`temporal-reasoning` (`4,6%` vs `22,0%`)** & **`knowledge-update` (`36,1%` vs `59,0%`)** | Biểu đồ phân rã 6 nhóm năng lực OOD `chart_s11_ood_6cats.png` + bảng gọn 4 dòng | Fade |
| **12** | **Kết quả RQ4 — Hậu truy xuất Dev (`B1, B1.5, B2`) & Kiểm chứng đóng băng `C9`** | 1,25 phút | **Dev (`N = 182`):** `B1` bão hòa `N = 15`; `B1.5` chốt `K_min* = 6` (`42,31%`); **`B2` (TIGRAG Cumulative Threshold) kết quả âm**; **Test `C9` (`K_min=6, N=20`):** đối chiếu trực tiếp **`C2, C5, C9`** (`C9 = 41,43% ± 1,48%`, `+1,12` đpt vs `C2`, `p = 0,15422` NS, nhưng `547,1` total tok = `+14,8%` vs `C2`, `7,58 Acc/100T`) → 2 cực Pareto rõ nét | Biểu đồ `chart_s12_dev_b15_b2_c9.png` + bảng đối chiếu `C2, C5, C9` | Fade |
| **13** | **Kết luận, Hạn chế, Hướng phát triển & Chuyển sang Demo Web** | 1,25 phút | Tổng kết 4 RQ; **Hạn chế minh bạch:** `0/1.782` Semantic kích hoạt trên benchmark chính (kiểm chứng riêng qua Controlled Probe `8/8` định tuyến đạt chuẩn, `P04` trung thực từ chối), thiếu đối chứng `C4` ngưỡng `0,44`, nút thắt Bi-encoder; **Hướng KLTN:** Hybrid Retrieval + Reranker + đọc phối hợp 2 kho; **Chuyển sang Demo Web 5 phút (8 bước)**. *(Gỡ Mini-ablation TA-ARE EN `FN 8→2` khỏi mặt slide chính — chỉ lưu trong Speaker Notes / Q&A kèm cảnh báo `YES 99,05%, mất 4/4 TN`)* | Bố cục 2 cột (Hạn chế & Hướng KLTN) + hộp chuyển tiếp Demo Web 5 phút (8 bước) | Fade |

---

## 5. Quy trình kiểm toán số liệu tự động (`02_extract_and_audit_data.py`)

Mọi con số xuất hiện trên cả 13 slide đều được sinh tự động theo kiến trúc **Zero-Hardcode**:
1. **Nguồn dữ liệu duy nhất:** Script `02_extract_and_audit_data.py` đọc trực tiếp 8 tệp JSON tổng hợp và 2 tệp JSONL Single-Pass trong `C:\ncTLCN\data\`:
   - `stage_c_cut1_single_pass_summary.json` & `stage_c_cut1_c5_c6_single_pass_results.jsonl`
   - `stage_c_cut2_single_pass_summary.json` & `stage_c_cut2_c5_c6_single_pass_results.jsonl`
   - `stage_c_c9_cut1_summary.json`
   - `b1_pool_depth_sweep_summary.json`, `b1_5_kmin_floor_sweep_summary.json`, `b2_cumulative_threshold_summary.json`
   - `phase1b_controlled_probe_results.json` & `phase1c_ta_are_en_ablation_summary.json`
2. **Đóng gói chuẩn hóa (`data/slides_spec.json`):** Toàn bộ chỉ số (Bootstrap Mean ± Std, Direct Acc, Prompt/Gating/Total Tokens, `Acc/100P`, `Acc/100T`, `p-value` Exact McNemar, tỷ lệ chuyển Tầng 2, kiểm chứng Probe `8/8`, mini-ablation EN) được định dạng chuẩn dấu phẩy thập phân tiếng Việt (`,`) và chấm hàng nghìn (`.`).
3. **Kiểm toán chéo tự động (`data/audit_slides_report.json`):**
   - Sau khi `05_build_deck.py` tạo xong `.pptx`, script tự đọc lại toàn bộ text trong các slide và bảng của `.pptx` bằng `python-pptx`, đối chiếu 1-1 với `slides_spec.json` và log gốc.
   - Quét cấm các số liệu cũ (Double-Truncation `36,59%`, `36,70%`, `29,00%`, `29,25%`, số Tier-2 cũ `35,24%`, `30,23%`) và các tuyên bố sai nguyên tắc học thuật (như gọi `C5` có Accuracy cao nhất hoặc gọi `p ≥ 0,05` là "tương đương thống kê").
   - Chỉ kết luận **PASS** khi `0` sai lệch số liệu và `13/13` ảnh trong `qa_renders/` đạt kiểm tra trực quan.

---

## 6. Rủi ro kỹ thuật & Phương án dự phòng

| # | Rủi ro kỹ thuật | Nguyên nhân tiềm ẩn | Phương án phòng ngừa & xử lý |
|---|---|---|---|
| 1 | **Lỗi chuyển `.thmx` sang `base_theme.pptx` hoặc mất đồ họa nền** | Mở/sửa `.thmx` trực tiếp bằng `python-pptx` không được hỗ trợ; PowerPoint COM bị chặn nếu chạy trong sandbox | Chạy `01_build_base_template.py` qua PowerPoint COM ở chế độ được phép (ngoài sandbox) với `ApplyTheme()` + `SaveAs()`. Kiểm chứng ngay bằng cách xuất ảnh 6 Layout gốc ra `qa_renders/` để xác nhận giữ 100% nhận diện CNKT. |
| 2 | **Tràn chữ tiếng Việt / lệch dòng do font `9Slide Fonts`** | `Theme_CNKT_chinhthuc_lite.thmx` khai báo font `#9Slide02 Tieu de dai` / `#9Slide02 Noi dung dai`; nếu máy thiếu font này, PowerPoint tự fallback sang font khác rộng hơn | Kiểm tra danh sách font đã cài trên Windows trước khi dựng slide; nếu chưa cài `9Slide Fonts`, khóa font hiển thị sạch tiếng Việt (`Segoe UI` / `Calibri` hoặc `Arial` đồng bộ với theme), chừa lề an toàn `≥ 15%` và kiểm chứng 100% qua ảnh `qa_renders/slide_01..13.png`. |
| 3 | **Video `.mp4` không phát hoặc bị nền đen trên PowerPoint Windows** | Codec `vp9`/`av1` hoặc `yuv444p` không tương thích bộ giải mã Media Foundation của PowerPoint | Bắt buộc mã hóa FFmpeg với cờ chuẩn PowerPoint: `-c:v libx264 -pix_fmt yuv420p -profile:v high -level 4.1 -movflags +faststart -r 60`. Cài đặt `Auto-Play + Loop` trong XML slide và nhúng kèm ảnh tĩnh khung cuối làm `poster_frame` (dự phòng an toàn tuyệt đối khi chiếu). |
| 4 | **Hiệu ứng Morph (`Slide 6 → 7 → 8`) không mượt khi nhúng bằng `python-pptx`** | `python-pptx` không có API bậc cao cho `<p159:morph>` | Chèn trực tiếp thẻ XML chuẩn PowerPoint (`<mc:AlternateContent>` + `<p159:morph option="byObject"/>`) bằng `lxml` và đặt trùng `name` (`!!shape_id`) cho các khối chuyển tiếp giữa Slide 6, 7, 8. Nếu máy chiếu dùng Office cũ không hỗ trợ Morph, PowerPoint tự động fallback êm sang hiệu ứng `Fade`. |
| 5 | **Trễ tiến độ phòng bảo vệ khi chuyển giữa PowerPoint và Demo Web** | Mở trình duyệt thủ công mất thời gian hoặc mất mạng | Thiết kế Slide 13 làm slide chuyển tiếp rõ ràng; `demo_app.py` đã có sẵn chế độ dự phòng offline (Tầng 1 Dual Probe + Mock Generator) và mở sẵn tab trình duyệt trước giờ bảo vệ. |

---

> **Trạng thái chờ duyệt:** Kế hoạch đã hoàn tất. Xin người dùng rà soát và xác nhận (1) đồng ý kiến trúc 13 slide, (2) đồng ý chọn **Phương án A (Playwright + FFmpeg)** để cài `playwright`, và (3) cho phép chạy PowerPoint COM để tạo `template/base_theme.pptx` và xuất ảnh QA.
