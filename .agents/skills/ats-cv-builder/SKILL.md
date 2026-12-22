---
name: ats-cv-builder
description: >-
  End-to-end system for researching, writing, tailoring, building, and verifying
  ATS-compliant CVs and resumes (PDF and DOCX, English LTR and Arabic RTL). Use
  whenever the user asks to create a CV or resume from scratch, build a Master CV,
  tailor a CV to a job description, rewrite weak bullets, fix formatting/parsing
  issues, or audit an existing CV for Applicant Tracking System (ATS) compatibility.
---

# ATS CV Builder — Complete Engineering & Content Standard

Build CVs that clear automated Applicant Tracking System (ATS) parsing without data loss **and** persuade human recruiters within a 6–10 second scan.

This skill operates on three pillars:
1. **Machine Parseability** — Pure text stream, single-column linear reading order, canonical labels, and clean Unicode tokenization.
2. **Human Persuasion** — Evidence-backed achievements, concise visual hierarchy, zero fluff, and immediate role fit in the top third of page 1.
3. **Precision Tailoring** — One comprehensive Master CV feeding focused, job-aligned variants mapped honestly to target Job Descriptions (JDs).

---

## Reality Check: How Modern ATS Actually Works

Never repeat ATS myths. Communicate and design for how real platforms (Workday, Greenhouse, Lever, iCIMS, SAP SuccessFactors, Oracle Taleo, SmartRecruiters, Ashby) operate:
- **No universal "ATS score" or automatic 80% rejection cutoff exists.** Third-party scanners (Jobscan, Resume Worded, Teal, SkillSyncer) estimate keyword overlap using proprietary heuristics; use them as diagnostics, never as targets to game.
- **What actually filters candidates out:**
  1. **Knockout / screening questions** on the application form (work authorization, location, minimum years, required licenses/degrees).
  2. **Broken parsing** that drops contact details, scrambles employment dates, or fails to index skills—making the candidate invisible to recruiter search.
  3. **Recruiter Boolean & keyword filtering** inside the ATS database (titles, tools, certifications, domain terms).
  4. **The 6–10 second human skim** where recruiters reject vague, bloated, generic, or misaligned CVs.

For deep platform-by-platform parsing internals and regional standards, read [ATS Internals & Parsing Rules](./references/ats-internals-and-parsing-rules.md).

---

## The 12 Non-Negotiable Invariants

Every CV produced under this skill MUST satisfy all 12 rules without exception:

1. **Zero Fabrication & Defensibility Lock** — Never invent metrics, percentages, job titles, dates, employers, skills, or credentials. Every claim and number must be directly verified by the candidate and defensible under interview questioning. If a metric is missing, ask the candidate or write an honest qualitative/scope bullet.
2. **Zero AI-Slop Policy** — Ban hollow clichés (`spearheaded`, `synergized`, `leveraged`, `cutting-edge`, `results-driven`, `passionate`, `dynamic`, `meticulous`, `transformative`, `hardworking individual`). Prefer crisp, concrete, verifiable language.
3. **Single-Column Linear Reading Order** — No two-column layouts, no sidebars, no tables (not even invisible borderless tables for right-aligned dates), no text boxes, no floating frames, no charts, no skill bars, no star ratings, no logos, and no icons replacing text.
4. **Contact Info in Document Body Only** — Never place name, phone, email, or links inside Word Headers or Footers (multiple legacy ATS parsers ignore header/footer XML regions). Display visible URL text (e.g., `linkedin.com/in/handle`) **and** attach the clickable hyperlink.
5. **Canonical Section Headings** — Use standard machine-recognized section names (`PROFESSIONAL SUMMARY`, `PROFESSIONAL EXPERIENCE`, `PROJECTS`, `TECHNICAL SKILLS` / `SKILLS`, `EDUCATION`, `CERTIFICATIONS`, `LANGUAGES`). Never use creative labels (`My Journey`, `Toolbox`, `Who I Am`).
6. **Standardized Dates** — Always use `MMM YYYY – MMM YYYY` or `MMM YYYY – Present` (e.g., `May 2021 – Jun 2022`). Never use year-only (`2021–2022`), seasonal (`Summer 2021`), or ambiguous numeric shorthand (`05/21`).
7. **Clean Tokenization & Unicode Purity** — Disable OpenType ligatures (`fi`, `fl`, `ffi`) in PDF generation so text extraction never breaks words. Put spaces around dashes and separators (`Aleph – Apple Reseller`). Separate skills with commas—never slash-glue tokens (`Python, Linux, Git`, never `Python/Linux/Git`). Use standard ASCII/Unicode bullets (`•`), never dingbats or arrows.
8. **Dynamic Section Ordering by Strength** — Place the strongest proof of fit for the *target role* in the top third of Page 1. Do not blindly put an unrelated degree above high-relevance projects or experience.
9. **Region & Language Awareness** — Match page size, personal data disclosures, and typography to the target market (`A4` for KSA/GCC/EU/UK/APAC; `US Letter` for US/Canada). Follow legal norms on photos and nationality/work authorization. For Arabic CVs, verify logical RTL Unicode extraction.
10. **Single Source of Truth → Dual Format Export** — Author candidate data in structured JSON conforming to [cv-data.schema.json](./resources/cv-data.schema.json), then compile **both** an ATS-pure PDF (via Typst) and a table-free DOCX (via `python-docx`). Never create PDFs via OS "Print to PDF".
11. **Master CV + Focused Track Variants** — Maintain one exhaustive Master CV ([master-cv-template.md](./resources/master-cv-template.md)), then derive dedicated role-specific CVs. Never submit a single unfocused CV mixing unrelated tracks at equal weight.
12. **Mandatory 4-Gate Verification** — Never deliver a CV without passing: (1) Automated audit script (`audit_ats.py`), (2) Raw extracted text reading-order inspection, (3) Visual page-render check (spacing, page fill, zero awkward overflow), and (4) 10-second human scan & truthfulness sign-off.

