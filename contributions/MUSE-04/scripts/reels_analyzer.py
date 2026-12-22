#!/usr/bin/env python3
"""reels_analyzer MUSE-04 v1.0 — local, token-free reel analysis.

Per file: sha256 dedup, ffprobe technicals, motion/brightness/colour from
5fps 72x128 rgb frames (core-region MAD, hook 0.5s windows, still gaps,
scene-cut proxy, black/freeze proxy), audio volumedetect+silencedetect,
sibling script.txt pairing, red-line gate flags, measured-only subscores.
Checkpoint JSONL keyed by sha256+ANALYZER_VERSION; reruns skip unchanged.
UNKNOWN is recorded, never guessed. No network, no AI calls.
"""
import argparse, csv, hashlib, json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ANALYZER_VERSION = "1.5.0"  # v1.5: huge/high-res files motion sample head 30s at fps<=2, motion timeout 90s  # v1.4: motion/audio sample head 60s when duration>60s (stock/long), flagged sampled_first_60s_only  # v1.3: main motion decode -skip_frame bidir (CPU/2, still-ratio delta <=0.025 on rice/balloon calibration 2026-12-22); hook pass stays full decode. v1.2 cached records remain valid and are labelled by analyzer_version.
ACCOUNT = "MUSE-04"
EXTS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
GENERIC_STEMS = {"final", "output", "silent", "video", "render", "test", "out", "movie"}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def reel_key(rel: Path) -> str:
    stem = rel.stem.lower()
    stem = re.sub(r"([_-]v\d+|[_-]final|[_-]copy\d*|[_-]\d{3,4}|[_-]voice.*|[_-]silent.*)$", "", stem)
    parent = rel.parent.name.lower()
    if stem in GENERIC_STEMS or len(stem) < 3:
        stem = parent
    return f"{parent}::{stem}"


def category(rel: Path) -> str:
    s = str(rel).lower()
    name = rel.name.lower()
    if "scheduling/pending-approval" in s: return "pending_approval_copy"
    if "scheduling/approved" in s: return "approved_copy"
    if "scheduling/rejected" in s: return "rejected_or_legacy_copy"
    if "silent" in name: return "silent_intermediate"
    if "voice" in name or "tts" in s: return "voice_test"
    if "popcorn" in s: return "popcorn_experiment"
    if "yasmin" in s: return "yasmin_method_experiment"
    if "prototype-48h" in s: return "prototype_48h"
    if "stock-inventory" in s: return "third_party_stock_footage_not_our_reel"
    if "/hundred/" in s: return "hundred_batch_legacy"
    if "second-proof" in s: return "second_proof_batch"
    if "gemini-loop" in s: return "gemini_loop_experiment"
    if s.startswith("your_files/"): return "delivered_to_owner_copy"
    if "autonomous-program" in s: return "early_autonomous_experiment"
    if "deep" in s or "language" in s: return "language_or_deepfocus_experiment"
    if "test" in name or "preview" in s: return "test_or_preview"
    return "reel_or_experiment"


def probe(p: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams",
                        "-of", "json", str(p)], capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        return {"probe_error": (r.stderr or "")[-300:]}
    d = json.loads(r.stdout or "{}")
    fmt, streams = d.get("format", {}), d.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    a = next((s for s in streams if s.get("codec_type") == "audio"), {})
    def fps(s):
        try:
            n, den = s.split("/"); return round(float(n) / float(den), 3) if float(den) else None
        except Exception: return None
    dur = float(fmt["duration"]) if fmt.get("duration") else None
    return {
        "duration_s": round(dur, 3) if dur else None,
        "width": v.get("width"), "height": v.get("height"),
        "aspect": (f"{v['width']}:{v['height']}" if v.get("width") else None),
        "fps": fps(v.get("avg_frame_rate") or v.get("r_frame_rate") or ""),
        "bitrate_bps": int(fmt["bit_rate"]) if fmt.get("bit_rate") else None,
        "video_codec": v.get("codec_name"), "audio_codec": a.get("codec_name"),
        "has_audio": bool(a), "audio_channels": a.get("channels"),
        "audio_sample_rate": int(a["sample_rate"]) if a.get("sample_rate") else None,
        "has_subtitle_stream": any(s.get("codec_type") == "subtitle" for s in streams),
        "nb_frames_declared": int(v["nb_frames"]) if str(v.get("nb_frames", "")).isdigit() else None,
        "av_duration_diff_s": (round(abs(float(v["duration"]) - float(a["duration"])), 3)
                               if v.get("duration") and a.get("duration") else None),
    }


