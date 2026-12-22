# RESUME — Reels-Master-Factory (2026-12-22)

## Goal
Build a world-class, autonomous, zero-cost, open-source Reels production factory runnable locally on CPU by all 4 MUSE accounts (`MUSE-01`..`MUSE-04`) without ongoing AI quota dependency, while maintaining strict rights, safety, and harsh self-critique gates.

## Current State
- **Active branch:** `feat/factory-v1-leidenfrost-pipeline` (`main` untouched).
- **v1 baseline preserved:** `reels/R0001_leidenfrost/` and `src/visual/scenes/leidenfrost_reel.js` intact for A/B comparison.
- **v2 upgrade complete (PROTOTYPE):** `reels/R0001_leidenfrost_v2/` uses the decoupled `webgl_3d` Analytical 3D Raytracing engine (`scale=0.50` + native `1080x1920` `CairoLocal` overlay), tightened to 76 words (`script_validator`: PASS, `36.532s`), karaoke cue schema fixed (`start`/`end` + `{text, start, end}`), seamless loop verified (`loop_mae=3.85`), `qa_gate` Technical `PASS` (6/6), and `creative_critic.py` `PASS_DIRECTORIAL_HEURISTICS` (`opening_hold 11.0->1.0s`, `ui_clutter 0.1125->0.0215`, `hook_motion 0.0231->0.0861`). **Known v3 fix:** bind `sBounds` in `leidenfrost_cinema_3d.js` to `timing_plan.json` beat boundaries (currently fractional, causing visual-beat offset).
- **Shared Capabilities Hub integrated selectively:** `https://github.com/moaz76943-creator/Saleem-AI-Capabilities-Hub` linked in `AGENTS.md`, `docs/factory/MUSE_INTEGRATION_GUIDE.md`, `docs/factory/OSS_RD_RADAR.md`, and `docs/factory/VOICE_RIGHTS_AUDIT_2026.md` (optional, never loaded whole, never uploads private data).

## Done
- Decoupled multi-engine factory (`src/visual/engines/`: `base.py`, `canvas2d.py`, `webgl_3d.py`, `blender_cli.py`) with full-file SHA-256 `compute_content_digest()`.
- Added 16-style anti-repetition catalog & checker (`registry/style_catalog.json`, `registry/style_history.json`, `src/pipeline/style_registry.py`).
- Added deterministic creative critic with A/B diff (`src/quality/creative_critic.py`).
- Benchmarked WebGL2 SDF vs Analytical 3D Raytracing vs Blender 4.0.2 Cycles CPU (`benchmarks/ENGINE_BENCHMARK.md`: `0.18 -> 2.09+ fps` at `0.50` vs `0.027 fps` Cycles CPU).
- Built & compared 3 experimental 6s openings (`EXP-007` in `experiments/EXPERIMENTS.md`): fused Opening C (slow-mo paradox) + A (3D tracking chase) + B (micro-gap plunge).
- Built full `R0001_leidenfrost_v2_prototype.mp4` (`36.532s`, `1080x1920`, `30fps`, `H.264+AAC`, `-14.11 LUFS`), verified contact sheet + `270px` mobile shrink preview, and ran `creative_critic.py` A/B + Hub `analyze_reel.py`.
- Added permanent karaoke pixel regression test; full suite passes `57/57 OK`.
- Live-tested Hub skills: `agent-handoff-resume/handoff_check.py` (ADOPTED, `ok: true`) and `reels-visual-critic/analyze_reel.py` (SECONDARY benchmarked vs our richer `creative_critic.py`).

## Decisions
- Keep WebGL2 Analytical 3D Raytracing (`scale=0.50`) as primary 3D CPU engine; keep `canvas2d` for editorial reels and `blender_cli` optional for hero stills/GPU machines.
- Keep Pillow+`libraqm` (or Canvas2D `CairoLocal`) mandatory for Arabic RTL karaoke per `EXP-003`; do NOT switch karaoke to `libass`.
- Do NOT adopt any Hub/OSS tool automatically; verify license, security, commercial output rights, and CPU speed locally first.
- Keep `R0001 v2` strictly as `PROTOTYPE` until Saleem reviews visually/aurally and approves next step; zero batch production or publishing yet.

## Blockers
- **Commercial Arabic voice rights (`publish_blocked=true`):** `edge_tts_prototype` (`ar-SA-HamedNeural`) is prototype-only; commercial monetization requires consented `human_wav` or audited `SILMA TTS v1` (`Apache-2.0` + owned `<8s` male ref WAV). Hub candidates `Audar-TTS-V1-Flash` and `VoiceTut-TTS` are `UNVERIFIED` / `UNKNOWN`.
- **Audio-visual shot boundary desync (`R0001 v2`):** hardcoded fractional `sBounds` instead of `timing_plan.json` beat boundaries (fix in v3 template before mass production).
- **Audience metrics:** `UNKNOWN` until approved real-world publishing.
- **Owner review:** `REQUIRED_OWNER_SALEEM` on `R0001_leidenfrost_v2_prototype.mp4`.

## Next Step
Await Saleem's visual/audio review of `R0001_leidenfrost_v2_prototype.mp4` vs preserved v1; once approved, bind `sBounds` dynamically to `timing_plan.json` beats, soften `scale=0.50` boiling puddle aliasing & caliper anchor, and resolve commercial Arabic voice rights (`human_wav` or audited `SILMA TTS v1`) before any publish/batch work.

## How to Verify
1. Unit & regression tests: `python3 -m unittest discover -s tests -v` (expect `57/57 OK`).
2. Secret scan: `python3 scripts/secret_scan.py .` (expect `CLEAN`).
3. Style diversity: `python3 src/pipeline/style_registry.py reels/R0001_leidenfrost_v2/reel_spec.json`.
4. Script check: `python3 src/arabic/script_validator.py reels/R0001_leidenfrost_v2/reel_spec.json`.
5. Handoff check (Hub): run `skills/shared/agent-handoff-resume/scripts/handoff_check.py RESUME.md` from `Saleem-AI-Capabilities-Hub` (expect `ok: true`).

## Key Files
- `AGENTS.md`, `CURRENT_STATE.md`, `RESUME.md`
- `docs/factory/MUSE_INTEGRATION_GUIDE.md`, `docs/factory/OSS_RD_RADAR.md`, `docs/factory/VOICE_RIGHTS_AUDIT_2026.md`
- `benchmarks/ENGINE_BENCHMARK.md`, `experiments/EXPERIMENTS.md`
- `reels/R0001_leidenfrost_v2/reel_spec.json`, `src/visual/scenes/leidenfrost_cinema_3d.js`
- `src/visual/engines/webgl_3d.py`, `src/pipeline/build_reel.py`, `src/pipeline/style_registry.py`, `src/quality/creative_critic.py`
