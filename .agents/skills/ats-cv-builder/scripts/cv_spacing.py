#!/usr/bin/env python3
"""Shared vertical-spacing helper for the Typst template and the DOCX builder.

One rule drives every gap in both formats:

    Every pair of consecutive lines must keep a baseline-to-baseline distance of at least the
    leading inside a wrapped paragraph at that font size. Separate items get that plus a small gap.

The wrapped leading is the line box above a baseline (LINE_BOX_EM, set explicitly on the text in
ats-cv.typ so it never depends on font metrics) plus the paragraph leading. This module is the
only place that rule is implemented:

- `build_plan(meta)` resolves every vertical gap in points. `build_pdf.py` passes the plan to the
  Typst template as `spacing_json`, so ats-cv.typ has no spacing math of its own.
- `build_docx.py` imports this module, turns the same plan values into paragraph spacing and
  applies the rule floor for Word's line model.
- `audit_ats.py` imports the rule constants to check every consecutive line pair in a PDF.
"""

from __future__ import annotations

# Line box of one text line above its baseline, in em of the font size. ats-cv.typ sets
# `text(top-edge: LINE_BOX_EM * 1em, bottom-edge: 0pt)` so the wrapped leading is deterministic.
LINE_BOX_EM = 0.716
# The small gap separate items get on top of the wrapped leading (em of the following line).
ITEM_GAP_EM = 0.15
# Paragraph leading in em of body size: the template's line_spacing mapping (EN) and fixed AR value.
EN_LEADING_BASE_EM = 0.50
AR_LEADING_EM = 0.68
# Wrapped-leading ratio the audit assumes when a PDF contains no wrapped paragraph to measure.
FALLBACK_LEADING_RATIO = 1.20
# Tolerance (pt) when comparing a measured baseline pitch with the required one.
PITCH_EPS = 0.25

# Typography sizes (pt), identical to the template's heading-size / sub-size / small-size.
NAME_SIZE_PT = 20.0
HEADING_MIN_PT = 11.0
SUB_MAX_PT = 10.0
SMALL_MAX_PT = 9.5

# Floors kept alongside the rule floor so tightening never regresses the earlier rhythm work.
MIN_CLEAR_PT = 3.0
STRUCTURAL_OVERLAP_EM = 0.40
STRUCTURAL_OVERLAP_EM_AR = 0.50
ENTRY_EXTRA_EM = 0.40
HEAD_EXTRA_EM = 0.15
NAME_GAP_EM = 0.5
NAME_MIN_GAP_PT = 10.5

# Tokens in em of body size, scaled by meta.spacing_scale.
TOKENS = {
    "title_sub": 0.70,
    "sub_body": 0.85,
    "entry": 1.00,
    "list_item": 0.55,
    "contact": 0.60,
    "heading_above": 1.35,
    "heading_below": 0.75,
    "skill_group": 0.45,
    "tech": 0.30,
    "bullet_en": 0.42,
    "bullet_ar": 0.50,
}

# Word's line model (used by build_docx.py and audit_ats.py for DOCX spacing).
WORD_LINE_FACTOR = 1.15
GLYPH_BOX_FACTOR = 1.117
TYPE_OVERLAP = 0.25  # descender + ascender overlap of adjacent lines, in em


def is_arabic(meta: dict) -> bool:
    return str((meta or {}).get("language", "en")) == "ar"


def meta_sizes(meta: dict) -> dict:
    """Body/heading/sub/small/name font sizes (pt) for a CV's meta block."""
    meta = meta or {}
    base = float(meta.get("font_size_pt", 10.2))
    return {
        "base": base,
        "name": NAME_SIZE_PT,
        "heading": max(HEADING_MIN_PT, base),
        "sub": min(SUB_MAX_PT, base),
        "small": min(SMALL_MAX_PT, base),
    }


def leading_em(meta: dict) -> float:
    """Paragraph leading inside a wrapped paragraph, in em of the font size."""
    if is_arabic(meta):
        return AR_LEADING_EM
    return max(0.0, float((meta or {}).get("line_spacing", 1.14)) - EN_LEADING_BASE_EM)


