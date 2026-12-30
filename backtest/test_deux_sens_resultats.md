# Acheter et vendre : fondamental et technique dans le même sens

Or, bougies 1 h du 01/01/2022 au 30/11/2026, achat ASK / vente BID, frais de nuit et blocage des annonces compris. Dernier score connu : -23 le 30/12/2026. Score ≥ +10 : 35 % du temps, ≤ −10 : 39 %.

| Version | Sens | Trades | Gagnants | R par trade | **R par mois** | Profit factor | Creux max | Pertes d'affilée | t |
|---|---|---|---|---|---|---|---|---|---|
| **Fonda ET technique (ta règle)** | achats | 146 | 42 % | +0,18 | **+0,44** | 1,31 | 10,3 R | 8 | 1,51 |
| **Fonda ET technique (ta règle)** | ventes | 44 | 43 % | +0,25 | **+0,18** | 1,42 | 9,4 R | 6 | 1,10 |
| **Fonda ET technique (ta règle)** | les deux | 190 | 42 % | +0,19 | **+0,63** | 1,33 | 12,3 R | 7 | 1,86 |
| Technique seule | achats | 278 | 43 % | +0,21 | **+0,99** | 1,37 | 15,0 R | 11 | 2,43 |
| Technique seule | ventes | 48 | 42 % | +0,20 | **+0,17** | 1,34 | 9,4 R | 6 | 0,96 |
| Technique seule | les deux | 326 | 43 % | +0,21 | **+1,16** | 1,36 | 21,9 R | 10 | 2,62 |
| Technique, fonda pas contre | achats | 216 | 44 % | +0,24 | **+0,88** | 1,43 | 10,0 R | 6 | 2,44 |
| Technique, fonda pas contre | ventes | 45 | 42 % | +0,22 | **+0,17** | 1,37 | 9,4 R | 6 | 0,99 |
| Technique, fonda pas contre | les deux | 261 | 44 % | +0,24 | **+1,05** | 1,42 | 16,1 R | 8 | 2,63 |
| Technique + signe du score (version du terminal) | achats | 184 | 45 % | +0,27 | **+0,86** | 1,50 | 8,5 R | 8 | 2,57 |
| Technique + signe du score (version du terminal) | ventes | 45 | 42 % | +0,22 | **+0,17** | 1,37 | 9,4 R | 6 | 0,99 |
| Technique + signe du score (version du terminal) | les deux | 229 | 45 % | +0,26 | **+1,02** | 1,47 | 11,4 R | 8 | 2,74 |

## R par mois, année par année (trades)

| Version | Sens | 2022 | 2023 | 2024 | 2025 | 2026 | 2022-2024 | 2025-2026 | **2022-2026** |
|---|---|---|---|---|---|---|---|---|---|
| **Fonda ET technique (ta règle)** | achats | +0,24 (6) | −0,15 (38) | +0,20 (29) | +1,59 (63) | +0,32 (10) | +0,10 (73) | +0,98 (73) | +0,44 (146) |
| **Fonda ET technique (ta règle)** | ventes | −0,61 (18) | +0,41 (7) | — | — | +1,21 (19) | −0,07 (25) | +0,58 (19) | +0,18 (44) |
| **Fonda ET technique (ta règle)** | les deux | −0,37 (24) | +0,26 (45) | +0,20 (29) | +1,59 (63) | +1,53 (29) | +0,03 (98) | +1,56 (92) | +0,63 (190) |
| Technique seule | achats | −0,35 (30) | −0,35 (65) | +0,85 (64) | +3,40 (94) | +1,46 (25) | +0,05 (159) | +2,47 (119) | +0,99 (278) |
| Technique seule | ventes | −0,61 (18) | +0,41 (7) | — | — | +1,12 (23) | −0,07 (25) | +0,53 (23) | +0,17 (48) |
| Technique seule | les deux | −0,96 (48) | +0,06 (72) | +0,85 (64) | +3,40 (94) | +2,57 (48) | −0,02 (184) | +3,01 (142) | +1,16 (326) |
| Technique, fonda pas contre | achats | +0,13 (18) | −0,32 (50) | +0,53 (38) | +2,91 (88) | +1,19 (22) | +0,11 (106) | +2,09 (110) | +0,88 (216) |
| Technique, fonda pas contre | ventes | −0,61 (18) | +0,41 (7) | — | — | +1,12 (20) | −0,07 (25) | +0,53 (20) | +0,17 (45) |
| Technique, fonda pas contre | les deux | −0,49 (36) | +0,09 (57) | +0,53 (38) | +2,91 (88) | +2,31 (42) | +0,04 (131) | +2,62 (130) | +1,05 (261) |
| Technique + signe du score (version du terminal) | achats | +0,30 (13) | −0,08 (43) | +0,12 (33) | +2,51 (81) | +1,49 (14) | +0,11 (89) | +2,02 (95) | +0,86 (184) |
| Technique + signe du score (version du terminal) | ventes | −0,61 (18) | +0,41 (7) | — | — | +1,12 (20) | −0,07 (25) | +0,53 (20) | +0,17 (45) |
| Technique + signe du score (version du terminal) | les deux | −0,32 (31) | +0,33 (50) | +0,12 (33) | +2,51 (81) | +2,61 (34) | +0,04 (114) | +2,56 (115) | +1,02 (229) |

## Le code du terminal (strategie.rejouer)

| Période | Trades | Gagnants | R par trade | Total | Profit factor | Creux max | Pertes d'affilée |
|---|---|---|---|---|---|---|---|
| 2022 | 31 | 32 % | −0,12 | −3,8 R | 0,82 | 11,4 R | 6 |
| 2023 | 50 | 36 % | +0,08 | +4,0 R | 1,13 | 6,3 R | 5 |
| 2024 | 33 | 39 % | +0,04 | +1,4 R | 1,07 | 7,1 R | 7 |
| 2025 | 81 | 48 % | +0,37 | +30,1 R | 1,70 | 5,6 R | 6 |
| 2026 | 34 | 65 % | +0,84 | +28,5 R | 3,45 | 4,5 R | 4 |
| 2022-2024 | 114 | 36 % | +0,01 | +1,6 R | 1,02 | 11,4 R | 8 |
| 2025-2026 | 115 | 53 % | +0,51 | +58,6 R | 2,07 | 5,6 R | 6 |
| **2022-2026** | 229 | 45 % | +0,26 | +60,2 R | 1,47 | 11,4 R | 8 |

Mois positifs : 23, négatifs : 19, sans trade : 17. Pire mois −4,1 R, meilleur +10,7 R.

## À retenir

- Exiger le fondamental du même côté réduit le creux de 21,9 à 11,4 R, pour presque le même gain (+1,02 au lieu de +1,16 R par mois).
- La version du terminal (signe du score) a été retenue après avoir vu ces quatre versions : le seuil ±10 fixé d'avance donnait +0,63 R par mois.
- 2022-2024 : à peu près zéro. Presque tout le gain vient de 2025-2026.
- Les ventes : 45 trades, t = 0,99. Positives, mais pas prouvées.
