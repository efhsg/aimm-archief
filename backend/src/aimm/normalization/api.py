"""Normaliseer lokale leveringen en waarnemingen tot een selectie per peildatum."""

import hashlib
import re
import unicodedata
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from functools import partial
from itertools import pairwise
from typing import Literal, Protocol
from uuid import UUID, uuid4

from aimm.evidence.api import (
    DocumentFiles,
    DocumentText,
    blocking_split,
    close_anchor,
    close_extremes,
)
from aimm.evidence.contracts import (
    CONTRACT_NOTICE,
    DOCUMENT_FILENAME_MAX_LENGTH,
    DOCUMENT_MAX_BYTES,
    DOCUMENT_SOURCE_DESCRIPTION_MAX_LENGTH,
    DOCUMENT_SOURCE_TYPES,
    FIGURE_REASON_MAX_LENGTH,
    FIGURE_SOURCE_TYPES,
    FISCAL_YEAR_DAYS,
    MAX_AGE,
    NORMALIZATION_VERSION,
    PASSAGE_TERM_MAX_LENGTH,
    REPORT_SEARCH_MAX_PERIODS,
    SOURCE_RULE,
    AnalysisContext,
    CalculationCurrency,
    CapitalAction,
    ClosingPrice,
    CombinationKey,
    CompletenessInput,
    Concept,
    Confirmation,
    ConfirmationResult,
    ConfirmationState,
    DatasetStatus,
    DeliveryExtract,
    DeliveryRevision,
    DisputableSource,
    DisputedValue,
    DividendYear,
    Document,
    DocumentFileUnavailableError,
    DocumentMediaType,
    DocumentOrigin,
    DocumentPassage,
    DocumentSourceType,
    DocumentUpload,
    EsefDebt,
    ExchangeRate,
    ExtractedText,
    ExtractionStatus,
    FigureEvidence,
    FigureEvidenceCell,
    FigureProposal,
    FigureProvider,
    FigureQuestion,
    FigureQuote,
    FigureReading,
    FigureRejection,
    FigureRequest,
    FilingCheck,
    FinancialObservation,
    FiscalPeriod,
    ImportPoging,
    ImportRecord,
    InvalidDocumentError,
    InvalidObservationError,
    InvalidPassageTermError,
    LastClose,
    LatestDividend,
    ManualObservation,
    MarketProof,
    NormalizedFacts,
    ObservationInput,
    OpeningPost,
    OverviewRow,
    OverviewValue,
    PeriodRequirement,
    PreparedDocument,
    PriceFactor,
    PriceFactors,
    PriceObservation,
    PriceSummary,
    ReportCandidateResult,
    ReportImport,
    ReportPeriod,
    ReportReference,
    ReportsContent,
    ReportSearch,
    Ruling,
    Selection,
    SnapshotCurrency,
    SnapshotDocument,
    SnapshotPassage,
    SnapshotSource,
    SnapshotValue,
    SourceListings,
    SourceRule,
    SourceValue,
    TextExtractionError,
    WebPage,
    fx_code,
    snapshot_boekjaren,
    years_back,
)
from aimm.figure_proof import market_source_value, supports_market_number
from aimm.figure_proof import normalize as squash
from aimm.lokale_tijd import LOKALE_ZONE
from aimm.normalization.actualiteit import (
    actualiteit,
    coverage,
    document_periods,
    open_periods,
    year_to_date,
)
from aimm.normalization.catalog import (
    ANNUAL_REPORT_ONLY,
    CATALOG,
    CATALOG_VERSION,
    MARKET_CONCEPTS,
    MARKET_KEYS,
)
from aimm.normalization.completeness import (
    EODHD_KEY_DAYS,
    OPENING_CONCEPTS,
    Q4_MARGE,
    UNKNOWN_CURRENCY,
    _by_source_order,
    _opening_document,
    _opening_sec,
    _opening_value_problem,
    check_completeness,
    confirm,
    eodhd_period_links,
    eodhd_value_links,
    invalid_rulings,
    is_stock,
    is_text,
    open_requirements,
    opening_balance,
    opening_values,
    overview,
    row_waits,
    snapshot_observations,
    snapshot_values,
    ttm_values,
    unconfirmed_supplier_zero,
    with_esef_debt_total,
    with_gross_debt,
    with_notices,
)
from aimm.normalization.figures import (
    FIGURE_READ_VERSION,
    check_cells,
    check_quote,
    column_dates,
    figure_parts,
    merge_readings,
    most_precise,
    shown_number,
    signed_value,
)
from aimm.normalization.html_text import (
    HTML_EXTRACTOR,
    HTML_EXTRACTOR_VERSION,
    charset_label,
    charset_parameter,
    html_details,
    html_passages,
    html_table_rows,
)
from aimm.normalization.mapping import (
    TTM_CONCEPTS,
    delivery_extract,
    normalize,
    sec_contract_signal,
    sec_debt_notice,
    sec_extract,
    sec_financials,
    sec_quarter_financials,
    select_esef,
)
from aimm.normalization.market import (
    dated_market_table_positions,
    market_day,
    market_warnings,
    select_market,
    supports_dated_market_line,
)
from aimm.normalization.payload import payload_json
from aimm.normalization.supplements import with_meaning
from aimm.periods import due_in_window, periods_until

PRICE_YEARS = 5
# Overzicht: de vijf laatste volledige kalenderjaren met dividend; "vandaag" in Nederland.
_DIVIDEND_YEARS = 5
# Rapportages: de laatste vijf afgesloten boekjaren vóór de importdatum.
REPORT_YEARS = 5


class FigureReader(Protocol):
    """Een headless modelbeurt die tabelwaarden in paginatekst herkent (documentcijfers).

    Alleen de tekst uit de vraag gaat mee; geen database, leverancier of webbron. Een
    verwacht falen (CLI-fout, ontbrekende login, time-out, ongeldige JSON, een toolaanroep)
    wordt een uitkomst met reden. Application roept `read` buiten een open transactie aan.
    `provider` is de vaste provider van deze lezer; een run legt die bij de start vast.
    """

    @property
    def provider(self) -> FigureProvider: ...

    def read(self, request: FigureRequest) -> FigureReading: ...


def passage_term(raw: str) -> str:
    """De getrimde zoekterm voor passages; InvalidPassageTermError als die leeg of te lang is
    of een NUL-teken bevat."""
    if "\x00" in raw:
        raise InvalidPassageTermError("De zoekterm bevat een ongeldig teken (NUL).")
    term = raw.strip()
    if not term:
        raise InvalidPassageTermError("Vul een zoekterm in.")
    if len(term) > PASSAGE_TERM_MAX_LENGTH:
        raise InvalidPassageTermError(
            f"Gebruik een zoekterm van hoogstens {PASSAGE_TERM_MAX_LENGTH} tekens."
        )
    return term


def outdated_figure_documents(
    documents: Iterable[Document], runs: Iterable[tuple[UUID, str, int | None, int]]
) -> tuple[UUID, ...]:
    """De verouderde documenten: actief, jaarverslag of kwartaalbericht, en zonder figure-run
    op `gereed` onder de huidige `CATALOG_VERSION` én de huidige `FIGURE_READ_VERSION`. `runs`
    geeft per run document, status, catalogusversie en leesversie."""
    ready = {
        d
        for d, status, catalog, read in runs
        if status == "gereed" and catalog == CATALOG_VERSION and read == FIGURE_READ_VERSION
    }
    return tuple(
        d.id
        for d in documents
        if d.withdrawn_at is None and d.source_type in FIGURE_SOURCE_TYPES and d.id not in ready
    )


def outdated_html_documents(documents: Iterable[Document]) -> tuple[UUID, ...]:
    """De actieve HTML-documenten waarvan de laatste geslaagde uitleesronde een andere
    `HTML_EXTRACTOR_VERSION` heeft (documentketen 3); nooit uitgelezen telt niet mee."""
    return tuple(
        d.id
        for d in documents
        if d.withdrawn_at is None
        and d.media_type == "text/html"
        and d.extraction is not None
        and d.extraction.extractor == HTML_EXTRACTOR
        and d.extraction.extractor_version != HTML_EXTRACTOR_VERSION
    )


def report_window(today: date) -> tuple[date, date]:
    """Het bereik voor "rapportages vinden": ruim de laatste vijf afgesloten boekjaren."""
    return years_back(today, REPORT_YEARS + 1), today - timedelta(days=1)


def select_reports(
    reports: Iterable[ReportReference], today: date, fiscal_year_end: date | None = None
) -> list[ReportReference]:
    """De rapportages van de laatste vijf afgesloten boekjaren vóór `today`, oudste eerst.

    Per boekjaar telt de laatste deponering. Zonder bekend jaareinde telt per periode-einde.
    """
    closed = (report for report in reports if report.period_end < today)
    return latest_reports(closed, fiscal_year_end)[-REPORT_YEARS:]


def report_year(end: date, fiscal_year_end: date | None) -> date | None:
    """Het bijbehorende boekjaareinde, ook voor een periode-einde over de jaargrens."""
    if fiscal_year_end is None:
        return end
    for year in range(max(date.min.year, end.year - 1), min(date.max.year, end.year + 1) + 1):
        anchor = years_back(fiscal_year_end, fiscal_year_end.year - year)
        if abs((end - anchor).days) <= EODHD_KEY_DAYS:
            return anchor
    return None


def successful_reports(records: Iterable[ReportImport]) -> dict[str, ReportImport]:
    return {record.report.source_id: record for record in records if record.outcome != "failed"}


def report_attempts_in_years(
    attempts: Iterable[ImportPoging], year_ends: Mapping[UUID, date | None]
) -> tuple[ImportPoging, ...]:
    selected: list[ImportPoging] = []
    for attempt in attempts:
        year_end = year_ends.get(attempt.listing_id) if attempt.dataset == "esef" else None
        if year_end is None:
            selected.append(attempt)
        elif attempt.period_to is not None:
            year = report_year(attempt.period_to, year_end)
            if year is not None:
                selected.append(replace(attempt, boekjaareinde=year))
    return tuple(selected)


def in_report_window(record: ReportImport, latest: ReportImport) -> bool:
    return latest.period_from <= record.report.period_end <= latest.period_to


def selected_reports(
    records: Sequence[ReportImport], year_end: date | None
) -> tuple[ReportImport, ...]:
    if not records:
        return ()
    latest = records[-1]
    current = successful_reports(records)
    chosen = latest_reports(
        (r.report for r in current.values() if in_report_window(r, latest)),
        year_end,
    )
    if year_end is not None:
        chosen = chosen[-REPORT_YEARS:]
    return tuple(current[report.source_id] for report in chosen)


def financial_revision(
    candidates: Iterable[tuple[ImportRecord, datetime]], provider_code: str | None = None
) -> ImportRecord | None:
    """Kies de laatste geslaagde import op ophaaltijd en daarna registratietijd.
    Ook de status voor één CIK mag geen eerdere levering naar voren halen.
    """
    successful = (pair for pair in candidates if pair[0].outcome in ("published", "unchanged"))
    latest = max(successful, key=lambda pair: (pair[0].fetched_at, pair[1]), default=None)
    if latest is None or (provider_code is not None and latest[0].provider_code != provider_code):
        return None
    return latest[0]


def sec_delivery(latest: ImportRecord | None, cik: str | None) -> UUID | None:
    """Toets CIK en dekking pas na de keuze. Een lacune blijft zichtbaar."""
    if latest is None or not latest.fact_count or latest.provider_code != cik:
        return None
    return latest.delivery_id


def fiscal_observations(
    candidates: Iterable[ManualObservation], documents: Mapping[UUID, Document]
) -> tuple[ManualObservation, ...]:
    """Een actief jaarverslagcitaat telt alleen zolang het document een jaarverslag is."""
    return tuple(
        o
        for o in candidates
        if o.concept not in MARKET_KEYS
        and (
            o.concept not in ANNUAL_REPORT_ONLY
            or o.withdrawn_at is not None
            or (
                o.document_id in documents and documents[o.document_id].source_type == "jaarverslag"
            )
        )
    )


def market_observations(
    manual: Iterable[ManualObservation],
    shared: Iterable[ManualObservation],
    documents: Mapping[UUID, Document],
) -> tuple[ManualObservation, ...]:
    local = (o for o in manual if o.concept in MARKET_KEYS and o.validity == "onderneming")
    return tuple(
        o
        for o in (*local, *shared)
        if o.document_id in documents and documents[o.document_id].withdrawn_at is None
    )


def latest_reports(
    reports: Iterable[ReportReference], fiscal_year_end: date | None
) -> list[ReportReference]:
    latest: dict[date, ReportReference] = {}
    for report in reports:
        year = report_year(report.period_end, fiscal_year_end)
        if year is None:
            continue
        known = latest.get(year)
        if known is None or (report.registered_at, report.source_id) > (
            known.registered_at,
            known.source_id,
        ):
            latest[year] = report
    return [latest[year] for year in sorted(latest)]


def skipped_urls(searches: Iterable[ReportSearch], run_id: UUID) -> tuple[str, ...]:
    """De adressen die de zoekrun direct vóór `run_id` (in startvolgorde) oversloeg, behalve
    die met "periode … is niet gevraagd"; leeg zonder eerdere zoekrun."""
    previous: ReportSearch | None = None
    for search in searches:
        if search.id == run_id:
            break
        previous = search
    else:
        return ()
    if previous is None:
        return ()
    return skipped_in(previous.candidates)


