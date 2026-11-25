"""Rekenversie 5: netto uitkeringsrendement, percentielband en hernoemde modelverdeling."""

from dataclasses import replace
from datetime import date
from decimal import Decimal
from typing import cast

import pytest
from test_analytics import _invoer, _met_verkoop, _verkoop

from aimm.analytics._run_input import document_van, lees_document
from aimm.analytics.contracts import Datum
from aimm.analytics.decision import historical_distribution, uitkeringsrendement
from aimm.analytics.run_contracts import Document, Json
from aimm.analytics.run_output import bereken_run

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
        "beurswaarde": {
            "bedrag": 10000,
            "valuta": "EUR",
            "bron": [2],
            "peildatum": _P0_DAG.isoformat(),
        },
    }
    if uitgifte is not None:
        gegevens["uitgifte"] = uitgifte
    return gegevens | vervanging


def _statussen(uitkomst: Document) -> dict[str, object]:
    return {naam: cast(Document, uitkomst[naam])["status"] for naam in _UITKOMSTEN}


def _bereken(invoer: Document) -> Document:
    return uitkeringsrendement(invoer, D(100), "EUR", _P0_DAG)


_GELEVERD: Document = {"id": "L1", "soort": "aandelenbeloning", "aantal": 2, "prijs": 50}


