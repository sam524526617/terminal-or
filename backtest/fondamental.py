#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
STRATÉGIE FONDAMENTAL + TIMING TECHNIQUE : backtest honnête
===========================================================

Idée : le verdict fondamental (le MÊME que le terminal en direct : taux réels, dollar, breakevens, courbe des taux,
pétrole, risque… rejoués jour par jour) donne le SENS ; un déclencheur technique simple choisit le MOMENT, uniquement
dans ce sens. Jamais contre le fondamental.

  • Sens : composite fondamental ≥ +seuil → on ne cherche que des achats ; ≤ −seuil → que des ventes ; entre les deux, rien.
  • Moment : repli à contre-courant (RSI 2 bas pour un achat, haut pour une vente) OU cassure dans le sens (variante).
  • Stop : k × ATR(20). Objectif : m × le risque. Sortie aussi si le fondamental passe franchement contre, ou après 20 séances.
  • Risque : 2 % du compte par trade. 1 R = la distance au stop. Plafond : 20 trades par mois (les suivants sont ignorés).

Méthode anti-illusion (comme backtest/recherche.py) : on CHOISIT les réglages sur 2019-2023, on CONTRÔLE sur 2024,
on TESTE une seule fois sur 2025-2026 (jamais vu). Peu de variantes (pas de recherche aveugle). Coûts réalistes,
doublés au test de robustesse. Objectif visé par l'utilisateur : ~3 %/mois à 2 % de risque. On dit franchement si c'est atteint.
"""
import argparse
import importlib.util
import io
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import requests

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import recherche as BT  # moteur de backtest : atr, rsi, trade, stats, decouper, coûts, périodes  # noqa: E402

# le MÊME moteur fondamental que le terminal en direct, chargé par son chemin (évite le conflit de nom avec BT)
_spec = importlib.util.spec_from_file_location("recherche_live", RACINE / "recherche.py")
FOND = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(FOND)

URL_FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={code}"
UA = {"User-Agent": "curl/8.5.0"}   # la FRED laisse en attente les « navigateurs » venant de GitHub, pas les scripts
OBJECTIF_MENSUEL = 3.0        # % par mois visé
RISQUE = 2.0                 # % du compte par trade
PLAFOND_MOIS = 20            # trades maximum par mois

# séries Yahoo et FRED nécessaires au composite fondamental (recherche.signaux_historiques)
YF_TICKERS = {"or": "GC=F", "dxy": "DX-Y.NYB", "us10": "^TNX", "brent": "BZ=F", "spx": "^GSPC", "vix": "^VIX",
              "usdjpy": "JPY=X", "usdcny": "CNY=X", "usdinr": "INR=X", "eurusd": "EURUSD=X", "gdx": "GDX", "argent": "SI=F"}
FRED_CODES = {"reel10": "DFII10", "us2": "DGS2", "be10": "T10YIE", "prime_terme": "THREEFYTP10", "hy": "BAMLH0A0HYM2"}


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def _fred(code):
    for essai in range(3):
        try:
            r = requests.get(URL_FRED.format(code=code), timeout=(15, 60), headers=UA)
            r.raise_for_status()
            d = pd.read_csv(io.StringIO(r.text))
            d.columns = ["date", "v"]
            d["date"] = pd.to_datetime(d["date"])
            s = pd.to_numeric(d["v"], errors="coerce")
            s.index = d["date"]
            return s.dropna()
        except Exception:
            if essai == 2:
                raise
            time.sleep(8 * (essai + 1))


def _close(df, tk):
    """Clôture d'un ticker depuis un yf.download multi-tickers (ou simple)."""
    if df is None or len(df) == 0:
        return None
    if isinstance(df.columns, pd.MultiIndex):
        for a, b in ((tk, "Close"), ("Close", tk)):
            if (a, b) in df.columns:
                c = df[(a, b)]
                break
        else:
            return None
    else:
        c = df["Close"]
    c = c.dropna()
    c.index = pd.DatetimeIndex(c.index).tz_localize(None).normalize()
    return c[~c.index.duplicated(keep="last")]


