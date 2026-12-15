# -*- coding: utf-8 -*-
"""
REVUE DE LA SEMAINE (WEEK)
==========================

Une page écrite toute seule, à chaque mise à jour : ce que l'or a fait depuis lundi, pourquoi (dollar, taux réels,
risque, chiffres publiés), comment le verdict fondamental a évolué, ce qu'ont fait les fonds et les ETF, ce qui
attend la semaine suivante et, dans ton navigateur, le bilan de tes trades de la semaine.
Le week-end, elle porte sur la semaine qui vient de se terminer.
"""
from datetime import datetime, timedelta
from html import escape
import math

import pandas as pd

import recherche

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]

# moteur : (clé, source, libellé, unité, effet attendu sur l'or quand ça monte).
# L'argent et les mines bougent AVEC l'or, ils ne le font pas bouger : effet 0, montrés à part comme « compagnons de route ».
MOTEURS = [("dxy", "y", "Dollar (DXY)", "%", -1), ("reel10", "f", "Taux réel 10 ans", "pb", -1),
           ("us10", "y", "Taux US 10 ans", "pb", -1), ("us2", "f", "Taux US 2 ans", "pb", -1),
           ("vix", "y", "Peur sur les actions (VIX)", "pts", 1), ("spx", "y", "Actions US (S&P 500)", "%", 0),
           ("usdjpy", "y", "Dollar / yen", "%", -1), ("brent", "y", "Pétrole (Brent)", "%", 0)]
COMPAGNONS = [("argent", "Argent métal", "%"), ("gdx", "Mines d'or (GDX)", "%")]


def esc(t):
    return escape(str(t if t is not None else ""), quote=True)


def fr(v, d=1, signe=False, suf=""):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    if round(v, d) == 0:
        v = 0.0
    s = f"{abs(v):,.{d}f}".replace(",", "\u202f").replace(".", ",")
    return (("+" if v > 0 else "−" if v < 0 else "") if signe else ("−" if v < 0 else "")) + s + suf


def minus(t):
    return t[:1].lower() + t[1:] if len(t) > 1 and not t[1].isupper() else t


def jour_fr(d):
    return f"{JOURS[d.weekday()]} {d.day} {MOIS[d.month - 1]}"


def _serie(s):
    if s is None or len(s) == 0:
        return None
    s = s.dropna()
    idx = pd.to_datetime(s.index)
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_localize(None)
    s.index = idx.normalize()
    return s[~s.index.duplicated(keep="last")]


def variation(s, lundi, unite):
    s = _serie(s)
    if s is None:
        return None
    avant, semaine = s[s.index < lundi], s[s.index >= lundi]
    if avant.empty or semaine.empty:
        return None
    r, v = float(avant.iloc[-1]), float(semaine.iloc[-1])
    if unite == "%":
        return (v / r - 1) * 100 if r else None
    if unite == "pb":
        return (v - r) * 100
    return v - r