def skipped_in(candidates: Iterable[ReportCandidateResult]) -> tuple[str, ...]:
    """De overgeslagen adressen, behalve die met "periode … is niet gevraagd"."""
    return tuple(
        dict.fromkeys(
            candidate.url
            for candidate in candidates
            if candidate.outcome == "overgeslagen"
            and not (
                (candidate.reason or "").startswith("periode ")
                and (candidate.reason or "").endswith(" is niet gevraagd")
            )
        )
    )


def report_refusal(reference: ReportReference) -> str | None:
    """De reden om een rapportage niet op te halen: fouten volgens het register."""
    if reference.error_count:
        return f"het register meldt {reference.error_count} fout(en) in deze rapportage"
    return None


_SUM = ": som van "


def redelivered(old: ManualObservation, new: ManualObservation) -> str:
    """De toelichting bij een herlevering: die van de waarneming, met bij een som de cellen
    van de nieuwe levering (documentketen 2a); een gelijke levering laat haar ongewijzigd."""
    _, sep, cells = new.reason.partition(_SUM)
    return old.reason.partition(_SUM)[0] + sep + cells


def figure_key(observation: ManualObservation) -> tuple[str, str, str]:
    """De sleutel van een automatische waarde binnen haar document: begrip en periode; een
    tekstbegrip heeft er één per document, ongeacht de verslagperiode (documentketen 4a)."""
    if is_text(observation.concept):
        return observation.concept, "", ""
    return observation.concept, observation.period_kind, observation.period_label


def same_figure(old: ManualObservation, new: ManualObservation) -> bool:
    """Is een nieuwe automatische waarde gelijk aan de actieve van hetzelfde document en
    begrip: zelfde waarde, valuta en periodedatums, en bij een tekstbegrip dezelfde citaten? De
    positie telt niet mee (documentketen 2a): een verschoven regel is dezelfde documentwaarde op
    een nieuwe plek."""

    def identity(o: ManualObservation) -> tuple[object, ...]:
        # Bij een tekstbegrip zijn de citaten de waarde (documentketen 4a).
        quotes = (
            tuple(c.line for c in o.figure.cells) or (o.figure.line,)
            if is_text(o.concept) and o.figure is not None
            else ()
        )
        return (o.document_id, o.concept, o.value, o.currency, o.period_start, o.period_end, quotes)

    return identity(old) == identity(new)


def derive_fiscal_years(
    financials: Iterable[FinancialObservation],
    filing_ends: Mapping[str, date],
    eodhd_year_ends: Iterable[date] = (),
) -> tuple[FiscalPeriod, ...]:
    """ESEF bepaalt de periode uit jaarstromen van 364 tot en met 371 dagen, ook vergelijkende.
    Bij overlap of gelijk label gaat de nieuwste filing voor en noemt de bron de afwijking.
    EODHD vult aan met jaarsleutels met bewijs in beide jaarstaten. Binnen 7 dagen kan een
    kalenderdatum van EODHD hetzelfde boekjaar van 52 of 53 weken aanduiden. Daarom tellen
    alleen jaarsleutels meer dan 7 dagen na het nieuwste ESEF-einde. Zonder ESEF-boekjaar
    blijven de nieuwste `REPORT_YEARS` perioden over nadat begin, einde en label uit alle
    EODHD-jaareinden zijn afgeleid."""
    found: dict[tuple[date, date], set[str]] = {}
    for financial in financials:
        start, end = financial.period_start, financial.provider_key
        if start is None or financial.report_id is None:
            continue
        if (end - start).days + 1 in FISCAL_YEAR_DAYS:
            found.setdefault((start, end), set()).add(financial.report_id)

    def rank(period: tuple[date, date]) -> tuple[date, date]:
        return max(filing_ends.get(r, date.min) for r in found[period]), period[1]

    kept: dict[tuple[date, date], list[str]] = {}
    for start, end in sorted(found, key=rank, reverse=True):
        label = _year_label(start, end)
        clash = next(
            ((s, e) for s, e in kept if (s <= end and start <= e) or _year_label(s, e) == label),
            None,
        )
        if clash is None:
            kept[start, end] = []
        else:
            kept[clash].append(
                f"wijkt af van {start} t/m {end} uit {', '.join(sorted(found[start, end]))}; "
                "de nieuwste filing telt"
            )
    years = [
        FiscalPeriod(
            "boekjaar",
            _year_label(start, end),
            start,
            end,
            "; ".join(["ESEF: " + ", ".join(sorted(found[start, end])), *kept[start, end]]),
        )
        for start, end in sorted(kept)
    ]
    latest_esef = years[-1].end if years else None
    year_ends = sorted(set(eodhd_year_ends))
    if latest_esef is not None:
        year_ends = [end for end in year_ends if (end - latest_esef).days > EODHD_KEY_DAYS]
    _append_eodhd_years(years, year_ends)
    return tuple(years[-REPORT_YEARS:] if latest_esef is None else years)


def _append_eodhd_years(years: list[FiscalPeriod], year_ends: Iterable[date]) -> None:
    """Leid de perioden en labels af uit de geselecteerde jaareinden, oudste eerst."""
    labels = {year.label for year in years}
    for end in year_ends:
        previous = years[-1] if years else None
        if previous is not None:
            start = previous.end + timedelta(days=1)
        else:
            start = years_back(end, 1) + timedelta(days=1) if end.year > 1 else date.min
        label = _year_label(start, end)
        if previous is not None and label in labels:
            label = str(int(previous.label) + 1)
        years.append(FiscalPeriod("boekjaar", label, start, end, f"EODHD: {end}"))
        labels.add(label)


def _document_shares(  # noqa: PLR0913, PLR0917 — de snapshotdelen blijven expliciet
    opening: tuple[SnapshotValue, ...],
    values: tuple[SnapshotValue, ...],
    missing: tuple[Ruling, ...],
    market: tuple[SnapshotValue, ...],
    occupied: Collection[str],
    reference_date: date,
) -> tuple[tuple[SnapshotValue, ...], tuple[SnapshotValue, ...], tuple[Ruling, ...]]:
    """Een aandelenstand uit het kwartaalbericht dat opent gaat vóór de EODHD-kwartaalstand
    (`market`) en haar uitspraak, niet vóór een keuze of bevestigde stand op de peildatum
    (nieuwste-kwartaal-uit-kwartaalbericht). Wijkt de EODHD-stand meer dan 0,5% af, dan is dat
    een melding (`_by_source_order`)."""
    shares = "aandelen_uitstaand"
    if shares in occupied:
        return tuple(v for v in opening if v.concept != shares), values, missing
    if any(v.concept == shares for v in opening):
        lower = tuple(v for v in values if v.concept == shares and v in market)
        opening = tuple(_by_source_order(v, *lower) if v.concept == shares else v for v in opening)
        values = tuple(v for v in values if v.concept != shares or v not in market)
        missing = tuple(r for r in missing if (r.concept, r.target) != (shares, reference_date))
    return opening, values, missing


def _period_mismatch(
    question: FigureQuestion, period: FiscalPeriod | None, proposal: FigureProposal
) -> str | None:
    """Waarom een voorstel niet bij de gevraagde periode hoort; None als het past. Met
    `margin_days` noemt elke kolomkop een balansdatum binnen die marge van het einde, zodat
    een vergelijkende kolom (zoals het vorige boekjaareinde) nooit het kwartaal draagt."""
    if period is None or period.end != question.end or question.start not in (None, period.start):
        return "de periode staat niet meer zo in ESEF"
    if question.margin_days and not all(
        any(abs((d - question.end).days) <= question.margin_days for d in column_dates(c.column))
        for c in proposal.cells
    ):
        return (
            f"de kolomkop noemt geen balansdatum binnen {question.margin_days} dagen "
            f"van {question.end}"
        )
    return None


def _with_current_fiscal_dates(
    records: Iterable[ManualObservation], calendar: tuple[FiscalPeriod, ...]
) -> tuple[ManualObservation, ...]:
    """Koppel de vastgelegde EODHD-periode aan hetzelfde boekjaar met een SEC-balansdatum."""
    aliases: dict[tuple[str, str, date | None, date], FiscalPeriod] = {}
    previous_end: date | None = None
    for year in calendar:
        end = year.eodhd_key or year.end
        if year.source.startswith("EODHD:"):
            start = previous_end + timedelta(days=1) if previous_end is not None else year.start
            if (start, end) != (year.start, year.end):
                aliases[year.kind, year.label, start, end] = year
            if end != year.end:
                aliases[year.kind, year.label, None, end] = year
        previous_end = end

    linked: list[ManualObservation] = []
    for record in records:
        key = (record.period_kind, record.period_label, record.period_start, record.period_end)
        period = aliases.get(key)
        linked.append(
            record
            if period is None
            else replace(
                record,
                period_start=None if record.period_start is None else period.start,
                period_end=period.end,
            )
        )
    return tuple(linked)


SHARES_MARGIN_DAYS = 120
SHARES_QUARTERS = 3


def _revision_time(revision: DeliveryRevision) -> tuple[datetime, datetime]:
    return revision.fetched_at, revision.recorded_at


def select_quarter_shares(
    candidates: Iterable[tuple[DeliveryRevision, FinancialObservation]], day: date
) -> tuple[tuple[UUID, FinancialObservation], ...]:
    """Nieuwste stand per kwartaal. Een ontbrekende stand levert geen feit, nul wel."""
    latest: dict[date, tuple[DeliveryRevision, FinancialObservation]] = {}
    for revision, row in candidates:
        end = row.provider_key
        if end <= day and (
            end not in latest or _revision_time(revision) > _revision_time(latest[end][0])
        ):
            latest[end] = revision, row
    return tuple(
        (latest[end][0].delivery_id, latest[end][1])
        for end in sorted(latest, reverse=True)[:SHARES_QUARTERS]
    )


def shares_max_age(dates: tuple[date, ...]) -> int:
    """De toegestane ouderdom in dagen van de aandelenstand op de peildatum: één
    rapportagecyclus plus 120 dagen. `dates` zijn de kwartaaldatums van de nieuwste standen
    op of vóór de peildatum, nieuwste eerst; de cyclus is de grootste afstand tussen de
    drie nieuwste, hooguit een jaar, en nul met minder dan twee standen."""
    newest = sorted(dates, reverse=True)[:SHARES_QUARTERS]
    gaps = [(later - earlier).days for later, earlier in pairwise(newest)]
    return min(max(gaps, default=0), 365) + SHARES_MARGIN_DAYS


def snapshot_confirmations(
    result: ConfirmationResult, reference_date: date
) -> tuple[Confirmation, ...]:
    # Op de peildatum geldt voor de automatische aandelenstand `_snapshot_market`,
    # ook als de peildatum samenvalt met een boekjaareinde met een EODHD- of SEC-stand.
    return tuple(
        item
        for item in result.confirmations
        if not (
            item.concept == "aandelen_uitstaand"
            and item.on_date == reference_date
            and item.values
            and (item.invalid is not None or all(v.source in ("eodhd", "sec") for v in item.values))
        )
    )


def quarter_shares(
    state: FiscalInputs,
    quarterly: tuple[SourceValue, ...],
    day: date,
    splits: tuple[CapitalAction, ...],
    market: tuple[SnapshotValue, ...] = (),
) -> tuple[tuple[ReportPeriod, ...], SnapshotValue | None]:
    """Alle kwartalen die de peildatumstand kunnen leveren en de nieuwste bruikbare
    stand uit SEC of een document. Vergelijk alleen bronnen van hetzelfde kwartaal."""

    def current(end: date) -> bool:
        return (
            0 <= (day - end).days <= SHARES_MARGIN_DAYS and blocking_split(end, day, splits) is None
        )

    quarters = tuple(
        p for p in periods_until(state.calendar, day) if p.kind == "kwartaal" and current(p.end)
    )
    concept = "aandelen_uitstaand"
    sec = [
        v
        for v in (*quarterly, *state.values)
        if v.source == "sec"
        and v.observation.concept == concept
        and current(v.observation.provider_key)
    ]
    documents = [
        o
        for o in state.manual
        if o.concept == concept and o.withdrawn_at is None and current(o.period_end)
    ]
    ends = {v.observation.provider_key for v in sec} | {o.period_end for o in documents}
    supplier = next((v for v in market if v.concept == concept), None)
    supplied = supplier.sources[0].on_date if supplier else None
    for end in sorted(ends, reverse=True):
        if supplied is not None and supplied > end + Q4_MARGE:
            break
        ranked = [
            v
            for v in (
                _opening_sec(sec, concept, end, day, None),
                _opening_document(documents, concept, end, day, None, own_date=True),
            )
            if v is not None
        ]
        if ranked:
            if supplier and supplied and abs(supplied - end) <= Q4_MARGE:
                ranked.append(supplier)
            return quarters, _by_source_order(*ranked)
    return quarters, None


def _shares_split_reason(split: CapitalAction) -> str:
    return f"Aandelenstand onbruikbaar door de splitsing van {split.ex_date}."


