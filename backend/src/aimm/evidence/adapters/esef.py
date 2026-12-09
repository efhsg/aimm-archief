"""ESEF-adapter achter `ReportingSource`: GLEIF voor de identiteit, filings.xbrl.org voor de
rapportages. Beide zijn openbaar en zonder sleutel.

Identiteit zoeken doet drie requests: GLEIF op naam, GLEIF op ISIN (de ISIN-koppeling) en
het register voor alle kandidaten tegelijk (een onderneming staat daar alleen met
rapportages). De treffers van beide GLEIF-zoekvragen zijn kandidaat, één keer per LEI: zo
vindt de ISIN de onderneming ook als de naam afwijkt van de juridische naam bij GLEIF. Zonder
kandidaten vervalt de registervraag.

Rapportages vinden vraagt het register op LEI en periode. Rapportage ophalen downloadt het
xBRL-JSON-bestand van de filing (één request) en bewaart daarvan alleen `documentInfo`, de
feiten met een eenheid, de feiten met een gemapt concept en, ongewijzigd, de tekstblokken met
de EPS- en segmenttoelichting; het rapportpakket zelf niet.
"""

import hashlib
import json
from datetime import UTC, date, datetime
from functools import partial
from http.client import HTTPException
from typing import Any
from urllib.error import URLError
from urllib.parse import quote, urlencode

from aimm.evidence.adapters.eodhd import (
    Attempts,
    ResponseTooLargeError,
    Transport,
    error_kind,
    urllib_transport,
)
from aimm.evidence.contracts import (
    IdentityCandidate,
    InvalidDeliveryError,
    ReportDelivery,
    ReportingIdentifier,
    ReportingSourceUnavailableError,
    ReportReference,
)
from aimm.evidence.normalization import esef_mapped, esef_retained_block, esef_segment_block

PROVIDER = "esef"
GLEIF_URL = "https://api.gleif.org/api/v1"
FILINGS_URL = "https://filings.xbrl.org"
# GLEIF sorteert op relevantie; meer kandidaten zijn voor een keuze niet bruikbaar.
_MAX_CANDIDATES = 50
_PAGE_SIZE = 200
# Vangnet tegen een register dat steeds een volgende pagina noemt.
_MAX_PAGES = 20
_HTTP_OK = 200
# Een volledig xBRL-JSON-bestand met tekstblokken is groot (Ahold 2025: 16 MB).
_MAX_DOWNLOAD_BYTES = 200 * 1024 * 1024
_esef_transport: Transport = partial(urllib_transport, max_bytes=_MAX_DOWNLOAD_BYTES, timeout=60)


