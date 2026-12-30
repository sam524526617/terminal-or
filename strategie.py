# -*- coding: utf-8 -*-
"""
STRATÉGIE DU TERMINAL : acheter et vendre quand le fondamental ET la technique vont dans le même sens
=====================================================================================================
Le terminal en direct ET les tests (backtest/test_final.py, test_ventes.py, test_deux_sens.py) utilisent ce même
fichier : ce qui est affiché est exactement ce qui a été mesuré. Règles du 30/12/2026.

ACHAT, si tout est vrai (séance précédente, ou dernière bougie H4 terminée) :
  1. régime : tendance haussière ou transition ;       2. clôture au-dessus de la moyenne 200 jours ;
  3. moyenne 50 en H4 qui monte ;                      4. score fondamental positif.
  Entrée au marché après une clôture 1 h au-dessus du plus haut des 20 heures précédentes.
VENTE, en miroir :
  1. régime : tendance baissière (pas la transition, où les ventes ont perdu) ;  2. clôture sous la moyenne 200 jours ;
  3. moyenne 50 en H4 qui baisse ;                     4. score fondamental négatif.
  Entrée au marché après une clôture 1 h sous le plus bas des 20 heures précédentes.
Stop : 2 ATR(14) en 1 h. Objectif : 2 R. Sortie au plus tard 48 bougies 1 h après l'entrée.
Pas d'entrée à ±30 min d'une annonce forte (règle de prudence du terminal).
"""
import numpy as np
import pandas as pd

import regime as RG

N_CASSURE, K_STOP, TP_R, MAX_H = 20, 2.0, 2.0, 48
NY = "America/New_York"
FRAIS_NUIT_VENTE = 0.02 / 365      # d'une vente : 2 % par an (prudent : selon le courtier, petit coût ou petit gain)
FRAIS_NUIT = 0.06 / 365      # financement d'un achat gardé la nuit : 6 % par an du montant de la position


def seance(idx):
    """Séance de l'or : 18 h -> 17 h à New York, datée du jour où elle se termine."""
    return (idx.tz_convert(NY) + pd.Timedelta(hours=6)).tz_localize(None).normalize()


