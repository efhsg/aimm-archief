"""Veilig afgebakende PostgreSQL-testdatabase voor integratiecontroles."""

import os
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Connection, create_engine, text

_TEST_IDENTITY = ("aimm_test", "aimm_test")  # (database, gebruiker)
_SCHEMAS = ["securities", "backup", "evidence", "equity_intelligence"]

# Structuur en rechten van de vier schema's: tabellen, kolommen, constraints, indexen,
# functies en triggers. Gelijk aan de vingerafdruk direct na migratie naar head, dan
# volstaat leegmaken.
_FINGERPRINT = text(
    """
    SELECT 'schema ' || n.nspname || ' ' || coalesce(n.nspacl::text, '')
      FROM pg_namespace n WHERE n.nspname = ANY(:schemas)
    UNION ALL
    SELECT 'default ' || d.defaclobjtype || ' ' || n.nspname || ' ' || d.defaclacl::text
      FROM pg_default_acl d JOIN pg_namespace n ON n.oid = d.defaclnamespace
     WHERE n.nspname = ANY(:schemas)
    UNION ALL
    SELECT 'relation ' || c.oid::regclass || ' ' || c.relkind || ' '
           || coalesce(c.relacl::text, '')
      FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
     WHERE n.nspname = ANY(:schemas)
    UNION ALL
    SELECT 'column ' || a.attrelid::regclass || ' ' || a.attname || ' '
           || format_type(a.atttypid, a.atttypmod) || ' ' || a.attnotnull || ' '
           || a.attidentity || a.attgenerated || ' '
           || coalesce(pg_get_expr(d.adbin, d.adrelid), '') || ' '
           || coalesce(a.attacl::text, '')
      FROM pg_attribute a
      JOIN pg_class c ON c.oid = a.attrelid
      JOIN pg_namespace n ON n.oid = c.relnamespace
      LEFT JOIN pg_attrdef d ON d.adrelid = a.attrelid AND d.adnum = a.attnum
     WHERE n.nspname = ANY(:schemas) AND a.attnum > 0 AND NOT a.attisdropped
    UNION ALL
    SELECT 'constraint ' || c.conrelid::regclass || ' ' || c.conname || ' '
           || pg_get_constraintdef(c.oid)
      FROM pg_constraint c JOIN pg_namespace n ON n.oid = c.connamespace
     WHERE n.nspname = ANY(:schemas)
    UNION ALL
    SELECT 'index ' || pg_get_indexdef(i.indexrelid)
      FROM pg_index i
      JOIN pg_class c ON c.oid = i.indexrelid
      JOIN pg_namespace n ON n.oid = c.relnamespace
     WHERE n.nspname = ANY(:schemas)
    UNION ALL
    SELECT 'function ' || p.oid::regprocedure || ' ' || p.prokind || ' '
           || p.prosrc || ' ' || coalesce(p.proacl::text, '')
      FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
     WHERE n.nspname = ANY(:schemas)
    UNION ALL
    SELECT 'trigger ' || pg_get_triggerdef(t.oid)
      FROM pg_trigger t
      JOIN pg_class c ON c.oid = t.tgrelid
      JOIN pg_namespace n ON n.oid = c.relnamespace
     WHERE n.nspname = ANY(:schemas) AND NOT t.tgisinternal
    ORDER BY 1
    """
)
_head_fingerprint: list[list[str]] = []  # leeg tot de eerste migratie naar head


def _fingerprint(connection: Connection) -> list[str]:
    return list(connection.scalars(_FINGERPRINT, {"schemas": _SCHEMAS}))


def _at_head(connection: Connection, config: Config) -> bool:
    if connection.scalar(text("SELECT to_regclass('public.alembic_version')")) is None:
        return False
    current = connection.scalars(text("SELECT version_num FROM public.alembic_version")).all()
    return current == [ScriptDirectory.from_config(config).get_current_head()]


def reset_test_database(url: str, revision: str) -> None:
    """Een lege `aimm_test` op `revision`: leegmaken als dat volstaat, anders opbouwen.

    Migreren leest `DATABASE_URL`; de fixture zet die op `url`.
    """
    config = Config("alembic.ini")
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            identity = tuple(
                connection.execute(text("SELECT current_database(), current_user")).one()
            )
            if identity != _TEST_IDENTITY:
                pytest.fail(f"Geen testdatabase ({identity}); er is niets gewist")
            if (
                revision == "head"
                and _at_head(connection, config)
                and [_fingerprint(connection)] == _head_fingerprint
            ):
                tables = connection.scalars(
                    text(
                        "SELECT format('%I.%I', schemaname, tablename) FROM pg_tables "
                        "WHERE schemaname = ANY(:schemas) ORDER BY 1"
                    ),
                    {"schemas": _SCHEMAS},
                ).all()
                connection.execute(text(f"TRUNCATE TABLE {', '.join(tables)} RESTART IDENTITY"))
                return
            for schema in _SCHEMAS:
                connection.execute(text(f"DROP SCHEMA IF EXISTS {schema} CASCADE"))
            connection.execute(text("DROP TABLE IF EXISTS public.alembic_version"))
        command.upgrade(config, revision)
        if revision == "head":
            with engine.connect() as connection:
                _head_fingerprint[:] = [_fingerprint(connection)]
    finally:
        engine.dispose()


@pytest.fixture
def test_database_url(
    monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> Iterator[str]:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.fail("TEST_DATABASE_URL ontbreekt; een overgeslagen integratietest bewijst niets")
    monkeypatch.setenv("DATABASE_URL", url)  # migrations/env.py leest DATABASE_URL
    reset_test_database(url, getattr(request, "param", "head"))
    yield url
