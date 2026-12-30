# -*- coding: utf-8 -*-
"""
VUE D'ENSEMBLE
==============

En tête, « À retenir maintenant » : le mouvement du jour et son moteur, le décor (fondamental, régime), ce que dit le plan,
le prochain risque. Puis, rangée par rangée :

  Graphique en direct (large)                           | Décision
  Pourquoi l'or bouge     | Régime de l'or (6 mois)     | Agenda · sessions
  Fil d'actualités (squawk)                             | Marchés · risque, force, Fed
  ---------------------------- barre d'état (données, contrat, marché) ----------------------------
"""

import html
import json
import math
from datetime import timedelta

import numpy as np

import plan as P

JOURS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
MOT = {1: "ACHAT", -1: "VENTE", 0: "RIEN"}
CL = {1: "up", -1: "down", 0: "flat"}


def esc(x):
    return html.escape(str(x), quote=True)


def fr(x, d=2, signe=False, unite=""):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "—"
    s = f"{x:+,.{d}f}" if signe else f"{x:,.{d}f}"
    return s.replace(",", " ").replace(".", ",").replace("-", "−") + unite


def panneau(cle, titre, corps, droite="", aide="", zone=True, cl=""):
    z = f' data-zone="ws-{cle}"' if zone else ""
    return (f'<section class="ws-p ws-{cle} {cl}" aria-label="{esc(titre)}"><header class="ws-h"><span class="ws-t">{esc(titre)}</span>'
            + (f'<span class="ws-i" tabindex="0" data-aide="{esc(aide)}">?</span>' if aide else "")
            + f'<span class="ws-d">{droite}</span></header><div class="ws-b"{z}>{corps}</div></section>')


# ---------------------------------------------------------------------------
# PANNEAUX
# ---------------------------------------------------------------------------

def etat_plan(dz):
    """(mot, classe, sous-titre) de la décision : le même dans le panneau Décision et dans le briefing."""
    o, m = dz.get("ordre"), dz.get("marche") or {}
    if o and dz.get("etat") == "attente":
        return MOT[o["sens"]], CL[o["sens"]], "entrée maintenant, au marché"
    if o:
        return MOT[o["sens"]], CL[o["sens"]], f'position en cours · {fr(o.get("r_latent"), 1, True)} R'
    if not m.get("ouvert", True):
        r = m.get("reouverture")
        return "FERMÉ", "flat", f"{m.get('raison') or 'marché fermé'} · reprise {JOURS[r.weekday()]} {r:%H:%M}" if r else "marché fermé"
    if dz.get("en_retard"):
        return "RIEN", "flat", "données en retard : aucune décision"
    if dz.get("contexte_ok"):
        return "ATTENDRE", "warn", f"{'achat' if dz['sens'] > 0 else 'vente'} en vue, " + ("il manque la cassure" if not any(f[2] == "ko" for f in dz["filtres"]) else "annonce proche")
    return "RIEN", "flat", "pas de trade"


def p_decision(dz, statut, compte, note_ia, R=None):
    o = dz.get("ordre")
    mot, cl, sous = etat_plan(dz)
    fiab = ""
    if statut:      # les vrais chiffres du test, bons et mauvais, à côté du signal
        p_ = statut.get("periodes") or {}
        chiffres = " · ".join(f"{esc(k)} : <b>{fr(v.get('r_moyen'), 2, True)} R</b>" for k, v in p_.items() if v.get("r_moyen") is not None)
        fiab = (f'<a class="dc-fiab" href="#analyse" data-aller="labo" title="Voir le détail du test">Mesuré, par trade · {chiffres} ›</a>')
    ico = {"ok": "✓", "ko": "✕", "wait": "…"}
    nb_ok = sum(1 for f in dz["filtres"] if f[2] == "ok")
    jauge = "".join(f'<i class="j-{s_}" title="{esc(n)}"></i>' for n, _x, s_ in dz["filtres"])
    filtres = "".join(f'<li class="f-{s_}"><i>{ico[s_]}</i><div><b>{esc(n)}</b><span title="{esc(x)}">{esc(x)}</span></div></li>' for n, x, s_ in dz["filtres"])
    h = (f'<div class="dc-v {cl}"><b>{mot}</b><div class="dc-st"><span class="dc-etat">{esc(sous)}</span>'
         f'<div class="dc-jg" aria-label="{nb_ok} conditions sur {len(dz["filtres"])} réunies">{jauge}</div><em>{"Achat" if dz["sens"] > 0 else "Vente"} : {nb_ok}/{len(dz["filtres"])}</em></div></div>'
         f'<ul class="dc-f">{filtres}</ul>')
    if o:
        h += (f'<div class="dc-o"><div><span>Entrée</span><b>{fr(o["entree"])}</b></div><div><span>Stop</span><b class="down">{fr(o["stop"])}</b></div>'
              f'<div><span>Objectif</span><b class="up">{fr(o["objectif"])}</b></div>'
              f'<div><span>Taille</span><b><span id="dz-lots" data-risque="{o["risque"]:.4f}">{fr(o["lots"])}</span> lot</b></div></div>')
        if dz.get("etat") == "attente":
            h += (f'<p class="dc-dist">Valable jusqu\'à {o["expire"]:%H:%M}. Ensuite, c\'est trop tard : on attend la prochaine cassure. '
                  f'Sortie au plus tard 2 séances après l\'entrée.</p>')
        else:
            h += (f'<p class="dc-dist">Entrée du {o["t_sig"]:%d/%m à %H:%M}. Si tu n\'es pas dedans, ne cours pas après le prix. '
                  f'Si tu y es : on ne touche ni au stop ni à l\'objectif.</p>')
    else:
        deb = dz.get("debloque") or []
        if deb:
            h += (f'<div class="dc-deb"><span>Ce qui débloque {"un achat" if dz["sens"] > 0 else "une vente"}{" (tout est nécessaire)" if len(deb) > 1 else ""}</span>'
                  + "".join(f'<p>{esc(x)}</p>' for x in deb) + '</div>')
    if note_ia:
        h += f'<div class="dc-ia"><span>Analyste IA</span><p>{esc(note_ia)}</p></div>'
    h += (f'<div class="ps-verrou" id="jr-verrou" hidden></div>'
          f'<div class="dc-j"><div><span id="jr-auj-k">Aujourd\'hui</span><b id="jr-auj-n" data-plan="{dz["nb_jour"]} / {P.MAX_TRADES_JOUR}">{dz["nb_jour"]} / {P.MAX_TRADES_JOUR}</b></div>'
          f'<div><span>Résultat</span><b id="jr-auj-r" data-plan="{fr(dz["r_jour"], 1, True)} R">{fr(dz["r_jour"], 1, True)} R</b></div>'
          f'<div><span>Risque</span><b>{fr(compte.get("risque_pct", 1), 1)} %</b></div><div><span>Arrêt</span><b>{fr(P.PERTE_MAX_JOUR_R, 0)} R</b></div></div>')
    h += fiab
    return panneau("dec", "Décision", h, f'bougie {dz["maj"]:%H:%M}', "Achat quand le fondamental et la technique sont en hausse, vente quand les deux sont en baisse : régime, moyenne 200 jours, "
                   "pente 4 h et score fondamental du même côté, pas d'annonce proche, puis clôture 1 h au-delà de l'extrême des 20 dernières heures. "
                   "Le panneau montre le sens le plus proche d'être réuni.")


