# -*- coding: utf-8 -*-
"""Sonde 3 : codes du FMI (IRFCL) pour les réserves d'or en volume, par pays, avec les derniers mois."""
import json
import re

import requests

UA = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
B = "https://api.imf.org/external/sdmx/3.0"
r = requests.get(f"{B}/structure/datastructure/IMF.STA/DSD_IRFCL_PUB/+", params={"references": "children", "detail": "referencepartial"}, headers=UA, timeout=60)
print("DSD", r.status_code, len(r.text))
try:
    j = r.json()
    for ds in j["data"].get("dataStructures", []):
        dims = ds["dataStructureComponents"]["dimensionList"]["dimensions"]
        print("dimensions :", [(d["id"], d.get("position")) for d in dims])
    for cl in j["data"].get("codelists", []):
        codes = cl.get("codes", [])
        gold = [(c["id"], (c.get("name") or c.get("names", {}).get("en", ""))[:90]) for c in codes if "gold" in json.dumps(c).lower()]
        print("codelist", cl["id"], len(codes), "or :", gold[:12])
        if len(codes) < 40:
            print("   codes :", [c["id"] for c in codes][:40])
except Exception as e:
    print("erreur", e, r.text[:500])
for cle in ["CHN.*.*.M", "CHN..."]:
    rr = requests.get(f"{B}/data/dataflow/IMF.STA/IRFCL/+/{cle}", params={"c[TIME_PERIOD]": "ge:2025-08"}, headers=UA, timeout=60)
    print("\nDATA", cle, rr.status_code, len(rr.text))
    try:
        jj = rr.json()
        st = jj["data"]["structures"][0]
        dims = st["dimensions"]["series"]
        series = jj["data"]["dataSets"][0].get("series", {})
        print(" dims", [d["id"] for d in dims], "nb séries", len(series))
        tp = st["dimensions"]["observation"][0]["values"]
        for k, v in list(series.items()):
            idx = [int(x) for x in k.split(":")]
            lab = [dims[i]["values"][n].get("id") + "=" + str(dims[i]["values"][n].get("name", ""))[:50] for i, n in enumerate(idx)]
            if any("old" in l for l in lab):
                obs = v.get("observations", {})
                der = sorted(obs.items(), key=lambda kv: int(kv[0]))[-3:]
                print("  ", " | ".join(lab), [(tp[int(a)]["value"], b[0]) for a, b in der])
        break
    except Exception as e:
        print(" erreur", e, rr.text[:300])
