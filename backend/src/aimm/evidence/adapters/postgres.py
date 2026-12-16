"""PostgreSQL-opslag voor Evidence (schema `evidence`, zie migraties 0005 tot en met 0016).

Alles is alleen toevoegen: imports, ruwe leveringen en feiten worden nooit gewijzigd of
verwijderd (aimm_app heeft daar ook geen rechten voor). Uitzonderingen: het brontype van
een document met zijn omschrijving, de afgeleide tekst (extractie en passages), die een
nieuwe extractie vervangt, en het verwijderen van een document met zijn tekst en herkomst
zonder verwijzende waarneming, en de status van een figure-run (migratie 0020). Intrekken
(van een waarneming of document) is een nieuwe rij. De actuele dataset is de
levering van de laatste geslaagde import. Een snapshot staat als JSON met een vingerafdruk
van zijn inhoud. De adapter commit nooit.

Een import van een rapportage staat in dezelfde tabel `evidence.imports`, met de
rapportageverwijzing in `parameters` en het bereik van de selectie in `period_from` en
`period_to`.
"""

import hashlib
import json
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import asdict, replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any, Literal, TypeIs, get_args
from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import Row, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.sql.expression import bindparam

from aimm import text_search
from aimm.evidence.contracts import (
    FX_DATASET,
    PRIMARY_LISTING_OF,
    AiTurn,
    AiUsage,
    AnalysisContext,
    CalculationCurrency,
    CapitalAction,
    CapitalActionKind,
    CheckOutcome,
    Citation,
    ClosingPrice,
    CombinationResult,
    CompletenessResult,
    CompletenessStatus,
    ConceptSummary,
    Dataset,
    DeliveryExtract,
    DeliveryRevision,
    DisputableSource,
    DisputedValue,
    Document,
    DocumentBlocker,
    DocumentExtraction,
    DocumentMediaType,
    DocumentOrigin,
    DocumentPassage,
    DocumentSourceType,
    DocumentUse,
    ExchangeRate,
    ExtractionStatus,
    FigureEvidence,
    FigureEvidenceCell,
    FigureProvider,
    FigureRejection,
    FigureRun,
    FigureRunStatus,
    FilingCheck,
    FinancialObservation,
    FinancialPeriodKind,
    FiscalPeriod,
    FragmentPart,
    GapCause,
    ImportOutcome,
    ImportPoging,
    ImportRecord,
    ImportTarget,
    InvalidSnapshotError,
    ManualObservation,
    NormalizedFacts,
    PassageHit,
    PassageSearch,
    PendingDelivery,
    PeriodKind,
    PriceFactors,
    PriceObservation,
    ReportCandidateOutcome,
    ReportCandidateResult,
    ReportDataset,
    ReportImport,
    ReportingPeriod,
    ReportPeriod,
    ReportReference,
    ReportSearch,
    ReportSearchStatus,
    SecFact,
    SecFilings,
    Selection,
    SelectionMeaning,
    Snapshot,
    SnapshotCurrency,
    SnapshotInUseError,
    SnapshotMade,
    SnapshotObligation,
    SnapshotOrigin,
    SnapshotPassage,
    SnapshotSource,
    SnapshotValue,
    SourceKind,
    SourceRule,
    StoredDataset,
    ValueUse,
)

_IMPORT_COLUMNS = (
    "i.id, i.provider, i.listing_id, i.provider_code, i.dataset, i.endpoint, "
    "i.endpoint_version, i.parameters, i.period_from, i.period_to, i.fetched_at, "
    "i.http_status, i.request_count, i.outcome, i.error, i.delivery_id, d.content_hash, "
    "i.fact_count, i.normalization_version"
)
# Herhaalde imports van dezelfde feiten zijn één kandidaat, met de laatste ophaaltijd.
_REVISION_IMPORTS = (
    "WITH revisions AS ("
    "SELECT DISTINCT ON (delivery_id, normalization_version) * FROM evidence.imports "
    "WHERE listing_id = :listing_id AND dataset = :dataset "
    "AND outcome IN ('published', 'unchanged') "
    "ORDER BY delivery_id, normalization_version, fetched_at DESC, recorded_at DESC) "
)
# Eerste sleutel van de advisory lock op het starten van zoekruns per effect (ASCII "AIMR");
# de tweede komt uit het effect-ID.
_REPORT_SEARCH_LOCK_SPACE = 0x41494D52
_REPORT_SEARCH_COLUMNS = (
    "id, security_id, status, started_at, provider, periods, finished_at, reason, "
    "cli_version, model, candidates"
)


def _is_dataset(value: object) -> TypeIs[StoredDataset]:
    return value in (*get_args(Dataset), FX_DATASET, "sec")


def _is_report_dataset(value: object) -> TypeIs[ReportDataset]:
    return value in get_args(ReportDataset)


def _is_outcome(value: object) -> TypeIs[ImportOutcome]:
    return value in get_args(ImportOutcome)


def _is_kind(value: object) -> TypeIs[CapitalActionKind]:
    return value in get_args(CapitalActionKind)


def _is_financial_kind(value: object) -> TypeIs[FinancialPeriodKind]:
    return value in get_args(FinancialPeriodKind)


def _is_financial_unit(value: object) -> TypeIs[Literal["bedrag", "aantal"]]:
    return value in ("bedrag", "aantal")


def _is_media_type(value: object) -> TypeIs[DocumentMediaType]:
    return value in get_args(DocumentMediaType)


def _is_source_type(value: object) -> TypeIs[DocumentSourceType]:
    return value in get_args(DocumentSourceType)


def _is_extraction_status(value: object) -> TypeIs[ExtractionStatus]:
    return value in get_args(ExtractionStatus)


_EXTRACTION_COLUMNS = (
    "x.document_id, x.run_id, x.status, x.extractor, x.extractor_version, x.item_count, "
    "x.empty_count, x.reason, x.started_at, x.finished_at, x.text_run_id"
)
# Er staat tekst van een geslaagde ronde: niet alle pagina's of passages zijn leeg (0047).
_HAS_TEXT = "(x.text_run_id IS NOT NULL AND x.item_count > x.empty_count)"
# De herkomst per URL als JSON-lijst, oudste eerst.
_ORIGINS = (
    "(SELECT coalesce(json_agg(json_build_object('requested_url', o.requested_url, "
    "'final_url', o.final_url, 'fetched_at', o.fetched_at, 'title', o.title, "
    "'published_on', o.published_on) ORDER BY o.fetched_at, o.requested_url), '[]'::json) "
    "FROM evidence.document_origins o WHERE o.document_id = d.id)"
)
# De laatst gestarte figure-run als JSON (documentcijfers), of NULL.
_FIGURE_RUN_JSON = (
    "json_build_object('id', f.id, 'document_id', f.document_id, 'status', f.status, "
    "'provider', f.provider, 'started_at', f.started_at, 'finished_at', f.finished_at, "
    "'reason', f.reason, "
    "'cli_version', f.cli_version, 'model', f.model, 'accepted', f.accepted, "
    "'rejected', f.rejected, 'rejections', f.rejections, 'items', f.items, "
    "'text_run_id', f.text_run_id, 'redelivered_observation_ids', ARRAY(SELECT r.observation_id "
    "FROM evidence.figure_redeliveries r WHERE r.run_id = f.id ORDER BY r.observation_id))"
)
_LATEST_FIGURE_RUN = (
    f"(SELECT {_FIGURE_RUN_JSON} FROM evidence.figure_runs f WHERE f.document_id = d.id "  # noqa: S608 — vaste tekst
    "ORDER BY f.started_at DESC, f.id DESC LIMIT 1)"
)
# Een document met zijn laatste extractie (of zonder, als het nooit is uitgelezen), zijn
# intrekmoment (leeg bij een actief document), charset, herkomst en laatste figure-run.
_CITATION_COLUMNS = "id, document_id, position, extraction_run, location, text, cited_at"
_DOCUMENT_COLUMNS = (
    "d.id, d.security_id, d.filename, d.media_type, d.size_bytes, d.sha256, d.added_at, "
    f"d.source_type, d.source_description, {_EXTRACTION_COLUMNS}, w.withdrawn_at, "
    f"d.charset, {_ORIGINS} AS origins, {_LATEST_FIGURE_RUN} AS figures, d.validity_currency"
)
_DOCUMENTS = (
    "evidence.documents d LEFT JOIN evidence.document_extractions x ON x.document_id = d.id "
    "LEFT JOIN evidence.document_withdrawals w ON w.document_id = d.id"
)


def _to_extraction(values: tuple[Any, ...]) -> DocumentExtraction | None:
    (
        document_id,
        run_id,
        status,
        extractor,
        extractor_version,
        item_count,
        empty_count,
        reason,
        started_at,
        finished_at,
        text_run_id,
    ) = values
    if document_id is None:
        return None
    if not _is_extraction_status(status):
        raise ValueError(f"Onbekende status in evidence.document_extractions {document_id}")
    return DocumentExtraction(
        document_id=document_id,
        run_id=run_id,
        status=status,
        extractor=extractor,
        extractor_version=extractor_version,
        item_count=item_count,
        empty_count=empty_count,
        reason=reason,
        started_at=started_at,
        finished_at=finished_at,
        text_run_id=text_run_id,
        has_text=text_run_id is not None
        and item_count is not None
        and (empty_count or 0) < item_count,
    )


def _to_origin(value: Mapping[str, Any]) -> DocumentOrigin:
    published = value["published_on"]
    return DocumentOrigin(
        requested_url=value["requested_url"],
        final_url=value["final_url"],
        fetched_at=datetime.fromisoformat(value["fetched_at"]).astimezone(UTC),
        title=value["title"],
        published_on=None if published is None else date.fromisoformat(published),
    )


# Zoeken in passages (F2.8 zoeken): `search_vector` (migratie 0016) met de querybouw en het
# fragment van `aimm.text_search`.
_HEADLINE_TEXT = text_search.headline_text("p.text")


def _to_document(row: Row[*tuple[Any, ...]]) -> Document:
    (
        document_id,
        security_id,
        filename,
        media_type,
        size_bytes,
        sha256,
        added_at,
        source_type,
        source_description,
    ) = row[:9]
    if not _is_media_type(media_type):
        raise ValueError(f"Onbekend mediatype in evidence.documents {document_id}")
    if not _is_source_type(source_type):
        raise ValueError(f"Onbekend brontype in evidence.documents {document_id}")
    return Document(
        id=document_id,
        security_id=security_id,
        filename=filename,
        media_type=media_type,
        size_bytes=size_bytes,
        sha256=sha256,
        added_at=added_at,
        source_type=source_type,
        source_description=source_description,
        extraction=_to_extraction(tuple(row[9:20])),
        withdrawn_at=row[20],
        charset=row[21],
        origins=tuple(_to_origin(origin) for origin in row[22]),
        figures=None if row[23] is None else _to_figure_run(row[23]),
        validity_currency=row.validity_currency,
    )


def _is_figure_status(value: object) -> TypeIs[FigureRunStatus]:
    return value in get_args(FigureRunStatus)


def _is_figure_provider(value: object) -> TypeIs[FigureProvider]:
    return value in get_args(FigureProvider)


def _timestamp(value: str | None) -> datetime | None:
    return None if value is None else datetime.fromisoformat(value).astimezone(UTC)


def _to_figure_run(value: Mapping[str, Any]) -> FigureRun:
    status = value["status"]
    if not _is_figure_status(status):
        raise ValueError(f"Onbekende status in evidence.figure_runs {value['id']}")
    started = _timestamp(value["started_at"])
    if started is None:
        raise ValueError(f"Geen start in evidence.figure_runs {value['id']}")
    provider = value["provider"]
    if not _is_figure_provider(provider):
        raise ValueError(f"Onbekende provider in evidence.figure_runs {value['id']}")
    return FigureRun(
        id=UUID(value["id"]),
        document_id=UUID(value["document_id"]),
        status=status,
        started_at=started,
        provider=provider,
        finished_at=_timestamp(value["finished_at"]),
        reason=value["reason"],
        cli_version=value["cli_version"],
        model=value["model"],
        accepted=value["accepted"],
        rejected=value["rejected"],
        rejections=tuple(
            FigureRejection(r["concept"], r["period"], r["position"], r["reason"])
            for r in value["rejections"]
        ),
        items=tuple(value["items"]),
        redelivered_observation_ids=tuple(UUID(i) for i in value["redelivered_observation_ids"]),
        text_run_id=None if value["text_run_id"] is None else UUID(value["text_run_id"]),
    )


def _is_report_status(value: object) -> TypeIs[ReportSearchStatus]:
    return value in get_args(ReportSearchStatus)


def _is_candidate_outcome(value: object) -> TypeIs[ReportCandidateOutcome]:
    return value in get_args(ReportCandidateOutcome)


def _to_report_period(value: Mapping[str, Any]) -> ReportPeriod:
    kind = value["kind"]
    if not _is_financial_kind(kind):
        raise ValueError(f"Onbekende periodesoort in evidence.report_searches: {kind}")
    return ReportPeriod(
        kind, value["label"], date.fromisoformat(value["start"]), date.fromisoformat(value["end"])
    )


def _to_candidate(value: Mapping[str, Any]) -> ReportCandidateResult:
    outcome = value["outcome"]
    if not _is_candidate_outcome(outcome):
        raise ValueError(f"Onbekende uitkomst in evidence.report_searches: {outcome}")
    document = value.get("document_id")
    return ReportCandidateResult(
        value["url"],
        value["period"],
        outcome,
        value.get("reason"),
        None if document is None else UUID(document),
        value.get("source"),
    )


def _to_report_search(row: Row[*tuple[Any, ...]]) -> ReportSearch:
    (
        search_id,
        security_id,
        status,
        started_at,
        provider,
        periods,
        finished_at,
        reason,
        cli_version,
        model,
        candidates,
    ) = row
    if not _is_report_status(status):
        raise ValueError(f"Onbekende status in evidence.report_searches {search_id}")
    if not _is_figure_provider(provider):
        raise ValueError(f"Onbekende provider in evidence.report_searches {search_id}")
    return ReportSearch(
        id=search_id,
        security_id=security_id,
        status=status,
        started_at=started_at,
        provider=provider,
        periods=tuple(_to_report_period(p) for p in periods),
        finished_at=finished_at,
        reason=reason,
        cli_version=cli_version,
        model=model,
        candidates=tuple(_to_candidate(c) for c in candidates),
    )


