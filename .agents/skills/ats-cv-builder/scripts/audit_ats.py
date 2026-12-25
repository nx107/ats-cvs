#!/usr/bin/env python3
"""Comprehensive 15-Check Automated ATS Verification & JD Matching Engine.

Supports both .pdf (via PyMuPDF + pypdf) and .docx (via python-docx).
Checks:
  1. File size (< 1 MB; warn > 300 KB)
  2. Filename hygiene
  3. Text extractability (catches image-only / flattened PDFs)
  4. Page count & vertical fill / orphan-spill detection (PDF)
  5. Embedded images / photos / drawings check
  6. DOCX structural purity (tables, text boxes, header/footer contact traps, font warnings)
  7. Single-column reading-order heuristic (PDF layout analysis)
  8. Ligature, replacement-char, decorative icon & Arabic Unicode purity check
  9. Contact info extraction (email, international phone, visible URLs)
 10. Hyperlink annotation integrity
 11. Canonical section headings recognition
 12. Date format standardization
 13. Slash-glued token detection
 14. Weak bullet openers, fake skill percentages, AI-slop buzzwords, summary filler, repeated
     status labels, stale elapsed-time wording & summaries that restate course/certificate names
 15. Optional Job Description (--jd) keyword coverage & stuffing density analysis

Also measures what Gate 3 (visual inspection) checks by eye, so a failure can be caught before delivery:
page-fill balance (empty band above the bottom margin), the line-spacing rule (every consecutive line
pair keeps at least the wrapped-paragraph leading, plus a small gap between separate items — FAIL on
any violation), regular-weight bulleted course lists, and a summary that restates those lists.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cv_spacing  # noqa: E402
from cv_checks import (  # noqa: E402
    FILLER_PATTERNS,
    STALE_PATTERNS,
    find_filler,
    find_stale_wording,
    is_safe_url,
    status_label_repeats,
    summary_restatements,
)


# Share of the text area (between the margins) a single-page CV should use. Below FILL_WARN the
# page shows a large empty band; the builder aims for FILL_TARGET_LOW..FILL_TARGET_HIGH. The top of
# the band leaves room for the DOCX, which renders a little looser than Typst.
FILL_WARN = 0.85
FILL_TARGET_LOW = 0.87
FILL_TARGET_HIGH = 0.95
# Smallest acceptable clear gaps (points) between a title and its sub-line, and a sub-line and bullets.
MIN_TITLE_SUB_GAP = 3.0
MIN_SUB_BULLET_GAP = 3.0
# Smallest clear gap (points) before a new entry in an entry section (Experience, Internships,
# Projects, Education, Volunteer): a title glued to the previous entry's last line is caught here.
MIN_ENTRY_GAP = 6.0
# Headings whose entries are simple lists that must be regular-weight bulleted lines (EN + AR).
LIST_HEADINGS = {
    "courses", "courses & workshops", "training", "workshops", "certifications",
    "الدورات التدريبية", "الدورات وورش العمل", "الشهادات", "الشهادات المهنية",
}
# Word's line box is ~1.15em tall for Arial-like fonts and the extra leading of multiple line
# spacing sits above the line. Shared with build_docx.py (through cv_spacing) so a DOCX gap is
# measured the same way it is built.
WORD_LINE_FACTOR = cv_spacing.WORD_LINE_FACTOR
GLYPH_BOX_FACTOR = cv_spacing.GLYPH_BOX_FACTOR
# A wrapped source line fills at least this share of the text width.
WRAP_FILL_MIN = 0.75


@dataclass
class CheckResult:
    status: str  # PASS | WARN | FAIL | INFO
    name: str
    detail: str


CANONICAL_HEADINGS_EN = {
    "summary",
    "professional summary",
    "executive summary",
    "profile",
    "experience",
    "professional experience",
    "work experience",
    "employment history",
    "internship",
    "internships",
    "internships & practical experience",
    "practical experience",
    "clinical experience",
    "clinical rotations",
    "projects",
    "key projects",
    "selected projects",
    "skills",
    "technical skills",
    "core competencies",
    "education",
    "certifications",
    "licenses & certifications",
    "courses",
    "courses & workshops",
    "training",
    "languages",
    "volunteer experience",
    "awards",
    "awards & achievements",
    "publications",
    "professional memberships",
}

CANONICAL_HEADINGS_AR = {
    "الملخص المهني",
    "نبذة مهنية",
    "الخبرات العملية",
    "الخبرة العملية",
    "التدريب العملي",
    "التدريب العملي والسريري",
    "التدريب السريري",
    "سنة الامتياز",
    "المشاريع",
    "المهارات",
    "المهارات التقنية",
    "التعليم",
    "المؤهلات العلمية",
    "الشهادات",
    "الشهادات المهنية",
    "الدورات التدريبية",
    "الدورات وورش العمل",
    "اللغات",
    "العمل التطوعي",
    "الجوائز والإنجازات",
    "الأبحاث والمنشورات",
    "العضويات المهنية",
}

# Sections whose entries are title/sub-line/bullet blocks. A new entry title in one of these must
# sit at least MIN_ENTRY_GAP points below whatever ended the previous entry.
ENTRY_SECTIONS = {
    "experience", "professional experience", "work experience", "employment history",
    "internship", "internships", "internships & practical experience", "practical experience",
    "clinical experience", "clinical rotations",
    "projects", "key projects", "selected projects",
    "education",
    "volunteer experience",
    "الخبرات العملية", "الخبرة العملية", "التدريب العملي", "التدريب العملي والسريري",
    "التدريب السريري", "سنة الامتياز", "المشاريع", "التعليم", "المؤهلات العلمية",
    "العمل التطوعي",
}
# Bold inline labels inside an entry that are not a new entry title (checked in EN and AR text,
# including RTL visual extraction where the colon sits to the left of the Arabic label).
INLINE_LABELS = (
    "technologies:",
    "relevant coursework:",
    "التقنيات:",
    ":التقنيات",
    "المقررات ذات الصلة:",
    ":المقررات ذات الصلة",
)

WEAK_OPENERS = [
    r"\bresponsible for\b",
    r"\bduties included\b",
    r"\bmy duties\b",
    r"\bhelped with\b",
    r"\bhelped to\b",
    r"\bworked on\b",
    r"\bworked with\b",
    r"\btasked with\b",
    r"\bin charge of\b",
    r"\blearned about\b",
]

AI_SLOP_PATTERNS = [
    r"\bspearheaded\b",
    r"\bsynergiz(?:ed|ing|e)\b",
    r"\bleverag(?:ed|ing|e)\b",
    r"\bcutting[- ]edge\b",
    r"\bresults[- ]driven\b",
    r"\bhardworking individual\b",
    r"\bhighly motivated\b",
    r"\bpassionate about\b",
    r"\bself[- ]starter\b",
    r"\bgo[- ]getter\b",
    r"\bproven track record\b",
    r"\bdelved into\b",
    r"\btransformative\b",
    r"\bgame[- ]changing\b",
    r"\bmeticulously\b",
    r"\bseamlessly\b",
    r"\bnext[- ]gen\b",
    r"\bholistic\b",
    r"\bparadigm\b",
]

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE_INTL_RE = re.compile(r"\+\d{1,3}[\s.\-]?(?:\(?\d{1,4}\)?[\s.\-]?){2,4}\d{2,5}")
PHONE_ANY_RE = re.compile(r"(?<!\d)(?:\+?\d[\d\s.\-()]{8,18}\d)(?!\d)")
YEAR_PAIR_RE = re.compile(r"^\s*(?:19|20)\d{2}\s*[–\-—]\s*(?:19|20)\d{2}\s*$")


def find_valid_phones(text: str) -> list[str]:
    matches = []
    for m in PHONE_ANY_RE.findall(text):
        if YEAR_PAIR_RE.match(m):
            continue
        digits = re.sub(r"\D", "", m)
        if 9 <= len(digits) <= 15:
            matches.append(m.strip())
    return matches
VISIBLE_URL_RE = re.compile(
    r"(?:https?://)?(?:www\.)?(?:linkedin\.com/in/|github\.com/|gitlab\.com/|kaggle\.com/|huggingface\.co/|[a-zA-Z0-9\-]+\.(?:dev|io|me|org|net|com|ai|sa)/)[^\s|,]*"
)
SKILL_PERCENT_RE = re.compile(r"\b(?:python|java|javascript|typescript|sql|linux|excel|english|arabic|c\+\+|react|aws|docker|git|sales|ai|ml|nlp)\s*[:\-–]?\s*\d{2,3}\s*%", re.IGNORECASE)
SLASH_GLUE_RE = re.compile(r"\b[A-Za-z0-9.+#]+/[A-Za-z0-9.+#]+/[A-Za-z0-9.+#]+\b")
AMBIGUOUS_DATE_RE = re.compile(r"(?<!\d)(?:0?[1-9]|1[0-2])/\d{2}(?!\d)")
YEAR_ONLY_RANGE_RE = re.compile(r"(?<!(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s)\b(?:19|20)\d{2}\s*[–\-—]\s*(?:(?:19|20)\d{2}|Present)\b")
LIGATURE_RE = re.compile(r"[\ufb00-\ufb06]")
EMOJI_ICON_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u26FF\u2700-\u27BF]")

STOPWORDS = {
    "a", "an", "the", "and", "or", "for", "with", "to", "in", "of", "on", "at", "by", "as",
    "is", "are", "was", "were", "be", "been", "being", "have", "has", "had", "do", "does",
    "did", "will", "would", "should", "could", "can", "may", "might", "must", "this", "that",
    "these", "those", "we", "you", "your", "our", "their", "they", "from", "into", "across",
    "about", "role", "looking", "strong", "experience", "required", "preferred", "qualifications",
    "responsibilities", "skills", "ability", "working", "hands", "using", "such", "including",
    "familiarity", "proficiency", "knowledge", "years", "year", "work", "team", "company",
    "position", "candidate", "ideal", "location", "plus", "bonus", "minimum", "etc",
}


def heading_key(text: str) -> str:
    return re.sub(r"[:\-–—_]+$", "", text.strip()).strip().lower()


def is_heading(text: str) -> bool:
    return heading_key(text) in CANONICAL_HEADINGS_EN or text.strip() in CANONICAL_HEADINGS_AR


SUMMARY_HEADINGS = {"summary", "professional summary", "executive summary", "profile", "الملخص المهني", "نبذة مهنية"}


def summary_text(full_text: str) -> str:
    """The summary section: text between a summary heading and the next canonical heading."""
    out: list[str] = []
    inside = False
    for raw in full_text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if heading_key(line) in SUMMARY_HEADINGS:
            inside = True
            continue
        if inside:
            if is_heading(line):
                break
            out.append(line)
    return " ".join(out)


def document_headline(full_text: str) -> str:
    """The headline line under the name (line 2 of the document), or '' when it cannot be told apart."""
    lines = [ln.strip() for ln in full_text.splitlines() if ln.strip()]
    if len(lines) < 3:
        return ""
    candidate = lines[1]
    if is_heading(candidate) or len(candidate) > 80 or "@" in candidate or not 2 <= len(candidate.split()) <= 10:
        return ""
    return candidate


def text_area_fill(page) -> tuple[float, float]:
    """Return (fill, free_mm) for `page`.

    fill    = how far down the text area (the box between the margins) the content reaches; 1.0 means
              it touches the bottom margin.
    free_mm = empty height left above the bottom margin, in millimetres.
    Margins are estimated from the text itself: the smaller of the left and right text insets is
    taken as a uniform margin, which is how this skill's templates lay out a page.
    """
    blocks = [b for b in page.get_text("blocks") if b[6] == 0 and str(b[4]).strip()]
    if not blocks:
        return 0.0, 0.0
    page_w, page_h = page.rect.width, page.rect.height
    left = min(b[0] for b in blocks)
    right = page_w - max(b[2] for b in blocks)
    margin = max(0.0, min(left, right, page_w * 0.15))
    bottom = max(b[3] for b in blocks)
    text_h = max(1.0, page_h - 2 * margin)
    free = max(0.0, page_h - margin - bottom)
    return max(0.0, min(1.2, (bottom - margin) / text_h)), free * 25.4 / 72.0


def page_rows(page) -> list[dict]:
    """Text lines merged into visual rows (a title and its right-aligned date become one row).

    Each row also carries what the line-spacing check needs: the baseline y (origin of the main
    span), the right edge and the largest horizontal gap inside the row (a right-aligned date
    leaves a wide gap).
    """
    lines: list[dict] = []
    for blk in page.get_text("dict")["blocks"]:
        if blk.get("type") != 0:
            continue
        for ln in blk["lines"]:
            spans = [s for s in ln["spans"] if s["text"].strip()]
            if not spans:
                continue
            span_bold = [("bold" in s["font"].lower()) or bool(s["flags"] & 16) for s in spans]
            bold = all(span_bold)
            by_x = sorted(spans, key=lambda s: s["bbox"][0])
            gaps = [by_x[i + 1]["bbox"][0] - by_x[i]["bbox"][2] for i in range(len(by_x) - 1)]
            main = max(spans, key=lambda s: len(s["text"].strip()))
            lines.append({
                "text": "".join(s["text"] for s in ln["spans"]).strip(),
                "top": ln["bbox"][1], "bottom": ln["bbox"][3], "left": ln["bbox"][0], "right": ln["bbox"][2],
                "baseline": float(main["origin"][1]),
                "size": max(s["size"] for s in spans),
                "bold": bold,
                "has_bold": any(span_bold),
                "max_gap": max(gaps + [0.0]),
            })
    lines.sort(key=lambda ln: (ln["top"], ln["left"]))
    rows: list[dict] = []
    for ln in lines:
        if rows:
            prev = rows[-1]
            overlap = min(prev["bottom"], ln["bottom"]) - max(prev["top"], ln["top"])
            if overlap > 0.5 * min(prev["bottom"] - prev["top"], ln["bottom"] - ln["top"]):
                gap = ln["left"] - prev["right"] if ln["left"] >= prev["left"] else prev["left"] - ln["right"]
                prev["max_gap"] = max(prev["max_gap"], ln["max_gap"], gap)
                prev["top"], prev["bottom"] = min(prev["top"], ln["top"]), max(prev["bottom"], ln["bottom"])
                if ln["left"] >= prev["left"]:
                    prev["text"] = f"{prev['text']}   {ln['text']}"
                    prev["right"] = max(prev["right"], ln["right"])
                else:
                    prev["text"] = f"{ln['text']}   {prev['text']}"
                    prev["left"] = ln["left"]
                if ln["size"] > prev["size"]:
                    prev["baseline"] = ln["baseline"]
                prev["bold"] = prev["bold"] and ln["bold"]
                prev["has_bold"] = prev["has_bold"] or ln["has_bold"]
                prev["size"] = max(prev["size"], ln["size"])
                continue
        rows.append(dict(ln))
    return rows


def is_bullet_row(text: str) -> bool:
    """A bulleted line. The marker is first in LTR text and last in extracted RTL text."""
    stripped = text.strip()
    return stripped.startswith("•") or stripped.endswith("•")


def classify_rows(rows: list[dict]) -> list[str]:
    """Label each row: heading, title, subline, bullet or text (read in document order)."""
    kinds: list[str] = []
    for idx, row in enumerate(rows):
        if is_bullet_row(row["text"]):
            kind = "bullet"
        elif row["bold"]:
            kind = "heading" if is_heading(row["text"]) else "title"
        elif idx > 0 and kinds[idx - 1] in ("heading", "title", "subline"):
            kind = "subline"
        else:
            kind = "text"
        kinds.append(kind)
    return kinds


RHYTHM_LIMITS = (
    ("title", "subline", MIN_TITLE_SUB_GAP),      # employer/institution line under its title
    ("subline", "bullet", MIN_SUB_BULLET_GAP),    # first bullet under a sub-line
    ("heading", None, MIN_TITLE_SUB_GAP),         # first row under a section heading
)


def _entry_start_flags(rows: list[dict], kinds: list[str]) -> list[bool]:
    """Rows that start a new entry in an entry section (an entry title, not an inline label)."""
    flags: list[bool] = []
    section = ""
    for row, kind in zip(rows, kinds):
        if kind == "heading":
            section = heading_key(row["text"])
            flags.append(False)
            continue
        text = row["text"].strip().lower()
        is_entry = (
            section in ENTRY_SECTIONS
            and bool(row.get("has_bold", row.get("bold")))
            and not any(label in text for label in INLINE_LABELS)
        )
        flags.append(is_entry)
    return flags


def rhythm_issues(rows: list[dict], where: str = "") -> list[str]:
    """Flag cramped gaps. Each row needs text, bold and `gap` (clear points to the next row)."""
    issues: list[str] = []
    kinds = classify_rows(rows)
    entry_starts = _entry_start_flags(rows, kinds)
    for idx, (cur, nxt) in enumerate(zip(rows, rows[1:])):
        gap = cur.get("gap")
        if gap is None:
            continue
        for want_cur, want_next, minimum in RHYTHM_LIMITS:
            if kinds[idx] != want_cur or (want_next and kinds[idx + 1] != want_next):
                continue
            if gap < minimum:
                above = "heading" if want_cur == "heading" else want_cur
                issues.append(f"{where}'{nxt['text'][:32]}…' sits only {gap:.1f}pt below its {above}")
            break
        if entry_starts[idx + 1] and kinds[idx] != "heading" and gap < MIN_ENTRY_GAP:
            issues.append(f"{where}'{nxt['text'][:32]}…' sits only {gap:.1f}pt below the previous entry")
    return issues


def pdf_spacing_rhythm_issues(doc) -> list[str]:
    """Cramped gaps in a PDF, measured between rendered text rows."""
    issues: list[str] = []
    for pno, page in enumerate(doc, start=1):
        rows = page_rows(page)
        for cur, nxt in zip(rows, rows[1:]):
            cur["gap"] = nxt["top"] - cur["bottom"]
        if len(rows) > 1 and rows[0]["size"] >= rows[1]["size"] + 4 and rows[0]["gap"] < MIN_TITLE_SUB_GAP:
            issues.append(f"p{pno}: the headline sits only {rows[0]['gap']:.1f}pt under the name")
        issues.extend(rhythm_issues(rows, where=f"p{pno}: "))
    return issues


def _row_is_wrapped_pair(cur: dict, nxt: dict, content_width: float) -> bool:
    """True when `nxt` is the continuation of a wrapped paragraph/bullet that `cur` started.

    A wrapped source line is regular text that fills the line (no wide column gap, wide enough to
    have wrapped); the next line is the same size, regular, not a bullet, and starts at or right
    of the source line's left edge (bullet continuations are indented).
    """
    if abs(cur["size"] - nxt["size"]) > 0.3:
        return False
    if cur["bold"] and is_heading(cur["text"]):
        return False
    if nxt["bold"] or nxt["has_bold"] or is_bullet_row(nxt["text"]) or is_heading(nxt["text"]):
        return False
    if cur["max_gap"] > 4.0 * cur["size"] or nxt["max_gap"] > 4.0 * nxt["size"]:
        return False
    if (cur["right"] - cur["left"]) < WRAP_FILL_MIN * content_width:
        return False
    return nxt["left"] >= cur["left"] - 0.03 * content_width


def pdf_line_spacing_violations(doc) -> list[str]:
    """Crowded line pairs on every page: baseline-to-baseline pitch below the wrapped leading.

    Rule: every pair of consecutive lines (header, bullets, detail lines, skills, lists, ...) must
    keep at least the wrapped-paragraph leading at the following line's font size; separate items
    must add cv_spacing.ITEM_GAP_EM. The wrapped leading ratio is measured from the document's
    own wrapped lines (fallback: cv_spacing.FALLBACK_LEADING_RATIO).
    """
    pages = []
    ratios: list[float] = []
    for pno, page in enumerate(doc, start=1):
        rows = page_rows(page)
        if not rows:
            continue
        content_width = max(1.0, max(r["right"] for r in rows) - min(r["left"] for r in rows))
        pages.append((pno, rows, content_width))
        for cur, nxt in zip(rows, rows[1:]):
            if nxt["size"] > 0 and _row_is_wrapped_pair(cur, nxt, content_width):
                pitch = nxt["baseline"] - cur["baseline"]
                if pitch > 0:
                    ratios.append(pitch / nxt["size"])
    ratios.sort()
    ratio = ratios[len(ratios) // 2] if ratios else cv_spacing.FALLBACK_LEADING_RATIO
    issues: list[str] = []
    for pno, rows, content_width in pages:
        for cur, nxt in zip(rows, rows[1:]):
            size = nxt["size"]
            if size <= 0:
                continue
            pitch = nxt["baseline"] - cur["baseline"]
            wrapped = _row_is_wrapped_pair(cur, nxt, content_width)
            required = ratio * size + (0.0 if wrapped else cv_spacing.ITEM_GAP_EM * size)
            if pitch < required - cv_spacing.PITCH_EPS:
                what = "wrapped leading" if wrapped else f"wrapped leading + {cv_spacing.ITEM_GAP_EM:g}em item gap"
                issues.append(
                    f"p{pno}: '{nxt['text'][:32]}…' sits {pitch:.1f}pt below '{cur['text'][:28]}…' "
                    f"(needs ≥{required:.1f}pt = {what} at {size:.1f}pt)"
                )
    return issues


def _para_is_bold(paragraph) -> bool:
    """True when the leading runs are bold (a right-aligned date after a tab does not count)."""
    lead = []
    for run in paragraph.runs:
        if "\t" in run.text:
            break
        if run.text.strip():
            lead.append(run)
    return bool(lead) and all(bool(r.bold) for r in lead)


def _para_has_bold(paragraph) -> bool:
    """True when any run before a tab (the left-hand text, not a right-aligned date) is bold."""
    for run in paragraph.runs:
        if "\t" in run.text:
            break
        if run.text.strip() and run.bold:
            return True
    return False


def _para_first_size(paragraph) -> float | None:
    """Font size (pt) of the paragraph's first run with text. Hyperlink runs count: python-docx
    lists only direct child runs, so a contact line made of a link would otherwise read as 0pt."""
    from docx.oxml.ns import qn

    for run in paragraph._p.iter(qn("w:r")):
        text = "".join(t.text or "" for t in run.iter(qn("w:t")))
        sizes = run.xpath("./w:rPr/w:sz/@w:val")
        if text.strip() and sizes:
            return int(sizes[0]) / 2.0
    return None


def _para_top_leading(paragraph) -> float:
    """Half the leading a renderer adds above a multiple-spaced line (Word puts it on top; the
    audit credits half, so the check holds for renderers that split it above and below)."""
    multiple = paragraph.paragraph_format.line_spacing
    if not isinstance(multiple, float) or multiple <= 1.0:
        return 0.0
    size = _para_first_size(paragraph)
    if size is None:
        return 0.0
    return 0.5 * max(0.0, WORD_LINE_FACTOR * multiple - GLYPH_BOX_FACTOR) * size


def _para_border_room(paragraph) -> float:
    """Vertical room a paragraph's bottom border takes below its text (space in pt + width)."""
    from docx.oxml.ns import qn

    p_pr = paragraph._p.pPr
    if p_pr is None:
        return 0.0
    bottom = p_pr.find(qn("w:pBdr") + "/" + qn("w:bottom"))
    if bottom is None:
        return 0.0
    space = float(bottom.get(qn("w:space"), 0))
    width = float(bottom.get(qn("w:sz"), 0)) / 8.0
    return space + width