class EsefSource:
    def __init__(
        self,
        transport: Transport = _esef_transport,
        gleif_url: str = GLEIF_URL,
        filings_url: str = FILINGS_URL,
    ) -> None:
        self._transport = transport
        self._gleif = gleif_url.rstrip("/")
        self._filings = filings_url.rstrip("/")

    @property
    def provider(self) -> str:
        return PROVIDER

    def find_identity(self, name: str, isin: str) -> list[IdentityCandidate]:
        records = self._get(
            "GLEIF",
            f"{self._gleif}/lei-records",
            {"filter[fulltext]": name, "page[size]": str(_MAX_CANDIDATES)},
        ).get("data")
        linked = self._get(
            "GLEIF", f"{self._gleif}/lei-records", {"filter[isin]": isin, "page[size]": "50"}
        ).get("data")
        if not isinstance(records, list) or not isinstance(linked, list):
            raise ReportingSourceUnavailableError("onleesbaar antwoord van GLEIF")
        # Eén keer per LEI, eerst in de volgorde van de naamzoekvraag.
        found: dict[str, tuple[str, str, str, str]] = {}
        for record in [*records, *linked]:
            candidate = _candidate(record)
            if candidate is not None:
                found.setdefault(candidate[0], candidate)
        candidates = list(found.values())
        linked_leis = {_lei(record) for record in linked}
        with_reports = self._registered({lei for lei, *_ in candidates})
        return [
            IdentityCandidate(
                identifier=ReportingIdentifier(PROVIDER, lei),
                legal_name=legal_name,
                country=country,
                status=status,
                active=status == "ACTIVE/ISSUED",
                isin_linked=lei in linked_leis,
                has_reports=lei in with_reports,
            )
            for lei, legal_name, country, status in candidates
        ]

    def find_reports(
        self, identifier: ReportingIdentifier, period_from: date, period_until: date
    ) -> list[ReportReference]:
        if identifier.provider != PROVIDER:
            raise ValueError(f"Geen {PROVIDER}-identifier: {identifier.provider}")
        conditions = [
            {"name": "entity.identifier", "op": "eq", "val": identifier.code},
            {"name": "period_end", "op": "ge", "val": period_from.isoformat()},
            {"name": "period_end", "op": "le", "val": period_until.isoformat()},
        ]
        return [
            _report(item, self._filings)
            for item in self._pages(f"{self._filings}/api/filings", conditions)
        ]

    def fetch_report(self, reference: ReportReference) -> ReportDelivery:
        """De numerieke feiten van één filing; een fout geeft ReportingSourceUnavailableError
        (download) of InvalidDeliveryError (geen xBRL-JSON), elk met `request_count`."""
        if reference.data_location is None:
            raise ReportingSourceUnavailableError("het register noemt geen xBRL-JSON-bestand")
        attempts = Attempts()
        try:
            return self._report(reference, reference.data_location, attempts)
        except (ReportingSourceUnavailableError, InvalidDeliveryError) as error:
            error.request_count = attempts.count
            raise

    def _report(
        self, reference: ReportReference, location: str, attempts: Attempts
    ) -> ReportDelivery:
        fetched_at = datetime.now(UTC)
        body = self._download(location, attempts)
        try:
            document = json.loads(body)
        except ValueError:
            raise InvalidDeliveryError("geen JSON") from None
        if not isinstance(document, dict) or not isinstance(document.get("facts"), dict):
            raise InvalidDeliveryError("esef: verwacht een xBRL-JSON-object met facts")
        # Feiten zonder eenheid zijn tekst(blokken); die blijven buiten de ruwe levering. Een
        # gemapt concept blijft er ook zonder eenheid in: de normalisatie keurt dat af. Het
        # EPS- en segmenttoelichtingen blijven er ongewijzigd in voor de normalisatie.
        namespaces = _field(document, "documentInfo", "namespaces")
        facts = {
            fact_id: fact
            for fact_id, fact in document["facts"].items()
            if isinstance(dimensions := _field(fact, "dimensions"), dict)
            and (
                "unit" in dimensions
                or esef_mapped(namespaces, concept := dimensions.get("concept"))
                or esef_retained_block(namespaces, concept)
            )
        }
        entities = sorted(
            {
                entity.rpartition(":")[2]
                for fact in facts.values()
                if not esef_segment_block(namespaces, _field(fact, "dimensions", "concept"))
                and isinstance(entity := _field(fact, "dimensions", "entity"), str)
            }
        )
        payload = {"documentInfo": document.get("documentInfo"), "facts": facts}
        return ReportDelivery(
            reference=reference,
            dataset="esef",
            payload=json.dumps(payload, ensure_ascii=False),
            download_hash=hashlib.sha256(body).hexdigest(),
            fetched_at=fetched_at,
            request_count=attempts.count,
            entities=tuple(entities),
        )

    def _download(self, url: str, attempts: Attempts) -> bytes:
        try:
            status, body = attempts(lambda: self._transport(url))
        except ResponseTooLargeError:
            raise ReportingSourceUnavailableError("download te groot") from None
        except (URLError, OSError, HTTPException) as error:
            raise ReportingSourceUnavailableError(
                f"download mislukt ({error_kind(error)})"
            ) from None
        if status != _HTTP_OK:
            raise ReportingSourceUnavailableError(f"download gaf HTTP {status}")
        return body

    def _registered(self, leis: set[str]) -> set[str]:
        """De LEI's die het register kent; een onderneming staat er alleen met rapportages."""
        if not leis:
            return set()
        conditions = [{"name": "identifier", "op": "in", "val": sorted(leis)}]
        found: set[str] = set()
        for item in self._pages(f"{self._filings}/api/entities", conditions):
            identifier = _field(item, "attributes", "identifier")
            if isinstance(identifier, str):
                found.add(identifier)
        return found

    def _pages(self, url: str, conditions: list[dict[str, Any]]) -> list[Any]:
        """Alle items van een gefilterde lijst uit het register, pagina voor pagina."""
        items: list[Any] = []
        for number in range(1, _MAX_PAGES + 1):
            page = self._get(
                "het register",
                url,
                {
                    "filter": json.dumps(conditions),
                    "page[size]": str(_PAGE_SIZE),
                    "page[number]": str(number),
                },
            )
            data = page.get("data")
            if not isinstance(data, list):
                raise ReportingSourceUnavailableError("onleesbaar antwoord van het register")
            items.extend(data)
            if not _field(page, "links", "next"):
                return items
        raise ReportingSourceUnavailableError("het register gaf te veel pagina's")

    def _get(self, service: str, url: str, parameters: dict[str, str]) -> dict[str, Any]:
        try:
            status, body = Attempts()(
                lambda: self._transport(f"{url}?{urlencode(parameters, quote_via=quote)}")
            )
        except ResponseTooLargeError:
            raise ReportingSourceUnavailableError(f"{service}: antwoord te groot") from None
        except (URLError, OSError, HTTPException) as error:
            raise ReportingSourceUnavailableError(
                f"{service} niet bereikbaar ({error_kind(error)})"
            ) from None
        if status != _HTTP_OK:
            raise ReportingSourceUnavailableError(f"{service} gaf HTTP {status}")
        try:
            document = json.loads(body)
        except ValueError:
            raise ReportingSourceUnavailableError(f"onleesbaar antwoord van {service}") from None
        if not isinstance(document, dict):
            raise ReportingSourceUnavailableError(f"onleesbaar antwoord van {service}")
        return document