def _report_search_params(search: ReportSearch) -> dict[str, Any]:
    return {
        "id": search.id,
        "security_id": search.security_id,
        "status": search.status,
        "started_at": search.started_at,
        "provider": search.provider,
        "periods": [
            {
                "kind": p.kind,
                "label": p.label,
                "start": p.start.isoformat(),
                "end": p.end.isoformat(),
            }
            for p in search.periods
        ],
        "finished_at": search.finished_at,
        "reason": search.reason,
        "cli_version": search.cli_version,
        "model": search.model,
        "candidates": [
            {
                "url": c.url,
                "period": c.period,
                "outcome": c.outcome,
                "reason": c.reason,
                "document_id": None if c.document_id is None else str(c.document_id),
                "source": c.source,
            }
            for c in search.candidates
        ],
    }


# De vindplaats is die van de laatste levering: de nieuwste herlevering met positie (0047)
# geeft positie, cellen en toelichting (met de celposities), anders die van de waarneming zelf;
# haar regel (0048) geldt ook, anders de oorspronkelijke. De bewaarde tekst (`quote`) is bij een
# automatische waarde die regel, bij een handmatige de tekst van haar citaat (documentketen 2b).
_OBSERVATION_COLUMNS = (
    "o.id, o.company_id, o.concept, o.period_kind, o.period_label, o.period_start, "
    "o.period_end, o.value, o.unit, o.currency, o.document_id, "
    "d.security_id AS document_security_id, d.filename, d.media_type, "
    "coalesce(r.position, o.position) AS position, coalesce(r.reason, o.reason) AS reason, "
    "o.recorded_at, o.disputed_source, o.disputed_origin, o.disputed_path, o.disputed_value, "
    "w.withdrawn_at, w.reason AS withdrawal_reason, o.figure_run_id, "
    "coalesce(r.line, o.figure_line) AS figure_line, "
    "o.figure_column, o.figure_shown, o.figure_scale, "
    "CASE WHEN r.position IS NULL THEN o.figure_cells ELSE r.cells END AS figure_cells, "
    "o.validity, o.citation_id, coalesce(r.line, o.figure_line, c.text) AS quote, o.before_2b"
)
_OBSERVATIONS = (
    "evidence.manual_observations o JOIN evidence.documents d ON d.id = o.document_id "
    "LEFT JOIN evidence.observation_withdrawals w ON w.observation_id = o.id "
    "LEFT JOIN evidence.citations c ON c.id = o.citation_id "
    "LEFT JOIN LATERAL (SELECT x.position, x.cells, x.reason, x.line "
    "FROM evidence.figure_redeliveries x "
    "JOIN evidence.figure_runs f ON f.id = x.run_id "
    "WHERE x.observation_id = o.id AND x.position IS NOT NULL "
    "ORDER BY f.started_at DESC, f.id DESC LIMIT 1) r ON true"
)


def _is_disputable(value: object) -> TypeIs[DisputableSource]:
    return value in get_args(DisputableSource)


def _cells_json(cells: tuple[FigureEvidenceCell, ...]) -> str | None:
    """De cellen van een som als JSON-tekst voor een CAST; zonder cellen SQL NULL, geen
    JSON-null."""
    if not cells:
        return None
    return json.dumps(
        [
            {
                "position": c.position,
                "line": c.line,
                "column": c.column,
                "shown": c.shown,
                "scale": c.scale,
            }
            for c in cells
        ]
    )


def _to_observation(row: Row[*tuple[Any, ...]]) -> ManualObservation:
    # De CHECK-constraints garanderen dit; een afwijking is een fout, geen stille cast.
    if not (
        _is_financial_kind(row.period_kind)
        and row.unit in ("bedrag", "aantal", "fractie", "verhouding", "tekst")
        and _is_media_type(row.media_type)
    ):
        raise ValueError(f"Onbekende soort of eenheid in evidence.manual_observations {row.id}")
    disputed: DisputedValue | None = None
    if row.disputed_source is not None:
        if not _is_disputable(row.disputed_source):
            raise ValueError(f"Onbekende betwiste bron in evidence.manual_observations {row.id}")
        disputed = DisputedValue(
            row.disputed_source, row.disputed_origin, row.disputed_path, row.disputed_value
        )
    return ManualObservation(
        id=row.id,
        company_id=row.company_id,
        concept=row.concept,
        period_kind=row.period_kind,
        period_label=row.period_label,
        period_start=row.period_start,
        period_end=row.period_end,
        value=row.value,
        unit=row.unit,
        currency=row.currency,
        document_id=row.document_id,
        document_security_id=row.document_security_id,
        filename=row.filename,
        media_type=row.media_type,
        position=row.position,
        reason=row.reason,
        recorded_at=row.recorded_at,
        disputed=disputed,
        withdrawn_at=row.withdrawn_at,
        withdrawal_reason=row.withdrawal_reason,
        validity=row.validity,
        citation_id=row.citation_id,
        quote=row.quote,
        before_2b=row.before_2b,
        figure=None
        if row.figure_run_id is None
        else FigureEvidence(
            row.figure_run_id,
            row.figure_line,
            row.figure_column,
            row.figure_shown,
            row.figure_scale,
            tuple(
                FigureEvidenceCell(c["position"], c["line"], c["column"], c["shown"], c["scale"])
                for c in row.figure_cells or ()
            ),
        ),
    )


_SNAPSHOT_COLUMNS = (
    "id, company_id, reference_date, catalog_version, recorded_at, "
    "snapshot_values::text AS snapshot_values, completeness::text AS completeness"
)


# --- Snapshot als JSON: getallen als tekst, zodat de decimale schrijfwijze behouden blijft ---

# De bronregel staat als extra sleutel in de volledigheids-JSON (esef-leidend-1).
_RULE_KEY = "source_rule"
# De valuta van het snapshot staat ook als extra sleutel (spec 11); een snapshot van daarvoor
# heeft haar niet.
_CURRENCY_KEY = "currency"


def _period_json(period: ReportingPeriod | None) -> dict[str, str] | None:
    if period is None:
        return None
    return {
        "kind": period.kind,
        "label": period.label,
        "start": period.start.isoformat(),
        "end": period.end.isoformat(),
    }


def _value_json(value: SnapshotValue) -> dict[str, object]:
    return {
        "concept": value.concept,
        **({"use": value.use} if value.use != "analyse" else {}),
        **({"exclusion": value.exclusion} if value.exclusion else {}),
        "period": _period_json(value.period),
        "on_date": None if value.on_date is None else value.on_date.isoformat(),
        "value": str(value.value),
        "unit": value.unit,
        "currency": value.currency,
        "origin": value.origin,
        "sources": [
            {
                "source": source.source,
                "origin": source.origin,
                "source_path": source.source_path,
                "value": str(source.value),
                **({"on_date": source.on_date.isoformat()} if source.on_date else {}),
                **(
                    {"available_on": source.available_on.isoformat()} if source.available_on else {}
                ),
                **(
                    {
                        "document_id": str(source.document_id),
                        "position": source.position,
                        "reason": source.reason,
                    }
                    if source.document_id
                    else {}
                ),
                **(
                    {"price_version": source.price_version}
                    if source.price_version is not None
                    else {}
                ),
                **(
                    {"split_revision": [str(source.split_revision[0]), source.split_revision[1]]}
                    if source.split_revision
                    else {}
                ),
                **(
                    {"lease_outside_cfo": source.lease_outside_cfo}
                    if source.lease_outside_cfo is not None
                    else {}
                ),
                **(
                    {"gross_buyback": str(source.gross_buyback)}
                    if source.gross_buyback is not None
                    else {}
                ),
                **({"quote": source.quote} if source.quote is not None else {}),
            }
            for source in value.sources
        ],
        "document_confirmed": value.document_confirmed,
        "choice_id": None if value.choice_id is None else str(value.choice_id),
        "choice_reason": value.choice_reason,
        **({"formula": value.formula} if value.formula else {}),
        **({"notice": value.notice} if value.notice is not None else {}),
    }


@contextmanager
def _document_source(error: type[ValueError]) -> Iterator[None]:
    """Een snapshot op een intussen verwijderde documentbron (trigger
    `document_source`, migratie 0032) wordt de domeinfout van de aanroeper."""
    try:
        yield
    except IntegrityError as failure:
        if _constraint(failure) == "document_source":
            raise error("De documentbron is intussen verwijderd") from None
        raise


def _constraint(error: IntegrityError) -> str | None:
    """De naam van de geschonden constraint of trigger, als PostgreSQL die meegeeft."""
    return getattr(getattr(error.orig, "diag", None), "constraint_name", None)


def _check_json(check: FilingCheck) -> dict[str, object]:
    return {
        "report_id": check.report_id,
        "start": check.start.isoformat(),
        "end": check.end.isoformat(),
        "currency": check.currency,
        "outcome": check.outcome,
        "reason": check.reason,
        "paths": list(check.paths),
        "difference": None if check.difference is None else str(check.difference),
        "tolerance": None if check.tolerance is None else str(check.tolerance),
    }


def _rule_json(rule: SourceRule) -> dict[str, object]:
    """De bronregel als extra sleutel in de volledigheids-JSON; een lezer van vóór
    esef-leidend-1 negeert die sleutel."""
    order = sorted(rule.checks, key=lambda c: (c.report_id, c.start, c.end, c.currency))
    return {"version": rule.version, "checks": [_check_json(check) for check in order]}


def _currency_json(currency: SnapshotCurrency) -> dict[str, object]:
    calculation = currency.calculation
    return {
        "calculation": calculation.currency,
        "year": calculation.year,
        "source": calculation.source,
        "listing": currency.listing_currency,
        "quote_unit": str(currency.quote_unit),
        "pair": currency.pair,
        "delivery_id": None if currency.delivery_id is None else str(currency.delivery_id),
        **(
            {"factors": _FACTORS.dump_python(currency.factors, mode="json")}
            if currency.factors
            else {}
        ),
        "rates": [[rate.on_date.isoformat(), str(rate.rate)] for rate in currency.rates],
    }


def _currency_from(value: Any) -> SnapshotCurrency | None:
    """Een snapshot van vóór spec 11 heeft geen valuta; het rekent in die van zijn slotkoers."""
    if value is None:
        return None
    return SnapshotCurrency(
        CalculationCurrency(value["calculation"], value["year"], value["source"]),
        value["listing"],
        Decimal(value["quote_unit"]),
        value["pair"],
        None if value["delivery_id"] is None else UUID(value["delivery_id"]),
        tuple(ExchangeRate(date.fromisoformat(day), Decimal(rate)) for day, rate in value["rates"]),
        _FACTORS.validate_python(value["factors"]) if "factors" in value else None,
    )


def _completeness_json(
    result: CompletenessResult, rule: SourceRule | None, currency: SnapshotCurrency | None
) -> dict[str, object]:
    extra: dict[str, object] = {} if rule is None else {_RULE_KEY: _rule_json(rule)}
    if currency is not None:
        extra[_CURRENCY_KEY] = _currency_json(currency)
    return extra | {
        "outcome": result.outcome,
        "latest_quarter": result.latest_quarter.isoformat() if result.latest_quarter else None,
        "combinations": [
            {
                "concept": c.concept,
                "obligation": c.obligation,
                "status": c.status,
                "period": _period_json(c.period),
                "on_date": None if c.on_date is None else c.on_date.isoformat(),
                "value": None if c.value is None else str(c.value),
                "reasons": list(c.reasons),
                **({"cause": c.cause} if c.cause else {}),
            }
            for c in result.combinations
        ],
        "concepts": [
            {
                "concept": c.concept,
                "obligation": c.obligation,
                "required": c.required,
                "available": c.available,
            }
            for c in result.concepts
        ],
    }


