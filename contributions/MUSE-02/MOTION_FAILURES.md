# MOTION_FAILURES — MUSE-02 (after Astra review, CHANGES_REQUIRED)

Reference labels: owner verdicts + Gemini critic scores + measured static ratio.
Calibration set: benchmarks/motion_v2_calibration.jsonl (8 videos).

| Failure | Success example | Failure example | Cause | Measurement | Compute cost |
|---|---|---|---|---|---|
| Slideshow / static image | coffee-bag-v1 (94): sequential option badges break S2 freeze | reel 005 owner «ممل جدا وتافه»; 4-unique-image batch failed 8/8 | template asks for no real motion | masked_static_ratio, freeze segments ≥1s, unique assets ≥6 | v1 analyzer ~6 core-sec/reel |
| Frozen behind moving caption | phantom-vibration-v1: masked motion stays high | troxler-fading-v1 static 0.269; stopped-clock-v5 static 0.254, motion 0.0088 | caption/badge animation masks dead scene | frozen_behind_caption_ratio (motion_v2, caption band y60–85% excluded) | included in v2 |
| Zoom-only fake motion | cloudy-ice-v1 motion 0.0837, static 0 | early zoom-only reels (E2); ease-then-hold segments | decorative scale change, no semantic motion | zoom_score_median (radial flow) + low masked motion = suspect | Farneback flow, main v2 cost |
| Camera/element confusion | macro cut into flour clump (flour-clumps 93.5) | pan over still image sold as cinematic | global shift without element change | camera_shift_median (phaseCorrelate) vs masked motion | cheap |
| Dry/unmotivated cut | match/whip into next option (glass-farq repair 82→91) | transitions/loop weakest axis 7.5 even at 91 | transition as afterthought | dry_cut_candidates (hist corr <0.55 + diff spike); human confirms motivation | cheap |
| Graphics invade caption | magnet-fridge Manim 9.5/10 zone discipline | Manim-caption overlap 8/8 in one batch; yogurt-lid diagram under caption | group scale not propagated; check after merge | caption_edge_density + peak-frame assert before merge | peak frame render only |
| Weak first seconds | phenomenon mid-action frame 1 | reel 012: scene near-empty 0.6–1.5s while title animates | title-first template | first_0.5/1/3/5s masked motion independent | included |
| Long shot | segment ≤4.35s writing rule | chickpea first measure longest shot 7.6s; biscuit 5.2s frozen options | segments written before duration math | PySceneDetect longest shot ≤4.5s (hist method undercounts — do not gate on it) | ~7.6s/132MiB per reel measured |
| Template cloning | structure rotation A/B/C (chickpea first B above 90) | six-pack 2026-12-19 rejected 0/6, cloned template | same skeleton, same organs | asset/scene diversity gate; structure label per reel | negligible |

Rules: analyzer = triage, not approval gate, until calibrated against human
labels (VISUAL_REGRESSION_TESTS.md). UNKNOWN never passes.
