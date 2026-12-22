#!/usr/bin/env python3
"""MUSE-04 revision: hook/retention proxy analysis. No audience data exists;
every metric here is a technical/textual proxy, labelled as such."""
import json, re, statistics, subprocess, collections, pathlib, io
from PIL import Image
B = pathlib.Path(__file__).resolve().parent.parent
WS = pathlib.Path.home() / "workspace"
idx = json.load(open(B/"REELS_INDEX.json"))["records"]
uniq = [r for r in idx if not r.get("duplicate_of_id")]
scripted = [r for r in uniq if r.get("script_text") and r["technical"].get("has_audio")]
A = [r for r in uniq if r.get("owner_status")=="REJECTED_BY_OWNER_VOICE_CHIP_ERA"]

BENEFIT = "افحص نظف أطفئ لا تجنب ضع اترك افتح أغلق وفر احفظ انتبه قارن جرّب جرب راقب بدّل بدل اغسل جفف سخّن سخن برّد برد قلّل قلل زد ارفع اخفض".split()
META = ["في هذا الفيديو","سنتعرف","سوف نتعرف","اليوم سنتحدث","موضوعنا","هل تعلم أن","مرحبا","أهلا","تأمل","انظر إلى هذا","شاهد ماذا"]
FILLER = "يعني طبعا طبعاً ببساطة في الحقيقة كما نعلم من المعروف جداً جدا حقاً حقا فعلاً فعلا".split()
def sentences(t):
    return [s.strip() for s in re.split(r"[.!؟?\n]+", t) if s.strip()]
def words(s): return re.findall(r"[\w\u0600-\u06FF]+", s)

def frame_stats(path, t):
    try:
        p = subprocess.run(["ffmpeg","-v","error","-ss",str(t),"-i",str(path),"-frames:v","1",
                            "-vf","scale=108:192","-f","image2pipe","-vcodec","png","-"],
                           capture_output=True, timeout=30)
        im = Image.open(io.BytesIO(p.stdout)).convert("RGB")
    except Exception:
        return None
    px = list(im.getdata()); n=len(px)
    lum=[0.299*r+0.587*g+0.114*b for r,g,b in px]
    sat=[(max(c)-min(c)) for c in px]
    # edge density proxy: horizontal neighbour diff
    w,h=im.size; g=im.convert("L"); gp=list(g.getdata())
    edges=sum(1 for y in range(h) for x in range(w-1) if abs(gp[y*w+x]-gp[y*w+x+1])>30)
    bottom=sum(1 for y in range(int(h*0.75),h) for x in range(w-1) if abs(gp[y*w+x]-gp[y*w+x+1])>30)
    small=g.resize((8,8)); avg=sum(small.getdata())/64
    ahash=''.join('1' if v>avg else '0' for v in small.getdata())
    return dict(brightness=round(statistics.mean(lum),1), contrast=round(statistics.pstdev(lum),1),
                saturation=round(statistics.mean(sat),1), edge_density=round(edges/(h*(w-1)),3),
                bottom_edge_density=round(bottom/((h-int(h*0.75))*(w-1)),3), ahash=ahash)
def ham(a,b): return sum(x!=y for x,y in zip(a,b))

