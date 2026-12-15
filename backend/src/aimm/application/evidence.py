"""Laad dossiergegevens, normaliseer ze en publiceer in de transactie van de use-case."""

import hashlib
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping
from dataclasses import replace
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from functools import partial
from uuid import UUID, uuid4

from aimm.evidence.api import DeliveryPayloads, DocumentFiles, EvidenceStore
from aimm.evidence.contracts import (
    DATASETS,
    EXTRACTION_REASON_MAX_LENGTH,
    FIGURE_REASON_MAX_LENGTH,
    FIGURE_SOURCE_TYPES,
    FX_DATASET,
    MAX_AGE,
    NORMALIZATION_VERSION,
    PASSAGE_HIT_LIMIT,
    PRIMARY_LISTING_OF,
    PROVIDER,
    REPORT_MAX_AGE,
    REPORT_NORMALIZATION_VERSION,
    REPORT_SEARCH_REASON_MAX_LENGTH,
    SEC_NORMALIZATION_VERSION,
    AiTurn,
    CalculationCurrency,
    Citation,
    CloseRange,
    CloseRangeSplitError,
    CompanyDataset,
    Concept,
    ConfirmationOverview,
    ConfirmationState,
    Dataset,
    DatasetContent,
    DatasetStatus,
    DeliveryExtract,
    DividendSummary,
    Document,
    DocumentActualiteit,
    DocumentAdded,
    DocumentDownload,
    DocumentExtraction,
    DocumentNotFoundError,
    DocumentOrigin,
    DocumentPassage,
    DocumentUse,
    EodhdDataset,
    ExtractedText,
    FigureProvider,
    FigureQuestion,
    FigureReading,
    FigureRejection,
    FigureRequest,
    FigureRun,
    FinancialObservation,
    FiscalPeriod,
    Freshness,
    ImportOutcome,
    ImportPoging,
    ImportRecord,
    ImportTarget,
    InvalidCitationError,
    InvalidDeliveryError,
    InvalidDocumentError,
    InvalidObservationError,
    InvalidSnapshotError,
    ManualObservation,
    MarketProof,
    MarketSummary,
    NormalizedFacts,
    ObservationInput,
    OpenPeriod,
    PassageNotFoundError,
    PassageSearch,
    PendingDelivery,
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
    ReportImport,
    ReportPeriod,
    ReportReference,
    ReportsContent,
    ReportSearch,
    RowWait,
    Ruling,
    SelectedValues,
    Selection,
    Snapshot,
    SnapshotCurrency,
    SnapshotMade,
    SnapshotPassage,
    SnapshotSource,
    SnapshotValue,
    SourceCheckTarget,
    SourceListings,
    SourceValue,
    SplitDelivery,
    StoredDataset,
    fx_code,
    years_back,
)
from aimm.lokale_tijd import LOKALE_ZONE
from aimm.normalization import api as normalization
from aimm.normalization.api import (
    ANNUAL_REPORT_ONLY,
    CATALOG_VERSION,
    CONCEPTS,
    MARKET_CONCEPTS,
    MARKET_KEYS,
    NO_FIGURE_SOURCE,
    OPENING_CONCEPTS,
    PRICE_YEARS,
    Q4_MARGE,
    REPORT_YEARS,
    REREAD_REASON,
    TTM_CONCEPTS,
    UNKNOWN_CURRENCY,
    CheckedValue,
    DocumentContext,
    DocumentReader,
    FiscalInputs,
    FiscalSources,
    SelectionInputs,
    SplitHistory,
    actualiteit,
    blocking_split,
    check_observation,
    close_anchor,
    close_extremes,
    coverage,
    delivery_extract,
    derive_fiscal_years,
    disputed_value,
    dividend_years,
    document_periods,
    document_source,
    empty_count,
    exchange_rates,
    extraction_status,
    figure_key,
    filing_end_dates,
    find_quote,
    in_report,
    is_stock,
    is_text,
    latest_dividend,
    latest_reports,
    market_rows,
    market_source_value,
    market_values,
    market_warnings,
    missing_split_warning,
    normalize,
    open_periods,
    open_requirements,
    opening_values,
    outdated_figure_documents,
    outdated_html_documents,
    passage_term,
    payload_json,
    periods_until,
    price_summary,
    quarter_shares,
    quarter_values,
    question_definition,
    quote_currency,
    ran_at_text,
    redelivered,
    report_periods,
    report_year,
    row_waits,
    same_figure,
    sec_extract,
    select_esef,
    skipped_urls,
    snapshot_boekjaren,
    snapshot_confirmations,
    snapshot_shares,
    snapshot_values,
    squash,
    supports_dated_market_line,
    supports_market_number,
    text_run,
    year_end_closes,
)

_HTTP_OK = 200
# De normalisatieversie waaronder een levering haar afleiding (`DeliveryExtract`) draagt.
EXTRACT_VERSIONS: Mapping[str, int] = {
    "fundamentals": NORMALIZATION_VERSION,
    "esef": REPORT_NORMALIZATION_VERSION,
    "sec": SEC_NORMALIZATION_VERSION,
}


_NOT_FOUND = "broncontrole: geen waarde voor deze post en periode in dit document"


