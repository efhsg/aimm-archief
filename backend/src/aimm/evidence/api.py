"""Publieke Evidence-operaties: import plannen en vastleggen, lokaal lezen, en documenten.

De opslag wordt geïnjecteerd via de interne protocollen `_EvidenceStore` (metadata) en
`_DocumentFiles` (bestanden in de documentmap); `DocumentStorage` schrijft een bestand
zonder database, zodat Application dat buiten een open transactie doet. De leverancier
zit achter de poort `EodhdPort`. Application gebruikt die buiten een open transactie voor
import en voor `lookup_listing_mic`. `search_instruments` achter `SearchPort` geeft een
voorstel voor het aanmaakformulier, zonder opslag. Dossierlezingen gebruiken alleen de opslag.

Rapportagebron: de poort `ReportingSource` heeft per regio een adapter (eerst ESEF). Alleen
`find_reporting_identity` (zoeken op de dossierpagina en in de CLI) en het importpad
(`find_reports`, `fetch_report`, buiten een open transactie) roepen die aan; zoeken slaat
niets op. Elke rapportage publiceert met `Evidence.record_report` in een eigen transactie;
`Evidence.reports` leest de actuele selectie zonder netwerk.

Tekstextractie (F2.8): `DocumentReader` leest de tekst van een opgeslagen bestand zonder
database; PDF's via de poort `_DocumentText` (pdftotext), tekstbestanden met
`text_passages` en HTML met `html_passages` (module `html_text`). Application roept dat
buiten een open transactie aan, tussen `start_extraction` en `record_extraction`.
`Evidence.search_passages` zoekt in die tekst met de zoekvector van PostgreSQL (migratie
0016), zonder netwerk en zonder iets te wijzigen.

Boekjaren: `derive_fiscal_years` gebruikt de actuele ESEF-filings en vult uit de opgeslagen
EODHD-jaarrijen aan na het laatste ESEF-boekjaar. Zonder ESEF-boekjaar tellen de nieuwste
vijf EODHD-jaareinden. Kwartalen berekent `actualiteit` ter plekke.

Verwijderen (document-volledig-verwijderen): `Evidence.document_use` vergrendelt het document
en zegt wat verwijderen meeneemt en wat het tegenhoudt; `Evidence.delete_document` wist het met
alles erop via de databasefunctie (migratie 0033), in de transactie van de aanroeper, en
alleen als niet meer verdwijnt dan bevestigd.
`DocumentStorage.remove` verwijdert daarna, buiten die transactie, het bestand als
`Evidence.file_in_use` zegt dat geen document het nog gebruikt. Met een tegenhouder trekt
`Evidence.withdraw_document` het in en blijft alles staan; de keuze maakt Application.

Webbron (document-url): de poort `WebSource` haalt één URL veilig op; alleen de expliciete
handeling "document toevoegen vanaf URL" roept die aan, buiten een open transactie.
`prepare_web_document` maakt van het antwoord een document met herkomst; daarna volgt het
pad van een upload. Bekende inhoud via een nieuwe URL krijgt met `Evidence.add_origin` die
herkomst erbij; bestaande herkomst blijft ongewijzigd.

Handmatige waarneming (F2.9): `Evidence.record_observation` toetst een waarneming met
documentvindplaats en legt haar vast onder een gedeelde lock op het document;
`Evidence.withdraw_observation` trekt haar in met reden. Niets wordt gewist.

Bevestiging (F2.9): Application geeft per bronsoort de notering (`SourceListings`); Evidence
leest zelf de ESEF- en EODHD-waarden, handmatige waarnemingen en keuzes, en leidt de
bevestiging op één plek af (`Evidence.confirmation`). Keuze en snapshot gebruiken dezelfde
gelezen invoer.

Keuze en snapshot (F2.9): `Evidence.record_choice` is de enige plek waar gekozen wordt; de
keuze bewaart de gekozen waarde zelf. `Evidence.make_snapshot` leest keuzes en bevestiging,
draait de volledigheidscontrole en schrijft het snapshot. Het normaliseert verouderde
EODHD-fundamentals eerst opnieuw uit de opgeslagen levering. Dezelfde inhoud geeft het
bestaande snapshot terug.

ESEF leidend (bronregel esef-leidend-4): bij het lezen draait Evidence op de opgeslagen
leveringen van de geselecteerde filings de rekencontrole `gross_profit_checks`, zonder
netwerk en zonder de normalisatie te veranderen. Bevestiging, keuze, overzicht en snapshot
gebruiken dezelfde controles; automatische selectie schrijft geen keuze.
"""

import hashlib
import json
import re
import unicodedata
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from functools import partial
from itertools import pairwise
from pathlib import Path
from typing import BinaryIO, Literal, Protocol
from uuid import UUID, uuid4

from iso4217 import Currency

from aimm.evidence.actualiteit import (
    actualiteit,
    coverage,
    document_periods,
    expected_documents,
    open_periods,
    periods_until,
    search_labels,
    with_open_periods,
)
from aimm.evidence.catalog import (
    ANNUAL_REPORT_ONLY,
    CATALOG,
    CATALOG_VERSION,
    MARKET_CONCEPTS,
    MARKET_KEYS,
)
from aimm.evidence.completeness import (
    EODHD_KEY_DAYS,
    OPENING_CONCEPTS,
    Q4_MARGE,
    UNKNOWN_CURRENCY,
    check_completeness,
    choosable,
    confirm,
    current_choices,
    eodhd_period_links,
    eodhd_value_links,
    in_calculation_currency,
    is_stock,
    is_text,
    open_requirements,
    opening_gaps,
    opening_values,
    overview,
    row_waits,
    same_source,
    single_source_requirements,
    snapshot_observations,
    snapshot_rulings,
    snapshot_values,
    ttm_values,
    unconfirmed_supplier_zero,
    with_choices,
    with_esef_debt_total,
    with_gross_debt,
    with_notices,
)
from aimm.evidence.contracts import (
    CONTRACT_NOTICE,
    DATASETS,
    DOCUMENT_FILENAME_MAX_LENGTH,
    DOCUMENT_MAX_BYTES,
    DOCUMENT_SOURCE_DESCRIPTION_MAX_LENGTH,
    DOCUMENT_SOURCE_TYPES,
    EXTRACTION_REASON_MAX_LENGTH,
    FIGURE_REASON_MAX_LENGTH,
    FIGURE_SOURCE_TYPES,
    FISCAL_YEAR_DAYS,
    FX_DATASET,
    MAX_AGE,
    NET_REVENUE_VERSION,
    NORMALIZATION_VERSION,
    PASSAGE_HIT_LIMIT,
    PASSAGE_TERM_MAX_LENGTH,
    PROVIDER,
    REPORT_MAX_AGE,
    REPORT_NORMALIZATION_VERSION,
    REPORT_SEARCH_MAX_PERIODS,
    REPORT_SEARCH_REASON_MAX_LENGTH,
    SEARCH_QUERY_MAX_LENGTH,
    SEARCH_QUERY_MIN_LENGTH,
    SEC_NORMALIZATION_VERSION,
    SEC_PRECEDES_EODHD,
    SOURCE_NAMES,
    SOURCE_RULE,
    CalculationCurrency,
    CapitalAction,
    Choice,
    ChoiceInput,
    Citation,
    CloseRange,
    CloseRangeSplitError,
    ClosingPrice,
    CombinationKey,
    CompanyDataset,
    CompletenessInput,
    Concept,
    Confirmation,
    ConfirmationOverview,
    ConfirmationResult,
    ConfirmationState,
    CurrentChoice,
    Dataset,
    DatasetContent,
    DatasetStatus,
    DisputableSource,
    DisputedValue,
    DividendSummary,
    DividendYear,
    Document,
    DocumentActualiteit,
    DocumentAdded,
    DocumentDownload,
    DocumentExtraction,
    DocumentFileUnavailableError,
    DocumentMediaType,
    DocumentNotFoundError,
    DocumentOrigin,
    DocumentPassage,
    DocumentSourceType,
    DocumentUpload,
    DocumentUse,
    EodhdDataset,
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
    FigureRun,
    FilingCheck,
    FinancialObservation,
    FiscalPeriod,
    Freshness,
    IdentityCandidate,
    IdentitySearch,
    ImportOutcome,
    ImportPoging,
    ImportRecord,
    ImportTarget,
    InstrumentMatch,
    InvalidChoiceError,
    InvalidCitationError,
    InvalidDeliveryError,
    InvalidDocumentError,
    InvalidObservationError,
    InvalidPassageTermError,
    InvalidSearchQueryError,
    InvalidSnapshotError,
    LastClose,
    LatestDividend,
    ListingProposal,
    ManualObservation,
    MarketProof,
    MarketSummary,
    NormalizedFacts,
    ObservationInput,
    OpenPeriod,
    OverviewRow,
    OverviewValue,
    PassageNotFoundError,
    PassageSearch,
    PeriodRequirement,
    PreparedDocument,
    PriceObservation,
    PriceSummary,
    ProviderRequest,
    ProviderResponse,
    Quote,
    ReportCandidateResult,
    ReportDataset,
    ReportDelivery,
    ReportFinding,
    ReportImport,
    ReportingIdentifier,
    ReportPeriod,
    ReportReference,
    ReportsContent,
    ReportSearch,
    ReportSearchRequest,
    RowWait,
    Ruling,
    SearchExchange,
    SearchFailedError,
    SearchUnavailableError,
    Snapshot,
    SnapshotCurrency,
    SnapshotMade,
    SnapshotSource,
    SnapshotValue,
    SourceCheckTarget,
    SourceKind,
    SourceListings,
    SourceRule,
    SourceValue,
    StoredDataset,
    TextExtractionError,
    WebPage,
)
from aimm.evidence.figures import (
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
from aimm.evidence.figures import normalize as squash
from aimm.evidence.html_text import (
    HTML_EXTRACTOR,
    HTML_EXTRACTOR_VERSION,
    charset_label,
    charset_parameter,
    html_details,
    html_passages,
    html_table_rows,
)
from aimm.evidence.market import (
    dated_market_table_positions,
    market_day,
    market_source_value,
    market_warnings,
    select_market,
    supports_dated_market_line,
    supports_market_number,
)
from aimm.evidence.normalization import (
    PRIOR_TTM_CONCEPT,
    TTM_CONCEPTS,
    EsefDebt,
    calculation_currencies,
    debt_parts,
    eodhd_amount_currency,
    eodhd_year_currencies,
    esef_contract_signals,
    esef_debt_parts,
    gross_profit_checks,
    normalize,
    parse_payload,
    quarter_balance_keys,
    quote_subunit,
    sec_contract_signal,
    sec_debt_notice,
    sec_filings,
    sec_financials,
)
from aimm.lokale_tijd import LOKALE_ZONE

_DIVIDENDS_FROM = date(2016, 1, 1)
_PRICE_YEARS = 5
# Overzicht: de vijf laatste volledige kalenderjaren met dividend; "vandaag" in Nederland.
_DIVIDEND_YEARS = 5
# Rapportages: de laatste vijf afgesloten boekjaren vóór de importdatum.
_REPORT_YEARS = 5
_HTTP_OK = 200

# De normalisatie van een rapportagelevering: opgeslagen payload naar feiten.
type ReportNormalizer = Callable[[str], NormalizedFacts]


class EodhdPort(Protocol):
    def fetch(self, request: ProviderRequest) -> ProviderResponse:
        """Precies één request; fouten komen terug in het antwoord, niet als uitzondering."""
        ...


class SearchPort(Protocol):
    def search(self, query: str, exchange: str | None = None) -> ProviderResponse:
        """Precies één zoekrequest; fouten komen terug in het antwoord, niet als uitzondering."""
        ...


class ReportingSource(Protocol):
    """Het register van gedeponeerde rapportages van één regio.

    Beide operaties geven ReportingSourceUnavailableError als het register of de
    identiteitsdienst geen bruikbaar antwoord geeft; nooit een leeg resultaat.
    """

    @property
    def provider(self) -> str:
        """De leverancier van de identifiers die deze bron levert."""
        ...

    def find_identity(self, name: str, isin: str) -> list[IdentityCandidate]:
        """Kandidaten op naam, met de controles ISIN-koppeling en rapportages aanwezig."""
        ...

    def find_reports(
        self, identifier: ReportingIdentifier, period_from: date, period_until: date
    ) -> list[ReportReference]:
        """Rapportages met een periode-einde in het bereik, grenzen inclusief."""
        ...

    def fetch_report(self, reference: ReportReference) -> ReportDelivery:
        """De ruwe levering van één rapportage; ReportingSourceUnavailableError als de
        download mislukt, InvalidDeliveryError als de inhoud onleesbaar is."""
        ...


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


class ReportFinder(Protocol):
    """Eén bron van de bronnenketen die kandidaat-URL's van rapporten noemt
    (rapporten-zoeken): de SEC-index (`sec`) of een headless modelbeurt met alleen de
    zoektool van de provider (`source` is dan de provider).

    Geen lokale tool, database of leverancier; de bron haalt zelf geen document op. Een
    verwacht falen (CLI-fout, ontbrekende login, time-out, een schema-ongeldig antwoord, een
    lokale tool, een onleesbare index) wordt een uitkomst met reden. Application roept `find`
    buiten een open transactie aan.
    """

    @property
    def source(self) -> str: ...

    def find(self, request: ReportSearchRequest) -> ReportFinding: ...


class WebSource(Protocol):
    """Haalt één URL veilig op; kent geen aandeel, document of database."""

    def fetch(self, url: str) -> WebPage:
        """Het antwoord; WebSourceRefusedError bij een geweigerde URL, geweigerd adres,
        niet-ondersteund mediatype of te groot antwoord, WebSourceUnavailableError als de
        bron niet bereikbaar is of een fout geeft."""
        ...


class _EvidenceStore(Protocol):
    def observed_range(
        self, delivery_id: UUID, dataset: StoredDataset, normalization_version: int
    ) -> tuple[date | None, date | None]:
        """Eerste en laatste werkelijk opgeslagen waarnemingsdatum van de levering."""
        ...

    def import_pogingen(self, listing_ids: tuple[UUID, ...]) -> tuple[ImportPoging, ...]: ...

    def latest_snapshot_time(self, company_id: UUID) -> datetime | None: ...

    def document_has_active_observations(self, document_id: UUID) -> bool: ...

    def latest_figure_time(self, security_id: UUID) -> datetime | None: ...

    def last_import(
        self,
        listing_id: UUID,
        dataset: StoredDataset,
        *,
        successful: bool,
        provider_code: str | None = None,
    ) -> ImportRecord | None:
        """De laatste import; met `successful` alleen published/unchanged, met
        `provider_code` alleen die van die leverancierscode (zoals één valutapaar)."""
        ...

    def find_delivery(
        self,
        listing_id: UUID,
        dataset: StoredDataset | ReportDataset,
        content_hash: str,
        *,
        provider: str,
        report_id: str | None = None,
    ) -> UUID | None:
        """De levering met deze inhoud; bij een rapportage alleen die van dezelfde rapportage."""
        ...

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
    ) -> None: ...

    def delivery_payload(self, delivery_id: UUID) -> str:
        """De opgeslagen payload als JSON-tekst."""
        ...

    def lock_delivery_publication(self, delivery_id: UUID) -> None: ...

    def delivery_published(self, delivery_id: UUID, normalization_version: int) -> bool:
        """Een geslaagde import heeft deze levering met deze normalisatieversie al gepubliceerd."""
        ...

    def add_facts(
        self,
        delivery_id: UUID,
        listing_id: UUID,
        normalization_version: int,
        facts: NormalizedFacts,
    ) -> None: ...

    def add_import(self, record: ImportRecord) -> None: ...

    def report_imports(self, listing_id: UUID, dataset: ReportDataset) -> list[ReportImport]:
        """Alle imports van rapportages van deze notering, oudste eerst."""
        ...

    def add_report_import(self, record: ReportImport) -> None: ...

    def facts(self, delivery_id: UUID, normalization_version: int) -> NormalizedFacts: ...

    def latest_close(
        self, listing_id: UUID, start: date, end: date
    ) -> tuple[UUID, PriceObservation] | None:
        """De laatste slotkoers van `start` tot en met `end` uit een geslaagde koersimport van
        de notering, met haar levering; bij gelijke handelsdag die van de nieuwste import."""
        ...

    def closes_from_delivery(
        self, delivery_id: UUID, anchor: SnapshotSource
    ) -> tuple[PriceObservation, ...]:
        """Lees het koersvenster dat de vastgelegde P0 bevat."""
        ...

    def revisions_with_close(
        self, delivery_id: UUID, anchor: SnapshotSource
    ) -> tuple[tuple[PriceObservation, ...], ...]:
        """De koersen van elke bronrevisie (normalisatieversie) van de levering die de
        vastgelegde slotkoers bevat, één tuple per revisie."""
        ...

    def recent_quarter_shares(
        self, listing_id: UUID, end: date
    ) -> tuple[tuple[UUID, FinancialObservation], ...]:
        """De drie nieuwste EODHD-kwartaalstanden `aandelen_uitstaand` met kwartaaldatum op of
        vóór `end` uit geslaagde fundamentalsimports van de notering, nieuwste eerst, elk met
        haar levering; per kwartaaldatum die van de nieuwste import."""
        ...

    def delivered_shares(self, delivery_id: UUID, source_path: str) -> FinancialObservation | None:
        """De EODHD-aandelenstand op `source_path` uit deze fundamentalslevering, als een
        geslaagde import haar publiceerde; ook als een nieuwere levering haar weglaat."""
        ...

    def delivery_listing(self, delivery_id: UUID) -> UUID | None:
        """De notering van deze levering; None als de levering niet bestaat."""
        ...

    def delivery_fetched_at(self, delivery_id: UUID) -> datetime | None:
        """Het ophaalmoment van deze opgeslagen levering."""
        ...

    def find_document(self, security_id: UUID, sha256: str) -> Document | None: ...

    def add_document(self, document: Document, storage_ref: str) -> Document:
        """Voeg toe; bestaat dezelfde inhoud al bij dit aandeel (ook gelijktijdig
        toegevoegd), dan het bestaande document."""
        ...

    def add_origin(self, document_id: UUID, origin: DocumentOrigin) -> None:
        """Voeg de herkomst toe; een bekende gevraagde URL blijft ongewijzigd."""
        ...

    def documents(self, security_id: UUID) -> list[Document]:
        """Nieuwste eerst."""
        ...

    def document(self, security_id: UUID, document_id: UUID) -> tuple[Document, str] | None:
        """Het document met zijn opslagverwijzing, alleen als het bij dit aandeel hoort."""
        ...

    def document_dates(self, ids: set[UUID]) -> dict[UUID, tuple[datetime, date | None]]:
        """Per document- of waarnemings-ID de toevoegtijd en de vroegste `published_on` van
        het document."""
        ...

    def set_document_source(
        self,
        security_id: UUID,
        document_id: UUID,
        source_type: DocumentSourceType,
        source_description: str | None,
    ) -> Document | None:
        """Wijzig alleen brontype en omschrijving; None als het document niet bij dit
        aandeel hoort."""
        ...

    def delete_document(
        self, security_id: UUID, document_id: UUID, observations: int, choices: int
    ) -> tuple[str, str] | None:
        """Wis het document met alles erop via de databasefunctie; None (en niets gewijzigd) als
        het niet bij dit aandeel hoort of meer dan zoveel waarnemingen of keuzes zou wissen.
        Geeft inhoudshash en opslagverwijzing."""
        ...

    def document_use(self, document_id: UUID) -> DocumentUse:
        """Wat verwijderen van dit document meeneemt en wat het tegenhoudt."""
        ...

    def file_in_use(self, sha256: str, storage_ref: str) -> bool:
        """Een document, bij welk aandeel ook, gebruikt deze inhoud of dit bestand."""
        ...

    def delete_dossier(
        self, company_id: UUID, security_id: UUID, listing_ids: tuple[UUID, ...]
    ) -> list[tuple[str, str]]:
        """Wis alle rijen van onderneming, aandeel en noteringen; geeft (inhoudshash,
        opslagverwijzing) van elk verwijderd document."""
        ...

    def delete_citations(self, security_id: UUID, citation_ids: tuple[UUID, ...]) -> None:
        """Wis deze citaten van documenten van het aandeel; geen aanbeveling citeert ze nog."""
        ...

    def delete_snapshot(self, company_id: UUID, snapshot_id: UUID) -> bool:
        """Wis het snapshot van de onderneming; SnapshotInUseError als een run het gebruikt."""
        ...

    def lock_document(
        self, security_id: UUID, document_id: UUID, *, exclusive: bool
    ) -> Document | None:
        """Het document van dit aandeel, vergrendeld tot het einde van de transactie
        (gedeeld of exclusief); None als het niet (meer) bij dit aandeel hoort."""
        ...

    def add_citation(
        self, citation_id: UUID, document_id: UUID, position: int, now: datetime
    ) -> Citation | None:
        """Leg tekst en vindplaats van de pagina of passage vast uit de extractie `gereed`, met
        haar run als revisie, in één opdracht; None (en niets vastgelegd) als die er niet is."""
        ...

    def citations(self, citation_ids: tuple[UUID, ...]) -> list[Citation]:
        """De citaten met deze ID's, in willekeurige volgorde."""
        ...

    def withdraw_document(self, document_id: UUID) -> None:
        """Leg het intrekmoment vast; een al ingetrokken document blijft ongewijzigd."""
        ...

    def currency_observations(self, currency: str) -> list[ManualObservation]: ...

    def currency_documents(self, currency: str) -> list[Document]: ...

    def share_document(self, document_id: UUID, currency: str) -> None: ...

    def observation_in_snapshot(self, observation_id: UUID) -> bool: ...

    def add_observation(self, observation: ManualObservation) -> ManualObservation:
        """Voeg toe; geeft de waarneming zoals opgeslagen."""
        ...

    def manual_observation(self, observation_id: UUID) -> ManualObservation | None: ...

    def manual_observations(self, company_id: UUID) -> list[ManualObservation]:
        """Alle handmatige waarnemingen van de onderneming, ook ingetrokken, oudste eerst."""
        ...

    def withdraw_observation(self, observation_id: UUID, reason: str) -> bool:
        """Leg de intrekking vast; False (en niets gewijzigd) als die er al is."""
        ...

    def add_choice(self, choice: Choice) -> Choice:
        """Voeg toe; geeft de keuze zoals opgeslagen."""
        ...

    def choice(self, choice_id: UUID) -> Choice | None: ...

    def choices(self, company_id: UUID) -> list[Choice]:
        """Alle keuzes van de onderneming, ook ingetrokken, oudste eerst."""
        ...

    def withdraw_choice(self, choice_id: UUID, reason: str) -> bool:
        """Leg de intrekking vast; False (en niets gewijzigd) als die er al is."""
        ...

    def add_snapshot(self, snapshot: Snapshot) -> SnapshotMade:
        """Voeg toe; heeft de onderneming al een snapshot met dezelfde opgenomen waarden
        (met herkomst), peildatum en catalogusversie, ook gelijktijdig gemaakt, dan dat."""
        ...

    def snapshots(self, company_id: UUID) -> list[Snapshot]:
        """Alle snapshots van de onderneming, oudste eerst."""
        ...

    def snapshot(self, snapshot_id: UUID) -> Snapshot | None: ...

    def start_extraction(
        self, security_id: UUID, document_id: UUID, run_id: UUID, now: datetime
    ) -> DocumentExtraction | None:
        """Zet de extractie op `bezig` met deze run; None als het document niet bij dit
        aandeel hoort."""
        ...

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
        """Vervang de vorige uitkomst en tekst onder een rijvergrendeling; None (en niets
        gewijzigd) als intussen een nieuwere run is gestart."""
        ...

    def passage(
        self, security_id: UUID, document_id: UUID, position: int
    ) -> DocumentPassage | None: ...

    def search_passages(
        self, security_id: UUID, term: str, limit: int, document_ids: tuple[UUID, ...] | None = None
    ) -> PassageSearch:
        """Hoogstens `limit` passages met extractie `gereed` van documenten van dit effect,
        best passend eerst, met het fragment alleen voor die treffers; leest alleen."""
        ...

    def passages(self, document_id: UUID) -> tuple[str, ...]:
        """De tekst per pagina of passage van de laatste extractie, op volgorde."""
        ...

    def passage_texts(self, keys: set[tuple[UUID, int]]) -> dict[tuple[UUID, int], str]:
        """De tekst van deze pagina's of passages (document, positie) die bestaan."""
        ...

    def lock_text_run(self, document_id: UUID) -> UUID | None:
        """De laatste geslaagde uitleesronde van het document, met de rij van zijn extractie
        gedeeld vergrendeld tot het einde van de transactie: een uitleesronde die wil
        vastleggen, wacht. None zonder extractie of geslaagde ronde."""
        ...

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
        """Een nieuwe run op `bezig` met zijn provider, catalogusversie, leesversie en de
        uitleesronde (`text_run_id`) waarvan hij de tekst leest; een
        andere lopende run van dit document wordt `mislukt` (ingehaald). De aanroeper houdt de
        exclusieve documentlock (`lock_document`)."""
        ...

    def figure_run_versions(
        self, security_id: UUID
    ) -> frozenset[tuple[UUID, str, int | None, int]]:
        """Per figure-run van dit aandeel: document, status, catalogusversie (None bij een
        run van vóór de versie) en leesversie."""
        ...

    def open_figure_run(self, document_id: UUID, run_id: UUID) -> FigureRun | None:
        """Deze run van dit document, vergrendeld, als hij nog op `bezig` staat (dus niet
        ingehaald); anders None."""
        ...

    def interrupt_figure_runs(self, started_before: datetime, now: datetime) -> int:
        """Zet elke run op `bezig` die vóór `started_before` startte op `mislukt` met reden
        "onderbroken door een herstart"; geeft het aantal."""
        ...

    def interrupt_extractions(self, started_before: datetime, now: datetime) -> int: ...

    def interrupt_report_searches(self, started_before: datetime, now: datetime) -> int: ...

    def fail_abandoned_figure_runs(self, run_ids: set[UUID], now: datetime) -> int:
        """Sluit alleen de aangeduide runs af die nog op `bezig` staan."""
        ...

    def outdated_figures(self, document_id: UUID, run_id: UUID) -> frozenset[UUID]:
        """De automatische waarnemingen van dit document die alleen onder een oudere
        catalogusversie of leesversie dan run `run_id` gelezen zijn: de hoogste versie van hun
        eigen run en van elke run die haar identiek opnieuw leverde, is lager (een run zonder
        catalogusversie, van vóór de vastlegging, telt als 0)."""
        ...

    def redeliver_figure(  # noqa: PLR0913, PLR0917 — de levering blijft expliciet
        self,
        observation_id: UUID,
        run_id: UUID,
        position: int,
        cells: tuple[FigureEvidenceCell, ...],
        reason: str,
        line: str,
    ) -> None:
        """Leg vast dat run `run_id` deze actieve automatische waarneming gelijk opnieuw
        leverde, met de positie (en bij een som de cellen) waar hij haar vond, de regel en de
        toelichting van die levering, die de celposities noemt; de waarneming zelf verandert
        niet. De nieuwste herlevering met positie bepaalt haar vindplaats, regel en
        toelichting."""
        ...

    def finish_figure_run(self, run: FigureRun) -> FigureRun:
        """Leg de uitkomst van een run vast: status, einde, reden, versie, model en aantallen."""
        ...

    def lock_report_searches(self, security_id: UUID) -> None:
        """Wacht op het alleenrecht op het starten van zoekruns van dit effect, tot de commit."""
        ...

    def report_searches(self, security_id: UUID) -> tuple[ReportSearch, ...]: ...

    def report_search_periods(self, security_id: UUID) -> dict[str, datetime]:
        """Per periodelabel de start van de laatste zoekrun die ernaar vroeg."""
        ...

    def start_report_search(self, search: ReportSearch) -> ReportSearch:
        """Zet een lopende zoekrun van dit effect op `mislukt` (ingehaald) en voeg deze toe."""
        ...

    def open_report_search(self, security_id: UUID, run_id: UUID) -> ReportSearch | None:
        """De zoekrun als die nog `bezig` is, vergrendeld tot de commit; anders None."""
        ...

    def update_report_search(self, search: ReportSearch) -> ReportSearch: ...

    def latest_report_search(self, security_id: UUID) -> ReportSearch | None: ...


