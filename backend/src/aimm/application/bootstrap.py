"""Samenstelling: engine en sessies, concrete adapter en de transactiecontext."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from aimm.application.config import Settings
from aimm.backups.adapters.postgres import PostgresBackupsStore
from aimm.backups.api import Backups
from aimm.securities.adapters.postgres import PostgresSecuritiesStore
from aimm.securities.api import Securities
from aimm.securities.contracts import DuplicateIdentityError

# Begrensde wachttijd: een onbereikbare database geeft snel een fout in plaats van te hangen.
_CONNECT_TIMEOUT_SECONDS = 3
_READY_STATEMENT_TIMEOUT = "2s"


class Runtime:
    def __init__(self, settings: Settings, alembic_ini: Path = Path("alembic.ini")) -> None:
        connect_args = {"connect_timeout": _CONNECT_TIMEOUT_SECONDS}
        self._engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            hide_parameters=True,
            connect_args=connect_args,
        )
        # Readiness gebruikt steeds een nieuwe verbinding, zodat een hangende
        # poolverbinding de controle niet blokkeert.
        self._probe_engine = create_engine(
            settings.database_url,
            poolclass=NullPool,
            hide_parameters=True,
            connect_args=connect_args,
        )
        self._sessions = sessionmaker(self._engine, expire_on_commit=False)
        self._alembic_ini = alembic_ini

    @contextmanager
    def securities(self) -> Iterator[Securities]:
        """Eén sessie en één transactie: commit bij normaal einde, anders rollback."""
        try:
            with self._sessions.begin() as session:
                yield Securities(PostgresSecuritiesStore(session))
        except IntegrityError as error:
            # Vang ook een gelijktijdige create na de preflight af, ná rollback.
            constraint = getattr(getattr(error.orig, "diag", None), "constraint_name", None)
            messages = {
                "uq_securities_isin": "Er bestaat al een effect met deze ISIN",
                "uq_provider_identifiers_provider_code": "Leverancier en code zijn al gekoppeld",
                "uq_listings_exchange_symbol": "Beurs en ticker zijn al gekoppeld",
            }
            if constraint in messages:
                raise DuplicateIdentityError(messages[constraint]) from None
            raise

    @contextmanager
    def backups(self) -> Iterator[Backups]:
        """Eén sessie en één transactie, zoals `securities`."""
        with self._sessions.begin() as session:
            yield Backups(PostgresBackupsStore(session))

    def expected_migration_heads(self) -> set[str]:
        script = ScriptDirectory.from_config(Config(str(self._alembic_ini)))
        return set(script.get_heads())

    def database_ready(self, expected_heads: set[str]) -> bool:
        """De database is bereikbaar en staat op de verwachte migratieversie."""
        try:
            with self._probe_engine.connect() as connection:
                connection.execute(
                    text("SELECT set_config('statement_timeout', :timeout, true)"),
                    {"timeout": _READY_STATEMENT_TIMEOUT},
                )
                current_heads = set(MigrationContext.configure(connection).get_current_heads())
        except SQLAlchemyError:
            return False
        return current_heads == expected_heads

    def dispose(self) -> None:
        self._engine.dispose()
        self._probe_engine.dispose()
