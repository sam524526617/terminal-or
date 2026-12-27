# -*- coding: utf-8 -*-
"""Tests de la stratégie et de la décision : pas de regard vers le futur, bougies incomplètes, jours fériés, états."""
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import decision as D  # noqa: E402
import direct  # noqa: E402
import ecran  # noqa: E402
import strategie as ST  # noqa: E402
import terminal_or as T  # noqa: E402

PARIS = ZoneInfo("Europe/Paris")
COMPTE = {"capital": 10000, "risque_pct": 1.0, "once_par_lot": 100}
FIN = pd.Timestamp("2026-12-09 15:00", tz="UTC")        # un mercredi, marché ouvert


def bougies(derive, fin=FIN, graine=3):
    """Bougies 15 min aux heures d'ouverture du marché, et les mêmes regroupées en 1 h."""
    idx = pd.date_range(end=fin - pd.Timedelta(minutes=15), periods=96 * 560, freq="15min")
    idx = idx[[D._cote(t)[0] for t in idx.tz_convert("America/New_York")]]
    pas = np.random.default_rng(graine).normal(derive, 1.6, len(idx))
    c = pd.Series(3000 + np.cumsum(pas), index=idx)
    o = c.shift(1).fillna(3000.0)
    b = pd.DataFrame({"open": o, "high": np.maximum(o, c) + 0.6, "low": np.minimum(o, c) - 0.6, "close": c, "volume": 1.0})
    return b


def en_h1(b):
    return b.resample("1h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()


def decider(b, now, cal=()):
    data = {"intraday": {"barres": b.tail(4000), "heures": en_h1(b), "jours": None}, "cal": list(cal)}
    return D.decider(data, now.tz_convert(PARIS).to_pydatetime(), 0.0, (0, 0, 0), COMPTE)


@pytest.fixture(scope="module")
def hausse():
    return bougies(0.05)


def fins_de_signal(b):
    X = ST.preparer(en_h1(b))
    return X, [t + pd.Timedelta(hours=1) for t in X.index[X["signal"].to_numpy(bool)]]


def test_pas_de_futur(hausse):
    """Couper les données après une bougie ne change rien à ce qui a été calculé avant."""
    h1 = en_h1(hausse)
    tout = ST.preparer(h1)
    for n in (len(h1) - 700, len(h1) - 333, len(h1) - 40):
        coupe = ST.preparer(h1.iloc[:n])
        pd.testing.assert_frame_equal(coupe.tail(200), tout.iloc[:n].tail(200))


def test_achat_puis_position(hausse):
    X, fins = fins_de_signal(hausse)
    vus = set()
    for fin in fins[-60:]:
        d = decider(hausse[hausse.index < fin + pd.Timedelta(minutes=15)], fin + pd.Timedelta(minutes=16))
        assert not d.get("erreur")
        if d["etat"] == "attente":
            o = d["ordre"]
            assert o["entree"] - o["stop"] == pytest.approx(o["risque"]) and o["objectif"] - o["entree"] == pytest.approx(2 * o["risque"])
            assert o["entree"] == pytest.approx(hausse.loc[fin, "open"] + D.ECART_USD)
            # une heure plus tard : la même position, au même prix, sauf si elle est déjà sortie
            p = decider(hausse[hausse.index < fin + pd.Timedelta(minutes=75)], fin + pd.Timedelta(minutes=76))
            if p["etat"] == "en cours":
                assert p["ordre"]["entree"] == pytest.approx(o["entree"]) and p["ordre"]["stop"] == pytest.approx(o["stop"])
            assert ecran.etat_plan(d)[0] == "ACHAT"
            titres = [x[1] for x in T.alertes_a_envoyer({"decision": d}, {}, (fin + pd.Timedelta(minutes=16)).tz_convert(PARIS).to_pydatetime())]
            assert any(t.startswith("ACHAT") for t in titres)
            assert "ACHAT" in ecran.p_decision(d, None, COMPTE, None)
            direct.contexte({}, d, 0.0, COMPTE)
        vus.add(d["etat"])
        if {"attente", "en cours"} <= vus:
            break
    assert {"attente", "en cours"} <= vus


def test_bougie_incomplete_ignoree(hausse):
    """Source en retard de 10 min : la bougie 1 h dont il manque la fin ne doit pas déclencher de signal."""
    _, fins = fins_de_signal(hausse)
    fin = fins[-1]
    h1 = D.bougies_h1({"barres": hausse[hausse.index < fin], "heures": en_h1(hausse[hausse.index < fin])}, fin + pd.Timedelta(minutes=3))
    assert h1.index[-1] == fin - pd.Timedelta(hours=2)
    h1 = D.bougies_h1({"barres": hausse[hausse.index <= fin], "heures": en_h1(hausse[hausse.index <= fin])}, fin + pd.Timedelta(minutes=3))
    assert h1.index[-1] == fin - pd.Timedelta(hours=1)


def test_annonce_bloque_l_achat(hausse):
    _, fins = fins_de_signal(hausse)
    now = fins[-1] + pd.Timedelta(minutes=16)
    evt = {"titre": "CPI", "impact": "High", "date": now.tz_convert(PARIS).to_pydatetime()}
    d = decider(hausse[hausse.index < fins[-1] + pd.Timedelta(minutes=15)], now, [evt])
    assert d["etat"] != "attente"


def test_baisse_jamais_de_vente():
    b = bougies(-0.03)
    d = decider(b, FIN + pd.Timedelta(minutes=5))
    assert d["verdict"] == 0 and d["ordre"] is None and d["debloque"]
    assert ecran.etat_plan(d)[0] == "RIEN"
    assert "VENTE" not in ecran.p_decision(d, None, COMPTE, None)


@pytest.mark.parametrize("quand, ouvert, raison", [
    ("2026-12-25 15:00", False, "jour férié"), ("2026-12-24 15:00", True, None), ("2027-01-01 15:00", False, "jour férié"),
    ("2027-03-26 15:00", False, "jour férié"), ("2026-12-26 15:00", False, "week-end"), ("2027-01-06 23:30", False, "pause quotidienne"),
    ("2027-01-06 15:00", True, None)])
def test_calendrier(quand, ouvert, raison):
    m = D.etat_marche(datetime.fromisoformat(quand).replace(tzinfo=PARIS))
    assert (m["ouvert"], m["raison"]) == (ouvert, raison)


def test_un_seul_regime(hausse):
    """Le garde-fou et la décision doivent toujours annoncer le même régime."""
    import regime
    for n in (0, 500, 1500):
        b = hausse.iloc[:len(hausse) - n]
        d = decider(b, b.index[-1] + pd.Timedelta(minutes=16))
        assert regime.analyser(d["jours"])["regime"] == d["regime"]
