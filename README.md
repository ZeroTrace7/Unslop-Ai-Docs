# 🧹 Unslop-Ai-Docs

> **One command. Three AI-slop engines. Zero rewrites without your permission.**  
> A read-only forensic scanner for **PDFs, Markdown, and plain text** that catches invisible Unicode junk, AI-sounding phrasing, em-dash addiction, and robotic rhythm — all locally on your machine.

![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![Node.js 18+](https://img.shields.io/badge/Node.js-18%2B-339933?logo=nodedotjs&logoColor=white)
![Mode: Read-Only](https://img.shields.io/badge/Mode-Read--Only%20Audit-0ea5e9)
![License: MIT](https://img.shields.io/badge/License-MIT-f59e0b)

---

## 🤔 Why This Exists

Ever copy-paste a resume bullet, cover letter, or project summary and wonder:
- *"Did an LLM sneak invisible zero-width spaces or weird typography in here?"* 👻
- *"Do I sound like every other ChatGPT-polished resume in the stack?"* 🤖
- *"Why are my bullets 19 em-dashes deep?"* —

Most anti-AI-slop tools only accept `.md` or `.txt` files, and each one checks a different slice of the problem. **Unslop-Ai-Docs** glues three of the best open-source detectors together and adds a **PDF forensic extractor** on top — so you can point one command straight at your `.pdf` resume or achievement record and get the full truth in seconds.

---

## ⚙️ How It Works (The 4-Stage Pipeline)

```mermaid
flowchart LR
    A["📄 Input (.pdf / .md / .txt)"] --> B["🔬 PDF Forensic Pass\n(PyMuPDF: raw + unwrapped text,\nhidden spans, metadata, Unicode)"]
    B --> C1["🧼 anti-ai-slop\nsanitize.py + slopcheck.py"]
    B --> C2["🕵️ avoid-ai-writing\n35+ tells + classifier"]
    B --> C3["📊 humanizer\n30 patterns + burstiness"]
    C1 --> D["📋 Unified Audit Report\n(Terminal Summary + Optional JSON)"]
    C2 --> D
    C3 --> D
```

For PDFs, `combined_scan.py` intentionally runs every detector **twice**:
1. **Raw PDF Extract** — preserves exact line breaks and character positions as stored in the PDF.
2. **Prose-Unwrapped Extract** — rejoins soft-wrapped PDF lines inside each block so multi-word AI clichés split across lines don't slip through undetected.

---

## 🧩 What Gets Combined

| Layer / Engine | Source | What It Catches |
| :--- | :--- | :--- |
| **🔬 PDF Forensic Layer** | Built-in (`PyMuPDF`) | Tiny hidden text (`< 5pt`), white-on-white spans (`#ffffff`), PDF metadata (`producer`, `creator`, `author`), and every non-ASCII codepoint count |
| **🧼 Invisible & Deterministic Linter** | [`misbahsy/anti-ai-slop`](https://github.com/misbahsy/anti-ai-slop) | Zero-width spaces (`ZWSP`), bidi controls, BOMs, tag characters (`sanitize.py`), plus deterministic scoring (`0–100`, grade, pass/fail gate at `90`) across vocabulary, rhythm, and dash rules (`slopcheck.py`) |
| **🕵️ 35+ Tells & Classifier** | [`conorbronsdon/avoid-ai-writing`](https://github.com/conorbronsdon/avoid-ai-writing) | Overused AI words, unnecessary hyphenation, chatbot artifacts, em-dash density, plus document classification (`HUMAN_ONLY` / mixed / AI) and confidence probabilities |
| **📊 Stylometrics & Burstiness** | [`brandonwise/humanizer`](https://github.com/brandonwise/humanizer) | 30 pattern detectors + statistical writing fingerprints: **burstiness**, sentence-length std dev, **type-token ratio (TTR)**, trigram repetition, and **Flesch-Kincaid** grade level |

---

## 📦 What It Delivers

Running `combined_scan.py` never modifies your files. Instead, it gives you:

- 🔍 **Zero-trust character audit:** Confirms whether invisible characters, homoglyphs, or hidden ATS-style white/micro text exist in your PDF.
- 🎯 **Three independent scores side by side:** See both strict deterministic linter grades (`anti-ai-slop`) and probability/stylometric verdicts (`avoid-ai-writing` + `humanizer`).
- 📍 **Exact line & pattern pinpointing:** Quoted matches, severity levels, and actionable fix suggestions (e.g., *"Swap `seamless` for what actually happened"*, *"Cut trailing `-ing` filler"*).
- 🧾 **Machine-readable JSON (`--json-out`):** Full combined payload from all three engines if you want to diff drafts before and after editing.

---

## 🚀 Quick Start

### 1. Prerequisites
- **Python 3.8+**
- **Node.js 18+**
- **Git**

### 2. Clone & Install
```bash
git clone https://github.com/ZeroTrace7/Unslop-Ai-Docs.git
cd Unslop-Ai-Docs
pip install -r requirements.txt
python setup_repos.py
```

> `setup_repos.py` clones the three upstream MIT-licensed engines into `repos/` (which is gitignored to keep this repository lightweight and clean).

---

## 💻 Usage

### Scan PDFs (e.g., Resume + Achievements Record)
```bash
python combined_scan.py "path/to/Resume.pdf" "path/to/Achievements.pdf" --context general
```

### Scan Markdown or Plain Text with Full JSON Export
```bash
python combined_scan.py draft.md --context technical --json-out scan_report.json
```

### CLI Options

| Flag | Values / Default | Description |
| :--- | :--- | :--- |
| `files` | `.pdf`, `.md`, `.txt` | One or more documents to audit |
| `--context` | `general` \| `technical` \| `marketing` \| `personal` *(default: `technical`)* | Analysis context passed to `avoid-ai-writing` |
| `--json-out` | `<path>` | Optional output path for the full combined JSON report |

---

## 🖥️ Sample Output

```text
================ Resume.pdf ================
PDF: 2 pages | producer=Microsoft® Word | creator=Microsoft® Word | author=Your Name
Suspicious hidden/tiny/white spans: 0
Non-ASCII chars: BULLET ('•') x26, EM DASH ('—') x19, EN DASH ('–') x8

--- RAW PDF EXTRACT ---
[anti-ai-slop] sanitize: invisible_removed=0, total_char_findings=27
[anti-ai-slop] slopcheck: 80.0/100 (B-) | passed=False | words=838 | findings=28
  - L21:34 [W1] Slop vocabulary (minor): "seamless" -> Say the specific thing the word stands in for.
  - L17:9  [F1] Em dash or en dash (minor): "—" -> Use a period and a new sentence, a comma, or parentheses.
[avoid-ai-writing] score=1/100 (Minimal AI signals) | class=HUMAN_ONLY | probs={'human': 0.989, 'mixed': 0.008, 'ai': 0.003}
  - [high] tier1: "seamless"
  - [medium] unnecessary-hyphenation: "in real-time"
  - [medium] em-dash: "19 em dashes in 888 words"
[humanizer] score=34/100 | confidence=medium (60/100) | matches=21 | words=888
  - [13] Em dash overuse x19 (w=2)
  - [7] AI vocabulary x1 (w=5): "seamless"
  - [3] Superficial -ing analyses x1 (w=4): ", reflecting disciplined version-control practices"
```

---

## 💡 Tips for Scanning Resumes Without Panicking

- **Bullet points don't end in periods:** Stylometric tools split sentences on `.`, `!`, and `?`. A bulleted resume without trailing periods can look like *one giant 800-word sentence*, skewing `burstiness` and `Flesch-Kincaid` scores. Focus on the **lexical, hyphenation, em-dash, and trailing `-ing` flags** rather than raw readability numbers.
- **Technical terms can trigger false positives:** Standard domain phrases like *"retrieval-augmented generation"* can match single-word watchlists (e.g. `"augmented"`). Use the flags as an editorial checklist, not a blind auto-rewriter.
- **Edit the source, never the PDF:** If you fix flagged lines in a Word resume, edit the `.docx` and re-export to PDF — then re-run `combined_scan.py` to confirm fewer flags and zero formatting surprises.

---

## 🔒 Privacy & Local-Only Guarantee

- **100% offline analysis:** `combined_scan.py` never uploads your resume or documents to any external LLM or third-party AI-detector API.
- **PII-safe `.gitignore`:** `*.pdf`, `*.docx`, `extracted/`, and `scan_results*.json` are gitignored out of the box so personal documents and scan outputs stay off GitHub.

---

## 🙏 Credits & License

Built on top of the awesome work by:
- [misbahsy/anti-ai-slop](https://github.com/misbahsy/anti-ai-slop) (MIT)
- [conorbronsdon/avoid-ai-writing](https://github.com/conorbronsdon/avoid-ai-writing) (MIT)
- [brandonwise/humanizer](https://github.com/brandonwise/humanizer) (MIT)

This wrapper repository is released under the [MIT License](LICENSE).
