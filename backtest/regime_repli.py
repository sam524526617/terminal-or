#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
« RÉGIME + REPLI » : VALIDATION EN PROFONDEUR
=============================================

La règle (inchangée, celle de strategie_combinee.py) : le détecteur de régime du terminal donne le sens (tendance
haussière → achats seulement, baissière → ventes seulement, sinon rien) ; on entre le lendemain d'un repli (RSI 2 jours
sous 15 pour un achat, au-dessus de 85 pour une vente) ; stop 2 ATR(20), objectif 2 R, 20 séances maximum, sortie si
le régime se retourne.

Elle a été repérée APRÈS avoir vu 2017-2026 : ce n'est pas une preuve. Ce script la confronte à ce qu'elle n'a jamais vu
et cherche à la casser :
  A. l'or AVANT 2008 (2001-2007), jamais regardé ;
  B. d'autres marchés, jamais regardés (argent, cuivre, pétrole, S&P 500, Nasdaq 100, euro-dollar, dollar-yen) ;
  C. les réglages voisins (seuil RSI, stop, objectif) : un vrai effet ne dépend pas d'un réglage précis ;
  D. d'autres définitions du régime (seuils ADX et rendement d'efficacité) ;
  E. un TÉMOIN : mêmes sorties, même sens du régime, mais jour d'entrée tiré au sort (300 tirages). Si le repli ne
     bat pas le hasard, c'est le régime seul qui fait le travail ;
  F. le hasard de l'ordre des trades (rééchantillonnage) : quelle chance que le total soit négatif ;
  G. achats seuls / ventes seules, coûts doublés et triplés.

Lancement : python backtest/regime_repli.py  (ou --demo)
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import strategie_combinee as SC  # noqa: E402
from strategie_combinee import RG, backtest, fx, log, mesure  # noqa: E402

MARCHES = {"Argent": "SI=F", "Cuivre": "HG=F", "Pétrole WTI": "CL=F", "S&P 500": "^GSPC", "Nasdaq 100": "^NDX",
           "Euro-dollar": "EURUSD=X", "Dollar-yen": "JPY=X"}
OR_MEDIAN = 1500.0          # on ramène chaque marché à l'échelle de l'or pour que le coût fixe (0,40 $) pèse pareil
NAN = np.full(1, np.nan)


def telecharger(tk):
    import yfinance as yf
    for essai in range(4):
        try:
            g = yf.download(tk, period="max", progress=False, auto_adjust=False, threads=False)
            if isinstance(g.columns, pd.MultiIndex):
                g.columns = g.columns.get_level_values(0)
            D = g.rename(columns=str.lower)[["open", "high", "low", "close"]].dropna()
            D.index = pd.DatetimeIndex(D.index).tz_localize(None).normalize()
            D = D[~D.index.duplicated(keep="last")]
            D = D[(D.index.weekday < 5) & (D["high"] >= D["low"]) & (D["close"] > 0)]
            if len(D) > 500:
                return D
        except Exception as e:
            log(f"  {tk} : {e}")
        time.sleep(5 * (essai + 1))
    return None


def echelle(D):
    k = OR_MEDIAN / D["close"].median()
    return D * k


def regimes(D, adx=None, er=None):
    sauve = RG.ADX_FORT, RG.ER_FORT
    try:
        if adx is not None:
            RG.ADX_FORT = adx
        if er is not None:
            RG.ER_FORT = er
        return RG.mesures(D)["regime"].reindex(D.index).fillna("transition").to_numpy()
    finally:
        RG.ADX_FORT, RG.ER_FORT = sauve


def strat(D, reg, timing="repli", debut="2001-01-01", **kw):
    fond = np.full(len(D), np.nan)
    return backtest(D, reg, fond, True, None, timing, debut=pd.Timestamp(debut), **kw)


def seule(D, debut, **kw):
    return backtest(D, None, np.full(len(D), np.nan), False, None, "repli", debut=pd.Timestamp(debut), **kw)


def cel(m):
    return f"{fx(m['tot'], 1, u=' R')} ({m['n']})" if m else "0 trade"


