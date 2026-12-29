"""
Generate:
  1. draft_v2/BANG_TRA_CITE_KEY_IEEE.md
  2. draft_v2/TLCN_Suon_TuViet_HCMUTE.docx

Reads directly from audited files in draft_v2/ (01..06) without mutating any
existing source/draft/data files.
"""

import os
import re
from typing import Dict, List, Optional, Tuple

import docx
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

BASE_DIR = r"c:\ncTLCN"
DRAFT_V2_DIR = os.path.join(BASE_DIR, "draft_v2")
DOCX_OUT = os.path.join(DRAFT_V2_DIR, "TLCN_Suon_TuViet_HCMUTE.docx")
CITE_KEY_OUT = os.path.join(DRAFT_V2_DIR, "BANG_TRA_CITE_KEY_IEEE.md")

# Exact 1-to-1 mapping for [1]..[27] verified in draft_v2/06_ket_luan_tltk_va_phu_luc.md
CITE_METADATA: List[Tuple[int, str, str, str]] = [
    (1, "liu2024", "Lost in the Middle (TACL 2024)", "Dòng 33"),
    (2, "du2026", "Khảo sát Memory for Autonomous LLM Agents", "Dòng 16"),
    (3, "mcclelland1995", "Thuyết CLS gốc (Psychol. Rev. 1995)", "Dòng 32"),
    (4, "oreilly2011", "Complementary Learning Systems (Cogn. Sci. 2011)", "Dòng 32"),
    (5, "hema", "Kiến trúc HEMA (Episodic + Compact Memory + SoS)", "Dòng 5, 6, 7, 8, 18, 22"),
    (6, "cranimem", "CraniMem — Cổng ghi + bộ nhớ giới hạn (ICLR 2026)", "Dòng 1"),
    (7, "ms2026", "Kerestecioglu et al. — Cảnh báo gộp cụm quá mức (Microsoft 2026)", "Dòng 7, 8, 18"),
    (8, "fluxmem", "FluxMem — Cấu trúc bộ nhớ thích ứng", "Dòng 4"),
    (9, "selfrag", "Self-RAG — Tự phản ánh & token truy xuất (ICLR 2024)", "Dòng 34"),
    (10, "flare", "FLARE — Truy xuất chủ động dự đoán câu tiếp (EMNLP 2023)", "Dòng 35"),
    (11, "adaptiverag", "Adaptive-RAG — Định tuyến theo độ phức tạp câu hỏi (NAACL 2024)", "Dòng 36"),
    (12, "frugalgpt", "FrugalGPT — Nguyên lý phân tầng Cascade rẻ trước, đắt sau", "Dòng 3"),
    (13, "jra2026", "Judge, Retrieve, or Abstain — Hiệu chuẩn 2 ngưỡng rủi ro (COLM 2026)", "Dòng 2"),
    (14, "beyond2026", "Beyond Self-Knowledge — Bẫy chi phí thăm dò +28,2% & UQ", "Dòng 4"),
    (15, "uq2026", "UQ Survey for LLM Agents — Hệ thống hóa định lượng độ bất định", "Dòng 17"),
    (16, "loghmani2026", "Semantic Entanglement — Chồng lấn ngữ nghĩa & nén khoảng cách cosine", "Dòng 4"),
    (17, "ericsson2025", "Roychowdhury et al. — Phân bố điểm embedding hẹp trong RAG", "Dòng 4"),
    (18, "mirage", "The Magnitude Mirage — Ảo ảnh độ lớn điểm số & tín hiệu Score Gap", "Dòng 10"),
    (19, "adaptivek", "Adaptive-k — Cắt ngữ cảnh một lượt theo Steepest Drop Gap (EMNLP 2025)", "Dòng 11, 29"),
    (20, "smartsearch", "SmartSearch — Ranking & Score Cutoff tương đối s_i ≥ α·s_1", "Dòng 9"),
    (21, "tigrag", "TIGRAG — Ngưỡng tích lũy khối lượng điểm số Eq (3.9)", "Dòng 37"),
    (22, "nucleus", "Nucleus Sampling — Nguồn gốc khái niệm cắt tích lũy Top-p (ICLR 2020)", "Dòng 38"),
    (23, "retrievalqa", "RetrievalQA — Thiết kế prompt TA-ARE & cảnh báo Yes/No thô", "Dòng 14"),
    (24, "locomo", "Benchmark LoCoMo & 5 phân nhóm nhiệm vụ (ACL 2024)", "Dòng 13, 19, 22"),
    (25, "longmemeval", "Benchmark LongMemEval-S & tập OOD đa phiên (ICLR 2025)", "Dòng 12, 30"),
    (26, "epicache", "EpiCache — Cảnh báo tăng điểm ảo trên nhóm Adversarial/Abstention", "Dòng 15"),
    (27, "dror2018", "Dror et al. — Kiểm định ý nghĩa thống kê & Cluster Bootstrap (ACL 2018)", "Dòng 25, 27"),
]
NUM_TO_KEY: Dict[int, str] = {num: key for num, key, _, _ in CITE_METADATA}


# ---------------------------------------------------------------------------
# Text & Markdown Parsing Helpers
# ---------------------------------------------------------------------------

def read_text(rel_path: str) -> str:
    with open(os.path.join(DRAFT_V2_DIR, rel_path), "r", encoding="utf-8") as f:
        return f.read()


def parse_ieee_refs_from_06() -> Dict[int, str]:
    txt = read_text("06_ket_luan_tltk_va_phu_luc.md")
    sec = txt.split("# TÀI LIỆU THAM KHẢO")[1].split("# PHỤ LỤC")[0]
    refs: Dict[int, str] = {}
    for line in sec.splitlines():
        m = re.match(r"^\[(\d+)\]\s+(.+)$", line.strip())
        if m:
            refs[int(m.group(1))] = m.group(2).strip()
    if len(refs) != 27:
        raise RuntimeError(f"Expected 27 IEEE references in 06, found {len(refs)}")
    return refs


def replace_numeric_citations_with_keys(text: str) -> str:
    """Convert numeric citations [n] (1..27) to [@key], preserving intervals/labels."""
    def repl(match: re.Match) -> str:
        n = int(match.group(1))
        if n in NUM_TO_KEY:
            return f"[@{NUM_TO_KEY[n]}]"
        return match.group(0)

    return re.sub(r"(?<!\[)\[(\d{1,2})\](?!\()", repl, text)


def clean_inline_math_and_md(text: str, convert_cites: bool = True, keep_emphasis: bool = False) -> str:
    """Convert inline LaTeX formulas into readable Unicode for clean Word text/tables."""
    if convert_cites:
        text = replace_numeric_citations_with_keys(text)

    # Remove markdown links [label](url) -> label
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)

    # LaTeX replacements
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
        (r"k\^\*", "k*"),
    ]
    for pat, rep in replacements:
        text = re.sub(pat, rep, text)

    # Clean remaining LaTeX $ delimiters and braces
    text = text.replace("$", "")
    text = text.replace(r"\{", "{").replace(r"\}", "}")
    text = text.replace("`", "")
    text = text.replace("&nbsp;", " ")
    text = re.sub(r"\\([\[\]()*])", r"\1", text)

    if not keep_emphasis:
        text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
        text = re.sub(r"\*(.+?)\*", r"\1", text)

    return re.sub(r"\s{2,}", " ", text).strip()


def parse_md_table(lines: List[str], start_idx: int) -> Tuple[List[str], List[List[str]], int]:
    """Parse a GitHub-flavored markdown table starting at start_idx."""
    def split_row(raw: str) -> List[str]:
        s = raw.strip()
        if s.startswith("|"):
            s = s[1:]
        if s.endswith("|"):
            s = s[:-1]
        return [c.strip() for c in s.split("|")]

    headers = split_row(lines[start_idx])
    idx = start_idx + 2  # skip separator row | :--- | ... |
    rows: List[List[str]] = []
    while idx < len(lines):
        s = lines[idx].strip()
        if not s.startswith("|"):
            break
        rows.append(split_row(s))
        idx += 1
    return headers, rows, idx


def extract_named_tables(rel_path: str) -> Dict[str, Tuple[str, List[str], List[List[str]], Optional[str]]]:
    """Extract all **Bảng X.Y. Title** blocks + following markdown table + optional note."""
    txt = read_text(rel_path)
    body = txt.split("> **[PHIẾU TỰ PHẢN BIỆN")[0]
    lines = body.splitlines()
    results: Dict[str, Tuple[str, List[str], List[List[str]], Optional[str]]] = {}
    i = 0
    while i < len(lines):
        m = re.match(r"^\*\*(Bảng\s+\d+\.\d+)\.\s*(.+?)\*\*$", lines[i].strip())
        if m:
            tbl_id = m.group(1).strip()
            caption = clean_inline_math_and_md(m.group(2).strip(), convert_cites=False)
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
                    note = clean_inline_math_and_md(lines[k].strip(), convert_cites=True)
                results[tbl_id] = (caption, headers, rows, note)
                i = next_idx
                continue
        i += 1
    return results


def extract_figures(rel_path: str) -> Dict[str, Tuple[str, str]]:
    """Extract > `[CHÈN HÌNH X.Y: ...]` placeholder descriptions and **Hình X.Y. Title** captions."""
    txt = read_text(rel_path)
    body = txt.split("> **[PHIẾU TỰ PHẢN BIỆN")[0]
    lines = body.splitlines()
    figs: Dict[str, Tuple[str, str]] = {}
    pending_desc: Optional[str] = None
    for line in lines:
        s = line.strip()
        if "[CHÈN HÌNH" in s:
            pending_desc = re.sub(r"^>\s*`?\[|\]`?$", "", s).strip()
        m = re.match(r"^\*\*(Hình\s+\d+\.\d+)\.\s*(.+?)\*\*$", s)
        if m:
            fig_id = m.group(1).strip()
            cap = clean_inline_math_and_md(m.group(2).strip(), convert_cites=False)
            figs[fig_id] = (cap, pending_desc or f"CHÈN {fig_id}: {cap}")
            pending_desc = None
    return figs


# ---------------------------------------------------------------------------
# Write BANG_TRA_CITE_KEY_IEEE.md
# ---------------------------------------------------------------------------

