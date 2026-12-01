# Estrae i pezzi di Bronco dai fogli su fondo verde (chroma key) -> PNG trasparenti
import numpy as np, sys, os
from PIL import Image
from scipy import ndimage
D='/mnt/project-files/cartone/bronco/'; os.makedirs(D+'pezzi',exist_ok=True)
def chiave(path):
    a=np.asarray(Image.open(path).convert('RGB')).astype(float); r,g,b=a[...,0],a[...,1],a[...,2]
    verde=(g-np.maximum(r,b))  # quanto è verde
    alpha=np.clip(1-(verde-25)/40,0,1)  # verde forte -> trasparente
    # togli lo sbordo verde sui bordi
    sp=np.minimum(g,np.maximum(r,b)); a2=a.copy(); a2[...,1]=np.where(verde>0,sp,g)
    return a2,alpha
def ritaglia(a,alpha,minarea=4000):
    lab,n=ndimage.label(alpha>0.5); out=[]
    for i,sl in enumerate(ndimage.find_objects(lab)):
        area=(lab[sl]==i+1).sum()
        if area<minarea: continue
        y0,y1,x0,x1=sl[0].start,sl[0].stop,sl[1].start,sl[1].stop
        m=ndimage.binary_dilation(lab==i+1,iterations=3)[y0:y1,x0:x1]
        al=(alpha[y0:y1,x0:x1]*m*255).astype(np.uint8)
        rgba=np.dstack([a[y0:y1,x0:x1].astype(np.uint8),al])
        out.append(((y0,x0,y1,x1),Image.fromarray(rgba,'RGBA')))
    return out
a,al=chiave(D+'teste.png'); pz=ritaglia(a,al)
pz.sort(key=lambda t:(round(t[0][0]/400),t[0][1]))
for k,(bb,im) in enumerate(pz): im.save(D+f'pezzi/testa_{k+1:02d}.png'); print('testa',k+1,bb,im.size)
a,al=chiave(D+'pezzi.png'); pz=ritaglia(a,al)
for k,(bb,im) in enumerate(pz): im.save(D+f'pezzi/parte_{k+1:02d}.png'); print('parte',k+1,bb,im.size)
