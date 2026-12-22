# SUMMARY — MUSE-02 (2026-12-22)

## Inventory (measured, SHA-256)
- Video files found: **5,544** | Unique by SHA-256: **5,215** | Duplicates: 329
- Groups (idea/version heuristic): 5,389 | IDs: `MUSE-02-R####-V##`, stable, do not renumber
- Categories: Manim partial fragments 2,752 · project clips 2,119 · finals/drafts 311 ·
  qualification experiments 238 · archive 114 · voice tests 7 · test 2 · other 1
- Total size ≈ 4.0 GB. Originals NOT in this pack (public repo rule).

## Technical analysis (ffprobe, all unique)
- Attempted: 5,215 · succeeded: **5,213** · probe errors: 2
- 1080x1920: 5,174 · 30fps: ~5,173 · H.264: 5,211 · subtitle stream: 0 (captions are burned)
- Has audio: 373 / 5,215 (fragments/clips are mostly silent by design)
- Finals/drafts (311): median duration 25.2s; 154 in 25–40s, **152 under 25s**, 3 over 40s;
  309 are 1080x1920. Short finals = drafts/language/short formats mixed
  with cultural reels — duration gate must be applied per format, not blindly.

## Motion/audio analysis (OpenCV sampled + ffmpeg)
- Completed: **642 videos** (finals/drafts 309, archive 112, qualification 212, voice/other/test 9).
  Project clips (1,352 eligible) and Manim fragments: technical only in this pass.
- Finals motion: median motion_mean 0.043, median static_ratio 0.000, max static 0.269
  (troxler-fading), 14/309 with freeze segments >=1s, 0/309 static_ratio >0.3.
- Audio loudness: n=363, median -14.08 LUFS, 334/363 within -14±1, 9 silent tracks,
  8 true-peak values above 0 dBTP, max +1.86 (clipping risk).
- WARNING: histogram scene-cut estimate undercounts cuts on template reels
  (median longest scene 12s is a method artifact); gate shot length with PySceneDetect.
- Per-video results: `analysis/_state.json` (keyed by SHA-256) + aggregates in
  `motion_reports/AGGREGATE.md` and `audio_reports/AGGREGATE.md`.
- Method limits: 2fps sampling misses fast transitions; frame-diff ≠ semantic motion;
  ASR ≠ pronunciation proof. Labelled estimates, not ground truth.

## Quality reality (critic scores, audience UNKNOWN)
- Batch of 100: 53 approved by exception, 47 rejected, **none above 80**.
- Later individual production: 11 above 90 (best coffee-bag / pasta-stick 94),
  evening batch 7 approved 82–87, 3 rejected, 12 UNKNOWN (attachment limit).
- Voice: **no owner-approved voice yet** — the top blocker.
- Audience retention/views: **UNKNOWN**. Do not present critic scores as success.

## Top defects (evidence in ERROR_DATABASE.json)
ASR/emphatics · Manim-caption collision · static/slideshow · caption segmentation ·
long shots · word truncation · hook burning · stale badges · duration/tail ·
false claims/inflated self-score · inventory without measurement · image violations.

## Tools
- Working+tested: FFmpeg 9.1, OpenCV 5.1.0, PySceneDetect 0.7.4, ImageHash 5.0.3,
  librosa 1.0.1 (wav only), faster-whisper 1.2.1 (numpy input; tiny Arabic poor), ManimCE 0.22.1.
- Unavailable: MediaInfo, original Whisper (substitutes documented).
- Banned: Remotion (owner+license), tiny-voca/eSpeak/Supertonic.
- Researched candidates: OpenCV 91, Three.js 90, FFmpeg xfade 90, PySceneDetect 88,
  ManimCE 87, Rapier 85, pymunk 84, Motion Canvas 83, Revideo 81, gl-transitions 81.
