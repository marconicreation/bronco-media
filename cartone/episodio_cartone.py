"""Monta una puntata (sitcom/episodi/epNN.json) come CARTONE ANIMATO 2D (strada A, Robi 1/12/2026):
personaggi ridisegnati a pezzi nello stile dei disegni originali, bocca che segue i fonemi della voce (Rhubarb Lip Sync),
piu' inquadrature per battuta (mezzo busto, primo piano, primissimo con scatto, due clienti insieme), braccia che si alzano
DAVANTI al corpo, scritte stile TikTok in Luckiest Guy, stesse voci/effetti/canzone/sigla delle puntate a pupazzi.

Uso (stesso giro della routine):
  python3 sitcom/ritagli/episodio_pupazzi.py --battute --veloce ep.json        -> battute da registrare (NN.mp3)
  python3 cartone/episodio_cartone.py --veloce ep.json uscita.mp4 cartella_voci
Giorni SENZA VOCI (Robi 3/12/2026, risparmio crediti ElevenLabs):
  python3 cartone/episodio_cartone.py --veloce --senza-voci ep.json uscita.mp4
  niente ElevenLabs: le scritte Luckiest Guy restano (a tempo di lettura), la bocca si muove mentre compaiono le parole,
  sotto c'e' la canzone; le voci fisse gia' registrate ("Vai col tango!", "Sciabadu'!") si sentono lo stesso (non costano).
Set: Bronco da solo dietro al bancone (bar.png); Geremia e Bartolomeo dal lato clienti (clienti.png, controcampo).
Rhubarb (gratis, licenza MIT) si scarica da solo in /tmp/rhubarb se manca."""
import sys, os, json, math, random, subprocess, tempfile, zipfile, urllib.request, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(REPO, 'sitcom', 'ritagli')); sys.path.insert(0, os.path.join(REPO, 'sitcom', 'musica'))
import rig
import episodio_pupazzi as E
import ospiti_bosco as OB
import clip_vere as CV
# CLIP VERE (Robi 29/12/2026): con --clip-vere Bronco e Geremia sono clip vere (Veo) con bocca a tempo, al posto dei pezzi
CLIP = {'attivo': False}
# OSPITI DAL BOSCO (Robi 4/12/2026): Torso, Stufo e Penta (cartoni di Robi) entrano uno alla volta. Hanno un'inquadratura tutta loro
# (sfondo lato clienti, senza Geremia e Bartolomeo); Stufo, una volta entrato, resta a svolazzare sopra i clienti.
OSPITI = set(E.OSPITI); PARLANO = set(E.VOCI_ID) | OSPITI
# posizioni nell'inquadratura dell'ospite (scala 1080) e punto da inquadrare nel primo piano
OSP_POS = {'TORSO': dict(x=430, y=1000, r=255), 'PENTA': dict(x=540, y=985, h=330), 'STUFO': dict(x=540, y=720, r=125)}
OSP_FUOCO = {'TORSO': (610, 830), 'PENTA': (540, 760), 'STUFO': (540, 720)}
OSP_BOCCA = {1: 0, 2: 1, 3: 1, 4: 2, 5: 1, 6: 1, 7: 1, 8: 2, 9: 0, 10: 0, 11: 2, 12: 0}

S = rig.S; W, H = int(1080 * S), int(1920 * S); FPS = 24
FONT = os.path.join(REPO, 'fonts', 'LuckiestGuy-Regular.ttf')
GIALLO = (255, 214, 40)
# posizione dei personaggi (centro alto del busto, scala 1080)
POS = {'BRONCO': (540, 850), 'GEREMIA': (300, 895), 'BARTOLOMEO': (780, 915)}
# espressione per le reazioni mute ("...") e per la risata dopo la battuta finale
REAZIONE = {'BRONCO': 12, 'GEREMIA': 12, 'BARTOLOMEO': 11}
# inquadrature: (zoom, centro x, centro y) a scala 1080. Zoom massimo 1.5 = risoluzione vera della tela (mai sgranato)
BANCO = {'WIDE': (1.0, 540, 960), 'MED': (1.22, 540, 860), 'CU': (1.42, 540, 720), 'ECU': (1.5, 540, 690)}
def CLIENTI(tipo, chi):
    x = POS.get(chi, (540, 0))[0]
    return {'DUE': (1.12, 540, 900), 'CU': (1.42, x, 780), 'ECU': (1.5, x, 750)}[tipo]

