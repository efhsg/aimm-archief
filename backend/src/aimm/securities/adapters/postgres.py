"""PostgreSQL-opslag voor Securities: mappings, queries en omzetting naar contracten.

De adapter commit nooit; de transactie hoort bij de applicatiesamenstelling.
Er zijn bewust geen ORM-relaties, zodat een consument geen lazy loading kan activeren.
"""

from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    MetaData,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    select,
    text,
    update,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from aimm.securities.contracts import (
    DUPLICATE_ISIN_MESSAGE,
    DUPLICATE_LISTING_MESSAGE,
    DUPLICATE_PROVIDER_IDENTIFIER_MESSAGE,
    DuplicateIdentityError,
    Listing,
    ListingInput,
    ProviderIdentifier,
    ProviderIdentifierInput,
    Security,
)

SCHEMA = "securities"


def identity_conflict(error: IntegrityError) -> DuplicateIdentityError | None:
    """Herken opslagconflicten; de aanroeper vertaalt ze pas na rollback."""
    constraint = getattr(getattr(error.orig, "diag", None), "constraint_name", None)
    if not isinstance(constraint, str):
        return None
    messages = {
        "uq_securities_isin": DUPLICATE_ISIN_MESSAGE,
        "uq_provider_identifiers_provider_code": DUPLICATE_PROVIDER_IDENTIFIER_MESSAGE,
        "uq_listings_exchange_symbol": DUPLICATE_LISTING_MESSAGE,
    }
    message = messages.get(constraint)
    return None if message is None else DuplicateIdentityError(message)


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
    isin: Mapped[str | None] = mapped_column(String(12), unique=True)
    share_class: Mapped[str | None] = mapped_column(Text)
    without_esef_on: Mapped[date | None]


class ListingRecord(Base):
    """Een effect kan meerdere zelfstandig geïdentificeerde noteringen hebben."""

    __tablename__ = "listings"
    __table_args__ = (UniqueConstraint("exchange", "symbol"),)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    security_id: Mapped[UUID] = mapped_column(ForeignKey(SecurityRecord.id), index=True)
    exchange: Mapped[str] = mapped_column(Text)
    symbol: Mapped[str] = mapped_column(Text)
    currency: Mapped[str] = mapped_column(String(3))

    quote_unit: Mapped[Decimal] = mapped_column(Numeric, default=Decimal(1))


