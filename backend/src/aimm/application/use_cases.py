"""Use-cases: bepalen welke publieke operaties samen slagen of falen.

Ze kennen geen HTTP, CLI of sessie; ze krijgen een contextfactory die bij openen een
publieke module-API (`Securities`, `Backups`, `Evidence`) levert binnen één transactie.

Bij notities (F2.2) controleert Application een nieuwe bronverwijzing via Evidence, in een
eigen korte transactie vóór het opslaan; de revisiecontrole bij het opslaan bewaakt de rest.

Bij bevestiging en snapshot (F2.9) bepaalt Application via Securities per bronsoort
de notering (`SourceListings`); Evidence leest zelf de waarden en leidt de bevestiging af.
"""

import logging
import threading
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager, nullcontext, suppress
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time
from decimal import Decimal, InvalidOperation
from typing import Literal, cast
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import TypeAdapter

from aimm.analytics.api import (
    Koersomrekening,
    historische_multiples,
    koers_in_rekenvaluta,
)
from aimm.analytics.contracts import Multiples
from aimm.analytics.run_contracts import (
    Beslisprofiel,
    Json,
    Run,
    RunMade,
    SnapshotGetal,
    SnapshotInvoer,
)
from aimm.analytics.run_contracts import Document as AnalyseDocument
from aimm.analytics.run_output import multipleband, multiples_op_h, multiplewaarde
from aimm.analytics.runs import Runs, ev_posten_ontbreken
from aimm.application.aanbeveling_contracts import Opdrachten
from aimm.application.eerste_analyse_contracts import EersteAnalyseOpdrachten
from aimm.application.evidence import Evidence
from aimm.application.marktimport_contracts import MarktImportTaken
from aimm.backups.api import Backups
from aimm.backups.contracts import BackupJob, BackupOverview
from aimm.equity_intelligence.api import EquityIntelligence, note_references, prepare_note
from aimm.equity_intelligence.contracts import (
    InvalidNoteError,
    Note,
    NoteInput,
    NoteSearch,
    NoteSummary,
    SearchRebuild,
    SourceReference,
)
from aimm.evidence.api import DocumentStorage
from aimm.evidence.api import Evidence as StoredEvidence
from aimm.evidence.contracts import (
    CONTRACT_NOTICE,
    FIGURE_SOURCE_TYPES,
    FX_DATASET,
    PRIMARY_LISTING_OF,
    PROVIDER,
    REPORT_MAX_AGE,
    REPORT_SEARCH_MAX_CANDIDATES,
    REPORT_SEARCH_REASON_MAX_LENGTH,
    AiTurn,
    AiTurnKind,
    AiUsage,
    ConfirmationOverview,
    ConfirmationResult,
    Dataset,
    DatasetContent,
    DatasetStatus,
    Document,
    DocumentActualiteit,
    DocumentAdded,
    DocumentDownload,
    DocumentExtraction,
    DocumentMediaType,
    DocumentNotFoundError,
    DocumentOrigin,
    DocumentPassage,
    DocumentUpload,
    ExtractedText,
    FigureProposal,
    FigureProvider,
    FigureReading,
    FigureRequest,
    FigureRun,
    FiscalPeriod,
    IdentitySearch,
    ImportBusyError,
    ImportRecord,
    ImportResult,
    ImportTarget,
    InstrumentMatch,
    InvalidDeliveryError,
    InvalidDocumentError,
    InvalidSnapshotError,
    ManualObservation,
    MarketConversion,
    MarketSummary,
    MissingProviderIdentifierError,
    ObservationInput,
    OpenPeriod,
    PassageNotFoundError,
    PassageSearch,
    PendingDelivery,
    PreparedDocument,
    ProviderRequest,
    ProviderResponse,
    Quote,
    ReportCandidate,
    ReportCandidateOutcome,
    ReportCandidateResult,
    ReportDataset,
    ReportDelivery,
    ReportFinding,
    ReportImport,
    ReportingIdentifier,
    ReportingPeriod,
    ReportingSourceUnavailableError,
    ReportOutcome,
    ReportPeriod,
    ReportReference,
    ReportsContent,
    ReportSearch,
    ReportSearchRequest,
    ReportsStatus,
    RowWait,
    SearchUnavailableError,
    Selection,
    Snapshot,
    SnapshotCurrency,
    SnapshotMade,
    SnapshotPassage,
    SnapshotSource,
    SnapshotValue,
    SourceListings,
    WebSourceRefusedError,
    WebSourceUnavailableError,
)
from aimm.lokale_tijd import LOKALE_ZONE
from aimm.normalization.api import (
    DocumentReader,
    FigureReader,
    check_snapshot_figure,
    concepts,
    counts_for_analysis,
    document_source,
    is_market_concept,
    market_observation_scope,
    prepare_document,
    prepare_web_document,
    read_in_parts,
    report_refusal,
    report_window,
    select_reports,
    skipped_in,
    snapshot_boekjaren,
    snapshot_overview,
)
from aimm.securities.api import Securities
from aimm.securities.contracts import (
    CreateSecurity,
    FictitiousSecuritySeed,
    InvalidIdentityError,
    ListingNotFoundError,
    ProviderIdentifierInput,
    Security,
    SecurityNotFoundError,
)
from aimm.sources.api import (
    EodhdPort,
    ReportFinder,
    ReportingSource,
    SearchPort,
    WebSource,
    download,
    fetch_dataset,
    fetch_report,
    fetch_sec,
    find_reporting_identity,
    find_reports,
    fx_code,
    lookup_listing_mic,
    primary_listing_request,
    provider_request,
    search_instruments,
    search_reports,
)

type OpenSecurities = Callable[[], AbstractContextManager[Securities]]
type OpenBackups = Callable[[], AbstractContextManager[Backups]]
type OpenEvidence = Callable[[], AbstractContextManager[Evidence]]
type OpenEquityIntelligence = Callable[[], AbstractContextManager[EquityIntelligence]]
# Hoogstens één import tegelijk; geeft ImportBusyError als er al een loopt.
type ImportLock = Callable[[], AbstractContextManager[None]]
type Clock = Callable[[], datetime]
# Alleenrecht op het documentbestand met deze SHA-256; wacht tot het vrij is.
type DocumentFileLock = Callable[[str], AbstractContextManager[None]]
# Marktbegrip en slotkoersvaluta/onderneming, van vóór de schrijftransactie tot na afloop.
type MarktBegripLock = Callable[[str], AbstractContextManager[None]]
# Legt in de transactie van een documentwrite iets mee vast; False draait die write terug.
type DocumentConfirm = Callable[[Evidence, DocumentAdded], bool]


@dataclass(frozen=True, slots=True)
class Dossier:
    """De publieke API's van de dossiermodules binnen één transactie."""

    securities: Securities
    evidence: Evidence
    equity_intelligence: EquityIntelligence
    analytics: Runs
    opdrachten: Opdrachten | None = None
    eerste_analyses: EersteAnalyseOpdrachten | None = None
    marktimports: MarktImportTaken | None = None


type OpenDossier = Callable[[], AbstractContextManager[Dossier]]

_logger = logging.getLogger(__name__)
# De begrensde lengte van URL en periode van een kandidaat in een zoekrun.
_URL_MAX_LENGTH = 2048
_PERIOD_MAX_LENGTH = 100


DEMO_SECURITY = FictitiousSecuritySeed(
    seed_key="aimm-demo",
    company_name="AIMM Demo",
    name="AIMM Demo-aandeel",
    symbol="AIMM-DEMO",
    exchange="DEMO",
    currency="EUR",
)


def list_securities(open_securities: OpenSecurities) -> list[Security]:
    with open_securities() as securities:
        return securities.list_securities()


def get_security(open_securities: OpenSecurities, security_id: UUID) -> Security:
    with open_securities() as securities:
        return securities.get_security(security_id)


def rename_security(open_securities: OpenSecurities, security_id: UUID, name: str) -> Security:
    """Eén transactie; het resultaat komt pas terug na de commit bij het sluiten."""
    with open_securities() as securities:
        return securities.rename_security(security_id, name)


def delete_security(  # noqa: PLR0913, PLR0917 — transacties, slot en bestandsopslag blijven expliciet
    open_dossier: OpenDossier,
    open_evidence: OpenEvidence,
    lock: ImportLock,
    storage: DocumentStorage,
    file_lock: DocumentFileLock,
    security_id: UUID,
) -> None:
    """Verwijder het aandeel met zijn hele dossier; daarna de bestanden die niemand meer gebruikt.

    Onder het importslot (ImportBusyError als er een import loopt) en in één transactie:
    Securities wist identifiers, noteringen, aandeel en onderneming, Analytics de runs,
    daarna Evidence de rijen
    van noteringen, aandeel en onderneming en Equity Intelligence de notities. Een onbekend aandeel
    (SecurityNotFoundError), een onderneming met nog een ander aandeel
    (CompanyHasOtherSecurityError) of een andere fout draait alles terug. Na de commit volgt
    per document het opruimen van het bestand (`remove_unused_file`); mislukt dat, dan blijft
    een wees-bestand achter en blijft het aandeel verwijderd.

    Een schrijfactie die het aandeel al had gelezen en pas na deze commit commit, kan een
    onzichtbare wees-rij achterlaten (keuze 5 van de spec); een import kan dat niet door het slot.
    """
    with lock(), open_dossier() as dossier:
        security = dossier.securities.get_security(security_id)
        # Securities eerst: de Evidence-functie wist alleen de scope die Securities in deze
        # transactie wiste, en de commit faalt als Evidence die niet wiste (migratie 0019).
        dossier.securities.delete_security(security.id)
        dossier.equity_intelligence.delete_analysis_records(security.id)
        dossier.analytics.delete_dossier(security.id)
        files = dossier.evidence.delete_dossier(
            security.company_id, security.id, tuple(listing.id for listing in security.listings)
        )
        dossier.equity_intelligence.delete_security_notes(security.id)
    # Hier is het verwijderen gecommit; niets hierna draait het terug.
    for sha256, storage_ref in files:
        remove_unused_file(
            open_evidence, storage, file_lock, sha256, storage_ref, f"aandeel {security_id}"
        )


def seed_demo_security(open_securities: OpenSecurities) -> Security:
    """Onderneming, effect en notering in één transactie; herhalen wijzigt niets."""
    with open_securities() as securities:
        return securities.ensure_fictitious_security(DEMO_SECURITY)


def backup_overview(open_backups: OpenBackups) -> BackupOverview:
    with open_backups() as backups:
        return backups.overview()


def request_backup(open_backups: OpenBackups) -> BackupJob:
    """Legt de aanvraag vast; de back-updienst voert hem daarna uit."""
    with open_backups() as backups:
        return backups.request_backup()


def request_restore(open_backups: OpenBackups, name: str) -> BackupJob:
    """Legt de herstelaanvraag vast; de dienst maakt eerst een back-up van de huidige stand."""
    with open_backups() as backups:
        return backups.request_restore(name)


def create_security(open_securities: OpenSecurities, request: CreateSecurity) -> Security:
    with open_securities() as securities:
        return securities.create_security(request)


def search_securities(
    search: SearchPort | None, query: str, exchange: str | None = None
) -> list[InstrumentMatch]:
    """Een voorstel voor het aanmaakformulier: één leveranciersrequest, geen transactie of opslag.

    Een ongeldige zoekterm of beurs geeft InvalidSearchQueryError zonder request.
    """
    return search_instruments(search, query, exchange)


def get_listing_mic(provider: EodhdPort | None, code: str) -> str:
    """Vraagt de MIC op bij de leverancier, buiten een transactie en zonder opslag."""
    if provider is None:
        raise SearchUnavailableError
    return lookup_listing_mic(provider, code)


class MissingIsinError(Exception):
    """Het effect heeft geen ISIN; zonder ISIN is er geen rapportage-identiteit te zoeken."""


@dataclass(frozen=True, slots=True)
class ReportingListing:
    """Een notering als doel voor de rapportage-identiteit.

    `existing_code` is een identifier van de rapportagebron die vandaag of later geldt;
    bevestigen vervangt die niet.
    """

    listing_id: UUID
    exchange: str
    symbol: str
    existing_code: str | None


@dataclass(frozen=True, slots=True)
class ReportingIdentitySearch:
    search: IdentitySearch
    listings: tuple[ReportingListing, ...]
    # Eén notering: die; meer: de notering met de geldige EODHD-identifier, anders geen.
    preselected_listing_id: UUID | None


def search_reporting_identity(
    open_securities: OpenSecurities,
    source: ReportingSource,
    security_id: UUID,
    *,
    query: str,
    now: datetime,
) -> ReportingIdentitySearch:
    """Zoek de onderneming bij de rapportagebron: buiten een transactie, slaat niets op.

    Zonder ISIN (MissingIsinError) of met een ongeldige zoekterm (InvalidSearchQueryError)
    volgt geen request; een onbereikbare bron geeft ReportingSourceUnavailableError.
    """
    return _search_reporting_identity(
        get_security(open_securities, security_id), source, query, now
    )


def _search_reporting_identity(
    security: Security, source: ReportingSource, query: str, now: datetime
) -> ReportingIdentitySearch:
    if security.isin is None:
        raise MissingIsinError
    search = find_reporting_identity(source, query, security.isin)
    today = now.date()
    listings = tuple(
        ReportingListing(
            listing.id,
            listing.exchange,
            listing.symbol,
            next(
                (
                    identifier.code
                    for identifier in listing.provider_identifiers
                    if identifier.provider == source.provider
                    and (identifier.valid_until is None or identifier.valid_until >= today)
                ),
                None,
            ),
        )
        for listing in security.listings
    )
    if len(listings) == 1:
        preselected: UUID | None = listings[0].listing_id
    else:
        try:
            preselected = import_target(security, now).listing_id
        except MissingProviderIdentifierError:
            preselected = None
    return ReportingIdentitySearch(search, listings, preselected)