def build_cite_key_markdown() -> None:
    ieee_refs = parse_ieee_refs_from_06()
    lines = [
        "# BẢNG TRA MÃ TRÍCH DẪN NHANH CITE-KEY (CHUẨN IEEE)",
        "",
        "> **Hướng dẫn sử dụng khi tự viết trong `TLCN_Suon_TuViet_HCMUTE.docx`:**",
        "> - Khi viết nháp trong Word, chỉ cần gõ mã ngắn gọn dạng `[@key]` (ví dụ `[@liu2024]`, `[@hema]`, `[@adaptivek]`) đúng theo các hộp gợi ý.",
        "> - Sau khi hoàn tất toàn văn, rà soát thứ tự xuất hiện đầu tiên của từng `[@key]` để đánh số liên tục `[1]`, `[2]`, ... và dán nguyên văn dòng **Trích dẫn IEEE đầy đủ** tương ứng vào mục `TÀI LIỆU THAM KHẢO`.",
        "> - Toàn bộ 27 bài báo dưới đây đã **đọc toàn văn** từ PDF gốc / xác minh DOI–arXiv trong `BANG_TRUY_VET_CO_SO.md` và được phép trích dẫn chính thức.",
        "",
        "| STT Gốc | Cite-Key | Tên ngắn / Nội dung chính | Dòng truy vết | Trích dẫn IEEE đầy đủ |",
        "| :---: | :--- | :--- | :---: | :--- |",
    ]
    for num, key, short_name, trace_row in CITE_METADATA:
        full_ref = ieee_refs[num]
        lines.append(f"| `[{num}]` | `[@{key}]` | {short_name} | {trace_row} | {full_ref} |")

    lines.extend([
        "",
        "---",
        "",
        "## CẢNH BÁO: 3 NGUỒN CẤM TRÍCH VÀO TÀI LIỆU THAM KHẢO CHÍNH THỨC",
        "",
        "Theo Mục 2 `QUY_TAC_NGHIEN_CUU_AGENT.md` và kết quả kiểm toán `99_BANG_KIEM_TOAN_TONG_THE.md`, **tuyệt đối KHÔNG tạo Cite-Key và KHÔNG đưa vào danh mục IEEE `[1]–[N]`** ba nguồn sau:",
        "",
        "1. **`BalanceRAG` (`arXiv:2605.20084`, Dòng 2):** Hiện mới ở trạng thái *\"Đã đọc trích đoạn\"*, chưa xác minh toàn văn.",
        "2. **`Haystack TopPSampler` (`deepset.ai`, repo `github.com/deepset-ai/haystack`, Dòng 37–38):** Tài liệu kỹ thuật công nghiệp, chưa xác minh version/API chính xác và không phải bài báo bình duyệt học thuật.",
        "3. **`Jev-Mem` (`arXiv:2609.23986`, Jiang et al., 2026, Dòng 31):** Không có tệp PDF toàn văn trên đĩa trong `C:\\ncTLCN\\`; cấu hình thử nghiệm `C7-Jev` đã **chính thức dừng triển khai** ở Phiên 26 (chỉ được nhắc tên lý do dừng trong văn bản Chương 3 / Mở đầu, không trích vào TLTK).",
        "",
    ])
    with open(CITE_KEY_OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"[OK] Wrote {CITE_KEY_OUT} ({len(CITE_METADATA)} Cite-Keys + 3 banned warnings)")


# ---------------------------------------------------------------------------
# python-docx XML Helpers (HCMUTE Formatting)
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
    # Remove any themeColor so Word never applies blue accent color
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


def setup_a4_section(section) -> None:
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(3.5)
    section.right_margin = Cm(2.0)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.header_distance = Cm(1.25)
    section.footer_distance = Cm(1.25)


def set_section_page_numbering(section, fmt: Optional[str] = None, start: int = 1) -> None:
    """Configure footer page numbering: None (unnumbered), 'lowerRoman', or 'decimal'."""
    sectPr = section._sectPr
    # Remove existing pgNumType if present
    for existing in sectPr.findall(qn("w:pgNumType")):
        sectPr.remove(existing)
    if fmt is None:
        section.footer.is_linked_to_previous = False
        return
    pgNumType = OxmlElement("w:pgNumType")
    pgNumType.set(qn("w:fmt"), fmt)
    pgNumType.set(qn("w:start"), str(start))
    sectPr.append(pgNumType)

    section.footer.is_linked_to_previous = False
    footer = section.footer
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    add_page_field(p)


def add_page_field(paragraph) -> None:
    for part in ("begin", "instr", "separate", "placeholder", "end"):
        r = paragraph.add_run()
        set_run_font(r, size_pt=12, bold=False, italic=False, color_hex="000000")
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
        set_run_font(r, size_pt=12, bold=False, italic=(part == "placeholder"), color_hex=("666666" if part == "placeholder" else "000000"))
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
            r.text = "[Nhấp chuột phải vào vùng này -> Update Field -> Update entire table để Word tự sinh Mục lục]"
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


def set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top_dxa=90, bottom_dxa=90, left_dxa=120, right_dxa=120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in [("top", top_dxa), ("bottom", bottom_dxa), ("left", left_dxa), ("right", right_dxa)]:
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def set_table_borders(table, val="single", sz="4", color="808080") -> None:
    tblPr = table._tbl.tblPr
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
    # 1 cm ≈ 567 twips
    trHeight.set(qn("w:val"), str(int(cm_height * 567)))
    trHeight.set(qn("w:hRule"), "atLeast")
    trPr.append(trHeight)


def add_rich_runs(paragraph, text: str, size_pt=13, base_bold=False, base_italic=False, color_hex="000000"):
    """Parse **bold** and *italic* segments safely into Word runs after LaTeX/citation cleanup."""
    tokens = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
            r = paragraph.add_run(tok[2:-2])
            set_run_font(r, size_pt=size_pt, bold=True, italic=base_italic, color_hex=color_hex)
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            r = paragraph.add_run(tok[1:-1])
            set_run_font(r, size_pt=size_pt, bold=base_bold, italic=True, color_hex=color_hex)
        else:
            r = paragraph.add_run(tok)
            set_run_font(r, size_pt=size_pt, bold=base_bold, italic=base_italic, color_hex=color_hex)


# ---------------------------------------------------------------------------
# Document Block Builders
# ---------------------------------------------------------------------------

def add_h1(doc: Document, text: str, page_break_before: Optional[bool] = None):
    p = doc.add_paragraph(style="Heading 1")
    if page_break_before is not None:
        p.paragraph_format.page_break_before = page_break_before
    r = p.add_run(text.upper())
    set_run_font(r, size_pt=14, bold=True, italic=False, color_hex="000000")
    return p


def add_h2(doc: Document, text: str):
    p = doc.add_paragraph(style="Heading 2")
    r = p.add_run(text)
    set_run_font(r, size_pt=13, bold=True, italic=False, color_hex="000000")
    return p


def add_h3(doc: Document, text: str):
    p = doc.add_paragraph(style="Heading 3")
    r = p.add_run(text)
    set_run_font(r, size_pt=13, bold=True, italic=True, color_hex="000000")
    return p


def add_h4(doc: Document, text: str):
    p = doc.add_paragraph(style="Heading 4")
    r = p.add_run(text)
    set_run_font(r, size_pt=13, bold=False, italic=True, color_hex="000000")
    return p


def add_normal_p(doc: Document, text: str, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                 indent_cm=1.0, size_pt=13, color_hex="000000", space_after=6, keep_with_next=False):
    p = doc.add_paragraph(style="Normal")
    pf = p.paragraph_format
    pf.alignment = align
    pf.first_line_indent = Cm(indent_cm)
    pf.space_after = Pt(space_after)
    pf.keep_with_next = keep_with_next
    add_rich_runs(p, text, size_pt=size_pt, base_bold=bold, base_italic=italic, color_hex=color_hex)
    return p


