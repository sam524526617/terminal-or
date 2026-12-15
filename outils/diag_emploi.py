"""Confirme PAYEMS (variation NFP en milliers) et UNRATE (niveau du chômage) pour le rattrapage calendrier."""
import sys, os
sys.path.insert(0, os.getcwd())
from sources import charger_fred_serie

for code, quoi in (("PAYEMS", "Emplois non agricoles (niveau, milliers)"), ("UNRATE", "Taux de chômage (%)")):
    try:
        s = charger_fred_serie(code, "2025-06-01")
        tail = [(str(d.date()), round(float(v), 3)) for d, v in list(s.items())[-3:]]
        print(f"{code} — {quoi}")
        print("  3 dernières obs:", tail)
        if code == "PAYEMS":
            delta = float(s.iloc[-1]) - float(s.iloc[-2])
            print(f"  variation du dernier mois = {delta:+.0f} milliers  ->  format FF : {round(delta):+d}K")
        else:
            print(f"  niveau du dernier mois = {float(s.iloc[-1]):.1f}  ->  format FF : {float(s.iloc[-1]):.1f}%")
    except Exception as e:
        print(code, "ERR", type(e).__name__, str(e)[:120])
