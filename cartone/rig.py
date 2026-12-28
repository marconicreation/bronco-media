"""Rig dei pupazzi 2D (Bronco, Geremia, Bartolomeo): pezzi ritagliati + teste con bocche Rhubarb.
Coordinate a scala 1080x1920 moltiplicate per S (tela 1.5x per poter zoomare senza sgranare)."""
import math
from PIL import Image
import os
D = os.path.dirname(os.path.abspath(__file__)) + '/'
S = 1.5
# per ogni personaggio: file, larghezze in px (scala 1080) e punti di aggancio in frazioni del pezzo
CONF = {
 'BRONCO': dict(dir='bronco', busto='parte_06.png', bD='parte_02.png', bS='parte_03.png',
                w_busto=742, w_testa=653, k_braccio=0.62, collo=(0.5, 0.0), testa_piv=(0.5, 0.95), testa_dy=80,
                spalla=(0.14, 0.19), braccio_piv=(0.62, 0.06), flip_testa=False),
 'GEREMIA': dict(dir='geremia', busto='parte_02.png', bD='parte_01.png', bS='parte_03.png',
                w_busto=520, w_testa=440, k_braccio=0.78, collo=(0.5, 0.0), testa_piv=(0.5, 0.93), testa_dy=60,
                spalla=(0.17, 0.22), braccio_piv=(0.5, 0.05), flip_testa=False),
 'BARTOLOMEO': dict(dir='bartolomeo', busto='parte_02.png', bD='parte_03.png', bS='parte_01.png',
                w_busto=470, w_testa=440, k_braccio=0.66, collo=(0.47, 0.0), testa_piv=(0.62, 0.95), testa_dy=70,
                spalla=(0.12, 0.22), braccio_piv=(0.3, 0.05), flip_testa=False),
}
_cache = {}
def _carica(path, w=None, k=None):
    im = Image.open(path).convert('RGBA')
    k = k if k else w / im.width
    return im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
def pezzi(chi, scala=1.0):
    key = (chi, scala)
    if key in _cache: return _cache[key]
    c = CONF[chi]; p = D + c['dir'] + '/pezzi/'
    busto = _carica(p + c['busto'], c['w_busto'] * S * scala)
    kb = busto.width / Image.open(p + c['busto']).width
    teste = {i: _carica(p + f'testa_{i:02d}.png', c['w_testa'] * S * scala) for i in range(1, 13)}
    rawD, rawS = Image.open(p + c['bD']), Image.open(p + c['bS'])
    kbr = c['k_braccio'] * kb
    bD = rawD.convert('RGBA').resize((int(rawD.width * kbr), int(rawD.height * kbr)), Image.LANCZOS)
    bS = rawS.convert('RGBA').resize((int(rawS.width * kbr), int(rawS.height * kbr)), Image.LANCZOS)
    _cache[key] = (busto, teste, bD, bS)
    return _cache[key]
def incolla(c, im, cx, cy, ang=0, piv=None):
    if piv is None: piv = (im.width / 2, im.height / 2)
    if ang:
        pad = int(math.hypot(im.width, im.height))
        big = Image.new('RGBA', (2 * pad, 2 * pad)); big.paste(im, (int(pad - piv[0]), int(pad - piv[1])))
        big = big.rotate(ang, Image.BICUBIC); c.alpha_composite(big, (int(cx - pad), int(cy - pad)))
    else: c.alpha_composite(im, (int(cx - piv[0]), int(cy - piv[1])))
def disegna(c, chi, x, y, t, testa=9, parla=False, gesto=(0, 0), scala=1.0, ascolta=False, slancio=0.0):
    """x,y = centro alto del busto (scala 1080). gesto = (angolo braccio destro, angolo braccio sinistro) in gradi verso l'esterno.
    ascolta = un altro sta parlando (cenni lenti verso di lui); slancio = 0..1 nei primi istanti della battuta (si tira su e parte)."""
    cf = CONF[chi]; busto, teste, bD, bS = pezzi(chi, scala)
    ride = testa == 11 and not parla
    bx = x * S + (math.sin(t * 4.1) * 6 * S if parla else 0)
    by = y * S - slancio * 16 * S + math.sin(t * 2 * math.pi / 3.2) * 4 * S + (math.sin(t * 22) * 7 * S if ride else 0) + (math.sin(t * 9) * 5 * S if parla else 0)
    x0 = bx - busto.width * cf['collo'][0]
    davanti = []
    for sx, im, ang in ((-1, bD, gesto[0]), (1, bS, gesto[1])):
        if ang > 20: ang += math.sin(t * 9 + sx) * 9
        fx = cf['spalla'][0] if sx < 0 else 1 - cf['spalla'][0]
        px = cf['braccio_piv'][0] if sx < 0 else 1 - cf['braccio_piv'][0]
        arg = (im, x0 + busto.width * fx, by + busto.height * cf['spalla'][1], sx * (ang + 4), (im.width * px, im.height * cf['braccio_piv'][1]))
        (davanti.append(arg) if ang > 20 else incolla(c, *arg))
    incolla(c, busto, bx, by, 0, (busto.width * cf['collo'][0], 0))
    for a in davanti: incolla(c, *a)
    th = teste[testa]
    tilt = (math.sin(t * 7.3) * 4.5 if parla else (math.sin(t * 2.1 + x) * 4 if ascolta else math.sin(t * 1.3 + x) * 1.5)) + slancio * 6 + (math.sin(t * 25) * 5 if ride else 0)
    nod = abs(math.sin(t * 9)) * 10 * S if parla else (max(0, math.sin(t * 3.4 + x)) ** 3 * 9 * S if ascolta else 0)
    incolla(c, th, bx, by + cf['testa_dy'] * S * scala + nod, tilt, (th.width * cf['testa_piv'][0], th.height * cf['testa_piv'][1]))
