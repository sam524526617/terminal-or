#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TEST FINAL de la stratégie du terminal (strategie.py, règles figées avant de lancer ce test).

Nouveau par rapport aux tests précédents : frais de nuit d'une position achetée (6 % par an du montant, payés à chaque
passage de 17 h New York), blocage autour des annonces, pertes en série, creux maximal, mois par mois, et le vrai repère :
acheter l'or AU HASARD dans les mêmes conditions, et sans aucune condition.
Honnêteté : 2022-2026 a déjà servi à choisir ces règles. Il n'existe plus de données « jamais vues » ; seul le suivi en
direct à partir de maintenant sera une vraie preuve.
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

FRAIS_NUIT = 0.06 / 365


def f(v, d=2, s=True):
    return "—" if v is None or not np.isfinite(v) else (f"{v:+.{d}f}" if s else f"{v:.{d}f}").replace(".", ",").replace("-", "−")


def net(tr):
    tr = tr.copy()
    # la nuit du mercredi compte triple chez la plupart des courtiers : la moyenne par nuit cotée est donc 7/5
    tr["R"] = tr["R"] - tr["nuits"] * 7 / 5 * FRAIS_NUIT * tr["entree"] / tr["risque"]
    return tr


def creux(r):
    e = np.r_[0, np.cumsum(r)]
    return float((np.maximum.accumulate(e) - e).max())


