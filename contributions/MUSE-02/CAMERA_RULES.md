# CAMERA_RULES — MUSE-02

1. Camera moves only to reveal information: dolly into macro (flour-clumps
   success), orbit to show depth, tilt following a flow. Pan/zoom over a still
   is slideshow (failure: early zoom-only reels).
2. Separate camera from element motion in measurement: phase-correlation global
   shift = camera; caption-masked residual = elements. Both near zero = frozen.
   Camera high + elements zero = fake motion suspect.
3. Zoom-only detection: radial optical-flow score >0.6 with masked motion
   <0.02 flags suspect (motion_v2); human confirms.
4. Lighting/shadow must agree with camera: moving camera over flat-lit still
   exposes the fake. Prefer procedural scenes (Manim/Three.js) where light is
   consistent; Three.js is the camera-test candidate (research score 90,
   production value UNVERIFIED here).
5. Small-phone composition: subject ≥60% frame height, caption zone y68–78%
   empty of graphics, badges ≤4–5 words, one attention center per shot.
   Test: shrink to 270px wide — subject and question still readable?
6. Continuity: exit direction = entry direction next shot; match-cut on shape
   where possible; never cut mid-sentence (owner rule 2026-12-22).
7. Cost: camera test = one test reel per engine, same script; measure render
   sec + critic score. No engine adopted by research score alone.
