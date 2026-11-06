"""EODHD-import tegen PostgreSQL met een nep-transport dat de requests telt.

Risico's: dubbele feiten bij een gelijke payload, een mislukte import die de laatste
geldige dataset vervangt, en een leespad dat toch de leverancier aanroept.
"""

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
from test_security_identity import AHOLD

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.contracts import Dataset, ImportBusyError, ImportResult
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
    assert invalid.record.error == "ongeldige levering: eod[0].close: geen getal"
    assert unavailable.record is not None and unavailable.record.error == "HTTP 500"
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

    assert len(fake.urls) == 4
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
