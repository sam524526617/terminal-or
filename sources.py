# -*- coding: utf-8 -*-
"""
SOURCES : téléchargement de toutes les données du terminal
==========================================================

Yahoo Finance, FRED, CFTC (COT), SPDR (GLD), ForexFactory, TreasuryDirect, Fed de New York, Bourse de l'or de
Shanghai, FMI, flux d'actualité, options, OANDA… Chaque fonction charger_* renvoie ses données ou lève une erreur ;
terminal_or.py les lance en parallèle et note le statut de chacune.
"""
import argparse
import calendar
import concurrent.futures as cf
import csv
import hashlib
import html
import io
import json
import logging
import math
import os
import re
import sys
import threading
import time
import webbrowser
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, date
from email.utils import parsedate_to_datetime
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:  # Python < 3.9
    ZoneInfo = None

import numpy as np
import pandas as pd
import requests

import contrat  # série de prix continue : correction du changement de contrat du future
import options  # chaînes d'options du GLD

try:
    import yfinance as yf
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
except ImportError:
    yf = None

from base import (ACTIF, AGE_CACHE, BANQUES_OR, DEVISES_PAIRES, DOSSIER, DOSSIER_CACHE, FUSEAU, MOIS_FR, ONCES_PAR_TONNE, SESSION, STATUT, THEMES_NEWS, UA_NAVIGATEUR, VERROU_YAHOO, http_get, maintenant, nb, normaliser_index, noter, tz_local)


# Marchés suivis sur Yahoo Finance : clé -> (ticker, libellé)
YAHOO = {
    "or": ("GC=F", "Or (future COMEX)"),
    "argent": ("SI=F", "Argent"),
    "cuivre": ("HG=F", "Cuivre"),
    "gdx": ("GDX", "Mines d'or (GDX)"),
    "dxy": ("DX-Y.NYB", "Dollar index (DXY)"),
    "us3m": ("^IRX", "Taux US 3 mois"),
    "us5": ("^FVX", "Taux US 5 ans"),
    "us10": ("^TNX", "Taux US 10 ans"),
    "us30": ("^TYX", "Taux US 30 ans"),
    "brent": ("BZ=F", "Brent"),
    "wti": ("CL=F", "WTI"),
    "spx": ("^GSPC", "S&P 500"),
    "vix": ("^VIX", "VIX"),
    "move": ("^MOVE", "Volatilité obligataire (MOVE)"),
    "gvz": ("^GVZ", "Volatilité implicite de l'or (GVZ)"),
    "usdjpy": ("JPY=X", "USD/JPY"),
    "eurusd": ("EURUSD=X", "EUR/USD"),
    "usdcny": ("CNY=X", "USD/CNY"),
    "usdinr": ("INR=X", "USD/INR"),
}


# Séries de la FRED (téléchargement public, sans clé) : clé -> (code, libellé)
FRED = {
    "reel5": ("DFII5", "Taux réel 5 ans"),
    "reel10": ("DFII10", "Taux réel 10 ans"),
    "reel30": ("DFII30", "Taux réel 30 ans"),
    "be5": ("T5YIE", "Inflation anticipée 5 ans"),
    "be10": ("T10YIE", "Inflation anticipée 10 ans"),
    "fwd5y5y": ("T5YIFR", "Inflation anticipée 5 ans dans 5 ans"),
    "mich": ("MICH", "Inflation attendue par les ménages (Michigan, 1 an)"),
    "us2": ("DGS2", "Taux US 2 ans"),
    "pente2s10s": ("T10Y2Y", "Pente 2 ans / 10 ans"),
    "pente3m10a": ("T10Y3M", "Pente 3 mois / 10 ans"),
    "prime_terme": ("THREEFYTP10", "Prime de terme 10 ans"),
    "effr": ("DFF", "Fed funds effectif"),
    "sofr": ("SOFR", "SOFR"),
    "cible_bas": ("DFEDTARL", "Cible Fed, borne basse"),
    "cible_haut": ("DFEDTARU", "Cible Fed, borne haute"),
    "bilan_fed": ("WALCL", "Bilan de la Fed"),
    "tga": ("WTREGEN", "Compte du Trésor à la Fed (TGA)"),
    "rrp": ("RRPONTSYD", "Reverse repo de la Fed"),
    "hy": ("BAMLH0A0HYM2", "Spread crédit high yield"),
    "ig": ("BAMLC0A0CM", "Spread crédit investment grade"),
    "nfci": ("NFCI", "Conditions financières (Chicago Fed)"),
    "dollar_large": ("DTWEXBGS", "Dollar large (Fed)"),
    "cpi": ("CPIAUCSL", "CPI"),
    "cpi_core": ("CPILFESL", "CPI core"),
    "cpi_ns": ("CPIAUCNS", "CPI brut (pour le glissement annuel)"),
    "cpi_core_ns": ("CPILFENS", "CPI core brut (pour le glissement annuel)"),
    "pce": ("PCEPI", "PCE (indice des prix des dépenses)"),
    "pce_core": ("PCEPILFE", "PCE core"),
    "ppi": ("PPIFIS", "PPI (prix à la production, demande finale)"),
    "ppi_core": ("PPIFES", "PPI core (demande finale hors alim. et énergie)"),
    "chomage": ("UNRATE", "Taux de chômage"),
    "nfp": ("PAYEMS", "Emplois non agricoles"),
    "claims": ("ICSA", "Inscriptions hebdo au chômage"),
    # rubriques macro
    "bce": ("ECBDFR", "Taux de dépôt de la BCE"),
    "hicp_ez": ("CP0000EZ19M086NEST", "Inflation zone euro (IPCH)"),
    "bund10": ("IRLTLT01DEM156N", "Taux 10 ans Allemagne"),
    "oat10": ("IRLTLT01FRM156N", "Taux 10 ans France"),
    "pib_us": ("A191RL1Q225SBEA", "PIB américain (rythme annualisé)"),
    "indpro": ("INDPRO", "Production industrielle US"),
    "ventes": ("RSAFS", "Ventes au détail US"),
    "confiance": ("UMCSENT", "Confiance des ménages (Michigan)"),
}


