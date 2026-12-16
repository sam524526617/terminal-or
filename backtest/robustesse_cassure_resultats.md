# Robustesse de « achat à la cassure + tendance »

Bougies 1 heure BID et ASK jusqu'au 30/11/2026. Achat au prix ASK au marché après la clôture de cassure, sortie au prix BID. Période étudiée 2022 → 2026, contrôle 2008-2021. R par mois = total ÷ nombre de mois.

## A · stop 2 ATR · tendance

| Épreuve | Résultat |
|---|---|
| Réglage de base, 2022-2026 | **+1,20 R par mois** (378 trades, +0,19 R par trade, t 2,5) |
| 81 réglages voisins gagnants sur 2022-2026 | **81 sur 81** (médiane +0,95 R par mois, du pire +0,08 R au meilleur +1,97 R) |
| … gagnants en 2026 | 77 sur 81 |
| … gagnants sur 2008-2021 (contrôle) | 67 sur 81 (médiane +0,11 R par mois) |
| Coûts doublés, 2022-2026 | +1,00 R par mois |
| Témoin au hasard (même tendance, heure tirée au sort) | médiane +1,23 R par mois ; la cassure fait mieux que **46 %** des tirages |

| Année | 2007 | 2008 | 2009 | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R par mois | +1,0 | +0,4 | +1,0 | +0,5 | +0,8 | −1,3 | −0,1 | −1,2 | −0,3 | −0,1 | +1,8 | −0,3 | −0,8 | +1,2 | −1,3 | −0,0 | +0,2 | +1,2 | +3,2 | +1,4 |
| Trades | 49 | 64 | 89 | 94 | 96 | 43 | 5 | 27 | 7 | 65 | 48 | 40 | 100 | 100 | 30 | 46 | 75 | 99 | 122 | 36 |

## B · stop structure · tendance

| Épreuve | Résultat |
|---|---|
| Réglage de base, 2022-2026 | **+0,85 R par mois** (279 trades, +0,18 R par trade, t 2,5) |
| 81 réglages voisins gagnants sur 2022-2026 | **81 sur 81** (médiane +0,87 R par mois, du pire +0,51 R au meilleur +1,62 R) |
| … gagnants en 2026 | 80 sur 81 |
| … gagnants sur 2008-2021 (contrôle) | 63 sur 81 (médiane +0,13 R par mois) |
| Coûts doublés, 2022-2026 | +0,77 R par mois |
| Témoin au hasard (même tendance, heure tirée au sort) | médiane +0,84 R par mois ; la cassure fait mieux que **53 %** des tirages |

| Année | 2007 | 2008 | 2009 | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R par mois | +1,1 | +0,5 | +1,1 | +0,9 | +0,3 | −0,9 | −0,2 | −0,6 | −0,3 | +0,4 | +0,6 | +0,0 | +1,0 | +0,8 | −0,6 | +0,0 | +0,4 | +1,0 | +2,4 | +0,3 |
| Trades | 31 | 45 | 69 | 75 | 71 | 35 | 4 | 21 | 5 | 47 | 36 | 25 | 70 | 77 | 24 | 34 | 57 | 74 | 86 | 28 |

## C · stop structure · tendance + fonda

| Épreuve | Résultat |
|---|---|
| Réglage de base, 2022-2026 | **+0,55 R par mois** (127 trades, +0,25 R par trade, t 2,4) |
| 81 réglages voisins gagnants sur 2022-2026 | **81 sur 81** (médiane +0,49 R par mois, du pire +0,17 R au meilleur +1,00 R) |
| … gagnants en 2026 | 50 sur 81 |
| … gagnants sur 2008-2021 (contrôle) | 74 sur 81 (médiane +0,17 R par mois) |
| Coûts doublés, 2022-2026 | +0,51 R par mois |
| Témoin au hasard (même tendance, heure tirée au sort) | médiane +0,38 R par mois ; la cassure fait mieux que **76 %** des tirages |

| Année | 2007 | 2008 | 2009 | 2010 | 2011 | 2012 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R par mois | +0,8 | +0,4 | +1,3 | +0,3 | +1,1 | −0,7 | −0,3 | −0,2 | −0,0 | +0,2 | +0,3 | +0,5 | +0,1 | +0,0 | +0,2 | +0,5 | +0,2 | +1,6 | +0,1 |
| Trades | 24 | 31 | 49 | 35 | 41 | 24 | 10 | 3 | 27 | 13 | 7 | 42 | 55 | 10 | 5 | 30 | 31 | 51 | 10 |

## Verdict

| Candidate | Voisins (≥ 80 %) | 2026 (≥ 60 %) | 2008-2021 (≥ 60 %) | Coûts doublés | Bat le hasard (≥ 95 %) |
|---|---|---|---|---|---|
| A · stop 2 ATR · tendance | oui | oui | oui | oui | **non** |
| B · stop structure · tendance | oui | oui | oui | oui | **non** |
| C · stop structure · tendance + fonda | oui | oui | oui | oui | **non** |

Presque toutes les épreuves réussies pour : A · stop 2 ATR · tendance, B · stop structure · tendance, C · stop structure · tendance + fonda. Piste sérieuse, pas encore démontrée.

Mesure du passé, pas une promesse.
