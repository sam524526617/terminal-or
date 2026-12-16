# -*- coding: utf-8 -*-
"""
RÉGIME DE MARCHÉ DE L'OR
========================

Une stratégie marche dans un régime et pas dans un autre : le suivi de tendance gagne quand l'or tend, et perd en
faux départs quand il oscille. Ce module dit, chaque jour, dans quel régime est l'or, à partir des bougies
quotidiennes déjà téléchargées par le terminal, avec trois mesures simples et vérifiables :

  1. La FORCE de la tendance : ADX 14 jours (au-dessus de 25 = tendance nette, sous 20 = pas de tendance) et
     rendement d'efficacité sur 20 jours (chemin direct / chemin parcouru : proche de 1 = le prix va droit,
     proche de 0 = il fait des allers-retours).
  2. Le SENS : prix au-dessus ou en dessous de sa moyenne 50 jours, pente de cette moyenne, et lequel des deux
     camps (acheteurs +DI, vendeurs −DI) domine dans l'ADX.
  3. La VOLATILITÉ : l'amplitude moyenne d'une journée (ATR 14 jours, en % du prix) comparée à sa médiane sur un an.

Régimes : tendance haussière, tendance baissière, range (allers-retours), transition (entre les deux).
Le fond (au-dessus ou en dessous de la moyenne 200 jours) est donné à part. C'est une lecture du passé récent,
pas une prévision : un régime peut changer d'un jour à l'autre.
"""
from html import escape
import math

import numpy as np
import pandas as pd

ADX_FORT, ADX_FAIBLE = 25.0, 20.0
ER_FORT, ER_FAIBLE = 0.35, 0.25

LIB = {"hausse": "Tendance haussière", "baisse": "Tendance baissière", "range": "Range", "transition": "Transition"}
COURT = {"hausse": "TENDANCE ↑", "baisse": "TENDANCE ↓", "range": "RANGE", "transition": "TRANSITION"}
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]

LECTURE = {
    "hausse": ("L'or monte avec régularité. C'est le terrain du suivi de tendance (rubrique TREND) : les cassures à la "
               "hausse ont plus de chances de porter. Vendre contre la tendance sur un simple excès est le piège classique."),
    "baisse": ("L'or baisse avec régularité. Depuis 2022, vendre les cassures à la baisse a gagné, mais vendre à un autre "
               "moment a perdu ; acheter chaque repli contre la tendance est le piège classique."),
    "range": ("L'or fait des allers-retours sans direction nette. Les cassures échouent souvent (faux départs) : depuis 2022, "
              "les achats y sont à peu près nuls et les ventes ont perdu. Objectifs plus courts, prudence."),
    "transition": ("Ni vraie tendance, ni vrai range : la tendance naît ou s'essouffle. Depuis 2022, les achats y ont "
                   "plutôt gagné et les ventes perdu (voir le garde-fou) ; les signaux restent moins nets qu'en tendance."),
}


def esc(t):
    return escape(str(t if t is not None else ""), quote=True)


def fr(v, d=1, signe=False, suf=""):
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return "—"
    if round(v, d) == 0:
        v = 0.0
    s = f"{abs(v):,.{d}f}".replace(",", " ").replace(".", ",")
    return (("+" if v > 0 else "−" if v < 0 else "") if signe else ("−" if v < 0 else "")) + s + suf


def _date(d):
    return f"{d.day} {MOIS[d.month - 1]}"


