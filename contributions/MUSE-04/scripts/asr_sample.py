#!/usr/bin/env python3
"""ASR check on sampled reels that have sibling script.txt + voice file.
Uses existing templates/layered/timing.py with local sherpa whisper-base.
Computes word error proxy vs script (normalized Arabic). ASR weakness is
confounded with pronunciation; results are intelligibility evidence only."""
import json, re, subprocess, sys, unicodedata
from pathlib import Path

B = Path(__file__).resolve().parent.parent
ROOT = Path.home() / "workspace"
FACTORY = ROOT / "ops/reels-factory"
PY = FACTORY / "root-fix-2026-12-21/venv-timing/bin/python"
MODEL = FACTORY / "root-fix-2026-12-21/sherpa-onnx-whisper-base"

def norm_words(t):
    t = "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))
    t = re.sub(r"[^\w\s]", " ", t, flags=re.UNICODE)
    for a, b in [("أ","ا"),("إ","ا"),("آ","ا"),("ى","ي"),("ة","ه"),("ؤ","و"),("ئ","ي"),("ـ","")]:
        t = t.replace(a, b)
    return t.lower().split()

def wer(ref, hyp):
    # Levenshtein on words
    d = list(range(len(hyp)+1))
    for i, rw in enumerate(ref, 1):
        prev, d[0] = d[0], i
        for j, hw in enumerate(hyp, 1):
            cur = d[j]
            d[j] = min(d[j]+1, d[j-1]+1, prev + (rw != hw))
            prev = cur
    return round(d[-1]/max(1, len(ref)), 3)

sample = json.loads((B / "analysis/SAMPLE.json").read_text(encoding="utf-8"))
results = []
for r in sample:
    folder = (ROOT / r["relative_path"]).parent
    script = folder / "script.txt"
    voices = sorted(folder.glob("voice*.mp3")) + sorted(folder.glob("voice*.wav"))
    if not script.exists() or not voices:
        continue
    out = B / f"audio_reports/asr_{r['video_id']}.json"
    p = subprocess.run([str(PY), str(FACTORY / "templates/layered/timing.py"),
                        str(voices[0]), str(script), str(out),
                        "--sherpa", str(MODEL)], capture_output=True, text=True, timeout=300)
    entry = {"video_id": r["video_id"], "voice_file": voices[0].name,
             "exit": p.returncode, "stdout_tail": p.stdout[-600:]}
    if out.exists():
        doc = json.loads(out.read_text(encoding="utf-8"))
        ref = norm_words(script.read_text(encoding="utf-8", errors="ignore"))
        hyp = norm_words(doc.get("heard_full", ""))
        entry.update({"ref_words": len(ref), "heard_words": len(hyp),
                      "wer_proxy_normalized": wer(ref, hyp),
                      "sentence_similarities": [s.get("similarity") for s in doc.get("sentences", [])],
                      "heard_full": doc.get("heard_full", "")[:500]})
    results.append(entry)
    print(entry["video_id"], entry["exit"], entry.get("wer_proxy_normalized"), flush=True)
    if len(results) >= 6:
        break
(B / "audio_reports/ASR_SAMPLE_SUMMARY.json").write_text(
    json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"asr_checked={len(results)}")
