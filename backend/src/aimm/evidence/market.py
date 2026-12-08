"""De nieuwste marktpublicatie op of vóór de peildatum en haar actualiteit."""

import re
from calendar import monthrange
from collections.abc import Iterable
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from aimm.evidence.catalog import MARKET_CONCEPTS, MarketAge
from aimm.evidence.contracts import (
    InvalidObservationError,
    ManualObservation,
    MarketProof,
    SnapshotSource,
    SnapshotValue,
)


def market_source_value(proof: MarketProof) -> Decimal:
    """Reken uitsluitend de opgegeven eenheidsomzetting na, zonder afronding."""
    shown = proof.source_number.strip()
    if not re.fullmatch(r"[+-]?\d+(?:[.,]\d+)?\s*%?", shown):
        raise InvalidObservationError("Brongetal is geen enkel decimaal getal")
    value = Decimal(shown.removesuffix("%").strip().replace(",", "."))
    if "%" in shown and proof.conversion not in {
        "procent_naar_fractie",
        "continu_procent_naar_fractie",
    }:
        raise InvalidObservationError("Bronpercentage vraagt omzetting naar fractie")
    if proof.conversion in {"procent_naar_fractie", "continu_procent_naar_fractie"}:
        value /= 100
    elif proof.conversion == "basispunten_naar_fractie":
        value /= 10000
    elif proof.conversion != "geen":
        raise InvalidObservationError("Onbekende omzetting van het brongetal")
    if proof.conversion == "continu_procent_naar_fractie":
        try:
            value = value.exp() - 1
        except InvalidOperation:
            raise InvalidObservationError("Ongeldige continue rente") from None
    return value


def supports_market_number(text: str, proof: MarketProof) -> bool:
    """Het brongetal staat als los getal in de passage; rij, kolom of schijf noemt de reden."""
    shown = proof.source_number.strip()
    number = re.compile(r"(?<![\w.,])" + re.escape(shown) + r"(?![\w]|[.,]\d)")
    return number.search(" ".join(text.split())) is not None


def select_market(
    observations: Iterable[ManualObservation], reference_date: date
) -> tuple[SnapshotValue, ...]:
    selected: dict[str, ManualObservation] = {}
    for candidate in sorted(observations, key=lambda o: (o.period_end, o.recorded_at, o.id)):
        if candidate.period_end <= reference_date and candidate.withdrawn_at is None:
            selected[candidate.concept] = candidate
    return tuple(
        SnapshotValue(
            concept.key,
            None,
            observation.period_end,
            observation.value,
            observation.unit,
            observation.currency,
            "bevestigd",
            (
                SnapshotSource(
                    "document",
                    str(observation.id),
                    observation.location,
                    observation.value,
                    observation.period_end,
                    observation.document_id,
                    observation.position,
                    observation.reason,
                ),
            ),
            document_confirmed=True,
        )
        for concept in MARKET_CONCEPTS
        if (observation := selected.get(concept.key)) is not None
    )


def _market_cutoff(day: date, age: MarketAge) -> date:
    count, unit = age
    if unit == "dagen":
        return day - timedelta(days=count)
    year_offset, month = divmod(day.month - 1 - count, 12)
    year = day.year + year_offset
    month += 1
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def market_warnings(
    values: Iterable[SnapshotValue], currency: str | None, day: date
) -> dict[str, str]:
    days = {value.concept: value.on_date for value in values}
    warnings = {}
    for concept in MARKET_CONCEPTS:
        published = days.get(concept.key)
        age = (concept.euro_max_age if currency == "EUR" else None) or concept.max_age
        if published is not None and published < _market_cutoff(day, age):
            count, unit = age
            warnings[concept.key] = (
                f"Waarneming van {published:%d-%m-%Y} verouderd. Grens {count} {unit}."
            )
    return warnings
