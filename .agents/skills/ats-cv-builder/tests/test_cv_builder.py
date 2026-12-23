#!/usr/bin/env python3
"""Regression tests for the ats-cv-builder builders and checks.

Run from the skill directory:
    python3 -m unittest discover -s tests -v

Every fixture is fictional (names, organisations, domains, phone numbers). No network, no
jsonschema, no pytest; PDF tests are skipped when the `typst` binary is not installed.
"""

from __future__ import annotations

import copy
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR / "scripts"))

import audit_ats  # noqa: E402
import build_docx  # noqa: E402
import build_pdf  # noqa: E402
import cv_checks  # noqa: E402

TYPST = shutil.which("typst")
EXAMPLES = SKILL_DIR / "examples"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
SAMPLE_EN = EXAMPLES / "sample-cv-ai-track.json"
CLEAN = FIXTURES / "nursing-intern-skipped-facts.json"
BAD = FIXTURES / "nursing-intern-bad-wording.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def has_fitz() -> bool:
    try:
        import fitz  # noqa: F401
        return True
    except ImportError:
        return False


def docx_text(path: Path) -> str:
    import docx

    return "\n".join(p.text for p in docx.Document(str(path)).paragraphs)


class NursingInternRegressionTests(unittest.TestCase):
    """The failed nursing-intern run: skipped facts and missing dates must not block the build,
    ongoing entries must use date-range wording, and the layout must stay uncramped."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_skip_builds_without_blocking(self):
        data = load(CLEAN)
        self.assertEqual(cv_checks.structural_errors(data), [])
        warnings = cv_checks.collect_content_warnings(data)
        self.assertTrue(any("phone" in w for w in warnings))
        self.assertTrue(any("no dates" in w for w in warnings))

        out_docx = self.dir / "clean.docx"
        build_docx.build_docx(data, out_docx)
        docx_body = docx_text(out_docx)
        self.assertIn("In progress", docx_body)
        self.assertIn("Jun 2025 – Present", docx_body)
        self.assertIn("Jan 2025 – May 2025", docx_body)
        self.assertNotIn("six months", docx_body.lower())

        if TYPST and has_fitz():
            import fitz

            pdf = self.dir / "clean.pdf"
            proc = build_pdf.compile_pdf(TYPST, build_pdf.TEMPLATE_PATH, data, pdf)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            doc = fitz.open(str(pdf))
            body = doc[0].get_text()
            self.assertIn("In progress", body)
            self.assertIn("Jun 2025 – Present", body)
            self.assertNotIn("six months", body.lower())
            self.assertEqual(audit_ats.pdf_spacing_rhythm_issues(doc), [])
            doc.close()

    def test_bad_wording_is_flagged(self):
        warnings = cv_checks.collect_content_warnings(load(BAD))
        joined = " | ".join(warnings)
        self.assertIn("filler", joined)
        self.assertIn("stale wording", joined)
        self.assertIn("Repeated label", joined)
        self.assertIn("restates", joined)
        # the clean fixture must trigger none of the wording checks
        clean = " | ".join(cv_checks.collect_content_warnings(load(CLEAN)))
        for phrase in ("filler", "stale wording", "Repeated label", "restates"):
            self.assertNotIn(phrase, clean)

    @unittest.skipUnless(TYPST and has_fitz(), "typst or PyMuPDF not installed")
    def test_pdf_heading_gaps_are_uniform(self):
        import fitz

        data = load(SAMPLE_EN)
        pdf = self.dir / "en.pdf"
        proc = build_pdf.compile_pdf(TYPST, build_pdf.TEMPLATE_PATH, data, pdf)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        doc = fitz.open(str(pdf))
        rows = audit_ats.page_rows(doc[0])
        kinds = audit_ats.classify_rows(rows)
        gaps = [rows[i]["top"] - rows[i - 1]["bottom"] for i in range(1, len(rows)) if kinds[i] == "heading"]
        self.assertEqual(audit_ats.pdf_spacing_rhythm_issues(doc), [])
        doc.close()
        self.assertGreaterEqual(len(gaps), 5)
        self.assertLess(max(gaps) - min(gaps), 1.0, gaps)


class LayoutAndParityTests(unittest.TestCase):
    @unittest.skipUnless(TYPST and has_fitz(), "typst or PyMuPDF not installed")
    def test_auto_balance_changes_layout_meta_only(self):
        before = load(SAMPLE_EN)
        after, note = build_pdf.auto_balance(TYPST, build_pdf.TEMPLATE_PATH, before)
        self.assertIn("1 page(s)", note)
        layout = set(build_pdf.LAYOUT_KEYS)
        a, b = copy.deepcopy(after), copy.deepcopy(before)
        for d in (a, b):
            for key in layout:
                d["meta"].pop(key, None)
        self.assertEqual(a, b)

    def test_docx_spacing_matches_template_and_is_uncramped(self):
        typ = (SKILL_DIR / "resources" / "ats-cv.typ").read_text(encoding="utf-8")
        tokens = {m.group(1).replace("-", "_"): float(m.group(2)) for m in re.finditer(r"#let t-([a-z-]+) = ([0-9.]+)", typ)}
        self.assertTrue(tokens)
        for name, value in tokens.items():
            self.assertEqual(build_docx.SPACING_TOKENS[name], value, name)
        self.assertIn("gap(%.2f)" % build_docx.SPACING_TOKENS["heading_above"], typ)
        self.assertIn("gap(%.2f)" % build_docx.SPACING_TOKENS["heading_below"], typ)
        self.assertIn("%.2f * base-size" % build_docx.ENTRY_EXTRA_EM, typ)
        self.assertIn("%.2f * base-size" % build_docx.HEAD_EXTRA_EM, typ)

        import docx

        with tempfile.TemporaryDirectory() as tmp:
            for src in (SAMPLE_EN, CLEAN, BAD):
                out = Path(tmp) / (src.stem + ".docx")
                build_docx.build_docx(load(src), out)
                paras = list(docx.Document(str(out)).paragraphs)
                self.assertEqual(audit_ats.docx_spacing_rhythm_issues(paras), [])
                heading_gaps = set()
                for cur in paras:
                    is_heading = audit_ats._para_is_bold(cur) and audit_ats._para_border_room(cur) > 0
                    if is_heading:
                        heading_gaps.add(round(cur.paragraph_format.space_before.pt, 2))
                    else:
                        self.assertEqual(cur.paragraph_format.space_after.pt, 0.0, cur.text[:40])
                self.assertEqual(len(heading_gaps), 1, heading_gaps)

    def test_audit_flags_missing_entry_gap(self):
        rows = [
            {"text": "PROJECTS", "bold": True, "has_bold": True, "gap": 8.0},
            {"text": "First Project   Jan 2025 – Present", "bold": False, "has_bold": True, "gap": 4.1},
            {"text": "Technologies: Python, Git", "bold": False, "has_bold": True, "gap": 4.1},
            {"text": "LocalNode — Inference Server   Aug 2024 – Present", "bold": False, "has_bold": True, "gap": 8.0},
        ]
        issues = audit_ats.rhythm_issues(rows)
        self.assertTrue(any("previous entry" in i for i in issues), issues)


if __name__ == "__main__":
    unittest.main()