def establish_reporting_identity(
    open_securities: OpenSecurities, source: ReportingSource, security_id: UUID, *, now: datetime
) -> tuple[Literal["confirmed", "without_esef"], Security] | ReportingIdentitySearch:
    security = get_security(open_securities, security_id)
    Securities.require_no_reporting_identity(security, source.provider)
    today = now.date()
    if not Securities.esef_applicable(security.isin):
        return "without_esef", mark_without_esef(open_securities, source, security_id, today=today)

    result = _search_reporting_identity(security, source, security.company_name, now)
    if not any(
        candidate.isin_linked and candidate.has_reports for candidate in result.search.candidates
    ):
        return "without_esef", mark_without_esef(open_securities, source, security_id, today=today)

    preselected, listing_id = result.search.preselected, result.preselected_listing_id
    with open_securities() as securities:
        # Bevestigen kan intussen in een andere transactie zijn uitgevoerd.
        securities.lock_without_reporting_identity(security_id, source.provider)
        if preselected is not None and listing_id is not None:
            candidate = next(c for c in result.search.candidates if c.identifier == preselected)
            return "confirmed", securities.add_provider_identifier(
                security_id,
                listing_id,
                _reporting_identifier(source, preselected, today, candidate.legal_name),
            )
        return result


def mark_without_esef(
    open_securities: OpenSecurities, source: ReportingSource, security_id: UUID, *, today: date
) -> Security:
    with open_securities() as securities:
        return securities.mark_without_esef(security_id, source.provider, today)


def _reporting_identifier(
    source: ReportingSource, identifier: ReportingIdentifier, today: date, legal_name: str | None
) -> ProviderIdentifierInput:
    if identifier.provider != source.provider:
        raise InvalidIdentityError(f"Leverancier: verwacht {source.provider}")
    return ProviderIdentifierInput(
        identifier.provider, identifier.code, today, legal_name=legal_name or None
    )


def confirm_reporting_identity(  # noqa: PLR0913 — de afhankelijkheden blijven expliciet
    open_securities: OpenSecurities,
    source: ReportingSource,
    security_id: UUID,
    *,
    listing_id: UUID,
    identifier: ReportingIdentifier,
    today: date,
    legal_name: str | None = None,
) -> Security:
    """Zet de bevestigde identifier op de doelnotering, geldig vanaf vandaag.

    Eén transactie; het resultaat komt pas terug na de commit bij het sluiten.
    """
    validated = _reporting_identifier(source, identifier, today, legal_name)
    with open_securities() as securities:
        return securities.add_provider_identifier(security_id, listing_id, validated)


def _valid_targets(security: Security, today: datetime, provider: str) -> list[ImportTarget]:
    return [
        ImportTarget(listing.id, identifier.code, listing.currency, listing.quote_unit)
        for listing in security.listings
        for identifier in listing.provider_identifiers
        if identifier.provider == provider
        and identifier.valid_from <= today.date()
        and (identifier.valid_until is None or today.date() <= identifier.valid_until)
    ]


def import_target(security: Security, today: datetime, provider: str = PROVIDER) -> ImportTarget:
    """De notering met een op `today` geldige identifier van `provider`; precies één."""
    targets = _valid_targets(security, today, provider)
    if len(targets) != 1:
        raise MissingProviderIdentifierError(
            f"Effect {security.id} heeft {len(targets)} geldige {provider}-identifiers; "
            "verwacht precies één"
        )
    return targets[0]


def import_eodhd(  # noqa: PLR0913 — de afhankelijkheden blijven expliciet
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    lock: ImportLock,
    provider: EodhdPort | None,
    *,
    security_id: UUID,
    dataset: Dataset,
    force: bool,
    now: datetime,
) -> ImportResult:
    """Importeer de gevraagde dataset. Koersen vult ook bij een actueel slot de
    splitsingsdekking aan onder dezelfde lock, na de eigen transactie.
    Staat de actuele levering onder een oudere normalisatieversie, dan normaliseert Evidence
    haar eerst opnieuw, zonder leveranciersrequest (`Evidence.renormalize`); ook als daarna
    een request volgt, zodat een mislukt request haar niet onder de oude versie laat.

    Noemt een fundamentals-levering een andere hoofdnotering (`General.PrimaryTicker`), dan
    telt de levering van die code, met de eigen code in de importparameters; mislukt zij, dan
    blijft de actuele dataset staan, bij de eerste import de eigen levering.

    Plannen, bewaren en verwerken hebben elk een eigen transactie.
    De request valt buiten de transactie. De lock houdt overlappende imports tegen.
    """
    with open_securities() as securities:
        target = import_target(securities.get_security(security_id), now)
    if provider is None:
        raise MissingProviderIdentifierError("EODHD-sleutel ontbreekt")
    with lock():
        result = _import_dataset(open_evidence, provider, target, dataset, force=force, now=now)
        if dataset == "eod" and result.status.last_success is not None:
            with open_evidence() as evidence:
                supplement = evidence.needs_splits(target.listing_id, retry_incomplete=False)
            if supplement:
                _import_dataset(open_evidence, provider, target, "splits", force=True, now=now)
        return result


def _import_dataset(  # noqa: PLR0913 — zelfde import onder de bestaande lock
    open_evidence: OpenEvidence,
    provider: EodhdPort,
    target: ImportTarget,
    dataset: Dataset,
    *,
    force: bool,
    now: datetime,
) -> ImportResult:
    with open_evidence() as evidence:
        renormalized = evidence.renormalize(target, dataset)
        if not force and not evidence.needs_import(target, dataset, now):
            return ImportResult(renormalized, evidence.status(target.listing_id, dataset, now))
    request = provider_request(dataset, target.code, now.date())
    saved = collect_dataset(open_evidence, provider, target, request)
    *fallback, selected = saved
    for attempt in fallback:
        _process_dataset(open_evidence, attempt)
    record = _process_dataset(open_evidence, selected)
    with open_evidence() as evidence:
        return ImportResult(record, evidence.status(target.listing_id, dataset, now))


def collect_dataset(
    open_evidence: OpenEvidence,
    provider: EodhdPort,
    target: ImportTarget,
    request: ProviderRequest,
) -> tuple[PendingDelivery | ImportRecord, ...]:
    """Bewaar onder het importslot zonder verwerking, bij de eerste import ook de
    eigen fundamentals als terugval voor een afwijkende hoofdnotering."""
    response = fetch_dataset(provider, request)
    primary = primary_listing_request(request, response)
    fallback: PendingDelivery | ImportRecord | None = None
    if primary is not None:
        with open_evidence() as evidence:
            if (
                evidence.status(target.listing_id, "fundamentals", response.fetched_at).last_success
                is None
            ):
                fallback = evidence.save_import(target, request, response)
        primary_response = fetch_dataset(provider, primary)
        parameters = {**primary.parameters, PRIMARY_LISTING_OF: target.code}
        request, response = replace(primary, parameters=parameters), primary_response
        target = replace(target, code=primary.code)
    with open_evidence() as evidence:
        saved = evidence.save_import(target, request, response)
    return (saved,) if fallback is None else (fallback, saved)


def process_delivery(
    open_normalization: OpenEvidence, lock: ImportLock, delivery_id: UUID
) -> ImportRecord | ReportImport:
    """Hervat de oudste open poging uitsluitend uit lokale opslag."""
    with lock(), open_normalization() as evidence:
        return evidence.process_delivery(delivery_id)


def _process_pending(
    open_normalization: OpenEvidence, pending: PendingDelivery
) -> ImportRecord | ReportImport:
    """De bestaande import heeft het importslot al en verwerkt precies deze poging."""
    if pending.record.delivery_id is None:
        raise ValueError("Levering ontbreekt")
    with open_normalization() as evidence:
        return evidence.process_delivery(pending.record.delivery_id, pending.record.id)


def _process_dataset(
    open_evidence: OpenEvidence, saved: PendingDelivery | ImportRecord
) -> ImportRecord:
    if isinstance(saved, ImportRecord):
        return saved
    record = _process_pending(open_evidence, saved)
    if not isinstance(record, ImportRecord):
        raise TypeError("Dataset verwacht")
    return record


def import_exchange_rate(  # noqa: PLR0913 — de afhankelijkheden blijven expliciet
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    lock: ImportLock,
    provider: EodhdPort | None,
    *,
    security_id: UUID,
    now: datetime,
) -> ImportRecord | None:
    """Bij een valutaverschil de dagelijkse wisselkoers van noteringsvaluta naar rekenvaluta
    over 5 jaar tot vandaag (EODHD `{noteringsvaluta}{rekenvaluta}.FOREX`, besluit valuta),
    opgehaald zoals Koersen en vastgelegd bij de slotkoersnotering; telkens een nieuw request.
    None zonder slotkoersnotering, rekenvaluta of valutaverschil. Bewaren en verwerken hebben
    elk een eigen transactie onder de importlock."""
    with open_securities() as securities:
        security = securities.get_security(security_id)
    listings = _source_listings(security, now, strict=False)
    if listings.eodhd is None or listings.currency is None:
        return None
    with open_evidence() as evidence:
        currency = evidence.calculation_currency(listings, now.date()).currency
    if currency is None or currency == listings.currency:
        return None
    if provider is None:
        raise MissingProviderIdentifierError("EODHD-sleutel ontbreekt")
    target = ImportTarget(listings.eodhd, fx_code(f"{listings.currency}{currency}"), currency)
    with lock():
        request = provider_request(FX_DATASET, target.code, now.date())
        (saved,) = collect_dataset(open_evidence, provider, target, request)
        return _process_dataset(open_evidence, saved)


def import_sec_facts(  # noqa: PLR0913 — de afhankelijkheden blijven expliciet
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    lock: ImportLock,
    fetch: Callable[[ProviderRequest], ProviderResponse],
    *,
    security_id: UUID,
    now: datetime,
    force: bool = True,
) -> ImportResult | None:
    """Lees de CIK uit fundamentals en haal één Company Facts-levering op onder het importslot;
    zonder `force` slaat een actuele dataset over."""
    security = get_security(open_securities, security_id)
    listings = _source_listings(security, now, strict=False)
    if listings.eodhd is None:
        return None
    with lock():
        with open_evidence() as evidence:
            cik = evidence.sec_cik(listings)
            status = (
                None
                if cik is None
                else evidence.status(listings.eodhd, "sec", now, provider_code=cik)
            )
        if cik is None:
            return None
        if not force and status is not None and status.freshness == "current":
            return ImportResult(None, status)
        target = ImportTarget(listings.eodhd, cik, listings.currency or "")
        request, response = fetch_sec(fetch, cik)
        with open_evidence() as evidence:
            saved = evidence.save_import(target, request, response)
        record = _process_dataset(open_evidence, saved)
        with open_evidence() as evidence:
            return ImportResult(
                record, evidence.status(target.listing_id, "sec", now, provider_code=cik)
            )


def renormalize_eodhd(  # noqa: PLR0913 — de afhankelijkheden blijven expliciet
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    lock: ImportLock,
    *,
    security_id: UUID,
    dataset: Dataset,
    now: datetime,
) -> ImportResult:
    """Normaliseer alleen de opgeslagen levering opnieuw (`Evidence.renormalize`), ook als
    de dataset verouderd is: nooit een leveranciersrequest en geen sleutel nodig. `record` is
    None als de levering al onder de huidige normalisatieversie staat. Eén transactie."""
    with open_securities() as securities:
        target = import_target(securities.get_security(security_id), now)
    with lock(), open_evidence() as evidence:
        record = evidence.renormalize(target, dataset)
        return ImportResult(record, evidence.status(target.listing_id, dataset, now))


def renormalize_stored(open_evidence: OpenEvidence, lock: ImportLock) -> tuple[int, int, int]:
    """De releasestap vóór de API start (`Evidence.renormalize_stored`): zonder
    leveranciersrequest, onder het importslot, in één transactie. Geeft het aantal opnieuw
    genormaliseerde fundamentals en rapportages en het aantal afgeleide leveringen."""
    with lock(), open_evidence() as evidence:
        return evidence.renormalize_stored()


# De dataset van de gedeponeerde rapportages; ESEF is de eerste implementatie.
_REPORT_DATASET: ReportDataset = "esef"


class ReportNotSelectedError(Exception):
    """De gevraagde rapportage zit niet in de selectie van deze import."""


def collect_report(  # noqa: PLR0913, PLR0917 — de geselecteerde rapportage onder het importslot
    open_evidence: OpenEvidence,
    source: ReportingSource,
    target: ImportTarget,
    reference: ReportReference,
    window: tuple[date, date],
    now: datetime,
) -> PendingDelivery | ReportImport:
    """Haal onder het importslot één rapportage op en commit zonder normalisator."""
    error = report_refusal(reference)
    delivery: ReportDelivery | None = None
    requests = 0
    if error is None:
        requests = 0 if reference.data_location is None else 1
        try:
            delivery = fetch_report(source, reference)
        except (ReportingSourceUnavailableError, InvalidDeliveryError) as failure:
            requests = failure.request_count or requests
            error = str(failure)
    with open_evidence() as evidence:
        return evidence.save_report(
            target,
            reference,
            provider=source.provider,
            dataset=_REPORT_DATASET,
            selection=window,
            delivery=delivery,
            error=error,
            now=now,
            request_count=requests,
        )


