"""PROVA (Robi 4/12/2026): Torso, Stufo e lo strano Penta, dai cartoni di Robi di 10 anni fa, entrano al bar di Bronco.
Voci = le registrazioni originali di Robi ritagliate dai vecchi episodi (cartone/ospiti_bosco/voci/), 0 crediti.
Bronco chiude con una scritta (bocca a tempo di lettura, nessuna voce nuova).
Uso: python3 cartone/prova_ospiti.py uscita.mp4"""
import sys, os, math, random, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import episodio_cartone as EC
import ospiti_bosco as OB
import rig
E = EC.E; S = EC.S; W, H, FPS = EC.W, EC.H, EC.FPS
VOCI = os.path.join(HERE, 'ospiti_bosco', 'voci')

# posizioni a scala 1080 (lato clienti): Torso a sinistra, Penta a destra, Stufo che svolazza sopra
TORSO = dict(x=250, y=1060, r=230)       # testa a circa (415, 880)
PENTA = dict(x=800, y=1010, h=310)       # testa a circa (800, 755)
STUFO = dict(x=520, y=470, r=105)
FUOCO = {'TORSO': (415, 860), 'PENTA': (800, 790), 'STUFO': (520, 520)}
FINESTRA = (965, 430)

SCENE = [
    dict(chi='CARTELLO', righe=['OSPITI', 'DAL BOSCO!'], sotto='Torso, Stufo e lo strano Penta\ndai cartoni di MC di 10 anni fa', dur=2.6),
    dict(chi='PENTA', voce='penta_devo_dire_una_cosa', testo='Ehi ragazzi, vi devo dire una cosa!'),
    dict(chi='PENTA', voce='penta_tornare_pianeta', testo='Devo tornare assolutamente al mio pianeta!'),
    dict(chi='STUFO', voce='stufo_cosa_ci_devi_tornare', testo='Pianeta? Cosa? Cosa ci devi tornare a fare?'),
    dict(chi='PENTA', voce='penta_pentolino_fuoco', testo='Ho lasciato il pentolino sul fuoco!'),
    dict(chi='TORSO', voce='torso_darti_una_mano', testo='Ma noi come facciamo a darti una mano?'),
    dict(chi='PENTA', voce='penta_ecco_astronave', testo='Ed ecco qua la mia astronave!', inq='FINESTRA'),
    dict(chi='STUFO', voce='stufo_pentola_spaghetti', testo='A me mi sembra più una pentola per bollire gli spaghetti!'),
    dict(chi='BRONCO', testo="Pentola? Allora stasera spaghetti pe' tutti!"),
]
APRI = {'X': 0, 'A': 0, 'B': 1, 'C': 1, 'D': 2, 'E': 1, 'F': 1, 'G': 1, 'H': 2}

def bocche_ospite(mp3, t0, tmp):
    wav = os.path.join(tmp, os.path.basename(mp3) + '.wav'); js = wav + '.json'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', mp3, '-ac', '1', '-ar', '16000', wav], check=True)
    subprocess.run([EC.rhubarb(), '-q', '-r', 'phonetic', '-f', 'json', '-o', js, wav], check=True)
    import json
    return [(t0 + c['start'], t0 + c['end'], APRI[c['value']]) for c in json.load(open(js))['mouthCues']]

def durata(f): return E.durata(f)

def prepara(tmp):
    t = 0.0
    for s in SCENE:
        s['_t0'] = t
        if s.get('voce'):
            f = os.path.join(VOCI, s['voce'] + '.mp3'); s['_voce'] = f
            s['_dur'] = 0.12 + durata(f) + 0.3
            s['_bocche'] = bocche_ospite(f, t + 0.12, tmp)
        elif s['chi'] == 'BRONCO':
            s['_dur'] = EC.lettura(s['testo']) + 2.2          # + risate alla fine
            s['_bocche'] = EC.bocche_finte(dict(s, _dur=EC.lettura(s['testo'])))
        else: s['_dur'] = s['dur']
        t += s['_dur']
    return t

def parole(scene):
    out = []
    for s in scene:
        cues = [c for c in s.get('_bocche', []) if (c[2] != 9 if s['chi'] == 'BRONCO' else c[2] != 0)]
        testo = (s.get('testo') or '').split()
        if not cues or not testo: continue
        a, b = s['_t0'] + 0.1, max(c[1] for c in cues); pesi = [len(w) + 2 for w in testo]; tot = sum(pesi); t = a; tempi = []
        for p in pesi: tempi.append((t, t + (b - a) * p / tot)); t += (b - a) * p / tot
        u = EC.urla(s['testo'])
        for g0 in range(0, len(testo), 3):
            g = list(range(g0, min(g0 + 3, len(testo))))
            for k in g:
                fine = tempi[k][1] if k != g[-1] else min(tempi[k][1] + 0.3, s['_t0'] + s['_dur'])
                out.append((tempi[k][0], fine, [testo[j] for j in g], g.index(k), u))
    return out

