"""Confirme les séries FRED du CPI/PCE et les calculs m/m (CVS) et y/y (brut), avant le rattrapage calendrier."""
import sys, os
sys.path.insert(0, os.getcwd())
from sources import charger_fred_serie

def mm(s):
    v = s.values
    return round((v[-1] / v[-2] - 1) * 100, 1)

def yy(s):
    v = s.values
    return round((v[-1] / v[-13] - 1) * 100, 1) if len(v) >= 13 else None

for code, quoi in (("CPIAUCSL", "CPI CVS (pour m/m)"), ("CPILFESL", "Core CPI CVS (m/m)"),
                   ("CPIAUCNS", "CPI brut (pour y/y)"), ("CPILFENS", "Core CPI brut (y/y)"),
                   ("PCEPI", "PCE CVS (m/m)"), ("PCEPILFE", "Core PCE CVS (m/m)")):
    try:
        s = charger_fred_serie(code, "2025-06-01")
        der = s.index[-1]
        print(f"{code:11s} {quoi:22s} dernière obs {der.date()}  val {round(float(s.iloc[-1]),3)}  "
              f"m/m {mm(s):+.1f}%  y/y {yy(s)}")
    except Exception as e:
        print(f"{code:11s} ERR {type(e).__name__} {str(e)[:100]}")