def _fingerprint(
    snapshot: Snapshot, values: list[dict[str, object]], completeness: dict[str, object]
) -> str:
    """SHA-256 van opgenomen waarden met herkomst, peildatum, catalogusversie, bronregel,
    controle-uitkomsten en volledigheidsuitkomst; volgorde en vastlegmoment tellen niet."""
    canonical_values = sorted(values, key=lambda v: json.dumps(v, sort_keys=True))
    content = {
        "reference_date": snapshot.reference_date.isoformat(),
        "catalog_version": snapshot.catalog_version,
        "values": canonical_values,
        "completeness": completeness,
    }
    canonical = json.dumps(content, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def _literal[T: str](value: object, allowed: tuple[T, ...], field: str) -> T:
    for item in allowed:
        if item == value:
            return item
    raise ValueError(f"Onbekende waarde {value!r} voor {field} in evidence.snapshots")


def _date_or_none(value: object) -> date | None:
    return None if value is None else date.fromisoformat(str(value))


def _period_from(value: Any) -> ReportingPeriod | None:
    if value is None:
        return None
    kind = _literal(value["kind"], get_args(PeriodKind), "period.kind")
    return ReportingPeriod(
        kind, value["label"], date.fromisoformat(value["start"]), date.fromisoformat(value["end"])
    )


def _snapshot_value_from(value: Any) -> SnapshotValue:
    unit: Literal["bedrag", "aantal", "bedrag_per_aandeel", "fractie", "verhouding", "tekst"] = (
        _literal(
            value["unit"],
            ("bedrag", "aantal", "bedrag_per_aandeel", "fractie", "verhouding", "tekst"),
            "unit",
        )
    )
    origin: SnapshotOrigin = _literal(value["origin"], get_args(SnapshotOrigin), "origin")
    return SnapshotValue(
        concept=value["concept"],
        use=_literal(value.get("use", "analyse"), get_args(ValueUse), "use"),
        exclusion=value.get("exclusion"),
        period=_period_from(value["period"]),
        on_date=_date_or_none(value["on_date"]),
        value=Decimal(value["value"]),
        unit=unit,
        currency=value["currency"],
        origin=origin,
        sources=tuple(
            SnapshotSource(
                _literal(source["source"], get_args(SourceKind), "source"),
                source["origin"],
                source["source_path"],
                Decimal(source["value"]),
                _date_or_none(source.get("on_date")),
                None if source.get("document_id") is None else UUID(source["document_id"]),
                source.get("position"),
                source.get("reason"),
                _date_or_none(source.get("available_on")),
                source.get("quote"),
                source.get("price_version"),
                (UUID(source["split_revision"][0]), source["split_revision"][1])
                if source.get("split_revision")
                else None,
                lease_outside_cfo=source.get("lease_outside_cfo"),
                gross_buyback=Decimal(source["gross_buyback"])
                if source.get("gross_buyback") is not None
                else None,
            )
            for source in value["sources"]
        ),
        document_confirmed=bool(value["document_confirmed"]),
        choice_id=None if value["choice_id"] is None else UUID(value["choice_id"]),
        choice_reason=value["choice_reason"],
        notice=value.get("notice"),
        formula=value.get("formula"),
    )


def _check_from(value: Any) -> FilingCheck:
    return FilingCheck(
        report_id=value["report_id"],
        start=date.fromisoformat(value["start"]),
        end=date.fromisoformat(value["end"]),
        currency=value["currency"],
        outcome=_literal(value["outcome"], get_args(CheckOutcome), "check.outcome"),
        reason=value["reason"],
        paths=tuple(value["paths"]),
        difference=None if value["difference"] is None else Decimal(value["difference"]),
        tolerance=None if value["tolerance"] is None else Decimal(value["tolerance"]),
    )


def _rule_from(value: Any) -> SourceRule | None:
    """Een snapshot van vóór esef-leidend-1 heeft geen bronregel; het blijft zoals het was."""
    if value is None:
        return None
    return SourceRule(value["version"], tuple(_check_from(c) for c in value["checks"]))


def _to_snapshot(row: Row[*tuple[Any, ...]]) -> Snapshot:
    values = json.loads(row.snapshot_values)
    completeness = json.loads(row.completeness)
    statuses: tuple[CompletenessStatus, ...] = (
        "beschikbaar",
        "ontbrekend",
        "conflicterend",
        "ongeldig",
    )
    obligations: tuple[SnapshotObligation, ...] = ("V", "V*", "O")
    result = CompletenessResult(
        company_id=row.company_id,
        reference_date=row.reference_date,
        catalog_version=row.catalog_version,
        latest_quarter=_date_or_none(completeness.get("latest_quarter")),
        outcome=_literal(completeness["outcome"], ("volledig", "onvolledig"), "outcome"),
        combinations=tuple(
            CombinationResult(
                c["concept"],
                _literal(c["obligation"], obligations, "obligation"),
                _literal(c["status"], statuses, "status"),
                _period_from(c["period"]),
                _date_or_none(c["on_date"]),
                None if c["value"] is None else Decimal(c["value"]),
                tuple(c["reasons"]),
                _literal(c["cause"], get_args(GapCause), "cause") if c.get("cause") else None,
            )
            for c in completeness["combinations"]
        ),
        concepts=tuple(
            ConceptSummary(
                c["concept"],
                _literal(c["obligation"], obligations, "obligation"),
                c["required"],
                c["available"],
            )
            for c in completeness["concepts"]
        ),
    )
    return Snapshot(
        id=row.id,
        company_id=row.company_id,
        reference_date=row.reference_date,
        catalog_version=row.catalog_version,
        recorded_at=row.recorded_at,
        values=tuple(_snapshot_value_from(v) for v in values),
        completeness=result,
        meaning=_MEANING.validate_python(completeness["meaning"])
        if "meaning" in completeness
        else None,
        rule=_rule_from(completeness.get(_RULE_KEY)),
        currency=_currency_from(completeness.get(_CURRENCY_KEY)),
        p0_shares_reason=completeness.get("p0_shares_reason"),
        model_scope_reason=completeness.get("model_scope_reason"),
        calendar=_CALENDAR.validate_python(completeness["calendar"])
        if "calendar" in completeness
        else None,
        analysis=_ANALYSIS.validate_python(completeness["analysis"])
        if "analysis" in completeness
        else None,
        passages=_PASSAGES.validate_python(completeness["passages"])
        if "passages" in completeness
        else None,
        year_end_closes=_CLOSES.validate_python(completeness["year_end_closes"])
        if "year_end_closes" in completeness
        else None,
    )


def _parameters(value: object) -> Mapping[str, str]:
    if not isinstance(value, dict):
        raise TypeError("evidence.imports.parameters is geen object")
    return {str(key): str(item) for key, item in value.items()}


def _revision(row: Row[*tuple[Any, ...]]) -> DeliveryRevision:
    return DeliveryRevision(
        row.delivery_id, row.normalization_version, row.fetched_at, row.recorded_at
    )


def _to_import(row: Sequence[Any]) -> ImportRecord:
    (
        import_id,
        provider,
        listing_id,
        provider_code,
        dataset,
        endpoint,
        endpoint_version,
        parameters,
        period_from,
        period_to,
        fetched_at,
        http_status,
        request_count,
        outcome,
        error,
        delivery_id,
        content_hash,
        fact_count,
        normalization_version,
    ) = row
    # De CHECK-constraints garanderen dit; een afwijking is een fout, geen stille cast.
    if not (_is_dataset(dataset) and _is_outcome(outcome)):
        raise ValueError(f"Onbekende dataset of uitkomst in evidence.imports {import_id}")
    return ImportRecord(
        id=import_id,
        provider=provider,
        listing_id=listing_id,
        provider_code=provider_code,
        dataset=dataset,
        endpoint=endpoint,
        endpoint_version=endpoint_version,
        parameters=_parameters(parameters),
        period_from=period_from,
        period_to=period_to,
        fetched_at=fetched_at,
        http_status=http_status,
        request_count=request_count,
        outcome=outcome,
        error=error,
        delivery_id=delivery_id,
        content_hash=content_hash,
        fact_count=fact_count,
        normalization_version=normalization_version,
    )


def _to_report_import(row: Row[*tuple[Any, ...]]) -> ReportImport:
    """Een rapportage-import; de verwijzing komt uit `parameters` (zie `_report_parameters`)."""
    (
        import_id,
        provider,
        listing_id,
        provider_code,
        dataset,
        endpoint,
        _endpoint_version,
        parameters,
        period_from,
        period_to,
        fetched_at,
        _http_status,
        request_count,
        outcome,
        error,
        delivery_id,
        content_hash,
        fact_count,
        normalization_version,
    ) = row
    if not (_is_report_dataset(dataset) and _is_outcome(outcome)):
        raise ValueError(f"Onbekende dataset of uitkomst in evidence.imports {import_id}")
    values = _parameters(parameters)
    errors = values.get("error_count")
    reference = ReportReference(
        source_id=values["source_id"],
        period_end=date.fromisoformat(values["period_end"]),
        registered_at=datetime.fromisoformat(values["registered_at"]),
        location=values["location"],
        data_location=None if endpoint == "-" else endpoint,
        error_count=None if errors is None else int(errors),
    )
    return ReportImport(
        id=import_id,
        provider=provider,
        dataset=dataset,
        listing_id=listing_id,
        provider_code=provider_code,
        report=reference,
        period_from=period_from,
        period_to=period_to,
        fetched_at=fetched_at,
        request_count=request_count,
        outcome=outcome,
        error=error,
        delivery_id=delivery_id,
        content_hash=content_hash,
        download_hash=values.get("download_hash"),
        fact_count=fact_count,
        normalization_version=normalization_version,
    )


def _report_parameters(record: ReportImport) -> dict[str, str]:
    """De rapportageverwijzing en de hash van de volledige download als importmetadata."""
    report = record.report
    values = {
        "source_id": report.source_id,
        "period_end": report.period_end.isoformat(),
        "registered_at": report.registered_at.isoformat(),
        "location": report.location,
    }
    if report.error_count is not None:
        values["error_count"] = str(report.error_count)
    if record.download_hash is not None:
        values["download_hash"] = record.download_hash
    return values


def _extract_json(extract: DeliveryExtract) -> dict[str, object]:
    """Mappings als lijsten van paren: jsonb bewaart de sleutelvolgorde niet."""

    def day(value: date | None) -> str | None:
        return None if value is None else value.isoformat()

    def amount(value: Decimal | None) -> str | None:
        return None if value is None else str(value)

    return {
        "country": extract.country,
        "sector": extract.sector,
        "industry": extract.industry,
        "cik": extract.cik,
        "model_scope_reason": extract.model_scope_reason,
        "year_currencies": [[day(k), v] for k, v in extract.year_currencies.items()],
        "debt_parts": [[day(k), [amount(p) for p in v]] for k, v in extract.debt_parts.items()],
        "quarter_balance_keys": [day(k) for k in extract.quarter_balance_keys],
        "quarter_filing_dates": [[day(k), day(v)] for k, v in extract.quarter_filing_dates.items()],
        "calculation_currencies": [[day(k), v] for k, v in extract.calculation_currencies.items()],
        "checks": [_check_json(check) for check in extract.checks],
        "esef_debt": [
            [
                day(end),
                [
                    [
                        name,
                        str(total),
                        [[s.source, s.origin, s.source_path, str(s.value)] for s in sources],
                    ]
                    for name, (total, sources) in parts.items()
                ],
            ]
            for end, parts in extract.esef_debt.items()
        ],
        "contract_signals": sorted(end.isoformat() for end in extract.contract_signals),
        **{
            name: [
                [
                    day(filed),
                    accession,
                    [[f.tag, f.unit, day(f.start), day(f.end), amount(f.value)] for f in facts],
                ]
                for (filed, accession), facts in filings.items()
            ]
            for name, filings in (
                ("sec_filings", extract.sec_filings),
                ("sec_quarters", extract.sec_quarters),
            )
        },
    }


def _extract_from(value: Any) -> DeliveryExtract:
    def amount(raw: str | None) -> Decimal | None:
        return None if raw is None else Decimal(raw)

    return DeliveryExtract(
        country=value["country"],
        sector=value["sector"],
        industry=value["industry"],
        cik=value["cik"],
        model_scope_reason=value["model_scope_reason"],
        year_currencies={date.fromisoformat(k): v for k, v in value["year_currencies"]},
        debt_parts={
            date.fromisoformat(k): tuple(amount(p) for p in v) for k, v in value["debt_parts"]
        },
        quarter_balance_keys=tuple(date.fromisoformat(k) for k in value["quarter_balance_keys"]),
        quarter_filing_dates={
            date.fromisoformat(k): date.fromisoformat(v) for k, v in value["quarter_filing_dates"]
        },
        calculation_currencies={
            date.fromisoformat(k): v for k, v in value["calculation_currencies"]
        },
        checks=tuple(_check_from(check) for check in value["checks"]),
        esef_debt={
            date.fromisoformat(end): {
                name: (
                    Decimal(total),
                    tuple(
                        SnapshotSource(
                            _literal(kind, get_args(SourceKind), "source"),
                            origin,
                            path,
                            Decimal(raw),
                        )
                        for kind, origin, path, raw in sources
                    ),
                )
                for name, total, sources in parts
            }
            for end, parts in value["esef_debt"]
        },
        contract_signals=frozenset(date.fromisoformat(end) for end in value["contract_signals"]),
        sec_filings=_sec_filings_from(value["sec_filings"]),
        sec_quarters=_sec_filings_from(value.get("sec_quarters", [])),
    )


def _sec_filings_from(value: Any) -> SecFilings:
    return {
        (date.fromisoformat(filed), accession): [
            SecFact(
                tag,
                unit,
                _date_or_none(start),
                date.fromisoformat(end),
                None if raw is None else Decimal(raw),
            )
            for tag, unit, start, end, raw in facts
        ]
        for filed, accession, facts in value
    }


class PostgresDeliveryPayloads:
    """De ruwe leveringen, alleen voor de normalisatiestap (bugfix trage-leesrequests)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def delivery_payload(self, delivery_id: UUID) -> str:
        # Als tekst, zodat de normalisatie getallen zelf decimaal leest (psycopg gaf floats).
        payload: str = self._session.execute(
            text("SELECT payload::text FROM evidence.deliveries WHERE id = :id"),
            {"id": delivery_id},
        ).scalar_one()
        return payload

    def import_listings(self, dataset: StoredDataset | ReportDataset) -> tuple[UUID, ...]:
        rows = self._session.execute(
            text(
                "SELECT DISTINCT listing_id FROM evidence.imports WHERE dataset = :dataset "
                "AND outcome IN ('published', 'unchanged') ORDER BY listing_id"
            ),
            {"dataset": dataset},
        ).scalars()
        return tuple(rows)

    def deliveries_without_extract(
        self, versions: Mapping[str, int]
    ) -> tuple[tuple[UUID, str, str | None], ...]:
        rows = self._session.execute(
            text(
                "SELECT v.id, v.dataset, v.report_id FROM evidence.deliveries v "
                "JOIN jsonb_each_text(CAST(:versions AS jsonb)) w ON w.key = v.dataset "
                "WHERE NOT EXISTS (SELECT 1 FROM evidence.delivery_extracts x "
                "WHERE x.delivery_id = v.id AND x.normalization_version = w.value::smallint) "
                "AND NOT EXISTS (SELECT 1 FROM evidence.pending_deliveries p "
                "WHERE p.delivery_id = v.id) "
                "ORDER BY v.fetched_at, v.id"
            ),
            {"versions": json.dumps(dict(versions))},
        ).all()
        return tuple((row.id, row.dataset, row.report_id) for row in rows)


_SELECTION = TypeAdapter(Selection)
_FACTORS = TypeAdapter(PriceFactors)
_MEANING = TypeAdapter(SelectionMeaning)
_CALENDAR = TypeAdapter(tuple[FiscalPeriod, ...])
_ANALYSIS = TypeAdapter(AnalysisContext)
_PASSAGES = TypeAdapter(dict[UUID, tuple[SnapshotPassage, ...]])
_CLOSES = TypeAdapter(tuple[tuple[date, SnapshotSource], ...])
_PENDING = TypeAdapter(PendingDelivery)


def _closes_json(closes: tuple[tuple[date, SnapshotSource], ...]) -> object:
    # Jaarultimokoersen hebben geen kasstroomvelden. Houd hun inhoudshash stabiel.
    return _CLOSES.dump_python(
        closes, mode="json", exclude={"__all__": {1: {"lease_outside_cfo", "gross_buyback"}}}
    )


class PostgresEvidenceStore:
    def __init__(self, session: Session) -> None:
        self._session = session

    def import_pogingen(self, listing_ids: tuple[UUID, ...]) -> tuple[ImportPoging, ...]:
        rows = self._session.execute(
            text("""
                WITH esef_selectie AS (
                    SELECT DISTINCT ON (listing_id) listing_id, period_from, period_to
                    FROM evidence.imports
                    WHERE listing_id = ANY(:ids) AND dataset = 'esef'
                    ORDER BY listing_id, fetched_at DESC, recorded_at DESC, id DESC
                )
                SELECT DISTINCT ON (
                    i.listing_id, i.dataset, i.parameters ->> 'source_id', i.outcome
                ) i.listing_id, i.dataset, i.parameters ->> 'source_id', i.provider,
                    i.fetched_at, i.recorded_at,
                    coalesce((i.parameters ->> 'period_end')::date, i.period_to),
                    i.outcome, i.error, (i.parameters ->> 'registered_at')::timestamptz,
                    s.listing_id IS NULL OR coalesce(
                        (i.parameters ->> 'period_end')::date, i.period_to
                    ) BETWEEN s.period_from AND s.period_to,
                    NULL::date,
                    CASE WHEN i.parameters ? :eigen_code THEN i.provider_code END
                FROM evidence.imports i
                LEFT JOIN esef_selectie s ON s.listing_id = i.listing_id AND i.dataset = 'esef'
                WHERE i.listing_id = ANY(:ids)
                ORDER BY i.listing_id, i.dataset, i.parameters ->> 'source_id', i.outcome,
                    i.recorded_at DESC, i.id DESC
            """),
            {"ids": list(listing_ids), "eigen_code": PRIMARY_LISTING_OF},
        )
        return tuple(ImportPoging(*row) for row in rows)

    def latest_snapshot_time(self, company_id: UUID) -> datetime | None:
        found: datetime | None = self._session.execute(
            text("SELECT max(recorded_at) FROM evidence.snapshots WHERE company_id = :id"),
            {"id": company_id},
        ).scalar_one()
        return found

    def latest_figure_time(self, security_id: UUID) -> datetime | None:
        found: datetime | None = self._session.execute(
            text("""
                SELECT max(r.finished_at)
                FROM evidence.figure_runs r JOIN evidence.documents d ON d.id = r.document_id
                LEFT JOIN evidence.document_withdrawals w ON w.document_id = d.id
                WHERE d.security_id = :id AND w.document_id IS NULL AND r.status = 'gereed'
                    AND EXISTS (
                        SELECT 1 FROM evidence.manual_observations o WHERE o.figure_run_id = r.id
                    )
            """),
            {"id": security_id},
        ).scalar_one()
        return found

    def document_has_active_observations(self, document_id: UUID) -> bool:
        return bool(
            self._session.execute(
                text("""
                    SELECT EXISTS (
                        SELECT 1 FROM evidence.manual_observations o
                        LEFT JOIN evidence.observation_withdrawals w ON w.observation_id = o.id
                        WHERE o.document_id = :id AND w.observation_id IS NULL
                    )
                """),
                {"id": document_id},
            ).scalar_one()
        )

    def financial_candidates(
        self, listing_id: UUID, dataset: StoredDataset
    ) -> tuple[tuple[ImportRecord, datetime], ...]:
        rows = self._session.execute(
            text(
                f"SELECT {_IMPORT_COLUMNS}, i.recorded_at FROM evidence.imports i "  # noqa: S608 — vaste tekst
                "LEFT JOIN evidence.deliveries d ON d.id = i.delivery_id "
                "WHERE i.listing_id = :listing_id AND i.dataset = :dataset"
            ),
            {"listing_id": listing_id, "dataset": dataset},
        )
        return tuple((_to_import(row[:-1]), row.recorded_at) for row in rows)

    def last_import(
        self,
        listing_id: UUID,
        dataset: StoredDataset,
        *,
        successful: bool,
        provider_code: str | None = None,
    ) -> ImportRecord | None:
        outcome = "AND i.outcome IN ('published', 'unchanged')" if successful else ""
        code = "" if provider_code is None else "AND i.provider_code = :code "
        query = text(
            f"SELECT {_IMPORT_COLUMNS} FROM evidence.imports i "  # noqa: S608 — vaste tekst
            "LEFT JOIN evidence.deliveries d ON d.id = i.delivery_id "
            f"WHERE i.listing_id = :listing_id AND i.dataset = :dataset {outcome} {code}"
            "ORDER BY i.fetched_at DESC, i.recorded_at DESC LIMIT 1"
        )
        row = self._session.execute(
            query, {"listing_id": listing_id, "dataset": dataset, "code": provider_code}
        ).one_or_none()
        return None if row is None else _to_import(row)

    def find_delivery(
        self,
        listing_id: UUID,
        dataset: StoredDataset | ReportDataset,
        content_hash: str,
        *,
        provider: str,
        report_id: str | None = None,
    ) -> UUID | None:
        # Een EODHD-levering heeft geen rapportage; haar query blijft die van vóór 0011.
        query = text(
            "SELECT id FROM evidence.deliveries WHERE provider = :provider "  # noqa: S608 — vaste tekst
            "AND listing_id = :listing_id AND dataset = :dataset AND content_hash = :hash"
            + ("" if report_id is None else " AND report_id = :report_id")
        )
        found: UUID | None = self._session.execute(
            query,
            {
                "provider": provider,
                "listing_id": listing_id,
                "dataset": dataset,
                "hash": content_hash,
                "report_id": report_id,
            },
        ).scalar_one_or_none()
        return found

    def add_delivery(  # noqa: PLR0913 — de herkomstvelden blijven expliciet aan de opslaggrens
        self,
        delivery_id: UUID,
        target: ImportTarget,
        dataset: StoredDataset | ReportDataset,
        *,
        provider: str,
        content_hash: str,
        payload_json: str,
        fetched_at: datetime,
        report_id: str | None = None,
    ) -> None:
        report = ("", "") if report_id is None else (", report_id", ", :report_id")
        self._session.execute(
            text(
                "INSERT INTO evidence.deliveries "  # noqa: S608 — vaste tekst
                "(id, provider, listing_id, provider_code, dataset, content_hash, payload, "
                f"fetched_at{report[0]}) VALUES (:id, :provider, :listing_id, :code, "
                f":dataset, :hash, CAST(:payload AS jsonb), :fetched_at{report[1]})"
            ),
            {
                "id": delivery_id,
                "provider": provider,
                "listing_id": target.listing_id,
                "code": target.code,
                "dataset": dataset,
                "hash": content_hash,
                "payload": payload_json,
                "fetched_at": fetched_at,
                "report_id": report_id,
            },
        )

    def delivery_extract(
        self, delivery_id: UUID, normalization_version: int
    ) -> DeliveryExtract | None:
        found: str | None = self._session.execute(
            text(
                "SELECT extract::text FROM evidence.delivery_extracts "
                "WHERE delivery_id = :id AND normalization_version = :version"
            ),
            {"id": delivery_id, "version": normalization_version},
        ).scalar_one_or_none()
        return None if found is None else _extract_from(json.loads(found))

    def add_delivery_extract(
        self, delivery_id: UUID, normalization_version: int, extract: DeliveryExtract
    ) -> None:
        self._session.execute(
            text(
                "INSERT INTO evidence.delivery_extracts (delivery_id, normalization_version, "
                "extract) VALUES (:id, :version, CAST(:extract AS jsonb)) "
                "ON CONFLICT (delivery_id, normalization_version) DO NOTHING"
            ),
            {
                "id": delivery_id,
                "version": normalization_version,
                "extract": json.dumps(_extract_json(extract), ensure_ascii=False),
            },
        )

    def lock_delivery_publication(self, delivery_id: UUID) -> None:
        """Serialiseer publicatie van fundamentals en rapportages door import en snapshot."""
        self._session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:delivery, 0))"),
            {"delivery": str(delivery_id)},
        )

    def delivery_published(self, delivery_id: UUID, normalization_version: int) -> bool:
        query = text(
            "SELECT EXISTS (SELECT 1 FROM evidence.imports WHERE delivery_id = :id "
            "AND normalization_version = :version AND outcome IN ('published', 'unchanged'))"
        )
        return bool(
            self._session.execute(
                query, {"id": delivery_id, "version": normalization_version}
            ).scalar_one()
        )

    def add_facts(
        self,
        delivery_id: UUID,
        listing_id: UUID,
        normalization_version: int,
        facts: NormalizedFacts,
    ) -> None:
        base = {
            "delivery_id": delivery_id,
            "listing_id": listing_id,
            "version": normalization_version,
        }
        if facts.prices:
            self._session.execute(
                text(
                    "INSERT INTO evidence.price_observations (delivery_id, "
                    "normalization_version, listing_id, trade_date, open, high, low, close, "
                    "adjusted_close, volume, currency) VALUES (:delivery_id, :version, "
                    ":listing_id, :trade_date, :open, :high, :low, :close, :adjusted_close, "
                    ":volume, :currency)"
                ),
                [
                    base
                    | {
                        "trade_date": p.trade_date,
                        "open": p.open,
                        "high": p.high,
                        "low": p.low,
                        "close": p.close,
                        "adjusted_close": p.adjusted_close,
                        "volume": p.volume,
                        "currency": p.currency,
                    }
                    for p in facts.prices
                ],
            )
        if facts.capital_actions:
            self._session.execute(
                text(
                    "INSERT INTO evidence.capital_actions (delivery_id, normalization_version, "
                    "position, listing_id, kind, ex_date, declaration_date, record_date, "
                    "payment_date, dividend_period, amount, currency, numerator, denominator) "
                    "VALUES (:delivery_id, :version, :position, :listing_id, :kind, :ex_date, "
                    ":declaration_date, :record_date, :payment_date, :dividend_period, "
                    ":amount, :currency, :numerator, :denominator)"
                ),
                [
                    base
                    | {
                        "position": position,
                        "kind": a.kind,
                        "ex_date": a.ex_date,
                        "declaration_date": a.declaration_date,
                        "record_date": a.record_date,
                        "payment_date": a.payment_date,
                        "dividend_period": a.dividend_period,
                        "amount": a.amount,
                        "currency": a.currency,
                        "numerator": a.numerator,
                        "denominator": a.denominator,
                    }
                    for position, a in enumerate(facts.capital_actions)
                ],
            )
        if facts.financials:
            # Ook bruikbaar voor oude schema's zonder afzonderlijk brutobedrag.
            gross = any(f.gross_buyback is not None for f in facts.financials)
            column = ", gross_buyback" if gross else ""
            parameter = ", :gross_buyback" if gross else ""
            self._session.execute(
                text(
                    "INSERT INTO evidence.financial_observations (delivery_id, "  # noqa: S608 — vaste kolommen
                    "normalization_version, position, listing_id, concept, period_kind, "
                    "provider_key, value, unit, currency, source_path, period_start, "
                    f"report_id{column}) VALUES (:delivery_id, :version, "
                    ":position, :listing_id, "
                    ":concept, :period_kind, :provider_key, :value, :unit, :currency, "
                    f":source_path, :period_start, :report_id{parameter})"
                ),
                [
                    base
                    | {
                        "position": position,
                        "concept": f.concept,
                        "period_kind": f.period_kind,
                        "provider_key": f.provider_key,
                        "value": f.value,
                        "unit": f.unit,
                        "currency": f.currency,
                        "source_path": f.source_path,
                        "period_start": f.period_start,
                        "report_id": f.report_id,
                        "gross_buyback": f.gross_buyback,
                    }
                    for position, f in enumerate(facts.financials)
                ],
            )

    def stage_delivery(self, pending: PendingDelivery) -> None:
        self._session.execute(
            text("""
                INSERT INTO evidence.pending_deliveries (attempt_id, delivery_id, metadata)
                VALUES (:attempt, :delivery, CAST(:metadata AS jsonb))
            """),
            {
                "attempt": pending.record.id,
                "delivery": pending.record.delivery_id,
                "metadata": _PENDING.dump_json(pending).decode(),
            },
        )

    def take_delivery(self, delivery_id: UUID, attempt_id: UUID | None) -> PendingDelivery:
        # Bij rollback blijft de poging beschikbaar. Het importslot beschermt de verwerking.
        metadata = self._session.execute(
            text("""
                DELETE FROM evidence.pending_deliveries WHERE attempt_id = (
                    SELECT attempt_id FROM evidence.pending_deliveries
                    WHERE delivery_id = :delivery
                    AND (CAST(:attempt AS uuid) IS NULL OR attempt_id = :attempt)
                    ORDER BY (metadata->'record'->>'fetched_at')::timestamptz, attempt_id LIMIT 1
                ) RETURNING metadata::text
            """),
            {"delivery": delivery_id, "attempt": attempt_id},
        ).scalar_one()
        return _PENDING.validate_json(metadata)

    def add_import(self, record: ImportRecord) -> None:
        self._insert_import(
            {
                "id": record.id,
                "provider": record.provider,
                "listing_id": record.listing_id,
                "provider_code": record.provider_code,
                "dataset": record.dataset,
                "endpoint": record.endpoint,
                "endpoint_version": record.endpoint_version,
                "parameters": dict(record.parameters),
                "period_from": record.period_from,
                "period_to": record.period_to,
                "fetched_at": record.fetched_at,
                "http_status": record.http_status,
                "request_count": record.request_count,
                "outcome": record.outcome,
                "error": record.error,
                "delivery_id": record.delivery_id,
                "fact_count": record.fact_count,
                "normalization_version": record.normalization_version,
            }
        )

    def _insert_import(self, values: Mapping[str, object]) -> None:
        query = text(
            "INSERT INTO evidence.imports (id, provider, listing_id, provider_code, dataset, "
            "endpoint, endpoint_version, parameters, period_from, period_to, fetched_at, "
            "http_status, request_count, outcome, error, delivery_id, fact_count, "
            "normalization_version) VALUES (:id, :provider, :listing_id, :provider_code, "
            ":dataset, :endpoint, :endpoint_version, :parameters, :period_from, :period_to, "
            ":fetched_at, :http_status, :request_count, :outcome, :error, :delivery_id, "
            ":fact_count, :normalization_version)"
        ).bindparams(bindparam("parameters", type_=JSONB))
        self._session.execute(query, dict(values))

    def report_imports(self, listing_id: UUID, dataset: ReportDataset) -> list[ReportImport]:
        rows = self._session.execute(
            text(
                f"SELECT {_IMPORT_COLUMNS} FROM evidence.imports i "  # noqa: S608 — vaste tekst
                "LEFT JOIN evidence.deliveries d ON d.id = i.delivery_id "
                "WHERE i.listing_id = :listing_id AND i.dataset = :dataset "
                "ORDER BY i.fetched_at, i.recorded_at"
            ),
            {"listing_id": listing_id, "dataset": dataset},
        )
        return [_to_report_import(row) for row in rows]

    def add_report_import(self, record: ReportImport) -> None:
        # Zonder bestand van het register is er geen endpoint; dan staat er "-".
        self._insert_import(
            {
                "id": record.id,
                "provider": record.provider,
                "listing_id": record.listing_id,
                "provider_code": record.provider_code,
                "dataset": record.dataset,
                "endpoint": record.report.data_location or "-",
                "endpoint_version": None,
                "parameters": _report_parameters(record),
                "period_from": record.period_from,
                "period_to": record.period_to,
                "fetched_at": record.fetched_at,
                "http_status": None,
                "request_count": record.request_count,
                "outcome": record.outcome,
                "error": record.error,
                "delivery_id": record.delivery_id,
                "fact_count": record.fact_count,
                "normalization_version": record.normalization_version,
            }
        )

    def observed_range(
        self, delivery_id: UUID, dataset: StoredDataset, normalization_version: int
    ) -> tuple[date | None, date | None]:
        # Alleen vaste tabel- en kolomnamen; nooit externe invoer in SQL.
        table, column = {
            "eod": ("price_observations", "trade_date"),
            "wisselkoers": ("price_observations", "trade_date"),
            "div": ("capital_actions", "ex_date"),
            "splits": ("capital_actions", "ex_date"),
            "fundamentals": ("financial_observations", "provider_key"),
        }[dataset]
        row = self._session.execute(
            text(
                f"SELECT min({column}), max({column}) FROM evidence.{table} "  # noqa: S608 — vaste namen uit de tabel hierboven
                "WHERE delivery_id = :delivery_id AND normalization_version = :version"
            ),
            {"delivery_id": delivery_id, "version": normalization_version},
        ).one()
        return row[0], row[1]

    def close_candidates(
        self, listing_id: UUID, start: date, end: date
    ) -> tuple[tuple[UUID, PriceObservation, int], ...]:
        rows = self._session.execute(
            text(
                _REVISION_IMPORTS  # noqa: S608 — vaste tekst
                + "SELECT p.delivery_id, p.normalization_version, p.trade_date, p.open, p.high, "
                "p.low, p.close, "
                "p.adjusted_close, p.volume, p.currency FROM evidence.price_observations p "
                "JOIN revisions i ON i.delivery_id = p.delivery_id "
                "AND i.normalization_version = p.normalization_version "
                "WHERE p.listing_id = :listing_id "
                "AND p.trade_date BETWEEN :start AND :end "
                "ORDER BY i.fetched_at DESC, i.recorded_at DESC"
            ),
            {"listing_id": listing_id, "dataset": "eod", "start": start, "end": end},
        )
        return tuple(
            (
                row.delivery_id,
                PriceObservation(
                    trade_date=row.trade_date,
                    open=row.open,
                    high=row.high,
                    low=row.low,
                    close=row.close,
                    adjusted_close=row.adjusted_close,
                    volume=row.volume,
                    currency=row.currency,
                ),
                row.normalization_version,
            )
            for row in rows
        )

    def split_candidates(self, listing_id: UUID) -> tuple[ImportRecord, ...]:
        rows = self._session.execute(
            text(
                _REVISION_IMPORTS + f"SELECT {_IMPORT_COLUMNS} FROM revisions i "  # noqa: S608 — vaste tekst
                "JOIN evidence.deliveries d ON d.id = i.delivery_id "
                "ORDER BY i.recorded_at DESC"
            ),
            {"listing_id": listing_id, "dataset": "splits"},
        )
        return tuple(_to_import(row) for row in rows)

    def historical_closes(
        self, listing_id: UUID, currency: str, start: date, before: date
    ) -> tuple[ClosingPrice, ...]:
        rows = self._session.execute(
            text(
                "SELECT DISTINCT ON (p.trade_date) p.trade_date, p.close "
                "FROM evidence.price_observations p "
                "JOIN evidence.imports i ON i.delivery_id = p.delivery_id "
                "AND i.normalization_version = p.normalization_version "
                "WHERE i.listing_id = :listing_id AND i.dataset = 'eod' "
                "AND i.outcome IN ('published', 'unchanged') AND p.listing_id = :listing_id "
                "AND p.currency = :currency AND p.close IS NOT NULL "
                "AND p.trade_date >= :start AND p.trade_date < :before "
                "ORDER BY p.trade_date, i.fetched_at DESC, i.recorded_at DESC"
            ),
            {"listing_id": listing_id, "currency": currency, "start": start, "before": before},
        )
        return tuple(ClosingPrice(row.trade_date, row.close) for row in rows)

    def revisions_with_close(
        self, delivery_id: UUID, anchor: SnapshotSource
    ) -> tuple[tuple[PriceObservation, ...], ...]:
        rows = self._session.execute(
            text(
                "SELECT normalization_version, trade_date, open, high, low, close, "
                "adjusted_close, volume, currency FROM evidence.price_observations "
                "WHERE delivery_id = :delivery_id AND normalization_version IN ("
                "  SELECT normalization_version FROM evidence.price_observations "
                "  WHERE delivery_id = :delivery_id AND trade_date = :day AND close = :close"
                ") ORDER BY normalization_version, trade_date DESC"
            ),
            {"delivery_id": delivery_id, "day": anchor.on_date, "close": anchor.value},
        )
        revisions: dict[int, list[PriceObservation]] = {}
        for row in rows:
            revisions.setdefault(row.normalization_version, []).append(
                PriceObservation(
                    trade_date=row.trade_date,
                    open=row.open,
                    high=row.high,
                    low=row.low,
                    close=row.close,
                    adjusted_close=row.adjusted_close,
                    volume=row.volume,
                    currency=row.currency,
                )
            )
        return tuple(tuple(prices) for prices in revisions.values())

    def fx_candidates(self, listing_id: UUID, code: str) -> tuple[DeliveryRevision, ...]:
        rows = self._session.execute(
            text(
                "SELECT delivery_id, normalization_version, fetched_at, recorded_at "
                "FROM evidence.imports WHERE listing_id = :listing_id AND dataset = :dataset "
                "AND provider_code = :code AND outcome IN ('published', 'unchanged')"
            ),
            {"listing_id": listing_id, "dataset": FX_DATASET, "code": code},
        )
        return tuple(_revision(row) for row in rows)

    def share_candidates(
        self, listing_id: UUID, end: date
    ) -> tuple[tuple[DeliveryRevision, FinancialObservation], ...]:
        rows = self._session.execute(
            text(
                _REVISION_IMPORTS
                + "SELECT i.delivery_id, i.normalization_version, i.fetched_at, i.recorded_at, "
                "f.concept, f.period_kind, f.provider_key, f.value, f.unit, f.currency, "
                "f.source_path, f.period_start, f.report_id "
                "FROM evidence.financial_observations f "
                "JOIN revisions i ON i.delivery_id = f.delivery_id "
                "AND i.normalization_version = f.normalization_version "
                "WHERE f.concept = 'aandelen_uitstaand' AND f.period_kind = 'kwartaal' "
                "AND f.provider_key <= :end"
            ),
            {"listing_id": listing_id, "dataset": "fundamentals", "end": end},
        )
        found = []
        for row in rows:
            if not (_is_financial_kind(row.period_kind) and _is_financial_unit(row.unit)):
                raise ValueError(
                    f"Onbekende soort of eenheid in evidence.financial_observations: {row.concept}"
                )
            found.append(
                (
                    _revision(row),
                    FinancialObservation(
                        concept=row.concept,
                        period_kind=row.period_kind,
                        provider_key=row.provider_key,
                        value=row.value,
                        unit=row.unit,
                        currency=row.currency,
                        source_path=row.source_path,
                        period_start=row.period_start,
                        report_id=row.report_id,
                    ),
                )
            )
        return tuple(found)

    def delivery_listing(self, delivery_id: UUID) -> UUID | None:
        return self._session.execute(
            text("SELECT listing_id FROM evidence.deliveries WHERE id = :id"), {"id": delivery_id}
        ).scalar_one_or_none()

    def facts(self, delivery_id: UUID, normalization_version: int) -> NormalizedFacts:
        params = {"delivery_id": delivery_id, "version": normalization_version}
        prices = tuple(
            PriceObservation(
                trade_date=row.trade_date,
                open=row.open,
                high=row.high,
                low=row.low,
                close=row.close,
                adjusted_close=row.adjusted_close,
                volume=row.volume,
                currency=row.currency,
            )
            for row in self._session.execute(
                text(
                    "SELECT trade_date, open, high, low, close, adjusted_close, volume, currency "
                    "FROM evidence.price_observations WHERE delivery_id = :delivery_id "
                    "AND normalization_version = :version ORDER BY trade_date"
                ),
                params,
            )
        )
        actions: list[CapitalAction] = []
        for row in self._session.execute(
            text(
                "SELECT kind, ex_date, declaration_date, record_date, payment_date, "
                "dividend_period, amount, currency, numerator, denominator "
                "FROM evidence.capital_actions WHERE delivery_id = :delivery_id "
                "AND normalization_version = :version ORDER BY position"
            ),
            params,
        ):
            if not _is_kind(row.kind):
                raise ValueError(f"Onbekende soort in evidence.capital_actions: {row.kind}")
            actions.append(
                CapitalAction(
                    kind=row.kind,
                    ex_date=row.ex_date,
                    declaration_date=row.declaration_date,
                    record_date=row.record_date,
                    payment_date=row.payment_date,
                    dividend_period=row.dividend_period,
                    amount=row.amount,
                    currency=row.currency,
                    numerator=row.numerator,
                    denominator=row.denominator,
                )
            )
        financials: list[FinancialObservation] = []
        for row in self._session.execute(
            text(
                "SELECT * FROM evidence.financial_observations "
                "WHERE delivery_id = :delivery_id AND normalization_version = :version "
                "ORDER BY position"
            ),
            params,
        ):
            if not (_is_financial_kind(row.period_kind) and _is_financial_unit(row.unit)):
                raise ValueError(
                    f"Onbekende soort of eenheid in evidence.financial_observations: {row.concept}"
                )
            financials.append(
                FinancialObservation(
                    concept=row.concept,
                    period_kind=row.period_kind,
                    provider_key=row.provider_key,
                    value=row.value,
                    unit=row.unit,
                    currency=row.currency,
                    source_path=row.source_path,
                    period_start=row.period_start,
                    report_id=row.report_id,
                    # Migratie 0056 leest koersreeksen vóór deze kolom bestaat.
                    gross_buyback=row._mapping.get("gross_buyback"),
                )
            )
        return NormalizedFacts(
            prices=prices, capital_actions=tuple(actions), financials=tuple(financials)
        )

    def find_document(self, security_id: UUID, sha256: str) -> Document | None:
        row = self._session.execute(
            text(
                f"SELECT {_DOCUMENT_COLUMNS} FROM {_DOCUMENTS} "  # noqa: S608 — vaste tekst
                "WHERE d.security_id = :security_id AND d.sha256 = :sha256"
            ),
            {"security_id": security_id, "sha256": sha256},
        ).one_or_none()
        return None if row is None else _to_document(row)

    def add_document(self, document: Document, storage_ref: str) -> Document:
        # Bij een gelijktijdige toevoeging wacht ON CONFLICT op de andere transactie; het
        # volgende statement ziet daarna diens document.
        row = self._session.execute(
            text(
                "INSERT INTO evidence.documents (id, security_id, filename, media_type, "
                "size_bytes, sha256, storage_ref, added_at, source_type, source_description, "
                "charset) VALUES (:id, :security_id, :filename, :media_type, :size_bytes, "
                ":sha256, :storage_ref, :added_at, :source_type, :source_description, :charset) "
                "ON CONFLICT (security_id, sha256) DO NOTHING RETURNING id"
            ),
            {
                "id": document.id,
                "security_id": document.security_id,
                "filename": document.filename,
                "media_type": document.media_type,
                "size_bytes": document.size_bytes,
                "sha256": document.sha256,
                "storage_ref": storage_ref,
                "added_at": document.added_at,
                "source_type": document.source_type,
                "source_description": document.source_description,
                "charset": document.charset,
            },
        ).one_or_none()
        if row is not None:
            return document
        existing = self.find_document(document.security_id, document.sha256)
        if existing is None:
            raise RuntimeError("evidence.documents: conflict zonder bestaand document")
        return existing

    def add_origin(self, document_id: UUID, origin: DocumentOrigin) -> None:
        # Dezelfde gevraagde URL opnieuw (ook gelijktijdig) laat de eerste herkomst staan.
        self._session.execute(
            text(
                "INSERT INTO evidence.document_origins (document_id, requested_url, final_url, "
                "fetched_at, title, published_on) VALUES (:document_id, :requested_url, "
                ":final_url, :fetched_at, :title, :published_on) "
                "ON CONFLICT (document_id, requested_url) DO NOTHING"
            ),
            {
                "document_id": document_id,
                "requested_url": origin.requested_url,
                "final_url": origin.final_url,
                "fetched_at": origin.fetched_at,
                "title": origin.title,
                "published_on": origin.published_on,
            },
        )

    def documents(self, security_id: UUID) -> list[Document]:
        rows = self._session.execute(
            text(
                f"SELECT {_DOCUMENT_COLUMNS} FROM {_DOCUMENTS} "  # noqa: S608 — vaste tekst
                "WHERE d.security_id = :security_id ORDER BY d.added_at DESC, d.id"
            ),
            {"security_id": security_id},
        )
        return [_to_document(row) for row in rows]

    def document(self, security_id: UUID, document_id: UUID) -> tuple[Document, str] | None:
        row = self._session.execute(
            text(
                f"SELECT {_DOCUMENT_COLUMNS}, d.storage_ref FROM {_DOCUMENTS} "  # noqa: S608
                "WHERE d.id = :id AND d.security_id = :security_id"
            ),
            {"id": document_id, "security_id": security_id},
        ).one_or_none()
        return None if row is None else (_to_document(row), row.storage_ref)

    def document_dates(self, ids: set[UUID]) -> dict[UUID, tuple[datetime, date | None]]:
        if not ids:
            return {}
        rows = self._session.execute(
            text(
                "SELECT k.id, d.added_at, (SELECT min(o.published_on) "
                "FROM evidence.document_origins o WHERE o.document_id = d.id) AS published_on "
                "FROM (SELECT d.id AS id, d.id AS document_id FROM evidence.documents d "
                "WHERE d.id = ANY(:ids) UNION SELECT m.id, m.document_id "
                "FROM evidence.manual_observations m WHERE m.id = ANY(:ids)) k "
                "JOIN evidence.documents d ON d.id = k.document_id"
            ),
            {"ids": list(ids)},
        )
        return {row.id: (row.added_at, row.published_on) for row in rows}

    def set_document_source(
        self,
        security_id: UUID,
        document_id: UUID,
        source_type: DocumentSourceType,
        source_description: str | None,
    ) -> Document | None:
        updated = self._session.execute(
            text(
                "UPDATE evidence.documents SET source_type = :source_type, "
                "source_description = :source_description "
                "WHERE id = :id AND security_id = :security_id RETURNING id"
            ),
            {
                "id": document_id,
                "security_id": security_id,
                "source_type": source_type,
                "source_description": source_description,
            },
        ).one_or_none()
        found = None if updated is None else self.document(security_id, document_id)
        return None if found is None else found[0]

    def delete_document(
        self, security_id: UUID, document_id: UUID, observations: int
    ) -> tuple[str, str] | None:
        # Via de databasefunctie uit migratie 0050: zij vergrendelt, toetst tegenhouders en
        # aantallen en wist alles in volgorde; aimm_app heeft op deze tabellen geen DELETE-recht.
        row = self._session.execute(
            text(
                "SELECT file_sha256, file_storage_ref "
                "FROM evidence.delete_document(:security_id, :id, :observations)"
            ),
            {"security_id": security_id, "id": document_id, "observations": observations},
        ).one_or_none()
        return None if row is None else (row.file_sha256, row.file_storage_ref)

    def document_use(self, document_id: UUID) -> DocumentUse:
        params = {"id": document_id}
        observations = self._session.execute(
            text("SELECT count(*) FROM evidence.manual_observations WHERE document_id = :id"),
            params,
        ).scalar_one()
        rows = self._session.execute(
            text(
                "SELECT b.kind, b.id, s.reference_date "
                "FROM evidence.document_blockers(:id) b "
                "LEFT JOIN evidence.snapshots s ON b.kind = 'snapshot' AND s.id = b.id "
                "LEFT JOIN evidence.citations x ON b.kind = 'citaat' AND x.id = b.id "
                "ORDER BY coalesce(s.recorded_at, x.cited_at), b.id"
            ),
            params,
        ).all()
        blockers = tuple(
            DocumentBlocker("snapshot", row.id, peildatum=row.reference_date)
            if row.kind == "snapshot"
            else DocumentBlocker("notitie", row.id)
            for row in rows
            if row.kind != "citaat"
        )
        citations = tuple(row.id for row in rows if row.kind == "citaat")
        return DocumentUse(int(observations), blockers, citations)

    def lock_document(
        self, security_id: UUID, document_id: UUID, *, exclusive: bool
    ) -> Document | None:
        # Gedeeld bij vastleggen van een waarneming, exclusief bij verwijderen: wie als
        # tweede komt, wacht en ziet daarna de verwijzing of het verwijderde document.
        # Eerst vergrendelen, dan in een nieuwe opdracht lezen: na het wachten herleest
        # PostgreSQL alleen de vergrendelde rij, niet de intrekking uit de join.
        mode = "UPDATE" if exclusive else "SHARE"
        params = {"id": document_id, "security_id": security_id}
        locked = self._session.execute(
            text(
                "SELECT 1 FROM evidence.documents "  # noqa: S608 — vaste tekst
                f"WHERE id = :id AND security_id = :security_id FOR {mode}"
            ),
            params,
        ).one_or_none()
        if locked is None:
            return None
        row = self._session.execute(
            text(
                f"SELECT {_DOCUMENT_COLUMNS} FROM {_DOCUMENTS} "  # noqa: S608 — vaste tekst
                "WHERE d.id = :id AND d.security_id = :security_id"
            ),
            params,
        ).one()
        return _to_document(row)

    def add_citation(
        self, citation_id: UUID, document_id: UUID, position: int, now: datetime
    ) -> Citation | None:
        # Eén opdracht: tekst en run komen uit dezelfde vastgelegde extractie.
        row = self._session.execute(
            text(
                "INSERT INTO evidence.citations (id, document_id, position, extraction_run, "  # noqa: S608 — vaste tekst
                "location, text, cited_at) "
                "SELECT :id, p.document_id, p.position, x.text_run_id, "
                "CASE WHEN d.media_type = 'application/pdf' THEN 'pagina ' ELSE 'passage ' END "
                "|| p.position, p.text, :now "
                "FROM evidence.document_passages p "
                "JOIN evidence.document_extractions x ON x.document_id = p.document_id "
                "JOIN evidence.documents d ON d.id = p.document_id "
                "WHERE p.document_id = :document_id AND p.position = :position "
                f"AND {_HAS_TEXT} "
                f"RETURNING {_CITATION_COLUMNS}"
            ),
            {"id": citation_id, "document_id": document_id, "position": position, "now": now},
        ).one_or_none()
        return None if row is None else Citation(*row)

    def add_snapshot_citation(self, citation: Citation) -> None:
        self._session.execute(
            text(
                "INSERT INTO evidence.citations (id, document_id, position, extraction_run, "
                "location, text, cited_at) VALUES (:id, :document_id, :position, :extraction_run, "
                ":location, :text, :cited_at)"
            ),
            asdict(citation),
        )

    def citations(self, citation_ids: tuple[UUID, ...]) -> list[Citation]:
        rows = self._session.execute(
            text(
                f"SELECT {_CITATION_COLUMNS} FROM evidence.citations "  # noqa: S608 — vaste tekst
                "WHERE id = ANY(:ids)"
            ),
            {"ids": list(citation_ids)},
        ).all()
        return [Citation(*row) for row in rows]

    def withdraw_document(self, document_id: UUID) -> None:
        # Opnieuw intrekken verandert niets: het eerste intrekmoment blijft.
        self._session.execute(
            text(
                "INSERT INTO evidence.document_withdrawals (document_id) VALUES (:id) "
                "ON CONFLICT (document_id) DO NOTHING"
            ),
            {"id": document_id},
        )

    def delete_dossier(
        self, company_id: UUID, security_id: UUID, listing_ids: tuple[UUID, ...]
    ) -> list[tuple[str, str]]:
        # Via de databasefunctie uit migratie 0019: aimm_app heeft op de meeste tabellen hier
        # geen DELETE-recht, zodat een losse rij onverwijderbaar blijft.
        rows = self._session.execute(
            text(
                "SELECT file_sha256, file_storage_ref "
                "FROM evidence.delete_dossier(:company_id, :security_id, :listing_ids)"
            ),
            {
                "company_id": company_id,
                "security_id": security_id,
                "listing_ids": list(listing_ids),
            },
        ).all()
        return [(row.file_sha256, row.file_storage_ref) for row in rows]

    def delete_citations(self, security_id: UUID, citation_ids: tuple[UUID, ...]) -> None:
        self._session.execute(
            text("SELECT evidence.delete_citations(:security_id, :ids)"),
            {"security_id": security_id, "ids": list(citation_ids)},
        )

    def delete_snapshot(self, company_id: UUID, snapshot_id: UUID) -> bool:
        try:
            return bool(
                self._session.execute(
                    text("SELECT evidence.delete_snapshot(:company_id, :snapshot_id)"),
                    {"company_id": company_id, "snapshot_id": snapshot_id},
                ).scalar_one()
            )
        except IntegrityError as error:
            if _constraint(error) == "run_snapshot":
                raise SnapshotInUseError("Op dit snapshot kwam intussen een analyse") from None
            raise

    def file_in_use(self, sha256: str, storage_ref: str) -> bool:
        return bool(
            self._session.execute(
                text(
                    "SELECT EXISTS (SELECT 1 FROM evidence.documents "
                    "WHERE sha256 = :sha256 OR storage_ref = :storage_ref)"
                ),
                {"sha256": sha256, "storage_ref": storage_ref},
            ).scalar_one()
        )

    def start_extraction(
        self, security_id: UUID, document_id: UUID, run_id: UUID, now: datetime
    ) -> DocumentExtraction | None:
        # Alleen een document van dit aandeel; een nieuwe start neemt de poging over. Tekst en
        # uitkomst van de laatste geslaagde ronde blijven staan (documentketen 2a).
        row = self._session.execute(
            text(
                "INSERT INTO evidence.document_extractions AS x (document_id, run_id, status, "  # noqa: S608 — vaste tekst
                "started_at) SELECT id, :run_id, 'bezig', :now FROM evidence.documents "
                "WHERE id = :id AND security_id = :security_id "
                "ON CONFLICT (document_id) DO UPDATE SET run_id = excluded.run_id, "
                "status = 'bezig', reason = NULL, "
                "started_at = excluded.started_at, finished_at = NULL "
                f"RETURNING {_EXTRACTION_COLUMNS}"
            ),
            {"id": document_id, "security_id": security_id, "run_id": run_id, "now": now},
        ).one_or_none()
        return None if row is None else _to_extraction(tuple(row))

    def record_extraction(  # noqa: PLR0913 — de uitkomstvelden blijven expliciet
        self,
        document_id: UUID,
        run_id: UUID,
        *,
        status: ExtractionStatus,
        extractor: str,
        extractor_version: str | None,
        item_count: int | None,
        empty_count: int | None,
        reason: str | None,
        finished_at: datetime,
        items: tuple[str, ...],
    ) -> DocumentExtraction | None:
        # De rijvergrendeling serialiseert gelijktijdige runs van dit document; alleen de
        # run van de laatste start schrijft, dus nooit een mengsel van twee uitkomsten.
        current = self._session.execute(
            text(
                "SELECT run_id FROM evidence.document_extractions "
                "WHERE document_id = :id AND status = 'bezig' FOR UPDATE"
            ),
            {"id": document_id},
        ).scalar_one_or_none()
        if current != run_id:
            return None
        if status == "mislukt":
            # Een mislukte poging laat tekst en uitkomst van de vorige geslaagde ronde staan.
            row = self._session.execute(
                text(
                    "UPDATE evidence.document_extractions AS x SET status = 'mislukt', "  # noqa: S608 — vaste tekst
                    "reason = :reason, finished_at = :finished_at WHERE document_id = :id "
                    f"RETURNING {_EXTRACTION_COLUMNS}"
                ),
                {"id": document_id, "reason": reason, "finished_at": finished_at},
            ).one()
            return _to_extraction(tuple(row))
        self._session.execute(
            text("DELETE FROM evidence.document_passages WHERE document_id = :id"),
            {"id": document_id},
        )
        if items:
            self._session.execute(
                text(
                    "INSERT INTO evidence.document_passages (document_id, position, text) "
                    "VALUES (:document_id, :position, :text)"
                ),
                [
                    {"document_id": document_id, "position": position, "text": item}
                    for position, item in enumerate(items, 1)
                ],
            )
        row = self._session.execute(
            text(
                "UPDATE evidence.document_extractions AS x SET status = :status, "  # noqa: S608 — vaste tekst
                "extractor = :extractor, extractor_version = :extractor_version, "
                "item_count = :item_count, empty_count = :empty_count, reason = :reason, "
                "finished_at = :finished_at, text_run_id = run_id WHERE document_id = :id "
                f"RETURNING {_EXTRACTION_COLUMNS}"
            ),
            {
                "id": document_id,
                "status": status,
                "extractor": extractor,
                "extractor_version": extractor_version,
                "item_count": item_count,
                "empty_count": empty_count,
                "reason": reason,
                "finished_at": finished_at,
            },
        ).one()
        return _to_extraction(tuple(row))

    def passage(
        self, security_id: UUID, document_id: UUID, position: int
    ) -> DocumentPassage | None:
        row = self._session.execute(
            text(
                "SELECT p.document_id, p.position, p.text FROM evidence.document_passages p "
                "JOIN evidence.documents d ON d.id = p.document_id "
                "WHERE p.document_id = :id AND d.security_id = :security_id "
                "AND p.position = :position"
            ),
            {"id": document_id, "security_id": security_id, "position": position},
        ).one_or_none()
        return None if row is None else DocumentPassage(row.document_id, row.position, row.text)

    def search_passages(
        self, security_id: UUID, term: str, limit: int, document_ids: tuple[UUID, ...] | None = None
    ) -> PassageSearch:
        structure = self._session.execute(
            text(text_search.TERM_STRUCTURE), {"term": term}
        ).scalar_one()
        words = self._session.execute(
            text(text_search.TERM_FORMS),
            {"words": " ".join(text_search.QUERY_LEXEME.findall(structure))},
        ).all()
        structure, placeholders = text_search.with_placeholders(
            structure, [(row.word, row.forms) for row in words]
        )
        reduced = self._session.execute(
            text(text_search.TERM_REDUCED),
            {"structure": structure},
        ).scalar_one()
        query = text_search.QUERY_LEXEME.sub(lambda match: placeholders[match[0]], reduced)
        # Eerst de best passende `limit + 1` passages via de GIN-index; het fragment alleen
        # voor de getoonde `limit`, in de Engelse configuratie en anders de Nederlandse.
        rows = self._session.execute(
            text(
                "WITH q AS MATERIALIZED (SELECT "  # noqa: S608 — vaste tekst
                "CAST(:query AS tsquery) AS query), "
                "found AS MATERIALIZED (SELECT p.document_id, p.position, d.added_at, "
                "ts_rank(p.search_vector, q.query) AS rank "
                "FROM evidence.document_passages p CROSS JOIN q "
                "JOIN evidence.documents d ON d.id = p.document_id "
                "JOIN evidence.document_extractions x ON x.document_id = p.document_id "
                "WHERE ((CAST(:document_ids AS uuid[]) IS NULL AND d.security_id = :security_id) "
                f"OR d.id = ANY(CAST(:document_ids AS uuid[]))) AND {_HAS_TEXT} "
                "AND p.search_vector @@ q.query "
                "ORDER BY rank DESC, d.added_at DESC, p.position, p.document_id "
                "LIMIT :limit + 1), "
                "shown AS (SELECT * FROM found "
                "ORDER BY rank DESC, added_at DESC, position, document_id LIMIT :limit) "
                "SELECT s.document_id, d.filename, d.media_type, d.sha256, d.added_at, "
                "w.withdrawn_at, s.position, CASE WHEN strpos(h.english, E'\\x01') > 0 "
                "THEN h.english ELSE ts_headline('dutch'::regconfig, "
                f"{_HEADLINE_TEXT}, q.query, :options) END AS headline, "
                "(SELECT count(*) FROM found) > :limit AS truncated "
                "FROM shown s CROSS JOIN q "
                "JOIN evidence.document_passages p "
                "ON p.document_id = s.document_id AND p.position = s.position "
                "JOIN evidence.documents d ON d.id = s.document_id "
                "LEFT JOIN evidence.document_withdrawals w ON w.document_id = s.document_id "
                "CROSS JOIN LATERAL (SELECT ts_headline('english'::regconfig, "
                f"{_HEADLINE_TEXT}, q.query, :options) AS english) h "
                "ORDER BY s.rank DESC, s.added_at DESC, s.position, s.document_id"
            ),
            {
                "security_id": security_id,
                "document_ids": None if document_ids is None else list(document_ids),
                "query": query,
                "limit": limit,
                "options": text_search.HEADLINE_OPTIONS,
            },
        ).all()
        hits = []
        for row in rows:
            if not _is_media_type(row.media_type):
                raise ValueError(f"Onbekend mediatype in evidence.documents: {row.media_type}")
            hits.append(
                PassageHit(
                    row.document_id,
                    row.filename,
                    row.media_type,
                    row.sha256,
                    row.added_at,
                    row.withdrawn_at,
                    row.position,
                    tuple(FragmentPart(*part) for part in text_search.fragment(row.headline)),
                )
            )
        return PassageSearch(tuple(hits), bool(rows) and rows[0].truncated)

    def passages(self, document_id: UUID) -> tuple[str, ...]:
        rows = self._session.execute(
            text(
                "SELECT text FROM evidence.document_passages WHERE document_id = :id "
                "ORDER BY position"
            ),
            {"id": document_id},
        ).scalars()
        return tuple(rows)

    def lock_text_run(self, document_id: UUID) -> UUID | None:
        return self._session.execute(
            text(
                "SELECT text_run_id FROM evidence.document_extractions "
                "WHERE document_id = :id FOR SHARE"
            ),
            {"id": document_id},
        ).scalar_one_or_none()

    def passage_texts(self, keys: set[tuple[UUID, int]]) -> dict[tuple[UUID, int], str]:
        if not keys:
            return {}
        pairs = list(keys)
        rows = self._session.execute(
            text(
                "SELECT p.document_id, p.position, p.text FROM evidence.document_passages p "
                "JOIN unnest(CAST(:documents AS uuid[]), CAST(:positions AS integer[])) "
                "AS k(document_id, position) "
                "ON k.document_id = p.document_id AND k.position = p.position"
            ),
            {
                "documents": [d for d, _ in pairs],
                "positions": [p for _, p in pairs],
            },
        ).all()
        return {(row.document_id, row.position): row.text for row in rows}

    def start_figure_run(  # noqa: PLR0913, PLR0917 — elke versie is een argument
        self,
        document_id: UUID,
        run_id: UUID,
        provider: FigureProvider,
        catalog_version: int,
        read_version: int,
        now: datetime,
        text_run_id: UUID | None,
    ) -> FigureRun:
        # De aanroeper houdt de exclusieve documentlock, net als bij het vastleggen van een
        # run: een run die daarna afrondt, ziet dat hij is ingehaald.
        self._session.execute(
            text(
                "UPDATE evidence.figure_runs SET status = 'mislukt', finished_at = :now, "
                "reason = 'ingehaald door een nieuwere start' "
                "WHERE document_id = :id AND status = 'bezig'"
            ),
            {"id": document_id, "now": now},
        )
        row = self._session.execute(
            text(
                "INSERT INTO evidence.figure_runs AS f "  # noqa: S608 — vaste tekst
                "(id, document_id, status, started_at, provider, catalog_version, read_version, "
                "text_run_id) VALUES (:run_id, :id, 'bezig', :now, :provider, :catalog_version, "
                ":read_version, :text_run_id) "
                f"RETURNING {_FIGURE_RUN_JSON}"
            ),
            {
                "id": document_id,
                "run_id": run_id,
                "now": now,
                "provider": provider,
                "catalog_version": catalog_version,
                "read_version": read_version,
                "text_run_id": text_run_id,
            },
        ).scalar_one()
        return _to_figure_run(row)

    def interrupt_figure_runs(self, started_before: datetime, now: datetime) -> int:
        rows = self._session.execute(
            text(
                "UPDATE evidence.figure_runs SET status = 'mislukt', finished_at = :now, "
                "reason = 'onderbroken door een herstart' "
                "WHERE status = 'bezig' AND started_at < :before RETURNING id"
            ),
            {"now": now, "before": started_before},
        ).all()
        return len(rows)

    def interrupt_extractions(self, started_before: datetime, now: datetime) -> int:
        return len(
            self._session.execute(
                text("""
                    UPDATE evidence.document_extractions SET status = 'mislukt',
                        finished_at = :now, reason = 'onderbroken door een herstart'
                    WHERE status = 'bezig' AND started_at < :before RETURNING document_id
                """),
                {"now": now, "before": started_before},
            ).all()
        )

    def interrupt_report_searches(self, started_before: datetime, now: datetime) -> int:
        return len(
            self._session.execute(
                text("""
                    UPDATE evidence.report_searches SET status = 'mislukt',
                        finished_at = :now, reason = 'onderbroken door een herstart',
                        candidates = (
                            SELECT coalesce(jsonb_agg(
                                CASE WHEN c ->> 'outcome' = 'wacht' THEN c || jsonb_build_object(
                                    'outcome', 'overgeslagen',
                                'reason', 'onderbroken door een herstart'
                                ) ELSE c END ORDER BY n
                            ), '[]'::jsonb)
                            FROM jsonb_array_elements(candidates) WITH ORDINALITY AS t(c, n)
                        )
                    WHERE status = 'bezig' AND started_at < :before RETURNING id
                """),
                {"now": now, "before": started_before},
            ).all()
        )

    def fail_abandoned_figure_runs(self, run_ids: set[UUID], now: datetime) -> int:
        rows = self._session.execute(
            text(
                "UPDATE evidence.figure_runs SET status = 'mislukt', finished_at = :now, "
                "reason = 'uitkomst niet vastgelegd' "
                "WHERE status = 'bezig' AND id = ANY(:ids) RETURNING id"
            ),
            {"now": now, "ids": list(run_ids)},
        ).all()
        return len(rows)

    def outdated_figures(self, document_id: UUID, run_id: UUID) -> frozenset[UUID]:
        # De catalogus- en leesversie van een waarneming zijn elk de hoogste van haar eigen
        # run en van elke run die haar identiek opnieuw leverde (0024); een run zonder
        # catalogusversie telt als 0. Verouderd is ze als één van beide lager is dan die van
        # de nieuwe run.
        rows = self._session.execute(
            text(
                "SELECT o.id FROM evidence.manual_observations o "
                "JOIN evidence.figure_runs r ON r.id = :run_id "
                "CROSS JOIN LATERAL (SELECT coalesce(max(f.catalog_version), 0) AS catalog, "
                "max(f.read_version) AS read FROM evidence.figure_runs f "
                "WHERE f.id = o.figure_run_id OR f.id IN (SELECT x.run_id "
                "FROM evidence.figure_redeliveries x WHERE x.observation_id = o.id)) v "
                "WHERE o.document_id = :id AND o.figure_run_id IS NOT NULL "
                "AND (v.catalog < r.catalog_version OR v.read < r.read_version)"
            ),
            {"id": document_id, "run_id": run_id},
        ).scalars()
        return frozenset(rows)

    def redeliver_figure(  # noqa: PLR0913, PLR0917 — de levering blijft expliciet
        self,
        observation_id: UUID,
        run_id: UUID,
        position: int,
        cells: tuple[FigureEvidenceCell, ...],
        reason: str,
        line: str,
    ) -> None:
        self._session.execute(
            text(
                "INSERT INTO evidence.figure_redeliveries (observation_id, run_id, position, "
                "cells, reason, line) VALUES (:observation_id, :run_id, :position, "
                "CAST(:cells AS jsonb), :reason, :line) ON CONFLICT DO NOTHING"
            ),
            {
                "observation_id": observation_id,
                "run_id": run_id,
                "position": position,
                "line": line,
                "cells": _cells_json(cells),
                "reason": reason,
            },
        )

    def figure_run_versions(
        self, security_id: UUID
    ) -> frozenset[tuple[UUID, str, int | None, int]]:
        rows = self._session.execute(
            text(
                "SELECT f.document_id, f.status, f.catalog_version, f.read_version "
                "FROM evidence.figure_runs f "
                "JOIN evidence.documents d ON d.id = f.document_id "
                "WHERE d.security_id = :security_id"
            ),
            {"security_id": security_id},
        ).all()
        return frozenset(
            (row.document_id, row.status, row.catalog_version, row.read_version) for row in rows
        )

    def open_figure_run(self, document_id: UUID, run_id: UUID) -> FigureRun | None:
        row = self._session.execute(
            text(
                f"SELECT {_FIGURE_RUN_JSON} FROM evidence.figure_runs f "  # noqa: S608 — vaste tekst
                "WHERE f.id = :run_id AND f.document_id = :id AND f.status = 'bezig' "
                "FOR UPDATE"
            ),
            {"id": document_id, "run_id": run_id},
        ).scalar_one_or_none()
        return None if row is None else _to_figure_run(row)

    def finish_figure_run(self, run: FigureRun) -> FigureRun:
        row = self._session.execute(
            text(
                "UPDATE evidence.figure_runs AS f SET status = :status, "  # noqa: S608 — vaste tekst
                "finished_at = :finished_at, reason = :reason, cli_version = :cli_version, "
                "model = :model, accepted = :accepted, rejected = :rejected, "
                "rejections = :rejections, items = :items "
                f"WHERE id = :id RETURNING {_FIGURE_RUN_JSON}"
            ).bindparams(bindparam("rejections", type_=JSONB)),
            {
                "id": run.id,
                "status": run.status,
                "finished_at": run.finished_at,
                "reason": run.reason,
                "cli_version": run.cli_version,
                "model": run.model,
                "accepted": run.accepted,
                "rejected": run.rejected,
                "rejections": [
                    {
                        "concept": r.concept,
                        "period": r.period,
                        "position": r.position,
                        "reason": r.reason,
                    }
                    for r in run.rejections
                ],
                "items": list(run.items),
            },
        ).scalar_one()
        return _to_figure_run(row)

    def record_ai_turn(self, turn: AiTurn) -> None:
        usage = turn.usage
        self._session.execute(
            text("""
                INSERT INTO evidence.ai_turns (at, kind, security_id, provider, model,
                    input_tokens, cache_read_tokens, cache_write_tokens, output_tokens, cost_usd)
                VALUES (:at, :kind, :security_id, :provider, :model, :input_tokens,
                    :cache_read_tokens, :cache_write_tokens, :output_tokens, :cost_usd)
            """),
            {
                "at": turn.at,
                "kind": turn.kind,
                "security_id": turn.security_id,
                "provider": usage.provider,
                "model": usage.model,
                "input_tokens": usage.input_tokens,
                "cache_read_tokens": usage.cache_read_tokens,
                "cache_write_tokens": usage.cache_write_tokens,
                "output_tokens": usage.output_tokens,
                "cost_usd": usage.cost_usd,
            },
        )

    def ai_turns(self, since: datetime | None) -> tuple[AiTurn, ...]:
        rows = self._session.execute(
            text("""
                SELECT at, kind, security_id, provider, model, input_tokens, cache_read_tokens,
                    cache_write_tokens, output_tokens, cost_usd
                FROM evidence.ai_turns
                WHERE CAST(:since AS timestamptz) IS NULL OR at >= :since
                ORDER BY at, id
            """),
            {"since": since},
        ).all()
        return tuple(
            AiTurn(
                row.at,
                row.kind,
                row.security_id,
                AiUsage(
                    row.provider,
                    row.model,
                    row.input_tokens,
                    row.cache_read_tokens,
                    row.cache_write_tokens,
                    row.output_tokens,
                    row.cost_usd,
                ),
            )
            for row in rows
        )

    def lock_report_searches(self, security_id: UUID) -> None:
        self._session.execute(
            text("SELECT pg_advisory_xact_lock(:space, :key)"),
            {
                "space": _REPORT_SEARCH_LOCK_SPACE,
                "key": int.from_bytes(security_id.bytes[:4], signed=True),
            },
        )

    def report_searches(self, security_id: UUID) -> tuple[ReportSearch, ...]:
        rows = self._session.execute(
            text(
                f"SELECT {_REPORT_SEARCH_COLUMNS} FROM evidence.report_searches "  # noqa: S608
                "WHERE security_id = :security_id ORDER BY started_at, id"
            ),
            {"security_id": security_id},
        ).all()
        return tuple(_to_report_search(row) for row in rows)

    def report_search_periods(self, security_id: UUID) -> dict[str, datetime]:
        rows = self._session.execute(
            text(
                "SELECT p.value ->> 'label' AS label, max(r.started_at) AS searched "
                "FROM evidence.report_searches r, jsonb_array_elements(r.periods) p "
                "WHERE r.security_id = :security_id GROUP BY 1"
            ),
            {"security_id": security_id},
        ).all()
        return {row.label: row.searched for row in rows}

    def start_report_search(self, search: ReportSearch) -> ReportSearch:
        # Onder het slot van `lock_report_searches` en de rijlocks van `open_report_search`:
        # een zoekrun die daarna iets wil vastleggen, ziet dat hij is ingehaald. Een kandidaat
        # die nog wacht, wordt overgeslagen met dezelfde reden.
        self._session.execute(
            text(
                "UPDATE evidence.report_searches SET status = 'mislukt', finished_at = :now, "
                "reason = 'ingehaald door een nieuwere start', candidates = ("
                "SELECT coalesce(jsonb_agg(CASE WHEN c ->> 'outcome' = 'wacht' THEN c || "
                "jsonb_build_object('outcome', 'overgeslagen', "
                "'reason', 'ingehaald door een nieuwere start') ELSE c END ORDER BY n), "
                "'[]'::jsonb) FROM jsonb_array_elements(candidates) WITH ORDINALITY AS t(c, n)) "
                "WHERE security_id = :security_id AND status = 'bezig'"
            ),
            {"security_id": search.security_id, "now": search.started_at},
        )
        row = self._session.execute(
            text(
                f"INSERT INTO evidence.report_searches ({_REPORT_SEARCH_COLUMNS}) "  # noqa: S608 — vaste tekst
                "VALUES (:id, :security_id, :status, :started_at, :provider, :periods, "
                ":finished_at, :reason, :cli_version, :model, :candidates) "
                f"RETURNING {_REPORT_SEARCH_COLUMNS}"
            ).bindparams(bindparam("periods", type_=JSONB), bindparam("candidates", type_=JSONB)),
            _report_search_params(search),
        ).one()
        return _to_report_search(row)

    def open_report_search(self, security_id: UUID, run_id: UUID) -> ReportSearch | None:
        row = self._session.execute(
            text(
                f"SELECT {_REPORT_SEARCH_COLUMNS} FROM evidence.report_searches "  # noqa: S608 — vaste tekst
                "WHERE id = :id AND security_id = :security_id AND status = 'bezig' FOR UPDATE"
            ),
            {"id": run_id, "security_id": security_id},
        ).one_or_none()
        return None if row is None else _to_report_search(row)

    def update_report_search(self, search: ReportSearch) -> ReportSearch:
        row = self._session.execute(
            text(
                "UPDATE evidence.report_searches SET status = :status, "  # noqa: S608 — vaste tekst
                "finished_at = :finished_at, reason = :reason, cli_version = :cli_version, "
                "model = :model, candidates = :candidates "
                f"WHERE id = :id RETURNING {_REPORT_SEARCH_COLUMNS}"
            ).bindparams(bindparam("candidates", type_=JSONB)),
            _report_search_params(search),
        ).one()
        return _to_report_search(row)

    def latest_report_search(self, security_id: UUID) -> ReportSearch | None:
        row = self._session.execute(
            text(
                f"SELECT {_REPORT_SEARCH_COLUMNS} FROM evidence.report_searches "  # noqa: S608 — vaste tekst
                "WHERE security_id = :security_id ORDER BY started_at DESC, id DESC LIMIT 1"
            ),
            {"security_id": security_id},
        ).one_or_none()
        return None if row is None else _to_report_search(row)

    def add_observation(self, observation: ManualObservation) -> ManualObservation:
        disputed, figure = observation.disputed, observation.figure
        self._session.execute(
            text(
                "INSERT INTO evidence.manual_observations (id, company_id, concept, "
                "period_kind, period_label, period_start, period_end, value, unit, currency, "
                "document_id, position, reason, disputed_source, disputed_origin, "
                "disputed_path, disputed_value, recorded_at, figure_run_id, figure_line, "
                "figure_column, figure_shown, figure_scale, figure_cells, validity, citation_id) "
                "VALUES (:id, :company_id, "
                ":concept, :period_kind, :period_label, :period_start, :period_end, :value, "
                ":unit, :currency, :document_id, :position, :reason, :disputed_source, "
                ":disputed_origin, :disputed_path, :disputed_value, :recorded_at, "
                ":figure_run_id, :figure_line, :figure_column, :figure_shown, "
                ":figure_scale, CAST(:figure_cells AS jsonb), :validity, :citation_id)"
            ),
            {
                "id": observation.id,
                "citation_id": observation.citation_id,
                "validity": observation.validity,
                "company_id": observation.company_id,
                "concept": observation.concept,
                "period_kind": observation.period_kind,
                "period_label": observation.period_label,
                "period_start": observation.period_start,
                "period_end": observation.period_end,
                "value": observation.value,
                "unit": observation.unit,
                "currency": observation.currency,
                "document_id": observation.document_id,
                "position": observation.position,
                "reason": observation.reason,
                "disputed_source": None if disputed is None else disputed.source,
                "disputed_origin": None if disputed is None else disputed.origin,
                "disputed_path": None if disputed is None else disputed.source_path,
                "disputed_value": None if disputed is None else disputed.value,
                "recorded_at": observation.recorded_at,
                "figure_run_id": None if figure is None else figure.run_id,
                "figure_line": None if figure is None else figure.line,
                "figure_column": None if figure is None else figure.column,
                "figure_shown": None if figure is None else figure.shown,
                "figure_scale": None if figure is None else figure.scale,
                "figure_cells": None if figure is None else _cells_json(figure.cells),
            },
        )
        stored = self.manual_observation(observation.id)
        if stored is None:
            raise RuntimeError("evidence.manual_observations: toegevoegde rij niet gevonden")
        return stored

    def manual_observation(self, observation_id: UUID) -> ManualObservation | None:
        row = self._session.execute(
            text(
                f"SELECT {_OBSERVATION_COLUMNS} FROM {_OBSERVATIONS} "  # noqa: S608 — vaste tekst
                "WHERE o.id = :id"
            ),
            {"id": observation_id},
        ).one_or_none()
        return None if row is None else _to_observation(row)

    def observation_in_snapshot(self, observation_id: UUID) -> bool:
        return bool(
            self._session.scalar(
                text(
                    "SELECT EXISTS (SELECT 1 FROM evidence.snapshots s, "
                    "jsonb_array_elements(s.snapshot_values) v, "
                    "jsonb_array_elements(coalesce(v->'sources', '[]')) b "
                    "WHERE b->>'source' = 'document' AND b->>'origin' = :id)"
                ),
                {"id": str(observation_id)},
            )
        )

    def currency_observations(self, currency: str) -> list[ManualObservation]:
        rows = self._session.execute(
            text(
                f"SELECT {_OBSERVATION_COLUMNS} FROM {_OBSERVATIONS} "  # noqa: S608 — vaste tekst
                "WHERE o.validity = 'valuta' AND o.currency = :currency "
                "ORDER BY o.recorded_at, o.id"
            ),
            {"currency": currency},
        )
        return [_to_observation(row) for row in rows]

    def currency_documents(self, currency: str) -> list[Document]:
        rows = self._session.execute(
            text(
                f"SELECT {_DOCUMENT_COLUMNS} FROM {_DOCUMENTS} "  # noqa: S608 — vaste tekst
                "WHERE d.validity_currency = :currency ORDER BY d.added_at DESC, d.id"
            ),
            {"currency": currency},
        )
        return [_to_document(row) for row in rows]

    def share_document(self, document_id: UUID, currency: str) -> None:
        self._session.execute(
            text("UPDATE evidence.documents SET validity_currency = :currency WHERE id = :id"),
            {"id": document_id, "currency": currency},
        )

    def manual_observations(self, company_id: UUID) -> list[ManualObservation]:
        rows = self._session.execute(
            text(
                f"SELECT {_OBSERVATION_COLUMNS} FROM {_OBSERVATIONS} "  # noqa: S608 — vaste tekst
                "WHERE o.company_id = :company_id ORDER BY o.recorded_at, o.id"
            ),
            {"company_id": company_id},
        )
        return [_to_observation(row) for row in rows]

    def withdraw_observation(self, observation_id: UUID, reason: str) -> bool:
        # De primaire sleutel laat één intrekking per waarneming toe, ook gelijktijdig.
        row = self._session.execute(
            text(
                "INSERT INTO evidence.observation_withdrawals (observation_id, reason) "
                "VALUES (:id, :reason) ON CONFLICT (observation_id) DO NOTHING "
                "RETURNING observation_id"
            ),
            {"id": observation_id, "reason": reason},
        ).one_or_none()
        return row is not None

    def add_selection(self, selection: Selection) -> None:
        self._session.execute(
            text("""
            INSERT INTO evidence.selections(id, company_id, reference_date, content)
            VALUES (:id,:company,:day,CAST(:content AS jsonb))
        """),
            {
                "id": selection.id,
                "company": selection.company_id,
                "day": selection.reference_date,
                "content": _SELECTION.dump_json(selection).decode(),
            },
        )

    def selection(self, company_id: UUID, selection_id: UUID) -> Selection | None:
        content = self._session.scalar(
            text("""
            SELECT content::text FROM evidence.selections WHERE company_id=:company AND id=:id
        """),
            {"company": company_id, "id": selection_id},
        )
        return None if content is None else _SELECTION.validate_json(content)

    def add_snapshot(self, snapshot: Snapshot) -> SnapshotMade:
        values = [_value_json(value) for value in snapshot.values]
        completeness = _completeness_json(snapshot.completeness, snapshot.rule, snapshot.currency)
        if snapshot.meaning is not None:
            completeness["meaning"] = _MEANING.dump_python(snapshot.meaning, mode="json")
        if snapshot.p0_shares_reason is not None:
            completeness["p0_shares_reason"] = snapshot.p0_shares_reason
        if snapshot.model_scope_reason is not None:
            completeness["model_scope_reason"] = snapshot.model_scope_reason
        if snapshot.year_end_closes is not None:
            completeness["year_end_closes"] = _closes_json(snapshot.year_end_closes)
        if snapshot.calendar is not None:
            completeness["calendar"] = _CALENDAR.dump_python(snapshot.calendar, mode="json")
        if snapshot.analysis is not None:
            completeness["analysis"] = _ANALYSIS.dump_python(snapshot.analysis, mode="json")
        if snapshot.passages is not None:
            completeness["passages"] = _PASSAGES.dump_python(dict(snapshot.passages), mode="json")
        # Een lege lijst kreeg vanaf 0054 een eigen hash. Herken die ook na de
        # overgang naar dezelfde sleutel als vóór 0054, zonder oude rijen te wijzigen.
        content = {
            key: value
            for key, value in completeness.items()
            if value or key not in {"calendar", "passages"}
        }
        if not snapshot.year_end_closes:
            content.pop("year_end_closes", None)
            old_hash = _fingerprint(snapshot, values, content | {"year_end_closes": []})
            existing = self._snapshot_by_hash(snapshot.company_id, old_hash)
            if existing is not None:
                return SnapshotMade(existing, created=False)
        fingerprint = _fingerprint(snapshot, values, content)
        # De unieke sleutel op (onderneming, vingerafdruk) maakt ook gelijktijdig één snapshot.
        with _document_source(InvalidSnapshotError):
            inserted = self._session.execute(
                text(
                    "INSERT INTO evidence.snapshots (id, company_id, reference_date, "
                    "catalog_version, outcome, fingerprint, snapshot_values, completeness, "
                    "recorded_at) VALUES (:id, :company_id, :reference_date, :catalog_version, "
                    ":outcome, :fingerprint, CAST(:snapshot_values AS jsonb), "
                    "CAST(:completeness AS jsonb), :recorded_at) "
                    "ON CONFLICT DO NOTHING RETURNING id"
                ),
                {
                    "id": snapshot.id,
                    "company_id": snapshot.company_id,
                    "reference_date": snapshot.reference_date,
                    "catalog_version": snapshot.catalog_version,
                    "outcome": snapshot.outcome,
                    "fingerprint": fingerprint,
                    "snapshot_values": json.dumps(values, ensure_ascii=False),
                    "completeness": json.dumps(completeness, ensure_ascii=False),
                    "recorded_at": snapshot.recorded_at,
                },
            ).one_or_none()
        stored = self._snapshot_by_hash(snapshot.company_id, fingerprint)
        if stored is None:
            # In 0054 bevatte alleen de selectie de kalender. Bij dezelfde selectie-ID
            # kan daardoor de oude inhoudssleutel afwijken. Vergelijk ook alle bronwaarden.
            stored = self.snapshot(snapshot.id)
            if (
                stored is None
                or stored.calendar is not None
                or stored != replace(snapshot, calendar=None, passages=snapshot.passages or None)
            ):
                raise InvalidSnapshotError("Snapshot-ID hoort niet bij deze selectie")
        return SnapshotMade(stored, created=inserted is not None)

    def _snapshot_by_hash(self, company_id: UUID, fingerprint: str) -> Snapshot | None:
        row = self._session.execute(
            text(
                f"SELECT {_SNAPSHOT_COLUMNS} FROM evidence.snapshots "  # noqa: S608 — vaste tekst
                "WHERE company_id = :company_id AND fingerprint = :fingerprint"
            ),
            {"company_id": company_id, "fingerprint": fingerprint},
        ).one_or_none()
        return None if row is None else _to_snapshot(row)

    def snapshots(self, company_id: UUID) -> list[Snapshot]:
        rows = self._session.execute(
            text(
                f"SELECT {_SNAPSHOT_COLUMNS} FROM evidence.snapshots "  # noqa: S608 — vaste tekst
                "WHERE company_id = :company_id ORDER BY recorded_at, id"
            ),
            {"company_id": company_id},
        )
        return [_to_snapshot(row) for row in rows]

    def snapshot(self, snapshot_id: UUID) -> Snapshot | None:
        row = self._session.execute(
            text(f"SELECT {_SNAPSHOT_COLUMNS} FROM evidence.snapshots WHERE id = :id"),  # noqa: S608 — vaste tekst
            {"id": snapshot_id},
        ).one_or_none()
        return None if row is None else _to_snapshot(row)
