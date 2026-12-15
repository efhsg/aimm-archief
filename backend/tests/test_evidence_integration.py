"""EODHD-import tegen PostgreSQL met een nep-transport dat de requests telt.

Risico's: dubbele feiten bij een gelijke payload, een mislukte import die de laatste
geldige dataset vervangt, en een leespad dat toch de leverancier aanroept.
"""

import hashlib
import json
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from multiprocessing import get_context
from unittest.mock import patch
from uuid import UUID, uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from test_esef_normalization import END, xbrl
from test_esef_normalization import fact as esef_fact
from test_evidence_normalization import fundamentals_payload
from test_sec_feiten import companyfacts
from test_sec_feiten import fact as sec_fact
from test_security_identity import AHOLD

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.application.evidence import EXTRACT_VERSIONS
from aimm.application.overzicht import overzicht
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.contracts import (
    NORMALIZATION_VERSION,
    Dataset,
    DatasetContent,
    ImportRecord,
    ImportResult,
    InvalidSnapshotError,
    NormalizedFacts,
    PendingDelivery,
    ProviderRequest,
    ProviderResponse,
    ReportImport,
)
from aimm.normalization.api import select_quarter_shares, shares_max_age
from aimm.normalization.mapping import delivery_extract, normalize
from aimm.securities.contracts import ListingInput, ProviderIdentifierInput
from aimm.sources.adapters.eodhd import EodhdClient
from aimm.sources.api import provider_request

pytestmark = pytest.mark.integration

_NOW = datetime(2026, 11, 3, 12, tzinfo=UTC)
_EOD = b'[{"date":"2026-11-02","open":1.5,"close":"12.3400","adjusted_close":12.1,"volume":10}]'


class FakeEodhd:
    """Nep-transport: antwoord per dataset, en elke request geteld."""

    def __init__(self) -> None:
        self.answers: dict[str, tuple[int, bytes]] = {
            "eod": (200, _EOD),
            "div": (200, b'[{"date":"2026-04-20","unadjustedValue":"0.52","currency":"EUR"}]'),
            "splits": (200, b"[]"),
            "fundamentals": (200, b'{"General":{"Code":"VRZN"}}'),
        }
        self.urls: list[str] = []

    def __call__(self, url: str) -> tuple[int, bytes]:
        self.urls.append(url)
        dataset = next(name for name in self.answers if f"/{name}/" in url)
        return self.answers[dataset]


@pytest.fixture
def runtime(test_database_url: str) -> Iterator[Runtime]:
    runtime = Runtime(Settings(database_url=test_database_url))
    yield runtime
    runtime.dispose()


def _security(runtime: Runtime) -> UUID:
    xams = ListingInput(
        "XAMS",
        "VRZN",
        "EUR",
        Decimal(1),
        (ProviderIdentifierInput("eodhd", "VRZN.AS", date(2026, 1, 1)),),
    )
    request = replace(AHOLD, listings=(xams,))
    return use_cases.create_security(runtime.securities, request).id


def _import(
    runtime: Runtime, fake: FakeEodhd, security_id: UUID, dataset: Dataset, *, force: bool = True
) -> ImportResult:
    return use_cases.import_eodhd(
        runtime.securities,
        runtime.normalization,
        runtime.import_lock,
        EodhdClient("synthetische-sleutel", "http://eodhd.test/api", fake),
        security_id=security_id,
        dataset=dataset,
        force=force,
        now=_NOW,
    )


def test_overzicht_benut_oudere_slotkoersen_uit_eerdere_imports(runtime: Runtime) -> None:
    effect = _security(runtime)
    fake = FakeEodhd()
    for koersen in (
        [("2016-11-02", 10), ("2016-11-03", 20), ("2021-11-02", 30)],
        [("2021-11-02", 35), ("2021-11-03", 40), ("2026-11-02", 55)],
        [("2021-11-03", 45), ("2026-11-03", 60)],
    ):
        payload = [{"date": dag, "close": koers} for dag, koers in koersen]
        fake.answers["eod"] = (200, json.dumps(payload).encode())
        _import(runtime, fake, effect, "eod")

    kaart = overzicht(runtime.dossier, effect, _NOW)
    assert [k.koers for k in kaart.koersen] == [10, 20, 35, 45, 60]
    alles = kaart.koersverandering["alles"]
    assert isinstance(alles, dict) and alles["van"] == "2016-11-02"
    assert alles["waarde"] == Decimal(5) and alles["volledig"] is False
    vijf, tien = kaart.koersverandering["5"], kaart.koersverandering["10"]
    assert isinstance(vijf, dict) and vijf["van"] == "2021-11-03"
    assert isinstance(tien, dict) and tien["van"] == "2016-11-03"


