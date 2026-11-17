"""Grenzen van passagezoeken tegen PostgreSQL, zonder netwerk.

Risico's: een treffer over de dossiergrens of uit een onvoltooide extractie, een stille
tekengrens op de verkeerde plek, een zoekterm die tot een 500 leidt, en een zoekpad
dat iets wijzigt of het netwerk opgaat. Tekstbestanden als fixture.
"""

import socket
import string
import urllib.request
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, NoReturn
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from test_security_identity import AHOLD, ASML
from test_waarneming_integration import _HEADERS, _client, _scalar, _security

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings

pytestmark = pytest.mark.integration

_NOW = datetime(2026, 11, 11, 12, tzinfo=UTC)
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


def test_alleen_gereed_bij_dit_effect_telt_en_ingetrokken_wel(
    runtime: Runtime, client: TestClient, test_database_url: str
) -> None:
    ahold = _security(runtime)
    asml = _security(runtime, ASML)
    busy = _add(client, ahold, b"Het woord bezigwoord.\n")
    failed = _add(client, ahold, b"Het woord faalwoord.\n")
    withdrawn = _add(client, ahold, b"Het woord intrekwoord.\n")
    assert _found(client, ahold, "bezigwoord") == [(busy, 1)]
    assert _found(client, ahold, "faalwoord") == [(failed, 1)]

    use_cases.start_extraction(runtime.evidence, ahold, UUID(busy), _NOW)
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.begin() as connection:  # de passages blijven staan; alleen de status telt
            connection.execute(
                text(
                    "UPDATE evidence.document_extractions SET status = 'mislukt', "
                    "reason = 'proef' WHERE document_id = :id"
                ),
                {"id": failed},
            )
    finally:
        engine.dispose()
    with runtime.evidence() as evidence:
        evidence.withdraw_document(ahold, UUID(withdrawn))

    assert _found(client, ahold, "bezigwoord") == []
    assert _found(client, ahold, "faalwoord") == []
    (hit,) = _search(client, ahold, "intrekwoord")["hits"]
    assert (hit["document_id"], hit["withdrawn_at"] is not None) == (withdrawn, True)
    assert _found(client, asml, "intrekwoord") == []


def _word(number: int) -> str:
    """Een uniek woord van hoogstens 16 letters, beginnend met q."""
    letters = ""
    while True:
        number, rest = divmod(number, 26)
        letters += string.ascii_lowercase[rest]
        if number == 0:
            return "q" + letters


def _boundary_passage() -> str:
    """2 MiB ASCII zonder lege regels; `grensvoor` eindigt op teken 100.000 en `grensna`
    begint op teken 100.002."""
    words, length, number = [], 0, 0
    while 99_991 - length > 17:
        words.append(_word(number) + " ")
        length += len(words[-1])
        number += 1
    words.append("x" * (99_991 - length - 1) + " ")
    head = "".join(words) + "grensvoor grensna "
    tail = []
    length = len(head)
    while length < 2 * 1024 * 1024:
        tail.append(_word(number) + " ")
        length += len(tail[-1])
        number += 1
    content = (head + "".join(tail))[: 2 * 1024 * 1024 - 1] + "z"
    assert content.index("grensvoor") + len("grensvoor") == 100_000
    assert content.index("grensna") + 1 == 100_002
    assert number >= 100_000
    return content


def test_alleen_de_eerste_100000_tekens_zijn_doorzoekbaar(
    runtime: Runtime, client: TestClient
) -> None:
    ahold = _security(runtime)
    content = _boundary_passage()
    document = _add(client, ahold, content.encode("ascii"))

    listed = client.get(f"/api/v1/securities/{ahold}/documents", headers=_HEADERS).json()
    assert listed[0]["extraction"]["status"] == "gereed"
    passage = client.get(
        f"/api/v1/securities/{ahold}/documents/{document}/passages/1", headers=_HEADERS
    )
    assert passage.json()["text"] == content
    assert _found(client, ahold, "grensvoor") == [(document, 1)]
    assert _found(client, ahold, "grensna") == []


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