def analyser(data, a, now, ajust=0.0):
    y, f = data.get("yahoo") or {}, data.get("fred") or {}
    hist = data.get("hist") or {}
    loc = now.replace(tzinfo=None) if now.tzinfo else now
    lundi = pd.Timestamp((loc - timedelta(days=loc.weekday())).date())
    fin = lundi + pd.Timedelta(days=7)
    finie = loc.weekday() >= 5
    R = {"lundi": lundi, "finie": finie}

    # 1. l'or sur la semaine
    oro = _serie(y.get("or"))
    if oro is None:
        return None
    ref = oro[oro.index < lundi]
    sem = oro[oro.index >= lundi]
    R["ref"] = float(ref.iloc[-1]) if len(ref) else None
    R["jours"] = []
    prec = R["ref"]
    for d, v in sem.items():
        R["jours"].append({"d": d, "v": float(v), "chg": (float(v) / prec - 1) * 100 if prec else None})
        prec = float(v)
    intra = (data.get("intraday") or {}).get("barres")
    hb = None
    if intra is not None and not intra.empty:
        ix = intra.index.tz_localize(None) if getattr(intra.index, "tz", None) is not None else intra.index
        hb = intra[(ix >= lundi) & (ix < fin)]
    if hb is not None and not hb.empty:
        R["haut"], R["bas"] = float(hb["high"].max()) + ajust, float(hb["low"].min()) + ajust
        R["t_haut"], R["t_bas"] = hb["high"].idxmax(), hb["low"].idxmin()
        R["dernier"] = float(hb["close"].iloc[-1]) + ajust
        R["courbe"] = [(t, float(v) + ajust) for t, v in hb["close"].items()]
        R["ouverture"] = float(hb["open"].iloc[0]) + ajust
    else:
        R["dernier"] = float(oro.iloc[-1]) + ajust
    R["chg"] = (float(sem.iloc[-1]) / R["ref"] - 1) * 100 if (len(sem) and R["ref"]) else None
    if R["jours"]:
        js = [j for j in R["jours"] if j["chg"] is not None]
        R["meilleur"] = max(js, key=lambda j: j["chg"]) if js else None
        R["pire"] = min(js, key=lambda j: j["chg"]) if js else None

    # 2. les moteurs
    mot = []
    for cle, src, lib, u, eff in MOTEURS:
        v = variation((y if src == "y" else f).get(cle), lundi, u)
        if v is None:
            continue
        seuil = {"%": 0.3, "pb": 3, "pts": 1}[u]
        impact = 0 if (eff == 0 or abs(v) < seuil) else (1 if v * eff > 0 else -1)
        mot.append({"lib": lib, "v": v, "u": u, "impact": impact, "fort": abs(v) >= 3 * seuil})
    R["moteurs"] = mot
    comp = []
    for cle, lib, u in COMPAGNONS:
        v = variation(y.get(cle), lundi, u)
        if v is not None:
            comp.append({"lib": lib, "v": v, "u": u})
    R["compagnons"] = comp

    # 3. chiffres publiés cette semaine
    pubs, vus = [], set()
    for x in (hist.get("publies") or []):
        try:
            t = datetime.fromisoformat(x["t"])
        except Exception:
            continue
        tl = t.astimezone(now.tzinfo).replace(tzinfo=None) if (t.tzinfo and now.tzinfo) else t.replace(tzinfo=None)
        if not (lundi <= pd.Timestamp(tl) < fin) or x.get("impact") != "High":
            continue
        if (x["titre"], x["t"]) in vus:
            continue
        vus.add((x["titre"], x["t"]))
        lp = recherche.lecture_publication(x)
        pubs.append({"t": tl, "titre": x["titre"], "reel": x.get("reel"), "prev": x.get("prevision"),
                     "sens": lp[2] if lp else 0, "msg": lp[1] if lp else ""})
    R["publies"] = sorted(pubs, key=lambda p: p["t"])

    # 4. verdict fondamental depuis lundi
    pts = []
    for p in hist.get("ana") or []:
        try:
            t = pd.Timestamp(p[0])
            t = t.tz_convert(now.tzinfo).tz_localize(None) if (t.tzinfo and now.tzinfo) else t.tz_localize(None) if t.tzinfo else t
        except Exception:
            continue
        if t >= lundi - pd.Timedelta(hours=12):
            pts.append((t, float(p[1])))
    rc = a.get("recherche") or {}
    if rc.get("score") is not None:
        pts.append((pd.Timestamp(loc), float(rc["score"])))
    R["verdict"] = pts if len(pts) >= 2 else None
    R["score"] = rc.get("score")

    # 5. flux
    R["cot"] = a.get("cot")
    R["gld"] = a.get("gld")
    R["shanghai"] = next((x for x in rc.get("analyses") or [] if "Shanghai" in x.get("titre", "")), None)
    R["banques"] = next((x for x in rc.get("analyses") or [] if "banques centrales" in x.get("titre", "")), None)

    # 6. semaine suivante (ou reste de la semaine)
    a_venir = [e for e in (data.get("cal") or []) if e.get("impact") == "High" and e["date"] >= now][:10]
    R["agenda"] = a_venir
    R["resume"] = resume(R)
    return R


