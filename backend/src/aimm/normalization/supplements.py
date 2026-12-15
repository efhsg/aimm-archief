"""Leg gebruik en bewijsdoelen vast zolang de catalogus van de selectie bekend is."""

from collections.abc import Collection, Mapping
from dataclasses import replace

from aimm.evidence.contracts import (
    Concept,
    InputDefinition,
    Selection,
    SelectionMeaning,
    SnapshotValue,
)
from aimm.normalization.completeness import (
    OPENING_CONCEPTS,
    Q4_MARGE,
    UNKNOWN_CURRENCY,
    in_calculation_currency,
)
from aimm.normalization.mapping import PRIOR_TTM_CONCEPT
from aimm.snapshot import readiness_for_selection


def with_meaning(
    selection: Selection, concepts: Mapping[str, Concept], markets: Collection[str]
) -> Selection:
    def classified(value: SnapshotValue) -> SnapshotValue:
        concept = concepts.get(value.concept)
        if selection.currency and concept and in_calculation_currency(concept):
            currency = selection.currency.calculation.currency
            if currency is None or value.currency != currency:
                reason = (
                    UNKNOWN_CURRENCY
                    if currency is None
                    else f"valuta {value.currency}, rekenvaluta {currency}"
                )
                return replace(value, use="uitgesloten", exclusion=reason)
        if (
            value.concept == PRIOR_TTM_CONCEPT
            and value.period is None
            and value.on_date
            and value.on_date < selection.reference_date
        ):
            return replace(value, use="groeivergelijking")
        return value

    selection = replace(selection, values=tuple(map(classified, selection.values)))
    readiness, stale = readiness_for_selection(selection, markets, OPENING_CONCEPTS[0], Q4_MARGE)
    definitions = {
        key: InputDefinition(c.unit, c.sign, c.definition, key in markets)
        for key, status in readiness.items()
        if status == "ontbrekend" and (c := concepts.get(key)) is not None
    }
    return replace(
        selection, meaning=SelectionMeaning(tuple(readiness.items()), stale, definitions)
    )
