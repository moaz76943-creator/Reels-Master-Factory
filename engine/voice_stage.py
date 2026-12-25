#!/usr/bin/env python3
"""Voice stage: candidates am_fenrir@0.75 / am_michael@1.05, clearest after ASR wins.
Duration/WPM measured AFTER silence trim. Audio always converted 16kHz mono before faster-whisper."""
import difflib, json, os, re, sys
os.environ.setdefault("TMPDIR",os.path.expanduser("~/workspace/tmp"))
from pathlib import Path
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
from faster_whisper import WhisperModel

job=json.load(open(sys.argv[1])); outdir=Path(sys.argv[2]); outdir.mkdir(parents=True,exist_ok=True)
SENTS=job["sentences"]; CANDS=[tuple(c) for c in job["voice"]["candidates"]]
assert set(CANDS)<={("am_fenrir",0.75),("am_michael",1.05)}, CANDS
V=Path.home()/"workspace/ops/reels-factory/muse02-line/voice"
G=Path.home()/"workspace/ops/reels-factory/golden"
k=Kokoro(str(V/"kokoro_model/kokoro-v1.0.onnx"),str(V/"kokoro_model/voices-v1.0.bin"))
whisper=WhisperModel(str(G/"models/faster-whisper-base.en"),device="cpu",compute_type="int8")
def trim(x,sr,thr=0.012):
    idx=np.where(np.abs(x)>thr)[0]
    a=max(0,idx[0]-int(.02*sr)); b=min(len(x),idx[-1]+int(.05*sr)); return x[a:b]
def norm(s): return re.sub(r"[^a-z0-9 ]"," ",s.lower()).split()
words_n=sum(len(s.replace('-',' ').split()) for s in SENTS)
results=[]
for voice,speed in CANDS:
    parts=[];sr=None
    for s in SENTS:
        x,sr=k.create(s,voice=voice,speed=speed,lang="en-us"); parts.append(trim(x,sr))
    gap=0.11; tail=job.get("tail_silence",0.25)
    out=[];bounds=[];t=0.0
    for i,p in enumerate(parts):
        bounds.append([round(t,3),round(t+len(p)/sr,3)]); out.append(p); t+=len(p)/sr
        if i<len(parts)-1: out.append(np.zeros(int(gap*sr),dtype=np.float32)); t+=gap
    out.append(np.zeros(int(tail*sr),dtype=np.float32)); total=t+tail
    y=np.concatenate(out)
    # ALWAYS convert to 16kHz mono before faster-whisper (24kHz raw gives wrong timings)
    n=int(len(y)*16000/sr)
    y16=np.interp(np.linspace(0,len(y)-1,n),np.arange(len(y)),y).astype(np.float32)
    sf.write(outdir/f"voice16k_{voice}.wav",y16,16000)
    y16r,sr16=sf.read(outdir/f"voice16k_{voice}.wav"); assert sr16==16000
    segs,_=whisper.transcribe(y16r.astype(np.float32),language="en",word_timestamps=True)
    ws=[];txt=""
    for s in segs:
        txt+=s.text
        for w in (s.words or []): ws.append({"w":w.word.strip(),"start":round(w.start,3),"end":round(w.end,3),"p":round(w.probability,3)})
    ref=norm(" ".join(SENTS)); hyp=norm(txt)
    err=sum(max(i2-i1,j2-j1) for tg,i1,i2,j1,j2 in difflib.SequenceMatcher(a=ref,b=hyp).get_opcodes() if tg!="equal")
    wer=err/len(ref); missing=[p for p in job["pivot_words"] if p not in " ".join(hyp)]
    wpm=words_n/total*60
    fit=(27.0<=total<=29.5 and 150<=wpm<=165)
    print(voice,speed,"total_after_trim",round(total,2),"WPM",round(wpm,1),"WER",round(wer,4),"missing",missing,"fit",fit,flush=True)
    results.append(dict(voice=voice,speed=speed,y=y,sr=sr,bounds=bounds,total=total,wpm=wpm,
                        wer=wer,missing=missing,ws=ws,txt=txt.strip(),fit=fit,gap=gap,tail=tail))
# clearest after ASR among fitting candidates; else clearest overall (gate will stop)
pool=[r for r in results if r["fit"]] or results
best=min(pool,key=lambda r:(r["wer"],len(r["missing"]),abs(r["total"]-28.25)))
print("CHOSEN",best["voice"],best["speed"])
sf.write(outdir/"voice.wav",best["y"],best["sr"])
meta={"sentences":SENTS,"voice":best["voice"],"speed":best["speed"],"bounds":best["bounds"],
 "gap":best["gap"],"tail":best["tail"],"total":round(best["total"],3),"words_count":words_n,
 "wpm_gross":round(best["wpm"],1),"words":best["ws"],"asr":best["txt"],"wer":round(best["wer"],4),
 "pivot_missing":best["missing"],
 "candidates":[{"voice":r["voice"],"speed":r["speed"],"total":round(r["total"],2),"wpm":round(r["wpm"],1),"wer":round(r["wer"],4)} for r in results]}
json.dump(meta,open(outdir/"voice.json","w"),indent=1)
print(json.dumps({k:meta[k] for k in ("voice","speed","total","words_count","wpm_gross","wer","pivot_missing","candidates")},indent=1))
if best["wer"]>0.02 or best["missing"] or not best["fit"]:
    print("VOICE GATE FAIL: stop and rephrase"); sys.exit(3)
print("VOICE GATE PASS")