def charger(debut, periode="10y"):
    """Renvoie (D : OHLC quotidien de l'or, y : séries Yahoo, f : séries FRED). On télécharge par `period` (comme le
    terminal en direct) et sans fils parallèles : la méthode `start=` et le cache multi-fils cassent sur certaines
    versions de yfinance."""
    import yfinance as yf
    brut = yf.download(list(YF_TICKERS.values()), period=periode, progress=False, auto_adjust=False, threads=False)
    y = {}
    for cle, tk in YF_TICKERS.items():
        c = _close(brut, tk)
        if c is not None and len(c) > 200:
            y[cle] = c
        else:
            log(f"  Yahoo {tk} absent ou trop court")
    if "us10" in y and y["us10"].iloc[-1] > 20:        # ^TNX cote le taux ×10
        y["us10"] = y["us10"] / 10
    # OHLC de l'or pour l'exécution
    g = yf.download("GC=F", period=periode, progress=False, auto_adjust=False, threads=False)
    if isinstance(g.columns, pd.MultiIndex):
        g.columns = g.columns.get_level_values(0)
    D = g.rename(columns=str.lower)[["open", "high", "low", "close"]].dropna()
    D.index = pd.DatetimeIndex(D.index).tz_localize(None).normalize()
    D = D[~D.index.duplicated(keep="last")]
    D = D[(D.index.weekday < 5) & (D.index >= pd.Timestamp(debut))]
    f = {}
    for cle, code in FRED_CODES.items():
        try:
            f[cle] = _fred(code)
        except Exception as e:
            log(f"  FRED {code} absent : {e}")
    log(f"  Yahoo : {len(y)} séries · FRED : {len(f)} séries · or : {len(D)} jours "
        f"de {D.index[0]:%d/%m/%Y} à {D.index[-1]:%d/%m/%Y}")
    return D, y, f


def composite_quotidien(y, f):
    """La série fondamentale jour par jour (points −100..+100), exactement le calcul du terminal en direct."""
    S, g = FOND.signaux_historiques(y, f)
    if S is None or S.empty:
        return None
    return FOND._composite(S).dropna()


def _donnees_demo(jours=1700, graine=5):
    rng = np.random.default_rng(graine)
    idx = pd.bdate_range("2018-06-01", periods=jours)
    pas = rng.normal(0.0003, 0.011, jours)
    close = 1300 * np.exp(np.cumsum(pas))
    o = close * (1 + rng.normal(0, 0.002, jours))
    h = np.maximum(o, close) * (1 + np.abs(rng.normal(0, 0.004, jours)))
    l = np.minimum(o, close) * (1 - np.abs(rng.normal(0, 0.004, jours)))
    D = pd.DataFrame({"open": o, "high": h, "low": l, "close": close}, index=idx)
    y = {"or": D["close"]}
    for k, v, s in (("dxy", 95, .004), ("us10", 2.5, .03), ("brent", 65, .02), ("spx", 3000, .01), ("vix", 18, .05),
                    ("usdjpy", 110, .005), ("usdcny", 6.8, .002), ("usdinr", 74, .003), ("eurusd", 1.12, .004),
                    ("gdx", 30, .02), ("argent", 20, .02)):
        y[k] = pd.Series(v * np.exp(np.cumsum(rng.normal(0, s, jours))), index=idx)
    f = {}
    for k, v, s in (("reel10", 0.3, .03), ("us2", 1.5, .03), ("be10", 2.1, .02), ("prime_terme", 0.0, .02), ("hy", 4.0, .04)):
        f[k] = pd.Series(v + np.cumsum(rng.normal(0, s, jours)), index=idx)
    return D, y, f


# ---------------------------------------------------------------------------
# SUIVI DE TENDANCE (momentum) — avec ou sans filtre fondamental
# ---------------------------------------------------------------------------