def bocca_al(chi, t):
    for s in SCENE:
        if s['chi'] == chi:
            for a, b, v in s.get('_bocche', []):
                if a <= t < b: return v
    return 0 if chi != 'BRONCO' else 9

def occhi(chi, t):
    fase = {'TORSO': 0.4, 'PENTA': 1.3, 'STUFO': 2.2}[chi]
    return ((t + fase) % 3.3) >= 0.13

def ufo(c, t, t_arrivo):
    """Astronave (piatto grigio con cupola) che scende fuori dalla finestra."""
    d = ImageDraw.Draw(c); u = max(0.0, min(1.0, (t - t_arrivo) / 1.2)); e = 1 - (1 - u) ** 3
    x, y, r = FINESTRA[0] * S, (120 + e * 300) * S + math.sin(t * 6) * 4 * S, 80 * S
    w = max(3, int(5 * S))
    d.ellipse((x - 0.55 * r, y - 0.75 * r, x + 0.55 * r, y + 0.15 * r), fill=(250, 250, 250), outline='black', width=w)
    d.ellipse((x - r, y - 0.35 * r, x + r, y + 0.45 * r), fill=(110, 110, 110), outline='black', width=w)
    d.ellipse((x - r, y - 0.35 * r, x + r, y + 0.2 * r), fill=(195, 195, 195), outline='black', width=w)
    d.ellipse((x - 0.55 * r, y - 0.75 * r, x + 0.55 * r, y - 0.05 * r), fill=(250, 250, 250), outline='black', width=w)
    for sx in (-0.7, 0.7):
        d.line((x + sx * 0.8 * r, y + 0.35 * r, x + sx * r, y + 0.7 * r), fill='black', width=w)
        d.ellipse((x + sx * r - 0.14 * r, y + 0.62 * r, x + sx * r + 0.14 * r, y + 0.9 * r), fill='black')

