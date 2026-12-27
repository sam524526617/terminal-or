#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AUDIT DES PRÉVISIONS PUBLIÉES PAR LE TERMINAL
Lit historique.json (publié avec le site) et mesure ce que valaient les vues affichées en direct : technique seule,
fondamental seul, vue combinée, par rapport à « toujours acheter » et « toujours vendre » sur les mêmes heures.
Les vues sont horaires et regardent 4 h devant elles : elles se recouvrent. Le t est donc calculé sur les totaux par
jour, pas sur chaque prévision.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import requests

URL = "https://sam524526617.github.io/terminal-or/historique.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sortie", default="resultats_derive")
    a = ap.parse_args()
    h = requests.get(URL, timeout=30).json()
    P = [p for p in h.get("previsions", []) if p.get("mv") is not None]
    L = ["# Audit des prévisions publiées par le terminal", ""]
    if not P:
        L.append("Aucune prévision évaluée.")
    else:
        D = pd.DataFrame(P)
        D["t"] = pd.to_datetime(D["ts"], utc=True)
        for c in ("sens", "tsens", "fsens"):
            D[c] = pd.to_numeric(D[c], errors="coerce").fillna(0) if c in D else 0
        L += [f"{len(D)} prévisions à 4 h évaluées, du {D['t'].min():%d/%m/%Y} au {D['t'].max():%d/%m/%Y}. "
              f"L'or est passé de {D['prix'].iloc[0]:.0f} à {D['prix'].iloc[-1]:.0f} $.", "",
              "| Source | Prévisions avec un sens | Bon sens | Gain moyen par prévision ($) | t (par jour) |", "|---|---|---|---|---|"]

        def ligne(nom, s, d=D):
            m = s != 0
            g = (d["mv"] * s)[m]
            j = g.groupby(d["t"][m].dt.date).sum()
            t = j.mean() / j.std(ddof=1) * np.sqrt(len(j)) if len(j) > 2 and j.std(ddof=1) > 0 else np.nan
            L.append(f"| {nom} | {m.sum()} | {(g > 0).mean() * 100:.0f} % | {g.mean():+.2f} | {t:.2f} |" if m.any() else f"| {nom} | 0 | — | — | — |")
        ligne("Vue combinée affichée", D["sens"])
        for c in ("forte", "moyenne", "faible"):
            ligne(f"… conviction {c}", D["sens"].where(D["conv"] == c, 0))
        ligne("Technique seule", D["tsens"])
        ligne("Fondamental seul", D["fsens"])
        ligne("Technique et fondamental d'accord", D["tsens"].where(D["tsens"] == D["fsens"], 0))
        un = pd.Series(1, index=D.index)
        ligne("Repère : toujours acheter", un)
        ligne("Repère : toujours vendre", -un)
        L += ["", f"Prix resté dans la fourchette annoncée : {D['dans'].mean() * 100:.0f} % (attendu pour 1 écart-type : 68 %).", "",
              "Clés d'alertes en mémoire : " + str(len(h.get("alertes", {}))) + " · annonces mémorisées : " + str(len(h.get("annonces", []))) + "."]
    txt = "\n".join(L)
    Path(a.sortie).mkdir(exist_ok=True)
    (Path(a.sortie) / "audit_previsions.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    main()
