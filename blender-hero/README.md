# Blender parallel render package — ice-race-01

Public-safe: procedural scene (`build_scene.py`, sha256
db7f4fe39b0d8128fc04dbdb0b217f820ed66a2ac1d54383af9a0dae1199d8e5)
+ CC0 Poly Haven assets (see `assets/LICENSES.md`). No secrets, no
private data. Zero music; objects only.

## Layout in the public repo
- `.github/workflows/blender-hero.yml` at the repo root.
- `blender-hero/build_scene.py` + `blender-hero/assets/LICENSES.md`.
- The binary CC0 assets are NOT committed: the workflow downloads them
  at runtime from dl.polyhaven.org and md5-verifies each file against
  the official Poly Haven API record (fail-hard). This keeps the push
  text-only and the beauty gate intact.

## Test protocol
1. Push to branch `blender-hero-test`: test90 runs automatically
   (3 shards x 30 frames = f1-90, res 50% = 540x960, samples 8,
   matching the local measurement of ~73 s/frame for frame 45).
   Or dispatch `blender-hero-ice-race-01` manually with mode `test90`.
2. Record each shard's wall time and frame count from the run log;
   compare total wall time against the local estimate (~73 s x 90
   single queue); frame-to-frame variance is UNKNOWN until measured.
3. Only after test90 passes, dispatch mode `hero`
   (hook 1-120, collapse 674-805, payoff 886-1034 = 401 frames)
   at the resolution/samples the test justifies.
Artifacts: `blender-test90-<shard>` / `blender-<segment>-frames`,
7-day retention. Reasonable use only: rendering this project's assets.
