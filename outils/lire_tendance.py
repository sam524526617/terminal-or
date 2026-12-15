"""Vérifie en ligne la rubrique Suivi de tendance (TREND) : signal recalculé + vrais chiffres."""
import re, urllib.request
page = urllib.request.urlopen("https://sam524526617.github.io/terminal-or/?t=1", timeout=30).read().decode("utf-8")
t = re.sub(r"<[^>]+>", " ", page)
print("rubrique présente :", "Suivi de tendance" in t and "le seul bord réel" in t)
m = re.search(r"Suivi de tendance · le seul bord réel.*?survivre aux mauvais mois\.", t, re.S)
print("\n=== SUIVI DE TENDANCE ===")
print(re.sub(r"\s+", " ", m.group(0)).strip()[:1400] if m else "absente")
for cle in ("Position à tenir", "Hors marché", "Signal d'entrée"):
    if cle in t:
        print("\nétat du signal :", cle)
        break
print("objectif NON ATTEINT :", "NON ATTEINT" in t)
print("code TREND dans la nav :", "TREND" in page)