@dataclass(slots=True)
class SplitHistory:
    actions: tuple[CapitalAction, ...]
    reference_date: date
    blocked: dict[date, CapitalAction] = field(default_factory=dict)

    def blocks(self, stand: date, published: date, year_end: date | None) -> bool:
        split = blocking_split(stand, published, self.actions)
        if split is None:
            return False
        if year_end is not None:
            previous = self.blocked.get(year_end)
            if previous is None or previous.ex_date < split.ex_date:
                self.blocked[year_end] = split
        return True


def _shares_before_split(
    values: list[SourceValue],
    calendar: tuple[FiscalPeriod, ...],
    fundamentals: ImportRecord | None,
    esef: ReportsContent | None,
    splits: SplitHistory,
) -> list[SourceValue]:
    _, share_links = eodhd_value_links(calendar, values)
    fetched = (
        None if fundamentals is None else fundamentals.fetched_at.astimezone(LOKALE_ZONE).date()
    )
    published = {
        r.report.source_id: r.report.registered_at.date()
        for r in (() if esef is None else esef.imports)
    }
    found = []
    for value in values:
        row = value.observation
        if row.concept == "aandelen_uitstaand":
            period = share_links.get((row.period_kind, row.provider_key))
            if value.source == "eodhd" and fetched is not None:
                end = None if period is None else period.end
                if splits.blocks(row.provider_key, fetched, end):
                    continue
            if (
                value.source == "esef"
                and (day := published.get(value.origin)) is not None
                and splits.blocks(row.provider_key, day, row.provider_key)
            ):
                continue
        found.append(value)
    return found


def _price_factor(
    currency: SnapshotCurrency, day: date | None, quote: str | None, rates: Mapping[date, Decimal]
) -> PriceFactor:
    target = currency.calculation.currency
    if day is None or quote is None:
        return PriceFactor(day, None, "valuta of handelsdag van de koers ontbreekt")
    if target is None:
        return PriceFactor(day, None, UNKNOWN_CURRENCY)
    if quote == target:
        return PriceFactor(day, Decimal(1))
    rate = rates.get(day)
    if rate is None or currency.pair != f"{quote}{target}" or currency.delivery_id is None:
        return PriceFactor(
            day, None, f"Wisselkoers {quote} → {target} ontbreekt op de handelsdag {day}"
        )
    return PriceFactor(day, rate, source_path=f"{fx_code(currency.pair)} {day}.close")


def with_price_factors(selection: Selection) -> Selection:
    currency = selection.currency
    if currency is None:
        return selection
    rates = {r.on_date: r.rate for r in currency.rates}
    close = next(
        (
            v
            for v in selection.analysis_values
            if v.concept == "slotkoers" and v.on_date == selection.reference_date
        ),
        None,
    )
    quotes: dict[date, str | None] = (
        {p.trade_date: p.currency for p in selection.analysis.prices if p.close is not None}
        if selection.analysis
        else {}
    )
    for _, source in selection.year_end_closes or ():
        if source.on_date:
            quotes[source.on_date] = close.currency if close else None
    trade_date = None
    if close:
        dates = {s.on_date for s in close.sources if s.on_date}
        if len(dates) == 1:
            trade_date = dates.pop()
            quotes[trade_date] = close.currency
    days = {day: _price_factor(currency, day, quote, rates) for day, quote in quotes.items()}
    chosen = None
    if close:
        chosen = (
            days.pop(trade_date)
            if trade_date
            else _price_factor(currency, None, close.currency, rates)
        )
    values = selection.values
    if chosen and chosen.source_path and chosen.factor is not None:
        source = SnapshotSource(
            "eodhd", str(currency.delivery_id), chosen.source_path, chosen.factor, chosen.trade_date
        )
        values += (
            SnapshotValue(
                "wisselkoers",
                None,
                selection.reference_date,
                chosen.factor,
                "verhouding",
                currency.calculation.currency,
                "bevestigd",
                (source,),
                document_confirmed=False,
            ),
        )
    return replace(
        selection, values=values, currency=replace(currency, factors=PriceFactors(chosen, days))
    )


def filing_end_dates(esef: ReportsContent) -> dict[str, date]:
    """Het periode-einde per filing-ID van de actuele selectie."""
    return {r.report.source_id: r.report.period_end for r in esef.imports}


def _year_label(start: date, end: date) -> str:
    """Het kalenderjaar met de meeste dagen in de periode (begin en einde inclusief); bij
    gelijkspel het jaar van de einddatum."""
    days = {
        year: (min(end, date(year, 12, 31)) - max(start, date(year, 1, 1))).days + 1
        for year in range(start.year, end.year + 1)
    }
    return str(max(reversed(days), key=lambda year: days[year]))


CONCEPTS = {concept.key: concept for concept in CATALOG}
NO_FIGURE_SOURCE = "het document is geen jaarverslag of kwartaalbericht meer"
# De reden van een cijferrun die een andere uitleesronde las dan bij het vastleggen geldt.
REREAD_REASON = "document intussen opnieuw uitgelezen"


def _cell_value(cell: FigureEvidenceCell, concept: str) -> Decimal:
    """De waarde van één cel van een som met dezelfde tekenregel als de cijferrun
    (`signed_value`), zodat de cellen optellen tot de vastgelegde waarde."""
    shown = shown_number(cell.shown)
    if shown is None:
        raise ValueError(f"Cel zonder getal: {cell.shown!r}")
    return signed_value(shown, cell.scale, CONCEPTS[concept])


def ran_at_text(document: Document) -> bool:
    """De laatste figure-run loopt nog, of liep toen de laatste ronde haar tekst vastlegde:
    zijn rondecontrole na die ronde gaf REREAD_REASON (documentketen 2b). Die run nam zijn
    eindtijd onder de lock van de rondecontrole, dus na het vastleggen van de tekst; een
    run die eindigde vóór een latere ronde houdt die niet tegen."""
    run, extraction = document.figures, document.extraction
    if run is None:
        return False
    if run.status == "bezig":
        return True
    committed = None if extraction is None else extraction.finished_at
    return (
        committed is not None
        and run.reason == REREAD_REASON
        and run.finished_at is not None
        and run.finished_at >= committed
    )


def text_run(document: Document) -> UUID | None:
    """De laatste geslaagde uitleesronde van het document, of None."""
    return None if document.extraction is None else document.extraction.text_run_id


_CURRENCY = re.compile(r"[A-Z]{3}")
_CONCEPT_REFERENCE = re.compile(r"`([a-z0-9_]+)`")


def concepts() -> tuple[Concept, ...]:
    """Geef alle begrippen in catalogusvolgorde."""
    return CATALOG


def question_definition(key: str) -> str:
    """De definitie voor het model, met de definitie van elk begrip dat ze noemt
    (lease-definitie): ook als dat begrip niet gevraagd is, ziet het model dat een regel
    daarbij hoort en niet bij het gevraagde begrip."""
    definition = CONCEPTS[key].definition
    named = dict.fromkeys(
        found for found in _CONCEPT_REFERENCE.findall(definition) if found in CONCEPTS
    )
    return " ".join(
        [definition, *(f"(`{other}`: {CONCEPTS[other].definition})" for other in named)]
    )


@dataclass(frozen=True, slots=True)
class CheckedValue:
    concept: str
    unit: Literal["bedrag", "aantal", "fractie", "verhouding"]
    value: Decimal
    currency: str | None
    reason: str


def is_market_concept(key: str) -> bool:
    """Of een begrip publicatiedatums en automatische marktselectie gebruikt."""
    return key in MARKET_KEYS


def market_observation_scope(key: str, company_id: UUID, currency: str | None) -> str | None:
    """Lockbereik uit de catalogus en de rekenvaluta (`Evidence.calculation_currency`) of de
    onderneming.

    Geen marktbegrip geeft None. Een onbekende rekenvaluta blijft bij vastleggen onder
    de bestaande waarnemingsvalidatie vallen.
    """
    if not is_market_concept(key):
        return None
    concept = CONCEPTS[key]
    scope = currency if concept.validity == "valuta" else str(company_id)
    return f"{scope}|{concept.key}"


def check_observation(observation: ObservationInput) -> CheckedValue:  # noqa: PLR0912 — validatieregels
    """Toets wat zonder opslag te toetsen is: reden, begrip, getal, teken, valuta en positie.

    Anders InvalidObservationError met de reden.
    """
    reason = observation.reason.strip()
    if not reason:
        raise InvalidObservationError("Reden is verplicht: zeg waarom deze waarneming nodig is")
    concept = CONCEPTS.get(observation.concept)
    if concept is None:
        raise InvalidObservationError(f"Onbekend begrip {observation.concept!r}")
    unit: Literal["bedrag", "aantal", "fractie", "verhouding"]
    if concept.unit == "bedrag":
        unit = "bedrag"
    elif concept.unit == "aantal" or (
        concept.key in MARKET_KEYS and concept.unit in ("fractie", "verhouding")
    ):
        unit = concept.unit
    else:
        raise InvalidObservationError(
            f"Begrip {concept.key} heeft eenheid {concept.unit}; alleen bedrag of aantal kan nu"
        )
    try:
        value = Decimal(observation.value.strip())
    except InvalidOperation:
        value = Decimal("NaN")
    if not value.is_finite():
        raise InvalidObservationError(f"Waarde {observation.value!r} is geen getal")
    if concept.sign == "niet-negatief" and value < 0:
        raise InvalidObservationError(f"Begrip {concept.key} is niet-negatief; waarde {value}")
    currency = (observation.currency or "").strip() or None  # leeg is geen valuta
    if unit == "bedrag" and currency is None:
        raise InvalidObservationError(f"Valuta is verplicht bij {concept.key} (eenheid bedrag)")
    if unit == "bedrag" and not _CURRENCY.fullmatch(currency or ""):
        raise InvalidObservationError(f"Valuta {currency!r} is geen code van drie hoofdletters")
    if unit == "aantal" and currency is not None:
        raise InvalidObservationError(f"Geen valuta bij {concept.key} (eenheid aantal)")
    if observation.validity is not None and observation.validity != concept.validity:
        raise InvalidObservationError(f"Geldigheid van {concept.key} is {concept.validity}")
    if concept.key in MARKET_KEYS and unit == "fractie" and abs(value) >= 1:
        raise InvalidObservationError("Een fractie moet absoluut kleiner dan 1 zijn")
    if observation.position < 1:
        raise InvalidObservationError(
            f"Positie {observation.position} bestaat niet; pagina's en passages beginnen bij 1"
        )
    return CheckedValue(concept.key, unit, value, currency, reason)


def disputed_value(  # noqa: PLR0913, PLR0917 — de bevestigingsinvoer plus de betwiste combinatie
    calendar: tuple[FiscalPeriod, ...],
    values: Iterable[SourceValue],
    concept: str,
    period: FiscalPeriod,
    source: DisputableSource,
    filing_ends: Mapping[str, date],
) -> DisputedValue:
    """De waarde van `source` voor dit begrip en deze periode of datum die in de bevestiging
    telt (besluit D2): bij meer waarden van die bron de filing over de laatste verslagperiode."""
    target = period.end if is_stock(concept) else period.period
    found = [
        value
        for item in confirm(calendar, values, filing_ends=filing_ends).confirmations
        if item.concept == concept and (item.on_date or item.period) == target
        for value in item.values
        if value.source == source
    ]
    where = f"{concept} {period.kind} {period.label}"
    if not found:
        raise InvalidObservationError(
            f"Geen {source}-waarde voor {where} in de bevestiging; er is niets te corrigeren"
        )
    first = found[0]
    return DisputedValue(
        source, first.origin, first.observation.source_path, first.observation.value
    )


def in_report(observation: FinancialObservation, source_id: str) -> FinancialObservation:
    """Een waarneming zonder eigen rapportage hoort bij de rapportage van de levering."""
    if observation.report_id is not None:
        return observation
    return replace(
        observation, report_id=source_id, source_path=f"{source_id} {observation.source_path}"
    )


def _split_adjusted(
    amount: Decimal, day: date, last_day: date, splits: Iterable[CapitalAction]
) -> Decimal | None:
    numerator = denominator = Decimal(1)
    for split in splits:
        if split.kind == "split" and day < split.ex_date <= last_day:
            if not split.numerator or not split.denominator:
                return None
            numerator *= split.numerator
            denominator *= split.denominator
    return amount if numerator == denominator else amount * denominator / numerator


def missing_split_warning(
    prices: Iterable[PriceObservation], splits: Iterable[CapitalAction], day: date
) -> str:
    split_days = {s.ex_date for s in splits if s.numerator and s.denominator}
    ordered = sorted((p for p in prices if p.trade_date <= day), key=lambda p: p.trade_date)
    warnings = []
    for previous, current in pairwise(ordered):
        if current.trade_date in split_days:
            continue
        before, after = previous.close, current.close
        adjusted_before, adjusted_after = previous.adjusted_close, current.adjusted_close
        if not (before and after and adjusted_before and adjusted_after):
            continue
        first, second = before * adjusted_after, after * adjusted_before
        if 0 < min(first, second) * Decimal("1.2") <= max(first, second):
            warnings.append(f"mogelijke splitsing zonder splitsingsregel op {current.trade_date}")
    return ". ".join(warnings)


