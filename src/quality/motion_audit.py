#!/usr/bin/env python3
"""Deterministic motion, anti-slideshow, zoom-only, loop-match, and sheet generator.

Uses FFmpeg + NumPy + Pillow (no OpenCV required) to catch failure modes from
MUSE-01 and MUSE-02 error databases:
  * masked_static_ratio (>0.10 flags slideshow, masking caption band y=65-84%)
  * static_run_gt_0_5s (consecutive near-identical masked frame steps)
  * frozen_behind_caption_ratio (>0.05 catches static image hiding behind moving captions)
  * camera_shift_median via 2D FFT phase correlation + element_residual_motion
    (zoom/pan-only fake motion detection)
  * first_0_5s / 1s / 3s / 5s motion metrics (report only, no blind gate)
  * loop_match_mae between first and last frame outside caption band
  * Optional 12-frame labeled contact sheet and 270px-wide shrink clarity sheet

Exit: 0 = PASS_MOTION, 1 = FAIL_MOTION_AUDIT, 2 = error.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SAMPLE_W, SAMPLE_H = 270, 480
SAMPLE_FPS = 4.0  # 0.25s step so runs > 0.5s are caught with fine resolution
CAP_Y0_FRAC, CAP_Y1_FRAC = 0.65, 0.84


def _stream_frames(path: str, width: int = SAMPLE_W, height: int = SAMPLE_H,
                   fps: float = SAMPLE_FPS, color: bool = False) -> np.ndarray:
    pix = "rgb24" if color else "gray"
    ch = 3 if color else 1
    cmd = [
        "ffmpeg", "-v", "error", "-i", path,
        "-vf", f"fps={fps},scale={width}:{height}",
        "-f", "rawvideo", "-pix_fmt", pix, "-",
    ]
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg decode failed: {proc.stderr.decode(errors='replace')[-400:]}")
    raw = proc.stdout
    frame_bytes = width * height * ch
    count = len(raw) // frame_bytes
    if count == 0:
        return np.empty((0, height, width, ch) if color else (0, height, width), dtype=np.uint8)
    arr = np.frombuffer(raw[:count * frame_bytes], dtype=np.uint8)
    return arr.reshape((count, height, width, ch) if color else (count, height, width))


def _phase_shift(prev: np.ndarray, curr: np.ndarray) -> tuple[float, float]:
    """Estimate global (dy, dx) pixel shift via normalized 2D FFT phase correlation."""
    p = prev.astype(np.float32) - float(prev.mean())
    c = curr.astype(np.float32) - float(curr.mean())
    if p.std() < 1e-3 or c.std() < 1e-3:
        return 0.0, 0.0
    h, w = p.shape
    win = np.outer(np.hanning(h), np.hanning(w)).astype(np.float32)
    f1 = np.fft.rfft2(p * win)
    f2 = np.fft.rfft2(c * win)
    cps = f1 * np.conj(f2)
    mag = np.abs(cps)
    cps /= np.maximum(mag, 1e-6)
    cc = np.fft.irfft2(cps, s=(h, w))
    iy, ix = np.unravel_index(int(np.argmax(cc)), cc.shape)
    if iy > h // 2:
        iy -= h
    if ix > w // 2:
        ix -= w
    return float(iy), float(ix)


def _shift_residual_ratio(prev: np.ndarray, curr: np.ndarray, dy: float, dx: float) -> float:
    """Return ratio of diff AFTER reversing global shift vs raw diff (<0.35 = true pan-only)."""
    idy, idx = int(round(dy)), int(round(dx))
    if idy == 0 and idx == 0:
        return 1.0
    h, w = prev.shape
    my, mx = max(2, h // 10), max(2, w // 10)
    if abs(idy) >= h // 3 or abs(idx) >= w // 3:
        return 1.0
    shifted = np.roll(np.roll(prev, -idy, axis=0), -idx, axis=1)
    y0, y1 = max(my, abs(idy)), h - max(my, abs(idy))
    x0, x1 = max(mx, abs(idx)), w - max(mx, abs(idx))
    base = float(np.mean(np.abs(curr[y0:y1, x0:x1].astype(np.float32) - prev[y0:y1, x0:x1].astype(np.float32))))
    if base < 0.5:
        return 1.0
    res = float(np.mean(np.abs(curr[y0:y1, x0:x1].astype(np.float32) - shifted[y0:y1, x0:x1].astype(np.float32))))
    return res / base


def _smooth3(arr: np.ndarray) -> np.ndarray:
    a = arr.astype(np.float32)
    return (
        a[1:-1, 1:-1] + a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]
        + a[:-2, :-2] + a[:-2, 2:] + a[2:, :-2] + a[2:, 2:]
    ) / 9.0


def _scale_probe_diff(prev_full: np.ndarray, curr_full: np.ndarray,
                      mask_y1: int) -> tuple[float, float]:
    """Detect pure center-zoom over the FULL frame center using sub-pixel affine warp."""
    h, w = prev_full.shape
    cx, cy = w * 0.5, h * 0.5
    my, mx = max(2, h // 12), max(2, w // 10)
    p_s = _smooth3(prev_full)
    c_s = _smooth3(curr_full)
    ry1 = max(my + 1, mask_y1 - 1)
    p_roi = p_s[my:ry1, mx:w - 2 - mx]
    c_roi = c_s[my:ry1, mx:w - 2 - mx]
    base = float(np.mean(np.abs(c_roi - p_roi)))
    if base < 0.8:
        return base, 1.0
    best_ratio = 1.0
    prev_img = Image.fromarray(prev_full)
    # Test sub-pixel uniform center-zoom factors via Pillow AFFINE transform.
    for s in (1.005, 1.010, 1.015, 1.020, 1.030, 1.045, 0.995, 0.990, 0.985, 0.975):
        inv = 1.0 / s
        tx = cx * (1.0 - inv)
        ty = cy * (1.0 - inv)
        warped = np.asarray(
            prev_img.transform((w, h), Image.AFFINE, (inv, 0, tx, 0, inv, ty), Image.BILINEAR),
            dtype=np.uint8,
        )
        w_s = _smooth3(warped)
        w_roi = w_s[my:ry1, mx:w - 2 - mx]
        res = float(np.mean(np.abs(c_roi - w_roi)))
        best_ratio = min(best_ratio, res / base)
    return base, best_ratio


def _extract_exact_frame(path: str, time_s: float, width: int = SAMPLE_W,
                         height: int = SAMPLE_H) -> np.ndarray | None:
    cmd = [
        "ffmpeg", "-v", "error", "-ss", f"{max(0.0, time_s):.3f}", "-i", path,
        "-frames:v", "1", "-vf", f"scale={width}:{height}",
        "-f", "rawvideo", "-pix_fmt", "gray", "-",
    ]
    proc = subprocess.run(cmd, capture_output=True)
    expected = width * height
    if proc.returncode != 0 or len(proc.stdout) < expected:
        return None
    return np.frombuffer(proc.stdout[:expected], dtype=np.uint8).reshape(height, width)


def _probe_duration(path: str) -> float:
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", path], capture_output=True, text=True)
    try:
        return float(proc.stdout.strip())
    except ValueError:
        return 0.0


def analyze_frames(
    frames: np.ndarray,
    fps: float = SAMPLE_FPS,
    static_thresh: float = 0.004,
    max_static_ratio: float = 0.10,
    max_frozen_behind_cap: float = 0.05,
    max_static_run_s: float = 0.50,
    max_loop_mae: float = 18.0,
    require_loop: bool = False,
    hero_diff_px: int = 24,
    min_hero_excess: float = 0.008,
    max_hero_static_ratio: float = 0.15,
    max_hero_static_run_s: float = 1.00,
) -> dict:
    """Analyze grayscale frame array (N, H, W) uint8. Pure function (testable)."""
    n, h, w = frames.shape
    if n < 2:
        return {"verdict": "FAIL_MOTION_AUDIT", "problems": ["fewer than 2 sampled frames"], "samples": 0}

    cap_y0, cap_y1 = int(h * CAP_Y0_FRAC), int(h * CAP_Y1_FRAC)
    hero_y0, hero_y1 = int(h * 0.22), int(h * 0.64)
    hero_x0, hero_x1 = int(w * 0.08), int(w * 0.92)
    bg_y0, bg_y1 = int(h * 0.85), int(h * 0.98)

    mask = np.ones((h, w), dtype=np.float32)
    mask[cap_y0:cap_y1, :] = 0.0
    mask_sum = float(mask.sum())

    masked_vals, cap_vals, shifts, pan_ratios, zoom_ratios = [], [], [], [], []
    hero_strong_vals, bg_strong_vals, hero_excess_vals = [], [], []
    max_run_steps = 0
    cur_run = 0
    max_hero_run_steps = 0
    cur_hero_run = 0
    step_s = 1.0 / fps

    for i in range(1, n):
        prev, curr = frames[i - 1], frames[i]
        abs_diff_u8 = np.abs(curr.astype(np.int16) - prev.astype(np.int16))
        diff = abs_diff_u8.astype(np.float32) / 255.0
        masked = float((diff * mask).sum() / mask_sum)
        cap_m = float(diff[cap_y0:cap_y1, :].mean())
        masked_vals.append(masked)
        cap_vals.append(cap_m)
        if masked < static_thresh:
            cur_run += 1
            max_run_steps = max(max_run_steps, cur_run)
        else:
            cur_run = 0

        # Anti-cheat Hero vs Background strong pixel change (delta >= 24/255).
        if h >= 200:
            h_strong = float((abs_diff_u8[hero_y0:hero_y1, hero_x0:hero_x1] >= hero_diff_px).mean())
            b_strong = float((abs_diff_u8[bg_y0:bg_y1, :] >= hero_diff_px).mean())
            excess = h_strong - b_strong
            hero_strong_vals.append(h_strong)
            bg_strong_vals.append(b_strong)
            hero_excess_vals.append(excess)
            if excess < min_hero_excess:
                cur_hero_run += 1
                max_hero_run_steps = max(max_hero_run_steps, cur_hero_run)
            else:
                cur_hero_run = 0

        # Sample shift & zoom test every 2nd step for speed while keeping high coverage.
        if i % 2 == 1:
            dy, dx = _phase_shift(prev[:cap_y0, :], curr[:cap_y0, :])
            shifts.append(float(np.hypot(dx, dy)) / w)
            pan_ratios.append(_shift_residual_ratio(prev[:cap_y0, :], curr[:cap_y0, :], dy, dx))
            _, zr = _scale_probe_diff(prev, curr, cap_y0)
            zoom_ratios.append(zr)

    m_arr = np.array(masked_vals, dtype=np.float32)
    c_arr = np.array(cap_vals, dtype=np.float32)
    s_arr = np.array(shifts, dtype=np.float32) if shifts else np.array([0.0])
    p_arr = np.array(pan_ratios, dtype=np.float32) if pan_ratios else np.array([1.0])
    z_arr = np.array(zoom_ratios, dtype=np.float32) if zoom_ratios else np.array([1.0])

    masked_static_ratio = float((m_arr < static_thresh).mean())
    frozen_behind_cap = float(((m_arr < static_thresh) & (c_arr >= static_thresh)).mean())
    max_static_run = round(max_run_steps * step_s, 3)
    cam_shift_med = float(np.median(s_arr))
    pan_residual_med = float(np.median(p_arr))
    zoom_residual_med = float(np.median(z_arr))

    hero_strong_mean = float(np.mean(hero_strong_vals)) if hero_strong_vals else None
    bg_strong_mean = float(np.mean(bg_strong_vals)) if bg_strong_vals else None
    hero_excess_mean = float(np.mean(hero_excess_vals)) if hero_excess_vals else None
    hero_static_ratio = (
        float((np.array(hero_excess_vals, dtype=np.float32) < min_hero_excess).mean())
        if hero_excess_vals else None
    )
    max_hero_static_run = round(max_hero_run_steps * step_s, 3) if hero_excess_vals else None

    # True pan-only fake: large global shift AND shifting frame back cancels >65% of diff.
    shift_suspect = (cam_shift_med > 0.012) and (pan_residual_med < 0.35)
    # True zoom-only fake: uniform full-frame scale cancels >55% of frame diff consistently.
    scale_suspect = (float(m_arr.mean()) > 0.004) and (zoom_residual_med < 0.45)
    zoom_only_suspect = bool(shift_suspect or scale_suspect)

    # Loop match (frame 0 vs final frame, excluding caption band).
    loop_mae = float(np.mean(np.abs(frames[0][:cap_y0, :].astype(np.float32)
                                    - frames[-1][:cap_y0, :].astype(np.float32))))

    def window_mean(sec: float) -> float | None:
        idx = int(round(sec * fps))
        if idx <= 0:
            return None
        sl = m_arr[:min(idx, len(m_arr))]
        return round(float(sl.mean()), 4) if len(sl) else None

    problems: list[str] = []
    if masked_static_ratio > max_static_ratio:
        problems.append(
            f"masked_static_ratio {masked_static_ratio:.3f} > {max_static_ratio:.2f} (slideshow risk)"
        )
    if max_static_run > max_static_run_s:
        problems.append(
            f"static run {max_static_run:.2f}s > {max_static_run_s:.2f}s (outside caption band)"
        )
    if frozen_behind_cap > max_frozen_behind_cap:
        problems.append(
            f"frozen_behind_caption_ratio {frozen_behind_cap:.3f} > {max_frozen_behind_cap:.2f}"
        )
    if zoom_only_suspect:
        problems.append(
            f"zoom_only_suspect (camera_shift_median={cam_shift_med:.4f}, "
            f"zoom_residual_ratio={zoom_residual_med:.3f})"
        )
    if hero_static_ratio is not None and not zoom_only_suspect:
        if hero_static_ratio > max_hero_static_ratio:
            problems.append(
                f"hero_static_ratio {hero_static_ratio:.3f} > {max_hero_static_ratio:.2f} "
                f"(background motion masking static hero! excess_mean={hero_excess_mean:.4f})"
            )
        if max_hero_static_run is not None and max_hero_static_run > max_hero_static_run_s:
            problems.append(
                f"hero static run {max_hero_static_run:.2f}s > {max_hero_static_run_s:.2f}s "
                f"(delta>={hero_diff_px} excess<{min_hero_excess:.3f})"
            )
    if require_loop and loop_mae > max_loop_mae:
        problems.append(
            f"loop_match_mae {loop_mae:.2f} > {max_loop_mae:.2f} (start/end frame mismatch)"
        )

    return {
        "samples": int(len(masked_vals)),
        "sample_fps": fps,
        "masked_motion_mean": round(float(m_arr.mean()), 4),
        "masked_static_ratio": round(masked_static_ratio, 3),
        "max_static_run_s": max_static_run,
        "caption_motion_mean": round(float(c_arr.mean()), 4),
        "frozen_behind_caption_ratio": round(frozen_behind_cap, 3),
        "hero_strong_px_mean": round(hero_strong_mean, 4) if hero_strong_mean is not None else None,
        "bg_strong_px_mean": round(bg_strong_mean, 4) if bg_strong_mean is not None else None,
        "hero_excess_px_mean": round(hero_excess_mean, 4) if hero_excess_mean is not None else None,
        "hero_static_ratio": round(hero_static_ratio, 3) if hero_static_ratio is not None else None,
        "max_hero_static_run_s": max_hero_static_run,
        "camera_shift_median": round(cam_shift_med, 4),
        "zoom_residual_ratio_median": round(zoom_residual_med, 3),
        "zoom_only_suspect": zoom_only_suspect,
        "first_0_5s_motion": window_mean(0.5),
        "first_1s_motion": window_mean(1.0),
        "first_3s_motion": window_mean(3.0),
        "first_5s_motion": window_mean(5.0),
        "loop_match_mae": round(loop_mae, 2),
        "problems": problems,
        "verdict": "PASS_MOTION" if not problems else "FAIL_MOTION_AUDIT",
    }


def make_contact_sheets(video_path: str, contact_out: str | None = None,
                        shrink_out: str | None = None, count: int = 12) -> None:
    """Create labeled 12-frame contact sheet and 270px-wide shrink clarity sheet."""
    dur = _probe_duration(video_path)
    if dur <= 0:
        raise RuntimeError(f"cannot determine duration for {video_path}")
    times = [0.0] + [dur * i / (count - 1) for i in range(1, count - 1)] + [max(0.0, dur - 0.05)]
    tiles: list[tuple[float, Image.Image]] = []
    for t in times:
        cmd = [
            "ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", video_path,
            "-frames:v", "1", "-vf", "scale=270:480",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ]
        proc = subprocess.run(cmd, capture_output=True)
        if proc.returncode == 0 and len(proc.stdout) >= 270 * 480 * 3:
            img = Image.frombytes("RGB", (270, 480), proc.stdout[:270 * 480 * 3])
            tiles.append((t, img))
    if not tiles:
        raise RuntimeError("no frames extracted for contact sheet")

    font = ImageFont.load_default()
    if contact_out:
        cols, rows = 4, (len(tiles) + 3) // 4
        pad = 12
        sheet = Image.new("RGB", (cols * 270 + (cols + 1) * pad, rows * 510 + (rows + 1) * pad), (10, 15, 28))
        draw = ImageDraw.Draw(sheet)
        for idx, (t, im) in enumerate(tiles):
            r, c = divmod(idx, cols)
            x = pad + c * (270 + pad)
            y = pad + r * (510 + pad)
            sheet.paste(im, (x, y))
            draw.rectangle([x, y + 480, x + 270, y + 506], fill=(18, 28, 46))
            draw.text((x + 8, y + 486), f"#{idx+1:02d}  t={t:05.2f}s", fill=(226, 232, 240), font=font)
        Path(contact_out).parent.mkdir(parents=True, exist_ok=True)
        sheet.save(contact_out, quality=92)

    if shrink_out:
        # 270x480 actual small-phone viewing tiles (4 key moments side by side).
        pick_indices = [0, len(tiles) // 3, (2 * len(tiles)) // 3, len(tiles) - 1]
        picked = [tiles[min(i, len(tiles) - 1)] for i in pick_indices]
        pad = 16
        sh = Image.new("RGB", (len(picked) * 270 + (len(picked) + 1) * pad, 520), (8, 12, 22))
        draw = ImageDraw.Draw(sh)
        for idx, (t, im) in enumerate(picked):
            x = pad + idx * (270 + pad)
            sh.paste(im, (x, 26))
            draw.text((x + 8, 6), f"270px  t={t:.2f}s", fill=(250, 204, 21), font=font)
        Path(shrink_out).parent.mkdir(parents=True, exist_ok=True)
        sh.save(shrink_out, quality=92)


def audit_video(path: str, require_loop: bool = False,
                contact_sheet: str | None = None,
                shrink_sheet: str | None = None) -> dict:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg not found on PATH")
    t0 = time.time()
    frames = _stream_frames(path)
    result = analyze_frames(frames, require_loop=require_loop)
    # Replace final frame loop check with exact t=0 and t=end-0.05s frames for accuracy.
    dur = _probe_duration(path)
    if dur > 0.2:
        f0 = _extract_exact_frame(path, 0.0)
        fe = _extract_exact_frame(path, max(0.0, dur - 0.05))
        if f0 is not None and fe is not None:
            cap_y0 = int(SAMPLE_H * CAP_Y0_FRAC)
            exact_mae = float(np.mean(np.abs(f0[:cap_y0, :].astype(np.float32)
                                             - fe[:cap_y0, :].astype(np.float32))))
            result["loop_match_mae"] = round(exact_mae, 2)
    if contact_sheet or shrink_sheet:
        make_contact_sheets(path, contact_sheet, shrink_sheet)
    result["file"] = path
    result["duration_s"] = round(dur, 3)
    result["runtime_sec"] = round(time.time() - t0, 2)
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Audit continuous motion, anti-slideshow, zoom-only fake motion, and loop match."
    )
    ap.add_argument("video", help="path to video file")
    ap.add_argument("--require-loop", action="store_true",
                    help="fail if start and end frames diverge outside caption band")
    ap.add_argument("--contact-sheet", default=None, help="optional path to save 12-frame contact sheet")
    ap.add_argument("--shrink-sheet", default=None, help="optional path to save 270px shrink clarity sheet")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = ap.parse_args(argv)
    if not Path(args.video).is_file():
        print(f"error: file not found: {args.video}", file=sys.stderr)
        return 2
    try:
        report = audit_video(args.video, args.require_loop, args.contact_sheet, args.shrink_sheet)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"{report['verdict']}: {args.video} "
              f"(static={report['masked_static_ratio']}, behind_cap={report['frozen_behind_caption_ratio']}, "
              f"max_run={report['max_static_run_s']}s, zoom_suspect={report['zoom_only_suspect']}, "
              f"loop_mae={report['loop_match_mae']})")
        for p in report["problems"]:
            print(f"  - {p}")
    return 0 if report["verdict"] == "PASS_MOTION" else 1


if __name__ == "__main__":
    sys.exit(main())
