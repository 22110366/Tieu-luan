"""
Export draft_v2/KICH_BAN_BAO_CAO_GVHD_DoanMinhTri.md cleanly to:
  draft_v2/KICH_BAN_BAO_CAO_GVHD_DoanMinhTri.docx

Rules enforced:
  - Times New Roman, color #000000 everywhere.
  - 100% white (#FFFFFF) table cells, 0.5 pt black (#000000) borders.
  - Every heading (including ### Mốc / Câu), paragraph, blockquote, bullet, and table cell
    is passed through clean_inline_math_and_md + add_rich_runs (real Word subscripts/superscripts).
  - Zero leaked backticks (`), markdown asterisks (*), LaTeX escapes (\\%, \\tau, $), or internal 'Phiên '.
"""

import os
import re
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_final_report_docx import (  # noqa: E402
    DRAFT_V2_DIR,
    add_rich_runs,
    add_white_table,
    clean_inline_math_and_md,
    configure_style,
    parse_md_table,
    set_run_font,
    setup_a4_margins,
)

MD_PATH = os.path.join(DRAFT_V2_DIR, "KICH_BAN_BAO_CAO_GVHD_DoanMinhTri.md")
DOCX_PATH = os.path.join(DRAFT_V2_DIR, "KICH_BAN_BAO_CAO_GVHD_DoanMinhTri.docx")


def add_kb_paragraph(doc: Document, text: str, base_bold=False, base_italic=False,
                     align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_cm=0.0, left_indent_cm=0.0,
                     size_pt=12.5, space_before=0, space_after=5):
    cleaned = clean_inline_math_and_md(text, keep_emphasis=True)
    # Handle full-line italicized quotes (*" ... "*) that may wrap inner **bold**
    if cleaned.startswith('*"') and cleaned.endswith('"*') and len(cleaned) > 4:
        cleaned = cleaned[1:-1]
        base_italic = True
    p = doc.add_paragraph(style="Normal")
    pf = p.paragraph_format
    pf.alignment = align
    pf.left_indent = Cm(left_indent_cm)
    pf.first_line_indent = Cm(indent_cm)
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = 1.25
    add_rich_runs(p, cleaned, size_pt=size_pt, base_bold=base_bold, base_italic=base_italic,
                  color_hex="000000", link_citations=False)
    return p


def main() -> None:
    with open(MD_PATH, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()

    doc = Document()
    setup_a4_margins(doc.sections[0])
    configure_style(doc.styles["Normal"], size_pt=12.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                    line_spacing=1.25, space_before=0, space_after=5, first_indent_cm=0.0)
    configure_style(doc.styles["Heading 1"], size_pt=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
                    line_spacing=1.25, space_before=0, space_after=10, first_indent_cm=0.0)
    configure_style(doc.styles["Heading 2"], size_pt=13.5, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
                    line_spacing=1.25, space_before=12, space_after=6, first_indent_cm=0.0, keep_with_next=True)
    configure_style(doc.styles["Heading 3"], size_pt=13, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
                    line_spacing=1.25, space_before=8, space_after=4, first_indent_cm=0.0, keep_with_next=True)

    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i]
        s = raw.strip()
        if not s or s == "---":
            i += 1
            continue

        if s.startswith("|"):
            hdr, rows, next_idx = parse_md_table(lines, i)
            cleaned_rows = [[clean_inline_math_and_md(c, keep_emphasis=True) for c in row] for row in rows]
            add_white_table(doc, None, None, hdr, cleaned_rows, col_widths_cm=[1.2, 4.3, 3.6, 6.4], font_size_pt=10.5)
            i = next_idx
            continue

        if s.startswith("# "):
            p = doc.add_paragraph(style="Heading 1")
            r = p.add_run(clean_inline_math_and_md(s[2:], keep_emphasis=False))
            set_run_font(r, size_pt=14, bold=True, color_hex="000000")
            i += 1
            continue

        if s.startswith("## "):
            p = doc.add_paragraph(style="Heading 2")
            add_rich_runs(p, clean_inline_math_and_md(s[3:], keep_emphasis=True), size_pt=13.5,
                          base_bold=True, color_hex="000000", link_citations=False)
            i += 1
            continue

        if s.startswith("### "):
            p = doc.add_paragraph(style="Heading 3")
            title_txt = clean_inline_math_and_md(s[4:], keep_emphasis=True)
            if title_txt.startswith('*"') and title_txt.endswith('"*'):
                title_txt = title_txt[1:-1]
                add_rich_runs(p, title_txt, size_pt=13, base_bold=True, base_italic=True,
                              color_hex="000000", link_citations=False)
            else:
                add_rich_runs(p, title_txt, size_pt=13, base_bold=True, color_hex="000000", link_citations=False)
            i += 1
            continue

        # Blockquote lines
        if s.startswith(">"):
            q = s[1:].strip()
            if not q:
                i += 1
                continue
            if q.startswith("- "):
                add_kb_paragraph(doc, "• " + q[2:].strip(), left_indent_cm=0.9, indent_cm=-0.4, size_pt=12.0, space_after=4)
            elif re.match(r"^\d+\.\s+", q):
                add_kb_paragraph(doc, q, left_indent_cm=0.7, indent_cm=-0.4, size_pt=12.0, space_after=4)
            else:
                add_kb_paragraph(doc, q, left_indent_cm=0.5, indent_cm=0.0, size_pt=12.0, space_after=5)
            i += 1
            continue

        if s.startswith("- "):
            add_kb_paragraph(doc, "• " + s[2:].strip(), left_indent_cm=0.7, indent_cm=-0.4, size_pt=12.5, space_after=4)
            i += 1
            continue

        add_kb_paragraph(doc, s, size_pt=12.5, space_after=5)
        i += 1

    out_path = sys.argv[1] if len(sys.argv) > 1 else DOCX_PATH
    doc.save(out_path)
    print(f"[OK] Saved {out_path}")


if __name__ == "__main__":
    main()
