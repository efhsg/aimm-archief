"""PostgreSQL-opslag voor Evidence (schema `evidence`, zie migraties 0005 tot en met 0007).

Alles is alleen toevoegen: imports, ruwe leveringen en feiten worden nooit gewijzigd of
verwijderd (aimm_app heeft daar ook geen rechten voor). De enige uitzondering is het
brontype van een document met zijn omschrijving. De actuele dataset is de levering van de
laatste geslaagde import. De adapter commit nooit.
"""

from collections.abc import Mapping
from datetime import datetime
from typing import Any, TypeIs, get_args
from uuid import UUID

from sqlalchemy import Row, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Session
from sqlalchemy.sql.expression import bindparam

from aimm.evidence.contracts import (
    CapitalAction,
    CapitalActionKind,
    Dataset,
    Document,
    DocumentMediaType,
    DocumentSourceType,
    ImportOutcome,
    ImportRecord,
    ImportTarget,
    NormalizedFacts,
    PriceObservation,
)

_IMPORT_COLUMNS = (
    "i.id, i.provider, i.listing_id, i.provider_code, i.dataset, i.endpoint, "
    "i.endpoint_version, i.parameters, i.period_from, i.period_to, i.fetched_at, "
    "i.http_status, i.request_count, i.outcome, i.error, i.delivery_id, d.content_hash, "
    "i.fact_count, i.normalization_version"
)


def _is_dataset(value: object) -> TypeIs[Dataset]:
    return value in get_args(Dataset)


def _is_outcome(value: object) -> TypeIs[ImportOutcome]:
    return value in get_args(ImportOutcome)


def _is_kind(value: object) -> TypeIs[CapitalActionKind]:
    return value in get_args(CapitalActionKind)


def _is_media_type(value: object) -> TypeIs[DocumentMediaType]:
    return value in get_args(DocumentMediaType)


def _is_source_type(value: object) -> TypeIs[DocumentSourceType]:
    return value in get_args(DocumentSourceType)


_DOCUMENT_COLUMNS = (
    "id, security_id, filename, media_type, size_bytes, sha256, added_at, "
    "source_type, source_description"
)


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
    )


def _parameters(value: object) -> Mapping[str, str]:
    if not isinstance(value, dict):
        raise TypeError("evidence.imports.parameters is geen object")
    return {str(key): str(item) for key, item in value.items()}


def _to_import(row: Row[*tuple[Any, ...]]) -> ImportRecord:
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


