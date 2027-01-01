"""LIBRERIA DI SCENE 3D del bar di Bronco (Robi 1/1/2027: battute 3D al posto dei Reel Facebook del bar).
Bronco e Geremia (modelli Tripo con le ossa Tripo/Mixamo, file bar_bronco_voce.blend sul Mac di Robi) fanno dei gesti
calcolati qui sotto fotogramma per fotogramma; ogni scena diventa una clip verticale 1080x1920 di 4 s (96 fotogrammi, 24 fps)
in cartone/bar3d/clip/, elencata in cartone/bar3d/catalogo.json. Poi ogni sera cartone/viaggio.py monta la battuta
con queste clip (come le puntate "Decidete voi"), senza ridisegnare il 3D.

Uso (sul Mac, Blender 4.x/5.x):
  /Applications/Blender.app/Contents/MacOS/Blender -b ~/Documents/bronco_blender/bar_bronco_voce.blend -P libreria3d.py -- render CARTELLA_USCITA [nome ...]
Anteprima veloce (un fotogramma per scena, Cycles, piccola):
  python3 libreria3d.py -- anteprima CARTELLA [nome ...]      (con pip bpy, aprendo il .blend da BLEND=...)
"""
import bpy, math, sys, os, json, random

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODO = argv[0] if argv else 'anteprima'
OUT = os.path.expanduser(argv[1] if len(argv) > 1 else '/tmp/bar3d')
SOLO = set(argv[2:])
if os.environ.get('BLEND'): bpy.ops.wm.open_mainfile(filepath=os.environ['BLEND'])
os.makedirs(OUT, exist_ok=True)

sc = bpy.context.scene
FPS, N = 24, int(os.environ.get('FOTOGRAMMI', 48))   # 2 s bastano: il montaggio usa pezzi di max 1,5 s (e va avanti e indietro)
sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = N
W3, H3 = (720, 1280) if os.environ.get('RISOLUZIONE', '720') == '720' else (1080, 1920)
sc.render.resolution_x, sc.render.resolution_y = W3, H3; sc.render.resolution_percentage = 100
sc.timeline_markers.clear()

# Bartolomeo e' uscito di scena (Robi 28/12): niente lui nelle inquadrature
for o in bpy.data.objects:
    if 'artolomeo' in o.name: o.hide_render = True; o.hide_viewport = True
for o in bpy.data.objects:
    if o.type == 'CAMERA' and o.animation_data: o.animation_data_clear()

RIG = {'B': bpy.data.objects['Bronco_tripo_Rig'], 'G': bpy.data.objects['Geremia_tripo_Rig']}
for r in RIG.values():
    r.animation_data_clear()
    for b in r.pose.bones: b.rotation_mode = 'XYZ'; b.rotation_euler = (0, 0, 0)
BOCCA = bpy.data.objects.get('bocca_bronco')
if BOCCA and BOCCA.animation_data: BOCCA.animation_data_clear()
BOCCA_S = tuple(BOCCA.scale) if BOCCA else None
TESTA = {'B': (0.01, 0.73, 1.52), 'G': (-0.83, -0.55, 1.41)}

# ---------- pose: braccia giu' lungo i fianchi, poi alzate davanti al corpo ----------
SEGNO_R = {'B': (-1.33, 1, 1), 'G': (1.33, -1, -1)}   # il braccio destro dei due rig ha gli assi girati in modo diverso

def braccio(p, chi, lato, su=0.0, piega=None, apri=0.0):
    """su 0 = braccio giu', 1 = mano alzata davanti al petto. piega = quanto si piega il gomito (default ~ su)."""
    piega = su if piega is None else piega
    if lato == 'L':
        p['LeftArm'] = (-1.33 + 0.43 * apri, -1.3 * su, 0); p['LeftForeArm'] = (0, 0, -1.4 * piega)
    else:
        x, sy, sz = SEGNO_R[chi]
        p['RightArm'] = (x - 0.43 * apri * (1 if x > 0 else -1), 1.3 * su * sy, 0); p['RightForeArm'] = (0, 0, 1.4 * piega * sz)

def onda(t, f, a=1.0, fase=0.0): return a * math.sin(2 * math.pi * f * t + fase)
def liscio(t, a, b):
    u = min(1, max(0, (t - a) / max(1e-3, b - a))); return u * u * (3 - 2 * u)