def add_guidance_and_prompt_box(
    doc: Document,
    main_points: List[str],
    key_numbers: Optional[str] = None,
    cite_keys: Optional[str] = None,
    audit_warning: Optional[str] = None,
) -> None:
    """Insert a shaded 1-cell hint box (11pt italic #444444) + 1 Normal prompt line."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl, val="single", sz="4", color="BFBFBF")
    set_row_cant_split(tbl.rows[0])

    cell = tbl.cell(0, 0)
    cell.width = Cm(15.5)
    set_cell_shading(cell, "F2F2F2")
    set_cell_margins(cell, top_dxa=90, bottom_dxa=90, left_dxa=140, right_dxa=140)

    def add_box_line(prefix: str, content: str, is_first: bool = False):
        p = cell.paragraphs[0] if is_first else cell.add_paragraph()
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(2)
        r1 = p.add_run(prefix)
        set_run_font(r1, size_pt=11, bold=True, italic=True, color_hex="444444")
        r2 = p.add_run(content)
        set_run_font(r2, size_pt=11, bold=False, italic=True, color_hex="444444")

    for idx, pt_txt in enumerate(main_points):
        add_box_line("• Ý chính: " if idx == 0 else "• ", pt_txt, is_first=(idx == 0))
    if key_numbers:
        add_box_line("• Số liệu bắt buộc: ", key_numbers)
    if cite_keys:
        add_box_line("• Cite-Key gợi ý: ", cite_keys)
    if audit_warning:
        add_box_line("• Cảnh báo Audit V2: ", audit_warning)

    p_write = doc.add_paragraph(style="Normal")
    p_write.paragraph_format.first_line_indent = Cm(1.0)
    p_write.paragraph_format.space_before = Pt(4)
    p_write.paragraph_format.space_after = Pt(8)
    r_w = p_write.add_run("[Viết nội dung của bạn tại đây...]")
    set_run_font(r_w, size_pt=13, bold=False, italic=True, color_hex="666666")


def add_data_table(
    doc: Document,
    tbl_id: Optional[str],
    caption: Optional[str],
    headers: List[str],
    rows: List[List[str]],
    note: Optional[str] = None,
    col_widths_cm: Optional[List[float]] = None,
    font_size_pt: float = 10.5,
) -> None:
    """Render a Word table with caption ABOVE (keep_with_next), tblHeader, cantSplit, clean Unicode."""
    if tbl_id and caption:
        p_cap = doc.add_paragraph(style="Normal")
        p_cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.first_line_indent = Cm(0)
        p_cap.paragraph_format.space_before = Pt(8)
        p_cap.paragraph_format.space_after = Pt(4)
        p_cap.paragraph_format.keep_with_next = True
        r_cap = p_cap.add_run(f"{tbl_id}. {caption}")
        set_run_font(r_cap, size_pt=12, bold=True, italic=False, color_hex="000000")

    ncols = len(headers)
    tbl = doc.add_table(rows=1 + len(rows), cols=ncols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl, val="single", sz="4", color="7F7F7F")

    if col_widths_cm is None:
        w = round(15.5 / ncols, 2)
        col_widths_cm = [w] * ncols

    # Header row
    hdr_row = tbl.rows[0]
    set_row_header(hdr_row)
    set_row_cant_split(hdr_row)
    for c_idx, h_text in enumerate(headers):
        cell = hdr_row.cells[c_idx]
        cell.width = Cm(col_widths_cm[c_idx])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, "E6E6E6")
        set_cell_margins(cell, top_dxa=70, bottom_dxa=70, left_dxa=80, right_dxa=80)
        p = cell.paragraphs[0]
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        clean_h = clean_inline_math_and_md(h_text, convert_cites=True, keep_emphasis=False)
        r = p.add_run(clean_h)
        set_run_font(r, size_pt=font_size_pt, bold=True, italic=False, color_hex="000000")

    # Data rows
    for r_idx, row_vals in enumerate(rows):
        row = tbl.rows[r_idx + 1]
        set_row_cant_split(row)
        for c_idx in range(ncols):
            val = row_vals[c_idx] if c_idx < len(row_vals) else ""
            cell = row.cells[c_idx]
            cell.width = Cm(col_widths_cm[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top_dxa=55, bottom_dxa=55, left_dxa=75, right_dxa=75)
            p = cell.paragraphs[0]
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 or ncols <= 5 else WD_ALIGN_PARAGRAPH.CENTER
            if ncols >= 6 and c_idx == 0:
                p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            clean_v = clean_inline_math_and_md(val, convert_cites=True, keep_emphasis=True)
            add_rich_runs(p, clean_v, size_pt=font_size_pt, base_bold=False, base_italic=False, color_hex="000000")

    if note:
        p_note = doc.add_paragraph(style="Normal")
        p_note.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_note.paragraph_format.first_line_indent = Cm(0)
        p_note.paragraph_format.line_spacing = 1.15
        p_note.paragraph_format.space_before = Pt(3)
        p_note.paragraph_format.space_after = Pt(8)
        clean_n = clean_inline_math_and_md(note, convert_cites=True, keep_emphasis=False)
        r_n = p_note.add_run(clean_n)
        set_run_font(r_n, size_pt=10.5, bold=False, italic=True, color_hex="333333")
    else:
        p_sp = doc.add_paragraph(style="Normal")
        p_sp.paragraph_format.first_line_indent = Cm(0)
        p_sp.paragraph_format.space_before = Pt(0)
        p_sp.paragraph_format.space_after = Pt(4)


def add_figure_placeholder(doc: Document, fig_id: str, caption: str, desc: str) -> None:
    """Dashed-border frame ABOVE + centered bold-italic caption BELOW."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl, val="dashed", sz="8", color="595959")
    set_row_cant_split(tbl.rows[0])
    set_row_min_height(tbl.rows[0], 5.2)

    cell = tbl.cell(0, 0)
    cell.width = Cm(15.5)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    set_cell_margins(cell, top_dxa=180, bottom_dxa=180, left_dxa=200, right_dxa=200)

    p_box = cell.paragraphs[0]
    p_box.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_box.paragraph_format.first_line_indent = Cm(0)
    p_box.paragraph_format.line_spacing = 1.2
    p_box.paragraph_format.space_after = Pt(0)
    p_box.paragraph_format.keep_with_next = True
    r_b = p_box.add_run(f"[{clean_inline_math_and_md(desc, convert_cites=False)}]")
    set_run_font(r_b, size_pt=11, bold=False, italic=True, color_hex="595959")

    p_cap = doc.add_paragraph(style="Normal")
    p_cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.first_line_indent = Cm(0)
    p_cap.paragraph_format.space_before = Pt(4)
    p_cap.paragraph_format.space_after = Pt(10)
    r_cap = p_cap.add_run(f"{fig_id}. {caption}")
    set_run_font(r_cap, size_pt=12, bold=True, italic=True, color_hex="000000")


# ---------------------------------------------------------------------------
# Section Builders
# ---------------------------------------------------------------------------

def add_cover_page(doc: Document, is_secondary: bool = False) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl, val="double", sz="12", color="000000")
    set_row_cant_split(tbl.rows[0])
    set_row_min_height(tbl.rows[0], 23.8)

    cell = tbl.cell(0, 0)
    cell.width = Cm(15.5)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
    set_cell_margins(cell, top_dxa=300, bottom_dxa=300, left_dxa=260, right_dxa=260)

    def cpara(txt: str, size_pt: int, bold=False, italic=False, before=0, after=4):
        p = cell.paragraphs[0] if (len(cell.paragraphs) == 1 and not cell.paragraphs[0].text) else cell.add_paragraph()
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        r = p.add_run(txt)
        set_run_font(r, size_pt=size_pt, bold=bold, italic=italic, color_hex="000000")
        return p

    cpara("TRƯỜNG ĐẠI HỌC CÔNG NGHỆ KỸ THUẬT TP. HỒ CHÍ MINH", 13, bold=True, after=2)
    cpara("KHOA CÔNG NGHỆ THÔNG TIN", 14, bold=True, after=6)
    cpara("***************", 12, bold=True, after=40)
    cpara("TIỂU LUẬN CHUYÊN NGÀNH", 16, bold=True, before=20, after=28)
    cpara("KIẾN TRÚC BỘ NHỚ KÉP (DUAL-MEMORY) TÍCH HỢP RETRIEVAL GATING CHO AI AGENT", 16, bold=True, after=48)
    cpara("GIẢNG VIÊN HƯỚNG DẪN: [Họ và tên GVHD]", 13, bold=True, before=30, after=12)
    cpara("SINH VIÊN THỰC HIỆN:", 13, bold=True, after=4)
    cpara("Phạm Quốc Long — MSSV: 22110366", 13, bold=False, after=6)
    if is_secondary:
        cpara("Chuyên ngành: Trí Tuệ Nhân Tạo", 13, bold=False, after=36)
    else:
        cpara("", 13, after=48)
    cpara("Thành phố Hồ Chí Minh, tháng 12 năm 2026", 13, italic=True, before=60, after=0)


def add_review_sheet(doc: Document, role_upper: str, role_title: str, placeholder_name: str) -> None:
    hdr_tbl = doc.add_table(rows=1, cols=2)
    hdr_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr_tbl.autofit = False
    set_table_borders(hdr_tbl, val="none", sz="0", color="FFFFFF")

    left_w, right_w = Cm(6.5), Cm(9.0)
    c_l, c_r = hdr_tbl.cell(0, 0), hdr_tbl.cell(0, 1)
    c_l.width, c_r.width = left_w, right_w
    for c, lines in [
        (c_l, ["ĐH CÔNG NGHỆ KỸ THUẬT TP. HCM", "KHOA CÔNG NGHỆ THÔNG TIN", "*******"]),
        (c_r, ["CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", "Độc lập – Tự do – Hạnh phúc", "*******"]),
    ]:
        for idx, line in enumerate(lines):
            p = c.paragraphs[0] if idx == 0 else c.add_paragraph()
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(line)
            set_run_font(r, size_pt=12, bold=(idx != 1 or c == c_r), color_hex="000000")

    add_normal_p(doc, f"PHIẾU NHẬN XÉT CỦA {role_upper}", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent_cm=0, size_pt=14, space_after=10)
    add_normal_p(doc, "**Họ và tên Sinh viên:** Phạm Quốc Long          **MSSV:** 22110366", indent_cm=0, size_pt=13, space_after=4)
    add_normal_p(doc, "**Chuyên ngành:** Trí Tuệ Nhân Tạo", indent_cm=0, size_pt=13, space_after=4)
    add_normal_p(doc, "**Tên đề tài:** Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent", indent_cm=0, size_pt=13, space_after=4)
    add_normal_p(doc, f"**Họ và tên {role_title}:** {placeholder_name}", indent_cm=0, size_pt=13, space_after=10)

    add_normal_p(doc, "**NHẬN XÉT**", indent_cm=0, size_pt=13, space_after=6)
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
        add_normal_p(doc, label, indent_cm=0, size_pt=13, space_after=3)
        for _ in range(n_dots):
            add_normal_p(doc, dots, indent_cm=0, size_pt=12, space_after=3)

    add_normal_p(doc, "Tp. Hồ Chí Minh, ngày ... tháng ... năm 2026", italic=True, align=WD_ALIGN_PARAGRAPH.RIGHT, indent_cm=0, size_pt=12, space_after=2)
    add_normal_p(doc, role_title, bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT, indent_cm=0, size_pt=13, space_after=2)
    add_normal_p(doc, "(Ký và ghi rõ họ tên)", italic=True, align=WD_ALIGN_PARAGRAPH.RIGHT, indent_cm=0, size_pt=12, space_after=6)


def build_section_1(doc: Document) -> None:
    setup_a4_section(doc.sections[0])
    set_section_page_numbering(doc.sections[0], fmt=None)

    add_cover_page(doc, is_secondary=False)
    doc.add_page_break()
    add_cover_page(doc, is_secondary=True)
    doc.add_page_break()
    add_review_sheet(doc, "GIÁO VIÊN HƯỚNG DẪN", "Giáo viên hướng dẫn", "[Họ và tên GVHD]")
    doc.add_page_break()
    add_review_sheet(doc, "GIÁO VIÊN PHẢN BIỆN", "Giáo viên phản biện", "[Họ và tên GVPB]")


