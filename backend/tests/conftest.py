"""Veilig afgebakende PostgreSQL-testdatabase voor integratiecontroles."""

import os
from collections.abc import Iterator
from functools import cache

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Connection, Engine, create_engine, text

_TEST_IDENTITY = ("aimm_test", "aimm_test")  # (database, gebruiker)
_SCHEMAS = ["securities", "backup", "evidence", "equity_intelligence", "analytics"]

# Databases waarin sinds de laatste opbouw een test met de marker `schema_wijziging` liep.
_schema_changed: set[str] = set()


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers", "schema_wijziging: de test wijzigt schema of rechten (DDL of GRANT/REVOKE)"
    )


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
    """Een lege `aimm_test` op `revision`: leegmaken als dat volstaat, anders opbouwen.

    Migreren leest `DATABASE_URL`; de fixture zet die op `url`.
    """
    with _engine(url).begin() as connection:
        identity = tuple(connection.execute(text("SELECT current_database(), current_user")).one())
        if identity != _TEST_IDENTITY:
            pytest.fail(f"Geen testdatabase ({identity}); er is niets gewist")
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
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.fail("TEST_DATABASE_URL ontbreekt; een overgeslagen integratietest bewijst niets")
    monkeypatch.setenv("DATABASE_URL", url)  # migrations/env.py leest DATABASE_URL
    reset_test_database(url, getattr(request, "param", "head"))
    if request.node.get_closest_marker("schema_wijziging"):
        _schema_changed.add(url)  # vóór de test, zodat ook een falende test meetelt
    yield url
