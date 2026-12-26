#!/usr/bin/env python3
"""reel_engine: job.json -> final_reel.mp4 (deterministic, single render, TMPDIR ~/workspace/tmp).
Usage: reel_engine.py job.json outdir [--hook-only]"""
import json, math, os, subprocess, sys
os.environ.setdefault("TMPDIR",os.path.expanduser("~/workspace/tmp"))
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from hud_renderer import render_hud

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W,H,FPS=1080,1920,30
job_path,outdir=sys.argv[1],sys.argv[2]
hook_only="--hook-only" in sys.argv
job=json.load(open(job_path)); os.makedirs(outdir,exist_ok=True)
TMP=os.path.expanduser(f"~/workspace/tmp/reel_engine_{job['slug']}"); os.makedirs(TMP,exist_ok=True)

# 1) voice + ASR gate BEFORE images
if "--skip-voice" in sys.argv and os.path.exists(os.path.join(outdir,"voice.json")):
    print("voice stage skipped (existing voice.json)",flush=True)
else:
    r=subprocess.run([os.path.expanduser("~/workspace/venvs/kokoro/bin/python"),
        os.path.join(ROOT,"engine/voice_stage.py"),job_path,outdir])
    if r.returncode!=0: print("STOP: ASR gate"); sys.exit(r.returncode)
V=json.load(open(os.path.join(outdir,"voice.json")))
BOUNDS,TOTAL=V["bounds"],V["total"]
SHOTS=job["shots"]  # 13 shots, cuts at word ends nearest ideal spacing
loop_img=job.get("loop_shot",job["shots"][0])
speech_end=BOUNDS[-1][1]; n=len(SHOTS)
word_ends=sorted(w["end"] for w in V["words"])
cuts=[0.0]
for i in range(1,n):
    ideal=cuts[-1]+(speech_end-cuts[-1])/(n-i+1)  # remaining-spacing: anchor cuts stay monotonic
    anchor=SHOTS[i].get("anchor_word")
    if anchor:  # scene sync to faster-whisper word (Gemini honey/fridge): cut just before anchor word
        _aw=[w for w in V["words"] if w["w"].strip(".,?!;,-").lower()==anchor.lower() and cuts[-1]+0.35<w["start"]<speech_end-0.6]
        if _aw:
            _w=min(_aw,key=lambda w:abs(w["start"]-float(SHOTS[i].get("anchor_at",ideal))))
            _prev=[e for e in word_ends if e<=_w["start"]]
            cuts.append(min(_w["start"]-0.02,(_prev[-1]+0.03) if _prev else _w["start"]-0.02))
            print("anchor",i,anchor,"cut",round(cuts[-1],2),"word_start",round(_w["start"],2),flush=True)
            continue
    cuts.append(min(word_ends,key=lambda e:abs(e-ideal)))
cuts+=[speech_end,TOTAL]
INTERVALS=[(cuts[i],cuts[i+1]) for i in range(len(SHOTS))]+[(cuts[-2],cuts[-1])]
SHOT_OF=list(range(len(SHOTS)))+[-1]  # interval -> shot index (-1 = loop return)
print("intervals",[(round(a,2),round(b,2)) for a,b in INTERVALS],"total",TOTAL)

def crop_resize(img,box):
    w,h=img.size; c=img.crop((int(box[0]*w),int(box[1]*h),int(box[2]*w),int(box[3]*h)))
    tw=c.height*9//16
    if c.width>tw:
        x=(c.width-tw)//2; c=c.crop((x,0,x+tw,c.height))
    else:
        th=c.width*16//9; y=(c.height-th)//2; c=c.crop((0,y,c.width,y+th))
    return c.resize((W,H),Image.LANCZOS)