# Carnet d'ordres et de positions OANDA (optionnel, compte démo gratuit) : secret GitHub OANDA_TOKEN.
# Données des clients particuliers d'OANDA sur XAU/USD, mises à jour toutes les 20 minutes environ.
OANDA_INSTRUMENT = "XAU_USD"


OANDA_HOTES = ("https://api-fxpractice.oanda.com", "https://api-fxtrade.oanda.com")  # démo d'abord, puis réel


# Fil d'actualité élargi (squawk) : flux RSS de sites financiers, classés par rubrique (or, macro, marchés, monde).
# (nom, adresse, rubrique, langue). Un flux qui ne répond pas est simplement ignoré.
FLUX_ACTU = [
    ("La Tribune", "https://www.latribune.fr/feed.xml", "macro", "fr"),
    ("Le Monde", "https://www.lemonde.fr/economie/rss_full.xml", "macro", "fr"),
    ("Le Figaro", "https://www.lefigaro.fr/rss/figaro_economie.xml", "macro", "fr"),
    ("BFM Business", "https://www.bfmtv.com/rss/economie/", "macro", "fr"),
    ("Investing.com", "https://fr.investing.com/rss/news.rss", "marches", "fr"),
    ("Investing.com", "https://fr.investing.com/rss/news_11.rss", "or", "fr"),
    ("France 24", "https://www.france24.com/fr/eco-tech/rss", "monde", "fr"),
    ("BCE", "https://www.ecb.europa.eu/rss/press.html", "macro", "fr"),
    ("CNBC", "https://www.cnbc.com/id/20910258/device/rss/rss.html", "marches", "en"),
    ("CNBC", "https://www.cnbc.com/id/10000664/device/rss/rss.html", "macro", "en"),
    ("MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_topstories", "marches", "en"),
    ("investingLive", "https://investinglive.com/feed/news", "marches", "en"),
    ("Bloomberg", "https://feeds.bloomberg.com/markets/news.rss", "marches", "en"),
    ("Bloomberg", "https://feeds.bloomberg.com/economics/news.rss", "macro", "en"),
    ("WSJ", "https://feeds.content.dowjones.io/public/rss/RSSMarketsMain", "marches", "en"),
    ("Financial Times", "https://www.ft.com/markets?format=rss", "marches", "en"),
    ("Investing.com", "https://www.investing.com/rss/news_11.rss", "or", "en"),
    ("FXEmpire", "https://www.fxempire.com/api/v1/en/articles/rss/news", "marches", "en"),
    ("Mining.com", "https://www.mining.com/feed/", "or", "en"),
]


# Requêtes Google Actualités supplémentaires pour le fil (en plus des thèmes de la page Actualités)
FIL_GOOGLE = [
    ("macro", "BCE OR inflation OR croissance OR récession OR chômage OR PIB"),
    ("marches", "\"Wall Street\" OR \"CAC 40\" OR Bourse OR obligations OR \"taux d'intérêt\""),
    ("marches", "dollar OR euro OR devises OR yen OR yuan"),
    ("monde", "géopolitique OR Chine OR Russie OR Ukraine OR \"Moyen-Orient\" OR OPEP"),
    ("or", "\"métaux précieux\" OR argent OR platine OR \"banques centrales\" or"),
]


NEWS_FR = {"hl": "fr", "gl": "FR", "ceid": "FR:fr"}       # titres de presse en français (page or)


NEWS_EN = {"hl": "en-US", "gl": "US", "ceid": "US:en"}


def langue_news():
    return NEWS_FR if ACTIF["sym"] == "XAU/USD" else NEWS_EN


# Depuis les serveurs de GitHub, la FRED et les sites de la Fed laissent en attente les requêtes qui se présentent
# comme un navigateur, mais répondent aussitôt à un client de type script. On essaie donc les deux, dans cet ordre.
UA_SCRIPT = "curl/8.5.0"


AGENTS_OFFICIELS = (UA_SCRIPT, UA_NAVIGATEUR)


def _niveau(df, champ):
    """Sous-tableau d'un champ (Close, High...) quel que soit le format de colonnes de yfinance."""
    if isinstance(df.columns, pd.MultiIndex):
        for lvl in (0, 1):
            if champ in df.columns.get_level_values(lvl):
                sub = df.xs(champ, axis=1, level=lvl)
                return sub if isinstance(sub, pd.DataFrame) else sub.to_frame()
        return None
    return df[[champ]] if champ in df.columns else None


def extraire_close(df, tickers):
    """Cours de clôture d'un yf.download (plusieurs tickers), index = dates."""
    if df is None or len(df) == 0:
        return pd.DataFrame()
    c = _niveau(df, "Close")
    if c is None:
        return pd.DataFrame()
    c = c.copy()
    if not isinstance(df.columns, pd.MultiIndex):
        c.columns = [tickers[0]]
    c.index = normaliser_index(c.index)
    return c


def extraire_ohlcv(df, ticker):
    """Open/High/Low/Close/Volume d'un seul ticker, index conservé tel quel."""
    if df is None or len(df) == 0:
        return pd.DataFrame()
    cols = {}
    for champ in ("Open", "High", "Low", "Close", "Volume"):
        sub = _niveau(df, champ)
        if sub is None:
            continue
        cols[champ.lower()] = sub[ticker] if ticker in sub.columns else sub.iloc[:, 0]
    if "close" not in cols:
        return pd.DataFrame()
    return pd.DataFrame(cols).dropna(subset=["close"])


def telecharger_yahoo(tickers, periode, intervalle="1d"):
    for _ in range(2):
        try:
            with VERROU_YAHOO:
                df = yf.download(tickers, period=periode, interval=intervalle, progress=False,
                                 auto_adjust=False, threads=True)
            if df is not None and len(df):
                return df
        except Exception:
            pass
        time.sleep(3)
    return None


def charger_yahoo():
    if yf is None:
        raise RuntimeError("module yfinance absent (pip install yfinance)")
    tickers = [t for t, _ in YAHOO.values()]
    close = extraire_close(telecharger_yahoo(tickers, "2y"), tickers)
    out = {}
    for cle, (t, _) in YAHOO.items():
        if t in close.columns:
            s = close[t].dropna()
            if len(s):
                out[cle] = s
    for cle in ("us3m", "us5", "us10", "us30"):  # certains flux cotent le taux x10
        if cle in out and out[cle].iloc[-1] > 20:
            out[cle] = out[cle] / 10
    if "or" not in out:
        raise RuntimeError("cours de l'or introuvable sur Yahoo")
    manquants = [YAHOO[k][1] for k in YAHOO if k not in out]
    noter("Yahoo Finance", True, ("manquants : " + ", ".join(manquants)) if manquants else "")
    return out


