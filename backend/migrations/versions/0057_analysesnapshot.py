"""Bewaar de ontbrekende analysegegevens bij hun oorspronkelijke selectie."""

import json
import logging
from dataclasses import replace
from decimal import Decimal
from uuid import UUID

import sqlalchemy as sa
from alembic import op
from sqlalchemy.orm import Session

from aimm.evidence.adapters.postgres import (
    _ANALYSIS,
    _SELECTION,
    PostgresDeliveryPayloads,
    PostgresEvidenceStore,
    _closes_json,
    _fingerprint,
    _value_json,
)
from aimm.evidence.api import close_anchor
from aimm.evidence.contracts import (
    AnalysisContext,
    DocumentActualiteit,
    InvalidDeliveryError,
    Selection,
    Snapshot,
    SnapshotSource,
    SnapshotValue,
    snapshot_boekjaren,
)
from aimm.normalization.api import market_context, normalize, select_esef, year_end_closes

revision = "0057"
down_revision = "0056"
_log = logging.getLogger(__name__)


def _historical_deliveries(session: Session, snapshot: Snapshot) -> tuple[UUID, ...]:
    """Vóór 0054 ontbrak de selectie. Sluit latere imports van dezelfde filing uit."""
    if not any(
        v.concept == "inkoop_eigen_aandelen"
        and any(s.source == "esef" and s.gross_buyback is None for s in v.sources)
        for v in snapshot.values
    ):
        return ()
    return tuple(
        session.scalars(
            sa.text("""
            SELECT DISTINCT i.delivery_id FROM evidence.imports i
            JOIN securities.listings l ON l.id=i.listing_id
            JOIN securities.securities s ON s.id=l.security_id
            WHERE s.company_id=:company AND i.dataset='esef'
            AND i.outcome IN ('published','unchanged')
            AND i.fetched_at<=:recorded AND i.recorded_at<=:recorded
        """),
            {"company": snapshot.company_id, "recorded": snapshot.recorded_at},
        )
    )


def _gross(
    session: Session, ids: tuple[UUID, ...], value: SnapshotValue, source: SnapshotSource
) -> Decimal | None:
    period = value.period
    if not period or period.kind != "boekjaar":
        return None
    # Zonder aftrek was de afzonderlijke aankooppost zelf het saldo.
    if (
        ":PaymentsToAcquireOrRedeemEntitysShares " in source.source_path
        and " - " not in source.source_path
    ):
        return source.value
    # De oude ESEF-mapping bewaarde alleen het saldo. Gebruik uitsluitend
    # één historische filing met exact dezelfde nettopost.
    deliveries = session.scalars(
        sa.text("""
        SELECT DISTINCT delivery_id FROM evidence.financial_observations
        WHERE delivery_id = ANY(:ids) AND concept='inkoop_eigen_aandelen'
        AND report_id=:report AND period_start=:start AND provider_key=:end
        AND currency=:currency AND value=:amount
    """),
        dict(
            ids=list(ids),
            report=source.origin,
            start=period.start,
            end=period.end,
            currency=value.currency,
            amount=source.value,
        ),
    ).all()
    if len(deliveries) != 1:
        return None
    payload = PostgresDeliveryPayloads(session).delivery_payload(deliveries[0])
    try:
        facts = normalize("esef", select_esef(payload), "").financials
    except InvalidDeliveryError:
        return None
    amounts = {
        f.gross_buyback
        for f in facts
        if f.concept == value.concept
        and f.period_start == period.start
        and f.provider_key == period.end
        and f.currency == value.currency
        and f.value == source.value
        and f.report_id in (None, source.origin)
    }
    return amounts.pop() if len(amounts) == 1 else None


def _source(
    session: Session, ids: tuple[UUID, ...], value: SnapshotValue, source: SnapshotSource
) -> SnapshotSource:
    if (
        value.concept == "inkoop_eigen_aandelen"
        and source.source == "esef"
        and source.gross_buyback is None
    ):
        gross = _gross(session, ids, value, source)
        if gross is None:
            _log.warning(
                "Bruto inkoop niet herleidbaar voor filing %s, %s", source.origin, value.period
            )
        return replace(source, gross_buyback=gross)
    if source.lease_outside_cfo is not None:
        return source
    # Alleen de oude opslag codeerde het type leasebewijs in de vindplaats.
    if value.concept == "leasebetalingen" and source.source == "sec":
        if "us-gaap:FinanceLeasePrincipalPayments" in source.source_path:
            return replace(source, lease_outside_cfo=True)
        if source.value == 0 and "geen tag voor financiële leases in de 10-K" in source.source_path:
            return replace(source, lease_outside_cfo=False)
    # De ESEF-mapping valideerde de IFRS-namespace al bij de oorspronkelijke import.
    if source.source == "esef" and value.concept in {"operationele_kasstroom", "leasebetalingen"}:
        return replace(source, lease_outside_cfo=True)
    return source


