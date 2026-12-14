# -*- coding: utf-8 -*-
"""Lit la rubrique Analyse fondamentale (ANA) du site en ligne et l'imprime en texte (vérification après déploiement)."""
import html
import re
import urllib.request

t = urllib.request.urlopen("https://sam524526617.github.io/terminal-or/", timeout=30).read().decode("utf-8")
txt = lambda s: html.unescape(re.sub(r"<[^>]+>", " ", s)).replace("  ", " ").strip()
print("version 14.3 :", "v14.3" in t, "· analyses :", t.count('class="rf-a '))
m = re.search(r'<div class="rf-verd">.*?<b>(.*?)</b><em>(.*?)</em>', t, re.S)
print("VERDICT :", m.groups() if m else None)
m = re.search(r'<div class="rf-syn"><p>(.*?)</p>', t, re.S)
print("SYNTHÈSE :", txt(m.group(1)) if m else None)
print("RÉGIME :", re.findall(r'<div class="rf-q">.*?<b>(.*?)</b>', t, re.S))
for k, v in re.findall(r'class="rf-th".*?<span class="k">(.*?)</span><b[^>]*>(.*?)</b>', t, re.S):
    print("  thème", html.unescape(k), v)
for c in re.findall(r'<ul class="rf-ul">(.*?)</ul>', t, re.S):
    print("CONTRADICTIONS :\n -", "\n - ".join(txt(x) for x in c.split("</li>") if txt(x)))
for a in re.findall(r'<article class="rf-a ([a-z0-9-]+)"><header><h4>(.*?)</h4>.*?<div class="rf-v"><div><b>(.*?)</b><small>(.*?)</small>', t, re.S):
    print(f"  [{a[0]}] {html.unescape(a[1])} : {txt(a[2])} · {txt(a[3])}")
m = re.search(r'Verdict rejoué juste</span><b>(.*?)</b>.*?L\'or a monté</span><b>(.*?)</b>.*?quand favorable</span><b>(.*?)</b>.*?quand défavorable</span><b>(.*?)</b>', t, re.S)
print("APPRENTISSAGE (juste / référence / or si favorable / or si défavorable) :", m.groups() if m else None)
for l in re.findall(r"<tr><td>([^<]*)</td><td>([^<]*)</td><td>([^<]*)</td><td>([^<]*)</td><td>(\d+)</td><td class=\"[^\"]*\">(×[^<]*)</td></tr>", t):
    print("  ", " | ".join(html.unescape(x) for x in l))
m = re.search(r"<h3>Mémoire du verdict</h3>.*?</svg><p>(.*?)</p>", t, re.S)
print("MÉMOIRE :", txt(m.group(1)) if m else None)
