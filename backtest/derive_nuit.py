#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DÉRIVE DE NUIT DE L'OR : TIENT-ELLE QUAND L'OR BAISSE ?
=======================================================

Règle (identique au récap sur 2 ans) : achat à 18 h New York (réouverture), revente à 8 h New York, stop de secours
à 2 ATR H1 sous l'entrée. Coût 0,40 $ par aller-retour, pas de financement (la position ne passe pas 17 h New York).

Question : son avance sur 2024-2026 vient-elle d'un vrai effet « la nuit » ou simplement de la hausse de l'or ?
Trois contrôles, sur toute l'histoire disponible (bougies 1 heure Dukascopy, 2008 → aujourd'hui) :
  1. année par année, et sur les périodes où l'or a baissé (2008, 2013-2015, 2022) ;
  2. la même règle le JOUR (achat 8 h New York, revente 17 h) : si la nuit bat le jour même quand l'or baisse,
     l'effet est réel ; si les deux suivent juste l'or, c'est de la hausse déguisée ;
  3. la variation de l'or sur la même période, pour comparer.

Lancement : python backtest/derive_nuit.py  (ou --demo pour un essai hors ligne)
"""
import argparse
import concurrent.futures as cf
import lzma
import sys
import time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import requests

URL = "https://datafeed.dukascopy.com/datafeed/XAUUSD/{y}/{m:02d}/BID_candles_hour_1.bi5"   # mois numérotés depuis 0
COUT = 0.40
RISQUE_PCT = 2.0
NY = "America/New_York"
BAISSES = [("Krach 2008 (mars → oct. 2008)", "2008-03-17", "2008-10-24"),
           ("Marché baissier 2013-2015 (oct. 2012 → déc. 2015)", "2012-10-05", "2015-12-17"),
           ("Baisse 2022 (mars → oct. 2022)", "2022-03-08", "2022-11-03")]


def log(*a):
    print(*a, flush=True)


def un_mois(y, m, dossier, session):
    f = dossier / f"h1_{y}{m:02d}.bi5"
    courant = (y, m) >= (date.today().year, date.today().month)
    if f.exists() and not courant:
        return f
    for essai in range(6):
        try:
            r = session.get(URL.format(y=y, m=m - 1), timeout=(15, 90))
            if r.status_code == 404:
                return None
            r.raise_for_status()
            f.write_bytes(r.content)
            return f
        except Exception as e:
            err = e
            time.sleep(5 * (essai + 1))
    log(f"  échec {y}-{m:02d} : {type(err).__name__}")
    return None


def lire(f, y, m):
    brut = f.read_bytes()
    if not brut:
        return None
    data = lzma.decompress(brut)
    n = len(data) // 24
    if not n:
        return None
    ent = np.frombuffer(data[:n * 24], dtype=">i4").reshape(n, 6)
    vol = np.frombuffer(data[:n * 24], dtype=">f4").reshape(n, 6)[:, 5]
    base = pd.Timestamp(year=y, month=m, day=1, tz="UTC")
    t = base + pd.to_timedelta(ent[:, 0].astype(np.int64), unit="s")
    return pd.DataFrame({"t": t, "a": ent[:, 1], "b": ent[:, 2], "c": ent[:, 3], "d": ent[:, 4], "vol": vol})


def charger(debut, dossier):
    dossier.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0 (backtest terminal-or)"
    mois = [(p.year, p.month) for p in pd.period_range(debut, pd.Timestamp.today(), freq="M")]
    log(f"Bougies 1 heure Dukascopy : {len(mois)} mois à charger…")
    with cf.ThreadPoolExecutor(4) as ex:
        fichiers = dict(zip(mois, ex.map(lambda ym: un_mois(ym[0], ym[1], dossier, s), mois)))
    blocs = [b for (y, m), f in sorted(fichiers.items()) if f for b in [lire(f, y, m)] if b is not None]
    if not blocs:
        raise SystemExit("Aucune bougie lisible.")
    df = pd.concat(blocs)
    px = df[["a", "b", "c", "d"]].to_numpy(float).copy()
    med = np.median(px[:, 0])
    div = next(d for d in (1000, 100, 10, 1) if 200 <= med / d <= 10000)
    px /= div

    def coh(o):
        op, hi, lo, cl = (px[:, k] for k in o)
        return np.mean((lo <= np.minimum(op, cl) + 1e-9) & (hi >= np.maximum(op, cl) - 1e-9))
    ordre = max([(0, 3, 2, 1), (0, 1, 2, 3)], key=coh)
    out = pd.DataFrame({"open": px[:, ordre[0]], "high": px[:, ordre[1]], "low": px[:, ordre[2]], "close": px[:, ordre[3]],
                        "vol": df["vol"].to_numpy()}, index=pd.DatetimeIndex(df["t"]))
    if (out["vol"] > 0).mean() > 0.2:
        out = out[out["vol"] > 0]
    out = out[~out.index.duplicated()].sort_index()
    manquants = [f"{y}-{m:02d}" for (y, m), f in fichiers.items() if not f]
    log(f"  {len(out):,} bougies de {out.index[0]:%Y-%m-%d} à {out.index[-1]:%Y-%m-%d} (diviseur {div}, cohérence {coh(ordre):.1%})"
        + (f" ; mois manquants : {', '.join(manquants)}" if manquants else ""))
    return out


def demo():
    rng = np.random.default_rng(3)
    idx = pd.date_range("2012-01-02", "2016-01-01", freq="1h", tz="UTC")
    ny = idx.tz_convert(NY)
    idx = idx[~((ny.weekday == 5) | ((ny.weekday == 4) & (ny.hour >= 17)) | ((ny.weekday == 6) & (ny.hour < 18)))]
    cl = 1600 + np.cumsum(rng.normal(-0.01, 2.0, len(idx)))
    op = np.r_[cl[0], cl[:-1]]
    return pd.DataFrame({"open": op, "high": np.maximum(op, cl) + 1, "low": np.minimum(op, cl) - 1, "close": cl, "vol": 1.0}, index=idx)


def atr(df, n=14):
    pc = df["close"].shift(1)
    tr = pd.concat([df["high"] - df["low"], (df["high"] - pc).abs(), (df["low"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def jambe(h1, h_entree, h_sortie, nom):
    """Achat à h_entree (heure de New York), revente à h_sortie (le même jour, ou le lendemain si h_sortie < h_entree)."""
    loc = h1.index.tz_convert(NY)
    a = atr(h1).shift(1).to_numpy()            # ATR de la dernière bougie terminée
    O, L = h1["open"].to_numpy(), h1["low"].to_numpy()
    heure = loc.hour
    entrees = np.flatnonzero(heure == h_entree)
    T = h1.index
    out = []
    for i0 in entrees:
        t0 = loc[i0]
        if t0.weekday() == 4 and h_entree >= 17:         # vendredi soir : marché fermé
            continue
        cible = (t0.normalize() + pd.Timedelta(days=1 if h_sortie < h_entree else 0)).replace(hour=h_sortie)
        if t0.weekday() == 6 and h_sortie < h_entree:      # réouverture du dimanche soir → lundi matin
            pass
        i1 = T.searchsorted(cible.tz_convert("UTC"))
        if i1 >= len(T) or i1 - i0 < 3 or i1 - i0 > 20 or not np.isfinite(a[i0]) or a[i0] <= 0:
            continue
        if abs((T[i1] - cible.tz_convert("UTC")).total_seconds()) > 3600:
            continue
        e, risque = O[i0], 2 * a[i0]
        stop = e - risque
        touche = np.flatnonzero(L[i0:i1] <= stop)
        sortie = stop if len(touche) else O[i1]
        out.append({"t": T[i0], "R": (sortie - e - COUT) / risque, "brut": sortie - e})
    df = pd.DataFrame(out).set_index("t")
    log(f"  {nom} : {len(df)} trades")
    return df


def bilan(tr, d0, d1, prix):
    x = tr[(tr.index >= d0) & (tr.index < d1)]
    if x.empty:
        return None
    mois = x["R"].groupby(x.index.tz_convert(NY).tz_localize(None).to_period("M")).sum() * RISQUE_PCT
    p = prix[(prix.index >= d0) & (prix.index < d1)]
    return {"n": len(x), "moy": x["R"].mean(), "tot": x["R"].sum(), "gagn": (x["R"] > 0).mean() * 100,
            "mois": mois.mean(), "mois_pos": (mois > 0).mean() * 100, "pire": mois.min(),
            "or": (p.iloc[-1] / p.iloc[0] - 1) * 100 if len(p) > 1 else None, "brut": x["brut"].sum()}


def f(v, d=1, s=True, u=""):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return "—"
    t = f"{v:+.{d}f}" if s else f"{v:.{d}f}"
    return t.replace(".", ",").replace("-", "−") + u


def rapport(h1):
    log("Calcul des deux jambes…")
    nuit = jambe(h1, 18, 8, "Nuit (18 h → 8 h New York)")
    jour = jambe(h1, 8, 17, "Jour (8 h → 17 h New York)")
    prix = h1["close"]
    L = ["# Dérive de nuit de l'or : tient-elle quand l'or baisse ?", "",
         f"Bougies 1 heure Dukascopy de {h1.index[0]:%m/%Y} à {h1.index[-1]:%m/%Y}. Règle : achat 18 h New York, revente 8 h New York, "
         f"stop de secours 2 ATR H1, coût {str(COUT).replace(".", ",")}0 $ par aller-retour. À {RISQUE_PCT:.0f} % de risque, +1 R = +{RISQUE_PCT:.0f} % du compte. "
         "En comparaison : la même règle le **jour** (achat 8 h, revente 17 h New York).", ""]

    def tableau(lignes, titre):
        out = [f"## {titre}", "",
               "| Période | L'or | Nuit : trades | Nuit : mois moyen | Nuit : mois gagnants | Nuit : total | Jour : mois moyen | Jour : total |",
               "|---|---|---|---|---|---|---|---|"]
        for nom, d0, d1 in lignes:
            a, b = bilan(nuit, d0, d1, prix), bilan(jour, d0, d1, prix)
            if not a:
                continue
            out.append(f"| {nom} | {f(a['or'], 0, u=' %')} | {a['n']} | **{f(a['mois'], 2, u=' %')}** | {f(a['mois_pos'], 0, False, ' %')} | "
                       f"{f(a['tot'], 1, u=' R')} | {f(b['mois'], 2, u=' %') if b else '—'} | {f(b['tot'], 1, u=' R') if b else '—'} |")
        return out + [""]

    tz = lambda s: pd.Timestamp(s, tz="UTC")
    L += tableau([(n, tz(a), tz(b)) for n, a, b in BAISSES], "Quand l'or baisse")
    ans = range(h1.index[0].year, h1.index[-1].year + 1)
    L += tableau([(str(y), tz(f"{y}-01-01"), tz(f"{y + 1}-01-01")) for y in ans], "Année par année")
    tout = (tz("1990-01-01"), tz("2100-01-01"))
    L += tableau([("Toute la période", *tout), ("2 derniers ans (12/2024 → 11/2026)", tz("2024-12-01"), tz("2026-12-01"))], "Ensemble")

    # verdict automatique
    bas = [(bilan(nuit, tz(a), tz(b), prix), bilan(jour, tz(a), tz(b), prix)) for _n, a, b in BAISSES]
    bas = [(a, b) for a, b in bas if a and b]
    gagne_baisse = sum(1 for a, _ in bas if a["tot"] > 0)
    bat_jour = sum(1 for a, b in bas if a["tot"] > b["tot"])
    an = [(bilan(nuit, tz(f"{y}-01-01"), tz(f"{y + 1}-01-01"), prix)) for y in ans]
    an = [x for x in an if x and x["n"] > 100]
    an_pos = sum(1 for x in an if x["tot"] > 0)
    L += ["## Verdict", "",
          f"- Périodes de baisse de l'or où la nuit reste gagnante : **{gagne_baisse} sur {len(bas)}**.",
          f"- Périodes de baisse où la nuit fait mieux que le jour : **{bat_jour} sur {len(bas)}**.",
          f"- Années gagnantes pour la nuit : **{an_pos} sur {len(an)}**.", ""]
    if bas and gagne_baisse == len(bas):
        L.append("La nuit gagne même quand l'or baisse : l'effet ne vient pas seulement de la hausse de l'or. Reste à le confirmer en direct, "
                 "petit, avant d'y croire.")
    elif bas and bat_jour == len(bas):
        L.append("Quand l'or baisse, la nuit perd ou stagne, mais toujours moins que le jour : il y a un vrai écart entre nuit et jour, "
                 "mais pas assez pour gagner seule dans un marché baissier. À n'utiliser que quand l'or est en tendance haussière "
                 "(c'est ce que mesure le détecteur de régime, rubrique TREND).")
    else:
        L.append("La nuit ne tient pas quand l'or baisse : son avance sur 2024-2026 vient surtout de la hausse de l'or. "
                 "Ce n'est pas une stratégie à jouer seule.")
    L += ["", "Mesure du passé, pas une promesse. Une stratégie qui n'achète jamais dépend du sens du marché : "
          "le vrai test est sa tenue dans les années de baisse."]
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
    (Path(a.sortie) / "derive_nuit.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    sys.exit(main())
