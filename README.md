# Unslop-Ai-Docs

Unified read-only AI-writing, invisible-character, and slop scanner for PDFs, Markdown, and plain text. Combines three open-source detection engines into a single audit pass:

1. **[misbahsy/anti-ai-slop](https://github.com/misbahsy/anti-ai-slop)** — Invisible-character inspection (`sanitize.py`) and deterministic AI-slop linter (`slopcheck.py`)
2. **[conorbronsdon/avoid-ai-writing](https://github.com/conorbronsdon/avoid-ai-writing)** — 35+ AI-tell pattern detector and human/mixed/AI document classifier (`detector/patterns.js`)
3. **[brandonwise/humanizer](https://github.com/brandonwise/humanizer)** — 30-pattern scorer plus stylometric analysis: burstiness, sentence-length standard deviation, type-token ratio, trigram repetition, and Flesch-Kincaid readability (`src/analyzer.js`, `src/humanizer.js`)

## What It Checks

For `.pdf` files, `combined_scan.py` additionally inspects:
- **PDF metadata** (`producer`, `creator`, `author`)
- **Hidden / suspicious spans** (tiny font size `< 5pt` or white-on-white `#ffffff` text)
- **Non-ASCII Unicode codepoints** (em dashes, en dashes, zero-width chars, homoglyphs)
- **Raw vs. prose-unwrapped extraction** so PDF line wraps do not split multi-word phrases or skew rhythm checks

## Prerequisites

- **Python 3.8+** with [`pymupdf`](https://pymupdf.readthedocs.io/) (for PDF scanning)
- **Node.js 18+** (to run `avoid-ai-writing` and `humanizer`)
- **Git**

## Setup

```bash
pip install -r requirements.txt
python setup_repos.py
```

## Usage

Scan one or more `.pdf`, `.md`, or `.txt` files (read-only; nothing is modified):

```bash
python combined_scan.py path/to/resume.pdf path/to/achievements.pdf --context general
```

Write full JSON output from all three engines:

```bash
python combined_scan.py path/to/draft.md --context technical --json-out report.json
```

### Options

- `--context`: `general` | `technical` | `marketing` | `personal` (passed to `avoid-ai-writing`, default: `technical`)
- `--json-out`: Optional path to save the full combined JSON output

## Notes on Resume Scanning

Resume bullet points typically lack trailing periods, which causes sentence-splitting heuristics in stylometric tools to treat an entire bulleted section as one long sentence. Review lexical/pattern flags directly alongside burstiness, and treat generic technical terms (e.g., *"retrieval-augmented generation"*) with normal editorial judgment.
