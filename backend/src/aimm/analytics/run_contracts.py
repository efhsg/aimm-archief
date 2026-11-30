"""Waarden die Application aan de runopslag doorgeeft of ervan terugkrijgt."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

type Json = bool | int | Decimal | str | list[Json] | dict[str, Json] | None
type Document = dict[str, Json]


@dataclass(frozen=True, slots=True)
class Beslisprofiel:
    q: Decimal
    houdgrens: Decimal | None
    verliesbudget: Decimal
    concentratiegrens: Decimal


@dataclass(frozen=True, slots=True)
class SnapshotGetal:
    begrip: str
    periode: Document | None
    datum: date | None
    waarde: Decimal
    eenheid: str
    herkomst: Document
    handelsdatum: date | None = None


@dataclass(frozen=True, slots=True)
class SnapshotInvoer:
    id: UUID
    peildatum: date
    waarden: tuple[SnapshotGetal, ...]
    laatste_boekjaareinde: date | None = None
    historie: tuple[Document, ...] = ()


@dataclass(frozen=True, slots=True)
class Run:
    id: UUID
    effect_id: UUID
    snapshot_id: UUID
    ouder_id: UUID | None
    aannames: Document
    opgeloste_invoer: Document
    uitvoer: Document
    calculation_version: int
    contractversie: str
    invoerhash: str
    tijdstip: datetime


class RunBronOntbreektError(ValueError):
    """Snapshot of ouderrun is intussen verwijderd; de run is niet bewaard (HTTP 404)."""


class RunInGebruikError(Exception):
    """Een te wissen run kreeg intussen een variant of advies; er is niets gewist."""


@dataclass(frozen=True, slots=True)
class RunMade:
    run: Run
    created: bool


@dataclass(frozen=True, slots=True)
class Verschil:
    pad: str
    oud: Json
    nieuw: Json
