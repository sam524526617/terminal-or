# -*- coding: utf-8 -*-
"""Tests automatiques du terminal : la page de démonstration se construit, chaque rubrique est présente,
les scripts de la page sont valides, et les briques de calcul (analyse fondamentale, revue, graphique) tiennent."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))


@pytest.fixture(scope="session")
def site_demo(tmp_path_factory):
    d = tmp_path_factory.mktemp("site")
    r = subprocess.run([sys.executable, str(RACINE / "terminal_or.py"), "--demo", "--site", str(d)], cwd=str(d),
                       capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-3000:]
    assert "Traceback" not in r.stdout + r.stderr, (r.stdout + r.stderr)[-3000:]
    return d, r.stdout


def test_page_construite(site_demo):
    d, _ = site_demo
    page = (d / "index.html").read_text(encoding="utf-8")
    assert len(page) > 200_000
    assert "<title>" in page and "</html>" in page


def test_toutes_les_rubriques(site_demo):
    import terminal_or
    d, _ = site_demo
    page = (d / "index.html").read_text(encoding="utf-8")
    for _g, rr in terminal_or.GROUPES:
        for cle, code, _t in rr:
            if cle == "accueil":
                continue
            assert f'id="sec-{cle}"' in page, f"rubrique absente : {cle} ({code})"


def test_codes_de_commande():
    import terminal_or
    import theme
    codes = set(re.findall(r"(\w+):'(\w+)'", theme.JS))
    cibles = {c for _k, c in codes}
    for _g, rr in terminal_or.GROUPES:
        for cle, code, _t in rr:
            assert (code, cle) in codes or cle in cibles, f"code {code} sans raccourci vers {cle}"


def test_bougies_publiees(site_demo):
    d, _ = site_demo
    b = json.loads((d / "bougies.json").read_text())
    for k in ("m15", "h1", "d1"):
        assert b[k] and len(b[k]["t"]) == len(b[k]["c"]) > 50
        assert all(x < y for x, y in zip(b[k]["t"], b[k]["t"][1:])), f"temps non croissants en {k}"
        assert all(l <= h for l, h in zip(b[k]["l"], b[k]["h"]))


@pytest.mark.skipif(shutil.which("node") is None, reason="node absent")
def test_scripts_de_la_page_valides(site_demo, tmp_path):
    d, _ = site_demo
    page = (d / "index.html").read_text(encoding="utf-8")
    scripts = re.findall(r"<script>(.*?)</script>", page, re.S)
    assert len(scripts) >= 5
    for i, s in enumerate(scripts):
        f = tmp_path / f"s{i}.js"
        f.write_text(s, encoding="utf-8")
        r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
        assert r.returncode == 0, f"script {i} invalide : {r.stderr[:800]}"


def _marche(n=1600, graine=3):
    rng = np.random.default_rng(graine)
    idx = pd.bdate_range("2020-11-02", periods=n)
    rw = lambda v0, s: pd.Series(v0 * np.exp(np.cumsum(rng.normal(0, s, n))), index=idx)
    lvl = lambda v0, s: pd.Series(v0 + np.cumsum(rng.normal(0, s, n)), index=idx)
    y = {"or": rw(1900, .01), "dxy": rw(95, .004), "spx": rw(3500, .01), "vix": rw(20, .05), "argent": rw(25, .02),
         "us10": lvl(2, .04), "cuivre": rw(3, .015), "usdjpy": rw(110, .005), "brent": rw(60, .02), "gdx": rw(30, .02),
         "eurusd": rw(1.1, .004), "usdcny": rw(6.8, .002), "gvz": rw(16, .04), "move": rw(90, .03)}
    f = {k: lvl(v, .03) for k, v in (("reel10", 0.5), ("be10", 2.2), ("us2", 1.5), ("hy", 4.0), ("ig", 1.2), ("nfci", -.4))}
    return y, f


def test_apprentissage_et_test_aveugle():
    import recherche
    y, f = _marche()
    V = recherche.valider(y, f)
    assert V is not None and V["analyses"]
    if V.get("aveugle"):
        av = V["aveugle"]
        assert 0 <= av["appris"]["hit"] <= 100
        assert all(0.4 <= m <= 1.6 for m in av["mults"].values())
    for st in V["analyses"].values():
        m = st.get("mult", 1.0)
        assert 0.4 <= m <= 1.6


def test_libelle_et_seuils():
    import recherche
    assert recherche.libelle(35)[0] == "HAUSSIER"
    assert recherche.libelle(12)[0] == "PLUTÔT HAUSSIER"
    assert recherche.libelle(0)[0] == "NEUTRE"
    assert recherche.libelle(-12)[0] == "PLUTÔT BAISSIER"
    assert recherche.libelle(-35)[0] == "BAISSIER"


def test_lecture_publication():
    import recherche
    chaud = recherche.lecture_publication({"titre": "CPI m/m", "reel": "0.5%", "prevision": "0.3%"})
    froid = recherche.lecture_publication({"titre": "Unemployment Rate", "reel": "4.6%", "prevision": "4.3%"})
    assert chaud[2] == -1        # inflation au-dessus : défavorable à l'or
    assert froid[2] == 1         # chômage au-dessus : favorable à l'or


def test_revue_semaine():
    import revue
    y, f = _marche()
    now = pd.Timestamp(y["or"].index[-1]).to_pydatetime().replace(hour=15)
    R = revue.analyser({"yahoo": y, "fred": f, "hist": {}, "cal": []}, {}, now)
    assert R is not None and R["moteurs"] and R["resume"]
    h = revue.bloc(R)
    assert 'class="rv"' in h
    assert revue.fr(-0.3, 0, True) == "0"


def test_graphique_bougies():
    import graphique
    idx = pd.date_range("2026-12-01", periods=40, freq="15min", tz="UTC")
    b = pd.DataFrame({"open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5}, index=idx)
    j = json.loads(graphique.bougies_json({"barres": b, "heures": b, "jours": None}, 10))
    assert j["m15"]["c"][0] == 11.5 and len(j["m15"]["t"]) == 40 and j["d1"] is None


def test_sources_separees():
    import base
    import sources
    import terminal_or
    chargeurs = [n for n in dir(sources) if n.startswith("charger_")]
    assert len(chargeurs) >= 20
    assert terminal_or.noter is base.noter and terminal_or.STATUT is base.STATUT   # un seul tableau des statuts
    base.noter("essai", True, "ok")
    assert terminal_or.STATUT["essai"]["ok"]
    base.STATUT.pop("essai", None)
