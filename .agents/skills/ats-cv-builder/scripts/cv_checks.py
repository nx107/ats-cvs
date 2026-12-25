#!/usr/bin/env python3
"""Shared, non-blocking content checks for CV JSON data.

Used by build_pdf.py, build_docx.py, audit_ats.py and the regression tests. Every check returns
human-readable warning strings; none of them blocks a build, so a user who answers "skip" always
gets a document built from the information that is available.
"""

from __future__ import annotations

import math
import re
from urllib.parse import urlparse

SAFE_URL_SCHEMES = ("https", "http", "mailto", "tel")


def is_safe_url(url: str) -> bool:
    """True when `url` uses an allowlisted hyperlink scheme (https, http, mailto, tel)."""
    raw = _s(url)
    if not raw or any(ch.isspace() for ch in raw):
        return False
    parsed = urlparse(raw)
    scheme = parsed.scheme.lower()
    if scheme in ("http", "https"):
        return bool(parsed.netloc)
    if scheme in ("mailto", "tel"):
        return bool(parsed.path)
    return False


def _is_finite_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)

VAGUE_HEADLINE_TOKENS = ("candidate", "job seeker", "aspiring")

# Filler that says nothing verifiable. A summary states identity, scope and target.
FILLER_PATTERNS = [
    r"\bhighly motivated\b",
    r"\bmotivated (?:and|to|individual|student)\b",
    r"\bpassionate (?:about|for)\b",
    r"\beager to\b",
    r"\bdedicated (?:to|and)\b",
    r"\bhard[- ]?working\b",
    r"\b(?:fast|quick) learner\b",
    r"\bteam player\b",
    r"\bstrong (?:passion|foundation|work ethic|desire|commitment)\b",
    r"\bseeking (?:a |an )?(?:challenging|rewarding|dynamic|exciting)\b",
    r"\bopportunit(?:y|ies) to (?:grow|learn|develop|contribute|apply|leverage|gain)\b",
    r"\blooking (?:for|to)\b",
    r"\bcommitted to\b",
    r"\bdetail[- ]oriented\b",
    r"\bresults[- ]driven\b",
    r"\bcontribute to (?:the )?(?:organi[sz]ation|team|company|success)\b",
]

# Status labels that belong in ONE place (usually the headline), not in every section.
STATUS_LABELS = {
    "student": r"\bstudents?\b",
    "final-year": r"\bfinal[- ]year\b",
    "graduation status": r"\b(?:expected to graduate|graduating|expected graduation|in progress)\b",
}

_NUM = r"(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"
_UNIT = r"(?:day|week|month|year)s?"
_AR_NUM = r"(?:\d+|واحد|اثنان|اثنين|ثلاثة|أربعة|خمسة|ستة|سبعة|ثمانية|تسعة|عشرة|أحد عشر|اثنا عشر)"
_AR_UNIT = r"(?:أشهر|شهر|أسابيع|أسبوع|أيام|يوم|سنوات|سنة)"

# Wording that is true on the day it is written and wrong a week later.
STALE_PATTERNS = [
    rf"\b{_NUM}[- ]{_UNIT}\s+(?:\w+\s+)?(?:completed|so far|to date|and counting|done)\b",
    rf"\bcompleted\s+(?:the\s+first\s+)?{_NUM}\s+{_UNIT}\b",
    rf"\bcurrently\s+(?:in|on)\s+(?:the\s+)?(?:month|week|year)\s+{_NUM}\b",
    rf"\b{_NUM}\s+{_UNIT}\s+(?:into|in)\s+(?:the|my|her|his)\b",
    r"\b(?:hours|rotations?|months?)\s+(?:completed|so far|to date)\b",
    r"\b(?:completed|accumulated|logged)\s+\d+\+?\s+(?:supervised\s+)?(?:clinical\s+)?hours\b",
    # Arabic: "completed six months" / "six months so far" (a date range's "حتى الآن" never follows a count).
    rf"\b(?:أتم|أتممت|أتمت|أكمل|أكملت|أنهى|أنهيت|أنجز|أنجزت)\s+{_AR_NUM}\s+{_AR_UNIT}\b",
    rf"\b{_AR_NUM}\s+{_AR_UNIT}\s+(?:حتى الآن|إلى الآن|حتى تاريخه)\b",
]

