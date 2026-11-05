"""Volledigheidscontrole van een snapshot tegen de catalogus (canonical-validatie §5).

Pure functies: geen opslag, geen netwerk, geen klok. Stap 1 vouwt elk begrip uit tot
combinaties van begrip en periode of datum, stap 2 geeft elke combinatie één status,
stap 3 vat samen per begrip en per verplichting. Onbekend blijft onbekend: een
combinatie zonder status beschikbaar heeft geen waarde.
"""

from collections.abc import Iterable
from datetime import date
from decimal import Decimal

from aimm.evidence.catalog import CATALOG, CATALOG_VERSION
from aimm.evidence.contracts import (
    CombinationResult,
    CompletenessInput,
    CompletenessResult,
    CompletenessStatus,
    Concept,
    ConceptSummary,
    IncompleteCalendarError,
    Observation,
    PeriodKind,
    ReportingPeriod,
)

# Eén vereiste combinatie: een verslagperiode (ook een reeks) óf een datum.
type Requirement = ReportingPeriod | date


def check_completeness(snapshot: CompletenessInput) -> CompletenessResult:
    combinations: list[CombinationResult] = []
    summaries: list[ConceptSummary] = []
    for concept in CATALOG:
        observations = [o for o in snapshot.observations if o.concept == concept.key]
        results = [
            _assess(concept, requirement, observations)
            for requirement in expand(concept, snapshot.calendar, snapshot.reference_date)
        ]
        available = sum(r.status == "beschikbaar" for r in results)
        blocked = concept.calculation if available < len(results) else None
        summaries.append(
            ConceptSummary(concept.key, concept.obligation, len(results), available, blocked)
        )
        combinations.extend(results)
    complete = all(c.status == "beschikbaar" for c in combinations if c.obligation == "V")
    return CompletenessResult(
        company_id=snapshot.company_id,
        reference_date=snapshot.reference_date,
        catalog_version=CATALOG_VERSION,
        outcome="volledig" if complete else "onvolledig",
        combinations=tuple(combinations),
        concepts=tuple(summaries),
    )


def expand(
    concept: Concept, calendar: Iterable[ReportingPeriod], reference_date: date
) -> tuple[Requirement, ...]:
    """Stap 1: de vereiste perioden en datums van één begrip, in vaste volgorde."""
    need = concept.periods
    calendar = tuple(calendar)
    years = _closed(calendar, "boekjaar", reference_date, need.fiscal_years)
    quarters = _closed(calendar, "kwartaal", reference_date, need.quarters)
    ends = {p.end for p in _closed(calendar, "boekjaar", reference_date, need.year_ends)}
    ends |= {p.end for p in _closed(calendar, "kwartaal", reference_date, need.quarter_ends)}
    if need.reference_date:
        ends.add(reference_date)
    series: list[ReportingPeriod] = []
    if need.series_from is not None:
        series.append(_series(need.series_from, reference_date))
    if need.series_years:
        series.append(_series(_years_before(reference_date, need.series_years), reference_date))
    return (*years, *quarters, *sorted(ends), *series)


def _closed(
    calendar: tuple[ReportingPeriod, ...], kind: PeriodKind, reference_date: date, count: int
) -> tuple[ReportingPeriod, ...]:
    """Laatste afgesloten perioden; weiger omgekeerde, dubbele of overlappende invoer."""
    if count == 0:
        return ()
    closed = sorted(
        (p for p in calendar if p.kind == kind and p.end < reference_date), key=lambda p: p.end
    )
    labels: set[str] = set()
    previous: ReportingPeriod | None = None
    for period in closed:
        if (
            period.start > period.end
            or period.label in labels
            or (previous is not None and period.start <= previous.end)
        ):
            raise ValueError(f"boekjaarkalender: ongeldige of dubbele {kind}periode {period.label}")
        labels.add(period.label)
        previous = period
    if len(closed) < count:
        raise IncompleteCalendarError(
            f"boekjaarkalender: {len(closed)} afgesloten {kind}perioden vóór "
            f"{reference_date}, nodig {count}"
        )
    return tuple(closed[-count:])


def _series(start: date, end: date) -> ReportingPeriod:
    return ReportingPeriod("reeks", f"{start} t/m {end}", start, end)


def _years_before(day: date, years: int) -> date:
    try:
        return day.replace(year=day.year - years)
    except ValueError:  # 29 februari in een niet-schrikkeljaar
        return day.replace(year=day.year - years, day=28)


