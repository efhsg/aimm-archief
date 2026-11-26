"""De fixture wist alleen de toegewezen testdatabase, als `aimm_test`.

Vóór TRUNCATE of DROP SCHEMA eist `reset_test_database` exact de database van dit
proces (`aimm_test` serieel, `aimm_test_gwN` voor werker gwN) en `current_user =
aimm_test`; anders faalt de test en blijft alles staan. Een nieuwe database bouwt Alembic
op; de volgende test daar begint leeg, met het beslisprofiel van de migratie.
"""

import conftest
import pytest
from sqlalchemy import create_engine, make_url, text

pytestmark = pytest.mark.integration

_PROFILE = "SELECT q, houdgrens, verliesbudget, concentratiegrens FROM analytics.beslisprofiel"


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


def test_weigert_een_naam_buiten_de_vijf(
    test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    _proefrij(test_database_url)
    monkeypatch.setenv("PYTEST_XDIST_WORKER", "gw4")

    _refused(test_database_url)
    assert _rows(test_database_url) == 1


def test_weigert_een_andere_gebruiker(test_database_url: str) -> None:
    """Rechtentest: vraagt het lidmaatschap uit AIMM_DB_TEST_AS_APP=1 (README)."""
    _proefrij(test_database_url)
    as_app = make_url(test_database_url).update_query_dict({"options": "-c role=aimm_app"})

    _refused(as_app.render_as_string(hide_password=False))
    assert _rows(test_database_url) == 1


def test_alembic_bouwt_een_nieuwe_database_en_de_volgende_test_begint_schoon(
    test_database_url: str,
) -> None:
    for schema in conftest._SCHEMAS:
        _sql(test_database_url, f"DROP SCHEMA {schema} CASCADE")
    _sql(test_database_url, "DROP TABLE public.alembic_version")

    conftest.reset_test_database(test_database_url, "head")  # Alembic bouwt de lege database op
    head = conftest._head()
    assert _sql(test_database_url, "SELECT current_database(), current_user") == [
        (conftest.assigned_database(), "aimm_test")
    ]
    assert _sql(test_database_url, "SELECT version_num FROM public.alembic_version") == [(head,)]
    migration_profile = _sql(test_database_url, _PROFILE)
    _proefrij(test_database_url)
    _sql(test_database_url, "UPDATE analytics.beslisprofiel SET q = 0.2, concentratiegrens = 0.3")
    assert _sql(test_database_url, _PROFILE) != migration_profile

    conftest.reset_test_database(test_database_url, "head")  # zoals de fixture van de volgende test
    assert _rows(test_database_url) == 0
    assert _sql(test_database_url, _PROFILE) == migration_profile
