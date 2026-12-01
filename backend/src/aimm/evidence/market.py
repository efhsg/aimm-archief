"""Marktwaarden: de nieuwste publicatie op of vóór de peildatum, zonder ouderdomsgrens."""

import re
from collections.abc import Iterable
from datetime import date
from decimal import Decimal, InvalidOperation

from aimm.evidence.catalog import MARKET_CONCEPTS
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


def supports_market_number(
    text: str, previous: Iterable[str], proof: MarketProof, *, html: bool
) -> bool:
    """Bind het getal aan het citaat of aan de aangewezen tabelrij én kolom."""
    context = " ".join(proof.context.split())
    text = " ".join(text.split())
    shown = proof.source_number.strip()
    if not any(c.isalpha() for c in context) or context not in text:
        return False
    number = re.compile(r"(?<![\w.,])" + re.escape(shown) + r"(?!\w|[.,]\d|%)")
    if not html or " | " not in text:
        return proof.column is None and number.search(context) is not None
    if not proof.column:
        return False
    row = [cell.strip() for cell in text.strip(" |").split("|")]
    # Het rijlabel identificeert de bronsector of schijf, niet een willekeurig ander getal.
    if context not in row[0]:
        return False
    column = " ".join(proof.column.split())
    for header in reversed(tuple(previous)):
        cells = [" ".join(cell.split()) for cell in header.strip(" |").split("|")]
        if len(cells) != len(row) or column not in cells:
            continue
        indices = [i for i, cell in enumerate(cells) if cell == column]
        return len(indices) == 1 and number.fullmatch(row[indices[0]].strip()) is not None
    return False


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
