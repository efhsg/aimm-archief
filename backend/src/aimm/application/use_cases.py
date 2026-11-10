"""Use-cases: bepalen welke publieke operaties samen slagen of falen.

Ze kennen geen HTTP, CLI of sessie; ze krijgen een contextfactory die bij openen een
publieke module-API (`Securities`, `Backups`, `Evidence`) levert binnen één transactie.
"""

import logging
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from aimm.backups.api import Backups
from aimm.backups.contracts import BackupJob, BackupOverview
from aimm.evidence.api import (
    DocumentReader,
    DocumentStorage,
    EodhdPort,
    Evidence,
    ReportingSource,
    SearchPort,
    WebSource,
    document_source,
    find_reporting_identity,
    find_reports,
    prepare_document,
    prepare_web_document,
    propose_fiscal_years,
    report_refusal,
    report_window,
    search_instruments,
    select_reports,
)
from aimm.evidence.completeness import (
    CombinationKey,
    confirm,
    current_choices,
    overview,
    with_choices,
)
from aimm.evidence.contracts import (
    PROVIDER,
    Choice,
    ChoiceInput,
    ConfirmationOverview,
    ConfirmationResult,
    CurrentChoice,
    Dataset,
    DatasetContent,
    DatasetStatus,
    Document,
    DocumentAdded,
    DocumentDownload,
    DocumentExtraction,
    DocumentOrigin,
    DocumentPassage,
    DocumentUpload,
    ExtractedText,
    FiscalPeriod,
    FiscalPeriodInput,
    IdentitySearch,
    ImportResult,
    ImportTarget,
    InstrumentMatch,
    InvalidDeliveryError,
    ManualObservation,
    MissingProviderIdentifierError,
    ObservationInput,
    PeriodProposal,
    PreparedDocument,
    ReportDataset,
    ReportDelivery,
    ReportingIdentifier,
    ReportingSourceUnavailableError,
    ReportOutcome,
    ReportsContent,
    Snapshot,
    SnapshotMade,
    SourceValue,
)
from aimm.securities.api import Securities
from aimm.securities.contracts import (
    CreateSecurity,
    FictitiousSecuritySeed,
    InvalidIdentityError,
    ListingNotFoundError,
    ProviderIdentifierInput,
    Security,
)

type OpenSecurities = Callable[[], AbstractContextManager[Securities]]
type OpenBackups = Callable[[], AbstractContextManager[Backups]]
type OpenEvidence = Callable[[], AbstractContextManager[Evidence]]
# Hoogstens één import tegelijk; geeft ImportBusyError als er al een loopt.
type ImportLock = Callable[[], AbstractContextManager[None]]
type Clock = Callable[[], datetime]
# Alleenrecht op het documentbestand met deze SHA-256; wacht tot het vrij is.
type DocumentFileLock = Callable[[str], AbstractContextManager[None]]

_logger = logging.getLogger(__name__)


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


class SearchUnavailableError(Exception):
    """Zoeken bij de leverancier is niet ingesteld (geen sleutel); handmatig invoeren kan wel."""


def search_securities(search: SearchPort | None, query: str) -> list[InstrumentMatch]:
    """Een voorstel voor het aanmaakformulier: één leveranciersrequest, geen transactie of opslag.

    Een ongeldige zoekterm geeft InvalidSearchQueryError zonder request.
    """
    if search is None:
        raise SearchUnavailableError
    return search_instruments(search, query)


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
    with open_securities() as securities:
        security = securities.get_security(security_id)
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


def confirm_reporting_identity(  # noqa: PLR0913 — de afhankelijkheden blijven expliciet
    open_securities: OpenSecurities,
    source: ReportingSource,
    security_id: UUID,
    *,
    listing_id: UUID,
    identifier: ReportingIdentifier,
    today: date,
) -> Security:
    """Zet de bevestigde identifier op de doelnotering, geldig vanaf vandaag.

    Eén transactie; het resultaat komt pas terug na de commit bij het sluiten.
    """
    if identifier.provider != source.provider:
        raise InvalidIdentityError(f"Leverancier: verwacht {source.provider}")
    with open_securities() as securities:
        return securities.add_provider_identifier(
            security_id,
            listing_id,
            ProviderIdentifierInput(identifier.provider, identifier.code, today),
        )


