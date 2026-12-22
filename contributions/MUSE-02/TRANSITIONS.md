# TRANSITIONS — MUSE-02

| Type | Success | Failure | Measure | Cost |
|---|---|---|---|---|
| Match-cut on shape | glass-farq repair: transitions axis rose with motivated cuts | dry cuts weakest axis 7.5 at score 91 | dry_cut_candidates + human motivation check | negligible |
| Whip to next option | sequential badges at spoken word (coffee-bag 94) | badge 3 lives <0.8s (pasta-stick defect) | badge lifetime ≥0.8s, timing vs narration ±200ms | alignment data |
| Zoom-through to macro | flour-clumps macro strongest shot | zoom-only over still (slideshow) | zoom score + masked motion after arrival | flow analysis |
| Motion-continuity cut | particle flow continues across scenes (steam/heat) | stream_loop resetting Manim (documented bug; fix tpad) | flow direction correlation across cut | moderate |
| xfade dissolve | selective use between evidence scenes | crossfade-everything = slideshow with dissolves | count dissolves/reel; >3 suspect | FFmpeg xfade cheap |
| Hard cut on beat | option reveal at spoken word | cut before sentence completes (owner red line) | last-word end vs cut time from alignment | alignment data |

Rules: transition must answer "why now"; sentence completes before scene
changes; tail ≤0.38s silent or loop dies; loop last frame matches hook frame
(assert angle/position, never claim unmeasured match — the 160–170° lesson).
