#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ROBUSTESSE DE « ACHAT À LA CASSURE + TENDANCE »
================================================

Les trois candidates (backtest/entrees_alternatives_resultats.md), toutes à l'ACHAT, au marché dès la clôture H1
au-dessus du plus haut des N heures précédentes, si l'or est au-dessus de sa moyenne 200 jours et que la pente H4 monte :
  A. stop 2 ATR(14) H1, filtre tendance ;
  B. stop structure (plus bas des 10 dernières heures − 0,25 ATR), filtre tendance ;
  C. stop structure, filtre tendance + fondamental.
Objectif 2 R, 48 h maximum, achat au prix ASK, sortie au prix BID.

Épreuves :
  1. réglages voisins : cassure 10 / 20 / 40 h ; stop 1,5 / 2 / 3 ATR (A) ou structure sur 5 / 10 / 20 h (B, C) ;
     objectif 1,5 / 2 / 3 R ; durée maximale 24 / 48 / 96 h → 81 réglages par candidate ;
  2. coûts doublés (0,40 $ de plus par trade, en plus de l'écart réel) ;
  3. TÉMOIN : mêmes filtres, mêmes sorties, même nombre de trades, mais heure d'entrée tirée au sort (300 fois).
     Si la cassure ne bat pas le hasard, c'est le filtre de tendance (acheter quand l'or monte) qui fait tout le travail ;
  4. année par année, de 2008 à 2026.

