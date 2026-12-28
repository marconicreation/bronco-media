# Pillole TikTok (dal 4/12/2026)

Perché: su TikTok i video corti rendono di più (spot tazza Bronco 9 s del 30/11: 246 visualizzazioni e
6 follower; le puntate da 45-75 s vengono guardate in media 3-6 s).

Cosa: ogni sera alle 20:30 esce su TikTok una "pillola" di 9-18 s: il botta e risposta finale di una
puntata già uscita (niente sigla, niente domanda di Bronco), con il titolo grande in alto in Luckiest Guy.
Costo: zero crediti voce (audio già fatto), ~4 crediti Make al giorno, Zernio gratis (post illimitati).

- `tiktok/clip.py` taglia le clip (tempi e titoli nel dizionario CLIP) in `tiktok/clip/`.
- `tiktok/calendario.py` scrive `tiktok/calendario_clip.json` (data, didascalia, link del video).
- I record sono nel data store Make 233472 con chiave `clip-AAAA-MM-GG`; lo scenario Make 8975031
  "Pillola TikTok 20:30" pubblica quella del giorno via Zernio ed esito in `tiktok_clip_ultimo`.
- Calendario caricato fino al 31/12 (Ep. 2-22 fino al 24/12, Ep. 43 il 25/12, Ep. 44 il 27/12, poi Ep. 36-39-38-40 dal 28 al 31/12 nella versione con la domanda finale: `python3 tiktok/clip.py domande`, file clip_epNN_domanda.mp4). Se non c'è il record del giorno, non esce nulla.
- I video fino a Ep. 22 sono letti dal ramo `claude/project-thread-i302fl`; quelli da Ep. 36 in poi da `main`.

Per aggiungere giorni: aggiungi la clip in CLIP, la riga in PIANO, rilancia i due script, carica i record.

## Dal 1/1/2027 (CdA di Robi del 28/12)
Ogni sera la routine serale della sitcom prepara la pillola del giorno dopo con la domanda su soldi o regali:
`python3 tiktok/clip.py pillola AAAA-MM-GG EP INIZIO FINE "Domanda?"` -> `tiktok/clip/pillola_AAAA-MM-GG.mp4`, poi carica il record
`clip-AAAA-MM-GG` (istruzioni in sitcom/TASK_SITCOM.md, sezione "PIANO 2027", punto C).