def rapport(G, autres):
    L = ["# « Régime + repli » : validation en profondeur", "",
         "Règle inchangée : sens donné par le détecteur de régime du terminal, entrée le lendemain d'un repli (RSI 2 jours "
         "< 15 à l'achat, > 85 à la vente), stop 2 ATR(20), objectif 2 R, 20 séances maximum, sortie si le régime se "
         "retourne. Coûts : 0,40 $ par aller-retour (marchés ramenés à l'échelle de l'or) + financement de nuit. "
         "Entre parenthèses : le nombre de trades.", ""]
    reg = regimes(G)
    base = strat(G, reg)
    verdicts = {}

    # A. or avant 2008
    a_rr, a_ts = mesure(base, "2001-01-01", "2008-01-01"), mesure(seule(G, "2001-01-01"), "2001-01-01", "2008-01-01")
    L += ["## A. L'or avant 2008 (jamais regardé)", "",
          "| Période | Régime + repli | Technique seule (repli) |", "|---|---|---|",
          f"| 2001-2007 | **{cel(a_rr)}** | {cel(a_ts)} |",
          f"| 2008-2016 (déjà vu) | {cel(mesure(base, '2008-01-01', '2017-01-01'))} | {cel(mesure(seule(G, '2008-01-01'), '2008-01-01', '2017-01-01'))} |",
          f"| 2017-2026 (déjà vu) | {cel(mesure(base, '2017-01-01', '2100-01-01'))} | {cel(mesure(seule(G, '2008-01-01'), '2017-01-01', '2100-01-01'))} |", ""]
    verdicts["A"] = bool(a_rr and a_rr["tot"] > 0)

    # B. autres marchés
    L += ["## B. Autres marchés (jamais regardés, toute leur histoire Yahoo)", "",
          "| Marché | Depuis | Régime + repli | Pire baisse | Technique seule (repli) | Années gagnantes |", "|---|---|---|---|---|---|"]
    pos_b, n_b, mieux_b = 0, 0, 0
    for nom, D in autres.items():
        if D is None:
            L.append(f"| {nom} | — | données absentes | — | — | — |")
            continue
        D = echelle(D)
        r = mesure(strat(D, regimes(D), debut=D.index[260]))
        t = mesure(seule(D, D.index[260]))
        n_b += 1
        pos_b += bool(r and r["tot"] > 0)
        mieux_b += bool(r and t and r["ratio"] > t["ratio"])
        L.append(f"| {nom} | {D.index[0]:%Y} | **{cel(r)}** | {fx(r['dd'], 1, u=' R') if r else '—'} | {cel(t)} | "
                 f"{(str(r['an_pos']) + '/' + str(r['an_n'])) if r else '—'} |")
    L += ["", f"Gagnante sur **{pos_b} marchés sur {n_b}** ; le régime améliore la technique seule sur {mieux_b} sur {n_b}.", ""]
    verdicts["B"] = n_b and pos_b >= 0.6 * n_b

    # C. réglages voisins
    L += ["## C. Réglages voisins (or, 2001-2026) : total en R", "",
          "| Seuil RSI | Stop | Objectif 1,5 R | Objectif 2 R | Objectif 3 R |", "|---|---|---|---|---|"]
    grille = []
    for sr in (10, 15, 20, 25):
        for ks in (1.5, 2.0, 3.0):
            ligne_c = []
            for tp in (1.5, 2.0, 3.0):
                m = mesure(strat(G, reg, seuil_rsi=sr, k_stop=ks, tp_r=tp))
                grille.append(m["tot"] if m else 0)
                ligne_c.append(fx(m["tot"], 1, u=" R") if m else "—")
            L.append(f"| {sr} | {str(ks).replace('.', ',')} ATR | " + " | ".join(ligne_c) + " |")
    pos_c = sum(g > 0 for g in grille)
    L += ["", f"**{pos_c} réglages gagnants sur {len(grille)}** (médiane {fx(float(np.median(grille)), 1, u=' R')}).", ""]
    verdicts["C"] = pos_c >= 0.75 * len(grille)

    # D. définition du régime
    L += ["## D. Autres définitions du régime (or, 2001-2026)", "",
          "| ADX « tendance nette » | ER 0,30 | ER 0,35 | ER 0,40 |", "|---|---|---|---|"]
    gd = []
    for adx in (20, 25, 30):
        ligne_d = []
        for er in (0.30, 0.35, 0.40):
            m = mesure(strat(G, regimes(G, adx, er)))
            gd.append(m["tot"] if m else 0)
            ligne_d.append(cel(m))
        L.append(f"| {adx} | " + " | ".join(ligne_d) + " |")
    pos_d = sum(g > 0 for g in gd)
    L += ["", f"{pos_d} définitions gagnantes sur {len(gd)}.", ""]
    verdicts["D"] = pos_d >= 7

    # E. témoin au hasard
    mb = mesure(base)
    jours_reg = np.isin(reg[G.index >= pd.Timestamp("2001-01-01")], ["hausse", "baisse"]).sum()
    p = min(0.9, max(0.02, mb["n"] * 1.3 / max(jours_reg, 1)))
    rng = np.random.default_rng(7)
    tirages = []
    for _ in range(300):
        m = mesure(strat(G, reg, timing="hasard", rng=rng, p_hasard=p))
        tirages.append(m["tot"] if m else 0.0)
    tirages = np.array(tirages)
    rang = (tirages < mb["tot"]).mean() * 100
    L += ["## E. Le repli bat-il une entrée au hasard ? (or, 2001-2026)", "",
          f"Même sens du régime, mêmes sorties, mais jour d'entrée tiré au sort ({len(tirages)} tirages, à peu près autant de trades).", "",
          "| | Total |", "|---|---|",
          f"| Régime + repli | **{fx(mb['tot'], 1, u=' R')}** ({mb['n']} trades) |",
          f"| Hasard : médiane | {fx(float(np.median(tirages)), 1, u=' R')} |",
          f"| Hasard : 5 % les meilleurs au-dessus de | {fx(float(np.percentile(tirages, 95)), 1, u=' R')} |",
          f"| Hasard : part des tirages gagnants | {fx(float((tirages > 0).mean() * 100), 0, False, ' %')} |", "",
          f"Le repli fait mieux que **{rang:.0f} %** des tirages au hasard.", ""]
    verdicts["E"] = rang >= 90

    # F. rééchantillonnage
    r = base[base.index >= pd.Timestamp("2001-01-01")].to_numpy()
    tot = np.random.default_rng(11).choice(r, size=(20000, len(r)), replace=True).sum(axis=1)
    p_neg = (tot <= 0).mean() * 100
    L += ["## F. Et si on avait eu un peu moins de chance ?", "",
          f"En retirant au sort les {len(r)} trades (20 000 fois), le total est négatif dans **{fx(p_neg, 1, False)} %** des cas ; "
          f"dans les 5 % les moins chanceux, il est sous {fx(float(np.percentile(tot, 5)), 1, u=' R')}.", ""]
    verdicts["F"] = p_neg <= 5

    # G. achats / ventes / coûts
    achat = np.where(reg == "baisse", "transition", reg)
    vente = np.where(reg == "hausse", "transition", reg)
    L += ["## G. Achats, ventes et coûts (or, 2001-2026)", "", "| Variante | Résultat | Total ÷ pire baisse |", "|---|---|---|"]
    for lib, rr in (("Base", base), ("Achats seuls", strat(G, achat)), ("Ventes seules", strat(G, vente)),
                    ("Coûts doublés", strat(G, reg, cout=2.0)), ("Coûts triplés", strat(G, reg, cout=3.0))):
        m = mesure(rr)
        L.append(f"| {lib} | {cel(m)} | {fx(m['ratio'], 2, False) if m else '—'} |")
    L.append("")

    # rendement
    L += ["## Ce que ça rapporterait (or, 2001-2026, intérêts composés)", "",
          "| Risque par trade | Par an | Pire baisse du compte | Trades par an |", "|---|---|---|---|"]
    ans = (base.index[-1] - pd.Timestamp("2001-01-01")).days / 365.25
    for rq in (0.5, 1.0, 2.0):
        m = mesure(base, "2001-01-01", "2100-01-01", risque=rq)
        L.append(f"| {str(rq).replace('.', ',')} % | {fx(m['cagr'], 1, u=' %')} | {fx(m['dd_pct'], 0, u=' %')} | {fx(m["n"] / ans, 1, False)} |")
    L.append("")

    ok = sum(bool(v) for v in verdicts.values())
    noms = {"A": "or avant 2008", "B": "autres marchés", "C": "réglages voisins", "D": "définitions du régime",
            "E": "bat le hasard", "F": "pas une affaire de chance"}
    L += ["## Verdict", "", "| Épreuve | Réussie ? |", "|---|---|"]
    L += [f"| {noms[k]} | {'oui' if v else '**non**'} |" for k, v in verdicts.items()]
    L.append("")
    if ok == len(verdicts):
        L.append("Toutes les épreuves sont réussies : l'avantage paraît réel. Il reste petit (quelques trades par an). "
                 "Étape suivante : la suivre en direct, à 0,5 % de risque, plusieurs mois.")
    elif ok >= 4:
        L.append(f"{ok} épreuves sur {len(verdicts)} réussies : un avantage probable mais pas démontré. À suivre en direct, "
                 "petit, sans y engager plus.")
    else:
        L.append(f"Seulement {ok} épreuve{"s" if ok > 1 else ""} sur {len(verdicts)} : le bon résultat de 2017-2026 était surtout de la chance ou du "
                 "décor. Pas une stratégie solide.")
    L += ["", "Mesure du passé, pas une promesse."]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--sortie", default="resultats_regime_repli")
    a = ap.parse_args()
    if a.demo:
        import fondamental as FD
        G, _y, _f = FD._donnees_demo(2600)
        G.index = pd.bdate_range("2000-09-01", periods=len(G))
        autres = {"Démo": FD._donnees_demo(1500, graine=9)[0]}
    else:
        G = telecharger("GC=F")
        if G is None:
            raise SystemExit("Or introuvable sur Yahoo.")
        autres = {nom: telecharger(tk) for nom, tk in MARCHES.items()}
    log(f"Or : {len(G)} jours depuis {G.index[0]:%Y-%m-%d}")
    txt = rapport(G, autres)
    Path(a.sortie).mkdir(exist_ok=True)
    (Path(a.sortie) / "regime_repli.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    sys.exit(main())
