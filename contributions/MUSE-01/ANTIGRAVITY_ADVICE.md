# ANTIGRAVITY_ADVICE — MUSE-01

Evidence base: 1,908 video files discovered in this account's workspace,
1,823 unique contents, 1,514 reel groups/versions; ffprobe on all 1,823;
deep visual+audio code analysis on a stratified sample of 150 (seed
20261222); owner judgments 2026-12-16..21 (OWNER_FEEDBACK.md). Where a
number is not measured it says UNKNOWN. A model score never proved
pronunciation, learning, or spread in our history — treat every claim
below that lacks a measurement as a hypothesis to test.

## The 40 questions

1. **Biggest mistakes.** (a) Slideshow production: static generated images
   with slow zoom/pan passed off as motion. (b) Voice chosen by metrics and
   model scores, not ears: samples scored 82 and 85 by an external model
   were judged by the owner as bad, incorrect pronunciation. (c) Quantity
   before a qualified template: hundreds of reels stacked on an unproven
   style. (d) Bureaucracy: gates/departments on paper while one script did
   everything. (e) Exporting pixel formats (High 4:4:4) the owner's phone
   could not play.
2. **Why quality fell short.** No single owner of the final second-by-second
   experience; each stage optimized its own metric. Pronunciation, motion
   continuity, and comprehension were never measured together on the exact
   final file before approval.
3. **Most repeated problem.** Near-static scenes + weak/unclear Arabic
   narration, discovered after rendering instead of before. See
   ERROR_DATABASE.json frequencies from the measured sample.
4. **Tools that wasted time.** Paper evaluations of libraries never
   installed; heavyweight TTS trials with unclear licenses; repeated
   re-reading of huge logs (token burn) instead of checkpoints.
5. **Tools worth developing.** FFmpeg (single-pass analysis + render),
   faster-whisper for ASR checks, PySceneDetect/OpenCV for scene/motion
   evidence, ImageHash for near-duplicate detection, librosa for audio
   features. All tested here; see TOOLS_REGISTRY.json.
6. **Good in theory, failed in practice.** Department org charts; score
   averages hiding a failing section; "AI reviewed it" as a quality gate;
   zoom/pan as motion; diacritics in captions (owner wants voice script
   fully diacritized, captions clean).
7. **Why videos feel boring.** Nothing changes inside the scene; the image
   illustrates the topic instead of enacting the event; no escalation every
   2-4s; hook promises a question the visuals do not sharpen.
8. **Why hooks failed.** Generic topic announcement instead of a curiosity
   gap; first frame not readable muted; answer given too early or never;
   hook text and spoken line saying different things.
9. **Improve first second.** One readable object/event mid-action, big
   question text (<=6 words), voice starts immediately (leading silence
   >0.5s is a measured red flag in our analyzer), no logo/intro.
10. **Improve first 3 seconds.** State the puzzle, show the surprising
    evidence, withhold the mechanism. Cut or transform something by 3s.
11. **Prevent static scenes.** Hard gate in code: frozen run >0.5s or
    still_ratio high = reject (our analyzer measures both at 2fps).
    Require internal action: elements move relative to each other, not
    only camera zoom/pan.
12. **Natural motion.** Physics-consistent easing, cause->effect chains,
    parallax layers, particles/fluids where the topic is physical; verify
    with frame-diff motion series, not by eye alone.
13. **Transitions.** Motivated by the event (object exits frame, match cut
    on shape), never dry cuts between unrelated stills; measure cut times
    and scene lengths; a cut must add information.
14. **Pronunciation.** Fully diacritized simplified Fusha script; male
    voice only; word-by-word independent review before approval; ASR
    transcript match is necessary, never sufficient (homophones/diacritics
    pass ASR while sounding wrong).
15. **Prevent diacritic errors.** One diacritization source of truth,
    lexicon of approved words, diff script vs ASR, human/owner listening
    sample per new voice or style. UNKNOWN rights voice = banned.
16. **Rhythm.** Build duration on the voice, never stretch voice to fit
    video; one idea per breath; escalation or visual change every 2-4s;
    cultural 30-40s, language >=10s with clear pace.
17. **Sync.** Word timestamps from forced alignment/ASR; captions appear
    with the word, not the sentence; check |video-audio| duration delta;
    no -shortest truncation.
18. **Memory.** Stream frames (never load full video), sample 2fps at
    72x128 for motion, int8 ASR, one heavy model at a time; this VM has
    ~0.75GB free RAM — design for it.
19. **Render time.** Cache assets by content hash, render at final spec
    once, preview at low res, parallelize across reels not within one
    ffmpeg on a 1.5-CPU box. Measured deep analysis: ~15s CPU per reel.
20. **Tokens.** Stage 1 code measures everything; stage 2 compressed
    summaries/contact sheets; stage 3 AI reviews only smart samples
    (best/worst/median/per-style/per-error/random). Never send 1,823
    videos to a model. Checkpoint files, not giant logs.
21. **Automate as tools.** Inventory/dedupe, probe, motion/freeze/scene
    metrics, silence/loudness, red-flag gates, contact sheets, scheduling
    registries, duplicate-post checks, error database updates.
22. **Needs AI.** Idea/hook generation, script writing, visual concept,
    judging comprehension and novelty — with evidence attached.
23. **Needs humans.** Final pronunciation judgment, style approval (one
    sample before stacking a template), rights acceptance, publishing to
    personal accounts, spending money.
