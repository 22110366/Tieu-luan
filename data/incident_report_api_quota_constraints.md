# BÁO CÁO SỰ CỐ VÀ GIỚI HẠN HẠ TẦNG QUOTA API (INCIDENT REPORT)
## Đề tài: Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent
* **Hạng mục:** Giới hạn hạ tầng thực nghiệm & Quản trị rủi ro API
* **Mô hình chuẩn hóa:** `gemini-3.5-flash-lite` (Google AI Studio)
* **Quy chuẩn tuân thủ:** Mục 4, 6, 7 tại [GEMINI.md](file:///c:/ncTLCN/GEMINI.md)

---

## 1. TỔNG QUAN SỰ CỐ CẠN KIỆT QUOTA NGÀY 16/10/2026

* **Thời điểm xảy ra:** ~13:29:26 (UTC+7), ngày 16/10/2026.
* **Tác vụ bị ảnh hưởng:** **Việc U** — Chạy lại Benchmark Giai đoạn B sạch trên tập Draw 42 ($N=200$ câu $\times$ 6 cấu hình = 1,200 lượt đánh giá end-to-end).
* **Vị trí dừng tiến trình:** Dừng tại **Câu 106 / 1,200** (cấu hình đầu tiên: `C1_FULL_CONTEXT`).
* **Trạng thái lỗi:** HTTP 429 (*Too Many Requests / Resource Exhausted*) đồng loạt trên tất cả các API key trong Key Pool (các key đang hoạt động chạm ngưỡng 500 requests/ngày của gói Free Tier).
* **Hành vi của hệ thống:** Script [run_stage_b_benchmark.py](file:///c:/ncTLCN/scratch/run_stage_b_benchmark.py) đã kích hoạt Exponential Backoff xoay vòng 5 lần qua toàn bộ các key; khi xác nhận toàn bộ pool đều bị 429, script đã **chủ động dừng an toàn** để bảo toàn dữ liệu.

---

## 2. BẢO TOÀN DỮ LIỆU & ĐÁNH GIÁ TÍNH NGUYÊN VẸN

| Tiêu chí | Kết quả kiểm tra | Trạng thái | Đánh giá |
|:---|:---:|:---:|:---|
| **Checkpoint file** ([benchmark_stage_b_runs.jsonl](file:///c:/ncTLCN/data/benchmark_stage_b_runs.jsonl)) | **105 bản ghi** | **An toàn 100%** | Đã hoàn tất và lưu sạch 105 câu đầu của `C1_FULL_CONTEXT`, không có dòng lỗi hay dữ liệu rác. |
| **ChromaDB Traces** ([benchmark_test_store](file:///c:/ncTLCN/data/benchmark_test_store)) | **Đúng 2,447 traces** | **Bảo toàn tuyệt đối** | Kiểm tra trực tiếp bảng `embeddings` qua SQLite: số lượng không đổi (Delta = 0), chứng minh cờ `eval_mode=True` (Việc T) đã chặn đứng triệt để nguy cơ ô nhiễm bộ nhớ. |
| **Cơ chế khôi phục (Resume)** | Khả dụng qua `(config, uid)` map | **Sẵn sàng** | Khi khởi động lại, script tự động bỏ qua 105 câu đã chạy và tiếp tục ngay từ câu 106. |

---

## 3. NGUYÊN NHÂN GỐC RỄ (ROOT CAUSE)

1. **Hạn mức ngặt nghèo của Free Tier:** Google AI Studio áp dụng trần 500 requests/ngày/key và 15 RPM. Một lượt benchmark end-to-end tiêu tốn ít nhất 2 lời gọi API (1 Generator + 1 Judge). Khi chạy đến câu 106 của C1, lượng request tích lũy cộng với các lần thăm dò/kiểm thử trước đó đã chạm ngưỡng trần trong ngày của toàn bộ các key trong pool.
2. **Cơ chế an toàn tự ngắt:** Script được thiết kế không loop vô hạn khi cạn pool, tránh rủi ro spam API dẫn đến việc bị khóa key vĩnh viễn từ phía nhà cung cấp.

---

## 4. QUYẾT ĐỊNH XỬ LÝ & LỘ TRÌNH TIẾP NỐI

* **Quyết định (Phương án A):** Lựa chọn chờ hạn mức quota hồi phục tự nhiên sau chu kỳ làm mới (reset) của Google AI Studio; **chưa kích hoạt thanh toán Pay-as-you-go** ở giai đoạn này.
* **Kế hoạch thực hiện:**
  1. Giữ nguyên trạng thái dừng an toàn hiện tại, không can thiệp thêm vào database hay file log.
  2. Khi Lawcy xác nhận *"quota đã hồi, chạy tiếp"*: chỉ cần khởi động lại lệnh chạy:
     ```powershell
     python scratch/run_stage_b_benchmark.py
     ```
  3. Script sẽ tự động nhận diện Checkpoint đã có (105 câu C1) và **tiếp tục đánh giá từ câu 106**, hoàn tất 95 câu còn lại của C1 trước khi chuyển sang C2, C3, C4, C5, C6.
* **Đề xuất cho giai đoạn sau:** Trước đợt benchmark chính thức toàn diện trên 1,444 câu LoCoMo ở Tuần 6-7, sẽ xem xét kích hoạt Pay-as-you-go cho 1 key chính thức để tránh ngắt quãng tương tự.

---

## 5. NHẬT KÝ MỐC THỜI GIAN SỰ CỐ QUOTA (TIMELINE LOG)

* **16/10/2026:** Chạm trần quota ở câu 106/1,200 của `C1_FULL_CONTEXT` (Lần 1).
* **24/10/2026, chạm trần 2,500 req/ngày (5 key) do chạy liên tiếp 2 lần (Lần 2 + Lần 3) trong cùng 1 ngày, dừng tại câu 85/1200 Lần 3.**
  * *Chi tiết:* Đợt chạy Lần 2 sáng 24/10 tiêu thụ 2,400 requests; đợt chạy Lần 3 (đã áp dụng chuẩn hóa prompt tiếng Anh triệt để) hoàn tất 84 câu đầu của `C1_FULL_CONTEXT` (~175 requests). Toàn bộ 5/5 keys chạm giới hạn 500 requests/ngày (`RESOURCE_EXHAUSTED`).
  * *Trạng thái:* Checkpoint 84 câu được bảo toàn an toàn trong [benchmark_stage_b_runs.jsonl](file:///c:/ncTLCN/data/benchmark_stage_b_runs.jsonl). Chroma Store bảo toàn 2,447 traces.
  * *Hành động:* Giữ trạng thái dừng an toàn, chờ hạn ngạch reset tự nhiên của Google sau ~6 giờ 21 phút (dự kiến ~14:00 chiều nay) để resume tiếp từ câu 85/1,200.
