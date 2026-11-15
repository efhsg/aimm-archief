"""De herstelstap laat geen gegevens van een eerdere test staan en behoudt de rechten."""

import pytest
from conftest import reset_test_database
from sqlalchemy import create_engine, text

pytestmark = pytest.mark.integration

_STATE = text(
    "SELECT c.oid, c.relacl::text, "
    "array_agg(a.attacl::text ORDER BY a.attnum) FILTER (WHERE a.attacl IS NOT NULL) "
    "FROM pg_class c JOIN pg_attribute a ON a.attrelid = c.oid "
    "WHERE c.oid = 'backup.jobs'::regclass GROUP BY c.oid, c.relacl"
)
_INSERT = text("INSERT INTO backup.jobs (kind) VALUES ('manual') RETURNING id")


def test_reset_at_head_empties_tables_and_keeps_grants(test_database_url: str) -> None:
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            before = tuple(connection.execute(_STATE).one())
            first_id = connection.scalar(_INSERT)
        assert before[1] is not None and "aimm_app" in before[1]

        reset_test_database(test_database_url, "head")

        with engine.begin() as connection:
            # Dezelfde oid: leeggemaakt, niet opnieuw opgebouwd.
            assert tuple(connection.execute(_STATE).one()) == before
            assert connection.scalar(text("SELECT count(*) FROM backup.jobs")) == 0
            assert connection.scalar(_INSERT) == first_id
    finally:
        engine.dispose()
