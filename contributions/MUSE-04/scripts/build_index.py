#!/usr/bin/env python3
"""Merge hashes + unique analysis -> REELS_INDEX, QUALITY_SCORES,
ERROR_DATABASE, SUMMARY_STATS. IDs MUSE-04-R####-V## stable by sorted reel_key."""
import csv, json, statistics
from collections import Counter, defaultdict
from pathlib import Path

B = Path(__file__).resolve().parent.parent
inv = [json.loads(l) for l in open(B / "analysis/inventory_hashes.jsonl", encoding="utf-8")]
ana = {}
for l in open(B / "analysis/unique_analysis.jsonl", encoding="utf-8"):
    r = json.loads(l); ana[r["sha256"]] = r

records = []
for row in inv:
    a = ana.get(row["sha256"], {})
    rec = dict(a)
    rec["relative_path"] = row["relative_path"]
    rec["sha256"] = row["sha256"]
    rec["file_size_bytes"] = row["file_size_bytes"]
    rec["duplicate_of_path"] = row["duplicate_of"]
    if not a:
        rec["status"] = "NOT_ANALYZED"; rec["technical"] = {}; rec["motion"] = {}; rec["audio"] = {}
        rec["gate_flags"] = ["not_analyzed"]; rec["measured_scores"] = {}
        from reels_analyzer import category, reel_key
        rec["category"] = category(Path(row["relative_path"]))
        rec["reel_key"] = reel_key(Path(row["relative_path"]))
    records.append(rec)

groups = defaultdict(list)
for r in records: groups[r["reel_key"]].append(r)
for i, key in enumerate(sorted(groups), 1):
    versions = sorted(groups[key], key=lambda r: (r.get("mtime_epoch") or 0, r["relative_path"]))
    for j, r in enumerate(versions, 1):
        r["video_id"] = f"MUSE-04-R{i:04d}-V{j:02d}"
        r["reel_number"] = i; r["version"] = j
by_path = {r["relative_path"]: r["video_id"] for r in records}
# scheduling/pending-approval holds metadata only; videos live in factory
# folders named by reel id. Mark those ids as owner-rejected Chip era.
try:
    _sched = json.loads((Path.home()/"workspace/ops/reels-factory/scheduling/index.json").read_text(encoding="utf-8"))
    PENDING_IDS = {x["id"] for x in _sched.get("pending-approval", [])}
except Exception:
    PENDING_IDS = set()
for r in records:
    r["duplicate_of_id"] = by_path.get(r.get("duplicate_of_path") or "")
    r["owner_status"] = ("REJECTED_BY_OWNER_VOICE_CHIP_ERA" if Path(r["relative_path"]).parent.name in PENDING_IDS
                         else "NOT_APPROVED" if r["category"] != "third_party_stock_footage_not_our_reel"
                         else "THIRD_PARTY_STOCK_NOT_OUR_REEL")

def bands(r):
    t, m, a = r.get("technical", {}), r.get("motion", {}), r.get("audio", {})
    ms = r.get("measured_scores", {})
    wpm = r.get("script_wpm_if_spoken_fully")
    dead = m.get("dead_hook_windows")
    cuts = m.get("scene_cut_proxy_count")
    bright, sat = m.get("brightness_mean"), m.get("saturation_proxy_mean")
    av = t.get("av_duration_diff_s")
    U = None
    return {
        "01_idea": U, "02_originality": U,
        "03_hook_motion_proxy": ms.get("hook_motion_first_3s"),
        "04_first_second_motion_proxy": (None if dead is None else 100 - 50*len([d for d in dead if d < 2])),
        "05_first_3s_motion_proxy": ms.get("hook_motion_first_3s"),
        "06_script_wpm_proxy": (None if not wpm else 90 if 85 <= wpm <= 130 else 60 if 70 <= wpm <= 150 else 30),
        "07_curiosity": U, "08_value": U, "09_direction": U,
        "10_motion_presence": ms.get("motion_presence"),
        "11_physics": U,
        "12_transitions_cutcount_proxy": (None if cuts is None else 80 if 2 <= cuts <= 10 else 55 if cuts <= 16 else 35),
        "13_editing_stillgap_proxy": (None if m.get("longest_still_gap_s") is None else
                                      90 if m["longest_still_gap_s"] < 1.2 else 60 if m["longest_still_gap_s"] < 3 else 30),
        "14_colour_proxy": (None if sat is None else 80 if 15 <= sat <= 70 else 50),
        "15_lighting_brightness_proxy": (None if bright is None else 85 if 70 <= bright <= 200 else 50),
        "16_sound_level": ms.get("audio_level"),
        "17_pronunciation": U, "18_diacritics": U,
        "19_speed_wpm_proxy": (None if not wpm else 90 if 85 <= wpm <= 130 else 55),
        "20_sync_avdiff_proxy": (None if av is None else 95 if av <= 0.05 else 50 if av <= 0.3 else 20),
        "21_subtitles": U, "22_text_clarity": U, "23_sfx": U, "24_ending": U, "25_replay": U,
        "26_technical_export": ms.get("technical_export"),
        "27_scientific_accuracy": U, "28_rights": U,
        "29_exclusions_gateflag_proxy": max(0, 90 - 15*len(r.get("gate_flags", []))),
        "30_human_readiness_proxy_capped60": max(0, 60 - 10*len(r.get("gate_flags", []))),
    }

