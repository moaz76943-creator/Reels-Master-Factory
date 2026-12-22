# ENVIRONMENT — MUSE-02 (measured 2026-12-22)

- OS: Linux VM, 4 vCPU visible, ~1.5 CPU shared quota, 8 GB RAM (~1.5 GB available at start)
- Disk: 150 GB total, ~101 GB free at start
- Python 3.12.3; isolated venv `~/workspace/tools/reels-analyzer-venv`
- FFmpeg/ffprobe 9.1 (system build, `--enable-gpl` present — check buildconf before redistributing binaries; produced videos are fine)
- Installed+tested in analyzer venv: opencv-python-headless 5.1.0.95, scenedetect 0.7.4,
  ImageHash 5.0.3, librosa 1.0.1, faster-whisper 1.2.1 (ctranslate2 4.9.4), numpy 2.5.5, pillow 13.0.0
- Pre-existing: ManimCE 0.22.1 (tools-venv), PySceneDetect venv, faster-whisper (voice-lab venv),
  Blender bpy venvs (not production-tested here)
- MediaInfo: UNAVAILABLE (not installed; ffprobe covers the same fields — do not block on it)
- Original OpenAI Whisper: not installed (torch-heavy for 8 GB RAM); faster-whisper used instead — see TOOLS_REGISTRY
- Constraint that shaped everything: CPU quota makes full-frame analysis of thousands of
  videos infeasible; sampled analysis (2 fps, 144x256) is the only sustainable default.
