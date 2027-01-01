"""DECIDETE VOI (Robi 30/12/2026): Bronco e Geremia in camper per l'Italia, il pubblico sceglie A o B ogni giorno.
Monta una puntata SOLO con clip vere (Veo 3.1 Lite, 720x1280, 4 s) della libreria cartone/viaggio/clip/ (catalogo.json),
con le stesse voci, scritte Luckiest Guy, canzone di Robi ed effetti delle puntate di prima.

Uso:
  python3 sitcom/ritagli/episodio_pupazzi.py --battute --veloce sitcom/episodi/epNN.json   -> battute da registrare (NN.mp3)
  python3 cartone/viaggio.py sitcom/episodi/epNN.json sitcom/episodi/epNN.mp4 /tmp/voci_epNN

Nel json, ogni scena puo' avere:
  "chi": "BRONCO" | "GEREMIA" (parlano, con voce)  oppure "INSERTO" / "CAPRA" (niente voce, "testo": "...")
  "clip": ["nome", "nome@48", ...]   clip da usare (@n = parti dal fotogramma n) in quella scena, in ordine (una per pezzo). Senza "clip" il programma sceglie da solo:
                          chi parla apre e chiude, in mezzo chi ascolta (pezzi al massimo ~1,5 s, tagli nelle pause della voce).
  "durata": secondi       solo per INSERTO/CAPRA (di solito 1,5-3,5 s)
  "effetti": [["motore", 0.0, -6], ...]  suono, secondi dall'inizio della scena, volume dB (cartone/viaggio/suoni/ o effetti/)
  "clip": ["img:cartone/viaggio/sfondi/baita.png"]   un'immagine ferma come inquadratura (la cinepresa la muove)
  "fuori": {"pano": "...png", "vicini": [...]}       paesaggio nuovo dietro i finestrini (vedi cartone/finestrino.py), anche per tutta la puntata
  "da": n                 primo fotogramma della clip (0-95), per saltare un pezzo
Nel json della puntata:
  "testata": "DECIDETE VOI · PUNTATA 1"
  "scelta": {"A": "NORD: montagna e neve", "B": "SUD: mare d'inverno", "sotto": "...", "clip": "bivio"}  -> cartello finale A/B
  "scelta": {"tappa": "GAETA", "dove": "Latina · Lazio", "sotto": "domani alle 13", "clip": "bivio", "durata": 3.0}  -> PROSSIMA TAPPA (senza voto)
  "luogo": {"nome": "Sperlonga", "dove": "Latina · Lazio", "da": 0.3, "durata": 3.0}  -> cartello del borgo nei primi secondi
  "finale": false          (niente "Vai col tango" in coda)"""
import sys, os, json, math, random, subprocess, tempfile, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(REPO, 'sitcom', 'ritagli')); sys.path.insert(0, os.path.join(REPO, 'sitcom', 'musica'))
import episodio_pupazzi as E
import episodio_cartone as EC
LIB = os.path.join(HERE, os.environ.get('LIBRERIA', 'viaggio'));   # LIBRERIA=bar3d -> battute 3D del bar (cartone/bar3d)
CLIPDIR = os.path.join(LIB, 'clip'); SUONI = os.path.join(HERE, 'viaggio', 'suoni')
CAT = json.load(open(os.path.join(LIB, 'catalogo.json')))
FPS = 24; MAXP = 1.5
MOSSE = ['avanti', 'destra', 'indietro', 'sinistra', 'su', 'avanti', 'giu']
GIALLO = EC.GIALLO; font = EC.font; scritta = EC.scritta

_fr = {}
def info(nome):
    return CAT.get(nome) or {'chi': 'INSERTO', 'tipo': 'azione', 'da': 0, 'a': 95, 'dove': 'fuori'}

