#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RÉGIME + FONDAMENTAL + TECHNIQUE : UNE STRATÉGIE SOLIDE ?
=========================================================

Trois couches, chacune avec un rôle clair :
  1. RÉGIME (le même détecteur que le terminal, rubrique TREND) : tendance haussière → achats seulement ;
     tendance baissière → ventes seulement ; range ou transition → on ne fait rien.
  2. FONDAMENTAL (le même composite que le terminal, taux réels, dollar, inflation, courbe, risque… rejoué jour par
     jour) : deux réglages, « pas contre » (on refuse un achat si le composite est ≤ −10) ou « confirme » (on
     n'achète que si le composite est ≥ +10 ; l'inverse pour les ventes).
  3. TECHNIQUE (le moment d'entrer) : repli (RSI 2 jours sous 15 pour un achat, au-dessus de 85 pour une vente)
     ou cassure (clôture au-delà du plus haut/plus bas de 20 jours).

Sortie : stop à 2 ATR(20), objectif à 2 R, ou après 20 séances, ou dès que le régime ou le fondamental passe
franchement contre. Une seule position à la fois. Entrée à l'ouverture du lendemain du signal (aucune information
future). Coûts : 0,40 $ d'écart par aller-retour + 5 %/an de financement par nuit tenue.

On compare chaque couche ajoutée à la précédente : technique seule → + régime → + fondamental. Si une couche
n'améliore pas les résultats sur des années qu'elle n'a pas vues, elle ne sert à rien.

Méthode anti-triche : 10 variantes fixées à l'avance ; choix sur 2008-2016 (total ÷ pire baisse, au moins 40 trades),
jugement sur 2017-2026. Lancement : python backtest/strategie_combinee.py  (ou --demo)
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import fondamental as FD  # noqa: E402  (charge aussi le moteur fondamental du terminal)
import recherche as BT  # noqa: E402

sys.path.insert(1, str(ICI.parent))
import regime as RG  # noqa: E402

COUPURE = pd.Timestamp("2017-01-01")
DEBUT_TRADES = pd.Timestamp("2008-01-01")
SEUIL = 10
BAISSES = [("Krach 2008", "2008-03-17", "2008-10-24"), ("Marché baissier 2013-2015", "2012-10-05", "2015-12-17"),
           ("Baisse 2022", "2022-03-08", "2022-11-03")]


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def fx(v, d=1, s=True, u=""):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return "—"
    t = f"{v:+.{d}f}" if s else f"{v:.{d}f}"
    return t.replace(".", ",").replace("-", "−") + u


