"""Selectie en bronregels voor marktbegrippen, met behoud van oude snapshotinhoud."""

from collections.abc import Iterator
from contextlib import contextmanager, nullcontext
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any
from unittest.mock import Mock
from uuid import uuid4

import pytest

from aimm.application import use_cases
from aimm.application.evidence import Evidence
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.contracts import (
    CalculationCurrency,
    InvalidObservationError,
    ManualObservation,
    MarketProof,
    ObservationInput,
    SourceListings,
)
from aimm.normalization.html_text import html_table_rows
from aimm.normalization.market import dated_market_table_positions, select_market
from aimm.securities.contracts import ProviderIdentifier

P = date(2026, 11, 28)
NOW = datetime(2026, 12, 1, tzinfo=UTC)


@pytest.mark.parametrize("day", [date(2026, 6, 30), P])
def test_snapshot_gebruikt_actuele_notering_ook_voor_eerdere_peildatum(day: date) -> None:
    old, new = uuid4(), uuid4()
    security = Mock(
        company_id=uuid4(),
        listings=[
            Mock(
                id=old,
                currency="EUR",
                quote_unit=Decimal(1),
                provider_identifiers=(
                    ProviderIdentifier(
                        uuid4(), "eodhd", "OUD.AS", date(2026, 1, 1), date(2026, 6, 30)
                    ),
                ),
            ),
            Mock(
                id=new,
                currency="USD",
                quote_unit=Decimal(1),
                provider_identifiers=(
                    ProviderIdentifier(uuid4(), "eodhd", "NIEUW.US", date(2026, 7, 1), None),
                    ProviderIdentifier(uuid4(), "esef", "LEI", date(2026, 7, 1), None),
                ),
            ),
        ],
    )
    securities, evidence = Mock(), Mock()
    securities.get_security.return_value = security
    effect = uuid4()
    use_cases.make_snapshot(
        lambda: nullcontext(securities), lambda: nullcontext(evidence), effect, day, NOW
    )
    selected = evidence.prepare_selection.return_value
    evidence.selection.assert_called_once_with(selected.company_id, selected.id)
    evidence.freeze_selection.assert_called_once_with(evidence.selection.return_value)
    evidence.prepare_selection.assert_called_once_with(
        security.company_id,
        day,
        NOW,
        SourceListings(new, new, "USD"),
        security_id=effect,
    )


def market(**fields: Any) -> ManualObservation:
    return replace(
        ManualObservation(
            uuid4(),
            uuid4(),
            "risicovrije_rente",
            "boekjaar",
            "2026-11-19",
            None,
            date(2026, 11, 19),
            Decimal("0.035014"),
            "fractie",
            "EUR",
            uuid4(),
            uuid4(),
            "rente.txt",
            "text/plain",
            1,
            "ECB: exp(0,034415) - 1",
            NOW,
            validity="valuta",
        ),
        **fields,
    )


def test_selectie_op_publicatiedag_dan_vastlegmoment_en_intrekking() -> None:
    old = market(period_end=date(2026, 10, 1))
    first = market()
    last = replace(first, id=uuid4(), value=Decimal("0.04"), recorded_at=NOW + timedelta(seconds=1))
    withdrawn = replace(last, id=uuid4(), period_end=P, withdrawn_at=NOW)
    future = market(period_end=date(2026, 11, 29))
    (value,) = select_market([future, withdrawn, last, old, first], P)
    assert value.value == Decimal("0.04")
    assert value.on_date == date(2026, 11, 19)
    assert value.sources[0].document_id == first.document_id
    assert value.sources[0].reason == first.reason


def test_dagrente_hoort_bij_datumkolom_in_dezelfde_tabel() -> None:
    html = b"""
    <p>Release date: December 7, 2026</p>
    <table>
      <tr><th>Instruments</th><th>2026<br>Dec<br>3</th><th>2026<br>Dec<br>4</th></tr>
      <tr><td>10-year</td><td>5.01</td><td>5.08</td></tr>
      <tr><td>10-year</td><td>5.08</td><td>5.01</td></tr>
    </table>
    <table><tr><td>10-year</td><td>5.08</td><td>5.01</td></tr></table>
    """
    tables = html_table_rows(html, None)
    proof = MarketProof("5.01", "10-year", "2026 Dec 4", "procent_naar_fractie", date(2026, 12, 4))
    # Passage 1 is de releasedatum, passage 2 de eerste tabel (documentketen 3).
    assert dated_market_table_positions(tables, proof) == {2}
    assert not dated_market_table_positions(
        tables, replace(proof, observation_date=date(2026, 12, 7))
    )