def price_summary(
    status: DatasetStatus,
    prices: Iterable[PriceObservation],
    splits: tuple[CapitalAction, ...] = (),
) -> PriceSummary:
    """De laatste slotkoers en de slotkoersen van de vijf jaar tot en met die dag, oplopend.

    Alleen slotkoersen die op de basis van de laatste handelsdag zijn om te rekenen.
    """
    closes = sorted(
        (price.trade_date, price.close, price.currency)
        for price in prices
        if price.close is not None
    )
    if not closes:
        return PriceSummary(status, None, ())
    last_date, last_close, currency = closes[-1]
    start = years_back(last_date, PRICE_YEARS)
    return PriceSummary(
        status,
        LastClose(last_date, last_close, currency),
        tuple(
            ClosingPrice(day, adjusted)
            for day, close, _ in closes
            if day >= start
            and (adjusted := _split_adjusted(close, day, last_date, splits)) is not None
        ),
    )


def dividend_years(
    actions: Iterable[CapitalAction],
    today: date,
    splits: tuple[CapitalAction, ...] = (),
    last_day: date | None = None,
) -> tuple[DividendYear, ...]:
    """Per kalenderjaar van de ex-datum en per valuta de som van de dividenden per aandeel.

    Alleen de vijf volledige kalenderjaren vóór `today`; splitsingen tellen niet en een jaar
    zonder dividend ontbreekt. Een ontbrekend of niet om te rekenen bedrag maakt de jaarsom
    onbekend (None). De valuta komt uit de normalisatie, die bij een dividend zonder geleverde
    valuta die van de notering invult. Oplopend op jaar en dan op valuta.
    """
    first = today.year - _DIVIDEND_YEARS
    sums: dict[tuple[int, str | None], Decimal | None] = {}
    for action in actions:
        year = action.ex_date.year
        if action.kind != "dividend" or not first <= year < today.year:
            continue
        key = (year, action.currency)
        total = sums.get(key, Decimal(0))
        amount = action.amount
        if amount is not None and last_day is not None:
            amount = _split_adjusted(amount, action.ex_date, last_day, splits)
        sums[key] = None if total is None or amount is None else total + amount
    ordered = sorted(sums.items(), key=lambda item: (item[0][0], item[0][1] or ""))
    return tuple(DividendYear(year, currency, amount) for (year, currency), amount in ordered)


def latest_dividend(actions: Iterable[CapitalAction]) -> LatestDividend | None:
    """Het dividend met de laatste ex-datum; None zonder dividenden."""
    dividends = [action for action in actions if action.kind == "dividend"]
    if not dividends:
        return None
    latest = max(dividends, key=lambda action: action.ex_date)
    return LatestDividend(latest.ex_date, latest.amount, latest.currency)


def document_filename(raw: str) -> str:
    """Alleen de laatste naamcomponent, zonder besturings- of opmaaktekens, hoogstens 255."""
    name = raw.replace("\\", "/").rsplit("/", 1)[-1]
    name = "".join(ch for ch in name if unicodedata.category(ch)[0] != "C").strip()
    name = name[:DOCUMENT_FILENAME_MAX_LENGTH].strip()
    return name if name.strip(".") else "document"


def document_media_type(upload: DocumentUpload) -> DocumentMediaType:
    """Het type als de inhoud erbij past; anders InvalidDocumentError met de reden.

    HTML wordt niet inhoudelijk gecontroleerd: `html_passages` leest elke bytereeks.
    """
    size = len(upload.content)
    if size == 0:
        raise InvalidDocumentError("Het bestand is leeg.")
    if size > DOCUMENT_MAX_BYTES:
        raise InvalidDocumentError("Het bestand is groter dan 50 MB.")
    media_type = upload.media_type.split(";")[0].strip().lower()
    if media_type == "application/pdf":
        if not upload.content.startswith(b"%PDF-"):
            raise InvalidDocumentError("Geen geldige PDF: het bestand begint niet met %PDF-.")
        return "application/pdf"
    if media_type == "text/plain":
        try:
            upload.content.decode("utf-8")
        except UnicodeDecodeError:
            raise InvalidDocumentError(
                "Geen platte tekst: het bestand is geen geldige UTF-8."
            ) from None
        return "text/plain"
    if media_type == "text/html":
        return "text/html"
    raise InvalidDocumentError(
        "Alleen HTML, een PDF of platte tekst (UTF-8) kan worden toegevoegd."
    )


def document_source(
    source_type: str, source_description: str | None
) -> tuple[DocumentSourceType, str | None]:
    """Brontype en omschrijving als ze samen kloppen; anders InvalidDocumentError.

    Een omschrijving van alleen spaties telt als geen omschrijving; een NUL-teken
    weigert PostgreSQL in tekst en is dus ongeldig.
    """
    checked = next((item for item in DOCUMENT_SOURCE_TYPES if item == source_type), None)
    if checked is None:
        raise InvalidDocumentError(
            f"Onbekend brontype; kies uit {', '.join(DOCUMENT_SOURCE_TYPES)}."
        )
    description = (source_description or "").strip() or None
    if checked == "overig":
        if description is None:
            raise InvalidDocumentError("Bij brontype overig hoort een korte omschrijving.")
        if len(description) > DOCUMENT_SOURCE_DESCRIPTION_MAX_LENGTH:
            raise InvalidDocumentError("De omschrijving is langer dan 200 tekens.")
        if "\x00" in description:
            raise InvalidDocumentError("De omschrijving bevat een NUL-teken.")
    elif description is not None:
        raise InvalidDocumentError("Alleen bij brontype overig hoort een omschrijving.")
    return checked, description


def prepare_document(upload: DocumentUpload) -> PreparedDocument:
    """Controleer bestand en brontype en bepaal naam en SHA-256; raakt geen opslag."""
    source_type, source_description = document_source(upload.source_type, upload.source_description)
    media_type = document_media_type(upload)
    return PreparedDocument(
        filename=document_filename(upload.filename),
        media_type=media_type,
        sha256=hashlib.sha256(upload.content).hexdigest(),
        content=upload.content,
        source_type=source_type,
        source_description=source_description,
        # Alleen HTML leest de charset; bewaard, zodat herextractie zonder netwerk gelijk is.
        charset=charset_parameter(upload.media_type) if media_type == "text/html" else None,
    )


_EXTENSIONS: dict[DocumentMediaType, str] = {
    "application/pdf": ".pdf",
    "text/html": ".html",
    "text/plain": ".txt",
}
_PERCENT = re.compile(rb"%([0-9A-Fa-f]{2})")


def _url_path_name(url: str) -> str:
    """Het laatste deel van het URL-pad, procentgedecodeerd; leeg zonder pad."""
    rest = url.partition("://")[2]
    path = rest.split("?", 1)[0].split("#", 1)[0]
    _, slash, path = path.partition("/")
    segment = path.rstrip("/").rsplit("/", 1)[-1] if slash else ""
    raw = _PERCENT.sub(lambda m: bytes.fromhex(m.group(1).decode()), segment.encode())
    return raw.decode("utf-8", errors="replace")


def web_filename(page: WebPage, title: str | None) -> str:
    """De titel, anders het laatste deel van het URL-pad, met de extensie bij het mediatype
    en de regels van `document_filename`."""
    extension = _EXTENSIONS[page.media_type]
    base = (title or "").replace("/", "-").replace("\\", "-").strip()
    if not base:
        base = document_filename(_url_path_name(page.final_url))
        base = "" if base == "document" else base
    if base.lower().endswith(extension):
        base = base[: -len(extension)]
    base = base[: DOCUMENT_FILENAME_MAX_LENGTH - len(extension)].strip() or "document"
    return document_filename(base + extension)


def prepare_web_document(
    page: WebPage, source_type: str, source_description: str | None
) -> tuple[PreparedDocument, DocumentOrigin]:
    """Een opgehaalde pagina als gecontroleerd document, met zijn herkomst; raakt geen
    opslag. Titel en publicatiedatum komen alleen uit HTML."""
    content_type = page.media_type + (f"; charset={page.charset}" if page.charset else "")
    details = (
        html_details(page.content, charset_label(page.charset))
        if page.media_type == "text/html"
        else None
    )
    title = None if details is None else details.title
    document = prepare_document(
        DocumentUpload(
            web_filename(page, title), content_type, page.content, source_type, source_description
        )
    )
    origin = DocumentOrigin(
        requested_url=page.requested_url,
        final_url=page.final_url,
        fetched_at=page.fetched_at,
        title=title,
        published_on=None if details is None else details.published_on,
    )
    return document, origin


PDF_EXTRACTOR = "pdftotext"
TEXT_EXTRACTOR = "aimm-tekst"
# Verhoog bij een inhoudelijke wijziging van `text_passages`.
TEXT_EXTRACTOR_VERSION = "1"
_FILE_UNAVAILABLE = "het bestand ontbreekt in de documentopslag"
_BLANK_LINE = re.compile(r"\n[ \t]*\n")


def text_passages(content: bytes) -> tuple[str, ...]:
    """Passages van aangeleverde tekst, gesplitst op lege regels, in volgorde.

    Een passage zonder tekst telt niet mee. NUL-tekens verdwijnen: PostgreSQL `text`
    kan ze niet bevatten.
    """
    text = content.decode("utf-8", errors="replace").replace("\x00", "").removeprefix("\ufeff")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return tuple(part.strip() for part in _BLANK_LINE.split(text) if part.strip())


def read_in_parts(
    request: FigureRequest, read: Callable[[FigureRequest], FigureReading]
) -> FigureReading:
    """Eén modelbeurt (`read`) per deel van het document (`figure_parts`), na elkaar, en hun
    samengevoegde uitkomst (`merge_readings`)."""
    parts = figure_parts(request)
    return merge_readings(parts, [read(part) for part in parts])


def empty_count(items: tuple[str, ...]) -> int:
    """Het aantal pagina's of passages zonder zichtbare tekst."""
    return sum(1 for item in items if not item.strip())


def extraction_status(result: ExtractedText) -> ExtractionStatus:
    """`mislukt` met een reden; `geen_tekst` als nergens tekst staat, ook bij nul pagina's."""
    if result.reason is not None:
        return "mislukt"
    if empty_count(result.items) == len(result.items):
        return "geen_tekst"
    return "gereed"


class DocumentReader:
    """Tekst uit een opgeslagen bestand, zonder database: Application roept `extract`
    buiten elke transactie aan. Een verwacht falen wordt een uitkomst met reden."""

    def __init__(self, files: DocumentFiles, pdf: DocumentText) -> None:
        self._files = files
        self._pdf = pdf

    def extract(self, document: Document, storage_ref: str) -> ExtractedText:
        if document.media_type == "application/pdf":
            version: str | None = None
            try:
                version = self._pdf.version()
                pages = self._pdf.pages(self._files.path(storage_ref))
            except TextExtractionError as error:
                return ExtractedText(PDF_EXTRACTOR, version, (), str(error))
            except DocumentFileUnavailableError:
                return ExtractedText(PDF_EXTRACTOR, version, (), _FILE_UNAVAILABLE)
            return ExtractedText(PDF_EXTRACTOR, version, pages)
        html = document.media_type == "text/html"
        extractor, extractor_version = (
            (HTML_EXTRACTOR, HTML_EXTRACTOR_VERSION)
            if html
            else (TEXT_EXTRACTOR, TEXT_EXTRACTOR_VERSION)
        )
        try:
            with self._files.open(storage_ref) as file:
                content = file.read()
        except DocumentFileUnavailableError:
            return ExtractedText(extractor, extractor_version, (), _FILE_UNAVAILABLE)
        items = html_passages(content, document.charset) if html else text_passages(content)
        return ExtractedText(extractor, extractor_version, items)

    def dated_market_positions(
        self, document: Document, storage_ref: str, proof: MarketProof
    ) -> set[int]:
        """Geef de passages met bewezen datum en getal binnen dezelfde HTML-tabel."""
        if document.media_type != "text/html":
            return set()
        try:
            with self._files.open(storage_ref) as file:
                tables = html_table_rows(file.read(), document.charset)
        except DocumentFileUnavailableError:
            return set()
        return dated_market_table_positions(tables, proof)


@dataclass(frozen=True, slots=True)
class FiscalInputs:
    calendar: tuple[FiscalPeriod, ...]
    values: tuple[SourceValue, ...]
    checks: tuple[FilingCheck, ...]
    manual: tuple[ManualObservation, ...]
    confirmation: ConfirmationResult
    calculation: CalculationCurrency
    debt: dict[tuple[str, date], tuple[Decimal | None, ...]]
    esef_debt: dict[date, Mapping[str, EsefDebt]]
    # Balansdata waarop een ESEF-levering contractverplichtingen tagt.
    esef_contracts: frozenset[date] = frozenset()
    # Waarom het aandeel buiten de modelvorm valt (`model_scope_reason`); None daarbinnen.
    out_of_scope: str | None = None

    def confirmed(self) -> ConfirmationResult:
        """De bevestiging uit de bronnen, met de toets van het schuldtotaal en de afleiding
        van bruto schuld zonder leases."""
        confirmed = with_esef_debt_total(
            self.confirmation,
            self.calendar,
            debt=self.debt,
            esef_debt=self.esef_debt,
            currency=self.calculation.currency,
        )
        return with_gross_debt(
            confirmed, self.calendar, debt=self.debt, currency=self.calculation.currency
        )

    def state(
        self, obligations: Mapping[str, PeriodRequirement], now: datetime
    ) -> ConfirmationState:
        result = self.confirmed()
        found = overview(
            self.calendar,
            result,
            self.manual,
            reference_date=now.date(),
            obligations=self.obligations(obligations),
            checks=self.checks,
            currency=self.calculation.currency,
        )
        return ConfirmationState(
            self.calendar, result, replace(found, model_scope_reason=self.out_of_scope)
        )

    def obligations(
        self, requirements: Mapping[str, PeriodRequirement]
    ) -> Mapping[str, PeriodRequirement]:
        """Buiten de modelvorm is geen begrip verplicht."""
        return {} if self.out_of_scope else requirements


