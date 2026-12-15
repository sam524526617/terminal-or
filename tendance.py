# -*- coding: utf-8 -*-
"""
SUIVI DE TENDANCE (TREND)
=========================

Le seul vrai bord qu'on ait mesuré honnêtement sur l'or au backtest : suivre la tendance (cassure de canal, stop
suiveur). Pas le fondamental pour entrer — le backtest a montré que filtrer les cassures par la macro n'apporte
presque rien. Alors cette rubrique fait deux choses, et rien d'autre :

  1. Elle recalcule EN DIRECT le signal de suivi de tendance 55 jours sur les bougies quotidiennes de l'or
     (le terminal les télécharge déjà pour le graphique) : es-tu censé être haussier, baissier ou hors marché,
     depuis quand, où est le stop suiveur, et à quelle distance.

  2. Elle affiche ses VRAIS chiffres mesurés (backtest 2018-2026, mêmes règles) : mois moyen, part de mois positifs,
     résultat année par année (y compris les mauvaises), et le test sur données jamais vues. Pas de promesse :
     c'est une mesure du passé, pas une prédiction. L'objectif de 3 %/mois n'est pas atteint, et c'est dit.

Le signal est recalculé à chaque rafraîchissement (rubrique dans la zone rafraîchie) ; aucun JS propre.
"""
from datetime import datetime
from html import escape
import math

import pandas as pd

# --- règles, identiques au backtest (backtest/fondamental.py : suivi_tendance, cassure 55 j, sans filtre) ---
N_CANAL = 55      # cassure de Donchian : plus haut / plus bas des 55 derniers jours
N_SORTIE = 10     # sortie si cassure opposée de 10 jours
ATR_N = 20        # ATR (Wilder) sur 20 jours
K_INIT = 2.0      # stop initial à 2 ATR (= 1 R)
K_TRAIL = 3.0     # stop suiveur à 3 ATR du plus haut (ou plus bas) atteint

# --- chiffres RÉELS mesurés au backtest, à ne jamais inventer ni embellir ---
# Source : backtest/fondamental.py — variante « cassure 55 j, sans filtre fondamental » (meilleur profil).
# Risque 2 % par trade, coûts réalistes. 1 R = la distance au stop ; +1 R = +2 % du compte.
PERF = {
    "periode": "2018-2026",
    "mois_moyen": 0.38,      # % du compte par mois, moyenne (non composée)
    "mois_positifs": 41,     # % des mois gagnants
    "risque": 2.0,
    "test": {"periode": "2025-2026", "n": 11, "r_trade": 0.398, "pf": 2.02},
    "annees": [(2018, 3.0), (2019, -0.2), (2020, 1.4), (2021, -2.2), (2022, 1.7),
               (2023, -3.0), (2024, 2.7), (2025, 4.4), (2026, 0.0)],
    "objectif": 3.0,
    "filtre_sans": 0.38, "filtre_avec": 0.35,   # mois moyen moyenné sur les deux longueurs
}

MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def esc(t):
    return escape(str(t if t is not None else ""), quote=True)


def fr(v, d=1, signe=False, suf=""):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    if round(v, d) == 0:
        v = 0.0
    s = f"{abs(v):,.{d}f}".replace(",", " ").replace(".", ",")
    return (("+" if v > 0 else "−" if v < 0 else "") if signe else ("−" if v < 0 else "")) + s + suf


def _date_fr(d):
    try:
        return f"{d.day} {MOIS[d.month - 1]} {d.year}"
    except Exception:
        return "—"


