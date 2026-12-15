"""Vérifie en ligne la carte de confiance (ANA) et les niveaux à surveiller."""
import re, urllib.request
page = urllib.request.urlopen("https://sam524526617.github.io/terminal-or/?t=1", timeout=30).read().decode("utf-8")
t = re.sub(r"<[^>]+>", " ", page)
m = re.search(r"Peux-tu te fier au verdict.*?(?:probabilités, et seulement sur beaucoup de trades\.)", t, re.S)
print("=== CARTE DE CONFIANCE ===")
print(re.sub(r"\s+", " ", m.group(0)).strip() if m else "absente")
print("\n=== NIVEAUX À SURVEILLER ===")
n = re.search(r"Les niveaux à surveiller.*?tes objectifs\.", t, re.S)
print(re.sub(r"\s+", " ", n.group(0)).strip()[:900] if n else "absents")
print("\ncompagnons:", "Compagnons de route" in t)
