# -*- coding: utf-8 -*-
"""
Script to standardize academic framing and add 'Accuracy per 100 tokens' metric
to NGU_CANH_DU_AN.md and NHAT_KY_HOAT_DONG.md.
"""
import os

def update_ngu_canh():
    filepath = "NGU_CANH_DU_AN.md"
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Define old section 7 table and notes
    old_target = """| Cấu hình | N câu | QA Accuracy (Direct) | Bootstrap QA Acc (Mean ± Std [95% CI]) | Token F1 | Chunks TB ($K_{\\text{avg}}$) | Prompt Tokens | Gating Tokens | Turn Latency (ms) | Trạng thái nghiệm thu |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **C1 (Full-Context)** | 1.782 | 30.53% | 30.51% ± 0.96% [28.75%, 32.47%] | 0.1258 | 0.00 | 3.836,2 | 0,0 | 4.932,3 | **ĐÃ NGHIỆM THU** |
| **C2 (Always Top-5)** | 1.782 | 40.35% | 40.43% ± 1.66% [37.62%, 43.99%] | 0.1652 | 5.00 | 476,4 | 0,0 | 2.892,4 | **ĐÃ NGHIỆM THU** |
| **C3 (Score Cutoff 0.45)** | 1.782 | 38.78% | 38.79% ± 1.40% [36.39%, 41.65%] | 0.1585 | 3.89 | 378,2 | 0,0 | 2.796,0 | **ĐÃ NGHIỆM THU** |
| **C4 (Single Threshold 0.48)** | 1.782 | 38.33% | 38.36% ± 1.27% [36.04%, 40.85%] | 0.1590 | 3.89 | 383,8 | 0,0 | 2.843,2 | **ĐÃ NGHIỆM THU** |
| **C5 (Proposed V1 Strict)** | 1.782 | **36.59%** | **36.64% ± 1.61% [33.77%, 39.92%]** | **0.1552** | **2.63** | **295,5** | **40,7** | **2.724,0** | **ĐÃ NGHIỆM THU** |
| **C6 (Proposed V2 Macro)** | 1.782 | **36.70%** | **36.71% ± 1.58% [34.10%, 40.07%]** | **0.1543** | **2.63** | **295,5** | **40,7** | **2.722,8** | **ĐÃ NGHIỆM THU** |

*Ghi chú then chốt về kiểm định thống kê và đóng góp thực nghiệm:*
1. **Khắc phục triệt để lỗi Over-pruning:** C5-v2 với sàn $K_{\\text{min}}=3$ đã phục hồi vượt bậc từ **30.36% lên 36.59% (+6.23 điểm % QA Acc, +111 câu đúng, F1 tăng +33.6%)**, xác nhận giá trị của điểm gập Elbow Point tìm thấy trên Dev set.
2. **Tiết kiệm tài nguyên vượt trội:** C5/C6 cắt giảm **23.0% prompt tokens** so với C4, cắt giảm **38.0% prompt tokens** so với C2, và cắt giảm **92.3% prompt tokens** so với C1, trong khi độ trễ turn-by-turn giảm xuống mức thấp nhất toàn hệ thống (2.724 ms).
3. **Ý nghĩa thống kê McNemar ($p < 0.05$):**
   - C5 vượt trội hoàn toàn C1 Full-Context (+6.06% Acc, McNemar $p = 0.00000 < 0.05$).
   - C5 so với C4 ($p = 0.02798$): Đánh đổi có kiểm soát - chấp nhận giảm nhẹ 1.74% accuracy tổng thể để đổi lấy mức cắt giảm 23% token và 32% số chunks.
   - C6 so với C5 ($p = 0.8318 > 0.05$): Sự tương đồng khẳng định hạn chế khách quan của benchmark hội thoại ngắn hạn trong việc kích hoạt nhánh Semantic Routing (Dataset Limitation)."""

    new_replacement = """| Cấu hình | N câu | QA Accuracy (Direct) | Bootstrap QA Acc (Mean ± Std [95% CI]) | Token F1 | Chunks TB ($K_{\\text{avg}}$) | Prompt Tokens | Gating Tokens | Acc / 100 Prompt Tok | Acc / 100 Total Tok | Turn Latency (ms) | Trạng thái nghiệm thu |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **C1 (Full-Context)** | 1.782 | 30.53% | 30.51% ± 0.96% [28.75%, 32.47%] | 0.1258 | 0.00 | 3.836,2 | 0,0 | 0,80 | 0,80 | 4.932,3 | **ĐÃ NGHIỆM THU** |
| **C2 (Always Top-5)** | 1.782 | 40.35% | 40.43% ± 1.66% [37.62%, 43.99%] | 0.1652 | 5.00 | 476,4 | 0,0 | 8,47 | 8,47 | 2.892,4 | **ĐÃ NGHIỆM THU** |
| **C3 (Score Cutoff 0.45)** | 1.782 | 38.78% | 38.79% ± 1.40% [36.39%, 41.65%] | 0.1585 | 3.89 | 378,2 | 0,0 | 10,25 | 10,25 | 2.796,0 | **ĐÃ NGHIỆM THU** |
| **C4 (Single Threshold 0.48)** | 1.782 | 38.33% | 38.36% ± 1.27% [36.04%, 40.85%] | 0.1590 | 3.89 | 383,8 | 0,0 | 9,99 | 9,99 | 2.843,2 | **ĐÃ NGHIỆM THU** |
| **C5 (Proposed V1 Strict)** | 1.782 | **36.59%** | **36.64% ± 1.61% [33.77%, 39.92%]** | **0.1552** | **2.63** | **295,5** | **40,7** | **12,38** | **10,88** | **2.724,0** | **ĐÃ NGHIỆM THU** |
| **C6 (Proposed V2 Macro)** | 1.782 | **36.70%** | **36.71% ± 1.58% [34.10%, 40.07%]** | **0.1543** | **2.63** | **295,5** | **40,7** | **12,42** | **10,92** | **2.722,8** | **ĐÃ NGHIỆM THU** |

*Ghi chú then chốt về kiểm định thống kê và đóng góp thực nghiệm (Chuẩn hóa học thuật):*
1. **Bản chất đóng góp — Đánh đổi có kiểm soát (Controlled Accuracy-Efficiency Trade-off):**
   - Phương pháp đề xuất (C5/C6) **KHÔNG** tuyên bố vượt trội hơn mọi baseline về accuracy thuần túy.
   - So với các baseline có retrieval (C2, C3, C4): C5/C6 **thua về accuracy tuyệt đối** với mức chênh lệch có ý nghĩa thống kê ($p < 0.05$): thua C2 $-3.76\\%$ ($p = 0.00000 < 0.001$), thua C3 $-2.19\\%$ ($p = 0.00374 < 0.01$), thua C4 $-1.74\\%$ ($p = 0.02798 < 0.05$).
   - Tuy nhiên, C5/C6 **thắng vượt trội về hiệu suất sử dụng tài nguyên (Pareto Efficiency)**: Cắt giảm **23.0% prompt tokens** so với C4, cắt giảm **38.0% prompt tokens** so với C2, cắt giảm **32.4% - 47.4% số lượng chunks**, và đạt độ trễ turn-by-turn thấp nhất toàn hệ thống (2.724 ms).
   - Chỉ số **Accuracy per 100 tokens** đạt mức cao nhất toàn hệ thống: **12.38 - 12.42** (trên prompt token) và **10.88 - 10.92** (ngay cả khi tính gộp toàn bộ token phụ phí của Gating Arbitrator), vượt trội hoàn toàn so với C3 (10.25), C4 (9.99), C2 (8.47) và C1 (0.80).
2. **Vượt trội tuyệt đối so với C1 Full-Context:**
   - C5/C6 vượt trội C1 hoàn toàn về cả accuracy (+6.06% Acc, McNemar $p = 0.00000 < 0.001$), tiết kiệm áp đảo **92.3% prompt tokens** và giảm **44.8% độ trễ**.
3. **Hiệu quả sửa đổi thuật toán Adaptive-k (Elbow Point $K_{\\text{min}}=3$):**
   - C5-v2 khắc phục triệt để lỗi Over-pruning của v1: Phục hồi từ **30.36% lên 36.59% (+6.23 điểm % QA Acc, +111 câu đúng, F1 tăng +33.6%)**, chứng minh tính tất yếu của việc đặt ngưỡng sàn tri thức tối thiểu cho các câu hỏi đa bước (Cat 1) và quan hệ thời gian (Cat 2).
4. **Hạn chế dữ liệu (Dataset Limitation) giữa C5 và C6 ($p = 0.8318 > 0.05$):**
   - Tần suất kích hoạt nhánh Semantic Routing đạt 0% do bộ dữ liệu benchmark chuẩn hiện hành (LoCoMo) tập trung hoàn toàn vào vi mô (Micro Episodic QA), không chứa câu hỏi tổng quan dài hạn đa phiên (Macro-Intent). Đây là giới hạn khách quan của benchmark, được trình bày minh bạch trong phần Limitations của luận văn."""

    if old_target in content:
        content = content.replace(old_target, new_replacement)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        print("[*] NGU_CANH_DU_AN.md updated successfully.")
    else:
        print("[!] Warning: old_target not found in NGU_CANH_DU_AN.md")

