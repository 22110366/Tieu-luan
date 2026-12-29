# KẾ HOẠCH XÂY DỰNG ỨNG DỤNG WEB DEMO BẢO VỆ TIỂU LUẬN CHUYÊN NGÀNH

- **Đề tài:** Xây dựng kiến trúc bộ nhớ kép (*Dual-Memory*) tích hợp *Retrieval Gating* cho AI Agent
- **Sinh viên thực hiện:** Phạm Quốc Long — MSSV: `22110366`
- **Giảng viên hướng dẫn:** ThS. Đoàn Minh Trí (Khoa CNTT – Trường ĐH Công nghệ Kỹ thuật TP.HCM)
- **Thư mục triển khai mới:** `C:\ncTLCN\demo\` *(không sửa mã nguồn lõi `dual_memory_agent.py`, `retrieval_gating.py`, `episodic_memory.py`, `semantic_memory.py` và không ghi đè `demo_app.py` cũ)*
- **Trạng thái:** Bản kế hoạch trình duyệt (chưa cài đặt thêm gói, chưa viết code ứng dụng — tuân thủ Mục 9 `QUY_TAC_NGHIEN_CUU_AGENT.md`).

---

## 1. Tổng quan mục tiêu & 3 Nguyên tắc trung thực học thuật

### 1.1. Đánh giá hiện trạng `demo_app.py` cũ & lý do xây mới tại `C:\ncTLCN\demo\`
- `C:\ncTLCN\demo_app.py` (`52 KB`, Streamlit `1.68.0`) đã khóa `eval_mode = True`, nhưng hiện **lỗi thời so với bản báo cáo & slide chốt**:
  1. Đang đọc log **Double-Truncation cũ** (`stage_c_run2_results.jsonl`, `stage_c_cut2_results.jsonl`) thay vì số liệu **Single-Pass chính thức** (`stage_c_cut1_single_pass_summary.json`, `stage_c_cut2_single_pass_summary.json`).
  2. Nạp kho `benchmark_dev_store` (`conv-26/30`), không khớp kịch bản bảo vệ 5 phút trên phiên **`conv-47`** (`P07`, `P05`, `P01`) và tập **Lát cắt 1** (`N = 210` vùng Tầng 2).
  3. Cơ chế rerun toàn trang của Streamlit gây nháy hình, thiếu thanh điều hướng 8 bước bấm 1-click và khó giữ bố cục 16:9 không cần cuộn trang trên máy chiếu.

### 1.2. Ba nguyên tắc học thuật & an toàn bắt buộc
1. **Đồng bộ 100% với bộ slide 13 trang (Zero-Hardcode):** Toàn bộ bảng OOD (`C2, C3 α=0,80, C4, C5` + ghi chú `C1, C6`), bảng Pareto `C2/C5/C9`, chỉ số `Acc / 100P` & `Acc / 100T`, tỷ lệ Tầng 2 `10,75%` đều đọc trực tiếp từ các tệp JSON chính thức trong `C:\ncTLCN\data\`. Giữ nguyên 3 nguyên tắc học thuật: (a) `C5` là *Resource Optimizer*, không có Accuracy cao nhất; (b) minh bạch chưa có đối chứng `C4` ngưỡng `0,44`; (c) Semantic Routing kích hoạt `0/1.782` trên benchmark chính, chỉ kiểm chứng riêng qua Controlled Probe `8/8` định tuyến đạt chuẩn (`P04` bộ sinh từ chối trung thực).
2. **Khóa cứng chỉ đọc `eval_mode = True` kèm bộ đếm `Δ = 0` trực tiếp trên UI:** Trước và sau mỗi lượt truy vấn `POST /api/query`, backend đọc `collection.count()` của cả Episodic Store và Semantic Store, hiển thị huy hiệu **`Chế độ chỉ đọc (eval_mode = True) • Δ = 0 bản ghi`** ngay trên thanh trạng thái.
3. **Chế độ song song `LIVE` vs `REPLAY LOG (Offline Backup)`:**
   - **`LIVE`:** Gọi trực tiếp `ChromaDB` (`benchmark_stage_c_store` + `benchmark_semantic_store`), `all-MiniLM-L6-v2` Dual Probe, `Ollama` (`gemma2:9b`), và `Google Direct API` (`gemini-3.5-flash-lite` cho Tầng 2).
   - **`REPLAY LOG (Offline Backup)`:** Đọc nguyên trạng bản ghi đã chạy từ `phase1b_controlled_probe_results.json` và `stage_c_cut1_c5_c6_single_pass_results.jsonl` phòng trường hợp Wi-Fi phòng bảo vệ chập chờn hoặc cạn quota. Gắn huy hiệu nguồn minh bạch **`LIVE`** (xanh lá) hoặc **`LOG REPLAY`** (xanh dương) — **tuyệt đối không mock/bịa kết quả**.

---

## 2. Đề xuất Công nghệ, Thư viện & Chuẩn thiết kế UI/UX

### 2.1. Hiện trạng môi trường máy (đã kiểm tra thực tế)
- **Python 3.12.0:** Đã cài sẵn **`fastapi 0.141.1`**, **`uvicorn 0.52.4`**, **`pydantic 2.12.5`**, **`streamlit 1.68.0`**.
- **Node.js:** Đã có **`Node v24.21.0`** + `npm`.
- **Hạ tầng suy luận & Kho dữ liệu:** Đã có `ollama.exe`, **13 Google Direct `GEMINI_API_KEY_*`** trong `.env`, đầy đủ các kho `benchmark_stage_c_store`, `benchmark_semantic_store` (`43` gists gồm `conv-47`), `benchmark_dev_store`.
- **Thư mục `.agent/skills/`:** Hiện chưa cài skill frontend cục bộ nào.

### 2.2. So sánh 2 phương án kỹ thuật

| Tiêu chí | **Phương án A (KHUYẾN NGHỊ): FastAPI + React (Vite + Tailwind + Framer Motion + Recharts)** | **Phương án B: Streamlit + Custom CSS + Plotly** |
|---|---|---|
| Cài đặt bổ sung | Backend **0 gói mới** (`fastapi`, `uvicorn` đã có sẵn). Frontend: `npm install` (`react`, `vite`, `tailwindcss`, `framer-motion`, `recharts`, `lucide-react` ~180 MB, mất ~30 giây) | 0 gói mới (`streamlit` đã có sẵn) |
| Trải nghiệm trình chiếu 60fps | **Rất mượt, 0 flicker:** Chuyển 8 bước tức thì, hiệu ứng X-Ray chạy luồng Tầng 1 → Tầng 2 → Adaptive-k mượt như sản phẩm nghiên cứu thực thụ | Rerun toàn trang mỗi lần bấm nút, dễ giật/chớp khung khi chuyển preset |
| Kiểm soát bố cục 16:9 máy chiếu | **Tuyệt đối:** Khóa khung `100vh` gọn gàng không cần cuộn trang, chữ to rõ từ hàng ghế Hội đồng, khớp 100% bảng màu HCM-UTE (`#0973BA`, `#EC2027`) | Khó kiểm soát chính xác chiều cao `100vh` và bố cục thẻ đa cột phức tạp |
| Độ ổn định khi bảo vệ | Build tĩnh `npm run build` rồi để **FastAPI phục vụ cả API lẫn file tĩnh** trên 1 cổng duy nhất (`http://127.0.0.1:8000`) — chỉ cần 1 lệnh khởi động duy nhất! | Chạy 1 lệnh `streamlit run` |

