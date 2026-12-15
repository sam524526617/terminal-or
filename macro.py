# -*- coding: utf-8 -*-
"""
RUBRIQUES MACROÉCONOMIQUES
==========================

Une page par thème, affichée seule quand on la choisit dans la barre latérale :
  - Taux d'intérêt : Fed, BCE, courbe des taux américaine, taux réels, pentes, prime de terme, taux européens.
  - Inflation : CPI, CPI hors énergie et alimentation, PCE, inflation de la zone euro, inflation anticipée.
  - Croissance et emploi : PIB, chômage, créations d'emplois, inscriptions au chômage, production, ventes, confiance.
  - Dollar et devises : dollar index, dollar large de la Fed, euro, yen, yuan, roupie.
  - Risque et conditions financières : VIX, MOVE, écarts de crédit, conditions financières de la Fed de Chicago.
  - Liquidité : bilan de la Fed, compte du Trésor, reverse repo, liquidité nette.
Chaque page : un bandeau de chiffres clés, des graphiques, et une lecture en clair (ce que ça veut dire, y compris
pour l'or). Les données viennent de la FRED (Fed de Saint-Louis) et de Yahoo Finance, déjà chargées par le terminal.
"""

import html
import math

import pandas as pd

MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def esc(x):
    return html.escape(str(x), quote=True)


def fr(x, d=2, signe=False, unite=""):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "—"
    s = f"{x:+,.{d}f}" if signe else f"{x:,.{d}f}"
    return s.replace(",", " ").replace(".", ",").replace("-", "−") + unite


def propre(s):
    if s is None:
        return None
    try:
        s = pd.to_numeric(s, errors="coerce").dropna()
    except Exception:
        return None
    if not len(s):
        return None
    s.index = pd.to_datetime(s.index)
    if getattr(s.index, "tz", None) is not None:
        s.index = s.index.tz_localize(None)
    return s.sort_index()


def der(s):
    s = propre(s)
    return float(s.iloc[-1]) if s is not None else None


def date_der(s):
    s = propre(s)
    return s.index[-1] if s is not None else None


def ecart(s, jours):
    """Variation de la dernière valeur par rapport à la valeur d'il y a `jours` jours calendaires."""
    s = propre(s)
    if s is None or len(s) < 2:
        return None
    ref = s[s.index <= s.index[-1] - pd.Timedelta(days=jours)]
    return float(s.iloc[-1] - ref.iloc[-1]) if len(ref) else None


def pct(s, jours):
    s = propre(s)
    if s is None or len(s) < 2:
        return None
    ref = s[s.index <= s.index[-1] - pd.Timedelta(days=jours)]
    return float((s.iloc[-1] / ref.iloc[-1] - 1) * 100) if len(ref) and ref.iloc[-1] else None


def glissement(s):
    """Glissement annuel (%) d'une série mensuelle en niveau (indice des prix, production…)."""
    s = propre(s)
    if s is None or len(s) < 14:
        return None
    s = s.resample("MS").last().dropna()
    return (s / s.shift(12) - 1).dropna() * 100


def depuis(s, ans):
    s = propre(s)
    if s is None:
        return None
    return s[s.index >= s.index[-1] - pd.Timedelta(days=int(365 * ans))]


# ---------------------------------------------------------------------------
# GRAPHIQUES SVG
# ---------------------------------------------------------------------------

COUL = ["#7ea6d6", "#d6be78", "#2fd27d", "#ff7a7f", "#b48ef0", "#9b9ba3"]


def _graduations(lo, hi, n=5):
    if hi <= lo:
        hi = lo + 1
    brut = (hi - lo) / n
    p = 10 ** math.floor(math.log10(brut))
    pas = min((m * p for m in (1, 2, 2.5, 5, 10) if m * p >= brut), default=10 * p)
    debut = math.floor(lo / pas) * pas
    g, v = [], debut
    while v <= hi + pas * 1e-6:
        g.append(round(v, 10))
        v += pas
    return g, pas


