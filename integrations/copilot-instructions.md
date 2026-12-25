# GitHub Copilot Instructions — ATS-CVs

When working on CVs, resumes, Job Description tailoring, or ATS audits in this workspace (using the skill installed under `.github/skills/ats-cv-builder` or `.agents/skills/ats-cv-builder`):

- Follow `<skill-dir>/SKILL.md` (12 non-negotiable invariants and 7-phase workflow).
- Validate structured CV JSON against `<skill-dir>/resources/cv-data.schema.json`.
- Build PDF via `<skill-dir>/scripts/build_pdf.py` (Typst, single-column, Latin ligatures disabled, Arabic RTL supported).
- Build DOCX via `<skill-dir>/scripts/build_docx.py` (zero tables, tab-stop alignment, empty headers/footers).
- Always run `<skill-dir>/scripts/audit_ats.py` on generated outputs and require `0 FAIL` before finalizing.
- Never fabricate metrics, credentials, or experience; report genuine JD gaps transparently.
