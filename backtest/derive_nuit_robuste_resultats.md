# Dérive de nuit : peut-on en faire une stratégie solide ?

Bougies 1 heure Dukascopy de 01/2008 à 11/2026. Stop de secours à 2 ATR H1, coût 0,40 $ par aller-retour. 1 R = la perte si le stop est touché. **Choix sur 2008-2016, jugement sur 2017-2026** (années que le choix n'a pas vues). Les filtres sont fixés à l'avance et utilisent la clôture de la veille.

## 1. Choix sur 2008-2016

| Variante | Trades | Total | Par an | Pire baisse | Total ÷ pire baisse | Années gagnantes |
|---|---|---|---|---|---|---|
| Nuit, aucun filtre | 2297 | +90,5 R | +10,1 R | −79,0 R | **1,15** | 7/9 |
| Nuit, or > moyenne 200 j | 1176 | +98,3 R | +12,1 R | −20,3 R | **4,85** | 5/9 |
| Nuit, or > moyenne 50 j montante | 850 | +70,7 R | +8,3 R | −13,5 R | **5,25** | 7/9 |
| Nuit, or > prix d'il y a 3 mois | 1145 | +76,5 R | +9,0 R | −25,7 R | **2,98** | 6/9 |
| Vente le jour, aucun filtre | 1863 | +55,6 R | +6,2 R | −35,1 R | **1,59** | 6/9 |
| Vente le jour, or < moyenne 200 j | 904 | +27,3 R | +3,0 R | −28,3 R | **0,97** | 5/8 |
| Nuit > moy. 200 j + vente le jour | 3039 | +153,9 R | +17,1 R | −27,0 R | **5,70** | 9/9 |

Variante retenue par le critère fixé à l'avance (total ÷ pire baisse, au moins 300 trades) : **Nuit > moy. 200 j + vente le jour**.

## 2. Jugement sur 2017-2026 (hors échantillon)

| Variante | Trades | Total | Par an | Pire baisse | Total ÷ pire baisse | Années gagnantes |
|---|---|---|---|---|---|---|
| Nuit, aucun filtre | 2547 | +118,2 R | +11,9 R | −41,4 R | **2,85** | 6/10 |
| Nuit, or > moyenne 200 j | 1814 | +91,3 R | +9,7 R | −37,9 R | **2,41** | 5/10 |
| Nuit, or > moyenne 50 j montante | 1283 | +78,3 R | +8,1 R | −25,7 R | **3,05** | 7/10 |
| Nuit, or > prix d'il y a 3 mois | 1675 | +101,5 R | +10,5 R | −26,3 R | **3,86** | 6/10 |
| Vente le jour, aucun filtre | 2033 | −27,1 R | −2,7 R | −62,9 R | **−0,43** | 5/10 |
| Vente le jour, or < moyenne 200 j | 591 | +3,7 R | +0,4 R | −30,1 R | **0,12** | 3/7 |
| ➜ Nuit > moy. 200 j + vente le jour | 3847 | +64,2 R | +6,5 R | −81,6 R | **0,79** | 5/10 |

## 3. Quand l'or baisse (en R)

| Variante | Krach 2008 | Marché baissier 2013-2015 | Baisse 2022 |
|---|---|---|---|
| Nuit, aucun filtre | −4,8 R | −66,0 R | −19,5 R |
| Nuit, or > moyenne 200 j | 0 trade | −11,5 R | −6,2 R |
| Nuit, or > moyenne 50 j montante | −2,5 R | −3,6 R | −3,3 R |
| Nuit, or > prix d'il y a 3 mois | −3,9 R | −8,7 R | −3,4 R |
| Vente le jour, aucun filtre | +37,9 R | +50,6 R | +3,6 R |
| Vente le jour, or < moyenne 200 j | +37,0 R | +17,4 R | +1,5 R |
| Nuit > moy. 200 j + vente le jour | +36,5 R | +39,1 R | −2,6 R |

## 4. Robustesse des horaires (variante de nuit retenue, toute la période, total en R)

| Entrée \ sortie | 7 h | 8 h | 9 h |
|---|---|---|---|
| 18 h | +183 R | +190 R | +204 R |
| 19 h | −10 R | +1 R | +15 R |
| 20 h | −50 R | −41 R | −8 R |

(avec le filtre de la variante retenue ; 5 combinaisons gagnantes sur 9)

## 5. Coût doublé (0,80 $ au lieu de 0,40 $)

Variante retenue, toute la période : +218,1 R avec 0,40 $ → **+37,2 R** avec 0,80 $.

## 6. Combien risquer par trade (variante retenue, intérêts composés)

| Risque par trade | Toute la période : par an | Pire baisse du compte | 2017-2026 : par an | Pire baisse 2017-2026 |
|---|---|---|---|---|
| 0,5 % | +5,3 % | −36 % | +2,7 % | −36 % |
| 1,0 % | +9,7 % | −62 % | +4,3 % | −61 % |
| 2,0 % | +14,9 % | −89 % | +4,0 % | −89 % |

## Verdict

- Choisie sur 2008-2016 : +153,9 R, ratio 5,70.
- Sur 2017-2026 qu'elle n'a pas vus : +64,2 R, ratio 0,79 (sans filtre : +118,2 R).
- Horaires voisins gagnants : 5 sur 9.

La variante choisie sur le passé ne tient pas sur les années qu'elle n'a pas vues : le filtre ne fait pas une stratégie solide.

Mesure du passé, pas une promesse. Les écarts de prix réels à 18 h et les glissements peuvent coûter plus que prévu.