def _para_gap_pt(cur, nxt) -> float:
    """Clear gap between two paragraphs as a reader sees it, in points.

    Word collapses adjacent space_after and space_before to max(after, before) per OOXML.
    """
    after = cur.paragraph_format.space_after
    before = nxt.paragraph_format.space_before
    after_pt = after.pt if after is not None else 0.0
    before_pt = before.pt if before is not None else 0.0
    return (
        max(after_pt, before_pt)
        + _para_border_room(cur)
        + _para_top_leading(nxt)
    )


def docx_spacing_rhythm_issues(paragraphs) -> list[str]:
    """Cramped gaps in a DOCX, measured from paragraph spacing (before/after) in points."""
    if not paragraphs:
        return []
    rows = []
    for idx, cur in enumerate(paragraphs):
        gap = _para_gap_pt(cur, paragraphs[idx + 1]) if idx + 1 < len(paragraphs) else None
        rows.append({
            "text": cur.text.strip(),
            "bold": _para_is_bold(cur),
            "has_bold": _para_has_bold(cur),
            "gap": gap,
        })
    return rhythm_issues(rows)


def list_entry_name(row_text: str) -> str:
    """The entry name on a bulleted list row: before ' – provider' (after it in extracted RTL text)."""
    rtl = row_text.strip().endswith("•")
    text = row_text.strip().strip("•").strip()
    parts = [p.strip() for p in re.split(r"\s{2,}|\t", text) if p.strip()]  # drop the right-aligned date
    if parts:
        text = parts[-1] if rtl else parts[0]
    segments = text.split(" – ")
    name = (segments[-1] if rtl else segments[0]).strip()
    return re.sub(r"\s*\([^)]*$", "", name).strip()  # a name cut inside "(BLS – CPR)" keeps its clean start


