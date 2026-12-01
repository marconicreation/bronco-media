# Montaggio della prova cartone 2D di Bronco: fotogrammi Blender + sottotitoli TikTok in Pricedown + audio (voci, effetti, Torso Stufo) + sigla.
# uso: python3 monta.py CARTELLA_FOTOGRAMMI USCITA.mp4
import sys, os, glob, subprocess, math, random
from PIL import Image, ImageDraw, ImageFont
FR, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, '/mnt/project-files/cartone/script'); from tempi2 import FINE as FINE2, BATTUTE as BATTUTE2
W, H = 1080, 1920; FPS = 24; FINE = FINE2
BASE = '/tmp/claude-0/voci2/'; VOCI_DIR = BASE; TMP = '/tmp/claude-0/monta_cartone'; os.makedirs(TMP, exist_ok=True)
FX = '/home/user/bronco-media/sitcom/ritagli/effetti/'; MUS = '/home/user/bronco-media/sitcom/musica/torso_stufo.m4a'
SIGLA = '/home/user/bronco-media/sitcom/sigla/sigla.mp4'
FONT = '/mnt/project-files/fonts/LuckiestGuy-Regular.ttf'
def durata(f): return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]))
BATTUTE = BATTUTE2
# parole a tempo (proporzionali alle lettere), a gruppi di massimo 3
PAROLE = []  # (t0, t1, gruppo, indice parola nel gruppo)
for voce, t0, testo in BATTUTE:
    d = durata(BASE + f'{voce}.wav'); ws = testo.split(); pesi = [len(w) + 2 for w in ws]; tot = sum(pesi)
    t = t0; tempi = []
    for w, p in zip(ws, pesi): tempi.append((t, t + d * p / tot)); t += d * p / tot
    gruppi = [list(range(i, min(i + 3, len(ws)))) for i in range(0, len(ws), 3)]
    for g in gruppi:
        for k in g:
            fine = tempi[k][1] if k != g[-1] else (tempi[k][1] + 0.25)
            PAROLE.append((tempi[k][0], fine, [ws[j] for j in g], g.index(k)))
CARTELLI = []
f_sub = ImageFont.truetype(FONT, 104)
def scritta(d, xy, testo, font, col, stroke=10, anchor='mm'):
    d.text(xy, testo, font=font, fill=col, anchor=anchor, stroke_width=stroke, stroke_fill='black')
def overlay(t, img):
    d = ImageDraw.Draw(img); rnd = random.Random(int(t * 24))
    for a, b, txt, size, y, col in CARTELLI:
        if a <= t < b:
            pop = min(1.0, (t - a) / 0.15); f = ImageFont.truetype(FONT, int(size * (0.6 + 0.4 * pop)))
            scritta(d, (W // 2 + rnd.randint(-2, 2), y + rnd.randint(-2, 2)), txt, f, col, 8)
    for a, b, gruppo, idx in PAROLE:
        if a <= t < b:
            # misura il gruppo, la parola attiva gialla e più grande, tutto trema un po'
            sz = [f_sub.getbbox(w)[2] for w in gruppo]; spazio = 48; tot = sum(sz) + spazio * (len(gruppo) - 1)
            scala = 1.0 if tot < W - 80 else (W - 80) / tot
            fs = ImageFont.truetype(FONT, int(104 * scala)); fa = ImageFont.truetype(FONT, int(122 * scala))
            sz = [fs.getbbox(w)[2] for w in gruppo]; tot = sum(sz) + spazio * (len(gruppo) - 1); x = (W - tot) / 2
            for j, w in enumerate(gruppo):
                att = j == idx; dx, dy = (rnd.randint(-4, 4), rnd.randint(-4, 4)) if att else (rnd.randint(-1, 1), rnd.randint(-1, 1))
                if 9.75 <= t < 11.9: dx = dy = 0  # sulla battuta 'Pure io ladro' le scritte stanno ferme
                scritta(d, (x + sz[j] / 2 + dx, 1470 + dy), w, fa if att else fs, (255, 221, 0) if att else (255, 255, 255), 11 if att else 9)
                x += sz[j] + spazio
            break
    return img
# ---- video ----
fot = sorted(glob.glob(FR + '/f*.jpg'))
num = {int(os.path.basename(f)[1:5]): f for f in fot}
ultimo = None
for fr in range(1, int(FINE * FPS) + 2):
    if fr in num: ultimo = num[fr]
    src = num.get(fr) or ultimo
    t = (fr - 1) / FPS
    im = Image.open(src).convert('RGB').resize((W, H), Image.LANCZOS)
    overlay(t, im).save(f'{TMP}/v{fr:04d}.jpg', quality=93)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{TMP}/v%04d.jpg', '-t', str(FINE),
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-r', '30', f'{TMP}/scena.mp4'], check=True)
# ---- audio ----
EVENTI = [(BASE + f'{v}.wav', t, 1.0) for v, t, _ in BATTUTE]
EVENTI += [(FX + 'colpo.mp3', 0.03, 0.8), (FX + 'swoosh.mp3', 4.65, 0.35), (FX + 'swoosh.mp3', 6.2, 0.35), (FX + 'boing.mp3', 11.0, 0.5),
           (FX + 'risata_grande.mp3', 11.9, 0.75), (FX + 'colpo.mp3', 14.33, 0.7), (FX + 'cassa.mp3', 14.4, 0.6), (FX + 'risata_media.mp3', 18.5, 0.8), (FX + 'badumtss.mp3', 20.8, 0.6)]
ins = []; flt = []
for i, (f, t, v) in enumerate(EVENTI):
    ins += ['-i', f]; ms = int(t * 1000)
    flt.append(f'[{i}:a]aresample=44100,aformat=channel_layouts=mono,volume={v},adelay={ms}[a{i}]')
n = len(EVENTI)
ins += ['-i', MUS]; flt.append(f'[{n}:a]aresample=44100,aformat=channel_layouts=mono,atrim=0:{FINE},volume=\'if(between(t,10.9,12.2),0,0.18)\':eval=frame,afade=t=out:st={FINE-1.2}:d=1.2[m]')
flt.append(''.join(f'[a{i}]' for i in range(n)) + f'[m]amix=inputs={n+1}:normalize=0:duration=longest,atrim=0:{FINE},alimiter=limit=0.95[out]')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + ins + ['-filter_complex', ';'.join(flt), '-map', '[out]', '-ar', '44100', '-ac', '1', f'{TMP}/audio.wav'], check=True)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{TMP}/scena.mp4', '-i', f'{TMP}/audio.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', f'{TMP}/scena_audio.mp4'], check=True)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{TMP}/scena.mp4', '-i', f'{TMP}/audio.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', f'{TMP}/scena_audio.mp4'], check=True)
# ---- sigla alla fine ----
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{TMP}/scena_audio.mp4', '-i', SIGLA, '-filter_complex',
                '[0:v]fps=30,format=yuv420p,setsar=1[v0];[1:v]fps=30,scale=1080:1920,format=yuv420p,setsar=1[v1];'
                '[0:a]aresample=44100,aformat=channel_layouts=mono[a0];[1:a]aresample=44100,aformat=channel_layouts=mono[a1];'
                '[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]', '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-crf', '19', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', OUT], check=True)
print('OK', OUT, durata(OUT))

print('OK', OUT, durata(OUT))
