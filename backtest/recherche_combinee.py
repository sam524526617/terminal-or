#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RECHERCHE DE STRATÉGIES EN IMBRIQUANT LES INDICATEURS (or, bougies 1 heure)
======================================================================================

On assemble des briques et on essaie toutes les combinaisons :
  • DÉCLENCHEUR (bougie 1 h close) : cassure du plus haut/bas de 20 h ; repli RSI 2 (< 10 / > 90) ;
    grande bougie de momentum (amplitude > 1,5 ATR, clôture dans les 20 % extrêmes) ; croisement de la moyenne 20 h.
  • FILTRES (0, 1 ou 2 à la fois) : régime du terminal dans le sens du trade ; régime sans tendance ; or au-dessus/
    en dessous de sa moyenne 200 jours ; tendance H4 (pente de la moyenne 50 H4) ; volatilité haute ou basse ;
    session (Asie, Londres, New York) ; fondamental du terminal dans le sens du trade.
  • SENS : achat ou vente. • SORTIE : stop 1 / 1,5 / 2,5 ATR(14) H1, objectif 1 / 2 / 3 R, 24 h maximum.

Exécution réaliste : entrée à l'ouverture de la bougie suivante, ACHAT AU PRIX ASK et vente au prix BID (l'écart réel
est payé, y compris aux heures où il s'élargit). Si stop et objectif sont touchés dans la même bougie : on compte le stop.
Une seule position à la fois par stratégie.