def update_nhat_ky():
    filepath = "NHAT_KY_HOAT_DONG.md"
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    old_target = """  - **Kiểm định Paired Exact McNemar ($N=1.782$):**
    * C5 vs C1: C5 thắng 271, C1 thắng 163. Exact McNemar $p = 0.00000 < 0.05$ (C5 vượt trội C1 mang ý nghĩa thống kê áp đảo).
    * C5 vs C4: C5 thắng 78, C4 thắng 109. Exact McNemar $p = 0.02798 < 0.05$ (Đánh đổi có kiểm soát: giảm nhẹ 1.74% accuracy để đổi lấy mức tiết kiệm 23.0% token và 32% số chunks).
    * C6 vs C5: C6 thắng 12, C5 thắng 10. Exact McNemar $p = 0.83181 > 0.05$ (Khẳng định tính tương đương trên benchmark vi mô)."""

    new_replacement = """  - **Kiểm định Paired Exact McNemar Toàn diện ($N=1.782$):**
    * C5 vs C1: C5 thắng 271, C1 thắng 163. Exact McNemar $p = 0.00000 < 0.001$ (C5 vượt trội C1 mang ý nghĩa thống kê áp đảo, +6.06% Acc).
    * C5 vs C4: C5 thắng 78, C4 thắng 109. Exact McNemar $p = 0.02798 < 0.05$ (C4 cao hơn 1.74% accuracy; C5 thắng về hiệu suất: tiết kiệm 23.0% prompt token và 32.4% số chunks).
    * C5 vs C3: C5 thắng 67, C3 thắng 106. Exact McNemar $p = 0.00374 < 0.01$ (C3 cao hơn 2.19% accuracy; C5 thắng về hiệu suất: tiết kiệm 21.9% prompt token và 32.4% số chunks).
    * C5 vs C2: C5 thắng 56, C2 thắng 123. Exact McNemar $p = 0.00000 < 0.001$ (C2 cao hơn 3.76% accuracy; C5 thắng về hiệu suất: tiết kiệm 38.0% prompt token và 47.4% số chunks).
    * C6 vs C5: C6 thắng 12, C5 thắng 10. Exact McNemar $p = 0.83181 > 0.05$ (Khẳng định tính tương đương vi mô do Dataset Limitation).
  - **Chuẩn hóa Định vị Học thuật (Controlled Accuracy-Efficiency Trade-off):**
    * C5/C6 không hướng tới việc đánh bại các baseline retrieval (C2, C3, C4) về độ chính xác tuyệt đối mà thiết lập biên tối ưu Pareto: chấp nhận mức giảm kiểm soát 1.74% accuracy so với C4 để tiết kiệm 23.0% chi phí token và giảm 32.4% dung lượng ngữ cảnh.
    * Chỉ số **Accuracy per 100 prompt tokens đạt 12.38 (C5) và 12.42 (C6)**, và **10.88 - 10.92 tính cả phụ phí Gating Tầng 2**, cao nhất toàn bộ 6 cấu hình (vượt xa C3: 10.25, C4: 9.99, C2: 8.47, C1: 0.80)."""

    if old_target in content:
        content = content.replace(old_target, new_replacement)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        print("[*] NHAT_KY_HOAT_DONG.md updated successfully.")
    else:
        print("[!] Warning: old_target not found in NHAT_KY_HOAT_DONG.md")

if __name__ == "__main__":
    update_ngu_canh()
    update_nhat_ky()
