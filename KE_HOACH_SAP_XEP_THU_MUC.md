# KẾ HOẠCH QUY HOẠCH VÀ SẮP XẾP CẤU TRÚC THƯ MỤC DỰ ÁN
## Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent

> **Lý do cần sắp xếp:** Thư mục gốc `c:\ncTLCN` hiện có hơn **66 tệp tin** nằm lẫn lộn ở cùng một cấp thư mục (hơn 25 bài báo PDF nặng hàng chục MB, 15+ tài liệu Word/PowerPoint báo cáo tiến độ, 3 module mã nguồn cốt lõi, 3 file unit test, 5 script sinh tài liệu, các file log và vector store). Tình trạng này gây khó khăn cho việc quản lý mã nguồn, đồng bộ Git, và tăng nguy cơ nhầm lẫn phiên bản.

---

## 1. CẤU TRÚC THƯ MỤC MỤC TIÊU ĐỀ XUẤT

Một cấu trúc chuẩn mực cho dự án nghiên cứu khoa học và kỹ thuật phần mềm AI Agent được đề xuất như sau:

```text
ncTLCN/
├── .agents/                                # Quy tắc và cấu hình Agent AI (giữ nguyên)
│   └── rules/
│       └── QUY_TAC_NGHIEN_CUU_AGENT.md
├── GEMINI.md                               # Bộ quy tắc nghiên cứu bắt buộc (đặt tại Root cho IDE)
├── README.md                               # Hướng dẫn tổng quan dự án (khởi tạo mới)
├── HIEN_TRANG_DU_AN.md                     # File quản lý: Hiện trạng tổng thể dự án
├── NHAT_KY_HOAT_DONG.md                    # File quản lý: Biên niên sử làm việc (Work Log)
├── NGU_CANH_DU_AN.md                       # File quản lý: Ngữ cảnh vĩnh cửu (SSOT)
├── KE_HOACH_SAP_XEP_THU_MUC.md             # File này: Sơ đồ và quy hoạch thư mục
│
├── src/                                    # [MÃ NGUỒN CỐT LÕI CỦA ĐỀ TÀI]
│   ├── __init__.py
│   ├── episodic_memory.py                  # Module Hải mã (ChromaDB/FAISS, L2, Dual-Probe)
│   ├── semantic_memory.py                  # Module Vỏ não mới (Batch Summarization, SoS, Age Decay)
│   ├── retrieval_gating.py                 # Module Cổng Retrieval Gating 2 tầng (Trọng tâm TLCN)
│   └── dual_memory_agent.py                # Agent tích hợp toàn hệ thống (Triển khai Tuần 5–7)
│
├── tests/                                  # [BỘ KIỂM THỬ ĐƠN VỊ TỰ ĐỘNG - UNIT TESTS]
│   ├── __init__.py
│   ├── test_episodic_memory.py             # 6 tests kiểm tra Episodic Memory
│   ├── test_semantic_memory.py             # 7 tests kiểm tra Semantic Memory
│   └── test_retrieval_gating.py            # 8 tests kiểm tra Retrieval Gating
│
├── tools/                                  # [CÔNG CỤ TIỆN ÍCH & SINH TÀI LIỆU]
│   ├── make_report_docx.py                 # Script tự động tạo báo cáo tiến độ .docx
│   ├── make_presentation_pptx.py           # Script tự động tạo slide thuyết trình .pptx
│   ├── make_code_guide_docx.py             # Script tự động tạo cẩm nang giải thích code .docx
│   ├── make_script_docx.py                 # Script tự động tạo kịch bản thuyết trình .docx
│   └── generate_comprehensive_guide_docx.py # Script tạo tài liệu hướng dẫn toàn diện .docx
│
├── docs/                                   # [TOÀN BỘ TÀI LIỆU, BÁO CÁO & THUYẾT MINH]
│   ├── architecture/                       # Tài liệu thiết kế kiến trúc & cơ sở lý thuyết
│   │   ├── BANG_TRUY_VET_CO_SO.md          # Bảng truy vết 17 dòng cơ sở thiết kế
│   │   ├── KIEN_TRUC_V2_VA_CO_SO.md        # Bản thiết kế kiến trúc V2
│   │   ├── KIEN_TRUC_V3_VA_CO_SO.md        # Bản thiết kế kiến trúc V3 (Chuẩn hiện hành)
│   │   ├── tong_hop_cac_paper_nghien_cuu.md
│   │   ├── tong_hop_cac_paper_nghien_cuu_v2.md
│   │   └── tong_hop_cac_paper_nghien_cuu_v3.md # Thẩm định toàn văn 20 bài báo
│   │
│   ├── progress_reports/                   # Báo cáo tiến độ các tuần & Đề cương nộp Thầy/Cô
│   │   ├── DE_CUONG_TLCN_PhamQuocLong_22110366_DualMemory_v2.docx
│   │   ├── KeHoach_TienDo_TLCN_PhamQuocLong_22110366.xlsx
│   │   ├── BaocaocongviecTLCNweek1_2.md & .docx
│   │   ├── BaocaocongviecTLCNweek3_4.md
│   │   ├── Bao_Cao_Tien_Do_TLCN_v3.md & .docx & .pptx
│   │   ├── Giai_Thich_Code_Va_Ket_Qua_Thuc_Nghiem_V3.md & .docx
│   │   └── Kich_Ban_Thuyet_Trinh_TLCN_v3.md & .docx
│   │
│   └── papers/                             # Kho tài liệu nghiên cứu gốc (PDF & Markdown trích xuất)
│       ├── Cognitive Science - 2011 - O’Reilly... (.pdf & .md)
│       ├── The Organization of Behavior-2015... (.pdf & .md)
│       ├── HEMA (2025)-2504.16754v1... (.pdf & .md)
│       ├── HippoRAG-2404.16789v3... (.pdf & .md)
│       ├── CraniMem-2603.15642v1... (.pdf & .md)
│       ├── ScrapMem-2605.03804v2... (.pdf & .md)
│       ├── Human-Inspired Memory Architecture-2605.08538v1... (.pdf & .md)
│       ├── The Magnitude Mirage.pdf
│       ├── FrugalGPT (Chen, Zaharia, Zou, 2023).pdf
│       ├── Adaptive-k.pdf
│       ├── BalanceRAG.pdf
│       ├── Judge, Retrieve, or Abstain.pdf
│       ├── LoCoMo.pdf
│       ├── LongMemEval.pdf
│       ├── RetrievalQA, arXiv 2402.16457.pdf
│       ├── SmartSearch (2603.15599).pdf
│       ├── FluxMem (2602.14038).pdf
│       ├── Beyond Self-Knowledge.pdf
│       ├── EpiCache.pdf
│       ├── Bài quét ngưỡng argmax F1.pdf
│       ├── Nghiên cứu embedding viễn thông.pdf
│       ├── Khảo sát bộ nhớ agent.pdf
│       ├── Khảo sát uncertainty cho LLM agent.pdf
│       └── Evaluating Very Long-Term Conversational Memory of LLM Agents.pdf
│
├── data/                                   # [DỮ LIỆU VECTOR STORE, LOGS & BENCHMARKS]
│   ├── demo_gating_logs.jsonl              # Log quyết định Gating thực tế
│   ├── demo_gating_store/                  # ChromaDB vector store của demo gating
│   ├── demo_episodic_memory/               # ChromaDB store của episodic
│   ├── demo_semantic_epi_store/            # ChromaDB store mẫu của semantic
│   ├── demo_semantic_sem_store/            # JSON store của gists semantic
│   └── benchmarks/                         # Chứa LoCoMo & LongMemEval (Tuần 5–7)
│
└── misc/                                   # [FILE LINH TINH, BẢN NHÁP & NGOẠI LAI]
    ├── Ali_et_al-2026-Journal_of_Saudi_Chemical_Society.pdf # Paper hóa học ngoại lai (9.8 MB)
    ├── Bao_Cao_Tien_Do_TLCN.pptx           # Bản slide nháp cũ
    ├── Bao_Cao_Tien_Do_TLCN_v3_capnhat.docx # Bản cập nhật phụ
    └── Giai_Thich_Chi_Tiet_Output_Va_Code_TLCN_v3.docx # Bản nháp thuyết minh cũ
```