→ **Khuyến nghị:** Chọn **Phương án A (FastAPI + React/Vite/Tailwind + Framer Motion + Recharts)**, đóng gói thành 1 server FastAPI duy nhất (`http://127.0.0.1:8000`). Áp dụng bộ quy chuẩn thiết kế **AI Research Workbench** (nền sáng `#FFFFFF`/`#F8FAFC`, phân cấp thị giác rõ, motion có chủ đích theo nguyên tắc *Emil Kowalski*: chỉ animate chuyển trạng thái gating & thanh điểm cosine với spring mượt `220–320ms`, không hiệu ứng thừa gây nhiễu mắt Hội đồng).

---

## 3. Luồng điều khiển 8 bước trong 5 phút (Guided Defense Stepper)

Thanh điều hướng **8 bước bấm 1-click** cố định ở đầu màn hình (kèm nút **Câu hỏi tự do** để Hội đồng tự nhập kiểm chứng trực tiếp):

| Bước | Mốc giờ | Màn hình / Preset 1-click | Tham số & Kỳ vọng hiển thị (từ dữ liệu thật) |
|---|---|---|---|
| **1** | `0:00–0:20` | **Tổng quan X-Ray** | Thanh cấu hình (`C5` / `C6` / `C2`), huy hiệu `eval_mode = True (Δ = 0)`, sơ đồ Read-Path động, biểu đồ Top-5 cosine `(s₁..s₅)`, khung ký ức trích xuất & thẻ Token/Latency. |
| **2** | `0:20–1:00` | **P07 — RETRIEVE (C5, `conv-47`)** | `"What programming languages has James worked with?"` → `s₁ = 0,5800`, `HIGH_CONFIDENCE`, Tầng 1 chốt **`RETRIEVE`** (`0` gating token), Adaptive-k giữ **`3`** đoạn Episodic (`263` prompt tok), kèm đáp án. |
| **3** | `1:00–1:35` | **P05 — SKIP (C5, `conv-47`)** | `"How does quicksort partition an array in computer science?"` → `s₁ = 0,2119`, `LOW_CONFIDENCE`, **`SKIP`** (`0` đoạn ký ức), trả lời trực tiếp từ tri thức tham số (`92` prompt tok). |
| **4** | `1:35–2:25` | **Vùng Tầng 2 Cut 1 (`N = 210`)** | Chọn 1 câu cố định từ **Bảng Top 5 ứng viên bên dưới**. Hiển thị song song: Tầng 1 → TA-ARE `[YES]` → đáp án **C5 ĐÚNG** vs kết quả **C4 SAI** đã lưu + ghi chú: *"Ví dụ minh họa; kết luận thống kê dựa trên toàn bộ 210 câu (`35,71%` vs `21,43%`, `p = 0,00001`)"*. |
| **5** | `2:25–3:05` | **Bảng tổng hợp OOD (`N = 400`)** | Tải Zero-Hardcode từ `stage_c_cut2_single_pass_summary.json`: bảng `C2, C3 (α=0,80), C4, C5` (+ ghi chú `C1 = 4,26%`, `C6 = C5`), đủ `Acc/100P`, `Acc/100T`, huy hiệu Tầng 2 **`10,75% ≤ 15%`**, biểu đồ tương tác 6 nhóm năng lực OOD nêu rõ C5 thấp hơn C2 ở `temporal-reasoning` (`4,6%`) & `knowledge-update` (`36,1%`). |
| **6** | `3:05–4:00` | **Pareto `C2, C5, C9` Cut 1 (`N = 1.782`)** | Biểu đồ Pareto tương tác + bảng đối chiếu từ JSON gốc (`40,43%` vs `36,94%` vs `41,43%`; Tổng P+G `476,4` vs `342,4` vs `547,1`; nhấn mạnh `C9` tốn `+14,8%` tổng token và chưa hơn `C2` có ý nghĩa thống kê `p = 0,15422`). |
| **7** | `4:00–4:40` | **P01 — Semantic Routing (C6, `conv-47`)** | `"Hãy tóm tắt những gì chúng ta đã thảo luận trong tuần qua"` → `s₁ = 0,1796`, vùng thấp khớp Macro-Intent → định tuyến **`SEMANTIC`**, nạp **`2` gists** (`340` prompt tok vs C5 SKIP `95` tok) + thẻ đối chiếu C5 vs C6 + ghi chú: *"Phép thử có kiểm soát: 8/8 là độ đúng định tuyến, không phải 100% end-to-end QA (P04 bộ sinh từ chối trung thực)"*. |
| **8** | `4:40–5:00` | **Tổng kết & Sẵn sàng Q&A** | 3 con số đinh đánh đổi Accuracy–Token (`12,25 Acc/100P`, `-36,7%` prompt token, `10,75%` Tầng 2 OOD) + nút **Reset / Hỏi tự do** cho Hội đồng. |

