# Test final de la stratégie du terminal

Or, bougies 1 h du 01/01/2022 au 30/11/2026, achat ASK / vente BID, frais de nuit de 6 % par an compris, pas d'entrée à l'heure des annonces. Contrôle du code : écart de 0 signal avec les backtests précédents.

| Année | Trades | Gagnants | R par trade | **R par mois** | Profit factor | Creux max | Pertes d'affilée | Or sur la période |
|---|---|---|---|---|---|---|---|---|
| 2022 | 30 | 30 % | −0,14 | **−0,35** | 0,80 | 10,6 R | 11 | −0 % |
| 2023 | 65 | 32 % | −0,06 | **−0,35** | 0,90 | 10,3 R | 8 | +13 % |
| 2024 | 64 | 42 % | +0,16 | **+0,85** | 1,28 | 7,1 R | 6 | +27 % |
| 2025 | 94 | 50 % | +0,43 | **+3,40** | 1,84 | 5,4 R | 6 | +65 % |
| 2026 | 25 | 60 % | +0,64 | **+1,46** | 2,53 | 4,3 R | 4 | −17 % |
| Avant : 2022-2024 | 159 | 36 % | +0,01 | **+0,05** | 1,02 | 15,0 R | 11 | +44 % |
| Récent : 2025-2026 | 119 | 52 % | +0,48 | **+2,47** | 1,96 | 5,4 R | 6 | +38 % |
| **2022-2026** | 278 | 43 % | +0,21 | **+0,99** | 1,37 | 15,0 R | 11 | +98 % |

Statistique t : 2,43 (il faut au moins 2 pour écarter la chance). Mois positifs : 24, négatifs : 20, sans gain ni perte : 15. Pire mois −4,6 R, meilleur +12,7 R. Issues : stop 153, objectif 107, durée max 18.

## Contrôles

| Version | Trades | R par trade | R par mois |
|---|---|---|---|
| Règles figées, avec frais de nuit | 278 | +0,21 | +0,99 |
| Sans les frais de nuit (comme avant) | 278 | +0,24 | +1,12 |
| Sans le blocage des annonces | 279 | +0,22 | +1,02 |
| Sans objectif (sortie à 48 h) | 206 | +0,30 | +1,05 |
| Cassures sans aucune condition | 573 | +0,06 | +0,60 |
| Achats au hasard dans les mêmes conditions (médiane de 200) | — | +0,16 | la stratégie bat 84 % des tirages |
| Achats au hasard à n'importe quel moment (médiane de 200) | — | +0,03 | la stratégie bat 100 % des tirages |

## Une année type (57 trades, 5 000 années simulées à partir de ces résultats)

- Résultat d'une année : médiane +12,8 R, une année sur dix sous −0,6 R. Années perdantes : 11 %.
- Creux dans l'année : médiane 7,1 R, une année sur vingt au-delà de 14,1 R.

| Risque par trade | Année médiane | Une année sur dix, pire que | Creux d'une année sur vingt |
|---|---|---|---|
| 0,25 % | +3,2 % | −0,2 % | −3,5 % |
| 0,50 % | +6,4 % | −0,3 % | −7,0 % |
| 1,00 % | +12,8 % | −0,6 % | −14,1 % |
| 2,00 % | +25,7 % | −1,2 % | −28,1 % |

Ces années simulées supposent que l'avenir ressemble à 2022-2026, une période où l'or a beaucoup monté. Ce n'est pas une promesse.

## À retenir

- Presque tout le gain vient de 2025-2026. Sur 2022-2024, la stratégie fait à peu près zéro (+0,05 R par mois, creux de 15 R).
- Les règles ont été choisies sur ces mêmes années : il ne reste aucune donnée vierge. Seuls les trades d'après le 27/12/2026 seront une vraie preuve.
- L'essentiel vient de la tendance (acheter au hasard dans les mêmes conditions fait déjà +0,16 R) ; la cassure ajoute peu.
