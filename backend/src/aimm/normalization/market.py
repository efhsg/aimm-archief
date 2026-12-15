"""De nieuwste marktpublicatie op of vóór de peildatum en haar actualiteit."""

import re
from calendar import monthrange
from collections.abc import Iterable
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from aimm.evidence.contracts import (
    InvalidObservationError,
    ManualObservation,
    MarketProof,
    SnapshotSource,
    SnapshotValue,
)
from aimm.normalization.catalog import MARKET_CONCEPTS, MarketAge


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


def _market_date(label: str) -> date | None:
    # FRED zet een # vóór het datumlabel van een dagregel.
    label = " ".join(label.split()).removeprefix("#").lstrip()
    if len(label) < 8:
        return None
    for form in ("%Y-%m-%d", "%Y %b %d", "%b %d, %Y", "%B %d, %Y", "%d %B %Y"):
        try:
            return datetime.strptime(label, form).date()
        except ValueError:
            continue
    return None


def supports_dated_market_line(text: str, proof: MarketProof) -> bool:
    """Een losse dagregel bevat alleen een datum en het brongetal."""
    shown = re.escape(" ".join(proof.source_number.split()))
    for line in text.splitlines():
        match = re.fullmatch(r"(.+?)(?:\s*[:|]\s*|\s+)" + shown, " ".join(line.split()))
        if match and _market_date(match[1]) == proof.observation_date:
            return True
    return False


def dated_market_table_positions(
    tables: Iterable[Iterable[tuple[int, tuple[str, ...]]]], proof: MarketProof
) -> set[int]:
    """Koppel het getal aan de datum in dezelfde rij of in de kop van zijn eigen kolom."""
    positions = set()
    shown = " ".join(proof.source_number.split())
    context = " ".join(proof.context.split()).casefold()
    for table in tables:
        days: tuple[date | None, ...] = ()
        for position, (label, *cells) in table:
            row_day = _market_date(label)
            if row_day is not None:
                if (
                    row_day == proof.observation_date
                    and shown in cells
                    and not any(_market_date(cell) for cell in cells)
                ):
                    positions.add(position)
                continue
            header = tuple(_market_date(cell) for cell in cells)
            if header and all(header):
                days = header
            elif (
                days
                and label.casefold() == context
                and len(days) == len(cells)
                and any(
                    day == proof.observation_date and cell == shown
                    for day, cell in zip(days, cells, strict=True)
                )
            ):
                positions.add(position)
    return positions


def market_day(values: Iterable[SnapshotValue], reference_date: date) -> date:
    """De koersdatum van P0: de handelsdag van de slotkoers op de peildatum, anders de
    peildatum. De markt van een snapshot geldt op die dag (AF-11)."""
    return next(
        (
            source.on_date
            for value in values
            if value.concept == "slotkoers" and value.on_date == reference_date
            for source in value.sources
            if source.on_date is not None
        ),
        reference_date,
    )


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