@pytest.mark.parametrize(
    ("uitgifte", "bedrag", "netto", "totaal"),
    [
        (
            _bron(transacties=[{"soort": "aandelenbeloning", "aantal": 2, "prijs": 50}]),
            100,
            400,
            D(".07"),
        ),
        (_bron(transacties=[_GELEVERD, _GELEVERD]), 100, 400, D(".07")),
        (
            _bron(transacties=[_GELEVERD | {"aantal": 1}, _GELEVERD | {"id": "L2", "aantal": 1}]),
            100,
            400,
            D(".07"),
        ),
        (_bron(transacties=[{"soort": "emissie", "aantal": 12, "prijs": 50}]), 600, -100, D(".02")),
        (_bron(0), 0, 500, D(".08")),
        (_bron(transacties=[{"soort": "kasbeloning"}]), 0, 500, D(".08")),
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


_JSON_LEVERING = '{"id": %s, "soort": "aandelenbeloning", "aantal": %s, "prijs": 50}'


@pytest.mark.parametrize(
    ("periode", "transacties", "totaal"),
    [
        ("FY2025", f"[{_JSON_LEVERING % (1, 2)}]", D(".07")),
        ("2026", f"[{_JSON_LEVERING % (42, 2)}, {_JSON_LEVERING % ('42.0', 2)}]", D(".07")),
        ("2026", f"[{_JSON_LEVERING % (42, 2)}, {_JSON_LEVERING % ('42.0', 3)}]", None),
        ("2026", f"[{_JSON_LEVERING % ('42.0', 1)}, {_JSON_LEVERING % ('"42"', 1)}]", D(".07")),
    ],
)
def test_jaarlabel_en_numerieke_id_uit_json(
    periode: str, transacties: str, totaal: Decimal | None
) -> None:
    rij = f'"periode": "{periode}", "bron": [1], "grondslag": "aangekondigd", "valuta": "EUR"'
    rij += f', "peildatum": "{_P0_DAG.isoformat()}"'
    beurswaarde = f'"bedrag": 10000, "valuta": "EUR", "bron": [2], "peildatum": "{_P0_DAG}"'
    invoer = lees_document(
        f'{{"dividend": {{{rij}, "bedrag": 3}}, "inkoop": {{{rij}, "bedrag": 500}}, '
        f'"uitgifte": {{{rij}, "transacties": {transacties}}}, "beurswaarde": {{{beurswaarde}}}}}'
    )
    uitkomst = _bereken(invoer)
    uitgifte = cast(Document, uitkomst["uitgifte"])
    if totaal is None:
        assert uitgifte["status"] == "niet van toepassing"
        assert uitgifte["redenen"] == [
            "Uitgifte: transactie 42.0 staat er met verschillende gegevens."
        ]
        assert cast(Document, uitkomst["totaal"])["waarde"] is None
        return
    assert uitgifte["bedrag"] == 100
    assert cast(Document, uitkomst["netto_inkoop"])["waarde"] == 400
    assert uitkomst["totaal"] == {
        "waarde": totaal,
        "status": "bruikbaar",
        "redenen": [],
        "periode": periode,
        "grondslag": "aangekondigd",
    }


_LEVERING = _bron(transacties=[{"soort": "aandelenbeloning", "aantal": 2, "prijs": 50}])
_ZONDER_BRON: Document = {"bedrag": 10000, "valuta": "EUR", "peildatum": _P0_DAG.isoformat()}


@pytest.mark.parametrize(
    ("invoer", "bruikbaar"),
    [
        (_uitkeringen(None), {"dividend", "inkoop"}),
        (
            _uitkeringen(_LEVERING, dividend=_bron(3, periode="2025")),
            {*_KOMPONENTEN, "netto_inkoop", "netto_inkooprendement"},
        ),
        (_uitkeringen(_LEVERING | {"periode": "2025"}), {*_KOMPONENTEN}),
        (
            _uitkeringen(_LEVERING, dividend=_bron(3, grondslag="gerealiseerd")),
            {*_KOMPONENTEN, "netto_inkoop", "netto_inkooprendement"},
        ),
        (_uitkeringen(_LEVERING | {"grondslag": "gerealiseerd"}), {*_KOMPONENTEN}),
        (_uitkeringen(_LEVERING, beurswaarde=_ZONDER_BRON), {"dividend", "netto_inkoop"}),
        (
            _uitkeringen(
                _LEVERING, beurswaarde=_ZONDER_BRON | {"bron": [2], "peildatum": "2026-11-03"}
            ),
            {"dividend", "netto_inkoop"},
        ),
        (_uitkeringen(_LEVERING | {"bedrag": 100}), {"dividend", "inkoop"}),
        (
            _uitkeringen(
                _LEVERING | {"periode": "2026-Q3"},
                dividend=_bron(3, periode="2026-Q3"),
                inkoop=_bron(500, periode="2026-Q3"),
            ),
            set(),
        ),
        (
            _uitkeringen(_LEVERING, dividend=_bron(3, periode="2026-Q3")),
            {"inkoop", "uitgifte", "netto_inkoop", "netto_inkooprendement"},
        ),
        (
            _uitkeringen(_bron(transacties=[_GELEVERD, _GELEVERD | {"aantal": 3}])),
            {"dividend", "inkoop"},
        ),
    ],
)
def test_onbruikbare_uitkering_behoudt_deeluitkomsten(
    invoer: Document, bruikbaar: set[str]
) -> None:
    uitkomst = _bereken(invoer)
    statussen = _statussen(uitkomst)
    assert {naam for naam, status in statussen.items() if status == "bruikbaar"} == bruikbaar
    for naam in set(_UITKOMSTEN) - bruikbaar:
        maat = cast(Document, uitkomst[naam])
        assert maat["waarde"] is None and maat["status"] == "niet van toepassing"
        assert maat["redenen"]


def test_inkoop_na_koersdatum_maakt_totaal_onbruikbaar() -> None:
    invoer = replace(_met_verkoop(_invoer(), _verkoop("110")), p0=D(100))
    invoer = replace(invoer, peildatum=Datum(jaar=2026, maand=11, dag=2))
    opgelost: Document = {
        "waarden": {**document_van(invoer), "houdgrens": D(".05")},
        "snapshot_peildatum": "2026-11-04",
        "herkomst": {"p0": {"valuta": "EUR"}},
        "aanvullend": {"historie": [], "uitkeringen": _uitkeringen(_LEVERING)},
    }
    geldig = cast(Document, bereken_run(invoer, opgelost)["uitkeringsrendement"])
    assert cast(Document, geldig["totaal"])["waarde"] == D(".07")
    uitkeringen = cast(Document, cast(Document, opgelost["aanvullend"])["uitkeringen"])
    uitkeringen["inkoop"] = _bron(500, peildatum="2026-11-03")
    uitkomst = cast(Document, bereken_run(invoer, opgelost)["uitkeringsrendement"])
    statussen = _statussen(uitkomst)
    assert {naam for naam, status in statussen.items() if status == "bruikbaar"} == {
        "dividend",
        "uitgifte",
    }
    assert cast(Document, uitkomst["totaal"])["redenen"] == [
        "Bruto inkoop: de bron moet uiterlijk op de koersdatum van P0 beschikbaar zijn."
    ]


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


def test_hernoemde_modelverdeling() -> None:
    invoer = replace(_met_verkoop(_invoer(), _verkoop("110")), p0=D(100))
    opgelost: Document = {
        "waarden": {**document_van(invoer), "houdgrens": D(".05")},
        "snapshot_peildatum": _P0_DAG.isoformat(),
        "herkomst": {"p0": {}},
        "aanvullend": {"historie": []},
    }
    uitvoer = bereken_run(invoer, opgelost)
    verdeling = cast(Document, uitvoer["modelverdeling"])
    gewogen = cast(Document, uitvoer["gewogen"])
    assert "modelverlieskans" not in uitvoer and "mean" not in verdeling
    assert uitvoer["gewicht_verliesscenarios"] == verdeling["loss_share"]
    assert verdeling["gewogen_irr"] == cast(Document, gewogen["irr"])["waarde"]
