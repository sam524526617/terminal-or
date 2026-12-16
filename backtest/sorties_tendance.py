#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LA SORTIE COMPTE-T-ELLE PLUS QUE L'ENTRÉE ? (or, 2022-2026)
============================================================

Constat de départ (robustesse_cassure, garde_fou_2022) : l'avantage vient du régime (acheter en tendance
haussière ou en transition), pas du moment d'entrée. Reste la sortie, jamais testée.

Entrée fixe : ACHAT au prix ASK après une clôture H1 au-dessus du plus haut des 20 h, seulement quand le régime
de la séance précédente est « hausse » ou « transition » (cases OUI du garde-fou). Sortie au prix BID.

Grille de sorties (108, fixée avant de regarder) :
  stop initial 1,5 / 2 / 3 ATR(14) H1 × objectif 1 / 2 / 3 R ou aucun × durée max 48 / 120 / 240 h
  × gestion : aucune, stop remonté au prix d'entrée à +1 R, stop suiveur 3 ATR sous le plus haut atteint.

Méthode : choix sur 2022-2024 (R par mois), puis validation 2025 et test 2026 sans rien changer.
Témoin : la même sortie avec des entrées tirées au hasard dans les mêmes régimes (200 tirages, même nombre
de signaux) pour savoir si la cassure apporte quelque chose.

Lancement : python backtest/sorties_tendance.py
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
sys.path.insert(1, str(ICI.parent))
import regime as RG  # noqa: E402
import recherche_combinee as RC  # noqa: E402

STOPS, TPS, DUREES, GESTIONS = (1.5, 2.0, 3.0), (1.0, 2.0, 3.0, 0.0), (48, 120, 240), (0, 1, 2)
LIB_G = {0: "aucune", 1: "stop au prix d'entrée à +1 R", 2: "stop suiveur 3 ATR"}


