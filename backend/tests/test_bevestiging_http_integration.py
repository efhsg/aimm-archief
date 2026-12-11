"""Gedeelde hulpmiddelen voor bevestiging via HTTP (F2.9) tegen PostgreSQL: geen
leveranciersrequest en tellingen van waarnemingen."""

import socket
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from typing import Any, NoReturn
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from test_waarneming_integration import _HEADERS, _client, _scalar

from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings

pytestmark = pytest.mark.integration


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    (tmp_path / "docs").mkdir()
    runtime = Runtime(Settings(database_url=test_database_url, documents_dir=tmp_path / "docs"))
    yield runtime
    runtime.dispose()


@pytest.fixture
def client(runtime: Runtime) -> TestClient:
    return _client(runtime)


def _block_network(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    """Elke poging tot een netwerkverbinding faalt en wordt geteld."""
    calls: list[object] = []

    def blocked(*args: object, **kwargs: object) -> NoReturn:
        calls.append(args)
        raise OSError("netwerk geblokkeerd")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(urllib.request, "urlopen", blocked)
    return calls


def _base(security_id: UUID) -> str:
    return f"/api/v1/securities/{security_id}"


def _counts(url: str) -> object:
    """Waarnemingen en hun intrekkingen."""
    return _scalar(
        url,
        "SELECT array[(SELECT count(*) FROM evidence.manual_observations), "
        "(SELECT count(*) FROM evidence.observation_withdrawals)]",
    )


def _confirmation(client: TestClient, security_id: UUID) -> dict[str, Any]:
    response = client.get(f"{_base(security_id)}/confirmation", headers=_HEADERS)
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def _row(body: dict[str, Any], concept: str, where: str) -> dict[str, Any]:
    """De regel van een begrip in een periode (label) of op een datum (ISO)."""
    return next(
        row
        for row in body["rows"]
        if row["concept"] == concept
        and (row["on_date"] == where or (row["period"] or {}).get("label") == where)
    )


def _value(row: dict[str, Any], source: str, path: str = "") -> dict[str, Any]:
    return next(v for v in row["values"] if v["source"] == source and path in v["source_path"])