---

## 2. BẢNG ÁNH XẠ TOÀN BỘ 66+ FILE HIỆN TẠI VÀO VỊ TRÍ MỚI

| STT | Tên file hiện tại ở thư mục gốc | Loại tệp tin | Thư mục chuyển đến | Lý do phân loại |
| :---: | :--- | :---: | :--- | :--- |
| **Nhóm 1: Mã nguồn cốt lõi (Core Source Code)** |
| 1 | `episodic_memory.py` | Code Python | `src/episodic_memory.py` | Module bộ nhớ sự kiện (Hippocampus) |
| 2 | `semantic_memory.py` | Code Python | `src/semantic_memory.py` | Module bộ nhớ ngữ nghĩa (Neocortex) |
| 3 | `retrieval_gating.py` | Code Python | `src/retrieval_gating.py` | Module Cổng kiểm soát truy xuất |
| **Nhóm 2: Bộ kiểm thử đơn vị (Unit Tests)** |
| 4 | `test_episodic_memory.py` | Test Python | `tests/test_episodic_memory.py` | 6 tests cho episodic memory |
| 5 | `test_semantic_memory.py` | Test Python | `tests/test_semantic_memory.py` | 7 tests cho semantic memory |
| 6 | `test_retrieval_gating.py` | Test Python | `tests/test_retrieval_gating.py` | 8 tests cho retrieval gating |
| **Nhóm 3: Tiện ích & Script sinh tài liệu (Tools)** |
| 7 | `make_report_docx.py` | Tool Python | `tools/make_report_docx.py` | Sinh báo cáo tiến độ Word |
| 8 | `make_presentation_pptx.py` | Tool Python | `tools/make_presentation_pptx.py` | Sinh bài thuyết trình PPTX |
| 9 | `make_code_guide_docx.py` | Tool Python | `tools/make_code_guide_docx.py` | Sinh cẩm nang code Word |
| 10 | `make_script_docx.py` | Tool Python | `tools/make_script_docx.py` | Sinh kịch bản thuyết minh Word |
| 11 | `generate_comprehensive_guide_docx.py` | Tool Python | `tools/generate_comprehensive_guide_docx.py` | Sinh cẩm nang toàn diện Word |
| **Nhóm 4: Báo cáo tiến độ & Kế hoạch (Progress Reports)** |
| 12 | `DE_CUONG_TLCN_PhamQuocLong_22110366_DualMemory_v2.docx` | Tài liệu Word | `docs/progress_reports/` | Đề cương nghiên cứu TLCN chính thức |
| 13 | `KeHoach_TienDo_TLCN_PhamQuocLong_22110366.xlsx` | Bảng tính Excel | `docs/progress_reports/` | Bảng kế hoạch tiến độ tuần |
| 14 | `BaocaocongviecTLCNweek1_2.md` | Báo cáo Markdown | `docs/progress_reports/` | Báo cáo tiến độ Tuần 1-2 |
| 15 | `BaocaocongviecTLCNweek1_2.docx` | Báo cáo Word | `docs/progress_reports/` | Báo cáo tiến độ Tuần 1-2 |
| 16 | `BaocaocongviecTLCNweek3_4.md` | Báo cáo Markdown | `docs/progress_reports/` | Báo cáo tiến độ Tuần 3-4 |
| 17 | `Bao_Cao_Tien_Do_TLCN_v3.md` | Báo cáo Markdown | `docs/progress_reports/` | Báo cáo tiến độ V3 |
| 18 | `Bao_Cao_Tien_Do_TLCN_v3.docx` | Báo cáo Word | `docs/progress_reports/` | Báo cáo tiến độ V3 |
| 19 | `Bao_Cao_Tien_Do_TLCN_v3.pptx` | Bài trình chiếu PPTX | `docs/progress_reports/` | Slide thuyết trình V3 chuẩn |
| 20 | `Giai_Thich_Code_Va_Ket_Qua_Thuc_Nghiem_V3.md` | Cẩm nang Markdown | `docs/progress_reports/` | Cẩm nang giải thích code & output |
| 21 | `Giai_Thich_Code_Va_Ket_Qua_Thuc_Nghiem_V3.docx` | Cẩm nang Word | `docs/progress_reports/` | Cẩm nang giải thích code & output |
| 22 | `Kich_Ban_Thuyet_Trinh_TLCN_v3.md` | Kịch bản Markdown | `docs/progress_reports/` | Kịch bản trình bày trực tiếp |
| 23 | `Kich_Ban_Thuyet_Trinh_TLCN_v3.docx` | Kịch bản Word | `docs/progress_reports/` | Kịch bản trình bày trực tiếp |
| **Nhóm 5: Kiến trúc & Tổng hợp nghiên cứu (Architecture)** |
| 24 | `BANG_TRUY_VET_CO_SO.md` | Cơ sở thiết kế | `docs/architecture/` | Bảng truy vết 17 dòng bắt buộc |
| 25 | `KIEN_TRUC_V2_VA_CO_SO.md` | Thiết kế hệ thống | `docs/architecture/` | Thiết kế kiến trúc V2 cũ |
| 26 | `KIEN_TRUC_V3_VA_CO_SO.md` | Thiết kế hệ thống | `docs/architecture/` | Thiết kế kiến trúc V3 chuẩn |
| 27 | `tong_hop_cac_paper_nghien_cuu.md` | Tổng hợp paper | `docs/architecture/` | Tổng hợp paper V1 |
| 28 | `tong_hop_cac_paper_nghien_cuu_v2.md` | Tổng hợp paper | `docs/architecture/` | Tổng hợp paper V2 |
| 29 | `tong_hop_cac_paper_nghien_cuu_v3.md` | Tổng hợp paper | `docs/architecture/` | Tổng hợp toàn văn 20 papers V3 |
| **Nhóm 6: Bài báo khoa học nghiên cứu (Papers - PDF & Markdown trích xuất)** |
| 30 | `Cognitive Science - 2011 - O’Reilly...pdf` & `.md` | Paper | `docs/papers/` | Thuyết CLS kinh điển |
| 31 | `The Organization of Behavior...pdf` & `.md` | Paper | `docs/papers/` | Định luật Hebbian (1949/2015) |
| 32 | `HEMA (2025)-2504.16754v1.pdf` & `.md` | Paper | `docs/papers/` | Baseline HEMA (SoS, Decay, Pruning) |
| 33 | `HippoRAG-2404.16789v3.pdf` & `.md` | Paper | `docs/papers/` | Bộ nhớ đồ thị tri thức HippoRAG |
| 34 | `CraniMem-2603.15642v1.pdf` & `.md` | Paper | `docs/papers/` | Cổng Cortex Gate (arXiv 2026) |
| 35 | `ScrapMem-2605.03804v2.pdf` & `.md` | Paper | `docs/papers/` | Kiến trúc nén bộ nhớ (arXiv 2026) |
| 36 | `Human-Inspired Memory Architecture...pdf` & `.md` | Paper | `docs/papers/` | Nghiên cứu của Microsoft Research 2026 |
| 37 | `The Magnitude Mirage.pdf` | Paper | `docs/papers/` | Nghiên cứu Score Gap (Holdcroft 09/2026) |
| 38 | `FrugalGPT (Chen, Zaharia, Zou, 2023).pdf` | Paper | `docs/papers/` | Nguyên lý Cascade rẻ trước đắt sau |
| 39 | `Adaptive-k.pdf` | Paper | `docs/papers/` | Thuật toán cắt dốc dốc nhất (Taguchi 2025) |
| 40 | `BalanceRAG.pdf` | Paper | `docs/papers/` | Cân bằng tri thức tham số (2026) |
| 41 | `Judge, Retrieve, or Abstain.pdf` | Paper | `docs/papers/` | Hiệu chuẩn rủi ro 2 ngưỡng (COLM 2026) |
| 42 | `LoCoMo.pdf` | Paper | `docs/papers/` | Benchmark LoCoMo (ACL 2024) |
| 43 | `LongMemEval.pdf` | Paper | `docs/papers/` | Benchmark LongMemEval (ICLR 2025) |
| 44 | `RetrievalQA, arXiv 2402.16457.pdf` | Paper | `docs/papers/` | Cấu trúc Prompt TA-ARE (ACL 2024) |
| 45 | `SmartSearch (2603.15599).pdf` | Paper | `docs/papers/` | Baseline cắt điểm SmartSearch (2026) |
| 46 | `FluxMem (2602.14038).pdf` | Paper | `docs/papers/` | Quét ngưỡng Dev set (2026) |
| 47 | `Beyond Self-Knowledge.pdf` | Paper | `docs/papers/` | Cảnh báo token probe overhead (2026) |
| 48 | `EpiCache.pdf` | Paper | `docs/papers/` | Cảnh báo điểm ảo trên Adversarial (2026) |
| 49 | `Bài quét ngưỡng argmax F1.pdf` | Paper | `docs/papers/` | Phương pháp tối ưu F1 trên dev set |
| 50 | `Nghiên cứu embedding viễn thông.pdf` | Paper | `docs/papers/` | Phân bố Cosine theo mô hình nhúng |
| 51 | `Khảo sát bộ nhớ agent.pdf` | Paper | `docs/papers/` | Khảo sát tổng quan bộ nhớ AI Agent |
| 52 | `Khảo sát uncertainty cho LLM agent.pdf` | Paper | `docs/papers/` | Khảo sát UQ và Routing (2026) |
| 53 | `Evaluating Very Long-Term Conversational...pdf` | Paper | `docs/papers/` | Đánh giá bộ nhớ hội thoại dài hạn |
| **Nhóm 7: File tài liệu linh tinh, bản nháp cũ & ngoại lai (Misc & Archive)** |
| 54 | `Ali_et_al-2026-Journal_of_Saudi_Chemical_Society.pdf` | Paper ngoại lai | `misc/` | File PDF hóa học không thuộc phạm vi đề tài (9.8 MB) |
| 55 | `Bao_Cao_Tien_Do_TLCN.pptx` | Slide cũ | `misc/` | Bản slide nháp giai đoạn trước |
| 56 | `Bao_Cao_Tien_Do_TLCN_v3_capnhat.docx` | File nháp | `misc/` | Bản Word sao lưu phụ |
| 57 | `Giai_Thich_Chi_Tiet_Output_Va_Code_TLCN_v3.docx` | File nháp | `misc/` | Bản nháp giải thích code cũ |
| **Nhóm 8: File hệ thống & Quản trị dự án (Giữ nguyên tại Root)** |
| 58 | `GEMINI.md` / `QUY_TAC_NGHIEN_CUU_AGENT.md` | Quy tắc IDE | Thư mục gốc | Bắt buộc nằm tại Root để IDE/Agent nạp context |
| 59 | `HIEN_TRANG_DU_AN.md` | Hiện trạng | Thư mục gốc | Nắm bắt tình trạng dự án tức thì |
| 60 | `NHAT_KY_HOAT_DONG.md` | Work log | Thư mục gốc | Cập nhật nhật ký sau mỗi phiên làm việc |
| 61 | `NGU_CANH_DU_AN.md` | Ngữ cảnh | Thư mục gốc | SSOT ngữ cảnh nghiên cứu của dự án |
| 62 | `KE_HOACH_SAP_XEP_THU_MUC.md` | Quy hoạch | Thư mục gốc | Hướng dẫn định vị và cấu trúc dự án |