def import_reports(  # noqa: PLR0913 — de afhankelijkheden blijven expliciet
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    lock: ImportLock,
    source: ReportingSource,
    *,
    security_id: UUID,
    force: bool,
    report_id: str | None,
    now: datetime,
) -> tuple[ReportOutcome, ...]:
    """Expliciete import van de gedeponeerde rapportages van de laatste vijf boekjaren.

    Eerst altijd "rapportages vinden", zodat een nieuwe rapportage wordt ontdekt; een
    onbereikbaar register geeft ReportingSourceUnavailableError en legt niets vast. Daarna
    per geselecteerde rapportage die niet actueel is (of met `force`) "rapportage ophalen",
    buiten een open transactie, en vastleggen in een eigen transactie. Een fout bij de ene
    rapportage laat de andere en de vorige levering van die rapportage staan; de uitkomst
    per rapportage komt terug. `report_id` beperkt de import tot één rapportage uit de
    selectie (anders ReportNotSelectedError).
    """
    with open_securities() as securities:
        security = securities.get_security(security_id)
    target = import_target(security, now, source.provider)
    listings = _source_listings(security, now, strict=False)
    identifier = ReportingIdentifier(source.provider, target.code)
    dataset = _REPORT_DATASET
    with lock():
        reports = find_reports(source, identifier, *report_window(now.date()))
        with open_evidence() as evidence:
            year_end = evidence.report_year_end(SourceListings(target.listing_id, listings.eodhd))
        selection = select_reports(reports, now.date(), year_end)
        if not selection:
            return ()
        window = (selection[0].period_end, selection[-1].period_end)
        if report_id is not None:
            selection = [report for report in selection if report.source_id == report_id]
            if not selection:
                raise ReportNotSelectedError(report_id)
        outcomes: list[ReportOutcome] = []
        for reference in selection:
            # Een weigering volgens het register gaat vóór de actualiteit: ook een eerder
            # geïmporteerde rapportage met registerfouten is een mislukte import.
            if report_refusal(reference) is None:
                with open_evidence() as evidence:
                    current = evidence.report_current(
                        target.listing_id,
                        dataset,
                        reference.source_id,
                        now,
                        within_selection=year_end is not None,
                    )
                if current and not force:
                    outcomes.append(ReportOutcome(reference, None))
                    continue
            try:
                saved = collect_report(open_evidence, source, target, reference, window, now)
                if isinstance(saved, PendingDelivery):
                    result = _process_pending(open_evidence, saved)
                    if not isinstance(result, ReportImport):
                        raise TypeError("Rapportage verwacht")
                    record = result
                else:
                    record = saved
            except Exception as failure:  # deze rapportage is teruggedraaid; ga door
                _logger.warning(
                    "Rapportage %s niet vastgelegd: %s",
                    reference.source_id,
                    type(failure).__name__,
                )
                outcomes.append(
                    ReportOutcome(reference, None, f"vastleggen mislukt ({type(failure).__name__})")
                )
                continue
            outcomes.append(ReportOutcome(reference, record))
        return tuple(outcomes)


def company_reports(
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    security_id: UUID,
    *,
    listing_id: UUID,
    now: datetime | None = None,
) -> ReportsContent:
    """De actuele selectie van gedeponeerde rapportages van één notering; alleen lokaal."""
    with open_securities() as securities:
        security = securities.get_security(security_id)
    if listing_id not in {listing.id for listing in security.listings}:
        raise ListingNotFoundError
    listings = _source_listings(security, now or datetime.now(UTC), strict=False)
    with open_evidence() as evidence:
        return evidence.reports(listing_id, _REPORT_DATASET, eodhd_listing_id=listings.eodhd)


def company_data(
    open_securities: OpenSecurities, open_evidence: OpenEvidence, security_id: UUID, now: datetime
) -> list[DatasetStatus]:
    """Per notering en dataset de actualiteit; alleen lokale gegevens."""
    with open_securities() as securities:
        security = securities.get_security(security_id)
    with open_evidence() as evidence:
        statuses = evidence.statuses([listing.id for listing in security.listings], now)
        listings = _source_listings(security, now, strict=False)
        cik = evidence.sec_cik(listings)
        if listings.eodhd is not None and cik is not None:
            statuses.append(evidence.status(listings.eodhd, "sec", now, provider_code=cik))
        return statuses


def company_dataset(  # noqa: PLR0913 — de afhankelijkheden blijven expliciet
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    security_id: UUID,
    *,
    listing_id: UUID,
    dataset: Dataset,
    now: datetime,
) -> DatasetContent:
    """De actuele dataset van één notering van het effect; alleen lokale gegevens."""
    with open_securities() as securities:
        security = securities.get_security(security_id)
    if listing_id not in {listing.id for listing in security.listings}:
        raise ListingNotFoundError
    with open_evidence() as evidence:
        return evidence.dataset(listing_id, dataset, now)


def market_summary(
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    security_id: UUID,
    *,
    listing_id: UUID,
    now: datetime,
) -> MarketSummary:
    """Koers en dividend van één notering van het effect; alleen lokale gegevens."""
    with open_securities() as securities:
        security = securities.get_security(security_id)
    if listing_id not in {listing.id for listing in security.listings}:
        raise ListingNotFoundError
    with open_evidence() as evidence:
        return evidence.market_summary(listing_id, now)


def add_document(  # noqa: PLR0913, PLR0917 — transacties en bestandsopslag blijven expliciet
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    storage: DocumentStorage,
    file_lock: DocumentFileLock,
    security_id: UUID,
    upload: DocumentUpload,
    now: datetime,
) -> DocumentAdded:
    """Een document bij een bestaand aandeel; een onbekend aandeel slaat niets op.

    Controleren, hashen en het bestand wegschrijven gebeuren buiten een open transactie;
    de transacties omvatten alleen het opzoeken en het vastleggen van de metadata. Een
    gelijktijdige toevoeging van hetzelfde bestand geeft bij het vastleggen het bestaande
    document. Een nieuw document staat direct op extractie `bezig`; de aanroeper start
    daarna `run_extraction` met de run uit `document.extraction`.

    Opzoeken, wegschrijven en vastleggen gebeuren onder het alleenrecht op dit bestand,
    tot en met de commit: zie `verwijderen.document_verwijderen`.
    """
    with open_securities() as securities:
        securities.get_security(security_id)
    origin = None
    if upload.source_url is not None:
        origin = DocumentOrigin(upload.source_url, upload.source_url, now, None, None)
    return _store_document(
        open_evidence, storage, file_lock, security_id, prepare_document(upload), now, origin
    )


def add_document_from_url(  # noqa: PLR0913, PLR0917 — transacties, bron en opslag blijven expliciet
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    storage: DocumentStorage,
    file_lock: DocumentFileLock,
    web: WebSource,
    security_id: UUID,
    url: str,
    source_type: str,
    source_description: str | None,
    now: datetime,
    confirm: DocumentConfirm | None = None,
) -> DocumentAdded:
    """Een document vanaf één URL bij een bestaand aandeel, met brontype en omschrijving.

    Aandeel en brontype worden eerst gecontroleerd, zodat een ongeldig verzoek niets
    ophaalt. Het ophalen gebeurt buiten elke transactie; daarna volgt het pad van
    `add_document`. Dezelfde inhoud bij dit aandeel geeft het bestaande document, ook als
    het is ingetrokken; brontype, bestandsnaam, charset en intrekking blijven dan gelijk,
    en een nog onbekende gevraagde URL komt erbij als herkomst.

    Met `confirm` loopt die in dezelfde transactie als de write (document of herkomst);
    geeft hij False, dan wordt de write teruggedraaid en volgt `DocumentNotConfirmedError`.
    """
    with open_securities() as securities:
        securities.get_security(security_id)
    document_source(source_type, source_description)
    page = download(web, url)
    document, origin = prepare_web_document(page, source_type, source_description)
    return _store_document(
        open_evidence, storage, file_lock, security_id, document, now, origin, confirm
    )


class DocumentNotConfirmedError(Exception):
    """`confirm` weigerde de write; er is niets vastgelegd."""


def _store_document(  # noqa: PLR0913, PLR0917 — transacties en bestandsopslag blijven expliciet
    open_evidence: OpenEvidence,
    storage: DocumentStorage,
    file_lock: DocumentFileLock,
    security_id: UUID,
    document: PreparedDocument,
    now: datetime,
    origin: DocumentOrigin | None,
    confirm: DocumentConfirm | None = None,
) -> DocumentAdded:
    """Het gedeelde pad van upload en URL: opzoeken, wegschrijven en vastleggen. `confirm`
    loopt in de transactie van de write; zie `add_document_from_url`. Weigert hij na het
    wegschrijven, dan blijft hooguit een wees-bestand achter (aanvaardbaar)."""
    with file_lock(document.sha256):
        with open_evidence() as evidence:
            existing = evidence.find_document(security_id, document.sha256)
            if existing is not None and origin is not None:
                # None als het document intussen is verwijderd: dan wordt het nieuw.
                existing = evidence.add_origin(security_id, existing.id, origin)
            if existing is not None:
                return _confirmed(evidence, DocumentAdded(existing, created=False), confirm)
        storage_ref = storage.store(document)
        with open_evidence() as evidence:
            added = evidence.record_document(security_id, document, storage_ref, now, origin)
            return _confirmed(evidence, added, confirm)


def _confirmed(
    evidence: Evidence, added: DocumentAdded, confirm: DocumentConfirm | None
) -> DocumentAdded:
    """Het document, als `confirm` het in deze transactie goedkeurt; anders volgt een fout
    die de transactie terugdraait."""
    if confirm is not None and not confirm(evidence, added):
        raise DocumentNotConfirmedError
    return added


def remove_unused_file(  # noqa: PLR0913, PLR0917 — transacties en bestandsopslag blijven expliciet
    open_evidence: OpenEvidence,
    storage: DocumentStorage,
    file_lock: DocumentFileLock,
    sha256: str,
    storage_ref: str,
    owner: str,
) -> None:
    """Verwijder na de commit het bestand als geen document het nog gebruikt, onder het
    alleenrecht op die inhoud. Een fout wordt alleen gelogd: dan blijft een wees-bestand."""
    try:
        with file_lock(sha256):
            with open_evidence() as evidence:
                in_use = evidence.file_in_use(sha256, storage_ref)
            if not in_use:
                storage.remove(storage_ref)
    except Exception as error:  # het verwijderde document blijft verwijderd
        _logger.warning(
            "Documentbestand niet opgeruimd na verwijderen (%s): %s",
            owner,
            type(error).__name__,
        )


def list_documents(
    open_securities: OpenSecurities, open_evidence: OpenEvidence, security_id: UUID
) -> list[Document]:
    """De documenten van dit aandeel, nieuwste eerst."""
    with open_securities() as securities:
        securities.get_security(security_id)
    with open_evidence() as evidence:
        return evidence.documents(security_id)


def document_owner(
    open_dossier: OpenDossier,
    security_id: UUID,
    document_id: UUID,
    snapshot_id: UUID | None = None,
) -> UUID:
    """Toegang via een gebruikte snapshotbron of de actuele slotkoersvaluta."""
    with open_dossier() as dossier:
        try:
            security = dossier.securities.get_security(security_id)
        except SecurityNotFoundError:
            raise DocumentNotFoundError from None
        if snapshot_id is not None:
            documents = dossier.evidence.snapshot_documents(security.company_id, snapshot_id)
            document = next((d for d in documents if d.id == document_id), None)
            if document is None:
                raise DocumentNotFoundError
            return document.security_id
        now = datetime.now(UTC)
        return dossier.evidence.document_owner(
            security.id, document_id, _source_listings(security, now, strict=False)
        )


def open_document(
    open_evidence: OpenEvidence, security_id: UUID, document_id: UUID
) -> DocumentDownload:
    """Alleen een document van dit aandeel; de aanroeper sluit de inhoud."""
    with open_evidence() as evidence:
        return evidence.open_document(security_id, document_id)


def set_document_source(
    open_evidence: OpenEvidence,
    security_id: UUID,
    document_id: UUID,
    source_type: str,
    source_description: str | None,
) -> Document:
    """Corrigeer brontype en omschrijving in één transactie; het bestand blijft gelijk.

    Een onbekend aandeel of een document van een ander aandeel geeft niet-gevonden.
    """
    with open_evidence() as evidence:
        return evidence.set_document_source(
            security_id, document_id, source_type, source_description
        )


def start_extraction(
    open_evidence: OpenEvidence, security_id: UUID, document_id: UUID, now: datetime
) -> DocumentExtraction:
    """Zet de extractie in een korte transactie op `bezig`, met een nieuwe run.

    Ook als er al een loopt of het proces wegviel: de laatste start bepaalt de uitkomst.
    Een onbekend aandeel of een document van een ander aandeel geeft niet-gevonden; de
    aanroeper start daarna `run_extraction` met de teruggegeven run.
    """
    with open_evidence() as evidence:
        return evidence.start_extraction(security_id, document_id, now)