# ------------------------------------------------------------------ Rhubarb (bocche dai fonemi)
RH_URL = 'https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.14.0/Rhubarb-Lip-Sync-1.14.0-Linux.zip'
RHUB = {'A': 1, 'B': 2, 'C': 3, 'D': 4, 'E': 5, 'F': 6, 'G': 7, 'H': 8, 'X': 9}
def rhubarb():
    for p in (os.environ.get('RHUBARB'), shutil.which('rhubarb'), '/tmp/rhubarb/Rhubarb-Lip-Sync-1.14.0-Linux/rhubarb',
              '/tmp/claude-0/rh/Rhubarb-Lip-Sync-1.14.0-Linux/rhubarb'):
        if p and os.path.exists(p): return p
    os.makedirs('/tmp/rhubarb', exist_ok=True); z = '/tmp/rhubarb/rh.zip'
    subprocess.run(['curl', '-sL', '-o', z, RH_URL], check=True)
    zipfile.ZipFile(z).extractall('/tmp/rhubarb')
    p = '/tmp/rhubarb/Rhubarb-Lip-Sync-1.14.0-Linux/rhubarb'; os.chmod(p, 0o755)
    return p
def lettura(testo):
    """Secondi per leggere la battuta a schermo (scritte a gruppi di 3 parole), senza voce."""
    return max(1.8, min(6.5, 0.6 + 0.38 * len(testo.split())))
def bocche_finte(s):
    """Bocca che si muove parola per parola mentre compaiono le scritte (giorni senza voci)."""
    rnd = random.Random(s['testo']); parole = s['testo'].split()
    a, b = s['_t0'] + 0.12, s['_t0'] + s['_dur'] - 0.35; pesi = [len(w) + 2 for w in parole]; tot = sum(pesi); t = a; out = []
    for p in pesi:
        fine = t + (b - a) * p / tot; u = t
        while u < fine - 0.07:
            d = min(rnd.uniform(0.07, 0.12), fine - 0.06 - u)
            if d <= 0.02: break
            out.append((u, u + d, rnd.choice((1, 2, 3, 4, 5, 6, 3, 2)))); u += d
        out.append((u, fine, 9)); t = fine
    return out
def bocche(mp3, t0, tmp):
    """[(inizio, fine, numero testa)] in secondi assoluti (t0 = quando parte la voce)."""
    wav = os.path.join(tmp, os.path.basename(mp3) + '.wav'); js = wav + '.json'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', mp3, '-ac', '1', '-ar', '16000', wav], check=True)
    subprocess.run([rhubarb(), '-q', '-r', 'phonetic', '-f', 'json', '-o', js, wav], check=True)
    return [(t0 + c['start'], t0 + c['end'], RHUB[c['value']]) for c in json.load(open(js))['mouthCues']]

