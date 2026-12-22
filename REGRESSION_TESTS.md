# REGRESSION_TESTS — every past error becomes a test

Runnable today:
- contributions/MUSE-01/tests/test_reels_analyzer.py — group/version IDs,
  red flags (short cultural, 4:4:4, clipping, frozen, slideshow),
  score penalizes still, synthetic moving vs frozen end-to-end, resume cache.
- contributions/MUSE-01/benchmarks/tool_tests.py — ffprobe/OpenCV/
  PySceneDetect/ImageHash/librosa/faster-whisper functional smoke tests.

Required before approval (factory gates):
1. Frozen run >0.5s or still_ratio >0.5 -> reject.
2. Cultural <25s (prefer 30-40) / language <10s -> reject.
3. Export != 1080x1920/30fps/H.264 yuv420p/AAC -> reject.
4. No audio, leading silence >0.5s, clipping suspected -> reject/review.
5. Pronunciation: ASR diff + independent word-by-word review + human
   listening sample; known-bad sample must fail. Score never approves.
6. Transitions: cut/freeze report; dry cut between unrelated stills -> reject.
7. Rights manifest complete (voice/assets) or fail-closed.
8. Duplicate check by SHA-256 + ImageHash near-duplicate before scheduling.
9. Schedule rank audit: best-first by pronunciation+transitions+rating.
10. Metrics row at 24/72h or explicit UNKNOWN; no success claim without it.
11. Clean-environment reproduction: pinned requirements + synthetic tests.
