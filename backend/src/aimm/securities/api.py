"""Publieke Securities-operaties.

De opslag wordt geïnjecteerd via het interne protocol `_SecuritiesStore`; consumenten
importeren alleen `Securities` en de contracten.
"""

import re
from dataclasses import replace
from datetime import date
from decimal import Decimal
from typing import Protocol
from unicodedata import category
from uuid import UUID, uuid4

from iso4217 import Currency

from aimm.securities.contracts import (
    DUPLICATE_ISIN_MESSAGE,
    DUPLICATE_LISTING_MESSAGE,
    DUPLICATE_PROVIDER_IDENTIFIER_MESSAGE,
    LISTING_HAS_PROVIDER_MESSAGE,
    OVERLAPPING_PROVIDER_IN_REQUEST_MESSAGE,
    REPORTING_IDENTITY_EXISTS_MESSAGE,
    SECURITY_HAS_PROVIDER_MESSAGE,
    SECURITY_NAME_MAX_LENGTH,
    SHARE_CLASSES,
    CompanyHasOtherSecurityError,
    CreateSecurity,
    DuplicateIdentityError,
    FictitiousSecuritySeed,
    InvalidIdentityError,
    InvalidSecurityNameError,
    ListingInput,
    ListingNotFoundError,
    ProviderIdentifier,
    ProviderIdentifierInput,
    Security,
    SecurityNotFoundError,
)

_EEA = {
    "AT",
    "BE",
    "BG",
    "HR",
    "CY",
    "CZ",
    "DK",
    "EE",
    "FI",
    "FR",
    "DE",
    "GR",
    "HU",
    "IE",
    "IT",
    "LV",
    "LT",
    "LU",
    "MT",
    "NL",
    "PL",
    "PT",
    "RO",
    "SK",
    "SI",
    "ES",
    "SE",
    "IS",
    "LI",
    "NO",
}


class _SecuritiesStore(Protocol):
    def list_securities(self) -> list[Security]: ...

    def get_security(self, security_id: UUID) -> Security | None: ...

    def find_security_by_seed_key(self, seed_key: str) -> Security | None: ...

    def rename_security(self, security_id: UUID, name: str) -> bool:
        """Zet de naam; False als het effect niet bestaat."""
        ...

    def identity_exists(self, isin: str) -> bool: ...

    def listing_exists(self, exchange: str, symbol: str) -> bool: ...

    def provider_identifier_exists(self, provider: str, code: str) -> bool: ...

    def lock_esef_identifier(self, code: str) -> None: ...

    def lock_security(self, security_id: UUID) -> bool:
        """Vergrendel het effect tot het einde van de transactie; False als het niet bestaat."""
        ...

    def add_provider_identifier(
        self, identifier_id: UUID, listing_id: UUID, identifier: ProviderIdentifierInput
    ) -> None: ...

    def company_has_other_security(self, company_id: UUID, security_id: UUID) -> bool: ...

    def set_without_esef(self, security_id: UUID, today: date) -> None: ...

    def delete_security(self, security_id: UUID) -> bool:
        """Wis identifiers, noteringen, het effect en zijn onderneming; False als het effect
        niet bestaat."""
        ...

    def add_company(self, company_id: UUID, name: str, seed_key: str | None) -> None: ...

    def add_security(  # noqa: PLR0913 — de effectvelden blijven expliciet aan de opslaggrens
        self,
        security_id: UUID,
        company_id: UUID,
        name: str,
        *,
        is_fictitious: bool,
        isin: str | None = None,
        share_class: str | None = None,
    ) -> None: ...

    def add_listing(self, listing_id: UUID, security_id: UUID, listing: ListingInput) -> None: ...


