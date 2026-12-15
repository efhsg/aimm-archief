"""Alleen de leesbare velden die het rapport uit de vastgelegde versies gebruikt."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from aimm.analysebronnen import Adviescitaat, Analysebronnen
from aimm.run_document import Document


@dataclass(frozen=True, slots=True)
class Rapportanalyse:
    id: UUID
    opgeloste_invoer: Document
    uitvoer: Document
    calculation_version: int
    geen_oordeel: str | None


class ClosingPrice(Protocol):
    @property
    def trade_date(self) -> date: ...
    @property
    def close(self) -> Decimal: ...


class CloseRange(Protocol):
    @property
    def delivery_id(self) -> UUID: ...
    @property
    def low(self) -> ClosingPrice: ...
    @property
    def high(self) -> ClosingPrice: ...


class Bron(Protocol):
    @property
    def document_id(self) -> UUID: ...
    @property
    def citaat_id(self) -> UUID: ...
    @property
    def positie(self) -> int: ...


class Onderbouwingsregel(Protocol):
    @property
    def veld(self) -> str: ...
    @property
    def tekst(self) -> str: ...
    @property
    def bronnen(self) -> tuple[Bron, ...]: ...


class Aanbeveling(Protocol):
    @property
    def uitkomst(self) -> str: ...
    @property
    def these(self) -> str: ...
    @property
    def tijdstip(self) -> datetime: ...
    @property
    def onderbouwing(self) -> tuple[Onderbouwingsregel, ...]: ...


class Voorbehoud(Protocol):
    @property
    def tekst(self) -> str: ...
    @property
    def bron(self) -> str: ...


@dataclass(frozen=True, slots=True)
class Rapportinvoer:
    notering: tuple[str, str, str] | None
    run: Rapportanalyse
    bronnen: Analysebronnen
    voorbehouden: tuple[Voorbehoud, ...]
    koersvenster: tuple[date, date]
    koersbereik: CloseRange | None
    koersbereik_reden: str | None
    volgprijzen: dict[str, Decimal]
    bericht: tuple[date, str] | None
    grenzen: tuple[tuple[str, str, str], ...]
    dichtstbij: tuple[str, ...]
    aanbeveling: Aanbeveling | None
    citaten: Mapping[UUID, Adviescitaat]
    aanbeveling_aanwezig: bool
