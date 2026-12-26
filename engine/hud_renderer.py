"""HUD SVG -> transparent PNG via cairosvg, anchored to each shot's mask bbox.
No <text> glyphs anywhere (Gemini batch4 tomato Sev0 glyph box): +/- are drawn SVG shapes."""
import math, os
import numpy as np
from PIL import Image
import cairosvg

W,H=1080,1920
def _plus(p,x,y,s,color,op=0.9):
    p.append(f'<path d="M {x-s} {y} H {x+s} M {x} {y-s} V {y+s}" stroke="{color}" stroke-width="16" stroke-linecap="round" opacity="{op}"/>')
def _minus(p,x,y,s,color,op=0.9):
    p.append(f'<path d="M {x-s} {y} H {x+s}" stroke="{color}" stroke-width="16" stroke-linecap="round" opacity="{op}"/>')
def _arrow(p,sx,sy,ex,ey,color,op=0.9,width=10):
    ang=math.atan2(ey-sy,ex-sx); hl=42
    p.append(f'<line x1="{sx}" y1="{sy}" x2="{ex}" y2="{ey}" stroke="{color}" stroke-width="{width}" opacity="{op}" stroke-linecap="round"/>')
    for da in (2.65,-2.65):
        p.append(f'<line x1="{ex}" y1="{ey}" x2="{ex+hl*math.cos(ang+da)}" y2="{ey+hl*math.sin(ang+da)}" stroke="{color}" stroke-width="{width}" opacity="{op}" stroke-linecap="round"/>')

