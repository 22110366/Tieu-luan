"""
Build the complete, publication-ready HCMUTE Tiểu luận Chuyên ngành Word report:
  draft_v2/TLCN_BaoCao_HoanThien_PhamQuocLong_22110366.docx

Rules enforced:
  - Preserves 100% of the author's cover page (Section 1: body[0..19]) from
    draft_v2/TLCN_Suon_TuViet_HCMUTE.docx, updating GVHD at the run level to
    'ThS. Đoàn Minh Trí'.
  - Natural Vietnamese technical-student prose (zero AI clichés, strict data accuracy).
  - Applies 3 post-Audit-V2 patches (Mở đầu Double-Truncation clarity, Bảng 2.1 max_output_tokens=3,
    Bảng 4.2 C3 Relative Cutoff α=0,85).
  - 100% white background (#FFFFFF) for ALL tables, black 0.5 pt borders, tblHeader & cantSplit.
  - Embeds 5 minimalist 300 DPI academic figures from draft_v2/figures/.
  - Strict IEEE citations [1]..[27] in order of first appearance, matching References 1-to-1.
  - Zero edits to draft/, draft_v2/01..06, core code, or raw data/.
"""

import os
import re
from typing import Dict, List, Optional, Tuple

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

BASE_DIR = r"c:\ncTLCN"
DRAFT_V2_DIR = os.path.join(BASE_DIR, "draft_v2")
FIG_DIR = os.path.join(DRAFT_V2_DIR, "figures")
TEMPLATE_DOCX = os.path.join(DRAFT_V2_DIR, "TLCN_Suon_TuViet_HCMUTE.docx")
FINAL_DOCX = os.path.join(DRAFT_V2_DIR, "TLCN_BaoCao_PhamQuocLong_22110366.docx")


# ---------------------------------------------------------------------------
# Reading Audited Sources from draft_v2/
# ---------------------------------------------------------------------------

def read_text(rel_path: str) -> str:
    with open(os.path.join(DRAFT_V2_DIR, rel_path), "r", encoding="utf-8") as f:
        return f.read()


