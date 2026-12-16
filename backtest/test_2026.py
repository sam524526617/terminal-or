#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TEST UNIQUE SUR 2026 D'UNE RÈGLE FIGÉE AVANT DE REGARDER
=========================================================

Règle n°6 de la recherche 2022-2026 (backtest/recherche_combinee_2022_resultats.md), figée sans aucun changement :
  ACHAT quand une bougie 1 h fait plus de 1,5 ATR(14) et clôture dans les 20 % du haut de sa bougie,
  si la pente de la moyenne 50 H4 monte, pendant la séance de New York (bougie qui ouvre entre 8 h et 15 h New York).
  Entrée à l'ouverture de la bougie suivante au prix ASK ; stop 1 ATR, objectif 2 R, 24 h maximum ; sortie au prix BID.
  Une seule position à la fois.

2026 n'a servi ni à la recherche (2022-2024) ni à la validation (2025). Ce test est fait une seule fois : quel que
soit le résultat, on ne retouche pas la règle pour l'améliorer sur 2026.

Lancement : python backtest/test_2026.py
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import recherche_combinee as RC  # noqa: E402

K, TP, SENS = 1.0, 2.0, 1
PERIODES = [("Recherche 2022-2024", "2022-01-01", "2025-01-01"), ("Validation 2025", "2025-01-01", "2026-01-01"),
            ("TEST 2026 (jamais regardé)", "2026-01-01", "2100-01-01")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sortie", default="resultats_derive")
    a = ap.parse_args()
    from derive_nuit_ask import charger_les_deux
    bid, ask = charger_les_deux("2020-06-01")
    T = bid.index
    decl, filt, A = RC.briques(bid)
    m = decl["Grande bougie"][0] & filt["tendance H4 dans le sens"][0] & filt["session New York"][0]
    arr = lambda df: [df[x].to_numpy(float) for x in ("open", "high", "low", "close")]
    R, EX = RC.issues(*arr(ask), *arr(bid), A, K, TP, RC.MAX_BARRES, SENS)
    fx = RC.fx
    L = ["# Test unique sur 2026 de la règle figée", "",
         "Règle (n°6 de la recherche 2022-2026, sans aucun changement) : **achat** sur grande bougie 1 h (plus de 1,5 ATR, clôture "
         "dans les 20 % du haut), tendance H4 qui monte, séance de New York ; entrée au prix ASK à l'ouverture suivante, "
         "stop 1 ATR, objectif 2 R, 24 h maximum, sortie au prix BID.", "",
         f"Données jusqu'au {T[-1]:%d/%m/%Y}.", "",
         "| Période | Trades | Gagnants | R par trade | t | Total | **R par mois** | Pire série (R) | L'or sur la période |",
         "|---|---|---|---|---|---|---|---|---|"]
    res = {}
    for nom, d0, d1 in PERIODES:
        per = (T >= pd.Timestamp(d0, tz="UTC")) & (T < pd.Timestamp(d1, tz="UTC"))
        pris = RC.choisir(np.flatnonzero(m & per), R, EX)
        r = R[pris]
        st = RC.stat(r)
        fin = min(pd.Timestamp(d1, tz="UTC"), T[-1])
        nm = max((fin - pd.Timestamp(d0, tz="UTC")).days / 30.44, 1)
        cum = np.cumsum(r) if len(r) else np.zeros(1)
        dd = float((cum - np.maximum.accumulate(np.maximum(cum, 0))).min())
        px = bid["close"][per]
        orv = (px.iloc[-1] / px.iloc[0] - 1) * 100 if len(px) > 1 else np.nan
        res[nom] = (st, nm, pris, r)
        L.append(f"| {nom} | {st['n']} | {fx(st.get('gagn'), 0, False, ' %')} | {fx(st['moy'])} | {fx(st['t'], 1, False)} | "
                 f"{fx(st['tot'], 1, u=' R')} | **{fx(st['tot'] / nm, 1, u=' R')}** | {fx(dd, 1, u=' R')} | {fx(orv, 0, u=' %')} |")
    st, nm, pris, r = res[PERIODES[-1][0]]
    L += ["", "## 2026 mois par mois", "", "| Mois | Trades | R du mois |", "|---|---|---|"]
    if len(r):
        s = pd.Series(r, index=T[pris])
        g = s.groupby(s.index.tz_convert(RC.NY).tz_localize(None).to_period("M"))
        for mo, x in g:
            L.append(f"| {mo} | {len(x)} | {fx(float(x.sum()), 1, u=' R')} |")
        pos = int((g.sum() > 0).sum())
        L += ["", f"Mois gagnants : {pos} sur {g.ngroups}.", ""]
    L += ["## Verdict", ""]
    if st["n"] < 10:
        L.append("Trop peu de trades en 2026 pour juger.")
    elif st["moy"] > 0 and st["t"] > 1:
        L.append(f"**La règle tient sur 2026** ({fx(st['moy'])} R par trade, {fx(st['tot'] / nm, 1, u=' R')} par mois, {st['n']} trades). "
                 "C'est le premier candidat qui passe recherche, validation et test. Ce n'est pas une preuve définitive (trois "
                 "années de hausse de l'or, choisie parmi 3 672 essais) : prochaine étape, la suivre en direct, à petit risque.")
    elif st["moy"] > 0:
        L.append(f"Positive en 2026 ({fx(st['moy'])} R par trade) mais trop faiblement pour exclure le hasard (t {fx(st['t'], 1, False)}). "
                 "Pas encore un candidat solide.")
    else:
        L.append(f"**La règle échoue sur 2026** ({fx(st['moy'])} R par trade). Son bon résultat de 2022-2025 était du hasard "
                 "ou propre à la forte hausse de l'or. On l'écarte.")
    L += ["", "Mesure du passé, pas une promesse."]
    txt = "\n".join(L)
    Path(a.sortie).mkdir(exist_ok=True)
    (Path(a.sortie) / "test_2026.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    sys.exit(main())