def _adx(df, n=14):
    up, dn = df["high"].diff(), -df["low"].diff()
    pdm = pd.Series(np.where((up > dn) & (up > 0), up, 0.0), index=df.index)
    mdm = pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0), index=df.index)
    pc = df["close"].shift(1)
    tr = pd.concat([df["high"] - df["low"], (df["high"] - pc).abs(), (df["low"] - pc).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / n, adjust=False).mean()
    pdi = 100 * pdm.ewm(alpha=1 / n, adjust=False).mean() / atr
    mdi = 100 * mdm.ewm(alpha=1 / n, adjust=False).mean() / atr
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    return dx.ewm(alpha=1 / n, adjust=False).mean(), pdi, mdi, atr


def mesures(jb):
    """Toutes les mesures, jour par jour (DataFrame)."""
    d = jb.dropna(subset=["open", "high", "low", "close"])
    c = d["close"]
    adx, pdi, mdi, atr = _adx(d)
    chemin = c.diff().abs().rolling(20).sum()
    er = ((c - c.shift(20)).abs() / chemin.replace(0, np.nan))
    sma50, sma200 = c.rolling(50).mean(), c.rolling(200, min_periods=150).mean()
    pente50 = sma50 - sma50.shift(10)
    atr_pct = atr / c * 100
    vol = atr_pct / atr_pct.rolling(250, min_periods=120).median()
    fort = (adx >= ADX_FORT) | (er >= ER_FORT)
    faible = (adx < ADX_FAIBLE) & (er < ER_FAIBLE)
    haut = (c > sma50) & (pente50 > 0) & (pdi > mdi)
    bas = (c < sma50) & (pente50 < 0) & (mdi > pdi)
    reg = np.where(fort & haut, "hausse", np.where(fort & bas, "baisse", np.where(faible, "range", "transition")))
    M = pd.DataFrame({"close": c, "adx": adx, "pdi": pdi, "mdi": mdi, "er": er, "sma50": sma50, "sma200": sma200,
                      "pente50": pente50, "atr": atr, "atr_pct": atr_pct, "vol": vol, "regime": reg}, index=d.index)
    return M.dropna(subset=["adx", "er", "sma50", "vol"])


def _vol_lib(v):
    if v is None or not math.isfinite(v):
        return "—", "flat"
    if v >= 1.8:
        return "extrême", "down"
    if v >= 1.3:
        return "agitée", "warn"
    if v < 0.8:
        return "calme", "flat"
    return "normale", "flat"


def analyser(jb, ajust=0.0):
    """Régime du jour + depuis quand + répartition sur un an. None si pas assez d'historique."""
    if jb is None or getattr(jb, "empty", True) or len(jb) < 80:
        return None
    M = mesures(jb)
    if len(M) < 20:
        return None
    der = M.iloc[-1]
    reg = der["regime"]
    serie = M["regime"].to_numpy()
    n = 1
    while n < len(serie) and serie[-1 - n] == reg:
        n += 1
    debut = M.index[-n]
    an = M.tail(250)["regime"].value_counts(normalize=True) * 100
    vol_lib, vol_cl = _vol_lib(float(der["vol"]))
    s200 = der["sma200"]
    fond = None if not (isinstance(s200, float) and math.isfinite(s200)) else ("haussier" if der["close"] > s200 else "baissier")
    # le régime précédent, pour voir d'où l'on vient
    prec = None
    if n < len(serie):
        prec = serie[-1 - n]
    return {
        "regime": reg, "lib": LIB[reg], "court": COURT[reg], "jours": n, "depuis": _date(debut), "precedent": prec,
        "adx": float(der["adx"]), "pdi": float(der["pdi"]), "mdi": float(der["mdi"]), "er": float(der["er"]),
        "vol": float(der["vol"]), "vol_lib": vol_lib, "vol_cl": vol_cl, "atr": float(der["atr"]),
        "atr_pct": float(der["atr_pct"]), "fond": fond, "sma200": (float(s200) + ajust) if fond else None,
        "sma50": float(der["sma50"]) + ajust, "prix": float(der["close"]) + ajust,
        "repartition": {k: float(an.get(k, 0.0)) for k in ("hausse", "baisse", "range", "transition")},
        "close": (M["close"].tail(130) + ajust),
    }


def effet(R):
    """+1 si le régime favorise l'or (tendance haussière), −1 tendance baissière, 0 sinon."""
    if not R:
        return None
    return {"hausse": 1, "baisse": -1}.get(R["regime"], 0)


def sous_titre(R):
    return f'ADX {fr(R["adx"], 0)} · vol. {R["vol_lib"]} · {R["jours"]} j'


def bloc(R):
    tete = ('<div class="rg-tete"><span class="k">Régime de marché de l\'or</span>'
            '<span class="rg-mini">bougies quotidiennes · force (ADX, efficacité), sens (moyenne 50 j), volatilité (ATR) · '
            'recalculé à chaque mise à jour</span></div>')
    if not R:
        return f'<div class="mc rg">{tete}<p class="rg-txt">Historique quotidien insuffisant pour le moment.</p></div>'
    reg = R["regime"]
    cl = {"hausse": "rg-up", "baisse": "rg-down"}.get(reg, "rg-flat")
    prec = f' (avant : {LIB[R["precedent"]].lower()})' if R.get("precedent") else ""
    jauge_adx = min(100, R["adx"] / 50 * 100)
    jauge_er = min(100, R["er"] * 100)
    jauge_vol = min(100, R["vol"] / 2.5 * 100)
    kp = [
        ("Force · ADX 14 j", fr(R["adx"], 0), f'tendance nette au-dessus de {ADX_FORT:.0f}, aucune sous {ADX_FAIBLE:.0f}', jauge_adx,
         [ADX_FAIBLE / 50 * 100, ADX_FORT / 50 * 100]),
        ("Efficacité 20 j", fr(R["er"], 2), "1 = le prix va droit, 0 = allers-retours", jauge_er, [ER_FAIBLE * 100, ER_FORT * 100]),
        ("Volatilité", f'{fr(R["vol"], 2)} × la normale', f'{R["vol_lib"]} · une journée ≈ {fr(R["atr"], 0)} $ ({fr(R["atr_pct"], 1)} %)',
         jauge_vol, [0.8 / 2.5 * 100, 1.3 / 2.5 * 100, 1.8 / 2.5 * 100]),
    ]
    cartes = ""
    for lib, val, note, j, reperes in kp:
        rep = "".join(f'<u style="left:{x:.0f}%"></u>' for x in reperes)
        cartes += (f'<div class="rg-kp"><span class="rg-l">{esc(lib)}</span><b>{esc(val)}</b>'
                   f'<span class="rg-j"><i style="width:{j:.0f}%"></i>{rep}</span><small>{esc(note)}</small></div>')
    camp = "acheteurs" if R["pdi"] > R["mdi"] else "vendeurs"
    fond = (f'Fond {R["fond"]} : prix {"au-dessus" if R["fond"] == "haussier" else "en dessous"} de la moyenne 200 jours '
            f'({fr(R["sma200"], 0)} $). ') if R.get("fond") else ""
    contexte = (f'{fond}Moyenne 50 jours à {fr(R["sma50"], 0)} $ ; dans l\'ADX, les {camp} dominent '
                f'(+DI {fr(R["pdi"], 0)} / −DI {fr(R["mdi"], 0)}).')
    vol_conseil = ""
    if R["vol"] >= 1.3:
        vol_conseil = (f'<p class="rg-txt rg-alerte">Volatilité {R["vol_lib"]} : les journées sont {fr(R["vol"], 1)} fois plus amples que '
                       'd\'habitude. Pour garder 2 % de risque, le stop doit être plus large… donc la position plus petite.</p>')
    rep = R["repartition"]
    barre = "".join(f'<i class="rg-b-{k}" style="width:{rep[k]:.1f}%" title="{LIB[k]} : {fr(rep[k], 0)} % des jours"></i>'
                    for k in ("hausse", "transition", "range", "baisse") if rep[k] > 0)
    leg = " · ".join(f'<span class="rg-lg-{k}">{LIB[k]} {fr(rep[k], 0)} %</span>' for k in ("hausse", "transition", "range", "baisse"))
    return (f'<div class="mc rg">{tete}'
            f'<div class="rg-h {cl}"><div><span class="rg-l">Régime actuel</span><b>{esc(R["lib"])}</b>'
            f'<small>depuis le {esc(R["depuis"])} · {R["jours"]} séance{"s" if R["jours"] > 1 else ""}{esc(prec)}</small></div>'
            f'<p class="rg-txt">{esc(LECTURE[reg])}</p></div>'
            f'<div class="rg-kps">{cartes}</div>{vol_conseil}'
            f'<p class="rg-txt rg-ctx">{esc(contexte)}</p>'
            f'<div class="rg-an"><span class="rg-l">Sur un an, l\'or a passé</span><div class="rg-barre">{barre}</div>'
            f'<div class="rg-leg">{leg}</div></div>'
            '<p class="rg-note">Lecture du passé récent, pas une prévision : un régime peut changer d\'un jour à l\'autre. '
            'Il sert à choisir l\'outil (suivre la tendance ou non) et la taille de position, pas à prédire le prochain mouvement.</p>'
            '</div>')


COUL = {"hausse": "#3ecf8e", "baisse": "#f0616d", "range": "#7ea6d6", "transition": "#5a6170"}


def panneau_accueil(jb, ajust=0.0, R=None, n=130):
    """Graphique de la vue d'ensemble : le prix des 6 derniers mois, ses moyennes 50 et 200 jours, et le régime jour par jour
    en fond coloré (vert : tendance haussière, rouge : baissière, bleu : range, gris : transition)."""
    if jb is None or getattr(jb, "empty", True) or len(jb) < 120:
        return '<p class="ws-vide">Historique quotidien insuffisant.</p>'
    M = mesures(jb).tail(n)
    if len(M) < 30:
        return '<p class="ws-vide">Historique quotidien insuffisant.</p>'
    W, H, g, d, hh, b = 460, 300, 6, 46, 8, 22
    c, s50, s200 = M["close"] + ajust, M["sma50"] + ajust, M["sma200"] + ajust
    lo = float(np.nanmin([c.min(), s50.min(), s200.min() if s200.notna().any() else c.min()]))
    hi = float(np.nanmax([c.max(), s50.max(), s200.max() if s200.notna().any() else c.max()]))
    pad = (hi - lo) * 0.06 or 1
    lo, hi = lo - pad, hi + pad
    k = len(M)
    X = lambda i: g + (W - g - d) * i / (k - 1)
    Y = lambda v: hh + (H - hh - b) * (1 - (v - lo) / (hi - lo))
    pas = (W - g - d) / (k - 1)
    bandes = "".join(f'<rect x="{X(i) - pas / 2:.1f}" y="{hh}" width="{pas + .8:.1f}" height="{H - hh - b}" fill="{COUL[r]}" opacity=".16"/>'
                     for i, r in enumerate(M["regime"]))

    def ligne(serie, attrs):
        pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(serie) if np.isfinite(v))
        return f'<polyline points="{pts}" fill="none" {attrs}/>' if pts else ""
    axes = ""
    for v in np.linspace(lo + pad, hi - pad, 4):
        axes += (f'<line x1="{g}" x2="{W - d}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="rgba(255,255,255,.06)"/>'
                 f'<text x="{W - d + 4}" y="{Y(v) + 3:.1f}" fill="#7d8492" font-size="9.5" font-family="var(--mono)">{fr(v, 0)}</text>')
    mois, vu = "", set()
    for i, t in enumerate(M.index):
        if t.day <= 7 and (t.year, t.month) not in vu and 4 < i < k - 4:
            vu.add((t.year, t.month))
            mois += f'<text x="{X(i):.1f}" y="{H - 6}" fill="#7d8492" font-size="9.5" text-anchor="middle" font-family="var(--mono)">{MOIS[t.month - 1]}</text>'
    der = f'<circle cx="{X(k - 1):.1f}" cy="{Y(float(c.iloc[-1])):.1f}" r="3" fill="#e8ecf2"/>'
    svg = (f'<svg class="rg-svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet" role="img" '
           f'aria-label="Prix de l\'or sur 6 mois, moyennes 50 et 200 jours, régime de marché en fond">{bandes}{axes}'
           + ligne(s200, 'stroke="#8a8f99" stroke-width="1.2" stroke-dasharray="2 3"')
           + ligne(s50, 'stroke="#d6be78" stroke-width="1.3" stroke-dasharray="5 3"')
           + ligne(c, 'stroke="#e8ecf2" stroke-width="1.6"') + der + mois + '</svg>')
    rep = M["regime"].value_counts(normalize=True) * 100
    leg = "".join(f'<span><i style="background:{COUL[r]}"></i>{LIB[r]} {fr(float(rep.get(r, 0)), 0)} %</span>'
                  for r in ("hausse", "transition", "range", "baisse"))
    var6 = (float(c.iloc[-1]) / float(c.iloc[0]) - 1) * 100
    tete = ""
    if R:
        cl = {"hausse": "up", "baisse": "down"}.get(R["regime"], "flat")
        tete = (f'<div class="rga-t"><b class="{cl}">{esc(R["lib"])}</b><span>depuis le {esc(R["depuis"])} · ADX {fr(R["adx"], 0)} · '
                f'volatilité {esc(R["vol_lib"])}</span><em class="{"up" if var6 > 0 else "down"}">{fr(var6, 1, True)} % sur 6 mois</em></div>')
    return (f'<div class="rga">{tete}<div class="rga-g">{svg}</div>'
            f'<div class="rga-l"><span><i class="ln"></i>prix</span><span><i class="ln m50"></i>moy. 50 j</span><span><i class="ln m200"></i>moy. 200 j</span></div>'
            f'<div class="rga-l rga-r">{leg}</div></div>')