class _DocumentFiles(Protocol):
    def store(self, sha256: str, content: bytes) -> str:
        """Bewaar de inhoud ongewijzigd en atomair; geeft de relatieve verwijzing."""
        ...

    def open(self, storage_ref: str) -> BinaryIO:
        """Open het bestand; DocumentFileUnavailableError als het ontbreekt of de
        verwijzing buiten de documentmap wijst."""
        ...

    def path(self, storage_ref: str) -> Path:
        """Het pad van het bestand voor een extern leesproces; dezelfde fouten als `open`."""
        ...

    def remove(self, storage_ref: str) -> None:
        """Verwijder het bestand; een ontbrekend bestand is al weg."""
        ...


class _DocumentText(Protocol):
    def version(self) -> str:
        """De versie van pdftotext; TextExtractionError als die niet te bepalen is."""
        ...

    def pages(self, path: Path) -> tuple[str, ...]:
        """De tekst per fysieke pagina; TextExtractionError met een korte reden bij falen."""
        ...


def provider_request(dataset: EodhdDataset, code: str, today: date) -> ProviderRequest:
    """Het begrensde request per dataset: koersen vijf jaar, dividenden vanaf 2016."""
    if dataset in ("eod", FX_DATASET):
        # Een wisselkoers heeft dezelfde vorm en hetzelfde venster als de koersen.
        start = _years_back(today, _PRICE_YEARS)
        return ProviderRequest(
            dataset,
            code,
            "eod/{code}",
            None,
            {"from": start.isoformat(), "to": today.isoformat(), "fmt": "json"},
            start,
            today,
        )
    if dataset == "div":
        return ProviderRequest(
            dataset,
            code,
            "div/{code}",
            None,
            {"from": _DIVIDENDS_FROM.isoformat(), "fmt": "json"},
            _DIVIDENDS_FROM,
            None,
        )
    if dataset == "splits":
        return ProviderRequest(dataset, code, "splits/{code}", None, {"fmt": "json"}, None, None)
    return ProviderRequest(
        dataset, code, "v1.1/fundamentals/{code}", "v1.1", {"fmt": "json"}, None, None
    )


# Bron: EODHD /api/exchanges-list/ (6 december 2026), codes met precies één OperatingMIC.
_EXCHANGE_MIC = {
    "AS": "XAMS",
    "AT": "ASEX",
    "AU": "XASX",
    "BA": "XBUE",
    "BC": "XCAS",
    "BK": "XBKK",
    "BR": "XBRU",
    "BUD": "XBUD",
    "CC": "CRYP",
    "CM": "XCOL",
    "CO": "XCSE",
    "DSE": "XDAR",
    "DU": "XDUS",
    "EGX": "NILX",
    "F": "XFRA",
    "FOREX": "CDSL",
    "GSE": "XGHA",
    "HA": "XHAN",
    "HE": "XHEL",
    "HM": "XHAM",
    "IR": "XDUB",
    "JK": "XIDX",
    "JSE": "XJSE",
    "KAR": "XKAR",
    "KLSE": "XKLS",
    "KO": "XKRX",
    "KQ": "XKRX",
    "LIM": "XLIM",
    "LS": "XLIS",
    "LSE": "XLON",
    "LU": "XLUX",
    "LUSE": "XLUS",
    "MC": "BMEX",
    "MSE": "XMSW",
    "MU": "XMUN",
    "MX": "XMEX",
    "NEO": "NEOE",
    "OL": "XOSL",
    "PA": "XPAR",
    "PR": "XPRA",
    "PSE": "XPHS",
    "RO": "XBSE",
    "RSE": "RSEX",
    "SA": "BVMF",
    "SEM": "XMAU",
    "SHE": "XSHE",
    "SHG": "XSHG",
    "SN": "XSGO",
    "ST": "XSTO",
    "STU": "XSTU",
    "SW": "XSWX",
    "TO": "XTSE",
    "TW": "XTAI",
    "TWO": "ROCO",
    "USE": "XUGA",
    "V": "XTSX",
    "VFEX": "VFEX",
    "VI": "XWBO",
    "VN": "XSTC",
    "WAR": "XWAR",
    "XBOT": "XBOT",
    "XETRA": "XETR",
    "XNAI": "XNAI",
    "XNSA": "XNSA",
    "XZIM": "XZIM",
    "ZSE": "XZAG",
}
# EODHD-beurscode naar beursnaam, voor de keuze van de notering; `US` zonder één beurs.
_EXCHANGE_NAME = {
    "AS": "Euronext Amsterdam",
    "BR": "Euronext Brussel",
    "PA": "Euronext Parijs",
    "LSE": "London Stock Exchange",
    "XETRA": "Xetra",
    "F": "Frankfurt",
    "STU": "Stuttgart",
    "US": "Verenigde Staten",
}
_COMMON_STOCK = "Common Stock"


def search_query(raw: str) -> str:
    """De getrimde zoekterm; InvalidSearchQueryError als die te kort of te lang is."""
    query = raw.strip()
    if not SEARCH_QUERY_MIN_LENGTH <= len(query) <= SEARCH_QUERY_MAX_LENGTH:
        raise InvalidSearchQueryError(
            f"Gebruik een zoekterm van {SEARCH_QUERY_MIN_LENGTH} tot en met "
            f"{SEARCH_QUERY_MAX_LENGTH} tekens."
        )
    return query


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


def search_exchanges() -> list[SearchExchange]:
    """De ondersteunde beursfilters, in volgorde van de keuzelijst."""
    return [SearchExchange(code, name) for code, name in _EXCHANGE_NAME.items()]


def search_instruments(
    provider: SearchPort | None, raw_query: str, exchange: str | None = None
) -> list[InstrumentMatch]:
    """Eén zoekrequest; gewone aandelen per ISIN, in volgorde van het antwoord.

    Elke leverancierscode staat één keer per ISIN; bij een dubbele treffer blijft de
    primaire, anders de eerste. Een ongeldige zoekterm doet geen request. Een fout of
    onleesbaar antwoord geeft SearchFailedError met een vaste melding. Slaat niets op.
    """
    if exchange is not None and exchange not in _EXCHANGE_NAME:
        raise InvalidSearchQueryError("Kies een geldige beurs.")
    if provider is None:
        raise SearchUnavailableError
    response = provider.search(search_query(raw_query), exchange)
    if response.body is None:
        raise SearchFailedError(response.error or "geen antwoord van de leverancier")
    if response.http_status != _HTTP_OK:
        raise SearchFailedError(f"de leverancier gaf HTTP {response.http_status}")
    try:
        items = json.loads(response.body)
    except ValueError:
        raise SearchFailedError("onleesbaar antwoord van de leverancier") from None
    if not isinstance(items, list):
        raise SearchFailedError("onleesbaar antwoord van de leverancier")
    groups: dict[str, tuple[str, dict[str, ListingProposal]]] = {}
    for item in items:
        found = _search_hit(item)
        if found is not None:
            isin, name, listing = found
            listings = groups.setdefault(isin, (name, {}))[1]
            known = listings.get(listing.provider_code)
            if known is None or (listing.primary and not known.primary):
                listings[listing.provider_code] = listing
    return [
        InstrumentMatch(
            isin,
            name,
            tuple(sorted(listings.values(), key=lambda listing: not listing.primary)),
        )
        for isin, (name, listings) in groups.items()
    ]


def lookup_listing_mic(provider: EodhdPort, code: str) -> str:
    """Vraagt de operating MIC op met één fundamentals-request en slaat niets op."""
    request = ProviderRequest(
        "fundamentals",
        code,
        "v1.1/fundamentals/{code}",
        "v1.1",
        {"filter": "General::OperatingMIC", "fmt": "json"},
        None,
        None,
    )
    response = provider.fetch(request)
    if response.http_status != _HTTP_OK or response.body is None:
        raise SearchFailedError("geen bruikbaar antwoord van de leverancier")
    try:
        mic = json.loads(response.body)
    except ValueError:
        raise SearchFailedError("onleesbaar antwoord van de leverancier") from None
    if not isinstance(mic, str) or not re.fullmatch(r"[A-Z0-9]{4}", mic):
        raise SearchFailedError("de leverancier gaf geen geldige MIC")
    return mic


def find_reporting_identity(
    source: ReportingSource, raw_name: str, raw_isin: str
) -> IdentitySearch:
    """Zoek de onderneming bij de rapportagebron; slaat niets op.

    Een ongeldige zoekterm of ISIN geeft InvalidSearchQueryError zonder request.
    Kandidaten met beide controles staan bovenaan (verder in de volgorde van de bron); is
    er precies één, dan is die voorgeselecteerd.
    """
    name = search_query(raw_name)
    isin = raw_isin.strip().upper()
    if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}[0-9]", isin):
        raise InvalidSearchQueryError("Het effect heeft geen geldige ISIN.")
    found = source.find_identity(name, isin)
    candidates = sorted(found, key=lambda c: not (c.isin_linked and c.has_reports))
    both = [c for c in candidates if c.isin_linked and c.has_reports]
    notices: list[str] = []
    if not candidates:
        notices.append("Geen treffer bij het register; probeer een andere naam.")
    elif not any(c.isin_linked for c in candidates):
        notices.append(
            "Geen kandidaat is aan de ISIN van het effect gekoppeld; controleer de keuze."
        )
    elif not both:
        notices.append("Geen kandidaat met ISIN-koppeling heeft rapportages in het register.")
    elif len(both) > 1:
        notices.append("Meer dan één kandidaat heeft beide controles; kies zelf.")
    return IdentitySearch(
        tuple(candidates), both[0].identifier if len(both) == 1 else None, tuple(notices)
    )


def find_reports(
    source: ReportingSource,
    identifier: ReportingIdentifier,
    period_from: date,
    period_until: date,
) -> list[ReportReference]:
    """Rapportages met een periode-einde binnen het bereik, grenzen inclusief, op periode."""
    reports = source.find_reports(identifier, period_from, period_until)
    return sorted(
        (r for r in reports if period_from <= r.period_end <= period_until),
        key=lambda r: (r.period_end, r.registered_at, r.source_id),
    )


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
    return _years_back(today, _REPORT_YEARS + 1), today - timedelta(days=1)


def select_reports(
    reports: Iterable[ReportReference], today: date, fiscal_year_end: date | None = None
) -> list[ReportReference]:
    """De rapportages van de laatste vijf afgesloten boekjaren vóór `today`, oudste eerst.

    Per boekjaar telt de laatste deponering. Zonder bekend jaareinde telt per periode-einde.
    """
    closed = (report for report in reports if report.period_end < today)
    return _latest_reports(closed, fiscal_year_end)[-_REPORT_YEARS:]


def _report_year(end: date, fiscal_year_end: date | None) -> date | None:
    """Het bijbehorende boekjaareinde, ook voor een periode-einde over de jaargrens."""
    if fiscal_year_end is None:
        return end
    for year in range(max(date.min.year, end.year - 1), min(date.max.year, end.year + 1) + 1):
        anchor = _years_back(fiscal_year_end, fiscal_year_end.year - year)
        if abs((end - anchor).days) <= EODHD_KEY_DAYS:
            return anchor
    return None


def _latest_reports(
    reports: Iterable[ReportReference], fiscal_year_end: date | None
) -> list[ReportReference]:
    latest: dict[date, ReportReference] = {}
    for report in reports:
        year = _report_year(report.period_end, fiscal_year_end)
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


def _redelivered(old: ManualObservation, new: ManualObservation) -> str:
    """De toelichting bij een herlevering: die van de waarneming, met bij een som de cellen
    van de nieuwe levering (documentketen 2a); een gelijke levering laat haar ongewijzigd."""
    _, sep, cells = new.reason.partition(_SUM)
    return old.reason.partition(_SUM)[0] + sep + cells


def _figure_key(observation: ManualObservation) -> tuple[str, str, str]:
    """De sleutel van een automatische waarde binnen haar document: begrip en periode; een
    tekstbegrip heeft er één per document, ongeacht de verslagperiode (documentketen 4a)."""
    if is_text(observation.concept):
        return observation.concept, "", ""
    return observation.concept, observation.period_kind, observation.period_label


def _same_figure(old: ManualObservation, new: ManualObservation) -> bool:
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
    blijven de nieuwste `_REPORT_YEARS` perioden over nadat begin, einde en label uit alle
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
    return tuple(years[-_REPORT_YEARS:] if latest_esef is None else years)


def _append_eodhd_years(years: list[FiscalPeriod], year_ends: Iterable[date]) -> None:
    """Leid de perioden en labels af uit de geselecteerde jaareinden, oudste eerst."""
    labels = {year.label for year in years}
    for end in year_ends:
        previous = years[-1] if years else None
        if previous is not None:
            start = previous.end + timedelta(days=1)
        else:
            start = _years_back(end, 1) + timedelta(days=1) if end.year > 1 else date.min
        label = _year_label(start, end)
        if previous is not None and label in labels:
            label = str(int(previous.label) + 1)
        years.append(FiscalPeriod("boekjaar", label, start, end, f"EODHD: {end}"))
        labels.add(label)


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


def _with_current_fiscal_dates[T: (ManualObservation, Choice)](
    records: Iterable[T], calendar: tuple[FiscalPeriod, ...]
) -> tuple[T, ...]:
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

    linked: list[T] = []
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


def shares_max_age(dates: tuple[date, ...]) -> int:
    """De toegestane ouderdom in dagen van de aandelenstand op de peildatum: één
    rapportagecyclus plus 120 dagen. `dates` zijn de kwartaaldatums van de nieuwste standen
    op of vóór de peildatum, nieuwste eerst; de cyclus is de grootste afstand tussen de
    drie nieuwste, hooguit een jaar, en nul met minder dan twee standen."""
    newest = sorted(dates, reverse=True)[:3]
    gaps = [(later - earlier).days for later, earlier in pairwise(newest)]
    return min(max(gaps, default=0), 365) + SHARES_MARGIN_DAYS


def blocking_split(
    stand: date, reference_date: date, splits: Iterable[CapitalAction]
) -> CapitalAction | None:
    """De nieuwste splitsing na de standdatum tot en met de toetsdatum, of None."""
    return max(
        (s for s in splits if s.kind == "split" and stand < s.ex_date <= reference_date),
        key=lambda s: s.ex_date,
        default=None,
    )


def _shares_split_reason(split: CapitalAction) -> str:
    return f"Aandelenstand onbruikbaar door de splitsing van {split.ex_date}."


@dataclass(slots=True)
class _SnapshotSplits:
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
    splits: _SnapshotSplits,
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


def fx_code(pair: str) -> str:
    """De EODHD-code van een wisselkoers: `EURUSD.FOREX` is één EUR in USD."""
    return f"{pair}.FOREX"


def _exchange_value(
    currency: SnapshotCurrency, market: Iterable[SnapshotValue]
) -> tuple[SnapshotValue, ...]:
    """De wisselkoers op de handelsdag van de slotkoers als snapshotwaarde (`wisselkoers`,
    in rekenvaluta per eenheid noteringsvaluta); leeg zonder valutaverschil, slotkoers of
    dagkoers op die handelsdag."""
    close = next((v for v in market if v.concept == "slotkoers"), None)
    trade_date = None if close is None or not close.sources else close.sources[0].on_date
    rate = next((r for r in currency.rates if r.on_date == trade_date), None)
    if rate is None or currency.pair is None or currency.delivery_id is None:
        return ()
    return (
        SnapshotValue(
            "wisselkoers",
            None,
            None if close is None else close.on_date,
            rate.rate,
            "verhouding",
            currency.calculation.currency,
            "bevestigd",
            (
                SnapshotSource(
                    "eodhd",
                    str(currency.delivery_id),
                    f"{fx_code(currency.pair)} {rate.on_date}.close",
                    rate.rate,
                    rate.on_date,
                ),
            ),
            document_confirmed=False,
        ),
    )


def _filing_ends(esef: ReportsContent) -> dict[str, date]:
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


_CONCEPTS = {concept.key: concept for concept in CATALOG}
_NO_FIGURE_SOURCE = "het document is geen jaarverslag of kwartaalbericht meer"
# De reden van een cijferrun die een andere uitleesronde las dan bij het vastleggen geldt.
REREAD_REASON = "document intussen opnieuw uitgelezen"


def _cell_value(cell: FigureEvidenceCell, concept: str) -> Decimal:
    """De waarde van één cel van een som met dezelfde tekenregel als de cijferrun
    (`signed_value`), zodat de cellen optellen tot de vastgelegde waarde."""
    shown = shown_number(cell.shown)
    if shown is None:
        raise ValueError(f"Cel zonder getal: {cell.shown!r}")
    return signed_value(shown, cell.scale, _CONCEPTS[concept])


def _ran_at_text(document: Document) -> bool:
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


def _text_run(document: Document) -> UUID | None:
    """De laatste geslaagde uitleesronde van het document, of None."""
    return None if document.extraction is None else document.extraction.text_run_id


def find_quote(
    quote: str, position: int, here: str | None, texts: Callable[[], Iterable[str]]
) -> int | None:
    """De vindplaats van de bewaarde tekst in de huidige passages (documentketen 2b): de
    bewaarde positie als haar passage (`here`) de tekst bevat, anders de enige passage die
    haar bevat; anders None. Witruimte telt niet mee (`figures.normalize`); een lege tekst wordt
    nergens gevonden. `texts` geeft alle passages op volgorde en wordt alleen gelezen als de
    bewaarde positie de tekst niet meer heeft."""
    wanted = squash(quote)
    if not wanted:
        return None
    if here is not None and wanted in squash(here):
        return position
    found = [i for i, text in enumerate(texts(), start=1) if wanted in squash(text)]
    return found[0] if len(found) == 1 else None


_CURRENCY = re.compile(r"[A-Z]{3}")
_CONCEPT_REFERENCE = re.compile(r"`([a-z0-9_]+)`")


def concepts() -> tuple[Concept, ...]:
    """Geef alle begrippen in catalogusvolgorde."""
    return CATALOG