# 2) rembg u2netp layers + soup mask bbox (HUD anchor)
os.environ.setdefault("U2NET_HOME",os.path.expanduser("~/workspace/ops/reels-factory/golden/u2net_home"))
from rembg import new_session, remove
session=new_session("u2netp")
imgdir=os.path.expanduser(job["images_dir"])
layers={}
for sh in SHOTS+[loop_img]:
    key=(sh["image"],tuple(sh["crop"]))
    if key in layers: continue
    base=crop_resize(Image.open(os.path.join(imgdir,sh["image"])).convert("RGB"),sh["crop"])
    if job.get("target_channel") in ("CH3","CH4"):
        _a=np.asarray(base).astype(np.float32); _lum=_a.mean(axis=2,keepdims=True)
        _light=np.zeros_like(_a); _light[...,0]=238; _light[...,1]=242; _light[...,2]=248
        _w=np.clip((70-_lum)/70,0,1)*0.92; base=Image.fromarray(np.clip(_a*(1-_w)+_light*_w,0,255).astype(np.uint8))
    small=base.resize((540,960),Image.LANCZOS)
    mask=remove(small,session=session,only_mask=True).resize((W,H),Image.LANCZOS)
    mask=mask.filter(ImageFilter.GaussianBlur(radius=3))
    m=np.asarray(mask).astype(np.float32)/255.0
    a=np.asarray(base).astype(np.int16)
    red=((a[...,0]>110)&(a[...,0]-a[...,1]>45)&(a[...,0]-a[...,2]>45))
    red_blur=np.asarray(Image.fromarray((red*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7))).astype(np.float32)/255.0
    if (m>0.5).mean()<0.15: m=np.maximum(m,red_blur)
    if (m>0.5).mean()<0.15:  # transparent hero (glass/droplets): rembg fg~0, use luminance saliency vs dark bg
        lum=a.mean(axis=2); sal=np.asarray(Image.fromarray(((lum>55)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7))).astype(np.float32)/255.0
        m=np.maximum(m,sal)
    ys,xs=np.where(red)
    if len(xs)<200:  # no red hero (non-soup job): anchor HUD to rembg mask bbox
        ys,xs=np.where(m>0.5)
    x0,x1=np.percentile(xs,[2,98]); y0,y1=np.percentile(ys,[3,97])
    fy,fx=np.where(m>0.5)
    hero_w=float((fx.max()-fx.min())/W) if len(fx) else 0
    hb=(float(fx.min()/W),float(fy.min()/H),float(fx.max()/W),float(fy.max()/H)) if len(fx) else (0,0,0,0)
    _raw=Image.open(os.path.join(imgdir,sh["image"])).convert("L").resize((9,8)); _px=list(_raw.getdata()); _dh=0
    for _y in range(8):
        for _x in range(8): _dh=(_dh<<1)|(_px[_y*9+_x]>_px[_y*9+_x+1])
    layers[key]=dict(base=base,mask=m,soup=red_blur,bbox=(float(x0),float(y0),float(x1),float(y1)),hero_bbox=hb,dhash=f"{_dh:016x}",
        centroid=(float(xs.mean()),float(ys.mean())),hero_w=hero_w,fg=float((m>0.5).mean()))
    print("layer",sh["image"],"fg",round(layers[key]["fg"],3),"hero_w",round(hero_w,3),flush=True)

del session; import gc; gc.collect()
# 3) HUD states via cairosvg
NST=6; hud_cache={}
def hud_png(idx,state):
    if (idx,state) in hud_cache: return hud_cache[(idx,state)]
    sh=SHOTS[SHOT_OF[idx]] if SHOT_OF[idx]>=0 else loop_img
    L=layers[(sh["image"],tuple(sh["crop"]))]
    hud_cache[(idx,state)]=render_hud(sh["hud"],state,L["bbox"],L["centroid"],f"{TMP}/hud_{idx}_{state}.png").astype(np.uint8)  # uint8 cache: float32 HUD cache OOM-killed full render 2026-12-25
    return hud_cache[(idx,state)]
n_int=1 if hook_only else len(INTERVALS)
for i in range(n_int):
    for st in range(NST): hud_png(i,st)
print("hud done",flush=True)

# 4) captions karaoke \kf gold, clipped at cuts
words=V["words"]; groups=[]
from PIL import ImageFont as _IF
_LANG=job.get("lang","en"); _FONT_FILE="NotoSansArabic-Bold.ttf" if _LANG=="ar" else "Inter-Bold.ttf"
_f94=_IF.truetype(os.path.join(ROOT,"assets/fonts",_FONT_FILE),94)
def _capw(ws): return _f94.getlength(" ".join(x["w"].strip(".,?!;؟،؛").lstrip("-") for x in ws))
_sent_ends=set(); _acc=0
for _sent in job["sentences"]:
    _acc+=len(_sent.replace("-"," ").split()); _sent_ends.add(_acc-1)
