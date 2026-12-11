"""Volledigheidscontrole van een snapshot tegen de catalogus (canonical-validatie §5).

Pure functies: geen opslag, geen netwerk, geen klok. Stap 1 vouwt elk begrip uit tot
combinaties van begrip en periode of datum, stap 2 geeft elke combinatie één status,
stap 3 vat samen per begrip en per verplichting. Onbekend blijft onbekend: een
combinatie zonder status beschikbaar heeft geen waarde.

`couple_financials` maakt van genormaliseerde leverancierswaarden invoer voor de controle,
met een expliciete periodekoppeling.

`confirm` (F2.9) geeft per begrip en periode of ESEF, EODHD en handmatige waarnemingen met
een documentvindplaats dezelfde waarde geven, via de boekjaren uit ESEF en EODHD; ook dat is
rekenkern en kiest niets. EODHD koppelt aan een boekjaar via de enige EODHD-sleutel van
dezelfde soort binnen 7 dagen van zijn einde.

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
`leidend` en telt zonder keuze.

`with_gross_debt` (bruto-schuld-grote-jaarverslagen) leidt `bruto_schuld_zonder_leases` op
een jaareinde zonder eigen waarde of keuze af: de getelde `bruto_schuld_totaal` min de
getelde `leaseverplichtingen`, allebei uit dezelfde EODHD-levering (canonical-validatie §3),
alleen als het totaal de leases precies één keer bevat (esef-tags-en-grote-jaarverslagen).

`overview` (F2.9) zet de bevestiging naast de vereiste combinaties, de ingetrokken
waarnemingen en de keuzes, voor het overzicht in het dossier.
"""

from collections import Counter
from collections.abc import Collection, Iterable, Mapping
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Context, Decimal, localcontext
from itertools import pairwise
from uuid import UUID

from aimm.evidence.actualiteit import document_periods, open_periods
from aimm.evidence.catalog import (
    ANNUAL_REPORT_ONLY,
    CATALOG,
    CATALOG_VERSION,
    LISTING_PRICES,
    MARKET_KEYS,
)
from aimm.evidence.contracts import (
    CHECKED_CONCEPTS,
    SEC_PRECEDES_EODHD,
    SOURCE_NAMES,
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
    Document,
    FilingCheck,
    FinancialObservation,
    FinancialPeriodKind,
    FiscalPeriod,
    IncompleteCalendarError,
    ManualObservation,
    Obligation,
    Observation,
    ObservationSource,
    OpenPeriod,
    OverviewRow,
    OverviewStatus,
    OverviewValue,
    PeriodKind,
    PeriodLink,
    PeriodRequirement,
    ReportingPeriod,
    ReportPeriod,
    ReportSearch,
    RowWait,
    RowWaitKind,
    Ruling,
    SnapshotSource,
    SnapshotValue,
    SourceKind,
    SourceValue,
)
from aimm.evidence.normalization import DEBT_PARTS, PRIOR_TTM_CONCEPT, TTM_CONCEPTS, EsefDebt

# Eén vereiste combinatie: een verslagperiode (ook een reeks) óf een datum.
type Requirement = ReportingPeriod | date


def check_completeness(
    snapshot: CompletenessInput,
    obligations: Mapping[str, PeriodRequirement],
    *,
    extra_on_date: Collection[str] = (),
) -> CompletenessResult:
    """`obligations`: de verplichting per begrip, uit de leesbehoefte van de rekenkern."""
    combinations: list[CombinationResult] = []
    summaries: list[ConceptSummary] = []
    for concept in CATALOG:
        observations = [o for o in snapshot.observations if o.concept == concept.key]
        requirements, gaps = _expand(concept.periods, snapshot.calendar, snapshot.reference_date)
        if concept.key in extra_on_date and snapshot.reference_date not in requirements:
            requirements += (snapshot.reference_date,)
        if concept.key in MARKET_KEYS:
            requirements = (
                next(
                    (o.on_date for o in observations if o.chosen and o.on_date is not None),
                    snapshot.reference_date,
                ),
            )
        required, required_gaps = _expand(
            obligations.get(concept.key), snapshot.calendar, snapshot.reference_date
        )
        results = [
            replace(
                _assess(concept, requirement, observations, snapshot.rulings, snapshot.currency),
                obligation="V" if requirement in required else "O",
            )
            for requirement in requirements
        ]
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
    ends = {p.end for p in closed("boekjaar", need.year_ends)}
    if need.reference_date:
        ends.add(reference_date)
    series: list[ReportingPeriod] = []
    if need.series_from is not None:
        series.append(_series(need.series_from, reference_date))
    if need.series_years:
        series.append(_series(_years_before(reference_date, need.series_years), reference_date))
    return (*years, *sorted(ends), *series), tuple(dict.fromkeys(gaps))


def _closed(
    calendar: tuple[ReportingPeriod, ...], kind: PeriodKind, reference_date: date, count: int
) -> tuple[tuple[ReportingPeriod, ...], str | None]:
    """Laatste afgesloten perioden, met een reden als het er te weinig zijn."""
    if count == 0:
        return (), None
    closed = _closed_periods(calendar, kind, reference_date)
    gap = (
        f"boekjaren uit ESEF of EODHD: {len(closed)} afgesloten {kind}perioden vóór "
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
            raise ValueError(f"ongeldige of dubbele {kind}periode {period.label}")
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
    currency: str | None = None,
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
    problems = {id(o): _problems(concept, requirement, o, currency) for o in matching}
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
UNKNOWN_CURRENCY = "rekenvaluta onbekend"
_SUPPLIER_ZERO = "leveranciersnul zonder bevestiging"
_WRONG_SIGN = "teken past niet bij het begrip"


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
    if unconfirmed_supplier_zero(observation):
        problems.append(_SUPPLIER_ZERO)
    return problems


def unconfirmed_supplier_zero(observation: Observation) -> bool:
    """Een leveranciersnul zonder bevestiging telt niet mee en blijft buiten het snapshot."""
    return (
        isinstance(observation.value, Decimal)
        and observation.value.is_zero()
        and observation.source == "leverancier"
        and not observation.document_confirmed
        and not observation.esef
        and not observation.derived
    )


def in_calculation_currency(concept: Concept) -> bool:
    """Telt het begrip in de rekenvaluta (besluit valuta, punt 2): een bedrag en een winst per
    aandeel wel, een koers of dividend (`LISTING_PRICES`) in de valuta van de notering niet."""
    return concept.unit == "bedrag" or (
        concept.unit == "bedrag_per_aandeel" and concept.key not in LISTING_PRICES
    )


def _currency_problems(
    concept: Concept, observation: Observation, currency: str | None
) -> list[str]:
    if in_calculation_currency(concept):
        if currency is None:
            return [UNKNOWN_CURRENCY]
        if observation.currency != currency:
            return [f"valuta {observation.currency}, rekenvaluta {currency}"]
    elif (
        concept.unit != "bedrag_per_aandeel"
        and concept.validity != "valuta"
        and observation.currency is not None
    ):
        return [f"valuta {observation.currency}, verwacht geen valuta"]
    return []


def _problems(
    concept: Concept, requirement: Requirement, observation: Observation, currency: str | None
) -> list[str]:
    """Onbruikbare waarde of verkeerde eenheid, valuta of periode; leeg is geldig.

    Een bedrag of winst per aandeel telt alleen in de rekenvaluta `currency` (besluit valuta,
    punt 2); zonder rekenvaluta telt het niet. Een koers of dividend houdt de valuta van haar
    bron; een marktbegrip per valuta is al op de rekenvaluta geselecteerd. Andere eenheden
    hebben geen valuta."""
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
    problems += _currency_problems(concept, observation, currency)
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


def is_text(key: str) -> bool:
    """Een tekstbegrip (documentketen 4a): zijn waarde is een of meer letterlijke citaten."""
    concept = _CONCEPTS.get(key)
    return concept is not None and concept.unit == "tekst"


# --- Bevestiging per bronsoort (F2.9, besluit 9) ---------------------------------------

type _Target = ReportingPeriod | date
_SOURCE_ORDER: dict[SourceKind, int] = {"esef": 0, "sec": 1, "eodhd": 2, "document": 3}
_CATALOG_ORDER = {c.key: index for index, c in enumerate(CATALOG)}


def _source_name(source: SourceKind) -> str:
    name = SOURCE_NAMES[source]
    return name if source == "sec" else name.lower()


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


def confirm(  # noqa: PLR0913 — bronnen, controles en de rekenvaluta
    calendar: Iterable[FiscalPeriod],
    values: Iterable[SourceValue],
    manual: Iterable[ManualObservation] = (),
    checks: Iterable[FilingCheck] = (),
    filing_ends: Mapping[str, date] | None = None,
    *,
    currency: str | None = None,
    calculation_source: str = "ESEF",
    reference_date: date | None = None,
    report_end: date | None = None,
) -> ConfirmationResult:
    """Per begrip en periode of datum één bevestigingsstatus; niets wordt gekozen.

    `calendar` zijn de boekjaren uit ESEF en EODHD. EODHD koppelt op het einde van een boekjaar
    (`eodhd_period_links`). SEC gebruikt de datums van het gekoppelde boekjaar. ESEF koppelt
    op de echte datums: een stroom aan het boekjaar met dezelfde begin- en einddatum,
    een stand aan het einde van een boekjaar. Een handmatige
    waarneming (`manual`, bronsoort document) koppelt ook op de echte datums: een stroom aan
    de periode met dezelfde soort, begin en einde, een stand aan het einde van een boekjaar;
    een ingetrokken waarneming telt niet mee. Een waarde zonder passende periode telt niet
    mee en staat in `uncoupled`. Gelijk is numeriek gelijk met dezelfde eenheid en valuta,
    zonder afrondingsmarge; alleen een documentwaarde over een periode bevestigt een ESEF-,
    SEC- of EODHD-waarde ook binnen 0,5% (`_confirms`), en die bronwaarde blijft tellen.

    Met een ESEF-waarde geldt esef-leidend-2 (zie de module); `checks` zijn de
    rekencontroles van de geselecteerde filings, gekoppeld op begin en einde, en
    `filing_ends` het periode-einde per filing-ID (`ReportReference.period_end`), voor een
    herpresentatie.

    Een tekstbegrip (documentketen 4a) koppelt aan de peildatum `reference_date`: elke
    documentwaarde met een verslagperiode die uiterlijk dan eindigt; een latere of zonder
    peildatum telt niet en staat nergens (`_text_confirmation`). Guidance van vóór `report_end`,
    het einde van de laatste verslagperiode van een jaarverslag of kwartaalbericht in het
    dossier, telt niet (`_outdated_guidance`).

    Een bedrag in een andere valuta dan de rekenvaluta `currency` telt niet zolang een
    andere bronwaarde in de rekenvaluta er is (besluit valuta, punt 2): die bronwaarden
    beslissen, en een melding noemt de weggelaten waarde (`_in_currency`).
    """
    calendar = tuple(calendar)
    checks = tuple(checks)
    ends = dict(filing_ends or {})
    values = tuple(values)
    links, shares = eodhd_value_links(calendar, values)
    periods = {(p.kind, p.start, p.end): p.period for p in calendar}
    period_ends = {p.end for p in calendar}
    groups: dict[tuple[str, _Target], list[SourceValue]] = {}
    uncoupled: list[SourceValue] = []
    documents = [
        document_value(o) for o in manual if o.withdrawn_at is None and o.concept in _CONCEPTS
    ]
    for source_value in (*values, *documents):
        value = source_value
        observation = source_value.observation
        stock = is_stock(observation.concept)  # een onbekend begrip is een fout
        target: _Target | None
        if is_text(observation.concept):
            if reference_date is not None and observation.provider_key <= reference_date:
                groups.setdefault((observation.concept, reference_date), []).append(value)
            continue
        if value.source == "eodhd":
            key = (observation.period_kind, observation.provider_key)
            period = links.get(key)
            if observation.concept == "aandelen_uitstaand":
                if observation.period_kind == "boekjaar":
                    period = shares.get(key)
                elif key in shares:
                    period = shares[key]
                    # Behoud de datum en het bronpad van de kwartaalrij die als jaarstand telt.
                    value = replace(value, observation=replace(observation, period_kind="boekjaar"))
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
        _outdated_guidance(
            _in_currency(
                concept, target, groups[concept, target], checks, ends, currency, calculation_source
            ),
            report_end,
        )
        for concept, target in order
    ]
    return ConfirmationResult(tuple(confirmations), tuple(sorted(uncoupled, key=_value_order)))


