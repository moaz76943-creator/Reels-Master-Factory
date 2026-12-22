# ROOT_CAUSES_MASTER — problem / root cause / fix / regression test

| Problem | Root cause (type) | Permanent fix | Regression test |
|---|---|---|---|
| Slideshow/frozen scenes | template + model decision | internal-action templates; frozen>0.5s/still gate in code | synthetic frozen video must flag (tests/) |
| Bad pronunciation under high scores | process: score substituted for listening | diacritized script, ASR diff as filter, human/owner listening, rights-clean male voice | known-bad pronunciation sample must be caught; score alone never approves |
| Foreigner-sounding Arabic | voice/diacritics/pace not verified | naturalness check in every review/consultation; owner rule 2026-12-22 | blind listening sample per voice/style |
| Dry cuts / bad transitions | editing without event logic | motivated transitions; cut/freeze measurement | cut-time + frozen segment report per reel |
| Quantity before template proof | process | one sample -> owner verdict -> version -> batch | no batch without sample verdict in registry |
| Unplayable exports (4:4:4) | settings not asserted | export contract 1080x1920/30/H.264 yuv420p/AAC/faststart | ffprobe assert in analyzer |
| Tests/partials mixed with finals (88% partials MUSE-03) | file management | status label per ID; final/draft/intermediate folders | inventory classification audit |
| Dependency breakage (av/hf_hub) | unpinned environment | pinned freeze + smoke tests | benchmarks/tool_tests.py after install |
| Token/resource waste | re-reading logs, full-res decode | checkpoints, sampled gray frames, single-pass ffmpeg, smart samples | runtime budget per cycle |
| Success claimed without metrics | process | 24/72h metrics registry; UNKNOWN stays UNKNOWN | published reel without metrics row = incomplete |
| Oldest-first scheduling | queue habit | best-first rank: pronunciation+transitions+rating, cultural 30-40s preferred | schedule audit vs rank |
| Unknown-rights voice/assets | rights not proven per item | rights manifest fail-closed; Hamed blocked until proven | manifest check before publish/upload |

## Cultural vs educational rules (separated)
- Cultural/scientific (kharej al-nas): >25s minimum, 30-40s preferred,
  simplified Fusha understood first hearing, safe topics, curiosity hook,
  no people/faces/animals/women/sharp tools, male voice, no music.
- Educational language (Deep Focus / Learn English Daily): >=10s,
  sentence lessons A2-B1, scene explains meaning muted, clear male voice
  natural pace, big LEARN ENGLISH DAILY badge + subscribe/follow end card,
  objects/scenes only, no living beings.
- Shared: zero paid, no music, red lines, best-first scheduling,
  pronunciation+transitions verified, UNKNOWN != success.

## Infographic & motion graphics (independent section)
- Infographic: one idea per frame, hero element readable muted in 1s,
  large text in safe zones, numbers only with source, no plus-sign-like
  symbols except clear math, soft pleasant shapes.
- Motion: internal action (elements move relative to each other), cause->
  effect chains, parallax, physics-consistent easing; zoom/pan alone is
  not motion; verify with motion series + still_ratio, not intention.
- Tools candidates tested/registered: FFmpeg, OpenCV, PySceneDetect,
  Manim (partials dominate MUSE-03 archive — manage render parts),
  ImageHash for near-duplicates. Remotion rejected (license/paid >3).