def hud_svg(kind,state,bbox,cent):
    x0,y0,x1,y1=bbox; cx,cy=cent; rx=(x1-x0)/2; ry=max(40,(y1-y0)/2)
    adv=state*30; op=0.14+0.05*(state%3)
    p=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
       '<defs><radialGradient id="hot" cx="50%" cy="50%" r="50%">'
       '<stop offset="0%" stop-color="#ff7a1a" stop-opacity="0.9"/>'
       '<stop offset="70%" stop-color="#ff4d00" stop-opacity="0.5"/>'
       '<stop offset="100%" stop-color="#ff4d00" stop-opacity="0"/></radialGradient></defs>']
    if kind in ("thermal","rim","probe","vortex","counter","stir_steam"):
        p.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx*0.92}" ry="{ry*0.85}" fill="url(#hot)" opacity="{op}"/>')
    if kind in ("thermal","rim"):
        p.append(f'<path d="M {x0+10} {y0+ry*0.35} A {rx} {ry*0.55} 0 0 1 {x1-10} {y0+ry*0.35}" fill="none" stroke="#35b6ff" stroke-width="8" opacity="{0.45+0.12*(state%3)}" stroke-linecap="round"/>')
    if kind in ("waves_through","waves_absorb"):
        for frac in (0.42,0.62,0.82):  # arrows lowered (Gemini batch4 microwave)
            yy=max(160,y0+(y1-y0)*frac); sx=max(30,x0-rx*0.55)+adv*0.6
            ex=(x1+rx*0.35) if kind=="waves_through" else (cx+rx*0.25)
            pts=" ".join(f"{x},{yy+22*math.sin((x-sx)/65)}" for x in range(int(sx),int(ex),26))
            p.append(f'<polyline points="{pts}" fill="none" stroke="#37e0ff" stroke-width="9" opacity="0.8" stroke-linecap="round"/>')
            p.append(f'<path d="M {ex} {yy} l -34 -20 l 0 40 z" fill="#37e0ff" opacity="0.9"/>')
        if kind=="waves_absorb":
            for r in (60,110,160):
                p.append(f'<circle cx="{cx}" cy="{cy}" r="{r+state*8}" fill="none" stroke="#ffb03a" stroke-width="7" opacity="{0.65-0.1*(state%3)}"/>')
    if kind=="field":  # drawn +/- shapes only, no text glyphs
        sgn=1 if state%2==0 else -1
        for yy in (max(220,y0-420),max(340,y0-260)):
            a,b=(140,W-140) if sgn>0 else (W-140,140)
            _arrow(p,a,yy,b,yy,"#37e0ff",0.65,8)
        (_plus if sgn>0 else _minus)(p,150,max(200,y0-500),34,"#37e0ff")
        (_minus if sgn>0 else _plus)(p,W-150,max(200,y0-500),34,"#ffd23e")
    if kind=="jostle":
        for i in range(4):
            hx=x0+rx*0.4+i*rx*0.42; hy=max(220,y0-160-((i+state)%3)*70)
            p.append(f'<circle cx="{hx}" cy="{hy}" r="{46+((i+state)%3)*14}" fill="url(#hot)" opacity="0.55"/>')
    if kind=="conduction":  # arrows lowered (Gemini batch4 microwave)
        yy=max(160,y0+(y1-y0)*0.58)
        for sgn in (-1,1):
            sx=cx+sgn*rx*0.25; ex=cx+sgn*(rx*0.95)
            for dy,op2 in ((0,0.9),(90,0.6)):
                _arrow(p,sx,yy+dy,ex,yy+dy,"#ffb03a",op2,10)
    if kind=="conduction_left":  # heat UP only, single arrow per column (Gemini 2026-12-26: no bidirectional/down arrows)
        for i,fx in enumerate((0.16,0.30,0.44)):
            x=W*fx; yb=min(H-420,y1+60); yt=max(240,y0-40)
            off=(state*46+i*70)%160
            _arrow(p,x,yb-off*0.4,x,yt+off*0.2,"#ffb03a",0.95,11)
    if kind=="conduction_down":  # heat pulled DOWN into aluminum from skin/ice surface (touch phase, reversed vs feeding phase)
        for i,fx in enumerate((0.16,0.30,0.44)):
            x=W*fx; yt=max(240,y0-40); yb=min(H-420,y1+60)
            off=(state*46+i*70)%160
            _arrow(p,x,yt+off*0.4,x,yb-off*0.2,"#ffb03a",0.95,11)
    if kind=="insulation":  # heat tries UP from wood, blocked at shield, never reaches ice (Gemini 2026-12-26: UP only)
        for i,fx in enumerate((0.62,0.76,0.90)):
            x=W*fx; yb=min(H-420,y1+60); ystop=max(420,y0+260)
            _arrow(p,x,yb,x,ystop+70,"#7fb7d9",0.55,9)
            p.append(f'<line x1="{x-52}" y1="{ystop}" x2="{x+52}" y2="{ystop}" stroke="#7fb7d9" stroke-width="12" opacity="0.85" stroke-linecap="round"/>')
    if kind=="water_pull":  # arrows from stream side toward balloon centroid (no contact implied)
        side=1 if cx<W/2 else -1
        for i,dy in enumerate((-260,0,260)):
            sx=cx+side*(rx+300); sy=cy+dy; ex=cx+side*(rx+70); ey=cy+dy*0.55
            off=(state*36+i*40)%110
            _arrow(p,sx-side*off*0.5,sy,ex-side*off*0.5,ey,"#37e0ff",0.9,10)
    if kind=="gas":  # ethylene gas concentration: rising soft dots, denser with state; no charges
        for i in range(10+state*3):
            gx=x0+((i*173+state*57)%max(60,int(x1-x0)))
            gy=y1-((i*211+state*83)%max(80,int(y1-y0+260)))
            r=13+(i%4)*7
            p.append(f'<circle cx="{gx}" cy="{gy}" r="{r}" fill="#ffd23e" opacity="{0.28+0.09*(i%4)}"/>')
        for r in (0.55,0.8,1.05):
            p.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx*r}" ry="{ry*r}" fill="none" stroke="#ffd23e" stroke-width="6" opacity="{0.34-0.07*r:.2f}"/>')
    if kind=="ripen":  # green -> red ripening arc, gas dots sparse
        p.append(f'<path d="M {cx-rx*0.8} {cy+ry*0.7} A {rx*0.85} {ry*0.85} 0 0 1 {cx+rx*0.8} {cy+ry*0.7}" fill="none" stroke="#8ee06a" stroke-width="14" opacity="0.55" stroke-linecap="round"/>')
        p.append(f'<path d="M {cx} {cy-ry*0.85} A {rx*0.85} {ry*0.85} 0 0 1 {cx+rx*0.8} {cy+ry*0.7}" fill="none" stroke="#ff4d3a" stroke-width="14" opacity="0.85" stroke-linecap="round"/>')
        for i in range(8+state*2):
            gx=x0+((i*197+state*61)%max(60,int(x1-x0))); gy=y1-((i*167+state*71)%max(80,int(y1-y0+200)))
            p.append(f'<circle cx="{gx}" cy="{gy}" r="{11+(i%3)*6}" fill="#ffd23e" opacity="0.35"/>')
    if kind in ("vortex","stir_steam","stir_swirl"):
        for k in range(3):
            ang=math.radians(state*24+k*120); r=rx*0.55
            ax,ay=cx+r*math.cos(ang),cy+r*0.72*math.sin(ang)
            tx,ty=-math.sin(ang),0.72*math.cos(ang)
            p.append(f'<path d="M {ax} {ay} l {tx*70} {ty*70}" fill="none" stroke="#ffd23e" stroke-width="9" opacity="0.9" stroke-linecap="round"/>')
            p.append(f'<circle cx="{ax+tx*70}" cy="{ay+ty*70}" r="13" fill="#ffd23e" opacity="0.95"/>')
    if kind in ("stir_steam","stir_swirl"):  # dense steam wisps rising from soup center
        for i,dx in enumerate((-150,0,150)):
            x=cx+dx; ph=state*0.9+i*2.1
            pts=" ".join(f"{x+44*math.sin(ph+t/95)},{cy-40-t}" for t in range(0,430,36))
            p.append(f'<polyline points="{pts}" fill="none" stroke="#eaf6ff" stroke-width="13" opacity="0.5" stroke-linecap="round"/>')

    if kind in ("crystal","crystal_cold"):  # honey crystallization lattice, no charge signs
        for i in range(14):
            gx=x0+((i*149+state*37)%max(60,int(x1-x0))); gy=max(150,y0+((i*197)%max(80,int(y1-y0))))
            r=16+(i%3)*9; pts=" ".join(f"{gx+r*math.cos(math.radians(60*k+state*8)):.0f},{gy+r*math.sin(math.radians(60*k+state*8)):.0f}" for k in range(6))
            col="#bfe9ff" if kind=="crystal_cold" else "#ffe9b0"
            p.append(f'<polygon points="{pts}" fill="none" stroke="{col}" stroke-width="6" opacity="0.75"/>')
    if kind in ("heat_bath","heat_warn"):  # warm-water bath waves rising, heat not charge
        col="#ff7a1a" if kind=="heat_warn" else "#ffb03a"
        for i,dx in enumerate((-220,0,220)):
            x=cx+dx; ph=state*0.9+i*2.1
            pts=" ".join(f"{x+40*math.sin(ph+t/90)},{min(H-460,y1)-t}" for t in range(0,460,38) if min(H-460,y1)-t>=140)
            p.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="12" opacity="0.65" stroke-linecap="round"/>')
        # heat_warn: orange waves only, NO red arrow (Gemini 2026-12-26 honey s08)
    if kind=="clear_honey":  # clear liquid pour stream + droplet
        x=cx; top=max(140,y0-320)
        pts=" ".join(f"{x+26*math.sin(state+t/80)},{top+t}" for t in range(0,max(60,int(cy-top)),34))
        p.append(f'<polyline points="{pts}" fill="none" stroke="#ffd23e" stroke-width="16" opacity="0.85" stroke-linecap="round"/>')
        p.append(f'<circle cx="{cx}" cy="{cy}" r="{44+state*7}" fill="none" stroke="#ffd23e" stroke-width="8" opacity="0.8"/>')
    if kind=="moisture_warn":  # water droplets + drawn X, no hexagons (Gemini 2026-12-26 honey moisture/fermentation)
        for i in range(6):
            gx=x0+((i*197+state*31)%max(60,int(x1-x0))); gy=max(210,y0-160+((i*149)%360))
            p.append(f'<path d="M {gx} {gy-44} Q {gx+34} {gy+18} {gx+30} {gy+42} A 32 32 0 1 1 {gx-30} {gy+42} Q {gx-34} {gy+18} {gx} {gy-44} z" fill="#37b6ff" opacity="0.55"/>')
        x,y=cx,max(210,y0-190); s=52
        p.append(f'<path d="M {x-s} {y-s} L {x+s} {y+s} M {x+s} {y-s} L {x-s} {y+s}" stroke="#ff4d3a" stroke-width="15" stroke-linecap="round" opacity="0.95"/>')
    if kind=="cold":  # fridge/freezer snowflakes drawn, top>=120
        for i in range(7):
            gx=x0+((i*173+state*43)%max(60,int(x1-x0))); gy=max(190,y0-240+((i*131)%420))
            for ang in (0,60,120):
                dx=34*math.cos(math.radians(ang)); dy=34*math.sin(math.radians(ang))
                p.append(f'<line x1="{gx-dx}" y1="{gy-dy}" x2="{gx+dx}" y2="{gy+dy}" stroke="#bfe9ff" stroke-width="7" opacity="0.8" stroke-linecap="round"/>')
    if kind=="toast_heat":  # toaster heat waves, top>=120
        for i,dx in enumerate((-180,0,180)):
            x=cx+dx; ph=state*0.9+i*2.0
            pts=" ".join(f"{x+36*math.sin(ph+t/85)},{max(150,y0-60)-t}" for t in range(0,380,36) if max(150,y0-60)-t>=140)
            if pts: p.append(f'<polyline points="{pts}" fill="none" stroke="#ff7a1a" stroke-width="12" opacity="0.7" stroke-linecap="round"/>')
    if kind=="mold_warn":  # mold dots + drawn X, top>=120
        for i in range(12):
            gx=x0+((i*167)%max(60,int(x1-x0))); gy=max(160,y0+((i*181)%max(80,int(y1-y0))))
            p.append(f'<circle cx="{gx}" cy="{gy}" r="{14+(i%4)*8}" fill="#7ee08a" opacity="0.55"/>')
        x,y=cx,max(190,y0-160); s=58
        p.append(f'<path d="M {x-s} {y-s} L {x+s} {y+s} M {x+s} {y-s} L {x-s} {y+s}" stroke="#ff4d3a" stroke-width="16" stroke-linecap="round" opacity="0.95"/>')
    if kind=="soft":  # soft crumb gentle arcs
        for r in (0.5,0.75,1.0):
            p.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx*r}" ry="{ry*r}" fill="none" stroke="#ffd9a0" stroke-width="7" opacity="{0.5-0.12*r:.2f}"/>')
    if kind=="tray_heat":  # real aluminum tray: heat wisps only, NO arc/ellipse (Gemini re-review)
        for i,dx in enumerate((-200,0,200)):
            x=cx+dx; ph=state*0.9+i*2.0
            pts=" ".join(f"{x+34*math.sin(ph+t/85)},{max(170,y0)-t}" for t in range(0,340,36) if max(170,y0)-t>=160)
            if pts: p.append(f'<polyline points="{pts}" fill="none" stroke="#ffb03a" stroke-width="11" opacity="0.7" stroke-linecap="round"/>')
    if kind=="probe":
        p.append(f'<circle cx="{cx}" cy="{cy}" r="{36+state*14}" fill="none" stroke="#ff7a1a" stroke-width="8" opacity="{0.95-0.13*state}"/>')
    p.append("</svg>"); return "".join(p)

def render_hud(kind,state,bbox,cent,out_png):
    svg=hud_svg(kind,state,bbox,cent)
    cairosvg.svg2png(bytestring=svg.encode(),write_to=out_png,output_width=W,output_height=H)
    return np.asarray(Image.open(out_png).convert("RGBA"))  # uint8: float32 cache was 33MB/HUD x84 = OOM