_widx={id(w):i for i,w in enumerate(words)}
for si,(a,b) in enumerate(INTERVALS[:-1]):
    sw=[w for w in words if a-0.02<=w["start"]<b-0.02]; cur=[]
    for w in sw:
        trial=cur+[w]
        if cur and (len(trial)>3 or _capw(trial)>770): groups.append((si,cur)); cur=[w]
        else: cur=trial
        if w["w"].rstrip().endswith((".","?","!",";",",","؟","،")) or _widx.get(id(w)) in _sent_ends:  # caption break at sentence end (Gemini batch4 + water_drop)
            groups.append((si,cur)); cur=[]
    if cur: groups.append((si,cur))
# merge groups whose ASR start collides with next (zero-duration word, e.g. Aluminum/continuously same start) -> caption overlap
_merged=[]
for _si,_g in groups:
    if _merged and _merged[-1][0]==_si and _g[0]["start"]-_merged[-1][1][0]["start"]<0.25 and not _merged[-1][1][-1]["w"].rstrip().endswith((".","?","!",";",",","؟","،")) and _capw(_merged[-1][1]+_g)<=770:
        _merged[-1]=(_si,_merged[-1][1]+_g)
    else: _merged.append((_si,_g))
groups=_merged
_orph=[]
for _si,_g in groups:
    if len(_g)==1 and _orph and _orph[-1][0]==_si and _capw(_orph[-1][1]+_g)<=860: _orph[-1]=(_si,_orph[-1][1]+_g)
    else: _orph.append((_si,_g))
groups=_orph
def ts(t): return f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
from PIL import ImageFont
CAP_FONT=94
for _sz in range(94,59,-2):
    CAP_FONT=_sz
    _f=ImageFont.truetype(os.path.join(ROOT,"assets/fonts",_FONT_FILE),_sz)
    if max(_f.getlength(" ".join(x["w"].strip(".,?!;؟،؛").lstrip("-") for x in g)) for _,g in groups)<=770:
        break
print("caption_font",CAP_FONT,flush=True)
ass=["[Script Info]","ScriptType: v4.00+",f"PlayResX: {W}",f"PlayResY: {H}","WrapStyle: 2","",
"[V4+ Styles]",
"Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
f"Style: Cap,{'Noto Sans Arabic' if _LANG=='ar' else 'Inter'},{CAP_FONT},&H0000D7FF,&H00FFFFFF,&H00000000,&HFF000000,-1,0,0,0,100,100,0,0,1,6,2,2,90,90,580,1","",
"[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
cap_info=[]; _prev_end=-1.0
for gi,(si,g) in enumerate(groups):
    start=max(g[0]["start"],_prev_end+0.08)  # zero-duration ASR words (Aluminum/continuously): sequential captions, font94 kept
    end=min(g[-1]["end"]+0.08,INTERVALS[si][1]-0.08)
    if gi+1<len(groups): end=min(end,groups[gi+1][1][0]["start"]-0.08) if groups[gi+1][1][0]["start"]-start>=0.3 else start+0.22  # zero-duration ASR word: sequential slice
    end=max(end,start+0.15); end=min(end,INTERVALS[si][1]-0.08)  # never cross cut
    if end<=start: start=max(INTERVALS[si][0],end-0.12)
    parts=[]
    for wi,w in enumerate(g):
        wend=g[wi+1]["start"] if wi+1<len(g) else end
        parts.append("{\\kf%d}%s"%(max(1,int(round((wend-w["start"])*100))),w["w"].strip(".,?!;؟،؛").lstrip("-")))
    _prev_end=end
    ass.append(f"Dialogue: 0,{ts(start)},{ts(end)},Cap,,0,0,0,,{' '.join(parts)}")
    cap_info.append([si,round(start,2),round(end,2)," ".join(x["w"] for x in g)])
open(f"{TMP}/captions.ass","w").write("\n".join(ass)+"\n")

# 5) render frames (parallax fg 1.00->1.07 +18px, bg -12px; internal soup motion)
dur=2.5 if hook_only else TOTAL
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
nframes=int(round(dur*FPS))
raw=f"{TMP}/video_raw.mp4"
ff=subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24",
  "-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","medium",
  "-crf","18","-pix_fmt","yuv420p",raw],stdin=subprocess.PIPE)
