# BENCHMARKS — قياسات أداء

## قياسات حقيقية موثقة

| القياس | القيمة | السياق |
|---|---|---|
| PySceneDetect AdaptiveDetector | ~20.1s ±1.7s لكل فيديو | balloon ‏44.5s، CPU، قياس hyperfine، 2026-12-21 |
| بيئة القياس (المهمة السابقة) | 4 أنوية، 7.8GiB RAM، CPU-only | انظر `docs/environment/ENVIRONMENT.md` |
| رندر Canvas2D raw RGBA POST | `0.8 fps` (~8.1MB/إطار) | 5 إطارات benchmark، Chrome headless، 4 vCPU، 15GiB RAM، 2026-12-22 |
| رندر Canvas2D JPEG q=0.96 pipe | `11.9 fps` benchmark / `9.17 fps` كامل مع `libx264 medium crf=18` (~234KB/إطار) | `R0001_v3`: `1058` إطاراً (`35.267s`) في `115.33s` wall، 2026-12-22 |
| pipeline كامل (`R0001_v3` شامل الصوت والرندر والـmux والـQA) | `189.95s` wall (~3.2 دقيقة) | validate + edge-tts + SFX + Chromium/FFmpeg + QA + contact/270px sheets |
| `motion_audit.py` (NumPy + Pillow + FFmpeg) | `~12.4s` لكل ريل | `R0001_v2` ‏38.8s عند 4fps `270×480` مع لوحتَي PNG/JPG |
| اختبارات الوحدة والانحدار (51 اختباراً) | `4.73s` | Python 3.12 stdlib `unittest` + FFmpeg 6.1.1 integration |

## غائب صراحة

لا توجد قياسات موثقة لأزمنة رندر **Manim** لكل قالب، ولا استهلاك ذروة RAM لكل مرحلة بدقة، ولا زمن توليد `SILMA TTS v1` المحلي على CPU/GPU. كلها **UNKNOWN** ولا تُخترع.

## ما يجب قياسه تالياً

تكرار القياس (≥3 مرات) لقوالب حركة إضافية، وقياس ذروة ذاكرة كل مرحلة، وقياس `SILMA TTS v1` عند توفر مرجع رجالي مأذون وبيئة مناسبة.

