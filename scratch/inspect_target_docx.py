import sys
from docx import Document
from lxml import etree

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"C:\ncTLCN\draft_v2\22110366_XayDungKienTrucBoNhoKep(Dual-memory)TichHopRETRIEVALGATINGChoAgentAI.docx"
doc = Document(PATH)

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
NS = {"w": W, "m": M}

root = doc.element
print("Total m:oMath:", len(root.xpath(".//m:oMath")))
print("Total m:oMathPara:", len(root.xpath(".//m:oMathPara")))
print("Total w:drawing:", len(root.xpath(".//w:drawing")))
print("Total paragraphs:", len(doc.paragraphs))
print("Total tables:", len(doc.tables))

def dump_para(idx, p, show_xml=False):
    omaths = p._p.xpath(".//m:oMath")
    drawings = p._p.xpath(".//w:drawing")
    # Full text including oMath text
    all_t = "".join(p._p.xpath(".//w:t/text() | .//m:t/text()"))
    print(f"\n[P{idx}] style={p.style.name!r} oMath={len(omaths)} drawing={len(drawings)}")
    print(f"  w:t text : {p.text!r}")
    if omaths:
        print(f"  all text : {all_t!r}")
        for mi, om in enumerate(omaths):
            print(f"  oMath[{mi}]: {etree.tostring(om, encoding='unicode')}")
    if show_xml:
        print(f"  p XML: {etree.tostring(p._p, encoding='unicode')[:1500]}")

# Print all headings to map indices
print("\n=== HEADINGS MAP ===")
for i, p in enumerate(doc.paragraphs):
    if p.style.name.startswith("Heading"):
        print(f"[P{i:3d}] {p.style.name:9s} | {p.text!r}")

# Inspect Part A sections
sections = [
    ("2.2.2", 0),
    ("2.3.1", 0),
    ("2.3.2", 0),
    ("2.3.3", 0),
    ("2.4.", 0),
    ("3.3.", 0),
    ("3.5.", 0),
    ("4.2.", 0),
    ("4.3.", 0),
    ("4.4.1", 0),
    ("4.4.2", 0),
    ("4.4.3", 0),
    ("4.5.", 0),
]

def find_heading_idx(prefix):
    for i, p in enumerate(doc.paragraphs):
        if p.style.name.startswith("Heading") and prefix in p.text:
            return i
    return None

for key in ["2.2.2", "2.3.1", "2.3.2", "2.3.3", "2.4", "3.3", "3.5", "4.2", "4.4.1", "4.4.2", "4.4.3"]:
    idx = find_heading_idx(key)
    print(f"\n================ SECTION {key} (start P{idx}) ================")
    if idx is not None:
        for j in range(idx, min(idx + 10, len(doc.paragraphs))):
            if j > idx and doc.paragraphs[j].style.name.startswith("Heading"):
                break
            dump_para(j, doc.paragraphs[j])

# Inspect Table 2.1 and Table 3.3
print("\n================ TABLES CHECK ================")
for ti, tbl in enumerate(doc.tables):
    first_row = " | ".join(c.text.strip().replace("\n", " ")[:40] for c in tbl.rows[0].cells)
    if any(k in first_row for k in ["Thành phần", "Tham số", "Cấu hình", "Google Direct", "Proxy"]):
        print(f"\n[Table {ti}] rows={len(tbl.rows)} cols={len(tbl.columns)} header={first_row!r}")
        for ri, row in enumerate(tbl.rows):
            vals = [c.text.strip().replace("\n", " / ") for c in row.cells]
            if any(k in " ".join(vals) for k in ["CLARIFY", "TA-ARE", "gap", "Mirage", "15", "0,5982", "C9"]):
                print(f"  row {ri}: {vals}")
