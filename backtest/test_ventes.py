#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TEST DES VENTES : la stratégie du terminal en miroir, sur 2022-2026, aux vrais prix (vente au BID, rachat à l'ASK).

Règle principale, fixée AVANT de lancer le test : régime « tendance baissière », clôture de la veille sous la moyenne
200 jours, moyenne 50 en H4 qui baisse, clôture 1 h sous le plus bas des 20 h précédentes ; stop 2 ATR, objectif 2 R,
48 h au plus. Les autres lignes servent à voir si le résultat tient quand on change un peu la règle.
Frais de nuit d'une vente : 2 % par an payés (prudent : selon le courtier, c'est un petit coût ou un petit gain).
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
sys.path.insert(1, str(ICI.parent))
import strategie as S  # noqa: E402
from plan import FOMC  # noqa: E402
from test_final import creux, f, serie  # noqa: E402

FRAIS_VENTE = 0.02 / 365


def miroir(df):
    """Prix retournés : vendre l'or revient à acheter « −or »."""
    return pd.DataFrame({"open": -df["open"], "high": -df["low"], "low": -df["high"], "close": -df["close"]})


def vendre(X, bid, ask, sig, bloque, **k):
    tr = S.simuler(X, miroir(ask), miroir(bid), signal=sig, bloque=bloque, **k)
    if not len(tr):
        return tr
    tr["R"] -= tr["nuits"] * 7 / 5 * FRAIS_VENTE * tr["entree"].abs() / tr["risque"]
    return tr[tr["issue"] != "en cours"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sortie", default="resultats_derive")
    a = ap.parse_args()
    from derive_nuit_ask import charger_les_deux
    bid, ask = charger_les_deux("2020-06-01")
    X = S.preparer(bid)
    bid, ask = bid.loc[X.index], ask.loc[X.index]
    T = X.index
    ny = T.tz_convert(S.NY)
    bloque = ((ny.weekday < 5) & (ny.hour == 8)) | (np.array([x in FOMC for x in ny.date]) & np.isin(ny.hour, [13, 14]))
    ts = lambda y: pd.Timestamp(f"{y}-01-01", tz="UTC")
    dep = pd.Series(T >= ts(2022), index=T)
    fin = T[-1]
    mois = lambda x, y: (min(ts(y), fin) - ts(x)).days / 30.44
    plancher = bid["low"].rolling(S.N_CASSURE).min().shift(1)
    casse = (X["close"] < plancher) & dep
    baisse, sous, pente = X["regime"] == "baisse", X["clot_veille"] < X["s200"], X["pente_h4"] < 0
    ctx = baisse & sous & pente
    achats = S.net(S.simuler(X, bid, ask, signal=X["signal"] & dep, bloque=bloque))
    achats = achats[achats["issue"] != "en cours"]
    ventes = vendre(X, bid, ask, ctx & casse, bloque)
    P = [("2022", 2022, 2023), ("2023", 2023, 2024), ("2024", 2024, 2025), ("2025", 2025, 2026), ("2026", 2026, 2027),
         ("2022-2024", 2022, 2025), ("2025-2026", 2025, 2027), ("**2022-2026**", 2022, 2027)]
    L = ["# Les ventes dans la stratégie du terminal", "",
         f"Or, bougies 1 h du 01/01/2022 au {fin:%d/%m/%Y}, vente au BID, rachat à l'ASK, frais de nuit et blocage des annonces compris."]

    def tableau(titre, tr):
        L.extend(["", f"## {titre}", "", "| Période | Trades | Gagnants | R par trade | **R par mois** | Profit factor | Creux max | Pertes d'affilée |",
                  "|---|---|---|---|---|---|---|---|"])
        for nom, x, y in P:
            r = tr.loc[(tr["t"] >= ts(x)) & (tr["t"] < ts(y)), "R"].to_numpy()
            if not len(r):
                L.append(f"| {nom} | 0 | — | — | 0 | — | — | — |")
                continue
            per = -r[r < 0].sum()
            L.append(f"| {nom} | {len(r)} | {(r > 0).mean() * 100:.0f} % | {f(r.mean())} | **{f(r.sum() / mois(x, y))}** | "
                     f"{f(r[r > 0].sum() / per if per else np.nan, 2, False)} | {f(creux(r), 1, False)} R | {serie(r)} |")
    tout = pd.concat([achats, ventes]).sort_values("t")
    tableau("Ventes seules (règle principale)", ventes)
    r = ventes["R"].to_numpy()
    if len(r) > 2:
        L += ["", f"Statistique t des ventes : {f(r.mean() / r.std(ddof=1) * np.sqrt(len(r)), 2, False)} (il faut au moins 2 pour écarter la chance)."]
    tableau("Achats seuls (stratégie actuelle)", achats)
    tableau("Achats + ventes", tout)
    M = mois(2022, 2027)
    L += ["", "## La règle tient-elle quand on la change un peu ?", "", "| Ventes | Trades | R par trade | R par mois | 2022-2024 | 2025-2026 |", "|---|---|---|---|---|---|"]

    def ligne(nom, tr):
        av, ap_ = tr["t"] < ts(2025), tr["t"] >= ts(2025)
        L.append(f"| {nom} | {len(tr)} | {f(tr['R'].mean())} | {f(tr['R'].sum() / M)} | {f(tr['R'][av].mean())} ({av.sum()}) | {f(tr['R'][ap_].mean())} ({ap_.sum()}) |")
    ligne("**Règle principale**", ventes)
    ligne("Miroir exact des achats (baisse ou transition)", vendre(X, bid, ask, (baisse | (X["regime"] == "transition")) & sous & pente & casse, bloque))
    ligne("Régime baissier seul", vendre(X, bid, ask, baisse & casse, bloque))
    ligne("Régime baissier + pente 4 h", vendre(X, bid, ask, baisse & pente & casse, bloque))
    ligne("Régime baissier + sous la moyenne 200 j", vendre(X, bid, ask, baisse & sous & casse, bloque))
    ligne("Sous la moyenne 200 j + pente 4 h, tout régime", vendre(X, bid, ask, sous & pente & casse, bloque))
    ligne("Toutes les cassures à la baisse", vendre(X, bid, ask, casse, bloque))
    for k in (1.5, 3.0):
        ligne(f"Règle principale, stop {f(k, 1, False)} ATR", vendre(X, bid, ask, ctx & casse, bloque, k_stop=k))
    for k in (1.5, 3.0):
        ligne(f"Règle principale, objectif {f(k, 1, False)} R", vendre(X, bid, ask, ctx & casse, bloque, tp=k))
    for k in (10, 40):
        ligne(f"Règle principale, plus bas de {k} h", vendre(X, bid, ask, ctx & dep & (X["close"] < bid["low"].rolling(k).min().shift(1)), bloque))
    rng, pool, n = np.random.default_rng(5), np.flatnonzero((ctx & dep).to_numpy()), int((ctx & casse).sum())
    h = []
    for _ in range(150):
        s = np.zeros(len(T), bool)
        s[rng.choice(pool, n, replace=False)] = True
        h.append(vendre(X, bid, ask, pd.Series(s, index=T), bloque)["R"].mean())
    h = np.array(h)
    L += ["", f"Ventes au hasard dans les mêmes conditions (médiane de 150 tirages) : {f(np.median(h))} R par trade ; la règle bat {(h < r.mean()).mean() * 100:.0f} % des tirages.",
          f"Part du temps où les conditions de vente sont réunies : {(ctx & dep).sum() / dep.sum() * 100:.0f} % (achats : {(X['contexte'] & dep).sum() / dep.sum() * 100:.0f} %)."]
    txt = "\n".join(L)
    Path(a.sortie).mkdir(exist_ok=True)
    (Path(a.sortie) / "test_ventes.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    main()