def charger_intraday():
    """Bougies 15 min de l'or sur 5 jours (heure de Paris) + bougies quotidiennes pour l'ATR."""
    if yf is None:
        return None
    ib = extraire_ohlcv(telecharger_yahoo("GC=F", "60d", "15m"), "GC=F")
    if ib.empty:
        ib = extraire_ohlcv(telecharger_yahoo("GC=F", "5d", "15m"), "GC=F")
    jb = extraire_ohlcv(telecharger_yahoo("GC=F", "1y", "1d"), "GC=F")
    hb = extraire_ohlcv(telecharger_yahoo("GC=F", "730d", "1h"), "GC=F")
    if ib.empty:
        noter("Yahoo intraday", False, "bougies 15 min indisponibles")
        return None
    info_contrat = None
    if contrat is not None and not hb.empty:
        # GC=F saute de 20 à 60 $ quand il change d'échéance : on rend la série continue avant toute analyse
        ib, hb, jb, info_contrat = contrat.corriger(
            lambda tk, per, itv: extraire_ohlcv(telecharger_yahoo(tk, per, itv), tk), ib, hb, jb, maintenant().date())
        if info_contrat.get("erreur"):
            noter("Contrat du future", False, info_contrat["erreur"])
        else:
            nb_s = len(info_contrat.get("sauts") or [])
            noter("Contrat du future", True, f"échéance {info_contrat['libelle']}, {nb_s} changement{'s' if nb_s > 1 else ''} corrigé{'s' if nb_s > 1 else ''}")
    idx = pd.to_datetime(ib.index)
    if idx.tz is None:
        idx = idx.tz_localize("UTC")
    tz = tz_local()
    ib.index = idx.tz_convert(tz) if tz else idx
    if not jb.empty:
        jb.index = normaliser_index(jb.index)
    if not hb.empty:
        hidx = pd.to_datetime(hb.index)
        if hidx.tz is None:
            hidx = hidx.tz_localize("UTC")
        hb.index = hidx.tz_convert(tz) if tz else hidx
    noter("Yahoo intraday", True, f"{len(ib)} bougies 15 min, {len(hb)} bougies horaires")
    return {"barres": ib, "jours": jb, "heures": hb, "contrat": info_contrat}


CODES_MOIS = "FGHJKMNQUVXZ"


def charger_zq():
    """Futures fed funds (CBOT ZQ) : taux moyen attendu pour chacun des 16 prochains mois."""
    if yf is None:
        return {}
    now = maintenant()
    contrats = []
    for i in range(0, 16):
        m = (now.month - 1 + i) % 12 + 1
        a = now.year + (now.month - 1 + i) // 12
        contrats.append((f"ZQ{CODES_MOIS[m - 1]}{str(a)[2:]}.CBT", a, m))
    close = extraire_close(telecharger_yahoo([c[0] for c in contrats], "5d"), [c[0] for c in contrats])
    out = {}
    for t, a, m in contrats:
        if t in close.columns and close[t].dropna().size:
            out[(a, m)] = 100 - float(close[t].dropna().iloc[-1])
    noter("Futures fed funds", bool(out), f"{len(out)} échéances" if out else "contrats introuvables")
    return out


def charger_courbe_or():
    """Prix des 4 prochaines échéances actives de l'or COMEX (févr., avr., juin, août, oct., déc.)."""
    if yf is None:
        return []
    now = maintenant()
    actifs = [2, 4, 6, 8, 10, 12]
    contrats, a, m = [], now.year, now.month
    while len(contrats) < 5:
        if m > 12:
            m, a = 1, a + 1
        if m in actifs and (date(a, m, 27) - now.date()).days > 3:
            contrats.append((f"GC{CODES_MOIS[m - 1]}{str(a)[2:]}.CMX", a, m))
        m += 1
    close = extraire_close(telecharger_yahoo([c[0] for c in contrats], "5d"), [c[0] for c in contrats])
    out = []
    for t, a, m in contrats:
        if t in close.columns and close[t].dropna().size:
            ech = date(a, m, 27)
            out.append({"libelle": f"{MOIS_FR[m - 1]} {a}", "prix": float(close[t].dropna().iloc[-1]),
                        "echeance": ech, "proche": (ech - now.date()).days <= 35})
    noter("Courbe des futures or", len(out) >= 2, f"{len(out)} échéances" if out else "indisponible")
    return out


def charger_fred_serie(code, depuis):
    txt = http_get("https://fred.stlouisfed.org/graph/fredgraph.csv", {"id": code, "cosd": depuis}, ttl_min=30,
                   timeout=15, agents=AGENTS_OFFICIELS, valider=lambda t: t.lstrip().lower().startswith(("date", "observation")))
    df = pd.read_csv(io.StringIO(txt))
    dates = pd.to_datetime(df[df.columns[0]], errors="coerce")
    vals = pd.to_numeric(df[df.columns[-1]], errors="coerce")
    s = pd.Series(vals.values, index=dates).dropna()
    s.index = normaliser_index(s.index)
    return s


def charger_yahoo_long():
    """Six ans de clôtures pour l'apprentissage de l'analyse fondamentale (rubrique ANA) : n'alimente rien d'autre."""
    if yf is None:
        return None
    cles = ["or", "dxy", "us10", "brent", "spx", "vix", "usdjpy", "usdcny", "usdinr", "eurusd", "gdx", "argent"]
    tickers = [YAHOO[k][0] for k in cles]
    close = extraire_close(telecharger_yahoo(tickers, "6y"), tickers)
    out = {}
    for k in cles:
        t_ = YAHOO[k][0]
        if t_ in close.columns and close[t_].notna().sum() > 300:
            s = close[t_].dropna()
            out[k] = s / 10 if k == "us10" and s.iloc[-1] > 20 else s
    noter("Yahoo historique long (6 ans)", bool(out), f"{len(out)} séries")
    return out or None


