# RECOMMENDATIONS — MUSE-02 (prioritized, each with verification)

Format: problem / evidence / root cause / fix / tool / verify / success / failure / confidence.

## R1. Anti-static hard gate before queue
- Problem: slideshow, frozen option segments. Evidence: 4-unique-image batch failed 8/8; 5.2s frozen segment in a 91.5 reel.
- Root cause: template + no gate. Fix: ≥6 unique assets, no image >5s, change every ~2.5s, sequential badges, freeze+scene gate.
- Tool: PySceneDetect + OpenCV (this analyzer). Verify: longest shot ≤4.5s, static_sample_ratio below threshold set from rejected/approved split.
- Success: zero queued reels with shot >4.5s. Failure: gate passes a visibly frozen reel → lower threshold, add optical flow. Confidence: high.

## R2. Layout constants with peak-frame assert
- Problem: Manim touches caption 8/8 in one batch. Root cause: scale not propagated, check after merge.
- Fix: Manim zone y 18–60%, caption 68–78%, scale 0.72/0.64 + lift, peak-frame render+assert before merge.
- Verify: automated overlap check on peak frame. Success: 0 collisions in 20 consecutive reels. Confidence: high.

## R3. Voice decision before scale
- Problem: no owner-approved voice; emphatics cap scores. Fix: shortlist by ear, substitution list meanwhile.
- Verify: owner listens and approves; ASR confusion rate on emphatic hero words.
- Success: approved voice + confusion <5% of hero words. Failure: keep substitution, do not mass-publish. Confidence: high that this blocks.

## R4. Publish-measure loop, inventory cap 10
- Problem: 142 QUEUE, no audience data. Fix: publish approved few, measure 48–72h, cap inventory.
- Verify: retention/skip/share recorded per reel. Success: decisions cite audience numbers, not only critic scores. Confidence: high.

## R5. One-variable tool experiments
- Problem: qualification lines burned time below 80. Fix: Astra rule — consult, one test reel, numbers, owner approval.
- Order: Revideo/Motion Canvas Arabic RTL test → Three.js camera → pymunk physics → gl-transitions set.
- Success: tool beats current axis score on same script. Failure: drop tool, record why. Confidence: medium-high.

## R6. Assert-per-claim production files
- Problem: claimed loop/caption/checks that never happened. Fix: every claim has automated assert; self-vs-critic delta alarm >10.
- Success: zero false claims in audit sample. Confidence: high.

## R7. Segment-duration writing rule
- Problem: shots >4.5s, truncation, silent tail. Fix: ≤4.35s/≤8 words, light final word, tail ≤0.38s, duration by meaning words.
- Tool: batch_gate concepts + analyzer audio metrics. Success: 0 truncation/long-shot rejects. Confidence: high.

## R8. Hook audit before render
- Problem: burned answer, 2 options, two correct. Fix: shot map, 3 options by 3s, one correct, badge=literal excerpt, new tail question.
- Success: critic hook axis ≥90 sustained. Confidence: medium (audience unproven).

## R9. Two-pass loudnorm + final-file measurement
- Problem: -17.4 instead of -14 LUFS. Fix: measured_* second pass, measure exported file, -14 LUFS target.
- Success: exported file within ±0.5 LUFS. Confidence: high.

## R10. Generated-image intake check
- Problem: people/animals/symbols/text slip in. Fix: objects-only prompt, enlarged contact sheet, corner check, replace don't patch.
- Success: zero violations reaching build. Confidence: high.
