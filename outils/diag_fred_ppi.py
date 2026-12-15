"""Vérifie les séries FRED du PPI et le calcul m/m (via le chargeur FRED du terminal)."""
import sys, os
sys.path.insert(0, os.getcwd())
from sources import charger_fred_serie

for code, attendu in (("PPIFIS", "PPI m/m — prev FF 0,3%"), ("PPIFES", "Core PPI m/m — prev FF 0,3%"),
                      ("PPIACO", "PPI all commodities")):
    try:
        s = charger_fred_serie(code, "2026-01-01")
        print(f"\n{code} — {attendu}")
        tail = list(s.items())[-4:]
        print("  4 dernières obs:", [(str(d.date()), round(v, 3)) for d, v in tail])
        v = s.values
        for i in range(max(1, len(v) - 3), len(v)):
            mm = (v[i] / v[i - 1] - 1) * 100
            print(f"    m/m {str(s.index[i].date())} = {mm:+.2f} %  (1 déc : {mm:+.1f} %)")
    except Exception as e:
        print(code, "ERR", type(e).__name__, str(e)[:160])
