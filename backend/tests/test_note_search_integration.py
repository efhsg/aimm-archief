"""Zoeken in notities (F2.3) tegen PostgreSQL, zonder netwerk.

Risico's: oude tekst die na een wijziging of verwijdering vindbaar blijft, een weigering
(409) die de treffers verandert, een treffer over de dossiergrens, opmaak of een
bronverwijzing die het zoeken verstoort, een herbouw die inhoud, revisie of `updated_at`
wijzigt of niet herstelt, een zoekterm die tot een 500 leidt, en een zoekpad dat het netwerk
opgaat.
"""

from collections.abc import Iterator
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from test_bevestiging_http_integration import _block_network
from test_security_identity import ASML
from test_waarneming_integration import _HEADERS, _cli, _client, _scalar, _security, _upload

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


def _paragraph(*inline: dict[str, Any]) -> dict[str, Any]:
    return {"type": "paragraph", "content": list(inline)}


def _text(value: str, *marks: str) -> dict[str, Any]:
    node: dict[str, Any] = {"type": "text", "text": value}
    if marks:
        node["marks"] = [{"type": mark} for mark in marks]
    return node


def _doc(*paragraphs: dict[str, Any]) -> dict[str, Any]:
    return {"type": "doc", "content": list(paragraphs)}


def _create(client: TestClient, security_id: UUID, title: str, content: dict[str, Any]) -> str:
    response = client.post(
        _notes(security_id), json={"title": title, "content": content}, headers=_HEADERS
    )
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


def _search(client: TestClient, security_id: UUID, term: str) -> dict[str, Any]:
    response = client.get(_notes(security_id, "search"), params={"q": term}, headers=_HEADERS)
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def _found(client: TestClient, security_id: UUID, term: str) -> list[tuple[str, int]]:
    return [(hit["id"], hit["revision"]) for hit in _search(client, security_id, term)["hits"]]


def _stored(url: str) -> object:
    """Titel, inhoud, revisie en `updated_at` van alle notities; zoeken en herbouw laten
    die gelijk."""
    return _scalar(
        url,
        "SELECT coalesce(string_agg(id::text || title || content::text || revision "
        "|| updated_at::text, '|' ORDER BY id), '') FROM equity_intelligence.notes",
    )


def _execute(url: str, statement: str) -> None:
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(text(statement))
    finally:
        engine.dispose()


def test_wijzigen_weigeren_en_verwijderen_volgen_de_actuele_tekst(
    runtime: Runtime, client: TestClient, network: list[object]
) -> None:
    security_id = _security(runtime)
    note_id = _create(
        client, security_id, "Marge", _doc(_paragraph(_text("De marge van zqxalpha steeg.")))
    )

    found = _search(client, security_id, "zqxalpha")
    assert [(hit["id"], hit["revision"]) for hit in found["hits"]] == [(note_id, 1)]
    assert [part["text"] for part in found["hits"][0]["fragment"] if part["hit"]] == ["zqxalpha"]
    assert found["truncated"] is False

    changed = _doc(_paragraph(_text("De marge van zqxbeta steeg.")))
    body = {"title": "Marge", "content": changed, "revision": 1}
    assert client.put(_notes(security_id, note_id), json=body, headers=_HEADERS).status_code == 200
    assert _found(client, security_id, "zqxalpha") == []
    assert _found(client, security_id, "zqxbeta") == [(note_id, 2)]

    stale = {"title": "Marge", "content": _doc(_paragraph(_text("zqxgamma"))), "revision": 1}
    assert client.put(_notes(security_id, note_id), json=stale, headers=_HEADERS).status_code == 409
    assert _found(client, security_id, "zqxbeta") == [(note_id, 2)]
    assert _found(client, security_id, "zqxgamma") == []

    deleted = client.delete(_notes(security_id, note_id), params={"revision": 2}, headers=_HEADERS)
    assert deleted.status_code == 204
    assert _found(client, security_id, "zqxbeta") == []
    assert network == []


