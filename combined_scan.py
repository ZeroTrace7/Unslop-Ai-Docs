#!/usr/bin/env python3
"""Combined AI-writing & slop scanner unifying three open-source engines:
1. misbahsy/anti-ai-slop (sanitize.py + slopcheck.py)
2. conorbronsdon/avoid-ai-writing (detector/patterns.js)
3. brandonwise/humanizer (src/analyzer.js + src/humanizer.js)

Supports .pdf, .md, and .txt files in read-only audit mode.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata

ROOT = os.path.dirname(os.path.abspath(__file__))
SANITIZE_PY = os.path.join(ROOT, "repos", "anti-ai-slop", "skills", "anti-ai-slop", "scripts", "sanitize.py")
SLOPCHECK_PY = os.path.join(ROOT, "repos", "anti-ai-slop", "skills", "anti-ai-slop", "scripts", "slopcheck.py")
AVOID_AI_JS = os.path.join(ROOT, "repos", "avoid-ai-writing", "detector", "patterns.js")
HUMANIZER_ANALYZER_JS = os.path.join(ROOT, "repos", "humanizer", "src", "analyzer.js")
HUMANIZER_SUGGEST_JS = os.path.join(ROOT, "repos", "humanizer", "src", "humanizer.js")


def inspect_pdf(pdf_path):
    """Extract text, metadata, non-ASCII codepoints, and hidden-span checks from a PDF."""
    import pymupdf

    doc = pymupdf.open(pdf_path)
    pages_text = []
    suspicious_spans = []
    block_paragraphs = []

    for pno, page in enumerate(doc, 1):
        pages_text.append(page.get_text("text"))
        pdict = page.get_text("dict")
        for block in pdict.get("blocks", []):
            if block.get("type", 0) != 0:
                continue
            lines_in_block = []
            for line in block.get("lines", []):
                line_parts = []
                for span in line.get("spans", []):
                    t = span.get("text", "")
                    sz = span.get("size", 10.0)
                    col = span.get("color", 0)
                    flags = span.get("flags", 0)
                    if t.strip() and (sz < 5.0 or col == 0xFFFFFF):
                        suspicious_spans.append({
                            "page": pno,
                            "size": round(sz, 2),
                            "color": hex(col),
                            "text": t[:120],
                        })
                    line_parts.append(t)
                joined_line = "".join(line_parts).rstrip()
                if joined_line:
                    lines_in_block.append(joined_line)
            if lines_in_block:
                block_paragraphs.append(" ".join(lines_in_block))

    raw_text = "\n".join(pages_text)
    unwrapped_text = "\n\n".join(block_paragraphs)

    non_ascii = {}
    for ch in raw_text:
        if ord(ch) > 127:
            key = f"U+{ord(ch):04X}"
            if key not in non_ascii:
                non_ascii[key] = {
                    "char": ch,
                    "name": unicodedata.name(ch, "UNKNOWN"),
                    "category": unicodedata.category(ch),
                    "count": 0,
                }
            non_ascii[key]["count"] += 1

    return {
        "page_count": len(doc),
        "metadata": doc.metadata,
        "suspicious_spans": suspicious_spans,
        "non_ascii": sorted(non_ascii.values(), key=lambda x: -x["count"]),
        "raw_text": raw_text,
        "unwrapped_text": unwrapped_text,
    }


def run_json_cmd(cmd, input_text=None):
    proc = subprocess.run(
        cmd,
        input=input_text,
        text=True,
        encoding="utf-8",
        capture_output=True,
        check=False,
    )
    if not proc.stdout.strip():
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}\n{proc.stderr}")
    return json.loads(proc.stdout)


def run_anti_ai_slop(text):
    with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8", delete=False) as tf:
        tf.write(text)
        tmp_path = tf.name
    try:
        sanitize_res = run_json_cmd([sys.executable, SANITIZE_PY, tmp_path, "--json"])
        slop_res = run_json_cmd([sys.executable, SLOPCHECK_PY, tmp_path, "--json"])
        return {"sanitize": sanitize_res, "slopcheck": slop_res}
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def run_node_engines(text, context="general"):
    script = r"""
const fs = require('fs');
const avoidAi = require(process.argv[1]);
const humanizerAnalyzer = require(process.argv[2]);
const humanizerSuggest = require(process.argv[3]);
const contextMode = process.argv[4];
const text = fs.readFileSync(0, 'utf8');

const avoidRes = avoidAi.analyzeText(text, { contextMode, sourceMode: 'plain' });
const humAnalyze = humanizerAnalyzer.analyze(text, { verbose: true, includeStats: true });
const humSuggest = humanizerSuggest.humanize(text, { autofix: false });

