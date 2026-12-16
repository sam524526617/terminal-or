#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GARDE-FOU DE RÉGIME RECALÉ SUR 2022-2026
=========================================

Question : sur l'or depuis 2022, dans chaque régime du détecteur du terminal (tendance haussière, tendance baissière,
range, transition), vaut-il mieux acheter, vendre, ou rien ?

Deux mesures, achat au prix ASK et vente au prix BID, stop 2 ATR(14) H1, objectif 2 R, 48 h maximum :
  • « cassure » : entrée au marché après une clôture H1 au-delà du plus haut/bas des 20 h ;
  • « n'importe quelle heure » : entrée dès qu'aucune position n'est ouverte (mesure le régime lui-même, sans timing).
Le régime utilisé est celui de la séance précédente (aucune information future).

Règle fixée avant de regarder, appliquée à chaque case (régime × sens) :
  OUI si le R moyen par trade est ≥ +0,05 dans les deux mesures (30 trades minimum) ;
  À ÉVITER s'il est ≤ −0,05 dans les deux mesures ;
  PRUDENCE sinon.

Lancement : python backtest/garde_fou_2022.py
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
sys.path.insert(1, str(ICI.parent))
import regime as RG  # noqa: E402
import recherche_combinee as RC  # noqa: E402
from entrees_alternatives import simuler  # noqa: E402

REGS = ("hausse", "baisse", "range", "transition")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sortie", default="resultats_derive")
    a = ap.parse_args()
    from derive_nuit_ask import charger_les_deux
    bid, ask = charger_les_deux("2020-06-01")
    T = bid.index
    decl, _filt, A = RC.briques(bid)
    cle = RC.seance(T)
    c, h, l, o = bid["close"], bid["high"], bid["low"], bid["open"]
    J = pd.DataFrame({"open": o.groupby(cle).first(), "high": h.groupby(cle).max(), "low": l.groupby(cle).min(),
                      "close": c.groupby(cle).last()})
    reg = RG.mesures(J)["regime"].reindex(J.index).shift(1).reindex(cle).fillna("transition").to_numpy()
    arr = lambda df: [df[x].to_numpy(float) for x in ("open", "high", "low", "close")]
    OA, HA, LA, CA = arr(ask)
    OB, HB, LB, CB = arr(bid)
    z = np.zeros(len(T))
    d0 = pd.Timestamp("2022-01-01", tz="UTC")
    nm = (T[-1] - d0).days / 30.44
    dans = T >= d0
    fx = RC.fx

    def mesurer(sig, s):
        ti, r = simuler(sig & dans, 4, OA, HA, LA, CA, OB, HB, LB, CB, A, z, z, z, z, s)
        return RC.stat(r), r.sum() / nm

    jours = pd.Series(reg[dans]).value_counts(normalize=True) * 100
    L = ["# Garde-fou de régime recalé sur 2022-2026", "",
         f"Bougies 1 heure BID et ASK, du 01/2022 au {T[-1]:%m/%Y}. Stop 2 ATR, objectif 2 R, 48 h maximum, achat ASK / vente BID. "
         "Régime de la séance précédente. Règle : OUI si R par trade ≥ +0,05 dans les deux mesures (30 trades min.), "
         "À ÉVITER si ≤ −0,05 dans les deux, PRUDENCE sinon.", "",
         "Part du temps dans chaque régime depuis 2022 : " + ", ".join(f"{RG.LIB[k].lower()} {jours.get(k, 0):.0f} %" for k in REGS) + ".", "",
         "| Régime | Sens | Cassure : trades | R par trade | R par mois | N'importe quelle heure : trades | R par trade | R par mois | **Verdict** |",
         "|---|---|---|---|---|---|---|---|---|"]
    verdicts, tot_sans, tot_avec = {}, 0.0, 0.0
    for k in REGS:
        dans_reg = reg == k
        for s, lib in ((1, "Achat"), (-1, "Vente")):
            a1, m1 = mesurer(decl["Cassure 20 h"][0 if s > 0 else 1] & dans_reg, s)
            a2, m2 = mesurer(dans_reg.copy(), s)
            ok = a1["n"] >= 30 and a2["n"] >= 30
            if ok and a1["moy"] >= 0.05 and a2["moy"] >= 0.05:
                v = "OUI"
            elif ok and a1["moy"] <= -0.05 and a2["moy"] <= -0.05:
                v = "À ÉVITER"
            else:
                v = "PRUDENCE"
            verdicts[(k, s)] = (v, a1, m1, a2, m2)
            tot_sans += m1
            tot_avec += m1 if v == "OUI" else 0.0
            L.append(f"| {RG.LIB[k]} | {lib} | {a1['n']} | {fx(a1['moy'])} | {fx(m1, 2, u=' R')} | {a2['n']} | {fx(a2['moy'])} | "
                     f"{fx(m2, 2, u=' R')} | **{v}** |")
    L += ["", "## Avec ou sans garde-fou (entrée sur cassure, achats et ventes)", "",
          f"- Sans garde-fou (toutes les cassures, dans les deux sens) : **{fx(tot_sans, 2, u=' R')} par mois**.",
          f"- Avec garde-fou (seulement les cases OUI) : **{fx(tot_avec, 2, u=' R')} par mois**.", "",
          "Mesure du passé (2022-2026), pas une promesse."]
    txt = "\n".join(L)
    Path(a.sortie).mkdir(exist_ok=True)
    (Path(a.sortie) / "garde_fou_2022.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    sys.exit(main())
