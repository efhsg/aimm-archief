"""EODHD-import tegen PostgreSQL met een nep-transport dat de requests telt.

Risico's: dubbele feiten bij een gelijke payload, een mislukte import die de laatste
geldige dataset vervangt, en een leespad dat toch de leverancier aanroept.
"""

import json
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from test_evidence_normalization import fundamentals_payload
from test_security_identity import AHOLD

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.contracts import (
    NORMALIZATION_VERSION,
    Dataset,
    DatasetContent,
    DividendYear,
    ImportBusyError,
    ImportRecord,
    ImportResult,
    NormalizedFacts,
    SnapshotSource,
    SnapshotValue,
)
from aimm.evidence.normalization import normalize
from aimm.securities.contracts import ListingInput, ProviderIdentifierInput

pytestmark = pytest.mark.integration

_NOW = datetime(2026, 11, 3, 12, tzinfo=UTC)
_EOD = b'[{"date":"2026-11-02","open":1.5,"close":"12.3400","adjusted_close":12.1,"volume":10}]'

_SEARCH_ANSWER = (
    b'[{"Code":"VRZN","Exchange":"AS","Type":"Common Stock","ISIN":"NL000VRZN004",'
    b'"Currency":"EUR","isPrimary":true}]'
)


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
        runtime.evidence,
        runtime.import_lock,
        EodhdClient("synthetische-sleutel", "http://eodhd.test/api", fake),
        security_id=security_id,
        dataset=dataset,
        force=force,
        now=_NOW,
    )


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


def test_equal_payload_registers_a_check_without_new_facts(
    runtime: Runtime, test_database_url: str
) -> None:
    fake = FakeEodhd()
    security_id = _security(runtime)

    first = _import(runtime, fake, security_id, "eod")
    skipped = _import(runtime, fake, security_id, "eod", force=False)
    second = _import(runtime, fake, security_id, "eod")

    assert first.record is not None and first.record.outcome == "published"
    assert skipped.record is None and skipped.status.freshness == "current"
    assert second.record is not None and second.record.outcome == "unchanged"
    assert second.record.delivery_id == first.record.delivery_id
    assert second.record.fact_count == 1
    assert len(fake.urls) == 2  # de overgeslagen import deed geen request
    assert _counts(test_database_url) == (2, 1, 1, 0)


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
    assert _counts(test_database_url) == (3, 3, 1, 0)


def test_reading_company_data_makes_no_provider_requests(runtime: Runtime) -> None:
    fake = FakeEodhd()
    security_id = _security(runtime)
    for dataset in ("eod", "div", "splits", "fundamentals"):
        _import(runtime, fake, security_id, dataset)
    assert len(fake.urls) == 4
    assert all("api_token=synthetische-sleutel" in url for url in fake.urls)

    statuses = use_cases.company_data(runtime.securities, runtime.evidence, security_id, _NOW)
    later = _NOW + timedelta(days=60)  # alles verouderd: lezen importeert toch niet
    stale = use_cases.company_data(runtime.securities, runtime.evidence, security_id, later)
    contents = [
        use_cases.company_dataset(
            runtime.securities,
            runtime.evidence,
            security_id,
            listing_id=status.listing_id,
            dataset=status.dataset,
            now=later,
        )
        for status in statuses
    ]
    summary = use_cases.market_summary(
        runtime.securities,
        runtime.evidence,
        security_id,
        listing_id=statuses[0].listing_id,
        now=later,
    )

    assert len(fake.urls) == 4
    assert summary.prices.status.freshness == "stale"
    assert summary.prices.last is not None
    assert len(summary.prices.closes) == 1
    # `later` valt in 2027: 2026 is dan een volledig kalenderjaar.
    assert summary.dividends.years == (DividendYear(2026, "EUR", Decimal("0.52")),)
    assert summary.dividends.latest is not None
    assert summary.dividends.latest.amount == Decimal("0.52")
    assert [s.freshness for s in statuses] == ["current"] * 4
    assert [s.freshness for s in stale] == ["stale"] * 4
    assert [c.facts.count for c in contents] == [1, 1, 0, 0]
    dividend = contents[1].facts.capital_actions[0]
    assert (dividend.amount, dividend.currency) == (Decimal("0.52"), "EUR")
    for status in statuses:
        assert status.last_success is not None
        assert "api_token" not in status.last_success.parameters


def test_only_one_import_at_a_time(runtime: Runtime) -> None:
    fake = FakeEodhd()
    security_id = _security(runtime)
    with runtime.import_lock(), pytest.raises(ImportBusyError):
        _import(runtime, fake, security_id, "eod")
    assert fake.urls == []
    assert _import(runtime, fake, security_id, "eod").record is not None