def p_graphique(dz, decision, graph_tv=None):
    t = dz.get("tech")
    if graph_tv:      # graphique TradingView en direct : hors des zones rafraîchies (sinon il se rechargerait toutes les 15 min)
        pied = ""
        if t and not t.get("erreur"):
            puces = "".join(f'<span class="{ {1: "up", -1: "down"}.get(l["tend"], "flat") }">{l["ut"]} {"▲" if l["tend"] > 0 else "▼" if l["tend"] < 0 else "–"}</span>'
                            for l in t["lignes"])
            pied = (f'<div class="gr-tf">{puces}</div><div class="gr-m"><span>RSI 15 {fr(t.get("rsi15"), 0)}</span>'
                    f'<span>RSI 1h {fr(t.get("rsi_h1"), 0)}</span><span>ATR 15 {fr(t.get("atr15"), 1)} $</span></div>')
        return panneau("gr", "XAU/USD · en direct", f'<div class="gr-svg gr-tv">{graph_tv}</div><div class="gr-pied" data-zone="ws-gr-pied">{pied}</div>',
                       '<a href="#analyse" data-aller="technique">zones et structure ›</a>',
                       "Graphique TradingView en direct : tu peux changer l'unité de temps et tracer dessus. Les zones OB / FVG "
                       "sont dans l'écran Technique. En dessous : structure par unité de temps et momentum (contexte).", zone=False)
    if not t or t.get("erreur"):
        return panneau("gr", "XAU/USD · 15 min", '<p class="ws-vide">Graphique indisponible.</p>')
    zones = [z for z in t["zones"] if z["ut"] in ("H1", "H4", "M30")][:6]
    svg = decision.svg_bougies(t["m15"].tail(96), t["ajust"], decision.niveaux_graphique(dz), zones, w=760, h=470,
                               titre="Graphique 15 min avec les zones et les niveaux")
    puces = "".join(f'<span class="{ {1: "up", -1: "down"}.get(l["tend"], "flat") }">{l["ut"]} {"▲" if l["tend"] > 0 else "▼" if l["tend"] < 0 else "–"}</span>'
                    for l in t["lignes"])
    mom = (f'<span>RSI 15 {fr(t.get("rsi15"), 0)}</span><span>RSI 1h {fr(t.get("rsi_h1"), 0)}</span><span>ATR 15 {fr(t.get("atr15"), 1)} $</span>')
    return panneau("gr", "XAU/USD · 15 min", f'<div class="gr-svg">{svg}</div><div class="gr-pied"><div class="gr-tf">{puces}</div><div class="gr-m">{mom}</div></div>',
                   '<a href="#analyse" data-aller="technique">détail ›</a>',
                   "Les 24 dernières heures en bougies de 15 minutes, avec les zones OB / FVG (vert : achat, rouge : vente), "
                   "les sommets et creux H1 / H4 à casser et, s'il existe, l'ordre en cours.")


