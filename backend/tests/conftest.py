"""Veilig afgebakende PostgreSQL-testdatabases voor integratiecontroles.

Serieel gebruikt de suite `aimm_test`; met `-n auto` krijgt elke werker gwN van
pytest-xdist zijn eigen database `aimm_test_gwN` (dezelfde eigenaar en rechten, zie
docker/db-init.sh en scripts/test-databases.sh).
"""

import os
from collections.abc import Iterator
from functools import cache

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Connection, Engine, create_engine, make_url, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import NullPool

_TEST_USER = "aimm_test"
_WORKERS = 4
_WORKER_DATABASES = tuple(f"aimm_test_gw{n}" for n in range(_WORKERS))
_TEST_DATABASES = ("aimm_test", *_WORKER_DATABASES)
_FALLBACK = (
    "Integratietests serieel met 0 werkers: niet elke werkerdatabase "
    f"{', '.join(_WORKER_DATABASES)} is bereikbaar als {_TEST_USER}. "
    "Herstel: sh scripts/test-databases.sh (README: Integratietests)."
)
_SCHEMAS = ["securities", "backup", "evidence", "equity_intelligence", "analytics", "application"]

# Databases waarin sinds de laatste opbouw een test met de marker `schema_wijziging` liep.
_schema_changed: set[str] = set()


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers", "schema_wijziging: de test wijzigt schema of rechten (DDL of GRANT/REVOKE)"
    )


def _refuse_outside_test_project() -> None:
    """De bestaande projectgrens (docker/db-init.sh): nooit aimm-dev of een onbekend project."""
    project = os.environ.get("AIMM_COMPOSE_PROJECT", "")
    if project in ("", "aimm-dev"):
        raise pytest.UsageError(
            f"Geweigerd: integratietests alleen in een testomgeving, niet voor project "
            f"'{project or 'onbekend'}'; er is geen database benaderd"
        )


def assigned_database() -> str:
    """De database van dit proces: `aimm_test` serieel, `aimm_test_gwN` voor werker gwN."""
    worker = os.environ.get("PYTEST_XDIST_WORKER")
    database = "aimm_test" if worker is None else f"aimm_test_{worker}"
    if database not in _TEST_DATABASES:
        pytest.fail(f"Geen testdatabase ({database}); er is niets gewist")
    return database


def database_url(url: str, database: str) -> str:
    return make_url(url).set(database=database).render_as_string(hide_password=False)


def _identity(url: str) -> tuple[str, str] | None:
    """(database, gebruiker) van een nieuwe verbinding, of None als die niet lukt."""
    engine = create_engine(
        url, hide_parameters=True, poolclass=NullPool, connect_args={"connect_timeout": 5}
    )
    try:
        with engine.connect() as connection:
            database, user = connection.execute(
                text("SELECT current_database(), current_user")
            ).one()
            return (database, user)
    except OperationalError:
        return None  # de reden kan verbindingsgegevens bevatten; de melding noemt hem niet
    finally:
        engine.dispose()


def pytest_xdist_auto_num_workers(config: pytest.Config) -> int:
    """`-n auto`: vier werkers als elke werkerdatabase klopt, anders serieel.

    Draait vóór de eerste test en vóór wissen, op het hoofdproces.
    """
    _refuse_outside_test_project()
    url = os.environ.get("TEST_DATABASE_URL")
    if url and all(
        _identity(database_url(url, database)) == (database, _TEST_USER)
        for database in _WORKER_DATABASES
    ):
        print(f"Integratietests met {_WORKERS} werkers: {', '.join(_WORKER_DATABASES)}")
        return _WORKERS
    print(_FALLBACK)
    return 0


@cache
def _engine(url: str) -> Engine:
    """Eén engine per sessie: een nieuwe verbinding per test kost meer dan het leegmaken."""
    return create_engine(url, hide_parameters=True)


@cache
def _head() -> str | None:
    return ScriptDirectory.from_config(Config("alembic.ini")).get_current_head()


def _at_head(connection: Connection) -> bool:
    if connection.scalar(text("SELECT to_regclass('public.alembic_version')")) is None:
        return False
    current = connection.scalars(text("SELECT version_num FROM public.alembic_version")).all()
    return current == [_head()]


def reset_test_database(url: str, revision: str) -> None:
    """De toegewezen testdatabase leeg op `revision`: leegmaken als dat volstaat, anders opbouwen.

    Migreren leest `DATABASE_URL`; de fixture zet die op `url`. Vóór elk wissen moet de
    verbinding exact op de toegewezen database en als `aimm_test` staan.
    """
    expected = (assigned_database(), _TEST_USER)
    with _engine(url).begin() as connection:
        identity = tuple(connection.execute(text("SELECT current_database(), current_user")).one())
        if identity != expected:
            pytest.fail(
                f"Geen toegewezen testdatabase ({identity}, verwacht {expected}); "
                "er is niets gewist"
            )
        if revision == "head" and url not in _schema_changed and _at_head(connection):
            tables = connection.scalars(
                text(
                    "SELECT format('%I.%I', schemaname, tablename) FROM pg_tables "
                    "WHERE schemaname = ANY(:schemas) "
                    "AND (schemaname, tablename) <> ('analytics', 'beslisprofiel') ORDER BY 1"
                ),
                {"schemas": _SCHEMAS},
            ).all()
            connection.execute(text(f"TRUNCATE TABLE {', '.join(tables)} RESTART IDENTITY"))
            connection.execute(
                text("""
                UPDATE analytics.beslisprofiel SET q = DEFAULT, houdgrens = DEFAULT,
                    verliesbudget = DEFAULT, concentratiegrens = DEFAULT
                """)
            )
            return
        for schema in _SCHEMAS:
            connection.execute(text(f"DROP SCHEMA IF EXISTS {schema} CASCADE"))
        connection.execute(text("DROP TABLE IF EXISTS public.alembic_version"))
    command.upgrade(Config("alembic.ini"), revision)
    _schema_changed.discard(url)


@pytest.fixture
def test_database_url(
    monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> Iterator[str]:
    try:
        _refuse_outside_test_project()
    except pytest.UsageError as refused:
        pytest.exit(str(refused), returncode=pytest.ExitCode.USAGE_ERROR)
    base = os.environ.get("TEST_DATABASE_URL")
    if not base:
        pytest.fail("TEST_DATABASE_URL ontbreekt; een overgeslagen integratietest bewijst niets")
    url = database_url(base, assigned_database())
    monkeypatch.setenv("DATABASE_URL", url)  # migrations/env.py leest DATABASE_URL
    reset_test_database(url, getattr(request, "param", "head"))
    if request.node.get_closest_marker("schema_wijziging"):
        _schema_changed.add(url)  # vóór de test, zodat ook een falende test meetelt
    yield url
