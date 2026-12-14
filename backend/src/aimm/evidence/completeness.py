"""Volledigheidscontrole van een snapshot tegen de catalogus (canonical-validatie §5).

Pure functies: geen opslag, geen netwerk, geen klok. Stap 1 vouwt elk begrip uit tot
combinaties van begrip en periode of datum, stap 2 geeft elke combinatie één status,
stap 3 vat samen per begrip en per verplichting. Onbekend blijft onbekend: een
combinatie zonder status beschikbaar heeft geen waarde.

`couple_financials` maakt van genormaliseerde leverancierswaarden invoer voor de controle,
met een expliciete periodekoppeling.

`confirm` geeft per begrip en periode of datum de bronwaarden van ESEF, SEC, EODHD en
handmatige waarnemingen met een documentvindplaats, via de boekjaren uit ESEF en EODHD. EODHD
koppelt aan een boekjaar via de enige EODHD-sleutel van dezelfde soort binnen 7 dagen van
zijn einde.

Besluit D2 (bronvolgorde zonder keuzes): de eerste geldige waarde telt in de vaste volgorde
ESEF > SEC > document > EODHD. Een correctie neemt de plaats in van de bron die zij betwist.
Binnen één bron telt de filing of het document over de laatste verslagperiode. Elk verschil
met een andere bron of binnen één bron, één bron bij een kwartaal, een EODHD-bedrag zonder
document en een mislukte filingtoets worden een melding met bronnen en waarden; niets wacht
op een keuze. Een ongeldige waarde telt nooit, ook niet als terugval. `snapshot_values` neemt
elke combinatie met een geldige waarde op, met haar melding; `snapshot_observations` maakt
daar de invoer voor de controle van.

`with_gross_debt` (bruto-schuld-grote-jaarverslagen) leidt `bruto_schuld_zonder_leases` op
een jaareinde zonder eigen waarde af: de getelde `bruto_schuld_totaal` min de
getelde `leaseverplichtingen`, allebei uit dezelfde EODHD-levering (canonical-validatie §3),
alleen als het totaal de leases precies één keer bevat (esef-tags-en-grote-jaarverslagen).

`overview` (F2.9) zet de bevestiging naast de vereiste combinaties en de ingetrokken
waarnemingen, voor het overzicht in het dossier.
"""

from collections import Counter
from collections.abc import Collection, Iterable, Mapping
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Context, Decimal, localcontext
from itertools import pairwise
from uuid import UUID

from aimm.evidence.actualiteit import document_periods, open_periods, periods_until, year_to_date
from aimm.evidence.catalog import (
    ANNUAL_REPORT_ONLY,
    CATALOG,
    CATALOG_VERSION,
    LISTING_PRICES,
    MARKET_KEYS,
)
from aimm.evidence.contracts import (
    CHECKED_CONCEPTS,
    SOURCE_NAMES,
    CalendarGap,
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
    Document,
    EsefDebt,
    FilingCheck,
    FinancialObservation,
    FinancialPeriodKind,
    FiscalPeriod,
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
    Snapshot,
    SnapshotSource,
    SnapshotValue,
    SourceKind,
    SourceValue,
)
from aimm.evidence.normalization import DEBT_PARTS, PRIOR_TTM_CONCEPT, TTM_CONCEPTS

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
    usable = [o for o in valid if o.chosen]
    if len(usable) == 1:
        return result("beschikbaar", value=usable[0].value)
    if len(usable) > 1:
        return result("conflicterend", reasons=("meerdere gekozen waarnemingen",))
    unusable_chosen = [o for o in matching if o.chosen and problems[id(o)]]
    if unusable_chosen or not valid:
        reasons = [p for o in (unusable_chosen or matching) for p in problems[id(o)]]
        return result("ongeldig", reasons=tuple(dict.fromkeys(reasons)))
    if len({o.value for o in valid}) > 1:
        sources = ", ".join(sorted({o.source for o in valid}))
        return result("conflicterend", reasons=(f"verschillende waarden zonder keuze ({sources})",))
    return result("ontbrekend", reasons=("geen gekozen waarneming",))