### 3.1. Top 5 ứng viên câu hỏi cho Bước 4 (trích trực tiếp từ 37 ca C5 Single-Pass ĐÚNG vs C4 SAI trên Cut 1 `N = 210`)

Toàn bộ 5 ứng viên dưới đây đều đã xác minh tồn tại kho vector trên `data/benchmark_stage_c_store`:

| # | `UID` | Phiên | Vùng Tầng 2 | `s₁` | `Δs` | Câu hỏi | Đáp án chuẩn | C5 SP (**ĐÚNG**) vs C4 (**SAI**) |
|---|---|---|---|---|---|---|---|---|
| **1 (Đề xuất)** | `conv-47_qa_0104_cat4` | **`conv-47`** *(trùng P01/P05/P07)* | `AMBIGUOUS_FALLBACK` | `0,4520` | `0,0809` | *"Where did James plan to visit after Toronto?"* | `Vancouver` | **C5:** `Vancouver.` (k=3)<br/>**C4:** `This information is not mentioned.` |
| **2** | `conv-47_qa_0125_cat4` | **`conv-47`** | `AMBIGUOUS_FALLBACK` | `0,4755` | `0,1354` | *"What did James prepare for the first time in the cooking class?"* | `Omelette` | **C5:** `James prepared a great omelette...` (k=3)<br/>**C4:** `This is not mentioned.` |
| **3** | `conv-47_qa_0131_cat4` | **`conv-47`** | `AMBIGUOUS_FALLBACK` | `0,4716` | `0,0672` | *"What did John use to play when he was younger to let off steam?"* | `drums` | **C5:** `John used to play drums...` (k=3)<br/>**C4:** `This is not mentioned.` |
| **4** | `conv-47_qa_0132_cat4` | **`conv-47`** | `AMBIGUOUS_FALLBACK` | `0,4680` | `0,0692` | *"What career milestone did John achieve recently in September 2022?"* | `making his first mobile game` | **C5:** `...creating a mobile game.` (k=3)<br/>**C4:** `This information is not mentioned...` |
| **5 (Mirage)** | `conv-42_qa_0146_cat4` | `conv-42` | **`MIRAGE_DOWNGRADE`** | `0,5287` | **`0,0144`** | *"What motivates Joanna to keep writing even on tough days?"* | `Knowing that her writing can make a difference` | **C5:** `Writing and creative projects...` (k=3)<br/>**C4:** Dài dòng / lạc ý (chấm NO) |