process.stdout.write(JSON.stringify({
  avoid_ai_writing: avoidRes,
  humanizer: {
    analyze: humAnalyze,
    humanize: humSuggest,
  }
}));
"""
    return run_json_cmd(
        ["node", "-e", script, AVOID_AI_JS, HUMANIZER_ANALYZER_JS, HUMANIZER_SUGGEST_JS, context],
        input_text=text,
    )


def scan_text(text, context="general"):
    anti_slop = run_anti_ai_slop(text)
    node_res = run_node_engines(text, context=context)
    return {
        "anti_ai_slop": anti_slop,
        "avoid_ai_writing": node_res["avoid_ai_writing"],
        "humanizer": node_res["humanizer"],
    }


def scan_file(path, context="general"):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        pdf_info = inspect_pdf(path)
        raw_scan = scan_text(pdf_info["raw_text"], context=context)
        unwrapped_scan = scan_text(pdf_info["unwrapped_text"], context=context)
        return {
            "file": path,
            "kind": "pdf",
            "pdf_info": {k: v for k, v in pdf_info.items() if k not in ("raw_text", "unwrapped_text")},
            "raw_scan": raw_scan,
            "unwrapped_scan": unwrapped_scan,
        }
    else:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        return {
            "file": path,
            "kind": "text",
            "scan": scan_text(text, context=context),
        }


def summarize_scan(label, res):
    anti = res["anti_ai_slop"]
    avoid = res["avoid_ai_writing"]
    hum = res["humanizer"]["analyze"]
    hum_s = res["humanizer"]["humanize"]

    san = anti["sanitize"]
    slop = anti["slopcheck"]

    lines = [
        f"--- {label} ---",
        f"[anti-ai-slop] sanitize: invisible_removed={san['invisible_removed']}, total_char_findings={len(san['findings'])}",
        f"[anti-ai-slop] slopcheck: {slop['score']}/100 ({slop['grade']}) | passed={slop['passed']} | words={slop['word_count']} | findings={len(slop['findings'])}",
    ]
    for f in slop["findings"]:
        lines.append(f"  - L{f['line']}:{f['col']} [{f['rule']}] {f['name']} ({f['severity']}): \"{f['match']}\" -> {f['fix']}")

    lines.append(
        f"[avoid-ai-writing] score={avoid['score']}/100 ({avoid['label']}) | class={avoid.get('document_classification')} "
        f"| probs={avoid.get('class_probabilities')} | confidence={avoid.get('confidence_category')} | issues={len(avoid.get('issues', []))}"
    )
    for iss in avoid.get("issues", []):
        snippet = iss.get("text") or iss.get("match") or ""
        ctx = iss.get("context") or ""
        lines.append(f"  - [{iss.get('severity','?')}] {iss.get('type')}: \"{snippet}\" (ctx: {ctx[:90]})")

    lines.append(
        f"[humanizer] score={hum['score']}/100 (pattern={hum['patternScore']}, uniformity={hum['uniformityScore']}) "
        f"| confidence={hum['reliability']['level']} ({hum['reliability']['score']}/100) | matches={hum['totalMatches']} | words={hum['wordCount']}"
    )
    if hum.get("stats"):
        st = hum["stats"]
        lines.append(
            f"  stats: sentences={st['sentenceCount']}, avgLen={st['avgSentenceLength']}, stdDev={st['sentenceLengthStdDev']}, "
            f"burstiness={st['burstiness']}, TTR={st['typeTokenRatio']}, trigramRep={st['trigramRepetition']}, FK={st['fleschKincaid']}"
        )
    for f in hum["findings"]:
        previews = [f"L{m.get('line','?')}: \"{str(m.get('match',''))[:70]}\"" for m in f["matches"][:6]]
        lines.append(f"  - [{f['patternId']}] {f['patternName']} x{f['matchCount']} (w={f['weight']}): " + "; ".join(previews))
    return "\n".join(lines)


def ensure_engines():
    missing = [p for p in (SANITIZE_PY, SLOPCHECK_PY, AVOID_AI_JS, HUMANIZER_ANALYZER_JS, HUMANIZER_SUGGEST_JS) if not os.path.isfile(p)]
    if missing:
        sys.stderr.write("Missing upstream engine files. Run `python setup_repos.py` first.\n")
        sys.exit(2)


def main():
    ensure_engines()
    ap = argparse.ArgumentParser(description="Combined AI-slop scanner across 3 engines.")
    ap.add_argument("files", nargs="+", help="Files to scan (.pdf, .md, .txt)")
    ap.add_argument("--context", default="technical", choices=["general", "technical", "marketing", "personal"])
    ap.add_argument("--json-out", help="Optional path to write full JSON output")
    args = ap.parse_args()

    all_results = []
    for path in args.files:
        res = scan_file(path, context=args.context)
        all_results.append(res)
        print(f"================ {os.path.basename(path)} ================")
        if res["kind"] == "pdf":
            info = res["pdf_info"]
            print(f"PDF: {info['page_count']} pages | producer={info['metadata'].get('producer')} | creator={info['metadata'].get('creator')} | author={info['metadata'].get('author')}")
            print(f"Suspicious hidden/tiny/white spans: {len(info['suspicious_spans'])}")
            print("Non-ASCII chars:", ", ".join(f"{c['name']} ({repr(c['char'])}) x{c['count']}" for c in info["non_ascii"]))
            print()
            print(summarize_scan("RAW PDF EXTRACT", res["raw_scan"]))
            print()
            print(summarize_scan("PROSE-UNWRAPPED EXTRACT", res["unwrapped_scan"]))
        else:
            print(summarize_scan("TEXT SCAN", res["scan"]))
        print()

    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(all_results, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
