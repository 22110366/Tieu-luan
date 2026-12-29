import os
import shutil
import sys
from docx import Document
from lxml import etree

sys.stdout.reconfigure(encoding="utf-8")

SRC = r"C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx"
BACKUP = r"C:\ncTLCN\draft_v2\22110366_BACKUP_BEFORE_PHASE2_GVHD_FIX.docx"

if not os.path.exists(BACKUP):
    shutil.copy2(SRC, BACKUP)
    print(f"[BACKUP] Created: {BACKUP} ({os.path.getsize(BACKUP):,} bytes)")
else:
    print(f"[BACKUP] Already exists: {BACKUP} ({os.path.getsize(BACKUP):,} bytes)")

doc = Document(SRC)
NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
}
def xp(el, expr):
    return etree._Element.xpath(el, expr, namespaces=NS)

def full_text(p):
    return "".join(xp(p._p, ".//w:t/text() | .//m:t/text()"))

print(f"Total paragraphs: {len(doc.paragraphs)} | tables: {len(doc.tables)} | oMath: {len(xp(doc.element, './/m:oMath'))} | drawings: {len(xp(doc.element, './/w:drawing'))}")

# 1. Print all headings with indices
print("\n=== HEADINGS ===")
for i, p in enumerate(doc.paragraphs):
    if p.style.name.startswith("Heading"):
        print(f"[P{i:3d}] {p.style.name:9s} | {full_text(p)}")

# 2. Dump key sections by heading
def dump_range(start, end, title):
    print(f"\n=== {title} (P{start}..P{end-1}) ===")
    for i in range(start, min(end, len(doc.paragraphs))):
        p = doc.paragraphs[i]
        t = full_text(p)
        om = len(xp(p._p, ".//m:oMath"))
        hl = len(xp(p._p, ".//w:hyperlink"))
        if t.strip() or om:
            print(f"[P{i:3d}] ({p.style.name}, oMath={om}, hl={hl}): {t}")

# Locate key headings
hmap = {}
for i, p in enumerate(doc.paragraphs):
    t = p.text.strip()
    if p.style.name.startswith("Heading"):
        for k in ["3. Câu hỏi", "5. Phương pháp", "Bộ nhớ dài hạn", "2.3.3.", "3.2.", "3.5.", "4.1.", "4.2.", "4.5.", "4.6.2.", "PHẦN 3:", "Phụ lục C"]:
            if k in t and k not in hmap:
                hmap[k] = i

dump_range(hmap["3. Câu hỏi"], hmap["3. Câu hỏi"] + 7, "Mở đầu — Mục 3 (RQ)")
dump_range(hmap["5. Phương pháp"], hmap["5. Phương pháp"] + 9, "Mở đầu — Mục 5 (Đóng góp)")
dump_range(hmap["Bộ nhớ dài hạn"], hmap["Bộ nhớ dài hạn"] + 9, "Chương 1 — Mục 1.2")
dump_range(hmap["2.3.3."], hmap["2.3.3."] + 6, "Chương 2 — Mục 2.3.3")
dump_range(hmap["3.2."], hmap["3.2."] + 10, "Chương 3 — Mục 3.2")
dump_range(hmap["3.5."], hmap["3.5."] + 9, "Chương 3 — Mục 3.5")
dump_range(hmap["4.1."], hmap["4.2."], "Chương 4 — Mục 4.1")
dump_range(hmap["4.2."], hmap["4.2."] + 13, "Chương 4 — Mục 4.2")
dump_range(hmap["4.5."], hmap["4.5."] + 10, "Chương 4 — Mục 4.5")
dump_range(hmap["4.6.2."], hmap["PHẦN 3:"] + 12, "Chương 4 — 4.6.2 -> Phần 3")
dump_range(hmap["Phụ lục C"], len(doc.paragraphs), "Phụ lục C")

print("\n=== TABLES SUMMARY ===")
for ti, tbl in enumerate(doc.tables):
    hdr = " | ".join(c.text.strip().replace("\n", " ")[:25] for c in tbl.rows[0].cells)
    print(f"[T{ti:2d}] rows={len(tbl.rows):2d} cols={len(tbl.columns):2d} | {hdr}")