def _question_definition(key: str) -> str:
    """De definitie voor het model, met de definitie van elk begrip dat ze noemt
    (lease-definitie): ook als dat begrip niet gevraagd is, ziet het model dat een regel
    daarbij hoort en niet bij het gevraagde begrip."""
    definition = _CONCEPTS[key].definition
    named = dict.fromkeys(
        found for found in _CONCEPT_REFERENCE.findall(definition) if found in _CONCEPTS
    )
    return " ".join(
        [definition, *(f"(`{other}`: {_CONCEPTS[other].definition})" for other in named)]
    )


@dataclass(frozen=True, slots=True)
class _CheckedValue:
    concept: str
    unit: Literal["bedrag", "aantal", "fractie", "verhouding"]
    value: Decimal
    currency: str | None
    reason: str


def is_market_concept(key: str) -> bool:
    """Of een begrip publicatiedatums en automatische marktselectie gebruikt."""
    return key in MARKET_KEYS


def is_prior_ttm(value: SnapshotValue, reference_date: date) -> bool:
    """De TTM-omzet een jaar eerder: geen periode, een datum vóór de peildatum."""
    return (
        value.concept == PRIOR_TTM_CONCEPT
        and value.period is None
        and value.on_date is not None
        and value.on_date < reference_date
    )


def counts_for_analysis(snapshot: Snapshot, value: SnapshotValue) -> bool:
    """Telt een opgenomen waarde in een analyse (besluit valuta, punt 2): een bedrag of winst
    per aandeel alleen in de rekenvaluta van het snapshot, zodat geen analyse een koers naast
    een waarde in een andere valuta zet. Een snapshot van vóór spec 11 houdt al zijn waarden.
    De TTM-omzet een jaar eerder telt nooit: ze dient alleen de weergave van de groei."""
    if is_prior_ttm(value, snapshot.reference_date):
        return False
    if snapshot.currency is None:
        return True
    concept = _CONCEPTS.get(value.concept)
    return (
        concept is None
        or not in_calculation_currency(concept)
        or value.currency == snapshot.currency.calculation.currency
    )


def market_observation_scope(key: str, company_id: UUID, currency: str | None) -> str | None:
    """Lockbereik uit de catalogus en de rekenvaluta (`Evidence.calculation_currency`) of de
    onderneming.

    Geen marktbegrip geeft None. Een onbekende rekenvaluta blijft bij vastleggen onder
    de bestaande waarnemingsvalidatie vallen.
    """
    if not is_market_concept(key):
        return None
    concept = _CONCEPTS[key]
    scope = currency if concept.validity == "valuta" else str(company_id)
    return f"{scope}|{concept.key}"


def _check_observation(observation: ObservationInput) -> _CheckedValue:  # noqa: PLR0912 — validatieregels
    """Toets wat zonder opslag te toetsen is: reden, begrip, getal, teken, valuta en positie.

    Anders InvalidObservationError met de reden.
    """
    reason = observation.reason.strip()
    if not reason:
        raise InvalidObservationError("Reden is verplicht: zeg waarom deze waarneming nodig is")
    concept = _CONCEPTS.get(observation.concept)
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
    return _CheckedValue(concept.key, unit, value, currency, reason)


def _disputed(
    calendar: tuple[FiscalPeriod, ...],
    values: Iterable[SourceValue],
    concept: str,
    period: FiscalPeriod,
    source: DisputableSource,
) -> DisputedValue:
    """De waarde van `source` voor dit begrip en deze periode of datum in de bevestiging."""
    target = period.end if is_stock(concept) else period.period
    found = [
        value
        for item in confirm(calendar, values).confirmations
        if item.concept == concept and (item.on_date or item.period) == target
        for value in item.values
        if value.source == source
    ]
    where = f"{concept} {period.kind} {period.label}"
    if not found:
        raise InvalidObservationError(
            f"Geen {source}-waarde voor {where} in de bevestiging; er is niets te corrigeren"
        )
    if len({value.observation.value for value in found}) > 1:
        shown = ", ".join(str(value.observation.value) for value in found)
        raise InvalidObservationError(
            f"Meer dan één verschillende {source}-waarde voor {where} ({shown}); "
            "kies eerst welke je corrigeert"
        )
    first = found[0]
    return DisputedValue(
        source, first.origin, first.observation.source_path, first.observation.value
    )


def _chosen(
    confirmations: Iterable[Confirmation], choice: ChoiceInput, period: FiscalPeriod
) -> SourceValue:
    """De te kiezen waarde uit de actuele bevestiging (naast de actuele keuzes); anders
    InvalidChoiceError.

    De oorsprong is het filing-, leverings- of waarneming-ID, of het bronpad van de waarde:
    één EODHD-levering kan op dezelfde datum een jaar- en een kwartaalstand geven.
    """
    target = period.end if is_stock(choice.concept) else period.period
    where = f"{choice.concept} {period.kind} {period.label}"
    name = SOURCE_NAMES[choice.source]
    confirmation = next(
        (
            item
            for item in confirmations
            if item.concept == choice.concept and (item.on_date or item.period) == target
        ),
        None,
    )
    found = (
        []
        if confirmation is None
        else [v for v in confirmation.values if v.source == choice.source]
    )
    if confirmation is None or not found:
        raise InvalidChoiceError(
            f"Geen {name}-waarde voor {where} in de bevestiging; er is niets te kiezen"
        )
    if not choosable(confirmation, choice.source):
        raise InvalidChoiceError(_refusal(confirmation, choice.source, where))
    if choice.source_path is not None or choice.value is not None:
        return _bound(found, choice, f"De {name}-waarde voor {where}")
    if choice.origin is not None:
        found = [v for v in found if choice.origin in (v.origin, v.observation.source_path)]
        if not found:
            raise InvalidChoiceError(
                f"Geen {name}-waarde met oorsprong {choice.origin} voor {where}"
            )
    keys = {(v.observation.value, v.observation.unit, v.observation.currency) for v in found}
    if len(keys) > 1:
        shown = ", ".join(
            f"{v.origin} {v.observation.source_path} {v.observation.value}" for v in found
        )
        raise InvalidChoiceError(
            f"{name} heeft meer dan één waarde voor {where} ({shown}); noem de oorsprong "
            "(filing-, leverings- of waarneming-ID, of het bronpad)"
        )
    return found[0]


def _refusal(confirmation: Confirmation, source: SourceKind, where: str) -> str:
    """Waarom `choosable` een keuze van `source` weigert."""
    if confirmation.blocked is not None and source != "document":
        return (
            f"{where} is geblokkeerd door een ESEF-controle ({confirmation.blocked}); opnieuw "
            "kiezen omzeilt dat niet. Leg een waarneming met documentvindplaats vast"
        )
    if confirmation.status == "bevestigd":
        return f"{where} is bevestigd; geen keuze nodig"
    if confirmation.status == "leidend":
        name = SOURCE_NAMES[confirmation.values[0].source]
        return f"{where} is leidend: de {name}-waarde telt automatisch; geen keuze nodig"
    if confirmation.esef_precedes_eodhd and source == "eodhd":
        return f"ESEF heeft voorrang voor {where}; kies tussen ESEF en het document"
    return (
        f"Een waarde van alleen {SOURCE_NAMES[source]} is niet te kiezen ({where}: één bron); "
        "leg eerst een waarneming met documentvindplaats vast"
    )


def _bound(found: list[SourceValue], choice: ChoiceInput, what: str) -> SourceValue:
    """Precies de getoonde bronwaarde: dezelfde oorsprong, hetzelfde bronpad en dezelfde
    waarde; anders InvalidChoiceError, omdat een import haar intussen kan hebben veranderd."""
    if choice.origin is None or choice.source_path is None or choice.value is None:
        raise InvalidChoiceError("Oorsprong, bronpad en waarde horen samen; noem alle drie")
    try:
        shown = Decimal(choice.value.strip())
    except InvalidOperation:
        shown = Decimal("NaN")
    if not shown.is_finite():
        raise InvalidChoiceError(f"Waarde {choice.value!r} is geen getal")
    same = [
        v
        for v in found
        if v.origin == choice.origin and v.observation.source_path == choice.source_path
    ]
    if not same or any(v.observation.value != shown for v in same):
        raise InvalidChoiceError(
            f"{what} is gewijzigd sinds het laden; laad het overzicht opnieuw en kies dan"
        )
    return same[0]


def _in_report(observation: FinancialObservation, source_id: str) -> FinancialObservation:
    """Een waarneming zonder eigen rapportage hoort bij de rapportage van de levering."""
    if observation.report_id is not None:
        return observation
    return replace(
        observation, report_id=source_id, source_path=f"{source_id} {observation.source_path}"
    )


def _search_hit(item: object) -> tuple[str, str, ListingProposal] | None:
    """ISIN, naam en notering van een gewoon aandeel; None voor iets anders of onvolledigs."""
    if not isinstance(item, dict):
        return None
    text = {
        key: value.strip() if isinstance(value, str) else ""
        for key, value in item.items()
        if isinstance(key, str)
    }
    isin = text.get("ISIN", "").upper()
    symbol, exchange = text.get("Code", ""), text.get("Exchange", "")
    if text.get("Type") != _COMMON_STOCK or not (isin and symbol and exchange):
        return None
    raw_currency = text.get("Currency", "")
    currency, quote_unit = quote_subunit(raw_currency) or (_iso_currency(raw_currency), Decimal(1))
    listing = ListingProposal(
        symbol=symbol,
        exchange_code=exchange,
        mic=_EXCHANGE_MIC.get(exchange.upper()),
        currency=currency,
        quote_unit=quote_unit if currency else None,
        provider=PROVIDER,
        provider_code=f"{symbol}.{exchange}",
        primary=item.get("isPrimary") is True,
        exchange_name=_EXCHANGE_NAME.get(exchange.upper()),
        previous_close=_positive_number(item.get("previousClose")),
        previous_close_date=_iso_date(text.get("previousCloseDate", "")),
        close_currency=text.get("Currency") or None,
    )
    return isin, text.get("Name", ""), listing


def _positive_number(raw: object) -> Decimal | None:
    """Een JSON-getal groter dan nul; een tekst, boolean, NaN of oneindig niet."""
    if isinstance(raw, bool) or not isinstance(raw, int | float):
        return None
    value = Decimal(str(raw))
    return value if value.is_finite() and value > 0 else None


def _iso_date(raw: str) -> date | None:
    """Een datum als JJJJ-MM-DD; anders None."""
    try:
        return date.fromisoformat(raw) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw) else None
    except ValueError:
        return None


def _iso_currency(raw: str) -> str | None:
    """Alleen een ISO 4217-code van drie hoofdletters; `GBX` en `ZAc` niet."""
    if not re.fullmatch(r"[A-Z]{3}", raw):
        return None
    try:
        Currency(raw)
    except ValueError:
        return None
    return raw


def _split_adjusted(
    amount: Decimal, day: date, last_day: date, splits: Iterable[CapitalAction]
) -> Decimal:
    numerator = denominator = Decimal(1)
    for split in splits:
        if (
            split.kind == "split"
            and day < split.ex_date <= last_day
            and split.numerator is not None
            and split.denominator is not None
        ):
            numerator *= split.numerator
            denominator *= split.denominator
    return amount if numerator == denominator else amount * denominator / numerator


def _missing_split_warning(
    prices: Iterable[PriceObservation], splits: Iterable[CapitalAction], day: date
) -> str:
    split_days = {split.ex_date for split in splits}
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

    De slotkoersen staan op de aandelenbasis van de laatste handelsdag met een slotkoers.
    """
    closes = sorted(
        (price.trade_date, price.close, price.currency)
        for price in prices
        if price.close is not None
    )
    if not closes:
        return PriceSummary(status, None, ())
    last_date, last_close, currency = closes[-1]
    start = _years_back(last_date, _PRICE_YEARS)
    return PriceSummary(
        status,
        LastClose(last_date, last_close, currency),
        tuple(
            ClosingPrice(day, _split_adjusted(close, day, last_date, splits))
            for day, close, _ in closes
            if day >= start
        ),
    )


def close_extremes(
    prices: Iterable[PriceObservation],
    start: date,
    end: date,
    convert: Callable[[PriceObservation], Decimal | None] | None = None,
) -> tuple[ClosingPrice, ClosingPrice] | None:
    """De laagste en hoogste slotkoers na `start` tot en met `end`; bij gelijke uitersten de
    recentste handelsdag. None zonder slotkoers in het venster. Met `convert` telt elke dag
    omgerekend (vóór minimum en maximum); een dag zonder omrekening maakt het bereik None."""
    in_window = [p for p in prices if p.close is not None and start < p.trade_date <= end]
    window: list[ClosingPrice] = []
    for price in sorted(in_window, key=lambda p: p.trade_date, reverse=True):
        close = price.close if convert is None else convert(price)
        if close is None:
            return None
        window.append(ClosingPrice(price.trade_date, close))
    if not window:
        return None
    # min/max geven bij gelijke waarden het eerste element: de recentste handelsdag.
    return min(window, key=lambda c: c.close), max(window, key=lambda c: c.close)


def dividend_years(
    actions: Iterable[CapitalAction],
    today: date,
    splits: tuple[CapitalAction, ...] = (),
    last_day: date | None = None,
) -> tuple[DividendYear, ...]:
    """Per kalenderjaar van de ex-datum en per valuta de som van de dividenden per aandeel.

    Alleen de vijf volledige kalenderjaren vóór `today`; splitsingen tellen niet en een jaar
    zonder dividend ontbreekt. Een dividend zonder bedrag maakt de som van zijn jaar en valuta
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


def _years_back(today: date, years: int) -> date:
    try:
        return today.replace(year=today.year - years)
    except ValueError:  # 29 februari
        return today.replace(year=today.year - years, day=28)


def _payload_json(body: bytes) -> str:
    """De inhoud als JSON voor JSONB; geen JSON (bijvoorbeeld een foutpagina) wordt een string."""
    text = body.decode("utf-8", errors="replace").replace("\x00", "�")
    if "\\u0000" not in text:  # JSONB weigert een NUL-teken in tekst
        try:
            parse_payload(text)
        except InvalidDeliveryError:
            pass
        else:
            return text
    return json.dumps(text)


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


class DocumentStorage:
    """De documentbestanden zonder database: Application roept `store` buiten elke
    transactie aan, vóór het vastleggen van de metadata, en `remove` pas na de commit
    van het verwijderen."""

    def __init__(self, files: _DocumentFiles) -> None:
        self._files = files

    def store(self, document: PreparedDocument) -> str:
        """Bewaar de inhoud ongewijzigd; geeft de opslagverwijzing voor de metadata.

        Het bestand staat er vóór de metadata; een bestand zonder metadata is onschadelijk.
        """
        return self._files.store(document.sha256, document.content)

    def remove(self, storage_ref: str) -> None:
        """Verwijder een bestand dat geen document meer gebruikt.

        Een bestand zonder metadata is onschadelijk; mislukt dit, dan blijft het staan.
        """
        self._files.remove(storage_ref)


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

    def __init__(self, files: _DocumentFiles, pdf: _DocumentText) -> None:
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
class _Inputs:
    calendar: tuple[FiscalPeriod, ...]
    values: tuple[SourceValue, ...]
    checks: tuple[FilingCheck, ...]
    manual: tuple[ManualObservation, ...]
    choices: tuple[Choice, ...]
    current: dict[CombinationKey, CurrentChoice]
    confirmation: ConfirmationResult
    calculation: CalculationCurrency
    debt: dict[tuple[str, date], tuple[Decimal | None, ...]]
    esef_debt: dict[date, dict[str, EsefDebt]]
    # Balansdata waarop een ESEF-levering contractverplichtingen tagt.
    esef_contracts: frozenset[date] = frozenset()
    # Waarom het aandeel buiten de modelvorm valt (`model_scope_reason`); None daarbinnen.
    out_of_scope: str | None = None

    def sources(self) -> ConfirmationResult:
        """De bevestiging uit de bronnen, met de toets van het schuldtotaal en de afleiding
        van bruto schuld zonder leases."""
        confirmed = with_esef_debt_total(
            self.confirmation,
            self.current,
            self.calendar,
            debt=self.debt,
            esef_debt=self.esef_debt,
            checks=self.checks,
            currency=self.calculation.currency,
        )
        return with_gross_debt(
            confirmed,
            self.current,
            self.calendar,
            debt=self.debt,
            checks=self.checks,
            currency=self.calculation.currency,
        )

    def confirmed(self) -> ConfirmationResult:
        """De bevestiging naast de actuele keuzes."""
        return with_choices(self.sources(), self.current)


_OUT_OF_SCOPE = {"Banks": "Bank", "Insurance": "Verzekeraar"}


def model_scope_reason(fundamentals: object) -> str | None:
    """Waarom het aandeel buiten de modelvorm valt (MVP, Eén financieel contract): een bank
    of verzekeraar volgens GICS-industriegroep `General.GicGroup` (Banks 4010, Insurance
    4030). None binnen de modelvorm, ook zonder `General` of `GicGroup`."""
    general = fundamentals.get("General") if isinstance(fundamentals, dict) else None
    group = general.get("GicGroup") if isinstance(general, dict) else None
    soort = _OUT_OF_SCOPE.get(group) if isinstance(group, str) else None
    if soort is None:
        return None
    return f"{soort} (GICS {group}): het rekenmodel is gemaakt voor niet-financiële ondernemingen."