def resume(R):
    L = []
    if R.get("chg") is not None:
        ton = "monte" if R["chg"] > 0.15 else ("recule" if R["chg"] < -0.15 else "fait du surplace")
        L.append(f"L'or {ton} de {fr(R['chg'], 2, True, ' %')} "
                 f"{'sur la semaine' if R['finie'] else 'depuis lundi'}"
                 + (f", entre {fr(R['bas'], 0)} et {fr(R['haut'], 0)}" if R.get("haut") else "") + ".")
    pour = [m for m in R["moteurs"] if m["impact"] > 0]
    contre = [m for m in R["moteurs"] if m["impact"] < 0]
    unite = lambda m: fr(m["v"], 0 if m["u"] == "pb" else 1, True, {"%": " %", "pb": " pb", "pts": " pt"}[m["u"]])
    if pour:
        L.append("Ont aidé : " + ", ".join(f"{minus(m['lib'])} ({unite(m)})" for m in sorted(pour, key=lambda m: -abs(m["v"]))[:3]) + ".")
    if contre:
        L.append("Ont pesé : " + ", ".join(f"{minus(m['lib'])} ({unite(m)})" for m in sorted(contre, key=lambda m: -abs(m["v"]))[:3]) + ".")
    if R.get("chg") is not None and abs(R["chg"]) > 0.15:
        dom = [m for m in (pour if R["chg"] > 0 else contre) if m["fort"]] or (pour if R["chg"] > 0 else contre)
        if dom:
            L.append(f"Principal moteur du mouvement : {minus(dom[0]['lib'])} ({unite(dom[0])}).")
    if R["publies"]:
        p_or = sum(1 for p in R["publies"] if p["sens"] > 0)
        c_or = sum(1 for p in R["publies"] if p["sens"] < 0)
        L.append(f"{len(R['publies'])} chiffre{'s' if len(R['publies']) > 1 else ''} US majeur{'s' if len(R['publies']) > 1 else ''} publié{'s' if len(R['publies']) > 1 else ''} : "
                 f"{p_or} favorable{'s' if p_or > 1 else ''} à l'or, {c_or} défavorable{'s' if c_or > 1 else ''}.")
    if R.get("verdict"):
        s0, s1 = R["verdict"][0][1], R["verdict"][-1][1]
        L.append(f"Verdict fondamental : {fr(s0, 0, True)} en début de semaine, {fr(s1, 0, True)} maintenant "
                 f"({recherche.libelle(s1)[0].lower()}).")
    return L


def _svg_courbe(pts, w=760, h=170):
    if not pts or len(pts) < 3:
        return ""
    v = [p[1] for p in pts]
    mn, mx = min(v), max(v)
    et = (mx - mn) or 1
    n = len(pts)
    x = lambda i: 46 + i / (n - 1) * (w - 56)
    yy = lambda val: 10 + (mx - val) / et * (h - 34)
    ligne = " ".join(f"{x(i):.1f},{yy(val):.1f}" for i, val in enumerate(v))
    coul = "var(--up)" if v[-1] >= v[0] else "var(--down)"
    jours, prec = [], None
    for i, (t, _) in enumerate(pts):
        if t.date() != prec:
            prec = t.date()
            jours.append(f'<line class="gr" x1="{x(i):.1f}" x2="{x(i):.1f}" y1="8" y2="{h - 22}"/>'
                         f'<text class="ax" x="{x(i) + 4:.1f}" y="{h - 6}">{JOURS[t.weekday()][:3]}</text>')
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Cours de l\'or depuis lundi">{"".join(jours)}'
            f'<line class="gr" x1="46" x2="{w - 10}" y1="{yy(v[0]):.1f}" y2="{yy(v[0]):.1f}" stroke-dasharray="3 3"/>'
            f'<text class="ax" x="40" y="{yy(mx) + 4:.1f}" text-anchor="end">{fr(mx, 0)}</text>'
            f'<text class="ax" x="40" y="{yy(mn) + 4:.1f}" text-anchor="end">{fr(mn, 0)}</text>'
            f'<polyline points="{ligne}" fill="none" stroke="{coul}" stroke-width="1.8" stroke-linejoin="round"/></svg>')


