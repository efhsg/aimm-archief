"""Volledigheidscontrole van een snapshot tegen de catalogus (canonical-validatie §5).

Pure functies: geen opslag, geen netwerk, geen klok. Stap 1 vouwt elk begrip uit tot
combinaties van begrip en periode of datum, stap 2 geeft elke combinatie één status,
stap 3 vat samen per begrip en per verplichting. Onbekend blijft onbekend: een
combinatie zonder status beschikbaar heeft geen waarde.

`couple_financials` maakt van genormaliseerde leverancierswaarden invoer voor de controle,
met een expliciete periodekoppeling; er is geen afleiding uit datums.

`confirm` (F2.9) geeft per begrip en periode of ESEF, EODHD en handmatige waarnemingen met
een documentvindplaats dezelfde waarde geven, via de opgeslagen boekjaarkalender; ook dat
is rekenkern en kiest niets. Een periode zonder EODHD-sleutel koppelt daar aan de enige
EODHD-sleutel van dezelfde soort binnen 7 dagen van haar einde; een vastgelegde sleutel
gaat voor.

`current_choices` en `snapshot_values` (F2.9) bepalen uit keuzes en bevestiging wat een
snapshot opneemt; `snapshot_observations` en `snapshot_rulings` maken daar de invoer voor
de controle van.

Bronregel esef-leidend-3: een eenduidige ESEF-waarde telt zonder keuze (`leidend`, of
`bevestigd` met een gelijke tweede bron); EODHD is naast ESEF informatief. Bij een
herpresentatie telt de filing over de laatste verslagperiode (periode-einde van de
rapportage), met een melding; twee filings met hetzelfde laatste periode-einde en
verschillende waarden, of een onbekend periode-einde, zijn een conflict. Een afwijkende
actieve documentwaarde is een conflict. Een mislukte of foute rekencontrole (`FilingCheck`)
van een filing die de getelde waarde levert, blokkeert omzet en brutomarge van die periode,
tenzij een gelijke actieve documentwaarde de waarde draagt. Zonder ESEF gelden de regels
van F2.9, met één uitzondering: een eenduidige EODHD-jaarwaarde zonder andere bron is
`leidend` en telt zonder keuze. Een EODHD-kwartaalwaarde blijft `één bron`, behalve via de
jaarsom (`with_annual_sum`): tellen de vier EODHD-kwartalen van een afgesloten boekjaar
binnen de afrondingsmarge op tot een getelde jaarwaarde van ESEF of een document, dan zijn
ze `leidend`. Bronregel esef-leidend-4: bij een niet-negatief begrip mag een kwartaal daarbij
helemaal geen waarde hebben; sluiten de aanwezige kwartalen, dan is het `afgeleid` met
waarde nul. Bronregel esef-leidend-6: per kwartaal de beste waarde (`bevestigd`, document of
EODHD) telt via de jaarsom als minstens één uit een document komt, ook op een `leidend`
EODHD-jaar. R3 gebruikt dezelfde marge.

`with_gross_debt` (bruto-schuld-grote-jaarverslagen) leidt `bruto_schuld_zonder_leases` op
een jaareinde zonder eigen waarde of keuze af: de getelde `bruto_schuld_totaal` min de
getelde `leaseverplichtingen`, allebei uit dezelfde EODHD-levering (canonical-validatie §3).

`overview` (F2.9) zet de bevestiging naast de vereiste combinaties, de ingetrokken
waarnemingen en de keuzes, voor het overzicht in het dossier.
"""

import re
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import replace
from datetime import date
from decimal import Decimal
from typing import Literal

from aimm.evidence.catalog import CATALOG, CATALOG_VERSION
from aimm.evidence.contracts import (
    CHECKED_CONCEPTS,
    CalendarGap,
    Choice,
    CombinationKey,
    CombinationResult,
    CompletenessInput,
    CompletenessResult,
    CompletenessStatus,
    Concept,
    ConceptSummary,
    Confirmation,
    ConfirmationOverview,
    ConfirmationResult,
    ConfirmationStatus,
    CurrentChoice,
    FilingCheck,
    FinancialObservation,
    FinancialPeriodKind,
    FiscalPeriod,
    IncompleteCalendarError,
    ManualObservation,
    Obligation,
    Observation,
    OverviewRow,
    OverviewStatus,
    OverviewValue,
    PeriodKind,
    PeriodLink,
    PeriodRequirement,
    ReportingPeriod,
    Ruling,
    SnapshotSource,
    SnapshotValue,
    SourceKind,
    SourceValue,
)
from aimm.evidence.figures import half_unit

# Eén vereiste combinatie: een verslagperiode (ook een reeks) óf een datum.
type Requirement = ReportingPeriod | date


