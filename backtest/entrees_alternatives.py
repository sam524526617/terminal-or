#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MÊMES FILTRES (RÉGIME / TENDANCE / FONDAMENTAL), AUTRES ENTRÉES
================================================================

Le test fonda + cassure + FVG a montré que les filtres coupent les mauvais trades, mais que l'entrée « retour au milieu
du FVG, stop serré » perd (25-33 % de gagnants pour un objectif de 2 R). On garde donc les filtres et on change
l'entrée. Quatre entrées fixées AVANT de regarder les résultats (déclencheur commun : clôture H1 au-delà du plus
haut/bas des 20 heures précédentes) :

  1. À LA CASSURE, stop structure : achat au marché à l'ouverture suivante ; stop sous le plus bas des 10 dernières
     heures − 0,25 ATR(14).
  2. FVG, stop structure : ordre limite au milieu du FVG laissé par la cassure (12 h de validité) ; même stop structure.
  3. CASSURE PUIS RETEST : ordre limite au niveau cassé (le plus haut des 20 h), 12 h de validité ; stop structure.
  4. À LA CASSURE, stop 2 ATR : achat au marché, stop à 2 ATR(14) H1.

Commun : objectif 2 R, 48 h maximum, achat au prix ASK et vente au prix BID, stop compté si stop et objectif tombent
dans la même bougie, une position à la fois. Filtres : aucun ; tendance (au-dessus de la moyenne 200 j + pente H4) ;
tendance + fondamental ; régime + tendance + fondamental. Vente = miroir exact.

Période étudiée : 2022 → aujourd'hui ; 2008-2021 en contrôle (les règles n'ont jamais vu aucune de ces années).
Lancement : python backtest/entrees_alternatives.py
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

ATTENTE, MAXB, TP = 12, 48, 2.0
ENTREES = {1: "À la cassure · stop structure", 2: "FVG · stop structure", 3: "Cassure puis retest · stop structure",
           4: "À la cassure · stop 2 ATR"}


