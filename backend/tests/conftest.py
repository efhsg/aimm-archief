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
_SCHEMAS = ["securities", "backup", "evidence", "equity_intelligence"]

# Structuur en rechten van de vier schema's: tabellen (met persistentie, toegangsmethode,
# tablespace en overerving), reeksen, kolommen (met positie, collatie en opslag), constraints,
# indexen, policies, functies (met eigenschappen) en triggers (met inschakelstatus), met eigenaars.
# Gelijk aan de vingerafdruk direct na migratie naar head, dan volstaat leegmaken.
_FINGERPRINT = text(
    """
    SELECT concat_ws(' ', 'schema', n.nspname, n.nspacl)
      FROM pg_namespace n WHERE n.nspname = ANY(:schemas)
    UNION ALL
    SELECT concat_ws(' ', 'default', d.defaclobjtype, n.nspname, d.defaclacl)
      FROM pg_default_acl d JOIN pg_namespace n ON n.oid = d.defaclnamespace
     WHERE n.nspname = ANY(:schemas)
    UNION ALL
    SELECT concat_ws(
               ' ', 'relation', c.oid::regclass, c.relkind, pg_get_userbyid(c.relowner),
               c.relpersistence, c.relam, c.reltablespace, c.reloftype::regtype,
               c.relreplident, c.relrowsecurity, c.relforcerowsecurity, c.reloptions, c.relacl
           )
      FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
     WHERE n.nspname = ANY(:schemas)
    UNION ALL
    SELECT concat_ws(
               ' ', 'sequence', s.seqrelid::regclass, s.seqtypid::regtype, s.seqstart,
               s.seqincrement, s.seqmin, s.seqmax, s.seqcache, s.seqcycle
           )
      FROM pg_sequence s
      JOIN pg_class c ON c.oid = s.seqrelid
      JOIN pg_namespace n ON n.oid = c.relnamespace
     WHERE n.nspname = ANY(:schemas)
    UNION ALL
    SELECT concat_ws(
               ' ', 'policy', p.polrelid::regclass, p.polname, p.polcmd, p.polpermissive,
               p.polroles::regrole[], pg_get_expr(p.polqual, p.polrelid),
               pg_get_expr(p.polwithcheck, p.polrelid)
           )
      FROM pg_policy p
      JOIN pg_class c ON c.oid = p.polrelid
      JOIN pg_namespace n ON n.oid = c.relnamespace
     WHERE n.nspname = ANY(:schemas)
    UNION ALL
    SELECT concat_ws(
               ' ', 'column', a.attrelid::regclass, a.attnum, a.attname,
               format_type(a.atttypid, a.atttypmod), a.attcollation::regcollation,
               a.attnotnull, a.attidentity, a.attgenerated, pg_get_expr(d.adbin, d.adrelid),
               a.attstorage, a.attcompression, a.attstattarget, a.attoptions, a.attacl
           )
      FROM pg_attribute a
      JOIN pg_class c ON c.oid = a.attrelid
      JOIN pg_namespace n ON n.oid = c.relnamespace
      LEFT JOIN pg_attrdef d ON d.adrelid = a.attrelid AND d.adnum = a.attnum
     WHERE n.nspname = ANY(:schemas) AND a.attnum > 0 AND NOT a.attisdropped
    UNION ALL
    SELECT concat_ws(
               ' ', 'constraint', c.conrelid::regclass, c.conname, pg_get_constraintdef(c.oid)
           )
      FROM pg_constraint c JOIN pg_namespace n ON n.oid = c.connamespace
     WHERE n.nspname = ANY(:schemas)
    UNION ALL
    SELECT concat_ws(' ', 'inherits', i.inhrelid::regclass, i.inhparent::regclass, i.inhseqno)
      FROM pg_inherits i
      JOIN pg_class c ON c.oid = i.inhrelid
      JOIN pg_namespace n ON n.oid = c.relnamespace
     WHERE n.nspname = ANY(:schemas)
    UNION ALL
    SELECT concat_ws(
               ' ', 'index', pg_get_indexdef(i.indexrelid), i.indisclustered, i.indisreplident
           )
      FROM pg_index i
      JOIN pg_class c ON c.oid = i.indexrelid
      JOIN pg_namespace n ON n.oid = c.relnamespace
     WHERE n.nspname = ANY(:schemas)
    UNION ALL
    -- pg_get_functiondef: ook SECURITY DEFINER, SET search_path, volatiliteit en taal.
    SELECT concat_ws(
               ' ', 'function', p.oid::regprocedure, p.prokind, pg_get_userbyid(p.proowner),
               CASE WHEN p.prokind = 'a' THEN p.prosrc ELSE pg_get_functiondef(p.oid) END,
               p.proacl
           )
      FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
     WHERE n.nspname = ANY(:schemas)
    UNION ALL
    SELECT concat_ws(' ', 'trigger', pg_get_triggerdef(t.oid), t.tgenabled)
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
    engine = _engine(url)
    with engine.begin() as connection:
        identity = tuple(connection.execute(text("SELECT current_database(), current_user")).one())
        if identity != _TEST_IDENTITY:
            pytest.fail(f"Geen testdatabase ({identity}); er is niets gewist")
        if (
            revision == "head"
            and _at_head(connection)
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
    command.upgrade(Config("alembic.ini"), revision)
    if revision == "head":
        with engine.connect() as connection:
            _head_fingerprint[:] = [_fingerprint(connection)]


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