def check_completeness(snapshot: CompletenessInput) -> CompletenessResult:
    combinations: list[CombinationResult] = []
    summaries: list[ConceptSummary] = []
    for concept in CATALOG:
        observations = [o for o in snapshot.observations if o.concept == concept.key]
        requirements, gaps = _expand(concept.periods, snapshot.calendar, snapshot.reference_date)
        required, required_gaps = _expand(
            concept.required_periods, snapshot.calendar, snapshot.reference_date
        )
        results = [
            replace(
                _assess(concept, requirement, observations, snapshot.rulings),
                obligation="V" if requirement in required else "O",
            )
            for requirement in requirements
        ]
        if _with_quarters(concept):
            results = _reconcile_quarters(concept, results, snapshot.calendar, observations)
        # Perioden die de kalender nog mist, zijn ontbrekend; de reden noemt het tekort.
        gaps_by_obligation: dict[Obligation, tuple[str, ...]] = {
            "V": required_gaps,
            "O": tuple(gap for gap in gaps if gap not in required_gaps),
        }
        for obligation, missing in gaps_by_obligation.items():
            results.extend(
                CombinationResult(concept.key, obligation, "ontbrekend", None, None, None, (gap,))
                for gap in missing
            )
            group = [r for r in results if r.obligation == obligation]
            if group:
                summaries.append(
                    ConceptSummary(
                        concept.key,
                        obligation,
                        len(group),
                        sum(r.status == "beschikbaar" for r in group),
                    )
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
    """Stap 1: de vereiste perioden en datums van één begrip, in vaste volgorde.

    IncompleteCalendarError als de kalender te weinig afgesloten perioden heeft.
    """
    requirements, gaps = _expand(concept.periods, calendar, reference_date)
    if gaps:
        raise IncompleteCalendarError(gaps[0])
    return requirements


def _expand(
    need: PeriodRequirement | None, calendar: Iterable[ReportingPeriod], reference_date: date
) -> tuple[tuple[Requirement, ...], tuple[str, ...]]:
    """De vereiste perioden en datums die de kalender kent, en per tekort een reden."""
    if need is None:
        return (), ()
    calendar = tuple(calendar)
    gaps: list[str] = []

    def closed(kind: PeriodKind, count: int) -> tuple[ReportingPeriod, ...]:
        periods, gap = _closed(calendar, kind, reference_date, count)
        if gap is not None:
            gaps.append(gap)
        return periods

    years = closed("boekjaar", need.fiscal_years)
    quarters: list[ReportingPeriod] = []
    if need.quarter_years:
        found = _closed_periods(calendar, "kwartaal", reference_date)
        for year in closed("boekjaar", need.quarter_years):
            inside = [q for q in found if year.start <= q.start and q.end <= year.end]
            if len(inside) != _QUARTERS:
                gaps.append(
                    f"boekjaarkalender: boekjaar {year.label} heeft {len(inside)} van "
                    f"{_QUARTERS} kwartalen"
                )
            quarters += inside
    ends = {p.end for p in closed("boekjaar", need.year_ends)}
    if need.reference_date:
        ends.add(reference_date)
    series: list[ReportingPeriod] = []
    if need.series_from is not None:
        series.append(_series(need.series_from, reference_date))
    if need.series_years:
        series.append(_series(_years_before(reference_date, need.series_years), reference_date))
    return (*years, *quarters, *sorted(ends), *series), tuple(dict.fromkeys(gaps))


def _closed(
    calendar: tuple[ReportingPeriod, ...], kind: PeriodKind, reference_date: date, count: int
) -> tuple[tuple[ReportingPeriod, ...], str | None]:
    """Laatste afgesloten perioden, met een reden als het er te weinig zijn."""
    if count == 0:
        return (), None
    closed = _closed_periods(calendar, kind, reference_date)
    gap = (
        f"boekjaarkalender: {len(closed)} afgesloten {kind}perioden vóór "
        f"{reference_date}, nodig {count}"
        if len(closed) < count
        else None
    )
    return tuple(closed[-count:]), gap


def _closed_periods(
    calendar: tuple[ReportingPeriod, ...], kind: PeriodKind, reference_date: date
) -> list[ReportingPeriod]:
    """Alle afgesloten perioden van één soort, chronologisch; weiger omgekeerde, dubbele of
    overlappende invoer."""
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
    return closed


def _series(start: date, end: date) -> ReportingPeriod:
    return ReportingPeriod("reeks", f"{start} t/m {end}", start, end)


def _years_before(day: date, years: int) -> date:
    try:
        return day.replace(year=day.year - years)
    except ValueError:  # 29 februari in een niet-schrikkeljaar
        return day.replace(year=day.year - years, day=28)


def _assess(
    concept: Concept,
    requirement: Requirement,
    observations: list[Observation],
    rulings: Iterable[Ruling] = (),
) -> CombinationResult:
    """Stap 2: één status voor één combinatie; alleen beschikbaar draagt een waarde.

    Zonder waarneming geeft een uitspraak van de bronregel (`rulings`) conflicterend of
    ongeldig met reden, in plaats van ontbrekend."""
    period = requirement if isinstance(requirement, ReportingPeriod) else None
    on_date = None if isinstance(requirement, ReportingPeriod) else requirement
    matching = [o for o in observations if _matches(o, requirement)]

    def result(
        status: CompletenessStatus,
        value: Decimal | str | None = None,
        reasons: tuple[str, ...] = (),
    ) -> CombinationResult:
        return CombinationResult(concept.key, "O", status, period, on_date, value, reasons)

    if not matching:
        ruling = next(
            (r for r in rulings if r.concept == concept.key and r.target == requirement), None
        )
        missing: CompletenessStatus = "ontbrekend" if ruling is None else ruling.status
        return result(missing, reasons=("geen waarneming" if ruling is None else ruling.reason,))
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
_SUPPLIER_ZERO = "leveranciersnul zonder bevestiging"
_WRONG_SIGN = "teken past niet bij het begrip"
_QUARTERS = 4  # kwartalen in een boekjaar


def _with_quarters(concept: Concept) -> bool:
    """Een bedrag over boekjaren én kwartalen: daar gelden R3 en de jaarsom."""
    return concept.unit == "bedrag" and bool(
        concept.periods.fiscal_years and concept.periods.quarter_years
    )


def _unconfirmed(concept: Concept, observation: Observation) -> bool:
    """Een E→D-waarde telt pas na bevestiging tegen het document, net als een kwartaalwaarde
    van de leverancier (R4: EODHD-kwartalen zijn E→D), ook bij een begrip met bron E, en
    een bij een conflict gekozen leverancierswaarde (F2.9). Een ESEF-waarde en een leidende
    EODHD-jaarwaarde tellen via de bronregel (esef-leidend-2)."""
    if (
        observation.source == "document"
        or observation.document_confirmed
        or observation.esef
        or observation.leading
    ):
        return False
    return (
        observation.conflicting
        or concept.expected_source == "E→D"
        or (observation.source == "leverancier" and observation.quarterly)
    )


def _reconcile_quarters(
    concept: Concept,
    results: list[CombinationResult],
    calendar: Iterable[ReportingPeriod],
    observations: list[Observation],
) -> list[CombinationResult]:
    """R3: de vereiste kwartalen uit `_quarter_conflicts` zijn conflicterend."""
    conflicts = _quarter_conflicts(concept, calendar, observations)
    return [
        replace(r, status="conflicterend", value=None, reasons=(conflicts[r.period.label],))
        if r.period is not None and r.period.kind == "kwartaal" and r.period.label in conflicts
        else r
        for r in results
    ]


def _quarter_conflicts(
    concept: Concept, calendar: Iterable[ReportingPeriod], observations: Iterable[Observation]
) -> dict[str, str]:
    """R3: tellen vier bruikbare gekozen kwartalen niet binnen de marge op tot het bruikbare
    gekozen jaar, dan zijn de kwartalen van dat jaar conflicterend: per kwartaallabel de
    reden. De marge is de som van de halve afrondingseenheden van de vijf waarden
    (`Observation.rounding`); een verschil gelijk aan de marge sluit aan, een marge die niet
    te berekenen is niet. Het jaar blijft
    staan; geen correctie. Zonder vier bruikbare kwartalen geen toets."""
    calendar = tuple(calendar)
    observations = [o for o in observations if o.concept == concept.key]
    usable: dict[tuple[str, str], tuple[Decimal, Decimal | None]] = {}
    for p in calendar:
        if p.kind not in ("boekjaar", "kwartaal"):
            continue
        result = _assess(concept, p, observations)
        if result.status == "beschikbaar" and isinstance(result.value, Decimal):
            rounding = next(
                o.rounding
                for o in observations
                if o.chosen and _matches(o, p) and o.value == result.value
            )
            usable[p.kind, p.label] = (result.value, rounding)
    conflicts: dict[str, str] = {}
    for year in (p for p in calendar if p.kind == "boekjaar"):
        quarters = [
            q
            for q in calendar
            if q.kind == "kwartaal" and year.start <= q.start and q.end <= year.end
        ]
        annual = usable.get(("boekjaar", year.label))
        found = [usable[key] for q in quarters if (key := ("kwartaal", q.label)) in usable]
        if len(quarters) != _QUARTERS or len(found) != _QUARTERS or annual is None:
            continue
        total = sum((value for value, _ in found), Decimal(0))
        margin = _margin([annual[1], *(rounding for _, rounding in found)])
        if margin is None:
            reason = (
                f"kwartalen tellen op tot {total}, boekjaar {year.label} is {annual[0]}; "
                "marge niet te berekenen met de precisie van deze waarden"
            )
        elif abs(total - annual[0]) <= margin:
            continue
        else:
            reason = (
                f"kwartalen tellen op tot {total}, boekjaar {year.label} is {annual[0]}, "
                f"verschil {total - annual[0]}, marge {margin:f}"
            )
        conflicts |= {q.label: reason for q in quarters}
    return conflicts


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


def _source_problems(concept: Concept, observation: Observation) -> list[str]:
    """R1 en R2: een onbevestigde leveranciersnul en een teken dat niet bij het begrip past;
    een gerapporteerde ESEF-nul is geen leveranciersnul. Daarnaast een controleblokkade
    zonder documentonderbouwing (esef-leidend-2)."""
    problems: list[str] = []
    if observation.blocked and not observation.document_confirmed:
        problems += observation.blocked
    value = observation.value
    if not isinstance(value, Decimal) or not value.is_finite():
        return problems
    if concept.sign == "niet-negatief" and value < 0:
        problems.append(_WRONG_SIGN)
    if (
        value == 0
        and observation.source == "leverancier"
        and not observation.document_confirmed
        and not observation.esef
        and not observation.derived
    ):
        problems.append(_SUPPLIER_ZERO)
    return problems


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
    problems += _source_problems(concept, observation)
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


def couple_financials(
    financials: Iterable[FinancialObservation], links: Iterable[PeriodLink]
) -> tuple[Observation, ...]:
    """Leverancierswaarden als waarnemingen voor de controle, via expliciete links.

    Een waarde zonder link telt niet mee. Een stroom krijgt de periode, een stand de
    einddatum. Een gelijke jaar- en kwartaalstand op dezelfde datum telt één keer, als
    jaarwaarneming. Kiezen en bevestigen horen hier niet: `chosen` en
    `document_confirmed` blijven onwaar.
    """
    periods = _link_periods(links)
    coupled: list[Observation] = []
    for financial in financials:
        period = periods.get((financial.period_kind, financial.provider_key))
        if period is None:
            continue
        stock = is_stock(financial.concept)
        coupled.append(
            Observation(
                financial.concept,
                financial.value,
                financial.unit,
                financial.currency,
                "leverancier",
                chosen=False,
                period=None if stock else period,
                on_date=period.end if stock else None,
                quarterly=financial.period_kind == "kwartaal",
            )
        )
    annual_stocks = {
        (o.concept, o.on_date, o.value, o.unit, o.currency)
        for o in coupled
        if o.on_date is not None and not o.quarterly
    }
    return tuple(
        o
        for o in coupled
        if not (
            o.quarterly
            and o.on_date is not None
            and (o.concept, o.on_date, o.value, o.unit, o.currency) in annual_stocks
        )
    )


def _link_periods(
    links: Iterable[PeriodLink],
) -> dict[tuple[FinancialPeriodKind, date], ReportingPeriod]:
    """Leveranciersperiode naar verslagperiode; weiger een dubbele of ongelijksoortige link."""
    periods: dict[tuple[FinancialPeriodKind, date], ReportingPeriod] = {}
    targets: set[tuple[PeriodKind, str]] = set()
    for link in links:
        source = (link.period_kind, link.provider_key)
        target = (link.period.kind, link.period.label)
        where = f"periodekoppeling {link.period_kind} {link.provider_key}"
        if link.period.kind != link.period_kind:
            raise ValueError(f"{where}: soort past niet bij {link.period.kind} {link.period.label}")
        if source in periods:
            raise ValueError(f"{where}: dubbele koppeling")
        if target in targets:
            raise ValueError(f"{where}: {link.period.kind} {link.period.label} is al gekoppeld")
        periods[source] = link.period
        targets.add(target)
    return periods


_CONCEPTS = {c.key: c for c in CATALOG}


def is_stock(key: str) -> bool:
    """Een stand (balanspost of aantal) telt op een datum, een stroom over een periode."""
    concept = _CONCEPTS.get(key)
    if concept is None:
        raise ValueError(f"onbekend begrip {key}")
    return bool(concept.periods.year_ends)


# --- Bevestiging met drie bronsoorten (F2.9, besluit 9) ---------------------------------

type _Target = ReportingPeriod | date
_SOURCE_ORDER: dict[SourceKind, int] = {"esef": 0, "eodhd": 1, "document": 2}
_CATALOG_ORDER = {c.key: index for index, c in enumerate(CATALOG)}


def document_value(observation: ManualObservation) -> SourceValue:
    """Een handmatige waarneming als documentwaarde, met haar vindplaats en betwiste waarde."""
    return SourceValue(
        "document",
        str(observation.id),
        FinancialObservation(
            observation.concept,
            observation.period_kind,
            observation.period_end,
            observation.value,
            observation.unit,
            observation.currency,
            observation.location,
            period_start=observation.period_start,
        ),
        observation.disputed,
    )


def confirm(
    calendar: Iterable[FiscalPeriod],
    values: Iterable[SourceValue],
    manual: Iterable[ManualObservation] = (),
    checks: Iterable[FilingCheck] = (),
    filing_ends: Mapping[str, date] | None = None,
) -> ConfirmationResult:
    """Per begrip en periode of datum één bevestigingsstatus; niets wordt gekozen.

    EODHD koppelt via de EODHD-sleutel van de kalender (dezelfde regels als
    `couple_financials`); een periode zonder sleutel koppelt op haar einde (`_eodhd_links`).
    ESEF koppelt op de echte datums: een stroom aan het boekjaar met precies
    dezelfde begin- en einddatum, een stand aan het einde van een vastgelegde periode. Een
    handmatige waarneming (`manual`, bronsoort document) koppelt ook op de echte datums: een
    stroom aan de periode met dezelfde soort, begin en einde, een stand aan het einde van
    een vastgelegde periode; een ingetrokken waarneming telt niet mee. Een waarde zonder
    passende periode telt niet mee en staat in `uncoupled`. Gelijk is numeriek gelijk met
    dezelfde eenheid en valuta, zonder afrondingsmarge.

    Met een ESEF-waarde geldt esef-leidend-2 (zie de module); `checks` zijn de
    rekencontroles van de geselecteerde filings, gekoppeld op begin en einde, en
    `filing_ends` het periode-einde per filing-ID (`ReportReference.period_end`), voor een
    herpresentatie.
    """
    calendar = tuple(calendar)
    checks = tuple(checks)
    ends = dict(filing_ends or {})
    values = tuple(values)
    links = _link_periods(_eodhd_links(calendar, values))
    periods = {(p.kind, p.start, p.end): p.period for p in calendar}
    period_ends = {p.end for p in calendar}
    groups: dict[tuple[str, _Target], list[SourceValue]] = {}
    uncoupled: list[SourceValue] = []
    documents = [
        document_value(o) for o in manual if o.withdrawn_at is None and o.concept in _CONCEPTS
    ]
    for value in (*values, *documents):
        observation = value.observation
        stock = is_stock(observation.concept)  # een onbekend begrip is een fout
        target: _Target | None
        if value.source == "eodhd":
            period = links.get((observation.period_kind, observation.provider_key))
            target = period.end if period is not None and stock else period
        elif observation.period_start is None:
            target = observation.provider_key if observation.provider_key in period_ends else None
        else:
            # ESEF levert alleen jaarstromen; een documentstroom houdt haar eigen soort.
            kind = observation.period_kind if value.source == "document" else "boekjaar"
            target = periods.get((kind, observation.period_start, observation.provider_key))
        if target is None:
            uncoupled.append(value)
        else:
            groups.setdefault((observation.concept, target), []).append(value)
    order = sorted(groups, key=_combination_order)
    confirmations = [
        _confirmation(concept, target, groups[concept, target], checks, ends)
        for concept, target in order
    ]
    return ConfirmationResult(tuple(confirmations), tuple(sorted(uncoupled, key=_value_order)))


EODHD_KEY_DAYS = 7  # een boekjaar van 52 of 53 weken eindigt hooguit 7 dagen van 31 december


def _eodhd_links(
    calendar: tuple[FiscalPeriod, ...], values: tuple[SourceValue, ...]
) -> list[PeriodLink]:
    """De EODHD-koppelingen van de kalender: de vastgelegde sleutels, aangevuld op de einddatum.

    Een vastgelegde EODHD-sleutel gaat altijd voor. Een periode zonder sleutel krijgt de
    EODHD-sleutel van dezelfde soort uit `values` die hooguit `EODHD_KEY_DAYS` dagen van haar
    einde ligt, alleen als precies één sleutel zo dichtbij ligt (een vastgelegde sleutel telt
    daarbij mee), die sleutel niet al vastgelegd bij een periode hoort en ook bij geen andere
    periode zonder sleutel past. Er wordt niets opgeslagen.
    """
    explicit = [
        PeriodLink(p.kind, p.eodhd_key, p.period) for p in calendar if p.eodhd_key is not None
    ]
    taken = {(link.period_kind, link.provider_key) for link in explicit}
    keys = {
        (v.observation.period_kind, v.observation.provider_key)
        for v in values
        if v.source == "eodhd"
    }
    candidates = {
        p.period: [
            (kind, key)
            for kind, key in keys
            if kind == p.kind and abs((key - p.end).days) <= EODHD_KEY_DAYS
        ]
        for p in calendar
        if p.eodhd_key is None
    }
    wanted = Counter(key for found in candidates.values() for key in found)
    derived = [
        PeriodLink(kind, key, period)
        for period, found in candidates.items()
        if len(found) == 1
        for kind, key in found
        if (kind, key) not in taken and wanted[kind, key] == 1
    ]
    return [*explicit, *derived]


def _value_order(value: SourceValue) -> tuple[int, int, date, str, str]:
    observation = value.observation
    return (
        _CATALOG_ORDER[observation.concept],
        _SOURCE_ORDER[value.source],
        observation.provider_key,
        value.origin,
        observation.source_path,
    )


def _combination_order(combination: tuple[str, _Target]) -> tuple[int, date, str]:
    """Catalogusvolgorde, dan chronologisch; bij gelijk einde het boekjaar vóór het kwartaal."""
    concept, target = combination
    if isinstance(target, ReportingPeriod):
        return _CATALOG_ORDER[concept], target.end, target.kind
    return _CATALOG_ORDER[concept], target, ""


def _key(value: SourceValue) -> tuple[Decimal, str, str | None]:
    observation = value.observation
    return observation.value, observation.unit, observation.currency


def _confirmation(
    concept: str,
    target: _Target,
    values: list[SourceValue],
    checks: tuple[FilingCheck, ...],
    filing_ends: Mapping[str, date],
) -> Confirmation:
    """Esef-leidend-2 voor één combinatie. De ESEF-waarden staan op periode-einde van hun
    filing, de laatste eerst: bij `leidend` en `bevestigd` staat de getelde waarde vooraan."""

    def order(value: SourceValue) -> tuple[int, int, str, str]:
        end = filing_ends.get(value.origin, date.min) if value.source == "esef" else date.min
        return (
            _SOURCE_ORDER[value.source],
            -end.toordinal(),
            value.origin,
            value.observation.source_path,
        )

    values = sorted(values, key=order)
    period = target if isinstance(target, ReportingPeriod) else None
    on_date = None if isinstance(target, ReportingPeriod) else target
    if not any(v.source == "esef" for v in values):  # zonder ESEF: de regels van F2.9
        if len({_key(v) for v in values}) > 1:
            return Confirmation(
                concept, period, on_date, "conflict", tuple(values), _conflict_reason(values)
            )
        kinds = {v.source for v in values}
        status: ConfirmationStatus = "bevestigd" if len(kinds) > 1 else "één bron"
        yearly = any(v.observation.period_kind == "boekjaar" for v in values)
        if kinds == {"eodhd"} and yearly:
            status = "leidend"  # een EODHD-jaarwaarde zonder andere bron telt (esef-leidend-2)
        elif kinds == {"document"} and yearly:
            status = "leidend"  # een documentjaar zonder andere bron telt (esef-leidend-5)
        return Confirmation(concept, period, on_date, status, tuple(values))
    esef = [v for v in values if v.source == "esef"]
    documents = [v for v in values if v.source == "document"]
    counted = _counted(esef, filing_ends)
    origins = {v.origin for v in (counted or esef)}
    relevant = _period_checks(concept, target, checks)
    blocking = [c for c in relevant if c.blocks and c.report_id in origins]
    lead = (counted or esef)[0]
    supported = any(_key(v) == _key(lead) for v in documents)
    blocked = "; ".join(c.describe() for c in blocking) if blocking and not supported else None
    restated = _restatement(esef, lead, filing_ends) if counted is not None else None
    if counted is None or any(_key(v) != _key(lead) for v in documents):
        return Confirmation(
            concept,
            period,
            on_date,
            "conflict",
            tuple(values),
            _conflict_reason([*(counted or esef), *documents]),
            notice=restated,
            checks=relevant,
            blocked=blocked,
            counted=tuple(sorted(origins)) if counted is not None else (),
        )
    others = [v for v in values if v.source == "eodhd" and _key(v) != _key(lead)]
    informative = (
        "EODHD wijkt af, informatief: "
        + ", ".join(f"{v.observation.period_kind} {_show(v)}" for v in others)
        + f"; ESEF {_show(lead)} telt"
        if others
        else None
    )
    notice = "; ".join(n for n in (restated, informative) if n is not None) or None
    second = any(v.source != "esef" and _key(v) == _key(lead) for v in values)
    return Confirmation(
        concept,
        period,
        on_date,
        "bevestigd" if second else "leidend",
        tuple(values),
        notice=notice,
        checks=relevant,
        blocked=blocked,
        counted=tuple(sorted(origins)),
    )


def _counted(esef: list[SourceValue], filing_ends: Mapping[str, date]) -> list[SourceValue] | None:
    """De ESEF-waarden die tellen, in de volgorde van `_confirmation`: alle bij één waarde;
    bij een herpresentatie alleen die van de filing(s) over de laatste verslagperiode, ook
    als een oudere filing dezelfde waarde geeft. None als dat
    niet eenduidig is: een filing zonder bekend periode-einde, of verschillende waarden bij
    het laatste periode-einde. `reports()` houdt per periode-einde één filing over; dat
    laatste is dus één filing die zichzelf tegenspreekt."""
    if len({_key(v) for v in esef}) == 1:
        return esef
    if any(v.origin not in filing_ends for v in esef):
        return None
    latest = max(filing_ends[v.origin] for v in esef)
    newest = [v for v in esef if filing_ends[v.origin] == latest]
    if len({_key(v) for v in newest}) > 1:
        return None
    return newest


def _restatement(
    esef: list[SourceValue], lead: SourceValue, filing_ends: Mapping[str, date]
) -> str | None:
    """De melding bij een herpresentatie: elke filing met haar waarde, en welke telt."""
    if len({_key(v) for v in esef}) == 1:
        return None
    shown = ", ".join(
        f"filing {v.origin} {_show(v)} (verslagperiode tot {filing_ends[v.origin]})" for v in esef
    )
    return (
        f"herpresentatie: {shown}; filing {lead.origin} telt, want die gaat over de laatste "
        "verslagperiode"
    )


def _period_checks(
    concept: str, target: _Target, checks: Iterable[FilingCheck]
) -> tuple[FilingCheck, ...]:
    """De controles over deze combinatie: alleen omzet en brutomarge, op begin en einde."""
    if concept not in CHECKED_CONCEPTS or not isinstance(target, ReportingPeriod):
        return ()
    return tuple(c for c in checks if (c.start, c.end) == (target.start, target.end))


def _show(value: SourceValue) -> str:
    observation = value.observation
    return f"{observation.value} {observation.currency or observation.unit}"


def _conflict_reason(values: list[SourceValue]) -> str:
    """De verschillende waarden met hun vindplaats: tussen bronnen of binnen één bron."""
    mixed = len({(v.observation.unit, v.observation.currency) for v in values}) > 1

    def show(value: SourceValue) -> str:
        observation = value.observation
        if not mixed:
            return str(observation.value)
        return f"{observation.value} {observation.currency or observation.unit}"

    by_source = {kind: [v for v in values if v.source == kind] for kind in _SOURCE_ORDER}
    esef, eodhd, documents = by_source["esef"], by_source["eodhd"], by_source["document"]
    reasons = ["eenheid of valuta verschilt"] if mixed else []
    within = False
    if len({_key(v) for v in esef}) > 1:
        within = True
        reasons.append("herpresentatie: " + ", ".join(f"filing {v.origin} {show(v)}" for v in esef))
    if len({_key(v) for v in eodhd}) > 1:
        within = True
        reasons.append(
            "eodhd verschilt: " + ", ".join(f"{v.observation.period_kind} {show(v)}" for v in eodhd)
        )
    if len({_key(v) for v in documents}) > 1:
        within = True
        reasons.append(
            "document verschilt: "
            + ", ".join(f"waarneming {v.origin} {show(v)}" for v in documents)
        )
    present = [found for found in by_source.values() if found]
    if len(present) > 1 and not within:
        reasons.append(", ".join(f"{found[0].source} {show(found[0])}" for found in present))
    return "; ".join(reasons)


# --- Keuze en snapshot (F2.9) ------------------------------------------------------------


def current_choices(
    choices: Iterable[Choice],
    manual: Iterable[ManualObservation],
    calendar: Iterable[FiscalPeriod],
) -> dict[CombinationKey, CurrentChoice]:
    """Per combinatie de laatste niet-ingetrokken keuze; `choices` staat oudste eerst.

    De actuele keuze is vervallen en telt niet als zij een inmiddels ingetrokken handmatige
    waarneming kiest, of als de actuele kalender geen periode met haar soort en label heeft
    met hetzelfde einde en, bij een stroom, hetzelfde begin. Een eerdere keuze neemt haar
    plaats niet in.
    """
    withdrawn = {str(o.id) for o in manual if o.withdrawn_at is not None}
    periods = {(p.kind, p.label): p for p in calendar}
    current: dict[CombinationKey, Choice] = {}
    for choice in choices:
        if choice.withdrawn_at is None:
            current[choice.concept, choice.target] = choice

    def expired(choice: Choice) -> bool:
        if choice.source == "document" and choice.origin in withdrawn:
            return True
        period = periods.get((choice.period_kind, choice.period_label))
        return (
            period is None
            or period.end != choice.period_end
            or (choice.period_start is not None and period.start != choice.period_start)
        )

    return {key: CurrentChoice(choice, expired(choice)) for key, choice in current.items()}


def with_choices(
    result: ConfirmationResult, current: Mapping[CombinationKey, CurrentChoice]
) -> ConfirmationResult:
    """De bevestiging naast de actuele keuzes: wijkt een bronwaarde nu af van de gekozen
    waarde, dan is de combinatie een conflict. Een import verandert de keuze niet; een
    vervallen keuze telt niet. Naast een ESEF-waarde is EODHD informatief: alleen ESEF en
    documentwaarden tellen voor die vergelijking."""

    def show(value: Decimal, currency: str | None, unit: str) -> str:
        return f"{value} {currency or unit}"

    confirmations: list[Confirmation] = []
    for item in result.confirmations:
        found = current.get((item.concept, item.period or _on_date(item)))
        if found is None or found.expired or item.status == "conflict":
            confirmations.append(item)
            continue
        choice = found.choice
        chosen = (choice.value, choice.unit, choice.currency)
        if all(_key(v) == chosen for v in _decisive(item)):
            confirmations.append(item)
            continue
        now = ", ".join(
            f"{v.source} {show(v.observation.value, v.observation.currency, v.observation.unit)}"
            for v in item.values
        )
        reason = (
            f"gekozen {choice.source} {show(choice.value, choice.currency, choice.unit)}; nu {now}"
        )
        confirmations.append(replace(item, status="conflict", reason=reason))
    return replace(result, confirmations=tuple(confirmations))


def _decisive(item: Confirmation) -> tuple[SourceValue, ...]:
    """De bronwaarden die tellen: naast een ESEF-waarde is EODHD informatief, en bij een
    herpresentatie telt alleen de ESEF-waarde vooraan (de laatste verslagperiode)."""
    if any(v.source == "esef" for v in item.values):
        lead = _key(item.values[0])
        return tuple(
            v
            for v in item.values
            if v.source == "document" or (v.source == "esef" and _key(v) == lead)
        )
    return item.values


def _target(item: Confirmation | SnapshotValue) -> ReportingPeriod | date:
    return item.period if item.period is not None else _on_date(item)


def snapshot_values(
    confirmations: Iterable[Confirmation], current: Mapping[CombinationKey, CurrentChoice]
) -> tuple[SnapshotValue, ...]:
    """Wat een snapshot opneemt: per combinatie de actuele keuze, anders de automatisch
    bruikbare waarde (`Confirmation.automatic`). Een conflict, een controleblokkade of één
    bron zonder keuze komt er niet in."""
    found: dict[CombinationKey, Confirmation] = {(c.concept, _target(c)): c for c in confirmations}
    values = [
        _chosen_value(item.choice, found.get(key))
        for key, item in current.items()
        if not item.expired and key[0] in _CONCEPTS
    ]
    values += [
        _confirmed_value(confirmation)
        for key, confirmation in found.items()
        if confirmation.automatic and (key not in current or current[key].expired)
    ]
    return tuple(sorted(values, key=lambda v: _combination_order((v.concept, _target(v)))))


# AD.AS: EODHD gebruikt hier kalenderlabels. Vergelijk met het overeenkomstige
# Ahold-kwartaaleinde (Q4 2025, toelichting 8 en Q3 2026, toelichting 7).
_AHOLD_PUBLISHED_SHARES = {
    date(2025, 12, 31): Decimal(886_877_259),
    date(2026, 9, 30): Decimal(865_173_863),
}


def reference_shares_issue(value: SourceValue) -> str | None:
    """Een gecontroleerde EODHD-kwartaalstand telt binnen 0,5% van de gepubliceerde stand."""
    if value.provider_code != "AD.AS":
        return None
    row = value.observation
    published = _AHOLD_PUBLISHED_SHARES.get(row.provider_key)
    if published is None:
        return None
    difference = abs(row.value - published) / published
    if difference <= Decimal("0.005"):
        return None
    return (
        f"EODHD-kwartaalstand {row.provider_key} ({row.value:.0f}) wijkt {difference:.4%} "
        f"af van de gepubliceerde stand ({published}); importeer gecorrigeerde fundamentals."
    )


def snapshot_observations(
    values: Iterable[SnapshotValue],
    current: Mapping[CombinationKey, CurrentChoice],
    checks: Iterable[FilingCheck] = (),
    rounding: EsefRounding | None = None,
) -> tuple[Observation, ...]:
    """De opgenomen waarden als gekozen waarnemingen voor `check_completeness`.

    `document_confirmed` komt van de opgenomen waarde: alleen een gelijke actieve
    documentwaarde draagt haar. Een ESEF-waarde telt via haar eigen bronregel; een
    mislukte of foute controle uit `checks` over haar periode van een filing die de waarde
    draagt, maakt haar zonder documentwaarde ongeldig, ook als een keuze haar draagt en de
    actuele bevestiging geen ESEF-waarde meer heeft. Een automatisch opgenomen waarde van
    alleen EODHD is een leidende jaarwaarde (`leading`). Een gekozen EODHD-waarde telt
    alleen als een documentwaarde gelijk was. Bij een keuze beslist alleen de gekozen bron
    uit `current`; de andere dragende bronnen staan er voor de herkomst. `rounding` geeft de
    afronding van ESEF-feiten, voor de marge van R3 (`value_rounding`). Een afgeleide nul
    (esef-leidend-4) telt als nul, zonder afronding en zonder controle van haar bronnen: die
    zijn al getoetst toen zij werd afgeleid.
    """
    checks = tuple(checks)
    observations: list[Observation] = []
    for value in values:
        if value.origin == "afgeleid":
            observations.append(
                Observation(
                    value.concept,
                    value.value,
                    value.unit,
                    value.currency,
                    "leverancier",
                    chosen=True,
                    period=value.period,
                    on_date=value.on_date,
                    leading=True,
                    derived=True,
                )
            )
            continue
        kinds = _deciding_sources(value, current)
        document, esef = "document" in kinds, "esef" in kinds
        filings = {s.origin for s in value.sources if s.source == "esef"}
        blocking = [
            c
            for c in _period_checks(value.concept, _target(value), checks)
            if c.blocks and c.report_id in filings
        ]
        observations.append(
            Observation(
                value.concept,
                value.value,
                value.unit,
                value.currency,
                "document" if document else "leverancier",
                chosen=True,
                period=value.period,
                on_date=value.on_date,
                document_confirmed=value.document_confirmed,
                conflicting=value.origin == "keuze" and not document and not esef,
                esef=esef,
                blocked=tuple(c.describe() for c in blocking) if esef else (),
                leading=value.origin == "bevestigd" and kinds == {"eodhd"},
                rounding=value_rounding(value, kinds, rounding or {}),
            )
        )
    return tuple(observations)


# --- Jaarsom van EODHD-kwartalen (esef-leidend-3 en -4) ---------------------------------

# De halve afrondingseenheid van een ESEF-feit, per (filing-ID, bronpad zonder filing-ID):
# 0,5·10^(-decimals), zonder `decimals` nul, None als ze niet te berekenen is
# (`normalization.esef_rounding`). Een automatische documentwaarde (esef-leidend-5) staat er
# onder (waarneming-ID, `DOCUMENT_ROUNDING`): de helft van het laatste getoonde cijfer maal
# de schaal.
type EsefRounding = Mapping[tuple[str, str], Decimal | None]
DOCUMENT_ROUNDING = "document"
EODHD_ROUNDING = Decimal(500_000)  # EODHD levert bedragen afgerond op miljoenen
# De feiten in een bronpad van een som (" + ") of een verschil (" - ") van ESEF-feiten.
_PATH_PARTS = re.compile(r" [+-] ")


def document_rounding(manual: Iterable[ManualObservation]) -> dict[tuple[str, str], Decimal | None]:
    """De afronding van de automatische documentwaarden (esef-leidend-5), onder de sleutel
    die `source_rounding` leest; een handmatige documentwaarde staat er niet in (nul)."""
    return {
        (str(o.id), DOCUMENT_ROUNDING): half_unit(o.figure.shown, o.figure.scale)
        for o in manual
        if o.figure is not None
    }


def source_rounding(source: SnapshotSource, esef: EsefRounding) -> Decimal | None:
    """De halve afrondingseenheid van één bronwaarde: EODHD 0,5·10⁶, een automatische
    documentwaarde volgens haar getoonde tekst en schaal, een handmatige documentwaarde nul
    (geen bekende precisie, dus exact), ESEF volgens `decimals`; bij een som of verschil van
    feiten de som, een onbekend feit nul. None als ze niet te berekenen is."""
    if source.source == "eodhd":
        return EODHD_ROUNDING
    if source.source == "document":
        return esef.get((source.origin, DOCUMENT_ROUNDING), Decimal(0))
    rest = source.source_path.removeprefix(f"{source.origin} ")
    parts = _PATH_PARTS.split(rest)
    return _margin(esef.get((source.origin, part), Decimal(0)) for part in parts)


def value_rounding(
    value: SnapshotValue, kinds: set[SourceKind], esef: EsefRounding
) -> Decimal | None:
    """De afronding van een opgenomen waarde: de kleinste van de beslissende bronnen; None
    als er één niet te berekenen is."""
    found = [source_rounding(s, esef) for s in value.sources if s.source in kinds]
    known = [r for r in found if r is not None]
    return None if len(known) != len(found) else min(known, default=Decimal(0))


def _margin(roundings: Iterable[Decimal | None]) -> Decimal | None:
    """De som van halve afrondingseenheden (keuze 3); None als er één niet te berekenen is
    of de som niet (decimal: Overflow)."""
    found = list(roundings)
    known = [r for r in found if r is not None]
    if len(known) != len(found):
        return None
    try:
        return sum(known, Decimal(0))
    except ArithmeticError:
        return None


def with_annual_sum(  # noqa: PLR0913 — de invoer blijft expliciet
    result: ConfirmationResult,
    current: Mapping[CombinationKey, CurrentChoice],
    calendar: Iterable[FiscalPeriod],
    *,
    reference_date: date,
    checks: Iterable[FilingCheck] = (),
    rounding: EsefRounding | None = None,
) -> ConfirmationResult:
    """Bronregels esef-leidend-4 en -5: de jaarsom van EODHD- of documentkwartalen, met
    nulkwartalen.

    Een kwartaalstroom met alleen een EODHD-waarde in een boekjaar dat vóór
    `reference_date` eindigt, wordt `leidend` als

    - het boekjaar een jaarwaarde heeft die in een nieuw snapshot telt (de actuele keuze,
      anders de automatische waarde, met dezelfde validatie als het snapshot), gedragen door
      een ESEF- of documentwaarde of een keuze voor zo'n waarde (het jaaranker);
    - elk van de vier kalenderkwartalen van dat boekjaar alleen een bruikbare EODHD-waarde
      heeft: geen actuele of bewaarde keuze, geen tweede bron en geen conflict; en geen twee
      van die vier gelijk zijn (esef-leidend-3);
    - óf, bij een begrip met teken `niet-negatief`, elk kwartaal zo'n EODHD-waarde of
      helemaal geen waarde (en geen keuze) heeft, en minstens één geen waarde: dan is elk
      kwartaal zonder waarde `afgeleid` met waarde nul, en mogen aanwezige kwartalen gelijk
      zijn (esef-leidend-4);
    - de som van de aanwezige kwartalen binnen de marge ligt: de afronding van de jaarwaarde
      plus 0,5·10⁶ per aanwezig kwartaal; zonder aanwezige kwartalen is de som nul. Een
      verschil gelijk aan de marge sluit aan; een marge die niet te berekenen is, niet.

    Esef-leidend-5: met dezelfde voorwaarden tellen documentkwartalen, vóór de EODHD-kwartalen.
    Elk kwartaal heeft één documentwaarde zonder ESEF-waarde (een afwijkende EODHD-waarde
    mag; die is dan informatief), of bij een niet-negatief begrip helemaal geen waarde, en
    minstens één kwartaal heeft een documentwaarde. De marge is de afronding van de jaarwaarde
    plus die van elk documentkwartaal (`source_rounding`). Dan worden ze `leidend` (een
    `bevestigd` kwartaal blijft dat), met de documentwaarde vooraan.

    Esef-leidend-6, daarna: per kwartaal de beste waarde (`bevestigd`, anders één
    documentwaarde, anders één bruikbare EODHD-waarde; zonder keuze), minstens één uit een
    document. Het jaaranker mag dan ook een `leidend` EODHD-jaar zijn. Sluit de som binnen de
    afronding van het jaar plus die van elke kwartaalwaarde, dan blijft een `bevestigd`
    kwartaal dat en worden de andere `leidend` met de beste waarde vooraan.

    De melding noemt som, jaarwaarde, verschil en marge, en dat de jaarsom het totaal bewijst
    of dat de ontbrekende kwartalen daaruit nul volgen. In alle andere gevallen blijft alles
    zoals het was; er wordt niets gekozen."""
    calendar = tuple(calendar)
    checks = tuple(checks)
    esef = rounding or {}
    found = {(c.concept, _target(c)): c for c in result.confirmations}
    # Ook een bewaarde keuze voor een kwartaal met hetzelfde label en andere datums telt.
    chosen = {(c.choice.concept, c.choice.period_label) for c in current.values()}
    upgraded: dict[CombinationKey, Confirmation] = {}
    for concept in CATALOG:
        if not _with_quarters(concept):
            continue
        for year in (p for p in calendar if p.kind == "boekjaar" and p.end < reference_date):
            quarters = [
                q
                for q in calendar
                if q.kind == "kwartaal" and year.start <= q.start and q.end <= year.end
            ]
            documents = _document_amounts(concept, quarters, found, current, chosen, esef)
            amounts = _quarter_amounts(concept, quarters, found, current, chosen)
            mixed = _mixed_amounts(concept, quarters, found, current, chosen, esef)
            if amounts is None and documents is None and mixed is None:
                continue
            found_anchor = _annual_anchor(
                concept, year.period, found, current, calendar, checks, esef
            )
            if found_anchor is None:
                continue
            anchor, independent = found_anchor
            summed: dict[CombinationKey, Confirmation] = {}
            if independent and documents is not None:
                summed = _documents_summed(concept, year.label, documents, anchor)
            if independent and not summed and amounts is not None:
                summed = _summed(concept, year.label, amounts, anchor)
            if not summed and mixed is not None:
                summed = _mixed_summed(concept, year.label, mixed, anchor)
            upgraded |= summed
    if not upgraded:
        return result
    kept = [c for c in result.confirmations if (c.concept, _target(c)) not in upgraded]
    return replace(
        result,
        confirmations=tuple(
            sorted(
                [*kept, *upgraded.values()],
                key=lambda c: _combination_order((c.concept, _target(c))),
            )
        ),
    )


_GROSS_DEBT = "bruto_schuld_zonder_leases"
_GROSS_DEBT_TOTAL = "bruto_schuld_totaal"
_LEASES = "leaseverplichtingen"


def with_gross_debt(
    result: ConfirmationResult,
    current: Mapping[CombinationKey, CurrentChoice],
    calendar: Iterable[FiscalPeriod],
    *,
    checks: Iterable[FilingCheck] = (),
) -> ConfirmationResult:
    """Bruto schuld zonder leases als afleiding (bruto-schuld-grote-jaarverslagen).

    Alleen op het einde van een boekjaar waar `bruto_schuld_zonder_leases` ontbreekt (geen
    bronwaarde en geen keuze) en waar `bruto_schuld_totaal` en `leaseverplichtingen` allebei
    tellen zoals in een nieuw snapshot (`_counted_value`). Elk van beide moet tellen uit een
    EODHD-jaarwaarde alleen: in EUR, zonder keuze en zonder dat een document- of ESEF-waarde
    haar pas bruikbaar maakt (zoals een leveranciersnul). Beide jaarwaarden komen uit dezelfde
    levering en hebben dezelfde balansdatum. Dan is de waarde het verschil: status `afgeleid`,
    als `derived` die twee EODHD-jaarwaarden (eerst het totaal) en een melding met beide en de
    formule. Een gelijke tweede bron naast EODHD verandert de waarde niet en mag. Anders, of
    bij een negatief verschil, volgt geen afleiding maar een melding met reden in `notices`.
    Telt maar een van beide, dan alleen een melding als die ene uit een document of keuze telt.
    Elke andere combinatie blijft zoals ze was."""
    calendar, checks = tuple(calendar), tuple(checks)
    found = {(c.concept, _target(c)): c for c in result.confirmations}
    added: list[Confirmation] = []
    notices = list(result.notices)
    for day in sorted({p.end for p in calendar if p.kind == "boekjaar"}):
        key: CombinationKey = (_GROSS_DEBT, day)
        if key in found or key in current:
            continue
        total = _counted_value((_GROSS_DEBT_TOTAL, day), found, current, calendar, checks)
        leases = _counted_value((_LEASES, day), found, current, calendar, checks)
        if total is None or leases is None:
            # MA3: telt alleen het totaal of alleen de leases, dan blijft het begrip
            # ontbrekend; komt die ene waarde uit een document of keuze, dan een melding.
            missing, single = (_GROSS_DEBT_TOTAL, leases) if total is None else (_LEASES, total)
            alone = None if single is None else _yearly_alone(single, found, calendar, checks)
            if isinstance(alone, str):
                notices.append((key, f"niet afgeleid: {missing} telt niet; {alone}"))
            continue
        difference = total.value - leases.value
        formula = (
            f"{_GROSS_DEBT_TOTAL} {total.value} EUR - {_LEASES} {leases.value} EUR "
            f"= {difference} EUR"
        )
        pair, reason = _gross_debt_sources(total, leases, found, calendar, checks)
        if reason is None and difference < 0:
            reason = "het verschil is negatief"
        if pair is None or reason is not None:
            notices.append((key, f"niet afgeleid: {formula}; {reason}"))
            continue
        added.append(
            Confirmation(
                _GROSS_DEBT,
                None,
                day,
                "afgeleid",
                (),
                notice=f"afgeleid: {formula} (EODHD-levering {pair[0].origin})",
                derived=pair,
                value=difference,
            )
        )
    if not added and len(notices) == len(result.notices):
        return result
    return replace(
        result,
        confirmations=tuple(
            sorted(
                [*result.confirmations, *added],
                key=lambda c: _combination_order((c.concept, _target(c))),
            )
        ),
        notices=tuple(notices),
    )


def _counted_value(
    key: CombinationKey,
    found: Mapping[CombinationKey, Confirmation],
    current: Mapping[CombinationKey, CurrentChoice],
    calendar: tuple[FiscalPeriod, ...],
    checks: tuple[FilingCheck, ...],
) -> SnapshotValue | None:
    """De waarde die een nieuw snapshot voor `key` bruikbaar opneemt: de actuele keuze,
    anders de automatische waarde, met dezelfde validatie als het snapshot; anders None."""
    chosen = current.get(key)
    confirmation = found.get(key)
    if chosen is not None and not chosen.expired:
        taken, choices = _chosen_value(chosen.choice, confirmation), {key: chosen}
    elif confirmation is not None and confirmation.automatic:
        taken, choices = _confirmed_value(confirmation), {}
    else:
        return None
    problems, _, _ = _taken_problems(taken, choices, calendar, checks)
    return taken if problems == [] else None


def _gross_debt_sources(
    total: SnapshotValue,
    leases: SnapshotValue,
    found: Mapping[CombinationKey, Confirmation],
    calendar: tuple[FiscalPeriod, ...],
    checks: tuple[FilingCheck, ...],
) -> tuple[tuple[SnapshotSource, SnapshotSource] | None, str | None]:
    """De EODHD-jaarwaarden van totaal en leases waaruit de afleiding volgt, of de reden
    waarom die er niet zijn: een keuze, geen EODHD-jaarwaarde, geen EUR, een waarde die
    alleen dankzij een document of ESEF telt, twee leveringen of twee balansdatums."""
    yearly: list[list[SourceValue]] = []
    for value in (total, leases):
        alone = _yearly_alone(value, found, calendar, checks)
        if isinstance(alone, str):
            return None, alone
        yearly.append(alone)
    totals, lease_values = yearly
    same_delivery = [
        (t, lease) for t in totals for lease in lease_values if t.origin == lease.origin
    ]
    if not same_delivery:
        return None, "de waarden komen uit verschillende EODHD-leveringen"
    same_date = [
        (t, lease)
        for t, lease in same_delivery
        if t.observation.provider_key == lease.observation.provider_key
    ]
    if not same_date:
        return None, "de waarden hebben verschillende balansdatums"
    pair = same_date[0]
    return (_snapshot_source(pair[0]), _snapshot_source(pair[1])), None


def _yearly_alone(
    value: SnapshotValue,
    found: Mapping[CombinationKey, Confirmation],
    calendar: tuple[FiscalPeriod, ...],
    checks: tuple[FilingCheck, ...],
) -> list[SourceValue] | str:
    """De EODHD-jaarwaarden waarmee `value` op zichzelf telt, of de reden waarom er geen is."""
    if value.origin == "keuze":
        return f"{value.concept} telt uit een keuze"
    if value.currency != "EUR":
        return f"{value.concept} is niet in EUR"
    candidates = [
        v
        for v in found[value.concept, _target(value)].values
        if v.source == "eodhd"
        and v.observation.period_kind == "boekjaar"
        and v.observation.value == value.value
    ]
    if not candidates:
        return f"{value.concept} telt uit een document of ESEF, niet uit EODHD"
    alone = [v for v in candidates if _counts_alone(value, v, calendar, checks)]
    if not alone:
        return f"{value.concept} telt alleen dankzij een document of ESEF"
    return alone


def _snapshot_source(value: SourceValue) -> SnapshotSource:
    return SnapshotSource(
        value.source, value.origin, value.observation.source_path, value.observation.value
    )


def _counts_alone(
    taken: SnapshotValue,
    source: SourceValue,
    calendar: tuple[FiscalPeriod, ...],
    checks: tuple[FilingCheck, ...],
) -> bool:
    """De waarde telt ook met alleen deze EODHD-jaarwaarde als bron, zonder document of ESEF."""
    alone = replace(
        taken, origin="bevestigd", sources=(_snapshot_source(source),), document_confirmed=False
    )
    problems, _, _ = _taken_problems(alone, {}, calendar, checks)
    return problems == []


# Het jaaranker: de jaarwaarde, haar afronding (None: niet te berekenen) en haar bronwaarden.
type _Anchor = tuple[Decimal, Decimal | None, tuple[SnapshotSource, ...]]
# Per kwartaal de bevestiging met haar EODHD-waarde, of None met None: geen waarde.
type _QuarterAmounts = list[tuple[ReportingPeriod, Confirmation | None, Decimal | None]]


def _quarter_amounts(
    concept: Concept,
    quarters: list[FiscalPeriod],
    found: Mapping[CombinationKey, Confirmation],
    current: Mapping[CombinationKey, CurrentChoice],
    chosen: set[tuple[str, str]],
) -> _QuarterAmounts | None:
    """De vier kwartalen als ze voor de jaarsom in aanmerking komen: elk alleen een bruikbare
    EODHD-waarde en geen twee gelijk (esef-leidend-3), of bij een niet-negatief begrip elk
    zo'n waarde of helemaal geen waarde, minstens één zonder (esef-leidend-4). Een kwartaal
    met een keuze, ook een vervallen of bewaarde, komt nooit in aanmerking. Anders None."""
    if len(quarters) != _QUARTERS:
        return None
    amounts: _QuarterAmounts = []
    for q in quarters:
        if (concept.key, q.period) in current or (concept.key, q.label) in chosen:
            return None
        item = found.get((concept.key, q.period))
        amount = _eodhd_quarter(concept, q.period, item)
        if item is not None and amount is None:
            return None
        amounts.append((q.period, item, amount))
    values = [a for _, _, a in amounts if a is not None]
    if len(values) == _QUARTERS:
        return amounts if len(set(values)) == _QUARTERS else None
    return amounts if concept.sign == "niet-negatief" else None


# Per kwartaal de bevestiging met haar documentwaarde en de afronding daarvan, of None met
# None: geen waarde (esef-leidend-5).
type _DocumentAmounts = list[
    tuple[ReportingPeriod, Confirmation | None, tuple[Decimal, Decimal | None] | None]
]


def _document_amounts(  # noqa: PLR0913, PLR0917 — de invoer blijft expliciet
    concept: Concept,
    quarters: list[FiscalPeriod],
    found: Mapping[CombinationKey, Confirmation],
    current: Mapping[CombinationKey, CurrentChoice],
    chosen: set[tuple[str, str]],
    esef: EsefRounding,
) -> _DocumentAmounts | None:
    """De vier kwartalen als ze met documentwaarden voor de jaarsom in aanmerking komen
    (esef-leidend-5): elk één documentwaarde zonder ESEF-waarde, of bij een niet-negatief
    begrip helemaal geen waarde; minstens één met een documentwaarde. Een kwartaal met een
    keuze komt nooit in aanmerking. Anders None."""
    if len(quarters) != _QUARTERS:
        return None
    amounts: _DocumentAmounts = []
    for q in quarters:
        if (concept.key, q.period) in current or (concept.key, q.label) in chosen:
            return None
        item = found.get((concept.key, q.period))
        amount = _document_quarter(concept, q.period, item, esef)
        if item is not None and amount is None:
            return None
        amounts.append((q.period, item, amount))
    if all(a is None for _, _, a in amounts):
        return None
    if any(a is None for _, _, a in amounts) and concept.sign != "niet-negatief":
        return None
    return amounts


def _document_quarter(
    concept: Concept, period: ReportingPeriod, item: Confirmation | None, esef: EsefRounding
) -> tuple[Decimal, Decimal | None] | None:
    """De documentwaarde van een kwartaal met haar afronding: één bedrag van documenten,
    geen ESEF-waarde, niet geblokkeerd en geldig voor dit kwartaal; anders None."""
    if item is None or item.status not in ("één bron", "bevestigd", "conflict"):
        return None
    documents = [v for v in item.values if v.source == "document"]
    if not documents or any(v.source == "esef" for v in item.values) or item.blocked:
        return None
    if len({_key(v) for v in documents}) != 1:
        return None
    first = documents[0].observation
    if first.period_kind != "kwartaal":
        return None
    observation = Observation(
        concept.key,
        first.value,
        first.unit,
        first.currency,
        "document",
        chosen=True,
        period=period,
    )
    if _problems(concept, period, observation):
        return None
    roundings = [
        source_rounding(
            SnapshotSource("document", v.origin, v.observation.source_path, v.observation.value),
            esef,
        )
        for v in documents
    ]
    known = [r for r in roundings if r is not None]
    return first.value, min(known) if len(known) == len(roundings) else None


def _documents_summed(
    concept: Concept,
    year: str,
    amounts: _DocumentAmounts,
    anchor: _Anchor,
) -> dict[CombinationKey, Confirmation]:
    """De kwartalen die via de jaarsom van documentwaarden tellen (esef-leidend-5), als de
    aanwezige binnen de marge optellen tot het jaaranker: met een documentwaarde `leidend`
    (een `bevestigd` kwartaal blijft dat) met die waarde vooraan, zonder waarde `afgeleid`
    met waarde nul; anders niets. Een afwijkende EODHD-waarde is informatief."""
    annual, annual_rounding, annual_sources = anchor
    present = [a for _, _, a in amounts if a is not None]
    total = sum((value for value, _ in present), Decimal(0))
    allowed = _margin([annual_rounding, *(rounding for _, rounding in present)])
    if allowed is None or abs(total - annual) > allowed:
        return {}
    notice = (
        f"jaarsom: de documentkwartalen tellen op tot {total}, boekjaar {year} is {annual}, "
        f"verschil {total - annual}, marge {allowed:f}; de jaarsom bewijst het totaal van de "
        "kwartalen, niet elk kwartaal afzonderlijk"
    )
    if len(present) != _QUARTERS:
        missing = ", ".join(q.label for q, item, _ in amounts if item is None)
        notice += f"; daaruit volgt nul voor de kwartalen zonder waarde ({missing})"
    derived = (
        *annual_sources,
        *(
            SnapshotSource("document", v.origin, v.observation.source_path, v.observation.value)
            for _, item, _ in amounts
            if item is not None
            for v in item.values
            if v.source == "document"
        ),
    )
    upgraded: dict[CombinationKey, Confirmation] = {}
    for q, item, _ in amounts:
        if item is None:
            upgraded[concept.key, q] = Confirmation(
                concept.key, q, None, "afgeleid", (), notice=notice, derived=derived
            )
            continue
        upgraded[concept.key, q] = _document_lead(item, notice)
    return upgraded


def _document_lead(item: Confirmation, notice: str) -> Confirmation:
    """Een kwartaal dat met zijn documentwaarde via de jaarsom telt: `leidend` (een
    `bevestigd` kwartaal blijft dat), de documentwaarde vooraan, een afwijkende EODHD-waarde
    informatief."""
    documents = [v for v in item.values if v.source == "document"]
    others = [v for v in item.values if v.source != "document"]
    lead = _key(documents[0])
    differing = [v for v in others if _key(v) != lead]
    informative = (
        "; EODHD wijkt af, informatief: "
        + ", ".join(f"{v.observation.period_kind} {_show(v)}" for v in differing)
        + f"; document {_show(documents[0])} telt"
        if differing
        else ""
    )
    status: ConfirmationStatus = "bevestigd" if item.status == "bevestigd" else "leidend"
    return replace(
        item,
        status=status,
        values=(*documents, *others),
        reason=None,
        notice=notice + informative,
    )


# Per kwartaal de bevestiging, de bron van haar beste waarde, die waarde en haar afronding
# (esef-leidend-6).
type _MixedAmounts = list[
    tuple[ReportingPeriod, Confirmation, Literal["bevestigd", "document", "eodhd"], Decimal,
          Decimal | None]
]  # fmt: skip


def _mixed_amounts(  # noqa: PLR0913, PLR0917 — de invoer blijft expliciet
    concept: Concept,
    quarters: list[FiscalPeriod],
    found: Mapping[CombinationKey, Confirmation],
    current: Mapping[CombinationKey, CurrentChoice],
    chosen: set[tuple[str, str]],
    esef: EsefRounding,
) -> _MixedAmounts | None:
    """De vier kwartalen met elk hun beste waarde (esef-leidend-6): `bevestigd`, anders één
    documentwaarde, anders één bruikbare EODHD-waarde; minstens één uit een document. Een
    kwartaal met een keuze of zonder zo'n waarde laat de regel niet gelden: dan None."""
    if len(quarters) != _QUARTERS:
        return None
    amounts: _MixedAmounts = []
    for q in quarters:
        if (concept.key, q.period) in current or (concept.key, q.label) in chosen:
            return None
        item = found.get((concept.key, q.period))
        if item is None:
            return None
        if item.status == "bevestigd":
            confirmed = _confirmed_quarter(concept, q.period, item, esef)
            if confirmed is None:
                return None
            amounts.append((q.period, item, "bevestigd", *confirmed))
        elif (document := _document_quarter(concept, q.period, item, esef)) is not None:
            amounts.append((q.period, item, "document", *document))
        elif (eodhd := _eodhd_quarter(concept, q.period, item)) is not None:
            amounts.append((q.period, item, "eodhd", eodhd, EODHD_ROUNDING))
        else:
            return None
    from_document = any(
        kind == "document"
        or (kind == "bevestigd" and any(v.source == "document" for v in item.values))
        for _, item, kind, _, _ in amounts
    )
    return amounts if from_document else None


def _confirmed_quarter(
    concept: Concept, period: ReportingPeriod, item: Confirmation, esef: EsefRounding
) -> tuple[Decimal, Decimal | None] | None:
    """De waarde en afronding van een `bevestigd` kwartaal zoals een snapshot haar opneemt;
    None als ze daar niet geldig is."""
    if not item.automatic:
        return None
    (observation,) = snapshot_observations((_confirmed_value(item),), {}, (), esef)
    if not isinstance(observation.value, Decimal) or _problems(concept, period, observation):
        return None
    return observation.value, observation.rounding


def _mixed_summed(
    concept: Concept,
    year: str,
    amounts: _MixedAmounts,
    anchor: _Anchor,
) -> dict[CombinationKey, Confirmation]:
    """De kwartalen die via de jaarsom van hun beste waarden tellen (esef-leidend-6), als die
    binnen de marge optellen tot het jaaranker; anders niets."""
    annual, annual_rounding, annual_sources = anchor
    total = sum((value for _, _, _, value, _ in amounts), Decimal(0))
    allowed = _margin([annual_rounding, *(rounding for *_, rounding in amounts)])
    if allowed is None or abs(total - annual) > allowed:
        return {}
    per_quarter = ", ".join(
        f"{q.label} {_mixed_source(item, kind)} {value}" for q, item, kind, value, _ in amounts
    )
    annual_kinds = "/".join(dict.fromkeys(s.source for s in annual_sources))
    notice = (
        f"jaarsom: de kwartalen ({per_quarter}) tellen op tot {total}, boekjaar {year} is "
        f"{annual} ({annual_kinds}), verschil {total - annual}, marge {allowed:f}; de jaarsom "
        "bewijst het totaal van de kwartalen, niet elk kwartaal afzonderlijk"
    )
    upgraded: dict[CombinationKey, Confirmation] = {}
    for q, item, kind, _, _ in amounts:
        if kind == "bevestigd":
            upgraded[concept.key, q] = replace(item, notice=notice)
        elif kind == "document":
            upgraded[concept.key, q] = _document_lead(item, notice)
        else:
            upgraded[concept.key, q] = replace(item, status="leidend", notice=notice)
    return upgraded


def _mixed_source(item: Confirmation, kind: Literal["bevestigd", "document", "eodhd"]) -> str:
    """De bron van de beste kwartaalwaarde in de melding; bij `bevestigd` de dragende
    bronsoorten, zoals `bevestigd (eodhd/document)`."""
    if kind != "bevestigd":
        return kind
    sources = "/".join(dict.fromkeys(s.source for s in _confirmed_value(item).sources))
    return f"bevestigd ({sources})"


def _summed(
    concept: Concept,
    year: str,
    amounts: _QuarterAmounts,
    anchor: _Anchor,
) -> dict[CombinationKey, Confirmation]:
    """De kwartalen die via de jaarsom tellen, als de aanwezige binnen de marge optellen tot
    het jaaranker: de aanwezige `leidend`, de ontbrekende `afgeleid` met waarde nul; anders
    niets."""
    annual, annual_rounding, annual_sources = anchor
    values = [a for _, _, a in amounts if a is not None]
    total = sum(values, Decimal(0))
    allowed = _margin([annual_rounding, *([EODHD_ROUNDING] * len(values))])
    if allowed is None or abs(total - annual) > allowed:
        return {}
    if len(values) == _QUARTERS:
        notice = (
            f"jaarsom: de vier EODHD-kwartalen tellen op tot {total}, boekjaar {year} is "
            f"{annual}, verschil {total - annual}, marge {allowed:f}; de jaarsom bewijst het "
            "totaal van de kwartalen, niet elk kwartaal afzonderlijk"
        )
    else:
        present = ", ".join(q.label for q, item, _ in amounts if item is not None) or "geen"
        missing = ", ".join(q.label for q, item, _ in amounts if item is None)
        notice = (
            f"nulkwartalen: de aanwezige EODHD-kwartalen ({present}) tellen op tot {total}, "
            f"jaaranker boekjaar {year} is {annual}, verschil {total - annual}, marge "
            f"{allowed:f}; daaruit volgt nul voor de ontbrekende kwartalen ({missing})"
        )
    derived = (
        *annual_sources,
        *(
            SnapshotSource("eodhd", v.origin, v.observation.source_path, v.observation.value)
            for _, item, _ in amounts
            if item is not None
            for v in item.values
        ),
    )
    return {
        (concept.key, q): replace(item, status="leidend", notice=notice)
        if item is not None
        else Confirmation(concept.key, q, None, "afgeleid", (), notice=notice, derived=derived)
        for q, item, _ in amounts
    }


def _annual_anchor(  # noqa: PLR0913, PLR0917 — de invoer blijft expliciet
    concept: Concept,
    year: ReportingPeriod,
    found: Mapping[CombinationKey, Confirmation],
    current: Mapping[CombinationKey, CurrentChoice],
    calendar: tuple[FiscalPeriod, ...],
    checks: tuple[FilingCheck, ...],
    esef: EsefRounding,
) -> tuple[_Anchor, bool] | None:
    """De jaarwaarde die in een nieuw snapshot telt, met haar afronding (None: niet te
    berekenen) en haar bronwaarden, en of een ESEF- of documentwaarde haar draagt; zonder
    zo'n waarde alleen een `leidend` EODHD-jaar (esef-leidend-6). None als er geen is."""
    key: CombinationKey = (concept.key, year)
    confirmation = found.get(key)
    chosen = current.get(key)
    taken: SnapshotValue
    if chosen is not None and not chosen.expired:
        taken, choices = _chosen_value(chosen.choice, confirmation), {key: chosen}
    elif confirmation is not None and confirmation.automatic:
        taken, choices = _confirmed_value(confirmation), {}
    else:
        return None
    kinds = _deciding_sources(taken, choices)
    independent = bool(kinds & {"esef", "document"})
    if not independent and (taken.origin != "bevestigd" or kinds != {"eodhd"}):
        return None
    problems, _, _ = _taken_problems(taken, choices, calendar, checks)
    if problems != []:
        return None
    return (taken.value, value_rounding(taken, kinds, esef), taken.sources), independent


def _eodhd_quarter(
    concept: Concept, period: ReportingPeriod, item: Confirmation | None
) -> Decimal | None:
    """De waarde van een kwartaal met alleen een bruikbare EODHD-waarde: `één bron`, geen
    andere bronsoort en één bedrag; anders None."""
    if item is None or item.status != "één bron":
        return None
    if {v.source for v in item.values} != {"eodhd"} or len({_key(v) for v in item.values}) != 1:
        return None
    first = item.values[0].observation
    if first.period_kind != "kwartaal":
        return None
    observation = Observation(
        concept.key,
        first.value,
        first.unit,
        first.currency,
        "leverancier",
        chosen=True,
        period=period,
        leading=True,
    )
    if _problems(concept, period, observation):
        return None
    return first.value


def _deciding_sources(
    value: SnapshotValue, current: Mapping[CombinationKey, CurrentChoice]
) -> set[SourceKind]:
    """De bronsoorten waarlangs de waarde telt: bij een keuze alleen de gekozen bron,
    anders alle dragende bronnen."""
    if value.origin != "keuze":
        return {s.source for s in value.sources}
    found = current.get((value.concept, _target(value)))
    if found is None or found.choice.id != value.choice_id:
        raise ValueError(f"{value.concept}: keuze {value.choice_id} staat niet bij de keuzes")
    return {found.choice.source}


def snapshot_rulings(
    confirmations: Iterable[Confirmation], current: Mapping[CombinationKey, CurrentChoice]
) -> tuple[Ruling, ...]:
    """Combinaties zonder keuze die niet ontbreken: een conflict wordt conflicterend, een
    controleblokkade zonder documentonderbouwing ongeldig, met reden."""
    rulings: list[Ruling] = []
    for item in confirmations:
        key = (item.concept, _target(item))
        if key in current and not current[key].expired:
            continue
        if item.status == "conflict":
            rulings.append(Ruling(item.concept, key[1], "conflicterend", item.reason or "conflict"))
        elif item.blocked is not None and item.status in ("leidend", "bevestigd"):
            rulings.append(Ruling(item.concept, key[1], "ongeldig", item.blocked))
    return tuple(rulings)


def _on_date(item: Confirmation | SnapshotValue) -> date:
    if item.on_date is None:
        raise ValueError(f"{item.concept}: een combinatie heeft een periode óf een datum")
    return item.on_date


def _chosen_value(choice: Choice, confirmation: Confirmation | None) -> SnapshotValue:
    """De gekozen waarde met alle bronwaarden die haar dragen: de gekozen bron en de gelijke
    actieve bronwaarden, in de volgorde van automatische opname. Een filing die niet telt
    (`Confirmation.counted`) draagt haar niet, ook met dezelfde waarde, tenzij ze de gekozen
    bron is. `document_confirmed` alleen als een documentwaarde bij die bronnen staat."""
    target = choice.target
    chosen = (choice.value, choice.unit, choice.currency)
    own = SnapshotSource(choice.source, choice.origin, choice.source_path, choice.value)
    values, counted = (
        ((), ()) if confirmation is None else (confirmation.values, confirmation.counted)
    )
    carrying = [
        SnapshotSource(v.source, v.origin, v.observation.source_path, v.observation.value)
        for v in values
        if _key(v) == chosen and (v.source != "esef" or v.origin in counted)
    ]
    same = [(s.source, s.origin, s.source_path) for s in carrying]
    if (own.source, own.origin, own.source_path) not in same:
        carrying.append(own)
    sources = sorted(carrying, key=lambda s: _SOURCE_ORDER[s.source])  # stabiel: bronvolgorde
    return SnapshotValue(
        concept=choice.concept,
        period=target if isinstance(target, ReportingPeriod) else None,
        on_date=None if isinstance(target, ReportingPeriod) else target,
        value=choice.value,
        unit=choice.unit,
        currency=choice.currency,
        origin="keuze",
        sources=tuple(sources),
        document_confirmed=any(s.source == "document" for s in sources),
        choice_id=choice.id,
        choice_reason=choice.reason,
    )


def _confirmed_value(confirmation: Confirmation) -> SnapshotValue:
    """De automatisch opgenomen waarde: de getelde ESEF-waarde als die er is, met alle
    gelijke bronwaarden in vaste volgorde; een afwijkende EODHD-waarde of een filing die niet
    telt (`Confirmation.counted`), ook met dezelfde waarde, draagt haar niet. Een afgeleide
    nul (esef-leidend-4) heeft als bronnen het jaaranker en de aanwezige EODHD-kwartalen; een
    afgeleide bruto schuld (`with_gross_debt`) het verschil, met beide getelde bronwaarden."""
    if confirmation.status == "afgeleid":
        concept = _CONCEPTS[confirmation.concept]
        if concept.unit != "bedrag":
            raise ValueError(f"{concept.key}: alleen een bedrag kan afgeleid zijn")
        return SnapshotValue(
            concept=concept.key,
            period=confirmation.period,
            on_date=confirmation.on_date,
            value=Decimal(0) if confirmation.value is None else confirmation.value,
            unit="bedrag",
            currency=concept.currency,
            origin="afgeleid",
            sources=confirmation.derived,
            document_confirmed=False,
        )
    selected = _key(confirmation.values[0])  # de getelde ESEF-waarde staat vooraan
    carrying = [
        v
        for v in confirmation.values
        if _key(v) == selected and (v.source != "esef" or v.origin in confirmation.counted)
    ]
    first = carrying[0].observation
    return SnapshotValue(
        concept=confirmation.concept,
        period=confirmation.period,
        on_date=confirmation.on_date,
        value=first.value,
        unit=first.unit,
        currency=first.currency,
        origin="bevestigd",
        sources=tuple(
            SnapshotSource(v.source, v.origin, v.observation.source_path, v.observation.value)
            for v in carrying
        ),
        document_confirmed=any(v.source == "document" for v in carrying),
    )


# --- Overzicht in het dossier (F2.9) -----------------------------------------------------


def overview(  # noqa: PLR0913 — de invoer blijft expliciet
    calendar: Iterable[FiscalPeriod],
    result: ConfirmationResult,
    manual: Iterable[ManualObservation],
    choices: Iterable[Choice],
    current: Mapping[CombinationKey, CurrentChoice],
    *,
    reference_date: date,
    checks: Iterable[FilingCheck] = (),
    rounding: EsefRounding | None = None,
) -> ConfirmationOverview:
    """De bevestiging (`result`, naast de keuzes) als overzicht; niets wordt gekozen.

    Daarnaast de vereiste combinaties van bedragen en aantallen volgens de catalogus en de
    kalender op `reference_date`, zoals de volledigheidscontrole ze afleidt: een vereiste
    combinatie in de kalender zonder bronwaarde is `ontbrekend`. Een vereiste periode die de
    kalender mist, is geen combinatie maar een tekort, met reden. Een combinatie met een
    ingetrokken waarneming of een keuze blijft staan, ook zonder actieve bronwaarde
    (`ontbrekend`). `choices` staat oudste eerst. `checks` zijn de controles van de
    geselecteerde filings; Evidence deelt de regels zelf in (`usable`, `attention`). `rounding`
    is de afronding van ESEF-feiten, voor de marge van R3.
    """
    calendar = tuple(calendar)
    manual, choices = tuple(manual), tuple(choices)
    found: dict[CombinationKey, Confirmation] = {
        (c.concept, c.period if c.period is not None else _on_date(c)): c
        for c in result.confirmations
    }
    keys: dict[CombinationKey, None] = dict.fromkeys(found)
    gaps: dict[str, list[str]] = {}
    periods = tuple(p.period for p in calendar)
    required: set[CombinationKey] = set()
    for concept in CATALOG:
        if concept.unit not in ("bedrag", "aantal"):
            continue
        requirements, missing = _expand(concept.periods, periods, reference_date)
        needed, _ = _expand(concept.required_periods, periods, reference_date)
        for requirement in requirements:
            if _calendar_label(calendar, requirement) is not None:
                keys.setdefault((concept.key, requirement))
        required.update((concept.key, requirement) for requirement in needed)
        for gap in missing:
            gaps.setdefault(gap, []).append(concept.key)
    for observation in manual:
        if observation.withdrawn_at is not None:
            keys.setdefault((observation.concept, _observation_target(observation)))
    for choice in choices:
        keys.setdefault((choice.concept, choice.target))
    notices = dict(result.notices)
    for key in notices:  # een melding met reden krijgt altijd een regel
        keys.setdefault(key)
    observations = {str(o.id): o for o in manual}
    checks = tuple(checks)
    # R3 over alles wat een nieuw snapshot opneemt, zoals `check_completeness` het toetst.
    taken = snapshot_observations(
        snapshot_values(result.confirmations, current), current, checks, rounding
    )
    quarters = {
        (concept.key, label): reason
        for concept in CATALOG
        if _with_quarters(concept)
        for label, reason in _quarter_conflicts(concept, periods, taken).items()
    }
    rows = [
        _row(
            key,
            found.get(key),
            calendar,
            manual,
            choices,
            current.get(key),
            observations,
            checks,
            _quarter_conflict(quarters, key),
            notices.get(key),
            required=key in required,
        )
        for key in sorted(keys, key=_combination_order)
        if key != ("aandelen_uitstaand", reference_date) and key[0] in _CONCEPTS
    ]
    return ConfirmationOverview(
        tuple(rows),
        tuple(CalendarGap(reason, tuple(keys)) for reason, keys in gaps.items()),
        checks,
    )


def open_requirements(
    calendar: Iterable[FiscalPeriod], rows: Iterable[OverviewRow], reference_date: date
) -> tuple[OverviewRow, ...]:
    """De regels van het overzicht (`overview`) die een vereiste combinatie van een bedrag of
    aantal in de kalender zijn en die een nieuw snapshot nu niet bruikbaar opneemt
    (documentcijfers: alleen deze worden gevraagd). Een begrip met bron E komt alleen van de
    leverancier en wordt nooit in een document gezocht (bruto-schuld-grote-jaarverslagen)."""
    periods = tuple(p.period for p in calendar)
    required = {
        (concept.key, requirement)
        for concept in CATALOG
        if concept.unit in ("bedrag", "aantal") and concept.expected_source != "E"
        for requirement in _expand(concept.periods, periods, reference_date)[0]
    }
    return tuple(
        row
        for row in rows
        if row.calendar_label is not None
        and not row.usable
        and (row.concept, row.period if row.period is not None else row.on_date) in required
    )


def _quarter_conflict(quarters: Mapping[tuple[str, str], str], key: CombinationKey) -> str | None:
    concept, target = key
    if isinstance(target, ReportingPeriod) and target.kind == "kwartaal":
        return quarters.get((concept, target.label))
    return None


def _observation_target(observation: ManualObservation) -> ReportingPeriod | date:
    if observation.period_start is None:
        return observation.period_end
    return ReportingPeriod(
        observation.period_kind,
        observation.period_label,
        observation.period_start,
        observation.period_end,
    )


def _calendar_label(
    calendar: tuple[FiscalPeriod, ...], target: ReportingPeriod | date
) -> str | None:
    """Het label van de actuele kalenderperiode; bij een datum de periode die daar eindigt,
    het boekjaar vóór het kwartaal."""
    if isinstance(target, ReportingPeriod):
        return target.label if any(p.period == target for p in calendar) else None
    ending = sorted((p for p in calendar if p.end == target), key=lambda p: p.kind != "boekjaar")
    return ending[0].label if ending else None


def _row(  # noqa: PLR0913, PLR0917 — de invoer blijft expliciet
    key: CombinationKey,
    confirmation: Confirmation | None,
    calendar: tuple[FiscalPeriod, ...],
    manual: tuple[ManualObservation, ...],
    choices: tuple[Choice, ...],
    current: CurrentChoice | None,
    observations: Mapping[str, ManualObservation],
    checks: tuple[FilingCheck, ...],
    quarter_conflict: str | None,
    notice: str | None = None,
    *,
    required: bool,
) -> OverviewRow:
    """Eén regel; `quarter_conflict` is de R3-reden waarom het snapshot dit kwartaal
    conflicterend verklaart, anders None. `notice` is de melding bij een combinatie zonder
    bevestiging (`ConfirmationResult.notices`)."""
    concept, target = key
    unit = _CONCEPTS[concept].unit
    if unit not in ("bedrag", "aantal"):
        raise ValueError(f"{concept}: het overzicht kent alleen bedragen en aantallen")
    status: OverviewStatus = "ontbrekend" if confirmation is None else confirmation.status
    values = () if confirmation is None else confirmation.values
    with_document = any(v.source == "document" for v in values)
    valid = current is not None and not current.expired
    choice_needed = (status == "conflict" or (status == "één bron" and with_document)) and (
        not valid
    )
    if current is not None and valid:
        taken: SnapshotValue | None = _chosen_value(current.choice, confirmation)
    elif confirmation is not None and confirmation.automatic:
        taken = _confirmed_value(confirmation)
    else:
        taken = None
    chosen: dict[CombinationKey, CurrentChoice] = {key: current} if valid and current else {}
    problems, blocked, lifted = _taken_problems(taken, chosen, calendar, checks)
    conflict = "onopgelost conflict" if status == "conflict" else None
    if problems is not None and quarter_conflict is not None:
        problems.append(quarter_conflict)
        conflict = conflict or f"onopgelost conflict: {quarter_conflict}"
    if confirmation is not None and confirmation.blocked is not None:
        # Een documentwaarde in de opgenomen waarde heft de blokkade op; anders staat zij open.
        if taken is not None and taken.document_confirmed:
            lifted = lifted or confirmation.blocked
        else:
            blocked = confirmation.blocked
    with_esef = any(v.source == "esef" for v in values) or (
        taken is not None and any(s.source == "esef" for s in taken.sources)
    )
    return OverviewRow(
        concept=concept,
        required=required,
        unit=unit,
        period=target if isinstance(target, ReportingPeriod) else None,
        on_date=None if isinstance(target, ReportingPeriod) else target,
        calendar_label=_calendar_label(calendar, target),
        status=status,
        reason=None if confirmation is None else confirmation.reason,
        values=tuple(
            OverviewValue(
                v,
                observations.get(v.origin) if v.source == "document" else None,
                confirmation is not None and choosable(confirmation, v.source),
            )
            for v in values
        ),
        withdrawn=tuple(
            o
            for o in manual
            if o.withdrawn_at is not None and (o.concept, _observation_target(o)) == key
        ),
        current=current,
        history=tuple(
            c
            for c in reversed(choices)
            if (c.concept, c.target) == key and (current is None or c.id != current.choice.id)
        ),
        choice_needed=choice_needed,
        notice=notice if confirmation is None else confirmation.notice,
        checks=_period_checks(concept, target, checks) if with_esef else (),
        blocked=blocked,
        usable=problems == [],
        attention=_attention(required, current, problems, blocked, conflict),
        automatic=confirmation is not None
        and confirmation.status == "leidend"
        and confirmation.automatic,
        block_lifted=lifted,
        derived_value=None if confirmation is None else confirmation.value,
    )


def choosable(confirmation: Confirmation, source: SourceKind) -> bool:
    """Accepteert Evidence een keuze van een waarde van `source` in deze bevestiging: bij
    een conflict elke waarde, bij één bron alleen een documentwaarde; bij een
    controleblokkade alleen een documentwaarde. Het overzicht en de keuzeroute gebruiken
    allebei deze regel.
    """
    if confirmation.blocked is not None and source != "document":
        return False
    return confirmation.status == "conflict" or (
        confirmation.status == "één bron" and source == "document"
    )


def _taken_problems(
    taken: SnapshotValue | None,
    current: Mapping[CombinationKey, CurrentChoice],
    calendar: tuple[FiscalPeriod, ...],
    checks: tuple[FilingCheck, ...],
) -> tuple[list[str] | None, str | None, str | None]:
    """Waarom een nieuw snapshot de opgenomen waarde `taken` niet als beschikbaar telt, met
    dezelfde validatie als `check_completeness` tegen de actuele kalender (leeg: bruikbaar;
    None: geen waarde); daarnaast de controleblokkade die haar zonder documentonderbouwing
    tegenhoudt, en de blokkade die een documentwaarde opheft."""
    if taken is None:
        return None, None, None
    (observation,) = snapshot_observations([taken], current, checks)
    concept = _CONCEPTS[taken.concept]
    target = _target(taken)
    requirement = target
    if isinstance(target, ReportingPeriod):
        requirement = next(
            (p.period for p in calendar if (p.kind, p.label) == (target.kind, target.label)),
            target,
        )
    problems = _problems(concept, requirement, observation)
    if _unconfirmed(concept, observation):
        problems.append(_UNCONFIRMED)
    found = "; ".join(observation.blocked) or None
    if observation.document_confirmed:
        return problems, None, found
    return problems, found, None


def _attention(
    required: bool,
    current: CurrentChoice | None,
    problems: list[str] | None,
    blocked: str | None,
    conflict: str | None,
) -> str | None:
    """Waarom de combinatie aandacht nodig heeft; None als dat niet zo is. `problems` gaat
    over de waarde die een nieuw snapshot zou opnemen; None als er geen is. `conflict`:
    een bronconflict of een kwartaalaansluiting (R3) die niet klopt."""
    if current is not None and current.expired:
        return "vervallen keuze"
    if problems == []:
        return None
    if conflict is not None:
        return conflict
    if blocked is not None:
        return "controleblokkade"
    if problems:
        return "ongeldige waarde: " + "; ".join(dict.fromkeys(problems))
    return "geen bruikbare waarde" if required else None
