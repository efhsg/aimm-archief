"""Opslagcontracten voor dossier, leveringen, selecties en documenten."""

from collections.abc import Callable, Iterable, Mapping
from datetime import date, datetime
from decimal import Decimal
from functools import partial
from pathlib import Path
from typing import BinaryIO, Protocol
from uuid import UUID, uuid4

from aimm.evidence.contracts import (
    NORMALIZATION_VERSION,
    AiTurn,
    CapitalAction,
    Citation,
    CloseRange,
    CloseRangeSplitError,
    ClosingPrice,
    DeliveryExtract,
    Document,
    DocumentExtraction,
    DocumentNotFoundError,
    DocumentOrigin,
    DocumentPassage,
    DocumentSourceType,
    DocumentUse,
    ExtractionStatus,
    FigureEvidenceCell,
    FigureProvider,
    FigureRun,
    FinancialObservation,
    ImportPoging,
    ImportRecord,
    ImportTarget,
    InvalidCitationError,
    InvalidSnapshotError,
    ManualObservation,
    NormalizedFacts,
    PassageNotFoundError,
    PassageSearch,
    PendingDelivery,
    PreparedDocument,
    PriceObservation,
    Quote,
    ReportDataset,
    ReportImport,
    ReportSearch,
    SelectedValues,
    Selection,
    Snapshot,
    SnapshotMade,
    SnapshotPassage,
    SnapshotSource,
    SnapshotValue,
    StoredDataset,
)


class DeliveryPayloads(Protocol):
    """De ruwe leveringen: alleen de normalisatiestap leest ze (bugfix trage-leesrequests).
    Een leespad gebruikt `EvidenceStore`, die geen payload teruggeeft."""

    def delivery_payload(self, delivery_id: UUID) -> str:
        """De opgeslagen payload als JSON-tekst."""
        ...

    def import_listings(self, dataset: StoredDataset | ReportDataset) -> tuple[UUID, ...]:
        """De noteringen met een geslaagde import van deze dataset."""
        ...

    def deliveries_without_extract(
        self, versions: Mapping[str, int]
    ) -> tuple[tuple[UUID, str, str | None], ...]:
        """Leveringen van de datasets in `versions` zonder afleiding onder de versie van hun
        dataset: (levering, dataset, rapportage-ID), oudste eerst."""
        ...