def run_extraction(  # noqa: PLR0913, PLR0917 — transacties en extractor blijven expliciet
    open_evidence: OpenEvidence,
    reader: DocumentReader,
    security_id: UUID,
    document_id: UUID,
    run_id: UUID,
    clock: Clock,
) -> DocumentExtraction | None:
    """Lees de tekst en leg de uitkomst vast; None als intussen een nieuwere run startte.

    Lezen en extraheren gebeuren buiten elke transactie; daarna vervangt één korte
    transactie de vorige uitkomst en tekst. Elke fout van de extractie eindigt in
    `mislukt`, zonder documenttekst in de reden.

    Faalt het ophalen of vastleggen (ook de commit), dan is die transactie teruggedraaid
    en legt precies één nieuwe transactie `mislukt` vast, alleen voor deze run. Faalt ook
    die, bijvoorbeeld omdat de database onbereikbaar is, dan komt die fout naar de
    aanroeper en blijft de status `bezig`, net als na een wegvallend proces.
    """
    try:
        with open_evidence() as evidence:
            document, storage_ref = evidence.extraction_source(security_id, document_id)
        try:
            result = reader.extract(document, storage_ref)
        except Exception as error:
            result = ExtractedText(
                "onbekend", None, (), f"onverwachte fout bij het uitlezen ({type(error).__name__})"
            )
        with open_evidence() as evidence:
            return evidence.record_extraction(document_id, run_id, result, clock())
    except Exception as error:
        failure = ExtractedText(
            "onbekend", None, (), f"uitkomst niet vastgelegd ({type(error).__name__})"
        )
        with open_evidence() as evidence:
            return evidence.record_extraction(document_id, run_id, failure, clock())


# --- Cijfers uit documenten (documentcijfers) --------------------------------------------


def start_figure_run(
    open_evidence: OpenEvidence,
    security_id: UUID,
    document_id: UUID,
    provider: FigureProvider,
    now: datetime,
) -> FigureRun:
    """Zet een nieuwe figure-run in een korte transactie op `bezig`, met de provider van de
    lezer; een lopende run is daarmee ingehaald. Een onbekend aandeel of een document van
    een ander aandeel geeft niet-gevonden, een ander brontype dan jaarverslag of
    kwartaalbericht InvalidDocumentError. De aanroeper start daarna `run_figure_run`."""
    with open_evidence() as evidence:
        return evidence.start_figure_run(security_id, document_id, provider, now)


def outdated_figure_documents(open_evidence: OpenEvidence, security_id: UUID) -> tuple[UUID, ...]:
    """Cijfers bijwerken: de verouderde documenten van dit aandeel, in een korte
    leestransactie."""
    with open_evidence() as evidence:
        return evidence.outdated_figure_documents(security_id)


def outdated_html_documents(open_evidence: OpenEvidence, security_id: UUID) -> tuple[UUID, ...]:
    """Cijfers bijwerken: de HTML-documenten van dit aandeel met een oudere uitleesversie, in
    een korte leestransactie (documentketen 3)."""
    with open_evidence() as evidence:
        return evidence.outdated_html_documents(security_id)


def start_outdated_figure_run(
    open_evidence: OpenEvidence,
    security_id: UUID,
    document_id: UUID,
    provider: FigureProvider,
    now: datetime,
) -> FigureRun | None:
    """Cijfers bijwerken: zet in een korte transactie een figure-run op `bezig` voor dit
    document als het nog verouderd is; anders None. De aanroeper draait hem met
    `run_figure_run` voordat hij het volgende document start."""
    with open_evidence() as evidence:
        return evidence.start_outdated_figure_run(security_id, document_id, provider, now)


class FigureRunRecovery:
    """Sluit afgebroken cijferruns uit dit proces af.

    Alleen de worker meldt een afgebroken run, nadat ook het vastleggen van de fout
    mislukte. Wachtende en lopende runs staan dus nooit op de lijst. Afsluiten verandert
    alleen de status van runs die nog op `bezig` staan, zonder nieuwe modelbeurt.
    """

    def __init__(self) -> None:
        self._abandoned: set[UUID] = set()
        self._lock = threading.Lock()

    def abandon(self, run_id: UUID) -> None:
        with self._lock:
            self._abandoned.add(run_id)

    def recover(self, open_evidence: OpenEvidence, now: datetime) -> int:
        with self._lock:
            if not self._abandoned:
                return 0
            with open_evidence() as evidence:
                abandoned = evidence.fail_abandoned_figure_runs(self._abandoned, now)
            self._abandoned.clear()
            return abandoned


# Eén modelbeurt tegelijk in het API-proces. Controleer pas na het wachten of de run
# nog actueel is. De modelbeurt houdt geen databasetransactie open.
_FIGURE_RUNS = threading.Lock()


def run_figure_run(  # noqa: PLR0913, PLR0917 — transacties en lezer blijven expliciet
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    reader: FigureReader,
    security_id: UUID,
    document_id: UUID,
    run_id: UUID,
    clock: Clock,
    *,
    recovery: FigureRunRecovery,
    extra: tuple[tuple[str, str], ...] = (),
) -> FigureRun | None:
    """Lees de cijfers en leg de uitkomst vast; None als intussen een nieuwere run startte.
    `extra` vraagt de combinaties van de broncontrole-opdracht ook als ze bruikbaar zijn.

    De vraag (open vereiste combinaties en paginatekst) komt uit een korte leestransactie;
    een groot document krijgt een modelbeurt per deel (`read_in_parts`);
    de modelbeurten lopen buiten elke transactie; daarna schrijft één transactie de run en
    zijn waarnemingen. Geen leverancier en geen webbron: alleen de lezer spreekt het model
    aan. Elke fout eindigt in `mislukt` zonder waarneming erbij of eraf, zoals bij
    `run_extraction`: faalt het vastleggen, dan legt één nieuwe transactie alleen `mislukt`
    vast; faalt ook die, dan komt de fout naar de aanroeper en wordt het afsluiten uitgesteld.
    """
    with _FIGURE_RUNS:
        request: FigureRequest | None = None
        try:
            with open_securities() as securities:
                security = securities.get_security(security_id)
            listings = _source_listings(security, clock())
            with open_evidence() as evidence:
                found = evidence.figure_request(
                    security.company_id,
                    security_id,
                    document_id,
                    run_id,
                    listings,
                    clock(),
                    security.company_name,
                    extra,
                )
            if isinstance(found, str):
                reading = FigureReading(None, None, reason=found)
            else:
                request = found
                reading = read_in_parts(
                    request,
                    lambda part: _read_figures(reader, part, open_evidence, security_id),
                )
            with open_evidence() as evidence:
                return evidence.record_figure_run(
                    security.company_id,
                    security_id,
                    document_id,
                    run_id,
                    request,
                    reading,
                    clock,
                    listings,
                )
        except Exception as error:
            failure = FigureReading(
                None, None, reason=f"uitkomst niet vastgelegd ({type(error).__name__})"
            )
            try:
                with open_securities() as securities:
                    security = securities.get_security(security_id)
                with open_evidence() as evidence:
                    return evidence.record_figure_run(
                        security.company_id,
                        security_id,
                        document_id,
                        run_id,
                        None,
                        failure,
                        clock,
                        SourceListings(None, None),
                    )
            except Exception:
                recovery.abandon(run_id)
                raise


def read_figures_after_extraction(  # noqa: PLR0913, PLR0917 — transacties en lezer blijven expliciet
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    reader: FigureReader,
    security_id: UUID,
    document_id: UUID,
    extraction: DocumentExtraction | None,
    clock: Clock,
    *,
    recovery: FigureRunRecovery,
) -> FigureRun | None:
    """Na een geslaagde tekstextractie van een jaarverslag of kwartaalbericht start en draait
    een figure-run vanzelf; anders gebeurt niets en komt None terug. Liep er een run toen de
    tekst werd vastgelegd, dan start er geen: die eindigt `mislukt` met "document intussen
    opnieuw uitgelezen" en een nieuwe run start via Cijfers lezen (documentketen 2b)."""
    if extraction is None or extraction.status != "gereed":
        return None
    with open_evidence() as evidence:
        document, _ = evidence.extraction_source(security_id, document_id)
    if document.source_type not in FIGURE_SOURCE_TYPES:
        return None
    with open_evidence() as evidence:
        started = evidence.start_figure_run_unless_running(
            security_id, document_id, reader.provider, clock()
        )
    if started is None:
        return None
    return run_figure_run(
        open_securities,
        open_evidence,
        reader,
        security_id,
        document_id,
        started.id,
        clock,
        recovery=recovery,
    )


def _read_figures(
    reader: FigureReader, request: FigureRequest, open_evidence: OpenEvidence, security_id: UUID
) -> FigureReading:
    """De modelbeurt, met daarna haar verbruik (`record_ai_turn`); zonder open combinatie geen
    beurt. Een onverwachte fout wordt een uitkomst met reden, zonder documenttekst."""
    if not request.questions and not request.texts:
        return FigureReading(None, None)
    try:
        reading = reader.read(request)
    except Exception as error:
        return FigureReading(
            None, None, reason=f"onverwachte fout bij het lezen ({type(error).__name__})"
        )
    record_ai_turn(open_evidence, "cijfers lezen", security_id, reading.usage)
    return reading


def record_ai_turn(
    open_evidence: OpenEvidence, kind: AiTurnKind, security_id: UUID, usage: AiUsage | None
) -> None:
    """Leg het verbruik van één AI-beurt vast, na de beurt, in een eigen korte transactie.
    Zonder uitgevoerde beurt (`usage` None) niets. Mislukt het vastleggen, dan gaat de beurt
    gewoon door: een waarschuwing in het log, zonder vraag of antwoord."""
    if usage is None:
        return
    try:
        with open_evidence() as evidence:
            evidence.record_ai_turn(AiTurn(datetime.now(UTC), kind, security_id, usage))
    except Exception as error:
        _logger.warning("AI-verbruik niet vastgelegd: %s (%s)", kind, type(error).__name__)


@dataclass(frozen=True, slots=True)
class AiUsageTotal:
    """`aimm verbruik`: de beurten van één dag (lokale tijd), soort en provider. Tokens en
    kosten tellen alleen de beurten die ze noemen; `unknown` telt de beurten zonder verbruik.
    `cost_usd` is None als geen enkele beurt kosten noemt (Codex)."""

    day: date
    kind: AiTurnKind
    provider: FigureProvider
    turns: int = 0
    unknown: int = 0
    input_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    output_tokens: int = 0
    cost_usd: Decimal | None = None


def ai_usage(open_evidence: OpenEvidence, since: date | None) -> tuple[AiUsageTotal, ...]:
    """Het verbruik per dag, soort en provider vanaf `since` (lokale tijd; alles zonder), in
    een korte leestransactie; oudste dag eerst."""
    start = None if since is None else datetime.combine(since, time(), LOKALE_ZONE)
    with open_evidence() as evidence:
        turns = evidence.ai_turns(start)
    totals: dict[tuple[date, AiTurnKind, FigureProvider], AiUsageTotal] = {}
    for turn in turns:
        usage = turn.usage
        key = (turn.at.astimezone(LOKALE_ZONE).date(), turn.kind, usage.provider)
        total = totals.get(key) or AiUsageTotal(*key)
        counts = (
            usage.input_tokens,
            usage.cache_read_tokens,
            usage.cache_write_tokens,
            usage.output_tokens,
        )
        totals[key] = replace(
            total,
            turns=total.turns + 1,
            unknown=total.unknown + all(count is None for count in counts),
            input_tokens=total.input_tokens + (usage.input_tokens or 0),
            cache_read_tokens=total.cache_read_tokens + (usage.cache_read_tokens or 0),
            cache_write_tokens=total.cache_write_tokens + (usage.cache_write_tokens or 0),
            output_tokens=total.output_tokens + (usage.output_tokens or 0),
            cost_usd=total.cost_usd
            if usage.cost_usd is None
            else (total.cost_usd or Decimal(0)) + usage.cost_usd,
        )
    return tuple(totals[key] for key in sorted(totals))


def dossier_evidence(open_dossier: OpenDossier) -> OpenEvidence:
    """Evidence uit een eigen dossiertransactie, voor een use-case die alleen het dossier kent."""

    @contextmanager
    def open_evidence() -> Iterator[Evidence]:
        with open_dossier() as dossier:
            yield dossier.evidence

    return open_evidence


# --- Rapporten zoeken (rapporten-zoeken) ------------------------------------------------


@dataclass(frozen=True, slots=True)
class ReportSearchDone:
    """De afgeronde zoekrun (None als hij is ingehaald) en de nieuw toegevoegde documenten,
    elk met zijn extractie `bezig`; de aanroeper start daarna extractie en figure-run."""

    search: ReportSearch | None
    added: tuple[Document, ...]


def start_report_search(  # noqa: PLR0913, PLR0917 — optionele peildatum op de bestaande route
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    security_id: UUID,
    provider: FigureProvider,
    now: datetime,
    reference_date: date | None = None,
) -> ReportSearch:
    """Start een zoekrun in één korte transactie, met de perioden die nu open zijn; een
    lopende zoekrun is daarmee ingehaald. Alleen lokaal lezen. Zonder open periode is de
    zoekrun meteen `gereed`; anders start de aanroeper daarna `run_report_search`."""
    with open_securities() as securities:
        security = securities.get_security(security_id)
    listings = _source_listings(security, now)
    with open_evidence() as evidence:
        return evidence.start_report_search(
            security_id, security.company_id, listings, provider, now, reference_date
        )


def report_search(
    open_securities: OpenSecurities, open_evidence: OpenEvidence, security_id: UUID
) -> ReportSearch | None:
    """De laatst gestarte zoekrun van dit aandeel, als die er is."""
    with open_securities() as securities:
        securities.get_security(security_id)
    with open_evidence() as evidence:
        return evidence.report_search(security_id)


