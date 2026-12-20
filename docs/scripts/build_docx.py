#!/usr/bin/env python3
"""Compile docs/blueprint/00-*.md .. 08-*.md + 9 PNG diagrams into a polished
Word document: docs/word/Supermarket-Ecommerce-Blueprint-v1.docx.

Usage:
    python docs/scripts/render_diagrams.py
    python docs/scripts/build_docx.py
"""
from __future__ import annotations

import datetime
import re
from pathlib import Path
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
BLUEPRINT_DIR = ROOT / "blueprint"
DIAGRAMS_DIR = ROOT / "word" / "diagrams"
OUT_DOCX = ROOT / "word" / "Supermarket-Ecommerce-Blueprint-v1.docx"

# Colors
HEX_NAVY = "0F2942"
HEX_BLUE = "1D4ED8"
HEX_TEAL = "0F766E"
HEX_SLATE = "334155"
HEX_MUTED = "64748B"
HEX_BORDER = "CBD5E1"
HEX_ROW_ALT = "F8FAFC"
HEX_CODE_BG = "F1F5F9"

RGB_NAVY = RGBColor(0x0F, 0x29, 0x42)
RGB_BLUE = RGBColor(0x1D, 0x4E, 0xD8)
RGB_TEAL = RGBColor(0x0F, 0x76, 0x6E)
RGB_SLATE = RGBColor(0x33, 0x41, 0x55)
RGB_MUTED = RGBColor(0x64, 0x74, 0x8B)
RGB_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RGB_CODE = RGBColor(0x0F, 0x17, 0x2A)

ALERT_STYLES = {
    "NOTE": ("EFF6FF", "1D4ED8", "GHI CHÚ"),
    "TIP": ("F0FDF4", "15803D", "MẸO THỰC CHIẾN"),
    "IMPORTANT": ("F5F3FF", "6D28D9", "QUAN TRỌNG"),
    "WARNING": ("FFFBEB", "B45309", "LƯU Ý / CẢNH BÁO"),
    "CAUTION": ("FEF2F2", "B91C1C", "CẢNH BÁO RỦI RO"),
}

# Mapping: (chapter_filename, heading_prefix_trigger) -> (diagram_filename, caption)
# Triggered immediately AFTER the matching heading paragraph is added.
DIAGRAM_HOOKS: dict[tuple[str, str], list[tuple[str, str]]] = {
    ("00-overview-assumptions-actors-moscow.md", "### 0.3"): [
        ("01-system-architecture.png", "Hình 1 — Kiến trúc tổng thể: Modular Monolith (15 Modules, 16 PostgreSQL Schemas) & Hạ tầng Phase 3"),
    ],
    ("01-modules-catalog-promotion-cart.md", "## 2.2"): [
        ("05-pricing-stacking-prorata.png", "Hình 5 — Pipeline Khuyến mãi 4 tầng (Pro-Rata) & Quy trình Đổi trả Hàng tươi sống vs Đồ khô"),
    ],
    ("02-modules-payment-ordering-fulfillment.md", "### State Machine (`Order.status`)"): [
        ("02-order-state-machine.png", "Hình 2 — Vòng đời Đơn hàng Siêu thị (Order State Machine đầy đủ)"),
    ],
    ("03-modules-inventory-procurement.md", "### Thuật toán cốt lõi"): [
        ("04-two-tier-inventory-fefo.png", "Hình 4 — Cơ chế Tồn kho 2 tầng, Xuất lô FEFO & Job quét Hạn sử dụng (Luồng 7)"),
    ],
    ("03-modules-inventory-procurement.md", "## 2.7"): [
        ("06-procurement-rtv-3waymatch.png", "Hình 6 — Luồng Nhập hàng NCC (PR → PO → GRN + QC → 3-Way Match AP) & Trả hàng NCC (RTV)"),
    ],
    ("05-e2e-business-flows.md", "## Luồng 1"): [
        ("03-e2e-order-checkout-fulfillment.png", "Hình 3 — Luồng 1 End-to-End: Đặt hàng → Thanh toán IPN → Đóng gói FEFO → Giao → HĐĐT & Loyalty"),
    ],
    ("07-technical-architecture-redis-kafka-microservices.md", "### 5.2"): [
        ("08-microservices-strangler.png", "Hình 8 — Kiến trúc đích & Lộ trình tách Microservices 6 đợt (Strangler Fig Pattern)"),
    ],
    ("07-technical-architecture-redis-kafka-microservices.md", "### 5.5"): [
        ("07-kafka-outbox-saga.png", "Hình 7 — Transactional Outbox / Kafka KRaft / DLT & Flash Sale Lua Gatekeeper"),
    ],
    ("08-roadmap-and-risks.md", "## 7."): [
        ("09-roadmap-phases.png", "Hình 9 — Lộ trình triển khai 5 Phase cho 1 Developer Solo (~15–18 giờ/tuần)"),
    ],
}


