"""Compare three opening compositions cheaply. Only the first matches the default export."""
from pathlib import Path
import sys
from PIL import Image
from scene import COPY,orbit,race

def compare(k,out):
    render={'orbit':orbit,'race':race}[k]
    initial=COPY[k][0]
    options={'orbit':[initial,('راقب كرة واحدة','هل تنحني في مسارها؟'),('كم دائرة ترى؟','تتبّع الذهبية')],
             'race':[initial,('هل يفوز الأقصر؟','اختر قبل الوصول'),('اختر لوناً','من يسبق الآخر؟')]}
    board=Image.new('RGB',(810,480))
    try:
        for j,pair in enumerate(options[k]):
            COPY[k][0]=pair
            frame=render((.15,1.3,2.5)[j])
            board.paste(frame.resize((270,480),Image.Resampling.LANCZOS),(270*j,0))
    finally:
        COPY[k][0]=initial
    with Path(out).open('xb') as f:
        board.save(f,format='PNG')
if __name__=='__main__': compare(*sys.argv[1:])