def list_style_issues(texts: list[str], bold_flags: list[bool]) -> tuple[list[str], bool, list[str]]:
    """Entries inside course/training lists must be regular-weight bulleted lines.

    `texts` are rows or paragraphs in reading order. A continuation line (one that follows a
    bulleted entry, such as a URL) is not an entry and is skipped. Returns (issues, list_found,
    entry names).
    """
    issues: list[str] = []
    names: list[str] = []
    in_list = False
    has_list = False
    for idx, (text, bold) in enumerate(zip(texts, bold_flags)):
        if is_heading(text):
            in_list = heading_key(text) in LIST_HEADINGS
            continue
        if not in_list or not text:
            continue
        has_list = True
        previous_is_bullet = idx > 0 and is_bullet_row(texts[idx - 1])
        if is_bullet_row(text):
            if bold:
                issues.append(f"'{text.strip('• ')[:40]}' is bold; list entries must be regular weight")
            names.append(list_entry_name(text))
        elif not previous_is_bullet:
            issues.append(f"'{text[:40]}' is not bulleted; list entries must use bullets")
    return issues, has_list, names


def list_section_results(full_text: str, issues: list[str], has_list: bool, names: list[str]) -> list[CheckResult]:
    """Gate 1 results for simple lists: regular-weight bullets, and a summary that does not
    restate the entries (courses and certifications already have their own section)."""
    results: list[CheckResult] = []
    if issues:
        results.append(CheckResult("WARN", "List Style (Regular Weight + Bullets)", "; ".join(issues[:4]) + "."))
    elif has_list:
        results.append(CheckResult("PASS", "List Style (Regular Weight + Bullets)", "Course/training entries are regular-weight bulleted lines."))
    if has_list and not issues:
        restated = summary_restatements(summary_text(full_text), names)
        if len(restated) >= 2:
            shown = ", ".join(f"'{n}'" for n in restated[:4])
            results.append(
                CheckResult(
                    "WARN",
                    "Summary Restates List Sections",
                    f"The summary repeats {len(restated)} course/certification names ({shown}) that already have their own section. "
                    "Keep the summary to identity, scope and target.",
                )
            )
        else:
            results.append(CheckResult("PASS", "Summary Restates List Sections", "The summary does not restate course or certification names."))
    return results


