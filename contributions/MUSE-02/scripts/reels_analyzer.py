#!/usr/bin/env python3
"""reels_analyzer — local, low-AI analysis of reel videos (MUSE-02, 2026-12-22).

Tier 1 (all files): inventory, sha256 dedupe, ffprobe technical metadata.
Tier 2 (unique, non-fragment, >=3s): sampled motion/visual metrics via OpenCV
  (frame-diff motion, static ratio, black ratio, brightness/contrast/color,
   histogram scene cuts, freeze segments) + audio metrics via ffmpeg
  (loudness LUFS/true-peak, silence segments, mean/max volume).
Resume: results cached in a JSON state file keyed by sha256+analyzer version;
unchanged files are skipped. Errors are recorded per file, never fatal.

Usage:
  reels_analyzer.py inventory ROOT... --out DIR
  reels_analyzer.py analyze --index DIR/REELS_INDEX.json --out DIR [--limit N] [--tier2-min-sec 3]
  reels_analyzer.py contact-sheet VIDEO OUT.jpg [--frames 12]
Units: seconds, MB, LUFS. Unknown values are null in JSON / UNKNOWN in reports.
"""
import argparse, csv, hashlib, json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ANALYZER_VERSION = "1.0.0"
ACCOUNT_ID = "MUSE-02"
EXTS = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}
SKIP_DIRS = {".hatch-browser", "agents", "node_modules", ".git", "venv", "tools-venv",
             "scenedetect-venv", "reels-analyzer-venv", "__pycache__"}


def sha256_of(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def category(rel: str) -> str:
    r = rel.lower()
    if "partial_movie_files" in r: return "manim_partial_fragment"
    if "/archive/" in r or r.startswith("archive/"): return "archive"
    if "qualification" in r: return "qualification_experiment"
    if "voice-test" in r or "voice_test" in r or "voice-lab" in r: return "voice_test"
    if "publish" in r: return "publish_candidate"
    if "-project/" in r: return "project_clip"
    if "/simple/" in r: return "simple_final_or_draft"
    if "deep-focus" in r or "deep_focus" in r: return "deep_focus"
    if "test" in r: return "test"
    return "other"


def group_key(rel: str) -> str:
    """Same idea, different versions -> same group. Strip version suffixes."""
    stem = Path(rel).stem.lower()
    stem = re.sub(r"[-_ ]?v\d+$", "", stem)
    stem = re.sub(r"[-_ ]?(final|draft|test|copy|new|old)$", "", stem)
    parent = str(Path(rel).parent).lower()
    parent = re.sub(r"[-_ ]?v\d+(-project)?$", "", parent)
    return f"{parent}/{stem}"


def inventory(roots, out: Path):
    files = []
    for root in roots:
        root = Path(root).expanduser()
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for fn in filenames:
                if Path(fn).suffix.lower() in EXTS:
                    files.append(Path(dirpath) / fn)
    files.sort()
    print(f"found {len(files)} video files", flush=True)

    def probe_file(p: Path):
        rel = str(p)
        try:
            digest = sha256_of(p)
        except Exception as e:
            return {"path": rel, "error": f"hash:{e}"}
        return {"path": rel, "sha256": digest, "size_mb": round(p.stat().st_size / 1e6, 3),
                "mtime": int(p.stat().st_mtime)}

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=4) as ex:
        rows = list(ex.map(probe_file, files))
    print(f"hashed in {time.time()-t0:.1f}s", flush=True)

    # dedupe + IDs: group by idea, version by mtime order inside group
    seen_sha = {}
    groups = {}
    for r in rows:
        if "error" in r: continue
        r["duplicate_of_sha256"] = r["sha256"] if r["sha256"] in seen_sha else None
        seen_sha.setdefault(r["sha256"], r["path"])
        r["category"] = category(r["path"])
        r["group"] = group_key(r["path"])
        groups.setdefault(r["group"], []).append(r)
    for gi, (g, members) in enumerate(sorted(groups.items()), 1):
        members.sort(key=lambda r: (r["mtime"], r["path"]))
        for vi, r in enumerate(members, 1):
            r["video_id"] = f"{ACCOUNT_ID}-R{gi:04d}-V{vi:02d}"
            r["account_id"] = ACCOUNT_ID
            r["version"] = vi
    rows.sort(key=lambda r: r.get("video_id", "ZZZ"))
    out.mkdir(parents=True, exist_ok=True)
    (out / "REELS_INDEX.json").write_text(json.dumps(
        {"account_id": ACCOUNT_ID, "analyzer_version": ANALYZER_VERSION,
         "generated": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "count": len(rows),
         "unique_sha256": len(seen_sha), "groups": len(groups), "videos": rows},
        ensure_ascii=False, indent=1))
    with open(out / "REELS_INDEX.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["video_id", "account_id", "version", "category", "size_mb",
                    "sha256", "duplicate_of_sha256", "path"])
        for r in rows:
            w.writerow([r.get("video_id"), ACCOUNT_ID, r.get("version"), r.get("category"),
                        r.get("size_mb"), r.get("sha256"), r.get("duplicate_of_sha256"), r["path"]])
    print(f"unique={len(seen_sha)} groups={len(groups)} -> {out}/REELS_INDEX.json")
    return rows