def _p0_shares_reason(
    state: FiscalInputs,
    values: tuple[SnapshotValue, ...],
    reference_date: date,
    splits: tuple[CapitalAction, ...],
) -> str | None:
    """Bij P0 gebruikt de vergelijking de jaarstand uit het laatste afgesloten boekjaar."""
    if not splits:
        return None
    year = next((p for p in reversed(state.calendar) if p.end < reference_date), None)
    if year is None:
        return None
    key = ("aandelen_uitstaand", year.end)
    value = next((v for v in values if (v.concept, v.on_date) == key), None)
    if value is None:
        return None
    split = blocking_split(value.sources[0].on_date or year.end, reference_date, splits)
    return None if split is None else _shares_split_reason(split)


def report_periods(
    calendar: Iterable[FiscalPeriod | ReportPeriod],
    open_labels: Iterable[str],
    searched: Mapping[str, datetime],
) -> tuple[ReportPeriod, ...]:
    """De perioden voor een zoekactie (rapporten-zoeken): de kalenderperioden met een open
    vereiste combinatie. Eerst de nog nooit gezochte, nieuwste eerst; daarna de eerder
    gezochte, het langst geleden gezocht eerst. Hooguit `REPORT_SEARCH_MAX_PERIODS`."""
    wanted = set(open_labels)
    periods = [p for p in calendar if p.label in wanted]
    fresh = sorted(
        (p for p in periods if p.label not in searched),
        key=lambda p: (p.end, p.start),
        reverse=True,
    )
    known = sorted(
        (p for p in periods if p.label in searched),
        key=lambda p: (searched[p.label], -p.end.toordinal(), -p.start.toordinal()),
    )
    return tuple(
        ReportPeriod(p.kind, p.label, p.start, p.end)
        for p in [*fresh, *known][:REPORT_SEARCH_MAX_PERIODS]
    )


def _document_key(source: SnapshotSource) -> UUID | None:
    """Het document van een documentbron, of de waarneming die ernaar verwijst: een gekozen
    documentcijfer bewaart alleen het waarnemings-ID als oorsprong (spec 34)."""
    if source.document_id is not None:
        return source.document_id
    try:
        return UUID(source.origin)
    except ValueError:
        return None


def market_rows(
    observations: tuple[ManualObservation, ...], currency: str | None, day: date
) -> tuple[OverviewRow, ...]:
    values, missing = market_values(observations, currency, day)
    selected = {v.concept: v for v in values}
    reasons = {r.concept: r.reason for r in missing}
    rows = []
    for concept in MARKET_CONCEPTS:
        value = selected.get(concept.key)
        observation = (
            None
            if value is None
            else next(o for o in observations if str(o.id) == value.sources[0].origin)
        )
        sources = (
            ()
            if observation is None
            else (
                OverviewValue(
                    SourceValue(
                        "document",
                        str(observation.id),
                        FinancialObservation(
                            concept.key,
                            "boekjaar",
                            observation.period_end,
                            observation.value,
                            observation.unit,
                            observation.currency,
                            observation.location,
                        ),
                    ),
                    observation,
                ),
            )
        )
        rows.append(
            OverviewRow(
                concept.key,
                False,
                "fractie" if concept.unit == "fractie" else "verhouding",
                None,
                None if value is None else value.on_date,
                None,
                "ontbrekend" if value is None else "leidend",
                reasons.get(concept.key),
                sources,
                tuple(
                    o
                    for o in observations
                    if o.concept == concept.key and o.withdrawn_at is not None
                ),
                usable=value is not None,
            )
        )
    return tuple(rows)


def market_values(
    observations: tuple[ManualObservation, ...],
    currency: str | None,
    day: date,
    until: date | None = None,
) -> tuple[tuple[SnapshotValue, ...], tuple[Ruling, ...]]:
    found = {v.concept: v for v in select_market(observations, day)}
    found |= {v.concept: v for v in select_market(observations, until or day)}
    values = tuple(found.values())
    present = {v.concept for v in values}
    missing = tuple(
        Ruling(
            c.key,
            day,
            "ontbrekend",
            UNKNOWN_CURRENCY.capitalize()
            if c.validity == "valuta" and currency is None
            else "Geen geldige marktwaarneming op of vóór de peildatum",
        )
        for c in MARKET_CONCEPTS
        if c.key not in present
    )
    return values, missing


@dataclass(frozen=True, slots=True)
class FiscalSources:
    esef: ReportsContent | None
    fundamentals: ImportRecord | None
    facts: NormalizedFacts
    extract: DeliveryExtract
    reports: Mapping[UUID, DeliveryExtract]
    sec_id: UUID | None
    sec: DeliveryExtract

    def fiscal_inputs(
        self, snapshot_splits: SplitHistory | None = None
    ) -> tuple[tuple[FiscalPeriod, ...], tuple[SourceValue, ...]]:
        esef, fundamentals = self.esef, self.fundamentals
        eodhd_years = self.extract.year_currencies
        calendar = derive_fiscal_years(
            () if esef is None else esef.financials,
            {} if esef is None else filing_end_dates(esef),
            eodhd_years,
        )
        delivery_id = self.sec_id
        available = self._source_values(esef, fundamentals)
        if snapshot_splits is not None:
            available = _shares_before_split(
                available, calendar, fundamentals, esef, snapshot_splits
            )
        if delivery_id is None:
            return calendar, tuple(available)
        calendar, sec = self._sec_values(
            delivery_id, eodhd_years, calendar, available, snapshot_splits=snapshot_splits
        )
        return calendar, (*available, *sec)

    def _calculation(
        self,
        esef: ReportsContent | None,
        calendar: tuple[FiscalPeriod, ...],
        eodhd_years: Mapping[date, str | None],
        day: date,
    ) -> CalculationCurrency:
        """De valuta van balanstotaal en jaarresultaat uit de bron van het nieuwste boekjaar
        tot en met `day`. Bij ESEF telt zoals voorheen de laatste filing over een boekjaar.
        Bij ongelijke valuta of ontbrekend bewijs blijft de rekenvaluta onbekend."""
        newest = next((p for p in reversed(calendar) if p.end <= day), None)
        if newest is None and calendar and calendar[0].source.startswith("EODHD:"):
            # De vijf jaareinden in de actuele kalender kunnen na de peildatum liggen.
            history: list[FiscalPeriod] = []
            _append_eodhd_years(history, sorted(end for end in eodhd_years if end <= day))
            newest = history[-1] if history else None
        if newest is not None and newest.source.startswith("EODHD:"):
            return CalculationCurrency(
                eodhd_years[newest.eodhd_key or newest.end], newest.label, "EODHD"
            )
        years = {p.end: p.label for p in calendar if p.source.startswith("ESEF:")}
        records = [
            (r.report.period_end, r.report.source_id, r.delivery_id)
            for r in (() if esef is None else esef.imports)
            if r.delivery_id is not None
            and r.report.period_end <= day
            and r.report.period_end in years
        ]
        if not records:
            return CalculationCurrency(None, None)
        end, _, delivery_id = max(records)
        found = self.reports[delivery_id].calculation_currencies
        return CalculationCurrency(found.get(end), years[end])

    def _filing_evidence(
        self, esef: ReportsContent | None
    ) -> tuple[tuple[FilingCheck, ...], dict[date, Mapping[str, EsefDebt]], frozenset[date]]:
        """Rekencontroles, bruto schuld en de balansdata met getagde contractverplichtingen uit
        de opgeslagen leveringen. De selectie van `reports` staat op verslagperiode-einde. Per
        balansdatum vervangt de nieuwere filing de schuldwaarden van de oudere, ook met een
        lege verzameling."""
        checks: list[FilingCheck] = []
        debt: dict[date, Mapping[str, EsefDebt]] = {}
        contracts: set[date] = set()
        seen: set[UUID] = set()
        for record in () if esef is None else esef.imports:
            if record.delivery_id is None or record.delivery_id in seen:
                continue
            seen.add(record.delivery_id)
            found = self.reports[record.delivery_id]
            checks += found.checks
            debt.update(found.esef_debt)
            contracts |= found.contract_signals
        return tuple(checks), debt, frozenset(contracts)

    def _source_values(
        self, esef: ReportsContent | None, fundamentals: ImportRecord | None
    ) -> list[SourceValue]:
        """De ESEF-waarden van de actuele selectie (oorsprong: filing-ID) en de EODHD-waarden
        van dezelfde fundamentals-levering als de boekjaarafleiding (oorsprong: leverings-ID)."""
        values = [
            SourceValue("esef", financial.report_id or "?", financial)
            for financial in (() if esef is None else esef.financials)
        ]
        if fundamentals is not None and fundamentals.delivery_id is not None:
            facts = self.facts
            values += [
                SourceValue("eodhd", str(fundamentals.delivery_id), financial)
                for financial in facts.financials
            ]
        return values

    def _contract_rulings(self, state: FiscalInputs) -> tuple[Ruling, ...]:
        """Een melding op elk jaareinde waarop ESEF of de SEC-10-K contractverplichtingen tagt;
        de volledigheidscontrole toont haar alleen zonder getelde waarde."""
        filings = self.sec.sec_filings
        return tuple(
            Ruling("contractverplichtingen", period.end, "ontbrekend", CONTRACT_NOTICE, "contract")
            for period in state.calendar
            if period.end in state.esef_contracts or sec_contract_signal(filings, period.end)
        )

    def _sec_debt_notices(
        self,
        calendar: tuple[FiscalPeriod, ...],
        eodhd_years: Mapping[date, str | None],
    ) -> dict[CombinationKey, str]:
        """Per jaareinde waarom de 10-K geen bruto schuld inclusief leases geeft."""
        delivery_id = self.sec_id
        if delivery_id is None:
            return {}
        filings = self.sec.sec_filings
        links = eodhd_period_links(calendar, {("boekjaar", end) for end in eodhd_years})
        notices: dict[CombinationKey, str] = {}
        for link in links:
            notice = sec_debt_notice(filings, link.provider_key, eodhd_years[link.provider_key])
            if notice is not None:
                notices["bruto_schuld_totaal", link.period.end] = notice
        return notices

    def _sec_values(
        self,
        delivery_id: UUID,
        eodhd_years: Mapping[date, str | None],
        calendar: tuple[FiscalPeriod, ...],
        available: list[SourceValue],
        *,
        snapshot_splits: SplitHistory | None = None,
    ) -> tuple[tuple[FiscalPeriod, ...], list[SourceValue]]:
        filings = self.sec.sec_filings
        # Elke sleutel is een uniek paar (indieningsdag, accession). Alleen één
        # dag voor dezelfde 10-K bewijst wanneer de posten beschikbaar waren.
        dates: dict[str, list[date]] = {}
        for day, accession in filings:
            dates.setdefault(accession, []).append(day)
        filed = {key: days[0] for key, days in dates.items() if len(days) == 1}
        links = {
            link.period: link.provider_key
            for link in eodhd_period_links(calendar, {("boekjaar", end) for end in eodhd_years})
        }
        _, shares = eodhd_value_links(calendar, available)
        years_with_shares = set(shares.values())
        esef = {
            (v.observation.period_start, v.observation.provider_key, v.observation.concept)
            for v in available
            if v.source == "esef"
        }
        periods: list[FiscalPeriod] = []
        values: list[SourceValue] = []
        for year in calendar:
            end = links.get(year.period)
            currency = None if end is None else eodhd_years[end]
            # Selecteer de SEC-posten op de oorspronkelijke EODHD-sleutel; ESEF gaat voor. Een
            # SEC-aandelenstand telt ook naast een EODHD-jaarstand (besluit D2: SEC vóór EODHD);
            # alleen zonder EODHD-jaarstand bepaalt haar datum het einde van het boekjaar.
            facts = [
                fact
                for fact in sec_financials(filings, year, end, currency)
                if (fact.period_start, fact.provider_key, fact.concept) not in esef
            ]
            balance_date = next(
                (
                    fact.provider_key
                    for fact in facts
                    if fact.concept == "aandelen_uitstaand" and year.period not in years_with_shares
                ),
                year.end,
            )
            if snapshot_splits is not None:
                facts = [
                    fact
                    for fact in facts
                    if fact.concept != "aandelen_uitstaand"
                    or fact.report_id is None
                    # Een splitsing vóór een van de mogelijke datums kan de stand raken.
                    or not snapshot_splits.blocks(
                        fact.provider_key, max(dates[fact.report_id]), balance_date
                    )
                ]
            period = year
            if year.source.startswith("EODHD:"):
                start = periods[-1].end + timedelta(days=1) if periods else year.start
                period = replace(
                    year,
                    start=start,
                    end=balance_date,
                    eodhd_key=year.end if balance_date != year.end else None,
                )
            periods.append(period)
            values.extend(
                SourceValue(
                    "sec",
                    str(delivery_id),
                    replace(
                        fact,
                        provider_key=period.end,
                        filed_on=filed.get(fact.report_id) if fact.report_id else None,
                        period_start=None if fact.period_start is None else period.start,
                    ),
                )
                for fact in facts
            )
        return tuple(periods), values

    def read(
        self,
        manual: tuple[ManualObservation, ...],
        periods_by_document: Mapping[UUID, tuple[ReportPeriod, ...]],
        day: date,
        snapshot_splits: SplitHistory | None,
    ) -> FiscalInputs:
        calendar, values = self.fiscal_inputs(snapshot_splits)
        esef, eodhd_years = self.esef, self.extract.year_currencies
        manual = _with_current_fiscal_dates(manual, calendar)
        if snapshot_splits is not None:
            manual = tuple(
                o
                for o in manual
                if o.concept != "aandelen_uitstaand"
                or o.withdrawn_at is not None
                or not snapshot_splits.blocks(
                    o.period_end, snapshot_splits.reference_date, o.period_end
                )
            )
        filing_ends = {} if esef is None else filing_end_dates(esef)
        calculation = self._calculation(esef, calendar, eodhd_years, day)
        checks, esef_debt, esef_contracts = self._filing_evidence(esef)
        confirmation = confirm(
            calendar,
            values,
            manual,
            checks,
            filing_ends,
            currency=calculation.currency,
            reference_date=day,
            # Een vergelijkend cijfer kan uit een later verslag komen (D2).
            # Zonder zoekperiode dateert confirm het document via de actieve waarden.
            document_ends={
                doc: max(p.end for p in periods)
                for doc, periods in periods_by_document.items()
                if periods
            },
        )
        confirmation = with_notices(confirmation, self._sec_debt_notices(calendar, eodhd_years))
        return FiscalInputs(
            calendar,
            values,
            checks,
            manual,
            confirmation,
            calculation,
            {
                (origin, end): parts
                for origin in {v.origin for v in values if v.source == "eodhd"}
                for end, parts in self.extract.debt_parts.items()
            },
            esef_debt,
            esef_contracts,
            self.extract.model_scope_reason,
        )

    def selection_basis(
        self,
        day: date,
        manual: tuple[ManualObservation, ...],
        periods_by_document: Mapping[UUID, tuple[ReportPeriod, ...]],
        candidates: Iterable[ImportRecord],
        facts: Callable[[UUID, int], NormalizedFacts],
    ) -> SelectionBasis:
        # Ook een lege geslaagde splitsingslevering vervangt haar voorganger.
        record = max(candidates, key=lambda r: r.fetched_at, default=None)
        actions: tuple[CapitalAction, ...] = ()
        if record and record.delivery_id:
            version = record.normalization_version or NORMALIZATION_VERSION
            actions = facts(record.delivery_id, version).capital_actions
        splits = SplitHistory(actions, day)
        state = self.read(manual, periods_by_document, day, splits if actions else None)
        return SelectionBasis(state, splits, record)

    def currency(self, day: date) -> CalculationCurrency:
        calendar, _ = self.fiscal_inputs()
        return self._calculation(self.esef, calendar, self.extract.year_currencies, day)


