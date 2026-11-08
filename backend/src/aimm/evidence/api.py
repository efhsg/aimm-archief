"""Publieke Evidence-operaties: import plannen en vastleggen, lokaal lezen, en documenten.

De opslag wordt geïnjecteerd via de interne protocollen `_EvidenceStore` (metadata) en
`_DocumentFiles` (bestanden in de documentmap); `DocumentStorage` schrijft een bestand
zonder database, zodat Application dat buiten een open transactie doet. De leverancier
zit achter de poort `EodhdPort`; alleen het importpad (Application) roept die aan, tussen
`plan_import` en `record_import` en buiten een open transactie. De enige andere aanroep is
`search_instruments` achter `SearchPort`: een voorstel voor het aanmaakformulier, zonder opslag.
Lezen raakt de leverancier nooit.

Rapportagebron: de poort `ReportingSource` heeft per regio een adapter (eerst ESEF). Alleen
`find_reporting_identity` (zoeken op de dossierpagina en in de CLI) en later het importpad
roepen die aan; zoeken slaat niets op.

Tekstextractie (F2.8): `DocumentReader` leest de tekst van een opgeslagen bestand zonder
database; PDF's via de poort `_DocumentText` (pdftotext), tekstbestanden met
`text_passages`. Application roept dat buiten een open transactie aan, tussen
`start_extraction` en `record_extraction`.

Verwijderen (F2.4): `Evidence.delete_document` haalt passages, extractie en document weg
in de transactie van de aanroeper; `DocumentStorage.remove` verwijdert daarna, buiten die
transactie, het bestand als `Evidence.file_in_use` zegt dat geen document het nog gebruikt.
"""

import hashlib
import json
import re
import unicodedata
from collections.abc import Iterable
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import BinaryIO, Protocol
from uuid import UUID, uuid4

from iso4217 import Currency

from aimm.evidence.contracts import (
    DATASETS,
    DOCUMENT_FILENAME_MAX_LENGTH,
    DOCUMENT_MAX_BYTES,
    DOCUMENT_SOURCE_DESCRIPTION_MAX_LENGTH,
    DOCUMENT_SOURCE_TYPES,
    EXTRACTION_REASON_MAX_LENGTH,
    MAX_AGE,
    NORMALIZATION_VERSION,
    PROVIDER,
    SEARCH_QUERY_MAX_LENGTH,
    SEARCH_QUERY_MIN_LENGTH,
    Dataset,
    DatasetContent,
    DatasetStatus,
    Document,
    DocumentAdded,
    DocumentDownload,
    DocumentExtraction,
    DocumentFileUnavailableError,
    DocumentMediaType,
    DocumentNotFoundError,
    DocumentPassage,
    DocumentSourceType,
    DocumentUpload,
    ExtractedText,
    ExtractionStatus,
    Freshness,
    IdentityCandidate,
    IdentitySearch,
    ImportOutcome,
    ImportRecord,
    ImportTarget,
    InstrumentMatch,
    InvalidDeliveryError,
    InvalidDocumentError,
    InvalidSearchQueryError,
    ListingProposal,
    NormalizedFacts,
    PassageNotFoundError,
    PreparedDocument,
    ProviderRequest,
    ProviderResponse,
    ReportingIdentifier,
    ReportReference,
    SearchFailedError,
    TextExtractionError,
)
from aimm.evidence.normalization import normalize, parse_payload

_DIVIDENDS_FROM = date(2016, 1, 1)
_PRICE_YEARS = 5
_HTTP_OK = 200


class EodhdPort(Protocol):
    def fetch(self, request: ProviderRequest) -> ProviderResponse:
        """Precies één request; fouten komen terug in het antwoord, niet als uitzondering."""
        ...


class SearchPort(Protocol):
    def search(self, query: str) -> ProviderResponse:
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