def vivo(p, chi, t, seme):
    """Respiro e piccoli movimenti di testa, cosi' nessuno sta mai fermo come una statua."""
    p['Spine2'] = (0, 0, onda(t, 0.35, 0.03, seme))
    h = p.get('Head', (0, 0, 0))
    p['Head'] = (h[0] + onda(t, 0.23, 0.03, seme * 2), h[1] + onda(t, 0.17, 0.06, seme * 3), h[2] + onda(t, 0.29, 0.04, seme))

def riposo(p, chi): braccio(p, chi, 'L'); braccio(p, chi, 'R')

# ogni gesto: funzione (t in secondi, 0..4) -> dizionario osso -> (x, y, z); "bocca" = apertura 0..1
def G_ascolta(chi, t):
    p = {}; riposo(p, chi); p['Head'] = (0.12 * max(0, onda(t, 1.1)), 0, 0); return p
MANO = {'B': ('L', 'R'), 'G': ('R', 'L')}   # la mano che gesticola (quella che si vede in camera) e l'altra
def G_parla(chi, t):
    p = {}; a = liscio(t, 0.1, 0.5) * (0.85 + onda(t, 1.6, 0.15)) * (1.3 if chi == 'G' else 1); m, o = MANO[chi]
    braccio(p, chi, m, su=a, piega=a * (1 + onda(t, 2.2, 0.15))); braccio(p, chi, o, su=0.25 * liscio(t, 1.2, 1.8))
    p['Head'] = (onda(t, 1.3, 0.06), onda(t, 0.7, 0.12), 0); p['bocca'] = 1; return p
def G_mani_alzate(chi, t):
    p = {}; a = liscio(t, 0.15, 0.6) * (1 - 0.3 * liscio(t, 3.0, 3.8))
    braccio(p, chi, 'L', su=a, apri=0.3 * a); braccio(p, chi, 'R', su=a, apri=0.3 * a)
    p['Head'] = (-0.12 * a, onda(t, 2.5, 0.08), 0); p['bocca'] = 1; return p
def G_gratta(chi, t):
    p = {}; a = liscio(t, 0.2, 0.9); braccio(p, chi, 'R')
    p['LeftArm'] = (-1.33 + 0.43 * a, -1.3 * a, 0); p['LeftForeArm'] = (0, onda(t, 3, 0.15) * a, -1.8 * a)
    p['Head'] = (0.08 * a, 0, 0.12 * a); return p
def G_ride(chi, t):
    p = {}; riposo(p, chi); a = liscio(t, 0.1, 0.4)
    braccio(p, chi, 'L', su=0.35 * a); braccio(p, chi, 'R', su=0.35 * a)
    p['Head'] = (-0.32 * a + onda(t, 4.5, 0.06) * a, 0, 0); p['Spine1'] = (-0.12 * a + onda(t, 4.5, 0.05) * a, 0, 0); p['bocca'] = 1; return p
def G_indica(chi, t):
    p = {}; a = liscio(t, 0.2, 0.55); braccio(p, chi, 'R')
    p['LeftArm'] = (-1.33 + 0.25 * a, -1.55 * a, 0); p['LeftForeArm'] = (0, 0, -0.15 * a)
    p['Head'] = (0.08 * a + onda(t, 2.0, 0.05) * a, 0, 0); p['bocca'] = 1; return p
def G_pugno(chi, t):
    """Alza il pugno e lo sbatte sul bancone a 1,6 s (suono 'colpo' nel montaggio)."""
    p = {}; su = liscio(t, 0.1, 1.2) * (1 - liscio(t, 1.45, 1.6)); braccio(p, chi, 'L')
    braccio(p, chi, 'R', su=su * 1.1); p['Head'] = (0.15 * liscio(t, 1.4, 1.6), onda(t, 1.5, 0.08), 0)
    if t > 1.6: p['Head'] = (0.15 + onda(t, 3, 0.03), 0, 0)
    p['bocca'] = 1; return p
def G_no(chi, t):
    p = {}; riposo(p, chi); braccio(p, chi, 'R', su=0.3 * liscio(t, 0.3, 0.8))
    p['Head'] = (0.05, onda(t, 1.8, 0.28) * liscio(t, 0.1, 0.4), 0); return p
def G_sorpreso(chi, t):
    p = {}; a = liscio(t, 0.0, 0.25); braccio(p, chi, 'L', su=0.7 * a, apri=0.5 * a); braccio(p, chi, 'R', su=0.7 * a, apri=0.5 * a)
    p['Head'] = (-0.25 * a, 0, 0); p['Spine1'] = (-0.1 * a, 0, 0); return p

