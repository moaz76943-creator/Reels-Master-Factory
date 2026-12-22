#!/usr/bin/env python3
"""Lint Arabic narration text before TTS synthesis.

Cleaned-up, general version of an internal trap-pattern checker. Arabic TTS
voices mispronounce predictable patterns; catching them in the script is
cheaper than re-rendering audio. Rules:

Errors (known mispronunciation traps):
  HAMZA_SUKUN        hamza letter followed by sukun
  HEH_SUKUN_TA       word-final heh + sukun where ta marbuta was meant
  SHIHNA_SPELLING    a specific misspelled vocalisation of "shipment"
  FINAL_SUKUN_PUNCT  sukun immediately before sentence punctuation
  DIGITS             bare digits (spell numbers out for TTS)
  LATIN_ABBREV       Latin abbreviations / acronyms read letter by letter

Warnings (review by ear):
  TATWEEL            kashida stretching, can distort timing
  DOUBLE_DIACRITIC   two vowel marks stacked on one letter
  LONG_SENTENCE      sentence over 25 words (breath / pacing risk)
  NO_DIACRITICS      long Arabic text with almost no vocalisation

Input : one or more UTF-8 text files, or "-" for stdin.
Exit  : 0 = no errors, 1 = errors found, 2 = unreadable input.
Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ERROR_RULES = [
    ("HAMZA_SUKUN", re.compile(r"[ءأإؤئ]ْ")),
    ("HEH_SUKUN_TA", re.compile(r"هْ(?=[\s\.\،\!؟…]|$)")),
    ("SHIHNA_SPELLING", re.compile(r"شِحْن")),
    ("FINAL_SUKUN_PUNCT", re.compile(r"ْ(?=[\.\!؟…])")),
    ("DIGITS", re.compile(r"[0-9٠-٩]")),
    ("LATIN_ABBREV", re.compile(r"\b[A-Z]{2,}\b")),
]
WARNING_RULES = [
    ("TATWEEL", re.compile(r"ـ")),
    ("DOUBLE_DIACRITIC", re.compile(r"[\u064b-\u0652]{2}")),
]
ARABIC_LETTER = re.compile(r"[\u0621-\u064a]")
DIACRITIC = re.compile(r"[\u064b-\u0652]")
MAX_SENTENCE_WORDS = 25


def lint(text: str) -> list[dict]:
    """Return findings [{rule, severity, offset, context}]. Pure function."""
    findings = []
    for severity, rules in (("error", ERROR_RULES), ("warning", WARNING_RULES)):
        for name, pattern in rules:
            for m in pattern.finditer(text):
                findings.append({
                    "rule": name, "severity": severity, "offset": m.start(),
                    "context": text[max(0, m.start() - 15):m.start() + 15],
                })
    for sentence in re.split(r"[.!؟…\n]+", text):
        words = sentence.split()
        if len(words) > MAX_SENTENCE_WORDS:
            findings.append({"rule": "LONG_SENTENCE", "severity": "warning",
                             "offset": text.find(sentence.strip()[:20]),
                             "context": f"{len(words)} words: "
                                        f"{sentence.strip()[:60]}..."})
    letters = len(ARABIC_LETTER.findall(text))
    if letters > 200 and len(DIACRITIC.findall(text)) / letters < 0.02:
        findings.append({"rule": "NO_DIACRITICS", "severity": "warning",
                         "offset": 0,
                         "context": "long text with <2% vocalisation; "
                                    "ambiguous words may be misread"})
    return sorted(findings, key=lambda f: f["offset"])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Lint Arabic narration text for TTS mispronunciation traps.")
    ap.add_argument("files", nargs="+", help="UTF-8 text files, or - for stdin")
    ap.add_argument("--strict", action="store_true",
                    help="treat warnings as failures too")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = ap.parse_args(argv)
    report, failed = {}, False
    for name in args.files:
        try:
            text = sys.stdin.read() if name == "-" else \
                Path(name).read_text(encoding="utf-8")
        except OSError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        findings = lint(text)
        report[name] = findings
        if any(f["severity"] == "error" for f in findings) or \
                (args.strict and findings):
            failed = True
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for name, findings in report.items():
            errors = sum(f["severity"] == "error" for f in findings)
            print(f"{'FAIL' if errors else 'PASS'}: {name} "
                  f"({errors} error(s), {len(findings) - errors} warning(s))")
            for f in findings:
                print(f"  [{f['severity']}] {f['rule']} @{f['offset']}: "
                      f"{f['context']!r}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
