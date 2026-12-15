"""Splitsingen in koersreeksen, jaarstanden en nieuwe multiples."""

import json
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import cast
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from test_evidence_normalization import fundamentals_payload
from test_sec_feiten import fact

from aimm.analytics.run_contracts import Document
from aimm.analytics.run_output import _historie
from aimm.application.evidence import Evidence
from aimm.application.use_cases import Dossier, snapshot_invoer
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.api import Evidence as StoredEvidence
from aimm.evidence.contracts import (
    NORMALIZATION_VERSION,
    CapitalAction,
    CloseRangeSplitError,
    ManualObservation,
    SnapshotMade,
    SourceListings,
)
from aimm.normalization.api import dividend_years
from aimm.normalization.mapping import delivery_extract, normalize

_END = date(2021, 12, 31)
_SPLIT = date(2022, 7, 18)
_DAY = date(2022, 8, 1)
_NOW = datetime(2026, 12, 9, tzinfo=UTC)
_PRICES = normalize(
    "eod",
    """[
        {"date":"2021-12-31","close":2897.04},
        {"date":"2022-07-13","close":2227.07,"adjusted_close":111.3535},
        {"date":"2022-07-18","close":110,"adjusted_close":110},
        {"date":"2022-08-01","close":115}
    ]""",
    "USD",
)
_SPLITS = normalize("splits", '[{"date":"2022-07-18","split":"20/1"}]', "USD")


@pytest.fixture
def googl() -> tuple[Evidence, MagicMock, SourceListings]:
    listing = uuid4()
    store = MagicMock(spec=PostgresEvidenceStore)
    imports = {
        dataset: MagicMock(
            delivery_id=uuid4(),
            normalization_version=NORMALIZATION_VERSION,
            fetched_at=_NOW,
            outcome="published",
        )
        for dataset in ("eod", "splits")
    }
    store.last_import.side_effect = lambda _, dataset, **__: imports.get(dataset)
    store.facts.side_effect = lambda delivery, _: {
        imports["eod"].delivery_id: _PRICES,
        imports["splits"].delivery_id: _SPLITS,
    }[delivery]
    store.delivery_listing.return_value = listing
    store.observed_range.return_value = (None, None)
    store.latest_close.return_value = (
        imports["eod"].delivery_id,
        _PRICES.prices[-1],
        NORMALIZATION_VERSION,
    )
    store.recent_quarter_shares.return_value = ()
    store.revisions_with_close.return_value = (_PRICES.prices,)
    store.add_snapshot.side_effect = lambda snapshot: SnapshotMade(snapshot, True)
    return Evidence(store, MagicMock()), store, SourceListings(None, listing, "USD")


def test_googl_koerslijn_en_melding_zonder_splitsingsregel(
    googl: tuple[Evidence, MagicMock, SourceListings],
) -> None:
    evidence, store, listings = googl
    listing = listings.eodhd
    assert listing is not None
    summary = evidence.market_summary(listing, _NOW).prices
    close = next(row.close for row in summary.closes if row.trade_date == date(2022, 7, 13))
    assert abs(close - Decimal("111.35")) <= Decimal(".01")
    assert summary.last is not None and summary.last.close == summary.closes[-1].close == 115
    company = uuid4()
    assert "slotkoers" not in evidence.market_values(company, listings, _DAY)[2]

    previous_import = store.last_import.side_effect
    store.last_import.side_effect = lambda listing, dataset, **kwargs: (
        None if dataset == "splits" else previous_import(listing, dataset, **kwargs)
    )
    assert evidence.market_values(company, listings, _DAY)[2]["slotkoers"] == (
        "mogelijke splitsing zonder splitsingsregel op 2022-07-18"
    )
    summary = evidence.market_summary(listing, _NOW).prices
    assert summary.closes[1].close == Decimal("2227.07")


def test_ex_datum_zonder_verhouding_laat_koerswaarschuwing_staan(
    googl: tuple[Evidence, MagicMock, SourceListings],
) -> None:
    evidence, store, listings = googl
    onvolledig = normalize("splits", '[{"date":"2022-07-18","split":"20/0"}]', "USD")
    store.facts.side_effect = [_PRICES, onvolledig]
    assert "2022-07-18" in evidence.market_values(uuid4(), listings, _DAY)[2]["slotkoers"]


def test_novo_dividendjaar_op_basis_van_laatste_koersdag() -> None:
    actions = (
        CapitalAction("dividend", date(2023, 3, 24), amount=Decimal("8.15"), currency="DKK"),
        CapitalAction("dividend", date(2023, 8, 18), amount=Decimal("6"), currency="DKK"),
    )
    split = CapitalAction("split", date(2023, 9, 13), numerator=Decimal(2), denominator=Decimal(1))
    (year,) = dividend_years(actions, _NOW.date(), (split,), split.ex_date)
    assert year.year == 2023 and year.currency == "DKK" and year.amount is not None
    assert abs(year.amount - Decimal("7.08")) <= Decimal(".01")

    # Eén bedrag vóór de breuk maakt de hele jaarsom onbekend. Op de ex-datum
    # staat het dividend al op de nieuwe basis.
    breuk = CapitalAction("split", actions[1].ex_date)
    assert dividend_years(actions, _NOW.date(), (breuk, split), split.ex_date)[0].amount is None
    assert dividend_years(actions[1:], _NOW.date(), (breuk, split), split.ex_date)[0].amount == 3