def build_section_2(doc: Document, all_tables: Dict, all_figs: Dict) -> None:
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_a4_section(sec2)
    set_section_page_numbering(sec2, fmt="lowerRoman", start=1)

    # 1. Lời cảm ơn (1 empty frame only)
    add_h1(doc, "LỜI CẢM ƠN", page_break_before=False)
    tbl_thx = doc.add_table(rows=1, cols=1)
    tbl_thx.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_thx.autofit = False
    set_table_borders(tbl_thx, val="single", sz="4", color="BFBFBF")
    set_row_min_height(tbl_thx.rows[0], 5.0)
    c_thx = tbl_thx.cell(0, 0)
    c_thx.width = Cm(15.5)
    c_thx.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    set_cell_margins(c_thx, top_dxa=140, bottom_dxa=140, left_dxa=160, right_dxa=160)
    p_t = c_thx.paragraphs[0]
    p_t.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t.paragraph_format.first_line_indent = Cm(0)
    r_t = p_t.add_run("[Tự viết Lời cảm ơn tại đây]")
    set_run_font(r_t, size_pt=13, italic=True, color_hex="666666")

    # 2. Đề cương TLCN + Kế hoạch thực hiện
    add_h1(doc, "ĐỀ CƯƠNG TIỂU LUẬN CHUYÊN NGÀNH")
    for line in [
        "**Trường:** Đại học Công nghệ Kỹ thuật TP. Hồ Chí Minh — **Khoa:** Công nghệ Thông tin",
        "**Họ và tên Sinh viên:** Phạm Quốc Long          **MSSV:** 22110366",
        "**Chuyên ngành:** Trí Tuệ Nhân Tạo",
        "**Thời gian thực hiện:** Học kỳ 1, Năm học 2026 – 2027 (từ tháng 09/2026 đến tháng 12/2026)",
        "**Tên đề tài:** *Kiến trúc bộ nhớ kép (Dual-Memory) tích hợp Retrieval Gating cho AI Agent*",
        "**Hình thức thực hiện:** Cá nhân (01 sinh viên).",
    ]:
        add_normal_p(doc, line, indent_cm=0, size_pt=13, space_after=4)

    add_h3(doc, "Nội dung thực hiện")
    for line in [
        "**1. Lý thuyết:**",
        "• Khảo sát thuyết Hệ thống Học tập Bổ sung (CLS Theory), phân tách Episodic Memory và Semantic Memory.",
        "• Khảo sát chu trình Write–Manage–Read trong bộ nhớ dài hạn AI Agent (HEMA, CraniMem, FluxMem, cảnh báo Microsoft Research).",
        "• Nghiên cứu truy xuất thích ứng (Self-RAG, FLARE, Adaptive-RAG), Cascade (FrugalGPT), UQ, Semantic Entanglement, Magnitude Mirage và cắt ngữ cảnh (Adaptive-k, SmartSearch, TIGRAG, Nucleus Sampling).",
        "• Lập Bảng truy vết cơ sở khoa học cho toàn bộ quyết định thiết kế.",
        "**2. Thực hành:**",
        "• Thiết kế, cài đặt Kiến trúc V3 (episodic_memory.py, semantic_memory.py, retrieval_gating.py, dual_memory_agent.py, qa_evaluator.py) và kiểm thử đơn vị (39/39 pass).",
        "• Hiệu chuẩn tham số trên tập Dev cô lập (182 câu LoCoMo) và đóng băng trước kiểm thử.",
        "• Đánh giá đối chứng (C1–C6) trên Lát cắt 1 (1.782 câu) và Lát cắt 2 OOD (400 câu), kèm Cluster Bootstrap, Paired Exact McNemar và Human Verification.",
        "• Chạy chuỗi thí nghiệm chẩn đoán B1, B1.5, B2 trên Dev và kiểm chứng đóng băng 1 lần C9 trên Lát cắt 1.",
    ]:
        add_normal_p(doc, line, indent_cm=0.5, size_pt=12.5, space_after=3)

    add_h3(doc, "Kế hoạch thực hiện")
    t01_lines = read_text("01_phan_hanh_chinh_va_mo_dau.md").splitlines()
    for i, l in enumerate(t01_lines):
        if l.strip().startswith("| Giai đoạn |"):
            kh_hdr, kh_rows, _ = parse_md_table(t01_lines, i)
            add_data_table(doc, None, None, kh_hdr, kh_rows, col_widths_cm=[2.6, 2.9, 6.2, 3.8], font_size_pt=10.5)
            break

    # 3. Mục lục tự động
    add_h1(doc, "MỤC LỤC")
    add_normal_p(doc, "[Nhấp chuột phải -> Update Field để cập nhật số trang tự động sau khi viết xong]", italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent_cm=0, size_pt=11, color_hex="666666", space_after=6)
    p_toc = doc.add_paragraph(style="Normal")
    p_toc.paragraph_format.first_line_indent = Cm(0)
    p_toc.paragraph_format.space_after = Pt(12)
    add_toc_field(p_toc)

    # 4. Danh mục hình ảnh
    add_h1(doc, "DANH MỤC HÌNH ẢNH")
    for fid in ["Hình 2.1", "Hình 2.2", "Hình 4.1", "Hình 4.2"]:
        cap, _ = all_figs[fid]
        add_normal_p(doc, f"**{fid}.** {cap}", indent_cm=0, size_pt=12.5, space_after=4)

    # 5. Danh mục bảng biểu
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
        add_normal_p(doc, f"**{tid}.** {cap}", indent_cm=0, size_pt=12, space_after=3)

    # 6. Danh mục từ viết tắt (25 từ A-Z)
    add_h1(doc, "DANH MỤC TỪ VIẾT TẮT")
    for i, l in enumerate(t01_lines):
        if l.strip().startswith("| Từ viết tắt |"):
            abbr_hdr, abbr_rows, _ = parse_md_table(t01_lines, i)
            add_data_table(doc, None, None, abbr_hdr, abbr_rows, col_widths_cm=[2.8, 6.2, 6.5], font_size_pt=11)
            break


def insert_tbl(doc: Document, all_tables: Dict, tid: str, col_widths_cm: Optional[List[float]] = None, font_size_pt: float = 10.0):
    cap, hdr, rows, note = all_tables[tid]
    add_data_table(doc, tid, cap, hdr, rows, note=note, col_widths_cm=col_widths_cm, font_size_pt=font_size_pt)


def insert_fig(doc: Document, all_figs: Dict, fid: str):
    cap, desc = all_figs[fid]
    add_figure_placeholder(doc, fid, cap, desc)