# ---------------------------------------------------------------------------
# GARDE-FOU DE RÉGIME (recalé sur 2022-2026 : backtest/garde_fou_2022_resultats.md)
# Pour chaque régime et chaque sens, deux mesures sur l'or en bougies 1 h depuis janvier 2022, aux vrais prix
# (achat ASK, vente BID), stop 2 ATR, objectif 2 R : entrée sur cassure de 20 h, et entrée à n'importe quelle heure.
# OUI si les deux sont ≥ +0,05 R par trade, À ÉVITER si les deux sont ≤ −0,05, PRUDENCE sinon.
# Résultat : sans garde-fou +0,41 R par mois ; en ne gardant que les cases OUI, +1,04 R par mois.
# La consigne « risque divisé par deux » en zone orange est une prudence, pas un résultat testé.
# ---------------------------------------------------------------------------
NIV_LIB = {"ok": "OUI · ça a gagné depuis 2022", "prudence": "PRUDENCE · résultat mitigé", "eviter": "À ÉVITER · ça a perdu depuis 2022"}
REGLE = {  # (régime, sens) -> (niveau, explication) ; chiffres 2022-2026 : cassure / n'importe quelle heure, en R par trade
    ("hausse", 1): ("ok", "Acheter dans une tendance haussière a gagné depuis 2022 (+0,14 R par trade sur cassure, +0,08 à n'importe quelle heure)."),
    ("hausse", -1): ("eviter", "Vendre contre une tendance haussière a perdu depuis 2022 (−0,15 R par trade sur cassure, −0,11 à n'importe quelle heure)."),
    ("baisse", 1): ("prudence", "Acheter contre une tendance baissière : à peu près nul depuis 2022 (+0,11 sur cassure, +0,01 sinon). Si tu entres, risque divisé par deux."),
    ("baisse", -1): ("prudence", "Vendre une cassure à la baisse a gagné (+0,22 R par trade), mais vendre à un autre moment a perdu (−0,05). "
                     "Seulement sur cassure, risque divisé par deux."),
    ("range", 1): ("prudence", "Pas de tendance : les achats sont à peu près nuls depuis 2022 (−0,09 sur cassure, −0,01 sinon). Si tu entres, risque divisé par deux."),
    ("range", -1): ("eviter", "Vendre en range a perdu depuis 2022 (−0,06 R par trade sur cassure, −0,08 à n'importe quelle heure)."),
    ("transition", 1): ("ok", "En transition, les achats ont gagné depuis 2022 (+0,18 R par trade sur cassure, +0,07 à n'importe quelle heure)."),
    ("transition", -1): ("eviter", "En transition, les ventes ont perdu depuis 2022 (−0,08 R par trade sur cassure, −0,14 à n'importe quelle heure)."),
}
NIV_CL = {"ok": "gf-ok", "prudence": "gf-mi", "eviter": "gf-no"}
CASE = {"ok": ("oui", "gf-ok"), "prudence": ("prudence", "gf-mi"), "eviter": ("à éviter", "gf-no")}
MOT_BADGE = {("hausse", -1): "vente contre la tendance", ("baisse", 1): "achat contre la tendance", ("baisse", -1): "vente seulement sur cassure",
             ("range", 1): "pas de tendance", ("range", -1): "vente en range", ("transition", -1): "vente en transition"}


