#!/usr/bin/env python3
"""Scene-pacing critic: is there a visual change about every 2.5 s?

Cleaned-up, general version of an internal experiment that turned the
error-log entries "repeated static images" / "shot longer than 4.5 s" into
objective numbers with timestamps before a reel is accepted.

Backend selection (graceful degradation):
  1. PySceneDetect AdaptiveDetector, if the `scenedetect` package is
     installed (it found gradual Manim transitions that fixed-threshold
     detectors miss);
  2. otherwise FFmpeg scene-change detection (select='gt(scene,T)').

A long detected scene in animation may still contain continuous motion, so
flags mean "verify motion at this timestamp" (pair with freeze_detect.py),
not automatic failure. Verdict FLAG is therefore exit 1 only with --strict.

Input : a video file path.
Output: text report, or JSON with --json.
Exit  : 0 = PASS_PACING (or FLAG without --strict), 1 = FLAG with --strict,
        2 = error.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

MAX_SHOT_S = 4.5        # hard flag: verify motion beyond this
TARGET_CHANGE_S = 2.5   # desired visual-change cadence


def shots_from_cuts(cuts: list[float], duration: float) -> list[dict]:
    """Build shot list from cut timestamps. Pure function (testable)."""
    points = [0.0] + sorted(c for c in cuts if 0 < c < duration) + [duration]
    shots = []
    for start, end in zip(points, points[1:]):
        shots.append({"start_s": round(start, 2), "end_s": round(end, 2),
                      "duration_s": round(end - start, 2),
                      "flag_long_shot": (end - start) > MAX_SHOT_S})
    return shots


def summarise(shots: list[dict], duration: float, backend: str) -> dict:
    flagged = [s for s in shots if s["flag_long_shot"]]
    return {
        "backend": backend,
        "duration_s": round(duration, 2),
        "scene_count": len(shots),
        "cuts_per_10s": round(len(shots) / duration * 10, 2) if duration else 0,
        "mean_shot_s": round(duration / len(shots), 2) if shots else 0,
        "target_change_s": TARGET_CHANGE_S,
        "longest_shot_s": max((s["duration_s"] for s in shots), default=0),
        "flagged_shots_over_4_5s": flagged,
        "verdict": "FLAG_VERIFY_MOTION" if flagged else "PASS_PACING",
        "shots": shots,
    }


def _duration(path: str) -> float:
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", path], capture_output=True, text=True)
    try:
        return float(proc.stdout.strip())
    except ValueError:
        return 0.0


def detect_pyscenedetect(path: str) -> tuple[list[dict], float] | None:
    """Return (shots, duration) or None if PySceneDetect is unavailable."""
    try:
        from scenedetect import AdaptiveDetector, detect
    except ImportError:
        return None
    scenes = detect(path, AdaptiveDetector())
    shots = [{"start_s": round(s.seconds, 2), "end_s": round(e.seconds, 2),
              "duration_s": round(e.seconds - s.seconds, 2),
              "flag_long_shot": (e.seconds - s.seconds) > MAX_SHOT_S}
             for s, e in scenes]
    duration = shots[-1]["end_s"] if shots else _duration(path)
    return shots, duration


def detect_ffmpeg(path: str, threshold: float = 0.35) -> tuple[list[dict], float]:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg not found on PATH; install FFmpeg first")
    duration = _duration(path)
    cmd = ["ffmpeg", "-hide_banner", "-i", path, "-vf",
           f"select='gt(scene,{threshold})',metadata=print",
           "-vsync", "vfr", "-f", "null", "-"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    cuts = [float(t) for t in
            re.findall(r"pts_time:([0-9.]+)", proc.stderr)]
    return shots_from_cuts(cuts, duration), duration


def analyse(path: str, threshold: float = 0.35) -> dict:
    found = detect_pyscenedetect(path)
    if found is not None:
        shots, duration = found
        return summarise(shots, duration, "pyscenedetect-adaptive")
    shots, duration = detect_ffmpeg(path, threshold)
    return summarise(shots, duration, "ffmpeg-scene (pyscenedetect not installed)")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Check visual-change pacing (~every 2.5s, flag shots >4.5s).")
    ap.add_argument("video", help="path to the video file")
    ap.add_argument("--threshold", type=float, default=0.35,
                    help="ffmpeg scene threshold 0-1 (fallback backend only)")
    ap.add_argument("--strict", action="store_true",
                    help="exit 1 when long shots are flagged")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = ap.parse_args(argv)
    if not Path(args.video).is_file():
        print(f"error: file not found: {args.video}", file=sys.stderr)
        return 2
    try:
        report = {"file": args.video, **analyse(args.video, args.threshold)}
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"{report['verdict']}: {args.video} via {report['backend']}")
        print(f"  {report['scene_count']} scenes, mean shot "
              f"{report['mean_shot_s']}s (target ~{TARGET_CHANGE_S}s), "
              f"longest {report['longest_shot_s']}s")
        for s in report["flagged_shots_over_4_5s"]:
            print(f"  - verify motion: {s['start_s']}s -> {s['end_s']}s "
                  f"({s['duration_s']}s)")
    flagged = report["verdict"] != "PASS_PACING"
    return 1 if (flagged and args.strict) else 0


if __name__ == "__main__":
    sys.exit(main())