def charger_fred():
    depuis = (datetime.now() - timedelta(days=6 * 365 + 60)).strftime("%Y-%m-%d")
    out, erreurs = {}, []
    with cf.ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(charger_fred_serie, code, depuis): cle for cle, (code, _) in FRED.items()}
        for f in cf.as_completed(futs):
            cle = futs[f]
            try:
                s = f.result()
                if len(s):
                    out[cle] = s
            except Exception:
                erreurs.append(FRED[cle][0])
    if not out:
        raise RuntimeError("aucune série FRED récupérée")
    noter("FRED (Fed de St. Louis)", True, ("séries manquantes : " + ", ".join(sorted(erreurs))) if erreurs else
          f"{len(out)} séries")
    return out


def _champ(cles, doit, exclure=()):
    cand = [k for k in cles if all(d in k for d in doit) and not any(e in k for e in exclure)]
    cand.sort(key=len)
    return cand[0] if cand else None


def charger_cot():
    """Positionnement sur l'or COMEX (code CFTC 088691) : fonds, swap dealers, producteurs."""
    sources = [
        ("72hh-3qpy", {"mm": "m_money", "swap": "swap", "prod": "prod_merc"}, "managed money"),
        ("6dca-aqww", {"mm": "noncomm"}, "non commerciaux"),
    ]
    exclure = ("change", "pct", "traders", "spread", "_old", "_other", "conc")
    derniere_erreur = None
    for dataset, groupes, categorie in sources:
        url = f"https://publicreporting.cftc.gov/resource/{dataset}.json"
        for params in (
            {"cftc_contract_market_code": "088691", "$order": "report_date_as_yyyy_mm_dd DESC", "$limit": "400"},
            {"cftc_contract_market_code": "088691", "$limit": "5000"},
        ):
            try:
                lignes = json.loads(http_get(url, params, ttl_min=180))
                if not lignes:
                    continue
                cles = set().union(*[l.keys() for l in lignes])
                f_date = _champ(cles, ("report_date",))
                f_oi = _champ(cles, ("open_interest",), ("change", "pct", "_old", "_other"))
                if not f_date:
                    continue
                cols = {"date": pd.to_datetime([l.get(f_date) for l in lignes], errors="coerce")}
                cols["oi"] = pd.to_numeric([l.get(f_oi) for l in lignes], errors="coerce") if f_oi else np.nan
                for g, motif in groupes.items():
                    fl, fs = _champ(cles, (motif, "long"), exclure), _champ(cles, (motif, "short"), exclure)
                    if fl and fs:
                        cols[g + "_long"] = pd.to_numeric([l.get(fl) for l in lignes], errors="coerce")
                        cols[g + "_short"] = pd.to_numeric([l.get(fs) for l in lignes], errors="coerce")
                if "mm_long" not in cols:
                    continue
                df = pd.DataFrame(cols).dropna(subset=["date", "mm_long", "mm_short"])
                df = df.drop_duplicates("date").sort_values("date").tail(400).reset_index(drop=True)
                for g in groupes:
                    if g + "_long" in df:
                        df[g + "_net"] = df[g + "_long"] - df[g + "_short"]
                df["long"], df["short"], df["net"] = df["mm_long"], df["mm_short"], df["mm_net"]
                df.attrs["categorie"] = categorie
                noter("CFTC (COT)", True, f"catégorie : {categorie}")
                return df
            except Exception as e:
                derniere_erreur = e
    raise RuntimeError(f"COT indisponible ({derniere_erreur})")


def charger_gld():
    """Avoirs en tonnes du plus gros ETF or (SPDR GLD)."""
    url = "https://www.spdrgoldshares.com/assets/dynamic/GLD/GLD_US_archive_EN.csv"
    try:
        txt = http_get(url, ttl_min=120, agents=(UA_NAVIGATEUR, UA_SCRIPT), valider=lambda t: "tonne" in t[:8000].lower())
    except Exception:
        # pour le diagnostic : que renvoie le site exactement ?
        try:
            brut = SESSION.get(url, timeout=20, headers={"User-Agent": UA_NAVIGATEUR})
            debut_txt = re.sub(r"\s+", " ", brut.text[:70])
            raise RuntimeError(f"fichier GLD indisponible (HTTP {brut.status_code}, début : « {debut_txt} »)")
        except RuntimeError:
            raise
        except Exception as e2:
            raise RuntimeError(f"fichier GLD indisponible ({type(e2).__name__})")
    lignes = txt.splitlines()
    debut = next((i for i, l in enumerate(lignes) if "tonne" in l.lower()), None)
    if debut is None:
        raise RuntimeError("fichier GLD : colonne des tonnes introuvable")
    lecteur = csv.reader(lignes[debut:])
    entete = next(lecteur)
    col = next(i for i, h in enumerate(entete) if "tonne" in h.lower())
    dates, vals = [], []
    for r in lecteur:
        if len(r) > col:
            dates.append(r[0].strip())
            vals.append(r[col].replace(",", "").strip())
    try:
        index = pd.to_datetime(dates, errors="coerce", format="mixed", dayfirst=True)
    except (TypeError, ValueError):
        index = pd.to_datetime(dates, errors="coerce", dayfirst=True)
    s = pd.Series(pd.to_numeric(vals, errors="coerce"), index=index)
    s = s[s.index.notna()].dropna().sort_index()
    s = s[~s.index.duplicated(keep="last")]
    if s.empty:
        raise RuntimeError("fichier GLD illisible")
    noter("SPDR Gold Shares (GLD)", True)
    return s


def charger_shanghai():
    """Prix de référence de l'or à Shanghai (Bourse de l'or de Shanghai, SGE), en yuans par gramme, un point par séance.
    Séance de l'après-midi (14 h 15, heure de Pékin), à défaut celle du matin."""
    j = json.loads(http_get("https://www.sge.com.cn/graph/DayilyJzj", ttl_min=120, agents=(UA_NAVIGATEUR,),
                            valider=lambda t: t.lstrip().startswith("{")))
    pts = j.get("wp") or j.get("zp") or []
    if len(pts) < 50:
        raise RuntimeError("série SGE trop courte")
    idx = (pd.to_datetime([p_[0] for p_ in pts], unit="ms", utc=True) + pd.Timedelta(hours=8)).tz_localize(None).normalize()
    s = pd.Series([float(p_[1]) for p_ in pts], index=idx)
    s = s[~s.index.duplicated(keep="last")].sort_index()
    noter("Bourse de l'or de Shanghai (SGE)", True, f"{len(s)} séances, dernière le {s.index[-1]:%d/%m}")
    return s


