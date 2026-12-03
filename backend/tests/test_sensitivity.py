"""Raster en omslaggewicht: rekenregels en statuspoorten uit A.10/A.11."""

from dataclasses import replace
from decimal import Decimal
from typing import Any

from test_analytics import _invoer

from aimm.analytics.api import bereken
from aimm.analytics.contracts import EvEbitdaVerkoop, EvPosten, Verkoopbedrag, Voorbehoud
from aimm.analytics.sensitivity import omslaggewicht, raster

D = Decimal


def test_raster_midden_en_volledige_kostenvariant() -> None:
    invoer = _invoer()
    invoer = replace(
        invoer,
        ev_posten=EvPosten(kortlopende_beleggingen=D(0), minderheidsbelangen=D(0)),
        scenarios=tuple(
            replace(s, verkoopaanname=EvEbitdaVerkoop(naam="6x", ev_ebitda=D(6)))
            for s in invoer.scenarios
        ),
    )
    cellen: Any = raster(invoer, D(".05"))["cellen"]
    assert len(cellen) == 25
    assert cellen[12]["irr"]["waarde"] == bereken(invoer).gewogen.irr.waarde
    assert cellen[12]["basis_fcfe_j1"] == D(0)
    assert cellen[20]["irr"]["waarde"] == D(".076")
    assert cellen[20]["modelzone"]["waarde"] == "HOUDEN"
    assert cellen[20]["basis_fcfe_j1"] == D(1)
    onbruikbaar = replace(
        invoer,
        scenarios=tuple(
            replace(s, verkoopaanname=EvEbitdaVerkoop(naam="Ongeldig", ev_ebitda=D(-1)))
            for s in invoer.scenarios
        ),
    )
    foute_cellen: Any = raster(onbruikbaar, D(".05"))["cellen"]
    fout = foute_cellen[12]
    assert fout["irr"]["waarde"] is None
    assert fout["modelzone"]["waarde"] is None
    assert fout["modelzone"]["redenen"]


def test_omslaggewicht_en_statusvoorrang() -> None:
    invoer = replace(_invoer(), p0=D(100), q=D(".12"))
    invoer = replace(
        invoer,
        scenarios=tuple(
            replace(s, verkoopaanname=Verkoopbedrag(naam="Verkoop", bedrag_per_aandeel=D(prijs)))
            for s, prijs in zip(invoer.scenarios, (100, 110, 110, 120), strict=True)
        ),
    )
    uitvoer = bereken(invoer)
    omslag = omslaggewicht(invoer, uitvoer, D(".05"))
    assert omslag["scenario"] == "positief"
    assert abs(D(str(omslag["waarde"])) - D(15)) < D(".01")
    uit = omslaggewicht(invoer, uitvoer, None)
    assert uit["status"] == "niet van toepassing" and uit["redenen"]
    vlak = replace(
        invoer,
        scenarios=tuple(
            replace(s, verkoopaanname=Verkoopbedrag(naam="Gelijk", bedrag_per_aandeel=D(110)))
            for s in invoer.scenarios
        ),
    )
    assert omslaggewicht(vlak, bereken(vlak), D(".05"))["status"] == "geen omslag"
    met_lacunes = replace(invoer, beslissende_lacunes=(Voorbehoud(tekst="Bron ontbreekt."),))
    assert omslaggewicht(met_lacunes, bereken(met_lacunes), D(".05"))["waarde"] == omslag["waarde"]
    geblokkeerd = replace(
        invoer,
        scenarios=tuple(
            replace(s, bufferpad=(D(1000),) * (invoer.n + 1)) for s in invoer.scenarios
        ),
    )
    assert omslaggewicht(geblokkeerd, bereken(geblokkeerd), D(".05"))["status"] == "geblokkeerd"