# ------------------------------------------------------------------ set (sfondo + bancone davanti)
def carica_set():
    bar = Image.open(os.path.join(HERE, 'bronco', 'bar.png')).convert('RGBA').resize((W, H), Image.LANCZOS)
    m = np.zeros((H, W), np.uint8)
    for x in range(W):
        m[int((1251 + 8 * ((x / S - 540) / 540) ** 2) * S):, x] = 255
    bar_fg = bar.copy(); bar_fg.putalpha(Image.fromarray(m))
    cli = Image.open(os.path.join(HERE, 'clienti.png')).convert('RGBA').resize((W, H), Image.LANCZOS)
    mk = Image.new('L', (W, H), 0); d = ImageDraw.Draw(mk); d.rectangle((0, int(1192 * S), W, H), fill=255)
    for poly in ([(0, 1068), (80, 1068), (76, 1192), (0, 1192)], [(80, 1095), (186, 1095), (172, 1245), (98, 1245)],
                 [(870, 1098), (984, 1098), (970, 1245), (888, 1245)], [(985, 1068), (1080, 1068), (1080, 1200), (992, 1200)],
                 [(0, 1180), (86, 1180), (86, 1200), (0, 1200)], [(990, 1180), (1080, 1180), (1080, 1200), (990, 1200)]):
        d.polygon([(x * S, y * S) for x, y in poly], fill=255)   # bicchieri e zuccheriere sul bancone stanno davanti
    cli_fg = cli.copy(); cli_fg.putalpha(mk)
    return {'BANCO': (bar, bar_fg, int(1240 * S)), 'CLIENTI': (cli, cli_fg, int(1060 * S))}

# ------------------------------------------------------------------ regia
def urla(testo): return '!' in testo or any(w.isupper() and len(w) > 2 for w in testo.split())
def regia(scene):
    """Lista di inquadrature [(t, set, tipo, chi)]: almeno un cambio per battuta, due se la battuta e' lunga."""
    out, nb, nc = [], 0, 0
    for i, s in enumerate(scene):
        t0, d, chi, testo = s['_t0'], s['_dur'], s['chi'], s.get('testo') or ''
        if chi == 'CARTELLO': out.append((t0, 'CARTELLO', None, None)); continue
        if chi in OSPITI:
            out.append((t0, 'OSPITE', 'WIDE', chi))
            if d > 1.6: out.append((t0 + min(1.0, d * 0.4), 'OSPITE', 'CU', chi))
            continue
        if chi in ('BRONCO', 'TRIO'):
            if s.get('tango') or chi == 'TRIO': out.append((t0, 'BANCO', 'WIDE', 'BRONCO')); continue
            if s.get('parla') == []: out.append((t0, 'BANCO', 'CU', 'BRONCO')); continue
            a = 'CU' if i == 0 else ['MED', 'CU'][nb % 2]; nb += 1
            out.append((t0, 'BANCO', a, 'BRONCO'))
            if d > 2.6: out.append((t0 + d * 0.52, 'BANCO', 'ECU' if urla(testo) else ('CU' if a == 'MED' else 'MED'), 'BRONCO'))
        else:
            if s.get('parla') == []: out.append((t0, 'CLIENTI', 'CU', chi)); continue
            a = 'CU' if i == 0 else ['DUE', 'CU'][nc % 2]; nc += 1
            out.append((t0, 'CLIENTI', a, chi))
            if d > 2.6: out.append((t0 + d * 0.52, 'CLIENTI', 'ECU' if urla(testo) else ('CU' if a == 'DUE' else 'DUE'), chi))
    return out

def liscio(t, a, b, ramp=0.18):
    if t < a or t > b: return 0.0
    u = min(1, (t - a) / ramp, (b - t) / ramp); return 0.5 - 0.5 * math.cos(math.pi * max(0, u))

# ------------------------------------------------------------------ scritte
_F = {}
def font(sz):
    if sz not in _F: _F[sz] = ImageFont.truetype(FONT, sz)
    return _F[sz]
def parole_a_tempo(scene):
    """[(t0, t1, gruppo di parole, indice parola attiva, urla)]: parole distribuite (per lettere) mentre la bocca si muove."""
    out = []
    for s in scene:
        cues = [c for c in s.get('_bocche', []) if c[2] != 9]
        testo = (s.get('testo') or '').split()
        if not cues or not testo or s['chi'] not in PARLANO: continue
        a, b = cues[0][0], cues[-1][1]; pesi = [len(w) + 2 for w in testo]; tot = sum(pesi); t = a; tempi = []
        for p in pesi: tempi.append((t, t + (b - a) * p / tot)); t += (b - a) * p / tot
        u = urla(s['testo'])
        for g0 in range(0, len(testo), 3):
            g = list(range(g0, min(g0 + 3, len(testo))))
            for k in g:
                fine = tempi[k][1] if k != g[-1] else min(tempi[k][1] + 0.3, s['_t0'] + s['_dur'])
                out.append((tempi[k][0], fine, [testo[j] for j in g], g.index(k), u))
    return out
