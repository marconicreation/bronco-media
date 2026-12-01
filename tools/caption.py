#!/usr/bin/env python3
"""Fumetto per Bronco. Uso:
python3 tools/caption.py IN.jpg OUT.jpg "Testo battuta" --hl parola1,parola2 --pos top|bottom|left|right --shape pill|rect --color 0..4 --tx 0.5 --lines 2
shape: oval (default, fumetto ovale) | pill | rect. pos: top (default) o bottom. tx = posizione orizzontale della codina (0..1), puntala verso il corpo/guancia di Bronco, MAI sul muso.
Dopo il render CONTROLLA l'immagine: muso (occhi, naso, bocca) deve restare libero. Se coperto: cambia pos/tx/lines/shape."""
import argparse,os
from PIL import Image,ImageDraw,ImageFont
_R=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..")
# FONT DEI FUMETTI (Robi 1/12): Luckiest Guy (in fonts/ del repo); riserve Pricedown e Bangers
FONT=next(f for f in [os.path.join(_R,"fonts","LuckiestGuy-Regular.ttf"),"/mnt/project-files/fonts/LuckiestGuy-Regular.ttf","/mnt/project-files/fonts/Pricedown_Bl.otf",os.path.join(_R,"fonts","Pricedown_Bl.otf"),os.path.join(_R,"fonts","Pricedown Bl.otf"),os.path.join(_R,"Bangers-Regular.ttf")] if os.path.exists(f))
COLS=[(255,224,64),(120,220,255),(255,150,200),(160,235,120),(255,170,90)]
K=(20,20,20);RED=(214,40,57)
def wrap(d,t,f,w):
    out=[];cur=""
    for wd in t.split():
        c=(cur+" "+wd).strip()
        if d.textlength(c,font=f)<=w:cur=c
        else:out.append(cur);cur=wd
    out.append(cur);return out
def main():
    a=argparse.ArgumentParser();a.add_argument("src");a.add_argument("dst");a.add_argument("text")
    a.add_argument("--to",default="",help="punto indicato dalla codina, es 0.45,0.30 (frazioni di larghezza,altezza): ORECCHIO/guancia/bordo della testa di Bronco, vicino alla bocca ma MAI sul muso");a.add_argument("--thought",action="store_true",help="fumetto pensiero con pallini invece della codina");a.add_argument("--hl",default="");a.add_argument("--pos",default="top");a.add_argument("--shape",default="oval")
    a.add_argument("--color",type=int,default=0);a.add_argument("--tx",type=float,default=0.5);a.add_argument("--lines",type=int,default=2)
    a.add_argument("--y",type=float,default=0.08,help="per pos left/right: altezza del fumetto (0..1)");a.add_argument("--width",type=float,default=0.9,help="larghezza fumetto come frazione (0.4-0.95); stretto+lines 3-4 = fumetto verticale")
    o=a.parse_args()
    im=Image.open(o.src).convert("RGB");W,H=im.size;d=ImageDraw.Draw(im)
    bw=int(W*o.width);x0=(W-bw)//2;x1=x0+bw
    size=100 if o.shape!='oval' else 58
    while True:
        f=ImageFont.truetype(FONT,size);lines=wrap(d,o.text,f,bw-110)
        if len(lines)<=o.lines:break
        size-=4
    lh=int(size*1.06);h=lh*len(lines)+56
    oval=o.shape=="oval"
    if oval:
        tw=max(d.textlength(l,font=f) for l in lines)
        bw=int(min(W*0.95,tw*1.3+40));x0=(W-bw)//2;x1=x0+bw
        th=h;h=int(th*1.25)
    side=o.pos in("left","right")
    if side:
        bw=int(W*min(o.width,0.5));size=58
        while True:
            f=ImageFont.truetype(FONT,size);lines=wrap(d,o.text,f,int(bw*0.72))
            if len(lines)<=max(o.lines,4):break
            size-=3
        lh=int(size*1.06);th=lh*len(lines);h=int(th*1.45);oval=True
        x0=30 if o.pos=="left" else W-30-bw;x1=x0+bw
    y0=int(H*o.y) if side else (4 if oval else 40) if o.pos=="top" else H-40-h-110
    y1=y0+h;tx=(x0+x1)//2 if side else int(W*o.tx);fill=COLS[o.color%5]
    r=min(h//2,90) if o.shape=="pill" else 55
    hl=[k.strip().lower() for k in o.hl.split(",") if k.strip()]
    cx,cy=(x0+x1)/2,(y0+y1)/2;ax,by_=(x1-x0)/2,(y1-y0)/2
    if o.to:
        px,py=[float(v) for v in o.to.split(",")];px*=W;py*=H
    else:
        px,py=(tx,y1+55) if o.pos=="top" else (tx,y0-110) if o.pos=="bottom" else (W/2,cy+120)
    import math
    dx,dy=px-cx,py-cy;L=math.hypot(dx,dy) or 1;ux,uy=dx/L,dy/L
    if oval: t=1/math.sqrt((dx/ax)**2+(dy/by_)**2)
    else: t=min(ax/abs(dx) if dx else 1e9,by_/abs(dy) if dy else 1e9)
    ex,ey=cx+dx*t,cy+dy*t   # punto sul bordo
    nx,ny=-uy,ux
    def box(off,col):
        if oval: d.ellipse([x0+off,y0+off,x1+off,y1+off],fill=col,outline=K,width=10)
        else: d.rounded_rectangle([x0+off,y0+off,x1+off,y1+off],radius=r,fill=col,outline=K,width=10)
    def tail(off,col,out=True):
        w=58
        b1=(ex-ux*20+nx*w+off,ey-uy*20+ny*w+off);b2=(ex-ux*20-nx*w+off,ey-uy*20-ny*w+off);tip=(px+off,py+off)
        d.polygon([b1,b2,tip],fill=col,outline=K if out else None)
    def thought(off,col):
        for f_,rad in ((0.22,30),(0.55,21),(0.85,13)):
            qx=ex+(px-ex)*f_+off;qy=ey+(py-ey)*f_+off
            d.ellipse([qx-rad,qy-rad,qx+rad,qy+rad],fill=col,outline=K,width=7)
    for off,col in ((12,K),(0,fill)):
        if o.thought: thought(off,col);box(off,col)
        else: tail(off,col);box(off,col)
    if not o.thought:
        w=44;b1=(ex-ux*26+nx*w,ey-uy*26+ny*w);b2=(ex-ux*26-nx*w,ey-uy*26-ny*w)
        d.polygon([b1,b2,(ex+ux*18-nx*w*0.5,ey+uy*18-ny*w*0.5),(ex+ux*18+nx*w*0.5,ey+uy*18+ny*w*0.5)],fill=fill)
    y=y0+28+((h-th)//2-14 if oval else 0)
    for ln in lines:
        w=d.textlength(ln,font=f);x=(x0+x1-w)/2
        for wd in ln.split(" "):
            c=RED if any(k in wd.lower() for k in hl) else K
            d.text((x,y),wd,font=f,fill=c);x+=d.textlength(wd+" ",font=f)
        y+=lh
    im.save(o.dst,quality=92)
main()