@pytest.mark.parametrize("herstel", [None, "eod", "splits"])
def test_splitsingsdekking_na_koersimport(runtime: Runtime, herstel: Dataset | None) -> None:
    effect = _security(runtime)
    fake = FakeEodhd()
    now = datetime(2026, 12, 9, 12, tzinfo=UTC)

    class Provider:
        def fetch(self, request: ProviderRequest) -> ProviderResponse:
            client = EodhdClient("test", "http://eodhd.test/api", fake)
            return replace(client.fetch(request), fetched_at=now)

    def ophalen(dataset: Dataset) -> None:
        use_cases.import_eodhd(
            runtime.securities,
            runtime.normalization,
            runtime.import_lock,
            Provider(),
            security_id=effect,
            dataset=dataset,
            force=False,
            now=now,
        )

    def koersen(tot: int) -> bytes:
        return json.dumps(
            [
                {"date": f"2026-12-{dag:02}", "close": 100 if dag < 9 else 50}
                for dag in range(7, tot + 1)
            ]
        ).encode()

    fake.answers["eod"] = (200, koersen(9))
    ophalen("eod")
    assert overzicht(runtime.dossier, effect, now).koersen_reden is None
    now = now.replace(day=10, hour=14)
    fake.answers["eod"] = (200, koersen(10))
    if herstel is None:
        ophalen("eod")
        ophalen("eod")
        assert overzicht(runtime.dossier, effect, now).koersen[-1].datum == date(2026, 12, 10)
        assert len(fake.urls) == 4 and "/splits/" in fake.urls[-1]
        return

    fake.answers["splits"] = (503, b"")
    ophalen("eod")
    beperkt = overzicht(runtime.dossier, effect, now)
    assert beperkt.slot and beperkt.slot.datum == date(2026, 12, 10)
    assert beperkt.koersen[-1].datum == date(2026, 12, 9)
    assert beperkt.koersen_reden and "mislukt" in beperkt.koersen_reden
    assert len(fake.urls) == 4

    fake.answers["splits"] = (200, b"[]")
    ophalen(herstel)
    volledig = overzicht(runtime.dossier, effect, now)
    assert volledig.koersen_reden is None and volledig.koersen[-1].datum == beperkt.slot.datum
    ophalen("eod")
    assert len(fake.urls) == 5 and "/splits/" in fake.urls[-1]

    now = now.replace(day=11, hour=16)
    fake.answers["eod"] = (200, koersen(11))
    fake.answers["splits"] = (200, b'[{"date":"2026-12-09","split":"2/0"}]')
    ophalen("eod")
    ophalen("eod")
    gebroken = overzicht(runtime.dossier, effect, now)
    assert len(fake.urls) == 7
    assert gebroken.breuken == (date(2026, 12, 9),)
    assert [k.koers for k in gebroken.koersen] == [100, 100, 50, 50, 50]
    fake.answers["splits"] = (200, b'[{"date":"2026-12-09","split":"2/1"}]')
    ophalen("splits")
    hersteld = overzicht(runtime.dossier, effect, now)
    assert not hersteld.breuken and hersteld.koersen_reden is None
    assert [k.koers for k in hersteld.koersen] == [50] * 5


