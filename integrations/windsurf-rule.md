# ATS CV Builder Rule (Windsurf / Cline / Roo Code)

Activate whenever the user asks to create, tailor, rewrite, build, or audit a CV or resume (English LTR or Arabic RTL).

1. Load `.agents/skills/ats-cv-builder/SKILL.md` and follow all 12 invariants and the 7-phase workflow.
2. Enforce strict truthfulness (never fabricate metrics, dates, titles, or skills) and zero AI-slop clichés.
3. Keep all layouts single-column, table-free, and header/footer-free with standardized `MMM YYYY – MMM YYYY` dates and comma-separated skills.
4. Store candidate data as JSON matching `.agents/skills/ats-cv-builder/resources/cv-data.schema.json`, build synchronized outputs via `scripts/build_pdf.py` and `scripts/build_docx.py`, and verify with `scripts/audit_ats.py` (`0 FAIL` required).
