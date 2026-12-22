"""Decode the complete export. Print measurements and build a silent phone proof."""
import json
import re
import subprocess as sp
import sys
from pathlib import Path

def inspect(file):
    file=Path(file)
    meta=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries',
        'stream=codec_name,width,height,pix_fmt,avg_frame_rate,nb_frames,sample_rate:format=duration','-of','json',file]))
    check=sp.run(['ffmpeg','-nostats','-xerror','-i',file,'-vf','freezedetect=n=-50dB:d=0.5',
                  '-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True,check=True)
    log=check.stderr
    meta['low_change_at_minus50dB_s']=re.findall(r'freeze_start: ([\d.]+)',log)
    meta['loudness_LUFS']=float(re.findall(r'I:\s+([-\d.]+) LUFS',log)[-1])
    meta['true_peak_dBFS']=float(re.findall(r'Peak:\s+([-\d.]+) dBFS',log)[-1])
    with file.open('rb') as src:
        prefix=src.read(1024*1024)
    meta['faststart']=0<=prefix.find(b'moov')<prefix.find(b'mdat')
    meta['audience']='UNKNOWN'
    meta['release']='REVIEW_ONLY'
    print(json.dumps(meta,indent=2))
    sheet=file.with_suffix('.proof.jpg')
    n=1
    while sheet.exists():
        n+=1
        sheet=file.with_suffix(f'.proof-{n}.jpg')
    sp.run(['ffmpeg','-loglevel','error','-n','-i',file,'-vf',
            'fps=1,scale=162:288:flags=lanczos,tile=6x5','-frames:v','1','-q:v','2',sheet],check=True)
if __name__=='__main__':inspect(sys.argv[1])
