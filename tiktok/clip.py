#!/usr/bin/env python3
"""PILLOLE TIKTOK: clip corte (10-22 s) con la battuta finale delle puntate già uscite.

Ogni clip = solo il botta e risposta finale di una puntata (senza sigla, senza domanda di Bronco),
con un titolo grande in alto in Luckiest Guy (bianco, contorno nero spesso) che spiega la situazione.
Nessun costo: niente voci nuove, si riusa l'audio della puntata.

Uso:  python3 tiktok/clip.py            -> rifà tutte le clip in tiktok/clip/
      python3 tiktok/clip.py 16 20      -> rifà solo quelle degli episodi 16 e 20
Le date di uscita e le didascalie sono in tiktok/calendario_clip.json (le legge Make, scenario
"Pillola TikTok 20:30").
"""
import json, os, subprocess, sys, textwrap

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(RADICE, "fonts", "LuckiestGuy-Regular.ttf")
EPISODI = os.path.join(RADICE, "sitcom", "episodi")
USCITA = os.path.join(RADICE, "tiktok", "clip")

# episodio: (inizio s, fine s, stile, titolo)
# stile: "vecchio" (Ep. 2-8, fumetti in alto), "pupazzi" (Ep. 9-19, fascia centrale), "cartone" (Ep. 20+)
CLIP = {
    2:  (14.53, 28.53, "vecchio", "Il salvadanaio intelligente: vede le tasse e si chiude"),
    3:  (14.53, 28.53, "vecchio", "L'ombrello anti-bollette: si apre quando piovono"),
    4:  (14.53, 28.53, "vecchio", "Il modulo per chiedere il modulo"),
    5:  (14.53, 28.53, "vecchio", "La macchina del tempo... ma i prezzi restano qui"),
    6:  (3.50, 17.50, "vecchio", "Il cocktail dietetico: zero gusto, prezzo pieno"),
    7:  (3.50, 17.50, "vecchio", "Il navigatore che ti porta allo sportello giusto"),
    8:  (6.53, 19.63, "vecchio", "Il termosifone a pedali contro le bollette"),
    9:  (14.70, 28.40, "pupazzi", "La calcolatrice che arrotonda sempre per difetto"),
    10: (30.50, 45.40, "pupazzi", "Geremia vuole vincere il concorso degli inventori"),
    11: (28.33, 41.43, "pupazzi", "Soci sì... ma al novanta per cento"),
    12: (30.50, 45.77, "pupazzi", "La macchina dei cocktail che ti fa pagare prima"),
    13: (18.57, 27.40, "pupazzi", "Una tassa per vincere un premio?!"),
    14: (14.60, 30.00, "pupazzi", "La macchina che brinda da sola"),
    15: (13.87, 27.37, "pupazzi", "Black Friday al bar: metà caffè, prezzo pieno"),
    16: (19.63, 32.60, "pupazzi", "Crociera gratis... ma la valigia si paga a peso"),
    17: (12.90, 27.50, "pupazzi", "In crociera si paga anche l'aria di mare"),
    18: (20.60, 32.53, "pupazzi", "Il piatto bucato per il buffet a peso"),
    19: (18.53, 30.67, "pupazzi", "Il salvagente che si gonfia con le lamentele"),
    20: (14.60, 32.50, "cartone", "Ha pagato tutta la crociera... ed era al bar"),
    21: (14.53, 26.50, "cartone", "Cosa regali a chi ha già tutto?"),
    22: (0.00, 14.80, "cartone", "L'Incartatutto ha incartato Geremia"),
    36: (9.03, 22.43, "cartone", "Il carrello salta-coda: salta tutti... anche la cassa!"),
    38: (4.33, 22.33, "cartone", "Il biglietto che scrive da solo gli auguri"),
    39: (10.10, 26.60, "cartone", "L'orologio che ferma i negozi"),
    40: (4.37, 22.63, "cartone", "Il calendario salta-feste: strappi e non spendi"),
    43: (15.63, 33.30, "cartone", "Buon Natale dal bancone di Bronco!"),
    44: (10.17, 25.50, "cartone", "Il portafoglio in letargo: dopo le feste dorme"),
}

# DOMANDE (sì di Robi 28/12): pillole che FINISCONO con una domanda su soldi o regali, come il record
# del 19/12 ("Cosa regali a chi ha già tutto?", 1.343 view IG). Il titolo in alto diventa la domanda e
# in coda c'è un cartello di 2,5 s (ultimo fotogramma fermo e scurito) con la domanda e "scrivilo nei commenti".
# Escono come tiktok/clip/clip_epNN_domanda.mp4.
DOMANDE = {
    36: "Ai saldi hai speso più di quanto hai risparmiato?",
    39: "Qual è il regalo che hai comprato all'ultimo minuto?",
    38: "Qual è il regalo più brutto che hai ricevuto?",
    40: "Quanto ti sono costate queste feste?",
}
CODA = 2.5  # secondi del cartello finale

