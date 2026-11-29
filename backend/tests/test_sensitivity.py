"""Raster en omslaggewicht: rekenregels en statuspoorten uit A.10/A.11."""

from dataclasses import replace
from decimal import Decimal
from typing import Any

from test_analytics import _invoer

from aimm.analytics.api import bereken
from aimm.analytics.contracts import EvEbitdaVerkoop, EvPosten, FcfeVerkoop, Verkoopbedrag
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


def test_raster_fcfe_schaalt_vastgelegde_referentiemultiple() -> None:
    invoer = _invoer()
    invoer = replace(
        invoer,
        scenarios=tuple(
            replace(
                s,
                jaren=tuple(replace(j, capexratio=D(0)) for j in s.jaren),
                verkoopaanname=FcfeVerkoop(naam="P/FCFE", p_fcfe="zonder herwaardering"),
            )
            for s in invoer.scenarios
        ),
    )
    cellen: Any = raster(invoer, D(".05"))["cellen"]
    midden = bereken(invoer)
    assert cellen[12]["irr"]["waarde"] == midden.gewogen.irr.waarde
    assert cellen[12]["basis_fcfe_j1"] == midden.scenarios[2].jaren[0].cash_fcfe
    laag = bereken(invoer, verkoopmultiple_factor=D(".8"))
    assert cellen[10]["irr"]["waarde"] == laag.gewogen.irr.waarde
    gemengd = replace(
        invoer,
        scenarios=(
            replace(
                invoer.scenarios[0],
                verkoopaanname=Verkoopbedrag(naam="Vast", bedrag_per_aandeel=D(100)),
            ),
            *invoer.scenarios[1:],
        ),
    )
    assert raster(gemengd, D(".05"))["status"] == "niet van toepassing"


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
    geblokkeerd = replace(invoer, beslissende_lacunes=("Bron ontbreekt.",))
    assert omslaggewicht(geblokkeerd, bereken(geblokkeerd), D(".05"))["status"] == "geblokkeerd"
