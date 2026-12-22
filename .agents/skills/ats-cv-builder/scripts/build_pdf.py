#!/usr/bin/env python3
"""Compile a structured CV JSON file into an ATS-pure PDF via Typst."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = SKILL_DIR / "resources" / "ats-cv.typ"


def validate_basic_schema(data: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["Root JSON value must be an object."]
    meta = data.get("meta")
    contact = data.get("contact")
    if not isinstance(meta, dict):
        errors.append("Missing required object: 'meta'.")
    if not isinstance(contact, dict):
        errors.append("Missing required object: 'contact'.")
    else:
        for req in ("full_name", "location", "phone", "email"):
            if not str(contact.get(req, "")).strip():
                errors.append(f"Missing required contact field: 'contact.{req}'.")
    if isinstance(meta, dict):
        lang = meta.get("language", "en")
        if lang not in ("en", "ar"):
            errors.append(f"Unsupported meta.language '{lang}' (expected 'en' or 'ar').")
        page_size = meta.get("page_size", "a4")
        if page_size not in ("a4", "letter"):
            errors.append(f"Unsupported meta.page_size '{page_size}' (expected 'a4' or 'letter').")
    return errors


def collect_content_warnings(data: dict) -> list[str]:
    warnings: list[str] = []
    headline = str(data.get("contact", {}).get("headline", "")).strip().lower()
    if headline and any(tok in headline for tok in ("candidate", "job seeker", "aspiring")):
        warnings.append(f"Vague headline '{data['contact']['headline']}': use concrete role or student status (e.g., 'B.S. Nursing Student').")
    for idx, edu in enumerate(data.get("education", []), start=1):
        if not str(edu.get("graduation_date", "")).strip():
            warnings.append(f"education[{idx}] ('{edu.get('degree', '')}') is missing 'graduation_date' (e.g., 'Expected Jun 2027' or 'In Progress').")
    for idx, cert in enumerate(data.get("certifications", []), start=1):
        if not str(cert.get("issuer", "")).strip() or not str(cert.get("date", "")).strip():
            warnings.append(f"certifications[{idx}] ('{cert.get('name', '')}') is missing issuer or date.")
    for idx, course in enumerate(data.get("courses", []), start=1):
        if not str(course.get("provider", "")).strip() or not str(course.get("date", "")).strip():
            warnings.append(f"courses[{idx}] ('{course.get('name', '')}') is missing provider or date.")
    return warnings


def check_font_available(typst_bin: str, font_family: str) -> bool:
    try:
        proc = subprocess.run(
            [typst_bin, "fonts"],
            capture_output=True,
            text=True,
            check=False,
        )
        installed = {line.strip().lower() for line in proc.stdout.splitlines() if line.strip()}
        return font_family.strip().lower() in installed
    except OSError:
        return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Build an ATS-pure PDF CV from structured JSON via Typst.")
    parser.add_argument("input_json", type=Path, help="Path to CV JSON file conforming to cv-data.schema.json")
    parser.add_argument("output_pdf", type=Path, help="Output PDF file path")
    parser.add_argument(
        "--template",
        type=Path,
        default=TEMPLATE_PATH,
        help="Path to Typst template (defaults to resources/ats-cv.typ)",
    )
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
        raw_text = args.input_json.read_text(encoding="utf-8")
        data = json.loads(raw_text)
    except Exception as exc:
        print(f"ERROR: Failed to parse JSON ({args.input_json}): {exc}", file=sys.stderr)
        return 2

    errors = validate_basic_schema(data)
    if errors:
        print("ERROR: Schema validation failed:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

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
    compact_json = json.dumps(data, ensure_ascii=False, separators=(",", ":"))

    cmd = [
        typst_bin,
        "compile",
        "--input",
        f"data_json={compact_json}",
        str(args.template),
        str(args.output_pdf),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        print("ERROR: Typst compilation failed:", file=sys.stderr)
        if proc.stdout:
            print(proc.stdout, file=sys.stderr)
        if proc.stderr:
            print(proc.stderr, file=sys.stderr)
        return proc.returncode

    if proc.stderr.strip():
        print(proc.stderr.strip(), file=sys.stderr)

    size_kb = args.output_pdf.stat().st_size / 1024.0
    print(f"OK: Built ATS PDF -> {args.output_pdf} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