def _in_currency(  # noqa: PLR0913, PLR0917 — de invoer van `_confirmation` plus de valuta
    concept: str,
    target: _Target,
    values: list[SourceValue],
    checks: tuple[FilingCheck, ...],
    filing_ends: Mapping[str, date],
    currency: str | None,
    calculation_source: str,
) -> Confirmation:
    """`_confirmation` over de bronwaarden in de rekenvaluta als die er zijn; anders over
    alle, zodat de volledigheid "valuta X, rekenvaluta Y" meldt."""
    monetary = in_calculation_currency(_CONCEPTS[concept])
    valid = [v for v in values if v.observation.currency == currency]
    keep_esef = (
        monetary
        and calculation_source == "EODHD"
        and any(v.source == "esef" for v in values)
        and all(v.source != "esef" for v in valid)
    )
    if keep_esef:
        # Een nieuwe EODHD-rekenvaluta maakt een oudere EODHD-waarde niet leidend boven ESEF.
        valid = [v for v in valid if v.source == "document"]
    if currency is None or not monetary or len(valid) in {0, len(values)}:
        found = _confirmation(concept, target, values, checks, filing_ends)
    else:
        found = _confirmation(concept, target, valid, checks, filing_ends)
        left_out = "; ".join(
            f"{_source_name(v.source)} {_show(v)} telt niet: valuta {v.observation.currency}, "
            f"rekenvaluta {currency}"
            for v in values
            if v not in valid
        )
        found = replace(found, notice="; ".join(n for n in (found.notice, left_out) if n))
    if keep_esef or (monetary and _usable_esef(found, currency)):
        return replace(found, esef_precedes_eodhd=True)
    return found


def _usable_esef(confirmation: Confirmation, currency: str | None) -> bool:
    # Een documentconflict blijft staan. Valideer hier alleen de eenduidige ESEF-waarde.
    if not confirmation.counted or confirmation.blocked is not None:
        return False
    problems, _, _ = _taken_problems(
        _confirmed_value(confirmation), {}, (), confirmation.checks, currency
    )
    return problems == []


EODHD_KEY_DAYS = 7  # marge tussen werkelijk jaareinde en de kalenderdatum van EODHD


def eodhd_period_links(
    calendar: tuple[FiscalPeriod, ...], keys: set[tuple[FinancialPeriodKind, date]]
) -> list[PeriodLink]:
    """Een EODHD-boekjaar koppelt op zijn eigen sleutel. Voor ESEF mag de sleutel hooguit
    7 dagen van het einde liggen. De koppeling moet aan beide kanten eenduidig zijn."""
    candidates = {
        p.period: [
            (kind, key)
            for kind, key in keys
            if kind == p.kind
            and abs((key - (p.eodhd_key or p.end)).days)
            <= (0 if p.source.startswith("EODHD:") else EODHD_KEY_DAYS)
        ]
        for p in calendar
    }
    wanted = Counter(key for found in candidates.values() for key in found)
    return [
        PeriodLink(kind, key, period)
        for period, found in candidates.items()
        if len(found) == 1
        for kind, key in found
        if wanted[kind, key] == 1
    ]


def eodhd_value_links(
    calendar: tuple[FiscalPeriod, ...], values: Iterable[SourceValue]
) -> tuple[
    dict[tuple[FinancialPeriodKind, date], ReportingPeriod],
    dict[tuple[FinancialPeriodKind, date], ReportingPeriod],
]:
    """Gewone periodekoppelingen en de aandelenstanden per boekjaar, inclusief kwartaalterugval."""
    observations = [v.observation for v in values if v.source == "eodhd"]
    keys = {(o.period_kind, o.provider_key) for o in observations}
    share_keys = {
        (o.period_kind, o.provider_key) for o in observations if o.concept == "aandelen_uitstaand"
    }
    links = _link_periods(eodhd_period_links(calendar, keys))
    annual = {key for key in share_keys if key[0] == "boekjaar"}
    shares = {
        (link.period_kind, link.provider_key): link.period
        for link in eodhd_period_links(calendar, annual)
    }
    years_with_shares = set(shares.values())
    fallback_years = tuple(
        p for p in calendar if p.kind == "boekjaar" and p.period not in years_with_shares
    )
    quarters: set[tuple[FinancialPeriodKind, date]] = {
        ("boekjaar", day) for kind, day in share_keys if kind == "kwartaal"
    }
    shares.update(
        {
            ("kwartaal", link.provider_key): link.period
            for link in eodhd_period_links(fallback_years, quarters)
        }
    )
    return links, shares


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


def _confirms(value: SourceValue, lead: SourceValue) -> bool:
    """Of `value` de waarde van `lead` draagt: gelijk, of bij een periodecombinatie een
    documentwaarde die hooguit 0,5% afwijkt van de waarde van een gestructureerde bron (ESEF,
    SEC of EODHD; bronregel esef-leidend-7, canonieke validatie). Een stand op een datum
    vergelijkt exact."""
    return _key(value) == _key(lead) or (
        value.source == "document" and lead.source != "document" and _near(value, _key(lead))
    )


def _near(value: SourceValue, reference: tuple[Decimal, str, str | None]) -> bool:
    """Hooguit 0,5% van `reference` met dezelfde eenheid en valuta, alleen bij een
    periodecombinatie (geen stand op een datum)."""
    amount, unit, currency = reference
    found = value.observation
    return (
        not is_stock(found.concept)
        and (found.unit, found.currency) == (unit, currency)
        and _within_tolerance(found.value, amount)
    )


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

    if is_text(concept) and isinstance(target, date):
        return _text_confirmation(concept, target, values)
    values = sorted(values, key=order)
    period = target if isinstance(target, ReportingPeriod) else None
    on_date = None if isinstance(target, ReportingPeriod) else target
    if not any(v.source == "esef" for v in values):  # zonder ESEF: de regels van F2.9
        sec = next((v for v in values if v.source == "sec"), None)
        others = [] if sec is None else [v for v in values if not _confirms(v, sec)]
        if (
            sec is not None
            and concept in SEC_PRECEDES_EODHD
            and others
            and all(v.source == "eodhd" for v in others)
        ):  # De 10-K telt; een afwijkende EODHD-waarde is informatief, zoals bij ESEF.
            second = any(v.source != "sec" and _confirms(v, sec) for v in values)
            return Confirmation(
                concept,
                period,
                on_date,
                "bevestigd" if second else "leidend",
                tuple(values),
                notice=_informative(others, "SEC", sec),
            )
        if any(not _confirms(v, values[0]) for v in values):  # de eerste bron draagt
            return Confirmation(
                concept, period, on_date, "conflict", tuple(values), _conflict_reason(values)
            )
        kinds = {v.source for v in values}
        status: ConfirmationStatus = "bevestigd" if len(kinds) > 1 else "één bron"
        yearly = any(v.observation.period_kind == "boekjaar" for v in values)
        if yearly and len(kinds) == 1:  # SEC, EODHD en document tellen zelfstandig per jaar.
            status = "leidend"
        return Confirmation(concept, period, on_date, status, tuple(values))
    esef = [v for v in values if v.source == "esef"]
    documents = [v for v in values if v.source == "document"]
    counted = _counted(esef, filing_ends)
    origins = {v.origin for v in (counted or esef)}
    relevant = _period_checks(concept, target, checks)
    blocking = [c for c in relevant if c.blocks and c.report_id in origins]
    lead = (counted or esef)[0]
    supported = any(_confirms(v, lead) for v in documents)
    blocked = "; ".join(c.describe() for c in blocking) if blocking and not supported else None
    restated = _restatement(esef, lead, filing_ends) if counted is not None else None
    if counted is None or any(not _confirms(v, lead) for v in documents):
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
    informative = _informative(others, "ESEF", lead) if others else None
    notice = "; ".join(n for n in (restated, informative) if n is not None) or None
    second = any(v.source != "esef" and _confirms(v, lead) for v in values)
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