def suivi_tendance(D, compo, n, filtre, seuil=10, k_init=2.0, k_trail=3.0, cout=1.0):
    """Cassure de tendance Donchian n jours, stop suiveur k_trail×ATR, sortie sur cassure opposée de 10 jours.
    filtre=True : on refuse une entrée qui va FRANCHEMENT contre le fondamental (achat si composite ≤ −seuil, etc.)."""
    c = compo.reindex(D.index, method="ffill").shift(1).to_numpy()   # verdict de la veille (pas de fuite)
    o, h, l, cl = (D[x].to_numpy() for x in ("open", "high", "low", "close"))
    a = BT.atr(D, 20).to_numpy()
    hh, ll = D["high"].rolling(n).max().shift(1).to_numpy(), D["low"].rolling(n).min().shift(1).to_numpy()
    h10, l10 = D["high"].rolling(10).max().shift(1).to_numpy(), D["low"].rolling(10).min().shift(1).to_numpy()
    out, i, N = [], max(n, 21), len(D)
    mois = {}
    while i < N - 1:
        d = 1 if cl[i] > hh[i] else (-1 if cl[i] < ll[i] else 0)
        if not d or not np.isfinite(a[i]):
            i += 1
            continue
        if filtre and np.isfinite(c[i]) and ((d > 0 and c[i] <= -seuil) or (d < 0 and c[i] >= seuil)):
            i += 1                      # tendance contre un fondamental franchement opposé : on ne prend pas
            continue
        mcle = (D.index[i].year, D.index[i].month)
        if mois.get(mcle, 0) >= PLAFOND_MOIS:
            i += 1
            continue
        k = i + 1
        e, risque = o[k], k_init * a[i]
        stop, extreme, j = e - d * risque, cl[i], k
        sortie = None
        while j < N:
            if d > 0 and l[j] <= stop or d < 0 and h[j] >= stop:
                sortie = (min(o[j], stop) if d > 0 else max(o[j], stop))
                break
            extreme = max(extreme, cl[j]) if d > 0 else min(extreme, cl[j])
            stop = max(stop, extreme - k_trail * a[j]) if d > 0 else min(stop, extreme + k_trail * a[j])
            if j + 1 < N and ((d > 0 and cl[j] < l10[j]) or (d < 0 and cl[j] > h10[j])):
                sortie, j = o[j + 1], j + 1
                break
            j += 1
        if sortie is None:
            sortie, j = cl[N - 1], N - 1
        out.append(BT.trade(D.index[k], d, e, sortie, risque, max(0, j - k), cout))
        mois[mcle] = mois.get(mcle, 0) + 1
        i = j + 1
    return out


# ---------------------------------------------------------------------------
# STRATÉGIE : fondamental (sens) + repli ou cassure (moment)
# ---------------------------------------------------------------------------

def strategie(D, compo, seuil, timing, k_stop, tp_r, cout, jours_max=20):
    """compo : série fondamentale (points) alignable sur D. timing : 'repli' (RSI2 à contre-courant) ou 'cassure' (20 j)."""
    c = compo.reindex(D.index, method="ffill")           # verdict de la veille connu le matin (ffill = pas de fuite)
    fond = c.shift(1).to_numpy()
    o, h, l, cl = (D[x].to_numpy() for x in ("open", "high", "low", "close"))
    a = BT.atr(D, 20).to_numpy()
    r2 = BT.rsi(D["close"], 2).to_numpy()
    hh20 = D["high"].rolling(20).max().shift(1).to_numpy()
    ll20 = D["low"].rolling(20).min().shift(1).to_numpy()
    N = len(D)
    out, i = [], 25
    mois_cnt = {}
    while i < N - 1:
        if not np.isfinite(fond[i]) or not np.isfinite(a[i]):
            i += 1
            continue
        sens = 1 if fond[i] >= seuil else (-1 if fond[i] <= -seuil else 0)
        if not sens:
            i += 1
            continue
        if timing == "repli":
            decl = (sens > 0 and r2[i] < 15) or (sens < 0 and r2[i] > 85)
        else:  # cassure dans le sens du fondamental
            decl = (sens > 0 and cl[i] > hh20[i]) or (sens < 0 and cl[i] < ll20[i])
        if not decl:
            i += 1
            continue
        mcle = (D.index[i].year, D.index[i].month)
        if mois_cnt.get(mcle, 0) >= PLAFOND_MOIS:
            i += 1
            continue
        k = i + 1                                        # entrée à l'ouverture du lendemain
        e, risque = o[k], k_stop * a[i]
        stop = e - sens * risque
        cible = e + sens * tp_r * risque
        sortie, j = None, k
        while j < N:
            if sens > 0 and l[j] <= stop or sens < 0 and h[j] >= stop:
                sortie = stop if (sens > 0 and o[j] > stop) or (sens < 0 and o[j] < stop) else o[j]
                break
            if sens > 0 and h[j] >= cible or sens < 0 and l[j] <= cible:
                sortie = cible if (sens > 0 and o[j] < cible) or (sens < 0 and o[j] > cible) else o[j]
                break
            if np.isfinite(fond[j]) and fond[j] * sens <= -seuil:   # le fondamental passe franchement contre : on sort
                sortie, j = (o[j + 1] if j + 1 < N else cl[j]), min(j + 1, N - 1)
                break
            if j - k >= jours_max:                                 # temps écoulé
                sortie = cl[j]
                break
            j += 1
        if sortie is None:
            sortie, j = cl[N - 1], N - 1
        out.append(BT.trade(D.index[k], sens, e, sortie, risque, max(0, j - k), cout))
        mois_cnt[mcle] = mois_cnt.get(mcle, 0) + 1
        i = j + 1
    return out


