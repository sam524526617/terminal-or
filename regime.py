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
    "baisse": ("L'or baisse avec régularité. Les cassures à la baisse ont plus de chances de porter ; acheter chaque "
               "repli contre la tendance est le piège classique."),
    "range": ("L'or fait des allers-retours sans direction nette. Les cassures échouent souvent (faux départs) : le suivi "
              "de tendance y perd de l'argent. Objectifs plus courts, prudence sur les cassures."),
    "transition": ("Ni vraie tendance, ni vrai range : la tendance naît ou s'essouffle. Les signaux y sont moins "
                   "fiables : taille réduite, ou attendre que le régime se clarifie."),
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


CSS = """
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
