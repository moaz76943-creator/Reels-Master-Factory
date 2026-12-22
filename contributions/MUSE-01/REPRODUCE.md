# REPRODUCE — MUSE-01

Requirements: Python 3.10+, ffmpeg/ffprobe on PATH, numpy.

```bash
cd contributions/MUSE-01
# 1) Inventory (hash + dedupe + stable IDs) over your own media roots:
python3 scripts/reels_analyzer.py inventory <ROOT...> --out .
# 2) Technical probe of EVERY unique video (fast, ffprobe only):
python3 scripts/reels_analyzer.py probe_all --index REELS_INDEX.json --out . --workers 6
# 3) Deep visual+audio analysis. Full run (resumable checkpoint):
python3 scripts/reels_analyzer.py analyze --index REELS_INDEX.json --out . --workers 3
#    or a stratified smart sample (seed fixed, ids recorded):
python3 scripts/reels_analyzer.py analyze --index REELS_INDEX.json --out . --workers 3 --sample 150
# 4) Reports (QUALITY_SCORES.csv, ERROR_DATABASE.json, summary):
python3 scripts/reels_analyzer.py report --out .
# 5) Tests (synthetic videos, no private media):
python3 tests/test_reels_analyzer.py
```

Resume semantics: `analysis/checkpoint.jsonl` is keyed by content SHA-256 +
analyzer version. Re-running skips finished videos; bumping
ANALYZER_VERSION forces re-analysis. A crash loses at most the in-flight
videos. Measured cost on this VM: ~15s CPU per 25-35s 1080x1920 reel for
deep analysis (single ffmpeg pass, 2fps gray 72x128 + silence/volume).