def charger_banques():
    """Réserves d'or des banques centrales qui achètent le plus (FMI, données IRFCL, en onces), mois par mois.
    Publiées avec un à deux mois de retard. Plus le dernier titre d'actualité sur leurs achats."""
    depuis_ = (maintenant() - timedelta(days=760)).strftime("%Y-%m")
    pays, series = [], {}

    def un(code):
        url = (f"https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/IRFCL/+/{code}.IRFCLDT1_IRFCL56V_FTO.*.M"
               f"?c%5BTIME_PERIOD%5D=ge:{depuis_}")
        j = json.loads(http_get(url, ttl_min=720, agents=(UA_SCRIPT,), valider=lambda t: t.lstrip().startswith("{")))
        st = j["data"]["structures"][0]
        temps = [v.get("value", v.get("id")) for v in st["dimensions"]["observation"][0]["values"]]
        for _k, v in (j["data"]["dataSets"][0].get("series") or {}).items():
            obs = {temps[int(i)]: float(o[0]) for i, o in (v.get("observations") or {}).items() if o and o[0] not in (None, "")}
            if obs:
                s = pd.Series(obs)
                s.index = pd.to_datetime([x.replace("-M", "-") for x in s.index])
                return (s.sort_index() / ONCES_PAR_TONNE)      # onces -> tonnes
        return None
    def un_sur(code):
        try:
            return un(code)
        except Exception:
            return None
    with cf.ThreadPoolExecutor(max_workers=5) as ex:
        res = dict(zip([c for c, _ in BANQUES_OR], ex.map(un_sur, [c for c, _ in BANQUES_OR])))
    for code, nom in BANQUES_OR:
        s = res.get(code)
        if s is None or len(s) < 4:
            continue
        series[code] = s
        pays.append({"code": code, "nom": nom, "t": float(s.iloc[-1]), "mois": s.index[-1],
                     "d1": float(s.iloc[-1] - s.iloc[-2]), "d3": float(s.iloc[-1] - s.iloc[-4]),
                     "d12": float(s.iloc[-1] - s.iloc[-13]) if len(s) >= 13 else None})
    if not pays:
        raise RuntimeError("aucune série de réserves d'or (FMI)")
    mois = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
    dern = max(p_["mois"] for p_ in pays)
    df = pd.concat(series, axis=1).sort_index().ffill()
    total = df.sum(axis=1).diff().dropna()
    titre = ""
    try:
        it = lire_rss("https://news.google.com/rss/search", params={"q": "central bank gold buying OR \"gold reserves\" central bank",
                                                                        "hl": "en-US", "gl": "US", "ceid": "US:en"}, ttl_min=180, n=3)
        titre = it[0]["titre"] if it else ""
    except Exception:
        pass
    noter("FMI (réserves d'or des banques centrales)", True, f"{len(pays)} pays, jusqu'à {mois[dern.month - 1]} {dern.year}")
    return {"pays": pays, "dernier": f"{mois[dern.month - 1]} {dern.year}", "serie": total.tail(24), "titre": titre}


def charger_calendrier():
    """Calendrier économique (ForexFactory) : annonces USD à impact moyen et fort, cette semaine et la suivante."""
    bruts = []
    for nom in ("thisweek", "nextweek"):
        try:
            bruts.extend(json.loads(http_get(f"https://nfs.faireconomy.media/ff_calendar_{nom}.json", ttl_min=60)))
        except Exception:
            if nom == "thisweek":
                raise
    tz = tz_local()
    vus, out = set(), []
    for e in bruts:
        if e.get("country") != "USD" or e.get("impact") not in ("High", "Medium"):
            continue
        try:
            d = datetime.fromisoformat(str(e["date"]))
            d = d.astimezone(tz) if tz else d.astimezone()
        except Exception:
            continue
        cle = (e.get("title"), d.isoformat())
        if cle in vus:
            continue
        vus.add(cle)
        out.append({
            "date": d, "titre": e.get("title", ""), "impact": e.get("impact"),
            "prevision": e.get("forecast") or "", "precedent": e.get("previous") or "",
            "reel": e.get("actual") or "",
        })
    out.sort(key=lambda x: x["date"])
    noter("ForexFactory (calendrier)", True, f"{len(out)} annonces USD")
    return out


def lire_rss(url, params=None, ttl_min=10, n=7, agents=(UA_NAVIGATEUR,)):
    tz = tz_local()
    txt = http_get(url, params, ttl_min=ttl_min, agents=agents, valider=lambda t: "<rss" in t[:2000] or "<?xml" in t[:200])
    racine = ET.fromstring(txt.encode("utf-8"))
    items = []
    for it in racine.findall("./channel/item")[:n]:
        titre = (it.findtext("title") or "").strip()
        source = (it.findtext("source") or "").strip()
        if source and titre.endswith(" - " + source):
            titre = titre[: -len(" - " + source)]
        try:
            d = parsedate_to_datetime(it.findtext("pubDate"))
            d = d.astimezone(tz) if tz else d
        except Exception:
            d = None
        items.append({"titre": titre, "lien": (it.findtext("link") or "#").strip(), "source": source, "date": d})
    return items


def charger_news():
    out = {}
    for theme, requete in THEMES_NEWS:
        try:
            out[theme] = lire_rss("https://news.google.com/rss/search",
                                  {"q": requete + " when:2d", **langue_news()})
        except Exception:
            out[theme] = []
    noter("Google News", any(out.values()))
    return out


def charger_saison():
    """Clôtures mensuelles de l'or depuis le début de l'historique Yahoo (saisonnalité sur 20 ans)."""
    c = extraire_close(telecharger_yahoo("GC=F", "max", "1mo"), ["GC=F"])
    if c.empty:
        return None
    s = c.iloc[:, 0].dropna()
    noter("Yahoo historique mensuel", len(s) > 60, f"{len(s)} mois")
    return s