# Words too generic to identify a course or certificate by name.
_GENERIC_NAME_WORDS = {
    "training", "course", "program", "programme", "certificate", "certification", "introduction",
    "workshop", "basics", "foundation", "level", "الأساسية", "التدريبية", "الدورة", "المقرر",
}


def _s(value) -> str:
    return str(value or "").strip()


# Sections that must be arrays of objects when present.
ENTRY_SECTIONS = (
    "experience", "internships", "projects", "volunteer", "education", "certifications", "courses",
    "languages", "awards", "publications", "memberships", "skills",
)


def structural_errors(data) -> list[str]:
    """Problems that make a build impossible: wrong JSON shapes, never missing facts.

    A missing date, provider or phone is NOT an error: the document is built without it. Only
    values of the wrong type (e.g. 'experience' given as an object instead of an array) are.
    """
    if not isinstance(data, dict):
        return ["Root JSON value must be an object."]
    errors: list[str] = []
    for key in ("meta", "contact"):
        if key in data and not isinstance(data[key], dict):
            errors.append(f"'{key}' must be an object.")
    if "summary" in data and not isinstance(data["summary"], str):
        errors.append("'summary' must be a string.")
    for section in ENTRY_SECTIONS:
        items = data.get(section)
        if items is None:
            continue
        if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
            errors.append(f"'{section}' must be an array of objects.")
            continue
        for idx, item in enumerate(items, start=1):
            for list_field in ("bullets", "items", "technologies", "coursework"):
                vals = item.get(list_field)
                if vals is not None and (not isinstance(vals, list) or not all(isinstance(v, str) for v in vals)):
                    errors.append(f"'{section}[{idx}].{list_field}' must be an array of strings.")
            url = item.get("url")
            if url is not None:
                if not isinstance(url, str):
                    errors.append(f"'{section}[{idx}].url' must be a string.")
                elif _s(url) and not is_safe_url(url):
                    errors.append(
                        f"'{section}[{idx}].url' has invalid or unsafe URL '{_s(url)}' "
                        "(use https://, http://, mailto:, or tel:)."
                    )
    contact = data.get("contact")
    if isinstance(contact, dict) and "links" in contact and contact["links"] is not None:
        links = contact["links"]
        if not isinstance(links, list) or not all(isinstance(link, dict) for link in links):
            errors.append("'contact.links' must be an array of objects.")
        else:
            for idx, link in enumerate(links, start=1):
                url = link.get("url")
                if url is not None:
                    if not isinstance(url, str):
                        errors.append(f"'contact.links[{idx}].url' must be a string.")
                    elif _s(url) and not is_safe_url(url):
                        errors.append(
                            f"'contact.links[{idx}].url' has invalid or unsafe URL '{_s(url)}' "
                            "(use https://, http://, mailto:, or tel:)."
                        )
    meta = data.get("meta") or {}
    if isinstance(meta, dict):
        lang = meta.get("language", "en")
        if lang not in ("en", "ar"):
            errors.append(f"Unsupported meta.language '{lang}' (expected 'en' or 'ar').")
        direction = meta.get("direction")
        if direction is not None and direction not in ("ltr", "rtl"):
            errors.append(f"Unsupported meta.direction '{direction}' (expected 'ltr' or 'rtl').")
        page_size = meta.get("page_size", "a4")
        if page_size not in ("a4", "letter"):
            errors.append(f"Unsupported meta.page_size '{page_size}' (expected 'a4' or 'letter').")
        numeric_bounds = (
            ("font_size_pt", 6.0, 24.0),
            ("margin_mm", 5.0, 50.0),
            ("line_spacing", 1.0, 2.0),
            ("spacing_scale", 0.3, 4.0),
        )
        for field, low, high in numeric_bounds:
            if field in meta and meta[field] is not None:
                val = meta[field]
                if not _is_finite_number(val) or not (low <= float(val) <= high):
                    errors.append(f"'meta.{field}' must be a number between {low} and {high}.")
        if "target_pages" in meta and meta["target_pages"] is not None:
            tp = meta["target_pages"]
            if isinstance(tp, bool) or not isinstance(tp, int) or tp < 1:
                errors.append("'meta.target_pages' must be a positive integer.")
        if "auto_balance" in meta and meta["auto_balance"] is not None and not isinstance(meta["auto_balance"], bool):
            errors.append("'meta.auto_balance' must be a boolean.")
        order = meta.get("section_order")
        if order is not None and (not isinstance(order, list) or not all(isinstance(k, str) for k in order)):
            errors.append("'meta.section_order' must be an array of section keys.")
        titles = meta.get("section_titles")
        if titles is not None and (not isinstance(titles, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in titles.items())):
            errors.append("'meta.section_titles' must be an object mapping section keys to strings.")
    return errors


