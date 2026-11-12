"""Notities via HTTP (F2.2) tegen PostgreSQL.

Risico's: ongemerkt overschrijven (revisie), een weigering die toch schrijft of de zoektekst
wijzigt, een notitie die via een ander effect leesbaar of wisbaar is, een nieuwe bron die
naar een document van een ander effect wijst, een verwijderd document dat de notitie
onopslaanbaar maakt, een NUL-teken dat een 500 geeft, een route zonder toegangscontrole, en
een leespad dat het netwerk gebruikt. Documenten wijzigen niet door notities.
"""

import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from test_bevestiging_http_integration import _block_network
from test_security_identity import ASML
from test_waarneming_integration import _HEADERS, _KEY, _client, _scalar, _security, _upload

from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings

pytestmark = pytest.mark.integration

_ORIGIN = "http://aimm-test.localhost"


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
        }
    ]
    assert _stored(test_database_url, note_id) == ("Vraag", 1, "Eerste", content)

    second = _put(client, security_id, note_id, 1, _content("Tweede"), title=" Nieuw ")
    stale = _put(client, security_id, note_id, 1, _content("Verouderd"))
    unchanged = _put(client, security_id, note_id, 2, _content("Tweede"), title="Nieuw")

    assert second.status_code == 200, second.text
    assert second.json()["revision"] == 2
    assert stale.status_code == 409
    assert stale.json() == {"detail": "Deze notitie is intussen gewijzigd", "revision": 2}
    assert unchanged.status_code == 200
    assert unchanged.json()["revision"] == 3
    assert _stored(test_database_url, note_id) == ("Nieuw", 3, "Tweede", _content("Tweede"))
    listed = client.get(_notes(security_id), headers=_HEADERS).json()
    assert [(n["id"], n["title"], n["revision"]) for n in listed] == [(note_id, "Nieuw", 3)]
    assert _evidence(test_database_url) == evidence_before
    assert network == []


def test_een_weigering_wijzigt_niets_ook_de_zoektekst_niet(
    runtime: Runtime, client: TestClient, test_database_url: str
) -> None:
    security_id = _security(runtime)
    note_id = _create(client, security_id, _content("Origineel"))["id"]
    before = _stored(test_database_url, note_id)

    refused = [
        _put(client, security_id, note_id, 7, _content("Anders")).status_code,
        _put(client, security_id, note_id, 1, _content("ma\x00rge")).status_code,
        _put(client, security_id, note_id, 1, _content("x"), title="ti\x00tel").status_code,
        _put(client, security_id, note_id, 1, {"type": "doc", "content": []}).status_code,
        client.post(
            _notes(security_id),
            json={"title": "a\x00", "content": _content("x")},
            headers=_HEADERS,
        ).status_code,
        client.post(
            _notes(security_id),
            json={"title": "Vraag", "content": _content("ma\x00rge")},
            headers=_HEADERS,
        ).status_code,
    ]

    assert refused == [409, 422, 422, 422, 422, 422]
    assert _stored(test_database_url, note_id) == before
    assert _scalar(test_database_url, "SELECT count(*) FROM equity_intelligence.notes") == 1


def test_gelijktijdige_wijzigingen_op_dezelfde_revisie_precies_een_slaagt(
    runtime: Runtime, client: TestClient, test_database_url: str
) -> None:
    security_id = _security(runtime)
    note_id = _create(client, security_id, _content("Start"))["id"]
    statuses: list[int] = []
    waiting: object = None
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        # Houd de rij vast tot beide wijzigingen erop wachten; dan laat de lock ze tegelijk los.
        with engine.connect() as holder:
            holder.execute(
                text("SELECT 1 FROM equity_intelligence.notes WHERE id = :id FOR UPDATE"),
                {"id": note_id},
            )

            def save(word: str) -> None:
                own = _client(runtime)  # een eigen client per gelijktijdige gebruiker
                statuses.append(_put(own, security_id, note_id, 1, _content(word)).status_code)

            threads = [threading.Thread(target=save, args=(w,)) for w in ("Links", "Rechts")]
            for thread in threads:
                thread.start()
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                waiting = _scalar(
                    test_database_url,
                    "SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock' "
                    "AND query LIKE 'UPDATE equity_intelligence.notes%'",
                )
                if waiting == 2:
                    break
                time.sleep(0.05)
            holder.rollback()
            for thread in threads:
                thread.join(10)
    finally:
        engine.dispose()

    assert waiting == 2
    assert sorted(statuses) == [200, 409]
    stored = _stored(test_database_url, note_id)
    assert isinstance(stored, tuple)
    assert stored[1] == 2
    assert stored[2] in {"Links", "Rechts"}


def test_definitief_verwijderen_met_revisie(
    runtime: Runtime, client: TestClient, test_database_url: str
) -> None:
    security_id = _security(runtime)
    other_id = _security(runtime, ASML)
    note_id = _create(client, security_id, _content("Weg"))["id"]
    _put(client, security_id, note_id, 1, _content("Weg"))

    stale = client.delete(_notes(security_id, note_id), params={"revision": 1}, headers=_HEADERS)
    via_other = client.delete(_notes(other_id, note_id), params={"revision": 2}, headers=_HEADERS)

    assert stale.status_code == 409
    assert stale.json()["revision"] == 2
    assert via_other.status_code == 404
    assert _stored(test_database_url, note_id) is not None

    deleted = client.delete(_notes(security_id, note_id), params={"revision": 2}, headers=_HEADERS)

    assert deleted.status_code == 204
    assert _stored(test_database_url, note_id) is None
    assert client.get(_notes(security_id), headers=_HEADERS).json() == []
    assert client.get(_notes(security_id, note_id), headers=_HEADERS).status_code == 404
    assert _put(client, security_id, note_id, 2, _content("Terug")).status_code == 404
    again = client.delete(_notes(security_id, note_id), params={"revision": 2}, headers=_HEADERS)
    assert again.status_code == 404


