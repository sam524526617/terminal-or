#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RÉCAP DE TOUS LES BACKTESTS, SUR LES 2 DERNIÈRES ANNÉES SEULEMENT
=================================================================

Une stratégie marche par régime de marché : on juge donc chaque stratégie testée jusqu'ici sur la MÊME fenêtre,
les 24 derniers mois complets, avec les MÊMES mesures, au MÊME risque (2 % du compte par trade).

Familles relancées (règles inchangées, seulement la fenêtre de lecture change) :
  1. Le plan de Samuel (backtest_plan.py) : SMC multi-unités, bougies 1 minute Dukascopy.
  2. La stratégie MTF or « XAU 3 » (strategies_mtf.py), version honnête.
  3. La recherche (recherche.py) : tendance Daily, dérive de nuit, repli RSI(2), cassure du range asiatique.
  4. Fondamental + timing et suivi de tendance avec/sans filtre fondamental (fondamental.py).

Les indicateurs sont chauffés sur l'année qui précède la fenêtre ; seuls les trades ENTRÉS dans la fenêtre comptent.
Mesures : trades, gain moyen (R), total, profit factor, rendement mensuel à 2 % de risque (mois sans trade = 0 %),
part de mois gagnants, pire mois, pire baisse, résultat de chaque année de la fenêtre, et total avec coûts doublés.

Utilisation :
  python backtest/recap_2ans.py --telecharger-seulement     (données 1 minute, mises en cache par le workflow)
  python backtest/recap_2ans.py --sortie resultats_recap
  python backtest/recap_2ans.py --demo                      (données synthétiques, pour vérifier que tout tourne)
