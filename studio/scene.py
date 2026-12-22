"""Standalone procedural scenes. Coordinates in 1080x1920. No network calls."""
import math as m
import os
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageColor, features

W,H=1080,1920
D=30
ROOT=Path(__file__).resolve().parent
PI=m.pi
def smooth(x):
    x=min(1,max(0,x))
    return x*x*(3-2*x)
def window(t,a,b,f=.52):
    return smooth((t-a)/f)*smooth((b-t)/f)
def mix(a,b,q):
    return tuple(round(x+(y-x)*q) for x,y in zip(a,b))
def rgb(x):
    return ImageColor.getrgb(x) if isinstance(x,str) else x
def box(x,y,r):
    return (round(x-r),round(y-r),round(x+r),round(y+r))
def dot(d,x,y,r,col):
    d.ellipse(box(x,y,r),fill=col)
def polar(x,y,r,a):
    return (round(x+r*m.cos(a)),round(y+r*m.sin(a)))

@lru_cache(64)
def font(size,weight):
    options=[os.getenv('REEL_FONT'),ROOT/'Cairo.ttf',ROOT.parent/'assets/fonts/Cairo-Variable.ttf',
             '/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf']
    path=next((p for p in options if p and Path(p).is_file()),None)
    if not path or not features.check('raqm'):
        raise RuntimeError('Set REEL_FONT to Cairo and install a Pillow build with RAQM')
    f=ImageFont.truetype(str(path),size)
    try:
        axes=f.get_variation_axes()
        f.set_variation_by_axes([weight]+[v['default'] for v in axes[1:]])
    except OSError:
        pass
    return f

@lru_cache(150)
def label(text,size,color,weight=850,width=890):
    while True:
        f=font(size,weight)
        a,b,c,e=f.getbbox(text,direction='rtl')
        if c-a<=width: break
        size-=2
    im=Image.new('RGBA',(c-a+10,e-b+10))
    ImageDraw.Draw(im).text((5-a,5-b),text,font=f,fill=color,direction='rtl')
    return im
def place(im,p,x,y,alpha=1):
    if alpha<=0:return
    im.paste(p,(round(x-p.width/2),round(y-p.height/2)),
             p if alpha>=1 else p.getchannel('A').point(lambda v: int(v*alpha)))
def text(im,s,x,y,size,c,opacity=1,w=850,width=890):
    place(im,label(s,size,c,w,width),x,y,opacity)

@lru_cache(4)
def background(dark):
    y,x=np.ogrid[:H,:W]
    r=np.minimum(1,np.hypot((x-490)/860,(y-900)/1150))
    bright,dim=((19,50,77),(4,10,28)) if dark else ((255,251,234),(232,219,194))
    v=np.asarray(bright)+(np.asarray(dim)-bright)*r[:,:,None]
    v+=np.random.default_rng(5).normal(0,1.6,(H,W,1))
    im=Image.fromarray(np.clip(v,0,255).astype('uint8'))
    d=ImageDraw.Draw(im,'RGBA')
    if dark:
        for x in range(0,1080,48):
            for y in range(0,1920,48):dot(d,x,y,1,(170,215,255,30))
    else:
        for x in range(0,W,52):d.line((x,0,x,H),(122,90,53,16))
        for y in range(0,H,52):d.line((0,y,W,y),(122,90,53,16))
    return im

@lru_cache(90)
def ball(radius,color):
    r=radius
    y,x=np.mgrid[-2*r:2*r,-2*r:2*r]/r
    a=x*x+y*y
    z=np.sqrt(np.maximum(0,1-a))
    light=np.maximum(0,-.43*x-.56*y+.71*z)
    q=np.array(rgb(color))[None,None,:]
    col=q*(.28+.82*light[:,:,None])
    rim=np.exp(-((np.sqrt(a)-.935)/.055)**2)*(.5+.36*y)
    glint=np.exp(-((x+.32)**2/.042+(y+.44)**2/.022))
    col+=np.minimum(1,rim+glint+.12*z**8)[:,:,None]*230
    alpha=np.clip((1-np.sqrt(a))*r+.5,0,1)
    return Image.fromarray(np.dstack([np.clip(col,0,255),alpha*255]).astype('uint8'))

@lru_cache(40)
def glow(r,c):
    y,x=np.mgrid[-r:r,-r:r]/r
    im=Image.new('RGBA',(2*r,2*r),c)
    im.putalpha(Image.fromarray((np.exp(-5*(x*x+y*y))*180).astype('uint8')))
    return im