def test_titel_opmaak_bronverwijzing_en_dossiergrens(
    runtime: Runtime, client: TestClient, network: list[object]
) -> None:
    ahold = _security(runtime)
    asml = _security(runtime, ASML)
    document_id = _upload(client, ahold)
    reference = {"type": "sourceReference", "attrs": {"documentId": document_id, "position": 1}}
    content = _doc(
        _paragraph(_text("De "), _text("be", "bold"), _text("lasting steeg.")),
        _paragraph(reference),
    )
    note_id = _create(client, ahold, "Dividendbeleid zqxtitel", content)

    assert _found(client, ahold, "zqxtitel") == [(note_id, 1)]
    assert _found(client, ahold, "belasting") == [(note_id, 1)]
    assert _found(client, ahold, document_id) == []
    assert _found(client, ahold, "sourceReference") == []
    assert _found(client, asml, "belasting") == []
    assert network == []


def test_herbouw_herstelt_de_treffers_zonder_de_notitie_te_wijzigen(
    runtime: Runtime,
    client: TestClient,
    test_database_url: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    security_id = _security(runtime)
    note_id = _create(
        client, security_id, "Herbouw", _doc(_paragraph(_text("Een zqxherbouw in de tekst.")))
    )
    terms = ("zqxherbouw", "herbouw", "tekst")
    before = {term: _found(client, security_id, term) for term in terms}
    stored = _stored(test_database_url)
    assert before["zqxherbouw"] == [(note_id, 1)]

    _execute(test_database_url, "UPDATE equity_intelligence.notes SET search_text = ''")
    assert _found(client, security_id, "zqxherbouw") == []

    assert _cli(runtime, capsys, "notities", "herbouw") == (
        0,
        "Herbouwd: 1 notities, 1 gewijzigd\n",
        "",
    )
    assert {term: _found(client, security_id, term) for term in terms} == before
    assert _stored(test_database_url) == stored
    assert _cli(runtime, capsys, "notities", "herbouw") == (
        0,
        "Herbouwd: 1 notities, 0 gewijzigd\n",
        "",
    )


def test_meer_dan_50_treffers_geeft_er_50_met_truncated(
    runtime: Runtime, client: TestClient
) -> None:
    security_id = _security(runtime)
    for number in range(51):
        _create(client, security_id, f"Notitie {number}", _doc(_paragraph(_text("Dividend."))))

    found = _search(client, security_id, "dividend")

    assert (len(found["hits"]), found["truncated"]) == (50, True)


@pytest.mark.parametrize("term", ["", "   ", "a" * 201, "a\x00b"])
def test_een_ongeldige_zoekterm_geeft_422_met_melding(
    runtime: Runtime, client: TestClient, term: str
) -> None:
    security_id = _security(runtime)

    response = client.get(_notes(security_id, "search"), params={"q": term}, headers=_HEADERS)

    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)


def test_toegang_onbekend_effect_stopwoord_en_geen_wijziging(
    runtime: Runtime, client: TestClient, test_database_url: str, network: list[object]
) -> None:
    security_id = _security(runtime)
    _create(client, security_id, "Vraag", _doc(_paragraph(_text("Dit is een notitie."))))
    stored = _stored(test_database_url)
    path = _notes(security_id, "search")

    assert client.get(path, params={"q": "notitie"}).status_code == 401
    wrong = client.get(path, params={"q": "notitie"}, headers={"Authorization": "Bearer fout"})
    assert wrong.status_code == 401
    unknown = client.get(_notes(uuid4(), "search"), params={"q": "notitie"}, headers=_HEADERS)
    assert unknown.status_code == 404
    assert _search(client, security_id, "is") == {"hits": [], "truncated": False}
    assert len(_found(client, security_id, "notitie")) == 1
    assert _stored(test_database_url) == stored
    assert network == []
