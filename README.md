<p align="center">
  <img src="assets/banner.png" alt="ATS-CVs — Resumes that machines can actually read." width="100%" />
</p>

One JSON file to ATS-readable PDF and DOCX resumes, in English and Arabic.

## Output Previews

Both samples below were compiled directly from the repository's example JSON files and passed every automated check (`0 FAIL | 0 WARN`).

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

### 1. Install Dependencies

Requires Python 3.10+ and [Typst](https://typst.app/) (for PDF compilation; DOCX builds require Python only).

```bash
git clone https://github.com/nx107/ats-cvs.git
cd ats-cvs

# Install Python libraries (python-docx, pypdf, PyMuPDF)
pip install -r requirements.txt

# Install Typst (macOS / Linux)
brew install typst
# or: curl -fsSL https://typst.app/install.sh | sh
```

### 2. Build Synchronized PDF and DOCX

```bash
# Compile ATS-pure PDF via Typst
python3 .agents/skills/ats-cv-builder/scripts/build_pdf.py \
  .agents/skills/ats-cv-builder/examples/sample-cv-ai-track.json \
  output/Tariq_Almansour_AI_Evaluator.pdf

# Generate table-free DOCX via python-docx
python3 .agents/skills/ats-cv-builder/scripts/build_docx.py \
  .agents/skills/ats-cv-builder/examples/sample-cv-ai-track.json \
  output/Tariq_Almansour_AI_Evaluator.docx
```

### 3. Run the 15-Check ATS Verifier and JD Matcher

```bash
python3 .agents/skills/ats-cv-builder/scripts/audit_ats.py \
  output/Tariq_Almansour_AI_Evaluator.pdf \
  --jd .agents/skills/ats-cv-builder/examples/sample-jd-ai-evaluator.txt \
  --target-pages 1 \
  --dump-text \
  --render-dir output/previews
```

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
[PASS] Text Extractability: Clean text stream verified (PyMuPDF=3382 chars, pypdf=3382 chars, ~426 words).
[PASS] Page Count & Fill: 1 page(s); last page vertical fill ~89%.
[PASS] Embedded Images: 0 embedded raster images detected.
[PASS] Single-Column Layout: Linear single-column block geometry confirmed.
[PASS] JD Keyword Coverage: Matched 39/42 extracted JD terms (93%).
[INFO] JD Missing Terms (Verify Honestly): Not found in CV: vLLM, benchmarks, Saudi Arabic. Add ONLY if genuinely true; never fabricate gaps.
[PASS] Keyword Stuffing Guard: Keyword repetition density is natural (max non-stopword count ≤ 8).
--- Summary: 18 PASS | 0 WARN | 0 FAIL | 1 INFO ---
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

For web chat apps without local filesystem access, paste [integrations/universal-system-prompt.md](./integrations/universal-system-prompt.md) into a Project, Gem, or Custom GPT.

Example prompts:

- "Build my Master CV from scratch using the intake questionnaire."
- "Tailor my Master CV to this job description, show me the honest gap matrix first, then compile verified PDF and DOCX files."
- "Audit `resume.pdf` against this posting, flag every ATS parsing issue or weak bullet, and rebuild a clean 1-page version."
- "Create an Arabic (RTL) version of my CV and verify both PDF and DOCX."

## 15 Automated Verification Checks

Several of the 15 check categories emit separate sub-checks—Contact (email and phone), Writing Quality (skill percentages, weak openers, and AI-slop), and JD matching (keyword coverage and stuffing density)—so a passing PDF run with `--jd` produces 18 `PASS` lines (skipping the DOCX-only checks).

<details>
<summary>Everything <code>audit_ats.py</code> checks on every PDF and DOCX build</summary>

| # | Check | What It Catches | Severity |
| :-: | :--- | :--- | :---: |
| 1 | File Size | Files exceeding 1 MB (warns over 300 KB) | `FAIL` / `WARN` |
| 2 | Filename Hygiene | Generic names (`CV.pdf`, `Final_v2`), spaces, non-ASCII characters | `WARN` |
| 3 | Text Extractability | Scanned, image-only, or flattened PDFs (checked with PyMuPDF and pypdf) | `FAIL` |
| 4 | Page Count and Fill Ratio | Unexpected overflow or sparse trailing pages under 45% fill | `FAIL` / `WARN` |
| 5 | Embedded Images and Shapes | Photos, logos, charts, icons, Word drawings | `FAIL` |
| 6 | DOCX Structural Purity | Tables, text boxes, contact info in headers/footers, risky fonts | `FAIL` / `WARN` |
| 7 | Single-Column Geometry | Side-by-side multi-line block splits in PDFs | `FAIL` |
| 8 | Unicode and Ligature Purity | Broken `fi`/`fl` ligatures, `\ufffd` glyphs, emojis, broken Arabic Presentation Forms | `FAIL` / `WARN` |
| 9 | Body Contact Extraction | Missing email or international phone number in document body | `FAIL` / `WARN` |
| 10 | Hyperlinks and Visible URLs | Clickable links missing visible plain-text URLs or insecure `http://` | `WARN` |
| 11 | Canonical Section Headings | Creative headings (`My Journey`, `Toolbox`) that break ATS classifiers | `WARN` |
| 12 | Date Standardization | Ambiguous `MM/YY` or year-only (`2021 - 2022`) date ranges | `WARN` |
| 13 | Tokenization Integrity | Slash-glued skill chains (`Python/Linux/ROCm/Git`) | `WARN` |
| 14 | Writing Quality and Anti-Slop | Skill percentages (`Python 85%`), passive openers (`Responsible for`), AI clichés | `FAIL` / `WARN` |
| 15 | JD Keyword Match and Density | Missing JD terms (honest gap report) and keyword stuffing (> 8x repetition) | `PASS` / `WARN` |

</details>

## Repository Structure

```text
ats-cvs/
├── .agents/       # ats-cv-builder skill (SKILL.md, references, templates, scripts, examples)
├── assets/        # Banner, avatar, platform logos (@lobehub/icons-static-svg@1.107.0), and previews
└── integrations/  # Universal chat prompt, GrokBot skill, and IDE rule adapters
```