def inspect_pdf(path: Path, target_pages: int | None, render_dir: Path | None) -> tuple[str, list[str], list[CheckResult]]:
    import fitz  # PyMuPDF
    from pypdf import PdfReader

    results: list[CheckResult] = []
    doc = fitz.open(str(path))
    try:
        page_count = len(doc)

        # Extract text with both PyMuPDF and pypdf to ensure universal parseability
        fitz_pages_text = [page.get_text("text") for page in doc]
        full_text = "\n".join(fitz_pages_text)

        pypdf_reader = PdfReader(str(path))
        pypdf_text = "\n".join((p.extract_text() or "") for p in pypdf_reader.pages)

        if len(full_text.strip()) < 150 or len(pypdf_text.strip()) < 150:
            results.append(CheckResult("FAIL", "Text Extractability", f"Extracted text too short (PyMuPDF={len(full_text.strip())} chars, pypdf={len(pypdf_text.strip())} chars). Possible scanned/image PDF."))
        else:
            word_count = len(full_text.split())
            results.append(CheckResult("PASS", "Text Extractability", f"Clean text stream verified (PyMuPDF={len(full_text.strip())} chars, pypdf={len(pypdf_text.strip())} chars, ~{word_count} words)."))

        # Page count & page-fill balance (measured inside the text area, between the margins)
        fill_ratio, free_mm = text_area_fill(doc[-1])

        if target_pages is not None and page_count != target_pages:
            results.append(CheckResult("FAIL", "Page Count", f"PDF has {page_count} page(s), expected {target_pages}. Last page uses ~{fill_ratio * 100:.0f}% of its text area."))
        elif page_count > 1 and fill_ratio < 0.45:
            results.append(CheckResult("WARN", "Page Count & Overflow", f"PDF spans {page_count} pages, but page {page_count} uses only {fill_ratio * 100:.0f}% of its text area (orphan spill). Adjust spacing, margins, or font size to fit {page_count - 1} page(s)—never add or inflate content."))
        elif page_count > 2:
            results.append(CheckResult("WARN", "Page Count", f"PDF is {page_count} pages. Ensure this is an executive/academic CV; most ATS CVs should be 1–2 pages."))
        elif fill_ratio > 0.99:
            results.append(CheckResult("WARN", "Page Margins / Fill", f"Content on page {page_count} touches the bottom margin. Leave a little clearance with spacing or margins."))
        elif page_count == 1 and fill_ratio < FILL_WARN:
            results.append(CheckResult("WARN", "Page Fill Balance", f"Unbalanced empty space: content stops {free_mm:.0f} mm above the bottom margin (text area only {fill_ratio * 100:.0f}% used). Fix with layout only—spacing, margins or font size (build_pdf.py balances this automatically). Never add, repeat or inflate content."))
        else:
            results.append(CheckResult("PASS", "Page Count & Fill", f"{page_count} page(s); text area ~{fill_ratio * 100:.0f}% full ({free_mm:.0f} mm free above the bottom margin)."))

        # Embedded images check
        total_images = sum(len(page.get_images(full=True)) for page in doc)
        if total_images > 0:
            results.append(CheckResult("FAIL", "Embedded Images", f"Detected {total_images} embedded image(s). Remove photos, logos, icons, and charts for ATS safety."))
        else:
            results.append(CheckResult("PASS", "Embedded Images", "0 embedded raster images detected."))

        # Single-column layout heuristic across all pages
        multi_col_hits = 0
        for page in doc:
            pw = page.rect.width
            mid = pw * 0.5
            p_blocks = [b for b in page.get_text("blocks") if b[6] == 0 and str(b[4]).strip()]
            # Multi-line narrow blocks purely on left half vs purely on right half overlapping vertically
            left_narrow = [b for b in p_blocks if b[2] < pw * 0.52 and (b[3] - b[1]) > 24 and len(str(b[4]).splitlines()) >= 2]
            right_narrow = [b for b in p_blocks if b[0] > pw * 0.48 and (b[3] - b[1]) > 24 and len(str(b[4]).splitlines()) >= 2]
            for lb in left_narrow:
                for rb in right_narrow:
                    overlap = min(lb[3], rb[3]) - max(lb[1], rb[1])
                    if overlap > 18:
                        multi_col_hits += 1
                        break

        if multi_col_hits > 0:
            results.append(CheckResult("FAIL", "Single-Column Layout", f"Detected {multi_col_hits} side-by-side multi-line block pair(s) indicative of a two-column layout."))
        else:
            results.append(CheckResult("PASS", "Single-Column Layout", "Linear single-column block geometry confirmed."))

        # Spacing rhythm: the numbers behind the Gate 3 visual inspection
        rhythm = pdf_spacing_rhythm_issues(doc)
        if rhythm:
            results.append(CheckResult("WARN", "Spacing Rhythm", f"{len(rhythm)} cramped gap(s): " + "; ".join(rhythm[:4]) + ". Open up the gap under titles and headings, or loosen meta.spacing_scale."))
        else:
            results.append(CheckResult("PASS", "Spacing Rhythm", "Clear gaps under the name, headings, titles and sub-lines, and between entries."))

        # Line spacing rule: EVERY consecutive line pair on the page, whatever the section
        line_spacing = pdf_line_spacing_violations(doc)
        if line_spacing:
            results.append(CheckResult("FAIL", "Line Spacing", f"{len(line_spacing)} crowded line pair(s): " + "; ".join(line_spacing[:4]) + (f"; and {len(line_spacing) - 4} more" if len(line_spacing) > 4 else "") + ". Every consecutive pair must keep the wrapped-paragraph leading, plus a small gap between separate items. Fix the shared spacing helper; never squeeze lines below it."))
        else:
            results.append(CheckResult("PASS", "Line Spacing", "Every consecutive line pair keeps at least the wrapped-paragraph leading, plus a small gap between separate items."))

        # Course / training lists must be regular-weight bulleted lines, not restated in the summary
        all_rows = [row for page in doc for row in page_rows(page)]
        style, has_list, names = list_style_issues([r["text"] for r in all_rows], [r["bold"] for r in all_rows])
        results.extend(list_section_results(full_text, style, has_list, names))

        # Clickable hyperlinks extraction
        uris: list[str] = []
        for page in doc:
            for link in page.get_links():
                uri = link.get("uri")
                if uri:
                    uris.append(uri)

        # Optional visual render to PNG for Gate 3 inspection
        if render_dir is not None:
            render_dir.mkdir(parents=True, exist_ok=True)
            for idx, page in enumerate(doc, start=1):
                pix = page.get_pixmap(dpi=180)
                out_png = render_dir / f"{path.stem}_page_{idx}.png"
                pix.save(str(out_png))
            results.append(CheckResult("INFO", "Visual Render", f"Rendered {page_count} page PNG(s) into {render_dir}"))
    finally:
        doc.close()
    return full_text, uris, results


