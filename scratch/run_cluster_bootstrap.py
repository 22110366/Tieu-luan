"""
Script: run_cluster_bootstrap.py
Mục đích: Hiện thực hóa Dòng 25 BANG_TRUY_VET_CO_SO.md.
         Ước lượng độ biến thiên (mu +/- sigma) và Khoảng tin cậy 95% (CI) 
         cho QA Accuracy và Lexical Token F1 bằng kỹ thuật Cluster Bootstrap (B=1000)
         trên các cụm cuộc hội thoại độc lập (Dror et al. ACL 2018).
"""

import json
import os
import random
import sys
import numpy as np
from typing import Dict, List, Any

sys.stdout.reconfigure(encoding='utf-8')

def run_cluster_bootstrap(
    results_path: str = r"c:\ncTLCN\data\stage_c_run1_results.jsonl",
    num_bootstrap: int = 1000,
    seed: int = 42
):
    print("=" * 80)
    print(f"ƯỚC LƯỢNG THỐNG KÊ BẰNG CLUSTER BOOTSTRAP (B={num_bootstrap}, Seed={seed})")
    print(f"File dữ liệu: {results_path}")
    print("=" * 80)

    if not os.path.exists(results_path):
        print(f"Lỗi: Không tìm thấy file {results_path}")
        return

    with open(results_path, "r", encoding="utf-8") as f:
        records = [json.loads(line) for line in f if line.strip()]

    # Lọc chỉ các bản ghi đã có nhãn YES/NO sạch
    clean_records = [r for r in records if r.get("judge_decision") in ["YES", "NO"]]
    print(f"Tổng số bản ghi sạch đã chấm: {len(clean_records)} / {len(records)}")

    # Nhóm theo cấu hình và theo cụm hội thoại (cluster)
    # cluster_id = sample_id hoặc conv-xx, hoặc longmemeval
    configs_data = {}
    for r in clean_records:
        cfg = r.get("config")
        if cfg not in configs_data:
            configs_data[cfg] = {}

        uid = r.get("uid", "")
        if "_qa_" in uid:
            cid = uid.split("_qa_")[0]
        elif uid.startswith("longmem"):
            cid = "longmemeval"
        else:
            cid = "other"

        if cid not in configs_data[cfg]:
            configs_data[cfg][cid] = []
        configs_data[cfg][cid].append(r)

    rng = random.Random(seed)

    print("\n" + "=" * 95)
    print(f"{'Cấu hình':<20} | {'N đã chấm':<10} | {'QA Accuracy (%)':<25} | {'Lexical Token F1':<25}")
    print(f"{'':<20} | {'':<10} | {'(Mean ± Std [95% CI])':<25} | {'(Mean ± Std [95% CI])':<25}")
    print("=" * 95)

    for cfg, clusters_map in configs_data.items():
        clusters = list(clusters_map.keys())
        total_q = sum(len(v) for v in clusters_map.values())

        if len(clusters) < 2:
            print(f"{cfg[:20]:<20} | {total_q:<10} | Chưa đủ cụm để bootstrap")
            continue

        acc_samples = []
        f1_samples = []

        for _ in range(num_bootstrap):
            # Resample clusters with replacement
            sampled_clusters = rng.choices(clusters, k=len(clusters))
            boot_records = []
            for c in sampled_clusters:
                boot_records.extend(clusters_map[c])

            if not boot_records:
                continue

            boot_acc = sum(1 for r in boot_records if r.get("judge_decision") == "YES") / len(boot_records) * 100.0
            boot_f1 = sum(float(r.get("f1", 0.0)) for r in boot_records) / len(boot_records)

            acc_samples.append(boot_acc)
            f1_samples.append(boot_f1)

        acc_mean = np.mean(acc_samples)
        acc_std = np.std(acc_samples)
        acc_ci_low = np.percentile(acc_samples, 2.5)
        acc_ci_high = np.percentile(acc_samples, 97.5)

        f1_mean = np.mean(f1_samples)
        f1_std = np.std(f1_samples)
        f1_ci_low = np.percentile(f1_samples, 2.5)
        f1_ci_high = np.percentile(f1_samples, 97.5)

        acc_str = f"{acc_mean:.2f} ± {acc_std:.2f} [{acc_ci_low:.1f}, {acc_ci_high:.1f}]"
        f1_str = f"{f1_mean:.4f} ± {f1_std:.4f} [{f1_ci_low:.3f}, {f1_ci_high:.3f}]"

        print(f"{cfg[:20]:<20} | {total_q:<10} | {acc_str:<25} | {f1_str:<25}")

    print("=" * 95)

if __name__ == "__main__":
    run_cluster_bootstrap()