def ffprobe(p: str):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                          "-of", "json", p], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        return {"probe_error": out.stderr.strip()[:300]}
    d = json.loads(out.stdout)
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
    sub = [s for s in d.get("streams", []) if s.get("codec_type") == "subtitle"]
    fmt = d.get("format", {})
    def fps(s):
        try:
            n, dd = s.split("/"); return round(float(n) / float(dd), 3) if float(dd) else None
        except Exception: return None
    return {
        "duration_sec": round(float(fmt["duration"]), 3) if fmt.get("duration") else None,
        "width": v.get("width"), "height": v.get("height"),
        "aspect": (round(v["width"] / v["height"], 4) if v.get("width") and v.get("height") else None),
        "fps": fps(v.get("avg_frame_rate") or v.get("r_frame_rate") or ""),
        "video_codec": v.get("codec_name"), "audio_codec": a.get("codec_name") if a else None,
        "has_audio": a is not None, "audio_channels": a.get("channels") if a else None,
        "audio_sample_rate": int(a["sample_rate"]) if a and a.get("sample_rate") else None,
        "has_subtitle_stream": bool(sub),
        "bitrate_kbps": round(int(fmt["bit_rate"]) / 1000) if fmt.get("bit_rate") else None,
        "format": fmt.get("format_name"),
    }