"""
import argparse
import importlib.util
import sys
import time
import traceback
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent))
sys.path.insert(0, str(ICI))
import backtest_plan as bt  # noqa: E402  (il remet la racine en tête du chemin)
import plan as P  # noqa: E402


def _module(nom, chemin):
    """Charge un fichier précis : il existe deux recherche.py (terminal et backtest), on veut celui du backtest."""
    spec = importlib.util.spec_from_file_location(nom, chemin)
    m = importlib.util.module_from_spec(spec)
    sys.modules[nom] = m
    spec.loader.exec_module(m)
    return m


RC = _module("recherche", ICI / "recherche.py")           # fondamental.py fera « import recherche » : il aura celui-ci
MTF = _module("strategies_mtf", ICI / "strategies_mtf.py")
FD = _module("fondamental", ICI / "fondamental.py")

bt.PATIENT = True        # Dukascopy est parfois saturé : on télécharge lentement mais sûrement

RISQUE = 2.0           # % du compte par trade, pour toutes les stratégies
PLAFOND_MOIS = 20


def log(*a):
    print(*a, flush=True)


def fenetre(aujourdhui):
    """Les 24 derniers mois complets : du 1er du mois il y a 24 mois au 1er du mois en cours (exclu)."""
    fin = pd.Timestamp(aujourdhui.year, aujourdhui.month, 1)
    return fin - pd.DateOffset(months=24), fin


# ---------------------------------------------------------------------------
# MESURES COMMUNES
# ---------------------------------------------------------------------------

def en_df(trades, col_t="t"):
    if trades is None:
        return pd.DataFrame(columns=["t", "R"])
    df = pd.DataFrame(trades) if not isinstance(trades, pd.DataFrame) else trades.copy()
    if df.empty:
        return pd.DataFrame(columns=["t", "R"])
    df = df.rename(columns={col_t: "t"})
    df["t"] = pd.to_datetime(df["t"])
    if getattr(df["t"].dt, "tz", None) is not None:
        df["t"] = df["t"].dt.tz_localize(None)
    return df.dropna(subset=["R"])[["t", "R"]].sort_values("t")


def bilan(df, d0, d1, df2=None):
    w = df[(df["t"] >= d0) & (df["t"] < d1)]
    mois = pd.period_range(d0, d1 - pd.Timedelta(days=1), freq="M")
    if w.empty:
        return {"n": 0, "mois_n": len(mois)}
    R = w["R"].to_numpy(float)
    par_mois = (w.groupby(w["t"].dt.to_period("M"))["R"].sum() * RISQUE).reindex(mois, fill_value=0.0)
    cum = np.cumsum(R) * RISQUE
    dd = float((cum - np.maximum.accumulate(np.r_[0.0, cum])[1:]).min())
    pertes = -R[R < 0].sum()
    milieu = d0 + pd.DateOffset(months=12)
    an1 = float(w[w["t"] < milieu]["R"].sum())
    an2 = float(w[w["t"] >= milieu]["R"].sum())
    out = {"n": len(R), "mois_n": len(mois), "par_mois": len(R) / len(mois), "gagn": float((R > 0).mean() * 100),
           "moy": float(R.mean()), "total": float(R.sum()), "pf": float(R[R > 0].sum() / pertes) if pertes else float("inf"),
           "mois_moy": float(par_mois.mean()), "mois_pos": float((par_mois > 0).mean() * 100),
           "pire_mois": float(par_mois.min()), "meilleur_mois": float(par_mois.max()), "dd": dd,
           "an1": an1, "an2": an2, "max_mois_trades": int(w.groupby(w["t"].dt.to_period("M")).size().max())}
    if df2 is not None:
        w2 = df2[(df2["t"] >= d0) & (df2["t"] < d1)]
        out["total_x2"] = float(w2["R"].sum()) if not w2.empty else 0.0
    return out


def fiabilite(s):
    n = s.get("n", 0)
    return "très faible" if n < 15 else "faible" if n < 30 else "moyenne" if n < 80 else "correcte"


# ---------------------------------------------------------------------------
# LANCEMENT DE CHAQUE FAMILLE
# ---------------------------------------------------------------------------

def famille_plan(m1u, fond):
    """Le plan : mêmes variantes que le rapport d'origine, mêmes règles de compte (une position, 2 trades/jour, -2R/jour)."""
    m1 = bt.horloge(m1u)
    cand = bt.candidats(m1, fond)
    if cand.empty:
        return {}
    cand = bt.simuler(cand, m1)
    ok = cand["R"].notna()
    ce = cand["entree_type"] == "ce"
    sens = cand["sens"]
    tend = (cand["D"] == sens) & (cand["H4"] == sens) & (cand["H1"] != -sens)
    ab = cand["note"].isin(["A", "B"])
    plan = ab & tend & (cand["fond"] != -sens)
    variantes = {
        "Plan complet (entrée au 50 % du FVG)": plan & ce,
        "Plan · entrée au bord du FVG": plan & (cand["entree_type"] == "bord"),
        "Plan · note A seulement": plan & ce & (cand["note"] == "A"),
        "Plan · sans filtre fondamental": ab & tend & ce,
        "Plan · sans condition H1": ab & (cand["D"] == sens) & (cand["H4"] == sens) & (cand["fond"] != -sens) & ce,
        "Plan · sans filtre de tendance": ab & (cand["fond"] != -sens) & ce,
    }
    return {nom: (en_df(bt.portefeuille(cand[m & ok]), "t_entree"), None) for nom, m in variantes.items()}


def famille_mtf(m1u, debut_compte):
    strat = next(s for s in MTF.STRATEGIES if s["regle"] == "xau3")
    m1 = m1u[["open", "high", "low", "close"]]
    m15, h1, h4 = MTF.bougies(m1, "15min"), MTF.bougies(m1, "1h"), MTF.bougies(m1, "4h")
    atr_h1 = MTF.vers_m15(m15, h1.assign(a=MTF.atr(h1)), "a", False)
    ach, ven = MTF.signaux(m15, h1, h4, "xau3", False, MTF.ER_SEUILS[0])
    ach, ven = np.nan_to_num(ach, nan=0).astype(bool), np.nan_to_num(ven, nan=0).astype(bool)
    sp = lambda p: 0.30  # noqa: E731
    r1 = MTF.simuler(strat, m1, m15, atr_h1, ach, ven, sp, debut_compte, 1.0)
    r2 = MTF.simuler(strat, m1, m15, atr_h1, ach, ven, sp, debut_compte, 2.0)
    return {"MTF · XAU 3 momentum M15 + H4": (en_df(r1), en_df(r2))}


