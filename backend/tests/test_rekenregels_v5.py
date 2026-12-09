"""Rekenversie 5: netto uitkeringsrendement, percentielband en hernoemde modelverdeling."""

from datetime import date
from decimal import Decimal
from typing import cast

import pytest

from aimm.analytics.decision import historical_distribution, uitkeringsrendement
from aimm.analytics.run_contracts import Document, Json

D = Decimal
_P0_DAG = date(2026, 11, 2)
_KOMPONENTEN = ("dividend", "inkoop", "uitgifte")
_UITKOMSTEN = (*_KOMPONENTEN, "netto_inkoop", "netto_inkooprendement", "totaal")


def _bron(bedrag: object = None, **velden: object) -> Document:
    rij: Document = {
        "periode": "2026",
        "bron": [1],
        "grondslag": "aangekondigd",
        "valuta": "EUR",
        "peildatum": _P0_DAG.isoformat(),
    }
    if bedrag is not None:
        rij["bedrag"] = cast(Decimal, bedrag)
    return rij | cast(Document, velden)


def _uitkeringen(uitgifte: Document | None, **vervanging: Document) -> Document:
    gegevens: Document = {
        "dividend": _bron(3),
        "inkoop": _bron(500),
    }
    if uitgifte is not None:
        gegevens["uitgifte"] = uitgifte
    return gegevens | vervanging


def _statussen(uitkomst: Document) -> dict[str, object]:
    return {naam: cast(Document, uitkomst[naam])["status"] for naam in _UITKOMSTEN}


def _bereken(invoer: Document, aandelen: Decimal | None = Decimal(100)) -> Document:
    """P0 100 maal 100 aandelen bij P0: beurswaarde 10000."""
    return uitkeringsrendement(invoer, D(100), "EUR", _P0_DAG, aandelen=aandelen)


_GELEVERD: Document = {"id": "L1", "soort": "aandelenbeloning", "aantal": 2, "prijs": 50}


@pytest.mark.parametrize(
    ("uitgifte", "bedrag", "netto", "totaal"),
    [
        (_bron(transacties=[_GELEVERD, _GELEVERD]), 100, 400, D(".07")),
        (_bron(transacties=[{"soort": "emissie", "aantal": 12, "prijs": 50}]), 600, -100, D(".02")),
    ],
)
def test_netto_uitkeringsrendement(
    uitgifte: Document, bedrag: int, netto: int, totaal: Decimal
) -> None:
    uitkomst = _bereken(_uitkeringen(uitgifte))
    assert set(_statussen(uitkomst).values()) == {"bruikbaar"}
    assert cast(Document, uitkomst["uitgifte"])["bedrag"] == bedrag
    assert cast(Document, uitkomst["netto_inkoop"])["waarde"] == netto
    assert cast(Document, uitkomst["netto_inkooprendement"])["waarde"] == D(netto) / 10000
    assert uitkomst["totaal"] == {
        "waarde": totaal,
        "status": "bruikbaar",
        "redenen": [],
        "periode": "2026",
        "grondslag": "aangekondigd",
    }


_LEVERING = _bron(transacties=[{"soort": "aandelenbeloning", "aantal": 2, "prijs": 50}])


@pytest.mark.parametrize(
    ("invoer", "aandelen", "bruikbaar"),
    [
        (_uitkeringen(None), D(100), {"dividend", "inkoop"}),
        # Zonder aandelen bij P0 geen beurswaarde; een agentbeurswaarde telt niet.
        (
            _uitkeringen(_LEVERING, beurswaarde={"bedrag": 10000, "valuta": "EUR", "bron": [2]}),
            None,
            {"dividend", "netto_inkoop"},
        ),
    ],
)
def test_onbruikbare_uitkering_behoudt_deeluitkomsten(
    invoer: Document, aandelen: Decimal | None, bruikbaar: set[str]
) -> None:
    uitkomst = _bereken(invoer, aandelen)
    statussen = _statussen(uitkomst)
    assert {naam for naam, status in statussen.items() if status == "bruikbaar"} == bruikbaar
    for naam in set(_UITKOMSTEN) - bruikbaar:
        maat = cast(Document, uitkomst[naam])
        assert maat["waarde"] is None and maat["status"] == "niet van toepassing"
        assert maat["redenen"]


def _reeks(waarden: list[Decimal | int], begin: int = 1900) -> Document:
    return {
        "kind": "historical_annual",
        "return_basis": "total_return",
        "period": f"{begin}-{begin + len(waarden) - 1}",
        "values": list[Json](waarden),
        "source_refs": [1],
    }


def test_percentielband_vereist_dertig_losse_vensters() -> None:
    kort = historical_distribution(_reeks([0] * 40, 1985), 3, _P0_DAG)
    assert (kort["count"], kort["niet_overlappende_vensters"]) == (38, 13)
    assert kort["p10"] is kort["p90"] is None
    assert kort["limitation"] == "13 niet-overlappende vensters: te weinig voor percentielband."

    lang = historical_distribution(_reeks([D(".331")] * 9 + [0] * 81), 3, _P0_DAG)
    assert (lang["count"], lang["niet_overlappende_vensters"]) == (88, 30)
    assert lang["p10"] == 0 and lang["limitation"] is None
    assert abs(cast(Decimal, lang["p90"]) - D(".03")) <= D("1e-12")

    for jaren, band in ((30, True), (29, False)):
        statistiek = historical_distribution(_reeks([0] * jaren), 1, _P0_DAG)
        assert statistiek["niet_overlappende_vensters"] == jaren
        assert (statistiek["p10"] is not None) is band
        assert (statistiek["p90"] is not None) is band