UNKNOWN_CURRENCY = "rekenvaluta onbekend"
_SUPPLIER_ZERO = "leveranciersnul zonder bevestiging"
_WRONG_SIGN = "teken past niet bij het begrip"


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
    een gerapporteerde ESEF-nul is geen leveranciersnul."""
    problems: list[str] = []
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
# Besluit D2: de vaste bronvolgorde; de eerste geldige waarde telt.
_SOURCE_ORDER: dict[SourceKind, int] = {"esef": 0, "sec": 1, "document": 2, "eodhd": 3}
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


def confirm(  # noqa: PLR0913 — bronnen, controles en de rekenvaluta
    calendar: Iterable[FiscalPeriod],
    values: Iterable[SourceValue],
    manual: Iterable[ManualObservation] = (),
    checks: Iterable[FilingCheck] = (),
    filing_ends: Mapping[str, date] | None = None,
    *,
    currency: str | None = None,
    reference_date: date | None = None,
    document_ends: Mapping[UUID, date] | None = None,
) -> ConfirmationResult:
    """Per begrip en periode of datum de bronwaarden, de getelde vooraan (besluit D2).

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

    `checks` zijn de rekencontroles van de geselecteerde filings, gekoppeld op begin en
    einde, en `filing_ends` het periode-einde per filing-ID (`ReportReference.period_end`),
    voor een herpresentatie. De verslagperiode van een document is het laatste periode-einde
    uit `document_ends` (de perioden waarvoor een zoekrun het vond) en van zijn actieve
    waarnemingen, ook citaten: bij een verschil binnen de documenten telt het document over de
    laatste verslagperiode, ook voor een vergelijkend cijfer over een eerder jaar.

    Een tekstbegrip (documentketen 4a) koppelt aan de peildatum `reference_date`: elke
    documentwaarde met een verslagperiode die uiterlijk dan eindigt; een latere of zonder
    peildatum telt niet en staat nergens (`_text_confirmation`).

    Een bedrag in een andere valuta dan de rekenvaluta `currency` telt niet zolang een
    andere bronwaarde in de rekenvaluta er is (besluit valuta, punt 2): die bronwaarden
    beslissen, en een melding noemt de weggelaten waarde (`_in_currency`).
    """
    calendar = tuple(calendar)
    checks = tuple(checks)
    values = tuple(values)
    manual = tuple(o for o in manual if o.withdrawn_at is None and o.concept in _CONCEPTS)
    ends = dict(filing_ends or {}) | _document_ends(manual, document_ends or {})
    links, shares = eodhd_value_links(calendar, values)
    periods = {(p.kind, p.start, p.end): p.period for p in calendar}
    period_ends = {p.end for p in calendar}
    groups: dict[tuple[str, _Target], list[SourceValue]] = {}
    uncoupled: list[SourceValue] = []
    documents = [document_value(o) for o in manual]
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
        _in_currency(concept, target, groups[concept, target], checks, ends, currency)
        for concept, target in order
    ]
    return ConfirmationResult(tuple(confirmations), tuple(sorted(uncoupled, key=_value_order)))


def _document_ends(
    manual: Iterable[ManualObservation], known: Mapping[UUID, date]
) -> dict[str, date]:
    """Per waarneming-ID de verslagperiode van haar document (resultaat 1): het periode-einde
    uit de zoekrun (`known`); zonder zoekrun het laatste periode-einde van de actieve
    waarnemingen op dat document."""
    manual = tuple(manual)
    latest = dict(known)
    for o in manual:
        if o.document_id not in known:
            latest[o.document_id] = max(latest.get(o.document_id, o.period_end), o.period_end)
    return {str(o.id): latest[o.document_id] for o in manual}


def _in_currency(  # noqa: PLR0913, PLR0917 — de invoer van `_confirmation` plus de valuta
    concept: str,
    target: _Target,
    values: list[SourceValue],
    checks: tuple[FilingCheck, ...],
    ends: Mapping[str, date],
    currency: str | None,
) -> Confirmation:
    """`_confirmation` over de bronwaarden in de rekenvaluta als die er zijn; anders over
    alle, zodat de volledigheid "valuta X, rekenvaluta Y" meldt."""
    monetary = in_calculation_currency(_CONCEPTS[concept])
    valid = [v for v in values if v.observation.currency == currency]
    if currency is None or not monetary or len(valid) in {0, len(values)}:
        return _confirmation(concept, target, values, checks, ends, currency)
    found = _confirmation(concept, target, valid, checks, ends, currency)
    left_out = "; ".join(
        f"{_label(v)} {_show(v)} telt niet: valuta {v.observation.currency}, rekenvaluta {currency}"
        for v in values
        if v not in valid
    )
    return replace(found, notice=_joined_notice(found, left_out))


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
    documentwaarde en een waarde van een gestructureerde bron (ESEF, SEC of EODHD) die hooguit
    0,5% van elkaar afwijken (bronregel esef-leidend-7, canonieke validatie), in beide
    richtingen: de waarde vooraan telt (besluit D2). Een stand op een datum vergelijkt exact."""
    return _key(value) == _key(lead) or (
        (value.source == "document") != (lead.source == "document") and _near(value, _key(lead))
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


def _rank(
    value: SourceValue, ends: Mapping[str, date], active: Collection[str] = ()
) -> tuple[int, bool, int, str, str]:
    """De plaats in de bronvolgorde (besluit D2): een actieve correctie (`active`) staat op de
    plaats van de bron die zij betwist (en daarvoor); binnen een bron de filing of het
    document over de laatste verslagperiode eerst."""
    disputed = value.disputed
    place = _SOURCE_ORDER[value.source]
    corrects = disputed is not None and value.origin in active
    if disputed is not None and corrects:
        place = min(place, _SOURCE_ORDER[disputed.source])
    end = ends.get(value.origin, date.min)
    return (place, not corrects, -end.toordinal(), value.origin, value.observation.source_path)


def _active_corrections(values: Iterable[SourceValue], ends: Mapping[str, date]) -> set[str]:
    """De correcties die hun bron vervangen: de betwiste waarde is nog de waarde die van die
    bron telt. Herpresenteert een nieuwere filing van die bron het cijfer, of ontbreekt de
    bron, dan telt de correctie als gewone documentwaarde (resultaat 4)."""
    values = tuple(values)
    counted: dict[str, SourceValue] = {}
    for v in sorted((v for v in values if v.disputed is None), key=lambda v: _rank(v, ends)):
        counted.setdefault(v.source, v)
    return {
        v.origin
        for v in values
        if v.disputed is not None
        and (found := counted.get(v.disputed.source)) is not None
        and found.observation.value == v.disputed.value
    }


def _value_problems(
    concept: str, target: _Target, value: SourceValue, currency: str | None
) -> list[str]:
    """Waarom deze bronwaarde op zichzelf niet geldig is, zoals `check_completeness` toetst."""
    row = value.observation
    source: ObservationSource = (
        "document"
        if value.source == "document"
        else "sec"
        if value.source == "sec"
        else "leverancier"
    )
    observation = Observation(
        concept,
        row.value,
        row.unit,
        row.currency,
        source,
        chosen=True,
        period=target if isinstance(target, ReportingPeriod) else None,
        on_date=None if isinstance(target, ReportingPeriod) else target,
        document_confirmed=value.source == "document",
        esef=value.source == "esef",
    )
    return _problems(_CONCEPTS[concept], target, observation, currency)


def _confirmation(  # noqa: PLR0913, PLR0917 — de invoer blijft expliciet
    concept: str,
    target: _Target,
    values: list[SourceValue],
    checks: tuple[FilingCheck, ...],
    ends: Mapping[str, date],
    currency: str | None,
) -> Confirmation:
    """Besluit D2 voor één combinatie: de eerste geldige waarde in de bronvolgorde staat
    vooraan en telt; zonder geldige waarde de eerste. `notice` noemt elk verschil met de
    andere bronwaarden, een herpresentatie, één bron bij een kwartaal, een EODHD-bedrag zonder
    document en een mislukte filingtoets van een getelde filing."""
    if is_text(concept) and isinstance(target, date):
        return _text_confirmation(concept, target, values, ends)
    active = _active_corrections(values, ends)
    ranked = sorted(values, key=lambda v: _rank(v, ends, active))
    problems = {id(v): _value_problems(concept, target, v, currency) for v in ranked}
    lead = next((v for v in ranked if not problems[id(v)]), ranked[0])
    # Zonder geldige waarde telt niets, ook niet als terugval (resultaat 1).
    invalid = (
        "; ".join(f"{_label(v)} {_show(v)}: {', '.join(problems[id(v)])}" for v in ranked)
        if problems[id(lead)]
        else None
    )
    values = [lead, *(v for v in ranked if v is not lead)]
    esef = [v for v in ranked if v.source == "esef"]
    counted = _counted(esef, lead, ends)
    relevant = _period_checks(concept, target, checks)
    notices: list[str] = []
    if lead.source == "esef" and len({_key(v) for v in esef}) > 1:
        notices.append(_restatement(esef, lead, ends))
    differing = [
        v for v in values[1:] if not _confirms(v, lead) and not (lead.source == v.source == "esef")
    ]
    if differing:
        shown = "; ".join(f"{_label(v)} wijkt af: {_show(v)}" for v in differing)
        notices.append(f"{_label(lead)} {_show(lead)} telt; {shown}")
    within = _within_source(values, lead, differing)
    if within:
        notices.append(within)
    blocking = [c for c in relevant if c.blocks and c.report_id in counted]
    if blocking:
        failed = "; ".join(c.describe() for c in blocking)
        notices.append(f"filingtoets: {failed}; {_label(lead)} {_show(lead)} telt")
    status: ConfirmationStatus
    if differing or within:
        status = "conflict"
    elif len({v.source for v in values}) > 1:
        status = "bevestigd"
    elif any(v.observation.period_kind == "boekjaar" for v in values):
        status = "leidend"
    else:
        status = "één bron"
        notices.append(f"één bron: {_label(lead)} {_show(lead)}")
    if lead.source == "eodhd" and lead.observation.unit == "bedrag":
        notices.append(f"EODHD {_show(lead)} telt zonder document")
    return Confirmation(
        concept,
        target if isinstance(target, ReportingPeriod) else None,
        None if isinstance(target, ReportingPeriod) else target,
        status,
        tuple(values),
        notice="; ".join(notices) or None,
        checks=relevant,
        counted=counted,
        invalid=invalid,
    )


def _within_source(
    values: list[SourceValue], lead: SourceValue, differing: list[SourceValue]
) -> str | None:
    """Een verschil binnen één bron die niet telt, ook als elke waarde apart de getelde waarde
    binnen 0,5% bevestigt (resultaat 1). ESEF meldt een herpresentatie apart; een bron waarvan
    elke afwijkende waarde al als verschil met de getelde waarde staat, ook niet. Een correctie
    hoort bij de documentwaarden (resultaat 4)."""
    groups: dict[SourceKind, list[SourceValue]] = {}
    for v in values:
        if v.source != "esef":
            groups.setdefault(v.source, []).append(v)
    found = [
        f"{SOURCE_NAMES[source]} verschilt onderling: " + ", ".join(_show(v) for v in group)
        for source, group in groups.items()
        if lead not in group
        and len({_key(v) for v in group}) > 1
        and not all(v in differing for v in group)
    ]
    return "; ".join(found) or None


def _text_confirmation(
    concept: str, on_date: date, values: list[SourceValue], ends: Mapping[str, date]
) -> Confirmation:
    """Een tekstbegrip telt zonder keuze (documentketen 4a): de documentwaarde met de laatste
    verslagperiode staat vooraan en telt (`leidend`); de andere blijven zichtbaar. Een
    nieuwer bericht zonder citaat verandert dat niet."""
    values = sorted(
        values,
        key=lambda v: (-ends.get(v.origin, v.observation.provider_key).toordinal(), v.origin),
    )
    return Confirmation(concept, None, on_date, "leidend", tuple(values))


def _label(value: SourceValue) -> str:
    """De bron in gewone tekst; een correctie noemt de bron die zij betwist."""
    if value.disputed is not None:
        return f"correctie op {SOURCE_NAMES[value.disputed.source]}"
    return SOURCE_NAMES[value.source]


def _counted(
    esef: list[SourceValue], lead: SourceValue, ends: Mapping[str, date]
) -> tuple[str, ...]:
    """De filing-ID's waarvan de ESEF-waarde telt: alle bij één waarde; bij een
    herpresentatie die van de laatste verslagperiode met de waarde die vooraan staat."""
    if not esef:
        return ()
    if len({_key(v) for v in esef}) > 1:
        head = lead if lead.source == "esef" else esef[0]
        end = ends.get(head.origin)
        esef = [v for v in esef if _key(v) == _key(head) and ends.get(v.origin) == end]
    return tuple(sorted({v.origin for v in esef}))


def _restatement(esef: list[SourceValue], lead: SourceValue, ends: Mapping[str, date]) -> str:
    """De melding bij een herpresentatie: elke filing met haar waarde, en welke telt."""

    def end(value: SourceValue) -> str:
        found = ends.get(value.origin)
        return "onbekend" if found is None else str(found)

    shown = ", ".join(f"filing {v.origin} {_show(v)} (verslagperiode tot {end(v)})" for v in esef)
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


# --- Snapshot (F2.9, besluit D2) ----------------------------------------------------------


def _target(item: Confirmation | SnapshotValue) -> ReportingPeriod | date:
    return item.period if item.period is not None else _on_date(item)


def snapshot_values(confirmations: Iterable[Confirmation]) -> tuple[SnapshotValue, ...]:
    """Wat een snapshot opneemt: per combinatie met een geldige waarde de waarde die vooraan
    staat (besluit D2); zonder geldige waarde niets."""
    values = [_confirmed_value(c) for c in confirmations if c.invalid is None]
    return tuple(sorted(values, key=lambda v: _combination_order((v.concept, _target(v)))))


def invalid_rulings(confirmations: Iterable[Confirmation]) -> tuple[Ruling, ...]:
    """De combinaties zonder geldige bronwaarde: `ongeldig`, met per bronwaarde de reden."""
    return tuple(
        Ruling(c.concept, _target(c), "ongeldig", c.invalid)
        for c in confirmations
        if c.invalid is not None
    )


def snapshot_observations(values: Iterable[SnapshotValue]) -> tuple[Observation, ...]:
    """De opgenomen waarden als gekozen waarnemingen voor `check_completeness`.

    `document_confirmed` komt van de opgenomen waarde: alleen een gelijke actieve
    documentwaarde draagt haar. Een ESEF-waarde telt via haar eigen bronregel, een SEC-waarde
    heeft een vindplaats in de 10-K. Bij TTM staven de documenten de onderliggende kwartalen,
    niet de waarde zelf. Een afgeleide waarde telt zonder controle van haar bronnen: die zijn
    al getoetst toen zij werd afgeleid.
    """
    observations: list[Observation] = []
    for value in values:
        kinds = {s.source for s in value.sources}
        if kinds == {"eodhd", "document"} and not value.document_confirmed:
            kinds.discard("document")
        derived = value.origin == "afgeleid"
        source: ObservationSource = (
            "leverancier"
            if derived
            else "document"
            if "document" in kinds
            else "sec"
            if "sec" in kinds
            else "leverancier"
        )
        observations.append(
            Observation(
                value.concept,
                value.value,
                value.unit,
                value.currency,
                source,
                chosen=True,
                period=value.period,
                on_date=value.on_date,
                document_confirmed=value.document_confirmed and not derived,
                esef="esef" in kinds and not derived,
                derived=derived,
            )
        )
    return tuple(observations)


_GROSS_DEBT = "bruto_schuld_zonder_leases"
_GROSS_DEBT_TOTAL = "bruto_schuld_totaal"
_LEASES = "leaseverplichtingen"


def with_esef_debt_total(
    result: ConfirmationResult,
    calendar: tuple[FiscalPeriod, ...],
    *,
    debt: Mapping[tuple[str, date], tuple[Decimal | None, ...]],
    esef_debt: Mapping[date, Mapping[str, EsefDebt]],
    currency: str | None,
) -> ConfirmationResult:
    """Toets het getelde EODHD-totaal op jaareinden aan ESEF en de eigen EODHD-delen."""
    if currency is None or not esef_debt:
        return result
    found = {(c.concept, _target(c)): c for c in result.confirmations}
    for day in {p.end for p in calendar if p.kind == "boekjaar"}:
        key: CombinationKey = (_GROSS_DEBT_TOTAL, day)
        reported = esef_debt.get(day, {}).get(currency)
        total = _counted_value(key, found, calendar, currency)
        if reported is None or total is None or any(s.source != "eodhd" for s in total.sources):
            continue
        yearly = _yearly_alone(total, found, calendar, currency)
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


def with_gross_debt(
    result: ConfirmationResult,
    calendar: Iterable[FiscalPeriod],
    *,
    debt: Mapping[tuple[str, date], tuple[Decimal | None, ...]],
    currency: str | None,
) -> ConfirmationResult:
    """Bruto schuld zonder leases als afleiding (bruto-schuld-grote-jaarverslagen).

    Alleen op het einde van een boekjaar waar `bruto_schuld_zonder_leases` ontbreekt (geen
    bronwaarde) en waar `bruto_schuld_totaal` en `leaseverplichtingen` allebei
    tellen zoals in een nieuw snapshot (`_counted_value`). Elk van beide moet tellen uit een
    EODHD-jaarwaarde alleen: in de rekenvaluta `currency`, zonder dat een
    document- of ESEF-waarde haar pas bruikbaar maakt (zoals een leveranciersnul). Beide
    jaarwaarden komen uit dezelfde levering en hebben dezelfde balansdatum. Dan is de waarde het
    verschil: status `afgeleid`, als `derived` die twee EODHD-jaarwaarden (eerst het totaal) en
    een melding met beide en de formule. Een gelijke tweede bron naast EODHD verandert de waarde
    niet en mag. Het totaal moet de leases precies één keer bevatten: binnen 0,5% van
    `longTermDebt` + `shortLongTermDebt` (`debt`, per EODHD-levering en balansdatum) + de leases
    (esef-tags-en-grote-jaarverslagen). Anders, of bij een negatief verschil, volgt geen
    afleiding maar een melding met reden in `notices`.
    Telt maar een van beide, dan alleen een melding als die ene uit een document telt.
    Elke andere combinatie blijft zoals ze was."""
    calendar = tuple(calendar)
    found = {(c.concept, _target(c)): c for c in result.confirmations}
    added: list[Confirmation] = []
    notices = list(result.notices)
    for day in sorted({p.end for p in calendar if p.kind == "boekjaar"}):
        key: CombinationKey = (_GROSS_DEBT, day)
        if key in found:
            continue
        total = _counted_value((_GROSS_DEBT_TOTAL, day), found, calendar, currency)
        leases = _counted_value((_LEASES, day), found, calendar, currency)
        if total is None or leases is None:
            # MA3: telt alleen het totaal of alleen de leases, dan blijft het begrip
            # ontbrekend; komt die ene waarde uit een document, dan een melding.
            missing, single = (_GROSS_DEBT_TOTAL, leases) if total is None else (_LEASES, total)
            alone = None if single is None else _yearly_alone(single, found, calendar, currency)
            if isinstance(alone, str):
                notices.append((key, f"niet afgeleid: {missing} telt niet; {alone}"))
            continue
        difference = total.value - leases.value
        formula = (
            f"{_GROSS_DEBT_TOTAL} {total.value} {currency} - {_LEASES} {leases.value} "
            f"{currency} = {difference} {currency}"
        )
        pair, reason = _gross_debt_sources(total, leases, found, calendar, currency)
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


def _counted_value(
    key: CombinationKey,
    found: Mapping[CombinationKey, Confirmation],
    calendar: tuple[FiscalPeriod, ...],
    currency: str | None,
) -> SnapshotValue | None:
    """De waarde die een nieuw snapshot voor `key` bruikbaar opneemt, met dezelfde validatie
    als het snapshot; anders None."""
    confirmation = found.get(key)
    if confirmation is None:
        return None
    taken = _confirmed_value(confirmation)
    return taken if _taken_problems(taken, calendar, currency) == [] else None


def _gross_debt_sources(
    total: SnapshotValue,
    leases: SnapshotValue,
    found: Mapping[CombinationKey, Confirmation],
    calendar: tuple[FiscalPeriod, ...],
    currency: str | None,
) -> tuple[tuple[SourceValue, SourceValue] | None, str | None]:
    """De EODHD-jaarwaarden van totaal en leases waaruit de afleiding volgt, of de reden
    waarom die er niet zijn: geen EODHD-jaarwaarde, niet de rekenvaluta, een waarde die
    alleen dankzij een document of ESEF telt, twee leveringen of twee balansdatums."""
    yearly: list[list[SourceValue]] = []
    for value in (total, leases):
        alone = _yearly_alone(value, found, calendar, currency)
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
    currency: str | None,
) -> list[SourceValue] | str:
    """De EODHD-jaarwaarden waarmee `value` op zichzelf telt, of de reden waarom er geen is."""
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
    alone = [v for v in candidates if _counts_alone(value, v, calendar, currency)]
    if not alone:
        return f"{value.concept} telt alleen dankzij een document of ESEF"
    return alone