---

## End-to-End Execution Workflow

Identify which mode the user needs—**Build from Scratch**, **Create Master CV**, **Tailor to a Job Description**, or **Audit & Fix Existing CV**—and run the applicable phases below.

### Phase 1: Intake & Fact Excavation

Before writing a single bullet, collect verified facts.
- If the user provides an existing CV, resume text, LinkedIn profile, or project notes, extract all verified facts first and list **only** what is missing or ambiguous.
- If building from scratch or building a Master CV, use the structured interview in [Intake Questionnaire](./references/intake-questionnaire.md).
- Ask concise, high-leverage follow-up questions to excavate real metrics (quota attainment, daily volume, revenue, ranking, dataset size, latency/throughput gains, accuracy improvements, time saved) **without inventing placeholders as facts**.
- Clarify four routing parameters early (or confirm sensible defaults):
  1. **Target role(s) / Job Description(s)**
  2. **Target region** (`ksa_gcc`, `us_canada`, `eu_uk`, `global`)
  3. **CV language** (`en` or `ar` — match the job posting language)
  4. **Career stage / target length** (1 page vs. 2 pages)

### Phase 2: Job Description Dissection & Keyword Strategy

When tailoring to a specific JD or role family, follow [JD Keyword Tailoring & Scoring](./references/jd-keyword-tailoring-and-scoring.md):
1. Extract from the JD:
   - Exact Target Job Title & Seniority
   - Must-Have Hard Skills & Tools
   - Preferred / Nice-to-Have Skills
   - Domain / Industry Terms & Methodologies
   - Required Credentials, Languages, & Knockout Conditions
2. Map each term against the candidate's verified Master CV into three buckets:
   - **Direct Match** → Keep exact JD phrasing where truthful.
   - **Honest Rephrase** → Candidate did the work under a different label (e.g., "helped buyers pick devices" → "Customer Needs Assessment & Consultative Selling").
   - **Genuine Gap** → Do **not** fabricate. Report gaps transparently to the user so they know what to address via projects, certifications, or cover letter.
3. **Acronym + Full Term Pairing**: Include both forms once naturally for critical terms (e.g., `Large Language Models (LLMs)`, `Natural Language Processing (NLP)`, `Quality Assurance (QA)`, `Key Performance Indicators (KPIs)`).
4. **Natural Distribution**: Weave target keywords organically across Headline, Summary, Experience/Project bullets, and grouped Skills. Never keyword-stuff, never paste JD sentences verbatim, and never use hidden white text.

### Phase 3: Architecture, Length Policy & Section Ordering

#### Page Length Policy
| Candidate Profile | Target Length | Overflow Rule |
| :--- | :--- | :--- |
| 0–5 years experience, students, career switchers | **1 full page** | Never spill 2–8 orphan lines onto page 2; tighten copy/margins cleanly. |
| 5–10+ years experience, senior/lead/manager | **1–2 pages** | If using 2 pages, page 2 must be **at least 65–75% full**. Never leave a sparse trailing page. |
| Academic, research, medical, executive CV | **2+ pages** | Include Publications, Grants, Teaching, Conferences as standard in the discipline. |