def document_periods(
    open_securities: OpenSecurities, open_evidence: OpenEvidence, security_id: UUID
) -> dict[UUID, tuple[ReportPeriod, ...]]:
    """Per actief document de perioden waarvoor een zoekrun van dit aandeel het vond."""
    with open_securities() as securities:
        securities.get_security(security_id)
    with open_evidence() as evidence:
        return evidence.document_periods(security_id)


def document_actualiteit(
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    security_id: UUID,
    reference_date: date,
) -> DocumentActualiteit:
    """De actualiteit van de documenten van dit aandeel op de peildatum, zonder netwerk."""
    with open_securities() as securities:
        security = securities.get_security(security_id)
    with open_evidence() as evidence:
        return evidence.document_actualiteit(
            security_id, reference_date, _source_listings(security, datetime.now(UTC), strict=False)
        )


def open_report_periods(
    open_securities: OpenSecurities, open_evidence: OpenEvidence, security_id: UUID
) -> tuple[OpenPeriod, ...]:
    """Gevraagde perioden van dit aandeel zonder actief document, met hun laatste kandidaat."""
    with open_securities() as securities:
        securities.get_security(security_id)
    with open_evidence() as evidence:
        return evidence.open_periods(security_id)


def run_report_search(  # noqa: PLR0913, PLR0917 — transacties, bron, opslag en zoekers blijven expliciet
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    storage: DocumentStorage,
    file_lock: DocumentFileLock,
    web: WebSource,
    finders: Sequence[ReportFinder],
    security_id: UUID,
    run_id: UUID,
    clock: Clock,
) -> ReportSearchDone:
    """Vraag de bronnen in volgorde, verwerk hun kandidaten en rond de zoekrun af.

    De eerste bron krijgt de open perioden; elke periode zonder toegevoegd of al aanwezig
    document gaat naar de volgende bron, met alle overgeslagen adressen uitgesloten. De
    kandidaten van een volgende bron komen achter die van de vorige; elke kandidaat legt zijn
    bron vast. Faalt een bron, dan gaat de zoekrun door met de volgende; falen alle gevraagde
    bronnen, dan is hij `mislukt` met hun redenen. `sec` krijgt de CIK uit de opgeslagen
    EODHD-fundamentals.

    Elke beurt en elk ophalen lopen buiten een transactie. Een bron noemt alleen URL's; AIMM
    haalt een kandidaat zelf op via `add_document_from_url`, met het brontype van de
    kandidaat. Direct na een beurt staan haar kandidaten vast met `wacht`. Per kandidaat, in
    volgorde: een te ontleden URL, alleen `https`, een gevraagde periode en een URL
    die bij een document van dit aandeel hoort, wordt `al aanwezig` met dat document;
    overige ongeldige kandidaten worden overgeslagen met reden. Een fout van `WebSource`
    (of een ongeldig document) slaat de kandidaat over met die reden;
    dezelfde inhoud telt als al aanwezig. Per bron worden hooguit
    `REPORT_SEARCH_MAX_CANDIDATES` kandidaten verwerkt; elke volgende krijgt "grens bereikt",
    zonder webrequest.

    Alleen de laatst gestarte zoekrun schrijft: vóór elk ophalen en bij elke uitkomst wordt
    dat gecontroleerd, bij een document in dezelfde transactie als het document en zijn
    uitkomst; een ingehaalde zoekrun stopt zonder verder iets vast te leggen of toe te
    voegen. Een onverwachte fout eindigt in `mislukt`; faalt ook dat vastleggen, dan komt de
    fout naar de aanroeper en blijft de zoekrun `bezig`.
    """
    added: list[Document] = []
    try:
        with open_securities() as securities:
            security = securities.get_security(security_id)
        listings = _source_listings(security, clock(), strict=False)
        with open_evidence() as evidence:
            running = evidence.running_report_search(security_id, run_id)
            cik = evidence.sec_cik(listings)
        if running is None:
            return ReportSearchDone(None, ())
        search, _, excluded = running
        covered: set[str] = set()
        # Adressen die een eerdere bron van deze zoekrun oversloeg: de volgende bron haalt ze
        # niet opnieuw op. Die van een vorige zoekrun staan alleen in de vraag, zoals voorheen.
        skipped: list[str] = []
        failures: list[str] = []
        asked = 0
        cli_version = model = None
        for finder in finders:
            periods = tuple(p for p in search.periods if p.label not in covered)
            if not periods:
                break
            if finder.source == "sec" and cik is None:
                continue  # zonder CIK wordt `sec` niet gevraagd en telt ze niet als bron
            asked += 1
            request = ReportSearchRequest(
                security.company_name,
                security.isin,
                periods,
                tuple(dict.fromkeys((*excluded, *skipped))),
                cik,
            )
            finding = _find_reports(finder, request)
            record_ai_turn(open_evidence, "rapporten zoeken", security_id, finding.usage)
            cli_version = finding.cli_version or cli_version
            model = finding.model or model
            if finding.reason is not None:
                failures.append(f"{finder.source}: {finding.reason}")
                continue
            results = _process_candidates(
                open_securities,
                open_evidence,
                storage,
                file_lock,
                web,
                security_id,
                run_id,
                clock,
                finder.source,
                request,
                frozenset(skipped),
                finding.candidates,
                added,
            )
            # Alleen een actief document dekt een periode; een ingetrokken document niet.
            with open_evidence() as evidence:
                active = {d.id for d in evidence.documents(security_id) if d.withdrawn_at is None}
            covered.update(
                r.period
                for r in results
                if r.outcome in ("toegevoegd", "al aanwezig") and r.document_id in active
            )
            skipped.extend(skipped_in(results))
        with open_evidence() as evidence:
            finished = evidence.finish_report_search(
                security_id,
                run_id,
                cli_version,
                model,
                "; ".join(failures) or None,
                clock(),
                failed=bool(failures) and len(failures) == asked,
            )
        return ReportSearchDone(finished, tuple(added))
    except _SearchOvertakenError:
        return ReportSearchDone(None, tuple(added))
    except Exception as error:
        with open_evidence() as evidence:
            finished = evidence.finish_report_search(
                security_id,
                run_id,
                None,
                None,
                f"uitkomst niet vastgelegd ({type(error).__name__})",
                clock(),
            )
        return ReportSearchDone(finished, tuple(added))


def _process_candidates(  # noqa: PLR0913, PLR0917 — de transacties en bronnen blijven expliciet
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    storage: DocumentStorage,
    file_lock: DocumentFileLock,
    web: WebSource,
    security_id: UUID,
    run_id: UUID,
    clock: Clock,
    source: str,
    request: ReportSearchRequest,
    refused: frozenset[str],
    candidates: tuple[ReportCandidate, ...],
    added: list[Document],
) -> list[ReportCandidateResult]:
    """Leg de kandidaten van één bron vast met `wacht` en verwerk ze in volgorde; geeft hun
    uitkomsten. Een adres dat een eerdere bron van deze zoekrun oversloeg (`refused`), wordt
    overgeslagen zonder webrequest. Een nieuw document komt in `added`."""
    candidates = tuple(replace(c, source=source) for c in candidates)
    _record_waiting(open_evidence, security_id, run_id, candidates)
    asked = {period.label for period in request.periods}
    results: list[ReportCandidateResult] = []
    for candidate in candidates:
        document: DocumentAdded | None = None
        if len(results) >= REPORT_SEARCH_MAX_CANDIDATES:
            result = _candidate_result(
                candidate,
                "grens bereikt",
                f"hooguit {REPORT_SEARCH_MAX_CANDIDATES} kandidaten per bron",
            )
        else:
            known = _known_urls(open_evidence, security_id, run_id)
            refusal = _candidate_refusal(candidate, asked)
            if refusal is None and candidate.url in refused:
                refusal = "adres is eerder overgeslagen"
            if refusal is not None:
                result = _candidate_result(candidate, "overgeslagen", refusal)
            elif candidate.url in known:
                result = _candidate_result(candidate, "al aanwezig", None, known[candidate.url])
            else:
                result, document = _fetch_candidate(
                    lambda url, kind, confirm: add_document_from_url(
                        open_securities,
                        open_evidence,
                        storage,
                        file_lock,
                        web,
                        security_id,
                        url,
                        kind,
                        None,
                        clock(),
                        confirm,
                    ),
                    candidate,
                    security_id,
                    run_id,
                )
        if document is None:
            with open_evidence() as evidence:
                if evidence.record_report_candidate(security_id, run_id, result) is None:
                    raise _SearchOvertakenError
        elif document.created:
            added.append(document.document)
        results.append(result)
    return results


class _SearchOvertakenError(Exception):
    """De zoekrun is ingehaald; hij legt niets meer vast."""


def _record_waiting(
    open_evidence: OpenEvidence,
    security_id: UUID,
    run_id: UUID,
    candidates: tuple[ReportCandidate, ...],
) -> None:
    """Leg alle kandidaten vast met `wacht`, als de zoekrun nog de laatste is."""
    waiting = tuple(_candidate_result(c, "wacht", None) for c in candidates)
    with open_evidence() as evidence:
        if evidence.record_report_candidates(security_id, run_id, waiting) is None:
            raise _SearchOvertakenError


def _known_urls(open_evidence: OpenEvidence, security_id: UUID, run_id: UUID) -> dict[str, UUID]:
    """URL naar document-ID van dit aandeel, als de zoekrun nog de laatste is."""
    with open_evidence() as evidence:
        state = evidence.running_report_search(security_id, run_id)
    if state is None:
        raise _SearchOvertakenError
    return state[1]


def _find_reports(finder: ReportFinder, request: ReportSearchRequest) -> ReportFinding:
    """De zoekbeurt; een onverwachte fout wordt een uitkomst met reden."""
    try:
        return search_reports(finder, request)
    except Exception as error:
        return ReportFinding(
            None, None, reason=f"onverwachte fout bij het zoeken ({type(error).__name__})"
        )


def _fetch_candidate(
    fetch: Callable[[str, str, DocumentConfirm], DocumentAdded],
    candidate: ReportCandidate,
    security_id: UUID,
    run_id: UUID,
) -> tuple[ReportCandidateResult, DocumentAdded | None]:
    """Haal de kandidaat op en voeg hem toe; een fout van de webbron of een ongeldig document
    slaat hem over met die reden, dezelfde inhoud telt als al aanwezig.

    Geeft een document terug, dan is zijn uitkomst al vastgelegd: in dezelfde transactie als
    de write, en alleen als de zoekrun dan nog de laatste is (rijlock tot de commit). Is hij
    tijdens het ophalen ingehaald, dan volgt `_SearchOvertakenError` en is niets vastgelegd.
    """

    def confirm(evidence: Evidence, document: DocumentAdded) -> bool:
        outcome: ReportCandidateOutcome = "toegevoegd" if document.created else "al aanwezig"
        result = _candidate_result(candidate, outcome, None, document.document.id)
        return evidence.record_report_candidate(security_id, run_id, result) is not None

    try:
        document = fetch(candidate.url, candidate.source_type, confirm)
    except DocumentNotConfirmedError as error:
        raise _SearchOvertakenError from error
    except (WebSourceRefusedError, WebSourceUnavailableError, InvalidDocumentError) as error:
        return _candidate_result(candidate, "overgeslagen", str(error)), None
    outcome: ReportCandidateOutcome = "toegevoegd" if document.created else "al aanwezig"
    return _candidate_result(candidate, outcome, None, document.document.id), document


def _candidate_refusal(candidate: ReportCandidate, asked: set[str]) -> str | None:
    """De reden om een kandidaat over te slaan zonder webrequest; None als hij mag."""
    try:
        parts = urlsplit(candidate.url)
        _ = parts.port  # een ongeldige poort faalt pas bij het lezen
    except ValueError:
        return "ongeldige URL"
    if parts.scheme.lower() != "https":
        return "geen https-adres"
    if candidate.period not in asked:
        return f"periode {candidate.period[:40]!r} is niet gevraagd"
    return None


def _candidate_result(
    candidate: ReportCandidate,
    outcome: ReportCandidateOutcome,
    reason: str | None,
    document_id: UUID | None = None,
) -> ReportCandidateResult:
    """De uitkomst met URL en periode in een begrensde lengte; de reden zonder paginatekst."""
    return ReportCandidateResult(
        candidate.url[:_URL_MAX_LENGTH],
        candidate.period[:_PERIOD_MAX_LENGTH],
        outcome,
        None if reason is None else reason[:REPORT_SEARCH_REASON_MAX_LENGTH],
        document_id,
        candidate.source,
    )


def document_passage(
    open_evidence: OpenEvidence, security_id: UUID, document_id: UUID, position: int
) -> DocumentPassage:
    """De tekst van één pagina of passage; ook een ander aandeel geeft niet-gevonden."""
    with open_evidence() as evidence:
        return evidence.passage(security_id, document_id, position)


def search_passages(
    open_securities: OpenSecurities, open_evidence: OpenEvidence, security_id: UUID, term: str
) -> PassageSearch:
    """Zoek in de uitgelezen tekst van de documenten van dit aandeel; alleen lokaal."""
    with open_securities() as securities:
        security = securities.get_security(security_id)
    now = datetime.now(UTC)
    with open_evidence() as evidence:
        return evidence.search_passages(
            security_id, term, _source_listings(security, now, strict=False)
        )


# --- Boekjaren en bevestiging (F2.9): alleen lokaal -------------------------------------


