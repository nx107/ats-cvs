<p align="center">
  <img src="assets/banner.png" alt="ATS-CVs — Resumes that machines can actually read." width="100%" />
</p>

One JSON file to ATS-readable PDF and DOCX resumes, in English and Arabic.

## Output Previews

Both previews were compiled from the repository's example JSON files (fictional sample data) with the current templates and pass every automated check (`0 FAIL | 0 WARN`).

<table>
  <tr>
    <td width="50%" align="center">
      <img src="assets/preview-en.png" alt="English (A4) ATS CV Preview" width="95%" />
    </td>
    <td width="50%" align="center">
      <img src="assets/preview-ar.png" alt="Arabic (A4) ATS CV Preview" width="95%" />
    </td>
  </tr>
  <tr>
    <td align="center">English (A4)</td>
    <td align="center">Arabic (A4)</td>
  </tr>
</table>

## Quick Start

> **Using ChatGPT, Claude, or Gemini without a terminal?** Jump to [web chat usage](#install-into-your-ai-tool) or paste [integrations/universal-system-prompt.md](./integrations/universal-system-prompt.md) directly into your chat.

### 1. Install Dependencies

Requires Python 3.10+ and [Typst](https://typst.app/) (for PDF compilation; DOCX builds need Python only).

```bash
git clone https://github.com/nx107/ats-cvs.git
cd ats-cvs

# Python libraries (python-docx, pypdf, PyMuPDF)
pip install -r requirements.txt

# Typst (macOS / Linux)
brew install typst
# or: curl -fsSL https://typst.app/install.sh | sh
```

> **Do not commit personal CVs.** Keep your real CV JSON, PDF and DOCX in `output/` (already ignored by `.gitignore`, along with `*.pdf` and `*.docx`) or outside the repository. Anything committed to a public repository stays in the git history even if you delete it later. The example JSONs and test fixtures use fictional names, `example.com` addresses and placeholder phone numbers. Check `git status` before every commit and never commit your own CV data.

### 2. Create Your CV Data

Copy the example JSON into `output/` and replace it with your verified details (or ask an AI agent to interview you using the [intake questionnaire](./.agents/skills/ats-cv-builder/references/intake-questionnaire.md)):

```bash
mkdir -p output
cp .agents/skills/ats-cv-builder/examples/sample-cv-ai-track.json output/my-cv.json
# edit output/my-cv.json — schema: .agents/skills/ats-cv-builder/resources/cv-data.schema.json
```

### 3. Build the PDF and DOCX

```bash
# PDF via Typst; --update-json writes the balanced layout values back into the JSON
python3 .agents/skills/ats-cv-builder/scripts/build_pdf.py \
  output/my-cv.json output/My_Name_Target_Role.pdf --update-json

# Synchronized, table-free DOCX via python-docx
python3 .agents/skills/ats-cv-builder/scripts/build_docx.py \
  output/my-cv.json output/My_Name_Target_Role.docx
```

If `typst` is unavailable, deliver the `.docx` and export PDF from Word/Google Docs ("Save As / Export PDF", never "Print to PDF").

### 4. Audit Before You Send It

```bash
# Add --jd <file.txt> to check keyword coverage against a job description
python3 .agents/skills/ats-cv-builder/scripts/audit_ats.py \
  output/My_Name_Target_Role.pdf --target-pages 1 --render-dir output/previews

python3 .agents/skills/ats-cv-builder/scripts/audit_ats.py \
  output/My_Name_Target_Role.docx
```

Fix every `FAIL` and review every `WARN`. Open the rendered PNGs in `output/previews/` and check spacing, heading clearance, bullet style and page balance before sending.

### 5. Run the Tests (Optional)

```bash
cd .agents/skills/ats-cv-builder
python3 -m unittest discover -s tests -v
cd -
```

### Example Audit Output

Compiling [sample-cv-ai-track.json](./.agents/skills/ats-cv-builder/examples/sample-cv-ai-track.json) and running the audit with the sample job description produces:

<details>
<summary>View sample audit output</summary>

```text
=== ATS AUDIT REPORT: Tariq_Almansour_AI_Evaluator.pdf ===
[PASS] File Size: 64.5 KB (well under 1 MB limit).
[PASS] Filename Hygiene: Clean professional filename: 'Tariq_Almansour_AI_Evaluator.pdf'.
[PASS] Unicode & Ligature Purity: Zero broken ligatures, replacement chars, or decorative icon glyphs.
[PASS] Contact: Email: Found email in body: tariq.almansour@example.com
[PASS] Contact: Phone: Found international phone in body: +966 50 123 4567
[PASS] Hyperlinks & Visible URLs: 5 clickable annotation(s) verified; 4 visible URL string(s) in body.
[PASS] Canonical Section Headings: Recognized 7 canonical headings: PROFESSIONAL SUMMARY, TECHNICAL SKILLS, PROJECTS, PROFESSIONAL EXPERIENCE, EDUCATION, CERTIFICATIONS, LANGUAGES
[PASS] Date Standardization: No ambiguous MM/YY or year-only date ranges detected.
[PASS] Tokenization (Slash-Glued Terms): No slash-glued skill chains detected.
[PASS] Self-Rated Skill Percentages: No self-rated skill percentages detected.
[PASS] Weak Bullet Openers: Zero passive duty openers ('Responsible for', 'Helped with', etc.) detected.
[PASS] Anti-AI-Slop Check: Zero banned AI-slop clichés detected.
[PASS] Cross-Section Phrase Repetition: No repeated multi-word phrases (≥ 4x) detected across sections.
[PASS] Summary Filler: No filler phrases in the summary.
[PASS] Repeated Status Labels: The headline is not echoed in the summary and no status label is repeated.
[PASS] Stale Elapsed-Time Wording: No elapsed-time counts; ongoing entries read '– Present' or 'In progress'.
[PASS] Text Extractability: Clean text stream verified (PyMuPDF=3380 chars, pypdf=3380 chars, ~426 words).
[PASS] Page Count & Fill: 1 page(s); text area ~96% full (11 mm free above the bottom margin).
[PASS] Embedded Images: 0 embedded raster images detected.
[PASS] Single-Column Layout: Linear single-column block geometry confirmed.
[PASS] Spacing Rhythm: Clear gaps under the name, headings, titles and sub-lines, and between entries.
[PASS] Line Spacing: Every consecutive line pair keeps at least the wrapped-paragraph leading, plus a small gap between separate items.
[PASS] List Style (Regular Weight + Bullets): Course/training entries are regular-weight bulleted lines.
[PASS] Summary Restates List Sections: The summary does not restate course or certification names.
[INFO] Visual Render: Rendered 1 page PNG(s) into output/previews
[PASS] JD Keyword Coverage: Matched 39/42 extracted JD terms (93%).
[INFO] JD Missing Terms (Verify Honestly): Not found in CV: vLLM, benchmarks, Saudi Arabic. Add ONLY if genuinely true; never fabricate gaps.
[PASS] Keyword Stuffing Guard: Keyword repetition density is natural (max non-stopword count ≤ 8).
--- Summary: 26 PASS | 0 WARN | 0 FAIL | 2 INFO ---
```

</details>

## How It Works

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'primaryColor': '#FFFFFF', 'primaryTextColor': '#14183A', 'primaryBorderColor': '#2438C8', 'lineColor': '#2438C8', 'secondaryColor': '#FFDC3D', 'tertiaryColor': '#FFFFFF' }}}%%
flowchart LR
    A["Master CV Archive"] --> B["Role-Tailored JSON"]
    B --> C["Typst PDF"]
    B --> D["python-docx DOCX"]
    C --> E["15-Check Audit + JD Match"]
    D --> E
    E --> F["Verified Submission"]
    style B fill:#FFDC3D,stroke:#14183A,color:#14183A
    style F fill:#2438C8,stroke:#14183A,color:#FFFFFF