def _counts_alone(
    taken: SnapshotValue,
    source: SourceValue,
    calendar: tuple[FiscalPeriod, ...],
    currency: str | None,
) -> bool:
    """De waarde telt ook met alleen deze EODHD-jaarwaarde als bron, zonder document of ESEF."""
    alone = replace(
        taken, origin="bevestigd", sources=(_snapshot_source(source),), document_confirmed=False
    )
    return _taken_problems(alone, calendar, currency) == []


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
    quarterly: Iterable[SourceValue] = (),
    debt_notices: Mapping[date, str] | None = None,
) -> tuple[tuple[SnapshotValue, ...], tuple[Ruling, ...]]:
    """De openingsdatum (spec 33): de nieuwste EODHD-kwartaalsleutel meer dan 31 dagen na het
    laatste boekjaareinde en uiterlijk op de peildatum met een volledige opening
    (opening-op-nieuwste-bruikbare-kwartaalbalans); elke nieuwere, onbruikbare sleutel staat
    met haar reden in de `notice` van de openingswaarden. Een eerdere sleutel (de Q4-sleutel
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
    bron. Elk document- en 10-Q-einde met een openingspost is een kandidaat-kwartaal, ook
    zonder EODHD-rij binnen `Q4_MARGE` (kwartaalschuld-uit-sec-10q), met dezelfde aanvulling;
    het opent als daarna alle vijf posten er zijn, anders slaat de opening over zoals
    hierboven. Zonder volledige sleutel geen waarden en per begrip een uitspraak `ontbrekend` met de
    oorzaak op de nieuwste sleutel: de analyse opent dan op het boekjaareinde. Zonder boekjaar
    vóór de peildatum, of met de peildatum op een boekjaareinde, niets.

    `balance_keys` zijn de kwartaalsleutels van de balans in de levering, ook van rijen zonder
    genormaliseerde post: een nieuwere rij met alleen `totalAssets` telt dus als laatste balans.

    Bronvolgorde per post (kwartaal-uit-sec-10q, besluit D2): de 10-Q-stand uit `quarterly`
    hooguit `Q4_MARGE` van de sleutel gaat vóór de documentwaarde en die vóór EODHD; een
    afwijking van meer dan 0,5% van elke lagere bron is een melding (`_by_source_order`). De
    posten delen de openingsdatum: het 10-Q-einde als de kas uit het 10-Q komt, anders de
    EODHD-sleutel als EODHD een geldige post geeft, anders het einde van het bericht."""
    calendar, manual, year_values = tuple(calendar), tuple(manual), tuple(year_values)
    quarterly = tuple(quarterly)
    # Elk document- en 10-Q-einde met een openingspost is een kandidaat-kwartaal, ook zonder
    # EODHD-rij (kwartaalschuld-uit-sec-10q).
    ends = {
        o.period_end
        for o in manual
        if o.concept in OPENING_CONCEPTS and o.withdrawn_at is None and o.period_start is None
    }
    ends |= {
        v.observation.provider_key
        for v in quarterly
        if v.observation.concept in OPENING_CONCEPTS and v.observation.period_start is None
    }
    balances = _opening_balances(calendar, values, reference_date, balance_keys, currency, ends)
    if balances is None:
        return (), ()
    if isinstance(balances, str):
        return (), tuple(
            Ruling(c, reference_date, "ontbrekend", balances) for c in OPENING_CONCEPTS
        )
    # Van nieuw naar oud: de eerste volledige balans opent; een overgeslagen balans is een melding.
    skipped: list[tuple[date, str]] = []
    for key, eodhd, problems in balances:
        found, invalid = _filled(
            (calendar, manual, year_values, quarterly),
            key,
            eodhd,
            problems,
            reference_date,
            currency,
        )
        debt = found.get("bruto_schuld_totaal")
        if debt_notices and (debt is None or debt.sources[0].source != "sec"):
            day = min(debt_notices, key=lambda d: abs(d - key))
            if abs(day - key) <= Q4_MARGE:
                if invalid:
                    invalid["bruto_schuld_totaal"] = "; ".join(
                        filter(None, (invalid.get("bruto_schuld_totaal"), debt_notices[day]))
                    )
                elif debt is not None:
                    notice = "; ".join(filter(None, (debt.notice, debt_notices[day])))
                    found[debt.concept] = replace(debt, notice=notice)
        if invalid:
            skipped.append((key, "; ".join(invalid.values())))
            continue
        taken = tuple(found[c] for c in (*OPENING_CONCEPTS, *DOCUMENT_STOCKS) if c in found)
        if skipped:
            shown = "; ".join(f"kwartaalbalans {k} niet bruikbaar ({r})" for k, r in skipped)
            notice = f"{shown}; opening op {found[OPENING_CONCEPTS[0]].sources[0].on_date}"
            taken = tuple(
                replace(v, notice="; ".join(filter(None, (v.notice, notice)))) for v in taken
            )
        return taken, ()
    newest, shown = skipped[0]
    reason = f"de kwartaalbalans van {newest} is niet bruikbaar ({shown})"
    return (), tuple(Ruling(c, reference_date, "ontbrekend", reason) for c in OPENING_CONCEPTS)


