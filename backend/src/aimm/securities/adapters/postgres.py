"""PostgreSQL-opslag voor Securities: mappings, queries en omzetting naar contracten.

De adapter commit nooit; de transactie hoort bij de applicatiesamenstelling.
Er zijn bewust geen ORM-relaties, zodat een consument geen lazy loading kan activeren.
"""

from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    MetaData,
    Row,
    Select,
    String,
    Text,
    UniqueConstraint,
    select,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from aimm.securities.contracts import Security

SCHEMA = "securities"


class Base(DeclarativeBase):
    metadata = MetaData(
        schema=SCHEMA,
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        },
    )


class CompanyRecord(Base):
    __tablename__ = "companies"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    seed_key: Mapped[str | None] = mapped_column(Text, unique=True)


class SecurityRecord(Base):
    __tablename__ = "securities"
    __table_args__ = (CheckConstraint("char_length(name) BETWEEN 1 AND 200", name="name_length"),)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    company_id: Mapped[UUID] = mapped_column(ForeignKey(CompanyRecord.id), index=True)
    name: Mapped[str] = mapped_column(Text)
    is_fictitious: Mapped[bool]


class ListingRecord(Base):
    """Notering van een effect; in fase 1 precies één per effect."""

    __tablename__ = "listings"
    __table_args__ = (UniqueConstraint("exchange", "symbol"),)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    security_id: Mapped[UUID] = mapped_column(ForeignKey(SecurityRecord.id), unique=True)
    exchange: Mapped[str] = mapped_column(Text)
    symbol: Mapped[str] = mapped_column(Text)
    currency: Mapped[str] = mapped_column(String(3))


type _SecurityRow = Row[UUID, str, str, str, str, bool]


def _select_securities() -> Select[UUID, str, str, str, str, bool]:
    return select(
        SecurityRecord.id,
        SecurityRecord.name,
        ListingRecord.symbol,
        ListingRecord.exchange,
        ListingRecord.currency,
        SecurityRecord.is_fictitious,
    ).join(ListingRecord, ListingRecord.security_id == SecurityRecord.id)


def _to_contract(row: _SecurityRow) -> Security:
    security_id, name, symbol, exchange, currency, is_fictitious = row.tuple()
    return Security(
        id=security_id,
        name=name,
        symbol=symbol,
        exchange=exchange,
        currency=currency,
        is_fictitious=is_fictitious,
    )


class PostgresSecuritiesStore:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_securities(self) -> list[Security]:
        rows = self._session.execute(_select_securities().order_by(SecurityRecord.id))
        return [_to_contract(row) for row in rows]

    def get_security(self, security_id: UUID) -> Security | None:
        query = _select_securities().where(SecurityRecord.id == security_id)
        row = self._session.execute(query).one_or_none()
        return None if row is None else _to_contract(row)

    def find_security_by_seed_key(self, seed_key: str) -> Security | None:
        query = (
            _select_securities()
            .join(CompanyRecord, CompanyRecord.id == SecurityRecord.company_id)
            .where(CompanyRecord.seed_key == seed_key)
        )
        row = self._session.execute(query).one_or_none()
        return None if row is None else _to_contract(row)

    def rename_security(self, security_id: UUID, name: str) -> bool:
        record = self._session.get(SecurityRecord, security_id)
        if record is None:
            return False
        record.name = name
        self._session.flush()
        return True

    def add_company(self, company_id: UUID, name: str, seed_key: str | None) -> None:
        self._session.add(CompanyRecord(id=company_id, name=name, seed_key=seed_key))
        self._session.flush()

    def add_security(
        self, security_id: UUID, company_id: UUID, name: str, *, is_fictitious: bool
    ) -> None:
        self._session.add(
            SecurityRecord(
                id=security_id, company_id=company_id, name=name, is_fictitious=is_fictitious
            )
        )
        self._session.flush()

    def add_listing(
        self, listing_id: UUID, security_id: UUID, exchange: str, symbol: str, currency: str
    ) -> None:
        self._session.add(
            ListingRecord(
                id=listing_id,
                security_id=security_id,
                exchange=exchange,
                symbol=symbol,
                currency=currency,
            )
        )
        self._session.flush()
