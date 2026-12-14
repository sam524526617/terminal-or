# -*- coding: utf-8 -*-
"""Sonde 3 : codes du FMI (IRFCL) pour les réserves d'or en volume, avec les derniers mois."""
import requests

UA = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
B = "https://api.imf.org/external/sdmx/3.0"
rr = requests.get(f"{B}/data/dataflow/IMF.STA/IRFCL/+/CHN.*.*.M", params={"c[TIME_PERIOD]": "ge:2025-06"}, headers=UA, timeout=60)
jj = rr.json()
st = jj["data"]["structures"][0]
dims = st["dimensions"]["series"]
tp = st["dimensions"]["observation"][0]["values"]
for k, v in jj["data"]["dataSets"][0].get("series", {}).items():
    idx = [int(x) for x in k.split(":")]
    lab = [dims[i]["values"][n].get("id") for i, n in enumerate(idx)]
    obs = sorted(v.get("observations", {}).items(), key=lambda kv: int(kv[0]))
    print(" | ".join(lab), [(tp[int(a)].get("value", tp[int(a)].get("id")), b[0]) for a, b in obs[-4:]])
# libellés des indicateurs
r = requests.get(f"{B}/structure/codelist/IMF.STA/CL_IRFCL_INDICATOR/+", headers=UA, timeout=60)
print("codelist", r.status_code, len(r.text))
try:
    for c in r.json()["data"]["codelists"][0]["codes"]:
        nm = c.get("name") or ""
        if "old" in nm or "OLD" in c["id"]:
            print("  ", c["id"], nm[:120])
except Exception as e:
    print("erreur", e, r.text[:300])
for pays in ("POL", "IND", "TUR", "CZE", "USA"):
    rr = requests.get(f"{B}/data/dataflow/IMF.STA/IRFCL/+/{pays}.*.*.M", params={"c[TIME_PERIOD]": "ge:2026-06"}, headers=UA, timeout=60)
    try:
        n = len(rr.json()["data"]["dataSets"][0].get("series", {}))
        tpv = rr.json()["data"]["structures"][0]["dimensions"]["observation"][0]["values"]
        print(pays, rr.status_code, "séries", n, "périodes", [x.get("value", x.get("id")) for x in tpv][-3:])
    except Exception as e:
        print(pays, rr.status_code, str(e)[:80])
