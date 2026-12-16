#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
STRATEGY ENGINE V1 (cahier des charges de Samuel) — test fidèle, 2022-2026
==========================================================================

Règles du document « Terminal Or — Strategy Engine V1 », codées telles quelles :
  • Macro : Z = (x − μ60) / σ60 pour DXY, taux réel 10 ans, taux 2 ans ; S = −clip(Z, −2, 2) / 2 ;
    M = 0,40 S_DXY + 0,30 S_réel + 0,30 S_2Y ; haussier si M ≥ +0,35, baissier si M ≤ −0,35.
  • Structure H1 : swings 2 bougies à gauche / 2 à droite, connus à la clôture de la 2ᵉ bougie suivante ;
    haussière si les deux derniers sommets et les deux derniers creux montent (HH + HL), baissière à l'inverse.
  • Entrée M5 (long ; short inversé) : sweep d'un swing low M5 confirmé (mèche dessous, clôture au-dessus) →
    MSS : clôture au-dessus du dernier swing high confirmé, sur une bougie de déplacement (corps ≥ 60 % de la
    bougie et ≥ 1,2 ATR14 M5) → FVG haussière dont la bougie de déplacement est celle du milieu → clôture
    au-dessus de la VWAP de séance → macro haussière et H1 haussière.
  • Ordre limite au milieu de la FVG, valable 6 bougies M5 ; annulé si la structure H1 change, si une annonce
    arrive ou si la séance se termine. Une seule entrée par sweep.
  • Stop : plus bas du sweep − 0,10 ATR14 M5. 50 % fermés à +1 R, stop du reste au prix d'entrée, reste visé
    sur la liquidité opposée (au moins 1,5 R, sinon setup rejeté).
  • Risque : 0,25 % par trade, 2 trades par séance au plus, arrêt après 2 pertes de suite ou −0,50 % dans la séance.
  • Annonces : pas d'entrée de 8 h à 9 h (New York) les jours de semaine (CPI, NFP… dont la date exacte n'est pas
    disponible dans l'historique : le document demande alors de bloquer), ni de 13 h 30 à 15 h les jours de Fed.

