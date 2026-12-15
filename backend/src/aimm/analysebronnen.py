"""Vastgelegde feiten en vindplaatsen, onafhankelijk van de rapportopmaak."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID


@dataclass(frozen=True, slots=True)
class Vindplaats:
    source: str
    origin: str
    source_path: str
    on_date: date | None


@dataclass(frozen=True, slots=True)
class Periode:
    kind: str
    label: str
    start: date
    end: date


@dataclass(frozen=True, slots=True)
class Feit:
    concept: str
    period: Periode | None
    on_date: date | None
    value: Decimal
    currency: str | None
    sources: tuple[Vindplaats, ...]
    afleiding: str | None


@dataclass(frozen=True, slots=True)
class Analysebronnen:
    peildatum: date
    valuta: str
    koersvenster: tuple[date, date]
    boekjaar: str | None
    # Indexen verwijzen binnen deze ene analyse naar dezelfde feiten, ook bij hergebruik.
    feiten: tuple[Feit, ...]
    p0: tuple[int, ...]
    omgerekend: bool
    dividend: int | None
    jaarcijfers: dict[str, int]
    omzet: tuple[int, ...]
    omzetgroei: dict[str, int]
    ebit: dict[str, int]
    kasstroom: tuple[int, ...]
    kasbasis: tuple[int, ...]
    kasbronnen: dict[str, tuple[int, ...]]
    invoer: dict[str, tuple[int, ...]]
    afleidingen: tuple[int, ...]
    grens: str | None
    curve_bruikbaar: bool
    norm_passend: bool
    verkoopband: tuple[str, ...] | None


@dataclass(frozen=True, slots=True)
class Adviescitaat:
    document_id: UUID
    position: int
    extraction_run: UUID
    location: str
    text: str
    naam: str
    url: str | None
    publicatie: date | None
