"""Veilig afgebakende PostgreSQL-testdatabase voor integratiecontroles."""

import os
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

_TEST_IDENTITY = ("aimm_test", "aimm_test")  # (database, gebruiker)


@pytest.fixture
def test_database_url(
    monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> Iterator[str]:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.fail("TEST_DATABASE_URL ontbreekt; een overgeslagen integratietest bewijst niets")
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            identity = tuple(
                connection.execute(text("SELECT current_database(), current_user")).one()
            )
            if identity != _TEST_IDENTITY:
                pytest.fail(f"Geen testdatabase ({identity}); er is niets gewist")
            connection.execute(text("DROP SCHEMA IF EXISTS securities CASCADE"))
            connection.execute(text("DROP SCHEMA IF EXISTS backup CASCADE"))
            connection.execute(text("DROP SCHEMA IF EXISTS evidence CASCADE"))
            connection.execute(text("DROP SCHEMA IF EXISTS equity_intelligence CASCADE"))
            connection.execute(text("DROP TABLE IF EXISTS public.alembic_version"))
    finally:
        engine.dispose()
    monkeypatch.setenv("DATABASE_URL", url)  # migrations/env.py leest DATABASE_URL
    command.upgrade(Config("alembic.ini"), getattr(request, "param", "head"))
    yield url
