"""Marktwaarden: de nieuwste publicatie op of vóór de peildatum, zonder ouderdomsgrens."""

from collections.abc import Iterable
from datetime import date

from aimm.evidence.catalog import MARKET_CONCEPTS
from aimm.evidence.contracts import ManualObservation, SnapshotSource, SnapshotValue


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
