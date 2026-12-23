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

1. **Zero Fabrication & Zero Exaggeration Lock** — Never invent metrics, percentages, job titles, dates, employers, skills, or credentials, and **never upgrade or relabel credential types** (e.g., never describe lectures, workshops, or online courses as `"clinical training"`, `"internship"`, `"work experience"`, or `"professional license"`). Every claim and number must be directly verified by the candidate and defensible under interview questioning. If a metric is missing, ask once or write an honest qualitative/scope bullet.
2. **Zero AI-Slop Policy** — Ban hollow clichés (`spearheaded`, `synergized`, `leveraged`, `cutting-edge`, `results-driven`, `passionate`, `dynamic`, `meticulous`, `transformative`, `hardworking individual`). Prefer crisp, concrete, verifiable language.
3. **Single-Column Linear Reading Order** — No two-column layouts, no sidebars, no tables (not even invisible borderless tables for right-aligned dates), no text boxes, no floating frames, no charts, no skill bars, no star ratings, no logos, and no icons replacing text.
4. **Contact Info in Document Body Only** — Never place name, phone, email, or links inside Word Headers or Footers (multiple legacy ATS parsers ignore header/footer XML regions). Display visible URL text (e.g., `linkedin.com/in/handle`) **and** attach the clickable hyperlink.
5. **Canonical Section Headings** — Use standard machine-recognized section names (`PROFESSIONAL SUMMARY`, `PROFESSIONAL EXPERIENCE`, `INTERNSHIPS & PRACTICAL EXPERIENCE` / `CLINICAL EXPERIENCE`, `PROJECTS`, `TECHNICAL SKILLS` / `SKILLS`, `EDUCATION`, `CERTIFICATIONS`, `COURSES & WORKSHOPS`, `LANGUAGES`). Never use creative labels (`My Journey`, `Toolbox`, `Who I Am`) or inflated labels (calling courses `"Clinical Training"`).
6. **Standardized Dates** — Always use `MMM YYYY – MMM YYYY` or `MMM YYYY – Present` (e.g., `May 2021 – Jun 2022`). A known start with no end is `MMM YYYY – Present`; an internship with no dates at all is `In progress`. Never use year-only (`2021–2022`), seasonal (`Summer 2021`), ambiguous numeric shorthand (`05/21`), or elapsed-time wording that goes stale (`six months completed`, `120 hours completed` on an ongoing placement).
7. **Clean Tokenization & Unicode Purity** — Disable OpenType ligatures (`fi`, `fl`, `ffi`) in PDF generation so text extraction never breaks words. Put spaces around dashes and separators (`Aleph – Apple Reseller`). Separate skills with commas—never slash-glue tokens (`Python, Linux, Git`, never `Python/Linux/Git`). Use standard ASCII/Unicode bullets (`•`), never dingbats or arrows.
8. **Dynamic Section Ordering by Strength** — Place the strongest proof of fit for the *target role* in the top third of Page 1. Do not blindly put an unrelated degree above high-relevance projects or experience.
9. **Region & Language Awareness** — Match page size, personal data disclosures, and typography to the target market (`A4` for KSA/GCC/EU/UK/APAC; `US Letter` for US/Canada). Follow legal norms on photos and nationality/work authorization. For Arabic CVs, verify logical RTL Unicode extraction.
10. **Single Source of Truth → Dual Format Export** — Author candidate data in structured JSON conforming to [cv-data.schema.json](./resources/cv-data.schema.json), then compile **both** an ATS-pure PDF (via Typst) and a table-free DOCX (via `python-docx`). Never create PDFs via OS "Print to PDF".
11. **Master CV + Focused Track Variants** — Maintain one exhaustive Master CV ([master-cv-template.md](./resources/master-cv-template.md)), then derive dedicated role-specific CVs. Never submit a single unfocused CV mixing unrelated tracks at equal weight.
12. **Mandatory 4-Gate Verification (Hard Pre-Delivery Blocker)** — Never deliver a CV without passing: (1) Automated audit script (`audit_ats.py`), (2) Raw extracted text reading-order inspection, (3) **Visual PNG page-render inspection** (`audit_ats.py --render-dir` + inspecting every rendered page image for spacing under the name, heading clearance, density, and page balance), and (4) 10-second human scan & truthfulness sign-off. Solve page-fill issues with **spacing, margins, and font size only**—never by adding, repeating, or inflating content. The PDF auto-balancer does exactly this: it turns only `meta.spacing_scale`, `font_size_pt` and `margin_mm` until the page sits in the 87–95% fill band (target ~91%), or reports that layout alone cannot get there. Gate 3 also checks the spacing rules in the checklist below before delivery.