# ---------------------------------------------------------------------------
# Low-level OOXML helpers
# ---------------------------------------------------------------------------
def set_cell_shading(cell, fill_hex: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tc_pr.append(shd)


def set_cell_margins(cell, top=80, bottom=80, left=110, right=110):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def set_table_borders(table, color=HEX_BORDER, sz="4"):
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'</w:tblBorders>'
    )
    tbl_pr.append(borders)


def set_box_borders(table, accent_hex: str, border_hex=HEX_BORDER):
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'  <w:bottom w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'  <w:left w:val="single" w:sz="24" w:space="0" w:color="{accent_hex}"/>'
        f'  <w:right w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'</w:tblBorders>'
    )
    tbl_pr.append(borders)


def set_row_repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:tblHeader"))


def set_row_cant_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:cantSplit"))


def add_field(paragraph, field_instr: str, placeholder_text: str = ""):
    run_begin = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    fld_begin.set(qn("w:dirty"), "true")
    run_begin._r.append(fld_begin)

    run_instr = paragraph.add_run()
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {field_instr} "
    run_instr._r.append(instr)

    run_sep = paragraph.add_run()
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    run_sep._r.append(fld_sep)

    if placeholder_text:
        r_ph = paragraph.add_run(placeholder_text)
        r_ph.font.name = "Segoe UI"
        r_ph.font.size = Pt(9.5)
        r_ph.font.italic = True
        r_ph.font.color.rgb = RGB_MUTED

    run_end = paragraph.add_run()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run_end._r.append(fld_end)


def set_paragraph_bottom_border(paragraph, color_hex=HEX_BORDER, sz="6"):
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'  <w:bottom w:val="single" w:sz="{sz}" w:space="4" w:color="{color_hex}"/>'
        f'</w:pBdr>'
    )
    p_pr.append(p_bdr)


# ---------------------------------------------------------------------------
# Inline Markdown renderer
# ---------------------------------------------------------------------------
INLINE_PATTERN = re.compile(
    r"(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[([^\]]+)\]\(([^)]+)\))"
)


