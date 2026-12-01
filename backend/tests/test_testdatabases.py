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


def test_aimm_dev_weigert_voor_databasecontact(
    monkeypatch: pytest.MonkeyPatch, pytestconfig: pytest.Config
) -> None:
    monkeypatch.setenv("AIMM_COMPOSE_PROJECT", "aimm-dev")
    monkeypatch.setenv("TEST_DATABASE_URL", _URL)
    monkeypatch.setattr(conftest, "_identity", lambda url: pytest.fail("databasecontact"))

    with pytest.raises(pytest.UsageError, match="aimm-dev"):
        conftest.pytest_xdist_auto_num_workers(pytestconfig)
