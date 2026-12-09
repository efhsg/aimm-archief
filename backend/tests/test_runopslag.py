"""Historische runs blijven ongewijzigd leesbaar; herhalen vereist de huidige versie."""

from copy import deepcopy
from dataclasses import replace
from decimal import Decimal
from typing import cast
from unittest.mock import Mock

import pytest
from legacy_run_fixture import versie9
from rapport_fixture import rapportinvoer, run_document
from test_analytics import JAAR, _invoer

from aimm.analytics._run_input import document_van
from aimm.analytics.api import CALCULATION_VERSION
from aimm.analytics.contracts import EvEbitdaVerkoop, EvPosten, Voorbehoud
from aimm.analytics.run_contracts import Document, Json
from aimm.analytics.run_output import KWALITEIT_HISTORIE, KWALITEIT_JAAR, bereken_run
from aimm.analytics.runs import Runs, RunStore
from aimm.application.analysis_read import voorbehouden, zonder_oude_voorbehouden
from aimm.application.rapport_schema import schema8


def test_oude_run_blijft_leesbaar_maar_herhaalt_niet() -> None:
    run = versie9()
    origineel = deepcopy(run)
    store = Mock(spec=RunStore)
    store.get.return_value = run
    runs = Runs(store)
    assert runs.toon(run.id) == origineel
    with pytest.raises(ValueError, match="Opgeslagen rekenversie 9"):
        runs.herhaal(run.id)
    assert run == origineel
    # Spec 32: een opgeslagen tekstvoorbehoud leest als item zonder bron.
    assert voorbehouden(run.opgeloste_invoer["waarden"]) == (  # type: ignore[arg-type]
        Voorbehoud(tekst="Herfinancieringsvoorwaarden voor bankleningen zijn onbekend"),
    )
    store.add.assert_not_called()


def test_oude_run_toont_voorbehoud_alleen_onder_voorbehouden() -> None:
    """R1-F2: een v9-run kopieerde het voorbehoud in redenen; de weergave laat die kopieën weg,
    houdt de geblokkeerde status uitgelegd en wijzigt de opgeslagen run niet."""
    run = versie9()
    origineel = deepcopy(run)
    tekst = "Herfinancieringsvoorwaarden voor bankleningen zijn onbekend"
    assert tekst in str(run.uitvoer)
    weergave = zonder_oude_voorbehouden(run)
    assert tekst not in str(weergave.uitvoer)
    zone = weergave.uitvoer["modelzone"]
    assert zone == {
        "redenen": ["Op grond van de voorbehouden; zie Voorbehouden."],
        "status": "geblokkeerd",
        "waarde": None,
    }
    assert run == origineel
    data = schema8(replace(rapportinvoer(), run=run, aanbeveling=None))
    assert data["cover"]["price_tile"]["end_multiple"][0].endswith("Basis —")
    assert str(data).count(tekst) == 1
    assert data["audit_page"]["prepared"]["reservations"] == [f"1. {tekst}"]


def test_herhaal_oude_ev_curve_met_financieringstekort_in_basis() -> None:
    d = Decimal
    jaar = replace(JAAR, ebitmarge=d(".02"), capexratio=d(".02"))
    model = _invoer(jaren=(jaar,))
    invoer = replace(
        model,
        p0=d(25),
        ev_posten=EvPosten(kortlopende_beleggingen=d("1.5"), minderheidsbelangen=d(0)),
        scenarios=tuple(
            replace(
                s,
                jaren=(replace(jaar, capexratio=d(".07")),) if s.rol == "basis" else (jaar,),
                verkoopaanname=EvEbitdaVerkoop(naam="EV/EBITDA", ev_ebitda=d(15)),
            )
            for s in model.scenarios
        ),
    )
    opgelost: Document = {
        "waarden": {**document_van(invoer), "houdgrens": d(".05")},
        "herkomst": {"p0": {}},
        "aanvullend": {"historie": []},
    }
    uitvoer = bereken_run(invoer, opgelost)
    scenarios = cast(list[Document], uitvoer["scenarios"])
    basis = next(s for s in scenarios if s["rol"] == "basis")
    assert cast(Document, basis["horizonbrug"])["cash"] == -5
    p_h = cast(Document, cast(Document, basis["waardering"])["p_h"])
    assert p_h["waarde"] == 20 and p_h["status"] == "niet financierbaar"
    assert basis["eindmultiple"] == {**p_h, "waarde": None}

    # De uitvoervorm zonder eindmultiple nam ook een niet-financierbare P[H] op in de curve.
    # EV = 20 + 5 - 1,5, EBITDA = 2. Het modelanker op 15 bepaalt hier het curvebereik.
    waardering = cast(Document, uitvoer["waardering"])
    curve = cast(Document, waardering["curve"])
    ankers = cast(Document, curve["ankers"])
    assert cast(Document, ankers["fundamenteel"])["waarde"] is None
    oud_anker: Document = {
        "waarde": d("11.75"),
        "status": "niet financierbaar",
        "redenen": curve["redenen"],
    }
    oude_scenarios: list[Json] = [
        {veld: waarde for veld, waarde in scenario.items() if veld != "eindmultiple"}
        for scenario in scenarios
    ]
    oude_curve = {**curve, "ankers": {**ankers, "fundamenteel": oud_anker}}
    oude_uitvoer: Document = {
        **uitvoer,
        "scenarios": oude_scenarios,
        "waardering": {**waardering, "curve": oude_curve},
    }
    run = replace(
        rapportinvoer(oude_uitvoer | {"_opgelost": opgelost}).run,
        calculation_version=CALCULATION_VERSION,
    )
    opgeslagen = deepcopy(run)
    store = Mock(spec=RunStore)
    store.get.return_value = run
    runs = Runs(store)
    assert runs.herhaal(run.id) == ()
    assert run == opgeslagen
    store.add.assert_not_called()

    oud_anker["waarde"] = d(12)
    assert [v.pad for v in runs.herhaal(run.id)] == ["waardering.curve.ankers.fundamenteel.waarde"]


def test_herhaal_run_van_voor_de_kwaliteitsmaatstaven_geeft_geen_verschillen() -> None:
    # Aanbeveling op doel: een opgeslagen run zonder kwaliteitsvelden herhaalt zonder verschil.
    jaar = {
        "jaar": "2025",
        "begin": "2025-01-01",
        "einde": "2025-12-31",
        "koers": None,
        "waarden": {"netto_omzet": Decimal(100), "bedrijfsresultaat_ifrs": Decimal(10)},
    }
    nieuw = run_document(historie=[jaar])
    oud = deepcopy(nieuw)
    historie = cast(Document, oud["historie"])
    for veld in KWALITEIT_HISTORIE:
        historie.pop(veld)
    for rij in cast(list[Document], historie["boekjaren"]):
        for veld in KWALITEIT_JAAR:
            cast(Document, rij["maatstaven"]).pop(veld)
    store = Mock(spec=RunStore)
    runs = Runs(store)
    for uitvoer in (oud, nieuw):
        store.get.return_value = replace(
            rapportinvoer(uitvoer).run, calculation_version=CALCULATION_VERSION
        )
        assert runs.herhaal(store.get.return_value.id) == ()