def _text_confirmation(concept: str, on_date: date, values: list[SourceValue]) -> Confirmation:
    """Een tekstbegrip telt zonder keuze (documentketen 4a): de documentwaarde met de laatste
    verslagperiode staat vooraan en telt (`leidend`); de andere blijven zichtbaar."""
    values = sorted(values, key=lambda v: (-v.observation.provider_key.toordinal(), v.origin))
    return Confirmation(concept, None, on_date, "leidend", tuple(values))


def _outdated_guidance(confirmation: Confirmation, report_end: date | None) -> Confirmation:
    """Guidance telt niet als een nieuwer periodiek bericht er geen vooruitblik in geeft: de
    laatste verslagperiode met een citaat eindigt vóór `report_end`. Kapitaalbeleid en
    hoofdrisico's blijven gelden tot een nieuwer document ze vervangt (documentketen 4a)."""
    if confirmation.concept != "guidance" or report_end is None:
        return confirmation
    quoted = confirmation.values[0].observation.provider_key
    if quoted >= report_end:
        return confirmation
    return replace(
        confirmation,
        blocked=f"laatste vooruitblik uit verslagperiode {quoted}; nieuwer bericht {report_end} "
        "zonder vooruitblik",
    )


def _informative(others: list[SourceValue], name: str, lead: SourceValue) -> str:
    shown = ", ".join(f"{v.observation.period_kind} {_show(v)}" for v in others)
    return f"EODHD wijkt af, informatief: {shown}; {name} {_show(lead)} telt"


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
        reasons.append(
            ", ".join(f"{_source_name(found[0].source)} {show(found[0])}" for found in present)
        )
    return "; ".join(reasons)


# --- Keuze en snapshot (F2.9) ------------------------------------------------------------


def current_choices(
    choices: Iterable[Choice],
    manual: Iterable[ManualObservation],
    calendar: Iterable[FiscalPeriod],
    *,
    currency: str | None = None,
    confirmations: Iterable[Confirmation] = (),
) -> dict[CombinationKey, CurrentChoice]:
    """Per combinatie de laatste niet-ingetrokken keuze; `choices` staat oudste eerst.

    De actuele keuze is vervallen en telt niet als zij een inmiddels ingetrokken handmatige
    waarneming kiest, als de actuele kalender geen periode met haar soort en label heeft
    met hetzelfde einde en, bij een stroom, hetzelfde begin, of als zij een bedrag in een
    andere valuta dan de bekende rekenvaluta `currency` kiest (besluit valuta, punt 2); dan
    beslissen de bronwaarden weer. Ook een EODHD-keuze waar ESEF voorrang krijgt vervalt.
    Een eerdere keuze neemt haar plaats niet in. Een documentkeuze toont als bronpad de
    actuele vindplaats van haar waarneming: na een herlevering de laatst geleverde positie
    (documentketen 2a).
    """
    manual = tuple(manual)
    withdrawn = {str(o.id) for o in manual if o.withdrawn_at is not None}
    located = {str(o.id): o.location for o in manual}
    periods = {(p.kind, p.label): p for p in calendar}
    confirmations = tuple(confirmations)
    esef_priority = {(c.concept, _target(c)) for c in confirmations if c.esef_precedes_eodhd}
    sec_targets = {
        (c.concept, _target(c)) for c in confirmations if any(v.source == "sec" for v in c.values)
    }
    current: dict[CombinationKey, Choice] = {}
    for choice in choices:
        if choice.withdrawn_at is None:
            path = located.get(choice.origin or "") if choice.source == "document" else None
            current[choice.concept, choice.target] = (
                choice if path is None else replace(choice, source_path=path)
            )

    def expired(choice: Choice) -> bool:
        if choice.source == "document" and choice.origin in withdrawn:
            return True
        if choice.source == "eodhd" and (choice.concept, choice.target) in esef_priority:
            return True
        if choice.source == "sec" and (choice.concept, choice.target) not in sec_targets:
            return True
        if currency is not None and choice.unit == "bedrag" and choice.currency != currency:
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
    """De bevestiging naast de actuele keuzes: wijkt een bronwaarde nu meer dan 0,5% af van
    de gekozen waarde (bij een stand op een datum: wijkt zij af), dan is de combinatie een
    conflict. Een import verandert de keuze niet; een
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
        # Binnen 0,5% van de gekozen waarde geen conflict; de keuze telt (esef-leidend-7).
        if all(_key(v) == chosen or _near(v, chosen) for v in _decisive(item)):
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


def snapshot_observations(
    values: Iterable[SnapshotValue],
    current: Mapping[CombinationKey, CurrentChoice],
    checks: Iterable[FilingCheck] = (),
) -> tuple[Observation, ...]:
    """De opgenomen waarden als gekozen waarnemingen voor `check_completeness`.

    `document_confirmed` komt van de opgenomen waarde: alleen een gelijke actieve
    documentwaarde draagt haar. Een ESEF-waarde telt via haar eigen bronregel; een
    mislukte of foute controle uit `checks` over haar periode van een filing die de waarde
    draagt, maakt haar zonder documentwaarde ongeldig, ook als een keuze haar draagt en de
    actuele bevestiging geen ESEF-waarde meer heeft. Een automatisch opgenomen waarde van
    alleen EODHD of SEC is een leidende jaarwaarde (`leading`). Een bij conflict gekozen
    EODHD- of SEC-waarde telt alleen als een documentwaarde gelijk was. Bij een keuze beslist
    alleen de gekozen bron uit `current`; de andere bronnen staan er voor de herkomst. Een afgeleide
    waarde telt zonder controle van haar bronnen: die zijn al getoetst toen zij werd
    afgeleid.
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
                "document" if document else "sec" if "sec" in kinds else "leverancier",
                chosen=True,
                period=value.period,
                on_date=value.on_date,
                document_confirmed=value.document_confirmed,
                conflicting=value.origin == "keuze" and not document and not esef,
                esef=esef,
                blocked=tuple(c.describe() for c in blocking) if esef else (),
                leading=value.origin == "bevestigd" and kinds in ({"eodhd"}, {"sec"}),
            )
        )
    return tuple(observations)


_GROSS_DEBT = "bruto_schuld_zonder_leases"
_GROSS_DEBT_TOTAL = "bruto_schuld_totaal"
_LEASES = "leaseverplichtingen"


def with_esef_debt_total(  # noqa: PLR0913 — de invoer blijft expliciet
    result: ConfirmationResult,
    current: Mapping[CombinationKey, CurrentChoice],
    calendar: tuple[FiscalPeriod, ...],
    *,
    debt: Mapping[tuple[str, date], tuple[Decimal | None, ...]],
    esef_debt: Mapping[date, Mapping[str, EsefDebt]],
    checks: tuple[FilingCheck, ...],
    currency: str | None,
) -> ConfirmationResult:
    """Toets het getelde EODHD-totaal op jaareinden aan ESEF en de eigen EODHD-delen."""
    if currency is None or not esef_debt:
        return result
    found = {(c.concept, _target(c)): c for c in result.confirmations}
    for day in {p.end for p in calendar if p.kind == "boekjaar"}:
        key: CombinationKey = (_GROSS_DEBT_TOTAL, day)
        reported = esef_debt.get(day, {}).get(currency)
        total = _counted_value(key, found, current, calendar, checks, currency)
        if reported is None or total is None or any(s.source != "eodhd" for s in total.sources):
            continue
        yearly = _yearly_alone(total, found, calendar, checks, currency)
        if isinstance(yearly, str):
            continue
        found[key] = _compared_debt_total(found[key], yearly[0], reported, debt, currency)
    return replace(result, confirmations=tuple(found.values()))


def _compared_debt_total(
    confirmation: Confirmation,
    total: SourceValue,
    reported: EsefDebt,
    debt: Mapping[tuple[str, date], tuple[Decimal | None, ...]],
    currency: str,
) -> Confirmation:
    amount, facts = reported
    original = total.observation.value
    if _within_tolerance(original, amount):
        return confirmation
    filing = facts[0].origin
    parts = debt.get((total.origin, total.observation.provider_key), (None, None, None))
    long_term, short_term, lease = parts
    if long_term is not None and short_term is not None:
        amounts = (long_term, short_term, lease if lease is not None else Decimal(0))
        combined = sum(amounts, Decimal(0))
        if _within_tolerance(combined, amount):
            esef_facts = " + ".join(f"{fact.source_path} {fact.value}" for fact in facts)
            eodhd_parts = " + ".join(
                f"{tag} {value}" for tag, value in zip(DEBT_PARTS, amounts, strict=True)
            )
            notice = (
                f"ESEF {amount} {currency} (filing {filing}: {esef_facts}) komt overeen met "
                f"EODHD-delen {eodhd_parts} = {combined} {currency}; "
                f"EODHD-totaal {original} {currency} telt niet"
            )
            return replace(
                confirmation,
                status="afgeleid",
                values=(),
                value=amount,
                currency=currency,
                derived=facts,
                notice=_joined_notice(confirmation, notice),
            )
    notice = (
        f"ESEF {amount} {currency} (filing {filing}) wijkt meer dan 0,5% af van "
        f"EODHD-totaal {original} {currency}; EODHD telt"
    )
    return replace(confirmation, notice=_joined_notice(confirmation, notice))