TEAL='#4bf3ea'
GOLD='#ffbb47'
IVORY='#edf9ff'
INK='#102c3d'
RED='#e44720'
GREEN='#008576'
COPY={
'orbit':[
('دائرة أم خطوط؟','تتبّع الكرة الذهبية'),
('ركّز على واحدة','وانسَ الباقي'),
('ذهاباً وإياباً','على خط مستقيم'),
('وهذه أيضاً','لها خطّها الخاص'),
('كل كرة تتحرّك','على قطر مختلف'),
('كلّها تمرّ بالمركز','في أوقات مختلفة'),
('الآن نُخفي الخطوط','راقب الشكل'),
('ترى دائرة تدور','من جديد'),
('السرّ في التوقيت','كلّ واحدة تتأخّر قليلاً'),
('هل ما زلت','ترى الدوران؟')],
'race':[
('أيّهما تصل أولاً؟','البرتقالية أم الخضراء؟'),
('الأخضر أقصر','هل يصل أولاً؟'),
('ماذا حدث؟','سبقتها البرتقالية'),
('لنُعِد السباق','ببطء'),
('المنحنى أشدّ ميلاً','في البداية'),
('فتهبط البرتقالية','أسرع في البداية'),
('تكتسب سرعة أكبر','في وقت أبكر'),
('تقطع مسافة أطول','وتصل قبل منافستها'),
('نفس فرق الارتفاع','سرعتان متساويتان عند الوصول'),
('هل توقّعت','فوز المنحنى؟')]}
def titles(im,k,t):
    dark=k=='orbit'
    ink=IVORY if dark else INK
    acc=GOLD if dark else RED
    d=ImageDraw.Draw(im,'RGBA')
    text(im,'خِدعة بصرية' if dark else 'سباق بلا احتكاك',540,162,40,TEAL if dark else GREEN,1,750)
    for x in (307,773):
        d.line((x-66,162,x+66,162),rgb(ink)+(82,),2)
    i=int(t/3)%10; u=t%3
    for j in range(10):
        x=778-j*53
        dot(d,x,1518,6,rgb(ink)+(58,))
        amount=window(t%30,3*j-.18,3*j+3.18,.35)
        if amount:dot(d,x,1518,6+4*amount,rgb(acc)+(int(255*amount),))
    for j,f in [(i,1-smooth((u-2.8)/.1)),((i+1)%10,smooth((u-2.9)/.1))]:
        if f<=0: continue
        dy=(1-f)*(-23 if j==i else 23)
        top,foot=COPY[k][j]
        text(im,top,540,318+dy,87,ink,f)
        text(im,foot,540,1390+dy,70,acc,f)
    return im

CX,CY,R=522,850,419
def point(i,t):
    # x+iy = R/2 (exp(i*w*t) + exp(i*(2*a-w*t))).
    a=PI*i/8
    theta=2*PI*t/5+.7
    return polar(CX,CY,R*m.cos(theta-a),a)
@lru_cache(1)
def dial():
    im=background(True).copy()
    d=ImageDraw.Draw(im,'RGBA')
    for r in (105,210,315,419,450):
        d.ellipse(box(CX,CY,r),outline=(139,222,250,40 if r!=419 else 105),width=2)
    for i in range(144):
        a=i*PI/72
        d.line([polar(CX,CY,428,a),polar(CX,CY,445 if i%6==0 else 434,a)],(173,231,255,126 if i%6==0 else 60),3 if i%6==0 else 1)
    return im
def orbit(t):
    im=dial().copy(); d=ImageDraw.Draw(im,'RGBA')
    theta=2*PI*t/5+.7
    cen=polar(CX,CY,R/2,theta)
    reveal=window(t,17.4,23.7,1.25)
    if reveal:
        d.ellipse(box(*cen,R/2),fill=(0,246,211,int(21*reveal)),outline=(100,250,246,int(210*reveal)),width=4)
    for i in range(8):
        a=i*PI/8
        col=GOLD if i==0 else TEAL
        v=max(window(t,1.65 if i==0 else 8.6 if i==4 else 10+i*.25,18.9-i*.12,.66),window(t,23.2+i*.23,27.85,.48))
        if v:
            ends=[polar(CX,CY,s*R*v,a) for s in (-1,1)]
            d.line(ends,rgb(col)+(int(v*(185 if not i else 225)),),4)
            for x,y in ends:dot(d,x,y,7,rgb(col)+(int(205*v),))
    focus=window(t,1.25,11.9,1.25)
    for i in [1,2,3,5,6,7,4,0]:
        x,y=point(i,t)
        power=1 if i==0 else 1-focus*(1-(.26+.74*smooth((t-8.3)/.9) if i==4 else .26))
        col=GOLD if i==0 else TEAL
        # Mark earlier positions at equal time intervals on the selected diameter.
        trace=window(t,2.1,8.9,.65) if i==0 else window(t,8.8,11.8,.55) if i==4 else 0
        if trace:
            for j in range(8,0,-1):
                px,py=point(i,t-j*.105)
                d.ellipse(box(px,py,18-j),outline=rgb(col)+(round(trace*(205-17*j)),),width=4)
        for j in range(14,0,-1):
            u,v=point(i,t-j*.018)
            dot(d,u,v,1+(14-j)*.54,rgb(col)+(int(124*(1-j/15)*power),))
        emphasis=window(t,1.9,9.4,.75) if i==0 else window(t,8.65,11.9,.7) if i==4 else 0
        if emphasis:place(im,glow(152,col),x,y,.72*emphasis)
        place(im,glow(82,col),x,y,.53*power)
        place(im,ball((37 if i==0 else 29)+round(16*emphasis),col),x,y,power)
        if i==0 and (t<9 or t>27):
            halo=1-smooth((t-8)/1) if t<9 else smooth((t-27)/1)
            d.ellipse(box(x,y,48+16*emphasis+7*m.sin(4*PI*t)),outline=(255,211,102,int(165*halo)),width=3)
    return titles(im,'orbit',t)