class EvidenceStore(Protocol):
    def observed_range(
        self, delivery_id: UUID, dataset: StoredDataset, normalization_version: int
    ) -> tuple[date | None, date | None]:
        """Eerste en laatste werkelijk opgeslagen waarnemingsdatum van de levering."""
        ...

    def import_pogingen(self, listing_ids: tuple[UUID, ...]) -> tuple[ImportPoging, ...]: ...

    def latest_snapshot_time(self, company_id: UUID) -> datetime | None: ...

    def document_has_active_observations(self, document_id: UUID) -> bool: ...

    def latest_figure_time(self, security_id: UUID) -> datetime | None: ...

    def record_ai_turn(self, turn: AiTurn) -> None: ...

    def ai_turns(self, since: datetime | None) -> tuple[AiTurn, ...]: ...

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

    def delivery_extract(
        self, delivery_id: UUID, normalization_version: int
    ) -> DeliveryExtract | None:
        """Wat de normalisatie onder deze versie uit de levering afleidde; None zonder."""
        ...

    def add_delivery_extract(
        self, delivery_id: UUID, normalization_version: int, extract: DeliveryExtract
    ) -> None:
        """Bewaar de afleiding; een bestaande van dezelfde levering en versie blijft staan."""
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

    def stage_delivery(self, pending: PendingDelivery) -> None: ...

    def take_delivery(self, delivery_id: UUID, attempt_id: UUID | None) -> PendingDelivery: ...

    def add_import(self, record: ImportRecord) -> None: ...

    def report_imports(self, listing_id: UUID, dataset: ReportDataset) -> list[ReportImport]:
        """Alle imports van rapportages van deze notering, oudste eerst."""
        ...

    def add_report_import(self, record: ReportImport) -> None: ...

    def facts(self, delivery_id: UUID, normalization_version: int) -> NormalizedFacts: ...

    def latest_close(
        self, listing_id: UUID, start: date, end: date
    ) -> tuple[UUID, PriceObservation, int] | None:
        """De laatste slotkoers van `start` tot en met `end` uit een geslaagde koersimport van
        de notering, met levering en versie. Bij gelijke dag telt de nieuwste import."""
        ...

    def historical_closes(
        self, listing_id: UUID, currency: str, start: date, before: date
    ) -> tuple[ClosingPrice, ...]:
        """Per handelsdag vanaf start tot vóór before de laatst geleverde slotkoers."""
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

    def delivery_listing(self, delivery_id: UUID) -> UUID | None:
        """De notering van deze levering; None als de levering niet bestaat."""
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
        self, security_id: UUID, document_id: UUID, observations: int
    ) -> tuple[str, str] | None:
        """Wis het document met alles erop via de databasefunctie; None (en niets gewijzigd) als
        het niet bij dit aandeel hoort of meer dan zoveel waarnemingen zou wissen.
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

    def add_snapshot_citation(self, citation: Citation) -> None:
        """Bewaar de tekst en revisie uit een vastgelegde snapshotpassage."""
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

    def add_selection(self, selection: Selection) -> None: ...

    def selection(self, company_id: UUID, selection_id: UUID) -> Selection | None: ...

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


def blocking_split(
    stand: date, reference_date: date, splits: Iterable[CapitalAction]
) -> CapitalAction | None:
    """De nieuwste splitsing na de standdatum tot en met de toetsdatum, of None."""
    return max(
        (s for s in splits if s.kind == "split" and stand < s.ex_date <= reference_date),
        key=lambda s: s.ex_date,
        default=None,
    )


def find_quote(
    quote: str, position: int, here: str | None, texts: Callable[[], Iterable[str]]
) -> int | None:
    """De vindplaats van de bewaarde tekst in de huidige passages (documentketen 2b): de
    bewaarde positie als haar passage (`here`) de tekst bevat, anders de enige passage die
    haar bevat; anders None. Witruimte telt niet mee en een lege tekst wordt
    nergens gevonden. `texts` geeft alle passages op volgorde en wordt alleen gelezen als de
    bewaarde positie de tekst niet meer heeft."""

    def squash(text: str) -> str:
        return " ".join(text.split())

    wanted = squash(quote)
    if not wanted:
        return None
    if here is not None and wanted in squash(here):
        return position
    found = [i for i, text in enumerate(texts(), start=1) if wanted in squash(text)]
    return found[0] if len(found) == 1 else None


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


def close_anchor(snapshot: SelectedValues) -> SnapshotSource | None:
    return next(
        (
            source
            for value in snapshot.values
            if value.concept == "slotkoers" and value.on_date == snapshot.reference_date
            for source in value.sources
            if source.source == "eodhd" and source.on_date is not None
        ),
        None,
    )


def year_end_closes(
    anchor: SnapshotSource, prices: tuple[PriceObservation, ...], year_ends: tuple[date, ...]
) -> dict[date, SnapshotSource]:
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


class Evidence:
    """Lokale opslag en ontsluiting. Alle transacties blijven bij de aanroeper."""

    def __init__(self, store: EvidenceStore) -> None:
        self._store = store

    def cite(
        self,
        security_id: UUID,
        document_id: UUID,
        position: int,
        now: datetime,
        *,
        snapshot: Snapshot | None = None,
    ) -> Citation:
        """Citeer de snapshotrevisie. Alleen zonder bewaarde context geldt de actuele tekst.
        De gedeelde documentlock beschermt beide paden tegen gelijktijdig verwijderen."""
        document = self._store.lock_document(security_id, document_id, exclusive=False)
        if document is None:
            raise DocumentNotFoundError
        if document.withdrawn_at is not None:
            raise InvalidCitationError(f"Document {document.filename} is ingetrokken")
        if snapshot is not None and snapshot.passages is not None:
            for source in snapshot.passages.get(security_id, ()):
                passage = source.passage
                if passage.document_id == document_id and passage.position == position:
                    unit = "pagina" if document.media_type == "application/pdf" else "passage"
                    frozen = Citation(
                        uuid4(),
                        document_id,
                        position,
                        source.revision,
                        f"{unit} {position}",
                        passage.text,
                        now,
                    )
                    self._store.add_snapshot_citation(frozen)
                    return frozen
            raise PassageNotFoundError
        if document.extraction is None or not document.extraction.has_text:
            raise InvalidCitationError(f"Document {document.filename} is niet uitgelezen")
        citation = self._store.add_citation(uuid4(), document_id, position, now)
        if citation is None:
            raise PassageNotFoundError
        return citation

    def citations(self, citation_ids: tuple[UUID, ...]) -> dict[UUID, Citation]:
        """De vastgelegde citaten per ID; alleen lezen."""
        return {c.id: c for c in self._store.citations(citation_ids)}

    def add_selection(self, selection: Selection) -> None:
        self._store.add_selection(selection)

    def freeze_selection(self, selection: Selection) -> SnapshotMade:
        return self._store.add_snapshot(selection.freeze())

    def selection(self, company_id: UUID, selection_id: UUID) -> Selection | None:
        return self._store.selection(company_id, selection_id)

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
        delivery_id = UUID(anchor.origin)
        if anchor.price_version is None:
            revisions = self._store.revisions_with_close(delivery_id, anchor)
            prices = revisions[0] if revisions else ()
        else:
            prices = tuple(reversed(self._store.facts(delivery_id, anchor.price_version).prices))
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
        koersen heeft, een dag niet om te rekenen is of bij een oud snapshot meer dan één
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
        listing_id = self._store.delivery_listing(delivery_id)
        if anchor.price_version is None:
            revisions = tuple(dict.fromkeys(self._store.revisions_with_close(delivery_id, anchor)))
            if len(revisions) != 1:
                return None
            prices = revisions[0]
            splits = self._import_facts(self._split_import(listing_id)).capital_actions
        else:
            prices = self._store.facts(delivery_id, anchor.price_version).prices
            splits = (
                ()
                if anchor.split_revision is None
                else self._store.facts(*anchor.split_revision).capital_actions
            )
        if (split := blocking_split(start, end, splits)) is not None:
            raise CloseRangeSplitError(f"Splitsing van {split.ex_date} in het koersvenster.")
        extremes = close_extremes(prices, start, end, convert)
        if extremes is None:
            return None
        low, high = extremes
        return CloseRange(delivery_id, listing_id, low, high)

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

    def source_locations(self, snapshot: SelectedValues) -> dict[Quote, int | None]:
        """De vindplaats van elke documentbron met tekst in dit snapshot (`locate`); een bron
        zonder tekst heeft er geen, ook bij een PDF. Alleen lezen."""
        return self.locate(
            (s.document_id, s.position, s.quote)
            for v in snapshot.values
            for s in v.sources
            if s.document_id is not None and s.position is not None and s.quote is not None
        )

    def snapshot_passages(
        self, security_id: UUID, snapshot: Selection | Snapshot
    ) -> tuple[SnapshotPassage, ...]:
        """Lees de vastgelegde context van dit effect, ook als die leeg is.
        Alleen bij de voorbereiding zoeken we citaten in actieve documenten.
        Een oud snapshot zonder bewaarde context levert geen passages.
        """
        if snapshot.passages is not None:
            return snapshot.passages.get(security_id, ())

        if isinstance(snapshot, Snapshot):
            return ()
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


class DocumentFiles(Protocol):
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


class DocumentText(Protocol):
    def version(self) -> str:
        """De versie van pdftotext; TextExtractionError als die niet te bepalen is."""
        ...

    def pages(self, path: Path) -> tuple[str, ...]:
        """De tekst per fysieke pagina; TextExtractionError met een korte reden bij falen."""
        ...


class DocumentStorage:
    """De documentbestanden zonder database: Application roept `store` buiten elke
    transactie aan, vóór het vastleggen van de metadata, en `remove` pas na de commit
    van het verwijderen."""

    def __init__(self, files: DocumentFiles) -> None:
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
