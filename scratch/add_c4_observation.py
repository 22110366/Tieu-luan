# -*- coding: utf-8 -*-
import sys

def add_observation():
    filepath = "NHAT_KY_HOAT_DONG.md"
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    target = "    * Đạt **hiệu suất accuracy-trên-token cao nhất (highest accuracy-per-token efficiency)**: Đạt **12.38 - 12.42** điểm % Acc/100 prompt tokens (và **10.88 - 10.92** tính cả phụ phí Gating Tầng 2), cao nhất toàn hệ thống (C3: 10.25, C4: 9.99, C2: 8.47, C1: 0.80)."
    
    addition = """\n    * *Phát hiện thực nghiệm phụ (Ứng viên cho phần Thảo luận TLCN):* C4 (Single Threshold 0.48) bị C3 (Score Cutoff 0.45) dominate hoàn toàn trên cả 2 trục Accuracy (38.33% vs 38.78%) và Token (383.8 vs 378.2) — gợi ý việc dùng ngưỡng tương đối/thích ứng ưu việt hơn ngưỡng tuyệt đối cứng, củng cố logic thiết kế nền tảng của Gating 2 tầng."""

    if target in content:
        content = content.replace(target, target + addition)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        print("[*] Successfully added observation to NHAT_KY_HOAT_DONG.md")
    else:
        print("[!] Target not found in NHAT_KY_HOAT_DONG.md")

if __name__ == "__main__":
    add_observation()
