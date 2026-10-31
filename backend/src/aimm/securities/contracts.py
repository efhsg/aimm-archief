"""Publieke Securities-contracten: gewone, getypeerde gegevensobjecten zonder opslagdetails."""

from dataclasses import dataclass
from uuid import UUID

# Weergavenaam: na het weghalen van witruimte aan begin en eind 1 tot en met 200 tekens.
SECURITY_NAME_MAX_LENGTH = 200


@dataclass(frozen=True, slots=True)
class Security:
    """Een effect met zijn notering, zoals andere modules en transportlagen het zien."""

    id: UUID
    name: str
    symbol: str
    exchange: str
    currency: str
    is_fictitious: bool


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
    """Het gevraagde effect bestaat niet."""

    def __init__(self, security_id: UUID) -> None:
        super().__init__(f"Effect {security_id} bestaat niet")
        self.security_id = security_id


class InvalidSecurityNameError(ValueError):
    """De naam is na trimmen leeg of langer dan `SECURITY_NAME_MAX_LENGTH`."""
