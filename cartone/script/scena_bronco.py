# Prova cartone 2D: Bronco a pezzi al bancone, bocca da Rhubarb Lip Sync, "Lo sconto al collega" (Geremia fuori campo)
# uso: python3 scena_bronco.py CARTELLA_FOTOGRAMMI
import sys, os, json, math, random
from PIL import Image
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
B = '/mnt/project-files/cartone/bronco/'; P = B + 'pezzi/'; RH = '/tmp/claude-0/rh/'
S = 1.5; W, H = int(1080*S), int(1920*S); FPS = 24; FINE = 29.4
bg = Image.open(B + 'bar.png').convert('RGBA').resize((W, H), Image.LANCZOS)
# bancone in primo piano: tutto quello sotto il bordo del piano
import numpy as np
m = np.zeros((H, W), np.uint8)
for x in range(W):
    ye = int((1251 + 8 * ((x / S - 540) / 540) ** 2) * S); m[ye:, x] = 255
banc = bg.copy(); banc.putalpha(Image.fromarray(m))
def carica(n, k): im = Image.open(P + n); return im.resize((int(im.width*k), int(im.height*k)), Image.LANCZOS)
KT = 1.24*S; KB = 1.0*S
teste = {i: carica(f'testa_{i:02d}.png', KT) for i in range(1, 13)}
busto = carica('parte_06.png', KB); braccioD = carica('parte_02.png', KB*0.62); braccioS = carica('parte_03.png', KB*0.62)
RHUB = {'A': 1, 'B': 2, 'C': 3, 'D': 4, 'E': 5, 'F': 6, 'G': 7, 'H': 8, 'X': 9}
def cues(n, t0):
    d = json.load(open(RH + n + '.json')); return [(t0 + c['start'], t0 + c['end'], RHUB[c['value']]) for c in d['mouthCues']]
PARLA = []
for n, t0 in [('2_bronco', 2.55), ('4_bronco', 9.55), ('7_bronco', 21.4), ('9_bronco', 24.4), ('8_tango', 27.6)]: PARLA += cues(n, t0)
# espressioni quando ascolta (inizio, fine, testa)
ESPR = [(7.6, 9.5, 12), (13.4, 15.5, 5), (15.5, 21.2, 11), (22.9, 24.3, 9), (26.0, 27.5, 11)]
# gesti delle braccia: (inizio, fine, quale, angolo max in gradi)
GESTI = [(3.2, 5.2, 'D', 150), (9.7, 11.6, 'D', 160), (21.6, 23.0, 'S', 155), (24.6, 26.2, 'D', 150), (27.6, 29.4, 'E', 160)]
# zoom: (inizio, fine, scala)
ZOOM = [(12.9, 15.5, 1.22), (24.4, 26.0, 1.15)]
def liscio(t, a, b, ramp=0.25):
    if t < a or t > b: return 0.0
    u = min(1, (t - a) / ramp, (b - t) / ramp); return 0.5 - 0.5 * math.cos(math.pi * max(0, u))
def testa_al(t):
    for a, b, v in PARLA:
        if a <= t < b: return v, True
    for a, b, v in ESPR:
        if a <= t < b: return v, False
    if (t % 3.7) < 0.13: return 10, False  # batte le palpebre
    return 9, False
def incolla(c, im, cx, cy, ang=0, piv=None):
    # piv = punto (in coordinate dell'immagine) che va in (cx, cy) e attorno a cui ruota
    if piv is None: piv = (im.width / 2, im.height / 2)
    if ang:
        pad = int(math.hypot(im.width, im.height))
        big = Image.new('RGBA', (2*pad, 2*pad)); big.paste(im, (int(pad - piv[0]), int(pad - piv[1])))
        big = big.rotate(ang, Image.BICUBIC); c.alpha_composite(big, (int(cx - pad), int(cy - pad)))
    else: c.alpha_composite(im, (int(cx - piv[0]), int(cy - piv[1])))
rnd = random.Random(7)
for fr in range(int(FINE * FPS) + 1):
    t = fr / FPS
    c = bg.copy()
    resp = math.sin(t * 2 * math.pi / 3.2)  # respiro
    v, parla = testa_al(t)
    ride = v == 11 and not parla
    by = 850*S + resp * 4*S + (math.sin(t * 22) * 6*S if ride else 0)
    bx = 540*S
    # braccia: a riposo dietro al busto, alzate davanti; perno sulla spalla
    davanti = []
    for lato, im, sx in (('D', braccioD, -1), ('S', braccioS, 1)):
        ang = 0
        for a, b, q, amax in GESTI:
            if q == lato or q == 'E': ang = max(ang, amax * liscio(t, a, b, 0.3))
        ang += math.sin(t * 6 + sx) * 6 * liscio(t, 0, 99) if ang > 20 else 0
        piv = (im.width * (0.62 if sx < 0 else 0.38), im.height * 0.06)
        arg = (im, bx + sx * 270*S, by + 120*S, sx * (ang + 6), piv)
        if False: davanti.append(arg)
        else: incolla(c, *arg)
    incolla(c, busto, bx, by, 0, (busto.width / 2, 0))
    for arg in davanti: incolla(c, *arg)
    # testa: perno sul collo, inclinazione con la voce
    th = teste[v]
    tilt = (math.sin(t * 7.3) * 3.5 if parla else math.sin(t * 1.3) * 1.5) + (math.sin(t * 25) * 4 if ride else 0)
    nod = (abs(math.sin(t * 9)) * 8*S if parla else 0)
    incolla(c, th, bx, by + 80*S + nod, tilt, (th.width / 2, th.height * 0.95))
    c.alpha_composite(banc)
    # zoom senza superare la risoluzione (S = 1.5 di margine)
    z = 1.0 + 0.04 * t / FINE
    for a, b, s in ZOOM: z = max(z, 1 + (s - 1) * liscio(t, a, b, 0.12))
    cw, ch = W / z / S * S, H / z
    fx, fy = W / 2, 1000*S
    x0 = max(0, min(W - cw, fx - cw / 2)); y0 = max(0, min(H - ch, fy - ch * 0.48))
    c.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).convert('RGB').resize((1080, 1920), Image.LANCZOS).save(f'{OUT}/f{fr+1:04d}.jpg', quality=92)
    if fr % 120 == 0: print(fr, flush=True)
print('fatto')