class Evidence:
    def __init__(  # noqa: PLR0913 — de ruwe leveringen alleen expliciet, voor de normalisatie
        self,
        store: EvidenceStore,
        files: DocumentFiles,
        source_listings: Callable[[UUID], SourceListings] | None = None,
        obligations: Mapping[str, PeriodRequirement] | None = None,
        read: frozenset[str] = frozenset(),
        *,
        payloads: DeliveryPayloads | None = None,
    ) -> None:
        """`obligations`: de verplichting per begrip; `read`: de begrippen die rekenkern,
        rapport en modelvragen lezen. De
        samenstelling leidt beide af uit de leesbehoefte (spec 41). `payloads`: de ruwe
        leveringen, alleen voor de normalisatiestap."""
        self._store = store
        self._payloads = payloads
        self._files = files
        self._source_listings = source_listings
        self._obligations: Mapping[str, PeriodRequirement] = obligations or {}
        self._gelezen = read

    def fiscal_years(self, security_id: UUID) -> tuple[FiscalPeriod, ...]:
        """De boekjaren uit opgeslagen ESEF-filings en aanvullende EODHD-jaarrijen."""
        calendar, _ = self._fiscal_sources(self._listings_for(security_id)).fiscal_inputs()
        return calendar

    def delivery_payload(self, delivery_id: UUID) -> str:
        """De ruwe levering; alleen voor de normalisatiestap."""
        if self._payloads is None:
            raise RuntimeError("Ruwe leveringen niet aangesloten")
        return self._payloads.delivery_payload(delivery_id)

    def _extract(self, delivery_id: UUID | None, dataset: str) -> DeliveryExtract:
        """Wat de normalisatie uit de levering afleidde (leeg zonder levering of afleiding);
        een leespad leest nooit de ruwe levering."""
        if delivery_id is None:
            return DeliveryExtract()
        found = self._store.delivery_extract(delivery_id, EXTRACT_VERSIONS[dataset])
        return DeliveryExtract() if found is None else found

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
    ) -> dict[tuple[str, str], RowWait]:
        """Per (begrip, `calendar_label`) waarop een open vereiste regel zonder documentwaarde
        wacht (`completeness.row_waits`); alleen lokaal lezen, zonder netwerk. Buiten de
        modelvorm wacht geen regel: een ontbrekende waarde vraagt daar geen aandacht."""
        if found.model_scope_reason is not None:
            return {}
        return row_waits(
            found.rows,
            self._store.report_searches(security_id),
            self.documents(security_id),
        )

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
        self, security_id: UUID, document_id: UUID, observations: int
    ) -> tuple[str, str] | None:
        """Wis het document met herkomst, extractie, passages, intrekking, cijferruns en alle
        waarnemingen erop, in de transactie van de aanroeper; het bestand blijft staan. Geeft
        inhoudshash en opslagverwijzing.

        De databasefunctie weigert bij een tegenhouder (`document_use`) en wist dan niets.
        Zou zij meer waarnemingen wissen dan bevestigd, dan wist zij niets en geeft dit None.
        Een document van een ander aandeel, of een al verwijderd document, geeft niet-gevonden.
        """
        if self._store.lock_document(security_id, document_id, exclusive=True) is None:
            raise DocumentNotFoundError
        return self._store.delete_document(security_id, document_id, observations)

    def delete_dossier(
        self, company_id: UUID, security_id: UUID, listing_ids: tuple[UUID, ...]
    ) -> list[tuple[str, str]]:
        """Verwijder het hele dossier in de transactie van de aanroeper; de bestanden blijven.

        Van de noteringen: imports, leveringen en alle feiten (ook ESEF). Van het aandeel:
        documenten met extractie, passages, herkomst en intrekking. Van de onderneming:
        boekjaren, handmatige waarnemingen en snapshots met hun intrekkingen. De enige
        uitzondering op blijvend bronbehoud; een losse waarneming of snapshot blijft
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
        concept = CONCEPTS.get(observation.concept)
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
        betwiste waarde uit de ESEF-, SEC- en EODHD-waarden die Evidence van `listings` leest;
        `listings` is dan verplicht. Ongeldig geeft InvalidObservationError en legt niets vast.
        Bij marktbegrippen houdt de aanroeper de sessielock voor `market_observation_scope`
        al vóór deze transactie vast, tot na commit of rollback.
        """
        if observation.corrects is not None and listings is None:
            raise ValueError("Een correctie vraagt de noteringen per bronsoort")
        checked = check_observation(observation)
        if checked.concept in MARKET_KEYS:
            return self._record_market(company_id, security_id, observation, checked, now, listings)
        sources = self._fiscal_sources(
            listings if listings is not None else self._listings_for(security_id),
            with_values=observation.corrects is not None,
        )
        esef = sources.esef
        calendar, values = sources.fiscal_inputs()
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
            else disputed_value(
                calendar,
                values,
                checked.concept,
                period,
                observation.corrects,
                {} if esef is None else filing_end_dates(esef),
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
        checked: CheckedValue,
        now: datetime,
        listings: SourceListings | None,
    ) -> ManualObservation:
        concept = CONCEPTS[checked.concept]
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
        return market_values(observations, currency, day, until)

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
        found = self._extract(None if record is None else record.delivery_id, "fundamentals")
        return {
            "land_van_vestiging": found.country,
            "sector": found.sector,
            "industrie": found.industry,
        }

    def sec_cik(self, listings: SourceListings) -> str | None:
        """De SEC-CIK (`General.CIK`) uit de laatst geïmporteerde EODHD-fundamentals; alleen
        lokaal lezen, None zonder levering of CIK."""
        return self._fundamentals_cik(self._fundamentals_import(listings))

    def _fundamentals_cik(self, record: ImportRecord | None) -> str | None:
        return self._extract(None if record is None else record.delivery_id, "fundamentals").cik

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

    def confirmation(
        self, company_id: UUID, listings: SourceListings, now: datetime
    ) -> ConfirmationState:
        """De bevestiging van de onderneming, alleen lokaal lezen; niets wordt opgeslagen.

        Evidence leest de ESEF-, SEC- en EODHD-waarden van `listings` en de niet-ingetrokken
        handmatige waarnemingen zelf. Het overzicht toont de vereiste combinaties op de datum
        van `now`.
        """
        inputs = self._read(company_id, listings, now)
        state = inputs.state(self._obligations, now)
        rows = market_rows(
            self._market_observations(company_id, inputs.calculation.currency),
            inputs.calculation.currency,
            now.date(),
        )
        fundamentals = self._fundamentals_import(listings)
        primary = (
            fundamentals.provider_code
            if fundamentals is not None and PRIMARY_LISTING_OF in fundamentals.parameters
            else None
        )
        overview = replace(state.overview, rows=state.overview.rows + rows, primary_listing=primary)
        return replace(state, overview=overview)

    def _read(
        self,
        company_id: UUID,
        listings: SourceListings,
        now: datetime,
    ) -> FiscalInputs:
        return self._read_sources(
            company_id, self._fiscal_sources(listings, with_values=True), now.date()
        )

    def _read_sources(
        self,
        company_id: UUID,
        sources: FiscalSources,
        day: date,
        snapshot_splits: SplitHistory | None = None,
    ) -> FiscalInputs:
        manual = tuple(
            o for o in self._store.manual_observations(company_id) if o.concept not in MARKET_KEYS
        )
        manual = self._annual_only(manual)
        return sources.read(manual, self._report_ends(manual), day, snapshot_splits)

    def _report_ends(self, manual: Iterable[ManualObservation]) -> dict[UUID, date]:
        """Per document het laatste periode-einde waarvoor een zoekrun het vond
        (`document_periods`): de verslagperiode, ook als alleen een vergelijkend cijfer over
        een eerder jaar is vastgelegd (besluit D2)."""
        return {
            document_id: max(p.end for p in periods)
            for security_id in {o.document_security_id for o in manual}
            for document_id, periods in self.document_periods(security_id).items()
            if periods
        }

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

    def calculation_currency(self, listings: SourceListings, day: date) -> CalculationCurrency:
        """De rekenvaluta van het dossier op `day` (besluit valuta), uit de bewaarde
        levering van de bron van het nieuwste boekjaar."""
        return self._fiscal_sources(listings).currency(day)

    def _fiscal_sources(
        self, listings: SourceListings, *, with_values: bool = False
    ) -> FiscalSources:
        fundamentals = self._fundamentals_import(listings)
        extract = self._extract(
            None if fundamentals is None else fundamentals.delivery_id, "fundamentals"
        )
        eodhd_years = extract.year_currencies
        esef = (
            None
            if listings.esef is None
            else self._reports(listings.esef, "esef", max(eodhd_years, default=None))
        )
        sec_id = self._sec_delivery(fundamentals)
        reports = {
            r.delivery_id: self._extract(r.delivery_id, "esef")
            for r in (() if esef is None else esef.imports)
            if r.delivery_id is not None
        }
        facts = (
            self._import_facts(fundamentals)
            if with_values or sec_id is not None
            else NormalizedFacts()
        )
        return FiscalSources(
            esef, fundamentals, facts, extract, reports, sec_id, self._extract(sec_id, "sec")
        )

    def _fundamentals_import(self, listings: SourceListings) -> ImportRecord | None:
        if listings.eodhd is None:
            return None
        return self._store.last_import(listings.eodhd, "fundamentals", successful=True)

    def _eodhd_years(self, fundamentals: ImportRecord | None) -> dict[date, str | None]:
        delivery_id = None if fundamentals is None else fundamentals.delivery_id
        return dict(self._extract(delivery_id, "fundamentals").year_currencies)

    def _sec_quarter_values(
        self, fundamentals: ImportRecord | None, reference_date: date
    ) -> tuple[tuple[SourceValue, ...], dict[date, str]]:
        """De 10-Q-feiten van de actuele SEC-levering, ingediend uiterlijk op de peildatum
        (kwartaal-uit-sec-10q)."""
        delivery_id = self._sec_delivery(fundamentals)
        return quarter_values(delivery_id, self._extract(delivery_id, "sec"), reference_date)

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

    def prepare_selection(
        self,
        company_id: UUID,
        reference_date: date,
        now: datetime,
        listings: SourceListings,
        market_listings: SourceListings | None = None,
    ) -> Selection:
        """Normaliseer uit opslag zonder leverancier of snapshot."""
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
        quote = market_listings or listings
        split_record = self._split_import(listings.eodhd)
        splits = self._import_facts(split_record).capital_actions
        snapshot_splits = SplitHistory(splits, reference_date)
        fiscal = self._fiscal_sources(listings, with_values=True)
        state = self._read_sources(
            company_id, fiscal, reference_date, snapshot_splits if splits else None
        )
        market = self._market_observations(company_id, state.calculation.currency)
        dates = self._store.document_dates(
            {key for o in (*state.manual, *market) for key in (o.id, o.document_id)}
        )
        inputs = SelectionInputs(
            company_id,
            now,
            state,
            snapshot_splits,
            self._currency(quote, state.calculation, reference_date),
            self.snapshot_close(quote.eodhd, reference_date),
            None
            if listings.eodhd is None
            else self._store.recent_quarter_shares(listings.eodhd, reference_date),
            split_record,
            market,
            fiscal,
            dates,
            () if listings.esef is None else self._store.report_imports(listings.esef, "esef"),
            state.obligations(self._obligations),
        )
        selection = inputs.select(uuid4())
        ends = tuple(p.end for p in snapshot_boekjaren(selection))
        selection = replace(
            selection, year_end_closes=tuple(self.snapshot_year_end_closes(selection, ends).items())
        )
        self._store.add_selection(selection)
        return selection

    def freeze_selection(self, selection: Selection) -> SnapshotMade:
        return self._store.add_snapshot(selection.freeze())

    def selection(self, company_id: UUID, selection_id: UUID) -> Selection | None:
        return self._store.selection(company_id, selection_id)

    def _currency(
        self, listings: SourceListings, calculation: CalculationCurrency, day: date
    ) -> SnapshotCurrency:
        currency = quote_currency(listings, calculation)
        if currency.pair is None or listings.eodhd is None:
            return currency
        record = self._store.last_import(
            listings.eodhd, FX_DATASET, successful=True, provider_code=fx_code(currency.pair)
        )
        if record is None or record.delivery_id is None:
            return currency
        return exchange_rates(currency, record.delivery_id, self._import_facts(record).prices, day)

    def _balance_keys(self, values: Iterable[SourceValue]) -> tuple[date, ...]:
        """De kwartaalsleutels van de balans in de EODHD-levering van de bronwaarden (spec 33),
        ook van rijen zonder genormaliseerde post. Alleen lokaal."""
        return tuple(k for x in self._eodhd_extracts(values) for k in x.quarter_balance_keys)

    def _eodhd_extracts(self, values: Iterable[SourceValue]) -> Iterator[DeliveryExtract]:
        """De opgeslagen afleiding van de EODHD-leveringen van de bronwaarden. Alleen lokaal."""
        for origin in sorted({v.origin for v in values if v.source == "eodhd"}):
            try:
                delivery_id = UUID(origin)
            except ValueError:
                continue
            yield self._extract(delivery_id, "fundamentals")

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
        self, snapshot: SelectedValues, year_ends: tuple[date, ...]
    ) -> dict[date, SnapshotSource]:
        """Kies per boekjaareinde de laatste slotkoers uit precies de P0-levering."""
        if snapshot.year_end_closes is not None:
            return {end: source for end, source in snapshot.year_end_closes if end in year_ends}
        anchor = close_anchor(snapshot)
        if anchor is None:
            return {}
        prices = self._store.closes_from_delivery(UUID(anchor.origin), anchor)
        return year_end_closes(anchor, prices, year_ends)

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
        if unless_running and ran_at_text(document):
            return None
        return self._store.start_figure_run(
            document_id,
            uuid4(),
            provider,
            CATALOG_VERSION,
            normalization.FIGURE_READ_VERSION,
            now,
            text_run(document),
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
        geen document leest (bron E of buiten de leesbehoefte), bij `bruto_schuld_totaal` (een
        geteld gestructureerd totaal blijft ongemoeid, keuze 4) of een periode buiten de
        kalender, zoals TTM. Alleen lokaal lezen."""
        known = CONCEPTS.get(concept)
        if (
            known is None
            or known.expected_source == "E"
            or concept == "bruto_schuld_totaal"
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
        dated = self._document_spans(security_id, active)
        documents = tuple(
            d.id
            for d in self.documents(security_id)
            if d.withdrawn_at is None
            and d.source_type in FIGURE_SOURCE_TYPES
            and d.extraction is not None
            and d.extraction.has_text
            and d.id not in underpinned
            and (d.id not in dated or any(end in ends for _, _, end in dated[d.id]))
        )
        return SourceCheckTarget(tuple((concept, p.label) for p in periods), documents)

    def _document_spans(
        self, security_id: UUID, active: Iterable[ManualObservation]
    ) -> dict[UUID, set[tuple[str, date | None, date]]]:
        """De perioden uit zoekruns en actieve cijfers per document. Een stand heeft
        wel een periodesoort en balansdatum, maar geen eigen begindatum."""
        known: dict[UUID, set[tuple[str, date | None, date]]] = {
            document_id: {(p.kind, p.start, p.end) for p in periods}
            for document_id, periods in self.document_periods(security_id).items()
        }
        for observation in active:
            if not is_text(observation.concept):  # een citaat noemt geen periode (4a)
                known.setdefault(observation.document_id, set()).add(
                    (observation.period_kind, observation.period_start, observation.period_end)
                )
        return known

    def outdated_figure_documents(self, security_id: UUID) -> tuple[UUID, ...]:
        """De verouderde documenten van dit aandeel (`outdated_figure_documents`); leest alleen."""
        return outdated_figure_documents(
            self._store.documents(security_id), self._store.figure_run_versions(security_id)
        )

    def record_ai_turn(self, turn: AiTurn) -> None:
        """Leg het verbruik van één AI-beurt vast; nooit vraag, antwoord of documenttekst."""
        self._store.record_ai_turn(turn)

    def ai_turns(self, since: datetime | None = None) -> tuple[AiTurn, ...]:
        """De vastgelegde AI-beurten vanaf `since` (alle zonder), oudste eerst; leest alleen."""
        return self._store.ai_turns(since)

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
            normalization.FIGURE_READ_VERSION,
            now,
            text_run(document),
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

    def _document_gaps(
        self, inputs: FiscalInputs, listings: SourceListings, now: datetime, day: date
    ) -> Iterator[tuple[str, FiscalPeriod | ReportPeriod]]:
        """Dezelfde ontbrekende cijfers voor zoeken en lezen. De peildatumstand van
        aandelen valt buiten het jaaroverzicht en volgt de bronkeuze van het snapshot."""
        state = inputs.state(self._obligations, now)
        periods = {p.label: p for p in state.calendar}
        for row in open_requirements(state.overview.rows):
            if row.calendar_label is not None:
                yield row.concept, periods[row.calendar_label]

        shares = "aandelen_uitstaand"
        needed = inputs.obligations(self._obligations).get(shares)
        if not needed or not needed.reference_date:
            return
        confirmations = snapshot_confirmations(state.result, day)
        occupied = {c.concept for c in confirmations if c.on_date == day}
        if shares in occupied:
            return
        record = self._split_import(listings.eodhd)
        splits = self._import_facts(record).capital_actions
        if listings.eodhd is not None:
            stand, _ = snapshot_shares(
                self._store.recent_quarter_shares(listings.eodhd, day), day, now, record, splits
            )
            if stand is not None:
                return
        quarterly, _ = self._sec_quarter_values(self._fundamentals_import(listings), day)
        quarters, value = quarter_shares(inputs, quarterly, day, splits)
        if not quarters or value is not None:
            return
        # Ook een oudere volledige opening kan de peildatumstand al leveren.
        if not occupied.intersection(OPENING_CONCEPTS):
            opening, _ = opening_values(
                inputs.calendar,
                inputs.values,
                day,
                self._balance_keys(inputs.values),
                inputs.calculation.currency,
                manual=(
                    o
                    for o in inputs.manual
                    if o.concept != shares or blocking_split(o.period_end, day, splits) is None
                ),
                year_values=snapshot_values(confirmations),
                quarterly=quarterly,
            )
            if any(v.concept == shares for v in opening):
                return
        for quarter in quarters:
            yield shares, quarter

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
        """Vraag ontbrekende verplichte cijfers over de bekende perioden van dit document.
        Zonder bekende periode komen alle gaten in aanmerking.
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
            return NO_FIGURE_SOURCE
        if document.withdrawn_at is not None:
            # Alleen de versieregel (`record_figure_run`); geen vraag, dus geen modelbeurt.
            return FigureRequest(run_id, (), (), document.media_type != "application/pdf")
        extraction = document.extraction
        if extraction is None or not extraction.has_text:
            status = "geen" if extraction is None else extraction.status
            return f"de tekst van het document is niet uitgelezen (extractie {status})"
        inputs = self._read(company_id, listings, now)
        spans = self._document_spans(
            security_id, (o for o in inputs.manual if o.withdrawn_at is None)
        ).get(document_id)
        dates = {
            (concept, period.label): period
            for concept, period in self._document_gaps(inputs, listings, now, now.date())
            if spans is None
            or any(
                end == period.end
                and (is_stock(concept) or (kind == period.kind and start == period.start))
                for kind, start, end in spans
            )
        }
        by_label = {p.label: p for p in inputs.calendar}
        for concept, label in extra:
            found_period = by_label.get(label)
            if found_period is not None and concept in CONCEPTS and concept in self._gelezen:
                dates.setdefault((concept, label), found_period)
        dates = {key: span for key, span in dates.items() if not is_text(key[0])}
        questions = tuple(
            FigureQuestion(
                concept,
                question_definition(concept),
                CONCEPTS[concept].sign,
                label,
                None if is_stock(concept) else period.start,
                period.end,
                Q4_MARGE.days if period.kind == "kwartaal" else 0,
            )
            for (concept, label), period in dates.items()
        )
        asked = tuple(pair for pair in dict.fromkeys(extra) if pair in dates)
        return FigureRequest(
            run_id,
            questions,
            self._store.passages(document_id) if questions else (),
            document.media_type != "application/pdf",
            company_name,
            extra=asked,
        )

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
        met reden "vervangen na nieuwe catalogusversie" als de combinatie gevraagd is
        of het document ingetrokken is. Een identiek
        opnieuw geleverde waarneming blijft staan en telt daarna als gelezen onder de versie
        van deze run (`redeliver_figure`). Het document blijft exclusief vergrendeld tot de
        commit, zodat runs na elkaar schrijven. De eindtijd komt van `clock` na de rondecontrole,
        onder haar lock (`ran_at_text`).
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
            reason = NO_FIGURE_SOURCE
        if reason is not None or request is None:
            reason = (reason or "onbekende fout")[:FIGURE_REASON_MAX_LENGTH]
            return self._store.finish_figure_run(replace(base, reason=reason))
        context = DocumentContext(
            self.fiscal_years(security_id),
            self.document_periods(security_id).get(document.id, ()),
            self._store.manual_observations(company_id),
            self._gelezen,
        )
        accepted, rejections = context.observations(company_id, document, request, reading, now)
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
            figure_key(o): o
            for o in self._store.manual_observations(company_id)
            if o.document_id == document_id and o.figure is not None and o.withdrawn_at is None
        }
        for observation in accepted:
            old = active.get(figure_key(observation))
            if old is not None and same_figure(old, observation):
                cells = () if observation.figure is None else observation.figure.cells
                line = "" if observation.figure is None else observation.figure.line
                self._store.redeliver_figure(
                    old.id,
                    run_id,
                    observation.position,
                    cells,
                    redelivered(old, observation),
                    line,
                )
                continue
            if old is not None:
                self._store.withdraw_observation(old.id, "vervangen")
            self._store.add_observation(observation)
        delivered = {figure_key(o) for o in accepted}
        outdated = self._store.outdated_figures(document_id, run_id)
        asked = {(q.concept, q.period) for q in request.questions}
        for key, old in active.items():
            gevraagd = (old.concept, old.period_label) in asked or document.withdrawn_at is not None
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

    # --- Rapporten zoeken (rapporten-zoeken) ------------------------------------------------

    def start_report_search(  # noqa: PLR0913, PLR0917 — bestaande zoekrun met optionele peildatum
        self,
        security_id: UUID,
        company_id: UUID,
        listings: SourceListings,
        provider: FigureProvider,
        now: datetime,
        reference_date: date | None = None,
    ) -> ReportSearch:
        """Een nieuwe zoekrun; een lopende zoekrun van dit effect is daarmee ingehaald en
        schrijft niets meer. De perioden volgen `report_periods` (alleen lokaal lezen). Zonder
        open periode eindigt de zoekrun direct `gereed` met "niets te zoeken"."""
        self._store.lock_report_searches(security_id)
        inputs = self._read(company_id, listings, now)
        wanted = {
            p.label: p
            for _, p in self._document_gaps(inputs, listings, now, reference_date or now.date())
        }
        periods = report_periods(
            wanted.values(), wanted, self._store.report_search_periods(security_id)
        )
        search = ReportSearch(uuid4(), security_id, "bezig", now, provider, periods)
        if not periods:
            search = replace(search, status="gereed", finished_at=now, reason="niets te zoeken")
        return self._store.start_report_search(search)

    def report_search(self, security_id: UUID) -> ReportSearch | None:
        """De laatst gestarte zoekrun van dit effect, als die er is."""
        return self._store.latest_report_search(security_id)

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

    def snapshot_passages(
        self, security_id: UUID, snapshot: Snapshot
    ) -> tuple[SnapshotPassage, ...]:
        """De passages waar de citaten van dit snapshot nu staan (`source_locations`), per
        vindplaats één, met haar volledige tekst en uitleesrevisie (documentketen 4b). Een bron
        zonder vindplaats, of uit een ingetrokken of ander document, levert geen passage.
        Alleen lezen."""
        found = self.source_locations(snapshot)
        places: dict[tuple[UUID, int], list[str]] = {}
        for value in snapshot.values:
            for s in value.sources:
                if s.document_id is None or s.position is None or s.quote is None:
                    continue
                position = found[s.document_id, s.position, s.quote]
                if position is not None:
                    quotes = places.setdefault((s.document_id, position), [])
                    if s.quote not in quotes:
                        quotes.append(s.quote)
        texts = self._store.passage_texts(set(places))
        revisions: dict[UUID, UUID | None] = {}
        result: list[SnapshotPassage] = []
        for (document_id, position), quotes in places.items():
            if document_id not in revisions:
                stored = self._store.document(security_id, document_id)
                extraction = None if stored is None else stored[0].extraction
                revisions[document_id] = (
                    None
                    if stored is None or stored[0].withdrawn_at is not None or extraction is None
                    else extraction.text_run_id
                )
            revision = revisions[document_id]
            text = texts.get((document_id, position))
            if revision is not None and text is not None:
                result.append(
                    SnapshotPassage(
                        DocumentPassage(document_id, position, text), revision, tuple(quotes)
                    )
                )
        return tuple(result)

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
                year = report_year(attempt.period_to, year_end)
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
                if warning := missing_split_warning(prices, splits, day):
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

    def price_history(
        self, listing_id: UUID, now: datetime, years: int | None = None
    ) -> PriceSummary:
        """Vul de actuele vijfjaarsreeks alleen aan met oudere, ongecorrigeerde slotkoersen."""
        data = self.dataset(listing_id, "eod", now)
        current = price_summary(data.status, data.facts.prices)
        last = current.last
        if last is None:
            return current
        older = self._store.historical_closes(
            listing_id,
            last.currency,
            years_back(last.trade_date, years) if years is not None else date.min,
            years_back(last.trade_date, PRICE_YEARS),
        )
        return replace(current, closes=older + current.closes)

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

    def splits(self, listing_id: UUID) -> SplitDelivery | None:
        """De splitsingen uit de laatste geslaagde splitsingsimport van de notering, of None
        zonder zo'n import: dan is de aandelenbasis onbewezen, niet zonder splitsing."""
        record = self._split_import(listing_id)
        if record is None or record.delivery_id is None:
            return None
        return SplitDelivery(
            record.fetched_at.astimezone(LOKALE_ZONE).date(),
            tuple(
                action
                for action in self._import_facts(record).capital_actions
                if action.kind == "split"
            ),
        )

    def needs_splits(self, listing_id: UUID, *, retry_incomplete: bool) -> bool:
        """Koersen vult alleen de tijdsdekking aan. Een losse import kan ook een
        ontbrekende verhouding opnieuw opvragen."""
        delivery = self.splits(listing_id)
        if (
            retry_incomplete
            and delivery
            and any(a.numerator is None or a.denominator is None for a in delivery.actions)
        ):
            return True
        prices = self._import_facts(self._store.last_import(listing_id, "eod", successful=True))
        return any(
            p.close is not None and (delivery is None or p.trade_date > delivery.known_until)
            for p in prices.prices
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

    def needs_import(self, target: ImportTarget, dataset: Dataset, now: datetime) -> bool:
        """Een actuele dataset overslaan, tenzij splitsingsdekking ontbreekt."""
        return self.status(target.listing_id, dataset, now).freshness != "current" or (
            dataset == "splits" and self.needs_splits(target.listing_id, retry_incomplete=True)
        )

    def save_import(
        self, target: ImportTarget, request: ProviderRequest, response: ProviderResponse
    ) -> PendingDelivery | ImportRecord:
        """Bewaar het antwoord. Een transportfout is direct een afgeronde poging."""
        dataset = request.dataset
        provider = "sec" if dataset == "sec" else PROVIDER
        delivery_id: UUID | None = None
        content_hash: str | None = None
        error = response.error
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
                    payload_json=payload_json(response.body),
                    fetched_at=response.fetched_at,
                )
            if response.http_status != _HTTP_OK:
                error = error or f"HTTP {response.http_status}"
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
            outcome="failed",
            error=error,
            delivery_id=delivery_id,
            content_hash=content_hash,
            fact_count=0,
            normalization_version=None,
        )
        if delivery_id is not None and response.http_status == _HTTP_OK:
            pending = PendingDelivery(target, record)
            self._store.stage_delivery(pending)
            return pending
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
        payload = self.delivery_payload(delivery_id)
        try:
            if dataset == "sec":
                # De aanvulling hangt af van de actuele jaarsleutels en EODHD-waarden.
                # Bewaar de 10-K-feiten en normaliseer die bij het lokale lezen.
                extract = sec_extract(payload)
                self._store.add_delivery_extract(delivery_id, SEC_NORMALIZATION_VERSION, extract)
                current = self._store.last_import(target.listing_id, dataset, successful=True)
                outcome: ImportOutcome = (
                    "unchanged" if current and current.delivery_id == delivery_id else "published"
                )
                return outcome, None, sum(map(len, extract.sec_filings.values()))
            facts = normalize(dataset, payload, target.currency, target.quote_unit)
        except InvalidDeliveryError as invalid:
            return "failed", f"ongeldige levering: {invalid}", 0
        if dataset == "fundamentals":
            self._store.lock_delivery_publication(delivery_id)
        if not self._store.delivery_published(delivery_id, NORMALIZATION_VERSION):
            self._store.add_facts(delivery_id, target.listing_id, NORMALIZATION_VERSION, facts)
        if dataset == "fundamentals":
            self._store.add_delivery_extract(
                delivery_id, NORMALIZATION_VERSION, delivery_extract(dataset, payload, None)
            )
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

    def save_report(  # noqa: PLR0913 — de herkomstvelden blijven expliciet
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
    ) -> PendingDelivery | ReportImport:
        """Bewaar de download en herkomst zonder selectie of publicatie."""
        delivery_id: UUID | None = None
        content_hash: str | None = None
        if delivery is not None:
            payload = payload_json(delivery.payload.encode())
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
            outcome="failed",
            error=error if delivery else (error or "geen levering"),
            delivery_id=delivery_id,
            content_hash=content_hash,
            download_hash=None if delivery is None else delivery.download_hash,
            fact_count=0,
            normalization_version=None,
        )
        if delivery_id is not None and error is None:
            pending = PendingDelivery(target, record)
            self._store.stage_delivery(pending)
            return pending
        self._store.add_report_import(record)
        return record

    def process_delivery(
        self, delivery_id: UUID, attempt_id: UUID | None = None
    ) -> ImportRecord | ReportImport:
        """Verwerk één bewaarde poging atomair met haar publicatie en foutregistratie."""
        pending = self._store.take_delivery(delivery_id, attempt_id)
        record = pending.record
        if isinstance(record, ReportImport):
            outcome, error, count = self._publish_report(
                pending.target, record.report, record.dataset, delivery_id
            )
            report = replace(
                record,
                outcome=outcome,
                error=error,
                fact_count=count,
                normalization_version=REPORT_NORMALIZATION_VERSION if outcome != "failed" else None,
            )
            self._store.add_report_import(report)
            return report
        outcome, error, count = self._publish(pending.target, record.dataset, delivery_id)
        version = SEC_NORMALIZATION_VERSION if record.dataset == "sec" else NORMALIZATION_VERSION
        result = replace(
            record,
            outcome=outcome,
            error=error,
            fact_count=count,
            normalization_version=version if outcome != "failed" else None,
        )
        self._store.add_import(result)
        return result

    def _publish_report(
        self,
        target: ImportTarget,
        reference: ReportReference,
        dataset: ReportDataset,
        delivery_id: UUID,
    ) -> tuple[ImportOutcome, str | None, int]:
        """Normaliseer uit de opgeslagen payload; waarnemingen alleen voor een nieuwe levering."""
        payload = self.delivery_payload(delivery_id)
        try:
            payload = select_esef(payload, target.code)
        except InvalidDeliveryError as invalid:
            return "failed", str(invalid), 0
        try:
            facts = normalize(dataset, payload, target.currency)
        except InvalidDeliveryError as invalid:
            return "failed", f"ongeldige levering: {invalid}", 0
        facts = NormalizedFacts(
            financials=tuple(in_report(f, reference.source_id) for f in facts.financials)
        )
        # Import en snapshot publiceren dezelfde levering één keer, na elkaar.
        self._store.lock_delivery_publication(delivery_id)
        if not self._store.delivery_published(delivery_id, REPORT_NORMALIZATION_VERSION):
            self._store.add_facts(
                delivery_id, target.listing_id, REPORT_NORMALIZATION_VERSION, facts
            )
        self._store.add_delivery_extract(
            delivery_id,
            REPORT_NORMALIZATION_VERSION,
            delivery_extract(dataset, payload, reference.source_id),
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
        chosen = latest_reports(
            (
                r.report
                for r in current.values()
                if latest.period_from <= r.report.period_end <= latest.period_to
            ),
            year_end,
        )
        if year_end is not None:
            chosen = chosen[-REPORT_YEARS:]
        imports = tuple(current[report.source_id] for report in chosen)
        return ReportsContent(imports, self._report_financials(imports))

    def renormalize_stored(self) -> tuple[int, int, int]:
        """De releasestap (bugfix trage-leesrequests): normaliseer zonder leveranciersrequest
        de actuele fundamentals en rapportages onder een oudere normalisatieversie opnieuw
        (`renormalize`, `_renormalize_reports`) en leid af wat een leespad nodig heeft voor
        elke bewaarde levering van fundamentals, ESEF en SEC zonder afleiding onder de
        huidige versie, ook achter oudere snapshots. Geeft het aantal van elk van de drie.
        In de transactie van de aanroeper."""
        if self._payloads is None:
            raise RuntimeError("Ruwe leveringen niet aangesloten")
        fundamentals = 0
        for listing_id in self._payloads.import_listings("fundamentals"):
            success = self._store.last_import(listing_id, "fundamentals", successful=True)
            if success is not None:
                target = ImportTarget(listing_id, success.provider_code, "")
                fundamentals += self.renormalize(target, "fundamentals") is not None
        reports = sum(
            self._renormalize_reports(listing_id, "esef")
            for listing_id in self._payloads.import_listings("esef")
        )
        missing = self._payloads.deliveries_without_extract(EXTRACT_VERSIONS)
        for delivery_id, dataset, report_id in missing:
            payload = self.delivery_payload(delivery_id)
            if dataset == "esef":
                try:
                    payload = select_esef(payload)
                except InvalidDeliveryError:
                    payload = "{}"
            extract = delivery_extract(dataset, payload, report_id)
            self._store.add_delivery_extract(delivery_id, EXTRACT_VERSIONS[dataset], extract)
        return fundamentals, reports, len(missing)

    def _renormalize_reports(self, listing_id: UUID, dataset: ReportDataset) -> int:
        """Normaliseer de actuele levering van elke rapportage onder een oudere
        `REPORT_NORMALIZATION_VERSION` opnieuw uit de opgeslagen payload, zonder request:
        een importregel met dezelfde levering, ophaaltijd en hetzelfde bereik, zodat de
        selectie niet verschuift. Een ongeldige levering blijft staan. In de transactie van
        de aanroeper. Geeft het aantal nieuwe importregels."""
        count = 0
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
                target, record.report, dataset, record.delivery_id
            )
            if outcome == "failed":
                continue
            count += 1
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
        return count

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