def add_formatted_runs(paragraph, text: str, base_size=10.0, base_color=RGB_SLATE, base_bold=False):
    pos = 0
    for m in INLINE_PATTERN.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos:m.start()])
            r.font.name = "Segoe UI"
            r.font.size = Pt(base_size)
            r.font.bold = base_bold
            r.font.color.rgb = base_color

        token = m.group(0)
        if token.startswith("`") and token.endswith("`"):
            r = paragraph.add_run(token[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(max(base_size - 0.8, 8.0))
            r.font.bold = base_bold
            r.font.color.rgb = RGB_TEAL
        elif token.startswith("**") and token.endswith("**"):
            inner = token[2:-2]
            add_formatted_runs(paragraph, inner, base_size=base_size, base_color=RGB_NAVY if base_color == RGB_SLATE else base_color, base_bold=True)
        elif token.startswith("*") and token.endswith("*"):
            r = paragraph.add_run(token[1:-1])
            r.font.name = "Segoe UI"
            r.font.size = Pt(base_size)
            r.font.italic = True
            r.font.bold = base_bold
            r.font.color.rgb = base_color
        elif token.startswith("["):
            label = m.group(2)
            r = paragraph.add_run(label)
            r.font.name = "Segoe UI"
            r.font.size = Pt(base_size)
            r.font.bold = base_bold
            r.font.color.rgb = RGB_BLUE
        pos = m.end()

    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        r.font.name = "Segoe UI"
        r.font.size = Pt(base_size)
        r.font.bold = base_bold
        r.font.color.rgb = base_color


# ---------------------------------------------------------------------------
# Block renderers
# ---------------------------------------------------------------------------
def add_callout(doc: Document, lines: list[str]):
    alert_key = "NOTE"
    cleaned: list[str] = []
    for idx, raw in enumerate(lines):
        s = raw.strip()
        if idx == 0:
            m = re.match(r"^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*(.*)$", s)
            if m:
                alert_key = m.group(1)
                if m.group(2):
                    cleaned.append(m.group(2))
                continue
        if s:
            cleaned.append(s)

    bg_hex, accent_hex, badge = ALERT_STYLES.get(alert_key, ALERT_STYLES["NOTE"])
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.75)
    set_cell_shading(cell, bg_hex)
    set_cell_margins(cell, top=110, bottom=110, left=160, right=140)
    set_box_borders(tbl, accent_hex, bg_hex)
    set_row_cant_split(tbl.rows[0])

    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(3)
    rb = p0.add_run(badge)
    rb.font.name = "Segoe UI"
    rb.font.size = Pt(8.5)
    rb.font.bold = True
    rb.font.color.rgb = RGBColor.from_string(accent_hex)

    for i, line in enumerate(cleaned):
        p = cell.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(2 if i < len(cleaned) - 1 else 0)
        p.paragraph_format.line_spacing = 1.15
        add_formatted_runs(p, line, base_size=9.4, base_color=RGB_SLATE)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def add_code_block(doc: Document, lang: str, code_lines: list[str], chapter_name: str):
    if lang.lower() == "mermaid":
        # Replace raw Mermaid code with a clean visual reference box
        add_callout(
            doc,
            [
                f"[!NOTE] Sơ đồ Mermaid tương tác nằm trong file nguồn `docs/blueprint/{chapter_name}` (xem bằng Markdown Preview trong IDE/VS Code) và đã được vẽ trực quan trong các Hình PNG đính kèm của tài liệu Word này."
            ],
        )
        return

    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.75)
    set_cell_shading(cell, HEX_CODE_BG)
    set_cell_margins(cell, top=90, bottom=90, left=130, right=110)
    set_box_borders(tbl, HEX_BLUE, HEX_BORDER)

    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.08
    if lang:
        rl = p.add_run(f"[{lang.upper()}]\n")
        rl.font.name = "Consolas"
        rl.font.size = Pt(7.5)
        rl.font.bold = True
        rl.font.color.rgb = RGB_BLUE

    code_text = "\n".join(code_lines)
    rc = p.add_run(code_text)
    rc.font.name = "Consolas"
    rc.font.size = Pt(7.8)
    rc.font.color.rgb = RGB_CODE

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def parse_md_table_row(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def add_markdown_table(doc: Document, table_lines: list[str]):
    if len(table_lines) < 2:
        return
    headers = parse_md_table_row(table_lines[0])
    ncols = len(headers)
    data_rows = []
    for raw in table_lines[2:]:
        cells = parse_md_table_row(raw)
        if len(cells) < ncols:
            cells += [""] * (ncols - len(cells))
        data_rows.append(cells[:ncols])

    # Estimate relative column weights from content length
    weights = []
    for c in range(ncols):
        max_len = max([len(headers[c])] + [min(len(r[c]), 65) for r in data_rows] + [4])
        weights.append(max(min(max_len, 55), 5))
    total_w = sum(weights)
    usable_in = 6.75
    col_widths = [Inches(usable_in * (w / total_w)) for w in weights]

    tbl = doc.add_table(rows=1 + len(data_rows), cols=ncols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl, HEX_BORDER, sz="4")

    # Header row
    hdr_row = tbl.rows[0]
    set_row_repeat_header(hdr_row)
    set_row_cant_split(hdr_row)
    for c, htext in enumerate(headers):
        cell = hdr_row.cells[c]
        cell.width = col_widths[c]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, HEX_NAVY)
        set_cell_margins(cell, top=80, bottom=80, left=85, right=85)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.1
        add_formatted_runs(p, htext, base_size=8.6, base_color=RGB_WHITE, base_bold=True)

    # Data rows
    font_sz = 8.4 if ncols <= 4 else 8.0
    for r_idx, row_vals in enumerate(data_rows):
        row = tbl.rows[r_idx + 1]
        set_row_cant_split(row)
        bg = HEX_ROW_ALT if r_idx % 2 == 1 else "FFFFFF"
        for c, val in enumerate(row_vals):
            cell = row.cells[c]
            cell.width = col_widths[c]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            if bg != "FFFFFF":
                set_cell_shading(cell, bg)
            set_cell_margins(cell, top=65, bottom=65, left=85, right=85)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12
            add_formatted_runs(p, val, base_size=font_sz, base_color=RGB_SLATE)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(5)


