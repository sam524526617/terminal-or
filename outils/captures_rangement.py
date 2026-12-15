#!/usr/bin/env python3
"""Captures complètes de chaque rubrique du terminal en ligne (ordinateur + téléphone), pour le rangement."""
import base64, re, sys
from playwright.sync_api import sync_playwright

URL = "https://sam524526617.github.io/terminal-or/"


def sortir(nom, data):
    b = base64.b64encode(data).decode()
    print(f"\n@@IMAGE {nom} {len(data)}")
    for k in range(0, len(b), 4000):
        print("@@B64 " + b[k:k + 4000])
    print("@@FIN", flush=True)


def plein(p, nom, hmax=9000):
    h = min(hmax, p.evaluate("Math.max(document.documentElement.scrollHeight, document.body.scrollHeight)"))
    w = p.viewport_size["width"]
    sortir(nom, p.screenshot(type="jpeg", quality=60, full_page=True, clip={"x": 0, "y": 0, "width": w, "height": h}))


with sync_playwright() as pw:
    b = pw.chromium.launch()
    p = b.new_page(viewport={"width": 1500, "height": 900})
    p.goto(URL, wait_until="load", timeout=90000)
    p.wait_for_timeout(9000)
    cles = p.evaluate("Array.from(document.querySelectorAll('[data-onglet],[data-tab]')).map(e => e.getAttribute('data-onglet') || e.getAttribute('data-tab'))")
    cles = list(dict.fromkeys(c for c in cles if c))
    print("@@ONGLETS", cles)
    sortir("accueil_ecran", p.screenshot(type="jpeg", quality=70))
    plein(p, "accueil_complet")
    for c in cles:
        if c == "accueil":
            continue
        try:
            p.evaluate(f"window.terminalOr.onglet('{c}')")
            p.wait_for_timeout(1500)
            p.evaluate("window.scrollTo(0,0)")
            plein(p, "onglet_" + re.sub(r"\W", "_", c))
        except Exception as e:
            print(f"@@ECHEC {c} {e}")
    m = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1)
    m.goto(URL, wait_until="load", timeout=90000)
    m.wait_for_timeout(8000)
    plein(m, "mobile_accueil", 12000)
    b.close()
