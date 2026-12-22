#!/usr/bin/env python3
"""Generate a safe synthetic vertical sample video locally with FFmpeg.

No external assets, no fonts, no network: a bouncing box (real continuous
motion, so freeze/scene checks have something true to measure) over a dark
background, a moving progress bar, and a quiet 440 Hz tone normalised
towards -14 LUFS. Output is a local MP4 for pipeline testing only — it is
not content, must not be published, and should be excluded by .gitignore
(*.mp4) and deleted after use.

Defaults match the reel spec: 1080x1920, 30 fps, H.264 + AAC.
Use --duration 26 for a cultural-length sample, --duration 12 (default)
for a quick language-length one, --silent for a silence-QC failure case.

Exit: 0 = written, 2 = ffmpeg missing/failed. Stdlib + FFmpeg only.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def build_command(output: str, duration: float = 12.0, width: int = 1080,
                  height: int = 1920, fps: int = 30,
                  silent: bool = False) -> list[str]:
    """Assemble the ffmpeg command. Pure function (testable)."""
    # Bouncing box: x sweeps with a triangle wave, y follows |sin| (bounce).
    box = max(80, width // 6)
    x_expr = f"abs(mod(t*420\\,{2 * (width - box)})-{width - box})"
    y_expr = f"{height - box - 240}-abs(sin(t*2.2))*{height // 2}"
    video_filter = (
        f"drawbox=x='{x_expr}':y='{y_expr}':w={box}:h={box}:"
        f"color=0xFFCC33@1.0:t=fill,"
        # drawbox only evaluates t in x/y, not w/h: a moving bar segment
        # stands in for a growing progress bar.
        f"drawbox=x='mod(t*{max(60, width // 12)}\\,{width})':"
        f"y={height - 60}:w={max(120, width // 4)}:h=24:"
        f"color=0x33CCFF@1.0:t=fill"
    )
    audio_src = ("anullsrc=channel_layout=stereo:sample_rate=48000" if silent
                 else "sine=frequency=440:sample_rate=48000")
    # loudnorm single-pass brings the tone near -14 LUFS; a pure sine is a
    # test signal, not a loudness reference for real narration.
    audio_filter = "loudnorm=I=-14:TP=-1.5:LRA=11" if not silent else "anull"
    return [
        "ffmpeg", "-hide_banner", "-y",
        "-f", "lavfi", "-i",
        f"color=c=0x10233F:s={width}x{height}:r={fps}:d={duration}",
        "-f", "lavfi", "-i", audio_src,
        "-vf", video_filter, "-af", audio_filter,
        "-t", str(duration),
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-r", str(fps), "-c:a", "aac", "-b:a", "128k", "-shortest",
        output,
    ]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Generate a synthetic 1080x1920/30fps sample MP4 locally "
                    "(test signal only, never publish, delete after use).")
    ap.add_argument("-o", "--output", default="synthetic_sample.mp4",
                    help="output MP4 path (default synthetic_sample.mp4)")
    ap.add_argument("--duration", type=float, default=12.0,
                    help="seconds (default 12; use 26 for cultural length)")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--silent", action="store_true",
                    help="silent audio track (for silence-QC failure tests)")
    args = ap.parse_args(argv)
    if shutil.which("ffmpeg") is None:
        print("error: ffmpeg not found on PATH; install FFmpeg first",
              file=sys.stderr)
        return 2
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    cmd = build_command(args.output, args.duration, args.width,
                        args.height, args.fps, args.silent)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        print(f"error: ffmpeg failed:\n{proc.stderr[-800:]}", file=sys.stderr)
        return 2
    size = Path(args.output).stat().st_size
    print(f"wrote {args.output} ({size} bytes, {args.width}x{args.height}, "
          f"{args.fps} fps, {args.duration}s) — local test signal, "
          f"do not publish or commit")
    return 0


if __name__ == "__main__":
    sys.exit(main())
