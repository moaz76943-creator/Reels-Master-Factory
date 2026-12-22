# Open-Source R&D Radar (`OSS_RD_RADAR`)

Department-by-department GitHub discovery log. **Rule:** Adopt a tool ONLY after isolated testing proves a measurable advantage with commercial-clean licensing. Never repeat a rejected experiment without a new technical reason.

| Department | Tool / Repository | License | Commercial Output? | Status | Evidence / Reason |
|---|---|---|---|---|---|
| 3D Cinema & Shaders | **WebGL2 GLSL ES 3.00** (in-house `engines/webgl_3d.py` + `webgl_runner.html`) | MIT / Repo first-party | YES | **ADOPTED** | True 3D perspective, PBR brushed metal, refraction, soft shadows, SwiftShader CPU-capable, zero CDN, crisp native 1080×1920 `CairoLocal` overlay. |
| 3D Offline Photorealism | **Blender 4.0+** (`engines/blender_cli.py`) | GPL-3.0 (outputs owned by creator) | YES | **BENCHMARKED** | Adapter + probe scene ready; see `benchmarks/ENGINE_BENCHMARK.md` for live Cycles CPU timing vs WebGL2. |
| 3D Scene Graph / VFX | `mrdoob/three.js` + `pmndrs/postprocessing` + `Alchemist0823/three.quarks` | MIT | YES | WATCHLIST | Best next step for multi-object mechanical cutaways, exploded views, and miniature worlds (no npm install yet to keep lean). |
| 3D Procedural / WebGL Alt | `BabylonJS/Babylon.js` / `godotengine/godot` | Apache-2.0 / MIT | YES | WATCHLIST | Godot headless Movie Maker useful later for rigid-body physics scenes (`miniature_worlds`). |
| Physics Simulation | `bulletphysics/bullet3` (`PyBullet`) / `taichi-dev/taichi` | zlib / Apache-2.0 | YES | WATCHLIST | Useful for real multi-body collisions & fluid sims when precomputing trajectories exported to JSON for WebGL2/Blender. |
| Math / Vector Explainers | `ManimCommunity/manim` | MIT | YES | OPTIONAL | Retained template `src/animation/manim_vertical_template.py`; avoided as default due to `partial_movie_files` bloat (88% archive waste) and weak Arabic shaping. |
| Motion Choreography | `juliangarnier/anime` (Anime.js) | MIT | YES | WATCHLIST | Lightweight easing/timeline helper if building future HTML/Canvas2D editorial reels. |
| Arabic TTS (Commercial AI) | `SILMA-AI/silma-tts` (150M) | Apache-2.0 | YES w/ owned `<8s` ref WAV | **TOP CANDIDATE** | Needs GPU or patience on CPU + consented male ref WAV. |
| Arabic TTS (Word Align / ASR) | `k2-fsa/sherpa-onnx` | Apache-2.0 | YES | WATCHLIST | Pure C++/ONNX local CPU ASR & forced alignment candidate to verify human WAV word timings offline. |
| Arabic Diacritizer | `TigreGotico/Rawi` (v3) | Apache-2.0 | YES | WATCHLIST | Candidate for automating `text_tts_vocalized` draft checks on MUSE machines. |
| Arabic TTS (Hard-Banned) | `xtts-v2`, `Fasih-TTS-V1`, `EGTTS`, `Habibi SAU/UAE/Unified` | CPML / `CC-BY-NC-SA` | **NO** | **REJECTED** | Non-commercial inheritance (CPML or SADA cascade trap). |
| Video Encoding & QC | `FFmpeg 6.1+` + `NumPy` + `Pillow (libraqm)` | LGPL/GPL CLI; BSD/HPND | YES | **ADOPTED** | Zero OpenCV wheel bloat; powers `video_probe`, `freeze_detect`, `motion_audit`, `creative_critic`, `sfx_synth`, `rtl_karaoke_renderer`. |
| Scene Cut Analysis | `Breakthrough/PySceneDetect` | BSD-3 | YES | WATCHLIST | Optional upgrade for `critic_scene_check.py`; currently covered cleanly by FFmpeg scene + `creative_critic.py` layout correlation. |
| Quality / Anti-Cheat | `src/quality/creative_critic.py` (in-house) | Repo first-party | YES | **ADOPTED** | Catches stagnant openings (`>4.5s`), UI card clutter, crossfade ghost spikes, phone focal contrast, and first-1.5s hook delta with A/B diff. |
| Quality (Hub Skill) | `Saleem-AI-Capabilities-Hub/skills/reels/reels-visual-critic` | MIT | YES | **TESTED (SECONDARY)** | Lightweight stdlib+FFmpeg checker (`analyze_reel.py`); useful standalone for MUSE, though narrower than our `motion_audit.py` + `creative_critic.py`. |
| Context / Handoff (Hub Skill) | `Saleem-AI-Capabilities-Hub/skills/shared/agent-handoff-resume` | MIT | YES | **ADOPTED** | `handoff_check.py` validates `RESUME.md` sections, token budget (`<2500`), date, and secret patterns; passed cleanly on our `RESUME.md`. |
| 3D Modeling (Hub Watchlist) | `wrong-nebula/sculta` (Rust B-rep MCP) | GPL-3.0 | Verify | WATCHLIST | `SECURITY_REVIEWED / UNVERIFIED` on Hub; CAD focus may not fit fluid/explainer reels without isolated test. |
| Arabic TTS (Hub Watchlist) | `audarai/Audar-TTS-V1-Flash` / `oaattia/VoiceTut-TTS` | AudarAI v1.0 / Apache-2.0 | **UNKNOWN** | WATCHLIST | Tracked on Hub as `UNDER_REVIEW / UNVERIFIED`; requires full 6-layer license & MSA/Egyptian pronunciation audit before use. |
| Arabic Subtitles (Caution) | `libass` (`0.17.3`, listed on Hub CPU index) | ISC | YES | **NOT FOR KARAOKE** | Hub verified basic line timing only (did not test Tashkeel/BiDi word-level shaping); `EXP-003` keeps Pillow+`libraqm` mandatory for Arabic RTL karaoke. |