def _joined_notice(confirmation: Confirmation, notice: str) -> str:
    return "; ".join(n for n in (confirmation.notice, notice) if n)


def with_notices(
    result: ConfirmationResult, notices: Mapping[CombinationKey, str]
) -> ConfirmationResult:
    """Voeg per combinatie de melding toe aan haar bevestiging."""
    return replace(
        result,
        confirmations=tuple(
            replace(c, notice=_joined_notice(c, notices[key]))
            if (key := (c.concept, _target(c))) in notices
            else c
            for c in result.confirmations
        ),
    )


def with_gross_debt(  # noqa: PLR0913 — de invoer blijft expliciet
    result: ConfirmationResult,
    current: Mapping[CombinationKey, CurrentChoice],
    calendar: Iterable[FiscalPeriod],
    *,
    debt: Mapping[tuple[str, date], tuple[Decimal | None, ...]],
    checks: Iterable[FilingCheck] = (),
    currency: str | None,
) -> ConfirmationResult:
    """Bruto schuld zonder leases als afleiding (bruto-schuld-grote-jaarverslagen).

    Alleen op het einde van een boekjaar waar `bruto_schuld_zonder_leases` ontbreekt (geen
    bronwaarde en geen keuze) en waar `bruto_schuld_totaal` en `leaseverplichtingen` allebei
    tellen zoals in een nieuw snapshot (`_counted_value`). Elk van beide moet tellen uit een
    EODHD-jaarwaarde alleen: in de rekenvaluta `currency`, zonder keuze en zonder dat een
    document- of ESEF-waarde haar pas bruikbaar maakt (zoals een leveranciersnul). Beide
    jaarwaarden komen uit dezelfde levering en hebben dezelfde balansdatum. Dan is de waarde het
    verschil: status `afgeleid`, als `derived` die twee EODHD-jaarwaarden (eerst het totaal) en
    een melding met beide en de formule. Een gelijke tweede bron naast EODHD verandert de waarde
    niet en mag. Het totaal moet de leases precies één keer bevatten: binnen 0,5% van
    `longTermDebt` + `shortLongTermDebt` (`debt`, per EODHD-levering en balansdatum) + de leases
    (esef-tags-en-grote-jaarverslagen). Anders, of bij een negatief verschil, volgt geen
    afleiding maar een melding met reden in `notices`.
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
        total = _counted_value((_GROSS_DEBT_TOTAL, day), found, current, calendar, checks, currency)
        leases = _counted_value((_LEASES, day), found, current, calendar, checks, currency)
        if total is None or leases is None:
            # MA3: telt alleen het totaal of alleen de leases, dan blijft het begrip
            # ontbrekend; komt die ene waarde uit een document of keuze, dan een melding.
            missing, single = (_GROSS_DEBT_TOTAL, leases) if total is None else (_LEASES, total)
            alone = (
                None if single is None else _yearly_alone(single, found, calendar, checks, currency)
            )
            if isinstance(alone, str):
                notices.append((key, f"niet afgeleid: {missing} telt niet; {alone}"))
            continue
        difference = total.value - leases.value
        formula = (
            f"{_GROSS_DEBT_TOTAL} {total.value} {currency} - {_LEASES} {leases.value} "
            f"{currency} = {difference} {currency}"
        )
        pair, reason = _gross_debt_sources(total, leases, found, calendar, checks, currency)
        if reason is None and difference < 0:
            reason = "het verschil is negatief"
        if pair is not None and reason is None:
            reason = _debt_mismatch(*pair, debt)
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
                derived=(_snapshot_source(pair[0]), _snapshot_source(pair[1])),
                value=difference,
                currency=currency,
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


def _counted_value(  # noqa: PLR0913, PLR0917 — de invoer blijft expliciet
    key: CombinationKey,
    found: Mapping[CombinationKey, Confirmation],
    current: Mapping[CombinationKey, CurrentChoice],
    calendar: tuple[FiscalPeriod, ...],
    checks: tuple[FilingCheck, ...],
    currency: str | None,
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
    problems, _, _ = _taken_problems(taken, choices, calendar, checks, currency)
    return taken if problems == [] else None


def _gross_debt_sources(  # noqa: PLR0913, PLR0917 — de invoer blijft expliciet
    total: SnapshotValue,
    leases: SnapshotValue,
    found: Mapping[CombinationKey, Confirmation],
    calendar: tuple[FiscalPeriod, ...],
    checks: tuple[FilingCheck, ...],
    currency: str | None,
) -> tuple[tuple[SourceValue, SourceValue] | None, str | None]:
    """De EODHD-jaarwaarden van totaal en leases waaruit de afleiding volgt, of de reden
    waarom die er niet zijn: een keuze, geen EODHD-jaarwaarde, niet de rekenvaluta, een waarde die
    alleen dankzij een document of ESEF telt, twee leveringen of twee balansdatums."""
    yearly: list[list[SourceValue]] = []
    for value in (total, leases):
        alone = _yearly_alone(value, found, calendar, checks, currency)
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
    return same_date[0], None


_TOLERANCE = Decimal("0.005")  # 0,5% tussen bronnen (canonieke validatie)


def _within_tolerance(value: Decimal, reference: Decimal) -> bool:
    return abs(value - reference) <= _TOLERANCE * abs(reference)


def _debt_mismatch(
    total: SourceValue,
    leases: SourceValue,
    debt: Mapping[tuple[str, date], tuple[Decimal | None, ...]],
) -> str | None:
    """De reden waarom `shortLongTermDebtTotal` de leases niet precies één keer bevat: het
    ligt niet binnen 0,5% van `longTermDebt` + `shortLongTermDebt` + `capitalLeaseObligations`
    in dezelfde levering op die balansdatum; None als het dat wel doet."""
    parts = debt.get((total.origin, total.observation.provider_key), (None, None))
    long_term, short_term = parts[:2]
    lease = leases.observation.value
    if long_term is None or short_term is None:
        return (
            f"longTermDebt {'ontbreekt' if long_term is None else long_term} + "
            f"shortLongTermDebt {'ontbreekt' if short_term is None else short_term} + "
            f"capitalLeaseObligations {lease}: som onbekend"
        )
    expected = long_term + short_term + lease
    if _within_tolerance(total.observation.value, expected):
        return None
    return (
        f"shortLongTermDebtTotal {total.observation.value} ligt meer dan 0,5% van "
        f"longTermDebt {long_term} + shortLongTermDebt {short_term} + "
        f"capitalLeaseObligations {lease} = {expected}"
    )


def _yearly_alone(
    value: SnapshotValue,
    found: Mapping[CombinationKey, Confirmation],
    calendar: tuple[FiscalPeriod, ...],
    checks: tuple[FilingCheck, ...],
    currency: str | None,
) -> list[SourceValue] | str:
    """De EODHD-jaarwaarden waarmee `value` op zichzelf telt, of de reden waarom er geen is."""
    if value.origin == "keuze":
        return f"{value.concept} telt uit een keuze"
    if currency is None or value.currency != currency:
        return f"valuta {value.currency}, rekenvaluta {currency or 'onbekend'}"
    candidates = [
        v
        for v in found[value.concept, _target(value)].values
        if v.source == "eodhd"
        and v.observation.period_kind == "boekjaar"
        and v.observation.value == value.value
    ]
    if not candidates:
        return f"{value.concept} telt uit een document of ESEF, niet uit EODHD"
    alone = [v for v in candidates if _counts_alone(value, v, calendar, checks, currency)]
    if not alone:
        return f"{value.concept} telt alleen dankzij een document of ESEF"
    return alone


def _counts_alone(
    taken: SnapshotValue,
    source: SourceValue,
    calendar: tuple[FiscalPeriod, ...],
    checks: tuple[FilingCheck, ...],
    currency: str | None,
) -> bool:
    """De waarde telt ook met alleen deze EODHD-jaarwaarde als bron, zonder document of ESEF."""
    alone = replace(
        taken, origin="bevestigd", sources=(_snapshot_source(source),), document_confirmed=False
    )
    problems, _, _ = _taken_problems(alone, {}, calendar, checks, currency)
    return problems == []


def _deciding_sources(
    value: SnapshotValue, current: Mapping[CombinationKey, CurrentChoice]
) -> set[SourceKind]:
    """De bronsoorten waarlangs de waarde telt: bij een keuze alleen de gekozen bron,
    anders alle dragende bronnen. Bij TTM staven de documenten de onderliggende kwartalen."""
    if value.origin != "keuze":
        kinds = {s.source for s in value.sources}
        if kinds == {"eodhd", "document"} and not value.document_confirmed:
            kinds.discard("document")
        return kinds
    found = current.get((value.concept, _target(value)))
    if found is None or found.choice.id != value.choice_id:
        raise ValueError(f"{value.concept}: keuze {value.choice_id} staat niet bij de keuzes")
    return {found.choice.source}


def snapshot_rulings(
    confirmations: Iterable[Confirmation], current: Mapping[CombinationKey, CurrentChoice]
) -> tuple[Ruling, ...]:
    """Combinaties zonder keuze die niet ontbreken: een conflict wordt conflicterend, een
    controleblokkade zonder documentonderbouwing ongeldig, met reden. Een geblokkeerd
    tekstbegrip (`_outdated_guidance`) ontbreekt, met reden."""
    rulings: list[Ruling] = []
    for item in confirmations:
        key = (item.concept, _target(item))
        if key in current and not current[key].expired:
            continue
        if item.status == "conflict":
            rulings.append(Ruling(item.concept, key[1], "conflicterend", item.reason or "conflict"))
        elif item.blocked is not None and item.status in ("leidend", "bevestigd"):
            missing = is_text(item.concept)
            rulings.append(
                Ruling(item.concept, key[1], "ontbrekend" if missing else "ongeldig", item.blocked)
            )
    return tuple(rulings)


# Spec 33: de balansposten van de opening, in deze volgorde.
OPENING_CONCEPTS = (
    "liquide_middelen",
    "bruto_schuld_totaal",
    "voorraden",
    "handelsvorderingen",
    "schulden_aan_leveranciers",
)


_QUARTER_BALANCE = "Financials.Balance_Sheet.quarterly."


# Een kwartaalsleutel tot zoveel dagen na het boekjaareinde beschrijft dat boekjaareinde: EODHD
# zet het einde van een 52/53-weeks boekjaar op de laatste dag van de maand.
Q4_MARGE = timedelta(days=31)


def opening_values(  # noqa: PLR0913 — de invoer blijft expliciet
    calendar: Iterable[FiscalPeriod],
    values: Iterable[SourceValue],
    reference_date: date,
    balance_keys: Iterable[date] = (),
    currency: str | None = None,
    *,
    manual: Iterable[ManualObservation] = (),
    year_values: Iterable[SnapshotValue] = (),
) -> tuple[tuple[SnapshotValue, ...], tuple[Ruling, ...]]:
    """De openingsdatum (spec 33): de nieuwste EODHD-kwartaalsleutel meer dan 31 dagen na het
    laatste boekjaareinde en uiterlijk op de peildatum; een eerdere sleutel (de Q4-sleutel
    31 december na een einde op 28 december) beschrijft dat boekjaareinde; de jaaruitlijning
    van `_eodhd_links` blijft ongewijzigd. Zijn de vijf
    `OPENING_CONCEPTS` daar alle geldig (dezelfde regels als de volledigheidscontrole), dan
    staan ze op de peildatum, met de kwartaaldatum in de bron en als één bron (`bevestigd`,
    alleen EODHD), zoals de aandelenstand. Levert die balans één tot vier geldige posten, dan
    vult een actieve documentwaarde (`manual`) een ontbrekende post aan als haar stand hooguit
    `Q4_MARGE` van de kwartaalsleutel ligt (kwartaalopening-uit-kwartaalbericht): bron
    `document`, met de kwartaalsleutel als datum, zodat de vijf posten één datum delen.
    Ontbreekt daarna nog een werkkapitaalpost terwijl kas en bruto schuld er zijn, dan neemt de
    opening de eenduidige snapshotwaarde van die post op het boekjaareinde uit `year_values`
    (werkkapitaalpost-uit-jaarbalans): op de peildatum, met het boekjaareinde als datum in elke
    bron. Anders geen waarden en per begrip een uitspraak `ontbrekend` met de oorzaak: de analyse
    opent dan op het boekjaareinde. Zonder boekjaar vóór de peildatum, of met de peildatum op
    een boekjaareinde, niets.

    `balance_keys` zijn de kwartaalsleutels van de balans in de levering, ook van rijen zonder
    genormaliseerde post: een nieuwere rij met alleen `totalAssets` telt dus als laatste balans."""
    balance = _opening_balance(calendar, values, reference_date, balance_keys, currency)
    if balance is None:
        return (), ()
    if isinstance(balance, str):
        return (), tuple(Ruling(c, reference_date, "ontbrekend", balance) for c in OPENING_CONCEPTS)
    key, found, invalid = balance
    if len(invalid) < len(OPENING_CONCEPTS):
        for concept in tuple(invalid):
            document = _opening_document(manual, concept, key, reference_date, currency)
            if document is not None:
                found[concept] = document
                del invalid[concept]
    if invalid and not invalid.keys() & set(OPENING_CONCEPTS[:2]):
        for concept in tuple(invalid):
            fallback = _opening_year_value(year_values, concept, reference_date, calendar)
            if fallback is not None:
                found[concept] = fallback
                del invalid[concept]
    if not invalid:
        return tuple(
            found[c] for c in (*OPENING_CONCEPTS, "kortlopende_beleggingen") if c in found
        ), ()
    shown = "; ".join(invalid.values())
    reason = f"de EODHD-kwartaalbalans van {key} is niet bruikbaar ({shown})"
    return (), tuple(Ruling(c, reference_date, "ontbrekend", reason) for c in OPENING_CONCEPTS)


def opening_gaps(
    calendar: Iterable[FiscalPeriod],
    values: Iterable[SourceValue],
    reference_date: date,
    balance_keys: Iterable[date] = (),
    currency: str | None = None,
) -> tuple[date, tuple[str, ...]] | None:
    """De kwartaalsleutel van de openingsbalans en haar ontbrekende of ongeldige posten, als
    die balans één tot vier geldige `OPENING_CONCEPTS` levert; anders None
    (kwartaalopening-uit-kwartaalbericht): alleen die posten vraagt de cijferrun aan een
    kwartaalbericht."""
    balance = _opening_balance(calendar, values, reference_date, balance_keys, currency)
    if balance is None or isinstance(balance, str):
        return None
    key, _, invalid = balance
    if not invalid or len(invalid) == len(OPENING_CONCEPTS):
        return None
    return key, tuple(invalid)


def _opening_balance(
    calendar: Iterable[FiscalPeriod],
    values: Iterable[SourceValue],
    reference_date: date,
    balance_keys: Iterable[date],
    currency: str | None,
) -> tuple[date, dict[str, SnapshotValue], dict[str, str]] | str | None:
    """De nieuwste toegestane EODHD-kwartaalbalans: haar sleutel, de geldige posten als
    snapshotwaarde en per ontbrekende of ongeldige verplichte post de oorzaak. Een reden als
    er geen balans is; None zonder boekjaar vóór de peildatum of met de peildatum op een
    boekjaareinde."""
    ends = [p.end for p in calendar if p.kind == "boekjaar" and p.end <= reference_date]
    if not ends or max(ends) == reference_date:
        return None
    year_end = max(ends)

    # Eerst de nieuwste sleutel van de hele kwartaalbalans, dan pas de vijf posten daarop: een
    # onvolledige laatste balans valt terug, ook als een eerder kwartaal compleet is.
    def allowed(key: date) -> bool:
        return year_end + Q4_MARGE < key <= reference_date

    rows = [
        v
        for v in values
        if v.source == "eodhd"
        and v.observation.period_kind == "kwartaal"
        and v.observation.source_path.startswith(_QUARTER_BALANCE)
        and allowed(v.observation.provider_key)
    ]
    keys = {v.observation.provider_key for v in rows} | {k for k in balance_keys if allowed(k)}
    if not keys:
        return f"geen EODHD-kwartaalbalans later dan 31 dagen na {year_end} tot en met de peildatum"
    key = max(keys)
    at = {
        v.observation.concept: v
        for v in rows
        if v.observation.provider_key == key
        and v.observation.concept in (*OPENING_CONCEPTS, "kortlopende_beleggingen")
    }
    found: dict[str, SnapshotValue] = {}
    invalid: dict[str, str] = {}
    for concept in (*OPENING_CONCEPTS, "kortlopende_beleggingen"):
        value = at.get(concept)
        optional = concept == "kortlopende_beleggingen"
        if optional and len({v.origin for v in at.values()}) != 1:
            continue
        if value is None:
            if not optional:
                invalid[concept] = f"{concept} ontbreekt"
            continue
        row = value.observation
        problem = _opening_value_problem(row, reference_date, currency)
        if problem is not None:
            if not optional:
                invalid[concept] = f"{concept}: {problem}"
            continue
        found[concept] = SnapshotValue(
            concept,
            None,
            reference_date,
            row.value,
            row.unit,
            row.currency,
            "bevestigd",
            (SnapshotSource("eodhd", value.origin, row.source_path, row.value, key),),
            document_confirmed=False,
        )
    return key, found, invalid


def _opening_document(
    manual: Iterable[ManualObservation],
    concept: str,
    key: date,
    reference_date: date,
    currency: str | None,
) -> SnapshotValue | None:
    """De documentwaarde van een ontbrekende openingspost: een actieve stand van `concept`
    hooguit `Q4_MARGE` van de kwartaalsleutel, geldig zoals een EODHD-post; de dichtstbijzijnde,
    bij gelijke afstand de laatst vastgelegde. None zonder zo'n waarde."""
    candidates = sorted(
        (
            o
            for o in manual
            if o.concept == concept
            and o.withdrawn_at is None
            and o.period_start is None
            and abs(o.period_end - key) <= Q4_MARGE
        ),
        key=lambda o: (abs(o.period_end - key), -o.recorded_at.timestamp()),
    )
    for observation in candidates:
        row = document_value(observation).observation
        if _opening_value_problem(row, reference_date, currency, "document") is not None:
            continue
        return SnapshotValue(
            concept,
            None,
            reference_date,
            row.value,
            row.unit,
            row.currency,
            "bevestigd",
            (SnapshotSource("document", str(observation.id), row.source_path, row.value, key),),
            document_confirmed=True,
        )
    return None


