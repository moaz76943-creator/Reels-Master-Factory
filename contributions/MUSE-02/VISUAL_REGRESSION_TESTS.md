# VISUAL_REGRESSION_TESTS — MUSE-02 (calibrated 2026-12-22)

Reference set: benchmarks/motion_v2_calibration.jsonl (8 reels, human/critic
labels) + synthetic zoom-only video generated for detector testing.

| Test | Threshold (triage) | Calibration evidence | Cost/reel |
|---|---|---|---|
| Masked static ratio | flag >0.10 | troxler 0.282, stopped-clock 0.237 vs good reels 0–0.02 | v2 ~17–32s wall under CPU quota |
| Frozen behind caption | flag >0.05 | stopped-clock 0.068 highest; good reels 0 | included |
| Zoom/pan-only fake | camera_shift_median >0.01 | synthetic zoom 0.0252 vs real ≤0.0026 (10x). Radial flow score FAILED synthetic (0.004) — removed as criterion | included |
| Dry-cut candidates | hist corr <0.55 | phantom 8 cuts match PySceneDetect 9 scenes; chickpea 0 cuts = undercount warning | included |
| Caption intrusion proxy | edge density in y60–85% | cloudy-ice 0.205 outlier vs magnet 0.006; proxy only, peak-frame assert decides | included |
| First-seconds motion | report 0.5/1/3/5s, no hard gate yet | magnet-fridge (93) first3s only 0.0069 — low early motion can still score; do not gate blindly | included |
| Longest shot | PySceneDetect ≤4.5s | hist method median 12s = artifact, banned as gate | ~7.6s + 132MiB |
| Unique assets | ≥6, no image >5s | 4-image batch failed 8/8 | negligible |
| Silent comprehension | muted human/critic sample | not yet run at scale — UNKNOWN | critic sample |
| Shrink clarity | readable at 270px | contact-sheet check | negligible |

Status: triage thresholds from 8 labeled reels + 1 synthetic. NOT an approval
gate until validated on ≥30 human-labeled reels. Every false claim lesson
applies: assert behind every number.