def test_een_notitie_hoort_bij_een_effect(runtime: Runtime, client: TestClient) -> None:
    security_id = _security(runtime)
    other_id = _security(runtime, ASML)
    note_id = _create(client, security_id, _content("Van A"))["id"]

    assert client.get(_notes(other_id), headers=_HEADERS).json() == []
    assert client.get(_notes(other_id, note_id), headers=_HEADERS).status_code == 404
    assert _put(client, other_id, note_id, 1, _content("Via B")).status_code == 404
    assert client.get(_notes(UUID(int=9)), headers=_HEADERS).status_code == 404
    unknown = client.post(
        _notes(UUID(int=9)), json={"title": "Vraag", "content": _content("x")}, headers=_HEADERS
    )
    assert unknown.status_code == 404


def test_bronverwijzingen_nieuw_bestaand_verwijderd_en_ingetrokken(
    runtime: Runtime, client: TestClient, test_database_url: str
) -> None:
    security_id = _security(runtime)
    other_id = _security(runtime, ASML)
    document_id = _upload(client, security_id)
    foreign_id = _upload(client, other_id, b"Ander aandeel.\n")

    refused = [
        client.post(
            _notes(security_id),
            json={"title": "Vraag", "content": _content(reference=reference)},
            headers=_HEADERS,
        )
        for reference in ((foreign_id, 1), (document_id, 3), (str(UUID(int=5)), 1))
    ]

    assert [r.status_code for r in refused] == [422, 422, 422]
    assert "bestaat niet" in refused[0].json()["detail"]
    assert _scalar(test_database_url, "SELECT count(*) FROM equity_intelligence.notes") == 0

    content = _content("Met bron", reference=(document_id, 1))
    note_id = _create(client, security_id, content)["id"]
    deleted = client.delete(
        f"/api/v1/securities/{security_id}/documents/{document_id}", headers=_HEADERS
    )
    assert deleted.status_code == 204
    read = client.get(_notes(security_id, note_id), headers=_HEADERS).json()
    saved = _put(client, security_id, note_id, 1, content)

    assert read["sources"] == [
        {
            "document_id": document_id,
            "position": 1,
            "filename": None,
            "media_type": None,
            "withdrawn_at": None,
            "available": False,
        }
    ]
    assert saved.status_code == 200, saved.text
    # Een tweede, nieuwe verwijzing naar hetzelfde verwijderde document is wel nieuw.
    added = _put(client, security_id, note_id, 2, _content(reference=(document_id, 2)))
    assert added.status_code == 422

    withdrawn_id = _upload(client, security_id, b"Ingetrokken bron.\n")
    note_id = _create(client, security_id, _content(reference=(withdrawn_id, 1)))["id"]
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(
                text("INSERT INTO evidence.document_withdrawals (document_id) VALUES (:id)"),
                {"id": withdrawn_id},
            )
    finally:
        engine.dispose()
    sources = client.get(_notes(security_id, note_id), headers=_HEADERS).json()["sources"]

    assert sources[0]["available"] is True
    assert sources[0]["filename"] == "bron.txt"
    assert sources[0]["withdrawn_at"] is not None


def test_toegang_zoals_de_documentroutes_en_een_weigering_schrijft_niets(
    runtime: Runtime, client: TestClient, test_database_url: str, network: list[object]
) -> None:
    security_id = _security(runtime)
    note_id = _create(client, security_id, _content("Beschermd"))["id"]
    before = _stored(test_database_url, note_id)
    base, detail = _notes(security_id), _notes(security_id, note_id)
    new = {"title": "Nieuw", "content": _content("Nieuw")}
    change = new | {"revision": 1}
    anonymous = TestClient(client.app)
    session = TestClient(client.app)
    unlocked = session.post("/api/v1/auth/unlock", json={"key": _KEY}, headers={"Origin": _ORIGIN})
    wrong_key = {"Authorization": "Bearer fout"}

    for headers in ({}, wrong_key):
        assert anonymous.get(base, headers=headers).status_code == 401
        assert anonymous.get(detail, headers=headers).status_code == 401
        assert anonymous.post(base, json=new, headers=headers).status_code == 401
        assert anonymous.put(detail, json=change, headers=headers).status_code == 401
        assert anonymous.delete(detail, params={"revision": 1}, headers=headers).status_code == 401
    assert unlocked.status_code == 204
    for origin in ({}, {"Origin": "http://evil.localhost"}):
        assert session.post(base, json=new, headers=origin).status_code == 403
        assert session.put(detail, json=change, headers=origin).status_code == 403
        assert session.delete(detail, params={"revision": 1}, headers=origin).status_code == 403
    plain = {"Origin": _ORIGIN, "Content-Type": "text/plain"}
    assert session.post(base, content=str(new), headers=plain).status_code == 415
    assert session.put(detail, content=str(change), headers=plain).status_code == 415

    assert _stored(test_database_url, note_id) == before
    assert _scalar(test_database_url, "SELECT count(*) FROM equity_intelligence.notes") == 1
    # Met sessiecookie en de juiste Origin slaagt het, zoals in de browser.
    assert session.get(detail).status_code == 200
    assert session.put(detail, json=change, headers={"Origin": _ORIGIN}).status_code == 200
    assert network == []