def inspect_docx(path: Path) -> tuple[str, list[str], list[CheckResult]]:
    from docx import Document
    from docx.oxml.ns import qn

    results: list[CheckResult] = []
    doc = Document(str(path))

    # Extract body text
    body_lines = [p.text for p in doc.paragraphs if p.text.strip()]
    full_text = "\n".join(body_lines)

    if len(full_text.strip()) < 150:
        results.append(CheckResult("FAIL", "Text Extractability", f"DOCX body text too short ({len(full_text.strip())} chars)."))
    else:
        results.append(CheckResult("PASS", "Text Extractability", f"Clean DOCX body text extracted ({len(full_text.strip())} chars, ~{len(full_text.split())} words)."))

    # Tables check
    table_count = len(doc.tables)
    if table_count > 0:
        results.append(CheckResult("FAIL", "DOCX Tables", f"Detected {table_count} table(s). Use right-aligned tab stops instead of tables."))
    else:
        results.append(CheckResult("PASS", "DOCX Tables", "0 tables detected."))

    # Text boxes & drawings/images check via XML
    body_xml = doc.element.body
    txbx_count = len(body_xml.findall(".//" + qn("w:txbxContent")))
    drawing_count = len(body_xml.findall(".//" + qn("w:drawing"))) + len(body_xml.findall(".//" + qn("w:pict")))

    if txbx_count > 0:
        results.append(CheckResult("FAIL", "DOCX Text Boxes", f"Detected {txbx_count} text box(es). Remove all text boxes."))
    else:
        results.append(CheckResult("PASS", "DOCX Text Boxes", "0 text boxes detected."))

    if drawing_count > 0:
        results.append(CheckResult("FAIL", "Embedded Images / Shapes", f"Detected {drawing_count} embedded drawing/image element(s)."))
    else:
        results.append(CheckResult("PASS", "Embedded Images / Shapes", "0 embedded images or shapes detected."))

    # Header/Footer contact trap check
    hf_text_parts: list[str] = []
    for sec in doc.sections:
        for container in (sec.header, sec.footer, sec.first_page_header, sec.first_page_footer):
            if container is not None:
                for p in container.paragraphs:
                    if p.text.strip():
                        hf_text_parts.append(p.text.strip())
    hf_joined = " ".join(hf_text_parts)
    if EMAIL_RE.search(hf_joined) or find_valid_phones(hf_joined) or VISIBLE_URL_RE.search(hf_joined):
        results.append(CheckResult("FAIL", "Header/Footer Contact Trap", "Contact information detected inside Word header/footer! Move all contact details to main body."))
    elif hf_joined:
        results.append(CheckResult("WARN", "Header/Footer Content", f"Non-empty Word header/footer detected ('{hf_joined[:60]}'). Keep headers/footers empty for ATS safety."))
    else:
        results.append(CheckResult("PASS", "Header/Footer Purity", "Word headers and footers are empty; all content lives in w:body."))

    # Font substitution warning check
    used_fonts = set()
    for p in doc.paragraphs:
        for r in p.runs:
            if r.font.name:
                used_fonts.add(r.font.name)
    risky_fonts = {f for f in used_fonts if f.lower() in {"aptos", "calibri", "cambria", "segoe ui"}}
    if risky_fonts:
        results.append(CheckResult("WARN", "DOCX Font Metric Portability", f"Uses {', '.join(sorted(risky_fonts))}; Linux-based ATS DOCX previewers may substitute wider fonts. Leave bottom margin buffer or prefer Arial/Georgia."))
    else:
        results.append(CheckResult("PASS", "DOCX Font Portability", f"Cross-platform font(s) used: {', '.join(sorted(used_fonts)) or 'Default'}."))

    # Spacing rhythm and list style: the same Gate 3 measurements as for PDFs, read from paragraph formatting
    paras = [p for p in doc.paragraphs if p.text.strip()]
    rhythm = docx_spacing_rhythm_issues(paras)
    if len(paras) > 1:
        name_pt = _para_first_size(paras[0]) or 0.0
        head_pt = _para_first_size(paras[1]) or 0.0
        if name_pt >= head_pt + 4 and _para_gap_pt(paras[0], paras[1]) < MIN_TITLE_SUB_GAP:
            rhythm.insert(0, f"the headline sits only {_para_gap_pt(paras[0], paras[1]):.1f}pt under the name")
    if rhythm:
        results.append(CheckResult("WARN", "Spacing Rhythm", f"{len(rhythm)} cramped gap(s): " + "; ".join(rhythm[:4]) + ". Open up the gap under titles and headings, or loosen meta.spacing_scale."))
    else:
        results.append(CheckResult("PASS", "Spacing Rhythm", "Clear gaps under the name, headings, titles and sub-lines, and between entries."))

    style, has_list, names = list_style_issues([p.text.strip() for p in paras], [_para_is_bold(p) for p in paras])
    results.extend(list_section_results(full_text, style, has_list, names))

    # Clickable hyperlinks from relationships
    uris: list[str] = []
    for rel in doc.part.rels.values():
        if "hyperlink" in rel.reltype:
            uris.append(rel.target_ref)

    return full_text, uris, results


