"""A.10 en A.13 voor de opgeslagen normtoets, uitkeringen en alternatieven."""

from dataclasses import replace
from datetime import date
from decimal import Decimal
from typing import cast

import pytest
from test_analytics import _invoer, _met_verkoop, _verkoop

from aimm.analytics._run_input import document_van
from aimm.analytics.api import bereken
from aimm.analytics.contracts import Datum, Maat
from aimm.analytics.decision import beslis, historical_distribution, uitkeringsrendement
from aimm.analytics.run_contracts import Document
from aimm.analytics.run_output import bereken_run

D = Decimal
_DAY = date(2026, 11, 2)


@pytest.mark.parametrize(
    ("verkoop", "q", "houdgrens", "toets", "zone"),
    [
        ("110", ".10", ".05", "q gehaald", "KOPEN"),
        ("109.99999995", ".10", ".05", "q gehaald", "KOPEN"),
        ("109.99999980", ".10", ".05", "q niet gehaald", "HOUDEN"),
        ("109.99999995", ".10", ".10", "q gehaald", "KOPEN"),
        ("105", ".10", ".05", "q niet gehaald", "HOUDEN"),
        ("104.99999995", ".10", ".05", "q niet gehaald", "HOUDEN"),
        ("104.99999980", ".10", ".05", "q niet gehaald", "VERKOPEN"),
        ("100", ".10", "0", "q niet gehaald", "HOUDEN"),
        ("99", ".10", "0", "q niet gehaald", "VERKOPEN"),
        ("100", "0", "0", "q gehaald", "KOPEN"),
        ("99", "0", "0", "q niet gehaald", "VERKOPEN"),
        ("111", ".10", None, "q gehaald", None),
    ],
)
def test_gewogen_normen(
    verkoop: str, q: str, houdgrens: str | None, toets: str, zone: str | None
) -> None:
    invoer = replace(_met_verkoop(_invoer(), _verkoop(verkoop)), p0=D(100), q=D(q))
    gewogen = bereken(invoer).gewogen
    grens = None if houdgrens is None else D(houdgrens)
    q_toets, houdprijs, modelzone = beslis(gewogen, invoer.q, grens)
    assert q_toets.status == toets
    assert modelzone.waarde == zone
    if grens is None:
        assert modelzone.status == houdprijs.status == "niet van toepassing"
        assert modelzone.redenen == houdprijs.redenen == ("Houdgrens uitgeschakeld.",)
    elif grens == 0:
        assert houdprijs.waarde == D(verkoop)
    elif grens == invoer.q and D(verkoop) < 110:
        assert gewogen.koopgrens.waarde is not None and gewogen.koopgrens.waarde < 100
        assert houdprijs.waarde is not None and houdprijs.waarde < 100


@pytest.mark.parametrize("houdgrens", [D(".05"), None])
def test_statusvoorrang(houdgrens: Decimal | None) -> None:
    invoer = replace(_met_verkoop(_invoer(), _verkoop("111")), p0=D(100))
    gewogen = bereken(invoer).gewogen
    redenen = ("Kredietvoorwaarden ontbreken.",)
    geblokkeerd = bereken(replace(invoer, beslissende_lacunes=redenen)).gewogen
    toets, prijs, zone = beslis(geblokkeerd, invoer.q, houdgrens)
    assert toets.status == prijs.status == zone.status == "geblokkeerd"
    assert toets.redenen == prijs.redenen == zone.redenen == redenen
    assert prijs.waarde is None and zone.waarde is None
    for irr, verwacht in (
        (Maat(D(".11"), "conditioneel", redenen), "conditioneel"),
        (Maat(None, "onbeschikbaar", redenen), "onbekend"),
    ):
        toets, _, zone = beslis(replace(gewogen, irr=irr), invoer.q, houdgrens)
        assert toets.status == verwacht and toets.redenen == redenen
        assert zone.waarde is None and zone.redenen
        assert zone.status == ("niet van toepassing" if houdgrens is None else verwacht)


@pytest.mark.parametrize(
    ("deel", "vervanging", "mist"),
    [
        ("inkoop", {"bedrag": 0}, None),
        ("inkoop", {"grondslag": None}, "inkoop"),
        ("dividend", {"grondslag": None}, "dividend"),
        ("beurswaarde", {"bedrag": 0}, "inkoop"),
        ("dividend", {"bedrag": -1}, "dividend"),
        ("inkoop", {"valuta": "USD"}, "inkoop"),
    ],
)
def test_uitkeringsrendement(deel: str, vervanging: Document, mist: str | None) -> None:
    gegevens: dict[str, Document] = {
        "dividend": {
            "bedrag": D("1.24"),
            "periode": "FY2025",
            "bron": [2],
            "grondslag": "gerealiseerd",
            "valuta": "EUR",
            "peildatum": _DAY.isoformat(),
        },
        "inkoop": {
            "bedrag": 1000,
            "periode": "2026",
            "bron": [12],
            "grondslag": "aangekondigd",
            "valuta": "EUR",
            "peildatum": _DAY.isoformat(),
        },
        "beurswaarde": {"bedrag": D("28265.56421325"), "valuta": "EUR"},
    }
    invoer: Document = {
        naam: rij | (vervanging if naam == deel else {}) for naam, rij in gegevens.items()
    }
    uitkomst = uitkeringsrendement(invoer, D("32.75"), "EUR", _DAY)
    totaal = uitkomst["totaal"]
    assert isinstance(totaal, dict)
    if mist is None:
        assert totaal["waarde"] == D("1.24") / D("32.75")
    else:
        component = uitkomst[mist]
        bruikbaar = uitkomst["inkoop" if mist == "dividend" else "dividend"]
        assert isinstance(bruikbaar, dict) and bruikbaar["status"] == "bruikbaar"
        assert isinstance(component, dict)
        assert totaal == {veld: component[veld] for veld in ("waarde", "status", "redenen")}
        assert totaal["redenen"] and totaal["waarde"] is None
        broninvoer = cast(Document, invoer[mist])
        for veld in ("periode", "bron", "grondslag"):
            assert component[veld] == broninvoer[veld]


