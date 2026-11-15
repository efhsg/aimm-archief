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
# Functie-eigenschappen en inschakelstatus van een trigger, zoals 0019 ze aanmaakt, en
# persistentie, kolomcollatie en kolompositie, zoals 0003 ze aanmaakt.
_CHANGES = [
    "ALTER FUNCTION securities.delete_security(uuid) SECURITY INVOKER RESET search_path",
    "ALTER TABLE securities.dossier_deletions DISABLE TRIGGER whole_dossier",
    'ALTER TABLE backup.jobs ALTER COLUMN message TYPE text COLLATE "C"',
    "ALTER TABLE backup.jobs SET UNLOGGED",
    "ALTER TABLE backup.jobs DROP COLUMN message, ADD COLUMN message text",
]
_MIGRATED = text(
    "SELECT p.prosecdef AND p.proconfig IS NOT NULL AND t.tgenabled = 'O' "
    "AND c.relpersistence = 'p' AND a.attcollation = 'default'::regcollation AND a.attnum = 5 "
    "FROM pg_proc p, pg_trigger t, pg_class c, pg_attribute a "
    "WHERE p.oid = 'securities.delete_security(uuid)'::regprocedure "
    "AND t.tgname = 'whole_dossier' AND t.tgrelid = 'securities.dossier_deletions'::regclass "
    "AND c.oid = 'backup.jobs'::regclass AND a.attrelid = c.oid AND a.attname = 'message'"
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

        # Elke wijziging afzonderlijk: opnieuw opgebouwd, met de eigenschappen uit de migratie.
        for change in _CHANGES:
            with engine.begin() as connection:
                connection.execute(text(change))
                assert connection.scalar(_MIGRATED) is False

            reset_test_database(test_database_url, "head")

            with engine.connect() as connection:
                assert connection.scalar(_MIGRATED) is True, change
                assert connection.scalar(text("SELECT count(*) FROM backup.jobs")) == 0
    finally:
        engine.dispose()