def mensuel(tr, risque_pct=RISQUE):
    """Rendement par mois civil, en % du compte, à `risque_pct` % de risque par trade (non composé)."""
    if not tr:
        return pd.Series(dtype=float)
    df = pd.DataFrame(tr)
    df["mois"] = pd.to_datetime(df["t"]).dt.to_period("M")
    return df.groupby("mois")["R"].sum() * risque_pct


def bilan_mensuel(tr):
    m = mensuel(tr)
    if m.empty:
        return None
    return {"moy": float(m.mean()), "med": float(m.median()), "pos": float((m > 0).mean() * 100),
            "pire": float(m.min()), "meilleur": float(m.max()), "n_mois": len(m),
            "par_mois_trades": len(tr) / max(1, len(m))}


def ligne_periode(tr, d0, d1):
    s = BT.stats(BT.decouper(tr, d0, d1))
    return BT.cellule(s), s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--debut", default="2018-06-01")
    ap.add_argument("--sortie", default="resultats_fondamental")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()

    if a.demo:
        D, y, f = _donnees_demo()
    else:
        D, y, f = charger(date.fromisoformat(a.debut))
    compo = composite_quotidien(y, f)
    if compo is None:
        log("Composite fondamental indisponible (données insuffisantes).")
        return 1
    log(f"  composite fondamental : {len(compo)} jours, "
        f"net ≥ ±10 sur {float((compo.abs() >= 10).mean()) * 100:.0f} % des séances")

    # peu de variantes, choisies d'avance (pas de recherche aveugle) : seuil fondamental, timing, stop, objectif
    variantes = [
        ("repli · seuil 10 · stop 2 ATR · objectif 2 R", dict(seuil=10, timing="repli", k_stop=2.0, tp_r=2.0)),
        ("repli · seuil 20 · stop 2 ATR · objectif 2 R", dict(seuil=20, timing="repli", k_stop=2.0, tp_r=2.0)),
        ("repli · seuil 10 · stop 1,5 ATR · objectif 3 R", dict(seuil=10, timing="repli", k_stop=1.5, tp_r=3.0)),
        ("cassure · seuil 10 · stop 2 ATR · objectif 3 R", dict(seuil=10, timing="cassure", k_stop=2.0, tp_r=3.0)),
        ("cassure · seuil 20 · stop 2 ATR · objectif 3 R", dict(seuil=20, timing="cassure", k_stop=2.0, tp_r=3.0)),
    ]

    L = ["# Stratégie fondamental + timing technique — backtest honnête", "",
         f"Le sens vient du verdict fondamental du terminal (rejoué jour par jour) ; le moment, d'un repli ou d'une cassure "
         f"dans ce sens. Risque {RISQUE:.0f} % par trade, plafond {PLAFOND_MOIS} trades/mois, coûts {BT.COUT_FIXE:.2f} $ "
         f"par aller-retour + financement de nuit. Objectif visé : **{OBJECTIF_MENSUEL:.0f} %/mois**.", "",
         "On choisit la variante sur **2019-2023**, on contrôle sur **2024**, on teste une seule fois sur **2025-2026**. "
         "Chaque case : trades · gain moyen (R) · total (R) · profit factor.", "",
         "| Variante | " + " | ".join(p[0] for p in BT.PERIODES) + " | Test, coûts ×2 |", "|---|" + "---|" * 4]

    calc = {}
    for nom, kw in variantes:
        calc[nom] = (strategie(D, compo, cout=1.0, **kw), strategie(D, compo, cout=2.0, **kw))
    for nom, (tr, tr2) in calc.items():
        cases = [ligne_periode(tr, d0, d1)[0] for _, d0, d1 in BT.PERIODES]
        t2 = ligne_periode(tr2, BT.PERIODES[2][1], BT.PERIODES[2][2])[0]
        L.append(f"| {nom} | " + " | ".join(cases) + f" | {t2} |")

    # choix : meilleure espérance par trade sur 2019-2023 SEULEMENT
    choisie = max(variantes, key=lambda v: (BT.stats(BT.decouper(calc[v[0]][0], *[p for p in BT.PERIODES[0][1:]])) or {"moy": -9})["moy"])
    nom = choisie[0]
    tr, tr2 = calc[nom]
    par = [BT.stats(BT.decouper(tr, d0, d1)) for _, d0, d1 in BT.PERIODES]
    test2 = BT.stats(BT.decouper(tr2, BT.PERIODES[2][1], BT.PERIODES[2][2]))
    L += ["", f"## Variante retenue sur 2019-2023 : **{nom}**", ""]

    passe = all(s and s["moy"] > 0 and s["n"] >= 20 for s in par) and test2 and test2["moy"] > 0
    L.append(f"Validité : {'**passe** les trois périodes (dont coûts doublés).' if passe else '**échoue** — elle n’est pas robuste.'}")

    # rendement mensuel sur la période de TEST (la seule honnête pour juger l'objectif)
    tr_test = BT.decouper(tr, BT.PERIODES[2][1], BT.PERIODES[2][2])
    bm = bilan_mensuel(tr_test)
    bm_tot = bilan_mensuel(tr)
    if bm:
        atteint = bm["moy"] >= OBJECTIF_MENSUEL
        L += ["", "### Rendement mensuel sur le test 2025-2026 (à 2 % de risque par trade)", "",
              f"- Mois moyen : **{bm['moy']:+.2f} %**, médian {bm['med']:+.2f} %",
              f"- Mois positifs : **{bm['pos']:.0f} %** · meilleur {bm['meilleur']:+.1f} % · pire {bm['pire']:+.1f} %",
              f"- Trades par mois : {bm['par_mois_trades']:.1f} (plafond {PLAFOND_MOIS})",
              f"- Sur tout l'historique : mois moyen {bm_tot['moy']:+.2f} %, {bm_tot['pos']:.0f} % de mois positifs" if bm_tot else "",
              "", f"**Objectif {OBJECTIF_MENSUEL:.0f} %/mois : {'ATTEINT' if atteint else 'NON ATTEINT'}** "
              f"sur les données jamais vues."]
    if par[2]:
        s = par[2]
        L += ["", f"Détail test 2025-2026 : {s['n']} trades, {s['moy']:+.3f} R par trade, {s['total']:+.1f} R, "
              f"{s['gagn']:.0f} % gagnants, profit factor {s['pf']:.2f}, pire baisse {s['dd']:.1f} R "
              f"(≈ {s['dd'] * RISQUE:.1f} % du compte à {RISQUE:.0f} % de risque)."]

    # honnêteté : par année, sur tout l'historique
    if tr:
        ann = pd.DataFrame(tr).assign(an=lambda x: pd.to_datetime(x["t"]).dt.year).groupby("an")["R"].agg(["count", "sum"])
        L += ["", "Par année (R, tout l'historique) : " + ", ".join(f"{int(k)} : {v['sum']:+.1f} ({int(v['count'])} tr)" for k, v in ann.iterrows())]

    # ----- SUIVI DE TENDANCE : avec et sans filtre fondamental -----
    L += ["", "---", "", "# Suivi de tendance (momentum) : le fondamental aide-t-il ?", "",
          "La recherche dit que le vrai bord sur l'or, c'est la tendance. Question : filtrer les cassures par le "
          "fondamental (ne pas acheter une cassure quand la macro est franchement baissière, et inversement) améliore-t-il "
          "le résultat ? On compare la MÊME stratégie de tendance, sans et avec ce filtre.", "",
          "| Suivi de tendance | " + " | ".join(p[0] for p in BT.PERIODES) + " | Mois moyen (tout) | % mois + |",
          "|---|" + "---|" * 5]
    tend = {}
    for n in (20, 55):
        for filtre in (False, True):
            nom_t = f"cassure {n} j · {'AVEC filtre fondamental' if filtre else 'sans filtre (pur)'}"
            tr_t = suivi_tendance(D, compo, n=n, filtre=filtre, cout=1.0)
            tend[nom_t] = tr_t
            cases = [ligne_periode(tr_t, d0, d1)[0] for _, d0, d1 in BT.PERIODES]
            bmt = bilan_mensuel(tr_t)
            L.append(f"| {nom_t} | " + " | ".join(cases) +
                     f" | {bmt['moy']:+.2f} % | {bmt['pos']:.0f} % |" if bmt else f"| {nom_t} | — | — | — | — | — |")
    # verdict du filtre : moyenne des 2 longueurs, sans vs avec, sur tout l'historique
    def moy_tot(cle_filtre):
        vals = [bilan_mensuel(v)["moy"] for k, v in tend.items() if (("AVEC" in k) == cle_filtre) and bilan_mensuel(v)]
        return sum(vals) / len(vals) if vals else None
    sans, avec = moy_tot(False), moy_tot(True)
    if sans is not None and avec is not None:
        verdict_f = ("le filtre fondamental **améliore** le suivi de tendance" if avec > sans + 0.05
                     else "le filtre fondamental **n'améliore pas** (voire dégrade) le suivi de tendance" if avec < sans - 0.05
                     else "le filtre fondamental **ne change presque rien**")
        L += ["", f"Mois moyen (tout l'historique, moyenne des deux longueurs) : **sans filtre {sans:+.2f} %**, "
              f"**avec filtre {avec:+.2f} %**. Conclusion : {verdict_f}."]
        # par année pour la meilleure version de chaque camp
        meil_sans = max((k for k in tend if "sans" in k), key=lambda k: bilan_mensuel(tend[k])["moy"])
        meil_avec = max((k for k in tend if "AVEC" in k), key=lambda k: bilan_mensuel(tend[k])["moy"])
        for cle in (meil_sans, meil_avec):
            ann = pd.DataFrame(tend[cle]).assign(an=lambda x: pd.to_datetime(x["t"]).dt.year).groupby("an")["R"].agg(["count", "sum"])
            L.append(f"- **{cle}** par année (R) : " + ", ".join(f"{int(k)}: {v['sum']:+.1f}" for k, v in ann.iterrows()))

    L += ["", "## Ce que ça veut dire", "",
          "- 1 R = la distance au stop ; à 2 % de risque, +1 R = +2 % du compte, −1 R = −2 %.",
          "- Le seul chiffre honnête est celui du **test 2025-2026** : les réglages n'ont jamais vu ces données.",
          "- Un résultat positif sur le passé ne garantit pas le futur. Pas de promesse : c'est une mesure, pas une prédiction."]

    txt = "\n".join(x for x in L if x is not None) + "\n"
    out = Path(a.sortie)
    out.mkdir(parents=True, exist_ok=True)
    (out / "fondamental.md").write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