def p_pourquoi(P_):
    """La dernière séance en vedette (variation, fourchette, moteurs colorés selon leur effet, titre de presse),
    puis les séances précédentes en lignes compactes avec une barre proportionnelle."""
    if not P_:
        return panneau("pq", "Pourquoi l'or bouge", '<p class="ws-vide">Données insuffisantes.</p>')
    X = P_[0]
    cl = "flat" if X["calme"] else ("up" if X["sens"] > 0 else "down")

    def puce(x):
        c = "pos" if x["effet"] > 0 else ("neg" if x["effet"] < 0 else "neu")
        barre = "" if x["explique"] else " pq-contre"
        return (f'<span class="pq-c {c}{barre}" title="{esc(x.get("pourquoi") or "")}'
                f'{"" if x["explique"] else " (mais l’or a fait l’inverse)"}">{esc(x["txt"])}</span>')
    fonda = "".join(puce(x) for x in X["fonda"][:4])
    tech = "".join(f'<span class="pq-c tec {"pos" if s_ > 0 else "neg" if s_ < 0 else "neu"}" title="{esc(d)}">{esc(lib)}</span>'
                   for lib, d, s_ in X["tech"][:2])
    evt = (f'<span class="pq-c evt">◆ {esc(X["evts"][0]["titre"])}</span>' if X.get("evts") else "")
    moteur = next((x for x in X["fonda"] if x["explique"]), None)
    m = X.get("macro") or {}
    part = m.get("part")
    rng = X["haut"] - X["bas"]
    pos = (X["cloture"] - X["bas"]) / rng * 100 if rng > 0 else 50
    titre = X["titres"][0] if X.get("titres") else None
    hero = (f'<div class="pq-h {cl}"><div class="pq-h1"><time>{"Aujourd’hui" if X.get("en_cours") else JOURS[X["date"].weekday()] + " " + X["date"].strftime("%d/%m")}</time>'
            f'<b>{fr(X["pct"], 2, True)} %</b><em>{fr(X["var"], 0, True)} $</em></div>'
            f'<div class="pq-rg" title="fourchette de la séance"><span>{fr(X["bas"], 0)}</span><div><i style="left:{max(0, min(100, pos)):.0f}%"></i></div><span>{fr(X["haut"], 0)}</span></div>'
            + (f'<p class="pq-mot"><span>Moteur principal</span>{esc(moteur["lib"])} : {esc(moteur.get("pourquoi") or "")}</p>' if moteur else "")
            + (f'<div class="pq-part"><span>Taux et dollar expliquent</span><div><i style="width:{max(0, min(100, part * 100)):.0f}%"></i></div><b>{max(0, min(100, round(part * 100)))} %</b></div>'
               if part is not None and part > 0 else "")
            + f'<div class="pq-cs">{fonda}{tech}{evt}</div>'
            + (f'<a class="pq-tt" href="{esc(titre["lien"])}" target="_blank" rel="noopener">« {esc(titre["titre"])} »<small>{esc(titre["source"])}</small></a>' if titre else "")
            + f'<details><summary>explication complète</summary><p>{esc(X["clair"])}</p></details></div>')
    mx = max(abs(Y["pct"]) for Y in P_[1:7]) if len(P_) > 1 else 1
    lig = ""
    for Y in P_[1:7]:
        c_ = "flat" if Y["calme"] else ("up" if Y["sens"] > 0 else "down")
        cause = next((x["lib"] for x in Y["fonda"] if x["explique"]), None) or (Y["evts"][0]["titre"] if Y.get("evts") else None) \
            or (Y["tech"][0][0] if Y.get("tech") else "flux")
        lig += (f'<li class="{c_}" title="{esc(Y["clair"])}"><time>{JOURS[Y["date"].weekday()]} {Y["date"]:%d/%m}</time>'
                f'<div class="pq-b"><i style="width:{abs(Y["pct"]) / (mx or 1) * 100:.0f}%"></i></div><b>{fr(Y["pct"], 2, True)} %</b>'
                f'<span>{esc(cause)}</span></li>')
    corps = hero + (f'<div class="pq-k">Séances précédentes</div><ul class="pq-ls">{lig}</ul>' if lig else "")
    return panneau("pq", "Pourquoi l'or bouge", corps, '<a href="#analyse" data-aller="pourquoi">détail ›</a>',
                   "La dernière séance en détail : ce qui a bougé en même temps que l'or (vert : soutient l'or, rouge : pèse, barré : l'or a fait "
                   "l'inverse), la part expliquée par les taux et le dollar, l'annonce et le titre de presse. Puis les séances précédentes. "
                   "Ce sont des causes probables, pas des certitudes.")


def p_marche(salle, y, f, fw):
    S = salle.sentiment(y, f)
    F = salle.force(y)
    onglets = '<div class="mk-o" role="tablist"><button type="button" data-mk="risque" class="on">Risque</button><button type="button" data-mk="force">Force</button><button type="button" data-mk="fed">Fed</button></div>'
    if S:
        cl = {"RISK-OFF": "down", "RISK-ON": "up", "NEUTRE": "neutre"}[S["etat"]]
        risque = (f'<div class="mk-r"><div class="mk-g">{salle.svg_jauge(S["score"], 220, 156)}<b class="sl-et {cl}">{S["etat"]}</b></div>'
                  f'<div class="mk-h">{salle.svg_histo(S["hist"], 460, 150)}</div></div>'
                  f'<div class="mk-c"><span class="mk-ct">Ce qui fait le score</span>'
                  + "".join(f'<div class="mk-cl"><span>{salle.esc(k)}</span><div class="mk-cb"><i class="{"up" if z > 0 else "down"}" '
                            f'style="{"left:50%" if z > 0 else "right:50%"};width:{min(50, abs(z) / 3 * 50):.0f}%"></i></div>'
                            f'<b class="{"up" if z > 0 else "down"}">{"+" if z > 0 else "−"}{abs(z):.1f}</b></div>'
                            for k, z in sorted(S["comp"].items(), key=lambda x: -abs(x[1])))
                  + f'<p>{salle.esc(S["lecture"])}</p></div>')
    else:
        risque = '<p class="ws-vide">Données insuffisantes.</p>'
    force = "".join(f'<div class="sl-fv" data-fen="{k}"{"" if k == "1m" else " hidden"}>{salle.svg_force(L, 640, 250)}</div>' for k, L in (F or {}).items())
    force = ((f'<div class="sl-btns">' + "".join(f'<button type="button" data-fen="{k}" class="{"on" if k == "1m" else ""}">{k.upper()}</button>' for k in (F or {}))
              + f'</div>{force}') if F else '<p class="ws-vide">Données insuffisantes.</p>')
    if fw and fw.get("reunions"):
        fed = salle.lignes_fed(fw)
    else:
        fed = '<p class="ws-vide">Futures fed funds indisponibles.</p>'
    corps = (f'{onglets}<div class="mk-v sl-p-nu" data-mk="risque">{risque}</div><div class="mk-v sl-p-nu" data-mk="force" hidden>{force}</div>'
             f'<div class="mk-v" data-mk="fed" hidden>{fed}</div>')
    droite = (f'<b class="sl-et {cl}">{S["score"]:.0f}</b>' if S else "")
    return panneau("mk", "Marchés · risque, force, Fed", corps, droite,
                   "Risque : score de 0 (peur) à 100 (appétit pour le risque) sur 7 marchés. Force : performance comparée de l'or et des marchés "
                   "qui le font bouger. Fed : probabilités de décision à chaque réunion.")