Méthode pour ne pas se mentir (le piège : sur des milliers d'essais, certains « marchent » par hasard) :
  1. RECHERCHE (2008-2016, ou 2022-2024 avec --recent) : classement par la solidité statistique (t = moyenne ÷ écart-type × √n), 150 trades minimum ;
  2. TÉMOIN DU HASARD : même recherche, mêmes nombres de trades, mais entrées tirées au sort → jusqu'où monte le
     « meilleur » par pure chance. Seules les stratégies qui dépassent ce niveau sont gardées ;
  3. VALIDATION (2017-2021, ou 2025) (moyenne > 0 et t > 1) ;
  4. TEST FINAL (2022-2026, ou 2026), regardé une seule fois, pour celles qui ont passé 1 à 3.

Lancement : python backtest/recherche_combinee.py  (bougies BID+ASK du cache Dukascopy ; --demo pour un essai)
"""
import argparse
import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
sys.path.insert(1, str(ICI.parent))
import regime as RG  # noqa: E402
from derive_nuit import NY, atr  # noqa: E402

P_RECH = ("2008-01-01", "2017-01-01")
P_VALID = ("2017-01-01", "2022-01-01")
P_TEST = ("2022-01-01", "2100-01-01")
MIN_TRADES = 150
STOPS, CIBLES, MAX_BARRES = (1.0, 1.5, 2.5), (1.0, 2.0, 3.0), 24
N_HASARD = 20


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def fx(v, d=2, s=True, u=""):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return "—"
    t = f"{v:+.{d}f}" if s else f"{v:.{d}f}"
    return t.replace(".", ",").replace("-", "−") + u


# ---------------------------------------------------------------- résultats de chaque entrée possible
@njit(cache=True)
def issues(OA, HA, LA, CA, OB, HB, LB, CB, a, k, tp, maxb, sens):
    n = len(OB)
    R = np.full(n, np.nan)
    EX = np.full(n, -1, np.int64)
    for i in range(n - 2):
        if not (a[i] > 0):
            continue
        j0 = i + 1
        r = k * a[i]
        if sens > 0:
            e = OA[j0]
            stop, tgt = e - r, e + tp * r
        else:
            e = OB[j0]
            stop, tgt = e + r, e - tp * r
        fin = min(i + maxb, n - 1)
        sortie, jx = np.nan, fin
        for j in range(j0, fin + 1):
            if sens > 0:
                if j > j0 and OB[j] <= stop:
                    sortie, jx = OB[j], j
                    break
                if LB[j] <= stop:
                    sortie, jx = stop, j
                    break
                if HB[j] >= tgt:
                    sortie, jx = (OB[j] if (j > j0 and OB[j] > tgt) else tgt), j
                    break
            else:
                if j > j0 and OA[j] >= stop:
                    sortie, jx = OA[j], j
                    break
                if HA[j] >= stop:
                    sortie, jx = stop, j
                    break
                if LA[j] <= tgt:
                    sortie, jx = (OA[j] if (j > j0 and OA[j] < tgt) else tgt), j
                    break
        if np.isnan(sortie):
            sortie = CB[fin] if sens > 0 else CA[fin]
        R[i] = sens * (sortie - e) / r
        EX[i] = jx
    return R, EX


@njit(cache=True)
def choisir(idx, R, EX):
    """Indices des trades pris (une position à la fois)."""
    pris = np.empty(len(idx), np.int64)
    m, fin = 0, -1
    for t in range(len(idx)):
        i = idx[t]
        if i > fin and not np.isnan(R[i]):
            pris[m] = i
            m += 1
            fin = EX[i]
    return pris[:m]


def stat(r):
    n = len(r)
    if n < 2:
        return {"n": n, "moy": np.nan, "t": np.nan, "tot": float(np.sum(r)) if n else 0.0}
    sd = r.std(ddof=1)
    return {"n": n, "moy": float(r.mean()), "t": float(r.mean() / sd * np.sqrt(n)) if sd > 0 else 0.0, "tot": float(r.sum()),
            "gagn": float((r > 0).mean() * 100)}


# ---------------------------------------------------------------- briques
def seance(idx):
    return (idx.tz_convert(NY) + pd.Timedelta(hours=6)).tz_localize(None).normalize()


def briques(bid, compo=None):
    c, h, l, o = bid["close"], bid["high"], bid["low"], bid["open"]
    T = bid.index
    a14 = atr(bid, 14)
    a100 = atr(bid, 100)
    # quotidien (séance 18 h → 17 h New York), valeur de la veille
    cle = seance(T)
    J = pd.DataFrame({"open": o.groupby(cle).first(), "high": h.groupby(cle).max(), "low": l.groupby(cle).min(), "close": c.groupby(cle).last()})
    M = RG.mesures(J)
    reg = M["regime"].reindex(J.index).shift(1).reindex(cle).fillna("transition").to_numpy()
    s200 = J["close"].rolling(200).mean()
    au_dessus = (J["close"] > s200).shift(1).reindex(cle).fillna(False).to_numpy(bool)
    en_dessous = (J["close"] < s200).shift(1).reindex(cle).fillna(False).to_numpy(bool)
    # H4 : pente de la moyenne 50, connue à la fin de la bougie H4
    h4 = c.resample("4h", label="right", closed="left").last().dropna()
    e50 = h4.ewm(span=50, adjust=False).mean()
    pente = (e50 - e50.shift(1)).dropna()
    fin_h1 = T + pd.Timedelta(hours=1)
    p = pd.merge_asof(pd.DataFrame({"t": fin_h1}), pd.DataFrame({"t": pente.index, "p": pente.to_numpy()}), on="t")["p"].to_numpy()
    # H1
    d = c.diff()
    hm = d.clip(lower=0).ewm(alpha=1 / 2, adjust=False).mean()
    bm = (-d.clip(upper=0)).ewm(alpha=1 / 2, adjust=False).mean()
    rsi2 = (100 - 100 / (1 + hm / bm.replace(0, np.nan))).to_numpy()
    dhi, dlo = h.rolling(20).max().shift(1).to_numpy(), l.rolling(20).min().shift(1).to_numpy()
    ema = c.ewm(span=20, adjust=False).mean()
    C, H, L = c.to_numpy(), h.to_numpy(), l.to_numpy()
    rng = H - L
    pos = np.where(rng > 0, (C - L) / np.where(rng > 0, rng, 1), 0.5)
    A = a14.to_numpy()
    ratio = (a14 / a100).to_numpy()
    au_ema = (c > ema).to_numpy()
    croise_h = au_ema & ~np.r_[False, au_ema[:-1]]
    croise_b = ~au_ema & np.r_[False, au_ema[:-1]]
    heure = T.tz_convert(NY).hour
    decl = {
        "Cassure 20 h": (C > dhi, C < dlo),
        "Repli RSI 2": (rsi2 < 10, rsi2 > 90),
        "Grande bougie": ((rng > 1.5 * A) & (pos > 0.8), (rng > 1.5 * A) & (pos < 0.2)),
        "Croisement moyenne 20 h": (croise_h, croise_b),
    }
    filt = {
        "régime dans le sens": (reg == "hausse", reg == "baisse"),
        "régime sans tendance": (np.isin(reg, ["range", "transition"]),) * 2,
        "dans le sens de la moyenne 200 j": (au_dessus, en_dessous),
        "tendance H4 dans le sens": (np.nan_to_num(p) > 0, np.nan_to_num(p) < 0),
        "volatilité haute": (np.nan_to_num(ratio) > 1.2,) * 2,
        "volatilité basse": ((ratio < 0.8) & np.isfinite(ratio),) * 2,
        "session Asie": (np.isin(heure, [19, 20, 21, 22, 23, 0, 1, 2]),) * 2,
        "session Londres": (np.isin(heure, [3, 4, 5, 6, 7]),) * 2,
        "session New York": (np.isin(heure, [8, 9, 10, 11, 12, 13, 14, 15]),) * 2,
    }
    if compo is not None:
        f = compo.reindex(pd.DatetimeIndex(sorted(set(cle))), method="ffill").shift(1).reindex(cle).to_numpy()
        filt["fondamental dans le sens"] = (np.nan_to_num(f) >= 10, np.nan_to_num(f) <= -10)
    for k in decl:
        decl[k] = tuple(np.nan_to_num(x).astype(bool) for x in decl[k])
    return decl, filt, A


# ---------------------------------------------------------------- recherche
def rapport(bid, ask, compo):
    T = bid.index
    decl, filt, A = briques(bid, compo)
    arr = lambda df: [df[x].to_numpy(float) for x in ("open", "high", "low", "close")]
    OA, HA, LA, CA = arr(ask)
    OB, HB, LB, CB = arr(bid)
    log("Issues de toutes les entrées possibles…")
    IS = {}
    for k in STOPS:
        for tp in CIBLES:
            for s in (1, -1):
                IS[(k, tp, s)] = issues(OA, HA, LA, CA, OB, HB, LB, CB, A, k, tp, MAX_BARRES, s)
    per = lambda p: (T >= pd.Timestamp(p[0], tz="UTC")) & (T < pd.Timestamp(p[1], tz="UTC"))
    m_r, m_v, m_t = per(P_RECH), per(P_VALID), per(P_TEST)
    combos = [()] + [(f,) for f in filt] + list(itertools.combinations(filt, 2))
    combos = [c for c in combos if not ({"régime dans le sens", "régime sans tendance"} <= set(c))
              and sum(x.startswith("session") for x in c) < 2 and not ({"volatilité haute", "volatilité basse"} <= set(c))]
    strategies = []
    for dn, (dl, ds) in decl.items():
        for c in combos:
            for s in (1, -1):
                m = (dl if s > 0 else ds).copy()
                for f in c:
                    m &= filt[f][0 if s > 0 else 1]
                for k in STOPS:
                    for tp in CIBLES:
                        strategies.append((dn, c, s, k, tp, m))
    log(f"{len(strategies)} stratégies à évaluer…")

    def evaluer(m, k, tp, s, masque):
        R, EX = IS[(k, tp, s)]
        pris = choisir(np.flatnonzero(m & masque), R, EX)
        return R[pris], pris

    res = []
    for dn, c, s, k, tp, m in strategies:
        r, _p = evaluer(m, k, tp, s, m_r)
        st = stat(r)
        res.append(st | {"decl": dn, "filtres": c, "sens": s, "k": k, "tp": tp})
    ok = [x for x in res if x["n"] >= MIN_TRADES]
    ok.sort(key=lambda x: -x["t"])

    # témoin du hasard : mêmes nombres de signaux, positions tirées au sort dans la période de recherche
    log("Témoin du hasard…")
    rng = np.random.default_rng(123)
    idx_r = np.flatnonzero(m_r)
    maxima = []
    for rep in range(N_HASARD):
        best = -np.inf
        for dn, c, s, k, tp, m in strategies:
            nsig = int((m & m_r).sum())
            if nsig < MIN_TRADES:
                continue
            fake = np.zeros(len(T), bool)
            fake[rng.choice(idx_r, size=nsig, replace=False)] = True
            r, _ = evaluer(fake, k, tp, s, m_r)
            if len(r) >= MIN_TRADES:
                st = stat(r)
                best = max(best, st["t"])
        maxima.append(best)
        log(f"  tirage {rep + 1}/{N_HASARD} : meilleur t au hasard = {best:.2f}")
    seuil = float(np.percentile(maxima, 95))

    def nom(x):
        f = " + ".join(x["filtres"]) if x["filtres"] else "aucun filtre"
        return f'{"Achat" if x["sens"] > 0 else "Vente"} · {x["decl"]} · {f} · stop {fx(x["k"], 1, False)} ATR, objectif {fx(x["tp"], 0, False)} R'

    an = lambda p: p[0][:4]
    titre_p = f"{an(P_RECH)}-{T[-1]:%Y}"
    L = [f"# Recherche de stratégies en imbriquant les indicateurs (or, H1, {titre_p})", "",
         f"Bougies 1 heure Dukascopy BID et ASK de {T[0]:%m/%Y} à {T[-1]:%m/%Y}. Achat au prix ASK, vente au prix BID (écart réel payé). "
         f"**{len(strategies)} stratégies** essayées (4 déclencheurs × {len(combos)} combinaisons de filtres × 2 sens × 9 sorties). "
         f"Recherche {P_RECH[0][:7]} → {P_RECH[1][:7]}, validation {P_VALID[0][:7]} → {P_VALID[1][:7]}, test final à partir de {P_TEST[0][:7]}. "
         f"{MIN_TRADES} trades minimum en recherche. "
         "1 R = la perte si le stop est touché.", ""]
    L += ["## 1. Le niveau du hasard", "",
          f"Même recherche avec des entrées tirées au sort ({N_HASARD} fois) : la « meilleure » stratégie atteint par pure chance un t "
          f"médian de **{fx(float(np.median(maxima)), 2, False)}**, et jusqu'à **{fx(seuil, 2, False)}** (95 %). "
          f"Le meilleur t réel est **{fx(ok[0]['t'], 2, False) if ok else '—'}**.", "",
          "Lecture : une stratégie qui ne dépasse pas ce niveau peut très bien n'être qu'un coup de chance, même si son total paraît beau.", ""]

    L += ["## 2. Les 25 meilleures en recherche, puis leur validation et leur test", "",
          "| # | Stratégie | Recherche : trades | Moy. | t | **R par mois** | Au-dessus du hasard ? | Validation : moy. (t, trades) | Validation : R par mois | Test final : moy. (t, trades) | Test : R par mois |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    lookup = {(dn, c, s, k, tp): m for dn, c, s, k, tp, m in strategies}
    fin_donnees = T[-1]

    def mois(p):
        d0, d1 = pd.Timestamp(p[0], tz="UTC"), min(pd.Timestamp(p[1], tz="UTC"), fin_donnees)
        return max((d1 - d0).days / 30.44, 1)
    nm_r, nm_v, nm_t = mois(P_RECH), mois(P_VALID), mois(P_TEST)
    rpm = lambda st, nm: fx(st["tot"] / nm, 1, u=" R") if st["n"] else "—"
    finales = []
    for i, x in enumerate(ok[:25], 1):
        m = lookup[(x["decl"], x["filtres"], x["sens"], x["k"], x["tp"])]
        v = stat(evaluer(m, x["k"], x["tp"], x["sens"], m_v)[0])
        dessus = x["t"] > seuil
        valide = dessus and v["n"] >= (15 if MIN_TRADES < 100 else 30) and v["moy"] > 0 and v["t"] > 1
        tst = ""
        if valide:
            t_ = stat(evaluer(m, x["k"], x["tp"], x["sens"], m_t)[0])
            finales.append((x, v, t_))
            tst = f'{fx(t_["moy"])} ({fx(t_["t"], 1, False)}, {t_["n"]}) | {rpm(t_, nm_t)}'
        L.append(f'| {i} | {nom(x)} | {x["n"]} | {fx(x["moy"])} | **{fx(x["t"], 2, False)}** | **{rpm(x, nm_r)}** | {"oui" if dessus else "non"} | '
                 f'{fx(v["moy"])} ({fx(v["t"], 1, False)}, {v["n"]}) | {rpm(v, nm_v)} | {tst or "non testée | —"} |')
    L.append("")

    # familles : combien de stratégies positives par déclencheur / sens (vue d'ensemble, pas de sélection)
    L += ["## 3. Vue d'ensemble par famille (période de recherche, part des stratégies à moyenne positive)", "",
          "| Déclencheur | Achats | Ventes |", "|---|---|---|"]
    for dn in decl:
        cel = []
        for s in (1, -1):
            g = [x for x in res if x["decl"] == dn and x["sens"] == s and x["n"] >= MIN_TRADES]
            cel.append(f'{fx(100 * np.mean([x["moy"] > 0 for x in g]), 0, False, " %") if g else "—"} ({len(g)})')
        L.append(f"| {dn} | " + " | ".join(cel) + " |")
    L.append("")

    L += ["## Verdict", ""]
    gagnantes = [(x, v, t_) for x, v, t_ in finales if t_["n"] >= (10 if MIN_TRADES < 100 else 30) and t_["moy"] > 0 and t_["t"] > 1]
    if not finales:
        L.append("Aucune stratégie ne dépasse le niveau du hasard ET ne tient en validation : en imbriquant ces indicateurs, "
                 "on ne trouve rien qui ne s'explique pas par la chance. **Pas de stratégie rentable démontrée.**")
    elif not gagnantes:
        L.append(f"{len(finales)} stratégie(s) ont passé la recherche et la validation, mais aucune ne tient sur le test final. "
                 "**Pas de stratégie rentable démontrée.**")
    else:
        L.append(f"**{len(gagnantes)} stratégie(s) passent les trois étapes** (au-dessus du hasard, validation, test final) :")
        for x, v, t_ in gagnantes:
            L.append(f'- {nom(x)} : test final {fx(t_["moy"])} R par trade sur {t_["n"]} trades (t {fx(t_["t"], 1, False)}).')
        L.append("")
        L.append("C'est un candidat sérieux, pas une certitude : à suivre en direct, petit, avant d'y engager du risque.")
    L += ["", "Mesure du passé, pas une promesse."]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--sortie", default="resultats_derive")
    ap.add_argument("--recent", action="store_true", help="recherche 2022-2024, validation 2025, test 2026")
    a = ap.parse_args()
    compo = None
    global P_RECH, P_VALID, P_TEST, N_HASARD, MIN_TRADES
    if a.recent:
        P_RECH, P_VALID, P_TEST = ("2022-01-01", "2025-01-01"), ("2025-01-01", "2026-01-01"), ("2026-01-01", "2100-01-01")
        MIN_TRADES = 60
    if a.demo:
        rng = np.random.default_rng(1)
        idx = pd.date_range("2014-01-01", "2018-01-01", freq="1h", tz="UTC")
        cl = 1300 + np.cumsum(rng.normal(0, 2, len(idx)))
        op = np.r_[cl[0], cl[:-1]]
        bid = pd.DataFrame({"open": op, "high": np.maximum(op, cl) + 1, "low": np.minimum(op, cl) - 1, "close": cl}, index=idx)
        ask = bid + 0.3
        P_RECH, P_VALID, P_TEST = ("2014-01-01", "2016-01-01"), ("2016-01-01", "2017-01-01"), ("2017-01-01", "2100-01-01")
        N_HASARD, MIN_TRADES = 2, 60
    else:
        from derive_nuit_ask import charger_les_deux
        bid, ask = charger_les_deux("2020-06-01" if a.recent else "2007-01-01")
        try:
            import fondamental as FD
            D, y, f = FD.charger("2006-06-01", periode="max")
            y.setdefault("or", D["close"])
            if len(f) >= 4:
                compo = FD.composite_quotidien(y, f)
            log(f"Fondamental : {'disponible' if compo is not None else 'absent'} (FRED {len(f)} séries)")
        except Exception as e:
            log(f"Fondamental absent : {e}")
    txt = rapport(bid, ask, compo)
    Path(a.sortie).mkdir(exist_ok=True)
    (Path(a.sortie) / "recherche_combinee.md").write_text(txt, encoding="utf-8")
    print("\n" + txt)


if __name__ == "__main__":
    sys.exit(main())