def run_content_and_unicode_checks(path: Path, full_text: str, uris: list[str]) -> list[CheckResult]:
    results: list[CheckResult] = []

    # 1. File size
    size_bytes = path.stat().st_size
    size_kb = size_bytes / 1024.0
    if size_bytes > 1024 * 1024:
        results.append(CheckResult("FAIL", "File Size", f"{size_kb:.1f} KB exceeds 1 MB limit."))
    elif size_bytes > 300 * 1024:
        results.append(CheckResult("WARN", "File Size", f"{size_kb:.1f} KB is above ideal 300 KB target for a text CV."))
    else:
        results.append(CheckResult("PASS", "File Size", f"{size_kb:.1f} KB (well under 1 MB limit)."))

    # 2. Filename hygiene
    stem = path.stem
    bad_name_reasons = []
    if stem.lower() in {"cv", "mycv", "resume", "myresume", "new_resume", "document"}:
        bad_name_reasons.append("generic filename")
    if re.search(r"final|copy|v\d+|draft|untitled", stem, re.IGNORECASE):
        bad_name_reasons.append("contains draft/final/version marker")
    if " " in stem:
        bad_name_reasons.append("contains spaces (prefer underscores)")
    if not re.fullmatch(r"[A-Za-z0-9_\-]+", stem):
        bad_name_reasons.append("contains special/non-ASCII characters")
    if bad_name_reasons:
        results.append(CheckResult("WARN", "Filename Hygiene", f"'{path.name}': {', '.join(bad_name_reasons)}. Prefer FirstName_LastName_TargetRole{path.suffix}."))
    else:
        results.append(CheckResult("PASS", "Filename Hygiene", f"Clean professional filename: '{path.name}'."))

    # 3. Ligatures, replacement chars, icons & Arabic Unicode check
    ligatures = LIGATURE_RE.findall(full_text)
    repl_chars = full_text.count("\ufffd")
    icons = EMOJI_ICON_RE.findall(full_text)
    ar_std = len(re.findall(r"[\u0600-\u06FF]", full_text))
    ar_pres = len(re.findall(r"[\uFB50-\uFEFF]", full_text))

    unicode_issues = False
    if ligatures or repl_chars > 0:
        unicode_issues = True
        results.append(CheckResult("FAIL", "Unicode & Ligature Purity", f"Found {len(ligatures)} ligature glyph(s) and {repl_chars} replacement char(s). Disable ligatures and re-export."))
    if ar_pres > 5 and ar_pres > ar_std * 0.25:
        unicode_issues = True
        results.append(CheckResult("FAIL", "Arabic Unicode Encoding", f"Detected {ar_pres} Arabic Presentation Form glyph(s) vs {ar_std} standard Arabic chars. PDF Arabic text may be reversed/unsearchable."))
    if icons:
        unicode_issues = True
        results.append(CheckResult("WARN", "Decorative Symbols / Icons", f"Found {len(icons)} emoji/dingbat icon character(s): {''.join(sorted(set(icons)))[:10]}. Remove icons from ATS CV."))
    if not unicode_issues:
        results.append(CheckResult("PASS", "Unicode & Ligature Purity", "Zero broken ligatures, replacement chars, or decorative icon glyphs."))

    # 4. Contact info check
    emails = EMAIL_RE.findall(full_text)
    intl_phones = [m.strip() for m in PHONE_INTL_RE.findall(full_text) if 9 <= len(re.sub(r"\D", "", m)) <= 15]
    any_phones = find_valid_phones(full_text)
    visible_urls = VISIBLE_URL_RE.findall(full_text)

    if not emails:
        results.append(CheckResult("FAIL", "Contact: Email", "No valid email address found in main body text."))
    else:
        results.append(CheckResult("PASS", "Contact: Email", f"Found email in body: {emails[0]}"))

    if intl_phones:
        results.append(CheckResult("PASS", "Contact: Phone", f"Found international phone in body: {intl_phones[0]}"))
    elif any_phones:
        results.append(CheckResult("WARN", "Contact: Phone", f"Found phone '{any_phones[0]}', but missing international country code (e.g., +966)."))
    else:
        results.append(CheckResult("FAIL", "Contact: Phone", "No phone number found in main body text."))

    # 5. Hyperlink annotation & visible URL integrity
    unsafe_uris = [u for u in uris if not is_safe_url(u)]
    web_uris = [u for u in uris if u.lower().startswith(("http://", "https://"))]
    http_insecure = [u for u in web_uris if u.lower().startswith("http://")]
    if unsafe_uris:
        results.append(CheckResult("FAIL", "Hyperlinks & Visible URLs", f"Unsafe or invalid hyperlink URI(s): {', '.join(unsafe_uris[:4])}. Use full https://, http://, mailto:, or tel: links only."))
    elif web_uris and not visible_urls:
        results.append(CheckResult("WARN", "Hyperlinks & Visible URLs", f"Found {len(web_uris)} clickable web link(s), but no visible URL text in body. Display clean URL text so plain-text parsers keep links."))
    elif http_insecure:
        results.append(CheckResult("WARN", "Hyperlinks", f"Prefer https:// over http:// for: {', '.join(http_insecure)}"))
    else:
        results.append(CheckResult("PASS", "Hyperlinks & Visible URLs", f"{len(uris)} clickable annotation(s) verified; {len(visible_urls)} visible URL string(s) in body."))

    # 6. Canonical section headings
    lines = [ln.strip() for ln in full_text.splitlines() if ln.strip()]
    matched_headings = []
    for ln in lines:
        norm = re.sub(r"[:\-–—_]+$", "", ln).strip().lower()
        if norm in CANONICAL_HEADINGS_EN or ln.strip() in CANONICAL_HEADINGS_AR:
            matched_headings.append(ln.strip())
    if len(matched_headings) < 3:
        results.append(CheckResult("WARN", "Canonical Section Headings", f"Only {len(matched_headings)} canonical ATS heading(s) recognized ({matched_headings}). Use standard headings like PROFESSIONAL EXPERIENCE, SKILLS, EDUCATION."))
    else:
        results.append(CheckResult("PASS", "Canonical Section Headings", f"Recognized {len(matched_headings)} canonical headings: {', '.join(matched_headings)}"))

    # 7. Date standardization
    amb_dates = AMBIGUOUS_DATE_RE.findall(full_text)
    yr_only = YEAR_ONLY_RANGE_RE.findall(full_text)
    if amb_dates or yr_only:
        issues = []
        if amb_dates:
            issues.append(f"ambiguous MM/YY dates {amb_dates[:3]}")
        if yr_only:
            issues.append(f"year-only ranges {yr_only[:3]}")
        results.append(CheckResult("WARN", "Date Standardization", f"Found {'; '.join(issues)}. Standardize on 'MMM YYYY – MMM YYYY' (e.g., May 2021 – Jun 2022)."))
    else:
        results.append(CheckResult("PASS", "Date Standardization", "No ambiguous MM/YY or year-only date ranges detected."))

    # 8. Slash-glued tokens
    slash_hits = [m for m in SLASH_GLUE_RE.findall(full_text) if not re.match(r"^(?:https?|www|github|linkedin|gitlab|example|huggingface)", m, re.IGNORECASE)]
    # Exclude URLs
    slash_hits = [m for m in slash_hits if not any(m in u for u in visible_urls)]
    if slash_hits:
        results.append(CheckResult("WARN", "Tokenization (Slash-Glued Terms)", f"Found multi-slash token(s): {slash_hits[:5]}. Separate skills with commas (e.g., 'Python, Linux, Git')."))
    else:
        results.append(CheckResult("PASS", "Tokenization (Slash-Glued Terms)", "No slash-glued skill chains detected."))

    # 9. Fake skill percentages
    pct_hits = SKILL_PERCENT_RE.findall(full_text)
    if pct_hits:
        results.append(CheckResult("FAIL", "Self-Rated Skill Percentages", f"Detected self-rated skill percentage(s): {pct_hits[:3]}. Remove arbitrary percentages."))
    else:
        results.append(CheckResult("PASS", "Self-Rated Skill Percentages", "No self-rated skill percentages detected."))

    # 10. Weak bullet openers & AI-slop detector
    weak_found = [pat for pat in WEAK_OPENERS if re.search(pat, full_text, re.IGNORECASE)]
    slop_found = [re.search(pat, full_text, re.IGNORECASE).group(0) for pat in AI_SLOP_PATTERNS if re.search(pat, full_text, re.IGNORECASE)]

    if weak_found:
        clean_weak = [w.replace(r"\b", "") for w in weak_found]
        results.append(CheckResult("WARN", "Weak Bullet Openers", f"Found passive duty phrase(s): {', '.join(clean_weak)}. Rewrite with strong action verbs + impact."))
    else:
        results.append(CheckResult("PASS", "Weak Bullet Openers", "Zero passive duty openers ('Responsible for', 'Helped with', etc.) detected."))

    if slop_found:
        results.append(CheckResult("WARN", "Anti-AI-Slop Check", f"Found overused cliché/buzzword(s): {', '.join(sorted(set(slop_found)))}. Replace with concrete evidence."))
    else:
        results.append(CheckResult("PASS", "Anti-AI-Slop Check", "Zero banned AI-slop clichés detected."))

    # 11. Vague headline & cross-section phrase repetition check (runs even without --jd)
    vague_hl = re.findall(r"\b(?:nursing|engineering|medical|business|tech|software|job)\s+candidate\b|\bjob\s+seeker\b|\baspiring\s+[a-z]+\b", full_text, re.IGNORECASE)
    if vague_hl:
        results.append(CheckResult("WARN", "Headline Specificity", f"Found vague placeholder title(s): {', '.join(sorted(set(vague_hl)))}. State concrete role or student status."))

    # Detect repeated 2-word prose phrases appearing 3+ times (strip URLs/emails and split on punctuation/list separators)
    ignore_repeat_tokens = STOPWORDS | {
        "saudi", "arabia", "riyadh", "jeddah", "dammam", "makkah", "madinah", "khobar",
        "united", "states", "kingdom", "arab", "emirates", "dubai", "dhabi", "qatar", "doha",
        "london", "york", "francisco", "canada", "toronto", "germany", "france",
        "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec",
        "present", "expected", "gpa", "bachelor", "science", "university", "example",
    }
    prose_only = EMAIL_RE.sub(" ", full_text)
    prose_only = VISIBLE_URL_RE.sub(" ", prose_only)
    bigrams: Counter[str] = Counter()
    for clause in re.split(r"[,;\n|•–—:()]+", prose_only):
        toks = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9.+\-]{2,}", clause)]
        for i in range(len(toks) - 1):
            w1, w2 = toks[i].strip("."), toks[i + 1].strip(".")
            if len(w1) >= 3 and len(w2) >= 3 and w1 not in ignore_repeat_tokens and w2 not in ignore_repeat_tokens:
                bigrams[f"{w1} {w2}"] += 1
    repeated_phrases = [(ph, cnt) for ph, cnt in bigrams.most_common(5) if cnt >= 4]
    if repeated_phrases:
        results.append(
            CheckResult(
                "WARN",
                "Cross-Section Phrase Repetition",
                f"Repeated phrase(s) 4+ times: {', '.join(f'{ph} ({c}x)' for ph, c in repeated_phrases)}. Avoid echoing the same phrases across Summary, Skills, and Courses.",
            )
        )
    else:
        results.append(CheckResult("PASS", "Cross-Section Phrase Repetition", "No repeated multi-word phrases (≥ 4x) detected across sections."))

    # 12. Summary filler, stale elapsed-time wording and repeated status labels
    summary = summary_text(full_text)
    if summary:
        filler = find_filler(summary)
        if filler:
            results.append(CheckResult("WARN", "Summary Filler", f"Summary contains filler phrase(s): {', '.join(filler)}. State identity, scope and target only."))
        else:
            results.append(CheckResult("PASS", "Summary Filler", "No filler phrases in the summary."))

        repeats = status_label_repeats(document_headline(full_text), summary, [])
        if repeats:
            first = repeats[0]
            results.append(CheckResult("WARN", "Repeated Status Labels", first[0].upper() + first[1:] + "".join(f"; {r}" for r in repeats[1:]) + "."))
        else:
            results.append(CheckResult("PASS", "Repeated Status Labels", "The headline is not echoed in the summary and no status label is repeated."))

    stale = find_stale_wording(full_text)
    if stale:
        results.append(CheckResult("WARN", "Stale Elapsed-Time Wording", f"Found {', '.join(stale)}: wording that goes out of date. Use 'start date – Present' when the start date is known, otherwise 'In progress'."))
    else:
        results.append(CheckResult("PASS", "Stale Elapsed-Time Wording", "No elapsed-time counts; ongoing entries read '– Present' or 'In progress'."))

    return results