def p_agenda(cal, now):
    prochaine = next((e for e in cal or [] if e.get("impact") == "High" and e.get("date") and e["date"] >= now - timedelta(minutes=30)), None)
    h = ""
    if prochaine:
        d = prochaine["date"]
        h += (f'<div class="ag-n"><span>Prochaine annonce forte</span><b>{esc(prochaine["titre"])}</b>'
              f'<em>{JOURS[d.weekday()]} {d:%d/%m %H:%M} · prévu {esc(prochaine.get("prevision") or "—")} · précédent {esc(prochaine.get("precedent") or "—")}</em>'
              f'<i>pas d\'entrée {d - timedelta(minutes=P.NEWS_MIN):%H:%M} – {d + timedelta(minutes=P.NEWS_MIN):%H:%M}</i></div>')
    lst = [e for e in cal or [] if e.get("date") is not None and now - timedelta(hours=12) <= e["date"] <= now + timedelta(days=2)][:12]
    lig = "".join(f'<tr class="{"passe" if e["date"] <= now else ""}"><td>{JOURS[e["date"].weekday()]} {e["date"]:%H:%M}</td>'
                  f'<td><i class="{"fort" if e["impact"] == "High" else ""}"></i>{esc(e["titre"])}</td><td class="num">{esc(e.get("reel") or e.get("prevision") or "—")}</td></tr>'
                  for e in lst)
    h += f'<table class="ag-t">{lig}</table>' if lig else '<p class="ws-vide">Rien dans les deux prochains jours.</p>'
    h += ('<div class="mh" id="mh"><div class="mh-l" id="mh-l"></div><p class="sl-sous" id="mh-info"></p></div>')
    return panneau("ag", "Agenda · sessions", h, '<a href="#analyse" data-aller="annonces">agenda ›</a>',
                   "Annonces américaines d'impact moyen et fort (point doré : fort), puis les sessions de marché à l'heure de Paris.")


def barre_etat(sante_html):
    return f'<footer class="ws-etat" data-zone="ws-etat">{sante_html}</footer>'


IMPLIQUE = {"hausse": "les achats ont gagné depuis 2022, vendre contre la tendance a perdu",
            "baisse": "le terminal cherche des ventes sur cassure ; acheter les replis est le piège",
            "range": "les cassures échouent souvent, vendre a perdu depuis 2022 : prudence",
            "transition": "depuis 2022, les achats y ont plutôt gagné et les ventes perdu"}


def briefing(a, dz, cal, now):
    """« À retenir maintenant » : quatre phrases qui répondent aux vraies questions du trader
    (qu'est-ce qui se passe, dans quel décor, que dit mon plan, quel est le prochain risque), plus trois repères chiffrés."""
    P_ = a.get("pourquoi") or []
    X = P_[0] if P_ else None
    R = a.get("regime_or")
    A = a.get("recherche")
    pts = []
    # 1. le mouvement
    if X:
        sens = "monte" if X["pct"] > 0.05 else ("baisse" if X["pct"] < -0.05 else "est stable")
        mot = next((x for x in X["fonda"] if x["explique"]), None)
        quand = "aujourd'hui" if X.get("en_cours") else f'le {JOURS[X["date"].weekday()]} {X["date"]:%d/%m}'
        pts.append(("mvt", f'<b>L\'or {sens}</b> {quand} ({fr(X["pct"], 2, True)} %, {fr(X["var"], 0, True)} $)'
                    + (f' — moteur principal : <b>{esc(mot["lib"])}</b>.' if mot else " — pas de moteur macro net : flux ou technique.")))
    # 2. le décor
    dec = []
    if A:
        dec.append(f'fondamental <b>{esc(A["label"].lower())}</b> ({fr(A["score"], 0, True)} / 100)')
    if R:
        dec.append(f'régime <b>{esc(R["lib"].lower())}</b> depuis {R["jours"]} séance{"s" if R["jours"] > 1 else ""}')
    if dec:
        pts.append(("dec", "Décor : " + ", ".join(dec) + (f' — {IMPLIQUE[R["regime"]]}.' if R else ".")))
    # 3. la décision
    o = dz.get("ordre")
    nb_ok = sum(1 for f_ in dz["filtres"] if f_[2] == "ok")
    mot_plan, cl_plan, sous_plan = etat_plan(dz)
    if o:
        pts.append(("plan", f'Décision : <b class="{cl_plan}">{mot_plan}</b> ({esc(sous_plan)}) — entrée {fr(o["entree"])}, stop {fr(o["stop"])}, '
                    f'objectif {fr(o["objectif"])}.'))
    else:
        deb = dz.get("debloque") or []
        etat = {"RIEN": "<b>pas de trade</b>", "FERMÉ": f"<b>marché fermé</b> ({esc(sous_plan)})", "ATTENDRE": '<b class="warn">attendre</b>'}[mot_plan]
        reste = f" (et {len(deb) - 1} autre{'s' if len(deb) > 2 else ''} condition{'s' if len(deb) > 2 else ''})" if len(deb) > 1 else ""
        pts.append(("plan", f"Décision : {etat} ({"achat" if dz["sens"] > 0 else "vente"} : {nb_ok}/{len(dz["filtres"])} conditions)" + (f" — {esc(deb[0][0].lower() + deb[0][1:].rstrip('.'))}{reste}." if deb else ".")))
    # 4. le prochain risque
    pro = next((e for e in cal or [] if e.get("impact") == "High" and e.get("date") and e["date"] >= now - timedelta(minutes=30)), None)
    risque = []
    if pro:
        d = pro["date"]
        risque.append(f'prochaine annonce forte <b>{esc(pro["titre"])}</b> {JOURS[d.weekday()]} {d:%H:%M} '
                      f'(pas d\'entrée {d - timedelta(minutes=P.NEWS_MIN):%H:%M}–{d + timedelta(minutes=P.NEWS_MIN):%H:%M})')
    if R and R["vol"] >= 1.3:
        risque.append(f'volatilité <b>{esc(R["vol_lib"])}</b> ({fr(R["vol"], 1)}× la normale) : stop plus large, position plus petite')
    if risque:
        pts.append(("risk", "À surveiller : " + " ; ".join(risque) + "."))
    li = "".join(f'<li class="br-{k}">{t}</li>' for k, t in pts)
    # repères chiffrés
    rep = [("Aujourd'hui", f'{fr(X["pct"], 2, True)} %' if X else "—", ("up" if X["pct"] > 0 else "down") if X and abs(X["pct"]) > 0.05 else "flat",
            f'{fr(X["bas"], 0)} – {fr(X["haut"], 0)}' if X else "", "pourquoi"),
           ("Décision", mot_plan, cl_plan, f"{sous_plan} · {nb_ok}/{len(dz['filtres'])}", "suivi"),
           ("Prochaine annonce", f'{pro["date"]:%H:%M}' if pro else "—", "flat",
            (f'{JOURS[pro["date"].weekday()]} · {pro["titre"]}' if pro else "rien d'important"), "annonces")]
    cartes = "".join(f'<a class="br-c {c}" href="#analyse" data-aller="{cible}"><span>{esc(k)}</span><b>{esc(val)}</b><small>{esc(sous)}</small></a>'
                     for k, val, c, sous, cible in rep)
    return (f'<section class="br" aria-label="À retenir maintenant"><div class="br-g"><h2>À retenir maintenant</h2><ul>{li}</ul></div>'
            f'<div class="br-cs">{cartes}</div></section>')


