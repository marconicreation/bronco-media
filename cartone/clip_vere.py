"""CLIP VERE (Robi 29/12/2026): Bronco e Geremia si muovono davvero, con clip da 4 s fatte con Veo 3.1 Lite (ElevenLabs)
partendo dai disegni originali, riusate per sempre e alternate in modi diversi (avanti/indietro, pezzi diversi, zoom).
- Chi PARLA: pezzo della clip con la bocca chiusa + bocca disegnata a tempo coi fonemi (Rhubarb), che segue la testa
  (optical flow OpenCV). Battute lunghe: a meta' si stacca su chi ASCOLTA che reagisce (voce fuori campo).
- Battute mute ("...") e finali: clip di reazione.
Clip in cartone/clip_vere/ (720x1280, 24 fps, 96 fotogrammi, senza audio).
Per aggiungere una clip: metterla nella cartella e aggiungerla in LIB (per 'parla': fotogramma di inizio e fine con la bocca
chiusa, centro bocca cx, cy e larghezza W misurati sul fotogramma di inizio)."""
import os, random, math
import numpy as np
import cv2

HERE = os.path.dirname(os.path.abspath(__file__)); DIR = os.path.join(HERE, 'clip_vere')
FPS = 24

LIB = {
    'BRONCO': {
        'set': 'BANCO',
        # 29/12 Robi "sbavature sulla bocca di Bronco": b5_appoggiato ha gia' il ghigno coi denti, la bocca disegnata sopra fa due bocche -> solo reazione
        'parla': [('b3_spalle', 36, 95, 352, 522, 125), ('b4_manata', 72, 95, 350, 582, 125)],
        'reazione': [('b2_ride', 8, 95), ('b4_manata', 10, 95), ('b1_asciuga', 10, 95), ('b5_appoggiato', 10, 95), ('b3_spalle', 14, 95)],
        'ride': [('b2_ride', 8, 95)],
    },
    'GEREMIA': {
        'set': 'CLIENTI',
        # 29/12 Robi: la bocca disegnata su Geremia "non si puo' vedere" -> parla solo con clip dove la bocca la muove Veo (W=0 = niente bocca disegnata)
        'parla': [('g3_dito', 0, 95, 0, 0, 0), ('g6_primo_piano', 6, 95, 0, 0, 0), ('g7_spiega', 6, 95, 0, 0, 0),
                  ('g8_urla', 16, 95, 0, 0, 0), ('g9_furbo', 12, 95, 0, 0, 0), ('g10_lamenta', 4, 95, 0, 0, 0)],
        'parla_disegnata': [('g5_applaude', 20, 95, 360, 497, 170), ('g1_pugno', 40, 95, 402, 474, 160), ('g2_occhiali', 0, 22, 357, 500, 170),
                  ('g2_occhiali', 78, 95, 368, 481, 175)],
        'reazione': [('g4_sbuffa', 0, 95), ('g2_occhiali', 0, 95), ('g1_pugno', 0, 95), ('g5_applaude', 0, 95)],
        'ride': [('g4_sbuffa', 0, 95)],
    },
}

COL = {
    'GEREMIA': dict(dentro=(70, 22, 40), lingua=(190, 90, 90), denti=(235, 225, 205), bordo=(25, 15, 20), labbro=(200, 115, 70)),
    'BRONCO': dict(dentro=(95, 30, 45), lingua=(225, 110, 120), denti=(245, 245, 240), bordo=(15, 15, 15), labbro=None),
}
# numero bocca Rhubarb (1=A ... 9=X) -> (larghezza rel, apertura rel, denti, lingua)
FORME = {1: None, 9: None, 2: (0.62, 0.16, True, False), 7: (0.55, 0.14, True, False), 3: (0.70, 0.34, True, True),
         8: (0.66, 0.32, True, True), 4: (0.80, 0.50, True, True), 5: (0.55, 0.36, False, True), 6: (0.32, 0.30, False, False)}

_frames = {}
def fotogrammi(nome):
    """Tutti i fotogrammi di una clip (RGB). Tiene in memoria al massimo 3 clip."""
    if nome not in _frames:
        if len(_frames) >= 3: _frames.pop(next(iter(_frames)))
        cap = cv2.VideoCapture(os.path.join(DIR, nome + '.mp4')); out = []
        while True:
            ok, f = cap.read()
            if not ok: break
            out.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
        _frames[nome] = out
    return _frames[nome]

