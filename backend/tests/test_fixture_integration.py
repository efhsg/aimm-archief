"""De herstelstap laat geen gegevens of schemawijziging van een eerdere test staan."""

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
# Functie-eigenschappen en inschakelstatus van een trigger, zoals 0019 ze aanmaakt.
_CHANGES = [
    "ALTER FUNCTION securities.delete_security(uuid) SECURITY INVOKER RESET search_path",
    "ALTER TABLE securities.dossier_deletions DISABLE TRIGGER whole_dossier",
]
_MIGRATED = text(
    "SELECT p.prosecdef AND p.proconfig IS NOT NULL AND t.tgenabled = 'O' "
    "FROM pg_proc p, pg_trigger t "
    "WHERE p.oid = 'securities.delete_security(uuid)'::regprocedure "
    "AND t.tgname = 'whole_dossier' AND t.tgrelid = 'securities.dossier_deletions'::regclass"
)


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
            for change in _CHANGES:
                connection.execute(text(change))
            assert connection.scalar(_MIGRATED) is False

        # Gewijzigde structuur: opnieuw opgebouwd, met de eigenschappen uit de migratie.
        reset_test_database(test_database_url, "head")

        with engine.connect() as connection:
            assert connection.scalar(_MIGRATED) is True
            assert connection.scalar(text("SELECT count(*) FROM backup.jobs")) == 0
    finally:
        engine.dispose()
