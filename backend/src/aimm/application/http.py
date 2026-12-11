"""HTTP-transport: toegang, invoer valideren, use-cases aanroepen, resultaten en fouten vertalen."""

import json
import logging
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator, Mapping
from contextlib import asynccontextmanager, contextmanager
from contextvars import ContextVar
from dataclasses import asdict
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Annotated, Any, BinaryIO, Literal
from urllib.parse import quote, urlsplit
from uuid import UUID, uuid4

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    FastAPI,
    HTTPException,
    Path,
    Query,
    Request,
    Response,
)
from fastapi.concurrency import run_in_threadpool
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.security import APIKeyCookie, HTTPAuthorizationCredentials, HTTPBearer
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    SecretStr,
    StrictInt,
    StrictStr,
    StringConstraints,
    field_validator,
    model_validator,
)
from sqlalchemy.exc import OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError

from aimm.analytics.run_contracts import Beslisprofiel, RunBronOntbreektError
from aimm.application import (
    aanbevelingsopdracht,
    activiteit,
    analysis_decisions,
    analysis_read,
    broncontrole_opdracht,
    eerste_analyse,
    marktgegevens,
    nieuwe_analyse,
    rapport,
    use_cases,
    verwijderen,
)
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht
from aimm.application.auth import issue_session_token, key_matches, session_token_valid
from aimm.application.bootstrap import Runtime, eodhd_client, instrument_search
from aimm.application.config import (
    API_KEY_MIN_LENGTH,
    AuthSettings,
    ConfigurationError,
    Settings,
    load_ai_settings,
    load_auth_settings,
    load_contact,
    load_report_sources,
    load_search_settings,
    load_settings,
)
from aimm.application.eerste_analyse_contracts import (
    EersteAnalyseOpdracht,
    EersteAnalyseStand,
    EersteAnalyseStart,
    Horizon,
)
from aimm.application.marktimport_contracts import MarktImportStand, MarktImportTaak
from aimm.application.prompts import Prompt, prompts
from aimm.backups.contracts import (
    BACKUP_NAME_PATTERN,
    BackupBusyError,
    BackupFile,
    BackupJob,
    BackupJobKind,
    BackupJobStatus,
    BackupNotFoundError,
    BackupSchemaReason,
)
from aimm.equity_intelligence.contracts import (
    AnalysisRecordNotFoundError,
    Beslissing,
    BeslissingInput,
    InvalidNoteError,
    InvalidNoteTermError,
    Keuze,
    Note,
    NoteInput,
    NoteNotFoundError,
    NoteRevisionConflictError,
)
from aimm.evidence.api import search_exchanges
from aimm.evidence.contracts import (
    DOCUMENT_MAX_BYTES,
    DOCUMENT_MEDIA_TYPES,
    DOCUMENT_SOURCE_DESCRIPTION_MAX_LENGTH,
    SOURCE_RULE,
    WEB_URL_MAX_LENGTH,
    CalendarGap,
    CapitalAction,
    Choice,
    ChoiceInput,
    CombinationResult,
    CompletenessOutcome,
    Dataset,
    DatasetStatus,
    DisputableSource,
    DisputedValue,
    Document,
    DocumentActualiteit,
    DocumentFileUnavailableError,
    DocumentMediaType,
    DocumentNotFoundError,
    DocumentSourceType,
    DocumentUpload,
    ExtractionStatus,
    FigureProvider,
    FigureRunStatus,
    FilingCheck,
    FinancialPeriodKind,
    FiscalPeriod,
    IdentityCandidate,
    ImportBusyError,
    InstrumentMatch,
    InvalidChoiceError,
    InvalidDocumentError,
    InvalidObservationError,
    InvalidPassageTermError,
    InvalidSearchQueryError,
    InvalidSnapshotError,
    ManualObservation,
    MarketSummary,
    MissingProviderIdentifierError,
    ObservationInput,
    OpenPeriod,
    OverviewRow,
    OverviewStatus,
    PassageNotFoundError,
    PriceObservation,
    Quote,
    ReportCandidateOutcome,
    ReportingIdentifier,
    ReportingPeriod,
    ReportingSourceUnavailableError,
    ReportOutcome,
    ReportPeriod,
    ReportSearch,
    ReportSearchStatus,
    ReportsStatus,
    RowWait,
    RowWaitKind,
    SearchExchange,
    SearchFailedError,
    SearchUnavailableError,
    Snapshot,
    SnapshotOrigin,
    SnapshotSource,
    SourceKind,
    SourceRule,
    WebSourceRefusedError,
    WebSourceUnavailableError,
)
from aimm.securities.api import Securities
from aimm.securities.contracts import (
    SECURITY_NAME_MAX_LENGTH,
    CompanyHasOtherSecurityError,
    CreateSecurity,
    DuplicateIdentityError,
    InvalidIdentityError,
    InvalidSecurityNameError,
    Listing,
    ListingInput,
    ListingNotFoundError,
    ProviderIdentifierInput,
    Security,
    SecurityNotFoundError,
)

logger = logging.getLogger("aimm.http")

_request_id: ContextVar[str] = ContextVar("request_id", default="-")


class _RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = _request_id.get()
        return True


def _configure_logging(level: str) -> None:
    handler = logging.StreamHandler()
    handler.addFilter(_RequestIdFilter())
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s [%(request_id)s] %(message)s")
    )
    app_logger = logging.getLogger("aimm")
    app_logger.handlers = [handler]
    app_logger.setLevel(level)
    app_logger.propagate = False


class SecurityResponse(BaseModel):
    id: UUID
    name: str
    symbol: str
    exchange: str
    currency: str
    is_fictitious: bool

    company_id: UUID
    company_name: str
    isin: str | None
    share_class: str | None
    listings: tuple[Listing, ...]
    without_esef_on: date | None
    esef_applicable: bool

    @classmethod
    def from_contract(cls, security: Security) -> SecurityResponse:
        return cls.model_validate(
            {**asdict(security), "esef_applicable": Securities.esef_applicable(security.isin)}
        )


class ProviderIdentifierRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: StrictStr
    code: StrictStr
    valid_from: date
    valid_until: date | None = None


class ListingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    exchange: StrictStr
    symbol: StrictStr
    currency: StrictStr
    quote_unit: Decimal
    provider_identifiers: list[ProviderIdentifierRequest] = []


class CreateSecurityRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    company_name: StrictStr
    name: StrictStr
    isin: StrictStr
    share_class: StrictStr
    listings: list[ListingRequest]

    def to_contract(self) -> CreateSecurity:
        return CreateSecurity(
            company_name=self.company_name,
            name=self.name,
            isin=self.isin,
            share_class=self.share_class,
            listings=tuple(
                ListingInput(
                    exchange=listing.exchange,
                    symbol=listing.symbol,
                    currency=listing.currency,
                    quote_unit=listing.quote_unit,
                    provider_identifiers=tuple(
                        ProviderIdentifierInput(**i.model_dump())
                        for i in listing.provider_identifiers
                    ),
                )
                for listing in self.listings
            ),
        )


class SecuritySearchResponse(BaseModel):
    """Voorstellen voor het aanmaakformulier: gewone aandelen per ISIN, primaire notering eerst."""

    matches: list[InstrumentMatch]


class SearchExchangesResponse(BaseModel):
    exchanges: list[SearchExchange]


class ListingMicResponse(BaseModel):
    mic: str


class ReportingIdentitySearchResponse(BaseModel):
    """Kandidaten met beide controles eerst, de voorselectie en de doelnoteringen."""

    candidates: list[IdentityCandidate]
    preselected: ReportingIdentifier | None
    notices: list[str]
    listings: list[use_cases.ReportingListing]
    preselected_listing_id: UUID | None

    @classmethod
    def from_result(
        cls, result: use_cases.ReportingIdentitySearch
    ) -> ReportingIdentitySearchResponse:
        return cls(
            candidates=list(result.search.candidates),
            preselected=result.search.preselected,
            notices=list(result.search.notices),
            listings=list(result.listings),
            preselected_listing_id=result.preselected_listing_id,
        )


class EstablishedReportingIdentity(BaseModel):
    status: Literal["confirmed", "without_esef"]
    security: SecurityResponse


class ReportingIdentityChoice(BaseModel):
    status: Literal["choice"]
    search: ReportingIdentitySearchResponse


class ConfirmReportingIdentityRequest(BaseModel):
    """De bevestigde kandidaat en de doelnotering; onbekende velden geven 422."""

    model_config = ConfigDict(extra="forbid")

    listing_id: UUID
    provider: StrictStr
    code: StrictStr
    legal_name: StrictStr | None = None


class BackupFileResponse(BaseModel):
    name: str
    created_at: datetime
    size_bytes: int
    schema_version: str | None
    database_schema_version: str | None
    schema_matches: bool
    schema_reason: BackupSchemaReason | None

    @classmethod
    def from_contract(cls, file: BackupFile) -> BackupFileResponse:
        reason = file.schema_reason
        return cls(
            name=file.name,
            created_at=file.created_at,
            size_bytes=file.size_bytes,
            schema_version=file.schema_version,
            database_schema_version=file.database_schema_version,
            schema_matches=reason is None,
            schema_reason=reason,
        )


class BackupJobResponse(BaseModel):
    id: int
    kind: BackupJobKind
    status: BackupJobStatus
    file: str | None
    message: str | None
    requested_at: datetime
    finished_at: datetime | None

    @classmethod
    def from_contract(cls, job: BackupJob) -> BackupJobResponse:
        return cls(
            id=job.id,
            kind=job.kind,
            status=job.status,
            file=job.file,
            message=job.message,
            requested_at=job.requested_at,
            finished_at=job.finished_at,
        )


class BackupOverviewResponse(BaseModel):
    files: list[BackupFileResponse]
    jobs: list[BackupJobResponse]


class CompanyDataResponse(BaseModel):
    """Per notering en dataset de actualiteit en de laatste geslaagde en mislukte import."""

    datasets: list[DatasetStatus]
    import_available: bool


class SecFactsImportResponse(BaseModel):
    status: DatasetStatus | None
    message: Literal["geen CIK", "geen 10-K"] | None


class ReportsImportResponse(BaseModel):
    outcomes: list[ReportOutcome]
    message: str | None


class DatasetContentResponse(BaseModel):
    """De actuele dataset: status met herkomst, en de feiten van de actuele levering."""

    status: DatasetStatus
    prices: list[PriceObservation]
    capital_actions: list[CapitalAction]


class ExtractionResponse(BaseModel):
    """De laatste tekstextractie, zonder tekst. Status, reden, start en einde zijn van de
    laatste poging; uitlezer, versie, `item_count` (fysieke PDF-pagina's of tekstpassages) en
    `empty_count` (daarvan die zonder tekst) van de laatste geslaagde ronde, ook tijdens
    `bezig` en na `mislukt`; leeg als er nooit een slaagde. `has_text`: die ronde vond tekst
    die de leesweergave toont; `text_run_id` is die ronde, zodat een open lezer na een nieuwe
    geslaagde ronde de nieuwe tekst laadt."""

    status: ExtractionStatus
    extractor: str | None
    extractor_version: str | None
    item_count: int | None
    empty_count: int | None
    reason: str | None
    started_at: datetime
    finished_at: datetime | None
    has_text: bool
    text_run_id: UUID | None


class FigureRejectionResponse(BaseModel):
    """Een afgewezen voorstel van het model, met de korte reden."""

    concept: str
    period: str
    position: int | None
    reason: str


class FigureRunResponse(BaseModel):
    """De laatst gestarte figure-run van een document (documentcijfers): status, aantallen
    geaccepteerde en afgewezen waarden met de redenen, en de soorten uitvoer van de CLI
    (zonder inhoud; bij Claude leeg). Aantallen leeg tijdens `bezig` en bij `mislukt`. De
    provider staat vast vanaf de start; het model alleen na een uitgevoerde beurt.
    `redelivered_observation_ids` noemt bestaande waarnemingen die identiek opnieuw zijn
    geleverd, met behoud van hun oorspronkelijke bewijs."""

    id: UUID
    status: FigureRunStatus
    provider: FigureProvider
    started_at: datetime
    finished_at: datetime | None
    reason: str | None
    cli_version: str | None
    model: str | None
    accepted: int | None
    rejected: int | None
    rejections: list[FigureRejectionResponse]
    items: list[str]
    redelivered_observation_ids: list[UUID]


class ReportPeriodResponse(BaseModel):
    """Een gevraagde periode van een zoekrun."""

    kind: FinancialPeriodKind
    label: str
    start: date
    end: date


class ReportCandidateResponse(BaseModel):
    """De uitkomst van één kandidaat (`wacht` tot hij verwerkt is): `reason` bij overgeslagen
    of grens bereikt, `document_id` bij toegevoegd of al aanwezig."""

    url: str
    period: str
    outcome: ReportCandidateOutcome
    reason: str | None
    document_id: UUID | None
    source: str | None


class ReportSearchResponse(BaseModel):
    """De laatst gestarte zoekrun van een aandeel (rapporten-zoeken): status, gevraagde
    perioden en per kandidaat de uitkomst, in volgorde; tijdens `bezig` groeit die lijst.
    `reason` bij `mislukt`, of een toelichting bij `gereed` ("niets te zoeken", of de reden
    van een bron die faalde terwijl een volgende verder kon). De
    provider staat vast vanaf de start; CLI-versie en model na de beurt."""

    id: UUID
    status: ReportSearchStatus
    provider: FigureProvider
    started_at: datetime
    finished_at: datetime | None
    reason: str | None
    cli_version: str | None
    model: str | None
    periods: list[ReportPeriodResponse]
    candidates: list[ReportCandidateResponse]

    @classmethod
    def from_contract(cls, search: ReportSearch) -> ReportSearchResponse:
        return cls.model_validate(asdict(search))


class OpenPeriodResponse(ReportPeriodResponse):
    """Een gevraagde periode zonder actief document; `candidate` is de laatste kandidaat voor
    haar label over alle zoekruns, of leeg."""

    candidate: ReportCandidateResponse | None

    @classmethod
    def from_contract(cls, item: OpenPeriod) -> OpenPeriodResponse:
        return cls.model_validate(
            {**asdict(item.period), "candidate": item.candidate and asdict(item.candidate)}
        )


class DocumentActualiteitResponse(BaseModel):
    """Of de documenten actueel genoeg zijn voor een advies: `period` is de nieuwste gedekte
    periode bij `actueel`, `missing` de ontbrekende labels bij `verouderd`."""

    status: Literal["actueel", "verouderd", "onbekend"]
    reason: str | None
    period: ReportPeriodResponse | None
    missing: list[str]

    @classmethod
    def from_contract(cls, item: DocumentActualiteit) -> DocumentActualiteitResponse:
        return cls.model_validate(
            {
                "status": item.status,
                "reason": item.reason,
                "period": item.period and asdict(item.period),
                "missing": list(item.missing),
            }
        )


class DocumentOriginResponse(BaseModel):
    """Herkomst van een document vanaf een URL. `title` is de `title` van een HTML-pagina;
    `published_on` komt alleen uit één geldige `article:published_time`."""

    requested_url: str
    final_url: str
    fetched_at: datetime
    title: str | None
    published_on: date | None