def extract_jd_terms(jd_text: str) -> list[str]:
    """Extract meaningful candidate keywords (acronyms, technical unigrams, and key bigrams) from a JD."""
    terms: list[str] = []
    seen: set[str] = set()

    def add(term: str) -> None:
        norm = term.strip().lower()
        if len(norm) < 2 or norm in STOPWORDS or norm in seen:
            return
        seen.add(norm)
        terms.append(term.strip())

    # Capture technical tokens with punctuation (llama.cpp, C++, Node.js, REST APIs)
    for m in re.findall(r"\b[A-Za-z][A-Za-z0-9+#.\-]{1,24}\b", jd_text):
        low = m.lower().strip(".-")
        if not low or low in STOPWORDS or low.isdigit():
            continue
        # Keep acronyms, mixed-case tech terms, dotted tech terms, or frequent domain words
        if (
            m.isupper() and 2 <= len(m) <= 8
            or "." in m
            or "+" in m
            or "#" in m
            or any(c.isupper() for c in m[1:])
        ):
            add(m.strip(".-"))

    # Capture repeated or domain-significant lowercase words & bigrams
    words = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9+\-]{2,}", jd_text)]
    counts = Counter(w for w in words if w not in STOPWORDS)
    for w, cnt in counts.most_common(40):
        if cnt >= 2 or w in {
            "python", "linux", "git", "docker", "kubernetes", "sql", "excel", "arabic", "english",
            "saudi", "dialect", "grammar", "reasoning", "evaluation", "benchmark", "benchmarks",
            "benchmarking", "annotation", "quantization", "inference", "datasets", "dataset",
            "rubrics", "accuracy", "latency", "throughput", "sales", "apple", "applecare",
            "consultative", "crm", "kpi", "kpis", "biology", "laboratory", "research",
        }:
            add(w)

    # Known high-signal multi-word phrases if present in JD
    phrase_candidates = [
        "Large Language Models", "Prompt Engineering", "Quality Assurance", "Natural Language Processing",
        "Data Annotation", "REST APIs", "Modern Standard Arabic", "Saudi dialect", "Saudi Arabic",
        "multi-agent", "GPU performance", "Customer Experience", "Product Demonstrations",
        "Customer Needs Assessment", "Consultative Selling", "Sales Targets", "Apple Ecosystem",
    ]
    jd_lower = jd_text.lower()
    for ph in phrase_candidates:
        if ph.lower() in jd_lower:
            add(ph)

    return terms