Lancement : python backtest/robustesse_cassure.py
"""
import argparse
import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import recherche_combinee as RC  # noqa: E402


@njit(cache=True)
def simuler(sig, OA, OB, HB, LB, CB, A, SL, k_atr, tp, maxb, cout):
    """Achat au marché à l'ouverture suivant le signal. k_atr > 0 : stop k_atr × ATR ; sinon stop structure SL − 0,25 ATR."""
    n = len(OB)
    t_out = np.empty(n, np.int64)
    r_out = np.empty(n)
    m, occupe = 0, -1
    for i in range(3, n - 2):
        if i <= occupe or not sig[i] or not (A[i] > 0):
            continue
        k = i + 1
        prix = OA[k]
        stop = prix - k_atr * A[i] if k_atr > 0 else SL[i] - 0.25 * A[i]
        r = prix - stop
        if not np.isfinite(r) or r <= 0.05 * A[i]:
            continue
        cible = prix + tp * r
        sortie, jx = np.nan, min(k + maxb, n - 1)
        for j in range(k, jx + 1):
            if j > k and OB[j] <= stop:
                sortie, jx = OB[j], j
                break
            if LB[j] <= stop:
                sortie, jx = stop, j
                break
            if j > k and HB[j] >= cible:
                sortie, jx = max(OB[j], cible), j
                break
        if np.isnan(sortie):
            sortie = CB[jx]
        t_out[m] = k
        r_out[m] = (sortie - prix - cout) / r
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
    _decl, filt, A = RC.briques(bid, compo)
    OA = ask["open"].to_numpy(float)
    OB, HB, LB, CB = (bid[x].to_numpy(float) for x in ("open", "high", "low", "close"))
    C = bid["close"]
    tend = filt["dans le sens de la moyenne 200 j"][0] & filt["tendance H4 dans le sens"][0]
    fonda = filt["fondamental dans le sens"][0]
    cass = {n: (C > bid["high"].rolling(n).max().shift(1)).to_numpy() for n in (10, 20, 40)}
    SLs = {w: bid["low"].rolling(w).min().to_numpy() for w in (5, 10, 20)}
    fx = RC.fx
    t22, t26 = pd.Timestamp("2022-01-01", tz="UTC"), pd.Timestamp("2026-01-01", tz="UTC")
    t08 = pd.Timestamp("2008-01-01", tz="UTC")
    m22 = max((T[-1] - t22).days / 30.44, 1)
    m26 = max((T[-1] - t26).days / 30.44, 1)
    m08 = (t22 - t08).days / 30.44

    def run(sig, k_atr, sl, tp, maxb, cout=0.0):
        ti, r = simuler(sig, OA, OB, HB, LB, CB, A, sl, k_atr, tp, maxb, cout)
        return T[ti], r

    def bil(t, r):
        x22, x26, x08 = r[t >= t22], r[t >= t26], r[(t >= t08) & (t < t22)]
        st = RC.stat(x22)
        return {"rpm22": x22.sum() / m22, "rpm26": x26.sum() / m26, "rpm08": x08.sum() / m08, "n22": len(x22),
                "moy22": st["moy"], "t22": st["t"]}

    CAND = {"A · stop 2 ATR · tendance": ("atr", tend), "B · stop structure · tendance": ("struct", tend),
            "C · stop structure · tendance + fonda": ("struct", tend & fonda)}
    L = ["# Robustesse de « achat à la cassure + tendance »", "",
         f"Bougies 1 heure BID et ASK jusqu'au {T[-1]:%d/%m/%Y}. Achat au prix ASK au marché après la clôture de cassure, sortie au prix BID. "
         "Période étudiée 2022 → 2026, contrôle 2008-2021. R par mois = total ÷ nombre de mois.", ""]
    verdicts = {}
    for nom, (typ, filtre) in CAND.items():
        L += [f"## {nom}", ""]
        base_sig = cass[20] & filtre
        k0, sl0 = (2.0, SLs[10]) if typ == "atr" else (0.0, SLs[10])
        tb, rb = run(base_sig, k0, sl0, 2.0, 48)
        b = bil(tb, rb)
        # 1. voisins
        grille = []
        for n_, p2, tp, mx in itertools.product((10, 20, 40), (0, 1, 2), (1.5, 2.0, 3.0), (24, 48, 96)):
            k_ = (1.5, 2.0, 3.0)[p2] if typ == "atr" else 0.0
            sl_ = SLs[10] if typ == "atr" else SLs[(5, 10, 20)[p2]]
            t, r = run(cass[n_] & filtre, k_, sl_, tp, mx)
            grille.append(bil(t, r))
        g22 = np.array([g["rpm22"] for g in grille])
        g26 = np.array([g["rpm26"] for g in grille])
        g08 = np.array([g["rpm08"] for g in grille])
        # 2. coûts doublés
        tc, rc_ = run(base_sig, k0, sl0, 2.0, 48, cout=0.40)
        c2 = bil(tc, rc_)
        # 3. témoin au hasard (période 2022-2026)
        rng = np.random.default_rng(42)
        elig = np.flatnonzero(filtre & (T >= t22))
        nsig = int((base_sig & (T >= t22)).sum())
        tirs = []
        for _ in range(300):
            fake = np.zeros(len(T), bool)
            fake[rng.choice(elig, size=min(nsig, len(elig)), replace=False)] = True
            t, r = run(fake, k0, sl0, 2.0, 48)
            tirs.append(r[t >= t22].sum() / m22)
        tirs = np.array(tirs)
        rang = (tirs < b["rpm22"]).mean() * 100
        L += ["| Épreuve | Résultat |", "|---|---|",
              f"| Réglage de base, 2022-2026 | **{fx(b['rpm22'], 2, u=' R')} par mois** ({b['n22']} trades, {fx(b['moy22'])} R par trade, t {fx(b['t22'], 1, False)}) |",
              f"| 81 réglages voisins gagnants sur 2022-2026 | **{int((g22 > 0).sum())} sur 81** (médiane {fx(float(np.median(g22)), 2, u=' R')} par mois, "
              f"du pire {fx(float(g22.min()), 2, u=' R')} au meilleur {fx(float(g22.max()), 2, u=' R')}) |",
              f"| … gagnants en 2026 | {int((g26 > 0).sum())} sur 81 |",
              f"| … gagnants sur 2008-2021 (contrôle) | {int((g08 > 0).sum())} sur 81 (médiane {fx(float(np.median(g08)), 2, u=' R')} par mois) |",
              f"| Coûts doublés, 2022-2026 | {fx(c2['rpm22'], 2, u=' R')} par mois |",
              f"| Témoin au hasard (même tendance, heure tirée au sort) | médiane {fx(float(np.median(tirs)), 2, u=' R')} par mois ; "
              f"la cassure fait mieux que **{rang:.0f} %** des tirages |", ""]
        # 4. année par année
        s = pd.Series(rb, index=tb)
        an = s.groupby(s.index.year).agg(["sum", "count"])
        L += ["| Année | " + " | ".join(str(y_) for y_ in an.index) + " |", "|---|" + "---|" * len(an),
              "| R par mois | " + " | ".join(fx(v / 12, 1, u="") for v in an["sum"]) + " |",
              "| Trades | " + " | ".join(str(int(v)) for v in an["count"]) + " |", ""]
        verdicts[nom] = {"voisins": (g22 > 0).mean() >= 0.8, "2026": (g26 > 0).mean() >= 0.6, "controle": (g08 > 0).mean() >= 0.6,
                         "couts": c2["rpm22"] > 0, "hasard": rang >= 95}
    L += ["## Verdict", "", "| Candidate | Voisins (≥ 80 %) | 2026 (≥ 60 %) | 2008-2021 (≥ 60 %) | Coûts doublés | Bat le hasard (≥ 95 %) |",
          "|---|---|---|---|---|---|"]
    for nom, v in verdicts.items():
        L.append(f"| {nom} | " + " | ".join("oui" if x else "**non**" for x in v.values()) + " |")
    L.append("")
    complets = [n for n, v in verdicts.items() if all(v.values())]
    if complets:
        L.append(f"**Passe(nt) toutes les épreuves : {', '.join(complets)}.** C'est le meilleur candidat trouvé. Prochaine étape : "
                 "suivi en direct, à petit risque, avant d'y engager plus.")
    else:
        presque = [n for n, v in verdicts.items() if sum(v.values()) >= 4]
        if presque:
            L.append(f"Presque toutes les épreuves réussies pour : {', '.join(presque)}. Piste sérieuse, pas encore démontrée.")
        else:
            L.append("Aucune candidate ne passe l'essentiel des épreuves : l'avantage vu sur 2022-2026 est fragile.")
    L += ["", "Mesure du passé, pas une promesse."]
    txt = "\n".join(L)
    Path(a.sortie).mkdir(exist_ok=True)
    (Path(a.sortie) / "robustesse_cassure.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    sys.exit(main())