def _atr(df, n=ATR_N):
    pc = df["close"].shift(1)
    tr = pd.concat([df["high"] - df["low"], (df["high"] - pc).abs(), (df["low"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def signal(jb, ajust=0.0):
    """Rejoue le suivi de tendance 55 j sur les bougies quotidiennes et renvoie la POSITION OUVERTE actuelle.

    jb : DataFrame OHLC quotidien (colonnes open/high/low/close), au prix future. ajust : conversion vers le prix
    affiché par le terminal (constant : il ne change ni les cassures ni l'ATR, seulement les niveaux montrés).
    Renvoie None si pas assez de données, sinon un dict décrivant l'état (long / short / hors marché / signal du jour).
    """
    if jb is None or getattr(jb, "empty", True) or len(jb) < N_CANAL + 5:
        return None
    d = jb.dropna(subset=["open", "high", "low", "close"]).copy()
    if len(d) < N_CANAL + 5:
        return None
    idx = d.index
    o, h, l, cl = (d[x].to_numpy(float) for x in ("open", "high", "low", "close"))
    a = _atr(d).to_numpy(float)
    hh = d["high"].rolling(N_CANAL).max().shift(1).to_numpy(float)
    ll = d["low"].rolling(N_CANAL).min().shift(1).to_numpy(float)
    h10 = d["high"].rolling(N_SORTIE).max().shift(1).to_numpy(float)
    l10 = d["low"].rolling(N_SORTIE).min().shift(1).to_numpy(float)
    N = len(d)
    av = lambda v: (v + ajust) if v is not None and math.isfinite(v) else None

    pos, i, attente = None, max(N_CANAL, ATR_N + 1), None
    while i < N:
        if pos is None:
            sens = 1 if cl[i] > hh[i] else (-1 if cl[i] < ll[i] else 0)
            if sens and math.isfinite(a[i]):
                if i + 1 < N:                      # entrée à l'ouverture du lendemain
                    k = i + 1
                    pos = {"sens": sens, "k": k, "e": o[k], "risque": K_INIT * a[i],
                           "stop": o[k] - sens * K_INIT * a[i], "ext": cl[i]}
                    i = k
                    continue
                attente = {"sens": sens, "jour": idx[i], "niveau": hh[i] if sens > 0 else ll[i]}  # cassure le dernier jour
            i += 1
            continue
        s, j = pos["sens"], i
        if (s > 0 and l[j] <= pos["stop"]) or (s < 0 and h[j] >= pos["stop"]):
            pos, i = None, j + 1                   # sorti au stop : on repart à plat
            continue
        pos["ext"] = max(pos["ext"], cl[j]) if s > 0 else min(pos["ext"], cl[j])
        pos["stop"] = (max(pos["stop"], pos["ext"] - K_TRAIL * a[j]) if s > 0
                       else min(pos["stop"], pos["ext"] + K_TRAIL * a[j]))
        if (s > 0 and cl[j] < l10[j]) or (s < 0 and cl[j] > h10[j]):
            pos, i = None, j + 1                   # cassure opposée de 10 j : on sort
            continue
        i += 1

    prix = cl[N - 1]
    base = {"etat": "plat", "prix": prix, "prix_aff": av(prix), "jour": _date_fr(idx[N - 1]),
            "canal_haut": av(float(hh[N - 1]) if math.isfinite(hh[N - 1]) else None),
            "canal_bas": av(float(ll[N - 1]) if math.isfinite(ll[N - 1]) else None), "n_jours_base": N}
    if pos is not None:
        s = pos["sens"]
        dist = abs(prix - pos["stop"])
        base.update({"etat": "long" if s > 0 else "short", "sens": s, "entree": av(pos["e"]),
                     "date_entree": _date_fr(idx[pos["k"]]), "jours_tenus": max(0, (N - 1) - pos["k"]),
                     "stop": av(pos["stop"]), "dist_abs": dist, "dist_pct": (dist / prix * 100) if prix else None,
                     "r_latent": ((prix - pos["e"]) * s) / pos["risque"] if pos["risque"] else None})
    elif attente is not None:
        base.update({"etat": "signal", "sens": attente["sens"], "niveau": av(attente["niveau"]),
                     "jour_signal": _date_fr(attente["jour"])})
    return base


def _carte_signal(sig):
    etat = sig["etat"]
    px = fr(sig["prix_aff"], 2, suf=" $")
    if etat in ("long", "short"):
        haut = etat == "long"
        cls = "te-long" if haut else "te-short"
        titre = "Position à tenir : ACHETEUR" if haut else "Position à tenir : VENDEUR"
        sous = (f"La règle est {'longue' if haut else 'courte'} depuis le {sig['date_entree']} "
                f"({sig['jours_tenus']} séance{'s' if sig['jours_tenus'] > 1 else ''}).")
        rl = sig.get("r_latent")
        kp = [("Entrée", fr(sig["entree"], 2, suf=" $")),
              ("Stop suiveur", fr(sig["stop"], 2, suf=" $")),
              ("Distance au stop", f"{fr(sig['dist_abs'], 0, suf=' $')} · {fr(sig['dist_pct'], 1, suf=' %')}"),
              ("Gain latent", (fr(rl, 2, True, suf=" R") + f" ≈ {fr(rl * PERF['risque'], 1, True, suf=' %')}") if rl is not None else "—")]
    elif etat == "signal":
        haut = sig["sens"] > 0
        cls = "te-signal"
        titre = "Signal d'entrée aujourd'hui" + (" : ACHAT" if haut else " : VENTE")
        sous = (f"Cassure {'haussière' if haut else 'baissière'} du canal {N_CANAL} jours le {sig['jour_signal']}. "
                f"La règle entrerait à l'ouverture de demain.")
        kp = [("Niveau cassé", fr(sig["niveau"], 2, suf=" $")), ("Prix", px)]
    else:
        cls = "te-plat"
        titre = "Hors marché"
        sous = (f"Pas de tendance nette : le prix est entre le plus bas et le plus haut des {N_CANAL} derniers jours. "
                "La règle attend une cassure franche avant d'entrer.")
        kp = [("Prix", px), ("Haut du canal", fr(sig["canal_haut"], 2, suf=" $")),
              ("Bas du canal", fr(sig["canal_bas"], 2, suf=" $"))]
    cells = "".join(f'<div class="te-kp"><span class="te-kp-v">{esc(v)}</span><span class="te-kp-l">{esc(k)}</span></div>'
                    for k, v in kp)
    return (f'<div class="te-sig {cls}"><div class="te-sig-t">{esc(titre)}</div>'
            f'<p class="te-sig-s">{esc(sous)}</p><div class="te-kps">{cells}</div></div>')


def _carte_perf():
    p = PERF
    atteint = p["mois_moyen"] >= p["objectif"]
    maxi = max(abs(v) for _, v in p["annees"]) or 1
    barres = ""
    for an, r in p["annees"]:
        larg = abs(r) / maxi * 100
        pos = r >= 0
        cote = "te-an-pos" if pos else "te-an-neg"
        barres += (f'<div class="te-an"><span class="te-an-y">{an}</span>'
                   f'<span class="te-an-bar"><i class="{cote}" style="width:{larg:.0f}%"></i></span>'
                   f'<span class="te-an-v {cote}">{fr(r, 1, True, suf=" R")}</span></div>')
    t = p["test"]
    return (
        '<div class="te-perf">'
        '<div class="te-perf-t">Ce que ça rapporte vraiment (mesuré, pas promis)</div>'
        '<div class="te-kps te-kps-perf">'
        f'<div class="te-kp"><span class="te-kp-v">{fr(p["mois_moyen"], 2, True, suf=" %")}</span><span class="te-kp-l">Mois moyen ({p["periode"]})</span></div>'
        f'<div class="te-kp"><span class="te-kp-v">{fr(p["mois_positifs"], 0, suf=" %")}</span><span class="te-kp-l">Mois gagnants</span></div>'
        f'<div class="te-kp"><span class="te-kp-v">{fr(t["r_trade"], 2, True, suf=" R")}</span><span class="te-kp-l">Par trade, test {t["periode"]} ({t["n"]} tr)</span></div>'
        f'<div class="te-kp"><span class="te-kp-v">{fr(t["pf"], 2)}</span><span class="te-kp-l">Profit factor (test)</span></div>'
        '</div>'
        f'<p class="te-note te-obj">Objectif de {fr(p["objectif"], 0, suf=" %")}/mois : <b>{"atteint" if atteint else "NON ATTEINT"}</b>. '
        f'Avec {fr(p["mois_positifs"], 0, suf=" %")} de mois gagnants, <b>plus d\'un mois sur deux est perdant ou nul</b> — '
        'le bord est réel mais petit, et il faut encaisser les mauvaises passes sans augmenter le risque.</p>'
        '<div class="te-an-t">Résultat année par année (en R, tout l\'historique)</div>'
        f'<div class="te-ans">{barres}</div>'
        f'<p class="te-note">Le filtre fondamental ne change presque rien ici ({fr(p["filtre_sans"], 2, True, suf=" %")} sans, '
        f'{fr(p["filtre_avec"], 2, True, suf=" %")} avec) : on ne s\'en sert pas pour entrer. Le fondamental reste le '
        '<b>décor</b> (rubrique ANA), pas le déclencheur. 1 R = la distance au stop ; à '
        f'{fr(p["risque"], 0, suf=" %")} de risque, +1 R = +{fr(p["risque"], 0, suf=" %")} du compte.</p>'
        '</div>')


def bloc(sig):
    tete = ('<div class="te-tete"><span class="k">Suivi de tendance · le seul bord réel qu\'on ait mesuré</span>'
            f'<span class="te-mini">cassure {N_CANAL} jours · stop suiveur {K_TRAIL:.0f} ATR · recalculé en direct · '
            'chiffres du backtest 2018-2026</span></div>')
    if not sig:
        corps = ('<p class="te-sig-s">Bougies quotidiennes indisponibles pour le moment : le signal se recalcule au '
                 'prochain rafraîchissement.</p>')
        return f'<div class="mc te">{tete}{corps}</div>'
    intro = ('<p class="te-intro">Ce n\'est pas une machine à gagner : c\'est une règle simple, suivre la tendance, '
             'dont on connaît les vrais chiffres. Le signal ci-dessous est recalculé sur les prix réels de l\'or ; '
             'les chiffres en dessous disent ce qu\'elle a réellement rapporté, bonnes et mauvaises années comprises.</p>')
    avert = ('<p class="te-avert">À lire comme un repère, pas un ordre. Mesure du passé, aucune garantie sur le futur. '
             'Garde ton risque à 2 % par trade et ton plafond de trades : c\'est ce qui te fait survivre aux mauvais mois.</p>')
    return f'<div class="mc te">{tete}{intro}{_carte_signal(sig)}{_carte_perf()}{avert}</div>'


CSS = """
/* Suivi de tendance (TREND) */
.te .te-tete{display:flex;flex-direction:column;gap:2px;margin-bottom:10px}
.te .te-mini{font-size:12px;color:var(--mute)}
.te-intro{font-size:13.5px;color:var(--ink);margin:0 0 12px;line-height:1.5}
.te-sig{border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin-bottom:14px;background:#10141b}
.te-sig-t{font-size:16px;font-weight:700;letter-spacing:.2px}
.te-sig-s{font-size:13px;color:var(--mute);margin:4px 0 0;line-height:1.5}
.te-long{border-color:rgba(62,207,142,.55);background:linear-gradient(180deg,rgba(62,207,142,.10),transparent)}
.te-long .te-sig-t{color:#3ecf8e}
.te-short{border-color:rgba(240,97,109,.55);background:linear-gradient(180deg,rgba(240,97,109,.10),transparent)}
.te-short .te-sig-t{color:#f0616d}
.te-signal{border-color:rgba(224,184,79,.6);background:linear-gradient(180deg,rgba(224,184,79,.12),transparent)}
.te-signal .te-sig-t{color:var(--brass)}
.te-plat .te-sig-t{color:var(--ink)}
.te-kps{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin-top:12px}
.te-kp{background:rgba(255,255,255,.03);border:1px solid var(--line);border-radius:8px;padding:9px 11px;display:flex;flex-direction:column;gap:2px}
.te-kp-v{font-size:15px;font-weight:700;font-variant-numeric:tabular-nums}
.te-kp-l{font-size:11px;color:var(--mute);text-transform:uppercase;letter-spacing:.4px}
.te-perf{border:1px solid var(--line);border-radius:10px;padding:14px 16px;background:rgba(255,255,255,.02)}
.te-perf-t,.te-an-t{font-size:13px;font-weight:700;color:var(--ink);margin-bottom:8px}
.te-an-t{margin-top:14px}
.te-kps-perf{margin-top:0}
.te-ans{display:flex;flex-direction:column;gap:5px}
.te-an{display:grid;grid-template-columns:48px 1fr 70px;align-items:center;gap:8px}
.te-an-y{font-size:12px;color:var(--mute);font-variant-numeric:tabular-nums}
.te-an-bar{position:relative;height:12px;background:rgba(255,255,255,.04);border-radius:3px;overflow:hidden}
.te-an-bar i{position:absolute;top:0;bottom:0;left:0;border-radius:3px;display:block}
.te-an-bar i.te-an-pos{background:#3ecf8e}
.te-an-bar i.te-an-neg{background:#f0616d}
.te-an-v{font-size:12.5px;text-align:right;font-variant-numeric:tabular-nums;font-weight:600}
.te-an-v.te-an-pos{color:#3ecf8e}
.te-an-v.te-an-neg{color:#f0616d}
.te-note{font-size:12px;color:var(--mute);line-height:1.5;margin:10px 0 0}
.te-note b{color:var(--ink)}
.te-obj{color:var(--ink);font-size:12.5px}
.te-avert{font-size:12px;color:var(--mute);line-height:1.5;margin:12px 0 0;border-top:1px solid var(--line);padding-top:10px}
@media (max-width:520px){.te-an{grid-template-columns:40px 1fr 62px}}
"""

JS = ""
