"""Bruto schuld uit de opgeslagen ESEF- en EODHD-leveringen, tot en met het snapshot."""

import json
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any
from unittest.mock import MagicMock
from uuid import UUID, uuid4

import pytest
from test_esef_normalization import fact, xbrl
from test_evidence_normalization import fundamentals_payload

from aimm.application.bootstrap import VERPLICHTING
from aimm.application.evidence import Evidence
from aimm.evidence.contracts import (
    NormalizedFacts,
    ReportImport,
    ReportReference,
    SnapshotMade,
    SourceListings,
)
from aimm.normalization.mapping import delivery_extract, esef_debt_parts, normalize

_TOTAL = "bruto_schuld_totaal"
_NOW = datetime(2026, 3, 31, tzinfo=UTC)
_END_2022 = date(2022, 12, 31)
_END_2023 = date(2023, 12, 31)
_END_2024 = date(2024, 12, 31)
_END_2025 = date(2025, 12, 31)
_LONG = "LongtermBorrowings"
_SHORT = "CurrentPortionOfLongtermBorrowings"


def _balance_facts(year: int, long_term: str, short_term: str | None) -> list[dict[str, Any]]:
    period = f"{year + 1}-01-01T00:00:00"
    return [
        fact(_LONG, long_term, period),
        fact(_SHORT, short_term, period),
        fact("Assets", "10000000000", period),
        fact("ProfitLoss", "1000000000", f"{year}-01-01T00:00:00/{period}"),
        fact("Revenue", "10000000000", f"{year}-01-01T00:00:00/{period}"),
    ]


def _stored_evidence(listing: UUID, *, supported_comparative_debt: bool) -> Evidence:
    fundamentals_id = uuid4()
    records = [
        ReportImport(
            id=uuid4(), provider="esef", dataset="esef", listing_id=listing,
            provider_code="LEI", report=ReportReference(filing, end, _NOW, "synthetisch"),
            period_from=_END_2024, period_to=_END_2025, fetched_at=_NOW, request_count=1,
            outcome="published", error=None, delivery_id=uuid4(), content_hash=None,
            download_hash=None, fact_count=0, normalization_version=None,
        )
        for filing, end in (("ouder", _END_2024), ("23718", _END_2025))
    ]  # fmt: skip
    # De oudere filing bevestigt de som van de EODHD-delen inclusief leases (4.993,6 mln).
    old_report = xbrl(*_balance_facts(2024, "3677300000", "1316300000"))
    comparative = _balance_facts(2024, "3677300000", "1010300000")
    if not supported_comparative_debt:
        comparative[:2] = [
            fact("OtherNoncurrentFinancialLiabilities", "3677300000", "2025-01-01T00:00:00"),
            fact("OtherCurrentFinancialLiabilities", "1010300000", "2025-01-01T00:00:00"),
        ]
    new_report = xbrl(
        *_balance_facts(2022, "4577000000", None),
        *_balance_facts(2023, "1397500000", "299900000"),
        *comparative,
        *_balance_facts(2025, "2709000000", "1681900000"),
    )
    # Boekjaar 2025 koppelt via een EODHD-sleutel die afwijkt van de echte balansdatum.
    keys = [_END_2022.isoformat(), _END_2023.isoformat(), _END_2024.isoformat(), "2025-12-30"]
    payload = fundamentals_payload(keys, [])
    yearly = payload["Financials"]["Balance_Sheet"]["yearly"]
    for key, (total, long_term, short_term, lease) in zip(
        keys,
        [
            ("18403000000", "4577000000", "1852000000", "11974000000"),
            ("1725400000", "1397500000", "219000000", "108900000"),
            ("4687600000", "3677300000", "1010300000", "306000000"),
            ("2709000000", "2709000000", "1681900000", ""),
        ],
        strict=True,
    ):
        yearly[key].update(
            shortLongTermDebtTotal=total,
            longTermDebt=long_term,
            shortLongTermDebt=short_term,
            capitalLeaseObligations=lease,
        )
    fundamentals = json.dumps(payload)
    deliveries = {
        records[0].delivery_id: old_report,
        records[1].delivery_id: new_report,
        fundamentals_id: fundamentals,
    }
    facts = {}
    for record in records:
        normalized = normalize("esef", deliveries[record.delivery_id], "EUR")
        facts[record.delivery_id] = NormalizedFacts(
            financials=tuple(
                replace(row, report_id=record.report.source_id) for row in normalized.financials
            )
        )
    facts[fundamentals_id] = normalize("fundamentals", fundamentals, "EUR")
    store = MagicMock()
    store.report_imports.return_value = records
    store.facts.side_effect = lambda delivery, version: facts[delivery]
    extracts = {
        r.delivery_id: delivery_extract("esef", deliveries[r.delivery_id], r.report.source_id)
        for r in records
    }
    extracts[fundamentals_id] = delivery_extract("fundamentals", fundamentals, None)
    store.delivery_extract.side_effect = lambda delivery, version: extracts[delivery]
    store.last_import.return_value = MagicMock(
        fetched_at=_NOW,
        outcome="published",
        delivery_id=fundamentals_id,
        normalization_version=None,
    )
    store.financial_candidates.return_value = ((store.last_import.return_value, _NOW),)
    store.observed_range.return_value = (_END_2023, _END_2025)
    store.manual_observations.return_value = []
    store.currency_observations.return_value = []
    store.close_candidates.return_value = ()
    store.share_candidates.return_value = ()
    store.add_snapshot.side_effect = lambda snapshot: SnapshotMade(snapshot, True)
    return Evidence(store, MagicMock(), obligations=VERPLICHTING)


