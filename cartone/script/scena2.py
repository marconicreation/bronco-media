# Prova 2 cartone 2D di Bronco: più inquadrature (largo, mezzo busto, primo piano, primissimo, inserti scontrino),
# braccia davanti quando si alzano, ritmo più svelto. uso: python3 scena2.py CARTELLA_FOTOGRAMMI
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tempi2 import FINE, BATTUTE, INQ
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
B = '/mnt/project-files/cartone/bronco/'; P = B + 'pezzi/'; V = '/tmp/claude-0/voci2/'
S = 1.5; W, H = int(1080*S), int(1920*S); FPS = 24
T0 = {n: t for n, t, _ in BATTUTE}
bg = Image.open(B + 'bar.png').convert('RGBA').resize((W, H), Image.LANCZOS)
m = np.zeros((H, W), np.uint8)
for x in range(W):
    ye = int((1251 + 8 * ((x / S - 540) / 540) ** 2) * S); m[ye:, x] = 255
banc = bg.copy(); banc.putalpha(Image.fromarray(m))
def carica(n, k): im = Image.open(P + n); return im.resize((int(im.width*k), int(im.height*k)), Image.LANCZOS)
KT = 1.24*S; KB = 1.0*S
teste = {i: carica(f'testa_{i:02d}.png', KT) for i in range(1, 13)}
busto = carica('parte_06.png', KB); braccioD = carica('parte_02.png', KB*0.62); braccioS = carica('parte_03.png', KB*0.62)
# scontrini disegnati a cartone (alta risoluzione)
def scontrino(righe, totale):
    w, h = 760, 1180; im = Image.new('RGBA', (w + 40, h + 40)); d = ImageDraw.Draw(im)
    pts = [(20, 20), (w + 20, 20)] + [(w + 20 - i * 40, h + 20 - (0 if i % 2 else 30)) for i in range(0, w // 40 + 1)]
    d.polygon(pts, fill=(252, 249, 240), outline=(0, 0, 0), width=10)
    mono = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
    f1, f2, f3 = ImageFont.truetype(mono, 74), ImageFont.truetype(mono, 54), ImageFont.truetype(mono, 110)
    d.text((w/2 + 20, 120), 'BAR BRONCO', font=f1, fill='black', anchor='mm'); d.line((70, 200, w - 30, 200), fill='black', width=5)
    y = 290
    for a, b, col in righe:
        d.text((70, y), a, font=f2, fill=col, anchor='lm'); d.text((w - 30, y), b, font=f2, fill=col, anchor='rm'); y += 95
    d.line((70, 780, w - 30, 780), fill='black', width=5)
    d.text((w/2 + 20, 900), totale, font=f3, fill='black', anchor='mm')
    return im.rotate(-7, Image.BICUBIC, expand=True)
SC1 = scontrino([("CAFFE'", '1,40', 'black'), ('ZUCCHERO x3', '0,60', 'black')], 'TOT 2,00')
SC2 = scontrino([("CAFFE'", '1,40', 'black'), ('ZUCCHERO x3', '0,60', 'black'), ('SCONTO', '+1,00', (190, 20, 20)), ('TRA COLLEGHI', '', (190, 20, 20))], 'TOT 3,00')
RHUB = {'A': 1, 'B': 2, 'C': 3, 'D': 4, 'E': 5, 'F': 6, 'G': 7, 'H': 8, 'X': 9}
PARLA = []
for n in ['2_bronco', '4_bronco', '7_bronco', '9_bronco', '8_tango']:
    for c in json.load(open(V + n + '.json'))['mouthCues']: PARLA.append((T0[n] + c['start'], T0[n] + c['end'], RHUB[c['value']]))
ESPR = [(6.25, 7.75, 12), (11.0, 11.9, 5), (11.9, 14.3, 11), (15.85, 17.0, 9), (18.45, 19.85, 11)]
GESTI = [(2.3, 4.3, 'D', 150), (7.8, 9.5, 'D', 160), (14.6, 15.8, 'S', 155), (17.15, 18.4, 'D', 150), (19.85, 21.6, 'E', 160)]
FRAME = {'WIDE': (1.0, 540, 960), 'MED': (1.22, 540, 860), 'CU': (1.42, 540, 720), 'ECU': (1.5, 540, 690),
         'INS1': (1.42, 540, 1180), 'INS2': (1.42, 540, 1180)}
COLPI = [0.05, 14.35]  # scossoni di camera
def inq(t):
    k = INQ[0]
    for x in INQ:
        if x[0] <= t: k = x
    return k
def liscio(t, a, b, ramp=0.25):
    if t < a or t > b: return 0.0
    u = min(1, (t - a) / ramp, (b - t) / ramp); return 0.5 - 0.5 * math.cos(math.pi * max(0, u))
def testa_al(t):
    for a, b, v in PARLA:
        if a <= t < b: return v, True
    for a, b, v in ESPR:
        if a <= t < b: return v, False
    if (t % 2.9) < 0.13: return 10, False
    return 9, False
def incolla(c, im, cx, cy, ang=0, piv=None):
    if piv is None: piv = (im.width / 2, im.height / 2)
    if ang:
        pad = int(math.hypot(im.width, im.height))
        big = Image.new('RGBA', (2*pad, 2*pad)); big.paste(im, (int(pad - piv[0]), int(pad - piv[1])))
        big = big.rotate(ang, Image.BICUBIC); c.alpha_composite(big, (int(cx - pad), int(cy - pad)))
    else: c.alpha_composite(im, (int(cx - piv[0]), int(cy - piv[1])))
for fr in range(int(FINE * FPS) + 1):
    t = fr / FPS; t_inq, tipo = inq(t)
    c = bg.copy()
    resp = math.sin(t * 2 * math.pi / 3.2)
    v, parla = testa_al(t); ride = v == 11 and not parla
    by = 850*S + resp * 4*S + (math.sin(t * 22) * 7*S if ride else 0) + (math.sin(t * 9) * 5*S if parla else 0)
    bx = 540*S + (math.sin(t * 4.1) * 6*S if parla else 0)
    davanti = []
    for lato, im, sx in (('D', braccioD, -1), ('S', braccioS, 1)):
        ang = 0
        for a, b, q, amax in GESTI:
            if q == lato or q == 'E': ang = max(ang, amax * liscio(t, a, b, 0.18))
        if ang > 20: ang += math.sin(t * 9 + sx) * 9
        piv = (im.width * (0.62 if sx < 0 else 0.38), im.height * 0.06)
        arg = (im, bx + sx * 270*S, by + 120*S, sx * (ang + 6), piv)
        (davanti.append(arg) if ang > 20 else incolla(c, *arg))
    incolla(c, busto, bx, by, 0, (busto.width / 2, 0))
    for arg in davanti: incolla(c, *arg)  # braccia alzate DAVANTI: niente buco della spalla
    th = teste[v]
    tilt = (math.sin(t * 7.3) * 4.5 if parla else math.sin(t * 1.3) * 1.5) + (math.sin(t * 25) * 5 if ride else 0)
    nod = (abs(math.sin(t * 9)) * 10*S if parla else 0)
    incolla(c, th, bx, by + 80*S + nod, tilt, (th.width / 2, th.height * 0.95))
    c.alpha_composite(banc)
    if tipo in ('INS1', 'INS2'):
        sc = SC1 if tipo == 'INS1' else SC2; u = min(1, (t - t_inq) / 0.12); k = (1.5 - 0.5 * u) * 0.95
        s2 = sc.resize((int(sc.width * k), int(sc.height * k)), Image.LANCZOS)
        c.alpha_composite(s2, (int(540*S - s2.width / 2), int(1160*S - s2.height / 2)))
    z, fx, fy = FRAME[tipo]
    if tipo == 'ECU': z = 1.3 + 0.2 * min(1, (t - t_inq) / 0.1)  # piccolo scatto in avanti
    sh = 0
    for tc in COLPI:
        if 0 <= t - tc < 0.3: sh = (1 - (t - tc) / 0.3) * 14*S
    cw, ch = W / z, H / z
    x0 = max(0, min(W - cw, fx*S - cw / 2 + math.sin(t * 90) * sh)); y0 = max(0, min(H - ch, fy*S - ch / 2 + math.cos(t * 77) * sh))
    c.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).convert('RGB').resize((1080, 1920), Image.LANCZOS).save(f'{OUT}/f{fr+1:04d}.jpg', quality=92)
    if fr % 120 == 0: print(fr, flush=True)
print('fatto')