def svg_lignes(series, w=760, h=300, dec=2, unite="", zero=False, titre=""):
    """series : [(libellé, pd.Series), …]. Échelle commune, axe à droite, dernière valeur étiquetée."""
    ss = [(l, propre(s)) for l, s in series]
    ss = [(l, s) for l, s in ss if s is not None and len(s) > 1]
    if not ss:
        return '<p class="mc-vide">Données indisponibles.</p>'
    t0 = min(s.index[0] for _, s in ss)
    t1 = max(s.index[-1] for _, s in ss)
    lo = min(float(s.min()) for _, s in ss)
    hi = max(float(s.max()) for _, s in ss)
    if zero:
        lo, hi = min(lo, 0.0), max(hi, 0.0)
    m = (hi - lo) * 0.08 or 0.5
    lo, hi = lo - m, hi + m
    grad, pas = _graduations(lo, hi)
    lo, hi = min(lo, grad[0]), max(hi, grad[-1])
    x0, x1, y0, y1 = 8, w - 78, 14, h - 34
    duree = (t1 - t0).total_seconds() or 1
    X = lambda t: x0 + (t - t0).total_seconds() / duree * (x1 - x0)
    Y = lambda v: y1 - (v - lo) / (hi - lo) * (y1 - y0)
    d_ax = max(0, -int(math.floor(math.log10(pas)))) if pas < 1 else 0
    o = [f'<svg class="mc-svg" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(titre or ", ".join(l for l, _ in ss))}">']
    for v in grad:
        o.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="mc-g{" mc-z" if zero and abs(v) < 1e-9 else ""}"/>'
                 f'<text x="{x1 + 8}" y="{Y(v) + 4:.1f}" class="mc-ax">{fr(v, d_ax)}</text>')
    # repères de dates : début de chaque trimestre (ou de chaque année si la période est longue)
    annees = duree / 86400 / 365
    mois_pas = 12 if annees > 6 else (6 if annees > 3 else (3 if annees > 1.2 else 1))
    t = pd.Timestamp(t0.year, t0.month, 1)
    while t <= t1:
        if t >= t0 and (t.month - 1) % mois_pas == 0:
            lab = str(t.year) if mois_pas == 12 or t.month == 1 else MOIS[t.month - 1]
            o.append(f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="{y0}" y2="{y1}" class="mc-gv"/>'
                     f'<text x="{X(t):.1f}" y="{h - 12}" class="mc-ax" text-anchor="middle">{lab}</text>')
        t = t + pd.DateOffset(months=1)
    etiq = []
    for i, (l, s) in enumerate(ss):
        c = COUL[i % len(COUL)]
        pas_pts = max(1, len(s) // 400)
        pts = " ".join(f"{X(t):.1f},{Y(float(v)):.1f}" for t, v in list(s.items())[::pas_pts] + [(s.index[-1], s.iloc[-1])])
        o.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="2.2" stroke-linejoin="round"/>')
        etiq.append([Y(float(s.iloc[-1])), c, fr(float(s.iloc[-1]), dec) + unite, X(s.index[-1])])
    etiq.sort()
    for k in range(1, len(etiq)):          # étiquettes de fin qui ne se chevauchent pas
        if etiq[k][0] - etiq[k - 1][0] < 18:
            etiq[k][0] = etiq[k - 1][0] + 18
    for y, c, txt, xe in etiq:
        o.append(f'<circle cx="{xe:.1f}" cy="{y:.1f}" r="3.5" fill="{c}"/>')
    o.append("</svg>")
    leg = "".join(f'<span><i style="background:{COUL[i % len(COUL)]}"></i>{esc(l)} <b>{fr(float(s.iloc[-1]), dec)}{esc(unite)}</b></span>'
                  for i, (l, s) in enumerate(ss))
    return f'<div class="mc-leg">{leg}</div>' + "".join(o)


def svg_barres(s, w=760, h=260, dec=1, unite="", n=24, titre=""):
    s = propre(s)
    if s is None or len(s) < 2:
        return '<p class="mc-vide">Données indisponibles.</p>'
    s = s.iloc[-n:]
    lo, hi = min(0.0, float(s.min())), max(0.0, float(s.max()))
    m = (hi - lo) * 0.12 or 1
    lo, hi = lo - (m if lo < 0 else 0), hi + m
    x0, x1, y0, y1 = 8, w - 70, 14, h - 34
    Y = lambda v: y1 - (v - lo) / (hi - lo) * (y1 - y0)
    bw = (x1 - x0) / len(s)
    grad, pas = _graduations(lo, hi, 4)
    d_ax = max(0, -int(math.floor(math.log10(pas)))) if pas < 1 else 0
    o = [f'<svg class="mc-svg" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(titre)}">']
    for v in grad:
        if lo <= v <= hi:
            o.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="mc-g{" mc-z" if abs(v) < 1e-9 else ""}"/>'
                     f'<text x="{x1 + 8}" y="{Y(v) + 4:.1f}" class="mc-ax">{fr(v, d_ax)}</text>')
    tous = max(1, len(s) // 8)
    for i, (t, v) in enumerate(s.items()):
        v = float(v)
        x = x0 + i * bw + bw * 0.15
        top, bas = (Y(v), Y(0)) if v >= 0 else (Y(0), Y(v))
        cls = "mc-up" if v >= 0 else "mc-dn"
        o.append(f'<rect x="{x:.1f}" y="{top:.1f}" width="{bw * 0.7:.1f}" height="{max(bas - top, 1):.1f}" class="{cls}">'
                 f'<title>{t:%m/%Y} : {fr(v, dec)}{unite}</title></rect>')
        if i % tous == 0 or i == len(s) - 1:
            lab = f"T{(t.month - 1) // 3 + 1} {t:%y}" if (len(s) > 1 and (s.index[1] - s.index[0]).days > 80) else f"{MOIS[t.month - 1]} {t:%y}"
            o.append(f'<text x="{x + bw * 0.35:.1f}" y="{h - 12}" class="mc-ax" text-anchor="middle">{lab}</text>')
    last = float(s.iloc[-1])
    o.append(f'<text x="{x0 + (len(s) - 1) * bw + bw * 0.5:.1f}" y="{(Y(last) - 8) if last >= 0 else (Y(last) + 18):.1f}" '
             f'class="mc-val" text-anchor="middle">{fr(last, dec)}</text></svg>')
    return "".join(o)


def spark(s, w=120, h=30):
    s = propre(s)
    if s is None or len(s) < 5:
        return ""
    s = s.iloc[-260:]
    lo, hi = float(s.min()), float(s.max())
    r = (hi - lo) or 1
    n = len(s)
    pts = " ".join(f"{2 + i * (w - 4) / (n - 1):.1f},{h - 2 - (float(v) - lo) / r * (h - 4):.1f}" for i, v in enumerate(s))
    return f'<svg class="mc-spk" viewBox="0 0 {w} {h}" aria-hidden="true"><polyline points="{pts}"/></svg>'


# ---------------------------------------------------------------------------
# BRIQUES DE MISE EN PAGE
# ---------------------------------------------------------------------------

def kpi(lib, val, dec=2, unite="", var=None, var_lib="", var_dec=None, var_unite="", serie=None, sens_or=0, note=""):
    """Carte chiffre clé. sens_or : +1 si la hausse soutient l'or, −1 si elle pèse, 0 neutre (colore la variation)."""
    cv = ""
    if var is not None:
        cls = "mc-flat"
        if abs(var) > 1e-12 and sens_or:
            cls = "mc-pos" if (var > 0) == (sens_or > 0) else "mc-neg"
        cv = f'<small class="{cls}">{fr(var, var_dec if var_dec is not None else dec, True, var_unite)} {esc(var_lib)}</small>'
    return (f'<div class="mc-kpi"><span class="k">{esc(lib)}</span><b>{fr(val, dec, unite=unite)}</b>{cv}'
            f'{spark(serie) if serie is not None else ""}{f"<em>{esc(note)}</em>" if note else ""}</div>')


def carte(titre, corps, note="", large=False):
    return (f'<section class="mc-carte{" mc-large" if large else ""}"><h3>{esc(titre)}</h3>{corps}'
            f'{f"<p class=mc-note>{note}</p>" if note else ""}</section>')


def combler(cartes):
    """Grille à 2 colonnes sans trou : une carte qui se retrouverait seule sur sa ligne prend toute la largeur."""
    cartes = list(cartes)
    large = lambda c: "mc-large" in c[:80]
    seule, pos = None, 0
    for i, c in enumerate(cartes):
        if large(c):
            if pos == 1 and seule is not None:
                cartes[seule] = cartes[seule].replace('class="mc-carte', 'class="mc-carte mc-large', 1)
            pos = 0
            continue
        if pos == 0:
            seule = i
        pos ^= 1
    if pos == 1 and seule is not None:
        cartes[seule] = cartes[seule].replace('class="mc-carte', 'class="mc-carte mc-large', 1)
    return cartes


def page(code, titre, intro, kpis, cartes, lecture, sources):
    cartes = combler(cartes)
    return (f'<div class="mc"><header class="mc-tete"><span class="fc">{esc(code)}</span><div><h2>{esc(titre)}</h2>'
            f'<p>{intro}</p></div></header>'
            f'<div class="mc-lecture"><b>Ce qu\'il faut retenir</b>{lecture}</div>'
            f'<div class="mc-kpis">{"".join(kpis)}</div>'
            f'<div class="mc-grille">{"".join(cartes)}</div>'
            f'<p class="mc-src">Sources : {esc(sources)}.</p></div>')


def puces(lignes):
    lignes = [l for l in lignes if l]
    return "<ul>" + "".join(f"<li>{l}</li>" for l in lignes) + "</ul>" if lignes else "<p>Pas assez de données pour une lecture.</p>"


def tableau(entetes, lignes):
    th = "".join(f"<th>{esc(e)}</th>" for e in entetes)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>" for l in lignes)
    return f'<div class="mc-tab-w"><table class="mc-tab"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def coul(v, sens_or=0, d=2, unite=""):
    if v is None:
        return "—"
    cls = "mc-flat"
    if sens_or and abs(v) > 1e-12:
        cls = "mc-pos" if (v > 0) == (sens_or > 0) else "mc-neg"
    return f'<span class="{cls}">{fr(v, d, True, unite)}</span>'


# ---------------------------------------------------------------------------
# TAUX D'INTÉRÊT
# ---------------------------------------------------------------------------

def p_taux(y, f, fw=None, lignes_fed=None):
    us2, us10 = f.get("us2"), y.get("us10")
    cible_h, cible_b = der(f.get("cible_haut")), der(f.get("cible_bas"))
    kp = [
        kpi("Taux directeur de la Fed", cible_h, 2, " %", note=f"fourchette {fr(cible_b, 2)} – {fr(cible_h, 2)} %" if cible_b is not None else ""),
        kpi("Taux de dépôt de la BCE", der(f.get("bce")), 2, " %", ecart(f.get("bce"), 365), "sur un an", serie=depuis(f.get("bce"), 3)),
        kpi("Taux US 2 ans", der(us2), 2, " %", ecart(us2, 30) and ecart(us2, 30) * 100, "pb sur un mois", 0, serie=depuis(us2, 1), sens_or=-1),
        kpi("Taux US 10 ans", der(us10), 2, " %", ecart(us10, 30) and ecart(us10, 30) * 100, "pb sur un mois", 0, serie=depuis(us10, 1), sens_or=-1),
        kpi("Taux réel 10 ans", der(f.get("reel10")), 2, " %", ecart(f.get("reel10"), 30) and ecart(f.get("reel10"), 30) * 100, "pb sur un mois", 0,
            serie=depuis(f.get("reel10"), 1), sens_or=-1),
        kpi("Pente 2 ans – 10 ans", der(f.get("pente2s10s")), 2, " pt", serie=depuis(f.get("pente2s10s"), 2),
            note=("courbe inversée" if (der(f.get("pente2s10s")) or 0) < 0 else "courbe normale (positive)")),
    ]
    # courbe des taux : aujourd'hui, il y a un mois, il y a un an
    mat = [("3 mois", y.get("us3m")), ("2 ans", us2), ("5 ans", y.get("us5")), ("10 ans", us10), ("30 ans", y.get("us30"))]

    def point(s, jours):
        s = propre(s)
        if s is None:
            return None
        r = s[s.index <= s.index[-1] - pd.Timedelta(days=jours)]
        return float(r.iloc[-1]) if len(r) else None
    cour = [(lib, [point(s, j) for j in (0, 30, 365)]) for lib, s in mat]
    courbe = svg_courbe(cour)
    lignes_tab = []
    for lib, s in mat + [("Réel 5 ans", f.get("reel5")), ("Réel 10 ans", f.get("reel10")), ("Réel 30 ans", f.get("reel30"))]:
        if propre(s) is None:
            continue
        lignes_tab.append([esc(lib), f'<b>{fr(der(s), 2)} %</b>', coul(ecart(s, 1) and ecart(s, 1) * 100, -1, 0, " pb"),
                           coul(ecart(s, 7) and ecart(s, 7) * 100, -1, 0, " pb"), coul(ecart(s, 30) and ecart(s, 30) * 100, -1, 0, " pb"),
                           coul(ecart(s, 365) and ecart(s, 365) * 100, -1, 0, " pb")])
    cartes = [
        carte("Courbe des taux américains", courbe, "Rendement des emprunts d'État américains selon leur durée. "
              "Une courbe inversée (court terme plus haut que le long terme) a souvent précédé les récessions."),
        carte("Taux par échéance", tableau(["Échéance", "Niveau", "1 jour", "1 semaine", "1 mois", "1 an"], lignes_tab),
              "En vert : baisse de taux, favorable à l'or. En rouge : hausse, défavorable."),
        carte("Taux directeurs : Fed et BCE, 3 ans", svg_lignes([("Fed (haut de fourchette)", depuis(f.get("cible_haut"), 3)),
                                                                ("BCE (taux de dépôt)", depuis(f.get("bce"), 3))], dec=2, unite=" %")),
        carte("Taux américains 2 ans et 10 ans, 2 ans", svg_lignes([("2 ans", depuis(us2, 2)), ("10 ans", depuis(us10, 2))], dec=2, unite=" %")),
        carte("Taux réel 10 ans et prime de terme, 2 ans", svg_lignes([("Taux réel 10 ans", depuis(f.get("reel10"), 2)),
                                                                     ("Prime de terme 10 ans", depuis(f.get("prime_terme"), 2))], dec=2, unite=" %"),
              "Le taux réel est le rendement après inflation : le premier moteur de l'or. La prime de terme mesure ce que "
              "les investisseurs exigent pour prêter longtemps à l'État américain."),
        carte("Taux à 10 ans en Europe", svg_lignes([("Allemagne", depuis(f.get("bund10"), 4)), ("France", depuis(f.get("oat10"), 4)),
                                                    ("États-Unis", depuis(y.get("us10"), 4))], dec=2, unite=" %"),
              "Moyennes mensuelles (OCDE). L'écart France – Allemagne mesure la prime de risque demandée à la France."),
    ]
    if fw and fw.get("reunions") and lignes_fed:
        cartes.insert(1, carte("Fed : ce que le marché anticipe", lignes_fed(fw),
                               "Probabilités tirées des futures fed funds pour chaque réunion, comme l'outil FedWatch du CME."))
    lec = []
    r10 = ecart(f.get("reel10"), 30)
    if r10 is not None:
        lec.append(f"Le taux réel 10 ans a {'monté' if r10 > 0 else 'baissé'} de <b>{fr(abs(r10) * 100, 0)} pb</b> en un mois : "
                   + ("détenir de l'or, qui ne rapporte rien, coûte plus cher." if r10 > 0 else "détenir de l'or coûte moins cher, c'est un soutien."))
    p = der(f.get("pente2s10s"))
    if p is not None:
        lec.append(f"La pente 2 ans – 10 ans est de <b>{fr(p, 2)} point</b> : " + ("la courbe est inversée, le marché anticipe un ralentissement."
                   if p < 0 else "la courbe est positive, situation normale."))
    b, o = der(f.get("bund10")), der(f.get("oat10"))
    if b is not None and o is not None:
        lec.append(f"L'écart entre la France et l'Allemagne à 10 ans est de <b>{fr((o - b) * 100, 0)} pb</b> (moyenne du dernier mois connu).")
    return page("TAUX", "Taux d'intérêt", "Le prix de l'argent : ce que coûte un emprunt et ce que rapporte un placement sans risque. "
                "C'est la variable la plus suivie par les marchés, et le premier moteur de l'or.", kp, cartes, puces(lec),
                "FRED (Fed de Saint-Louis, OCDE, BCE), Yahoo Finance, futures fed funds")


def svg_courbe(cour, w=760, h=300):
    vals = [v for _, vs in cour for v in vs if v is not None]
    if not vals:
        return '<p class="mc-vide">Données indisponibles.</p>'
    lo, hi = min(vals), max(vals)
    m = (hi - lo) * 0.15 or 0.3
    lo, hi = lo - m, hi + m
    x0, x1, y0, y1 = 40, w - 70, 16, h - 40
    X = lambda i: x0 + i * (x1 - x0) / (len(cour) - 1)
    Y = lambda v: y1 - (v - lo) / (hi - lo) * (y1 - y0)
    grad, pas = _graduations(lo, hi, 5)
    o = [f'<svg class="mc-svg" viewBox="0 0 {w} {h}" role="img" aria-label="Courbe des taux">']
    for v in grad:
        if lo <= v <= hi:
            o.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="mc-g"/><text x="{x1 + 8}" y="{Y(v) + 4:.1f}" class="mc-ax">{fr(v, 2)}</text>')
    for i, (lib, _) in enumerate(cour):
        o.append(f'<text x="{X(i):.1f}" y="{h - 14}" class="mc-ax" text-anchor="middle">{esc(lib)}</text>')
    styles = [("#7ea6d6", "", "aujourd'hui"), ("#d6be78", ' stroke-dasharray="6 5"', "il y a un mois"), ("#9b9ba3", ' stroke-dasharray="2 5"', "il y a un an")]
    for k, (c, da, _) in enumerate(styles):
        pts = [(X(i), Y(vs[k])) for i, (_, vs) in enumerate(cour) if vs[k] is not None]
        if len(pts) > 1:
            o.append(f'<polyline points="{" ".join(f"{x:.1f},{yy:.1f}" for x, yy in pts)}" fill="none" stroke="{c}" stroke-width="{2.6 if k == 0 else 2}"{da}/>')
            if k == 0:
                for (x, yy), (_, vs) in zip(pts, [c_ for c_ in cour if c_[1][0] is not None]):
                    o.append(f'<circle cx="{x:.1f}" cy="{yy:.1f}" r="4" fill="{c}"/><text x="{x:.1f}" y="{yy - 10:.1f}" class="mc-val" text-anchor="middle">{fr(vs[0], 2)}</text>')
    o.append("</svg>")
    leg = "".join(f'<span><i style="background:{c}"></i>{t}</span>' for c, _, t in styles)
    return f'<div class="mc-leg">{leg}</div>' + "".join(o)


# ---------------------------------------------------------------------------
# INFLATION
# ---------------------------------------------------------------------------

def p_inflation(f):
    cpi, core, pce, ez = glissement(f.get("cpi")), glissement(f.get("cpi_core")), glissement(f.get("pce_core")), glissement(f.get("hicp_ez"))

    def mom(s):
        s = propre(s)
        if s is None or len(s) < 2:
            return None
        s = s.resample("MS").last().dropna()
        return float((s.iloc[-1] / s.iloc[-2] - 1) * 100)
    kp = [
        kpi("Inflation US (CPI), sur un an", der(cpi), 1, " %", (der(cpi) - float(cpi.iloc[-2])) if cpi is not None and len(cpi) > 1 else None,
            "pt sur un mois", var_dec=1, serie=depuis(cpi, 3), note=f"{date_der(cpi):%m/%Y}" if cpi is not None else ""),
        kpi("Inflation sous-jacente (CPI core)", der(core), 1, " %", mom(f.get("cpi_core")), "% sur le mois", var_dec=1, serie=depuis(core, 3)),
        kpi("PCE core (cible de la Fed : 2 %)", der(pce), 1, " %", serie=depuis(pce, 3), note=f"{date_der(pce):%m/%Y}" if pce is not None else ""),
        kpi("Inflation zone euro", der(ez), 1, " %", serie=depuis(ez, 3), note="cible de la BCE : 2 %"),
        kpi("Inflation anticipée 10 ans", der(f.get("be10")), 2, " %", ecart(f.get("be10"), 30), "pt sur un mois", serie=depuis(f.get("be10"), 1), sens_or=1),
        kpi("Attentes des ménages (1 an)", der(f.get("mich")), 1, " %", serie=depuis(f.get("mich"), 3), note="Université du Michigan"),
    ]
    cartes = [
        carte("Inflation américaine sur un an", svg_lignes([("CPI", depuis(cpi, 4)), ("CPI core", depuis(core, 4)), ("PCE core", depuis(pce, 4))],
                                                           dec=1, unite=" %"),
              "CPI : prix à la consommation. « Core » : hors énergie et alimentation, plus stable. Le PCE core est l'indicateur visé par la Fed."),
        carte("États-Unis et zone euro", svg_lignes([("États-Unis (CPI)", depuis(cpi, 4)), ("Zone euro (IPCH)", depuis(ez, 4))], dec=1, unite=" %")),
        carte("Inflation anticipée par les marchés", svg_lignes([("5 ans", depuis(f.get("be5"), 2)), ("10 ans", depuis(f.get("be10"), 2)),
                                                                ("5 ans dans 5 ans", depuis(f.get("fwd5y5y"), 2))], dec=2, unite=" %"),
              "Tirée de l'écart entre les obligations classiques et indexées sur l'inflation. Une hausse peut soutenir l'or, "
              "si les taux réels ne montent pas autant."),
        carte("Variation mensuelle du CPI core", svg_barres(_mom_serie(f.get("cpi_core")), dec=2, unite=" %", n=24, titre="CPI core mensuel"),
              "Au-dessus de 0,2 % par mois, l'inflation sous-jacente dépasse le rythme compatible avec la cible de 2 %."),
    ]
    lec = []
    if pce is not None:
        lec.append(f"Le PCE core, suivi par la Fed, est à <b>{fr(der(pce), 1)} %</b> : "
                   + ("au-dessus de la cible de 2 %, la Fed a peu de place pour baisser ses taux." if der(pce) > 2.3 else "proche de la cible, la Fed peut assouplir."))
    if cpi is not None and len(cpi) > 3:
        d3 = der(cpi) - float(cpi.iloc[-4])
        lec.append(f"Sur trois mois, l'inflation américaine a {'accéléré' if d3 > 0 else 'ralenti'} de <b>{fr(abs(d3), 1)} point</b>.")
    lec.append("Pour l'or : une inflation plus haute que prévu fait d'abord baisser l'or (la Fed se durcit). Sur des années, l'inflation le soutient.")
    return page("INFL", "Inflation", "La hausse des prix : ce qu'elle est, ce que les marchés attendent, et ce qu'elle implique pour les banques centrales.",
                kp, cartes, puces(lec), "FRED (BLS, BEA, Eurostat, Université du Michigan)")


def _mom_serie(s):
    s = propre(s)
    if s is None or len(s) < 3:
        return None
    s = s.resample("MS").last().dropna()
    return ((s / s.shift(1) - 1) * 100).dropna()


# ---------------------------------------------------------------------------
# CROISSANCE ET EMPLOI
# ---------------------------------------------------------------------------

def p_croissance(f):
    nfp = propre(f.get("nfp"))
    nfp_var = (nfp.resample("MS").last().diff().dropna()) if nfp is not None else None   # milliers d'emplois
    prod, ventes = glissement(f.get("indpro")), glissement(f.get("ventes"))
    claims = propre(f.get("claims"))
    claims_k = claims / 1000 if claims is not None else None
    kp = [
        kpi("PIB américain (rythme annualisé)", der(f.get("pib_us")), 1, " %", note=f"T{(date_der(f.get('pib_us')).month - 1) // 3 + 1} {date_der(f.get('pib_us')):%Y}"
            if propre(f.get("pib_us")) is not None else "", serie=depuis(f.get("pib_us"), 4)),
        kpi("Taux de chômage US", der(f.get("chomage")), 1, " %", ecart(f.get("chomage"), 365), "pt sur un an", var_dec=1,
            serie=depuis(f.get("chomage"), 3), sens_or=1),
        kpi("Créations d'emplois (NFP)", der(nfp_var), 0, " k", note="dernier mois, en milliers", serie=depuis(nfp_var, 2)),
        kpi("Inscriptions au chômage", der(claims_k), 0, " k", (der(claims_k) - float(claims_k.iloc[-5])) if claims_k is not None and len(claims_k) > 5 else None,
            "k sur 4 semaines", var_dec=0, serie=depuis(claims_k, 1), sens_or=1),
        kpi("Production industrielle, sur un an", der(prod), 1, " %", serie=depuis(prod, 3)),
        kpi("Confiance des ménages (Michigan)", der(f.get("confiance")), 1, "", serie=depuis(f.get("confiance"), 3)),
    ]
    cartes = [
        carte("PIB américain, par trimestre", svg_barres(f.get("pib_us"), dec=1, unite=" %", n=16, titre="PIB US"),
              "Croissance du trimestre, exprimée en rythme annuel (méthode américaine). Divisez par quatre pour comparer à la France."),
        carte("Créations d'emplois mensuelles (NFP)", svg_barres(nfp_var, dec=0, unite=" k", n=24, titre="NFP"),
              "Un marché du travail solide laisse la Fed garder des taux élevés : défavorable à l'or."),
        carte("Chômage et inscriptions hebdomadaires", svg_lignes([("Taux de chômage (%)", depuis(f.get("chomage"), 3))], dec=1, unite=" %")
              + svg_lignes([("Inscriptions hebdo (milliers)", depuis(claims_k, 2))], dec=0, unite=" k")),
        carte("Activité : production et ventes au détail, sur un an", svg_lignes([("Production industrielle", depuis(prod, 3)),
                                                                                  ("Ventes au détail", depuis(ventes, 3))], dec=1, unite=" %", zero=True)),
    ]
    lec = []
    c = ecart(f.get("chomage"), 365)
    if c is not None:
        lec.append(f"Le chômage américain est à <b>{fr(der(f.get('chomage')), 1)} %</b>, "
                   + (f"en hausse de {fr(c, 1)} point sur un an : le marché du travail se détend." if c > 0.15 else "stable sur un an."))
    if nfp_var is not None and len(nfp_var) >= 3:
        m3 = float(nfp_var.iloc[-3:].mean())
        lec.append(f"Moyenne des créations d'emplois sur trois mois : <b>{fr(m3, 0)} 000</b> par mois.")
    lec.append("Pour l'or : une économie qui ralentit pousse la Fed à baisser ses taux, ce qui le soutient ; une économie forte fait l'inverse.")
    return page("EMPL", "Croissance et emploi", "La santé de l'économie américaine, celle qui pèse le plus sur les décisions de la Fed et sur le dollar.",
                kp, cartes, puces(lec), "FRED (BEA, BLS, Réserve fédérale, Département du Commerce, Université du Michigan)")


# ---------------------------------------------------------------------------
# DOLLAR ET DEVISES
# ---------------------------------------------------------------------------

def p_dollar(y, f, bloc_devises_html=""):
    paires = [("Dollar index (DXY)", y.get("dxy"), 2, -1), ("Dollar large (Fed)", f.get("dollar_large"), 2, -1),
              ("EUR/USD", y.get("eurusd"), 4, 1), ("USD/JPY", y.get("usdjpy"), 2, 0), ("USD/CNY", y.get("usdcny"), 4, 0), ("USD/INR", y.get("usdinr"), 2, 0)]
    kp = [kpi(l, der(s), d, "", pct(s, 30), "% sur un mois", var_dec=2, serie=depuis(s, 1), sens_or=so) for l, s, d, so in paires[:4]]
    lignes = []
    for l, s, d, so in paires:
        if propre(s) is None:
            continue
        lignes.append([esc(l), f"<b>{fr(der(s), d)}</b>", coul(pct(s, 1), so, 2, " %"), coul(pct(s, 7), so, 2, " %"),
                       coul(pct(s, 30), so, 2, " %"), coul(pct(s, 365), so, 2, " %")])
    cartes = [
        carte("Dollar index (DXY), 2 ans", svg_lignes([("DXY", depuis(y.get("dxy"), 2))], dec=2),
              "La valeur du dollar face à six grandes devises (l'euro pèse 58 %). Un dollar fort pèse sur l'or, coté en dollars."),
        carte("Devises : variations", tableau(["Devise", "Cours", "1 jour", "1 semaine", "1 mois", "1 an"], lignes),
              "En vert : mouvement favorable à l'or (dollar qui baisse). EUR/USD en hausse = dollar en baisse."),
        carte("Euro et yen face au dollar, 1 an", svg_lignes([("EUR/USD", depuis(y.get("eurusd"), 1))], dec=4)
              + svg_lignes([("USD/JPY", depuis(y.get("usdjpy"), 1))], dec=2)),
    ]
    if bloc_devises_html:
        cartes.append(f'<section class="mc-carte mc-large mc-brut">{bloc_devises_html}</section>')
    lec = []
    d1 = pct(y.get("dxy"), 30)
    if d1 is not None:
        lec.append(f"Le dollar index a {'gagné' if d1 > 0 else 'perdu'} <b>{fr(abs(d1), 1)} %</b> en un mois : "
                   + ("vent contraire pour l'or." if d1 > 0 else "vent favorable pour l'or."))
    e = pct(y.get("eurusd"), 30)
    if e is not None:
        lec.append(f"L'euro a {'monté' if e > 0 else 'baissé'} de <b>{fr(abs(e), 1)} %</b> face au dollar sur un mois.")
    return page("FX", "Dollar et devises", "Le dollar est la monnaie dans laquelle l'or est coté : ses mouvements se répercutent directement sur le prix.",
                kp, cartes, puces(lec), "Yahoo Finance, FRED (Réserve fédérale)")


# ---------------------------------------------------------------------------
# RISQUE ET CONDITIONS FINANCIÈRES
# ---------------------------------------------------------------------------

def p_risque(y, f):
    kp = [
        kpi("VIX (peur sur les actions)", der(y.get("vix")), 1, "", ecart(y.get("vix"), 7), "sur une semaine", var_dec=1, serie=depuis(y.get("vix"), 1), sens_or=1),
        kpi("MOVE (nervosité sur les taux)", der(y.get("move")), 0, "", ecart(y.get("move"), 7), "sur une semaine", var_dec=0, serie=depuis(y.get("move"), 1)),
        kpi("Écart de crédit haut rendement", der(f.get("hy")), 2, " %", ecart(f.get("hy"), 30) and ecart(f.get("hy"), 30) * 100, "pb sur un mois",
            var_dec=0, serie=depuis(f.get("hy"), 1), sens_or=1),
        kpi("Écart de crédit catégorie investissement", der(f.get("ig")), 2, " %", serie=depuis(f.get("ig"), 1)),
        kpi("Conditions financières (NFCI)", der(f.get("nfci")), 2, "", ecart(f.get("nfci"), 30), "sur un mois", serie=depuis(f.get("nfci"), 2),
            note="au-dessus de 0 : plus tendu que la normale"),
        kpi("S&P 500", der(y.get("spx")), 0, "", pct(y.get("spx"), 30), "% sur un mois", var_dec=1, serie=depuis(y.get("spx"), 1)),
    ]
    cartes = [
        carte("VIX et MOVE, 1 an", svg_lignes([("VIX", depuis(y.get("vix"), 1))], dec=1) + svg_lignes([("MOVE", depuis(y.get("move"), 1))], dec=0),
              "VIX au-dessus de 20 : marché nerveux ; au-dessus de 30 : panique. Le MOVE fait de même pour les obligations."),
        carte("Écarts de crédit, 2 ans", svg_lignes([("Haut rendement", depuis(f.get("hy"), 2)), ("Catégorie investissement", depuis(f.get("ig"), 2))],
                                                   dec=2, unite=" %"),
              "La prime que paient les entreprises pour emprunter par rapport à l'État. Elle s'élargit quand les investisseurs craignent des défauts."),
        carte("Conditions financières (Fed de Chicago), 3 ans", svg_lignes([("NFCI", depuis(f.get("nfci"), 3))], dec=2, zero=True),
              "Mesure combinée du crédit, du levier et du risque. Sous 0 : conditions plus faciles que la moyenne."),
    ]
    lec = []
    v = der(y.get("vix"))
    if v is not None:
        lec.append(f"Le VIX est à <b>{fr(v, 1)}</b> : " + ("panique sur les marchés." if v > 30 else "marché nerveux." if v > 20 else "marché calme."))
    hy = ecart(f.get("hy"), 30)
    if hy is not None:
        lec.append(f"L'écart de crédit haut rendement a {'augmenté' if hy > 0 else 'diminué'} de <b>{fr(abs(hy) * 100, 0)} pb</b> en un mois.")
    lec.append("Pour l'or : la peur soutient l'or comme valeur refuge, sauf en pleine panique, où tout est vendu pour trouver des liquidités.")
    return page("RISQ", "Risque et conditions financières", "La température des marchés : peur, nervosité, coût du crédit.",
                kp, cartes, puces(lec), "Yahoo Finance, FRED (ICE BofA, Fed de Chicago)")


# ---------------------------------------------------------------------------
# LIQUIDITÉ
# ---------------------------------------------------------------------------

def p_liquidite(f):
    bilan, tga, rrp = propre(f.get("bilan_fed")), propre(f.get("tga")), propre(f.get("rrp"))
    net = None
    if bilan is not None and tga is not None and rrp is not None:
        idx = bilan.index
        net = (bilan - tga.reindex(idx, method="ffill") - rrp.reindex(idx, method="ffill") * 1000).dropna() / 1e6   # milliers de milliards
    b = bilan / 1e6 if bilan is not None else None
    kp = [
        kpi("Bilan de la Fed", der(b), 2, " T$", ecart(b, 365) and ecart(b, 365) * 1000, "Md$ sur un an", var_dec=0, serie=depuis(b, 3)),
        kpi("Liquidité nette", der(net), 2, " T$", ecart(net, 30) and ecart(net, 30) * 1000, "Md$ sur un mois", var_dec=0, serie=depuis(net, 2), sens_or=1),
        kpi("Compte du Trésor (TGA)", der(tga) / 1e6 if tga is not None else None, 2, " T$", serie=depuis(tga, 2)),
        kpi("Reverse repo de la Fed", der(rrp), 0, " Md$", serie=depuis(rrp, 2)),
        kpi("SOFR (taux au jour le jour)", der(f.get("sofr")), 2, " %", serie=depuis(f.get("sofr"), 2)),
        kpi("Fed funds effectif", der(f.get("effr")), 2, " %", serie=depuis(f.get("effr"), 2)),
    ]
    cartes = [
        carte("Liquidité nette, 3 ans", svg_lignes([("Liquidité nette (T$)", depuis(net, 3))], dec=2, unite=" T$"),
              "Bilan de la Fed, moins l'argent immobilisé sur le compte du Trésor et dans le reverse repo : l'argent réellement disponible "
              "dans le système financier."),
        carte("Bilan de la Fed, 3 ans", svg_lignes([("Bilan (T$)", depuis(b, 3))], dec=2, unite=" T$"),
              "La Fed réduit son bilan (resserrement quantitatif) depuis 2022 : elle retire de la liquidité."),
        carte("Taux du marché monétaire, 2 ans", svg_lignes([("SOFR", depuis(f.get("sofr"), 2)), ("Fed funds effectif", depuis(f.get("effr"), 2))],
                                                           dec=2, unite=" %")),
    ]
    lec = []
    n1 = ecart(net, 30)
    if n1 is not None:
        lec.append(f"La liquidité nette a {'augmenté' if n1 > 0 else 'diminué'} de <b>{fr(abs(n1) * 1000, 0)} milliards de dollars</b> en un mois : "
                   + ("plus d'argent à placer, en général favorable aux actifs, or compris." if n1 > 0 else "moins d'argent à placer, un frein pour les actifs."))
    lec.append("Effet lent : la liquidité joue sur des semaines, pas sur une séance.")
    return page("LIQ", "Liquidité", "L'argent disponible dans le système financier, piloté par la Fed et le Trésor américain.",
                kp, cartes, puces(lec), "FRED (Réserve fédérale, Trésor américain, Fed de New York)")


CSS = """
.mc{display:flex;flex-direction:column;gap:14px}
.mc-tete{display:flex;gap:14px;align-items:flex-start;padding:4px 0 2px}
.mc-tete .fc{margin-top:5px;font:700 11px var(--mono);color:var(--brass);background:rgba(126,166,214,.1);border:1px solid rgba(126,166,214,.35);border-radius:2px;padding:2px 6px;letter-spacing:.04em}
.mc-tete h2{font:700 26px var(--titre);letter-spacing:.06em;text-transform:uppercase;color:var(--ink);margin:0}
.mc-tete p{margin:4px 0 0;color:var(--mute);font-size:14px;line-height:1.5;max-width:900px}
/* le sous-onglet donne déjà le titre : l'en-tête se réduit à une ligne d'explication */
.mise .mc-tete{padding:0 0 10px}
.mise .mc-tete>.fc,.mise .mc-tete h2{display:none}
.mise .mc-tete p{margin:0;font-size:13px;color:var(--mute)}
.mise .mc-lecture{margin:0 0 14px!important}
.mc-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:8px}
.mc-kpi{position:relative;background:linear-gradient(180deg,#0d0f13,#090a0d);border:1px solid var(--line);border-radius:2px;padding:12px 14px;display:flex;flex-direction:column;gap:3px;min-width:0}
.mc-kpi .k{font:600 10.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--mute);line-height:1.35}
.mc-kpi b{font:700 26px var(--mono);letter-spacing:-.02em;color:var(--ink)}
.mc-kpi small{font:600 12px var(--mono)} .mc-kpi em{font-style:normal;font-size:11.5px;color:var(--mute)}
.mc-spk{width:100%;height:30px;margin-top:4px} .mc-spk polyline{fill:none;stroke:var(--brass);stroke-width:1.6}
.mc-pos{color:var(--up)} .mc-neg{color:var(--down)} .mc-flat{color:var(--steel)}
.mc-lecture{background:rgba(126,166,214,.06);border:1px solid rgba(126,166,214,.25);border-left:3px solid var(--brass);padding:12px 16px;font-size:14px;line-height:1.55;color:var(--steel)}
.mc-lecture>b{display:block;font:700 11px var(--titre);letter-spacing:.16em;text-transform:uppercase;color:var(--brass);margin-bottom:6px}
.mc-lecture ul{margin:0;padding-left:18px} .mc-lecture li{margin:3px 0} .mc-lecture li b{color:var(--ink)}
.mc-grille{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.mc-carte{background:linear-gradient(180deg,#0d0f13,#090a0d);border:1px solid var(--line);border-radius:2px;padding:12px 14px;min-width:0}
.mc-carte.mc-large{grid-column:1/-1}
.mc-carte h3{font:700 12px var(--titre);letter-spacing:.14em;text-transform:uppercase;color:var(--brass);margin:0 0 8px}
.mc-note{font-size:12.5px;line-height:1.5;color:var(--mute);margin:8px 0 0}
.mc-svg{display:block;width:100%;height:auto;margin-top:4px}
.mc-g{stroke:#1c1f26;stroke-width:1} .mc-z{stroke:#3a3f4a;stroke-width:1.4} .mc-gv{stroke:#15181e;stroke-width:1}
.mc-ax{font:500 11px var(--mono);fill:#6f7480} .mc-val{font:700 12px var(--mono);fill:var(--ink)}
.mc-up{fill:#2fd27d} .mc-dn{fill:#ff5a5f}
.mc-leg{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:12px;color:var(--steel)} .mc-leg i{display:inline-block;width:12px;height:3px;margin-right:6px;vertical-align:3px}
.mc-leg b{font:600 12px var(--mono);color:var(--ink)}
.mc-tab-w{overflow-x:auto}
.mc-tab{width:100%;border-collapse:collapse;font:500 12.5px var(--mono);min-width:460px}
.mc-tab th{font:600 10px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--mute);text-align:right;padding:6px 8px;border-bottom:1px solid var(--line)}
.mc-tab td{text-align:right;padding:7px 8px;border-bottom:1px solid var(--band2);color:var(--steel)}
.mc-tab th:first-child,.mc-tab td:first-child{text-align:left;font-family:var(--text,inherit)} .mc-tab td b{color:var(--ink)}
.mc-src{font-size:11.5px;color:var(--mute);margin:0}
.mc-vide{color:var(--mute);font-size:13px}
.mc-brut section{border:0!important;background:none!important;padding:0!important;margin:0!important}
@media (max-width:900px){.mc-grille{grid-template-columns:minmax(0,1fr)}.mc-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.mc-kpi b{font-size:21px}}
"""


# ---------------------------------------------------------------------------
# POULS MACRO (bandeau de la vue d'ensemble)
# ---------------------------------------------------------------------------

def pouls(y, f, fw=None, ana=None, reg=None):
    """Rangée de tuiles cliquables : l'essentiel de la macro, coloré selon l'effet sur l'or sur un mois."""
    tuiles = []

    def tuile(cible, lib, val, sous, effet, serie=None):
        # effet : +1 favorable à l'or, −1 défavorable, 0 neutre, None inconnu
        cl = {1: "pl-fav", -1: "pl-def"}.get(effet, "pl-neu")
        tuiles.append((effet, f'<a class="pl-t {cl}" href="#analyse" data-aller="{cible}" title="Ouvrir la rubrique">'
                              f'<span class="k">{esc(lib)}</span><b>{val}</b><small>{sous}</small>{spark(serie, 110, 22) if serie is not None else ""}</a>'))

    def sens(v, s, seuil=0.0):
        if v is None:
            return None
        return 0 if abs(v) <= seuil else (s if v > 0 else -s)
    ch, cb = der(f.get("cible_haut")), der(f.get("cible_bas"))
    sous_fed = "taux directeur"
    effet_fed = None
    if fw and fw.get("reunions"):
        r = fw["reunions"][0]
        dom = max((r["p_baisse"], "baisse"), (r["p_statu"], "pause"), (r["p_hausse"], "hausse"))
        sous_fed = f'{r["date"]:%d/%m} : {dom[1]} {dom[0] * 100:.0f} %'
        effet_fed = 1 if dom[1] == "baisse" else (-1 if dom[1] == "hausse" else 0)
    tuile("taux", "Fed", f"{fr(cb, 2)}–{fr(ch, 2)} %" if cb is not None else "—", sous_fed, effet_fed, depuis(f.get("cible_haut"), 2))
    cpi = glissement(f.get("cpi"))
    d_cpi = (der(cpi) - float(cpi.iloc[-2])) if cpi is not None and len(cpi) > 1 else None
    tuile("inflation", "Inflation US", fr(der(cpi), 1, unite=" %"), f"{fr(d_cpi, 1, True)} pt sur un mois" if d_cpi is not None else "CPI sur un an",
          sens(d_cpi, -1, 0.05), depuis(cpi, 3))
    ch_ = ecart(f.get("chomage"), 90)
    tuile("croissance", "Chômage US", fr(der(f.get("chomage")), 1, unite=" %"), f"{fr(ch_, 1, True)} pt sur 3 mois" if ch_ is not None else "",
          sens(ch_, 1, 0.05), depuis(f.get("chomage"), 3))
    pib = propre(f.get("pib_us"))
    tuile("croissance", "PIB US", fr(der(pib), 1, unite=" %"),
          f"T{(pib.index[-1].month - 1) // 3 + 1} {pib.index[-1]:%Y}, annualisé" if pib is not None else "", None, depuis(pib, 4))
    d10 = ecart(y.get("us10"), 30)
    tuile("taux", "Taux 10 ans US", fr(der(y.get("us10")), 2, unite=" %"), f"{fr(d10 * 100, 0, True)} pb sur un mois" if d10 is not None else "",
          sens(d10, -1, 0.05), depuis(y.get("us10"), 1))
    dr = ecart(f.get("reel10"), 30)
    tuile("taux", "Taux réel 10 ans", fr(der(f.get("reel10")), 2, unite=" %"), f"{fr(dr * 100, 0, True)} pb sur un mois" if dr is not None else "",
          sens(dr, -1, 0.05), depuis(f.get("reel10"), 1))
    dd = pct(y.get("dxy"), 30)
    tuile("dollar", "Dollar (DXY)", fr(der(y.get("dxy")), 2), f"{fr(dd, 1, True)} % sur un mois" if dd is not None else "",
          sens(dd, -1, 0.5), depuis(y.get("dxy"), 1))
    dv = ecart(y.get("vix"), 7)
    tuile("risque", "Peur (VIX)", fr(der(y.get("vix")), 1), f"{fr(dv, 1, True)} sur une semaine" if dv is not None else "",
          sens(dv, 1, 1.0), depuis(y.get("vix"), 1))
    fav = sum(1 for e, _ in tuiles if e == 1)
    dfv = sum(1 for e, _ in tuiles if e == -1)
    if fav > dfv:
        verdict, cl = "FAVORABLE", "pl-fav"
    elif dfv > fav:
        verdict, cl = "DÉFAVORABLE", "pl-def"
    else:
        verdict, cl = "PARTAGÉ", "pl-neu"
    tete = (f'<div class="pl-v {cl}"><span class="k">Contexte pour l\'or</span><b>{verdict}</b>'
            f'<small>{fav} favorable{"s" if fav > 1 else ""} · {dfv} défavorable{"s" if dfv > 1 else ""}</small></div>')
    if ana:     # verdict de l'analyse fondamentale complète (rubrique ANA)
        cl = {"up": "pl-fav", "down": "pl-def"}.get(ana["ton"], "pl-neu")
        tete = (f'<a class="pl-v {cl}" href="#analyse" data-aller="recherche" title="Ouvrir l\'analyse fondamentale">'
                f'<span class="k">Analyse fondamentale</span><b>{esc(ana["label"])}</b>'
                f'<small>{fr(ana["score"], 0, True)} / 100 · {len(ana["analyses"])} analyses</small></a>')
    t_reg, cl_pl = "", "pl"
    if reg:     # régime de marché de l'or (module regime) : tendance, range ou transition
        cl = {"hausse": "pl-fav", "baisse": "pl-def"}.get(reg["regime"], "pl-neu")
        t_reg = (f'<a class="pl-v pl-rg {cl}" href="#analyse" data-aller="tendance" title="Ouvrir le régime de marché et le suivi de tendance">'
                 f'<span class="k">Régime de l\'or</span><b>{esc(reg["court"])}</b>'
                 f'<small>ADX {fr(reg["adx"], 0)} · vol. {esc(reg["vol_lib"])} · {reg["jours"]} j</small></a>')
        cl_pl = "pl pl-2"
    return f'<div class="{cl_pl}" role="list" aria-label="Pouls macro">{tete}{t_reg}{"".join(t for _, t in tuiles)}</div>'


CSS += """
.pl{display:grid;grid-template-columns:minmax(150px,1.15fr) repeat(8,minmax(0,1fr));gap:6px;margin:0 0 8px}
.pl-t,.pl-v{position:relative;display:flex;flex-direction:column;gap:1px;padding:8px 10px 6px;border:1px solid var(--line);border-top:2px solid #3a3f4a;
  background:linear-gradient(180deg,#0d0f13,#090a0d);text-decoration:none;color:var(--ink);min-width:0;overflow:hidden}
.pl-t:hover{border-color:var(--brass);background:linear-gradient(180deg,#111722,#0a0d12)}
.pl-t .k,.pl-v .k{font:600 9.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--mute);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pl-t b{font:700 17px var(--mono);letter-spacing:-.02em;white-space:nowrap}
.pl-t small{font:500 10.5px var(--mono);color:var(--steel);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pl-t .mc-spk{height:22px;margin-top:2px}
.pl-fav{border-top-color:var(--up)} .pl-def{border-top-color:var(--down)}
.pl-fav small{color:var(--up)} .pl-def small{color:var(--down)}
.pl-fav .mc-spk polyline{stroke:var(--up)} .pl-def .mc-spk polyline{stroke:var(--down)}
.pl-v{justify-content:center;border-top-width:2px;text-decoration:none}
a.pl-v:hover{border-color:var(--brass)} a.pl-v b{font-size:15px;white-space:nowrap}
.pl-v b{font:700 21px var(--titre);letter-spacing:.08em}
.pl-v.pl-fav b{color:var(--up)} .pl-v.pl-def b{color:var(--down)} .pl-v.pl-neu b{color:var(--steel)}
.pl-v small{font:500 10.5px var(--mono);color:var(--mute)!important}
.pl-2{grid-template-columns:minmax(140px,1.1fr) minmax(140px,1.1fr) repeat(8,minmax(0,1fr))}
.pl-rg b{font-size:15px!important;letter-spacing:.06em}
.tk{height:46px;margin:0 0 8px;border:1px solid var(--line);background:#07080b;overflow:hidden}
.tk .tradingview-widget-container{height:46px}
@media (max-width:1300px){.pl{display:flex;overflow-x:auto;scrollbar-width:thin}.pl>*{flex:0 0 150px}}
"""