def motion_metrics(p: str, sample_fps=2.0):
    """Sampled frame-diff motion + visual stats via ffmpeg pipe (fast decode).
    Estimates, labelled as such. Portrait assumed 144x256; landscape swapped by probe in caller data."""
    import numpy as np
    # probe orientation quickly from ffprobe cache is not available here; use cv2 header only
    import cv2
    cap = cv2.VideoCapture(p)
    if not cap.isOpened():
        return {"motion_error": "cannot open"}
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    W, H = (144, 256) if h >= w else (256, 144)
    proc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", p, "-vf", f"fps={sample_fps},scale={W}:{H}",
         "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
        stdout=subprocess.PIPE)
    frame_bytes = W * H * 3
    prev = None; prev_hist = None
    motions, brights, contrasts, colors, blacks = [], [], [], [], []
    cuts = []; idx = 0
    while True:
        raw = proc.stdout.read(frame_bytes)
        if len(raw) < frame_bytes: break
        frame = np.frombuffer(raw, dtype=np.uint8).reshape(H, W, 3)
        t = idx / sample_fps
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        brights.append(float(gray.mean()) / 255)
        contrasts.append(float(gray.std()) / 255)
        b, g, r = cv2.split(frame.astype("float32"))
        colors.append(float(np.sqrt((r - g) ** 2 + (0.5 * (r + g) - b) ** 2).mean()) / 255)
        blacks.append(float((gray < 16).mean()))
        hist = cv2.calcHist([gray], [0], None, [32], [0, 256]); cv2.normalize(hist, hist)
        if prev is not None:
            motions.append((round(t, 2), float(cv2.absdiff(gray, prev).mean()) / 255))
            if cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL) < 0.55:
                cuts.append(round(t, 2))
        prev, prev_hist = gray, hist
        idx += 1
    proc.wait()
    if not motions:
        return {"motion_error": "no sampled frames"}
    vals = [m for _, m in motions]
    static = [(t, m) for t, m in motions if m < 0.004]
    freezes, run_start, last_t = [], None, None
    for t, m in motions:
        if m < 0.004:
            if run_start is None: run_start = t
            last_t = t
        else:
            if run_start is not None and last_t - run_start >= 1.0:
                freezes.append({"start_sec": run_start, "end_sec": last_t})
            run_start = None
    if run_start is not None and last_t and last_t - run_start >= 1.0:
        freezes.append({"start_sec": run_start, "end_sec": last_t})
    bounds = [0.0] + cuts + [round(idx / sample_fps, 2)]
    scene_lens = [round(bounds[i + 1] - bounds[i], 2) for i in range(len(bounds) - 1)]
    return {
        "sample_fps": sample_fps, "samples": len(motions),
        "motion_mean": round(float(np.mean(vals)), 4),
        "motion_median": round(float(np.median(vals)), 4),
        "motion_max": round(float(np.max(vals)), 4),
        "motion_first_1s_mean": round(float(np.mean([m for t, m in motions if t <= 1.0] or [0])), 4),
        "motion_first_3s_mean": round(float(np.mean([m for t, m in motions if t <= 3.0] or [0])), 4),
        "static_sample_ratio": round(len(static) / len(motions), 3),
        "freeze_segments_ge_1s": freezes,
        "black_frame_ratio": round(float(np.mean([1 if b > 0.9 else 0 for b in blacks])), 3),
        "brightness_mean": round(float(np.mean(brights)), 3),
        "contrast_mean": round(float(np.mean(contrasts)), 3),
        "colorfulness_mean": round(float(np.mean(colors)), 3),
        "scene_cut_times_sec": cuts, "scene_count_est": len(scene_lens),
        "scene_len_mean_sec": round(float(np.mean(scene_lens)), 2) if scene_lens else None,
        "scene_len_max_sec": max(scene_lens) if scene_lens else None,
        "motion_series": [[t, round(m, 4)] for t, m in motions],
        "method": "ffmpeg fps=2 scale=144x256 pipe + opencv frame-diff + hist-corr cuts; estimate",
    }


def audio_metrics(p: str):
    fc = ("[0:a]asplit=3[a1][a2][a3];"
          "[a1]loudnorm=print_format=json[ao1];"
          "[a2]silencedetect=noise=-40dB:d=0.4[ao2];"
          "[a3]volumedetect[ao3]")
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", p, "-filter_complex", fc,
                          "-map", "[ao1]", "-map", "[ao2]", "-map", "[ao3]",
                          "-f", "null", "-"], capture_output=True, text=True, timeout=300).stderr
    m = re.search(r'"input_i"\s*:\s*"(-inf|[-0-9.]+)".*?"input_tp"\s*:\s*"(-inf|[-0-9.]+)"', err, re.S)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    ends = re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", err)
    mean_v = re.search(r"mean_volume: ([-\d.]+) dB", err)
    max_v = re.search(r"max_volume: ([-\d.]+) dB", err)
    return {
        "lufs_integrated": None if (not m or m.group(1) == "-inf") else float(m.group(1)),
        "true_peak_dbtp": None if (not m or m.group(2) == "-inf") else float(m.group(2)),
        "silent_track": bool(m and m.group(1) == "-inf"),
        "silence_starts_sec": starts,
        "silences": [{"end_sec": float(e), "duration_sec": float(d)} for e, d in ends],
        "silence_total_sec": round(sum(float(d) for _, d in ends), 2),
        "mean_volume_db": float(mean_v.group(1)) if mean_v else None,
        "max_volume_db": float(max_v.group(1)) if max_v else None,
        "method": "ffmpeg single-pass asplit loudnorm+silencedetect(-40dB,0.4s)+volumedetect",
    }


