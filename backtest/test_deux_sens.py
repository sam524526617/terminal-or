#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ACHETER ET VENDRE, fondamental ET technique dans le même sens (or, bougies 1 h, 2022-2026, vrais prix).

Règle principale, fixée AVANT de lancer le test :
  achat = conditions techniques de strategie.py + score fondamental de la veille ≥ +10 ;
  vente = conditions techniques en miroir (régime « tendance baissière ») + score fondamental de la veille ≤ −10.
Le score est celui du terminal, rejoué jour par jour (recherche.py), connu à la clôture de la veille.
Comparaisons : sans le fondamental ; fondamental qui bloque seulement s'il est contre ; simple signe du score.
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
from test_ventes import vendre  # noqa: E402

NET = 10


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sortie", default="resultats_derive")
    a = ap.parse_args()
    from derive_nuit_ask import charger_les_deux
    import fondamental as FD
    bid, ask = charger_les_deux("2020-06-01")
    D, y, fr_ = FD.charger("2018-01-01")
    y.setdefault("or", D["close"])
    if len(fr_) < 4:
        raise SystemExit(f"Fondamental incomplet (FRED {len(fr_)} séries) : test arrêté plutôt que faussé.")
    compo = FD.composite_quotidien(y, fr_)
    X = S.preparer(bid, compo)
    bid, ask = bid.loc[X.index], ask.loc[X.index]
    T = X.index
    c, score = compo.sort_index(), X["score"]
    ny = T.tz_convert(S.NY)
    bloque = ((ny.weekday < 5) & (ny.hour == 8)) | (np.array([x in FOMC for x in ny.date]) & np.isin(ny.hour, [13, 14]))
    ts = lambda v: pd.Timestamp(f"{v}-01-01", tz="UTC")
    dep, fin = T >= ts(2022), T[-1]
    mois = lambda u, v: (min(ts(v), fin) - ts(u)).days / 30.44
    ach = X["signal"] & dep
    ven = ((X["regime"] == "baisse") & (X["clot_veille"] < X["s200"]) & (X["pente_h4"] < 0)
           & (X["close"] < bid["low"].rolling(S.N_CASSURE).min().shift(1)) & dep)
    vrai = pd.Series(True, index=T)
    F = {"**Fonda ET technique (ta règle)**": (score >= NET, score <= -NET), "Technique seule": (vrai, vrai),
         "Technique, fonda pas contre": (score > -NET, score < NET), "Technique + signe du score (version du terminal)": (score > 0, score < 0)}

    def trades(fa, fv):
        A = S.net(S.simuler(X, bid, ask, signal=ach & fa, bloque=bloque))
        A = A[A["issue"] != "en cours"].assign(sens=1)
        V = vendre(X, bid, ask, ven & fv, bloque)
        return pd.concat([A, V.assign(sens=-1)] if len(V) else [A]).sort_values("t")
    L = ["# Acheter et vendre : fondamental et technique dans le même sens", "",
         f"Or, bougies 1 h du 01/01/2022 au {fin:%d/%m/%Y}, achat ASK / vente BID, frais de nuit et blocage des annonces compris. "
         f"Dernier score connu : {c.iloc[-1]:+.0f} le {c.index[-1]:%d/%m/%Y}. Score ≥ +10 : {(score[dep] >= NET).mean() * 100:.0f} % du temps, "
         f"≤ −10 : {(score[dep] <= -NET).mean() * 100:.0f} %."]
    P = [("2022", 2022, 2023), ("2023", 2023, 2024), ("2024", 2024, 2025), ("2025", 2025, 2026), ("2026", 2026, 2027),
         ("2022-2024", 2022, 2025), ("2025-2026", 2025, 2027), ("**2022-2026**", 2022, 2027)]
    res = {k: trades(*v) for k, v in F.items()}
    L += ["", "| Version | Sens | Trades | Gagnants | R par trade | **R par mois** | Profit factor | Creux max | Pertes d'affilée | t |", "|---|---|---|---|---|---|---|---|---|---|"]
    for nom, tr in res.items():
        for lib, s in (("achats", tr[tr["sens"] > 0]), ("ventes", tr[tr["sens"] < 0]), ("les deux", tr)):
            r = s["R"].to_numpy()
            if len(r) < 2:
                L.append(f"| {nom} | {lib} | {len(r)} | — | — | — | — | — | — | — |")
                continue
            per = -r[r < 0].sum()
            L.append(f"| {nom} | {lib} | {len(r)} | {(r > 0).mean() * 100:.0f} % | {f(r.mean())} | **{f(r.sum() / mois(2022, 2027))}** | "
                     f"{f(r[r > 0].sum() / per if per else np.nan, 2, False)} | {f(creux(r), 1, False)} R | {serie(r)} | {f(r.mean() / r.std(ddof=1) * np.sqrt(len(r)), 2, False)} |")
    L += ["", "## R par mois, année par année (trades)", "", "| Version | Sens | " + " | ".join(p[0] for p in P) + " |", "|---|---|" + "---|" * len(P)]
    for nom, tr in res.items():
        for lib, s in (("achats", tr[tr["sens"] > 0]), ("ventes", tr[tr["sens"] < 0]), ("les deux", tr)):
            cell = []
            for _n, u, v in P:
                r = s.loc[(s["t"] >= ts(u)) & (s["t"] < ts(v)), "R"]
                cell.append(f"{f(r.sum() / mois(u, v))} ({len(r)})" if len(r) else "—")
            L.append(f"| {nom} | {lib} | " + " | ".join(cell) + " |")
    # le code exact du terminal, par période
    tr = S.rejouer(X, bid, ask, bloque, ts(2022))
    tr = tr[tr["issue"] != "en cours"]
    L += ["", "## Le code du terminal (strategie.rejouer)", "", "| Période | Trades | Gagnants | R par trade | Total | Profit factor | Creux max | Pertes d'affilée |", "|---|---|---|---|---|---|---|---|"]
    for n_, u, v in P:
        r = tr.loc[(tr["t"] >= ts(u)) & (tr["t"] < ts(v)), "R"].to_numpy()
        per = -r[r < 0].sum()
        L.append(f"| {n_} | {len(r)} | {(r > 0).mean() * 100:.0f} % | {f(r.mean())} | {f(r.sum(), 1)} R | {f(r[r > 0].sum() / per if per else np.nan, 2, False)} | {f(creux(r), 1, False)} R | {serie(r)} |")
    pm = tr.groupby(tr["t"].dt.strftime("%Y-%m"))["R"].sum().reindex([str(p) for p in pd.period_range("2022-01", fin.strftime("%Y-%m"), freq="M")], fill_value=0)
    L += ["", f"Mois positifs : {(pm > 0).sum()}, négatifs : {(pm < 0).sum()}, sans trade : {(pm == 0).sum()}. Pire mois {f(pm.min(), 1)} R, meilleur {f(pm.max(), 1)} R."]
    txt = "\n".join(L)
    Path(a.sortie).mkdir(exist_ok=True)
    (Path(a.sortie) / "test_deux_sens.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    main()