class DocumentResponse(BaseModel):
    """Metadata van een document; `sha256` is de bronrevisie van de inhoud. `extraction`
    is leeg als het document nooit is uitgelezen; `withdrawn_at` is leeg bij een actief
    document en anders het intrekmoment. `origins` is de herkomst per gevraagde URL,
    oudste eerst; leeg bij een upload. `figures` is de laatst gestarte figure-run; leeg als er
    nooit cijfers zijn gelezen. `periods` zijn in de lijst de perioden waarvoor een zoekrun dit
    actieve document vond (`toegevoegd` of `al aanwezig`), oudste eerst; anders leeg."""

    id: UUID
    security_id: UUID
    filename: str
    media_type: DocumentMediaType
    size_bytes: int
    sha256: str
    added_at: datetime
    source_type: DocumentSourceType
    source_description: str | None
    extraction: ExtractionResponse | None
    withdrawn_at: datetime | None
    origins: list[DocumentOriginResponse]
    figures: FigureRunResponse | None
    periods: list[ReportPeriodResponse]

    @classmethod
    def from_contract(
        cls, document: Document, periods: tuple[ReportPeriod, ...] = ()
    ) -> DocumentResponse:
        return cls.model_validate({**asdict(document), "periods": [asdict(p) for p in periods]})


class TegenhouderResponse(BaseModel):
    """Wat verwijderen tegenhoudt: een keuze met `begrip` en `periode`, een snapshot met
    `peildatum`, een citaat met `analysenummer` (leeg als de run niet gevonden is) of een
    notitie die het document citeert; `id` is dat van de keuze, het snapshot, het citaat of de
    notitie. De frontend maakt er tekst van."""

    soort: Literal["keuze", "snapshot", "citaat", "notitie"]
    id: UUID
    begrip: str | None
    periode: str | None
    peildatum: date | None
    analysenummer: int | None


class VerwijdergevolgenResponse(BaseModel):
    """Wat verwijderen nu doet. `intrekken` bij een tegenhouder; anders `verwijderen`, met de
    waarnemingen (ook ingetrokken) en ingetrokken keuzes die meegaan."""

    uitkomst: Literal["verwijderen", "intrekken"]
    waarnemingen: int
    ingetrokken_keuzes: int
    tegenhouders: list[TegenhouderResponse]

    @classmethod
    def from_contract(cls, gevolgen: verwijderen.Gevolgen) -> VerwijdergevolgenResponse:
        return cls(
            uitkomst=gevolgen.uitkomst,
            waarnemingen=gevolgen.waarnemingen,
            ingetrokken_keuzes=gevolgen.ingetrokken_keuzes,
            tegenhouders=[_tegenhouder(t) for t in gevolgen.tegenhouders],
        )


def _tegenhouder(tegenhouder: verwijderen.Tegenhouder) -> TegenhouderResponse:
    return TegenhouderResponse.model_validate(asdict(tegenhouder))


class DocumentListItemResponse(DocumentResponse):
    """Een document in de lijst, met wat verwijderen nu zou doen."""

    gevolgen: VerwijdergevolgenResponse


class DocumentIngetrokkenResponse(DocumentResponse):
    """200 op verwijderen: het ingetrokken document en wat het tegenhoudt."""

    tegenhouders: list[TegenhouderResponse]


class DocumentDeleteConflictResponse(BaseModel):
    """409: gewijzigde gevolgen, of een gebruikte valutabron (`gevolgen` is dan None)."""

    detail: str
    gevolgen: VerwijdergevolgenResponse | None


class PassageResponse(BaseModel):
    """Tekst van één fysieke PDF-pagina of tekstpassage; `position` begint bij 1."""

    document_id: UUID
    position: int
    text: str


class FragmentPartResponse(BaseModel):
    """Een stuk tekst uit het fragment; `hit` als het een treffer is. Altijd platte tekst."""

    text: str
    hit: bool


class PassageHitResponse(BaseModel):
    """Een treffer: het document met bronrevisie `sha256` en intrekmoment, de fysieke
    PDF-pagina of passage vanaf 1, en het fragment rond de treffer."""

    document_id: UUID
    filename: str
    media_type: DocumentMediaType
    sha256: str
    added_at: datetime
    withdrawn_at: datetime | None
    position: int
    fragment: list[FragmentPartResponse]


class PassageSearchResponse(BaseModel):
    """Hoogstens 50 treffers, best passend eerst, dan nieuwste document, dan laagste positie;
    `truncated` als er meer waren."""

    hits: list[PassageHitResponse]
    truncated: bool


class DocumentUrlRequest(BaseModel):
    """Eén URL met brontype en omschrijving; de omschrijving alleen bij `overig`."""

    model_config = ConfigDict(extra="forbid")

    url: Annotated[StrictStr, StringConstraints(min_length=1, max_length=2 * WEB_URL_MAX_LENGTH)]
    source_type: DocumentSourceType
    source_description: (
        Annotated[StrictStr, StringConstraints(max_length=DOCUMENT_SOURCE_DESCRIPTION_MAX_LENGTH)]
        | None
    ) = None


class DocumentSourceRequest(BaseModel):
    """Brontype en omschrijving; de omschrijving alleen bij `overig`."""

    model_config = ConfigDict(extra="forbid")

    source_type: DocumentSourceType
    source_description: (
        Annotated[StrictStr, StringConstraints(max_length=DOCUMENT_SOURCE_DESCRIPTION_MAX_LENGTH)]
        | None
    ) = None


# --- Bevestiging in het dossier (F2.9) ---------------------------------------------------
# Waarden gaan als decimale tekst over de grens; status, ontbrekend, vervallen en wat te
# kiezen is komen uit Evidence. Deze modellen vertalen alleen.


class FigureCellResponse(BaseModel):
    """Eén cel van een som: pagina, tekstregel, kolomkop, getoonde tekst en schaal."""

    position: int
    line: str
    column: str
    shown: str
    scale: int


class FigureEvidenceResponse(BaseModel):
    """Het bewijs van een automatische documentwaarde: de run, de tekstregel met regellabel
    en getal, de kolomkop, de getoonde tekst en de schaal; bij een som die van de eerste cel
    en in `cells` alle cellen."""

    run_id: UUID
    line: str
    column: str
    shown: str
    scale: int
    cells: list[FigureCellResponse] = []


class ObservationResponse(BaseModel):
    """Een waarneming met haar vindplaats; `document_security_id` is het effect van het
    document. `withdrawn_at` en `withdrawal_reason` alleen na intrekken; `figure` alleen bij
    een automatische waarde uit een figure-run."""

    id: UUID
    concept: str
    period_kind: FinancialPeriodKind
    period_label: str
    period_start: date | None
    period_end: date
    value: Decimal
    unit: Literal["bedrag", "aantal", "fractie", "verhouding", "tekst"]
    currency: str | None
    document_id: UUID
    document_security_id: UUID
    filename: str
    media_type: DocumentMediaType
    position: int
    location: str
    reason: str
    recorded_at: datetime
    disputed: DisputedValue | None
    withdrawn_at: datetime | None
    withdrawal_reason: str | None
    figure: FigureEvidenceResponse | None
    quote: str | None = Field(
        default=None, description="De bewaarde tekst waarop de waarde rust (documentketen 2b)"
    )
    found_position: int | None = Field(
        default=None,
        description="De positie die de link opent: waar de bewaarde tekst nu staat; None is "
        "'citaat ontbreekt'",
    )

    @classmethod
    def from_contract(
        cls, observation: ManualObservation, found_position: int | None
    ) -> ObservationResponse:
        return cls.model_validate(
            asdict(observation)
            | {"location": observation.location, "found_position": found_position}
        )


class ChoiceResponse(BaseModel):
    """Een keuze met de gekozen waarde en haar vindplaats; `expired` als zij een ingetrokken
    waarneming kiest of haar periode in de kalender is gecorrigeerd (alleen zinvol bij de
    actuele keuze)."""

    id: UUID
    concept: str
    period_kind: FinancialPeriodKind
    period_label: str
    period_start: date | None
    period_end: date
    value: Decimal
    unit: Literal["bedrag", "aantal", "fractie", "verhouding", "tekst"]
    currency: str | None
    source: SourceKind
    origin: str
    source_path: str
    reason: str
    recorded_at: datetime
    withdrawn_at: datetime | None
    withdrawal_reason: str | None
    expired: bool = False

    @classmethod
    def from_contract(cls, choice: Choice, *, expired: bool = False) -> ChoiceResponse:
        return cls.model_validate(asdict(choice) | {"expired": expired})


class SourceValueResponse(BaseModel):
    """Eén bronwaarde met vindplaats: `origin` is het filing-, leverings- of waarneming-ID.
    `observation` alleen bij een documentwaarde. `choosable` zegt of zij te kiezen is."""

    source: SourceKind
    value: Decimal
    unit: Literal["bedrag", "aantal", "fractie", "verhouding", "tekst"]
    currency: str | None
    origin: str
    source_path: str
    disputed: DisputedValue | None
    observation: ObservationResponse | None
    choosable: bool


class RowWaitResponse(BaseModel):
    """Waarop een open vereiste regel zonder documentwaarde wacht (alleen uitleg): `kind`,
    het kalenderlabel, bij een document zijn ID, brontype en label (periode of bestandsnaam),
    bij `afgewezen` positie en reden, bij `lezen` wat het lezen tegenhoudt (`reason`), bij
    `geen_waarde` het moment van lezen en bij `ontbreekt` de laatste kandidaat."""

    kind: RowWaitKind
    label: str
    document_id: UUID | None
    source_type: DocumentSourceType | None
    document_label: str | None
    position: int | None
    reason: str | None
    read_at: datetime | None
    candidate: ReportCandidateResponse | None

    @classmethod
    def from_contract(cls, wait: RowWait) -> RowWaitResponse:
        return cls.model_validate(asdict(wait))


class ConfirmationRowResponse(BaseModel):
    """Eén begrip over een periode (stroom) of op een datum (stand). `period_label` is het
    label van de actuele kalenderperiode (bij een datum de periode die daar eindigt); leeg
    als de combinatie niet in de kalender staat, en dan is vastleggen niet mogelijk.

    Bronregel esef-leidend-4, zoals Evidence haar afleidt: `automatic` of de bronsoort van de
    eerste waarde hier automatisch telt, zonder keuze (leidend zonder blokkade), `notice` een
    informatief EODHD-verschil, een herpresentatie met de filing die telt, de jaarsom van
    EODHD-kwartalen of de reden van een afgeleide nul. Status `afgeleid`: een kwartaal zonder
    waarde dat nul is, omdat het jaar en de andere kwartalen dat bewijzen, of een bruto schuld
    zonder leases als verschil (`derived_value` in `derived_currency`, met formule in `notice`);
    `values` is dan leeg en `usable` zegt of de waarde telt. `checks` de
    ESEF-controles over deze periode, `blocked` een open controleblokkade, `block_lifted` een
    blokkade die een documentwaarde opheft, `usable` of een nieuw snapshot hier een bruikbare
    waarde opneemt en `attention` waarom de combinatie aandacht nodig heeft."""

    concept: str
    required: bool
    unit: Literal["bedrag", "aantal", "fractie", "verhouding", "tekst"]
    period: ReportingPeriod | None
    on_date: date | None
    period_label: str | None
    status: OverviewStatus
    reason: str | None
    choice_needed: bool
    values: list[SourceValueResponse]
    withdrawn: list[ObservationResponse]
    current_choice: ChoiceResponse | None
    history: list[ChoiceResponse]
    notice: str | None
    checks: list[FilingCheck]
    blocked: str | None
    block_lifted: str | None
    automatic: bool
    usable: bool
    attention: str | None
    derived_value: Decimal | None
    derived_currency: str | None
    wait: RowWaitResponse | None

    @classmethod
    def from_contract(
        cls,
        row: OverviewRow,
        wait: RowWait | None,
        locations: Mapping[UUID, int | None] | None = None,
    ) -> ConfirmationRowResponse:
        current = row.current
        found = locations or {}
        return cls(
            concept=row.concept,
            required=row.required,
            unit=row.unit,
            period=row.period,
            on_date=row.on_date,
            period_label=row.calendar_label,
            status=row.status,
            reason=row.reason,
            choice_needed=row.choice_needed,
            values=[
                SourceValueResponse(
                    source=item.value.source,
                    value=item.value.observation.value,
                    unit=item.value.observation.unit,
                    currency=item.value.observation.currency,
                    origin=item.value.origin,
                    source_path=item.value.observation.source_path,
                    disputed=item.value.disputed,
                    observation=None
                    if item.observation is None
                    else ObservationResponse.from_contract(
                        item.observation, found.get(item.observation.id)
                    ),
                    choosable=item.choosable,
                )
                for item in row.values
            ],
            withdrawn=[
                ObservationResponse.from_contract(o, found.get(o.id)) for o in row.withdrawn
            ],
            current_choice=None
            if current is None
            else ChoiceResponse.from_contract(current.choice, expired=current.expired),
            history=[ChoiceResponse.from_contract(choice) for choice in row.history],
            notice=row.notice,
            checks=list(row.checks),
            blocked=row.blocked,
            block_lifted=row.block_lifted,
            automatic=row.automatic,
            usable=row.usable,
            attention=row.attention,
            derived_value=row.derived_value,
            derived_currency=row.derived_currency,
            wait=None if wait is None else RowWaitResponse.from_contract(wait),
        )


class FiscalPeriodResponse(BaseModel):
    kind: FinancialPeriodKind
    label: str
    start: date
    end: date
    source: str

    @classmethod
    def from_contract(cls, period: FiscalPeriod) -> FiscalPeriodResponse:
        return cls(
            kind=period.kind,
            label=period.label,
            start=period.start,
            end=period.end,
            source=period.source,
        )


class ConfirmationResponse(BaseModel):
    """De bevestiging voor het dossier, alleen uit lokale gegevens. `missing_sources` zijn de
    bronnen zonder geldige identifier; `gaps` de vereiste perioden die de kalender mist;
    `source_rule` de toegepaste bronregel en `checks` alle controles van de geselecteerde
    ESEF-filings. `model_scope_reason` zegt waarom het aandeel buiten de modelvorm valt."""

    calendar: list[FiscalPeriodResponse]
    missing_sources: list[str]
    gaps: list[CalendarGap]
    rows: list[ConfirmationRowResponse]
    source_rule: str
    checks: list[FilingCheck]
    model_scope_reason: str | None = None


class ObservationRequest(BaseModel):
    """Een documentwaarde: begrip, label van een kalenderperiode, waarde als tekst, valuta
    (niet bij een aantal), document, fysieke pagina of passage vanaf 1, en reden."""

    model_config = ConfigDict(extra="forbid")

    concept: StrictStr
    period: StrictStr
    value: StrictStr
    currency: StrictStr | None = None
    document_id: UUID
    position: Annotated[StrictInt, Field(le=2_147_483_647)]
    reason: StrictStr
    corrects: DisputableSource | None = None
    validity: Literal["onderneming", "valuta"] | None = None