# ---------------------------------------------------------------- moteur
def backtest(D, reg, fond, regime, fonda, timing, cout=1.0, k_stop=2.0, tp_r=2.0, jours_max=20, seuil_rsi=15,
             debut=None, rng=None, p_hasard=0.1):
    """regime : bool. fonda : None, 'pas_contre' ou 'confirme'. timing : 'repli', 'cassure' ou 'hasard' (entrée tirée
    au sort avec la probabilité p_hasard, dans le sens du régime : sert de témoin pour mesurer ce qu'apporte le repli)."""
    o, h, l, cl = (D[x].to_numpy() for x in ("open", "high", "low", "close"))
    a = BT.atr(D, 20).to_numpy()
    r2 = BT.rsi(D["close"], 2).to_numpy()
    hh = D["high"].rolling(20).max().shift(1).to_numpy()
    ll = D["low"].rolling(20).min().shift(1).to_numpy()
    N, out, i = len(D), [], 0
    i = max(D.index.searchsorted(debut if debut is not None else DEBUT_TRADES), 25)

    def permis(s, j):
        if regime and reg[j] != ("hausse" if s > 0 else "baisse"):
            return False
        if fonda:
            v = fond[j]
            if not np.isfinite(v):
                return fonda == "pas_contre"
            if fonda == "pas_contre" and v * s <= -SEUIL:
                return False
            if fonda == "confirme" and v * s < SEUIL:
                return False
        return True

    while i < N - 1:
        if not np.isfinite(a[i]):
            i += 1
            continue
        if timing == "repli":
            s = 1 if r2[i] < seuil_rsi else (-1 if r2[i] > 100 - seuil_rsi else 0)
        elif timing == "hasard":
            s = (1 if reg[i] == "hausse" else -1 if reg[i] == "baisse" else 0) if rng.random() < p_hasard else 0
        else:
            s = 1 if cl[i] > hh[i] else (-1 if cl[i] < ll[i] else 0)
        if not s or not permis(s, i):
            i += 1
            continue
        k = i + 1
        e, risque = o[k], k_stop * a[i]
        stop, cible = e - s * risque, e + s * tp_r * risque
        sortie, j = None, k
        while j < N:
            if (s > 0 and l[j] <= stop) or (s < 0 and h[j] >= stop):
                sortie = min(o[j], stop) if s > 0 else max(o[j], stop)
                break
            if (s > 0 and h[j] >= cible) or (s < 0 and l[j] <= cible):
                sortie = max(o[j], cible) if s > 0 else min(o[j], cible)
                break
            contre = (regime and reg[j] == ("baisse" if s > 0 else "hausse")) or \
                     (fonda and np.isfinite(fond[j]) and fond[j] * s <= -SEUIL)
            if contre or j - k >= jours_max:
                if j + 1 < N:
                    sortie, j = o[j + 1], j + 1
                else:
                    sortie = cl[j]
                break
            j += 1
        if sortie is None:
            sortie, j = cl[N - 1], N - 1
        out.append(BT.trade(D.index[k], s, e, sortie, risque, max(0, j - k), cout))
        i = j + 1
    if not out:
        return pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    df = pd.DataFrame(out)
    return pd.Series(df["R"].to_numpy(), index=pd.DatetimeIndex(df["t"]))


def mesure(r, d0=None, d1=None, risque=1.0):
    if d0 is not None:
        r = r[(r.index >= pd.Timestamp(d0)) & (r.index < pd.Timestamp(d1))]
    if len(r) < 3:
        return None
    cum = r.cumsum()
    dd = (cum - cum.cummax().clip(lower=0)).min()
    eq = (1 + risque / 100 * r).cumprod()
    ans = max((r.index[-1] - r.index[0]).days / 365.25, 0.5)
    an = r.groupby(r.index.year).sum()
    return {"n": len(r), "tot": r.sum(), "an_r": r.sum() / ans, "dd": dd, "gagn": (r > 0).mean() * 100,
            "ratio": r.sum() / abs(dd) if dd < 0 else float(r.sum() > 0) * 99, "an_pos": int((an > 0).sum()), "an_n": len(an),
            "dd_pct": ((eq / eq.cummax().clip(lower=1)) - 1).min() * 100, "cagr": (eq.iloc[-1] ** (1 / ans) - 1) * 100}


ENTETE = ["| Variante | Trades | Gagnants | Total | Par an | Pire baisse | Total ÷ pire baisse | Années gagnantes |",
          "|---|---|---|---|---|---|---|---|"]


def ligne(nom, m):
    if not m:
        return f"| {nom} | 0 | — | — | — | — | — | — |"
    return (f"| {nom} | {m['n']} | {fx(m['gagn'], 0, False, ' %')} | {fx(m['tot'], 1, u=' R')} | {fx(m['an_r'], 1, u=' R')} | "
            f"{fx(m['dd'], 1, u=' R')} | **{fx(m['ratio'], 2, False)}** | {m['an_pos']}/{m['an_n']} |")


VARIANTES = [
    ("Technique seule · repli", False, None, "repli"),
    ("Technique seule · cassure", False, None, "cassure"),
    ("Régime + repli", True, None, "repli"),
    ("Régime + cassure", True, None, "cassure"),
    ("Fondamental (confirme) + repli", False, "confirme", "repli"),
    ("Fondamental (confirme) + cassure", False, "confirme", "cassure"),
    ("Régime + fonda (pas contre) + repli", True, "pas_contre", "repli"),
    ("Régime + fonda (pas contre) + cassure", True, "pas_contre", "cassure"),
    ("Régime + fonda (confirme) + repli", True, "confirme", "repli"),
    ("Régime + fonda (confirme) + cassure", True, "confirme", "cassure"),
]