def _source_target(security: Security, now: datetime, provider: str) -> ImportTarget | None:
    """De notering van deze bron zoals bij de import; None als het effect er geen heeft.

    Meer dan één geldige identifier geeft MissingProviderIdentifierError: geen willekeurige
    keuze.
    """
    if not _valid_targets(security, now, provider):
        return None
    return import_target(security, now, provider)


@dataclass(frozen=True, slots=True)
class ConfirmationView:
    """`overview` is het overzicht voor het dossier, met de vereiste combinaties op de datum
    van vandaag.
    `waits` zegt per (begrip, kalenderlabel) waarop een regel zonder documentwaarde wacht.
    `locations` geeft per waarneming de positie die haar link opent, of None als haar tekst
    niet meer te vinden is (documentketen 2b)."""

    security: Security
    calendar: tuple[FiscalPeriod, ...]
    result: ConfirmationResult
    missing: tuple[str, ...]
    overview: ConfirmationOverview
    waits: dict[tuple[str, str], RowWait]
    locations: dict[UUID, int | None]


def _source_listings(
    security: Security,
    now: datetime,
    *,
    strict: bool = True,
    reference_date: date | None = None,
) -> SourceListings:
    """Per bronsoort de notering zoals bij de import; Evidence leest daar zelf de waarden."""
    esef = _source_target(security, now, _REPORT_DATASET)
    try:
        close_day = (
            now if reference_date is None else datetime.combine(reference_date, now.timetz())
        )
        eodhd = _source_target(security, close_day, PROVIDER)
    except MissingProviderIdentifierError:
        if strict:
            raise
        eodhd = None
    return SourceListings(
        None if esef is None else esef.listing_id,
        None if eodhd is None else eodhd.listing_id,
        None if eodhd is None else eodhd.currency,
        Decimal(1) if eodhd is None else eodhd.quote_unit,
    )


def confirmation(
    open_securities: OpenSecurities, open_evidence: OpenEvidence, security_id: UUID, now: datetime
) -> ConfirmationView:
    """Per begrip en periode de bronwaarden en de waarde die telt (besluit D2); alleen
    lokaal lezen.

    Evidence leidt de bevestiging af uit de noteringen per bronsoort; niets wordt opgeslagen.
    `missing` noemt de bronnen zonder geldige identifier.
    """
    with open_securities() as securities:
        security = securities.get_security(security_id)
    listings = _source_listings(security, now, strict=False)
    with open_evidence() as evidence:
        state = evidence.confirmation(security.company_id, listings, now)
        waits = evidence.row_waits(security_id, state.overview)
        locations = evidence.observation_locations(
            [
                *(v.observation for r in state.overview.rows for v in r.values if v.observation),
                *(o for r in state.overview.rows for o in r.withdrawn),
            ]
        )
    missing = tuple(
        source
        for source, listing in ((_REPORT_DATASET, listings.esef), (PROVIDER, listings.eodhd))
        if listing is None
    )
    return ConfirmationView(
        security,
        state.calendar,
        state.result,
        missing,
        state.overview,
        waits,
        locations,
    )


def observation_locations(
    open_evidence: OpenEvidence, observations: tuple[ManualObservation, ...]
) -> tuple[int | None, ...]:
    """Per waarneming, op volgorde, de positie die haar link opent (documentketen 2b), in een
    korte leestransactie."""
    with open_evidence() as evidence:
        found = evidence.observation_locations(observations)
    return tuple(found[o.id] for o in observations)


# --- Handmatige waarneming met documentvindplaats (F2.9): alleen lokaal -----------------


def record_observation(  # noqa: PLR0913 — optionele peildatum voor de slotkoersnotering
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    security_id: UUID,
    observation: ObservationInput,
    now: datetime,
    *,
    marktbegrip_lock: MarktBegripLock,
    reference_date: date | None = None,
    market_listings: SourceListings | None = None,
) -> ManualObservation:
    """Leg een handmatige waarneming vast voor de onderneming van het effect.

    Eén transactie, onder een gedeelde lock op het document. Bij een correctie leest
    Evidence in die transactie de actuele ESEF- en EODHD-waarden van de noteringen voor de
    betwiste waarde; geen leverancier of register.
    Ongeldig geeft InvalidObservationError en legt niets vast.
    Marktwaarnemingen delen de sessielock met import; verkrijg die vóór de
    schrijftransactie en geef haar pas na commit of rollback vrij.
    """
    with open_securities() as securities:
        security = securities.get_security(security_id)
    market = is_market_concept(observation.concept)
    listings = market_listings or _source_listings(
        security,
        now,
        strict=observation.corrects is not None and not market,
        reference_date=reference_date,
    )
    currency = None
    if market:
        with open_evidence() as evidence:
            currency = evidence.calculation_currency(listings, now.date()).currency
    scope = market_observation_scope(observation.concept, security.company_id, currency)
    with (
        nullcontext() if scope is None else marktbegrip_lock(scope),
        open_evidence() as evidence,
    ):
        return evidence.record_observation(
            security.company_id, security.id, observation, now, listings
        )


def withdraw_observation(
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    security_id: UUID,
    observation_id: UUID,
    reason: str,
) -> ManualObservation:
    """Trek een waarneming van de onderneming van het effect in, met reden; niets wordt
    gewist. Eén transactie; ongeldig geeft InvalidObservationError."""
    with open_securities() as securities:
        security = securities.get_security(security_id)
    now = datetime.now(UTC)
    with open_evidence() as evidence:
        return evidence.withdraw_observation(
            security.company_id,
            observation_id,
            reason,
            _source_listings(security, now, strict=False),
        )


# --- Snapshot (F2.9): alleen lokaal -------------------------------------------------------


def refresh_snapshot(  # noqa: PLR0913 — expliciete afhankelijkheden van HTTP en CLI
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    lock: ImportLock,
    provider: EodhdPort | None,
    sec_fetch: Callable[[ProviderRequest], ProviderResponse],
    *,
    security_id: UUID,
    reference_date: date | None,
    now: datetime,
) -> SnapshotMade:
    import_before_snapshot(
        open_securities, open_evidence, lock, provider, sec_fetch, security_id=security_id, now=now
    )
    # Het vastlegmoment ligt na de afzonderlijke importtransacties.
    return make_snapshot(
        open_securities, open_evidence, security_id, reference_date, datetime.now(UTC)
    )


def import_before_snapshot(  # noqa: PLR0913 — de afhankelijkheden blijven expliciet
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    lock: ImportLock,
    provider: EodhdPort | None,
    sec_fetch: Callable[[ProviderRequest], ProviderResponse],
    *,
    security_id: UUID,
    now: datetime,
) -> None:
    """Importeer vóór "Snapshot maken" alleen verouderde of afwezige `eod`, `fundamentals` en
    `sec` (bugfix snapshot-op-actuele-bedrijfsdata), elk in een eigen transactie. Een import die
    niet kan (geen sleutel, identifier of CIK, of een lopende import) slaat het snapshot niet
    over; een mislukte request staat als import geregistreerd."""
    for dataset in ("eod", "fundamentals"):
        with suppress(MissingProviderIdentifierError, ImportBusyError):
            import_eodhd(
                open_securities,
                open_evidence,
                lock,
                provider,
                security_id=security_id,
                dataset=dataset,
                force=False,
                now=now,
            )
    with suppress(ImportBusyError):
        import_sec_facts(
            open_securities,
            open_evidence,
            lock,
            sec_fetch,
            security_id=security_id,
            now=now,
            force=False,
        )


@contextmanager
def _selection(
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    security_id: UUID,
    reference_date: date | None,
    now: datetime,
) -> Iterator[tuple[Evidence, Selection]]:
    """Gebruik de actuele importnotering, ook voor koersen van vóór de ingangsdatum."""
    with open_securities() as securities:
        security = securities.get_security(security_id)
    listings = _source_listings(security, now, strict=False)
    with open_evidence() as evidence:
        yield (
            evidence,
            evidence.prepare_selection(
                security.company_id, reference_date or now.date(), now, listings
            ),
        )


def prepare_selection(
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    security_id: UUID,
    reference_date: date | None,
    now: datetime,
) -> Selection:
    """Normaliseer alleen de opgeslagen invoer, zonder snapshot of leveranciersverzoek."""
    with _selection(open_securities, open_evidence, security_id, reference_date, now) as (
        _,
        selection,
    ):
        return selection


def make_snapshot(
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    security_id: UUID,
    reference_date: date | None,
    now: datetime,
) -> SnapshotMade:
    """Bewaar selectie en snapshot samen. Bij gelijke inhoud blijft het snapshot gelijk."""
    with _selection(open_securities, open_evidence, security_id, reference_date, now) as (
        evidence,
        selection,
    ):
        return _freeze(evidence, selection.company_id, selection.id)


def freeze_selection(
    open_evidence: Callable[[], AbstractContextManager[StoredEvidence]],
    company_id: UUID,
    selection_id: UUID,
) -> SnapshotMade:
    """Leg een eerdere selectie zelfstandig vast, zonder Securities of bronadapter."""
    with open_evidence() as evidence:
        return _freeze(evidence, company_id, selection_id)


def _freeze(evidence: StoredEvidence, company_id: UUID, selection_id: UUID) -> SnapshotMade:
    stored = evidence.selection(company_id, selection_id)
    if stored is None:
        raise InvalidSnapshotError(f"Selectie {selection_id} ontbreekt bij deze onderneming")
    return evidence.freeze_selection(stored)


def snapshots(
    open_securities: OpenSecurities, open_evidence: OpenEvidence, security_id: UUID
) -> tuple[Snapshot, ...]:
    """De snapshots van de onderneming van het effect, oudste eerst."""
    with open_securities() as securities:
        company_id = securities.get_security(security_id).company_id
    with open_evidence() as evidence:
        return evidence.snapshots(company_id)


def snapshot(
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    security_id: UUID,
    snapshot_id: UUID,
) -> Snapshot:
    """Eén snapshot van de onderneming van het effect; anders InvalidSnapshotError."""
    with open_securities() as securities:
        company_id = securities.get_security(security_id).company_id
    with open_evidence() as evidence:
        return evidence.snapshot(company_id, snapshot_id)


def snapshot_locations(open_evidence: OpenEvidence, snapshot: Snapshot) -> dict[Quote, int | None]:
    """De vindplaats van elke documentbron met tekst (documentketen 2b), in een korte
    leestransactie."""
    with open_evidence() as evidence:
        return evidence.source_locations(snapshot)


def _analysewaarde(waarde: SnapshotValue) -> SnapshotGetal:
    periode: AnalyseDocument | None = None
    if waarde.period is not None:
        periode = {
            "kind": waarde.period.kind,
            "label": waarde.period.label,
            "start": waarde.period.start.isoformat(),
            "end": waarde.period.end.isoformat(),
        }
    bronnen: list[Json] = [
        {
            "bron": bron.source,
            "oorsprong": bron.origin,
            "vindplaats": bron.source_path,
            "waarde": bron.value,
            "datum": None if bron.on_date is None else bron.on_date.isoformat(),
            **({"beschikbaar": bron.available_on.isoformat()} if bron.available_on else {}),
        }
        for bron in waarde.sources
    ]
    handelsdatums = {bron.on_date for bron in waarde.sources if bron.on_date is not None}
    herkomst: AnalyseDocument = {
        "eenheid": waarde.unit,
        "valuta": waarde.currency,
        "oorsprong": waarde.origin,
        **({"regel": waarde.formula} if waarde.formula else {}),
        "bronnen": bronnen,
    }
    if waarde.choice_id is not None:
        herkomst["keuze"] = str(waarde.choice_id)
        herkomst["keuzereden"] = waarde.choice_reason
    return SnapshotGetal(
        "vrije_kasstroom_onderneming"
        if waarde.concept == "vrije_kasstroom_ahold"
        else waarde.concept,
        periode,
        waarde.on_date,
        waarde.value,
        waarde.unit,
        herkomst,
        next(iter(handelsdatums)) if len(handelsdatums) == 1 else None,
    )


def analyse_run(  # noqa: PLR0913 — effect, snapshot en herkomst blijven expliciet
    open_dossier: OpenDossier,
    aannames: AnalyseDocument,
    *,
    effect_id: UUID | None = None,
    snapshot_id: UUID | None = None,
    ouder_id: UUID | None = None,
    eerste_analyse_id: UUID | None = None,
) -> RunMade:
    """Lees identiteit en snapshot en bewaar de run via `maak_run` in één transactie."""
    with open_dossier() as dossier:
        ouder = None if ouder_id is None else dossier.analytics.toon(ouder_id)
        if ouder is not None:
            effect_id = ouder.effect_id
            snapshot_id = snapshot_id or ouder.snapshot_id
        if effect_id is None or snapshot_id is None:
            raise ValueError("Een run vereist een effect en snapshot")
        security = dossier.securities.get_security(effect_id)
        bron = dossier.evidence.snapshot(security.company_id, snapshot_id)
        return maak_run(
            dossier, security, bron, ouder, aannames, eerste_analyse_id=eerste_analyse_id
        )