def atr(df, n=14):
    pc = df["close"].shift(1)
    tr = pd.concat([df["high"] - df["low"], (df["high"] - pc).abs(), (df["low"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def journalier(h1):
    """Bougies quotidiennes par séance, faites avec les bougies 1 h."""
    g = h1.groupby(seance(h1.index))
    return pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(), "close": g["close"].last()})


def score_connu(T, serie):
    """Dernier score fondamental vraiment connu pendant chaque bougie : deux séances de retard, car les taux de la FRED
    sont publiés le lendemain. NaN si aucun score, ou s'il date de plus de 10 jours."""
    if serie is None or not len(serie):
        return np.full(len(T), np.nan)
    c = serie.dropna().sort_index()
    lim = (seance(T) - pd.Timedelta(days=1)).to_numpy()
    pos = np.searchsorted(c.index.to_numpy(), lim, side="left") - 1
    k = np.maximum(pos, 0)
    ok = (pos >= 0) & (lim - c.index.to_numpy()[k] <= np.timedelta64(10, "D"))
    return np.where(ok, c.to_numpy(float)[k], np.nan)


def preparer(h1, score=None):
    """h1 : bougies 1 h TERMINÉES (open, high, low, close), index = début de bougie, avec fuseau.
    score : score fondamental quotidien (recherche.py). Colonnes contexte / signal : achats sur la technique seule ;
    contexte_a / signal_a et contexte_v / signal_v : la stratégie complète, achats et ventes.
    Renvoie les conditions connues à la clôture de chaque bougie."""
    h1 = h1.dropna(subset=["open", "high", "low", "close"])
    T, cle = h1.index, seance(h1.index)
    c = h1["close"]
    J = journalier(h1)
    reg = RG.mesures(J)["regime"].reindex(J.index).shift(1).reindex(cle)
    s200 = J["close"].rolling(200).mean()
    h4 = c.resample("4h", label="right", closed="left").last().dropna()
    e50 = h4.ewm(span=50, adjust=False).mean()
    pente = (e50 - e50.shift(1)).dropna()
    fin = T + pd.Timedelta(hours=1)
    p = pd.merge_asof(pd.DataFrame({"t": fin}), pd.DataFrame({"t": pente.index.as_unit(fin.unit), "p": pente.to_numpy()}), on="t")["p"]
    X = pd.DataFrame({"regime": reg.to_numpy(), "s200": s200.shift(1).reindex(cle).to_numpy(),
                      "clot_veille": J["close"].shift(1).reindex(cle).to_numpy(), "pente_h4": p.to_numpy(),
                      "plafond": h1["high"].rolling(N_CASSURE).max().shift(1).to_numpy(), "atr": atr(h1).to_numpy(),
                      "close": c.to_numpy()}, index=T)
    X["ok_regime"] = X["regime"].isin(["hausse", "transition"])
    X["ok_200"] = X["clot_veille"] > X["s200"]
    X["ok_h4"] = X["pente_h4"] > 0
    X["contexte"] = X["ok_regime"] & X["ok_200"] & X["ok_h4"]
    X["signal"] = X["contexte"] & (X["close"] > X["plafond"])
    X["plancher"] = h1["low"].rolling(N_CASSURE).min().shift(1).to_numpy()
    X["score"] = score_connu(T, score)
    X["contexte_a"] = X["contexte"] & (X["score"] > 0)
    X["contexte_v"] = (X["regime"] == "baisse") & (X["clot_veille"] < X["s200"]) & (X["pente_h4"] < 0) & (X["score"] < 0)
    X["signal_a"] = X["contexte_a"] & (X["close"] > X["plafond"])
    X["signal_v"] = X["contexte_v"] & (X["close"] < X["plancher"])
    return X


def simuler(X, bid, ask, k_stop=K_STOP, tp=TP_R, max_h=MAX_H, signal=None, bloque=None):
    """Rejoue la stratégie. Achat au prix ASK, sortie au prix BID ; stop d'abord si stop et objectif dans la même bougie.
    Le dernier trade peut être encore ouvert (etat = « en cours »)."""
    sig = (X["signal"] if signal is None else signal).to_numpy(bool)
    OA = ask["open"].to_numpy(float)
    O, H, L, C = (bid[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    A, n, T = X["atr"].to_numpy(float), len(X), X.index
    out, i, idx = [], 0, np.flatnonzero(sig)
    libre = 0
    for i in idx:
        if i < libre or i + 1 >= n or not A[i] > 0 or (bloque is not None and bloque[i + 1]):
            continue
        k, prix, risque = i + 1, OA[i + 1], k_stop * A[i]
        stop, cible = prix - risque, prix + tp * risque if tp else np.inf
        fin, px, issue = None, None, "en cours"
        for j in range(k, min(k + max_h, n - 1) + 1):
            if j > k and O[j] <= stop:
                fin, px, issue = j, O[j], "stop"
            elif L[j] <= stop:
                fin, px, issue = j, stop, "stop"
            elif H[j] >= cible:
                fin, px, issue = j, cible, "objectif"
            elif j == k + max_h:
                fin, px, issue = j, C[j], "durée max"
            if fin is not None:
                break
        ouvert = fin is None
        j = n - 1 if ouvert else fin
        out.append({"t": T[k], "t_sortie": None if ouvert else T[j], "entree": prix, "stop": stop, "objectif": cible,
                    "risque": risque, "R": ((C[j] if ouvert else px) - prix) / risque, "issue": issue,
                    "nuits": len(pd.unique(seance(T[k:j + 1]))) - 1})

        if ouvert:
            break
        libre = fin + 1
    return pd.DataFrame(out)


def net(tr):
    """Retire les frais de nuit. La nuit du mercredi compte triple chez la plupart des courtiers : 7 nuits pour 5 passages."""
    if not len(tr):
        return tr
    tr = tr.copy()
    tr["R"] = tr["R"] - tr["nuits"] * 7 / 5 * FRAIS_NUIT * tr["entree"] / tr["risque"]
    return tr


def miroir(df):
    """Prix retournés : vendre l'or revient à acheter « −or »."""
    return pd.DataFrame({"open": -df["open"], "high": -df["low"], "low": -df["high"], "close": -df["close"]})


def simuler_ventes(X, bid, ask, signal, bloque=None, **k):
    """Les mêmes règles en miroir : vente au BID, rachat à l'ASK, frais de nuit compris. Prix rendus à l'endroit."""
    tr = simuler(X, miroir(ask), miroir(bid), signal=signal, bloque=bloque, **k)
    if not len(tr):
        return tr
    tr["R"] -= tr["nuits"] * 7 / 5 * FRAIS_NUIT_VENTE * tr["entree"].abs() / tr["risque"]
    tr[["entree", "stop", "objectif"]] *= -1
    return tr


def rejouer(X, bid, ask, bloque=None, depuis=None):
    """La stratégie complète, achats et ventes, frais compris. Colonne sens : 1 achat, −1 vente."""
    dep = pd.Series(True if depuis is None else X.index >= depuis, index=X.index)
    A = net(simuler(X, bid, ask, signal=X["signal_a"] & dep, bloque=bloque))
    V = simuler_ventes(X, bid, ask, X["signal_v"] & dep, bloque=bloque)
    morceaux = [d.assign(sens=s) for d, s in ((A, 1), (V, -1)) if len(d)]
    return pd.concat(morceaux).sort_values("t", ignore_index=True) if morceaux else pd.DataFrame()
