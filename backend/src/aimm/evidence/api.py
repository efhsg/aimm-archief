"""Publieke Evidence-operaties: import plannen en vastleggen, en lokaal lezen.

De opslag wordt geïnjecteerd via het interne protocol `_EvidenceStore`. De leverancier
zit achter de poort `EodhdPort`; alleen het importpad (Application) roept die aan, tussen
`plan_import` en `record_import` en buiten een open transactie. Lezen raakt de
leverancier nooit.
"""

import hashlib
import json
from collections.abc import Iterable
from datetime import date, datetime
from typing import Protocol
from uuid import UUID, uuid4

from aimm.evidence.contracts import (
    DATASETS,
    MAX_AGE,
    NORMALIZATION_VERSION,
    PROVIDER,
    Dataset,
    DatasetContent,
    DatasetStatus,
    Freshness,
    ImportOutcome,
    ImportRecord,
    ImportTarget,
    InvalidDeliveryError,
    NormalizedFacts,
    ProviderRequest,
    ProviderResponse,
)
from aimm.evidence.normalization import normalize, parse_payload

_DIVIDENDS_FROM = date(2016, 1, 1)
_PRICE_YEARS = 5
_HTTP_OK = 200


class EodhdPort(Protocol):
    def fetch(self, request: ProviderRequest) -> ProviderResponse:
        """Precies één request; fouten komen terug in het antwoord, niet als uitzondering."""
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


class Evidence:
    def __init__(self, store: _EvidenceStore) -> None:
        self._store = store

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
