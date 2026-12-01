"""Selectie en bronregels voor marktbegrippen, met behoud van oude snapshotinhoud."""

from contextlib import nullcontext
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any
from unittest.mock import Mock
from uuid import uuid4

import pytest

from aimm.application import use_cases
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.api import Evidence
from aimm.evidence.contracts import (
    InvalidObservationError,
    ManualObservation,
    ObservationInput,
    SourceListings,
)
from aimm.evidence.market import select_market
from aimm.securities.contracts import ProviderIdentifier

P = date(2026, 11, 28)
NOW = datetime(2026, 12, 1, tzinfo=UTC)


@pytest.mark.parametrize(
    "day, currency",
    [(date(2026, 6, 30), "EUR"), (P, "USD")],
)
def test_snapshot_gebruikt_slotkoersnotering_op_peildatum(
    day: date | None, currency: str | None
) -> None:
    old, new = uuid4(), uuid4()
    security = Mock(
        company_id=uuid4(),
        listings=[
            Mock(
                id=old,
                currency="EUR",
                provider_identifiers=(
                    ProviderIdentifier(
                        uuid4(), "eodhd", "OUD.AS", date(2026, 1, 1), date(2026, 6, 30)
                    ),
                ),
            ),
            Mock(
                id=new,
                currency="USD",
                provider_identifiers=(
                    ProviderIdentifier(uuid4(), "eodhd", "NIEUW.US", date(2026, 7, 1), None),
                    ProviderIdentifier(uuid4(), "esef", "LEI", date(2026, 7, 1), None),
                ),
            ),
        ],
    )
    securities, evidence = Mock(), Mock()
    securities.get_security.return_value = security
    use_cases.make_snapshot(
        lambda: nullcontext(securities), lambda: nullcontext(evidence), uuid4(), day, NOW
    )
    evidence.make_snapshot.assert_called_once_with(
        security.company_id,
        day or NOW.date(),
        NOW,
        SourceListings(new, new, "USD"),
        SourceListings(
            new, None if currency is None else old if currency == "EUR" else new, currency
        ),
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


@pytest.mark.parametrize(
    "fields, reason",
    [({"validity": "onderneming"}, "Geldigheid"), ({"currency": "USD"}, "slotkoersvaluta")],
)
def test_ongeldige_marktwaarneming_schrijft_niets(fields: dict[str, Any], reason: str) -> None:
    store = Mock(spec=PostgresEvidenceStore)
    store.latest_close.return_value = (uuid4(), Mock(currency="EUR"))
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
