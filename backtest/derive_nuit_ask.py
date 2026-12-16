#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DÉRIVE DE NUIT : L'AVANTAGE SURVIT-IL AU VRAI PRIX D'ACHAT ?
=============================================================

Le test de robustesse a montré que tout le gain vient d'une entrée à 18 h New York pile (réouverture) : à 19 h il
disparaît. Suspicion : à la réouverture, l'écart achat-vente est très large ; les bougies « BID » (prix de vente)
ouvrent alors artificiellement bas, et « acheter » à ce prix est impossible. Ici on refait le calcul en achetant au
vrai prix d'achat (bougies « ASK » Dukascopy) et en revendant au prix de vente (BID). L'écart réel remplace le coût fixe.

Mesures :
  1. l'écart achat-vente médian à l'ouverture de chaque heure (en dollars) ;
  2. la nuit achetée au vrai prix, entrée 18 h, 19 h ou 20 h, sortie 8 h, avec ou sans filtre de tendance,
     sur 2008-2016 et 2017-2026 séparément.

Lancement : python backtest/derive_nuit_ask.py
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import derive_nuit as dn  # noqa: E402
from derive_nuit import NY, atr, f, log  # noqa: E402
from derive_nuit_robuste import COUPURE, appliquer, filtres, mesure  # noqa: E402

COMMISSION = 0.0     # l'écart réel est déjà payé ; on peut ajouter une commission ici


def charger_les_deux(debut):
    bid = dn.charger(debut, Path("backtest/.donnees_h1"))
    dn.URL = dn.URL.replace("BID_", "ASK_")
    ask = dn.charger(debut, Path("backtest/.donnees_h1/ask"))
    commun = bid.index.intersection(ask.index)
    return bid.loc[commun], ask.loc[commun]


def nuit_reelle(bid, ask, h_in, h_out=8):
    loc = bid.index.tz_convert(NY)
    a = atr(bid).shift(1).to_numpy()
    OA, OB, LB = ask["open"].to_numpy(), bid["open"].to_numpy(), bid["low"].to_numpy()
    T = bid.index
    out = []
    for i0 in np.flatnonzero(loc.hour == h_in):
        t0 = loc[i0]
        if t0.weekday() == 4:
            continue
        cible = (t0.normalize() + pd.Timedelta(days=1)).replace(hour=h_out).tz_convert("UTC")
        i1 = T.searchsorted(cible)
        if i1 >= len(T) or i1 - i0 < 3 or i1 - i0 > 20 or not np.isfinite(a[i0]) or a[i0] <= 0:
            continue
        if abs((T[i1] - cible).total_seconds()) > 3600:
            continue
        e, r = OA[i0], 2 * a[i0]                       # achat au prix ASK
        sortie = e - r if (LB[i0:i1] <= e - r).any() else OB[i1]   # revente au prix BID
        out.append({"t": T[i0], "R": (sortie - e - COMMISSION) / r, "ecart": OA[i0] - OB[i0]})
    d = pd.DataFrame(out).set_index("t")
    return d["R"], d["ecart"]


def rapport(bid, ask):
    ecart = (ask["open"] - bid["open"])
    heure = bid.index.tz_convert(NY).hour
    L = ["# Dérive de nuit : l'avantage survit-il au vrai prix d'achat ?", "",
         f"Bougies 1 heure Dukascopy BID et ASK de {bid.index[0]:%m/%Y} à {bid.index[-1]:%m/%Y}. Achat au prix ASK, revente au "
         "prix BID : l'écart réel remplace le coût fixe de 0,40 $. Stop de secours à 2 ATR H1.", "",
         "## 1. Écart achat-vente à l'ouverture de chaque heure (New York)", "",
         "| Heure | 16 h | 17 h | 18 h | 19 h | 20 h | 21 h | 2 h | 8 h | 10 h |", "|---|---|---|---|---|---|---|---|---|---|"]
    for nom, per in (("2008-2016", (None, COUPURE)), ("2017-2026", (COUPURE, None))):
        m = pd.Series(True, index=bid.index)
        if per[0]:
            m &= bid.index >= pd.Timestamp(per[0], tz="UTC")
        if per[1]:
            m &= bid.index < pd.Timestamp(per[1], tz="UTC")
        med = ecart[m.to_numpy()].groupby(heure[m.to_numpy()]).median()
        L.append(f"| Médiane {nom} | " + " | ".join(f(med.get(h), 2, False, " $") for h in (16, 17, 18, 19, 20, 21, 2, 8, 10)) + " |")
    L += ["", "(Le coût fixe utilisé jusqu'ici était 0,40 $ pour l'aller-retour.)", ""]

    filt, _c = filtres(bid)
    L += ["## 2. La nuit achetée au vrai prix", "",
          "| Entrée | Filtre | 2008-2016 : total | Ratio | 2017-2026 : total | Ratio | Années gagnantes | Écart payé (médiane) |",
          "|---|---|---|---|---|---|---|---|"]
    res = {}
    for h in (18, 19, 20):
        r, ec = nuit_reelle(bid, ask, h)
        for col, nom in (("aucun", "aucun"), ("sma200", "or > moy. 200 j"), ("sma50", "or > moy. 50 j montante"), ("mom3m", "or > prix d'il y a 3 mois")):
            x = appliquer(r, filt, col)
            a, b, t = mesure(x, "2000-01-01", COUPURE), mesure(x, COUPURE, "2100-01-01"), mesure(x)
            res[(h, col)] = (a, b)
            L.append(f"| {h} h | {nom} | {f(a['tot'], 1, u=' R')} | {f(a['ratio'], 2, False)} | **{f(b['tot'], 1, u=' R')}** | "
                     f"{f(b['ratio'], 2, False)} | {t['an_pos']}/{t['an_n']} | {f(ec.median(), 2, False, ' $')} |")
    L.append("")

    g18 = [res[(18, c)][1]["tot"] for c in ("aucun", "sma200", "sma50", "mom3m")]
    g19 = [res[(19, c)][1]["tot"] for c in ("aucun", "sma200", "sma50", "mom3m")]
    L += ["## Verdict", ""]
    if max(g18) <= 0:
        L.append("Au vrai prix d'achat, la dérive de nuit ne gagne plus : son avance venait de l'écart de prix de la "
                 "réouverture, qu'on ne peut pas capturer en vrai. **Ce n'est pas une stratégie à jouer.**")
    elif max(g19) <= 0:
        L.append("Au vrai prix, l'entrée de 18 h reste gagnante mais tout se joue dans la première heure, au moment où l'écart "
                 "est le plus large et le plus variable : chez un courtier ordinaire, le gain risque d'être mangé. Stratégie fragile.")
    else:
        L.append("L'avantage survit au vrai prix d'achat et ne dépend pas d'une seule heure : c'est un candidat sérieux, à suivre "
                 "en direct, petit, avant d'y engager du risque.")
    L += ["", "Mesure du passé, pas une promesse. Les prix ASK de Dukascopy ne sont pas ceux de ton courtier : "
          "regarde l'écart réel chez lui à 18 h New York (minuit à Paris)."]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--debut", default="2008-01-01")
    ap.add_argument("--sortie", default="resultats_derive")
    a = ap.parse_args()
    bid, ask = charger_les_deux(a.debut)
    txt = rapport(bid, ask)
    Path(a.sortie).mkdir(exist_ok=True)
    (Path(a.sortie) / "derive_nuit_ask.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    sys.exit(main())