type CloseCandidate = tuple[UUID, PriceObservation, int]


def close_start(day: date) -> date:
    return day - timedelta(days=7)


def select_close(candidates: Iterable[CloseCandidate], day: date) -> CloseCandidate | None:
    """Laatste handelsdag met koers. Bij gelijke dag wint de eerste (nieuwste) import."""
    start = close_start(day)
    return max(
        (c for c in candidates if start <= c[1].trade_date <= day and c[1].close is not None),
        key=lambda c: c[1].trade_date,
        default=None,
    )


def year_end_closes(
    anchor: SnapshotSource, prices: tuple[PriceObservation, ...], year_ends: tuple[date, ...]
) -> dict[date, SnapshotSource]:
    """De laatste handelsdag tot en met het boekjaareinde uit de P0-revisie.
    Ontbreekt die slotkoers, dan mag een eerdere koers het gat niet vullen.
    """
    closes = {}
    for end in year_ends:
        price = max(
            (p for p in prices if p.trade_date <= end), key=lambda p: p.trade_date, default=None
        )
        if price is not None and price.close is not None:
            closes[end] = SnapshotSource(
                anchor.source,
                anchor.origin,
                f"{price.trade_date}.close",
                price.close,
                price.trade_date,
            )
    return closes


@dataclass(frozen=True, slots=True)
class SelectionBasis:
    """Eén splitsingsrevisie voor de jaarstanden, P0 en de koersreeks."""

    state: FiscalInputs
    splits: SplitHistory
    record: ImportRecord | None


def market_context(
    context: AnalysisContext,
    day: date,
    listing: UUID | None,
    prices: tuple[PriceObservation, ...],
    splits: tuple[CapitalAction, ...] | None,
) -> AnalysisContext:
    start = years_back(day, 1)
    return replace(
        context,
        listing_id=listing,
        prices=tuple(p for p in prices if start < p.trade_date <= day),
        splits=splits,
    )


def find_quote(
    quote: str, position: int, here: str | None, texts: Callable[[], Iterable[str]]
) -> int | None:
    """Behoud de positie bij een tekstmatch. Verplaats alleen bij één vindplaats."""
    wanted = squash(quote)
    if not wanted:
        return None
    if here is not None and wanted in squash(here):
        return position
    matches = (i for i, text in enumerate(texts(), start=1) if wanted in squash(text))
    first = next(matches, None)
    return first if next(matches, None) is None else None


@dataclass(frozen=True, slots=True)
class SelectionDocuments:
    """Tekst en revisies onder hetzelfde slot. Lees alleen bij verplaatsing alle passages."""

    cited: Mapping[UUID, Document]
    texts: Mapping[tuple[UUID, int], str]
    passages: Callable[[UUID], tuple[str, ...]]
    documents: Sequence[Document] = ()
    searches: tuple[ReportSearch, ...] = ()

    def citations(self, values: Iterable[SnapshotValue]) -> dict[UUID, tuple[SnapshotPassage, ...]]:
        full: dict[UUID, tuple[str, ...]] = {}
        places: dict[tuple[UUID, int], list[str]] = {}

        def texts(doc: UUID) -> tuple[str, ...]:
            if doc not in full:
                full[doc] = self.passages(doc)
            return full[doc]

        for value in values:
            for source in value.sources:
                doc, pos, quote = source.document_id, source.position, source.quote
                if doc is None or pos is None or quote is None:
                    continue
                found = find_quote(quote, pos, self.texts.get((doc, pos)), partial(texts, doc))
                if found is not None:
                    quotes = places.setdefault((doc, found), [])
                    if quote not in quotes:
                        quotes.append(quote)

        result: dict[UUID, list[SnapshotPassage]] = {}
        for (doc, position), quotes in places.items():
            document = self.cited.get(doc)
            if document is None or document.withdrawn_at is not None or not document.extraction:
                continue
            revision = document.extraction.text_run_id
            text = self.texts.get((doc, position))
            if text is None:
                text = full[doc][position - 1]
            if revision is not None:
                result.setdefault(document.security_id, []).append(
                    SnapshotPassage(DocumentPassage(doc, position, text), revision, tuple(quotes))
                )
        return {owner: tuple(items) for owner, items in result.items()}