def add_diagram_image(doc: Document, filename: str, caption: str):
    img_path = DIAGRAMS_DIR / filename
    if not img_path.exists():
        raise FileNotFoundError(f"Missing diagram PNG: {img_path}. Run render_diagrams.py first.")

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    run = p_img.add_run()
    run.add_picture(str(img_path), width=Inches(6.65))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(8)
    rc = p_cap.add_run(caption)
    rc.font.name = "Segoe UI"
    rc.font.size = Pt(8.8)
    rc.font.italic = True
    rc.font.bold = True
    rc.font.color.rgb = RGB_NAVY


# ---------------------------------------------------------------------------
# Document setup: Cover, TOC, Header/Footer, Styles
# ---------------------------------------------------------------------------
def configure_styles(doc: Document):
    normal = doc.styles["Normal"]
    normal.font.name = "Segoe UI"
    normal.font.size = Pt(10.0)
    normal.font.color.rgb = RGB_SLATE
    normal.paragraph_format.line_spacing = 1.18
    normal.paragraph_format.space_after = Pt(4)

    heading_specs = [
        ("Heading 1", 16.0, RGB_NAVY, 10, 6),
        ("Heading 2", 13.0, RGB_BLUE, 10, 4),
        ("Heading 3", 11.2, RGB_TEAL, 8, 3),
        ("Heading 4", 10.2, RGB_NAVY, 6, 2),
    ]
    for name, sz, color, sb, sa in heading_specs:
        st = doc.styles[name]
        st.font.name = "Segoe UI"
        st.font.size = Pt(sz)
        st.font.bold = True
        st.font.color.rgb = color
        st.paragraph_format.space_before = Pt(sb)
        st.paragraph_format.space_after = Pt(sa)
        st.paragraph_format.keep_with_next = True


