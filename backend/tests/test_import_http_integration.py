"""HTTP-import en kalender: geen bronverkeer bij lezen of afwijzen; geldige data blijft staan."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text
from test_evidence_integration import FakeEodhd, _security

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.contracts import ImportBusyError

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
        assert len(fake.urls) == 2 and "/splits/" in fake.urls[-1]
        assert http.post(base + "/imports/eodhd/splits").json()["last_success"]["fact_count"] == 0
        assert len(fake.urls) == 2
        demo = use_cases.seed_demo_security(runtime.securities)
        before = len(fake.urls)
        assert http.post(f"/api/v1/securities/{demo.id}/imports/eodhd/eod").status_code == 422
        assert len(fake.urls) == before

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
