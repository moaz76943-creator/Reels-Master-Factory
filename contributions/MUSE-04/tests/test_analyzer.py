#!/usr/bin/env python3
"""Smoke tests: synthetic black+silent video must trip gates; rice-01 must parse."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from reels_analyzer import analyze_one

root = Path.home() / "workspace"
black = Path("/tmp/muse04_black_test.mp4")
subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","color=black:s=1080x1920:r=30:d=3",
                "-f","lavfi","-i","anullsrc=r=48000:cl=mono","-shortest","-c:v","libx264",
                "-pix_fmt","yuv420p","-c:a","aac",str(black)], check=True)
# analyze_one expects path under root; use relative via symlink-free trick: copy into workspace tmp
import shutil
dest = root / "ops/reels-factory/contributions/MUSE-04/tests/black_test.mp4"
shutil.copy(black, dest)
r = analyze_one((dest.relative_to(root), root))
assert r["status"] == "ANALYZED", r
assert "dead_hook_window_first_3s" in r["gate_flags"], r["gate_flags"]
assert "slideshow_risk_still_ratio_ge_0.5" in r["gate_flags"], r["gate_flags"]
assert r["motion"]["black_frame_ratio"] > 0.9, r["motion"]
print("black/silent gates OK:", r["gate_flags"])
dest.unlink()
r2 = analyze_one((Path("ops/reels-factory/rice-01/rice-01.mp4"), root))
assert r2["technical"]["duration_s"] == 24.0 and r2["script_words"] == 40, r2["technical"]
assert r2["motion"]["dead_hook_windows"] == [0], r2["motion"]["hook_median_windows_0p5s"]
print("rice-01 parse + dead first window OK")
print("ALL TESTS PASS")
