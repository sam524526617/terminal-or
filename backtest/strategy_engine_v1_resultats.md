# Strategy Engine V1 — test fidèle du cahier des charges (or, 2022-2026)

Bougies 5 minutes Dukascopy (BID et ASK) du 02/09/2021 au 15/12/2026, achat au prix ASK, vente au prix BID. Macro : DXY (Yahoo), taux réel 10 ans DFII10 et taux 2 ans DGS2 (FRED), valeur de la veille. Résultats en R (1 R = perte si le stop est touché), comptés à partir du 01/01/2022. Règles fixées avant de lancer, aucun réglage ajusté sur les résultats.

## A. V1 exacte (achats et ventes)

| Période | Trades | Gagnants | Profit factor | R moyen par trade | t | **R par mois** | % par mois à 0,25 % | Creux max | Pire série de pertes |
|---|---|---|---|---|---|---|---|---|---|
| 2022-2024 (recherche) | 5 | 40 % | 0,33 | −0,40 | −1,09 | **−0,06** | −0,01 % | 2,5 R | 2 |
| 2025 (validation) | 2 | 50 % | 0,36 | −0,32 | −0,47 | **−0,05** | −0,01 % | 1,0 R | 1 |
| 2026 (test) | 3 | 33 % | 0,25 | −0,50 | −1,00 | **−0,13** | −0,03 % | 2,0 R | 2 |
| Total 2022-2026 | 10 | 40 % | 0,31 | −0,41 | −1,73 | **−0,07** | −0,02 % | 4,6 R | 2 |

Entonnoir (combien de setups passent chaque étape, achats + ventes, depuis 09/2021) : sweep 23 475 → mss 1 154 → fvg 953 → vwap 748 → macro 184 → h1 58 → tendance 58 → cible 31 → ordre 26 → rempli 11

- **Achats** : 3 trades, 33 % gagnants, −0,50 R par trade, **−0,03 R par mois**, creux max 2,0 R.
- **Ventes** : 7 trades, 43 % gagnants, −0,38 R par trade, **−0,04 R par mois**, creux max 3,1 R.

Par séance : Asie (18 h-3 h NY) 5 trades, −0,40 R · Londres (3 h-8 h NY) 2 trades, −0,25 R · New York (8 h-17 h) 3 trades, −0,55 R
Par force de la macro : 0,35 ≤ |M| < 0,6 6 trades, −0,52 R · |M| ≥ 0,6 4 trades, −0,25 R
MFE moyen 1,20 R, MAE moyen 0,95 R (jusqu'où le trade est allé en faveur / contre, en R), stop moyen 4,69 $.

Témoin au hasard (même contexte, mêmes stops et cibles, 100 tirages) : R moyen par trade médian −0,11, la stratégie fait mieux que **19 %** des tirages.

## B. V1 corrigée : achats seulement + filtre de tendance (entrée FVG)

| Période | Trades | Gagnants | Profit factor | R moyen par trade | t | **R par mois** | % par mois à 0,25 % | Creux max | Pire série de pertes |
|---|---|---|---|---|---|---|---|---|---|
| 2022-2024 (recherche) | 2 | 50 % | 0,50 | −0,25 | −0,33 | **−0,01** | −0,00 % | 1,0 R | 1 |
| 2025 (validation) | 0 | — | — | — | — | — | — | — | — |
| 2026 (test) | 0 | — | — | — | — | — | — | — | — |
| Total 2022-2026 | 2 | 50 % | 0,50 | −0,25 | −0,33 | **−0,01** | −0,00 % | 1,0 R | 1 |

## C. V1 corrigée : achats seulement + filtre de tendance (entrée au marché)

| Période | Trades | Gagnants | Profit factor | R moyen par trade | t | **R par mois** | % par mois à 0,25 % | Creux max | Pire série de pertes |
|---|---|---|---|---|---|---|---|---|---|
| 2022-2024 (recherche) | 1 | 100 % | — | +0,50 | — | **+0,01** | +0,00 % | 0,0 R | 0 |
| 2025 (validation) | 1 | 0 % | 0,00 | −1,00 | — | **−0,08** | −0,02 % | 1,0 R | 1 |
| 2026 (test) | 1 | 0 % | 0,00 | −1,00 | — | **−0,09** | −0,02 % | 1,0 R | 1 |
| Total 2022-2026 | 3 | 33 % | 0,25 | −0,50 | −1,00 | **−0,03** | −0,01 % | 2,0 R | 2 |

## Réglages voisins (V1 exacte)

Corps ≥ 0,5 / 0,6 / 0,7 × déplacement ≥ 1,0 / 1,2 / 1,5 ATR × expiration 3 / 6 / 12 bougies, plus la macro sur 5 / 20 / 60 séances. Une règle solide reste positive autour de ses réglages.

- 27 réglages voisins : **0 positifs sur 27**, R par mois médian −0,07 (du pire −0,08 au meilleur −0,02).
- Macro sur 5 séances au lieu de 20 : 7 trades, −0,01 R par mois.
- Macro sur 60 séances au lieu de 20 : 11 trades, −0,09 R par mois.

Mesure du passé, pas une promesse. Le document le dit lui-même : ne pas annoncer de rentabilité avant validation hors échantillon et analyse de robustesse.