---

## End-to-End Execution Workflow

Identify which mode the user needs—**Build from Scratch**, **Create Master CV**, **Tailor to a Job Description**, or **Audit & Fix Existing CV**—and run the applicable phases below.

### Phase 1: Intake, Target Confirmation & Fact Excavation (Hard Stop Gate)

Before writing a single bullet or compiling any file, collect verified facts.
- If the user provides an existing CV, resume text, LinkedIn profile, or project notes, extract all verified facts first and list **only** what is missing or ambiguous.
- If building from scratch or building a Master CV, use the structured interview in [Intake Questionnaire](./references/intake-questionnaire.md).
- **Hard Stop Gate — Ask Before Writing:** Do **not** draft or build yet if any of these essentials are missing:
  1. **Target Type & Goal**: Is this CV for a **Job**, an **Internship / Clinical Rotation**, or a **Course / Program Admission**? Plus the specific target title/program or posting (if any).
  2. **Graduation Status & Dates** (critical for students/recent grads): Has the candidate graduated? Exact graduation date, `Expected MMM YYYY`, or `In Progress`.
  3. **Internships / Practical / Clinical Experience**: Explicitly ask whether the candidate has any internships, clinical rotations, hospital/lab practicums, or co-op placements (organization, department/ward, dates, supervised tasks).
  4. **Course & Certification Metadata**: Provider/issuer and date (`MMM YYYY`) for every listed course or certification.
  5. **Routing & Contact Essentials**: Target region (`ksa_gcc`, `us_canada`, `eu_uk`, `global`), CV language (`en` or `ar`), and missing contact fields.
- Ask all missing items in **one concise, grouped batch** of questions and wait for the user's reply.
- **`"skip"` Override (No Blocking):** If the user replies `"skip"` (or asks to proceed with what was already given), build immediately using **only** the verified information provided—do **not** block, do **not** ask again, and do **not** invent missing details (omit unknown optional fields cleanly).
- **Skipped or missing facts never block a build.** The builders stop only on malformed JSON; a missing phone, location, graduation date, provider/issuer or internship date prints a `WARNING` line and the document is built without it. Date-less internships render as `In progress`; a known start with no end renders as `Start – Present`. If the audit then reports a `FAIL` caused only by a skipped fact (e.g. `No phone number found`), report it once at delivery—never re-ask or fill it in.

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
| Candidate Profile | Target Length | Overflow & Page-Fill Rule |
| :--- | :--- | :--- |
| 0–5 years experience, students, career switchers | **1 page** | Never spill 2–8 orphan lines onto page 2. Adjust **spacing, margins, and font size only**—never add filler or inflate content to fill space. |
| 5–10+ years experience, senior/lead/manager | **1–2 pages** | If using 2 pages, balance layout via typography/spacing rather than padding. Never leave a sparse trailing page; tighten to 1 page if content naturally fits. |
| Academic, research, medical, executive CV | **2+ pages** | Include Publications, Grants, Teaching, Conferences as standard in the discipline. |

#### Dynamic Section Ordering Matrix
Always put the highest-signal evidence first after Contact Information + Summary:

| Candidate Archetype | Recommended Section Order |
| :--- | :--- |
| **Experienced Hire (Matching Field)** | Summary → Professional Experience → Skills → Projects (if relevant) → Education → Certifications → Languages |
| **Student / Healthcare / Internship Applicant** | Summary → Education (with Expected/In Progress status) → Internships / Clinical Experience → Courses & Certifications → Skills → Languages |
| **Career Switcher / Project-Led Technical** | Summary → Technical Skills → Projects → Professional Experience → Education → Certifications → Languages |
| **Sales, Retail & Customer-Facing** | Summary → Professional Experience → Skills → Training / Certifications → Education → Languages |
| **Recent Graduate (Matching Major)** | Summary (optional) → Education → Internships / Projects → Experience → Skills → Certifications & Courses → Languages |
| **Biology / Lab / Research** | Summary → Education → Research & Lab Projects → Technical & Lab Skills → Professional Experience → Publications / Certifications → Languages |

> **Critical Rule for Career Switchers:** If the candidate's degree is in a different field from the target role (e.g., a Biology student applying to AI Evaluation or Tech Sales), place **Skills** and **relevant Projects or Experience** *above* **Education**. Putting an unrelated major above relevant proof causes immediate rejection during the 6-second scan.

### Phase 4: Content Engineering

Apply the complete writing playbook in [Content Writing & Action Verbs](./references/content-writing-and-action-verbs.md):

1. **Contact Block** (Top of body, never in header/footer):
   - Full Name (20–24 pt bold)
   - Specific, Honest Headline: State the actual role or student status clearly (e.g., `B.S. Nursing Student`, `Final-Year Nursing Student`, `Nursing Intern`, `Arabic AI Evaluation Specialist`). **Ban vague filler titles** such as `* Candidate`, `Job Seeker`, `Aspiring Professional`, or `Enthusiast`.
   - `City, Country | +CountryCode Phone | professional@email.com`
   - Clean, clickable URLs: `linkedin.com/in/custom-slug | github.com/username | portfolio.domain`
   - **Region-specific personal fields**:
     - *US / Canada / EU / UK*: Strictly omit photo, date of birth, age, marital status, religion, nationality, national ID, street address, and salary.
     - *KSA / GCC*: Omit national ID, DOB, age, marital status, religion, street address, salary, and photo (unless explicitly requested by employer). Including concise work authorization (e.g., `Saudi National` or `Transferable Iqama`) is acceptable and often beneficial due to Saudization (Nitaqat).
2. **Zero Cross-Section Repetition Rule**:
   - Assign each section a distinct job so ideas are never echoed across Summary, Skills, and Courses/Training:
     - **Summary** (35–65 words, 2–3 tight lines, no `I`/`me`/`my`) = professional/student identity, scope, and specific target goal (job, internship, or program).
     - **Experience / Internships & Practical Experience** = concrete actions, environments (hospital/ward/lab/company), and verified outcomes.
     - **Skills** = compact grouped noun index of hard skills/tools (no full sentences).
     - **Courses & Workshops** = exact course title, provider, and date only—do **not** pad courses with repetitive skill paragraphs or rename them `"clinical training"`.
   - **Wording checks (`cv_checks.py` / `audit_ats.py`):** no filler phrases in the summary (`highly motivated`, `passionate about`, `eager to`); say a status label or headline once (not repeated in the summary and again in a section); the summary must not restate course/certification names that already have their own section; no elapsed-time wording that goes stale (`six months into…`, `six months completed`, `completed 120 hours`). These are reported as `WARNING`/audit `WARN`, never as build errors.
   - **List sections** (Certifications, Courses & Workshops, Awards, Publications, Memberships) render every entry as a **regular-weight bulleted line** (never bold item names, never date-aligned rows); URLs, credential IDs and other details sit on an indented line under their bullet.