@dataclass(frozen=True, slots=True)
class SelectionInputs:
    company_id: UUID
    now: datetime
    basis: SelectionBasis
    currency: SnapshotCurrency
    closes: Iterable[CloseCandidate]
    shares: tuple[tuple[UUID, FinancialObservation], ...] | None
    market: tuple[ManualObservation, ...]
    fiscal: FiscalSources
    document_dates: Mapping[UUID, tuple[datetime, date | None]]
    obligations: Mapping[str, PeriodRequirement]
    listing_id: UUID | None
    security_id: UUID | None
    facts: Callable[[UUID, int], NormalizedFacts]
    load_documents: Callable[
        [tuple[ManualObservation, ...], set[tuple[UUID, int]]], SelectionDocuments
    ]

    def select(self, selection_id: UUID) -> Selection:
        selection, _ = self._base_selection(selection_id)
        cited = {
            s.document_id
            for v in selection.values
            for s in v.sources
            if s.document_id is not None and s.quote is not None
        }
        keys = {
            (s.document_id, s.position)
            for v in selection.values
            for s in v.sources
            if s.document_id is not None and s.position is not None and s.quote is not None
        }
        documents = self.load_documents(
            tuple(o for o in (*self.basis.state.manual, *self.market) if o.document_id in cited),
            keys,
        )
        anchor = close_anchor(selection)
        closes: dict[date, SnapshotSource] = {}
        context = None
        day = selection.reference_date
        if self.security_id is not None:
            freshness = actualiteit(
                periods_until(selection.calendar, day),
                coverage(documents.searches, documents.documents),
                day,
                periods_until(selection.calendar, day, legacy=True),
            )
            context = AnalysisContext(
                self.security_id,
                freshness,
                {
                    d.id: SnapshotDocument(d.filename, d.origins)
                    for d in documents.documents
                    if d.id in cited
                },
            )
        if anchor and anchor.price_version is not None and anchor.on_date:
            prices = self.facts(UUID(anchor.origin), anchor.price_version).prices
            ends = tuple(p.end for p in snapshot_boekjaren(selection))
            closes = year_end_closes(anchor, prices, ends)
            if context is not None:
                context = market_context(
                    context, anchor.on_date, self.listing_id, prices, self.basis.splits.actions
                )
        return with_price_factors(
            replace(
                selection,
                year_end_closes=tuple(closes.items()),
                passages=documents.citations(selection.values),
                analysis=context,
            )
        )

    def preview(self, selection_id: UUID) -> tuple[Selection, str | None]:
        """De opgeslagen grondslag met de prijsfactor van P0, zonder dossier en historie."""
        selection, quarter_source = self._base_selection(selection_id)
        return with_price_factors(selection), quarter_source

    def _base_selection(self, selection_id: UUID) -> tuple[Selection, str | None]:
        company_id, now, state = self.company_id, self.now, self.basis.state
        snapshot_splits = self.basis.splits
        reference_date, splits = snapshot_splits.reference_date, snapshot_splits.actions
        currency = self.currency
        calculation = state.calculation
        confirmations = snapshot_confirmations(state.confirmed(), reference_date)
        values = self._with_availability(snapshot_values(confirmations))
        occupied = {c.concept for c in confirmations if c.on_date == reference_date} | {
            v.concept for v in values if v.on_date == reference_date
        }
        market, missing = self._snapshot_market(
            reference_date, now, occupied, self.basis.record, splits
        )
        selected, market_missing = market_values(
            self.market,
            calculation.currency,
            reference_date,
            market_day(values + market, reference_date),
        )
        values += market + self._with_availability(selected)
        missing += market_missing
        # De openingsdatum (spec 33) vult de vijf balansposten alleen samen op de peildatum.
        extra_on_date: set[str] = set()
        quarterly, debt_notices = quarter_values(
            self.fiscal.sec_id, self.fiscal.sec, reference_date
        )
        opening_posts: dict[str, OpeningPost] = {}
        if not occupied.intersection(OPENING_CONCEPTS):
            opening, opening_missing, opening_posts = opening_balance(
                state.calendar,
                state.values,
                reference_date,
                tuple(k for x in self._extracts() for k in x.quarter_balance_keys),
                calculation.currency,
                manual=state.manual,
                year_values=values,
                quarterly=quarterly,
                debt_notices=debt_notices,
            )
            opening, values, missing = _document_shares(
                opening, values, missing, market, occupied, reference_date
            )
            opening = self._with_availability(opening)
            ttm, ttm_missing = ttm_values(
                state.calendar,
                state.values,
                reference_date,
                opening,
                calculation.currency,
                year_values=values,
                manual=state.manual,
                quarterly=quarterly,
            )
            if opening:
                extra_on_date.add("kortlopende_beleggingen")
            extra_on_date.update(value.concept for value in ttm)
            extra_on_date.update(ruling.concept for ruling in ttm_missing)
            values += opening + ttm
            missing += opening_missing + ttm_missing
        # De aandelenstand is ook verplicht als de optionele kwartaalbalans niet opent.
        if any(r.concept == "aandelen_uitstaand" for r in missing) or any(
            v.concept == "aandelen_uitstaand" and v in market for v in values
        ):
            _, stand = quarter_shares(state, quarterly, reference_date, splits, market)
            if stand is not None:
                values = tuple(
                    v for v in values if v.concept != stand.concept or v not in market
                ) + self._with_availability((stand,))
                missing = tuple(r for r in missing if r.concept != stand.concept)
        observations = snapshot_observations(values)
        split_rulings = tuple(
            Ruling(
                "aandelen_uitstaand", end, "ontbrekend", _shares_split_reason(split), "splitsing"
            )
            for end, split in snapshot_splits.blocked.items()
            if end < reference_date
        )
        missing += self.fiscal._contract_rulings(state) + invalid_rulings(confirmations)
        completeness = check_completeness(
            CompletenessInput(
                company_id,
                reference_date,
                tuple(p.period for p in state.calendar),
                observations,
                missing + split_rulings,
                calculation.currency,
            ),
            state.obligations(self.obligations),
            extra_on_date=extra_on_date,
        )
        latest, quarter_source = self._latest_quarter(state, quarterly, reference_date)
        completeness = replace(completeness, latest_quarter=latest)
        warnings = market_warnings(selected, calculation.currency, reference_date)
        if warnings:
            completeness = replace(
                completeness,
                combinations=tuple(
                    replace(row, reasons=(warnings[row.concept],))
                    if row.status == "beschikbaar" and row.concept in warnings
                    else row
                    for row in completeness.combinations
                ),
            )
        selection = Selection(
            id=selection_id,
            calendar=state.calendar,
            delivery_ids=tuple(
                dict.fromkeys(
                    i
                    for i in (
                        *self.fiscal.reports,
                        self.fiscal.sec_id,
                        self.fiscal.fundamentals.delivery_id if self.fiscal.fundamentals else None,
                        self.basis.record.delivery_id if self.basis.record else None,
                        currency.delivery_id,
                        *(
                            delivery
                            for delivery, _ in self.shares or ()
                            if "aandelen_uitstaand" not in occupied
                        ),
                        *(
                            UUID(source.origin)
                            for v in market
                            for source in v.sources
                            if source.source == "eodhd"
                        ),
                    )
                    if i is not None
                )
            ),
            observation_ids=tuple(o.id for o in (*state.manual, *self.market)),
            company_id=company_id,
            reference_date=reference_date,
            catalog_version=completeness.catalog_version,
            recorded_at=now,
            values=self._with_quotes(
                tuple(
                    value
                    for value, observation in zip(values, observations, strict=True)
                    if not unconfirmed_supplier_zero(observation)
                )
            ),
            completeness=completeness,
            rule=SourceRule(SOURCE_RULE, state.checks),
            currency=currency,
            p0_shares_reason=_p0_shares_reason(state, values, reference_date, splits),
            model_scope_reason=state.out_of_scope,
        )

        return with_meaning(
            selection, CONCEPTS, MARKET_KEYS, opening_posts=opening_posts
        ), quarter_source

    def _latest_quarter(
        self, state: FiscalInputs, quarterly: tuple[SourceValue, ...], reference_date: date
    ) -> tuple[date | None, str | None]:
        # Ook een stroom zonder bruikbare balans bewijst een nieuwer kwartaal.
        quarters = {
            o.period_end: o.filename
            for o in state.manual
            if o.period_kind == "kwartaal" and o.withdrawn_at is None
        }
        quarters.update((v.observation.provider_key, "SEC") for v in quarterly)
        for extract in self._extracts():
            quarters.update(
                (k, "EODHD")
                for k, filed in extract.quarter_filing_dates.items()
                if filed <= reference_date
            )
            quarters.update(
                (k, "EODHD")
                for k in extract.quarter_balance_keys
                if extract.quarter_filing_dates.get(k, k) <= reference_date
            )
        latest = max((k for k in quarters if k <= reference_date), default=None)
        return latest, quarters[latest] if latest else None

    def _extracts(self) -> tuple[DeliveryExtract, ...]:
        return (
            (self.fiscal.extract,)
            if any(v.source == "eodhd" for v in self.basis.state.values)
            else ()
        )

    def _with_quotes(self, values: tuple[SnapshotValue, ...]) -> tuple[SnapshotValue, ...]:
        """Elke documentbron draagt document, positie en de tekst waarop haar waarneming rust
        (documentketen 2b), zodat de link haar vindplaats zoekt. Rust een automatische
        documentwaarde op meer regels (een som, of meer citaten van een tekstbegrip), dan wordt
        zij één documentbron per regel, met de vindplaats en de waarde van die cel (bij een
        tekstbegrip het aantal citaten). Alleen lokaal."""

        observations = {o.id: o for o in (*self.basis.state.manual, *self.market)}

        def quoted(source: SnapshotSource) -> tuple[SnapshotSource, ...]:
            if source.source != "document":
                return (source,)
            try:
                observation = observations.get(UUID(source.origin))
            except ValueError:
                return (source,)
            if observation is None:
                return (source,)
            cells = () if observation.figure is None else observation.figure.cells
            if len(cells) > 1:
                where = "p." if observation.media_type == "application/pdf" else "passage"
                return tuple(
                    replace(
                        source,
                        source_path=f"{observation.filename} {where} {cell.position}",
                        value=source.value
                        if is_text(observation.concept)
                        else _cell_value(cell, observation.concept),
                        document_id=observation.document_id,
                        position=cell.position,
                        quote=cell.line,
                    )
                    for cell in cells
                )
            return (
                replace(
                    source,
                    document_id=observation.document_id,
                    position=observation.position,
                    quote=observation.quote,
                ),
            )

        def with_sources(value: SnapshotValue) -> SnapshotValue:
            groups = tuple(quoted(s) for s in value.sources)
            result = replace(value, sources=tuple(s for group in groups for s in group))
            # Alleen de eerste bron telt (D2). Een tweede, samengestelde bevestiging
            # verandert de soort van een rechtstreeks overgenomen filingwaarde niet.
            if (
                groups
                and len(groups[0]) > 1
                and not is_text(value.concept)
                and value.origin == "bevestigd"
            ):
                return replace(
                    result, origin="afgeleid", formula=" + ".join(str(s.value) for s in groups[0])
                )
            return result

        return tuple(with_sources(value) for value in values)

    def _with_availability(self, values: tuple[SnapshotValue, ...]) -> tuple[SnapshotValue, ...]:
        """Elke ESEF-, SEC- en documentbron krijgt haar bewezen dag van openbaarmaking: de
        lokale registratiedag van het ESEF-rapport, de indieningsdag van de 10-K, of bij een
        document `DocumentOrigin.published_on`, anders zijn lokale toevoegdatum (spec 34).
        EODHD blijft zonder. Alleen lokaal."""
        esef = {
            r.report.source_id: r.report.registered_at.astimezone(LOKALE_ZONE).date()
            for r in (() if self.fiscal.esef is None else self.fiscal.esef.imports)
        }
        documents = {
            document_id: published or added.astimezone(LOKALE_ZONE).date()
            for document_id, (added, published) in self.document_dates.items()
        }

        def day(source: SnapshotSource) -> date | None:
            if source.source == "esef":
                return esef.get(source.origin)
            if source.source == "document":
                sleutel = _document_key(source)
                return None if sleutel is None else documents.get(sleutel)
            return source.available_on

        return tuple(
            replace(v, sources=tuple(replace(s, available_on=day(s)) for s in v.sources))
            for v in values
        )

    def _snapshot_market(
        self,
        reference_date: date,
        now: datetime,
        occupied: set[str],
        split_record: ImportRecord | None,
        splits: tuple[CapitalAction, ...],
    ) -> tuple[tuple[SnapshotValue, ...], tuple[Ruling, ...]]:
        """Vul alleen vrije combinaties op de peildatum aan uit lokale EODHD-leveringen."""
        values: list[SnapshotValue] = []
        missing: list[Ruling] = []
        if "slotkoers" not in occupied:
            # Elke geslaagde koersimport telt, niet alleen de nieuwste: haar venster van vijf
            # jaar kan een historische peildatum al voorbij zijn.
            found = select_close(self.closes, reference_date)
            close = None if found is None else found[1].close
            if found is not None and close is not None:
                delivery_id, price, version = found
                values.append(
                    SnapshotValue(
                        "slotkoers",
                        None,
                        reference_date,
                        close,
                        "bedrag_per_aandeel",
                        price.currency,
                        "bevestigd",
                        (
                            SnapshotSource(
                                "eodhd",
                                str(delivery_id),
                                f"{price.trade_date}.close",
                                close,
                                price.trade_date,
                                price_version=version,
                                split_revision=(
                                    split_record.delivery_id,
                                    split_record.normalization_version or NORMALIZATION_VERSION,
                                )
                                if split_record and split_record.delivery_id
                                else None,
                            ),
                        ),
                        document_confirmed=False,
                    )
                )
            else:
                missing.append(
                    Ruling(
                        "slotkoers",
                        reference_date,
                        "ontbrekend",
                        "Geen slotkoers op of binnen 7 dagen vóór de peildatum; importeer koersen.",
                    )
                )
        if "aandelen_uitstaand" not in occupied:
            stand, problem, blocked = (
                (
                    None,
                    f"Geen kwartaalstand op of binnen {SHARES_MARGIN_DAYS} dagen vóór de "
                    "peildatum; importeer fundamentals.",
                    False,
                )
                if self.shares is None
                else snapshot_shares(self.shares, reference_date, now, split_record, splits)
            )
            if stand is not None:
                delivery_id, row = stand
                values.append(
                    SnapshotValue(
                        "aandelen_uitstaand",
                        None,
                        reference_date,
                        row.value,
                        "aantal",
                        None,
                        "bevestigd",
                        (
                            SnapshotSource(
                                "eodhd",
                                str(delivery_id),
                                row.source_path,
                                row.value,
                                row.provider_key,
                            ),
                        ),
                        document_confirmed=False,
                    )
                )
            else:
                missing.append(
                    Ruling(
                        "aandelen_uitstaand",
                        reference_date,
                        "ontbrekend",
                        problem,
                        "splitsing" if blocked else None,
                    )
                )
        return tuple(values), tuple(missing)


def snapshot_shares(
    standen: tuple[tuple[UUID, FinancialObservation], ...],
    reference_date: date,
    now: datetime,
    record: ImportRecord | None,
    splits: tuple[CapitalAction, ...],
) -> tuple[tuple[UUID, FinancialObservation] | None, str, bool]:
    """De nieuwste bruikbare EODHD-kwartaalstand op of vóór de peildatum, binnen de ouderdom van
    `shares_max_age` en zonder splitsing tussen standdatum en peildatum; anders None en
    de reden en of een splitsing de stand blokkeerde.
    De leeftijd telt vanaf de kwartaaldatum die EODHD bij de stand noemt; elke
    geslaagde fundamentalsimport telt, ook als een nieuwere de stand weglaat. Zonder
    splitsingenimport die op of na de peildatum is opgehaald of nog actueel is, geldt
    120 dagen. Alleen lokaal."""

    known = record is not None and (
        record.fetched_at.astimezone(LOKALE_ZONE).date() >= reference_date
        or now < record.fetched_at + MAX_AGE["splits"]
    )
    max_age = (
        shares_max_age(tuple(row.provider_key for _, row in standen))
        if known
        else SHARES_MARGIN_DAYS
    )
    step = "importeer fundamentals." if known else "importeer fundamentals; importeer splitsingen."
    problem = None
    for delivery, row in standen:
        split = blocking_split(row.provider_key, reference_date, splits)
        if split is not None:
            ratio = "/".join(
                "?" if part is None else f"{part.normalize():f}"
                for part in (split.numerator, split.denominator)
            )
            return (
                None,
                problem
                or (
                    f"De kwartaalstand van {row.provider_key} ligt vóór de splitsing "
                    f"{ratio} van {split.ex_date}; de volgende EODHD-stand is nodig. {step}"
                ),
                problem is None,
            )
        if (reference_date - row.provider_key).days > max_age:
            break
        reason = _opening_value_problem(row, reference_date, None)
        if reason is None:
            return (delivery, row), "", False
        problem = problem or reason
    return (
        None,
        problem or (f"Geen kwartaalstand op of binnen {max_age} dagen vóór de peildatum; {step}"),
        False,
    )


def quarter_values(
    delivery_id: UUID | None, extract: DeliveryExtract, reference_date: date
) -> tuple[tuple[SourceValue, ...], dict[date, str]]:
    quarters = extract.sec_quarters
    notices: dict[date, str] = {}
    facts = sec_quarter_financials(quarters, reference_date, debt_notices=notices)
    return tuple(SourceValue("sec", str(delivery_id), fact) for fact in facts), notices


