"""Snapshot (F2.9) in de rekenkern: pure functies, synthetische waarden.

Risico: een bevestigde verplichte waarde die het snapshot niet als beschikbaar opneemt.
"""

from datetime import UTC, datetime
from decimal import Decimal

from test_evidence_volledigheid import CALENDAR, COMPANY, PEILDATUM, _observations

from aimm.application.bootstrap import VERPLICHTING
from aimm.evidence.contracts import (
    CompletenessInput,
    Confirmation,
    FinancialObservation,
    SourceKind,
    SourceValue,
)
from aimm.normalization.catalog import CATALOG
from aimm.normalization.completeness import (
    check_completeness,
    snapshot_observations,
    snapshot_values,
)

_NOW = datetime(2026, 11, 10, tzinfo=UTC)
YEAR = next(p for p in CALENDAR if p.label == "2024")


def _value(concept: str, source: SourceKind, value: Decimal, unit: str = "bedrag") -> SourceValue:
    currency = "EUR" if unit == "bedrag" else None
    return SourceValue(
        source,
        f"{source}-1",
        FinancialObservation(
            concept,
            "boekjaar",
            YEAR.end,
            value,
            "aantal" if unit == "aantal" else "bedrag",
            currency,
            f"synthetisch.{source}",
        ),
    )


def test_snapshot_alle_v_bedragen_en_aantallen_bevestigd_zijn_beschikbaar() -> None:
    concepts = [c for c in CATALOG if c.key in VERPLICHTING and c.unit in ("bedrag", "aantal")]
    confirmations = [
        Confirmation(
            o.concept,
            o.period,
            o.on_date,
            "bevestigd",
            tuple(_value(o.concept, s, Decimal(o.value), c.unit) for s in ("esef", "eodhd")),
            counted=("esef-1",),
        )
        for n, c in enumerate(concepts, 1)
        for o in _observations(c, n)
    ]

    values = snapshot_values(confirmations)
    result = check_completeness(
        CompletenessInput(
            COMPANY, PEILDATUM, CALENDAR, snapshot_observations(values), currency="EUR"
        ),
        VERPLICHTING,
    )

    keys = {c.key for c in concepts}
    statuses = {
        (c.concept, c.status)
        for c in result.combinations
        if c.concept in keys and c.obligation == "V"
    }
    assert statuses == {(key, "beschikbaar") for key in keys}
    assert {v.origin for v in values} == {"bevestigd"}
    assert all(len(v.sources) == 2 for v in values)