def test_with_search_configured_only_a_search_reaches_the_provider(
    test_database_url: str, tmp_path: Path
) -> None:
    """De API heeft de sleutel voor zoeken; lezen, dossier en documenten doen toch geen request,
    en een zoekopdracht slaat niets op."""
    fake = FakeEodhd()
    fake.answers["search"] = (200, _SEARCH_ANSWER)
    (tmp_path / "docs").mkdir()
    runtime = Runtime(
        Settings(database_url=test_database_url, documents_dir=tmp_path / "docs"),
        search=EodhdClient("synthetische-sleutel", "http://eodhd.test/api", fake),
    )
    key = "e" * 64
    auth = AuthSettings(api_key=SecretStr(key), web_origin="http://aimm-test.localhost:8504")
    client = TestClient(build_app(runtime, auth), headers={"Authorization": f"Bearer {key}"})
    try:
        security_id = _security(runtime)
        path = f"/api/v1/securities/{security_id}"
        listing_id = client.get(path).json()["listings"][0]["id"]
        assert client.get(f"{path}/company-data").status_code == 200
        dataset = client.get(f"{path}/listings/{listing_id}/company-data/eod")
        assert dataset.status_code == 200
        summary = client.get(f"{path}/listings/{listing_id}/market-summary")
        assert summary.status_code == 200
        assert summary.json()["prices"]["last"] is None
        added = client.post(
            f"{path}/documents",
            params={
                "filename": "notulen.txt",
                "source_type": "overig",
                "source_description": "Notulen",
            },
            content=b"synthetisch",
            headers={"Content-Type": "text/plain"},
        )
        assert added.status_code == 201
        assert client.get(f"{path}/documents").status_code == 200
        assert fake.urls == []
        before = (_counts(test_database_url), client.get("/api/v1/securities").json())

        found = client.get("/api/v1/securities/search", params={"q": "VRZN"})

        assert found.status_code == 200
        assert found.json()["matches"][0]["listings"][0]["provider_code"] == "VRZN.AS"
        assert len(fake.urls) == 1
        assert (_counts(test_database_url), client.get("/api/v1/securities").json()) == before
    finally:
        runtime.dispose()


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
    assert first.record.fact_count == len(expected) == rows == 47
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


