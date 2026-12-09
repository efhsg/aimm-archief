"""A.10 en A.13 voor de opgeslagen normtoets, uitkeringen en alternatieven."""

from dataclasses import replace
from datetime import date
from decimal import Decimal
from typing import cast

import pytest
from test_analytics import _ev_invoer, _invoer, _met_verkoop, _verkoop

from aimm.analytics._run_input import document_van
from aimm.analytics.api import bereken
from aimm.analytics.contracts import Datum, Maat
from aimm.analytics.decision import beslis, historical_distribution
from aimm.analytics.run_contracts import Document
from aimm.analytics.run_output import bereken_run

D = Decimal
_DAY = date(2026, 11, 2)


@pytest.mark.parametrize(
    ("verkoop", "q", "houdgrens", "toets", "zone"),
    [
        ("110", ".10", ".05", "q gehaald", "KOPEN"),
        ("105", ".10", ".05", "q niet gehaald", "HOUDEN"),
        ("99", ".10", "0", "q niet gehaald", "VERKOPEN"),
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


@pytest.mark.parametrize("houdgrens", [D(".05")])
def test_statusvoorrang(houdgrens: Decimal | None) -> None:
    invoer = replace(_met_verkoop(_invoer(), _verkoop("111")), p0=D(100))
    gewogen = bereken(invoer).gewogen
    redenen = ("Kredietvoorwaarden ontbreken.",)
    met_redenen = replace(gewogen, koopgrens=replace(gewogen.koopgrens, redenen=redenen))
    toets, prijs, zone = beslis(met_redenen, invoer.q, houdgrens)
    assert toets.status == "q gehaald" and prijs.status == zone.status == "bruikbaar"
    assert toets.redenen == prijs.redenen == zone.redenen == redenen
    assert prijs.waarde is not None and zone.waarde == "KOPEN"
    geblokkeerd = replace(gewogen, koopgrens=Maat(None, "geblokkeerd", redenen))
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
                "rijen": [rente, zonder_vervaldag],
            },
        },
    }
    uitkomst = cast(Document, bereken_run(invoer, opgelost)["alternatieven"])
    geldig, zonder_looptijd = cast(list[Document], uitkomst["rijen"])
    assert geldig["status"] == "bruikbaar" and geldig["waarde"] == D(".03")
    assert zonder_looptijd["status"] == "niet van toepassing" and zonder_looptijd["waarde"] is None
    assert zonder_looptijd["redenen"] == [
        "Risicovrije rente vereist de beleggersvaluta en looptijd H."
    ]


def test_waarderingscurve_bewaart_irr_of_reden_per_punt() -> None:
    invoer = _ev_invoer()
    jaar: Document = {
        "jaar": "2025",
        "begin": "2025-01-01",
        "einde": "2025-12-31",
        "koers": {"slotkoers": 10},
        "waarden": {
            "aandelen_uitstaand": 10,
            "bruto_schuld_totaal": 0,
            "liquide_middelen": 0,
            "kortlopende_beleggingen": 0,
            "minderheidsbelangen": 0,
            "bedrijfsresultaat_ifrs": 100,
            "afschrijvingen_amortisatie": 0,
        },
    }
    opgelost: Document = {
        "waarden": {**document_van(invoer), "houdgrens": None},
        "snapshot_peildatum": _DAY.isoformat(),
        "herkomst": {"p0": {}},
        "aanvullend": {"historie": [jaar]},
    }
    uitvoer = bereken_run(invoer, opgelost)
    curve = cast(Document, cast(Document, uitvoer["waardering"])["curve"])
    ankers = cast(Document, curve["ankers"])
    assert cast(Document, ankers["model"])["waarde"] == 6
    assert cast(Document, ankers["nu"])["waarde"] == 4
    basis = next(s for s in cast(list[Document], uitvoer["scenarios"]) if s["rol"] == "basis")
    eind = cast(Document, basis["eindmultiple"])["waarde"]
    assert eind is not None and cast(Document, ankers["fundamenteel"])["waarde"] == eind
    band = cast(Document, curve["historische_band"])
    assert band["laag"] == band["hoog"] == 1
    punten = cast(list[Document], curve["punten"])
    irr = {punt["multiple"]: cast(Document, punt["irr"]) for punt in punten}
    assert irr[D("6.6")] == {"waarde": 0, "status": "bruikbaar", "redenen": []}
    assert irr[D("4.5")] == {
        "waarde": pytest.approx(D("-.525")),
        "status": "bruikbaar",
        "redenen": [],
    }
    assert irr[1] == {
        "waarde": None,
        "status": "onbeschikbaar",
        "redenen": ["De geschaalde verkoopprijs is negatief."],
    }
    vast = _met_verkoop(invoer, _verkoop("100"))
    opgelost["waarden"] = {**document_van(vast), "houdgrens": None}
    waardering = cast(Document, bereken_run(vast, opgelost)["waardering"])
    assert waardering["curve"] == {
        "waarde": None,
        "status": "niet van toepassing",
        "redenen": ["Een positieve verkoopmaatstaf en netto brug per scenario zijn vereist."],
        "punten": [],
    }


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
    for fout in (reeks | {"values": [0, 0]},):
        status = historical_distribution(fout, 3, _DAY)
        assert status["status"] == "niet van toepassing" and status["redenen"]
