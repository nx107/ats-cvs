#!/usr/bin/env python3
"""Build an ATS-pure, table-free DOCX CV from structured JSON using python-docx.

Design guarantees:
- ZERO tables (right-aligned dates use single-paragraph tab stops)
- ZERO text boxes, drawings, or embedded images
- ZERO contact details in Word headers or footers (all content in w:body)
- Visible URL text paired with live clickable Word hyperlinks
- Supports A4 & US Letter, English LTR & Arabic RTL

The DOCX mirrors resources/ats-cv.typ so PDF and DOCX stay synchronized: the same section order,
the same wording for ongoing entries ("Start – Present", "In progress") and the same spacing
tokens. Simple lists (certifications, courses, awards, publications, memberships) are
regular-weight bulleted lines. Spacing follows one rule in both builders: a gap introduces the
element AFTER it, and no section leaves a trailing gap, so every heading sits the same distance
below whatever precedes it (only a heading's own bottom border room stays on the heading).

A user who answered "skip" gets a document built from the available information: missing dates,
providers or other optional facts produce WARNING lines on stderr, never an error exit.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).resolve().parent))

from audit_ats import GLYPH_BOX_FACTOR, MIN_TITLE_SUB_GAP, WORD_LINE_FACTOR  # noqa: E402
from cv_checks import collect_content_warnings, structural_errors  # noqa: E402

DEFAULT_TITLES_EN = {
    "summary": "PROFESSIONAL SUMMARY",
    "experience": "PROFESSIONAL EXPERIENCE",
    "internships": "INTERNSHIPS & PRACTICAL EXPERIENCE",
    "projects": "PROJECTS",
    "skills": "TECHNICAL SKILLS",
    "education": "EDUCATION",
    "certifications": "CERTIFICATIONS",
    "courses": "COURSES & WORKSHOPS",
    "languages": "LANGUAGES",
    "volunteer": "VOLUNTEER EXPERIENCE",
    "awards": "AWARDS & ACHIEVEMENTS",
    "publications": "PUBLICATIONS",
    "memberships": "PROFESSIONAL MEMBERSHIPS",
}

DEFAULT_TITLES_AR = {
    "summary": "الملخص المهني",
    "experience": "الخبرات العملية",
    "internships": "التدريب العملي والسريري",
    "projects": "المشاريع",
    "skills": "المهارات",
    "education": "التعليم",
    "certifications": "الشهادات المهنية",
    "courses": "الدورات التدريبية",
    "languages": "اللغات",
    "volunteer": "العمل التطوعي",
    "awards": "الجوائز والإنجازات",
    "publications": "الأبحاث والمنشورات",
    "memberships": "العضويات المهنية",
}

DEFAULT_ORDER = [
    "summary",
    "experience",
    "internships",
    "projects",
    "skills",
    "education",
    "certifications",
    "courses",
    "languages",
    "volunteer",
    "awards",
    "publications",
    "memberships",
]

# Vertical rhythm in em of the body font, scaled by meta.spacing_scale. These MUST match the
# `#let t-*` tokens in resources/ats-cv.typ (tests/test_cv_builder.py checks that they do).
SPACING_TOKENS = {
    "title_sub": 0.7,     # entry title -> employer / institution line
    "sub_body": 0.85,     # sub-line -> bullets
    "entry": 1.0,         # between entries
    "list_item": 0.55,    # between rows of a simple list, and around a row's detail line
    "list_bullet": 0.42,  # between bullets (0.5 in Arabic, see build_docx)
    "contact": 0.6,       # between contact lines
    "heading_above": 1.35,
    "heading_below": 0.75,
}
NAME_GAP_EM = 0.5        # under the 20pt name, in em of the name (never below 10.5pt raw)
NAME_MIN_GAP_PT = 10.5
NAME_OVERLAP_PT = 5.1    # descender of the 20pt name + ascender of the line under it, as measured

# Line sizes, identical to resources/ats-cv.typ. The name is fixed; the headline and headings are
# never smaller than the body, the sub-line, date and small sizes never larger than it. DOCX stores
# sizes in half-points, so every value here is a whole half-point: Word shows exactly this size.
NAME_SIZE_PT = 20.0
HEADLINE_SIZE_PT = 11.0
HEADING_SIZE_PT = 11.0
SUB_SIZE_PT = 10.0   # employer / institution line
DATE_SIZE_PT = 9.5   # dates, contact lines, technologies, coursework
SMALL_SIZE_PT = 9.5  # project URL and the detail line under a list row
# Floors for raw em gaps, whatever meta.spacing_scale is (the template's calc.max(...)): bullets are
# never tighter than MIN_BULLET_GAP_EM; list rows, skill groups and contact lines never tighter than
# nominal bullets.
MIN_BULLET_GAP_EM = 0.34
MIN_ROW_GAP_EM = 0.42
# A structural gap (title to sub-line, sub-line to bullets, entry to entry, heading) never drops
# below 3pt of clear space plus this much em for the overlap of the two lines (the template's
# `overlap-em` and `min-raw`): 0.40em in Latin text, 0.50em in Arabic.
STRUCTURAL_OVERLAP_EM = 0.40
STRUCTURAL_OVERLAP_EM_AR = 0.50
# Entries sit clearly apart from the previous entry (the template's gap-entry floor: +0.40em
# above the structural floor), and header lines stay slightly more open (+0.15em: gap-head).
ENTRY_EXTRA_EM = 0.40
HEAD_EXTRA_EM = 0.15
TWIP_PT = 0.05  # Word stores paragraph spacing in twentieths of a point

# Word's line box is taller than the glyphs (WORD_LINE_FACTOR) and the extra leading of multiple
# line spacing sits ABOVE the line. The paragraph spacing that *looks* like the template's gap()
# is therefore smaller than Typst's raw value. MIN_CLEAR_GAP_PT is the same clear gap audit_ats.py
# requires between a title and its sub-line (both constants are shared with audit_ats.py).
MIN_CLEAR_GAP_PT = MIN_TITLE_SUB_GAP
TYPE_OVERLAP = 0.25  # descender + ascender overlap of adjacent text lines, in em
BORDER_ROOM_PT = 3.75  # space a heading's bottom border takes below its text

TEXT_DARK = RGBColor(0x11, 0x11, 0x11)
TEXT_SUB = RGBColor(0x22, 0x22, 0x22)


def set_paragraph_rtl(paragraph, is_rtl: bool) -> None:
    if not is_rtl:
        return
    p_pr = paragraph._p.get_or_add_pPr()
    bidi = OxmlElement("w:bidi")
    p_pr.append(bidi)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT


def set_run_font(run, font_name: str, size_pt: float, bold: bool = False, italic: bool = False, color: RGBColor = TEXT_DARK, is_rtl: bool = False) -> None:
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color
    r_pr = run._r.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    r_fonts.set(qn("w:ascii"), font_name)
    r_fonts.set(qn("w:hAnsi"), font_name)
    r_fonts.set(qn("w:cs"), font_name)
    if is_rtl:
        rtl_el = OxmlElement("w:rtl")
        r_pr.append(rtl_el)


def add_hyperlink(paragraph, url: str, label: str, font_name: str, size_pt: float) -> None:
    """Attach a real clickable hyperlink with visible text label."""
    part = paragraph.part
    r_id = part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)

    new_run = OxmlElement("w:r")
    r_pr = OxmlElement("w:rPr")

    r_fonts = OxmlElement("w:rFonts")
    r_fonts.set(qn("w:ascii"), font_name)
    r_fonts.set(qn("w:hAnsi"), font_name)
    r_fonts.set(qn("w:cs"), font_name)
    r_pr.append(r_fonts)

    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(round(size_pt * 2))))
    r_pr.append(sz)

    sz_cs = OxmlElement("w:szCs")
    sz_cs.set(qn("w:val"), str(int(round(size_pt * 2))))
    r_pr.append(sz_cs)

    color = OxmlElement("w:color")
    color.set(qn("w:val"), "111111")
    r_pr.append(color)

    new_run.append(r_pr)
    text_el = OxmlElement("w:t")
    text_el.set(qn("xml:space"), "preserve")
    text_el.text = label
    new_run.append(text_el)

    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def add_bottom_border(paragraph, color_hex: str = "333333", size_eighths_pt: int = 6) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size_eighths_pt))
    bottom.set(qn("w:space"), "3")
    bottom.set(qn("w:color"), color_hex)
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def _s(value) -> str:
    return str(value or "").strip()


def date_range(start_d: str, end_d: str, present_word: str = "Present") -> str:
    """Both dates -> "Start – End"; a start without an end -> "Start – Present"; else what exists."""
    start_d, end_d = _s(start_d), _s(end_d)
    if start_d and end_d:
        return f"{start_d} – {end_d}"
    if start_d:
        return f"{start_d} – {present_word}"
    return end_d


def ongoing_range(start_d: str, end_d: str, present_word: str = "Present", progress_word: str = "In progress") -> str:
    """Internships and placements: no dates at all -> "In progress". Never counts elapsed time."""
    return date_range(start_d, end_d, present_word) or progress_word


def build_docx(data: dict, output_path: Path) -> None:
    meta = data.get("meta", {}) or {}
    contact = data.get("contact", {}) or {}

    lang = str(meta.get("language", "en"))
    is_ar = lang == "ar"
    is_rtl = meta.get("direction", "rtl" if is_ar else "ltr") == "rtl"
    page_size = meta.get("page_size", "a4")
    font_name = str(meta.get("font_family", "Arial"))
    base_pt = float(meta.get("font_size_pt", 10.2))
    margin_mm = float(meta.get("margin_mm", 15.0))
    line_spacing = float(meta.get("line_spacing", 1.14))
    spacing_scale = float(meta.get("spacing_scale", 1.0))
    present_word = "حتى الآن" if is_ar else "Present"
    # The template's heading-size / sub-size / date-size / small-size: capped or raised to the body.
    heading_pt = max(HEADING_SIZE_PT, base_pt)
    headline_pt = max(HEADLINE_SIZE_PT, base_pt)
    sub_pt = min(SUB_SIZE_PT, base_pt)
    date_pt = min(DATE_SIZE_PT, base_pt)
    small_pt = min(SMALL_SIZE_PT, base_pt)
    list_bullet = 0.5 if is_ar else 0.42  # the template's `#set list(spacing: ...)` per language
    structural_overlap_em = STRUCTURAL_OVERLAP_EM_AR if is_ar else STRUCTURAL_OVERLAP_EM
    progress_word = "قيد التنفيذ" if is_ar else "In progress"

    default_titles = DEFAULT_TITLES_AR if is_ar else DEFAULT_TITLES_EN
    custom_titles = meta.get("section_titles", {}) or {}

    def sec_title(key: str) -> str:
        return str(custom_titles.get(key, default_titles.get(key, key.upper())))

    tech_label = "التقنيات: " if is_ar else "Technologies: "
    course_label = "المقررات ذات الصلة: " if is_ar else "Relevant Coursework: "
    cred_label = "رقم الشهادة: " if is_ar else "Credential ID: "
    list_sep = "، " if is_ar else ", "

    doc = Document()

    # Core document metadata
    full_name = _s(contact.get("full_name"))
    target_role = _s(meta.get("target_role"))
    doc.core_properties.author = full_name
    doc.core_properties.title = f"{full_name} – {target_role}" if target_role else full_name

    # Page geometry (A4 or US Letter)
    section = doc.sections[0]
    if page_size == "letter":
        section.page_width = Inches(8.5)
        section.page_height = Inches(11.0)
    else:
        section.page_width = Mm(210)
        section.page_height = Mm(297)

    m = Mm(margin_mm)
    section.top_margin = m
    section.bottom_margin = m
    section.left_margin = m
    section.right_margin = m

    # Keep headers and footers completely empty (ATS Invariant #4)
    section.different_first_page_header_footer = False

    content_width = section.page_width - section.left_margin - section.right_margin

    # Normal style baseline
    normal_style = doc.styles["Normal"]
    normal_style.font.name = font_name
    normal_style.font.size = Pt(base_pt)
    normal_style.font.color.rgb = TEXT_DARK

    # ---- spacing: every template gap() becomes explicit paragraph spacing --------------------------
    # Consecutive gaps add up, exactly as consecutive v() do in the Typst template.
    def top_leading(size: float) -> float:
        """Leading Word puts above a line of `size` under multiple line spacing."""
        return max(0.0, WORD_LINE_FACTOR * line_spacing - GLYPH_BOX_FACTOR) * size

    def audit_top_leading(size: float) -> float:
        """The leading audit_ats.py credits above a line: none at single spacing, half of it above."""
        return 0.0 if line_spacing <= 1.0 else 0.5 * top_leading(size)

    def clear_floor(size: float) -> float:
        """Spacing that still clears the audit's rhythm check with the leading the audit credits,
        plus a hair for Word's twip rounding."""
        return max(1.5, MIN_CLEAR_GAP_PT + TWIP_PT - audit_top_leading(size))

    def gap_pt(token: float, below: float | None = None, floor: float | None = None, min_em: float | None = None, extra_em: float = 0.0) -> float:
        """Paragraph spacing (pt) that looks like the template's `gap(token)` in the rendered PDF.

        `below` is the font size of the line that follows the gap. `min_em` is a floor for the raw
        em gap, the template's `calc.max(...)` for bullet spacing. Without it the gap is a structural
        one and gets the template's floor: 3pt of clear space plus the overlap of the two lines;
        `extra_em` raises that floor the same way the template's gap-entry / gap-head do.
        """
        size = base_pt if below is None else below
        raw = token * spacing_scale if min_em is None else max(token * spacing_scale, min_em)
        if floor is None:
            raw = max(raw, structural_overlap_em + MIN_CLEAR_GAP_PT / base_pt + extra_em)
        minimum = clear_floor(size) if floor is None else floor
        value = (raw - TYPE_OVERLAP) * base_pt - top_leading(size)
        return round(max(minimum, value), 2)

    def para(before: float = 0.0, after: float = 0.0, keep_with_next: bool = False):
        p = doc.add_paragraph()
        fmt = p.paragraph_format
        fmt.space_before = Pt(before)
        fmt.space_after = Pt(after)
        fmt.line_spacing = line_spacing
        fmt.keep_with_next = keep_with_next
        set_paragraph_rtl(p, is_rtl)
        return p

    def add_heading(title: str) -> None:
        p = para(
            before=gap_pt(SPACING_TOKENS["heading_above"], heading_pt),
            after=max(0.5, gap_pt(SPACING_TOKENS["heading_below"]) - BORDER_ROOM_PT),
            keep_with_next=True,
        )
        run = p.add_run(title)
        set_run_font(run, font_name, heading_pt, bold=True, color=TEXT_DARK, is_rtl=is_rtl)
        add_bottom_border(p)

    def add_right_date(p, right_text: str, size: float) -> None:
        """Right-aligned date via a tab stop (ZERO tables)."""
        tab_align = WD_TAB_ALIGNMENT.LEFT if is_rtl else WD_TAB_ALIGNMENT.RIGHT
        p.paragraph_format.tab_stops.add_tab_stop(content_width, tab_align)
        p.add_run("\t")
        r_date = p.add_run(right_text)
        set_run_font(r_date, font_name, size, bold=False, italic=False, is_rtl=is_rtl)

    def add_title_line(left_runs: list[tuple[str, bool, bool]], right_text: str, before: float = 0.0) -> None:
        """Bold entry title with an optional right-aligned date. The gap to the lines under it is
        carried by the line that follows (leading-gap rule)."""
        p = para(before=before, keep_with_next=True)
        right_text = _s(right_text)
        for text_val, is_bold, is_italic in left_runs:
            if not text_val:
                continue
            r = p.add_run(text_val)
            set_run_font(r, font_name, base_pt, bold=is_bold, italic=(is_italic and not is_ar), is_rtl=is_rtl)
        if right_text:
            add_right_date(p, right_text, date_pt)

    def add_sub_line(text_val: str, before: float = 0.0, italic: bool = False, size: float = sub_pt, url: str = "") -> None:
        p = para(before=before, keep_with_next=True)
        if url:
            add_hyperlink(p, url, text_val, font_name, size)
        else:
            r = p.add_run(text_val)
            set_run_font(r, font_name, size, italic=(italic and not is_ar), is_rtl=is_rtl)

    def _hang(p) -> None:
        p.paragraph_format.left_indent = Inches(0.0) if is_rtl else Inches(0.18)
        p.paragraph_format.right_indent = Inches(0.18) if is_rtl else Inches(0.0)
        p.paragraph_format.first_line_indent = Inches(-0.14)

    def add_bullet(text_val: str, before: float) -> None:
        p = para(before=before)
        _hang(p)
        r_bullet = p.add_run("• ")
        set_run_font(r_bullet, font_name, base_pt, bold=False, is_rtl=is_rtl)
        r_text = p.add_run(text_val)
        set_run_font(r_text, font_name, base_pt, bold=False, is_rtl=is_rtl)

    def add_bullets(items: list, first_before: float = 0.0) -> None:
        """Bullets under an entry: the first carries the gap from the header above it."""
        first = True
        for b in items:
            if _s(b):
                gap_before = first_before if first else gap_pt(list_bullet, base_pt, floor=0.5, min_em=MIN_BULLET_GAP_EM)
                add_bullet(_s(b), gap_before)
                first = False

    def add_list_row(left_text: str, right_text: str = "", before: float = 0.0) -> None:
        """Regular-weight bulleted line, with an optional right-aligned date. Never bold."""
        p = para(before=before)
        _hang(p)
        r_bullet = p.add_run("• ")
        set_run_font(r_bullet, font_name, base_pt, bold=False, is_rtl=is_rtl)
        r_text = p.add_run(left_text)
        set_run_font(r_text, font_name, base_pt, bold=False, is_rtl=is_rtl)
        if _s(right_text):
            add_right_date(p, _s(right_text), date_pt)

    def add_detail_line(parts: list[tuple[str, str]], before: float = 0.0) -> None:
        """Indented line under a list row: (text, url, italic) parts joined by ' | '."""
        p = para(before=before)
        p.paragraph_format.left_indent = Inches(0.0) if is_rtl else Inches(0.18)
        p.paragraph_format.right_indent = Inches(0.18) if is_rtl else Inches(0.0)
        shown = 0
        for text_val, url, italic in parts:
            if not _s(text_val):
                continue
            if shown:
                sep = p.add_run(" | ")
                set_run_font(sep, font_name, small_pt, is_rtl=is_rtl)
            if url:
                add_hyperlink(p, url, text_val, font_name, small_pt)
            else:
                r = p.add_run(text_val)
                set_run_font(r, font_name, small_pt, italic=(italic and not is_ar), is_rtl=is_rtl)
            shown += 1

    def entry_gap(idx: int) -> float:
        return gap_pt(SPACING_TOKENS["entry"], base_pt, extra_em=ENTRY_EXTRA_EM) if idx > 0 else 0.0

    def body_gap(has_sub: bool, below: float) -> float:
        """Gap from an entry header to the lines under it: from the secondary line when there is
        one, otherwise straight from the title (the template's `body-gap`)."""
        token = SPACING_TOKENS["sub_body"] if has_sub else SPACING_TOKENS["title_sub"]
        return gap_pt(token, below)

    def item_gap(idx: int, below: float) -> float:
        """Leading gap before a simple-list row after the first; the first row has none."""
        return gap_pt(SPACING_TOKENS["list_item"], below, floor=0.5, min_em=MIN_ROW_GAP_EM) if idx > 0 else 0.0

    def detail_before() -> float:
        """Leading gap before a row's detail line."""
        return gap_pt(SPACING_TOKENS["list_item"], small_pt, floor=0.5, min_em=MIN_ROW_GAP_EM)

    # ================= CONTACT BLOCK (BODY TOP) =================
    # The name is 20pt: its descender eats into the gap, so the gap is sized from the name itself.
    name_gap = max(NAME_MIN_GAP_PT, NAME_GAP_EM * NAME_SIZE_PT * spacing_scale)

    def name_before(next_pt: float) -> float:
        """Gap under the 20pt name: its descender eats into the gap, so it is sized from the name."""
        return round(max(clear_floor(next_pt), name_gap - NAME_OVERLAP_PT - top_leading(next_pt)), 2)

    p_name = para(keep_with_next=True)
    r_name = p_name.add_run(full_name if is_ar else full_name.upper())
    set_run_font(r_name, font_name, NAME_SIZE_PT, bold=True, color=TEXT_DARK, is_rtl=is_rtl)

    headline = _s(contact.get("headline"))
    if headline:
        p_hl = para(before=name_before(headline_pt), keep_with_next=True)
        r_hl = p_hl.add_run(headline)
        set_run_font(r_hl, font_name, headline_pt, bold=True, color=TEXT_SUB, is_rtl=is_rtl)

    c1_parts: list[tuple[str, str]] = []
    if _s(contact.get("location")):
        c1_parts.append((_s(contact.get("location")), ""))
    if _s(contact.get("work_authorization")):
        c1_parts.append((_s(contact.get("work_authorization")), ""))
    if _s(contact.get("phone")):
        c1_parts.append((_s(contact.get("phone")), ""))
    if _s(contact.get("email")):
        c1_parts.append((_s(contact.get("email")), f"mailto:{_s(contact.get('email'))}"))

    if c1_parts:
        c1_before = gap_pt(SPACING_TOKENS["sub_body"], date_pt, extra_em=HEAD_EXTRA_EM) if headline else name_before(date_pt)
        p_c1 = para(before=c1_before)
        for idx, (lbl, href) in enumerate(c1_parts):
            if idx > 0:
                sep = p_c1.add_run(" | ")
                set_run_font(sep, font_name, date_pt, is_rtl=is_rtl)
            if href:
                add_hyperlink(p_c1, href, lbl, font_name, date_pt)
            else:
                r = p_c1.add_run(lbl)
                set_run_font(r, font_name, date_pt, is_rtl=is_rtl)

    link_parts = []
    for item in contact.get("links", []) or []:
        if isinstance(item, dict):
            lbl = _s(item.get("label") or item.get("url"))
            if lbl:
                link_parts.append((lbl, _s(item.get("url"))))
    if link_parts:
        p_c2 = para(before=gap_pt(SPACING_TOKENS["contact"], date_pt, extra_em=HEAD_EXTRA_EM))
        for idx, (lbl, href) in enumerate(link_parts):
            if idx > 0:
                sep = p_c2.add_run(" | ")
                set_run_font(sep, font_name, date_pt, is_rtl=is_rtl)
            if href:
                add_hyperlink(p_c2, href, lbl, font_name, date_pt)
            else:
                r = p_c2.add_run(lbl)
                set_run_font(r, font_name, date_pt, is_rtl=False)

    # ================= DYNAMIC SECTIONS =================
    def render_summary() -> None:
        s = _s(data.get("summary"))
        if not s:
            return
        add_heading(sec_title("summary"))
        p = para()
        r = p.add_run(s)
        set_run_font(r, font_name, base_pt, is_rtl=is_rtl)

    def render_experience() -> None:
        items = data.get("experience", []) or []
        if not items:
            return
        add_heading(sec_title("experience"))
        for idx, role in enumerate(items):
            add_title_line(
                [(_s(role.get("title")), True, False)],
                date_range(role.get("start_date", ""), role.get("end_date", ""), present_word),
                before=entry_gap(idx),
            )
            comp = _s(role.get("company"))
            rloc = _s(role.get("location"))
            sub = f"{comp} – {rloc}" if (comp and rloc) else (comp or rloc)
            if sub:
                add_sub_line(sub, before=gap_pt(SPACING_TOKENS["title_sub"], sub_pt), italic=True)
            add_bullets(role.get("bullets", []) or [], first_before=body_gap(bool(sub), base_pt))

    def render_internships() -> None:
        items = data.get("internships", []) or []
        if not items:
            return
        add_heading(sec_title("internships"))
        for idx, item in enumerate(items):
            add_title_line(
                [(_s(item.get("title")), True, False)],
                ongoing_range(item.get("start_date", ""), item.get("end_date", ""), present_word, progress_word),
                before=entry_gap(idx),
            )
            parts = []
            if _s(item.get("organization")):
                parts.append(f"{_s(item.get('organization'))} ({_s(item.get('department'))})" if _s(item.get("department")) else _s(item.get("organization")))
            if _s(item.get("location")):
                parts.append(_s(item.get("location")))
            if _s(item.get("hours")):
                parts.append(_s(item.get("hours")))
            sub = " – ".join(parts)
            if sub:
                add_sub_line(sub, before=gap_pt(SPACING_TOKENS["title_sub"], sub_pt), italic=True)
            add_bullets(item.get("bullets", []) or [], first_before=body_gap(bool(sub), base_pt))

    def render_projects() -> None:
        items = data.get("projects", []) or []
        if not items:
            return
        add_heading(sec_title("projects"))
        for idx, proj in enumerate(items):
            runs = [(_s(proj.get("name")), True, False)]
            if _s(proj.get("role")):
                runs.append((" – ", False, False))
                runs.append((_s(proj.get("role")), False, True))
            add_title_line(
                runs,
                date_range(proj.get("start_date", ""), proj.get("end_date", ""), present_word),
                before=entry_gap(idx),
            )
            url = _s(proj.get("url"))
            ulbl = _s(proj.get("url_label") or url)
            if ulbl:
                add_sub_line(ulbl, before=gap_pt(SPACING_TOKENS["title_sub"], small_pt), size=small_pt, url=url)
            add_bullets(proj.get("bullets", []) or [], first_before=body_gap(bool(ulbl), base_pt))
            techs = [_s(t) for t in (proj.get("technologies", []) or []) if _s(t)]
            if techs:
                p_t = para(before=gap_pt(0.3, date_pt, floor=0.5, min_em=MIN_ROW_GAP_EM))
                r_tl = p_t.add_run(tech_label)
                set_run_font(r_tl, font_name, date_pt, bold=True, is_rtl=is_rtl)
                r_tv = p_t.add_run(list_sep.join(techs))
                set_run_font(r_tv, font_name, date_pt, is_rtl=is_rtl)

    def render_skills() -> None:
        groups = data.get("skills", []) or []
        if not groups:
            return
        add_heading(sec_title("skills"))
        shown = 0
        for g in groups:
            cat = _s(g.get("category"))
            items = [_s(x) for x in (g.get("items", []) or []) if _s(x)]
            if not items:
                continue
            before = gap_pt(0.45, base_pt, floor=0.5, min_em=MIN_ROW_GAP_EM) if shown > 0 else 0.0
            p = para(before=before)
            if cat:
                r_c = p.add_run(f"{cat}: ")
                set_run_font(r_c, font_name, base_pt, bold=True, is_rtl=is_rtl)
            r_v = p.add_run(list_sep.join(items))
            set_run_font(r_v, font_name, base_pt, is_rtl=is_rtl)
            shown += 1

    def render_education() -> None:
        items = data.get("education", []) or []
        if not items:
            return
        add_heading(sec_title("education"))
        for idx, edu in enumerate(items):
            add_title_line([(_s(edu.get("degree")), True, False)], _s(edu.get("graduation_date")), before=entry_gap(idx))
            inst = _s(edu.get("institution"))
            eloc = _s(edu.get("location"))
            line2 = f"{inst} – {eloc}" if (inst and eloc) else (inst or eloc)
            has_sub = bool(line2)
            if line2:
                add_sub_line(line2, before=gap_pt(SPACING_TOKENS["title_sub"], sub_pt))
            extras = []
            if _s(edu.get("gpa")):
                extras.append(f"GPA: {_s(edu.get('gpa'))}")
            if _s(edu.get("honors")):
                extras.append(_s(edu.get("honors")))
            if extras:
                add_sub_line(" | ".join(extras), before=body_gap(has_sub, date_pt), size=date_pt)
            courses = [_s(c) for c in (edu.get("coursework", []) or []) if _s(c)]
            if courses:
                courses_before = gap_pt(SPACING_TOKENS["sub_body"], date_pt) if extras else body_gap(has_sub, date_pt)
                p_c = para(before=courses_before)
                r_cl = p_c.add_run(course_label)
                set_run_font(r_cl, font_name, date_pt, bold=True, is_rtl=is_rtl)
                r_cv = p_c.add_run(list_sep.join(courses))
                set_run_font(r_cv, font_name, date_pt, is_rtl=is_rtl)

    def render_certifications() -> None:
        items = data.get("certifications", []) or []
        if not items:
            return
        add_heading(sec_title("certifications"))
        for idx, cert in enumerate(items):
            name = _s(cert.get("name"))
            issuer = _s(cert.get("issuer"))
            right = _s(cert.get("date"))
            expiry = _s(cert.get("expiry"))
            if expiry:
                right = f"{right} (Exp. {expiry})" if right else f"Exp. {expiry}"
            add_list_row(f"{name} – {issuer}" if issuer else name, right, before=item_gap(idx, base_pt))
            cred_id = _s(cert.get("credential_id"))
            url = _s(cert.get("url"))
            ulbl = _s(cert.get("url_label") or url)
            parts = []
            if cred_id:
                parts.append((f"{cred_label}{cred_id}", "", False))
            if ulbl:
                parts.append((ulbl, url, False))
            if parts:
                add_detail_line(parts, before=detail_before())

    def render_courses() -> None:
        items = data.get("courses", []) or []
        if not items:
            return
        add_heading(sec_title("courses"))
        for idx, c in enumerate(items):
            label = _s(c.get("name"))
            if _s(c.get("provider")):
                label += f" – {_s(c.get('provider'))}"
            if _s(c.get("duration")):
                label += f" ({_s(c.get('duration'))})"
            add_list_row(label, _s(c.get("date")), before=item_gap(idx, base_pt))
            url = _s(c.get("url"))
            ulbl = _s(c.get("url_label") or url)
            if ulbl:
                add_detail_line([(ulbl, url, False)], before=detail_before())

    def render_languages() -> None:
        items = data.get("languages", []) or []
        if not items:
            return
        add_heading(sec_title("languages"))
        p = para()
        for idx, item in enumerate(items):
            if idx > 0:
                sep = p.add_run("  |  ")
                set_run_font(sep, font_name, base_pt, is_rtl=is_rtl)
            r_l = p.add_run(_s(item.get("language")))
            set_run_font(r_l, font_name, base_pt, bold=True, is_rtl=is_rtl)
            suffix = f" – {_s(item.get('proficiency'))}"
            if _s(item.get("test_score")):
                suffix += f" ({_s(item.get('test_score'))})"
            r_p = p.add_run(suffix)
            set_run_font(r_p, font_name, base_pt, is_rtl=is_rtl)

    def render_volunteer() -> None:
        items = data.get("volunteer", []) or []
        if not items:
            return
        add_heading(sec_title("volunteer"))
        for idx, v in enumerate(items):
            runs = [(_s(v.get("role")), True, False)]
            if _s(v.get("organization")):
                runs.append((f" – {_s(v.get('organization'))}", False, False))
            add_title_line(runs, date_range(v.get("start_date", ""), v.get("end_date", ""), present_word), before=entry_gap(idx))
            add_bullets(v.get("bullets", []) or [], first_before=body_gap(False, base_pt))

    def render_awards() -> None:
        items = data.get("awards", []) or []
        if not items:
            return
        add_heading(sec_title("awards"))
        for idx, a in enumerate(items):
            title = _s(a.get("title"))
            if _s(a.get("issuer")):
                title += f" – {_s(a.get('issuer'))}"
            add_list_row(title, _s(a.get("date")), before=item_gap(idx, base_pt))
            if _s(a.get("description")):
                add_detail_line([(_s(a.get("description")), "", False)], before=detail_before())

    def render_publications() -> None:
        items = data.get("publications", []) or []
        if not items:
            return
        add_heading(sec_title("publications"))
        for idx, pub in enumerate(items):
            add_list_row(_s(pub.get("title")), _s(pub.get("date")), before=item_gap(idx, base_pt))
            url = _s(pub.get("url"))
            ulbl = _s(pub.get("url_label") or url)
            parts = []
            if _s(pub.get("authors")):
                parts.append((_s(pub.get("authors")), "", False))
            if _s(pub.get("venue")):
                parts.append((_s(pub.get("venue")), "", True))
            if ulbl:
                parts.append((ulbl, url, False))
            if parts:
                add_detail_line(parts, before=detail_before())

    def render_memberships() -> None:
        items = data.get("memberships", []) or []
        if not items:
            return
        add_heading(sec_title("memberships"))
        for idx, m_item in enumerate(items):
            left = _s(m_item.get("organization"))
            if _s(m_item.get("role")):
                left += f" – {_s(m_item.get('role'))}"
            add_list_row(left, date_range(m_item.get("start_date", ""), m_item.get("end_date", ""), present_word), before=item_gap(idx, base_pt))

    renderers = {
        "summary": render_summary,
        "experience": render_experience,
        "internships": render_internships,
        "projects": render_projects,
        "skills": render_skills,
        "education": render_education,
        "certifications": render_certifications,
        "courses": render_courses,
        "languages": render_languages,
        "volunteer": render_volunteer,
        "awards": render_awards,
        "publications": render_publications,
        "memberships": render_memberships,
    }

    order = meta.get("section_order", DEFAULT_ORDER) or DEFAULT_ORDER
    for sec in order:
        fn = renderers.get(sec)
        if fn:
            fn()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))


def main() -> int:
    parser = argparse.ArgumentParser(description="Build an ATS-pure, table-free DOCX CV from structured JSON.")
    parser.add_argument("input_json", type=Path, help="Path to CV JSON file")
    parser.add_argument("output_docx", type=Path, help="Output DOCX file path")
    args = parser.parse_args()

    if not args.input_json.is_file():
        print(f"ERROR: Input JSON not found: {args.input_json}", file=sys.stderr)
        return 2

    try:
        data = json.loads(args.input_json.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"ERROR: Failed to parse JSON: {exc}", file=sys.stderr)
        return 2
    if not isinstance(data, dict):
        print("ERROR: Root JSON value must be an object.", file=sys.stderr)
        return 1

    # Only malformed JSON stops a build; missing facts are reported and the build continues.
    errors = structural_errors(data)
    if errors:
        print("ERROR: Schema validation failed:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    for warn in collect_content_warnings(data):
        print(f"WARNING: {warn}", file=sys.stderr)

    build_docx(data, args.output_docx)
    size_kb = args.output_docx.stat().st_size / 1024.0
    print(f"OK: Built ATS DOCX -> {args.output_docx} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