@njit(cache=True)
def simuler(sig, OA, HB, LB, OB, CB, A, k_stop, tp, maxb, gestion):
    n = len(OB)
    t_out = np.empty(n, np.int64)
    r_out = np.empty(n)
    m, occupe = 0, -1
    for i in range(20, n - 2):
        if i <= occupe or not sig[i] or not (A[i] > 0):
            continue
        k = i + 1
        prix = OA[k]
        risque = k_stop * A[i]
        stop = prix - risque
        cible = prix + tp * risque if tp > 0 else 1e18
        haut = prix
        jx = min(k + maxb, n - 1)
        sortie = np.nan
        for j in range(k, jx + 1):
            if j > k and OB[j] <= stop:
                sortie, jx = OB[j], j
                break
            if LB[j] <= stop:
                sortie, jx = stop, j
                break
            if HB[j] >= cible:
                sortie, jx = cible, j
                break
            # gestion en fin de bougie (aucune information future)
            if HB[j] > haut:
                haut = HB[j]
            if gestion == 1 and haut - prix >= risque and stop < prix:
                stop = prix
            elif gestion == 2:
                s2 = haut - 3.0 * A[j]
                if s2 > stop:
                    stop = s2
        if not np.isfinite(sortie):
            sortie = CB[jx]
        t_out[m] = k
        r_out[m] = (sortie - prix) / risque
        m += 1
        occupe = jx
    return t_out[:m], r_out[:m]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sortie", default="resultats_derive")
    a = ap.parse_args()
    from derive_nuit_ask import charger_les_deux
    bid, ask = charger_les_deux("2020-06-01")
    T = bid.index
    decl, _f, A = RC.briques(bid)
    cle = RC.seance(T)
    J = pd.DataFrame({"open": bid["open"].groupby(cle).first(), "high": bid["high"].groupby(cle).max(),
                      "low": bid["low"].groupby(cle).min(), "close": bid["close"].groupby(cle).last()})
    reg = RG.mesures(J)["regime"].reindex(J.index).shift(1).reindex(cle).fillna("transition").to_numpy()
    ok_reg = (reg == "hausse") | (reg == "transition")
    OA = ask["open"].to_numpy(float)
    OB, HB, LB, CB = (bid[x].to_numpy(float) for x in ("open", "high", "low", "close"))
    A = np.asarray(A, float)
    d = lambda s: pd.Timestamp(s, tz="UTC")
    P = {"recherche": (d("2022-01-01"), d("2025-01-01")), "validation": (d("2025-01-01"), d("2026-01-01")),
         "test": (d("2026-01-01"), T[-1] + pd.Timedelta(hours=1))}
    mois = {k: max((min(b, T[-1]) - a_).days / 30.44, 1) for k, (a_, b) in P.items()}
    dans = T >= P["recherche"][0]
    sig = np.asarray(decl["Cassure 20 h"][0], bool) & ok_reg & dans
    fx = RC.fx

    def bilan(ti, r, p):
        a_, b = P[p]
        tt = T[ti]
        rr = r[(tt >= a_) & (tt < b)]
        st = RC.stat(rr)
        return st, rr.sum() / mois[p]

    lignes = []
    for ks, tp, mb, g in itertools.product(STOPS, TPS, DUREES, GESTIONS):
        ti, r = simuler(sig, OA, HB, LB, OB, CB, A, ks, tp, mb, g)
        res = {p: bilan(ti, r, p) for p in P}
        lignes.append(((ks, tp, mb, g), res))
    lignes.sort(key=lambda x: -x[1]["recherche"][1])
    ref = [x for x in lignes if x[0] == (2.0, 2.0, 48, 0)][0]
    best = lignes[0]

    # témoin au hasard pour la sortie choisie et pour la sortie de référence
    rng = np.random.default_rng(7)
    pool = np.flatnonzero(ok_reg & dans)
    nsig = int(sig.sum())

    def temoin(params):
        ks, tp, mb, g = params
        out = {p: [] for p in ("validation", "test", "tout")}
        for _ in range(200):
            s = np.zeros(len(T), bool)
            s[rng.choice(pool, nsig, replace=False)] = True
            ti, r = simuler(s, OA, HB, LB, OB, CB, A, ks, tp, mb, g)
            for p in ("validation", "test"):
                out[p].append(bilan(ti, r, p)[1])
            out["tout"].append(r.sum() / sum(mois.values()))
        return {k: np.array(v) for k, v in out.items()}

    def lib(params):
        ks, tp, mb, g = params
        return f"stop {fx(ks, 1, s=False)} ATR, objectif {('%g R' % tp).replace('.', ',') if tp else 'aucun'}, {mb} h max, {LIB_G[g]}"

    L = ["# La sortie compte-t-elle plus que l'entrée ? (or, 2022-2026)", "",
         f"Achat seulement (régime hausse ou transition de la séance précédente), entrée après cassure du plus haut 20 h, "
         f"bougies 1 heure, achat ASK / sortie BID, jusqu'au {T[-1]:%d/%m/%Y}. {len(lignes)} sorties testées. "
         "Choix sur 2022-2024, puis validation 2025 et test 2026 sans rien changer.", "",
         "## Les 10 meilleures sorties sur 2022-2024, et ce qu'elles ont donné ensuite", "",
         "| Sortie | 2022-24 : trades | R/trade | **R/mois** | 2025 : R/mois | 2026 : R/mois | t 2022-24 |",
         "|---|---|---|---|---|---|---|"]
    for params, res in lignes[:10]:
        s, m = res["recherche"]
        L.append(f"| {lib(params)} | {s['n']} | {fx(s['moy'])} | **{fx(m, 2)}** | {fx(res['validation'][1], 2)} | "
                 f"{fx(res['test'][1], 2)} | {fx(s['t'], 2, s=False)} |")
    rang_val = sorted(lignes, key=lambda x: -x[1]["validation"][1]).index(best) + 1
    pos_val = sum(1 for x in lignes if x[1]["validation"][1] > 0)
    pos_test = sum(1 for x in lignes if x[1]["test"][1] > 0)
    L += ["", f"Sur les {len(lignes)} sorties : {pos_val} positives en 2025, {pos_test} positives en 2026. "
          f"La meilleure de 2022-24 est classée {rang_val}ᵉ en 2025.", "",
          "## Référence (sortie actuelle du garde-fou) contre meilleure sortie", "",
          "| Sortie | 2022-24 R/mois | 2025 R/mois | 2026 R/mois | Témoin hasard 2025 (médiane) | Témoin hasard 2026 (médiane) | Part des tirages au hasard battus (2025 / 2026) |",
          "|---|---|---|---|---|---|---|"]
    for nom, (params, res) in (("Référence", ref), ("Meilleure 2022-24", best)):
        w = temoin(params)
        bv = (w["validation"] < res["validation"][1]).mean() * 100
        bt = (w["test"] < res["test"][1]).mean() * 100
        L.append(f"| {nom} : {lib(params)} | {fx(res['recherche'][1], 2)} | {fx(res['validation'][1], 2)} | "
                 f"{fx(res['test'][1], 2)} | {fx(np.median(w['validation']), 2)} | {fx(np.median(w['test']), 2)} | "
                 f"{bv:.0f} % / {bt:.0f} % |")
    # effet moyen de chaque choix (sur toute la période)
    L += ["", "## Effet moyen de chaque choix (R par mois, moyenne des sorties concernées, 2025 + 2026)", ""]
    for nom, idx, vals, f in (("Stop initial", 0, STOPS, lambda v: f"{fx(v, 1, s=False)} ATR"),
                              ("Objectif", 1, TPS, lambda v: ("%g R" % v).replace(".", ",") if v else "aucun"),
                              ("Durée max", 2, DUREES, lambda v: f"{v} h"),
                              ("Gestion", 3, GESTIONS, lambda v: LIB_G[v])):
        parts = []
        for v in vals:
            xs = [(res["validation"][1] * mois["validation"] + res["test"][1] * mois["test"]) /
                  (mois["validation"] + mois["test"]) for p_, res in lignes if p_[idx] == v]
            parts.append(f"{f(v)} : {fx(np.mean(xs), 2)}")
        L.append(f"- **{nom}** : " + " · ".join(parts))
    L += ["", "Mesure du passé, pas une promesse. Une sortie choisie parmi 108 sur 3 ans est forcément flattée "
          "sur ces 3 ans : seuls 2025 et 2026 comptent pour juger."]
    txt = "\n".join(L)
    Path(a.sortie).mkdir(exist_ok=True)
    (Path(a.sortie) / "sorties_tendance.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    sys.exit(main())