class PostgresEvidenceStore:
    def __init__(self, session: Session) -> None:
        self._session = session

    def last_import(
        self, listing_id: UUID, dataset: Dataset, *, successful: bool
    ) -> ImportRecord | None:
        outcome = "AND i.outcome IN ('published', 'unchanged')" if successful else ""
        query = text(
            f"SELECT {_IMPORT_COLUMNS} FROM evidence.imports i "  # noqa: S608 — vaste tekst
            "LEFT JOIN evidence.deliveries d ON d.id = i.delivery_id "
            f"WHERE i.listing_id = :listing_id AND i.dataset = :dataset {outcome} "
            "ORDER BY i.fetched_at DESC, i.recorded_at DESC LIMIT 1"
        )
        row = self._session.execute(
            query, {"listing_id": listing_id, "dataset": dataset}
        ).one_or_none()
        return None if row is None else _to_import(row)

    def find_delivery(self, listing_id: UUID, dataset: Dataset, content_hash: str) -> UUID | None:
        query = text(
            "SELECT id FROM evidence.deliveries WHERE provider = 'eodhd' "
            "AND listing_id = :listing_id AND dataset = :dataset AND content_hash = :hash"
        )
        found: UUID | None = self._session.execute(
            query, {"listing_id": listing_id, "dataset": dataset, "hash": content_hash}
        ).scalar_one_or_none()
        return found

    def add_delivery(  # noqa: PLR0913 — de herkomstvelden blijven expliciet aan de opslaggrens
        self,
        delivery_id: UUID,
        target: ImportTarget,
        dataset: Dataset,
        *,
        content_hash: str,
        payload_json: str,
        fetched_at: datetime,
    ) -> None:
        self._session.execute(
            text(
                "INSERT INTO evidence.deliveries "
                "(id, provider, listing_id, provider_code, dataset, content_hash, payload, "
                "fetched_at) VALUES (:id, 'eodhd', :listing_id, :code, :dataset, :hash, "
                "CAST(:payload AS jsonb), :fetched_at)"
            ),
            {
                "id": delivery_id,
                "listing_id": target.listing_id,
                "code": target.code,
                "dataset": dataset,
                "hash": content_hash,
                "payload": payload_json,
                "fetched_at": fetched_at,
            },
        )

    def delivery_payload(self, delivery_id: UUID) -> str:
        # Als tekst, zodat de normalisatie getallen zelf decimaal leest (psycopg gaf floats).
        payload: str = self._session.execute(
            text("SELECT payload::text FROM evidence.deliveries WHERE id = :id"),
            {"id": delivery_id},
        ).scalar_one()
        return payload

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

    def add_import(self, record: ImportRecord) -> None:
        query = text(
            "INSERT INTO evidence.imports (id, provider, listing_id, provider_code, dataset, "
            "endpoint, endpoint_version, parameters, period_from, period_to, fetched_at, "
            "http_status, request_count, outcome, error, delivery_id, fact_count, "
            "normalization_version) VALUES (:id, :provider, :listing_id, :provider_code, "
            ":dataset, :endpoint, :endpoint_version, :parameters, :period_from, :period_to, "
            ":fetched_at, :http_status, :request_count, :outcome, :error, :delivery_id, "
            ":fact_count, :normalization_version)"
        ).bindparams(bindparam("parameters", type_=JSONB))
        self._session.execute(
            query,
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
            },
        )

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
        return NormalizedFacts(prices=prices, capital_actions=tuple(actions))

    def find_document(self, security_id: UUID, sha256: str) -> Document | None:
        row = self._session.execute(
            text(
                f"SELECT {_DOCUMENT_COLUMNS} FROM evidence.documents "  # noqa: S608 — vaste tekst
                "WHERE security_id = :security_id AND sha256 = :sha256"
            ),
            {"security_id": security_id, "sha256": sha256},
        ).one_or_none()
        return None if row is None else _to_document(row)

    def add_document(self, document: Document, storage_ref: str) -> Document:
        # Bij een gelijktijdige toevoeging wacht ON CONFLICT op de andere transactie; het
        # volgende statement ziet daarna diens document.
        row = self._session.execute(
            text(
                "INSERT INTO evidence.documents (id, security_id, filename, media_type, "  # noqa: S608 — vaste tekst
                "size_bytes, sha256, storage_ref, added_at, source_type, source_description) "
                "VALUES (:id, :security_id, :filename, :media_type, :size_bytes, :sha256, "
                ":storage_ref, :added_at, :source_type, :source_description) "
                f"ON CONFLICT (security_id, sha256) DO NOTHING RETURNING {_DOCUMENT_COLUMNS}"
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
            },
        ).one_or_none()
        if row is not None:
            return _to_document(row)
        existing = self.find_document(document.security_id, document.sha256)
        if existing is None:
            raise RuntimeError("evidence.documents: conflict zonder bestaand document")
        return existing

    def documents(self, security_id: UUID) -> list[Document]:
        rows = self._session.execute(
            text(
                f"SELECT {_DOCUMENT_COLUMNS} FROM evidence.documents "  # noqa: S608 — vaste tekst
                "WHERE security_id = :security_id ORDER BY added_at DESC, id"
            ),
            {"security_id": security_id},
        )
        return [_to_document(row) for row in rows]

    def document(self, security_id: UUID, document_id: UUID) -> tuple[Document, str] | None:
        row = self._session.execute(
            text(
                f"SELECT {_DOCUMENT_COLUMNS}, storage_ref FROM evidence.documents "  # noqa: S608
                "WHERE id = :id AND security_id = :security_id"
            ),
            {"id": document_id, "security_id": security_id},
        ).one_or_none()
        return None if row is None else (_to_document(row), row.storage_ref)

    def set_document_source(
        self,
        security_id: UUID,
        document_id: UUID,
        source_type: DocumentSourceType,
        source_description: str | None,
    ) -> Document | None:
        row = self._session.execute(
            text(
                "UPDATE evidence.documents SET source_type = :source_type, "  # noqa: S608 — vaste tekst
                "source_description = :source_description "
                f"WHERE id = :id AND security_id = :security_id RETURNING {_DOCUMENT_COLUMNS}"
            ),
            {
                "id": document_id,
                "security_id": security_id,
                "source_type": source_type,
                "source_description": source_description,
            },
        ).one_or_none()
        return None if row is None else _to_document(row)