def maak_run(  # noqa: PLR0913 — de aanvraag blijft expliciet
    dossier: Dossier,
    security: Security,
    bron: Snapshot,
    ouder: Run | None,
    aannames: AnalyseDocument | None = None,
    *,
    eerste_analyse_id: UUID | None = None,
    kansen: Mapping[str, Decimal] | None = None,
    normen: Mapping[str, Decimal | None] | None = None,
    reden: str | None = None,
) -> RunMade:
    """De ene route naar een run, voor CLI, Eerste analyse en het Analyse-formulier: toets de
    slotkoers, lees het snapshot als invoer en laat Analytics de run bewaren. Zonder aannames
    is de run de snapshotvariant van `ouder`, met eventueel eigen kansen, normen en reden.
    Een weigering is een ValueError en slaat niets op; de aanroeper houdt de transactie."""
    weigering = slotkoersweigering(dossier, security, bron)
    if weigering is not None:
        raise ValueError(weigering)
    invoer = snapshot_invoer(dossier, bron)
    bron_aannames = aannames if aannames is not None else (ouder.aannames if ouder else {})
    invoer = met_aanvulbewijs(dossier, security.id, bron, invoer, bron_aannames)
    if aannames is None:
        if ouder is None:
            raise ValueError("Een variant vereist een ouderrun")
        return dossier.analytics.nieuwe_analyse(
            security.id, invoer, ouder, kansen=kansen, normen=normen, reden=reden
        )
    return dossier.analytics.maak(
        security.id, invoer, aannames, ouder, eerste_analyse_id=eerste_analyse_id
    )


WISSELKOERS_ONTBREEKT = "Wisselkoers ontbreekt. Importeer Marktgegevens en maak een nieuw snapshot."


def koers_omgerekend(
    bron: Snapshot, koers: Decimal, valuta: str | None, handelsdag: date | None
) -> tuple[Koersomrekening, AnalyseDocument] | None:
    """Een koers uit dit snapshot in zijn rekenvaluta (Analytics `koers_in_rekenvaluta`, met
    de wisselkoers uit het snapshot), met de herkomst: oorspronkelijke koers, koerseenheid,
    valutapaar, koersdatum, FX-datum en zo nodig de oorzaak. None bij een snapshot van vóór
    spec 11: dat rekent in de valuta van zijn slotkoers, ongewijzigd."""
    snapshotvaluta = bron.currency
    if snapshotvaluta is None:
        return None
    rekenvaluta = snapshotvaluta.calculation.currency
    if valuta is None or handelsdag is None:
        omrekening = Koersomrekening(None, None, "valuta of handelsdag van de koers ontbreekt")
    else:
        omrekening = koers_in_rekenvaluta(
            koers,
            valuta,
            snapshotvaluta.quote_unit,
            handelsdag,
            rekenvaluta,
            {r.on_date: r.rate for r in snapshotvaluta.rates},
        )
    fx = omrekening.wisselkoers is not None and valuta != rekenvaluta
    return omrekening, {
        "oorspronkelijke_koers": koers,
        "koersvaluta": valuta,
        "koerseenheid": snapshotvaluta.quote_unit,
        "koersdatum": None if handelsdag is None else handelsdag.isoformat(),
        "valutapaar": f"{valuta} → {rekenvaluta}",
        "wisselkoers": omrekening.wisselkoers,
        "fx_datum": handelsdag.isoformat() if fx and handelsdag is not None else None,
        # `oorzaak`, geen `reden`: een herkomst met `reden` leest de run als aanname.
        "oorzaak": omrekening.reden,
    }


def _koersgetal(bron: Snapshot, getal: SnapshotGetal) -> SnapshotGetal | None:
    """Een slotkoers als getal in de rekenvaluta; None als zij niet beschikbaar is (dan zet
    geen analyse haar naast waarden in een andere valuta)."""
    gevonden = koers_omgerekend(
        bron, getal.waarde, cast(str | None, getal.herkomst.get("valuta")), getal.handelsdatum
    )
    if gevonden is None:
        return getal
    omrekening, herkomst = gevonden
    if omrekening.waarde is None:
        return None
    berekening = herkomst["fx_datum"] is not None or herkomst["koerseenheid"] != 1
    return replace(
        getal,
        waarde=omrekening.waarde,
        herkomst={
            **getal.herkomst,
            "valuta": cast(SnapshotCurrency, bron.currency).calculation.currency,
            "omrekening": herkomst,
            **({"oorsprong": "afgeleid", "regel": koersformule(herkomst)} if berekening else {}),
        },
    )


def koersformule(omrekening: AnalyseDocument) -> str:
    """De factoren van de opgeslagen P0, ook voor runs van vóór de herkomstlabels."""
    regel = (
        f"{omrekening['oorspronkelijke_koers']} {omrekening['koersvaluta']} "
        f"* koerseenheid {omrekening['koerseenheid']}"
    )
    if omrekening.get("fx_datum"):
        regel += (
            f" * wisselkoers {omrekening['wisselkoers']} "
            f"({omrekening['valutapaar']}, {omrekening['fx_datum']})"
        )
    return regel


def _jaarkoers(bron: Snapshot, koers: SnapshotSource | None, valuta: str | None) -> Json:
    """De slotkoers op een boekjaareinde voor de historische multiples, in de rekenvaluta;
    zonder wisselkoers `slotkoers` None met de reden."""
    document = bronkoers(koers)
    if document is None or koers is None:
        return document
    gevonden = koers_omgerekend(bron, koers.value, valuta, koers.on_date)
    if gevonden is None:
        return document
    omrekening, herkomst = gevonden
    return {**document, "slotkoers": omrekening.waarde, "omrekening": herkomst}


def p0_weigering(bron: Snapshot) -> str | None:
    """`WISSELKOERS_ONTBREEKT` als dit snapshot geen P0 in zijn rekenvaluta heeft: geen
    slotkoers op de peildatum, of geen omrekening (besluit valuta, punt 5); anders None."""
    koers = next(
        (v for v in bron.values if v.concept == "slotkoers" and v.on_date == bron.reference_date),
        None,
    )
    if koers is None:
        return WISSELKOERS_ONTBREEKT
    gevonden = koers_omgerekend(
        bron, koers.value, koers.currency, _analysewaarde(koers).handelsdatum
    )
    if gevonden is None or gevonden[0].waarde is not None:
        return None
    return WISSELKOERS_ONTBREEKT


def met_aanvulbewijs(
    dossier: Dossier,
    effect_id: UUID,
    bron: Snapshot,
    invoer: SnapshotInvoer,
    aannames: AnalyseDocument,
) -> SnapshotInvoer:
    """Toets nieuwe waarden vóór rekenen én opslaan, via de publieke Evidence-API."""
    antwoorden = aannames.get("ontbrekende_invoer")
    if not isinstance(antwoorden, dict):
        return replace(invoer, aanvulbewijs={})
    passages = dossier.evidence.snapshot_passages(effect_id, bron)
    gecontroleerd: dict[str, AnalyseDocument] = {}
    for begrip, item in antwoorden.items():
        if begrip not in invoer.tekorten or not isinstance(item, dict) or "waarde" not in item:
            continue
        fout: str | None = None
        bronbewijs: AnalyseDocument = {}
        try:
            bewijs = item.get("bewijs")
            if not isinstance(bewijs, dict):
                raise ValueError("geen gestructureerd bewijs")
            doel = invoer.tekorten[begrip]
            if "snapshot" in bewijs:
                waarden = invoer.zoek(
                    str(bewijs["snapshot"]),
                    periode=bewijs.get("periode"),
                    datum=str(bewijs["datum"]) if bewijs.get("datum") else None,
                )
                if len(waarden) != 1:
                    raise ValueError("de snapshotverwijzing wijst niet precies één waarde aan")
                getal = waarden[0]
                if (getal.eenheid, getal.herkomst.get("valuta")) != (
                    doel["eenheid"],
                    doel["valuta"],
                ):
                    raise ValueError("de snapshotwaarde heeft een andere eenheid of valuta")
                waarde = getal.waarde
                # Het brongegeven blijft feitelijk; de agent motiveert de overname als aanname.
                bronbewijs = {
                    **bewijs,
                    "bronwaarde": waarde,
                    "bronperiode": getal.periode,
                    "brondatum": getal.datum.isoformat() if getal.datum else None,
                    "herkomst": getal.herkomst,
                    "doel": doel,
                }
            else:
                gecontroleerde_cel = _celbewijs(bron, passages, begrip, doel, bewijs)
                if isinstance(gecontroleerde_cel, str):
                    raise ValueError(gecontroleerde_cel)
                waarde, citaat, revisie = gecontroleerde_cel
                bronbewijs = {**bewijs, "citaat": citaat, "revisie": str(revisie), "doel": doel}
            if waarde != Decimal(str(item["waarde"])):
                raise ValueError("het bewijs levert een andere waarde")
        except (ValueError, KeyError, InvalidOperation) as error:
            fout = str(error)
        gecontroleerd[begrip] = {
            "antwoord": deepcopy(item),
            "fout": fout,
            "bewijs": bronbewijs,
        }
    return replace(invoer, aanvulbewijs=gecontroleerd)


def _celbewijs(
    bron: Snapshot,
    passages: tuple[SnapshotPassage, ...],
    begrip: str,
    doel: AnalyseDocument,
    bewijs: AnalyseDocument,
) -> tuple[Decimal, str, UUID] | str:
    periode = doel["periode"]
    datum = periode.get("end") if isinstance(periode, dict) else doel["datum"]
    voorstel = TypeAdapter(FigureProposal).validate_python(
        {
            **bewijs,
            "concept": begrip,
            "period": str(datum),
            "currency": doel["valuta"],
        }
    )
    document_id = UUID(str(bewijs["document_id"]))
    if voorstel.added:
        raise ValueError("geef één getoonde cel als onderbouwing")
    target = (
        TypeAdapter(ReportingPeriod).validate_python(periode)
        if isinstance(periode, dict)
        else date.fromisoformat(str(doel["datum"]))
    )
    omzetting = TypeAdapter(MarketConversion).validate_python(bewijs.get("conversion", "geen"))
    return check_snapshot_figure(
        bron, passages, document_id, voorstel, target, conversion=omzetting
    )


def snapshot_invoer(dossier: Dossier, bron: Snapshot) -> SnapshotInvoer:
    """Het snapshot als gewone waarden voor de runopslag, met de boekjaarhistorie. Koersen
    staan in de rekenvaluta van het snapshot (besluit valuta, punten 3 en 5)."""
    boekjaren = snapshot_boekjaren(bron)
    koersen = dossier.evidence.snapshot_year_end_closes(bron, tuple(p.end for p in boekjaren))
    p0 = next(
        (v for v in bron.values if v.concept == "slotkoers" and v.on_date == bron.reference_date),
        None,
    )
    koersvaluta = None if p0 is None else p0.currency
    aandelen_redenen = {
        rij.on_date: reden
        for rij in bron.completeness.combinations
        if rij.concept == "aandelen_uitstaand" and rij.status == "ontbrekend"
        for reden in rij.reasons
        if "splitsing" in reden.split()  # "importeer splitsingen" bewijst geen splitsing
    }
    historie: list[AnalyseDocument] = [
        {
            "jaar": periode.label,
            "begin": periode.start.isoformat(),
            "einde": periode.end.isoformat(),
            "koers": _jaarkoers(bron, koersen.get(periode.end), koersvaluta),
            "waarden": {
                "vrije_kasstroom_onderneming" if k == "vrije_kasstroom_ahold" else k: v
                for k, v in _boekjaarwaarden(bron, periode).items()
            },
            "herkomst": {
                waarde.concept: _analysewaarde(waarde).herkomst
                for waarde in bron.values
                if waarde.period == periode
            },
            **(
                {"aandelen_reden": aandelen_redenen[periode.end]}
                if periode.end in aandelen_redenen
                else {}
            ),
        }
        for periode in boekjaren
    ]
    if historie and bron.p0_shares_reason is not None:
        historie[-1]["p0_aandelen_reden"] = bron.p0_shares_reason
    # De oorzaak die Evidence bij een ontbrekende kwartaalopening noemde (spec 33).
    opening_reden = next(
        (
            reden
            for c in bron.completeness.combinations
            if c.concept == "liquide_middelen"
            and c.on_date == bron.reference_date
            and c.status != "beschikbaar"
            for reden in c.reasons
        ),
        None,
    )
    getallen = (
        _analysewaarde(waarde) for waarde in bron.values if counts_for_analysis(bron, waarde)
    )
    overzicht = snapshot_overview(bron)
    invoer = SnapshotInvoer(
        bron.id,
        bron.reference_date,
        tuple(
            getal
            for item in getallen
            if (getal := _koersgetal(bron, item) if item.begrip == "slotkoers" else item)
            is not None
        ),
        boekjaren[-1].end if boekjaren else None,
        tuple(historie),
        opening_reden,
        gereedheid=overzicht.readiness,
        verouderd=overzicht.stale,
        peildatum_aandelen_reden=aandelen_redenen.get(bron.reference_date),
        ttm_redenen={
            row.concept: reason
            for row in bron.completeness.combinations
            if row.on_date == bron.reference_date
            for reason in row.reasons
            if reason.startswith("TTM ontbreekt:")
        },
        contract_melding=next(
            (
                reason
                for row in bron.completeness.combinations
                if row.concept == "contractverplichtingen"
                and boekjaren
                and row.on_date == boekjaren[-1].end
                and row.status != "beschikbaar"
                for reason in row.reasons
                if reason == CONTRACT_NOTICE
            ),
            None,
        ),
    )
    catalogus = {c.key: c for c in concepts()}
    tekorten: dict[str, AnalyseDocument] = {}
    # EV-posten zijn alleen nodig voor een EV/EBITDA-verkoop.
    ev = ev_posten_ontbreken(invoer)
    for begrip, status in (overzicht.readiness | dict.fromkeys(ev, "ontbrekend")).items():
        if status != "ontbrekend" or begrip not in catalogus or begrip == "slotkoers":
            continue
        rij = next(
            (
                r
                for r in bron.completeness.combinations
                if r.concept == begrip and r.obligation == "V"
            ),
            None,
        )
        if rij is not None and not (rij.period or rij.on_date):
            continue
        periode = rij.period if rij else None
        if begrip in ev and boekjaren:
            periode = boekjaren[-1]
        concept = catalogus[begrip]
        tekorten[begrip] = {
            "eenheid": concept.unit,
            "teken": concept.sign,
            "valuta": (bron.currency.calculation.currency if bron.currency else koersvaluta)
            if concept.unit == "bedrag"
            else None,
            "periode": {
                "kind": periode.kind,
                "start": str(periode.start),
                "end": str(periode.end),
                "label": periode.label,
            }
            if periode
            else None,
            "datum": None if periode else str(rij.on_date if rij else bron.reference_date),
        }
    return replace(invoer, tekorten=tekorten)


