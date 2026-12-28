"""Monta una puntata (sitcom/episodi/epNN.json) con i pupazzi in plastilina e le scritte stile TikTok.
Uso: python3 episodio_pupazzi.py sitcom/episodi/epNN.json uscita.mp4 [cartella_voci]
cartella_voci (facoltativa): un mp3 per scena, chiamati 00.mp3, 01.mp3... nell'ordine delle scene montate
(aggancio, scene, "Vai col tango!"); senza voci la bocca si muove da sola mentre c'e' la scritta.
In coda: sigla (sitcom/sigla/sigla.py --accoda) e la canzone continua sotto tutto, abbassata dove parlano.

Elenco delle battute da registrare (numero file, voce, testo):  python3 episodio_pupazzi.py --battute epNN.json
"Sciabadù!" e "Vai col tango!" non si registrano: le copia da sole da voci_fisse/.
Le voci vengono ripulite dai silenzi all'inizio e alla fine; se una battuta dura troppo viene accelerata un poco
e l'inquadratura si allunga a battute intere di musica.
Effetti comici e risate finte (effetti/) si mettono da soli; --senza-effetti li toglie."""
import sys, os, json, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); SITCOM = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pupazzo as P

P.PERSONAGGI.update(P.PERSONAGGI_PLASTILINA); P.STILE_TESTO = 'tiktok'
BAR = 240 / 110
# voci fisse scelte da Robi (20/11/2026), da usare con eleven_v3.
# 22/11/2026 Robi: Bronco passa alla voce romanesca "Bronco romano" (prima "Bronco roco" R4gEgJEocQc2CqX4LOsT)
# 24/11/2026 Robi: Bronco passa alla voce "Bronco cagnolone" (Voice Design, profonda e simpatica, non leccaculo)
VOCI_ID = {'BRONCO': 'xHMnzwnNGu6rNUfNTXmY', 'GEREMIA': 'DQrAbk5JYQkfbsD7QZ8f', 'BARTOLOMEO': 'Gq5e8oJrkKsAeJRonm7y'}
FISSE = os.path.join(HERE, 'voci_fisse')
# OSPITI DAL BOSCO (Robi 4/12/2026): Torso, Stufo e lo strano Penta, dai cartoni di Robi di 10 anni fa. Solo nel CARTONE 2D.
# Stufo ha la sua voce ElevenLabs (creata da Robi, "voce caratteristica a cui sono legato"): eleven_v4, prompt "[stridulo, brontolone] ...".
# Torso e Penta non hanno voce ElevenLabs: parlano solo a scritte (bocca a tempo di lettura) o con le voci vecchie di Robi
# ("voce_vecchia" nel json = nome di un file in cartone/ospiti_bosco/voci/, gratis).
OSPITI_VOCI = {'STUFO': 'C9GmiDAGXGwAGhpBY66r'}
OSPITI = ('STUFO', 'TORSO', 'PENTA')
VOCI_VECCHIE = os.path.join(os.path.dirname(SITCOM), 'cartone', 'ospiti_bosco', 'voci')
# "Vai col tango!" registrato una volta per voce: se manca il file della voce attuale, la routine lo registra come le altre battute
TANGO = f"bronco_vai_col_tango_{VOCI_ID['BRONCO']}.mp3"
EFFETTI = os.path.join(HERE, 'effetti')   # libreria suoni comici ElevenLabs (Robi 20/11: "vai"), generata una volta sola
# VELOCE (Robi 24/11: "tra una battuta e l'altra c'è un'eternità, via il fotogramma dei tre, parlano lenti"):
# niente inquadratura dei tre, voci accelerate e senza pause interne lunghe, ogni scena dura quanto la voce + un attimo.
VELOCE = {'attivo': False, 'tempo': 1.18, 'attacco': 0.08, 'coda': 0.30, 'muta': 0.9}
SOLDI = ('conto', 'soldi', 'euro', 'prezz', 'pag', 'tass', 'bollett', 'scont', 'fisco', 'cassa', 'spes', 'cost')

def chi_di(sc):
    if sc.get('chi'): return sc['chi'].upper()
    nome = os.path.basename(sc.get('img', ''))
    for c in ('bronco', 'geremia', 'bartolomeo'):
        if nome.startswith(c): return c.upper()
    return 'TRIO'