#### Dynamic Section Ordering Matrix
Always put the highest-signal evidence first after Contact Information + Summary:

| Candidate Archetype | Recommended Section Order |
| :--- | :--- |
| **Experienced Hire (Matching Field)** | Summary → Professional Experience → Skills → Projects (if relevant) → Education → Certifications → Languages |
| **Career Switcher / Project-Led Technical** | Summary → Technical Skills → Projects → Professional Experience → Education → Certifications → Languages |
| **Sales, Retail & Customer-Facing** | Summary → Professional Experience → Skills → Training / Certifications → Education → Languages |
| **Recent Graduate (Matching Major)** | Summary (optional) → Education → Projects → Experience / Internships → Skills → Certifications → Languages |
| **Biology / Lab / Research** | Summary → Education → Research & Lab Projects → Technical & Lab Skills → Professional Experience → Publications / Certifications → Languages |

> **Critical Rule for Career Switchers:** If the candidate's degree is in a different field from the target role (e.g., a Biology student applying to AI Evaluation or Tech Sales), place **Skills** and **relevant Projects or Experience** *above* **Education**. Putting an unrelated major above relevant proof causes immediate rejection during the 6-second scan.

### Phase 4: Content Engineering

Apply the complete writing playbook in [Content Writing & Action Verbs](./references/content-writing-and-action-verbs.md):

1. **Contact Block** (Top of body, never in header/footer):
   - Full Name (20–24 pt bold)
   - Targeted Professional Headline (aligned to target role, honest to background)
   - `City, Country | +CountryCode Phone | professional@email.com`
   - Clean, clickable URLs: `linkedin.com/in/custom-slug | github.com/username | portfolio.domain`
   - **Region-specific personal fields**:
     - *US / Canada / EU / UK*: Strictly omit photo, date of birth, age, marital status, religion, nationality, national ID, street address, and salary.
     - *KSA / GCC*: Omit national ID, DOB, age, marital status, religion, street address, salary, and photo (unless explicitly requested by employer). Including concise work authorization (e.g., `Saudi National` or `Transferable Iqama`) is acceptable and often beneficial due to Saudization (Nitaqat).
2. **Professional Summary** (40–70 words, 3–4 tight lines, no first-person pronouns `I`/`me`/`my`):
   - Formula: `[Professional Identity + Scope/Years] + [2–3 Core Hard Skills/Domains] + [Top Verified Achievement or Differentiator] + [Value Delivered to Target Role]`.
3. **Professional Experience** (Reverse chronological, 3–6 bullets per role):
   - Consistent header hierarchy on every role:
     - Line 1: **Official Job Title** (left) — `MMM YYYY – MMM YYYY` (right via tab stop / flex, zero tables)
     - Line 2: *Company Name* — City, Country
   - Every bullet uses **Action + Task + Result** (or **XYZ**: Accomplished X, measured by Y, by doing Z).
   - Past tense for past roles; present tense for ongoing responsibilities in current roles.
   - Frame metrics positively with clear denominators (e.g., `"Achieved 100%+ monthly sales target in 12 of 13 months"` instead of `"met targets in all but one month"`).
   - Never start bullets with `Responsible for`, `Helped with`, `Worked on`, `Assisted in`, or `Duties included`.
4. **Projects** (High leverage for technical roles and career switchers):
   - Include: Project Name, Role/Context, Date Range, Live/Repo URL (if public), 3–4 impact/architecture bullets, and a `Technologies:` line.
   - **AI-Assisted & Multi-Agent Project Integrity**: Explicitly reflect the candidate's real ownership—architecture design, prompt/rubric engineering, dataset curation, evaluation, debugging, infrastructure setup, and verification—so every bullet holds up in technical interviews.
5. **Skills** (Grouped, scannable Hard Skills only):
   - Group into 3–5 crisp categories (10–24 relevant hard skills total depending on domain): e.g., `Programming & Systems`, `AI & LLM Evaluation`, `Data & Quality Assurance`, `Sales & Customer Experience`, `Tools & Platforms`.
   - Keep **Soft Skills** *out* of the Skills block unless explicitly required as a keyword; prove communication, leadership, and problem-solving inside Experience/Project bullets.
   - Never use percentage bars (`Python 85%`) or star ratings (`★★★★☆`).