@dataclass(frozen=True, slots=True)
class DocumentContext:
    years: tuple[FiscalPeriod, ...]
    searched: tuple[ReportPeriod, ...]
    manual: Sequence[ManualObservation]
    read: frozenset[str]

    def observations(
        self,
        company_id: UUID,
        document: Document,
        request: FigureRequest,
        reading: FigureReading,
        now: datetime,
    ) -> tuple[list[ManualObservation], list[FigureRejection]]:
        """De geaccepteerde voorstellen als waarnemingen (per begrip en periode hooguit één),
        en de afgewezen met reden, na de afwijzingen van het samenvoegen van de delen.

        Een som telt als elke cel `check_figure` doorstaat. Per begrip en periode telt de
        preciezste waarde als elke andere binnen haar eigen afrondingsafstand ervan ligt
        (`most_precise`; bij een som opgeteld over de cellen); anders wijzen ze elkaar af."""
        wanted = {(q.concept, q.period): q for q in request.questions}
        calendar = {p.label: p for p in self._reading_calendar(now.date())}
        # Een begrip buiten de leesbehoefte krijgt geen waarde en geen afwijzing: het is
        # nooit gevraagd, ook niet als het model het toch levert. Een mislukt deel heeft geen
        # begrip (`merge_readings`) en blijft zichtbaar.
        rejections = [r for r in reading.rejections if not r.concept or r.concept in self.read]
        found: dict[tuple[str, str], list[tuple[FigureProposal, ManualObservation, Decimal]]] = {}

        def reject(proposal: FigureProposal, reason: str) -> None:
            rejections.append(
                FigureRejection(
                    proposal.concept[:100],
                    proposal.period[:100],
                    proposal.position,
                    reason[:FIGURE_REASON_MAX_LENGTH],
                )
            )

        for proposal in reading.proposals:
            if proposal.concept not in self.read:
                continue
            question = wanted.get((proposal.concept, proposal.period))
            period = calendar.get(proposal.period)
            if question is None:
                reject(proposal, "begrip of periode is niet gevraagd")
                continue
            mismatch = _period_mismatch(question, period, proposal)
            if mismatch is not None or period is None:
                reject(proposal, mismatch or "de periode staat niet meer zo in ESEF")
                continue
            concept = CONCEPTS[proposal.concept]
            html = document.media_type == "text/html"
            checked = check_cells(proposal, request.pages, concept, html=html)
            if isinstance(checked, str):
                reject(proposal, checked)
                continue
            currency = proposal.currency if concept.unit == "bedrag" else None
            reason = f"Automatisch uit document (figure-run {request.run_id})"
            if len(checked) > 1:
                reason += _SUM + " + ".join(
                    f"p. {cell.position} {cell.label} {cell.shown}" for cell, _ in checked
                )
            try:
                value = check_observation(
                    ObservationInput(
                        proposal.concept,
                        proposal.period,
                        str(sum((figure.value for _, figure in checked), Decimal(0))),
                        currency,
                        document.id,
                        proposal.position,
                        reason,
                    )
                )
            except InvalidObservationError as error:
                reject(proposal, str(error))
                continue
            observation = ManualObservation(
                id=uuid4(),
                company_id=company_id,
                concept=value.concept,
                period_kind=period.kind,
                period_label=period.label,
                period_start=None if is_stock(value.concept) else period.start,
                period_end=period.end,
                value=value.value,
                unit=value.unit,
                currency=value.currency,
                document_id=document.id,
                document_security_id=document.security_id,
                filename=document.filename,
                media_type=document.media_type,
                position=proposal.position,
                reason=value.reason,
                recorded_at=now,
                figure=FigureEvidence(
                    request.run_id,
                    checked[0][1].line,
                    proposal.column,
                    proposal.shown,
                    proposal.scale,
                    ()
                    if len(checked) == 1
                    else tuple(
                        FigureEvidenceCell(c.position, f.line, c.column, c.shown, c.scale)
                        for c, f in checked
                    ),
                ),
            )
            found.setdefault((proposal.concept, proposal.period), []).append(
                (proposal, observation, sum((f.rounding for _, f in checked), Decimal(0)))
            )
        accepted: list[ManualObservation] = []
        for candidates in found.values():
            best = most_precise([(o.value, rounding) for _, o, rounding in candidates])
            if best is None or len({o.currency for _, o, _ in candidates}) > 1:
                for proposal, _, _ in candidates:
                    reject(proposal, "meer dan één waarde voor dit begrip en deze periode")
                continue
            accepted.append(candidates[best][1])
        texts, refused = self._text_values(
            company_id, document, request, reading, now, (*calendar.values(),), accepted
        )
        return accepted + texts, rejections + refused

    def _text_values(  # noqa: PLR0913, PLR0917 — de invoer blijft expliciet
        self,
        company_id: UUID,
        document: Document,
        request: FigureRequest,
        reading: FigureReading,
        now: datetime,
        calendar: tuple[FiscalPeriod, ...],
        numbers: Sequence[ManualObservation],
    ) -> tuple[list[ManualObservation], list[FigureRejection]]:
        """De citaten als waarnemingen (documentketen 4a): per gevraagd tekstbegrip één
        waarneming met elk geldig citaat als cel; een citaat dat niet letterlijk in zijn pagina
        of passage staat (`check_quote`), een niet gevraagd begrip en `hoofdrisicos` buiten het
        jaarverslag worden afgewezen. De waarde is het aantal citaten; de periode is de
        verslagperiode van het document (`_report_period`)."""
        asked = {concept for concept, _ in request.texts}
        rejections: list[FigureRejection] = []
        found: dict[str, dict[tuple[int, str], None]] = {}

        def reject(quote: FigureQuote, reason: str) -> None:
            rejections.append(
                FigureRejection(
                    quote.concept[:100], "", quote.position, reason[:FIGURE_REASON_MAX_LENGTH]
                )
            )

        for quote in reading.quotes:
            if quote.concept not in self.read:
                continue
            if quote.concept in ANNUAL_REPORT_ONLY and document.source_type != "jaarverslag":
                reject(quote, "dit begrip komt alleen uit het jaarverslag")
                continue
            if quote.concept not in asked:
                reject(quote, "begrip is niet gevraagd")
                continue
            if not request.first <= quote.position < request.first + len(request.pages):
                reject(quote, f"positie {quote.position} bestaat niet in het document")
                continue
            problem = check_quote(quote.text, request.pages[quote.position - request.first])
            if problem is not None:
                reject(quote, problem)
                continue
            found.setdefault(quote.concept, {})[quote.position, squash(quote.text)] = None
        if not found:
            return [], rejections
        period = self._report_period(document, calendar, numbers, request.pages)
        if period is None:
            for concept in found:
                rejections.append(
                    FigureRejection(
                        concept, "", None, "de verslagperiode van het document is onbekend"
                    )
                )
            return [], rejections
        observations = []
        for concept, quoted in found.items():
            cells = tuple(
                FigureEvidenceCell(position, text, "", "", 1) for position, text in quoted
            )
            first = cells[0]
            observations.append(
                ManualObservation(
                    id=uuid4(),
                    company_id=company_id,
                    concept=concept,
                    period_kind=period.kind,
                    period_label=period.label,
                    period_start=None,
                    period_end=period.end,
                    value=Decimal(len(cells)),
                    unit="tekst",
                    currency=None,
                    document_id=document.id,
                    document_security_id=document.security_id,
                    filename=document.filename,
                    media_type=document.media_type,
                    position=first.position,
                    reason=f"Automatisch uit document (figure-run {request.run_id})",
                    recorded_at=now,
                    figure=FigureEvidence(
                        request.run_id, first.line, "", "", 1, () if len(cells) == 1 else cells
                    ),
                )
            )
        return observations, rejections

    def _reading_calendar(self, day: date) -> tuple[FiscalPeriod, ...]:
        """De boekjaren plus elk kwartaal en elke YTD tot een kwartaal tot `day`: een gevraagd
        kwartaal (kwartaalopening) staat niet in de kalender van boekjaren."""
        years = self.years
        labels = {p.label for p in years}
        periods = periods_until(years, day)
        # Elke YTD tot een kwartaal: de stromen waarmee het kwartaalbericht de TTM geeft.
        ytd = (
            s for p in periods if p.kind == "kwartaal" for s in year_to_date(periods, p.end) or ()
        )
        quarters = tuple(
            dict.fromkeys(
                FiscalPeriod(p.kind, p.label, p.start, p.end, "document")
                for p in (*periods, *ytd)
                if p.kind == "kwartaal" and p.label not in labels
            )
        )
        return (*years, *quarters)

    def _report_period(
        self,
        document: Document,
        calendar: tuple[FiscalPeriod, ...],
        numbers: Sequence[ManualObservation],
        pages: Sequence[str],
    ) -> FiscalPeriod | None:
        """De verslagperiode van een jaarverslag (boekjaar) of kwartaalbericht (kwartaal): de
        laatste periode van die soort waarvoor een zoekrun het document vond of waarvan het een
        cijfer draagt (actief, of uit deze run); anders de laatste periode van die soort die
        eindigt binnen `EODHD_KEY_DAYS` van een datum in de tekst van het document zelf, op of
        vóór de dag dat het werd toegevoegd. None zonder zo'n periode: de toevoegdatum zegt
        niet over welke periode een document gaat."""
        kind = "boekjaar" if document.source_type == "jaarverslag" else "kwartaal"
        periods = [p for p in calendar if p.kind == kind]
        searched = self.searched
        carried = [
            o for o in self.manual if o.document_id == document.id and o.withdrawn_at is None
        ]
        ends = {p.end for p in searched if p.kind == kind} | {
            o.period_end for o in (*carried, *numbers) if not is_text(o.concept)
        }
        known = [p for p in periods if p.end in ends]
        if not known:
            added = document.added_at.date()
            printed = {d for page in pages for d in column_dates(page) if d <= added}
            known = [
                p for p in periods if any(abs((p.end - d).days) <= EODHD_KEY_DAYS for d in printed)
            ]
        return max(known, key=lambda p: p.end, default=None)


def quote_currency(listings: SourceListings, calculation: CalculationCurrency) -> SnapshotCurrency:
    listing_currency, target = listings.currency, calculation.currency
    found = SnapshotCurrency(calculation, listing_currency, listings.quote_unit)
    if listings.eodhd is None or None in (listing_currency, target):
        return found
    if listing_currency == target:
        return found
    pair = f"{listing_currency}{target}"
    return replace(found, pair=pair)


def exchange_rates(
    listings: SourceListings,
    calculation: CalculationCurrency,
    reference_date: date,
    candidates: Callable[[UUID, str], Iterable[DeliveryRevision]],
    facts: Callable[[UUID, int], NormalizedFacts],
) -> SnapshotCurrency:
    """Kies één reeks vóór het lezen van de koersen, ook als een handelsdag ontbreekt."""
    currency = quote_currency(listings, calculation)
    if currency.pair is None or listings.eodhd is None:
        return currency
    revisions = candidates(listings.eodhd, fx_code(currency.pair))
    latest = max(revisions, key=_revision_time, default=None)
    if latest is None:
        return currency
    prices = facts(latest.delivery_id, latest.normalization_version).prices
    rates = tuple(
        ExchangeRate(price.trade_date, price.close)
        for price in prices
        if price.close is not None and price.trade_date <= reference_date
    )
    return replace(currency, delivery_id=latest.delivery_id, rates=rates)


__all__ = [
    "ANNUAL_REPORT_ONLY",
    "CATALOG_VERSION",
    "CONCEPTS",
    "EODHD_KEY_DAYS",
    "FIGURE_READ_VERSION",
    "MARKET_CONCEPTS",
    "MARKET_KEYS",
    "NO_FIGURE_SOURCE",
    "OPENING_CONCEPTS",
    "PRICE_YEARS",
    "Q4_MARGE",
    "REPORT_YEARS",
    "REREAD_REASON",
    "TTM_CONCEPTS",
    "UNKNOWN_CURRENCY",
    "CheckedValue",
    "DocumentContext",
    "DocumentReader",
    "FigureReader",
    "FiscalInputs",
    "FiscalSources",
    "SelectionBasis",
    "SelectionDocuments",
    "SelectionInputs",
    "SplitHistory",
    "actualiteit",
    "blocking_split",
    "check_cells",
    "check_observation",
    "check_quote",
    "close_anchor",
    "close_extremes",
    "close_start",
    "column_dates",
    "concepts",
    "coverage",
    "delivery_extract",
    "derive_fiscal_years",
    "disputed_value",
    "dividend_years",
    "document_filename",
    "document_media_type",
    "document_periods",
    "document_source",
    "due_in_window",
    "empty_count",
    "exchange_rates",
    "extraction_status",
    "figure_key",
    "filing_end_dates",
    "financial_revision",
    "find_quote",
    "fiscal_observations",
    "in_report",
    "in_report_window",
    "is_market_concept",
    "is_stock",
    "is_text",
    "latest_dividend",
    "latest_reports",
    "market_context",
    "market_observation_scope",
    "market_observations",
    "market_rows",
    "market_source_value",
    "market_values",
    "market_warnings",
    "missing_split_warning",
    "most_precise",
    "normalize",
    "open_periods",
    "open_requirements",
    "opening_values",
    "outdated_figure_documents",
    "outdated_html_documents",
    "overview",
    "passage_term",
    "payload_json",
    "periods_until",
    "prepare_document",
    "prepare_web_document",
    "price_summary",
    "quarter_shares",
    "quarter_values",
    "question_definition",
    "quote_currency",
    "ran_at_text",
    "read_in_parts",
    "redelivered",
    "report_attempts_in_years",
    "report_periods",
    "report_refusal",
    "report_window",
    "report_year",
    "row_waits",
    "same_figure",
    "sec_delivery",
    "sec_extract",
    "sec_financials",
    "select_close",
    "select_esef",
    "select_quarter_shares",
    "select_reports",
    "selected_reports",
    "shares_max_age",
    "skipped_in",
    "skipped_urls",
    "snapshot_boekjaren",
    "snapshot_confirmations",
    "snapshot_shares",
    "snapshot_values",
    "squash",
    "successful_reports",
    "supports_dated_market_line",
    "supports_market_number",
    "text_passages",
    "text_run",
    "web_filename",
    "year_end_closes",
    "year_to_date",
]