def scritta(d, xy, testo, f, col, stroke):
    d.text(xy, testo, font=f, fill=col, anchor='mm', stroke_width=stroke, stroke_fill='black')
def sottotitoli(img, t, PAROLE):
    d = ImageDraw.Draw(img); rnd = random.Random(int(t * FPS))
    for a, b, gruppo, idx, u in PAROLE:
        if not (a <= t < b): continue
        sp = 44; fs0 = font(100); sz = [fs0.getbbox(w)[2] for w in gruppo]; tot = sum(sz) + sp * (len(gruppo) - 1) + 0.18 * max(sz)
        k = 1.0 if tot < 1000 else 1000 / tot
        fs, fa = font(int(100 * k)), font(int(118 * k))
        pop = min(1, (t - a) / 0.08); fa = font(int(118 * k * (0.85 + 0.15 * pop)))
        ff = [fa if j == idx else fs for j in range(len(gruppo))]
        sz = [ff[j].getbbox(w)[2] for j, w in enumerate(gruppo)]; tot = sum(sz) + sp * (len(gruppo) - 1); x = (1080 - tot) / 2
        for j, w in enumerate(gruppo):
            att = j == idx; tr = 4 if (att and u) else (2 if att else 1)
            dx, dy = rnd.randint(-tr, tr), rnd.randint(-tr, tr); f = ff[j]
            scritta(d, (x + sz[j] / 2 + dx, 1480 + dy), w, f, GIALLO if att else 'white', 11 if att else 9)
            x += sz[j] + sp
        break
def testata_e_bollino(img, testata, avvento):
    d = ImageDraw.Draw(img)
    scritta(d, (540, 92), testata, font(44), 'white', 6)
    if avvento:
        k = 25 - int(avvento); txt = 'VIGILIA!' if k == 1 else f'-{k} A NATALE'; f = font(46)
        tw = d.textlength(txt, font=f) + 50
        d.rounded_rectangle((1080 - 28 - tw, 140, 1052, 214), 36, fill=(194, 30, 36), outline=(255, 240, 215), width=5)
        scritta(d, (1080 - 28 - tw / 2, 179), txt, f, 'white', 3)

# ------------------------------------------------------------------ fotogrammi
def stato(chi, t, scene, gesti, tango_t):
    """(testa, parla, gesto) del personaggio al tempo t."""
    for s in scene:
        if s['chi'] == chi:
            for a, b, v in s.get('_bocche', []):
                if a <= t < b: return v, v != 9, gesto_al(chi, t, gesti)
    for s in scene:
        if s['chi'] == chi and s.get('parla') == [] and s['_t0'] <= t < s['_t0'] + s['_dur']:
            return REAZIONE[chi], False, (0, 0)
    for a, b in tango_t:
        if a <= t < b and chi != 'BRONCO': return 11, False, (0, 0)    # gli altri ridono dopo la battuta finale
    if ammicca(chi, t): return 10, False, gesto_al(chi, t, gesti)
    return 9, False, gesto_al(chi, t, gesti)
_AMM = {}
def ammicca(chi, t):
    """Occhi chiusi a intervalli casuali (2-5 s), ogni tanto un doppio battito: meno meccanico del ritmo fisso."""
    if chi not in _AMM:
        r = random.Random(chi); tt, L = r.uniform(0.3, 2.0), []
        while tt < 600:
            L.append(tt)
            if r.random() < 0.25: L.append(tt + 0.26)
            tt += r.uniform(2.0, 5.0)
        _AMM[chi] = L
    return any(a <= t < a + 0.12 for a in _AMM[chi] if a <= t + 0.2 and a > t - 0.2)
