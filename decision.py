# -*- coding: utf-8 -*-
"""
MOTEUR DE DÉCISION EN DIRECT : ACHAT, VENTE ou RIEN, avec l'ordre prêt à passer
==============================================================================

Applique les règles de strategie.py (le même fichier que le test final, backtest/test_final.py) aux bougies 1 h du
terminal. Une seule réponse en haut de la page :
  - ACHAT ou VENTE : la cassure vient d'avoir lieu (entrée au marché) ou une position de la stratégie est en cours ;
  - ATTENDRE : les conditions sont réunies, il manque la cassure ;
  - RIEN : les conditions ne sont pas réunies, avec ce qui les débloquerait.
Achat quand le fondamental et la technique sont en hausse, vente quand les deux sont en baisse.
La structure par unité de temps et les zones (plan.py) restent affichées dans l'écran Technique, comme contexte.
"""

import html
import json
from datetime import date, timedelta

import numpy as np
import pandas as pd

import plan as P
import regime as RG
import strategie as ST

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None

FLECHE = {1: "▲", -1: "▼", 0: "–"}
RETARD_MAX_MIN = 50      # bougie 15 min terminée depuis plus longtemps alors que le marché est ouvert : données en retard
MOT_SENS = {1: "ACHAT", -1: "VENTE", 0: "RIEN"}
RETARD_SOURCE_MIN = 20    # au-delà, une bougie 1 h est considérée comme complète même sans bougie suivante
ECART_USD = 0.50         # écart achat-vente supposé pour rejouer la stratégie sur les bougies du terminal


def esc(x):
    return html.escape(str(x), quote=True)


def fr(x, d=2, signe=False):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "n.d."
    s = f"{x:+,.{d}f}" if signe else f"{x:,.{d}f}"
    return s.replace(",", " ").replace(".", ",").replace("-", "−")


def heure(t_horloge):
    return P.depuis_horloge(t_horloge).strftime("%H:%M")


# ---------------------------------------------------------------------------
# DONNÉES
# ---------------------------------------------------------------------------