def fotogrammi(nome):
    if nome.startswith('img:'):   # immagine ferma (es. un esterno nuovo): la muove la cinepresa
        if nome not in _fr:
            im = Image.open(os.path.join(REPO, nome[4:])).convert('RGB'); W_, H_ = im.size; r = max(720 / W_, 1280 / H_)
            im = im.resize((int(W_ * r) + 1, int(H_ * r) + 1), Image.LANCZOS); x = (im.width - 720) // 2; y = (im.height - 1280) // 2
            _fr[nome] = [np.array(im.crop((x, y, x + 720, y + 1280)))] * 96
        return _fr[nome]
    if nome not in _fr:
        if len(_fr) >= 4: _fr.pop(next(iter(_fr)))
        raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', os.path.join(CLIPDIR, nome + '.mp4'), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                             capture_output=True, check=True).stdout
        c = info(nome); out = list(np.frombuffer(raw, np.uint8).reshape(-1, c.get('h', 1280), c.get('w', 720), 3))
        _fr[nome] = out
    return _fr[nome]

def tagli(s, t0, t1, n=None):
    """Punti di taglio in [t0, t1]: nelle pause della voce, pezzi al massimo MAXP s (o n pezzi)."""
    if n is None: n = max(1, math.ceil((t1 - t0) / MAXP))
    if n == 1: return [t0, t1]
    pause = [(a + b) / 2 for a, b, v in s.get('_bocche', []) if v == 9 and b - a >= 0.06 and t0 + 0.4 < (a + b) / 2 < t1 - 0.4]
    p = [t0]
    for i in range(1, n):
        ideale = t0 + (t1 - t0) * i / n
        vic = [q for q in pause if abs(q - ideale) < 0.35 and q - p[-1] > 0.5]
        p.append(min(vic, key=lambda q: abs(q - ideale)) if vic else ideale)
    return p + [t1]

def regia(scene, seme):
    """[(t0, t1, clip, inizio)] per tutta la puntata."""
    rnd = random.Random(seme); usate = {}
    def scegli(chi, tipo, evita):
        ops = [n for n, c in CAT.items() if c['chi'] == chi and c['tipo'] == tipo] or [n for n, c in CAT.items() if c['chi'] == chi]
        ops.sort(key=lambda n: (usate.get(n, 0), n == evita, rnd.random()))
        n = ops[0]; usate[n] = usate.get(n, 0) + 1; return n
    altro = {'BRONCO': 'GEREMIA', 'GEREMIA': 'BRONCO'}
    out, ultima = [], None
    for s in scene:
        t0, d = s['_t0'], s['_dur']
        if s['chi'] == 'CARTELLO': out.append((t0, t0 + d, None, 0)); continue
        if s.get('clip'):
            L = s['clip']; p = tagli(s, t0, t0 + d, len(L))
            for i, n in enumerate(L):
                n, _, f0 = n.partition('@')   # "b_parla@48" = la stessa clip ma da un altro fotogramma
                da = int(f0) if f0 else (s.get('da', info(n).get('da', 0)) if i == 0 else info(n).get('da', 0))
                out.append((p[i], p[i + 1], n, da)); usate[n] = usate.get(n, 0) + 1
            ultima = L[-1].split('@')[0]; continue
        chi = s['chi'] if s['chi'] in altro else 'DUO'
        p = tagli(s, t0, t0 + d); k = len(p) - 1
        for i in range(k):
            ascolta = chi in altro and (i % 2 == 1) and (i != k - 1 or k == 2)
            if ascolta: n = scegli(rnd.choice([altro[chi], 'DUO']), 'ascolta', ultima)
            elif chi in altro: n = scegli(chi, 'parla', ultima)
            else: n = scegli('DUO', 'azione', ultima)
            out.append((p[i], p[i + 1], n, info(n).get('da', 0))); ultima = n
    return out

def frame_clip(nome, inizio, k, t=0.0, fuori=None):
    fr = fotogrammi(nome); a = info(nome).get('a', len(fr) - 1); a = min(a, len(fr) - 1)
    i = inizio + k
    if i > a:   # avanti e indietro se il pezzo e' piu' lungo della clip
        L = a - inizio
        if L <= 0: i = a
        else:
            q = (i - inizio) % (2 * L); i = inizio + (q if q <= L else 2 * L - q)
    if fuori and info(nome).get('finestrini'):   # paesaggio nuovo dietro i vetri (cartone/finestrino.py)
        try:
            import finestrino
            return finestrino.applica(nome, fr, i, t, info(nome), fuori)
        except Exception as e:
            print('finestrino non riuscito, clip com\'era:', e, file=sys.stderr); info(nome)['finestrini'] = None
    return fr[i]

