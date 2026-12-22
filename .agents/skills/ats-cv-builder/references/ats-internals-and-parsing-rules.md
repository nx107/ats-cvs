# ATS Internals, Parsing Rules & Regional Standards

This reference details how real Applicant Tracking Systems ingest resumes, where silent parsing failures occur, how to engineer clean PDF/DOCX outputs, and how regional hiring rules change CV content.

---

## 1. How Major ATS Platforms Actually Process a CV

| Platform | Typical Adoption | Parsing & Filtering Reality | Submission Format Tip |
| :--- | :--- | :--- | :--- |
| **Workday** | Large enterprises, global tech, Fortune 500, major GCC enterprises | Autofills work history & education into structured fields; relies heavily on **knockout questions** and exact date parsing. Struggles with multi-column PDFs and tables. | Clean text PDF or DOCX; always verify autofilled fields manually. |
| **Greenhouse** | Tech scale-ups, global software companies | Does **not** auto-reject by algorithmic score. Uses a third-party parser to extract profile fields; official Greenhouse guidance explicitly warns against images, columns, tables, and complex graphics causing parse errors. | Clean text-based PDF (preserves exact visual polish for human review). |
| **Lever / Ashby** | Startups, AI companies, modern engineering orgs | Strong PDF text indexing + recruiter Boolean search across full resume text. Human recruiters read the rendered PDF directly. | Clean text-based PDF. |
| **SAP SuccessFactors** | Large multinationals, Saudi semi-government/enterprise orgs | Legacy resume parsing + strict requisition screening questions. Older instances can choke on complex PDFs or custom fonts. | Clean DOCX or ultra-simple text PDF; check autofill carefully. |
| **Oracle Taleo** | Legacy enterprise, banking, healthcare, retail chains | One of the strictest parsers. Frequently drops header/footer contact info, breaks on tables/text boxes, and misreads non-standard dates. | Clean `.docx` (table-free) is safest unless PDF is required. |
| **iCIMS** | Mid-to-large corporate & retail employers | Extracts text and scores/filters keywords for recruiter dashboards; sensitive to non-standard section headers and slash-glued skills. | Clean `.docx` or simple text PDF. |
| **SmartRecruiters** | Global retail, hospitality, enterprise tech | Modern parsing + AI candidate matching summaries for recruiters. Rewards clear job titles, exact skills, and clean date ranges. | Clean text-based PDF or DOCX. |

### The Real Rejection Funnel
Most candidates blame "ATS bots" when rejections actually come from four distinct stages:
1. **Knockout / Screening Questions** — Hard filters configured by the hiring team (e.g., `"Are you legally authorized to work in X?"`, `"Do you have 2+ years of Y?"`). Answering inaccurately or leaving fields blank causes instant elimination.
2. **Parse Failure** — Contact info in headers/footers, two-column text interleaving, scanned image PDFs, or broken dates make the candidate's ATS record incomplete or show `0 years experience`.
3. **Search Invisibility** — Recruiters search their applicant pool using Boolean strings (e.g., `("LLM" OR "Large Language Model") AND "Python" AND "Evaluation"`). If a CV lacks standard terminology or glues tokens (`Python/LLM/Eval`), the candidate never surfaces.
4. **6–10 Second Human Review** — Recruiters visually scan the rendered CV in an F-pattern (Name/Headline → Summary/Top Section → Recent Titles & Dates → Bold Highlights). Clutter, clichés, generic duties, or misaligned positioning trigger fast rejection.

---

## 2. Silent ATS Parsing Killers (And How to Prevent Them)

Beyond obvious traps (photos, two columns, charts, skill bars), watch out for these high-frequency silent failures:

### A. Invisible Tables for Layout Alignment
- **The Trap:** Using a 2-column borderless table to left-align a job title and right-align dates.
- **Why It Breaks:** Older parsers linearize table cells unpredictably, separating dates from job titles or dropping cells entirely.
- **The Fix:** In `.docx`, use a single paragraph with a **right-aligned tab stop** at the right margin. In Typst, use a single-line horizontal spacing flow (`#h(1fr)`) and verify the extracted text stream via `audit_ats.py --dump-text`.

### B. Headers, Footers, and Text Boxes
- **The Trap:** Putting contact info in the Word document header/footer or floating text boxes so it looks sleek.
- **Why It Breaks:** Many parsers skip `word/header*.xml`, `word/footer*.xml`, and `w:txbxContent` nodes altogether—resulting in a blank email/phone in the ATS profile.
- **The Fix:** Put all contact details directly in the top paragraphs of the main document body (`w:body`).

### C. OpenType Ligatures & Broken PDF ToUnicode Maps
- **The Trap:** Fonts that automatically merge `fi`, `fl`, `ff`, `ffi`, `ffl` into single ligature glyphs (e.g., `Workflow` → `Workﬂow` or `Work ow`).
- **Why It Breaks:** Exact-match keyword search fails on words like `Profile`, `Workflow`, `Qualified`, `Offline`, `Verification`.
- **The Fix:** Disable ligatures explicitly (`#set text(ligatures: false)` in Typst; disable ligatures in Word Font → Advanced). Always run `audit_ats.py` to detect Unicode ligature codepoints (`U+FB00`–`U+FB06`) or replacement characters (`U+FFFD`).

