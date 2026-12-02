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
