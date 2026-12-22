# ANTIGRAVITY_ADVICE — MUSE-02 (motion/animation/camera specialty)

Evidence base: 5,544 video files inventoried (5,215 unique SHA-256), factory logs
(267 evaluation cycles, 311 permanent-solution sections, 64-row error registry,
178 Gemini-review files). Audience data = UNKNOWN; Gemini scores are critic scores.
Confidence is stated per recommendation in RECOMMENDATIONS.md.

## 1. Biggest mistakes
- Shipping slideshow: static AI images + light zoom called "motion" (owner: «ممل جدا وتافه», reel 005).
- Claiming checks that never ran: a "matched loop" with ~160–170° angle difference; caption capsule claimed present, absent 22.67–24.00s; self-score 8.5 on a video frozen 16.4s.
- Building bureaucracy instead of a sample: 16 sections, 100-tool program, 100 videos before the owner saw one. Owner cancelled all of it (2026-12-18). Three rules only.
- Producing inventory without publishing/measuring: QUEUE grew to ~142 packages, zero retention data.
- Letting Manim graphics touch the caption zone in 8/8 reels of one batch — a layout bug repeated because peak-frame check happened after merge, not before.

## 2. Why quality missed
No single cause: voice (emphatic consonants ح/ص/ق/ض/ط), caption segmentation, static scenes, and template cloning each capped scores. Batch of 100: 53 approved by exception, 47 rejected, none above 80. Fixing one axis while others cap at 70 yields 70.

## 3. Most repeated problem
ASR/pronunciation confusion on emphatics (18/64 registry rows) and Manim-caption overlap (16/64). Both are *system* problems (voice choice, layout constants), not per-reel accidents. Fix constants, not reels.

## 4. Tools that wasted time
- Qualification lines that never passed 80: PixiJS, Rapier towers (42→54), MapLibre (hook 46→72), ECharts (44/44), Babylon Rubik (35). Lesson: a new library does not rescue weak idea/direction.
- edge-tts Hamed on Levantine text: broke words, flipped meaning («بلا اهتزاز»→«بالاهتزاز»), pronunciation 25/100.
- Any tool adopted by registration in a list instead of a test reel with numbers.

## 5. Tools worth developing
FFmpeg (spine), ManimCE (scientific middle scene), PySceneDetect+OpenCV (anti-static gate), faster-whisper (alignment/check only), Meta Image 2 (owner-mandated stills). Candidates to test one at a time: Revideo/Motion Canvas (Remotion replacement), Three.js (camera), pymunk/Rapier (semantic physics). See GITHUB_TOOLS_RESEARCH.md.

## 6. Looked good, failed in practice
- Remotion: tested 82/100, RTL fine — banned by owner + non-OSI license. Technical success ≠ adoptable.
- Zoom/pan as "cinematic motion": fails freeze detection and owner eye.
- qa_gate 18/18 PASS while real defects (word truncation, emphatics) passed through. A gate that passes everything is decoration.
- loudnorm single-pass: delivered -17.4 LUFS not -14. Two-pass with measured_* required.

## 7. Why some videos are boring
One visual idea stretched: 4 unique images reused over 7–9s shots; option segment 5.2s on a frozen image; ease completes then holds; no new information per 2.5s. Boredom = information rate collapse, measurable as static-sample ratio + scene length.

## 8. Why hooks failed
Burning the answer in first 6s; two options instead of three; both options arguably correct (pasta: «قلة الماء» and «نشا سطحها»); option image revealing the answer; repeating the hook question in the tail instead of a new question.

## 9. Improve first second
First frame must already contain the phenomenon mid-action (not title animating over empty scene — reel 012 audit: scene near-empty 0.6–1.5s). Motion in frame 1, subject large, question visible. Measure: motion_first_1s_mean + brightness/occupancy of first sampled frame.

## 10. Improve first three seconds
Three options on screen by ~3s, badges appearing *at the spoken word*, each badge a literal excerpt of narration. No advice/solution before the penultimate scene. Shot map written before render, not discovered after.