def _norm(text: str) -> str:
    """Lower-case, punctuation-free, single-spaced text for verbatim comparisons."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", (text or "").lower())).strip()


def find_filler(text: str) -> list[str]:
    hits: list[str] = []
    for pat in FILLER_PATTERNS:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            hits.append(m.group(0).lower())
    return sorted(set(hits))


def find_stale_wording(text: str) -> list[str]:
    hits: list[str] = []
    for pat in STALE_PATTERNS:
        for m in re.finditer(pat, text, re.IGNORECASE):
            hits.append(m.group(0).lower())
    return sorted(set(hits))


def status_label_repeats(headline: str, summary: str, titles: list[str]) -> list[str]:
    """Labels that are said more than once: a headline echoed in the summary, or a role label
    used as headline, summary and entry title. Say a label once."""
    out: list[str] = []
    headline, summary = _s(headline), _s(summary)
    hl, sm = _norm(headline), _norm(summary)
    if not sm:
        return out
    # The whole headline, or (for a longer headline) its leading words: "Nursing Intern" echoed as
    # "Nursing Intern with…" or an Arabic role label that opens both the headline and the summary.
    hl_words = hl.split()
    echoes = [hl] + ([" ".join(hl_words[:3])] if len(hl_words) >= 4 else [])
    if any(len(e.split()) >= 2 and e in sm for e in echoes):
        out.append(f"the headline '{headline}' is repeated in the summary; say it once")
    for title in titles:
        t = _norm(title)
        if len(t.split()) >= 2 and t != hl and t in sm and t in hl:
            out.append(f"'{title.strip()}' is used in the headline, the summary and an entry title")
    for label, pat in STATUS_LABELS.items():
        in_headline = bool(re.search(pat, headline, re.IGNORECASE))
        count = len(re.findall(pat, summary, re.IGNORECASE))
        if (in_headline and count) or count >= 2:
            where = "the headline and the summary" if in_headline and count else f"the summary ({count}x)"
            out.append(f"status label '{label}' appears in {where}; say it once")
    return out


def summary_restatements(summary: str, names: list[str]) -> list[str]:
    """Course/certificate names that the summary restates although they have their own section."""
    summary_words = set(_norm(summary).split())
    hits: list[str] = []
    for name in names:
        core = [w for w in _norm(name).split() if len(w) >= 5 and w not in _GENERIC_NAME_WORDS]
        if len(core) < 2:
            continue
        matched = sum(1 for w in core if w in summary_words)
        if matched >= 2 and matched / len(core) >= 0.6:
            hits.append(_s(name))
    return hits


def collect_content_warnings(data: dict) -> list[str]:
    """Non-blocking warnings about missing optional facts and weak wording in CV JSON."""
    warnings: list[str] = []
    contact = data.get("contact", {}) or {}
    headline = _s(contact.get("headline"))
    summary = _s(data.get("summary"))

    for req in ("full_name", "location", "phone", "email"):
        if not _s(contact.get(req)):
            warnings.append(f"contact.{req} is empty: the document is built without it (no re-asking).")

    if headline and any(tok in headline.lower() for tok in VAGUE_HEADLINE_TOKENS):
        warnings.append(
            f"Vague headline '{headline}': use a concrete role or student status (e.g., 'B.S. Nursing Student')."
        )

    for idx, edu in enumerate(data.get("education", []) or [], start=1):
        if not _s(edu.get("graduation_date")):
            warnings.append(
                f"education[{idx}] ('{_s(edu.get('degree'))}') is missing 'graduation_date' "
                "(e.g., 'Expected Jun 2027' or 'In Progress'); the date column is left empty."
            )

    for idx, cert in enumerate(data.get("certifications", []) or [], start=1):
        if not _s(cert.get("issuer")) or not _s(cert.get("date")):
            warnings.append(f"certifications[{idx}] ('{_s(cert.get('name'))}') is missing issuer or date; it is built without them.")

    for idx, course in enumerate(data.get("courses", []) or [], start=1):
        if not _s(course.get("provider")) or not _s(course.get("date")):
            warnings.append(f"courses[{idx}] ('{_s(course.get('name'))}') is missing provider or date; it is built without them.")

    for section in ("experience", "internships", "volunteer"):
        for idx, item in enumerate(data.get(section, []) or [], start=1):
            start, end = _s(item.get("start_date")), _s(item.get("end_date"))
            label = _s(item.get("title")) or _s(item.get("role")) or f"{section}[{idx}]"
            if not start and not end:
                if section == "internships":
                    warnings.append(f"internships[{idx}] ('{label}') has no dates: it is shown as 'In progress'.")
                else:
                    warnings.append(f"{section}[{idx}] ('{label}') has no dates: the date column is left empty.")
            elif start and not end:
                warnings.append(f"{section}[{idx}] ('{label}') has no end date: it is shown as '{start} – Present'.")
            if section == "internships" and _s(item.get("hours")) and (not end or end.lower() in ("present", "in progress")):
                warnings.append(
                    f"internships[{idx}] ('{label}') lists hours on an ongoing placement: a running total goes stale. "
                    "State hours only when the placement is complete."
                )

    # Stale wording in every free-text field a reader will see.
    free_text = [("summary", summary)]
    for section in ("experience", "internships", "projects", "volunteer"):
        for idx, item in enumerate(data.get(section, []) or [], start=1):
            for b in item.get("bullets", []) or []:
                free_text.append((f"{section}[{idx}]", _s(b)))
            if section == "internships":
                free_text.append((f"{section}[{idx}].hours", _s(item.get("hours"))))
    for where, txt in free_text:
        stale = find_stale_wording(txt)
        if stale:
            warnings.append(
                f"{where}: stale wording {stale}. Use 'start date – Present' or 'In progress' instead of counting time."
            )

    filler = find_filler(summary)
    if filler:
        warnings.append(f"summary contains filler {filler}: state identity, scope and target only.")

    titles = [_s(i.get("title")) for i in (data.get("internships", []) or [])]
    titles += [_s(i.get("title")) for i in (data.get("experience", []) or [])]
    for r in status_label_repeats(headline, summary, titles):
        warnings.append(f"Repeated label: {r}.")

    names = [_s(c.get("name")) for c in (data.get("courses", []) or [])]
    names += [_s(c.get("name")) for c in (data.get("certifications", []) or [])]
    restated = summary_restatements(summary, names)
    if len(restated) >= 2:
        shown = ", ".join(f"'{n}'" for n in restated[:4])
        warnings.append(
            f"summary restates {len(restated)} course/certification names ({shown}) that already have their own section; "
            "keep the summary to identity, scope and target."
        )

    return warnings


if __name__ == "__main__":  # pragma: no cover - tiny manual runner
    import json
    import sys

    for w in collect_content_warnings(json.loads(open(sys.argv[1], encoding="utf-8").read())):
        print(f"WARNING: {w}")