def _counts(url: str) -> tuple[int, int, int, int]:
    """(imports, leveringen, koersen, kapitaalhandelingen)."""
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            row = connection.execute(
                text(
                    "SELECT (SELECT count(*) FROM evidence.imports),"
                    " (SELECT count(*) FROM evidence.deliveries),"
                    " (SELECT count(*) FROM evidence.price_observations),"
                    " (SELECT count(*) FROM evidence.capital_actions)"
                )
            ).one()
    finally:
        engine.dispose()
    return row[0], row[1], row[2], row[3]


def _resume(url: str, delivery_id: UUID) -> ImportRecord | ReportImport:
    fresh = Runtime(Settings(database_url=url))
    try:
        return use_cases.process_delivery(fresh.normalization, fresh.import_lock, delivery_id)
    finally:
        fresh.dispose()


def resume_locally(url: str, delivery_id: UUID) -> ImportRecord | ReportImport:
    """Een nieuw proces krijgt alleen de testdatabase en de sleutel van de levering."""
    with ProcessPoolExecutor(max_workers=1, mp_context=get_context("spawn")) as pool:
        return pool.submit(_resume, url, delivery_id).result()


def test_koerslevering_hervatten_zonder_leverancier(
    runtime: Runtime, test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeEodhd()
    security_id = _security(runtime)
    target = use_cases.import_target(use_cases.get_security(runtime.securities, security_id), _NOW)
    client = EodhdClient("synthetisch", "http://eodhd.test/api", fake)
    request = provider_request("eod", target.code, _NOW.date())
    with runtime.import_lock(), monkeypatch.context() as offline:
        offline.delattr("aimm.application.evidence.normalize")
        (saved,) = use_cases.collect_dataset(runtime.evidence, client, target, request)
    assert isinstance(saved, PendingDelivery)
    delivery_id = saved.record.delivery_id
    assert delivery_id is not None
    assert _counts(test_database_url) == (0, 1, 0, 0)
    record = resume_locally(test_database_url, delivery_id)
    assert isinstance(record, ImportRecord)
    assert record.outcome == "published" and record.provider_code == target.code
    assert record.content_hash == hashlib.sha256(_EOD).hexdigest()
    assert record.fetched_at == saved.record.fetched_at and record.parameters == request.parameters
    assert _counts(test_database_url) == (1, 1, 1, 0)
    assert len(fake.urls) == 1
    again = _import(runtime, fake, security_id, "eod")
    assert again.record is not None and again.record.delivery_id == delivery_id
    assert again.record.outcome == "unchanged"


def test_failed_import_keeps_the_last_valid_dataset_current(
    runtime: Runtime, test_database_url: str
) -> None:
    fake = FakeEodhd()
    security_id = _security(runtime)
    valid = _import(runtime, fake, security_id, "eod")

    fake.answers["eod"] = (200, b'[{"date":"2026-11-03","close":"kapot"}]')
    invalid = _import(runtime, fake, security_id, "eod")
    fake.answers["eod"] = (500, b"<html>storing</html>")
    unavailable = _import(runtime, fake, security_id, "eod")

    assert invalid.record is not None and invalid.record.outcome == "failed"
    assert "eod[0].close" in (invalid.record.error or "")
    assert unavailable.record is not None and "500" in (unavailable.record.error or "")
    status = unavailable.status
    assert status.last_success is not None and valid.record is not None
    assert status.last_success.id == valid.record.id
    assert status.last_failure is not None and status.last_failure.id == unavailable.record.id
    listing_id = status.listing_id
    content = use_cases.company_dataset(
        runtime.securities,
        runtime.evidence,
        security_id,
        listing_id=listing_id,
        dataset="eod",
        now=_NOW,
    )
    assert [(p.trade_date, p.close) for p in content.facts.prices] == [
        (date(2026, 11, 2), Decimal("12.3400"))
    ]
    # Beide foutieve leveringen zijn bewaard voor diagnose, zonder feiten.
    assert _counts(test_database_url) == (4, 4, 1, 0)  # inclusief de lege splitsingslijst


# --- Financiële waarnemingen uit fundamentals (F2.7-normalisatie) -----------------------

_FUNDAMENTALS = json.dumps(fundamentals_payload(["2025-12-31"], ["2025-09-30"])).encode()


def _scalar(url: str, query: str) -> object:
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            return connection.execute(text(query)).scalar_one()
    finally:
        engine.dispose()


def _financial_rows(url: str) -> int:
    count = _scalar(url, "SELECT count(*) FROM evidence.financial_observations")
    assert isinstance(count, int)
    return count


def _fundamentals(runtime: Runtime, security_id: UUID, listing_id: UUID) -> DatasetContent:
    return use_cases.company_dataset(
        runtime.securities,
        runtime.evidence,
        security_id,
        listing_id=listing_id,
        dataset="fundamentals",
        now=_NOW,
    )


def test_fundamentals_import_bewaart_financiele_waarnemingen_eenmalig(
    runtime: Runtime, test_database_url: str
) -> None:
    fake = FakeEodhd()
    fake.answers["fundamentals"] = (200, _FUNDAMENTALS)
    security_id = _security(runtime)
    expected = normalize("fundamentals", _FUNDAMENTALS.decode(), "EUR").financials

    first = _import(runtime, fake, security_id, "fundamentals")
    rows = _financial_rows(test_database_url)
    again = _import(runtime, fake, security_id, "fundamentals")
    fake.answers["fundamentals"] = (200, b'{"General":{"Code":"VRZN"},"Financials":[1]}')
    invalid = _import(runtime, fake, security_id, "fundamentals")
    requests = len(fake.urls)
    content = _fundamentals(runtime, security_id, first.status.listing_id)

    assert first.record is not None and first.record.normalization_version == NORMALIZATION_VERSION
    # 47 tot normalisatieversie 4; spec 33 bewaart ook de kwartaalschuld.
    assert first.record.fact_count == len(expected) == rows == 48
    assert ("bruto_schuld_totaal", "kwartaal") in {(f.concept, f.period_kind) for f in expected}
    assert again.record is not None and again.record.outcome == "unchanged"
    assert _financial_rows(test_database_url) == rows  # geen nieuwe rijen
    assert invalid.record is not None and invalid.record.outcome == "failed"
    assert content.facts.financials == expected  # dezelfde waarnemingen, uit de database
    assert content.status.last_success is not None
    assert content.status.last_success.delivery_id == first.record.delivery_id
    assert len(fake.urls) == requests  # lezen deed geen leveranciersrequest


def test_fundamentals_fout_na_financiele_rijen_laat_vorige_levering_staan(
    runtime: Runtime, test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeEodhd()
    fake.answers["fundamentals"] = (200, _FUNDAMENTALS)
    security_id = _security(runtime)
    previous = _import(runtime, fake, security_id, "fundamentals")
    before = (_financial_rows(test_database_url), _counts(test_database_url)[0])
    seen: list[int] = []

    def fail_after_facts(store: PostgresEvidenceStore, record: ImportRecord) -> None:
        seen.append(
            store._session.execute(  # de rijen binnen deze transactie
                text("SELECT count(*) FROM evidence.financial_observations")
            ).scalar_one()
        )
        raise RuntimeError("synthetische fout bij de importregistratie")

    monkeypatch.setattr(PostgresEvidenceStore, "add_import", fail_after_facts)
    other = fundamentals_payload(["2024-12-31"], [])
    fake.answers["fundamentals"] = (200, json.dumps(other).encode())
    with pytest.raises(RuntimeError, match="synthetische fout"):
        _import(runtime, fake, security_id, "fundamentals")
    monkeypatch.undo()

    assert seen == [before[0] + 24]  # de nieuwe rijen waren toegevoegd
    assert (_financial_rows(test_database_url), _counts(test_database_url)[0]) == before
    content = _fundamentals(runtime, security_id, previous.status.listing_id)
    assert previous.record is not None and content.status.last_success is not None
    assert content.status.last_success.delivery_id == previous.record.delivery_id
    assert {f.provider_key.isoformat() for f in content.facts.financials} == {
        "2025-12-31",
        "2025-09-30",
    }

    # Ook het uit de wachtrij halen rolt terug. De ruwe levering zelf is al gecommit.
    pending_id = _scalar(test_database_url, "SELECT delivery_id FROM evidence.pending_deliveries")
    assert isinstance(pending_id, UUID)
    resumed = use_cases.process_delivery(runtime.normalization, runtime.import_lock, pending_id)
    assert resumed.outcome == "published"
    assert _scalar(test_database_url, "SELECT count(*) FROM evidence.pending_deliveries") == 0


def test_fundamentals_van_de_hoofdnotering(runtime: Runtime) -> None:
    """Bugfix dataset-voor-elk-aandeel, regel 1: een andere `PrimaryTicker` geeft een tweede
    opvraging en die levering telt; de eigen code als `PrimaryTicker` geeft er geen."""
    own = fundamentals_payload(["2025-12-31"], [])
    primary = fundamentals_payload(["2025-12-31", "2024-12-31"], [])
    own["General"] = {"Code": "VRZN", "PrimaryTicker": "VRZNP.CO"}
    primary["General"] = {"Code": "VRZNP", "PrimaryTicker": "VRZNP.CO"}
    urls: list[str] = []

    def transport(url: str) -> tuple[int, bytes]:
        urls.append(url)
        return 200, json.dumps(primary if "/VRZNP.CO" in url else own).encode()

    def imported() -> ImportResult:
        return use_cases.import_eodhd(
            runtime.securities,
            runtime.normalization,
            runtime.import_lock,
            EodhdClient("synthetische-sleutel", "http://eodhd.test/api", transport),
            security_id=security_id,
            dataset="fundamentals",
            force=True,
            now=_NOW,
        )

    security_id = _security(runtime)
    result = imported()
    assert [url.split("?")[0].rsplit("/", 1)[1] for url in urls] == ["VRZN.AS", "VRZNP.CO"]
    record = result.status.last_success
    assert record is not None and record.provider_code == "VRZNP.CO"
    assert record.parameters["listing_code"] == "VRZN.AS"
    content = _fundamentals(runtime, security_id, result.status.listing_id)
    assert {f.provider_key.year for f in content.facts.financials} == {2024, 2025}

    own["General"] = {"Code": "VRZN", "PrimaryTicker": "VRZN.AS"}
    urls.clear()
    again = imported()
    assert len(urls) == 1
    assert again.record is not None and again.record.provider_code == "VRZN.AS"


def test_versieovergang_zonder_force_normaliseert_zonder_request(
    runtime: Runtime, test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeEodhd()
    fake.answers["fundamentals"] = (200, _FUNDAMENTALS)
    security_id = _security(runtime)
    monkeypatch.setattr("aimm.application.evidence.NORMALIZATION_VERSION", 1)
    monkeypatch.setattr("aimm.application.evidence.normalize", lambda *_: NormalizedFacts())
    old = _import(runtime, fake, security_id, "fundamentals")
    monkeypatch.undo()

    new = _import(runtime, fake, security_id, "fundamentals", force=False)
    again = _import(runtime, fake, security_id, "fundamentals", force=False)

    assert len(fake.urls) == 1  # alleen de eerste import vroeg de leverancier
    assert new.record is not None and new.record.request_count == 0
    assert old.record is not None and new.record.delivery_id == old.record.delivery_id
    assert new.status.last_success is not None
    assert new.status.last_success.normalization_version == NORMALIZATION_VERSION
    assert new.status.freshness == "current"
    assert again.record is None
    content = _fundamentals(runtime, security_id, new.status.listing_id)
    assert len(content.facts.financials) == _financial_rows(test_database_url) == 48
    assert any(
        f.concept == "bruto_schuld_totaal" and f.period_kind == "kwartaal"
        for f in content.facts.financials
    )  # de hernormalisatie maakt ook de kwartaalschuld, zonder request


def test_releasestap_slaat_afleiding_van_bestaande_leveringen_verliesvrij_op(
    runtime: Runtime, test_database_url: str
) -> None:
    """Bugfix trage-leesrequests: een levering van vóór de afleiding krijgt die bij de
    release, zonder request; het leespad leest dan precies wat de ruwe levering gaf."""
    fake = FakeEodhd()
    fake.answers["fundamentals"] = (200, _FUNDAMENTALS)
    first = _import(runtime, fake, _security(runtime), "fundamentals")
    assert first.record is not None and first.record.delivery_id is not None
    esef = xbrl(
        esef_fact("Assets", "900", END),
        esef_fact("ProfitLoss", "50"),
        esef_fact("Revenue", "100"),
        esef_fact("CostOfSales", "-60"),
        esef_fact("GrossProfit", "40"),
        esef_fact("Borrowings", "70", END),
        esef_fact("LeaseLiabilities", "5", END),
        esef_fact("ContractLiabilities", "3", END),
    )
    sec = companyfacts(Assets=[sec_fact(100)], Revenues=[sec_fact(7, start="2025-01-01")])
    payloads = {
        first.record.delivery_id: ("fundamentals", _FUNDAMENTALS.decode(), None),
        uuid4(): ("esef", esef, "F1"),
        uuid4(): ("sec", sec, None),
    }
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            for delivery_id, (dataset, payload, report_id) in payloads.items():
                if dataset == "fundamentals":
                    continue
                connection.execute(
                    text(
                        "INSERT INTO evidence.deliveries (id, provider, listing_id, "
                        "provider_code, dataset, content_hash, payload, fetched_at, report_id) "
                        "SELECT :id, :dataset, listing_id, provider_code, :dataset, :hash, "
                        "CAST(:payload AS jsonb), fetched_at, :report_id "
                        "FROM evidence.deliveries WHERE id = :fundamentals"
                    ),
                    {
                        "id": delivery_id,
                        "dataset": dataset,
                        "hash": f"{delivery_id.int:064x}",
                        "payload": payload,
                        "report_id": report_id,
                        "fundamentals": first.record.delivery_id,
                    },
                )
            # Zoals vóór deze reparatie: geen afleiding bij de levering.
            connection.execute(text("DELETE FROM evidence.delivery_extracts"))

        # Het leespad krijgt geen lezer van ruwe leveringen; alleen de normalisatiestap.
        with pytest.raises(RuntimeError), runtime.evidence() as evidence:
            evidence.renormalize_stored()
        counts = use_cases.renormalize_stored(runtime.normalization, runtime.import_lock)
        again = use_cases.renormalize_stored(runtime.normalization, runtime.import_lock)

        with Session(engine) as session:
            store = PostgresEvidenceStore(session)
            for delivery_id, (dataset, payload, report_id) in payloads.items():
                version = EXTRACT_VERSIONS[dataset]
                expected = delivery_extract(dataset, payload, report_id)
                assert store.delivery_extract(delivery_id, version) == expected
    finally:
        engine.dispose()
    assert expected.sec_filings and counts == (0, 0, 3) and again == (0, 0, 0)
    assert len(fake.urls) == 1  # alleen de import vroeg de leverancier


_KOERS_EN_DIVIDEND: tuple[Dataset, ...] = ("eod", "div")


def test_versie_5_hernormaliseert_pencedividend_en_behoudt_het_koersbereik(
    runtime: Runtime, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Een pencedividend zonder valutaveld, onder versie 4 als 27,03 GBP opgeslagen, wordt
    zonder request 0,2703 GBP; het koersbereik van een eerder snapshot blijft bestaan."""
    lse = ListingInput(
        "XLON",
        "VRZN",
        "GBP",
        Decimal("0.01"),
        (ProviderIdentifierInput("eodhd", "VRZN.LSE", date(2026, 1, 1)),),
    )
    security_id = use_cases.create_security(runtime.securities, replace(AHOLD, listings=(lse,))).id
    fake = FakeEodhd()
    fake.answers["div"] = (200, b'[{"date":"2026-08-14","unadjustedValue":"27.03"}]')
    # Versie 4 kende de koerseenheid bij een dividend zonder valuta niet.
    monkeypatch.setattr("aimm.application.evidence.NORMALIZATION_VERSION", 4)
    monkeypatch.setattr(
        "aimm.application.evidence.normalize",
        lambda dataset, payload, currency, _unit=Decimal(1): normalize(
            dataset, payload, currency, Decimal(1)
        ),
    )
    for dataset in _KOERS_EN_DIVIDEND:
        _import(runtime, fake, security_id, dataset)
    oud = use_cases.make_snapshot(
        runtime.securities, runtime.normalization, security_id, date(2026, 11, 2), _NOW
    ).snapshot
    monkeypatch.undo()
    listing = use_cases.get_security(runtime.securities, security_id).listings[0].id
    with runtime.evidence() as evidence:
        (oud_dividend,) = evidence.dataset(listing, "div", _NOW).facts.capital_actions
    assert (oud_dividend.amount, oud_dividend.currency) == (Decimal("27.03"), "GBP")

    for dataset in _KOERS_EN_DIVIDEND:
        assert _import(runtime, fake, security_id, dataset, force=False).record is not None
    assert len(fake.urls) == 3  # koersen, splitsingen en dividend
    with runtime.evidence() as evidence:
        (dividend,) = evidence.dataset(listing, "div", _NOW).facts.capital_actions
        koers = next(v for v in oud.values if v.concept == "slotkoers")
        bereik = evidence.close_range(koers, date(2026, 11, 1), date(2026, 11, 2))
    assert (dividend.amount, dividend.currency) == (Decimal("0.2703"), "GBP")
    assert bereik is not None and bereik.low.close == bereik.high.close == Decimal("12.34")


def test_drie_kwartaalstanden_behouden_hun_leveringen(runtime: Runtime) -> None:
    effect, fake = _security(runtime), FakeEodhd()
    deliveries = []
    with patch("aimm.sources.adapters.eodhd.datetime") as clock:
        clock.now.return_value = _NOW
        for quarter, count in (
            ("2025-12-31", 90),
            ("2026-03-31", 91),
            ("2026-06-30", 92),
            ("2026-09-30", 93),
            ("2026-09-30", 94),
        ):
            payload = fundamentals_payload([], [quarter])
            payload["outstandingShares"]["quarterly"]["0"]["shares"] = count
            fake.answers["fundamentals"] = (200, json.dumps(payload).encode())
            record = _import(runtime, fake, effect, "fundamentals").record
            assert record and record.delivery_id
            deliveries.append(record.delivery_id)
    listing = use_cases.get_security(runtime.securities, effect).listings[0].id
    with runtime.evidence() as evidence:
        candidates = evidence._store.share_candidates(listing, _NOW.date())
    assert len(candidates) == 5
    rows = select_quarter_shares(sorted(candidates, key=lambda c: c[0].recorded_at), _NOW.date())
    assert rows == select_quarter_shares(reversed(candidates), _NOW.date())
    assert select_quarter_shares(candidates, date(2026, 6, 30))[0][0] == deliveries[2]
    assert [(key, row.provider_key, row.value) for key, row in rows] == [
        (deliveries[4], date(2026, 9, 30), Decimal(94)),
        (deliveries[2], date(2026, 6, 30), Decimal(92)),
        (deliveries[1], date(2026, 3, 31), Decimal(91)),
    ]
    assert shares_max_age(tuple(row.provider_key for _, row in rows)) == 212
    splits = _import(runtime, fake, effect, "splits").record
    assert splits and splits.delivery_id
    selected = use_cases.prepare_selection(
        runtime.securities, runtime.normalization, effect, None, _NOW
    )
    with runtime.evidence() as evidence:
        stored = evidence.selection(selected.company_id, selected.id)
    assert stored
    assert set(stored.delivery_ids) == {
        deliveries[4],
        deliveries[2],
        deliveries[1],
        splits.delivery_id,
    }
    (stand,) = [v for v in stored.values if v.concept == "aandelen_uitstaand"]
    assert (stand.value, stand.sources[0].on_date, stand.sources[0].origin) == (
        Decimal(94),
        date(2026, 9, 30),
        str(deliveries[4]),
    )


def _import_year(runtime: Runtime, fake: FakeEodhd, effect: UUID) -> None:
    payload = fundamentals_payload(["2025-12-31"], [])
    payload["Financials"]["Balance_Sheet"]["yearly"]["2025-12-31"]["totalAssets"] = 1000
    payload["Financials"]["Income_Statement"]["yearly"]["2025-12-31"]["netIncome"] = 100
    fake.answers["fundamentals"] = (200, json.dumps(payload).encode())
    _import(runtime, fake, effect, "fundamentals")


def test_selectie_0054_met_kalender_behoudt_het_bestaande_snapshot(
    runtime: Runtime, test_database_url: str
) -> None:
    effect, fake = _security(runtime), FakeEodhd()
    _import_year(runtime, fake, effect)
    base = use_cases.prepare_selection(
        runtime.securities, runtime.normalization, effect, None, _NOW
    )
    assert base.calendar
    selected = replace(base, id=uuid4(), passages=None)
    # In 0054 stond de kalender alleen in de selectie. Beide rijen delen de sleutel.
    engine = create_engine(test_database_url)
    try:
        with Session(engine) as session, session.begin():
            store = PostgresEvidenceStore(session)
            store.add_selection(selected)
            old = store.add_snapshot(replace(selected.freeze(), calendar=None))
    finally:
        engine.dispose()
    for _ in range(2):
        made = use_cases.freeze_selection(runtime.evidence, selected.company_id, selected.id)
        assert not made.created and made.snapshot == old.snapshot
    with pytest.raises(InvalidSnapshotError), runtime.evidence() as evidence:
        evidence.freeze_selection(replace(selected, catalog_version=selected.catalog_version + 1))


def test_leeg_jaarultimo_hergebruikt_snapshot_van_voor_0054(runtime: Runtime) -> None:
    selected = use_cases.prepare_selection(
        runtime.securities, runtime.normalization, _security(runtime), None, _NOW
    )
    assert selected.year_end_closes == ()
    with runtime.evidence() as evidence:
        old = evidence.freeze_selection(
            replace(selected, id=uuid4(), year_end_closes=None, calendar=(), passages=None)
        )
    for _ in range(2):
        made = use_cases.freeze_selection(runtime.evidence, selected.company_id, selected.id)
        assert not made.created and made.snapshot == old.snapshot


@pytest.mark.parametrize("changed", ["2025-12-31", "2026-10-30"])
def test_snapshot_behoudt_koersrevisie_bij_zelfde_p0(
    runtime: Runtime, monkeypatch: pytest.MonkeyPatch, changed: str
) -> None:
    effect, fake = _security(runtime), FakeEodhd()
    _import_year(runtime, fake, effect)
    prices = [{"date": day, "close": 10} for day in ("2025-12-31", "2026-10-30", "2026-11-02")]
    fake.answers["eod"] = (200, json.dumps(prices).encode())
    old_prices = [dict(p, close=5) if p["date"] == changed else p for p in prices]
    old_facts = normalize("eod", json.dumps(old_prices), "EUR")
    with monkeypatch.context() as patch:
        patch.setattr("aimm.application.evidence.NORMALIZATION_VERSION", NORMALIZATION_VERSION - 1)
        patch.setattr("aimm.application.evidence.normalize", lambda *_: old_facts)
        old = _import(runtime, fake, effect, "eod").record
    first = use_cases.prepare_selection(
        runtime.securities, runtime.normalization, effect, None, _NOW
    )
    new = _import(runtime, fake, effect, "eod", force=False).record
    assert old and new and old.delivery_id == new.delivery_id
    second = use_cases.prepare_selection(
        runtime.securities, runtime.normalization, effect, None, _NOW
    )
    for selected, low in ((first, 5), (second, 10)):
        made = use_cases.freeze_selection(runtime.evidence, selected.company_id, selected.id)
        assert made.created
        with runtime.evidence() as evidence:
            stored = evidence.snapshot(selected.company_id, made.snapshot.id)
            close = next(v for v in stored.values if v.concept == "slotkoers")
            window = evidence.close_range(close, date(2025, 12, 30), _NOW.date())
            assert window and window.low.close == low
            end = date(2025, 12, 31)
            expected = low if changed == end.isoformat() else 10
            assert evidence.snapshot_year_end_closes(stored, (end,))[end].value == expected
