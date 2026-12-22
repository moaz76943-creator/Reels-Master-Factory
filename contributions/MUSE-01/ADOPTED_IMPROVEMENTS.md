# ADOPTED_IMPROVEMENTS — MUSE-01 learning from other accounts (2026-12-22)

| Source | Improvement | Class | Evidence |
|---|---|---|---|
| MUSE-02 | Masked static ratio flag >0.10; zoom/pan-only fake detection; >=6 unique assets, no image >5s; PySceneDetect longest shot <=4.5s (hist method banned) | اختبرت + اعتمدت | proof reel below |
| MUSE-02 | First-seconds motion report without blind hard gate | اعتمدت | magnet 93 low early motion lesson |
| MUSE-03 | Three-text separation (TTS vocalized / subtitle / display 1:1); first word <=0.30s; word drift <=120ms; Pillow+libraqm, libass banned | اعتمدت (gate list) | sync tests doc |
| MUSE-03 | Whisper base invalid as pronunciation gate; medium+reference+human | اعتمدت | WER 0.37-0.58 vs 0.025-0.085 |
| MUSE-04 | Event in frame zero; benefit/command in first sentence; question gap answered inside reel; loop ending | اختبرت + اعتمدت كفرضيات | retention hypotheses, not facts |
| MUSE-04 | 100-hook bank + dead first-3s window flag | قرأت + اعتمدت الفحص | 147 dead-hook in their inventory |
| MUSE-01 own | Analyzer, dedupe, resume, best-first scheduling | احتفظت | unchanged |

Rejected: radial-flow zoom score (failed synthetic, MUSE-02 itself removed);
histogram longest-shot gate (artifact); retention percentages as facts
(no audience data); any voice without rights+human approval.

Proof test (local, reproducible without other accounts/Antigravity):
before_static.mp4 vs after_motion_hook.mp4 measured by reels_analyzer;
see proof/measure.json in local workspace. After version: event+hook in
first 3s, continuous real motion, no freeze/slideshow flags.
