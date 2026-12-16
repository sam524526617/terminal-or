#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FONDAMENTAL + CASSURE + FVG + RÉGIME / TENDANCE (hypothèse de Samuel, règles fixées avant tout résultat)
=======================================================================================================

Règle (achat ; la vente est le miroir exact) :
  1. CASSURE : une bougie 1 h clôture au-dessus du plus haut des 20 heures précédentes.
  2. FVG : ce mouvement laisse un écart de juste valeur haussier sur H1 (le bas de la bougie j est au-dessus du haut de
     la bougie j−2, pour j = la bougie de cassure ou celle d'avant). Zone FVG = [haut j−2 ; bas j].
  3. ENTRÉE : ordre limite au milieu du FVG (50 %), valable 12 heures ; annulé si une bougie clôture sous la zone avant.
  4. STOP sous le bas du FVG − 0,5 ATR(14) H1 ; OBJECTIF 2 R (variante 3 R) ; sortie forcée après 24 h.
  5. FILTRES, ajoutés couche par couche : régime du terminal dans le sens (tendance haussière pour un achat) ;
     tendance (or au-dessus de sa moyenne 200 jours ET pente de la moyenne 50 H4 qui monte) ; fondamental du terminal
     dans le sens (composite ≥ +10 pour un achat).

Exécution réaliste : achat au prix ASK, vente au prix BID ; si le stop et l'objectif tombent dans la même bougie, on
compte le stop ; une seule position à la fois. Comme les règles ont été fixées avant de regarder, toutes les années
(2008-2026) sont un test honnête ; on les montre séparément pour voir la dépendance au régime de l'or.

Lancement : python backtest/fonda_cassure_fvg.py
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import recherche_combinee as RC  # noqa: E402

ATTENTE, MAXB, MARGE = 12, 24, 0.5


@njit(cache=True)
def simuler(sig, OA, HA, LA, CA, OB, HB, LB, CB, A, tp, sens):
    n = len(OB)
    t_out = np.empty(n, np.int64)
    r_out = np.empty(n)
    m = 0
    occupe = -1
    for i in range(3, n - 2):
        if i <= occupe or not sig[i] or not (A[i] > 0):
            continue
        bot, top, ok = 0.0, 0.0, False
        for j in (i, i - 1):
            if sens > 0 and LB[j] > HB[j - 2]:
                bot, top, ok = HB[j - 2], LB[j], True
                break
            if sens < 0 and HB[j] < LB[j - 2]:
                bot, top, ok = HB[j], LB[j - 2], True
                break
        if not ok:
            continue
        entree = (bot + top) / 2
        stop = bot - MARGE * A[i] if sens > 0 else top + MARGE * A[i]
        # attente du remplissage
        k_fill, prix = -1, 0.0
        fin_att = min(i + ATTENTE, n - 2)
        for k in range(i + 1, fin_att + 1):
            if k > i + 1 and ((sens > 0 and CB[k - 1] < bot) or (sens < 0 and CB[k - 1] > top)):
                break
            if sens > 0 and LA[k] <= entree:
                k_fill, prix = k, min(OA[k], entree)
                break
            if sens < 0 and HB[k] >= entree:
                k_fill, prix = k, max(OB[k], entree)
                break
        if k_fill < 0:
            occupe = fin_att
            continue
        r = (prix - stop) if sens > 0 else (stop - prix)
        if r <= 0:
            occupe = k_fill
            continue
        cible = prix + sens * tp * r
        sortie, jx = np.nan, min(k_fill + MAXB, n - 1)
        for j in range(k_fill, jx + 1):
            if sens > 0:
                if j > k_fill and OB[j] <= stop:
                    sortie, jx = OB[j], j
                    break
                if LB[j] <= stop:
                    sortie, jx = stop, j
                    break
                if j > k_fill and HB[j] >= cible:
                    sortie, jx = max(OB[j], cible), j
                    break
            else:
                if j > k_fill and OA[j] >= stop:
                    sortie, jx = OA[j], j
                    break
                if HA[j] >= stop:
                    sortie, jx = stop, j
                    break
                if j > k_fill and LA[j] <= cible:
                    sortie, jx = min(OA[j], cible), j
                    break
        if np.isnan(sortie):
            sortie = CB[jx] if sens > 0 else CA[jx]
        t_out[m] = k_fill
        r_out[m] = sens * (sortie - prix) / r
        m += 1
        occupe = jx
    return t_out[:m], r_out[:m]


PERIODES = [("2008-2012", "2008", "2013"), ("2013-2015 (or en baisse)", "2013", "2016"), ("2016-2021", "2016", "2022"),
            ("2022", "2022", "2023"), ("2023", "2023", "2024"), ("2024", "2024", "2025"), ("2025", "2025", "2026"),
            ("2026 (or en baisse)", "2026", "2100")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sortie", default="resultats_derive")
    ap.add_argument("--depuis", default="2008")
    a = ap.parse_args()
    D0 = a.depuis
    periodes = [p for p in PERIODES if p[2] == "2100" or int(p[2]) > int(D0)]
    from derive_nuit_ask import charger_les_deux
    import fondamental as FD
    bid, ask = charger_les_deux("2007-01-01" if int(D0) < 2021 else f"{int(D0) - 2}-01-01")
    D, y, f = FD.charger("2006-06-01", periode="max")
    y.setdefault("or", D["close"])
    if len(f) < 4:
        raise SystemExit(f"Fondamental incomplet (FRED {len(f)} séries) : test arrêté plutôt que faussé.")
    compo = FD.composite_quotidien(y, f)
    T = bid.index
    decl, filt, A = RC.briques(bid, compo)
    arr = lambda df: [df[x].to_numpy(float) for x in ("open", "high", "low", "close")]
    OA, HA, LA, CA = arr(ask)
    OB, HB, LB, CB = arr(bid)
    fx = RC.fx

    def masque(s, couches):
        i = 0 if s > 0 else 1
        m = decl["Cassure 20 h"][i].copy()
        for c in couches:
            if c == "tendance":
                m &= filt["dans le sens de la moyenne 200 j"][i] & filt["tendance H4 dans le sens"][i]
            else:
                m &= filt[c][i]
        return m

    R_ = "régime dans le sens"
    F_ = "fondamental dans le sens"
    variantes = [("Cassure + FVG (sans filtre)", [], 2.0), ("+ régime", [R_], 2.0), ("+ régime + fonda", [R_, F_], 2.0),
                 ("+ tendance", ["tendance"], 2.0), ("+ tendance + fonda", ["tendance", F_], 2.0),
                 ("+ régime + tendance + fonda (tout)", [R_, "tendance", F_], 2.0),
                 ("Tout, objectif 3 R", [R_, "tendance", F_], 3.0), ("+ tendance + fonda, objectif 3 R", ["tendance", F_], 3.0)]
    L = ["# Fondamental + cassure + FVG + régime / tendance", "",
         f"Bougies 1 heure BID et ASK de {T[0]:%m/%Y} à {T[-1]:%m/%Y}. Achat au prix ASK, vente au prix BID. Entrée limite au milieu du FVG "
         "laissé par une cassure du plus haut/bas de 20 h, stop sous le FVG − 0,5 ATR, objectif 2 R (ou 3 R), 24 h maximum. "
         f"Période étudiée : **{D0} → {T[-1]:%m/%Y}**. Règles fixées avant de regarder : toute la période est un test. R par mois = total ÷ nombre de mois de la période "
         "(mois sans trade compris).", ""]
    resume = []
    for s, lib_s in ((1, "ACHATS"), (-1, "VENTES")):
        L += [f"## {lib_s}", "", f"| Variante | Trades {D0}-2026 | Gagnants | R par trade | t | **R par mois** | 2022-2026 : R par mois | "
              "2026 : R par mois |", "|---|---|---|---|---|---|---|---|"]
        detail = {}
        for nom, couches, tp in variantes:
            ti, r = simuler(masque(s, couches), OA, HA, LA, CA, OB, HB, LB, CB, A, tp, s)
            ser = pd.Series(r, index=T[ti])
            detail[nom] = ser

            def rpm(d0, d1):
                x = ser[(ser.index >= pd.Timestamp(d0, tz="UTC")) & (ser.index < pd.Timestamp(d1, tz="UTC"))]
                fin = min(pd.Timestamp(d1, tz="UTC"), T[-1])
                nm = max((fin - max(pd.Timestamp(d0, tz="UTC"), T[0])).days / 30.44, 1)
                return x.sum() / nm, len(x)
            st = RC.stat(r[T[ti] >= pd.Timestamp(f"{D0}-01-01", tz="UTC")])
            tot, _ = rpm(D0, "2100")
            r22, n22 = rpm("2022", "2100")
            r26, n26 = rpm("2026", "2100")
            L.append(f"| {nom} | {st['n']} | {fx(st.get('gagn'), 0, False, ' %')} | {fx(st['moy'])} | {fx(st['t'], 1, False)} | "
                     f"**{fx(tot, 2, u=' R')}** | {fx(r22, 2, u=' R')} ({n22}) | {fx(r26, 2, u=' R')} ({n26}) |")
            resume.append((lib_s, nom, st, tot, r22, r26))
        L += ["", f"### {lib_s.capitalize()} : R par mois selon la période", "",
              "| Variante | " + " | ".join(p[0] for p in periodes) + " |", "|---|" + "---|" * len(periodes)]
        for nom, ser in detail.items():
            cel = []
            for _n, d0, d1 in periodes:
                x = ser[(ser.index >= pd.Timestamp(d0, tz="UTC")) & (ser.index < pd.Timestamp(d1, tz="UTC"))]
                fin = min(pd.Timestamp(d1, tz="UTC"), T[-1])
                nm = max((fin - pd.Timestamp(d0, tz="UTC")).days / 30.44, 1)
                cel.append(f"{fx(x.sum() / nm, 1, u='')} ({len(x)})")
            L.append(f"| {nom} | " + " | ".join(cel) + " |")
        L.append("")
    L += ["(Entre parenthèses : nombre de trades.)", "", "## Verdict", ""]
    bons = [x for x in resume if x[2]["n"] >= 40 and x[2]["moy"] > 0 and x[2]["t"] > 2 and x[5] > 0]
    if bons:
        for lib_s, nom, st, tot, r22, r26 in bons:
            L.append(f"- {lib_s.lower()} · {nom} : {fx(st['moy'])} R par trade sur {st['n']} trades (t {fx(st['t'], 1, False)}), "
                     f"{fx(tot, 2, u=' R')} par mois depuis {D0}, et encore positive en 2026.")
        L += ["", "Ces variantes gagnent sur l'ensemble de l'histoire ET en 2026, année de baisse : candidates sérieuses, à suivre en direct, petit."]
    else:
        L.append(f"Aucune variante ne gagne à la fois sur l'ensemble {D0}-2026 de façon nette (t > 2) et en 2026 : "
                 "**pas de stratégie rentable démontrée** avec cette combinaison.")
    L += ["", "Mesure du passé, pas une promesse."]
    txt = "\n".join(L)
    Path(a.sortie).mkdir(exist_ok=True)
    (Path(a.sortie) / "fonda_cassure_fvg.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    sys.exit(main())
