# GitHub Copilot Instructions — ATS-CVs

When working on CVs, resumes, Job Description tailoring, or ATS audits in this workspace:

- Follow `.agents/skills/ats-cv-builder/SKILL.md` (12 non-negotiable invariants and 7-phase workflow).
- Validate structured CV JSON against `.agents/skills/ats-cv-builder/resources/cv-data.schema.json`.
- Build PDF via `.agents/skills/ats-cv-builder/scripts/build_pdf.py` (Typst, single-column, Latin ligatures disabled, Arabic RTL supported).
- Build DOCX via `.agents/skills/ats-cv-builder/scripts/build_docx.py` (zero tables, tab-stop alignment, empty headers/footers).
- Always run `.agents/skills/ats-cv-builder/scripts/audit_ats.py` on generated outputs and require `0 FAIL` before finalizing.
- Never fabricate metrics, credentials, or experience; report genuine JD gaps transparently.
