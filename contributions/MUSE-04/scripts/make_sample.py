#!/usr/bin/env python3
"""Smart sample + contact sheets from REELS_INDEX.json.
Best5/worst5/median5 by measured_band_mean (our reels only), one per
category, seeded random 5; dedup. Sheets: frames at 0.5/1/3/5/mid/end."""
import json, random, subprocess
from pathlib import Path
from PIL import Image, ImageDraw

B = Path(__file__).resolve().parent.parent
ROOT = Path.home() / "workspace"
idx = json.loads((B / "REELS_INDEX.json").read_text(encoding="utf-8"))["records"]
ours = [r for r in idx if not r.get("duplicate_of_path")
        and r["category"] not in ("third_party_stock_footage_not_our_reel", "silent_intermediate")
        and r["status"] == "ANALYZED" and r.get("measured_band_mean") is not None]
ranked = sorted(ours, key=lambda r: r["measured_band_mean"], reverse=True)
sample, seen = [], set()
def add(r, why):
    if r["video_id"] not in seen:
        seen.add(r["video_id"]); sample.append({**r, "sample_reason": why})
for r in ranked[:5]: add(r, "best5_measured")
for r in ranked[-5:]: add(r, "worst5_measured")
mid = len(ranked) // 2
for r in ranked[mid-2:mid+3]: add(r, "median5_measured")
cats = {}
for r in ranked: cats.setdefault(r["category"], r)
for c, r in sorted(cats.items()): add(r, f"category_sample:{c}")
random.seed(404)
for r in random.sample(ours, min(5, len(ours))): add(r, "random_seeded_404")
# unique problems: first example of each gate flag
flags = {}
for r in ours:
    for f in r.get("gate_flags", []): flags.setdefault(f, r)
for f, r in sorted(flags.items()): add(r, f"unique_problem:{f}")

out_dir = B / "contact_sheets"; out_dir.mkdir(exist_ok=True)
for r in sample:
    dur = r["technical"].get("duration_s") or 10
    times = [0.5, 1, 3, 5, dur/2, max(0.5, dur-1)]
    imgs = []
    for t in times:
        tmp = f"/tmp/muse04_sheet_{r['video_id']}_{t}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i",
                        str(ROOT / r["relative_path"]), "-frames:v", "1",
                        "-vf", "scale=180:320", "-y", tmp], capture_output=True)
        try: imgs.append(Image.open(tmp).convert("RGB"))
        except Exception: imgs.append(Image.new("RGB", (180, 320), (40, 40, 40)))
    sheet = Image.new("RGB", (180*3, 320*2 + 28), (20, 20, 20))
    for i, im in enumerate(imgs):
        sheet.paste(im, ((i % 3)*180, (i//3)*320 + 28))
    d = ImageDraw.Draw(sheet)
    d.text((6, 6), f"{r['video_id']} {r['sample_reason']} dur={dur}s "
                   f"measured={r['measured_band_mean']}", fill=(255, 255, 0))
    sheet.save(out_dir / f"{r['video_id']}.jpg", quality=82)
    r["contact_sheet"] = f"contact_sheets/{r['video_id']}.jpg"

keys = ["video_id", "relative_path", "category", "sample_reason", "measured_band_mean",
        "classification", "gate_flags", "contact_sheet", "script_first_sentence"]
(B / "analysis/SAMPLE.json").write_text(json.dumps(
    [{k: r.get(k) for k in keys} for r in sample], ensure_ascii=False, indent=1), encoding="utf-8")
print(f"sample={len(sample)}")
for r in sample: print(r["video_id"], r["sample_reason"], r["measured_band_mean"], r["relative_path"])
