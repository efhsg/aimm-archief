"""Splitsingen in koersreeksen, jaarstanden en nieuwe multiples."""

import json
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import cast
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from alembic.script import ScriptDirectory
from pydantic import TypeAdapter
from test_evidence_normalization import fundamentals_payload
from test_sec_feiten import fact
from test_tekstbegrippen import _citaat
from test_wachtende_begrippen import _document

from aimm.analytics.analyse import koersbereik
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
    DeliveryExtract,
    DocumentExtraction,
    ImportRecord,
    ManualObservation,
    NormalizedFacts,
    ReportPeriod,
    Snapshot,
    SnapshotMade,
    SourceListings,
)
from aimm.normalization.api import (
    FiscalSources,
    SelectionDocuments,
    SelectionInputs,
    dividend_years,
    quote_currency,
    year_end_closes,
)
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
    store.split_candidates.return_value = (imports["splits"],)
    store.close_candidates.return_value = (
        (
            imports["eod"].delivery_id,
            _PRICES.prices[-1],
            NORMALIZATION_VERSION,
        ),
    )
    store.share_candidates.return_value = ()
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


@pytest.mark.parametrize(
    "filed,conflict",
    [("2022-02-02", False), ("2022-07-18", False), (None, False), ("2022-07-18", True)],
)
def test_googl_jaarstand_en_multiples(
    googl: tuple[Evidence, MagicMock, SourceListings],
    filed: str | None,
    conflict: bool,
) -> None:
    evidence, store, listings = googl
    _year_sources(store, filed, conflict)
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
    snapshot = evidence.prepare_selection(
        company, _DAY, _NOW, listings, security_id=uuid4()
    ).freeze()
    shares = tuple(v for v in snapshot.values if v.concept == doc.concept and v.on_date == _END)
    store.last_import.side_effect = AssertionError("Analyse leest de vastgelegde P0-levering")
    stored = StoredEvidence(store)
    assert stored.snapshot_year_end_closes(snapshot, (_END,))[_END].value == Decimal("2897.04")
    assert snapshot.analysis and snapshot.analysis.listing_id == listings.eodhd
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


def _year_sources(store: MagicMock, filed: str | None, conflict: bool) -> None:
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
        outcome="published",
    )
    sec = MagicMock(
        outcome="published",
        fetched_at=_NOW,
        delivery_id=uuid4(),
        fact_count=1,
        provider_code="0001652044",
    )
    filings = {"units": {"shares": [fact(662_121_000, end=str(_END), filed=filed)]}}
    tags = {"CommonStockSharesOutstanding": filings}
    if conflict:
        # Een eerdere datum voor dezelfde 10-K mag de splitsing niet verbergen.
        tags["Assets"] = {"units": {"USD": [fact(100_000, end=str(_END), filed="2022-02-02")]}}
    companyfacts = json.dumps({"facts": {"us-gaap": tags}})
    current_facts = store.facts.side_effect
    store.financial_candidates.side_effect = lambda _, dataset: (
        ((eodhd, _NOW),) if dataset == "fundamentals" else ((sec, _NOW),) if filed else ()
    )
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


