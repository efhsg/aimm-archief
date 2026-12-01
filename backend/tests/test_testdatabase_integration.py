"""De fixture wist alleen de toegewezen testdatabase, als `aimm_test`.

Vóór TRUNCATE of DROP SCHEMA eist `reset_test_database` exact de database van dit
proces (`aimm_test` serieel, `aimm_test_gwN` voor werker gwN) en `current_user =
aimm_test`; anders faalt de test en blijft alles staan. Een nieuwe database bouwt Alembic
op; de volgende test daar begint leeg, met het beslisprofiel van de migratie.
"""

import conftest
import pytest
from sqlalchemy import create_engine, text

pytestmark = pytest.mark.integration


def _sql(url: str, statement: str) -> list[tuple[object, ...]]:
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            result = connection.execute(text(statement))
            return [tuple(row) for row in result] if result.returns_rows else []
    finally:
        engine.dispose()


def _proefrij(url: str) -> None:
    _sql(url, "INSERT INTO backup.jobs (kind) VALUES ('manual')")


def _rows(url: str) -> int:
    count = _sql(url, "SELECT count(*) FROM backup.jobs")[0][0]
    assert isinstance(count, int)
    return count


def _refused(url: str) -> None:
    with pytest.raises(pytest.fail.Exception, match="er is niets gewist"):
        conftest.reset_test_database(url, "head")


def test_weigert_een_andere_werkerdatabase(
    test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    _proefrij(test_database_url)
    own = conftest.assigned_database()
    other = "gw1" if own == "aimm_test_gw0" else "gw0"
    monkeypatch.setenv("PYTEST_XDIST_WORKER", other)

    _refused(test_database_url)
    assert _rows(test_database_url) == 1
