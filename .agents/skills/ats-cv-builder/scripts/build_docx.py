#!/usr/bin/env python3
"""Build an ATS-pure, table-free DOCX CV from structured JSON using python-docx.

Design guarantees:
- ZERO tables (right-aligned dates use single-paragraph tab stops)
- ZERO text boxes, drawings, or embedded images
- ZERO contact details in Word headers or footers (all content in w:body)
- Visible URL text paired with live clickable Word hyperlinks
- Supports A4 & US Letter, English LTR & Arabic RTL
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


def date_range(start_d: str, end_d: str) -> str:
    start_d = (start_d or "").strip()
    end_d = (end_d or "").strip()
    if start_d and end_d:
        return f"{start_d} – {end_d}"
    return start_d or end_d


def build_docx(data: dict, output_path: Path) -> None:
    meta = data.get("meta", {})
    contact = data.get("contact", {})

    lang = meta.get("language", "en")
    is_ar = lang == "ar"
    is_rtl = meta.get("direction", "rtl" if is_ar else "ltr") == "rtl"
    page_size = meta.get("page_size", "a4")
    font_name = meta.get("font_family", "Arial")
    base_pt = float(meta.get("font_size_pt", 10.2))
    margin_mm = float(meta.get("margin_mm", 15.0))
    line_spacing = float(meta.get("line_spacing", 1.12))

    default_titles = DEFAULT_TITLES_AR if is_ar else DEFAULT_TITLES_EN
    custom_titles = meta.get("section_titles", {})

    def sec_title(key: str) -> str:
        return str(custom_titles.get(key, default_titles.get(key, key.upper())))

    tech_label = "التقنيات: " if is_ar else "Technologies: "
    course_label = "المقررات ذات الصلة: " if is_ar else "Relevant Coursework: "
    cred_label = "رقم الشهادة: " if is_ar else "Credential ID: "
    list_sep = "، " if is_ar else ", "

    doc = Document()

    # Core document metadata
    full_name = str(contact.get("full_name", "")).strip()
    target_role = str(meta.get("target_role", "")).strip()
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

    def make_para(space_before: float = 0.0, space_after: float = 2.0, keep_with_next: bool = False):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = line_spacing
        p.paragraph_format.keep_with_next = keep_with_next
        set_paragraph_rtl(p, is_rtl)
        return p

    def add_heading(title: str) -> None:
        p = make_para(space_before=11.0, space_after=5.5, keep_with_next=True)
        run = p.add_run(title)
        set_run_font(run, font_name, base_pt + 1.0, bold=True, color=TEXT_DARK, is_rtl=is_rtl)
        add_bottom_border(p)

    def add_split_line(left_runs: list[tuple[str, bool, bool]], right_text: str, space_before: float = 0.0, space_after: float = 1.5, keep_with_next: bool = True):
        """Left-aligned title + right-aligned date via tab stop (ZERO tables)."""
        p = make_para(space_before=space_before, space_after=space_after, keep_with_next=keep_with_next)
        right_text = (right_text or "").strip()
        if right_text:
            tab_align = WD_TAB_ALIGNMENT.LEFT if is_rtl else WD_TAB_ALIGNMENT.RIGHT
            p.paragraph_format.tab_stops.add_tab_stop(content_width, tab_align)
        for text_val, is_bold, is_italic in left_runs:
            if not text_val:
                continue
            r = p.add_run(text_val)
            set_run_font(r, font_name, base_pt, bold=is_bold, italic=(is_italic and not is_ar), is_rtl=is_rtl)
        if right_text:
            p.add_run("\t")
            r_date = p.add_run(right_text)
            set_run_font(r_date, font_name, base_pt - 0.5, bold=False, italic=False, is_rtl=is_rtl)
        return p

    def add_bullet(text_val: str) -> None:
        p = make_para(space_before=0.0, space_after=1.8)
        p.paragraph_format.left_indent = Inches(0.18) if not is_rtl else Inches(0.0)
        p.paragraph_format.right_indent = Inches(0.18) if is_rtl else Inches(0.0)
        p.paragraph_format.first_line_indent = Inches(-0.14)
        r_bullet = p.add_run("• ")
        set_run_font(r_bullet, font_name, base_pt, bold=False, is_rtl=is_rtl)
        r_text = p.add_run(text_val)
        set_run_font(r_text, font_name, base_pt, bold=False, is_rtl=is_rtl)

    # ================= CONTACT BLOCK (BODY TOP) =================
    p_name = make_para(space_before=0.0, space_after=9.0, keep_with_next=True)
    r_name = p_name.add_run(full_name if is_ar else full_name.upper())
    set_run_font(r_name, font_name, 20.0, bold=True, color=TEXT_DARK, is_rtl=is_rtl)

    headline = str(contact.get("headline", "")).strip()
    if headline:
        p_hl = make_para(space_before=0.0, space_after=8.0, keep_with_next=True)
        r_hl = p_hl.add_run(headline)
        set_run_font(r_hl, font_name, base_pt + 1.0, bold=True, color=TEXT_SUB, is_rtl=is_rtl)

    # Contact line 1: location | work_auth | phone | email
    loc = str(contact.get("location", "")).strip()
    work_auth = str(contact.get("work_authorization", "")).strip()
    phone = str(contact.get("phone", "")).strip()
    email = str(contact.get("email", "")).strip()
    links = contact.get("links", [])

    p_c1 = make_para(space_before=0.0, space_after=2.5 if links else 6.0)
    c1_parts: list[tuple[str, str | None]] = []
    if loc:
        c1_parts.append((loc, None))
    if work_auth:
        c1_parts.append((work_auth, None))
    if phone:
        c1_parts.append((phone, None))
    if email:
        c1_parts.append((email, f"mailto:{email}"))

    for idx, (lbl, href) in enumerate(c1_parts):
        if idx > 0:
            sep = p_c1.add_run(" | ")
            set_run_font(sep, font_name, base_pt - 0.5, is_rtl=is_rtl)
        if href:
            add_hyperlink(p_c1, href, lbl, font_name, base_pt - 0.5)
        else:
            r = p_c1.add_run(lbl)
            set_run_font(r, font_name, base_pt - 0.5, is_rtl=is_rtl)

    # Contact line 2: links
    if links:
        p_c2 = make_para(space_before=0.0, space_after=6.0)
        for idx, item in enumerate(links):
            lbl = str(item.get("label") or item.get("url") or "").strip()
            href = str(item.get("url") or "").strip()
            if not lbl:
                continue
            if idx > 0:
                sep = p_c2.add_run(" | ")
                set_run_font(sep, font_name, base_pt - 0.5, is_rtl=is_rtl)
            if href:
                add_hyperlink(p_c2, href, lbl, font_name, base_pt - 0.5)
            else:
                r = p_c2.add_run(lbl)
                set_run_font(r, font_name, base_pt - 0.5, is_rtl=False)

    # ================= DYNAMIC SECTIONS =================
    def render_summary() -> None:
        s = str(data.get("summary", "")).strip()
        if not s:
            return
        add_heading(sec_title("summary"))
        p = make_para(space_before=0.0, space_after=2.5)
        r = p.add_run(s)
        set_run_font(r, font_name, base_pt, is_rtl=is_rtl)

    def render_experience() -> None:
        items = data.get("experience", [])
        if not items:
            return
        add_heading(sec_title("experience"))
        for idx, role in enumerate(items):
            d = date_range(role.get("start_date", ""), role.get("end_date", ""))
            add_split_line(
                [(str(role.get("title", "")).strip(), True, False)],
                d,
                space_before=6.0 if idx > 0 else 0.0,
                space_after=1.5,
                keep_with_next=True,
            )
            comp = str(role.get("company", "")).strip()
            rloc = str(role.get("location", "")).strip()
            sub = f"{comp} – {rloc}" if (comp and rloc) else (comp or rloc)
            if sub:
                p_sub = make_para(space_before=0.0, space_after=2.5, keep_with_next=True)
                r_sub = p_sub.add_run(sub)
                set_run_font(r_sub, font_name, base_pt - 0.3, italic=(not is_ar), is_rtl=is_rtl)
            for b in role.get("bullets", []):
                if str(b).strip():
                    add_bullet(str(b).strip())

    def render_internships() -> None:
        items = data.get("internships", [])
        if not items:
            return
        add_heading(sec_title("internships"))
        for idx, item in enumerate(items):
            d = date_range(item.get("start_date", ""), item.get("end_date", ""))
            add_split_line(
                [(str(item.get("title", "")).strip(), True, False)],
                d,
                space_before=6.0 if idx > 0 else 0.0,
                space_after=1.5,
                keep_with_next=True,
            )
            org = str(item.get("organization", "")).strip()
            dept = str(item.get("department", "")).strip()
            iloc = str(item.get("location", "")).strip()
            hrs = str(item.get("hours", "")).strip()
            parts = []
            if org:
                parts.append(f"{org} ({dept})" if dept else org)
            if iloc:
                parts.append(iloc)
            if hrs:
                parts.append(hrs)
            if parts:
                p_sub = make_para(space_before=0.0, space_after=2.5, keep_with_next=True)
                r_sub = p_sub.add_run(" – ".join(parts))
                set_run_font(r_sub, font_name, base_pt - 0.3, italic=(not is_ar), is_rtl=is_rtl)
            for b in item.get("bullets", []):
                if str(b).strip():
                    add_bullet(str(b).strip())

    def render_projects() -> None:
        items = data.get("projects", [])
        if not items:
            return
        add_heading(sec_title("projects"))
        for idx, proj in enumerate(items):
            d = date_range(proj.get("start_date", ""), proj.get("end_date", ""))
            runs = [(str(proj.get("name", "")).strip(), True, False)]
            role_txt = str(proj.get("role", "")).strip()
            if role_txt:
                runs.append((" – ", False, False))
                runs.append((role_txt, False, True))
            add_split_line(
                runs,
                d,
                space_before=4.0 if idx > 0 else 0.0,
                space_after=1.0,
                keep_with_next=True,
            )
            url = str(proj.get("url", "")).strip()
            ulbl = str(proj.get("url_label") or url).strip()
            if ulbl:
                p_u = make_para(space_before=0.0, space_after=1.5, keep_with_next=True)
                if url:
                    add_hyperlink(p_u, url, ulbl, font_name, base_pt - 0.6)
                else:
                    r_u = p_u.add_run(ulbl)
                    set_run_font(r_u, font_name, base_pt - 0.6, is_rtl=False)
            for b in proj.get("bullets", []):
                if str(b).strip():
                    add_bullet(str(b).strip())
            techs = [str(t).strip() for t in proj.get("technologies", []) if str(t).strip()]
            if techs:
                p_t = make_para(space_before=1.0, space_after=2.0)
                r_tl = p_t.add_run(tech_label)
                set_run_font(r_tl, font_name, base_pt - 0.4, bold=True, is_rtl=is_rtl)
                r_tv = p_t.add_run(list_sep.join(techs))
                set_run_font(r_tv, font_name, base_pt - 0.4, is_rtl=is_rtl)

    def render_skills() -> None:
        groups = data.get("skills", [])
        if not groups:
            return
        add_heading(sec_title("skills"))
        for g in groups:
            cat = str(g.get("category", "")).strip()
            items = [str(x).strip() for x in g.get("items", []) if str(x).strip()]
            if not items:
                continue
            p = make_para(space_before=0.0, space_after=2.0)
            if cat:
                r_c = p.add_run(f"{cat}: ")
                set_run_font(r_c, font_name, base_pt, bold=True, is_rtl=is_rtl)
            r_v = p.add_run(list_sep.join(items))
            set_run_font(r_v, font_name, base_pt, is_rtl=is_rtl)

    def render_education() -> None:
        items = data.get("education", [])
        if not items:
            return
        add_heading(sec_title("education"))
        for idx, edu in enumerate(items):
            add_split_line(
                [(str(edu.get("degree", "")).strip(), True, False)],
                str(edu.get("graduation_date", "")).strip(),
                space_before=8.0 if idx > 0 else 0.0,
                space_after=3.0,
                keep_with_next=True,
            )
            inst = str(edu.get("institution", "")).strip()
            eloc = str(edu.get("location", "")).strip()
            line2 = f"{inst} – {eloc}" if (inst and eloc) else (inst or eloc)
            if line2:
                p_i = make_para(space_before=0.0, space_after=3.0)
                r_i = p_i.add_run(line2)
                set_run_font(r_i, font_name, base_pt - 0.2, is_rtl=is_rtl)
            extras = []
            if str(edu.get("gpa", "")).strip():
                extras.append(f"GPA: {str(edu['gpa']).strip()}")
            if str(edu.get("honors", "")).strip():
                extras.append(str(edu["honors"]).strip())
            if extras:
                p_e = make_para(space_before=0.0, space_after=3.0)
                r_e = p_e.add_run(" | ".join(extras))
                set_run_font(r_e, font_name, base_pt - 0.4, is_rtl=is_rtl)
            courses = [str(c).strip() for c in edu.get("coursework", []) if str(c).strip()]
            if courses:
                p_c = make_para(space_before=0.0, space_after=1.5)
                r_cl = p_c.add_run(course_label)
                set_run_font(r_cl, font_name, base_pt - 0.4, bold=True, is_rtl=is_rtl)
                r_cv = p_c.add_run(list_sep.join(courses))
                set_run_font(r_cv, font_name, base_pt - 0.4, is_rtl=is_rtl)

    def render_certifications() -> None:
        items = data.get("certifications", [])
        if not items:
            return
        add_heading(sec_title("certifications"))
        for cert in items:
            runs = [(str(cert.get("name", "")).strip(), True, False)]
            issuer = str(cert.get("issuer", "")).strip()
            if issuer:
                runs.append((f" – {issuer}", False, False))
            right = str(cert.get("date", "")).strip()
            expiry = str(cert.get("expiry", "")).strip()
            if expiry:
                right = f"{right} (Exp. {expiry})" if right else f"Exp. {expiry}"
            add_split_line(runs, right, space_before=0.0, space_after=1.0, keep_with_next=False)
            cred_id = str(cert.get("credential_id", "")).strip()
            url = str(cert.get("url", "")).strip()
            ulbl = str(cert.get("url_label") or url).strip()
            if cred_id or ulbl:
                p_m = make_para(space_before=0.0, space_after=2.0)
                if cred_id:
                    r_id = p_m.add_run(f"{cred_label}{cred_id}")
                    set_run_font(r_id, font_name, base_pt - 0.6, is_rtl=is_rtl)
                if cred_id and ulbl:
                    r_sep = p_m.add_run(" | ")
                    set_run_font(r_sep, font_name, base_pt - 0.6, is_rtl=is_rtl)
                if ulbl:
                    if url:
                        add_hyperlink(p_m, url, ulbl, font_name, base_pt - 0.6)
                    else:
                        r_u = p_m.add_run(ulbl)
                        set_run_font(r_u, font_name, base_pt - 0.6, is_rtl=False)

    def render_courses() -> None:
        items = data.get("courses", [])
        if not items:
            return
        add_heading(sec_title("courses"))
        for c in items:
            name = str(c.get("name", "")).strip()
            provider = str(c.get("provider", "")).strip()
            duration = str(c.get("duration", "")).strip()
            date_txt = str(c.get("date", "")).strip()
            label = name
            if provider:
                label += f" – {provider}"
            if duration:
                label += f" ({duration})"
            # Regular-weight bullet with generous spacing; right-aligned date via tab stop only when present.
            p = make_para(space_before=0.0, space_after=6.0)
            p.paragraph_format.left_indent = Inches(0.18) if not is_rtl else Inches(0.0)
            p.paragraph_format.right_indent = Inches(0.18) if is_rtl else Inches(0.0)
            p.paragraph_format.first_line_indent = Inches(-0.14)
            if date_txt:
                p.paragraph_format.tab_stops.add_tab_stop(
                    content_width, WD_TAB_ALIGNMENT.LEFT if is_rtl else WD_TAB_ALIGNMENT.RIGHT
                )
            r_b = p.add_run("• ")
            set_run_font(r_b, font_name, base_pt, is_rtl=is_rtl)
            r_t = p.add_run(label)
            set_run_font(r_t, font_name, base_pt, is_rtl=is_rtl)
            if date_txt:
                p.add_run("\t")
                r_d = p.add_run(date_txt)
                set_run_font(r_d, font_name, base_pt - 0.5, is_rtl=is_rtl)
            url = str(c.get("url", "")).strip()
            ulbl = str(c.get("url_label") or url).strip()
            if ulbl:
                p_u = make_para(space_before=0.0, space_after=2.0)
                if url:
                    add_hyperlink(p_u, url, ulbl, font_name, base_pt - 0.6)
                else:
                    r_u = p_u.add_run(ulbl)
                    set_run_font(r_u, font_name, base_pt - 0.6, is_rtl=False)

    def render_languages() -> None:
        items = data.get("languages", [])
        if not items:
            return
        add_heading(sec_title("languages"))
        p = make_para(space_before=0.0, space_after=2.0)
        for idx, item in enumerate(items):
            if idx > 0:
                sep = p.add_run("  |  ")
                set_run_font(sep, font_name, base_pt, is_rtl=is_rtl)
            r_l = p.add_run(str(item.get("language", "")).strip())
            set_run_font(r_l, font_name, base_pt, bold=True, is_rtl=is_rtl)
            prof = str(item.get("proficiency", "")).strip()
            score = str(item.get("test_score", "")).strip()
            suffix = f" – {prof}" + (f" ({score})" if score else "")
            r_p = p.add_run(suffix)
            set_run_font(r_p, font_name, base_pt, is_rtl=is_rtl)

    def render_volunteer() -> None:
        items = data.get("volunteer", [])
        if not items:
            return
        add_heading(sec_title("volunteer"))
        for idx, v in enumerate(items):
            d = date_range(v.get("start_date", ""), v.get("end_date", ""))
            runs = [(str(v.get("role", "")).strip(), True, False)]
            org = str(v.get("organization", "")).strip()
            if org:
                runs.append((f" – {org}", False, False))
            add_split_line(runs, d, space_before=3.0 if idx > 0 else 0.0, space_after=1.5)
            for b in v.get("bullets", []):
                if str(b).strip():
                    add_bullet(str(b).strip())

    def render_awards() -> None:
        items = data.get("awards", [])
        if not items:
            return
        add_heading(sec_title("awards"))
        for a in items:
            runs = [(str(a.get("title", "")).strip(), True, False)]
            issuer = str(a.get("issuer", "")).strip()
            if issuer:
                runs.append((f" – {issuer}", False, False))
            add_split_line(runs, str(a.get("date", "")).strip(), space_after=1.0, keep_with_next=False)
            desc = str(a.get("description", "")).strip()
            if desc:
                p = make_para(space_before=0.0, space_after=2.0)
                r = p.add_run(desc)
                set_run_font(r, font_name, base_pt - 0.4, is_rtl=is_rtl)

    def render_publications() -> None:
        items = data.get("publications", [])
        if not items:
            return
        add_heading(sec_title("publications"))
        for pub in items:
            add_split_line(
                [(str(pub.get("title", "")).strip(), True, False)],
                str(pub.get("date", "")).strip(),
                space_after=1.0,
                keep_with_next=False,
            )
            authors = str(pub.get("authors", "")).strip()
            venue = str(pub.get("venue", "")).strip()
            url = str(pub.get("url", "")).strip()
            ulbl = str(pub.get("url_label") or url).strip()
            if authors or venue or ulbl:
                p = make_para(space_before=0.0, space_after=2.0)
                parts = []
                if authors:
                    parts.append((authors, False, None))
                if venue:
                    parts.append((venue, True, None))
                if ulbl:
                    parts.append((ulbl, False, url or None))
                for idx, (txt, ital, href) in enumerate(parts):
                    if idx > 0:
                        s = p.add_run(" | ")
                        set_run_font(s, font_name, base_pt - 0.5, is_rtl=is_rtl)
                    if href:
                        add_hyperlink(p, href, txt, font_name, base_pt - 0.5)
                    else:
                        r = p.add_run(txt)
                        set_run_font(r, font_name, base_pt - 0.5, italic=(ital and not is_ar), is_rtl=is_rtl)

    def render_memberships() -> None:
        items = data.get("memberships", [])
        if not items:
            return
        add_heading(sec_title("memberships"))
        for m_item in items:
            d = date_range(m_item.get("start_date", ""), m_item.get("end_date", ""))
            runs = [(str(m_item.get("organization", "")).strip(), True, False)]
            role_txt = str(m_item.get("role", "")).strip()
            if role_txt:
                runs.append((f" – {role_txt}", False, False))
            add_split_line(runs, d, space_after=1.5, keep_with_next=False)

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

    order = meta.get("section_order", DEFAULT_ORDER)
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

    headline = str(data.get("contact", {}).get("headline", "")).strip().lower()
    if headline and any(tok in headline for tok in ("candidate", "job seeker", "aspiring")):
        print(f"WARNING: Vague headline '{data['contact']['headline']}': use concrete role or student status.", file=sys.stderr)
    for idx, edu in enumerate(data.get("education", []), start=1):
        if not str(edu.get("graduation_date", "")).strip():
            print(f"WARNING: education[{idx}] is missing 'graduation_date' (e.g., 'Expected Jun 2027' or 'In Progress').", file=sys.stderr)
    for idx, course in enumerate(data.get("courses", []), start=1):
        if not str(course.get("provider", "")).strip() or not str(course.get("date", "")).strip():
            print(f"WARNING: courses[{idx}] ('{course.get('name', '')}') is missing provider or date.", file=sys.stderr)
    for idx, cert in enumerate(data.get("certifications", []), start=1):
        if not str(cert.get("issuer", "")).strip() or not str(cert.get("date", "")).strip():
            print(f"WARNING: certifications[{idx}] ('{cert.get('name', '')}') is missing issuer or date.", file=sys.stderr)

    build_docx(data, args.output_docx)
    size_kb = args.output_docx.stat().st_size / 1024.0
    print(f"OK: Built ATS DOCX -> {args.output_docx} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