def _filled(  # noqa: PLR0913, PLR0917 — de invoer blijft expliciet
    inputs: tuple[
        tuple[FiscalPeriod, ...],
        tuple[ManualObservation, ...],
        tuple[SnapshotValue, ...],
        tuple[SourceValue, ...],
    ],
    key: date,
    found: dict[str, SnapshotValue],
    invalid: dict[str, str],
    reference_date: date,
    currency: str | None,
) -> tuple[dict[str, SnapshotValue], dict[str, str]]:
    """De kwartaalbalans op `key` zoals `opening_values` beschrijft: per post de 10-Q-stand,
    anders de documentwaarde, anders de EODHD-post; alle op de openingsdatum. Daarna een
    werkkapitaalpost uit de jaarbalans als kas en bruto schuld er zijn. Geeft posten en
    resterende oorzaken."""
    calendar, manual, year_values, quarterly = inputs
    eodhd_valid = any(c in found for c in OPENING_CONCEPTS)
    found, invalid = dict(found), dict(invalid)
    for concept in (*OPENING_CONCEPTS, *DOCUMENT_STOCKS):
        ranked = [
            v
            for v in (
                _opening_sec(quarterly, concept, key, reference_date, currency),
                _opening_document(manual, concept, key, reference_date, currency, own_date=True),
                found.get(concept),
            )
            if v is not None
        ]
        if ranked:
            found[concept] = _by_source_order(*ranked)
            invalid.pop(concept, None)
    cash = found.get(OPENING_CONCEPTS[0])
    if cash is not None:
        source = cash.sources[0]
        day = key if source.source != "sec" and eodhd_valid else source.on_date
        found = {
            c: replace(v, sources=tuple(replace(s, on_date=day) for s in v.sources))
            for c, v in found.items()
        }
    if invalid and not invalid.keys() & set(OPENING_CONCEPTS[:2]):
        for concept in tuple(invalid):
            fallback = _opening_year_value(year_values, concept, reference_date, calendar)
            if fallback is not None:
                found[concept] = fallback
                del invalid[concept]
    return found, invalid