class ChoiceRequest(BaseModel):
    """Een keuze met reden. Met `origin`, `source_path` en `value` (de getoonde waarde) kiest
    Evidence alleen precies die bronwaarde."""

    model_config = ConfigDict(extra="forbid")

    concept: StrictStr
    period: StrictStr
    source: SourceKind
    reason: StrictStr
    origin: StrictStr | None = None
    source_path: StrictStr | None = None
    value: StrictStr | None = None


class WithdrawalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: StrictStr


# --- Snapshots in het dossier (F2.9) -----------------------------------------------------
# Inhoud, ontdubbeling en uitkomst komen uit Evidence; een snapshot verandert nooit. Waarden
# gaan als decimale tekst over de grens.


class SnapshotRequest(BaseModel):
    """Een snapshot op de peildatum; zonder peildatum vandaag."""

    model_config = ConfigDict(extra="forbid")

    reference_date: date | None = None


class SnapshotSummaryResponse(BaseModel):
    """Een snapshot in de lijst: `deviations` is het aantal vereiste combinaties dat niet
    beschikbaar is."""

    id: UUID
    reference_date: date
    catalog_version: int
    outcome: CompletenessOutcome
    deviations: int
    recorded_at: datetime

    @classmethod
    def from_contract(cls, snapshot: Snapshot) -> SnapshotSummaryResponse:
        return cls(
            id=snapshot.id,
            reference_date=snapshot.reference_date,
            catalog_version=snapshot.catalog_version,
            outcome=snapshot.outcome,
            deviations=len(snapshot.completeness.deviations),
            recorded_at=snapshot.recorded_at,
        )


class SnapshotSourceResponse(BaseModel):
    """Eén bronwaarde zoals opgeslagen (`SnapshotSource`), met bij een documentbron met
    bewaarde tekst de positie die de link opent (`found_position`): waar die tekst nu staat;
    None is 'citaat ontbreekt', ook zonder bewaarde tekst (documentketen 2b)."""

    source: SourceKind
    origin: str
    source_path: str
    value: Decimal
    on_date: date | None = None
    document_id: UUID | None = None
    position: int | None = None
    reason: str | None = None
    available_on: date | None = None
    quote: str | None = None
    found_position: int | None = None


class SnapshotValueResponse(BaseModel):
    """Eén opgenomen waarde, met herkomst zoals opgeslagen: bij `bevestigd` de dragende
    bronwaarden met vindplaats, bij `keuze` ook keuze-ID en reden. Bij `afgeleid` een nul met
    als bronnen het jaaranker en de aanwezige EODHD-kwartalen, of bij
    `bruto_schuld_zonder_leases` het verschil `bruto_schuld_totaal` min `leaseverplichtingen`
    met hun EODHD-waarden als bronnen. `document_confirmed` zegt of een documentwaarde de
    waarde draagt."""

    concept: str
    period: ReportingPeriod | None
    on_date: date | None
    value: Decimal
    unit: Literal["bedrag", "aantal", "bedrag_per_aandeel", "fractie", "verhouding", "tekst"]
    currency: str | None
    origin: SnapshotOrigin
    sources: list[SnapshotSourceResponse]
    document_confirmed: bool
    choice_id: UUID | None
    choice_reason: str | None


class SnapshotCurrencyResponse(BaseModel):
    """De rekenvaluta van het snapshot met boekjaar en bron (None: onbekend), en valuta en
    koerseenheid van de slotkoersnotering (spec 11). De wisselkoers op de handelsdag van de
    slotkoers staat als waarde `wisselkoers` tussen de waarden."""

    currency: str | None
    year: str | None
    source: str
    listing_currency: str | None
    quote_unit: Decimal


class SnapshotResponse(SnapshotSummaryResponse):
    """Het snapshot met zijn opgenomen waarden, de opgeslagen bronregel met controles (None
    bij een snapshot van vóór esef-leidend-1), de valuta (None bij een snapshot van vóór
    spec 11), de volledigheidscontrole per vereiste combinatie en waarom het aandeel buiten de
    modelvorm viel (`model_scope_reason`)."""

    values: list[SnapshotValueResponse]
    source_rule: SourceRule | None
    calculation_currency: SnapshotCurrencyResponse | None
    completeness: list[CombinationResult]
    model_scope_reason: str | None = None

    @classmethod
    def with_locations(
        cls, snapshot: Snapshot, locations: Mapping[Quote, int | None]
    ) -> SnapshotResponse:
        """Het snapshot met per documentbron met tekst haar vindplaats (documentketen 2b)."""
        summary = SnapshotSummaryResponse.from_contract(snapshot)
        currency = snapshot.currency

        def source(s: SnapshotSource) -> dict[str, object]:
            found = None
            if s.document_id is not None and s.position is not None and s.quote is not None:
                found = locations.get((s.document_id, s.position, s.quote))
            return asdict(s) | {"found_position": found}

        return cls(
            **summary.model_dump(),
            values=[
                SnapshotValueResponse.model_validate(
                    asdict(v) | {"sources": [source(s) for s in v.sources]}
                )
                for v in snapshot.values
            ],
            source_rule=snapshot.rule,
            calculation_currency=None
            if currency is None
            else SnapshotCurrencyResponse(
                currency=currency.calculation.currency,
                year=currency.calculation.year,
                source=currency.calculation.source,
                listing_currency=currency.listing_currency,
                quote_unit=currency.quote_unit,
            ),
            completeness=list(snapshot.completeness.combinations),
            model_scope_reason=snapshot.model_scope_reason,
        )


class NoteRequest(BaseModel):
    """Titel en Tiptap-document; de module controleert beide. Geen zoektekst: die is afgeleid."""

    model_config = ConfigDict(extra="forbid")

    title: StrictStr
    content: dict[str, JsonValue]


class NoteUpdateRequest(NoteRequest):
    """Met de revisie die de editor laadde; een andere opgeslagen revisie geeft 409."""

    revision: Annotated[StrictInt, Field(ge=1)]


class NoteSummaryResponse(BaseModel):
    id: UUID
    title: str
    revision: int
    updated_at: datetime


class NoteResponse(BaseModel):
    id: UUID
    security_id: UUID
    title: str
    content: dict[str, JsonValue]
    schema_version: int
    revision: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_contract(cls, note: Note) -> NoteResponse:
        return cls.model_validate(asdict(note))


class NoteSourceResponse(BaseModel):
    """Een bronverwijzing met de actuele stand; `available` is false als het document of de
    positie niet meer bestaat (bij een bron met citaat alleen het document). `found_position`
    is de positie die de link opent; None bij een beschikbare bron is 'citaat ontbreekt'
    (documentketen 2b)."""

    document_id: UUID
    position: int
    filename: str | None
    media_type: DocumentMediaType | None
    withdrawn_at: datetime | None
    available: bool
    found_position: int | None = None


class NoteDetailResponse(NoteResponse):
    sources: list[NoteSourceResponse]


class NoteHitResponse(BaseModel):
    """Een notitie met de zoekterm in titel of tekst, en het fragment rond de treffer."""

    id: UUID
    title: str
    revision: int
    updated_at: datetime
    fragment: list[FragmentPartResponse]


class NoteSearchResponse(BaseModel):
    """Hoogstens 50 treffers, best passend eerst, dan laatst gewijzigd; `truncated` als er
    meer waren."""

    hits: list[NoteHitResponse]
    truncated: bool


class NoteConflictResponse(BaseModel):
    detail: str
    revision: int


class TeWissenAnalyseResponse(BaseModel):
    id: UUID
    nummer: int


class DeleteConflictResponse(BaseModel):
    """409: de actuele te wissen analyses; bevestig opnieuw met precies deze ID's."""

    detail: str
    analyses: list[TeWissenAnalyseResponse]


# De bevestigde te wissen analyses: elke ID als herhaalde queryparameter `analyses`.
type Bevestigd = Annotated[list[UUID] | None, Query()]


def _delete_conflict(error: verwijderen.AnalysesGewijzigdError) -> JSONResponse:
    body = DeleteConflictResponse(
        detail=str(error),
        analyses=[TeWissenAnalyseResponse(id=a.id, nummer=a.nummer) for a in error.analyses],
    )
    return JSONResponse(body.model_dump(mode="json"), status_code=409)


_DELETE_RESPONSES: dict[int | str, dict[str, Any]] = {
    204: {"description": "Verwijderd, met de bevestigde analyses"},
    409: {
        "model": DeleteConflictResponse,
        "description": "Andere te wissen analyses; niets gewist",
    },
}


class HealthResponse(BaseModel):
    status: str


class RenameSecurityRequest(BaseModel):
    """Uitsluitend `name`: een string, zonder conversie; onbekende velden geven 422."""

    model_config = ConfigDict(extra="forbid")

    name: Annotated[
        StrictStr,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=SECURITY_NAME_MAX_LENGTH),
    ]


class UnlockRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: StrictStr


SESSION_COOKIE = "aimm_session"
_API_PREFIX = "/api/v1"
_UNLOCK_PATH = f"{_API_PREFIX}/auth/unlock"
_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})

# Beschrijven de toegang in OpenAPI; de controle zelf staat in `_Access.require`.
_bearer = HTTPBearer(auto_error=False, description="Lokale CLI-clients: de API-sleutel")
_session = APIKeyCookie(
    name=SESSION_COOKIE, auto_error=False, description="Browser: cookie na /api/v1/auth/unlock"
)


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=401, detail="Niet ontgrendeld", headers={"WWW-Authenticate": "Bearer"}
    )


def _heeft_body(request: Request) -> bool:
    """Of de request een niet-lege body meestuurt, af te lezen aan de headers (vóór
    bodyparsing). Content-Length 0 is leeg, ongeacht het Content-Type; een lengte die geen
    getal is of een overdracht in delen telt als body."""
    if "Transfer-Encoding" in request.headers:
        return True
    lengte = request.headers.get("Content-Length", "").strip()
    return lengte != "" and (not lengte.isdigit() or int(lengte) > 0)


class _Access:
    """Single-user toegang aan de HTTP-grens, vóór elke use-case."""

    def __init__(self, auth: AuthSettings) -> None:
        self._key = auth.api_key.get_secret_value()
        self._origin = auth.web_origin
        self._local_host = urlsplit(auth.web_origin).netloc if auth.local_trust else None
        self._secure = auth.secure_cookie
        self._session_seconds = auth.session_days * 86_400

    def check_mutation(self, request: Request, *, json_body: bool) -> None:
        """Wijzigende browserrequests: alleen vanaf de web-origin, met het juiste mediatype."""
        if request.headers.get("Origin") != self._origin:
            raise HTTPException(status_code=403, detail="Origin niet toegestaan")
        media_type = request.headers.get("Content-Type", "").split(";")[0].strip().lower()
        if json_body and media_type != "application/json":
            raise HTTPException(status_code=415, detail="Verwacht application/json")

    def require(
        self,
        request: Request,
        bearer: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
        session: Annotated[str | None, Depends(_session)],
    ) -> None:
        """Controleer de bearer, sessiecookie of lokale browsertoegang."""
        if bearer is not None:
            if key_matches(self._key, bearer.credentials):
                return
            raise _unauthorized()
        if session is None:
            if (
                self._local_host is None
                or request.headers.get("X-Forwarded-Host") != self._local_host
                or request.headers.get("Sec-Fetch-Site") != "same-origin"
                or request.headers.get("Authorization", "").partition(" ")[0].lower() == "bearer"
            ):
                raise _unauthorized()
        elif not session_token_valid(self._key, session, now=time.time()):
            raise _unauthorized()
        if request.method not in _SAFE_METHODS:
            # Vergrendelen (POST) en verwijderen (DELETE) hebben geen JSON-body; PATCH wel.
            path = request.url.path
            self.check_mutation(
                request,
                json_body=request.method not in {"POST", "DELETE"}
                or path == f"{_API_PREFIX}/securities"
                or path.endswith(
                    (
                        "/reporting-identity",
                        "/documents/url",
                        "/observations",
                        "/choices",
                        "/withdrawal",
                        "/snapshots",
                        "/decisions",
                        "/analyses",
                        "/notes",
                    )
                )
                # De horizonkeuze is optioneel: zonder body start de opdracht met 5 jaar,
                # een meegestuurde body moet JSON zijn.
                or (path.endswith("/eerste-analyse") and _heeft_body(request)),
            )

    def require_from_headers(self, request: Request) -> None:
        """`require` op de ruwe headers, voor de middleware vóór routing en bodyparsing."""
        scheme, _, credentials = request.headers.get("Authorization", "").partition(" ")
        bearer = (
            HTTPAuthorizationCredentials(scheme=scheme, credentials=credentials)
            if scheme.lower() == "bearer" and credentials
            else None
        )
        self.require(request, bearer, request.cookies.get(SESSION_COOKIE))

    def check_unlock(self, request: Request) -> None:
        """Als dependency: vóór de bodyvalidatie, zodat 403/415 voorgaan op 422."""
        self.check_mutation(request, json_body=True)

    def unlock(self, key: str, response: Response) -> None:
        if not key_matches(self._key, key):
            raise _unauthorized()
        token = issue_session_token(
            self._key, now=time.time(), lifetime_seconds=self._session_seconds
        )
        response.set_cookie(
            SESSION_COOKIE,
            token,
            max_age=self._session_seconds,
            path=_API_PREFIX,
            secure=self._secure,
            httponly=True,
            samesite="strict",
        )

    def lock(self, response: Response) -> None:
        response.delete_cookie(
            SESSION_COOKIE, path=_API_PREFIX, secure=self._secure, httponly=True, samesite="strict"
        )


def create_app() -> FastAPI:
    try:
        settings = load_settings()
        auth = load_auth_settings()
        ai = load_ai_settings()
        contact = load_contact()
        report_sources = load_report_sources()
        provider_settings = load_search_settings()
        search = instrument_search(provider_settings)
    except ConfigurationError as error:
        raise SystemExit(str(error)) from None
    _configure_logging(settings.log_level)
    return build_app(
        Runtime(
            settings,
            search=search,
            importer=None if provider_settings is None else eodhd_client(provider_settings),
            ai=ai,
            contact=contact,
            report_sources=report_sources,
        ),
        auth,
    )


def openapi_document() -> dict[str, Any]:
    """Het OpenAPI-schema, zonder database, configuratie of sleutel.

    De engine van `Runtime` maakt pas bij gebruik verbinding; het schema bouwen voert
    geen route uit. De placeholders bereiken daarom nooit een database of client.
    """
    placeholder = Settings(database_url="postgresql+psycopg://openapi.invalid/aimm")
    auth = AuthSettings(
        api_key=SecretStr("0" * API_KEY_MIN_LENGTH), web_origin="http://openapi.invalid"
    )
    return build_app(Runtime(placeholder), auth).openapi()