def _valid_targets(security: Security, today: datetime, provider: str) -> list[ImportTarget]:
    return [
        ImportTarget(listing.id, identifier.code, listing.currency)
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
    provider: EodhdPort,
    *,
    security_id: UUID,
    dataset: Dataset,
    force: bool,
    now: datetime,
) -> ImportResult:
    """Expliciete import van één dataset; zonder `force` slaat een actuele dataset over.

    Plannen en vastleggen zijn elk één transactie; de leveranciersrequest valt daartussen,
    buiten een open transactie. De lock houdt overlappende imports tegen.
    """
    with open_securities() as securities:
        target = import_target(securities.get_security(security_id), now)
    with lock():
        with open_evidence() as evidence:
            request = evidence.plan_import(target, dataset, force=force, now=now)
            if request is None:
                return ImportResult(None, evidence.status(target.listing_id, dataset, now))
        response = provider.fetch(request)
        with open_evidence() as evidence:
            record = evidence.record_import(target, request, response)
            # Commit bij het verlaten van deze context, vóór het resultaat terugkomt.
            return ImportResult(record, evidence.status(target.listing_id, dataset, now))


# De dataset van de gedeponeerde rapportages; ESEF is de eerste implementatie.
_REPORT_DATASET: ReportDataset = "esef"


class ReportNotSelectedError(Exception):
    """De gevraagde rapportage zit niet in de selectie van deze import."""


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
        target = import_target(securities.get_security(security_id), now, source.provider)
    identifier = ReportingIdentifier(source.provider, target.code)
    dataset = _REPORT_DATASET
    with lock():
        selection = select_reports(
            find_reports(source, identifier, *report_window(now.date())), now.date()
        )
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
            error = report_refusal(reference)
            if error is None:
                with open_evidence() as evidence:
                    current = evidence.report_current(
                        target.listing_id, dataset, reference.source_id, now
                    )
                if current and not force:
                    outcomes.append(ReportOutcome(reference, None))
                    continue
            delivery: ReportDelivery | None = None
            requests = 0
            if error is None:
                requests = 0 if reference.data_location is None else 1
                try:
                    delivery = source.fetch_report(reference)
                except (ReportingSourceUnavailableError, InvalidDeliveryError) as failure:
                    error = str(failure)
            try:
                with open_evidence() as evidence:
                    record = evidence.record_report(
                        target,
                        reference,
                        provider=source.provider,
                        dataset=dataset,
                        selection=window,
                        delivery=delivery,
                        error=error,
                        now=now,
                        request_count=requests,
                    )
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
) -> ReportsContent:
    """De actuele selectie van gedeponeerde rapportages van één notering; alleen lokaal."""
    with open_securities() as securities:
        security = securities.get_security(security_id)
    if listing_id not in {listing.id for listing in security.listings}:
        raise ListingNotFoundError
    with open_evidence() as evidence:
        return evidence.reports(listing_id, _REPORT_DATASET)