def _by_source_order(value: SnapshotValue, *lower: SnapshotValue) -> SnapshotValue:
    """De hoogste bron telt (`value`); elke lagere bron die meer dan 0,5% afwijkt staat met
    waarde en vindplaats in de melding en wordt niet overschreven maar genoemd."""
    notices = [
        f"{SOURCE_NAMES[other.sources[0].source]} {other.value} "
        f"({other.sources[0].source_path}) wijkt meer dan 0,5% af van "
        f"{value.sources[0].source_path}"
        for other in lower
        if not _within_tolerance(other.value, value.value)
    ]
    if not notices:
        return value
    return replace(value, notice="; ".join(filter(None, (value.notice, *notices))))


def _opening_sec(
    quarterly: Iterable[SourceValue],
    concept: str,
    key: date,
    reference_date: date,
    currency: str | None,
) -> SnapshotValue | None:
    """De 10-Q-stand van `concept` hooguit `Q4_MARGE` van `key`, geldig zoals een EODHD-post;
    de dichtstbijzijnde. De bron draagt het einde van het 10-Q. None zonder zo'n waarde."""
    candidates = sorted(
        (
            v
            for v in quarterly
            if v.observation.concept == concept
            and v.observation.period_start is None
            and abs(v.observation.provider_key - key) <= Q4_MARGE
        ),
        key=lambda v: (abs(v.observation.provider_key - key), v.observation.report_id or ""),
    )
    for candidate in candidates:
        row = candidate.observation
        if _opening_value_problem(row, reference_date, currency, "sec") is not None:
            continue
        return SnapshotValue(
            concept,
            None,
            reference_date,
            row.value,
            row.unit,
            row.currency,
            "bevestigd",
            (
                SnapshotSource(
                    "sec", candidate.origin, row.source_path, row.value, row.provider_key
                ),
            ),
            document_confirmed=False,
        )
    return None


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
    balances = _opening_balances(calendar, values, reference_date, balance_keys, currency)
    if balances is None or isinstance(balances, str):
        return None
    key, _, invalid = balances[0]
    if not invalid or len(invalid) == len(OPENING_CONCEPTS):
        return None
    return key, tuple(invalid)


def _opening_balances(  # noqa: PLR0913, PLR0917 — de invoer blijft expliciet
    calendar: Iterable[FiscalPeriod],
    values: Iterable[SourceValue],
    reference_date: date,
    balance_keys: Iterable[date],
    currency: str | None,
    document_ends: Iterable[date] = (),
) -> list[tuple[date, dict[str, SnapshotValue], dict[str, str]]] | str | None:
    """De toegestane EODHD-kwartaalbalansen van nieuw naar oud: per sleutel de geldige posten
    als snapshotwaarde en per ontbrekende of ongeldige verplichte post de oorzaak. Een reden als
    er geen balans is; None zonder boekjaar vóór de peildatum of met de peildatum op een
    boekjaareinde. Een toegestaan einde uit `document_ends` zonder EODHD-sleutel binnen
    `Q4_MARGE` is een balans zonder geldige post."""
    ends = [p.end for p in calendar if p.kind == "boekjaar" and p.end <= reference_date]
    if not ends or max(ends) == reference_date:
        return None
    year_end = max(ends)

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
    keys |= {
        end
        for end in document_ends
        if allowed(end) and all(abs(end - key) > Q4_MARGE for key in keys)
    }
    if not keys:
        return f"geen EODHD-kwartaalbalans later dan 31 dagen na {year_end} tot en met de peildatum"
    return [_balance_at(rows, key, reference_date, currency) for key in sorted(keys, reverse=True)]


def _balance_at(
    rows: list[SourceValue], key: date, reference_date: date, currency: str | None
) -> tuple[date, dict[str, SnapshotValue], dict[str, str]]:
    """De EODHD-kwartaalbalans op `key`: haar geldige posten en de oorzaak per ongeldige."""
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


def _opening_document(  # noqa: PLR0913 — de invoer blijft expliciet
    manual: Iterable[ManualObservation],
    concept: str,
    key: date,
    reference_date: date,
    currency: str | None,
    *,
    own_date: bool = False,
) -> SnapshotValue | None:
    """De documentwaarde van een ontbrekende openingspost: een actieve stand van `concept`
    hooguit `Q4_MARGE` van de kwartaalsleutel, geldig zoals een EODHD-post; de dichtstbijzijnde,
    bij gelijke afstand de laatst vastgelegde. De bron draagt de kwartaalsleutel, met
    `own_date` het einde van de documentstand zelf. None zonder zo'n waarde."""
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
            (
                SnapshotSource(
                    "document",
                    str(observation.id),
                    row.source_path,
                    row.value,
                    observation.period_end if own_date else key,
                ),
            ),
            document_confirmed=True,
        )
    return None


# De standen die het kwartaalbericht naast de vijf openingsposten geeft als het de opening
# draagt (nieuwste-kwartaal-uit-kwartaalbericht); `kortlopende_beleggingen` ook uit EODHD.
DOCUMENT_STOCKS = ("kortlopende_beleggingen", "aandelen_uitstaand")


def document_opening(  # noqa: PLR0913, PLR0917 — de invoer blijft expliciet
    calendar: Iterable[FiscalPeriod],
    values: Iterable[SourceValue],
    reference_date: date,
    balance_keys: Iterable[date],
    currency: str | None,
    end: date,
) -> bool:
    """Of het kwartaalbericht over het kwartaal tot `end` de opening moet dragen
    (nieuwste-kwartaal-uit-kwartaalbericht): `end` ligt in het openingsvenster en de
    EODHD-kwartaalbalans daarbij ontbreekt of levert geen geldige openingspost."""
    balances = _opening_balances(calendar, values, reference_date, balance_keys, currency, (end,))
    if balances is None or isinstance(balances, str):
        return False
    near = [invalid for key, _, invalid in balances if abs(key - end) <= Q4_MARGE]
    return bool(near) and all(len(invalid) == len(OPENING_CONCEPTS) for invalid in near)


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
) -> tuple[list[FinancialObservation], FinancialObservation] | str:
    """De vier TTM-kwartalen en de EODHD-jaarwaarde waartegen de jaarsomtoets ze bewees."""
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
    annual = _ttm_year_check(rows, quarters, ttm, year, currency)
    return annual if isinstance(annual, str) else (ttm, annual)


def _ttm_year_check(
    rows: list[FinancialObservation],
    quarters: list[FinancialObservation],
    ttm: list[FinancialObservation],
    year: FiscalPeriod,
    currency: str | None,
) -> FinancialObservation | str:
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
    return annual[0]


