"""Render a local review copy or remix a previously rendered clean picture."""
import argparse
import json
import subprocess as sp
import tempfile
import wave
from pathlib import Path
import numpy as np
from scene import orbit,race,W,H,D,COPY,RATIO

FPS=30
SR=48000
def effects(k,path):
    rng=np.random.default_rng(84)
    t=np.arange(D*SR)/SR
    def noise(n):
        return np.convolve(rng.standard_normal(t.size),np.ones(n)/np.sqrt(n),mode='same')
    if k=='orbit':
        pos=np.cos(t*2*np.pi/5+.7)
        rush=.15+.85*(1-pos**2)
        events=[.08,3.85,8.9,10.4,11.1,11.75,12.2,18.2,23.65,24.5,27.8]
    else:
        q=np.where(t<9,t/6,(t-9)/12.5)
        pos=np.clip(q*q*2-1,-1,1)
        rush=.05+np.where(q<RATIO,q,.0)
        events=[.08,6,6*RATIO,9,21.5,9+12.5*RATIO,27]
    air=(noise(75)-noise(145)*.36)*.034*rush
    for i in (7.5,26.8) if k=='race' else (3,9,17.9,23.4):
        air+=.067*noise(23)*np.exp(-((t-i-.22)/.16)**2)
    for start in events:
        j=round(start*SR)
        s=t[:SR//4]
        air[j:j+len(s)]+=(.25*np.sin(2*np.pi*(162*s-234*s*s))+.042*rng.normal(size=s.size))*np.exp(-s*51)
    air=.067*np.tanh(air/.067)
    air*=np.minimum(1,np.minimum(t,D-t)*24)
    stereo=air[:,None]*np.column_stack((1-.44*pos,1+.44*pos))
    with wave.open(str(path),'wb') as w:
        w.setparams((2,2,SR,0,'NONE','NONE'))
        w.writeframes((stereo.clip(-1,1)*30000).astype('<i2').tobytes())

def picture(k,out):
    render={'orbit':orbit,'race':race}[k]
    with sp.Popen(['ffmpeg','-loglevel','error','-n','-f','rawvideo','-pix_fmt','rgb24',
                   '-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264',
                   '-preset','veryfast','-threads','3','-crf','16','-pix_fmt','yuv420p',out],stdin=sp.PIPE) as proc:
        for i in range(D*FPS):
            proc.stdin.write(render(i/FPS).tobytes())
        proc.stdin.close()
        if proc.wait(): raise RuntimeError('Picture render failed')

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('scene',choices=COPY)
    a.add_argument('output',type=Path)
    a.add_argument('--voice',type=Path,help='Approved PCM WAV, up to 30 seconds')
    a.add_argument('--hook',help='Short opening question')
    a.add_argument('--picture',type=Path,help='Reuse video only, ignoring prior audio')
    args=a.parse_args()
    if args.output.exists():a.error('Use a new output path')
    k=args.scene
    if args.hook:
        if args.picture or len(args.hook)>23:a.error('Render a fresh picture with a short hook')
        COPY[k][0]=(args.hook,COPY[k][0][1])
    if args.voice:
        with wave.open(str(args.voice)) as wav:
            if not 0<wav.getnframes()<=D*wav.getframerate():a.error('Check WAV duration')
    with tempfile.TemporaryDirectory() as temp:
        visual=args.picture or Path(temp)/'picture.mp4'
        if not args.picture:picture(k,visual)
        fx=Path(temp)/'foley.wav'
        effects(k,fx)
        cmd=['ffmpeg','-loglevel','error','-n','-i',visual,'-i',fx]
        graph='[1:a]'
        if args.voice:
            cmd+=['-i',args.voice]
            graph+='volume=0.18[fx];[2:a]apad[vo];[fx][vo]amix=inputs=2:duration=first:normalize=0,'
        target='loudnorm=I=-14:TP=-2.8:LRA=11'
        probe=sp.run(cmd[:2]+['info']+cmd[3:]+['-filter_complex',graph+target+':print_format=json[mix]',
                     '-map','[mix]','-f','null','-'],capture_output=True,text=True,check=True).stderr
        levels=json.loads(probe[probe.rfind('{'):probe.rfind('}')+1])
        for key,src in [('I','i'),('TP','tp'),('LRA','lra'),('thresh','thresh')]:
            target+=':measured_'+key+'='+levels['input_'+src]
        graph+=target+':offset='+levels['target_offset']+':linear=true,aresample=48000,alimiter=limit=0.72:level=false:latency=true[mix]' 
        sp.run(cmd+['-filter_complex',graph,'-map','0:v:0','-map','[mix]','-map_metadata','-1',
                    '-c:v','copy','-c:a','aac','-b:a','192k','-ac','2','-movflags','+faststart',args.output],check=True)
if __name__=='__main__':main()
