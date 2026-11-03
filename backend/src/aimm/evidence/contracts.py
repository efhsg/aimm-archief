"""Publieke Evidence-contracten: import, ruwe levering en feiten, zonder opslagdetails."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Literal
from uuid import UUID

Dataset = Literal["eod", "div", "splits", "fundamentals"]
DATASETS: tuple[Dataset, ...] = ("eod", "div", "splits", "fundamentals")

# published: nieuwe of opnieuw geldige levering is de actuele dataset; unchanged: gelijke
# inhoud als de actuele levering, alleen de controle is geregistreerd; failed: de actuele
# dataset blijft wat hij was.
ImportOutcome = Literal["published", "unchanged", "failed"]
Freshness = Literal["current", "stale", "missing"]
CapitalActionKind = Literal["dividend", "split"]

PROVIDER = "eodhd"

# Actualiteitsregel per dataset: zo lang na de laatste geslaagde import (ook een controle
# zonder wijziging) geldt de lokale dataset als actueel. Een gewone leesactie importeert
# nooit; een import zonder --force slaat een actuele dataset over.
MAX_AGE: Mapping[Dataset, timedelta] = {
    "eod": timedelta(days=1),  # slotkoersen: één handelsdag
    "div": timedelta(days=7),  # dividenden worden weken vooraf aangekondigd
    "splits": timedelta(days=30),  # splitsingen zijn zeldzaam
    "fundamentals": timedelta(days=30),  # jaar- en kwartaalcijfers: per kwartaal
}

# Verhoog bij een inhoudelijke wijziging van de normalisatie: bestaande ruwe leveringen
# kunnen dan opnieuw genormaliseerd worden zonder nieuwe leveranciersrequest.
NORMALIZATION_VERSION = 1


@dataclass(frozen=True, slots=True)
class ImportTarget:
    """De notering waarvoor geïmporteerd wordt, met haar leverancierscode en valuta."""

    listing_id: UUID
    code: str
    currency: str


@dataclass(frozen=True, slots=True)
class ProviderRequest:
    """Eén leveranciersrequest, zonder sleutel: de adapter voegt die pas bij verzenden toe."""

    dataset: Dataset
    code: str
    endpoint: str
    endpoint_version: str | None
    parameters: Mapping[str, str]
    period_from: date | None
    period_to: date | None


@dataclass(frozen=True, slots=True)
class ProviderResponse:
    """Antwoord van de leverancier; `body` is None als er geen antwoord kwam.

    De adapter verwijdert de sleutel uit de inhoud en uit `error`.
    """

    fetched_at: datetime
    http_status: int | None
    body: bytes | None
    request_count: int
    error: str | None = None


@dataclass(frozen=True, slots=True)
class ImportRecord:
    id: UUID
    provider: str
    listing_id: UUID
    provider_code: str
    dataset: Dataset
    endpoint: str
    endpoint_version: str | None
    parameters: Mapping[str, str]
    period_from: date | None
    period_to: date | None
    fetched_at: datetime
    http_status: int | None
    request_count: int
    outcome: ImportOutcome
    error: str | None
    delivery_id: UUID | None
    content_hash: str | None
    fact_count: int
    normalization_version: int | None


@dataclass(frozen=True, slots=True)
class DatasetStatus:
    """Actualiteit van één dataset van één notering.

    `last_success` is de import waarvan de levering de actuele dataset is; `last_failure`
    staat er alleen als die later kwam.
    """

    listing_id: UUID
    dataset: Dataset
    freshness: Freshness
    current_until: datetime | None
    last_success: ImportRecord | None
    last_failure: ImportRecord | None


@dataclass(frozen=True, slots=True)
class PriceObservation:
    """Koers zoals verhandeld (`close`) en door de leverancier aangepast; valuta van de notering."""

    trade_date: date
    open: Decimal | None
    high: Decimal | None
    low: Decimal | None
    close: Decimal | None
    adjusted_close: Decimal | None
    volume: Decimal | None
    currency: str


@dataclass(frozen=True, slots=True)
class CapitalAction:
    """Dividend (onaangepast bedrag) of splitsing (teller/noemer); `ex_date` is de EODHD-`date`."""

    kind: CapitalActionKind
    ex_date: date
    declaration_date: date | None = None
    record_date: date | None = None
    payment_date: date | None = None
    dividend_period: str | None = None
    amount: Decimal | None = None
    currency: str | None = None
    numerator: Decimal | None = None
    denominator: Decimal | None = None


@dataclass(frozen=True, slots=True)
class NormalizedFacts:
    prices: tuple[PriceObservation, ...] = ()
    capital_actions: tuple[CapitalAction, ...] = ()

    @property
    def count(self) -> int:
        return len(self.prices) + len(self.capital_actions)


@dataclass(frozen=True, slots=True)
class DatasetContent:
    """De actuele dataset: status, en de feiten van de actuele levering."""

    status: DatasetStatus
    facts: NormalizedFacts


@dataclass(frozen=True, slots=True)
class ImportResult:
    """`record` is None als de dataset actueel was en er geen request is gedaan."""

    record: ImportRecord | None
    status: DatasetStatus


class InvalidDeliveryError(ValueError):
    """De levering past niet bij de verwachte vorm; de melding noemt de plek."""


class ImportBusyError(Exception):
    """Er loopt al een import; er loopt er hoogstens één tegelijk."""


class MissingProviderIdentifierError(ValueError):
    """Het effect heeft geen (eenduidige) geldige leveranciersidentifier."""