def ttm_values(  # noqa: PLR0913 — de invoer blijft expliciet
    calendar: Iterable[FiscalPeriod],
    values: Iterable[SourceValue],
    reference_date: date,
    opening: tuple[SnapshotValue, ...],
    currency: str | None,
    *,
    year_values: Iterable[SnapshotValue] = (),
    manual: Iterable[ManualObservation] = (),
    quarterly: Iterable[SourceValue] = (),
) -> tuple[tuple[SnapshotValue, ...], tuple[Ruling, ...]]:
    """Eén TTM-regel per `TTM_CONCEPTS`-stroom op het openingskwartaal (kwartaal-uit-sec-10q;
    LTM, Damodaran en CFA). YTD-route: de getelde boekjaarwaarde (D2) + YTD - vorige YTD, beide
    uit één bericht met YTD tot het openingskwartaal; per stroom het eerste bericht met beide,
    een 10-Q (`_sec_ttm`) vóór een document (`_document_ttm`). EODHD-route: vier
    EODHD-kwartalen op het openingskwartaal, met de jaarsomtoets en de grondslagtoets
    (`_eodhd_ttm`). De YTD-route gaat vóór (bronvolgorde); wijkt de EODHD-route meer dan
    0,5% af, dan is dat een melding. Zonder beide ontbreekt de TTM met de reden van de
    YTD-route, anders die van EODHD. Leeg zonder opening."""
    calendar, year_values = tuple(calendar), tuple(year_values)
    cash = next((v for v in opening if v.concept == OPENING_CONCEPTS[0]), None)
    source = None if cash is None else cash.sources[0]
    key = None if source is None else source.on_date
    if source is None or key is None:
        return (), ()
    eodhd = _eodhd_ttm(calendar, values, (key, reference_date), currency, year_values)
    # Bronvolgorde van de YTD-routes: 10-Q vóór document.
    routes = (
        _sec_ttm(calendar, quarterly, key, reference_date, currency, year_values),
        _document_ttm(calendar, manual, key, reference_date, currency, year_values),
    )
    found: list[SnapshotValue] = []
    missing: list[Ruling] = []
    for concept in TTM_CONCEPTS:
        options = [route[concept] for route in routes if concept in route]
        ranked = [o for o in options if isinstance(o, SnapshotValue)]
        quarters = eodhd[concept]
        if ranked:
            if not isinstance(quarters, str):
                ranked.append(quarters[0])
                found.extend(quarters[1:])
            found.append(_by_source_order(*ranked))
        elif not isinstance(quarters, str):
            found.extend(quarters)
        else:
            reason = next((o for o in options if isinstance(o, str)), quarters)
            missing.append(
                Ruling(concept, reference_date, "ontbrekend", f"TTM ontbreekt: {reason}.")
            )
    return tuple(found), tuple(missing)


def _eodhd_ttm(
    calendar: tuple[FiscalPeriod, ...],
    values: Iterable[SourceValue],
    dates: tuple[date, date],
    currency: str | None,
    year_values: tuple[SnapshotValue, ...],
) -> dict[str, list[SnapshotValue] | str]:
    """Per stroom vier EODHD-kwartalen tot de EODHD-sleutel hooguit `Q4_MARGE` van `key`;
    de jaarsomtoets bewijst de kwartalen. Bij de omzet ook dezelfde vier kwartalen een jaar
    eerder, als die de toetsen doorstaan. De grondslagtoets (ttm-op-grondslag-boekjaar) zet
    elke TTM op de grondslag van de boekjaarwaarde die in `year_values` telt (`_ttm_basis`).
    Per stroom de waarden op de peildatum (`dates`: openingsdatum en peildatum) of de reden;
    de bron van de TTM draagt de openingsdatum, zoals de opening zelf."""
    opening, reference_date = dates
    key = opening
    values = tuple(values)
    near = sorted(
        (
            v
            for v in values
            if v.source == "eodhd"
            and v.observation.period_kind == "kwartaal"
            and abs(v.observation.provider_key - key) <= Q4_MARGE
        ),
        key=lambda v: abs(v.observation.provider_key - key),
    )
    if not near:
        reason = f"geen EODHD-kwartaal binnen 31 dagen van {key}"
        return dict.fromkeys(TTM_CONCEPTS, reason)
    key, origin = near[0].observation.provider_key, near[0].origin
    year = max(
        (p for p in calendar if p.kind == "boekjaar" and p.end < key),
        key=lambda p: p.end,
    )
    rows = [v.observation for v in values if v.source == "eodhd" and v.origin == origin]
    found: dict[str, list[SnapshotValue] | str] = {}
    with localcontext(Context(prec=34)):
        for concept in TTM_CONCEPTS:
            checked = _ttm_quarters([r for r in rows if r.concept == concept], year, key, currency)
            if isinstance(checked, str):
                found[concept] = checked
                continue
            quarters, annual = checked
            total = sum((r.value for r in quarters), Decimal(0))
            if not total:
                found[concept] = "leveranciersnul zonder bevestiging"
                continue
            basis = _ttm_basis(concept, year, annual, year_values, total, origin=origin)
            if isinstance(basis, str):
                found[concept] = basis
                continue
            value = _ttm_value(concept, reference_date, quarters, origin, currency)
            prior = (
                _prior_ttm(calendar, rows, quarters, origin, currency)
                if concept == PRIOR_TTM_CONCEPT
                else ()
            )
            value = replace(
                value, sources=tuple(replace(s, on_date=opening) for s in value.sources)
            )
            found[concept] = [_rebased(v, basis) for v in (value, *prior)]
    return found


def _ytd_total(  # noqa: PLR0913 — de invoer blijft expliciet
    annual: SnapshotValue,
    ytd: tuple[SnapshotSource, SnapshotSource],
    key: date,
    reference_date: date,
    currency: str | None,
    *,
    confirmed: bool,
) -> SnapshotValue:
    """Boekjaar + YTD - vorige YTD op de peildatum, met een bron per YTD-waarde en de bronnen
    van de jaarwaarde, alle op het kwartaaleinde."""
    with localcontext(Context(prec=34)):
        total = annual.value + ytd[0].value - ytd[1].value
    return SnapshotValue(
        annual.concept,
        None,
        reference_date,
        total,
        "bedrag",
        currency,
        "afgeleid",
        tuple(replace(s, on_date=key) for s in (*ytd, *annual.sources)),
        document_confirmed=confirmed,
        formula=f"boekjaar {annual.value} + YTD {ytd[0].value} - vorig YTD {ytd[1].value}",
    )


def _year_value(
    year_values: tuple[SnapshotValue, ...], concept: str, year: FiscalPeriod, currency: str | None
) -> SnapshotValue | str:
    annual = [
        v
        for v in year_values
        if v.concept == concept and v.period == year.period and v.unit == "bedrag"
    ]
    if len(annual) != 1 or annual[0].currency != currency:
        return f"de jaarwaarde {year.label} in {currency} ontbreekt"
    return annual[0]