> **Gợi ý chọn:** **Ứng viên #1 (`conv-47_qa_0104_cat4`)** ngắn gọn nhất (8 từ), đáp án 1 từ (`Vancouver`), nằm ngay trên cùng phiên `conv-47` với Bước 2/3/7, tương phản rõ rệt giữa C5 ĐÚNG và C4 bỏ sót hoàn toàn. (Nếu bạn muốn trình diễn riêng hiện tượng đỉnh phẳng `MIRAGE_DOWNGRADE`, có thể chọn **Ứng viên #5 `conv-42_qa_0146_cat4`**).

---

## 4. Bản thiết kế UI/UX (Wireframe 16:9 & Hệ thống thị giác)

- **Bảng màu đồng bộ 100% slide HCM-UTE:** Nền `#FFFFFF` / `#F8FAFC`, nhấn chính `#0973BA`, cảnh báo/Tầng 2 `#EC2027`, xanh ngọc Semantic `#0F766E`, chữ chính `#1E293B`, chữ phụ `#475569`, hàng nổi bật `#E6F2FA`, font `Segoe UI` / `Inter`.
- **Khung màn hình 16:9 không cuộn (`100vh` trên Full HD 1920×1080):**
  - **Top Bar (`56px`):** Logo/tên đề tài + nút chuyển **`LIVE` / `REPLAY LOG`** + huy hiệu **`eval_mode = True | Δ = 0`** + nút **Warm-up Ollama**.
  - **Guided Stepper Bar (`48px`):** 8 nút bấm 1-click (`B1` → `B8`) kèm mốc thời gian dự kiến.
  - **Main Workspace (`calc(100vh - 104px)`):**
    - *Ở các bước X-Ray (B1, B2, B3, B4, B7):* Chia 2 cột cân đối:
      - **Cột trái (45%):** Ô câu hỏi + chọn cấu hình (`C5` / `C6` / `C2`) + **Sơ đồ luồng Read-Path động** (sáng từng bước B1 → B2 → B3/SKIP → B4) + **Khối câu trả lời & Thẻ đối chiếu Token/Latency** (so song song với `C4` ở B4, hoặc `C5` vs `C6` ở B7).
      - **Cột phải (55%):** **Biểu đồ 5 cột cosine `(s₁..s₅)`** vẽ đường ngưỡng `τ_low = 0,44`, `τ_high = 0,48` và thanh đo `Δs` + **Danh sách đoạn ký ức** (highlight xanh 3–4 đoạn được Adaptive-k giữ lại, làm mờ gạch ngang đoạn bị cắt bỏ; hoặc hiển thị 2 Semantic Gists ở B7).
    - *Ở các bước Benchmark (B5 OOD, B6 Pareto C2/C5/C9, B8 Tổng kết):* Hiển thị bảng dữ liệu Zero-Hardcode sắc nét kết hợp biểu đồ `Recharts` tương tác (hover xem chi tiết từng điểm).

---

## 5. Kiến trúc thư mục & API Endpoints (`C:\ncTLCN\demo\`)