Points que le document laisse ouverts, tranchés AVANT de lancer le test (et notés dans le rapport) :
  1. « variation » macro = variation sur 20 séances (DXY en %, taux en points) ; μ60 et σ60 sur les 60 séances
     précédentes. Valeur de la veille seulement (aucune donnée du jour même).
  2. Le MSS doit arriver dans les 12 bougies M5 (1 h) après le sweep ; si le prix refait un plus bas sous le sweep
     avant, le setup est annulé.
  3. Liquidité opposée = le niveau le plus proche au-dessus de l'entrée parmi : sommets H1 confirmés des 5 derniers
     jours pas encore dépassés, plus haut de la séance précédente. Rien au-dessus → setup rejeté.
  4. Intraday : toute position encore ouverte est fermée à la fin de la séance (17 h New York).
  5. Séance et VWAP : séance 18 h → 17 h New York (celle du terminal), volume = volume Dukascopy (ticks).
  6. Exécution : achat au prix ASK, vente au prix BID (l'écart réel est payé) ; si stop et objectif tombent dans
     la même bougie, on compte le stop ; pas d'objectif touché dans la bougie d'entrée.

Variantes fixées à l'avance :
  A. V1 exacte (achats et ventes).
  B. V1 corrigée d'après nos backtests 2022-2026 : achats seulement + or au-dessus de sa moyenne 200 jours
     et pente H4 positive (le seul filtre qui a tenu), entrée au milieu de la FVG comme dans le document.
  C. Comme B mais entrée au marché à la clôture de la bougie FVG (nos tests : le FVG a perdu, le marché a tenu).
Contrôles : témoin au hasard (même contexte, mêmes stops et cibles, entrée tirée au sort), réglages voisins.

Lancement : python backtest/strategy_engine_v1.py
"""
import argparse
import concurrent.futures as cf
import io
import lzma
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
sys.path.insert(1, str(ICI.parent))

NY = "America/New_York"
URL_M1 = "https://datafeed.dukascopy.com/datafeed/XAUUSD/{y}/{m:02d}/{d:02d}/{cote}_candles_min_1.bi5"  # mois depuis 0
DOSSIER = ICI / ".donnees_h1" / "m1"
DEBUT_DONNEES = "2021-09-01"   # réchauffage des indicateurs ; résultats comptés à partir de 2022
FOMC = {pd.Timestamp(x).date() for x in (
    "2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14 "
    "2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13 "
    "2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18 "
    "2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10 "
    "2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09").split()}

PARAMS = dict(body=0.60, disp=1.2, expiration=6, buffer=0.10, tp1=1.0, cible_min=1.5, mss_max=12,
              trades_jour=2, pertes_suite=2, perte_jour_r=2.0, horizon_macro=20)


def log(*a):
    print(*a, file=sys.stderr, flush=True)


# ---------------------------------------------------------------- données M1 Dukascopy → M5
def un_jour(j, cote, s):
    f = DOSSIER / cote / f"{j:%Y%m%d}.bi5"
    if f.exists() and j < date.today() - timedelta(days=2):
        return f
    for essai in range(6):
        try:
            r = s.get(URL_M1.format(y=j.year, m=j.month - 1, d=j.day, cote=cote), timeout=(15, 60))
            if r.status_code == 404:
                f.write_bytes(b"")
                return f
            r.raise_for_status()
            f.write_bytes(r.content)
            return f
        except Exception:
            time.sleep(3 * (essai + 1))
    log(f"  échec {cote} {j}")
    return None


def lire_jour(f, j):
    brut = f.read_bytes()
    if not brut:
        return None
    data = lzma.decompress(brut)
    n = len(data) // 24
    if not n:
        return None
    ent = np.frombuffer(data[:n * 24], dtype=">i4").reshape(n, 6)
    vol = np.frombuffer(data[:n * 24], dtype=">f4").reshape(n, 6)[:, 5]
    t = pd.Timestamp(j, tz="UTC") + pd.to_timedelta(ent[:, 0].astype(np.int64), unit="s")
    return pd.DataFrame({"t": t, "a": ent[:, 1], "b": ent[:, 2], "c": ent[:, 3], "d": ent[:, 4], "vol": vol})


def charger_m1(cote):
    (DOSSIER / cote).mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0 (backtest terminal-or)"
    jours = [d.date() for d in pd.date_range(DEBUT_DONNEES, date.today() - timedelta(days=1)) if d.weekday() != 5]
    log(f"Bougies 1 minute {cote} : {len(jours)} jours…")
    with cf.ThreadPoolExecutor(8) as ex:
        fichiers = list(ex.map(lambda j: un_jour(j, cote, s), jours))
    blocs = [b for j, f in zip(jours, fichiers) if f for b in [lire_jour(f, j)] if b is not None]
    df = pd.concat(blocs)
    px = df[["a", "b", "c", "d"]].to_numpy(float)
    med = np.median(px[:, 0])
    div = next(d for d in (1000, 100, 10, 1) if 200 <= med / d <= 10000)
    px = px / div

    def coh(o):
        op, hi, lo, cl = (px[:, k] for k in o)
        return np.mean((lo <= np.minimum(op, cl) + 1e-9) & (hi >= np.maximum(op, cl) - 1e-9))
    o = max([(0, 3, 2, 1), (0, 1, 2, 3)], key=coh)
    out = pd.DataFrame({"open": px[:, o[0]], "high": px[:, o[1]], "low": px[:, o[2]], "close": px[:, o[3]],
                        "vol": df["vol"].to_numpy()}, index=pd.DatetimeIndex(df["t"]))
    out = out[out["vol"] > 0]
    out = out[~out.index.duplicated()].sort_index()
    log(f"  {len(out):,} minutes, {out.index[0]:%Y-%m-%d} → {out.index[-1]:%Y-%m-%d}, cohérence {coh(o):.1%}")
    return out


def m5(df):
    r = df.resample("5min", label="left", closed="left")
    out = pd.DataFrame({"open": r["open"].first(), "high": r["high"].max(), "low": r["low"].min(),
                        "close": r["close"].last(), "vol": r["vol"].sum()})
    return out.dropna()


# ---------------------------------------------------------------- macro
def macro(horizon):
    import yfinance as yf
    from fondamental import _close, _fred
    brut = yf.download("DX-Y.NYB", period="10y", progress=False, auto_adjust=False, threads=False)
    dxy = _close(brut, "DX-Y.NYB")
    reel, us2 = _fred("DFII10"), _fred("DGS2")
    if dxy is None or len(dxy) < 500 or len(reel) < 500 or len(us2) < 500:
        raise SystemExit("Données macro incomplètes : test arrêté (le document exige MACRO_DATA_INVALID).")
    D = pd.DataFrame({"dxy": dxy, "reel": reel, "us2": us2}).sort_index()
    D = D[D.index >= "2015-01-01"].ffill(limit=3).dropna()
    out = {}
    for h in sorted({horizon, 5, 20, 60}):
        x = pd.DataFrame({"dxy": D["dxy"].pct_change(h) * 100, "reel": D["reel"].diff(h), "us2": D["us2"].diff(h)})
        mu, sd = x.rolling(60).mean().shift(1), x.rolling(60).std().shift(1)
        S = -((x - mu) / sd).clip(-2, 2) / 2
        M = 0.40 * S["dxy"] + 0.30 * S["reel"] + 0.30 * S["us2"]
        out[h] = M.dropna()
    log(f"  macro : DXY {len(dxy)} j, réel 10 ans {len(reel)} j, 2 ans {len(us2)} j")
    return out


# ---------------------------------------------------------------- structure H1 et tendance
def swings(H, L, i):
    """Sommet/creux 2-2 au rang i (nécessite i-2 et i+2)."""
    sh = H[i] > H[i - 1] and H[i] > H[i - 2] and H[i] > H[i + 1] and H[i] > H[i + 2]
    sl = L[i] < L[i - 1] and L[i] < L[i - 2] and L[i] < L[i + 1] and L[i] < L[i + 2]
    return sh, sl


def structure_h1(bid5):
    h1 = bid5.resample("1h", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min",
                                                                "close": "last"}).dropna()
    H, L = h1["high"].to_numpy(), h1["low"].to_numpy()
    n = len(h1)
    etat = np.zeros(n)
    sommets, creux = [], []           # (rang du swing, prix)
    for k in range(4, n):
        i = k - 2                      # swing au rang i connu à la clôture de k
        sh, sl = swings(H, L, i)
        if sh:
            sommets.append((i, H[i]))
        if sl:
            creux.append((i, L[i]))
        if len(sommets) >= 2 and len(creux) >= 2:
            hh, hl = sommets[-1][1] > sommets[-2][1], creux[-1][1] > creux[-2][1]
            ll, lh = creux[-1][1] < creux[-2][1], sommets[-1][1] < sommets[-2][1]
            etat[k] = 1 if (hh and hl) else (-1 if (ll and lh) else 0)
    fin = h1.index + pd.Timedelta(hours=1)          # état connu à la clôture de la bougie H1
    conf_s = [(h1.index[i + 2] + pd.Timedelta(hours=1), h1.index[i], p) for i, p in sommets]
    conf_c = [(h1.index[i + 2] + pd.Timedelta(hours=1), h1.index[i], p) for i, p in creux]
    return pd.Series(etat, index=fin), conf_s, conf_c


def tendance(h1_bid):
    from recherche_combinee import seance
    c = h1_bid["close"]
    cle = seance(c.index)
    J = c.groupby(cle).last()
    s200 = J.rolling(200).mean()
    haut = (J > s200).shift(1)
    bas = (J < s200).shift(1)
    h4 = c.resample("4h", label="right", closed="left").last().dropna()
    e50 = h4.ewm(span=50, adjust=False).mean()
    pente = (e50 - e50.shift(1)).dropna()
    return haut, bas, pente


# ---------------------------------------------------------------- moteur
class Moteur:
    def __init__(s, bid, ask, macro_m, h1_etat, conf_s, conf_c, trend_long, trend_short, P):
        s.P = P
        T = bid.index
        s.T = T
        s.n = len(T)
        s.O, s.H, s.L, s.C = (bid[x].to_numpy(float) for x in ("open", "high", "low", "close"))
        s.OA, s.HA, s.LA, s.CA = (ask[x].to_numpy(float) for x in ("open", "high", "low", "close"))
        pc = np.r_[s.C[0], s.C[:-1]]
        tr = np.maximum(s.H - s.L, np.maximum(abs(s.H - pc), abs(s.L - pc)))
        s.A = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
        tny = T.tz_convert(NY)
        from recherche_combinee import seance
        cle = seance(T)
        s.cle = pd.factorize(cle)[0]
        s.cle_date = cle
        tp = (bid["high"] + bid["low"] + bid["close"]) / 3
        v = bid["vol"].clip(lower=1e-9)
        g = pd.Series(s.cle, index=T)
        s.VWAP = ((tp * v).groupby(g.to_numpy()).cumsum() / v.groupby(g.to_numpy()).cumsum()).to_numpy()
        mins = tny.hour * 60 + tny.minute
        dates_ny = tny.date
        wd = tny.weekday
        fomc = np.array([d in FOMC for d in dates_ny])
        # bougie M5 [t, t+5 min) : bloquée si elle touche la fenêtre
        s.news = ((wd < 5) & (mins + 5 > 8 * 60) & (mins < 9 * 60)) | (fomc & (mins + 5 > 13 * 60 + 30) & (mins < 15 * 60))
        s.heure_ny = tny.hour.to_numpy()
        s.wd = wd.to_numpy()
        fin = T + pd.Timedelta(minutes=5)
        # macro de la veille (date New York strictement antérieure)
        mm = macro_m.copy()
        mm.index = pd.DatetimeIndex(mm.index) + pd.Timedelta(days=1)   # connue le lendemain
        jny = pd.DatetimeIndex(pd.to_datetime(pd.Series(dates_ny)))
        mm = mm.reindex(mm.index.union(jny.unique())).ffill(limit=5)
        s.M = mm.reindex(jny).to_numpy()
        s.macro = np.where(s.M >= 0.35, 1, np.where(s.M <= -0.35, -1, 0))
        s.macro[~np.isfinite(s.M)] = 0
        # structure H1 connue à la clôture de la bougie M5
        e = pd.merge_asof(pd.DataFrame({"t": fin}), pd.DataFrame({"t": h1_etat.index, "e": h1_etat.to_numpy()}), on="t")
        s.h1 = np.nan_to_num(e["e"].to_numpy())
        s.conf_s, s.conf_c = conf_s, conf_c
        s.cs_t = np.array([c[0].value for c in conf_s])
        s.cc_t = np.array([c[0].value for c in conf_c])
        s.fin_ns = fin.asi8
        s.t_ns = T.asi8
        s.trend_l, s.trend_s = trend_long, trend_short
        # extrêmes de la séance précédente
        hi_s = pd.Series(s.H).groupby(s.cle).max()
        lo_s = pd.Series(s.L).groupby(s.cle).min()
        s.prev_hi = hi_s.shift(1).reindex(s.cle).to_numpy()
        s.prev_lo = lo_s.shift(1).reindex(s.cle).to_numpy()
        s.fin_seance = np.r_[s.cle[1:] != s.cle[:-1], True]

    # liquidité opposée (règle fixée : niveau le plus proche)
    def cible(s, k, sens, entree):
        now = s.fin_ns[k]
        cands = []
        if sens > 0:
            p = s.prev_hi[k]
            if np.isfinite(p) and p > entree:
                cands.append(p)
            j = np.searchsorted(s.cs_t, now, side="right")
            for q in range(j - 1, -1, -1):
                tc, tsw, prix = s.conf_s[q]
                if now - tsw.value > 5 * 86400e9:
                    break
                if prix <= entree:
                    continue
                a = np.searchsorted(s.t_ns, tsw.value + 3600e9)
                if a > k or s.H[a:k + 1].max() < prix:
                    cands.append(prix)
            return min(cands) if cands else np.nan
        p = s.prev_lo[k]
        if np.isfinite(p) and p < entree:
            cands.append(p)
        j = np.searchsorted(s.cc_t, now, side="right")
        for q in range(j - 1, -1, -1):
            tc, tsw, prix = s.conf_c[q]
            if now - tsw.value > 5 * 86400e9:
                break
            if prix >= entree:
                continue
            a = np.searchsorted(s.t_ns, tsw.value + 3600e9)
            if a > k or s.L[a:k + 1].min() > prix:
                cands.append(prix)
        return max(cands) if cands else np.nan

    def gerer(s, k, sens, prix_fill, entree, stop, cible_f):
        """Gestion depuis la bougie de remplissage k. Renvoie (rang de sortie, R, MFE, MAE)."""
        R0 = abs(entree - stop)
        tp1 = entree + sens * s.P["tp1"] * R0
        reste, gain, st, tp1_fait = 1.0, 0.0, stop, False
        mfe = mae = 0.0
        for j in range(k, s.n):
            if sens > 0:
                o, hi, lo, cl = s.OB_(j)
            else:
                o, hi, lo, cl = s.OA_(j)
            fav = (hi - prix_fill) if sens > 0 else (prix_fill - lo)
            adv = (prix_fill - lo) if sens > 0 else (hi - prix_fill)
            mfe, mae = max(mfe, fav / R0), max(mae, adv / R0)
            touche_stop = (lo <= st) if sens > 0 else (hi >= st)
            if touche_stop:
                px = st
                if j > k and ((sens > 0 and o <= st) or (sens < 0 and o >= st)):
                    px = o
                gain += reste * sens * (px - prix_fill)
                return j, gain / R0, mfe, mae
            if j > k:
                if not tp1_fait and ((hi >= tp1) if sens > 0 else (lo <= tp1)):
                    gain += 0.5 * sens * (tp1 - prix_fill)
                    reste, tp1_fait, st = 0.5, True, prix_fill
                    # même bougie : on suppose le pire (retour au prix d'entrée avant l'objectif)
                    if (lo <= st) if sens > 0 else (hi >= st):
                        return j, gain / R0, mfe, mae
                if (hi >= cible_f) if sens > 0 else (lo <= cible_f):
                    gain += reste * sens * (cible_f - prix_fill)
                    return j, gain / R0, mfe, mae
            if s.fin_seance[j]:
                gain += reste * sens * (cl - prix_fill)
                return j, gain / R0, mfe, mae
        return s.n - 1, (gain + reste * sens * (s.C[-1] - prix_fill)) / R0, mfe, mae

    def OB_(s, j):
        return s.O[j], s.H[j], s.L[j], s.C[j]

    def OA_(s, j):
        return s.OA[j], s.HA[j], s.LA[j], s.CA[j]

    def lancer(s, sens_ok=(1, -1), filtre_tendance=False, entree_marche=False):
        P = s.P
        O, H, L, C, A = s.O, s.H, s.L, s.C, s.A
        n = s.n
        trades, entonnoir = [], {x: 0 for x in ("sweep", "mss", "fvg", "vwap", "macro", "h1", "tendance", "cible",
                                                 "ordre", "rempli")}
        sw_h = sw_l = None        # derniers swings M5 confirmés (rang, prix)
        consomme_l = consomme_h = -1
        setup = {1: None, -1: None}
        ordre = None
        pos_fin = -1
        jour, n_jour, pertes_suite, perte_jour = -1, 0, 0, 0.0
        for t in range(5, n - 1):
            if s.cle[t] != jour:
                jour, n_jour, pertes_suite, perte_jour = s.cle[t], 0, 0, 0.0
            bloque = n_jour >= P["trades_jour"] or pertes_suite >= P["pertes_suite"] or perte_jour <= -P["perte_jour_r"]
            # --- ordre en attente
            if ordre is not None and t > ordre["place"]:
                sens = ordre["sens"]
                annule = (t > ordre["place"] + P["expiration"] or s.news[t] or s.h1[t - 1] != sens
                          or s.cle[t] != ordre["jour"] or bloque or t <= pos_fin)
                if annule:
                    ordre = None
                else:
                    if sens > 0:
                        rempli = s.LA[t] <= ordre["entree"]
                        px = min(s.OA[t], ordre["entree"])
                    else:
                        rempli = s.H[t] >= ordre["entree"]
                        px = max(s.O[t], ordre["entree"])
                    if rempli:
                        j, r, mfe, mae = s.gerer(t, sens, px, ordre["entree"], ordre["stop"], ordre["cible"])
                        trades.append({"t": s.T[t], "sens": sens, "R": r, "macro": s.M[t], "heure": s.heure_ny[t],
                                       "jour_sem": s.wd[t], "mfe": mfe, "mae": mae, "R0": abs(ordre["entree"] - ordre["stop"]),
                                       "k_cible": abs(ordre["cible"] - ordre["entree"]) / abs(ordre["entree"] - ordre["stop"])})
                        entonnoir["rempli"] += 1
                        pos_fin = j
                        n_jour += 1
                        pertes_suite = pertes_suite + 1 if r < 0 else 0
                        perte_jour += r
                        ordre = None
            # --- détection des setups (à la clôture de t)
            for sens in (1, -1):
                st = setup[sens]
                if st is None:
                    continue
                if st["etape"] == "mss":
                    if (sens > 0 and L[t] < st["ext"]) or (sens < 0 and H[t] > st["ext"]) or t - st["t"] > P["mss_max"]:
                        setup[sens] = None
                        continue
                    if (sens > 0 and C[t] > st["niveau"]) or (sens < 0 and C[t] < st["niveau"]):
                        corps = abs(C[t] - O[t])
                        rng = H[t] - L[t]
                        bon_sens = (C[t] > O[t]) if sens > 0 else (C[t] < O[t])
                        if bon_sens and rng > 0 and corps / rng >= P["body"] and corps >= P["disp"] * A[t]:
                            entonnoir["mss"] += 1
                            st["etape"], st["m"] = "fvg", t
                        else:
                            setup[sens] = None
                elif st["etape"] == "fvg" and t == st["m"] + 1:
                    m = st["m"]
                    setup[sens] = None
                    if sens > 0 and L[t] > H[m - 1]:
                        lo_z, hi_z = H[m - 1], L[t]
                    elif sens < 0 and H[t] < L[m - 1]:
                        lo_z, hi_z = H[t], L[m - 1]
                    else:
                        continue
                    entonnoir["fvg"] += 1
                    if not ((sens > 0 and C[t] > s.VWAP[t]) or (sens < 0 and C[t] < s.VWAP[t])):
                        continue
                    entonnoir["vwap"] += 1
                    if s.macro[t] != sens:
                        continue
                    entonnoir["macro"] += 1
                    if s.h1[t] != sens:
                        continue
                    entonnoir["h1"] += 1
                    if filtre_tendance:
                        tr = s.trend_l[t] if sens > 0 else s.trend_s[t]
                        if not tr:
                            continue
                    entonnoir["tendance"] += 1
                    if entree_marche:
                        entree = s.OA[t + 1] if sens > 0 else s.O[t + 1]
                    else:
                        entree = (lo_z + hi_z) / 2
                    stop = st["ext"] - sens * P["buffer"] * A[t]
                    R0 = (entree - stop) * sens
                    if not (R0 > 0):
                        continue
                    cb = s.cible(t, sens, entree)
                    if not np.isfinite(cb) or abs(cb - entree) < P["cible_min"] * R0:
                        continue
                    entonnoir["cible"] += 1
                    if ordre is not None or t < pos_fin or bloque or s.news[t] or sens not in sens_ok:
                        continue
                    entonnoir["ordre"] += 1
                    if entree_marche:
                        k = t + 1
                        if s.news[k] or s.cle[k] != s.cle[t]:
                            continue
                        j, r, mfe, mae = s.gerer(k, sens, entree, entree, stop, cb)
                        trades.append({"t": s.T[k], "sens": sens, "R": r, "macro": s.M[k], "heure": s.heure_ny[k],
                                       "jour_sem": s.wd[k], "mfe": mfe, "mae": mae, "R0": R0, "k_cible": abs(cb - entree) / R0})
                        entonnoir["rempli"] += 1
                        pos_fin = j
                        n_jour += 1
                        pertes_suite = pertes_suite + 1 if r < 0 else 0
                        perte_jour += r
                    else:
                        ordre = {"sens": sens, "entree": entree, "stop": stop, "cible": cb, "place": t, "jour": s.cle[t]}
            # --- sweeps (à la clôture de t, sur les swings confirmés avant t)
            if sw_l is not None and sw_l[0] != consomme_l:
                if C[t] < sw_l[1]:
                    consomme_l = sw_l[0]            # cassé sans réintégration : niveau perdu
                elif L[t] < sw_l[1]:
                    consomme_l = sw_l[0]
                    entonnoir["sweep"] += 1
                    if sw_h is not None and (setup[1] is None or setup[1]["etape"] == "mss"):
                        setup[1] = {"etape": "mss", "t": t, "ext": L[t], "niveau": sw_h[1]}
            if sw_h is not None and sw_h[0] != consomme_h:
                if C[t] > sw_h[1]:
                    consomme_h = sw_h[0]
                elif H[t] > sw_h[1]:
                    consomme_h = sw_h[0]
                    entonnoir["sweep"] += 1
                    if sw_l is not None and (setup[-1] is None or setup[-1]["etape"] == "mss"):
                        setup[-1] = {"etape": "mss", "t": t, "ext": H[t], "niveau": sw_l[1]}
            # --- nouveaux swings M5 confirmés à la clôture de t (swing au rang t-2)
            sh, sl = swings(H, L, t - 2)
            if sh:
                sw_h = (t - 2, H[t - 2])
            if sl:
                sw_l = (t - 2, L[t - 2])
        return pd.DataFrame(trades), entonnoir


# ---------------------------------------------------------------- statistiques
def fx(v, d=2, s=True, u=""):
    if v is None or not np.isfinite(v):
        return "—"
    t = f"{v:+.{d}f}" if s else f"{v:.{d}f}"
    return t.replace(".", ",").replace("-", "−") + u


def stats(tr, d0, d1):
    if len(tr) == 0:
        return {"n": 0}
    x = tr[(tr["t"] >= d0) & (tr["t"] < d1)]
    r = x["R"].to_numpy()
    n = len(r)
    mois = max((min(d1, pd.Timestamp.now(tz="UTC")) - d0).days / 30.44, 1)
    if n == 0:
        return {"n": 0, "mois": mois}
    eq = np.cumsum(r)
    dd = float((np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]).max())
    g, p = r[r > 0].sum(), -r[r < 0].sum()
    serie, pire = 0, 0
    for v in r:
        serie = serie + 1 if v < 0 else 0
        pire = max(pire, serie)
    sd = r.std(ddof=1) if n > 1 else np.nan
    return {"n": n, "gagn": (r > 0).mean() * 100, "pf": g / p if p > 0 else np.nan, "moy": r.mean(),
            "t": r.mean() / sd * np.sqrt(n) if n > 1 and sd > 0 else np.nan, "tot": r.sum(), "mois": mois,
            "rm": r.sum() / mois, "dd": dd, "serie": pire, "mfe": x["mfe"].mean(), "mae": x["mae"].mean()}


PERIODES = [("2022-2024 (recherche)", "2022-01-01", "2025-01-01"), ("2025 (validation)", "2025-01-01", "2026-01-01"),
            ("2026 (test)", "2026-01-01", "2027-01-01"), ("Total 2022-2026", "2022-01-01", "2027-01-01")]


def tableau(tr):
    L = ["| Période | Trades | Gagnants | Profit factor | R moyen par trade | t | **R par mois** | % par mois à 0,25 % | "
         "Creux max | Pire série de pertes |", "|---|---|---|---|---|---|---|---|---|---|"]
    for nom, a, b in PERIODES:
        s = stats(tr, pd.Timestamp(a, tz="UTC"), pd.Timestamp(b, tz="UTC"))
        if s.get("n", 0) == 0:
            L.append(f"| {nom} | 0 | — | — | — | — | — | — | — | — |")
            continue
        L.append(f"| {nom} | {s['n']} | {s['gagn']:.0f} % | {fx(s['pf'], 2, False)} | {fx(s['moy'])} | {fx(s['t'], 2, False)} | "
                 f"**{fx(s['rm'])}** | {fx(s['rm'] * 0.25, 2, u=' %')} | {fx(s['dd'], 1, False, ' R')} | {s['serie']} |")
    return L


def temoin(mot, tr, sens_ok, filtre_tendance, rng, tirages=100):
    """Même contexte (macro, H1, VWAP, tendance, hors annonces), même nombre de trades, mêmes stops (en ATR)
    et mêmes cibles (en R), mais heure d'entrée tirée au sort : la séquence sweep → MSS → FVG apporte-t-elle quelque chose ?"""
    if len(tr) < 10:
        return None
    t0 = np.searchsorted(mot.T, pd.Timestamp("2022-01-01", tz="UTC"))
    idx = np.arange(t0, mot.n - 2)
    res = []
    for sens in sens_ok:
        sub = tr[tr["sens"] == sens]
        if len(sub) < 5:
            continue
        ctx = (mot.macro[idx] == sens) & (mot.h1[idx] == sens) & ~mot.news[idx + 1] & \
              ((mot.C[idx] > mot.VWAP[idx]) if sens > 0 else (mot.C[idx] < mot.VWAP[idx])) & \
              (mot.cle[idx + 1] == mot.cle[idx])
        if filtre_tendance:
            ctx &= (mot.trend_l[idx] if sens > 0 else mot.trend_s[idx])
        pool = idx[ctx]
        k_atr = (sub["R0"].to_numpy() / np.maximum(mot.A[mot.T.searchsorted(pd.DatetimeIndex(sub["t"])) - 1], 1e-9))
        kc = sub["k_cible"].to_numpy()
        res.append((sens, pool, k_atr, kc, len(sub)))
    moy = []
    for _ in range(tirages):
        rr = []
        for sens, pool, k_atr, kc, nb in res:
            if len(pool) < nb:
                continue
            for t in rng.choice(pool, nb, replace=False):
                k = t + 1
                px = mot.OA[k] if sens > 0 else mot.O[k]
                R0 = k_atr[rng.integers(len(k_atr))] * mot.A[t]
                stop = px - sens * R0
                cb = px + sens * kc[rng.integers(len(kc))] * R0
                rr.append(mot.gerer(k, sens, px, px, stop, cb)[1])
        if rr:
            moy.append(np.mean(rr))
    return np.array(moy)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sortie", default="resultats_derive")
    a = ap.parse_args()
    bid = m5(charger_m1("BID"))
    ask = m5(charger_m1("ASK"))
    com = bid.index.intersection(ask.index)
    bid, ask = bid.loc[com], ask.loc[com]
    log(f"M5 : {len(bid):,} bougies")
    MAC = macro(PARAMS["horizon_macro"])
    etat, cs, cc = structure_h1(bid)
    # tendance (moyenne 200 jours et pente H4) depuis les bougies H1 en cache, plus longues
    from derive_nuit import charger as charger_h1
    h1 = charger_h1("2020-06-01", ICI / ".donnees_h1")
    haut, bas, pente = tendance(h1)
    from recherche_combinee import seance
    cle5 = seance(bid.index)
    tl = haut.reindex(cle5).fillna(False).to_numpy(bool)
    ts = bas.reindex(cle5).fillna(False).to_numpy(bool)
    fin = bid.index + pd.Timedelta(minutes=5)
    p = pd.merge_asof(pd.DataFrame({"t": fin}), pd.DataFrame({"t": pente.index, "p": pente.to_numpy()}), on="t")["p"].to_numpy()
    p = np.nan_to_num(p)
    trend_l, trend_s = tl & (p > 0), ts & (p < 0)

    def moteur(P=PARAMS, h=None):
        return Moteur(bid, ask, MAC[h or P["horizon_macro"]], etat, cs, cc, trend_l, trend_s, P)

    mot = moteur()
    rng = np.random.default_rng(11)
    L = ["# Strategy Engine V1 — test fidèle du cahier des charges (or, 2022-2026)", "",
         f"Bougies 5 minutes Dukascopy (BID et ASK) du {bid.index[0]:%d/%m/%Y} au {bid.index[-1]:%d/%m/%Y}, "
         "achat au prix ASK, vente au prix BID. Macro : DXY (Yahoo), taux réel 10 ans DFII10 et taux 2 ans DGS2 (FRED), "
         "valeur de la veille. Résultats en R (1 R = perte si le stop est touché), comptés à partir du 01/01/2022. "
         "Règles fixées avant de lancer, aucun réglage ajusté sur les résultats.", ""]
    variantes = [("A. V1 exacte (achats et ventes)", (1, -1), False, False),
                 ("B. V1 corrigée : achats seulement + filtre de tendance (entrée FVG)", (1,), True, False),
                 ("C. V1 corrigée : achats seulement + filtre de tendance (entrée au marché)", (1,), True, True)]
    res = {}
    for nom, so, ft, em in variantes:
        tr, ent = mot.lancer(so, ft, em)
        if len(tr):
            tr = tr[tr["t"] >= pd.Timestamp("2022-01-01", tz="UTC")].reset_index(drop=True)
        res[nom] = (tr, ent)
        L += [f"## {nom}", ""] + tableau(tr) + [""]
        if nom.startswith("A") and len(tr):
            L += ["Entonnoir (combien de setups passent chaque étape, achats + ventes, depuis 09/2021) : "
                  + " → ".join(f"{k} {v:,}".replace(",", " ") for k, v in ent.items()), ""]
            for sens, lib in ((1, "Achats"), (-1, "Ventes")):
                sub = tr[tr["sens"] == sens]
                s = stats(sub, pd.Timestamp("2022-01-01", tz="UTC"), pd.Timestamp("2027-01-01", tz="UTC"))
                if s.get("n", 0):
                    L.append(f"- **{lib}** : {s['n']} trades, {s['gagn']:.0f} % gagnants, {fx(s['moy'])} R par trade, "
                             f"**{fx(s['rm'])} R par mois**, creux max {fx(s['dd'], 1, False, ' R')}.")
            seg = tr.assign(sess=np.select([tr["heure"].between(3, 7), tr["heure"].between(8, 16)], ["Londres (3 h-8 h NY)", "New York (8 h-17 h)"], "Asie (18 h-3 h NY)"))
            L += ["", "Par séance : " + " · ".join(f"{k} {len(g)} trades, {fx(g['R'].mean())} R" for k, g in seg.groupby("sess")),
                  "Par force de la macro : " + " · ".join(
                      f"{k} {len(g)} trades, {fx(g['R'].mean())} R" for k, g in
                      tr.assign(f=np.where(tr["macro"].abs() >= 0.6, "|M| ≥ 0,6", "0,35 ≤ |M| < 0,6")).groupby("f")),
                  f"MFE moyen {fx(tr['mfe'].mean(), 2, False)} R, MAE moyen {fx(tr['mae'].mean(), 2, False)} R "
                  f"(jusqu'où le trade est allé en faveur / contre, en R), stop moyen {fx(tr['R0'].mean(), 2, False)} $.", ""]
        w = temoin(mot, tr, so, ft, rng)
        if w is not None and len(w):
            L += [f"Témoin au hasard (même contexte, mêmes stops et cibles, 100 tirages) : R moyen par trade médian "
                  f"{fx(np.median(w))}, la stratégie fait mieux que **{(w < tr['R'].mean()).mean() * 100:.0f} %** des tirages.", ""]
    # réglages voisins sur la V1 exacte
    L += ["## Réglages voisins (V1 exacte)", "",
          "Corps ≥ 0,5 / 0,6 / 0,7 × déplacement ≥ 1,0 / 1,2 / 1,5 ATR × expiration 3 / 6 / 12 bougies, "
          "plus la macro sur 5 / 20 / 60 séances. Une règle solide reste positive autour de ses réglages.", ""]
    vs = []
    for b in (0.5, 0.6, 0.7):
        for d in (1.0, 1.2, 1.5):
            for e in (3, 6, 12):
                P = dict(PARAMS, body=b, disp=d, expiration=e)
                mot.P = P
                tr, _ = mot.lancer((1, -1))
                if len(tr):
                    tr = tr[tr["t"] >= pd.Timestamp("2022-01-01", tz="UTC")]
                vs.append(tr["R"].sum() / stats(tr, pd.Timestamp("2022-01-01", tz="UTC"), pd.Timestamp("2027-01-01", tz="UTC"))["mois"] if len(tr) else 0.0)
    vs = np.array(vs)
    L.append(f"- 27 réglages voisins : **{(vs > 0).sum()} positifs sur 27**, R par mois médian {fx(np.median(vs))} "
             f"(du pire {fx(vs.min())} au meilleur {fx(vs.max())}).")
    mot.P = PARAMS
    for h in (5, 60):
        tr, _ = moteur(h=h).lancer((1, -1))
        if len(tr):
            tr = tr[tr["t"] >= pd.Timestamp("2022-01-01", tz="UTC")]
        s = stats(tr, pd.Timestamp("2022-01-01", tz="UTC"), pd.Timestamp("2027-01-01", tz="UTC"))
        L.append(f"- Macro sur {h} séances au lieu de 20 : {s.get('n', 0)} trades, {fx(s.get('rm', np.nan))} R par mois.")
    L += ["", "Mesure du passé, pas une promesse. Le document le dit lui-même : ne pas annoncer de rentabilité avant "
          "validation hors échantillon et analyse de robustesse."]
    txt = "\n".join(L)
    Path(a.sortie).mkdir(exist_ok=True)
    (Path(a.sortie) / "strategy_engine_v1.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    sys.exit(main())