def _paques(an):
    a, b, c = an % 19, an // 100, an % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * k) // 451
    x = h + k - 7 * m + 114
    return date(an, x // 31, x % 31 + 1)


def jours_speciaux(an):
    """Calendrier du COMEX (heure de New York) : ({jours sans séance}, {jour: heure de fermeture anticipée})."""
    def nieme(mois, jour_sem, n):
        d = date(an, mois, 1)
        return d + timedelta(days=(jour_sem - d.weekday()) % 7 + 7 * (n - 1))
    noel, an1 = date(an, 12, 25), date(an, 1, 1)
    fermes = {_paques(an) - timedelta(days=2)}
    fermes.add(noel - timedelta(days=1) if noel.weekday() == 5 else noel + timedelta(days=1) if noel.weekday() == 6 else noel)
    if an1.weekday() != 5:
        fermes.add(an1 + timedelta(days=1) if an1.weekday() == 6 else an1)
    tg = nieme(11, 3, 4)
    memorial = date(an, 5, 31) - timedelta(days=date(an, 5, 31).weekday())
    courts = {d: 14.5 for d in (nieme(1, 0, 3), nieme(2, 0, 3), memorial, nieme(9, 0, 1), tg)}
    for d in (date(an, 6, 19), date(an, 7, 4)):
        courts[d - timedelta(days=1) if d.weekday() == 5 else d + timedelta(days=1) if d.weekday() == 6 else d] = 14.5
    for d in (tg + timedelta(days=1), date(an, 12, 24)):
        if d.weekday() < 5 and d not in fermes:
            courts[d] = 13.75
    return fermes, courts


def _cote(ny):
    """L'or cote-t-il à cet instant ? (heure de New York) Renvoie (ouvert, raison)."""
    fermes, courts = jours_speciaux(ny.year)
    j, h, d = ny.weekday(), ny.hour + ny.minute / 60, ny.date()
    if (j == 4 and h >= 17) or j == 5 or (j == 6 and h < 18):
        return False, "week-end"
    if d in fermes and h < 18:
        return False, "jour férié"
    if h >= 18 and d + timedelta(days=1) in (fermes | (jours_speciaux(ny.year + 1)[0] if d.month == 12 else set())):
        return False, "jour férié"
    if d in fermes and j == 4:
        return False, "jour férié"
    if d in courts and courts[d] <= h < 18:
        return False, "jour férié américain"
    if 17 <= h < 18:
        return False, "pause quotidienne"
    return True, None


def etat_marche(maintenant):
    """L'or cote du dimanche 18 h au vendredi 17 h (heure de New York), avec une pause chaque jour de 17 h à 18 h,
    les jours fériés du COMEX et les fermetures anticipées."""
    try:
        ny = maintenant.astimezone(ZoneInfo("America/New_York"))
    except Exception:
        return {"ouvert": True, "raison": None, "reouverture": None}
    ouvert, raison = _cote(ny)
    if ouvert:
        return {"ouvert": True, "raison": None, "reouverture": None}
    r = ny.replace(hour=18, minute=0, second=0, microsecond=0)
    if r <= ny:
        r += timedelta(days=1)
    while not _cote(r)[0]:          # les séances ouvrent toujours à 18 h
        r += timedelta(days=1)
    return {"ouvert": False, "raison": raison, "reouverture": r.astimezone(maintenant.tzinfo)}


def unites_de_temps(intra, maintenant_utc):
    """Bougies du terminal (15 min sur 60 jours, 1 h sur 2 ans) -> unités de temps du plan, sur l'horloge interne.
    Les bougies pas encore terminées sont retirées."""
    b, hb = intra.get("barres"), intra.get("heures")
    if b is None or len(b) < 200 or hb is None or len(hb) < 300:
        return None, None
    now = P.vers_horloge(pd.DatetimeIndex([maintenant_utc]))[0]
    m15 = P.sur_horloge(b)
    m15 = m15[m15.index + pd.Timedelta(minutes=15) <= now]
    h1 = P.sur_horloge(hb)
    h1 = h1[h1.index + pd.Timedelta(hours=1) <= now]
    if len(m15) < 200:
        return None, None
    tf = {"M15": P.agreger(m15, "15min"), "M30": P.agreger(m15, "30min"), "H1": P.agreger(h1, "1h"),
          "H4": P.agreger(h1, "4h"), "D": P.agreger(h1, "1D"), "W": P.agreger(h1, "W")}
    # une bougie H4, Daily ou Weekly encore en cours ne compte pas : etat_a() et armer() ne lisent que les bougies terminées
    return tf, now


def annonces_fortes(cal):
    return [e for e in (cal or []) if e.get("impact") == "High" and e.get("date") is not None]


def bloque_par_annonce(cal):
    evts = annonces_fortes(cal)

    def bloque(t_horloge):
        t = P.depuis_horloge(t_horloge)
        return any(abs((e["date"] - t).total_seconds()) <= P.NEWS_MIN * 60 for e in evts)
    return bloque


# ---------------------------------------------------------------------------
# DÉCISION
# ---------------------------------------------------------------------------

def bougies_h1(intra, maintenant):
    """Bougies 1 h terminées, avec fuseau, pour strategie.py."""
    hb = intra.get("heures")
    if hb is None or len(hb) < 300:
        return None
    h = hb[["open", "high", "low", "close"]].dropna()
    if h.index.tz is None:
        h.index = h.index.tz_localize("UTC")
    h = h[~h.index.duplicated(keep="last")].sort_index()
    fin, now = h.index + pd.Timedelta(hours=1), pd.Timestamp(maintenant)
    # la source a environ 10 min de retard : une bougie n'est complète que si une bougie 15 min plus récente existe,
    # ou si le marché a fermé juste après (20 min de marge)
    b = intra["barres"].index
    dernier = (b.tz_localize("UTC") if b.tz is None else b).max()
    return h[(fin <= dernier) | (fin + pd.Timedelta(minutes=RETARD_SOURCE_MIN) <= now)]


def fermetures(maintenant, jours=12):
    """Fermetures exceptionnelles à venir (jours fériés), en instants ISO, pour l'horloge de la page."""
    t = pd.Timestamp(maintenant).floor("15min") - pd.Timedelta(days=1)
    out, debut = [], None
    for _ in range((jours + 1) * 96):
        ny = t.tz_convert("America/New_York")
        ferie = (_cote(ny)[1] or "").startswith("jour férié")
        if ferie and debut is None:
            debut = t
        if not ferie and debut is not None:
            out.append([debut.isoformat(), t.isoformat()])
            debut = None
        t += pd.Timedelta(minutes=15)
    return out


def rejouer(h1, X):
    """La stratégie rejouée sur les bougies du terminal (environ 2 ans). Mêmes règles que le test final : achat à
    l'écart près, frais de nuit, pas d'entrée à l'heure des grandes annonces."""
    ask = h1 + ECART_USD
    ny = h1.index.tz_convert(ST.NY)
    bloque = ((ny.weekday < 5) & (ny.hour == 8)) | (np.array([d in P.FOMC for d in ny.date]) & np.isin(ny.hour, [13, 14]))
    return ST.rejouer(X, h1, ask, bloque)


def bilan(tr, ajust, depuis):
    """Trades de la stratégie depuis une date, pour l'écran Suivi."""
    pris = []
    for x in tr.itertuples() if len(tr) else ():
        if x.t < depuis:
            continue
        fini = x.issue != "en cours"
        pris.append({"t": x.t, "t_sortie": x.t_sortie if fini else None, "entree": x.entree + ajust, "stop": x.stop + ajust,
                     "objectif": x.objectif + ajust, "R": float(x.R), "issue": x.issue, "etat": "fini" if fini else "en cours",
                     "cle": x.t.strftime("%Y%m%d%H%M") + ("S" if x.sens > 0 else "V"), "sens": int(x.sens)})
    R = np.array([x["R"] for x in pris if x["etat"] == "fini"])
    st = None
    if len(R):
        cum = np.cumsum(R)
        serie = pire = 0
        for r in R:
            serie = serie + 1 if r < 0 else 0
            pire = max(pire, serie)
        pertes = -R[R < 0].sum()
        st = {"n": len(R), "reussite": float((R > 0).mean() * 100), "esp": float(R.mean()), "total": float(cum[-1]),
              "pf": float(R[R > 0].sum() / pertes) if pertes else None,
              "dd": float((cum - np.maximum.accumulate(np.r_[0, cum])[1:]).min()), "pire": pire, "courbe": cum.tolist()}
    return {"trades": pris[::-1], "stats": st, "debut": depuis}


def decider(data, maintenant, ajust, fond_vals, compte, score=None):
    """data : données du terminal ; maintenant : datetime avec fuseau ; ajust : future -> prix affiché (spot) ;
    fond_vals : (taux réel 10 ans en pb sur 5 j, dollar en % sur 5 j, taux 2 ans en pb sur 5 j) ;
    score : score fondamental jour par jour (recherche.py), le même que dans le test."""
    intra = data.get("intraday")
    if not intra:
        return None
    try:
        tf, now = unites_de_temps(intra, maintenant)
        h1 = bougies_h1(intra, maintenant)
    except Exception as e:  # le terminal ne doit jamais tomber à cause du bloc de décision
        return {"erreur": f"bougies inutilisables ({e})"}
    if tf is None or h1 is None:
        return {"erreur": "pas assez de bougies 15 min et 1 h"}
    ctx = P.contexte(tf)
    i_der = len(tf["M15"]) - 1
    sp = lambda v: None if v is None else v + ajust
    px = float(ctx["c"][i_der])
    fond = P.bloc_fondamental(*fond_vals)
    tend = {k: int(ctx["tend"][k][i_der]) for k in ("W", "D", "H4", "H1")}
    cal = data.get("cal") or []
    X = ST.preparer(h1, score)
    x = X.iloc[-1]
    if not np.isfinite(x["s200"]) or not isinstance(x["regime"], str):
        return {"erreur": "pas assez d'historique 1 h pour la moyenne 200 jours"}
    tr = rejouer(h1, X)
    fin_h1 = h1.index[-1] + pd.Timedelta(hours=1)
    marche = etat_marche(maintenant)
    retard = max(0.0, (pd.Timestamp(now) - pd.Timestamp(ctx["fins"][i_der])).total_seconds() / 60)
    en_retard = bool(marche["ouvert"] and retard > RETARD_MAX_MIN)

    # ---- annonces ----
    t_now_paris = P.depuis_horloge(now)
    evts = annonces_fortes(cal)
    proche = next((e for e in evts if abs((e["date"] - t_now_paris).total_seconds()) <= P.NEWS_MIN * 60), None)
    suivante = next((e for e in evts if e["date"] > t_now_paris), None)

    # ---- position, ou sens à surveiller ----
    ouvertes = tr[tr["issue"] == "en cours"] if len(tr) else tr
    pos = ouvertes.iloc[-1] if len(ouvertes) else None
    sc = float(x["score"]) if np.isfinite(x["score"]) else None
    etats = {1: (bool(x["ok_regime"]), bool(x["ok_200"]), bool(x["ok_h4"]), sc is not None and sc > 0),
             -1: (x["regime"] == "baisse", bool(x["clot_veille"] < x["s200"]), bool(x["pente_h4"] < 0), sc is not None and sc < 0)}
    if pos is not None:
        sens = int(pos["sens"])
    else:       # le sens qui réunit le plus de conditions ; à égalité, celui de la moyenne 200 jours
        a_, v_ = sum(etats[1]), sum(etats[-1])
        sens = 1 if a_ > v_ or (a_ == v_ and etats[1][1]) else -1
    contexte_ok = all(etats[sens])
    haut = sens > 0
    # niveau à casser pour la PROCHAINE bougie : extrême des 20 dernières heures terminées
    niveau = float(h1["high"].tail(ST.N_CASSURE).max() if haut else h1["low"].tail(ST.N_CASSURE).min())
    frais = pd.Timestamp(maintenant) - fin_h1 < pd.Timedelta(minutes=60)
    signal = bool(pos is None and x["signal_a" if haut else "signal_v"] and frais and marche["ouvert"] and not en_retard and not proche)

    # ---- les six conditions, dans le sens surveillé ----
    filtres, deb = [], []
    verbe, au_dela, extreme = ("achat", "au-dessus", "plus haut") if haut else ("vente", "sous", "plus bas")

    def cond(nom, ok, texte, manque):
        filtres.append((nom, texte, "ok" if ok else "ko"))
        if not ok:
            deb.append(f"{nom} : {manque}")
    s200, veille = sp(float(x["s200"])), sp(float(x["clot_veille"]))
    ec = (veille / s200 - 1) * 100
    r_ok, t_ok, h_ok, f_ok = etats[sens]
    cond("Régime", r_ok, RG.LIB[x["regime"]] + (f" : bon pour {'un achat' if haut else 'une vente'}" if r_ok else f" : pas de {verbe} dans ce régime" if not haut else " : pas d'achat dans ce régime"),
         "il doit repasser en tendance haussière ou en transition." if haut else "il doit passer en tendance baissière.")
    cond("Tendance longue", t_ok, f"Or {fr(abs(ec), 1)} % {'au-dessus de' if ec >= 0 else 'sous'} sa moyenne 200 jours ({fr(s200, 0)})",
         f"clôture du jour {au_dela} {'de ' if haut else ''}{fr(s200, 0)}, la moyenne 200 jours ({fr(s200 - sp(px), 0, True)} $).")
    cond("Pente 4 h", h_ok, f"La moyenne 50 en 4 h {'monte' if x['pente_h4'] > 0 else 'baisse'}",
         f"la moyenne 50 en 4 h doit se remettre à {'monter' if haut else 'baisser'}.")
    cond("Fondamental", f_ok, "Score indisponible : pas d'entrée" if sc is None else
         f"{'Du côté haussier' if sc > 0 else 'Du côté baissier' if sc < 0 else 'Neutre'} ({fr(sc, 0, True)} sur une échelle de −100 à +100)",
         f"le score doit passer {'au-dessus' if haut else 'en dessous'} de zéro" + (f" (aujourd'hui {fr(sc, 0, True)})." if sc is not None else "."))
    if proche:
        filtres.append(("Annonces", f"{proche['titre']} à {proche['date']:%H:%M} : pas d'entrée à ±{P.NEWS_MIN} min", "ko"))
        deb.append(f"Annonces : attendre {proche['date'] + timedelta(minutes=P.NEWS_MIN):%H:%M}, 30 min après {proche['titre']}.")
    else:
        filtres.append(("Annonces", f"Prochaine forte : {suivante['titre']} à {suivante['date']:%H:%M}"
                        if suivante and suivante["date"] - t_now_paris < timedelta(hours=24) else "Aucune annonce forte proche", "ok"))
    if pos is not None:
        filtres.append(("Cassure", f"Entrée le {pos['t'].tz_convert('Europe/Paris'):%d/%m à %H:%M}, position en cours", "ok"))
    elif signal:
        filtres.append(("Cassure", f"Clôture 1 h {au_dela} du {extreme} de 20 h ({fr(sp(float(x['plafond' if haut else 'plancher'])))})".replace("sous du", "sous le"), "ok"))
    elif contexte_ok:
        cible_ = f"{au_dela} {'de ' if haut else ''}{fr(sp(niveau))}"
        filtres.append(("Cassure", f"Attendre une clôture 1 h {cible_}", "wait"))
        deb.append(f"Cassure : clôture 1 h {cible_} ({fr(niveau - px, 0, True)} $), le {extreme} des 20 dernières heures.")
    else:
        filtres.append(("Cassure", "Vérifiée quand le reste est réuni", "wait"))

    jour = ST.seance(pd.DatetimeIndex([maintenant]))[0]
    auj = tr[ST.seance(pd.DatetimeIndex(tr["t"])) == jour] if len(tr) else tr
    sorties = tr[[t is not None and t is not pd.NaT and ST.seance(pd.DatetimeIndex([t]))[0] == jour for t in tr["t_sortie"]]] if len(tr) else tr
    out = {"maj": P.depuis_horloge(ctx["fins"][i_der]), "px": sp(px), "fond": fond, "tend": tend, "filtres": filtres, "ajust": ajust,
           "nb_jour": len(auj), "r_jour": float(sorties["R"].sum()) if len(sorties) else 0.0, "rsi": float(ctx["r15"][i_der]),
           "erreur": None, "suivante": suivante, "sens": sens, "score": sc, "contexte_ok": contexte_ok, "jours": ST.journalier(h1).iloc[:-1], "niveau": sp(niveau), "regime": x["regime"],
           "s200": s200, "marche": marche, "retard_min": retard, "en_retard": en_retard, "contrat": intra.get("contrat"),
           "sorties": [{"t": r_.t, "sens": int(r_.sens), "R": float(r_.R), "issue": r_.issue, "entree": sp(r_.entree), "stop": sp(r_.stop),
                        "objectif": sp(r_.objectif)} for r_ in sorties.itertuples()] if len(sorties) else []}
    try:
        out["tech"] = technique(ctx, tf, px, sp, sens if contexte_ok else 0)
    except Exception as e:
        out["tech"] = {"erreur": str(e)[:120]}
    out["histo"] = bilan(tr, ajust, pd.Timestamp(maintenant).tz_convert("UTC") - pd.Timedelta(days=365))
    if pos is not None or signal:
        if pos is not None:
            entree, stop, cible, risque = (float(pos[k]) for k in ("entree", "stop", "objectif", "risque"))
            t_sig, fin = pos["t"], None
        else:
            b = intra["barres"]          # même prix d'entrée que le test : l'ouverture de l'heure qui suit la cassure
            suite = b[(b.index.tz_localize("UTC") if b.index.tz is None else b.index) >= fin_h1]
            entree = (float(suite["open"].iloc[0]) if len(suite) else px) + (ECART_USD if haut else 0.0)
            risque = ST.K_STOP * float(x["atr"])
            stop, cible, t_sig = entree - sens * risque, entree + sens * ST.TP_R * risque, fin_h1
            fin = (fin_h1 + pd.Timedelta(hours=1)).tz_convert("Europe/Paris")
        lots = compte["capital"] * compte.get("risque_pct", P.RISQUE_PCT) / 100 / (max(risque, (px - stop) * sens + ECART_USD) * compte.get("once_par_lot", 100))
        out.update(verdict=sens, etat="en cours" if pos is not None else "attente", debloque=[],
                   ordre={"sens": sens, "entree": sp(entree), "stop": sp(stop), "objectif": sp(cible), "risque": risque,
                          "lots": int(lots * 100) / 100, "t_sig": t_sig.tz_convert("Europe/Paris"), "expire": fin,
                          "r_latent": (px - entree) * sens / risque if pos is not None else None})
    else:
        out.update(verdict=0, etat=None, ordre=None, debloque=deb)
    return out


# ---------------------------------------------------------------------------
# TECHNIQUE (structure par unité de temps, zones actives, momentum)
# ---------------------------------------------------------------------------

NOMS_UT = {"W": "Weekly", "D": "Daily", "H4": "4 heures", "H1": "1 heure", "M15": "15 min"}


def technique(ctx, tf, px, sp, d_plan):
    st = ctx["st"]
    lignes = []
    for k in ("W", "D", "H4", "H1", "M15"):
        df, s_ = tf[k], st[k]
        n = len(df)
        if n == 0:
            continue
        idx_bos = [i for i in range(n) if s_["bos_h"][i] or s_["bos_b"][i]]
        der = None
        if idx_bos:
            i = idx_bos[-1]
            der = {"sens": 1 if s_["bos_h"][i] else -1, "t": df["fin"].iloc[i], "cloture": sp(float(df["close"].iloc[i]))}
        def niv(x):
            if x is None:
                return None
            return {"prix": sp(float(x[0])), "casse": bool(x[1]), "dist": float(x[0]) - px}
        lignes.append({"ut": k, "nom": NOMS_UT[k], "tend": int(s_["tend"][-1]) if k == "M15" else int(ctx["tend"][k][-1]),
                       "der": der, "sommet": niv(s_["der_h"]), "creux": niv(s_["der_l"])})
    zs, vus = [], set()
    for z in ctx["vierges"]:
        sens, rang, typ, bas, haut, niv_, cree = z
        cle = (sens, rang, typ, round(float(bas), 2), round(float(haut), 2))
        if cle in vus:      # deux FVG peuvent partager le même OB
            continue
        vus.add(cle)
        if sens > 0 and niv_ >= px or sens < 0 and niv_ <= px:
            continue          # zone déjà dépassée par le prix : elle n'attend plus de retour
        zs.append({"sens": sens, "ut": P.RANGS[rang], "rang": rang, "type": typ, "bas": sp(float(bas)), "haut": sp(float(haut)),
                   "niveau": sp(float(niv_)), "dist": float(niv_) - px, "cree": pd.Timestamp(cree),
                   "plan": bool(d_plan) and sens == d_plan})
    zs.sort(key=lambda z: abs(z["dist"]))
    r_h1 = P.rsi(tf["H1"]["close"].to_numpy()) if len(tf["H1"]) > 20 else None
    i_der = len(ctx["c"]) - 1
    return {"lignes": lignes, "zones": zs[:14],
            "rsi15": float(ctx["r15"][i_der]), "rsi_h1": float(r_h1[-1]) if r_h1 is not None else None,
            "div_h": P.divergence(ctx, i_der, 1), "div_b": P.divergence(ctx, i_der, -1),
            "atr15": float(ctx["a15"][i_der]) if np.isfinite(ctx["a15"][i_der]) else None,
            "atr_h1": float(P.atr(tf["H1"])[-1]) if len(tf["H1"]) > 15 else None,
            "m15": tf["M15"].tail(160), "h4": tf["H4"].tail(110), "ajust": sp(0.0)}


def svg_bougies(df, ajust, niveaux=(), zones=(), w=1000, h=360, titre=""):
    """Bougies en SVG (le site reste un fichier autonome) avec zones et niveaux horizontaux."""
    if df is None or len(df) < 5:
        return ""
    o, hi, lo, c = (df[x].to_numpy() + ajust for x in ("open", "high", "low", "close"))
    vals = list(hi) + list(lo) + [v for v, *_ in niveaux if v is not None]
    vals += [z["haut"] for z in zones] + [z["bas"] for z in zones]
    top, bot = max(vals), min(vals)
    pad = (top - bot) * 0.04 or 1
    top, bot = top + pad, bot - pad
    g, dr = 8, 86                         # marges gauche et droite (étiquettes de prix)
    pw, ph = w - g - dr, h - 30
    y = lambda v: 8 + (top - v) / (top - bot) * (ph - 8)
    n = len(df)
    pas = pw / n
    bw = max(1.0, pas * 0.62)
    out = [f'<svg viewBox="0 0 {w} {h}" class="dz-svg" role="img" aria-label="{esc(titre)}" preserveAspectRatio="none">']
    for k in range(5):                    # grille
        v = bot + (top - bot) * k / 4
        out.append(f'<line x1="{g}" x2="{g + pw}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="gr"/>'
                   f'<text x="{w - 4}" y="{y(v) + 4:.1f}" class="ax" text-anchor="end">{fr(v, 0)}</text>')
    for z in zones:                       # zones OB / FVG
        y1, y2 = y(z["haut"]), y(z["bas"])
        x0 = g
        if "cree" in z and z["cree"] is not None:
            pos = int(np.searchsorted(df.index.to_numpy(), np.datetime64(z["cree"])))
            x0 = g + min(max(pos, 0), n - 1) * pas
        cl = "zu" if z["sens"] > 0 else "zd"
        out.append(f'<rect x="{x0:.1f}" y="{y1:.1f}" width="{g + pw - x0:.1f}" height="{max(1.5, y2 - y1):.1f}" class="{cl}"/>'
                   f'<text x="{x0 + 4:.1f}" y="{y1 + 11:.1f}" class="zl">{esc(z["type"])} {esc(z["ut"])}</text>')
    for i in range(n):                    # bougies
        x = g + (i + 0.5) * pas
        cl = "bu" if c[i] >= o[i] else "bd"
        yb, yh = y(max(o[i], c[i])), y(min(o[i], c[i]))
        out.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y(hi[i]):.1f}" y2="{y(lo[i]):.1f}" class="{cl}"/>'
                   f'<rect x="{x - bw / 2:.1f}" y="{yb:.1f}" width="{bw:.1f}" height="{max(1.0, yh - yb):.1f}" class="{cl}"/>')
    for v, lib, cl in niveaux:            # niveaux
        if v is None:
            continue
        out.append(f'<line x1="{g}" x2="{g + pw}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="nv {cl}"/>'
                   f'<rect x="{g + pw + 2}" y="{y(v) - 9:.1f}" width="{dr - 4}" height="18" rx="3" class="tg {cl}"/>'
                   f'<text x="{g + pw + 6}" y="{y(v) + 4:.1f}" class="tt">{fr(v, 1)} {esc(lib)}</text>')
    pas_t = max(1, n // 6)                # axe du temps
    for i in range(0, n, pas_t):
        t = P.depuis_horloge(df.index[i])
        out.append(f'<text x="{g + (i + 0.5) * pas:.1f}" y="{h - 8}" class="ax" text-anchor="middle">{t:%d/%m %Hh}</text>')
    out.append("</svg>")
    return "".join(out)


def niveaux_graphique(dec, avec_structure=True):
    o, t = dec.get("ordre"), dec.get("tech") or {}
    nv = []
    if o:
        nv += [(o["entree"], "Entrée", "ne"), (o["stop"], "Stop", "ns"), (o["objectif"], "Objectif", "nt")]
    if avec_structure:
        for l in t.get("lignes", []):
            if l["ut"] in ("H1", "H4"):
                for cle, lib in (("sommet", "som."), ("creux", "creux")):
                    x = l[cle]
                    if x and not x["casse"]:
                        nv.append((x["prix"], f"{lib} {l['ut']}", "nl"))
    return nv


def bloc_graphique(dec):
    """Graphique M15 : zones, ordre et niveaux à casser."""
    t = (dec or {}).get("tech")
    if not t or t.get("erreur"):
        return ""
    zones = [z for z in t["zones"] if z["ut"] in ("H1", "H4", "M30")][:6]
    svg = svg_bougies(t["m15"].tail(110), t["ajust"], niveaux_graphique(dec), zones, w=1000, h=340,
                      titre="Graphique 15 min avec les zones et les niveaux utiles")
    lig = "".join(f'<tr><td>{esc(l["nom"])}</td><td class="{ {1: "up", -1: "down"}.get(l["tend"], "flat") }">'
                  f'{FLECHE[l["tend"]]} {({1: "haussier", -1: "baissier", 0: "neutre"})[l["tend"]]}</td></tr>'
                  for l in t["lignes"])
    return (f'<section class="dz dz-ligne2" data-zone="dz-graph"><div class="dz-panneau dz-large">'
            f'<div class="dz-tete"><span class="k">XAU/USD · 15 min · niveaux utiles</span>'
            f'<span class="dz-leg"><i class="ne"></i>Entrée <i class="ns"></i>Stop <i class="nt"></i>Objectifs '
            f'<i class="nl"></i>Sommets / creux H1-H4 <i class="zu"></i>Zone achat <i class="zd"></i>Zone vente</span></div>'
            f'<div class="dz-graph">{svg}</div></div>'
            f'<div class="dz-panneau dz-etroit"><div class="dz-tete"><span class="k">Structure</span>'
            f'<a href="#analyse" data-aller="technique" class="dz-lien">détail</a></div>'
            f'<table class="dz-struct">{lig}</table>'
            f'<div class="dz-mom"><div><span class="k">RSI 15 min</span><b>{fr(t["rsi15"], 0)}</b></div>'
            f'<div><span class="k">RSI 1 h</span><b>{fr(t["rsi_h1"], 0)}</b></div>'
            f'<div><span class="k">ATR 15 min</span><b>{fr(t["atr15"], 1)} $</b></div></div></div></section>')


def bloc_technique(dec):
    """Onglet Technique : structure, zones et momentum (contexte, pas des signaux)."""
    t = (dec or {}).get("tech")
    if not t or t.get("erreur"):
        return f'<section><h2>Technique</h2><p class="pourquoi">Indisponible : {esc((t or {}).get("erreur", "pas de données"))}.</p></section>'
    mot = {1: "Haussière", -1: "Baissière", 0: "Neutre"}
    cl = {1: "up", -1: "down", 0: "flat"}

    def niv(x, sens):
        if not x:
            return "<td>—</td><td></td>"
        etat = "cassé" if x["casse"] else f"{fr(x['dist'], 1, True)} $"
        return f'<td class="num">{fr(x["prix"], 1)}</td><td class="num {"flat" if x["casse"] else ""}">{etat}</td>'
    rows = "".join(
        f'<tr><th scope="row">{esc(l["nom"])}</th><td class="{cl[l["tend"]]}"><b>{FLECHE[l["tend"]]} {mot[l["tend"]]}</b></td>'
        f'<td>{(("haussière" if l["der"]["sens"] > 0 else "baissière") + " · " + P.depuis_horloge(l["der"]["t"]).strftime("%d/%m %H:%M")) if l["der"] else "—"}</td>'
        f'{niv(l["sommet"], 1)}{niv(l["creux"], -1)}</tr>' for l in t["lignes"])
    zrows = "".join(
        f'<tr class="{"dz-plan" if z["plan"] else ""}"><td class="{cl[z["sens"]]}">{"Achat" if z["sens"] > 0 else "Vente"}</td>'
        f'<td>{esc(z["type"])} {esc(z["ut"])}</td><td class="num">{fr(z["bas"], 1)} – {fr(z["haut"], 1)}</td>'
        f'<td class="num">{fr(z["niveau"], 1)}</td><td class="num">{fr(z["dist"], 1, True)} $</td>'
        f'<td>{P.depuis_horloge(z["cree"]).strftime("%d/%m %H:%M")}</td><td>{"dans le sens de la tendance" if z["plan"] else ""}</td></tr>'
        for z in t["zones"]) or '<tr><td colspan="7">Aucune zone intacte.</td></tr>'
    nv = niveaux_graphique(dec)
    g15 = svg_bougies(t["m15"], t["ajust"], nv, [z for z in t["zones"] if z["ut"] != "H4"][:8], w=1100, h=380,
                      titre="Graphique 15 min, zones M30 et H1")
    g4 = svg_bougies(t["h4"], t["ajust"], niveaux_graphique(dec), [z for z in t["zones"] if z["ut"] == "H4"][:6], w=1100, h=380,
                     titre="Graphique 4 heures, zones H4")
    div = ("divergence haussière" if t["div_h"] else "divergence baissière" if t["div_b"] else "pas de divergence")
    return (f'<section class="dz-tech"><h2>Structure par unité de temps</h2>'
            f'<p class="pourquoi">Tendance = sens de la dernière cassure de structure (clôture au-delà du dernier sommet ou creux confirmé). '
            f'C\'est un contexte de lecture : la décision du terminal suit la tendance longue et la cassure de 20 h, pas ces flèches. '
            f'Les niveaux à casser sont les derniers sommets et creux confirmés.</p>'
            f'<div class="tbl"><table class="dz-tab"><thead><tr><th>Unité</th><th>Tendance</th><th>Dernière cassure</th>'
            f'<th>Dernier sommet</th><th>Écart</th><th>Dernier creux</th><th>Écart</th></tr></thead><tbody>{rows}</tbody></table></div></section>'
            f'<section class="dz-tech"><h2>15 minutes : zones M30 et H1</h2><div class="dz-graph">{g15}</div></section>'
            f'<section class="dz-tech"><h2>4 heures : zones H4</h2><div class="dz-graph">{g4}</div></section>'
            f'<section class="dz-tech"><h2>Zones OB et FVG encore intactes</h2>'
            f'<p class="pourquoi">Zones M30, H1 et H4 jamais revisitées, de moins de 5 jours, triées par distance au prix. '
            f'Niveau de contact : le haut de l\'OB, ou le 50 % du FVG. Ce sont des repères : entrer sur un FVG a perdu dans tous nos backtests.</p>'
            f'<div class="tbl"><table class="dz-tab"><thead><tr><th>Sens</th><th>Zone</th><th>Bas – haut</th><th>Contact</th>'
            f'<th>Distance</th><th>Formée le</th><th></th></tr></thead><tbody>{zrows}</tbody></table></div></section>'
            f'<section class="dz-tech"><h2>Momentum</h2><div class="dz-mom dz-mom-l">'
            f'<div><span class="k">RSI 15 min</span><b>{fr(t["rsi15"], 0)}</b><small>extrême au-delà de 70 ou sous 30</small></div>'
            f'<div><span class="k">RSI 1 heure</span><b>{fr(t["rsi_h1"], 0)}</b><small>contexte</small></div>'
            f'<div><span class="k">Divergence RSI 15 min</span><b>{div}</b><small>contexte</small></div>'
            f'<div><span class="k">ATR 15 min / 1 h</span><b>{fr(t["atr15"], 1)} / {fr(t["atr_h1"], 1)} $</b><small>volatilité moyenne par bougie</small></div>'
            f'</div></section>')


def resume_technique(dec, seance=None, opt=None):
    """Résumé de la technique, en haut de l'écran : verdict, phrase de synthèse, et quatre cartes
    (tendance, niveaux qui comptent, momentum, amplitude). Contexte de lecture, distinct de la décision."""
    t = (dec or {}).get("tech")
    if not t or t.get("erreur") or not t.get("lignes"):
        return ""
    L = {l["ut"]: l for l in t["lignes"]}
    td = {k: (L[k]["tend"] if k in L else 0) for k in ("D", "H4", "H1", "M15")}
    px = dec["px"]
    adj = {1: "haussier", -1: "baissier", 0: "neutre"}
    cl = {1: "up", -1: "down", 0: "flat"}
    aligne = td["D"] != 0 and td["D"] == td["H4"]
    if aligne and td["H1"] != -td["D"]:
        sens, mot = td["D"], ("HAUSSIER" if td["D"] > 0 else "BAISSIER")
        effet = f'structure {"haussière" if sens > 0 else "baissière"} du Daily au 1 heure'
    elif aligne:
        sens, mot = 0, "EN CORRECTION"
        effet = f'fond {adj[td["D"]]}, mais le 1 heure va contre'
    else:
        sens, mot = 0, "PARTAGÉ"
        effet = "le Daily et le 4 heures ne sont pas d'accord"

    # niveaux qui comptent : le plus proche au-dessus et en dessous (sommets et creux à casser, puis zones)
    cand = []
    for k, nom in (("H1", "1 h"), ("H4", "4 h"), ("D", "Daily")):
        l = L.get(k)
        if not l:
            continue
        for cle, lib in (("sommet", "sommet"), ("creux", "creux")):
            x = l.get(cle)
            if x and not x["casse"]:
                cand.append((x["prix"], f"dernier {lib} {nom}"))
    for z in t.get("zones") or []:
        cand.append((z["niveau"], f'zone {"d\'achat" if z["sens"] > 0 else "de vente"} {z["type"]} {z["ut"]}'))
    dessus = min((c for c in cand if c[0] > px), key=lambda c: c[0], default=None)
    dessous = max((c for c in cand if c[0] < px), key=lambda c: c[0], default=None)

    # phrase de synthèse
    ph = []
    if td["D"] == td["H4"] == td["H1"] and td["D"] != 0:
        ph.append(f'Daily, 4 heures et 1 heure sont tous {adj[td["D"]]}s : la tendance est nette.')
    elif aligne:
        ph.append(f'Daily et 4 heures sont {adj[td["D"]]}s, le 1 heure est {adj[td["H1"]]}.')
    else:
        ph.append(f'Le Daily est {adj[td["D"]]}, le 4 heures {adj[td["H4"]]}, le 1 heure {adj[td["H1"]]} : pas de direction commune.')
    if td["M15"] and aligne and td["M15"] == -td["D"]:
        ph.append(f'Le 15 minutes est {adj[td["M15"]]} : c\'est un {"repli" if td["D"] > 0 else "rebond"} dans la tendance, pas un retournement.')
    h1 = L.get("H1")
    if h1:
        cle = "sommet" if td["H1"] < 0 else "creux"
        x = h1.get(cle)
        if x and not x["casse"] and td["H1"] != 0:
            ph.append(f'Le 1 heure change de sens si le prix clôture {"au-dessus de" if cle == "sommet" else "sous"} {fr(x["prix"], 1)} ({fr(x["prix"] - px, 0, True)} $).')
    r1, r15 = t.get("rsi_h1"), t.get("rsi15")
    if r1 is not None and (r1 >= 70 or r1 <= 30):
        ph.append(f'RSI 1 heure à {fr(r1, 0)} : le mouvement est {"très étiré vers le haut" if r1 >= 70 else "très étiré vers le bas"}, un retour en arrière devient probable.')

    fl = "".join(f'<span class="rt-ut {cl[td[k]]}"><i>{n}</i><b>{FLECHE[td[k]]}</b></span>'
                 for k, n in (("D", "Daily"), ("H4", "4 h"), ("H1", "1 h"), ("M15", "15 min")))
    nb_ok = sum(1 for k in ("D", "H4", "H1", "M15") if td[k] == (td["D"] or 0) and td[k] != 0)
    c_tend = (f'<div class="fd-comp {cl[sens]}"><div class="fd-comp-t"><span class="k">Tendance</span></div><div class="rt-uts">{fl}</div>'
              f'<p>{nb_ok} unité{"s" if nb_ok > 1 else ""} de temps sur 4 dans le sens du Daily.</p></div>')

    def ligne_niv(x, lib):
        if not x:
            return f'<div class="rt-niv"><span>{lib}</span><b>—</b><small>aucun niveau proche</small></div>'
        return f'<div class="rt-niv"><span>{lib}</span><b>{fr(x[0], 1)}</b><small>{esc(x[1])} · {fr(x[0] - px, 0, True)} $</small></div>'
    c_niv = (f'<div class="fd-comp"><div class="fd-comp-t"><span class="k">Niveaux qui comptent</span></div>'
             f'{ligne_niv(dessus, "Au-dessus")}{ligne_niv(dessous, "En dessous")}</div>')

    etat = lambda r: "—" if r is None else ("suracheté" if r >= 70 else "survendu" if r <= 30 else "haut" if r >= 60 else "bas" if r <= 40 else "neutre")
    div = "divergence haussière" if t.get("div_h") else "divergence baissière" if t.get("div_b") else "pas de divergence"
    c_mom = (f'<div class="fd-comp"><div class="fd-comp-t"><span class="k">Momentum</span></div>'
             f'<div class="rt-niv"><span>RSI 1 heure</span><b>{fr(r1, 0)}</b><small>{etat(r1)}</small></div>'
             f'<div class="rt-niv"><span>RSI 15 min</span><b>{fr(r15, 0)}</b><small>{etat(r15)} · {div}</small></div></div>')

    pa = (seance or {}).get("pct_atr")
    a = (opt or {}).get("attendu")
    if pa is not None:
        lect = ("la journée a déjà beaucoup bougé : viser loin devient peu réaliste" if pa >= 100 else
                "la journée a encore de la place pour bouger" if pa <= 60 else "amplitude normale pour l'heure")
        amp = f'<div class="rt-niv"><span>Amplitude du jour</span><b>{fr(pa, 0)} %</b><small>de l\'habitude · {lect}</small></div>'
    else:
        amp = '<div class="rt-niv"><span>Amplitude du jour</span><b>—</b><small>indisponible</small></div>'
    att = (f'<div class="rt-niv"><span>Attendu par les options</span><b>± {fr(a["amp"], 0)} $</b><small>d\'ici {a["jours"]} jours</small></div>' if a else
           f'<div class="rt-niv"><span>Bougie 1 heure moyenne</span><b>{fr(t.get("atr_h1"), 1)} $</b><small>ATR 1 heure</small></div>')
    c_vol = f'<div class="fd-comp"><div class="fd-comp-t"><span class="k">Amplitude</span></div>{amp}{att}</div>'

    return (f'<section class="fd rt"><div class="fd-hero {cl[sens]}"><div class="fd-hero-g"><span class="k">Structure technique</span>'
            f'<b>{mot}</b><span class="fd-effet">{esc(effet)}</span></div><p class="fd-synth">{" ".join(ph)}</p></div>'
            f'<div class="fd-comps">{c_tend}{c_niv}{c_mom}{c_vol}</div></section>')


CSS = """
.rt-uts{display:flex;gap:6px;flex-wrap:wrap}
.rt-ut{display:flex;flex-direction:column;align-items:center;gap:2px;flex:1 1 52px;padding:6px 4px;border:1px solid var(--band2);border-radius:2px;background:#07080b}
.rt-ut i{font:600 10.5px var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--mute);font-style:normal}
.rt-ut b{font:700 18px var(--mono)} .rt-ut.up b{color:var(--up)} .rt-ut.down b{color:var(--down)} .rt-ut.flat b{color:var(--steel)}
.rt-niv{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:0 10px;align-items:baseline}
.rt-niv span{font-size:12.5px;color:var(--mute)} .rt-niv b{font:700 16px var(--mono);text-align:right}
.rt-niv small{grid-column:1/-1}

/* Décision */
.dz{display:flex;flex-wrap:wrap;gap:10px;padding:10px 14px 0}
.dz .k{color:var(--mute)}
.dz-carte,.dz-panneau{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:14px 16px;min-width:0}
.dz-carte{flex:5 1 420px;display:flex;flex-direction:column;gap:12px}
.dz-panneau{flex:3 1 290px;display:flex;flex-direction:column;gap:10px}
.dz-tete{display:flex;justify-content:space-between;align-items:baseline;gap:10px}
.dz-maj{font:500 12px var(--cond);color:var(--mute)}
.dz-verdict{display:flex;align-items:center;gap:16px;flex-wrap:wrap}
.dz-verdict>b{font:700 58px/1 var(--cond);letter-spacing:.01em}
.dz-verdict div{display:flex;flex-direction:column;gap:4px}
.dz-verdict small{font:500 14px var(--cond);color:var(--ink)}
.dz-note{align-self:flex-start;font:700 12px var(--cond);padding:3px 9px;border-radius:4px;border:1px solid currentColor}
.dz-pourquoi{margin:0;font-size:15.5px;line-height:1.5;max-width:68ch}
.dz-kv{display:flex;flex-wrap:wrap;gap:8px 26px;padding-top:12px;border-top:1px solid var(--line)}
.dz-kv div{display:flex;flex-direction:column;gap:2px;min-width:0;max-width:52ch}
.dz-achat .dz-verdict>b,.dz-achat .dz-note,.dz-compte.dz-achat,.dz-type.dz-achat{color:var(--up)}
.dz-vente .dz-verdict>b,.dz-vente .dz-note,.dz-compte.dz-vente,.dz-type.dz-vente{color:var(--down)}
.dz-rien .dz-verdict>b,.dz-rien .dz-note{color:var(--steel)}
.dz-carte.dz-achat{border-color:rgba(79,184,132,.55);background:linear-gradient(180deg,rgba(79,184,132,.09),var(--panel) 65%)}
.dz-carte.dz-vente{border-color:rgba(224,96,90,.55);background:linear-gradient(180deg,rgba(224,96,90,.09),var(--panel) 65%)}
.dz-compte,.dz-type{font:600 13px var(--cond);color:var(--mute)}
.dz-filtres{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:10px}
.dz-filtres li{display:flex;gap:10px;align-items:flex-start}
.dz-filtres li>div{display:flex;flex-direction:column;gap:1px;min-width:0}
.dz-filtres b{font:600 14px var(--cond)} .dz-filtres em{font-style:normal;font-weight:500}
.dz-filtres small{font-size:13px;color:var(--mute);line-height:1.35}
.dz-ic{flex:none;width:22px;height:22px;border-radius:5px;display:flex;align-items:center;justify-content:center;font:700 13px var(--cond)}
.dz-ok .dz-ic{color:var(--up);background:rgba(79,184,132,.15)} .dz-ok em{color:var(--up)}
.dz-ko .dz-ic{color:var(--down);background:rgba(224,96,90,.17)} .dz-ko em{color:var(--down)}
.dz-wait .dz-ic{color:var(--mute);background:rgba(133,148,162,.15)} .dz-wait em,.dz-wait b{color:var(--mute)}
.dz-ticket{width:100%;border-collapse:collapse}
.dz-ticket td{padding:7px 0;border-bottom:1px solid var(--band2);font-size:13.5px;color:var(--mute)}
.dz-ticket td.num{text-align:right;color:var(--ink);font:600 15px var(--cond);font-variant-numeric:tabular-nums}
.dz-ticket td.brass{color:var(--brass)} .dz-ticket td.up{color:var(--up)} .dz-ticket td.down{color:var(--down)}
.dz-dist{margin:0;font:500 13px var(--cond);color:var(--mute);min-height:1em}
.dz-copier{min-height:44px;font:700 14px var(--cond);border:0;color:var(--bg)}
.dz-copier.dz-achat{background:var(--up)} .dz-copier.dz-vente{background:var(--down)}
.dz-vide{margin:0;font:600 15px var(--cond)} .dz-pied{margin:0;font-size:13px;color:var(--mute);line-height:1.5}
.dz-journal{flex:1 1 100%;display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 16px;font-size:13px;color:var(--mute);padding:0 2px}
.dz-journal ul{display:flex;flex-wrap:wrap;gap:4px 18px;margin:0;padding:0;list-style:none}
.dz-ligne2 .dz-large{flex:8 1 620px}
.dz-ligne2 .dz-etroit{flex:2 1 240px}
.dz-graph{width:100%;overflow:hidden;border-radius:6px;background:#0d151c;border:1px solid var(--band2)}
.dz-svg{display:block;width:100%;height:auto}
.dz-svg .gr{stroke:#1d2a36;stroke-width:1}
.dz-svg .ax{fill:var(--mute);font:500 11px var(--cond)}
.dz-svg .bu{stroke:var(--up);fill:var(--up)} .dz-svg .bd{stroke:var(--down);fill:var(--down)}
.dz-svg line.bu,.dz-svg line.bd{stroke-width:1}
.dz-svg .zu{fill:rgba(79,184,132,.12);stroke:rgba(79,184,132,.35)} .dz-svg .zd{fill:rgba(224,96,90,.12);stroke:rgba(224,96,90,.35)}
.dz-svg .zl{fill:var(--mute);font:600 10px var(--cond)}
.dz-svg .nv{stroke-width:1.4;stroke-dasharray:5 4} .dz-svg .nv.ne{stroke:var(--brass);stroke-dasharray:none}
.dz-svg .nv.ns{stroke:var(--down)} .dz-svg .nv.nt{stroke:var(--up)} .dz-svg .nv.nl{stroke:#6e8bb8;stroke-dasharray:2 4}
.dz-svg .tg.ne{fill:var(--brass)} .dz-svg .tg.ns{fill:var(--down)} .dz-svg .tg.nt{fill:var(--up)} .dz-svg .tg.nl{fill:#6e8bb8}
.dz-svg .tt{fill:#0b1117;font:700 10.5px var(--cond)}
.dz-leg{display:flex;flex-wrap:wrap;gap:4px 12px;font:500 12px var(--cond);color:var(--mute);align-items:center}
.dz-leg i{display:inline-block;width:14px;height:0;border-top:2px dashed;margin-right:-6px;vertical-align:middle}
.dz-leg i.ne{border-top:2px solid var(--brass)} .dz-leg i.ns{border-color:var(--down)} .dz-leg i.nt{border-color:var(--up)}
.dz-leg i.nl{border-color:#6e8bb8;border-top-style:dotted}
.dz-leg i.zu{height:9px;border:1px solid rgba(79,184,132,.5);background:rgba(79,184,132,.18)}
.dz-leg i.zd{height:9px;border:1px solid rgba(224,96,90,.5);background:rgba(224,96,90,.18)}
.dz-lien{font:500 12px var(--cond);color:var(--brass)}
.dz-deb{margin:2px 0 0;padding-left:18px;display:flex;flex-direction:column;gap:3px}
.dz-struct{width:100%;border-collapse:collapse}
.dz-struct td{padding:8px 0;border-bottom:1px solid var(--band2);font:500 14px var(--cond)}
.dz-struct td:last-child{text-align:right;font-weight:600}
.dz-mom{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;padding-top:4px}
.dz-mom div{display:flex;flex-direction:column;gap:2px}
.dz-mom b{font:600 18px var(--cond);font-variant-numeric:tabular-nums}
.dz-mom small{font-size:12px;color:var(--mute)}
.dz-mom-l{grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px}
.dz-tech{margin-bottom:26px}
.dz-tab{width:100%;border-collapse:collapse;font-size:14px}
.dz-tab th{text-align:left;font:600 11px var(--cond);letter-spacing:.07em;text-transform:uppercase;color:var(--mute);padding:8px 10px;border-bottom:1px solid var(--line)}
.dz-tab tbody th{font:600 14px var(--cond);letter-spacing:0;text-transform:none;color:var(--ink)}
.dz-tab td{padding:9px 10px;border-bottom:1px solid var(--band2)}
.dz-tab td.num{font-family:var(--cond);font-variant-numeric:tabular-nums}
.dz-tab tr.dz-plan td{background:rgba(207,165,75,.07)} .dz-tab tr.dz-plan td:last-child{color:var(--brass);font-weight:600}
@media (max-width:640px){.dz-graph{overflow-x:auto}.dz-svg{min-width:760px}.dz-leg{display:none}.dz{padding:8px 8px 0}.dz-verdict>b{font-size:46px}.dz-mom{grid-template-columns:repeat(3,minmax(0,1fr))}}
"""

JS = r"""
(function(){
function nbFr(x, d){ return x.toLocaleString('fr-FR', {minimumFractionDigits: d, maximumFractionDigits: d}); }
function regles(){
  var T = window.terminalOr, P = {};
  var c = (T && T.ctx && T.ctx().compte) || {};
  Object.keys(c).forEach(function(k){ P[k] = c[k]; });
  try { var u = JSON.parse(localStorage.getItem('reglages-or') || '{}') || {};
        Object.keys(u).forEach(function(k){ if (u[k] !== '' && u[k] != null && !isNaN(+u[k])) P[k] = +u[k]; }); } catch(e){}
  return P;
}
function majDecision(){
  var T = window.terminalOr, px = T && T.px && T.px().prix;
  var dist = document.getElementById('dz-dist');
  if (dist && px){
    var e = parseFloat(dist.getAttribute('data-entree')), s = +dist.getAttribute('data-sens'), ecart = (px - e) * s;
    dist.textContent = 'Prix en direct ' + nbFr(px, 2) + ' · ' + (ecart > 0 ? 'à ' + nbFr(ecart, 2) + ' $ de l’entrée' : 'entrée atteinte');
  }
  var lots = document.getElementById('dz-lots');
  if (lots){
    var P = regles(), r = parseFloat(lots.getAttribute('data-risque'));
    var pct = P.risque_pct || 1, cap = P.capital || 0, opl = P.once_par_lot || 100;
    if (r > 0 && cap > 0){
      var l = Math.floor(cap * pct / 100 / (r * opl) * 100) / 100;
      lots.textContent = nbFr(l, 2);
      var rq = document.getElementById('dz-risque');
      if (rq) rq.textContent = nbFr(l * r * opl, 0) + ' $ (' + nbFr(pct, 1) + ' %)';
    }
  }
}
document.addEventListener('click', function(ev){
  var b = ev.target.closest && ev.target.closest('.dz-copier'); if (!b) return;
  var t = b.getAttribute('data-texte'), ok = function(){ var o = b.textContent; b.textContent = 'Copié'; setTimeout(function(){ b.textContent = o; }, 1500); };
  if (navigator.clipboard) navigator.clipboard.writeText(t).then(ok, function(){}); else ok();
});
majDecision(); setInterval(majDecision, 2000);
})();
"""
