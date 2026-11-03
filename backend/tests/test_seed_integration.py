"""Atomiciteit van de seed tegen PostgreSQL, in de aparte testdatabase (laag 2).

Draai met `docker compose run --rm test` (zie README); TEST_DATABASE_URL wijst naar
aimm_test als aimm_test. De fixture controleert die identiteit vóór ze iets wist.
"""

from dataclasses import replace

import pytest
from sqlalchemy import create_engine, text

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.securities.contracts import DUPLICATE_LISTING_MESSAGE, DuplicateIdentityError

pytestmark = pytest.mark.integration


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


def test_failed_listing_leaves_no_partial_seed_identity(test_database_url: str) -> None:
    runtime = Runtime(Settings(database_url=test_database_url))
    # Een ander fictief effect bezet beurs en symbool van de demo. De demoseed voegt
    # onderneming en effect toe en faalt pas op de unieke sleutel van de notering.
    occupant = replace(
        use_cases.DEMO_SECURITY, seed_key="bezet", company_name="Bezet", name="Bezet"
    )
    try:
        with runtime.securities() as securities:
            securities.ensure_fictitious_security(occupant)
        assert _counts(test_database_url) == (1, 1, 1)

        with pytest.raises(DuplicateIdentityError) as conflict:
            use_cases.seed_demo_security(runtime.securities)
        assert str(conflict.value) == DUPLICATE_LISTING_MESSAGE

        with runtime.securities() as securities:
            names = [security.name for security in securities.list_securities()]
    finally:
        runtime.dispose()

    assert _counts(test_database_url) == (1, 1, 1)
    assert names == ["Bezet"]