def test_selectie_koppelt_jaarultimo_en_citaat_aan_de_gekozen_revisies() -> None:
    listing, koers, splits, revision = uuid4(), uuid4(), uuid4(), uuid4()
    record = ImportRecord(
        uuid4(),
        "eodhd",
        listing,
        "GOOGL.US",
        "splits",
        "splits",
        None,
        {},
        None,
        None,
        _NOW,
        200,
        1,
        "published",
        None,
        splits,
        None,
        1,
        2,
    )
    old = replace(record, normalization_version=1, fetched_at=_NOW.replace(year=2025))
    facts = {(splits, 2): _SPLITS, (koers, 3): _PRICES}
    fiscal = FiscalSources(
        None,
        None,
        NormalizedFacts(),
        DeliveryExtract(year_currencies={_END: "USD"}),
        {},
        None,
        DeliveryExtract(),
    )
    observation = replace(_citaat("jaar.pdf", _END), quote="Sales outlook")
    doc = replace(
        _document(),
        id=observation.document_id,
        security_id=observation.document_security_id,
        extraction=DocumentExtraction(
            observation.document_id,
            revision,
            "gereed",
            "pdf",
            "1",
            2,
            0,
            None,
            _NOW,
            _NOW,
            revision,
            True,
        ),
    )
    documents = SelectionDocuments(
        {doc.id: doc},
        {(doc.id, 1): "Extra"},
        lambda _: ("Extra", "Sales outlook 2022"),
        (doc,),
    )
    # Het citaat over 2021 komt ook uit het tweede kwartaalbericht. Zonder die zoekperiode
    # zou het concurrerende bericht van maart winnen.
    other = replace(
        observation,
        id=uuid4(),
        document_id=uuid4(),
        period_end=date(2022, 3, 31),
        period_kind="kwartaal",
        period_label="2022-Q1",
        quote="Q1",
    )
    periods = (
        ReportPeriod("boekjaar", "2021", date(2021, 1, 1), _END),
        ReportPeriod("kwartaal", "2022-Q2", date(2022, 4, 1), date(2022, 6, 30)),
    )
    basis = fiscal.selection_basis(
        _DAY, (other, observation), {doc.id: periods}, (old, record), lambda d, v: facts[d, v]
    )
    price = _PRICES.prices[-1]
    inputs = SelectionInputs(
        company_id=observation.company_id,
        now=_NOW,
        basis=basis,
        currency=quote_currency(SourceListings(None, listing, "USD"), basis.state.calculation),
        closes=(
            (uuid4(), replace(price, trade_date=date(2022, 7, 31)), 4),
            (koers, price, 3),
            (koers, replace(price, close=Decimal(99)), 2),
        ),
        shares=(),
        market=(),
        fiscal=fiscal,
        document_dates={},
        reports=(),
        obligations={},
        listing_id=listing,
        security_id=doc.security_id,
        facts=lambda d, v: facts[d, v],
        load_documents=lambda *_: documents,
    )
    selection = inputs.select(uuid4())
    close = next(v for v in selection.values if v.concept == "slotkoers")
    assert close.value == 115 and close.sources[0].price_version == 3
    assert close.sources[0].split_revision == (splits, 2)
    assert selection.delivery_ids == (splits, koers)
    assert selection.analysis and selection.analysis.prices == _PRICES.prices
    assert selection.analysis.splits == _SPLITS.capital_actions
    assert selection.year_end_closes
    end = dict(selection.year_end_closes)[_END]
    assert (end.origin, end.value) == (str(koers), Decimal("2897.04"))
    previous = replace(_PRICES.prices[0], trade_date=date(2021, 12, 30))
    missing = replace(_PRICES.prices[0], close=None)
    assert year_end_closes(close.sources[0], (previous, missing), (_END,)) == {}
    assert selection.passages
    (citation,) = selection.passages[doc.security_id]
    assert citation.revision == revision and citation.passage.position == 2
    assert citation.quotes == ("Sales outlook",)


def test_oude_googl_koers_zonder_splitsingsrevisie_geeft_geen_bereik(
    googl: tuple[Evidence, MagicMock, SourceListings], monkeypatch: pytest.MonkeyPatch
) -> None:
    preparation, store, listings = googl
    snapshot = preparation.prepare_selection(uuid4(), _DAY, _NOW, listings).freeze()
    close = next(v for v in snapshot.values if v.concept == "slotkoers")
    anchor = replace(close.sources[0], price_version=None, split_revision=None)
    legacy = replace(
        snapshot, values=(replace(close, sources=(anchor,)),), year_end_closes=None, currency=None
    )
    store.revisions_with_close.return_value = (_PRICES.prices[1:],)
    revision = ScriptDirectory("migrations").get_revision("0057")
    assert revision
    session = MagicMock()
    identity = session.execute.return_value.one_or_none.return_value
    identity.listing_id = listings.eodhd
    identity.security_id = uuid4()
    monkeypatch.setattr(revision.module, "PostgresEvidenceStore", lambda _: store)
    restored = revision.module._market(session, legacy)
    codec = TypeAdapter(Snapshot)
    frozen = codec.validate_json(codec.dump_json(restored))
    assert frozen.analysis and frozen.analysis.listing_id == listings.eodhd
    assert {p.close for p in frozen.analysis.prices} >= {Decimal("2227.07"), Decimal(110)}
    run = MagicMock(
        presentatie=None,
        effect_id=identity.security_id,
        opgeloste_invoer={
            "herkomst": {"p0": {"verwijzing": {"snapshot": "slotkoers", "datum": str(_DAY)}}},
            "waarden": {"peildatum": {"jaar": 2022, "maand": 8, "dag": 1}},
        },
    )
    bereik, reden = koersbereik(run, frozen)
    assert bereik is None and reden and "splitsing" in reden