@pytest.mark.parametrize("filed", ["2022-02-02", "2022-07-18", None])
def test_googl_jaarstand_en_multiples(
    googl: tuple[Evidence, MagicMock, SourceListings],
    filed: str | None,
) -> None:
    evidence, store, listings = googl
    _year_sources(store, filed)
    company = uuid4()
    doc = ManualObservation(
        uuid4(),
        company,
        "aandelen_uitstaand",
        "boekjaar",
        "2021",
        None,
        _END,
        Decimal(662_121_000),
        "aantal",
        None,
        uuid4(),
        uuid4(),
        "2021.pdf",
        "application/pdf",
        1,
        "Uit het jaarverslag",
        _NOW,
    )
    store.manual_observations.return_value = (doc,)
    snapshot = evidence.prepare_selection(company, _DAY, _NOW, listings).freeze()
    shares = tuple(v for v in snapshot.values if v.concept == doc.concept and v.on_date == _END)
    store.last_import.side_effect = AssertionError("Analyse leest de vastgelegde P0-levering")
    stored = StoredEvidence(store)
    assert stored.snapshot_year_end_closes(snapshot, (_END,))[_END].value == Decimal("2897.04")
    assert stored.snapshot_close_listings(snapshot) == (listings.eodhd,)
    analysis = snapshot_invoer(Dossier(MagicMock(), evidence, MagicMock(), MagicMock()), snapshot)
    (year,) = analysis.historie
    assert cast(Document, year["koers"])["slotkoers"] == Decimal("2897.04")
    history = _historie(
        [year],
        {"p0": 115},
        {
            "scenarios": [
                {"rol": "basis", "horizonbrug": {"operationele_leases": True, "ev_posten": None}}
            ]
        },
    )
    (result,) = cast(list[Document], history["boekjaren"])
    year_kw = cast(Document, cast(Document, result["multiples"])["kw"])
    p0_kw = cast(Document, cast(Document, history["bij_p0"])["kw"])
    assert p0_kw["status"] == "onbeschikbaar" and str(_SPLIT) in str(p0_kw["redenen"])
    if filed == "2022-02-02":
        (stand,) = shares
        assert stand.value == 662_121_000 and [s.source for s in stand.sources] == ["sec"]
        assert year_kw["status"] == "bruikbaar"
    else:
        assert not shares
        assert year_kw["status"] == "onbeschikbaar" and str(_SPLIT) in str(year_kw["redenen"])


def _year_sources(store: MagicMock, filed: str | None) -> None:
    payload = fundamentals_payload([str(_END)], [])
    payload["General"]["CIK"] = "1652044"
    payload["Financials"]["Balance_Sheet"]["yearly"][str(_END)]["totalAssets"] = 100_000
    payload["outstandingShares"]["annual"]["0"]["shares"] = 13_449_853_900
    fundamentals = json.dumps(payload).replace('"EUR"', '"USD"')
    eodhd = MagicMock(
        delivery_id=uuid4(),
        normalization_version=NORMALIZATION_VERSION,
        fetched_at=_NOW,
        provider_code="GOOGL.US",
    )
    sec = MagicMock(delivery_id=uuid4(), fact_count=1, provider_code="0001652044")
    filings = {"units": {"shares": [fact(662_121_000, end=str(_END), filed=filed)]}}
    companyfacts = json.dumps({"facts": {"us-gaap": {"CommonStockSharesOutstanding": filings}}})
    current_import, current_facts = store.last_import.side_effect, store.facts.side_effect

    def last_import(listing: object, dataset: str, **kwargs: object) -> object:
        if dataset == "fundamentals":
            return eodhd
        if dataset == "sec":
            return sec if filed is not None else None
        return current_import(listing, dataset, **kwargs)

    store.last_import.side_effect = last_import
    store.delivery_extract.side_effect = {
        eodhd.delivery_id: delivery_extract("fundamentals", fundamentals, None),
        sec.delivery_id: delivery_extract("sec", companyfacts, None),
    }.get
    store.facts.side_effect = lambda delivery, version: (
        normalize("fundamentals", fundamentals, "USD")
        if delivery == eodhd.delivery_id
        else current_facts(delivery, version)
    )


def test_koersbereik_over_splitsing_is_onbeschikbaar(
    googl: tuple[Evidence, MagicMock, SourceListings],
) -> None:
    preparation, store, listings = googl
    snapshot = preparation.prepare_selection(uuid4(), _DAY, _NOW, listings).freeze()
    evidence = StoredEvidence(store)
    close = next(v for v in snapshot.values if v.concept == "slotkoers")
    with pytest.raises(CloseRangeSplitError, match=str(_SPLIT)):
        evidence.close_range(close, date(2022, 7, 13), _DAY)
    assert evidence.close_range(close, _SPLIT, _DAY) is not None

    # Alleen een oude koers zonder revisie wordt bij meerdere mogelijke reeksen ambigu.
    old = replace(
        close, sources=(replace(close.sources[0], price_version=None, split_revision=None),)
    )
    assert evidence.close_range(old, _SPLIT, _DAY) is not None
    legacy = replace(snapshot, values=(old,), year_end_closes=None)
    assert evidence.snapshot_year_end_closes(legacy, (_END,))[_END].value == Decimal("2897.04")
    store.revisions_with_close.return_value = (_PRICES.prices, _PRICES.prices[1:])
    assert evidence.close_range(old, _SPLIT, _DAY) is None
    assert evidence.close_range(close, _SPLIT, _DAY) is not None