def build_app(runtime: Runtime, auth: AuthSettings) -> FastAPI:
    def recover_opdrachten() -> None:
        try:
            count = runtime.opstartherstel.recover(runtime.dossier, datetime.now(UTC))
        except Exception as error:
            logger.warning("Onderbroken opdrachten niet afgesloten: %s", type(error).__name__)
            return
        if count:
            logger.info("Onderbroken opdrachten afgesloten: %d", count)

    def recover_figure_runs() -> None:
        try:
            count = runtime.figure_run_recovery.recover(runtime.evidence, datetime.now(UTC))
        except Exception as error:
            logger.warning("Onderbroken figure-runs niet afgesloten: %s", type(error).__name__)
            return
        if count:
            logger.info("Onderbroken figure-runs afgesloten: %d", count)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        runtime.opstartherstel.start(datetime.now(UTC))
        await run_in_threadpool(recover_opdrachten)
        yield
        runtime.dispose()

    app = FastAPI(title="AIMM", version="0.1.0", lifespan=lifespan)
    access = _Access(auth)
    # Later toegevoegde middleware ligt buiten eerdere: request-ID en no-store gelden
    # zo ook voor een weigering door de toegangscontrole.
    _add_access_check(app, access)
    _add_request_context(app)
    _add_error_handlers(app)
    app.include_router(_auth_router(access))
    herstel = [Depends(recover_opdrachten)]
    app.include_router(_securities_router(runtime, access))
    app.include_router(_backups_router(runtime, access))
    app.include_router(_reporting_identity_router(runtime, access))
    app.include_router(_company_data_router(runtime, access))
    app.include_router(_marktimport_router(runtime, access), dependencies=herstel)
    # Herstel de runstatus vóór Documenten haar leest of een nieuwe run start.
    recover = [*herstel, Depends(recover_figure_runs)]
    app.include_router(_documents_router(runtime, access), dependencies=recover)
    app.include_router(_document_url_router(runtime, access), dependencies=herstel)
    app.include_router(_report_search_router(runtime, access), dependencies=herstel)
    app.include_router(_document_text_router(runtime, access), dependencies=recover)
    app.include_router(_passage_search_router(runtime, access))
    app.include_router(_confirmation_router(runtime, access))
    app.include_router(_snapshot_router(runtime, access))
    app.include_router(_analyses_router(runtime, access), dependencies=herstel)
    app.include_router(_eerste_analyse_router(runtime, access), dependencies=herstel)
    app.include_router(_beslisprofiel_router(runtime, access))
    app.include_router(_prompts_router(access))
    app.include_router(_note_search_router(runtime, access))
    app.include_router(_notes_router(runtime, access))
    app.include_router(_health_router(runtime))
    return app