def _svg_verdict(pts, w=760, h=150):
    if not pts or len(pts) < 2:
        return ""
    t0, t1 = pts[0][0].timestamp(), pts[-1][0].timestamp()
    dt = (t1 - t0) or 1
    x = lambda t: 46 + (t.timestamp() - t0) / dt * (w - 56)
    yy = lambda s: 10 + (60 - max(-60, min(60, s))) / 120 * (h - 30)
    ligne = " ".join(f"{x(t):.1f},{yy(s):.1f}" for t, s in pts)
    reperes = "".join(f'<line class="gr" x1="46" x2="{w - 10}" y1="{yy(s):.1f}" y2="{yy(s):.1f}"{" stroke-dasharray=\"3 3\"" if s else ""}/>'
                      f'<text class="ax" x="40" y="{yy(s) + 4:.1f}" text-anchor="end">{s:+d}</text>' for s in (-30, -10, 0, 10, 30))
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Score fondamental depuis lundi">{reperes}'
            f'<polyline points="{ligne}" fill="none" stroke="var(--brass)" stroke-width="1.8" stroke-linejoin="round"/></svg>')


def bloc(R):
    if not R:
        return '<p class="vide">Revue indisponible : cours de l\'or absent.</p>'
    cl = lambda v: "up" if (v or 0) > 0 else ("down" if (v or 0) < 0 else "flat")
    titre = (f"Semaine du {jour_fr(R['lundi'])}" + (" (terminée)" if R["finie"] else " (en cours)"))
    kp = [("Variation", f'<b class="{cl(R.get("chg"))}">{fr(R.get("chg"), 2, True, " %")}</b>',
           f"clôture d'avant lundi {fr(R['ref'], 0)} (future)" if R.get("ref") else ""),
          ("Dernier", f'<b>{fr(R.get("dernier"), 2)}</b>', "prix affiché par le terminal")]
    if R.get("haut"):
        kp.append(("Plus haut", f'<b>{fr(R["haut"], 2)}</b>', jour_fr(R["t_haut"]) + R["t_haut"].strftime(" %H:%M")))
        kp.append(("Plus bas", f'<b>{fr(R["bas"], 2)}</b>', jour_fr(R["t_bas"]) + R["t_bas"].strftime(" %H:%M")))
        kp.append(("Amplitude", f'<b>{fr(R["haut"] - R["bas"], 0, False, " $")}</b>', "du plus bas au plus haut"))
    if R.get("score") is not None:
        lab, ton = recherche.libelle(R["score"])
        kp.append(("Verdict ANA", f'<b class="{ton}">{fr(R["score"], 0, True)}</b>', lab.lower()))
    kps = "".join(f'<div><span class="k">{k}</span>{v}<small>{esc(s)}</small></div>' for k, v, s in kp)

    jours = "".join(f'<tr><td>{jour_fr(j["d"])}</td><td class="num">{fr(j["v"], 1)}</td>'
                    f'<td class="num {cl(j["chg"])}">{fr(j["chg"], 2, True, " %")}</td></tr>' for j in R["jours"])
    unite = lambda m: fr(m["v"], 0 if m["u"] == "pb" else (2 if m["u"] == "%" else 1), True, {"%": " %", "pb": " pb", "pts": " pt"}[m["u"]])
    effet = {1: '<span class="up">aide l\'or</span>', -1: '<span class="down">pèse sur l\'or</span>', 0: '<span class="flat">neutre</span>'}
    mot = "".join(f'<tr><td>{esc(m["lib"])}{" <em>fort</em>" if m["fort"] and m["impact"] else ""}</td><td class="num">{unite(m)}</td><td>{effet[m["impact"]]}</td></tr>'
                  for m in sorted(R["moteurs"], key=lambda m: (-abs(m["impact"]), -abs(m["v"]))))
    comp_h = " · ".join(f'{esc(m["lib"])} <b class="{cl(m["v"])}">{unite(m)}</b>' for m in R.get("compagnons") or [])
    comp_h = (f'<p class="rv-comp">Compagnons de route (ils bougent <em>avec</em> l\'or, ils ne le font pas bouger) : {comp_h}.</p>'
              if comp_h else "")
    pubs = "".join(f'<tr><td>{jour_fr(p["t"])[:-5]} {p["t"].strftime("%H:%M")}</td><td>{esc(p["titre"])}</td>'
                   f'<td class="num">{esc(p["reel"])}</td><td class="num">{esc(p["prev"])}</td>'
                   f'<td class="{cl(p["sens"])}">{"favorable à l’or" if p["sens"] > 0 else ("défavorable" if p["sens"] < 0 else "neutre")}</td></tr>'
                   for p in R["publies"]) or '<tr><td colspan="5" class="vide">Aucun chiffre US majeur publié depuis lundi (ou pas encore enregistré).</td></tr>'
    flux = []
    c = R.get("cot")
    if c:
        flux.append(("Fonds spéculatifs (COT)", f'{fr(c.get("chg"), 0, True)} contrats', f'percentile 3 ans : {fr(c.get("pct3a"), 0)}', cl(c.get("chg"))))
    g = R.get("gld")
    if g and g.get("d5") is not None:
        flux.append(("ETF GLD sur 5 séances", fr(g["d5"], 1, True, " t"), f'{fr(g.get("usd5"), 2, True, " Md$")}', cl(g["d5"])))
    for x in (R.get("shanghai"), R.get("banques")):
        if x:
            flux.append((x["titre"], x["tete"], x.get("sous") or "", cl(x["s"])))
    flux_h = "".join(f'<div><span class="k">{esc(k)}</span><b class="{c_}">{esc(v)}</b><small>{esc(s)}</small></div>' for k, v, s, c_ in flux)
    ag = "".join(f'<tr><td>{jour_fr(e["date"])[:-5]} {e["date"].strftime("%H:%M")}</td><td>{esc(e["titre"])}</td>'
                 f'<td class="num">{esc(e.get("prevision") or "—")}</td></tr>' for e in R["agenda"])
    ag = ag or ('<tr><td colspan="3" class="vide">Le calendrier de la semaine prochaine est publié le dimanche soir : '
                'il apparaîtra ici automatiquement.</td></tr>')
    return (
        f'<div class="rv"><div class="rv-tete"><h3>{titre}</h3><p class="rv-res">{" ".join(esc(x) for x in R["resume"])}</p></div>'
        f'<div class="rv-kpis">{kps}</div>'
        f'<div class="rv-deux"><div class="rv-c"><span class="k">L\'or depuis lundi (15 min)</span>{_svg_courbe(R.get("courbe")) or "<p class=vide>Courbe indisponible.</p>"}'
        f'<table class="rv-t"><thead><tr><th>Jour</th><th>Clôture (future)</th><th>Variation</th></tr></thead><tbody>{jours}</tbody></table></div>'
        f'<div class="rv-c"><span class="k">Pourquoi : les moteurs de la semaine</span>'
        f'<table class="rv-t"><thead><tr><th>Moteur</th><th>Depuis lundi</th><th>Effet</th></tr></thead><tbody>{mot}</tbody></table>{comp_h}</div></div>'
        f'<div class="rv-c"><span class="k">Chiffres US majeurs publiés</span><div class="tbl"><table class="rv-t"><thead><tr><th>Quand</th><th>Indicateur</th>'
        f'<th>Publié</th><th>Prévu</th><th>Pour l\'or</th></tr></thead><tbody>{pubs}</tbody></table></div></div>'
        f'<div class="rv-deux"><div class="rv-c"><span class="k">Verdict fondamental (ANA) depuis lundi</span>'
        f'{_svg_verdict(R.get("verdict")) or "<p class=vide>Pas encore assez de points enregistrés cette semaine.</p>"}</div>'
        f'<div class="rv-c"><span class="k">Flux et positionnement</span><div class="rv-flux">{flux_h or "<p class=vide>Indisponibles.</p>"}</div></div></div>'
        f'<div class="rv-deux"><div class="rv-c"><span class="k">{"La semaine prochaine" if R["finie"] else "Reste de la semaine"} : annonces fortes</span>'
        f'<div class="tbl"><table class="rv-t"><thead><tr><th>Quand</th><th>Annonce</th><th>Prévu</th></tr></thead><tbody>{ag}</tbody></table></div></div>'
        f'<div class="rv-c"><span class="k">Tes trades de la semaine (ton journal)</span><div id="rv-jr" data-lundi="{int(R["lundi"].timestamp())}">'
        f'<p class="vide">Aucun trade noté dans ton journal cette semaine.</p></div></div></div>'
        f'<p class="rv-note">Revue écrite automatiquement à chaque mise à jour. Les variations de l\'or sont celles du future COMEX '
        f'(clôtures quotidiennes) ; plus haut, plus bas et dernier sont au prix affiché par le terminal.</p></div>')


