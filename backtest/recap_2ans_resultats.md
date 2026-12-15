# Récap de tous les backtests — 24 derniers mois (12/2024 → 11/2026)

Même fenêtre, mêmes mesures, même risque pour toutes : **2 % du compte par trade** (1 R = la distance au stop, donc +1 R = +2 %). Rendement mensuel non composé ; un mois sans trade compte 0 %. Les règles des stratégies n'ont pas changé : seule la fenêtre de lecture est réduite aux 2 dernières années.

Données 1 minute (plan, MTF, dérive de nuit, range asiatique) disponibles sur **100 %** des jours ouvrés de la fenêtre.

**Le régime de ces 2 ans** : l'or est passé de 2 650 $ à 3 627 $ (**+37 %**). Une stratégie acheteuse ou suiveuse de tendance est avantagée par ce décor.

## Classement (du meilleur au moins bon, au rendement mensuel moyen)

| # | Stratégie | Famille | Trades (par mois) | Gagnants | Gain moyen | Total | PF | Mois moyen | Mois gagnants | Pire mois | Pire baisse | An 1 | An 2 | Total coûts ×2 | Fiabilité |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Dérive de nuit · tous les jours | Recherche | 515 (21,5) | 52 % | +0,13 R | +67,3 R | 1,32 | **+5,60 %** | 58 % | -15,4 % | -28,2 % | +44,6 R | +22,6 R | +58,7 R | correcte |
| 2 | Dérive de nuit · au-dessus EMA 50 D | Recherche | 347 (14,5) | 53 % | +0,18 R | +61,6 R | 1,46 | **+5,13 %** | 54 % | -18,4 % | -31,8 % | +40,6 R | +21,0 R | +55,3 R | correcte |
| 3 | Cassure range Asie · objectif 1 R | Recherche | 349 (14,5) | 55 % | +0,07 R | +24,9 R | 1,24 | **+2,08 %** | 58 % | -9,3 % | -33,3 % | +9,9 R | +15,1 R | +20,0 R | correcte |
| 4 | MTF · XAU 3 momentum M15 + H4 | Stratégie MTF | 581 (24,2) | 51 % | +0,04 R | +22,5 R | 1,15 | **+1,88 %** | 62 % | -12,0 % | -22,5 % | +3,4 R | +19,2 R | +16,7 R | correcte |
| 5 | Cassure range Asie · 2 R sens EMA 50 D | Recherche | 198 (8,2) | 56 % | +0,11 R | +21,0 R | 1,36 | **+1,75 %** | 62 % | -5,6 % | -13,9 % | +4,8 R | +16,2 R | +18,2 R | correcte |
| 6 | Cassure range Asie · objectif 2 R | Recherche | 349 (14,5) | 52 % | +0,05 R | +18,3 R | 1,17 | **+1,52 %** | 54 % | -9,5 % | -28,4 % | +3,0 R | +15,3 R | +13,4 R | correcte |
| 7 | Fonda + cassure · seuil 10 · 2 ATR · 3 R | Fondamental / tendance | 14 (0,6) | 71 % | +0,92 R | +12,9 R | 4,60 | **+1,07 %** | 42 % | -2,1 % | -6,1 % | +5,2 R | +7,6 R | +12,1 R | très faible |
| 8 | Tendance Daily · cassure 20 j (achats seuls) | Recherche | 10 (0,4) | 70 % | +1,21 R | +12,1 R | 4,99 | **+1,01 %** | 29 % | -2,0 % | -4,1 % | +9,5 R | +2,6 R | +11,4 R | très faible |
| 9 | Tendance Daily · cassure 20 j (2 sens) | Recherche | 17 (0,7) | 47 % | +0,51 R | +8,7 R | 2,28 | **+0,72 %** | 33 % | -4,1 % | -8,1 % | +6,4 R | +2,2 R | +7,6 R | faible |
| 10 | Tendance Daily · cassure 55 j (2 sens) | Recherche | 11 (0,5) | 45 % | +0,74 R | +8,1 R | 2,67 | **+0,68 %** | 21 % | -4,2 % | -7,9 % | +10,1 R | -2,0 R | +7,4 R | très faible |
| 11 | Suivi de tendance 20 j · sans filtre fonda (Yahoo) | Fondamental / tendance | 16 (0,7) | 50 % | +0,30 R | +4,8 R | 1,80 | **+0,40 %** | 33 % | -2,0 % | -8,5 % | +1,6 R | +3,2 R | +3,9 R | faible |
| 12 | Suivi de tendance 20 j · avec filtre fonda (Yahoo) | Fondamental / tendance | 16 (0,7) | 50 % | +0,29 R | +4,6 R | 1,76 | **+0,38 %** | 33 % | -2,0 % | -8,5 % | +1,4 R | +3,2 R | +3,7 R | faible |
| 13 | Fonda + repli · seuil 10 · 1,5 ATR · 3 R | Fondamental / tendance | 21 (0,9) | 38 % | +0,22 R | +4,6 R | 1,44 | **+0,38 %** | 29 % | -4,1 % | -6,9 % | -0,7 R | +5,3 R | +3,8 R | faible |
| 14 | Suivi de tendance 55 j · sans filtre fonda (Yahoo) | Fondamental / tendance | 11 (0,5) | 45 % | +0,40 R | +4,4 R | 2,02 | **+0,36 %** | 21 % | -2,0 % | -4,3 % | +5,4 R | -1,0 R | +3,7 R | très faible |
| 15 | Suivi de tendance 55 j · avec filtre fonda (Yahoo) | Fondamental / tendance | 11 (0,5) | 45 % | +0,40 R | +4,4 R | 2,02 | **+0,36 %** | 21 % | -2,0 % | -4,3 % | +5,4 R | -1,0 R | +3,7 R | très faible |
| 16 | Fonda + repli · seuil 10 · 2 ATR · 2 R | Fondamental / tendance | 19 (0,8) | 42 % | +0,22 R | +4,2 R | 1,59 | **+0,35 %** | 29 % | -2,7 % | -4,8 % | +1,5 R | +2,7 R | +3,6 R | faible |
| 17 | Fonda + repli · seuil 20 · 2 ATR · 2 R | Fondamental / tendance | 13 (0,5) | 46 % | +0,29 R | +3,8 R | 1,81 | **+0,32 %** | 25 % | -2,1 % | -4,2 % | +4,0 R | -0,1 R | +3,3 R | très faible |
| 18 | Fonda + cassure · seuil 20 · 2 ATR · 3 R | Fondamental / tendance | 11 (0,5) | 55 % | +0,25 R | +2,7 R | 1,54 | **+0,23 %** | 25 % | -2,1 % | -6,1 % | +4,4 R | -1,6 R | +2,2 R | très faible |
| 19 | Repli RSI(2) · 2 sens | Recherche | 16 (0,7) | 88 % | +0,13 R | +2,1 R | 2,54 | **+0,18 %** | 50 % | -1,9 % | -2,0 % | +2,2 R | -0,1 R | +2,0 R | faible |
| 20 | Repli RSI(2) · achats seuls | Recherche | 13 (0,5) | 92 % | +0,15 R | +2,0 R | 2,97 | **+0,17 %** | 46 % | -1,9 % | -2,0 % | +2,2 R | -0,2 R | +1,9 R | très faible |
| 21 | Plan · note A seulement | Plan de Samuel | 17 (0,7) | 35 % | -0,09 R | -1,5 R | 0,86 | **-0,13 %** | 17 % | -4,0 % | -11,8 % | -0,7 R | -0,8 R | — | faible |
| 22 | Plan · sans condition H1 | Plan de Samuel | 134 (5,6) | 30 % | -0,12 R | -15,7 R | 0,83 | **-1,31 %** | 38 % | -13,7 % | -52,3 % | -14,6 R | -1,0 R | — | correcte |
| 23 | Plan complet (entrée au 50 % du FVG) | Plan de Samuel | 87 (3,6) | 25 % | -0,23 R | -20,1 R | 0,69 | **-1,68 %** | 25 % | -10,0 % | -48,6 % | -11,9 R | -8,2 R | — | correcte |
| 24 | Plan · sans filtre fondamental | Plan de Samuel | 87 (3,6) | 25 % | -0,23 R | -20,1 R | 0,69 | **-1,68 %** | 25 % | -10,0 % | -48,6 % | -11,9 R | -8,2 R | — | correcte |
| 25 | Plan · entrée au bord du FVG | Plan de Samuel | 103 (4,3) | 25 % | -0,25 R | -25,4 R | 0,67 | **-2,11 %** | 21 % | -12,0 % | -55,1 % | -7,4 R | -17,9 R | — | correcte |
| 26 | Plan · sans filtre de tendance | Plan de Samuel | 349 (14,5) | 30 % | -0,12 R | -42,9 R | 0,82 | **-3,58 %** | 38 % | -22,5 % | -95,2 % | -35,3 R | -7,7 R | — | correcte |

## Meilleure sur 2 ans : **Dérive de nuit · tous les jours** (Recherche)

- 515 trades (21,5 par mois, au plus 23 dans un mois — plafond 20).
- Mois moyen **+5,60 %**, 58 % de mois gagnants, pire mois -15,4 %, meilleur +29,2 %.
- Pire baisse -28,2 % du compte ; an 1 +44,6 R, an 2 +22,6 R.
- Avec des coûts doublés : +58,7 R au lieu de +67,3 R.
- Objectif 3 %/mois : **ATTEINT**.

Meilleure qui gagne **les deux années**, avec au moins 30 trades et encore positive à coûts doublés : **Dérive de nuit · tous les jours** (Recherche) — mois moyen +5,60 %, 515 trades.

## À lire avant de conclure

- Choisir la meilleure parmi ~25 sur la même fenêtre, c'est la choisir **après coup** : une partie de son avance est de la chance. Plus il y a de trades, moins c'est le cas (colonne Fiabilité).
- « Ça marche par régime » n'est utile que si on sait reconnaître le régime **en direct**. Les colonnes An 1 / An 2 montrent si la stratégie a gagné tout au long de la fenêtre ou seulement à un moment.
- Mesure du passé, pas une promesse.