def con_tango(ep):
    """'Vai col tango!' in coda solo se il json lo chiede ("finale": true) o se il protagonista e' Bronco."""
    return ep.get('finale', ep.get('protagonista', '').upper() == 'BRONCO')
def scene_da_json(ep):
    out = []
    for sc in ([ep['aggancio']] if ep.get('aggancio') else []) + ep['scene']:
        chi = chi_di(sc); testo = (sc.get('testo') or '').strip()
        s = {'chi': chi, 'testo': testo, 'battute': sc.get('battute', 2)}
        if sc.get('voce_vecchia'): s['fissa'] = os.path.join(VOCI_VECCHIE, sc['voce_vecchia'] + '.mp3')
        if chi == 'TRIO':
            if VELOCE['attivo']: continue
            s['testo'] = ''
        if testo in ('...', '…'): s['parla'] = []                     # reazione muta
        if testo.lower().startswith('sciabad'): s['tango'] = True        # braccio al cielo
        out.append(s)
    if con_tango(ep):  # Robi 1/12: tormentoni solo quando il personaggio e' protagonista
        finale = {'chi': 'BRONCO', 'testo': 'Vai col tango!', 'battute': 1, 'tango': True, 'finale': True}
        if os.path.exists(os.path.join(FISSE, TANGO)): finale['fissa'] = TANGO
        out.append(finale)
    for s in out:
        if s['testo'].lower().startswith('sciabad'): s['fissa'] = 'bartolomeo_sciabadu.mp3'
    sg = ep.get('saga')   # mini-saga: cartello "continua" / "fine"; altrimenti l'invito per domani
    if ep.get('loop'):    # Robi 28/12: finale che si ricollega all'inizio, niente cartello (il video riparte da capo)
        return out
    if ep.get('cartello'):  # cartello scritto nel json: {"righe": [...], "sotto": "..."}
        out.append({'chi': 'CARTELLO', 'righe': ep['cartello']['righe'], 'sotto': ep['cartello'].get('sotto', ''), 'battute': 1})
    elif sg and sg['parte'] < sg['di']:
        out.append({'chi': 'CARTELLO', 'righe': ['CONTINUA...'], 'sotto': f"{sg['titolo']}\nParte {sg['parte'] + 1} di {sg['di']}\ndomani alle 13", 'battute': 1})
    elif sg:
        out.append({'chi': 'CARTELLO', 'righe': ['FINE'], 'sotto': f"{sg['titolo']}\nla saga completa", 'battute': 1})
    else:
        out.append({'chi': 'CARTELLO', 'righe': ['DOMANI', 'ALLE 13'], 'sotto': 'nuova puntata\nsegui @marconicreation', 'battute': 1})
    return out

def da_registrare(scene):
    """[(numero file, chi, voice_id, testo)] delle battute che servono (niente mute, trio, cartelli e voci fisse)."""
    tutte = {**VOCI_ID, **OSPITI_VOCI}
    return [(i, s['chi'], tutte[s['chi']], s['testo']) for i, s in enumerate(scene)
            if s['chi'] in tutte and s['testo'] and not s.get('fissa') and s.get('parla', 1) != []]

def prepara_voci(scene, cartella, out, avvisa=True):
    """Copia le voci in out/: fisse da voci_fisse/, le altre ripulite dai silenzi (e accelerate se oltre 8 s)."""
    os.makedirs(out, exist_ok=True); manca = []; servono = {r[0] for r in da_registrare(scene)}
    pulisci = 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse'
    for i, s in enumerate(scene):
        dst = os.path.join(out, f'{i:02d}.mp3')
        if s.get('fissa'): subprocess.run(['cp', os.path.join(FISSE, s['fissa']), dst], check=True); s['_voce'] = dst; continue
        src = os.path.join(cartella, f'{i:02d}.mp3')
        if not os.path.exists(src):
            if i in servono: manca.append(i)
            continue
        tmp = dst + '.wav'
        af = pulisci
        if VELOCE['attivo']:  # accorcia le pause dentro la battuta (lascia 0,15 s) e parla piu' svelto, stessa intonazione
            af = 'silenceremove=stop_periods=-1:stop_duration=0.15:stop_threshold=-40dB,' + pulisci + f",atempo={VELOCE['tempo']}"
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af', af, tmp], check=True)
        d = durata(tmp); vel = min(1.25, d / 8.0) if d > 8.0 else 1.0
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-af', f'atempo={vel:.3f}', '-b:a', '128k', dst], check=True)
        os.remove(tmp); s['_voce'] = dst
    if manca and avvisa: print('ATTENZIONE: mancano le voci delle scene', manca, file=sys.stderr)
    return out