def ease(t): return t*t*(3-2*t)
prev=None; mad=[]
for f in range(nframes):
    t=f/FPS
    si=next(i for i,(a,b) in enumerate(INTERVALS) if a<=t<b or i==len(INTERVALS)-1)
    sh=SHOTS[SHOT_OF[si]] if SHOT_OF[si]>=0 else loop_img
    L=layers[(sh["image"],tuple(sh["crop"]))]; base=L["base"]
    a,b=INTERVALS[si]; p=min(1,(t-a)/max(b-a,1e-6)); loop=(si==len(INTERVALS)-1)
    scale=(1.0 if loop else 1.0+0.07*ease(p))*(1.0+0.12*(1-ease(min(1,t/2.0))) if t<2.0 else 1.0)
    fg_img=base.resize((int(W*scale),int(H*scale)),Image.LANCZOS)
    x=(fg_img.width-W)//2+(0 if loop else int(18*ease(p))-9)
    y=int((fg_img.height-H)*0.62)
    x=max(0,min(x,fg_img.width-W)); y=max(0,min(y,fg_img.height-H))
    fg=np.asarray(fg_img.crop((x,y,x+W,y+H))).astype(np.float32)
    bg_img=base.resize((W+24,H),Image.LANCZOS)
    bx=12 if loop else int(12-12*ease(p))
    bg=np.asarray(bg_img.crop((bx,0,bx+W,H))).astype(np.float32)
    m=L["mask"][...,None]; frame=bg*(1-m)+fg*m
    if not loop:
        dx=(3.2*np.sin(2*np.pi*(t*1.4)+yy/170.0)).astype(np.int32)
        dy=(2.4*np.cos(2*np.pi*(t*1.1)+xx/220.0)).astype(np.int32)
        sx=np.clip(xx.astype(np.int32)+dx,0,W-1); sy=np.clip(yy.astype(np.int32)+dy,0,H-1)
        shifted=frame[sy,sx]; sm=(L["soup"]*0.85)[...,None]
        frame=frame*(1-sm)+shifted*sm
        if sh["hud"] in ("vortex","stir_swirl"):
            cx,cy=L["centroid"]; ang=math.radians(p*28); ca,sa=math.cos(ang),math.sin(ang)
            rx_=xx-cx; ry_=(yy-cy)*1.35
            srcx=np.clip((cx+rx_*ca+ry_*sa).astype(np.int32),0,W-1)
            srcy=np.clip((cy+(-rx_*sa+ry_*ca)/1.35).astype(np.int32),0,H-1)
            frame=frame*(1-sm)+frame[srcy,srcx]*sm
        steam=(np.clip((0.38-yy/H),0,1)*0.05*(0.5+0.5*np.sin(2*np.pi*t*0.9+xx/300.0))) if job.get("steam",True) else np.zeros_like(yy)
        frame=np.clip(frame+steam[...,None]*255*0.35,0,255)
    state=0 if loop else min(NST-1,int(p*NST))
    hud=hud_png(si,state); al=hud[...,3:4]/255.0
    frame=frame*(1-al)+hud[...,:3]*al
    out=np.clip(frame,0,255).astype(np.uint8)
    if prev is not None and f%5==0:
        mad.append([round(t,2),si,round(float(np.abs(out.astype(np.int16)-prev.astype(np.int16)).mean()),2)])
    prev=out; ff.stdin.write(out.tobytes())
    if f%150==0: print("frame",f,"/",nframes,flush=True)
ff.stdin.close(); ff.wait(); print("video_raw rc",ff.returncode)

meta={"slug":job["slug"],"lang":job.get("lang","en"),"total":TOTAL,"intervals":INTERVALS,"captions":cap_info,"mad_samples":mad,
 "hero_w":{k[0]:round(v["hero_w"],3) for k,v in layers.items()},
 "hero_bbox":{k[0]:[round(x,3) for x in v["hero_bbox"]] for k,v in layers.items()},
 "caption_font":CAP_FONT,
 "shots_seq":[{"image":(SHOTS[SHOT_OF[i]] if SHOT_OF[i]>=0 else loop_img)["image"],
   "base_asset":(SHOTS[SHOT_OF[i]] if SHOT_OF[i]>=0 else loop_img).get("base_asset",(SHOTS[SHOT_OF[i]] if SHOT_OF[i]>=0 else loop_img)["image"]),
   "dhash":layers[((SHOTS[SHOT_OF[i]] if SHOT_OF[i]>=0 else loop_img)["image"],tuple((SHOTS[SHOT_OF[i]] if SHOT_OF[i]>=0 else loop_img)["crop"]))]["dhash"],
   "hud":(SHOTS[SHOT_OF[i]] if SHOT_OF[i]>=0 else loop_img).get("hud","none")} for i in range(len(INTERVALS))],
 "quality_lock":{"caption_alignment":2,"caption_margins":[90,90],"decorative_percent_hud":False,"light_bg_ch3_ch4":job.get("target_channel") in ("CH3","CH4"),"foley_grid_s":3.5,"hook_shock_s":2.0},"voice":{k:V[k] for k in ("total","words_count","wpm_gross","wer","pivot_missing","speed","voice")}}
