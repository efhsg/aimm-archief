"""Een historische run herhaalt met de opgeslagen regels, zonder opslag te wijzigen."""

from copy import deepcopy
from unittest.mock import Mock

from legacy_run_fixture import versie9

from aimm.analytics._run_input import rekeninvoer
from aimm.analytics.run_output import bereken_run
from aimm.analytics.runs import Runs, RunStore


def test_herhaal_echte_v9_run_behoudt_lacuneblokkade_en_meldt_afwijking() -> None:
    run = versie9()
    origineel = deepcopy(run)
    store = Mock(spec=RunStore)
    store.get.return_value = run
    runs = Runs(store)
    assert runs.herhaal(run.id) == ()
    assert run == origineel
    store.add.assert_not_called()
    # De huidige regels geven bij dezelfde invoer juist een bruikbare grens.
    waarden = run.opgeloste_invoer["waarden"]
    assert isinstance(waarden, dict)
    invoer = rekeninvoer({pad: waarde for pad, waarde in waarden.items() if pad != "houdgrens"})
    assert bereken_run(invoer, run.opgeloste_invoer)["modelzone"] != run.uitvoer["modelzone"]
    # Herhaal rekent echt opnieuw; een opgeslagen rekenfout blijft geen waarheid.
    gewogen = run.uitvoer["gewogen"]
    assert isinstance(gewogen, dict)
    grens = gewogen["koopgrens"]
    assert isinstance(grens, dict)
    grens["waarde"] = 0
    assert [v.pad for v in runs.herhaal(run.id)] == ["gewogen.koopgrens.waarde"]