class _EvidenceStore(Protocol):
    def last_import(
        self, listing_id: UUID, dataset: Dataset, *, successful: bool
    ) -> ImportRecord | None:
        """De laatste import; met `successful` alleen published/unchanged."""
        ...

    def find_delivery(
        self, listing_id: UUID, dataset: Dataset, content_hash: str
    ) -> UUID | None: ...

    def add_delivery(  # noqa: PLR0913 — de herkomstvelden blijven expliciet aan de opslaggrens
        self,
        delivery_id: UUID,
        target: ImportTarget,
        dataset: Dataset,
        *,
        content_hash: str,
        payload_json: str,
        fetched_at: datetime,
    ) -> None: ...

    def delivery_payload(self, delivery_id: UUID) -> str:
        """De opgeslagen payload als JSON-tekst."""
        ...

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

    def facts(self, delivery_id: UUID, normalization_version: int) -> NormalizedFacts: ...

    def find_document(self, security_id: UUID, sha256: str) -> Document | None: ...

    def add_document(self, document: Document, storage_ref: str) -> Document:
        """Voeg toe; bestaat dezelfde inhoud al bij dit aandeel (ook gelijktijdig
        toegevoegd), dan het bestaande document."""
        ...

    def documents(self, security_id: UUID) -> list[Document]:
        """Nieuwste eerst."""
        ...

    def document(self, security_id: UUID, document_id: UUID) -> tuple[Document, str] | None:
        """Het document met zijn opslagverwijzing, alleen als het bij dit aandeel hoort."""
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

    def delete_document(self, security_id: UUID, document_id: UUID) -> tuple[Document, str] | None:
        """Verwijder passages, extractie en document; None (en niets gewijzigd) als het
        document niet bij dit aandeel hoort. Geeft het document met zijn opslagverwijzing."""
        ...

    def file_in_use(self, sha256: str, storage_ref: str) -> bool:
        """Een document, bij welk aandeel ook, gebruikt deze inhoud of dit bestand."""
        ...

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


def provider_request(dataset: Dataset, code: str, today: date) -> ProviderRequest:
    """Het begrensde request per dataset: koersen vijf jaar, dividenden vanaf 2016."""
    if dataset == "eod":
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


# EODHD-beurscode naar MIC; alleen codes die op één beurs wijzen. `US` omvat meerdere
# Amerikaanse beurzen en ontbreekt daarom, net als elke andere code: liever leeg dan gegokt.
_EXCHANGE_MIC = {
    "AS": "XAMS",
    "BR": "XBRU",
    "PA": "XPAR",
    "LSE": "XLON",
    "XETRA": "XETR",
    "F": "XFRA",
    "STU": "XSTU",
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


def search_instruments(provider: SearchPort, raw_query: str) -> list[InstrumentMatch]:
    """Eén zoekrequest; gewone aandelen per ISIN, in volgorde van het antwoord.

    Elke leverancierscode staat één keer per ISIN; bij een dubbele treffer blijft de
    primaire, anders de eerste. Een ongeldige zoekterm doet geen request. Een fout of
    onleesbaar antwoord geeft SearchFailedError met een vaste melding. Slaat niets op.
    """
    response = provider.search(search_query(raw_query))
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
    currency = _iso_currency(text.get("Currency", ""))
    listing = ListingProposal(
        symbol=symbol,
        exchange_code=exchange,
        mic=_EXCHANGE_MIC.get(exchange.upper()),
        currency=currency,
        quote_unit=Decimal(1) if currency else None,
        provider=PROVIDER,
        provider_code=f"{symbol}.{exchange}",
        primary=item.get("isPrimary") is True,
    )
    return isin, text.get("Name", ""), listing


def _iso_currency(raw: str) -> str | None:
    """Alleen een ISO 4217-code van drie hoofdletters; `GBX` en `ZAc` niet."""
    if not re.fullmatch(r"[A-Z]{3}", raw):
        return None
    try:
        Currency(raw)
    except ValueError:
        return None
    return raw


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
    """Het type als de inhoud erbij past; anders InvalidDocumentError met de reden."""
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
    raise InvalidDocumentError("Alleen een PDF of platte tekst (UTF-8) kan worden toegevoegd.")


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
    )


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
        try:
            with self._files.open(storage_ref) as file:
                content = file.read()
        except DocumentFileUnavailableError:
            return ExtractedText(TEXT_EXTRACTOR, TEXT_EXTRACTOR_VERSION, (), _FILE_UNAVAILABLE)
        return ExtractedText(TEXT_EXTRACTOR, TEXT_EXTRACTOR_VERSION, text_passages(content))