def feu(R, sens):
    """(niveau, explication) du garde-fou pour un achat (sens=1) ou une vente (−1). None sans régime."""
    if not R or not sens:
        return None
    return REGLE.get((R["regime"], 1 if sens > 0 else -1))


def _pourquoi(R):
    tend = "tendance nette" if R["adx"] >= ADX_FORT or R["er"] >= ER_FORT else ("pas de tendance" if R["adx"] < ADX_FAIBLE and R["er"] < ER_FAIBLE else "tendance hésitante")
    pos = "au-dessus" if R["prix"] > R["sma50"] else "en dessous"
    return (f'ADX {fr(R["adx"], 0)} et efficacité {fr(R["er"], 2)} ({tend}) · prix {pos} de la moyenne 50 jours '
            f'({fr(R["sma50"], 0)} $) · volatilité {R["vol_lib"]}.')


def garde_fou(R, compact=False):
    """Panneau du garde-fou. compact=True : les deux feux seulement (vue d'ensemble)."""
    if not R:
        return ""
    reg = R["regime"]
    feux = ""
    for sens, verbe in ((1, "ACHETER"), (-1, "VENDRE")):
        niv, txt = REGLE[(reg, sens)]
        lib = NIV_LIB[niv]
        feux += (f'<div class="gf-feu {NIV_CL[niv]}"><span>Si tu veux {verbe}</span><b>{esc(lib)}</b>'
                 f'<p>{esc(txt)}</p></div>')
    pill = (f'<span class="gf-pill">Régime de l\'or : <b>{esc(R["lib"])}</b> · depuis le {esc(R["depuis"])}</span>')
    if compact:
        return (f'<section class="gf gf-c" aria-label="Garde-fou de régime"><div class="gf-tete"><span class="gf-code">GF</span>'
                f'<h2>Garde-fou de régime</h2>{pill}<a class="gf-lien" href="#analyse" data-aller="tendance">règles et preuves ›</a></div>'
                f'<div class="gf-feux">{feux}</div></section>')
    cases = ""
    for r_ in ("hausse", "baisse", "range", "transition"):
        a_, v_ = CASE[REGLE[(r_, 1)][0]], CASE[REGLE[(r_, -1)][0]]
        on = r_ == reg
        cases += (f'<div class="gf-rg{" on" if on else ""}"><b>{LIB[r_]}{" ← aujourd\'hui" if on else ""}</b>'
                  f'<span class="{a_[1]}">Achats : {a_[0]}</span><span class="{v_[1]}">Ventes : {v_[0]}</span></div>')
    preuve = ('<div class="gf-preuve"><div>'
              '<div class="gf-barre"><span>Toutes les cassures</span><div><i class="gf-mi" style="width:32%"></i></div><b class="gf-mi">+0,41 R</b></div>'
              '<div class="gf-barre"><span>Avec le garde-fou</span><div><i class="gf-ok" style="width:80%"></i></div><b class="gf-ok">+1,04 R</b></div>'
              '<small>Or, 2022-2026, R par mois · cassure H1, achats et ventes, vrais prix</small></div>'
              '<p>Mesuré sur l\'or depuis 2022 : en ne gardant que les cases « oui », le résultat <b>passe de +0,41 à +1,04 R par mois</b>. '
              'Les ventes ont perdu dans 3 régimes sur 4 ; seule la vente sur cassure en tendance baissière a gagné.</p></div>')
    return (f'<div class="mc gf"><div class="gf-tete"><span class="gf-code">GF</span><h2>Garde-fou de régime</h2>{pill}</div>'
            f'<div class="gf-feux">{feux}</div>'
            f'<p class="gf-pq"><b>Pourquoi :</b> {esc(_pourquoi(R))}</p>'
            f'<div class="gf-rgs">{cases}</div>{preuve}'
            '<p class="gf-note">Ce n\'est pas un signal d\'entrée. Il dit seulement dans quel sens il ne faut pas se battre contre le marché. '
            'Le régime est recalculé chaque jour sur les bougies quotidiennes et peut changer d\'un jour à l\'autre. '
            'La consigne « risque divisé par deux » est une prudence, pas un résultat testé. '
            'Mesure du passé récent (2022-2026), pas une promesse. Détail : backtest/garde_fou_2022_resultats.md.</p></div>')


