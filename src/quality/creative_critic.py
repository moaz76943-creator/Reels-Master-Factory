#!/usr/bin/env python3
"""Harsh deterministic creative & directorial self-critic + A/B version comparator.

Built directly from real failure modes caught in R0001 v1 review:
  1. opening_hold_s / max_composition_hold_s (v1 held its opening composition ~9.6s!)
  2. ui_clutter_score (detects noisy horizontal/vertical card-box edges cluttering hero stage)
  3. transition_ghost_spikes (detects muddy crossfade double-exposure frames like v1 #09 & #11)
  4. phone_270px_focal_contrast (center hero contrast vs periphery at 270x480 phone size)
  5. first_second_kinetic_hook (real hero-stage visual change within t = 0.0..1.5s)

Zero AI quota, pure Python + NumPy + Pillow + FFmpeg.
IMPORTANT: Technical/heuristic PASS NEVER guarantees creative quality or virality!
Audience metrics remain UNKNOWN until real published data arrives.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np


def _extract_frames_rgb(video_path: str, fps: float = 2.0, width: int = 180, height: int = 320) -> np.ndarray:
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error",
        "-i", str(video_path),
        "-vf", f"fps={fps},scale={width}:{height}",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
    ]
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode != 0 or not proc.stdout:
        raise RuntimeError(f"ffmpeg frame extract failed: {proc.stderr.decode(errors='replace')[-400:]}")
    raw = np.frombuffer(proc.stdout, dtype=np.uint8)
    fsize = width * height * 3
    n = len(raw) // fsize
    if n < 2:
        raise RuntimeError(f"too few frames extracted ({n}) from {video_path}")
    return raw[: n * fsize].reshape((n, height, width, 3))


def _luma(rgb: np.ndarray) -> np.ndarray:
    return (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]).astype(np.float32)


def _edge_mag(gray: np.ndarray) -> np.ndarray:
    gx = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
    gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
    return gx + gy


def _block_corr(a: np.ndarray, b: np.ndarray) -> float:
    fa = a.ravel() - float(a.mean())
    fb = b.ravel() - float(b.mean())
    na = float(np.linalg.norm(fa))
    nb = float(np.linalg.norm(fb))
    if na < 1e-3 or nb < 1e-3:
        return 1.0 if abs(na - nb) < 1e-3 else 0.0
    return float(np.dot(fa, fb) / (na * nb))


def analyze_frames_rgb(frames_rgb: np.ndarray, fps: float = 2.0, timing_beats: list[dict] | None = None) -> dict:
    """Pure, testable deterministic creative critic over (N, H, W, 3) uint8 RGB frames."""
    n, h, w, _ = frames_rgb.shape
    gray = _luma(frames_rgb)
    # Exclude bottom caption band (y: 70%..84%) when judging structural composition changes.
    top_y1 = int(h * 0.68)
    stage_gray = gray[:, :top_y1, :]
    stage_edges = np.stack([_edge_mag(f) for f in stage_gray], axis=0)

    # 1. Structural composition holds (comparing 32x24 blurred-like subgrid or edge layout).
    # Downsample stage_gray & stage_edges via block averaging into 16x12 descriptors.
    gh, gw = 16, 12
    bh, bw = max(1, stage_gray.shape[1] // gh), max(1, stage_gray.shape[2] // gw)
    sh_crop = stage_gray[:, : bh * gh, : bw * gw]
    eh_crop = stage_edges[:, : bh * gh, : bw * gw]
    l_desc = sh_crop.reshape(n, gh, bh, gw, bw).mean(axis=(2, 4))
    e_desc = eh_crop.reshape(n, gh, bh, gw, bw).mean(axis=(2, 4))

    # A shot "holds" as long as correlation vs shot anchor stays >= 0.78 on both luma layout and edges.
    anchor_idx = 0
    shot_lengths_s: list[float] = []
    cut_times_s: list[float] = []
    for i in range(1, n):
        lc = _block_corr(l_desc[anchor_idx], l_desc[i])
        ec = _block_corr(e_desc[anchor_idx], e_desc[i])
        if min(lc, ec) < 0.76 or (lc < 0.84 and ec < 0.80):
            shot_lengths_s.append(round((i - anchor_idx) / fps, 2))
            cut_times_s.append(round(i / fps, 2))
            anchor_idx = i
    shot_lengths_s.append(round((n - anchor_idx) / fps, 2))
    opening_hold_s = shot_lengths_s[0]
    max_hold_s = max(shot_lengths_s)

    # 2. UI box clutter score (sharp horizontal+vertical thin edges characteristic of boxes/cards).
    # Measure fraction of pixels in stage (y: 5%..66%) with axis-aligned strong edges >= 26/255.
    y0, y1 = int(h * 0.05), int(h * 0.66)
    clutter_vals = []
    for f in gray[:, y0:y1, :]:
        gx = np.abs(np.diff(f, axis=1, prepend=f[:, :1]))
        gy = np.abs(np.diff(f, axis=0, prepend=f[:1, :]))
        # Cards create long straight runs of horizontal/vertical edges (mean across row/col spikes).
        row_h = (gy > 22.0).mean(axis=1)
        col_v = (gx > 22.0).mean(axis=0)
        box_lines = float((row_h > 0.28).sum() / max(1, f.shape[0]) + (col_v > 0.24).sum() / max(1, f.shape[1]))
        clutter_vals.append(box_lines)
    ui_clutter_score = round(float(np.mean(clutter_vals)), 4)

    # 3. Transition ghost/double-exposure spike detector.
    # During a muddy alpha-fade of two full UI screens, edge density jumps sharply above BOTH neighbors
    # (stacked text + stacked boxes).
    e_density = (stage_edges > 28.0).mean(axis=(1, 2))
    ghost_spikes_s: list[float] = []
    for i in range(1, n - 1):
        base_edge = max(0.02, float(min(e_density[i - 1], e_density[i + 1])))
        peak = float(e_density[i])
        if peak > base_edge * 1.38 and (peak - max(float(e_density[i - 1]), float(e_density[i + 1]))) > 0.015:
            ghost_spikes_s.append(round(i / fps, 2))
    # Also check 2-frame-wide ghost dissolves.
    for i in range(2, n - 2):
        nbr_max = float(max(e_density[i - 2], e_density[i + 2]))
        if float(e_density[i]) > nbr_max * 1.42 and (float(e_density[i]) - nbr_max) > 0.022:
            t_s = round(i / fps, 2)
            if all(abs(t_s - g) > 1.0 for g in ghost_spikes_s):
                ghost_spikes_s.append(t_s)

    # 4. Phone-scale (center vs outer frame) focal contrast.
    # Good mobile framing concentrates luminance/saturation variance in the hero stage (y: 16%..65%, x: 10%..90%).
    hy0, hy1 = int(h * 0.16), int(h * 0.65)
    hx0, hx1 = int(w * 0.10), int(w * 0.90)
    contrasts = []
    for f in gray:
        hero = f[hy0:hy1, hx0:hx1]
        periph = np.concatenate([f[:hy0, :].ravel(), f[int(h * 0.85):, :].ravel()])
        # Contrast ratio: hero dynamic spread (p95 - p15) / max(10, periph std + p90)
        h_spread = float(np.percentile(hero, 95) - np.percentile(hero, 15))
        p_noise = float(np.std(periph))
        contrasts.append(h_spread / max(20.0, 20.0 + p_noise))
    focal_contrast = round(float(np.mean(contrasts)), 3)

    # 5. First-second kinetic hook (hero-stage mean abs pixel delta over t = 0..1.5s).
    k_end = min(n - 1, max(1, int(round(1.5 * fps))))
    first_diffs = [float(np.abs(gray[i + 1, hy0:hy1, hx0:hx1] - gray[i, hy0:hy1, hx0:hx1]).mean() / 255.0)
                   for i in range(k_end)]
    first_sec_delta = round(float(np.mean(first_diffs)), 4)

    flags: list[str] = []
    if opening_hold_s > 4.5:
        flags.append(f"OPENING_STAGNANT: opening composition held {opening_hold_s:.2f}s (> 4.50s)")
    if max_hold_s > 6.5:
        flags.append(f"SHOT_TOO_LONG: max composition hold {max_hold_s:.2f}s (> 6.50s)")
    if ui_clutter_score > 0.08:
        flags.append(f"UI_CLUTTER_HIGH: box-edge clutter {ui_clutter_score:.4f} (> 0.08)")
    if ghost_spikes_s:
        flags.append(f"TRANSITION_GHOST_RISK: {len(ghost_spikes_s)} spike(s) at {ghost_spikes_s}")
    if focal_contrast < 1.8:
        flags.append(f"LOW_FOCAL_CONTRAST: phone-scale center contrast {focal_contrast:.2f} (< 1.80)")
    if first_sec_delta < 0.012:
        flags.append(f"WEAK_HOOK_MOTION: first 1.5s hero delta {first_sec_delta:.4f} (< 0.012)")

    # 6. Optional beat-to-visual transition sync guard.
    beat_sync: dict | None = None
    if timing_beats and len(timing_beats) >= 2:
        details = []
        desynced: list[str] = []
        offsets: list[float] = []
        synced_count = 0
        for b in timing_beats[1:]:
            bid = str(b.get("id", "beat"))
            ts = float(b.get("start_s", b.get("target_start_s", 0.0)))
            near_cut = min((abs(ct - ts) for ct in cut_times_s), default=None)
            local_corrs = [
                min(_block_corr(l_desc[i - 1], l_desc[i + 1]), _block_corr(e_desc[i - 1], e_desc[i + 1]))
                for i in range(1, n - 1)
                if abs(i / fps - ts) <= 0.85
            ]
            min_local_corr = min(local_corrs, default=1.0)
            synced = (near_cut is not None and near_cut <= 0.85) or (min_local_corr < 0.84)
            if synced:
                synced_count += 1
            else:
                desynced.append(bid)
                flags.append(f"BEAT_VISUAL_DESYNC: beat '{bid}' at {ts:.2f}s has no visual transition within ±0.85s")
            if near_cut is not None:
                offsets.append(round(near_cut, 3))
            details.append({
                "id": bid,
                "start_s": round(ts, 3),
                "nearest_cut_offset_s": round(near_cut, 3) if near_cut is not None else None,
                "min_local_corr": round(min_local_corr, 3),
                "synced": synced,
            })
        beat_sync = {
            "beats_checked": len(timing_beats) - 1,
            "synced_beats": synced_count,
            "desynced_beats": desynced,
            "max_offset_s": round(max(offsets), 3) if offsets else None,
            "details": details,
        }

    out = {
        "duration_s": round(n / fps, 2),
        "samples": n,
        "fps_sampled": fps,
        "composition_segments": len(shot_lengths_s),
        "cut_times_s": cut_times_s,
        "shot_lengths_s": shot_lengths_s,
        "opening_hold_s": opening_hold_s,
        "max_composition_hold_s": max_hold_s,
        "ui_clutter_score": ui_clutter_score,
        "transition_ghost_spikes_s": ghost_spikes_s,
        "phone_focal_contrast": focal_contrast,
        "first_second_kinetic_hook": first_sec_delta,
        "flags": flags,
        "verdict": "PASS_DIRECTORIAL_HEURISTICS" if not flags else "WARN_CREATIVE_DEFECTS",
        "note": "Heuristics catch known failure modes only; they NEVER prove creative mastery or virality.",
        "audience_metrics": "UNKNOWN",
    }
    if beat_sync is not None:
        out["beat_sync"] = beat_sync
    return out


def analyze_video(video_path: str, fps: float = 2.0, timing_beats: list[dict] | None = None) -> dict:
    frames = _extract_frames_rgb(video_path, fps=fps, width=180, height=320)
    res = analyze_frames_rgb(frames, fps=fps, timing_beats=timing_beats)
    res["video"] = str(video_path)
    return res


def compare_reports(curr: dict, prev: dict) -> dict:
    def _delta(key: str) -> float:
        return round(float(curr[key]) - float(prev[key]), 4)

    return {
        "prev_video": prev.get("video"),
        "curr_video": curr.get("video"),
        "deltas": {
            "opening_hold_s": _delta("opening_hold_s"),
            "max_composition_hold_s": _delta("max_composition_hold_s"),
            "composition_segments": int(curr["composition_segments"]) - int(prev["composition_segments"]),
            "ui_clutter_score": _delta("ui_clutter_score"),
            "transition_ghost_count": len(curr["transition_ghost_spikes_s"]) - len(prev["transition_ghost_spikes_s"]),
            "phone_focal_contrast": _delta("phone_focal_contrast"),
            "first_second_kinetic_hook": _delta("first_second_kinetic_hook"),
        },
        "prev": {k: prev[k] for k in ("opening_hold_s", "max_composition_hold_s", "composition_segments",
                                      "ui_clutter_score", "phone_focal_contrast", "first_second_kinetic_hook", "flags")},
        "curr": {k: curr[k] for k in ("opening_hold_s", "max_composition_hold_s", "composition_segments",
                                      "ui_clutter_score", "phone_focal_contrast", "first_second_kinetic_hook", "flags")},
    }


def format_markdown(report: dict, diff: dict | None = None) -> str:
    lines = [
        f"# Creative Self-Critic Report — `{Path(report.get('video', 'video')).name}`",
        "",
        f"- **Heuristic Verdict:** `{report['verdict']}`",
        "- **Important:** Technical / heuristic PASS is **NOT** proof of creative greatness or virality.",
        f"- **Audience Metrics:** `{report['audience_metrics']}`",
        "",
        "## Detected Defects (Flaws First)",
    ]
    if report["flags"]:
        for fl in report["flags"]:
            lines.append(f"- [ ] {fl}")
    else:
        lines.append("- None triggered by deterministic heuristics (still requires harsh human visual review!).")

    lines.extend([
        "",
        "## Quantitative Signals",
        "| Metric | Value | Target |",
        "|---|---|---|",
        f"| Opening composition hold | `{report['opening_hold_s']}s` | `<= 4.5s` |",
        f"| Max composition hold | `{report['max_composition_hold_s']}s` | `<= 6.5s` |",
        f"| Composition segments | `{report['composition_segments']}` | `>= 6` for 30-40s |",
        f"| UI box-edge clutter | `{report['ui_clutter_score']}` | `<= 0.08` |",
        f"| Transition ghost spikes | `{len(report['transition_ghost_spikes_s'])}` ({report['transition_ghost_spikes_s']}) | `0` |",
        f"| Phone focal contrast | `{report['phone_focal_contrast']}` | `>= 1.8` |",
        f"| First 1.5s hero delta | `{report['first_second_kinetic_hook']}` | `>= 0.012` |",
    ])
    if report.get("beat_sync"):
        bs = report["beat_sync"]
        lines.append(
            f"| Beat-to-visual sync | `{bs['synced_beats']}/{bs['beats_checked']}` "
            f"(max offset `{bs['max_offset_s']}s`, desynced={bs['desynced_beats']}) | `all synced (±0.85s)` |"
        )
    lines.append(f"| Shot lengths (s) | `{report['shot_lengths_s']}` | varied |")
    if diff:
        p, c, d = diff["prev"], diff["curr"], diff["deltas"]
        lines.extend([
            "",
            "## A/B Comparison vs Previous Version",
            "| Metric | Previous | Current | Delta |",
            "|---|---|---|---|",
            f"| opening_hold_s | {p['opening_hold_s']}s | {c['opening_hold_s']}s | {d['opening_hold_s']:+.2f}s |",
            f"| max_composition_hold_s | {p['max_composition_hold_s']}s | {c['max_composition_hold_s']}s | {d['max_composition_hold_s']:+.2f}s |",
            f"| composition_segments | {p['composition_segments']} | {c['composition_segments']} | {d['composition_segments']:+d} |",
            f"| ui_clutter_score | {p['ui_clutter_score']} | {c['ui_clutter_score']} | {d['ui_clutter_score']:+.4f} |",
            f"| transition_ghost_count | — | {len(report['transition_ghost_spikes_s'])} | {d['transition_ghost_count']:+d} |",
            f"| phone_focal_contrast | {p['phone_focal_contrast']} | {c['phone_focal_contrast']} | {d['phone_focal_contrast']:+.3f} |",
            f"| first_second_kinetic_hook | {p['first_second_kinetic_hook']} | {c['first_second_kinetic_hook']} | {d['first_second_kinetic_hook']:+.4f} |",
        ])
    return "\n".join(lines) + "\n"


def _load_timing_beats(timing_path: str | None) -> list[dict] | None:
    if not timing_path:
        return None
    data = json.loads(Path(timing_path).read_text(encoding="utf-8"))
    return data.get("beats") or None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Harsh deterministic creative self-critic & A/B comparator.")
    ap.add_argument("video", help="path to MP4 video")
    ap.add_argument("--compare-prev", default=None, help="previous version MP4 for A/B comparison")
    ap.add_argument("--timing", default=None, help="optional timing_plan.json to verify beat-to-visual sync")
    ap.add_argument("--fps", type=float, default=2.0)
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--md-out", default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        beats = _load_timing_beats(args.timing)
        report = analyze_video(args.video, fps=args.fps, timing_beats=beats)
        diff = None
        if args.compare_prev:
            prev_report = analyze_video(args.compare_prev, fps=args.fps, timing_beats=beats)
            diff = compare_reports(report, prev_report)
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    payload = {"report": report, "comparison": diff} if diff else report
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md = format_markdown(report, diff)
    if args.md_out:
        Path(args.md_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.md_out).write_text(md, encoding="utf-8")
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(md)
    return 0 if not report["flags"] else 1


if __name__ == "__main__":
    sys.exit(main())
