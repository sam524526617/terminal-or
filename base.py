# -*- coding: utf-8 -*-
"""
BASE : outils communs du terminal
=================================

Réglages partagés (fuseau, dossiers, actif suivi), requêtes HTTP avec cache, horloge, formatage des nombres et
statut de chaque source de données (affiché en bas de page). Utilisé par terminal_or.py et par sources.py.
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

FUSEAU = "Europe/Paris"


DOSSIER = Path(__file__).resolve().parent


DOSSIER_CACHE = DOSSIER / ".cache_terminal_or"


# Thèmes d'actualité (Google News) : (titre affiché, requête)
THEMES_NEWS = [
    ("Or", "\"cours de l'or\" OR \"prix de l'or\" OR \"once d'or\""),
    ("Fed et taux", "Fed taux OR \"Réserve fédérale\" OR \"taux américains\""),
    ("Pétrole et géopolitique", "\"prix du pétrole\" OR Iran OR Ormuz"),
    ("Flux et banques centrales", "\"banques centrales\" or OR \"ETF or\" OR \"réserves d'or\""),
]


MOIS_FR = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


ONCES_PAR_TONNE = 32150.7466


ACTIF = {"nom": "l'or", "Nom": "L'or", "sym": "XAU/USD", "de": "de l'or", "cfg_js": {},
         "titre": "TERMINAL OR", "court": "Or", "page": "Terminal or", "marche": "Marché de l'or",
         "spot": "XAU/USD spot", "future": "future COMEX", "tv_pays": "us", "mini": "or", "rs": "Gold Relative Strength",
          "semaine": "Annonces à fort impact, décision de la Fed et adjudications du Trésor.",
         "reg_spread": "Spread moyen de ton broker sur XAU/USD ($)",
         # Sélecteur entre les pages : (libellé, lien relatif, page courante)
         "pages": [("Or", "./", True)]}


SESSION = requests.Session()


UA_NAVIGATEUR = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                 "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")


SESSION.headers.update({"Accept-Language": "en-US,en;q=0.9"})


# Statut de chaque source, affiché en bas de page : nom -> dict(ok, message, heure)
STATUT = {}


def tz_local():
    if ZoneInfo is None:
        return None
    try:
        return ZoneInfo(FUSEAU)
    except Exception:
        return None


def maintenant():
    tz = tz_local()
    return datetime.now(tz) if tz else datetime.now().astimezone()


def noter(source, ok, message=""):
    STATUT[source] = {"ok": ok, "message": message, "heure": maintenant()}


def http_get(url, params=None, ttl_min=0, timeout=20, agents=(UA_NAVIGATEUR,), valider=None):
    """GET avec cache disque et plusieurs identités de client. Si la source tombe, on ressert la dernière
    version en cache (et on le signale via AGE_CACHE). valider(texte) peut rejeter une page d'erreur."""
    cle = hashlib.md5((url + json.dumps(params or {}, sort_keys=True)).encode()).hexdigest()
    fichier = DOSSIER_CACHE / cle
    if ttl_min and fichier.exists() and time.time() - fichier.stat().st_mtime < ttl_min * 60:
        return fichier.read_text(encoding="utf-8")
    erreur = None
    for ua in agents:
        try:
            r = SESSION.get(url, params=params, timeout=timeout, headers={"User-Agent": ua})
            r.raise_for_status()
            texte = r.text
            if valider and not valider(texte):
                raise RuntimeError("réponse inattendue (page d'erreur ou format changé)")
            DOSSIER_CACHE.mkdir(exist_ok=True)
            fichier.write_text(texte, encoding="utf-8")
            return texte
        except Exception as e:
            erreur = e
    if fichier.exists():  # donnée périmée mais utilisable... si elle passe la même vérification
        ancien = fichier.read_text(encoding="utf-8")
        if valider is None or valider(ancien):
            AGE_CACHE[url] = (time.time() - fichier.stat().st_mtime) / 3600
            return ancien
        try:
            fichier.unlink()  # vieux fichier invalide (page d'erreur enregistrée par une ancienne version)
        except Exception:
            pass
    raise erreur


AGE_CACHE = {}  # url -> âge en heures d'une donnée resservie depuis le cache


def normaliser_index(idx):
    idx = pd.to_datetime(idx)
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_localize(None)
    return idx.normalize()


def nb(x, d=2, signe=False, unite=""):
    """Format français : espace fine pour les milliers, virgule décimale, vrai signe moins."""
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return "n.d."
    try:
        x = round(float(x), d) + 0.0  # évite l'affichage de "−0"
    except (TypeError, ValueError):
        return "n.d."
    s = f"{abs(x):,.{d}f}".replace(",", "\u202f").replace(".", ",")
    if x < 0:
        s = "\u2212" + s
    elif signe and x > 0:
        s = "+" + s
    return s + (("\u00a0" + unite) if unite else "")


VERROU_YAHOO = threading.Lock()  # yfinance n'aime pas les téléchargements simultanés


BANQUES_OR = [("CHN", "Chine"), ("POL", "Pologne"), ("IND", "Inde"), ("TUR", "Turquie"), ("CZE", "Tchéquie"),
              ("KAZ", "Kazakhstan"), ("UZB", "Ouzbékistan"), ("QAT", "Qatar"), ("HUN", "Hongrie"), ("SGP", "Singapour")]


# paire Yahoo -> (devise, sens) : sens 1 si la paire cote la devise en dollars (EUR/USD), -1 si elle cote des
# unités de la devise pour 1 dollar (USD/JPY)
DEVISES_PAIRES = {"EURUSD=X": ("EUR", 1), "GBPUSD=X": ("GBP", 1), "AUDUSD=X": ("AUD", 1),
                  "JPY=X": ("JPY", -1), "CHF=X": ("CHF", -1), "CAD=X": ("CAD", -1)}