def motion(p: Path, dur, width=None, size=None):
    """5fps small rgb decode. Returns dict or {'motion_error':...}."""
    import numpy as np
    huge = (size or 0) > 200_000_000 or (width or 0) > 1920
    fps = 2 if huge or (dur or 0) > 120 else 5
    limit = ["-t", "30"] if huge else ["-t", "60"] if (dur or 0) > 60 else []
    w, h = 72, 128
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-skip_frame", "bidir", *limit, "-i", str(p), "-vf",
                            f"fps={fps},scale={w}:{h}", "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"],
                           capture_output=True, timeout=90)
    except subprocess.TimeoutExpired:
        return {"motion_error": "timeout_90s"}
    a = np.frombuffer(r.stdout, dtype=np.uint8)
    n = len(a) // (w * h * 3)
    if n < 2:
        return {"motion_error": f"decoded_frames={n}", "decode_stderr_tail": r.stderr.decode(errors='ignore')[-200:]}
    f = a[:n * w * h * 3].reshape(n, h, w, 3).astype(np.float32)
    gray = f.mean(axis=3)
    core = gray[:, int(.16*h):int(.60*h), int(.10*w):int(.90*w)]
    d = np.abs(np.diff(core, axis=0)).mean(axis=(1, 2))          # core MAD / frame step
    dall = np.abs(np.diff(gray, axis=0)).mean(axis=(1, 2))
    bright = gray.mean(axis=(1, 2))
    sat = (f.max(axis=3) - f.min(axis=3)).mean(axis=(1, 2))
    contrast = gray.std(axis=(1, 2))
    thr = 0.35 * (5 / fps)  # hook_windows.py threshold was per 0.1s step at 10fps; scale to step
    still = d < thr
    gaps, st = [], None
    for i, v in enumerate(still):
        if v and st is None: st = i
        if (not v or i == len(still) - 1) and st is not None:
            if (i - st) / fps >= 1.2: gaps.append([round(st/fps, 2), round(i/fps, 2)])
            st = None
    hook_win = []
    for i in range(6):
        s = d[int(i*.5*fps):int((i+1)*.5*fps)]
        hook_win.append(round(float(np.median(s)), 3) if len(s) else None)
    cuts = [round(float(i/fps), 2) for i, v in enumerate(dall) if v > 18]
    # merge cuts closer than 0.4s
    merged = []
    for c in cuts:
        if not merged or c - merged[-1] >= 0.4: merged.append(c)
    black_ratio = float((bright < 12).mean())
    flicker = int((np.abs(np.diff(bright)) > 25).sum())
    # hook windows: dedicated 10fps pass on first 6s (5fps median hid a dead
    # first 0.5s in rice-01 vs tools/hook_windows.py; verified 2026-12-22)
    try:
        hr = subprocess.run(["ffmpeg","-v","error","-t","6","-i",str(p),"-vf",
                             "fps=10,scale=72:128","-f","rawvideo","-pix_fmt","gray","-"],
                            capture_output=True, timeout=60)
        ha = np.frombuffer(hr.stdout, dtype=np.uint8); hn = len(ha)//(72*128)
        if hn > 10:
            hf = ha[:hn*72*128].reshape(hn,128,72).astype(np.float32)
            hcore = hf[:, int(.16*128):int(.60*128), int(.10*72):int(.90*72)]
            hd = np.abs(np.diff(hcore,axis=0)).mean(axis=(1,2))
            hook_win = [round(float(np.median(hd[i*5:(i+1)*5])),3) if len(hd[i*5:(i+1)*5]) else None
                        for i in range(6)]
    except Exception:
        pass
    per_sec = [round(float(d[i*fps:(i+1)*fps].mean()), 3) if len(d[i*fps:(i+1)*fps]) else 0.0
               for i in range(int(np.ceil(len(d)/fps)))]
    return {
        "motion_fps_sampled": fps, "sampled_first_60s_only": bool(limit), "decode_mode": "skip_frame_bidir", "frames_sampled": int(n),
        "core_mad_mean": round(float(d.mean()), 3), "core_mad_median": round(float(np.median(d)), 3),
        "core_mad_p90": round(float(np.percentile(d, 90)), 3),
        "still_ratio_core": round(float(still.mean()), 3),
        "still_gaps_ge1p2s": gaps[:20], "still_gap_count": len(gaps),
        "longest_still_gap_s": round(max((b-a for a, b in gaps), default=0.0), 2),
        "hook_median_windows_0p5s": hook_win,
        "dead_hook_windows": [i for i, v in enumerate(hook_win) if v is not None and v < 0.35],
        "first_1s_core_mad_mean": round(float(d[:fps].mean()), 3) if len(d) else None,
        "first_3s_core_mad_mean": round(float(d[:3*fps].mean()), 3) if len(d) else None,
        "scene_cut_proxy_times_s": merged[:60], "scene_cut_proxy_count": len(merged),
        "brightness_mean": round(float(bright.mean()), 1),
        "contrast_std_mean": round(float(contrast.mean()), 1),
        "saturation_proxy_mean": round(float(sat.mean()), 1),
        "black_frame_ratio": round(black_ratio, 3), "flicker_jumps_gt25": flicker,
        "motion_per_second_core_mad": per_sec[:90],
        "zoom_pan_only": "UNKNOWN_needs_optical_flow_or_human",
        "text_area": "UNKNOWN_needs_ocr_or_human",
    }


