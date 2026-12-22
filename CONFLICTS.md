# CONFLICTS — cross-account register (MUSE-01 aggregation)

| # | Conflict | Evidence | Resolution |
|---|---|---|---|
| C1 | Inventory size: MUSE-01 1,908 files / 1,823 unique vs MUSE-03 6,594 / 5,963 | Both SUMMARY.md | Different workspace scopes; MUSE-03 counts 5,812 Manim partials (88%). Not comparable until MUSE-03 index+hashes arrive; dedupe UNKNOWN. |
| C2 | Voice: MUSE-03 "only proven recipe Hamed + simplified Fusha + full diacritics, commercial rights unproven" vs MUSE-01 "no approved rights-clean voice" | MUSE-03 SUMMARY, MUSE-01 OWNER_FEEDBACK | Agree on substance: no publishable approved voice today. Hamed = candidate blocked on rights. |
| C3 | ASR gate: MUSE-03 Whisper base WER 0.37-0.58 on correct texts, medium 0.025-0.085 | MUSE-03 SUMMARY | Adopt: base is NOT a pronunciation gate; medium+reference+human listening required. |
| C4 | Scores vs audience: MUSE-03 gate scores 90-95, views ~0, engagement 0; MUSE-01 external 82/85, owner rejected pronunciation | Both summaries | Agree: scores do not predict audience or pronunciation. Separate verdicts, 24/72h metrics. |
| C5 | Speech rate: MUSE-03 median ~122 wpm vs target 140-165; MUSE-01 ASR sample 42-127 wpm | Both | Agree: generally slow/variable; build duration on voice, measure per reel. |
| C6 | File management: MUSE-03 88% partial renders; MUSE-01 310/1823 no-audio, tests mixed with finals | Both | Agree: status labels + final/draft/intermediate separation mandatory. |
| C7 | MUSE-02 (motion) and MUSE-04 (hooks) contributions absent from repo | Repo listing 2026-12-22 | NOT_RECEIVED. Aggregation incomplete; do not declare final handover complete. |
| C8 | Scheduling priority | Owner 2026-12-22 | Best-first, never oldest-first; verified natural pronunciation + correct transitions; cultural >25s, preferably 30-40s. Overrides any oldest-first queue. |