def render(out_mp4, TOT, tmp):
    SET = EC.carica_set(); PAROLE = parole(SCENE)
    t_ufo = next(s['_t0'] for s in SCENE if s.get('inq') == 'FINESTRA')
    cart_bg = Image.open(os.path.join(HERE, 'clienti.png')).convert('RGB').resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.GaussianBlur(16))
    cart_bg = Image.blend(cart_bg, Image.new('RGB', cart_bg.size, (20, 60, 30)), 0.45)
    testata = 'AL BANCONE DI BRONCO · OSPITI SPECIALI'
    vid = os.path.join(tmp, 'v.mp4')
    enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', vid], stdin=subprocess.PIPE)
    N = int(round(TOT * FPS))
    for fr in range(N):
        t = fr / FPS
        s = next((x for x in SCENE if x['_t0'] <= t < x['_t0'] + x['_dur']), SCENE[-1]); u = t - s['_t0']
        if s['chi'] == 'CARTELLO':
            img = cart_bg.copy(); d = ImageDraw.Draw(img); e = min(1, u / 0.35); dy = int((1 - e) ** 2 * -300)
            d.multiline_text((540, 780 + dy), '\n'.join(s['righe']), font=EC.font(150), fill=EC.GIALLO, anchor='mm', align='center', stroke_width=12, stroke_fill='black', spacing=10)
            d.multiline_text((540, 1180), s['sotto'], font=EC.font(60), fill='white', anchor='mm', align='center', stroke_width=7, stroke_fill='black', spacing=14)
            EC.scritta(d, (540, 1790), '@marconicreation', EC.font(52), (255, 230, 190), 5)
            EC.testata_e_bollino(img, testata, None)
        elif s['chi'] == 'BRONCO':
            bg, fg, ytop = SET['BANCO']; c = bg.copy()
            v = bocca_al('BRONCO', t); parla = v != 9
            if u > EC.lettura(s['testo']): v, parla = 11, False                     # ride alla fine
            rig.disegna(c, 'BRONCO', 540, 850, t, testa=v, parla=parla, gesto=(150 * EC.liscio(u, 0.2, EC.lettura(s['testo'])), 0))
            c.alpha_composite(fg, (0, ytop), (0, ytop))
            z, fx, fy = EC.BANCO['MED' if u < 1.3 else 'CU']
            img = crop(c, z, fx, fy); EC.testata_e_bollino(img, testata, None); EC.sottotitoli(img, t, PAROLE)
        else:
            bg, fg, ytop = SET['CLIENTI']; c = bg.copy()
            if t >= t_ufo: ufo(c, t, t_ufo)
            ride = SCENE[-1]['_t0'] + EC.lettura(SCENE[-1]['testo']) <= t
            OB.stufo(c, STUFO['x'] * S, STUFO['y'] * S, STUFO['r'] * S, t, bocca=bocca_al('STUFO', t), occhi=occhi('STUFO', t))
            OB.torso(c, TORSO['x'] * S, TORSO['y'] * S, TORSO['r'] * S, t, bocca=2 if ride else bocca_al('TORSO', t), occhi=occhi('TORSO', t))
            g = 1.0 if (s['chi'] == 'PENTA' and ('!' in s['testo'])) else 0.0
            OB.penta(c, PENTA['x'] * S, PENTA['y'] * S, PENTA['h'] * S, t, bocca=bocca_al('PENTA', t), occhi=occhi('PENTA', t), gesto=g * EC.liscio(u, 0.1, s['_dur'] - 0.2))
            c.alpha_composite(fg, (0, ytop), (0, ytop))
            if s.get('inq') == 'FINESTRA' and u > 0.9: z, fx, fy = 1.5, FINESTRA[0] - 60, FINESTRA[1] + 120
            elif u < 0.25 * s['_dur'] or s['_dur'] < 2.2: z, fx, fy = 1.12, 540, 900
            else:
                fx, fy = FUOCO[s['chi']]; z = 1.42 if not EC.urla(s['testo']) or u < 0.7 * s['_dur'] else 1.5
            img = crop(c, z, fx, fy); EC.testata_e_bollino(img, testata, None); EC.sottotitoli(img, t, PAROLE)
        enc.stdin.write(img.tobytes())
    enc.stdin.close(); enc.wait()
    # audio: voci originali di Robi + canzone sotto + effetti
    import canzone
    ins, filt, j = ['-i', vid], [], 1
    for s in SCENE:
        if s.get('_voce'):
            ms = int((s['_t0'] + 0.12) * 1000); ins += ['-i', s['_voce']]
            filt.append(f'[{j}:a]aformat=channel_layouts=stereo:sample_rates=44100,volume=1.5,adelay={ms}|{ms}[v{j}]'); j += 1
    voci = ''.join(f'[v{k}]' for k in range(1, j))
    ins += ['-ss', str(canzone.INIZIO), '-i', canzone.FILE]
    filt.append(f'{voci}amix=inputs={j - 1}:normalize=0,asplit[vv1][vv2]')
    filt.append(f'[{j}:a]aformat=channel_layouts=stereo:sample_rates=44100,volume=0.3[m]')
    filt.append(f'[m][vv1]sidechaincompress=threshold=0.05:ratio=6:attack=20:release=300[md];[md][vv2]amix=inputs=2:normalize=0,afade=t=out:st={TOT - 1.2:.2f}:d=1.2[a]')
    a_mp4 = os.path.join(tmp, 'a.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + ins + ['-filter_complex', ';'.join(filt), '-map', '0:v', '-map', '[a]', '-t', f'{TOT:.3f}',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', a_mp4], check=True)
    eff = []
    for i, s in enumerate(SCENE):
        if i > 1: eff.append((max(0, s['_t0'] - 0.15), 'swoosh', -14))
    sp = next(s for s in SCENE if s.get('voce') == 'stufo_pentola_spaghetti')
    eff += [(sp['_t0'] + sp['_dur'] - 0.3, 'risata_piccola', -5)]
    fin = SCENE[-1]; tf = fin['_t0'] + EC.lettura(fin['testo'])
    eff += [(tf - 0.1, 'badumtss', -8), (tf + 0.2, 'risata_grande', -2), (tf + 0.4, 'risata_media', -5)]
    e_mp4 = os.path.join(tmp, 'e.mp4'); E.mixa_effetti(a_mp4, eff, e_mp4)
    full = os.path.join(tmp, 'full.mp4')
    subprocess.run(['python3', os.path.join(REPO, 'sitcom', 'sigla', 'sigla.py'), '--accoda', e_mp4, full], check=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', full, '-c', 'copy', '-movflags', '+faststart', out_mp4], check=True)

def crop(c, z, fx, fy):
    cw, ch = W / z, H / z
    x0 = max(0, min(W - cw, fx * S - cw / 2)); y0 = max(0, min(H - ch, fy * S - ch / 2))
    return c.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).convert('RGB').resize((1080, 1920), Image.LANCZOS)

if __name__ == '__main__':
    out = sys.argv[1]; tmp = tempfile.mkdtemp()
    TOT = prepara(tmp); print(f'durata scena {TOT:.1f} s', flush=True)
    render(out, TOT, tmp); print(out)
