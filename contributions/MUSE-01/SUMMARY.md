# SUMMARY — MUSE-01 (2026-12-22)

## Counts (measured, local code)
- Video files discovered: **1,908** (13.57 GB) across reel-company,
  deep-focus-launch, video-projects, your_files, astra trials, motion
  toolkit, yasmin-reel-agent-1/2.
- Unique contents (SHA-256): **1,823**. Reel groups/versions: **1,514**.
  Exact duplicates: 85 files share content with another file.
- Technical probe (ffprobe): **1,823 / 1,823**.
- Deep visual+audio analysis: **150** stratified sample (seed 20261222,
  proportional by category), 0 failures. Full-run command + resumable
  checkpoint in REPRODUCE.md; full deep run estimated ~2.9h wall on this
  1.5-CPU VM (measured 11m38s per 150) — not claimed as done.
- ASR sample: 8 reels, faster-whisper tiny int8, 25s total.
- Contact sheets: 15 (worst/median/best technical).
- Categories (unique): language_deep_focus 1007, cultural 282, other 482,
  experiment 26, balloon 16, thunder/lightning 7.

## Technical facts (all 1,823)
- 1080x1920: 1790; 30fps: 1805; H.264: 1819; yuv420p: 1802.
- No audio track: 310. Duration median 17.7s; under 10s: 483;
  cultural median 42.0s (above 30-40 target), language median 10.5s.

## Deep sample verdict (harsh)
- **70/150 (46.7%) carry at least one red flag.** Technical score median
  96.6 measures only measurable technical aspects — it does NOT mean the
  reels are good; hook/script/pronunciation/comprehension are UNKNOWN
  per-video until human/ASR review. This gap is our core historical lesson.
- Top measured errors:
- FROZEN_GT_0.5S: 35/150 (23.3%) e.g. MUSE-01-R0003-V01, MUSE-01-R0015-V02, MUSE-01-R0020-V01
- LANGUAGE_UNDER_10S: 30/150 (20.0%) e.g. MUSE-01-R0015-V02, MUSE-01-R0020-V01, MUSE-01-R0085-V01
- SLIDESHOW_LIKE_STILL: 21/150 (14.0%) e.g. MUSE-01-R0007-V01, MUSE-01-R0015-V02, MUSE-01-R0020-V01
- NO_AUDIO_TRACK: 19/150 (12.7%) e.g. MUSE-01-R0470-V01, MUSE-01-R0493-V01, MUSE-01-R0749-V01
- LEADING_SILENCE: 4/150 (2.7%) e.g. MUSE-01-R0289-V01, MUSE-01-R0774-V01, MUSE-01-R0813-V01
- AUDIO_CLIPPING_SUSPECTED: 2/150 (1.3%) e.g. MUSE-01-R0145-V01, MUSE-01-R1436-V01
- CULTURAL_UNDER_25S: 2/150 (1.3%) e.g. MUSE-01-R0759-V01, MUSE-01-R1011-V01
- NON_1080x1920: 2/150 (1.3%) e.g. MUSE-01-R0996-V01, MUSE-01-R1011-V01
- FPS_NOT_30: 1/150 (0.7%) e.g. MUSE-01-R0749-V01
- DECODE_OR_PROBE_ERROR: 1/150 (0.7%) e.g. MUSE-01-R0996-V01

## Tools
- INSTALLED_AND_TESTED: FFmpeg/ffprobe 9.1, OpenCV 5.1.0,
  PySceneDetect 0.7.4, ImageHash 5.0.3, librosa 1.0.1,
  faster-whisper 1.2.1 (tiny/base int8 CPU).
- UNAVAILABLE: MediaInfo binary (ffprobe covers), openai-whisper
  (PyTorch too heavy for 8GB RAM; faster-whisper substitute tested).
- Version pins that matter: av==18.0.0, huggingface_hub==0.36.0
  (newer broke faster-whisper). Full freeze: benchmarks/requirements-venv.txt.

## Self-score of this delivery: 72/100
Strong: real inventory, dedupe, stable IDs, runnable analyzer + tests,
measured errors, honest UNKNOWNs. Weak: deep analysis is a 150 sample not
all 1,823; no per-video hook/script/pronunciation scoring; ASR tiny only;
no platform metrics (UNKNOWN); other accounts' contributions not received.