def charger_options():
    """Chaînes d'options du fonds GLD (carte des options), relues au plus toutes les 4 heures."""
    with VERROU_YAHOO:      # yfinance ne supporte pas plusieurs lectures en même temps
        d = options.charger(DOSSIER_CACHE, maintenant())
    noter("Options du GLD (Yahoo)", True, f"{len(d['ech'])} échéances, {sum(sum(l[1] for l in e['calls'] + e['puts']) for e in d['ech']):,} contrats".replace(",", " "))
    return d


# Les flux généralistes (BFM, Le Figaro, MarketWatch…) publient de tout : sport, carrière, high-tech… On ne garde que
# les titres qui parlent de ce qui fait bouger l'or. Les requêtes Google Actualités du fil sont déjà ciblées.
PERTINENT = re.compile(
    r"l['’]or\b|\bgold\b|once d['’]or|m[ée]tal jaune|m[ée]taux pr[ée]cieux|precious metal|bullion|\bsilver\b|\bplatin"
    r"|\bfed\b|r[ée]serve f[ée]d[ée]rale|federal reserve|powell|\bfomc\b|\bbce\b|\becb\b|lagarde|banques? centrales?|central banks?|\bboj\b|\bpboc\b"
    r"|\btaux\b|rate (cut|hike)s?|interest rates?|\byields?\b|rendements? (obligataire|des obligations|du)|obligat|treasur|\bbonds?\b"
    r"|inflation|d[ée]flation|\bcpi\b|\bpce\b|\bppi\b|prix à la (consommation|production)"
    r"|\bdollar|\bdxy\b|eur/usd|euro-dollar|\byen\b|\byuan\b|\bdevises?\b|currenc|forex"
    r"|\bemplois?\b|ch[ôo]mage|\bjobs\b|payrolls?|\bnfp\b|unemployment|\bpib\b|\bgdp\b|r[ée]cession|stagflation|\bism\b|\bpmi\b"
    r"|retail sales|ventes au d[ée]tail|\bd[ée]ficit|\bdettes?\b|\bdebt\b|shutdown|tarifs? douaniers?|\btariffs?\b|droits de douane|guerre commerciale|trade war"
    r"|p[ée]trole|\boil\b|\bbrent\b|\bwti\b|\bopep\b|\bopec\b|g[ée]opolit|geopolit|sanctions?\b|\bguerre\b|\bwar\b|conflit|conflict"
    r"|\biran|isra[ëe]l|ukraine|russie|russia|\bchine\b|\bchina\b|ta[ïi]wan|missile|\btrump\b"
    r"|wall street|\bbourses?\b|\bmarch[ée]s?\b|\bmarkets?\b|\bstocks?\b|s&p|nasdaq|\bdow\b|cac 40|\bkrach|\bcrash|sell-?off|volatilit|\bvix\b",
    re.I)


# Sport et faits divers : « l'Euro » de handball, « la guerre » des clubs… ne parlent pas de l'or
HORS_SUJET = re.compile(
    r"\beuro\s?20\d\d|\bl['’]euro\b(?! ?(/|-|recule|monte|baisse|grimpe|chute|face|contre|dollar|fort|faible))|coupe du monde|ligue (1|2|des champions)|champions league"
    r"|football|\bfoot\b|handball|basket|rugby|tennis|cyclisme|\bjo\b|jeux olympiques|s[ée]lectionneu|\bmatch\b|\bbuts?\b|\bpsg\b|\bom\b|mercato|l['’][ée]quipe de france",
    re.I)


def pertinent(titre):
    t = titre or ""
    return bool(PERTINENT.search(t)) and not HORS_SUJET.search(t)


def charger_fil():
    """Fil élargi : flux RSS de sites financiers + requêtes Google Actualités par rubrique, en parallèle.
    Les flux généralistes sont filtrés : seuls les titres pertinents pour l'or sont gardés."""
    taches = [(nom, url, None, cat, lg) for nom, url, cat, lg in dict.fromkeys(FLUX_ACTU)]
    taches += [("", "https://news.google.com/rss/search", {"q": q + " when:2d", **NEWS_FR}, cat, "fr") for cat, q in FIL_GOOGLE]
    out, ok, ko = [], [], []

    def un(t):
        nom, url, params, cat, lg = t
        its = lire_rss(url, params, ttl_min=10, n=30, agents=(UA_NAVIGATEUR, UA_SCRIPT))
        # tout est trié : les flux généralistes comme les recherches Google (« or », « argent », « euro » ramènent du sport)
        its = [it for it in its if pertinent(it.get("titre"))]
        for it in its:
            it.update({"cat": cat, "lang": lg, "source": it.get("source") or nom})
        return t, its
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for fut in cf.as_completed([ex.submit(un, t) for t in taches]):
            try:
                t, its = fut.result()
                out += its
                (ok if its else ko).append(t[0] or "Google Actualités")
            except Exception:
                pass
    noms_ok = sorted(set(ok))
    noter("Fil d'actualité (sites financiers)", bool(out), f"{len(out)} titres · " + ", ".join(noms_ok)[:300])
    return out


def charger_news_7j():
    """Titres sur l'or des 7 derniers jours, pour expliquer les séances passées."""
    out = []
    for q in ("\"cours de l'or\" OR \"prix de l'or\" OR \"once d'or\" when:7d",
              "\"l'or\" chute OR recule OR plonge OR bondit OR grimpe OR rebondit when:7d"):
        try:
            out += lire_rss("https://news.google.com/rss/search", {"q": q, **NEWS_FR}, ttl_min=60, n=40)
        except Exception:
            pass
    return out