def setup_page_layout(doc: Document):
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)
    sec.left_margin = Cm(1.8)
    sec.right_margin = Cm(1.8)
    sec.different_first_page_header_footer = True

    # Running Header
    hdr_p = sec.header.paragraphs[0]
    hdr_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r_hdr = hdr_p.add_run("Supermarket E-Commerce Omnichannel (VN) — Master Architecture & Business Blueprint v1.0")
    r_hdr.font.name = "Segoe UI"
    r_hdr.font.size = Pt(8.2)
    r_hdr.font.italic = True
    r_hdr.font.color.rgb = RGB_MUTED
    set_paragraph_bottom_border(hdr_p, HEX_BORDER, sz="4")

    # Running Footer with PAGE / NUMPAGES
    ftr_p = sec.footer.paragraphs[0]
    ftr_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = ftr_p.add_run("e-commerce-java · Spring Boot 4.0.6 · Java 25 · PostgreSQL · Redis · Kafka · Next.js 16   |   Trang ")
    r1.font.name = "Segoe UI"
    r1.font.size = Pt(8.2)
    r1.font.color.rgb = RGB_MUTED
    add_field(ftr_p, "PAGE", "1")
    r2 = ftr_p.add_run(" / ")
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(8.2)
    r2.font.color.rgb = RGB_MUTED
    add_field(ftr_p, "NUMPAGES", "1")


def build_cover_page(doc: Document):
    # Top navy banner table
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    banner.autofit = False
    c = banner.cell(0, 0)
    c.width = Inches(6.75)
    set_cell_shading(c, HEX_NAVY)
    set_cell_margins(c, top=320, bottom=320, left=260, right=260)

    p_tag = c.paragraphs[0]
    p_tag.paragraph_format.space_after = Pt(6)
    rt = p_tag.add_run("SOLUTION ARCHITECTURE & BUSINESS ANALYSIS MASTER BLUEPRINT")
    rt.font.name = "Segoe UI"
    rt.font.size = Pt(9.5)
    rt.font.bold = True
    rt.font.color.rgb = RGBColor(0x93, 0xC5, 0xFD)

    p_title = c.add_paragraph()
    p_title.paragraph_format.space_after = Pt(8)
    r_main = p_title.add_run("HỆ THỐNG THƯƠNG MẠI ĐIỆN TỬ\nBÁN LẺ SIÊU THỊ OMNICHANNEL")
    r_main.font.name = "Segoe UI"
    r_main.font.size = Pt(23.0)
    r_main.font.bold = True
    r_main.font.color.rgb = RGB_WHITE

    p_sub = c.add_paragraph()
    p_sub.paragraph_format.space_after = Pt(0)
    r_sub = p_sub.add_run(
        "Thiết kế chuẩn thực tế thị trường Việt Nam · Chiến lược Monolith First → Microservices\n"
        "Đủ 14 Module nghiệp vụ · 7 Luồng End-to-End · 16 PostgreSQL Schemas · Redis · Kafka · Lộ trình 5 Phase"
    )
    r_sub.font.name = "Segoe UI"
    r_sub.font.size = Pt(10.5)
    r_sub.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

    for _ in range(2):
        doc.add_paragraph()

    # Executive metadata summary table
    today_str = datetime.date.today().strftime("%d/%m/%Y")
    meta_rows = [
        ("Dự án & Repo", "e-commerce-java (com.example.e_commerce_java)"),
        ("Phiên bản tài liệu", "v1.0 — Master Blueprint đọc-để-code (Không chứa code ứng dụng)"),
        ("Tech Stack thực tế", "Spring Boot 4.0.6 · Java 25 · PostgreSQL 16 · Redis 7 · Kafka KRaft · MinIO · Docker · Next.js 16.3.4"),
        ("Chiến lược kiến trúc", "Modular Monolith (15 Modules / 16 Schemas) → Tách dần Microservices (Strangler Fig 6 đợt)"),
        ("Khung pháp lý VN áp dụng", "NĐ 123/2020 & NĐ 70/2025/NĐ-CP (HĐĐT MTT) · NĐ 52/2024/NĐ-CP (Thanh toán) · Luật BVQLNTD 19/2023/QH15 · NĐ 85/2021/NĐ-CP · Luật BVDLCN 91/2025/QH15 · Địa chỉ 2 cấp Tỉnh–Xã 2025"),
        ("Nhân lực & Nhịp học", "1 Developer solo (~15–18 giờ/tuần) · Phase 1 MVP chạy End-to-End trong 8 tuần"),
        ("Ngày biên dịch", f"{today_str} (sinh tự động từ docs/blueprint/00..08.md)"),
    ]
    mt = doc.add_table(rows=len(meta_rows), cols=2)
    mt.alignment = WD_TABLE_ALIGNMENT.CENTER
    mt.autofit = False
    set_table_borders(mt, HEX_BORDER, sz="4")
    for idx, (k, v) in enumerate(meta_rows):
        row = mt.rows[idx]
        set_row_cant_split(row)
        c0, c1 = row.cells[0], row.cells[1]
        c0.width, c1.width = Inches(2.05), Inches(4.70)
        set_cell_shading(c0, "EFF6FF")
        set_cell_margins(c0, top=90, bottom=90, left=120, right=100)
        set_cell_margins(c1, top=90, bottom=90, left=120, right=120)
        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_after = Pt(0)
        rk = p0.add_run(k)
        rk.font.name = "Segoe UI"
        rk.font.size = Pt(9.5)
        rk.font.bold = True
        rk.font.color.rgb = RGB_NAVY
        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_after = Pt(0)
        rv = p1.add_run(v)
        rv.font.name = "Segoe UI"
        rv.font.size = Pt(9.5)
        rv.font.color.rgb = RGB_SLATE

    doc.add_paragraph()
    add_callout(
        doc,
        [
            "[!TIP] Cách dùng tài liệu hiệu quả: Đọc trọn bộ Chương 00 trước để nắm 11 quyết định kiến trúc (ADR) và 10 tác nhân. Khi bắt tay code từng module, mở đúng chương tương ứng (01–04) và đối chiếu 7 luồng ở Chương 05 + danh sách checklist Phase 0–4 ở Chương 08. Mỗi lần bạn chỉnh sửa bất kỳ file Markdown nào trong docs/blueprint/, chạy lại `python docs/scripts/build_docx.py` để cập nhật file Word này trong 2 giây."
        ],
    )
    doc.add_page_break()


