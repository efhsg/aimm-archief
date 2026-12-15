"""Alleen de leesbare velden die het rapport uit de vastgelegde versies gebruikt."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from aimm.run_document import Document


@dataclass(frozen=True, slots=True)
class Rapportanalyse:
    id: UUID
    opgeloste_invoer: Document
    uitvoer: Document
    calculation_version: int
    geen_oordeel: str | None


class Period(Protocol):
    @property
    def kind(self) -> str: ...
    @property
    def label(self) -> str: ...
    @property
    def end(self) -> date: ...


class SnapshotSource(Protocol):
    @property
    def source(self) -> str: ...
    @property
    def origin(self) -> str: ...
    @property
    def source_path(self) -> str: ...
    @property
    def on_date(self) -> date | None: ...


class SnapshotValue(Protocol):
    @property
    def concept(self) -> str: ...
    @property
    def origin(self) -> str: ...
    @property
    def formula(self) -> str | None: ...
    @property
    def notice(self) -> str | None: ...
    @property
    def period(self) -> Period | None: ...
    @property
    def on_date(self) -> date | None: ...
    @property
    def value(self) -> Decimal: ...
    @property
    def currency(self) -> str | None: ...
    @property
    def sources(self) -> tuple[SnapshotSource, ...]: ...


class Snapshot(Protocol):
    @property
    def reference_date(self) -> date: ...
    @property
    def analysis_values(self) -> tuple[SnapshotValue, ...]: ...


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


class Opdracht(Protocol):
    @property
    def gestart(self) -> datetime: ...
    @property
    def status(self) -> str: ...
    @property
    def reden(self) -> str | None: ...


class Citation(Protocol):
    @property
    def document_id(self) -> UUID: ...
    @property
    def position(self) -> int: ...
    @property
    def extraction_run(self) -> UUID: ...
    @property
    def location(self) -> str: ...


class Origin(Protocol):
    @property
    def published_on(self) -> date | None: ...
    @property
    def final_url(self) -> str: ...


class SnapshotDocument(Protocol):
    @property
    def filename(self) -> str: ...
    @property
    def origins(self) -> tuple[Origin, ...]: ...


class Voorbehoud(Protocol):
    @property
    def tekst(self) -> str: ...
    @property
    def bron(self) -> str: ...


@dataclass(frozen=True, slots=True)
class Rapportinvoer:
    notering: tuple[str, str, str] | None
    valuta: str | None
    run: Rapportanalyse
    snapshot: Snapshot
    p0_bron: SnapshotValue | None
    boekjaar: Period | None
    voorbehouden: tuple[Voorbehoud, ...]
    koersvenster: tuple[date, date]
    koersbereik: CloseRange | None
    koersbereik_reden: str | None
    volgprijzen: dict[str, Decimal]
    bericht: tuple[date, str] | None
    grenzen: tuple[tuple[str, str, str], ...]
    dichtstbij: tuple[str, ...]
    curve_passend: bool
    aanbeveling: Aanbeveling | None
    citaten: Mapping[UUID, Citation]
    documenten: Mapping[UUID, SnapshotDocument]
    aanbeveling_aanwezig: bool
    opdracht: Opdracht | None