def charger_fed_officiel():
    """Communiqués et discours officiels de la Réserve fédérale (flux RSS du Board)."""
    out = {}
    for cle, url in (("communiques", "https://www.federalreserve.gov/feeds/press_all.xml"),
                     ("discours", "https://www.federalreserve.gov/feeds/speeches.xml")):
        try:
            out[cle] = lire_rss(url, ttl_min=30, n=6, agents=AGENTS_OFFICIELS)
        except Exception:
            out[cle] = []
    if any(out.values()):
        noter("Réserve fédérale (RSS)", True)
        return out
    # Secours : les mêmes informations via Google News
    for cle, q in (("communiques", "Fed décision taux OR FOMC" if ACTIF["sym"] == "XAU/USD" else "Federal Reserve statement OR FOMC decision"),
                   ("discours", "Fed gouverneur OR Powell discours" if ACTIF["sym"] == "XAU/USD" else "Fed governor OR Fed chair speech")):
        try:
            out[cle] = lire_rss("https://news.google.com/rss/search",
                                {"q": q + " when:7d", **langue_news()}, n=6)
        except Exception:
            out[cle] = []
    noter("Réserve fédérale (RSS)", any(out.values()), "via Google News (flux officiel indisponible)"
          if any(out.values()) else "flux officiel et secours indisponibles")
    return out


def _csv_tresor(annee, typ):
    url = (f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
           f"{annee}/all?type={typ}&field_tdr_date_value={annee}&page&_format=csv")
    txt = http_get(url, ttl_min=60, agents=AGENTS_OFFICIELS, valider=lambda t: t.lstrip().lower().startswith("date"))
    df = pd.read_csv(io.StringIO(txt))
    df.index = normaliser_index(pd.DatetimeIndex(pd.to_datetime(df[df.columns[0]], errors="coerce", format="%m/%d/%Y")))
    df = df[df.index.notna()]
    df.columns = [str(c).strip().lower() for c in df.columns]
    return df.sort_index()


def charger_tresor():
    """Courbes des taux nominaux et réels publiées par le Trésor américain (secours de la FRED)."""
    annee = maintenant().year
    out = {}
    for typ, champs in (("daily_treasury_yield_curve", {"tr_3m": "3 mo", "tr_2a": "2 yr", "tr_5a": "5 yr",
                                                         "tr_10a": "10 yr", "tr_30a": "30 yr"}),
                        ("daily_treasury_real_yield_curve", {"tr_reel5": "5 yr", "tr_reel10": "10 yr",
                                                              "tr_reel30": "30 yr"})):
        morceaux = []
        for an in (annee - 1, annee):
            try:
                morceaux.append(_csv_tresor(an, typ))
            except Exception:
                pass
        if not morceaux:
            continue
        df = pd.concat(morceaux).sort_index()
        df = df[~df.index.duplicated(keep="last")]
        for cle, col in champs.items():
            if col in df.columns:
                s = pd.to_numeric(df[col], errors="coerce").dropna()
                if len(s):
                    out[cle] = s
    noter("Trésor américain (courbes)", bool(out), f"{len(out)} maturités" if out else "indisponible")
    return out


def charger_nyfed():
    """Taux EFFR (avec la fourchette cible de la Fed) et SOFR, API publique de la Fed de New York."""
    out = {}
    for cle, url in (("effr", "https://markets.newyorkfed.org/api/rates/unsecured/effr/last/500.json"),
                     ("sofr", "https://markets.newyorkfed.org/api/rates/secured/sofr/last/500.json")):
        try:
            lignes = json.loads(http_get(url, ttl_min=60, agents=AGENTS_OFFICIELS)).get("refRates", [])
        except Exception:
            continue
        dates = normaliser_index(pd.to_datetime([l.get("effectiveDate") for l in lignes], errors="coerce"))
        out[cle] = pd.Series(pd.to_numeric([l.get("percentRate") for l in lignes], errors="coerce"),
                             index=dates).dropna().sort_index()
        if cle == "effr":
            for champ, nom in (("targetRateFrom", "cible_bas"), ("targetRateTo", "cible_haut")):
                s = pd.Series(pd.to_numeric([l.get(champ) for l in lignes], errors="coerce"), index=dates)
                if s.notna().any():
                    out[nom] = s.dropna().sort_index()
    noter("Fed de New York (EFFR, SOFR)", bool(out), "" if out else "indisponible")
    return out


def charger_adjudications():
    """Adjudications de dette américaine : calendrier à venir et résultats récents (TreasuryDirect)."""
    base = "https://www.treasurydirect.gov/TA_WS/securities/"
    ok_json = lambda t: t.lstrip().startswith("[")
    avenir = json.loads(http_get(base + "upcoming?format=json", ttl_min=120, agents=AGENTS_OFFICIELS, valider=ok_json))
    try:
        passees = json.loads(http_get(base + "auctioned?format=json&days=400", ttl_min=120,
                                      agents=AGENTS_OFFICIELS, valider=ok_json))
    except Exception:
        passees = []
    noter("TreasuryDirect (adjudications)", True, f"{len(avenir)} à venir")
    return {"avenir": avenir, "passees": passees}


def completer_taux(data):
    """Complète les séries FRED manquantes avec le Trésor et la Fed de New York."""
    f, tr, ny = data["fred"], data.get("tresor") or {}, data.get("nyfed") or {}
    rempl = []
    for cle, src in (("reel5", tr.get("tr_reel5")), ("reel10", tr.get("tr_reel10")), ("reel30", tr.get("tr_reel30")),
                     ("us2", tr.get("tr_2a")), ("effr", ny.get("effr")), ("sofr", ny.get("sofr")),
                     ("cible_bas", ny.get("cible_bas")), ("cible_haut", ny.get("cible_haut"))):
        if cle not in f and src is not None and len(src):
            f[cle] = src
            rempl.append(cle)
    for cle, nom, reel in (("be5", "tr_5a", "tr_reel5"), ("be10", "tr_10a", "tr_reel10")):
        if cle not in f and tr.get(nom) is not None and tr.get(reel) is not None:
            be = (tr[nom] - tr[reel]).dropna()
            if len(be):
                f[cle] = be
                rempl.append(cle)
    if "pente2s10s" not in f and tr.get("tr_2a") is not None and tr.get("tr_10a") is not None:
        f["pente2s10s"] = (tr["tr_10a"] - tr["tr_2a"]).dropna()
        rempl.append("pente2s10s")
    if "pente3m10a" not in f and tr.get("tr_3m") is not None and tr.get("tr_10a") is not None:
        f["pente3m10a"] = (tr["tr_10a"] - tr["tr_3m"]).dropna()
        rempl.append("pente3m10a")
    if rempl:
        st = STATUT.get("FRED (Fed de St. Louis)", {})
        noter("FRED (Fed de St. Louis)", bool(f), (st.get("message", "") + " ; " if st.get("message") else "") +
              "complété par le Trésor et la Fed de New York : " + ", ".join(rempl))


