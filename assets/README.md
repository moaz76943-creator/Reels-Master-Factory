# assets/

This repository contains **no binary assets**: no videos, images, audio,
fonts, or model weights. Reasons: licensing (every asset needs its own
rights record — code licence does not cover voices, fonts, or images),
repository size, and reproducibility.

How assets are produced instead:

- **Test video**: generate locally with
  `python3 scripts/make_synthetic_sample.py -o /tmp/sample.mp4`
  (FFmpeg only, no external files). Delete it after testing; `*.mp4`
  belongs in `.gitignore`.
- **Animation frames/video**: rendered locally from code in `src/`
  (for example the Manim template in `src/animation/`), never committed.
- **Voices, fonts, sound effects, images**: obtained per production run
  from their original sources, each with a documented licence/rights
  record kept with the production notes — not vendored here. If a rights
  question is unresolved (for example commercial use of a TTS voice),
  the asset is not used for monetised output until it is resolved.
- **Reference stills for review**: generated locally during QC and
  discarded; only the numeric QC reports are kept.