CSS = """
/* Revue de la semaine */
.rv-tete h3{margin:0 0 6px;font-size:18px}
.rv-res{margin:0 0 12px;font-size:14.5px;line-height:1.55;max-width:980px}
.rv-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin-bottom:12px}
.rv-kpis div,.rv-flux div{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px 12px;display:flex;flex-direction:column;gap:2px;min-width:0}
.rv-kpis b{font:700 20px var(--mono)} .rv-kpis small,.rv-flux small{font-size:12px;color:var(--mute)}
.rv-deux{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:12px;margin-bottom:12px}
.rv-c{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 14px;min-width:0;margin-bottom:12px}
.rv-deux .rv-c{margin-bottom:0}
.rv-c svg{display:block;width:100%;height:auto;margin:6px 0 8px}
.rv-c .gr{stroke:#24242b} .rv-c .ax{fill:var(--mute);font:500 11px var(--mono)}
.rv-t{width:100%;border-collapse:collapse;font-size:13.5px;margin-top:6px}
.rv-t th{text-align:left;font:600 10.5px var(--text);letter-spacing:.07em;text-transform:uppercase;color:var(--mute);padding:6px 8px;border-bottom:1px solid var(--line)}
.rv-t td{padding:7px 8px;border-bottom:1px solid var(--band2)} .rv-t td.num{font-family:var(--mono);text-align:right;white-space:nowrap}
.rv-t em{font-style:normal;font-size:10.5px;color:var(--amber);border:1px solid var(--amber);border-radius:4px;padding:0 4px;margin-left:4px}
.rv-flux{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px;margin-top:8px}
.rv-flux b{font:700 16px var(--mono)}
.rv-note{font-size:12px;color:var(--mute);margin:4px 0 0}
.rv-comp{font-size:12.5px;color:var(--mute);margin:8px 0 0;line-height:1.45} .rv-comp b{font-family:var(--mono)} .rv-comp em{font-style:italic}
#rv-jr b{font-family:var(--mono)}
@media (max-width:900px){.rv-deux{grid-template-columns:minmax(0,1fr)}.rv-deux .rv-c{margin-bottom:0}}
"""