def bloc(a, data, ajust, compte, statut, note_ia, echelle, sante_html, salle, decision, squawk_html, now, graph_tv=None, pouls=""):
    """Vue d'ensemble : un briefing en tête (à retenir maintenant), puis le graphique et la décision côte à côte,
    puis pourquoi l'or bouge, les niveaux et l'agenda, puis les marchés et le fil d'actualités. La page défile."""
    dz = a.get("decision")
    if not dz or dz.get("erreur"):
        return ""
    y, f = data["yahoo"], data["fred"]
    import regime
    rg = panneau("rg", "Régime de l'or · 6 mois", regime.panneau_accueil(dz["jours"], ajust, a.get("regime_or")),
                 '<a href="#analyse" data-aller="tendance">détail ›</a>',
                 "Le prix des 6 derniers mois avec ses moyennes 50 et 200 jours. Le fond coloré montre le régime de chaque séance : "
                 "vert tendance haussière, rouge tendance baissière, bleu range, gris transition. Une lecture du passé récent, pas une prévision.")
    return (f'<div class="vo" id="ws">'
            f'<div class="vo-br" data-zone="ws-brief">{briefing(a, dz, data.get("cal"), now)}</div>'
            + (f'<div class="vo-gf" data-zone="ws-gf">{regime.garde_fou(a.get("regime_or"), compact=True, dz=dz)}</div>' if a.get("regime_or") else "")
            + (f'<div class="vo-pl" data-zone="ws-pouls">{pouls}</div>' if pouls else "") +
            f'<div class="vo-gr">{p_graphique(dz, decision, graph_tv)}</div>'
            f'<div class="vo-dec">{p_decision(dz, statut, compte, note_ia, a.get("regime_or"))}</div>'
            f'<div class="vo-pq">{p_pourquoi(a.get("pourquoi"))}</div>'
            f'<div class="vo-niv">{rg}</div>'
            f'<div class="vo-ag">{p_agenda(data.get("cal"), now)}</div>'
            f'<div class="vo-sq ws-c1"><div class="ws-sq" data-zone="ws-sq">{squawk_html}</div></div>'
            f'<div class="vo-mk">{p_marche(salle, y, f, a.get("fedwatch"))}</div>'
            f'</div>{barre_etat(sante_html)}')