class ProviderIdentifierRecord(Base):
    __tablename__ = "provider_identifiers"
    __table_args__ = (
        Index(
            "uq_provider_identifiers_provider_code",
            "provider",
            "code",
            unique=True,
            postgresql_where=text("provider <> 'esef'"),
        ),
        CheckConstraint("valid_until IS NULL OR valid_until >= valid_from", name="validity"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    listing_id: Mapped[UUID] = mapped_column(ForeignKey(ListingRecord.id), index=True)
    provider: Mapped[str] = mapped_column(Text)
    code: Mapped[str] = mapped_column(Text)
    valid_from: Mapped[date]
    valid_until: Mapped[date | None]
    legal_name: Mapped[str | None] = mapped_column(Text)


class PostgresSecuritiesStore:
    def __init__(self, session: Session) -> None:
        self._session = session

    def _to_contract(self, record: SecurityRecord, company: CompanyRecord) -> Security:
        listings: list[Listing] = []
        for listing in self._session.scalars(
            select(ListingRecord)
            .where(ListingRecord.security_id == record.id)
            .order_by(ListingRecord.id)
        ):
            identifiers = tuple(
                ProviderIdentifier(
                    id=i.id,
                    provider=i.provider,
                    code=i.code,
                    valid_from=i.valid_from,
                    valid_until=i.valid_until,
                    legal_name=i.legal_name,
                )
                for i in self._session.scalars(
                    select(ProviderIdentifierRecord)
                    .where(ProviderIdentifierRecord.listing_id == listing.id)
                    .order_by(ProviderIdentifierRecord.id)
                )
            )
            listings.append(
                Listing(
                    id=listing.id,
                    exchange=listing.exchange,
                    symbol=listing.symbol,
                    currency=listing.currency,
                    quote_unit=listing.quote_unit,
                    provider_identifiers=identifiers,
                )
            )
        first = listings[0]
        return Security(
            id=record.id,
            name=record.name,
            symbol=first.symbol,
            exchange=first.exchange,
            currency=first.currency,
            is_fictitious=record.is_fictitious,
            company_id=company.id,
            company_name=company.name,
            isin=record.isin,
            share_class=record.share_class,
            listings=tuple(listings),
            without_esef_on=record.without_esef_on,
        )

    def list_securities(self) -> list[Security]:
        rows = self._session.execute(
            select(SecurityRecord, CompanyRecord).join(CompanyRecord).order_by(SecurityRecord.id)
        )
        return [self._to_contract(record, company) for record, company in rows]

    def get_security(self, security_id: UUID) -> Security | None:
        row = self._session.execute(
            select(SecurityRecord, CompanyRecord)
            .join(CompanyRecord)
            .where(SecurityRecord.id == security_id)
        ).one_or_none()
        return None if row is None else self._to_contract(*row)

    def find_security_by_seed_key(self, seed_key: str) -> Security | None:
        row = self._session.execute(
            select(SecurityRecord, CompanyRecord)
            .join(CompanyRecord)
            .where(CompanyRecord.seed_key == seed_key)
        ).one_or_none()
        return None if row is None else self._to_contract(*row)

    def identity_exists(self, isin: str) -> bool:
        return (
            self._session.scalar(select(SecurityRecord.id).where(SecurityRecord.isin == isin))
            is not None
        )

    def listing_exists(self, exchange: str, symbol: str) -> bool:
        return (
            self._session.scalar(
                select(ListingRecord.id).where(
                    ListingRecord.exchange == exchange, ListingRecord.symbol == symbol
                )
            )
            is not None
        )

    def provider_identifier_exists(self, provider: str, code: str) -> bool:
        return (
            self._session.scalar(
                select(ProviderIdentifierRecord.id).where(
                    ProviderIdentifierRecord.provider == provider,
                    ProviderIdentifierRecord.code == code,
                )
            )
            is not None
        )

    def lock_security(self, security_id: UUID) -> bool:
        return (
            self._session.scalar(
                select(SecurityRecord.id).where(SecurityRecord.id == security_id).with_for_update()
            )
            is not None
        )

    def lock_esef_identifier(self, code: str) -> None:
        self._session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:scope, 0))"),
            {"scope": f"securities:esef:{code}"},
        )

    def company_has_other_security(self, company_id: UUID, security_id: UUID) -> bool:
        return (
            self._session.scalar(
                select(SecurityRecord.id).where(
                    SecurityRecord.company_id == company_id, SecurityRecord.id != security_id
                )
            )
            is not None
        )

    def delete_security(self, security_id: UUID) -> bool:
        # Via de databasefunctie uit migratie 0019: aimm_app heeft geen DELETE-recht hier.
        deleted = self._session.execute(
            text("SELECT securities.delete_security(:id)"), {"id": security_id}
        ).scalar_one()
        # Ingelezen objecten van het effect bestaan niet meer.
        self._session.expire_all()
        return bool(deleted)

    def add_provider_identifier(
        self, identifier_id: UUID, listing_id: UUID, identifier: ProviderIdentifierInput
    ) -> None:
        self._session.add(
            ProviderIdentifierRecord(
                id=identifier_id,
                listing_id=listing_id,
                provider=identifier.provider,
                code=identifier.code,
                valid_from=identifier.valid_from,
                valid_until=identifier.valid_until,
                legal_name=identifier.legal_name,
            )
        )
        self._session.flush()

    def set_without_esef(self, security_id: UUID, today: date) -> None:
        self._session.execute(
            update(SecurityRecord)
            .where(SecurityRecord.id == security_id)
            .values(without_esef_on=today)
        )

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

    def add_security(  # noqa: PLR0913 — de effectvelden blijven expliciet aan de opslaggrens
        self,
        security_id: UUID,
        company_id: UUID,
        name: str,
        *,
        is_fictitious: bool,
        isin: str | None = None,
        share_class: str | None = None,
    ) -> None:
        self._session.add(
            SecurityRecord(
                id=security_id,
                company_id=company_id,
                name=name,
                is_fictitious=is_fictitious,
                isin=isin,
                share_class=share_class,
            )
        )
        self._session.flush()

    def add_listing(self, listing_id: UUID, security_id: UUID, listing: ListingInput) -> None:
        self._session.add(
            ListingRecord(
                id=listing_id,
                security_id=security_id,
                exchange=listing.exchange,
                symbol=listing.symbol,
                currency=listing.currency,
                quote_unit=listing.quote_unit,
            )
        )
        self._session.flush()
