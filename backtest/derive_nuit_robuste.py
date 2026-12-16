#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DÉRIVE DE NUIT : PEUT-ON EN FAIRE UNE STRATÉGIE SOLIDE ?
========================================================

Suite de derive_nuit.py. La nuit (achat 18 h → revente 8 h New York) a un vrai avantage sur le jour, mais perd quand
l'or baisse et 2013 aurait vidé un compte à 2 % de risque. On teste ici, avec des règles FIXÉES À L'AVANCE :

  A. des filtres de tendance simples (connus du marché, pas inventés pour coller aux données) :
       - aucun filtre ;
       - l'or au-dessus de sa moyenne 200 jours ;
       - l'or au-dessus de sa moyenne 50 jours ET cette moyenne monte (sur 10 jours) ;
       - l'or au-dessus de son prix d'il y a 3 mois (63 séances) ;
  B. la jambe opposée : VENDRE le jour (8 h → 17 h New York), puisque le jour perd beaucoup sur 19 ans ;
  C. la robustesse des horaires : entrée 18/19/20 h, sortie 7/8/9 h (si seul 18 h → 8 h marche, c'est un hasard) ;
  D. un coût doublé (0,80 $) : à la réouverture de 18 h, l'écart achat-vente est souvent large chez les courtiers ;
  E. le risque par trade (0,5 %, 1 %, 2 %) : pire baisse du compte, intérêts composés.

Méthode anti-triche : la variante retenue est choisie sur 2008-2016 SEULEMENT (critère : total en R divisé par la pire
baisse en R), puis jugée sur 2017-2026, que le choix n'a pas vu. Les filtres utilisent la clôture de 17 h New York de
la veille de l'entrée (aucune information future).

Lancement : python backtest/derive_nuit_robuste.py  (ou --demo)
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from derive_nuit import BAISSES, NY, atr, charger, demo, f, log  # noqa: E402

COUT = 0.40
COUPURE = "2017-01-01"          # avant : choix ; après : jugement


# ---------------------------------------------------------------- trades
def jambe(h1, h_in, h_out, sens=1, cout=COUT):
    """sens=+1 achat, −1 vente. Entrée à l'ouverture de la bougie h_in (New York), sortie à l'ouverture de h_out."""
    loc = h1.index.tz_convert(NY)
    a = atr(h1).shift(1).to_numpy()
    O, H, L = (h1[c].to_numpy() for c in ("open", "high", "low"))
    T = h1.index
    out = []
    for i0 in np.flatnonzero(loc.hour == h_in):
        t0 = loc[i0]
        nuit = h_out < h_in
        if nuit and t0.weekday() == 4:                  # vendredi soir : fermé
            continue
        cible = (t0.normalize() + pd.Timedelta(days=1 if nuit else 0)).replace(hour=h_out).tz_convert("UTC")
        i1 = T.searchsorted(cible)
        if i1 >= len(T) or i1 - i0 < 3 or i1 - i0 > 20 or not np.isfinite(a[i0]) or a[i0] <= 0:
            continue
        if abs((T[i1] - cible).total_seconds()) > 3600:
            continue
        e, r = O[i0], 2 * a[i0]
        if sens > 0:
            sortie = e - r if (L[i0:i1] <= e - r).any() else O[i1]
        else:
            sortie = e + r if (H[i0:i1] >= e + r).any() else O[i1]
        out.append({"t": T[i0], "R": (sens * (sortie - e) - cout) / r})
    return pd.DataFrame(out).set_index("t")["R"]


# ---------------------------------------------------------------- filtres (clôture 17 h New York de la veille)
def seance(idx):
    """Clé de séance : une séance va de 18 h à 17 h New York ; on la date du jour où elle se termine."""
    return (idx.tz_convert(NY) + pd.Timedelta(hours=6)).tz_localize(None).normalize()


def filtres(h1):
    c = h1["close"].groupby(seance(h1.index)).last()
    s50, s200 = c.rolling(50).mean(), c.rolling(200).mean()
    f = pd.DataFrame({
        "aucun": True,
        "sma200": c > s200,
        "sma50": (c > s50) & (s50 > s50.shift(10)),
        "mom3m": c > c.shift(63),
    }, index=c.index)
    f.loc[s200.isna(), ["sma200"]] = False
    return f.shift(1).fillna(False).astype(bool), c     # valeur connue à l'ouverture de la séance


def appliquer(tr, filt, col):
    return tr[filt[col].reindex(seance(tr.index)).fillna(False).to_numpy()]


# ---------------------------------------------------------------- mesures
def mesure(r, d0=None, d1=None, risque=1.0):
    if d0 is not None:
        r = r[(r.index >= pd.Timestamp(d0, tz="UTC")) & (r.index < pd.Timestamp(d1, tz="UTC"))]
    if len(r) < 5:
        return None
    cum = r.cumsum()
    dd_r = (cum - cum.cummax().clip(lower=0)).min()
    eq = (1 + risque / 100 * r).cumprod()
    dd_pct = ((eq / eq.cummax().clip(lower=1)) - 1).min() * 100
    ans = max((r.index[-1] - r.index[0]).days / 365.25, 0.25)
    mois = r.groupby(r.index.tz_convert(NY).tz_localize(None).to_period("M")).sum()
    an = r.groupby(r.index.year).sum()
    return {"n": len(r), "tot": r.sum(), "moy": r.mean(), "dd": dd_r, "ratio": r.sum() / abs(dd_r) if dd_r < 0 else np.inf,
            "an_r": r.sum() / ans, "mois_pos": (mois > 0).mean() * 100, "an_pos": (an > 0).sum(), "an_n": len(an),
            "pire_an": an.min(), "dd_pct": dd_pct, "cagr": (eq.iloc[-1] ** (1 / ans) - 1) * 100}


def ligne(nom, m):
    if not m:
        return f"| {nom} | — | — | — | — | — | — |"
    return (f"| {nom} | {m['n']} | {f(m['tot'], 1, u=' R')} | {f(m['an_r'], 1, u=' R')} | {f(m['dd'], 1, u=' R')} | "
            f"**{f(m['ratio'], 2, False)}** | {m['an_pos']}/{m['an_n']} |")


ENTETE = ["| Variante | Trades | Total | Par an | Pire baisse | Total ÷ pire baisse | Années gagnantes |",
          "|---|---|---|---|---|---|---|"]


# ---------------------------------------------------------------- rapport
def rapport(h1):
    log("Calcul des trades…")
    filt, _c = filtres(h1)
    nuit = jambe(h1, 18, 8, +1)
    jour_v = jambe(h1, 8, 17, -1)
    cand = {
        "Nuit, aucun filtre": nuit,
        "Nuit, or > moyenne 200 j": appliquer(nuit, filt, "sma200"),
        "Nuit, or > moyenne 50 j montante": appliquer(nuit, filt, "sma50"),
        "Nuit, or > prix d'il y a 3 mois": appliquer(nuit, filt, "mom3m"),
        "Vente le jour, aucun filtre": jour_v,
        "Vente le jour, or < moyenne 200 j": jour_v[~filt["sma200"].reindex(seance(jour_v.index)).fillna(True).to_numpy()],
    }
    # combinaisons : nuit filtrée + vente le jour (deux jambes indépendantes, risque par jambe)
    cand["Nuit > moy. 200 j + vente le jour"] = pd.concat([cand["Nuit, or > moyenne 200 j"], jour_v]).sort_index()

    d0, coupe, d9 = "2000-01-01", COUPURE, "2100-01-01"
    L = ["# Dérive de nuit : peut-on en faire une stratégie solide ?", "",
         f"Bougies 1 heure Dukascopy de {h1.index[0]:%m/%Y} à {h1.index[-1]:%m/%Y}. Stop de secours à 2 ATR H1, coût 0,40 $ par aller-retour. "
         "1 R = la perte si le stop est touché. **Choix sur 2008-2016, jugement sur 2017-2026** (années que le choix n'a pas vues). "
         "Les filtres sont fixés à l'avance et utilisent la clôture de la veille.", ""]

    # A + B : choix
    L += ["## 1. Choix sur 2008-2016", "", *ENTETE]
    choix = {}
    for nom, r in cand.items():
        m = mesure(r, d0, coupe)
        choix[nom] = m
        L.append(ligne(nom, m))
    elig = {k: v for k, v in choix.items() if v and v["n"] >= 300}
    garde = max(elig, key=lambda k: elig[k]["ratio"])
    L += ["", f"Variante retenue par le critère fixé à l'avance (total ÷ pire baisse, au moins 300 trades) : **{garde}**.", ""]

    # jugement
    L += ["## 2. Jugement sur 2017-2026 (hors échantillon)", "", *ENTETE]
    juge = {}
    for nom, r in cand.items():
        juge[nom] = mesure(r, coupe, d9)
        L.append(ligne(("➜ " if nom == garde else "") + nom, juge[nom]))
    L.append("")

    # baisses de l'or
    L += ["## 3. Quand l'or baisse (en R)", "",
          "| Variante | " + " | ".join(n.split(" (")[0] for n, _a, _b in BAISSES) + " |",
          "|---|" + "---|" * len(BAISSES)]
    for nom, r in cand.items():
        cel = []
        for _n, a, b in BAISSES:
            m = mesure(r, a, b)
            cel.append(f(m["tot"], 1, u=" R") if m else "0 trade")
        L.append(f"| {nom} | " + " | ".join(cel) + " |")
    L.append("")

    # C : horaires
    log("Grille des horaires…")
    L += ["## 4. Robustesse des horaires (variante de nuit retenue, toute la période, total en R)", "",
          "| Entrée \\ sortie | 7 h | 8 h | 9 h |", "|---|---|---|---|"]
    filt_garde = "sma200" if "200" in garde else "sma50" if "50" in garde else "mom3m" if "3 mois" in garde else None
    grille = []
    for hi in (18, 19, 20):
        cel = []
        for ho in (7, 8, 9):
            r = jambe(h1, hi, ho, +1)
            if filt_garde:
                r = appliquer(r, filt, filt_garde)
            m = mesure(r)
            grille.append(m["tot"])
            cel.append(f(m["tot"], 0, u=" R"))
        L.append(f"| {hi} h | " + " | ".join(cel) + " |")
    L += ["", f"({'avec le filtre de la variante retenue' if filt_garde else 'sans filtre'} ; "
          f"{sum(g > 0 for g in grille)} combinaisons gagnantes sur 9)", ""]

    # D : coût doublé
    r2 = jambe(h1, 18, 8, +1, cout=0.80)
    if filt_garde:
        r2 = appliquer(r2, filt, filt_garde)
    m1, m2 = mesure(cand[garde]), mesure(r2)
    if "Vente" not in garde and m1 and m2:
        L += ["## 5. Coût doublé (0,80 $ au lieu de 0,40 $)", "",
              f"Variante retenue, toute la période : {f(m1['tot'], 1, u=' R')} avec 0,40 $ → **{f(m2['tot'], 1, u=' R')}** avec 0,80 $.", ""]

    # E : risque
    L += ["## 6. Combien risquer par trade (variante retenue, intérêts composés)", "",
          "| Risque par trade | Toute la période : par an | Pire baisse du compte | 2017-2026 : par an | Pire baisse 2017-2026 |",
          "|---|---|---|---|---|"]
    for rq in (0.5, 1.0, 2.0):
        a, b = mesure(cand[garde], risque=rq), mesure(cand[garde], coupe, d9, risque=rq) or {}
        L.append(f"| {str(rq).replace('.', ',')} % | {f(a['cagr'], 1, u=' %')} | {f(a['dd_pct'], 0, u=' %')} | "
                 f"{f(b.get('cagr'), 1, u=' %')} | {f(b.get('dd_pct'), 0, u=' %')} |")
    L.append("")

    # verdict
    j, c0 = juge[garde], choix[garde]
    base = juge["Nuit, aucun filtre"]
    tient = bool(j) and j["tot"] > 0 and j["ratio"] >= 0.5 * c0["ratio"]
    L += ["## Verdict", "",
          f"- Choisie sur 2008-2016 : {f(c0['tot'], 1, u=' R')}, ratio {f(c0['ratio'], 2, False)}.",
          f"- Sur 2017-2026 qu'elle n'a pas vus : {f(j['tot'], 1, u=' R') if j else '—'}, ratio {f(j['ratio'], 2, False) if j else '—'} "
          f"(sans filtre : {f(base["tot"], 1, u=" R") if base else "—"}).",
          f"- Horaires voisins gagnants : {sum(g > 0 for g in grille)} sur 9.", ""]
    if tient and sum(g > 0 for g in grille) >= 7:
        L.append("La variante retenue tient hors échantillon et ne dépend pas d'un horaire précis : c'est le meilleur candidat "
                 "trouvé. Il reste à la suivre en direct, petit (0,5 % de risque), plusieurs mois, avant d'y croire.")
    elif tient:
        L.append("La variante tient hors échantillon, mais dépend trop des horaires exacts : prudence, l'avantage est fragile.")
    else:
        L.append("La variante choisie sur le passé ne tient pas sur les années qu'elle n'a pas vues : le filtre ne fait pas une "
                 "stratégie solide.")
    L += ["", "Mesure du passé, pas une promesse. Les écarts de prix réels à 18 h et les glissements peuvent coûter plus que prévu."]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--debut", default="2008-01-01")
    ap.add_argument("--sortie", default="resultats_derive")
    a = ap.parse_args()
    h1 = demo() if a.demo else charger(a.debut, Path("backtest/.donnees_h1"))
    txt = rapport(h1)
    Path(a.sortie).mkdir(exist_ok=True)
    (Path(a.sortie) / "derive_nuit_robuste.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    sys.exit(main())
