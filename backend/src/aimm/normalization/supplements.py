"""Leg gebruik en bewijsdoelen vast zolang de catalogus van de selectie bekend is."""

from collections.abc import Collection, Mapping
from dataclasses import replace
from datetime import date

from aimm.evidence.contracts import (
    Concept,
    InputDefinition,
    OpeningChoice,
    OpeningFlow,
    OpeningPost,
    Selection,
    SelectionMeaning,
    SnapshotValue,
    snapshot_boekjaren,
)
from aimm.normalization import completeness
from aimm.normalization.completeness import (
    OPENING_CONCEPTS,
    UNKNOWN_CURRENCY,
    in_calculation_currency,
)
from aimm.normalization.mapping import PRIOR_TTM_CONCEPT, TTM_CONCEPTS
from aimm.snapshot import readiness_for_selection


def with_meaning(
    selection: Selection,
    concepts: Mapping[str, Concept],
    markets: Collection[str],
    *,
    opening_posts: Mapping[str, OpeningPost] | None = None,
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
    opening = _opening(selection, opening_posts)
    readiness, stale = readiness_for_selection(
        selection, markets, opening.end, completeness.Q4_MARGE
    )
    definitions = {
        key: InputDefinition(c.unit, c.sign, c.definition, key in markets)
        for key, status in readiness.items()
        if status == "ontbrekend" and (c := concepts.get(key)) is not None
    }
    return replace(
        selection, meaning=SelectionMeaning(tuple(readiness.items()), stale, definitions, opening)
    )


def _opening(
    selection: Selection, opening_posts: Mapping[str, OpeningPost] | None
) -> OpeningChoice:
    """Leg de uitkomst van opening_values en ttm_values vast na de valutatoets."""
    day = selection.reference_date
    years = snapshot_boekjaren(selection)
    year = years[-1] if years else None
    end = year.end if year else None
    amounts = [v for v in selection.analysis_values if v.unit == "bedrag"]
    dated = {(v.concept, v.on_date): v for v in amounts if v.period is None}
    reasons = {
        row.concept: reason
        for row in selection.completeness.combinations
        if row.on_date == day and row.status != "beschikbaar"
        for reason in row.reasons
    }
    cash = dated.get((OPENING_CONCEPTS[0], day))
    quarter = (
        cash.sources[0].on_date
        if opening_posts
        and cash
        and cash.sources
        and all((k, day) in dated for k in OPENING_CONCEPTS)
        else None
    )
    reason = None
    if not quarter:
        if end is None:
            reason = "geen afgesloten boekjaar"
        elif end == day:
            reason = "de peildatum is het boekjaareinde"
        else:
            reason = reasons.get(
                OPENING_CONCEPTS[0], "het snapshot heeft geen EODHD-kwartaalbalans"
            )
    posts = dict(opening_posts or {}) if quarter else {}
    for key in OPENING_CONCEPTS:
        if key in posts:
            continue
        value = dated.get((key, end)) if end and not quarter else None
        if value:
            source = value.sources[0].on_date if value.sources else None
            posts[key] = OpeningPost(end, source or end)
        else:
            posts[key] = OpeningPost(None, None, reasons.get(key, f"{key} ontbreekt"))
    investments = "kortlopende_beleggingen"
    if investments not in posts or (investments, day) not in dated:
        posts[investments] = _annual_investments(amounts, end, quarter)
    flows = {}
    for key in TTM_CONCEPTS:
        current = dated.get((key, day)) if quarter else None
        if current and (not current.sources or current.sources[0].on_date != quarter):
            current = None
        annual = [v for v in amounts if v.concept == key and year and v.period == year]
        flows[key] = OpeningFlow(
            day if current else None,
            year if len(annual) == 1 else None,
            None if current else reason or reasons.get(key, "TTM ontbreekt."),
        )
    pair, pair_reason = _revenue_pair(
        selection, flows[PRIOR_TTM_CONCEPT], dated.get((PRIOR_TTM_CONCEPT, day))
    )
    return OpeningChoice(
        quarter or end,
        "kwartaal" if quarter else "boekjaareinde",
        reason,
        posts,
        flows,
        pair,
        pair_reason,
    )


def _annual_investments(
    amounts: list[SnapshotValue], end: date | None, quarter: date | None
) -> OpeningPost:
    matches = [
        v
        for v in amounts
        if v.concept == "kortlopende_beleggingen"
        and end
        and (
            v.on_date == end
            if v.period is None
            else v.period.kind == "boekjaar" and v.period.end == end
        )
    ]
    if len(matches) != 1:
        return OpeningPost(
            None,
            None,
            "Kortlopende beleggingen ontbreken of zijn niet eenduidig op het boekjaareinde.",
        )
    value = matches[0]
    source = value.sources[0].on_date if value.sources else None
    return OpeningPost(
        end,
        source or end,
        f"Kortlopende beleggingen per boekjaareinde {end}: geen kwartaalwaarde "
        f"op de openingsdatum {quarter}."
        if quarter
        else None,
    )


def _revenue_pair(
    selection: Selection, flow: OpeningFlow, revenue: SnapshotValue | None
) -> tuple[tuple[date, date] | None, str | None]:
    prior = next((v.on_date for v in selection.values if v.use == "groeivergelijking"), None)
    if not flow.ttm_on or not prior or not revenue:
        return None, None
    # De eerdere som hoort ook na herijking met een andere jaarbron bij de vier kwartalen.
    if revenue.sources[0].source == "eodhd":
        return (flow.ttm_on, prior), None
    return None, (
        "De TTM-omzet uit het jaarbedrag en de tussentijdse cijfers is niet vergelijkbaar "
        "met de eerdere TTM-omzet uit vier EODHD-kwartalen."
    )