def clean_inline_math_and_md(text: str, keep_emphasis: bool = True) -> str:
    """Convert inline LaTeX formulas into clean Unicode while preserving IEEE [n]."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    replacements = [
        (r"\\tau_\{\\text\{low\}\}", "τ_low"),
        (r"\\tau_\{\\text\{high\}\}", "τ_high"),
        (r"\\tau_\{\\text\{cutoff\}\}", "τ_cutoff"),
        (r"\\tau_\{\\text\{thresh\}\}", "τ_thresh"),
        (r"\\delta_\{\\text\{margin\}\}", "δ_margin"),
        (r"\\text\{th\}_\\rho", "th_ρ"),
        (r"\\text\{th\}_\{\\rho\}", "th_ρ"),
        (r"K_\{\\min\}\^\*", "K_min*"),
        (r"K_\{\\min\}", "K_min"),
        (r"K_\{\\text\{avg\}\}", "K_avg"),
        (r"K_\{\\text\{probe\}\}", "K_probe"),
        (r"\\Delta\\text\{Acc\}", "ΔAcc"),
        (r"\\Delta s", "Δs"),
        (r"\\Delta", "Δ"),
        (r"\\chi\^2", "χ²"),
        (r"\\theta", "θ"),
        (r"\\alpha", "α"),
        (r"\\delta", "δ"),
        (r"\\lambda", "λ"),
        (r"\\rho", "ρ"),
        (r"\\sigma", "σ"),
        (r"\\mu", "μ"),
        (r"\\le", "≤"),
        (r"\\ge", "≥"),
        (r"\\gg", "≫"),
        (r"\\pm", "±"),
        (r"\\in", "∈"),
        (r"\\notin", "∉"),
        (r"\\rightarrow", "→"),
        (r"\\approx", "≈"),
        (r"\\times", "×"),
        (r"\\cdot", "·"),
        (r"\\mathbb\{R\}", "ℝ"),
        (r"\\mathcal\{D\}_\{\\text\{dev\}\}", "D_dev"),
        (r"\\text\{([^{}]+)\}", r"\1"),
        (r"\\tau\b", "τ"),
        (r"\\%", "%"),
        (r"k\^\*", "k*"),
    ]
    for pat, rep in replacements:
        text = re.sub(pat, rep, text)

    text = text.replace("$", "")
    text = text.replace(r"\{", "{").replace(r"\}", "}")
    text = text.replace("`", "")
    text = text.replace("&nbsp;", " ")
    text = re.sub(r"\\([\[\]()*])", r"\1", text)

    if not keep_emphasis:
        text = re.sub(r"K_min\*\*\*", "\x01KMINSTAR\x01**", text)
        text = re.sub(r"K_min\*(?!\*)", "\x01KMINSTAR\x01", text)
        text = re.sub(r"(?<![A-Za-z0-9_-])k\*\*\*", "\x01KSTAR\x01**", text)
        text = re.sub(r"(?<![A-Za-z0-9_-])k\*(?!\*)", "\x01KSTAR\x01", text)
        text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
        text = re.sub(r"\*(.+?)\*", r"\1", text)
        text = text.replace("\x01KMINSTAR\x01", "K_min*").replace("\x01KSTAR\x01", "k*")
    return re.sub(r"\s{2,}", " ", text).strip()


def parse_md_table(lines: List[str], start_idx: int) -> Tuple[List[str], List[List[str]], int]:
    def split_row(raw: str) -> List[str]:
        s = raw.strip()
        if s.startswith("|"):
            s = s[1:]
        if s.endswith("|"):
            s = s[:-1]
        return [c.strip() for c in s.split("|")]

    headers = split_row(lines[start_idx])
    idx = start_idx + 2
    rows: List[List[str]] = []
    while idx < len(lines):
        s = lines[idx].strip()
        if not s.startswith("|"):
            break
        rows.append(split_row(s))
        idx += 1
    return headers, rows, idx


def extract_named_tables(rel_path: str) -> Dict[str, Tuple[str, List[str], List[List[str]], Optional[str]]]:
    txt = read_text(rel_path)
    body = txt.split("> **[PHIẾU TỰ PHẢN BIỆN")[0]
    lines = body.splitlines()
    results: Dict[str, Tuple[str, List[str], List[List[str]], Optional[str]]] = {}
    i = 0
    while i < len(lines):
        m = re.match(r"^\*\*(Bảng\s+\d+\.\d+)\.\s*(.+?)\*\*$", lines[i].strip())
        if m:
            tbl_id = m.group(1).strip()
            caption = clean_inline_math_and_md(m.group(2).strip(), keep_emphasis=False)
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines) and lines[j].strip().startswith("|"):
                headers, rows, next_idx = parse_md_table(lines, j)
                note = None
                k = next_idx
                while k < len(lines) and not lines[k].strip():
                    k += 1
                if k < len(lines) and lines[k].strip().startswith("*(Ghi chú:"):
                    note = clean_inline_math_and_md(lines[k].strip(), keep_emphasis=False)
                results[tbl_id] = (caption, headers, rows, note)
                i = next_idx
                continue
        i += 1
    return results


def parse_ieee_refs() -> List[str]:
    txt = read_text("06_ket_luan_tltk_va_phu_luc.md")
    sec = txt.split("# TÀI LIỆU THAM KHẢO")[1].split("# PHỤ LỤC")[0]
    refs: List[str] = []
    for line in sec.splitlines():
        m = re.match(r"^\[(\d+)\]\s+(.+)$", line.strip())
        if m:
            refs.append(f"[{m.group(1)}] {m.group(2).strip()}")
    if len(refs) != 27:
        raise RuntimeError(f"Expected 27 IEEE refs, found {len(refs)}")
    return refs


# ---------------------------------------------------------------------------
# OOXML & Styling Helpers (White #FFFFFF Tables, Black #000000 Borders)
# ---------------------------------------------------------------------------

def set_run_font(run, font_name="Times New Roman", size_pt=13, bold=False, italic=False, color_hex="000000"):
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor.from_string(color_hex)
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ["w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"]:
        rFonts.set(qn(attr), font_name)
    color_el = rPr.find(qn("w:color"))
    if color_el is not None:
        for tattr in ["w:themeColor", "w:themeTint", "w:themeShade"]:
            if qn(tattr) in color_el.attrib:
                del color_el.attrib[qn(tattr)]


def configure_style(style, size_pt=13, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.LEFT,
                    line_spacing=1.3, space_before=0, space_after=6, first_indent_cm=0.0,
                    keep_with_next=False, page_break_before=False, font_name="Times New Roman"):
    font = style.font
    font.name = font_name
    font.size = Pt(size_pt)
    font.bold = bold
    font.italic = italic
    font.color.rgb = RGBColor(0, 0, 0)
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ["w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"]:
        rFonts.set(qn(attr), font_name)
    color_el = rPr.find(qn("w:color"))
    if color_el is None:
        color_el = OxmlElement("w:color")
        rPr.append(color_el)
    color_el.set(qn("w:val"), "000000")
    for tattr in ["w:themeColor", "w:themeTint", "w:themeShade"]:
        if qn(tattr) in color_el.attrib:
            del color_el.attrib[qn(tattr)]

    pf = style.paragraph_format
    pf.alignment = align
    pf.line_spacing = line_spacing
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.first_line_indent = Cm(first_indent_cm)
    pf.keep_with_next = keep_with_next
    pf.page_break_before = page_break_before


def setup_a4_margins(section) -> None:
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(3.5)
    section.right_margin = Cm(2.0)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.header_distance = Cm(1.25)
    section.footer_distance = Cm(1.25)


def clear_footer(section) -> None:
    section.footer.is_linked_to_previous = False
    for p in list(section.footer.paragraphs):
        p._element.getparent().remove(p._element)
    section.footer.add_paragraph("")


def set_section_page_numbering(section, fmt: Optional[str] = None, start: int = 1) -> None:
    sectPr = section._sectPr
    for existing in sectPr.findall(qn("w:pgNumType")):
        sectPr.remove(existing)
    if fmt is None:
        clear_footer(section)
        return
    pgNumType = OxmlElement("w:pgNumType")
    pgNumType.set(qn("w:fmt"), fmt)
    pgNumType.set(qn("w:start"), str(start))
    sectPr.append(pgNumType)

    section.footer.is_linked_to_previous = False
    for p in list(section.footer.paragraphs):
        p._element.getparent().remove(p._element)
    p = section.footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    for part in ("begin", "instr", "separate", "placeholder", "end"):
        r = p.add_run()
        set_run_font(r, size_pt=12, color_hex="000000")
        if part == "begin":
            fld = OxmlElement("w:fldChar")
            fld.set(qn("w:fldCharType"), "begin")
            r._r.append(fld)
        elif part == "instr":
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = " PAGE "
            r._r.append(it)
        elif part == "separate":
            fld = OxmlElement("w:fldChar")
            fld.set(qn("w:fldCharType"), "separate")
            r._r.append(fld)
        elif part == "placeholder":
            r.text = "1"
        elif part == "end":
            fld = OxmlElement("w:fldChar")
            fld.set(qn("w:fldCharType"), "end")
            r._r.append(fld)


def add_toc_field(paragraph) -> None:
    for part in ("begin", "instr", "separate", "placeholder", "end"):
        r = paragraph.add_run()
        set_run_font(r, size_pt=12, italic=(part == "placeholder"), color_hex=("555555" if part == "placeholder" else "000000"))
        if part == "begin":
            fld = OxmlElement("w:fldChar")
            fld.set(qn("w:fldCharType"), "begin")
            r._r.append(fld)
        elif part == "instr":
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = ' TOC \\o "1-3" \\h \\z \\u '
            r._r.append(it)
        elif part == "separate":
            fld = OxmlElement("w:fldChar")
            fld.set(qn("w:fldCharType"), "separate")
            r._r.append(fld)
        elif part == "placeholder":
            r.text = "[Nhấp chuột phải -> Update Field -> Update entire table để cập nhật Mục lục tự động]"
        elif part == "end":
            fld = OxmlElement("w:fldChar")
            fld.set(qn("w:fldCharType"), "end")
            r._r.append(fld)


def enable_update_fields_on_open(doc: Document) -> None:
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is None:
        upd = OxmlElement("w:updateFields")
        upd.set(qn("w:val"), "true")
        settings.append(upd)


def set_cell_white(cell) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="FFFFFF"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top_dxa=75, bottom_dxa=75, left_dxa=95, right_dxa=95) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in [("top", top_dxa), ("bottom", bottom_dxa), ("left", left_dxa), ("right", right_dxa)]:
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def set_table_borders(table, val="single", sz="4", color="000000") -> None:
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:bottom w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:right w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideV w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def set_row_cant_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def set_row_header(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def set_row_min_height(row, cm_height: float) -> None:
    trPr = row._tr.get_or_add_trPr()
    trHeight = OxmlElement("w:trHeight")
    trHeight.set(qn("w:val"), str(int(cm_height * 567)))
    trHeight.set(qn("w:hRule"), "atLeast")
    trPr.append(trHeight)


_MATH_TOKEN_RE = re.compile(
    r"(K_min\*"
    r"|(?<![A-Za-z0-9_-])k\*"
    r"|O\(L(?:\^2|²)\)"
    r"|χ(?:\^2|²)"
    r"|ℝ\^384"
    r"|e\^\(-λ · Δt\)"
    r"|argmax_\{[^}]+\}"
    r"|min_\{[^}]+\}"
    r"|∑_\{[^}]+\}"
    r"|s_\{[^}]+\}"
    r"|\|\|_2(?![A-Za-z0-9_])"
    r"|(?<![A-Za-z0-9_])(?:K_min|K_avg|K_probe|m_min|τ_low|τ_high|τ_cutoff|τ_thresh|δ_margin|th_ρ|w_0|ρ_total|D_dev|L_2|s_0|s_1|s_2|s_5|s_i|s_k|d_i|c_k)(?![A-Za-z0-9_]))"
)


def _add_styled_run(paragraph, text: str, size_pt=13, bold=False, italic=False, color_hex="000000",
                    subscript: bool = False, superscript: bool = False):
    if not text:
        return None
    r = paragraph.add_run(text)
    set_run_font(r, size_pt=size_pt, bold=bold, italic=italic, color_hex=color_hex)
    if subscript:
        r.font.subscript = True
    if superscript:
        r.font.superscript = True
    return r


def _emit_math_formatted_runs(paragraph, text: str, size_pt=13, bold=False, italic=False, color_hex="000000"):
    parts = _MATH_TOKEN_RE.split(text)
    for idx, part in enumerate(parts):
        if not part:
            continue
        if idx % 2 == 0:
            _add_styled_run(paragraph, part, size_pt, bold, italic, color_hex)
            continue
        if part == "K_min*":
            _add_styled_run(paragraph, "K", size_pt, bold, italic, color_hex)
            _add_styled_run(paragraph, "min", size_pt, bold, italic, color_hex, subscript=True)
            _add_styled_run(paragraph, "*", size_pt, bold, italic, color_hex, superscript=True)
        elif part == "k*":
            _add_styled_run(paragraph, "k", size_pt, bold, italic, color_hex)
            _add_styled_run(paragraph, "*", size_pt, bold, italic, color_hex, superscript=True)
        elif part in ("O(L^2)", "O(L²)"):
            _add_styled_run(paragraph, "O(L", size_pt, bold, italic, color_hex)
            _add_styled_run(paragraph, "2", size_pt, bold, italic, color_hex, superscript=True)
            _add_styled_run(paragraph, ")", size_pt, bold, italic, color_hex)
        elif part in ("χ^2", "χ²"):
            _add_styled_run(paragraph, "χ", size_pt, bold, italic, color_hex)
            _add_styled_run(paragraph, "2", size_pt, bold, italic, color_hex, superscript=True)
        elif part == "ℝ^384":
            _add_styled_run(paragraph, "ℝ", size_pt, bold, italic, color_hex)
            _add_styled_run(paragraph, "384", size_pt, bold, italic, color_hex, superscript=True)
        elif part == "e^(-λ · Δt)":
            _add_styled_run(paragraph, "e", size_pt, bold, italic, color_hex)
            _add_styled_run(paragraph, "-λ · Δt", size_pt, bold, italic, color_hex, superscript=True)
        elif part.startswith("argmax_{") and part.endswith("}"):
            _add_styled_run(paragraph, "argmax", size_pt, bold, italic, color_hex)
            _add_styled_run(paragraph, part[8:-1], size_pt, bold, italic, color_hex, subscript=True)
        elif part.startswith("min_{") and part.endswith("}"):
            _add_styled_run(paragraph, "min", size_pt, bold, italic, color_hex)
            _add_styled_run(paragraph, part[5:-1], size_pt, bold, italic, color_hex, subscript=True)
        elif part.startswith("∑_{") and part.endswith("}"):
            _add_styled_run(paragraph, "∑", size_pt, bold, italic, color_hex)
            _add_styled_run(paragraph, part[3:-1], size_pt, bold, italic, color_hex, subscript=True)
        elif part.startswith("s_{") and part.endswith("}"):
            _add_styled_run(paragraph, "s", size_pt, bold, italic, color_hex)
            _add_styled_run(paragraph, part[3:-1], size_pt, bold, italic, color_hex, subscript=True)
        elif part == "||_2":
            _add_styled_run(paragraph, "||", size_pt, bold, italic, color_hex)
            _add_styled_run(paragraph, "2", size_pt, bold, italic, color_hex, subscript=True)
        elif "_" in part:
            base, sub = part.split("_", 1)
            _add_styled_run(paragraph, base, size_pt, bold, italic, color_hex)
            _add_styled_run(paragraph, sub, size_pt, bold, italic, color_hex, subscript=True)
        else:
            _add_styled_run(paragraph, part, size_pt, bold, italic, color_hex)


def _add_hyperlink_citation(paragraph, cite_text: str, anchor: str, size_pt=13, bold=False, italic=False, color_hex="000000"):
    hl = OxmlElement("w:hyperlink")
    hl.set(qn("w:anchor"), anchor)
    hl.set(qn("w:history"), "1")

    r_el = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    for attr in ["w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"]:
        rFonts.set(qn(attr), "Times New Roman")
    rPr.append(rFonts)
    if bold:
        rPr.append(OxmlElement("w:b"))
    if italic:
        rPr.append(OxmlElement("w:i"))
    color_el = OxmlElement("w:color")
    color_el.set(qn("w:val"), color_hex)
    rPr.append(color_el)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(size_pt * 2)))
    szCs = OxmlElement("w:szCs")
    szCs.set(qn("w:val"), str(int(size_pt * 2)))
    rPr.append(sz)
    rPr.append(szCs)
    u_el = OxmlElement("w:u")
    u_el.set(qn("w:val"), "none")
    rPr.append(u_el)

    r_el.append(rPr)
    t_el = OxmlElement("w:t")
    t_el.text = cite_text
    r_el.append(t_el)
    hl.append(r_el)
    paragraph._p.append(hl)


def _parse_emphasis_segments(text: str, base_bold: bool, base_italic: bool) -> List[Tuple[str, bool, bool]]:
    protected = re.sub(r"K_min\*\*\*", "\x01KMINSTAR\x01**", text)
    protected = re.sub(r"K_min\*(?!\*)", "\x01KMINSTAR\x01", protected)
    protected = re.sub(r"(?<![A-Za-z0-9_-])k\*\*\*", "\x01KSTAR\x01**", protected)
    protected = re.sub(r"(?<![A-Za-z0-9_-])k\*(?!\*)", "\x01KSTAR\x01", protected)

    segments: List[Tuple[str, bool, bool]] = []
    for b_tok in re.split(r"(\*\*.*?\*\*)", protected):
        if not b_tok:
            continue
        if b_tok.startswith("**") and b_tok.endswith("**") and len(b_tok) > 4:
            inner = b_tok[2:-2]
            for i_tok in re.split(r"(\*[^*]+\*)", inner):
                if not i_tok:
                    continue
                if i_tok.startswith("*") and i_tok.endswith("*") and len(i_tok) > 2:
                    segments.append((i_tok[1:-1], True, True))
                else:
                    segments.append((i_tok, True, base_italic))
        else:
            for i_tok in re.split(r"(\*[^*]+\*)", b_tok):
                if not i_tok:
                    continue
                if i_tok.startswith("*") and i_tok.endswith("*") and len(i_tok) > 2:
                    segments.append((i_tok[1:-1], base_bold, True))
                else:
                    segments.append((i_tok, base_bold, base_italic))

    restored: List[Tuple[str, bool, bool]] = []
    for seg_txt, b, it in segments:
        seg_txt = seg_txt.replace("\x01KMINSTAR\x01", "K_min*").replace("\x01KSTAR\x01", "k*")
        restored.append((seg_txt, b, it))
    return restored


def add_rich_runs(paragraph, text: str, size_pt=13, base_bold=False, base_italic=False, color_hex="000000", link_citations: bool = True):
    cite_re = re.compile(r"(\[(?:[1-9]|1\d|2[0-7])\])")
    for seg_txt, b, it in _parse_emphasis_segments(text, base_bold, base_italic):
        if not seg_txt:
            continue
        if link_citations:
            for chunk in cite_re.split(seg_txt):
                if not chunk:
                    continue
                m_c = re.fullmatch(r"\[(\d+)\]", chunk)
                if m_c:
                    _add_hyperlink_citation(paragraph, chunk, f"ref_{m_c.group(1)}", size_pt=size_pt, bold=b, italic=it, color_hex=color_hex)
                else:
                    _emit_math_formatted_runs(paragraph, chunk, size_pt=size_pt, bold=b, italic=it, color_hex=color_hex)
        else:
            _emit_math_formatted_runs(paragraph, seg_txt, size_pt=size_pt, bold=b, italic=it, color_hex=color_hex)


def add_h1(doc: Document, text: str, page_break_before: Optional[bool] = None):
    p = doc.add_paragraph(style="Heading 1")
    if page_break_before is not None:
        p.paragraph_format.page_break_before = page_break_before
    r = p.add_run(text.upper())
    set_run_font(r, size_pt=14, bold=True, color_hex="000000")
    return p


def add_h2(doc: Document, text: str):
    p = doc.add_paragraph(style="Heading 2")
    _emit_math_formatted_runs(p, text, size_pt=13, bold=True, italic=False, color_hex="000000")
    return p


def add_h3(doc: Document, text: str):
    p = doc.add_paragraph(style="Heading 3")
    _emit_math_formatted_runs(p, text, size_pt=13, bold=True, italic=True, color_hex="000000")
    return p


def add_p(doc: Document, text: str, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
          indent_cm=1.0, size_pt=13, space_after=6, keep_with_next=False):
    text = text.replace("`", "")
    p = doc.add_paragraph(style="Normal")
    pf = p.paragraph_format
    pf.alignment = align
    pf.first_line_indent = Cm(indent_cm)
    pf.space_after = Pt(space_after)
    pf.keep_with_next = keep_with_next
    add_rich_runs(p, text, size_pt=size_pt, base_bold=bold, base_italic=italic, color_hex="000000")
    return p


def add_bullet(doc: Document, text: str, space_after=4, indent_cm=0.8):
    text = text.replace("`", "")
    p = doc.add_paragraph(style="Normal")
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.left_indent = Cm(indent_cm)
    pf.first_line_indent = Cm(-0.4)
    pf.space_after = Pt(space_after)
    add_rich_runs(p, "• " + text, size_pt=13, color_hex="000000")
    return p


def add_equation(doc: Document, eq_text: str, eq_num: str):
    """Display equation centered with right-aligned numbering using tab stop or 2-col borderless table."""
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl, val="none", sz="0", color="FFFFFF")
    set_row_cant_split(tbl.rows[0])
    c_eq, c_num = tbl.cell(0, 0), tbl.cell(0, 1)
    c_eq.width, c_num.width = Cm(13.5), Cm(2.0)
    set_cell_white(c_eq)
    set_cell_white(c_num)
    c_eq.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    c_num.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p1 = c_eq.paragraphs[0]
    p1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p1.paragraph_format.first_line_indent = Cm(0)
    p1.paragraph_format.space_before = Pt(3)
    p1.paragraph_format.space_after = Pt(3)
    _emit_math_formatted_runs(p1, eq_text, size_pt=12.5, bold=False, italic=True, color_hex="000000")

    p2 = c_num.paragraphs[0]
    p2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p2.paragraph_format.first_line_indent = Cm(0)
    p2.paragraph_format.space_before = Pt(3)
    p2.paragraph_format.space_after = Pt(3)
    r2 = p2.add_run(eq_num)
    set_run_font(r2, size_pt=12.5, color_hex="000000")


def add_white_table(
    doc: Document,
    tbl_id: Optional[str],
    caption: Optional[str],
    headers: List[str],
    rows: List[List[str]],
    note: Optional[str] = None,
    col_widths_cm: Optional[List[float]] = None,
    font_size_pt: float = 11.0,
) -> None:
    """100% white (#FFFFFF) cells, thin 0.5pt black (#000000) grid borders, caption ABOVE."""
    if tbl_id and caption:
        p_cap = doc.add_paragraph(style="Normal")
        p_cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.first_line_indent = Cm(0)
        p_cap.paragraph_format.space_before = Pt(8)
        p_cap.paragraph_format.space_after = Pt(4)
        p_cap.paragraph_format.keep_with_next = True
        add_rich_runs(p_cap, f"{tbl_id}. {caption}", size_pt=12, base_bold=True, color_hex="000000", link_citations=False)

    ncols = len(headers)
    tbl = doc.add_table(rows=1 + len(rows), cols=ncols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl, val="single", sz="4", color="000000")

    if col_widths_cm is None:
        w = round(15.5 / ncols, 2)
        col_widths_cm = [w] * ncols

    # Header row (100% white #FFFFFF background, bold text)
    hdr_row = tbl.rows[0]
    set_row_header(hdr_row)
    set_row_cant_split(hdr_row)
    for c_idx, h_text in enumerate(headers):
        cell = hdr_row.cells[c_idx]
        cell.width = Cm(col_widths_cm[c_idx])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_white(cell)
        set_cell_margins(cell, top_dxa=65, bottom_dxa=65, left_dxa=70, right_dxa=70)
        p = cell.paragraphs[0]
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        add_rich_runs(p, clean_inline_math_and_md(h_text, keep_emphasis=False), size_pt=font_size_pt, base_bold=True, color_hex="000000", link_citations=True)

    # Data rows (100% white #FFFFFF background)
    for r_idx, row_vals in enumerate(rows):
        row = tbl.rows[r_idx + 1]
        set_row_cant_split(row)
        for c_idx in range(ncols):
            val = row_vals[c_idx] if c_idx < len(row_vals) else ""
            cell = row.cells[c_idx]
            cell.width = Cm(col_widths_cm[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_white(cell)
            set_cell_margins(cell, top_dxa=55, bottom_dxa=55, left_dxa=70, right_dxa=70)
            p = cell.paragraphs[0]
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 or ncols <= 4 else WD_ALIGN_PARAGRAPH.CENTER
            if ncols == 3 and c_idx in (0, 1):
                p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            add_rich_runs(p, clean_inline_math_and_md(val, keep_emphasis=True), size_pt=font_size_pt, color_hex="000000", link_citations=True)

    if note:
        p_note = doc.add_paragraph(style="Normal")
        p_note.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_note.paragraph_format.first_line_indent = Cm(0)
        p_note.paragraph_format.line_spacing = 1.15
        p_note.paragraph_format.space_before = Pt(3)
        p_note.paragraph_format.space_after = Pt(8)
        add_rich_runs(p_note, clean_inline_math_and_md(note, keep_emphasis=False), size_pt=10.5, base_italic=True, color_hex="000000", link_citations=True)
    else:
        p_sp = doc.add_paragraph(style="Normal")
        p_sp.paragraph_format.first_line_indent = Cm(0)
        p_sp.paragraph_format.space_before = Pt(0)
        p_sp.paragraph_format.space_after = Pt(4)


def add_figure_image(doc: Document, fig_filename: str, fig_id: str, caption: str, width_cm: float = 15.0) -> None:
    img_path = os.path.join(FIG_DIR, fig_filename)
    if not os.path.exists(img_path):
        raise FileNotFoundError(f"Missing figure: {img_path}")
    p_img = doc.add_paragraph(style="Normal")
    p_img.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.first_line_indent = Cm(0)
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    run = p_img.add_run()
    run.add_picture(img_path, width=Cm(width_cm))

    p_cap = doc.add_paragraph(style="Normal")
    p_cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.first_line_indent = Cm(0)
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(10)
    add_rich_runs(p_cap, f"{fig_id}. {caption}", size_pt=12, base_bold=True, base_italic=True, color_hex="000000", link_citations=False)


# ---------------------------------------------------------------------------
# Cover Preservation + Administrative Sections (Sections 1, 2, 3)
# ---------------------------------------------------------------------------

def preserve_author_cover_and_reset_body(doc: Document) -> None:
    """
    Keep body[0..19] (author's Section 1 cover page + its sectPr) and the trailing body <w:sectPr>.
    Update GVHD at run level to 'ThS. Đoàn Minh Trí' and fix any 'Trí Tuê' -> 'Trí Tuệ'.
    """
    body = doc.element.body
    children = list(body)

    # Verify body[19] contains Section 1 sectPr
    if children[19].find(f".//{qn('w:sectPr')}") is None:
        raise RuntimeError("Expected Section 1 sectPr at body[19] of template docx.")

    # Run-level replacement on body[11]: ['GIẢNG VIÊN HƯỚNG DẪN: [', 'Họ', ' ', 'và', ' ', 'tên', ' GVHD]']
    el11 = children[11]
    runs11 = el11.findall(qn("w:r"))
    if len(runs11) >= 2 and "GIẢNG VIÊN HƯỚNG DẪN" in "".join(el11.itertext()):
        t0 = runs11[0].find(qn("w:t"))
        if t0 is not None:
            t0.set(qn("xml:space"), "preserve")
            t0.text = "GIẢNG VIÊN HƯỚNG DẪN: "
        t1 = runs11[1].find(qn("w:t"))
        if t1 is not None:
            t1.set(qn("xml:space"), "preserve")
            t1.text = "ThS. Đoàn Minh Trí"
        for r in runs11[2:]:
            for t in r.findall(qn("w:t")):
                t.text = ""
    else:
        raise RuntimeError("Unexpected structure on cover GVHD paragraph body[11].")

    # Fix any 'Trí Tuê' -> 'Trí Tuệ' inside body[0..19]
    for ch in children[:20]:
        for t in ch.findall(f".//{qn('w:t')}"):
            if t.text and "Trí Tuê" in t.text:
                t.text = t.text.replace("Trí Tuê", "Trí Tuệ")

    # Run-level replacement on body[18]: cover date '...tháng…năm 2026' -> 'tháng 12 năm 2026'
    el18 = children[18]
    runs18 = el18.findall(qn("w:r"))
    if len(runs18) >= 16 and "Minh" in "".join(el18.itertext()) and "2026" in "".join(el18.itertext()):
        t9 = runs18[9].find(qn("w:t"))
        if t9 is not None:
            t9.set(qn("xml:space"), "preserve")
            t9.text = " "
        t10 = runs18[10].find(qn("w:t"))
        if t10 is not None:
            t10.text = ""
        t12 = runs18[12].find(qn("w:t"))
        if t12 is not None:
            t12.set(qn("xml:space"), "preserve")
            t12.text = " 12 "
        cover_date = "".join(t.text or "" for t in el18.findall(f".//{qn('w:t')}"))
        if cover_date != "Thành phố Hồ Chí Minh, tháng 12 năm 2026":
            raise RuntimeError(f"Unexpected cover date after run edit: {cover_date!r}")
    else:
        raise RuntimeError("Unexpected structure on cover date paragraph body[18].")

    # Remove all body elements from index 20 onward EXCEPT the trailing w:sectPr
    for ch in children[20:]:
        if ch.tag != qn("w:sectPr"):
            body.remove(ch)

    # Ensure trailing section (which becomes Section 2) has A4 & no page numbers
    clear_footer(doc.sections[0])
    setup_a4_margins(doc.sections[1])
    set_section_page_numbering(doc.sections[1], fmt=None)


def add_secondary_cover_page(doc: Document) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl, val="double", sz="12", color="000000")
    set_row_cant_split(tbl.rows[0])
    set_row_min_height(tbl.rows[0], 23.5)

    cell = tbl.cell(0, 0)
    cell.width = Cm(15.5)
    set_cell_white(cell)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
    set_cell_margins(cell, top_dxa=300, bottom_dxa=300, left_dxa=240, right_dxa=240)

    def cp(txt: str, size_pt: int, bold=False, italic=False, before=0, after=4):
        p = cell.paragraphs[0] if (len(cell.paragraphs) == 1 and not cell.paragraphs[0].text) else cell.add_paragraph()
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        r = p.add_run(txt)
        set_run_font(r, size_pt=size_pt, bold=bold, italic=italic, color_hex="000000")

    cp("TRƯỜNG ĐẠI HỌC CÔNG NGHỆ KỸ THUẬT TP. HỒ CHÍ MINH", 13, bold=True, after=2)
    cp("KHOA CÔNG NGHỆ THÔNG TIN", 14, bold=True, after=6)
    cp("***************", 12, bold=True, after=36)
    cp("TIỂU LUẬN CHUYÊN NGÀNH", 16, bold=True, before=16, after=26)
    cp("KIẾN TRÚC BỘ NHỚ KÉP (DUAL-MEMORY) TÍCH HỢP RETRIEVAL GATING CHO AI AGENT", 16, bold=True, after=44)
    cp("GIẢNG VIÊN HƯỚNG DẪN: ThS. Đoàn Minh Trí", 13, bold=True, before=28, after=12)
    cp("SINH VIÊN THỰC HIỆN: Phạm Quốc Long — MSSV: 22110366", 13, bold=False, after=6)
    cp("Chuyên ngành: Trí Tuệ Nhân Tạo", 13, bold=False, after=44)
    cp("Thành phố Hồ Chí Minh, tháng 12 năm 2026", 13, italic=True, before=64, after=0)


def add_review_sheet(doc: Document, role_upper: str, role_title: str, supervisor_name: str) -> None:
    hdr_tbl = doc.add_table(rows=1, cols=2)
    hdr_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr_tbl.autofit = False
    set_table_borders(hdr_tbl, val="none", sz="0", color="FFFFFF")
    c_l, c_r = hdr_tbl.cell(0, 0), hdr_tbl.cell(0, 1)
    c_l.width, c_r.width = Cm(6.5), Cm(9.0)
    for c, lines in [
        (c_l, ["ĐH CÔNG NGHỆ KỸ THUẬT TP. HCM", "KHOA CÔNG NGHỆ THÔNG TIN", "*******"]),
        (c_r, ["CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", "Độc lập – Tự do – Hạnh phúc", "*******"]),
    ]:
        set_cell_white(c)
        for idx, line in enumerate(lines):
            p = c.paragraphs[0] if idx == 0 else c.add_paragraph()
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(line)
            set_run_font(r, size_pt=12, bold=(idx != 1 or c == c_r), color_hex="000000")

    add_p(doc, f"PHIẾU NHẬN XÉT CỦA {role_upper}", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent_cm=0, size_pt=14, space_after=10)
    add_p(doc, "**Họ và tên Sinh viên:** Phạm Quốc Long          **MSSV:** 22110366", indent_cm=0, size_pt=13, space_after=4)
    add_p(doc, "**Chuyên ngành:** Trí Tuệ Nhân Tạo", indent_cm=0, size_pt=13, space_after=4)
    add_p(doc, "**Tên đề tài:** Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent", indent_cm=0, size_pt=13, space_after=4)
    add_p(doc, f"**Họ và tên {role_title}:** {supervisor_name}", indent_cm=0, size_pt=13, space_after=10)
    add_p(doc, "**NHẬN XÉT**", indent_cm=0, size_pt=13, space_after=6)

    dots = "." * 105
    items = [
        ("1. **Về nội dung đề tài & khối lượng thực hiện:**", 3),
        ("2. **Ưu điểm:**", 2),
        ("3. **Khuyết điểm:**", 2),
        ("4. **Đề nghị cho bảo vệ hay không?** " + "." * 55, 0),
        ("5. **Đánh giá loại:** " + "." * 75, 0),
        ("6. **Điểm:** " + "." * 82, 0),
    ]
    for label, n_dots in items:
        add_p(doc, label, indent_cm=0, size_pt=13, space_after=3)
        for _ in range(n_dots):
            add_p(doc, dots, indent_cm=0, size_pt=12, space_after=3)

    add_p(doc, "Tp. Hồ Chí Minh, ngày ... tháng ... năm 2026", italic=True, align=WD_ALIGN_PARAGRAPH.RIGHT, indent_cm=0, size_pt=12, space_after=2)
    add_p(doc, role_title, bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT, indent_cm=0, size_pt=13, space_after=2)
    add_p(doc, "(Ký và ghi rõ họ tên)", italic=True, align=WD_ALIGN_PARAGRAPH.RIGHT, indent_cm=0, size_pt=12, space_after=4)


def build_section_2_admin_sheets(doc: Document) -> None:
    add_secondary_cover_page(doc)
    doc.add_page_break()
    add_review_sheet(doc, "GIÁO VIÊN HƯỚNG DẪN", "Giáo viên hướng dẫn", "ThS. Đoàn Minh Trí")
    doc.add_page_break()
    add_review_sheet(doc, "GIÁO VIÊN PHẢN BIỆN", "Giáo viên phản biện", "........................................")


def build_section_3_front_matter(doc: Document, all_tables: Dict) -> None:
    sec3 = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_a4_margins(sec3)
    set_section_page_numbering(sec3, fmt="lowerRoman", start=1)

    # 1. Lời cảm ơn (mộc mạc, chân thành, 10-12 dòng)
    add_h1(doc, "LỜI CẢM ƠN", page_break_before=False)
    add_p(doc, "Trong thời gian thực hiện Tiểu luận Chuyên ngành với đề tài “Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent”, em đã có dịp hệ thống lại kiến thức nền tảng và trực tiếp giải quyết nhiều bài toán kỹ thuật phát sinh khi triển khai thực nghiệm trên dữ liệu hội thoại dài hạn.")
    add_p(doc, "Trước hết, em xin gửi lời cảm ơn chân thành đến **ThS. Đoàn Minh Trí**, giảng viên hướng dẫn trực tiếp của em. Những góp ý thẳng thắn của Thầy về rủi ro độ trễ của Tầng 2, yêu cầu tách bạch chi phí token và kỷ luật đối chứng số liệu đã giúp em nhận ra nhiều lỗ hổng thiết kế ban đầu để sửa chữa kịp thời.")
    add_p(doc, "Em xin cảm ơn quý Thầy Cô Khoa Công nghệ Thông tin, Trường Đại học Công nghệ Kỹ thuật TP. Hồ Chí Minh đã giảng dạy và truyền đạt những kiến thức chuyên ngành Trí tuệ Nhân tạo làm nền tảng cho báo cáo này. Sau cùng, em cảm ơn gia đình và bạn bè đã luôn động viên trong suốt học kỳ qua.")
    add_p(doc, "Do giới hạn về thời gian và năng lực phần cứng cá nhân, báo cáo khó tránh khỏi thiếu sót ở phần thực nghiệm mở rộng. Em rất mong nhận được nhận xét từ quý Thầy Cô để tiếp tục hoàn thiện đề tài trong giai đoạn tiếp theo.")

    # 2. Đề cương TLCN
    add_h1(doc, "ĐỀ CƯƠNG TIỂU LUẬN CHUYÊN NGÀNH")
    for line in [
        "**Trường:** Đại học Công nghệ Kỹ thuật TP. Hồ Chí Minh — **Khoa:** Công nghệ Thông tin",
        "**Giảng viên hướng dẫn:** ThS. Đoàn Minh Trí",
        "**Sinh viên thực hiện:** Phạm Quốc Long          **MSSV:** 22110366",
        "**Chuyên ngành:** Trí Tuệ Nhân Tạo",
        "**Thời gian thực hiện:** Học kỳ 1, Năm học 2026 – 2027 (09/2026 – 12/2026)",
        "**Tên đề tài:** *Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent*",
        "**Hình thức thực hiện:** Cá nhân (01 sinh viên).",
    ]:
        add_p(doc, line, indent_cm=0, size_pt=13, space_after=4)

    add_h3(doc, "Nội dung thực hiện")
    for line in [
        "**1. Lý thuyết:**",
        "• Khảo sát Thuyết Hệ thống Học tập Bổ sung (CLS), phân tách Episodic Memory và Semantic Memory.",
        "• Khảo sát chu trình Write–Manage–Read trong bộ nhớ dài hạn của tác tử AI (HEMA, CraniMem, FluxMem, Microsoft Research).",
        "• Nghiên cứu các hướng truy xuất thích ứng (Self-RAG, FLARE, Adaptive-RAG), phân tầng Cascade (FrugalGPT), định lượng độ bất định, ảo ảnh điểm số (The Magnitude Mirage) và cơ chế cắt ngữ cảnh hậu truy xuất (Adaptive-k, SmartSearch, TIGRAG, Nucleus Sampling).",
        "• Xây dựng Bảng truy vết cơ sở khoa học cho toàn bộ quyết định thiết kế.",
        "**2. Thực hành:**",
        "• Hiện thực hóa Kiến trúc V3 (episodic_memory.py, semantic_memory.py, retrieval_gating.py, dual_memory_agent.py, qa_evaluator.py) kèm 39 kiểm thử đơn vị độc lập.",
        "• Hiệu chuẩn tham số trên tập Dev cô lập (182 câu LoCoMo) và đóng băng trước khi đánh giá.",
        "• Đánh giá đối chứng công bằng (C1–C6) trên Lát cắt 1 (1.782 câu) và Lát cắt 2 OOD (400 câu), áp dụng Cluster Bootstrap, Paired Exact McNemar và kiểm tra thủ công LLM Judge.",
        "• Thực hiện chuỗi thí nghiệm chẩn đoán hậu truy xuất (B1, B1.5, B2) trên Dev và lượt kiểm chứng đơn lần đóng băng (C9) trên Lát cắt 1.",
    ]:
        add_p(doc, line, indent_cm=0.4, size_pt=12.5, space_after=3)

    add_h3(doc, "Kế hoạch thực hiện")
    kh_hdr = ["Giai đoạn", "Mốc thời gian", "Nội dung công việc thực tế", "Sản phẩm / Trạng thái"]
    kh_rows = [
        ["**Giai đoạn 1**", "Tuần 1 – Tuần 4 (09/2026)", "Khảo sát tài liệu toàn văn, thiết lập chuẩn mực nghiên cứu, thiết kế Kiến trúc V3, cài đặt các module lõi và 39/39 kiểm thử đơn vị.", "Kiến trúc V3, mã nguồn lõi, Bảng truy vết cơ sở"],
        ["**Giai đoạn 2**", "16/10 – 24/10/2026", "Hiệu chuẩn lưới tham số trên tập Dev (182 câu), xử lý sự cố ô nhiễm kho vector (`eval_mode`), chuẩn hóa ngôn ngữ (*Language Priming Confounder*), hoàn tất Benchmark Giai đoạn B.", "Bộ tham số F2 đóng băng, Kiểm tra thủ công Giai đoạn B (20/20)"],
        ["**Giai đoạn 3**", "25/10 – 27/10/2026", "Chạy thực nghiệm chính thức Lát cắt 1 (`C1–C6`, N = 1.782) và Lát cắt 2 OOD (`C1–C6`, N = 400), xử lý sự cố *Silent Fallback* ở Tầng 2, hiệu chuẩn K_min = 3, dừng nhánh C7-Jev.", "Bảng tổng hợp kết quả Lát cắt 1 & 2, Kiểm tra thủ công Giai đoạn C (19/20)"],
        ["**Giai đoạn 4**", "28/10/2026", "Kiểm chứng toàn văn bổ sung (*Lost in the Middle*, *Self-RAG*, *FLARE*, *Adaptive-RAG*) và hoàn thiện bản thảo sơ bộ vòng 1.", "Bản thảo báo cáo vòng 1"],
        ["**Giai đoạn 5**", "17/11 – 18/11/2026", "Đọc toàn văn *TIGRAG* và *Nucleus Sampling*, kiểm toán lỗi *Double-Truncation*, thực thi chuỗi thí nghiệm Dev (`B1`, `B1.5`, `B2`) và lượt kiểm chứng Test `C9` (K_min = 6, N = 20).", "Log thô & summary `B1`, `B1.5`, `B2`, `C9`; Bảng truy vết 43 dòng"],
        ["**Giai đoạn 6**", "12/2026", "Kiểm toán toàn diện số liệu/trích dẫn và hoàn thiện báo cáo Tiểu luận Chuyên ngành chuẩn Khoa CNTT – HCMUTE.", "Báo cáo Tiểu luận Chuyên ngành hoàn thiện"],
    ]
    add_white_table(doc, None, None, kh_hdr, kh_rows, col_widths_cm=[2.6, 2.9, 6.2, 3.8], font_size_pt=10.5)

    # 3. Mục lục tự động
    add_h1(doc, "MỤC LỤC")
    p_toc = doc.add_paragraph(style="Normal")
    p_toc.paragraph_format.first_line_indent = Cm(0)
    p_toc.paragraph_format.space_after = Pt(10)
    add_toc_field(p_toc)

    t01_lines = read_text("01_phan_hanh_chinh_va_mo_dau.md").splitlines()

    # 4. Danh mục hình ảnh (đủ 5 hình)
    add_h1(doc, "DANH MỤC HÌNH ẢNH")
    fig_list = [
        ("Hình 2.1", "Sơ đồ tổng thể Kiến trúc Dual-Memory tích hợp Retrieval Gating V3 (Write-Path & Read-Path)"),
        ("Hình 2.2", "Lưu đồ phân định ba miền rủi ro và nhánh xử lý vùng điểm thấp (V1 vs V2)"),
        ("Hình 4.1", "Đường biên Pareto (Bootstrap QA Accuracy vs Prompt Tokens và Total Tokens) trên Lát cắt 1 (N = 1.782)"),
        ("Hình 4.2", "Đường cong đánh đổi trên tập Dev (N = 182): B1.5 (Adaptive-k + Floor) đối chiếu B2 (Cumulative Threshold)"),
        ("Hình 4.3", "Phân rã QA Accuracy theo nhóm câu hỏi của C2, C5 và C9 trên Lát cắt 1 (N = 1.782)"),
    ]
    for fid, fcap in fig_list:
        add_p(doc, f"**{fid}.** {fcap}.", indent_cm=0, size_pt=12.5, space_after=4)

    # 5. Danh mục bảng biểu (đủ 18 bảng)
    add_h1(doc, "DANH MỤC BẢNG BIỂU")
    ordered_tbl_ids = [
        "Bảng 1.1", "Bảng 2.1",
        "Bảng 3.1", "Bảng 3.2", "Bảng 3.3",
        "Bảng 4.1", "Bảng 4.2", "Bảng 4.3", "Bảng 4.4", "Bảng 4.5",
        "Bảng 4.6", "Bảng 4.7", "Bảng 4.8", "Bảng 4.9", "Bảng 4.10",
        "Bảng 4.11", "Bảng 4.12", "Bảng 4.13",
    ]
    for tid in ordered_tbl_ids:
        cap, _, _, _ = all_tables[tid]
        add_p(doc, f"**{tid}.** {cap}.", indent_cm=0, size_pt=12, space_after=3)

    # 6. Danh mục từ viết tắt (loại dòng KLTN để đảm bảo 0 chữ khóa luận ở Section 1-3)
    add_h1(doc, "DANH MỤC TỪ VIẾT TẮT")
    for i, l in enumerate(t01_lines):
        if l.strip().startswith("| Từ viết tắt |"):
            abbr_hdr, abbr_rows, _ = parse_md_table(t01_lines, i)
            abbr_rows_clean = [r for r in abbr_rows if "KLTN" not in r[0]]
            add_white_table(doc, None, None, abbr_hdr, abbr_rows_clean, col_widths_cm=[2.8, 6.2, 6.5], font_size_pt=11)
            break


# ---------------------------------------------------------------------------
# Section 4: Full Rewritten Technical Student Prose + 18 White Tables + 5 Figs
# ---------------------------------------------------------------------------

def insert_tbl(doc: Document, all_tables: Dict, tid: str, col_widths_cm: Optional[List[float]] = None, font_size_pt: float = 10.0):
    cap, hdr, rows, note = all_tables[tid]
    add_white_table(doc, tid, cap, hdr, rows, note=note, col_widths_cm=col_widths_cm, font_size_pt=font_size_pt)


def build_section_4_body(doc: Document, all_tables: Dict) -> None:
    sec4 = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_a4_margins(sec4)
    set_section_page_numbering(sec4, fmt="decimal", start=1)

    # =========================================================================
    # PHẦN 1: MỞ ĐẦU (Đánh số 1..6)
    # =========================================================================
    add_h1(doc, "PHẦN 1: MỞ ĐẦU", page_break_before=False)

    add_h2(doc, "1. Lý do chọn đề tài")
    add_p(doc, "Các mô hình ngôn ngữ lớn (Large Language Model, viết tắt LLM) cho phép xây dựng tác tử AI có khả năng duy trì hội thoại kéo dài qua hàng trăm lượt tương tác. Khi vận hành hoàn toàn dựa vào cửa sổ ngữ cảnh nội tại, hệ thống gặp hai trở ngại trực tiếp. Trước hết, độ phức tạp tính toán của cơ chế tự chú ý (self-attention) tăng theo bậc hai O(L^2) theo độ dài đầu vào L, dung lượng bộ nhớ KV Cache tăng tuyến tính O(L), tổng chi phí token gửi qua giao diện lập trình ứng dụng (Application Programming Interface, API) tích lũy qua nhiều lượt tăng nhanh và hệ thống buộc phải cắt bỏ (truncate) các lượt cũ khi vượt trần dung lượng. Bên cạnh đó, thực nghiệm của Liu et al. [1] về hiện tượng “Lost in the Middle” cho thấy độ chính xác suy luận giảm mạnh khi thông tin cần tìm nằm ở đoạn giữa một ngữ cảnh dài bị pha loãng bởi nhiều lượt thoại nhiễu.")
    add_p(doc, "Hướng xử lý phổ biến hiện nay là kết hợp LLM với tạo sinh tăng cường truy xuất (Retrieval-Augmented Generation, RAG) trên một kho bộ nhớ ngoài. Khảo sát của Du [2] cho thấy một bộ phận lớn các hệ thống dùng RAG thụ động áp dụng chiến lược luôn truy xuất (Always-Retrieve): bất kể câu hỏi có cần ký ức cá nhân hay không, bộ truy xuất vẫn kéo một lượng cố định đoạn văn bản vào prompt. Cách làm này gây phình ngữ cảnh đối với các câu hỏi xã giao hoặc tri thức phổ quát, đồng thời tạo ra ô nhiễm ngữ cảnh khi các đoạn trùng từ khóa bề mặt nhưng sai lệch ngữ nghĩa làm mô hình tạo sinh phân tâm hoặc sinh sai thông tin.")
    add_p(doc, "Bài toán đặt ra là cần một cơ chế tự động phán đoán trước khi gọi mô hình sinh: lượt nào bắt buộc phải tra cứu bộ nhớ dài hạn, lượt nào nên bỏ qua và lượng ngữ cảnh giữ lại bao nhiêu là vừa đủ. Đây là lý do trực tiếp dẫn đến việc thực hiện đề tài “Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent”.")

    add_h2(doc, "2. Mục tiêu nghiên cứu")
    add_p(doc, "Dựa trên Thuyết Hệ thống Học tập Bổ sung (Complementary Learning Systems, CLS) của McClelland et al. [3] và O’Reilly et al. [4], đề tài hướng tới thiết kế, cài đặt và đánh giá định lượng một mô-đun kiểm soát truy xuất chủ động hai tầng (Retrieval Gating Module) vận hành ở chế độ suy luận thuần túy mà không huấn luyện lại trọng số mô hình. Các mục tiêu cụ thể gồm:")
    add_bullet(doc, "Cài đặt kiến trúc bộ nhớ kép tách bạch giữa kho ký ức sự kiện nguyên bản (Episodic Store) và kho tóm tắt ngữ nghĩa định kỳ (Semantic Store, giữ ở mức tóm tắt theo lô đơn giản để đúng phạm vi Tiểu luận Chuyên ngành).")
    add_bullet(doc, "Thiết kế cơ chế Retrieval Gating hai tầng: Tầng 1 thăm dò song tín hiệu không tốn token LLM để phân định miền tin cậy, kết hợp Trọng tài LLM siêu nhẹ ở Tầng 2 cho các truy vấn mơ hồ hoặc có dấu hiệu ảo ảnh điểm số.")
    add_bullet(doc, "Hiệu chuẩn và đóng băng toàn bộ ngưỡng trên tập phát triển độc lập (Dev set), sau đó đo lường công bằng sự đánh đổi giữa độ chính xác hỏi đáp (QA Accuracy), chi phí token (tính gộp phụ phí gating) và độ trễ trên hai tập kiểm thử độc lập.")
    add_bullet(doc, "Thực hiện chuỗi thí nghiệm chẩn đoán hậu truy xuất trên tập Dev (mở rộng độ sâu pool ứng viên, nâng sàn số đoạn giữ lại và thử nghiệm ngưỡng tích lũy khối lượng điểm số) trước khi kiểm chứng đóng băng một lần duy nhất trên tập Test.")

    add_h2(doc, "3. Câu hỏi nghiên cứu")
    add_p(doc, "Báo cáo tập trung giải quyết bốn câu hỏi nghiên cứu (Research Questions, RQ) sau:")
    add_bullet(doc, "**RQ1 (Hiệu quả chi phí – độ trễ và mức đánh đổi độ chính xác):** Cơ chế Retrieval Gating hai tầng kết hợp cắt ngữ cảnh hậu truy xuất có giảm đáng kể lượng token và độ trễ phản hồi so với các cấu hình Always-Retrieve truyền thống với mức đánh đổi độ chính xác có kiểm soát hay không?")
    add_bullet(doc, "**RQ2 (Giá trị của Tầng 2 và tín hiệu khoảng cách điểm số Δs):** Trên các truy vấn rơi vào vùng điểm tương đồng mơ hồ hoặc nghi ngờ ảo ảnh độ lớn điểm số, việc bổ sung tín hiệu Δs = s_1 - s_5 và Trọng tài LLM Tầng 2 có cải thiện độ chính xác hỏi đáp có ý nghĩa thống kê so với bộ lọc một ngưỡng tĩnh hay không?")
    add_bullet(doc, "**RQ3 (Khả năng tổng quát hóa ngoài phân phối — OOD):** Bộ tham số đóng băng hiệu chuẩn từ tập Dev hội thoại liên tục có duy trì được tỷ lệ điều phối Tầng 2 dưới trần thiết kế (≤ 15%) và bảo toàn lợi thế chi phí khi chuyển sang tập dữ liệu đa phiên rời rạc mà không tinh chỉnh lại hay không?")
    add_bullet(doc, "**RQ4 (Khả năng đóng khoảng cách độ chính xác ở khâu hậu truy xuất):** Việc mở rộng độ sâu pool ứng viên N, nâng sàn số đoạn giữ lại K_min, hoặc thay thế thuật toán cắt bằng ngưỡng tích lũy khối lượng điểm số có giúp đóng kín khoảng cách độ chính xác với Always-Retrieve Top-5 mà vẫn giữ được lợi thế tiết kiệm token cốt lõi hay không?")

    add_h2(doc, "4. Đối tượng và Phạm vi nghiên cứu")
    add_p(doc, "Đối tượng nghiên cứu của đề tài là luồng điều phối đọc (Read-Path Control) trong tác tử AI hội thoại dài hạn sử dụng mô hình nhúng và mô hình ngôn ngữ đóng băng, đánh giá trên bài toán hỏi đáp hội thoại dài. Phạm vi thực hiện được giới hạn chủ động theo bốn ràng buộc sau:")
    add_bullet(doc, "Trọng tâm duy nhất là mô-đun Retrieval Gating và bước cắt ngữ cảnh hậu truy xuất. Tầng Semantic Memory chỉ cài đặt ở mức tóm tắt theo lô kèm suy giảm theo thời gian; các cơ chế hợp nhất tri thức phức tạp hoặc đa tác tử thuộc phần mở rộng sau này.")
    add_bullet(doc, "Không thực hiện huấn luyện lại hay tinh chỉnh (fine-tuning) bất kỳ mô hình nào; toàn bộ quá trình tạo sinh và trọng tài chạy với temperature = 0,0.")
    add_bullet(doc, "Cấu hình mở rộng đồ thị thực thể định kiểu (C7-Jev) đã được thẩm định và dừng triển khai ở giai đoạn thẩm định phương án do phụ thuộc dịch vụ phân loại độc quyền và đòi hỏi tái cấu trúc kho dữ liệu sang đồ thị đa quan hệ, vượt quá khung thời gian cho phép.")
    add_bullet(doc, "Các benchmark chuẩn hiện hành (LoCoMo và LongMemEval Factual) chủ yếu chứa câu hỏi truy vấn sự kiện chi tiết. Vì vậy, thực nghiệm quy mô lớn trên benchmark tập trung đo đạc luồng điều phối Episodic Store, trong khi khả năng định tuyến sang Semantic Store được xác minh qua kiểm thử đơn vị và phép thử có kiểm soát.")

    add_h2(doc, "5. Phương pháp nghiên cứu và Đóng góp chính")
    add_p(doc, "Quy trình thực hiện gồm bốn bước nối tiếp: khảo sát toàn văn tài liệu nền tảng và lập bảng truy vết cơ sở cho từng quyết định thiết kế; cài đặt các mô-đun phần mềm kèm bộ kiểm thử đơn vị độc lập; hiệu chuẩn và khóa cứng tham số trên tập Dev; cuối cùng là đánh giá đối chứng công bằng bằng Cluster Bootstrap (B = 1.000), Paired Exact McNemar và đối soát thủ công bộ chấm điểm tự động.")
    add_p(doc, "Ba đóng góp chính của báo cáo được tổng kết rõ nét về cả mặt đạt được lẫn giới hạn. Thứ nhất, đề tài hiện thực hóa trọn vẹn kiến trúc Dual-Memory tích hợp Retrieval Gating hai tầng vận hành không cần huấn luyện lại. Thứ hai, thực nghiệm đối đầu trên hai lát cắt độc lập (1.782 câu In-Domain và 400 câu OOD) chứng minh cấu hình đề xuất C5/C6 đạt hiệu suất độ chính xác trên mỗi 100 prompt tokens cao nhất toàn hệ thống và vượt trội ngưỡng đơn C4 trên vùng Tầng 2 (C5-v2 đạt p = 0,00001 trên cả toàn bộ N = 210 câu lẫn nhánh N = 198 câu truy xuất; bản tiền nhiệm C5-v1 đạt p = 0,02263). Lưu ý kiểm toán mã nguồn cho thấy bước cắt hậu truy xuất ở C5/C6 bị ảnh hưởng bởi lỗi cắt hai lần (Double-Truncation) nên thực tế đưa về cố định 3 đoạn trích; hiệu ứng của cắt thích ứng một lượt (single-pass Adaptive-k) được tách kiểm chứng sạch trong chuỗi Dev B1/B1.5/B2 và Test C9. Thứ ba, chuỗi chẩn đoán B1/B1.5/B2 cùng phép thử C9 chỉ ra rằng ngưỡng tích lũy khối lượng điểm số không vượt trội việc tăng sàn K_min trên phân bố cosine phẳng, còn việc nâng sàn lên K_min = 6 ở C9 tuy đóng kín khoảng cách độ chính xác với Always-Retrieve Top-5 nhưng làm mất lợi thế tiết kiệm token ban đầu.")

    add_h2(doc, "6. Bố cục báo cáo")
    add_p(doc, "Ngoài phần hành chính đầu bài, Tài liệu tham khảo và Phụ lục, báo cáo được tổ chức thành ba phần chính. Phần 1 trình bày lý do, mục tiêu, bốn câu hỏi nghiên cứu và phạm vi đề tài. Phần 2 gồm bốn chương: Chương 1 tổng quan cơ sở lý thuyết và khoảng trống nghiên cứu; Chương 2 chi tiết thiết kế Kiến trúc V3; Chương 3 trình bày dữ liệu, cấu hình đối chứng và kiểm soát chất lượng thực nghiệm; Chương 4 báo cáo kết quả, kiểm định thống kê và phân tích ca lỗi. Phần 3 tổng kết lời giải cho RQ1–RQ4, nêu rõ các giới hạn và định hướng phát triển tiếp theo.")

    # =========================================================================
    # PHẦN 2: NỘI DUNG -> CHƯƠNG 1
    # =========================================================================
    add_h1(doc, "PHẦN 2: NỘI DUNG")
    add_h1(doc, "CHƯƠNG 1. CƠ SỞ LÝ THUYẾT VÀ TỔNG QUAN NGHIÊN CỨU", page_break_before=False)

    add_h2(doc, "1.1. Thuyết Hệ thống Học tập Bổ sung (CLS Theory)")
    add_p(doc, "Bài toán duy trì bộ nhớ dài hạn cho tác tử AI bắt nguồn từ nghịch lý ổn định–dẻo (Stability–Plasticity Dilemma) trong mạng nơ-ron. McClelland et al. [3] và O’Reilly et al. [4] chỉ ra rằng một hệ thống học đơn khối dùng chung biểu diễn phân bố không thể vừa ghi nhớ tức thời các sự kiện mới riêng lẻ vừa giữ nguyên tri thức tổng quát cũ. Khi liên tục cập nhật dữ liệu mới lên cùng tập trọng số, hệ thống sẽ bị quên thảm họa (catastrophic forgetting), làm phá hủy các mẫu tri thức đã tích lũy.")
    add_p(doc, "Thuyết Hệ thống Học tập Bổ sung (CLS) [3], [4] giải quyết nghịch lý trên bằng cách chia bộ nhớ thành hai cơ chế tương tác bổ trợ. Hải mã (Hippocampus) đóng vai trò hệ thống học nhanh, lưu vết trải nghiệm rời rạc thông qua biểu diễn thưa; cơ chế phân tách mẫu tại Dentate Gyrus giúp biến đổi đầu vào gần nhau thành mã trực giao ít chồng lấn, còn mạng hồi quy CA3/CA1 hỗ trợ hoàn thiện mẫu khi truy hồi. Ngược lại, Vỏ não mới (Neocortex) học chậm qua biểu diễn phân bố chồng lấn để rút trích cấu trúc ngữ nghĩa dài hạn. Trong trạng thái nghỉ, Hải mã phát lại các trải nghiệm gần đây sang Vỏ não mới theo từng lô xen kẽ tri thức cũ, đồng thời nhịp sóng Theta điều phối chuyển mạch giữa pha Ghi và pha Đọc [4]. Ánh xạ nguyên lý này sang AI Agent cho phép tách bạch Episodic Store (lưu nguyên bản chi tiết) khỏi Semantic Store (tóm tắt định kỳ), kết hợp cổng điều phối ở pha Đọc.")

    add_h2(doc, "1.2. Bộ nhớ dài hạn cho AI Agent và Chu trình Write–Manage–Read")
    add_p(doc, "Khảo sát của Du [2] chuẩn hóa vòng đời bộ nhớ tác tử thành chu trình khép kín Write–Manage–Read (Ghi – Quản trị – Đọc). Ở pha Ghi, lượt hội thoại thô được mã hóa kèm siêu dữ liệu; pha Quản trị đảm nhận tổ chức, nén hoặc loại bỏ dữ liệu cũ; pha Đọc quyết định thời điểm và phương thức nạp ký ức vào bộ nhớ làm việc của LLM. Du [2] cũng lưu ý rằng cơ chế RAG thụ động luôn tìm kiếm ở mọi lượt làm phình prompt, gây nhiễu ngữ cảnh và khiến các độ đo truy xuất truyền thống như Recall@K không phản ánh đúng chất lượng trả lời cuối.")
    add_p(doc, "Nhiều kiến trúc bộ nhớ gần đây đã khai thác chu trình này theo các hướng khác nhau. HEMA [5] tách ngữ cảnh thành Compact Memory (có tóm tắt bậc hai Summary-of-Summaries mỗi 100 lượt) và Vector Memory dựa trên FAISS kèm ngưỡng ngân sách dưới 3.500 tokens, giảm 34% độ trễ truy xuất với tổn thất recall dưới 2 điểm phần trăm nhưng vẫn luôn truy xuất ở mọi lượt. CraniMem [6] bổ sung RAS Filter dựa trên độ tương đồng cosine giữa thông điệp vào và mục tiêu tác tử để chặn nhiễu ở chiều ghi, song chưa giải quyết bài toán kiểm soát ở chiều đọc và chỉ kiểm chứng trên 100 mẫu HotpotQA. Đáng chú ý, thực nghiệm của Kerestecioglu et al. [7] (Microsoft Research) chứng minh rằng gộp cụm tóm tắt quá mức (aggressive summarization consolidation) phá hủy chi tiết thực thể, làm độ chính xác QA giảm từ khoảng ~77% xuống ~48%, trong khi khử trùng lặp có kiểm soát lại an toàn hơn. Đây là cơ sở trực tiếp để đề tài giữ Semantic Memory ở mức tóm tắt theo lô đơn giản. Ngoài ra, FluxMem [8] đề xuất bộ lọc Beta Mixture Model kèm giữ tối thiểu m_min = 1, nhưng cần dữ liệu gán nhãn ngoại tuyến để huấn luyện bộ chọn MLP.")

    add_h2(doc, "1.3. Truy xuất thích ứng, Phân tầng chi phí, Hiệu chuẩn độ bất định và Cắt ngữ cảnh")
    add_h3(doc, "1.3.1. Nhóm truy xuất thích ứng và chủ động (Adaptive & Active Retrieval)")
    add_p(doc, "Self-RAG [9] huấn luyện LLM tự sinh các token phản ánh như [Retrieve], [IsREL] hay [IsSUP] để chủ động gọi truy xuất và tự kiểm chứng, nhưng đòi hỏi tinh chỉnh có giám sát toàn bộ trọng số mô hình. FLARE [10] can thiệp ở bước giải mã khi xác suất token dự đoán xuống thấp hơn ngưỡng cho phép; cơ chế này cần quyền truy cập phân bố logprob vốn thường bị khóa trên các API thương mại và dễ gây bùng nổ độ trễ. Adaptive-RAG [11] định tuyến câu hỏi theo ba mức độ phức tạp qua bộ phân loại nơ-ron T5/RoBERTa được huấn luyện riêng, đồng thời bỏ qua tín hiệu hình học từ kho vector. Do ràng buộc không tinh chỉnh mô hình trong đề tài, các hướng này chỉ đóng vai trò đối sánh học thuật.")

    add_h3(doc, "1.3.2. Nhóm phân tầng Cascade, Hiệu chuẩn ngưỡng và Định lượng độ bất định (UQ)")
    add_p(doc, "FrugalGPT [12] chứng minh mô hình sắp xếp tầng xử lý từ bộ lọc chi phí thấp đến LLM chi phí cao giúp giảm tới 98,3% chi phí trên tập HEADLINES mà vẫn giữ chất lượng tương đương. Badshah et al. [13] xây dựng khung ba chế độ (trả lời từ tham số nội tại, truy xuất bổ sung hoặc từ chối) với hai ngưỡng hiệu chuẩn đồng thời dựa trên khoảng tin cậy Clopper–Pearson nhằm kiểm soát tỷ lệ phát hiện sai. Ở góc độ chi phí thăm dò, Sah et al. [14] cảnh báo việc đưa thêm văn bản vào prompt đánh giá độ bất định làm tăng thêm +28,2% tổng lượng token tiêu thụ, đồng thời nhấn mạnh quy tắc chốt ngưỡng trên Dev trước khi chạm tập Test. Lin et al. [15] hệ thống hóa mối quan hệ hai chiều giữa định tuyến và bộ nhớ. Loghmani [16] cùng Roychowdhury et al. [17] chỉ ra phân bố điểm cosine bị nén rất hẹp tùy theo mô hình nhúng và miền dữ liệu, do đó phải quét ngưỡng thực nghiệm trên Dev thay vì đặt ngưỡng cố định cảm tính.")

    add_h3(doc, "1.3.3. Nhóm chống ảo ảnh điểm số và Cắt ngữ cảnh hậu truy xuất")
    add_p(doc, "Holdcroft et al. [18] phân tích 11 kiến trúc truy xuất trên 28 bộ dữ liệu và phát hiện hiện tượng “The Magnitude Mirage”: độ đo cực đại s_1 bị sụp đổ năng lực phân biệt xuống gần ngẫu nhiên (AUROC ≈ 0,52–0,58) ở các câu hỏi suy luận logic hoặc thời gian do trùng lặp từ khóa bề mặt; hiệu số giữa hai hạng điểm số (Score Gap) trở thành tín hiệu chi phí 0 để phát hiện vùng điểm phẳng giả tạo. Ở khâu cắt ngữ cảnh, Adaptive-k [19] đề xuất tìm bước sụt giảm bậc một lớn nhất k* = argmax(s_i - s_{i+1}) trong một lượt quét, nhưng trên tập ứng viên hẹp K = 5 dễ dẫn tới cắt quá tay. SmartSearch [20] lại cho thấy đường ống luôn truy xuất kết hợp tái xếp hạng và ngưỡng cắt tỷ lệ τ = α·s_1 đạt hiệu năng rất cao trên LoCoMo và LongMemEval-S.")
    add_p(doc, "Ở một hướng tiếp cận khác, TIGRAG [21] áp dụng ngưỡng tích lũy khối lượng điểm số th_ρ (công thức Eq 3.9, đỉnh hiệu năng tại th_ρ = 0,80), bắt nguồn về mặt ý tưởng từ Nucleus Sampling [22] của Holtzman et al. Tuy vậy, cần phân biệt hai khác biệt bối cảnh cốt tử: Nucleus Sampling cắt trên phân phối xác suất chuẩn hóa khi giải mã từng token, còn TIGRAG tính điểm từ BM25 kết hợp Personalized PageRank trên đồ thị tri thức để lọc pool ứng viên trước khi tái xếp hạng và bước cuối vẫn cắt cố định top-5. Vì vậy, việc đưa công thức ngưỡng tích lũy vào cắt trực tiếp trên điểm cosine của bước cuối là một giả thuyết cần kiểm chứng thực nghiệm riêng.")

    add_h2(doc, "1.4. Khoảng trống nghiên cứu và Định vị đề tài")
    add_p(doc, "Đối chiếu ba nhóm công trình trên cho thấy ba khoảng trống rõ ràng đối với bài toán tác tử AI vận hành qua mô hình đóng băng. Thứ nhất, các phương pháp thích ứng như Self-RAG, FLARE hay Adaptive-RAG [9]–[11] đều yêu cầu fine-tune, logprob hoặc bộ phân loại huấn luyện riêng. Thứ hai, các bộ nhớ tác tử như HEMA [5] hay SmartSearch [20] vẫn truy xuất ở mọi lượt, chưa tích hợp tầng lọc hai bậc gắn bảo vệ chống ảo ảnh điểm số [18]. Thứ ba, chưa có đánh giá định lượng trực tiếp giữa cắt theo khoảng cách điểm Adaptive-k [19] (cùng sàn K_min) và ngưỡng tích lũy TIGRAG [21] trên nền điểm cosine phẳng của bộ nhớ hội thoại dài hạn. Bảng 1.1 đối chiếu chi tiết đề tài với các công trình tiêu biểu.")
    insert_tbl(doc, all_tables, "Bảng 1.1", col_widths_cm=[2.6, 1.7, 1.7, 1.8, 1.8, 1.8, 2.0, 2.1], font_size_pt=9.5)

    # =========================================================================
    # CHƯƠNG 2
    # =========================================================================
    add_h1(doc, "CHƯƠNG 2. THIẾT KẾ KIẾN TRÚC DUAL-MEMORY VÀ CƠ CHẾ RETRIEVAL GATING V3")

    add_h2(doc, "2.1. Tổng quan Kiến trúc V3")
    add_p(doc, "Kiến trúc V3 được thiết kế theo chu trình Write–Manage–Read [2] trên nền nguyên lý CLS [3], [4], tách biệt hoàn toàn Đường Ghi (Write-Path) và Đường Đọc (Read-Path) qua bốn tệp mã nguồn cốt lõi là episodic_memory.py, semantic_memory.py, retrieval_gating.py và dual_memory_agent.py. Đường Ghi tiếp nhận các lượt hội thoại mới vào Episodic Store và định kỳ cô đọng theo lô sang Semantic Store. Đường Đọc đóng vai trò cổng kiểm soát truy xuất hai tầng theo nguyên lý Cascade [12]: Tầng 1 lọc nhanh không tốn token LLM dựa trên song tín hiệu độ tương đồng và độ chênh lệch điểm [13], [18]; Tầng 2 kích hoạt trọng tài LLM siêu nhẹ [23] đối với các ca mơ hồ trước khi đi qua bước cắt ngữ cảnh, ghép prompt tối đa 3.500 tokens và sinh câu trả lời. Cấu trúc tổng thể của hệ thống được minh họa trong Hình 2.1.")
    add_figure_image(doc, "fig_2_1_architecture_v3.png", "Hình 2.1", "Sơ đồ tổng thể Kiến trúc Dual-Memory tích hợp Retrieval Gating V3 (Write-Path & Read-Path)")

    add_h2(doc, "2.2. Đường Ghi (Write-Path): Episodic Store và Semantic Store rút gọn")
    add_h3(doc, "2.2.1. Kho ký ức sự kiện (Episodic Store)")
    add_p(doc, "Episodic Store tương ứng vùng Hải mã [3], [4], lưu giữ nguyên văn từng lượt tương tác để không làm thất lạc con số, tên riêng và mốc thời gian. Mỗi lượt thoại được đóng gói thành một EpisodicTrace có định danh bất biến tạo từ session_id, turn_id và role, đi kèm dấu thời gian chuẩn ISO 8601. Nội dung được nhúng thành vector 384 chiều chuẩn hóa L2 bằng mô hình all-MiniLM-L6-v2 và lưu trên ChromaDB với không gian khoảng cách cosine. Ngoài ra, mô-đun hỗ trợ hàm prune_before_timestamp(cutoff_iso) để dọn dữ liệu cũ theo mốc thời gian; do chưa có tài liệu chuẩn hóa ngưỡng cắt ISO trong hội thoại dài, chính sách dọn này được gắn nhãn heuristic tạm thời từ nguồn gián tiếp [5], [7] và chưa đưa vào đánh giá ablation chính thức.")

    add_h3(doc, "2.2.2. Kho ký ức ngữ nghĩa rút gọn (Semantic Store)")
    add_p(doc, "Rút kinh nghiệm từ cảnh báo phá hủy chi tiết của Kerestecioglu et al. [7] và giữ đúng phạm vi Tiểu luận Chuyên ngành, Semantic Store (semantic_memory.py) chỉ cài đặt ba cơ chế đơn giản. Cứ mỗi batch_size = 10 lượt hội thoại mới, hệ thống tóm tắt thành một đơn vị SemanticGist; khi tích lũy đủ sos_threshold = 4 bản tóm tắt, hệ thống tổng hợp thành một bản tóm tắt bậc hai (Summary-of-Summaries) theo gợi ý chống trôi ngữ nghĩa của HEMA [5]. Ở chế độ hội thoại sống (eval_mode = False), mỗi lần được truy xuất, trọng số tươi mới của gist được cộng thêm boost_on_access = 0,20 (trần 1,0); khi chạy benchmark (eval_mode = True), toàn bộ thao tác ghi và cộng trọng số bị khóa cứng nhằm chống rò rỉ dữ liệu. Theo thời gian trôi qua Δt, trọng số duy trì suy giảm theo công thức (2.1):")
    add_equation(doc, "w(t) = w_0 · e^(-λ · Δt)", "(2.1)")
    add_p(doc, "Trong đó:", bold=True, indent_cm=0, space_after=3)
    add_bullet(doc, "w_0 ∈ [0, 1] là trọng số ban đầu của bản tóm tắt tại thời điểm khởi tạo hoặc lần củng cố gần nhất;")
    add_bullet(doc, "Δt là khoảng thời gian tính từ lần truy xuất gần nhất đến thời điểm hiện tại t;")
    add_bullet(doc, "λ là hệ số suy giảm (mặc định λ = 0,05); những bản ghi có w(t) < prune_threshold (mặc định 0,15) sẽ bị loại bỏ. Các tham số 0,05 và 0,15 được gắn nhãn heuristic tạm thời [5], [7].")

    add_h2(doc, "2.3. Đường Đọc (Read-Path): Retrieval Gating hai tầng")
    add_h3(doc, "2.3.1. Bước B1: Thăm dò nhanh song tín hiệu (Zero-Cost Dual Probe)")
    add_p(doc, "Khi nhận truy vấn q, hệ thống nhúng thành vector e(q) và truy tìm top K_probe = 5 ứng viên gần nhất trong Episodic Store (RetrievalGatingConfig.k_probe = 5 khóa cứng). Độ tương đồng cosine của ứng viên thứ i được tính theo công thức (2.2) và tín hiệu khoảng cách suy giảm Score Gap [18] được tính theo công thức (2.3):")
    add_equation(doc, "s_i = (e(q) · e(d_i)) / (||e(q)||_2 · ||e(d_i)||_2),   s_1 ≥ s_2 ≥ ... ≥ s_5", "(2.2)")
    add_equation(doc, "Δs = s_1 - s_5", "(2.3)")
    add_p(doc, "Trong đó:", bold=True, indent_cm=0, space_after=3)
    add_bullet(doc, "e(q), e(d_i) ∈ ℝ^384 lần lượt là vector nhúng của câu hỏi hiện tại và đoạn ký ức xếp hạng thứ i;")
    add_bullet(doc, "s_1 là độ tương đồng lớn nhất, còn s_5 là điểm tương đồng của đoạn thứ 5 trong cửa sổ thăm dò (hoặc đoạn cuối cùng nếu kho có ít hơn 5 đoạn). Bước B1 tiêu tốn 0 token LLM và mất khoảng 5–25 ms.")

    add_h3(doc, "2.3.2. Bước B2: Bộ phân định ba miền rủi ro và bảo vệ chống Mirage")
    add_p(doc, "Kế thừa khung định tuyến ba chế độ [13] và quy trình quét ngưỡng trên tập Dev [16], [17], bộ phân định dùng ba tham số (τ_low, τ_high, δ_margin) để chia truy vấn vào bốn trạng thái minh họa ở Hình 2.2. Nếu s_1 ≥ τ_high và Δs ≥ δ_margin, truy vấn vào miền HIGH_CONFIDENCE để truy xuất thẳng Episodic Store ở Tầng 1. Nếu s_1 ≥ τ_high nhưng Δs < δ_margin, phân bố điểm top-5 phẳng bất thường báo hiệu nguy cơ Magnitude Mirage [18], nên truy vấn bị giáng cấp (MIRAGE_DOWNGRADE) xuống Tầng 2. Khi τ_low < s_1 < τ_high, hệ thống xếp vào vùng mơ hồ AMBIGUOUS_FALLBACK để Tầng 2 phân xử. Cuối cùng, nếu s_1 ≤ τ_low, truy vấn rơi vào miền LOW_CONFIDENCE (xử lý theo V1 hoặc V2 ở Mục 2.4).")
    add_figure_image(doc, "fig_2_2_gating_flowchart.png", "Hình 2.2", "Lưu đồ phân định ba miền rủi ro và nhánh xử lý vùng điểm thấp (V1 vs V2)")
    add_p(doc, "Trong quá trình hiệu chuẩn trên tập Dev D_dev (182 câu), tỷ lệ chuyển xuống Tầng 2 phải thỏa mãn ràng buộc mật độ lưu lượng ở công thức (2.4) nhằm tránh đội độ trễ và chi phí API:")
    add_equation(doc, "Traffic(Tier 2) = |{q ∈ D_dev | (τ_low < s_1(q) < τ_high) ∨ (s_1(q) ≥ τ_high ∧ Δs(q) < δ_margin)}| / |D_dev| ≤ 15%", "(2.4)")
    add_p(doc, "Trong đó:", bold=True, indent_cm=0, space_after=3)
    add_bullet(doc, "D_dev là tập phát triển độc lập gồm 182 câu hỏi;")
    add_bullet(doc, "Tổ hợp tham số F2 thu được sau quét lưới trên Dev và đóng băng hoàn toàn là τ_low = 0,44, τ_high = 0,48, δ_margin = 0,02 (đạt lưu lượng Tầng 2 là 11,70% trên tập kiểm chứng sơ bộ 453 mẫu).")

    add_h3(doc, "2.3.3. Bước B3: Tầng 2 Trọng tài LLM siêu nhẹ (TA-ARE Arbitrator)")
    add_p(doc, "Các ca AMBIGUOUS_FALLBACK và MIRAGE_DOWNGRADE được gửi tới Trọng tài Tầng 2 (gemini-3.5-flash-lite, temperature = 0,0). Nhằm tránh bẫy tăng +28,2% token khi nhồi tài liệu vào bước thăm dò [14], Trọng tài áp dụng chiến lược No-Document Probe: chỉ nhận câu hỏi, mốc thời gian và một dòng tóm tắt ngữ cảnh gần, tuyệt đối không chèn đoạn ký ức dài. Để tránh bẫy tự tin thái quá của prompt Yes/No thô đã chỉ ra trong RetrievalQA [23], prompt TA-ARE tích hợp neo thời gian cùng 4 ví dụ mẫu cân bằng (2 YES, 2 NO), ép đầu ra tối đa max_output_tokens = 3 ([YES] hoặc [NO]). Trên thực tế, do phần chỉ dẫn và 4-shot tiếng Việt, kích thước đầu vào thực đo trên mỗi lượt gọi Tầng 2 đạt trung bình 345,20 tokens ở Lát cắt 1 và 472,58–472,72 tokens ở Lát cắt 2 (tương ứng bình quân 40,68–50,82 gating tokens khi chia đều cho toàn tập câu hỏi). Hệ thống cài đặt cơ chế Fail-Fast: ném lỗi RuntimeError dừng tiến trình sau 5 lần thử lại thay vì âm thầm trả về NO khi API sự cố.")

    add_h3(doc, "2.3.4. Bước B4: Truy xuất, Cắt thích ứng (Adaptive-k) và Kiểm toán triển khai thực tế")
    add_p(doc, "Khi quyết định cuối là RETRIEVE, hệ thống lấy ngữ cảnh theo trần MAX_PROMPT_BUDGET_TOKENS = 3.500 (tham chiếu chuẩn HEMA [5]) với hai điểm cần minh bạch rõ về mặt mã nguồn. Thứ nhất, dù kiến trúc khai báo đủ ba giá trị TargetMemoryStore (EPISODIC, SEMANTIC, BOTH) với top_k_episodic = 5 và top_k_semantic = 2, kiểm toán trực tiếp hàm RetrievalGatingEngine.evaluate() trong retrieval_gating.py cho thấy nhánh TargetMemoryStore.BOTH không bao giờ được gán; các ca HIGH_CONFIDENCE và Tầng 2 YES đều đi thẳng vào EPISODIC, còn SEMANTIC chỉ dành riêng cho vùng LOW_CONFIDENCE của biến thể V2 (C6) khi khớp mẫu Macro-Intent.")
    add_p(doc, "Thứ hai, đối với danh sách n đoạn ký ức có điểm giảm dần s_0 ≥ s_1 ≥ ... ≥ s_{n-1}, giải thuật Adaptive-k kế thừa từ Taguchi et al. [19] chọn điểm cắt theo bước sụt giảm dốc nhất ở công thức (2.5) kết hợp sàn tối thiểu K_min ở công thức (2.6):")
    add_equation(doc, "k* = argmax_{i ∈ [0, n-2]} (s_i - s_{i+1}) + 1", "(2.5)")
    add_equation(doc, "k_final = max(k*, K_min)", "(2.6)")
    add_p(doc, "Trong đó:", bold=True, indent_cm=0, space_after=3)
    add_bullet(doc, "i ∈ [0, n-2] là chỉ số mảng 0-based của các cặp điểm liên tiếp; cộng 1 để đổi sang số đoạn 1-based;")
    add_bullet(doc, "K_min là sàn tối thiểu chống cắt quá tay trên pool hẹp (K_min = 3 ở C5/C6 và K_min = 6 ở C9 tại pool N = 20).")
    add_p(doc, "Kiểm toán mã nguồn cho thấy trong bản đóng băng, hàm truncate_adaptive_k bị gọi hai lần liên tiếp tại retrieval_gating.py (dòng 503/553) và dual_memory_agent.py (dòng 816), tạo ra lỗi Double-Truncation. Lỗi này kéo avg_k của K_min = 1 xuống 1,01, đồng thời trên cấu hình sản xuất C5/C6 (N = 5, K_min = 3) lượt cắt một chỉ trả về 3 hoặc 4 đoạn, nên khi lượt cắt hai chạy lại trên chuỗi 4 phần tử thì kết quả luôn bị ép về 3 đoạn. Mô phỏng ngoại tuyến trên điểm số thật xác nhận lỗi này hạ 130/1.562 (8,32%) lượt truy xuất ở Lát cắt 1 và 10/162 (6,17%) lượt ở tập Dev từ 4 xuống 3, khiến C5/C6 thực chất vận hành như Fixed Top-3 (đúng 3 đoạn trên 1.562/1.562 lượt Cut 1 và 303/303 lượt Cut 2). Mã nguồn lõi được giữ nguyên để bảo toàn khả năng tái lập bảng kết quả C1–C6, trong khi chuỗi thí nghiệm mới (B1, B1.5, B2, C9) chạy bằng hàm cắt một lượt độc lập trong scratch/.")
    add_p(doc, "Để kiểm chứng giả thuyết thay thế ở B2, công thức Cumulative Threshold từ TIGRAG [21] (khởi nguồn từ Nucleus Sampling [22]) được viết lại cho điểm cosine không âm ρ(c_k, μ) = max(0, s_k) trên N = 20 ứng viên:")
    add_equation(doc, "α = min_{m ∈ [1, N]} { m | (∑_{k=1..m} ρ(c_k, μ)) / ρ_total ≥ th_ρ },   ρ_total = ∑_{k=1..N} ρ(c_k, μ)", "(2.7)")
    add_p(doc, "Trong đó th_ρ ∈ (0, 1] là ngưỡng tỷ lệ khối lượng điểm tích lũy cần giữ lại, còn α là số đoạn tối thiểu đạt hoặc vượt ngưỡng đó.")

    add_h2(doc, "2.4. Biến thể vùng điểm thấp: V1 (Strict SKIP) và V2 (Macro-Intent Routing)")
    add_p(doc, "Khi s_1 ≤ τ_low, biến thể V1 (C5, C9) trả về SKIP ngay để tối ưu chi phí. Biến thể V2 (C6) kiểm tra thêm biểu thức chính quy macro_intent_patterns (16 cụm từ khóa tiếng Việt và tiếng Anh như “tổng kết”, “tóm tắt”, “summarize”, “overview”, “recap”). Nếu khớp mẫu, hệ thống chuyển hướng sang truy xuất top_k_semantic = 2 bản tóm tắt ở Semantic Store; ngược lại trả về SKIP. Danh sách 16 regex này là heuristic tạm thời chưa có cơ sở ngoài. Toàn bộ tham số thiết kế của Kiến trúc V3 được tổng hợp trong Bảng 2.1.")
    insert_tbl(doc, all_tables, "Bảng 2.1", col_widths_cm=[3.8, 3.2, 4.7, 3.8], font_size_pt=10.0)

    # =========================================================================
    # CHƯƠNG 3
    # =========================================================================
    add_h1(doc, "CHƯƠNG 3. CÀI ĐẶT VÀ PHƯƠNG PHÁP THỰC NGHIỆM")

    add_h2(doc, "3.1. Bộ dữ liệu benchmark và Phân chia chống rò rỉ")
    add_h3(doc, "3.1.1. Quy tắc ánh xạ LoCoMo sang nhãn nhị phân Gating và Cảnh báo Adversarial")
    add_p(doc, "Đề tài đánh giá trên phiên bản chuẩn của LoCoMo [24] và LongMemEval-S [25]. Vì LoCoMo chỉ gán 5 nhóm câu hỏi cho bài toán QA chứ không gán nhãn cho bài toán Gating, báo cáo ánh xạ Cat 1 (Multi-hop), Cat 2 (Temporal) và Cat 4 (Single-hop Factual) sang nhãn RETRIEVE (1), còn Cat 3 (Open-domain) và Cat 5 (Adversarial) sang nhãn SKIP (0). Cách gán Cat 3 = SKIP dựa trên giả định xấp xỉ rằng câu hỏi kiến thức mở có thể trả lời từ tri thức sẵn có của LLM, dù thực tế vài câu vẫn liên quan đến sở thích người dùng. Ngoài ra, theo lưu ý từ EpiCache [26], khi hệ thống từ chối truy xuất và đáp “không có thông tin”, điểm nhóm Adversarial hoặc Abstention có thể tăng ảo; vì thế báo cáo luôn tách riêng điểm từng nhóm thay vì chỉ nhìn con số tổng.")

    add_h3(doc, "3.1.2. Phân chia tập Dev và hai Lát cắt kiểm thử độc lập")
    add_p(doc, "Toàn bộ tham số cổng và sàn cắt tối thiểu được quét và đóng băng trên tập Dev độc lập gồm 182 câu (hai hội thoại conv-26 và conv-30), tuyệt đối không tinh chỉnh trên Test. Hai tập kiểm thử hoàn toàn tách biệt gồm Lát cắt 1 (In-Domain Test, N = 1.782 gồm 1.682 câu LoCoMo trên kho 5.094 traces và 100 câu LongMemEval gồm 30 câu Abstention trên kho 49.386 traces) và Lát cắt 2 (Cross-Dataset OOD, N = 400 câu LongMemEval Factual đa phiên rời rạc trên kho 197.352 traces). Chi tiết phân bố nằm ở Bảng 3.1.")
    insert_tbl(doc, all_tables, "Bảng 3.1", col_widths_cm=[2.3, 2.7, 3.4, 1.4, 3.1, 2.6], font_size_pt=9.5)

    add_h2(doc, "3.2. Ma trận cấu hình đối chứng và Quyết định dừng C7-Jev")
    add_p(doc, "Để đảm bảo đối chứng công bằng, tất cả cấu hình dùng chung bộ nhúng all-MiniLM-L6-v2, chung kho ChromaDB từng lát cắt, chung mô hình sinh gemma2:9b ở temperature = 0,0, chung prompt tiếng Anh, chung trần ngân sách danh nghĩa 3.500 tokens và chung PROMPT_JUDGE_V1. Bảng 3.2 liệt kê bảy cấu hình được triển khai.")
    insert_tbl(doc, all_tables, "Bảng 3.2", col_widths_cm=[1.4, 3.4, 4.1, 3.8, 2.8], font_size_pt=9.5)
    add_p(doc, "Kiểm toán trực tiếp mã nguồn và các kịch bản chạy ghi nhận ba điểm quan trọng cho ma trận đối chứng. Thứ nhất, cấu hình C3 cắt theo ngưỡng tương đối s_i ≥ c3_alpha · s_1 tại dual_memory_agent.py (dòng 773), trong đó script chạy Lát cắt 1 đặt c3_alpha = 0,85 còn script chạy Lát cắt 2 đặt c3_alpha = 0,80 (khắc phục nhãn hiển thị cũ trong bảng tổng hợp). Thứ hai, C5 khác C4 đồng thời ở cả cơ chế Gating hai tầng lẫn bước cắt hậu truy xuất về 3 đoạn, nên vẫn còn yếu tố pha trộn khi chưa chạy một cấu hình tách biến C4 kết hợp Adaptive-k (K_min = 3); yếu tố này sẽ được bóc tách định lượng trong Chương 4. Thứ ba, cấu hình C9 thay đổi đồng thời bốn tham số so với C5 (pool N từ 5 lên 20, K_min từ 3 lên 6, dùng single-pass thay cho Double-Truncation, và tăng num_ctx từ 2048 lên 4096), nên đóng vai trò một phép kiểm chứng trọn gói cho mốc chọn trên Dev B1.5. Riêng dự kiến cấu hình C7-Jev đã bị dừng chính thức ở giai đoạn thiết kế thực nghiệm do phụ thuộc phân loại độc quyền bên thứ ba và yêu cầu đổi toàn bộ kho lưu trữ sang đồ thị đa quan hệ ngoài phạm vi TLCN.")

    add_h2(doc, "3.3. Hạ tầng mô hình, Tham số vận hành và Kiểm soát tái lập")
    add_p(doc, "Hệ thống chạy trên Python 3.12 (Windows), ChromaDB ≥ 0.5.0 và all-MiniLM-L6-v2. Mô hình tạo sinh gemma2:9b vận hành cục bộ qua Ollama trên GPU NVIDIA RTX 4060 Laptop (8.188 MiB VRAM) với greedy decoding (temperature = 0,0, num_predict = 512, seed = 42). Quyết định dùng mô hình cục bộ được gắn nhãn heuristic tạm thời do ràng buộc chi phí API. Kiểm định độ bền GPU 20 phút liên tục qua 357 lượt gọi cho thấy nhiệt độ ổn định 42–50°C, độ suy giảm tốc độ chỉ -1,16% và không có hiện tượng bóp xung. Kích thước bộ đệm ngữ cảnh num_ctx được gán thực tế theo nhu cầu từng nhóm để tránh cắt cụt ngầm: C1 dùng num_ctx = 6144 (VRAM 7.556 MiB, đáp ứng prompt dài ~4.048 ± 80 tokens thực đo); các cấu hình C2–C6 dùng num_ctx = 2048 (VRAM 6.479 MiB); còn chuỗi B1, B1.5, B2 và C9 dùng num_ctx = 4096 do pool N = 20 trên LongMemEval có thể vượt ngưỡng 2.048 tokens. Toàn bộ Trọng tài Tầng 2 (TA-ARE) và bộ chấm điểm LLM Judge dùng gemini-3.5-flash-lite ở temperature = 0,0; riêng Trọng tài Tầng 2 dùng 100% endpoint Google Direct. Mã nguồn vượt qua toàn bộ 39/39 bài kiểm thử đơn vị với mock clients.")

    add_h2(doc, "3.4. Giao thức đo lường, Kiểm định thống kê và Thẩm định thủ công")
    add_p(doc, "Đề tài đo đồng bộ QA Accuracy (chấm nhị phân YES/NO qua PROMPT_JUDGE_V1), Token F1, Prompt Tokens, Gating Tokens (input + output Tầng 2 tách riêng), Completion Tokens, Turn Latency (ms), cùng hai tỷ số hiệu suất Acc / 100 Prompt Tokens và Acc / 100 Total Tokens.")
    add_p(doc, "Do Generator chạy tất định tại temperature = 0,0, phương sai giữa các seed ngẫu nhiên khi sinh bằng 0. Kế thừa Dror et al. [27], mọi bảng kết quả chính công bố chỉ số Cluster Bootstrap Mean ± Std [95% CI] (B = 1.000 lần tái lấy mẫu theo 9 cụm hội thoại độc lập trên Lát cắt 1, seed = 42). Các phép so sánh từng cặp dùng Paired Exact McNemar hai phía kèm kiểm định χ² hiệu chỉnh liên tục Edwards, và các tỷ số hiệu suất tài nguyên được tính trực tiếp trên tập mẫu thực đo (độ lệch ≤ 0,08% điểm phần trăm so với trung bình Bootstrap là đặc tính tự nhiên của ước lượng tỷ số theo cụm khi cỡ cụm không đều).")
    add_p(doc, "Để kiểm chứng độ tin cậy của bộ chấm điểm tự động gemini-3.5-flash-lite, tác giả thực hiện chấm mù thủ công đối soát trên 20 mẫu phân tầng ngẫu nhiên mỗi giai đoạn. Kết quả đồng thuận giữa đánh giá của con người và LLM Judge đạt 20/20 (100,0%) trên tập sạch giai đoạn kiểm thử sơ bộ (Giai đoạn B) và 19/20 (95,0%) trên tập chính thức Giai đoạn C (tệp đối soát data/stage_c_judge_sanity_check_sheet.md), vượt ngưỡng chuẩn 90%.")

    add_h2(doc, "3.5. Nhật ký kiểm soát chất lượng, Sự cố kỹ thuật và Minh bạch Proxy Judge")
    add_p(doc, "Quá trình chạy thực nghiệm phát hiện năm vấn đề kỹ thuật đã được xử lý và kiểm toán công khai:")
    add_bullet(doc, "**Cô lập kho vector khi đánh giá (kiểm thử cô lập):** Các lượt chạy thử sớm vô tình ghi ngược câu hỏi Test vào ChromaDB; lỗi được sửa dứt điểm bằng cờ eval_mode = True và xác nhận qua kịch bản kiểm thử cô lập.")
    add_bullet(doc, "**Khắc phục nhiễu ngôn ngữ và ghi nhận nhiễu đa ngữ tồn dư Tầng 2:** Ở Giai đoạn B, tiêu đề tiếng Việt trước ngữ cảnh làm các cấu hình retrieval sinh lẫn 60,0%–75,5% câu trả lời tiếng Việt trong khi C1 sinh 100% tiếng Anh; sau khi ép 100% prompt Generator sang tiếng Anh, tỷ lệ lẫn tiếng Việt giảm về 0,0%. Tuy nhiên, prompt build_ta_are_prompt() của Tầng 2 ở Phụ lục A.1 vẫn dùng chỉ dẫn và 4-shot tiếng Việt trên câu hỏi đầu vào tiếng Anh, tạo thành một biến nhiễu đa ngữ tồn dư có thể ảnh hưởng tới độ nhạy YES và 8 ca bỏ sót ở Tầng 2.")
    add_bullet(doc, "**Sửa Silent Fallback thành Fail-Fast và bất định API:** Trong giai đoạn chạy đối chứng ban đầu, lỗi khóa API bị nuốt ngầm khiến 210/210 ca Tầng 2 của C5 rơi về SKIP; mã nguồn được sửa sang ném lỗi RuntimeError Fail-Fast và chạy lại hoàn chỉnh bằng Google Direct. Ngoài ra, đối chiếu C5 và C6 trên cùng 210 ca Tầng 2 tại temperature = 0,0 ghi nhận 2/210 câu (0,95%) đảo phán quyết do tính bất định của API đám mây.")
    add_bullet(doc, "**Phạm vi Proxy Judge và kết quả z-test ngoại tuyến (Bảng 3.3):** Khi vượt hạn mức miễn phí Google Cloud trong hơn 14.000 lượt Judge, đề tài dùng bổ sung cổng proxy (api.shopaikey.com) trỏ về cùng model gemini-3.5-flash-lite, xử lý lỗi biên thừa lập luận (CoT preamble 0,09% — 1/1.080 câu) bằng retry tối đa 3 lần. Kết quả Two-proportion z-test tính ngoại tuyến trong Bảng 3.3 cho thấy ở từng cấu hình có cả hai nguồn (C3, C5, C6, C9 trên Lát cắt 1 và từng cấu hình C1–C6 trên Lát cắt 2), không có sai khác ý nghĩa thống kê (p ≥ 0,0730). Tuy nhiên, hai điểm minh bạch cần nêu rõ là C4 Lát cắt 1 dùng 100% Proxy nên không có đối chứng nội bộ, và khi gộp không phân tầng toàn bộ 2.400 lượt Lát cắt 2 (1.173 Direct vs 1.227 Proxy) thì z = -3,2268 (p = 0,0013 < 0,01). Nguyên nhân chính của độ lệch gộp này là Nghịch lý Simpson do lệch phân bổ cấu hình (C1 có Acc ~4,3% nhận 300 Direct / 100 Proxy, còn C3/C4 có Acc 31–36% nhận tới 376/385 Proxy), bên cạnh độ nghiêng dương nhẹ 1,5–5,6% ở một số cấu hình. Nhắc lại Trọng tài Tầng 2 dùng 100% Google Direct.")
    add_bullet(doc, "**Lỗi Double-Truncation trong mã nguồn lõi:** Đã giữ nguyên ở C1–C6 (làm hạ 8,32% lượt Cut 1 và 6,17% lượt Dev từ 4 xuống 3, ép C5/C6 về cố định 3 đoạn) để bảo đảm tính tái lập nguyên trạng, còn các thí nghiệm mới từ B1 đến C9 đều dùng hàm cắt một lượt.")
    insert_tbl(doc, all_tables, "Bảng 3.3", col_widths_cm=[2.8, 1.5, 2.2, 2.2, 2.5, 4.3], font_size_pt=9.5)

    # =========================================================================
    # CHƯƠNG 4
    # =========================================================================
    add_h1(doc, "CHƯƠNG 4. KẾT QUẢ THỰC NGHIỆM VÀ PHÂN TÍCH CHUYÊN SÂU")
    add_p(doc, "Theo quy ước thống kê đã chốt, các bảng kết quả chính bên dưới báo cáo Cluster Bootstrap Mean ± Std [95% CI] (B = 1.000, seed = 42), còn kiểm định Paired Exact McNemar và các tỷ số Acc / 100 Tokens được tính trực tiếp trên tập mẫu ghép cặp thực đo (sai khác cấu trúc ≤ 0,08% điểm phần trăm).")

    add_h2(doc, "4.1. Kết quả Lát cắt 1 (In-Domain, N = 1.782): Cấu hình C1–C6 và Đánh đổi có kiểm soát")
    add_h3(doc, "4.1.1. Hiệu năng tổng thể và Vị thế trên Đường biên Pareto")
    add_p(doc, "Bảng 4.1 và Bảng 4.2 tổng hợp kết quả đánh giá sáu cấu hình C1–C6 trên Lát cắt 1 (1.682 câu LoCoMo + 100 câu LongMemEval). Kết quả chấm điểm LLM Judge của giai đoạn này được bảo chứng bởi đối soát thủ công đạt đồng thuận 19/20 (95,0%).")
    insert_tbl(doc, all_tables, "Bảng 4.1", col_widths_cm=[2.0, 2.4, 1.0, 1.1, 1.3, 1.1, 1.3, 1.8, 1.8, 1.7], font_size_pt=8.5)
    insert_tbl(doc, all_tables, "Bảng 4.2", col_widths_cm=[2.5, 1.4, 1.2, 1.2, 1.4, 2.4, 2.2, 3.2], font_size_pt=9.0)
    add_p(doc, "Số liệu thực nghiệm phản ánh rõ rệt sự đánh đổi đa mục tiêu. Trước hết, C5 đạt 36,64% so với 30,51% của Full-Context C1 (Δ = +6,06% trên mẫu ghép cặp, p < 0,001), cắt giảm được 92,3% prompt tokens (và 91,2% nếu gộp cả 40,7 gating tokens thành 336,2) cùng 44,8% độ trễ. Tuy vậy, khi đối đầu nhóm có truy xuất, C5 thấp hơn C2 (-3,76%, p < 0,001), C3 (-2,19%, p = 0,00374) và C4 (-1,74%, p = 0,02798), đổi lại tiết kiệm 38,0% prompt tokens so với C2 (tổng token giảm 29,4%) và 23,0% prompt tokens so với C4 (tổng token giảm 12,4%).")
    add_p(doc, "Trên biểu đồ đường biên Pareto (Hình 4.1), C1 bị toàn bộ các cấu hình khác lấn át, còn C4 (38,36%, 383,8 tokens) bị C3 (38,79%, 378,2 tokens) lấn át hoàn toàn. Không có cấu hình baseline nào vừa đạt độ chính xác cao hơn vừa tốn ít token hơn C5/C6, đưa C5/C6 giữ cực tối ưu tài nguyên với Acc / 100 Prompt Tokens đạt 12,38–12,42 (và 10,88–10,92 tính gộp Gating). Tuy nhiên, việc bóc tách confounder bằng kiểm toán ngoại tuyến trên nhật ký chạy chỉ ra một sự thật quan trọng: C5 thực chất kích hoạt truy xuất trên tỷ lệ câu cao hơn C4 ở cả hai lát cắt (87,65% vs 77,72% trên Cut 1; 75,75% vs 65,25% trên Cut 2). Mức tiết kiệm tài nguyên của C5 so với C2 (giảm 2,3704 chunks và 180,89 prompt tokens mỗi lượt trên Cut 1) có tới 73,96% lượng chunks (68,80% = 124,46 prompt tokens) đến từ việc cắt hậu truy xuất xuống còn 3 đoạn trên 1.562 lượt RETRIEVE, trong khi quyết định SKIP của Gating trên 220 câu đóng góp 26,04% lượng chunks (31,20% = 56,43 prompt tokens). Tỷ lệ này trên Cut 2 lần lượt là 55,55% lượng chunks (56,22% = 329,20 tokens) từ cắt hậu truy xuất và 44,45% (43,78% = 256,34 tokens) từ Gating SKIP. Vì chưa có cấu hình C4 + Adaptive-k (K_min=3), hiệu quả tiết kiệm của C5 là kết quả cộng gộp của cả hai bước.")
    add_figure_image(doc, "fig_4_1_pareto_cut1.png", "Hình 4.1", "Đường biên Pareto (Bootstrap QA Accuracy vs Prompt Tokens và Total Tokens) trên Lát cắt 1 (N = 1.782)")

    add_h3(doc, "4.1.2. Hiệu quả khắc phục lỗi Over-Pruning (C5-v1 vs C5-v2) và Phân rã Category")
    add_p(doc, "Trước khi áp sàn K_min = 3 (hiệu chuẩn trên tập Dev 182 câu: K_min=1 đạt 26,37%, K_min=2 đạt 31,87%, K_min=3 đạt 35,71%, K_min=5 đạt 40,66%), phiên bản C5-v1 với K_min = 1 chỉ đạt 30,36% (541/1.782, F1 = 0,1162) do avg_k bị ép còn 1,01. Việc bổ sung sàn K_min = 3 ở C5-v2 nâng độ chính xác mẫu lên 36,59% (+6,23 điểm phần trăm, F1 = 0,1552), kéo mạnh Cat 4 từ 18,71% lên 29,57% và Cat 1 từ 7,11% lên 11,72%. Bảng 4.3 trình bày chi tiết từng nhóm năng lực trên Lát cắt 1: nhóm suy luận đa bước (Cat 1) và thời gian (Cat 2) duy trì ở mức thấp trên mọi cấu hình do giới hạn biểu diễn của mô hình nhúng đơn vector, trong khi C5/C6 giữ độ chính xác tốt ở nhóm câu hỏi đánh lạc hướng (Cat 5: 85,3%–85,9%) và LongMem Abstention (96,7%).")
    insert_tbl(doc, all_tables, "Bảng 4.3", col_widths_cm=[2.5, 4.3, 1.1, 1.2, 1.2, 1.2, 1.3, 1.3, 1.4], font_size_pt=9.0)

    add_h2(doc, "4.2. Kết quả Lát cắt 2 (Cross-Dataset OOD, N = 400): Tổng quát hóa ngoài phân phối")
    add_p(doc, "Khi chuyển nguyên vẹn bộ tham số đã đóng băng từ LoCoMo sang tập dữ liệu đa phiên rời rạc LongMemEval Factual (400 câu, kho 197.352 traces) mà không tinh chỉnh lại bất kỳ tham số nào, kết quả thu được trình bày trong Bảng 4.4, Bảng 4.5 và Bảng 4.6.")
    insert_tbl(doc, all_tables, "Bảng 4.4", col_widths_cm=[2.0, 2.4, 1.0, 1.1, 1.3, 1.1, 1.3, 1.8, 1.8, 1.7], font_size_pt=8.5)
    insert_tbl(doc, all_tables, "Bảng 4.5", col_widths_cm=[3.8, 3.6, 3.8, 4.3], font_size_pt=9.5)
    add_p(doc, "Trên tập OOD dài hơn hẳn, Full-Context C1 nhồi toàn bộ lịch sử nền trung bình 493,38 lượt (cắt theo ngân sách thành 3.266,3 tokens) và sụp đổ xuống còn 4,26% ± 1,02% dù kiểm tra ngẫu nhiên 15/15 câu không bị cắt cụt dưới num_ctx = 6144 — một bằng chứng trực tiếp cho hiện tượng “Lost in the Middle” [1]. Ngược lại, C5/C6 vẫn giữ mật độ Tầng 2 ở mức 10,75% (43/400: 42 RETRIEVE, 1 SKIP; vùng cao 65,25%, vùng thấp 24,00%), nằm dưới ngưỡng thiết kế ≤ 15%. Đáng chú ý, C5 (28,99%) đạt mức tương đương thống kê với C4 (31,23%, Exact McNemar p = 0,32843) nhưng tiếp tục tiết kiệm 24,5% prompt tokens (18,4% tổng tokens) và đứng đầu về hiệu suất Acc / 100 Prompt Tokens (4,58–4,62). Phân rã theo 6 nhóm năng lực ở Bảng 4.6 cho thấy C5/C6 thắng C4 +13,0% ở nhóm single-session-user nhờ gạt bỏ nhiễu ngoài phiên, nhưng suy giảm rõ ở nhóm knowledge-update (36,1% vs 59,0% của C2) và temporal-reasoning (5,5% vs 22,0%) vì độ tương đồng cosine không phân biệt được thông tin cập nhật mới–cũ và việc giữ ít đoạn làm thiếu các mốc thời gian đối chiếu.")
    insert_tbl(doc, all_tables, "Bảng 4.6", col_widths_cm=[2.9, 1.0, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 4.4], font_size_pt=9.0)

    add_h2(doc, "4.3. Bằng chứng định lượng Tầng 2 & Vùng Near-Threshold / Mirage (N = 210 toàn vùng và N = 198 nhánh RETRIEVE)")
    add_p(doc, "Để trả lời RQ2 và loại bỏ hoàn toàn rủi ro thiên lệch chọn mẫu, phép đối chiếu được chạy đồng thời trên toàn bộ N = 210 câu đi qua Tầng 2 của Lát cắt 1 (11,78%) lẫn tách riêng nhánh N = 198 câu RETRIEVE (94,29%) và N = 12 câu SKIP (5,71%) trên bản sản xuất C5-v2 (K_min = 3). Trên đủ N = 210 câu, C5-v2 đạt 35,24% (74/210), cao hơn hẳn ngưỡng đơn C4 chỉ đạt 21,43% (45/210, chênh lệch +13,81%, b = 36, c = 7, Exact McNemar p = 0,00001 < 0,001, χ² Edwards = 18,23) và Full-Context C1 (26,67% = 56/210, p = 0,01328), đồng thời tương đương với Always Top-5 C2 (35,71% = 75/210, p = 1,00000). Nếu xét riêng 198 câu RETRIEVE, C5-v2 đạt 35,35% (70/198) so với 20,71% (41/198) của C4 (p = 0,00001; phiên bản tiền nhiệm C5-v1 với K_min=1 từng đạt 28,79% vs 20,71%, p = 0,02263). Trên đúng 12 câu SKIP còn lại, cả C5 và C4 đều SKIP và đạt chung kết quả 4/12 (33,33%, b = 0, c = 0), xác nhận không tồn tại thiên lệch chọn mẫu có lợi cho C5 trước C4, nhưng C5 thua C2 (8/12 = 66,67%, p = 0,12500) do bỏ sót 4 câu thuộc Cat 4. Xu hướng tương tự lặp lại ở Tầng 2 Lát cắt 2 (N = 43: 42 RETRIEVE + 1 SKIP), nơi C5 đạt 30,23% (13/43) so với C4 là 0,00% (0/43, p = 0,00024).")
    add_p(doc, "Dù phép kiểm định chứng minh vùng giao thoa [0,44; 0,48) và vùng Mirage chứa nhiều bằng chứng giá trị bị C4 bỏ lỡ, góc nhìn chi phí–hiệu quả bộc lộ một hạn chế thực dụng của Trọng tài TA-ARE. Tỷ lệ trọng tài phán quyết YES lên tới 94,29% (198/210) trên Lát cắt 1 và 97,67% (42/43) trên Lát cắt 2, còn tỷ lệ SKIP đúng chỉ đạt 4/12 = 33,33% (8 ca bỏ sót sai ở Cut 1 và 0/1 ở Cut 2). Với mức tiêu thụ thực đo 345,20–472,58 gating tokens cho mỗi lượt gọi Tầng 2, trên các benchmark nặng truy xuất sự thật như LoCoMo và LongMemEval, một giải pháp đơn giản hơn là hạ thẳng ngưỡng tĩnh của C4 từ 0,48 xuống 0,44 (cho RETRIEVE toàn bộ vùng này với 0 gating tokens) có thể mang lại khả năng cứu recall tương đương hoặc cao hơn C5 ở nhóm 12 câu bị bỏ sót. Tầng 2 chỉ thực sự phát huy hiệu quả chi phí khi tỷ lệ câu không cần truy xuất trong vùng mơ hồ ở hội thoại thực tế lớn hơn nhiều.")

    add_h2(doc, "4.4. Chuỗi thí nghiệm chẩn đoán và tối ưu hậu truy xuất trên Dev (B1, B1.5, B2)")
    add_p(doc, "Nhằm tìm lời giải cho câu hỏi RQ4 trước khi đụng vào tập Test, ba thí nghiệm kiểm soát đơn biến được tiến hành nối tiếp trên tập Dev 182 câu (k_probe = 5 khóa cứng cho 162 RETRIEVE / 20 SKIP, num_ctx = 4096, seed = 42; 0/18 ca vùng thấp khớp Macro-Intent nên C5 = C6 trên toàn bộ Dev).")

    add_h3(doc, "4.4.1. Thí nghiệm B1: Quét độ sâu pool N ∈ {10, 15, 20} với Adaptive-k tự do (K_min = 1)")
    add_p(doc, "Khi nới pool ứng viên hậu truy xuất sang N ∈ {10, 15, 20} bằng hàm Adaptive-k một lượt không ép sàn (K_min = 1), kết quả trong Bảng 4.7 cho thấy đường cong hiệu năng bão hòa hoàn toàn ngay tại N = 15 (30,77%): cả N = 15 và N = 20 cho phân bố điểm cắt và độ chính xác trùng nhau 100%, 81/162 câu (50,0%) vẫn bị cắt ngay ở hạng đầu tiên k* = 1 và nhóm đa bước Cat 1 giữ nguyên ở mức 0,00% (0/29). Kết quả khẳng định việc tăng chiều sâu danh sách ứng viên không giải quyết được vấn đề cắt quá sớm khi độ phân tách điểm cosine thấp.")
    insert_tbl(doc, all_tables, "Bảng 4.7", col_widths_cm=[2.6, 1.5, 1.3, 1.3, 1.3, 1.3, 1.5, 1.6, 1.4, 1.7], font_size_pt=8.5)

    add_h3(doc, "4.4.2. Thí nghiệm B1.5: Quét sàn K_min ∈ {6, 7, 8, 9, 10} tại N = 20")
    add_p(doc, "Giữ cố định N = 20 và nâng dần sàn K_min từ 6 đến 10 cho toàn bộ 10 lượt chạy C5 và C6, đường cong tổng hợp ở Bảng 4.8 ghi nhận độ chính xác vẫn nhích nhẹ từ 42,31% (K_min=6) lên 45,05% (K_min=10) nên chưa thể kết luận bão hòa tuyệt đối trong đoạn [6, 10]. Tuy nhiên, hiệu quả biên giảm gần ba lần sau mốc K_min* = 6 (+3,45 điểm % mỗi 100 tokens ở đoạn 3 → 6 so với chỉ +1,25 điểm % mỗi 100 tokens ở đoạn 6 → 10), riêng mốc K_min = 7 bị lấn át hoàn toàn. Hai cảnh báo thực nghiệm bắt buộc cần lưu ý: thứ nhất, đỉnh Cat 1 tại K_min = 6 (4/29 = 13,79% so với 3/29) nằm trên cỡ mẫu rất nhỏ (cũng như Cat 3 chỉ có 8 câu) nên dễ do dao động 1–2 câu; thứ hai, phần lớn mức tăng độ chính xác tổng đến từ nhóm Cat 4 dễ (27,14% → 45,71%) trong khi Cat 5 Adversarial có xu hướng thoái hóa từ 85,71% xuống 78,57%–83,33% do bị pha nhiễu. Hai mốc K_min* = 6 (~465 tokens) và K_min = 9/10 (~630–684 tokens) được chọn làm chuẩn đối chiếu chi phí cho B2.")
    insert_tbl(doc, all_tables, "Bảng 4.8", col_widths_cm=[2.4, 1.4, 1.3, 1.3, 1.1, 1.3, 1.3, 1.2, 1.2, 1.2, 1.8], font_size_pt=8.5)

    add_h3(doc, "4.4.3. Thí nghiệm B2: Đối chứng Cumulative Threshold (TIGRAG) — Kết quả âm hợp lệ")
    add_p(doc, "Thay duy nhất cơ chế cắt cuối sang công thức ngưỡng tích lũy khối lượng điểm số (2.7) trên N = 20 ứng viên với dải th_ρ ∈ {0,30; 0,35; 0,50; 0,60; 0,70; 0,80; 0,90} cho kết quả đối chiếu Pareto tại Bảng 4.9 và Hình 4.2. Ở cả hai vùng chi phí tương đương (~438–465 tokens và ~630–684 tokens), Cumulative Threshold chỉ đạt đúng bằng độ chính xác của Adaptive-k + sàn K_min (42,31% và 45,05%), còn mọi ngưỡng từ 0,60 đến 0,90 (gồm cả mức đỉnh 0,80 trong TIGRAG gốc [21]) đều bị lấn át nặng. Lý do toán học nằm ở phân bố điểm cosine phẳng của all-MiniLM-L6-v2 trong top-20 (điểm thấp nhất vẫn đạt 0,2445 thay vì suy giảm đuôi nặng như BM25×PPR hay softmax ở Nucleus Sampling [22]): tỷ lệ tích lũy tăng tuyến tính theo hạng khiến độ lệch chuẩn k_final bằng 0,000 tại th_ρ = 0,80 (cố định k=16 trên 162/162 câu) và th_ρ = 0,90 (cố định k=18). Cả Cat 5 và Cat 2 đều sụt giảm mạnh (Cat 5 tụt còn 73,81%, Cat 2 còn 18,18%), xác nhận đây là hệ quả chung của việc nhồi nhiều ngữ cảnh ít liên quan. Đây là kết quả âm hợp lệ: Cumulative Threshold không vượt trội việc nâng sàn K_min trên dữ liệu hiện có.")
    insert_tbl(doc, all_tables, "Bảng 4.9", col_widths_cm=[1.4, 2.0, 1.1, 1.8, 1.0, 1.2, 1.2, 1.2, 1.2, 1.1, 0.9, 1.4], font_size_pt=8.0)
    add_figure_image(doc, "fig_4_2_dev_b15_vs_b2.png", "Hình 4.2", "Đường cong đánh đổi trên tập Dev (N = 182): B1.5 (Adaptive-k + Floor) đối chiếu B2 (Cumulative Threshold)")

    add_h2(doc, "4.5. Kiểm chứng đóng băng một lần duy nhất cấu hình C9 (K_min = 6, N = 20) trên Lát cắt 1")
    add_p(doc, "Chốt mốc tối ưu biên K_min* = 6 từ B1.5, đề tài đóng băng cấu hình C9 (V1_STRICT_SKIP, khóa cứng k_probe = 5 giữ nguyên 1.562 RETRIEVE / 220 SKIP như C5, N = 20, cắt một lượt, gemma2:9b num_ctx = 4096) và chạy đúng một lần duy nhất trên Lát cắt 1 (N = 1.782). Như đã lưu ý ở Chương 3, phép thử C9 thay đổi đồng thời bốn biến so với C5 nên đóng vai trò kiểm chứng trọn gói cho kết quả Dev. Kết quả trình bày ở Bảng 4.10, Bảng 4.11, Bảng 4.12 và Hình 4.3.")
    insert_tbl(doc, all_tables, "Bảng 4.10", col_widths_cm=[2.0, 2.4, 1.0, 1.1, 1.3, 1.1, 1.3, 1.8, 1.8, 1.7], font_size_pt=8.5)
    insert_tbl(doc, all_tables, "Bảng 4.11", col_widths_cm=[2.0, 2.2, 1.3, 1.4, 2.4, 2.2, 4.0], font_size_pt=9.0)
    insert_tbl(doc, all_tables, "Bảng 4.12", col_widths_cm=[3.5, 2.0, 2.0, 2.6, 2.7, 2.7], font_size_pt=9.5)
    add_figure_image(doc, "fig_4_3_category_breakdown.png", "Hình 4.3", "Phân rã QA Accuracy theo nhóm câu hỏi của C2, C5 và C9 trên Lát cắt 1 (N = 1.782)")
    add_p(doc, "Kết quả trên tập Test cho thấy bức tranh hai chiều rất rõ ràng. Về độ chính xác, C9 đạt Bootstrap 41,43% ± 1,48% (41,47% mẫu ghép cặp) và Token F1 0,1738 — cao nhất trong bảy cấu hình: đảo chiều thắng có ý nghĩa thống kê trước C3 (Δ = +2,69%, p = 0,00163) và C4 (Δ = +3,14%, p = 0,000002), đồng thời đóng kín hoàn toàn khoảng cách với C2 (Δ = +1,12%, p = 0,15422 ≥ 0,05). Tuy vậy, cái giá phải trả là lượng prompt tokens vọt lên 506,5 (vượt C2 6,3%) và tổng tokens tính cả 40,7 gating tokens lên tới 547,1 — đắt hơn C2 +14,8% (+70,7 tokens/câu), kéo chỉ số Acc / 100 Prompt Tokens tụt từ 12,38 xuống 8,19 (thấp hơn mức 8,47 của C2). Như vậy, C5/C6 và C9 đại diện cho hai cực đối lập trên đường biên Pareto chứ không dung hòa được đồng thời cả hai mục tiêu. Xét theo từng nhóm ở Hình 4.3, 81,6% lượng câu thắng thêm của C9 so với C5 (+71/+87 câu) tập trung ở Cat 4 đơn bước, Cat 1 đạt 17,99%, Cat 2 vẫn thấp hơn C2 (12,02% vs 16,28%) và Cat 5 thoái hóa từ 85,33% xuống 82,40% (-11 câu) đúng như quy luật đã quan sát trên Dev.")

    add_h2(doc, "4.6. Phân tích ca lỗi (Failure Case Analysis) và Kiểm toán phạm vi Dual-Memory")
    add_h3(doc, "4.6.1. Mổ xẻ 12 ca SKIP tại Tầng 2 Arbitrator của C5 trên Lát cắt 1")
    add_p(doc, "Trong 210 câu qua Tầng 2 của C5 ở Lát cắt 1, Trọng tài TA-ARE phán quyết RETRIEVE cho 198 câu và SKIP đúng 12 câu. Đối chiếu kết quả chấm điểm từ stage_c_run2_results.jsonl ở Bảng 4.13 cho thấy chỉ có 4 ca chặn nhiễu đúng (True Negative, đều thuộc Cat 5 Adversarial với 4/4 Judge YES), còn 8 ca còn lại là bỏ sót sai (False Negative: 5 câu Cat 4, 1 câu Cat 1, 1 câu Cat 2 và 1 câu LongMemEval Preference, cả 8 đều bị Judge chấm NO vì mô hình trả lời không có thông tin).")
    insert_tbl(doc, all_tables, "Bảng 4.13", col_widths_cm=[2.4, 1.1, 3.8, 2.0, 2.2, 4.0], font_size_pt=9.0)
    add_p(doc, "Hai nguyên nhân chính gây ra 8 ca False Negative này gồm: (1) dưới chiến lược No-Document Probe (không chèn đoạn ký ức kho; prompt đầu vào tiếng Việt thực đo dài trung bình 345,20 tokens trên Lát cắt 1 và 472,58–472,72 tokens trên Lát cắt 2), các câu hỏi chứa thực thể riêng nhưng thiếu từ khóa thời gian vĩ mô khiến Trọng tài dễ nhầm thành hỏi đáp phổ quát, cộng thêm nhiễu lệch ngôn ngữ giữa chỉ dẫn tiếng Việt và câu hỏi tiếng Anh (trên chính 12 ca này, Always Top-5 C2 trả lời đúng 8/12 câu so với 4/12 của C5); và (2) câu hỏi sở thích cá nhân ẩn dưới hình thức xin lời khuyên nấu ăn phổ thông (longmem_38146c39) đòi hỏi nhớ chi tiết đường turbinado của người dùng.")

    add_h3(doc, "4.6.2. Các nút thắt hệ thống và Kiểm toán phạm vi Dual-Memory")
    add_p(doc, "Tổng hợp toàn bộ các lượt thử nghiệm cho thấy hai nút thắt cố hữu nằm ngoài khả năng xử lý của ngưỡng cắt vector: hiện tượng Bi-encoder Ranking Trap khiến Cat 1 Multi-hop bị chặn dưới 18% ngay cả khi mở tới N = 20 và K_min = 6 ở C9, và sự nhạy cảm của nhóm Adversarial Cat 5 khi ngữ cảnh chứa nhiều đoạn thừa làm LLM cục bộ gemma2:9b dễ bị dẫn dụ. Ngoài ra, kiểm toán trực tiếp trên nhật ký stage_c_run2_results.jsonl và stage_c_cut2_results.jsonl xác nhận một giới hạn quan trọng về phạm vi Dual-Memory: dù semantic_memory.py hoạt động đầy đủ với 43 bản tóm tắt trong kho và vượt qua kiểm thử đơn vị cùng phép thử thăm dò V2, tần suất kích hoạt nhánh Macro-Routing (C6) trên tập Dev 182 câu, Lát cắt 1 1.782 câu và Lát cắt 2 400 câu đều bằng đúng 0% (semantic_gists_retrieved = 0). Sai khác 2/210 (0,95%) quyết định Gating giữa C5 và C6 ở vùng Tầng 2 Lát cắt 1 hoàn toàn xuất phát từ bất định nhỏ của Gemini API tại T = 0,0 chứ không phải do bộ định tuyến Semantic kích hoạt.")

    # =========================================================================
    # PHẦN 3: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN
    # =========================================================================
    add_h1(doc, "PHẦN 3: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN")

    add_h2(doc, "1. Tổng kết đối chiếu các câu hỏi nghiên cứu")
    add_p(doc, "Đối chiếu lại bốn câu hỏi nghiên cứu đã đặt ra ở Phần 1 với toàn bộ số liệu thực đo trên tập Dev (182 câu), Lát cắt 1 (1.782 câu) và Lát cắt 2 OOD (400 câu), báo cáo rút ra các kết luận sau:")
    add_bullet(doc, "**Đối với RQ1 (Hiệu quả chi phí – độ trễ và đánh đổi độ chính xác):** Kiến trúc V3 (`C5` và `C6`) lập điểm vận hành Pareto Resource Optimizer trên Lát cắt 1 với chỉ số hiệu suất `Acc / 100 Prompt Tokens` đạt `12,38–12,42`, giảm 92,3% prompt tokens và 44,8% độ trễ so với `C1` (Full-Context), tiết kiệm 38,0% prompt tokens (29,4% tổng tokens) so với `C2` (Always-Retrieve Top-5) và 23,0% prompt tokens so với `C4` (Single-Threshold Gating). Sự tiết kiệm này đi kèm mức đánh đổi có kiểm soát khi Bootstrap Accuracy của `C5` (`36,64% ± 1,61%`) thấp hơn `C2` (`40,43%`, Δ = `-3,76%`, p < 0,001), `C3` (Relative Cutoff α = 0,85, `38,79%`, Δ = `-2,19%`, p = 0,00374) và `C4` (`38,36%`, Δ = `-1,74%`, p = 0,02798). Kiểm toán bóc tách *confounder* xác nhận 68,80% lượng prompt tokens tiết kiệm được của `C5` so với `C2` trên Lát cắt 1 (56,22% trên Lát cắt 2) xuất phát từ bước cắt hậu truy xuất về 3 đoạn, phần còn lại (31,20% và 43,78%) đến từ quyết định `SKIP` của Gating.")
    add_bullet(doc, "**Đối với RQ2 (Giá trị Tầng 2 và tín hiệu Δs chống Mirage):** Đúng `210` câu (`11,78%`) trên Lát cắt 1 đi qua Trọng tài Tầng 2 (`198` `RETRIEVE` [94,29%] và `12` `SKIP` [5,71%]). Trên cấu hình sản xuất `C5-v2` (`K_min = 3`), cơ chế hai tầng vượt trội `C4` có ý nghĩa thống kê cả khi xét đủ `N = 210` câu (`35,24%` vs `21,43%`, Exact p = 0,00001) lẫn nhánh `N = 198` (`35,35%` vs `20,71%`, p = 0,00001; bản cũ `C5-v1` là `28,79%`, p = 0,02263), và đạt `4/12` trùng khít `C4` ở nhóm `SKIP` (không có thiên lệch chọn mẫu). Tuy nhiên, hiệu lực thực dụng bị hạn chế bởi thiên lệch `YES` quá cao (`94,29%` Cut 1; `97,67%` Cut 2) và tỷ lệ `SKIP` đúng chỉ `4/12` (`8` ca `FN`) kèm chi phí `345,20–472,58` gating tokens/lượt, khiến phương án hạ thẳng ngưỡng tĩnh của `C4` xuống `0,44` có tính cạnh tranh cao trên các tập hỏi đáp nặng sự kiện.")
    add_bullet(doc, "**Đối với RQ3 (Tổng quát hóa ngoài phân phối OOD):** Với tham số đóng băng từ LoCoMo khi chạy sang Lát cắt 2 (`400` câu LongMemEval trên kho `197.352` traces), lưu lượng Tầng 2 giữ ở mức `10,75%` (≤ 15%); `C5` (`28,99% ± 2,25%`) đạt mức tương đương thống kê với `C4` (`31,23% ± 2,37%`, McNemar p = 0,32843) mà vẫn cắt giảm `24,5%` prompt tokens (`18,4%` tổng tokens), trong khi `C1` sụp đổ còn `4,26%` [1]. Đồng thời thực nghiệm xác nhận nhánh Macro-Routing `C6` kích hoạt `0%` ở cả hai lát cắt và `C3` trên Lát cắt 2 dùng `c3_alpha = 0,80`.")
    add_bullet(doc, "**Đối với RQ4 (Mở rộng hậu truy xuất và kiểm chứng đóng băng C9):** Nới pool N lên `{10, 15, 20}` với `K_min = 1` (`B1`) bão hòa tại `N = 15` (`30,77%`); nâng sàn `K_min ∈ [6, 10]` (`B1.5`) chủ yếu kéo `Cat 4` và làm thoái hóa `Cat 5`; còn `Cumulative Threshold` (`B2`, [21], [22]) cho kết quả âm hợp lệ khi không vượt `K_min` floor tại cùng mức chi phí token do phân bố cosine phẳng [16], [17]. Phép thử đơn lần `C9` (`K_min = 6, N = 20`) trên Lát cắt 1 đạt Bootstrap `41,43% ± 1,48%` (`41,47%` mẫu thực đo): thắng có ý nghĩa thống kê `C3` (p = 0,00163) và `C4` (p < 0,001) và đóng kín hoàn toàn khoảng cách với `C2` (`+1,12%`, p = 0,15422), nhưng đẩy tổng token lên `547,1` (vượt `C2` `+14,8%`) và đánh mất lợi thế tiết kiệm token của `C5/C6`.")

    add_h2(doc, "2. Tuyên bố minh bạch về các giới hạn nghiên cứu (Limitations)")
    add_p(doc, "Các giới hạn cần được đọc song hành với kết quả của đề tài gồm bảy điểm sau:")
    add_bullet(doc, "Tồn tại độ lệch giữa thiết kế kiến trúc bộ nhớ kép (`semantic_memory.py` với `43` gists) và đường đọc benchmark thực tế: `TargetMemoryStore.BOTH` không được gán trong `evaluate()`, nhánh `C6` kích hoạt `0%`, dẫn tới `semantic_gists_retrieved = 0` trên Dev, Cut 1 và Cut 2.")
    add_bullet(doc, "Còn pha trộn biến trong ma trận đối chứng: thiếu baseline tách biến `C4 + Adaptive-k (K_min=3)` để cô lập hoàn toàn đóng góp `SKIP` của Gating; phép thử `C9` thay đổi 4 yếu tố đồng thời; và `C3` dùng `c3_alpha = 0,85` ở Cut 1 so với `0,80` ở Cut 2 (tệp `run1` không lưu cột `episodes_retrieved`).")
    add_bullet(doc, "Phạm vi Proxy Judge: kiểm định Two-proportion z-test nội bộ từng cấu hình có cả Google Direct và Proxy (`C3, C5, C6, C9` Cut 1 và từng cấu hình Cut 2) đều không có khác biệt ý nghĩa thống kê (p ≥ 0,0730), nhưng `C4` Cut 1 dùng `100%` Proxy nên không có đối chứng nội bộ, và z-test gộp toàn Cut 2 cho `p = 0,0013` do Nghịch lý Simpson phân bổ lệch cấu hình. Ghi nhận thêm lỗi biên CoT `0,09%` (đã retry) và bất định API `0,95%` tại T = 0,0; Trọng tài Tầng 2 dùng `100%` Google Direct.")
    add_bullet(doc, "Prompt `TA-ARE` Tầng 2 (Phụ lục A.1) vẫn dùng chỉ dẫn và 4-shot tiếng Việt cho câu hỏi tiếng Anh, đo thực tế `345,20–472,72` tokens/lượt, là nguồn nhiễu đa ngữ tồn dư góp phần vào thiên lệch `YES` (`94,29%–97,67%`).")
    add_bullet(doc, "Mô hình sinh cục bộ `gemma2:9b` (dùng `num_ctx = 6144` cho `C1`, `2048` cho `C2–C6`, `4096` cho `B1/B1.5/B2/C9`) cùng bộ nhúng `all-MiniLM-L6-v2` bị giới hạn bởi nút thắt Bi-encoder trên suy luận đa bước và thời gian.")
    add_bullet(doc, "Quy ước ánh xạ `LoCoMo Cat 3 = SKIP` mang tính xấp xỉ; Lát cắt 2 mới kiểm thử `400` câu LongMemEval Factual và cấu hình `C9` chưa được chạy lại trên Lát cắt 2.")
    add_bullet(doc, "Lỗi *Double-Truncation* được giữ nguyên trong mã nguồn lõi để bảo toàn tái lập `C1–C6`, dù thực tế đã làm thoái hóa `8,32%` lượt Cut 1 và `6,17%` lượt Dev từ `4` về cố định `3` đoạn.")

    add_h2(doc, "3. Hướng phát triển")
    add_p(doc, "Để giải quyết trực diện các giới hạn vừa nêu trong giai đoạn nghiên cứu tiếp theo, bốn hướng nâng cấp ưu tiên gồm:")
    add_bullet(doc, "Kích hoạt luồng đọc phối hợp `TargetMemoryStore.BOTH` với cơ chế hòa trộn ngữ cảnh động giữa chi tiết sự kiện (Episodic) và tri thức tóm tắt (Semantic) thay cho lọc từ khóa cứng.")
    add_bullet(doc, "Nâng cấp tầng truy xuất bằng tìm kiếm lai (BM25 + Dense Vector), mô hình xếp hạng lại Cross-Encoder và đồ thị thực thể thời gian nhằm phá vỡ ngưỡng trần hiện tại của nhóm `Cat 1 Multi-hop` và `Cat 2 Temporal`.")
    add_bullet(doc, "Mở rộng Semantic Store từ tóm tắt theo lô sang hợp nhất tri thức có xử lý cập nhật và xung đột sự kiện theo thời gian (Belief Revision).")
    add_bullet(doc, "Chuẩn hóa 100% tiếng Anh cho prompt Trọng tài Tầng 2, bổ sung baseline đối chứng `C4 + Adaptive-k (K_min=3)` và cấu hình hạ ngưỡng tĩnh `C4 (θ = 0,44)`, chuyển sang giám khảo mở đồng nhất thay cho Proxy và đánh giá đầy đủ `C9` trên Lát cắt 2.")

    # =========================================================================
    # TÀI LIỆU THAM KHẢO [1]..[27] (gắn Bookmark ref_1..ref_27)
    # =========================================================================
    add_h1(doc, "TÀI LIỆU THAM KHẢO")
    for ref_idx, ref_line in enumerate(parse_ieee_refs(), start=1):
        p_ref = doc.add_paragraph(style="Normal")
        p_ref.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_ref.paragraph_format.left_indent = Cm(0.8)
        p_ref.paragraph_format.first_line_indent = Cm(-0.8)
        p_ref.paragraph_format.line_spacing = 1.25
        p_ref.paragraph_format.space_after = Pt(5)
        bm_start = OxmlElement("w:bookmarkStart")
        bm_start.set(qn("w:id"), str(1000 + ref_idx))
        bm_start.set(qn("w:name"), f"ref_{ref_idx}")
        p_ref._p.get_or_add_pPr().addnext(bm_start)
        add_rich_runs(p_ref, ref_line, size_pt=12.5, color_hex="000000", link_citations=False)
        bm_end = OxmlElement("w:bookmarkEnd")
        bm_end.set(qn("w:id"), str(1000 + ref_idx))
        p_ref._p.append(bm_end)

    # =========================================================================
    # PHỤ LỤC A, B, C
    # =========================================================================
    add_h1(doc, "PHỤ LỤC")
    txt06 = read_text("06_ket_luan_tltk_va_phu_luc.md")
    app_sec = txt06.split("# PHỤ LỤC")[1].split("> **[PHIẾU TỰ PHẢN BIỆN")[0]

    add_h2(doc, "Phụ lục A. Nguyên văn các câu lệnh (Prompts) dùng trong thực nghiệm")
    add_p(doc, "Toàn bộ prompt dùng cho Trọng tài Tầng 2 (TA-ARE), Giám khảo (LLM Judge) và Mô hình sinh (Generator) được trích nguyên văn từ mã nguồn đóng băng để bảo đảm khả năng tái lập.")
    a_part = app_sec.split("## Phụ lục B.")[0]
    for sb in re.split(r"(?=^### A\.\d+\.)", a_part, flags=re.M):
        m_sub = re.match(r"^### (A\.\d+\..+)", sb.strip())
        if not m_sub:
            continue
        add_h3(doc, clean_inline_math_and_md(m_sub.group(1), keep_emphasis=False))
        for line in sb.splitlines():
            if line.strip().startswith("- **"):
                add_p(doc, clean_inline_math_and_md(line.strip()[2:], keep_emphasis=True), indent_cm=0.5, size_pt=11.5, space_after=3)
        code_m = re.search(r"```text\n(.*?)\n```", sb, flags=re.S)
        if code_m:
            tbl_code = doc.add_table(rows=1, cols=1)
            tbl_code.alignment = WD_TABLE_ALIGNMENT.CENTER
            tbl_code.autofit = False
            set_table_borders(tbl_code, val="single", sz="4", color="000000")
            set_row_cant_split(tbl_code.rows[0])
            cc = tbl_code.cell(0, 0)
            cc.width = Cm(15.5)
            set_cell_white(cc)
            set_cell_margins(cc, top_dxa=80, bottom_dxa=80, left_dxa=110, right_dxa=110)
            for idx_cl, cl in enumerate(code_m.group(1).splitlines()):
                p_c = cc.paragraphs[0] if idx_cl == 0 else cc.add_paragraph()
                p_c.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p_c.paragraph_format.first_line_indent = Cm(0)
                p_c.paragraph_format.line_spacing = 1.1
                p_c.paragraph_format.space_before = Pt(0)
                p_c.paragraph_format.space_after = Pt(1)
                rc = p_c.add_run(cl)
                set_run_font(rc, size_pt=10, color_hex="000000")
            add_p(doc, "", indent_cm=0, size_pt=10, space_after=4)

    add_h2(doc, "Phụ lục B. Bảng truy vết cơ sở khoa học cho các quyết định thiết kế và thực nghiệm")
    add_p(doc, "Bảng tổng hợp đầy đủ 43 dòng truy vết cơ sở khoa học cho các quyết định thiết kế và thực nghiệm của đề tài (ba nguồn chưa xác minh toàn văn BalanceRAG, Haystack TopPSampler, Jev-Mem không đưa vào Tài liệu tham khảo chính thức).")
    b_lines = app_sec.split("## Phụ lục B.")[1].split("## Phụ lục C.")[0].splitlines()
    for i, l in enumerate(b_lines):
        if l.strip().startswith("| Dòng |"):
            b_hdr, b_rows, _ = parse_md_table(b_lines, i)
            if len(b_rows) != 43:
                raise RuntimeError(f"Expected 43 rows in Appendix B, got {len(b_rows)}")
            b_rows_clean = []
            for row in b_rows:
                cleaned_row = []
                for cell in row:
                    c = cell.replace("*(gộp 2 mục trùng Dòng 18 trong SSOT)*", "").replace("(gộp 2 mục trùng Dòng 18 trong SSOT)", "")
                    c = c.replace("compare_c3_judge_sources.py & `audit_draft_v2_forensics.py`", "compare_c3_judge_sources.py & kiểm toán ngoại tuyến trên nhật ký JSONL")
                    c = c.replace("`compare_c3_judge_sources.py` & `audit_draft_v2_forensics.py`", "`compare_c3_judge_sources.py` & kiểm toán ngoại tuyến trên nhật ký JSONL")
                    c = c.replace("(`audit_draft_v2_forensics.py`)", "(kiểm toán ngoại tuyến trên nhật ký JSONL)")
                    c = c.replace("audit_draft_v2_forensics.py", "kiểm toán ngoại tuyến trên nhật ký JSONL")
                    cleaned_row.append(re.sub(r"\s{2,}", " ", c).strip())
                b_rows_clean.append(cleaned_row)
            add_white_table(doc, None, None, b_hdr, b_rows_clean, col_widths_cm=[1.0, 4.8, 5.3, 4.4], font_size_pt=10.0)
            break

    add_h2(doc, "Phụ lục C. Danh mục mã nguồn, kịch bản chạy và tệp nhật ký tái lập")
    c_lines = app_sec.split("## Phụ lục C.")[1].splitlines()
    for i, l in enumerate(c_lines):
        if l.strip().startswith("| Thành phần |"):
            c_hdr, c_rows, _ = parse_md_table(c_lines, i)
            c_rows_clean = []
            for row in c_rows:
                joined = " ".join(row)
                if "SSOT" in joined or "draft_v2" in joined:
                    continue
                cleaned_row = []
                for cell in row:
                    c = cell.replace("`data/FINAL_RESULTS_SUMMARY.md`, ", "").replace(", `data/FINAL_RESULTS_SUMMARY.md`", "")
                    c = c.replace("data/FINAL_RESULTS_SUMMARY.md, ", "").replace(", data/FINAL_RESULTS_SUMMARY.md", "")
                    cleaned_row.append(re.sub(r"\s{2,}", " ", c).strip())
                c_rows_clean.append(cleaned_row)
            add_white_table(doc, None, None, c_hdr, c_rows_clean, col_widths_cm=[3.2, 6.1, 6.2], font_size_pt=10.0)
            break


def apply_all_table_patches(all_tables: Dict) -> None:
    def _clean_tbl_text(s: str) -> str:
        s = s.replace("`data/FINAL_RESULTS_SUMMARY.md`", "bảng tổng hợp nghiệm thu Lát cắt 1")
        s = s.replace("data/FINAL_RESULTS_SUMMARY.md", "bảng tổng hợp nghiệm thu Lát cắt 1")
        s = s.replace("`FINAL_RESULTS_SUMMARY.md`", "bảng tổng hợp nghiệm thu Lát cắt 1")
        s = s.replace("FINAL_RESULTS_SUMMARY.md", "bảng tổng hợp nghiệm thu Lát cắt 1")
        s = s.replace("audit_draft_v2_forensics.py", "kiểm toán ngoại tuyến trên nhật ký chạy")
        return s

    for tid, (cap, hdr, rows, note) in list(all_tables.items()):
        hdr = [_clean_tbl_text(h) for h in hdr]
        rows = [[_clean_tbl_text(c) for c in row] for row in rows]
        note = _clean_tbl_text(note) if note else note
        all_tables[tid] = (_clean_tbl_text(cap), hdr, rows, note)

    # Patch Bảng 2.1: clarify max_output_tokens = 3 and replace Dòng XX with Phụ lục B
    cap21, h21, r21, n21 = all_tables["Bảng 2.1"]
    r21_fixed = []
    for row in r21:
        new_row = []
        for idx_c, c in enumerate(row):
            c = c.replace("max_tok=3", "max_output_tokens = 3")
            if idx_c == 3:
                c = re.sub(r"Đồng bộ code Dòng \d+", "Đồng bộ mã nguồn (Phụ lục B)", c)
                c = re.sub(r",\s*Dòng\s+[0-9,\s]+", " (Phụ lục B)", c)
                c = re.sub(r"Dòng\s+[0-9,\s]+", "Phụ lục B", c)
            new_row.append(c)
        r21_fixed.append(new_row)
    all_tables["Bảng 2.1"] = (cap21, h21, r21_fixed, n21)

    # Patch Bảng 4.2: C3 (Score Cutoff) -> C3 (Relative Cutoff α=0,85)
    cap42, h42, r42, n42 = all_tables["Bảng 4.2"]
    r42_fixed = [[c.replace("(Score Cutoff)", "(Relative Cutoff α=0,85)") for c in row] for row in r42]
    all_tables["Bảng 4.2"] = (cap42, h42, r42_fixed, n42)

    # Patch Bảng 4.3: (Dòng 19) -> (Phụ lục B)
    cap43, h43, r43, n43 = all_tables["Bảng 4.3"]
    h43_fixed = [h.replace("(Dòng 19)", "(Phụ lục B)") for h in h43]
    all_tables["Bảng 4.3"] = (cap43, h43_fixed, r43, n43)

    # Patch Bảng 4.7: add note explaining ¹ superscript
    cap47, h47, r47, _ = all_tables["Bảng 4.7"]
    all_tables["Bảng 4.7"] = (
        cap47, h47, r47,
        "(Ghi chú: ¹ Số liệu đối chiếu từ vòng quét sàn cũ trên tập Dev [dev_kmin_sweep_summary.json]; bản cũ N=5, K_min=1 chịu ảnh hưởng lỗi Double-Truncation nên avg_k thực tế là 1,01.)"
    )

    # Patch Bảng 4.10: fix duplicated phrase & add ¹ footnote matching Bảng 4.1
    cap410, h410, r410, _ = all_tables["Bảng 4.10"]
    all_tables["Bảng 4.10"] = (
        cap410, h410, r410,
        "(Ghi chú: Số liệu C1–C6 giữ nguyên theo bảng tổng hợp nghiệm thu Lát cắt 1; C9 tính với cùng phương pháp Cluster Bootstrap B=1.000, seed=42, tỷ lệ mẫu thực đo của C9 là 739/1.782 = 41,47%, Completion tokens TB 13,5. ¹ Tệp stage_c_run1_results.jsonl không lưu cột episodes_retrieved cho C3 nên giữ 3,89 theo bảng nghiệm thu; mô phỏng ngoại tuyến cho avg_k = 3,62.)"
    )


def main() -> None:
    all_tables: Dict = {}
    for fn in [
        "02_chuong_1_co_so_ly_thuyet_va_tong_quan.md",
        "03_chuong_2_thiet_ke_kien_truc_v3.md",
        "04_chuong_3_cai_dat_va_phuong_phap_thuc_nghiem.md",
        "05_chuong_4_ket_qua_thuc_nghiem_va_phan_tich.md",
    ]:
        all_tables.update(extract_named_tables(fn))

    apply_all_table_patches(all_tables)

    doc = Document(TEMPLATE_DOCX)
    enable_update_fields_on_open(doc)

    # Configure base styles cleanly in Times New Roman #000000
    configure_style(doc.styles["Normal"], size_pt=13, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.3, space_before=0, space_after=6, first_indent_cm=1.0)
    configure_style(doc.styles["Heading 1"], size_pt=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.25, space_before=0, space_after=12, first_indent_cm=0.0, keep_with_next=True, page_break_before=True)
    configure_style(doc.styles["Heading 2"], size_pt=13, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.25, space_before=12, space_after=6, first_indent_cm=0.0, keep_with_next=True, page_break_before=False)
    configure_style(doc.styles["Heading 3"], size_pt=13, bold=True, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.25, space_before=8, space_after=4, first_indent_cm=0.0, keep_with_next=True, page_break_before=False)
    configure_style(doc.styles["Heading 4"], size_pt=13, bold=False, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.25, space_before=6, space_after=4, first_indent_cm=0.0, keep_with_next=True, page_break_before=False)

    preserve_author_cover_and_reset_body(doc)
    build_section_2_admin_sheets(doc)
    build_section_3_front_matter(doc, all_tables)
    build_section_4_body(doc, all_tables)

    import sys
    out_path = sys.argv[1] if len(sys.argv) > 1 else FINAL_DOCX
    doc.save(out_path)
    print(f"[OK] Saved {out_path}")


if __name__ == "__main__":
    main()
