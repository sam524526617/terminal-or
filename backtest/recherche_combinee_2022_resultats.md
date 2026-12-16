# Recherche de stratégies en imbriquant les indicateurs (or, H1, 2022-2026)

Bougies 1 heure Dukascopy BID et ASK de 06/2020 à 11/2026. Achat au prix ASK, vente au prix BID (écart réel payé). **3672 stratégies** essayées (4 déclencheurs × 51 combinaisons de filtres × 2 sens × 9 sorties). Recherche 2022-01 → 2025-01, validation 2025-01 → 2026-01, test final à partir de 2026-01. 60 trades minimum en recherche. 1 R = la perte si le stop est touché.

## 1. Le niveau du hasard

Même recherche avec des entrées tirées au sort (20 fois) : la « meilleure » stratégie atteint par pure chance un t médian de **3,12**, et jusqu'à **3,51** (95 %). Le meilleur t réel est **3,45**.

Lecture : une stratégie qui ne dépasse pas ce niveau peut très bien n'être qu'un coup de chance, même si son total paraît beau.

## 2. Les 25 meilleures en recherche, puis leur validation et leur test

| # | Stratégie | Recherche : trades | Moy. | t | Au-dessus du hasard ? | Validation : moy. (t, trades) | Test final : moy. (t, trades) |
|---|---|---|---|---|---|---|---|
| 1 | Achat · Grande bougie · volatilité haute + session New York · stop 1,0 ATR, objectif 2 R | 91 | +0,55 | **3,45** | non | −0,13 (−0,4, 24) | non testée |
| 2 | Achat · Grande bougie · dans le sens de la moyenne 200 j + volatilité haute · stop 1,0 ATR, objectif 2 R | 79 | +0,58 | **3,44** | non | +0,22 (0,8, 32) | non testée |
| 3 | Achat · Grande bougie · tendance H4 dans le sens + volatilité haute · stop 1,0 ATR, objectif 2 R | 79 | +0,54 | **3,21** | non | +0,22 (0,8, 27) | non testée |
| 4 | Achat · Grande bougie · tendance H4 dans le sens + session New York · stop 2,5 ATR, objectif 1 R | 201 | +0,21 | **3,18** | non | +0,19 (1,7, 68) | non testée |
| 5 | Achat · Grande bougie · volatilité haute · stop 1,0 ATR, objectif 2 R | 105 | +0,45 | **3,08** | non | +0,22 (0,8, 32) | non testée |
| 6 | Achat · Grande bougie · tendance H4 dans le sens + session New York · stop 1,0 ATR, objectif 2 R | 224 | +0,29 | **2,96** | non | +0,36 (2,1, 77) | non testée |
| 7 | Achat · Grande bougie · volatilité haute + session New York · stop 1,5 ATR, objectif 1 R | 91 | +0,29 | **2,87** | non | +0,02 (0,1, 24) | non testée |
| 8 | Achat · Cassure 20 h · tendance H4 dans le sens + volatilité haute · stop 2,5 ATR, objectif 2 R | 65 | +0,37 | **2,64** | non | +0,45 (1,6, 21) | non testée |
| 9 | Achat · Grande bougie · tendance H4 dans le sens + session New York · stop 1,0 ATR, objectif 3 R | 219 | +0,32 | **2,58** | non | +0,41 (1,8, 74) | non testée |
| 10 | Achat · Grande bougie · volatilité haute + session New York · stop 1,0 ATR, objectif 1 R | 93 | +0,27 | **2,57** | non | −0,17 (−0,8, 24) | non testée |
| 11 | Achat · Grande bougie · volatilité haute + session New York · stop 1,0 ATR, objectif 3 R | 90 | +0,48 | **2,43** | non | −0,10 (−0,3, 24) | non testée |
| 12 | Achat · Grande bougie · tendance H4 dans le sens + session New York · stop 1,5 ATR, objectif 2 R | 211 | +0,23 | **2,42** | non | +0,32 (1,9, 72) | non testée |
| 13 | Achat · Grande bougie · tendance H4 dans le sens + session New York · stop 2,5 ATR, objectif 2 R | 180 | +0,21 | **2,42** | non | +0,18 (1,2, 65) | non testée |
| 14 | Achat · Grande bougie · dans le sens de la moyenne 200 j + volatilité haute · stop 2,5 ATR, objectif 1 R | 73 | +0,25 | **2,32** | non | +0,33 (2,3, 30) | non testée |
| 15 | Achat · Croisement moyenne 20 h · tendance H4 dans le sens + session Londres · stop 2,5 ATR, objectif 3 R | 113 | +0,32 | **2,30** | non | +0,41 (2,1, 59) | non testée |
| 16 | Achat · Cassure 20 h · volatilité haute + session New York · stop 1,0 ATR, objectif 2 R | 82 | +0,38 | **2,28** | non | −0,14 (−0,4, 14) | non testée |
| 17 | Achat · Cassure 20 h · dans le sens de la moyenne 200 j + volatilité haute · stop 1,0 ATR, objectif 2 R | 71 | +0,40 | **2,25** | non | +0,27 (0,9, 26) | non testée |
| 18 | Achat · Grande bougie · volatilité haute + session New York · stop 1,5 ATR, objectif 3 R | 85 | +0,40 | **2,24** | non | +0,11 (0,4, 23) | non testée |
| 19 | Achat · Grande bougie · volatilité haute · stop 1,5 ATR, objectif 1 R | 105 | +0,22 | **2,23** | non | +0,18 (1,0, 31) | non testée |
| 20 | Achat · Grande bougie · volatilité haute + session New York · stop 1,5 ATR, objectif 2 R | 89 | +0,32 | **2,23** | non | +0,15 (0,5, 24) | non testée |
| 21 | Achat · Cassure 20 h · tendance H4 dans le sens + session New York · stop 2,5 ATR, objectif 3 R | 173 | +0,22 | **2,19** | non | +0,18 (1,3, 81) | non testée |
| 22 | Achat · Grande bougie · dans le sens de la moyenne 200 j + volatilité haute · stop 1,5 ATR, objectif 1 R | 79 | +0,24 | **2,19** | non | +0,18 (1,0, 31) | non testée |
| 23 | Achat · Grande bougie · tendance H4 dans le sens + volatilité haute · stop 1,5 ATR, objectif 1 R | 79 | +0,24 | **2,19** | non | +0,25 (1,3, 26) | non testée |
| 24 | Achat · Grande bougie · tendance H4 dans le sens + volatilité haute · stop 1,5 ATR, objectif 3 R | 69 | +0,42 | **2,15** | non | +0,55 (1,6, 26) | non testée |
| 25 | Achat · Grande bougie · dans le sens de la moyenne 200 j + volatilité haute · stop 1,0 ATR, objectif 3 R | 75 | +0,45 | **2,11** | non | +0,38 (1,2, 32) | non testée |

## 3. Vue d'ensemble par famille (période de recherche, part des stratégies à moyenne positive)

| Déclencheur | Achats | Ventes |
|---|---|---|
| Cassure 20 h | 36 % (290) | 35 % (209) |
| Repli RSI 2 | 38 % (369) | 9 % (306) |
| Grande bougie | 68 % (259) | 19 % (156) |
| Croisement moyenne 20 h | 54 % (324) | 9 % (284) |

## Verdict

Aucune stratégie ne dépasse le niveau du hasard ET ne tient en validation : en imbriquant ces indicateurs, on ne trouve rien qui ne s'explique pas par la chance. **Pas de stratégie rentable démontrée.**

Mesure du passé, pas une promesse.