@njit(cache=True)
def simuler(sig, mode, OA, HA, LA, CA, OB, HB, LB, CB, A, SL, SH, DHI, DLO, sens):
    n = len(OB)
    t_out = np.empty(n, np.int64)
    r_out = np.empty(n)
    m, occupe = 0, -1
    for i in range(3, n - 2):
        if i <= occupe or not sig[i] or not (A[i] > 0):
            continue
        # niveau d'entrée
        limite = np.nan
        if mode == 2:
            ok = False
            for j in (i, i - 1):
                if sens > 0 and LB[j] > HB[j - 2]:
                    limite, ok = (HB[j - 2] + LB[j]) / 2, True
                    break
                if sens < 0 and HB[j] < LB[j - 2]:
                    limite, ok = (HB[j] + LB[j - 2]) / 2, True
                    break
            if not ok:
                continue
        elif mode == 3:
            limite = DHI[i] if sens > 0 else DLO[i]
            if not np.isfinite(limite):
                continue
        # remplissage
        k_fill, prix = -1, 0.0
        if mode == 1 or mode == 4:
            k_fill = i + 1
            prix = OA[k_fill] if sens > 0 else OB[k_fill]
        else:
            fin_att = min(i + ATTENTE, n - 2)
            for k in range(i + 1, fin_att + 1):
                if sens > 0 and LA[k] <= limite:
                    k_fill, prix = k, min(OA[k], limite)
                    break
                if sens < 0 and HB[k] >= limite:
                    k_fill, prix = k, max(OB[k], limite)
                    break
            if k_fill < 0:
                occupe = fin_att
                continue
        # stop
        if mode == 4:
            stop = prix - sens * 2 * A[i]
        else:
            stop = SL[i] - 0.25 * A[i] if sens > 0 else SH[i] + 0.25 * A[i]
        r = (prix - stop) if sens > 0 else (stop - prix)
        if not np.isfinite(r) or r <= 0.05 * A[i]:
            occupe = k_fill
            continue
        cible = prix + sens * TP * r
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sortie", default="resultats_derive")
    a = ap.parse_args()
    from derive_nuit_ask import charger_les_deux
    import fondamental as FD
    bid, ask = charger_les_deux("2007-01-01")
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
    SL = bid["low"].rolling(10).min().to_numpy()
    SH = bid["high"].rolling(10).max().to_numpy()
    DHI = bid["high"].rolling(20).max().shift(1).to_numpy()
    DLO = bid["low"].rolling(20).min().shift(1).to_numpy()
    fx = RC.fx

    F_ = "fondamental dans le sens"
    filtres = {"aucun filtre": [], "tendance": ["tendance"], "tendance + fonda": ["tendance", F_],
               "régime + tendance + fonda": ["régime dans le sens", "tendance", F_]}

    def masque(s, couches):
        i = 0 if s > 0 else 1
        m = decl["Cassure 20 h"][i].copy()
        for c in couches:
            if c == "tendance":
                m &= filt["dans le sens de la moyenne 200 j"][i] & filt["tendance H4 dans le sens"][i]
            else:
                m &= filt[c][i]
        return m

    def bilan(ti, r, d0, d1):
        t = T[ti]
        x = r[(t >= pd.Timestamp(d0, tz="UTC")) & (t < pd.Timestamp(d1, tz="UTC"))]
        fin = min(pd.Timestamp(d1, tz="UTC"), T[-1])
        nm = max((fin - pd.Timestamp(d0, tz="UTC")).days / 30.44, 1)
        st = RC.stat(x)
        st["rpm"] = x.sum() / nm if len(x) else 0.0
        return st

    L = ["# Mêmes filtres, autres entrées (or, H1)", "",
         f"Bougies 1 heure BID et ASK jusqu'au {T[-1]:%d/%m/%Y}. Déclencheur commun : clôture H1 au-delà du plus haut/bas des 20 h. "
         "Objectif 2 R, 48 h maximum, achat au prix ASK / vente au prix BID. Règles fixées avant de regarder. "
         "**Période étudiée : 2022 → 2026** ; 2008-2021 en contrôle. R par mois = total ÷ nombre de mois (mois sans trade compris).", ""]
    candidats = []
    for s, lib in ((1, "ACHATS"), (-1, "VENTES")):
        L += [f"## {lib}", "",
              "| Entrée | Filtres | 2022-26 : trades | Gagnants | R par trade | t | **R par mois** | 2026 : R par mois | Contrôle 2008-21 : R par trade (trades) |",
              "|---|---|---|---|---|---|---|---|---|"]
        for mode, nom in ENTREES.items():
            for fn, couches in filtres.items():
                ti, r = simuler(masque(s, couches), mode, OA, HA, LA, CA, OB, HB, LB, CB, A, SL, SH, DHI, DLO, s)
                a22, a26, a08 = bilan(ti, r, "2022", "2100"), bilan(ti, r, "2026", "2100"), bilan(ti, r, "2008", "2022")
                L.append(f"| {nom} | {fn} | {a22['n']} | {fx(a22.get('gagn'), 0, False, ' %')} | {fx(a22['moy'])} | {fx(a22['t'], 1, False)} | "
                         f"**{fx(a22['rpm'], 2, u=' R')}** | {fx(a26['rpm'], 2, u=' R')} ({a26['n']}) | {fx(a08['moy'])} ({a08['n']}) |")
                candidats.append((lib, nom, fn, a22, a26, a08))
        L.append("")
    L += ["## Verdict", ""]
    bons = [c for c in candidats if c[3]["n"] >= 40 and c[3]["moy"] > 0 and c[3]["t"] > 2 and c[4]["rpm"] > 0 and c[5]["moy"] > 0]
    moyens = [c for c in candidats if c[3]["n"] >= 40 and c[3]["moy"] > 0 and c[3]["t"] > 1 and c not in bons]
    L.append(f"{len(candidats)} combinaisons testées : avec autant d'essais, 1 ou 2 peuvent dépasser t = 2 par pur hasard.")
    L.append("")
    if bons:
        L.append("Passent les trois conditions (nette sur 2022-2026 avec t > 2, positive en 2026, positive aussi sur 2008-2021) :")
        for lib, nom, fn, a22, a26, a08 in bons:
            L.append(f"- **{lib.lower()} · {nom} · {fn}** : {fx(a22['rpm'], 2, u=' R')} par mois sur 2022-2026 "
                     f"({a22['n']} trades, {fx(a22['moy'])} R par trade, t {fx(a22['t'], 1, False)}), 2026 {fx(a26['rpm'], 2, u=' R')} par mois, "
                     f"contrôle 2008-2021 {fx(a08['moy'])} R par trade.")
        L += ["", "Candidat(s) sérieux, pas une certitude : à suivre en direct, petit, avant d'y engager du risque."]
    else:
        L.append("Aucune combinaison ne passe les trois conditions : **pas de stratégie rentable démontrée** en changeant l'entrée.")
        if moyens:
            L.append("")
            L.append("Positives mais pas assez nettes (t entre 1 et 2, ou pas tenues en 2026 ou sur 2008-2021) :")
            for lib, nom, fn, a22, a26, a08 in moyens:
                L.append(f"- {lib.lower()} · {nom} · {fn} : {fx(a22['rpm'], 2, u=' R')} par mois (t {fx(a22['t'], 1, False)}), "
                         f"2026 {fx(a26['rpm'], 2, u=' R')}, contrôle {fx(a08['moy'])} R par trade.")
    L += ["", "Mesure du passé, pas une promesse."]
    txt = "\n".join(L)
    Path(a.sortie).mkdir(exist_ok=True)
    (Path(a.sortie) / "entrees_alternatives.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    sys.exit(main())