XAUS_SPOT = "https://xaus.com/api/v1/spot"


XAUS_INTRADAY = "https://xaus.com/api/v1/intraday"


def charger_spot_xaus():
    """Spot XAU/USD (XAUS, gratuit, sans clé) et son historique échantillonné toutes les 2 minutes. Sert de prix de
    référence unique : la page lit la même source en direct."""
    j = json.loads(http_get(XAUS_SPOT, {"compact": "1"}, ttl_min=0, agents=(UA_NAVIGATEUR, UA_SCRIPT),
                            valider=lambda t: "spot_usd_oz" in t))
    spot = float(j["spot_usd_oz"])
    etat = (j.get("data_state") or {}).get("status", "fresh")
    quand = (j.get("data_state") or {}).get("as_of") or j.get("price_as_of") or j.get("updated_at")
    serie = None
    try:
        ji = json.loads(http_get(XAUS_INTRADAY, {"symbol": "xau", "hours": "48"}, ttl_min=0,
                                 agents=(UA_NAVIGATEUR, UA_SCRIPT), valider=lambda t: "points" in t))
        pts = ji.get("points") or []
        if pts:
            idx = pd.to_datetime([p_.get("t") for p_ in pts], utc=True, errors="coerce")
            serie = pd.Series([float(p_.get("p")) for p_ in pts], index=idx).dropna().sort_index()
            tz = tz_local()
            if tz:
                serie.index = serie.index.tz_convert(tz)
    except Exception:
        serie = None
    noter("XAUS (spot XAU/USD)", etat != "unavailable", f"spot {nb(spot, 2)} ({etat})"
          + (f", {len(serie)} points intraday" if serie is not None else ""))
    return {"spot": spot, "quand": quand, "etat": etat, "serie": serie}


def charger_oanda():
    """Carnet d'ordres et carnet de positions des clients OANDA sur XAU/USD (jeton démo gratuit)."""
    jeton = os.environ.get("OANDA_TOKEN", "").strip()
    if not jeton:
        return None
    erreurs = []
    for hote in OANDA_HOTES:
        out = {}
        try:
            for nom in ("orderBook", "positionBook"):
                r = SESSION.get(f"{hote}/v3/instruments/{OANDA_INSTRUMENT}/{nom}", timeout=20,
                                headers={"Authorization": f"Bearer {jeton}", "Accept-Datetime-Format": "RFC3339",
                                         "User-Agent": UA_SCRIPT})
                if r.status_code in (401, 403):
                    raise PermissionError(f"jeton refusé (HTTP {r.status_code})")
                r.raise_for_status()
                livre = r.json().get(nom) or {}
                if not livre.get("buckets"):
                    raise RuntimeError(f"{nom} vide")
                out[nom] = livre
            t = out["orderBook"].get("time", "")
            noter("OANDA (carnets d'ordres et de positions)", True,
                  ("compte démo" if "practice" in hote else "compte réel") + (f", instantané {t[11:16]} UTC" if t else ""))
            return out
        except Exception as e:
            erreurs.append(f"{'démo' if 'practice' in hote else 'réel'} : {str(e)[:60]}")
    raise RuntimeError(" ; ".join(erreurs))


def charger_intermarche():
    """Bougies 15 min de l'or, du dollar, du taux 10 ans et de l'argent (5 jours), heure de Paris."""
    if yf is None:
        return None
    tick = ["GC=F", "DX-Y.NYB", "^TNX", "SI=F", "2YY=F", "ZT=F"]
    df = telecharger_yahoo(tick, "5d", "15m")
    c = _niveau(df, "Close") if df is not None and len(df) else None
    if c is None or c.empty:
        noter("Yahoo intermarché 15 min", False, "indisponible")
        return None
    idx = pd.to_datetime(c.index)
    if idx.tz is None:
        idx = idx.tz_localize("UTC")
    tz = tz_local()
    c = c.copy()
    c.index = idx.tz_convert(tz) if tz else idx
    if "^TNX" in c and c["^TNX"].dropna().size and c["^TNX"].dropna().iloc[-1] > 20:
        c["^TNX"] = c["^TNX"] / 10
    # US 2 ans en % : le future micro cote le taux ; à défaut, on déduit la variation du prix du T-Note 2 ans
    if "2YY=F" in c and c["2YY=F"].dropna().size and 0 < c["2YY=F"].dropna().iloc[-1] < 20:
        c["US2Y"] = c["2YY=F"]
    elif "ZT=F" in c and c["ZT=F"].dropna().size:
        zt = c["ZT=F"]
        c["US2Y"] = 4.0 - (zt / zt.dropna().iloc[-1] - 1) * 100 / 1.9  # duration ~1,9 : 1 % de prix ≈ 53 pb
    noter("Yahoo intermarché 15 min", True, ", ".join(t for t in tick if t in c and c[t].dropna().size))
    return c


def charger_devises():
    """Paires majeures et DXY : 6 mois en journalier, 5 jours en 15 min (pour les variations sur 1 h et 4 h)."""
    if yf is None:
        return None
    tick = list(DEVISES_PAIRES) + ["DX-Y.NYB"]
    jour = extraire_close(telecharger_yahoo(tick, "6mo", "1d"), tick)
    m15 = telecharger_yahoo(tick, "5d", "15m")
    c15 = _niveau(m15, "Close") if m15 is not None and len(m15) else None
    if c15 is not None and len(c15):
        c15 = c15.copy()
        idx = pd.to_datetime(c15.index)
        if idx.tz is None:
            idx = idx.tz_localize("UTC")
        tz = tz_local()
        c15.index = idx.tz_convert(tz) if tz else idx
    if jour is None or jour.empty:
        noter("Yahoo devises", False, "indisponible")
        return None
    manq = [t for t in tick if t not in jour.columns]
    noter("Yahoo devises", True, ("manquants : " + ", ".join(manq)) if manq else "")
    return {"jour": jour, "m15": c15}
