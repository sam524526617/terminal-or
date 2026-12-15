# -*- coding: utf-8 -*-
"""
ANALYSE FONDAMENTALE AUTONOME : une quarantaine d'analyses chiffrées, reliées entre elles, recalculées à chaque mise à jour
=========================================================================================================================

Chaque analyse lit un indicateur (ou un groupe d'indicateurs), le replace dans son histoire (variation, centile, écart à
la normale), explique en clair ce que ça veut dire pour l'or et donne :
  - un signal pour l'or, de −2 (pression forte) à +2 (soutien fort) ;
  - une confiance, de 0 à 1 (fiabilité de la relation et fraîcheur de la donnée).

Les analyses sont regroupées en huit thèmes. La synthèse pondère les thèmes, mesure la cohérence des signaux, classe le
régime macro (croissance × inflation), chiffre les sensibilités de l'or à chaque moteur, cherche les contradictions et
pose les scénarios avec leurs seuils de bascule.

Horizon : quelques jours à quelques semaines. Ce n'est pas un signal d'entrée intraday : c'est le décor dans lequel la
technique travaille. Aucune donnée n'est inventée : une analyse sans données n'est pas affichée.
"""

import html
import math

import numpy as np
import pandas as pd

from macro import propre, der, glissement, depuis, spark, fr

# ---------------------------------------------------------------------------
# OUTILS
# ---------------------------------------------------------------------------


def esc(x):
    return html.escape(str(x), quote=True)


def clip(x, lo=-2.0, hi=2.0):
    return max(lo, min(hi, x))


def chg(s, n, mode="pct"):
    """Variation sur n observations. mode 'pct' (%), 'pb' (points de base, séries en %), 'abs'."""
    s = propre(s)
    if s is None or len(s) <= n:
        return None
    a, b = float(s.iloc[-1 - n]), float(s.iloc[-1])
    if mode == "pct":
        return (b / a - 1) * 100 if a else None
    return (b - a) * (100 if mode == "pb" else 1)


def centile(s, n=504, v=None):
    s = propre(s)
    if s is None or len(s) < 20:
        return None
    h = s.tail(n)
    v = float(h.iloc[-1]) if v is None else v
    return float((h <= v).mean() * 100)


def z_var(s, n, mode="pct", histo=750):
    """Écart à la normale de la variation sur n observations (en écarts-types de son histoire)."""
    s = propre(s)
    if s is None or len(s) < n + 60:
        return None
    s = s.tail(histo + n)
    d = (s.pct_change(n) * 100) if mode == "pct" else (s.diff(n) * (100 if mode == "pb" else 1))
    d = d.dropna()
    sd = float(d.std())
    return float(d.iloc[-1] / sd) if sd else None


def mensuel(s):
    s = propre(s)
    return None if s is None else s.resample("MS").last().dropna()


def ann3m(s):
    """Rythme annualisé sur 3 mois d'un indice mensuel (%)."""
    m = mensuel(s)
    if m is None or len(m) < 4:
        return None
    return float(((m.iloc[-1] / m.iloc[-4]) ** 4 - 1) * 100)


def jdate(s):
    s = propre(s)
    return s.index[-1] if s is not None else None


def ordinal(p):
    return "—" if p is None else f"{p:.0f}ᵉ centile"


def cent_txt(p):
    if p is None:
        return ""
    if p >= 90:
        return "tout en haut de sa fourchette"
    if p >= 70:
        return "dans le haut de sa fourchette"
    if p <= 10:
        return "tout en bas de sa fourchette"
    if p <= 30:
        return "dans le bas de sa fourchette"
    return "au milieu de sa fourchette"


def sgn_txt(v, pos, neg, nul="stable"):
    if v is None:
        return "n.d."
    return pos if v > 0 else neg if v < 0 else nul


def journalier(s, mode):
    s = propre(s)
    if s is None:
        return None
    s = s.copy()
    s.index = s.index.normalize()
    s = s[~s.index.duplicated(keep="last")]
    return (s.pct_change() * 100) if mode == "pct" else (s.diff() * (100 if mode == "pb" else 1))


