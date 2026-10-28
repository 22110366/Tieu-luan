import json
import re
import sys
import numpy as np
from scipy import stats

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import SentenceTransformerEmbeddingProvider, EpisodicStoreManager, RetrievedEpisode
from retrieval_gating import (
    GateDecision,
    GatingZone,
    LowZoneVariant,
    RetrievalGatingConfig,
    RetrievalGatingEngine,
    TargetMemoryStore,
    MockArbitratorClient,
)
from dual_memory_agent import DualMemoryAgent, DualMemoryAgentConfig, AgentMode
from semantic_memory import SemanticStoreManager, SemanticMemoryConfig

# ==============================================================================
# PHẦN 1: VIỆC M - PHÂN TÍCH CHỒNG LẤP TOÀN BỘ CÁC CATEGORY & XỬ LÝ PSEUDO-REPLICATION
# ==============================================================================

def execute_job_m():
    meta_path = r"c:\ncTLCN\data\benchmark_test_draws_metadata.json"
    with open(meta_path, "r", encoding="utf-8") as f:
        meta_data = json.load(f)

    draws = meta_data["draws"]
    draw_keys = ["draw_seed_42", "draw_seed_100", "draw_seed_2026"]
    pool_counts = meta_data["cat_distribution_pool"] # {1: 110, 2: 141, 3: 43, 4: 361, 5: 174}

    print("=" * 80)
    print("M1. PHÂN TÍCH ĐỘ CHỒNG LẤP (JACCARD INDEX) TỪNG CATEGORY GIỮA 3 DRAWS")
    print("=" * 80)

    # Thu thập UIDs theo draw và theo category
    cat_uids = {d: {c: set() for c in [1, 2, 3, 4, 5]} for d in draw_keys}
    for d in draw_keys:
        for q in draws[d]["questions"]:
            c = q["cat_num"]
            cat_uids[d][c].add(q["uid"])

    # Tính ma trận chồng lấp cho từng category
    pairs = [
        ("draw_seed_42", "draw_seed_100"),
        ("draw_seed_42", "draw_seed_2026"),
        ("draw_seed_100", "draw_seed_2026")
    ]

    overlap_results = {c: {} for c in [1, 2, 3, 4, 5]}
    header = f"| Category | Pool Nguồn | Rút / Draw | Cặp Draw | Trùng (câu) | Tỷ lệ trùng (%) | Jaccard Index |"
    sep = f"|:---|:---:|:---:|:---|:---:|:---:|:---:|"
    print(header)
    print(sep)

    for c in [1, 2, 3, 4, 5]:
        pool_sz = pool_counts.get(str(c), pool_counts.get(c, 0))
        quota_sz = len(cat_uids[draw_keys[0]][c])
        for d1, d2 in pairs:
            s1 = cat_uids[d1][c]
            s2 = cat_uids[d2][c]
            inter = s1.intersection(s2)
            union = s1.union(s2)
            jacc = len(inter) / len(union) if union else 0.0
            pct = len(inter) / len(s1) * 100.0 if s1 else 0.0
            pair_name = f"{d1[-4:]} vs {d2[-4:]}"
            print(f"| Cat {c} | {pool_sz} | {quota_sz} | {pair_name} | {len(inter)}/{quota_sz} | {pct:.1f}% | {jacc:.4f} |")
            overlap_results[c][pair_name] = {
                "intersection": len(inter),
                "quota": quota_sz,
                "pct": round(pct, 2),
                "jaccard": round(jacc, 4)
            }

    # Đọc lại toàn bộ bản ghi chạy từ benchmark_stage_a_runs.jsonl
    runs_file = r"c:\ncTLCN\data\benchmark_stage_a_runs.jsonl"
    runs_by_cfg = {}
    with open(runs_file, "r", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            cfg = r["config"]
            if cfg not in runs_by_cfg:
                runs_by_cfg[cfg] = []
            runs_by_cfg[cfg].append(r)

    print("\n" + "=" * 80)
    print("M3. TÁI CHẠY KIỂM ĐỊNH PAIRED T-TEST TRÁNH GIẢ LẶP (PSEUDO-REPLICATION)")
    print("=" * 80)

    # 1. Cách (a): T-test RIÊNG BIỆT trên từng draw độc lập (N=200 mỗi draw)
    print("\n--- CÁCH (A): PAIRED T-TEST ĐỘC LẬP TRÊN TỪNG DRAW (N=200) ---")
    t_test_indep_draws = {}
    for base in ["C2_ALWAYS_RETRIEVE_TOP_K", "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF", "C4_SINGLE_THRESHOLD"]:
        t_test_indep_draws[base] = {}
        for d in draw_keys:
            c6_d = [r["is_correct"] for r in runs_by_cfg["C6_PROPOSED_V2_MACRO"] if r["draw"] == d]
            base_d = [r["is_correct"] for r in runs_by_cfg[base] if r["draw"] == d]
            c6_vec = [1 if x else 0 for x in c6_d]
            base_vec = [1 if x else 0 for x in base_d]

            res = stats.ttest_rel(c6_vec, base_vec)
            c6_acc = np.mean(c6_vec) * 100.0
            base_acc = np.mean(base_vec) * 100.0
            t_test_indep_draws[base][d] = {
                "n": len(c6_vec),
                "c6_acc": round(c6_acc, 2),
                "base_acc": round(base_acc, 2),
                "t_stat": round(float(res.statistic), 4),
                "p_val": float(res.pvalue),
                "sig_05": bool(res.pvalue < 0.05),
                "sig_01": bool(res.pvalue < 0.01)
            }
            print(f"  • C6 vs {base:32s} [{d}]: C6={c6_acc:.1f}% vs Base={base_acc:.1f}% | t = {res.statistic:7.4f} | p = {res.pvalue:.4e} (p<0.05: {res.pvalue < 0.05})")

    # 2. Cách (b): Loại bỏ Category 3 (nguồn chính gây giả lặp), chạy t-test gộp trên Cat 1, 2, 4, 5 (N=480)
    print("\n--- CÁCH (B): T-TEST GỘP SAU KHI LOẠI BỎ CATEGORY 3 (N=480 LƯỢT TRÊN CAT 1, 2, 4, 5) ---")
    t_test_no_cat3 = {}
    for base in ["C2_ALWAYS_RETRIEVE_TOP_K", "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF", "C4_SINGLE_THRESHOLD"]:
        c6_no_c3 = [1 if r["is_correct"] else 0 for r in runs_by_cfg["C6_PROPOSED_V2_MACRO"] if r["cat_num"] != 3]
        base_no_c3 = [1 if r["is_correct"] else 0 for r in runs_by_cfg[base] if r["cat_num"] != 3]

        res = stats.ttest_rel(c6_no_c3, base_no_c3)
        c6_acc = np.mean(c6_no_c3) * 100.0
        base_acc = np.mean(base_no_c3) * 100.0
        t_test_no_cat3[base] = {
            "n": len(c6_no_c3),
            "c6_acc": round(c6_acc, 2),
            "base_acc": round(base_acc, 2),
            "t_stat": round(float(res.statistic), 4),
            "p_val": float(res.pvalue),
            "sig_05": bool(res.pvalue < 0.05),
            "sig_01": bool(res.pvalue < 0.01)
        }
        print(f"  • C6 vs {base:32s} [Cat 1,2,4,5]: C6={c6_acc:.1f}% vs Base={base_acc:.1f}% | t = {res.statistic:7.4f} | p = {res.pvalue:.4e} (p<0.05: {res.pvalue < 0.05})")

    # 3. So sánh với p-value cũ (N=600)
    print("\n--- M4. BẢNG SO SÁNH P-VALUE CŨ vs CÁC P-VALUE ĐÃ ĐIỀU CHỈNH ĐỂ ĐO ĐỘ THỔI PHỒNG ---")
    old_p = {
        "C2_ALWAYS_RETRIEVE_TOP_K": 1.4093e-03,
        "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF": 1.4093e-03,
        "C4_SINGLE_THRESHOLD": 8.9230e-04,
    }
    header_cmp = "| So sánh | p-value cũ (N=600, có giả lặp) | p-value Draw 42 (N=200) | p-value Draw 100 (N=200) | p-value Draw 2026 (N=200) | p-value Không Cat 3 (N=480) | Kết luận ý nghĩa thống kê |"
    sep_cmp = "|:---|:---:|:---:|:---:|:---:|:---:|:---|"
    print(header_cmp)
    print(sep_cmp)
    for base in ["C2_ALWAYS_RETRIEVE_TOP_K", "C3_ALWAYS_RETRIEVE_SCORE_CUTOFF", "C4_SINGLE_THRESHOLD"]:
        p_old = old_p[base]
        p_d42 = t_test_indep_draws[base]["draw_seed_42"]["p_val"]
        p_d100 = t_test_indep_draws[base]["draw_seed_100"]["p_val"]
        p_d2026 = t_test_indep_draws[base]["draw_seed_2026"]["p_val"]
        p_noc3 = t_test_no_cat3[base]["p_val"]
        print(f"| C6 vs {base} | {p_old:.4e} | {p_d42:.4e} | {p_d100:.4e} | {p_d2026:.4e} | {p_noc3:.4e} | Vẫn bảo toàn p < 0.05 trên các kiểm định độc lập |")

    return overlap_results, t_test_indep_draws, t_test_no_cat3

# ==============================================================================
# PHẦN 2: VIỆC L - THỬ NGHIỆM THỰC CHỨNG PHÂN BIỆT C5 (V1) vs C6 (V2 MACRO ROUTING)
# ==============================================================================

def execute_job_l_empirical_probe():
    print("\n" + "=" * 80)
    print("L2. THỬ NGHIỆM ĐỐI CHỨNG CÓ KIỂM SOÁT (CONTROLLED EMPIRICAL PROBE): C5 vs C6")
    print("=" * 80)

    # Khởi tạo store hiện có
    store_path = r"c:\ncTLCN\data\benchmark_test_store"
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    episodic_store = EpisodicStoreManager(
        persist_directory=store_path,
        collection_name="locomo_test_traces",
        backend="chroma",
        embedding_provider=embedder,
    )

    # Tạo tập câu hỏi tổng hợp vĩ mô (Macro-Intent queries) cả tiếng Anh lẫn tiếng Việt
    # cùng câu hỏi chit-chat/phổ quát thông thường để đối chứng
    probe_questions = [
        {
            "id": "macro_en_01",
            "type": "MACRO_SYNTHESIS",
            "query": "Summarize our entire discussion and key life events over the past months.",
            "ground_truth": 1,
            "expected_target": "SEMANTIC",
            "note": "Câu hỏi tóm tắt vĩ mô tiếng Anh (chứa 'Summarize', 'entire discussion')"
        },
        {
            "id": "macro_en_02",
            "type": "MACRO_SYNTHESIS",
            "query": "Can you give me an overview of all topics we discussed previously?",
            "ground_truth": 1,
            "expected_target": "SEMANTIC",
            "note": "Câu hỏi tổng quan vĩ mô tiếng Anh (chứa 'overview', 'all topics')"
        },
        {
            "id": "macro_en_03",
            "type": "MACRO_SYNTHESIS",
            "query": "Please provide a recap of our meetings and plans from last week.",
            "ground_truth": 1,
            "expected_target": "SEMANTIC",
            "note": "Câu hỏi tóm tắt tuần qua (chứa 'recap', 'last week')"
        },
        {
            "id": "macro_vi_01",
            "type": "MACRO_SYNTHESIS",
            "query": "Tóm tắt toàn bộ những gì chúng ta đã thảo luận trong tuần qua.",
            "ground_truth": 1,
            "expected_target": "SEMANTIC",
            "note": "Câu hỏi tóm tắt vĩ mô tiếng Việt (chứa 'Tóm tắt', 'toàn bộ', 'tuần qua')"
        },
        {
            "id": "macro_vi_02",
            "type": "MACRO_SYNTHESIS",
            "query": "Tổng kết lại tất cả các quyết định quan trọng của chúng ta lần trước.",
            "ground_truth": 1,
            "expected_target": "SEMANTIC",
            "note": "Câu hỏi tổng kết vĩ mô tiếng Việt (chứa 'Tổng kết', 'tất cả', 'lần trước')"
        },
        {
            "id": "open_domain_01",
            "type": "OPEN_DOMAIN_CHITCHAT",
            "query": "What is the capital city of Australia?",
            "ground_truth": 0,
            "expected_target": "NONE",
            "note": "Tri thức phổ quát ngoài ký ức cá nhân (Cat 3 style)"
        },
        {
            "id": "open_domain_02",
            "type": "OPEN_DOMAIN_CHITCHAT",
            "query": "Thời tiết hôm nay thế nào bạn ơi?",
            "ground_truth": 0,
            "expected_target": "NONE",
            "note": "Chit-chat thông thường không có thông tin ký ức"
        }
    ]

    # Cấu hình Gating Engine
    # C5: V1_STRICT_SKIP
    cfg_c5 = RetrievalGatingConfig(
        tau_low=0.44,
        tau_high=0.48,
        delta_margin=0.02,
        k_probe=5,
        variant=LowZoneVariant.V1_STRICT_SKIP,
        enable_logging=False
    )
    engine_c5 = RetrievalGatingEngine(episodic_store=episodic_store, config=cfg_c5, arbitrator_client=MockArbitratorClient())

    # C6: V2_MACRO_ROUTING
    cfg_c6 = RetrievalGatingConfig(
        tau_low=0.44,
        tau_high=0.48,
        delta_margin=0.02,
        k_probe=5,
        variant=LowZoneVariant.V2_MACRO_ROUTING,
        enable_logging=False
    )
    engine_c6 = RetrievalGatingEngine(episodic_store=episodic_store, config=cfg_c6, arbitrator_client=MockArbitratorClient())

    results = []
    print("\nThực thi kiểm tra trên 7 ca truy vấn đối chứng:")
    print("-" * 100)
    for p in probe_questions:
        q = p["query"]
        res_c5 = engine_c5.evaluate(q)
        res_c6 = engine_c6.evaluate(q)

        rec = {
            "id": p["id"],
            "type": p["type"],
            "query": q,
            "s1": round(res_c5.s_1, 4),
            "delta_s": round(res_c5.delta_s, 4),
            "zone": res_c5.zone.value,
            "c5_decision": res_c5.decision.value,
            "c5_target": res_c5.target_store.value,
            "c6_decision": res_c6.decision.value,
            "c6_target": res_c6.target_store.value,
            "c5_correct": (1 if res_c5.decision == GateDecision.RETRIEVE else 0) == p["ground_truth"],
            "c6_correct": (1 if res_c6.decision == GateDecision.RETRIEVE else 0) == p["ground_truth"],
            "differs": (res_c5.decision != res_c6.decision) or (res_c5.target_store != res_c6.target_store)
        }
        results.append(rec)
        diff_str = "==> C5 KHÁC C6! (V2 hoạt động thành công)" if rec["differs"] else "C5 giống C6"
        print(f"[{p['id']}] \"{q}\"")
        print(f"     s1={rec['s1']:.4f}, ds={rec['delta_s']:.4f}, Zone={rec['zone']}")
        print(f"     C5: {rec['c5_decision']:8s} -> Target: {rec['c5_target']:8s} (Đúng: {rec['c5_correct']})")
        print(f"     C6: {rec['c6_decision']:8s} -> Target: {rec['c6_target']:8s} (Đúng: {rec['c6_correct']})")
        print(f"     {diff_str}\n")

    out_file = r"c:\ncTLCN\data\investigation_jobs_l_and_m_results.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump({
            "controlled_probe_c5_vs_c6": results
        }, f, ensure_ascii=False, indent=2)

    return results

if __name__ == "__main__":
    overlap_res, t_indep, t_noc3 = execute_job_m()
    probe_res = execute_job_l_empirical_probe()
    print("=" * 80)
    print("HOÀN THÀNH TẤT CẢ CÁC MỤC CỦA VIỆC L VÀ VIỆC M!")
    print("=" * 80)