def build_toc_page(doc: Document):
    p_h = doc.add_paragraph()
    p_h.paragraph_format.space_after = Pt(8)
    r = p_h.add_run("MỤC LỤC TỰ ĐỘNG")
    r.font.name = "Segoe UI"
    r.font.size = Pt(15.0)
    r.font.bold = True
    r.font.color.rgb = RGB_NAVY
    set_paragraph_bottom_border(p_h, HEX_NAVY, sz="12")

    add_callout(
        doc,
        [
            "[!IMPORTANT] Khi mở file trong Microsoft Word lần đầu, bấm chuột phải vào vùng Mục lục bên dưới → chọn Update Field → Update entire table (hoặc nhấn Ctrl+A rồi F9) để Word tự động điền toàn bộ số trang."
        ],
    )

    p_toc = doc.add_paragraph()
    p_toc.paragraph_format.space_before = Pt(4)
    p_toc.paragraph_format.space_after = Pt(12)
    add_field(p_toc, 'TOC \\o "1-3" \\h \\z \\u', "[Chuột phải → Update Field để hiển thị mục lục tự động kèm số trang]")

    p_list_h = doc.add_paragraph()
    p_list_h.paragraph_format.space_before = Pt(8)
    p_list_h.paragraph_format.space_after = Pt(4)
    rl = p_list_h.add_run("Cấu trúc 9 Chương & 9 Sơ Đồ Nhúng Trong Tài Liệu")
    rl.font.name = "Segoe UI"
    rl.font.size = Pt(11.5)
    rl.font.bold = True
    rl.font.color.rgb = RGB_BLUE

    toc_summary = [
        "| Chương | File Markdown nguồn | Nội dung trọng tâm | Sơ đồ PNG nhúng |",
        "|---|---|---|---|",
        "| 00 | `00-overview-assumptions-actors-moscow.md` | Giả định, hiện trạng repo, 11 ADR, 10 Actors, MoSCoW 4 Phase | Hình 1 (Kiến trúc tổng thể) |",
        "| 01 | `01-modules-catalog-promotion-cart.md` | Catalog đa ĐVT/VAT, Pricing 4 tầng/Pro-rata, Giỏ hàng & Phí ship | Hình 5 (Pricing 4 tầng & Đổi trả) |",
        "| 02 | `02-modules-payment-ordering-fulfillment.md` | Payment (VNPay/MoMo/NĐ 52), Order State Machine, Store/Fulfillment/COD | Hình 2 (Order State Machine) |",
        "| 03 | `03-modules-inventory-procurement.md` | Kho 2 tầng FEFO/Kiểm kê/Điều chuyển, Mua hàng PR/PO/GRN+QC/RTV/AP | Hình 4 (FEFO) & Hình 6 (PO/RTV) |",
        "| 04 | `04-modules-aftersales-loyalty-support-einvoice-reporting-rbac.md` | Đổi trả tươi/khô, Loyalty/Địa chỉ 2 cấp, CSKH, HĐĐT NĐ 70, Báo cáo, RBAC | *(Dùng chung Hình 5)* |",
        "| 05 | `05-e2e-business-flows.md` | 7 Luồng nghiệp vụ End-to-End chuẩn siêu thị | Hình 3 (Luồng 1 Checkout → HĐĐT) |",
        "| 06 | `06-postgresql-data-model.md` | ERD tổng thể, 16 PostgreSQL Schemas (~59 bảng), Indexes & Flyway V1–V11 | *(Tham chiếu Hình 1 & Bảng 16 schema)* |",
        "| 07 | `07-technical-architecture-redis-kafka-microservices.md` | Modular Monolith, 6 đợt Microservices, Kafka 15 events, Redis 6 cases, 5 bài toán khó, NFR | Hình 7 (Outbox/Flash Sale) & Hình 8 (Micro) |",
        "| 08 | `08-roadmap-and-risks.md` | Lộ trình Phase 0–4 cho 1 dev solo, Checklist, Mock/Cắt bỏ, Seed Data & 12 Rủi ro | Hình 9 (Timeline 5 Phase) |",
    ]
    add_markdown_table(doc, toc_summary)


