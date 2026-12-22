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


_MAX_VOL = re.compile(r"max_volume:\s*(-?[0-9.]+|-inf)\s*dB")


def _probe_audio(path: str) -> tuple[bool, float]:
    """Return (has_audio_stream, duration_s)."""
    if shutil.which("ffprobe") is None:
        return True, 0.0
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format",
         "-of", "json", path], capture_output=True, text=True)
    if proc.returncode != 0:
        return False, 0.0
    data = json.loads(proc.stdout)
    has_audio = any(s.get("codec_type") == "audio" for s in data.get("streams", []))
    dur = float((data.get("format") or {}).get("duration") or 0.0)
    return has_audio, dur


def _parse_max_volume(stderr: str) -> float | None:
    m = _MAX_VOL.search(stderr)
    if not m:
        return None
    raw = m.group(1)
    return -120.0 if raw == "-inf" else float(raw)


def _edge_silences(gaps: list[dict], duration_s: float) -> tuple[float, float]:
    leading = 0.0
    trailing = 0.0
    for g in gaps:
        if g["start_s"] <= 0.05:
            leading = max(leading, g["duration_s"])
        if duration_s > 0 and g["end_s"] >= duration_s - 0.08:
            trailing = max(trailing, g["duration_s"])
    return round(leading, 3), round(trailing, 3)


def measure(path: str, silence_db: float = -45.0, min_silence: float = 0.05) -> dict:
    """Measure audio stream, silence gaps, edge silences, LUFS, and peak."""
    has_audio, duration_s = _probe_audio(path)
    if not has_audio:
        return {
            "has_audio": False,
            "duration_s": round(duration_s, 3),
            "silence_gaps": [],
            "leading_silence_s": None,
            "trailing_silence_s": None,
            "integrated_lufs": None,
            "max_volume_db": None,
        }
    log = _run_ffmpeg(["-i", path, "-af",
                       f"silencedetect=noise={silence_db}dB:d={min_silence}",
                       "-f", "null", "-"])
    gaps = parse_silence_log(log)
    # Catch silence that runs right to EOF without a silence_end line.
    trailing_open = re.findall(r"silence_start:\s*([0-9.]+)", log)
    trailing_ends = re.findall(r"silence_end:\s*([0-9.]+)", log)
    if len(trailing_open) > len(trailing_ends) and duration_s > 0:
        s0 = float(trailing_open[-1])
        gaps.append({"start_s": round(s0, 3), "end_s": round(duration_s, 3),
                     "duration_s": round(max(0.0, duration_s - s0), 3)})
    leading_s, trailing_s = _edge_silences(gaps, duration_s)

    log_ln = _run_ffmpeg(["-i", path, "-af", "loudnorm=print_format=json",
                          "-f", "null", "-"])
    lufs = None
    blocks = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", log_ln, re.S)
    if blocks:
        try:
            raw_i = json.loads(blocks[-1])["input_i"]
            val = float(raw_i)
            lufs = val if val > -90.0 else None
        except (json.JSONDecodeError, KeyError, ValueError):
            lufs = None

    log_vol = _run_ffmpeg(["-i", path, "-af", "volumedetect", "-f", "null", "-"])
    max_vol = _parse_max_volume(log_vol)
    return {
        "has_audio": True,
        "duration_s": round(duration_s, 3),
        "silence_gaps": gaps,
        "leading_silence_s": leading_s,
        "trailing_silence_s": trailing_s,
        "integrated_lufs": lufs,
        "max_volume_db": max_vol,
    }


def evaluate(measured: dict, max_silence: float = 0.22,
             target_lufs: float = -14.0, lufs_tolerance: float = 1.0,
             max_leading_silence: float = 0.50,
             max_trailing_silence: float = 0.35,
             clip_threshold_db: float = -0.1,
             check_internal_gaps: bool = True) -> dict:
    """Judge measurements against the rules. Pure function (testable)."""
    problems: list[str] = []
    if measured.get("has_audio") is False:
        return {**measured, "long_silence_gaps": [],
                "problems": ["no audio stream"], "verdict": "FAIL"}
    dur = float(measured.get("duration_s") or 0.0)
    long_gaps = []
    if check_internal_gaps:
        for g in measured["silence_gaps"]:
            # Trailing tail up to max_trailing_silence is judged separately.
            is_tail = (dur > 0 and g["end_s"] >= dur - 0.08
                       and measured.get("trailing_silence_s") is not None)
            is_lead = (g["start_s"] <= 0.05
                       and measured.get("leading_silence_s") is not None)
            if is_tail or is_lead:
                continue
            if g["duration_s"] > max_silence:
                long_gaps.append(g)
                problems.append(
                    f"silence {g['duration_s']:.2f}s at {g['start_s']:.2f}s "
                    f"> {max_silence}s")
    lead = measured.get("leading_silence_s")
    if lead is not None and lead > max_leading_silence:
        problems.append(
            f"leading silence {lead:.2f}s > {max_leading_silence:.2f}s")
    trail = measured.get("trailing_silence_s")
    if trail is not None and trail > max_trailing_silence:
        problems.append(
            f"trailing silence {trail:.2f}s > {max_trailing_silence:.2f}s")
    max_vol = measured.get("max_volume_db")
    if max_vol is not None and max_vol >= clip_threshold_db:
        problems.append(
            f"audio clipping suspected: max_volume {max_vol:.2f} dB >= {clip_threshold_db:.2f} dB")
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
        description="Check audio stream, silence gaps (<=0.22s), edge silences, clipping, and loudness (-14 LUFS).")
    ap.add_argument("media", help="path to the video/audio file")
    ap.add_argument("--max-silence", type=float, default=0.22,
                    help="max allowed internal silence gap in seconds (default 0.22)")
    ap.add_argument("--max-leading-silence", type=float, default=0.50,
                    help="max leading silence in seconds (default 0.50)")
    ap.add_argument("--max-trailing-silence", type=float, default=0.35,
                    help="max trailing silence in seconds (default 0.35)")
    ap.add_argument("--silence-db", type=float, default=-45.0,
                    help="silence threshold in dB (default -45)")
    ap.add_argument("--target-lufs", type=float, default=-14.0,
                    help="target integrated loudness (default -14)")
    ap.add_argument("--lufs-tolerance", type=float, default=1.0,
                    help="allowed deviation from target in LU (default 1.0)")
    ap.add_argument("--allow-sfx-gaps", action="store_true",
                    help="skip internal silence gap check (for WAITING_FOR_VOICE SFX-only tracks)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = ap.parse_args(argv)
    if not Path(args.media).is_file():
        print(f"error: file not found: {args.media}", file=sys.stderr)
        return 2
    try:
        result = evaluate(
            measure(args.media, args.silence_db),
            args.max_silence, args.target_lufs, args.lufs_tolerance,
            args.max_leading_silence, args.max_trailing_silence,
            check_internal_gaps=not args.allow_sfx_gaps,
        )
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result = {"file": args.media, **result}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"{result['verdict']}: {args.media}")
        print(f"  loudness: {result['integrated_lufs']} LUFS "
              f"(target {args.target_lufs} +/- {args.lufs_tolerance})  "
              f"max_vol: {result.get('max_volume_db')} dB")
        print(f"  lead/tail silence: {result.get('leading_silence_s')}s / "
              f"{result.get('trailing_silence_s')}s  "
              f"internal gaps > {args.max_silence}s: {len(result['long_silence_gaps'])}")
        for p in result["problems"]:
            print(f"  - {p}")
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