JS = r"""
(function(){
function rendre(){
  var el = document.getElementById('rv-jr'); if (!el) return;
  var l = +el.getAttribute('data-lundi') * 1000, fin = l + 7 * 86400000, TR = [];
  try { TR = JSON.parse(localStorage.getItem('trades-or') || '[]'); } catch(e){}
  var s = (TR || []).filter(function(t){ return t.t >= l && t.t < fin; });
  if (!s.length) return;
  var clos = s.filter(function(t){ return t.sortie != null && Math.abs(t.entree - t.stop) > 0; });
  var R = clos.map(function(t){ return (t.sortie - t.entree) * t.sens / Math.abs(t.entree - t.stop); });
  var tot = R.reduce(function(a, b){ return a + b; }, 0), g = R.filter(function(x){ return x > 0; }).length;
  var av = clos.filter(function(t){ return t.ctx && t.ctx.ana != null && t.ctx.ana * t.sens >= 10; }).length;
  var co = clos.filter(function(t){ return t.ctx && t.ctx.ana != null && t.ctx.ana * t.sens <= -10; }).length;
  var f = function(x, d){ return (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x).toLocaleString('fr-FR', {minimumFractionDigits: d, maximumFractionDigits: d}); };
  el.innerHTML = '<ul class="rv-jl"><li><b>' + s.length + '</b> trade' + (s.length > 1 ? 's' : '') + ' noté' + (s.length > 1 ? 's' : '') + ', <b>' + clos.length + '</b> clos' +
    (clos.length ? ' : <b class="' + (tot > 0 ? 'up' : tot < 0 ? 'down' : '') + '">' + f(tot, 1) + ' R</b>, ' + g + ' gagnant' + (g > 1 ? 's' : '') + ' sur ' + clos.length : '') + '.</li>' +
    (av + co ? '<li>' + av + ' pris avec le verdict fondamental, ' + co + ' contre lui.</li>' : '') +
    '<li>Le détail et ton profil complet sont dans l’onglet Journal (JRN).</li></ul>';
}
rendre();
window.addEventListener('storage', function(e){ if (e.key === 'trades-or') rendre(); });
document.addEventListener('terminal:maj', rendre);
})();
"""
