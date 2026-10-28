import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

json_path = r"c:\ncTLCN\data\stage_c_judge_sanity_check_sample20.json"
md_sheet_path = r"c:\ncTLCN\data\stage_c_judge_sanity_check_sheet.md"

with open(json_path, "r", encoding="utf-8") as f:
    items = json.load(f)

with open(md_sheet_path, "w", encoding="utf-8") as f_md:
    f_md.write("# PHIẾU THẨM ĐỊNH THỦ CÔNG 20 CÂU ĐỐI SOÁT LLM JUDGE (MỤC 7 QUY_TAC)\n\n")
    f_md.write("**Người thực hiện thẩm định:** Người thật (Lawcy / Phạm Quốc Long)\n")
    f_md.write("**Nguyên tắc học thuật:** TUYỆT ĐỐI KHÔNG DÙNG AI ĐỂ TỰ ĐỘNG GÁN NHÃN CỘT NÀY. Người thật đọc kỹ Ground Truth và Prediction để cho điểm.\n\n")
    f_md.write("---\n\n")

    for s in items:
        f_md.write(f"### Câu #{s['sample_index']}: [{s['config'][:7]}] {s['uid']} (Cat: {s['category']})\n")
        f_md.write(f"- **User Question:** {s['query']}\n")
        f_md.write(f"- **Ground Truth:** {s['ground_truth']}\n")
        f_md.write(f"- **Model Prediction (gemma2:9b):** {s['prediction']}\n")
        f_md.write(f"- **Lexical Token F1:** {s['token_f1']:.4f}\n")
        f_md.write(f"- **LLM Judge Decision:** `{s['judge_decision']}`\n")
        f_md.write(f"- **Human Verdict (Lawcy điền):** {s['human_verdict']}\n")
        f_md.write(f"- **Ghi chú / Lý do:** {s['human_rationale']}\n\n")
        f_md.write("---\n\n")

print(f"Updated {md_sheet_path}")
