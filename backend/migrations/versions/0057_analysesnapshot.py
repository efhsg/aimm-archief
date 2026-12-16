"""Bewaar de ontbrekende analysegegevens bij hun oorspronkelijke selectie."""

import json
import logging
from dataclasses import replace
from datetime import date, datetime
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
    FiscalPeriod,
    InvalidDeliveryError,
    SecFilings,
    Selection,
    Snapshot,
    SnapshotSource,
    SnapshotValue,
    snapshot_boekjaren,
)
from aimm.lokale_tijd import LOKALE_ZONE
from aimm.normalization.api import (
    delivery_extract,
    market_context,
    normalize,
    sec_financials,
    select_esef,
    year_end_closes,
)

revision = "0057"
down_revision = "0056"
_log = logging.getLogger(__name__)


def _registration(raw: str | None) -> date | None:
    if not raw:
        return None
    try:
        registered = datetime.fromisoformat(raw)
    except ValueError:
        return None
    return registered.astimezone(LOKALE_ZONE).date() if registered.tzinfo else None


def _revision(
    session: Session,
    item: Selection | Snapshot,
    ids: tuple[UUID, ...] | None,
    value: SnapshotValue,
    source: SnapshotSource,
) -> tuple[UUID | None, date | None]:
    period = value.period
    if not period or period.kind != "boekjaar":
        return None, None
    # Vóór 0054 ontbrak de selectie. Zoek dan alleen binnen de destijds bekende
    # revisies van de onderneming. Een latere import mag ook geen datum leveren.
    rows = session.execute(
        sa.text("""
            SELECT DISTINCT f.delivery_id, i.parameters->>'registered_at' AS registration
            FROM evidence.financial_observations f
            JOIN securities.listings l ON l.id=f.listing_id
            JOIN securities.securities s ON s.id=l.security_id
            LEFT JOIN evidence.imports i ON i.delivery_id=f.delivery_id
                AND i.normalization_version=f.normalization_version
                AND i.dataset='esef' AND i.outcome IN ('published','unchanged')
                AND i.parameters->>'source_id'=:report
                AND i.fetched_at<=:recorded AND i.recorded_at<=:recorded
            WHERE s.company_id=:company AND f.report_id=:report
            AND f.concept=:concept AND f.period_kind='boekjaar'
            AND f.period_start=:start AND f.provider_key=:end
            AND f.currency=:currency AND f.value=:amount
            AND (f.delivery_id=ANY(:ids) OR (:legacy AND i.id IS NOT NULL))
        """),
        dict(
            ids=list(ids or ()),
            legacy=ids is None,
            company=item.company_id,
            recorded=item.recorded_at,
            concept=value.concept,
            report=source.origin,
            start=period.start,
            end=period.end,
            currency=value.currency,
            amount=source.value,
        ),
    ).all()
    if len({r.delivery_id for r in rows}) != 1:
        return None, None
    dates = {_registration(r.registration) for r in rows}
    return rows[0].delivery_id, dates.pop() if len(dates) == 1 else None


def _gross(
    session: Session, delivery: UUID | None, value: SnapshotValue, source: SnapshotSource
) -> Decimal | None:
    period = value.period
    if not period or period.kind != "boekjaar":
        return None
    if delivery is None:
        # Zonder aftrek was de afzonderlijke aankooppost zelf het saldo.
        if (
            ":PaymentsToAcquireOrRedeemEntitysShares " in source.source_path
            and " - " not in source.source_path
        ):
            return source.value
        return None
    payload = PostgresDeliveryPayloads(session).delivery_payload(delivery)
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


def _company_facts(
    session: Session, item: Selection | Snapshot, ids: tuple[UUID, ...] | None, origin: str
) -> SecFilings:
    # SEC bewaart de levering zelf als oorsprong, ook vóór de selectietabel.
    try:
        delivery = UUID(origin)
    except ValueError:
        return {}
    if ids is not None and delivery not in ids:
        return {}
    payload = session.scalar(
        sa.text("""
            SELECT d.payload::text FROM evidence.deliveries d
            JOIN securities.listings l ON l.id=d.listing_id
            JOIN securities.securities s ON s.id=l.security_id
            WHERE d.id=:delivery AND d.dataset='sec' AND s.company_id=:company
        """),
        {"delivery": delivery, "company": item.company_id},
    )
    return delivery_extract("sec", payload, None).sec_filings if payload else {}


