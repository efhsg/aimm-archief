"""Atomiciteit van de seed tegen PostgreSQL, in de aparte testdatabase (laag 2).

Draai met `docker compose run --rm test` (zie README); TEST_DATABASE_URL wijst naar
aimm_test als aimm_test. De fixture controleert die identiteit vóór ze iets wist.
"""

import os
from collections.abc import Iterator
from dataclasses import replace

import pytest
from alembic import command
from alembic.config import Config
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings

pytestmark = pytest.mark.integration

_TEST_IDENTITY = ("aimm_test", "aimm_test")  # (database, gebruiker)


@pytest.fixture
def test_database_url(monkeypatch: pytest.MonkeyPatch) -> Iterator[SecretStr]:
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
            connection.execute(text("DROP TABLE IF EXISTS public.alembic_version"))
    finally:
        engine.dispose()
    monkeypatch.setenv("DATABASE_URL", url)  # migrations/env.py leest DATABASE_URL
    command.upgrade(Config("alembic.ini"), "head")
    # Pytest toont fixtureargumenten bij fouten; de URL bevat een wachtwoord.
    yield SecretStr(url)


_COUNTS = text(
    "SELECT (SELECT count(*) FROM securities.companies),"
    " (SELECT count(*) FROM securities.securities),"
    " (SELECT count(*) FROM securities.listings)"
)


def _counts(url: str) -> tuple[int, int, int]:
    """(ondernemingen, effecten, noteringen)."""
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            companies, securities, listings = connection.execute(_COUNTS).one()
    finally:
        engine.dispose()
    return companies, securities, listings


def test_failed_listing_leaves_no_partial_seed_identity(test_database_url: SecretStr) -> None:
    runtime = Runtime(Settings(database_url=test_database_url.get_secret_value()))
    # Een ander fictief effect bezet beurs en symbool van de demo. De demoseed voegt
    # onderneming en effect toe en faalt pas op de unieke sleutel van de notering.
    occupant = replace(
        use_cases.DEMO_SECURITY, seed_key="bezet", company_name="Bezet", name="Bezet"
    )
    try:
        with runtime.securities() as securities:
            securities.ensure_fictitious_security(occupant)
        assert _counts(test_database_url.get_secret_value()) == (1, 1, 1)

        with pytest.raises(IntegrityError, match="uq_listings_exchange_symbol"):
            use_cases.seed_demo_security(runtime.securities)

        with runtime.securities() as securities:
            names = [security.name for security in securities.list_securities()]
    finally:
        runtime.dispose()

    assert _counts(test_database_url.get_secret_value()) == (1, 1, 1)
    assert names == ["Bezet"]