json.dump(meta,open(os.path.join(outdir,"build_meta.json"),"w"),indent=1)

if hook_only:
    out=os.path.join(outdir,"hook_micro.mp4")
    subprocess.run(["ffmpeg","-y","-v","error","-i",raw,"-i",os.path.join(outdir,"voice.wav"),
      "-t","2.5","-vf",f"ass={TMP}/captions.ass:fontsdir={ROOT}/assets/fonts",
      "-c:v","libx264","-profile:v","high","-pix_fmt","yuv420p","-b:v","3000k","-r","30",
      "-c:a","aac","-ar","48000","-b:a","160k","-movflags","+faststart",out],check=True)
    print("hook",out); sys.exit(0)

# 6) audio: voice + Foley CC0 at cuts -20dB, literal loudness chain; captions burn; encode spec
sfx=os.path.join(ROOT,job["sfx"]["file"])
inputs=["-i",raw,"-i",os.path.join(outdir,"voice.wav")]
filters=[]; labels=[]
cut_times=sorted(set([round(c,2) for c in cuts[1:-2]]+[round(1.75+3.5*i,2) for i in range(int(TOTAL//3.5)) if 1.75+3.5*i<TOTAL-0.5]))
for i,ct in enumerate(cut_times):
    inputs+=["-i",sfx]
    filters.append(f"[{i+2}:a]adelay={int(ct*1000)}|{int(ct*1000)},volume={job['sfx']['gain_db']}dB[s{i}]")
    labels.append(f"[s{i}]")
mix=f"[1:a]{''.join(labels)}amix=inputs={1+len(labels)}:duration=first:normalize=0,"
# dynamics arc by sentence position: hook/warning forward, mechanism back (smooth interp)
_arc=[2.0,0.0,-1.75]+[-7.0]*max(0,len(BOUNDS)-6)+[-4.5,-1.0,1.0,2.5][-min(4,len(BOUNDS)-3):] if len(BOUNDS)>3 else [0.0]*len(BOUNDS)
_arc=_arc[:len(BOUNDS)]
_ctr=[(a+b)/2 for a,b in BOUNDS]; _expr=f"{_arc[-1]}"
for _i in range(len(_arc)-2,-1,-1):
    _expr=f"if(lt(t,{_ctr[_i+1]:.3f}),({_arc[_i]}+({_arc[_i+1]-_arc[_i]})*(t-{_ctr[_i]:.3f})/{_ctr[_i+1]-_ctr[_i]:.3f}),{_expr})"
_expr=f"if(lt(t,{_ctr[0]:.3f}),{_arc[0]},{_expr})"
_eb=subprocess.run(["ffmpeg","-i",os.path.join(outdir,"voice.wav"),"-af","ebur128=peak=true","-vn","-f","null","-"],capture_output=True,text=True).stderr
import re as _re; _I=float(_re.findall(r"I:\s*(-?[\d.]+) LUFS",_eb)[-1])
_gain=round(-14.0-_I+5.5+float(job.get("audio_trim_db",0) or 0),2)  # arc dip + limiter offset; per-job trim from measured gate I
chain=f"volume=volume='pow(10,({_expr})/20)':eval=frame,aresample=192000,volume={_gain}dB,alimiter=limit=0.82:level=false:attack=1:release=50,aresample=48000"
print("audio arc gain",_gain,"voice_I",_I,flush=True)
fc=";".join(filters+[mix+chain+"[aout]"]) if filters else f"[1:a]{chain}[aout]"
out=os.path.join(outdir,"final_reel.mp4")
subprocess.run(["ffmpeg","-y","-v","error"]+inputs+["-filter_complex",fc,
  "-vf",f"ass={TMP}/captions.ass:fontsdir={ROOT}/assets/fonts",
  "-map","0:v","-map","[aout]","-c:v","libx264","-profile:v","high","-pix_fmt","yuv420p",
  "-b:v","3000k","-maxrate","3400k","-bufsize","6000k","-r","30",
  "-c:a","aac","-ar","48000","-b:a","160k","-movflags","+faststart","-t",str(TOTAL),out],check=True)
print("final",out)