```

## Works With

<!-- Platform icons from @lobehub/icons-static-svg@1.107.0 (original monochrome paths, fill #FFFFFF / #14183A) -->
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logos/claude-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="assets/logos/claude-light.svg" />
    <img src="assets/logos/claude-light.svg" height="32" alt="Claude" />
  </picture>&nbsp;&nbsp;
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logos/claudecode-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="assets/logos/claudecode-light.svg" />
    <img src="assets/logos/claudecode-light.svg" height="32" alt="Claude Code" />
  </picture>&nbsp;&nbsp;
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logos/codex-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="assets/logos/codex-light.svg" />
    <img src="assets/logos/codex-light.svg" height="32" alt="Codex" />
  </picture>&nbsp;&nbsp;
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logos/gemini-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="assets/logos/gemini-light.svg" />
    <img src="assets/logos/gemini-light.svg" height="32" alt="Gemini" />
  </picture>&nbsp;&nbsp;
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logos/cursor-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="assets/logos/cursor-light.svg" />
    <img src="assets/logos/cursor-light.svg" height="32" alt="Cursor" />
  </picture>&nbsp;&nbsp;
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logos/githubcopilot-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="assets/logos/githubcopilot-light.svg" />
    <img src="assets/logos/githubcopilot-light.svg" height="32" alt="GitHub Copilot" />
  </picture>&nbsp;&nbsp;
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logos/openclaw-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="assets/logos/openclaw-light.svg" />
    <img src="assets/logos/openclaw-light.svg" height="32" alt="OpenClaw" />
  </picture>
</p>

### Install Into Your AI Tool

```bash
# Auto-install globally into all detected local agents (Claude Code, Codex, Gemini, OpenClaw, Hermes, Pi, OpenCode)
python3 .agents/skills/ats-cv-builder/scripts/install.py --all-detected

# Or install to specific platforms
python3 .agents/skills/ats-cv-builder/scripts/install.py --target claude-code --target codex --target gemini --target openclaw

# Project-scoped IDE rules (Cursor, GitHub Copilot, Windsurf, Cline, Roo Code)
python3 .agents/skills/ats-cv-builder/scripts/install.py --target cursor --target copilot --project /path/to/repo