def _assess(
    concept: Concept, requirement: Requirement, observations: list[Observation]
) -> CombinationResult:
    """Stap 2: één status voor één combinatie; alleen beschikbaar draagt een waarde."""
    period = requirement if isinstance(requirement, ReportingPeriod) else None
    on_date = None if isinstance(requirement, ReportingPeriod) else requirement
    matching = [o for o in observations if _matches(o, requirement)]

    def result(
        status: CompletenessStatus,
        value: Decimal | str | None = None,
        reasons: tuple[str, ...] = (),
    ) -> CombinationResult:
        return CombinationResult(
            concept.key, concept.obligation, status, period, on_date, value, reasons
        )

    if not matching:
        return result("ontbrekend", reasons=("geen waarneming",))
    problems = {id(o): _problems(concept, requirement, o) for o in matching}
    valid = [o for o in matching if not problems[id(o)]]
    usable = [o for o in valid if o.chosen and not _unconfirmed(concept, o)]
    if len(usable) == 1:
        return result("beschikbaar", value=usable[0].value)
    if len(usable) > 1:
        return result("conflicterend", reasons=("meerdere gekozen waarnemingen",))
    unusable_chosen = [
        o for o in matching if o.chosen and (problems[id(o)] or _unconfirmed(concept, o))
    ]
    if unusable_chosen or not valid:
        reasons = [p for o in (unusable_chosen or matching) for p in problems[id(o)]]
        reasons += [_UNCONFIRMED for o in unusable_chosen if _unconfirmed(concept, o)]
        return result("ongeldig", reasons=tuple(dict.fromkeys(reasons)))
    if len({o.value for o in valid}) > 1:
        sources = ", ".join(sorted({o.source for o in valid}))
        return result("conflicterend", reasons=(f"verschillende waarden zonder keuze ({sources})",))
    return result("ontbrekend", reasons=("geen gekozen waarneming",))


_UNCONFIRMED = "waarde niet bevestigd tegen het document"


def _unconfirmed(concept: Concept, observation: Observation) -> bool:
    """Een E→D-waarde telt pas na bevestiging tegen het document."""
    return (
        concept.expected_source == "E→D"
        and observation.source != "document"
        and not observation.document_confirmed
    )


def _matches(observation: Observation, requirement: Requirement) -> bool:
    """Koppel kandidaten; de periodesoort wordt pas bij validatie beoordeeld."""
    if isinstance(requirement, date):
        return observation.on_date == requirement
    period = observation.period
    if period is None:
        return False
    if requirement.kind == "reeks":
        return True  # Eén vereist reeksbereik per begrip; valideer ook een verkeerde soort.
    return period.label == requirement.label


def _problems(concept: Concept, requirement: Requirement, observation: Observation) -> list[str]:
    """Onbruikbare waarde of verkeerde eenheid, valuta of periode; leeg is geldig."""
    problems: list[str] = []
    value = observation.value
    if isinstance(value, Decimal):
        if not value.is_finite():
            problems.append("waarde moet een eindig decimaal getal zijn")
    elif concept.unit in ("tekst", "volgens_maatstaf") or (
        isinstance(requirement, ReportingPeriod) and requirement.kind == "reeks"
    ):
        if not value.strip():
            problems.append("tekst of reeksverwijzing mag niet leeg zijn")
    else:
        problems.append("waarde moet een eindig decimaal getal zijn")
    if observation.unit != concept.unit:
        problems.append(f"eenheid {observation.unit}, verwacht {concept.unit}")
    if observation.currency != concept.currency:
        problems.append(f"valuta {observation.currency}, verwacht {concept.currency}")
    if isinstance(requirement, ReportingPeriod) and observation.period is not None:
        got = observation.period
        if got.kind != requirement.kind:
            problems.append(f"periodesoort {got.kind}, verwacht {requirement.kind}")
        if requirement.kind == "reeks":
            if got.start > requirement.start or got.end < requirement.end:
                problems.append(
                    f"reeks {got.start} t/m {got.end} dekt niet "
                    f"{requirement.start} t/m {requirement.end}"
                )
        elif (got.start, got.end) != (requirement.start, requirement.end):
            problems.append(
                f"periode {got.start} t/m {got.end}, kalender "
                f"{requirement.start} t/m {requirement.end}"
            )
    return problems
