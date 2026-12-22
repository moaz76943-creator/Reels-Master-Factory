#!/usr/bin/env python3
"""Functional smoke tests for analysis tools on synthetic media.
Writes benchmarks/tool_tests.json. Run with the factory venv python."""
import json, subprocess, tempfile, time
from pathlib import Path

OUT = Path(__file__).resolve().parent / "tool_tests.json"
results = {}


def record(name, status, detail, t0):
    results[name] = {"status": status, "detail": detail,
                     "runtime_s": round(time.time() - t0, 2)}
    print(name, status, detail, flush=True)


with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    vid = td / "synthetic.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc2=size=360x640:rate=30",
                    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=44100",
                    "-t", "4", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", str(vid)], check=True)
    wav = td / "tone.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid),
                    "-vn", "-ar", "16000", "-ac", "1", str(wav)], check=True)
    frame = td / "frame.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid),
                    "-frames:v", "1", str(frame)], check=True)

    t0 = time.time()
    r = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-of", "json",
                        str(vid)], capture_output=True, text=True)
    record("ffprobe", "INSTALLED_AND_TESTED" if r.returncode == 0 else "FAILED",
           f"duration={json.loads(r.stdout)['format'].get('duration')}", t0)

    t0 = time.time()
    try:
        import cv2
        cap = cv2.VideoCapture(str(vid)); ok, fr = cap.read(); cap.release()
        record("opencv", "INSTALLED_AND_TESTED" if ok else "FAILED",
               f"cv2 {cv2.__version__} frame {fr.shape if ok else None}", t0)
    except Exception as e:
        record("opencv", "FAILED", str(e)[:200], t0)

    t0 = time.time()
    try:
        from scenedetect import detect, ContentDetector
        scenes = detect(str(vid), ContentDetector())
        record("pyscenedetect", "INSTALLED_AND_TESTED",
               f"scenes={len(scenes)} on synthetic continuous video", t0)
    except Exception as e:
        record("pyscenedetect", "FAILED", str(e)[:200], t0)

    t0 = time.time()
    try:
        import imagehash
        from PIL import Image
        h = imagehash.phash(Image.open(frame))
        record("imagehash", "INSTALLED_AND_TESTED", f"phash={h}", t0)
    except Exception as e:
        record("imagehash", "FAILED", str(e)[:200], t0)

    t0 = time.time()
    try:
        import librosa
        y, sr = librosa.load(str(wav), sr=16000)
        rms = float(librosa.feature.rms(y=y).mean())
        record("librosa", "INSTALLED_AND_TESTED",
               f"librosa {librosa.__version__} sr={sr} rms={rms:.4f}", t0)
    except Exception as e:
        record("librosa", "FAILED", str(e)[:200], t0)

    t0 = time.time()
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel("tiny", device="cpu", compute_type="int8")
        segments, info = model.transcribe(str(wav), language="ar")
        text = "".join(s.text for s in segments).strip()
        record("faster_whisper_tiny", "INSTALLED_AND_TESTED",
               f"model tiny int8 CPU loaded; sine-tone transcript={text!r} "
               f"(empty expected); Arabic accuracy NOT proven by this test", t0)
    except Exception as e:
        record("faster_whisper_tiny", "FAILED", str(e)[:300], t0)

    t0 = time.time()
    try:
        r = subprocess.run(["mediainfo", "--version"], capture_output=True, text=True)
        record("mediainfo", "INSTALLED_AND_TESTED" if r.returncode == 0 else "UNAVAILABLE",
               (r.stdout or r.stderr).strip()[:120] or "ffprobe covers need", t0)
    except FileNotFoundError:
        record("mediainfo", "UNAVAILABLE",
               "binary not present, no sudo/apt in scope; ffprobe covers the need", t0)

    t0 = time.time()
    try:
        import whisper  # noqa
        record("openai_whisper", "INSTALLED_NOT_TESTED", "import ok", t0)
    except Exception as e:
        record("openai_whisper", "UNAVAILABLE",
               "not installed: pulls PyTorch (~GBs) unsafe in 8GB RAM VM; "
               "faster-whisper (CTranslate2) is the tested substitute", t0)

OUT.write_text(json.dumps(results, indent=1, ensure_ascii=False))
print("->", OUT)