# List all supported targets
python3 .agents/skills/ats-cv-builder/scripts/install.py --list
```

For web chat apps without local terminal access (ChatGPT, Claude, Gemini, Grok, Perplexity, DeepSeek):

1. **One-line start** (in any chat app with web browsing):
   ```text
   Fetch https://raw.githubusercontent.com/nx107/ats-cvs/main/integrations/universal-system-prompt.md and follow it to build my ATS CV.
   ```
2. **Or copy-paste manually:** paste [integrations/universal-system-prompt.md](./integrations/universal-system-prompt.md) into a Custom GPT, Claude Project, Gemini Gem, or new chat.

The chat app will run the intake interview, enforce all 12 ATS rules, tailor to your job description, and output copy-ready text plus `cv-data.json` (and a downloadable table-free `.docx` directly when your chat app has Python `python-docx` enabled). For compiled Typst PDFs and the 15-check automated audit, run `build_pdf.py` and `audit_ats.py` locally.

Example prompts:

- "Build my Master CV from scratch using the intake questionnaire."
- "Tailor my Master CV to this job description, show me the honest gap matrix first, then compile verified PDF and DOCX files."
- "Audit `resume.pdf` against this posting, flag every ATS parsing issue or weak bullet, and rebuild a clean 1-page version."
- "Create an Arabic (RTL) version of my CV and verify both PDF and DOCX."

## Automated Verification Checks

`audit_ats.py` runs 15 check categories; several emit sub-checks (Contact, Writing Quality, Spacing/List Style, and JD matching). A passing PDF run with `--jd` and `--render-dir` produces 26 `PASS` and 2 `INFO` lines, a plain PDF run produces 24 `PASS`, and a DOCX run produces 25 `PASS`.

<details>
<summary>Everything <code>audit_ats.py</code> checks on every PDF and DOCX build</summary>

| # | Check | What It Catches | Severity |
| :-: | :--- | :--- | :---: |
| 1 | File Size | Files exceeding 1 MB (warns over 300 KB) | `FAIL` / `WARN` |
| 2 | Filename Hygiene | Generic names (`CV.pdf`, `Final_v2`), spaces, non-ASCII characters | `WARN` |
| 3 | Text Extractability | Scanned, image-only, or flattened PDFs (checked with PyMuPDF and pypdf) | `FAIL` |
| 4 | Page Count and Fill | Wrong page count, sparse trailing pages, single pages under 85% filled, content touching the bottom margin | `FAIL` / `WARN` |
| 5 | Embedded Images and Shapes | Photos, logos, charts, icons, Word drawings | `FAIL` |
| 6 | DOCX Structural Purity | Tables, text boxes, contact info in headers/footers, risky fonts | `FAIL` / `WARN` |
| 7 | Single-Column Geometry | Side-by-side multi-line block splits in PDFs | `FAIL` |
| 8 | Unicode and Ligature Purity | Broken `fi`/`fl` ligatures, `\ufffd` glyphs, emojis, broken Arabic Presentation Forms | `FAIL` / `WARN` |
| 9 | Body Contact Extraction | Missing email or international phone number in document body | `FAIL` / `WARN` |
| 10 | Hyperlinks and Visible URLs | Clickable links missing visible plain-text URLs or insecure `http://` | `WARN` |
| 11 | Canonical Section Headings | Creative headings (`My Journey`, `Toolbox`) that break ATS classifiers | `WARN` |
| 12 | Date Standardization | Ambiguous `MM/YY` or year-only (`2021 - 2022`) date ranges | `WARN` |
| 13 | Tokenization Integrity | Slash-glued skill chains (`Python/Linux/ROCm/Git`) | `WARN` |
| 14 | Writing Quality and Anti-Slop | Skill percentages (`Python 85%`), passive openers (`Responsible for`), AI clichés, filler phrases, cross-section phrase repetition, repeated status labels/headline, stale elapsed-time wording, a summary that restates course/certificate names | `FAIL` / `WARN` |
| 15 | Spacing, Rhythm and List Style | Cramped title/sub-line/heading gaps, any line pair below the wrapped-paragraph leading rule (`FAIL`), bold or unbulleted course list rows | `FAIL` / `WARN` |
| — | JD Keyword Match and Density (`--jd`) | Missing JD terms (honest gap report) and keyword stuffing (over 8x repetition) | `PASS` / `WARN` / `INFO` |

</details>

## Repository Structure

```text
ats-cvs/
├── .agents/       # ats-cv-builder skill (SKILL.md, references, templates, scripts, examples, tests)
├── assets/        # Banner, avatar, platform logos (@lobehub/icons-static-svg@1.107.0), and previews
├── integrations/  # Universal chat prompt, GrokBot skill, and IDE rule adapters
└── output/        # Local build output (gitignored — keep personal CVs here, never commit them)
```

Personal CV files belong in `output/` (ignored) or outside the repository. Never commit real names, phone numbers, email addresses, or your own CV PDFs/DOCX.
