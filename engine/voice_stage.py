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
SENTS=job["sentences"]
if job.get("lang")=="ar":
    # Arabic male TTS via edge-tts (Kokoro has no Arabic; Piper/eSpeak banned).
    # Word timings from edge WordBoundary events; WER vs script from boundary text
    # (no local Arabic ASR model; pronunciation remains UNKNOWN until human/Gemini hearing).
    import asyncio, ssl, subprocess, tempfile
    import edge_tts.network as _net, edge_tts.communicate as _com
    _ctx=ssl.create_default_context(cafile="/run/hatch/egress-tls/ca-bundle.pem")
    _net.SSL_CTX=_ctx
    if hasattr(_com,"SSL_CTX"): _com.SSL_CTX=_ctx
    import edge_tts
    def _norm_ar(t): return re.sub(r"[^\u0621-\u064A\u066E-\u06D3 ]"," ",t).split()
    async def _synth(text,voice,rate):
        c=edge_tts.Communicate(text,voice,rate=rate,proxy=os.environ.get("https_proxy"))
        audio=b""; bounds=[]
        async for ch in c.stream():
            if ch["type"]=="audio": audio+=ch["data"]
            elif ch["type"] in ("WordBoundary","SentenceBoundary"):
                bounds.append({"w":ch["text"],"start":ch["offset"]/1e7,"end":(ch["offset"]+ch["duration"])/1e7,"kind":ch["type"]})
        return audio,bounds
    def _trim(x,sr,thr=0.012):
        idx=np.where(np.abs(x)>thr)[0]
        a=max(0,idx[0]-int(.02*sr)); b=min(len(x),idx[-1]+int(.05*sr)); return x[a:b],a/sr
    words_n=sum(len(x.split()) for x in SENTS); results=[]
    for voice,rate in [tuple(c) for c in job["voice"]["candidates"]]:
        parts=[];allwords=[];bounds=[];t=0.0;sr=24000;gap=0.11;tail=job.get("tail_silence",0.25)
        for _si,sent in enumerate(SENTS):
            mp3,wb=asyncio.run(_synth(job.get("voice_sentences",SENTS)[_si],voice,rate))
            with tempfile.NamedTemporaryFile(suffix=".mp3",delete=False,dir=os.path.expanduser("~/workspace/tmp")) as f:
                f.write(mp3); mp=f.name
            wav=mp+".wav"
            subprocess.run(["ffmpeg","-y","-v","error","-i",mp,"-ar","24000","-ac","1",wav],check=True)
            x,_=sf.read(wav); x=x.astype(np.float32)
            x,off=_trim(x,sr)
            bounds.append([round(t,3),round(t+len(x)/sr,3)])
            dur=len(x)/sr; sent_words=sent.replace("؟","").replace("،","").replace(".","").split()
            if wb and wb[0].get("kind")=="WordBoundary":
                for w in wb:
                    allwords.append({"w":w["w"],"start":round(t+max(0.0,w["start"]-off),3),
                                     "end":round(t+max(0.05,w["end"]-off),3),"p":1.0})
            else:
                # Arabic edge emits SentenceBoundary only: proportional word timing by char length
                weights=[len(w)+1 for w in sent_words]; tot=sum(weights); acc=0.0
                for w,wt in zip(sent_words,weights):
                    ws_=t+dur*acc/tot; acc+=wt; we=t+dur*acc/tot
                    allwords.append({"w":w,"start":round(ws_,3),"end":round(we,3),"p":0.0})
            parts.append(x); t+=len(x)/sr+gap
        total=t-gap+tail
        out=[]
        for i,pt in enumerate(parts):
            out.append(pt)
            if i<len(parts)-1: out.append(np.zeros(int(gap*sr),dtype=np.float32))
        out.append(np.zeros(int(tail*sr),dtype=np.float32)); y=np.concatenate(out)
        ref=_norm_ar(" ".join(SENTS)); hyp=_norm_ar(" ".join(w["w"] for w in allwords))
        err=sum(max(i2-i1,j2-j1) for tg,i1,i2,j1,j2 in difflib.SequenceMatcher(a=ref,b=hyp).get_opcodes() if tg!="equal")
        wer=err/max(1,len(ref)); missing=[p for p in job["pivot_words"] if p not in " ".join(hyp)]
        wpm=words_n/total*60; fit=(27.0<=total<=29.5 and 150<=wpm<=165)
        print(voice,rate,"total_after_trim",round(total,2),"WPM",round(wpm,1),"WER_boundary",round(wer,4),"missing",missing,"fit",fit,flush=True)
        results.append(dict(voice=voice,speed=rate,y=y,sr=sr,bounds=bounds,total=total,wpm=wpm,
                            wer=wer,missing=missing,ws=allwords,fit=fit,gap=gap,tail=tail))
    pool=[r for r in results if r["fit"]] or results
    best=min(pool,key=lambda r:(r["wer"],len(r["missing"]),abs(r["total"]-28.25)))
    print("CHOSEN",best["voice"],best["speed"])
    sf.write(outdir/"voice.wav",best["y"],best["sr"])
    meta={"sentences":SENTS,"voice":best["voice"],"speed":best["speed"],"bounds":best["bounds"],
     "gap":best["gap"],"tail":best["tail"],"total":round(best["total"],3),"words_count":words_n,
     "wpm_gross":round(best["wpm"],1),"words":best["ws"],
     "asr":"edge_sentence_boundary+proportional_word_timing (no local Arabic ASR; WER vs boundary text only; pronunciation UNKNOWN until human hearing)",
     "wer":round(best["wer"],4),"pivot_missing":best["missing"],
     "candidates":[{"voice":r["voice"],"speed":r["speed"],"total":round(r["total"],2),"wpm":round(r["wpm"],1),"wer":round(r["wer"],4)} for r in results]}
    json.dump(meta,open(outdir/"voice.json","w"),indent=1,ensure_ascii=False)
    print(json.dumps({k:meta[k] for k in ("voice","speed","total","words_count","wpm_gross","wer","pivot_missing","candidates")},indent=1,ensure_ascii=False))
    if best["wer"]>0.02 or best["missing"] or not best["fit"]:
        print("VOICE GATE FAIL: stop and rephrase"); sys.exit(3)
    print("VOICE GATE PASS"); sys.exit(0)
CANDS=[tuple(c) for c in job["voice"]["candidates"]]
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
