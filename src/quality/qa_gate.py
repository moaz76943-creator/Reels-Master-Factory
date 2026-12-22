#!/usr/bin/env python3
"""Unified Fail-Closed QA Gate orchestrating all deterministic factory checks.

Runs in order on a built reel package:
  1. video_probe      (1080x1920, 30fps, H.264, yuv420p, AAC, faststart, duration)
  2. freeze_detect    (FFmpeg freezedetect >= 0.5s)
  3. motion_audit     (masked static ratio, frozen-behind-caption, zoom-only, loop match)
  4. critic_scene     (pacing / shot length; note continuous animation scenes flagged to verify motion)
  5. audio_qc         (stream present, leading/trailing/internal silences, clipping, -14 LUFS)
  6. subtitle_check   (2-3 words, RTL Arabic, ordering, gaps, no bidi controls)
  7. script_validator (3-text separation, Tashkeel, 1:1 numbers, owner red lines, sources)
  8. rights_gate      (both 'prototype' AND 'publish' evaluated explicitly!)

Clearly separates:
  * technical_gate (deterministic machine checks)
  * rights_gate_prototype
  * rights_gate_publish (fail-closed for commercial monetization)
  * human_review = "REQUIRED_OWNER_SALEEM" (never auto-approved)
  * audience_metrics = "UNKNOWN" (never fabricated)

Exit: 0 = technical_gate PASS and rights_gate_prototype PASS, 1 = FAIL, 2 = error.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.arabic import arabic_tts_lint, script_validator  # noqa: E402
from src.audio import audio_qc  # noqa: E402
from src.quality import (  # noqa: E402
    critic_scene_check,
    freeze_detect,
    motion_audit,
    rights_gate,
    video_probe,
)
from src.subtitles import subtitle_check  # noqa: E402


def run_qa_gate(
    video_path: str,
    spec_path: str,
    rights_path: str,
    cues_path: str,
    kind: str = "cultural",
    require_loop: bool = True,
    allow_sfx_gaps: bool = False,
    contact_sheet: str | None = None,
    shrink_sheet: str | None = None,
    dictionary_path: str | None = None,
) -> dict:
    # 1. Probe
    fs = video_probe.has_faststart(video_path)
    probe_res = video_probe.evaluate(video_probe.probe(video_path), kind=kind, faststart=fs)

    # 2. Freeze detect (>= 0.5s)
    frozen_segs = freeze_detect.detect(video_path, min_duration=0.5)
    freeze_res = {
        "verdict": "PASS_MOTION" if not frozen_segs else "FAIL_STATIC",
        "frozen_segments": frozen_segs,
    }

    # 3. Motion audit + sheets
    motion_res = motion_audit.audit_video(
        video_path,
        require_loop=require_loop,
        contact_sheet=contact_sheet,
        shrink_sheet=shrink_sheet,
    )

    # 4. Scene pacing critic (informational when motion passes)
    scene_res = critic_scene_check.analyse(video_path)

    # 5. Audio QC
    audio_meas = audio_qc.measure(video_path)
    audio_res = audio_qc.evaluate(
        audio_meas,
        check_internal_gaps=not allow_sfx_gaps,
    )

    # 6. Subtitles
    cues = subtitle_check.load_cues(cues_path)
    sub_res = subtitle_check.check(cues)

    # 7. Script + red lines + 1:1 numbers
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    dict_words = (
        arabic_tts_lint.load_dictionary(dictionary_path)
        if dictionary_path and Path(dictionary_path).is_file()
        else None
    )
    script_res = script_validator.validate_spec(spec, dictionary_words=dict_words)

    # 8. Rights gate (evaluate BOTH modes transparently)
    manifest = json.loads(Path(rights_path).read_text(encoding="utf-8"))
    rights_proto = rights_gate.evaluate_manifest(manifest, mode="prototype")
    rights_pub = rights_gate.evaluate_manifest(manifest, mode="publish")

    tech_checks = {
        "video_probe": probe_res["verdict"] == "PASS",
        "freeze_detect": freeze_res["verdict"] == "PASS_MOTION",
        "motion_audit": motion_res["verdict"] == "PASS_MOTION",
        "audio_qc": audio_res["verdict"] == "PASS",
        "subtitle_check": sub_res["verdict"] == "PASS",
        "script_validator": script_res["verdict"] == "PASS",
    }
    tech_pass = all(tech_checks.values())

    return {
        "reel_id": spec.get("reel_id"),
        "video": video_path,
        "technical_gate": "PASS" if tech_pass else "FAIL",
        "technical_checks": tech_checks,
        "rights_gate_prototype": rights_proto["verdict"],
        "rights_gate_publish": rights_pub["verdict"],
        "publish_blockers": rights_pub["blockers"],
        "human_review": "REQUIRED_OWNER_SALEEM",
        "audience_metrics": "UNKNOWN",
        "details": {
            "video_probe": probe_res,
            "freeze_detect": freeze_res,
            "motion_audit": motion_res,
            "scene_pacing": {
                k: scene_res[k]
                for k in ("backend", "scene_count", "cuts_per_10s", "mean_shot_s", "longest_shot_s", "verdict")
            },
            "audio_qc": audio_res,
            "subtitle_check": sub_res,
            "script_validator": script_res,
            "rights_prototype": rights_proto,
            "rights_publish": rights_pub,
        },
    }


def format_markdown(report: dict) -> str:
    lines = [
        f"# QA Gate Report — {report.get('reel_id') or Path(report['video']).name}",
        "",
        f"- **Technical Gate:** `{report['technical_gate']}`",
        f"- **Rights Gate (prototype):** `{report['rights_gate_prototype']}`",
        f"- **Rights Gate (publish/commercial):** `{report['rights_gate_publish']}`",
        f"- **Human Review:** `{report['human_review']}`",
        f"- **Audience Metrics:** `{report['audience_metrics']}`",
        "",
        "| Check | Status | Key metric |",
        "|---|---|---|",
    ]
    d = report["details"]
    vp = d["video_probe"]
    lines.append(
        f"| video_probe | {'PASS' if report['technical_checks']['video_probe'] else 'FAIL'} "
        f"| {vp['width']}x{vp['height']}, {vp['fps']}fps, {vp['video_codec']}/{vp['pix_fmt']}/{vp['audio_codec']}, {vp['duration_s']}s, faststart={vp['faststart']} |"
    )
    fd = d["freeze_detect"]
    lines.append(
        f"| freeze_detect | {'PASS' if report['technical_checks']['freeze_detect'] else 'FAIL'} "
        f"| {len(fd['frozen_segments'])} segments >= 0.5s |"
    )
    ma = d["motion_audit"]
    lines.append(
        f"| motion_audit | {'PASS' if report['technical_checks']['motion_audit'] else 'FAIL'} "
        f"| static={ma['masked_static_ratio']}, hero_px={ma.get('hero_strong_px_mean')}, bg_px={ma.get('bg_strong_px_mean')}, hero_excess={ma.get('hero_excess_px_mean')}, hero_static={ma.get('hero_static_ratio')}, behind_cap={ma['frozen_behind_caption_ratio']}, zoom_suspect={ma['zoom_only_suspect']}, loop_mae={ma['loop_match_mae']} |"
    )
    aq = d["audio_qc"]
    lines.append(
        f"| audio_qc | {'PASS' if report['technical_checks']['audio_qc'] else 'FAIL'} "
        f"| {aq['integrated_lufs']} LUFS, peak={aq['max_volume_db']} dB, lead={aq['leading_silence_s']}s, tail={aq['trailing_silence_s']}s, long_gaps={len(aq['long_silence_gaps'])} |"
    )
    sc = d["subtitle_check"]
    lines.append(
        f"| subtitle_check | {'PASS' if report['technical_checks']['subtitle_check'] else 'FAIL'} "
        f"| {sc['cue_count']} cues, {len(sc['problems'])} problem(s) |"
    )
    sv = d["script_validator"]
    lines.append(
        f"| script_validator | {'PASS' if report['technical_checks']['script_validator'] else 'FAIL'} "
        f"| {sv['beat_count']} beats, {sv['total_tts_words']} words (~{sv['estimated_wpm']} WPM), {len(sv['red_line_hits'])} red-line hits |"
    )
    sp = d["scene_pacing"]
    lines.append(
        f"| scene_pacing (info) | {sp['verdict']} | {sp['scene_count']} cuts ({sp['backend']}), longest={sp['longest_shot_s']}s |"
    )
    if report["publish_blockers"]:
        lines.extend(["", "## Publish / Commercial Blockers"])
        for b in report["publish_blockers"]:
            lines.append(f"- {b}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run all deterministic QA gates on a reel package.")
    ap.add_argument("--video", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--rights", required=True)
    ap.add_argument("--cues", required=True)
    ap.add_argument("--kind", choices=("cultural", "language"), default="cultural")
    ap.add_argument("--no-require-loop", action="store_true")
    ap.add_argument("--allow-sfx-gaps", action="store_true")
    ap.add_argument("--contact-sheet", default=None)
    ap.add_argument("--shrink-sheet", default=None)
    ap.add_argument("--dictionary", default=None)
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--md-out", default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        report = run_qa_gate(
            video_path=args.video,
            spec_path=args.spec,
            rights_path=args.rights,
            cues_path=args.cues,
            kind=args.kind,
            require_loop=not args.no_require_loop,
            allow_sfx_gaps=args.allow_sfx_gaps,
            contact_sheet=args.contact_sheet,
            shrink_sheet=args.shrink_sheet,
            dictionary_path=args.dictionary,
        )
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    md = format_markdown(report)
    if args.md_out:
        Path(args.md_out).write_text(md, encoding="utf-8")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(md)
    ok = (report["technical_gate"] == "PASS") and (report["rights_gate_prototype"] == "PASS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
