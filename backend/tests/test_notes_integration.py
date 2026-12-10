"""Notities via HTTP (F2.2) tegen PostgreSQL.

Risico's: ongemerkt overschrijven (revisie), een weigering die toch schrijft of de zoektekst
wijzigt, een notitie die via een ander effect leesbaar of wisbaar is, een nieuwe bron die
naar een document van een ander effect wijst, een verwijderd document dat de notitie
onopslaanbaar maakt, een NUL-teken dat een 500 geeft, en een leespad dat het netwerk
gebruikt. Documenten wijzigen niet door notities.
"""

from collections.abc import Iterator
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from test_bevestiging_http_integration import _block_network
from test_waarneming_integration import _HEADERS, _client, _scalar, _security, _upload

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


@pytest.fixture
def network(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    return _block_network(monkeypatch)


def _notes(security_id: UUID, note_id: object = "") -> str:
    return f"/api/v1/securities/{security_id}/notes" + (f"/{note_id}" if note_id else "")


def _content(*paragraphs: str, reference: tuple[str, int] | None = None) -> dict[str, Any]:
    blocks: list[dict[str, Any]] = [
        {"type": "paragraph", "content": [{"type": "text", "text": p}]} for p in paragraphs
    ]
    if reference is not None:
        attrs = {"documentId": reference[0], "position": reference[1]}
        blocks.append(
            {"type": "paragraph", "content": [{"type": "sourceReference", "attrs": attrs}]}
        )
    return {"type": "doc", "content": blocks}


def _create(client: TestClient, security_id: UUID, content: dict[str, Any]) -> dict[str, Any]:
    response = client.post(
        _notes(security_id), json={"title": "Vraag", "content": content}, headers=_HEADERS
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


def _put(  # noqa: PLR0913 — de velden van de request blijven expliciet
    client: TestClient,
    security_id: UUID,
    note_id: object,
    revision: int,
    content: dict[str, Any],
    *,
    title: str = "Vraag",
) -> Any:
    return client.put(
        _notes(security_id, note_id),
        json={"title": title, "content": content, "revision": revision},
        headers=_HEADERS,
    )


def _stored(url: str, note_id: object) -> object:
    """Titel, revisie, zoektekst en inhoud zoals opgeslagen; None als de notitie weg is."""
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            row = connection.execute(
                text(
                    "SELECT title, revision, search_text, content "
                    "FROM equity_intelligence.notes WHERE id = :id"
                ),
                {"id": note_id},
            ).one_or_none()
    finally:
        engine.dispose()
    return None if row is None else tuple(row)


def _evidence(url: str) -> object:
    """Documenten, passages, waarnemingen en snapshots: notities wijzigen ze niet."""
    return _scalar(
        url,
        "SELECT array[(SELECT count(*) FROM evidence.documents), "
        "(SELECT count(*) FROM evidence.document_passages), "
        "(SELECT count(*) FROM evidence.manual_observations), "
        "(SELECT count(*) FROM evidence.snapshots)]",
    )


def test_opslaan_teruglezen_en_wijzigen_met_revisie(
    runtime: Runtime, client: TestClient, test_database_url: str, network: list[object]
) -> None:
    security_id = _security(runtime)
    document_id = _upload(client, security_id)
    evidence_before = _evidence(test_database_url)
    content = _content("Eerste", reference=(document_id, 2))

    created = _create(client, security_id, content)
    note_id = created["id"]
    read = client.get(_notes(security_id, note_id), headers=_HEADERS)

    assert created["revision"] == 1
    assert read.status_code == 200, read.text
    assert read.json()["content"] == content
    assert read.json()["title"] == "Vraag"
    assert read.json()["revision"] == 1
    assert read.json()["sources"] == [
        {
            "document_id": document_id,
            "position": 2,
            "filename": "bron.txt",
            "media_type": "text/plain",
            "withdrawn_at": None,
            "available": True,
            "found_position": 2,
        }
    ]
    assert _stored(test_database_url, note_id) == ("Vraag", 1, "Eerste", content)

    second = _put(client, security_id, note_id, 1, _content("Tweede"), title=" Nieuw ")
    stale = _put(client, security_id, note_id, 1, _content("Verouderd"))
    unchanged = _put(client, security_id, note_id, 2, _content("Tweede"), title="Nieuw")

    assert second.status_code == 200, second.text
    assert second.json()["revision"] == 2
    assert stale.status_code == 409
    assert stale.json()["revision"] == 2
    assert unchanged.status_code == 200
    assert unchanged.json()["revision"] == 3
    assert _stored(test_database_url, note_id) == ("Nieuw", 3, "Tweede", _content("Tweede"))
    listed = client.get(_notes(security_id), headers=_HEADERS).json()
    assert [(n["id"], n["title"], n["revision"]) for n in listed] == [(note_id, "Nieuw", 3)]
    assert _evidence(test_database_url) == evidence_before
    assert network == []