## 11. Prevent static scenes
Hard gates, not intentions: ≥6 unique assets; no image >5s; visual change every ~2.5s; freeze_check + PySceneDetect longest-shot ≤4.5s before queue; static_sample_ratio threshold in analyzer. Sequential option badges are the cheapest honest motion.

## 12. Natural motion
Motion must carry meaning: particles showing steam, arrows showing force, scale change showing growth. Decorative drift reads as slideshow. Physics (pymunk/Rapier) only when the phenomenon *is* physics; otherwise procedural easing with anticipation/overshoot, never linear, never ease-then-hold.

## 13. Transitions
Dry cuts were the weakest remaining axis even in a 91-scored reel (transitions/loop 7.5). Use motivated transitions: match-cut on shape, whip to next option, zoom-through into macro. FFmpeg xfade is a tool, not a decision — crossfade everything = slideshow with dissolves.

## 14. Pronunciation
Voice choice is the bottleneck (Spirited Canyon weak on ح/ص/ق/ع; owner has not approved any voice by ear yet). Preventive word substitution before build (زيت→الدهن) beat repair after render. ASR re-transcription is a smoke alarm, not proof of correct makhraj.

## 15. Prevent diacritic errors
Written captions: no tashkeel. Spoken script: fully diacritized internally. Gate: tashkeel count in burned caption = 0 (qa_gate). Manim Text drops Arabic words — MarkupText required. Never let TTS guess an undiacritized emphatic hero word.

## 16. Rhythm
Segment ≤4.35s before render (≤7–8 words); speech 125–138 wpm-ish pace; cut silence >0.22s; tail ≤0.38s or loop dies; reach 30s with meaning words, never by slowing below ~125.

## 17. Synchronization
Badge at spoken word (±150–200ms early for third badge so it lives ≥0.8s); caption capsules by meaning unit, min 900ms; forced alignment (faster-whisper/CTC) for word timing, proportional timing is a known defect source.

## 18. Reduce memory
Sample, don't load: 2 fps at 144x256 for motion metrics; stream hashing; one video at a time; CPU quota here is ~1.5 cores — parallelism beyond 4 workers thrashes. Manim partial_movie_files exploded to 2,752 fragments: clean or cap them.

## 19. Reduce render time
Cache by content hash (analyzer does); reuse unchanged scenes; render Manim at final size once (no upscale passes); measure with hyperfine before claiming speedups. Remotion test: 4s scene took 26.4s (~6.5x realtime) — budget accordingly for any web renderer.

## 20. Reduce tokens
Local code first (this analyzer), compressed summaries second (contact sheet + JSON + motion series), deep review only on smart samples (best/worst/median/per-style/per-defect/random). Never send hundreds of videos to a model. 148 QUEUE files is what token waste looks like as inventory.

## 21. Convert to standalone software
Inventory/dedupe, ffprobe specs, motion/static/scene metrics, loudness/silence, caption tashkeel/orphan lint, badge-narration match, truncation check, shot-length gate, loop angle check. All deterministic — see scripts/reels_analyzer.py + existing qa_gate/batch_gate/banner_lint/freeze_check concepts.

## 22. Truly needs AI
Idea selection, hook writing, scientific accuracy judgment, image generation (Meta Image 2 mandated), voice synthesis, final critic pass (Gemini). Everything measurable should not consume AI calls.

## 23. Needs human review
Voice approval by owner's ear (still pending — nothing publishes safely without it), religious/cultural sensitivity, scientific claims, any face/person/animal that slipped into generated images, license decisions.

## 24. Detect inflated self-evaluation
Require an automated assert behind every claim in a production file; compare self-score vs external critic score delta and alarm on >10; random-sample re-review; UNKNOWN never counts as pass. History: self 8.5 vs frozen video; claimed loop vs 160° off.

## 25. Prevent repeated errors
Every owner/Gemini note becomes: rule + gate + test, in that order, same day. Error registry with counts; a defect seen twice is a system bug. PERMANENT-SOLUTIONS grew to 311 sections — useful only because gates (batch_gate, banner_lint) enforced parts of it.