def _sec_ttm(  # noqa: PLR0913, PLR0917 — de invoer blijft expliciet
    calendar: tuple[FiscalPeriod, ...],
    quarterly: Iterable[SourceValue],
    key: date,
    reference_date: date,
    currency: str | None,
    year_values: tuple[SnapshotValue, ...],
) -> dict[str, SnapshotValue | str]:
    """De YTD-route uit een 10-Q: per stroom de YTD tot een einde hooguit `Q4_MARGE` van de
    openingsdatum `key`, vanaf het begin van het lopende boekjaar, en dezelfde YTD een jaar
    eerder uit hetzelfde 10-Q (begin binnen een week van de kalender, even lang binnen een
    week); het nieuwste 10-Q met beide telt. Een stroom zonder 10-Q-YTD ontbreekt hier."""
    years = [p for p in calendar if p.kind == "boekjaar" and p.end < key]
    if not years:
        return {}
    year = max(years, key=lambda p: p.end)
    week = timedelta(days=7)
    flows = [
        v
        for v in quarterly
        if v.observation.period_start is not None
        and _opening_value_problem(v.observation, reference_date, currency, "sec") is None
    ]
    reports = sorted({v.observation.report_id or "" for v in flows}, reverse=True)
    found: dict[str, SnapshotValue | str] = {}
    for concept in TTM_CONCEPTS:
        for report in reports:
            own = [
                v
                for v in flows
                if v.observation.concept == concept and v.observation.report_id == report
            ]
            current = next(
                (
                    v
                    for v in own
                    if abs(v.observation.provider_key - key) <= Q4_MARGE
                    and abs(_start(v) - (year.end + timedelta(days=1))) <= week
                ),
                None,
            )
            if current is None:
                continue
            length = current.observation.provider_key - _start(current)
            prior = next(
                (
                    v
                    for v in own
                    if abs(_start(v) - year.start) <= week
                    and abs((v.observation.provider_key - _start(v)) - length) <= week
                ),
                None,
            )
            annual = _year_value(year_values, concept, year, currency)
            if prior is None:
                found.setdefault(concept, f"vorige YTD ontbreekt in 10-Q {report}")
            elif isinstance(annual, str):
                found.setdefault(concept, annual)
            else:
                ytd = (_snapshot_source(current), _snapshot_source(prior))
                found[concept] = _ytd_total(
                    annual, ytd, key, reference_date, currency, confirmed=False
                )
                break
    return found


def _start(value: SourceValue) -> date:
    start = value.observation.period_start
    if start is None:
        raise ValueError(f"{value.observation.concept}: een YTD heeft een begindatum")
    return start


def _document_ttm(  # noqa: PLR0913, PLR0917 — de invoer blijft expliciet
    calendar: tuple[FiscalPeriod, ...],
    manual: Iterable[ManualObservation],
    key: date,
    reference_date: date,
    currency: str | None,
    year_values: tuple[SnapshotValue, ...],
) -> dict[str, SnapshotValue | str]:
    """De YTD-route uit een kwartaalbericht: per stroom de YTD tot het kwartaaleinde `key` en
    dezelfde YTD een jaar eerder (`year_to_date`), beide uit hetzelfde bericht; een YTD uit een
    ander bericht telt niet. Het laatst vastgelegde bericht met beide telt. Een stroom zonder
    documentwaarde over een van beide tijdvakken ontbreekt hier."""
    manual = tuple(manual)
    spans = year_to_date(periods_until(calendar, key), key)
    year = (
        None
        if spans is None
        else next((p for p in calendar if p.kind == "boekjaar" and p.start == spans[1].start), None)
    )
    if spans is None or year is None:
        return {}
    reports: list[UUID | None] = []
    for observation in sorted(manual, key=lambda o: o.recorded_at, reverse=True):
        if observation.document_id not in reports:
            reports.append(observation.document_id)
    found: dict[str, SnapshotValue | str] = {}
    for concept in TTM_CONCEPTS:
        for report in reports:
            own = tuple(o for o in manual if o.document_id == report)
            current, prior = (
                _ytd_document(own, concept, span, reference_date, currency) for span in spans
            )
            annual = _year_value(year_values, concept, year, currency)
            if current is None and prior is None:
                continue
            if current is None or prior is None:
                label = spans[current is not None].label
                found.setdefault(concept, f"YTD {label} ontbreekt in het kwartaalbericht")
            elif isinstance(annual, str):
                found.setdefault(concept, annual)
            else:
                ytd = (current.sources[0], prior.sources[0])
                found[concept] = _ytd_total(
                    annual, ytd, key, reference_date, currency, confirmed=True
                )
                break
    return found


def _ytd_document(
    manual: tuple[ManualObservation, ...],
    concept: str,
    span: ReportPeriod,
    reference_date: date,
    currency: str | None,
) -> SnapshotValue | None:
    """De laatst vastgelegde geldige documentwaarde van `concept` over precies `span`."""
    for observation in sorted(manual, key=lambda o: o.recorded_at, reverse=True):
        if (
            observation.concept != concept
            or observation.withdrawn_at is not None
            or (observation.period_start, observation.period_end) != (span.start, span.end)
        ):
            continue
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
            (SnapshotSource("document", str(observation.id), row.source_path, row.value),),
            document_confirmed=True,
        )
    return None


def _ttm_basis(  # noqa: PLR0913 — levering en beide grondslagen blijven expliciet
    concept: str,
    year: FiscalPeriod,
    annual: FinancialObservation,
    year_values: tuple[SnapshotValue, ...],
    total: Decimal,
    *,
    origin: str,
) -> tuple[Decimal, str, tuple[SnapshotSource, ...]] | str | None:
    """De grondslagtoets: de EODHD-jaarwaarde van het toetsjaar naast de snapshotwaarde die
    voor dat boekjaar telt (besluit D2). Factor en melding als die meer dan 0,5% afwijkt; None
    zonder boekjaarwaarde, als EODHD zelf telt of binnen 0,5%; een reden als herschalen geen
    grond heeft."""
    items = [
        v
        for v in year_values
        if v.concept == concept and v.period == year.period and v.unit == "bedrag" and v.sources
    ]
    if len(items) != 1 or items[0].sources[0].source == "eodhd":
        return None
    counted, reference = items[0], annual.value
    name = SOURCE_NAMES[counted.sources[0].source]
    if counted.currency != annual.currency:
        return (
            f"de jaarwaarde {year.label} uit {name} staat in {counted.currency}, "
            f"de EODHD-jaarwaarde in {annual.currency}"
        )
    if counted.value * reference <= 0:
        return (
            f"de jaarwaarden {year.label} van {name} ({counted.value}) en EODHD ({reference}) "
            "zijn nul of verschillen in teken"
        )
    if abs(counted.value - reference) <= abs(counted.value) * Decimal("0.005"):
        return None
    if (total > 0) != (reference > 0):
        return f"de kwartaalsom heeft een ander teken dan de jaarwaarden {year.label}"
    factor = counted.value / reference
    notice = (
        f"Herschaald naar de grondslag van boekjaar {year.label}: {name} telt "
        f"{counted.value}, EODHD-jaarwaarde {reference}, factor {factor:.4f}."
    )

    return (
        factor,
        notice,
        (*counted.sources, SnapshotSource("eodhd", origin, annual.source_path, reference)),
    )


def _rebased(
    value: SnapshotValue, basis: tuple[Decimal, str, tuple[SnapshotSource, ...]] | None
) -> SnapshotValue:
    """De TTM-waarde maal de factor van de grondslagtoets, met haar melding; de bronnen houden
    de vier kwartalen en de jaarwaarden."""
    if basis is None:
        return value
    factor, notice, facts = basis
    return replace(
        value,
        value=value.value * factor,
        notice=notice,
        formula=f"TTM = ({str(value.formula).removeprefix('TTM = ')}) * factor {factor} "
        f"({facts[0].value} / {facts[-1].value})",
        sources=(*value.sources, *(replace(s, on_date=value.sources[0].on_date) for s in facts)),
    )


def _ttm_value(
    concept: str,
    on_date: date,
    quarters: list[FinancialObservation],
    origin: str,
    currency: str | None,
) -> SnapshotValue:
    total = sum((r.value for r in quarters), Decimal(0))
    key = quarters[-1].provider_key
    sources = tuple(SnapshotSource("eodhd", origin, r.source_path, r.value, key) for r in quarters)
    return SnapshotValue(
        concept,
        None,
        on_date,
        total,
        "bedrag",
        currency,
        "afgeleid",
        sources,
        document_confirmed=False,
        formula="TTM = " + " + ".join(str(r.value) for r in quarters),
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
    checked = _ttm_quarters(own, max(years, key=lambda p: p.end), key, currency)
    if isinstance(checked, str) or not sum((r.value for r in checked[0]), Decimal(0)):
        return ()
    quarters = checked[0]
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
            formula=(
                "jaarwaarde - som van de overige kwartalen"
                if confirmation.value is None
                else confirmation.notice or " + ".join(str(s.value) for s in confirmation.derived)
            ),
            document_confirmed=False,
            notice=confirmation.notice,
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
        notice=confirmation.notice,
    )