def _market[T: Selection | Snapshot](session: Session, item: T) -> T:  # noqa: PLR0911 — laat onbewezen revisies open
    anchor = close_anchor(item)
    if (
        not anchor
        or not anchor.on_date
        or (
            item.analysis
            and item.analysis.listing_id is not None
            and item.year_end_closes is not None
        )
    ):
        return item
    try:
        delivery = UUID(anchor.origin)
    except ValueError:
        return item
    identity = session.execute(
        sa.text("""
        SELECT d.listing_id,l.security_id FROM evidence.deliveries d
        JOIN securities.listings l ON l.id=d.listing_id
        WHERE d.id=:id AND d.dataset='eod'
    """),
        {"id": delivery},
    ).one_or_none()
    if not identity:
        return item
    store = PostgresEvidenceStore(session)
    if anchor.price_version is None:
        revisions = set(store.revisions_with_close(delivery, anchor))
        if len(revisions) != 1:
            return item
        prices = tuple(reversed(revisions.pop()))
    else:
        prices = store.facts(delivery, anchor.price_version).prices
    if not any(p.trade_date == anchor.on_date and p.close == anchor.value for p in prices):
        return item
    context = item.analysis or AnalysisContext(
        identity.security_id, DocumentActualiteit("onbekend"), {}
    )
    if context.security_id != identity.security_id or context.listing_id not in (
        None,
        identity.listing_id,
    ):
        return item
    # Alleen een versiegebonden koers onderscheidt geen splitsingen van onbekende historie.
    if anchor.split_revision and store.delivery_published(*anchor.split_revision):
        splits = store.facts(*anchor.split_revision).capital_actions
    elif anchor.split_revision is None and anchor.price_version is not None:
        splits = ()
    else:
        splits = None
        _log.warning("Splitsingshistorie ontbreekt voor %s", item.id)
    context = market_context(context, anchor.on_date, identity.listing_id, prices, splits)
    closes = item.year_end_closes
    if closes is None:
        ends = tuple(p.end for p in snapshot_boekjaren(item))
        closes = tuple(year_end_closes(anchor, prices, ends).items())
    return replace(item, analysis=context, year_end_closes=closes)


def _complete[T: Selection | Snapshot](session: Session, item: T, ids: tuple[UUID, ...]) -> T:
    item = _market(session, item)
    if close_anchor(item) and (not item.analysis or item.analysis.listing_id is None):
        _log.warning("Onbewezen historische slotkoersnotering voor %s", item.id)
    return replace(
        item,
        values=tuple(
            replace(v, sources=tuple(_source(session, ids, v, s) for s in v.sources))
            for v in item.values
        ),
    )


def backfill(session: Session) -> None:
    store = PostgresEvidenceStore(session)
    for row in session.execute(sa.text("SELECT id, company_id FROM evidence.selections")):
        selected = store.selection(row.company_id, row.id)
        if selected is None:
            continue
        updated = _complete(session, selected, selected.delivery_ids)
        if updated != selected:
            session.execute(
                sa.text("UPDATE evidence.selections SET content=CAST(:data AS jsonb) WHERE id=:id"),
                {"id": row.id, "data": _SELECTION.dump_json(updated).decode()},
            )
    for row in session.execute(sa.text("SELECT id,completeness::text FROM evidence.snapshots")):
        snapshot = store.snapshot(row.id)
        if snapshot is None:
            continue
        selection = store.selection(snapshot.company_id, row.id)
        original = snapshot
        if (
            selection
            and close_anchor(selection) == close_anchor(snapshot)
            and not snapshot.analysis
        ):
            original = replace(snapshot, analysis=selection.analysis)
        ids = selection.delivery_ids if selection else _historical_deliveries(session, snapshot)
        result = _complete(session, original, ids)
        if result == snapshot:
            continue
        data = json.loads(row.completeness)
        if result.analysis:
            data["analysis"] = _ANALYSIS.dump_python(result.analysis, mode="json")
        if result.year_end_closes is not None:
            data["year_end_closes"] = _closes_json(result.year_end_closes)
        values = [_value_json(v) for v in result.values]
        content = {
            k: v
            for k, v in data.items()
            if v or k not in {"calendar", "passages", "year_end_closes"}
        }
        session.execute(
            sa.text("""
            UPDATE evidence.snapshots SET snapshot_values=CAST(:values AS jsonb),
            completeness=CAST(:data AS jsonb),fingerprint=:fingerprint WHERE id=:id
        """),
            {
                "id": row.id,
                "values": json.dumps(values),
                "data": json.dumps(data),
                "fingerprint": _fingerprint(result, values, content),
            },
        )


def upgrade() -> None:
    op.add_column(
        "financial_observations", sa.Column("gross_buyback", sa.Numeric()), schema="evidence"
    )
    with Session(bind=op.get_bind()) as session:
        backfill(session)


def downgrade() -> None:
    raise NotImplementedError("0057 is alleen vooruit; herstel een passende back-up")
