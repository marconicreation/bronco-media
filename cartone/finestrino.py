"""PAESAGGIO NUOVO FUORI DAL FINESTRINO (Robi 30/12/2026: "fai solo sfondi e riusa i movimenti", "da domani vai con la nuova linea").
Nelle clip in cabina che hanno "finestrini" nel catalogo, il paesaggio vecchio dietro i vetri viene sostituito da un panorama
nuovo che scorre A STRATI (cielo quasi fermo, montagne piano, campi piu' svelti, terra vicina veloce con la scia) e con cose
vicine che sfrecciano (alberi, cespugli: png con trasparenza). Il personaggio resta davanti: lo stacca rembg (isnet-anime).

Panorama: un'immagine larga (16:9 o piu'), solo paesaggio, niente personaggi, niente scritte, stesso stile acquerello.
Nel json della puntata:  "fuori": {"pano": "cartone/viaggio/sfondi/neve.png", "vicini": ["cartone/viaggio/sfondi/abete.png"], "velocita": 1.0}
(si puo' mettere anche in una sola scena). Funziona bene su Bronco; Geremia da solo non si stacca bene: le sue clip restano com'erano.
Serve: pip install "rembg[cpu]" (il modello si scarica da solo la prima volta)."""
import os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter

_MASK, _AFF, _STRATI, _SPR = {}, {}, {}, {}
_SESS = None

def _sessione():
    global _SESS
    if _SESS is None:
        from rembg import new_session
        _SESS = new_session('isnet-anime')
    return _SESS

def maschere(nome, frames):
    """Maschera del personaggio per ogni fotogramma, ferma nel tempo (mediana su 5 fotogrammi: niente sfarfallio)."""
    if nome not in _MASK:
        from rembg import remove
        M = np.stack([np.array(remove(Image.fromarray(f), session=_sessione(), only_mask=True)) for f in frames]).astype(np.float32)
        T = np.stack([np.median(M[max(0, i - 2):i + 3], 0) for i in range(len(M))])
        # il cuore sicuro (>215) del personaggio, poi lo si allarga solo dove rembg e' abbastanza convinto (>110) e vicino al cuore:
        # cosi' il muso bianco e la mano restano, gli alberi del paesaggio vecchio (lontani dal cuore) spariscono
        kc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61)); out = []
        for t in T:
            core = (t > 215).astype(np.uint8)
            n, lab, st, _ = cv2.connectedComponentsWithStats(core)
            if n > 1:
                big = st[1:, cv2.CC_STAT_AREA].max(); core = np.isin(lab, [c for c in range(1, n) if st[c, cv2.CC_STAT_AREA] >= 0.05 * big]).astype(np.uint8)
            vic = cv2.dilate(core, kc) > 0
            out.append(np.where(vic, np.clip((t - 110) * 2.5, 0, 255), 0))
        T = np.stack(out).astype(np.float32)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        _MASK[nome] = np.stack([cv2.GaussianBlur(cv2.dilate(t, k), (0, 0), 1.2) for t in T])
    return _MASK[nome]

def movimenti(nome, frames, M):
    """Come si sposta la cabina rispetto al primo fotogramma (la clip puo' zoomare): affine per fotogramma, senza il personaggio."""
    if nome not in _AFF:
        orb = cv2.ORB_create(1500); g0 = cv2.cvtColor(frames[0], cv2.COLOR_RGB2GRAY)
        m0 = (M[0] < 60).astype(np.uint8) * 255; k0, d0 = orb.detectAndCompute(g0, m0)
        bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True); out = [np.float32([[1, 0, 0], [0, 1, 0]])]
        for i in range(1, len(frames)):
            g = cv2.cvtColor(frames[i], cv2.COLOR_RGB2GRAY); m = (M[i] < 60).astype(np.uint8) * 255
            k, d = orb.detectAndCompute(g, m); A = None
            if d is not None and d0 is not None:
                mt = sorted(bf.match(d0, d), key=lambda x: x.distance)[:300]
                if len(mt) >= 12:
                    A, _ = cv2.estimateAffinePartial2D(np.float32([k0[x.queryIdx].pt for x in mt]), np.float32([k[x.trainIdx].pt for x in mt]),
                                                       method=cv2.RANSAC, ransacReprojThreshold=3)
            out.append(A.astype(np.float32) if A is not None else out[-1])
        A = np.stack(out); A = np.stack([A[max(0, i - 2):i + 3].mean(0) for i in range(len(A))])   # liscio
        _AFF[nome] = A
    return _AFF[nome]

