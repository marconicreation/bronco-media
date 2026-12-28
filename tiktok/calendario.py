#!/usr/bin/env python3
"""Calendario delle pillole TikTok (una al giorno alle 20:30) e didascalie.
python3 tiktok/calendario.py  -> scrive tiktok/calendario_clip.json (lo carica Claude nel data store Make 233472,
chiavi "clip-AAAA-MM-GG"; lo scenario Make "Pillola TikTok 20:30" pubblica quella del giorno via Zernio)."""
import json, os
RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAMO = "claude/project-thread-i302fl"
URL = f"https://raw.githubusercontent.com/marconicreation/bronco-media/{RAMO}/tiktok/clip/clip_ep{{:02d}}.mp4"
# le clip nuove (Ep. 36 in poi) stanno su main
URL_MAIN = "https://raw.githubusercontent.com/marconicreation/bronco-media/main/tiktok/clip/clip_ep{:02d}.mp4"
URL_DOMANDA = "https://raw.githubusercontent.com/marconicreation/bronco-media/main/tiktok/clip/clip_ep{:02d}_domanda.mp4"
DAL_DOMANDA = 28  # dal 28/12 le pillole sono le versioni con la domanda finale (tiktok/clip.py domande)

# (giorno di dicembre, episodio, gancio, domanda, hashtag a tema)
PIANO = [
    (4, 16, "Crociera gratis... ma la valigia si paga a peso 🎈🧳", "Tu cosa ti porteresti in una valigia di palloncini?", "#crociera #vacanze"),
    (5, 20, "Ha pagato tutta la crociera... e non è mai partito dal bar 🚢🪑", "A te una crociera al bancone basterebbe?", "#crociera #fregatura"),
    (6, 8, "Il termosifone a pedali: il caldo te lo fai da solo 🚴🔥", "Voi pedalereste per scaldarvi?", "#bollette #inverno"),
    (7, 12, "La macchina dei cocktail che ti fa pagare PRIMA 🍸🧾", "Qual è la cosa più assurda che ti hanno fatto pagare in anticipo?", "#cocktail #invenzioni"),
    (8, 18, "Il piatto bucato per il buffet a peso 🍽️🕳️", "Al buffet a peso cosa ti metteresti nel piatto?", "#buffet #cibo"),
    (9, 15, "Black Friday al bar: metà caffè, prezzo pieno ☕✂️", "Qual è lo sconto più finto che hai visto?", "#caffè #sconti"),
    (10, 13, "Una tassa per vincere un premio?! 😵🧾", "Anche a te è capitato di pagare per vincere qualcosa?", "#burocrazia #tasse"),
    (11, 17, "In crociera si paga anche l'aria di mare 🫙🧅", "L'aria del bar la pagheresti?", "#crociera #risate"),
    (12, 19, "Il salvagente che si gonfia con le lamentele 🛟😤", "Di cosa ti lamenteresti per gonfiarlo?", "#lamentele #crociera"),
    (13, 11, "Soci sì... ma al novanta per cento 🤑", "Anche tu hai un amico così?", "#amici #soldi"),
    (14, 6, "Il cocktail dietetico: zero gusto, prezzo pieno 🍹", "Lo berreste un cocktail a zero gusto?", "#dieta #cocktail"),
    (15, 14, "La macchina che brinda da sola 🥂🤖", "Con chi brinderesti stasera?", "#brindisi #invenzioni"),
    (16, 10, "Mille scuse per non pagare il caffè ☕🙊", "Qual è la scusa migliore per non offrire il caffè?", "#caffè #scuse"),
    (17, 9, "La calcolatrice che arrotonda sempre per difetto 🧮", "La vorreste anche voi?", "#conti #soldi"),
    (18, 7, "Il navigatore che ti porta allo sportello giusto 🧭🏛️", "Lo sportello giusto esiste davvero?", "#burocrazia #uffici"),
    (19, 21, "Cosa regali a chi ha già tutto? 🎁🤔", "Tu cosa regali a chi ha già tutto?", "#regalidinatale #natale"),
    (20, 5, "La macchina del tempo... ma i prezzi restano qui ⏳💸", "In che anno torneresti per fare la spesa?", "#prezzi #nostalgia"),
    (21, 22, "L'Incartatutto ha incartato Geremia 🎁🐒", "Un Geremia incartato sotto l'albero lo vorresti?", "#natale #regali"),
    (22, 2, "Il salvadanaio intelligente: vede le tasse e si chiude 🐷", "Vi servirebbe un salvadanaio così?", "#tasse #risparmio"),
    (23, 3, "L'ombrello anti-bollette ☂️🧾", "Quale bolletta vi fa più paura?", "#bollette #pioggia"),
    (24, 4, "Il modulo per chiedere il modulo 📝", "Qual è il modulo più assurdo che avete compilato?", "#burocrazia #natale"),
    # 27-31/12 (sì di Robi 27/12): clip dalle puntate recenti con le voci
    (27, 44, "Il portafoglio in letargo: dopo le feste dorme fino a primavera 👛😴", "E il tuo portafoglio, come sta dopo le feste?", "#dopofeste #portafoglio"),
    # 28-31/12 (sì di Robi 28/12): stesse clip ma con la DOMANDA su soldi o regali in alto e nel cartello finale
    (28, 36, "Il carrello salta-coda: salta tutti... anche la cassa 🛒💨", "Ai saldi hai speso più di quanto hai risparmiato?", "#saldi #soldi"),
    (29, 39, "L'orologio che ferma i negozi: regali comprati all'ultimo secondo ⏰🎁", "Qual è il regalo che hai comprato all'ultimo minuto?", "#regali #ultimominuto"),
    (30, 38, "Il biglietto che scrive da solo quello che pensi DAVVERO ✍️😬", "Qual è il regalo più brutto che hai ricevuto?", "#regalibrutti #natale"),
    (31, 40, "Il calendario che salta le feste: strappi e non spendi 📅💸", "Quanto ti sono costate queste feste?", "#capodanno #soldi"),
]

FISSI = "#cartonianimati #comicità #ridere #bar #perte #marconicreation"

def didascalia(g, d, h):
    return (f"{g}\n\n{d} Scrivilo qui 👇\n\n"
            "È un pezzo di \"Al bancone di Bronco\", la sitcom a cartoni del bar: la puntata intera è sul profilo, "
            "e ogni giorno alle 13 ne esce una nuova 🍸 Segui per non perderla!\n\n"
            f"{h} {FISSI}")

if __name__ == "__main__":
    out = {}
    for giorno, ep, g, d, h in PIANO:
        data = f"2026-12-{giorno:02d}"
        out[f"clip-{data}"] = {"date": data, "m1": didascalia(g, d, h), "v1": (URL_DOMANDA if giorno >= DAL_DOMANDA else URL_MAIN if ep >= 36 else URL).format(ep)}
    p = os.path.join(RADICE, "tiktok", "calendario_clip.json")
    json.dump(out, open(p, "w"), ensure_ascii=False, indent=1)
    print(p, len(out))
