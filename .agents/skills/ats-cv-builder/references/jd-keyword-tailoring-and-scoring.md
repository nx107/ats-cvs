# Job Description Keyword Tailoring & Master CV Strategy

Tailoring is the difference between a CV that gets ignored in a 500-applicant pool and one that lands on the hiring manager's shortlist. Follow this systematic workflow in Phase 2.

---

## 1. The Master CV Architecture

Never edit a single CV over and over until old achievements disappear. Maintain a two-tier system:

1. **Master CV (`master-cv.md` or `master-cv.json`)** — Private, unlimited length (3–10 pages). Stores every role, every bullet variation, every metric, every project, every skill, every course/certification, every verification link, and every research/volunteer item.
2. **Track-Specific Base CVs (2–4 focused variants)** — Clean 1-page (or 2-page for senior) templates tailored to distinct career tracks (e.g., *Technology Sales CV*, *AI & LLM Evaluation CV*, *Biology & Lab Research CV*, *Operations & Business CV*).
3. **Per-Application Tailored CV** — A quick 10–15 minute specialization of the closest Track Base CV aligned to a specific Job Description (JD).

**Golden Rule:** Never combine unrelated tracks at equal weight in one CV. A Biology + Sales + Game Dev + AI + Marketing hybrid CV signals lack of focus to every single hiring manager.

---

## 2. 5-Step JD Dissection Workflow

When given a Job Description, dissect it systematically before touching CV prose:

### Step 1 — Extract & Classify JD Signals
Parse the JD into five explicit buckets:
1. **Exact Target Title & Level** (e.g., `Apple Specialist`, `Arabic AI Data Evaluator`, `Junior Operations Analyst`).
2. **Must-Have Requirements** (skills, tools, degrees, or experience appearing under "Required", "Minimum Qualifications", or repeated 2+ times).
3. **Preferred / Nice-to-Have Requirements** (differentiators under "Preferred" or "Bonus").
4. **Tools, Platforms & Methodologies** (e.g., `Python`, `Linux`, `Git`, `CRM`, `ROCm`, `Excel`, `Agile`, `Consultative Selling`).
5. **Knockout / Eligibility Constraints** (location/relocation, language fluency, work authorization, shifts/on-site, required license).

### Step 2 — Build a Truthful Gap Matrix
Compare every extracted JD term against the candidate's verified Master CV:

| JD Term | Priority | Candidate Status | Action |
| :--- | :--- | :--- | :--- |
| `Customer Needs Assessment` | Must-Have | Direct experience (Aleph retail) | **Direct Match** → Use exact phrase in Summary, Experience, Skills. |
| `Consultative Selling` | Must-Have | Done in practice ("recommended devices based on usage") | **Honest Rephrase** → Upgrade wording to exact JD term. |
| `Salesforce CRM` | Preferred | Never used | **Genuine Gap** → Do NOT add to CV. Report transparently to candidate. |

### Step 3 — Apply Acronym + Full-Term Pairing
Recruiters search inconsistently—one searches `"LLMs"`, another searches `"Large Language Models"`. Cover both naturally once:
- `Artificial Intelligence (AI)`
- `Large Language Models (LLMs)`
- `Natural Language Processing (NLP)`
- `Quality Assurance (QA)`
- `Customer Relationship Management (CRM)`
- `Key Performance Indicators (KPIs)`
- `Application Programming Interfaces (APIs)`
- `Retrieval-Augmented Generation (RAG)`
- `Standard Operating Procedures (SOPs)`

### Step 4 — Distribute Keywords Across Four High-Weight Zones
Spread verified keywords naturally across:
1. **Headline** (Exact or closely aligned target role title)
2. **Professional Summary** (Top 4–6 highest-priority domain & hard skill keywords)
3. **Experience / Project Bullets** (Prove each core skill in action with context/results)
4. **Grouped Skills Block** (Clean comma-separated index of exact tools, technologies, and domain capabilities)

### Step 5 — Enforce Anti-Stuffing Limits
- Target natural repetition: **1–3 natural appearances** of core must-have terms across different sections.
- **Never** repeat a keyword 6+ times unnaturally.
- **Never** copy-paste entire JD bullet points verbatim.
- **Never** insert white-on-white invisible keyword blocks (ATS parsers strip color formatting and display the hidden spam in plain black text directly to the recruiter—instant blacklist).

---

## 3. Using External ATS Checkers Intelligently

If the user runs their CV through third-party checkers, guide them on proper interpretation:

| Tool | Best Used For | Caution |
| :--- | :--- | :--- |
| **Jobscan** | Side-by-side keyword comparison against a JD | Do not chase 100% by stuffing irrelevant soft-skill fluff. Aim for strong coverage of *real hard skills* (~65–85% realistic match). |
| **Resume Worded** | Bullet impact, action verbs, brevity diagnostics | Ignore automated suggestions that conflict with single-column simplicity. |
| **SkillSyncer** | Fast hard-skill gap spotting | Cross-check against truth—never add missing skills you don't possess. |
| **Teal** | Application tracker + per-job CV version management | Always export clean single-column layout and run `audit_ats.py`. |
| **Rezi / Enhancv** | Quick drafting & formatting reference | Avoid multi-column or visual-heavy Enhancv templates. |

---

## 4. LinkedIn, GitHub & Cover Letter Alignment

ATS screening does not end at the PDF file:
- **LinkedIn Parity:** Employers cross-check dates, company names, and job titles between the CV and LinkedIn. Keep core dates and official titles consistent; customize your LinkedIn URL (`linkedin.com/in/firstname-lastname`) to eliminate random trailing hashes.
- **GitHub / Portfolio Hygiene:** Every linked repo must be public, have a crisp `README.md`, and reflect what the CV claims. Remove broken links or empty repos.
- **Cover Letter (When Requested or Optional-High-Value):** Keep to 3 concise paragraphs (≤ 250–300 words): (1) Why this exact company & role, (2) 2 concrete proof points bridging your background to their key challenge, (3) Confident close. Never repeat the CV verbatim.