@pytest.mark.parametrize(
    "supported_comparative_debt", [True, False], ids=["met-schuldwaarde", "met-andere-tags"]
)
def test_schuldtotaal_in_bevestiging_en_snapshot(supported_comparative_debt: bool) -> None:
    company, listing = uuid4(), uuid4()
    listings = SourceListings(listing, listing, "EUR")
    evidence = _stored_evidence(listing, supported_comparative_debt=supported_comparative_debt)
    state = evidence.confirmation(company, listings, _NOW)
    rows = {r.on_date: r for r in state.overview.rows if r.concept == _TOTAL}
    incomplete = rows[_END_2022]
    alone = "EUR telt zonder document"
    assert incomplete.usable and (incomplete.status, incomplete.notice) == (
        "leidend",
        f"EODHD 18403000000 {alone}",
    )
    normal, corrected, divergent = rows[_END_2024], rows[_END_2025], rows[_END_2023]
    # De leningdelen sluiten exact aan op het totaal. De aparte leases komen er één keer bij.
    assert normal.usable and normal.status == "leidend"
    assert normal.notice is not None and normal.notice.startswith(f"EODHD 4993600000 {alone}")
    assert ("ESEF 4687600000" in normal.notice) == supported_comparative_debt
    assert normal.values[0].value.observation.value == Decimal("4993600000")
    assert corrected.usable and (corrected.status, corrected.derived_value, corrected.values) == (
        "afgeleid", Decimal("4390900000"), (),
    )  # fmt: skip
    assert corrected.notice is not None
    for part in (
        "filing 23718",
        f"{_LONG} 2709000000",
        f"{_SHORT} 1681900000",
        "longTermDebt 2709000000 + shortLongTermDebt 1681900000 + capitalLeaseObligations 0",
        "= 4390900000 EUR",
        "EODHD-totaal 2709000000 EUR telt niet",
    ):
        assert part in corrected.notice
    assert divergent.usable and divergent.status == "leidend"
    assert divergent.notice == (
        f"EODHD 1725400000 {alone}; ESEF 1697400000 EUR (filing 23718) wijkt meer dan 0,5% af van "
        "EODHD-totaal 1725400000 EUR; EODHD telt"
    )

    snapshot = evidence.prepare_selection(company, _NOW.date(), _NOW, listings).freeze()
    combinations = {
        c.on_date: (c.status, c.value)
        for c in snapshot.completeness.combinations
        if c.concept == _TOTAL
    }
    assert combinations[_END_2022] == ("beschikbaar", Decimal("18403000000"))
    assert combinations[_END_2023] == ("beschikbaar", Decimal("1725400000"))
    assert combinations[_END_2024] == ("beschikbaar", Decimal("4993600000"))
    assert combinations[_END_2025] == ("beschikbaar", Decimal("4390900000"))
    (comparative,) = [v for v in snapshot.values if v.concept == _TOTAL and v.on_date == _END_2024]
    assert comparative.origin == "bevestigd" and {s.source for s in comparative.sources} == {
        "eodhd"
    }
    (taken,) = [v for v in snapshot.values if v.concept == _TOTAL and v.on_date == _END_2025]
    assert (taken.origin, taken.currency, taken.value) == ("afgeleid", "EUR", Decimal("4390900000"))
    assert [(s.source, s.origin, s.source_path, s.value) for s in taken.sources] == [
        ("esef", "23718", f"ifrs-full:{_LONG}", Decimal("2709000000")),
        ("esef", "23718", f"ifrs-full:{_SHORT}", Decimal("1681900000")),
    ]
    (without_leases,) = [
        v
        for v in snapshot.values
        if v.concept == "bruto_schuld_zonder_leases" and v.on_date == _END_2022
    ]
    assert (without_leases.origin, without_leases.value) == ("afgeleid", Decimal("6429000000"))


def test_schuldfeiten_gebruiken_de_tagvolgorde_en_tellen_nooit_strijdige_feiten() -> None:
    period = "2026-01-01T00:00:00"
    facts = [
        fact("NoncurrentPortionOfNoncurrentBorrowings", "250", period),
        fact(_LONG, "100", period),
        fact("CurrentPortionOfNoncurrentBorrowings", "20", period),
        fact(_SHORT, "10", period),
        fact("ShorttermBorrowings", "30", period),
        fact("NoncurrentLeaseLiabilities", "40", period),
        fact("CurrentLeaseLiabilities", "5", period),
        fact("Borrowings", "1000", period, segment="segment:deel"),
        fact("vrzn:Borrowings", "1000", period),
        fact("Borrowings", "200", period, "iso4217:USD"),
    ]
    value = esef_debt_parts(xbrl(*facts), "23718")[_END_2025]["EUR"]
    assert value[0] == Decimal(345)

    facts.extend(
        [
            fact("CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings", "70", period),
            fact("LeaseLiabilities", "50", period),
        ]
    )
    value = esef_debt_parts(xbrl(*facts), "23718")[_END_2025]["EUR"]
    assert value[0] == Decimal(370)

    facts.extend([fact("Borrowings", "300", period), fact("Borrowings", "300", period)])
    value = esef_debt_parts(xbrl(*facts), "23718")[_END_2025]["EUR"]
    assert value[0] == Decimal(350)

    facts.append(fact("Borrowings", "301", period))
    assert set(esef_debt_parts(xbrl(*facts), "23718")[_END_2025]) == {"USD"}
    assert esef_debt_parts(xbrl(fact(_LONG, "250", period)), "23718")[_END_2025] == {}
