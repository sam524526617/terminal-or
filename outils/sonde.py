# -*- coding: utf-8 -*-
"""Sonde des sources de données (lancement manuel via le workflow Diagnostic) : statut, taille, extrait."""
import json
import re
import xml.etree.ElementTree as ET

import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept": "*/*", "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8"}


def get(url, **kw):
    try:
        r = requests.get(url, headers=UA, timeout=25, **kw)
        return r.status_code, r.text
    except Exception as e:
        return type(e).__name__, ""


def rss(nom, url):
    st, t = get(url)
    n, dern = 0, ""
    try:
        root = ET.fromstring(t.encode("utf-8") if isinstance(t, str) else t)
        items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
        n = len(items)
        if items:
            ti = items[0].find("title")
            ti = ti if ti is not None else items[0].find("{http://www.w3.org/2005/Atom}title")
            dern = (ti.text or "")[:70] if ti is not None else ""
    except Exception as e:
        dern = "XML illisible : " + re.sub(r"\s+", " ", t[:60])
    print(f"RSS {nom:28} {st} items={n} {dern}")


print("=== FLUX RSS ===")
for nom, url in [
    ("Les Échos finance", "https://services.lesechos.fr/rss/les-echos-finance-marches.xml"),
    ("Les Échos syndication", "https://syndication.lesechos.fr/rss/rss_finance-marches.xml"),
    ("Les Échos une", "https://syndication.lesechos.fr/rss/rss_une.xml"),
    ("Zonebourse", "https://www.zonebourse.com/rss/"),
    ("Zonebourse actus", "https://www.zonebourse.com/rss/actualites/"),
    ("Boursorama", "https://www.boursorama.com/rss/actualites/economie"),
    ("Capital", "https://www.capital.fr/economie-politique/rss"),
    ("La Tribune", "https://www.latribune.fr/feed.xml"),
    ("L'Agefi", "https://www.agefi.fr/rss"),
    ("FXStreet", "https://www.fxstreet.com/rss/news"),
    ("FXStreet 2", "https://www.fxstreet.com/rss"),
    ("FXStreet FR", "https://www.fxstreet.fr/rss/news"),
    ("Yahoo index", "https://finance.yahoo.com/news/rssindex"),
    ("Yahoo top", "https://finance.yahoo.com/rss/topstories"),
    ("Kitco", "https://www.kitco.com/news/rss/news.xml"),
    ("Kitco 2", "https://www.kitco.com/rss/KitcoNews.xml"),
    ("Mining.com", "https://www.mining.com/feed/"),
    ("Bloomberg markets", "https://feeds.bloomberg.com/markets/news.rss"),
    ("Bloomberg economics", "https://feeds.bloomberg.com/economics/news.rss"),
    ("ForexLive", "https://www.forexlive.com/feed/news"),
    ("investingLive", "https://investinglive.com/feed/news"),
    ("WSJ markets", "https://feeds.content.dowjones.io/public/rss/RSSMarketsMain"),
    ("FT markets", "https://www.ft.com/markets?format=rss"),
    ("Investing EN commodities", "https://www.investing.com/rss/news_11.rss"),
    ("FXEmpire", "https://www.fxempire.com/api/v1/en/articles/rss/news"),
    ("Fed press", "https://www.federalreserve.gov/feeds/press_all.xml"),
]:
    rss(nom, url)

print("\n=== GLD ===")
st, t = get("https://www.spdrgoldshares.com/assets/dynamic/GLD/GLD_US_archive_EN.csv")
print("SPDR csv", st, re.sub(r"\s+", " ", t[:120]))
try:
    import yfinance as yf
    tk = yf.Ticker("GLD")
    info = tk.info
    print("info", {k: info.get(k) for k in ("totalAssets", "sharesOutstanding", "navPrice", "previousClose", "impliedSharesOutstanding")})
    import pandas as pd
    sh = tk.get_shares_full(start=(pd.Timestamp.now() - pd.Timedelta(days=120)).strftime("%Y-%m-%d"))
    if sh is not None:
        sh = sh[~sh.index.duplicated(keep="last")]
        print("shares_full n=", len(sh), "premier", sh.index[0], sh.iloc[0], "dernier", sh.index[-1], sh.iloc[-1])
        print(sh.tail(12).to_string())
except Exception as e:
    print("yfinance GLD erreur", type(e).__name__, str(e)[:150])

print("\n=== SHANGHAI ===")
for url in ["https://en.sge.com.cn/data_BenchmarkPrice", "https://en.sge.com.cn/data/data_BenchmarkPrice",
            "https://www.sge.com.cn/sjzx/jzj", "https://www.sge.com.cn/graph/DayilyJzj",
            "https://www.sge.com.cn/sjzx/mrhqsj", "https://en.sge.com.cn/h5_data_DelayData"]:
    st, t = get(url)
    nums = re.findall(r"\b[5-9]\d{2}\.\d{2}\b", t)[:8]
    print(url, st, len(t), "nombres", nums, re.sub(r"\s+", " ", t[:100]))
st, t = get("https://www.sge.com.cn/graph/DayilyJzj", params={"t": 1})
print("POST? essai GET param", st, t[:200])
try:
    r = requests.post("https://www.sge.com.cn/graph/DayilyJzj", headers=UA, timeout=25)
    print("POST DayilyJzj", r.status_code, r.text[:300])
except Exception as e:
    print("POST erreur", e)

print("\n=== BANQUES CENTRALES (DBnomics / FMI) ===")
for url in ["https://api.db.nomics.world/v22/series/IMF/IFS/M.CN.RAFAGOLDV_OZT?observations=1",
            "https://api.db.nomics.world/v22/series/IMF/IFS/M.CN.RAFAGOLD_V_OZT?observations=1",
            "https://api.db.nomics.world/v22/search?q=china%20gold%20reserves%20ounces&limit=5",
            "https://api.db.nomics.world/v22/series/IMF/IRFCL?dimensions=%7B%22REF_AREA%22%3A%5B%22CN%22%5D%7D&q=gold&limit=5&observations=1"]:
    st, t = get(url)
    try:
        j = json.loads(t)
        if "series" in j:
            docs = j["series"].get("docs", [])
            for d in docs[:5]:
                per, val = d.get("period", []), d.get("value", [])
                print(" série", d.get("series_code"), d.get("series_name", "")[:80], "| derniers", list(zip(per[-3:], val[-3:])))
            print(" n docs", len(docs), j["series"].get("num_found"))
        elif "results" in j or "docs" in j:
            print(" recherche", json.dumps(j)[:600])
        else:
            print(url, st, json.dumps(j)[:400])
    except Exception:
        print(url, st, re.sub(r"\s+", " ", t[:200]))

print("\n=== ADJUDICATIONS ===")
st, t = get("https://www.treasurydirect.gov/TA_WS/securities/auctioned?format=json&days=400")
print("TD auctioned", st, len(t), t[:120])
st, t = get("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query",
            params={"sort": "-auction_date", "page[size]": 5, "fields": "auction_date,security_type,security_term,bid_to_cover_ratio,high_yield,indirect_bidder_accepted,total_accepted"})
print("fiscaldata", st, t[:700])

print("\n=== FOREXFACTORY ===")
for nom in ("thisweek", "nextweek", "lastweek"):
    st, t = get(f"https://nfs.faireconomy.media/ff_calendar_{nom}.json")
    try:
        j = json.loads(t)
        usd = [e for e in j if e.get("country") == "USD"]
        print(nom, st, len(j), "USD", len(usd), "avec réel", sum(1 for e in usd if e.get("actual")))
    except Exception:
        print(nom, st, t[:80])
