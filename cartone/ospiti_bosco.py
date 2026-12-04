"""Ospiti dal "Bosco di Sandro": Torso, Stufo e lo strano Penta, i personaggi dei cartoni di Robi di 10 anni fa
("Le avventure di Torso e Stufo (e lo strano Penta)"). Disegnati da codice nello stile originale (forme piatte, colori pieni),
0 crediti. Ogni funzione disegna su una tela RGBA; x, y, r in pixel della tela.
bocca: 0 = chiusa, 1 = mezza, 2 = aperta. occhi: True aperti, False chiusi (battito)."""
import math
from PIL import Image, ImageDraw

MARRONE = (80, 59, 61); MARRONE_SCURO = (40, 26, 28)
GRIGIO = (178, 178, 178)
VERDE = (12, 60, 20); BORDO = (67, 3, 2)
NERO = (0, 0, 0); BIANCO = (255, 255, 255)

def _cerchio(d, x, y, r, fill, outline=None, w=0):
    d.ellipse((x - r, y - r, x + r, y + r), fill=fill, outline=outline, width=int(w))

def torso(c, x, y, r, t=0.0, bocca=0, occhi=True, verso=1):
    """Orso tondo visto di lato. (x, y) = centro della pancia, r = raggio della pancia. verso 1 = guarda a destra."""
    d = ImageDraw.Draw(c)
    dy = math.sin(t * 2.2) * r * 0.02
    for fx in (-0.62, 0.62):                                   # piedi
        _cerchio(d, x + fx * r, y + 0.92 * r, 0.24 * r, MARRONE)
    _cerchio(d, x, y + dy, r, MARRONE)                          # pancia
    _cerchio(d, x - 0.05 * r * verso, y + dy, 0.07 * r, MARRONE_SCURO)   # ombelico
    hx, hy, hr = x + 0.72 * r * verso, y - 0.78 * r + dy, 0.5 * r
    tilt = math.sin(t * 1.7) * 0.04 * r
    hx += tilt
    for ex in (-0.68, 0.68):                                    # orecchie
        _cerchio(d, hx + ex * hr, hy - 0.72 * hr, 0.24 * hr, MARRONE)
    _cerchio(d, hx, hy, hr, MARRONE)
    for ex in (-0.32, 0.32):                                    # occhi
        if occhi: _cerchio(d, hx + ex * hr, hy - 0.18 * hr, 0.1 * hr, MARRONE_SCURO)
        else: d.line((hx + ex * hr - 0.12 * hr, hy - 0.18 * hr, hx + ex * hr + 0.12 * hr, hy - 0.18 * hr), fill=MARRONE_SCURO, width=max(2, int(0.06 * hr)))
    _cerchio(d, hx, hy + 0.12 * hr, 0.1 * hr, MARRONE_SCURO)    # naso
    my = hy + 0.48 * hr                                         # bocca
    if bocca == 0: d.ellipse((hx - 0.3 * hr, my - 0.07 * hr, hx + 0.3 * hr, my + 0.07 * hr), fill=MARRONE_SCURO)
    elif bocca == 1: d.ellipse((hx - 0.34 * hr, my - 0.13 * hr, hx + 0.34 * hr, my + 0.13 * hr), fill=MARRONE_SCURO)
    else: d.ellipse((hx - 0.24 * hr, my - 0.26 * hr, hx + 0.24 * hr, my + 0.26 * hr), fill=(30, 18, 20))

def _ala(d, x, y, r, lato, battito):
    """Ala a nuvola: braccio curvo che sale verso l'esterno con un ricciolo in punta."""
    pts = []
    for i in range(21):
        u = i / 20
        px = x + lato * (0.55 * r + u * 1.75 * r)
        py = y - 0.25 * r - math.sin(u * math.pi * 0.9) * (0.55 + battito) * r * 0.8 + u * 0.1 * r
        pts.append((px, py))
    for i, (px, py) in enumerate(pts):
        w = 0.28 * r * (1 - 0.35 * i / 20)
        _cerchio(d, px, py, w, GRIGIO)
    ex, ey = pts[-1]
    _cerchio(d, ex + lato * 0.15 * r, ey + 0.05 * r, 0.24 * r, GRIGIO)    # ricciolo in punta
    _cerchio(d, x + lato * 0.8 * r, y - 0.05 * r, 0.33 * r, GRIGIO)       # attacco tondo dell'ala

def stufo(c, x, y, r, t=0.0, bocca=0, occhi=True, vola=True):
    """Uccello grigio tondo con ali a nuvola. (x, y) = centro del corpo, r = raggio."""
    d = ImageDraw.Draw(c)
    fl = math.sin(t * 7.5) * 0.18 if vola else 0.0
    y = y + (math.sin(t * 3.1) * 0.08 * r if vola else 0)
    for lato in (-1, 1): _ala(d, x, y, r, lato, fl)
    _cerchio(d, x, y, r, GRIGIO)
    for ex in (-0.33, 0.33):
        ox, oy = x + ex * r, y - 0.12 * r
        if occhi:
            _cerchio(d, ox, oy, 0.17 * r, NERO); _cerchio(d, ox, oy, 0.085 * r, BIANCO)
        else: d.line((ox - 0.18 * r, oy, ox + 0.18 * r, oy), fill=NERO, width=max(2, int(0.06 * r)))
    by = y + 0.25 * r
    if bocca == 0:
        d.line((x - 0.18 * r, by, x + 0.18 * r, by), fill=NERO, width=max(2, int(0.06 * r)))
    else:
        h = (0.28 if bocca == 1 else 0.4) * r
        d.polygon([(x - 0.17 * r, by - 0.08 * r), (x + 0.17 * r, by - 0.08 * r), (x, by - 0.08 * r + h)], fill=BIANCO, outline=NERO, width=max(2, int(0.05 * r)))