@pytest.mark.parametrize(
    "fields, reason",
    # Zonder boekjaar uit ESEF of EODHD is de rekenvaluta onbekend.
    [({"validity": "onderneming"}, "Geldigheid"), ({}, "Rekenvaluta onbekend")],
)
def test_ongeldige_marktwaarneming_schrijft_niets(fields: dict[str, Any], reason: str) -> None:
    store = Mock(spec=PostgresEvidenceStore)
    store.financial_candidates.return_value = ()
    store.close_candidates.return_value = (
        (uuid4(), Mock(currency="EUR", trade_date=NOW.date()), 1),
    )
    evidence = Evidence(store, Mock())
    observation = ObservationInput(
        "risicovrije_rente",
        "2026-11-19",
        "0.03",
        None,
        uuid4(),
        1,
        "Bron en berekening",
        validity="valuta",
    )
    with pytest.raises(InvalidObservationError, match=reason):
        evidence.record_observation(
            uuid4(),
            uuid4(),
            replace(observation, **fields),
            NOW,
            SourceListings(None, uuid4(), "EUR"),
        )
    store.add_observation.assert_not_called()
    store.share_document.assert_not_called()


@pytest.mark.parametrize("concept", ["erp", "ongeleverde_sectorbeta", "netto_omzet"])
@pytest.mark.parametrize("rollback", [False, True])
def test_handmatige_lock_omsluit_transactie(concept: str, rollback: bool) -> None:
    company = uuid4()
    # De opgeloste EODHD-notering is USD; de rekenvaluta uit ESEF is EUR (spec 11).
    security = Mock(
        company_id=company,
        listings=(
            Mock(currency="EUR", provider_identifiers=()),
            Mock(
                currency="USD",
                quote_unit=Decimal(1),
                provider_identifiers=(
                    ProviderIdentifier(uuid4(), "eodhd", "PROEF.AS", date(2026, 1, 1), None),
                ),
            ),
        ),
    )
    securities, evidence = Mock(), Mock()
    securities.get_security.return_value = security
    evidence.calculation_currency.return_value = CalculationCurrency("EUR", "2025")
    events: list[str] = []
    locked = False
    expected_scope = f"{company}|{concept}" if concept == "ongeleverde_sectorbeta" else "EUR|erp"

    @contextmanager
    def lock(scope: str) -> Iterator[None]:
        nonlocal locked
        assert scope == expected_scope and not locked
        events.append("lock")
        locked = True
        try:
            yield
        finally:
            events.append("unlock")
            locked = False

    @contextmanager
    def transaction() -> Iterator[Any]:
        if concept != "netto_omzet" and not locked:
            events.append("rekenvaluta")  # alleen lezen, vóór de lock
            yield evidence
            return
        assert locked == (concept != "netto_omzet")
        events.append("begin")
        try:
            yield evidence
            if rollback:
                raise ValueError("commit afgebroken")
            events.append("commit")
        except ValueError:
            events.append("rollback")
            raise

    def record() -> None:
        use_cases.record_observation(
            lambda: nullcontext(securities),
            transaction,
            uuid4(),
            ObservationInput(concept, "2026-11-19", "0.0463", None, uuid4(), 1, "Bron"),
            NOW,
            marktbegrip_lock=lock,
        )

    if rollback:
        with pytest.raises(ValueError, match="commit afgebroken"):
            record()
    else:
        record()
    transaction_events = ["begin", "rollback" if rollback else "commit"]
    assert events == (
        transaction_events
        if concept == "netto_omzet"
        else ["rekenvaluta", "lock", *transaction_events, "unlock"]
    )
    assert not locked