class Securities:
    def __init__(self, store: _SecuritiesStore) -> None:
        self._store = store

    def list_securities(self) -> list[Security]:
        """Alle effecten, gesorteerd op `id`."""
        return self._store.list_securities()

    def get_security(self, security_id: UUID) -> Security:
        security = self._store.get_security(security_id)
        if security is None:
            raise SecurityNotFoundError(security_id)
        return security

    @staticmethod
    def esef_applicable(isin: str | None) -> bool:
        return isin is None or isin[:2] in _EEA

    @staticmethod
    def require_no_reporting_identity(security: Security, provider: str) -> None:
        if any(
            identifier.provider == provider
            for listing in security.listings
            for identifier in listing.provider_identifiers
        ):
            raise DuplicateIdentityError(REPORTING_IDENTITY_EXISTS_MESSAGE)

    def lock_without_reporting_identity(self, security_id: UUID, provider: str) -> Security:
        if not self._store.lock_security(security_id):
            raise SecurityNotFoundError(security_id)
        security = self.get_security(security_id)
        self.require_no_reporting_identity(security, provider)
        return security

    def mark_without_esef(self, security_id: UUID, provider: str, today: date) -> Security:
        security = self.lock_without_reporting_identity(security_id, provider)
        if security.without_esef_on is not None:
            return security
        self._store.set_without_esef(security_id, today)
        return self.get_security(security_id)

    def rename_security(self, security_id: UUID, name: str) -> Security:
        """Wijzig de weergavenaam; witruimte aan begin en eind telt niet mee.

        Een ongeldige naam schrijft niets. Bevestiging hoort bij de transactie van de
        aanroeper; het resultaat is het effect zoals het na de wijziging is opgeslagen.
        """
        trimmed = name.strip()
        if not 1 <= len(trimmed) <= SECURITY_NAME_MAX_LENGTH:
            raise InvalidSecurityNameError(
                f"De naam moet 1 tot en met {SECURITY_NAME_MAX_LENGTH} tekens zijn"
            )
        if not self._store.rename_security(security_id, trimmed):
            raise SecurityNotFoundError(security_id)
        return self.get_security(security_id)

    def create_security(self, request: CreateSecurity) -> Security:
        """Valideer alles vóór de eerste write; onderneming/effect/noteringen zijn atomair."""
        request = _validate_identity(request)
        identifiers = [i for listing in request.listings for i in listing.provider_identifiers]
        for index, identifier in enumerate(identifiers):
            if any(_overlaps(identifier, other) for other in identifiers[index + 1 :]):
                raise DuplicateIdentityError(OVERLAPPING_PROVIDER_IN_REQUEST_MESSAGE)
        if self._store.identity_exists(request.isin):
            raise DuplicateIdentityError(DUPLICATE_ISIN_MESSAGE)
        # Aanmaken houdt de wereldwijde duplicaatcontrole voor meegeleverde identifiers.
        # Het ESEF-slot ordent het aanmaken ten opzichte van andere koppelingen van dezelfde LEI.
        esef_codes = [item.code for item in identifiers if item.provider == "esef"]
        if len(set(esef_codes)) != len(esef_codes):
            raise DuplicateIdentityError(DUPLICATE_PROVIDER_IDENTIFIER_MESSAGE)
        for code in sorted(esef_codes):
            self._store.lock_esef_identifier(code)
        for listing in request.listings:
            if self._store.listing_exists(listing.exchange, listing.symbol):
                raise DuplicateIdentityError(DUPLICATE_LISTING_MESSAGE)
            for identifier in listing.provider_identifiers:
                if self._store.provider_identifier_exists(identifier.provider, identifier.code):
                    raise DuplicateIdentityError(DUPLICATE_PROVIDER_IDENTIFIER_MESSAGE)
        company_id, security_id = uuid4(), uuid4()
        self._store.add_company(company_id, request.company_name, None)
        self._store.add_security(
            security_id,
            company_id,
            request.name,
            is_fictitious=False,
            isin=request.isin,
            share_class=request.share_class,
        )
        for listing in request.listings:
            listing_id = uuid4()
            self._store.add_listing(
                listing_id,
                security_id,
                listing,
            )
            for identifier in listing.provider_identifiers:
                self._store.add_provider_identifier(uuid4(), listing_id, identifier)
        return self.get_security(security_id)

    def add_provider_identifier(
        self, security_id: UUID, listing_id: UUID, identifier: ProviderIdentifierInput
    ) -> Security:
        """Voeg een leveranciersidentifier toe aan een bestaande notering.

        ESEF-codes mogen bij verschillende effecten horen. Een effect heeft per leverancier
        nooit twee identifiers met overlappende geldigheid, ook niet op verschillende
        noteringen. Dezelfde, al geldige code op dezelfde notering voegt niets toe; een andere
        code op die notering, of een overlappende identifier op een andere notering, geeft
        DuplicateIdentityError. Een gelijke code die op `valid_from` nog niet geldig is, geeft
        ook DuplicateIdentityError. De vergrendeling van het effect laat een gelijktijdige
        toevoeging op elke notering ervan wachten tot deze
        transactie klaar is. Effect, onderneming en andere noteringen blijven ongewijzigd.
        """
        identifier = _validate_identifier(identifier)
        if not self._store.lock_security(security_id):
            raise SecurityNotFoundError(security_id)
        security = self.get_security(security_id)
        if all(listing.id != listing_id for listing in security.listings):
            raise ListingNotFoundError
        conflicts = [
            (listing.id, existing)
            for listing in security.listings
            for existing in listing.provider_identifiers
            if _overlaps(existing, identifier)
        ]
        for on_listing, existing in conflicts:
            if (
                on_listing == listing_id
                and existing.code == identifier.code
                and existing.valid_from <= identifier.valid_from
            ):
                return security
        for on_listing, existing in conflicts:
            if on_listing != listing_id:
                raise DuplicateIdentityError(SECURITY_HAS_PROVIDER_MESSAGE)
            if existing.code != identifier.code:
                raise DuplicateIdentityError(LISTING_HAS_PROVIDER_MESSAGE)
            raise DuplicateIdentityError(DUPLICATE_PROVIDER_IDENTIFIER_MESSAGE)
        if identifier.provider == "esef":
            self._store.lock_esef_identifier(identifier.code)
            duplicate = any(
                existing.provider == identifier.provider and existing.code == identifier.code
                for listing in security.listings
                for existing in listing.provider_identifiers
            )
        else:
            duplicate = self._store.provider_identifier_exists(identifier.provider, identifier.code)
        if duplicate:
            raise DuplicateIdentityError(DUPLICATE_PROVIDER_IDENTIFIER_MESSAGE)
        self._store.add_provider_identifier(uuid4(), listing_id, identifier)
        return self.get_security(security_id)

    def delete_security(self, security_id: UUID) -> None:
        """Verwijder het effect met noteringen, identifiers en zijn onderneming, in de
        transactie van de aanroeper.

        De app maakt per effect één onderneming. Heeft de onderneming toch een ander effect,
        dan volgt CompanyHasOtherSecurityError en wist deze operatie niets; een onbekend effect
        geeft SecurityNotFoundError. Het effect blijft tot het einde van de transactie
        vergrendeld, zodat een gelijktijdige toevoeging van een identifier wacht.
        """
        if not self._store.lock_security(security_id):
            raise SecurityNotFoundError(security_id)
        security = self.get_security(security_id)
        if self._store.company_has_other_security(security.company_id, security_id):
            raise CompanyHasOtherSecurityError
        if not self._store.delete_security(security_id):
            raise SecurityNotFoundError(security_id)

    def ensure_fictitious_security(self, seed: FictitiousSecuritySeed) -> Security:
        """Maak onderneming, effect en notering aan, tenzij de seedidentiteit al bestaat.

        Een bestaand effect wordt ongewijzigd teruggegeven. Atomiciteit hoort bij de
        transactie van de aanroeper.
        """
        existing = self._store.find_security_by_seed_key(seed.seed_key)
        if existing is not None:
            return existing
        company_id = uuid4()
        security_id = uuid4()
        self._store.add_company(company_id, seed.company_name, seed.seed_key)
        self._store.add_security(security_id, company_id, seed.name, is_fictitious=True)
        self._store.add_listing(
            uuid4(),
            security_id,
            ListingInput(seed.exchange, seed.symbol, seed.currency, Decimal(1)),
        )
        return self.get_security(security_id)


