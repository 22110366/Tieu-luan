# -*- coding: utf-8 -*-
"""
Cap nhat bang ket qua nghiem thu Lat cat 2 vao NGU_CANH_DU_AN.md
"""

def update_cut2_ngu_canh():
    filepath = "NGU_CANH_DU_AN.md"
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    cut2_section = """

### LÁT CẮT 2: HOÀN TẤT CHÍNH THỨC (NGHIỆM THU 100% CẢ 6 CẤU HÌNH, N = 400 CÂU LONGMEMEVAL FACTUAL OOD)
*Thời điểm nghiệm thu chính thức: 27/10/2026. Toàn bộ 6 cấu hình đã hoàn tất 100% Generator + 100% LLM Judge (Gemini 3.5 Flash Lite qua pool kết hợp Google Direct + Proxy 3:1) + Kiểm định thống kê Bootstrap 95% CI (B=1.000) và Paired Exact McNemar.*

| Cấu hình | N câu | QA Accuracy (Direct) | Bootstrap QA Acc (Mean ± Std [95% CI]) | Token F1 | Chunks TB ($K_{\\text{avg}}$) | Prompt Tokens | Gating Tokens | Acc / 100 Prompt Tok | Acc / 100 Total Tok | Turn Latency (ms) | Trạng thái nghiệm thu |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **C1 (Full-Context)** | 400 | 4.25% | 4.26% ± 1.02% [2.50%, 6.50%] | 0.0372 | 493.38 | 3.266,3 | 0,0 | 0,13 | 0,13 | 5.455,3 | **ĐÃ NGHIỆM THU** |
| **C2 (Always Top-5)** | 400 | 43.00% | 42.94% ± 2.56% [38.00%, 48.01%] | 0.1747 | 5.00 | 1.218,3 | 0,0 | 3,53 | 3,53 | 3.868,1 | **ĐÃ NGHIỆM THU** |
| **C3 (Score Cutoff 0.45)** | 400 | 35.50% | 35.47% ± 2.41% [31.00%, 40.25%] | 0.1671 | 3.48 | 892,0 | 0,0 | 3,98 | 3,98 | 3.486,1 | **ĐÃ NGHIỆM THU** |
| **C4 (Single Threshold 0.48)** | 400 | 31.25% | 31.23% ± 2.37% [26.75%, 36.00%] | 0.1478 | 3.26 | 837,9 | 0,0 | 3,73 | 3,73 | 3.432,6 | **ĐÃ NGHIỆM THU** |
| **C5 (Proposed V1 Strict)** | 400 | **29.00%** | **28.99% ± 2.25% [24.75%, 33.25%]** | **0.1515** | **2.27** | **632,8** | **50,8** | **4,58** | **4,24** | **3.449,5** | **ĐÃ NGHIỆM THU** |
| **C6 (Proposed V2 Macro)** | 400 | **29.25%** | **29.23% ± 2.26% [24.75%, 33.51%]** | **0.1492** | **2.27** | **632,8** | **50,8** | **4,62** | **4,28** | **3.507,7** | **ĐÃ NGHIỆM THU** |

*Ghi chú then chốt về kiểm định thống kê và ý nghĩa khoa học Lát cắt 2:*
1. **Tính tương đương thống kê giữa C5 và C4 trên kiểm thử ngoài phân phối (Cross-Dataset OOD):**
   - Paired Exact McNemar ($N=400$): C5 thắng 29, C4 thắng 38, **$p = 0.32843 \\gg 0.05$ (KHÔNG CÓ Ý NGHĨA THỐNG KÊ)**.
   - *Phát hiện khoa học:* Khác với Lát cắt 1 (nơi C5 thua C4 nhẹ $1.74\\%$ với $p = 0.02798$), trên bài toán haystack đa phiên của LongMemEval, C5 đạt độ chính xác tương đương về mặt thống kê với Single Threshold C4 ($p=0.33$).
   - Tuy nhiên, C5 **tiết kiệm áp đảo 24.5% prompt tokens** ($632.8$ vs $837.9$) và **cắt giảm 30.4% số lượng chunks hồi tưởng** ($2.27$ vs $3.26$).
2. **Hiệu suất Accuracy-trên-Token cao nhất toàn hệ thống (Pareto-Optimal Point):**
   - C5/C6 đạt **4.58 - 4.62** điểm % Acc / 100 prompt tokens (và **4.24 - 4.28** khi tính gộp cả 50.8 token phụ phí Gating Tầng 2), cao nhất toàn bộ 6 cấu hình (vượt trội hơn C3: 3.98, C4: 3.73, C2: 3.53 và gấp hơn 30 lần C1: 0.13).
3. **Sự sụp đổ của Full-Context trên Haystack Retrieval:**
   - C1 (nhồi ~493 chunks / 3.266 tokens) chỉ đạt QA Accuracy **4.25%** và Lexical F1 **0.0372**, khẳng định hiện tượng nhiễu ngữ cảnh cực độ và "Lost in the Middle" trong bài toán haystack, chứng minh vai trò sống còn của cơ chế Retrieval Gating.
4. **Tính ổn định của tham số đóng băng:**
   - Lưu lượng Tầng 2 Arbitrator đạt **10.75%** (43/400 câu), duy trì hoàn hảo dưới trần thiết kế $\\le 15\\%$ trên tập dữ liệu hoàn toàn mới mà không cần tinh chỉnh lại bất kỳ tham số nào."""

    if "### LÁT CẮT 2: HOÀN TẤT CHÍNH THỨC" not in content:
        content = content.rstrip() + "\n" + cut2_section
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        print("[*] Successfully appended Cut 2 section to NGU_CANH_DU_AN.md")
    else:
        print("[!] Cut 2 section already exists in NGU_CANH_DU_AN.md")

if __name__ == "__main__":
    update_cut2_ngu_canh()