def beta(or_s, x, mode, n):
    """Sensibilité de l'or (% par jour) à une variation d'une unité du moteur, et corrélation, sur n séances."""
    g, d = journalier(or_s, "pct"), journalier(x, mode)
    if g is None or d is None:
        return None, None
    df = pd.concat([g, d], axis=1, join="inner").dropna().tail(n)
    if len(df) < max(30, n // 3):
        return None, None
    v = float(df.iloc[:, 1].var())
    if not v:
        return None, None
    return float(df.cov().iloc[0, 1] / v), float(df.corr().iloc[0, 1])


THEMES = [
    ("fed", "Fed et taux", 1.3),
    ("inflation", "Inflation", 0.9),
    ("croissance", "Croissance et emploi", 0.8),
    ("dollar", "Dollar et devises", 1.1),
    ("risque", "Risque, crédit, géopolitique", 0.8),
    ("liquidite", "Liquidité et dette", 0.6),
    ("flux", "Flux et positionnement", 1.0),
    ("inter", "Intermarché et régime", 0.7),
]
NOM_THEME = {k: n for k, n, _ in THEMES}


def A(theme, titre, s, conf, tete, sous, chiffres, texte, serie=None, date=None):
    return {"theme": theme, "titre": titre, "s": clip(float(s)), "conf": max(0.0, min(1.0, float(conf))), "tete": tete,
            "sous": sous, "chiffres": [c for c in chiffres if c and c[1] not in (None, "—", "n.d.")], "texte": texte,
            "serie": serie, "date": date}


def pb(v, d=0):
    return fr(v, d, True, " pb")


def pc(v, d=1):
    return fr(v, d, True, " %")


# ---------------------------------------------------------------------------
# 1. FED ET TAUX
# ---------------------------------------------------------------------------

def a_reel(y, f, ctx):
    s = propre(f.get("reel10"))
    if s is None:
        return None
    lv, c5, c20, c60 = der(s), chg(s, 5, "pb"), chg(s, 20, "pb"), chg(s, 60, "pb")
    p, z = centile(s), z_var(s, 20, "pb")
    sig = -clip((c20 or 0) / 15)
    b = ctx.get("b_reel")
    sens = ""
    if b is not None and ctx.get("px"):
        sens = (f" Sur les 120 dernières séances, chaque <b>+10 pb</b> de taux réel a coûté en moyenne "
                f"<b>{fr(-b * 10, 2)} %</b> à l'or, soit environ <b>{fr(-b * 10 / 100 * ctx['px'], 0)} $</b> l'once.")
        if b > 0:
            sens = (" Sur les 120 dernières séances, la relation habituelle est <b>inversée</b> : l'or a monté avec les "
                    "taux réels. Ce sont alors d'autres acheteurs (banques centrales, refuge) qui mènent, et ce moteur pèse moins.")
    niv = ("un niveau très restrictif (au-dessus de 2 %, détenir de l'or coûte cher)" if lv >= 2 else
           "un niveau restrictif" if lv >= 1.2 else "un niveau modéré" if lv >= 0.3 else "un niveau bas, historiquement porteur pour l'or")
    texte = (f"Le taux réel 10 ans (rendement des obligations indexées sur l'inflation) est à <b>{fr(lv, 2)} %</b>, {niv}, "
             f"{cent_txt(p)} sur deux ans. Il a {sgn_txt(c20, 'monté', 'baissé')} de <b>{pb(c20)}</b> en un mois"
             f"{f' ({fr(z, 1, True)} écart-type)' if z is not None else ''} : "
             + ("le coût d'opportunité de l'or augmente, c'est le principal vent contraire." if (c20 or 0) >= 8 else
                "le coût d'opportunité de l'or baisse, c'est le principal soutien." if (c20 or 0) <= -8 else
                "pas de tendance nette, le moteur est au repos.") + sens)
    return A("fed", "Taux réel 10 ans", sig, 0.9 if (b or -1) < 0 else 0.55, f"{fr(lv, 2)} %", f"{pb(c20)} sur 1 mois",
             [("5 jours", pb(c5)), ("1 mois", pb(c20)), ("3 mois", pb(c60)), ("Sur 2 ans", ordinal(p))],
             texte, depuis(s, 1), jdate(s))


def a_fedwatch(y, f, ctx):
    fw = ctx.get("fw")
    if not fw or not fw.get("reunions"):
        return None
    r = fw["reunions"]
    r0 = r[0]
    dom = max(((r0["p_baisse"], "une baisse"), (r0["p_statu"], "un statu quo"), (r0["p_hausse"], "une hausse")))
    cum = fw.get("cumul_12m") or 0
    sig = clip(-cum / 60, -1.5, 1.5)
    lignes = ", ".join(f"{x['date']:%d/%m} : {fr(x['cumul_pb'], 0, True)} pb" for x in r[:4])
    ch, cb = der(f.get("cible_haut")), der(f.get("cible_bas"))
    texte = (f"Les futures sur les fed funds donnent <b>{dom[1]} à {dom[0] * 100:.0f} %</b> à la réunion du "
             f"{r0['date']:%d/%m}. Sur les {len(r)} prochaines réunions, le marché anticipe un mouvement cumulé de "
             f"<b>{fr(cum, 0, True)} pb</b> ({lignes}). "
             + ("Des baisses déjà intégrées soutiennent l'or, mais elles le rendent aussi vulnérable à un discours plus dur que prévu : "
                "c'est la déception par rapport à ce scénario qui ferait baisser l'or." if cum <= -25 else
                "Des hausses intégrées pèsent sur l'or ; une Fed moins dure que prévu serait la surprise positive." if cum >= 25 else
                "Le marché n'attend presque rien : chaque donnée qui ouvre la porte à un mouvement de la Fed peut faire bouger l'or fortement."))
    return A("fed", "Ce que le marché attend de la Fed", sig, 0.6,
             f"{fr(cb, 2)}–{fr(ch, 2)} %" if cb is not None else "—", f"{dom[1]} {dom[0] * 100:.0f} % le {r0['date']:%d/%m}",
             [("Cumul anticipé", f"{fr(cum, 0, True)} pb"), ("Fed funds effectif", fr(fw.get("effr"), 2, unite=" %")),
              ("Fin d'année", f"{fr(fw.get('cumul_fin_annee'), 0, True)} pb" if fw.get("cumul_fin_annee") is not None else None)],
             texte, depuis(f.get("cible_haut"), 3), jdate(f.get("effr")))


def a_deux_ans(y, f, ctx):
    s, effr = propre(f.get("us2")), der(f.get("effr"))
    if s is None:
        return None
    lv, c5, c20 = der(s), chg(s, 5, "pb"), chg(s, 20, "pb")
    ecart = (lv - effr) * 100 if effr is not None else None
    sig = -clip((c20 or 0) / 15)
    lect = ("" if ecart is None else
            f"Il se situe <b>{fr(abs(ecart), 0)} pb {'sous' if ecart < 0 else 'au-dessus'}</b> du taux de la Fed : le marché "
            + ("anticipe des baisses dans les deux ans. " if ecart < -15 else "anticipe des hausses. " if ecart > 15 else "voit la Fed à peu près stable. "))
    texte = (f"Le taux 2 ans est le meilleur thermomètre des anticipations sur la Fed. Il est à <b>{fr(lv, 2)} %</b>. {lect}"
             f"En un mois, il a {sgn_txt(c20, 'monté', 'baissé')} de <b>{pb(c20)}</b> : "
             + ("le marché a durci son scénario Fed, ce qui renforce le dollar et pèse sur l'or." if (c20 or 0) >= 10 else
                "le marché a assoupli son scénario Fed, favorable à l'or." if (c20 or 0) <= -10 else
                "le scénario Fed n'a pas vraiment changé."))
    return A("fed", "Taux 2 ans et anticipations", sig, 0.75, f"{fr(lv, 2)} %", f"{pb(c20)} sur 1 mois",
             [("5 jours", pb(c5)), ("1 mois", pb(c20)), ("Écart à la Fed", pb(ecart))], texte, depuis(s, 1), jdate(s))


def a_courbe(y, f, ctx):
    s2, s10 = propre(f.get("us2")), propre(y.get("us10"))
    if s2 is None or s10 is None:
        return None
    d2, d10 = chg(s2, 20, "pb"), chg(s10, 20, "pb")
    pente = der(f.get("pente2s10s"))
    if d2 is None or d10 is None:
        return None
    dp = d10 - d2
    if abs(d2) < 6 and abs(d10) < 6:
        nom, sig, lect = "courbe stable", 0.0, "Les taux bougent peu : pas de message de la courbe."
    elif d2 <= 0 and d10 <= 0:
        if dp > 0:
            nom, sig, lect = ("pentification par le bas", 1.2, "Les taux courts baissent plus vite que les longs : le marché prépare des "
                              "baisses de la Fed. C'est historiquement l'une des configurations les plus favorables à l'or.")
        else:
            nom, sig, lect = ("aplatissement par le bas", 0.6, "Les taux longs baissent plus que les courts : recherche de sécurité ou "
                              "inquiétude sur la croissance. Plutôt favorable à l'or.")
    elif d2 >= 0 and d10 >= 0:
        if dp > 0:
            nom, sig, lect = ("pentification par le haut", 0.2, "Les taux longs montent plus que les courts : le marché exige une prime "
                              "pour détenir de la dette longue (déficits, inflation). Mauvais pour l'or via les taux, bon via la "
                              "défiance : effet net faible, voire positif quand le dollar baisse en même temps.")
        else:
            nom, sig, lect = ("aplatissement par le haut", -1.2, "Les taux courts montent plus que les longs : le marché anticipe une Fed "
                              "plus dure. C'est la configuration la plus défavorable à l'or.")
    else:
        nom, sig, lect = ("torsion", 0.3 if d2 < 0 else -0.3, "Courts et longs vont en sens opposé : "
                          + ("la Fed est attendue plus souple mais les taux longs résistent." if d2 < 0 else
                             "la Fed est attendue plus dure mais les taux longs baissent (crainte sur la croissance)."))
    texte = (f"Sur un mois : 2 ans <b>{pb(d2)}</b>, 10 ans <b>{pb(d10)}</b>, soit une pente qui "
             f"{sgn_txt(dp, 's’accentue', 's’aplatit')} de {fr(abs(dp), 0)} pb. "
             + (f"La pente 2 ans / 10 ans est à <b>{fr(pente * 100, 0, True)} pb</b>"
                + (" (courbe inversée : signal de ralentissement à venir)" if pente < 0 else "") + ". " if pente is not None else "")
             + f"Lecture : <b>{nom}</b>. {lect}")
    return A("fed", "Forme de la courbe des taux", sig, 0.6, nom.capitalize(), f"pente {pb(dp)} sur 1 mois",
             [("2 ans, 1 mois", pb(d2)), ("10 ans, 1 mois", pb(d10)), ("Pente 2-10 ans", fr(pente * 100, 0, True, " pb") if pente is not None else None)],
             texte, depuis(f.get("pente2s10s"), 2), jdate(s2))


def a_prime(y, f, ctx):
    s = propre(f.get("prime_terme"))
    if s is None:
        return None
    lv, c20, c60, p = der(s), chg(s, 20, "pb"), chg(s, 60, "pb"), centile(s, 1260)
    sig = clip((c20 or 0) / 15, -1.2, 1.2)
    texte = (f"La prime de terme (ce que le marché exige en plus pour prêter à 10 ans plutôt que de rouler du court terme) est à "
             f"<b>{fr(lv, 2)} %</b>, {cent_txt(p)} sur cinq ans, {pb(c20)} en un mois et {pb(c60)} en trois mois. "
             + ("Elle monte : les investisseurs doutent de la trajectoire budgétaire américaine ou de l'inflation future. "
                "C'est le carburant du scénario « défiance envers le dollar et la dette US », où l'or monte malgré des taux plus hauts."
                if (c20 or 0) > 5 else
                "Elle baisse : la confiance dans la dette américaine se renforce, un soutien de moins pour l'or."
                if (c20 or 0) < -5 else "Elle est stable : pas de signal budgétaire particulier ce mois-ci."))
    return A("fed", "Prime de terme et dette US", sig, 0.45, f"{fr(lv, 2)} %", f"{pb(c20)} sur 1 mois",
             [("1 mois", pb(c20)), ("3 mois", pb(c60)), ("Sur 5 ans", ordinal(p))], texte, depuis(s, 2), jdate(s))


def a_decompo(y, f, ctx):
    r, b = propre(f.get("reel10")), propre(f.get("be10"))
    if r is None or b is None:
        return None
    dr, db = chg(r, 20, "pb"), chg(b, 20, "pb")
    if dr is None or db is None:
        return None
    tot = dr + db
    part = (abs(dr) / (abs(dr) + abs(db)) * 100) if (abs(dr) + abs(db)) else None
    sig = clip((db - dr) / 25, -1.2, 1.2)
    texte = (f"Le 10 ans nominal se décompose en taux réel + inflation anticipée. Sur un mois, il a bougé d'environ <b>{pb(tot)}</b> : "
             f"<b>{pb(dr)}</b> viennent du taux réel et <b>{pb(db)}</b> de l'inflation anticipée"
             f"{f' (le réel pèse pour {part:.0f} % du mouvement)' if part is not None else ''}. "
             + ("Une hausse des taux tirée par le réel est le pire cas pour l'or (l'argent rapporte vraiment plus)." if dr > 5 and dr > db else
                "Une hausse tirée par l'inflation anticipée est neutre ou favorable : l'or sert de protection." if db > 5 and db >= dr else
                "Une baisse tirée par le réel est le meilleur cas pour l'or." if dr < -5 and abs(dr) >= abs(db) else
                "Une baisse tirée par l'inflation anticipée annonce plutôt une désinflation : effet limité sur l'or." if db < -5 else
                "Les deux composantes bougent peu : rien de décisif."))
    return A("fed", "D'où vient le mouvement du 10 ans", sig, 0.4, pb(tot), "10 ans nominal, 1 mois",
             [("Part taux réel", pb(dr)), ("Part inflation anticipée", pb(db))], texte, None, jdate(r))


# ---------------------------------------------------------------------------
# 2. INFLATION
# ---------------------------------------------------------------------------

def a_inflation(y, f, ctx):
    cpi, core = glissement(f.get("cpi")), glissement(f.get("cpi_core"))
    if cpi is None:
        return None
    v, vc = der(cpi), der(core)
    v_prec = float(cpi.iloc[-2]) if len(cpi) > 1 else None
    a3 = ann3m(f.get("cpi_core"))
    acc = (a3 - vc) if (a3 is not None and vc is not None) else None
    sig = clip((acc or 0) / 1.0, -1, 1) * 0.5
    texte = (f"Inflation CPI : <b>{fr(v, 1)} %</b> sur un an (précédent {fr(v_prec, 1)} %), core (hors énergie et alimentation) "
             f"<b>{fr(vc, 1)} %</b>. Sur les trois derniers mois, le core tourne à <b>{fr(a3, 1)} %</b> en rythme annualisé, "
             + ("plus vite que sur un an : l'inflation <b>réaccélère</b>. " if (acc or 0) > 0.3 else
                "moins vite que sur un an : l'inflation <b>ralentit</b>. " if (acc or 0) < -0.3 else "au même rythme que sur un an. ")
             + "Pour l'or, l'effet est à double tranchant : une inflation qui accélère pousse la Fed à rester dure (négatif à court terme) "
             "mais renforce l'or comme protection si la Fed tarde à réagir (positif à moyen terme). Le juge de paix est le taux réel.")
    return A("inflation", "Inflation réalisée et sa dynamique", sig, 0.4, f"{fr(v, 1)} %", f"core 3 mois annualisé {fr(a3, 1)} %",
             [("CPI 1 an", fr(v, 1, unite=" %")), ("Core 1 an", fr(vc, 1, unite=" %")), ("Core 3 mois annualisé", fr(a3, 1, unite=" %")),
              ("Cible de la Fed", "2,0 %")], texte, depuis(cpi, 3), jdate(f.get("cpi")))


def a_reel_fed(y, f, ctx):
    effr, pce = propre(f.get("effr")), glissement(f.get("pce_core"))
    if effr is None or pce is None:
        return None
    reel = der(effr) - der(pce)
    m = mensuel(effr)
    hist = (m - pce).dropna() if m is not None else None
    il_y_a = float(hist.iloc[-7]) if hist is not None and len(hist) > 7 else None
    if reel >= 2:
        sig, lect = -1.2, "très restrictive : la Fed étrangle l'inflation, environnement difficile pour l'or"
    elif reel >= 1:
        sig, lect = -0.5, "restrictive : la Fed a de la marge pour baisser si l'économie ralentit"
    elif reel >= 0:
        sig, lect = 0.3, "proche de la neutralité"
    else:
        sig, lect = 1.5, "accommodante (taux réel négatif) : historiquement le terrain le plus porteur pour l'or"
    texte = (f"Le taux de la Fed ({fr(der(effr), 2)} %) moins l'inflation PCE core ({fr(der(pce), 1)} %, la mesure suivie par la Fed) "
             f"donne un taux directeur réel de <b>{fr(reel, 2)} %</b> : politique {lect}."
             + (f" Il y a six mois, il était de {fr(il_y_a, 2)} % : la politique s'est "
                f"{'durcie' if reel > il_y_a + 0.15 else 'assouplie' if reel < il_y_a - 0.15 else 'à peu près maintenue'} en termes réels."
                if il_y_a is not None else ""))
    return A("inflation", "Taux directeur réel", sig, 0.55, f"{fr(reel, 2)} %", "Fed funds − PCE core",
             [("Fed funds", fr(der(effr), 2, unite=" %")), ("PCE core 1 an", fr(der(pce), 1, unite=" %")),
              ("Il y a 6 mois", fr(il_y_a, 2, unite=" %") if il_y_a is not None else None)],
             texte, hist.tail(36) if hist is not None else None, jdate(f.get("pce_core")))


def a_breakevens(y, f, ctx):
    b5, b10, fw = propre(f.get("be5")), propre(f.get("be10")), propre(f.get("fwd5y5y"))
    if b10 is None:
        return None
    c20 = chg(b10, 20, "pb")
    sig = clip((c20 or 0) / 10, -1.5, 1.5)
    v5y5 = der(fw)
    texte = (f"Les marchés anticipent <b>{fr(der(b5), 2)} %</b> d'inflation par an sur 5 ans et <b>{fr(der(b10), 2)} %</b> sur 10 ans "
             f"({pb(c20)} en un mois). "
             + (f"L'inflation attendue dans 5 ans pour les 5 années suivantes est à <b>{fr(v5y5, 2)} %</b> : "
                + ("au-dessus de 2,5 %, le marché doute que la Fed ramène durablement l'inflation à 2 %, ce qui nourrit la demande d'or. "
                   if v5y5 >= 2.5 else "bien ancrée près de l'objectif de la Fed. ") if v5y5 is not None else "")
             + ("La hausse de l'inflation anticipée soutient l'or (protection), à condition que les taux réels ne montent pas autant."
                if (c20 or 0) > 5 else "La baisse de l'inflation anticipée retire un soutien à l'or." if (c20 or 0) < -5 else ""))
    return A("inflation", "Inflation anticipée par les marchés", sig, 0.55, f"{fr(der(b10), 2)} %", f"10 ans, {pb(c20)} sur 1 mois",
             [("5 ans", fr(der(b5), 2, unite=" %")), ("10 ans", fr(der(b10), 2, unite=" %")),
              ("5 ans dans 5 ans", fr(v5y5, 2, unite=" %") if v5y5 is not None else None), ("1 mois (10 ans)", pb(c20))],
             texte, depuis(b10, 1), jdate(b10))


def a_menages(y, f, ctx):
    s = propre(f.get("mich"))
    if s is None or len(s) < 13:
        return None
    lv, moy = der(s), float(s.tail(13).iloc[:-1].mean())
    sig = clip((lv - moy) / 0.6, -1, 1) * 0.5
    texte = (f"Les ménages américains anticipent <b>{fr(lv, 1)} %</b> d'inflation à un an, contre {fr(moy, 1)} % en moyenne sur les "
             f"douze derniers mois. "
             + ("Des anticipations qui grimpent inquiètent la Fed (risque de spirale prix-salaires) : elle reste prudente, mais la "
                "demande de protection augmente." if lv > moy + 0.3 else
                "Des anticipations qui se calment donnent de la marge à la Fed pour assouplir." if lv < moy - 0.3 else
                "Rien d'anormal de ce côté."))
    return A("inflation", "Inflation attendue par les ménages", sig, 0.3, f"{fr(lv, 1)} %", f"moyenne 12 mois {fr(moy, 1)} %",
             [("Dernier", fr(lv, 1, unite=" %")), ("Moyenne 12 mois", fr(moy, 1, unite=" %"))], texte, depuis(s, 3), jdate(s))


def a_petrole(y, f, ctx):
    s = propre(y.get("brent"))
    if s is None:
        return None
    lv, c20, c60, p = der(s), chg(s, 20), chg(s, 60), centile(s, 252)
    sig = clip((c20 or 0) / 12, -1, 1) * 0.5
    _, corr = beta(s, f.get("be10"), "pb", 120) if f.get("be10") is not None else (None, None)
    texte = (f"Le Brent cote <b>{fr(lv, 1)} $</b> ({pc(c20)} en un mois, {pc(c60)} en trois mois, {cent_txt(p)} sur un an). "
             + ("Un pétrole en forte hausse alimente l'inflation anticipée et, s'il vient d'une tension géopolitique, la demande de refuge. "
                if (c20 or 0) > 8 else "Un pétrole en forte baisse tire l'inflation anticipée vers le bas : un soutien de moins pour l'or. "
                if (c20 or 0) < -8 else "Le pétrole ne donne pas de signal fort. ")
             + (f"Lien mesuré avec l'inflation anticipée sur 120 séances : corrélation de {fr(corr, 2)}." if corr is not None else ""))
    return A("inflation", "Pétrole et inflation importée", sig, 0.35, f"{fr(lv, 1)} $", f"{pc(c20)} sur 1 mois",
             [("1 mois", pc(c20)), ("3 mois", pc(c60)), ("Sur 1 an", ordinal(p))], texte, depuis(s, 1), jdate(s))


# ---------------------------------------------------------------------------
# 3. CROISSANCE ET EMPLOI
# ---------------------------------------------------------------------------

def a_sahm(y, f, ctx):
    u = mensuel(f.get("chomage"))
    if u is None or len(u) < 16:
        return None
    m3 = u.rolling(3).mean()
    sahm = float(m3.iloc[-1] - m3.iloc[-13:-1].min())
    lv, c3 = float(u.iloc[-1]), float(u.iloc[-1] - u.iloc[-4])
    sig = 1.5 if sahm >= 0.5 else 0.8 if sahm >= 0.3 else 0.3 if sahm >= 0.15 else -0.2
    texte = (f"Chômage à <b>{fr(lv, 1)} %</b> ({fr(c3, 1, True)} pt en trois mois). Indicateur de Sahm (moyenne 3 mois du chômage "
             f"moins son plus bas des 12 derniers mois) : <b>{fr(sahm, 2)} pt</b>. "
             + ("Au-dessus de 0,5, ce signal a précédé ou accompagné toutes les récessions américaines depuis 1970 : la Fed devrait "
                "baisser ses taux, ce qui soutient fortement l'or." if sahm >= 0.5 else
                "Entre 0,3 et 0,5 : le marché du travail se dégrade nettement, la Fed commence à s'en inquiéter." if sahm >= 0.3 else
                "Le marché du travail se détend un peu, sans alerte." if sahm >= 0.15 else
                "Le marché du travail tient : pas de pression pour que la Fed assouplisse."))
    return A("croissance", "Chômage et signal de récession", sig, 0.6, f"{fr(lv, 1)} %", f"Sahm {fr(sahm, 2)} (alerte à 0,50)",
             [("Chômage", fr(lv, 1, unite=" %")), ("3 mois", fr(c3, 1, True, " pt")), ("Indicateur de Sahm", fr(sahm, 2))],
             texte, depuis(u, 3), u.index[-1])


def a_nfp(y, f, ctx):
    s = mensuel(f.get("nfp"))
    if s is None or len(s) < 14:
        return None
    d = s.diff().dropna()
    der_, m3, m12 = float(d.iloc[-1]), float(d.tail(3).mean()), float(d.tail(12).mean())
    ratio = m3 / m12 if m12 else None
    if m3 < 50:
        sig, lect = 1.0, "les embauches calent, la Fed devra soutenir l'économie"
    elif ratio is not None and ratio < 0.7:
        sig, lect = 0.6, "les embauches ralentissent nettement"
    elif ratio is not None and ratio > 1.3:
        sig, lect = -0.6, "les embauches accélèrent, ce qui éloigne les baisses de taux"
    else:
        sig, lect = 0.0, "rythme d'embauches stable"
    texte = (f"Dernier rapport : <b>{fr(der_, 0, True)} k</b> emplois. Moyenne sur 3 mois <b>{fr(m3, 0, True)} k</b>, sur 12 mois "
             f"{fr(m12, 0, True)} k : {lect}. Environ 100 k par mois suffisent à absorber la hausse de la population active.")
    return A("croissance", "Créations d'emplois", sig, 0.5, f"{fr(der_, 0, True)} k", f"moyenne 3 mois {fr(m3, 0, True)} k",
             [("Dernier mois", fr(der_, 0, True, " k")), ("Moyenne 3 mois", fr(m3, 0, True, " k")), ("Moyenne 12 mois", fr(m12, 0, True, " k"))],
             texte, d.tail(24), s.index[-1])


def a_claims(y, f, ctx):
    s = propre(f.get("claims"))
    if s is None or len(s) < 30:
        return None
    m4, m26 = float(s.tail(4).mean()), float(s.tail(26).mean())
    ec = (m4 / m26 - 1) * 100
    sig = clip(ec / 10, -0.5, 1.2)
    texte = (f"Inscriptions hebdomadaires au chômage : <b>{fr(der(s) / 1000, 0)} k</b>. Moyenne 4 semaines {fr(m4 / 1000, 0)} k, "
             f"soit <b>{pc(ec)}</b> par rapport à la moyenne de six mois. "
             + ("Une hausse de plus de 10 % est le premier signe d'une vague de licenciements : favorable à l'or via les baisses de taux attendues."
                if ec > 10 else "Les licenciements reculent : l'économie tient." if ec < -5 else
                "Pas de vague de licenciements : donnée la plus fraîche de l'emploi, à surveiller chaque jeudi."))
    return A("croissance", "Inscriptions au chômage", sig, 0.5, f"{fr(der(s) / 1000, 0)} k", f"{pc(ec)} vs moyenne 6 mois",
             [("Moyenne 4 sem.", fr(m4 / 1000, 0, unite=" k")), ("Moyenne 26 sem.", fr(m26 / 1000, 0, unite=" k"))],
             texte, depuis(s, 1), jdate(s))


def a_activite(y, f, ctx):
    pib, ip, ve = propre(f.get("pib_us")), glissement(f.get("indpro")), ann3m(f.get("ventes"))
    if pib is None and ip is None and ve is None:
        return None
    vals = [v for v in (der(pib), der(ip), ve) if v is not None]
    score = (0 if der(pib) is None else clip((der(pib) - 2) / 1.5, -1, 1)) + (0 if der(ip) is None else clip(der(ip) / 2, -1, 1)) \
        + (0 if ve is None else clip((ve - 3) / 4, -1, 1))
    score /= max(1, len(vals))
    sig = -score * 0.6
    texte = (f"PIB américain : <b>{fr(der(pib), 1)} %</b> en rythme annualisé au dernier trimestre. Production industrielle "
             f"<b>{fr(der(ip), 1, True)} %</b> sur un an, ventes au détail <b>{fr(ve, 1, True)} %</b> en rythme annualisé sur 3 mois. "
             + ("L'activité est solide : pas de raison pour la Fed d'assouplir, l'argent préfère les actifs de croissance." if score > 0.3 else
                "L'activité s'essouffle : la Fed aura plus de raisons de baisser ses taux, ce qui soutient l'or." if score < -0.3 else
                "Activité dans la moyenne : pas de signal fort."))
    return A("croissance", "Activité : PIB, industrie, consommation", sig, 0.35, f"{fr(der(pib), 1)} %", "PIB annualisé",
             [("PIB", fr(der(pib), 1, unite=" %")), ("Industrie 1 an", fr(der(ip), 1, True, " %")), ("Ventes 3 mois ann.", fr(ve, 1, True, " %"))],
             texte, depuis(pib, 5), jdate(pib))


def a_surprise(y, f, ctx):
    su = ctx.get("surprise")
    if not su:
        return None
    sc, n = su["score"], su["n"]
    sig = -clip(sc * 1.5, -1.5, 1.5)
    ex = "; ".join(f"{esc(l['titre'])} {esc(l['reel'])} (prévu {esc(l['prevision'])})" for l in su["lignes"][-3:])
    texte = (f"Sur les {n} chiffres américains publiés ces 30 derniers jours, le solde des surprises est de <b>{fr(sc * 100, 0, True)} %</b> "
             + ("(au-dessus des prévisions) : l'économie surprend en bien, ce qui renforce le dollar et les taux, au détriment de l'or. "
                if sc > 0.2 else "(en dessous des prévisions) : l'économie déçoit, ce qui pousse vers des baisses de taux, favorable à l'or. "
                if sc < -0.2 else "(équilibré) : pas de biais. ") + (f"Derniers : {ex}." if ex else ""))
    return A("croissance", "Surprises économiques", sig, 0.5 * min(1, n / 8), f"{fr(sc * 100, 0, True)} %", f"{n} chiffres publiés",
             [("Chiffres", str(n)), ("Solde", fr(sc * 100, 0, True, " %"))], texte, None, su["lignes"][-1]["date"] if su["lignes"] else None)


def a_confiance(y, f, ctx):
    s = propre(f.get("confiance"))
    if s is None or len(s) < 24:
        return None
    lv, p, c3 = der(s), centile(s, 120), chg(s, 3, "abs")
    sig = 0.3 if (p or 50) < 20 else (-0.2 if (p or 50) > 80 else 0)
    texte = (f"Confiance des ménages (Michigan) : <b>{fr(lv, 1)}</b> ({fr(c3, 1, True)} en trois mois), {cent_txt(p)} sur dix ans. "
             + ("Un moral aussi bas annonce souvent une consommation plus faible." if (p or 50) < 20 else
                "Un moral élevé soutient la consommation." if (p or 50) > 80 else "Moral dans la moyenne."))
    return A("croissance", "Moral des ménages", sig, 0.2, fr(lv, 1), f"{fr(c3, 1, True)} sur 3 mois",
             [("Sur 10 ans", ordinal(p))], texte, depuis(s, 5), jdate(s))


# ---------------------------------------------------------------------------
# 4. DOLLAR ET DEVISES
# ---------------------------------------------------------------------------

def a_dxy(y, f, ctx):
    s = propre(y.get("dxy"))
    if s is None or len(s) < 60:
        return None
    lv, c5, c20, c60 = der(s), chg(s, 5), chg(s, 20), chg(s, 60)
    mm200 = float(s.tail(200).mean())
    p = centile(s)
    sig = -clip((c20 or 0) / 1.5)
    b = ctx.get("b_dxy")
    sens = (f" Sensibilité mesurée sur 120 séances : <b>+1 %</b> de dollar = <b>{fr(b, 2, True)} %</b> sur l'or "
            f"(≈ {fr(b / 100 * ctx['px'], 0, True)} $)." if b is not None and ctx.get("px") else "")
    texte = (f"Le dollar index est à <b>{fr(lv, 2)}</b> ({pc(c5)} en 5 jours, {pc(c20)} en un mois, {pc(c60)} en trois mois), "
             f"{'au-dessus' if lv > mm200 else 'en dessous'} de sa moyenne 200 jours ({fr(mm200, 2)}), {cent_txt(p)} sur deux ans. "
             + ("Un dollar qui monte renchérit l'or pour le reste du monde et freine la demande." if (c20 or 0) > 1 else
                "Un dollar qui baisse rend l'or moins cher hors des États-Unis : soutien direct." if (c20 or 0) < -1 else
                "Le dollar fait du surplace.") + sens)
    return A("dollar", "Dollar index (DXY)", sig, 0.85, fr(lv, 2), f"{pc(c20)} sur 1 mois",
             [("5 jours", pc(c5)), ("1 mois", pc(c20)), ("3 mois", pc(c60)), ("Moyenne 200 j", fr(mm200, 2))],
             texte, depuis(s, 1), jdate(s))


def a_differentiel(y, f, ctx):
    u10, bd = propre(y.get("us10")), propre(f.get("bund10"))
    ch, bce = der(f.get("cible_haut")), der(f.get("bce"))
    if u10 is None or bd is None:
        return None
    um = mensuel(u10)
    bm = mensuel(bd)
    sp = (um - bm).dropna()
    if len(sp) < 4:
        return None
    lv, c3 = float(sp.iloc[-1]) * 100, float(sp.iloc[-1] - sp.iloc[-4]) * 100
    pol = (ch - bce) * 100 if ch is not None and bce is not None else None
    sig = -clip(c3 / 30, -1, 1) * 0.8
    texte = (f"Écart de taux 10 ans États-Unis – Allemagne : <b>{fr(lv, 0)} pb</b> ({pb(c3)} en trois mois)"
             + (f", écart de taux directeur Fed – BCE : <b>{fr(pol, 0)} pb</b>" if pol is not None else "") + ". "
             + ("Il se resserre : l'euro devient plus attractif face au dollar, ce qui affaiblit le dollar et aide l'or." if c3 < -10 else
                "Il s'élargit : le dollar rapporte davantage que l'euro, il attire les capitaux, ce qui pèse sur l'or." if c3 > 10 else
                "Il est stable : pas de moteur de change de ce côté."))
    return A("dollar", "Écart de taux États-Unis / Europe", sig, 0.45, f"{fr(lv, 0)} pb", f"{pb(c3)} sur 3 mois",
             [("10 ans US", fr(der(u10), 2, unite=" %")), ("10 ans Allemagne", fr(der(bd), 2, unite=" %")),
              ("Fed – BCE", fr(pol, 0, unite=" pb") if pol is not None else None)], texte, sp.tail(36) * 100, bm.index[-1])


def a_yen(y, f, ctx):
    s = propre(y.get("usdjpy"))
    if s is None:
        return None
    lv, c5, c20 = der(s), chg(s, 5), chg(s, 20)
    sig = -clip((c20 or 0) / 3, -1, 1)
    texte = (f"USD/JPY à <b>{fr(lv, 2)}</b> ({pc(c5)} en 5 jours, {pc(c20)} en un mois). "
             + ("Le yen se renforce : souvent le signe d'une sortie des positions de portage financées en yen et d'un climat plus prudent. "
                "Ces phases profitent à l'or (dollar plus faible, recherche de refuge)." if (c20 or 0) < -2 else
                "Le yen s'affaiblit : appétit pour le risque et dollar fort, contexte moins porteur pour l'or. Au Japon, l'or en yen grimpe "
                "et attire les épargnants." if (c20 or 0) > 2 else "Pas de mouvement notable du yen."))
    return A("dollar", "Yen et portage", sig, 0.4, fr(lv, 2), f"{pc(c20)} sur 1 mois", [("5 jours", pc(c5)), ("1 mois", pc(c20))],
             texte, depuis(s, 1), jdate(s))


def a_yuan(y, f, ctx):
    s = propre(y.get("usdcny"))
    if s is None:
        return None
    lv, c20, c60 = der(s), chg(s, 20), chg(s, 60)
    sig = clip((c20 or 0) / 1.0, 0, 1) * 0.4 if (c20 or 0) >= 0 else min(0.2, abs(c20 or 0) * 0.2)
    texte = (f"USD/CNY à <b>{fr(lv, 4)}</b> ({pc(c20, 2)} en un mois, {pc(c60, 2)} en trois mois). La Chine est le premier marché de "
             "l'or physique et sa banque centrale l'un des plus gros acheteurs. "
             + ("Un yuan qui faiblit pousse les épargnants chinois vers l'or pour protéger leur pouvoir d'achat." if (c20 or 0) > 0.4 else
                "Un yuan qui se renforce reflète surtout un dollar plus faible et rend l'or moins cher en Chine : léger soutien." if (c20 or 0) < -0.4 else
                "Le yuan est tenu de près par la banque centrale : pas de signal."))
    return A("dollar", "Yuan et demande chinoise", sig, 0.3, fr(lv, 4), f"{pc(c20, 2)} sur 1 mois", [("1 mois", pc(c20, 2)), ("3 mois", pc(c60, 2))],
             texte, depuis(s, 1), jdate(s))


def a_or_devises(y, f, ctx):
    dv = ctx.get("devises") or []
    if not dv:
        return None
    hausse = sum(1 for d in dv if (d.get("d20") or 0) > 0)
    moy = sum((d.get("d20") or 0) for d in dv) / len(dv)
    g20 = chg(y.get("or"), 20)
    sig = clip(moy / 3, -1.2, 1.2)
    detail = ", ".join(f"{esc(d['nom'].lower())} {pc(d.get('d20'))}" for d in dv)
    texte = (f"Sur un mois, l'or a monté dans <b>{hausse} devise{'s' if hausse > 1 else ''} sur {len(dv)}</b> ({detail}) contre "
             f"{pc(g20)} en dollars. "
             + ("Il monte partout : la hausse vient de l'or lui-même (demande réelle), pas seulement de la faiblesse du dollar. Signe de force."
                if hausse == len(dv) and moy > 0.5 else
                "Il baisse partout : le repli n'est pas qu'un effet dollar, la demande s'essouffle." if hausse == 0 and moy < -0.5 else
                "Mouvement contrasté selon les devises : c'est surtout le dollar qui fait le prix."))
    return A("dollar", "L'or dans les autres devises", sig, 0.5, f"{hausse}/{len(dv)} en hausse", f"moyenne {pc(moy)} sur 1 mois",
             [(d["nom"], pc(d.get("d20"))) for d in dv], texte, None, jdate(y.get("or")))


# ---------------------------------------------------------------------------
# 5. RISQUE, CRÉDIT, GÉOPOLITIQUE
# ---------------------------------------------------------------------------

def a_vol(y, f, ctx):
    vix, move = propre(y.get("vix")), propre(y.get("move"))
    if vix is None:
        return None
    lv, c5, p = der(vix), chg(vix, 5, "abs"), centile(vix, 252)
    g5 = chg(y.get("or"), 5)
    if lv >= 30 and (g5 or 0) < -1.5:
        sig, lect = -0.6, ("panique avec un or qui baisse : phase de liquidation (on vend ce qui est en gain pour couvrir des pertes). "
                           "Souvent temporaire : l'or rebondit en général avant les actions.")
    elif lv >= 22 or (c5 or 0) > 4:
        sig, lect = 0.7, "peur en hausse : la demande de refuge soutient l'or."
    elif lv < 14:
        sig, lect = -0.2, "complaisance : l'argent va vers le risque, pas de prime de peur dans l'or."
    else:
        sig, lect = 0.0, "volatilité normale."
    texte = (f"VIX à <b>{fr(lv, 1)}</b> ({fr(c5, 1, True)} en 5 jours, {cent_txt(p)} sur un an)"
             + (f", MOVE (volatilité des obligations) à <b>{fr(der(move), 0)}</b>" if move is not None else "") + f" : {lect}")
    return A("risque", "Peur sur les marchés (VIX, MOVE)", sig, 0.5, fr(lv, 1), f"{fr(c5, 1, True)} sur 5 jours",
             [("VIX sur 1 an", ordinal(p)), ("MOVE", fr(der(move), 0) if move is not None else None)], texte, depuis(vix, 1), jdate(vix))


def a_credit(y, f, ctx):
    hy, ig = propre(f.get("hy")), propre(f.get("ig"))
    if hy is None:
        return None
    lv, c20, p = der(hy), chg(hy, 20, "pb"), centile(hy, 1260)
    sig = clip((c20 or 0) / 40, -0.5, 1.2)
    texte = (f"Les entreprises les plus risquées empruntent à <b>{fr(lv, 2)} %</b> au-dessus de l'État ({pb(c20)} en un mois, "
             f"{cent_txt(p)} sur cinq ans)" + (f" ; les mieux notées à {fr(der(ig), 2)} %" if ig is not None else "") + ". "
             + ("Les écarts s'élargissent : le marché du crédit se tend, ce qui précède souvent des baisses de taux de la Fed et une fuite "
                "vers les valeurs refuges." if (c20 or 0) > 30 else
                "Les écarts se resserrent : le crédit est détendu, appétit pour le risque." if (c20 or 0) < -20 else
                "Crédit calme." + (" Les écarts sont historiquement serrés : le marché ne prévoit aucun accident, ce qui laisse de la place à "
                                   "une mauvaise surprise." if (p or 50) < 15 else "")))
    return A("risque", "Crédit d'entreprise", sig, 0.5, f"{fr(lv, 2)} %", f"{pb(c20)} sur 1 mois",
             [("High yield", fr(lv, 2, unite=" %")), ("Investment grade", fr(der(ig), 2, unite=" %") if ig is not None else None),
              ("Sur 5 ans", ordinal(p))], texte, depuis(hy, 2), jdate(hy))


def a_nfci(y, f, ctx):
    s = propre(f.get("nfci"))
    if s is None or len(s) < 10:
        return None
    lv, c4 = der(s), chg(s, 4, "abs")
    sig = clip((c4 or 0) / 0.1, -1, 1) * 0.4
    texte = (f"Indice des conditions financières de la Fed de Chicago : <b>{fr(lv, 2)}</b> ({fr(c4, 2, True)} en quatre semaines). "
             + ("Au-dessus de zéro, les conditions sont plus serrées que la normale. " if lv > 0 else "Sous zéro, les conditions sont plus souples que la normale. ")
             + ("Elles se resserrent : la Fed devient plus sensible aux risques de ralentissement." if (c4 or 0) > 0.05 else
                "Elles s'assouplissent : l'économie dispose de crédit abondant." if (c4 or 0) < -0.05 else ""))
    return A("risque", "Conditions financières", sig, 0.3, fr(lv, 2), f"{fr(c4, 2, True)} sur 4 semaines", [], texte, depuis(s, 3), jdate(s))


def a_actions(y, f, ctx):
    s = propre(y.get("spx"))
    if s is None or len(s) < 60:
        return None
    lv, c20 = der(s), chg(s, 20)
    dd = (lv / float(s.tail(252).max()) - 1) * 100
    _, corr = beta(y.get("or"), s, "pct", 60)
    sig = 0.6 if dd < -10 else 0.3 if dd < -5 else (-0.2 if (c20 or 0) > 4 else 0)
    texte = (f"Le S&P 500 est à <b>{fr(dd, 1)} %</b> de son plus haut d'un an ({pc(c20)} en un mois). "
             + ("Correction marquée : les investisseurs réduisent le risque, une partie de l'argent va vers l'or. " if dd < -10 else
                "Repli modéré des actions. " if dd < -5 else "Les actions sont près de leurs sommets. ")
             + (f"Corrélation de l'or avec les actions sur 60 séances : <b>{fr(corr, 2)}</b> "
                + ("(ils montent ensemble : l'or profite de la liquidité abondante, et chuterait aussi en cas de purge)." if corr > 0.3 else
                   "(sens opposé : l'or joue son rôle de couverture)." if corr < -0.2 else "(indépendants).") if corr is not None else ""))
    return A("risque", "Actions et appétit pour le risque", sig, 0.35, f"{fr(dd, 1)} %", "depuis le plus haut 1 an",
             [("1 mois", pc(c20)), ("Corrélation or 60 j", fr(corr, 2) if corr is not None else None)], texte, depuis(s, 1), jdate(s))


def a_geo(y, f, ctx):
    b = ctx.get("barometre")
    if not b or not b.get("n"):
        return None
    esc_, desc, hawk, dove = b.get("esc", 0), b.get("desc", 0), b.get("hawk", 0), b.get("dove", 0)
    sig = clip((esc_ - desc) / max(4, b["n"] * 0.06), -1.2, 1.2)
    ex = (b.get("esc_ex") or []) if esc_ >= desc else (b.get("desc_ex") or [])
    texte = (f"Dans les {b['n']} titres d'actualité lus, <b>{esc_}</b> parlent d'escalade (frappes, sanctions, menaces) et <b>{desc}</b> "
             f"de détente (accords, cessez-le-feu). Côté Fed : {hawk} titres plutôt durs, {dove} plutôt souples. "
             + ("La tension domine : prime de risque géopolitique dans l'or. Elle peut disparaître très vite à la moindre annonce de détente."
                if esc_ > desc + 2 else "La détente domine : la prime de risque géopolitique se dégonfle." if desc > esc_ + 2 else
                "Ni escalade ni détente dominante.")
             + (f" Exemple : « {esc(ex[0])} »." if ex else ""))
    return A("risque", "Géopolitique et ton des actualités", sig, 0.35, f"{esc_} / {desc}", "escalade / détente",
             [("Escalade", str(esc_)), ("Détente", str(desc)), ("Fed dure", str(hawk)), ("Fed souple", str(dove))], texte, None, None)


# ---------------------------------------------------------------------------
# 6. LIQUIDITÉ ET DETTE
# ---------------------------------------------------------------------------

def a_liquidite(y, f, ctx):
    lq = ctx.get("liq")
    if not lq:
        return None
    d4, d13 = lq.get("d4"), lq.get("d13")
    sig = clip((d13 or 0) / 3, -1.2, 1.2)
    texte = (f"Liquidité nette injectée par la Fed (bilan moins compte du Trésor moins reverse repo) : <b>{fr(lq['niveau'], 2)} k Md$</b>, "
             f"{pc(d4)} en un mois, {pc(d13)} en trois mois. Bilan {fr(lq['bilan'], 2)} k Md$, compte du Trésor {fr(lq['tga'], 2)} k Md$, "
             f"reverse repo {fr(lq['rrp'], 2)} k Md$. "
             + ("Plus de liquidité dans le système soutient les actifs rares, dont l'or." if (d13 or 0) > 2 else
                "La liquidité se retire (resserrement quantitatif, Trésor qui remplit son compte) : vent contraire pour tous les actifs."
                if (d13 or 0) < -2 else "Liquidité stable."))
    return A("liquidite", "Liquidité de la Fed", sig, 0.45, f"{fr(lq['niveau'], 2)} k Md$", f"{pc(d13)} sur 3 mois",
             [("1 mois", pc(d4)), ("3 mois", pc(d13)), ("Bilan Fed", fr(lq["bilan"], 2, unite=" k Md$"))], texte, lq.get("serie"), lq.get("date"))


def a_adjudic(y, f, ctx):
    ad = ctx.get("adjudic")
    pas = (ad or {}).get("passees") or []
    if len(pas) < 2:
        return None
    fa = sum(1 for p in pas if p.get("qualite") == "faible")
    so = sum(1 for p in pas if p.get("qualite") == "solide")
    sig = clip((fa - so) * 0.4, -0.8, 1.2)
    der_ = pas[0]
    texte = (f"Sur les {len(pas)} dernières adjudications de dette américaine dont le résultat est publié (depuis le {pas[-1]['date']:%d/%m}), "
             f"<b>{fa}</b> ont été faibles et <b>{so}</b> solides "
             f"(taux de couverture comparé à la moyenne des six précédentes). Dernière : {esc(der_['terme'])} le {der_['date']:%d/%m}, "
             f"couverture {fr(der_['btc'], 2)}" + (f" (moyenne {fr(der_['btc_moy'], 2)})" if der_.get("btc_moy") else "") + ". "
             + ("Une demande faible pour la dette US fait monter la prime de terme et nourrit la défiance : favorable à l'or."
                if fa > so else "La dette US trouve preneur sans difficulté : pas de signal de défiance." if so > fa else "Demande normale."))
    return A("liquidite", "Demande pour la dette US", sig, 0.35, f"{fa} faible{'s' if fa > 1 else ''} / {so} solide{'s' if so > 1 else ''}",
             "adjudications récentes", [], texte, None, der_["date"])


# ---------------------------------------------------------------------------
# 7. FLUX ET POSITIONNEMENT
# ---------------------------------------------------------------------------

def a_cot(y, f, ctx):
    c = ctx.get("cot")
    if not c:
        return None
    p = c.get("pct3a")
    if p is None:
        return None
    sig = -0.9 if p >= 90 else -0.4 if p >= 80 else 0.9 if p <= 10 else 0.5 if p <= 25 else 0.0
    if (c.get("chg") or 0) > 0 and (c.get("d_prix") or 0) > 0:
        sig += 0.2
    titre_l, lect = c.get("lecture") or ("", "")
    texte = (f"Position nette des fonds spéculatifs sur le COMEX : <b>{fr(c['net'] / 1000, 1)} k contrats</b> "
             f"({fr(c['chg'] / 1000, 1, True)} k sur la semaine), {ordinal(p)} sur trois ans. "
             + ("Positionnement saturé : la plupart des acheteurs potentiels sont déjà dedans, le risque est une liquidation brutale au premier choc."
                if p >= 85 else "Positionnement léger : beaucoup de fonds peuvent encore acheter, le carburant d'une hausse est disponible."
                if p <= 20 else "Positionnement moyen, pas d'excès. ")
             + (f" Dernière semaine : <b>{esc(titre_l)}</b>, {esc(lect[0].lower() + lect[1:]) if lect else ''}" if titre_l else ""))
    return A("flux", "Positionnement des fonds (COT)", sig, 0.55, f"{ordinal(p)}", f"{fr(c['chg'] / 1000, 1, True)} k contrats sur la semaine",
             [("Net", fr(c["net"] / 1000, 1, unite=" k")), ("% de l'intérêt ouvert", fr(c.get("pct_oi"), 1, unite=" %") if c.get("pct_oi") is not None else None)]
             + [(g["lib"], f"{ordinal(g.get('pct3a'))}") for g in (c.get("groupes") or [])[:1]],
             texte, None, c.get("date"))


def a_etf(y, f, ctx):
    g = ctx.get("gld")
    if not g:
        return None
    d5, d20 = g.get("d5") or 0, g.get("d20") or 0
    sig = clip(d20 / 15, -1.5, 1.5)
    texte = (f"Le plus gros ETF or (GLD) détient <b>{fr(g['t'], 1)} tonnes</b> : <b>{fr(d5, 1, True)} t</b> en 5 jours "
             f"({fr(g.get('usd5'), 2, True, ' Md$')}), <b>{fr(d20, 1, True)} t</b> en un mois ({fr(g.get('usd20'), 2, True, ' Md$')}). "
             + ("Les investisseurs occidentaux achètent : flux de fond qui soutient la tendance." if d20 > 8 else
                "Les investisseurs occidentaux sortent : la hausse, s'il y en a une, vient d'ailleurs (banques centrales, Asie)." if d20 < -8 else
                "Flux faibles : les ETF ne sont pas le moteur en ce moment."))
    return A("flux", "Flux des ETF or", sig, 0.55, f"{fr(d20, 1, True)} t", "GLD sur 1 mois",
             [("5 jours", fr(d5, 1, True, " t")), ("1 mois", fr(d20, 1, True, " t")), ("Encours", fr(g["t"], 0, unite=" t"))], texte, None, g.get("date"))


def a_physique(y, f, ctx):
    st = ctx.get("structure")
    if not st:
        return None
    ref = st["ref"]
    sig = 1.0 if st.get("tension") else (0.3 if ref["vs_sofr"] < -0.2 else 0.0)
    texte = (f"Le coût de portage entre les deux premières échéances du future or ({esc(ref['libelle'])}) est de <b>{fr(ref['portage'], 2)} %</b> "
             f"par an, contre un SOFR à {fr(st['sofr'], 2)} %, soit un écart de <b>{fr(ref['vs_sofr'], 2, True)} pt</b>. "
             + ("Le portage est nettement sous le taux sans risque : le métal physique est recherché (on paie pour l'avoir tout de suite). "
                "Signe de tension sur l'or physique, favorable aux prix." if st.get("tension") else
                "Portage proche du taux sans risque : pas de tension sur le physique."))
    return A("flux", "Tension sur l'or physique", sig, 0.4, fr(ref["vs_sofr"], 2, True, " pt"), "portage vs SOFR",
             [("Portage", fr(ref["portage"], 2, unite=" %")), ("SOFR", fr(st["sofr"], 2, unite=" %")),
              ("Taux de location implicite", fr(st.get("location_implicite"), 2, unite=" %"))], texte, None, None)


def a_tendance(y, f, ctx):
    s = propre(y.get("or"))
    if s is None or len(s) < 210:
        return None
    lv, c20, c60 = der(s), chg(s, 20), chg(s, 60)
    m50, m200 = float(s.tail(50).mean()), float(s.tail(200).mean())
    h52 = float(s.tail(252).max())
    sig = clip((c60 or 0) / 8, -1, 1) * 0.5
    dist = (lv / h52 - 1) * 100
    texte = (f"L'or est {('au-dessus' if lv > m200 else 'en dessous')} de sa moyenne 200 jours ({fr((lv / m200 - 1) * 100, 1, True)} %) et "
             f"{('au-dessus' if lv > m50 else 'en dessous')} de sa moyenne 50 jours, à {fr(dist, 1)} % de son plus haut d'un an. "
             f"Performance : {pc(c20)} en un mois, {pc(c60)} en trois mois. "
             + ("Les fonds qui suivent les tendances (CTA) sont acheteurs tant que ces moyennes tiennent : ils amplifient la hausse."
                if lv > m50 > m200 else "Les fonds de tendance sont vendeurs ou absents : ils amplifient les baisses."
                if lv < m50 < m200 else "Tendance de fond indécise : les fonds de tendance réduisent leurs positions."))
    return A("flux", "Flux de tendance (fonds systématiques)", sig, 0.3, pc(c60), "sur 3 mois",
             [("Moyenne 50 j", fr(m50, 0, unite=" $")), ("Moyenne 200 j", fr(m200, 0, unite=" $")), ("Plus haut 1 an", fr(h52, 0, unite=" $"))],
             texte, depuis(s, 1), jdate(s))


def prime_shanghai(y, ctx):
    """Série de la prime de Shanghai en % : prix SGE converti en $ l'once contre l'or à Londres au même moment."""
    sge, fx = propre(ctx.get("shanghai")), propre(y.get("usdcny"))
    if sge is None or fx is None or len(sge) < 60:
        return None
    fxd = fx.copy()
    fxd.index = fxd.index.normalize()
    fxd = fxd[~fxd.index.duplicated(keep="last")]
    usd = (sge * 31.1034768 / fxd.reindex(fxd.index.union(sge.index)).ffill().reindex(sge.index)).dropna()
    base = ctx.get("base") or 0.0
    px_fut = ctx.get("px") or 0.0
    ratio = (1 - base / px_fut) if px_fut and base else 1.0     # future COMEX -> spot (écart mesuré aujourd'hui)
    h = ctx.get("heures")
    ref = None
    if h is not None and len(h):
        c = h["close"].dropna()
        idx = c.index.tz_convert("UTC") if c.index.tz is not None else c.index.tz_localize("UTC")
        c = pd.Series(c.to_numpy(), index=idx)
        t_fix = (usd.index + pd.Timedelta(hours=6, minutes=15)).tz_localize("UTC")     # 14 h 15 à Pékin
        vals = []
        for t_ in t_fix:
            av = c[:t_]
            vals.append(float(av.iloc[-1]) if len(av) and (t_ - av.index[-1]) <= pd.Timedelta(hours=3) else np.nan)
        ref = pd.Series(vals, index=usd.index)
    g = propre(y.get("or"))
    if g is not None:      # repli : clôture COMEX de la veille
        gd = g.copy()
        gd.index = gd.index.normalize()
        gd = gd[~gd.index.duplicated(keep="last")]
        veille = gd.shift(1).reindex(gd.index.union(usd.index)).ffill().reindex(usd.index)
        ref = veille if ref is None else ref.fillna(veille)
    if ref is None:
        return None
    prime = ((usd / (ref * ratio)) - 1) * 100
    prime = prime.dropna()
    if len(prime) < 20 or abs(float(prime.tail(20).median())) > 6:     # écart impossible : données incohérentes
        return None
    return prime


def a_shanghai(y, f, ctx):
    pr = prime_shanghai(y, ctx)
    if pr is None or len(pr) < 40:
        return None
    lv, m20 = float(pr.iloc[-1]), float(pr.tail(20).mean())
    hist = pr.tail(250)
    med, sd = float(hist.median()), float(hist.std()) or 0.5
    p = float((hist <= m20).mean() * 100)
    z = (m20 - med) / sd
    sig = clip(z * 0.6, -1.2, 1.2)
    px = ctx.get("px") or 0
    sge = propre(ctx.get("shanghai"))
    texte = (f"L'or se paie <b>{fr(lv, 2, True)} %</b> à Shanghai par rapport à Londres (environ {fr(lv / 100 * px, 0, True)} $ l'once), "
             f"<b>{fr(m20, 2, True)} %</b> en moyenne sur 20 séances, contre {fr(med, 2, True)} % d'habitude sur un an ({ordinal(p)}). "
             + ("Une prime élevée signale une forte demande chinoise (particuliers, bijoutiers, importateurs) : les acheteurs chinois "
                "paient plus cher pour obtenir du métal, un soutien de fond pour les prix mondiaux." if z > 0.8 else
                "Une prime faible ou une décote signale une demande chinoise en retrait : l'or manque d'un de ses premiers acheteurs." if z < -0.8 else
                "La demande chinoise est dans la normale de l'année.")
             + f" Prix de référence SGE : {fr(der(sge), 2)} yuans le gramme.")
    return A("flux", "Demande chinoise (prime de Shanghai)", sig, 0.45, fr(lv, 2, True, " %"), f"moyenne 20 séances {fr(m20, 2, True)} %",
             [("Moyenne 20 j", fr(m20, 2, True, " %")), ("Normale 1 an", fr(med, 2, True, " %")), ("Sur 1 an", ordinal(p)),
              ("SGE", fr(der(sge), 2, unite=" ¥/g"))], texte, pr.tail(250), pr.index[-1])


def a_banques(y, f, ctx):
    bq = ctx.get("banques")
    if not bq or not bq.get("pays"):
        return None
    tot3 = sum(x["d3"] for x in bq["pays"] if x.get("d3") is not None)
    ach = [x for x in bq["pays"] if (x.get("d3") or 0) > 0.5]
    sig = clip(tot3 / 40, -1, 1.2)
    det = ", ".join(f"{esc(x['nom'])} {fr(x['d3'], 1, True)} t" for x in sorted(bq["pays"], key=lambda x: -(x.get("d3") or 0))[:5])
    texte = (f"Sur les trois derniers mois connus (jusqu'à {esc(bq['dernier'])}), les banques centrales suivies ont ajouté <b>{fr(tot3, 1, True)} tonnes</b> "
             f"à leurs réserves ({det}). " + (f"{len(ach)} achètent activement. " if ach else "")
             + "Depuis 2022, ces achats (plus de 1 000 tonnes par an au niveau mondial) sont le principal moteur de fond de l'or : "
             "ils expliquent pourquoi l'or a monté malgré des taux réels élevés. "
             + (f"Dernière nouvelle : « {esc(bq['titre'])} »." if bq.get("titre") else "")
             + " Source : FMI (publié avec un à deux mois de retard).")
    return A("flux", "Achats des banques centrales", sig, 0.5, fr(tot3, 1, True, " t"), f"3 mois jusqu'à {esc(bq['dernier'])}",
             [(x["nom"], fr(x.get("d3"), 1, True, " t")) for x in sorted(bq["pays"], key=lambda x: -(x.get("d3") or 0))[:4]],
             texte, bq.get("serie"), None)


def a_vol_or(y, f, ctx):
    gvz = propre(y.get("gvz"))
    v = ctx.get("vol") or {}
    if gvz is None:
        return None
    lv, p, c20 = der(gvz), centile(gvz, 252), chg(gvz, 20, "abs")
    px = ctx.get("px")
    jour = px * lv / 100 / math.sqrt(252) if px else None
    semaine = px * lv / 100 / math.sqrt(52) if px else None
    texte = (f"Volatilité implicite de l'or (GVZ) : <b>{fr(lv, 1)} %</b> ({fr(c20, 1, True)} en un mois, {cent_txt(p)} sur un an)"
             + (f", volatilité réalisée sur 20 jours {fr(v.get('realisee'), 1)} %" if v.get("realisee") is not None else "") + ". "
             + (f"Les options prévoient un mouvement typique d'environ <b>±{fr(jour, 0)} $</b> par jour et <b>±{fr(semaine, 0)} $</b> par semaine. "
                if jour else "")
             + ("Une volatilité élevée signale un marché nerveux : élargir les stops ou réduire la taille." if (p or 50) > 80 else
                "Volatilité basse : les mouvements violents sont moins probables, mais une compression longue précède souvent un mouvement fort."
                if (p or 50) < 20 else ""))
    return A("flux", "Volatilité attendue de l'or", 0.0, 0.2, f"{fr(lv, 1)} %", f"±{fr(jour, 0)} $ par jour" if jour else "",
             [("Sur 1 an", ordinal(p)), ("Réalisée 20 j", fr(v.get("realisee"), 1, unite=" %") if v.get("realisee") is not None else None)],
             texte, depuis(gvz, 1), jdate(gvz))


# ---------------------------------------------------------------------------
# 8. INTERMARCHÉ ET RÉGIME
# ---------------------------------------------------------------------------

def a_equilibre(y, f, ctx):
    g, r, d = propre(y.get("or")), propre(f.get("reel10")), propre(y.get("dxy"))
    if g is None or r is None or d is None:
        return None
    n = lambda s: s.set_axis(s.index.normalize())
    df = pd.concat({"g": np.log(n(g)), "r": n(r), "d": np.log(n(d))}, axis=1, join="inner").dropna()
    df = df[~df.index.duplicated(keep="last")].tail(504)
    if len(df) < 200:
        return None
    X = np.column_stack([np.ones(len(df)), df["r"], df["d"], np.arange(len(df)) / 252])
    coef, *_ = np.linalg.lstsq(X, df["g"].to_numpy(), rcond=None)
    fit = X @ coef
    res = df["g"].to_numpy() - fit
    r2 = 1 - float((res ** 2).sum()) / float(((df["g"] - df["g"].mean()) ** 2).sum())
    ecart = float(np.exp(res[-1]) - 1) * 100
    juste = float(np.exp(fit[-1]))
    sd = float(res.std()) * 100
    il_y_a = float(np.exp(res[-61]) - 1) * 100 if len(res) > 61 else None
    zz = ecart / sd if sd else 0
    sig = clip(-zz * 0.4, -0.8, 0.8)
    texte = (f"Modèle sur deux ans : le prix de l'or expliqué par le taux réel, le dollar et la tendance de fond (achats réguliers des banques "
             f"centrales). Il « devrait » valoir environ <b>{fr(juste, 0)} $</b> ; il cote {fr(der(g), 0)} $, soit un écart de "
             f"<b>{pc(ecart)}</b> ({fr(zz, 1, True)} écart-type). "
             + (f"Il y a trois mois, l'écart était de {pc(il_y_a)}. " if il_y_a is not None else "")
             + ("L'or est cher par rapport à ses moteurs : un retour vers l'équilibre est possible, surtout si un choc de taux survient. "
                if zz > 1.5 else "L'or est bon marché par rapport à ses moteurs : la pression vendeuse va au-delà de la macro, terrain de rebond. "
                if zz < -1.5 else "L'or est proche de ce que justifient ses moteurs. ")
             + f"Le modèle explique {r2 * 100:.0f} % des variations de niveau : c'est un repère, pas une cible.")
    return A("inter", "Valeur d'équilibre de l'or", sig, 0.35 * max(0.3, r2), f"{fr(juste, 0)} $", f"écart {pc(ecart)}",
             [("Prix", fr(der(g), 0, unite=" $")), ("Équilibre", fr(juste, 0, unite=" $")), ("Écart", pc(ecart)), ("Il y a 3 mois", pc(il_y_a) if il_y_a is not None else None)],
             texte, pd.Series(res * 100, index=df.index).tail(250), df.index[-1])


def a_flux_caches(y, f, ctx):
    rg = ctx.get("regime_f")
    if not rg:
        return None
    r2, res20 = rg["r2_60"], rg["b20"]["residu"]
    sig = clip(res20 / 3, -1, 1) * 0.7
    texte = (f"Sur 60 séances, les taux réels et le dollar expliquent <b>{r2 * 100:.0f} %</b> des mouvements quotidiens de l'or "
             f"(moteur dominant : {esc(rg['dominant'])}). Sur 20 jours, la macro justifiait <b>{pc(rg['b20']['attendu'])}</b>, l'or a fait "
             f"<b>{pc(rg['b20']['reel'])}</b> : écart de <b>{pc(res20)}</b>. " + esc(rg.get("lecture_flux", "")))
    return A("inter", "Ce que la macro n'explique pas (flux cachés)", sig, 0.5, pc(res20), "écart au modèle sur 20 jours",
             [("Part expliquée 60 j", f"{r2 * 100:.0f} %"), ("Attendu 20 j", pc(rg["b20"]["attendu"])), ("Réel 20 j", pc(rg["b20"]["reel"]))],
             texte, None, None)


def a_mines(y, f, ctx):
    g, m = propre(y.get("or")), propre(y.get("gdx"))
    if g is None or m is None:
        return None
    gc, mc = chg(g, 20), chg(m, 20)
    if gc is None or mc is None:
        return None
    rel = mc - gc
    sig = clip(rel / 6, -1, 1) * 0.6
    texte = (f"Sur un mois, les mines d'or (GDX) font <b>{pc(mc)}</b> contre <b>{pc(gc)}</b> pour le métal. "
             + ("Les mines surperforment : les investisseurs en actions parient sur la durée de la hausse, bonne confirmation." if rel > 3 else
                "Les mines sous-performent : les investisseurs en actions ne croient pas au mouvement, signe de fragilité." if rel < -3 else
                "Les mines suivent le métal sans signal particulier."))
    return A("inter", "Mines d'or contre métal", sig, 0.4, pc(rel), "écart mines − or sur 1 mois", [("GDX 1 mois", pc(mc)), ("Or 1 mois", pc(gc))],
             texte, None, jdate(m))


def a_metaux(y, f, ctx):
    g, ag, cu = propre(y.get("or")), propre(y.get("argent")), propre(y.get("cuivre"))
    if g is None or ag is None:
        return None
    df = pd.concat([g, ag], axis=1, join="inner").dropna()
    rat = df.iloc[:, 0] / df.iloc[:, 1]
    lv, c20 = float(rat.iloc[-1]), chg(rat, 20)
    gc = chg(g, 20) or 0
    sig = 0.4 if (c20 or 0) < -3 and gc > 0 else (-0.3 if (c20 or 0) > 3 and gc > 0 else 0)
    cu_txt = ""
    if cu is not None:
        dc = pd.concat([g, cu], axis=1, join="inner").dropna()
        rc = dc.iloc[:, 0] / dc.iloc[:, 1]
        cc = chg(rc, 20)
        cu_txt = (f" Le ratio or / cuivre a fait {pc(cc)} en un mois : "
                  + ("l'or défensif bat le cuivre cyclique, inquiétude sur la croissance mondiale." if (cc or 0) > 3 else
                     "le cuivre bat l'or, optimisme sur la croissance." if (cc or 0) < -3 else "pas de signal de croissance."))
    texte = (f"Ratio or / argent à <b>{fr(lv, 1)}</b> ({pc(c20)} en un mois). "
             + ("L'argent surperforme pendant la hausse de l'or : participation large des métaux, hausse saine." if (c20 or 0) < -3 and gc > 0 else
                "L'or monte seul, sans l'argent : hausse défensive (refuge), moins large." if (c20 or 0) > 3 and gc > 0 else
                "Les deux métaux évoluent ensemble.") + cu_txt)
    return A("inter", "Argent et cuivre", sig, 0.35, fr(lv, 1), f"or/argent, {pc(c20)} sur 1 mois", [("Argent 1 mois", pc(chg(ag, 20)))],
             texte, rat.tail(250), rat.index[-1])


def a_regime(y, f, ctx):
    rg = ctx.get("regime")
    if not rg:
        return None
    sig = {"up": 0.8, "down": -0.8}.get(rg.get("ton"), 0.0)
    texte = f"<b>{esc(rg['nom'])}</b> : {esc(rg['resume'])} {esc(rg['explication'])} {esc(rg['consequence'])}"
    return A("inter", "Régime de marché", sig, 0.4, esc(rg["nom"]), esc(rg["resume"]), [], texte, None, None)


ANALYSES = [a_reel, a_fedwatch, a_deux_ans, a_courbe, a_prime, a_decompo,
            a_inflation, a_reel_fed, a_breakevens, a_menages, a_petrole,
            a_sahm, a_nfp, a_claims, a_activite, a_surprise, a_confiance,
            a_dxy, a_differentiel, a_yen, a_yuan, a_or_devises,
            a_vol, a_credit, a_nfci, a_actions, a_geo,
            a_liquidite, a_adjudic,
            a_cot, a_etf, a_physique, a_shanghai, a_banques, a_tendance, a_vol_or,
            a_equilibre, a_flux_caches, a_mines, a_metaux, a_regime]


# ---------------------------------------------------------------------------
# SYNTHÈSE
# ---------------------------------------------------------------------------

def sensibilites(y, f, px):
    defs = [("Taux réel 10 ans", f.get("reel10"), "pb", 10, "+10 pb"), ("Taux 2 ans", f.get("us2"), "pb", 10, "+10 pb"),
            ("Dollar (DXY)", y.get("dxy"), "pct", 1, "+1 %"), ("Inflation anticipée 10 ans", f.get("be10"), "pb", 10, "+10 pb"),
            ("Pétrole (Brent)", y.get("brent"), "pct", 5, "+5 %"), ("S&P 500", y.get("spx"), "pct", 2, "+2 %"),
            ("USD/JPY", y.get("usdjpy"), "pct", 1, "+1 %"), ("Argent", y.get("argent"), "pct", 2, "+2 %")]
    out = []
    for nom, s, mode, choc, lib in defs:
        if s is None:
            continue
        b60, c60 = beta(y.get("or"), s, mode, 60)
        b250, c250 = beta(y.get("or"), s, mode, 250)
        if b60 is None:
            continue
        out.append({"nom": nom, "choc": lib, "pct": b60 * choc, "usd": b60 * choc / 100 * px if px else None, "corr": c60,
                    "pct_1a": (b250 * choc) if b250 is not None else None, "corr_1a": c250})
    out.sort(key=lambda x: -abs(x["corr"] or 0))
    return out


def quadrant(an):
    """Régime macro : dynamique de la croissance × dynamique de l'inflation."""
    par = {x["titre"]: x for x in an}
    gr = [-par[t]["s"] for t in ("Créations d'emplois", "Inscriptions au chômage", "Activité : PIB, industrie, consommation",
                                 "Surprises économiques", "Chômage et signal de récession") if t in par]
    inf = [par[t]["s"] for t in ("Inflation réalisée et sa dynamique", "Inflation anticipée par les marchés", "Pétrole et inflation importée") if t in par]
    if not gr or not inf:
        return None
    g, i = sum(gr) / len(gr), sum(inf) / len(inf)
    if g >= 0 and i >= 0:
        q = ("Surchauffe", "La croissance tient et l'inflation remonte : la Fed reste dure. L'or est tiraillé entre la hausse des taux "
             "(négatif) et la demande de protection (positif). Historiquement neutre à légèrement positif.", 0)
    elif g >= 0 and i < 0:
        q = ("Croissance sans inflation", "Le scénario rêvé pour les actions. L'or n'a pas de rôle de protection à jouer : "
             "historiquement le régime le moins favorable.", -1)
    elif g < 0 and i >= 0:
        q = ("Stagflation", "La croissance ralentit pendant que l'inflation résiste : la Fed est coincée. Historiquement le régime le "
             "plus favorable à l'or (années 1970, 2022).", 1)
    else:
        q = ("Ralentissement désinflationniste", "La croissance et l'inflation ralentissent : la Fed peut baisser ses taux, les taux réels "
             "reculent. Favorable à l'or, surtout dans la phase où les baisses arrivent.", 1)
    return {"nom": q[0], "texte": q[1], "ton": q[2], "g": g, "i": i}


def contradictions(y, f, an, score):
    out = []
    g5, g20 = chg(y.get("or"), 5), chg(y.get("or"), 20)
    r5, r20 = chg(f.get("reel10"), 5, "pb"), chg(f.get("reel10"), 20, "pb")
    d20 = chg(y.get("dxy"), 20)
    if g20 is not None and r20 is not None and g20 > 2 and r20 > 10:
        out.append(f"L'or a pris {pc(g20)} en un mois <b>malgré</b> des taux réels en hausse de {pb(r20)} : la demande vient d'acheteurs "
                   "insensibles aux taux (banques centrales, refuge). Tant qu'elle dure, les mauvaises nouvelles de taux pèsent peu.")
    if g20 is not None and r20 is not None and g20 < -2 and r20 < -10:
        out.append(f"L'or recule de {pc(g20)} alors que les taux réels baissent de {pb(r20)} : des vendeurs pèsent au-delà de la macro "
                   "(prises de bénéfices, liquidations). Signal de faiblesse à respecter.")
    if g20 is not None and d20 is not None and g20 > 1.5 and d20 > 1:
        out.append(f"L'or ({pc(g20)}) et le dollar ({pc(d20)}) montent ensemble : fuite vers la sécurité. Le dollar n'est plus un bon "
                   "indicateur avancé, suivre plutôt la géopolitique et le VIX.")
    if g20 is not None and abs(score) >= 15 and abs(g20) >= 1.5 and (score > 0) != (g20 > 0):
        out.append(f"Le fondamental est {'favorable' if score > 0 else 'défavorable'} ({fr(score, 0, True)}) mais l'or a fait {pc(g20)} "
                   "en un mois : le prix et la macro divergent. Soit le prix rattrape la macro, soit un moteur non mesuré domine.")
    par = {x["titre"]: x for x in an}
    c, e = par.get("Positionnement des fonds (COT)"), par.get("Flux des ETF or")
    if c and e and c["s"] < -0.3 and e["s"] < -0.3:
        out.append("Les fonds sont déjà très acheteurs et les ETF se vident : le carburant de la hausse s'épuise, prudence sur les achats tardifs.")
    if c and e and c["s"] > 0.3 and e["s"] > 0.3:
        out.append("Les fonds sont peu exposés et les ETF achètent : il reste de la marge pour que la hausse s'étende.")
    if g5 is not None and r5 is not None and abs(r5) > 8 and abs(g5) < 0.3:
        out.append(f"Les taux réels ont bougé de {pb(r5)} en 5 jours sans que l'or réagisse : il absorbe le choc, la sensibilité aux taux "
                   "est faible en ce moment.")
    fav = [x for x in an if x["s"] * x["conf"] >= 0.3]
    dfv = [x for x in an if x["s"] * x["conf"] <= -0.3]
    if fav and dfv and len(fav) >= 3 and len(dfv) >= 3:
        out.append(f"Signaux partagés : {len(fav)} analyses soutiennent l'or, {len(dfv)} pèsent. Conviction réduite : laisser la technique "
                   "trancher et réduire la taille.")
    return out


def scenarios(y, f, an, score, sens):
    px = der(y.get("or"))
    r, d = der(f.get("reel10")), der(y.get("dxy"))
    bs = {x["nom"]: x for x in sens}
    out = []
    if r is not None and d is not None:
        br, bd = bs.get("Taux réel 10 ans"), bs.get("Dollar (DXY)")
        imp_h = imp_b = None
        if br and bd and px:
            imp_h = (-br["pct"] * 1.5 - bd["pct"] * 1.5) / 100 * px
            imp_b = -imp_h
        out.append({"nom": "Scénario haussier", "ton": "up",
                    "si": f"taux réel 10 ans sous {fr(r - 0.15, 2)} % et dollar index sous {fr(d * 0.985, 2)}",
                    "effet": (f"effet macro estimé ≈ {fr(imp_h, 0, True)} $ (sensibilités actuelles)" if imp_h is not None else ""),
                    "declencheurs": "inflation ou emploi en dessous des prévisions, discours plus souple de la Fed, tension géopolitique, crédit qui se tend"})
        out.append({"nom": "Scénario baissier", "ton": "down",
                    "si": f"taux réel 10 ans au-dessus de {fr(r + 0.15, 2)} % et dollar index au-dessus de {fr(d * 1.015, 2)}",
                    "effet": (f"effet macro estimé ≈ {fr(imp_b, 0, True)} $ (sensibilités actuelles)" if imp_b is not None else ""),
                    "declencheurs": "chiffres d'inflation ou d'emploi au-dessus des prévisions, Fed plus dure, détente géopolitique, sorties d'ETF"})
    top = sorted(an, key=lambda x: -abs(x["s"] * x["conf"]))[:3]
    out.insert(0, {"nom": "Scénario central", "ton": "up" if score > 10 else "down" if score < -10 else "flat",
                   "si": "les moteurs actuels restent en place",
                   "effet": ("le décor reste " + ("porteur" if score > 10 else "défavorable" if score < -10 else "neutre") + " pour l'or"),
                   "declencheurs": "moteurs dominants : " + ", ".join(x["titre"].lower() for x in top)})
    return out


def agenda_scenarios(cal, now):
    """Pour les annonces majeures des 7 prochains jours : réaction probable de l'or selon le chiffre."""
    import re
    out = []
    for e in cal or []:
        d = e.get("date")
        if d is None or e.get("impact") != "High" or d < now - pd.Timedelta(hours=1) or d > now + pd.Timedelta(days=7):
            continue
        t = e.get("titre", "")
        if re.search(r"FOMC|Federal Funds|Fed Chair|Powell|Rate Decision", t, re.I):
            haut, bas = "ton dur ou hausse plus forte : or en baisse", "ton souple ou baisse : or en hausse"
        elif re.search(r"Unemployment Rate|Claims", t, re.I):
            haut, bas = "au-dessus : économie plus faible, or en hausse", "en dessous : économie solide, or en baisse"
        elif re.search(r"CPI|PCE|PPI|Inflation|Price", t, re.I):
            haut, bas = "au-dessus : Fed plus dure, or en baisse à chaud", "en dessous : baisses de taux plus proches, or en hausse"
        else:
            haut, bas = "au-dessus : dollar et taux en hausse, or en baisse", "en dessous : dollar et taux en baisse, or en hausse"
        out.append({"date": d, "titre": t, "prev": e.get("prevision"), "precedent": e.get("precedent"), "reel": e.get("reel"),
                    "haut": haut, "bas": bas})
    return out[:8]


# ---------------------------------------------------------------------------
# APPRENTISSAGE : chaque analyse de marché rejouée jour par jour sur l'historique
# ---------------------------------------------------------------------------
# Les mêmes formules que les analyses en direct sont recalculées pour chaque séance des deux dernières années, puis
# comparées à ce que l'or a fait ensuite (5 et 20 séances). Une analyse qui a eu un vrai pouvoir prédictif voit son poids
# augmenter (jusqu'à ×1,6), une analyse qui s'est trompée le voit baisser (jusqu'à ×0,4). Le sens d'une analyse n'est
# jamais inversé : un signal contrarien est seulement signalé. Les données FRED sont décalées d'un jour (publication).

CONF_HIST = {   # titre -> (thème, confiance de base) : même pondération que les analyses en direct
    "Taux réel 10 ans": ("fed", 0.9), "Taux 2 ans et anticipations": ("fed", 0.75), "Forme de la courbe des taux": ("fed", 0.6),
    "Prime de terme et dette US": ("fed", 0.45), "D'où vient le mouvement du 10 ans": ("fed", 0.4),
    "Inflation anticipée par les marchés": ("inflation", 0.55), "Pétrole et inflation importée": ("inflation", 0.35),
    "Dollar index (DXY)": ("dollar", 0.85), "Yen et portage": ("dollar", 0.4), "Yuan et demande chinoise": ("dollar", 0.3),
    "L'or dans les autres devises": ("dollar", 0.5), "Peur sur les marchés (VIX, MOVE)": ("risque", 0.5),
    "Crédit d'entreprise": ("risque", 0.5), "Actions et appétit pour le risque": ("risque", 0.35),
    "Flux de tendance (fonds systématiques)": ("flux", 0.3), "Mines d'or contre métal": ("inter", 0.4), "Argent et cuivre": ("inter", 0.35),
}


def _aligne(y, f):
    g = propre(y.get("or"))
    if g is None or len(g) < 150:
        return None, None, None
    g = g.copy()
    g.index = g.index.normalize()
    g = g[~g.index.duplicated(keep="last")]
    idx = g.index

    def Y(k):
        s = propre(y.get(k))
        if s is None:
            return None
        s = s.copy()
        s.index = s.index.normalize()
        s = s[~s.index.duplicated(keep="last")]
        return s.reindex(s.index.union(idx)).ffill(limit=5).reindex(idx)

    def F(k):     # FRED : valeur connue le lendemain de sa date
        s = propre(f.get(k))
        if s is None:
            return None
        s = s.copy()
        s.index = s.index.normalize() + pd.Timedelta(days=1)
        s = s[~s.index.duplicated(keep="last")]
        return s.reindex(s.index.union(idx)).ffill(limit=10).reindex(idx)
    return g, Y, F


def signaux_historiques(y, f):
    g, Y, F = _aligne(y, f)
    if g is None:
        return None, None
    d = lambda s, n=20: s - s.shift(n)
    p = lambda s, n=20: (s / s.shift(n) - 1) * 100
    S = {}
    reel, us2, us10, be10, prime = F("reel10"), F("us2"), Y("us10"), F("be10"), F("prime_terme")
    if reel is not None:
        S["Taux réel 10 ans"] = -(d(reel) * 100 / 15).clip(-2, 2)
    if us2 is not None:
        S["Taux 2 ans et anticipations"] = -(d(us2) * 100 / 15).clip(-2, 2)
    if us2 is not None and us10 is not None:
        d2, d10 = d(us2) * 100, d(us10) * 100
        dp = d10 - d2
        bas, haut = (d2 <= 0) & (d10 <= 0), (d2 >= 0) & (d10 >= 0)
        v = np.select([(d2.abs() < 6) & (d10.abs() < 6), bas & (dp > 0), bas, haut & (dp > 0), haut, d2 < 0],
                      [0.0, 1.2, 0.6, 0.2, -1.2, 0.3], default=-0.3)
        S["Forme de la courbe des taux"] = pd.Series(v, index=g.index).where(d2.notna() & d10.notna())
    if prime is not None:
        S["Prime de terme et dette US"] = (d(prime) * 100 / 15).clip(-1.2, 1.2)
    if reel is not None and be10 is not None:
        S["D'où vient le mouvement du 10 ans"] = ((d(be10) - d(reel)) * 100 / 25).clip(-1.2, 1.2)
    if be10 is not None:
        S["Inflation anticipée par les marchés"] = (d(be10) * 100 / 10).clip(-1.5, 1.5)
    for k, titre, fn in (("brent", "Pétrole et inflation importée", lambda s: (p(s) / 12).clip(-1, 1) * 0.5),
                         ("dxy", "Dollar index (DXY)", lambda s: -(p(s) / 1.5).clip(-2, 2)),
                         ("usdjpy", "Yen et portage", lambda s: -(p(s) / 3).clip(-1, 1)),
                         ("usdcny", "Yuan et demande chinoise",
                          lambda s: (p(s).clip(0, 1) * 0.4).where(p(s) >= 0, (p(s).abs() * 0.2).clip(upper=0.2)))):
        s = Y(k)
        if s is not None:
            S[titre] = fn(s)
    autres = []
    for k, op in (("eurusd", "div"), ("usdjpy", "mul"), ("usdcny", "mul"), ("usdinr", "mul")):
        s = Y(k)
        if s is not None:
            autres.append(p(g / s if op == "div" else g * s))
    if autres:
        S["L'or dans les autres devises"] = (pd.concat(autres, axis=1).mean(axis=1) / 3).clip(-1.2, 1.2)
    vix = Y("vix")
    if vix is not None:
        g5 = p(g, 5)
        v = np.select([(vix >= 30) & (g5 < -1.5), (vix >= 22) | (d(vix, 5) > 4), vix < 14], [-0.6, 0.7, -0.2], default=0.0)
        S["Peur sur les marchés (VIX, MOVE)"] = pd.Series(v, index=g.index).where(vix.notna())
    hy = F("hy")
    if hy is not None:
        S["Crédit d'entreprise"] = (d(hy) * 100 / 40).clip(-0.5, 1.2)
    spx = Y("spx")
    if spx is not None:
        dd = (spx / spx.rolling(252, min_periods=60).max() - 1) * 100
        v = np.select([dd < -10, dd < -5, p(spx) > 4], [0.6, 0.3, -0.2], default=0.0)
        S["Actions et appétit pour le risque"] = pd.Series(v, index=g.index).where(dd.notna())
    S["Flux de tendance (fonds systématiques)"] = (p(g, 60) / 8).clip(-1, 1) * 0.5
    gdx = Y("gdx")
    if gdx is not None:
        S["Mines d'or contre métal"] = ((p(gdx) - p(g)) / 6).clip(-1, 1) * 0.6
    ag = Y("argent")
    if ag is not None:
        cr, gc = p(g / ag), p(g)
        v = np.select([(cr < -3) & (gc > 0), (cr > 3) & (gc > 0)], [0.4, -0.3], default=0.0)
        S["Argent et cuivre"] = pd.Series(v, index=g.index).where(cr.notna())
    return pd.DataFrame(S), g


def _stats(s, fwd, n_horizon):
    df = pd.concat([s, fwd], axis=1, keys=["s", "r"]).dropna()
    if len(df) < 60:
        return None
    act = df[df["s"].abs() >= 0.25]
    hit = float((np.sign(act["s"]) == np.sign(act["r"])).mean() * 100) if len(act) >= 20 else None
    ic = float(df["s"].rank().corr(df["r"].rank())) if df["s"].std() > 0 else 0.0
    n_eff = max(3.0, len(df) / n_horizon)
    t = ic * math.sqrt(max(1.0, n_eff - 2)) / math.sqrt(max(1e-6, 1 - ic * ic))
    return {"n": len(df), "actifs": len(act), "hit": hit, "ic": ic, "t": t}


def _mult(st):
    # rétrécissement : rien sous |t| = 1, plein effet à |t| = 2 ; borné entre ×0,4 et ×1,6
    return 1 + clip(st["ic"] * 3, -0.6, 0.6) * clip(abs(st["t"]) - 1, 0, 1)


def _composite(S, mults=None):
    num = den = 0
    poids_th = {k: p_ for k, _, p_ in THEMES}
    for col in S:
        th, c = CONF_HIST.get(col, ("inter", 0.3))
        w = c * poids_th.get(th, 1) * ((mults or {}).get(col, 1.0))
        num = num + S[col].fillna(0) * w
        den = den + S[col].notna() * w
    return (num / den.replace(0, np.nan) * 50).dropna()


def _bilan(comp, fwd20, base_hausse):
    st = _stats(comp / 50, fwd20, 20)
    df = pd.concat([comp, fwd20], axis=1, keys=["c", "r"]).dropna()
    if not st or len(df) < 60:
        return None
    nets = df[df["c"].abs() >= 10]
    fav, dfv = df[df["c"] >= 10], df[df["c"] <= -10]
    return {"hit": float((np.sign(nets["c"]) == np.sign(nets["r"])).mean() * 100) if len(nets) >= 20 else None,
            "ic": st["ic"], "n": len(df), "moy_fav": float(fav["r"].mean()) if len(fav) >= 10 else None,
            "moy_def": float(dfv["r"].mean()) if len(dfv) >= 10 else None, "moy_tout": float(df["r"].mean()),
            "base_hausse": float((df["r"] > 0).mean() * 100) if base_hausse is None else base_hausse,
            "debut": df.index[0], "fin": df.index[-1]}


def valider(y, f):
    """Rejoue les analyses de marché sur tout l'historique disponible (jusqu'à 6 ans).
    1) Test à l'aveugle : les poids sont appris sur les premiers 60 % de la période, puis le verdict est jugé sur les 40 %
       suivants, qu'il n'a jamais vus. C'est le chiffre honnête.
    2) Poids en direct : appris sur toute la période (avec rétrécissement)."""
    S, g = signaux_historiques(y, f)
    if S is None or S.empty:
        return None
    fwd5, fwd20 = (g.shift(-5) / g - 1) * 100, (g.shift(-20) / g - 1) * 100
    res = {}
    for col in S:
        s5, s20 = _stats(S[col], fwd5, 5), _stats(S[col], fwd20, 20)
        if not s20:
            continue
        res[col] = {"hit5": s5["hit"] if s5 else None, "hit20": s20["hit"], "ic": s20["ic"], "t": s20["t"], "n": s20["n"],
                    "actifs": s20["actifs"], "mult": _mult(s20)}
    compo = _bilan(_composite(S, {k: v["mult"] for k, v in res.items()}), fwd20, None)
    # test à l'aveugle
    aveugle = None
    idx = S.dropna(how="all").index
    if len(idx) >= 500:
        coupe = idx[int(len(idx) * 0.6)]
        appr = S.index < coupe - pd.Timedelta(days=30)          # 20 séances de marge : aucune fuite du futur
        mults_appr = {}
        for col in S:
            st = _stats(S[col][appr], fwd20[appr], 20)
            if st:
                mults_appr[col] = _mult(st)
        test = S.index >= coupe
        r_test = fwd20[test]
        b_appris = _bilan(_composite(S[test], mults_appr), r_test, None)
        b_base = _bilan(_composite(S[test]), r_test, None)
        if b_appris:
            aveugle = {"appris": b_appris, "base": b_base, "coupe": coupe, "mults": mults_appr}
    return {"analyses": res, "composite": compo, "aveugle": aveugle, "serie": _composite(S)}


# ---------------------------------------------------------------------------
# MÉMOIRE : le verdict est enregistré à chaque mise à jour, puis jugé sur ce que l'or a fait ensuite
# ---------------------------------------------------------------------------

def libelle(score):
    if score >= 30:
        return "HAUSSIER", "up"
    if score >= 10:
        return "PLUTÔT HAUSSIER", "up"
    if score <= -30:
        return "BAISSIER", "down"
    if score <= -10:
        return "PLUTÔT BAISSIER", "down"
    return "NEUTRE", "flat"


def memoriser(hist, R, now):
    """Ajoute le verdict à l'historique (un point par heure au plus) et détecte une bascule nette de verdict."""
    if hist is None or not R:
        return
    pts = hist.setdefault("ana", [])
    t = now.isoformat(timespec="minutes")
    if not pts or (pd.Timestamp(t) - pd.Timestamp(pts[-1][0])).total_seconds() >= 55 * 60:
        pts.append([t, round(R["score"], 1), round(R["px"], 2) if R.get("px") else None])
    hist["ana"] = pts[-4000:]
    sc = R["score"]
    nouveau = libelle(sc)[0]
    stocke = hist.get("ana_verdict")
    R["bascule"] = None
    # hystérésis : on ne change de verdict que si le score est à 3 points au moins d'un seuil
    net = libelle(sc - 3)[0] == nouveau == libelle(sc + 3)[0]
    if stocke is None:
        hist["ana_verdict"] = {"label": nouveau, "t": t, "score": round(sc, 1)}
    elif nouveau != stocke["label"] and net:
        R["bascule"] = {"de": stocke["label"], "vers": nouveau, "score": sc, "depuis": stocke.get("t")}
        hist["ana_verdict"] = {"label": nouveau, "t": t, "score": round(sc, 1)}
    R["memoire"] = bilan_memoire(hist["ana"], now)


def bilan_memoire(pts, now, jours=5):
    if not pts:
        return None
    df = pd.DataFrame(pts, columns=["t", "s", "px"])
    df["t"] = pd.to_datetime(df["t"], utc=True, errors="coerce")
    df = df.dropna(subset=["t"]).sort_values("t")
    if df.empty:
        return None
    juges, ok = 0, 0
    ts, px = df["t"].to_numpy(), df["px"].to_numpy(dtype=float)
    for i in range(len(df)):
        if abs(df["s"].iat[i]) < 10 or not np.isfinite(px[i]):
            continue
        cible = ts[i] + np.timedelta64(jours, "D")
        j = np.searchsorted(ts, cible)
        if j >= len(df) or (ts[j] - cible) > np.timedelta64(2, "D") or not np.isfinite(px[j]):
            continue
        juges += 1
        ok += int(np.sign(df["s"].iat[i]) == np.sign(px[j] - px[i]))
    duree = (df["t"].iat[-1] - df["t"].iat[0]).total_seconds() / 86400
    return {"n": len(df), "jours": duree, "juges": juges, "ok": ok, "df": df.tail(24 * 60)}


def svg_memoire(df, w=760, h=200):
    if df is None or len(df) < 3:
        return ""
    t0, t1 = df["t"].iat[0].timestamp(), df["t"].iat[-1].timestamp()
    dt = (t1 - t0) or 1
    x = lambda t: 40 + (t.timestamp() - t0) / dt * (w - 80)
    hs = h * 0.42                       # bande du score (bas)
    y0 = h - 18 - hs / 2
    barres = "".join(f'<rect x="{x(t) - 1:.1f}" y="{min(y0, y0 - s / 100 * hs / 2):.1f}" width="2" height="{abs(s) / 100 * hs / 2:.1f}" '
                     f'fill="{"var(--up)" if s > 0 else "var(--down)"}"/>' for t, s in zip(df["t"], df["s"]))
    pxs = df.dropna(subset=["px"])
    ligne = ""
    if len(pxs) >= 2:
        lo, hi = float(pxs["px"].min()), float(pxs["px"].max())
        r = (hi - lo) or 1
        pts = " ".join(f"{x(t):.1f},{10 + (hi - v) / r * (h * 0.42):.1f}" for t, v in zip(pxs["t"], pxs["px"]))
        ligne = (f'<polyline points="{pts}" fill="none" stroke="var(--brass)" stroke-width="1.5"/>'
                 f'<text x="4" y="16" class="rf-ax">{fr(hi, 0)}</text><text x="4" y="{10 + h * 0.42:.0f}" class="rf-ax">{fr(lo, 0)}</text>')
    return (f'<svg class="rf-mem" viewBox="0 0 {w} {h}" role="img" aria-label="Verdict fondamental et prix de l\'or">'
            f'<line x1="40" x2="{w - 40}" y1="{y0:.1f}" y2="{y0:.1f}" stroke="#3a3f4a"/>{ligne}{barres}'
            f'<text x="4" y="{y0 + 4:.0f}" class="rf-ax">0</text>'
            f'<text x="40" y="{h - 2}" class="rf-ax">{df["t"].iat[0]:%d/%m}</text>'
            f'<text x="{w - 40}" y="{h - 2}" class="rf-ax" text-anchor="end">{df["t"].iat[-1]:%d/%m %H:%M}</text></svg>')


# ---------------------------------------------------------------------------
# LECTURE D'UN CHIFFRE QUI VIENT DE SORTIR (alerte téléphone)
# ---------------------------------------------------------------------------

def _nombre(txt):
    import re
    m = re.match(r"^\s*[<>]?\s*(-?\d+(?:[.,]\d+)?)\s*([KMBT%]?)", str(txt or ""))
    if not m:
        return None
    return float(m.group(1).replace(",", ".")) * {"K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}.get(m.group(2), 1)


def lecture_publication(e):
    """Pour une annonce publiée : (titre, message) avec la réaction attendue de l'or, ou None."""
    import re
    reel, prev = _nombre(e.get("reel")), _nombre(e.get("prevision"))
    if reel is None or prev is None:
        return None
    t = e.get("titre", "")
    if reel == prev:
        sens_or, lect = 0, "conforme aux attentes : réaction limitée, le marché revient à ses moteurs"
    else:
        au_dessus = reel > prev
        inverse = bool(re.search(r"Unemployment Rate|Claims", t, re.I))
        sens_or = (1 if au_dessus else -1) if inverse else (-1 if au_dessus else 1)
        if re.search(r"Federal Funds|Rate Decision|Interest Rate", t, re.I):
            quoi = "taux de la Fed plus " + ("haut" if au_dessus else "bas")
        elif re.search(r"CPI|PCE|PPI|Price|Inflation", t, re.I):
            quoi = "inflation plus " + ("forte" if au_dessus else "faible")
        elif inverse:
            quoi = "économie plus " + ("faible" if au_dessus else "solide")
        else:
            quoi = "économie plus " + ("solide" if au_dessus else "faible")
        lect = (f"{quoi} que prévu : " + ("dollar et taux en baisse, lecture favorable à l'or" if sens_or > 0 else
                                          "dollar et taux en hausse, lecture défavorable à l'or"))
    fleche = "▲" if sens_or > 0 else "▼" if sens_or < 0 else "="
    titre = f"{t} : {e.get('reel')} (prévu {e.get('prevision')}) {fleche} or"
    msg = (f"{t} publié à {e.get('reel')}, contre {e.get('prevision')} prévu (précédent {e.get('precedent') or 'n.d.'}). "
           f"Lecture : {lect}. Attention aux premières minutes : le premier mouvement est souvent repris. "
           f"Ce n'est pas un signal d'entrée, vérifie ton plan.")
    return titre, msg, sens_or


def analyser(y, f, a, cal, now, hist=None, sources=None):
    """Toutes les analyses et la synthèse. `a` : dictionnaire d'analyse du terminal (Fed, COT, ETF, régime…)."""
    px = der(y.get("or"))
    b_reel, _ = beta(y.get("or"), f.get("reel10"), "pb", 120)
    b_dxy, _ = beta(y.get("or"), y.get("dxy"), "pct", 120)
    ctx = {"px": px, "b_reel": b_reel, "b_dxy": b_dxy, "fw": a.get("fedwatch"), "surprise": a.get("surprise"),
           "devises": a.get("devises"), "barometre": a.get("barometre"), "liq": a.get("liquidite"), "adjudic": a.get("adjudic"),
           "cot": a.get("cot"), "gld": a.get("gld"), "structure": a.get("structure"), "vol": a.get("vol"),
           "regime_f": (a.get("fonda") or {}).get("regime"), "regime": a.get("regime"), "base": a.get("base")}
    ctx.update(sources or {})
    an, erreurs = [], []
    for fn in ANALYSES:
        try:
            r = fn(y, f, ctx)
            if r:
                an.append(r)
        except Exception as e:
            erreurs.append(f"{fn.__name__}: {str(e)[:60]}")
    V = None
    try:
        V = valider({**y, **((sources or {}).get("yahoo_long") or {})}, f)
    except Exception as e:
        erreurs.append(f"validation: {str(e)[:60]}")
    if V:       # poids appris : la confiance de chaque analyse testée est ajustée à son pouvoir prédictif mesuré
        for x in an:
            v = V["analyses"].get(x["titre"])
            if v:
                x["valid"], x["conf_base"] = v, x["conf"]
                x["conf"] = min(1.0, x["conf"] * v["mult"])
    themes = []
    for k, nom, w in THEMES:
        xs = [x for x in an if x["theme"] == k]
        if not xs:
            continue
        sc = sum(x["s"] * x["conf"] for x in xs) / max(0.5, sum(x["conf"] for x in xs)) * 50
        themes.append({"cle": k, "nom": nom, "poids": w, "score": sc, "n": len(xs),
                       "fav": sum(1 for x in xs if x["s"] > 0.15), "def": sum(1 for x in xs if x["s"] < -0.15)})
    tw = sum(t["poids"] for t in themes) or 1
    score = sum(t["score"] * t["poids"] for t in themes) / tw
    poids_tot = sum(x["conf"] for x in an) or 1
    accord = sum(x["conf"] for x in an if (x["s"] > 0.15 and score > 0) or (x["s"] < -0.15 and score < 0)) / poids_tot
    conviction = min(100.0, abs(score) * 1.2 * (0.5 + accord))
    if score >= 30:
        label, ton = "HAUSSIER", "up"
    elif score >= 10:
        label, ton = "PLUTÔT HAUSSIER", "up"
    elif score <= -30:
        label, ton = "BAISSIER", "down"
    elif score <= -10:
        label, ton = "PLUTÔT BAISSIER", "down"
    else:
        label, ton = "NEUTRE", "flat"
    sens = sensibilites(y, f, px)
    q = quadrant(an)
    contra = contradictions(y, f, an, score)
    pour = sorted([x for x in an if x["s"] * x["conf"] > 0.1], key=lambda x: -x["s"] * x["conf"])[:5]
    contre = sorted([x for x in an if x["s"] * x["conf"] < -0.1], key=lambda x: x["s"] * x["conf"])[:5]
    th_tri = sorted(themes, key=lambda t: -abs(t["score"] * t["poids"]))
    # texte de synthèse
    ph = [f"Lecture fondamentale <b>{label.lower()}</b> pour l'or ({fr(score, 0, True)} sur une échelle de −100 à +100), "
          f"conviction {conviction:.0f} %, à partir de {len(an)} analyses."]
    if th_tri:
        t0 = th_tri[0]
        ph.append(f"Le thème qui pèse le plus est <b>{t0['nom'].lower()}</b> ({fr(t0['score'], 0, True)}).")
    if pour:
        ph.append("Principaux soutiens : " + ", ".join(f"{x['titre'].lower()} ({esc(x['sous'])})" for x in pour[:3]) + ".")
    if contre:
        ph.append("Principales pressions : " + ", ".join(f"{x['titre'].lower()} ({esc(x['sous'])})" for x in contre[:3]) + ".")
    if q:
        ph.append(f"Régime macro : <b>{q['nom'].lower()}</b>.")
    cp = (V or {}).get("composite")
    if cp and cp.get("hit") is not None:
        av = (V or {}).get("aveugle") or {}
        if av.get("appris", {}).get("hit") is not None:
            ph.append(f"Testée à l'aveugle sur des séances qu'elle n'avait jamais vues, la partie marché de cette lecture a vu juste "
                      f"<b>{av['appris']['hit']:.0f} %</b> du temps à 20 séances (l'or a monté {av['appris']['base_hausse']:.0f} % du temps).")
        else:
            ph.append(f"Rejouée sur l'historique, la partie marché de cette lecture a vu juste <b>{cp['hit']:.0f} %</b> du temps à 20 séances "
                      f"(l'or a monté {cp['base_hausse']:.0f} % du temps sur la période) ; les poids sont ajustés en conséquence.")
    ph.append("Horizon : quelques jours à quelques semaines. Le décor, pas le point d'entrée : la technique décide du moment.")
    R = {"analyses": an, "themes": themes, "score": score, "label": label, "ton": ton, "conviction": conviction, "accord": accord,
            "sens": sens, "quadrant": q, "contra": contra, "pour": pour, "contre": contre, "synthese": " ".join(ph),
            "scenarios": scenarios(y, f, an, score, sens), "agenda": agenda_scenarios(cal, now), "now": now, "px": px,
            "erreurs": erreurs, "valid": V}
    try:
        memoriser(hist, R, now)
    except Exception as e:
        erreurs.append(f"mémoire: {str(e)[:60]}")
    return R


def resume_texte(R):
    """Version texte (sans HTML) pour le relevé envoyé à l'analyste IA."""
    if not R:
        return ""
    import re
    t = re.sub(r"<[^>]+>", "", R["synthese"])
    th = " · ".join(f"{x['nom']} {x['score']:+.0f}" for x in R["themes"])
    return f"{t} Thèmes : {th}."


# ---------------------------------------------------------------------------
# AFFICHAGE
# ---------------------------------------------------------------------------

def pastille(s):
    if s >= 1.0:
        return "rf-up2", "Soutien fort"
    if s >= 0.25:
        return "rf-up", "Soutien"
    if s <= -1.0:
        return "rf-dn2", "Pression forte"
    if s <= -0.25:
        return "rf-dn", "Pression"
    return "rf-nt", "Neutre"


def barre(score, w=100):
    """Barre centrée −100 / +100."""
    v = max(-100, min(100, score))
    cl = "up" if v > 0 else "down"
    g, l = (50, v / 2) if v >= 0 else (50 + v / 2, -v / 2)
    return f'<span class="rf-bar"><i class="{cl}" style="left:{g:.1f}%;width:{l:.1f}%"></i></span>'


def ligne_valid(x):
    v = x.get("valid")
    if not v:
        return ""
    h = f"juste {v['hit20']:.0f} % à 20 séances" if v.get("hit20") is not None else "trop peu de signaux nets"
    m = v["mult"]
    effet = ("poids renforcé" if m > 1.05 else "poids réduit" if m < 0.95 else "poids inchangé")
    cl = "up" if m > 1.05 else "down" if m < 0.95 else ""
    return (f'<div class="rf-vd" title="Formule rejouée chaque jour sur l\'historique et comparée à ce que l\'or a fait ensuite">'
            f'<span>Testé sur l\'historique : {h} · corrélation {fr(v["ic"], 2, True)}</span><b class="{cl}">{effet} ×{fr(m, 2)}</b></div>')


def carte_analyse(x):
    cl, lib = pastille(x["s"])
    pts = round(x["conf"] * 4)
    conf = "".join(f'<i class="{"on" if i < pts else ""}"></i>' for i in range(4))
    ch = "".join(f'<div><dt>{esc(k)}</dt><dd>{v}</dd></div>' for k, v in x["chiffres"][:4])
    d = x.get("date")
    dtxt = ""
    try:
        if d is not None:
            dtxt = f"donnée du {pd.Timestamp(d):%d/%m/%Y}"
    except Exception:
        dtxt = ""
    return (f'<article class="rf-a {cl}"><header><h4>{esc(x["titre"])}</h4><span class="rf-p">{lib}</span></header>'
            f'<div class="rf-v"><div><b>{x["tete"]}</b><small>{x["sous"]}</small></div>{spark(x["serie"], 120, 30) if x.get("serie") is not None else ""}</div>'
            f'{f"<dl>{ch}</dl>" if ch else ""}<p>{x["texte"]}</p>'
            f'{ligne_valid(x)}<footer><span>{dtxt}</span><span class="rf-cf" title="Confiance dans ce signal">fiabilité {conf}</span></footer></article>')


def carte_confiance(R):
    """Carte honnête en haut de l'analyse : le verdict a-t-il un avantage réel en ce moment, mesuré à l'aveugle ?
    Pas de promesse : elle dit aussi, et surtout, quand il n'y a pas d'avantage."""
    sc = R["score"]
    net = abs(sc) >= 10
    V = R.get("valid") or {}
    av = V.get("aveugle") or {}
    a_ = av.get("appris") or {}
    cp = V.get("composite") or {}
    # chiffre honnête : le test à l'aveugle ; à défaut, le rejeu complet (marqué comme moins fiable)
    source = a_ if a_.get("hit") is not None else cp
    hit, base = source.get("hit"), source.get("base_hausse")
    aveugle = a_.get("hit") is not None
    edge = (hit - base) if (hit is not None and base is not None) else None
    # attente de l'or selon le sens du verdict actuel
    attendu = source.get("moy_fav") if sc > 0 else source.get("moy_def") if sc < 0 else None

    if not net:
        niveau, coul, phrase = ("À L'ÉCART", "flat",
            "Le verdict est neutre : le fondamental ne penche ni d'un côté ni de l'autre. "
            "Pas de trade à prendre sur cette base — attends un signal net ou joue uniquement la technique.")
    elif edge is None:
        niveau, coul, phrase = ("À CONSTRUIRE", "flat",
            "Pas encore assez d'historique testé pour mesurer un avantage. Prudence : traite ce verdict comme une opinion, pas une statistique.")
    elif edge >= 5:
        niveau, coul = "AVANTAGE RÉEL", "up"
        phrase = (f"Testé à l'aveugle, le verdict a vu juste {hit:.0f} % du temps quand il était net, contre {base:.0f} % "
                  f"au hasard : c'est un vrai avantage. Il reste modeste — ça aide à choisir tes trades, ça ne les gagne pas à ta place.")
    elif edge >= 1.5:
        niveau, coul = "AVANTAGE FAIBLE", "flat"
        phrase = (f"Le verdict fait un peu mieux que le hasard ({hit:.0f} % contre {base:.0f} %). "
                  f"Un léger coup de pouce, rien de plus : ne surcharge pas tes positions sur cette base.")
    else:
        niveau, coul = "PAS D'AVANTAGE", "down"
        phrase = (f"À l'aveugle, le verdict ne fait pas mieux que de dire « l'or monte » au hasard ({hit:.0f} % contre {base:.0f} %). "
                  f"Sur cet historique, il ne te donne aucun bord : ne risque pas d'argent uniquement là-dessus.")

    kp = []
    if hit is not None:
        kp.append(("Juste à 20 séances", f"{hit:.0f} %", "test à l'aveugle" if aveugle else "rejeu complet (optimiste)"))
    if base is not None:
        kp.append(("Au hasard", f"{base:.0f} %", "l'or monte si souvent"))
    if edge is not None:
        kp.append(("Avantage", fr(edge, 0, True, " pts"), "mieux que le hasard"))
    if net and attendu is not None:
        sens_mot = "quand il est haussier" if sc > 0 else "quand il est baissier"
        kp.append(("Or à 20 séances", fr(attendu, 1, True, " %"), f"en moyenne {sens_mot}"))
    kph = "".join(f'<div><span class="k">{k}</span><b>{v}</b><small>{esc(s)}</small></div>' for k, v, s in kp)
    return (f'<div class="rf-conf rf-conf-{coul}"><div class="rf-conf-t"><span class="k">Peux-tu te fier au verdict en ce moment ?</span>'
            f'<b>{niveau}</b></div><div class="rf-conf-kp">{kph}</div><p>{phrase}</p>'
            f'<p class="rf-n">Mesuré sur l\'historique, pas une prédiction. Un avantage statistique ne garantit aucun trade : '
            f'il incline les probabilités, et seulement sur beaucoup de trades.</p></div>')


def phrases(texte):
    """Le verdict en phrases courtes : la première en tête, les suivantes en liste, plus lisible qu'un bloc."""
    import re
    morceaux = [m.strip() for m in re.split(r"(?<=[.!?])\s+(?=[A-ZÉÈÀÂÎÔÛ<])", texte or "") if m.strip()]
    if len(morceaux) <= 1:
        return f"<p>{texte}</p>"
    return f'<p class="rf-tete">{morceaux[0]}</p><ul class="rf-phr">' + "".join(f"<li>{m}</li>" for m in morceaux[1:]) + "</ul>"


def bloc(R):
    if not R or not R.get("analyses"):
        return ('<section><h2>Analyse fondamentale</h2><p class="pourquoi">Pas assez de données pour l\'instant : '
                'l\'analyse se remplira à la prochaine mise à jour.</p></section>')
    an = R["analyses"]
    sc = R["score"]
    pos = 50 + max(-100, min(100, sc)) / 2
    # en-tête et verdict
    tete = (f'<header class="mc-tete"><span class="fc">ANA</span><div><h2>Analyse fondamentale</h2>'
            f'<p>{len(an)} analyses calculées automatiquement à chaque mise à jour, sur {sum(1 for _ in R["themes"])} thèmes : Fed, inflation, '
            f'croissance, dollar, risque, liquidité, flux, intermarché. Chaque signal est chiffré, daté et pondéré par sa fiabilité.</p></div></header>')
    jauge = (f'<div class="rf-jg"><div class="rf-jg-b"><i style="left:{pos:.1f}%"></i></div>'
             f'<div class="rf-jg-l"><span>−100 baissier</span><span>0</span><span>haussier +100</span></div></div>')
    q = R.get("quadrant")
    qh = (f'<div class="rf-q"><span class="k">Régime macro</span><b>{esc(q["nom"])}</b><small>{esc(q["texte"])}</small></div>' if q else "")
    hero = (f'<div class="rf-hero rf-{R["ton"]}"><div class="rf-verd"><span class="k">Verdict fondamental pour l\'or</span>'
            f'<b>{R["label"]}</b><em>{fr(sc, 0, True)}</em>{jauge}'
            f'<div class="rf-mini"><span>Conviction <b>{R["conviction"]:.0f} %</b></span><span>Cohérence <b>{R["accord"] * 100:.0f} %</b></span>'
            f'<span>Horizon <b>jours à semaines</b></span></div></div>'
            f'<div class="rf-syn">{phrases(R["synthese"])}{qh}</div></div>')
    # thèmes
    th = "".join(
        f'<button type="button" class="rf-th" onclick="var e=document.getElementById(\'rf-{t["cle"]}\');if(e)e.scrollIntoView({{behavior:\'smooth\',block:\'start\'}})">'
        f'<span class="k">{esc(t["nom"])}</span><b class="{"up" if t["score"] > 5 else "down" if t["score"] < -5 else ""}">{fr(t["score"], 0, True)}</b>'
        f'{barre(t["score"])}<small>{t["fav"]} pour · {t["def"]} contre · {t["n"]} analyses</small></button>' for t in R["themes"])
    # pour / contre
    li = lambda xs: "".join(f'<li><b>{esc(x["titre"])}</b> <span>{x["sous"]}</span></li>' for x in xs) or "<li>Aucun signal net.</li>"
    pc_ = (f'<div class="rf-2"><section class="rf-box rf-pour"><h3>Ce qui soutient l\'or</h3><ul>{li(R["pour"])}</ul></section>'
           f'<section class="rf-box rf-contre"><h3>Ce qui pèse sur l\'or</h3><ul>{li(R["contre"])}</ul></section></div>')
    # contradictions
    ct = ("".join(f"<li>{c}</li>" for c in R["contra"]) if R["contra"] else
          "<li>Pas de contradiction majeure : les signaux vont dans le même sens ou restent faibles.</li>")
    ct = f'<section class="rf-box"><h3>Contradictions et points d\'attention</h3><ul class="rf-ul">{ct}</ul></section>'
    # scénarios
    scn = "".join(f'<div class="rf-sc rf-{s["ton"]}"><span class="k">{esc(s["nom"])}</span><p><b>Si</b> {esc(s["si"])}</p>'
                  f'<p>{esc(s["effet"])}</p><small>{esc(s["declencheurs"])}</small></div>' for s in R["scenarios"])
    scn = f'<section class="rf-box"><h3>Scénarios et seuils de bascule</h3><div class="rf-scs">{scn}</div></section>'
    # sensibilités
    lignes = ""
    for s in R["sens"]:
        cor = s["corr"] or 0
        fi = "forte" if abs(cor) >= 0.5 else "moyenne" if abs(cor) >= 0.3 else "faible"
        cls = "mc-pos" if s["pct"] > 0 else "mc-neg"
        lignes += (f'<tr><td>{esc(s["nom"])}</td><td>{esc(s["choc"])}</td><td class="{cls}">{fr(s["pct"], 2, True, " %")}</td>'
                   f'<td class="{cls}">{fr(s["usd"], 0, True, " $") if s["usd"] is not None else "—"}</td>'
                   f'<td>{fr(s["corr"], 2)}</td><td>{fr(s["pct_1a"], 2, True, " %") if s["pct_1a"] is not None else "—"}</td><td>{fi}</td></tr>')
    sens = (f'<section class="rf-box"><h3>Sensibilités de l\'or en ce moment</h3><p class="rf-n">Effet moyen d\'un mouvement de chaque moteur sur '
            f'l\'or, mesuré sur les 60 dernières séances (et sur un an pour comparer). Une corrélation faible veut dire que la relation est peu fiable.</p>'
            f'<div class="mc-tab-w"><table class="mc-tab"><thead><tr><th>Moteur</th><th>Choc</th><th>Or (60 j)</th><th>En $</th><th>Corrélation</th>'
            f'<th>Or (1 an)</th><th>Fiabilité</th></tr></thead><tbody>{lignes}</tbody></table></div></section>') if lignes else ""
    # agenda
    ag = ""
    if R["agenda"]:
        jr = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
        lignes_ag = []
        for e in R["agenda"]:
            det = f'<br><small>prévu {esc(e["prev"])} · précédent {esc(e["precedent"])}</small>' if e.get("prev") else ""
            pub = f'<br><small>publié : <b>{esc(e["reel"])}</b></small>' if e.get("reel") else ""
            lignes_ag.append(f'<tr><td>{jr[e["date"].weekday()]} {e["date"]:%d/%m %H:%M}</td><td><b>{esc(e["titre"])}</b>{det}{pub}</td>'
                             f'<td class="mc-neg">{esc(e["haut"])}</td><td class="mc-pos">{esc(e["bas"])}</td></tr>')
        ag = "".join(lignes_ag)
        ag = (f'<section class="rf-box"><h3>Annonces à fort impact des 7 prochains jours</h3><div class="mc-tab-w"><table class="mc-tab rf-ag">'
              f'<thead><tr><th>Quand (Paris)</th><th>Annonce</th><th>Chiffre au-dessus de la prévision</th><th>Chiffre en dessous</th></tr></thead>'
              f'<tbody>{ag}</tbody></table></div></section>')
    # apprentissage
    appr = ""
    V = R.get("valid")
    if V and V.get("analyses"):
        cp = V.get("composite") or {}
        lig = ""
        for titre, v in sorted(V["analyses"].items(), key=lambda kv: -kv[1]["ic"]):
            m = v["mult"]
            cl = "mc-pos" if m > 1.05 else "mc-neg" if m < 0.95 else ""
            lig += (f'<tr><td>{esc(titre)}</td><td>{fr(v["hit5"], 0, unite=" %") if v.get("hit5") is not None else "—"}</td>'
                    f'<td>{fr(v["hit20"], 0, unite=" %") if v.get("hit20") is not None else "—"}</td><td>{fr(v["ic"], 2, True)}</td>'
                    f'<td>{v["actifs"]}</td><td class="{cl}">×{fr(m, 2)}</td></tr>')
        intro = ""
        if cp:
            intro = (f'<div class="rf-kp"><div><span class="k">Verdict rejoué juste</span><b>{fr(cp.get("hit"), 0, unite=" %") if cp.get("hit") is not None else "—"}</b>'
                     f'<small>à 20 séances, quand il était net</small></div>'
                     f'<div><span class="k">L\'or a monté</span><b>{fr(cp.get("base_hausse"), 0, unite=" %")}</b><small>du temps sur la période (référence)</small></div>'
                     f'<div><span class="k">Or 20 j quand favorable</span><b>{fr(cp.get("moy_fav"), 1, True, " %") if cp.get("moy_fav") is not None else "—"}</b>'
                     f'<small>en moyenne</small></div><div><span class="k">Or 20 j quand défavorable</span>'
                     f'<b>{fr(cp.get("moy_def"), 1, True, " %") if cp.get("moy_def") is not None else "—"}</b><small>en moyenne (tout : {fr(cp.get("moy_tout"), 1, True, " %")})</small></div></div>'
                     f'<p class="rf-n">Sur toute la période, du {cp["debut"]:%d/%m/%Y} au {cp["fin"]:%d/%m/%Y} ({cp["n"]} séances), avec les poids appris sur cette même '
                     f'période : ces chiffres sont flatteurs par construction. Le test à l\'aveugle ci-dessous est le chiffre honnête.</p>')
        av = V.get("aveugle")
        if av:
            a_, b_ = av["appris"], av["base"] or {}
            gain = (a_["hit"] - a_["base_hausse"]) if a_.get("hit") is not None else None
            verdict_av = ("fait mieux que la référence" if (gain or 0) >= 3 else "ne fait pas mieux que la référence" if gain is not None and gain < 1
                          else "fait à peine mieux que la référence")
            intro += (f'<div class="rf-av"><b>Test à l\'aveugle</b> : poids appris jusqu\'au {av["coupe"]:%d/%m/%Y}, verdict jugé ensuite sur '
                      f'{a_["n"]} séances qu\'il n\'avait jamais vues. Il a vu juste <b>{fr(a_.get("hit"), 0, unite=" %")}</b> du temps à 20 séances '
                      f'(référence : l\'or a monté {fr(a_["base_hausse"], 0)} % du temps ; sans poids appris : {fr(b_.get("hit"), 0, unite=" %")}). '
                      f'Or à 20 séances quand favorable <b>{fr(a_.get("moy_fav"), 1, True, " %")}</b>, quand défavorable '
                      f'<b>{fr(a_.get("moy_def"), 1, True, " %")}</b>. Verdict : il {verdict_av}.</div>')
        appr = (f'<section class="rf-box"><h3>Ce que l\'historique apprend au terminal</h3>{intro}'
                f'<p class="rf-n">Chaque analyse de marché est rejouée séance par séance sur tout l\'historique disponible (jusqu\'à 6 ans) avec la même formule, puis comparée à ce que '
                f'l\'or a fait 5 et 20 séances plus tard. Son poids dans le verdict est ajusté selon son pouvoir prédictif mesuré (×0,4 à ×1,6). '
                f'Les données macro mensuelles, le positionnement et l\'actualité ne sont pas rejoués (dates de publication incertaines).</p>'
                f'<div class="mc-tab-w"><table class="mc-tab"><thead><tr><th>Analyse</th><th>Juste à 5 j</th><th>Juste à 20 j</th>'
                f'<th>Corrélation 20 j</th><th>Signaux nets</th><th>Poids appliqué</th></tr></thead><tbody>{lig}</tbody></table></div></section>')
    mem = ""
    M = R.get("memoire")
    if M:
        if M["juges"] >= 20:
            tr = (f'Sur <b>{M["juges"]}</b> verdicts nets déjà jugés, <b>{M["ok"] / M["juges"] * 100:.0f} %</b> ont vu juste sur la direction '
                  f'de l\'or 5 jours plus tard.')
        else:
            tr = (f'Mémoire en cours de constitution : {M["n"]} relevés sur {M["jours"]:.0f} jour{"s" if M["jours"] >= 2 else ""}. '
                  f'Le bilan s\'affichera après une vingtaine de verdicts nets jugés à 5 jours ({M["juges"]} pour l\'instant).')
        bs = R.get("bascule")
        bs_txt = (f'<p class="rf-bs">Bascule : <b>{esc(bs["de"])} → {esc(bs["vers"])}</b> ({fr(bs["score"], 0, True)}). '
                  f'Une alerte part sur le téléphone.</p>' if bs else "")
        mem = (f'<section class="rf-box"><h3>Mémoire du verdict</h3><p class="rf-n">Le verdict est enregistré à chaque mise à jour '
               f'(un point par heure) puis jugé sur ce que l\'or a fait ensuite. Barres : score fondamental ; ligne dorée : prix de l\'or.</p>'
               f'{svg_memoire(M.get("df"))}<p>{tr}</p>{bs_txt}</section>')
    # analyses par thème
    corps = ""
    for t in R["themes"]:
        xs = sorted([x for x in an if x["theme"] == t["cle"]], key=lambda x: -abs(x["s"] * x["conf"]))
        corps += (f'<div class="rf-sec" id="rf-{t["cle"]}"><h3><span>{esc(t["nom"])}</span>'
                  f'<b class="{"up" if t["score"] > 5 else "down" if t["score"] < -5 else ""}">{fr(t["score"], 0, True)}</b>{barre(t["score"])}</h3>'
                  f'<div class="rf-g">{"".join(carte_analyse(x) for x in xs)}</div></div>')
    pied = (f'<p class="mc-src">Calcul automatique à {R["now"]:%H:%M} (heure de Paris), refait à chaque mise à jour du terminal. Sources : '
            f'FRED (Fed de Saint-Louis), Yahoo Finance, CFTC, SPDR, CME, Trésor américain, ForexFactory, presse. Signal de −2 à +2 par analyse, '
            f'pondéré par sa fiabilité ; score de thème de −100 à +100. C\'est une lecture du contexte, pas un conseil d\'investissement.</p>')
    import volets
    return (f'<div class="mc rf">{tete}' + volets.volets("ana", [
        ("Synthèse", f'{hero}{carte_confiance(R)}<div class="rf-ths">{th}</div>{pc_}{ct}'),
        ("Scénarios et sensibilités", f'{scn}<div class="rf-2">{sens}{ag}</div>'),
        (f'Les {len(an)} analyses', corps),
        ("Fiabilité et historique", f'{appr}{mem}'),
    ]) + f'{pied}</div>')


CSS = """
.rf-tete{font-size:15px;margin:0 0 8px}
.rf-phr{margin:0 0 6px;padding-left:18px;font-size:13.5px;line-height:1.55;color:var(--steel)}
.rf-phr li{margin:2px 0}
.rf .k{font:600 10px var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--mute)}
.rf-conf{margin:0 0 14px;padding:14px 16px;border:1px solid var(--line);border-radius:10px;background:var(--panel);border-left:3px solid var(--steel)}
.rf-conf-up{border-left-color:var(--up)} .rf-conf-down{border-left-color:var(--down)} .rf-conf-flat{border-left-color:var(--amber)}
.rf-conf-t{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin-bottom:10px}
.rf-conf-t>b{font:700 20px var(--titre);letter-spacing:.05em}
.rf-conf-up .rf-conf-t>b{color:var(--up)} .rf-conf-down .rf-conf-t>b{color:var(--down)} .rf-conf-flat .rf-conf-t>b{color:var(--amber)}
.rf-conf-kp{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;margin-bottom:10px}
.rf-conf-kp div{background:#0b0c10;border:1px solid var(--line);border-radius:8px;padding:8px 10px;display:flex;flex-direction:column;gap:1px;min-width:0}
.rf-conf-kp b{font:700 19px var(--mono)} .rf-conf-kp small{font-size:11px;color:var(--mute)}
.rf-conf p{margin:6px 0 0;font-size:14px;line-height:1.5} .rf-conf .rf-n{font-size:12px;color:var(--mute)}
.rf-hero{display:grid;grid-template-columns:minmax(260px,330px) minmax(0,1fr);gap:14px;margin:0 0 12px;padding:14px;border:1px solid var(--line);
  border-left:3px solid var(--steel);background:linear-gradient(180deg,#0d0f13,#090a0d)}
.rf-hero.rf-up{border-left-color:var(--up)} .rf-hero.rf-down{border-left-color:var(--down)}
.rf-verd{display:flex;flex-direction:column;gap:4px}
.rf-verd>b{font:700 26px var(--titre);letter-spacing:.06em}
.rf-up .rf-verd>b,.rf-up .rf-verd>em{color:var(--up)} .rf-down .rf-verd>b,.rf-down .rf-verd>em{color:var(--down)}
.rf-verd>em{font:700 34px var(--mono);font-style:normal;color:var(--steel);line-height:1}
.rf-jg{margin:6px 0 2px}
.rf-jg-b{position:relative;height:8px;border-radius:4px;background:linear-gradient(90deg,var(--down),#2a2e36 45%,#2a2e36 55%,var(--up))}
.rf-jg-b i{position:absolute;top:-4px;width:3px;height:16px;margin-left:-1px;background:var(--ink);box-shadow:0 0 0 2px #000}
.rf-jg-l{display:flex;justify-content:space-between;font:500 9.5px var(--mono);color:var(--mute);margin-top:3px}
.rf-mini{display:flex;flex-wrap:wrap;gap:4px 12px;font:500 11px var(--mono);color:var(--mute)} .rf-mini b{color:var(--ink)}
.rf-syn p{margin:0 0 10px;font-size:14px;line-height:1.6;color:var(--ink)}
.rf-q{border-top:1px solid var(--line);padding-top:8px;display:flex;flex-direction:column;gap:2px}
.rf-q b{font:700 15px var(--titre);letter-spacing:.04em;color:var(--brass)} .rf-q small{font-size:12.5px;color:var(--steel);line-height:1.5}
.rf-ths{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px;margin:0 0 12px}
.rf-th{display:flex;flex-direction:column;gap:3px;text-align:left;padding:8px 9px;border:1px solid var(--line);background:#0b0d11;color:var(--ink);cursor:pointer;min-width:0}
.rf-th:hover{border-color:var(--brass)}
.rf-th b{font:700 18px var(--mono)} .rf-th small{font:500 9.5px var(--mono);color:var(--mute);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.rf-th .k{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.rf b.up{color:var(--up)} .rf b.down{color:var(--down)}
.rf-bar{position:relative;display:block;height:5px;background:#1a1d24;border-radius:3px;overflow:hidden}
.rf-bar::after{content:"";position:absolute;left:50%;top:0;bottom:0;width:1px;background:#4a4f5a}
.rf-bar i{position:absolute;top:0;bottom:0} .rf-bar i.up{background:var(--up)} .rf-bar i.down{background:var(--down)}
.rf-2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:0 0 12px}
.rf-2>.rf-box{margin:0}
.rf-box{border:1px solid var(--line);background:#0b0d11;padding:12px 14px;margin:0 0 12px;min-width:0}
.rf-box h3,.rf-sec h3{font:700 12px var(--titre);letter-spacing:.14em;text-transform:uppercase;color:var(--brass);margin:0 0 8px}
.rf-box ul{list-style:none;margin:0;padding:0} .rf-box li{padding:6px 0;border-bottom:1px solid var(--band2);font-size:13.5px;line-height:1.5}
.rf-box li:last-child{border-bottom:0} .rf-box li span{color:var(--steel);font:500 12px var(--mono)}
.rf-pour{border-top:2px solid var(--up)} .rf-contre{border-top:2px solid var(--down)}
.rf-n{font-size:12.5px;color:var(--mute);margin:0 0 8px}
.rf-scs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.rf-sc{border:1px solid var(--line);border-top:2px solid var(--steel);padding:9px 10px;background:#0d0f13}
.rf-sc.rf-up{border-top-color:var(--up)} .rf-sc.rf-down{border-top-color:var(--down)}
.rf-sc p{margin:4px 0;font-size:13px;line-height:1.45} .rf-sc small{font-size:12px;color:var(--steel);line-height:1.45;display:block}
.rf-sec{margin:22px 0 0}
.rf-sec h3{display:grid;grid-template-columns:max-content max-content minmax(80px,200px);justify-content:start;align-items:center;gap:14px;border-bottom:1px solid var(--line);padding-bottom:6px}
.rf-sec h3 b{font:700 15px var(--mono);letter-spacing:0}
.rf-g{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:10px;margin-top:10px}
.rf-a{display:flex;flex-direction:column;gap:7px;border:1px solid var(--line);border-left:3px solid #3a3f4a;background:#0b0d11;padding:10px 12px;min-width:0}
.rf-a.rf-up,.rf-a.rf-up2{border-left-color:var(--up)} .rf-a.rf-dn,.rf-a.rf-dn2{border-left-color:var(--down)}
.rf-a header{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.rf-a h4{margin:0;font:700 13px var(--titre);letter-spacing:.04em;color:var(--ink)}
.rf-p{font:700 9.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;padding:2px 6px;border:1px solid #3a3f4a;color:var(--steel);white-space:nowrap}
.rf-up .rf-p{color:var(--up);border-color:var(--up)} .rf-up2 .rf-p{color:#06120b;background:var(--up);border-color:var(--up)}
.rf-dn .rf-p{color:var(--down);border-color:var(--down)} .rf-dn2 .rf-p{color:#1a0507;background:var(--down);border-color:var(--down)}
.rf-v{display:flex;justify-content:space-between;align-items:center;gap:8px}
.rf-v b{display:block;font:700 19px var(--mono)} .rf-v small{font:500 11px var(--mono);color:var(--steel)}
.rf-v .mc-spk{width:120px;height:30px;flex:0 0 auto}
.rf-a dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(90px,1fr));gap:4px 10px;margin:0}
.rf-a dl div{min-width:0} .rf-a dt{font:500 9.5px var(--mono);color:var(--mute);text-transform:uppercase;letter-spacing:.05em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.rf-a dd{margin:0;font:600 12.5px var(--mono);color:var(--ink)}
.rf-a p{margin:0;font-size:13px;line-height:1.55;color:#cfd3da}
.rf-a footer{display:flex;justify-content:space-between;gap:8px;margin-top:auto;font:500 10px var(--mono);color:var(--mute)}
.rf-ag th,.rf-ag td{text-align:left!important;vertical-align:top}
.rf-vd{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;padding:5px 8px;background:#0e1117;border:1px dashed #2a2e36;font:500 10.5px var(--mono);color:var(--steel)}
.rf-vd b{font-weight:700;color:var(--steel)} .rf-vd b.up{color:var(--up)} .rf-vd b.down{color:var(--down)}
.rf-kp{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin:0 0 10px}
.rf-kp>div{border:1px solid var(--line);padding:8px 10px;background:#0d0f13;display:flex;flex-direction:column;gap:2px}
.rf-kp b{font:700 20px var(--mono)} .rf-kp small{font:500 10.5px var(--mono);color:var(--mute)}
.rf-mem{width:100%;height:auto;display:block;margin:4px 0 8px} .rf-ax{font:500 10px var(--mono);fill:var(--mute)}
.rf-bs{color:var(--brass)}
.rf-av{margin:0 0 10px;padding:9px 12px;border:1px solid var(--brass);background:#12100a;font-size:13px;line-height:1.55}
@media (max-width:900px){.rf-kp{grid-template-columns:repeat(2,minmax(0,1fr))}}
.rf-cf i{display:inline-block;width:6px;height:6px;margin-left:2px;border-radius:50%;background:#2a2e36} .rf-cf i.on{background:var(--brass)}
@media (max-width:900px){.rf-hero,.rf-2,.rf-scs{grid-template-columns:minmax(0,1fr)}.rf-ths{grid-template-columns:repeat(2,minmax(0,1fr))}
  .rf-g{grid-template-columns:minmax(0,1fr)}.rf-sec h3{grid-template-columns:1fr auto}.rf-sec h3 .rf-bar{grid-column:1/-1}.rf-sec h3{justify-content:stretch}}
"""
