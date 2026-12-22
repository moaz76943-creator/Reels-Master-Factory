#!/usr/bin/env python3
"""Probe a vertical short video with ffprobe and judge it against the spec.

Spec (defaults): 1080x1920, 30 fps, H.264 video, AAC audio.
Duration: cultural/science reels >= 25 s, language reels >= 10 s.

Input : a video file path.
Output: human-readable report, or JSON with --json.
Exit  : 0 = PASS, 1 = FAIL (spec violation), 2 = probe/usage error.

Requires ffprobe (FFmpeg) on PATH. No third-party Python packages.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

EXPECTED = {"width": 1080, "height": 1920, "fps": 30.0,
            "video_codec": "h264", "audio_codec": "aac"}
MIN_DURATION = {"cultural": 25.0, "language": 10.0}
FPS_TOLERANCE = 0.6


def probe(path: str) -> dict:
    """Run ffprobe and return its parsed JSON. Raises RuntimeError on failure."""
    if shutil.which("ffprobe") is None:
        raise RuntimeError("ffprobe not found on PATH; install FFmpeg first")
    cmd = ["ffprobe", "-v", "error", "-show_streams", "-show_format",
           "-of", "json", path]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {proc.stderr.strip()[:400]}")
    return json.loads(proc.stdout)


def _fps(stream: dict) -> float:
    for key in ("avg_frame_rate", "r_frame_rate"):
        raw = stream.get(key)
        if raw and raw != "0/0":
            try:
                return float(Fraction(raw))
            except (ValueError, ZeroDivisionError):
                pass
    return 0.0


def evaluate(data: dict, kind: str = "cultural") -> dict:
    """Judge parsed ffprobe JSON against the spec. Pure function (testable)."""
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt = data.get("format", {})
    duration = float(fmt.get("duration") or (video or {}).get("duration") or 0)
    info = {
        "width": (video or {}).get("width"),
        "height": (video or {}).get("height"),
        "fps": round(_fps(video), 3) if video else 0.0,
        "video_codec": (video or {}).get("codec_name"),
        "audio_codec": (audio or {}).get("codec_name"),
        "duration_s": round(duration, 3),
        "kind": kind,
        "min_duration_s": MIN_DURATION[kind],
    }
    problems = []
    if video is None:
        problems.append("no video stream")
    else:
        if (info["width"], info["height"]) != (EXPECTED["width"], EXPECTED["height"]):
            problems.append(
                f"dimensions {info['width']}x{info['height']} != "
                f"{EXPECTED['width']}x{EXPECTED['height']}")
        if abs(info["fps"] - EXPECTED["fps"]) > FPS_TOLERANCE:
            problems.append(f"fps {info['fps']} != {EXPECTED['fps']}")
        if info["video_codec"] != EXPECTED["video_codec"]:
            problems.append(f"video codec {info['video_codec']} != h264")
    if audio is None:
        problems.append("no audio stream")
    elif info["audio_codec"] != EXPECTED["audio_codec"]:
        problems.append(f"audio codec {info['audio_codec']} != aac")
    if duration < MIN_DURATION[kind]:
        problems.append(
            f"duration {duration:.2f}s < {MIN_DURATION[kind]:.0f}s minimum for {kind}")
    info["problems"] = problems
    info["verdict"] = "PASS" if not problems else "FAIL"
    return info


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Probe a vertical video against the 1080x1920/30fps/H.264/AAC spec.")
    ap.add_argument("video", help="path to the video file")
    ap.add_argument("--kind", choices=sorted(MIN_DURATION), default="cultural",
                    help="cultural/science (>=25s, default) or language (>=10s)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = ap.parse_args(argv)
    if not Path(args.video).is_file():
        print(f"error: file not found: {args.video}", file=sys.stderr)
        return 2
    try:
        result = evaluate(probe(args.video), args.kind)
    except (RuntimeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result = {"file": args.video, **result}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"{result['verdict']}: {args.video}")
        print(f"  {result['width']}x{result['height']}  {result['fps']} fps  "
              f"{result['video_codec']}/{result['audio_codec']}  "
              f"{result['duration_s']}s (min {result['min_duration_s']:.0f}s, {args.kind})")
        for p in result["problems"]:
            print(f"  - {p}")
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