def _opening_year_value(
    year_values: Iterable[SnapshotValue],
    concept: str,
    reference_date: date,
    calendar: Iterable[FiscalPeriod],
) -> SnapshotValue | None:
    """De werkkapitaalpost van het laatste boekjaareinde die een opening daar zou gebruiken:
    één bedrag op die datum, als bevestigde waarde op de peildatum met het boekjaareinde als
    datum in elke bron, zodat de analyse haar als jaarwaarde herkent. None zonder eenduidige
    waarde of voor kas en schuld."""
    if concept not in OPENING_CONCEPTS[2:]:
        return None
    year_end = max(p.end for p in calendar if p.kind == "boekjaar" and p.end <= reference_date)
    items = [
        v
        for v in year_values
        if v.concept == concept
        and v.period is None
        and v.on_date == year_end
        and v.unit == "bedrag"
    ]
    if len(items) != 1:
        return None
    return replace(
        items[0],
        on_date=reference_date,
        origin="bevestigd",
        sources=tuple(replace(s, on_date=year_end) for s in items[0].sources),
        choice_id=None,
        choice_reason=None,
    )


def _opening_value_problem(
    row: FinancialObservation,
    reference_date: date,
    currency: str | None,
    source: ObservationSource = "leverancier",
) -> str | None:
    """De eerste reden waarom een openingspost niet telt; een documentwaarde (ook een nul met
    citaat) is geen onbevestigde leveranciersnul."""
    observation = Observation(
        row.concept, row.value, row.unit, row.currency, source, True, on_date=reference_date
    )
    return next(
        iter(_problems(_CONCEPTS[row.concept], reference_date, observation, currency)), None
    )