def _add_request_context(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_context(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request_id = uuid4().hex
        token = _request_id.set(request_id)
        started = time.perf_counter()
        try:
            try:
                response = await call_next(request)
            except Exception:
                logger.exception("Onverwachte fout")
                response = JSONResponse(
                    {"detail": "Interne fout", "request_id": request_id}, status_code=500
                )
            response.headers["X-Request-ID"] = request_id
            if request.url.path.startswith("/api/"):
                # Persoonlijke antwoorden, ook fouten: nooit in een (browser)cache.
                response.headers["Cache-Control"] = "no-store"
            # Alleen methode, pad en status: geen headers, cookies of payloads.
            logger.info(
                "%s %s %s %.0f ms",
                request.method,
                request.url.path,
                response.status_code,
                (time.perf_counter() - started) * 1000,
            )
            return response
        finally:
            _request_id.reset(token)


def _add_access_check(app: FastAPI, access: _Access) -> None:
    """Toegang voor alles onder /api/v1, vóór routing en bodyparsing.

    FastAPI parseert de body (400 bij ongeldige UTF-8, 422 bij onleesbare JSON) en kiest
    de route (404/405) vóór de dependencies. Zonder toegang geeft daarom niets anders dan
    401 (de eerste-analyseopdracht gebruikt 403), en unlock zonder juiste Origin of
    mediatype niets anders dan 403/415. De dependencies op de routes blijven: ze
    beschrijven de toegang in OpenAPI.
    """

    @app.middleware("http")
    async def access_check(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        path = request.url.path
        try:
            if path == _UNLOCK_PATH:
                access.check_unlock(request)
            elif path == _API_PREFIX or path.startswith(f"{_API_PREFIX}/"):
                access.require_from_headers(request)
        except HTTPException as denied:
            # Het eerste-analysecontract gebruikt 403 voor ontbrekende Analyse-toegang.
            if (
                denied.status_code == 401
                and request.method == "POST"
                and path.endswith("/eerste-analyse")
            ):
                return JSONResponse({"detail": "Analyse-toegang vereist"}, status_code=403)
            return JSONResponse(
                {"detail": denied.detail}, status_code=denied.status_code, headers=denied.headers
            )
        return await call_next(request)


def _add_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, error: RequestValidationError) -> Response:
        if request.url.path == _UNLOCK_PATH:
            # De ruwe invoer kan de sleutel bevatten, ook als veldnaam in `loc` of als
            # waarde in `input`/`ctx`. Daarom alleen soort en melding, op de hele body.
            errors = [{"type": e["type"], "loc": ["body"], "msg": e["msg"]} for e in error.errors()]
        else:
            errors = jsonable_encoder(error.errors())
        # ASCII-JSON: een losse surrogaat in de invoer (geldige JSON, ongeldige Unicode)
        # wordt een escape in plaats van een coderingsfout en dus een 500.
        return Response(
            json.dumps({"detail": errors}), status_code=422, media_type="application/json"
        )

    @app.exception_handler(OperationalError)
    @app.exception_handler(PoolTimeoutError)
    async def database_unavailable(_: Request, __: Exception) -> JSONResponse:
        logger.warning("Database niet beschikbaar")
        return JSONResponse(
            {"detail": "Database tijdelijk niet beschikbaar", "request_id": _request_id.get()},
            status_code=503,
        )


def _auth_router(access: _Access) -> APIRouter:
    router = APIRouter(prefix=f"{_API_PREFIX}/auth")

    @router.post(
        "/unlock",
        status_code=204,
        dependencies=[Depends(access.check_unlock)],
        responses={
            401: {"description": "Onjuiste sleutel"},
            403: {"description": "Origin niet toegestaan"},
            415: {"description": "Geen application/json"},
        },
    )
    def unlock(body: UnlockRequest, response: Response) -> None:
        """Controleert de sleutel en zet een HttpOnly-sessiecookie voor deze host."""
        access.unlock(body.key, response)

    @router.post(
        "/lock",
        status_code=204,
        dependencies=[Depends(access.require)],
        responses={401: {"description": "Niet ontgrendeld"}, 403: {"description": "Origin"}},
    )
    def lock(response: Response) -> None:
        """Wist de sessiecookie."""
        access.lock(response)

    return router


def _security_search_routes(router: APIRouter, runtime: Runtime) -> None:
    # Vóór `/{security_id}`: anders zou "search" als effect-ID gelden.
    @router.get(
        "/search",
        responses={
            422: {"description": "Ongeldige beurscode of zoekterm (verwacht 2 tot 100 tekens)"},
            502: {"description": "De leverancier gaf geen bruikbaar antwoord"},
            503: {"description": "Zoeken is niet ingesteld (geen leverancierssleutel)"},
        },
    )
    def search_securities(
        q: Annotated[str, Query(max_length=1000)], exchange: str | None = None
    ) -> SecuritySearchResponse:
        """Zoekt bij de leverancier op naam, ticker of ISIN: precies één request, slaat niets op."""
        try:
            matches = use_cases.search_securities(runtime.search, q, exchange)
        except SearchUnavailableError:
            raise HTTPException(
                status_code=503,
                detail="Zoeken is niet ingesteld: er is geen leverancierssleutel.",
            ) from None
        except InvalidSearchQueryError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        except SearchFailedError as error:
            logger.warning("Zoeken bij de leverancier mislukt: %s", error)
            raise HTTPException(
                status_code=502,
                detail=f"Zoeken bij de leverancier mislukt: {error}.",
            ) from None
        return SecuritySearchResponse(matches=matches)

    @router.get("/search/exchanges")
    def list_search_exchanges() -> SearchExchangesResponse:
        """Geeft de beschikbare beursfilters zonder leveranciersrequest."""
        return SearchExchangesResponse(exchanges=search_exchanges())

    @router.get(
        "/search/mic",
        responses={
            502: {"description": "De leverancier gaf geen bruikbare MIC"},
            503: {"description": "Er is geen leverancierssleutel"},
        },
    )
    def get_listing_mic(
        code: Annotated[str, Query(min_length=1, max_length=200)],
    ) -> ListingMicResponse:
        """Vraagt de beurs van een EODHD-notering op; slaat niets op."""
        try:
            return ListingMicResponse(mic=use_cases.get_listing_mic(runtime.importer, code))
        except SearchUnavailableError:
            raise HTTPException(status_code=503, detail="Er is geen leverancierssleutel") from None
        except SearchFailedError as error:
            logger.warning("MIC-opvraag bij de leverancier mislukt: %s", error)
            raise HTTPException(status_code=502, detail=str(error)) from None


def _securities_router(runtime: Runtime, access: _Access) -> APIRouter:
    router = APIRouter(
        prefix=f"{_API_PREFIX}/securities",
        dependencies=[Depends(access.require)],
        responses={401: {"description": "Niet ontgrendeld"}, 403: {"description": "Origin"}},
    )

    # Synchrone routes: FastAPI voert ze in een threadpool uit, buiten de eventloop.
    @router.get("")
    def list_securities() -> list[SecurityResponse]:
        securities = use_cases.list_securities(runtime.securities)
        return [SecurityResponse.from_contract(security) for security in securities]

    @router.post(
        "",
        status_code=201,
        responses={
            409: {"description": "Identiteit bestaat al"},
            422: {"description": "Ongeldige identiteit"},
            415: {"description": "Geen JSON"},
        },
    )
    def create_security(body: CreateSecurityRequest) -> SecurityResponse:
        try:
            security = use_cases.create_security(runtime.securities, body.to_contract())
        except InvalidIdentityError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        except DuplicateIdentityError as error:
            raise HTTPException(status_code=409, detail=str(error)) from None
        return SecurityResponse.from_contract(security)

    _security_search_routes(router, runtime)

    @router.get("/activiteit")
    def list_activiteit() -> list[activiteit.AandeelActiviteit]:
        return activiteit.voor_lijst(runtime.dossier, datetime.now(UTC))

    @router.get("/{security_id}/activiteit", responses={404: {"description": "Onbekend"}})
    def get_activiteit(security_id: UUID) -> activiteit.Activiteit:
        try:
            return activiteit.voor_aandeel(runtime.dossier, security_id, datetime.now(UTC))
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None

    @router.get("/{security_id}", responses={404: {"description": "Onbekend"}})
    def get_security(security_id: UUID) -> SecurityResponse:
        try:
            security = use_cases.get_security(runtime.securities, security_id)
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        return SecurityResponse.from_contract(security)

    @router.patch(
        "/{security_id}",
        responses={404: {"description": "Onbekend"}, 415: {"description": "Geen JSON"}},
    )
    def rename_security(security_id: UUID, body: RenameSecurityRequest) -> SecurityResponse:
        """Wijzigt de naam en geeft het volledige object terug, na de commit."""
        try:
            security = use_cases.rename_security(runtime.securities, security_id, body.name)
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except InvalidSecurityNameError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        return SecurityResponse.from_contract(security)

    @router.delete(
        "/{security_id}",
        status_code=204,
        response_class=Response,
        responses={
            204: {"description": "Verwijderd met het hele dossier"},
            404: {"description": "Onbekend"},
            409: {"description": "Er loopt een import, of de onderneming heeft een ander aandeel"},
        },
    )
    def delete_security(security_id: UUID) -> Response:
        """Verwijdert het aandeel met onderneming en het hele dossier; niet ongedaan te maken.
        Een documentbestand verdwijnt alleen als geen ander document dezelfde inhoud heeft."""
        try:
            use_cases.delete_security(
                runtime.dossier,
                runtime.evidence,
                runtime.import_lock,
                runtime.document_storage,
                runtime.document_file_lock,
                security_id,
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except ImportBusyError:
            raise HTTPException(status_code=409, detail="Er loopt al een import") from None
        except CompanyHasOtherSecurityError as error:
            raise HTTPException(status_code=409, detail=str(error)) from None
        return Response(status_code=204)

    return router


def _backups_router(runtime: Runtime, access: _Access) -> APIRouter:
    """Beheermenu: de back-updienst voert de aanvragen uit (202), niet de API zelf."""
    router = APIRouter(
        prefix=f"{_API_PREFIX}/backups",
        dependencies=[Depends(access.require)],
        responses={401: {"description": "Niet ontgrendeld"}, 403: {"description": "Origin"}},
    )
    busy: dict[int | str, dict[str, Any]] = {
        409: {"description": "Er loopt al een back-up of herstel"}
    }

    @router.get("")
    def backup_overview() -> BackupOverviewResponse:
        overview = use_cases.backup_overview(runtime.backups)
        return BackupOverviewResponse(
            files=[BackupFileResponse.from_contract(file) for file in overview.files],
            jobs=[BackupJobResponse.from_contract(job) for job in overview.jobs],
        )

    @router.post("", status_code=202, responses=busy)
    def request_backup() -> BackupJobResponse:
        try:
            job = use_cases.request_backup(runtime.backups)
        except BackupBusyError:
            raise HTTPException(
                status_code=409, detail="Er loopt al een back-up of herstel"
            ) from None
        return BackupJobResponse.from_contract(job)

    @router.post(
        "/{name}/restore", status_code=202, responses=busy | {404: {"description": "Onbekend"}}
    )
    def request_restore(
        name: Annotated[str, Path(pattern=BACKUP_NAME_PATTERN)],
    ) -> BackupJobResponse:
        """Herstelt de database naar deze back-up, na een back-up van de huidige stand."""
        try:
            job = use_cases.request_restore(runtime.backups, name)
        except BackupNotFoundError:
            raise HTTPException(status_code=404, detail="Back-up niet gevonden") from None
        except BackupBusyError:
            raise HTTPException(
                status_code=409, detail="Er loopt al een back-up of herstel"
            ) from None
        return BackupJobResponse.from_contract(job)

    return router


@contextmanager
def _reporting_identity_errors() -> Iterator[None]:
    try:
        yield
    except SecurityNotFoundError:
        raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
    except ListingNotFoundError:
        raise HTTPException(status_code=404, detail="Notering niet gevonden") from None
    except use_cases.MissingIsinError:
        raise HTTPException(
            status_code=422,
            detail="Dit effect heeft geen ISIN; de rapportage-identiteit is niet te zoeken.",
        ) from None
    except (InvalidSearchQueryError, InvalidIdentityError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    except DuplicateIdentityError as error:
        raise HTTPException(status_code=409, detail=str(error)) from None
    except ReportingSourceUnavailableError as error:
        logger.warning("Rapportagebron niet bereikbaar: %s", error)
        raise HTTPException(
            status_code=503,
            detail=f"De rapportagebron is niet bereikbaar ({error}); probeer het later.",
        ) from None


def _reporting_identity_router(runtime: Runtime, access: _Access) -> APIRouter:
    """Rapportage-identiteit: zoeken bij de rapportagebron en bevestigen op een notering."""
    router = APIRouter(
        prefix=f"{_API_PREFIX}/securities/{{security_id}}/reporting-identity",
        dependencies=[Depends(access.require)],
        responses={
            401: {"description": "Niet ontgrendeld"},
            403: {"description": "Origin"},
            404: {"description": "Onbekend effect of onbekende notering"},
        },
    )

    search_errors: dict[int | str, dict[str, Any]] = {
        422: {"description": "Zoekterm ongeldig of effect zonder ISIN"},
        503: {"description": "De rapportagebron is niet bereikbaar"},
    }
    existing_identity: dict[int | str, dict[str, Any]] = {
        409: {"description": "Het effect heeft al een rapportage-identiteit"},
    }

    @router.get("/search", responses=search_errors)
    def search_reporting_identity(
        security_id: UUID, q: Annotated[str, Query(max_length=1000)]
    ) -> ReportingIdentitySearchResponse:
        """Zoekt de onderneming op naam bij de rapportagebron; slaat niets op."""
        with _reporting_identity_errors():
            result = use_cases.search_reporting_identity(
                runtime.securities,
                runtime.reporting,
                security_id,
                query=q,
                now=datetime.now(UTC),
            )
        return ReportingIdentitySearchResponse.from_result(result)

    @router.post("/establish", responses=search_errors | existing_identity)
    def establish_reporting_identity(
        security_id: UUID,
    ) -> EstablishedReportingIdentity | ReportingIdentityChoice:
        """Stelt met bedrijfsnaam en ISIN de rapportage-identiteit vast."""
        with _reporting_identity_errors():
            result = use_cases.establish_reporting_identity(
                runtime.securities, runtime.reporting, security_id, now=datetime.now(UTC)
            )
        if isinstance(result, use_cases.ReportingIdentitySearch):
            return ReportingIdentityChoice(
                status="choice", search=ReportingIdentitySearchResponse.from_result(result)
            )
        status, security = result
        return EstablishedReportingIdentity(
            status=status, security=SecurityResponse.from_contract(security)
        )

    @router.post("/without-esef", responses=existing_identity)
    def mark_without_esef(security_id: UUID) -> SecurityResponse:
        """Legt vast dat het effect zonder ESEF verdergaat."""
        with _reporting_identity_errors():
            security = use_cases.mark_without_esef(
                runtime.securities, runtime.reporting, security_id, today=datetime.now(UTC).date()
            )
        return SecurityResponse.from_contract(security)

    @router.post(
        "",
        responses={
            409: {
                "description": "Het effect heeft al een identifier van deze bron op een notering"
            },
            415: {"description": "Geen JSON"},
            422: {"description": "Ongeldige identifier"},
        },
    )
    def confirm_reporting_identity(
        security_id: UUID, body: ConfirmReportingIdentityRequest
    ) -> SecurityResponse:
        """Slaat de bevestigde identifier op de notering op en geeft het effect na de commit."""
        with _reporting_identity_errors():
            security = use_cases.confirm_reporting_identity(
                runtime.securities,
                runtime.reporting,
                security_id,
                listing_id=body.listing_id,
                identifier=ReportingIdentifier(body.provider, body.code),
                today=datetime.now(UTC).date(),
                legal_name=body.legal_name,
            )
        return SecurityResponse.from_contract(security)

    return router


def _company_data_router(runtime: Runtime, access: _Access) -> APIRouter:  # noqa: PLR0915 — routes delen toegang en effectpad
    """Lokale bedrijfsdata en expliciete importhandelingen."""
    router = APIRouter(
        prefix=f"{_API_PREFIX}/securities/{{security_id}}",
        dependencies=[Depends(access.require)],
        responses={401: {"description": "Niet ontgrendeld"}, 404: {"description": "Onbekend"}},
    )

    @router.get("/company-data")
    def company_data(security_id: UUID) -> CompanyDataResponse:
        try:
            statuses = use_cases.company_data(
                runtime.securities, runtime.evidence, security_id, datetime.now(UTC)
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        return CompanyDataResponse(datasets=statuses, import_available=runtime.importer is not None)

    @router.post("/imports/eodhd/{dataset}")
    def import_eodhd(security_id: UUID, dataset: Dataset) -> DatasetStatus:
        try:
            result = use_cases.import_eodhd(
                runtime.securities,
                runtime.evidence,
                runtime.import_lock,
                runtime.importer,
                security_id=security_id,
                dataset=dataset,
                force=False,
                now=datetime.now(UTC),
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except MissingProviderIdentifierError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        except ImportBusyError:
            raise HTTPException(status_code=409, detail="Er loopt al een import") from None
        if result.record is not None and result.record.http_status != 200:
            raise HTTPException(
                status_code=503,
                detail="Leveranciersfout: " + (result.record.error or "geen bruikbaar antwoord"),
            )
        return result.status

    @router.post("/imports/sec")
    def import_sec_facts(security_id: UUID) -> SecFactsImportResponse:
        try:
            result = use_cases.import_sec_facts(
                runtime.securities,
                runtime.evidence,
                runtime.import_lock,
                runtime.sec_company_facts.fetch,
                security_id=security_id,
                now=datetime.now(UTC),
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except ImportBusyError:
            raise HTTPException(status_code=409, detail="Er loopt al een import") from None
        if result is None:
            return SecFactsImportResponse(status=None, message="geen CIK")
        if result.record is not None and result.record.outcome == "failed":
            raise HTTPException(
                status_code=503, detail="Leveranciersfout: " + (result.record.error or "SEC")
            )
        success = result.status.last_success
        return SecFactsImportResponse(
            status=result.status,
            message="geen 10-K" if success is not None and not success.fact_count else None,
        )

    @router.post("/imports/esef")
    def import_esef(security_id: UUID) -> ReportsImportResponse:
        try:
            outcomes = use_cases.import_reports(
                runtime.securities,
                runtime.evidence,
                runtime.import_lock,
                runtime.reporting,
                security_id=security_id,
                force=False,
                report_id=None,
                now=datetime.now(UTC),
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except MissingProviderIdentifierError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        except ImportBusyError:
            raise HTTPException(status_code=409, detail="Er loopt al een import") from None
        except ReportingSourceUnavailableError as error:
            raise HTTPException(status_code=503, detail=f"Leveranciersfout: {error}") from None
        return ReportsImportResponse(
            outcomes=list(outcomes),
            message=None if outcomes else "Het register gaf geen rapportages",
        )

    @router.get("/reports")
    def reports(security_id: UUID) -> ReportsStatus:
        try:
            return use_cases.local_reports(
                runtime.securities, runtime.evidence, security_id, datetime.now(UTC)
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except MissingProviderIdentifierError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None

    @router.get("/listings/{listing_id}/company-data/{dataset}")
    def company_dataset(
        security_id: UUID, listing_id: UUID, dataset: Dataset
    ) -> DatasetContentResponse:
        try:
            content = use_cases.company_dataset(
                runtime.securities,
                runtime.evidence,
                security_id,
                listing_id=listing_id,
                dataset=dataset,
                now=datetime.now(UTC),
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except ListingNotFoundError:
            raise HTTPException(status_code=404, detail="Notering niet gevonden") from None
        return DatasetContentResponse(
            status=content.status,
            prices=list(content.facts.prices),
            capital_actions=list(content.facts.capital_actions),
        )

    @router.get("/listings/{listing_id}/market-summary")
    def market_summary(security_id: UUID, listing_id: UUID) -> MarketSummary:
        """Koers en dividend voor het overzicht; alleen lokale gegevens, zonder leverancier."""
        try:
            return use_cases.market_summary(
                runtime.securities,
                runtime.evidence,
                security_id,
                listing_id=listing_id,
                now=datetime.now(UTC),
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except ListingNotFoundError:
            raise HTTPException(status_code=404, detail="Notering niet gevonden") from None

    return router


_DOCUMENT_TOO_LARGE = "Het bestand is groter dan 50 MB."
_DOCUMENT_CHUNK_BYTES = 1024 * 1024


async def _read_document(request: Request) -> bytes:
    """De ruwe body, hoogstens 50 MB; daarboven 413 zonder verder te lezen."""
    length = request.headers.get("Content-Length", "")
    if length.isdigit() and int(length) > DOCUMENT_MAX_BYTES:
        raise HTTPException(status_code=413, detail=_DOCUMENT_TOO_LARGE)
    content = bytearray()
    while True:  # ASGI-berichten: een afgebroken upload wordt een 400, geen 500
        message = await request.receive()
        if message["type"] == "http.disconnect":
            raise HTTPException(status_code=400, detail="Upload afgebroken")
        content += message.get("body", b"")
        if len(content) > DOCUMENT_MAX_BYTES:
            raise HTTPException(status_code=413, detail=_DOCUMENT_TOO_LARGE)
        if not message.get("more_body", False):
            return bytes(content)


def _sentence(reason: str) -> str:
    """Een korte reden als zin: hoofdletter en punt."""
    reason = reason.strip()
    if not reason:
        return reason
    reason = reason[0].upper() + reason[1:]
    return reason if reason.endswith(".") else f"{reason}."


def _content_disposition(filename: str) -> str:
    """Altijd als download; een ASCII-terugvalnaam en de volledige naam als UTF-8."""
    fallback = "".join(ch if " " <= ch <= "~" and ch not in '"\\;%' else "_" for ch in filename)
    return f"attachment; filename=\"{fallback}\"; filename*=UTF-8''{quote(filename, safe='')}"


def _file_chunks(content: BinaryIO) -> Iterator[bytes]:
    with content:
        while chunk := content.read(_DOCUMENT_CHUNK_BYTES):
            yield chunk


def _extract_in_background(
    runtime: Runtime, security_id: UUID, document_id: UUID, run_id: UUID
) -> None:
    """Achtergrondtaak na het antwoord. Een fout bij vastleggen wordt `mislukt`; alleen als
    ook dat niet lukt, blijft de status `bezig` (opnieuw starten blijft mogelijk). Alleen
    het fouttype in het logboek. Na een geslaagde extractie van een jaarverslag of
    kwartaalbericht volgt de figure-run (documentcijfers)."""
    try:
        extraction = use_cases.run_extraction(
            runtime.evidence,
            runtime.document_reader,
            security_id,
            document_id,
            run_id,
            lambda: datetime.now(UTC),
        )
    except Exception as error:
        logger.error(
            "Tekstextractie niet vastgelegd (document %s): %s", document_id, type(error).__name__
        )
        return
    try:
        use_cases.read_figures_after_extraction(
            runtime.securities,
            runtime.evidence,
            runtime.figure_reader,
            security_id,
            document_id,
            extraction,
            lambda: datetime.now(UTC),
            recovery=runtime.figure_run_recovery,
        )
    except Exception as error:
        logger.error("Cijfers niet vastgelegd (document %s): %s", document_id, type(error).__name__)


def _figures_in_background(
    runtime: Runtime, security_id: UUID, document_id: UUID, run_id: UUID
) -> None:
    """Achtergrondtaak na het antwoord, zoals `_extract_in_background`: een fout wordt
    `mislukt`, zo nodig bij het volgende verzoek aan Documenten. Alleen het fouttype
    in het logboek, nooit documenttekst of uitvoer van de CLI."""
    try:
        use_cases.run_figure_run(
            runtime.securities,
            runtime.evidence,
            runtime.figure_reader,
            security_id,
            document_id,
            run_id,
            lambda: datetime.now(UTC),
            recovery=runtime.figure_run_recovery,
        )
    except Exception as error:
        logger.error("Cijfers niet vastgelegd (document %s): %s", document_id, type(error).__name__)


def _source_check_in_background(
    runtime: Runtime,
    security_id: UUID,
    runs: tuple[tuple[UUID, UUID], ...],
    extra: tuple[tuple[str, str], ...],
) -> None:
    """Broncontrole-opdracht: de gestarte cijferruns na elkaar, elk zoals
    `_figures_in_background`, met de extra vraag."""
    for document_id, run_id in runs:
        try:
            use_cases.run_figure_run(
                runtime.securities,
                runtime.evidence,
                runtime.figure_reader,
                security_id,
                document_id,
                run_id,
                lambda: datetime.now(UTC),
                recovery=runtime.figure_run_recovery,
                extra=extra,
            )
        except Exception as error:
            logger.error(
                "Cijfers niet vastgelegd (document %s): %s", document_id, type(error).__name__
            )


def _report_search_in_background(runtime: Runtime, security_id: UUID, run_id: UUID) -> None:
    """Achtergrondtaak na het antwoord: zoeken, kandidaten verwerken, daarna per nieuw
    document de extractie en figure-run zoals bij een handmatig toegevoegd document. Alleen
    het fouttype in het logboek, nooit uitvoer van de CLI of paginatekst."""
    try:
        done = use_cases.run_report_search(
            runtime.securities,
            runtime.evidence,
            runtime.document_storage,
            runtime.document_file_lock,
            runtime.web_source,
            runtime.report_finders,
            security_id,
            run_id,
            lambda: datetime.now(UTC),
        )
    except Exception as error:
        logger.error("Zoekrun niet vastgelegd (aandeel %s): %s", security_id, type(error).__name__)
        return
    for document in done.added:
        if document.extraction is not None:
            _extract_in_background(runtime, security_id, document.id, document.extraction.run_id)


def _report_search_router(runtime: Runtime, access: _Access) -> APIRouter:
    """Rapporten zoeken (rapporten-zoeken): de enige route naast "document toevoegen vanaf
    URL" die iets van het web ophaalt, via dezelfde webbron."""
    router = APIRouter(
        prefix=f"{_API_PREFIX}/securities/{{security_id}}/report-searches",
        dependencies=[Depends(access.require)],
        responses={
            401: {"description": "Niet ontgrendeld"},
            403: {"description": "Origin"},
            404: {"description": "Onbekend"},
        },
    )

    @router.post("", status_code=202)
    def start_report_search(
        security_id: UUID, background_tasks: BackgroundTasks
    ) -> ReportSearchResponse:
        """Start een zoekrun, ook als er al een loopt; die is daarmee ingehaald. Antwoordt met
        `bezig` (of meteen `gereed` met "niets te zoeken"); zoeken en ophalen lopen op de
        achtergrond."""
        try:
            started = use_cases.start_report_search(
                runtime.securities,
                runtime.evidence,
                security_id,
                runtime.report_provider,
                datetime.now(UTC),
                date.today(),
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        if started.status == "bezig":
            background_tasks.add_task(
                _report_search_in_background, runtime, security_id, started.id
            )
        return ReportSearchResponse.from_contract(started)

    @router.get("/latest")
    def latest_report_search(security_id: UUID) -> ReportSearchResponse | None:
        """De laatst gestarte zoekrun; leeg als er nooit is gezocht."""
        try:
            found = use_cases.report_search(runtime.securities, runtime.evidence, security_id)
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        return None if found is None else ReportSearchResponse.from_contract(found)

    @router.get("/open-periods")
    def open_report_periods(security_id: UUID) -> list[OpenPeriodResponse]:
        """Elke periode die een zoekrun van dit aandeel vroeg en die geen actief document dekt,
        met de laatste kandidaat voor dat label; nieuwste periode-eind eerst. Zonder netwerk."""
        try:
            found = use_cases.open_report_periods(runtime.securities, runtime.evidence, security_id)
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        return [OpenPeriodResponse.from_contract(item) for item in found]

    @router.get("/actualiteit")
    def report_actualiteit(security_id: UUID) -> DocumentActualiteitResponse:
        """De actualiteit van de documenten voor een advies, met peildatum vandaag. Zonder
        netwerk."""
        try:
            found = use_cases.document_actualiteit(
                runtime.securities, runtime.evidence, security_id, date.today()
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        return DocumentActualiteitResponse.from_contract(found)

    return router


def _documents_router(runtime: Runtime, access: _Access) -> APIRouter:  # noqa: PLR0915 — routes delen toegang en effectpad
    """Documenten per aandeel: toevoegen als ruwe body, lijst, ophalen als download en
    verwijderen. Een nieuw document start de tekstextractie op de achtergrond."""
    router = APIRouter(
        prefix=f"{_API_PREFIX}/securities/{{security_id}}/documents",
        dependencies=[Depends(access.require)],
        responses={
            401: {"description": "Niet ontgrendeld"},
            403: {"description": "Origin"},
            404: {"description": "Onbekend"},
        },
    )
    upload_body = {
        "required": True,
        "content": {
            media_type: {"schema": {"type": "string", "format": "binary"}}
            for media_type in DOCUMENT_MEDIA_TYPES
        },
    }

    @router.get("")
    def list_documents(
        security_id: UUID, snapshot_id: UUID | None = None
    ) -> list[DocumentListItemResponse]:
        """Nieuwste eerst, elk met de gevolgen van verwijderen."""
        try:
            documents = verwijderen.documenten(runtime.dossier, security_id, snapshot_id)
            periods = use_cases.document_periods(runtime.securities, runtime.evidence, security_id)
        except SecurityNotFoundError, InvalidSnapshotError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        return [
            DocumentListItemResponse(
                **DocumentResponse.from_contract(
                    document, periods.get(document.id, ())
                ).model_dump(),
                gevolgen=VerwijdergevolgenResponse.from_contract(gevolgen),
            )
            for document, gevolgen in documents
        ]

    @router.post(
        "",
        status_code=201,
        openapi_extra={"requestBody": upload_body},
        responses={
            200: {"model": DocumentResponse, "description": "Hetzelfde bestand bestond al"},
            413: {"description": "Groter dan 50 MB"},
            422: {"description": "Leeg, geen PDF of UTF-8-tekst, of ongeldig brontype"},
        },
    )
    async def add_document(  # noqa: PLR0913, PLR0917 — elke queryparameter is een argument
        security_id: UUID,
        filename: Annotated[str, Query(min_length=1, max_length=1024)],
        source_type: DocumentSourceType,
        request: Request,
        response: Response,
        background_tasks: BackgroundTasks,
        source_description: Annotated[
            str | None, Query(max_length=DOCUMENT_SOURCE_DESCRIPTION_MAX_LENGTH)
        ] = None,
        source_url: str | None = None,
    ) -> DocumentResponse:
        """Het bestand als body met zijn eigen Content-Type; naam, brontype en (bij `overig`)
        omschrijving als queryparameters. Hetzelfde bestand opnieuw geeft het bestaande
        document met zijn bewaarde brontype. Een nieuw document antwoordt met extractie
        `bezig`; de extractie loopt daarna op de achtergrond."""
        content = await _read_document(request)
        upload = DocumentUpload(
            filename,
            request.headers.get("Content-Type", ""),
            content,
            source_type,
            source_description,
            source_url,
        )
        try:
            added = await run_in_threadpool(
                use_cases.add_document,
                runtime.securities,
                runtime.evidence,
                runtime.document_storage,
                runtime.document_file_lock,
                security_id,
                upload,
                datetime.now(UTC),
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except InvalidDocumentError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        if not added.created:
            response.status_code = 200
        elif added.document.extraction is not None:
            background_tasks.add_task(
                _extract_in_background,
                runtime,
                security_id,
                added.document.id,
                added.document.extraction.run_id,
            )
        return DocumentResponse.from_contract(added.document)

    @router.patch(
        "/{document_id}",
        responses={
            415: {"description": "Geen JSON"},
            422: {"description": "Ongeldig brontype of omschrijving"},
        },
    )
    def set_document_source(
        security_id: UUID, document_id: UUID, body: DocumentSourceRequest
    ) -> DocumentResponse:
        """Corrigeert alleen brontype en omschrijving; bestand en hash blijven gelijk."""
        try:
            document = use_cases.set_document_source(
                runtime.evidence,
                security_id,
                document_id,
                body.source_type,
                body.source_description,
            )
        except DocumentNotFoundError:
            raise HTTPException(status_code=404, detail="Document niet gevonden") from None
        except InvalidDocumentError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        return DocumentResponse.from_contract(document)

    @router.delete(
        "/{document_id}",
        status_code=204,
        response_class=Response,
        responses={
            204: {"description": "Verwijderd met alles erop"},
            200: {
                "model": DocumentIngetrokkenResponse,
                "description": "Ingetrokken: een keuze, snapshot of citaat gebruikt het document",
            },
            409: {
                "model": DocumentDeleteConflictResponse,
                "description": "Meer verlies dan bevestigd, of intrekken werd verwijderen; niets",
            },
        },
    )
    def delete_document(
        security_id: UUID,
        document_id: UUID,
        uitkomst: Annotated[Literal["verwijderen", "intrekken"] | None, Query()] = None,
        waarnemingen: Annotated[int, Query(ge=0)] = 0,
        ingetrokken_keuzes: Annotated[int, Query(ge=0)] = 0,
    ) -> Response:
        """Verwijdert het document met herkomst, tekst, cijferruns, alle waarnemingen erop en
        hun ingetrokken keuzes; niet ongedaan te maken. Alleen met de bevestigde `uitkomst` en
        minstens de actuele aantallen (zie `gevolgen` in de lijst). Het bestand verdwijnt
        alleen als geen ander document dezelfde inhoud heeft.

        Houdt een keuze, snapshot of citaat het tegen, dan wordt het ingetrokken: het blijft
        met bestand en tekst bestaan en komt terug met zijn intrekmoment en tegenhouders."""
        bevestiging = (
            None
            if uitkomst is None
            else verwijderen.Bevestiging(uitkomst, waarnemingen, ingetrokken_keuzes)
        )
        try:
            ingetrokken = verwijderen.document_verwijderen(
                runtime.dossier,
                runtime.evidence,
                runtime.document_storage,
                runtime.document_file_lock,
                security_id,
                document_id,
                bevestiging,
            )
        except SecurityNotFoundError, DocumentNotFoundError:
            raise HTTPException(status_code=404, detail="Document niet gevonden") from None
        except InvalidObservationError as error:
            body = DocumentDeleteConflictResponse(detail=str(error), gevolgen=None)
            return JSONResponse(body.model_dump(mode="json"), status_code=409)
        except verwijderen.GevolgenGewijzigdError as error:
            body = DocumentDeleteConflictResponse(
                detail=str(error),
                gevolgen=VerwijdergevolgenResponse.from_contract(error.gevolgen),
            )
            return JSONResponse(body.model_dump(mode="json"), status_code=409)
        if ingetrokken is None:
            return Response(status_code=204)
        response = DocumentIngetrokkenResponse(
            **DocumentResponse.from_contract(ingetrokken.document).model_dump(),
            tegenhouders=[_tegenhouder(t) for t in ingetrokken.tegenhouders],
        )
        return JSONResponse(response.model_dump(mode="json"))

    @router.get(
        "/{document_id}",
        response_class=StreamingResponse,
        responses={
            200: {
                "description": "Het oorspronkelijke bestand, als download",
                "content": {media_type: {} for media_type in DOCUMENT_MEDIA_TYPES},
            },
            500: {"description": "Het bestand ontbreekt in de documentopslag"},
        },
    )
    def download_document(
        security_id: UUID, document_id: UUID, snapshot_id: UUID | None = None
    ) -> Response:
        try:
            owner = use_cases.document_owner(runtime.dossier, security_id, document_id, snapshot_id)
            download = use_cases.open_document(runtime.evidence, owner, document_id)
        except DocumentNotFoundError, InvalidSnapshotError:
            raise HTTPException(status_code=404, detail="Document niet gevonden") from None
        except DocumentFileUnavailableError as error:
            logger.error("Documentbestand niet beschikbaar (document %s): %s", document_id, error)
            return JSONResponse(
                {
                    "detail": "Het bestand van dit document ontbreekt in de documentopslag.",
                    "request_id": _request_id.get(),
                },
                status_code=500,
            )
        document = download.document
        media_type = document.media_type
        return StreamingResponse(
            _file_chunks(download.content),
            media_type=f"{media_type}; charset=utf-8" if media_type == "text/plain" else media_type,
            headers={
                "Content-Disposition": _content_disposition(document.filename),
                "Content-Length": str(document.size_bytes),
                "X-Content-Type-Options": "nosniff",
                # Ook rechtstreeks geopend nooit als pagina met scripts in AIMM.
                "Content-Security-Policy": "sandbox",
            },
        )

    return router


def _document_url_router(runtime: Runtime, access: _Access) -> APIRouter:
    """Document toevoegen vanaf een URL: de enige route die iets van het web ophaalt."""
    router = APIRouter(
        prefix=f"{_API_PREFIX}/securities/{{security_id}}/documents",
        dependencies=[Depends(access.require)],
        responses={
            401: {"description": "Niet ontgrendeld"},
            403: {"description": "Origin"},
            404: {"description": "Onbekend"},
        },
    )

    @router.post(
        "/url",
        status_code=201,
        responses={
            200: {"model": DocumentResponse, "description": "Dezelfde inhoud bestond al"},
            415: {"description": "Geen JSON"},
            422: {
                "description": "Ongeldige of geweigerde URL, niet-ondersteund mediatype, te "
                "groot antwoord of ongeldig brontype"
            },
            502: {"description": "De bron is niet bereikbaar of gaf een fout, met de reden"},
        },
    )
    def add_document_from_url(
        security_id: UUID,
        body: DocumentUrlRequest,
        response: Response,
        background_tasks: BackgroundTasks,
    ) -> DocumentResponse:
        """Haalt één URL op (PDF, HTML of platte tekst) en voegt die toe zoals een upload,
        met de herkomst. Dezelfde inhoud geeft het bestaande document, ook als het is
        ingetrokken; een nieuwe URL komt er dan bij als herkomst. Een nieuw document
        antwoordt met extractie `bezig`; de extractie loopt daarna op de achtergrond."""
        try:
            added = use_cases.add_document_from_url(
                runtime.securities,
                runtime.evidence,
                runtime.document_storage,
                runtime.document_file_lock,
                runtime.web_source,
                security_id,
                body.url,
                body.source_type,
                body.source_description,
                datetime.now(UTC),
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except (InvalidDocumentError, WebSourceRefusedError) as error:
            raise HTTPException(status_code=422, detail=_sentence(str(error))) from None
        except WebSourceUnavailableError as error:
            raise HTTPException(
                status_code=502, detail=f"De bron gaf geen document: {error}."
            ) from None
        if not added.created:
            response.status_code = 200
        elif added.document.extraction is not None:
            background_tasks.add_task(
                _extract_in_background,
                runtime,
                security_id,
                added.document.id,
                added.document.extraction.run_id,
            )
        return DocumentResponse.from_contract(added.document)

    return router


def _document_text_router(runtime: Runtime, access: _Access) -> APIRouter:
    """Tekstextractie van een document (F2.8): opnieuw starten, en de tekst per fysieke
    PDF-pagina of tekstpassage. Geen tekst in logboek of foutmelding."""
    router = APIRouter(
        prefix=f"{_API_PREFIX}/securities/{{security_id}}/documents/{{document_id}}",
        dependencies=[Depends(access.require)],
        responses={
            401: {"description": "Niet ontgrendeld"},
            403: {"description": "Origin"},
            404: {"description": "Onbekend"},
        },
    )

    @router.post("/extraction", status_code=202)
    def start_extraction(
        security_id: UUID, document_id: UUID, background_tasks: BackgroundTasks
    ) -> ExtractionResponse:
        """Start de extractie (opnieuw), ook als er al een loopt; de nieuwe uitkomst
        vervangt de vorige in één transactie. Antwoordt met `bezig`."""
        try:
            started = use_cases.start_extraction(
                runtime.evidence, security_id, document_id, datetime.now(UTC)
            )
        except DocumentNotFoundError:
            raise HTTPException(status_code=404, detail="Document niet gevonden") from None
        background_tasks.add_task(
            _extract_in_background, runtime, security_id, document_id, started.run_id
        )
        return ExtractionResponse.model_validate(asdict(started))

    @router.post(
        "/figures",
        status_code=202,
        responses={422: {"description": "Geen jaarverslag of kwartaalbericht"}},
    )
    def start_figures(
        security_id: UUID, document_id: UUID, background_tasks: BackgroundTasks
    ) -> FigureRunResponse:
        """Cijfers opnieuw lezen (documentcijfers): start een nieuwe figure-run, ook als er al
        een loopt; die is daarmee ingehaald. Antwoordt met `bezig`; de modelbeurt loopt op
        de achtergrond."""
        try:
            started = use_cases.start_figure_run(
                runtime.evidence,
                security_id,
                document_id,
                runtime.figure_reader.provider,
                datetime.now(UTC),
            )
        except DocumentNotFoundError:
            raise HTTPException(status_code=404, detail="Document niet gevonden") from None
        except InvalidDocumentError as error:
            raise HTTPException(status_code=422, detail=_sentence(str(error))) from None
        background_tasks.add_task(
            _figures_in_background, runtime, security_id, document_id, started.id
        )
        return FigureRunResponse.model_validate(asdict(started))

    @router.get("/passages/{position}")
    def get_passage(
        security_id: UUID,
        document_id: UUID,
        position: Annotated[int, Path(ge=1, le=2_147_483_647)],
        snapshot_id: UUID | None = None,
    ) -> PassageResponse:
        """De tekst van één fysieke PDF-pagina of tekstpassage, genummerd vanaf 1."""
        try:
            owner = use_cases.document_owner(runtime.dossier, security_id, document_id, snapshot_id)
            passage = use_cases.document_passage(runtime.evidence, owner, document_id, position)
        except DocumentNotFoundError, InvalidSnapshotError:
            raise HTTPException(status_code=404, detail="Document niet gevonden") from None
        except PassageNotFoundError:
            raise HTTPException(status_code=404, detail="Pagina of passage niet gevonden") from None
        return PassageResponse.model_validate(asdict(passage))

    return router


def _passage_search_router(runtime: Runtime, access: _Access) -> APIRouter:
    """Zoeken in de uitgelezen tekst van de documenten van een aandeel (F2.8 zoeken); alleen
    lokaal, zonder leverancier of web. Geen zoekterm of tekst in het logboek."""
    router = APIRouter(
        prefix=f"{_API_PREFIX}/securities/{{security_id}}",
        dependencies=[Depends(access.require)],
        responses={
            401: {"description": "Niet ontgrendeld"},
            403: {"description": "Origin"},
            404: {"description": "Onbekend effect"},
        },
    )

    @router.get(
        "/passages",
        responses={422: {"description": "Lege, te lange of ongeldige zoekterm"}},
    )
    def search_passages(security_id: UUID, q: str) -> PassageSearchResponse:
        """Zoek met `websearch_to_tsquery` (woorden, `"woordgroep"`, `-woord`) in het Engels
        en het Nederlands, in documenten met extractie `gereed`; ook ingetrokken documenten."""
        try:
            found = use_cases.search_passages(runtime.securities, runtime.evidence, security_id, q)
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except InvalidPassageTermError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        return PassageSearchResponse.model_validate(asdict(found))

    return router


def _confirmation_router(runtime: Runtime, access: _Access) -> APIRouter:
    """Bevestiging, waarnemingen en keuzes (F2.9): alleen lokaal, geen leverancier of register.
    Een weigering van Evidence wordt 422 met de melding; er is dan niets opgeslagen."""
    router = APIRouter(
        prefix=f"{_API_PREFIX}/securities/{{security_id}}",
        dependencies=[Depends(access.require)],
        responses={
            401: {"description": "Niet ontgrendeld"},
            403: {"description": "Origin"},
            404: {"description": "Onbekend effect"},
        },
    )
    refused: dict[int | str, dict[str, Any]] = {
        415: {"description": "Geen JSON"},
        422: {"description": "Ongeldige invoer of geweigerd, met de reden"},
    }

    @router.get("/confirmation")
    def confirmation(security_id: UUID) -> ConfirmationResponse:
        """Per begrip en periode wat de bronnen zeggen, met ontbrekende combinaties,
        ingetrokken waarnemingen en keuzes; alleen lokaal lezen."""
        try:
            view = use_cases.confirmation(
                runtime.securities, runtime.evidence, security_id, datetime.now(UTC)
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except MissingProviderIdentifierError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        return ConfirmationResponse(
            calendar=[FiscalPeriodResponse.from_contract(p) for p in view.calendar],
            missing_sources=list(view.missing),
            gaps=list(view.overview.gaps),
            rows=[
                ConfirmationRowResponse.from_contract(
                    row,
                    None
                    if row.calendar_label is None
                    else view.waits.get((row.concept, row.calendar_label)),
                    view.locations,
                )
                for row in view.overview.rows
            ],
            source_rule=SOURCE_RULE,
            checks=list(view.overview.checks),
            model_scope_reason=view.overview.model_scope_reason,
        )

    @router.post("/observations", status_code=201, responses=refused)
    def record_observation(security_id: UUID, body: ObservationRequest) -> ObservationResponse:
        """Legt een documentwaarde vast voor de onderneming van het effect."""
        observation = ObservationInput(
            body.concept,
            body.period,
            body.value,
            body.currency,
            body.document_id,
            body.position,
            body.reason,
            body.corrects,
            body.validity,
        )
        try:
            recorded = use_cases.record_observation(
                runtime.securities,
                runtime.evidence,
                security_id,
                observation,
                datetime.now(UTC),
                marktbegrip_lock=runtime.marktbegrip_lock,
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except (InvalidObservationError, MissingProviderIdentifierError) as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        return ObservationResponse.from_contract(
            recorded, *use_cases.observation_locations(runtime.evidence, (recorded,))
        )

    @router.post("/observations/{observation_id}/withdrawal", responses=refused)
    def withdraw_observation(
        security_id: UUID, observation_id: UUID, body: WithdrawalRequest
    ) -> ObservationResponse:
        """Trekt een waarneming in, met reden; zij blijft zichtbaar als ingetrokken."""
        try:
            withdrawn = use_cases.withdraw_observation(
                runtime.securities, runtime.evidence, security_id, observation_id, body.reason
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except InvalidObservationError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        return ObservationResponse.from_contract(
            withdrawn, *use_cases.observation_locations(runtime.evidence, (withdrawn,))
        )

    @router.post("/choices", status_code=201, responses=refused)
    def record_choice(security_id: UUID, body: ChoiceRequest) -> ChoiceResponse:
        """Kiest een bronwaarde, met reden; met oorsprong, bronpad en waarde alleen precies
        die getoonde waarde."""
        choice = ChoiceInput(
            body.concept,
            body.period,
            body.source,
            body.reason,
            body.origin,
            body.source_path,
            body.value,
        )
        try:
            recorded = use_cases.record_choice(
                runtime.securities, runtime.evidence, security_id, choice, datetime.now(UTC)
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except (InvalidChoiceError, MissingProviderIdentifierError) as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        return ChoiceResponse.from_contract(recorded)

    @router.post("/choices/{choice_id}/withdrawal", responses=refused)
    def withdraw_choice(
        security_id: UUID, choice_id: UUID, body: WithdrawalRequest
    ) -> ChoiceResponse:
        """Trekt een keuze in, met reden; daarna geldt weer de vorige keuze, of geen."""
        try:
            withdrawn = use_cases.withdraw_choice(
                runtime.securities, runtime.evidence, security_id, choice_id, body.reason
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except InvalidChoiceError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        return ChoiceResponse.from_contract(withdrawn)

    return router


def _snapshot_router(runtime: Runtime, access: _Access) -> APIRouter:
    """Snapshots van de onderneming van het effect (F2.9): maken, lijst, detail en verwijderen;
    alleen lokaal. Geen wijzigroute: een snapshot verandert nooit."""
    router = APIRouter(
        prefix=f"{_API_PREFIX}/securities/{{security_id}}/snapshots",
        dependencies=[Depends(access.require)],
        responses={
            401: {"description": "Niet ontgrendeld"},
            403: {"description": "Origin"},
            404: {"description": "Onbekend effect of snapshot"},
        },
    )

    @router.post(
        "",
        status_code=201,
        responses={
            200: {"model": SnapshotResponse, "description": "Bestond al met dezelfde inhoud"},
            415: {"description": "Geen JSON"},
            422: {"description": "Ongeldige invoer of geweigerd, met de reden"},
        },
    )
    def make_snapshot(
        security_id: UUID, body: SnapshotRequest, response: Response
    ) -> SnapshotResponse:
        """Maakt een snapshot op de peildatum (standaard vandaag): 201 als het nieuw is, 200
        met het bestaande snapshot bij dezelfde inhoud."""
        try:
            made = use_cases.make_snapshot(
                runtime.securities,
                runtime.evidence,
                security_id,
                body.reference_date,
                datetime.now(UTC),
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except (InvalidSnapshotError, MissingProviderIdentifierError) as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        if not made.created:
            response.status_code = 200
        return SnapshotResponse.with_locations(
            made.snapshot, use_cases.snapshot_locations(runtime.evidence, made.snapshot)
        )

    @router.get("")
    def list_snapshots(security_id: UUID) -> list[SnapshotSummaryResponse]:
        """De snapshots van de onderneming van het effect, nieuwste eerst."""
        try:
            found = use_cases.snapshots(runtime.securities, runtime.evidence, security_id)
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        return [SnapshotSummaryResponse.from_contract(s) for s in reversed(found)]

    @router.get("/{snapshot_id}")
    def get_snapshot(security_id: UUID, snapshot_id: UUID) -> SnapshotResponse:
        """Eén snapshot; onbekend of van een andere onderneming geeft 404."""
        try:
            found = use_cases.snapshot(
                runtime.securities, runtime.evidence, security_id, snapshot_id
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except InvalidSnapshotError as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        return SnapshotResponse.with_locations(
            found, use_cases.snapshot_locations(runtime.evidence, found)
        )

    @router.delete(
        "/{snapshot_id}", status_code=204, response_model=None, responses=_DELETE_RESPONSES
    )
    def delete_snapshot(
        security_id: UUID, snapshot_id: UUID, analyses: Bevestigd = None
    ) -> Response:
        """Verwijdert het snapshot met elke analyse erop en hun varianten, alleen als die
        precies de bevestigde `analyses` zijn; niet ongedaan te maken."""
        try:
            verwijderen.snapshot_verwijderen(
                runtime.dossier, security_id, snapshot_id, frozenset(analyses or ())
            )
        except SecurityNotFoundError, nieuwe_analyse.SnapshotNotFoundError:
            raise HTTPException(status_code=404, detail="Snapshot niet gevonden") from None
        except verwijderen.AnalysesGewijzigdError as error:
            return _delete_conflict(error)
        return Response(status_code=204)

    return router


class BeslisprofielRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    q: Decimal
    houdgrens: Decimal | None
    verliesbudget: Decimal
    concentratiegrens: Decimal


def _beslisprofiel_router(runtime: Runtime, access: _Access) -> APIRouter:
    router = APIRouter(
        prefix=f"{_API_PREFIX}/beslisprofiel",
        dependencies=[Depends(access.require)],
        responses={401: {"description": "Niet ontgrendeld"}},
    )

    @router.get("")
    def get_profiel() -> Beslisprofiel:
        return use_cases.lees_beslisprofiel(runtime.analytics)

    @router.put(
        "",
        responses={403: {"description": "Origin"}, 415: {"description": "Mediatype"}},
    )
    def put_profiel(body: BeslisprofielRequest) -> Beslisprofiel:
        try:
            return use_cases.schrijf_beslisprofiel(
                runtime.analytics,
                Beslisprofiel(body.q, body.houdgrens, body.verliesbudget, body.concentratiegrens),
            )
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None

    return router


def _prompts_router(access: _Access) -> APIRouter:
    router = APIRouter(
        prefix=f"{_API_PREFIX}/prompts",
        dependencies=[Depends(access.require)],
        responses={401: {"description": "Niet ontgrendeld"}},
    )

    @router.get("")
    def get_prompts() -> list[Prompt]:
        """De actuele prompts van de AI-beurten, alleen lezen (spec 34)."""
        return list(prompts())

    return router


_Kans = Annotated[Decimal, Field(ge=0, allow_inf_nan=False)]
_Norm = Annotated[Decimal, Field(gt=0, le=1, allow_inf_nan=False)]


class Kansen(BaseModel):
    """Scenariokansen in één willekeurige schaal; de rekenkern normaliseert ze."""

    model_config = ConfigDict(extra="forbid")
    positief: _Kans
    basis: _Kans
    tegenvaller: _Kans
    negatief: _Kans

    @model_validator(mode="after")
    def _som(self) -> Kansen:
        if self.positief + self.basis + self.tegenvaller + self.negatief <= 0:
            raise ValueError("de som van de kansen moet groter zijn dan nul")
        return self


class Normen(BaseModel):
    """Alleen de gegeven normen gelden voor deze analyse; een weggelaten norm volgt de ouder."""

    model_config = ConfigDict(extra="forbid")
    q: _Norm | None = None
    houdgrens: _Norm | None = None
    verliesbudget: _Norm | None = None
    concentratiegrens: _Norm | None = None


class NewAnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ouder_id: UUID
    snapshot_id: UUID
    kansen: Kansen | None = None
    normen: Normen | None = None
    reden: StrictStr | None = None

    @model_validator(mode="after")
    def _reden(self) -> NewAnalysisRequest:
        if (self.kansen is not None or self.normen is not None) and not (
            self.reden and self.reden.strip()
        ):
            raise ValueError("reden is verplicht bij eigen kansen of normen")
        return self

    def eigen(self) -> nieuwe_analyse.Uitgangspunten | None:
        if self.kansen is None and self.normen is None:
            return None
        kansen = (
            None
            if self.kansen is None
            else {
                "positief": self.kansen.positief,
                "basis": self.kansen.basis,
                "bescheiden tegenvaller": self.kansen.tegenvaller,
                "negatief": self.kansen.negatief,
            }
        )
        normen = (
            None
            if self.normen is None
            else {
                k: v
                for k, v in self.normen.model_dump(exclude_unset=True).items()
                if v is not None or k == "houdgrens"
            }
        )
        return nieuwe_analyse.Uitgangspunten(str(self.reden).strip(), kansen, normen)


class DecisionRequest(BaseModel):
    keuze: Keuze
    reden: StrictStr
    aanbeveling_id: UUID | None = None


def _aanbeveling_achtergrond(
    runtime: Runtime,
    security_id: UUID,
    opdracht: Aanbevelingsopdracht,
) -> None:
    def actualiseren(extra: bool) -> None:
        search = use_cases.start_aanbeveling_report_search(
            runtime.dossier,
            security_id,
            opdracht,
            runtime.report_provider,
            datetime.now(UTC),
            extra=extra,
        )
        if search is None:
            return
        done = use_cases.run_report_search(
            runtime.securities,
            runtime.evidence,
            runtime.document_storage,
            runtime.document_file_lock,
            runtime.web_source,
            runtime.report_finders,
            security_id,
            search.id,
            lambda: datetime.now(UTC),
        )
        for document in done.added:
            if document.extraction is not None:
                use_cases.run_extraction(
                    runtime.evidence,
                    runtime.document_reader,
                    security_id,
                    document.id,
                    document.extraction.run_id,
                    lambda: datetime.now(UTC),
                )

    aanbevelingsopdracht.uitvoer(runtime.dossier, opdracht, runtime.adviesschrijver, actualiseren)


def _analyses_router(runtime: Runtime, access: _Access) -> APIRouter:  # noqa: PLR0915 — routes delen toegang en effectpad
    router = APIRouter(
        prefix=f"{_API_PREFIX}/securities/{{security_id}}/analyses",
        dependencies=[Depends(access.require)],
        responses={
            401: {"description": "Niet ontgrendeld"},
            403: {"description": "Origin"},
            404: {"description": "Onbekend effect of analyse"},
        },
    )

    @router.get("")
    def list_analyses(security_id: UUID) -> tuple[analysis_read.AnalyseSamenvatting, ...]:
        try:
            return analysis_read.analyses(runtime.dossier, security_id)
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None

    @router.post(
        "",
        status_code=201,
        responses={
            200: {"description": "Bestond al met dezelfde opgeloste invoer en rekenversie"},
            415: {"description": "Verwacht application/json"},
            422: {"description": "Ongeldige invoer of geweigerd, met begrip en reden"},
        },
    )
    def create_analysis(
        security_id: UUID,
        body: NewAnalysisRequest,
        response: Response,
        background_tasks: BackgroundTasks,
    ) -> nieuwe_analyse.NieuweAnalyse:
        """Nieuwe analyse: de aannames van `ouder_id` op `snapshot_id`, met de huidige
        rekenversie; eigen `kansen` of `normen` gaan met `reden` en herkomst `eigenaar` mee.
        201 als nieuw, 200 met dezelfde run bij gelijke invoer. Het antwoord draagt ook de
        toegelaten snapshots met hun vergelijking na de opslag. Geen webrequest."""
        try:
            made, antwoord, opdracht = nieuwe_analyse.nieuwe_analyse(
                runtime.dossier,
                security_id,
                body.ouder_id,
                body.snapshot_id,
                runtime.adviesschrijver.provider,
                body.eigen(),
            )
        except (
            SecurityNotFoundError,
            analysis_read.AnalysisNotFoundError,
            nieuwe_analyse.SnapshotNotFoundError,
            RunBronOntbreektError,
        ):
            raise HTTPException(
                status_code=404, detail="Analyse of snapshot niet gevonden"
            ) from None
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        if not made.created:
            response.status_code = 200
        if opdracht is not None:
            background_tasks.add_task(_aanbeveling_achtergrond, runtime, security_id, opdracht)
        return antwoord

    @router.post("/{run_id}/aanbevelingsopdracht", status_code=202)
    def start_aanbeveling(
        security_id: UUID,
        run_id: UUID,
        background_tasks: BackgroundTasks,
    ) -> Aanbevelingsopdracht:
        try:
            opdracht = aanbevelingsopdracht.start(
                runtime.dossier, security_id, run_id, runtime.adviesschrijver.provider
            )
        except SecurityNotFoundError, analysis_read.AnalysisNotFoundError:
            raise HTTPException(status_code=404, detail="Analyse niet gevonden") from None
        background_tasks.add_task(_aanbeveling_achtergrond, runtime, security_id, opdracht)
        return opdracht

    @router.post(
        "/{run_id}/broncontrole",
        status_code=202,
        responses={422: {"description": "Eerste bronpost niet na te lezen, met reden"}},
    )
    def start_broncontrole(
        security_id: UUID, run_id: UUID, background_tasks: BackgroundTasks
    ) -> list[FigureRunResponse]:
        """Broncontrole-opdracht: start de bestaande cijferrun op elk geschikt document met de
        combinaties van de eerste bronpost als extra vraag. Antwoordt met de runs op `bezig`;
        de uitkomst verschijnt in Bevestiging. 422 zonder run buiten de voorwaarden."""
        try:
            runs, extra = broncontrole_opdracht.start(
                runtime.dossier,
                security_id,
                run_id,
                runtime.figure_reader.provider,
                datetime.now(UTC),
            )
        except SecurityNotFoundError, ValueError:
            raise HTTPException(status_code=404, detail="Analyse niet gevonden") from None
        except broncontrole_opdracht.BroncontroleNietMogelijkError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        background_tasks.add_task(
            _source_check_in_background,
            runtime,
            security_id,
            tuple((r.document_id, r.id) for r in runs),
            extra,
        )
        return [FigureRunResponse.model_validate(asdict(r)) for r in runs]

    @router.get("/snapshots")
    def list_analysis_snapshots(
        security_id: UUID,
    ) -> tuple[nieuwe_analyse.AnalyseSnapshot, ...]:
        """De snapshots met een slotkoers van een notering van dit aandeel, laatst vastgelegd
        eerst; alleen deze dragen een nieuwe analyse."""
        try:
            return nieuwe_analyse.analyse_snapshots(runtime.dossier, security_id)
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None

    @router.get("/{run_id}")
    def get_analysis(security_id: UUID, run_id: UUID) -> analysis_read.Analyse:
        try:
            return analysis_read.analyse(runtime.dossier, run_id, effect_id=security_id)
        except SecurityNotFoundError, analysis_read.AnalysisNotFoundError:
            raise HTTPException(status_code=404, detail="Analyse niet gevonden") from None

    @router.delete("/{run_id}", status_code=204, response_model=None, responses=_DELETE_RESPONSES)
    def delete_analysis(security_id: UUID, run_id: UUID, analyses: Bevestigd = None) -> Response:
        """Verwijdert de analyse met al haar varianten, alleen als die precies de bevestigde
        `analyses` zijn; snapshots blijven. Niet ongedaan te maken."""
        try:
            verwijderen.analyse_verwijderen(
                runtime.dossier, security_id, run_id, frozenset(analyses or ())
            )
        except SecurityNotFoundError, analysis_read.AnalysisNotFoundError:
            raise HTTPException(status_code=404, detail="Analyse niet gevonden") from None
        except verwijderen.AnalysesGewijzigdError as error:
            return _delete_conflict(error)
        return Response(status_code=204)

    @router.get(
        "/{run_id}/rapport.pdf",
        response_class=Response,
        responses={
            200: {"content": {"application/pdf": {}}, "description": "Het vijfpagina-rapport"},
            409: {"description": "Geen rapport; `detail` noemt de oorzaak"},
        },
    )
    def get_report(security_id: UUID, run_id: UUID) -> Response:
        """Het vijfpagina-rapport van deze analyse als PDF. Leest alleen, zonder netwerk."""
        try:
            pdf = rapport.rapport_pdf(runtime.dossier, security_id, run_id)
        except SecurityNotFoundError, analysis_read.AnalysisNotFoundError:
            raise HTTPException(status_code=404, detail="Analyse niet gevonden") from None
        except rapport.RapportGeweigerdError as error:
            raise HTTPException(status_code=409, detail=str(error)) from None
        return Response(
            pdf,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="rapport-{run_id}.pdf"',
                "Cache-Control": "no-store",
            },
        )

    @router.post(
        "/{run_id}/decisions",
        status_code=201,
        responses={415: {"description": "Verwacht application/json"}},
    )
    def create_decision(security_id: UUID, run_id: UUID, body: DecisionRequest) -> Beslissing:
        try:
            return analysis_decisions.beslissing_vastleggen(
                runtime.dossier,
                security_id,
                run_id,
                BeslissingInput(body.keuze, body.reden, body.aanbeveling_id),
            )
        except analysis_read.AnalysisNotFoundError, AnalysisRecordNotFoundError:
            raise HTTPException(
                status_code=404, detail="Analyse of aanbeveling niet gevonden"
            ) from None
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None

    return router


_NOTE_NOT_FOUND = "Notitie niet gevonden"


def _note_conflict(error: NoteRevisionConflictError) -> JSONResponse:
    body = NoteConflictResponse(
        detail="Deze notitie is intussen gewijzigd", revision=error.current_revision
    )
    return JSONResponse(body.model_dump(), status_code=409)


def _note_search_router(runtime: Runtime, access: _Access) -> APIRouter:
    """Zoeken in de notities van een effect (F2.3); alleen lokaal en alleen lezen. Opgenomen
    vóór `_notes_router`, zodat `search` geen notitie-ID is."""
    router = APIRouter(
        prefix=f"{_API_PREFIX}/securities/{{security_id}}/notes",
        dependencies=[Depends(access.require)],
        responses={
            401: {"description": "Niet ontgrendeld"},
            403: {"description": "Origin"},
            404: {"description": "Onbekend effect"},
        },
    )

    @router.get(
        "/search",
        responses={422: {"description": "Lege, te lange of ongeldige zoekterm"}},
    )
    def search_notes(security_id: UUID, q: str) -> NoteSearchResponse:
        """Zoek in titel en tekst van de notities van dit effect, met dezelfde zoekterm als
        bij passages (woorden, `"woordgroep"`, `-woord`, `OR`) in het Engels en het
        Nederlands. Geen zoekterm in het logboek."""
        try:
            found = use_cases.search_notes(
                runtime.securities, runtime.equity_intelligence, security_id, q
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except InvalidNoteTermError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        return NoteSearchResponse.model_validate(asdict(found))

    return router


def _notes_router(runtime: Runtime, access: _Access) -> APIRouter:
    """Onderzoeksnotities per effect (F2.2): lijst, maken, lezen, wijzigen en definitief
    verwijderen; alleen lokaal. Geen notitietekst in logboek of foutmelding."""
    router = APIRouter(
        prefix=f"{_API_PREFIX}/securities/{{security_id}}/notes",
        dependencies=[Depends(access.require)],
        responses={
            401: {"description": "Niet ontgrendeld"},
            403: {"description": "Origin"},
            404: {"description": "Onbekend effect of onbekende notitie"},
        },
    )
    invalid: dict[int | str, dict[str, Any]] = {
        415: {"description": "Geen JSON"},
        422: {"description": "Ongeldige titel, inhoud of bronverwijzing, met de reden"},
    }
    conflict: dict[int | str, dict[str, Any]] = {
        409: {"model": NoteConflictResponse, "description": "Andere revisie"}
    }

    @router.get("")
    def list_notes(security_id: UUID) -> list[NoteSummaryResponse]:
        """De notities van dit effect, laatst gewijzigd eerst."""
        try:
            found = use_cases.list_notes(
                runtime.securities, runtime.equity_intelligence, security_id
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        return [NoteSummaryResponse.model_validate(asdict(n)) for n in found]

    @router.post("", status_code=201, responses=invalid)
    def create_note(security_id: UUID, body: NoteRequest) -> NoteResponse:
        """Maakt een notitie met revisie 1."""
        try:
            created = use_cases.create_note(
                runtime.securities,
                runtime.equity_intelligence,
                runtime.evidence,
                security_id,
                NoteInput(body.title, body.content),
                datetime.now(UTC),
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except InvalidNoteError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        return NoteResponse.from_contract(created)

    @router.get("/{note_id}")
    def get_note(security_id: UUID, note_id: UUID) -> NoteDetailResponse:
        """De notitie met per bronverwijzing bestandsnaam, mediatype, intrekking en of de
        pagina of passage nog bestaat."""
        try:
            view = use_cases.get_note(
                runtime.equity_intelligence, runtime.evidence, security_id, note_id
            )
        except NoteNotFoundError:
            raise HTTPException(status_code=404, detail=_NOTE_NOT_FOUND) from None
        return NoteDetailResponse(
            **NoteResponse.from_contract(view.note).model_dump(),
            sources=[NoteSourceResponse.model_validate(asdict(s)) for s in view.sources],
        )

    @router.put(
        "/{note_id}",
        response_model=NoteResponse,
        responses=invalid | conflict,
    )
    def update_note(
        security_id: UUID, note_id: UUID, body: NoteUpdateRequest
    ) -> NoteResponse | JSONResponse:
        """Vervangt titel en inhoud en verhoogt de revisie met 1, ook zonder wijziging."""
        try:
            updated = use_cases.update_note(
                runtime.equity_intelligence,
                runtime.evidence,
                security_id,
                note_id,
                NoteInput(body.title, body.content),
                body.revision,
                datetime.now(UTC),
            )
        except NoteNotFoundError:
            raise HTTPException(status_code=404, detail=_NOTE_NOT_FOUND) from None
        except InvalidNoteError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        except NoteRevisionConflictError as error:
            return _note_conflict(error)
        return NoteResponse.from_contract(updated)

    @router.delete("/{note_id}", status_code=204, response_model=None, responses=conflict)
    def delete_note(
        security_id: UUID, note_id: UUID, revision: Annotated[int, Query(ge=1)]
    ) -> Response:
        """Verwijdert de notitie definitief, alleen bij deze revisie."""
        try:
            use_cases.delete_note(runtime.equity_intelligence, security_id, note_id, revision)
        except NoteNotFoundError:
            raise HTTPException(status_code=404, detail=_NOTE_NOT_FOUND) from None
        except NoteRevisionConflictError as error:
            return _note_conflict(error)
        return Response(status_code=204)

    return router


def _health_router(runtime: Runtime) -> APIRouter:
    router = APIRouter(prefix="/health")
    expected_heads = runtime.expected_migration_heads()

    @router.get("/live")
    def live() -> HealthResponse:
        return HealthResponse(status="live")

    @router.get("/ready", responses={503: {"model": HealthResponse}})
    def ready() -> JSONResponse:
        if runtime.database_ready(expected_heads):
            return JSONResponse({"status": "ready"})
        return JSONResponse({"status": "not_ready"}, status_code=503)

    return router


class FirstAnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    horizon: Horizon = 5
    # Een getoonde analyse als vertrekpunt: de opdracht herziet haar aannames, met haar horizon.
    vertrekpunt_id: UUID | None = None

    @field_validator("horizon", mode="before")
    @classmethod
    def _geheel_getal(cls, waarde: object) -> object:
        # Alleen de getallen 1, 2, 3 en 5; geen true, 3.0 of "3".
        if type(waarde) is not int:
            raise ValueError("horizon is 1, 2, 3 of 5 jaar")
        return waarde


def _eerste_analyse_achtergrond(
    runtime: Runtime, opdracht: EersteAnalyseOpdracht, vertrekpunt_id: UUID | None
) -> None:
    aanbeveling = eerste_analyse.uitvoer(
        runtime.dossier, opdracht, runtime.adviesschrijver, vertrekpunt_id
    )
    if aanbeveling is not None:
        _aanbeveling_achtergrond(runtime, opdracht.effect_id, aanbeveling)


def _eerste_analyse_router(runtime: Runtime, access: _Access) -> APIRouter:
    router = APIRouter(
        prefix=f"{_API_PREFIX}/securities/{{security_id}}/eerste-analyse",
        dependencies=[Depends(access.require)],
    )

    @router.get("")
    def get_first_analysis(security_id: UUID) -> EersteAnalyseStand:
        try:
            return eerste_analyse.stand(runtime.dossier, security_id)
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None

    @router.post("", status_code=202, responses={403: {"description": "Analyse-toegang vereist"}})
    def start_first_analysis(
        security_id: UUID,
        background_tasks: BackgroundTasks,
        body: FirstAnalysisRequest | None = None,
    ) -> EersteAnalyseStart:
        """Start de eerste analyse met de gekozen horizon; zonder keuze 5 jaar. Met een
        `vertrekpunt_id` herziet dezelfde opdracht de aannames van die analyse."""
        vertrekpunt_id = None if body is None else body.vertrekpunt_id
        try:
            opdracht, peildatum = eerste_analyse.start_met_peildatum(
                runtime.dossier,
                security_id,
                runtime.adviesschrijver.provider,
                5 if body is None else body.horizon,
                vertrekpunt_id,
            )
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        background_tasks.add_task(
            _eerste_analyse_achtergrond,
            runtime,
            opdracht,
            vertrekpunt_id,
        )
        return EersteAnalyseStart(**asdict(opdracht), peildatum=peildatum)

    return router


def _marktimport_router(runtime: Runtime, access: _Access) -> APIRouter:
    router = APIRouter(
        prefix=f"{_API_PREFIX}/securities/{{security_id}}/marktimports",
        dependencies=[Depends(access.require)],
    )

    @router.get("")
    def get_market_import(security_id: UUID) -> MarktImportStand:
        try:
            return marktgegevens.stand(runtime.dossier, security_id)
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None

    @router.get("/{taak_id}")
    def get_market_import_task(security_id: UUID, taak_id: UUID) -> MarktImportTaak:
        try:
            taak = marktgegevens.taak(runtime.dossier, security_id, taak_id)
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        if taak is None:
            raise HTTPException(status_code=404, detail="Marktimporttaak niet gevonden")
        return taak

    @router.post("", status_code=202)
    def start_market_import(
        security_id: UUID, background_tasks: BackgroundTasks
    ) -> MarktImportTaak:
        try:
            taak, nieuw = marktgegevens.start(runtime.dossier, security_id)
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        if nieuw:
            background_tasks.add_task(
                marktgegevens.uitvoer, runtime.dossier, taak, runtime.marktbronnen
            )
        return taak

    return router