```text
C:\ncTLCN\demo\
├── KE_HOACH_WEB_DEMO.md          # Tài liệu kế hoạch này
├── backend/
│   ├── main.py                   # FastAPI server (phục vụ /api/* và frontend/dist tĩnh trên cổng 8000)
│   ├── engine_service.py         # Wrapper chỉ-đọc (eval_mode=True) gọi RetrievalGatingEngine, Ollama & ChromaDB
│   └── data_loader.py            # Đọc Zero-Hardcode JSON/JSONL từ C:\ncTLCN\data\ cho B4, B5, B6 & Replay Log
├── frontend/                     # React + Vite + Tailwind + Framer Motion + Recharts + Lucide
│   ├── package.json
│   └── src/
│       ├── App.tsx               # Guided 8-Step Stepper + Top Bar + LIVE/REPLAY toggle
│       ├── components/
│       │   ├── XRayView.tsx      # B1, B2, B3, B4, B7 (Cosine Chart + Flow Stepper + Chunk Cards + Answer)
│       │   ├── OodBenchView.tsx  # B5 (Bảng OOD N=400 + Biểu đồ 6 năng lực)
│       │   ├── ParetoC9View.tsx  # B6 (Biểu đồ Pareto + Bảng C2/C5/C9)
│       │   └── SummaryView.tsx   # B8 (Tổng kết 3 chỉ số đinh + Q&A Reset)
└── start_demo.bat                # Script khởi động 1 click (bật FastAPI cổng 8000 & mở trình duyệt)
```

- **Các API Endpoints chính:**
  - `GET /api/health` — Kiểm tra trạng thái ChromaDB (đếm số bản ghi hiện tại), Ollama (`gemma2:9b`), và Google Direct API key.
  - `POST /api/warmup` — Làm nóng `all-MiniLM-L6-v2` + `gemma2:9b` trước giờ bảo vệ (0 bản ghi ghi thêm).
  - `GET /api/presets` — Trả về danh sách preset 8 bước kèm câu Bước 4 đã chốt.
  - `POST /api/query` — Chạy 1 truy vấn (`mode: "live" | "replay"`, `config: "C5" | "C6" | "C2"`, `session_id`, `query`), trả về đầy đủ `s1..s5`, `delta_s`, `zone`, `tier_used`, `decision`, `target_store`, `k_star`, `k_final`, `kept_chunks`, `dropped_chunks`, `semantic_gists`, `answer`, `prompt_tokens`, `gating_tokens`, `latency_ms`, `db_count_before`, `db_count_after` (`delta = 0`).
  - `GET /api/benchmarks/ood` — Số liệu Cut 2 OOD (`N = 400`) + 6 nhóm năng lực trực tiếp từ JSON/JSONL.
  - `GET /api/benchmarks/pareto-c9` — Số liệu Cut 1 (`N = 1.782`, `C1–C6, C9`) + Tầng 2 (`N = 210`).

---

## 6. Kế hoạch kiểm thử (Backend + Kiểm toán số liệu + Visual QA)

1. **Kiểm thử an toàn chỉ-đọc (`eval_mode = True`):** Chạy tự động đủ 8 bước ở chế độ `LIVE`, xác nhận `db_count_after - db_count_before == 0` trên cả `benchmark_stage_c_store` và `benchmark_semantic_store`.
2. **Kiểm toán số liệu chéo:** So sánh JSON trả về từ `/api/benchmarks/ood`, `/api/benchmarks/pareto-c9` và `/api/presets` với `presentation/data/slides_spec.json` xác nhận **0 sai lệch**.
3. **Visual QA bằng Playwright (1920×1080):** Chụp ảnh tự động cả 8 bước của ứng dụng web, tự mở xem trực tiếp từng màn hình để bảo đảm không tràn chữ, không phải cuộn trang, biểu đồ sắc nét.

---

## 7. Rủi ro khi demo trực tiếp & Phương án dự phòng

| Rủi ro | Phương án phòng ngừa tích hợp sẵn |
|---|---|
| **Ollama `gemma2:9b` cold-start chậm 8–12s ở câu đầu** | Tích hợp nút **Warm-up** trên thanh Top Bar để nạp sẵn model vào VRAM trước khi bước lên bảo vệ. |
| **Mất Wi-Fi / hết quota Gemini API ở Bước 4 (Tầng 2)** | Nút gạt **`REPLAY LOG`** ngay trên Top Bar (hoặc tự động gợi ý chuyển khi timeout > 10s), hiển thị nguyên trạng bản ghi thật đã chạy kèm huy hiệu `LOG REPLAY` minh bạch. |
| **Hội đồng hỏi câu ngoài kịch bản** | Ô nhập tự do luôn sẵn sàng trên màn hình X-Ray, chạy live với `eval_mode = True` trên kho `conv-47`. |

---

> **Trạng thái chờ duyệt:** Xin bạn xác nhận (1) chọn **Phương án A (FastAPI + React/Vite/Tailwind + Framer Motion + Recharts)** hay Phương án B (Streamlit), và (2) chốt **1 câu hỏi từ Top 5 ứng viên** cho Bước 4 (khuyến nghị **#1 `conv-47_qa_0104_cat4`**) để bắt đầu triển khai.