def famille_recherche(m1u):
    m1 = bt.horloge(m1u)
    D = P.agreger(m1, "1D")
    D = D[D.index.weekday < 5]
    fns = {
        "Tendance Daily · cassure 20 j (2 sens)": lambda c: RC.tendance_daily(D, 20, False, c),
        "Tendance Daily · cassure 55 j (2 sens)": lambda c: RC.tendance_daily(D, 55, False, c),
        "Tendance Daily · cassure 20 j (achats seuls)": lambda c: RC.tendance_daily(D, 20, True, c),
        "Dérive de nuit · tous les jours": lambda c: RC.derive_nuit(m1, D, False, c),
        "Dérive de nuit · au-dessus EMA 50 D": lambda c: RC.derive_nuit(m1, D, True, c),
        "Repli RSI(2) · 2 sens": lambda c: RC.repli_rsi2(D, False, c),
        "Repli RSI(2) · achats seuls": lambda c: RC.repli_rsi2(D, True, c),
        "Cassure range Asie · objectif 1 R": lambda c: RC.cassure_asie(m1, D, 1.0, False, c),
        "Cassure range Asie · objectif 2 R": lambda c: RC.cassure_asie(m1, D, 2.0, False, c),
        "Cassure range Asie · 2 R sens EMA 50 D": lambda c: RC.cassure_asie(m1, D, 2.0, True, c),
    }
    out = {}
    for nom, fn in fns.items():
        try:
            out[nom] = (en_df(fn(1.0)), en_df(fn(2.0)))
        except Exception as e:  # une variante en panne n'empêche pas les autres
            log(f"  {nom} : ERREUR {e}")
    return out, D


def famille_fondamental(D, compo):
    variantes = {
        "Fonda + repli · seuil 10 · 2 ATR · 2 R": dict(seuil=10, timing="repli", k_stop=2.0, tp_r=2.0),
        "Fonda + repli · seuil 20 · 2 ATR · 2 R": dict(seuil=20, timing="repli", k_stop=2.0, tp_r=2.0),
        "Fonda + repli · seuil 10 · 1,5 ATR · 3 R": dict(seuil=10, timing="repli", k_stop=1.5, tp_r=3.0),
        "Fonda + cassure · seuil 10 · 2 ATR · 3 R": dict(seuil=10, timing="cassure", k_stop=2.0, tp_r=3.0),
        "Fonda + cassure · seuil 20 · 2 ATR · 3 R": dict(seuil=20, timing="cassure", k_stop=2.0, tp_r=3.0),
    }
    out = {nom: (en_df(FD.strategie(D, compo, cout=1.0, **kw)), en_df(FD.strategie(D, compo, cout=2.0, **kw)))
           for nom, kw in variantes.items()}
    for n in (20, 55):
        for filtre in (False, True):
            nom = f"Suivi de tendance {n} j · {'avec' if filtre else 'sans'} filtre fonda (Yahoo)"
            out[nom] = (en_df(FD.suivi_tendance(D, compo, n=n, filtre=filtre, cout=1.0)),
                        en_df(FD.suivi_tendance(D, compo, n=n, filtre=filtre, cout=2.0)))
    return out


# ---------------------------------------------------------------------------
# RAPPORT
# ---------------------------------------------------------------------------

def f(v, d=1, signe=True, suf=""):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return "∞" if v == float("inf") else "—"
    s = f"{v:+.{d}f}" if signe else f"{v:.{d}f}"
    return s.replace(".", ",") + suf


def couverture(m1u, d0, d1):
    """Part des jours ouvrés de la fenêtre pour lesquels on a des bougies 1 minute."""
    jours = pd.bdate_range(d0, d1 - pd.Timedelta(days=1))
    idx = m1u.index.tz_localize(None) if getattr(m1u.index, "tz", None) is not None else m1u.index
    presents = set(pd.DatetimeIndex(idx).normalize().unique())
    return 100 * sum(1 for j in jours if j in presents) / max(1, len(jours))


