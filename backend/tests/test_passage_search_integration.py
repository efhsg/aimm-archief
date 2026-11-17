"""Grenzen van passagezoeken tegen PostgreSQL, zonder netwerk.

Risico's: een zoekterm die tot een 500 leidt, en een zoekpad dat iets wijzigt of het
netwerk opgaat. Tekstbestanden als fixture.
"""

import socket
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from typing import Any, NoReturn
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from test_security_identity import AHOLD
from test_waarneming_integration import _HEADERS, _client, _scalar, _security

from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings

pytestmark = pytest.mark.integration

_REPORT = (
    b"Income taxes were lower this year.\n\n"
    b"De belasting over de winst steeg.\n\n"
    b"Income before income taxes rose to 2.9 billion.\n\n"
    b"Income and taxes are separate items.\n\n"
    b"Letterlijk <b>x</b> in de opmaakproef.\n"
)


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    (tmp_path / "docs").mkdir()
    runtime = Runtime(Settings(database_url=test_database_url, documents_dir=tmp_path / "docs"))
    yield runtime
    runtime.dispose()


@pytest.fixture
def client(runtime: Runtime) -> TestClient:
    return _client(runtime)


def _add(client: TestClient, security_id: UUID, content: bytes, filename: str = "bron.txt") -> str:
    response = client.post(
        f"/api/v1/securities/{security_id}/documents",
        params={"filename": filename, "source_type": "jaarverslag"},
        content=content,
        headers=_HEADERS | {"Content-Type": "text/plain"},
    )
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


def _search(client: TestClient, security_id: UUID, term: str) -> dict[str, Any]:
    response = client.get(
        f"/api/v1/securities/{security_id}/passages", params={"q": term}, headers=_HEADERS
    )
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def _found(client: TestClient, security_id: UUID, term: str) -> list[tuple[str, int]]:
    return [
        (hit["document_id"], hit["position"]) for hit in _search(client, security_id, term)["hits"]
    ]


@pytest.mark.parametrize(("term", "status"), [("a\x00b", 422), ("is", 200), ('"', 200), ("-", 200)])
def test_een_vreemde_zoekterm_geeft_een_weigering_of_nul_treffers_nooit_een_500(
    runtime: Runtime, client: TestClient, term: str, status: int
) -> None:
    ahold = _security(runtime)
    _add(client, ahold, b"Dit is een passage.\n")

    response = client.get(
        f"/api/v1/securities/{ahold}/passages", params={"q": term}, headers=_HEADERS
    )

    assert response.status_code == status
    if status == 200:
        assert response.json() == {"hits": [], "truncated": False}


def test_geen_netwerk_of_wijziging(
    runtime: Runtime, client: TestClient, test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    ahold = _security(runtime, AHOLD)
    _add(client, ahold, _REPORT)
    stored = (
        "SELECT md5(string_agg(document_id::text || position || text, '|' "
        "ORDER BY document_id, position)) FROM evidence.document_passages"
    )
    before = _scalar(test_database_url, stored)
    calls: list[object] = []

    def blocked(*args: object, **kwargs: object) -> NoReturn:
        calls.append(args)
        raise OSError("netwerk geblokkeerd")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(urllib.request, "urlopen", blocked)

    assert _found(client, ahold, "tax")
    assert calls == []
    assert _scalar(test_database_url, stored) == before