def parla_ora(t, scene):
    """Chi sta parlando adesso (per far reagire chi ascolta) e da quanto ha cominciato la battuta."""
    for s in scene:
        cues = [c for c in s.get('_bocche', []) if c[2] != 9]
        if cues and cues[0][0] <= t < cues[-1][1]: return s['chi'], t - cues[0][0]
    return None, 9.0
def bocca_ospite(chi, t, scene):
    for s in scene:
        if s['chi'] == chi:
            for a, b, v in s.get('_bocche', []):
                if a <= t < b: return v
    return 9
def gesto_al(chi, t, gesti):
    gD = gS = 0.0
    for c, a, b, lato, amax in gesti:
        if c != chi: continue
        v = amax * liscio(t, a, b)
        if lato in ('D', 'E'): gD = max(gD, v)
        if lato in ('S', 'E'): gS = max(gS, v)
    return gD, gS
def piano_gesti(scene):
    """Braccio alzato sulle battute con ! o ? o lunghe: Bronco alterna i lati, Geremia punta il dito, Bartolomeo alza lo zoccolo."""
    out, nb = [], 0
    for s in scene:
        chi = s['chi']; cues = [c for c in s.get('_bocche', []) if c[2] != 9]
        if chi not in E.VOCI_ID or not cues: continue
        a, b = cues[0][0] + 0.1, cues[-1][1]; testo = s.get('testo') or ''
        if s.get('tango'): out.append((chi, a - 0.1, b + 0.8, 'E', 160)); continue
        forte = '!' in testo or '?' in testo or len(testo) > 34
        amp = 150 if forte else 70 + (len(testo) % 3) * 8      # Robi 28/12: movimenti in ogni battuta, non solo nelle forti
        if chi == 'BRONCO': out.append((chi, a, b, 'DS'[nb % 2], amp)); nb += 1
        elif chi == 'GEREMIA': out.append((chi, a, b, 'D' if forte else 'DS'[nb % 2], amp)); nb += 1
        else: out.append((chi, a, b, 'S', amp - 10))
    return out

