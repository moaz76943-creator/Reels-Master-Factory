#!/usr/bin/env python3
"""Aggregate analyzer state into motion/audio/scene reports + per-video CSV."""
import csv, json, statistics
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
idx = json.loads((BASE / "REELS_INDEX.json").read_text())
state = json.loads((BASE / "analysis/_state.json").read_text())
by_sha = {}
for r in idx["videos"]:
    if r.get("sha256") and not r.get("duplicate_of_sha256"):
        by_sha[r["sha256"]] = r

rows = []
for sha, r in by_sha.items():
    s = state.get(sha, {})
    t, m, a = s.get("technical", {}), s.get("motion", {}), s.get("audio", {})
    rows.append({
        "video_id": r.get("video_id"), "account_id": "MUSE-02", "category": r.get("category"),
        "duration_sec": t.get("duration_sec"), "width": t.get("width"), "height": t.get("height"),
        "fps": t.get("fps"), "has_audio": t.get("has_audio"),
        "motion_mean": m.get("motion_mean"), "motion_first_3s": m.get("motion_first_3s_mean"),
        "static_ratio": m.get("static_sample_ratio"), "scene_count_est": m.get("scene_count_est"),
        "scene_len_max_sec": m.get("scene_len_max_sec"),
        "freeze_segments": len(m.get("freeze_segments_ge_1s", [])) if m else None,
        "black_ratio": m.get("black_frame_ratio"), "brightness": m.get("brightness_mean"),
        "lufs": a.get("lufs_integrated"), "true_peak": a.get("true_peak_dbtp"),
        "silence_total_sec": a.get("silence_total_sec"), "silent_track": a.get("silent_track"),
        "path": r.get("path"),
    })
rows.sort(key=lambda x: x["video_id"] or "")
with open(BASE / "analysis/per_video_metrics.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

def stats(vals):
    vals = [v for v in vals if isinstance(v, (int, float))]
    if not vals: return "UNKNOWN (n=0)"
    return (f"n={len(vals)} median={statistics.median(vals):.3f} "
            f"mean={statistics.mean(vals):.3f} min={min(vals):.3f} max={max(vals):.3f}")

finals = [r for r in rows if r["category"] == "simple_final_or_draft" and r["motion_mean"] is not None]
allm = [r for r in rows if r["motion_mean"] is not None]
motion_md = f"""# Motion aggregate — MUSE-02
Method: ffmpeg fps=2 scale=144x256 + OpenCV frame-diff; estimate, not ground truth.
Videos with motion analysis: {len(allm)} (finals/drafts: {len(finals)})

## Finals/drafts
- motion_mean: {stats([r['motion_mean'] for r in finals])}
- motion_first_3s: {stats([r['motion_first_3s'] for r in finals])}
- static_ratio: {stats([r['static_ratio'] for r in finals])}
- scene_len_max_sec: {stats([r['scene_len_max_sec'] for r in finals])}
- finals with longest scene >4.5s: {sum(1 for r in finals if (r['scene_len_max_sec'] or 0) > 4.5)} / {len(finals)}
- finals with static_ratio >0.3: {sum(1 for r in finals if (r['static_ratio'] or 0) > 0.3)} / {len(finals)}
- finals with freeze segments >=1s: {sum(1 for r in finals if (r['freeze_segments'] or 0) > 0)} / {len(finals)}
- brightness: {stats([r['brightness'] for r in finals])}

## Most static finals (slideshow suspects)
"""
for r in sorted(finals, key=lambda x: -(x["static_ratio"] or 0))[:15]:
    motion_md += f"- {r['video_id']} static={r['static_ratio']} motion={r['motion_mean']} dur={r['duration_sec']}s {Path(r['path']).name}\n"
motion_md += "\n## Most dynamic finals\n"
for r in sorted(finals, key=lambda x: -(x["motion_mean"] or 0))[:15]:
    motion_md += f"- {r['video_id']} motion={r['motion_mean']} static={r['static_ratio']} dur={r['duration_sec']}s {Path(r['path']).name}\n"
(BASE / "motion_reports/AGGREGATE.md").write_text(motion_md)

aud = [r for r in rows if r["lufs"] is not None]
audio_md = f"""# Audio aggregate — MUSE-02
Method: ffmpeg single-pass loudnorm+silencedetect(-40dB,0.4s)+volumedetect.
Videos with loudness: {len(aud)}
- LUFS integrated: {stats([r['lufs'] for r in aud])}
- true peak dBTP: {stats([r['true_peak'] for r in aud])}
- silence_total_sec: {stats([r['silence_total_sec'] for r in aud])}
- within -14±1 LUFS: {sum(1 for r in aud if -15 <= r['lufs'] <= -13)} / {len(aud)}
- silent tracks among analyzed: {sum(1 for r in rows if r['silent_track'])}
Note: loudness/silence say nothing about pronunciation correctness; listening review required.
"""
(BASE / "audio_reports/AGGREGATE.md").write_text(audio_md)

scene_md = f"""# Scene aggregate — MUSE-02
Method: histogram-correlation cuts at 2fps sampling (estimate). PySceneDetect spot-check
on phantom-vibration agreed on scene count (9).
- scene_count_est (finals): {stats([r['scene_count_est'] for r in finals])}
- scene_len_max_sec (finals): {stats([r['scene_len_max_sec'] for r in finals])}
"""
(BASE / "scene_reports/AGGREGATE.md").write_text(scene_md)
print(f"rows={len(rows)} motion={len(allm)} finals_motion={len(finals)} audio={len(aud)}")