for r in records:
    b = bands(r); r["quality_bands"] = b
    vals = [v for v in b.values() if v is not None]
    r["measured_band_mean"] = round(sum(vals)/len(vals), 1) if vals else None
    r["measured_band_count"] = len(vals)
    r["classification"] = ("OWNER_REJECTED" if r["owner_status"].startswith("REJECTED")
                           else "NOT_ANALYZED" if r["status"] != "ANALYZED"
                           else "REJECT_REBUILD_measured<70" if (r["measured_band_mean"] or 0) < 70
                           else "NEEDS_TREATMENT_measured70_80" if r["measured_band_mean"] <= 80
                           else "MEASURED_CANDIDATE_ONLY_human_gate_still_required")

records.sort(key=lambda r: r["video_id"])
(B / "REELS_INDEX.json").write_text(json.dumps(
    {"account_id": "MUSE-04", "snapshot": "2026-12-22 Asia/Amman",
     "note": "Paths are workspace-relative; no videos in public package. "
             "measured_band_mean is NOT a quality verdict; UNKNOWN bands excluded.",
     "records": records}, ensure_ascii=False, indent=1), encoding="utf-8")

cols = ["video_id", "relative_path", "category", "owner_status", "sha256", "duplicate_of_id",
        "file_size_bytes", "status", "classification", "measured_band_mean"]
with open(B / "REELS_INDEX.csv", "w", newline="", encoding="utf-8") as fh:
    wtr = csv.DictWriter(fh, fieldnames=cols + ["duration_s", "width", "height", "fps",
                                                 "has_audio", "still_ratio_core",
                                                 "dead_hook_windows", "gate_flags"])
    wtr.writeheader()
    for r in records:
        t, m = r.get("technical", {}), r.get("motion", {})
        wtr.writerow({**{c: r.get(c) for c in cols},
                      "duration_s": t.get("duration_s"), "width": t.get("width"),
                      "height": t.get("height"), "fps": t.get("fps"),
                      "has_audio": t.get("has_audio"),
                      "still_ratio_core": m.get("still_ratio_core"),
                      "dead_hook_windows": ";".join(map(str, m.get("dead_hook_windows") or [])),
                      "gate_flags": ";".join(r.get("gate_flags", []))})

band_names = list(records[0]["quality_bands"].keys()) if records else []
with open(B / "QUALITY_SCORES.csv", "w", newline="", encoding="utf-8") as fh:
    wtr = csv.writer(fh)
    wtr.writerow(["video_id", "category", "owner_status", "measured_band_mean",
                  "measured_band_count_of_30", "classification"] + band_names)
    for r in records:
        wtr.writerow([r["video_id"], r["category"], r["owner_status"], r["measured_band_mean"],
                      r["measured_band_count"], r["classification"]] +
                     ["UNKNOWN" if r["quality_bands"][b] is None else r["quality_bands"][b]
                      for b in band_names])

uniq = [r for r in records if not r.get("duplicate_of_path")]
def agg(rows):
    durs = [r["technical"]["duration_s"] for r in rows if r.get("technical", {}).get("duration_s")]
    still = [r["motion"]["still_ratio_core"] for r in rows if r.get("motion", {}).get("still_ratio_core") is not None]
    return {"count": len(rows),
            "duration_median_s": round(statistics.median(durs), 2) if durs else None,
            "duration_lt25": sum(d < 25 for d in durs), "duration_30_40": sum(30 <= d <= 40 for d in durs),
            "still_ratio_median": round(statistics.median(still), 3) if still else None}
stats = {
    "total_files": len(records), "unique_sha256": len(uniq),
    "duplicates": len(records) - len(uniq), "reel_groups": len(groups),
    "analyzed_unique": sum(1 for r in uniq if r["status"] == "ANALYZED"),
    "failed_unique": sum(1 for r in uniq if r["status"] != "ANALYZED"),
    "total_bytes": sum(r["file_size_bytes"] or 0 for r in records),
    "by_category": Counter(r["category"] for r in records),
    "by_category_unique": Counter(r["category"] for r in uniq),
    "gate_flags_unique": Counter(g for r in uniq for g in r.get("gate_flags", [])),
    "classification_unique": Counter(r["classification"] for r in uniq),
    "all_unique": agg(uniq),
    "our_reels_unique_excl_stock": agg([r for r in uniq if r["category"] != "third_party_stock_footage_not_our_reel"]),
    "pending_approval_unique": agg([r for r in uniq if r["owner_status"].startswith("REJECTED")]),
    "pending_ids_in_scheduling_index": len(PENDING_IDS),
    "motion_error_unique": Counter(r["motion"].get("motion_error") for r in uniq if r.get("motion", {}).get("motion_error")),
    "analyzer_versions_unique": Counter(r.get("analyzer_version") for r in uniq),
    "analysis_seconds_total_unique": round(sum(r.get("analysis_seconds") or 0 for r in uniq), 1),
}
(B / "analysis/SUMMARY_STATS.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1, default=dict), encoding="utf-8")

errors = []
for flag, count in stats["gate_flags_unique"].most_common():
    examples = [r["video_id"] for r in uniq if flag in r.get("gate_flags", [])][:8]
    errors.append({"error_id": f"MUSE04-E{len(errors)+1:03d}", "flag": flag,
                   "unique_videos_affected": count,
                   "pct_of_unique": round(100*count/max(1, len(uniq)), 1),
                   "example_video_ids": examples})
(B / "ERROR_DATABASE.json").write_text(json.dumps(
    {"account_id": "MUSE-04", "basis": "unique sha256 only, analyzer v1.2.0 gates",
     "errors": errors}, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(stats, ensure_ascii=False, indent=1, default=dict))