def _quarter_chain(
    rows: list[FinancialObservation], begin: date, end: date, *, prior: date | None = None
) -> list[FinancialObservation] | str:
    quarters = [r for r in rows if begin <= r.provider_key <= end]
    if len(quarters) != 4 or quarters[-1].provider_key != end:
        return f"vier kwartaalwaarden van {begin} t/m {end} ontbreken"
    keys = [r.provider_key for r in quarters]
    if prior is not None:
        keys.insert(0, prior)
    if any(not 75 <= (later - earlier).days <= 110 for earlier, later in pairwise(keys)):
        return f"aansluitende kwartaalrijen van {begin} t/m {end} ontbreken"
    expected = [begin, *(r.provider_key + timedelta(days=1) for r in quarters[:-1])]
    if any(
        r.period_start not in (None, start) for r, start in zip(quarters, expected, strict=True)
    ):
        return f"kwartaalperioden van {begin} t/m {end} sluiten volgens de begindatums niet aan"
    return quarters


def _ttm_quarters(
    rows: list[FinancialObservation],
    year: FiscalPeriod,
    key: date,
    currency: str | None,
) -> list[FinancialObservation] | str:
    quarters = sorted(
        (r for r in rows if r.period_kind == "kwartaal" and r.provider_key <= key),
        key=lambda r: r.provider_key,
    )
    if len(quarters) < 5:
        return "vier kwartaalwaarden met een voorafgaande kwartaalrij ontbreken"
    prior = quarters[-5].provider_key
    if not 350 <= (key - prior).days <= 380:
        return (
            "aansluitende kwartaalrijen ontbreken of de voorafgaande rij ligt "
            "niet 350 tot 380 dagen vóór de openingsdatum"
        )
    begin = prior + timedelta(days=1)
    ttm = _quarter_chain(quarters, begin, key, prior=prior)
    if isinstance(ttm, str):
        return ttm
    fiscal = _ttm_year_check(rows, quarters, ttm, year, currency)
    return fiscal if isinstance(fiscal, str) else ttm


def _ttm_year_check(
    rows: list[FinancialObservation],
    quarters: list[FinancialObservation],
    ttm: list[FinancialObservation],
    year: FiscalPeriod,
    currency: str | None,
) -> list[FinancialObservation] | str:
    yearly = [r for r in rows if r.period_kind == "boekjaar"]
    links = eodhd_period_links((year,), {("boekjaar", r.provider_key) for r in yearly})
    if not links:
        return "jaarwaarde voor de kwartaalvergelijking ontbreekt in dezelfde levering"
    annual = [r for r in yearly if r.provider_key == links[0].provider_key]
    if len(annual) != 1:
        return "jaarwaarde voor de kwartaalvergelijking is niet eenduidig"
    end = links[0].provider_key
    fiscal = _quarter_chain([r for r in quarters if r.provider_key <= end][-4:], year.start, end)
    if isinstance(fiscal, str):
        return fiscal
    for row in (*ttm, *fiscal, *annual):
        problem = _opening_value_problem(row, row.provider_key, currency)
        if problem is not None:
            return f"{row.source_path}: {problem}"
    total = sum((r.value for r in fiscal), Decimal(0))
    reference = annual[0].value
    if abs(total - reference) > abs(reference) * Decimal("0.005"):
        return f"kwartaalsom wijkt meer dan 0,5% af van boekjaar {year.label} in dezelfde levering"
    return fiscal


def ttm_values(
    calendar: Iterable[FiscalPeriod],
    values: Iterable[SourceValue],
    reference_date: date,
    opening: tuple[SnapshotValue, ...],
    currency: str | None,
) -> tuple[tuple[SnapshotValue, ...], tuple[Ruling, ...]]:
    """Vier EODHD-kwartalen per stroom op de peildatum; de jaarsomtoets bewijst de kwartalen.
    Bij de omzet ook dezelfde vier kwartalen een jaar eerder, als die de toetsen doorstaan."""
    calendar = tuple(calendar)
    # De nieuwste EODHD-bron: een werkkapitaalpost uit de jaarbalans draagt het boekjaareinde.
    dated = [
        (s.on_date, s) for v in opening for s in v.sources if s.source == "eodhd" and s.on_date
    ]
    if not dated:
        return (), ()
    key, balance = max(dated, key=lambda pair: pair[0])
    year = max(
        (p for p in calendar if p.kind == "boekjaar" and p.end < key),
        key=lambda p: p.end,
    )
    rows = [v.observation for v in values if v.source == "eodhd" and v.origin == balance.origin]
    found: list[SnapshotValue] = []
    missing: list[Ruling] = []
    with localcontext(Context(prec=34)):
        for concept in TTM_CONCEPTS:
            quarters = _ttm_quarters([r for r in rows if r.concept == concept], year, key, currency)
            if isinstance(quarters, str):
                missing.append(
                    Ruling(concept, reference_date, "ontbrekend", f"TTM ontbreekt: {quarters}.")
                )
                continue
            total = sum((r.value for r in quarters), Decimal(0))
            if not total:
                missing.append(
                    Ruling(
                        concept,
                        reference_date,
                        "ontbrekend",
                        "TTM ontbreekt: leveranciersnul zonder bevestiging.",
                    )
                )
                continue
            found.append(_ttm_value(concept, reference_date, quarters, balance.origin, currency))
            if concept == PRIOR_TTM_CONCEPT:
                found.extend(_prior_ttm(calendar, rows, quarters, balance.origin, currency))
    return tuple(found), tuple(missing)


def _ttm_value(
    concept: str,
    on_date: date,
    quarters: list[FinancialObservation],
    origin: str,
    currency: str | None,
) -> SnapshotValue:
    total = sum((r.value for r in quarters), Decimal(0))
    key = quarters[-1].provider_key
    source = SnapshotSource("eodhd", origin, "; ".join(r.source_path for r in quarters), total, key)
    return SnapshotValue(
        concept,
        None,
        on_date,
        total,
        "bedrag",
        currency,
        "bevestigd",
        (source,),
        document_confirmed=False,
    )


def _prior_ttm(
    calendar: Iterable[FiscalPeriod],
    rows: list[FinancialObservation],
    ttm: list[FinancialObservation],
    origin: str,
    currency: str | None,
) -> tuple[SnapshotValue, ...]:
    """Dezelfde EODHD-kwartalen een jaar eerder, met dezelfde toetsen; anders niets."""
    own = [r for r in rows if r.concept == PRIOR_TTM_CONCEPT]
    earlier = [
        r.provider_key
        for r in own
        if r.period_kind == "kwartaal" and r.provider_key < ttm[0].provider_key
    ]
    years = [p for p in calendar if p.kind == "boekjaar" and earlier and p.end < max(earlier)]
    if not years:
        return ()
    key = max(earlier)
    quarters = _ttm_quarters(own, max(years, key=lambda p: p.end), key, currency)
    if isinstance(quarters, str) or not sum((r.value for r in quarters), Decimal(0)):
        return ()
    return (_ttm_value(PRIOR_TTM_CONCEPT, key, quarters, origin, currency),)


def _on_date(item: Confirmation | SnapshotValue) -> date:
    if item.on_date is None:
        raise ValueError(f"{item.concept}: een combinatie heeft een periode óf een datum")
    return item.on_date


def _snapshot_source(value: SourceValue) -> SnapshotSource:
    """De bronwaarde in het snapshot; een EODHD-aandelenstand draagt de kwartaaldatum die
    EODHD bij de stand noemt, ook als zij aan een eerder boekjaareinde is gekoppeld."""
    row = value.observation
    dated = value.source == "eodhd" and row.concept == "aandelen_uitstaand"
    return SnapshotSource(
        value.source, value.origin, row.source_path, row.value, row.provider_key if dated else None
    )


def same_source(
    source: SnapshotSource, kind: SourceKind, origin: str | None, path: str | None
) -> bool:
    """Is `source` de bronwaarde `kind`/`origin`/`path`? Een documentwaarde is één bron per
    waarneming-ID, ook als haar bronpad intussen een nieuwe positie noemt (documentketen 2a);
    een andere bron telt ook op het bronpad."""
    if (source.source, source.origin) != (kind, origin):
        return False
    return kind == "document" or source.source_path == path