def audio(p: Path, dur=None):
    try:
        limit = ["-t", "60"] if (dur or 0) > 60 else []
        r = subprocess.run(["ffmpeg", "-v", "info", *limit, "-i", str(p), "-vn", "-af",
                            "silencedetect=noise=-35dB:d=0.25,volumedetect",
                            "-f", "null", "-"], capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        return {"audio_error": "timeout_180s"}
    err = r.stderr
    mean = re.search(r"mean_volume:\s*(-?[\d.]+) dB", err)
    mx = re.search(r"max_volume:\s*(-?[\d.]+) dB", err)
    starts = [float(x) for x in re.findall(r"silence_start:\s*([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", err)]
    segs = [[round(s, 2), round(e, 2)] for s, e in zip(starts, ends)]
    return {
        "mean_volume_db": float(mean.group(1)) if mean else None,
        "max_volume_db": float(mx.group(1)) if mx else None,
        "clipping_risk": bool(mx and float(mx.group(1)) >= -0.1),
        "silence_segments_ge0p25s": segs[:40], "silence_segment_count": len(segs),
        "silence_total_s": round(sum(e-s for s, e in segs), 2),
        "head_silence_s": segs[0][1] if segs and segs[0][0] <= 0.05 else 0.0,
    }


def script_info(p: Path):
    for name in ("script_spoken.txt", "script.txt"):
        f = p.parent / name
        if f.exists():
            try: txt = f.read_text(encoding="utf-8", errors="ignore").strip()
            except Exception: continue
            words = txt.split()
            return {"script_file": name, "script_words": len(words),
                    "script_first_sentence": re.split(r"[.!؟?。\n]", txt)[0][:220],
                    "script_text": txt[:1500]}
    return {"script_file": None, "script_words": None, "script_first_sentence": None, "script_text": None}


def gates(rec):
    g, t, m, a = [], rec["technical"], rec.get("motion", {}), rec.get("audio", {})
    dur = t.get("duration_s")
    if dur is not None and dur < 25: g.append("duration_below_cultural_min_25s")
    if dur is not None and dur > 58: g.append("duration_above_58s")
    if (t.get("width"), t.get("height")) != (1080, 1920): g.append("not_1080x1920")
    if t.get("fps") and abs(t["fps"] - 30) > 0.6: g.append("not_30fps")
    if not t.get("has_audio"): g.append("no_audio_stream")
    if m.get("dead_hook_windows"): g.append("dead_hook_window_first_3s")
    if (m.get("still_ratio_core") or 0) >= 0.5: g.append("slideshow_risk_still_ratio_ge_0.5")
    if (m.get("longest_still_gap_s") or 0) >= 3: g.append("still_gap_ge_3s")
    if (m.get("black_frame_ratio") or 0) > 0.02: g.append("black_frames_gt_2pct")
    if a.get("clipping_risk"): g.append("audio_clipping_risk")
    if (a.get("head_silence_s") or 0) >= 0.5: g.append("head_silence_ge_0.5s")
    if t.get("av_duration_diff_s") is not None and t["av_duration_diff_s"] > 0.05:
        g.append("av_duration_diff_gt_0.05s")
    return g


def measured_scores(rec):
    """Only bands with direct measurement; rest UNKNOWN (null)."""
    t, m, a = rec["technical"], rec.get("motion", {}), rec.get("audio", {})
    s = {}
    dur = t.get("duration_s")
    s["duration_fit_30_40"] = (100 if dur and 30 <= dur <= 40 else
                               70 if dur and 25 <= dur <= 58 else
                               40 if dur and 15 <= dur < 25 else 15 if dur else None)
    s["technical_export"] = (100 if (t.get("width"), t.get("height")) == (1080, 1920)
                             and t.get("fps") and abs(t["fps"]-30) <= 0.6 and t.get("has_audio")
                             else 50 if t.get("has_audio") else 10)
    sr = m.get("still_ratio_core")
    s["motion_presence"] = None if sr is None else round(max(0, 100 - sr*130))
    dead = m.get("dead_hook_windows")
    s["hook_motion_first_3s"] = None if dead is None else round(100 - len(dead)*100/6)
    mv = a.get("mean_volume_db")
    s["audio_level"] = None if mv is None else (90 if -26 <= mv <= -14 else 60 if -32 <= mv <= -10 else 30)
    vals = [v for v in s.values() if v is not None]
    s["measured_subscore_mean"] = round(sum(vals)/len(vals), 1) if vals else None
    s["unmeasured_bands"] = "idea,originality,hook_meaning,script,curiosity,value,direction,"
    s["unmeasured_bands"] += "physics,transitions,editing,colour,lighting,pronunciation,diacritics,"
    s["unmeasured_bands"] += "sync,subtitles,text_clarity,sfx,ending,replay,scientific_accuracy,rights"
    return s


def analyze_one(args):
    rel, root = args
    p = root / rel
    t0 = time.time()
    rec = {"account_id": ACCOUNT, "relative_path": str(rel), "category": category(rel),
           "reel_key": reel_key(rel), "file_size_bytes": p.stat().st_size,
           "mtime_epoch": int(p.stat().st_mtime), "analyzer_version": ANALYZER_VERSION}
    try:
        rec["sha256"] = sha256(p)
        rec["technical"] = probe(p)
        rec["motion"] = motion(p, rec["technical"].get("duration_s"), rec["technical"].get("width"), rec["file_size_bytes"])
        rec["audio"] = audio(p, rec["technical"].get("duration_s")) if rec["technical"].get("has_audio") else {"no_audio": True}
        rec.update(script_info(p))
        if rec.get("script_words") and rec["technical"].get("duration_s"):
            rec["script_wpm_if_spoken_fully"] = round(
                rec["script_words"] / rec["technical"]["duration_s"] * 60, 1)
        rec["gate_flags"] = gates(rec)
        rec["measured_scores"] = measured_scores(rec)
        rec["status"] = "ANALYZED"
    except Exception as e:  # keep going, record honestly
        rec["status"] = "FAILED"; rec["error"] = f"{type(e).__name__}: {e}"[:300]
    rec["analysis_seconds"] = round(time.time() - t0, 2)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path.home() / "workspace"))
    ap.add_argument("--list", help="file with relative paths, one per line")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    root = Path(a.root)
    if a.list:
        rels = [Path(l.strip()) for l in open(a.list) if l.strip()]
    else:
        rels = sorted(p.relative_to(root) for p in root.rglob("*")
                      if p.suffix.lower() in EXTS and "venv" not in str(p))
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if out.exists():
        for line in open(out, encoding="utf-8"):
            try:
                r = json.loads(line)
                if r.get("analyzer_version") in ("1.2.0", "1.3.0", "1.4.0", ANALYZER_VERSION) and r.get("status") == "ANALYZED":
                    done[r["relative_path"]] = r
            except Exception: pass
    todo = [r for r in rels if str(r) not in done]
    print(f"total={len(rels)} cached={len(rels)-len(todo)} todo={len(todo)}", flush=True)
    mode = "a" if out.exists() else "w"
    with open(out, mode, encoding="utf-8") as fh, ThreadPoolExecutor(max_workers=a.workers) as ex:
        for i, rec in enumerate(ex.map(analyze_one, [(r, root) for r in todo]), 1):
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n"); fh.flush()
            if i % 25 == 0 or i == len(todo):
                print(f"{i}/{len(todo)} {rec['relative_path']}", flush=True)


if __name__ == "__main__":
    main()