def test_versieovergang_zonder_force_normaliseert_zonder_request(
    runtime: Runtime, test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeEodhd()
    fake.answers["fundamentals"] = (200, _FUNDAMENTALS)
    security_id = _security(runtime)
    monkeypatch.setattr("aimm.evidence.api.NORMALIZATION_VERSION", 1)
    monkeypatch.setattr("aimm.evidence.api.normalize", lambda *_: NormalizedFacts())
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
    assert len(content.facts.financials) == _financial_rows(test_database_url) == 47


def test_versieovergang_bij_verouderde_dataset_overleeft_mislukt_request(
    runtime: Runtime, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Een verouderde levering onder een oude versie wordt eerst opnieuw genormaliseerd;
    een mislukt request daarna laat de nieuwe versie staan."""
    fake = FakeEodhd()
    fake.answers["fundamentals"] = (200, _FUNDAMENTALS)
    security_id = _security(runtime)
    monkeypatch.setattr("aimm.evidence.api.NORMALIZATION_VERSION", 1)
    monkeypatch.setattr("aimm.evidence.api.normalize", lambda *_: NormalizedFacts())
    old = _import(runtime, fake, security_id, "fundamentals")
    monkeypatch.undo()
    fake.answers["fundamentals"] = (500, b"")

    stale = use_cases.import_eodhd(
        runtime.securities,
        runtime.evidence,
        runtime.import_lock,
        EodhdClient("synthetische-sleutel", "http://eodhd.test/api", fake),
        security_id=security_id,
        dataset="fundamentals",
        force=False,
        now=datetime.now(UTC) + timedelta(days=31),
    )

    assert len(fake.urls) == 2  # de dataset was verouderd: één nieuw request, dat mislukte
    assert stale.record is not None and stale.record.outcome == "failed"
    success = stale.status.last_success
    assert old.record is not None and success is not None
    assert success.delivery_id == old.record.delivery_id and success.request_count == 0
    assert success.normalization_version == NORMALIZATION_VERSION


def test_opgeslagen_levering_van_31_dagen_normaliseert_zonder_request(
    runtime: Runtime, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`renormalize_eodhd` gebruikt alleen de opgeslagen levering, ook als die verouderd is."""
    fake = FakeEodhd()
    fake.answers["fundamentals"] = (200, _FUNDAMENTALS)
    security_id = _security(runtime)
    monkeypatch.setattr("aimm.evidence.api.NORMALIZATION_VERSION", 1)
    monkeypatch.setattr("aimm.evidence.api.normalize", lambda *_: NormalizedFacts())
    old = _import(runtime, fake, security_id, "fundamentals")
    monkeypatch.undo()

    def renormalize() -> ImportResult:
        return use_cases.renormalize_eodhd(
            runtime.securities,
            runtime.evidence,
            runtime.import_lock,
            security_id=security_id,
            dataset="fundamentals",
            now=datetime.now(UTC) + timedelta(days=31),
        )

    new = renormalize()
    again = renormalize()

    assert len(fake.urls) == 1  # alleen de oorspronkelijke import
    assert old.record is not None and new.record is not None
    assert new.record.delivery_id == old.record.delivery_id and new.record.request_count == 0
    assert new.record.normalization_version == NORMALIZATION_VERSION
    assert new.record.fact_count > 0 and new.status.freshness == "stale"
    assert again.record is None  # al onder de huidige versie: niets te doen


def test_fundamentals_versieovergang_normaliseert_dezelfde_levering_opnieuw(
    runtime: Runtime, test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeEodhd()
    fake.answers["fundamentals"] = (200, _FUNDAMENTALS)
    security_id = _security(runtime)
    # Versie 1 leverde voor fundamentals geen feiten.
    monkeypatch.setattr("aimm.evidence.api.NORMALIZATION_VERSION", 1)
    monkeypatch.setattr("aimm.evidence.api.normalize", lambda *_: NormalizedFacts())
    old = _import(runtime, fake, security_id, "fundamentals")
    monkeypatch.undo()

    new = _import(runtime, fake, security_id, "fundamentals")
    rows = _financial_rows(test_database_url)
    again = _import(runtime, fake, security_id, "fundamentals")

    assert old.record is not None and old.record.normalization_version == 1
    assert new.record is not None and new.record.normalization_version == NORMALIZATION_VERSION
    assert new.record.delivery_id == old.record.delivery_id
    assert rows == 47
    assert _financial_rows(test_database_url) == rows  # tweede import onder versie 2: niets
    assert again.record is not None and again.record.outcome == "unchanged"
    assert (
        _scalar(
            test_database_url,
            "SELECT count(*) FROM evidence.imports WHERE normalization_version = 1",
        )
        == 1
    )
    content = _fundamentals(runtime, security_id, new.status.listing_id)
    assert content.status.last_success is not None
    assert content.status.last_success.normalization_version == NORMALIZATION_VERSION
    assert len(content.facts.financials) == rows


_JAAR_EOD = json.dumps(
    [
        {"date": "2026-11-02", "close": "12.34"},
        {"date": "2026-09-01", "close": "11"},  # tussentijds
        {"date": "2026-06-01", "close": "10.115"},
        {"date": "2026-03-02", "close": "15.5"},
        {"date": "2025-11-02", "close": "5"},  # begindag van het venster: erbuiten
    ]
).encode()


def test_koersbereik_leest_alleen_een_eenduidige_revisie_van_de_p0_levering(
    runtime: Runtime, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Rapport-lacunes: één revisie (normalisatieversie) van de P0-levering geeft het bereik
    uit die levering. Bevat een tweede revisie van die levering dezelfde P0, dan is de gebruikte
    revisie onherleidbaar en is er geen bereik, ook bij dezelfde gedateerde uitersten (R1-F1)."""
    fake = FakeEodhd()
    fake.answers["eod"] = (200, _JAAR_EOD)
    security_id = _security(runtime)
    echt = normalize

    def herzien(dataset: Dataset, payload: str, currency: str) -> NormalizedFacts:
        # Alleen een tussentijdse slotkoers verschilt; P0 en beide uitersten blijven gelijk.
        feiten = echt(dataset, payload, currency)
        prijzen = tuple(
            replace(p, close=Decimal(12)) if p.trade_date == date(2026, 9, 1) else p
            for p in feiten.prices
        )
        return replace(feiten, prices=prijzen)

    monkeypatch.setattr("aimm.evidence.api.NORMALIZATION_VERSION", 1)
    eerste = _import(runtime, fake, security_id, "eod")
    assert eerste.record is not None
    levering = eerste.record.delivery_id
    p0 = SnapshotValue(
        "slotkoers",
        None,
        date(2026, 11, 3),
        Decimal("12.34"),
        "bedrag_per_aandeel",
        "EUR",
        "bevestigd",
        (
            SnapshotSource(
                "eodhd", str(levering), "2026-11-02.close", Decimal("12.34"), date(2026, 11, 2)
            ),
        ),
        False,
    )
    with runtime.evidence() as evidence:
        bereik = evidence.close_range(p0, date(2025, 11, 2), date(2026, 11, 3))
    assert bereik is not None
    assert (bereik.delivery_id, bereik.listing_id) == (levering, eerste.status.listing_id)
    assert (bereik.low.trade_date, bereik.low.close) == (date(2026, 6, 1), Decimal("10.115"))
    assert (bereik.high.trade_date, bereik.high.close) == (date(2026, 3, 2), Decimal("15.5"))

    monkeypatch.undo()
    monkeypatch.setattr("aimm.evidence.api.normalize", herzien)
    tweede = _import(runtime, fake, security_id, "eod", force=False)
    assert tweede.record is not None
    assert tweede.record.delivery_id == levering and len(fake.urls) == 1
    with runtime.evidence() as evidence:
        assert evidence.close_range(p0, date(2025, 11, 2), date(2026, 11, 3)) is None
