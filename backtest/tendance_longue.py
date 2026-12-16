#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SUIVI DE TENDANCE DE LONG TERME, TAILLE AJUSTÉE À LA VOLATILITÉ
================================================================

La stratégie la plus documentée sur les matières premières et l'or : « time series momentum » (Moskowitz, Ooi et
Pedersen, 2012) et la moyenne 10 mois (Faber, 2007). On est acheteur quand l'or a monté sur les derniers mois, à
l'écart (ou vendeur) sinon, et la taille de la position est réglée pour viser une volatilité constante (10 %/an) :
plus petite quand l'or s'agite, plus grosse quand il est calme. Révision une fois par mois seulement.

Ce que nos tests précédents ont appris et qui va dans ce sens : sur l'or, les achats dans le sens de la tendance
tiennent, les ventes perdent ; les stratégies de court terme ne survivent pas aux coûts et au hasard.

Données : ETF GLD (or physique, depuis fin 2004, cours ajustés), Yahoo. Coûts : 5 points de base par unité échangée.
Variante « CFD » : + 3 %/an de financement sur la position (ordre de grandeur d'un courtier CFD).

Anti-triche : 8 variantes fixées à l'avance, choix sur 2005-2015 (rendement annuel ÷ pire baisse), jugement sur
2016-2026 ; puis la même règle sur 7 autres marchés jamais regardés, et des réglages voisins.

Lancement : python backtest/tendance_longue.py  (ou --demo)
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent))
import regime as RG  # noqa: E402

COUT = 0.0005          # par unité de position échangée
FIN_CFD = 0.03         # financement annuel d'une position CFD
VOL_CIBLE = 0.10
LEVIER_MAX = 2.0
COUPURE = pd.Timestamp("2016-01-01")
AUTRES = {"Argent (SLV)": "SLV", "Pétrole (USO)": "USO", "Matières premières (DBC)": "DBC", "S&P 500 (SPY)": "SPY",
          "Nasdaq (QQQ)": "QQQ", "Obligations US 20 ans (TLT)": "TLT", "Actions hors US (EFA)": "EFA"}


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def fx(v, d=1, s=True, u=""):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return "—"
    t = f"{v:+.{d}f}" if s else f"{v:.{d}f}"
    return t.replace(".", ",").replace("-", "−") + u


def telecharger(tk):
    import yfinance as yf
    for essai in range(4):
        try:
            g = yf.download(tk, period="max", progress=False, auto_adjust=True, threads=False)
            if isinstance(g.columns, pd.MultiIndex):
                g.columns = g.columns.get_level_values(0)
            D = g.rename(columns=str.lower)[["open", "high", "low", "close"]].dropna()
            D.index = pd.DatetimeIndex(D.index).tz_localize(None).normalize()
            D = D[~D.index.duplicated(keep="last")]
            if len(D) > 800:
                return D
        except Exception as e:
            log(f"  {tk} : {e}")
        time.sleep(5 * (essai + 1))
    return None


# ---------------------------------------------------------------- signaux (évalués à la clôture du dernier jour du mois)
def signal(D, regle, lookback=252, sens="long"):
    c = D["close"]
    if regle == "achat":
        s = pd.Series(1.0, index=c.index)
    elif regle == "sma":
        s = (c > c.rolling(lookback).mean()).astype(float)
        if sens == "ls":
            s = s * 2 - 1
    elif regle == "mom":
        s = np.sign(c / c.shift(lookback) - 1)
    elif regle == "combo":
        s = sum(np.sign(c / c.shift(n) - 1) for n in (21, 63, 126, 252)) / 4
    elif regle == "regime":
        r = pd.Series(RG.mesures(D)["regime"]).reindex(c.index).fillna("transition")
        s = (r == "hausse").astype(float) - ((r == "baisse").astype(float) if sens == "ls" else 0)
    else:
        raise ValueError(regle)
    s = s.fillna(0.0)
    if sens == "long":
        s = s.clip(lower=0)
    return s