def _chosen_value(choice: Choice, confirmation: Confirmation | None) -> SnapshotValue:
    """De gekozen waarde met alle bronwaarden die haar dragen: de gekozen bron en de actieve
    bronwaarden die gelijk zijn of bij een periodecombinatie hooguit 0,5% afwijken
    (esef-leidend-7, zoals `with_choices`), in de volgorde van automatische opname. Een
    filing die niet telt (`Confirmation.counted`) draagt haar niet, ook met dezelfde waarde,
    tenzij ze de gekozen bron is. `document_confirmed` alleen als een documentwaarde bij die
    bronnen staat."""
    target = choice.target
    chosen = (choice.value, choice.unit, choice.currency)
    own = SnapshotSource(choice.source, choice.origin, choice.source_path, choice.value)
    values, counted = (
        ((), ()) if confirmation is None else (confirmation.values, confirmation.counted)
    )
    carrying = [
        _snapshot_source(v)
        for v in values
        if (_key(v) == chosen or _near(v, chosen)) and (v.source != "esef" or v.origin in counted)
    ]
    if not any(same_source(s, own.source, own.origin, own.source_path) for s in carrying):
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
    nul (esef-leidend-4) heeft als bronnen het jaaranker en de aanwezige EODHD-kwartalen.
    Een afgeleid schuldtotaal bewaart de getelde ESEF-feiten en bruto schuld zonder leases
    bewaart beide bronwaarden van het verschil."""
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
            currency=confirmation.currency,
            origin="afgeleid",
            sources=confirmation.derived,
            document_confirmed=False,
        )
    lead = confirmation.values[0]  # de getelde ESEF-waarde staat vooraan
    carrying = [
        v
        for v in confirmation.values
        if _confirms(v, lead) and (v.source != "esef" or v.origin in confirmation.counted)
    ]
    if is_text(confirmation.concept):  # alleen het document dat telt (`_text_confirmation`)
        carrying = [lead]
    first = carrying[0].observation
    return SnapshotValue(
        concept=confirmation.concept,
        period=confirmation.period,
        on_date=confirmation.on_date,
        value=first.value,
        unit=first.unit,
        currency=first.currency,
        origin="bevestigd",
        sources=tuple(_snapshot_source(v) for v in carrying),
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
    obligations: Mapping[str, PeriodRequirement],
    checks: Iterable[FilingCheck] = (),
    currency: str | None = None,
) -> ConfirmationOverview:
    """De bevestiging (`result`, naast de keuzes) als overzicht; niets wordt gekozen.

    Daarnaast de vereiste combinaties van bedragen en aantallen volgens de catalogus en de
    kalender op `reference_date`, zoals de volledigheidscontrole ze afleidt: een vereiste
    combinatie in de kalender zonder bronwaarde is `ontbrekend`; `obligations` is de verplichting
    per begrip, zoals bij `check_completeness`. Een vereiste periode die de
    kalender mist, is geen combinatie maar een tekort, met reden. Een combinatie met een
    ingetrokken waarneming of een keuze blijft staan, ook zonder actieve bronwaarde
    (`ontbrekend`). Opgeslagen waarnemingen en keuzes van vervallen begrippen blijven
    leesbaar. `choices` staat oudste eerst. `checks` zijn de controles van de
    geselecteerde filings; Evidence deelt de regels zelf in (`usable`, `attention`).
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
    # Een tekstbegrip staat op de peildatum, ook zonder waarde (documentketen 4a).
    texts = (c.key for c in CATALOG if c.unit == "tekst" and periods)
    keys.update(dict.fromkeys((key, reference_date) for key in texts))
    for concept in CATALOG:
        if concept.unit not in ("bedrag", "aantal"):
            continue
        requirements, missing = _expand(concept.periods, periods, reference_date)
        needed, _ = _expand(obligations.get(concept.key), periods, reference_date)
        for requirement in requirements:
            if _calendar_label(calendar, requirement) is not None:
                keys.setdefault((concept.key, requirement))
        required.update((concept.key, requirement) for requirement in needed)
        for gap in missing:
            gaps.setdefault(gap, []).append(concept.key)
    retired: dict[CombinationKey, tuple[list[ManualObservation], list[Choice]]] = {}
    # Een stand per kwartaaleinde (kwartaalopening) koppelt niet aan een boekjaar; hij staat
    # met zijn documentwaarde en citaat op een eigen regel.
    quarter = _quarter_stocks(manual, found)
    for observation in manual:
        key = (observation.concept, _observation_target(observation))
        if observation.concept not in _CONCEPTS:
            stored, _ = retired.setdefault(key, ([], []))
            stored.append(observation)
        elif observation.withdrawn_at is not None and not is_text(observation.concept):
            keys.setdefault(key)  # een tekstbegrip toont zijn ingetrokken citaten op de peildatum
    for choice in choices:
        key = (choice.concept, choice.target)
        if choice.concept in _CONCEPTS:
            keys.setdefault(key)
        else:
            _, selections = retired.setdefault(key, ([], []))
            selections.append(choice)
    notices = dict(result.notices)
    for key in notices:  # een melding met reden krijgt altijd een regel
        keys.setdefault(key)
    observations = {str(o.id): o for o in manual}
    checks = tuple(checks)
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
            notices.get(key),
            required=key in required,
            currency=currency,
        )
        for key in sorted(
            (
                key
                for key in keys
                if key[0] in _CONCEPTS
                and key != ("aandelen_uitstaand", reference_date)
                and key not in quarter
            ),
            key=_combination_order,
        )
    ]
    rows.extend(_quarter_row(key, quarter[key]) for key in sorted(quarter, key=_combination_order))
    rows.extend(
        _retired_row(key, stored, selections, current.get(key))
        for key, (stored, selections) in retired.items()
    )
    return ConfirmationOverview(
        tuple(rows),
        tuple(CalendarGap(reason, tuple(keys)) for reason, keys in gaps.items()),
        checks,
    )


def _quarter_stocks(
    manual: Iterable[ManualObservation], coupled: Collection[CombinationKey]
) -> dict[CombinationKey, list[ManualObservation]]:
    """De documentstanden per kwartaaleinde die niet aan een boekjaar koppelen."""
    found: dict[CombinationKey, list[ManualObservation]] = {}
    for observation in manual:
        key = (observation.concept, _observation_target(observation))
        if (
            observation.period_kind == "kwartaal"
            and observation.period_start is None
            and observation.concept in _CONCEPTS
            and not is_text(observation.concept)
            and key not in coupled
        ):
            found.setdefault(key, []).append(observation)
    return found


def _quarter_row(key: CombinationKey, stored: list[ManualObservation]) -> OverviewRow:
    """Een documentstand per kwartaaleinde: telt alleen als openingspost (`opening_values`),
    dus geen keuze en geen eigen bruikbare combinatie."""
    concept, target = key
    active = tuple(
        OverviewValue(document_value(o), o, choosable=False)
        for o in stored
        if o.withdrawn_at is None
    )
    return OverviewRow(
        concept=concept,
        required=False,
        unit=stored[0].unit,
        period=None,
        on_date=target if isinstance(target, date) else None,
        calendar_label=stored[0].period_label,
        status="één bron" if active else "ontbrekend",
        reason=None,
        values=active,
        withdrawn=tuple(o for o in stored if o.withdrawn_at is not None),
        current=None,
        history=(),
        choice_needed=False,
    )


def _retired_row(
    key: CombinationKey,
    stored: list[ManualObservation],
    selections: list[Choice],
    current: CurrentChoice | None,
) -> OverviewRow:
    """Toon de vastgelegde waarden en keuzes. Het kalenderlabel dient voor nieuwe invoer."""
    concept, target = key
    active = tuple(
        OverviewValue(document_value(o), o, choosable=False)
        for o in stored
        if o.withdrawn_at is None
    )
    return OverviewRow(
        concept=concept,
        required=False,
        unit=stored[0].unit if stored else selections[-1].unit,
        period=target if isinstance(target, ReportingPeriod) else None,
        on_date=None if isinstance(target, ReportingPeriod) else target,
        calendar_label=None,
        status="één bron" if active else "ontbrekend",
        reason="Dit begrip is uit de catalogus gehaald.",
        values=active,
        withdrawn=tuple(o for o in stored if o.withdrawn_at is not None),
        current=replace(current, expired=True) if current is not None else None,
        history=tuple(
            choice
            for choice in reversed(selections)
            if current is None or choice.id != current.choice.id
        ),
        choice_needed=False,
    )


def open_requirements(
    calendar: Iterable[FiscalPeriod],
    rows: Iterable[OverviewRow],
    reference_date: date,
    read: Collection[str],
) -> tuple[OverviewRow, ...]:
    """De regels van het overzicht (`overview`) die een vereiste combinatie van een bedrag of
    aantal in de kalender zijn en die een nieuw snapshot nu niet bruikbaar opneemt
    (documentcijfers: alleen deze worden gevraagd). Alleen begrippen in `read`, de
    leesbehoefte van rekenkern, rapport en modelvragen, met de perioden uit de catalogus. Een
    begrip met bron E komt alleen van de leverancier en wordt nooit in een document gezocht
    (bruto-schuld-grote-jaarverslagen)."""
    required = _readable_requirements(calendar, reference_date, read)
    return tuple(
        row
        for row in rows
        if row.calendar_label is not None
        and not row.usable
        and (row.concept, row.period if row.period is not None else row.on_date) in required
    )


def single_source_requirements(
    calendar: Iterable[FiscalPeriod],
    rows: Iterable[OverviewRow],
    reference_date: date,
    read: Collection[str],
    ends: Collection[date] | None,
) -> tuple[OverviewRow, ...]:
    """De vereiste combinaties uit `open_requirements` over een periode (geen stand op een
    datum) met status `leidend` of `één bron` die op ESEF, SEC of EODHD rusten: een
    documentwaarde kan ze bevestigen (`_confirms`), dus ook een gewone cijferrun vraagt ze
    (automatisch-nalezen). Alleen perioden met een einde in `ends`, de periode-einden van het
    document; None bij een document zonder bekende periode: niets sluit het uit. Een
    combinatie die alleen op een document rust valt erbuiten."""
    required = _readable_requirements(calendar, reference_date, read)
    return tuple(
        row
        for row in rows
        if row.calendar_label is not None
        and row.period is not None
        and (ends is None or row.period.end in ends)
        and row.status in ("leidend", "één bron")
        and any(v.value.source != "document" for v in row.values)
        and (row.concept, row.period) in required
    )