3. **Professional Experience & Internships / Practical Experience** (Reverse chronological, 3–6 bullets per entry):
   - Use `experience` for formal jobs and `internships` for internships, clinical rotations, hospital/lab practicums, and co-op placements (never hide real internships inside Education or inflate classroom courses into clinical experience).
   - Consistent header hierarchy on every entry:
     - Line 1: **Official Title / Rotation Role** (left) — `MMM YYYY – MMM YYYY` (right via tab stop / flex, zero tables)
     - Line 2: *Organization / Hospital (Department)* — City, Country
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
   - Exact official degree title, major, official institution name, city/country, and **explicit graduation status/date** (`Jun 2024`, `Expected Jun 2027`, or `In Progress` — never leave Education undated so recruiters immediately know whether the candidate has graduated).
   - Include GPA only if strong (e.g., ≥ 3.5/4.0 or ≥ 4.25/5.0) or explicitly requested. Include 3–5 relevant courses only if early-career or directly bridging to the target role.
   - Do not mention academic delays or administrative interruptions on the CV; answer accurately if asked directly on forms or interviews.
7. **Certifications, Courses, Languages & Optional Sections**:
   - **Certifications (`certifications`)**: Official exact certificate/license name, issuing organization, completion month/year (`MMM YYYY`), and Credential ID / verification URL where available.
   - **Courses & Workshops (`courses`)**: Separate from formal certifications and clinical/practical experience. Always include **course title, provider/institution, and date (`MMM YYYY`)** (ask if missing; if the user says `"skip"`, list only what was provided without inventing a provider or date). Never relabel courses as `"clinical training"`.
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
| **List Style** | Regular-weight bulleted lines | Certifications, courses, awards, publications and memberships use `•` bullets, never bold rows or tables. |
| **Vertical Rhythm** | One shared rule, both formats | Every pair of consecutive lines (header, bullets, detail lines, skills, lists) keeps a baseline-to-baseline distance of at least the wrapped-paragraph leading at its font size; separate items add a small gap. `scripts/cv_spacing.py` is the only place the rule lives: `build_pdf.py` passes its plan to the Typst template and `build_docx.py` imports it; `auto_balance` never goes below it. `audit_ats.py` measures every line pair in the rendered PDF and FAILs on any violation. A gap introduces the element after it; no section leaves a trailing gap. Sizes use whole half-points (name 20, headings ≥11, sub-line ≤10, dates/small ≤9.5). |
| **File Size** | `< 1 MB` (target `< 250 KB`) | Pure text PDFs/DOCX are typically 20–120 KB. |
| **File Naming** | `FirstName_LastName_TargetRole.pdf` / `.docx` | ASCII letters, underscores/hyphens only. Never `CV.pdf` or `CV_Final_v3.pdf`. |
| **Submission Format** | Follow portal instructions; else **PDF** (modern ATS) or **DOCX** (legacy Taleo/iCIMS/SuccessFactors or Arabic portals) | Always keep BOTH `.pdf` and `.docx` synchronized. **NEVER use "Print to PDF".** |

### Phase 6: Structured Build Pipeline

*(Replace `<skill-dir>` below with the folder containing this `SKILL.md` — e.g., `.agents/skills/ats-cv-builder` in this repo, or `~/.claude/skills/ats-cv-builder`, `~/.codex/skills/ats-cv-builder`, `~/.openclaw/skills/ats-cv-builder`, `.github/skills/ats-cv-builder` when installed elsewhere.)*

1. Author the tailored CV data file as JSON conforming to [cv-data.schema.json](./resources/cv-data.schema.json) (see [sample-cv-ai-track.json](./examples/sample-cv-ai-track.json) for a complete reference).
2. Compile the ATS-pure PDF via Typst (ligatures disabled, clean Unicode, clickable URLs, zero tables). The balancer tweaks **only** `meta.spacing_scale`, `font_size_pt` and `margin_mm` to land in the 87–95% fill band; pass `--update-json` to write those layout values back so the DOCX matches, or `--no-balance` to keep the authored meta exactly:
   ```bash
   python3 <skill-dir>/scripts/build_pdf.py <cv-data.json> <output.pdf> --update-json
   ```