def serie(r):
    m = s = 0
    for x in r:
        s = s + 1 if x < 0 else 0
        m = max(m, s)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sortie", default="resultats_derive")
    a = ap.parse_args()
    from derive_nuit_ask import charger_les_deux
    import recherche_combinee as RC
    bid, ask = charger_les_deux("2020-06-01")
    X = S.preparer(bid)
    bid, ask = bid.loc[X.index], ask.loc[X.index]
    T = X.index
    d, fi, _ = RC.briques(bid)
    ancien = d["Cassure 20 h"][0] & fi["dans le sens de la moyenne 200 j"][0] & fi["tendance H4 dans le sens"][0]
    ecart = int((ancien[T >= "2022-01-01"] & X["ok_regime"].to_numpy()[T >= "2022-01-01"]).sum()) - int(X["signal"][T >= "2022-01-01"].sum())
    ny = T.tz_convert(S.NY)
    bloque = ((ny.weekday < 5) & (ny.hour == 8)) | (np.array([x in FOMC for x in ny.date]) & np.isin(ny.hour, [13, 14]))
    dep = T >= pd.Timestamp("2022-01-01", tz="UTC")
    sig = X["signal"] & dep
    P = [("2022", "2022", "2023"), ("2023", "2023", "2024"), ("2024", "2024", "2025"), ("2025", "2025", "2026"), ("2026", "2026", "2027"),
         ("**2022-2026**", "2022", "2027")]
    ts = lambda y: pd.Timestamp(f"{y}-01-01", tz="UTC")
    fin = T[-1]

    def mois(x, y):
        return (min(ts(y), fin) - ts(x)).days / 30.44

    base = net(S.simuler(X, bid, ask, signal=sig, bloque=bloque))
    base = base[base["issue"] != "en cours"]
    L = ["# Test final de la stratégie du terminal", "",
         f"Or, bougies 1 h du 01/01/2022 au {fin:%d/%m/%Y}, achat ASK / vente BID, frais de nuit de 6 % par an compris, "
         f"pas d'entrée à l'heure des annonces. Contrôle du code : écart de {ecart} signal avec les backtests précédents.", "",
         "| Année | Trades | Gagnants | R par trade | **R par mois** | Profit factor | Creux max | Pertes d'affilée | Or sur la période |",
         "|---|---|---|---|---|---|---|---|---|"]
    for nom, x, y in P:
        s = base[(base["t"] >= ts(x)) & (base["t"] < ts(y))]
        r = s["R"].to_numpy()
        b = bid["close"][(T >= ts(x)) & (T < ts(y))]
        if not len(r):
            L.append(f"| {nom} | 0 | — | — | 0 | — | — | — | {f((b.iloc[-1] / b.iloc[0] - 1) * 100, 0)} % |")
            continue
        per = -r[r < 0].sum()
        L.append(f"| {nom} | {len(r)} | {(r > 0).mean() * 100:.0f} % | {f(r.mean())} | **{f(r.sum() / mois(x, y))}** | "
                 f"{f(r[r > 0].sum() / per if per else np.nan, 2, False)} | {f(creux(r), 1, False)} R | {serie(r)} | {f((b.iloc[-1] / b.iloc[0] - 1) * 100, 0)} % |")
    r = base["R"].to_numpy()
    t = r.mean() / r.std(ddof=1) * np.sqrt(len(r))
    pm = base.groupby(base["t"].dt.strftime("%Y-%m"))["R"].sum().reindex([str(p) for p in pd.period_range("2022-01", fin.strftime("%Y-%m"), freq="M")], fill_value=0)
    L += ["", f"Statistique t : {f(t, 2, False)} (il faut au moins 2 pour écarter la chance). Mois positifs : {(pm > 0).sum()}, négatifs : {(pm < 0).sum()}, "
          f"sans gain ni perte : {(pm == 0).sum()}. Pire mois {f(pm.min(), 1)} R, meilleur {f(pm.max(), 1)} R. Issues : "
          + ", ".join(f"{k} {v}" for k, v in base["issue"].value_counts().items()) + ".", "", "## Contrôles", "", "| Version | Trades | R par trade | R par mois |", "|---|---|---|---|"]

    M = mois("2022", "2027")

    def ligne(nom, tr):
        tr = tr[tr["issue"] != "en cours"]
        L.append(f"| {nom} | {len(tr)} | {f(tr['R'].mean())} | {f(tr['R'].sum() / M)} |")
    brut = S.simuler(X, bid, ask, signal=sig, bloque=bloque)
    ligne("Règles figées, avec frais de nuit", base)
    ligne("Sans les frais de nuit (comme avant)", brut)
    ligne("Sans le blocage des annonces", net(S.simuler(X, bid, ask, signal=sig)))
    ligne("Sans objectif (sortie à 48 h)", net(S.simuler(X, bid, ask, signal=sig, bloque=bloque, tp=0)))
    ligne("Cassures sans aucune condition", net(S.simuler(X, bid, ask, signal=(X["close"] > X["plafond"]) & dep, bloque=bloque)))
    rng = np.random.default_rng(5)

    def hasard(pool, n=200):
        res = []
        for _ in range(n):
            s = np.zeros(len(T), bool)
            s[rng.choice(pool, int(sig.sum()), replace=False)] = True
            tr = net(S.simuler(X, bid, ask, signal=pd.Series(s, index=T), bloque=bloque))
            res.append(tr["R"].mean())
        return np.array(res)
    for nom, pool in (("dans les mêmes conditions", np.flatnonzero((X["contexte"] & dep).to_numpy())), ("à n'importe quel moment", np.flatnonzero(dep))):
        h = hasard(pool)
        L.append(f"| Achats au hasard {nom} (médiane de 200) | — | {f(np.median(h))} | la stratégie bat {(h < r.mean()).mean() * 100:.0f} % des tirages |")
    # taille de position : tirage par blocs de 10 trades pour garder les séries
    dds, tot = [], []
    par_an = int(round(len(r) / M * 12))
    for _ in range(5000):
        q = np.concatenate([r[i:i + 10] for i in rng.integers(0, max(1, len(r) - 10), par_an // 10 + 1)])[:par_an]
        dds.append(creux(q))
        tot.append(q.sum())
    dds, tot = np.array(dds), np.array(tot)
    L += ["", f"## Une année type ({par_an} trades, 5 000 années simulées à partir de ces résultats)", "",
          f"- Résultat d'une année : médiane {f(np.median(tot), 1)} R, une année sur dix sous {f(np.percentile(tot, 10), 1)} R. Années perdantes : {(tot < 0).mean() * 100:.0f} %.",
          f"- Creux dans l'année : médiane {f(np.median(dds), 1, False)} R, une année sur vingt au-delà de {f(np.percentile(dds, 95), 1, False)} R.", "",
          "| Risque par trade | Année médiane | Une année sur dix, pire que | Creux d'une année sur vingt |", "|---|---|---|---|"]
    for k in (0.25, 0.5, 1.0, 2.0):
        L.append(f"| {f(k, 2, False)} % | {f(np.median(tot) * k, 1)} % | {f(np.percentile(tot, 10) * k, 1)} % | −{f(np.percentile(dds, 95) * k, 1, False)} % |")
    L += ["", "Ces années simulées supposent que l'avenir ressemble à 2022-2026, une période où l'or a beaucoup monté. Ce n'est pas une promesse."]
    txt = "\n".join(L)
    Path(a.sortie).mkdir(exist_ok=True)
    (Path(a.sortie) / "test_final.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    main()
