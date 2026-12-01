# Cartone animato 2D (prova, 1/12/2026)

Bronco ridisegnato a pezzi nello stile dei disegni originali di Canva (ElevenLabs Seedream 5.5, flow 7LhLX0p30WIS7Bx6lb9H):
- `bronco/pezzi/testa_01..12.png`: teste uguali con bocche diverse. 1 M/B/P, 2 denti (S/T), 3 E, 4 A, 5 O, 6 U, 7 F/V, 8 L, 9 sorriso a riposo, 10 occhi chiusi, 11 risata, 12 arrabbiato.
- `bronco/pezzi/parte_06.png` busto, `parte_02/03.png` braccia intere, `parte_04/05.png` parti alte delle braccia.
- `bronco/bar.png` sfondo del bar col bancone (bordo del piano a y≈1251 su 1920).
- `script/estrai.py` scontorna i fogli su fondo verde.
- `script/scena_bronco.py` anima Bronco: bocca dai fonemi di Rhubarb Lip Sync 1.14 (`rhubarb -r phonetic -f json`), braccia con perno sulla spalla, testa che annuisce, respiro, battito di ciglia, zoom senza perdere risoluzione.
Non usato nelle puntate finché Robi non approva.

## Macchina delle puntate a cartone (1/12/2026)
`python3 cartone/episodio_cartone.py --veloce sitcom/episodi/epNN.json uscita.mp4 cartella_voci`
- Stesso JSON, stesse voci (NN.mp3 da `episodio_pupazzi.py --battute --veloce`), effetti, canzone e sigla delle puntate a pupazzi.
- Pezzi: `cartone/{bronco,geremia,bartolomeo}/pezzi/` (12 teste: 1-9 bocche Rhubarb, 10 occhi chiusi, 11 risata, 12 reazione), rig in `cartone/rig.py`.
- Set: Bronco da solo dietro al bancone (`bronco/bar.png`); Geremia (sinistra) e Bartolomeo (destra) dal lato clienti (`clienti.png`).
- Regia automatica: primo piano in apertura, alternanza mezzo busto / primo piano (Bronco) e due clienti / primo piano, battute lunghe tagliate in due, primissimo con scatto se urlano, braccio alzato DAVANTI al corpo su ! e ?.
- Rhubarb Lip Sync 1.14 (MIT) si scarica da solo in /tmp/rhubarb.
- La routine NON lo usa finché Robi non dà il via.
- Battute: evitare "pure" (ElevenLabs lo legge "piur"): usare "anche".