_track = {}
def traccia(nome, a, b, cx, cy, W):
    """Per ogni fotogramma a..b: (x, y, scala, angolo) del centro bocca, seguendo la testa."""
    k = (nome, a, b)
    if k in _track: return _track[k]
    fr = fotogrammi(nome); pg = cv2.cvtColor(fr[a], cv2.COLOR_RGB2GRAY)
    def punti(g, x, y, s):
        m = np.zeros_like(g); r = int(W * 1.3 * s)
        cv2.rectangle(m, (int(x - r), int(y - r * 1.3)), (int(x + r), int(y + r * 0.25)), 255, -1)
        return cv2.goodFeaturesToTrack(g, 300, 0.01, 6, mask=m)
    pts = punti(pg, cx, cy, 1.0); M = np.eye(3); out = [(cx, cy, 1.0, 0.0)]
    for i in range(a + 1, b + 1):
        g = cv2.cvtColor(fr[i], cv2.COLOR_RGB2GRAY)
        nx, st, _ = cv2.calcOpticalFlowPyrLK(pg, g, pts, None, winSize=(21, 21), maxLevel=3)
        good = st.ravel() == 1
        if good.sum() > 8:
            A, _ = cv2.estimateAffinePartial2D(pts[good], nx[good], method=cv2.RANSAC, ransacReprojThreshold=3)
            if A is not None: M = np.vstack([A, [0, 0, 1]]) @ M
            pts = nx[good].reshape(-1, 1, 2)
        p = M @ np.array([cx, cy, 1.0]); s = float(np.sqrt(abs(np.linalg.det(M[:2, :2]))))
        out.append((p[0], p[1], s, math.degrees(math.atan2(M[1, 0], M[0, 0]))))
        if len(pts) < 40: pts = punti(g, p[0], p[1], s)
        pg = g
    _track[k] = out
    return out

def disegna_bocca(img, chi, x, y, larg, ang, forma):
    f = FORME.get(forma)
    if not f: return
    if chi == 'GEREMIA': return bocca_warp(img, x, y, larg, ang, f, COL[chi])   # 29/12: labbro vero che si abbassa (meno 'adesivo')
    w, h, denti, lingua = f; c = COL[chi]
    a, b = larg * w / 2, larg * h / 2; y = y + b * 0.35; H_, W_ = img.shape[:2]
    if c['labbro']:
        lt = larg * 0.06
        cv2.ellipse(img, (int(x), int(y)), (int(a + lt), int(b + lt)), ang, 0, 360, c['labbro'], -1, cv2.LINE_AA)
        cv2.ellipse(img, (int(x), int(y)), (int(a + lt), int(b + lt)), ang, 0, 360, c['bordo'], 2, cv2.LINE_AA)
    lay = np.zeros((H_, W_), np.uint8); cv2.ellipse(lay, (int(x), int(y)), (int(a), int(b)), ang, 0, 360, 255, -1)
    img[lay > 0] = c['dentro']
    if lingua:
        t = np.zeros_like(lay); cv2.ellipse(t, (int(x), int(y + b * 0.55)), (int(a * 0.6), int(b * 0.55)), ang, 0, 360, 255, -1)
        img[(t > 0) & (lay > 0)] = c['lingua']
    if denti:
        t = np.zeros_like(lay); cv2.rectangle(t, (int(x - a), int(y - b)), (int(x + a), int(y - b + max(3, b * 0.38))), 255, -1)
        img[(t > 0) & (lay > 0)] = c['denti']
    cv2.ellipse(img, (int(x), int(y)), (int(a), int(b)), ang, 0, 360, c['bordo'], max(3, int(larg * 0.035)), cv2.LINE_AA)