class Evidence:
    def __init__(self, store: _EvidenceStore, files: _DocumentFiles) -> None:
        self._store = store
        self._files = files

    def find_document(self, security_id: UUID, sha256: str) -> Document | None:
        """Hetzelfde bestand bij dit aandeel, als het er al is."""
        return self._store.find_document(security_id, sha256)

    def record_document(
        self, security_id: UUID, document: PreparedDocument, storage_ref: str, now: datetime
    ) -> DocumentAdded:
        """Leg de metadata vast van een al opgeslagen bestand.

        Is hetzelfde bestand intussen bij dit aandeel toegevoegd, dan het bestaande document.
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
        )
        stored = self._store.add_document(candidate, storage_ref)
        if stored.id != candidate.id:
            return DocumentAdded(stored, created=False)
        # Een nieuw document begint direct als `bezig`; Application start de extractie.
        self.start_extraction(security_id, stored.id, now)
        return DocumentAdded(self.extraction_source(security_id, stored.id)[0], created=True)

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

    def delete_document(self, security_id: UUID, document_id: UUID) -> tuple[Document, str]:
        """Verwijder het document met zijn extractie en passages, in de transactie van de
        aanroeper; het bestand blijft staan. Geeft het document met zijn opslagverwijzing.

        Een document van een ander aandeel, of een al verwijderd document, geeft
        niet-gevonden.
        """
        removed = self._store.delete_document(security_id, document_id)
        if removed is None:
            raise DocumentNotFoundError
        return removed

    def file_in_use(self, sha256: str, storage_ref: str) -> bool:
        """Gebruikt nog een document, bij welk aandeel ook, deze inhoud of dit bestand?"""
        return self._store.file_in_use(sha256, storage_ref)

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
        """Vervang in de transactie van de aanroeper de vorige uitkomst en tekst.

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

    def passage(self, security_id: UUID, document_id: UUID, position: int) -> DocumentPassage:
        """Eén pagina of passage; een document van een ander aandeel geeft niet-gevonden."""
        self.extraction_source(security_id, document_id)
        passage = self._store.passage(security_id, document_id, position)
        if passage is None:
            raise PassageNotFoundError
        return passage

    def status(self, listing_id: UUID, dataset: Dataset, now: datetime) -> DatasetStatus:
        success = self._store.last_import(listing_id, dataset, successful=True)
        latest = self._store.last_import(listing_id, dataset, successful=False)
        failure = latest if latest is not None and latest.outcome == "failed" else None
        if success is None:
            return DatasetStatus(listing_id, dataset, "missing", None, None, failure)
        until = success.fetched_at + MAX_AGE[dataset]
        freshness: Freshness = "current" if now < until else "stale"
        return DatasetStatus(listing_id, dataset, freshness, until, success, failure)

    def statuses(self, listing_ids: Iterable[UUID], now: datetime) -> list[DatasetStatus]:
        return [
            self.status(listing_id, dataset, now)
            for listing_id in listing_ids
            for dataset in DATASETS
        ]

    def dataset(self, listing_id: UUID, dataset: Dataset, now: datetime) -> DatasetContent:
        status = self.status(listing_id, dataset, now)
        success = status.last_success
        if success is None or success.delivery_id is None:
            return DatasetContent(status, NormalizedFacts())
        version = success.normalization_version or NORMALIZATION_VERSION
        return DatasetContent(status, self._store.facts(success.delivery_id, version))

    def plan_import(
        self, target: ImportTarget, dataset: Dataset, *, force: bool, now: datetime
    ) -> ProviderRequest | None:
        """Het request voor deze import; None als de dataset actueel is en `force` ontbreekt."""
        if not force and self.status(target.listing_id, dataset, now).freshness == "current":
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
            delivery_id = self._store.find_delivery(target.listing_id, dataset, content_hash)
            if delivery_id is None:
                delivery_id = uuid4()
                self._store.add_delivery(
                    delivery_id,
                    target,
                    dataset,
                    content_hash=content_hash,
                    payload_json=_payload_json(response.body),
                    fetched_at=response.fetched_at,
                )
            if response.http_status != _HTTP_OK:
                error = error or f"HTTP {response.http_status}"
            else:
                outcome, error, fact_count = self._publish(target, dataset, delivery_id)
                version = NORMALIZATION_VERSION
        record = ImportRecord(
            id=uuid4(),
            provider=PROVIDER,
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

    def _publish(
        self, target: ImportTarget, dataset: Dataset, delivery_id: UUID
    ) -> tuple[ImportOutcome, str | None, int]:
        """Normaliseer uit de opgeslagen payload; feiten alleen voor een nieuwe levering."""
        payload = self._store.delivery_payload(delivery_id)
        try:
            facts = normalize(dataset, payload, target.currency)
        except InvalidDeliveryError as invalid:
            return "failed", f"ongeldige levering: {invalid}", 0
        if not self._store.delivery_published(delivery_id, NORMALIZATION_VERSION):
            self._store.add_facts(delivery_id, target.listing_id, NORMALIZATION_VERSION, facts)
        current = self._store.last_import(target.listing_id, dataset, successful=True)
        if current is not None and current.delivery_id == delivery_id:
            return "unchanged", None, facts.count
        return "published", None, facts.count
