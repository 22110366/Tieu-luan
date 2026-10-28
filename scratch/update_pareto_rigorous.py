# -*- coding: utf-8 -*-
"""
Chuan hoa cach dung thuat ngu Pareto trong NGU_CANH_DU_AN.md va NHAT_KY_HOAT_DONG.md.
"""

def update_ngu_canh():
    filepath = "NGU_CANH_DU_AN.md"
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    old_target = """   - Tuy nhiên, C5/C6 **thắng vượt trội về hiệu suất sử dụng tài nguyên (Pareto Efficiency)**: Cắt giảm **23.0% prompt tokens** so với C4, cắt giảm **38.0% prompt tokens** so với C2, cắt giảm **32.4% - 47.4% số lượng chunks**, và đạt độ trễ turn-by-turn thấp nhất toàn hệ thống (2.724 ms).
   - Chỉ số **Accuracy per 100 tokens** đạt mức cao nhất toàn hệ thống: **12.38 - 12.42** (trên prompt token) và **10.88 - 10.92** (ngay cả khi tính gộp toàn bộ token phụ phí của Gating Arbitrator), vượt trội hoàn toàn so với C3 (10.25), C4 (9.99), C2 (8.47) và C1 (0.80)."""

    new_replacement = """   - **Vị trí trên Đường biên Pareto (Pareto Frontier):** Trong không gian đa mục tiêu (Accuracy vs Chi phí Token), tập biên Pareto thực tế gồm 3 điểm: C2 (cực đại độ chính xác: 40.35%, 476.4 tokens), C3 (điểm trung hòa: 38.78%, 378.2 tokens), và C6/C5 (cực tiểu chi phí tài nguyên: 36.70%, 295.5 tokens). Cả C1 (bị cả 5 cấu hình dominate) và C4 (bị C3 dominate vì C3 vừa cao hơn accuracy vừa tốn ít token hơn) đều bị loại khỏi biên Pareto.
   - Không có cấu hình baseline nào vừa thắng accuracy vừa thắng token so với C5/C6; do đó C5/C6 là **điểm tối ưu trên đường biên Pareto (Pareto-optimal point)** chuyên biệt hóa cho mục tiêu tiết kiệm tài nguyên.
   - C5/C6 đạt **hiệu suất accuracy-trên-token cao nhất (highest accuracy-per-token efficiency)** toàn hệ thống: **12.38 - 12.42** điểm % Acc/100 prompt tokens (và **10.88 - 10.92** khi tính gộp toàn bộ phụ phí token của Gating Arbitrator), vượt trội hoàn toàn so với C3 (10.25), C4 (9.99), C2 (8.47) và C1 (0.80)."""

    if old_target in content:
        content = content.replace(old_target, new_replacement)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        print("[*] NGU_CANH_DU_AN.md updated successfully with rigorous Pareto framing.")
    else:
        print("[!] Warning: old_target not found in NGU_CANH_DU_AN.md")

def update_nhat_ky():
    filepath = "NHAT_KY_HOAT_DONG.md"
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    old_target = """  - **Chuẩn hóa Định vị Học thuật (Controlled Accuracy-Efficiency Trade-off):**
    * C5/C6 không hướng tới việc đánh bại các baseline retrieval (C2, C3, C4) về độ chính xác tuyệt đối mà thiết lập biên tối ưu Pareto: chấp nhận mức giảm kiểm soát 1.74% accuracy so với C4 để tiết kiệm 23.0% chi phí token và giảm 32.4% dung lượng ngữ cảnh.
    * Chỉ số **Accuracy per 100 prompt tokens đạt 12.38 (C5) và 12.42 (C6)**, và **10.88 - 10.92 tính cả phụ phí Gating Tầng 2**, cao nhất toàn bộ 6 cấu hình (vượt xa C3: 10.25, C4: 9.99, C2: 8.47, C1: 0.80)."""

    new_replacement = """  - **Chuẩn hóa Định vị Học thuật (Pareto Frontier & Highest Efficiency):**
    * *Phân tích Pareto Dominance 2 trục (Accuracy vs Token):* Đường biên Pareto gồm 3 cấu hình: C2 (Accuracy Maximizer: 40.35%, 476.4 tokens), C3 (Balanced: 38.78%, 378.2 tokens), và C6/C5 (Resource Optimizer: 36.70%, 295.5 tokens). C1 bị dominate bởi cả 5 cấu hình; C4 bị C3 dominate hoàn toàn (C3 vừa hơn accuracy vừa tốn ít token hơn).
    * Không có bất kỳ baseline nào dominate được C5/C6. Do đó C5/C6 là một **điểm tối ưu trên đường biên Pareto (Pareto-optimal point)**.
    * Đạt **hiệu suất accuracy-trên-token cao nhất (highest accuracy-per-token efficiency)**: Đạt **12.38 - 12.42** điểm % Acc/100 prompt tokens (và **10.88 - 10.92** tính cả phụ phí Gating Tầng 2), cao nhất toàn hệ thống (C3: 10.25, C4: 9.99, C2: 8.47, C1: 0.80)."""

    if old_target in content:
        content = content.replace(old_target, new_replacement)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        print("[*] NHAT_KY_HOAT_DONG.md updated successfully with rigorous Pareto framing.")
    else:
        print("[!] Warning: old_target not found in NHAT_KY_HOAT_DONG.md")

if __name__ == "__main__":
    update_ngu_canh()
    update_nhat_ky()