def _p0_shares_reason(
    state: _Inputs,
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
    choice = state.current.get(key)
    source = (
        value.sources[0]
        if choice is None or choice.expired
        else next(
            s
            for s in value.sources
            if same_source(s, choice.choice.source, choice.choice.origin, choice.choice.source_path)
        )
    )
    split = blocking_split(source.on_date or year.end, reference_date, splits)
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


_NOT_FOUND = "broncontrole: geen waarde voor deze post en periode in dit document"


def without_active_figures(
    manual: Iterable[ManualObservation], document_id: UUID
) -> tuple[ManualObservation, ...]:
    """De waarnemingen zonder de actieve automatische waarden van `document_id`: de invoer
    van de vraag van een figure-run. Een ingetrokken waarneming blijft, zodat een keuze
    ervoor vervallen blijft (`current_choices`)."""
    return tuple(
        o
        for o in manual
        if o.figure is None or o.document_id != document_id or o.withdrawn_at is not None
    )


class Evidence:
    def __init__(
        self,
        store: _EvidenceStore,
        files: _DocumentFiles,
        source_listings: Callable[[UUID], SourceListings] | None = None,
        obligations: Mapping[str, PeriodRequirement] | None = None,
        read: frozenset[str] = frozenset(),
    ) -> None:
        """`obligations`: de verplichting per begrip; `read`: de begrippen die rekenkern,
        rapport en modelvragen lezen, de enige die open staan (`open_requirements`). De
        samenstelling leidt beide af uit de leesbehoefte (spec 41)."""
        self._store = store
        self._files = files
        self._source_listings = source_listings
        self._obligations: Mapping[str, PeriodRequirement] = obligations or {}
        self._gelezen = read

    def fiscal_years(self, security_id: UUID) -> tuple[FiscalPeriod, ...]:
        """De boekjaren uit opgeslagen ESEF-filings en aanvullende EODHD-jaarrijen."""
        _, _, calendar, _ = self._fiscal_inputs(self._listings_for(security_id))
        return calendar

    def _listings_for(self, security_id: UUID) -> SourceListings:
        if self._source_listings is None:
            raise RuntimeError("Bronnoteringen niet aangesloten")
        return self._source_listings(security_id)

    def document_actualiteit(self, security_id: UUID, reference_date: date) -> DocumentActualiteit:
        """Lees de actualiteit zonder netwerk."""
        calendar = self.fiscal_years(security_id)
        periods = periods_until(calendar, reference_date)
        legacy = periods_until(calendar, reference_date, legacy=True)
        covered = coverage(self._store.report_searches(security_id), self.documents(security_id))
        return actualiteit(periods, covered, reference_date, legacy)

    def document_periods(self, security_id: UUID) -> dict[UUID, tuple[ReportPeriod, ...]]:
        """Per actief document de perioden waarvoor een zoekrun het vond; zonder netwerk."""
        return document_periods(
            self._store.report_searches(security_id), self.documents(security_id)
        )

    def open_periods(self, security_id: UUID) -> tuple[OpenPeriod, ...]:
        """Gevraagde perioden zonder actief document, met hun laatste kandidaat; zonder netwerk."""
        return open_periods(self._store.report_searches(security_id), self.documents(security_id))

    def row_waits(
        self,
        security_id: UUID,
        found: ConfirmationOverview,
        calendar: Iterable[FiscalPeriod],
        reference_date: date,
    ) -> dict[tuple[str, str], RowWait]:
        """Per (begrip, `calendar_label`) waarop een open vereiste regel zonder documentwaarde
        wacht (`completeness.row_waits`); alleen lokaal lezen, zonder netwerk. Buiten de
        modelvorm wacht geen regel: een ontbrekende waarde vraagt daar geen aandacht."""
        if found.model_scope_reason is not None:
            return {}
        return row_waits(
            calendar,
            found.rows,
            reference_date,
            self._store.report_searches(security_id),
            self.documents(security_id),
            self._gelezen,
        )

    def aanbevelingspassages(
        self,
        security_id: UUID,
        reference_date: date,
    ) -> tuple[tuple[DocumentPassage, UUID], ...]:
        """Passages met extractierevisie uit verwachte perioden; maximaal 300.000 tekens."""
        documents = expected_documents(
            self.fiscal_years(security_id),
            self._store.report_searches(security_id),
            self.documents(security_id),
            reference_date,
        )
        result: list[tuple[DocumentPassage, UUID]] = []
        remaining = 300_000
        for document_id in documents:
            document, _ = self.extraction_source(security_id, document_id)
            extraction = document.extraction
            if extraction is None or not extraction.has_text or extraction.text_run_id is None:
                continue
            for position, text in enumerate(self._store.passages(document_id), 1):
                if len(text) > remaining:
                    return tuple(result)
                result.append(
                    (DocumentPassage(document_id, position, text), extraction.text_run_id)
                )
                remaining -= len(text)
        return tuple(result)

    def find_document(self, security_id: UUID, sha256: str) -> Document | None:
        """Hetzelfde bestand bij dit aandeel, als het er al is."""
        return self._store.find_document(security_id, sha256)

    def record_document(
        self,
        security_id: UUID,
        document: PreparedDocument,
        storage_ref: str,
        now: datetime,
        origin: DocumentOrigin | None = None,
    ) -> DocumentAdded:
        """Leg de metadata vast van een al opgeslagen bestand, met de herkomst als die er is.

        Is hetzelfde bestand intussen bij dit aandeel toegevoegd, dan het bestaande document;
        de herkomst komt er dan bij.
        """
        candidate = Document(
            id=uuid4(),
            security_id=security_id,
            filename=document.filename,
            media_type=document.media_type,
            size_bytes=len(document.content),
            sha256=document.sha256,
            added_at=now,
            source_type=document.source_type,
            source_description=document.source_description,
            charset=document.charset,
        )
        stored = self._store.add_document(candidate, storage_ref)
        if origin is not None:
            self._store.add_origin(stored.id, origin)
        if stored.id != candidate.id:
            return DocumentAdded(self.extraction_source(security_id, stored.id)[0], created=False)
        # Een nieuw document begint direct als `bezig`; Application start de extractie.
        self.start_extraction(security_id, stored.id, now)
        return DocumentAdded(self.extraction_source(security_id, stored.id)[0], created=True)

    def add_origin(
        self, security_id: UUID, document_id: UUID, origin: DocumentOrigin
    ) -> Document | None:
        """Voeg de herkomst toe aan een bestaand document van dit aandeel, ook een ingetrokken;
        een bekende gevraagde URL voegt niets toe. Het document blijft gedeeld vergrendeld
        tot de commit; None als het intussen is verwijderd."""
        if self._store.lock_document(security_id, document_id, exclusive=False) is None:
            return None
        self._store.add_origin(document_id, origin)
        return self.extraction_source(security_id, document_id)[0]

    def set_document_source(
        self,
        security_id: UUID,
        document_id: UUID,
        source_type: str,
        source_description: str | None,
    ) -> Document:
        """Corrigeer het brontype; bestand, hash, naam, grootte en datum blijven gelijk.

        Een document van een ander aandeel geeft niet-gevonden.
        """
        checked_type, checked_description = document_source(source_type, source_description)
        updated = self._store.set_document_source(
            security_id, document_id, checked_type, checked_description
        )
        if updated is None:
            raise DocumentNotFoundError
        return updated

    def documents(self, security_id: UUID) -> list[Document]:
        return self._store.documents(security_id)

    def delete_document(
        self, security_id: UUID, document_id: UUID, observations: int, withdrawn_choices: int
    ) -> tuple[str, str] | None:
        """Wis het document met herkomst, extractie, passages, intrekking, cijferruns, alle
        waarnemingen erop en hun ingetrokken keuzes, in de transactie van de aanroeper; het
        bestand blijft staan. Geeft inhoudshash en opslagverwijzing.

        De databasefunctie weigert bij een tegenhouder (`document_use`) en wist dan niets.
        Zou zij meer waarnemingen of keuzes wissen dan bevestigd (bijvoorbeeld een keuze die
        na de telling werd ingetrokken), dan wist zij niets en geeft dit None. Een document van
        een ander aandeel, of een al verwijderd document, geeft niet-gevonden.
        """
        if self._store.lock_document(security_id, document_id, exclusive=True) is None:
            raise DocumentNotFoundError
        return self._store.delete_document(
            security_id, document_id, observations, withdrawn_choices
        )

    def delete_dossier(
        self, company_id: UUID, security_id: UUID, listing_ids: tuple[UUID, ...]
    ) -> list[tuple[str, str]]:
        """Verwijder het hele dossier in de transactie van de aanroeper; de bestanden blijven.

        Van de noteringen: imports, leveringen en alle feiten (ook ESEF). Van het aandeel:
        documenten met extractie, passages, herkomst en intrekking. Van de onderneming:
        boekjaren, handmatige waarnemingen, keuzes en snapshots met hun intrekkingen. De enige
        uitzondering op blijvend bronbehoud; een losse waarneming, keuze of snapshot blijft
        onverwijderbaar. Geeft (inhoudshash, opslagverwijzing) van elk verwijderd document,
        zodat de aanroeper na de commit ongebruikte bestanden kan opruimen.
        """
        return self._store.delete_dossier(company_id, security_id, listing_ids)

    def delete_analysis_sources(
        self,
        company_id: UUID,
        security_id: UUID,
        snapshot_id: UUID | None,
        citations: tuple[UUID, ...],
    ) -> None:
        """Wis in de transactie van de aanroeper de citaten van gewiste aanbevelingen en zo nodig
        het snapshot; elke analyse erop moet al gewist zijn (SnapshotInUseError).

        Alleen na Equity Intelligence en Analytics: een citaat dat een aanbeveling nog gebruikt,
        of een snapshot met een run, laat de databasefunctie of sleutel falen (migratie 0031).
        """
        if citations:
            self._store.delete_citations(security_id, citations)
        if snapshot_id is not None and not self._store.delete_snapshot(company_id, snapshot_id):
            raise InvalidSnapshotError("Snapshot bestaat niet bij deze onderneming")

    def file_in_use(self, sha256: str, storage_ref: str) -> bool:
        """Gebruikt nog een document, bij welk aandeel ook, deze inhoud of dit bestand?"""
        return self._store.file_in_use(sha256, storage_ref)

    def document_use(
        self, security_id: UUID, document_id: UUID, *, lock: bool = True
    ) -> DocumentUse:
        """Wat verwijderen meeneemt en wat het tegenhoudt (`DocumentUse`).

        Met `lock` vergrendelt het document exclusief tot het einde van de transactie van de
        aanroeper: een gelijktijdige waarneming, keuze, snapshot of citaat erop wacht, of is al
        vastgelegd en wordt gezien. Een document van een ander aandeel, of een al verwijderd
        document, geeft dan niet-gevonden. Zonder `lock` alleen lezen, voor de lijst.
        """
        if lock and self._store.lock_document(security_id, document_id, exclusive=True) is None:
            raise DocumentNotFoundError
        return self._store.document_use(document_id)

    def withdraw_document(self, security_id: UUID, document_id: UUID) -> Document:
        """Trek het document in, in de transactie van de aanroeper: bestand, extractie en
        passages blijven. Opnieuw intrekken verandert niets."""
        document = self._store.lock_document(security_id, document_id, exclusive=True)
        if document is None:
            raise DocumentNotFoundError
        self.protect_currency_document(document)
        self._store.withdraw_document(document_id)
        found = self._store.document(security_id, document_id)
        if found is None:
            raise DocumentNotFoundError
        return found[0]

    def record_market_update(  # noqa: PLR0913, PLR0917 — expliciete broncontext
        self,
        company_id: UUID,
        security_id: UUID,
        observation: ObservationInput,
        now: datetime,
        listings: SourceListings,
        day: date,
    ) -> ManualObservation | None:
        """Vul een ontbrekend begrip aan of leg een nieuwere editie van een verouderd begrip vast.

        De aanroeper houdt de marktbegripsessielock al vast vanaf de laatste controle
        vóór bronophaling tot na de commit van deze korte transactie.
        """
        concept = _CONCEPTS.get(observation.concept)
        if concept is None or concept.key not in MARKET_KEYS:
            raise InvalidObservationError("Geen marktbegrip")
        values, missing, warnings = self.market_values(company_id, listings, day)
        if concept not in missing:
            if concept.key not in warnings:
                return None
            latest = next(value.on_date for value in values if value.concept == concept.key)
            if latest is not None and date.fromisoformat(observation.period) <= latest:
                raise InvalidObservationError(
                    "Publicatiedag is niet nieuwer dan de bestaande waarneming"
                )
        return self.record_observation(company_id, security_id, observation, now, listings)

    def record_observation(
        self,
        company_id: UUID,
        security_id: UUID,
        observation: ObservationInput,
        now: datetime,
        listings: SourceListings | None,
    ) -> ManualObservation:
        """Leg een handmatige waarneming vast in de transactie van de aanroeper.

        Het label moet in de actuele kalender van de onderneming staan. Voor het staven van
        een TTM-stroom of een openingspost (kwartaalopening) is ook een afgesloten kwartaal
        toegestaan. De waarneming krijgt
        soort, begin (alleen bij een stroom) en einde van die periode. Het document hoort
        bij het effect en is niet ingetrokken; het blijft gedeeld vergrendeld tot de commit,
        zodat een gelijktijdige verwijdering de verwijzing ziet. Bij een correctie komt de
        betwiste waarde uit de ESEF- en EODHD-waarden die Evidence van `listings` leest;
        `listings` is dan verplicht. Ongeldig geeft InvalidObservationError en legt niets vast.
        Bij marktbegrippen houdt de aanroeper de sessielock voor `market_observation_scope`
        al vóór deze transactie vast, tot na commit of rollback.
        """
        if observation.corrects is not None and listings is None:
            raise ValueError("Een correctie vraagt de noteringen per bronsoort")
        checked = _check_observation(observation)
        if checked.concept in MARKET_KEYS:
            return self._record_market(company_id, security_id, observation, checked, now, listings)
        _, _, calendar, values = self._fiscal_inputs(
            listings if listings is not None else self._listings_for(security_id),
            with_values=observation.corrects is not None,
        )
        period = next((p for p in calendar if p.label == observation.period), None)
        if (
            period is None
            and checked.concept in (*TTM_CONCEPTS, *OPENING_CONCEPTS)
            and observation.corrects is None
        ):
            period = next(
                (
                    FiscalPeriod("kwartaal", p.label, p.start, p.end, "document")
                    for p in periods_until(calendar, now.date())
                    if p.kind == "kwartaal"
                    and p.label == observation.period
                    and p.end <= now.date()
                ),
                None,
            )
        if period is None:
            raise InvalidObservationError(
                f"Periode {observation.period!r} is geen boekjaar uit ESEF of EODHD"
            )
        document = self._store.lock_document(security_id, observation.document_id, exclusive=False)
        if document is None:
            raise InvalidObservationError(
                f"Document {observation.document_id} hoort niet bij dit effect"
            )
        if document.withdrawn_at is not None:
            raise InvalidObservationError(f"Document {document.filename} is ingetrokken")
        extraction = document.extraction
        items = None if extraction is None else extraction.item_count
        if items is not None and observation.position > items:
            kind = "pagina's" if document.media_type == "application/pdf" else "passages"
            raise InvalidObservationError(
                f"Positie {observation.position} bestaat niet; {document.filename} heeft "
                f"{items} {kind}"
            )
        disputed = (
            None
            if observation.corrects is None or listings is None
            else _disputed(
                calendar,
                (value for value in values if value.source != "sec"),
                checked.concept,
                period,
                observation.corrects,
            )
        )
        return self._store.add_observation(
            ManualObservation(
                id=uuid4(),
                company_id=company_id,
                concept=checked.concept,
                period_kind=period.kind,
                period_label=period.label,
                period_start=None if is_stock(checked.concept) else period.start,
                period_end=period.end,
                value=checked.value,
                unit=checked.unit,
                currency=checked.currency,
                document_id=document.id,
                document_security_id=document.security_id,
                filename=document.filename,
                media_type=document.media_type,
                position=observation.position,
                reason=checked.reason,
                recorded_at=now,
                disputed=disputed,
                citation_id=self._cite_quietly(document.id, observation.position, now),
            )
        )

    def scoped_documents(
        self, security_id: UUID, listings: SourceListings, day: date | None = None
    ) -> list[Document]:
        """De documenten van het effect en de gedeelde valutabronnen van zijn rekenvaluta op
        `day` (zonder dag: vandaag)."""
        currency = self._market_currency(listings, day)
        owned = [d for d in self.documents(security_id) if d.validity_currency is None]
        shared = [] if currency is None else self._store.currency_documents(currency)
        return sorted(owned + shared, key=lambda d: (d.added_at, d.id), reverse=True)

    def document_owner(
        self,
        security_id: UUID,
        document_id: UUID,
        listings: SourceListings,
        day: date | None = None,
    ) -> UUID:
        document = next(
            (d for d in self.scoped_documents(security_id, listings, day) if d.id == document_id),
            None,
        )
        if document is None:
            raise DocumentNotFoundError
        return document.security_id

    def snapshot_documents(self, company_id: UUID, snapshot_id: UUID) -> list[Document]:
        """Alleen documenten die het snapshot van deze onderneming werkelijk gebruikt.

        De vastgelegde bron bepaalt de eigenaar, onafhankelijk van de huidige valuta.
        """
        snapshot = self.snapshot(company_id, snapshot_id)
        documents = {}
        for value in snapshot.values:
            for source in value.sources:
                if source.document_id is None:
                    continue
                observation = self._store.manual_observation(UUID(source.origin))
                if observation is None or observation.document_id != source.document_id:
                    continue
                found = self._store.document(observation.document_security_id, source.document_id)
                if found is not None:
                    documents[source.document_id] = found[0]
        return sorted(documents.values(), key=lambda d: (d.added_at, d.id), reverse=True)

    def protect_currency_document(self, document: Document) -> None:
        if document.validity_currency is not None and any(
            b.kind == "snapshot" for b in self._store.document_use(document.id).blockers
        ):
            raise InvalidObservationError("Een snapshot gebruikt deze valutabron; niets gewijzigd")

    def _record_market(  # noqa: PLR0913, PLR0917 — één validatiepad
        self,
        company_id: UUID,
        security_id: UUID,
        observation: ObservationInput,
        checked: _CheckedValue,
        now: datetime,
        listings: SourceListings | None,
    ) -> ManualObservation:
        concept = _CONCEPTS[checked.concept]
        try:
            published = date.fromisoformat(observation.period)
        except ValueError:
            raise InvalidObservationError(
                "Periode van een marktbegrip is de publicatiedag (JJJJ-MM-DD)"
            ) from None
        if published > now.date():
            raise InvalidObservationError("Publicatiedag ligt na vandaag")
        if observation.corrects is not None:
            raise InvalidObservationError("Een marktbegrip heeft geen ESEF- of EODHD-correctie")
        # Een begrip per valuta geldt in de rekenvaluta van het dossier (besluit valuta, 4).
        currency = None
        if concept.validity == "valuta":
            currency = None if listings is None else self._market_currency(listings, None)
            if currency is None:
                raise InvalidObservationError(UNKNOWN_CURRENCY.capitalize())
        owner = security_id
        if listings is not None:
            try:
                owner = self.document_owner(security_id, observation.document_id, listings)
            except DocumentNotFoundError:
                raise InvalidObservationError(
                    "Document hoort niet bij dit effect of deze valuta"
                ) from None
        document = self._store.lock_document(owner, observation.document_id, exclusive=True)
        if document is None or document.withdrawn_at is not None:
            raise InvalidObservationError("Document ontbreekt of is ingetrokken")
        extraction = document.extraction
        if (
            extraction is None
            or extraction.item_count is None
            or observation.position > extraction.item_count
        ):
            raise InvalidObservationError(
                "Documentpositie bestaat niet; lees het document eerst uit"
            )
        if currency is not None:
            self._store.share_document(document.id, currency)
        return self._store.add_observation(
            ManualObservation(
                id=uuid4(),
                company_id=company_id,
                concept=checked.concept,
                period_kind="boekjaar",
                period_label=published.isoformat(),
                period_start=None,
                period_end=published,
                value=checked.value,
                unit=checked.unit,
                currency=currency,
                document_id=document.id,
                document_security_id=document.security_id,
                filename=document.filename,
                media_type=document.media_type,
                position=observation.position,
                reason=checked.reason,
                recorded_at=now,
                validity=concept.validity,
                citation_id=self._cite_quietly(document.id, observation.position, now),
            )
        )

    def _market_currency(self, listings: SourceListings, day: date | None) -> str | None:
        """De rekenvaluta waarin marktbegrippen per valuta gelden (besluit valuta, punt 4)."""
        return self.calculation_currency(listings, day or datetime.now(LOKALE_ZONE).date()).currency

    def _market_observations(
        self, company_id: UUID, currency: str | None
    ) -> tuple[ManualObservation, ...]:
        manual = [
            o
            for o in self._store.manual_observations(company_id)
            if o.concept in MARKET_KEYS and o.validity == "onderneming"
        ]
        shared = [] if currency is None else self._store.currency_observations(currency)
        return tuple(
            o
            for o in manual + shared
            if (found := self._store.document(o.document_security_id, o.document_id)) is not None
            and found[0].withdrawn_at is None
        )

    def _market_values(
        self, company_id: UUID, currency: str | None, day: date, until: date | None = None
    ) -> tuple[tuple[SnapshotValue, ...], tuple[Ruling, ...]]:
        """De marktselectie op `day`: per begrip de waarneming tot en met `until` (de koersdatum
        van P0), anders die tot en met `day`."""
        observations = self._market_observations(company_id, currency)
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

    def missing_market_concepts(
        self, company_id: UUID, listings: SourceListings, day: date
    ) -> tuple[Concept, ...]:
        """Ontbrekende marktbegrippen volgens precies de snapshotselectie op P."""
        return self.market_values(company_id, listings, day)[1]

    def market_concepts_to_refresh(
        self, company_id: UUID, listings: SourceListings, day: date
    ) -> tuple[Concept, ...]:
        _, missing, warnings = self.market_values(company_id, listings, day)
        return tuple(c for c in MARKET_CONCEPTS if c in missing or c.key in warnings)

    def missing_snapshot_market_concepts(self, snapshot: Snapshot) -> tuple[Concept, ...]:
        """Lees uitsluitend de onveranderlijke marktselectie van dit snapshot."""
        present = {value.concept for value in snapshot.values}
        return tuple(concept for concept in MARKET_CONCEPTS if concept.key not in present)

    def market_company_context(self, listing_id: UUID) -> dict[str, str | None]:
        """Land en sector uit de lokaal geïmporteerde fundamentals; geen bronophaling."""
        record = self._store.last_import(listing_id, "fundamentals", successful=True)
        general = {}
        if record is not None and record.delivery_id is not None:
            general = json.loads(self._store.delivery_payload(record.delivery_id)).get(
                "General", {}
            )
        return {
            "land_van_vestiging": (general.get("AddressData") or {}).get("Country"),
            "sector": general.get("Sector"),
            "industrie": general.get("Industry"),
        }

    def sec_cik(self, listings: SourceListings) -> str | None:
        """De SEC-CIK (`General.CIK`) uit de laatst geïmporteerde EODHD-fundamentals; alleen
        lokaal lezen, None zonder levering of CIK."""
        return self._fundamentals_cik(self._fundamentals_import(listings))

    def _fundamentals_cik(self, record: ImportRecord | None) -> str | None:
        if record is None or record.delivery_id is None:
            return None
        general = json.loads(self._store.delivery_payload(record.delivery_id)).get("General")
        cik = general.get("CIK") if isinstance(general, dict) else None
        code = str(cik)
        return code.zfill(10) if re.fullmatch(r"[0-9]{1,10}", code) and int(code) else None

    def market_source_passage(
        self,
        security_id: UUID,
        document_id: UUID,
        proof: MarketProof,
        value: str,
        *,
        reader: DocumentReader | None = None,
    ) -> DocumentPassage:
        """De eerste passage met het brongetal, als de waarde het brongetal na omzetting is."""
        try:
            expected = Decimal(value)
        except InvalidOperation:
            raise InvalidObservationError("Ongeldige marktwaarde") from None
        if not expected.is_finite() or market_source_value(proof) != expected:
            raise InvalidObservationError("Waarde komt niet overeen met brongetal en omzetting")
        document, storage_ref = self.extraction_source(security_id, document_id)
        passages = self._store.passages(document_id)
        if proof.observation_date is not None:
            in_table = (
                reader.dated_market_positions(document, storage_ref, proof)
                if reader is not None
                else set()
            )
            for position, text in enumerate(passages, 1):
                if position in in_table or supports_dated_market_line(text, proof):
                    return DocumentPassage(document_id, position, text)
            raise InvalidObservationError("Geen bronrij met het brongetal op de publicatiedag")
        candidates = [
            DocumentPassage(document_id, position, text)
            for position, text in enumerate(passages, 1)
            if supports_market_number(text, proof)
        ]
        if candidates:
            # Hetzelfde getal kan op meer rijen staan. Toon bij voorkeur de opgegeven
            # broncontext; de bestaande getalcontrole en haar weigeringen blijven gelijk.
            context = " ".join(proof.context.split()).casefold()
            return next(
                (p for p in candidates if context in " ".join(p.text.split()).casefold()),
                candidates[0],
            )
        raise InvalidObservationError("Geen passage met het brongetal in de opgehaalde bron")

    def _market_rows(
        self, company_id: UUID, currency: str | None, day: date
    ) -> tuple[OverviewRow, ...]:
        observations = self._market_observations(company_id, currency)
        values, missing = self._market_values(company_id, currency, day)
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
                        False,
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
                    None,
                    (),
                    False,
                    usable=value is not None,
                    automatic=value is not None,
                )
            )
        return tuple(rows)

    def manual_observations(self, company_id: UUID) -> tuple[ManualObservation, ...]:
        """Alle handmatige waarnemingen van de onderneming, ook ingetrokken, oudste eerst."""
        return tuple(self._store.manual_observations(company_id))

    def withdraw_observation(
        self,
        company_id: UUID,
        observation_id: UUID,
        reason: str,
        listings: SourceListings | None = None,
    ) -> ManualObservation:
        """Trek een waarneming van deze onderneming in, met reden; de waarneming blijft.

        Een onbekende waarneming, een van een andere onderneming, een al ingetrokken of een
        automatische waarneming geeft InvalidObservationError en wijzigt niets: alleen een
        figure-run van hetzelfde document trekt een automatische waarneming in
        (lease-definitie).
        """
        reason = reason.strip()
        if not reason:
            raise InvalidObservationError("Reden is verplicht: zeg waarom je intrekt")
        found = self._store.manual_observation(observation_id)
        if found is None:
            raise InvalidObservationError(f"Waarneming {observation_id} bestaat niet")
        if found.validity == "valuta":
            currency = None if listings is None else self._market_currency(listings, None)
            if currency is None or currency != found.currency:
                raise InvalidObservationError("Waarneming hoort niet bij de rekenvaluta")
        elif found.company_id != company_id:
            raise InvalidObservationError(
                f"Waarneming {observation_id} hoort bij een andere onderneming dan dit effect"
            )
        if found.validity == "valuta":
            document = self._store.lock_document(
                found.document_security_id, found.document_id, exclusive=True
            )
            if document is not None and self._store.observation_in_snapshot(found.id):
                raise InvalidObservationError(
                    "Een snapshot gebruikt deze valutawaarneming; niets gewijzigd"
                )
        if found.figure is not None:
            raise InvalidObservationError(
                "Een automatische waarneming trekt alleen een nieuwe figure-run van hetzelfde "
                "document in; leg een waarneming vast of kies een andere bron"
            )
        if not self._store.withdraw_observation(observation_id, reason):
            raise InvalidObservationError(f"Waarneming {observation_id} is al ingetrokken")
        withdrawn = self._store.manual_observation(observation_id)
        if withdrawn is None:
            raise InvalidObservationError(f"Waarneming {observation_id} bestaat niet")
        return withdrawn

    def record_choice(
        self,
        company_id: UUID,
        choice: ChoiceInput,
        now: datetime,
        listings: SourceListings,
    ) -> Choice:
        """Leg een keuze vast in de transactie van de aanroeper; de enige plek van kiezen.

        Te kiezen is een waarde die de actuele bevestiging voor deze combinatie toont, bij
        een conflict, of bij één bron alleen een documentwaarde. Een bronwaarde die afwijkt
        van de actuele keuze maakt de combinatie een conflict, zoals in de bevestiging.
        Evidence leest de ESEF- en EODHD-waarden van `listings` en de documentwaarden zelf,
        met dezelfde afleiding als `confirmation`. De keuze bewaart waarde, eenheid, valuta
        en vindplaats zelf, en de periode zoals in de kalender. Met bronpad en waarde kiest
        zij alleen precies die getoonde bronwaarde, uit diezelfde gelezen waarden. Ongeldig
        geeft InvalidChoiceError en legt niets vast.
        """
        reason = choice.reason.strip()
        if not reason:
            raise InvalidChoiceError("Reden is verplicht: zeg waarom je deze waarde kiest")
        if choice.concept in MARKET_KEYS:
            raise InvalidChoiceError("Marktbegrippen worden automatisch op publicatiedag gekozen")
        if choice.concept not in _CONCEPTS:
            raise InvalidChoiceError(f"Onbekend begrip {choice.concept!r}")
        state = self._read(company_id, listings, now)
        period = next((p for p in state.calendar if p.label == choice.period), None)
        if period is None:
            raise InvalidChoiceError(
                f"Periode {choice.period!r} is geen boekjaar uit ESEF of EODHD"
            )
        chosen = _chosen(state.confirmed().confirmations, choice, period)
        observation = chosen.observation
        return self._store.add_choice(
            Choice(
                id=uuid4(),
                company_id=company_id,
                concept=choice.concept,
                period_kind=period.kind,
                period_label=period.label,
                period_start=None if is_stock(choice.concept) else period.start,
                period_end=period.end,
                value=observation.value,
                unit=observation.unit,
                currency=observation.currency,
                source=choice.source,
                origin=chosen.origin,
                source_path=observation.source_path,
                reason=reason,
                recorded_at=now,
            )
        )

    def confirmation(
        self, company_id: UUID, listings: SourceListings, now: datetime
    ) -> ConfirmationState:
        """De bevestiging van de onderneming, alleen lokaal lezen; niets wordt gekozen of
        opgeslagen.

        Evidence leest de ESEF- en EODHD-waarden van `listings`, de niet-ingetrokken
        handmatige waarnemingen en de keuzes zelf; `record_choice` toetst tegen dezelfde
        afleiding. Het overzicht toont de vereiste combinaties op de datum van `now`.
        """
        inputs = self._read(company_id, listings, now)
        state = self._state(inputs, now)
        rows = self._market_rows(company_id, inputs.calculation.currency, now.date())
        return replace(state, overview=replace(state.overview, rows=state.overview.rows + rows))

    def _state(self, state: _Inputs, now: datetime) -> ConfirmationState:
        result = state.confirmed()
        found = overview(
            state.calendar,
            result,
            state.manual,
            state.choices,
            state.current,
            reference_date=now.date(),
            obligations=self._obligations_for(state),
            checks=state.checks,
            currency=state.calculation.currency,
        )
        return ConfirmationState(
            state.calendar,
            result,
            state.current,
            replace(found, model_scope_reason=state.out_of_scope),
        )

    def _read(
        self,
        company_id: UUID,
        listings: SourceListings,
        now: datetime,
        manual: tuple[ManualObservation, ...] | None = None,
        *,
        snapshot_splits: _SnapshotSplits | None = None,
    ) -> _Inputs:
        """Kalender, bronwaarden, handmatige waarnemingen, keuzes en de rekenvaluta op de
        peildatum (anders vandaag): de ene gelezen invoer van bevestiging, keuze en
        snapshot. Een figure-run biedt zelf de waarnemingen aan zonder de actieve
        automatische waarden van het eigen document."""
        day = now.date() if snapshot_splits is None else snapshot_splits.reference_date
        if snapshot_splits is not None and not snapshot_splits.actions:
            snapshot_splits = None
        if manual is None:
            manual = tuple(
                o
                for o in self._store.manual_observations(company_id)
                if o.concept not in MARKET_KEYS
            )
        esef, eodhd_years, calendar, values = self._fiscal_inputs(
            listings, with_values=True, snapshot_splits=snapshot_splits
        )
        manual = _with_current_fiscal_dates(self._annual_only(manual), calendar)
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
        choices = _with_current_fiscal_dates(self._store.choices(company_id), calendar)
        filing_ends = {} if esef is None else _filing_ends(esef)
        calculation = self._calculation(esef, calendar, eodhd_years, day)
        checks, esef_debt, esef_contracts = self._filing_evidence(esef)
        confirmation = confirm(
            calendar,
            values,
            manual,
            checks,
            filing_ends,
            currency=calculation.currency,
            calculation_source=calculation.source,
            reference_date=day,
            report_end=self._report_end(company_id, manual, day),
        )
        confirmation = with_notices(
            confirmation, self._sec_debt_notices(listings, calendar, eodhd_years)
        )
        current = current_choices(
            choices,
            manual,
            calendar,
            currency=calculation.currency,
            confirmations=confirmation.confirmations,
        )
        self._expire_wrong_eodhd_currencies(current)
        if snapshot_splits is not None:
            self._expire_split_shares(current, listings, snapshot_splits)
        return _Inputs(
            calendar,
            values,
            checks,
            manual,
            choices,
            current,
            confirmation,
            calculation,
            self._debt_parts(values),
            esef_debt,
            esef_contracts,
            self._model_scope_reason(listings),
        )

    def _report_end(
        self, company_id: UUID, manual: tuple[ManualObservation, ...], day: date
    ) -> date | None:
        """Het einde van de laatste verslagperiode (`_report_period`), uiterlijk `day`, van een
        actief jaarverslag of kwartaalbericht van een effect met guidance; None zonder."""
        ends: list[date] = []
        for security_id in {
            o.document_security_id
            for o in manual
            if o.concept == "guidance" and o.withdrawn_at is None
        }:
            calendar = self._reading_calendar(security_id, day)
            for document in self.documents(security_id):
                if document.withdrawn_at is None and document.source_type in FIGURE_SOURCE_TYPES:
                    period = self._report_period(
                        company_id,
                        document,
                        calendar,
                        (),
                        partial(self._store.passages, document.id),
                    )
                    if period is not None and period.end <= day:
                        ends.append(period.end)
        return max(ends, default=None)

    def _annual_only(self, manual: tuple[ManualObservation, ...]) -> tuple[ManualObservation, ...]:
        """Zonder de actieve citaten van `ANNUAL_REPORT_ONLY` uit een document dat nu geen
        jaarverslag meer is (brontype gewijzigd): die tellen niet (documentketen 4a)."""
        types: dict[UUID, str | None] = {}
        for o in manual:
            if o.concept in ANNUAL_REPORT_ONLY and o.withdrawn_at is None:
                found = self._store.document(o.document_security_id, o.document_id)
                types[o.document_id] = None if found is None else found[0].source_type
        return tuple(
            o
            for o in manual
            if types.get(o.document_id, "jaarverslag") == "jaarverslag"
            or o.concept not in ANNUAL_REPORT_ONLY
        )

    def _model_scope_reason(self, listings: SourceListings) -> str | None:
        """`model_scope_reason` uit de laatst geslaagde fundamentalsimport; alleen lokaal."""
        record = self._fundamentals_import(listings)
        if record is None or record.delivery_id is None:
            return None
        return model_scope_reason(json.loads(self._store.delivery_payload(record.delivery_id)))

    def _obligations_for(self, state: _Inputs) -> Mapping[str, PeriodRequirement]:
        """Buiten de modelvorm is geen begrip verplicht."""
        return {} if state.out_of_scope else self._obligations

    def _expire_wrong_eodhd_currencies(self, current: dict[CombinationKey, CurrentChoice]) -> None:
        """Een eerder gekozen EODHD-bedrag met de verkeerde rijvaluta telt niet meer.
        Vergelijk met de levering van de keuze zelf, zodat een herimport haar niet wijzigt."""
        deliveries: dict[str, object] = {}
        for key, item in current.items():
            choice = item.choice
            if item.expired or choice.source != "eodhd" or choice.unit != "bedrag":
                continue
            if choice.origin not in deliveries:
                deliveries[choice.origin] = parse_payload(
                    self._store.delivery_payload(UUID(choice.origin))
                )
            currency = eodhd_amount_currency(deliveries[choice.origin], choice.source_path)
            if currency is None or currency != choice.currency:
                current[key] = replace(item, expired=True)

    def _expire_split_shares(
        self,
        current: dict[CombinationKey, CurrentChoice],
        listings: SourceListings,
        splits: _SnapshotSplits,
    ) -> None:
        """Toets ook vastgelegde keuzes tegen de publicatiedag van hun eigen bron."""
        for key, item in current.items():
            choice = item.choice
            if item.expired or choice.concept != "aandelen_uitstaand":
                continue
            stand = choice.period_end
            published = splits.reference_date
            if choice.source == "eodhd":
                delivery_id = UUID(choice.origin)
                row = self._store.delivered_shares(delivery_id, choice.source_path)
                if row is not None:
                    stand = row.provider_key
                record = self._fundamentals_import(listings)
                fetched = (
                    record.fetched_at
                    if record is not None and record.delivery_id == delivery_id
                    else self._store.delivery_fetched_at(delivery_id)
                )
                if fetched is not None:
                    published = fetched.astimezone(LOKALE_ZONE).date()
            elif choice.source == "sec":
                accession = choice.source_path.split(" · ", 1)[0].removeprefix("10-K ")
                filings = sec_filings(self._store.delivery_payload(UUID(choice.origin)))
                published = next((day for day, acc in filings if acc == accession), published)
            elif choice.source == "esef" and listings.esef is not None:
                reports = self._store.report_imports(listings.esef, "esef")
                published = next(
                    (
                        r.report.registered_at.date()
                        for r in reports
                        if r.report.source_id == choice.origin
                    ),
                    published,
                )
            if splits.blocks(stand, published, choice.period_end):
                current[key] = replace(item, expired=True)

    def calculation_currency(self, listings: SourceListings, day: date) -> CalculationCurrency:
        """De rekenvaluta van het dossier op `day` (besluit valuta), uit de bewaarde
        levering van de bron van het nieuwste boekjaar."""
        esef, eodhd_years, calendar, _ = self._fiscal_inputs(listings)
        return self._calculation(esef, calendar, eodhd_years, day)

    def _fiscal_inputs(
        self,
        listings: SourceListings,
        *,
        with_values: bool = False,
        snapshot_splits: _SnapshotSplits | None = None,
    ) -> tuple[
        ReportsContent | None,
        dict[date, str | None],
        tuple[FiscalPeriod, ...],
        tuple[SourceValue, ...],
    ]:
        """Eén lokale bronselectie voor boekjaren, bronwaarden en rekenvaluta."""
        fundamentals = self._fundamentals_import(listings)
        eodhd_years = self._eodhd_years(fundamentals)
        esef = (
            None
            if listings.esef is None
            else self._reports(listings.esef, "esef", max(eodhd_years, default=None))
        )
        calendar = derive_fiscal_years(
            () if esef is None else esef.financials,
            {} if esef is None else _filing_ends(esef),
            eodhd_years,
        )
        delivery_id = self._sec_delivery(fundamentals)
        available = (
            self._source_values(esef, fundamentals)
            if with_values or delivery_id is not None
            else []
        )
        if snapshot_splits is not None:
            available = _shares_before_split(
                available, calendar, fundamentals, esef, snapshot_splits
            )
        if delivery_id is None:
            return esef, eodhd_years, calendar, tuple(available)
        calendar, sec = self._sec_values(
            delivery_id, eodhd_years, calendar, available, snapshot_splits=snapshot_splits
        )
        return esef, eodhd_years, calendar, (*available, *sec)

    def _fundamentals_import(self, listings: SourceListings) -> ImportRecord | None:
        if listings.eodhd is None:
            return None
        return self._store.last_import(listings.eodhd, "fundamentals", successful=True)

    def _eodhd_years(self, fundamentals: ImportRecord | None) -> dict[date, str | None]:
        if fundamentals is None or fundamentals.delivery_id is None:
            return {}
        return eodhd_year_currencies(self._store.delivery_payload(fundamentals.delivery_id))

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
        found = calculation_currencies(self._store.delivery_payload(delivery_id))
        return CalculationCurrency(found.get(end), years[end])

    def _debt_parts(
        self, values: Iterable[SourceValue]
    ) -> dict[tuple[str, date], tuple[Decimal | None, ...]]:
        """De delen van `shortLongTermDebtTotal` per EODHD-levering van de bronwaarden en
        balansdatum (`debt_parts`), voor de afleiding van bruto schuld. Alleen lokaal."""
        found: dict[tuple[str, date], tuple[Decimal | None, ...]] = {}
        for origin in sorted({v.origin for v in values if v.source == "eodhd"}):
            try:
                delivery_id = UUID(origin)
            except ValueError:
                continue
            payload = self._store.delivery_payload(delivery_id)
            found |= {(origin, day): parts for day, parts in debt_parts(payload).items()}
        return found

    def _filing_evidence(
        self, esef: ReportsContent | None
    ) -> tuple[tuple[FilingCheck, ...], dict[date, dict[str, EsefDebt]], frozenset[date]]:
        """Rekencontroles, bruto schuld en de balansdata met getagde contractverplichtingen uit
        de opgeslagen leveringen. De selectie van `reports` staat op verslagperiode-einde. Per
        balansdatum vervangt de nieuwere filing de schuldwaarden van de oudere, ook met een
        lege verzameling."""
        checks: list[FilingCheck] = []
        debt: dict[date, dict[str, EsefDebt]] = {}
        contracts: set[date] = set()
        seen: set[UUID] = set()
        for record in () if esef is None else esef.imports:
            if record.delivery_id is None or record.delivery_id in seen:
                continue
            seen.add(record.delivery_id)
            payload = self._store.delivery_payload(record.delivery_id)
            version = record.normalization_version or REPORT_NORMALIZATION_VERSION
            checks += gross_profit_checks(
                payload, record.report.source_id, net=version >= NET_REVENUE_VERSION
            )
            debt.update(esef_debt_parts(payload, record.report.source_id))
            contracts |= esef_contract_signals(payload)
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
            version = fundamentals.normalization_version or NORMALIZATION_VERSION
            if version < NORMALIZATION_VERSION:
                # De huidige normalisatie van fundamentals gebruikt alleen de rijvaluta.
                payload = self._store.delivery_payload(fundamentals.delivery_id)
                try:
                    facts = normalize("fundamentals", payload, "")
                except InvalidDeliveryError:
                    return values
            else:
                facts = self._store.facts(fundamentals.delivery_id, version)
            values += [
                SourceValue("eodhd", str(fundamentals.delivery_id), financial)
                for financial in facts.financials
            ]
        return values

    def _contract_rulings(
        self, state: _Inputs, fundamentals: ImportRecord | None
    ) -> tuple[Ruling, ...]:
        """Een melding op elk jaareinde waarop ESEF of de SEC-10-K contractverplichtingen tagt;
        de volledigheidscontrole toont haar alleen zonder getelde waarde."""
        delivery_id = self._sec_delivery(fundamentals)
        filings = (
            {} if delivery_id is None else sec_filings(self._store.delivery_payload(delivery_id))
        )
        return tuple(
            Ruling("contractverplichtingen", period.end, "ontbrekend", CONTRACT_NOTICE)
            for period in state.calendar
            if period.end in state.esef_contracts or sec_contract_signal(filings, period.end)
        )

    def _sec_debt_notices(
        self,
        listings: SourceListings,
        calendar: tuple[FiscalPeriod, ...],
        eodhd_years: Mapping[date, str | None],
    ) -> dict[CombinationKey, str]:
        """Per jaareinde waarom de 10-K geen bruto schuld inclusief leases geeft."""
        delivery_id = self._sec_delivery(self._fundamentals_import(listings))
        if delivery_id is None:
            return {}
        filings = sec_filings(self._store.delivery_payload(delivery_id))
        links = eodhd_period_links(calendar, {("boekjaar", end) for end in eodhd_years})
        notices: dict[CombinationKey, str] = {}
        for link in links:
            notice = sec_debt_notice(filings, link.provider_key, eodhd_years[link.provider_key])
            if notice is not None:
                notices["bruto_schuld_totaal", link.period.end] = notice
        return notices

    def _sec_delivery(self, fundamentals: ImportRecord | None) -> UUID | None:
        if fundamentals is None:
            return None
        latest = self._store.last_import(fundamentals.listing_id, "sec", successful=True)
        if (
            latest is None
            or latest.delivery_id is None
            or not latest.fact_count
            or latest.provider_code != self._fundamentals_cik(fundamentals)
        ):
            return None
        return latest.delivery_id

    def _sec_values(
        self,
        delivery_id: UUID,
        eodhd_years: Mapping[date, str | None],
        calendar: tuple[FiscalPeriod, ...],
        available: list[SourceValue],
        *,
        snapshot_splits: _SnapshotSplits | None = None,
    ) -> tuple[tuple[FiscalPeriod, ...], list[SourceValue]]:
        filings = sec_filings(self._store.delivery_payload(delivery_id))
        filed = {accession: day for day, accession in filings}
        links = {
            link.period: link.provider_key
            for link in eodhd_period_links(calendar, {("boekjaar", end) for end in eodhd_years})
        }
        eodhd = {
            (v.observation.provider_key, v.observation.concept)
            for v in available
            if v.source == "eodhd"
            and v.observation.period_kind == "boekjaar"
            and v.observation.concept != "aandelen_uitstaand"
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
            # Selecteer de overige SEC-posten op de oorspronkelijke EODHD-sleutel.
            facts = [
                fact
                for fact in sec_financials(filings, year, end, currency)
                if ((end, fact.concept) not in eodhd or fact.concept in SEC_PRECEDES_EODHD)
                and (fact.concept != "aandelen_uitstaand" or year.period not in years_with_shares)
                and (fact.period_start, fact.provider_key, fact.concept) not in esef
            ]
            balance_date = next(
                (fact.provider_key for fact in facts if fact.concept == "aandelen_uitstaand"),
                year.end,
            )
            if snapshot_splits is not None:
                facts = [
                    fact
                    for fact in facts
                    if fact.concept != "aandelen_uitstaand"
                    or fact.report_id is None
                    or not snapshot_splits.blocks(
                        fact.provider_key, filed[fact.report_id], balance_date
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
                        period_start=None if fact.period_start is None else period.start,
                    ),
                )
                for fact in facts
            )
        return tuple(periods), values

    def choices(self, company_id: UUID) -> tuple[Choice, ...]:
        """Alle keuzes van de onderneming, ook ingetrokken, oudste eerst."""
        return tuple(self._store.choices(company_id))

    def withdraw_choice(self, company_id: UUID, choice_id: UUID, reason: str) -> Choice:
        """Trek een keuze van deze onderneming in, met reden; de keuze blijft bewaard.

        Een onbekende keuze, een van een andere onderneming of een al ingetrokken keuze geeft
        InvalidChoiceError en wijzigt niets.
        """
        reason = reason.strip()
        if not reason:
            raise InvalidChoiceError("Reden is verplicht: zeg waarom je intrekt")
        found = self._store.choice(choice_id)
        if found is None:
            raise InvalidChoiceError(f"Keuze {choice_id} bestaat niet")
        if found.company_id != company_id:
            raise InvalidChoiceError(
                f"Keuze {choice_id} hoort bij een andere onderneming dan dit effect"
            )
        if not self._store.withdraw_choice(choice_id, reason):
            raise InvalidChoiceError(f"Keuze {choice_id} is al ingetrokken")
        withdrawn = self._store.choice(choice_id)
        if withdrawn is None:
            raise InvalidChoiceError(f"Keuze {choice_id} bestaat niet")
        return withdrawn

    def make_snapshot(
        self,
        company_id: UUID,
        reference_date: date,
        now: datetime,
        listings: SourceListings,
        market_listings: SourceListings | None = None,
    ) -> SnapshotMade:
        """Maak in de transactie van de aanroeper een snapshot op de peildatum.

        Per combinatie de actuele geldige keuze, anders de automatisch bruikbare waarde
        (esef-leidend-4, met de jaarsom over boekjaren vóór de peildatum); daarna de
        volledigheidscontrole met de actuele kalender, waarin een
        onopgelost conflict conflicterend en een controleblokkade ongeldig is. Een onbevestigde
        leveranciersnul is ongeldig en blijft buiten de opgeslagen waarden. Normaliseert
        eerst verouderde fundamentals uit de opgeslagen levering. Dezelfde inhoud geeft
        het bestaande snapshot. Een peildatum na vandaag geeft InvalidSnapshotError.

        `market_listings` bepaalt alleen de vier marktbegrippen. De bestaande bronselectie
        voor bedrijfsdata blijft `listings`. Het snapshot bewaart de rekenvaluta op de
        peildatum (jaar, valuta en bron), valuta en koerseenheid van de slotkoersnotering en
        bij een valutaverschil de dagelijkse wisselkoers uit de laatste geïmporteerde levering
        (`_exchange_rates`); de wisselkoers op de handelsdag van de slotkoers staat als waarde
        `wisselkoers` tussen de overige waarden.
        """
        if reference_date > now.date():
            raise InvalidSnapshotError(f"Peildatum {reference_date} ligt in de toekomst")
        fundamentals = self._fundamentals_import(listings)
        if fundamentals is not None:
            target = ImportTarget(
                fundamentals.listing_id, fundamentals.provider_code, listings.currency or ""
            )
            renewed = self.renormalize(target, "fundamentals")
            if renewed is not None and renewed.outcome == "failed":
                raise InvalidSnapshotError(f"EODHD-fundamentals: {renewed.error}")
        if listings.esef is not None:
            self._renormalize_reports(listings.esef, "esef")
        split_record = self._split_import(listings.eodhd)
        splits = self._import_facts(split_record).capital_actions
        snapshot_splits = _SnapshotSplits(splits, reference_date)
        state = self._read(company_id, listings, now, snapshot_splits=snapshot_splits)
        calculation = state.calculation
        # Op de peildatum geldt voor de automatische aandelenstand `_snapshot_market`,
        # ook als de peildatum samenvalt met een boekjaareinde met een EODHD- of SEC-stand.
        # Een actuele keuze op die combinatie houdt haar bronrijen, met de kwartaaldatum.
        chosen = state.current.get(("aandelen_uitstaand", reference_date))
        confirmations = tuple(
            item
            for item in state.sources().confirmations
            if not (
                item.concept == "aandelen_uitstaand"
                and item.on_date == reference_date
                and item.values
                and all(v.source in ("eodhd", "sec") for v in item.values)
                and (chosen is None or chosen.expired)
            )
        )
        values = self._with_availability(
            tuple(self._dated_choice(v) for v in snapshot_values(confirmations, state.current)),
            listings,
        )
        occupied = {item.concept for item in confirmations if item.on_date == reference_date}
        occupied.update(item.concept for item in values if item.on_date == reference_date)
        market, missing = self._snapshot_market(
            listings.eodhd, reference_date, now, occupied, split_record, splits
        )
        selected, market_missing = self._market_values(
            company_id,
            calculation.currency,
            reference_date,
            market_day(values + market, reference_date),
        )
        currency = self._snapshot_currency(listings, calculation, reference_date)
        values += market + self._with_availability(selected, listings)
        values += _exchange_value(currency, market)
        missing += market_missing
        # De openingsdatum (spec 33) vult de vijf balansposten alleen samen op de peildatum.
        extra_on_date: set[str] = set()
        if not occupied.intersection(OPENING_CONCEPTS):
            opening, opening_missing = opening_values(
                state.calendar,
                state.values,
                reference_date,
                self._balance_keys(state.values),
                calculation.currency,
                manual=state.manual,
                year_values=values,
            )
            opening = self._with_availability(opening, listings)
            ttm, ttm_missing = ttm_values(
                state.calendar,
                state.values,
                reference_date,
                opening,
                calculation.currency,
            )
            if opening:
                extra_on_date.add("kortlopende_beleggingen")
            extra_on_date.update(value.concept for value in ttm)
            extra_on_date.update(ruling.concept for ruling in ttm_missing)
            values += opening + ttm
            missing += opening_missing + ttm_missing
        observations = snapshot_observations(values, state.current, state.checks)
        split_rulings = tuple(
            Ruling("aandelen_uitstaand", end, "ontbrekend", _shares_split_reason(split))
            for end, split in snapshot_splits.blocked.items()
            if end < reference_date
        )
        missing += self._contract_rulings(state, fundamentals)
        completeness = check_completeness(
            CompletenessInput(
                company_id,
                reference_date,
                tuple(p.period for p in state.calendar),
                observations,
                snapshot_rulings(confirmations, state.current) + missing + split_rulings,
                calculation.currency,
            ),
            self._obligations_for(state),
            extra_on_date=extra_on_date,
        )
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
        return self._store.add_snapshot(
            Snapshot(
                id=uuid4(),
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
        )

    def _snapshot_currency(
        self, listings: SourceListings, calculation: CalculationCurrency, reference_date: date
    ) -> SnapshotCurrency:
        """Rekenvaluta, noteringsvaluta en koerseenheid; bij een valutaverschil de dagelijkse
        wisselkoers tot en met de peildatum uit de laatste geslaagde wisselkoersimport van de
        slotkoersnotering voor precies dit valutapaar. Alleen lokaal."""
        listing_currency, target = listings.currency, calculation.currency
        found = SnapshotCurrency(calculation, listing_currency, listings.quote_unit)
        if listings.eodhd is None or None in (listing_currency, target):
            return found
        if listing_currency == target:
            return found
        pair = f"{listing_currency}{target}"
        # Per notering én valutapaar: een latere import van een ander paar verdringt deze niet.
        record = self._store.last_import(
            listings.eodhd, FX_DATASET, successful=True, provider_code=fx_code(pair)
        )
        if record is None or record.delivery_id is None:
            return replace(found, pair=pair)
        version = record.normalization_version or NORMALIZATION_VERSION
        rates = tuple(
            ExchangeRate(price.trade_date, price.close)
            for price in self._store.facts(record.delivery_id, version).prices
            if price.close is not None and price.trade_date <= reference_date
        )
        return replace(found, pair=pair, delivery_id=record.delivery_id, rates=rates)

    def _balance_keys(self, values: Iterable[SourceValue]) -> tuple[date, ...]:
        """De kwartaalsleutels van de balans in de EODHD-levering van de bronwaarden (spec 33),
        ook van rijen zonder genormaliseerde post. Alleen lokaal."""
        keys: list[date] = []
        for origin in sorted({v.origin for v in values if v.source == "eodhd"}):
            try:
                delivery_id = UUID(origin)
            except ValueError:
                continue
            keys += quarter_balance_keys(self._store.delivery_payload(delivery_id))
        return tuple(keys)

    def _with_quotes(self, values: tuple[SnapshotValue, ...]) -> tuple[SnapshotValue, ...]:
        """Elke documentbron draagt document, positie en de tekst waarop haar waarneming rust
        (documentketen 2b), zodat de link haar vindplaats zoekt. Rust een automatische
        documentwaarde op meer regels (een som, of meer citaten van een tekstbegrip), dan wordt
        zij één documentbron per regel, met de vindplaats en de waarde van die cel (bij een
        tekstbegrip het aantal citaten). Alleen lokaal."""

        def quoted(source: SnapshotSource) -> tuple[SnapshotSource, ...]:
            if source.source != "document":
                return (source,)
            try:
                observation = self._store.manual_observation(UUID(source.origin))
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

        return tuple(
            replace(v, sources=tuple(q for s in v.sources for q in quoted(s))) for v in values
        )

    def _with_availability(
        self, values: tuple[SnapshotValue, ...], listings: SourceListings
    ) -> tuple[SnapshotValue, ...]:
        """Elke ESEF-, SEC- en documentbron krijgt haar bewezen dag van openbaarmaking: de
        lokale registratiedag van het ESEF-rapport, de indieningsdag van de 10-K, of bij een
        document `DocumentOrigin.published_on`, anders zijn lokale toevoegdatum (spec 34).
        EODHD blijft zonder. Alleen lokaal."""
        esef = {
            r.report.source_id: r.report.registered_at.astimezone(LOKALE_ZONE).date()
            for r in (
                () if listings.esef is None else self._store.report_imports(listings.esef, "esef")
            )
        }
        filed: dict[str, dict[str, date]] = {}
        sleutels = {_document_key(s) for v in values for s in v.sources if s.source == "document"}
        documents = {
            document_id: published or added.astimezone(LOKALE_ZONE).date()
            for document_id, (added, published) in self._store.document_dates(
                {k for k in sleutels if k is not None}
            ).items()
        }

        def day(source: SnapshotSource) -> date | None:
            if source.source == "esef":
                return esef.get(source.origin)
            if source.source == "document":
                sleutel = _document_key(source)
                return None if sleutel is None else documents.get(sleutel)
            if source.source != "sec":
                return None
            if source.origin not in filed:
                payload = self._store.delivery_payload(UUID(source.origin))
                filed[source.origin] = {acc: d for d, acc in sec_filings(payload)}
            accession = source.source_path.split(" · ", 1)[0].removeprefix("10-K ")
            return filed[source.origin].get(accession)

        return tuple(
            replace(v, sources=tuple(replace(s, available_on=day(s)) for s in v.sources))
            for v in values
        )

    def _dated_choice(self, value: SnapshotValue) -> SnapshotValue:
        """Een gekozen EODHD-aandelenstand zonder kwartaaldatum (de nieuwste levering laat haar
        weg) krijgt de datum uit de levering die de keuze aanwijst. Alleen lokaal."""
        if value.origin != "keuze" or value.concept != "aandelen_uitstaand":
            return value
        sources = []
        for source in value.sources:
            dated = source
            if source.source == "eodhd" and source.on_date is None:
                try:
                    delivery_id = UUID(source.origin)
                except ValueError:
                    delivery_id = None
                row = (
                    None
                    if delivery_id is None
                    else self._store.delivered_shares(delivery_id, source.source_path)
                )
                if row is not None and row.value == source.value:
                    dated = replace(source, on_date=row.provider_key)
            sources.append(dated)
        return replace(value, sources=tuple(sources))

    def _snapshot_market(  # noqa: PLR0913, PLR0917 — gebruik dezelfde splitsingen als de jaarstanden
        self,
        listing_id: UUID | None,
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
            found = self.snapshot_close(listing_id, reference_date)
            close = None if found is None else found[1].close
            if found is not None and close is not None:
                delivery_id, price = found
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
            stand, problem = (
                (
                    None,
                    f"Geen kwartaalstand op of binnen {SHARES_MARGIN_DAYS} dagen vóór de "
                    "peildatum; importeer fundamentals.",
                )
                if listing_id is None
                else self._snapshot_shares(listing_id, reference_date, now, split_record, splits)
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
                missing.append(Ruling("aandelen_uitstaand", reference_date, "ontbrekend", problem))
        return tuple(values), tuple(missing)

    def _snapshot_shares(
        self,
        listing_id: UUID,
        reference_date: date,
        now: datetime,
        record: ImportRecord | None,
        splits: tuple[CapitalAction, ...],
    ) -> tuple[tuple[UUID, FinancialObservation] | None, str]:
        """De nieuwste EODHD-kwartaalstand op of vóór de peildatum, binnen de ouderdom van
        `shares_max_age` en zonder splitsing tussen standdatum en peildatum; anders None en
        de reden. De leeftijd telt vanaf de kwartaaldatum die EODHD bij de stand noemt; elke
        geslaagde fundamentalsimport telt, ook als een nieuwere de stand weglaat. Zonder
        splitsingenimport die op of na de peildatum is opgehaald of nog actueel is, geldt
        120 dagen. Alleen lokaal."""
        standen = self._store.recent_quarter_shares(listing_id, reference_date)
        known = record is not None and (
            record.fetched_at.astimezone(LOKALE_ZONE).date() >= reference_date
            or now < record.fetched_at + MAX_AGE["splits"]
        )
        max_age = (
            shares_max_age(tuple(row.provider_key for _, row in standen))
            if known
            else SHARES_MARGIN_DAYS
        )
        step = (
            "importeer fundamentals." if known else "importeer fundamentals; importeer splitsingen."
        )
        split = (
            None
            if not standen
            else blocking_split(standen[0][1].provider_key, reference_date, splits)
        )
        if split is not None:
            ratio = "/".join(
                "?" if part is None else f"{part.normalize():f}"
                for part in (split.numerator, split.denominator)
            )
            return None, (
                f"De kwartaalstand van {standen[0][1].provider_key} ligt vóór de splitsing "
                f"{ratio} van {split.ex_date}; de volgende EODHD-stand is nodig. {step}"
            )
        if not standen or (reference_date - standen[0][1].provider_key).days > max_age:
            return None, (
                f"Geen kwartaalstand op of binnen {max_age} dagen vóór de peildatum; {step}"
            )
        return standen[0], ""

    def snapshots(self, company_id: UUID) -> tuple[Snapshot, ...]:
        """Alle snapshots van de onderneming, oudste eerst."""
        return tuple(self._store.snapshots(company_id))

    def snapshot(self, company_id: UUID, snapshot_id: UUID) -> Snapshot:
        """Eén snapshot van deze onderneming; anders InvalidSnapshotError."""
        found = self._store.snapshot(snapshot_id)
        if found is None:
            raise InvalidSnapshotError(f"Snapshot {snapshot_id} bestaat niet")
        if found.company_id != company_id:
            raise InvalidSnapshotError(
                f"Snapshot {snapshot_id} hoort bij een andere onderneming dan dit effect"
            )
        return found

    def snapshot_close(
        self, listing_id: UUID | None, reference_date: date
    ) -> tuple[UUID, PriceObservation] | None:
        """De lokale slotkoers voor P, inclusief de zeven voorafgaande dagen."""
        return (
            None
            if listing_id is None
            else self._store.latest_close(
                listing_id, reference_date - timedelta(days=7), reference_date
            )
        )

    def snapshot_close_listings(self, snapshot: Snapshot) -> tuple[UUID | None, ...] | None:
        """De notering per bron van de slotkoers op de peildatum, uit de levering die haar
        aanwijst; None per bron die niet naar een levering wijst, en None zonder slotkoers."""
        close = next(
            (
                value
                for value in snapshot.values
                if value.concept == "slotkoers" and value.on_date == snapshot.reference_date
            ),
            None,
        )
        if close is None:
            return None
        listings: list[UUID | None] = []
        for source in close.sources:
            try:
                delivery_id = UUID(source.origin) if source.source == "eodhd" else None
            except ValueError:
                delivery_id = None
            listings.append(
                None if delivery_id is None else self._store.delivery_listing(delivery_id)
            )
        return tuple(listings)

    def snapshot_year_end_closes(
        self, snapshot: Snapshot, year_ends: tuple[date, ...]
    ) -> dict[date, SnapshotSource]:
        """Kies per boekjaareinde de laatste slotkoers uit precies de P0-levering."""
        anchor = next(
            (
                source
                for value in snapshot.values
                if value.concept == "slotkoers" and value.on_date == snapshot.reference_date
                for source in value.sources
                if source.source == "eodhd" and source.on_date is not None
            ),
            None,
        )
        if anchor is None:
            return {}
        prices = self._store.closes_from_delivery(UUID(anchor.origin), anchor)
        closes = {}
        for end in year_ends:
            price = next((item for item in prices if item.trade_date <= end), None)
            if price is not None and price.close is not None:
                closes[end] = SnapshotSource(
                    anchor.source,
                    anchor.origin,
                    f"{price.trade_date}.close",
                    price.close,
                    price.trade_date,
                )
        return closes

    def close_range(
        self,
        value: SnapshotValue,
        start: date,
        end: date,
        convert: Callable[[PriceObservation], Decimal | None] | None = None,
    ) -> CloseRange | None:
        """Laagste en hoogste slotkoers na `start` tot en met `end` uit de levering en
        bronrevisie van deze vastgelegde slotkoers, per dag omgerekend met `convert` als die
        er is. None als de koers niet uit precies één EODHD-levering komt, het venster geen
        koersen heeft, een dag niet om te rekenen is of meer dan één verschillende
        bronrevisie van de levering deze koers bevat (de gebruikte revisie is dan niet
        eenduidig, ook niet bij gelijke uitersten). Gelijke revisies, zoals na een nieuwe
        normalisatieversie die de koersen niet raakt, tellen als één. Een splitsing in het
        venster geeft CloseRangeSplitError met de datum."""
        if len(value.sources) != 1:
            return None
        (anchor,) = value.sources
        if anchor.source != "eodhd" or anchor.on_date is None:
            return None
        try:
            delivery_id = UUID(anchor.origin)
        except ValueError:
            return None
        revisions = tuple(dict.fromkeys(self._store.revisions_with_close(delivery_id, anchor)))
        if len(revisions) != 1:
            return None
        listing_id = self._store.delivery_listing(delivery_id)
        splits = self._import_facts(self._split_import(listing_id)).capital_actions
        if (split := blocking_split(start, end, splits)) is not None:
            raise CloseRangeSplitError(f"Splitsing van {split.ex_date} in het koersvenster.")
        extremes = close_extremes(revisions[0], start, end, convert)
        if extremes is None:
            return None
        low, high = extremes
        return CloseRange(delivery_id, listing_id, low, high)

    def open_document(self, security_id: UUID, document_id: UUID) -> DocumentDownload:
        """Het document van dit aandeel met zijn bytes; een ander aandeel geeft niet-gevonden."""
        found = self._store.document(security_id, document_id)
        if found is None:
            raise DocumentNotFoundError
        document, storage_ref = found
        return DocumentDownload(document, self._files.open(storage_ref))

    def start_extraction(
        self, security_id: UUID, document_id: UUID, now: datetime
    ) -> DocumentExtraction:
        """Een nieuwe run, ook als er al een loopt of het proces wegviel; alleen de laatste
        run legt zijn uitkomst vast. Een document van een ander aandeel geeft niet-gevonden."""
        started = self._store.start_extraction(security_id, document_id, uuid4(), now)
        if started is None:
            raise DocumentNotFoundError
        return started

    def extraction_source(self, security_id: UUID, document_id: UUID) -> tuple[Document, str]:
        """Het document met zijn opslagverwijzing, voor `DocumentReader`."""
        found = self._store.document(security_id, document_id)
        if found is None:
            raise DocumentNotFoundError
        return found

    def record_extraction(
        self, document_id: UUID, run_id: UUID, result: ExtractedText, now: datetime
    ) -> DocumentExtraction | None:
        """Leg in de transactie van de aanroeper de uitkomst vast: een geslaagde ronde
        vervangt tekst en uitkomst, een mislukte zet alleen status en reden van de poging en
        laat de tekst van de vorige geslaagde ronde staan.

        None als intussen een nieuwere run is gestart; die legt dan zelf vast.
        """
        status = extraction_status(result)
        failed = status == "mislukt"
        reason = (result.reason or "onbekende fout")[:EXTRACTION_REASON_MAX_LENGTH]
        return self._store.record_extraction(
            document_id,
            run_id,
            status=status,
            extractor=result.extractor,
            extractor_version=result.extractor_version,
            item_count=None if failed else len(result.items),
            empty_count=None if failed else empty_count(result.items),
            reason=reason if failed else None,
            finished_at=now,
            items=() if failed else result.items,
        )

    # --- Cijfers uit documenten (documentcijfers) ------------------------------------------

    def start_figure_run(
        self, security_id: UUID, document_id: UUID, provider: FigureProvider, now: datetime
    ) -> FigureRun:
        """Een nieuwe figure-run (`_start_figure_run`); een lopende run is daarmee ingehaald."""
        started = self._start_figure_run(security_id, document_id, provider, now)
        if started is None:
            raise RuntimeError("figure-run niet gestart")
        return started

    def start_figure_run_unless_running(
        self, security_id: UUID, document_id: UUID, provider: FigureProvider, now: datetime
    ) -> FigureRun | None:
        """De run na een uitleesronde (`_start_figure_run`): None zolang een run loopt."""
        return self._start_figure_run(security_id, document_id, provider, now, unless_running=True)

    def _start_figure_run(
        self,
        security_id: UUID,
        document_id: UUID,
        provider: FigureProvider,
        now: datetime,
        *,
        unless_running: bool = False,
    ) -> FigureRun | None:
        """Een nieuwe figure-run op `bezig` met de gekozen provider en de actuele
        catalogusversie; een lopende run van dit document is daarmee ingehaald en schrijft
        niets meer. Alleen bij een jaarverslag of kwartaalbericht van dit aandeel, beslist onder
        de exclusieve documentlock; een ander aandeel geeft niet-gevonden, een ander brontype
        InvalidDocumentError. Met `unless_running` (de run na een uitleesronde) start niets
        (None) als een run loopt of liep toen de tekst werd vastgelegd: die eindigt `mislukt`
        met REREAD_REASON en blijft zo in Documenten staan (documentketen 2b), ook als hij
        eindigde vóór deze start."""
        document = self._store.lock_document(security_id, document_id, exclusive=True)
        if document is None:
            raise DocumentNotFoundError
        if document.source_type not in FIGURE_SOURCE_TYPES:
            raise InvalidDocumentError(
                "Cijfers lezen kan alleen bij een jaarverslag of kwartaalbericht"
            )
        if unless_running and _ran_at_text(document):
            return None
        return self._store.start_figure_run(
            document_id,
            uuid4(),
            provider,
            CATALOG_VERSION,
            FIGURE_READ_VERSION,
            now,
            _text_run(document),
        )

    def source_check_target(
        self,
        company_id: UUID,
        security_id: UUID,
        concept: str,
        label: str | None,
        on_date: date | None,
    ) -> SourceCheckTarget:
        """Broncontrole-opdracht (`SourceCheckTarget`) voor de post met snapshotverwijzing
        `concept` en periodelabel `label`, of een standgrootheid op `on_date`. Een document
        hoort bij een periode als een zoekrun het vond voor een periode met hetzelfde einde
        (`document_periods`) of als het een actieve waarneming met dat periode-einde draagt;
        een document zonder bekende periode (geen zoekrun, geen waarneming, zoals een net
        toegevoegd jaarverslag) telt ook, want niets sluit het uit. Leeg bij een begrip dat
        geen document leest (bron E of buiten de leesbehoefte) of een periode buiten de
        kalender, zoals TTM. Alleen lokaal lezen."""
        known = _CONCEPTS.get(concept)
        if (
            known is None
            or known.expected_source == "E"
            or known.unit == "tekst"
            or concept not in self._gelezen
        ):
            return SourceCheckTarget((), ())
        periods = tuple(
            p
            for p in self.fiscal_years(security_id)
            if (p.label == label if label is not None else is_stock(concept) and p.end == on_date)
        )
        if not periods:
            return SourceCheckTarget((), ())
        labels = {p.label for p in periods}
        ends = {p.end for p in periods}
        active = [o for o in self._store.manual_observations(company_id) if o.withdrawn_at is None]
        underpinned = {
            o.document_id for o in active if o.concept == concept and o.period_label in labels
        }
        dated = self._document_ends(security_id, active)
        documents = tuple(
            d.id
            for d in self.documents(security_id)
            if d.withdrawn_at is None
            and d.source_type in FIGURE_SOURCE_TYPES
            and d.extraction is not None
            and d.extraction.has_text
            and d.id not in underpinned
            and (d.id not in dated or not dated[d.id].isdisjoint(ends))
        )
        return SourceCheckTarget(tuple((concept, p.label) for p in periods), documents)

    def _document_ends(
        self, security_id: UUID, active: Iterable[ManualObservation]
    ) -> dict[UUID, set[date]]:
        """Per document de periode-einden waarbij het hoort (`source_check_target`): van de
        perioden waarvoor een zoekrun het vond (`document_periods`) en van zijn actieve
        waarnemingen. Een document zonder bekende periode staat er niet in."""
        known: dict[UUID, set[date]] = {
            document_id: {p.end for p in periods}
            for document_id, periods in self.document_periods(security_id).items()
        }
        for observation in active:
            if not is_text(observation.concept):  # een citaat noemt geen periode (4a)
                known.setdefault(observation.document_id, set()).add(observation.period_end)
        return known

    def outdated_figure_documents(self, security_id: UUID) -> tuple[UUID, ...]:
        """De verouderde documenten van dit aandeel (`outdated_figure_documents`); leest alleen."""
        return outdated_figure_documents(
            self._store.documents(security_id), self._store.figure_run_versions(security_id)
        )

    def outdated_html_documents(self, security_id: UUID) -> tuple[UUID, ...]:
        """De HTML-documenten van dit aandeel met een oudere uitleesversie
        (`outdated_html_documents`); leest alleen."""
        return outdated_html_documents(self._store.documents(security_id))

    def start_outdated_figure_run(
        self, security_id: UUID, document_id: UUID, provider: FigureProvider, now: datetime
    ) -> FigureRun | None:
        """Cijfers bijwerken na een nieuwe catalogus- of leesversie: een figure-run op `bezig`
        voor dit document als het onder de exclusieve documentlock nog verouderd is; anders
        None. Per document, zodat alleen het document dat gelezen wordt op `bezig` staat."""
        document = self._store.lock_document(security_id, document_id, exclusive=True)
        if document is None or not outdated_figure_documents(
            (document,), self._store.figure_run_versions(security_id)
        ):
            return None
        return self._store.start_figure_run(
            document.id,
            uuid4(),
            provider,
            CATALOG_VERSION,
            FIGURE_READ_VERSION,
            now,
            _text_run(document),
        )

    def interrupt_figure_runs(self, started_before: datetime, now: datetime) -> int:
        """Na de start van het API-proces: een run op `bezig` die vóór `started_before` (de
        start van dit proces) begon, heeft geen modelbeurt meer, want die liep in het vorige
        proces. Hij wordt `mislukt`, zodat een nieuwe start niet blijft wachten; een late
        uitkomst schrijft niets meer. Een run van dit proces blijft staan, dus herhalen is
        veilig. Geeft het aantal."""
        return self._store.interrupt_figure_runs(started_before, now)

    def interrupt_document_tasks(self, started_before: datetime, now: datetime) -> int:
        return (
            self.interrupt_figure_runs(started_before, now)
            + self._store.interrupt_extractions(started_before, now)
            + self._store.interrupt_report_searches(started_before, now)
        )

    def fail_abandoned_figure_runs(self, run_ids: set[UUID], now: datetime) -> int:
        """Registreer alleen de status van afgebroken runs, zonder hun waarnemingen te wijzigen."""
        return self._store.fail_abandoned_figure_runs(run_ids, now) if run_ids else 0

    def figure_request(  # noqa: PLR0913, PLR0917 — invoer expliciet, reden per weigering
        self,
        company_id: UUID,
        security_id: UUID,
        document_id: UUID,
        run_id: UUID,
        listings: SourceListings,
        now: datetime,
        company_name: str,
        extra: Collection[tuple[str, str]] = (),
    ) -> FigureRequest | str:
        """De vraag aan het model: de vereiste combinaties die nu niet bruikbaar zijn (uit de
        catalogus en de actuele kalender), en die met één gestructureerde bron
        (`single_source_requirements`) over een periode waarbij het document hoort, met de
        tekst per pagina of passage. De eigen
        automatische waarden van dit document tellen daarbij niet mee, zodat opnieuw lezen
        ze kan vervangen. Combinaties van oudere versies worden ook bij een bruikbare waarde
        opnieuw gevraagd, zolang hun periode nog in de kalender staat. Alleen lokaal lezen.
        Een reden als het document geen uitgelezen tekst heeft. De vraag noemt `company_name`;
        het model zegt of de tekst over een andere onderneming gaat; een groot document leest
        de run in delen (`read_in_parts`). Een intussen ingehaalde run en een document dat
        intussen geen jaarverslag of kwartaalbericht meer is, krijgen ook een reden, zodat ze
        het model niet aanroepen. `extra` (begrip, kalenderlabel) vraagt de
        broncontrole-opdracht daarbij, ook als die combinatie al bruikbaar is
        (`source_check_target`).
        Een ingetrokken document krijgt een vraag zonder combinaties: geen modelbeurt, alleen
        de versieregel bij het vastleggen (lease-definitie)."""
        found = self._store.document(security_id, document_id)
        if found is None:
            raise DocumentNotFoundError
        if self._store.open_figure_run(document_id, run_id) is None:
            return "ingehaald door een nieuwere start"
        document = found[0]
        if document.source_type not in FIGURE_SOURCE_TYPES:
            return _NO_FIGURE_SOURCE
        if document.withdrawn_at is not None:
            # Alleen de versieregel (`record_figure_run`); geen vraag, dus geen modelbeurt.
            return FigureRequest(run_id, (), (), document.media_type != "application/pdf")
        extraction = document.extraction
        if extraction is None or not extraction.has_text:
            status = "geen" if extraction is None else extraction.status
            return f"de tekst van het document is niet uitgelezen (extractie {status})"
        pages = self._store.passages(document_id)
        manual = self._store.manual_observations(company_id)
        inputs = self._read(company_id, listings, now, without_active_figures(manual, document_id))
        state = self._state(inputs, now)
        dates = {
            (row.concept, row.calendar_label or ""): (
                None if row.period is None else row.period.start,
                row.period.end if row.period is not None else row.on_date or now.date(),
            )
            for row in open_requirements(
                state.calendar, state.overview.rows, now.date(), self._gelezen
            )
        }
        outdated = self._store.outdated_figures(document_id, run_id)
        periods = {(p.kind, p.label): p for p in state.calendar}
        for observation in manual:
            if observation.id not in outdated or observation.withdrawn_at is not None:
                continue
            period = periods.get((observation.period_kind, observation.period_label))
            known = _CONCEPTS.get(observation.concept)
            # Bron E wordt niet gevraagd (`open_requirements`): de run trekt die waarde in. Een
            # niet-gedeclareerd begrip wordt ook niet gevraagd; zijn waarde blijft staan.
            if (
                period is not None
                and known is not None
                and known.expected_source != "E"
                and known.unit != "tekst"
                and observation.concept in self._gelezen
            ):
                start = None if is_stock(observation.concept) else period.start
                dates.setdefault((observation.concept, period.label), (start, period.end))
        # Automatisch nalezen: ook een vereiste combinatie die op één gestructureerde bron
        # rust, over een periode waarbij dit document hoort zoals bij `source_check_target`.
        ends = self._document_ends(security_id, (o for o in manual if o.withdrawn_at is None))
        for row in single_source_requirements(
            state.calendar, state.overview.rows, now.date(), self._gelezen, ends.get(document_id)
        ):
            if row.period is not None:
                dates.setdefault(
                    (row.concept, row.calendar_label or ""), (row.period.start, row.period.end)
                )
        # Kwartaalopening: de ontbrekende posten van een deels geldige EODHD-kwartaalbalans,
        # per kwartaaleinde, aan een kwartaalbericht van dat kwartaal.
        opening = {
            (c, q.label): (None, q.end)
            for c, q in self._opening_questions(inputs, now.date(), document)
            if (c, q.label) not in dates
        }
        dates.update(opening)
        by_label = {p.label: p for p in state.calendar}
        for concept, label in extra:
            found_period = by_label.get(label)
            if found_period is not None and concept in _CONCEPTS and concept in self._gelezen:
                start = None if is_stock(concept) else found_period.start
                dates.setdefault((concept, label), (start, found_period.end))
        # Een tekstbegrip vraagt geen periode: elk document wordt erom gevraagd, ook als een
        # ander document het al levert, want het nieuwste document telt (documentketen 4a).
        dates = {key: span for key, span in dates.items() if not is_text(key[0])}
        questions = tuple(
            FigureQuestion(
                concept,
                _question_definition(concept),
                _CONCEPTS[concept].sign,
                label,
                start,
                end,
                Q4_MARGE.days if (concept, label) in opening else 0,
            )
            for (concept, label), (start, end) in dates.items()
        )
        asked = tuple(pair for pair in dict.fromkeys(extra) if pair in dates)
        return FigureRequest(
            run_id,
            questions,
            pages,
            document.media_type != "application/pdf",
            company_name,
            extra=asked,
            texts=self._text_questions(document),
        )

    def _text_questions(self, document: Document) -> tuple[tuple[str, str], ...]:
        """De tekstbegrippen uit de leesbehoefte met hun definitie; `hoofdrisicos` alleen bij
        een jaarverslag."""
        return tuple(
            (c.key, c.definition)
            for c in CATALOG
            if c.unit == "tekst"
            and c.key in self._gelezen
            and (c.key not in ANNUAL_REPORT_ONLY or document.source_type == "jaarverslag")
        )

    def _opening_questions(
        self, inputs: _Inputs, day: date, document: Document
    ) -> tuple[tuple[str, ReportPeriod], ...]:
        """De ontbrekende openingsposten (`opening_gaps`) met het afgesloten kwartaal dat
        hooguit `Q4_MARGE` van de EODHD-balansdatum eindigt, het dichtstbijzijnde; alleen bij
        een kwartaalbericht dat bij dat kwartaal hoort. Alleen een zoekrun sluit een
        kwartaalbericht uit (`document_periods`): een eerder gelezen jaarstand, zoals de
        vergelijkende kolom van het boekjaareinde, doet dat niet. Leeg als de balans volledig
        of zonder geldige post is. Alleen lokaal."""
        if document.source_type != "kwartaalbericht":
            return ()
        gaps = opening_gaps(
            inputs.calendar,
            inputs.values,
            day,
            self._balance_keys(inputs.values),
            inputs.calculation.currency,
        )
        if gaps is None:
            return ()
        key, concepts = gaps
        quarters = sorted(
            (
                p
                for p in periods_until(inputs.calendar, day)
                if p.kind == "kwartaal" and p.end <= day and abs(p.end - key) <= Q4_MARGE
            ),
            key=lambda p: abs(p.end - key),
        )
        known = self.document_periods(document.security_id).get(document.id)
        if not quarters or (known and quarters[0].end not in {p.end for p in known}):
            return ()
        return tuple((c, quarters[0]) for c in concepts if c in self._gelezen)

    def record_figure_run(  # noqa: PLR0913, PLR0917 — de invoer blijft expliciet
        self,
        company_id: UUID,
        security_id: UUID,
        document_id: UUID,
        run_id: UUID,
        request: FigureRequest | None,
        reading: FigureReading,
        clock: Callable[[], datetime],
    ) -> FigureRun | None:
        """Leg de uitkomst van een run vast in de transactie van de aanroeper; None als
        intussen een nieuwere run startte of het document weg is: die run schrijft niets.

        Bij een reden (of zonder vraag), of als het document onder de lock geen jaarverslag
        of kwartaalbericht meer is, wordt de run `mislukt` en verandert geen waarneming. Bij
        een ingetrokken document wordt geen voorstel een waarneming; alleen de versieregel
        hieronder trekt in (lease-definitie).
        Anders toetst Evidence elk voorstel (`check_figure` en het waarnemingscontract) en
        houdt per begrip en periode hooguit één waarde. Een geaccepteerde waarde wordt een
        documentwaarneming met bewijs: een gelijke actieve automatische waarneming van
        dit document blijft staan met haar ID (zelfde waarde, valuta en periodedatums; de
        herlevering legt de nieuwe positie vast), een andere wordt ingetrokken met reden
        "vervangen" en vervangen; zo ook een waarneming
        met datums van vóór een kalendercorrectie. Een combinatie zonder geaccepteerde
        waarde blijft ongewijzigd, behalve een actieve automatische waarneming die alleen
        onder een oudere catalogusversie (of zonder versie) gelezen is: die wordt ingetrokken
        met reden "vervangen na nieuwe catalogusversie" (lease-definitie), tenzij haar begrip
        buiten de leesbehoefte valt en het document niet ingetrokken is; een keuze die haar
        kiest, blijft bewaard en is daarmee vervallen (`current_choices`). Een identiek
        opnieuw geleverde waarneming blijft staan en telt daarna als gelezen onder de versie
        van deze run (`redeliver_figure`). Het document blijft exclusief vergrendeld tot de
        commit, zodat runs na elkaar schrijven. De eindtijd komt van `clock` na de rondecontrole,
        onder haar lock (`_ran_at_text`).
        """
        document = self._store.lock_document(security_id, document_id, exclusive=True)
        running = None if document is None else self._store.open_figure_run(document_id, run_id)
        if document is None or running is None:
            return None
        # De rondecontrole: de run las een andere uitleesronde dan nu geldt (documentketen
        # 2b). De rij van de uitleesronde blijft vergrendeld tot de commit, zodat geen ronde
        # ertussen afrondt; daarom komt de eindtijd pas hierna.
        reread = running.text_run_id != self._store.lock_text_run(document_id)
        now = clock()
        # Start en provider blijven zoals bij de start vastgelegd.
        base = replace(
            running,
            status="mislukt",
            finished_at=now,
            cli_version=reading.cli_version,
            model=reading.model,
            items=reading.items,
        )
        reason = reading.reason
        if reread:
            reason = REREAD_REASON
        if reason is None and request is None:
            reason = "geen vraag aan het model"
        if reason is None and document.source_type not in FIGURE_SOURCE_TYPES:
            reason = _NO_FIGURE_SOURCE
        if reason is not None or request is None:
            reason = (reason or "onbekende fout")[:FIGURE_REASON_MAX_LENGTH]
            return self._store.finish_figure_run(replace(base, reason=reason))
        accepted, rejections = self._figure_values(company_id, document, request, reading, now)
        if document.withdrawn_at is not None:
            # Een ingetrokken rapport levert geen nieuwe actieve waarde (lease-definitie).
            accepted = []
        else:
            # Broncontrole-opdracht: een extra gevraagde combinatie zonder waarde en zonder
            # afwijzing wordt een afwijzing met reden, zodat Documenten de uitkomst toont.
            done = {(o.concept, o.period_label) for o in accepted}
            done |= {(r.concept, r.period) for r in rejections}
            rejections += [
                FigureRejection(concept, label, None, _NOT_FOUND)
                for concept, label in request.extra
                if (concept, label) not in done
            ]
        active = {
            _figure_key(o): o
            for o in self._store.manual_observations(company_id)
            if o.document_id == document_id and o.figure is not None and o.withdrawn_at is None
        }
        for observation in accepted:
            old = active.get(_figure_key(observation))
            if old is not None and _same_figure(old, observation):
                cells = () if observation.figure is None else observation.figure.cells
                line = "" if observation.figure is None else observation.figure.line
                self._store.redeliver_figure(
                    old.id,
                    run_id,
                    observation.position,
                    cells,
                    _redelivered(old, observation),
                    line,
                )
                continue
            if old is not None:
                self._store.withdraw_observation(old.id, "vervangen")
            self._store.add_observation(observation)
        delivered = {_figure_key(o) for o in accepted}
        outdated = self._store.outdated_figures(document_id, run_id)
        for key, old in active.items():
            # Een niet-gedeclareerd begrip is niet gevraagd: zijn waarde blijft staan, behalve
            # bij een ingetrokken document.
            gevraagd = old.concept in self._gelezen or document.withdrawn_at is not None
            if key not in delivered and old.id in outdated and gevraagd:
                self._store.withdraw_observation(old.id, "vervangen na nieuwe catalogusversie")
        return self._store.finish_figure_run(
            replace(
                base,
                status="gereed",
                accepted=len(accepted),
                rejected=len(rejections),
                rejections=tuple(rejections),
            )
        )

    def _figure_values(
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
        calendar = {p.label: p for p in self._reading_calendar(document.security_id, now.date())}
        # Een begrip buiten de leesbehoefte krijgt geen waarde en geen afwijzing: het is
        # nooit gevraagd, ook niet als het model het toch levert. Een mislukt deel heeft geen
        # begrip (`merge_readings`) en blijft zichtbaar.
        rejections = [r for r in reading.rejections if not r.concept or r.concept in self._gelezen]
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
            if proposal.concept not in self._gelezen:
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
            concept = _CONCEPTS[proposal.concept]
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
                value = _check_observation(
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
            if quote.concept not in self._gelezen:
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
        period = self._report_period(company_id, document, calendar, numbers, lambda: request.pages)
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

    def _reading_calendar(self, security_id: UUID, day: date) -> tuple[FiscalPeriod, ...]:
        """De boekjaren plus elk kwartaal tot `day`: een gevraagd kwartaal (kwartaalopening)
        staat niet in de kalender van boekjaren."""
        years = self.fiscal_years(security_id)
        labels = {p.label for p in years}
        quarters = tuple(
            FiscalPeriod(p.kind, p.label, p.start, p.end, "document")
            for p in periods_until(years, day)
            if p.kind == "kwartaal" and p.label not in labels
        )
        return (*years, *quarters)

    def _report_period(
        self,
        company_id: UUID,
        document: Document,
        calendar: tuple[FiscalPeriod, ...],
        numbers: Sequence[ManualObservation],
        pages: Callable[[], Sequence[str]],
    ) -> FiscalPeriod | None:
        """De verslagperiode van een jaarverslag (boekjaar) of kwartaalbericht (kwartaal): de
        laatste periode van die soort waarvoor een zoekrun het document vond of waarvan het een
        cijfer draagt (actief, of uit deze run); anders de laatste periode van die soort die
        eindigt binnen `EODHD_KEY_DAYS` van een datum in de tekst van het document zelf, op of
        vóór de dag dat het werd toegevoegd. None zonder zo'n periode: de toevoegdatum zegt
        niet over welke periode een document gaat."""
        kind = "boekjaar" if document.source_type == "jaarverslag" else "kwartaal"
        periods = [p for p in calendar if p.kind == kind]
        searched = self.document_periods(document.security_id).get(document.id, ())
        carried = [
            o
            for o in self._store.manual_observations(company_id)
            if o.document_id == document.id and o.withdrawn_at is None
        ]
        ends = {p.end for p in searched if p.kind == kind} | {
            o.period_end for o in (*carried, *numbers) if not is_text(o.concept)
        }
        known = [p for p in periods if p.end in ends]
        if not known:
            added = document.added_at.date()
            printed = {d for page in pages() for d in column_dates(page) if d <= added}
            known = [
                p for p in periods if any(abs((p.end - d).days) <= EODHD_KEY_DAYS for d in printed)
            ]
        return max(known, key=lambda p: p.end, default=None)

    # --- Rapporten zoeken (rapporten-zoeken) ------------------------------------------------

    def start_report_search(  # noqa: PLR0913, PLR0917 — bestaande zoekrun met optionele peildatum
        self,
        security_id: UUID,
        company_id: UUID,
        listings: SourceListings,
        provider: FigureProvider,
        now: datetime,
        reference_date: date | None = None,
        *,
        alleen_actualiteit: bool = False,
    ) -> ReportSearch:
        """Een nieuwe zoekrun; een lopende zoekrun van dit effect is daarmee ingehaald en
        schrijft niets meer. De perioden volgen `report_periods` (alleen lokaal lezen). Zonder
        open periode eindigt de zoekrun direct `gereed` met "niets te zoeken". Met peildatum en
        `alleen_actualiteit` alleen de perioden die de actualiteit mist, plus `search_labels`;
        niet de perioden van open vereiste combinaties."""
        self._store.lock_report_searches(security_id)
        state = self._state(self._read(company_id, listings, now), now)
        open_labels: set[str] = set()
        if reference_date is None or not alleen_actualiteit:
            open_labels = {
                row.calendar_label
                for row in open_requirements(
                    state.calendar, state.overview.rows, now.date(), self._gelezen
                )
                if row.calendar_label is not None
            }
        available: tuple[FiscalPeriod | ReportPeriod, ...] = (
            periods_until(state.calendar, reference_date) if reference_date else state.calendar
        )
        searches = self._store.report_searches(security_id)
        documents = self.documents(security_id)
        if reference_date is None or not alleen_actualiteit:
            available, gaps = with_open_periods(available, searches, documents)
            open_labels.update(gaps)
        if reference_date is not None:
            covered = coverage(searches, documents)
            open_labels.update(search_labels(state.calendar, covered, reference_date))
            if alleen_actualiteit:
                current = periods_until(state.calendar, reference_date)
                legacy = periods_until(state.calendar, reference_date, legacy=True)
                open_labels.update(actualiteit(current, covered, reference_date, legacy).missing)
        periods = report_periods(
            available, open_labels, self._store.report_search_periods(security_id)
        )
        search = ReportSearch(uuid4(), security_id, "bezig", now, provider, periods)
        if not periods:
            search = replace(search, status="gereed", finished_at=now, reason="niets te zoeken")
        return self._store.start_report_search(search)

    def report_search(self, security_id: UUID) -> ReportSearch | None:
        """De laatst gestarte zoekrun van dit effect, als die er is."""
        return self._store.latest_report_search(security_id)

    def report_search_running(self, security_id: UUID) -> bool:
        """Of een zoekrun van dit effect nog `bezig` is; neemt het startslot van de zoekruns
        tot de commit, zodat een start in dezelfde transactie niets mist. Niet alleen de
        laatst gestarte: een start die vóór het slot zijn tijd nam, kan later committen."""
        self._store.lock_report_searches(security_id)
        return any(s.status == "bezig" for s in self._store.report_searches(security_id))

    def running_report_search(
        self, security_id: UUID, run_id: UUID
    ) -> tuple[ReportSearch, dict[str, UUID], tuple[str, ...]] | None:
        """De zoekrun als die nog de laatste is en `bezig`, vergrendeld tot de commit, met de
        URL's (gevraagd en na omleiding) van de documenten van dit effect en de adressen die de
        zoekrun daarvóór oversloeg (`skipped_urls`); anders None."""
        running = self._store.open_report_search(security_id, run_id)
        if running is None:
            return None
        urls = {
            url: document.id
            for document in self._store.documents(security_id)
            for origin in document.origins
            for url in (origin.requested_url, origin.final_url)
        }
        return running, urls, skipped_urls(self._store.report_searches(security_id), run_id)

    def record_report_candidates(
        self, security_id: UUID, run_id: UUID, waiting: tuple[ReportCandidateResult, ...]
    ) -> ReportSearch | None:
        """Leg alle kandidaten van een bron na haar beurt vast, elk met `wacht`, achter die
        van een vorige bron; None als de zoekrun is ingehaald."""
        running = self._store.open_report_search(security_id, run_id)
        if running is None:
            return None
        return self._store.update_report_search(
            replace(running, candidates=running.candidates + waiting)
        )

    def record_report_candidate(
        self, security_id: UUID, run_id: UUID, result: ReportCandidateResult
    ) -> ReportSearch | None:
        """Leg de uitkomst van één kandidaat vast, op de plaats van de eerste die nog wacht
        (anders achteraan); None als de zoekrun is ingehaald."""
        running = self._store.open_report_search(security_id, run_id)
        if running is None:
            return None
        candidates = list(running.candidates)
        waiting = next((i for i, c in enumerate(candidates) if c.outcome == "wacht"), None)
        if waiting is None:
            candidates.append(result)
        else:
            candidates[waiting] = result
        return self._store.update_report_search(replace(running, candidates=tuple(candidates)))

    def finish_report_search(  # noqa: PLR0913, PLR0917 — de uitkomstvelden blijven expliciet
        self,
        security_id: UUID,
        run_id: UUID,
        cli_version: str | None,
        model: str | None,
        reason: str | None,
        now: datetime,
        *,
        failed: bool | None = None,
    ) -> ReportSearch | None:
        """Rond de zoekrun af: `mislukt` met reden, anders `gereed`; met `failed` onwaar
        `gereed` met de reden van een bron die faalde. Een kandidaat die nog wacht, wordt
        overgeslagen met de reden van de mislukking. None als hij is ingehaald; die schrijft
        niets."""
        running = self._store.open_report_search(security_id, run_id)
        if running is None:
            return None
        unprocessed = (reason or "niet verwerkt")[:REPORT_SEARCH_REASON_MAX_LENGTH]
        return self._store.update_report_search(
            replace(
                running,
                candidates=tuple(
                    replace(c, outcome="overgeslagen", reason=unprocessed)
                    if c.outcome == "wacht"
                    else c
                    for c in running.candidates
                ),
                status="mislukt" if (reason is not None and failed is not False) else "gereed",
                finished_at=now,
                reason=None if reason is None else reason[:REPORT_SEARCH_REASON_MAX_LENGTH],
                cli_version=cli_version,
                model=model,
            )
        )

    def passage(self, security_id: UUID, document_id: UUID, position: int) -> DocumentPassage:
        """Eén pagina of passage; een document van een ander aandeel geeft niet-gevonden."""
        self.extraction_source(security_id, document_id)
        passage = self._store.passage(security_id, document_id, position)
        if passage is None:
            raise PassageNotFoundError
        return passage

    def cite(self, security_id: UUID, document_id: UUID, position: int, now: datetime) -> Citation:
        """Leg een pagina of passage van een document van dit aandeel onveranderlijk vast, in de
        transactie van de aanroeper: tekst, vindplaats en extractierevisie komen uit één
        opdracht. Het document blijft gedeeld vergrendeld tot de commit, net als bij een
        waarneming, zodat een gelijktijdige verwijdering het citaat ziet en intrekt; is het
        document eerst gewist, dan geeft dit niet-gevonden. Een ingetrokken document of een
        extractie die niet `gereed` is, geeft InvalidCitationError."""
        document = self._store.lock_document(security_id, document_id, exclusive=False)
        if document is None:
            raise DocumentNotFoundError
        if document.withdrawn_at is not None:
            raise InvalidCitationError(f"Document {document.filename} is ingetrokken")
        if document.extraction is None or not document.extraction.has_text:
            raise InvalidCitationError(f"Document {document.filename} is niet uitgelezen")
        citation = self._store.add_citation(uuid4(), document_id, position, now)
        if citation is None:
            raise PassageNotFoundError
        return citation

    def citations(self, citation_ids: tuple[UUID, ...]) -> dict[UUID, Citation]:
        """De vastgelegde citaten per ID; alleen lezen."""
        return {c.id: c for c in self._store.citations(citation_ids)}

    def cite_quietly(
        self, security_id: UUID, document_id: UUID, position: int, now: datetime
    ) -> UUID | None:
        """Het citaat van een nieuwe notitiebron (documentketen 2b), in de transactie van de
        aanroeper; None als er (nog) geen tekst op die plek staat: een ontbrekend citaat is
        een melding, geen weigering. Een document van een ander aandeel geeft niet-gevonden."""
        if self._store.lock_document(security_id, document_id, exclusive=False) is None:
            raise DocumentNotFoundError
        return self._cite_quietly(document_id, position, now)

    def _cite_quietly(self, document_id: UUID, position: int, now: datetime) -> UUID | None:
        """Leg de tekst op deze plek vast als citaat; None als de pagina of passage zelf geen
        tekst heeft (zoals `find_quote`: een lege tekst wordt nergens gevonden), dan is het een
        melding "citaat ontbreekt". De aanroeper houdt de documentlock."""
        here = self._store.passage_texts({(document_id, position)}).get((document_id, position))
        if here is None or not squash(here):
            return None
        citation = self._store.add_citation(uuid4(), document_id, position, now)
        return None if citation is None else citation.id

    def locate(self, quotes: Iterable[Quote]) -> dict[Quote, int | None]:
        """Per bewaarde tekst waar zij nu staat (`find_quote`), of None ("citaat ontbreekt").
        Eén query voor de bewaarde posities; alleen bij een tekst die daar niet meer staat,
        leest Evidence alle passages van dat document, één keer. Alleen lezen."""
        wanted = set(quotes)
        here = self._store.passage_texts({(d, p) for d, p, _ in wanted})
        documents: dict[UUID, tuple[str, ...]] = {}

        def texts(document_id: UUID) -> tuple[str, ...]:
            if document_id not in documents:
                documents[document_id] = self._store.passages(document_id)
            return documents[document_id]

        return {
            (d, p, q): find_quote(q, p, here.get((d, p)), partial(texts, d)) for d, p, q in wanted
        }

    def observation_locations(
        self, observations: Iterable[ManualObservation]
    ) -> dict[UUID, int | None]:
        """Per waarneming de positie die haar link opent (documentketen 2b): waar haar bewaarde
        tekst nu staat, of None ("citaat ontbreekt"). Alleen een waarneming van vóór 2b zonder
        tekst houdt bij een PDF haar pagina. Alleen lezen."""
        unique = {o.id: o for o in observations}
        found = self.locate(
            (o.document_id, o.position, o.quote) for o in unique.values() if o.quote is not None
        )
        return {
            o.id: (o.position if o.media_type == "application/pdf" and o.before_2b else None)
            if o.quote is None
            else found[o.document_id, o.position, o.quote]
            for o in unique.values()
        }

    def source_locations(self, snapshot: Snapshot) -> dict[Quote, int | None]:
        """De vindplaats van elke documentbron met tekst in dit snapshot (`locate`); een bron
        zonder tekst heeft er geen, ook bij een PDF. Alleen lezen."""
        return self.locate(
            (s.document_id, s.position, s.quote)
            for v in snapshot.values
            for s in v.sources
            if s.document_id is not None and s.position is not None and s.quote is not None
        )

    def search_passages(
        self,
        security_id: UUID,
        raw_term: str,
        listings: SourceListings | None = None,
    ) -> PassageSearch:
        """Zoek in de uitgelezen tekst van de documenten van dit aandeel (F2.8 zoeken); een
        ingetrokken document telt mee. Alleen lokaal en alleen lezen."""
        document_ids = (
            None
            if listings is None
            else tuple(d.id for d in self.scoped_documents(security_id, listings))
        )
        return self._store.search_passages(
            security_id, passage_term(raw_term), PASSAGE_HIT_LIMIT, document_ids
        )

    def import_pogingen(
        self, listing_ids: tuple[UUID, ...], *, eodhd_listing_id: UUID | None = None
    ) -> tuple[ImportPoging, ...]:
        """Laatste poging per uitkomst, dataset en ESEF-rapportage.

        Ook een jaarverslag buiten het actuele importbereik telt voor vergelijking met het
        snapshot.
        """
        attempts = self._store.import_pogingen(listing_ids) if listing_ids else ()
        esef_listings = {attempt.listing_id for attempt in attempts if attempt.dataset == "esef"}
        if not esef_listings:
            return attempts
        eodhd_end = self._eodhd_year_end(eodhd_listing_id)
        year_ends = {
            listing_id: eodhd_end
            or self._esef_year_end(
                _successful_reports(self._store.report_imports(listing_id, "esef")).values()
            )
            for listing_id in esef_listings
        }
        selected: list[ImportPoging] = []
        for attempt in attempts:
            year_end = year_ends.get(attempt.listing_id) if attempt.dataset == "esef" else None
            if year_end is None:
                selected.append(attempt)
            elif attempt.period_to is not None:
                year = _report_year(attempt.period_to, year_end)
                if year is not None:
                    selected.append(replace(attempt, boekjaareinde=year))
        return tuple(selected)

    def latest_snapshot_time(self, company_id: UUID) -> datetime | None:
        return self._store.latest_snapshot_time(company_id)

    def document_has_active_observations(self, document_id: UUID) -> bool:
        """Actieve cijfers uit een document, ook als een herlezing faalde."""
        return self._store.document_has_active_observations(document_id)

    def latest_figure_time(self, security_id: UUID) -> datetime | None:
        """Laatste gereedmelding die documentcijfers opleverde."""
        return self._store.latest_figure_time(security_id)

    def market_values(
        self, company_id: UUID, listings: SourceListings, day: date
    ) -> tuple[tuple[SnapshotValue, ...], tuple[Concept, ...], dict[str, str]]:
        currency = self._market_currency(listings, day)
        values, missing = self._market_values(company_id, currency, day)
        keys = {item.concept for item in missing}
        warnings = market_warnings(values, currency, day)
        if listings.eodhd is not None:
            record = self._store.last_import(listings.eodhd, "eod", successful=True)
            prices = self._import_facts(record).prices
            if prices:
                splits = self._import_facts(self._split_import(listings.eodhd)).capital_actions
                if warning := _missing_split_warning(prices, splits, day):
                    warnings["slotkoers"] = warning
        return (
            values,
            tuple(concept for concept in MARKET_CONCEPTS if concept.key in keys),
            warnings,
        )

    def status(
        self,
        listing_id: UUID,
        dataset: CompanyDataset,
        now: datetime,
        *,
        provider_code: str | None = None,
    ) -> DatasetStatus:
        success = self._store.last_import(
            listing_id, dataset, successful=True, provider_code=provider_code
        )
        latest = self._store.last_import(
            listing_id, dataset, successful=False, provider_code=provider_code
        )
        failure = latest if latest is not None and latest.outcome == "failed" else None
        if success is None:
            return DatasetStatus(listing_id, dataset, "missing", None, None, failure)
        until = success.fetched_at + MAX_AGE[dataset]
        freshness: Freshness = "current" if now < until else "stale"
        start, end = (
            (None, None)
            if success.delivery_id is None or dataset == "sec"
            else self._store.observed_range(
                success.delivery_id, dataset, success.normalization_version or NORMALIZATION_VERSION
            )
        )
        return DatasetStatus(listing_id, dataset, freshness, until, success, failure, start, end)

    def statuses(self, listing_ids: Iterable[UUID], now: datetime) -> list[DatasetStatus]:
        return [
            self.status(listing_id, dataset, now)
            for listing_id in listing_ids
            for dataset in DATASETS
        ]

    def dataset(self, listing_id: UUID, dataset: Dataset, now: datetime) -> DatasetContent:
        status = self.status(listing_id, dataset, now)
        return DatasetContent(status, self._import_facts(status.last_success))

    def _import_facts(self, record: ImportRecord | None) -> NormalizedFacts:
        if record is None or record.delivery_id is None:
            return NormalizedFacts()
        version = record.normalization_version or NORMALIZATION_VERSION
        return self._store.facts(record.delivery_id, version)

    def _split_import(self, listing_id: UUID | None) -> ImportRecord | None:
        return (
            None
            if listing_id is None
            else self._store.last_import(listing_id, "splits", successful=True)
        )

    def market_summary(self, listing_id: UUID, now: datetime) -> MarketSummary:
        """Koers en dividend van één notering voor het overzicht; alleen lokale gegevens."""
        prices = self.dataset(listing_id, "eod", now)
        dividends = self.dataset(listing_id, "div", now)
        actions = dividends.facts.capital_actions
        splits = self._import_facts(self._split_import(listing_id)).capital_actions
        summary = price_summary(prices.status, prices.facts.prices, splits)
        last_day = None if summary.last is None else summary.last.trade_date
        today = now.astimezone(LOKALE_ZONE).date()
        return MarketSummary(
            summary,
            DividendSummary(
                dividends.status,
                dividend_years(actions, today, splits, last_day),
                latest_dividend(actions),
            ),
        )

    def plan_import(
        self, target: ImportTarget, dataset: EodhdDataset, *, force: bool, now: datetime
    ) -> ProviderRequest | None:
        """Het request voor deze import; None als de dataset actueel is en `force` ontbreekt."""
        if (
            not force
            and dataset != "wisselkoers"
            and self.status(target.listing_id, dataset, now).freshness == "current"
        ):
            return None
        return provider_request(dataset, target.code, now.date())

    def record_import(
        self, target: ImportTarget, request: ProviderRequest, response: ProviderResponse
    ) -> ImportRecord:
        """Bewaar de levering en publiceer haar als nieuwe actuele dataset als ze geldig is.

        Alles in de transactie van de aanroeper: feiten en import slagen samen of niet.
        Een gelijke inhoud maakt geen nieuwe levering of feiten; een ongeldige of
        mislukte levering laat de actuele dataset staan.
        """
        dataset = request.dataset
        provider = "sec" if dataset == "sec" else PROVIDER
        delivery_id: UUID | None = None
        content_hash: str | None = None
        outcome: ImportOutcome = "failed"
        error = response.error
        fact_count = 0
        version: int | None = None
        if response.body is None:
            error = error or "geen antwoord van de leverancier"
        else:
            content_hash = hashlib.sha256(response.body).hexdigest()
            delivery_id = self._store.find_delivery(
                target.listing_id, dataset, content_hash, provider=provider
            )
            if delivery_id is None:
                delivery_id = uuid4()
                self._store.add_delivery(
                    delivery_id,
                    target,
                    dataset,
                    provider=provider,
                    content_hash=content_hash,
                    payload_json=_payload_json(response.body),
                    fetched_at=response.fetched_at,
                )
            if response.http_status != _HTTP_OK:
                error = error or f"HTTP {response.http_status}"
            else:
                outcome, error, fact_count = self._publish(target, dataset, delivery_id)
                version = SEC_NORMALIZATION_VERSION if dataset == "sec" else NORMALIZATION_VERSION
        record = ImportRecord(
            id=uuid4(),
            provider=provider,
            listing_id=target.listing_id,
            provider_code=target.code,
            dataset=dataset,
            endpoint=request.endpoint,
            endpoint_version=request.endpoint_version,
            parameters=dict(request.parameters),
            period_from=request.period_from,
            period_to=request.period_to,
            fetched_at=response.fetched_at,
            http_status=response.http_status,
            request_count=response.request_count,
            outcome=outcome,
            error=error if outcome == "failed" else None,
            delivery_id=delivery_id,
            content_hash=content_hash,
            fact_count=fact_count,
            normalization_version=version if outcome != "failed" else None,
        )
        self._store.add_import(record)
        return record

    def renormalize(self, target: ImportTarget, dataset: EodhdDataset) -> ImportRecord | None:
        """Normaliseer de actuele levering opnieuw als ze onder een oudere
        `NORMALIZATION_VERSION` gepubliceerd is, uit de opgeslagen payload en zonder
        leveranciersrequest: een importregel met dezelfde levering en ophaaltijd en
        `request_count` 0. Een ongeldige levering laat de actuele dataset staan. None als de
        dataset al onder de huidige versie staat. In de transactie van de aanroeper."""
        success = self._store.last_import(target.listing_id, dataset, successful=True)
        if (
            success is None
            or success.delivery_id is None
            or success.normalization_version is None
            or success.normalization_version >= NORMALIZATION_VERSION
        ):
            return None
        outcome, error, fact_count = self._publish(target, dataset, success.delivery_id)
        record = replace(
            success,
            id=uuid4(),
            request_count=0,
            outcome=outcome,
            error=error,
            fact_count=fact_count,
            normalization_version=NORMALIZATION_VERSION if outcome != "failed" else None,
        )
        self._store.add_import(record)
        return record

    def _publish(
        self, target: ImportTarget, dataset: StoredDataset, delivery_id: UUID
    ) -> tuple[ImportOutcome, str | None, int]:
        """Normaliseer uit de opgeslagen payload; feiten alleen voor een nieuwe levering."""
        payload = self._store.delivery_payload(delivery_id)
        try:
            if dataset == "sec":
                # De aanvulling hangt af van de actuele jaarsleutels en EODHD-waarden.
                # Bewaar de ruwe 10-K-feiten en normaliseer die bij het lokale lezen.
                filings = sec_filings(payload)
                current = self._store.last_import(target.listing_id, dataset, successful=True)
                outcome: ImportOutcome = (
                    "unchanged" if current and current.delivery_id == delivery_id else "published"
                )
                return outcome, None, sum(map(len, filings.values()))
            facts = normalize(dataset, payload, target.currency, target.quote_unit)
        except InvalidDeliveryError as invalid:
            return "failed", f"ongeldige levering: {invalid}", 0
        if dataset == "fundamentals":
            self._store.lock_delivery_publication(delivery_id)
        if not self._store.delivery_published(delivery_id, NORMALIZATION_VERSION):
            self._store.add_facts(delivery_id, target.listing_id, NORMALIZATION_VERSION, facts)
        current = self._store.last_import(target.listing_id, dataset, successful=True)
        if current is not None and current.delivery_id == delivery_id:
            return "unchanged", None, facts.count
        return "published", None, facts.count

    # --- Gedeponeerde rapportages ---------------------------------------------------------

    def report_year_end(self, listings: SourceListings) -> date | None:
        """Het nieuwste jaareinde uit de fundamentals of uit eerder gelezen ESEF-jaarstromen."""
        end = self._eodhd_year_end(listings.eodhd)
        if end is not None or listings.esef is None:
            return end
        records = self._store.report_imports(listings.esef, "esef")
        return self._esef_year_end(_successful_reports(records).values())

    def _eodhd_year_end(self, listing_id: UUID | None) -> date | None:
        return max(
            self._eodhd_years(self._fundamentals_import(SourceListings(None, listing_id))),
            default=None,
        )

    def _esef_year_end(self, imports: Iterable[ReportImport]) -> date | None:
        reports = tuple(imports)
        years = derive_fiscal_years(
            self._report_financials(reports),
            {r.report.source_id: r.report.period_end for r in reports},
        )
        return years[-1].end if years else None

    def report_current(
        self,
        listing_id: UUID,
        dataset: ReportDataset,
        source_id: str,
        now: datetime,
        *,
        within_selection: bool = False,
    ) -> bool:
        """De laatste geslaagde import is recent en gebruikt de huidige normalisatie.

        Bij een bekend jaareinde telt ook het importbereik, zodat een jaarverslag dat buiten
        het oude bereik viel weer in de selectie kan komen.
        """
        records = self._store.report_imports(listing_id, dataset)
        last = _last_success(records, source_id)
        return (
            last is not None
            and (last.normalization_version or 0) >= REPORT_NORMALIZATION_VERSION
            and now < last.fetched_at + REPORT_MAX_AGE
            and (
                not within_selection
                or records[-1].period_from <= last.report.period_end <= records[-1].period_to
            )
        )

    def record_report(  # noqa: PLR0913 — de herkomstvelden blijven expliciet
        self,
        target: ImportTarget,
        reference: ReportReference,
        *,
        provider: str,
        dataset: ReportDataset,
        selection: tuple[date, date],
        delivery: ReportDelivery | None,
        error: str | None,
        now: datetime,
        request_count: int = 0,
        normalizer: ReportNormalizer | None = None,
    ) -> ReportImport:
        """Bewaar de levering van één rapportage en publiceer haar als ze geldig is.

        Alles in de transactie van de aanroeper: levering, waarnemingen en importregel slagen
        samen of niet. Een gelijke inhoud maakt geen nieuwe levering of waarnemingen. Zonder
        levering, met `error`, of met een levering van een andere onderneming is de import
        mislukt; de vorige levering van deze rapportage blijft dan actueel. `selection` is
        het bereik (oudste en nieuwste periode-einde) van de selectie van deze import.
        """
        delivery_id: UUID | None = None
        content_hash: str | None = None
        outcome: ImportOutcome = "failed"
        fact_count = 0
        if delivery is not None:
            payload = _payload_json(delivery.payload.encode())
            content_hash = hashlib.sha256(delivery.payload.encode()).hexdigest()
            # Een levering hoort bij één rapportage: een gelijke inhoud van een andere
            # rapportage is een eigen levering met eigen waarnemingen.
            delivery_id = self._store.find_delivery(
                target.listing_id,
                dataset,
                content_hash,
                provider=provider,
                report_id=reference.source_id,
            )
            if delivery_id is None:
                delivery_id = uuid4()
                self._store.add_delivery(
                    delivery_id,
                    target,
                    dataset,
                    provider=provider,
                    content_hash=content_hash,
                    payload_json=payload,
                    fetched_at=delivery.fetched_at,
                    report_id=reference.source_id,
                )
            if error is None and delivery.entities != (target.code,):
                found = ", ".join(delivery.entities) or "geen"
                error = f"andere onderneming in de rapportage: {found}, verwacht {target.code}"
            if error is None:
                outcome, error, fact_count = self._publish_report(
                    target, reference, dataset, delivery_id, normalizer
                )
        record = ReportImport(
            id=uuid4(),
            provider=provider,
            dataset=dataset,
            listing_id=target.listing_id,
            provider_code=target.code,
            report=reference,
            period_from=selection[0],
            period_to=selection[1],
            fetched_at=now if delivery is None else delivery.fetched_at,
            request_count=request_count if delivery is None else delivery.request_count,
            outcome=outcome,
            error=(error or "geen levering") if outcome == "failed" else None,
            delivery_id=delivery_id,
            content_hash=content_hash,
            download_hash=None if delivery is None else delivery.download_hash,
            fact_count=fact_count,
            normalization_version=REPORT_NORMALIZATION_VERSION if outcome != "failed" else None,
        )
        self._store.add_report_import(record)
        return record

    def _publish_report(
        self,
        target: ImportTarget,
        reference: ReportReference,
        dataset: ReportDataset,
        delivery_id: UUID,
        normalizer: ReportNormalizer | None,
    ) -> tuple[ImportOutcome, str | None, int]:
        """Normaliseer uit de opgeslagen payload; waarnemingen alleen voor een nieuwe levering."""
        payload = self._store.delivery_payload(delivery_id)
        try:
            if normalizer is None:
                facts = normalize(dataset, payload, target.currency)
            else:
                facts = normalizer(payload)
        except InvalidDeliveryError as invalid:
            return "failed", f"ongeldige levering: {invalid}", 0
        facts = NormalizedFacts(
            financials=tuple(_in_report(f, reference.source_id) for f in facts.financials)
        )
        # Import en snapshot publiceren dezelfde levering één keer, na elkaar.
        self._store.lock_delivery_publication(delivery_id)
        if not self._store.delivery_published(delivery_id, REPORT_NORMALIZATION_VERSION):
            self._store.add_facts(
                delivery_id, target.listing_id, REPORT_NORMALIZATION_VERSION, facts
            )
        records = self._store.report_imports(target.listing_id, dataset)
        current = _last_success(records, reference.source_id)
        if current is not None and current.delivery_id == delivery_id:
            return "unchanged", None, facts.count
        return "published", None, facts.count

    def report_attempts(self, listing_id: UUID) -> tuple[ReportImport, ...]:
        """Laatste poging per rapportage; naast, niet in plaats van de geldige selectie."""
        records = self._store.report_imports(listing_id, "esef")
        return tuple({r.report.source_id: r for r in records}.values())

    def reports(
        self, listing_id: UUID, dataset: ReportDataset, *, eodhd_listing_id: UUID | None = None
    ) -> ReportsContent:
        """De actuele selectie binnen het laatste importbereik, met de bewaarde waarnemingen."""
        return self._reports(listing_id, dataset, self._eodhd_year_end(eodhd_listing_id))

    def _reports(
        self, listing_id: UUID, dataset: ReportDataset, eodhd_year_end: date | None
    ) -> ReportsContent:
        records = self._store.report_imports(listing_id, dataset)
        if not records:
            return ReportsContent((), ())
        latest = records[-1]
        current = _successful_reports(records)
        year_end = eodhd_year_end or self._esef_year_end(current.values())
        chosen = _latest_reports(
            (
                r.report
                for r in current.values()
                if latest.period_from <= r.report.period_end <= latest.period_to
            ),
            year_end,
        )
        if year_end is not None:
            chosen = chosen[-_REPORT_YEARS:]
        imports = tuple(current[report.source_id] for report in chosen)
        return ReportsContent(imports, self._report_financials(imports))

    def _renormalize_reports(self, listing_id: UUID, dataset: ReportDataset) -> None:
        """Normaliseer de actuele levering van elke rapportage onder een oudere
        `REPORT_NORMALIZATION_VERSION` opnieuw uit de opgeslagen payload, zonder request:
        een importregel met dezelfde levering, ophaaltijd en hetzelfde bereik, zodat de
        selectie niet verschuift. Een ongeldige levering blijft staan. In de transactie van
        de aanroeper."""
        records = self._store.report_imports(listing_id, dataset)
        for record in _successful_reports(records).values():
            if (
                record.delivery_id is None
                or (record.normalization_version or 0) >= REPORT_NORMALIZATION_VERSION
            ):
                continue
            # Een gelijktijdig snapshot kan de levering intussen hebben gepubliceerd.
            self._store.lock_delivery_publication(record.delivery_id)
            if self._store.delivery_published(record.delivery_id, REPORT_NORMALIZATION_VERSION):
                continue
            target = ImportTarget(listing_id, record.provider_code, "")
            outcome, _, fact_count = self._publish_report(
                target, record.report, dataset, record.delivery_id, None
            )
            if outcome == "failed":
                continue
            self._store.add_report_import(
                replace(
                    record,
                    id=uuid4(),
                    request_count=0,
                    outcome=outcome,
                    fact_count=fact_count,
                    normalization_version=REPORT_NORMALIZATION_VERSION,
                )
            )

    def _report_financials(
        self, imports: Iterable[ReportImport]
    ) -> tuple[FinancialObservation, ...]:
        financials: list[FinancialObservation] = []
        seen: set[UUID] = set()
        for record in imports:
            if record.delivery_id is None or record.delivery_id in seen:
                continue
            seen.add(record.delivery_id)
            version = record.normalization_version or REPORT_NORMALIZATION_VERSION
            financials.extend(self._store.facts(record.delivery_id, version).financials)
        return tuple(financials)


def _successful_reports(records: Iterable[ReportImport]) -> dict[str, ReportImport]:
    return {record.report.source_id: record for record in records if record.outcome != "failed"}


def _last_success(records: Iterable[ReportImport], source_id: str) -> ReportImport | None:
    """De laatste geslaagde import van deze rapportage: haar actuele levering."""
    last: ReportImport | None = None
    for record in records:
        if record.report.source_id == source_id and record.outcome != "failed":
            last = record
    return last


def _document_key(source: SnapshotSource) -> UUID | None:
    """Het document van een documentbron, of de waarneming die ernaar verwijst: een gekozen
    documentcijfer bewaart alleen het waarnemings-ID als oorsprong (spec 34)."""
    if source.document_id is not None:
        return source.document_id
    try:
        return UUID(source.origin)
    except ValueError:
        return None