def render_video(scene, out_mp4, testata, avvento, voce):
    # DUO (Robi 28/12): dopo l'addio di Bartolomeo, se nella puntata non parla, dal lato clienti c'e' solo Geremia, al centro
    cast = ('GEREMIA', 'BARTOLOMEO') if any(s['chi'] == 'BARTOLOMEO' for s in scene) else ('GEREMIA',)
    if cast == ('GEREMIA',): POS['GEREMIA'] = (540, 895)
    SET = carica_set(); INQ = regia(scene); PAROLE = parole_a_tempo(scene); GESTI = piano_gesti(scene)
    fin = [s for s in scene if s['chi'] == 'BRONCO' and s.get('_bocche') and not s.get('finale')]
    tango_t = [(fin[-1]['_bocche'][-1][1] + 0.2, fin[-1]['_bocche'][-1][1] + 2.2)] if fin else []
    TOT = sum(s['_dur'] for s in scene); N = int(round(TOT * FPS))
    ult = [s for s in scene if s['chi'] in PARLANO and [c for c in s.get('_bocche', []) if c[2] != 9]]
    ULTIMA = (ult[-1]['_t0'], ult[-1]['_t0'] + ult[-1]['_dur']) if ult else None
    stufo_dal = next((s['_t0'] + s['_dur'] for s in scene if s['chi'] == 'STUFO'), None)
    cartello_bg = Image.open(os.path.join(HERE, 'bronco', 'bar.png')).convert('RGB').resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.GaussianBlur(16))
    cartello_bg = Image.blend(cartello_bg, Image.new('RGB', cartello_bg.size, (40, 22, 12)), 0.4)
    usa_clip = CLIP['attivo'] and cast == ('GEREMIA',)
    CVS = CV.regia(scene, testata) if usa_clip else []
    if os.environ.get('MOSTRA_REGIA'): print('\n'.join(f'{a:5.2f}-{b:5.2f} {b-a:4.2f} {c} {t[0] if t else ""} {t[1][0] if t else ""}' for a, b, c, t, _ in CVS))
    tmp_mp4 = out_mp4 + '.video.mp4'
    enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', tmp_mp4], stdin=subprocess.PIPE)
    for fr in range(N):
        t = fr / FPS
        cur = INQ[0]
        for q in INQ:
            if q[0] <= t + 1e-6: cur = q
        ts, set_, tipo, chi_q = cur
        if set_ == 'CARTELLO':
            s = next(x for x in scene if x['chi'] == 'CARTELLO' and abs(x['_t0'] - ts) < 1e-3)
            img = cartello_bg.copy(); d = ImageDraw.Draw(img); u = t - ts
            e = min(1, u / 0.35); dy = int((1 - e) ** 2 * -300)
            d.multiline_text((540, 820 + dy), '\n'.join(s['righe']), font=font(150), fill=GIALLO, anchor='mm', align='center', stroke_width=12, stroke_fill='black', spacing=10)
            if s.get('sotto'):
                # rimpicciolisce la scritta finche' la riga piu' lunga sta nei 1000 px (titoli di saga lunghi)
                fz = 70
                while fz > 40 and max(d.textlength(r, font=font(fz)) for r in s['sotto'].split('\n')) + 14 > 1000: fz -= 2
                d.multiline_text((540, 1180), s['sotto'], font=font(fz), fill='white', anchor='mm', align='center', stroke_width=7, stroke_fill='black', spacing=12)
            scritta(d, (540, 1790), '@marconicreation', font(52), (255, 230, 190), 5)
            testata_e_bollino(img, testata, avvento)
        elif usa_clip and any(a <= t < b and c for a, b, c, _, _ in CVS):
            sh_ = next(q for q in CVS if q[0] <= t < q[1] and q[2])
            fr_ = CV.fotogramma(sh_, t)
            z = 1 + 0.035 * min(1, (t - sh_[0]) / 3.0)                          # lenta spinta in avanti
            if ULTIMA and ULTIMA[0] <= t < ULTIMA[1]: z *= 1 + 0.10 * min(1, (t - ULTIMA[0]) / 0.12)   # zoom d'impatto finale
            sh = 0
            sc_now = next((x for x in scene if x['_t0'] <= t < x['_t0'] + x['_dur']), None)
            if sc_now and sc_now['chi'] in ('GEREMIA', 'BRONCO') and urla(sc_now.get('testo') or '') and t - sc_now['_t0'] < 0.3:
                sh = (1 - (t - sc_now['_t0']) / 0.3) * (9 if sc_now['chi'] == 'GEREMIA' else 6)
            h_, w_ = fr_.shape[:2]; cw, ch = w_ / z, h_ / z
            x0 = (w_ - cw) / 2 + math.sin(t * 90) * sh; y0 = (h_ - ch) * 0.4 + math.cos(t * 77) * sh
            x0 = max(0, min(w_ - cw, x0)); y0 = max(0, min(h_ - ch, y0))
            img = Image.fromarray(fr_[int(y0):int(y0 + ch), int(x0):int(x0 + cw)]).resize((1080, 1920), Image.LANCZOS)
            testata_e_bollino(img, testata, avvento)
            sottotitoli(img, t, PAROLE)
        elif set_ == 'OSPITE':
            bg, fg, ytop = SET['CLIENTI']; c = bg.copy(); P = OSP_POS[chi_q]; k = rig.S
            b = OSP_BOCCA.get(bocca_ospite(chi_q, t, scene), 0); occ = ((t + 0.7) % 3.3) >= 0.13
            if chi_q == 'STUFO': OB.stufo(c, P['x'] * k, P['y'] * k, P['r'] * k, t, bocca=b, occhi=occ)
            elif chi_q == 'TORSO': OB.torso(c, P['x'] * k, P['y'] * k, P['r'] * k, t, bocca=b, occhi=occ)
            else: OB.penta(c, P['x'] * k, P['y'] * k, P['h'] * k, t, bocca=b, occhi=occ, gesto=1.0 if b else 0.0)
            c.alpha_composite(fg, (0, ytop), (0, ytop))
            z, fx, fy = (1.12, 540, 900) if tipo == 'WIDE' else (1.42,) + OSP_FUOCO[chi_q]
            cw, ch = W / z, H / z
            x0 = max(0, min(W - cw, fx * S - cw / 2)); y0 = max(0, min(H - ch, fy * S - ch / 2))
            img = c.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).convert('RGB').resize((1080, 1920), Image.LANCZOS)
            testata_e_bollino(img, testata, avvento)
            sottotitoli(img, t, PAROLE)
        else:
            bg, fg, ytop = SET[set_]; c = bg.copy()
            if set_ == 'CLIENTI' and stufo_dal is not None and t >= stufo_dal:   # Stufo, entrato, svolazza sopra i clienti
                OB.stufo(c, 540 * S, (420 + math.sin(t * 0.9) * 20) * S, 80 * S, t, bocca=0, occhi=((t + 0.7) % 3.3) >= 0.13)
            chi_parla, da_quanto = parla_ora(t, scene)
            for chi in (('BRONCO',) if set_ == 'BANCO' else cast):
                v, parla, g = stato(chi, t, scene, GESTI, tango_t)
                sl = math.sin(math.pi * min(1, da_quanto / 0.35)) if (parla and chi == chi_parla) else 0.0
                rig.disegna(c, chi, POS[chi][0], POS[chi][1], t, testa=v, parla=parla, gesto=g,
                            ascolta=(not parla and chi_parla is not None and chi_parla != chi), slancio=sl)
            c.alpha_composite(fg, (0, ytop), (0, ytop))
            z, fx, fy = BANCO[tipo] if set_ == 'BANCO' else CLIENTI(tipo, chi_q)
            if tipo == 'ECU': z = 1.3 + 0.2 * min(1, (t - ts) / 0.1)        # piccolo scatto in avanti
            z *= 1 + 0.035 * min(1, (t - ts) / 3.0)                         # Robi 28/12: lenta spinta in avanti in ogni inquadratura
            if ULTIMA and ULTIMA[0] <= t < ULTIMA[1]:                        # zoom d'impatto sulla battuta finale
                z *= 1 + 0.12 * min(1, (t - ULTIMA[0]) / 0.12)
            sh = 0
            sc_now = next((s for s in scene if s['_t0'] <= t < s['_t0'] + s['_dur']), None)
            if sc_now and sc_now['chi'] in ('GEREMIA', 'BRONCO') and urla(sc_now.get('testo') or '') and t - sc_now['_t0'] < 0.3:
                sh = (1 - (t - sc_now['_t0']) / 0.3) * (14 if sc_now['chi'] == 'GEREMIA' else 9) * S   # scossone quando urlano
            cw, ch = W / z, H / z
            x0 = max(0, min(W - cw, fx * S - cw / 2 + math.sin(t * 90) * sh)); y0 = max(0, min(H - ch, fy * S - ch / 2 + math.cos(t * 77) * sh))
            img = c.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).convert('RGB').resize((1080, 1920), Image.LANCZOS)
            testata_e_bollino(img, testata, avvento)
            sottotitoli(img, t, PAROLE)
        enc.stdin.write(img.tobytes())
        if fr % 96 == 0: print(f'{fr}/{N}', flush=True)
    enc.stdin.close(); enc.wait()
    # audio: voci + canzone di Robi abbassata quando parlano (come le puntate a pupazzi)
    import canzone
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp_mp4]
    if voce:
        cmd += ['-i', voce, '-ss', str(canzone.INIZIO), '-i', canzone.FILE, '-filter_complex',
                '[1:a]aformat=channel_layouts=stereo:sample_rates=44100,volume=1.6,asplit[v1][v2];'
                '[2:a]aformat=channel_layouts=stereo:sample_rates=44100,volume=0.35[m];'
                '[m][v1]sidechaincompress=threshold=0.05:ratio=6:attack=20:release=300[md];[md][v2]amix=inputs=2:normalize=0,'
                f'afade=t=out:st={TOT - 1.2:.2f}:d=1.2[a]', '-map', '0:v', '-map', '[a]']
    else:
        cmd += ['-ss', str(canzone.INIZIO), '-i', canzone.FILE, '-map', '0:v', '-map', '1:a', '-af', f'afade=t=out:st={TOT - 1.2:.2f}:d=1.2']
    cmd += ['-t', f'{TOT:.3f}', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', out_mp4]
    subprocess.run(cmd, check=True); os.remove(tmp_mp4)

if __name__ == '__main__':
    if '--veloce' in sys.argv: E.VELOCE['attivo'] = True; sys.argv.remove('--veloce')
    if '--clip-vere' in sys.argv: CLIP['attivo'] = True; sys.argv.remove('--clip-vere')
    if '--clip-corte' in sys.argv: CV.CORTE['attivo'] = True; sys.argv.remove('--clip-corte')
    SENZA = '--senza-voci' in sys.argv
    if SENZA: sys.argv.remove('--senza-voci')
    J, OUT = sys.argv[1], sys.argv[2]; VOCI = sys.argv[3] if len(sys.argv) > 3 and not SENZA else None
    ep = json.load(open(J)); scene = E.scene_da_json(ep); T = tempfile.mkdtemp()
    if SENZA:   # solo le voci fisse gia' registrate (gratis); le altre battute si leggono
        VOCI = E.prepara_voci(scene, os.path.join(T, 'vuota'), os.path.join(T, 'voci'), avvisa=False); E.adatta_battute(scene, VOCI)
        for s in scene:
            if s['chi'] in PARLANO and s['testo'] and not s.get('_voce') and s.get('parla', 1) != []:
                s['battute'] = lettura(s['testo']) / E.BAR; s['_finta'] = True
    elif VOCI: VOCI = E.prepara_voci(scene, VOCI, os.path.join(T, 'voci')); E.adatta_battute(scene, VOCI)
    for s in scene:   # Torso e Penta senza voce (o Stufo senza file): parlano a scritte, a tempo di lettura
        if s['chi'] in OSPITI and s['testo'] and not s.get('_voce') and s.get('parla', 1) != []:
            s['battute'] = lettura(s['testo']) / E.BAR; s['_finta'] = True
    t = 0.0
    for s in scene:
        s['_t0'] = t; s['_dur'] = s['battute'] * E.BAR; t += s['_dur']
        if s.get('_voce'): s['_bocche'] = bocche(s['_voce'], s['_t0'] + E.attacco(), T)
        elif s.get('_finta'): s['_bocche'] = bocche_finte(s)
    voce = E.voce_unica(scene, VOCI, os.path.join(T, 'voci.mp3')) if VOCI else None
    testata = f"AL BANCONE DI BRONCO · EP. {ep['numero']}"
    if ep.get('saga'): testata += f" · PARTE {ep['saga']['parte']}/{ep['saga']['di']}"
    render_video(scene, os.path.join(T, 'ep0.mp4'), testata, ep.get('avvento'), voce)
    E.mixa_effetti(os.path.join(T, 'ep0.mp4'), E.effetti(scene), os.path.join(T, 'ep.mp4'))
    if ep.get('sigla', True) is False or ep.get('loop'):   # Robi 28/12: video che riparte da capo, niente sigla in coda
        shutil.copy(os.path.join(T, 'ep.mp4'), os.path.join(T, 'full.mp4'))
    else:
        subprocess.run(['python3', os.path.join(REPO, 'sitcom', 'sigla', 'sigla.py'), '--accoda', os.path.join(T, 'ep.mp4'), os.path.join(T, 'full.mp4')], check=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(T, 'full.mp4'), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', OUT], check=True)
    print(OUT)
