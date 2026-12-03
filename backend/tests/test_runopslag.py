"""Historische runs blijven ongewijzigd leesbaar; herhalen vereist versie 11."""

from copy import deepcopy
from unittest.mock import Mock

import pytest
from legacy_run_fixture import versie9

from aimm.analytics.contracts import Voorbehoud
from aimm.analytics.runs import Runs, RunStore
from aimm.application.analysis_read import voorbehouden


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