def durata(f):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout)

def adatta_battute(scene, cartella):
    """Allunga l'inquadratura (a battute intere di musica) se la voce non ci sta."""
    import math
    if VELOCE['attivo']:  # scena = voce + un attimo, senza arrotondare alle battute di musica
        for s in scene:
            f = s.get('_voce')
            if f: s['battute'] = (VELOCE['attacco'] + durata(f) + VELOCE['coda'] + (0.5 if s.get('fissa') else 0)) / BAR
            elif s.get('parla') == []: s['battute'] = VELOCE['muta'] / BAR
        return
    for s in scene:
        f = s.get('_voce')
        if f: s['battute'] = max(s['battute'], math.ceil((durata(f) + 0.6) / BAR))

def attacco(): return VELOCE['attacco'] if VELOCE['attivo'] else 0.3

def voce_unica(scene, cartella, out):
    """Mette in fila le voci (una per scena, 0,3 s dopo l'inizio della sua inquadratura)."""
    ins, filt, t, j = [], [], 0.0, 0
    for s in scene:
        f = s.get('_voce')
        if f:
            ins += ['-i', f]; ms = int((t + attacco()) * 1000)
            filt.append(f'[{j}:a]aformat=channel_layouts=mono:sample_rates=44100,adelay={ms}[a{j}]'); j += 1
        t += s['battute'] * BAR
    if not j: return None
    mix = ''.join(f'[a{k}]' for k in range(j))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + ins + ['-filter_complex', ';'.join(filt) + f';{mix}amix=inputs={j}:normalize=0[o]', '-map', '[o]', out], check=True)
    return out

def effetti(scene, prova=False):
    """[(secondi, file, volume dB)]: suoni comici e risate finte messi da soli sulle scene."""
    out, t, boing, cassa = [], 0.0, False, False
    def voce_fine(s, t0):
        return t0 + attacco() + (durata(s['_voce']) if s.get('_voce') else 1.5)
    bronco_finale = max([i for i, s in enumerate(scene) if s['chi'] == 'BRONCO' and not s.get('fissa') and not s.get('finale') and s['testo']] or [-1])
    for i, s in enumerate(scene):
        dur = s['battute'] * BAR; testo = s.get('testo') or ''
        if i > 0 and s['chi'] != 'CARTELLO': out.append((max(0, t - 0.15), 'swoosh', -14))
        if s['chi'] == 'TRIO' and not prova: out.append((t + 0.2, 'campanello', -12))
        if s.get('parla') == []: out.append((t + 0.1, 'grilli', -8))
        if s['chi'] == 'BARTOLOMEO' and not boing and not s.get('fissa') and testo:
            out.append((t + 0.1, 'boing', -10)); boing = True
        if s['chi'] == 'GEREMIA' and ('!' in testo or any(w.isupper() and len(w) > 2 for w in testo.split())):
            out.append((t + 0.15, 'colpo', -9))
        if not cassa and s['chi'] in VOCI_ID and any(k in testo.lower() for k in SOLDI):
            out.append((voce_fine(s, t) - 0.2, 'cassa', -14)); cassa = True
        if s.get('fissa') == 'bartolomeo_sciabadu.mp3':  # Robi 20/11: piu' risate su Sciabadu' e Vai col tango
            out += [(voce_fine(s, t) - 0.2, 'risata_media', -2), (voce_fine(s, t) + 0.4, 'risata_piccola', -3)]
        if i == bronco_finale:
            fine = voce_fine(s, t); out += [(fine, 'badumtss', -8), (fine + 0.3, 'risata_media', -7)]
        if s.get('finale'): out += [(t + 0.8, 'risata_grande', -1), (t + 1.0, 'risata_media', -4)]
        t += dur
    return out

