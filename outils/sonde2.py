# -*- coding: utf-8 -*-
"""Sonde 2 : format des données de Shanghai, sources des réserves d'or des banques centrales."""
import json
import re

import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"}


def get(url, **kw):
    try:
        r = requests.get(url, headers=UA, timeout=30, **kw)
        return r.status_code, r.text
    except Exception as e:
        return type(e).__name__, ""


st, t = get("https://www.sge.com.cn/graph/DayilyJzj")
j = json.loads(t)
print("SGE clés", list(j.keys()))
for k, v in j.items():
    if isinstance(v, list) and v:
        print(" ", k, len(v), "premier", v[0], "derniers", v[-3:])
st, t = get("https://en.sge.com.cn/data/data_BenchmarkPrice")
print("EN page tableau", re.findall(r"(20\d{6}).{0,200}?(\d{3}\.\d{2}).{0,200}?(\d{3}\.\d{2})", re.sub(r"\s+", " ", t))[:4])

print("\n=== IMF SDMX 3.0 ===")
for url in ["https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/IRFCL/+/CHN.IRFCLDT1_IRFCL65_FTO.?c%5BTIME_PERIOD%5D=ge:2025-06",
            "https://api.imf.org/external/sdmx/2.1/dataflow/all/IRFCL",
            "https://api.imf.org/external/sdmx/3.0/structure/dataflow/IMF.STA/IRFCL/+"]:
    st, t = get(url, params=None)
    print(url[:90], st, len(t), re.sub(r"\s+", " ", t[:300]))

print("\n=== DBnomics : jeux récents ===")
for url in ["https://api.db.nomics.world/v22/series/IMF/IRFCL?q=gold%20china&limit=5&observations=1",
            "https://api.db.nomics.world/v22/search?q=gold%20reserves&limit=10",
            "https://api.db.nomics.world/v22/series/IMF/IFS/M.W00.RAFAGOLDV_OZT?observations=1",
            "https://api.db.nomics.world/v22/series/IMF/IFS/M.IN.RAFAGOLDV_OZT?observations=1",
            "https://api.db.nomics.world/v22/series/IMF/IFS/M.PL.RAFAGOLDV_OZT?observations=1"]:
    st, t = get(url)
    try:
        jj = json.loads(t)
        if "series" in jj:
            for d in jj["series"].get("docs", [])[:5]:
                print(" ", d.get("dataset_code"), d.get("series_code"), d.get("series_name", "")[:70], list(zip(d.get("period", [])[-2:], d.get("value", [])[-2:])))
        if "results" in jj:
            for d in jj["results"].get("docs", [])[:10]:
                print("  jeu", d.get("provider_code"), d.get("code"), d.get("name", "")[:60], d.get("indexed_at"), d.get("nb_series"))
    except Exception:
        print(url, st, t[:150])

print("\n=== WGC ===")
for url in ["https://www.gold.org/goldhub/data/gold-reserves-by-country", "https://www.gold.org/goldhub/research/gold-demand-trends",
            "https://www.gold.org/goldhub/gold-focus"]:
    st, t = get(url)
    print(url, st, len(t), re.findall(r"tonnes[^<]{0,80}", t)[:3])

print("\n=== Actualités banques centrales (Google News) ===")
st, t = get("https://news.google.com/rss/search", params={"q": "PBOC gold reserves month", "hl": "en-US", "gl": "US", "ceid": "US:en"})
print(st, re.findall(r"<title>([^<]{0,120})</title>", t)[1:8])
