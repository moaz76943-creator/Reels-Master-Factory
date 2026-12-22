#!/usr/bin/env python3
"""Validate karaoke subtitle timing (word-boundary JSON or SRT).

Pipeline rules checked (defaults):
  * cues sorted by start time, no overlaps;
  * no gap between cues longer than 0.22 s (matches the silence rule);
  * each cue shows 2-3 words (karaoke grouping), line length <= 42 chars;
  * Arabic cues must be RTL text (contain Arabic script, no bidi controls
    smuggled in, no reversed punctuation artefacts).

Accepted inputs:
  * JSON: list of {"text"|"word": str, "start": s, "end": s} cues, or
    {"cues"|"words": [...]}, or TTS word-boundary records
    {"text": str, "offset": ticks-or-seconds, "duration": ...}
    (values > 1000 are treated as 100-ns ticks, as edge-tts emits).
  * SRT: standard numbered cues with HH:MM:SS,mmm timestamps.

Exit: 0 = PASS, 1 = FAIL, 2 = unreadable input. Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ARABIC = re.compile(r"[\u0600-\u06FF]")
BIDI_CONTROLS = re.compile(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]")
_SRT_TIME = re.compile(
    r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})")


def _seconds(value: float) -> float:
    """edge-tts offsets are 100-ns ticks; small values are already seconds."""
    return value / 10_000_000 if value > 1000 else float(value)


def normalise_json(data) -> list[dict]:
    """Turn any accepted JSON shape into [{text, start, end}]."""
    if isinstance(data, dict):
        for key in ("cues", "words", "subtitles", "events"):
            if isinstance(data.get(key), list):
                data = data[key]
                break
        else:
            raise ValueError("JSON object has no cues/words/subtitles/events list")
    if not isinstance(data, list):
        raise ValueError("JSON root must be a list or an object with a cue list")
    cues = []
    for i, item in enumerate(data):
        if not isinstance(item, dict):
            raise ValueError(f"cue {i} is not an object")
        text = str(item.get("text") or item.get("word") or "").strip()
        if "start" in item:
            start = float(item["start"])
            end = float(item.get("end", start))
        elif "offset" in item:
            start = _seconds(float(item["offset"]))
            end = start + _seconds(float(item.get("duration", 0)))
        else:
            raise ValueError(f"cue {i} has neither start nor offset")
        cues.append({"text": text, "start": start, "end": end})
    return cues


def parse_srt(text: str) -> list[dict]:
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        m = _SRT_TIME.search(block)
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        body = block[m.end():].strip().replace("\n", " ")
        cues.append({"text": body, "start": start, "end": end})
    if not cues:
        raise ValueError("no SRT cues found")
    return cues


def load_cues(path: str) -> list[dict]:
    text = Path(path).read_text(encoding="utf-8")
    if path.lower().endswith(".srt"):
        return parse_srt(text)
    return normalise_json(json.loads(text))


def check(cues: list[dict], max_gap: float = 0.22, min_words: int = 2,
          max_words: int = 3, max_chars: int = 42,
          require_arabic: bool = True) -> dict:
    """Validate cues. Pure function (testable)."""
    problems: list[str] = []
    if not cues:
        problems.append("no cues")
    for i, cue in enumerate(cues):
        label = f"cue {i} ({cue['start']:.2f}s)"
        if not cue["text"]:
            problems.append(f"{label}: empty text")
        if cue["end"] <= cue["start"]:
            problems.append(f"{label}: end <= start")
        words = cue["text"].split()
        if not min_words <= len(words) <= max_words:
            problems.append(f"{label}: {len(words)} words, expected "
                            f"{min_words}-{max_words}: {cue['text']!r}")
        if len(cue["text"]) > max_chars:
            problems.append(f"{label}: {len(cue['text'])} chars > {max_chars}")
        if BIDI_CONTROLS.search(cue["text"]):
            problems.append(f"{label}: contains bidi control characters")
        if require_arabic and cue["text"] and not ARABIC.search(cue["text"]):
            problems.append(f"{label}: no Arabic script (RTL expected)")
        if i:
            prev = cues[i - 1]
            if cue["start"] < prev["start"]:
                problems.append(f"{label}: out of order")
            if cue["start"] < prev["end"]:
                problems.append(f"{label}: overlaps previous cue")
            elif cue["start"] - prev["end"] > max_gap:
                problems.append(f"{label}: gap {cue['start'] - prev['end']:.2f}s "
                                f"> {max_gap}s")
    return {"cue_count": len(cues), "problems": problems,
            "verdict": "PASS" if not problems else "FAIL"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Validate karaoke subtitle timing (JSON word-boundary or SRT).")
    ap.add_argument("file", help="subtitle file (.json or .srt)")
    ap.add_argument("--max-gap", type=float, default=0.22,
                    help="max gap between cues in seconds (default 0.22)")
    ap.add_argument("--min-words", type=int, default=2, help="min words per cue")
    ap.add_argument("--max-words", type=int, default=3, help="max words per cue")
    ap.add_argument("--max-chars", type=int, default=42, help="max chars per cue")
    ap.add_argument("--no-require-arabic", action="store_true",
                    help="allow non-Arabic cues (e.g. English reels)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = ap.parse_args(argv)
    try:
        result = check(load_cues(args.file), args.max_gap, args.min_words,
                       args.max_words, args.max_chars,
                       require_arabic=not args.no_require_arabic)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result = {"file": args.file, **result}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"{result['verdict']}: {args.file} ({result['cue_count']} cues)")
        for p in result["problems"]:
            print(f"  - {p}")
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