def cartello_tappa(bg, ch, t, testata):
    """Chiusura senza voto (Robi 31/12): PROSSIMA TAPPA + nome del borgo."""
    img = bg.copy(); d = ImageDraw.Draw(img)
    e = min(1, t / 0.3); dy = int((1 - e) ** 2 * -260)
    tit = ch.get('titolo', 'PROSSIMA TAPPA'); ft = 110
    while ft > 56 and d.textlength(tit, font=font(ft)) > 960: ft -= 3
    scritta(d, (540, 560 + dy), tit, font(ft), GIALLO, 11)
    u = min(1, max(0, (t - 0.25) / 0.35)); x = int((1 - u) ** 2 * 1200)
    d.rounded_rectangle((70 + x, 840, 1010 + x, 1180), 44, fill=(40, 120, 210), outline='white', width=8)
    fz = 104
    while fz > 50 and d.textlength(ch['tappa'], font=font(fz)) > 880: fz -= 3
    scritta(d, (540 + x, 970), ch['tappa'], font(fz), 'white', 8)
    if ch.get('dove'): scritta(d, (540 + x, 1100), ch['dove'], font(54), (255, 230, 190), 6)
    d.multiline_text((540, 1430), ch.get('sotto', 'domani alle 13'), font=font(62), fill='white', anchor='mm', align='center', stroke_width=7, stroke_fill='black', spacing=14)
    scritta(d, (540, 1790), '@marconicreation', font(52), (255, 230, 190), 5)
    scritta(d, (540, 92), testata, font(44), 'white', 6)
    return img

def cartello_luogo(img, t, lu):
    """Cartello del borgo nei primi secondi (Robi 31/12): nome + provincia/regione, entra da sinistra."""
    t0 = lu.get('da', 0.3); dur = lu.get('durata', 3.0)
    if not (t0 <= t < t0 + dur): return
    d = ImageDraw.Draw(img); u = min(1, (t - t0) / 0.3, (t0 + dur - t) / 0.3); x = int((1 - u) ** 2 * -1100)
    nome = lu['nome'].upper(); fz = 92
    while fz > 50 and d.textlength(nome, font=font(fz)) > 860: fz -= 3
    d.rounded_rectangle((60 + x, 200, 1020 + x, 420), 36, fill=(215, 70, 50), outline='white', width=7)
    scritta(d, (540 + x, 280), nome, font(fz), 'white', 8)
    if lu.get('dove'): scritta(d, (540 + x, 372), lu['dove'], font(50), (255, 235, 200), 6)

def cartello_scelta(bg, ch, t, testata):
    if ch.get('tappa'): return cartello_tappa(bg, ch, t, testata)
    img = bg.copy(); d = ImageDraw.Draw(img)
    e = min(1, t / 0.3); dy = int((1 - e) ** 2 * -260)
    scritta(d, (540, 470 + dy), 'DECIDETE VOI', font(132), GIALLO, 12)
    for j, (lett, y, col) in enumerate((('A', 860, (40, 120, 210)), ('B', 1150, (215, 70, 50)))):
        u = min(1, max(0, (t - 0.25 - 0.2 * j) / 0.3)); x = int((1 - u) ** 2 * (1200 if j else -1200))
        d.rounded_rectangle((70 + x, y - 110, 1010 + x, y + 110), 40, fill=col, outline='white', width=8)
        d.ellipse((100 + x, y - 80, 260 + x, y + 80), fill='white')
        scritta(d, (180 + x, y + 6), lett, font(120), col, 0)
        testo = ch[lett]; fz = 64
        righe = testo.split(': ', 1) if ': ' in testo else [testo]
        while fz > 36 and max(d.textlength(r, font=font(fz)) for r in righe) > 690: fz -= 2
        if len(righe) == 2:
            scritta(d, (640 + x, y - 34), righe[0], font(fz + 10), 'white', 7)
            scritta(d, (640 + x, y + 46), righe[1], font(fz - 8), 'white', 6)
        else: scritta(d, (640 + x, y + 6), righe[0], font(fz), 'white', 7)
    sotto = ch.get('sotto', 'Scrivete A o B nei commenti\ndomani alle 13 si parte!')
    d.multiline_text((540, 1460), sotto, font=font(62), fill='white', anchor='mm', align='center', stroke_width=7, stroke_fill='black', spacing=14)
    scritta(d, (540, 1790), '@marconicreation', font(52), (255, 230, 190), 5)
    scritta(d, (540, 92), testata, font(44), 'white', 6)
    return img

