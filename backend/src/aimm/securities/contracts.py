"""Publieke Securities-contracten: gewone, getypeerde gegevensobjecten zonder opslagdetails."""

from dataclasses import dataclass
from uuid import UUID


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
