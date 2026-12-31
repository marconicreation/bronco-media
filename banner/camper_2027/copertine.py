# Copertine "Bronco MC - in camper" (FB 1640x624, YouTube 2560x1440). Solo immagini esistenti, niente crediti.
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import random
P='/mnt/project-files/format_decidete_voi/camper/partenze/'
FONT='/mnt/project-files/fonts/LuckiestGuy-Regular.ttf'
OUT='/mnt/project-files/banner/camper_2027/'
CARTA=(246,236,212)
def carta(W,H):
    im=Image.new('RGB',(W,H),CARTA); d=ImageDraw.Draw(im); random.seed(3)
    for y in range(0,H,14):           # retino a puntini stile fumetto
        for x in range((y//14%2)*7,W,14):
            d.ellipse((x-2,y-2,x+2,y+2),fill=(236,222,192))
    return im
def vignetta(nome,box,src_box,bordo=7):
    """ritaglia src_box dall'immagine e la mette (ridotta, mai ingrandita oltre ~1.05) in box"""
    im=Image.open(P+nome).convert('RGB').crop(src_box)
    w,h=box[2]-box[0],box[3]-box[1]
    im=im.resize((w,h),Image.LANCZOS)
    return im,(box[0],box[1]),bordo
def incolla(base,v):
    im,(x,y),b=v; base.paste(im,(x,y)); d=ImageDraw.Draw(base)
    d.rectangle((x-b,y-b,x+im.width+b-1,y+im.height+b-1),outline=(0,0,0),width=b)
def scritta(d,xy,t,size,fill=(255,255,255),stroke=None,anchor='mm'):
    f=ImageFont.truetype(FONT,size); s=stroke or max(4,size//9)
    d.text((xy[0]+size//18,xy[1]+size//14),t,font=f,fill=(0,0,0),anchor=anchor,stroke_width=s,stroke_fill=(0,0,0))
    d.text(xy,t,font=f,fill=fill,anchor=anchor,stroke_width=s,stroke_fill=(0,0,0))
def fit(src_w,src_h,w,h,cx,cy):
    """box sorgente con proporzioni w:h, largo il piu' possibile, centrato su cx,cy"""
    r=w/h; sw=min(src_w,int(src_h*r)); sh=int(sw/r)
    x=max(0,min(src_w-sw,cx-sw//2)); y=max(0,min(src_h-sh,cy-sh//2)); return (x,y,x+sw,y+sh)
GIALLO=(255,214,40)

# ---------- FACEBOOK 1640x624 (cellulare vede il centro ~1110 px) ----------
W,H=1640,624; fb=carta(W,H); g=14
L=(g,g,470,H-g); C=(484,g,1156,H-g); R=(1170,g,W-g,H-g)
def wh(b): return b[2]-b[0],b[3]-b[1]
incolla(fb,vignetta('esterno_bar.png',L,fit(768,1376,*wh(L),384,760)))
incolla(fb,vignetta('cabina.png',C,fit(768,1376,*wh(C),384,560)))
incolla(fb,vignetta('bivio.png',R,fit(768,1376,*wh(R),384,640)))
d=ImageDraw.Draw(fb)
scritta(d,(W//2,78),'BRONCO MC',104)
scritta(d,(W//2,H-62),"IN CAMPER PER L'ITALIA",62,fill=GIALLO)
fb.save(OUT+'copertina_facebook_camper.jpg',quality=95)
# anteprima cellulare (parte centrale che FB mostra sul telefono)
mw=int(H*640/360); fb.crop(((W-mw)//2,0,(W+mw)//2,H)).save(OUT+'anteprima_facebook_cellulare.jpg',quality=92)

# ---------- YOUTUBE 2560x1440 (zona sicura 1546x423 al centro) ----------
W,H=2560,1440; yt=carta(W,H); d=ImageDraw.Draw(yt)
sy0,sy1=(H-423)//2,(H+423)//2; sx0,sx1=(W-1546)//2,(W+1546)//2
# striscia a fumetto dentro la fascia visibile su computer e telefono
y0,y1=sy0+12,sy1-12
LB=(24,y0,480,y1); CB=(1280,y0,1990,y1); RB=(2010,y0,W-24,y1)
incolla(yt,vignetta('esterno_bar.png',LB,fit(768,1376,*wh(LB),384,760)))
incolla(yt,vignetta('cabina.png',CB,fit(768,1376,*wh(CB),384,500)))
incolla(yt,vignetta('bivio.png',RB,fit(768,1376,*wh(RB),384,560)))
d=ImageDraw.Draw(yt)
cx=(sx0+CB[0])//2+12
scritta(d,(cx,sy0+150),'BRONCO MC',140)
scritta(d,(cx,sy0+290),"IN CAMPER PER L'ITALIA",62,fill=GIALLO)
scritta(d,(W//2,sy0-150),'UNA NUOVA TAPPA OGNI GIORNO',70)
scritta(d,(W//2,sy1+150),"VOTA TU NEI COMMENTI!",70,fill=GIALLO)
yt.save(OUT+'copertina_youtube_camper.jpg',quality=95)
# anteprima con le zone sicure segnate
pr=yt.copy(); dp=ImageDraw.Draw(pr)
dp.rectangle((sx0,sy0,sx1,sy1),outline=(255,0,0),width=6)
dp.rectangle((0,sy0,W-1,sy1),outline=(0,120,255),width=6)
pr.resize((1280,720),Image.LANCZOS).save(OUT+'anteprima_youtube_zone.jpg',quality=90)