def company_data(
    open_securities: OpenSecurities, open_evidence: OpenEvidence, security_id: UUID, now: datetime
) -> list[DatasetStatus]:
    """Per notering en dataset de actualiteit; alleen lokale gegevens."""
    with open_securities() as securities:
        security = securities.get_security(security_id)
    with open_evidence() as evidence:
        return evidence.statuses([listing.id for listing in security.listings], now)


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
    tot en met de commit: zie `delete_document`.
    """
    with open_securities() as securities:
        securities.get_security(security_id)
    return _store_document(
        open_evidence, storage, file_lock, security_id, prepare_document(upload), now, None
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
) -> DocumentAdded:
    """Een document vanaf één URL bij een bestaand aandeel, met brontype en omschrijving.

    Aandeel en brontype worden eerst gecontroleerd, zodat een ongeldig verzoek niets
    ophaalt. Het ophalen gebeurt buiten elke transactie; daarna volgt het pad van
    `add_document`. Dezelfde inhoud bij dit aandeel geeft het bestaande document, ook als
    het is ingetrokken; brontype, bestandsnaam, charset en intrekking blijven dan gelijk,
    en een nog onbekende gevraagde URL komt erbij als herkomst.
    """
    with open_securities() as securities:
        securities.get_security(security_id)
    document_source(source_type, source_description)
    page = web.fetch(url)
    document, origin = prepare_web_document(page, source_type, source_description)
    return _store_document(open_evidence, storage, file_lock, security_id, document, now, origin)


def _store_document(  # noqa: PLR0913, PLR0917 — transacties en bestandsopslag blijven expliciet
    open_evidence: OpenEvidence,
    storage: DocumentStorage,
    file_lock: DocumentFileLock,
    security_id: UUID,
    document: PreparedDocument,
    now: datetime,
    origin: DocumentOrigin | None,
) -> DocumentAdded:
    """Het gedeelde pad van upload en URL: opzoeken, wegschrijven en vastleggen."""
    with file_lock(document.sha256):
        with open_evidence() as evidence:
            existing = evidence.find_document(security_id, document.sha256)
            if existing is not None and origin is not None:
                # None als het document intussen is verwijderd: dan wordt het nieuw.
                existing = evidence.add_origin(security_id, existing.id, origin)
        if existing is not None:
            return DocumentAdded(existing, created=False)
        storage_ref = storage.store(document)
        with open_evidence() as evidence:
            return evidence.record_document(security_id, document, storage_ref, now, origin)


def delete_document(
    open_evidence: OpenEvidence,
    storage: DocumentStorage,
    file_lock: DocumentFileLock,
    security_id: UUID,
    document_id: UUID,
) -> Document | None:
    """Verwijder een document met zijn extractie en passages in één transactie; daarna,
    buiten die transactie, het bestand als geen enkel document het nog gebruikt. Geeft None.

    Verwijst een handmatige waarneming (ook een ingetrokken) naar het document, dan wordt
    het in plaats daarvan ingetrokken: bestand, extractie en passages blijven, en het
    ingetrokken document komt terug. Dit is de enige plek van die keuze; de verwijzende
    sleutel in de database is het vangnet. Het document blijft tijdens de keuze exclusief
    vergrendeld, zodat een gelijktijdige waarneming wacht of al wordt gezien.

    Een onbekend aandeel, een document van een ander aandeel of een al verwijderd document
    geeft niet-gevonden en wijzigt niets. Na de commit is het document weg, ook als het
    opruimen van het bestand mislukt: dan blijft een wees-bestand achter (aanvaardbaar),
    nooit een document zonder bestand.

    Volgorde bij een gedeeld bestand: controleren en verwijderen gebeuren onder hetzelfde
    alleenrecht als `add_document` voor wegschrijven tot en met de commit. Komt een
    toevoeging van dezelfde inhoud (ook bij een ander aandeel) eerst, dan ziet de controle
    haar document en blijft het bestand staan; komt ze daarna, dan schrijft ze het bestand
    opnieuw weg vóór haar document wordt vastgelegd.
    """
    with open_evidence() as evidence:
        if evidence.document_referenced(security_id, document_id):
            return evidence.withdraw_document(security_id, document_id)
        document, storage_ref = evidence.delete_document(security_id, document_id)
    # Hier is het verwijderen gecommit; niets hierna draait het terug.
    try:
        with file_lock(document.sha256):
            with open_evidence() as evidence:
                in_use = evidence.file_in_use(document.sha256, storage_ref)
            if not in_use:
                storage.remove(storage_ref)
    except Exception as error:  # het verwijderde document blijft verwijderd
        _logger.warning(
            "Documentbestand niet opgeruimd na verwijderen (document %s): %s",
            document_id,
            type(error).__name__,
        )
    return None


def list_documents(
    open_securities: OpenSecurities, open_evidence: OpenEvidence, security_id: UUID
) -> list[Document]:
    """De documenten van dit aandeel, nieuwste eerst."""
    with open_securities() as securities:
        securities.get_security(security_id)
    with open_evidence() as evidence:
        return evidence.documents(security_id)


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


def document_passage(
    open_evidence: OpenEvidence, security_id: UUID, document_id: UUID, position: int
) -> DocumentPassage:
    """De tekst van één pagina of passage; ook een ander aandeel geeft niet-gevonden."""
    with open_evidence() as evidence:
        return evidence.passage(security_id, document_id, position)


# --- Boekjaarkalender en bevestiging (F2.9): alleen lokaal ------------------------------


def _source_target(security: Security, now: datetime, provider: str) -> ImportTarget | None:
    """De notering van deze bron zoals bij de import; None als het effect er geen heeft.

    Meer dan één geldige identifier geeft MissingProviderIdentifierError: geen willekeurige
    keuze.
    """
    if not _valid_targets(security, now, provider):
        return None
    return import_target(security, now, provider)


@dataclass(frozen=True, slots=True)
class CalendarView:
    """De actuele kalender van de onderneming van het effect, met voorstellen uit ESEF.

    `missing` noemt de bronnen waarvoor het effect geen geldige identifier heeft.
    """

    security: Security
    calendar: tuple[FiscalPeriod, ...]
    proposals: tuple[PeriodProposal, ...]
    missing: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ConfirmationView:
    """`choices` is per combinatie de actuele keuze, ook als die is vervallen. `overview` is
    het overzicht voor het dossier, met de vereiste combinaties op de datum van vandaag."""

    security: Security
    calendar: tuple[FiscalPeriod, ...]
    result: ConfirmationResult
    missing: tuple[str, ...]
    choices: dict[CombinationKey, CurrentChoice]
    overview: ConfirmationOverview


def fiscal_calendar(
    open_securities: OpenSecurities, open_evidence: OpenEvidence, security_id: UUID, now: datetime
) -> CalendarView:
    """De kalender en de jaarperioden uit de actuele ESEF-selectie die er nog niet in staan."""
    with open_securities() as securities:
        security = securities.get_security(security_id)
    esef = _source_target(security, now, _REPORT_DATASET)
    with open_evidence() as evidence:
        calendar = evidence.fiscal_calendar(security.company_id)
        financials = (
            evidence.reports(esef.listing_id, _REPORT_DATASET).financials
            if esef is not None
            else ()
        )
    missing = () if esef is not None else (_REPORT_DATASET,)
    return CalendarView(security, calendar, propose_fiscal_years(calendar, financials), missing)


def record_fiscal_period(
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    security_id: UUID,
    period: FiscalPeriodInput,
) -> FiscalPeriod:
    """Leg een periode vast in de kalender van de onderneming van het effect.

    Eén transactie; een ongeldige periode geeft InvalidFiscalPeriodError en legt niets vast.
    """
    with open_securities() as securities:
        company_id = securities.get_security(security_id).company_id
    with open_evidence() as evidence:
        return evidence.record_fiscal_period(company_id, period)


def _provider_values(
    evidence: Evidence, targets: dict[str, ImportTarget | None], now: datetime
) -> list[SourceValue]:
    """De actuele ESEF-selectie en EODHD-fundamentals als invoer voor de bevestiging."""
    values: list[SourceValue] = []
    esef = targets[_REPORT_DATASET]
    if esef is not None:
        values += [
            SourceValue("esef", financial.report_id or "?", financial)
            for financial in evidence.reports(esef.listing_id, _REPORT_DATASET).financials
        ]
    eodhd = targets[PROVIDER]
    if eodhd is not None:
        content = evidence.dataset(eodhd.listing_id, "fundamentals", now)
        success = content.status.last_success
        origin = str(success.delivery_id) if success is not None else "?"
        values += [
            SourceValue("eodhd", origin, financial) for financial in content.facts.financials
        ]
    return values


def _provider_targets(security: Security, now: datetime) -> dict[str, ImportTarget | None]:
    return {source: _source_target(security, now, source) for source in (_REPORT_DATASET, PROVIDER)}


def confirmation(
    open_securities: OpenSecurities, open_evidence: OpenEvidence, security_id: UUID, now: datetime
) -> ConfirmationView:
    """Per begrip en periode of ESEF, EODHD en documenten dezelfde waarde geven; alleen
    lokaal lezen.

    De documentwaarden zijn de niet-ingetrokken handmatige waarnemingen van de onderneming
    van het effect. De uitkomst wordt elke keer opnieuw berekend; niets wordt gekozen of
    opgeslagen. De keuzes staan ernaast: een import verandert ze niet, en een bronwaarde die
    afwijkt van de gekozen waarde maakt de combinatie een conflict.
    """
    with open_securities() as securities:
        security = securities.get_security(security_id)
    targets = _provider_targets(security, now)
    with open_evidence() as evidence:
        calendar = evidence.fiscal_calendar(security.company_id)
        values = _provider_values(evidence, targets, now)
        manual = evidence.manual_observations(security.company_id)
        choices = evidence.choices(security.company_id)
    missing = tuple(source for source, target in targets.items() if target is None)
    current = current_choices(choices, manual)
    result = with_choices(confirm(calendar, values, manual), current)
    return ConfirmationView(
        security,
        calendar,
        result,
        missing,
        current,
        overview(calendar, result, manual, choices, current, reference_date=now.date()),
    )


# --- Handmatige waarneming met documentvindplaats (F2.9): alleen lokaal -----------------


def record_observation(
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    security_id: UUID,
    observation: ObservationInput,
    now: datetime,
) -> ManualObservation:
    """Leg een handmatige waarneming vast voor de onderneming van het effect.

    Eén transactie, onder een gedeelde lock op het document. Bij een correctie leest de
    transactie de actuele ESEF- en EODHD-waarden voor de betwiste waarde; geen leverancier
    of register. Ongeldig geeft InvalidObservationError en legt niets vast.
    """
    with open_securities() as securities:
        security = securities.get_security(security_id)
    targets = None if observation.corrects is None else _provider_targets(security, now)
    with open_evidence() as evidence:
        values = () if targets is None else _provider_values(evidence, targets, now)
        return evidence.record_observation(
            security.company_id, security.id, observation, now, values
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
        company_id = securities.get_security(security_id).company_id
    with open_evidence() as evidence:
        return evidence.withdraw_observation(company_id, observation_id, reason)


# --- Keuze en snapshot (F2.9): alleen lokaal ---------------------------------------------


def record_choice(
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    security_id: UUID,
    choice: ChoiceInput,
    now: datetime,
) -> Choice:
    """Leg een keuze vast voor de onderneming van het effect.

    Eén transactie, die de actuele ESEF- en EODHD-waarden en de handmatige waarnemingen
    leest; geen leverancier of register. Ongeldig geeft InvalidChoiceError en legt niets vast.
    """
    with open_securities() as securities:
        security = securities.get_security(security_id)
    targets = _provider_targets(security, now)
    with open_evidence() as evidence:
        values = _provider_values(evidence, targets, now)
        return evidence.record_choice(security.company_id, choice, now, values)


def withdraw_choice(
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    security_id: UUID,
    choice_id: UUID,
    reason: str,
) -> Choice:
    """Trek een keuze van de onderneming van het effect in, met reden; niets wordt gewist.
    Eén transactie; ongeldig geeft InvalidChoiceError."""
    with open_securities() as securities:
        company_id = securities.get_security(security_id).company_id
    with open_evidence() as evidence:
        return evidence.withdraw_choice(company_id, choice_id, reason)


def make_snapshot(
    open_securities: OpenSecurities,
    open_evidence: OpenEvidence,
    security_id: UUID,
    reference_date: date | None,
    now: datetime,
) -> SnapshotMade:
    """Maak een snapshot voor de onderneming van het effect; zonder peildatum vandaag.

    Eén transactie die keuzes en bevestiging leest en alleen het snapshot schrijft; geen
    leverancier of register. Dezelfde inhoud geeft het bestaande snapshot.
    """
    with open_securities() as securities:
        security = securities.get_security(security_id)
    targets = _provider_targets(security, now)
    with open_evidence() as evidence:
        values = _provider_values(evidence, targets, now)
        return evidence.make_snapshot(
            security.company_id, reference_date or now.date(), now, values
        )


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