# altezza della fascia in alto da coprire (px su 1920) e opacità della fascia
STILI = {"vecchio": (215, 1.0, 64), "pupazzi": (385, 1.0, 80), "cartone": (390, 0.55, 80)}


def esc(t):
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%")


def fai(ep, domanda=False, tagli=None, nome_file=None):
    """tagli = (inizio, fine, stile, domanda) per una pillola fuori da CLIP/DOMANDE (modo "pillola")."""
    if tagli:
        a, b, stile, testo_domanda = tagli
        titolo = testo_domanda
    else:
        a, b, stile, titolo = CLIP[ep]
        testo_domanda = DOMANDE.get(ep, "")
    if domanda:
        titolo = testo_domanda
    alto, opac, size = STILI[stile]
    righe = textwrap.wrap(titolo.upper(), 20 if size >= 70 else 24)
    passo = int(size * 1.12)
    y0 = max(20, (alto - passo * len(righe)) // 2 + 6)
    filtri = [f"drawbox=x=0:y=0:w=iw:h={alto}:color=0x23150f@{opac}:t=fill"]
    if opac < 1:  # cartone: copre del tutto la scritta "Ep. N · parte x/5" e il bollino del Natale
        filtri.append("drawbox=x=0:y=0:w=iw:h=220:color=0x23150f@1:t=fill")
    for i, r in enumerate(righe):
        filtri.append(
            f"drawtext=fontfile='{FONT}':text='{esc(r)}':fontsize={size}:fontcolor=white:"
            f"borderw={max(6, size // 9)}:bordercolor=black:x=(w-text_w)/2:y={y0 + i * passo}")
    dur = b - a
    af = f"afade=t=in:d=0.12,afade=t=out:st={dur - 0.35:.3f}:d=0.35"
    nome = f"clip_ep{ep:02d}.mp4"
    if domanda:
        nome = f"clip_ep{ep:02d}_domanda.mp4"
        acceso = f"enable='gte(t,{dur:.3f})'"
        filtri.insert(0, f"tpad=stop_mode=clone:stop_duration={CODA}")
        filtri.append(f"drawbox=x=0:y=0:w=iw:h=ih:color=black@0.62:t=fill:{acceso}")
        righe_d = textwrap.wrap(testo_domanda.upper(), 16)
        sz, pd = 96, int(96 * 1.15)
        yd = 960 - (pd * len(righe_d)) // 2 - 80
        for i, r in enumerate(righe_d):
            filtri.append(
                f"drawtext=fontfile='{FONT}':text='{esc(r)}':fontsize={sz}:fontcolor=white:borderw=11:"
                f"bordercolor=black:x=(w-text_w)/2:y={yd + i * pd}:{acceso}")
        filtri.append(
            f"drawtext=fontfile='{FONT}':text='SCRIVILO NEI COMMENTI':fontsize=72:fontcolor=0xFFD400:borderw=9:"
            f"bordercolor=black:x=(w-text_w)/2:y={yd + len(righe_d) * pd + 60}:{acceso}")
        af += f",apad=pad_dur={CODA}"
        dur += CODA
    if nome_file:
        nome = nome_file
    os.makedirs(USCITA, exist_ok=True)
    out = os.path.join(USCITA, nome)
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}",
           "-i", os.path.join(EPISODI, f"ep{ep:02d}.mp4"), "-vf", ",".join(filtri),
           "-af", af,
           "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print(out, f"{dur:.1f} s")


if __name__ == "__main__":
    argomenti = sys.argv[1:]
    if argomenti[:1] == ["pillola"]:
        # PIANO 2027 (CdA 28/12): la routine serale fa la pillola del giorno con la domanda finale.
        # python3 tiktok/clip.py pillola AAAA-MM-GG EP INIZIO FINE "Domanda?" [stile]
        # -> tiktok/clip/pillola_AAAA-MM-GG.mp4 (stile: cartone di default)
        data, ep, a, b, dom = argomenti[1], int(argomenti[2]), float(argomenti[3]), float(argomenti[4]), argomenti[5]
        stile = argomenti[6] if len(argomenti) > 6 else "cartone"
        fai(ep, domanda=True, tagli=(a, b, stile, dom), nome_file=f"pillola_{data}.mp4")
        sys.exit()
    if argomenti[:1] == ["domande"]:  # python3 tiktok/clip.py domande -> solo le clip con la domanda finale
        for e in sorted(DOMANDE):
            fai(e, domanda=True)
        sys.exit()
    scelti = [int(x) for x in argomenti] or sorted(CLIP)
    for e in scelti:
        fai(e)