6. **Education**:
   - Exact official degree title, major, official institution name, city/country, and graduation date (`Jun 2024`, `Expected Jun 2027`, or `In Progress`).
   - Include GPA only if strong (e.g., ≥ 3.5/4.0 or ≥ 4.25/5.0) or explicitly requested. Include 3–5 relevant courses only if early-career or directly bridging to the target role.
   - Do not mention academic delays or administrative interruptions on the CV; answer accurately if asked directly on forms or interviews.
7. **Certifications, Languages & Optional Sections**:
   - **Certifications**: Official exact certificate name, issuing organization, completion month/year, and Credential ID / verification URL where available. Distinguish `Certifications` from `Courses` / `Training` honestly.
   - **Languages**: Standard proficiency tiers (`Native`, `Bilingual`, `Fluent`, `Professional Working Proficiency`, `Intermediate`, `Basic`) plus official test scores with dates (`IELTS 7.5, 2025`; `STEP 92, 2025`) if held. Never invent percentages.
   - **Optional Sections** (`Volunteer Experience`, `Awards & Achievements`, `Publications`, `Professional Memberships`): Include only when directly strengthening candidacy and fitting cleanly within the target page budget.

### Phase 5: Typography, Layout & File Specs

| Specification | Standard Value | Notes & Pitfalls |
| :--- | :--- | :--- |
| **Page Size** | `A4` (210 × 297 mm) or `US Letter` (8.5 × 11 in) | `A4` for KSA/GCC/EU/UK/APAC; `US Letter` for US/Canada. |
| **Margins** | `12.7–19 mm` (`0.5–0.75 in`) | Balanced whitespace; never < 12 mm (looks cramped) or > 22 mm (wastes space). |
| **Colors** | Black text (`#111111` / `#000000`) on white (`#FFFFFF`) | Optional subtle dark-gray divider rule (`#444444`); avoid colored boxes or heavy shading. |
| **Fonts (EN)** | `Arial`, `Helvetica`, `Georgia`, `Calibri`, `Times New Roman` | Prefer `Arial` / `Helvetica` / `Georgia` for cross-platform metric stability. Warn: `Aptos` and `Calibri` can reflow on Linux ATS DOCX converters without Microsoft fonts. |
| **Fonts (AR)** | `Arial`, `Tahoma`, `Cairo`, `Tajawal` | Verify clean Unicode extraction and logical RTL order; avoid decorative calligraphic fonts. |
| **Type Scale** | Name: `20–24 pt` · Headings: `11–13 pt` · Body: `10–11 pt` | Never drop body text below `9.5–10 pt`. |
| **Line Spacing** | `1.08–1.15` | Clean readability with subtle paragraph spacing between entries. |
| **File Size** | `< 1 MB` (target `< 250 KB`) | Pure text PDFs/DOCX are typically 20–120 KB. |
| **File Naming** | `FirstName_LastName_TargetRole.pdf` / `.docx` | ASCII letters, underscores/hyphens only. Never `CV.pdf` or `CV_Final_v3.pdf`. |
| **Submission Format** | Follow portal instructions; else **PDF** (modern ATS) or **DOCX** (legacy Taleo/iCIMS/SuccessFactors or Arabic portals) | Always keep BOTH `.pdf` and `.docx` synchronized. **NEVER use "Print to PDF".** |

### Phase 6: Structured Build Pipeline

*(Replace `<skill-dir>` below with the folder containing this `SKILL.md` — e.g., `.agents/skills/ats-cv-builder` in this repo, or `~/.claude/skills/ats-cv-builder`, `~/.codex/skills/ats-cv-builder`, `~/.openclaw/skills/ats-cv-builder`, `.github/skills/ats-cv-builder` when installed elsewhere.)*

1. Author the tailored CV data file as JSON conforming to [cv-data.schema.json](./resources/cv-data.schema.json) (see [sample-cv-ai-track.json](./examples/sample-cv-ai-track.json) for a complete reference).
2. Compile the ATS-pure PDF via Typst (ligatures disabled, clean Unicode, clickable URLs, zero tables):
   ```bash
   python3 <skill-dir>/scripts/build_pdf.py <cv-data.json> <output.pdf>
   ```
3. Build the synchronized ATS-pure DOCX (right-aligned tab stops, zero tables, zero text boxes, zero header/footer contact traps):
   ```bash
   python3 <skill-dir>/scripts/build_docx.py <cv-data.json> <output.docx>
   ```
   *(If `typst` is unavailable in another environment, deliver the `python-docx` `.docx` and instruct the user to export PDF via Word/Google Docs "Save As / Export PDF", never "Print to PDF".)*

