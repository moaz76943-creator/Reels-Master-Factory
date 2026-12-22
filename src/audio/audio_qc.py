#!/usr/bin/env python3
"""Audio QC for a reel: silence gaps and integrated loudness.

Rules checked (defaults):
  * no silence gap longer than 0.22 s (dead air kills retention);
  * integrated loudness within +/-1.0 LU of -14 LUFS (platform target).

Implementation: FFmpeg silencedetect for gaps, FFmpeg loudnorm analysis
pass (print_format=json) for integrated loudness. No third-party packages.

Input : a video or audio file path.
Output: text report, or JSON with --json.
Exit  : 0 = PASS, 1 = FAIL, 2 = error.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

_SIL_START = re.compile(r"silence_start:\s*([0-9.]+)")
_SIL_END = re.compile(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)")


def parse_silence_log(stderr: str) -> list[dict]:
    """Parse silencedetect lines from ffmpeg stderr. Pure function (testable)."""
    gaps, start = [], None
    for line in stderr.splitlines():
        if m := _SIL_START.search(line):
            start = float(m.group(1))
        elif m := _SIL_END.search(line):
            end, dur = float(m.group(1)), float(m.group(2))
            gaps.append({"start_s": round(start if start is not None else end - dur, 3),
                         "end_s": round(end, 3), "duration_s": round(dur, 3)})
            start = None
    return gaps


def _run_ffmpeg(args: list[str]) -> str:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg not found on PATH; install FFmpeg first")
    proc = subprocess.run(["ffmpeg", "-hide_banner", *args],
                          capture_output=True, text=True)
    return proc.stderr


def measure(path: str, silence_db: float = -40.0, min_silence: float = 0.05) -> dict:
    """Return {'silence_gaps': [...], 'integrated_lufs': float|None}."""
    # Detect from a low floor (0.05 s) so the 0.22 s rule is judged here,
    # not hidden inside the ffmpeg threshold.
    log = _run_ffmpeg(["-i", path, "-af",
                       f"silencedetect=noise={silence_db}dB:d={min_silence}",
                       "-f", "null", "-"])
    gaps = parse_silence_log(log)
    log = _run_ffmpeg(["-i", path, "-af", "loudnorm=print_format=json",
                       "-f", "null", "-"])
    lufs = None
    blocks = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", log, re.S)
    if blocks:
        try:
            lufs = float(json.loads(blocks[-1])["input_i"])
        except (json.JSONDecodeError, KeyError, ValueError):
            lufs = None
    return {"silence_gaps": gaps, "integrated_lufs": lufs}


def evaluate(measured: dict, max_silence: float = 0.22,
             target_lufs: float = -14.0, lufs_tolerance: float = 1.0) -> dict:
    """Judge measurements against the rules. Pure function (testable)."""
    long_gaps = [g for g in measured["silence_gaps"]
                 if g["duration_s"] > max_silence]
    problems = [f"silence {g['duration_s']:.2f}s at {g['start_s']:.2f}s "
                f"> {max_silence}s" for g in long_gaps]
    lufs = measured["integrated_lufs"]
    if lufs is None:
        problems.append("could not measure integrated loudness (no audio?)")
    elif abs(lufs - target_lufs) > lufs_tolerance:
        problems.append(f"loudness {lufs:.1f} LUFS outside "
                        f"{target_lufs} +/- {lufs_tolerance}")
    return {**measured, "long_silence_gaps": long_gaps, "problems": problems,
            "verdict": "PASS" if not problems else "FAIL"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Check silence gaps (<=0.22s) and loudness (-14 LUFS).")
    ap.add_argument("media", help="path to the video/audio file")
    ap.add_argument("--max-silence", type=float, default=0.22,
                    help="max allowed silence gap in seconds (default 0.22)")
    ap.add_argument("--silence-db", type=float, default=-40.0,
                    help="silence threshold in dB (default -40)")
    ap.add_argument("--target-lufs", type=float, default=-14.0,
                    help="target integrated loudness (default -14)")
    ap.add_argument("--lufs-tolerance", type=float, default=1.0,
                    help="allowed deviation from target in LU (default 1.0)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = ap.parse_args(argv)
    if not Path(args.media).is_file():
        print(f"error: file not found: {args.media}", file=sys.stderr)
        return 2
    try:
        result = evaluate(measure(args.media, args.silence_db),
                          args.max_silence, args.target_lufs, args.lufs_tolerance)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result = {"file": args.media, **result}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"{result['verdict']}: {args.media}")
        print(f"  loudness: {result['integrated_lufs']} LUFS "
              f"(target {args.target_lufs} +/- {args.lufs_tolerance})")
        print(f"  silence gaps > {args.max_silence}s: "
              f"{len(result['long_silence_gaps'])}")
        for p in result["problems"]:
            print(f"  - {p}")
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
