#!/usr/bin/env python3
"""Scan a tree for secrets and personal data before anything is shared.

Findings: e-mail addresses, common API-key / token shapes, bearer headers,
private-key blocks, absolute personal home paths, and .env-style files.
This scanner's own source is skipped by default (it necessarily contains
the patterns), as are .git and binary/media files.

Usage:  python3 scripts/secret_scan.py [path ...]   (default: current dir)
Exit :  0 = clean, 1 = findings, 2 = bad path. Stdlib only.

Note: a clean scan is necessary, not sufficient. It cannot prove a tree is
safe to publish; it only catches the shapes listed above.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PATTERNS: list[tuple[str, re.Pattern]] = [
    ("EMAIL", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("API_KEY_PREFIX", re.compile(
        r"\b(?:sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|"
        r"github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|"
        r"AIza[0-9A-Za-z_-]{20,}|xox[baprs]-[A-Za-z0-9-]{10,})\b")),
    ("BEARER_TOKEN", re.compile(r"(?i)bearer\s+[A-Za-z0-9._-]{16,}")),
    ("GENERIC_SECRET_ASSIGN", re.compile(
        r"(?i)\b(?:api[_-]?key|secret|password|passwd|token)\b\s*[:=]\s*"
        r"['\"][^'\"]{8,}['\"]")),
    ("PRIVATE_KEY", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    # Absolute personal paths: a home directory followed by a username.
    ("PERSONAL_PATH", re.compile(r"/(?:home|Users)/[A-Za-z0-9._-]+/")),
    ("WINDOWS_PERSONAL_PATH", re.compile(r"[A-Za-z]:\\Users\\[A-Za-z0-9._-]+\\")),
]
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv"}
SKIP_SUFFIXES = {".mp4", ".mov", ".png", ".jpg", ".jpeg", ".gif", ".webp",
                 ".mp3", ".wav", ".zip", ".pdf", ".pyc"}
ENV_NAME = re.compile(r"^\.env(\..+)?$")


def scan_text(text: str, label: str = "<text>") -> list[dict]:
    """Scan one string. Pure function (testable)."""
    findings = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for name, pattern in PATTERNS:
            for m in pattern.finditer(line):
                findings.append({"file": label, "line": lineno, "rule": name,
                                 "match": m.group(0)[:60]})
    return findings


def scan_paths(paths: list[str]) -> list[dict]:
    findings: list[dict] = []
    self_path = Path(__file__).resolve()
    for raw in paths:
        root = Path(raw)
        if not root.exists():
            raise FileNotFoundError(raw)
        files = [root] if root.is_file() else sorted(
            p for p in root.rglob("*")
            if p.is_file() and not (set(p.parts) & SKIP_DIRS))
        for path in files:
            if path.resolve() == self_path:
                continue
            if ENV_NAME.match(path.name):
                findings.append({"file": str(path), "line": 0,
                                 "rule": "ENV_FILE", "match": path.name})
                continue
            if path.suffix.lower() in SKIP_SUFFIXES:
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="strict")
            except (OSError, UnicodeDecodeError):
                continue  # binary or unreadable: not scannable as text
            findings.extend(scan_text(text, str(path)))
    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Scan files for e-mails, API keys, tokens, personal "
                    "absolute paths and .env files.")
    ap.add_argument("paths", nargs="*", default=["."],
                    help="files/directories to scan (default: current directory)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = ap.parse_args(argv)
    try:
        findings = scan_paths(args.paths or ["."])
    except FileNotFoundError as exc:
        print(f"error: path not found: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"findings": findings,
                          "verdict": "CLEAN" if not findings else "FINDINGS"},
                         ensure_ascii=False, indent=2))
    else:
        print(f"{'CLEAN' if not findings else 'FINDINGS'}: "
              f"{len(findings)} finding(s)")
        for f in findings:
            print(f"  {f['file']}:{f['line']} [{f['rule']}] {f['match']}")
    return 0 if not findings else 1


if __name__ == "__main__":
    sys.exit(main())
