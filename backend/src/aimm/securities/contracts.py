"""Publieke Securities-contracten zonder opslagdetails."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

SECURITY_NAME_MAX_LENGTH = 200
DUPLICATE_ISIN_MESSAGE = "Er bestaat al een effect met deze ISIN"
DUPLICATE_LISTING_MESSAGE = "Deze beurs en ticker zijn al gekoppeld"
DUPLICATE_PROVIDER_IDENTIFIER_MESSAGE = "Deze leverancier en code zijn al gekoppeld"
LISTING_HAS_PROVIDER_MESSAGE = (
    "Deze notering heeft al een geldige identifier van deze leverancier; er is niets vervangen"
)
SECURITY_HAS_PROVIDER_MESSAGE = (
    "Dit effect heeft op een andere notering al een geldige identifier van deze leverancier;"
    " er is niets toegevoegd"
)
OVERLAPPING_PROVIDER_IN_REQUEST_MESSAGE = (
    "De invoer bevat twee identifiers van dezelfde leverancier met overlappende geldigheid"
)
REPORTING_IDENTITY_EXISTS_MESSAGE = (
    "Dit effect heeft al een rapportage-identiteit; er is niets gewijzigd"
)
# Vaste keuzes bij het aanmaken; opgeslagen afwijkende of lege waarden blijven leesbaar.
# De frontend (`security-create.tsx`) houdt dezelfde lijst aan.
SHARE_CLASSES = ("Gewoon", "Preferent", "Klasse A", "Klasse B", "Certificaat")


@dataclass(frozen=True, slots=True)
class ProviderIdentifierInput:
    provider: str
    code: str
    valid_from: date
    valid_until: date | None = None
    legal_name: str | None = None


@dataclass(frozen=True, slots=True)
class ListingInput:
    exchange: str
    symbol: str
    currency: str
    # Aantal eenheden noteringsvaluta per genoteerde koerseenheid (pence: GBP, 0.01).
    quote_unit: Decimal
    provider_identifiers: tuple[ProviderIdentifierInput, ...] = ()


@dataclass(frozen=True, slots=True)
class CreateSecurity:
    company_name: str
    name: str
    isin: str
    share_class: str
    listings: tuple[ListingInput, ...]


@dataclass(frozen=True, slots=True)
class ProviderIdentifier:
    id: UUID
    provider: str
    code: str
    valid_from: date
    valid_until: date | None
    legal_name: str | None = None


@dataclass(frozen=True, slots=True)
class Listing:
    id: UUID
    exchange: str
    symbol: str
    currency: str
    quote_unit: Decimal
    provider_identifiers: tuple[ProviderIdentifier, ...]


@dataclass(frozen=True, slots=True)
class Security:
    id: UUID
    name: str
    symbol: str
    exchange: str
    currency: str
    is_fictitious: bool
    # De platte noteringsvelden blijven voor het fase-1-contract; bij meerdere
    # noteringen vertegenwoordigen ze de eerste op stabiele notering-ID-volgorde.
    company_id: UUID
    company_name: str
    isin: str | None
    share_class: str | None
    listings: tuple[Listing, ...]
    without_esef_on: date | None = None


@dataclass(frozen=True, slots=True)
class FictitiousSecuritySeed:
    """Invoer voor één fictieve onderneming met effect en notering.

    `seed_key` is de stabiele interne seedidentiteit: herhaald seeden met dezelfde
    sleutel levert hetzelfde effect op en laat gebruikerswijzigingen staan.
    """

    seed_key: str
    company_name: str
    name: str
    symbol: str
    exchange: str
    currency: str


class SecurityNotFoundError(Exception):
    def __init__(self, security_id: UUID) -> None:
        super().__init__(f"Effect {security_id} bestaat niet")
        self.security_id = security_id


class CompanyHasOtherSecurityError(Exception):
    """De onderneming heeft nog een ander aandeel; het aandeel is niet verwijderd."""

    def __init__(self) -> None:
        super().__init__("De onderneming heeft nog een ander aandeel; er is niets verwijderd")


class ListingNotFoundError(Exception):
    """De notering hoort niet bij dit effect."""


class InvalidSecurityNameError(ValueError):
    """Ongeldige weergavenaam."""


class InvalidIdentityError(ValueError):
    """Onvolledige of ongeldige effectidentiteit."""


class DuplicateIdentityError(ValueError):
    """Een ISIN, beurs/ticker of leverancierscode bestaat al."""
