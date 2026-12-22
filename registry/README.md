# Tool Registry — Reels Master Factory (staging)

Local staging only. No accounts, emails, channels, personal paths, or keys belong in this registry.

## Files

| File | Contents |
|---|---|
| `tools.json` | Main registry: array of tool objects (78 tools at last generation). |
| `libraries.json` | Programming-library subset of `tools.json` (Python/JS/native libraries) with key fields only. |
| `licenses.json` | License and commercial-risk summary (voice rights, copyleft, fair-code, weights-vs-code). |
| `models.json` | Models/voices/services (Hamed, Charon, Whisper, SILMA, YOLO weights, …). Services are not libraries. |
| `alternatives.json` | Alternatives map per category/domain, current choice first. |

## Schema (`tools.json` objects)

- `name`, `github_url` (official repo, or `"UNKNOWN"`), `category`, `description`
- `license_code` — verified from the repo license file when stated; `"UNKNOWN"` means **not verified**, never assume permissive.
- `license_models_weights_assets` — weights/assets are licensed separately from code unless stated.
- `commercial_use` — plain-language verdict; `UNPROVEN`/`UNKNOWN`/`conditional` are real answers, not gaps to fill by guessing.
- `stars`, `stars_verified_at`, `last_activity` — from GitHub `search_repositories` on the stated date; otherwise `"UNKNOWN"`. Stars are never invented or rounded from memory.
- `runtime_requirements`, `ram` (`UNKNOWN` until measured on a trial Reel), `gpu_needed`, `cpu_only`, `offline`
- `cost`, `install`, `usage`, `inputs`, `outputs`, `known_issues`, `alternatives`
- `our_trial_result` — only our documented experience; research claims are labelled as not trialled.
- `score_100`, `score_reasons` — our adoption-fit judgment for 30–40s Arabic science Reels (free, zero music, male voice, no faces/people/animals/sharp tools), not a universal quality score.
- `confidence` (`high` = stars + license verified; `medium` = stars verified; `low` = neither), `last_verified`, `version_or_commit_used`, `classification`

## Classifications

| Classification | Meaning | Examples |
|---|---|---|
| `VERIFIED_WORKING` | Used in real production with documented result | Manim, FFmpeg/ffprobe, edge-tts (pronunciation only — commercial voice rights **unproven**), Pillow+libraqm, Python |
| `PARTIALLY_TESTED` | One bounded experiment, not a hard gate | PySceneDetect 0.7.4 (experiment 1), hyperfine (measurement only). Gemini TTS Charon is in `models.json` as a service |
| `FAILED` | Tried and failed / disputed | libass Arabic karaoke — records conflict (failure vs one local success note); retest required before reliance |
| `REJECTED` | Rejected by quality, ban, or decision | Piper (Arabic quality), Tiny Voca (banned), Supertonic3 M1, Remotion (custom license/cost), Ollama/Qwen3 (not now) |
| `RESEARCH_ONLY` | Studied, not trialled by us | Everything else, incl. Postiz (deferred, not rejected: must not delay the experiment) |

## Categories

`video_processing_rendering`, `motion_graphics_procedural_animation`, `animation_2d`,
`animation_3d_camera_lighting`, `physics_particles`, `shaders_vfx`, `vfx_compositing`,
`transitions`, `svg_animation`, `scientific_visualization`, `generative_graphics`,
`typography_arabic`, `arabic_nlp_diacritization`, `tts`, `speech_recognition_timestamps`,
`forced_alignment_timestamps`, `subtitles`, `audio_sfx_enhancement`, `audio_qc_analysis`,
`image_processing_cv`, `background_removal`, `image_enhancement`, `object_detection`,
`optical_flow_motion_qa`, `scene_detection_video_qa`, `video_qa_metrics`,
`duplicate_detection`, `workflow_automation_scheduling`, `scheduling_publishing`,
`automated_testing`, `error_recovery`, `performance_measurement`,
`data_collection_research`, `analytics_retention`, `generative_graphics_llm_local`.

Hooks/retention have no proving tool: they are measured from platform analytics (48h/7d),
pacing checks, and hook A/B variants — see `alternatives.json`.

## Verification method (2026-12-22)

- Stars/activity: GitHub MCP `search_repositories` with `repo:<owner>/<name>` queries, run sequentially.
  A parallel batch failed with non-JSON MCP errors after ~22 calls; sequential retries succeeded.
  Four initially-wrong slugs were corrected by name search (`skia-python/skia-python`,
  `linebender/resvg`, `mbasaglia/glaxnimate`); `python-lottie` authoring repo remained unresolved
  and is recorded as UNKNOWN rather than guessed.
- Licenses: `get_file_contents` on each repo's `LICENSE*`/`COPYING*` file for the tools where
  `license_code` is not `UNKNOWN`; the exact license family is recorded, with weights/assets separated.
- Anything not fetched that day is `"UNKNOWN"` with `last_verified: "UNKNOWN"`.

## Adoption rule

One new technical tool per experiment window; trial on ONE test Reel; adopt only on numeric
proof plus owner approval. A registry entry, star count, or score never adopts a tool by itself.