24. **Detect inflated self-scores.** Separate section scores, no averaging
    over a failing section, defects listed before merits, UNKNOWN != pass,
    independent reviewer, owner verdicts recorded against scores (our
    82/85 vs owner rejection is the calibration lesson).
25. **Prevent repeats.** Every error becomes: automated gate + negative
    test + registry entry with example video IDs. ERROR_DATABASE.json is
    the seed; a fix without a test is not a fix.
26. **Visual design.** Soft, pleasant shapes; one hero element; text large
    and inside safe zones; scene explains meaning even muted/for a viewer
    who does not know the language; no people/faces/animals/women/sharp
    tools (owner red lines), avoid plus-sign-like symbols except clear math.
27. **Scenario.** Curiosity question -> surprising evidence -> mechanism ->
    payoff -> comment/share prompt. Simplified Fusha understood on first
    hearing; safe topics only (no fire/gas/dangerous chemistry/electricity/
    raw food health risks for the cultural brand).
28. **Choose strong ideas.** Rank by curiosity gap, visual enactability,
    personal relevance, share/save motive; kill ideas that can only be
    illustrated, not enacted.
29. **Test spread potential.** Real platform metrics at 24/72h
    (follows/1000 viewers, skip rate, average watch, shares, saves).
    Our clicks/downloads were UNKNOWN — never claim success without them.
    One variable per A/B test.
30. **Avoid completely.** Paid tools (owner: zero paid), music, female
    voice/image, unknown-rights voices/assets, slideshow, dry cuts,
    stacking an unapproved style, publishing on the owner's personal
    account/name, repeating a completed post, claiming unmeasured success.
31. **First five experiments.** (1) Internal-action motion template vs
    zoom/pan on same script, measure still_ratio + owner verdict.
    (2) Voice bake-off on one diacritized script, blind owner listening.
    (3) Hook variants A/B on one idea, 24/72h metrics. (4) Caption timing
    word-level vs sentence-level comprehension test. (5) Analyzer gate
    calibration: does still_ratio predict owner boredom verdicts?
32. **Start over.** One qualified sample reel approved by the owner, then
    automate around that template; analyzer + error gates from day one;
    small checkpoint files; measure before scaling.
33. **Permanent solutions not achieved.** A rights-clean natural Arabic
    male voice proven by owner listening; continuous internal-action
    animation at scale on CPU; verified platform analytics loop.
34. **Integrate libraries.** Pin versions (faster-whisper broke with
    huggingface_hub 2.8 and av 19 — fixed by pinning av==18.0.0,
    huggingface_hub==0.36.0); one tool per job; test on synthetic +
    real sample before adoption; score >80 and clean license to adopt.
35. **Run without us.** One-command pipeline, resumable checkpoints,
    deterministic gates, registries (tools/errors/schedules), tests with
    synthetic media, docs that state UNKNOWNs honestly.
36. **Errors owner caught that we missed.** Bad pronunciation under high
    scores; reels not playing on his phone (pixel format); a video he
    watched and understood nothing from; accounts not actually scheduled
    despite reports; name/identity leaking into brand accounts.
37. **Wasted resources.** Rendering hundreds of reels on unproven styles;
    re-reading huge logs; login-card churn; evaluating tools on paper.
38. **Learn from rejected videos.** They are the calibration set: keep
    them, label the exact defect + second, use as negative tests for gates.
39. **Vary without repeating template.** Vary topic, visual mechanism,
    hook formula, and scene physics; keep only the proven quality gates
    constant. Same template with new nouns is repetition.
40. **Improve each version.** Changelog per template version, regression
    run of analyzer + gates on the calibration set, owner verdict recorded,
    error database updated, one technical change at a time.

## Key recommendations (problem / evidence / root cause / fix / verify)

### R1. Code gate before any approval
- Problem: static/slideshow reels reached approval. Evidence: measured
  still_ratio/frozen segments in QUALITY_SCORES.csv sample.
- Root cause: motion judged by intention, not measurement.
- Fix: reels_analyzer red flags block approval; frozen >0.5s rejects.
- Verify: synthetic frozen video test (tests/) + calibration set.
- Success: zero approved reels with frozen>0.5s. Failure: gate bypassed.
- Confidence: high for detection, medium for boredom prediction.

### R2. Pronunciation is a human gate, ASR is a filter
- Problem: 82/85 model scores, owner: bad pronunciation.
- Root cause: score substituted for listening.
- Fix: diacritized script + ASR diff + independent word-by-word review +
  owner sample per voice/style.
- Verify: recorded owner verdict per voice. Confidence: high.

### R3. One sample, then scale
- Problem: hundreds stacked on unproven styles.
- Fix: single style sample -> owner verdict -> template version -> batch.
- Verify: no batch without sample verdict in registry. Confidence: high.

### R4. Export contract test
- Problem: files unplayable on owner's phone (4:4:4).
- Fix: ffprobe assert 1080x1920/30fps/H.264 yuv420p/AAC/faststart.
- Verify: analyzer flags NON_1080x1920 / PIX_FMT_444. Confidence: high.

### R5. Analytics or silence
- Problem: success claimed with UNKNOWN clicks/downloads.
- Fix: 24/72h metrics registry; UNKNOWN stays UNKNOWN.
- Verify: every published reel has metrics row or explicit UNKNOWN.
- Confidence: high.