3. Build the synchronized ATS-pure DOCX (right-aligned tab stops, zero tables, zero text boxes, zero header/footer contact traps, leading-gap rhythm identical to the PDF):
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
   - Fix every `FAIL` (must be `0 FAIL`). The one exception: a `FAIL` caused only by a fact the user chose to skip (e.g. no phone number) is reported once at delivery—never re-ask for it or invent it.
   - Review and resolve every `WARN` (orphan page spill, weak bullet openers, AI-slop terms, filler phrases, repeated status labels/headline, stale elapsed-time wording, a summary that restates course/cert names, list entries that are bold or unbulleted, cramped rhythm, inconsistent dates, missing high-priority JD keywords, slash-glued tokens, ligatures, hidden URLs).
2. **Gate 2 — Raw Text Reading-Order Audit**:
   - Inspect the `--dump-text` output line by line. Confirm Name → Contact → Headings → Entries → Bullets appear in exact logical top-to-bottom sequence with zero scrambled columns, missing characters, broken Arabic BiDi text, or glued words.
3. **Gate 3 — Mandatory Visual Inspection (Hard Pre-Delivery Gate)**:
   - Render every PDF page to PNG (`python3 <skill-dir>/scripts/audit_ats.py <output.pdf> --render-dir <tmp-dir>`) and **visually open and inspect every PNG image** before delivering the CV to the user.
   - Check every rendered page against this checklist and fix anything that fails before delivery: (1) consistent spacing gaps in the header, Education and Internship blocks—the employer/institution line is never tight under its title, and the first bullet sits the same distance under the employer line everywhere; (2) the space before every section heading is the same regardless of what precedes it; (3) list sections are regular-weight bulleted lines; (4) no filler, no repeated status labels, no stale elapsed-time wording; (5) zero text collisions, clean margins, zero awkward 1-word widows; (6) balanced page fill (bottom whitespace matches the 87–95% band) with no unbalanced empty space.
   - **Page-Fill Rule:** Adjust spacing, margins, or font size (`10–11.5 pt`) ONLY to balance page fill—**never** add filler text, repeat skills across sections, or inflate descriptions to fill white space. If the page is still under-filled after layout adjustments, leave the whitespace or add only verified facts; never pad.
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
  - [build_pdf.py](./scripts/build_pdf.py) — Validates JSON and compiles ATS-pure PDF via Typst; layout-only auto-balance (`--update-json` writes the balanced layout meta back, `--no-balance` keeps authored meta).
  - [build_docx.py](./scripts/build_docx.py) — Generates table-free, tab-stop-aligned ATS-pure DOCX via `python-docx`.
  - [audit_ats.py](./scripts/audit_ats.py) — 15-check automated ATS verifier + JD keyword gap analyzer + visual page renderer.
  - [cv_checks.py](./scripts/cv_checks.py) — Non-blocking content checks (missing facts, filler, stale wording, repeated labels, restated summary); shared by both builders and the audit.
  - [cv_spacing.py](./scripts/cv_spacing.py) — Shared vertical-spacing helper (wrapped-leading rule, item gap, plan values) used by the Typst template, the DOCX builder and the audit.
- **Tests**:
  - [test_cv_builder.py](./tests/test_cv_builder.py) — Fictional-fixture regression tests (`python3 -m unittest discover -s tests -v` from the skill directory); includes the nursing-intern skipped-facts and bad-wording fixtures in `tests/fixtures/`.
- **Examples**:
  - [sample-cv-ai-track.json](./examples/sample-cv-ai-track.json) — Complete verified example demonstrating schema, phrasing, and formatting.
