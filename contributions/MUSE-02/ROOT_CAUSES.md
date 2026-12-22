# ROOT_CAUSES — MUSE-02

Distinguish always: tool weakness / misuse / bad settings / bad inputs / bad template /
bad environment / bad scenario / bad model decision. Evidence: ERROR_DATABASE.json.

1. **Slideshow (template + decision, not tool)** — 4 unique images, zoom-only motion.
   FFmpeg/Manim can move; the template didn't ask them to. Fix: asset count + static gate.
2. **Manim-caption collision (misuse/settings)** — group scale not multiplied into
   stretch/offset; no lower bound; peak frame checked after merge. Manim itself is fine.
3. **Emphatic pronunciation (tool/voice + inputs)** — voice weak on ح/ص/ق; scripts kept
   hero words that trigger it. Fix inputs (substitution) until voice is approved/replaced.
4. **Caption defects (template)** — word-count segmentation, LTR word-by-word drawing,
   proportional timing. Fix: meaning capsules, single RTL draw, forced alignment.
5. **Long shots (scenario)** — 8–10-word segments written before duration math.
   Fix: ≤4.35s segment rule at writing time.
6. **Word truncation (inputs)** — heavy-final-word at segment end swallowed.
   Fix: light final word + truncation gate (tail/peak threshold 0.05).
7. **Hook failure (scenario)** — answer burned, 2 options, two correct options.
   Fix: shot map + option audit before render.
8. **Badge staleness (process)** — narration word substituted, badge not updated.
   Fix: badge-narration literal match lint on every substitution.
9. **Duration/tail (settings mismatch)** — code gate (≤28.5s) contradicted owner gate (30–40s);
   silent tail 0.7s killed loop. Fix: one source of truth for gates.
10. **Inflated self-evaluation (model decision)** — claims without asserts; mid-scene-only checks.
    Fix: assert-per-claim + external critic + score-delta alarm.
11. **Inventory without measurement (process/environment)** — reviewer access blocked,
    production continued, QUEUE→142, no audience data. Fix: inventory cap + publish/measure.
12. **Generated-image violations (inputs)** — prompt not constrained, thumbnail-only check,
    mtime ordering mixed files. Fix: objects-only prompt + enlarged contact-sheet check.
13. **Loudness miss (misuse)** — single-pass loudnorm -17.4 vs -14 LUFS. Fix: two-pass measured.
14. **Tool-absence false alarms (environment)** — PySceneDetect «missing» was wrong-python
    invocation; shebang venv fixes it. Never report a tool absent without running its own entry point.