def slotkoersweigering(dossier: Dossier, security: Security, bron: Snapshot) -> str | None:
    """Waarom het snapshot geen nieuwe analyse van dit aandeel draagt, of None.

    De slotkoers op de peildatum moet uit een levering komen waarvan Evidence de notering
    kent, en die notering moet bij dit aandeel horen (Securities)."""
    noteringen = dossier.evidence.snapshot_close_listings(bron)
    if noteringen is None:
        return "slotkoers: het snapshot heeft geen slotkoers op de peildatum"
    if not noteringen or None in noteringen:
        return "slotkoers: de notering van de slotkoers is niet herleidbaar"
    eigen = {listing.id for listing in security.listings}
    if any(notering not in eigen for notering in noteringen):
        return "slotkoers: de koers hoort bij een notering van een ander aandeel"
    weigering = p0_weigering(bron)
    return None if weigering is None else f"slotkoers: {weigering}"


def lees_beslisprofiel(open_analytics: Callable[[], AbstractContextManager[Runs]]) -> Beslisprofiel:
    with open_analytics() as analytics:
        return analytics.profiel()


def schrijf_beslisprofiel(
    open_analytics: Callable[[], AbstractContextManager[Runs]], profiel: Beslisprofiel
) -> Beslisprofiel:
    with open_analytics() as analytics:
        return analytics.bewaar_profiel(profiel)


def bronkoers(bron: SnapshotSource | None) -> AnalyseDocument | None:
    if bron is None:
        return None
    return {
        "slotkoers": bron.value,
        "bron": bron.source,
        "levering": bron.origin,
        "handelsdatum": bron.on_date.isoformat() if bron.on_date else None,
        "vindplaats": bron.source_path,
    }


def _boekjaarwaarden(snapshot: Snapshot, periode: ReportingPeriod) -> dict[str, Decimal]:
    """De jaarwaarden van `periode` die in een analyse tellen: een bedrag of winst per aandeel
    alleen in de rekenvaluta (`counts_for_analysis`)."""
    telt = [item for item in snapshot.values if counts_for_analysis(snapshot, item)]
    waarden = {item.concept: item.value for item in telt if item.period == periode}
    # Balansposten in het snapshot hebben een standdatum in plaats van een periode.
    for item in telt:
        if item.on_date != periode.end:
            continue
        # De peildatumaandelen kunnen een eerdere kwartaalstand zijn.
        if (
            item.concept == "aandelen_uitstaand"
            and periode.end == snapshot.reference_date
            and any(
                bron.on_date is not None and bron.on_date < periode.end for bron in item.sources
            )
        ):
            continue
        waarden.setdefault(item.concept, item.value)
    return waarden


@dataclass(frozen=True, slots=True)
class Jaarmultiples:
    jaar: str
    koers: SnapshotSource | None
    multiples: Multiples


@dataclass(frozen=True, slots=True)
class Multiplevergelijking:
    historie: tuple[Jaarmultiples, ...]
    kw_band: AnalyseDocument
    ev_band: AnalyseDocument
    laatste_jaar: str | None
    bij_p0: Multiples
    op_h: Multiples


def analyse_multiples(dossier: Dossier, run: Run) -> Multiplevergelijking:
    """Reken de kruistoets bij het tonen met de onveranderlijke snapshotbronnen, met de K/W
    zoals de run haar rekende (`wpa`): alleen voor een run zonder opgeslagen historie."""
    security = dossier.securities.get_security(run.effect_id)
    snapshot = dossier.evidence.snapshot(security.company_id, run.snapshot_id)
    perioden = snapshot_boekjaren(snapshot)
    koersen = dossier.evidence.snapshot_year_end_closes(
        snapshot, tuple(periode.end for periode in perioden)
    )
    historie = []
    jaarwaarden: dict[str, Decimal] = {}
    for periode in perioden:
        jaarwaarden = _boekjaarwaarden(snapshot, periode)
        bron = koersen.get(periode.end)
        multiples = historische_multiples(bron.value if bron else None, jaarwaarden, wpa=True)
        historie.append(Jaarmultiples(periode.label, bron, multiples))
    return Multiplevergelijking(
        historie=tuple(historie),
        kw_band=multipleband(
            [
                (item.jaar, waarde)
                for item in historie
                if (waarde := item.multiples.kw.waarde) is not None
            ]
        ),
        ev_band=multipleband(
            [
                (item.jaar, waarde)
                for item in historie
                if item.multiples.ev_ebitda.status == "bruikbaar"
                and (waarde := item.multiples.ev_ebitda.waarde) is not None
            ]
        ),
        laatste_jaar=perioden[-1].label if perioden else None,
        bij_p0=historische_multiples(
            multiplewaarde(run.opgeloste_invoer, "waarden", "p0"), jaarwaarden, wpa=True
        ),
        op_h=multiples_op_h(
            run.uitvoer,
            cast(AnalyseDocument, run.opgeloste_invoer["waarden"]),
            jaarwaarden,
            wpa=True,
        ),
    )


# --- Notities (F2.2): alleen lokaal -------------------------------------------------------


@dataclass(frozen=True, slots=True)
class NoteSource:
    """Een bronverwijzing met wat Evidence er nu van weet.

    `available` is False als het document of de positie niet meer bestaat; dan zijn
    bestandsnaam en mediatype alleen bekend als het document nog bestaat. `found_position`
    is de positie die de link opent: waar de tekst van het citaat nu staat, bij een bron
    zonder citaat (van vóór documentketen 2b) in een PDF de pagina; None is "citaat ontbreekt".
    """

    document_id: UUID
    position: int
    filename: str | None
    media_type: DocumentMediaType | None
    withdrawn_at: datetime | None
    available: bool
    found_position: int | None = None


@dataclass(frozen=True, slots=True)
class NoteView:
    note: Note
    sources: tuple[NoteSource, ...]


def _cite_new_references(
    open_evidence: OpenEvidence,
    security_id: UUID,
    references: tuple[SourceReference, ...],
    now: datetime,
) -> dict[SourceReference, UUID | None]:
    """Elke nieuwe verwijzing wijst naar een bestaande pagina of passage van een document van
    dit effect (ook een ingetrokken document); anders InvalidNoteError en niets vastgelegd.
    Elke nieuwe verwijzing krijgt in dezelfde transactie een citaat (documentketen 2b), None
    als er geen tekst staat; geeft per verwijzing het citaat-ID."""
    if not references:
        return {}
    citations: dict[SourceReference, UUID | None] = {}
    with open_evidence() as evidence:
        for reference in references:
            try:
                evidence.passage(security_id, reference.document_id, reference.position)
            except DocumentNotFoundError, PassageNotFoundError:
                raise InvalidNoteError(
                    f"Bron {reference.document_id} positie {reference.position} bestaat niet "
                    "bij dit aandeel"
                ) from None
            citations[reference] = evidence.cite_quietly(
                security_id, reference.document_id, reference.position, now
            )
    return citations


def list_notes(
    open_securities: OpenSecurities, open_notes: OpenEquityIntelligence, security_id: UUID
) -> list[NoteSummary]:
    """De notities van dit effect, laatst gewijzigd eerst."""
    with open_securities() as securities:
        securities.get_security(security_id)
    with open_notes() as notes:
        return notes.notes(security_id)


def create_note(  # noqa: PLR0913, PLR0917 — transacties en invoer blijven expliciet
    open_securities: OpenSecurities,
    open_notes: OpenEquityIntelligence,
    open_evidence: OpenEvidence,
    security_id: UUID,
    note: NoteInput,
    now: datetime,
) -> Note:
    """Leg een nieuwe notitie vast met revisie 1; elke bronverwijzing is nieuw."""
    prepared = prepare_note(note)
    with open_securities() as securities:
        securities.get_security(security_id)
    citations = _cite_new_references(open_evidence, security_id, prepared.references, now)
    with open_notes() as notes:
        return notes.create_note(security_id, prepared, now, citations)


def get_note(
    open_notes: OpenEquityIntelligence,
    open_evidence: OpenEvidence,
    security_id: UUID,
    note_id: UUID,
) -> NoteView:
    """De notitie met per bronverwijzing de actuele stand van het document; alleen lezen."""
    with open_notes() as notes:
        note = notes.note(security_id, note_id)
        cited = notes.note_citations(security_id, note_id)
    references = note_references(note)
    if not references:
        return NoteView(note, ())
    sources: list[NoteSource] = []
    with open_evidence() as evidence:
        documents = {d.id: d for d in evidence.documents(security_id)}
        citations = evidence.citations(tuple(c for c in cited.values() if c is not None))
        quotes = {
            r: (r.document_id, r.position, citations[c].text)
            for r, c in cited.items()
            if c in citations
        }
        found = evidence.locate(quotes.values())
        for reference in references:
            document = documents.get(reference.document_id)
            # Met citaat telt de bron zolang het document bestaat: haar tekst kan verschoven
            # zijn (documentketen 2b); zonder citaat zolang de positie bestaat.
            available = document is not None and reference in quotes
            if document is not None and not available:
                try:
                    evidence.passage(security_id, reference.document_id, reference.position)
                    available = True
                except DocumentNotFoundError, PassageNotFoundError:
                    pass
            # Zonder tekst houdt alleen een bron van vóór 2b (zonder rij in `cited`) bij een
            # PDF haar pagina.
            location = None
            if available and document is not None:
                location = (
                    found[quotes[reference]]
                    if reference in quotes
                    else reference.position
                    if document.media_type == "application/pdf" and reference not in cited
                    else None
                )
            sources.append(
                NoteSource(
                    reference.document_id,
                    reference.position,
                    None if document is None else document.filename,
                    None if document is None else document.media_type,
                    None if document is None else document.withdrawn_at,
                    available,
                    location,
                )
            )
    return NoteView(note, tuple(sources))


def update_note(  # noqa: PLR0913, PLR0917 — transacties, revisie en invoer blijven expliciet
    open_notes: OpenEquityIntelligence,
    open_evidence: OpenEvidence,
    security_id: UUID,
    note_id: UUID,
    note: NoteInput,
    expected_revision: int,
    now: datetime,
) -> Note:
    """Vervang titel en inhoud en verhoog de revisie met 1.

    Een andere opgeslagen revisie geeft NoteRevisionConflictError; alleen een verwijzing die
    niet in de opgeslagen revisie stond, moet naar een bestaande pagina of passage wijzen.
    Wijzigt de notitie tussen controle en opslaan, dan weigert het opslaan op de revisie.
    """
    prepared = prepare_note(note)
    with open_notes() as notes:
        new = notes.new_references(security_id, note_id, expected_revision, prepared)
    citations = _cite_new_references(open_evidence, security_id, new, now)
    with open_notes() as notes:
        return notes.update_note(security_id, note_id, expected_revision, prepared, now, citations)


def delete_note(
    open_notes: OpenEquityIntelligence, security_id: UUID, note_id: UUID, expected_revision: int
) -> None:
    """Verwijder definitief bij de verwachte revisie; documenten blijven ongemoeid."""
    with open_notes() as notes:
        notes.delete_note(security_id, note_id, expected_revision)


def search_notes(
    open_securities: OpenSecurities,
    open_notes: OpenEquityIntelligence,
    security_id: UUID,
    term: str,
) -> NoteSearch:
    """Zoek in titel en tekst van de notities van dit effect; alleen lokaal en alleen lezen."""
    with open_securities() as securities:
        securities.get_security(security_id)
    with open_notes() as notes:
        return notes.search_notes(security_id, term)


def rebuild_note_search(open_notes: OpenEquityIntelligence) -> SearchRebuild:
    """Leid de zoektekst van alle notities opnieuw af, in één transactie; inhoud, titel,
    revisie en `updated_at` blijven gelijk."""
    with open_notes() as notes:
        return notes.rebuild_search_text()


def local_reports(
    open_securities: OpenSecurities, open_evidence: OpenEvidence, security_id: UUID, now: datetime
) -> ReportsStatus:
    """Geldige selectie via company_reports, met de lokaal bewaarde laatste pogingen."""
    with open_securities() as securities:
        target = import_target(securities.get_security(security_id), now, "esef")
    content = company_reports(
        open_securities, open_evidence, security_id, listing_id=target.listing_id, now=now
    )
    with open_evidence() as evidence:
        attempts = evidence.report_attempts(target.listing_id)
    return ReportsStatus(
        content.imports,
        content.financials,
        attempts,
        {r.report.source_id: r.fetched_at + REPORT_MAX_AGE for r in content.imports},
    )