CSS = """
/* Poste de travail plein écran */
#tab-accueil{padding-top:8px}
.ws{--hws:calc(100vh - var(--haut-barre,57px) - 58px - 44px - var(--haut-fil,0px));display:grid;gap:8px;height:var(--hws);min-height:560px;
  grid-template-columns:minmax(0,1fr) minmax(0,1.05fr) minmax(0,1.45fr) minmax(0,1fr);grid-template-rows:minmax(0,1fr)}
.ws>div{display:grid;gap:8px;min-height:0;min-width:0}
.ws-c1{grid-template-rows:minmax(0,1fr)} .ws-c2{grid-template-rows:minmax(0,1.05fr) minmax(0,1fr)}
.ws-c3{grid-template-rows:minmax(0,1.1fr) minmax(0,1fr)} .ws-c4{grid-template-rows:minmax(0,1.15fr) minmax(0,1fr)}
.ws-p{position:relative;display:flex;flex-direction:column;min-height:0;background:linear-gradient(180deg,#0d0f13,#090a0d);
  border:1px solid var(--line);border-radius:2px;padding:0;overflow:hidden}
.ws-p::before,.ws-p::after{content:"";position:absolute;width:10px;height:10px;border-color:var(--brass);border-style:solid;opacity:.75;pointer-events:none;z-index:2}
.ws-p::before{top:-1px;left:-1px;border-width:1px 0 0 1px} .ws-p::after{bottom:-1px;right:-1px;border-width:0 1px 1px 0}
.ws-h{flex:none;display:flex;align-items:center;gap:8px;padding:7px 10px;border-bottom:1px solid var(--band2);background:rgba(255,255,255,.03)}
.ws-t{font:700 11.5px var(--titre);letter-spacing:.16em;text-transform:uppercase;color:var(--brass);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ws-t::before{content:"◆ ";font-size:8px;vertical-align:2px}
.ws-i{flex:none;font:600 9.5px var(--mono);color:var(--mute);border:1px solid var(--line);border-radius:50%;width:14px;height:14px;display:inline-flex;align-items:center;justify-content:center;cursor:help;position:relative}
.ws-i:hover::after,.ws-i:focus::after{content:attr(data-aide);position:absolute;top:20px;left:-10px;z-index:30;width:260px;padding:8px 10px;background:#12151b;
  border:1px solid var(--brass);color:var(--ink);font:500 12px/1.45 var(--text);letter-spacing:0;text-transform:none;white-space:normal}
.ws-d{margin-left:auto;font:500 11px var(--mono);color:var(--mute);white-space:nowrap} .ws-d a{color:var(--brass);text-decoration:none}
.ws-b{flex:1;min-height:0;overflow-y:auto;overflow-x:hidden;padding:8px 10px;scrollbar-width:thin;scrollbar-color:#2a2f3a transparent}
.ws-b::-webkit-scrollbar{width:6px} .ws-b::-webkit-scrollbar-thumb{background:#2a2f3a}
.ws-vide{color:var(--mute);font-size:12.5px}
/* squawk dans la grille */
.ws-sq .sq-f button{padding:2px 6px;font-size:10px}
.contenu:has(#tab-accueil:not([hidden]))>[data-zone="sources"]{display:none}
.contenu:has(#tab-accueil:not([hidden])){max-width:none}
.ws-sq{display:grid;grid-template-rows:minmax(0,1fr);min-height:0}
.ws-sq>.sl-p{position:relative;display:flex;flex-direction:column;min-height:0;background:linear-gradient(180deg,#0d0f13,#090a0d);border:1px solid var(--line);border-radius:2px;padding:0;overflow:hidden}
.ws-c1 .sl-h{flex:none;margin:0;padding:7px 10px;background:rgba(255,255,255,.03)} .ws-c1 .sq-f{flex:none;padding:6px 10px 0}
.ws-c1 .sq-l{flex:1;min-height:0;max-height:none;padding:0 10px} .ws-c1 .sl-squawk{min-height:0}
/* décision */
.dc-v{display:flex;align-items:center;gap:12px;margin-bottom:8px}
.dc-v>b{font:700 44px/1 var(--titre);letter-spacing:.02em} .dc-v.up>b{color:var(--up);text-shadow:0 0 18px rgba(47,210,125,.35)}
.dc-v.down>b{color:var(--down);text-shadow:0 0 18px rgba(255,90,95,.35)} .dc-v.flat>b{color:var(--steel)} .dc-v.warn>b{color:var(--amber);font-size:34px} .br-c.warn b,.br b.warn{color:var(--amber)}
.dc-st{display:flex;flex-direction:column;gap:5px;flex:1;min-width:0}
.dc-etat{align-self:flex-start;font:700 10.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;padding:2px 8px;border:1px solid var(--line);color:var(--steel);background:#101217}
.dc-v.up .dc-etat{color:var(--up);border-color:rgba(47,210,125,.45);background:rgba(47,210,125,.08)}
.dc-v.down .dc-etat{color:var(--down);border-color:rgba(255,90,95,.45);background:rgba(255,90,95,.08)}
.dc-jg{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:3px;max-width:190px}
.dc-jg i{height:6px;background:#22262e} .dc-jg .j-ok{background:var(--up)} .dc-jg .j-ko{background:var(--down)} .dc-jg .j-wait{background:#3a3f4a}
.dc-st em{font:600 11px var(--mono);font-style:normal;color:var(--mute)}
.ws-tag{align-self:flex-start;font:700 9.5px var(--mono);letter-spacing:.08em;border:1px solid currentColor;padding:1px 5px} .ws-tag.warn{color:var(--amber)}
.dc-f{list-style:none;margin:0 0 8px;padding:0;display:flex;flex-direction:column;gap:3px}
.dc-f li{display:grid;grid-template-columns:20px minmax(0,1fr);align-items:start;gap:8px;font-size:12px;padding:4px 0;border-bottom:1px solid var(--band2)}
.dc-f i{font-style:normal;font:700 10px var(--mono);display:flex;align-items:center;justify-content:center;width:18px;height:18px;border-radius:50%;border:1px solid currentColor;margin-top:1px}
.dc-f div{display:grid;grid-template-columns:86px minmax(0,1fr);gap:6px;min-width:0;align-items:baseline} .dc-f b{font-weight:600;font-size:12.5px}
.dc-f span{color:var(--mute);font-size:11.5px;line-height:1.35;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.dc-f .f-ok i{color:var(--up);background:rgba(47,210,125,.1)} .dc-f .f-ko i{background:rgba(255,90,95,.1)}
.dc-fiab{display:block;margin-top:8px;font:500 10.5px var(--mono);color:var(--mute);text-decoration:none;letter-spacing:.02em}
.dc-fiab:hover{color:var(--brass)}
.dc-f .f-ok i .dc-f .f-ko i,.dc-f .f-ko b{color:var(--down)} .dc-f .f-wait i,.dc-f .f-wait b{color:var(--mute)}
.dc-deb,.dc-ia{border-left:2px solid var(--brass);padding:4px 8px;margin-bottom:8px;background:rgba(255,255,255,.04)}
.dc-ia{border-left-color:#cfcfd4;background:rgba(255,255,255,.05)}
.dc-deb span,.dc-ia span{font:700 9.5px var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--brass)} .dc-ia span{color:#ffffff}
.dc-deb p,.dc-ia p{margin:2px 0 0;font-size:12.5px;line-height:1.45}
.dc-o{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:4px;margin-bottom:6px}
.dc-o div{display:flex;flex-direction:column;background:#101217;border:1px solid var(--band2);padding:4px 6px} .dc-o span{font-size:10px;color:var(--mute)} .dc-o b{font:700 13px var(--mono)}
.dc-dist{margin:0 0 6px;font:500 11.5px var(--mono);color:var(--mute)}
.dc-j{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px;border-top:1px solid var(--line);padding-top:6px}
.dc-j div{display:flex;flex-direction:column} .dc-j span{font:600 9.5px var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--mute)} .dc-j b{font:700 13px var(--mono)}
/* graphique */
.ws-gr .ws-b{display:flex;flex-direction:column;padding:6px 8px;overflow:hidden}
.gr-svg{flex:1;min-height:0;display:flex;overflow:hidden} .gr-svg svg{width:100%;height:100%;display:block;min-width:0!important}
.gr-tv>.tv{flex:1;min-width:0;min-height:0} .ws-gr .ws-b:has(.gr-tv){padding:0} .ws-gr .ws-b:has(.gr-tv) .gr-pied{padding:6px 8px}
.gr-pied{flex:none;display:flex;justify-content:space-between;gap:8px;padding-top:6px;font:600 11px var(--mono)}
.gr-tf,.gr-m{display:flex;gap:8px;flex-wrap:wrap} .gr-m{color:var(--mute)}
.gr-tf .up{color:var(--up)} .gr-tf .down{color:var(--down)} .gr-tf .flat{color:var(--mute)}
/* pourquoi */
.pq-h{padding:2px 0 8px;border-bottom:1px solid var(--line);margin-bottom:6px}
.pq-h1{display:flex;align-items:baseline;gap:10px}
.pq-h1 time{font:700 11px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--mute)}
.pq-h1 b{font:700 30px/1.1 var(--titre);letter-spacing:.02em} .pq-h1 em{font:600 13px var(--mono);font-style:normal;color:var(--mute)}
.pq-h.up .pq-h1 b{color:var(--up)} .pq-h.down .pq-h1 b{color:var(--down)} .pq-h.flat .pq-h1 b{color:var(--steel)}
.pq-rg{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:8px;align-items:center;margin:6px 0 8px;font:500 10.5px var(--mono);color:var(--mute)}
.pq-rg>div{position:relative;display:block;width:100%;min-width:60px;height:4px;background:linear-gradient(90deg,rgba(255,90,95,.45),#2a2f3a 50%,rgba(47,210,125,.45))}
.pq-rg>div>i{position:absolute;top:-4px;width:3px;height:12px;background:var(--ink);transform:translateX(-50%)}
.pq-mot{margin:0 0 6px;font-size:12.5px;line-height:1.4;color:var(--ink)} .pq-mot span,.pq-part span,.pq-k{display:block;font:700 9.5px var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--brass);margin-bottom:2px}
.pq-part{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 8px;align-items:center;margin-bottom:6px} .pq-part span{grid-column:1/-1;margin:0}
.pq-part div{height:5px;background:#22262e} .pq-part div i{display:block;height:100%;background:var(--brass)} .pq-part b{font:700 12px var(--mono)}
.pq-cs{display:flex;flex-wrap:wrap;gap:4px;margin:4px 0}
.pq-c{font:600 10.5px var(--text);padding:2px 7px;border:1px solid var(--line);color:var(--steel);background:#101217}
.pq-c.pos{color:var(--up);border-color:rgba(47,210,125,.4);background:rgba(47,210,125,.07)} .pq-c.neg{color:var(--down);border-color:rgba(255,90,95,.4);background:rgba(255,90,95,.07)}
.pq-c.pq-contre{opacity:.75;border-style:dashed} .pq-c.pq-contre::before{content:"contre · ";color:var(--mute)} .pq-c.evt{color:#ffffff;border-color:rgba(255,255,255,.4)} .pq-c.tec{border-style:dashed}
.pq-tt{display:block;margin-top:6px;font-size:12px;line-height:1.4;color:var(--steel);text-decoration:none;border-left:2px solid var(--line);padding-left:8px}
.pq-tt:hover{color:var(--ink);border-left-color:var(--brass)} .pq-tt small{display:block;font-size:10.5px;color:var(--mute)}
.pq-h details summary{font:600 10.5px var(--mono);color:var(--brass);cursor:pointer;margin-top:6px;list-style:none} .pq-h details summary::before{content:"› "}
.pq-h details p{margin:4px 0 0;font-size:12px;line-height:1.45;color:var(--ink)}
.pq-k{margin:2px 0 4px}
.pq-ls{list-style:none;margin:0;padding:0}
.pq-ls li{display:grid;grid-template-columns:70px minmax(40px,1fr) 58px minmax(0,1.3fr);gap:8px;align-items:center;padding:4px 0;border-bottom:1px solid var(--band2);font-size:11.5px}
.pq-ls time{font:600 10.5px var(--mono);color:var(--mute);text-transform:uppercase}
.pq-b{height:6px;background:#15181e} .pq-b i{display:block;height:100%}
.pq-ls li.up .pq-b i{background:var(--up)} .pq-ls li.down .pq-b i{background:var(--down)} .pq-ls li.flat .pq-b i{background:#4a4f5a}
.pq-ls b{font:700 12px var(--mono);text-align:right} .pq-ls li.up b{color:var(--up)} .pq-ls li.down b{color:var(--down)} .pq-ls li.flat b{color:var(--steel)}
.pq-ls span{color:var(--mute);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
/* marchés */
.mk-o{display:flex;gap:3px;margin-bottom:8px} .mk-o button{font:700 10.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;padding:3px 10px;border-radius:2px;background:transparent;border:1px solid var(--line);color:var(--mute)}
.mk-o button.on{background:var(--brass);border-color:var(--brass);color:#000000}
.mk-r{display:grid;grid-template-columns:minmax(120px,36%) minmax(0,1fr);gap:10px;align-items:center}
.mk-g{display:flex;flex-direction:column;align-items:center} .mk-g svg{width:100%;max-width:190px;height:auto}
.ws-mk .sl-btns{margin-bottom:6px}
.mk-c{margin-top:10px;border-top:1px solid var(--band2);padding-top:8px}
.mk-ct{display:block;font:700 9.5px var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--mute);margin-bottom:5px}
.mk-cl{display:grid;grid-template-columns:150px minmax(0,1fr) 38px;align-items:center;gap:8px;font-size:11.5px;padding:2px 0}
.mk-cl span{color:var(--steel);white-space:nowrap;overflow:hidden;text-overflow:ellipsis} .mk-cl b{font:600 11px var(--mono);text-align:right}
.mk-cb{position:relative;height:6px;background:#15181e} .mk-cb::after{content:"";position:absolute;left:50%;top:-2px;bottom:-2px;border-left:1px solid #3a404c}
.mk-cb i{position:absolute;top:0;bottom:0} .mk-cb i.up{background:var(--up)} .mk-cb i.down{background:var(--down)}
.mk-c p{margin:8px 0 0;font-size:12px;line-height:1.45;color:var(--mute)}
/* agenda */
.ag-n{border:1px solid var(--line);background:#101217;padding:7px 9px;margin-bottom:8px;display:flex;flex-direction:column;gap:2px}
.ag-n span{font:700 9.5px var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--brass)} .ag-n b{font:700 14px var(--text)}
.ag-n em{font-style:normal;font-size:11.5px;color:var(--mute)} .ag-n i{font-style:normal;font:600 11px var(--mono);color:var(--amber)}
.ag-t{width:100%;border-collapse:collapse;font-size:11.5px;margin-bottom:10px} .ag-t td{padding:4px 2px;border-bottom:1px solid var(--band2)}
.ag-t td:first-child{font:600 10.5px var(--mono);color:var(--mute);white-space:nowrap;width:70px} .ag-t td.num{text-align:right;font-family:var(--mono)}
.ag-t i{display:inline-block;width:6px;height:6px;border-radius:50%;background:#2a2f3a;margin-right:6px;vertical-align:1px} .ag-t i.fort{background:var(--brass)}
.ag-t tr.passe td{color:#5c606b}
/* niveaux */
.ws-niv .dx-ech{border:0;background:none;padding:0} .ws-niv .dx-opts button{white-space:normal;text-align:left} .ws-niv .dx-ech>.ps-tete{display:none}
.ws-niv .dx-ech::before,.ws-niv .dx-ech::after{display:none}
/* barre d'état */
.ws-etat{display:flex;align-items:center;gap:14px;margin-top:8px;padding:6px 10px;border:1px solid var(--line);background:#090a0d;font:500 11px var(--mono);color:var(--mute);min-height:30px;overflow:hidden}
.ws-etat .dx-sante{display:flex;gap:6px 18px;border:0;background:none;padding:0;margin:0;font:500 11px var(--mono);flex-wrap:wrap;white-space:nowrap;min-width:0;flex:1}
.ws-etat .dx-sante span{flex:none} .ws-etat .dx-sante i{flex:none}
.ws-src{margin-left:auto;white-space:nowrap}
/* v16 : vue d'ensemble en rangées (briefing, graphique + décision, contexte, marchés + fil) */
.vo{display:grid;gap:10px;grid-template-columns:repeat(12,minmax(0,1fr))}
.vo>div{min-width:0;display:grid;min-height:0}
.vo section{margin:0}
.vo-br,.vo-pl,.vo-gf{grid-column:1/-1} .vo-pl .pl{margin:0}
.vo-gr{grid-column:span 8;height:560px} .vo-dec{grid-column:span 4;height:560px}
.vo-pq,.vo-niv,.vo-ag{grid-column:span 4;height:460px}
.vo-sq{grid-column:span 7;height:440px} .vo-mk{grid-column:span 5;height:440px}
.vo .ws-sq{height:100%}
.br{display:grid;grid-template-columns:minmax(0,1.9fr) minmax(0,1fr);gap:10px;border:1px solid var(--line);border-left:3px solid var(--brass);
  background:linear-gradient(180deg,#0e1117,#0a0b0f);padding:14px 16px}
.br h2{margin:0 0 8px;font:700 12px var(--titre);letter-spacing:.16em;text-transform:uppercase;color:var(--brass)}
.br ul{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:7px}
.br li{position:relative;padding-left:16px;font-size:14px;line-height:1.5;color:var(--steel)}
.br li::before{content:"";position:absolute;left:0;top:8px;width:7px;height:7px;border-radius:50%;background:var(--brass)}
.br li b{color:var(--ink)} .br li b.up{color:var(--up)} .br li b.down{color:var(--down)}
.br li.br-risk::before{background:var(--amber)} .br li.br-plan::before{background:#ffffff}
.br-cs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;align-content:start}
.br-c{display:flex;flex-direction:column;gap:3px;padding:10px 12px;border:1px solid var(--line);border-top:2px solid #3a3f4a;background:#0b0d11;text-decoration:none;color:var(--ink);min-width:0}
.br-c:hover{border-color:var(--brass)}
.br-c span{font:600 9.5px var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--mute)}
.br-c b{font:700 22px var(--titre);letter-spacing:.03em;white-space:nowrap}
.br-c small{font-size:11.5px;color:var(--mute);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.br-c.up{border-top-color:var(--up)} .br-c.up b{color:var(--up)} .br-c.down{border-top-color:var(--down)} .br-c.down b{color:var(--down)}
@media (max-width:1300px){.br{grid-template-columns:minmax(0,1fr)}.vo-gr,.vo-dec{grid-column:1/-1}.vo-dec{height:auto;max-height:640px}
  .vo-pq,.vo-niv,.vo-ag{grid-column:span 6}.vo-ag{grid-column:1/-1;height:auto;max-height:520px}.vo-sq,.vo-mk{grid-column:1/-1}}
@media (max-width:760px){.vo>div{grid-column:1/-1!important;height:auto!important;max-height:none}.vo-gr{height:380px!important}
  .vo-sq{height:520px!important;order:9}.vo-mk{order:8}.vo-dec{order:-1}.vo-br{order:-2}.vo-gf{order:-1}.br-cs{grid-template-columns:repeat(3,minmax(0,1fr))}.br-c b{font-size:17px}}
/* écrans plus petits : la grille repasse en colonnes qui défilent avec la page */
@media (max-width:1440px){.ws{grid-template-columns:minmax(0,1fr) minmax(0,1fr) minmax(0,1.3fr) minmax(0,.95fr)}
  .dc-v>b{font-size:36px}}
@media (max-width:1100px),(max-height:620px){.ws{height:auto;grid-template-columns:minmax(0,1fr) minmax(0,1fr);grid-template-rows:auto}
  .ws>div{grid-template-rows:auto} .ws-p{height:auto;max-height:640px} .ws-gr{height:460px!important;max-height:none!important}
  .ws-c1{grid-column:1/-1} .ws-sq>.sl-p{max-height:420px}}
@media (max-width:760px){.ws{grid-template-columns:minmax(0,1fr)} .ws-c1{order:9} .mk-r{grid-template-columns:minmax(0,1fr)} .ws-gr{height:360px!important}
  .ws-etat{flex-wrap:wrap}.ws-etat .dx-sante{flex-wrap:wrap;white-space:normal}.ws-src{margin-left:0}}
"""

JS = r"""
(function(){
document.addEventListener('click', function(ev){
  var b = ev.target.closest && ev.target.closest('.mk-o button'); if (!b) return;
  var k = b.getAttribute('data-mk'), p = b.closest('.ws-p');
  p.querySelectorAll('.mk-o button').forEach(function(x){ x.classList.toggle('on', x === b); });
  p.querySelectorAll('.mk-v').forEach(function(v){ v.hidden = v.getAttribute('data-mk') !== k; });
});
})();
"""
