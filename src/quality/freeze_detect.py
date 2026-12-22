#!/usr/bin/env python3
"""Detect frozen / static segments in a video with FFmpeg freezedetect.

A slideshow-style reel (static image held on screen) is an instant reject in
this pipeline: every shot must contain continuous real motion. This tool
reports each frozen segment with start/end/duration so it can be fixed at
the template level instead of argued about.

Input : a video file path.
Output: text report, or JSON with --json.
Exit  : 0 = no freeze over threshold, 1 = freeze found, 2 = error.

Requires ffmpeg on PATH. No third-party Python packages.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

_START = re.compile(r"freeze_start:\s*([0-9.]+)")
_END = re.compile(r"freeze_end:\s*([0-9.]+)")
_DUR = re.compile(r"freeze_duration:\s*([0-9.]+)")


def parse_freeze_log(stderr: str) -> list[dict]:
    """Parse freezedetect lines from ffmpeg stderr. Pure function (testable)."""
    segments, current = [], {}
    for line in stderr.splitlines():
        if m := _START.search(line):
            current = {"start_s": float(m.group(1))}
        elif m := _END.search(line):
            current["end_s"] = float(m.group(1))
        elif m := _DUR.search(line):
            current["duration_s"] = float(m.group(1))
            if "start_s" in current:
                current.setdefault("end_s", current["start_s"] + current["duration_s"])
                segments.append({k: round(v, 3) for k, v in current.items()})
            current = {}
    return segments


def detect(path: str, noise: float = -60.0, min_duration: float = 0.5) -> list[dict]:
    """Run ffmpeg freezedetect. noise is in dB (more negative = stricter)."""
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg not found on PATH; install FFmpeg first")
    filt = f"freezedetect=n={noise}dB:d={min_duration}"
    cmd = ["ffmpeg", "-hide_banner", "-i", path, "-vf", filt,
           "-map", "0:v:0", "-f", "null", "-"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 and "freeze_" not in proc.stderr:
        raise RuntimeError(f"ffmpeg failed: {proc.stderr.strip()[-400:]}")
    return parse_freeze_log(proc.stderr)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Report frozen/static segments (slideshow rejection check).")
    ap.add_argument("video", help="path to the video file")
    ap.add_argument("--noise-db", type=float, default=-60.0,
                    help="freeze noise tolerance in dB (default -60, strict)")
    ap.add_argument("--min-duration", type=float, default=0.5,
                    help="minimum freeze length in seconds to report (default 0.5)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = ap.parse_args(argv)
    if not Path(args.video).is_file():
        print(f"error: file not found: {args.video}", file=sys.stderr)
        return 2
    try:
        segments = detect(args.video, args.noise_db, args.min_duration)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    verdict = "FAIL_STATIC" if segments else "PASS_MOTION"
    if args.json:
        print(json.dumps({"file": args.video, "verdict": verdict,
                          "frozen_segments": segments},
                         ensure_ascii=False, indent=2))
    else:
        print(f"{verdict}: {args.video} ({len(segments)} frozen segment(s))")
        for s in segments:
            print(f"  freeze {s['start_s']:.2f}s -> {s['end_s']:.2f}s "
                  f"({s['duration_s']:.2f}s)")
    return 1 if segments else 0


if __name__ == "__main__":
    sys.exit(main())
