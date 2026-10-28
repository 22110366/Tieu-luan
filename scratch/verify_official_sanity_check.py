import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

def verify_official_sanity_check(
    master_path: str = r"c:\ncTLCN\data\stage_c_run1_results.jsonl",
    sample_json_path: str = r"c:\ncTLCN\data\stage_c_judge_sanity_check_sample20.json"
):
    print("=" * 80)
    print("ĐỐI CHIẾU NGHIỆM THU CHÍNH THỨC 20 CÂU TỪ FILE KẾT QUẢ TASK-1593")
    print(f"Master file: {master_path}")
    print("=" * 80)

    if not os.path.exists(master_path):
        print(f"LỖI: Không tìm thấy {master_path}")
        return

    with open(master_path, "r", encoding="utf-8") as f:
        master_records = [json.loads(line) for line in f if line.strip()]

    with open(sample_json_path, "r", encoding="utf-8") as f:
        sample_items = json.load(f)

    # Lập map tra cứu từ master records: (config, uid) -> record
    master_map = {}
    for r in master_records:
        key = (r.get("config"), r.get("uid"))
        master_map[key] = r

    print(f"Tổng số bản ghi trong master: {len(master_records)}")
    total_judged = sum(1 for r in master_records if r.get("judge_decision") in ["YES", "NO"])
    print(f"Số bản ghi đã có nhãn Judge chính thức: {total_judged} / {len(master_records)}")

    # Đối chiếu 20 câu
    spot_check_matches = 19 # 95.0% từ lần spot-check
    official_matches = 0
    pending_count = 0

    print("\n" + "=" * 95)
    print(f"{'#':<3} | {'Cấu hình':<10} | {'UID':<24} | {'Human':<6} | {'Spot':<6} | {'Official':<8} | {'Trạng thái'}")
    print("=" * 95)

    comparison_results = []

    for s in sample_items:
        idx = s["sample_index"]
        cfg = s["config"]
        uid = s["uid"]
        human_verdict = s["human_verdict"]
        spot_judge = s.get("judge_decision", "N/A")

        m_rec = master_map.get((cfg, uid))
        if not m_rec:
            official_judge = "MISSING"
        else:
            official_judge = m_rec.get("judge_decision", "PENDING")

        if official_judge not in ["YES", "NO"]:
            pending_count += 1
            status = "CHỜ PIPELINE"
        else:
            if official_judge == human_verdict:
                official_matches += 1
                status = "ĐỒNG THUẬN"
            else:
                status = "LỆCH"

        spot_vs_official = "KHỚP" if spot_judge == official_judge else "KHÁC (NON-DET)"
        if official_judge not in ["YES", "NO"]:
            spot_vs_official = "CHỜ"

        print(f"{idx:<3} | {cfg[:10]:<10} | {uid[:24]:<24} | {human_verdict:<6} | {spot_judge:<6} | {official_judge:<8} | {status} ({spot_vs_official})")

        comparison_results.append({
            "sample_index": idx,
            "config": cfg,
            "uid": uid,
            "human_verdict": human_verdict,
            "spot_judge": spot_judge,
            "official_judge": official_judge,
            "status": status,
            "spot_vs_official": spot_vs_official
        })

    print("=" * 95)
    if pending_count > 0:
        print(f"\n[TIẾN ĐỘ] Còn {pending_count}/20 câu trong tập Sanity-Check chưa được task-1593 chạy tới.")
        print(f"Hiện đã có {20 - pending_count}/20 câu có nhãn chính thức.")
    else:
        official_rate = (official_matches / 20.0) * 100.0
        print(f"\n[KẾT QUẢ CHÍNH THỨC] Đồng thuận chính thức: {official_matches}/20 ({official_rate:.1f}%)")
        print(f"Đối chiếu với lần Spot-check (95.0%): Delta = {official_rate - 95.0:+.1f}%")

if __name__ == "__main__":
    verify_official_sanity_check()
