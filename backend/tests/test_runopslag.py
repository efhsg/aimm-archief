"""Historische runs blijven ongewijzigd leesbaar; herhalen vereist de huidige versie."""

from copy import deepcopy
from dataclasses import replace
from unittest.mock import Mock

import pytest
from legacy_run_fixture import versie9
from rapport_fixture import rapportinvoer

from aimm.analytics.contracts import Voorbehoud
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