def badge(R, sens):
    """Rappel court pour le panneau Décision quand le plan a un sens."""
    f_ = feu(R, sens)
    if not f_ or f_[0] == "ok":
        return ""
    niv, _txt = f_
    mot = MOT_BADGE.get((R["regime"], 1 if sens > 0 else -1), "hors tendance")
    conseil = "à éviter" if niv == "eviter" else "risque ÷ 2"
    return (f'<a class="gf-badge {NIV_CL[niv]}" href="#analyse" data-aller="tendance" title="{esc(_txt)}">'
            f'⚠ Garde-fou : {esc(mot)}, {conseil}</a>')

CSS = """
/* garde-fou de régime */
.gf{--gok:var(--up);--gmi:var(--amber);--gno:var(--down)}
.gf-ok{--c:var(--up);color:var(--up)} .gf-mi{--c:var(--amber);color:var(--amber)} .gf-no{--c:var(--down);color:var(--down)}
.gf-tete{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:12px}
.gf-tete h2{margin:0;font-size:16px}
.gf-code{font:700 10.5px var(--mono);border:1px solid #fff;padding:1px 6px;border-radius:3px}
.gf-pill{margin-left:auto;font-size:12px;padding:3px 10px;border-radius:99px;background:var(--band);border:1px solid var(--line);color:var(--ink)}
.gf-pill b{color:var(--amber)}
.gf-lien{font:500 11px var(--mono);color:var(--brass);text-decoration:none}
.gf-feux{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.gf-feu{border:1px solid var(--line);border-left:4px solid var(--c);border-radius:6px;padding:10px 12px;background:var(--band);color:var(--ink)}
.gf-feu span{font-size:11.5px;color:var(--mute)} .gf-feu b{display:block;font-size:16px;color:var(--c);margin:2px 0}
.gf-feu p{margin:0;font-size:12.5px;line-height:1.45;color:#d6d6db}
.gf-pq{margin:12px 0 0;font-size:12.5px;color:var(--mute)} .gf-pq b{color:var(--ink)}
.gf-rgs{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin-top:12px}
.gf-rg{background:var(--band);border:1px solid var(--line);border-radius:6px;padding:8px 10px;font-size:12px;display:flex;flex-direction:column;gap:2px}
.gf-rg.on{border-color:#fff} .gf-rg b{font-size:12.5px;color:var(--ink)}
.gf-preuve{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;align-items:center;margin-top:14px}
.gf-preuve p{margin:0;font-size:12.5px} .gf-preuve small{font-size:11px;color:var(--mute)}
.gf-barre{display:grid;grid-template-columns:130px minmax(0,1fr) 56px;gap:8px;align-items:center;font-size:12px;margin:5px 0}
.gf-barre span{color:var(--ink)} .gf-barre div{height:12px;background:var(--band);border-radius:3px;position:relative}
.gf-barre i{position:absolute;left:0;top:0;bottom:0;border-radius:3px;background:var(--c)}
.gf-note{font-size:12px;color:var(--mute);border-top:1px solid var(--line);padding-top:9px;margin:12px 0 0}
section.gf-c{background:var(--panel);border:1px solid var(--line);border-radius:4px;padding:12px 14px;margin:0}
.gf-c .gf-feu p{font-size:12px}
.gf-badge{display:inline-block;margin:0 0 8px;font:600 11px var(--mono);padding:3px 8px;border:1px solid currentColor;border-radius:4px;text-decoration:none}
@media (max-width:760px){.gf-feux,.gf-preuve{grid-template-columns:1fr}.gf-rgs{grid-template-columns:repeat(2,minmax(0,1fr))}.gf-pill{margin-left:0}}

/* Régime : graphique de la vue d'ensemble */
.ws-rg .ws-b{display:flex;flex-direction:column}
.rga{display:flex;flex-direction:column;gap:6px;height:100%;min-height:0}
.rga-t{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px}
.rga-t b{font:700 17px var(--titre);letter-spacing:.03em} .rga-t b.up{color:#3ecf8e} .rga-t b.down{color:#f0616d}
.rga-t span{font-size:11.5px;color:var(--mute)} .rga-t em{margin-left:auto;font:600 11.5px var(--mono);font-style:normal}
.rga-t em.up{color:var(--up)} .rga-t em.down{color:var(--down)}
.rga-g{flex:1;min-height:0;display:flex} .rga-g svg{width:100%;height:100%;display:block}
.rga-l{display:flex;flex-wrap:wrap;gap:4px 12px;font:500 10.5px var(--mono);color:var(--mute)}
.rga-l i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:5px;vertical-align:-1px}
.rga-l i.ln{width:14px;height:0;border-top:2px solid #e8ecf2;border-radius:0;vertical-align:3px}
.rga-l i.m50{border-top:2px dashed #d6be78} .rga-l i.m200{border-top:2px dotted #8a8f99}
/* Régime de marché */
.mc.rg{margin-bottom:22px}
.rg .rg-tete{display:flex;flex-direction:column;gap:2px;margin-bottom:10px}
.rg .rg-mini{font-size:12px;color:var(--mute)}
.rg-l{display:block;font:600 10.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--mute)}
.rg-h{display:grid;grid-template-columns:minmax(200px,auto) 1fr;gap:16px;align-items:center;border:1px solid var(--line);border-radius:10px;padding:14px 16px;background:#10141b}
.rg-h b{display:block;font-size:22px;font-weight:700;margin:2px 0}
.rg-h small{font-size:12px;color:var(--mute)}
.rg-up{border-color:rgba(62,207,142,.55);background:linear-gradient(180deg,rgba(62,207,142,.10),transparent)} .rg-up b{color:#3ecf8e}
.rg-down{border-color:rgba(240,97,109,.55);background:linear-gradient(180deg,rgba(240,97,109,.10),transparent)} .rg-down b{color:#f0616d}
.rg-flat b{color:var(--ink)}
.rg-txt{font-size:13px;line-height:1.55;color:var(--ink);margin:0}
.rg-ctx{color:var(--mute);margin-top:10px;font-size:12.5px}
.rg-alerte{margin-top:10px;padding:8px 12px;border-left:3px solid #f0a94b;background:rgba(240,169,75,.08)}
.rg-kps{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin-top:12px}
.rg-kp{border:1px solid var(--line);border-radius:8px;padding:10px 12px;background:rgba(255,255,255,.02);display:flex;flex-direction:column;gap:4px}
.rg-kp b{font-size:16px;font-variant-numeric:tabular-nums}
.rg-kp small{font-size:11.5px;color:var(--mute);line-height:1.4}
.rg-j{position:relative;display:block;height:6px;border-radius:3px;background:rgba(255,255,255,.06);overflow:hidden}
.rg-j i{position:absolute;left:0;top:0;bottom:0;background:var(--brass);border-radius:3px}
.rg-j u{position:absolute;top:0;bottom:0;width:1px;background:rgba(255,255,255,.45)}
.rg-an{margin-top:14px}
.rg-barre{display:flex;height:12px;border-radius:4px;overflow:hidden;margin:6px 0}
.rg-barre i{display:block;height:100%}
.rg-b-hausse{background:#3ecf8e} .rg-b-baisse{background:#f0616d} .rg-b-range{background:#7ea6d6} .rg-b-transition{background:#5a6170}
.rg-leg{font-size:12px;color:var(--mute)}
.rg-lg-hausse{color:#3ecf8e} .rg-lg-baisse{color:#f0616d} .rg-lg-range{color:#7ea6d6}
.rg-note{font-size:11.5px;color:var(--mute);margin:12px 0 0;border-top:1px solid var(--line);padding-top:8px;line-height:1.5}
@media (max-width:720px){.rg-h{grid-template-columns:1fr}.rg-kps{grid-template-columns:1fr}}
"""