### D. Slash-Glued & Punctuation-Glued Tokens
- **The Trap:** Writing `Python/Linux/ROCm/Git`, `Aleph—Riyadh`, or `B2B/B2C/SaaS`.
- **Why It Breaks:** Naive whitespace tokenizers index `Python/Linux/ROCm/Git` as a single garbage token instead of four searchable skills.
- **The Fix:** Always use commas + spaces for lists (`Python, Linux, ROCm, Git`) and spaces around dashes (`Aleph – Apple Reseller`).

### E. Hidden URLs Behind Anchor Labels
- **The Trap:** Writing `LinkedIn | GitHub | Portfolio` as hyperlinks without showing the actual URL string.
- **Why It Breaks:** Plain-text extraction strips PDF/DOCX hyperlink annotations, leaving useless text `"LinkedIn"` with no link.
- **The Fix:** Display the clean URL text (`linkedin.com/in/handle`, `github.com/handle`) **and** make it a clickable hyperlink (`https://...`). Strip `https://www.` visually while keeping `https://` in the link target.

### F. Ambiguous Date Formats
- **The Trap:** `2021–2022`, `05/21 - 06/22`, `Summer 2021`, `5/2021 - Present`, or mixing formats within the same CV.
- **Why It Breaks:** Parsers miscalculate tenure (often treating year-only ranges as 0 months or confusing `MM/YY` with `DD/MM`).
- **The Fix:** Standardize strictly on `MMM YYYY – MMM YYYY` (e.g., `May 2021 – Jun 2022`, `Jan 2024 – Present`) across every single section.

### G. Cross-Platform DOCX Font Substitution Overflow
- **The Trap:** Saving a tight 1-page `.docx` in `Aptos` or `Calibri` (Microsoft proprietary fonts).
- **Why It Breaks:** Many ATS preview engines run headless LibreOffice on Linux without Microsoft fonts installed, substituting wider metric fonts that push the last 3 lines onto Page 2.
- **The Fix:** Prefer universally available metric-stable fonts (`Arial`, `Helvetica`, `Georgia`, `Times New Roman`)—or if using `Calibri`/`Aptos` in DOCX, leave at least 10% breathing room at the bottom of Page 1, and prefer submitting PDF where accepted.

### H. "Print to PDF" Corruption
- **The Trap:** Exporting a CV via macOS/Windows `File → Print → Save as PDF`.
- **Why It Breaks:** Print pipelines often drop clickable hyperlink annotations, break logical text streams, or rasterize vector glyphs.
- **The Fix:** Always compile directly via Typst (`build_pdf.py`) or use native `Save As → PDF` / `Export → Create PDF` (Word / Google Docs).

---

## 3. Arabic & Bilingual CV Engineering (RTL / BiDi)

Arabic CVs carry unique technical pitfalls that standard English ATS guides completely ignore:

1. **PDF Text Reversal & Glyph Disconnection:** Many PDF generators export Arabic as visual Presentation Forms (`U+FB50`–`U+FEFF`) in reversed left-to-right order—making the PDF completely unreadable to ATS search and copy-paste.
   - **Rule:** Always run `audit_ats.py --dump-text` on Arabic PDFs and verify logical Arabic Unicode (`U+0600`–`U+06FF`) reads naturally.
2. **DOCX Advantage for Arabic Portals:** Many regional portals (Saudi/GCC government, semi-government, older SuccessFactors/Taleo setups) parse clean Arabic `.docx` far more accurately than Arabic PDFs. Always supply a verified `.docx` alongside `.pdf` when applying in Arabic.
3. **Font Choice for Arabic:** Use clean, modern, widely supported Arabic sans-serif fonts (`Arial`, `Tahoma`, `Cairo`, `Tajawal`). Never use decorative calligraphic or Ruq'ah/Diwani fonts.
4. **BiDi Isolation for English Terms & Phone Numbers:** Mixing English acronyms (`Python`, `LLMs`), URLs, and `+966` phone numbers inside Arabic lines can scramble visual punctuation. Keep contact URLs on their own clean line or separated by `|` with explicit directional control, and never wrap an English technical term awkwardly across lines.
5. **Language Selection Rule:** Always match the **language of the job posting**. If the posting is in English (even in Saudi Arabia/GCC), submit an English CV. Only submit an Arabic CV when the job posting is in Arabic or explicitly requests Arabic (or bilingual).

---

## 4. Regional Compliance & Cultural Standards

| Attribute | KSA & GCC | US & Canada | EU & UK |
| :--- | :--- | :--- | :--- |
| **Page Size** | **A4** (210 × 297 mm) | **US Letter** (8.5 × 11 in) | **A4** (210 × 297 mm) |
| **Photo** | Omit unless explicitly requested by employer | **Strictly omit** (anti-discrimination risk) | **UK:** Strictly omit. **DACH/some EU:** Declining; omit unless requested |
| **Nationality / Work Auth** | Concise status (`Saudi National` / `Transferable Iqama`) is acceptable and often helpful for Nitaqat/Saudization | **Strictly omit** nationality; use `Authorized to work in the US` only if needed | Omit nationality; optionally state `Right to work in the UK/EU` if relocating |
| **DOB / Age / Marital Status / National ID** | **Omit** from CV (provide on official hiring forms only) | **Strictly omit** | **Strictly omit** |
| **Spelling Standard** | US or UK English (stay consistent) | US English (`Optimized`, `Program`) | UK English for UK (`Optimised`, `Programme`) |
| **Typical Length (0–5 yrs)** | 1 page | 1 page (strict) | 1–2 pages (1 page preferred for early career) |
| **Typical Length (5+ yrs)** | 1–2 pages | 1–2 pages | 2 pages |
