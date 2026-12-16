# Recherche de stratégies en imbriquant les indicateurs (or, H1, 2008-2026)

Bougies 1 heure Dukascopy BID et ASK de 01/2007 à 11/2026. Achat au prix ASK, vente au prix BID (écart réel payé). **3672 stratégies** essayées (4 déclencheurs × 51 combinaisons de filtres × 2 sens × 9 sorties). Recherche 2008-2016, validation 2017-2021, test final 2022-2026. 150 trades minimum en recherche. 1 R = la perte si le stop est touché.

## 1. Le niveau du hasard

Même recherche avec des entrées tirées au sort (20 fois) : la « meilleure » stratégie atteint par pure chance un t médian de **2,47**, et jusqu'à **2,76** (95 %). Le meilleur t réel est **2,36**.

Lecture : une stratégie qui ne dépasse pas ce niveau peut très bien n'être qu'un coup de chance, même si son total paraît beau.

## 2. Les 25 meilleures en recherche (2008-2016), puis leur validation et leur test

| # | Stratégie | Recherche : trades | Moy. | t | Au-dessus du hasard ? | Validation 2017-21 : moy. (t) | Test 2022-26 : moy. (t, trades) |
|---|---|---|---|---|---|---|---|
| 1 | Vente · Cassure 20 h · régime sans tendance + session Asie · stop 1,5 ATR, objectif 3 R | 160 | +0,34 | **2,36** | non | −0,06 (−0,4) | non testée |
| 2 | Achat · Cassure 20 h · session Londres + fondamental dans le sens · stop 2,5 ATR, objectif 3 R | 170 | +0,24 | **2,28** | non | +0,11 (0,7) | non testée |
| 3 | Achat · Cassure 20 h · volatilité basse · stop 2,5 ATR, objectif 1 R | 150 | +0,18 | **2,28** | non | +0,11 (0,9) | non testée |
| 4 | Achat · Cassure 20 h · fondamental dans le sens · stop 2,5 ATR, objectif 3 R | 404 | +0,13 | **2,21** | non | +0,10 (1,2) | non testée |
| 5 | Achat · Cassure 20 h · fondamental dans le sens · stop 2,5 ATR, objectif 2 R | 419 | +0,12 | **2,20** | non | +0,11 (1,4) | non testée |
| 6 | Vente · Cassure 20 h · régime sans tendance + session Londres · stop 2,5 ATR, objectif 3 R | 249 | +0,19 | **2,17** | non | +0,16 (1,2) | non testée |
| 7 | Achat · Cassure 20 h · tendance H4 dans le sens + session Londres · stop 2,5 ATR, objectif 3 R | 315 | +0,16 | **2,16** | non | +0,05 (0,5) | non testée |
| 8 | Achat · Grande bougie · dans le sens de la moyenne 200 j + session Londres · stop 2,5 ATR, objectif 3 R | 208 | +0,20 | **2,15** | non | +0,03 (0,3) | non testée |
| 9 | Achat · Cassure 20 h · dans le sens de la moyenne 200 j + fondamental dans le sens · stop 2,5 ATR, objectif 3 R | 325 | +0,14 | **2,10** | non | +0,11 (1,2) | non testée |
| 10 | Vente · Cassure 20 h · dans le sens de la moyenne 200 j + session Londres · stop 2,5 ATR, objectif 3 R | 183 | +0,21 | **2,04** | non | −0,05 (−0,3) | non testée |
| 11 | Achat · Cassure 20 h · tendance H4 dans le sens + fondamental dans le sens · stop 2,5 ATR, objectif 3 R | 339 | +0,14 | **2,01** | non | +0,11 (1,2) | non testée |
| 12 | Achat · Cassure 20 h · dans le sens de la moyenne 200 j + fondamental dans le sens · stop 2,5 ATR, objectif 2 R | 337 | +0,12 | **2,00** | non | +0,12 (1,4) | non testée |
| 13 | Vente · Croisement moyenne 20 h · tendance H4 dans le sens + volatilité basse · stop 1,5 ATR, objectif 3 R | 183 | +0,27 | **1,99** | non | −0,25 (−1,3) | non testée |
| 14 | Vente · Croisement moyenne 20 h · tendance H4 dans le sens + volatilité basse · stop 1,0 ATR, objectif 3 R | 201 | +0,26 | **1,96** | non | −0,26 (−1,4) | non testée |
| 15 | Vente · Grande bougie · régime sans tendance + session New York · stop 2,5 ATR, objectif 3 R | 467 | +0,10 | **1,89** | non | −0,02 (−0,3) | non testée |
| 16 | Vente · Cassure 20 h · régime sans tendance + tendance H4 dans le sens · stop 2,5 ATR, objectif 1 R | 474 | +0,08 | **1,89** | non | −0,06 (−1,0) | non testée |
| 17 | Achat · Grande bougie · tendance H4 dans le sens + session Londres · stop 2,5 ATR, objectif 3 R | 222 | +0,17 | **1,89** | non | +0,04 (0,3) | non testée |
| 18 | Achat · Cassure 20 h · régime dans le sens + fondamental dans le sens · stop 2,5 ATR, objectif 2 R | 192 | +0,16 | **1,87** | non | +0,17 (1,6) | non testée |
| 19 | Achat · Cassure 20 h · tendance H4 dans le sens + fondamental dans le sens · stop 2,5 ATR, objectif 2 R | 354 | +0,12 | **1,87** | non | +0,13 (1,6) | non testée |
| 20 | Vente · Cassure 20 h · régime sans tendance + fondamental dans le sens · stop 1,0 ATR, objectif 3 R | 211 | +0,23 | **1,87** | non | −0,10 (−0,7) | non testée |
| 21 | Vente · Croisement moyenne 20 h · dans le sens de la moyenne 200 j + volatilité basse · stop 2,5 ATR, objectif 2 R | 179 | +0,18 | **1,87** | non | −0,35 (−2,0) | non testée |
| 22 | Vente · Grande bougie · tendance H4 dans le sens + fondamental dans le sens · stop 1,5 ATR, objectif 3 R | 251 | +0,20 | **1,86** | non | −0,07 (−0,5) | non testée |
| 23 | Achat · Cassure 20 h · session Londres · stop 2,5 ATR, objectif 3 R | 428 | +0,12 | **1,86** | non | +0,07 (0,8) | non testée |
| 24 | Vente · Cassure 20 h · régime sans tendance + fondamental dans le sens · stop 1,5 ATR, objectif 2 R | 194 | +0,19 | **1,86** | non | −0,17 (−1,3) | non testée |
| 25 | Achat · Cassure 20 h · dans le sens de la moyenne 200 j + session Londres · stop 2,5 ATR, objectif 3 R | 275 | +0,15 | **1,85** | non | +0,11 (1,0) | non testée |

## 3. Vue d'ensemble par famille (recherche 2008-2016, part des stratégies à moyenne positive)

| Déclencheur | Achats | Ventes |
|---|---|---|
| Cassure 20 h | 51 % (320) | 59 % (283) |
| Repli RSI 2 | 13 % (397) | 19 % (396) |
| Grande bougie | 39 % (276) | 58 % (267) |
| Croisement moyenne 20 h | 18 % (350) | 33 % (369) |

## Verdict

Aucune stratégie ne dépasse le niveau du hasard ET ne tient en validation : en imbriquant ces indicateurs, on ne trouve rien qui ne s'explique pas par la chance. **Pas de stratégie rentable démontrée.**

Mesure du passé, pas une promesse.