def _field(item: object, *path: str) -> object:
    for key in path:
        if not isinstance(item, dict):
            return None
        item = item.get(key)
    return item


def _text(item: object, *path: str) -> str:
    value = _field(item, *path)
    return value.strip() if isinstance(value, str) else ""


def _lei(record: object) -> str:
    return _text(record, "attributes", "lei").upper()


def _candidate(record: object) -> tuple[str, str, str, str] | None:
    """LEI, juridische naam, land en status; None zonder LEI."""
    lei = _lei(record)
    if not lei:
        return None
    entity = _field(record, "attributes", "entity")
    entity_status = _text(entity, "status") or "?"
    registration_status = _text(record, "attributes", "registration", "status") or "?"
    return (
        lei,
        _text(entity, "legalName", "name"),
        _text(entity, "legalAddress", "country"),
        f"{entity_status}/{registration_status}",
    )


def _report(item: object, filings_url: str) -> ReportReference:
    """Een rapportage met alle vier de gegevens; anders is het antwoord onleesbaar.

    Het xBRL-JSON-bestand en het aantal fouten zijn optioneel; zonder bestand mislukt het
    ophalen later met een reden.
    """
    try:
        source_id = _field(item, "id")
        period_end = date.fromisoformat(_text(item, "attributes", "period_end"))
        added = datetime.fromisoformat(_text(item, "attributes", "date_added"))
        package = _text(item, "attributes", "package_url")
    except ValueError:
        raise ReportingSourceUnavailableError("onleesbare rapportage in het register") from None
    if not isinstance(source_id, str) or not source_id or not package.startswith("/"):
        raise ReportingSourceUnavailableError("onleesbare rapportage in het register")
    data = _text(item, "attributes", "json_url")
    errors = _field(item, "attributes", "error_count")
    if (data and not data.startswith("/")) or not (
        errors is None or (isinstance(errors, int) and not isinstance(errors, bool))
    ):
        raise ReportingSourceUnavailableError("onleesbare rapportage in het register")
    # Het register geeft tijden zonder zone; die zijn UTC.
    registered_at = added if added.tzinfo else added.replace(tzinfo=UTC)
    return ReportReference(
        source_id,
        period_end,
        registered_at,
        f"{filings_url}{package}",
        f"{filings_url}{data}" if data else None,
        errors,
    )
