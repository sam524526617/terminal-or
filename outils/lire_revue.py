"""Vérifie en ligne la revue de la semaine et les bougies du graphique maison."""
import json, re, urllib.request
B = "https://sam524526617.github.io/terminal-or/"
page = urllib.request.urlopen(B + "?t=1", timeout=30).read().decode("utf-8")
m = re.search(r'<p class="rv-res">(.*?)</p>', page, re.S)
print("REVUE :", re.sub(r"<[^>]+>", "", m.group(1)) if m else "absente")
print("graphique maison :", 'id="gm-box"' in page, "· profil journal :", 'id="jr-profil"' in page)
b = json.loads(urllib.request.urlopen(B + "bougies.json", timeout=30).read())
print("bougies :", {k: (len(v["t"]) if v else None) for k, v in b.items()}, "dernier", b["m15"]["c"][-1])
