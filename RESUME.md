# RESUME — Reels-Master-Factory (2026-12-23)

## Goal
Build a world-class, autonomous, zero-cost, open-source Reels production factory runnable locally on CPU by all 4 MUSE accounts (`MUSE-01`..`MUSE-04`) without ongoing AI quota dependency, grounded in brutal viewer-focused evaluation and vibrant reusable templates.

## Current State
- **Active branch:** `feat/factory-v1-leidenfrost-pipeline` (`main` untouched).
- **Continuation trigger:** `2735a175-c0df-5d92-bb54-b2d72929cd27` (paused pending Saleem's direction).
- **Honest Owner Verdict on `R0001 v3 cinema` (`1sjUFSWD_e_1uKUD2DqUS3y6LktL4ebK7`):** **REJECTED** as boring academic narration + weak visuals (downgraded honestly to `42.0` in `registry/recipe_ledger.jsonl`). Never cite technical `6/6 PASS` as creative quality.
- **Root-Cause Upgrades Completed (`EXP-011`):**
  1. **Harsh 4-Persona Viewer Simulator (`src/quality/viewer_simulator.py` + 7th MCP tool `simulate_viewer_review`):** rejects old `R0001 v3` at **`13.4/100` (`REJECT_BORING_OR_UGLY`)** — Script `25.0/100` (`CRITICAL`) + Visual `21.2/100` (`40.3%` dark void, `8.2%` detail, `54.5%` repetitive shots).
  2. **Vendored `Three.js 0.188.0` (MIT, offline `2.1 MB`) + `threejs_studio` (`src/visual/engines/threejs_studio.py`):** measured **`1.52 fps`** 2-worker CPU at `720×1280` (`~10.5 min/32s`, `font_loaded=true`).
  3. **`editorial_studio` (`src/visual/engines/editorial_studio.py`):** Kurzgesagt/Vox layered vector storytelling; measured **`15.94 fps`** 2-worker CPU native `1080×1920` (`~1.1 min/32s`, `font_loaded=true`).
  4. **4 Ready-to-Use Studio Templates (`templates/reels/T01..T04` + `scripts/init_reel_from_template.py` + `PLAIN_ARABIC_SCRIPT_BLUEPRINT.md`):**
     - `T01_3d_cutaway_machine` (`threejs_studio`): **`98.4/100`** (`void=0.017`, `detail=0.125`)
     - `T02_3d_ab_experiment` (`threejs_studio`): **`98.3/100`** (`void=0.026`, `detail=0.210`)
     - `T03_3d_micro_plunge` (`threejs_studio`): **`75.1/100`** (`void=0.031`, `detail=0.136`, `sat=0.453`)
     - `T04_editorial_story` (`editorial_studio`): **`100.0/100`** (`void=0.014`, `detail=0.113`, `sat=0.490`)
- **Optimizer + Local MCP + 3 Skills (`EXP-010`):** updated with new engines, honest `R0001 v3 = 42.0`, 7 MCP tools (`src/mcp/factory_mcp_server.py`), and 3 `.agents/skills/`.
- **Commercial Arabic Male Voice Breakthrough:** `VoxCPM2` (`Apache-2.0` + `MIT`, Beat 1 sample `1VjYNAH0fGF76n9lJafm7mvJjJ4ioI--A`) and `Audar-TTS-V1-Flash` (`audar_gguf_local` fail-closed adapter awaiting free `HF_TOKEN`). `owner_listening_approved` stays **`false`**.

## Blockers
- **Commercial voice sign-off (`publish_blocked=true`):** Saleem picks `VoxCPM2` vs `Audar-TTS-V1-Flash` + free `HF_TOKEN` vs consented `human_wav`.
- **Audience metrics:** `UNKNOWN` (`COLD_START_UNVERIFIED`, `0/10` real published rows).

## Next Step
Ask Saleem which ready template (`T01` pressure cooker cutaway, `T02` bright kitchen twin pans, `T03` lotus micro-plunge, or `T04` stone arch colorful editorial) and topic he wants produced as the next full video (stills-first + plain Arabic voice).

## How to Verify
1. Full test suite: `python3 -m unittest discover -s tests -v` (expect `72/72 OK`).
2. Secret scan: `python3 scripts/secret_scan.py .` (expect `CLEAN: 0 finding(s)`).
3. Viewer simulator on old R0001: `python3 src/quality/viewer_simulator.py --spec reels/R0001_leidenfrost_v2/reel_spec.json` (expect `REJECT_BORING_OR_UGLY`).
4. Scaffold a template: `python3 scripts/init_reel_from_template.py --template T04_editorial_story --reel-id R0002_test`.

## Key Files
- `src/quality/viewer_simulator.py`, `src/optimizer/recipe_simulator.py`, `src/mcp/factory_mcp_server.py`
- `src/visual/threejs_kit.js`, `src/visual/engines/threejs_studio.py`, `src/visual/engines/editorial_studio.py`
- `templates/reels/T01..T04/`, `templates/reels/PLAIN_ARABIC_SCRIPT_BLUEPRINT.md`, `scripts/init_reel_from_template.py`
- `assets/vendor/three/` (MIT `0.188.0`), `experiments/EXPERIMENTS.md` (`EXP-011`), `docs/factory/OSS_RD_RADAR.md`, `docs/factory/MCP_AND_SKILLS_GUIDE.md`
