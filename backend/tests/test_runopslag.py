"""Historische runs blijven ongewijzigd leesbaar; herhalen vereist versie 11."""

from copy import deepcopy
from unittest.mock import Mock

import pytest
from legacy_run_fixture import versie9

from aimm.analytics.runs import Runs, RunStore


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
    store.add.assert_not_called()
