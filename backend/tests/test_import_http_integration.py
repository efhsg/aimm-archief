"""HTTP-import en kalender: geen bronverkeer bij lezen of afwijzen; geldige data blijft staan."""

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text
from test_esef_import_integration import FakeRegister, register_filing, revenue
from test_esef_normalization import LEI
from test_evidence_integration import FakeEodhd, _security

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.adapters.esef import EsefSource
from aimm.evidence.contracts import FiscalPeriodInput, ImportBusyError
from aimm.securities.contracts import ProviderIdentifierInput

pytestmark = pytest.mark.integration
_KEY = "http-test-" + "a" * 64
_ORIGIN = "http://test.localhost"
_SECRET = "supplier-secret-never-in-output"  # noqa: S105 — synthetisch testgeheim


def client(runtime: Runtime) -> TestClient:
    return TestClient(
        build_app(runtime, AuthSettings(api_key=SecretStr(_KEY), web_origin=_ORIGIN)),
        headers={"Authorization": f"Bearer {_KEY}"},
    )


def test_eodhd_http_current_failure_lock_and_boundaries(
    test_database_url: str, caplog: pytest.LogCaptureFixture
) -> None:
    fake = FakeEodhd()
    runtime = Runtime(
        Settings(database_url=test_database_url),
        importer=EodhdClient(_SECRET, "http://fake/api", fake),
    )
    try:
        security_id = _security(runtime)
        base = f"/api/v1/securities/{security_id}"
        http = client(runtime)
        path = base + "/imports/eodhd/eod"
        first = http.post(path)
        assert first.status_code == 200
        success = first.json()["last_success"]
        assert success["fact_count"] == 1
        assert http.post(path).json()["last_success"] == success
        assert len(fake.urls) == 1
        assert http.post(base + "/imports/eodhd/splits").json()["last_success"]["fact_count"] == 0
        demo = use_cases.seed_demo_security(runtime.securities)
        before = len(fake.urls)
        assert http.post(f"/api/v1/securities/{demo.id}/imports/eodhd/eod").status_code == 422
        assert len(fake.urls) == before
        assert http.post(base + "/imports/eodhd/unknown").status_code == 422
        assert http.post(f"/api/v1/securities/{uuid4()}/imports/eodhd/eod").status_code == 404

        @contextmanager
        def busy() -> Iterator[None]:
            raise ImportBusyError
            yield  # pragma: no cover

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(runtime, "import_lock", busy)
            assert http.post(path).status_code == 409
        # Maak de levering oud, zodat de normale actualiteitsregel een volgende poging toestaat.
        with runtime._engine.begin() as connection:
            connection.execute(
                text("UPDATE evidence.imports SET fetched_at = :old WHERE id = :id"),
                {"old": datetime.now(UTC) - timedelta(days=10), "id": success["id"]},
            )
        fake.answers["eod"] = (200, b'{"invalid":"' + _SECRET.encode() + b'"}')
        failed = http.post(path)
        assert failed.status_code == 200
        assert failed.json()["last_failure"]["outcome"] == "failed"
        assert failed.json()["last_success"]["delivery_id"] == success["delivery_id"]
        assert _SECRET not in failed.text
        runtime.importer = None
        before = len(fake.urls)
        assert http.post(path).status_code == 422
        assert len(fake.urls) == before
        assert http.get(base + "/company-data").json()["import_available"] is False
        assert _SECRET not in caplog.text
    finally:
        runtime.dispose()


def test_esef_reports_and_explicit_calendar_confirmation(test_database_url: str) -> None:  # noqa: PLR0915 — één keten bewijst lokale herlezing en herstel
    fake = FakeRegister()
    fake.add(register_filing("23719", "2025-12-28"), revenue("92352000000", "2025-12-28"))
    fake.add(register_filing("bad", "2024-12-29"), b"bad json")
    settings = Settings(database_url=test_database_url)
    runtime = Runtime(
        settings, reporting=EsefSource(fake, "http://gleif.test/api/v1", "http://filings.test")
    )
    try:
        security_id = _security(runtime)
        security = use_cases.get_security(runtime.securities, security_id)
        http = client(runtime)
        base = f"/api/v1/securities/{security_id}"
        assert http.post(base + "/imports/esef").status_code == 422
        assert http.get(base + "/reports").status_code == 422
        assert fake.urls == []
        with runtime.securities() as securities:
            securities.add_provider_identifier(
                security_id,
                security.listings[0].id,
                ProviderIdentifierInput("esef", LEI, date(2026, 1, 1)),
            )
        http = client(runtime)
        base = f"/api/v1/securities/{security_id}"
        assert http.get(base + "/fiscal-calendar").json()["calendar"] == []
        assert http.get(base + "/fiscal-calendar").json()["proposals"] == []
        response = http.post(base + "/imports/esef")
        assert response.status_code == 200, response.text
        outcomes = response.json()["outcomes"]
        assert len(outcomes) == 2
        assert {o["record"]["outcome"] for o in outcomes} == {"published", "failed"}
        calls = len(fake.urls)
        local = http.get(base + "/reports").json()
        assert len(local["imports"]) == 1
        assert len(local["attempts"]) == 2
        assert local["financials"][0]["value"] == "92352000000"
        view = http.get(base + "/fiscal-calendar").json()
        proposal = view["proposals"][0]
        assert view["calendar"] == []
        assert proposal == {
            "start": "2024-12-30",
            "end": "2025-12-28",
            "report_ids": ["23719"],
            "label": "2025",
        }
        assert len(fake.urls) == calls
        path = base + "/fiscal-calendar"
        body = {"label": "2025", "start": proposal["start"], "end": proposal["end"]}
        assert http.post(path, json={**body, "label": "bad"}).status_code == 422
        with ThreadPoolExecutor(max_workers=2) as pool:
            answers = list(pool.map(lambda _: client(runtime).post(path, json=body), range(2)))
        assert [r.status_code for r in answers] == [200, 200]
        assert answers[0].json() == answers[1].json()
        period = answers[0].json()
        assert period["eodhd_key"] is None
        assert "23719" in period["source"]
        assert http.post(path, json=body).json() == period
        assert len(http.get(path).json()["calendar"]) == 1
        assert http.post(path, json={**body, "start": "2024-12-29"}).status_code == 409
        assert http.post(path, json={**body, "label": "2024"}).status_code == 409  # verdwenen
        assert len(fake.urls) == calls
        # Zelfde voorstel, maar bestaand label: nooit vervangen.
        with runtime.evidence() as evidence:
            evidence.record_fiscal_period(
                security.company_id,
                FiscalPeriodInput("boekjaar", "2024", date(2024, 1, 1), date(2024, 12, 29), "test"),
            )
        assert http.post(path, json={**body, "label": "2024"}).status_code == 409
        # Een frisse Runtime leest dezelfde lokale historie, zonder een leverancier te raadplegen.
        other = Runtime(settings)
        try:
            assert client(other).get(base + "/reports").json() == local
        finally:
            other.dispose()
        fake.filings = [f for f in fake.filings if f["id"] == "23719"]
        downloads = fake.downloaded
        current = http.post(base + "/imports/esef").json()
        assert current["outcomes"][0]["record"] is None
        assert fake.downloaded == downloads
        assert len(fake.urls) == calls + 1
        fake.filings = []
        assert http.post(base + "/imports/esef").json() == {
            "outcomes": [],
            "message": "Het register gaf geen rapportages",
        }
    finally:
        runtime.dispose()
