#!/usr/bin/env python3
"""Real run test for each analysis tool on one sample reel. JSON out."""
import json, subprocess, sys, time, traceback
from pathlib import Path

SAMPLE = Path.home() / "workspace/ops/reels-factory/rice-01/rice-01.mp4"
results = {}

def run(name, fn):
    t0 = time.time()
    try:
        out = fn()
        results[name] = {"status": "INSTALLED_AND_TESTED", "seconds": round(time.time()-t0, 2), "output": out}
    except Exception as e:
        results[name] = {"status": "FAILED", "seconds": round(time.time()-t0, 2),
                         "error": f"{type(e).__name__}: {e}"[:300],
                         "trace_tail": traceback.format_exc()[-400:]}

def t_ffmpeg():
    r = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True)
    r2 = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                         "-of", "csv=p=0", str(SAMPLE)], capture_output=True, text=True)
    return {"ffmpeg": r.stdout.splitlines()[0], "probe_duration": r2.stdout.strip()}

def t_opencv_flow():
    import cv2, numpy as np
    cap = cv2.VideoCapture(str(SAMPLE)); mags = []; prev = None; n = 0
    while n < 90:
        ok, fr = cap.read()
        if not ok: break
        g = cv2.cvtColor(cv2.resize(fr, (180, 320)), cv2.COLOR_BGR2GRAY)
        if prev is not None and n % 6 == 0:
            flow = cv2.calcOpticalFlowFarneback(prev, g, None, .5, 3, 15, 3, 5, 1.2, 0)
            mags.append(round(float(np.sqrt((flow**2).sum(axis=2)).mean()), 3))
        prev = g; n += 1
    cap.release()
    return {"opencv": cv2.__version__, "frames_read": n, "flow_mag_mean_per_0p2s": mags}

def t_scenedetect():
    from scenedetect import detect, ContentDetector
    scenes = detect(str(SAMPLE), ContentDetector(threshold=27.0))
    return {"scenes": [[round(s.seconds, 2), round(e.seconds, 2)] for s, e in scenes]}

def t_imagehash():
    import imagehash
    from PIL import Image
    hashes = []
    for t in (0.5, 3, 8, 15, 22):
        out = f"/tmp/muse04_frame_{t}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(SAMPLE),
                        "-frames:v", "1", "-y", out], check=True)
        hashes.append(str(imagehash.phash(Image.open(out))))
    import imagehash as ih
    dists = [int(ih.hex_to_hash(hashes[i]) - ih.hex_to_hash(hashes[i+1]))
             for i in range(len(hashes)-1)]
    return {"phashes": hashes, "adjacent_hamming": dists}

def t_mediainfo():
    from pymediainfo import MediaInfo
    mi = MediaInfo.parse(str(SAMPLE))
    return {"tracks": [{"type": t.track_type, "format": t.format,
                        "duration_ms": t.duration} for t in mi.tracks]}

def t_librosa():
    import librosa
    wav = "/tmp/muse04_rice01.wav"  # librosa/soundfile cannot open mp4 directly (verified)
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(SAMPLE),"-vn","-ac","1","-ar","16000",wav],check=True)
    y, sr = librosa.load(wav, sr=16000, mono=True)
    rms = librosa.feature.rms(y=y)[0]
    return {"librosa": librosa.__version__, "samples": len(y), "sr": sr,
            "rms_mean": round(float(rms.mean()), 5),
            "duration_s": round(float(librosa.get_duration(y=y, sr=sr)), 2)}

for name, fn in [("ffmpeg_ffprobe", t_ffmpeg), ("opencv_optical_flow", t_opencv_flow),
                 ("pyscenedetect", t_scenedetect), ("imagehash", t_imagehash),
                 ("mediainfo_pymediainfo", t_mediainfo), ("librosa", t_librosa)]:
    run(name, fn); print(name, results[name]["status"], results[name]["seconds"], flush=True)

Path(sys.argv[1]).write_text(json.dumps(results, ensure_ascii=False, indent=1))
print(json.dumps(results, ensure_ascii=False)[:2000])
