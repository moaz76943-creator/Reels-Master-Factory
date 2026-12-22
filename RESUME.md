# RESUME — Reels-Master-Factory (2026-12-22)

## Goal
Build a world-class, autonomous, zero-cost, open-source Reels production factory runnable locally on CPU by all 4 MUSE accounts (`MUSE-01`..`MUSE-04`) without ongoing AI quota dependency, while maintaining strict rights, safety, and harsh self-critique gates.

## Current State
- **Active branch:** `feat/factory-v1-leidenfrost-pipeline` (`main` untouched).
- **Baselines preserved:** `R0001 v1` (`canvas2d`) and earlier `R0001 v2` (unsynced) kept intact for A/B comparison.
- **v2.1 beat-synced upgrade complete (PROTOTYPE):** `reels/R0001_leidenfrost_v2/` rendered via decoupled `webgl_3d` (`scale=0.50` + native `1080x1920` `CairoLocal`) with `computeShotSchedule()` locking shots to `timing_plan.json` (`4/4` beats synced, `max_offset=0.152s`), 3D-projected Shot 2 caliper, feathered boiling-puddle wet rim, brighter dielectric water refraction, `270px`-legible labels, `36.534s`, `2.18 fps`, `static=0.007`, `loop_mae=4.13`, `qa_gate` Technical `PASS` (`6/6`), `opening_hold 11.0->0.5s`, `phone_focal_contrast 2.61->2.901`.
- **Shared Capabilities Hub integrated selectively:** `https://github.com/moaz76943-creator/Saleem-AI-Capabilities-Hub` (checked through `86bd6a0`, 46 items; latest delta `resvg-js`/`sharp`/`FAIL-004/005` logged in `docs/factory/OSS_RD_RADAR.md`).

## Done
- Decoupled multi-engine factory (`src/visual/engines/`: `base.py`, `canvas2d.py`, `webgl_3d.py`, `blender_cli.py`) + PR #1 full-input `_fingerprint` / `_cache_hit` integrity checks.
- Added 16-style anti-repetition catalog & checker (`registry/style_catalog.json`, `registry/style_history.json`, `src/pipeline/style_registry.py`).
- Upgraded `src/quality/creative_critic.py` with `--timing` `BEAT_VISUAL_DESYNC` guard (catches `b5` desync on earlier v2; verifies `4/4` on synced v2).
- Added `window.getShotSchedule()` + 2 permanent beat-sync regression tests; full suite passes **`61/61 OK`**.
- Caught & fixed Shot 2 rim-clip camera bug (`y=0.19 <= rimH=0.22`) at `t=16.61s` via contact-sheet visual inspection; re-rendered cleanly with cached audio.
- Benchmarked WebGL2 Analytical 3D (`2.18 fps` @ `0.50`) vs Blender 4.0.2 Cycles CPU (`0.027 fps`), plus 3 experimental 6s openings (`EXP-007`) and `EXP-008` beat-sync polish.

## Decisions
- Keep WebGL2 Analytical 3D Raytracing (`scale=0.50`) as primary 3D CPU engine; keep `canvas2d` for editorial reels and `blender_cli` optional.
- Keep Pillow+`libraqm` / Canvas2D `CairoLocal` mandatory for Arabic RTL karaoke per `EXP-003`; do NOT switch karaoke to `libass`.
- Do NOT relax `creative_critic.py` thresholds to hide the `30.5s` boiling-puddle hard-cut contrast alert (`TRANSITION_GHOST_RISK`); document honestly.
- Keep `R0001 v2 synced` strictly as `PROTOTYPE` until Saleem reviews visually/aurally and clears commercial voice rights.

## Blockers
- **Commercial Arabic voice rights (`publish_blocked=true`):** `edge_tts_prototype` (`ar-SA-HamedNeural`) is prototype-only; commercial monetization requires consented `human_wav` or audited `SILMA TTS v1` (`Apache-2.0` + owned `<8s` male ref WAV). Hub candidates `Audar-TTS-V1-Flash` / `VoiceTut-TTS` / `fasih` remain `UNVERIFIED`.
- **Audience metrics:** `UNKNOWN` until approved real-world publishing.
- **Owner review:** `REQUIRED_OWNER_SALEEM` on `R0001_leidenfrost_v2_synced_prototype.mp4`.

## Next Step
Await Saleem's visual/audio review of `R0001_leidenfrost_v2_synced_prototype.mp4`; once approved, clear commercial Arabic voice rights (`human_wav` or audited `SILMA TTS v1`) and either approve R0001 v3 commercial master or pick the next topic in a distinct visual style via `style_registry.py`.

## How to Verify
1. Unit & regression tests: `python3 -m unittest discover -s tests -v` (expect `61/61 OK`).
2. Secret scan: `python3 scripts/secret_scan.py .` (expect `CLEAN`).
3. Creative beat-sync critic: `python3 src/quality/creative_critic.py <video.mp4> --timing <timing_plan.json>`.
4. Style diversity: `python3 src/pipeline/style_registry.py reels/R0001_leidenfrost_v2/reel_spec.json`.
5. Handoff check (Hub): run `skills/shared/agent-handoff-resume/scripts/handoff_check.py RESUME.md` from `Saleem-AI-Capabilities-Hub` (expect `ok: true`).

## Key Files
- `AGENTS.md`, `CURRENT_STATE.md`, `RESUME.md`
- `docs/factory/MUSE_INTEGRATION_GUIDE.md`, `docs/factory/OSS_RD_RADAR.md`, `docs/factory/VOICE_RIGHTS_AUDIT_2026.md`
- `benchmarks/ENGINE_BENCHMARK.md`, `experiments/EXPERIMENTS.md`
- `reels/R0001_leidenfrost_v2/reel_spec.json`, `src/visual/scenes/leidenfrost_cinema_3d.js`, `src/visual/webgl_runner.html`
- `src/visual/engines/webgl_3d.py`, `src/pipeline/build_reel.py`, `src/pipeline/style_registry.py`, `src/quality/creative_critic.py`