def bocca_warp(img, x, y, larg, ang, f, col):
    """Bocca 'vera': abbassa il labbro di sotto e il mento (warp) e riempie lo spazio con l'interno della bocca."""
    w, h, denti, lingua = f
    a = larg * w / 2; ap = larg * h * 0.85            # mezza larghezza, apertura in px
    H_, W_ = img.shape[:2]
    x0, x1 = int(max(0, x - larg)), int(min(W_, x + larg)); y0, y1 = int(max(0, y - 4)), int(min(H_, y + larg * 1.1))
    if x1 <= x0 or y1 <= y0: return
    Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    fx = np.exp(-((X - x) / (a * 1.25)) ** 2)
    v = np.clip((Y - y) / (larg * 1.0), 0, 1); fy = np.where(Y < y, 0, (1 - v) ** 1.5)
    dy = ap * fx * fy
    patch = cv2.remap(img, X, (Y - dy).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # interno: tra il labbro di sopra (curva leggera) e quello di sotto (sceso di ap*fx)
    xs = np.arange(x0, x1, dtype=np.float32)
    top = y + 0.10 * ap * (1 - ((xs - x) / a) ** 2)
    bot = y + ap * np.clip(1 - ((xs - x) / a) ** 2, 0, 1) ** 0.6
    m = np.zeros((y1 - y0, x1 - x0), np.float32)
    for j, xx in enumerate(xs):
        if abs(xx - x) < a and bot[j] - top[j] > 1:
            m[int(top[j] - y0):int(bot[j] - y0), j] = 1
    m = cv2.GaussianBlur(m, (0, 0), 1.2)[..., None]
    dentro = np.zeros_like(patch, np.float32); dentro[:] = col['dentro']
    if lingua:
        t = np.zeros(m.shape[:2], np.float32)
        cv2.ellipse(t, (int(x - x0), int(y - y0 + ap * 0.95)), (int(a * 0.55), int(ap * 0.45)), 0, 0, 360, 1, -1)
        t = cv2.GaussianBlur(t, (0, 0), 2)[..., None]; dentro = dentro * (1 - t) + np.array(col['lingua'], np.float32) * t
    if denti:
        t = np.zeros(m.shape[:2], np.float32)
        for j, xx in enumerate(xs):
            if abs(xx - x) < a * 0.85: t[int(top[j] - y0):int(top[j] - y0 + max(2, ap * 0.22)), j] = 1
        t = cv2.GaussianBlur(t, (0, 0), 0.8)[..., None]; dentro = dentro * (1 - t) + np.array(col['denti'], np.float32) * t
    # ombra sotto il labbro di sopra
    sh = np.zeros(m.shape[:2], np.float32)
    for j, xx in enumerate(xs):
        if abs(xx - x) < a: sh[int(top[j] - y0):int(top[j] - y0 + 3), j] = 1
    sh = cv2.GaussianBlur(sh, (0, 0), 1)[..., None]
    out = patch.astype(np.float32) * (1 - m) + dentro * m
    out = out * (1 - 0.6 * sh) + np.array(col['bordo'], np.float32) * 0.6 * sh
    img[y0:y1, x0:x1] = np.clip(out, 0, 255).astype(np.uint8)

def pingpong(a, b, k, inverti=False):
    seq = list(range(a, b + 1)) + list(range(b - 1, a, -1))
    if inverti: seq = seq[::-1]
    return seq[k % len(seq)]

# ------------------------------------------------------------------ regia a clip
# CLIP CORTE (Robi 29/12/2026 sull'Ep. 48: "riordina tutto e fai clip piu' brevi"): nessuna inquadratura oltre MAX_CORTA s;
# le battute lunghe si spezzano nelle pause della voce, alternando chi parla e chi ascolta, e chi parla apre e chiude la battuta.
CORTE = {'attivo': False}
MAX_CORTA = 1.5

def _tagli(s, t0, t1):
    """Punti di taglio dentro [t0, t1]: nelle pause della voce (bocca a riposo), pezzi lunghi al massimo MAX_CORTA."""
    n = max(1, math.ceil((t1 - t0) / MAX_CORTA))
    if n == 1: return [t0, t1]
    pause = [(a + b) / 2 for a, b, v in s.get('_bocche', []) if v == 9 and b - a >= 0.06 and t0 + 0.5 < (a + b) / 2 < t1 - 0.5]
    pezzi = [t0]
    for i in range(1, n):
        ideale = t0 + (t1 - t0) * i / n
        vicine = [q for q in pause if abs(q - ideale) < 0.35 and q - pezzi[-1] > 0.6]
        pezzi.append(min(vicine, key=lambda q: abs(q - ideale)) if vicine else ideale)
    pezzi.append(t1)
    return pezzi

def regia(scene, seme):
    """[(t0, t1, chi, tipo, voce_di)] tipo = ('parla', clip) | ('reazione', clip). Alterna le clip senza ripetere di fila."""
    if CORTE['attivo']: return regia_corta(scene, seme)
    rnd = random.Random(seme); ultimo = {}
    def scegli(chi, tipo):
        L = LIB[chi][tipo]; ops = [c for c in L if c[0] != ultimo.get(chi)] or L
        c = rnd.choice(ops); ultimo[chi] = c[0]; return c
    altro = {'BRONCO': 'GEREMIA', 'GEREMIA': 'BRONCO'}
    out = []
    for s in scene:
        t0, d, chi = s['_t0'], s['_dur'], s['chi']
        if chi == 'TRIO': chi = 'BRONCO'
        if chi not in LIB: out.append((t0, t0 + d, None, None, None)); continue
        cues = [c for c in s.get('_bocche', []) if c[2] != 9]
        if not cues or s.get('parla') == []:
            out.append((t0, t0 + d, chi, ('reazione', scegli(chi, 'ride' if s.get('finale') or s.get('tango') else 'reazione')), None))
            continue
        if d > 2.6:
            taglio = t0 + d * rnd.uniform(0.5, 0.6)
            out.append((t0, taglio, chi, ('parla', scegli(chi, 'parla')), s))
            out.append((taglio, t0 + d, altro[chi], ('reazione', scegli(altro[chi], 'reazione')), s))
        else:
            out.append((t0, t0 + d, chi, ('parla', scegli(chi, 'parla')), s))
    return out

def regia_corta(scene, seme):
    rnd = random.Random(seme); ultimo = {}
    def scegli(chi, tipo):
        L = LIB[chi][tipo]; ops = [c for c in L if c[0] != ultimo.get(chi)] or L
        c = rnd.choice(ops); ultimo[chi] = c[0]; return c
    altro = {'BRONCO': 'GEREMIA', 'GEREMIA': 'BRONCO'}
    out = []
    for s in scene:
        t0, d, chi = s['_t0'], s['_dur'], s['chi']
        if chi == 'TRIO': chi = 'BRONCO'
        if chi not in LIB: out.append((t0, t0 + d, None, None, None)); continue
        cues = [c for c in s.get('_bocche', []) if c[2] != 9]
        if not cues or s.get('parla') == []:
            tipo = 'ride' if s.get('finale') or s.get('tango') else 'reazione'
            for a, b in zip(_tagli(s, t0, t0 + d)[:-1], _tagli(s, t0, t0 + d)[1:]):
                out.append((a, b, chi, ('reazione', scegli(chi, tipo)), None))
            continue
        p = _tagli(s, t0, t0 + d); k = len(p) - 1
        for i in range(k):
            # chi parla apre e chiude; in mezzo si alterna con chi ascolta (con 2 pezzi: parla, poi ascolta)
            ascolta = (i % 2 == 1) and (i != k - 1 or k == 2)
            if ascolta: out.append((p[i], p[i + 1], altro[chi], ('reazione', scegli(altro[chi], 'reazione')), s))
            else: out.append((p[i], p[i + 1], chi, ('parla', scegli(chi, 'parla')), s))
    return out

def fotogramma(shot, t, rnd_inv=False):
    """Immagine 720x1280 RGB della clip dell'inquadratura al tempo t (con la bocca se parla)."""
    t0, t1, chi, (tipo, c), s = shot
    k = int((t - t0) * FPS)
    if tipo == 'reazione':
        nome, a, b = c; return fotogrammi(nome)[pingpong(a, b, k)]
    nome, a, b, cx, cy, W = c
    if not W: return fotogrammi(nome)[pingpong(a, b, k)]
    i = pingpong(a, b, k); img = fotogrammi(nome)[i].copy()
    x, y, sc, ang = traccia(nome, a, b, cx, cy, W)[i - a]
    forma = 9
    for ca, cb, v in s.get('_bocche', []):
        if ca <= t < cb: forma = v
    disegna_bocca(img, chi, x, y, W * sc, ang, forma)
    return img