def _sec_lease(
    item: Selection | Snapshot, value: SnapshotValue, source: SnapshotSource, filings: SecFilings
) -> SnapshotSource:
    period = value.period
    if not period or period.kind != "boekjaar" or not filings:
        return source
    year = next(
        (y for y in item.calendar or () if y.period == period),
        FiscalPeriod("boekjaar", period.label, period.start, period.end, ""),
    )
    # De oude vindplaats bevat het 10-K-nummer en de precieze feitperiode.
    # Gebruik dezelfde jaarselectie als bij de oorspronkelijke normalisatie.
    for fact in sec_financials(filings, year, year.eodhd_key or year.end, value.currency):
        if (
            fact.concept == value.concept
            and fact.source_path == source.source_path
            and fact.value == source.value
            and fact.currency == value.currency
            and source.lease_outside_cfo in (None, fact.lease_outside_cfo)
        ):
            days = {day for day, accession in filings if accession == fact.report_id}
            if len(days) == 1:
                return replace(
                    source, available_on=days.pop(), lease_outside_cfo=fact.lease_outside_cfo
                )
    return source


def _source(
    session: Session,
    item: Selection | Snapshot,
    ids: tuple[UUID, ...] | None,
    value: SnapshotValue,
    source: SnapshotSource,
) -> SnapshotSource:
    buyback = value.concept == "inkoop_eigen_aandelen"
    lease = value.concept in {"operationele_kasstroom", "leasebetalingen"}
    if (
        source.source == "esef"
        and (buyback or lease)
        and (source.available_on is None or (buyback and source.gross_buyback is None))
    ):
        delivery, day = _revision(session, item, ids, value, source)
        if buyback:
            gross = _gross(session, delivery, value, source)
            if gross is None or source.gross_buyback not in (None, gross):
                _log.warning(
                    "Bruto inkoop niet herleidbaar voor filing %s, %s", source.origin, value.period
                )
                return source
            source = replace(source, gross_buyback=gross)
        if source.available_on is None:
            if day is None:
                _log.warning(
                    "Registratiedag ontbreekt voor %s, %s, %s",
                    source.origin,
                    value.concept,
                    value.period,
                )
            source = replace(source, available_on=day)
    if source.lease_outside_cfo is not None:
        return source
    # Alleen de oude opslag codeerde het type leasebewijs in de vindplaats.
    if value.concept == "leasebetalingen" and source.source == "sec":
        if "us-gaap:FinanceLeasePrincipalPayments" in source.source_path:
            return replace(source, lease_outside_cfo=True)
        if source.value == 0 and "geen tag voor financiële leases in de 10-K" in source.source_path:
            return replace(source, lease_outside_cfo=False)
    # De ESEF-mapping valideerde de IFRS-namespace al bij de oorspronkelijke import.
    if source.source == "esef" and lease:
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


def _complete[T: Selection | Snapshot](
    session: Session, item: T, ids: tuple[UUID, ...] | None
) -> T:
    item = _market(session, item)
    if close_anchor(item) and (not item.analysis or item.analysis.listing_id is None):
        _log.warning("Onbewezen historische slotkoersnotering voor %s", item.id)
    filings: dict[str, SecFilings] = {}

    def complete(value: SnapshotValue, source: SnapshotSource) -> SnapshotSource:
        if (
            source.source == "sec"
            and source.available_on is None
            and value.concept in {"leasebetalingen", "leaseaflossingen"}
        ):
            if source.origin not in filings:
                filings[source.origin] = _company_facts(session, item, ids, source.origin)
            restored = _sec_lease(item, value, source, filings[source.origin])
            if restored.available_on is None:
                _log.warning(
                    "Indieningsdag van SEC-leasebewijs ontbreekt voor %s, %s",
                    source.origin,
                    value.period,
                )
            return restored
        return _source(session, item, ids, value, source)

    return replace(
        item,
        values=tuple(
            replace(v, sources=tuple(complete(v, s) for s in v.sources)) for v in item.values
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
        ids = selection.delivery_ids if selection else None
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
