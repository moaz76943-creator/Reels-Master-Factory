# src/ — tool index and honest test status

All tools are Python 3 stdlib only (FFmpeg/ffprobe on PATH where noted),
take `--help`, print text by default and JSON with `--json`, and use exit
codes 0 = pass, 1 = fail/flag, 2 = usage or environment error. No tool
contains personal paths, accounts, or secrets; run
`python3 scripts/secret_scan.py src scripts tests configs assets` to check.

Spec constants shared across tools: 1080x1920, 30 fps, H.264/AAC,
cultural reels >= 25 s, language reels >= 10 s, -14 LUFS, silence gaps
<= 0.22 s, karaoke cues of 2-3 words, visual change about every 2.5 s.

| Tool | What it does | Needs | Test status |
|---|---|---|---|
| `quality/video_probe.py` | ffprobe spec check (`--kind cultural\|language`) | ffprobe | Unit-tested (mock probe data) + integration-tested on a generated sample: PASS at 1080x1920/30fps/h264/aac/12.0s as language, correctly FAIL as cultural (<25s) |
| `quality/freeze_detect.py` | Frozen/static segment report (slideshow reject) | ffmpeg | Log parser unit-tested; integration: PASS_MOTION (0 segments) on the moving synthetic sample. Not yet run on a real frozen reel |
| `audio/audio_qc.py` | Silence gaps > 0.22 s + integrated loudness vs -14 LUFS | ffmpeg | Parser/judgement unit-tested; integration: PASS on synthetic sample (-14.05 LUFS measured, 0 long gaps) |
| `subtitles/subtitle_check.py` | Karaoke timing: order, overlap, gaps, 2-3 words, line length, Arabic/RTL, bidi controls; JSON (incl. edge-tts word-boundary ticks) or SRT | — | Unit-tested (good/overlap/gap/word-count/ticks/SRT). Not yet run on production subtitle files |
| `arabic/arabic_tts_lint.py` | Arabic TTS trap patterns (hamza/heh sukun, final sukun, digits, Latin acronyms) + warnings | — | Unit-tested. Cleaned-up generalisation of an internal checker; rule set is small and should grow from real mispronunciation logs |
| `quality/critic_scene_check.py` | Scene pacing: visual change ~every 2.5 s, flag shots > 4.5 s. PySceneDetect AdaptiveDetector if installed, else FFmpeg scene detection | ffmpeg; optional scenedetect | Shot logic unit-tested; FFmpeg fallback integration-tested (correctly flagged the single-scene synthetic sample for motion verification). PySceneDetect path NOT tested here — package not installed in the build environment |
| `quality/scorecard_validator.py` | 30-section scorecard: >80 pass, 70-80 rework, <70 reject, red line = reject, mean never compensates. `--template` prints a blank card | — | Unit-tested incl. boundaries (80 = rework, one 69 rejects despite mean >95, red line rejects at 100) |
| `animation/manim_vertical_template.py` | Vertical 1080x1920/30fps Manim scene template, continuous motion, loop-back ending | manim (render only) | **Syntax-checked only — NOT render-tested.** Manim was not installed in the build environment. First render on a Manim machine is the real test; Arabic text path is a placeholder and must be verified visually |
| `../scripts/validate_registry.py` | Validates `registry/tools.json`: required fields, six categories (animation, audio, subtitles, quality, publishing, research), duplicates; `UNKNOWN` and new categories are warnings, not errors | — | Unit-tested on synthetic registries. Not yet run against the real registry file (built in parallel) |
| `../scripts/secret_scan.py` | Scans for e-mails, API-key/token shapes, bearer tokens, private keys, personal absolute paths, `.env` files | — | Unit-tested; self-scan of `src scripts tests configs assets` = CLEAN, 0 findings. A clean scan is necessary, not sufficient, for safe sharing |
| `../scripts/make_synthetic_sample.py` | Generates a local synthetic 1080x1920/30fps MP4 (bouncing box + moving bar + 440 Hz tone near -14 LUFS); `--silent` for failure-case tests | ffmpeg | Integration-tested in the build environment (see video_probe row). Output is a test signal: never publish or commit it; delete after use |

## Running the tests

```bash
python3 -m unittest discover -s tests -v
```

30 tests, stdlib `unittest` (no pytest dependency). The synthetic-sample
integration test is skipped with a stated reason if ffmpeg/ffprobe are
absent. Known gap: no test renders the Manim template or exercises the
PySceneDetect backend, because neither package was available where this
was built — both are documented as untested rather than assumed working.