def _readable_requirements(
    calendar: Iterable[FiscalPeriod], reference_date: date, read: Collection[str]
) -> set[tuple[str, Requirement]]:
    """De vereiste combinaties van een bedrag of aantal in `read` die een document kan
    leveren: zonder bron E, met de perioden uit de catalogus."""
    periods = tuple(p.period for p in calendar)
    return {
        (concept.key, requirement)
        for concept in CATALOG
        if concept.key in read
        and concept.unit in ("bedrag", "aantal")
        and concept.expected_source != "E"
        for requirement in _expand(concept.periods, periods, reference_date)[0]
    }


def row_waits(  # noqa: PLR0913, PLR0917 — de invoer blijft expliciet
    calendar: Iterable[FiscalPeriod],
    rows: Iterable[OverviewRow],
    reference_date: date,
    searches: Iterable[ReportSearch],
    documents: Iterable[Document],
    read: Collection[str],
) -> dict[tuple[str, str], RowWait]:
    """Per (begrip, `calendar_label`) waarop een regel uit `open_requirements` zonder
    documentwaarde wacht; alleen uitleg, uit opgeslagen zoekruns en documenten. Een regel met
    een documentwaarde, een conflict of een blokkade krijgt geen wacht: daar zegt `attention`
    al waarom."""
    searches, documents = tuple(searches), tuple(documents)
    active = [d for d in documents if d.withdrawn_at is None]
    periods = document_periods(searches, documents)
    missing = {o.period.label: o for o in open_periods(searches, documents)}
    requested = {p.label for search in searches for p in search.periods}

    def newest(document: Document) -> tuple[date, datetime]:
        found = periods.get(document.id, ())
        run = document.figures
        return (
            found[-1].end if found else date.min,
            run.started_at if run else datetime.min.replace(tzinfo=UTC),
        )

    by_newest = sorted(active, key=newest, reverse=True)
    waits: dict[tuple[str, str], RowWait] = {}
    for row in open_requirements(calendar, rows, reference_date, read):
        label = row.calendar_label
        if (
            label is None
            or row.status == "conflict"
            or row.blocked is not None
            or any(v.value.source == "document" for v in row.values)
        ):
            continue
        wait = _row_wait(row.concept, label, missing, requested, by_newest, periods)
        if wait is not None:
            waits[row.concept, label] = wait
    return waits


def _row_wait(  # noqa: PLR0913, PLR0917 — de invoer blijft expliciet
    concept: str,
    label: str,
    missing: Mapping[str, OpenPeriod],
    requested: set[str],
    documents: list[Document],
    periods: Mapping[UUID, tuple[ReportPeriod, ...]],
) -> RowWait | None:
    """De eerste passende wacht van spec 37; `documents` zijn de actieve, nieuwste periode
    eerst."""
    if label in missing:
        return RowWait("ontbreekt", label, candidate=missing[label].candidate)
    for document in documents:
        run = document.figures
        if run is None or run.status != "gereed":
            continue
        for rejection in run.rejections:
            if (rejection.concept, rejection.period) == (concept, label):
                return _document_wait(
                    "afgewezen",
                    label,
                    document,
                    periods,
                    # Alleen een positie uit de huidige uitleesronde (documentketen 2b).
                    position=_readable(document, rejection.position)
                    if document.extraction is not None
                    and run.text_run_id == document.extraction.text_run_id
                    else None,
                    reason=rejection.reason,
                )
    covering = [d for d in documents if any(p.label == label for p in periods.get(d.id, ()))]
    for document in covering:
        blocked = _reading_blocked(document)
        if blocked is not None:
            return _document_wait("lezen", label, document, periods, reason=blocked)
    if covering:
        document = covering[0]
        read_at = None if document.figures is None else document.figures.finished_at
        return _document_wait("geen_waarde", label, document, periods, read_at=read_at)
    if label not in requested:
        return RowWait("niet_gezocht", label)
    return None


def _readable(document: Document, position: int | None) -> int | None:
    """`position` als de lezer haar kan openen: binnen de pagina's of passages van de laatste
    geslaagde extractie met tekst (1 tot en met haar aantal); anders None."""
    extraction = document.extraction
    if (
        position is None
        or extraction is None
        or not extraction.has_text
        or extraction.item_count is None
    ):
        return None
    return position if 1 <= position <= extraction.item_count else None


_EXTRACTION_WORDS = {"geen_tekst": "geen tekst", "bezig": "extractie bezig"}


def _reading_blocked(document: Document) -> str | None:
    """Wat het lezen van cijfers uit `document` tegenhoudt, in de woorden en de volgorde van
    Documenten; None als de laatste run gereed is en de extractie niet tegenhoudt."""
    run, extraction = document.figures, document.extraction
    status = None if extraction is None else extraction.status
    if run is not None and run.status == "mislukt":
        return f"cijfers lezen mislukt: {run.reason or 'onbekende reden'}"
    if extraction is not None and status == "mislukt":
        return f"uitlezen mislukt: {extraction.reason or 'onbekende reden'}"
    if status in _EXTRACTION_WORDS:
        return _EXTRACTION_WORDS[status]
    if run is None or run.status == "bezig":
        return "nog niet gelezen" if run is None else "cijfers worden gelezen"
    return None


def _document_wait(  # noqa: PLR0913 — de invoer blijft expliciet
    kind: RowWaitKind,
    label: str,
    document: Document,
    periods: Mapping[UUID, tuple[ReportPeriod, ...]],
    *,
    position: int | None = None,
    reason: str | None = None,
    read_at: datetime | None = None,
) -> RowWait:
    found = periods.get(document.id, ())
    return RowWait(
        kind,
        label,
        document.id,
        document.source_type,
        found[-1].label if found else document.filename,
        position,
        reason,
        read_at,
    )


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
    notice: str | None = None,
    *,
    required: bool,
    currency: str | None,
) -> OverviewRow:
    """Eén regel; `notice` is de melding bij een combinatie zonder bevestiging
    (`ConfirmationResult.notices`)."""
    concept, target = key
    unit = _CONCEPTS[concept].unit
    if unit not in ("bedrag", "aantal", "tekst"):
        raise ValueError(f"{concept}: het overzicht kent alleen bedragen, aantallen en tekst")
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
    problems, blocked, lifted = _taken_problems(taken, chosen, calendar, checks, currency)
    # Een keuze buiten de rekenvaluta blijft zichtbaar met haar valutamelding, ook zonder
    # haar bron; de overige bronnen beslissen (besluit valuta, punt 2).
    foreign = _foreign_choice(current, currency)
    notice = notice if confirmation is None else confirmation.notice
    if foreign is not None:
        notice = "; ".join(n for n in (notice, foreign) if n)
    conflict = "onopgelost conflict" if status == "conflict" else None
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
        reason=confirmation.reason
        if confirmation is not None
        else _missing_text(concept)
        if unit == "tekst"
        else None,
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
            if o.withdrawn_at is not None
            and (
                o.concept == concept
                if unit == "tekst"
                else (o.concept, _observation_target(o)) == key
            )
        ),
        current=current,
        history=tuple(
            c
            for c in reversed(choices)
            if (c.concept, c.target) == key and (current is None or c.id != current.choice.id)
        ),
        choice_needed=choice_needed,
        notice=notice,
        checks=_period_checks(concept, target, checks) if with_esef else (),
        blocked=blocked,
        usable=problems == [],
        attention=(
            foreign
            if foreign is not None and taken is None
            else _attention(
                required
                or (foreign is not None and taken is not None and taken.currency != currency),
                None if foreign else current,
                problems,
                blocked,
                conflict,
            )
        ),
        automatic=confirmation is not None
        and confirmation.status == "leidend"
        and confirmation.automatic,
        block_lifted=lifted,
        derived_value=None if confirmation is None else confirmation.value,
        derived_currency=None if confirmation is None else confirmation.currency,
    )


def _missing_text(concept: str) -> str:
    """De reden bij een tekstbegrip zonder citaat (documentketen 4a)."""
    if concept in ANNUAL_REPORT_ONLY:
        return "nog geen citaat uit een jaarverslag"
    return "nog geen citaat uit een jaarverslag of kwartaalbericht"


def _foreign_choice(current: CurrentChoice | None, currency: str | None) -> str | None:
    """De melding bij een actuele keuze voor een bedrag buiten de rekenvaluta; None anders."""
    if current is None or currency is None:
        return None
    choice = current.choice
    if choice.unit != "bedrag" or choice.currency == currency:
        return None
    return (
        f"keuze {choice.value} {choice.currency} telt niet: "
        f"valuta {choice.currency}, rekenvaluta {currency}"
    )


def choosable(confirmation: Confirmation, source: SourceKind) -> bool:
    """Accepteert Evidence een keuze van een waarde van `source` in deze bevestiging: bij
    een conflict de bronnen die mogen meetellen; bij één bron of een controleblokkade
    alleen een documentwaarde. Het overzicht en de keuzeroute gebruiken allebei deze regel.
    """
    if confirmation.blocked is not None and source != "document":
        return False
    if confirmation.esef_precedes_eodhd and source == "eodhd":
        return False
    return confirmation.status == "conflict" or (
        confirmation.status == "één bron" and source == "document"
    )


def _taken_problems(
    taken: SnapshotValue | None,
    current: Mapping[CombinationKey, CurrentChoice],
    calendar: tuple[FiscalPeriod, ...],
    checks: tuple[FilingCheck, ...],
    currency: str | None,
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
    problems = _problems(concept, requirement, observation, currency)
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
    een bronconflict."""
    if current is not None and current.expired:
        return "vervallen keuze"
    if not required or problems == []:
        return None
    if conflict is not None:
        return conflict
    if blocked is not None:
        return "controleblokkade"
    if problems:
        return "ongeldige waarde: " + "; ".join(dict.fromkeys(problems))
    return "geen bruikbare waarde"