---

## 3. GIẢI PHÁP KỸ THUẬT BẢO TOÀN MÃ NGUỒN VÀ UNIT TESTS

Khi di chuyển các file mã nguồn vào `src/` và các file test vào `tests/`, cần bảo đảm:
1. **Không làm gãy lệnh `import` giữa các module:**
   - Trong `src/__init__.py`: Giữ file rỗng để biến `src` thành Python package.
   - Khi chạy từ thư mục gốc, mã nguồn có thể được nạp bằng cách thêm `sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))` vào đầu các file test trong `tests/`.
2. **Lệnh thực thi kiểm thử tự động toàn diện:**
   ```powershell
   python -m unittest discover -s tests -t . -p "test_*.py"
   ```
   Lệnh này tự động nhận diện thư mục gốc (`-t .`) và thư mục test (`-s tests`), bảo đảm toàn bộ 21 unit tests vẫn chạy trơn tru 100%.
3. **Các script trong `tools/`:**
   - Thêm logic trỏ đường dẫn file đầu ra về đúng thư mục `docs/progress_reports/`.

---

## 4. LỘ TRÌNH THỰC HIỆN DI CHUYỂN AN TOÀN (3 BƯỚC)

- **Bước 1 (Tạo cấu trúc thư mục mới):**
  - Tạo các thư mục con: `src/`, `tests/`, `tools/`, `docs/architecture/`, `docs/progress_reports/`, `docs/papers/`, `misc/`.
- **Bước 2 (Di chuyển các tài liệu tĩnh trước):**
  - Di chuyển các file PDF và bài báo sang `docs/papers/`.
  - Di chuyển các file báo cáo `.docx`, `.pptx` sang `docs/progress_reports/`.
  - Di chuyển các file tài liệu linh tinh sang `misc/`.
  - Kiểm tra xem mã nguồn ở thư mục gốc có bị ảnh hưởng gì không.
- **Bước 3 (Di chuyển mã nguồn và kiểm thử):**
  - Di chuyển `episodic_memory.py`, `semantic_memory.py`, `retrieval_gating.py` vào `src/`.
  - Di chuyển các file `test_*.py` vào `tests/` kèm cập nhật `sys.path`.
  - Chạy lại toàn bộ `python -m unittest discover` để chứng minh 100% tests PASSED trước khi hoàn tất.
