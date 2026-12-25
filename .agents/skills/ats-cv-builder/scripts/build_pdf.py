#!/usr/bin/env python3
"""Compile a structured CV JSON file into an ATS-pure PDF via Typst.

Layout auto-balance (default on for 1-page CVs): the script measures how far down the page the
content reaches, then turns a single layout "knob" and bisects until the page is balanced.
Turning the knob only changes LAYOUT values (meta.spacing_scale, font_size_pt, margin_mm).
It never adds, repeats, rewrites or inflates content, and it never fails a build: if the content
cannot be balanced it is delivered as-is with a note.

A user who answered "skip" gets a document built from the available information. Missing dates,
providers or other optional facts produce WARNING lines on stderr, never an error exit.
"""

from __future__ import annotations

import argparse
import copy
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = SKILL_DIR / "resources" / "ats-cv.typ"
sys.path.insert(0, str(Path(__file__).resolve().parent))

import cv_spacing  # noqa: E402
from audit_ats import (  # noqa: E402
    FILL_TARGET_HIGH,
    FILL_TARGET_LOW,
    pdf_line_spacing_violations,
    pdf_spacing_rhythm_issues,
    text_area_fill,
)
from cv_checks import collect_content_warnings, structural_errors  # noqa: E402

# The same definition audit_ats.py uses, so a PDF the builder calls balanced passes the audit.
FILL_LOW, FILL_HIGH = FILL_TARGET_LOW, FILL_TARGET_HIGH
# The most the balancer ever fills a page. It is accepted only when the content is too long to
# reach the balanced band even fully tightened.
FILL_MAX = 0.99
LAYOUT_KEYS = ("spacing_scale", "font_size_pt", "margin_mm")

# Bounds come from cv-data.schema.json. The balancer never narrows a value the user chose.
MIN_SCALE, MAX_SCALE = 0.7, 2.0
MIN_TIGHTEN_SCALE = 0.85  # the balancer never squeezes spacing below this multiple of the author's
MIN_FONT, MAX_FONT = 9.5, 12.0
MIN_MARGIN, MAX_MARGIN = 12.0, 22.0
# When loosening, the balancer raises font/margin only up to these, unless the user started higher.
LOOSEN_FONT_MAX, LOOSEN_MARGIN_MAX = 11.5, 20.0
BISECT_STEPS = 6
# Where a balanced page should land: the middle of the band, not one of its edges.
TARGET_FILL = (FILL_TARGET_LOW + FILL_TARGET_HIGH) / 2


def validate_basic_schema(data: dict) -> list[str]:
    """Only malformed JSON stops a build. Missing facts (dates, phone, ...) never do."""
    return structural_errors(data)


def check_font_available(typst_bin: str, font_family: str) -> bool:
    try:
        proc = subprocess.run([typst_bin, "fonts"], capture_output=True, text=True, check=False)
        installed = {line.strip().lower() for line in proc.stdout.splitlines() if line.strip()}
        return font_family.strip().lower() in installed
    except OSError:
        return True


def compile_pdf(typst_bin: str, template: Path, data: dict, out_pdf: Path) -> subprocess.CompletedProcess:
    compact_json = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    # The shared spacing helper resolves every gap (and the rule floor) once for both builders;
    # the Typst template only consumes these values.
    spacing_json = json.dumps(cv_spacing.build_plan(data.get("meta", {}) or {}), separators=(",", ":"))
    cmd = [
        typst_bin, "compile",
        "--input", f"data_json={compact_json}",
        "--input", f"spacing_json={spacing_json}",
        str(template), str(out_pdf),
    ]
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def measure_pdf(pdf: Path) -> tuple[int, float, int] | None:
    """Return (page_count, last-page text-area fill, cramped gaps) or None without PyMuPDF.

    All three come from audit_ats.py, so a layout the balancer calls balanced is one the audit
    passes: one page, clear of the bottom margin, no cramped title/sub-line/heading gap.
    """
    try:
        import fitz  # PyMuPDF
    except ImportError:
        return None
    doc = fitz.open(str(pdf))
    try:
        # "Cramped" includes the line-spacing rule: every consecutive line pair must keep the
        # wrapped-paragraph leading (+ the item gap between separate items). The balancer can never
        # accept a layout that violates it.
        cramped = len(pdf_spacing_rhythm_issues(doc)) + len(pdf_line_spacing_violations(doc))
        return len(doc), text_area_fill(doc[-1])[0], cramped
    finally:
        doc.close()


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def layout_at(base: dict, knob: float) -> dict:
    """Return a copy of `data` laid out at `knob` in [-1, 1]. Negative tightens, positive loosens.

    Only meta.spacing_scale, font_size_pt and margin_mm ever change. Values the user set above the
    balancer's loosen limits are kept as-is and never pushed further.
    """
    data, scale0, font0, margin0 = base["data"], base["scale"], base["font"], base["margin"]
    cand = copy.deepcopy(data)
    meta = cand.setdefault("meta", {})
    if knob < 0:
        # Spacing tightens to 0.85x at most: below that the title/sub-line gaps read as cramped again.
        scale = scale0 * (1.0 + knob * (1.0 - MIN_TIGHTEN_SCALE))
        font = font0 + knob * 1.0
        margin = margin0 + knob * 3.0
    else:
        scale = scale0 * (1.0 + knob * (MAX_SCALE - 1.0))
        font_cap = max(font0, LOOSEN_FONT_MAX)
        margin_cap = max(margin0, LOOSEN_MARGIN_MAX)
        font = font0 + knob * max(0.0, font_cap - font0)
        margin = margin0 + knob * max(0.0, margin_cap - margin0)
    meta["spacing_scale"] = round(_clamp(scale, MIN_SCALE, MAX_SCALE), 3)
    meta["font_size_pt"] = round(_clamp(font, MIN_FONT, MAX_FONT), 2)
    meta["margin_mm"] = round(_clamp(margin, MIN_MARGIN, MAX_MARGIN), 2)
    return cand