def _pentagono(cx, cy, R, rot=0.0):
    return [(cx + R * math.sin(rot + 2 * math.pi * k / 5), cy - R * math.cos(rot + 2 * math.pi * k / 5)) for k in range(5)]

def penta(c, x, y, h, t=0.0, bocca=0, occhi=True, gesto=0.0):
    """Alieno verde con testa a pentagono e coda a ricciolo. (x, y) = centro della pancia, h = altezza della pancia.
    gesto 0..1 alza il braccio destro."""
    d = ImageDraw.Draw(c); w = max(3, int(0.07 * h))
    y = y + math.sin(t * 2.6) * 0.015 * h
    # coda a ricciolo (dietro): sale a destra del corpo e in cima si arrotola verso l'interno
    pts = []
    for i in range(30):
        u = i / 29
        pts.append((x + 0.28 * h + 0.23 * h * math.sin(u * math.pi / 2), y + 0.42 * h - u * 0.97 * h))
    C = (x + 0.38 * h, y - 0.55 * h)
    for i in range(1, 60):
        a = -i / 59 * 2.4 * math.pi; rr = 0.13 * h * (1 - 0.7 * i / 59)
        pts.append((C[0] + rr * math.cos(a), C[1] + rr * math.sin(a)))
    d.line(pts, fill=BORDO, width=int(0.16 * h), joint='curve')
    for p in (pts[0], pts[-1]): _cerchio(d, p[0], p[1], 0.08 * h, BORDO)
    d.line(pts[2:-3], fill=VERDE, width=int(0.07 * h), joint='curve')
    # piedi (rotelle)
    for fx in (-0.22, 0.22):
        _cerchio(d, x + fx * h, y + 0.6 * h, 0.12 * h, VERDE, BORDO, w)
    # pancia ovale
    d.ellipse((x - 0.3 * h, y - 0.5 * h, x + 0.3 * h, y + 0.5 * h), fill=VERDE, outline=BORDO, width=w)
    # braccia
    sx, sy = x - 0.24 * h, y - 0.36 * h
    ang = math.radians(200 - 70 * gesto + math.sin(t * 8) * 6 * gesto)
    ex, ey = sx + math.cos(ang) * 0.45 * h, sy - math.sin(ang) * 0.45 * h * -1
    d.line((sx, sy, ex, ey), fill=BORDO, width=int(0.14 * h)); d.line((sx, sy, ex, ey), fill=VERDE, width=int(0.08 * h))
    _cerchio(d, ex, ey, 0.07 * h, VERDE, BORDO, max(2, w // 2))
    bx, by = x + 0.24 * h, y - 0.36 * h
    d.line((bx, by, x + 0.12 * h, y + 0.05 * h), fill=BORDO, width=int(0.14 * h)); d.line((bx, by, x + 0.12 * h, y + 0.05 * h), fill=VERDE, width=int(0.08 * h))
    # testa: orecchio tondo a sinistra + pentagono
    hx, hy, R = x, y - 0.82 * h, 0.36 * h
    rot = math.sin(t * 1.9) * 0.05
    _cerchio(d, hx - 0.45 * R, hy - 0.25 * R, 0.42 * R, BORDO)
    d.polygon(_pentagono(hx, hy, R, rot), fill=BORDO)
    d.polygon(_pentagono(hx, hy + 0.03 * R, R * 0.74, rot), fill=VERDE)
    for ex_, ey_ in ((-0.08, -0.52), (0.33, -0.25)):       # occhi
        ox, oy = hx + ex_ * R, hy + ey_ * R
        if occhi: _cerchio(d, ox, oy, 0.12 * R, BORDO)
        else: d.line((ox - 0.13 * R, oy, ox + 0.13 * R, oy), fill=BORDO, width=max(2, int(0.07 * R)))
    mx, my = hx + 0.02 * R, hy + 0.22 * R                   # bocca: pallino chiuso, anello aperto
    if bocca == 0: _cerchio(d, mx, my, 0.14 * R, BORDO)
    else:
        rr = (0.2 if bocca == 1 else 0.28) * R
        _cerchio(d, mx, my, rr, VERDE, BORDO, max(3, int(0.09 * R)))

if __name__ == '__main__':
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else 'ospiti_prova.png'
    c = Image.new('RGBA', (1500, 1100), (59, 160, 253, 255)); ImageDraw.Draw(c).rectangle((0, 800, 1500, 1100), fill=(60, 220, 100))
    for i, b in enumerate((0, 2)):
        torso(c, 230, 470 + i * 380, 150 if i == 0 else 110, bocca=b)
        stufo(c, 750, 260 + i * 450, 110, t=i * 0.3, bocca=b)
        penta(c, 1230, 420 + i * 400, 260 if i == 0 else 200, bocca=b, gesto=i)
    c.convert('RGB').save(out)