def build_section_3(doc: Document, all_tables: Dict, all_figs: Dict) -> None:
    sec3 = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_a4_section(sec3)
    set_section_page_numbering(sec3, fmt="decimal", start=1)

    # =====================================================================
    # PHẦN 1: MỞ ĐẦU
    # =====================================================================
    add_h1(doc, "PHẦN 1: MỞ ĐẦU", page_break_before=False)

    add_h2(doc, "1. Lý do chọn đề tài")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Nêu hạn chế của cửa sổ ngữ cảnh tĩnh khi hội thoại kéo dài: chi phí API tuyến tính & suy thoái chú ý ở đoạn giữa ngữ cảnh.",
            "Chỉ ra nhược điểm của chiến lược Always-Retrieve cổ điển (phình prompt, ô nhiễm ngữ cảnh do nhiễu từ khóa, tăng độ trễ).",
            "Đặt bài toán cốt lõi: cân bằng giữa khi nào truy xuất, khi nào bỏ qua và giữ bao nhiêu ngữ cảnh.",
        ],
        cite_keys="[@liu2024], [@du2026]",
        audit_warning="Không quy kết mọi mô hình LLM sụp đổ giống nhau ở mọi độ dài nếu chưa đo trực tiếp trên gemma2:9b.",
    )

    add_h2(doc, "2. Mục tiêu nghiên cứu")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Thiết kế & cài đặt cơ chế Retrieval Gating 2 tầng training-free trên nền kiến trúc Dual-Memory (CLS Theory).",
            "Giữ Semantic Memory ở mức tóm tắt theo lô đơn giản (đúng phạm vi TLCN, không fine-tune LLM).",
            "Thiết lập quy trình hiệu chuẩn tham số trên tập Dev độc lập, khóa cứng trước Test và đo đủ chuỗi B1/B1.5/B2 + C9.",
        ],
        cite_keys="[@mcclelland1995], [@oreilly2011]",
    )

    add_h2(doc, "3. Câu hỏi nghiên cứu")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "RQ1 (Chi phí – độ trễ vs đánh đổi Acc): Gating 2 tầng + cắt thích ứng có giảm mạnh token/độ trễ với mức đánh đổi Acc kiểm soát?",
            "RQ2 (Giá trị Tầng 2 + Δs): Score Gap + TA-ARE có thắng Single-Threshold (C4) trên vùng mơ hồ / Magnitude Mirage?",
            "RQ3 (Tổng quát hóa OOD): Tham số đóng băng trên Dev có giữ lưu lượng Tầng 2 ≤ 15% trên LongMemEval OOD?",
            "RQ4 (Đóng gap Accuracy hậu truy xuất): Tăng pool N, nâng K_min hay đổi sang Cumulative Threshold (TIGRAG) có vừa đóng gap với C2 vừa giữ tiết kiệm token?",
        ],
        audit_warning="Khóa chặt nội dung 4 RQ này để đối chiếu 1-1 tại Phần 3 Kết luận.",
    )

    add_h2(doc, "4. Đối tượng và Phạm vi nghiên cứu")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Tập trung duy nhất vào Read-Path Retrieval Gating và bước cắt ngữ cảnh hậu truy xuất trên mô hình đóng băng (T = 0,0).",
            "Nêu rõ 3 giới hạn phạm vi chủ động: không consolidation phức tạp, dừng C7-Jev (độc quyền + đồ thị), benchmark chính thiên về sự kiện vi mô (Episodic-heavy).",
        ],
        audit_warning="Nêu thẳng giới hạn dữ liệu khiến Semantic Store ít kích hoạt trên benchmark; chỉ nhắc C7-Jev như lý do dừng (không trích TLTK).",
    )

    add_h2(doc, "5. Phương pháp nghiên cứu và Đóng góp chính")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Tóm tắt quy trình 4 bước: khảo sát toàn văn -> lập module + 39/39 unit tests -> hiệu chuẩn Dev -> đánh giá đối chứng Bootstrap + Exact McNemar + Human Verification.",
            "3 đóng góp chính: (1) Kiến trúc V3 training-free; (2) Bằng chứng đánh đổi Pareto trên Lát cắt 1 (N=1.782) & OOD (N=400); (3) Chẩn đoán B1/B1.5/B2 + C9.",
        ],
        key_numbers="Tầng 2 C5-v2 (K_min=3): p = 0,00001 trên cả N=210 lẫn N=198 (bản cũ C5-v1: p = 0,02263).",
        audit_warning="Không tách rời chi phí gating tokens (40,7–50,8 tok) khỏi prompt tokens khi nêu đóng góp hiệu quả.",
    )

    add_h2(doc, "6. Bố cục báo cáo")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Giới thiệu cấu trúc Phần 1 (Mở đầu), Phần 2 (Chương 1–4), Phần 3 (Kết luận & Hướng phát triển), Tài liệu tham khảo và Phụ lục A–C.",
        ],
    )

    # =====================================================================
    # PHẦN 2: NỘI DUNG -> CHƯƠNG 1
    # =====================================================================
    add_h1(doc, "PHẦN 2: NỘI DUNG")
    add_h1(doc, "CHƯƠNG 1. CƠ SỞ LÝ THUYẾT VÀ TỔNG QUAN NGHIÊN CỨU", page_break_before=False)

    add_h2(doc, "1.1. Thuyết Hệ thống Học tập Bổ sung (CLS Theory)")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Trình bày nguyên lý phân tách 2 hệ thống bổ trợ trong não bộ: Hippocampus (học nhanh chi tiết sự kiện) và Neocortex (học chậm cấu trúc ngữ nghĩa tổng quát).",
            "Lý giải tại sao AI Agent hội thoại cần tách Episodic Store và Semantic Store để tránh quên thảm khốc và mất chi tiết.",
        ],
        cite_keys="[@mcclelland1995], [@oreilly2011], [@hema]",
    )

    add_h2(doc, "1.2. Bộ nhớ dài hạn cho AI Agent và Chu trình Write–Manage–Read")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Trình bày khung chu trình Write–Manage–Read; so sánh các kiến trúc HEMA, CraniMem, FluxMem.",
            "Dẫn chứng kết quả Microsoft Research cảnh báo việc tóm tắt/gộp cụm tích cực làm giảm QA xuống 28,2%–49,3% so với giữ chi tiết gốc 86,3%.",
        ],
        key_numbers="98,3% lưu trữ vs 28,2%–49,3% khi gộp cụm; giữ nguyên bản đạt 86,3% (Microsoft Research).",
        cite_keys="[@du2026], [@hema], [@cranimem], [@ms2026], [@fluxmem]",
        audit_warning="Phân biệt rõ ngữ cảnh gating chiều ghi của CraniMem (khác chiều đọc của đề tài).",
    )

    add_h2(doc, "1.3. Truy xuất thích ứng, Phân tầng chi phí, Hiệu chuẩn độ bất định và Cắt ngữ cảnh")
    add_h3(doc, "1.3.1. Nhóm truy xuất thích ứng và chủ động (Adaptive & Active Retrieval)")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Tổng quan 3 đại diện điển hình: Self-RAG (SFT token phản ánh), FLARE (dự đoán theo xác suất logprob), Adaptive-RAG (bộ phân loại T5).",
            "Chỉ ra lý do không dùng lại nguyên bản: đòi hỏi fine-tune hoặc truy cập logprobs khi giải mã.",
        ],
        cite_keys="[@selfrag], [@flare], [@adaptiverag]",
    )

    add_h3(doc, "1.3.2. Nhóm phân tầng Cascade, Hiệu chuẩn ngưỡng và Định lượng độ bất định (UQ)")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Nguyên lý Cascade (FrugalGPT), phân 3 miền rủi ro (Judge, Retrieve, or Abstain) và UQ Survey.",
            "Vấn đề Semantic Entanglement & khoảng điểm cosine phẳng, dẫn tới cần hiệu chuẩn ngưỡng trên tập Dev theo từng không gian nhúng.",
            "Bẫy chi phí thăm dò +28,2% token nếu đưa đoạn văn vào prompt thẩm định (Beyond Self-Knowledge).",
        ],
        cite_keys="[@frugalgpt], [@jra2026], [@beyond2026], [@uq2026], [@loghmani2026], [@ericsson2025]",
        audit_warning="KHÔNG trích BalanceRAG (mới đọc trích đoạn).",
    )

    add_h3(doc, "1.3.3. Nhóm chống ảo ảnh điểm số và Cắt ngữ cảnh hậu truy xuất")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Hiện tượng The Magnitude Mirage (s_1 cao giả tạo) và giá trị tín hiệu hiệu số Δs (Score Gap).",
            "Các cơ chế hậu truy xuất: Score Cutoff tương đối của SmartSearch, Steepest Drop Gap của Adaptive-k, và Cumulative Threshold trong TIGRAG (kế thừa khái niệm Nucleus Sampling).",
        ],
        cite_keys="[@mirage], [@adaptivek], [@smartsearch], [@tigrag], [@nucleus]",
        audit_warning="Nêu rõ 2 khác biệt bối cảnh của TIGRAG (dùng BM25×PPR và chỉ lọc pool tiền-rerank trước top-5 cố định).",
    )

    add_h2(doc, "1.4. Khoảng trống nghiên cứu và Định vị đề tài")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Tổng hợp 3 khoảng trống cho AI Agent đóng băng và dẫn vào Bảng 1.1 đối chiếu các công trình tiêu biểu.",
        ],
        cite_keys="[@selfrag], [@flare], [@adaptiverag], [@hema], [@cranimem], [@smartsearch], [@mirage], [@adaptivek], [@tigrag]",
    )
    insert_tbl(doc, all_tables, "Bảng 1.1", col_widths_cm=[2.6, 1.7, 1.7, 1.8, 1.8, 1.8, 2.0, 2.1], font_size_pt=9.5)

    # =====================================================================
    # CHƯƠNG 2
    # =====================================================================
    add_h1(doc, "CHƯƠNG 2. THIẾT KẾ KIẾN TRÚC DUAL-MEMORY VÀ CƠ CHẾ RETRIEVAL GATING V3")

    add_h2(doc, "2.1. Tổng quan Kiến trúc V3")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Mô tả hai luồng tách biệt: Đường Ghi (Write-Path -> Episodic & Semantic rút gọn) và Đường Đọc (Read-Path Cascade B1–B6).",
            "Giải thích vai trò của từng module mã nguồn (episodic_memory.py, semantic_memory.py, retrieval_gating.py, dual_memory_agent.py).",
        ],
        cite_keys="[@du2026], [@mcclelland1995], [@oreilly2011], [@frugalgpt], [@jra2026], [@mirage], [@retrievalqa]",
    )
    insert_fig(doc, all_figs, "Hình 2.1")

    add_h2(doc, "2.2. Đường Ghi (Write-Path): Episodic Store và Semantic Store rút gọn")
    add_h3(doc, "2.2.1. Kho ký ức sự kiện (Episodic Store)")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Cấu trúc EpisodicTrace định danh idempotent, ISO 8601 timestamp, vector 384 chiều chuẩn hóa L2 từ all-MiniLM-L6-v2 trên ChromaDB (HNSW cosine).",
            "Chính sách prune_before_timestamp gắn nhãn heuristic tạm thời (chưa đưa vào ablation).",
        ],
        cite_keys="[@mcclelland1995], [@oreilly2011], [@hema], [@ms2026]",
    )

    add_h3(doc, "2.2.2. Kho ký ức ngữ nghĩa rút gọn (Semantic Store)")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Trình bày 3 cơ chế gọn đúng phạm vi TLCN: Batch Summarization (batch_size=10, sos_threshold=4), Hebbian boost (+0,20 khi không eval_mode), và Exponential Age Decay w(t) = w_0·e^(-λ·Δt) (công thức (2.1)).",
        ],
        key_numbers="λ = 0,05 và prune_threshold = 0,15 (gắn nhãn heuristic tạm thời); boost_on_access = 0,20.",
        cite_keys="[@hema], [@ms2026]",
    )

    add_h2(doc, "2.3. Đường Đọc (Read-Path): Retrieval Gating hai tầng")
    add_h3(doc, "2.3.1. Bước B1: Thăm dò nhanh song tín hiệu (Zero-Cost Dual Probe)")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Trình bày công thức cosine similarity (2.2) với k_probe = 5 khóa cứng và Score Gap Δs = s_1 - s_5 (công thức (2.3)).",
            "Nêu ưu điểm: chi phí 0 token LLM, độ trễ nội bộ 5–25 ms.",
        ],
        cite_keys="[@mirage]",
    )

    add_h3(doc, "2.3.2. Bước B2: Bộ phân định ba miền rủi ro và bảo vệ chống Mirage")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Mô tả 4 nhánh: HIGH_CONFIDENCE (s_1 ≥ 0,48 & Δs ≥ 0,02), MIRAGE_DOWNGRADE (s_1 ≥ 0,48 & Δs < 0,02), AMBIGUOUS_FALLBACK (0,44 < s_1 < 0,48), LOW_CONFIDENCE (s_1 ≤ 0,44).",
            "Công thức ràng buộc mật độ lưu lượng Tầng 2 ≤ 15% trên Dev 182 câu (2.4) cho bộ tham số đóng băng F2.",
        ],
        key_numbers="Bộ tham số F2: τ_low = 0,44, τ_high = 0,48, δ_margin = 0,02 (đạt 11,70% trên 453 mẫu kiểm chứng sơ bộ).",
        cite_keys="[@jra2026], [@loghmani2026], [@ericsson2025], [@mirage]",
    )
    insert_fig(doc, all_figs, "Hình 2.2")

    add_h3(doc, "2.3.3. Bước B3: Tầng 2 Trọng tài LLM siêu nhẹ (TA-ARE Arbitrator)")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Chiến lược No-Document Probe (tránh nhồi tài liệu gây +28,2% token) kết hợp 4-shot ICL cân bằng + Time-Anchor (RetrievalQA) và cơ chế Fail-Fast (RuntimeError sau 5 retry).",
        ],
        key_numbers="Kích thước prompt thực đo trên lượt Tầng 2: 345,20 tokens/lượt (Lát cắt 1) và 472,58–472,72 tokens/lượt (Lát cắt 2) -> bình quân 40,68–50,82 tok/câu.",
        cite_keys="[@beyond2026], [@retrievalqa]",
        audit_warning="TUYỆT ĐỐI KHÔNG bịa giới hạn trần token thấp hơn kích thước thực đo cho No-Document Probe.",
    )

    add_h3(doc, "2.3.4. Bước B4: Truy xuất, Cắt thích ứng (Adaptive-k) và Kiểm toán triển khai thực tế")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Minh bạch hai lớp: kiến trúc triển khai đủ BOTH/EPISODIC/SEMANTIC (top_k_epi=5, top_k_sem=2), nhưng retrieval_gating.py:evaluate() không gán TargetMemoryStore.BOTH trong code đóng băng.",
            "Công thức Adaptive-k k* (2.5), sàn K_min (2.6) và công thức đối chứng Cumulative Threshold Eq (3.9) TIGRAG (2.7).",
            "Ghi nhận tác động thật của Double-Truncation trên C5/C6 (N=5, K_min=3): Pass 2 hạ 130/1.562 (8,32%) lượt Cut 1 và 10/162 (6,17%) lượt Dev từ 4 -> 3, ép toàn bộ C5/C6 thoái hóa thành Fixed Top-3.",
        ],
        key_numbers="8,32% (130/1.562) Cut 1 và 6,17% (10/162) Dev bị hạ 4→3 do Double-Truncation.",
        cite_keys="[@hema], [@adaptivek], [@tigrag], [@nucleus]",
        audit_warning="Phải nêu rõ Double-Truncation ảnh hưởng cả K_min=3 chứ không chỉ K_min=1; giữ nguyên code lõi để tái lập C1–C6.",
    )

    add_h2(doc, "2.4. Biến thể vùng điểm thấp: V1 (Strict SKIP) và V2 (Macro-Intent Routing)")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Phân biệt C5/C9 (V1_STRICT_SKIP) vs C6 (V2_MACRO_ROUTING dùng 16 regex song ngữ chuyển sang Semantic Store — gắn nhãn heuristic tạm thời).",
            "Dẫn vào Bảng 2.1 tổng hợp toàn bộ tham số thiết kế V3.",
        ],
        cite_keys="[@hema], [@ms2026], [@frugalgpt], [@jra2026], [@loghmani2026], [@ericsson2025], [@mirage], [@adaptivek], [@retrievalqa]",
    )
    insert_tbl(doc, all_tables, "Bảng 2.1", col_widths_cm=[3.8, 3.2, 4.7, 3.8], font_size_pt=10.0)

    # =====================================================================
    # CHƯƠNG 3
    # =====================================================================
    add_h1(doc, "CHƯƠNG 3. CÀI ĐẶT VÀ PHƯƠNG PHÁP THỰC NGHIỆM")

    add_h2(doc, "3.1. Bộ dữ liệu benchmark và Phân chia chống rò rỉ")
    add_h3(doc, "3.1.1. Quy tắc ánh xạ LoCoMo sang nhãn nhị phân Gating và Cảnh báo Adversarial")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Ánh xạ Cat 1, 2, 4 -> RETRIEVE (1); Cat 3, 5 -> SKIP (0).",
            "Thừa nhận giới hạn xấp xỉ của giả định Cat 3 = SKIP và cảnh báo điểm tăng ảo ở Cat 5/Abstention theo EpiCache.",
        ],
        cite_keys="[@locomo], [@epicache]",
    )

    add_h3(doc, "3.1.2. Phân chia tập Dev và hai Lát cắt kiểm thử độc lập")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Mô tả quy tắc cô lập Dev vs Test và dẫn vào Bảng 3.1.",
        ],
        key_numbers="Dev: 182 câu (788 traces); Lát cắt 1: 1.782 câu (5.094 LoCoMo traces + 49.386 LongMemEval traces); Lát cắt 2 OOD: 400 câu (197.352 traces).",
        cite_keys="[@locomo], [@longmemeval]",
        audit_warning="TUYỆT ĐỐI KHÔNG nhầm 49.386 traces sang Lát cắt 2.",
    )
    insert_tbl(doc, all_tables, "Bảng 3.1", col_widths_cm=[2.3, 2.7, 3.4, 1.4, 3.1, 2.6], font_size_pt=9.5)

    add_h2(doc, "3.2. Ma trận cấu hình đối chứng và Quyết định dừng C7-Jev")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Mô tả tính công bằng giữa C1–C6 & C9 (chung embedding, kho ChromaDB, gemma2:9b T=0,0, prompt tiếng Anh, ngân sách 3.500 tok, PROMPT_JUDGE_V1).",
            "Giải trình minh bạch 3 điểm kiểm toán: (1) C3 cắt ngưỡng tương đối s_i ≥ α·s_1 (α=0,85 Cut 1 vs α=0,80 Cut 2, khác nhãn '0,45' cũ); (2) Confounder giữa C5 và C4 (chưa có ablation C4+Adaptive-k); (3) C9 là bundled evaluation 4 biến; và lý do dừng C7-Jev.",
        ],
        cite_keys="[@hema], [@smartsearch]",
        audit_warning="KHÔNG ghi C3 là ngưỡng cứng 0,45 và KHÔNG đưa Jev-Mem vào TLTK.",
    )
    insert_tbl(doc, all_tables, "Bảng 3.2", col_widths_cm=[1.4, 3.4, 4.1, 3.8, 2.8], font_size_pt=9.5)

    add_h2(doc, "3.3. Hạ tầng mô hình, Tham số vận hành và Kiểm soát tái lập")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Nêu rõ Python 3.12, ChromaDB, all-MiniLM-L6-v2, gemma2:9b cục bộ trên RTX 4060 (kiểm định bền 20 phút, -1,16% suy giảm, không throttling).",
            "Nêu chính xác num_ctx từng nhóm, Trọng tài Tầng 2 100% Google Direct (0% Proxy), seed=42, 39/39 unit tests.",
        ],
        key_numbers="num_ctx = 6144 (C1, VRAM 7.556 MiB), 2048 (C2–C6, VRAM 6.479 MiB), 4096 (B1/B1.5/B2/C9).",
        audit_warning="KHÔNG ghi gộp num_ctx = 4096 cho toàn benchmark.",
    )

    add_h2(doc, "3.4. Giao thức đo lường, Kiểm định thống kê và Thẩm định thủ công")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Bộ độ đo QA Acc, Token F1, Prompt/Gating/Completion Tokens, Turn Latency, Acc/100 Tok.",
            "Quy ước Dòng 27: Bảng chính công bố Cluster Bootstrap (B=1.000, seed=42); McNemar & Acc/100 Tok tính trên mẫu ghép cặp (chênh lệch ≤ 0,08%).",
            "Human Verification: Stage B sạch đạt 20/20 (100,0%); Stage C đạt 19/20 (95,0%).",
        ],
        cite_keys="[@dror2018]",
    )

    add_h2(doc, "3.5. Nhật ký kiểm soát chất lượng, Sự cố kỹ thuật và Minh bạch Proxy Judge")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Trình bày 5 sự cố/rủi ro: (1) eval_mode=True (Test T4); (2) Language Priming Confounder (Generator 0,0% tiếng Việt) + nhiễu đa ngữ tồn dư tại prompt TA-ARE (Việt-Anh); (3) Silent Fallback -> Fail-Fast & API non-determinism 2/210 (0,95%); (4) Phạm vi Proxy Judge & z-test offline (Bảng 3.3); (5) Double-Truncation (8,32% Cut 1 / 6,17% Dev).",
        ],
        key_numbers="Cut 2 Proxy: 1.173 G (48,9%) vs 1.227 P (51,1%); từng cấu hình đều p ≥ 0,0730 (C3 0,0730; C5 0,4033; C6 0,4558; C9 0,5497; Cut 2 từng cấu hình p ≥ 0,2229); C4 Cut 1 100% Proxy; gộp toàn Cut 2 z = -3,2268, p = 0,0013 (Nghịch lý Simpson).",
        audit_warning="Bắt buộc công bố thẳng z-test gộp Cut 2 (p=0,0013) + giải thích Nghịch lý Simpson và việc C4 Cut 1 thiếu đối chứng nội bộ.",
    )
    insert_tbl(doc, all_tables, "Bảng 3.3", col_widths_cm=[2.8, 1.5, 2.2, 2.2, 2.5, 4.3], font_size_pt=9.5)

    # =====================================================================
    # CHƯƠNG 4
    # =====================================================================
    add_h1(doc, "CHƯƠNG 4. KẾT QUẢ THỰC NGHIỆM VÀ PHÂN TÍCH CHUYÊN SÂU")

    add_h2(doc, "4.1. Kết quả Lát cắt 1 (In-Domain, N = 1.782): Cấu hình C1–C6 và Đánh đổi có kiểm soát")
    add_h3(doc, "4.1.1. Hiệu năng tổng thể và Vị thế trên Đường biên Pareto")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Phân tích Bảng 4.1 & Bảng 4.2: C5/C6 thắng áp đảo C1 (+6,06%, p<0,001, -92,3% prompt tokens) và đứng đỉnh Acc/100P (12,38–12,42), nhưng thua C2 (-3,76%), C3 (-2,19%), C4 (-1,74%) có ý nghĩa thống kê.",
            "Bóc tách Confounder (Pha 1 #3): C5 truy xuất tỷ lệ câu cao hơn C4 (87,65% vs 77,72%); so với C2, 68,80% tiết kiệm prompt tokens Cut 1 (56,22% Cut 2) đến từ cắt đuôi Adaptive-k/k=3, còn Gating SKIP đóng góp 31,20% (43,78% Cut 2).",
        ],
        key_numbers="C1: 30,51%, C2: 40,43%, C3 (α=0,85): 38,79%, C4: 38,36%, C5: 36,64%, C6: 36,71%.",
        audit_warning="C1 trong Bảng 4.1 ghi '—' (N/A) ở Chunks TB; C3 ghi rõ Relative Cutoff α=0,85.",
    )
    insert_tbl(doc, all_tables, "Bảng 4.1", col_widths_cm=[2.0, 2.4, 1.0, 1.1, 1.3, 1.1, 1.3, 1.8, 1.8, 1.7], font_size_pt=8.5)
    insert_tbl(doc, all_tables, "Bảng 4.2", col_widths_cm=[2.3, 1.5, 1.2, 1.2, 1.5, 2.4, 2.2, 3.2], font_size_pt=9.0)
    insert_fig(doc, all_figs, "Hình 4.1")

    add_h3(doc, "4.1.2. Hiệu quả khắc phục lỗi Over-Pruning (C5-v1 vs C5-v2) và Phân rã Category")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "So sánh C5-v1 (K_min=1, avg_k=1,01, 30,36%) vs C5-v2 (K_min=3, 36,59%, +6,23 điểm %).",
            "Phân tích Bảng 4.3: Cat 1 Multi-hop và Cat 2 Temporal bị chặn thấp trên mọi cấu hình Bi-encoder; Cat 5/Abstention phản xạ tốt nhưng cần đối chiếu cùng Cat 4.",
        ],
        cite_keys="[@epicache]",
    )
    insert_tbl(doc, all_tables, "Bảng 4.3", col_widths_cm=[2.5, 4.3, 1.1, 1.2, 1.2, 1.2, 1.3, 1.3, 1.4], font_size_pt=9.0)

    add_h2(doc, "4.2. Kết quả Lát cắt 2 (Cross-Dataset OOD, N = 400): Tổng quát hóa ngoài phân phối")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Phân tích Bảng 4.4, 4.5, 4.6: C1 sụp đổ còn 4,26% trên kho 197.352 traces (Lost in the Middle); lưu lượng Tầng 2 giữ ở 10,75% (≤ 15%).",
            "C5 (28,99%) tương đương thống kê C4 (31,23%, McNemar p=0,32843) nhưng giảm 24,5% prompt tokens / 18,4% tổng tokens.",
            "Chỉ rõ điểm yếu nhóm knowledge-update (36,1% vs 59,0%) và temporal-reasoning (5,5% vs 22,0%) khi giảm chunks.",
        ],
        cite_keys="[@liu2024]",
        audit_warning="C1 trong Bảng 4.4 ghi '—' (N/A) ở Chunks TB và chú thích 493,38 lượt hội thoại dưới bảng; C3 dùng α=0,80.",
    )
    insert_tbl(doc, all_tables, "Bảng 4.4", col_widths_cm=[2.0, 2.4, 1.0, 1.1, 1.3, 1.1, 1.3, 1.8, 1.8, 1.7], font_size_pt=8.5)
    insert_tbl(doc, all_tables, "Bảng 4.5", col_widths_cm=[3.8, 3.6, 3.8, 4.3], font_size_pt=9.5)
    insert_tbl(doc, all_tables, "Bảng 4.6", col_widths_cm=[2.9, 1.0, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 4.4], font_size_pt=9.0)

    add_h2(doc, "4.3. Bằng chứng định lượng Tầng 2 & Vùng Near-Threshold / Mirage (N = 210 toàn vùng và N = 198 nhánh RETRIEVE)")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Báo cáo song song đủ N = 210 (C5-v2 35,24% [74/210] vs C4 21,43% [45/210], p=0,00001) và N = 198 RETRIEVE (35,35% vs 20,71%, p=0,00001); dẫn chứng N=12 SKIP (4/12 vs 4/12, triệt tiêu selection bias với C4 nhưng thua C2 8/12) và Cut 2 N=43 (30,23% vs 0,00%, p=0,00024).",
            "Thảo luận thẳng chi phí–hiệu quả thật: thiên lệch YES rất cao (94,29% Cut 1 / 97,67% Cut 2), SKIP chỉ đúng 4/12=33,33% (8 FN), so sánh trực diện với việc hạ ngưỡng tĩnh C4 xuống θ=0,44 (0 gating tokens vs 345,20–472,58 tok/lượt Tầng 2).",
        ],
        key_numbers="Ghi chú bản cũ C5-v1 (K_min=1) đạt 28,79% (57/198), p=0,02263.",
    )

    add_h2(doc, "4.4. Chuỗi thí nghiệm chẩn đoán và tối ưu hậu truy xuất trên Dev (B1, B1.5, B2)")
    add_h3(doc, "4.4.1. Thí nghiệm B1: Quét độ sâu pool N ∈ {10, 15, 20} với Adaptive-k tự do (K_min = 1)")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Đường cong bão hòa hoàn toàn tại N=15 (30,77%); 50% (81/162) câu vẫn cắt tại k*=1; Cat 1 = 0,00% ở cả 3 mốc.",
        ],
    )
    insert_tbl(doc, all_tables, "Bảng 4.7", col_widths_cm=[2.6, 1.5, 1.3, 1.3, 1.3, 1.3, 1.5, 1.6, 1.4, 1.7], font_size_pt=8.5)

    add_h3(doc, "4.4.2. Thí nghiệm B1.5: Quét sàn K_min ∈ {6, 7, 8, 9, 10} tại N = 20")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Chưa bão hòa tuyệt đối nhưng hiệu quả biên giảm mạnh sau K_min* = 6 (42,31%, 465,0 tok).",
            "2 cảnh báo bắt buộc: (a) Cat 1 đỉnh 4/29 tại K_min=6 thuộc cỡ mẫu rất nhỏ; (b) phần tăng đến từ Cat 4 dễ trong khi Cat 5 thoái hóa.",
        ],
    )
    insert_tbl(doc, all_tables, "Bảng 4.8", col_widths_cm=[2.4, 1.4, 1.3, 1.3, 1.1, 1.3, 1.3, 1.2, 1.2, 1.2, 1.8], font_size_pt=8.5)

    add_h3(doc, "4.4.3. Thí nghiệm B2: Đối chứng Cumulative Threshold (TIGRAG) — Kết quả âm hợp lệ")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Kết quả âm hợp lệ: không vượt K_min floor tại cùng mức token (42,31% tại ~438–465 tok; 45,05% tại ~666–684 tok); bị dominate từ th_ρ = 0,60..0,90.",
            "Giải thích toán học: phân bố cosine phẳng khiến Eq (3.9) thoái hóa thành Fixed Top-k (Std = 0,000 ở th_ρ = 0,80/0,90); Cat 5/Cat 2 cùng suy giảm.",
        ],
        cite_keys="[@tigrag], [@nucleus]",
    )
    insert_tbl(doc, all_tables, "Bảng 4.9", col_widths_cm=[1.4, 2.0, 1.1, 1.8, 1.0, 1.2, 1.2, 1.2, 1.2, 1.1, 0.9, 1.4], font_size_pt=8.0)
    insert_fig(doc, all_figs, "Hình 4.2")

    add_h2(doc, "4.5. Kiểm chứng đóng băng một lần duy nhất cấu hình C9 (K_min = 6, N = 20) trên Lát cắt 1")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Nêu rõ C9 là kiểm chứng trọn gói (bundled) thay đổi 4 biến đồng thời so với C5 (N: 5→20, K_min: 3→6, single-pass thay Double-Truncation, num_ctx: 2048→4096).",
            "C9 (41,43% Bootstrap / 41,47% Direct) thắng có ý nghĩa C3 (p=0,00163) & C4 (p<0,001), đóng hoàn toàn gap với C2 (+1,12%, p=0,15422), nhưng tổng token (547,1) vượt C2 (+14,8%) và đánh mất lợi thế tiết kiệm token của C5/C6.",
            "81,6% mức tăng đến từ Cat 4 (+71/+87), trong khi Cat 5 giảm 85,33% → 82,40% (-11 câu).",
        ],
    )
    insert_tbl(doc, all_tables, "Bảng 4.10", col_widths_cm=[2.0, 2.4, 1.0, 1.1, 1.3, 1.1, 1.3, 1.8, 1.8, 1.7], font_size_pt=8.5)
    insert_tbl(doc, all_tables, "Bảng 4.11", col_widths_cm=[2.0, 2.2, 1.3, 1.4, 2.4, 2.2, 4.0], font_size_pt=9.0)
    insert_tbl(doc, all_tables, "Bảng 4.12", col_widths_cm=[3.5, 2.0, 2.0, 2.6, 2.7, 2.7], font_size_pt=9.5)

    add_h2(doc, "4.6. Phân tích ca lỗi (Failure Case Analysis) và Kiểm toán phạm vi Dual-Memory")
    add_h3(doc, "4.6.1. Mổ xẻ 12 ca SKIP tại Tầng 2 Arbitrator của C5 trên Lát cắt 1")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "4 True Negative (đều Cat 5, Judge 4/4 YES) vs 8 False Negative (6 Cat 4, 1 Cat 1, 1 Cat 2/LongMem Preference, Judge 8/8 NO).",
            "2 nguyên nhân: (1) No-Document Probe thiếu thực thể tóm tắt (dù thực đo 345,20 tok Cut 1 / 472,58 tok Cut 2) + nhiễu đa ngữ Việt–Anh tại TA-ARE; (2) Câu hỏi sở thích ẩn dạng lời khuyên (longmem_38146c39). Trên 12 ca này C2 đúng 8/12 vs C5 4/12.",
        ],
        audit_warning="TUYỆT ĐỐI KHÔNG ước lượng lại giới hạn token của TA-ARE thấp hơn thực đo.",
    )
    insert_tbl(doc, all_tables, "Bảng 4.13", col_widths_cm=[2.4, 1.1, 3.8, 2.0, 2.2, 4.0], font_size_pt=9.0)

    add_h3(doc, "4.6.2. Các nút thắt hệ thống và Kiểm toán phạm vi Dual-Memory")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Bi-encoder Ranking Trap trên Cat 1 Multi-hop (dừng ở 17,99% ngay cả ở C9); thoái hóa Cat 5 khi giữ nhiều ngữ cảnh.",
            "Kiểm toán trung thực Dual-Memory & API Non-determinism: C6 Macro-Routing kích hoạt 0/1.782 Cut 1, 0/400 Cut 2, 0/182 Dev (semantic_gists_retrieved = 0 dù có 43 gists); 2/210 (0,95%) khác biệt với C5 hoàn toàn do Gemini API non-determinism tại T=0,0.",
        ],
    )

    # =====================================================================
    # PHẦN 3: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN
    # =====================================================================
    add_h1(doc, "PHẦN 3: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN")

    add_h2(doc, "1. Tổng kết đối chiếu các câu hỏi nghiên cứu")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Trả lời lần lượt đúng 4 câu hỏi RQ1, RQ2, RQ3, RQ4 khớp 100% với Phần 1 Mở đầu.",
            "RQ1: C5/C6 lập cực Pareto Resource Optimizer (nhưng nhớ bóc confounder: 68,80% Cut 1 & 56,22% Cut 2 prompt saving đến từ Adaptive-k/k=3); đối chứng đúng C2, C3 (Relative Cutoff α=0,85/0,80), C4 (Single-Threshold).",
            "RQ2: 210 câu Tầng 2 (198 RETRIEVE + 12 SKIP); C5-v2 thắng C4 (p=0,00001 trên cả N=210 lẫn N=198), nhưng thiên lệch YES 94,29%/97,67% & SKIP đúng 4/12 so với hạ ngưỡng tĩnh C4 xuống 0,44.",
            "RQ3: Cut 2 OOD giữ lưu lượng Tầng 2 10,75%, C5 tương đương C4 (p=0,32843) & tiết kiệm 24,5% prompt tokens; ghi nhận C6=0% & c3_alpha=0,80.",
            "RQ4: B2 kết quả âm; C9 thắng thống kê C3 (p=0,00163) & C4 (p<0,001), đóng kín gap với C2 (+1,12%, p=0,15422) nhưng tổng token vượt C2 +14,8% và mất lợi thế tiết kiệm token.",
        ],
        cite_keys="[@liu2024], [@loghmani2026], [@ericsson2025], [@tigrag], [@nucleus]",
        audit_warning="TUYỆT ĐỐI KHÔNG gán sai tên C3/C4 hay sai số ca RETRIEVE Tầng 2 (đúng là 210 = 198 RETRIEVE + 12 SKIP).",
    )

    add_h2(doc, "2. Tuyên bố minh bạch về các giới hạn nghiên cứu (Limitations)")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "Liệt kê đủ 7 giới hạn: (1) Dual-Memory kiến trúc vs semantic_gists_retrieved=0 trên benchmark chính; (2) Confounder SKIP vs Adaptive-k, đa biến C9 & sai khác c3_alpha; (3) Proxy Judge (C4 Cut 1 100% Proxy; z-test từng cấu hình p≥0,0730; gộp Cut 2 p=0,0013 do Simpson; CoT 0,09%; Arbitrator 100% Direct); (4) Nhiễu lệch ngôn ngữ TA-ARE Việt-Anh (345,2/472,6 tok/lượt); (5) Giới hạn gemma2:9b (ghi rõ num_ctx=6144/2048/4096) & all-MiniLM-L6-v2; (6) Giả định Cat 3=SKIP & C9 chưa chạy Cut 2; (7) Bảo toàn Double-Truncation (8,32% Cut 1 / 6,17% Dev).",
        ],
    )

    add_h2(doc, "3. Hướng phát triển (dành cho giai đoạn Khóa luận Tốt nghiệp)")
    add_guidance_and_prompt_box(
        doc,
        main_points=[
            "(1) Kích hoạt TargetMemoryStore.BOTH & Hybrid Context Fusion phân bổ ngân sách động giữa Episodic và Semantic.",
            "(2) Nâng cấp retriever: Hybrid BM25 + Dense, Cross-Encoder Reranker, Temporal Entity Graph cho Cat 1/Cat 2.",
            "(3) Memory Consolidation & Belief Revision cho tầng Semantic.",
            "(4) Chuẩn hóa 100% tiếng Anh cho prompt TA-ARE, bổ sung ablation C4 + Adaptive-k (K_min=3), thay Proxy Judge bằng giám khảo mở đồng nhất và chạy C9 lên Lát cắt 2.",
        ],
    )

    # =====================================================================
    # TÀI LIỆU THAM KHẢO
    # =====================================================================
    add_h1(doc, "TÀI LIỆU THAM KHẢO")
    add_normal_p(
        doc,
        "[Sẽ tự động điền chuẩn IEEE [1]..[N] sau khi hoàn tất viết và quét Cite-Key theo BANG_TRA_CITE_KEY_IEEE.md]",
        italic=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        indent_cm=0,
        size_pt=12.5,
        color_hex="666666",
        space_after=12,
    )

    # =====================================================================
    # PHỤ LỤC A, B, C
    # =====================================================================
    add_h1(doc, "PHỤ LỤC")
    txt06 = read_text("06_ket_luan_tltk_va_phu_luc.md")
    app_sec = txt06.split("# PHỤ LỤC")[1].split("> **[PHIẾU TỰ PHẢN BIỆN")[0]

    # Phụ lục A
    add_h2(doc, "Phụ lục A. Nguyên văn các câu lệnh (Prompts) dùng trong thực nghiệm")
    add_normal_p(
        doc,
        "Theo yêu cầu khả năng tái lập (Mục 6 Quy tắc nghiên cứu), toàn bộ prompt sử dụng cho Trọng tài Tầng 2 (TA-ARE), Giám khảo (LLM Judge) và Mô hình sinh (Generator) được trích nguyên văn từ mã nguồn đang đóng băng.",
        indent_cm=1.0,
        size_pt=12,
        space_after=6,
    )
    a_part = app_sec.split("## Phụ lục B.")[0]
    sub_blocks = re.split(r"(?=^### A\.\d+\.)", a_part, flags=re.M)
    for sb in sub_blocks:
        m_sub = re.match(r"^### (A\.\d+\..+)", sb.strip())
        if not m_sub:
            continue
        add_h3(doc, clean_inline_math_and_md(m_sub.group(1), convert_cites=False))
        for line in sb.splitlines():
            if line.strip().startswith("- **"):
                add_normal_p(doc, clean_inline_math_and_md(line.strip()[2:], convert_cites=False, keep_emphasis=True), indent_cm=0.5, size_pt=11.5, space_after=3)
        code_m = re.search(r"```text\n(.*?)\n```", sb, flags=re.S)
        if code_m:
            tbl_code = doc.add_table(rows=1, cols=1)
            tbl_code.alignment = WD_TABLE_ALIGNMENT.CENTER
            tbl_code.autofit = False
            set_table_borders(tbl_code, val="single", sz="4", color="BFBFBF")
            set_row_cant_split(tbl_code.rows[0])
            cc = tbl_code.cell(0, 0)
            cc.width = Cm(15.5)
            set_cell_shading(cc, "FAFAFA")
            set_cell_margins(cc, top_dxa=90, bottom_dxa=90, left_dxa=120, right_dxa=120)
            for idx_cl, cl in enumerate(code_m.group(1).splitlines()):
                p_c = cc.paragraphs[0] if idx_cl == 0 else cc.add_paragraph()
                p_c.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p_c.paragraph_format.first_line_indent = Cm(0)
                p_c.paragraph_format.line_spacing = 1.1
                p_c.paragraph_format.space_before = Pt(0)
                p_c.paragraph_format.space_after = Pt(1)
                rc = p_c.add_run(cl)
                set_run_font(rc, font_name="Times New Roman", size_pt=10, color_hex="000000")
            add_normal_p(doc, "", indent_cm=0, size_pt=10, space_after=4)

    # Phụ lục B
    add_h2(doc, "Phụ lục B. Tóm tắt Bảng truy vết cơ sở khoa học (43 dòng — BANG_TRUY_VET_CO_SO.md)")
    add_normal_p(
        doc,
        "Bảng tổng hợp đầy đủ Dòng 1–43 đã kiểm toán (Dòng 18 được gộp gọn từ 2 tiểu mục trùng nhãn trong SSOT; các nguồn chưa đọc toàn văn BalanceRAG, Haystack TopPSampler, Jev-Mem không nằm trong TLTK chính thức). Ghi chú: mã trích dẫn đã đồng bộ sang dạng [@key].",
        indent_cm=1.0,
        size_pt=11.5,
        space_after=4,
    )
    b_lines = app_sec.split("## Phụ lục B.")[1].split("## Phụ lục C.")[0].splitlines()
    for i, l in enumerate(b_lines):
        if l.strip().startswith("| Dòng |"):
            b_hdr, b_rows, _ = parse_md_table(b_lines, i)
            if len(b_rows) != 43:
                raise RuntimeError(f"Expected 43 Appendix B rows, got {len(b_rows)}")
            add_data_table(doc, "Bảng PL.B", "Tóm tắt Bảng truy vết cơ sở khoa học (43 dòng)", b_hdr, b_rows, col_widths_cm=[1.0, 4.8, 5.3, 4.4], font_size_pt=10.5)
            break

    # Phụ lục C
    add_h2(doc, "Phụ lục C. Danh mục mã nguồn, kịch bản chạy và tệp nhật ký tái lập")
    c_lines = app_sec.split("## Phụ lục C.")[1].splitlines()
    for i, l in enumerate(c_lines):
        if l.strip().startswith("| Thành phần |"):
            c_hdr, c_rows, _ = parse_md_table(c_lines, i)
            add_data_table(doc, "Bảng PL.C", "Danh mục mã nguồn, kịch bản chạy và tệp nhật ký tái lập", c_hdr, c_rows, col_widths_cm=[3.2, 6.1, 6.2], font_size_pt=10.0)
            break