def _overlaps(
    a: ProviderIdentifier | ProviderIdentifierInput, b: ProviderIdentifier | ProviderIdentifierInput
) -> bool:
    """Dezelfde leverancier en overlappende geldigheid; zonder einddatum loopt een periode door.

    De enige plek van de regel "per effect hooguit één geldige identifier per leverancier".
    """
    return (
        a.provider == b.provider
        and (a.valid_until is None or b.valid_from <= a.valid_until)
        and (b.valid_until is None or a.valid_from <= b.valid_until)
    )


def _text(value: str, field: str) -> str:
    value = value.strip()
    if not 1 <= len(value) <= 200 or any(category(c) == "Cc" for c in value):
        raise InvalidIdentityError(f"{field}: gebruik 1 tot en met 200 tekens zonder stuurtekens")
    try:
        value.encode("utf-8")
    except UnicodeError:
        raise InvalidIdentityError(f"{field}: ongeldige tekst") from None
    return value


def _share_class(value: str) -> str:
    value = value.strip()
    if value not in SHARE_CLASSES:
        raise InvalidIdentityError(f"Aandelenklasse: kies uit {', '.join(SHARE_CLASSES)}")
    return value


def _validate_identifier(identifier: ProviderIdentifierInput) -> ProviderIdentifierInput:
    provider = _text(identifier.provider, "Leverancier").casefold()
    code = _text(identifier.code, "Leverancierscode")
    if identifier.valid_until is not None and identifier.valid_until < identifier.valid_from:
        raise InvalidIdentityError("Geldigheid: einddatum ligt vóór begindatum")
    return replace(identifier, provider=provider, code=code)


