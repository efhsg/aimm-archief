"""Bevestiging en keuze via HTTP (F2.9) tegen PostgreSQL: geen leveranciersrequest, een keuze
legt alleen de getoonde waarde vast, en het overzicht verliest geen vereiste combinatie,
leidt geen periode af en neemt bewijs van de hele onderneming mee.
"""

import socket
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from typing import Any, NoReturn
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from test_keuze_snapshot_integration import _import, _setup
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
    """Waarnemingen, keuzes en hun intrekkingen."""
    return _scalar(
        url,
        "SELECT array[(SELECT count(*) FROM evidence.manual_observations), "
        "(SELECT count(*) FROM evidence.observation_withdrawals), "
        "(SELECT count(*) FROM evidence.choices), "
        "(SELECT count(*) FROM evidence.choice_withdrawals)]",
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


def _choice(value: dict[str, Any], concept: str, **fields: object) -> dict[str, object]:
    """Een gebonden keuze voor precies deze bronwaarde uit het overzicht."""
    return {
        "concept": concept, "period": "2025", "source": value["source"], "reason": "proef",
        "origin": value["origin"], "source_path": value["source_path"], "value": value["value"],
    } | fields  # fmt: skip


def _value(row: dict[str, Any], source: str, path: str = "") -> dict[str, Any]:
    return next(v for v in row["values"] if v["source"] == source and path in v["source_path"])


def test_een_keuze_bindt_aan_de_getoonde_waarde(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    test_database_url: str,
) -> None:
    security_id, eodhd, _ = _setup(runtime, client, capsys)
    base = _base(security_id)
    # De fixture levert EODHD 1000 naast document 999; dezelfde verhouding als 100 en 99.
    shown = _value(_row(_confirmation(client, security_id), "netto_omzet", "2025"), "eodhd")
    _import(runtime, eodhd, security_id, "1000.00", revenue="1001.00")
    before = _counts(test_database_url)

    stale = client.post(f"{base}/choices", json=_choice(shown, "netto_omzet"), headers=_HEADERS)

    assert shown["value"] == "1000.00"
    assert stale.status_code == 422, stale.text
    assert _counts(test_database_url) == before