def rapport(D, compo):
    M = RG.mesures(D)
    reg = M["regime"].reindex(D.index).fillna("transition").to_numpy()
    fond = compo.reindex(D.index, method="ffill").shift(1).to_numpy() if compo is not None else np.full(len(D), np.nan)
    couverture = np.isfinite(fond[D.index >= DEBUT_TRADES]).mean() * 100
    rep = pd.Series(reg[D.index >= DEBUT_TRADES]).value_counts(normalize=True) * 100

    res = {}
    for nom, rg, fo, ti in VARIANTES:
        res[nom] = backtest(D, reg, fond, rg, fo, ti)
        log(f"  {nom} : {len(res[nom])} trades")

    d9 = pd.Timestamp("2100-01-01")
    L = ["# Régime + fondamental + technique : une stratégie solide ?", "",
         f"Or quotidien (Yahoo GC=F) de {D.index[0]:%m/%Y} à {D.index[-1]:%m/%Y}, trades à partir de 2008. Stop 2 ATR(20), objectif 2 R, "
         "20 séances maximum, sortie si le régime ou le fondamental passe contre. Coûts : 0,40 $ + financement de nuit. "
         "**Choix sur 2008-2016, jugement sur 2017-2026.**", "",
         f"Fondamental disponible sur {couverture:.0f} % des jours. Régimes depuis 2008 : "
         + ", ".join(f"{RG.LIB.get(k, k).lower()} {v:.0f} %" for k, v in rep.items()) + ".", ""]

    L += ["## 1. Choix sur 2008-2016", "", *ENTETE]
    choix = {n: mesure(r, DEBUT_TRADES, COUPURE) for n, r in res.items()}
    L += [ligne(n, m) for n, m in choix.items()]
    elig = {n: m for n, m in choix.items() if m and m["n"] >= 40}
    garde = max(elig, key=lambda n: elig[n]["ratio"]) if elig else VARIANTES[0][0]
    L += ["", f"Retenue par le critère fixé à l'avance (total ÷ pire baisse, au moins 40 trades) : **{garde}**.", ""]

    L += ["## 2. Jugement sur 2017-2026 (années que le choix n'a pas vues)", "", *ENTETE]
    juge = {n: mesure(r, COUPURE, d9) for n, r in res.items()}
    L += [ligne(("➜ " if n == garde else "") + n, m) for n, m in juge.items()]
    L.append("")

    L += ["## 3. Ce que chaque couche apporte (toute la période, total ÷ pire baisse)", "",
          "| Moment d'entrée | Technique seule | + régime | + régime + fonda (pas contre) | + régime + fonda (confirme) |", "|---|---|---|---|---|"]
    for ti, lib in (("repli", "Repli"), ("cassure", "Cassure")):
        cel = []
        for nom in (f"Technique seule · {ti}", f"Régime + {ti}", f"Régime + fonda (pas contre) + {ti}", f"Régime + fonda (confirme) + {ti}"):
            m = mesure(res[nom])
            cel.append(f"{fx(m['ratio'], 2, False)} ({fx(m['tot'], 0, u=' R')})" if m else "—")
        L.append(f"| {lib} | " + " | ".join(cel) + " |")
    L.append("")

    L += ["## 4. Quand l'or baisse (en R)", "", "| Variante | " + " | ".join(n for n, _a, _b in BAISSES) + " |",
          "|---|" + "---|" * len(BAISSES)]
    for n, r in res.items():
        L.append(f"| {n} | " + " | ".join((lambda m: fx(m["tot"], 1, u=" R") if m else "0 trade")(mesure(r, a, b)) for _n, a, b in BAISSES) + " |")
    L.append("")

    # robustesse de la retenue
    rg, fo, ti = next((v[1], v[2], v[3]) for v in VARIANTES if v[0] == garde)
    L += ["## 5. Robustesse de la variante retenue (toute la période)", "",
          "| Réglage | Trades | Total | Total ÷ pire baisse |", "|---|---|---|---|"]
    voisins = [("Réglage de base (stop 2 ATR, objectif 2 R)", {}), ("Coûts doublés", {"cout": 2.0}),
               ("Stop 1,5 ATR", {"k_stop": 1.5}), ("Stop 3 ATR", {"k_stop": 3.0}),
               ("Objectif 1,5 R", {"tp_r": 1.5}), ("Objectif 3 R", {"tp_r": 3.0}), ("10 séances maximum", {"jours_max": 10})]
    ok = 0
    for lib, kw in voisins:
        m = mesure(backtest(D, reg, fond, rg, fo, ti, **kw))
        ok += bool(m and m["tot"] > 0)
        L.append(f"| {lib} | {m['n'] if m else 0} | {fx(m['tot'], 1, u=' R') if m else '—'} | {fx(m['ratio'], 2, False) if m else '—'} |")
    L += ["", f"{ok} réglages gagnants sur {len(voisins)}.", ""]

    L += ["## 6. Combien risquer par trade (variante retenue, intérêts composés)", "",
          "| Risque par trade | Par an (toute la période) | Pire baisse du compte | Par an 2017-2026 | Pire baisse 2017-2026 |", "|---|---|---|---|---|"]
    for rq in (0.5, 1.0, 2.0):
        a, b = mesure(res[garde], risque=rq), mesure(res[garde], COUPURE, d9, risque=rq) or {}
        if a:
            L.append(f"| {str(rq).replace('.', ',')} % | {fx(a['cagr'], 1, u=' %')} | {fx(a['dd_pct'], 0, u=' %')} | "
                     f"{fx(b.get('cagr'), 1, u=' %')} | {fx(b.get('dd_pct'), 0, u=' %')} |")
    L.append("")

    c0, j = choix.get(garde), juge.get(garde)
    tient = bool(c0 and j) and j["tot"] > 0 and j["ratio"] >= 0.4 * c0["ratio"]
    L += ["## Verdict", "",
          f"- Retenue sur 2008-2016 : {fx(c0['tot'], 1, u=' R') if c0 else '—'} (ratio {fx(c0['ratio'], 2, False) if c0 else '—'}).",
          f"- Sur 2017-2026, non vues : {fx(j['tot'], 1, u=' R') if j else '—'} (ratio {fx(j['ratio'], 2, False) if j else '—'}, "
          f"{j['n'] if j else 0} trades).",
          f"- Réglages voisins gagnants : {ok} sur {len(voisins)}.", ""]
    if tient and ok >= 6:
        L.append("La variante tient sur des années qu'elle n'a pas vues et ne dépend pas d'un réglage précis : c'est un candidat "
                 "sérieux. Prochaine étape : la suivre en direct, petit (0,5 % de risque), avant d'y engager plus.")
    elif tient:
        L.append("La variante tient hors échantillon mais dépend des réglages : avantage réel possible, mais fragile.")
    else:
        L.append("La variante choisie sur le passé ne tient pas sur les années qu'elle n'a pas vues : ce mélange ne fait pas "
                 "(encore) une stratégie solide.")
    L += ["", "Mesure du passé, pas une promesse. Peu de trades par an : quelques trades de plus ou de moins changent beaucoup les chiffres."]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--sortie", default="resultats_combinee")
    a = ap.parse_args()
    if a.demo:
        global DEBUT_TRADES, COUPURE
        D, y, f = FD._donnees_demo(2600)
        DEBUT_TRADES, COUPURE = D.index[300], D.index[1500]
    else:
        D, y, f = FD.charger("2006-06-01", periode="max")
    if "or" not in y:                       # Yahoo rate parfois GC=F dans le téléchargement groupé
        y["or"] = D["close"]
    compo = FD.composite_quotidien(y, f)
    if compo is None or compo.dropna().empty or (not a.demo and len(f) < 4):
        raise SystemExit(f"Fondamental incomplet (FRED : {len(f)} séries) : test arrêté plutôt que faussé.")
    txt = rapport(D, compo)
    Path(a.sortie).mkdir(exist_ok=True)
    (Path(a.sortie) / "strategie_combinee.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    sys.exit(main())
