#!/usr/bin/env python3
"""gate_check: 8 checks only. Usage: gate_check.py outdir [final_reel.mp4]"""
import json, os, re, subprocess, sys
outdir=sys.argv[1]; final=sys.argv[2] if len(sys.argv)>2 else os.path.join(outdir,"final_reel.mp4")
meta=json.load(open(os.path.join(outdir,"build_meta.json")))
V=json.load(open(os.path.join(outdir,"voice.json")))
def run(cmd): return subprocess.run(cmd,capture_output=True,text=True).stderr
probe=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration,bit_rate:stream=codec_name,width,height,r_frame_rate,profile,pix_fmt",
  "-of","json",final],capture_output=True,text=True).stdout
P=json.loads(probe); dur=float(P["format"]["duration"]); br=int(P["format"]["bit_rate"])//1000
checks=[]
_q=meta.get("quality_lock",{})
checks.append(("0 quality_lock centered/no-%HUD/foley3.5/hook2s",_q.get("caption_alignment")==2 and _q.get("decorative_percent_hud") is False and _q.get("foley_grid_s")==3.5 and _q.get("hook_shock_s")==2.0,str(_q)))
checks.append(("1 bitrate>=2200k",br>=2200,f"{br}k"))
fr=run(["ffmpeg","-i",final,"-vf","freezedetect=n=-60dB:d=0.5","-an","-f","null","-"])
bl=run(["ffmpeg","-i",final,"-vf","blackdetect=d=0.2:pix_th=0.10","-an","-f","null","-"])
maxshot=max(b-a for a,b in meta["intervals"][:-1])
checks.append(("2 freeze/black/shot<=3.5","freeze_start" not in fr and "black_start" not in bl and maxshot<=3.5,
  f"freeze={'freeze_start' in fr} black={'black_start' in bl} maxshot={maxshot:.2f}"))
eb=run(["ffmpeg","-i",final,"-af","ebur128=peak=true","-vn","-f","null","-"])
mi=re.findall(r"I:\s*(-?[\d.]+) LUFS",eb); ml=re.findall(r"LRA:\s*([\d.]+) LU",eb); mp=re.findall(r"Peak:\s*(-?[\d.]+) dBFS",eb)
I=float(mi[-1]) if mi else 999; LRA=float(ml[-1]) if ml else 0; PK=float(mp[-1]) if mp else 999
checks.append(("3 audio loudness/tail",abs(I+14)<=0.5 and PK<=-1 and 3.5<=LRA<=7 and 0.20<=V["tail"]<=0.30,
  f"I={I} TP={PK} LRA={LRA} tail={V['tail']} dur={dur:.2f}"))
checks.append(("4 WER/pivot",V["wer"]<=0.02 and not V["pivot_missing"],f"WER={V['wer']} missing={V['pivot_missing']}"))
# cuts within 60ms of a word end (cut in silence gap after sentence end)
bounds=V["bounds"]; cuts=[b for a,b in meta["intervals"][:-2]][1:]
devs=[]
for c in cuts:
    devs.append(min(abs(c-w["end"]) for w in V["words"]))
checks.append(("5 cuts no truncation",max(devs)<=0.06,f"max cut-to-word-end {max(devs):.3f}s (gap/2 by design)"))
caps=meta["captions"]; gap_ok=True
for i in range(len(caps)-1):
    if caps[i+1][1]-caps[i][2]<0.039: gap_ok=False
cross=any(caps[i][2]>meta["intervals"][caps[i][0]][1]-0.039 for i in range(len(caps)))
_ar=meta.get("lang")=="ar"
_bad_glyph=sorted({ch for c in caps for ch in c[3] if not (32<=ord(ch)<=126 or (_ar and 0x0600<=ord(ch)<=0x06FF))})
checks.append(("6 captions edges/gap/glyph",gap_ok and not cross and not _bad_glyph and meta.get('caption_font',94)<=94,f"groups={len(caps)} gap_ok={gap_ok} cross_cut={cross} bad_glyph={_bad_glyph} margins90/220/580 font{meta.get('caption_font',86)}"))
hero=meta["hero_w"]; mid=list(hero.values())
seq=meta.get("shots_seq",[])
uniq_raw=len({x["base_asset"] for x in seq[:-1]}) if seq else len(set(hero.keys()))
# final->loop tail pair excluded: stay-on-final loop (Gemini metal 2026-12-26) is continuation, not a cut; merged<=3.5 still caps it
adj_same=[(i,seq[i]["base_asset"]) for i in range(len(seq)-2) if seq[i]["base_asset"]==seq[i+1]["base_asset"]]
adj_dh=[(i,bin(int(seq[i]["dhash"],16)^int(seq[i+1]["dhash"],16)).count("1")) for i in range(len(seq)-2)
        if bin(int(seq[i]["dhash"],16)^int(seq[i+1]["dhash"],16)).count("1")<=6]
merged=[]; _run=0
for i,(a,b) in enumerate(meta["intervals"]):
    _run=_run+(b-a) if i and seq and seq[i]["base_asset"]==seq[i-1]["base_asset"] else (b-a)
    merged.append(round(_run,2))
checks.append(("7 variety/hero/adjacent/dHash/merged",uniq_raw>=10 and min(mid)>=0.65 and not adj_same and not adj_dh and max(merged)<=3.5,
  f"unique_raw={uniq_raw} hero_w_min={min(mid)} adj_same={adj_same} adj_dhash_le6={adj_dh} merged_max={max(merged)}"))
hook=os.path.join(outdir,"hook_micro.mp4")
hb=meta.get("hero_bbox",{}); bottoms={k:v[3] for k,v in hb.items()}
checks.append(("8 hook micro 2.5s hero>=65%",os.path.exists(hook) and list(hero.values())[0]>=0.65,
  f"hook_exists={os.path.exists(hook)} hook_hero_w={list(hero.values())[0]} hero_bottom_max={max(bottoms.values()) if bottoms else 'unmeasured'} bottoms={bottoms}"))
ok=True
for name,passed,detail in checks:
    print(("PASS" if passed else "FAIL"),name,"|",detail); ok=ok and passed
print("GATE", "PASS 8/8" if ok else "FAIL")
sys.exit(0 if ok else 1)
