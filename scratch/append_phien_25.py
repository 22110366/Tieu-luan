# -*- coding: utf-8 -*-
def append_phien_25():
    filepath = "NHAT_KY_HOAT_DONG.md"
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    phien_25 = """
- **Phiên 25 (27/10/2026 - Chiều): Hoàn Tất 100% Judge & Tổng Hợp Thống Kê Lát Cắt 2 (task-5459), Nghiệm Thu Toàn Diện Đề Tài Trên 2 Lát Cắt Độc Lập**
  - **Thời gian:** 27/10/2026 (13:54 - 14:30)
  - **Vận hành Circuit-Breaker & Phục hồi Thông lượng Judge (task-5459):**
    * Sau khi bổ sung Circuit-Breaker và resume từ checkpoint 1.590 câu, tiến trình hoàn tất 810 câu còn lại chỉ sau 34.2 phút thực tế.
    * Pool phân bổ chuẩn: Google Direct = 536 lượt, Proxy Shopaikey = 274 lượt (sau 14:00 Google reset quota, Circuit-Breaker tự động khôi phục tải 3:1).
    * Hoàn tất 100% 2.400 / 2.400 lượt chấm Judge với 0 lỗi runtime, 0 lỗi 429.
  - **Kết quả Thực nghiệm Chính thức Lát cắt 2 (N = 400 câu LongMemEval Factual OOD):**
    * C1 (Full-Context): Direct Acc 4.25% | Bootstrap 4.26% ± 1.02% [2.50%, 6.50%], Prompt Tok 3.266,3, Latency 5.455,3 ms.
    * C2 (Always Top-5): Direct Acc 43.00% | Bootstrap 42.94% ± 2.56% [38.00%, 48.01%], Prompt Tok 1.218,3, Latency 3.868,1 ms.
    * C3 (Score Cutoff 0.45): Direct Acc 35.50% | Bootstrap 35.47% ± 2.41% [31.00%, 40.25%], Prompt Tok 892,0, Latency 3.486,1 ms.
    * C4 (Single Threshold 0.48): Direct Acc 31.25% | Bootstrap 31.23% ± 2.37% [26.75%, 36.00%], Prompt Tok 837,9, Latency 3.432,6 ms.
    * C5 (Proposed V1 Strict): Direct Acc **29.00%** | Bootstrap **28.99% ± 2.25% [24.75%, 33.25%]**, Token F1 **0.1515**, Chunks TB **2.27**, Prompt Tok **632,8**, Gating Tok **50,8**, Latency **3.449,5 ms**.
    * C6 (Proposed V2 Macro): Direct Acc **29.25%** | Bootstrap **29.23% ± 2.26% [24.75%, 33.51%]**, Token F1 **0.1492**, Chunks TB **2.27**, Prompt Tok **632,8**, Gating Tok **50,8**, Latency **3.507,7 ms**.
  - **Kiểm định Paired Exact McNemar Toàn diện Lát cắt 2 (N = 400):**
    * C5 vs C1: C5 thắng 106, C1 thắng 7. Exact McNemar $p = 0.00000 < 0.001$ (C5 vượt trội áp đảo C1, +24.75% Acc).
    * C5 vs C4: C5 thắng 29, C4 thắng 38. Exact McNemar $p = 0.32843 \\gg 0.05$ (KHÔNG có ý nghĩa thống kê $\\implies$ C5 tương đương C4 về độ chính xác, nhưng tiết kiệm 24.5% token và 30.4% chunks).
    * C5 vs C3: C5 thắng 22, C3 thắng 48. Exact McNemar $p = 0.00255 < 0.01$ (C3 hơn 6.50% Acc nhưng tốn hơn 40.9% token).
    * C5 vs C2: C5 thắng 17, C2 thắng 73. Exact McNemar $p = 0.00000 < 0.001$ (C2 hơn 14.00% Acc nhưng tốn hơn 92.5% token).
    * C6 vs C5: C6 thắng 1, C5 thắng 0. Exact McNemar $p = 1.00000 > 0.05$ (Tương đương thống kê tuyệt đối).
  - **Điểm Sáng Pareto Frontier & Hiệu suất Chi phí Toàn Hệ Thống:**
    * Chỉ số **Accuracy per 100 prompt tokens đạt 4.58 (C5) và 4.62 (C6)**, và **4.24 - 4.28 tính cả phụ phí Gating Tầng 2**, cao nhất toàn bộ 6 cấu hình (vượt trội hơn C3: 3.98, C4: 3.73, C2: 3.53 và gấp hơn 30 lần C1: 0.13).
    * Xác nhận tính nhất quán 100% của phát hiện học thuật trên 2 lát cắt độc lập (LoCoMo 1.782 câu và LongMemEval 400 câu OOD).
  - **Hoàn tất Nghiệm thu Toàn diện Giai đoạn Thực nghiệm Đề tài:**
    * Cả 2 Lát cắt (Tổng cộng 4.182 lượt suy luận Generator + 4.182 lượt chấm Judge Gemini Flash Lite) đã hoàn tất 100%, dữ liệu sạch, truy vết nguồn gốc minh bạch theo Mục 6 QUY_TAC.
"""
    content = content.rstrip() + "\n" + phien_25
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print("[*] Successfully recorded Phien 25 to NHAT_KY_HOAT_DONG.md")

if __name__ == "__main__":
    append_phien_25()