def leading_ratio(meta: dict) -> float:
    """Wrapped-paragraph baseline pitch as a multiple of the font size."""
    return leading_em(meta) + LINE_BOX_EM


def min_pitch_pt(meta: dict, below_pt: float, separate: bool = True) -> float:
    """Baseline-to-baseline distance required before a line of `below_pt` at its font size."""
    return (leading_ratio(meta) + (ITEM_GAP_EM if separate else 0.0)) * below_pt


def min_gap_pt(meta: dict, below_pt: float, separate: bool = True) -> float:
    """Raw vertical gap (the template's `v()` value) required before a line of `below_pt`."""
    return (leading_em(meta) + (ITEM_GAP_EM if separate else 0.0)) * below_pt


def _structural_floor_pt(meta: dict, extra_em: float = 0.0) -> float:
    base = float((meta or {}).get("font_size_pt", 10.2))
    overlap = STRUCTURAL_OVERLAP_EM_AR if is_arabic(meta) else STRUCTURAL_OVERLAP_EM
    return MIN_CLEAR_PT + (overlap + extra_em) * base


def build_plan(meta: dict) -> dict:
    """Resolve every vertical gap in points for the template and the DOCX builder.

    Words: `token` is the scaled design gap, `rule` is the minimum that keeps every pair of
    consecutive lines at least the wrapped leading (plus the small gap for separate items), and
    `structural` is the old clear-space floor. The resolved value is the largest of them.
    """
    meta = meta or {}
    sizes = meta_sizes(meta)
    base, heading, sub, small = sizes["base"], sizes["heading"], sizes["sub"], sizes["small"]
    sp = float(meta.get("spacing_scale", 1.0))
    is_ar = is_arabic(meta)

    def token(name: str) -> float:
        return TOKENS[name] * sp * base

    def structural(name: str, below: float, extra_em: float = 0.0) -> float:
        return round(max(token(name), _structural_floor_pt(meta, extra_em), min_gap_pt(meta, below)), 3)

    def relaxed(name: str, below: float) -> float:
        return round(max(token(name), min_gap_pt(meta, below)), 3)

    return {
        "line_box_em": LINE_BOX_EM,
        "leading_em": round(leading_em(meta), 4),
        "name": round(max(NAME_MIN_GAP_PT, NAME_GAP_EM * NAME_SIZE_PT * sp, min_gap_pt(meta, heading)), 3),
        "heading_above": structural("heading_above", heading),
        "heading_below": structural("heading_below", base),
        "title_sub": structural("title_sub", sub),
        "title_body": structural("title_sub", base),
        "sub_body": structural("sub_body", base),
        "headline": structural("sub_body", small, HEAD_EXTRA_EM),
        "contact": structural("contact", small, HEAD_EXTRA_EM),
        "entry": structural("entry", base, ENTRY_EXTRA_EM),
        "bullet": relaxed("bullet_ar" if is_ar else "bullet_en", base),
        "list_item": relaxed("list_item", base),
        "detail": relaxed("list_item", small),
        "skill_group": relaxed("skill_group", base),
        "tech": relaxed("tech", small),
    }


def docx_wrapped_pitch_pt(meta: dict, size_pt: float) -> float:
    """Word's baseline pitch inside a wrapped paragraph: multiple line spacing over the line box."""
    line_spacing = max(1.0, float((meta or {}).get("line_spacing", 1.14)))
    return WORD_LINE_FACTOR * line_spacing * size_pt


def docx_min_space_pt(meta: dict, above_pt: float, below_pt: float, separate: bool = True) -> float:
    """Minimum paragraph spacing (pt) so Word's baseline pitch between two paragraphs clears the rule."""
    want = docx_wrapped_pitch_pt(meta, below_pt) + (ITEM_GAP_EM * below_pt if separate else 0.0)
    have_without_space = docx_wrapped_pitch_pt(meta, below_pt) + TYPE_OVERLAP * (above_pt - below_pt)
    return round(max(0.0, want - have_without_space), 2)