def run_jd_match(full_text: str, jd_path: Path) -> list[CheckResult]:
    jd_text = jd_path.read_text(encoding="utf-8")
    jd_terms = extract_jd_terms(jd_text)
    cv_norm = re.sub(r"\s+", " ", full_text).lower()

    matched = []
    missing = []
    for t in jd_terms:
        pat = re.escape(t.lower())
        if re.search(rf"(?<!\w){pat}(?!\w)", cv_norm):
            matched.append(t)
        else:
            missing.append(t)

    total = len(jd_terms)
    pct = (len(matched) / total * 100.0) if total > 0 else 0.0
    status = "PASS" if pct >= 65.0 else ("WARN" if pct >= 45.0 else "FAIL")

    results = [
        CheckResult(
            status,
            "JD Keyword Coverage",
            f"Matched {len(matched)}/{total} extracted JD terms ({pct:.0f}%). "
            f"Matched: {', '.join(matched[:15])}{'...' if len(matched) > 15 else ''}.",
        )
    ]
    if missing:
        results.append(
            CheckResult(
                "INFO",
                "JD Missing Terms (Verify Honestly)",
                f"Not found in CV: {', '.join(missing[:15])}. Add ONLY if genuinely true; never fabricate gaps.",
            )
        )

    # Keyword stuffing check (any single domain word repeated > 8 times)
    cv_words = [w.lower() for w in re.findall(r"[A-Za-z]{4,}", full_text) if w.lower() not in STOPWORDS]
    stuffed = [(w, c) for w, c in Counter(cv_words).most_common(5) if c > 8]
    if stuffed:
        results.append(
            CheckResult(
                "WARN",
                "Keyword Stuffing Guard",
                f"High repetition detected: {', '.join(f'{w} ({c}x)' for w, c in stuffed)}. Ensure phrasing reads naturally.",
            )
        )
    else:
        results.append(CheckResult("PASS", "Keyword Stuffing Guard", "Keyword repetition density is natural (max non-stopword count ≤ 8)."))

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Run 15-check automated ATS verification on a PDF or DOCX CV.")
    parser.add_argument("cv_file", type=Path, help="Path to .pdf or .docx CV file")
    parser.add_argument("--jd", type=Path, default=None, help="Optional Job Description .txt file for keyword matching")
    parser.add_argument("--target-pages", type=int, default=None, help="Expected exact page count (PDF only)")
    parser.add_argument("--dump-text", action="store_true", help="Print extracted plain text stream (simulates Notepad copy-paste test)")
    parser.add_argument("--render-dir", type=Path, default=None, help="Optional directory to render PDF page PNGs for visual inspection")
    args = parser.parse_args()

    if not args.cv_file.is_file():
        print(f"ERROR: File not found: {args.cv_file}", file=sys.stderr)
        return 2

    suffix = args.cv_file.suffix.lower()
    try:
        if suffix == ".pdf":
            full_text, uris, struct_results = inspect_pdf(args.cv_file, args.target_pages, args.render_dir)
        elif suffix == ".docx":
            full_text, uris, struct_results = inspect_docx(args.cv_file)
        else:
            print(f"ERROR: Unsupported file type '{suffix}'. Provide .pdf or .docx.", file=sys.stderr)
            return 2
    except Exception as exc:
        print(f"ERROR: Failed to read {args.cv_file}: {exc}", file=sys.stderr)
        return 2

    all_results = run_content_and_unicode_checks(args.cv_file, full_text, uris) + struct_results
    if args.jd:
        if not args.jd.is_file():
            print(f"ERROR: JD file not found: {args.jd}", file=sys.stderr)
            return 2
        all_results.extend(run_jd_match(full_text, args.jd))

    print(f"\n=== ATS AUDIT REPORT: {args.cv_file.name} ===")
    counts = Counter(r.status for r in all_results)
    for r in all_results:
        print(f"[{r.status:4s}] {r.name}: {r.detail}")
    print(f"--- Summary: {counts['PASS']} PASS | {counts['WARN']} WARN | {counts['FAIL']} FAIL | {counts['INFO']} INFO ---\n")

    if args.dump_text:
        print("=== EXTRACTED PLAIN TEXT STREAM (READING ORDER CHECK) ===")
        print(full_text)
        print("=== END EXTRACTED TEXT ===\n")

    return 1 if counts["FAIL"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