_VIGNETTA = {}
def tono_pillola(img):
    """Pillola "LO SAPEVATE?": altro tono, come un documentario d'epoca (colori caldi seppia + vignettatura)."""
    import numpy as np
    a = np.asarray(img).astype(np.float32)
    g = a @ np.array([0.299, 0.587, 0.114], np.float32)
    sep = np.stack([g * 1.07 + 18, g * 0.93 + 8, g * 0.72], -1)
    a = a * 0.35 + sep * 0.65
    if 'v' not in _VIGNETTA:
        yy, xx = np.mgrid[0:1920, 0:1080]; r = np.sqrt(((xx - 540) / 540) ** 2 + ((yy - 960) / 960) ** 2)
        _VIGNETTA['v'] = np.clip(1.25 - 0.55 * r, 0.45, 1)[..., None].astype(np.float32)
    return Image.fromarray(np.clip(a * _VIGNETTA['v'], 0, 255).astype('uint8'))

def render(scene, ep, out_mp4, voce):
    REG = regia(scene, ep.get('numero', 0)); PAROLE = EC.parole_a_tempo(scene)
    testata = ep.get('testata', f"DECIDETE VOI · EP. {ep['numero']}")
    TOT = sum(s['_dur'] for s in scene); N = int(round(TOT * FPS))
    ult = [s for s in scene if s['chi'] in E.VOCI_ID and s.get('_bocche')]
    ULTIMA = (ult[-1]['_t0'], ult[-1]['_t0'] + ult[-1]['_dur']) if ult else None
    ch = ep.get('scelta'); bg = None
    if ch:
        n = ch.get('clip') or next(x[2] for x in reversed(REG) if x[2])
        f = fotogrammi(n)[min(len(fotogrammi(n)) - 1, info(n).get('a', 95))]
        bg = Image.fromarray(f).resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.GaussianBlur(14))
        bg = Image.blend(bg, Image.new('RGB', bg.size, (20, 14, 30)), 0.45)
    tmp = out_mp4 + '.video.mp4'
    enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', tmp], stdin=subprocess.PIPE)
    for fr in range(N):
        t = fr / FPS
        sh_ = next((q for q in REG if q[0] <= t < q[1]), REG[-1])
        t0, t1, nome, inizio = sh_
        if nome is None:
            sc = next(x for x in scene if x['chi'] == 'CARTELLO')
            img = cartello_scelta(bg, ch, t - sc['_t0'], testata) if ch else Image.new('RGB', (1080, 1920))
        else:
            scn = next((x for x in scene if x['_t0'] <= t < x['_t0'] + x['_dur']), {})
            f = frame_clip(nome, inizio, int((t - t0) * FPS), t, scn.get('fuori', ep.get('fuori')))
            # CINEPRESA che si muove (Robi 30/12): ogni inquadratura ha il suo movimento, piu' un leggero "a mano"
            k = REG.index(sh_); mov = MOSSE[(k * 3 + ep.get('numero', 0)) % len(MOSSE)]
            u = min(1, (t - t0) / max(0.5, t1 - t0)); u = u * u * (3 - 2 * u)
            z, px, py = 1.16, 0.5, 0.45
            if mov == 'avanti': z = 1.03 + 0.10 * u
            elif mov == 'indietro': z = 1.13 - 0.09 * u
            elif mov == 'destra': px = 0.15 + 0.7 * u
            elif mov == 'sinistra': px = 0.85 - 0.7 * u
            elif mov == 'su': py = 0.85 - 0.7 * u
            elif mov == 'giu': py = 0.15 + 0.7 * u
            if ULTIMA and ULTIMA[0] <= t < ULTIMA[1]: z *= 1 + 0.10 * min(1, (t - ULTIMA[0]) / 0.12)   # zoom di colpo sull'ultima battuta
            sc = next((x for x in scene if x['_t0'] <= t < x['_t0'] + x['_dur']), None); scuoti = 0
            if sc and sc['chi'] in E.VOCI_ID and EC.urla(sc.get('testo') or '') and t - sc['_t0'] < 0.3:
                scuoti = (1 - (t - sc['_t0']) / 0.3) * (10 if sc['chi'] == 'GEREMIA' else 7)
            if sc and sc.get('scossa') and t - sc['_t0'] < 0.5: scuoti = (1 - (t - sc['_t0']) / 0.5) * 14
            mano = 2.5 if info(nome).get('dove') == 'cabina' else 1.2                                  # camper che vibra
            h, w = f.shape[:2]; cw, chh = w / z, h / z
            x0 = (w - cw) * px + math.sin(t * 90) * scuoti + math.sin(t * 2.3) * mano + math.sin(t * 13.1) * mano * 0.4
            y0 = (h - chh) * py + math.cos(t * 77) * scuoti + math.cos(t * 1.7) * mano + math.sin(t * 17.3) * mano * 0.5
            x0 = max(0, min(w - cw, x0)); y0 = max(0, min(h - chh, y0))
            img = Image.fromarray(f[int(y0):int(y0 + chh), int(x0):int(x0 + cw)]).resize((1080, 1920), Image.LANCZOS)
            if sc and sc.get('pillola'): img = tono_pillola(img)
            d = ImageDraw.Draw(img); scritta(d, (540, 92), testata, font(44), 'white', 6)
            if sc and sc.get('pillola'): scritta(d, (540, 170), 'LO SAPEVATE?', font(64), (255, 214, 0), 7)
            if ep.get('luogo'): cartello_luogo(img, t, ep['luogo'])
            EC.sottotitoli(img, t, PAROLE)
        enc.stdin.write(img.tobytes())
        if fr % 120 == 0: print(f'{fr}/{N}', flush=True)
    enc.stdin.close(); enc.wait()
    import canzone
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp]
    if voce:
        cmd += ['-i', voce, '-ss', str(canzone.INIZIO), '-i', canzone.FILE, '-filter_complex',
                '[1:a]aformat=channel_layouts=stereo:sample_rates=44100,volume=1.6,apad,asplit[v1][v2];'
                f"[2:a]aformat=channel_layouts=stereo:sample_rates=44100,volume='{volume_canzone(scene)}':eval=frame[m];"
                '[m][v1]sidechaincompress=threshold=0.05:ratio=6:attack=20:release=300[md];[md][v2]amix=inputs=2:duration=shortest:normalize=0,'
                f'afade=t=out:st={TOT - 1.2:.2f}:d=1.2[a]', '-map', '0:v', '-map', '[a]']
    else:
        cmd += ['-ss', str(canzone.INIZIO), '-i', canzone.FILE, '-map', '0:v', '-map', '1:a', '-af', f'volume=0.6,afade=t=out:st={TOT - 1.2:.2f}:d=1.2']
    cmd += ['-t', f'{TOT:.3f}', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', out_mp4]
    subprocess.run(cmd, check=True); os.remove(tmp)
    return REG

def pillola_tempi(scene):
    """Inizio e fine della pillola (scene con "pillola": true), o None."""
    p = [x for x in scene if x.get('pillola')]
    return (p[0]['_t0'], p[-1]['_t0'] + p[-1]['_dur']) if p else None

def volume_canzone(scene):
    """La canzone tace durante la pillola (al suo posto c'è la musica della pillola)."""
    pt = pillola_tempi(scene)
    if not pt: return '0.30'
    a, b = pt
    return f'0.30*(1-between(t,{a:.2f},{b:.2f}))+0.30*between(t,{a - 0.3:.2f},{a:.2f})*({a:.2f}-t)/0.3+0.30*between(t,{b:.2f},{b + 0.4:.2f})*(t-{b:.2f})/0.4-0.30*between(t,{b:.2f},{b + 0.4:.2f})'

def effetti(scene, REG):
    """Swoosh sui cambi di scena, colpo quando Geremia urla, effetti scritti nel json, risata dopo l'ultima battuta di Bronco."""
    out = []
    for i, s in enumerate(scene):
        t = s['_t0']; testo = s.get('testo') or ''
        if i > 0 and s['chi'] not in ('CARTELLO',) and not s.get('effetti'): out.append((max(0, t - 0.12), 'swoosh', -15))
        if s['chi'] == 'GEREMIA' and EC.urla(testo): out.append((t + 0.12, 'colpo', -11))
        if s['chi'] == 'CARTELLO': out.append((t + 0.05, 'campanello', -8))
        for nome, dt, db in s.get('effetti', []): out.append((t + dt, nome, db))
    pt = pillola_tempi(scene)
    if pt: out.append((pt[0] + 1.6, 'pillola_musica', -7, pt[1] - pt[0] - 1.6))   # musica della pillola, si ferma col ritorno allo sketch
    fb = [s for s in scene if s['chi'] == 'BRONCO' and s.get('_voce') and not s.get('pillola')]
    if fb:
        s = fb[-1]; fine = s['_t0'] + E.attacco() + E.durata(s['_voce'])
        out += [(fine - 0.1, 'risata_media', -9)]
    return out

def mixa(video, lista, out):
    if not lista: shutil.copy(video, out); return
    ins, filt = ['-i', video], []
    for j, (t, nome, db, *lung) in enumerate(lista, 1):
        p = os.path.join(SUONI, nome + '.mp3')
        if not os.path.exists(p): p = os.path.join(E.EFFETTI, nome + '.mp3')
        ins += ['-i', p]; ms = int(max(0, t) * 1000)
        taglio = f'atrim=0:{lung[0]:.2f},afade=t=out:st={max(0, lung[0] - 0.4):.2f}:d=0.4,' if lung else ''
        filt.append(f'[{j}:a]aformat=channel_layouts=stereo:sample_rates=44100,{taglio}volume={db}dB,adelay={ms}|{ms}[e{j}]')
    mix = '[0:a]' + ''.join(f'[e{j}]' for j in range(1, len(lista) + 1))
    filt.append(f'{mix}amix=inputs={len(lista) + 1}:duration=first:normalize=0,volume=2dB,alimiter=limit=0.89:level=false[a]')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + ins + ['-filter_complex', ';'.join(filt), '-map', '0:v', '-map', '[a]',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', out], check=True)

if __name__ == '__main__':
    E.VELOCE['attivo'] = True
    E.VELOCE.update(tempo=1.0, attacco=0.15, coda=0.75)   # Robi 31/12: "troppo veloce" -> voci a velocità normale
    J, OUT = sys.argv[1], sys.argv[2]; VOCI = sys.argv[3] if len(sys.argv) > 3 else None
    ep = json.load(open(J)); ep.setdefault('finale', False); ep.pop('cartello', None); ep.pop('loop', None)
    scene = E.scene_da_json(ep)
    grezze = ([ep['aggancio']] if ep.get('aggancio') else []) + ep['scene']
    scene = [s for s in scene if s['chi'] != 'CARTELLO']
    for s, g in zip(scene, grezze):
        for k in ('clip', 'durata', 'effetti', 'da', 'scossa', 'fuori', 'pillola'):
            if k in g: s[k] = g[k]
    if ep.get('scelta'): scene.append({'chi': 'CARTELLO', 'righe': [], 'testo': '', 'battute': ep['scelta'].get('durata', 4.0) / E.BAR})
    T = tempfile.mkdtemp()
    if VOCI: E.prepara_voci(scene, VOCI, os.path.join(T, 'voci')); E.adatta_battute(scene, VOCI)
    for s in scene:
        if s.get('durata'): s['battute'] = s['durata'] / E.BAR
        elif s['chi'] in E.VOCI_ID and not s.get('_voce') and s.get('testo') and s.get('parla', 1) != []:
            s['battute'] = EC.lettura(s['testo']) / E.BAR; s['_finta'] = True
    t = 0.0
    for s in scene:
        s['_t0'] = t; s['_dur'] = s['battute'] * E.BAR; t += s['_dur']
        if s.get('_voce'): s['_bocche'] = EC.bocche(s['_voce'], s['_t0'] + E.attacco(), T)
        elif s.get('_finta'): s['_bocche'] = EC.bocche_finte(s)
    voce = E.voce_unica(scene, VOCI, os.path.join(T, 'voci.mp3')) if VOCI else None
    REG = render(scene, ep, os.path.join(T, 'ep0.mp4'), voce)
    if os.environ.get('MOSTRA_REGIA'): print('\n'.join(f'{a:5.2f}-{b:5.2f} {n} da {i}' for a, b, n, i in REG))
    mixa(os.path.join(T, 'ep0.mp4'), effetti(scene, REG), OUT)
    print(OUT)
