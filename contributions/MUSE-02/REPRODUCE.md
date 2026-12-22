# REPRODUCE — MUSE-02

```bash
python3 -m venv ~/workspace/tools/reels-analyzer-venv
~/workspace/tools/reels-analyzer-venv/bin/pip install \
  opencv-python-headless scenedetect imagehash librosa faster-whisper
# system ffmpeg/ffprobe required (9.1 here)

cd ~/workspace
python3 contributions/MUSE-02/scripts/reels_analyzer.py inventory \
  ~/workspace/reels-factory ~/workspace/reels ~/workspace/video-projects ~/workspace/your_files \
  --out contributions/MUSE-02

~/workspace/tools/reels-analyzer-venv/bin/python \
  contributions/MUSE-02/scripts/reels_analyzer.py analyze \
  --index contributions/MUSE-02/REELS_INDEX.json \
  --out contributions/MUSE-02 \
  --tier2-categories simple_final_or_draft,archive,qualification_experiment,voice_test,publish_candidate,other,test

# contact sheet for one video
python3 contributions/MUSE-02/scripts/reels_analyzer.py contact-sheet VIDEO.mp4 out.jpg --frames 12
```

Resume: `analysis/_state.json` caches by SHA-256 + analyzer version; rerunning skips
unchanged files. Bump ANALYZER_VERSION to force re-analysis.
Units: seconds, MB, LUFS. Unknown = null/UNKNOWN, never invented.