# --- Overzicht in het dossier (F2.9) -----------------------------------------------------


def overview(  # noqa: PLR0913 — de invoer blijft expliciet
    calendar: Iterable[FiscalPeriod],
    result: ConfirmationResult | Snapshot,
    manual: Iterable[ManualObservation],
    *,
    reference_date: date,
    obligations: Mapping[str, PeriodRequirement],
    checks: Iterable[FilingCheck] = (),
    currency: str | None = None,
) -> ConfirmationOverview:
    """De bevestiging (`result`) als overzicht.

    Daarnaast de vereiste combinaties van bedragen en aantallen volgens de catalogus en de
    kalender op `reference_date`, zoals de volledigheidscontrole ze afleidt: een vereiste
    combinatie in de kalender zonder bronwaarde is `ontbrekend`; `obligations` is de verplichting
    per begrip, zoals bij `check_completeness`. Een vereiste periode die de
    kalender mist, is geen combinatie maar een tekort, met reden. Een combinatie met een
    ingetrokken waarneming blijft staan, ook zonder actieve bronwaarde (`ontbrekend`).
    Opgeslagen waarnemingen van vervallen begrippen blijven leesbaar. `checks` zijn de
    controles van de
    geselecteerde filings; Evidence deelt de regels zelf in (`usable`, `attention`).
    """
    if isinstance(result, Snapshot):
        # Dezelfde controle op het bevroren dossier. De V-regels liggen al vast.
        required_rows = [c for c in result.completeness.combinations if c.obligation == "V"]
        origins = {(v.concept, v.period, v.on_date): v.origin for v in result.values}
        readiness = {
            c.concept: "ontbrekend"
            if c.status != "beschikbaar" or (c.concept, c.period, c.on_date) not in origins
            else "berekening"
            if origins[c.concept, c.period, c.on_date] == "afgeleid"
            else "feit"
            for c in required_rows
        }
        for market_key in sorted(MARKET_KEYS):
            readiness[market_key] = next(
                (
                    "berekening" if v.origin == "afgeleid" else "feit"
                    for v in result.values
                    if v.concept == market_key
                ),
                "ontbrekend",
            )
        latest = result.completeness.latest_quarter
        records: tuple[SnapshotValue | CombinationResult, ...] = (
            *result.values,
            *result.completeness.combinations,
        )
        end = max(
            (
                v.period.end
                for v in records
                if v.period and v.period.kind == "boekjaar" and v.period.end <= reference_date
            ),
            default=None,
        )
        opening = (
            next(
                (
                    v.sources[0].on_date
                    for v in result.values
                    if v.concept == OPENING_CONCEPTS[0]
                    and v.on_date == reference_date
                    and v.sources
                ),
                None,
            )
            or end
        )
        stale = None
        if latest and opening and opening + Q4_MARGE < latest <= reference_date:
            readiness["opening"] = "verouderd"
            stale = f"opening {opening} verouderd, verslagkwartaal tot {latest} bekend"
        return ConfirmationOverview((), (), readiness=readiness, stale=stale)

    calendar = tuple(calendar)
    manual = tuple(manual)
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
    retired: dict[CombinationKey, list[ManualObservation]] = {}
    # Een stand per kwartaaleinde (kwartaalopening) koppelt niet aan een boekjaar; hij staat
    # met zijn documentwaarde en citaat op een eigen regel.
    quarter = _quarter_stocks(manual, found)
    for observation in manual:
        key = (observation.concept, _observation_target(observation))
        if observation.concept not in _CONCEPTS:
            retired.setdefault(key, []).append(observation)
        elif observation.withdrawn_at is not None and not is_text(observation.concept):
            keys.setdefault(key)  # een tekstbegrip toont zijn ingetrokken citaten op de peildatum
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
    rows.extend(_retired_row(key, stored) for key, stored in retired.items())
    return ConfirmationOverview(
        tuple(rows),
        tuple(CalendarGap(reason, tuple(keys)) for reason, keys in gaps.items()),
        checks,
        readiness={
            row.concept: "ontbrekend"
            if not row.usable
            else "berekening"
            if row.status == "afgeleid"
            or (
                row.values
                and row.unit != "tekst"
                and (obs := row.values[0].observation) is not None
                and obs.figure is not None
                and len(obs.figure.cells) > 1
            )
            else "feit"
            for row in rows
            if row.required
        },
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
    dus geen eigen bruikbare combinatie."""
    concept, target = key
    active = tuple(OverviewValue(document_value(o), o) for o in stored if o.withdrawn_at is None)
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
    )


def _retired_row(key: CombinationKey, stored: list[ManualObservation]) -> OverviewRow:
    """Toon de vastgelegde waarden. Het kalenderlabel dient voor nieuwe invoer."""
    concept, target = key
    active = tuple(OverviewValue(document_value(o), o) for o in stored if o.withdrawn_at is None)
    return OverviewRow(
        concept=concept,
        required=False,
        unit=stored[0].unit,
        period=target if isinstance(target, ReportingPeriod) else None,
        on_date=None if isinstance(target, ReportingPeriod) else target,
        calendar_label=None,
        status="één bron" if active else "ontbrekend",
        reason="Dit begrip is uit de catalogus gehaald.",
        values=active,
        withdrawn=tuple(o for o in stored if o.withdrawn_at is not None),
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
    (zoals `contractverplichtingen`)."""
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
    een documentwaarde krijgt geen wacht: daar zegt `attention` al waarom."""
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
        if label is None or any(v.value.source == "document" for v in row.values):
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
    taken = None if confirmation is None else _confirmed_value(confirmation)
    problems = _taken_problems(taken, calendar, currency)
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
        reason=_missing_text(concept) if confirmation is None and unit == "tekst" else None,
        values=tuple(
            OverviewValue(v, observations.get(v.origin) if v.source == "document" else None)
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
        notice=notice if confirmation is None else confirmation.notice,
        checks=_period_checks(concept, target, checks) if with_esef else (),
        usable=problems == [],
        attention=_attention(required, problems),
        derived_value=None if confirmation is None else confirmation.value,
        derived_currency=None if confirmation is None else confirmation.currency,
    )


def _missing_text(concept: str) -> str:
    """De reden bij een tekstbegrip zonder citaat (documentketen 4a)."""
    if concept in ANNUAL_REPORT_ONLY:
        return "nog geen citaat uit een jaarverslag"
    return "nog geen citaat uit een jaarverslag of kwartaalbericht"


def _taken_problems(
    taken: SnapshotValue | None,
    calendar: tuple[FiscalPeriod, ...],
    currency: str | None,
) -> list[str] | None:
    """Waarom een nieuw snapshot de opgenomen waarde `taken` niet als beschikbaar telt, met
    dezelfde validatie als `check_completeness` tegen de actuele kalender (leeg: bruikbaar;
    None: geen waarde)."""
    if taken is None:
        return None
    (observation,) = snapshot_observations([taken])
    concept = _CONCEPTS[taken.concept]
    target = _target(taken)
    requirement = target
    if isinstance(target, ReportingPeriod):
        requirement = next(
            (p.period for p in calendar if (p.kind, p.label) == (target.kind, target.label)),
            target,
        )
    return _problems(concept, requirement, observation, currency)


def _attention(required: bool, problems: list[str] | None) -> str | None:
    """Waarom de combinatie aandacht nodig heeft: een benodigde waarde ontbreekt of is
    ongeldig; None als dat niet zo is. `problems` gaat over de waarde die een nieuw snapshot
    zou opnemen; None als er geen is."""
    if not required or problems == []:
        return None
    if problems:
        return "ongeldige waarde: " + "; ".join(dict.fromkeys(problems))
    return "geen bruikbare waarde"