def _validate_identity(request: CreateSecurity) -> CreateSecurity:
    isin = request.isin.strip().upper()
    if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}[0-9]", isin):
        raise InvalidIdentityError(
            "ISIN: verwacht 2 letters, 9 letters/cijfers en een controlecijfer"
        )
    digits = "".join(str(ord(c) - 55) if c.isalpha() else c for c in isin)
    total = sum(
        (int(c) * (2 if i % 2 else 1)) // 10 + (int(c) * (2 if i % 2 else 1)) % 10
        for i, c in enumerate(reversed(digits))
    )
    if total % 10:
        raise InvalidIdentityError("ISIN: het controlecijfer is ongeldig")
    if not request.listings:
        raise InvalidIdentityError("Minstens één notering is verplicht")
    listings: list[ListingInput] = []
    listing_keys: set[tuple[str, str]] = set()
    provider_keys: set[tuple[str, str]] = set()
    for listing in request.listings:
        exchange = listing.exchange.strip().upper()
        if not re.fullmatch(r"[A-Z0-9]{4}", exchange):
            raise InvalidIdentityError("Beurs: gebruik een MIC van 4 letters/cijfers")
        symbol = _text(listing.symbol, "Ticker")
        currency = listing.currency.strip().upper()
        try:
            Currency(currency)
        except ValueError:
            raise InvalidIdentityError("Valuta: onbekende ISO 4217-code") from None
        if not listing.quote_unit.is_finite() or listing.quote_unit <= 0:
            raise InvalidIdentityError("Koerseenheid: gebruik een positief aantal valuta-eenheden")
        if (exchange, symbol) in listing_keys:
            raise DuplicateIdentityError("Dezelfde beurs en ticker staan twee keer in de invoer")
        listing_keys.add((exchange, symbol))
        identifiers: list[ProviderIdentifierInput] = []
        for identifier in listing.provider_identifiers:
            validated = _validate_identifier(identifier)
            if (validated.provider, validated.code) in provider_keys:
                raise DuplicateIdentityError(
                    "Dezelfde leverancier en code staan twee keer in de invoer"
                )
            provider_keys.add((validated.provider, validated.code))
            identifiers.append(validated)
        listings.append(
            replace(
                listing,
                exchange=exchange,
                symbol=symbol,
                currency=currency,
                provider_identifiers=tuple(identifiers),
            )
        )
    return replace(
        request,
        company_name=_text(request.company_name, "Onderneming"),
        name=_text(request.name, "Naam"),
        isin=isin,
        share_class=_share_class(request.share_class),
        listings=tuple(listings),
    )