def vetri(poligoni, w=720, h=1280):
    im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im)
    for p in poligoni:
        if len(p) == 4 and not isinstance(p[0], (list, tuple)): d.rounded_rectangle(p, 22, fill=255)
        else: d.polygon([tuple(q) for q in p], fill=255)
    return np.array(im.filter(ImageFilter.GaussianBlur(1.2)), np.float32)

def _scia(a, k):
    if k < 2: return a
    ker = np.full((1, k), 1.0 / k, np.float32); return cv2.filter2D(a, -1, ker)

def _striscia(img, box, h, w=3200):
    t = img.crop(box); t = t.resize((max(1, int(t.width * h / t.height)), h)); out = Image.new('RGB', (w, h)); x = 0; i = 0
    while x < w:
        out.paste(t if i % 2 == 0 else t.transpose(Image.FLIP_LEFT_RIGHT), (x, 0)); x += t.width; i += 1
    return np.array(out, np.float32)

def strati(pano):
    """Il panorama tagliato in 4 fasce orizzontali (cielo, lontano, medio, vicino)."""
    if pano not in _STRATI:
        im = Image.open(pano).convert('RGB'); W, H = im.size
        f = lambda a, b: (0, int(H * a), W, int(H * b))
        _STRATI[pano] = [(_striscia(im, f(0, .38), 300), 0, 0.4, 0), (_striscia(im, f(.30, .58), 260), 130, 1.6, 0),
                         (_striscia(im, f(.52, .80), 230), 290, 5, 2), (_striscia(im, f(.76, 1.0), 170), 400, 14, 9)]
    return _STRATI[pano]

def sagoma(png, h):
    if (png, h) not in _SPR:
        im = Image.open(png).convert('RGBA'); im = im.resize((max(1, int(im.width * h / im.height)), h)); _SPR[(png, h)] = _scia(np.array(im, np.float32), 11)
    return _SPR[(png, h)]

def paesaggio(fuori, t, H=520, W=720):
    """Il paesaggio che si vede dal finestrino al tempo t (secondi): strati a velocita' diverse + cose vicine."""
    v = fuori.get('velocita', 1.0) * 24 * t; bg = np.zeros((H, W, 3), np.float32)
    for k, (L, y, vel, bl) in enumerate(strati(fuori['pano'])):
        o = int(v * vel) % (L.shape[1] - W); S = _scia(L[:, o:o + W], bl); hh = min(S.shape[0], H - y)
        if k == 0: bg[:] = S[-1:]; bg[:hh] = S[:hh]; continue
        g = np.clip(np.arange(hh) / 25, 0, 1)[:, None, None]; bg[y:y + hh] = S[:hh] * g + bg[y:y + hh] * (1 - g)
    for j, png in enumerate(fuori.get('vicini', [])):
        a = sagoma(png, 560 if j % 2 == 0 else 260); per = 150 + 55 * j; yb = H + (60 if j % 2 == 0 else 20)
        x = int(W + 40 - ((v + 40 * j) % per) / per * (W + 40 + a.shape[1] + 200)); x0, x1 = max(0, x), min(W, x + a.shape[1])
        if x1 <= x0: continue
        y0 = yb - a.shape[0]; ya, yb2 = max(0, y0), min(H, yb); A = a[ya - y0:yb2 - y0, x0 - x:x1 - x]; al = A[..., 3:] / 255
        bg[ya:yb2, x0:x1] = A[..., :3] * al + bg[ya:yb2, x0:x1] * (1 - al)
    return bg

def applica(nome, frames, i, t, cat, fuori):
    """Fotogramma i della clip `nome` con il paesaggio nuovo dietro i vetri."""
    M = maschere(nome, frames); A = movimenti(nome, frames, M); f = frames[i].astype(np.float32); h, w = f.shape[:2]
    Wm = cv2.warpAffine(vetri(cat['finestrini'], w, h), A[i], (w, h))
    y0, y1 = cat.get('cielo', [230, 750]); bg = np.zeros_like(f); bg[y0:y1] = paesaggio(fuori, t, y1 - y0, w)
    bg = cv2.warpAffine(bg, A[i], (w, h), borderMode=cv2.BORDER_REPLICATE)
    a = (np.minimum(Wm, 255 - M[i]) / 255.0)[..., None]
    return (bg * a + f * (1 - a)).clip(0, 255).astype(np.uint8)