def simuler(D, sig, vol_cible=VOL_CIBLE, cible=True, reval="M", fin=0.0, cout=COUT, debut=None):
    r = D["close"].pct_change().fillna(0.0)
    vol = r.rolling(60).std() * np.sqrt(252)
    taille = (vol_cible / vol).clip(upper=LEVIER_MAX) if cible else pd.Series(1.0, index=r.index)
    w_brut = (sig * taille).replace([np.inf, -np.inf], np.nan)
    fin_per = w_brut.index.to_period(reval)
    dernier = ~fin_per.duplicated(keep="last")          # dernier jour de chaque mois (ou semaine)
    w = w_brut.where(dernier).ffill().fillna(0.0)
    w_tenu = w.shift(1).fillna(0.0)                      # décidé à la clôture, appliqué dès le lendemain
    ret = w_tenu * r - cout * w.diff().abs().fillna(0.0) - fin / 252 * w_tenu.abs()
    if debut is not None:
        ret = ret[ret.index >= debut]
    ret = ret.iloc[260:] if debut is None else ret        # temps de chauffe des indicateurs
    return ret, w_tenu.reindex(ret.index)


def mesure(ret, d0=None, d1=None):
    if d0 is not None:
        ret = ret[(ret.index >= d0) & (ret.index < d1)]
    if len(ret) < 200:
        return None
    eq = (1 + ret).cumprod()
    ans = len(ret) / 252
    cagr = (eq.iloc[-1] ** (1 / ans) - 1) * 100
    dd = ((eq / eq.cummax()) - 1).min() * 100
    vol = ret.std() * np.sqrt(252) * 100
    an = (1 + ret).groupby(ret.index.year).prod() - 1
    mois = (1 + ret).groupby(ret.index.to_period("M")).prod() - 1
    return {"cagr": cagr, "dd": dd, "vol": vol, "sharpe": (ret.mean() * 252) / (ret.std() * np.sqrt(252)) if ret.std() > 0 else 0,
            "mar": cagr / abs(dd) if dd < 0 else 0, "an_pos": int((an > 0).sum()), "an_n": len(an),
            "pire_an": an.min() * 100, "mois": mois.mean() * 100}


ENT = ["| Variante | Par an | Volatilité | Pire baisse | Par an ÷ pire baisse | Pire année | Années gagnantes |",
       "|---|---|---|---|---|---|---|"]


def ligne(nom, m):
    if not m:
        return f"| {nom} | — | — | — | — | — | — |"
    return (f"| {nom} | **{fx(m['cagr'], 1, u=' %')}** | {fx(m['vol'], 0, False, ' %')} | {fx(m['dd'], 0, u=' %')} | "
            f"{fx(m['mar'], 2, False)} | {fx(m['pire_an'], 0, u=' %')} | {m['an_pos']}/{m['an_n']} |")


VARIANTES = [
    ("Achat-conservation (référence)", "achat", 252, "long", False),
    ("Achat-conservation, volatilité ciblée", "achat", 252, "long", True),
    ("Moyenne 10 mois (Faber), achats seuls", "sma", 210, "long", True),
    ("Tendance 12 mois, achats seuls", "mom", 252, "long", True),
    ("Tendance 12 mois, achats et ventes", "mom", 252, "ls", True),
    ("Tendance 1-3-6-12 mois, achats seuls", "combo", 252, "long", True),
    ("Tendance 1-3-6-12 mois, achats et ventes", "combo", 252, "ls", True),
    ("Régime du terminal, achats seuls", "regime", 252, "long", True),
]


