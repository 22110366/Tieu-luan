import json
import os
import sys
import time

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from qa_evaluator import GeminiJudgeClient

def run_sample20_audit():
    json_path = r"c:\ncTLCN\data\stage_c_judge_sanity_check_sample20.json"
    with open(json_path, "r", encoding="utf-8") as f:
        items = json.load(f)

    # Nạp keys
    target_env_names = ["GEMINI_API_KEY_1", "GEMINI_API_KEY_3", "GEMINI_API_KEY_4", "GEMINI_API_KEY_5", "GEMINI_API_KEY_6", "GEMINI_API_KEY_7"]
    judge_keys = []
    if os.path.exists(".env"):
        with open(".env", "r", encoding="utf-8") as f:
            env_map = {}
            for line in f:
                line_s = line.strip()
                if "=" in line_s:
                    k, v = line_s.split("=", 1)
                    env_map[k.strip()] = v.strip().strip('"').strip("'")
            for ek in target_env_names:
                if ek in env_map and env_map[ek]:
                    judge_keys.append(env_map[ek])

    judge_client = GeminiJudgeClient(api_keys=judge_keys, model="gemini-3.5-flash-lite", timeout_sec=25.0)

    print("=" * 80)
    print("CHẤM THỰC NGHIỆM 20 CÂU SANITY-CHECK BẰNG GEMINI JUDGE (PROMPT V1)")
    print("=" * 80)

    matches = 0
    total = len(items)

    for idx, s in enumerate(items, 1):
        q = s["query"]
        gold = str(s["ground_truth"])
        pred = str(s["prediction"])
        human = s.get("human_verdict", "N/A")

        time.sleep(1.0)
        is_corr, dec, lat = judge_client.judge(question=q, ground_truth=gold, prediction=pred)
        judge_client._rotate_key()

        judge_label = "YES" if is_corr else "NO"
        s["judge_decision"] = judge_label
        s["is_correct_judge"] = is_corr
        s["judge_latency_ms"] = lat

        is_match = (judge_label == human)
        if is_match:
            matches += 1
        match_str = "DONG THUAN" if is_match else "LECH"

        print(f"Câu #{idx:02d} | UID: {s['uid'][:22]} | Human: {human:<3} | Judge: {judge_label:<3} | {match_str}")

    agree_rate = (matches / total) * 100.0
    print("=" * 80)
    print(f"KET QUA: Dong thuan {matches}/{total} cau ({agree_rate:.1f}%)")
    print("=" * 80)

    # Ghi lại file json
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

    # Cập nhật markdown sheet
    md_path = r"c:\ncTLCN\data\stage_c_judge_sanity_check_sheet.md"
    with open(md_path, "w", encoding="utf-8") as f_md:
        f_md.write("# PHIẾU THẨM ĐỊNH THỦ CÔNG 20 CÂU ĐỐI SOÁT LLM JUDGE (MỤC 7 QUY_TAC)\n\n")
        f_md.write("**Người thực hiện thẩm định:** Người thật (Lawcy / Phạm Quốc Long)\n")
        f_md.write("**Nguyên tắc học thuật:** Độc lập hoàn toàn, đối soát mù trước khi chấm.\n\n")
        f_md.write(f"**KẾT QUẢ ĐỒNG THUẬN (AGREEMENT RATE):** **{matches}/{total} ({agree_rate:.1f}%)**\n\n")
        f_md.write("---\n\n")

        for s in items:
            judge_dec = s.get("judge_decision", "PENDING")
            hv = s.get("human_verdict", "")
            match_icon = "[V] ĐỒNG THUẬN" if judge_dec == hv else "[X] LỆCH"
            f_md.write(f"### Câu #{s['sample_index']}: [{s['config'][:7]}] {s['uid']} (Cat: {s['category']})\n")
            f_md.write(f"- **User Question:** {s['query']}\n")
            f_md.write(f"- **Ground Truth:** {s['ground_truth']}\n")
            f_md.write(f"- **Model Prediction (gemma2:9b):** {s['prediction']}\n")
            f_md.write(f"- **Lexical Token F1:** {s['token_f1']:.4f}\n")
            f_md.write(f"- **LLM Judge Decision:** `{judge_dec}`\n")
            f_md.write(f"- **Human Verdict (Lawcy điền):** **{hv}**\n")
            f_md.write(f"- **Trạng thái đối soát:** `{match_icon}`\n")
            f_md.write(f"- **Ghi chú / Phân tích của Lawcy:** {s.get('human_rationale', '')}\n\n")
            f_md.write("---\n\n")

if __name__ == "__main__":
    run_sample20_audit()