GESTI = {n[2:]: f for n, f in globals().items() if n.startswith('G_')}

# ---------- inquadrature (verticali 9:16) ----------
def camera(nome, pos, guarda, lente):
    cd = bpy.data.cameras.get(nome) or bpy.data.cameras.new(nome); cd.lens = lente; cd.sensor_fit = 'AUTO'
    cd.clip_start = 0.05
    o = bpy.data.objects.get(nome) or bpy.data.objects.new(nome, cd)
    if o.name not in sc.collection.objects: sc.collection.objects.link(o)
    o.location = pos
    from mathutils import Vector
    o.rotation_euler = (Vector(guarda) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    return o

CAM = {
    'cu_b': ((0.15, -1.85, 1.50), (0.01, 0.73, 1.30), 30),     # primo piano Bronco dal lato clienti
    'cu_g': ((0.45, 0.05, 1.50), (-0.83, -0.55, 1.22), 26),   # primo piano Geremia da dietro il bancone
    'spalla_g': ((-0.99, -1.63, 1.75), (0.0, 0.7, 1.35), 32),  # sopra la spalla di Geremia verso Bronco
    'largo': ((0.6, -3.0, 1.7), (-0.3, 0.2, 1.2), 24),    # tutti e due, bancone e bottiglie
}

# nome clip -> (inquadratura, gesto Bronco, gesto Geremia, zoom lente inizio->fine, catalogo chi/tipo, nota)
SCENE = {
    'b3_parla':        ('cu_b', 'parla', 'ascolta', (30, 34), 'BRONCO', 'parla', 'Bronco spiega gesticolando'),
    'b3_mani_alzate':  ('cu_b', 'mani_alzate', 'ascolta', (30, 32), 'BRONCO', 'parla', 'Bronco alza le mani: "ma che dici?"'),
    'b3_indica':       ('cu_b', 'indica', 'ascolta', (31, 36), 'BRONCO', 'parla', 'Bronco indica chi guarda'),
    'b3_gratta':       ('cu_b', 'gratta', 'ascolta', (32, 30), 'BRONCO', 'ascolta', 'Bronco si gratta la testa, perplesso'),
    'b3_ascolta':      ('cu_b', 'ascolta', 'parla', (30, 32), 'BRONCO', 'ascolta', 'Bronco ascolta e annuisce'),
    'b3_ride':         ('cu_b', 'ride', 'ascolta', (30, 35), 'BRONCO', 'ride', 'Bronco ride di gusto'),
    'b3_sorpreso':     ('cu_b', 'sorpreso', 'ascolta', (30, 42), 'BRONCO', 'ascolta', 'Bronco sobbalza (zoom di colpo)'),
    'g3_parla':        ('cu_g', 'ascolta', 'parla', (26, 30), 'GEREMIA', 'parla', 'Geremia parla agitando la mano'),
    'g3_pugno':        ('cu_g', 'ascolta', 'pugno', (26, 31), 'GEREMIA', 'parla', 'Geremia sbatte il pugno sul bancone (1,6 s)'),
    'g3_no':           ('cu_g', 'ascolta', 'no', (27, 28), 'GEREMIA', 'ascolta', 'Geremia scuote la testa'),
    'g3_ascolta':      ('cu_g', 'parla', 'ascolta', (26, 28), 'GEREMIA', 'ascolta', 'Geremia ascolta, sospettoso'),
    'g3_ride':         ('cu_g', 'ascolta', 'ride', (26, 31), 'GEREMIA', 'ride', 'Geremia sghignazza'),
    'g3_sorpreso':     ('cu_g', 'ascolta', 'sorpreso', (26, 38), 'GEREMIA', 'ascolta', 'Geremia sobbalza (zoom di colpo)'),
    'sp_bronco_parla': ('spalla_g', 'parla', 'ascolta', (32, 35), 'BRONCO', 'parla', 'dietro Geremia, Bronco parla'),
    'sp_bronco_ride':  ('spalla_g', 'ride', 'no', (32, 37), 'DUO', 'ascolta', 'Bronco ride, Geremia scuote la testa'),
    'du_largo_parla':  ('largo', 'parla', 'ascolta', (24, 27), 'DUO', 'azione', 'largo: Bronco parla, Geremia al bancone'),
    'du_largo_g':      ('largo', 'ascolta', 'parla', (24, 27), 'DUO', 'azione', 'largo: Geremia protesta, Bronco ascolta'),
    'du_ridono':       ('largo', 'ride', 'ride', (24, 30), 'DUO', 'ride', 'finale: ridono tutti e due'),
}

def anima(nome):
    cam, gb, gg, (l0, l1), *_ = SCENE[nome]
    o = camera('cam3d_' + cam, *CAM[cam]); sc.camera = o
    rnd = random.Random(nome); semi = {'B': rnd.random() * 6, 'G': rnd.random() * 6}
    for r in RIG.values(): r.animation_data_clear()
    if BOCCA and BOCCA.animation_data: BOCCA.animation_data_clear()
    o.data.animation_data_clear()
    urto = 'sorpreso' in (gb, gg)
    for f in range(1, N + 1, 2):
        t = (f - 1) / FPS
        for chi, g in (('B', gb), ('G', gg)):
            p = GESTI[g](chi, t); vivo(p, chi, t, semi[chi]); r = RIG[chi]
            for bn, v in p.items():
                if bn == 'bocca': continue
                pb = r.pose.bones['mixamorig:' + bn]; pb.rotation_euler = v; pb.keyframe_insert('rotation_euler', frame=f)
            for bn in ('LeftArm', 'RightArm', 'LeftForeArm', 'RightForeArm', 'Head', 'Spine1', 'Spine2'):
                if bn not in p:
                    pb = r.pose.bones['mixamorig:' + bn]; pb.rotation_euler = (0, 0, 0) if 'Fore' in bn or 'Spine' in bn or bn == 'Head' else pb.rotation_euler
                    pb.keyframe_insert('rotation_euler', frame=f)
            if chi == 'B' and BOCCA:
                ap = p.get('bocca', 0) * max(0, 0.5 + 0.5 * math.sin(t * 2 * math.pi * 3.3 + semi['B']) * math.sin(t * 2 * math.pi * 1.1 + 1))
                if g == 'ride': ap = 0.8 + 0.2 * math.sin(t * 2 * math.pi * 4.5)
                BOCCA.scale = (BOCCA_S[0] * (1 + 0.3 * ap), BOCCA_S[1], BOCCA_S[2] * (1 + 6 * ap)); BOCCA.keyframe_insert('scale', frame=f)
        # cinepresa: piano piano in avanti, oppure di colpo se qualcuno sobbalza
        u = liscio(t, 0.0, 0.25) if urto else liscio(t, 0, N / FPS)
        o.data.lens = l0 + (l1 - l0) * u; o.data.keyframe_insert('lens', frame=f)

def catalogo():
    cat = {}
    for n, (cam, gb, gg, lz, chi, tipo, nota) in SCENE.items():
        cat[n] = {'chi': chi, 'tipo': tipo, 'da': 0, 'a': N - 1, 'dove': 'bar3d', 'w': W3, 'h': H3, 'nota': nota}
    json.dump(cat, open(os.path.join(OUT, 'catalogo.json'), 'w'), ensure_ascii=False, indent=1)

if MODO == 'anteprima':
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 6; sc.cycles.use_denoising = True; sc.render.resolution_percentage = 20
else:
    try: sc.render.engine = 'BLENDER_EEVEE_NEXT'
    except TypeError: sc.render.engine = 'BLENDER_EEVEE'
    ee = sc.eevee; ee.taa_render_samples = int(os.environ.get('CAMPIONI', 16))   # meno campioni = molto piu' veloce sul Mac M1
    for k in ('use_raytracing', 'use_shadow_jitter_viewport'):
        if hasattr(ee, k) and os.environ.get('RAGGI') != '1': setattr(ee, k, False)
    sc.render.image_settings.file_format = 'FFMPEG'
    sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'; sc.render.ffmpeg.constant_rate_factor = 'HIGH'
    sc.render.ffmpeg.audio_codec = 'NONE'
for n in SCENE:
    if SOLO and n not in SOLO: continue
    anima(n)
    if MODO == 'anteprima':
        for f in (int(os.environ.get('FOTOGRAMMA', 40)),):
            sc.frame_set(f); sc.render.filepath = os.path.join(OUT, f'{n}.png'); bpy.ops.render.render(write_still=True)
    else:
        sc.render.filepath = os.path.join(OUT, n + '.mp4'); bpy.ops.render.render(animation=True)
    print('FATTA', n, flush=True)
catalogo()
