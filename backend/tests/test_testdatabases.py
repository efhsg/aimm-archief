"""Keuze van het aantal werkers vóór de eerste test (backend/tests/conftest.py).

Vier werkers alleen als elke werkerdatabase bereikbaar is als `aimm_test` met de
verwachte naam; elke afwijking geeft dezelfde herstelmelding en nul werkers. Voor
aimm-dev of een onbekend project weigert de suite vóór databasecontact.
"""

import conftest
import pytest

_URL = "postgresql+psycopg://aimm_test:synthetisch-wachtwoord@db:5432/aimm_test"


def _choose(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    config: pytest.Config,
    identities: dict[str, tuple[str, str] | None],
) -> tuple[int, str, list[str]]:
    contacted: list[str] = []

    def identity(url: str) -> tuple[str, str] | None:
        database = url.rsplit("/", 1)[1]
        contacted.append(database)
        return identities.get(database, (database, "aimm_test"))

    monkeypatch.setenv("AIMM_COMPOSE_PROJECT", "aimm-verify-proef")
    monkeypatch.setenv("TEST_DATABASE_URL", _URL)
    monkeypatch.setattr(conftest, "_identity", identity)
    workers = conftest.pytest_xdist_auto_num_workers(config)
    return workers, capsys.readouterr().out, contacted


def test_vier_werkers_als_elke_werkerdatabase_klopt(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], pytestconfig: pytest.Config
) -> None:
    workers, out, contacted = _choose(monkeypatch, capsys, pytestconfig, {})

    assert workers == 4
    assert contacted == ["aimm_test_gw0", "aimm_test_gw1", "aimm_test_gw2", "aimm_test_gw3"]
    assert "4 werkers" in out


@pytest.mark.parametrize(
    "afwijking",
    [
        None,  # ontbreekt of onbereikbaar
        ("aimm_test", "aimm_test"),  # afwijkende databasenaam
        ("aimm_test_gw2", "aimm_app"),  # afwijkende gebruiker
    ],
)
def test_een_afwijkende_werkerdatabase_geeft_nul_werkers_en_dezelfde_melding(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    pytestconfig: pytest.Config,
    afwijking: tuple[str, str] | None,
) -> None:
    workers, out, _ = _choose(monkeypatch, capsys, pytestconfig, {"aimm_test_gw2": afwijking})

    assert workers == 0
    assert out.strip() == conftest._FALLBACK
    assert "sh scripts/test-databases.sh" in out
    assert "synthetisch-wachtwoord" not in out


def test_aimm_dev_weigert_voor_databasecontact(
    monkeypatch: pytest.MonkeyPatch, pytestconfig: pytest.Config
) -> None:
    monkeypatch.setenv("AIMM_COMPOSE_PROJECT", "aimm-dev")
    monkeypatch.setenv("TEST_DATABASE_URL", _URL)
    monkeypatch.setattr(conftest, "_identity", lambda url: pytest.fail("databasecontact"))

    with pytest.raises(pytest.UsageError, match="aimm-dev"):
        conftest.pytest_xdist_auto_num_workers(pytestconfig)
