import urllib.request, re
p = urllib.request.urlopen("https://sam524526617.github.io/terminal-or/?t=1", timeout=30).read().decode()
print("marqueur ec-src présent :", "ec-src" in p)
print("légende FRED présente :", "reconstitué depuis FRED" in p)
m = re.search(r'ec-reel[^<]*>([^<]*)<sup class=ec-src', p)
print("exemple cellule réel + marqueur :", m.group(1).strip() if m else "—")