# ---------------------------------------------------------------------------
# Chapter Markdown Parser
# ---------------------------------------------------------------------------
def append_markdown_chapter(doc: Document, md_path: Path, is_first_chapter: bool):
    if not is_first_chapter:
        doc.add_page_break()
    else:
        doc.add_page_break()

    fname = md_path.name
    lines = md_path.read_text(encoding="utf-8").splitlines()
    i = 0
    n = len(lines)
    inserted_hooks: set[tuple[str, str]] = set()

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # Skip horizontal rules or blank lines
        if not stripped or stripped == "---":
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            code_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # consume closing fence
            add_code_block(doc, lang, code_lines, fname)
            continue

        # Markdown Table
        if stripped.startswith("|") and i + 1 < n and re.match(r"^\|[\s:\-\|]+\|$", lines[i + 1].strip()):
            tbl_lines = [line]
            i += 1
            while i < n and lines[i].strip().startswith("|"):
                tbl_lines.append(lines[i])
                i += 1
            add_markdown_table(doc, tbl_lines)
            continue

        # Blockquote / Callout
        if stripped.startswith(">"):
            bq_lines = []
            while i < n and lines[i].strip().startswith(">"):
                bq_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            add_callout(doc, bq_lines)
            continue

        # Headings (# .. ####)
        hm = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if hm:
            level = len(hm.group(1))
            htext = hm.group(2).strip()
            p = doc.add_heading("", level=level)
            add_formatted_runs(
                p,
                htext,
                base_size={1: 15.5, 2: 12.8, 3: 11.0, 4: 10.2}[level],
                base_color={1: RGB_NAVY, 2: RGB_BLUE, 3: RGB_TEAL, 4: RGB_NAVY}[level],
                base_bold=True,
            )
            if level == 1:
                set_paragraph_bottom_border(p, HEX_NAVY, sz="10")

            # Check diagram hooks right after heading
            for (hook_file, hook_prefix), diagrams in DIAGRAM_HOOKS.items():
                if hook_file == fname and stripped.startswith(hook_prefix) and (hook_file, hook_prefix) not in inserted_hooks:
                    inserted_hooks.add((hook_file, hook_prefix))
                    for diag_file, diag_cap in diagrams:
                        add_diagram_image(doc, diag_file, diag_cap)
            i += 1
            continue

        # Unordered list / Checkbox list (supports 2-space nested bullets)
        bm = re.match(r"^(\s*)([-*])\s+(.*)$", line)
        if bm:
            indent_spaces = len(bm.group(1))
            item_text = bm.group(3).strip()
            is_checkbox = False
            if item_text.startswith("[ ] "):
                item_text = "☐  " + item_text[4:]
                is_checkbox = True
            elif item_text.startswith("[x] ") or item_text.startswith("[X] "):
                item_text = "☑  " + item_text[4:]
                is_checkbox = True

            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.24 + (0.22 if indent_spaces >= 2 else 0))
            p.paragraph_format.first_line_indent = Inches(-0.16)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(2.5)
            p.paragraph_format.line_spacing = 1.15
            if not is_checkbox:
                rb = p.add_run("•  " if indent_spaces < 2 else "◦  ")
                rb.font.name = "Segoe UI"
                rb.font.size = Pt(9.8)
                rb.font.bold = True
                rb.font.color.rgb = RGB_BLUE if indent_spaces < 2 else RGB_TEAL
            add_formatted_runs(p, item_text, base_size=9.6, base_color=RGB_SLATE)
            i += 1
            continue

        # Ordered list
        om = re.match(r"^(\s*)(\d+)\.\s+(.*)$", line)
        if om:
            indent_spaces = len(om.group(1))
            num = om.group(2)
            item_text = om.group(3).strip()
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.28 + (0.20 if indent_spaces >= 2 else 0))
            p.paragraph_format.first_line_indent = Inches(-0.22)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(2.5)
            p.paragraph_format.line_spacing = 1.15
            rn = p.add_run(f"{num}. ")
            rn.font.name = "Segoe UI"
            rn.font.size = Pt(9.6)
            rn.font.bold = True
            rn.font.color.rgb = RGB_NAVY
            add_formatted_runs(p, item_text, base_size=9.6, base_color=RGB_SLATE)
            i += 1
            continue

        # Regular paragraph (merge consecutive plain lines)
        para_parts = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt == "---"
                or nxt.startswith("#")
                or nxt.startswith("```")
                or nxt.startswith("|")
                or nxt.startswith(">")
                or re.match(r"^[-*]\s+", nxt)
                or re.match(r"^\d+\.\s+", nxt)
            ):
                break
            para_parts.append(nxt)
            i += 1
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.18
        add_formatted_runs(p, " ".join(para_parts), base_size=9.8, base_color=RGB_SLATE)


def main():
    chapters = sorted(BLUEPRINT_DIR.glob("[0-9][0-9]-*.md"))
    if not chapters:
        raise RuntimeError(f"No blueprint chapters found in {BLUEPRINT_DIR}")

    doc = Document()
    configure_styles(doc)
    setup_page_layout(doc)
    build_cover_page(doc)
    build_toc_page(doc)

    for idx, ch in enumerate(chapters):
        append_markdown_chapter(doc, ch, is_first_chapter=(idx == 0))

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_DOCX))
    print(f"Generated Word document: {OUT_DOCX} ({OUT_DOCX.stat().st_size // 1024} KB, {len(chapters)} chapters)")


if __name__ == "__main__":
    main()
