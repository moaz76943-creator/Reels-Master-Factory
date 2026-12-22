# ROOT_CAUSES — MUSE-01

Distinguish tool weakness / misuse / settings / inputs / template /
environment / script / model decision. Evidence: ERROR_DATABASE.json,
OWNER_FEEDBACK.md, analysis/.

1. **Slideshow / frozen scenes** — Template + model decision, not tool
   weakness. FFmpeg can animate; we fed it stills with zoom/pan and called
   it motion. Fix: internal-action templates + frozen/still code gate.
2. **Bad pronunciation under high scores** — Model decision + process:
   external model score substituted for listening; diacritization and
   voice rights not proven per reel. Fix: human gate, ASR as filter only.
3. **Quantity before template proof** — Process: batch production on
   unapproved styles. Fix: one sample -> owner verdict -> version -> batch.
4. **Unplayable exports** — Settings: pixel format not asserted against
   owner's phone. Fix: export contract in analyzer (yuv420p etc.).
5. **No-audio / short files in archive** — Inputs: tests, previews and
   finals mixed without status labels. Fix: status field per video ID,
   never count tests as production.
6. **Token/resource waste** — Environment + process: re-reading huge logs,
   full-res decode for metrics. Fix: checkpoints, sampled gray frames,
   single-pass ffmpeg, stratified samples.
7. **Dependency breakage** — Environment: unpinned av/huggingface_hub
   broke faster-whisper twice during this very task. Fix: pinned freeze
   file + smoke tests (benchmarks/tool_tests.py).
8. **Success claimed without metrics** — Process: clicks/downloads
   UNKNOWN while counts of bots/plans reported. Fix: 24/72h metrics
   registry; UNKNOWN stays UNKNOWN.