rows=[]
for r in scripted:
    sents=sentences(r["script_text"]); ws=[len(words(s)) for s in sents]
    total=sum(ws) or 1; dur=r["technical"]["duration_s"] or 0
    first=sents[0] if sents else ""
    benefit_i=next((i for i,s in enumerate(sents) if any(v in s for v in BENEFIT) or re.search(r"\d",s)), None)
    benefit_t=round(dur*sum(ws[:benefit_i])/total,2) if benefit_i is not None else None
    q=[i for i,s in enumerate(sents) if "؟" in r["script_text"].split(s)[-1][:2] or s.startswith(("لماذا","كيف","هل","ما "))]
    rep=collections.Counter(w for w in words(r["script_text"]) if len(w)>3)
    repeated={w:c for w,c in rep.items() if c>=3}
    m=r.get("motion") or {}
    peaks=[i for i,v in enumerate(m.get("motion_per_second_core_mad") or []) if v>=8]
    rows.append(dict(video_id=r["video_id"], path=r["relative_path"], category=r["category"],
        owner_status=r.get("owner_status"), duration_s=dur, first_sentence=first,
        first_sentence_words=len(words(first)), sentences=len(sents), script_words=total,
        benefit_sentence_index=benefit_i, benefit_time_proxy_s=benefit_t,
        meta_intro=any(x in first for x in META),
        question_sentences=len(q),
        repeated_words=repeated, filler_count=sum(r["script_text"].count(f) for f in FILLER),
        first_1s_motion=m.get("first_1s_core_mad_mean"), first_3s_motion=m.get("first_3s_core_mad_mean"),
        dead_hook_windows=m.get("dead_hook_windows"), hook_windows=m.get("hook_median_windows_0p5s"),
        cuts=m.get("scene_cut_proxy_count"), motion_peak_seconds=peaks,
        last_sentence=sents[-1] if sents else "",
        ending_type=("question" if sents and sents[-1].startswith(("لماذا","كيف","هل")) else
                     "imperative" if sents and any(v in sents[-1] for v in BENEFIT) else "statement")))
# first/last frame for A candidates
frames={}
for r in A:
    p=WS/r["relative_path"]; dur=r["technical"]["duration_s"] or 1
    f0=frame_stats(p,0.1); fl=frame_stats(p,max(0.1,dur-0.3))
    if f0 and fl:
        frames[r["video_id"]]=dict(first=f0,last=fl,loop_hamming=ham(f0["ahash"],fl["ahash"]))
out=dict(scope=dict(unique=len(uniq),scripted_with_audio=len(scripted),A_candidates=len(A),
                     A_frames_measured=len(frames)),
         note="proxies only; no audience retention data exists (0 published)",
         rows=rows, frames=frames)
(B/"analysis/revision/HOOK_ANALYSIS.json").write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding="utf-8")
def med(xs): xs=[x for x in xs if x is not None]; return round(statistics.median(xs),3) if xs else None
def pct(n,d): return round(100*n/d,1) if d else None
Arows=[x for x in rows if x["owner_status"]=="REJECTED_BY_OWNER_VOICE_CHIP_ERA"]
stats=dict(
 scripted=len(rows), A_scripted=len(Arows),
 first_sentence_words_median=med([x["first_sentence_words"] for x in rows]),
 first_sentence_gt14=pct(sum(x["first_sentence_words"]>14 for x in rows),len(rows)),
 meta_intro=pct(sum(x["meta_intro"] for x in rows),len(rows)),
 benefit_in_first_sentence=pct(sum(x["benefit_sentence_index"]==0 for x in rows),len(rows)),
 benefit_time_median_s=med([x["benefit_time_proxy_s"] for x in rows]),
 benefit_after_5s=pct(sum(x["benefit_time_proxy_s"] is not None and x["benefit_time_proxy_s"]>5 for x in rows),len(rows)),
 no_benefit_sentence=pct(sum(x["benefit_sentence_index"] is None for x in rows),len(rows)),
 repeated_word_videos=pct(sum(bool(x["repeated_words"]) for x in rows),len(rows)),
 first_1s_motion_median=med([x["first_1s_motion"] for x in rows]),
 first_3s_motion_median=med([x["first_3s_motion"] for x in rows]),
 dead_window0=pct(sum(0 in (x["dead_hook_windows"] or []) for x in rows),len(rows)),
 A_first_frame_brightness_median=med([f["first"]["brightness"] for f in frames.values()]),
 A_first_frame_edge_median=med([f["first"]["edge_density"] for f in frames.values()]),
 A_loop_hamming_median=med([f["loop_hamming"] for f in frames.values()]),
 A_loop_close_le10=pct(sum(f["loop_hamming"]<=10 for f in frames.values()),len(frames)),
 ending_types=dict(collections.Counter(x["ending_type"] for x in rows)))
(B/"analysis/revision/HOOK_ANALYSIS_STATS.json").write_text(json.dumps(stats,ensure_ascii=False,indent=1),encoding="utf-8")
print(json.dumps(stats,ensure_ascii=False,indent=1))