def rapport(res, d0, d1, or_debut, or_fin, erreurs, demo, couv=None):
    lignes = []
    for fam, dico in res.items():
        for nom, (df1, df2) in dico.items():
            s = bilan(df1, d0, d1, df2)
            lignes.append((fam, nom, s))
    actives = [x for x in lignes if x[2].get("n", 0) > 0]
    classe = sorted(actives, key=lambda x: x[2]["mois_moy"], reverse=True)
    fin_aff = d1 - pd.Timedelta(days=1)
    var_or = (or_fin / or_debut - 1) * 100 if or_debut and or_fin else None

    L = [f"# Récap de tous les backtests — 24 derniers mois ({d0:%m/%Y} → {fin_aff:%m/%Y})"
         + (" — DÉMO, données synthétiques" if demo else ""), "",
         f"Même fenêtre, mêmes mesures, même risque pour toutes : **{RISQUE:.0f} % du compte par trade** (1 R = la distance "
         f"au stop, donc +1 R = +{RISQUE:.0f} %). Rendement mensuel non composé ; un mois sans trade compte 0 %. "
         f"Les règles des stratégies n'ont pas changé : seule la fenêtre de lecture est réduite aux 2 dernières années.", ""]
    if couv is not None:
        L += [f"Données 1 minute (plan, MTF, dérive de nuit, range asiatique) disponibles sur **{couv:.0f} %** des jours ouvrés "
              f"de la fenêtre" + (" — trous importants : ces familles sont à lire avec prudence." if couv < 90 else "."), ""]
    if var_or is not None:
        L += [f"**Le régime de ces 2 ans** : l'or est passé de {or_debut:,.0f} $ à {or_fin:,.0f} $ "
              f"(**{var_or:+.0f} %**). Une stratégie acheteuse ou suiveuse de tendance est avantagée par ce décor.".replace(",", " "), ""]
    L += ["## Classement (du meilleur au moins bon, au rendement mensuel moyen)", "",
          "| # | Stratégie | Famille | Trades (par mois) | Gagnants | Gain moyen | Total | PF | Mois moyen | Mois gagnants | "
          "Pire mois | Pire baisse | An 1 | An 2 | Total coûts ×2 | Fiabilité |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, (fam, nom, s) in enumerate(classe, 1):
        L.append(f"| {i} | {nom} | {fam} | {s['n']} ({f(s['par_mois'], 1, False)}) | {f(s['gagn'], 0, False, ' %')} | "
                 f"{f(s['moy'], 2, True, ' R')} | {f(s['total'], 1, True, ' R')} | {f(s['pf'], 2, False)} | "
                 f"**{f(s['mois_moy'], 2, True, ' %')}** | {f(s['mois_pos'], 0, False, ' %')} | {f(s['pire_mois'], 1, True, ' %')} | "
                 f"{f(s['dd'], 1, True, ' %')} | {f(s['an1'], 1, True, ' R')} | {f(s['an2'], 1, True, ' R')} | "
                 f"{f(s.get('total_x2'), 1, True, ' R')} | {fiabilite(s)} |")
    vides = [x for x in lignes if x[2].get("n", 0) == 0]
    if vides:
        L += ["", "Aucun trade dans la fenêtre : " + ", ".join(f"{n} ({fa})" for fa, n, _ in vides) + "."]

    if classe:
        fam, nom, s = classe[0]
        L += ["", f"## Meilleure sur 2 ans : **{nom}** ({fam})", "",
              f"- {s['n']} trades ({f(s['par_mois'], 1, False)} par mois, au plus {s['max_mois_trades']} dans un mois — plafond {PLAFOND_MOIS}).",
              f"- Mois moyen **{f(s['mois_moy'], 2, True, ' %')}**, {f(s['mois_pos'], 0, False, ' %')} de mois gagnants, "
              f"pire mois {f(s['pire_mois'], 1, True, ' %')}, meilleur {f(s['meilleur_mois'], 1, True, ' %')}.",
              f"- Pire baisse {f(s['dd'], 1, True, ' %')} du compte ; an 1 {f(s['an1'], 1, True, ' R')}, an 2 {f(s['an2'], 1, True, ' R')}.",
              f"- Avec des coûts doublés : {f(s.get('total_x2'), 1, True, ' R')} au lieu de {f(s['total'], 1, True, ' R')}.",
              f"- Objectif 3 %/mois : **{'ATTEINT' if s['mois_moy'] >= 3 else 'NON ATTEINT'}**."]
        regul = [x for x in classe if x[2]["an1"] > 0 and x[2]["an2"] > 0 and x[2]["n"] >= 30
                 and (x[2].get("total_x2") is None or x[2]["total_x2"] > 0)]
        if regul:
            fam2, nom2, s2 = regul[0]
            L += ["", f"Meilleure qui gagne **les deux années**, avec au moins 30 trades et encore positive à coûts doublés : "
                      f"**{nom2}** ({fam2}) — mois moyen {f(s2['mois_moy'], 2, True, ' %')}, {s2['n']} trades."]
        else:
            L += ["", "Aucune stratégie ne gagne les deux années avec au moins 30 trades et des coûts doublés encore positifs."]

    L += ["", "## À lire avant de conclure", "",
          "- Choisir la meilleure parmi ~25 sur la même fenêtre, c'est la choisir **après coup** : une partie de son avance est de la chance. "
          "Plus il y a de trades, moins c'est le cas (colonne Fiabilité).",
          "- « Ça marche par régime » n'est utile que si on sait reconnaître le régime **en direct**. Les colonnes An 1 / An 2 montrent "
          "si la stratégie a gagné tout au long de la fenêtre ou seulement à un moment.",
          "- Mesure du passé, pas une promesse."]
    if erreurs:
        L += ["", "## Familles en erreur", ""] + [f"- {e}" for e in erreurs]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sortie", default="resultats_recap")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--telecharger-seulement", action="store_true")
    ap.add_argument("--hors-ligne", action="store_true", help="n'utiliser que les bougies déjà en cache")
    a = ap.parse_args()
    bt.HORS_LIGNE = a.hors_ligne

    aujourdhui = date.today()
    d0, d1 = fenetre(aujourdhui)
    chauffe = (d0 - pd.DateOffset(months=13)).date()     # 13 mois de chauffe (moyenne 200 jours, structures, canaux)
    fin = aujourdhui - timedelta(days=1)
    if a.telecharger_seulement:
        bt.telecharger(chauffe, fin, Path("backtest/.donnees"))
        return 0

    erreurs, res = [], {}
    if a.demo:
        m1u = bt.donnees_demo(jours=900, graine=4)
        fin_demo = m1u.index[-1].tz_localize(None)
        d0, d1 = fenetre(fin_demo.date() + timedelta(days=1))
        fond = None
        Dy, y, fred = FD._donnees_demo(jours=2200)
    else:
        log(f"Fenêtre jugée : {d0:%d/%m/%Y} → {d1 - pd.Timedelta(days=1):%d/%m/%Y} ; chauffe depuis {chauffe:%d/%m/%Y}")
        m1u = bt.charger_dukascopy(chauffe, fin, Path("backtest/.donnees"))
        log("Taux et dollar (FRED) pour le plan...")
        try:
            fond = bt.charger_fred(chauffe)
        except Exception as e:
            fond = None
            erreurs.append(f"FRED du plan indisponible ({e}) : plan lancé sans filtre fondamental")
        log("Yahoo + FRED pour le fondamental...")
        Dy, y, fred = FD.charger(chauffe)

    t0 = time.time()
    for nom_fam, fn in (("Plan de Samuel", lambda: famille_plan(m1u, fond)),
                        ("Stratégie MTF", lambda: famille_mtf(m1u, d0 - pd.Timedelta(days=1))),
                        ("Recherche", lambda: famille_recherche(m1u)[0]),
                        ("Fondamental / tendance", lambda: famille_fondamental(Dy, FD.composite_quotidien(y, fred)))):
        log(f"— {nom_fam}...")
        try:
            res[nom_fam] = fn()
        except Exception as e:
            erreurs.append(f"{nom_fam} : {type(e).__name__} {e}")
            log(traceback.format_exc())
        log(f"  ({time.time() - t0:.0f} s)")

    m1d = bt.horloge(m1u)["close"]
    m1d = m1d[(m1d.index >= d0) & (m1d.index < d1)]
    or_debut, or_fin = (float(m1d.iloc[0]), float(m1d.iloc[-1])) if len(m1d) else (None, None)
    txt = rapport(res, d0, d1, or_debut, or_fin, erreurs, a.demo, couverture(m1u, d0, d1))
    out = Path(a.sortie)
    out.mkdir(parents=True, exist_ok=True)
    (out / "recap_2ans.md").write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