def analyze(index_path: Path, out: Path, limit=None, tier2_min_sec=3.0, tier2_categories=None):
    idx = json.loads(index_path.read_text())
    rows = idx["videos"]
    state_path = out / "analysis" / "_state.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    todo = [r for r in rows if r.get("sha256") and
            state.get(r["sha256"], {}).get("analyzer_version") != ANALYZER_VERSION]
    if limit: todo = todo[:limit]
    print(f"tier1 todo={len(todo)} of {len(rows)}", flush=True)

    def tier1(r):
        t0 = time.time()
        try:
            tech = ffprobe(r["path"])
        except Exception as e:
            tech = {"probe_error": str(e)[:300]}
        return r["sha256"], {"video_id": r.get("video_id"), "category": r.get("category"),
                             "size_mb": r.get("size_mb"), "technical": tech,
                             "analyzer_version": ANALYZER_VERSION,
                             "runtime_sec": round(time.time() - t0, 3)}
    with ThreadPoolExecutor(max_workers=4) as ex:
        for i, (sha, res) in enumerate(ex.map(tier1, todo), 1):
            state[sha] = res
            if i % 500 == 0:
                print(f"  tier1 {i}/{len(todo)}", flush=True)
                state_path.write_text(json.dumps(state, ensure_ascii=False))
    state_path.write_text(json.dumps(state, ensure_ascii=False))

    # tier 2: unique, not fragments, duration >= min, prefer finals/drafts
    by_sha = {}
    for r in rows:
        if r.get("sha256") and not r.get("duplicate_of_sha256"):
            by_sha[r["sha256"]] = r
    tier2 = []
    for sha, r in by_sha.items():
        tech = state.get(sha, {}).get("technical", {})
        dur = tech.get("duration_sec") or 0
        if dur >= tier2_min_sec and r.get("category") != "manim_partial_fragment" \
                and (not tier2_categories or r.get("category") in tier2_categories) \
                and ("motion" not in state.get(sha, {})
                     or "motion_error" in state.get(sha, {}).get("motion", {})):
            tier2.append(r)
    print(f"tier2 todo={len(tier2)}", flush=True)
    def tier2_one(r):
        sha = r["sha256"]; t0 = time.time(); out = {}
        # index paths are sanitized to workspace/... for public sharing; resolve locally
        if r["path"].startswith("workspace/"):
            r = {**r, "path": str(Path.home() / r["path"])}
        try:
            out["motion"] = motion_metrics(r["path"])
        except Exception as e:
            out["motion"] = {"motion_error": str(e)[:300]}
        if state[sha]["technical"].get("has_audio"):
            try:
                out["audio"] = audio_metrics(r["path"])
            except Exception as e:
                out["audio"] = {"audio_error": str(e)[:300]}
        out["tier2_runtime_sec"] = round(time.time() - t0, 2)
        return sha, out
    with ThreadPoolExecutor(max_workers=4) as ex:
        for i, (sha, out) in enumerate(ex.map(tier2_one, tier2), 1):
            state[sha].update(out)
            if i % 25 == 0:
                print(f"  tier2 {i}/{len(tier2)}", flush=True)
                state_path.write_text(json.dumps(state, ensure_ascii=False))
    state_path.write_text(json.dumps(state, ensure_ascii=False))
    print("done", flush=True)
    return state


def contact_sheet(video: str, out: str, frames=12):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video,
                    "-vf", f"fps=1,scale=180:-1,tile={frames}x1:margin=4:padding=4",
                    "-frames:v", "1", out], check=True, timeout=120)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("inventory"); a.add_argument("roots", nargs="+"); a.add_argument("--out", required=True)
    b = sub.add_parser("analyze"); b.add_argument("--index", required=True)
    b.add_argument("--out", required=True); b.add_argument("--limit", type=int)
    b.add_argument("--tier2-min-sec", type=float, default=3.0)
    b.add_argument("--tier2-categories", help="comma list; default all non-fragment")
    c = sub.add_parser("contact-sheet"); c.add_argument("video"); c.add_argument("out")
    c.add_argument("--frames", type=int, default=12)
    args = ap.parse_args()
    if args.cmd == "inventory":
        inventory(args.roots, Path(args.out).expanduser())
    elif args.cmd == "analyze":
        analyze(Path(args.index).expanduser(), Path(args.out).expanduser(),
                args.limit, args.tier2_min_sec,
                set(args.tier2_categories.split(",")) if args.tier2_categories else None)
    elif args.cmd == "contact-sheet":
        contact_sheet(args.video, args.out, args.frames)
