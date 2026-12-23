# RESUME — Reels-Master-Factory (2026-12-23)

## Goal
Build a world-class, autonomous, zero-cost, open-source Reels production factory runnable locally on CPU by all 4 MUSE accounts (`MUSE-01`..`MUSE-04`) without ongoing AI quota dependency, while maintaining strict rights, safety, and harsh self-critique gates.

## Current State
- **Active branch:** `feat/factory-v1-leidenfrost-pipeline` (`main` untouched).
- **Continuation trigger:** `2735a175-c0df-5d92-bb54-b2d72929cd27` (`*/30 * * * *`, `Asia/Amman`, current conversation — paused at delivery pending Saleem's review; re-enable anytime for the next phase).
- **Baselines preserved:** `R0001 v1` (`canvas2d`: `1tQkMYofZE28iEAbjP2VX38gbB39rFd9l`), `R0001 v2` (unsynced: `10aEDkNO5rx72CgMyr14PJhWExCK7g7xn`), `R0001 v2.1` (beat-synced: `1BsSRGpSV7X6joU1nPrvFf797FraCcXmR`).
- **Latest Cinema Upgrade — `R0001 v3 cinema` (`PROTOTYPE`, Drive ID `1sjUFSWD_e_1uKUD2DqUS3y6LktL4ebK7`):**
  - 5 v3 visual/physics upgrades in `src/visual/scenes/leidenfrost_cinema_3d.js` + non-musical Foley (`water_plink`, `pan_sizzle`) in `src/audio/sfx_synth.py`.
  - Parallel 2-worker rendering (`workers=2`, `-video_track_timescale 30000`) in `src/visual/engines/webgl_3d.py`: **`2.32 fps`** aggregate (`473.63s` wall, `1098` frames, `font_loaded=true`).
  - **`qa_gate`:** Technical **`PASS` (`6/6`)**, `1080×1920`, `30fps`, `36.532s`, `freeze=0`, `static=0.007`, `loop_mae=4.31` (`LOOP_STILL_MAE=1.278`), `-14.12 LUFS`, `peak=-1.5 dB`, `27` cues.
  - **`creative_critic --timing`:** **`PASS_DIRECTORIAL_HEURISTICS` (`0` flags!)**, `TRANSITION_GHOST_RISK` `1 -> 0`, `beat_sync=4/4` (`max_offset=0.152s`), `opening_hold=0.5s`, `ui_clutter=0.0279`, `phone_focal_contrast=2.915`, `first_second_kinetic_hook=0.0817`.
- **Commercial Arabic Male Voice Breakthrough:**
  - **`OpenBMB/VoxCPM2` (`Apache-2.0`, ungated) via `tc-mb/llama.cpp-omni` (`MIT`):** Verified Beat 1 on 4-vCPU (`VoxCPM2_R0001_beat1_male_ar.wav`, Drive ID `1VjYNAH0fGF76n9lJafm7mvJjJ4ioI--A`): `13.92s`, `48 kHz`, `-14.03 LUFS`, `RTF=11.06×`, **100% exact Arabic word match** on audio check! Full 5-beat swap held because `RTF=11.06× > 8.0×` threshold in initial bench.
  - **`audarai/Audar-TTS-V1-Flash` (`AudarAI Open License v1.0` commercial OK):** Raw male gallery samples uploaded (`1WtQQDvVahIQCEb3ln3NrGT3jll23ZX5E`, `1S98FqY-Jb_ROoDk_7EHLNXR_grw5JqlA`). Fail-closed `audar_gguf_local` adapter added to `src/audio/voice_engine.py` & `src/pipeline/build_reel.py` (requires free `HF_TOKEN` for gated `neuphonic/neucodec`; rejects female voices; never auto-flips `owner_listening_approved`).
  - **Hard-rejected:** `oguzeldereli/ttf-home` (`PolyForm Noncommercial 1.0.0`), `oddadmix/Nabra-82M-v0.1` (female-only).
- **Multi-Fidelity Recipe Optimizer + Local MCP + 3 Skills (`EXP-010`):**
  - `src/optimizer/recipe_simulator.py` + `registry/recipe_space.json` (`199M` zero-red-line combos) + `registry/recipe_ledger.jsonl` (`8` real runs, `0` audience rows -> **`COLD_START_UNVERIFIED`**) + `registry/map_elites_archive.json`.
  - Live `1,000,000`-recipe CPU benchmark: **`0.443s`** (`2,258,419/s`), `124,754` feasible (`0` red lines), Head A `LOO-MAE=3.614`, `LOO-Spearman=0.976` (prior-assisted at `n=8`), `beta=1.65`, **`96/96` MAP-Elites niches**, **`8` Pareto champions**.
  - Zero-dependency local stdio MCP server (`src/mcp/factory_mcp_server.py`, 6 tools, `Content-Length` + line JSON-RPC) + 3 skills (`.agents/skills/reels-factory-{optimize,produce,audit}/SKILL.md`) + `docs/factory/MCP_AND_SKILLS_GUIDE.md`.
- **Shared Capabilities Hub:** `https://github.com/moaz76943-creator/Saleem-AI-Capabilities-Hub` (consulted selectively; logged in `OSS_RD_RADAR.md`).

## Done
- `R0001 v3 cinema` rendered, verified (`6/6 PASS`, `0` critic flags), visually inspected (`contact_sheet` + `270px`), uploaded to Drive `1tEYlmeF2XgUCSAgeYaELODBJnlsl3cyN` (`1sjUFSWD_e_1uKUD2DqUS3y6LktL4ebK7`), extras in `1fpwoKu03aBAA5bhDUZPdkJWrKsV2els0`, attached & bookmarked (`R0001_leidenfrost_v3_cinema_prototype.url.json`).
- `webgl_3d.py` upgraded to 2-worker parallel chunked concat (`workers=2`).
- `sfx_synth.py` upgraded with `water_plink` and `pan_sizzle` (100% non-musical Foley).
- `voice_engine.py` & `build_reel.py` upgraded with fail-closed `audar_gguf_local` adapter + 6-layer `_write_runtime_rights`.
- `VOICE_RIGHTS_AUDIT_2026.md`, `EXPERIMENTS.md` (`EXP-009`, `EXP-010`), and `OSS_RD_RADAR.md` updated with all real measurements & rejections.
- `recipe_simulator.py`, `factory_mcp_server.py`, 3 `.agents/skills/`, `MCP_AND_SKILLS_GUIDE.md`, and `tests/test_optimizer_and_mcp.py` built and verified on `N=1,000,000` live CPU run.

## Decisions
- Keep WebGL2 Analytical 3D (`scale=0.50`, `workers=2`) as primary 3D CPU engine.
- Keep `owner_listening_approved=false` and `rights_gate_publish=BLOCKED` until Saleem listens himself and picks the commercial voice path.
- Keep `Head B` (audience retention) strictly disabled (`COLD_START_UNVERIFIED`) until `>= 10` real published rows exist in `registry/recipe_ledger.jsonl`.
- Never weaken `creative_critic.py` or `qa_gate.py` thresholds.
- Never use `oguzeldereli/ttf-home` (`PolyForm NC`) or female voices (`Nabra-82M`).

## Blockers
- **Commercial voice sign-off (`publish_blocked=true`):** `R0001 v3 cinema` video currently carries `edge_tts_prototype` (`ar-SA-HamedNeural`) for fast prototyping. To unlock commercial ad monetization, Saleem picks ONE of: (a) approve `VoxCPM2` (`Apache-2.0` + `MIT`, ungated, local CPU `~6.5 min/reel`) after listening to `1VjYNAH0fGF76n9lJafm7mvJjJ4ioI--A`, (b) accept Apache-2.0 terms on `neuphonic/neucodec-onnx-decoder` and provide a free `HF_TOKEN` for `Audar-TTS-V1-Flash` (`0.55B`), or (c) supply consented `human_wav`.
- **Audience metrics:** `UNKNOWN` (`COLD_START_UNVERIFIED`, `0/10` real published rows) until approved real-world publishing.
- **Owner review:** `REQUIRED_OWNER_SALEEM` on `R0001_leidenfrost_v3_cinema_prototype.mp4` (`1sjUFSWD_e_1uKUD2DqUS3y6LktL4ebK7`).

## Next Step
Await Saleem's review of `R0001 v3 cinema` (`1sjUFSWD_e_1uKUD2DqUS3y6LktL4ebK7`) and voice choice (`VoxCPM2` vs `Audar-TTS-V1-Flash` + `HF_TOKEN` vs `human_wav`). Once he approves a commercial voice, hot-swap narration onto the preserved separable `visual_only.mp4` / `visual_sfx_master.mp4` (`1CswnyHPchtjAV_zgA-BUODmkDocH9rTY`) with zero 3D re-render, run `qa_gate --mode publish`, then plan `R0002` from the top diverse Pareto niches in `registry/map_elites_archive.json` (e.g. `mechanical_cutaway x microscopic_plunge` or `hybrid_visual_storytelling x microscopic_plunge`).

## How to Verify
1. Unit & regression tests: `python3 -m unittest discover -s tests -v` (expect `67/67 OK`).
2. Secret scan: `python3 scripts/secret_scan.py .` (expect `CLEAN: 0 finding(s)`).
3. Creative beat-sync critic: `python3 src/quality/creative_critic.py <video.mp4> --timing <timing_plan.json>` (expect `0` flags).
4. Style diversity: `python3 src/pipeline/style_registry.py reels/R0001_leidenfrost_v2/reel_spec.json`.
5. 1M recipe simulation: `python3 src/optimizer/recipe_simulator.py simulate --n 1000000 --mode publish --budget-min 12 --seed 42`.

## Key Files
- `AGENTS.md`, `CURRENT_STATE.md`, `RESUME.md`
- `docs/factory/VOICE_RIGHTS_AUDIT_2026.md`, `docs/factory/OSS_RD_RADAR.md`, `docs/factory/MCP_AND_SKILLS_GUIDE.md`, `experiments/EXPERIMENTS.md`
- `registry/recipe_space.json`, `registry/recipe_ledger.jsonl`, `registry/map_elites_archive.json`
- `src/optimizer/recipe_simulator.py`, `src/mcp/factory_mcp_server.py`, `.agents/skills/`
- `src/visual/scenes/leidenfrost_cinema_3d.js`, `src/visual/engines/webgl_3d.py`
- `src/audio/sfx_synth.py`, `src/audio/voice_engine.py`, `src/pipeline/build_reel.py`
- `src/quality/creative_critic.py`, `src/quality/rights_gate.py`, `tests/test_factory_regression.py`, `tests/test_optimizer_and_mcp.py`