def rapport(G, autres):
    d0, d9 = pd.Timestamp("1990-01-01"), pd.Timestamp("2100-01-01")
    res = {}
    for nom, regle, lb, sens, cible in VARIANTES:
        res[nom] = simuler(G, signal(G, regle, lb, sens), cible=cible)[0]
    L = ["# Suivi de tendance de long terme sur l'or : une stratégie solide ?", "",
         f"Or : ETF GLD (cours ajustés, Yahoo) de {G.index[0]:%m/%Y} à {G.index[-1]:%m/%Y}. Révision une fois par mois, à la clôture "
         f"du dernier jour ; taille réglée pour viser {VOL_CIBLE * 100:.0f} % de volatilité par an (levier plafonné à {LEVIER_MAX:.0f}). "
         "Coûts : 5 points de base par unité échangée. Rendements composés, **par an** (pas par mois). "
         "**Choix sur 2005-2015, jugement sur 2016-2026.**", ""]
    L += ["## 1. Choix sur 2005-2015", "", *ENT]
    choix = {n: mesure(r, d0, COUPURE) for n, r in res.items()}
    L += [ligne(n, m) for n, m in choix.items()]
    candidats = {n: m for n, m in choix.items() if m and not n.startswith("Achat-conservation")}
    garde = max(candidats, key=lambda n: candidats[n]["mar"])
    L += ["", f"Retenue par le critère fixé à l'avance (rendement annuel ÷ pire baisse, hors références) : **{garde}**.", ""]
    L += ["## 2. Jugement sur 2016-2026 (années que le choix n'a pas vues)", "", *ENT]
    juge = {n: mesure(r, COUPURE, d9) for n, r in res.items()}
    L += [ligne(("➜ " if n == garde else "") + n, m) for n, m in juge.items()]
    L += ["", "## 3. Toute la période", "", *ENT]
    L += [ligne(n, mesure(r)) for n, r in res.items()]
    L.append("")

    regle, lb, sens, cible = next((v[1], v[2], v[3], v[4]) for v in VARIANTES if v[0] == garde)

    # autres marchés
    L += ["## 4. La même règle sur d'autres marchés (jamais regardés)", "",
          "| Marché | Depuis | Règle retenue : par an | Pire baisse | Achat-conservation : par an | Pire baisse | Meilleur rapport rendement ÷ baisse ? |",
          "|---|---|---|---|---|---|---|"]
    mieux, n_ok = 0, 0
    for nom, D in autres.items():
        if D is None:
            L.append(f"| {nom} | — | données absentes | | | | |")
            continue
        a = mesure(simuler(D, signal(D, regle, lb, sens), cible=cible)[0])
        b = mesure(simuler(D, signal(D, "achat"), cible=False)[0])
        if not (a and b):
            continue
        n_ok += 1
        m_ = a["mar"] > b["mar"]
        mieux += m_
        L.append(f"| {nom} | {D.index[0]:%Y} | {fx(a['cagr'], 1, u=' %')} | {fx(a['dd'], 0, u=' %')} | {fx(b['cagr'], 1, u=' %')} | "
                 f"{fx(b['dd'], 0, u=' %')} | {'oui' if m_ else 'non'} |")
    L += ["", f"Meilleur rapport rendement ÷ pire baisse que l'achat-conservation sur **{mieux} marchés sur {n_ok}**.", ""]

    # voisins
    L += ["## 5. Réglages voisins de la règle retenue (or, toute la période)", "",
          "| Réglage | Par an | Pire baisse | Par an ÷ pire baisse |", "|---|---|---|---|"]
    voisins = [("Réglage de base", {}, {}),
               ("Volatilité visée 8 %", {}, {"vol_cible": 0.08}), ("Volatilité visée 15 %", {}, {"vol_cible": 0.15}),
               ("Révision chaque semaine", {}, {"reval": "W"}), ("Coûts triplés", {}, {"cout": 3 * COUT}),
               ("Avec financement CFD 3 %/an", {}, {"fin": FIN_CFD})]
    if regle in ("mom", "sma"):
        voisins += [(f"Période {n} jours", {"lookback": n}, {}) for n in ((126, 189, 315) if regle == "mom" else (150, 252))]
    ok = 0
    for lib, kw_s, kw_m in voisins:
        m = mesure(simuler(G, signal(G, regle, kw_s.get("lookback", lb), sens), cible=cible, **kw_m)[0])
        ok += bool(m and m["cagr"] > 0)
        L.append(f"| {lib} | {fx(m['cagr'], 1, u=' %')} | {fx(m['dd'], 0, u=' %')} | {fx(m['mar'], 2, False)} |")
    L += ["", f"{ok} réglages gagnants sur {len(voisins)}.", ""]

    # rééchantillonnage par blocs de mois
    ret = res[garde]
    mens = ((1 + ret).groupby(ret.index.to_period("M")).prod() - 1).to_numpy()
    rng = np.random.default_rng(5)
    n, bloc = len(mens), 6
    tirs = []
    for _ in range(5000):
        idx = np.concatenate([np.arange(k, k + bloc) % n for k in rng.integers(0, n, n // bloc + 1)])[:n]
        tirs.append(np.prod(1 + mens[idx]) ** (12 / n) - 1)
    tirs = np.array(tirs) * 100
    p_neg = (tirs <= 0).mean() * 100
    L += ["## 6. Et avec un peu moins de chance ?", "",
          f"En retirant au sort l'ordre des mois (par blocs de 6, 5 000 fois), le rendement annuel est négatif dans **{fx(p_neg, 1, False)} %** "
          f"des cas ; dans les 5 % les moins chanceux, il tombe à {fx(float(np.percentile(tirs, 5)), 1, u=' %')} par an.", ""]

    c0, j = choix[garde], juge[garde]
    bh = juge["Achat-conservation (référence)"]
    tient = j and j["cagr"] > 0 and j["mar"] >= 0.4 * c0["mar"]
    epreuves = {"tient sur 2016-2026": bool(tient), "autres marchés (au moins 5 sur 7)": mieux >= 5,
                "réglages voisins (tous gagnants)": ok == len(voisins), "pas une affaire de chance (≤ 5 %)": p_neg <= 5}
    L += ["## Verdict", "", "| Épreuve | Réussie ? |", "|---|---|"] + [f"| {k} | {'oui' if v else '**non**'} |" for k, v in epreuves.items()]
    L += ["", f"- Sur 2016-2026 : {fx(j['cagr'], 1, u=' %')} par an, pire baisse {fx(j['dd'], 0, u=' %')} "
          f"(achat-conservation : {fx(bh['cagr'], 1, u=' %')} par an, pire baisse {fx(bh['dd'], 0, u=' %')}).", ""]
    n_ok_e = sum(epreuves.values())
    if n_ok_e == len(epreuves):
        L.append("Toutes les épreuves sont réussies : c'est la piste la plus solide trouvée jusqu'ici. Elle rapporte peu par mois "
                 "et rien de spectaculaire, mais elle protège des grosses baisses. À suivre en direct avant d'y engager de l'argent.")
    elif n_ok_e >= 3:
        L.append(f"{n_ok_e} épreuves sur {len(epreuves)} : piste sérieuse, mais pas encore démontrée.")
    else:
        L.append(f"Seulement {n_ok_e} épreuve{'s' if n_ok_e > 1 else ''} sur {len(epreuves)} : pas une stratégie solide.")
    L += ["", "Mesure du passé, pas une promesse. Les rendements sont annuels : ce type de stratégie ne vise pas des gains mensuels élevés."]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--sortie", default="resultats_tendance_longue")
    a = ap.parse_args()
    if a.demo:
        rng = np.random.default_rng(2)
        def fab(n, mu, s, debut="2004-11-18"):
            idx = pd.bdate_range(debut, periods=n)
            c = 100 * np.exp(np.cumsum(rng.normal(mu, s, n)))
            return pd.DataFrame({"open": c, "high": c * 1.005, "low": c * 0.995, "close": c}, index=idx)
        G = fab(5600, 0.0003, 0.011)
        autres = {"Démo A": fab(4000, 0.0002, 0.015), "Démo B": fab(4000, 0.0, 0.01)}
    else:
        G = telecharger("GLD")
        if G is None:
            raise SystemExit("GLD introuvable.")
        autres = {n: telecharger(t) for n, t in AUTRES.items()}
    txt = rapport(G, autres)
    Path(a.sortie).mkdir(exist_ok=True)
    (Path(a.sortie) / "tendance_longue.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    sys.exit(main())
