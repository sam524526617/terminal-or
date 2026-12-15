"""Vérifie les séries FRED du PPI et le calcul m/m, pour le rattrapage du calendrier."""
import urllib.request, urllib.parse, io, csv

def fred(code):
    u = "https://fred.stlouisfed.org/graph/fredgraph.csv?" + urllib.parse.urlencode({"id": code, "cosd": "2026-01-01"})
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    t = urllib.request.urlopen(req, timeout=25).read().decode()
    rows = [r for r in csv.reader(io.StringIO(t))][1:]
    return [(d, float(v)) for d, v in rows if v not in ("", ".")]

# PPIFIS = Final Demand (titre "PPI m/m") ; PPIFES = Final Demand moins alim. & énergie (titre "Core PPI m/m")
for code, attendu in (("PPIFIS", "PPI m/m (prev FF 0,3%)"), ("PPIFES", "Core PPI m/m (prev FF 0,3%)"),
                      ("PPIACO", "PPI all commodities")):
    try:
        r = fred(code)
        print(f"\n{code} — {attendu}")
        print("  4 dernières obs:", r[-4:])
        for i in range(max(1, len(r) - 3), len(r)):
            mm = (r[i][1] / r[i - 1][1] - 1) * 100
            print(f"    m/m {r[i][0]} = {mm:+.2f} %  (arrondi 1 déc : {mm:+.1f} %)")
    except Exception as e:
        print(code, "ERR", type(e).__name__, str(e)[:120])