### Phase 7: 4-Gate Verification Protocol

No CV is complete until all four gates pass:

1. **Gate 1 — Automated ATS Audit Script** (run on BOTH `.pdf` and `.docx`; pass `--jd <jd.txt>` whenever targeting a specific posting):
   ```bash
   python3 <skill-dir>/scripts/audit_ats.py <output.pdf> --jd <jd.txt> --dump-text
   python3 <skill-dir>/scripts/audit_ats.py <output.docx> --jd <jd.txt>
   ```
   - Fix every `FAIL` (must be `0 FAIL`).
   - Review and resolve every `WARN` (orphan page spill, weak bullet openers, AI-slop terms, inconsistent dates, missing high-priority JD keywords, slash-glued tokens, ligatures, hidden URLs).
2. **Gate 2 — Raw Text Reading-Order Audit**:
   - Inspect the `--dump-text` output line by line. Confirm Name → Contact → Headings → Entries → Bullets appear in exact logical top-to-bottom sequence with zero scrambled columns, missing characters, broken Arabic BiDi text, or glued words.
3. **Gate 3 — Visual Inspection**:
   - Render PDF pages to PNG (`audit_ats.py --render-dir <dir>`) and inspect the rendered image visually. Verify crisp margins, clean alignment, balanced page fill (85–95% on 1-page CVs; ≥ 65% on page 2 of 2-page CVs), no awkward 1-word widows, and zero visual clutter.
4. **Gate 4 — 10-Second Human Scan & Pre-Submission Sign-Off**:
   - Within 10 seconds, a recruiter must clearly answer: *Who is this? What target role do they fit? What is their strongest verified proof? Why shortlist them?*
   - Verify LinkedIn profile dates/titles match the CV, all links resolve (HTTP 200 / public repos), and the candidate can speak confidently to every single line and metric.
   - Remind the candidate to double-check autofilled fields and knockout questions on the employer's ATS portal during submission.

---

## Special & Edge-Case Playbook

- **Employment Gaps**: Never falsify dates. Bridge gaps honestly via active education dates, dated independent/open-source projects (`Jan 2024 – Present`), freelance/consulting work, certifications, or brief neutral context when appropriate.
- **Arabic CVs (RTL)**: Set `"language": "ar", "direction": "rtl"` in JSON. Avoid mixing long English URLs mid-Arabic sentence without clean separators. Always verify extracted Unicode text order via `audit_ats.py --dump-text`, and keep the `.docx` ready for regional portals whose PDF parsers struggle with Arabic glyph streams.
- **Career Pivots**: Use a targeted Headline + Summary that bridges transferable value, elevate `Technical Skills` and `Projects` above unrelated `Education`, and trim unrelated legacy roles to 2–3 high-transferability bullets.

---

## Skill Directory Index

- **References**:
  - [ATS Internals & Parsing Rules](./references/ats-internals-and-parsing-rules.md) — Platform mechanics, parser failure modes, PDF vs. DOCX, Arabic/BiDi, regional rules.
  - [Content Writing & Action Verbs](./references/content-writing-and-action-verbs.md) — XYZ/STAR/ATR formulas, domain action verbs, metrics bank, AI-slop banlist, bullet transformations.
  - [JD Keyword Tailoring & Scoring](./references/jd-keyword-tailoring-and-scoring.md) — JD dissection workflow, acronym pairing, Master CV track system, external tool calibration.
  - [Intake Questionnaire](./references/intake-questionnaire.md) — Complete Master CV discovery & metrics excavation template.
- **Resources & Templates**:
  - [cv-data.schema.json](./resources/cv-data.schema.json) — Canonical JSON schema for single-source CV authoring.
  - [ats-cv.typ](./resources/ats-cv.typ) — Single-column, ligature-free Typst PDF template (EN/AR, A4/Letter).
  - [master-cv-template.md](./resources/master-cv-template.md) — Human-editable Master CV archive template.
- **Executable Scripts**:
  - [build_pdf.py](./scripts/build_pdf.py) — Validates JSON and compiles ATS-pure PDF via Typst.
  - [build_docx.py](./scripts/build_docx.py) — Generates table-free, tab-stop-aligned ATS-pure DOCX via `python-docx`.
  - [audit_ats.py](./scripts/audit_ats.py) — 15-check automated ATS verifier + JD keyword gap analyzer + visual page renderer.
- **Examples**:
  - [sample-cv-ai-track.json](./examples/sample-cv-ai-track.json) — Complete verified example demonstrating schema, phrasing, and formatting.