## 26. Visual design
Subject large and centered, light pastel background, minimal elements, caption zone y 68–78% kept empty by graphics (Manim elements y 18–60%), safe margins, badge ≤4–5 words, active badge gold, accumulated badges visible. Crowded = rejected even if correct.

## 27. Scenario development
Daily phenomenon + practical benefit, not specialized trivia (owner rejected «وين المعلومة»). Structure: hook question → 3 options → evidence scenes → reveal → new tail question → loop to hook frame. No dangerous try-at-home topics.

## 28. Choose strong ideas
Test: can a viewer predict wrongly with confidence? Is there a visible before/after? Does it matter tomorrow morning (kitchen, body, phone, weather)? If the phenomenon can't be *shown* moving, pick another idea — narration over stills is the failure mode.

## 29. Test virality
You cannot from critic scores. Publish small, measure skip/retention/share/save at 48–72h, then scale the winning structure. Gemini advised inventory cap 10 and measuring first 4 — not yet applied; that is the single biggest missing loop.

## 30. Avoid completely
Music; women/people/faces/animals/sharp tools/smoke/alcohol/religious symbols; Remotion; banned voices (tiny-voca/eSpeak/Supertonic); publishing under owner's personal name; >1080p; unknown-rights assets; claiming unrun checks; waiting idle for a reviewer instead of parallel work.

## 31. First five experiments
1. Anti-static gate A/B: same reel with/without sequential badges + macro cut; measure static ratio + critic score.
2. Camera move test: Three.js dolly/orbit on one phenomenon vs Manim-only; render time + score.
3. Physics semantics: pymunk simulation of the actual phenomenon vs decorative particles.
4. Transition set: match-cut vs xfade vs dry cut on identical scenes; critic + (when published) retention.
5. Hook variants: 3 hooks, same body; critic first, audience when possible. One variable at a time (Astra appendix rule).

## 32. Starting over
One complete sample first, owner watches/listens, then scale. Voice approval before mass production. Publish-and-measure loop from week one. Gates as code from day one. Inventory cap. No tool adopted without a test reel and numbers.

## 33. Permanent solutions not yet achieved
Approved male Arabic voice; audience measurement loop; PySceneDetect as hard gate (still experimental); Manim caption-zone collisions fully eliminated; inventory cap; Arabic RTL verification in Motion Canvas/Revideo (UNVERIFIED).

## 34. Integrate existing libraries
FFmpeg spine; ManimCE middle scene; Meta Image 2 stills; faster-whisper alignment; PySceneDetect+OpenCV gate; local gates (qa/batch/banner/freeze). Add ONE new tool at a time via test reel (owner/Astra rule), never a stack migration.

## 35. Run without depending on me
Deterministic pipeline + gates + this knowledge pack + analyzer with resume/cache; AI only at idea/hook/critic points with quota failover; every claim assert-backed; owner touchpoints reduced to voice approval and exception decisions.

## 36. Errors owner caught that I missed
Personal-name publishing scheduled; complexity bureaucracy; «بلا موسيقى» written in bios; reel with no information + chemical danger; voice quality; slowness/serial work; email naming confusion. Pattern: owner catches *purpose* errors, I catch *parameter* errors. Build purpose checks.

## 37. Wasted resources
142-package QUEUE inventory; 2,752 Manim partial fragments kept; qualification lines below 80 continued; repeated full-batch Gemini sends hitting 10-attachment limit (12 UNKNOWN); re-rendering instead of substituting one word pre-build.

## 38. Learn from rejected videos
Rejected set is the training set: static ratio, shot length, caption defects, and hook structure of the 47/100 rejected vs 53 approved define thresholds. Keep failures, label them, never delete — this pack indexes them instead.

## 39. Variety without template cloning
Rotate structures (A: 3 options; B/C variants), rotate middle-scene engine (Manim / physics / camera / macro), rotate hook type (question / myth / prediction / mistake). Template v3 became «gold standard» then a cloning risk — same skeleton, different organs.

## 40. Improve quality each version
Version = one defect class eliminated with a gate proving it, score delta recorded, no regression on other axes. chickpea 79.8→85.7→90.0 and glass 82→91 show repair works when defects are named; batch production without naming defects does not improve.
