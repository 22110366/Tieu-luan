r"""
Generate & Verify C:\ncTLCN\demo\DANH_SACH_CAU_HOI_DEMO.txt (UTF-8).
Strictly read-only (eval_mode = True, db_delta == 0) against real ChromaDB stores
(benchmark_stage_c_store & benchmark_semantic_store) and official Single-Pass/C9 logs.
Does NOT modify any core source files, frontend, or backend.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(r"C:\ncTLCN")
DATA = ROOT / "data"
OUT_TXT = ROOT / "demo" / "DANH_SACH_CAU_HOI_DEMO.txt"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from episodic_memory import EpisodicStoreManager, SentenceTransformerEmbeddingProvider
from retrieval_gating import RetrievalGatingConfig, truncate_adaptive_k
from semantic_memory import SemanticMemoryConfig, SemanticStoreManager


def load_jsonl(filename: str) -> List[Dict[str, Any]]:
    with open(DATA / filename, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def fmt_vn(val: float, dec: int = 4) -> str:
    return f"{val:.{dec}f}".replace(".", ",")


def match_macro(query: str, patterns: List[str]) -> List[str]:
    q_low = query.lower()
    return [pat for pat in patterns if re.search(pat, q_low, re.IGNORECASE)]


def probe_query(
    epi: EpisodicStoreManager,
    query: str,
    session_id: str,
    top_k: int = 5,
    min_k: int = 3,
) -> Tuple[float, float, int, int, List[float]]:
    eps = epi.retrieve_episodic(query=query, top_k=top_k, filter_dict={"sample_id": session_id})
    scores = [float(getattr(ep, "similarity", getattr(ep, "similarity_score", 0.0))) for ep in eps]
    s1 = round(scores[0], 4) if scores else 0.0
    s_last = round(scores[-1], 4) if scores else 0.0
    delta_s = round(s1 - s_last, 4) if len(scores) >= 2 else 0.0
    kept = truncate_adaptive_k(eps, min_k=min_k)
    k_final = len(kept)
    if len(scores) >= 2:
        gaps = [scores[i] - scores[i + 1] for i in range(len(scores) - 1)]
        k_star = int(gaps.index(max(gaps)) + 1)
    else:
        k_star = len(scores)
    return s1, delta_s, k_star, k_final, scores


def classify_tier1_zone(s1: float, delta_s: float, cfg: RetrievalGatingConfig) -> str:
    if s1 <= cfg.tau_low:
        return "LOW_CONFIDENCE"
    if s1 >= cfg.tau_high:
        if delta_s < cfg.delta_margin:
            return "MIRAGE_DOWNGRADE"
        return "HIGH_CONFIDENCE"
    return "AMBIGUOUS_FALLBACK"


def main() -> int:
    cfg = RetrievalGatingConfig()
    patterns = list(cfg.macro_intent_patterns)

    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    epi = EpisodicStoreManager(
        persist_directory=str(DATA / "benchmark_stage_c_store"),
        collection_name="locomo_stage_c_traces",
        embedding_provider=embedder,
    )
    sem = SemanticStoreManager(
        config=SemanticMemoryConfig(persist_directory=str(DATA / "benchmark_semantic_store")),
        embedding_provider=embedder,
    )

    epi_before = epi._collection.count()
    sem_before = sem._chroma_collection.count()

    # Load official logs
    sp1 = load_jsonl("stage_c_cut1_c5_c6_single_pass_results.jsonl")
    run2 = load_jsonl("stage_c_run2_results.jsonl")
    c9_log = load_jsonl("stage_c_c9_cut1_results.jsonl")
    probe_json = json.loads((DATA / "phase1b_controlled_probe_results.json").read_text(encoding="utf-8"))
    probe_by_id = {x["probe_id"]: x for x in probe_json["results"]}

    c5_sp = {r["uid"]: r for r in sp1 if r["config"] == "C5_PROPOSED_V1_STRICT"}
    c5_old = {r["uid"]: r for r in run2 if r["config"] == "C5_PROPOSED_V1_STRICT"}
    c4_map = {r["uid"]: r for r in run2 if r["config"] == "C4_SINGLE_THRESHOLD"}
    c9_map = {r["uid"]: r for r in c9_log}

    # Semantic store summary
    sem_by_sess: Dict[str, List[Any]] = {}
    for g in sem._gists.values():
        sem_by_sess.setdefault(g.session_id, []).append(g)

    lines: List[str] = []
    add = lines.append

    add("=" * 92)
    add("DANH SÁCH CÂU HỎI DEMO TRỰC TIẾP (60 CÂU ĐÃ KIỂM CHỨNG 100% TRÊN CHROMADB CHỈ ĐỌC)")
    add("Đề tài TLCN: Xây dựng kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent")
    add("Web Demo: http://127.0.0.1:8000 | Chế độ khóa chỉ đọc: eval_mode = True (db_delta = 0)")
    add("Bộ tham số đóng băng: tau_low = 0,44 | tau_high = 0,48 | delta_margin = 0,02 | k_probe = 5")
    add("=" * 92)
    add("")

    # =========================================================================
    # PHẦN A
    # =========================================================================
    add("PHẦN A — TỪ KHÓA KÍCH HOẠT SEMANTIC STORE (C6) & CHỦ ĐỀ CÓ SẴN TRONG KHO SEMANTIC")
    add("-" * 92)
    add("1. Điều kiện CẦN và ĐỦ để kích hoạt định tuyến SEMANTIC (Biến thể V2 — Cấu hình C6):")
    add("   (a) Chọn cấu hình [C6] trên giao diện web (hoặc qua API).")
    add("   (b) Điểm tương đồng đỉnh Tầng 1 rơi vào Vùng Thấp: s1 <= 0,44.")
    add("   (c) Câu hỏi chứa ít nhất 1 cụm từ khớp với 16 biểu thức chính quy (regex) dưới đây.")
    add("   * Lưu ý: Nếu dùng cấu hình [C5] (V1 Strict SKIP), mọi câu s1 <= 0,44 đều bị SKIP bất kể từ khóa.")
    add("")
    add("2. Nguyên văn toàn bộ 16 regex trong retrieval_gating.py (macro_intent_patterns):")
    for idx, pat in enumerate(patterns, 1):
        add(f"   {idx:2d}. {pat}")
    add("")
    add("3. Bảng từ/cụm từ dễ nhớ để gõ khi Hội đồng yêu cầu thử C6:")
    add("   - Tiếng Việt (13 cụm — khớp chính xác nguyên từ, không phân biệt hoa/thường):")
    add("       * Nhóm tổng hợp:  tổng kết | tóm tắt | tổng quan | tất cả | toàn bộ | những gì")
    add("       * Nhóm thời gian: tuần qua | tháng qua | hôm qua | lần trước")
    add("       * Nhóm hồi tưởng: nhớ lại | nhắc lại | đã thảo luận")
    add("   - Tiếng Anh (3 từ — khớp nguyên từ, không phân biệt hoa/thường):")
    add("       * summarize | overview | recap")
    add("")
    add("4. Nội dung thực tế đang có trong kho Semantic (data/benchmark_semantic_store — 43 gists):")
    sess_summary = ", ".join(f"{sid} ({len(lst)} gists)" for sid, lst in sorted(sem_by_sess.items()))
    add(f"   - Các phiên có Semantic Gist: {sess_summary}.")
    add("   - Tóm tắt 8 Semantic Gists hiện có trong phiên [conv-47] (hội thoại giữa John và James):")
    add("       * Gist 1 (lượt 9–35): Cảm xúc của John ngày 10/4/2022, kỹ năng của Max, chú cún mới nhận nuôi,")
    add("         dự án hóa học của James, vị trí của James ngày 12/7/2022, địa điểm trạm cứu hộ.")
    add("       * Gist 2 (lượt 36–42): Các quốc gia James đã đi du lịch (Italy, Mexico, Turkey, Canada, Greenland),")
    add("         số điện thoại James nhận được.")
    add("       * Gist 3 (lượt 42–50): Thiết bị chơi game John mua/nhận được, thể loại nhạc John yêu thích.")
    add("       * Gist 4 (lượt 52–78): Mục tiêu gây quỹ từ thiện (giải đấu game), việc James sống ở Connecticut.")
    add("       * Gist 5 (lượt 95–121): Các loại game James thử phát triển, ấn tượng của John về Nhật Bản,")
    add("         vấn đề sức khỏe của John, thời gian hẹn hò giữa James và Samantha.")
    add("       * Gist 6 (lượt 125–141): Thú cưng John nhận nuôi tháng 4/2022, cuộc thi lập trình trực tuyến của")
    add("         John và bạn bè.")
    add("       * Gist 7 (lượt 144–185): Bài tập gây khó khăn cho James, việc John và James học chung.")
    add("       * Gist 8 (lượt 188–198): Trò chơi board game, việc James bị mất tiến độ làm việc.")
    add("   - Lưu ý quan trọng khi demo C6:")
    add("       * Semantic Store hiện nạp Top-2 gists liên quan nhất theo cosine + decay_weight.")
    add("       * Do đó, câu hỏi tổng quan xoay quanh chủ đề thảo luận của John & James (chơi game, lập trình,")
    add("         thú cưng, du lịch, học tập, sự kiện tuần qua) sẽ trả về câu trả lời có căn cứ từ 2 gists.")
    add("       * Ngược lại, câu hỏi đòi liệt kê chi tiết theo từng tháng cụ thể (như P04: tháng 1 đến tháng 6)")
    add("         vẫn định tuyến ĐÚNG sang SEMANTIC nhưng 2 gists không đủ phủ hết chi tiết nên mô hình từ chối.")
    add("")

    total_verified = 0

    def emit_item(
        idx: int,
        query: str,
        vi_meaning: str,
        session_id: str,
        config_label: str,
        s1: float,
        delta_s: float,
        zone: str,
        decision: str,
        k_final_str: str,
        expected_note: str,
        extra_line: str = "",
    ) -> None:
        nonlocal total_verified
        total_verified += 1
        add(f"[{idx:02d}] {query}")
        add(f"     Nghĩa tiếng Việt: {vi_meaning}")
        add(f"     Thiết lập Web: Phiên [{session_id}] | Cấu hình [{config_label}]")
        add(
            f"     Kết quả kiểm chứng thật: s1 = {fmt_vn(s1, 4)}, Δs = {fmt_vn(delta_s, 4)}, "
            f"Vùng = {zone}, Quyết định = {decision}, k_final = {k_final_str}"
        )
        if extra_line:
            add(f"     {extra_line}")
        add(f"     Đáp án chuẩn / Kỳ vọng: {expected_note}")
        add("")

    # =========================================================================
    # KỊCH BẢN 1 — TẦNG 1 HIGH_CONFIDENCE -> RETRIEVE EPISODIC (C5, conv-47)
    # =========================================================================
    add("=" * 92)
    add("PHẦN B — BỘ 60 CÂU HỎI DEMO CHO 6 KỊCH BẢN (10 CÂU / KỊCH BẢN)")
    add("=" * 92)
    add("")
    add("--- KỊCH BẢN 1: TẦNG 1 HIGH_CONFIDENCE -> RETRIEVE EPISODIC (Cấu hình C5, Phiên conv-47) ---")
    add("(Điều kiện: s1 >= 0,48 và Δs >= 0,02 -> Chốt ngay Tầng 1, 0 gating token; gồm 4 ca k_final = 4)")
    add("")

    sc1_specs = [
        ("P07", None, "James đã từng làm việc với những ngôn ngữ lập trình nào?"),
        ("conv-47_qa_0086_cat4", "conv-47_qa_0086_cat4", "Loại pizza yêu thích của James là gì? [NỔI BẬT: Single-Pass giữ k_final = 4]"),
        ("conv-47_qa_0087_cat4", "conv-47_qa_0087_cat4", "Loại pizza yêu thích của John là gì? [NỔI BẬT: Single-Pass giữ k_final = 4]"),
        ("conv-47_qa_0093_cat4", "conv-47_qa_0093_cat4", "John đã nhận được gì khi đạt hạng nhì trong giải đấu? [NỔI BẬT: Single-Pass giữ k_final = 4]"),
        ("conv-47_qa_0178_cat5", "conv-47_qa_0178_cat5", "James làm gì để cập nhật và học hỏi liên tục về thiết kế game? [NỔI BẬT: k_final = 4, Cat 5 từ chối đúng]"),
        ("conv-47_qa_0008_cat1", "conv-47_qa_0008_cat1", "James nuôi bao nhiêu thú cưng?"),
        ("conv-47_qa_0014_cat2", "conv-47_qa_0014_cat2", "James đã tự mua một cuốn sách phiêu lưu mới vào khi nào?"),
        ("conv-47_qa_0016_cat3", "conv-47_qa_0016_cat3", "Trò chơi với các lá bài nhiều màu sắc mà John nói chuyện với James là trò gì?"),
        ("conv-47_qa_0022_cat1", "conv-47_qa_0022_cat1", "Những cá nhân hoặc tổ chức nào đã được hưởng lợi từ các giải đấu từ thiện của John?"),
        ("conv-47_qa_0045_cat1", "conv-47_qa_0045_cat1", "Quán bar McGee phục vụ những loại bia nào?"),
    ]
    for i, (tag, uid, vi_mean) in enumerate(sc1_specs, 1):
        if tag == "P07":
            q = probe_by_id["P07"]["query"]
            gt = "James chưa làm việc với ngôn ngữ lập trình nào khác ngoài ngữ cảnh đề cập (Preset B2 trên Web)."
        else:
            q = c5_sp[uid]["query"]
            gt = f"{c5_old[uid]['ground_truth']} | C5 Single-Pass: ĐÚNG (\"{c5_sp[uid]['prediction'][:110]}\")"
        s1, ds, k_star, k_fin, _ = probe_query(epi, q, "conv-47", top_k=5, min_k=3)
        zone = classify_tier1_zone(s1, ds, cfg)
        assert zone == "HIGH_CONFIDENCE", f"SC1 fail on {tag}: s1={s1}, ds={ds}, zone={zone}"
        emit_item(
            i, q, vi_mean, "conv-47", "C5", s1, ds, zone, "RETRIEVE EPISODIC (Tầng 1, 0 gating tok)",
            f"{k_fin} (k* = {k_star})", gt,
        )

    # =========================================================================
    # KỊCH BẢN 2 — TẦNG 1 LOW_CONFIDENCE -> SKIP (C5, conv-47)
    # =========================================================================
    add("--- KỊCH BẢN 2: TẦNG 1 LOW_CONFIDENCE -> SKIP (Cấu hình C5, Phiên conv-47) ---")
    add("(Điều kiện: s1 <= 0,44 và 0 khớp regex C6 -> Cả C5 lẫn C6 đều SKIP sạch, 0 chunk, 0 gating token)")
    add("")

    sc2_specs = [
        (probe_by_id["P05"]["query"], "Thuật toán Quicksort phân hoạch một mảng như thế nào trong khoa học máy tính? (Preset B3)"),
        (probe_by_id["P06"]["query"], "Thủ đô của nước Pháp là gì? (Preset P06)"),
        ("What is the time complexity of binary search on a sorted array?", "Độ phức tạp thời gian của tìm kiếm nhị phân trên mảng đã sắp xếp là bao nhiêu?"),
        ("Explain the difference between HTTP GET and POST methods.", "Giải thích sự khác nhau giữa phương thức HTTP GET và POST."),
        ("What is the Pythagorean theorem in Euclidean geometry?", "Định lý Pythagoras trong hình học Euclid là gì?"),
        ("Who invented the World Wide Web in 1989?", "Ai là người phát minh ra World Wide Web vào năm 1989?"),
        ("Chào buổi sáng, chúc bạn một ngày làm việc hiệu quả!", "Câu chào hỏi xã giao bằng tiếng Việt (không liên quan ký ức hội thoại tiếng Anh)."),
        ("Định luật vạn vật hấp dẫn của Newton phát biểu như thế nào?", "Hỏi kiến thức vật lý phổ thông bằng tiếng Việt (không liên quan ký ức hội thoại)."),
        ("Sự khác biệt giữa bộ nhớ RAM và ổ cứng SSD là gì?", "Hỏi kiến thức phần cứng máy tính bằng tiếng Việt."),
        ("Công thức tính đạo hàm của hàm số sin(x) là gì?", "Hỏi kiến thức toán giải tích cơ bản bằng tiếng Việt."),
    ]
    for i, (q, vi_mean) in enumerate(sc2_specs, 1):
        s1, ds, _, _, _ = probe_query(epi, q, "conv-47", top_k=5, min_k=3)
        zone = classify_tier1_zone(s1, ds, cfg)
        matched = match_macro(q, patterns)
        assert zone == "LOW_CONFIDENCE" and len(matched) == 0, f"SC2 fail: {q} s1={s1} matched={matched}"
        emit_item(
            i, q, vi_mean, "conv-47", "C5 (hoặc C6 đều SKIP)", s1, ds, zone,
            "SKIP (Tầng 1, 0 gating tok)", "0",
            "Trả lời trực tiếp bằng tri thức nền của gemma2:9b, không nạp ngữ cảnh Episodic (tiết kiệm tối đa prompt tokens).",
            "Kiểm tra regex C6: 0 khớp (an toàn không kích hoạt thừa trên C6).",
        )

    # =========================================================================
    # KỊCH BẢN 3 — TẦNG 2 AMBIGUOUS_FALLBACK (0,44 < s1 < 0,48, C5)
    # =========================================================================
    add("--- KỊCH BẢN 3: TẦNG 2 AMBIGUOUS_FALLBACK (0,44 < s1 < 0,48, Cấu hình C5) ---")
    add("(Tầng 1 chuyển lên Trọng tài TA-ARE; #01–#08 là ca C5 ĐÚNG vs C4 SAI, #09–#10 là ca Cat 5 TN chặn [NO] đúng)")
    add("")

    sc3_specs = [
        ("conv-47_qa_0104_cat4", "James dự định đến thăm nơi nào sau Toronto? (Preset B4 chính)", "YES"),
        ("conv-47_qa_0055_cat2", "John và nhóm bạn lập trình đã tổ chức cuộc thi lập trình trực tuyến khi nào?", "YES"),
        ("conv-47_qa_0125_cat4", "James đã tự làm món gì lần đầu tiên trong lớp học nấu ăn?", "YES"),
        ("conv-47_qa_0131_cat4", "Hồi nhỏ John thường chơi nhạc cụ gì để giải tỏa căng thẳng?", "YES"),
        ("conv-47_qa_0132_cat4", "John đã đạt được cột mốc sự nghiệp nào vào tháng 9 năm 2022?", "YES"),
        ("conv-42_qa_0129_cat4", "Nate đã chia sẻ bức ảnh về mô hình siêu anh hùng nào?", "YES"),
        ("conv-42_qa_0196_cat4", "Nate đã mang con vật gì ra bãi biển ở Tampa?", "YES"),
        ("conv-41_qa_0014_cat3", "John có được xem là một người yêu nước không?", "YES"),
        ("conv-41_qa_0181_cat5", "John rút ra được điều gì sau chuyến thăm trại trẻ mồ côi? [Minh họa nhánh TN phán NO]", "NO"),
        ("conv-43_qa_0189_cat5", "Tim đã biết đến môn bóng rổ bằng cách nào? [Minh họa nhánh TN phán NO]", "NO"),
    ]
    for i, (uid, vi_mean, ta_label) in enumerate(sc3_specs, 1):
        sid = uid.split("_qa_")[0]
        r5 = c5_sp[uid]
        r5o = c5_old[uid]
        r4 = c4_map[uid]
        q = r5["query"]
        s1, ds, k_star, k_fin, _ = probe_query(epi, q, sid, top_k=5, min_k=3)
        zone = classify_tier1_zone(s1, ds, cfg)
        assert zone == "AMBIGUOUS_FALLBACK", f"SC3 fail on {uid}: s1={s1}, ds={ds}, zone={zone}"
        dec_real = r5["gating_decision"]
        k_used = int(r5["episodes_retrieved"])
        if ta_label == "YES":
            exp = (
                f"Đáp án chuẩn: {r5o['ground_truth']} | "
                f"C5 (TA-ARE=[YES]): ĐÚNG (\"{r5['prediction'][:85]}\") vs "
                f"C4 ({r4['gating_decision']}): SAI (\"{r4['prediction'][:75]}\")"
            )
            dec_str = f"TA-ARE [YES] -> {dec_real} EPISODIC"
        else:
            exp = (
                f"Đáp án chuẩn: Không đề cập (Cat 5 Adversarial) | "
                f"TA-ARE phán [NO] -> SKIP đúng (True Negative), C5 trả lời ĐÚNG: \"{r5['prediction'][:90]}\""
            )
            dec_str = "TA-ARE [NO] -> SKIP (True Negative)"
        emit_item(i, q, vi_mean, sid, "C5", s1, ds, zone, dec_str, f"{k_used} (k* = {k_star})", exp)

    # =========================================================================
    # KỊCH BẢN 4 — TẦNG 2 MIRAGE_DOWNGRADE (s1 >= 0,48 nhưng Δs < 0,02, C5)
    # =========================================================================
    add("--- KỊCH BẢN 4: TẦNG 2 MIRAGE_DOWNGRADE (s1 >= 0,48 nhưng Δs < 0,02, Cấu hình C5) ---")
    add("(Phổ điểm phẳng — Ảo ảnh độ lớn -> Hạ cấp bắt buộc xuống Tầng 2 TA-ARE để thẩm định)")
    add("")

    sc4_specs = [
        ("conv-42_qa_0146_cat4", "Điều gì tạo động lực cho Joanna tiếp tục viết lách ngay cả trong những ngày khó khăn? (Preset B4 phụ #5)"),
        ("conv-41_qa_0100_cat4", "John cảm thấy cảm xúc gì trong bữa tiệc nhỏ cùng các cựu chiến binh?"),
        ("conv-42_qa_0200_cat5", "Bộ ba phim (trilogy) yêu thích của Joanna là gì? (Cat 5 không đề cập)"),
        ("conv-47_qa_0002_cat1", "John và James đã lên kế hoạch gặp nhau tại những địa điểm hoặc sự kiện nào?"),
        ("conv-47_qa_0064_cat2", "John đã luyện tập cờ vua trong bao lâu trước khi vô địch giải đấu cờ vua?"),
        ("conv-42_qa_0103_cat4", "Joanna đã xem và giới thiệu bộ phim gì cho Nate vào ngày 7/2/2022?"),
        ("conv-42_qa_0109_cat4", "Buổi thử giọng / tuyển chọn (audition) của Joanna là dành cho công việc gì?"),
        ("conv-42_qa_0122_cat4", "Nate đã làm gì cho Joanna vào ngày 25/5/2022?"),
        ("conv-42_qa_0124_cat4", "Nate đang tổ chức sự kiện gì vào tháng 6 năm 2022?"),
        ("conv-41_qa_0009_cat1", "Ai đã cho gia đình Maria tiền khi cô còn nhỏ và gia đình gặp khó khăn?"),
    ]
    for i, (uid, vi_mean) in enumerate(sc4_specs, 1):
        sid = uid.split("_qa_")[0]
        r5 = c5_sp[uid]
        r5o = c5_old[uid]
        r4 = c4_map[uid]
        q = r5["query"]
        s1, ds, k_star, k_fin, _ = probe_query(epi, q, sid, top_k=5, min_k=3)
        zone = classify_tier1_zone(s1, ds, cfg)
        assert zone == "MIRAGE_DOWNGRADE", f"SC4 fail on {uid}: s1={s1}, ds={ds}, zone={zone}"
        c5_ok = "ĐÚNG" if r5["judge_decision"] == "YES" else "SAI"
        c4_ok = "ĐÚNG" if r4["judge_decision"] == "YES" else "SAI"
        exp = (
            f"Đáp án chuẩn: {r5o['ground_truth']} | "
            f"C5 (TA-ARE->{r5['gating_decision']}): {c5_ok} vs C4 (Tầng 1 luôn RETRIEVE): {c4_ok}"
        )
        emit_item(
            i, q, vi_mean, sid, "C5", s1, ds, zone,
            f"Hạ cấp Tầng 2 -> TA-ARE [YES] -> {r5['gating_decision']}",
            f"{r5['episodes_retrieved']} (k* = {k_star})", exp,
        )

    # =========================================================================
    # KỊCH BẢN 5 — BIẾN THỂ C6 ĐỊNH TUYẾN SEMANTIC (s1 <= 0,44, C6, conv-47)
    # =========================================================================
    add("--- KỊCH BẢN 5: BIẾN THỂ C6 ĐỊNH TUYẾN SEMANTIC (s1 <= 0,44 + khớp regex, Cấu hình C6, conv-47) ---")
    add("(5 câu tiếng Việt + 5 câu tiếng Anh đã kiểm chứng s1 <= 0,44 và khớp regex -> nạp 2 Semantic Gists)")
    add("")

    sc5_specs = [
        (probe_by_id["P01"]["query"], "Hãy tóm tắt những gì chúng ta đã thảo luận trong tuần qua (Preset B7 — P01).",
         "Định tuyến ĐÚNG sang SEMANTIC (2 gists, ~340 tok so với C5 SKIP 95 tok); tóm tắt được các chủ đề chính của John & James."),
        (probe_by_id["P02"]["query"], "Cho tôi xem tổng quan các chủ đề chính đã trao đổi lần trước (Preset P02).",
         "Định tuyến ĐÚNG sang SEMANTIC (2 gists); cung cấp bức tranh tổng quan các chủ đề đã trao đổi."),
        (probe_by_id["P04"]["query"], "Nhắc lại toàn bộ kế hoạch học tập và du lịch từ tháng 1 đến tháng 6 (Preset P04).",
         "Định tuyến ĐÚNG sang SEMANTIC (routing pass), nhưng LƯU Ý: 2 gists chưa phủ hết chi tiết theo từng tháng nên bộ sinh từ chối trả lời (không bịa)."),
        ("Hãy tổng kết lại những chủ đề chính về trò chơi điện tử và lập trình mà chúng ta đã thảo luận.",
         "Câu tiếng Việt mới bám sát chủ đề game & lập trình của John/James trong conv-47.",
         "Định tuyến ĐÚNG sang SEMANTIC (2 gists); có thông tin về giải đấu game, thiết bị game, phát triển game và lập trình."),
        ("Nhớ lại những gì đã trao đổi về thú cưng và các chuyến du lịch trong tháng qua.",
         "Câu tiếng Việt mới bám sát chủ đề thú cưng (chú cún mới nhận nuôi) & du lịch của conv-47.",
         "Định tuyến ĐÚNG sang SEMANTIC (2 gists); liên quan Gist 1, Gist 2, Gist 6 về thú cưng và các nước James đã đi."),
        (probe_by_id["P03"]["query"], "Tóm tắt lại tất cả các chủ đề chính từ các cuộc trò chuyện trước đây (Preset P03).",
         "Định tuyến ĐÚNG sang SEMANTIC (2 gists); tổng hợp các chủ đề đã thảo luận trong conv-47."),
        ("Please provide a high-level overview of our prior dialogue.",
         "Vui lòng cung cấp cái nhìn tổng quan cấp cao về các cuộc đối thoại trước đây của chúng ta.",
         "Định tuyến ĐÚNG sang SEMANTIC (2 gists); tổng hợp các chủ đề nổi bật từ kho Semantic conv-47."),
        ("Can you give me a quick recap of our earlier exchanges?",
         "Bạn có thể điểm lại nhanh các nội dung trao đổi trước đây không?",
         "Định tuyến ĐÚNG sang SEMANTIC (2 gists); trả về tóm tắt cấp cao từ 2 Semantic Gists gần nhất."),
        ("Could you summarize the core themes from our prior dialogue?",
         "Bạn có thể tóm tắt các chủ đề cốt lõi từ các cuộc đối thoại trước đây không?",
         "Định tuyến ĐÚNG sang SEMANTIC (2 gists); tổng hợp các chủ đề chính đã lưu trong conv-47."),
        ("Give me a concise overview and recap of the big picture.",
         "Cho tôi một bản tổng quan và điểm lại ngắn gọn bức tranh tổng thể.",
         "Định tuyến ĐÚNG sang SEMANTIC (2 gists); khớp đồng thời cả 2 từ khóa overview và recap."),
    ]
    for i, (q, vi_mean, exp_note) in enumerate(sc5_specs, 1):
        s1, ds, _, _, _ = probe_query(epi, q, "conv-47", top_k=5, min_k=3)
        zone = classify_tier1_zone(s1, ds, cfg)
        matched = match_macro(q, patterns)
        gists = sem.retrieve_semantic(query=q, top_k=2, session_id="conv-47", update_hebbian=False)
        assert zone == "LOW_CONFIDENCE", f"SC5 s1 fail: {q} -> s1={s1}"
        assert len(matched) >= 1, f"SC5 regex fail: {q}"
        assert len(gists) == 2, f"SC5 gists fail: {len(gists)}"
        g_scores = ", ".join(f"G{k+1}={fmt_vn(float(sc), 4)}" for k, (_, sc) in enumerate(gists))
        emit_item(
            i, q, vi_mean, "conv-47", "C6", s1, ds, zone,
            "RETRIEVE SEMANTIC (C6 Macro-Intent; C5 sẽ SKIP)",
            f"2 Semantic Gists ({g_scores})",
            exp_note,
            f"Regex vừa khớp: {', '.join(matched)}",
        )

    # =========================================================================
    # KỊCH BẢN 6 — ĐỐI CHIẾU C9 (K_min=6, N=20) VS C5 (K_min=3, N=5)
    # =========================================================================
    add("--- KỊCH BẢN 6: ĐỐI CHIẾU C9 (K_min=6, N=20) THẮNG C5 SINGLE-PASS (K_min=3, N=5) ---")
    add("(10 câu hỏi thật trên phiên conv-47: C5 Single-Pass trả lời SAI do cắt k=3, C9 mở pool N=20 & k>=6 trả lời ĐÚNG)")
    add("")

    sc6_specs = [
        ("conv-47_qa_0106_cat4", "Trò chơi trực tuyến nào John mới bắt đầu chơi gần đây để rèn luyện chiến thuật? [NỔI BẬT: k5=3 vs k9=10]"),
        ("conv-47_qa_0013_cat2", "James đã đi du lịch nước Ý vào thời gian nào?"),
        ("conv-47_qa_0026_cat1", "James đã từng đi du lịch qua những quốc gia nào?"),
        ("conv-47_qa_0035_cat3", "James đã ghé thăm thêm quốc gia nào khác trong chuyến đi Canada?"),
        ("conv-47_qa_0040_cat1", "Những chú thú cưng của James biết làm những trò gì?"),
        ("conv-47_qa_0058_cat2", "James đã chơi thử tựa game Cyberpunk 2077 vào ngày nào?"),
        ("conv-47_qa_0074_cat4", "John đã thi đấu tựa game nào trong giải đấu căng thẳng tại hội chợ game tháng 3/2022?"),
        ("conv-47_qa_0077_cat4", "James đã nhận được lời khuyên gì từ các tuyển thủ nổi tiếng mà anh gặp tại giải đấu?"),
        ("conv-47_qa_0112_cat4", "Khía cạnh nào của tựa game 'The Witcher 3' khiến John cảm thấy cuốn hút?"),
        ("conv-47_qa_0138_cat4", "Điều gì đã truyền cảm hứng cho James tạo ra trò chơi của riêng mình?"),
    ]
    for i, (uid, vi_mean) in enumerate(sc6_specs, 1):
        sid = uid.split("_qa_")[0]
        r5 = c5_sp[uid]
        r5o = c5_old[uid]
        r9 = c9_map[uid]
        q = r5["query"]
        s1, ds, _, k5_live, _ = probe_query(epi, q, sid, top_k=5, min_k=3)
        _, _, k9_star, k9_live, _ = probe_query(epi, q, sid, top_k=20, min_k=6)
        assert r9["judge_decision"] == "YES" and r5["judge_decision"] != "YES", f"SC6 mismatch on {uid}"
        assert k9_live >= 6, f"SC6 k9 < 6 on {uid}: {k9_live}"
        zone = classify_tier1_zone(s1, ds, cfg)
        exp = (
            f"Đáp án chuẩn: {r5o['ground_truth']} | "
            f"C5 (k={r5['episodes_retrieved']}): SAI (\"{r5['prediction'][:85]}\") | "
            f"C9 (k={r9['episodes_retrieved']}): ĐÚNG (\"{r9['prediction'][:85]}\")"
        )
        emit_item(
            i, q, vi_mean, sid, "Chạy C5 rồi đổi sang C9 (LIVE)", s1, ds, zone,
            "RETRIEVE EPISODIC (C5 giữ k=3 vs C9 giữ k>=6)",
            f"C5: {k5_live} đoạn | C9: {k9_live} đoạn (k*_pool20 = {k9_star})",
            exp,
        )

    epi_after = epi._collection.count()
    sem_after = sem._chroma_collection.count()
    db_delta = (epi_after - epi_before) + (sem_after - sem_before)
    assert db_delta == 0, f"DB modified! delta={db_delta}"
    assert total_verified == 60, f"Expected 60 questions, got {total_verified}"

    add("=" * 92)
    add(f"XÁC NHẬN KIỂM CHỨNG: Đủ {total_verified}/60 câu hỏi (6 kịch bản x 10 câu) | eval_mode = True | db_delta = {db_delta}")
    add(f"Kho ChromaDB: Episodic = {epi_after} traces | Semantic = {sem_after} gists (nguyên trạng 100%)")
    add("=" * 92)

    OUT_TXT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"SUCCESS: Wrote {OUT_TXT} ({len(lines)} lines, {total_verified}/60 questions verified, db_delta={db_delta})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