def main() -> None:
    build_cite_key_markdown()

    all_tables: Dict[str, Tuple[str, List[str], List[List[str]], Optional[str]]] = {}
    all_figs: Dict[str, Tuple[str, str]] = {}
    for fn in [
        "02_chuong_1_co_so_ly_thuyet_va_tong_quan.md",
        "03_chuong_2_thiet_ke_kien_truc_v3.md",
        "04_chuong_3_cai_dat_va_phuong_phap_thuc_nghiem.md",
        "05_chuong_4_ket_qua_thuc_nghiem_va_phan_tich.md",
    ]:
        all_tables.update(extract_named_tables(fn))
        all_figs.update(extract_figures(fn))

    expected_tables = {f"Bảng 1.1", "Bảng 2.1", "Bảng 3.1", "Bảng 3.2", "Bảng 3.3"} | {f"Bảng 4.{k}" for k in range(1, 14)}
    if set(all_tables.keys()) != expected_tables:
        raise RuntimeError(f"Table mismatch: got {sorted(all_tables.keys())}")
    expected_figs = {"Hình 2.1", "Hình 2.2", "Hình 4.1", "Hình 4.2"}
    if set(all_figs.keys()) != expected_figs:
        raise RuntimeError(f"Figure mismatch: got {sorted(all_figs.keys())}")

    doc = Document()
    enable_update_fields_on_open(doc)

    # Configure standard styles (Times New Roman, #000000 black)
    configure_style(doc.styles["Normal"], size_pt=13, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.3, space_before=0, space_after=6, first_indent_cm=1.0)
    configure_style(doc.styles["Heading 1"], size_pt=14, bold=True, italic=False, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.25, space_before=0, space_after=12, first_indent_cm=0.0, keep_with_next=True, page_break_before=True)
    configure_style(doc.styles["Heading 2"], size_pt=13, bold=True, italic=False, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.25, space_before=12, space_after=6, first_indent_cm=0.0, keep_with_next=True, page_break_before=False)
    configure_style(doc.styles["Heading 3"], size_pt=13, bold=True, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.25, space_before=8, space_after=4, first_indent_cm=0.0, keep_with_next=True, page_break_before=False)
    configure_style(doc.styles["Heading 4"], size_pt=13, bold=False, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.25, space_before=6, space_after=4, first_indent_cm=0.0, keep_with_next=True, page_break_before=False)

    build_section_1(doc)
    build_section_2(doc, all_tables, all_figs)
    build_section_3(doc, all_tables, all_figs)

    doc.save(DOCX_OUT)
    print(f"[OK] Wrote {DOCX_OUT} (tables={len(all_tables)} data tables, figs={len(all_figs)} figures)")


if __name__ == "__main__":
    main()
