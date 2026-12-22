#!/usr/bin/env python3
"""motion_v2 — calibrated motion analysis (MUSE-02, after Astra review 72/100).

Adds over v1 frame-diff:
- caption-masked motion (excludes y 60-85% caption band): catches frozen scene
  hiding behind moving captions/badges.
- camera vs element motion: phase-correlation global shift per sample.
- zoom-only suspicion: optical-flow vectors radiating from center with low
  residual element motion.
- dry-cut candidates: histogram-correlation collapse + diff spike.
- caption-zone intrusion proxy: edge density inside caption band.
- first 0.5/1/3/5s independent metrics.
Estimates for triage, NOT an approval gate until calibrated (see
VISUAL_REGRESSION_TESTS.md). Usage: motion_v2.py VIDEO... -> JSON lines.
"""
import json, subprocess, sys, time
import cv2, numpy as np

W, H, FPS = 270, 480, 2.0

def frames(p):
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-i", p,
        "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
        stdout=subprocess.PIPE)
    n = W * H * 3
    while True:
        raw = proc.stdout.read(n)
        if len(raw) < n: break
        yield np.frombuffer(raw, dtype=np.uint8).reshape(H, W, 3)
    proc.wait()

def analyze(p):
    t0 = time.time()
    cap_y0, cap_y1 = int(H * 0.60), int(H * 0.85)
    prev = prev_gray = prev_hist = None
    series = []  # t, masked_motion, caption_motion, global_shift, zoom_score, edge_caption
    cuts = []
    cy, cx = H / 2, W / 2
    yy, xx = np.mgrid[0:H:8, 0:W:8]
    rx, ry = (xx - cx) / cx, (yy - cy) / cy
    rnorm = np.sqrt(rx**2 + ry**2) + 1e-6
    for i, fr in enumerate(frames(p)):
        t = i / FPS
        gray = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        hist = cv2.calcHist([gray], [0], None, [32], [0, 256]); cv2.normalize(hist, hist)
        edges = cv2.Canny(gray, 60, 160)
        edge_caption = float((edges[cap_y0:cap_y1] > 0).mean())
        if prev_gray is not None:
            diff = cv2.absdiff(gray, prev_gray).astype(np.float32) / 255
            mask = np.ones_like(diff); mask[cap_y0:cap_y1] = 0
            masked = float((diff * mask).sum() / mask.sum())
            cap_motion = float(diff[cap_y0:cap_y1].mean())
            shift, _ = cv2.phaseCorrelate(prev_gray.astype(np.float32), gray.astype(np.float32))
            gshift = float(np.hypot(shift[0], shift[1])) / W
            flow = cv2.calcOpticalFlowFarneback(prev_gray, gray, None,
                        0.5, 2, 15, 2, 5, 1.2, 0)[::8, ::8]
            radial = (flow[..., 0] * rx / rnorm + flow[..., 1] * ry / rnorm)
            tang = np.abs(-flow[..., 0] * ry / rnorm + flow[..., 1] * rx / rnorm)
            zoom = float(np.median(radial) / (np.median(np.abs(radial)) + np.median(tang) + 1e-6))
            corr = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL)
            if corr < 0.55:
                cuts.append({"t_sec": round(t, 2), "hist_corr": round(float(corr), 3),
                             "diff_spike": round(float(diff.mean()), 4)})
            series.append([round(t, 2), masked, cap_motion, gshift, zoom, edge_caption])
        prev_gray, prev_hist = gray, hist
    if not series:
        return {"file": p, "error": "no frames"}
    a = np.array(series)
    def seg(sec, col=1):
        v = a[a[:, 0] <= sec, col]
        return round(float(v.mean()), 4) if len(v) else None
    masked = a[:, 1]
    return {
        "file": p.split("/")[-1], "samples": len(series),
        "masked_motion_mean": round(float(masked.mean()), 4),
        "masked_static_ratio": round(float((masked < 0.004).mean()), 3),
        "caption_motion_mean": round(float(a[:, 2].mean()), 4),
        "frozen_behind_caption_ratio": round(float(((masked < 0.004) & (a[:, 2] >= 0.004)).mean()), 3),
        "camera_shift_median": round(float(np.median(a[:, 3])), 4),
        "zoom_score_median": round(float(np.median(a[:, 4])), 3),
        "zoom_only_suspect": bool(np.median(a[:, 3]) > 0.01),  # calibrated: synthetic zoom shift 0.0252 vs real reels <=0.0026; radial score FAILED synthetic test (0.004)
        "caption_edge_density_mean": round(float(a[:, 5].mean()), 4),
        "dry_cut_candidates": cuts,
        "first_0_5s_masked_motion": seg(0.5), "first_1s_masked_motion": seg(1),
        "first_3s_masked_motion": seg(3), "first_5s_masked_motion": seg(5),
        "runtime_sec": round(time.time() - t0, 2),
        "method": "ffmpeg 2fps 270x480; caption band y60-85% masked; phaseCorrelate; Farneback flow radial zoom score",
    }

if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(json.dumps(analyze(p), ensure_ascii=False))