A=750/PI
RATIO=m.sqrt(PI**2+4)/PI
def position(q,bend):
    u=min(1,max(q,0))
    if bend:
        return round(141+A*(PI*u-m.sin(PI*u))),round(702+A*(1-m.cos(PI*u)))
    return round(141+750*u*u),round(523+2*A*u*u)

@lru_cache(1)
def board():
    im=background(False).copy()
    d=ImageDraw.Draw(im,'RGBA')
    for bend,col in enumerate([GREEN,RED]):
        p=[position(i/300,bend) for i in range(301)]
        for off,w,c in [(14,34,(40,18,4,32)),(0,33,INK),(0,24,'#fffdf5'),(0,12,(89,75,51,68))]:
            d.line([(x,y+off) for x,y in p],c,w,joint='curve')
        x,y=p[-1]
        d.line((x,y,x,y-118),INK,6)
        for i in range(5):
            for j in range(4):
                xx=x+i*13; yy=y-118+j*13
                d.rectangle((xx,yy,xx+13,yy+13),INK if (i+j)%2 else 'white')
        for i in range(1,10):
            dot(d,*p[round(300*m.sqrt(i/10))],4,col)
    return im

def race(t):
    im=board().copy(); d=ImageDraw.Draw(im,'RGBA')
    if t<7.5:q=t/6
    elif t<9:q=1.25*(1-smooth((t-7.5)/1.5))
    elif t<24:q=(t-9)/12.5
    else:q=1.2*max(0,min(1,(30-t)/3.2))
    for bend,col in enumerate([GREEN,RED]):
        u=q if bend else q/RATIO
        x,y=position(u,bend)
        path=[position(i*min(u,1)/165,bend) for i in range(166)]
        d.line(path,col,12,joint='curve')
        for j in range(1,5):
            a,b=position((u-.027*j),bend)
            dot(d,a,b,22-3*j,rgb(col)+(46,))
        if u>=1:
            r=57+(t*1.7%1)*31
            d.ellipse(box(x,y,r),outline=rgb(col)+(int(200*(89-r)/32),),width=6)
        # Two equal-length flow indicators compare arrival speeds, not positions.
        if 23.85<t<27.55:
            alpha=window(t,23.85,27.55,.4)
            yy=1134+61*bend
            d.line((134,yy,365,yy),rgb(col)+(int(94*alpha),),6)
            for j in range(4):
                f=((t-23.85)*.68+j*.25)%1
                xx=135+230*f
                d.line([(xx-17,yy-17),(xx,yy),(xx-17,yy+17)],rgb(col)+(int(255*alpha*m.sin(f*PI)),),10)
        if 11.8<t<18:
            k=window(t,11.8,18,.55)
            dx,dy=(0,165) if bend else (140,89)
            a,b=position(0,bend)
            d.line((a+66,b-12,a+66+k*dx,b-12+k*dy),rgb(col)+(185,),7)
            dot(d,a+66+k*dx,b-12+k*dy,9,col)
        place(im,glow(74,'#702803'),x+8,y+25,.42)
        place(im,ball(44,col),x,y)
    # Follow the release and zoom in on the finish. Keep the gauge screen-fixed.
    start=max(.58*window(t,-.45,3.3,1.65),window(t,8.45,16.8,2.6),.58*window(t,27.15,30.45,1.65))
    finish=max(window(t,5.65,8.45,1.43),window(t,16.8,24.7,3.95))
    # Follow the finish while the equal-speed indicators are visible.
    finish=max(finish,.18*window(t,23.8,27.1,1.65))
    scale=1+.64*start+.38*finish
    if scale>1:
        anchor=116 if start>finish else 950
        offset=52*start*m.cos(1.55*(t-10.4)) if 7<t<17 else 0
        cy=522+offset if start>finish else 1170
        bounds=(anchor-anchor/scale,cy+(400-cy)/scale,anchor+(1080-anchor)/scale,cy+(1310-cy)/scale)
        panel=im.resize((1080,910),Image.Resampling.BILINEAR,box=bounds)
        mask=Image.new('L',(1080,910),255)
        md=ImageDraw.Draw(mask)
        for i in range(40):
            for h in (i,909-i):md.line((0,h,1080,h),round(255*i/40))
        im.paste(panel,(0,400),mask)
    for bend,col in enumerate([GREEN,RED]):
        u=q if bend else q/RATIO
        # Speed for frictionless point masses, normalised by final speed.
        v=m.sin(PI*min(1,u)/2) if bend else min(u,1)
        yy=529+58*bend
        d.rounded_rectangle((610,yy-13,887,yy+13),13,(40,20,13,28))
        d.rounded_rectangle((610,yy-13,636+251*v,yy+13),13,col)
        dot(d,623+251*v,yy,6,'white')
    text(im,'السرعة',749,467,40,INK)
    return titles(im,'race',t)