def test_alternatieven_volgen_koersdatum_en_aantoonbare_looptijd() -> None:
    invoer = replace(_invoer(), peildatum=Datum(jaar=2026, maand=11, dag=2))
    rente: Document = {
        "role": "riskfree",
        "return_kind": "ytm",
        "annual_return": D(".03"),
        "currency": "EUR",
        "as_of": "2026-11-02",
        "source_refs": [1],
        "comparison": {"horizon_years": 1, "costs": "before", "tax": "before"},
        "holding_basis": "to_maturity",
        "maturity_date": "2027-11-02",
    }
    zonder_vervaldag = {veld: waarde for veld, waarde in rente.items() if veld != "maturity_date"}
    opgelost: Document = {
        "waarden": {**document_van(invoer), "houdgrens": D(".05")},
        "snapshot_peildatum": "2026-11-04",
        "herkomst": {"p0": {"valuta": "EUR"}},
        "aanvullend": {
            "historie": [],
            "alternatieven": {
                "beleggersvaluta": "EUR",
                "rijen": [
                    rente,
                    rente | {"as_of": "2026-11-03"},
                    zonder_vervaldag,
                    zonder_vervaldag | {"holding_basis": "sale_before_maturity"},
                    rente | {"holding_basis": "sale_before_maturity"},
                    rente | {"maturity_date": "2028-11-02"},
                ],
            },
        },
    }
    uitkomst = cast(Document, bereken_run(invoer, opgelost)["alternatieven"])
    geldig, te_laat, *zonder_looptijd = cast(list[Document], uitkomst["rijen"])
    assert geldig["status"] == "bruikbaar" and geldig["waarde"] == D(".03")
    assert te_laat["redenen"] == ["Een peildatum uiterlijk op de analysepeildatum is vereist."]
    for rij in (te_laat, *zonder_looptijd):
        assert rij["status"] == "niet van toepassing" and rij["waarde"] is None
    for rij in zonder_looptijd:
        assert rij["redenen"] == ["Risicovrije rente vereist de beleggersvaluta en looptijd H."]


def test_waarderingscurve_bewaart_irr_of_reden_per_punt() -> None:
    invoer = replace(_met_verkoop(_invoer(), _verkoop("100")), p0=D(100))
    grondslag: Document = {
        "maatstaf_op_h": 10,
        "netto_brug_op_h": {s.rol: -100 for s in invoer.scenarios},
        "maatstaf_nu": 100,
        "netto_brug_nu": 0,
    }
    opgelost: Document = {
        "waarden": {**document_van(invoer), "houdgrens": D(".05")},
        "snapshot_peildatum": _DAY.isoformat(),
        "herkomst": {"p0": {}},
        "aanvullend": {"historie": [], "waarderingsbasis": grondslag},
    }
    uitvoer = cast(Document, bereken_run(invoer, opgelost)["waardering"])
    curve = cast(Document, uitvoer["curve"])
    punten = cast(list[Document], curve["punten"])
    irr = {punt["multiple"]: cast(Document, punt["irr"]) for punt in punten}
    assert irr[20] == {"waarde": 0, "status": "bruikbaar", "redenen": []}
    assert irr[15] == {"waarde": D("-.5"), "status": "bruikbaar", "redenen": []}
    assert irr[1] == {
        "waarde": None,
        "status": "onbeschikbaar",
        "redenen": ["De geschaalde verkoopprijs is negatief."],
    }
    grondslag.pop("netto_brug_op_h")
    uitvoer = cast(Document, bereken_run(invoer, opgelost)["waardering"])
    curve = cast(Document, uitvoer["curve"])
    assert curve["punten"] == [] and curve["status"] == "niet van toepassing" and curve["redenen"]


def test_historie_met_nul_en_totaalverlies() -> None:
    reeks: Document = {
        "kind": "historical_annual",
        "return_basis": "total_return",
        "period": "2020-2024",
        "values": [0, -1, 0, 0, 0],
        "source_refs": [1],
    }
    historie = historical_distribution(reeks, 3, _DAY)
    assert historie["count"] == 3 and historie["overlapping"] is True
    assert historie["windows"] == [-1, -1, 0]
    assert historie["loss_share"] == D(2) / 3
    assert historie["p10"] is historie["p90"] is None and historie["limitation"]
    assert historical_distribution(reeks, 5, _DAY)["overlapping"] is False
    for fout in (
        reeks | {"source_refs": []},
        reeks | {"values": [0, 0]},
        reeks | {"period": "2023-2027"},
        reeks | {"values": [0, -2, 0, 0, 0]},
    ):
        status = historical_distribution(fout, 3, _DAY)
        assert status["status"] == "niet van toepassing" and status["redenen"]