def auto_balance(typst_bin: str, template: Path, data: dict) -> tuple[dict, str]:
    """Layout-only search for a balanced page. Returns (final data, human-readable note). Never raises.

    The knob runs from -1 (tightest) to +1 (loosest) and only moves meta.spacing_scale,
    font_size_pt and margin_mm. A layout "fits" when it is on one page and free of cramped gaps.
    A page already 87-95% full is left exactly as authored. Otherwise the knob steps toward the
    band and then bisects toward TARGET_FILL, the middle of the band, so a balanced page is never
    left glued to an edge. If the content is too long or too short to get there, the closest
    fitting layout is delivered with an honest note; content is never added, cut or rewritten.
    """
    meta = data.get("meta") or {}
    base = {
        "data": data,
        "scale": _clamp(float(meta.get("spacing_scale", 1.0)), MIN_SCALE, MAX_SCALE),
        "font": _clamp(float(meta.get("font_size_pt", 10.2)), MIN_FONT, MAX_FONT),
        "margin": _clamp(float(meta.get("margin_mm", 15.0)), MIN_MARGIN, MAX_MARGIN),
    }
    with tempfile.TemporaryDirectory() as tmp:
        tmp_pdf = Path(tmp) / "probe.pdf"

        def probe(knob: float):
            cand = layout_at(base, knob)
            proc = compile_pdf(typst_bin, template, cand, tmp_pdf)
            if proc.returncode != 0:
                return None
            m = measure_pdf(tmp_pdf)
            return (cand, m) if m else None

        def valid(res) -> bool:
            """One page and free of cramped title/sub-line/heading gaps."""
            pages, _fill, cramped = res[1]
            return pages == 1 and cramped == 0

        def in_band(res) -> bool:
            pages, fill, cramped = res[1]
            return pages == 1 and cramped == 0 and FILL_LOW <= fill <= FILL_HIGH

        def reached(res, direction: int) -> bool:
            """True once the knob has passed TARGET_FILL moving in `direction` (+1 loosens)."""
            pages, fill, _cramped = res[1]
            if pages != 1:
                return direction > 0  # overflow is past any fill on the way up; on the way down, not yet there
            return fill >= TARGET_FILL if direction > 0 else fill <= TARGET_FILL

        def closer(res, other) -> bool:
            return abs(res[1][1] - TARGET_FILL) < abs(other[1][1] - TARGET_FILL)

        def describe(res) -> str:
            pages, fill, cramped = res[1]
            text = f"{pages} page(s), fill {fill * 100:.0f}%"
            return text + (f", {cramped} cramped gap(s)" if cramped else "")

        def values(cand: dict) -> str:
            m = cand.get("meta", {})
            return f"[spacing_scale={m.get('spacing_scale')}, font={m.get('font_size_pt')}pt, margin={m.get('margin_mm')}mm]"

        start = probe(0.0)
        if start is None:
            return data, "layout balance skipped (PyMuPDF missing or probe failed)"

        if in_band(start):
            return start[0], f"layout already balanced ({describe(start)})"

        pages, fill, cramped = start[1]
        # A cramped page, or one under the band, needs loosening; an over-full or overflowing page
        # needs tightening.
        direction = 1 if (cramped > 0 or (pages == 1 and fill < FILL_LOW)) else -1
        action = "loosened" if direction > 0 else "tightened"

        # Walk in steps of 0.25 until the knob passes the target, keeping the valid layout closest
        # to it. `near` is the last knob before the target (valid or not); the first knob past it
        # closes a bracket to bisect.
        near = (0.0, start)
        best = (0.0, start) if valid(start) else None
        bracket = None
        for step in (0.25, 0.5, 0.75, 1.0):
            knob = round(direction * step, 3)
            res = probe(knob)
            if res is None:
                break
            if valid(res) and (best is None or closer(res, best[1])):
                best = (knob, res)
            if reached(res, direction):
                bracket = (near, (knob, res))
                break
            near = (knob, res)

        # Bisect inside the bracket toward the target. An invalid midpoint (cramped when
        # tightening, overflowing when loosening) is past the limit, so the search steps back.
        if bracket is not None:
            (low, _res_low), (high, _res_high) = bracket
            for _ in range(BISECT_STEPS):
                mid = round((low + high) / 2.0, 4)
                res = probe(mid)
                if res is None:
                    break
                if valid(res) and (best is None or closer(res, best[1])):
                    best = (mid, res)
                if reached(res, direction):
                    high = mid
                else:
                    low = mid

        if best is None:
            if direction > 0 and start[1][2] > 0:
                return data, (
                    f"spacing still reads as tight even fully loosened ({describe(start)}); "
                    f"prefer Arial, whose line boxes the rhythm limits are measured for. {values(data)}"
                )
            return data, (
                f"could not fit the content on one page by layout alone ({describe(start)}). "
                f"Shorten wording or accept the length. {values(data)}"
            )

        knob, best_res = best
        if in_band(best_res):
            return best_res[0], f"{action} layout to balance the page ({describe(start)} -> {describe(best_res)}) {values(best_res[0])}"
        if knob == 0.0:
            return data, (
                f"page is {describe(start)} and no layout step brings it into the 87-95% band without "
                f"overflowing; it is delivered as authored. {values(data)}"
            )
        if best_res[1][1] > FILL_HIGH:
            if direction < 0 and start[1][0] > 1:
                fitted = "tightened layout to fit one page"
            elif direction < 0:
                fitted = "tightened layout"
            else:
                fitted = "loosened layout"
            return best_res[0], (
                f"{fitted} ({describe(start)} -> {describe(best_res)}), but the page is fuller than ideal "
                f"{values(best_res[0])}. Spacing is held at the shared rule floor; shorten wording if you want "
                f"more clearance at the bottom."
            )
        return best_res[0], (
            f"{action} layout as far as it can go ({describe(start)} -> {describe(best_res)}), but the page is "
            f"still under-filled. Never pad content: accept the whitespace or add only verified facts. {values(best_res[0])}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Build an ATS-pure PDF CV from structured JSON via Typst.")
    parser.add_argument("input_json", type=Path, help="Path to CV JSON file conforming to cv-data.schema.json")
    parser.add_argument("output_pdf", type=Path, help="Output PDF file path")
    parser.add_argument("--template", type=Path, default=TEMPLATE_PATH, help="Typst template (defaults to resources/ats-cv.typ)")
    parser.add_argument("--no-balance", action="store_true", help="Skip layout auto-balance (spacing/font/margin only)")
    parser.add_argument("--update-json", action="store_true", help="Write the balanced layout values back into input_json meta so DOCX matches")
    args = parser.parse_args()

    typst_bin = shutil.which("typst")
    if not typst_bin:
        print("ERROR: 'typst' binary not found in PATH. Install Typst or use build_docx.py.", file=sys.stderr)
        return 2
    if not args.input_json.is_file():
        print(f"ERROR: Input JSON not found: {args.input_json}", file=sys.stderr)
        return 2
    if not args.template.is_file():
        print(f"ERROR: Typst template not found: {args.template}", file=sys.stderr)
        return 2

    try:
        data = json.loads(args.input_json.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"ERROR: Failed to parse JSON ({args.input_json}): {exc}", file=sys.stderr)
        return 2

    errors = validate_basic_schema(data)
    if errors:
        print("ERROR: Schema validation failed:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    # Non-blocking: missing optional facts are reported, then the build continues.
    for warn in collect_content_warnings(data):
        print(f"WARNING: {warn}", file=sys.stderr)

    font_family = str(data.get("meta", {}).get("font_family", "Arial"))
    if not check_font_available(typst_bin, font_family):
        print(
            f"WARNING: Font '{font_family}' was not listed by `typst fonts`. "
            "Typst may fall back to a default font; prefer Arial, Helvetica, Georgia, or Tahoma.",
            file=sys.stderr,
        )

    args.output_pdf.parent.mkdir(parents=True, exist_ok=True)

    meta = data.get("meta") or {}
    want_balance = (not args.no_balance) and meta.get("auto_balance", True) and int(meta.get("target_pages", 1)) == 1
    note = ""
    if want_balance:
        data, note = auto_balance(typst_bin, args.template, data)

    proc = compile_pdf(typst_bin, args.template, data, args.output_pdf)
    if proc.returncode != 0:
        print("ERROR: Typst compilation failed:", file=sys.stderr)
        if proc.stdout:
            print(proc.stdout, file=sys.stderr)
        if proc.stderr:
            print(proc.stderr, file=sys.stderr)
        return proc.returncode
    if proc.stderr.strip():
        print(proc.stderr.strip(), file=sys.stderr)

    if args.update_json and want_balance:
        original = json.loads(args.input_json.read_text(encoding="utf-8"))
        original.setdefault("meta", {}).update({k: data["meta"][k] for k in LAYOUT_KEYS if k in data.get("meta", {})})
        args.input_json.write_text(json.dumps(original, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    size_kb = args.output_pdf.stat().st_size / 1024.0
    print(f"OK: Built ATS PDF -> {args.output_pdf} ({size_kb:.1f} KB)")
    if note:
        print(f"LAYOUT: {note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