def mixa_effetti(video, lista, out):
    """Aggiunge gli effetti all'audio del video (sopra musica e voci, senza toccare la bocca dei pupazzi)."""
    if not lista: os.rename(video, out); return
    ins, filt = ['-i', video], []
    for j, (t, nome, db) in enumerate(lista, 1):
        ins += ['-i', os.path.join(EFFETTI, nome + '.mp3')]; ms = int(t * 1000)
        filt.append(f'[{j}:a]aformat=channel_layouts=stereo:sample_rates=44100,volume={db}dB,adelay={ms}|{ms}[e{j}]')
    mix = '[0:a]' + ''.join(f'[e{j}]' for j in range(1, len(lista) + 1))
    filt.append(f'{mix}amix=inputs={len(lista) + 1}:duration=first:normalize=0,alimiter=limit=0.89:level=false[a]')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + ins + ['-filter_complex', ';'.join(filt), '-map', '0:v', '-map', '[a]',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', out], check=True)

def bollino(ep):
    """Calendario dell'Avvento (dal 1/12): bollino rosso "-K A NATALE" in alto a destra sulla scena."""
    if not ep.get('avvento'): return None
    k = 25 - int(ep['avvento']); txt = 'VIGILIA!' if k == 1 else f'-{k} A NATALE'
    import ritagli as R
    def dis(d, y):
        tw = d.textlength(txt, font=R.f_tag) + 50
        d.rounded_rectangle((P.W - 24 - tw, y + 20, P.W - 24, y + 96), 38, fill=(194, 30, 36), outline=R.CREAM, width=5)
        d.text((P.W - 24 - tw / 2, y + 58), txt, font=R.f_tag, fill='white', anchor='mm', stroke_width=3, stroke_fill='black')
    return dis

if __name__ == '__main__':
    if '--veloce' in sys.argv: VELOCE['attivo'] = True; sys.argv.remove('--veloce')
    if sys.argv[1] == '--battute':
        for i, chi, vid, testo in da_registrare(scene_da_json(json.load(open(sys.argv[2])))):
            print(f'{i:02d}.mp3\t{chi}\t{vid}\t{testo}')
        sys.exit()
    PROVA = '--prova' in sys.argv
    if PROVA: sys.argv.remove('--prova')
    SENZA = '--senza-effetti' in sys.argv
    if SENZA: sys.argv.remove('--senza-effetti')
    J, OUT = sys.argv[1], sys.argv[2]; VOCI = sys.argv[3] if len(sys.argv) > 3 else None
    ep = json.load(open(J)); scene = scene_da_json(ep)
    T = tempfile.mkdtemp(); P.DECORA = bollino(ep)
    if VOCI: VOCI = prepara_voci(scene, VOCI, os.path.join(T, 'voci')); adatta_battute(scene, VOCI)
    if PROVA:  # Reel di prova (campagna): apre con la battuta di Geremia, niente trio, aggancio, cartelli e sigla
        if ep.get('aggancio'): scene = scene[1:]
        scene = [s for s in scene if s['chi'] not in ('TRIO', 'CARTELLO')]
        dial = [s for s in scene if s['chi'] in VOCI_ID and s['testo'] and not s.get('fissa') and s.get('parla', 1) != []]
        cand = [s for s in dial if s['chi'] == 'GEREMIA'] or dial[:1]
        if cand: scene = [cand[0]] + [s for s in scene if s is not cand[0]]
    voce = voce_unica(scene, VOCI, os.path.join(T, 'voci.mp3')) if VOCI else None
    testata = f"AL BANCONE DI BRONCO · EP. {ep['numero']}"
    if ep.get('saga') and not PROVA: testata += f" · PARTE {ep['saga']['parte']}/{ep['saga']['di']}"
    P.render(scene, os.path.join(T, 'ep0.mp4'), testata=testata, voce=voce, ritardo=0)
    lista = [] if SENZA else effetti(scene, PROVA)
    mixa_effetti(os.path.join(T, 'ep0.mp4'), lista, os.path.join(T, 'ep.mp4'))
    if PROVA: os.rename(os.path.join(T, 'ep.mp4'), os.path.join(T, 'full.mp4'))
    else: subprocess.run(['python3', os.path.join(SITCOM, 'sigla', 'sigla.py'), '--accoda', os.path.join(T, 'ep.mp4'), os.path.join(T, 'full.mp4')], check=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(T, 'full.mp4'), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', OUT], check=True)
    print(OUT)
