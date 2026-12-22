# REPRODUCE — MUSE-03
```bash
python3 -m venv .venv-analyzer
.venv-analyzer/bin/pip install opencv-python-headless==5.1.0.95 scenedetect==0.7.4 \
  librosa==1.0.1 ImageHash==5.0.3 pymediainfo==8.0.0 faster-whisper==1.2.1 jiwer==4.0.0
# FFmpeg/FFprobe نظاميان (9.1 عندي). لا GPU. لا إنفاق.
python3 scripts/reels_analyzer.py inventory --root ~/workspace --out REELS_INDEX.json
python3 scripts/reels_analyzer.py analyze --root ~/workspace --index REELS_INDEX.json \
  --cache analysis --depth technical --workers 8
python3 scripts/reels_analyzer.py analyze --root ~/workspace --index REELS_INDEX.json \
  --cache analysis --depth audio --workers 4 \
  --categories candidate_final_or_version,experiment,generated_media_experiment,muxed_intermediate,manim_build_render,build_intermediate
python3 scripts/reels_analyzer.py one VIDEO.mp4
python3 -m unittest discover -s tests -v
.venv-analyzer/bin/python scripts/test_tools.py
python3 scripts/build_package.py
```
ملاحظات: التحليل قابل للاستئناف (كاش بالهاش+إصدار المحلّل)؛ LUFS الكامل اختياري
بـ`REELS_ANALYZER_LOUDNORM=1` لأنه مكلف CPU؛ faster-whisper يُمرَّر له مصفوفة صوتية
مباشرة تجاوزاً لعيب توافق PyAV الموثق في ENVIRONMENT.md.
