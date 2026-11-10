"""Document toevoegen vanaf een URL tegen PostgreSQL, via de HTTP-grens en een nepbron.

Risico's: een tweede opslag- of extractieroute naast de upload, een dubbel document of
gewijzigde herkomst bij dezelfde inhoud, herkomst die verdwijnt of wijzigt, een andere
uitkomst bij herextractie zonder netwerk, een request zonder toegang of met ongeldige invoer,
een weigering die toch iets achterlaat, en een lees- of extractiepad dat het web aanspreekt.
"""

import socket
import urllib.request
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import NoReturn
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, make_url, text
from test_security_identity import AHOLD

from aimm.application import cli, use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.evidence.contracts import (
    DocumentMediaType,
    WebPage,
    WebSourceRefusedError,
    WebSourceUnavailableError,
)

pytestmark = pytest.mark.integration

_KEY = "u" * 64
_ORIGIN = "http://aimm-test.localhost:8504"
_HEADERS = {"Authorization": f"Bearer {_KEY}"}
_FETCHED = datetime(2026, 11, 10, 9, 30, tzinfo=UTC)
_HTML = (
    b"<html><head><title>Jaarbericht 2025</title>"
    b'<meta property="article:published_time" content="2026-03-05T08:00:00Z">'
    b"<script>geheim()</script></head><body><h1>Jaarbericht</h1><p>Omzet steeg.</p>"
    b"<table><tr><td>Omzet</td><td>100</td></tr></table></body></html>"
)
_A = "https://voorbeeld.test/a"
_B = "https://voorbeeld.test/b?bron=nieuws"


class FakeWeb:
    """Nepbron: per URL een antwoord of fout; telt elke aanroep."""

    def __init__(self) -> None:
        self.answers: dict[str, WebPage | Exception] = {}
        self.calls: list[str] = []

    def serve(
        self,
        url: str,
        content: bytes,
        media_type: DocumentMediaType = "text/html",
        charset: str | None = None,
    ) -> None:
        self.answers[url] = WebPage(url, url, media_type, charset, content, _FETCHED)

    def fetch(self, url: str) -> WebPage:
        self.calls.append(url)
        answer = self.answers[url]
        if isinstance(answer, Exception):
            raise answer
        return answer


@pytest.fixture
def web() -> FakeWeb:
    return FakeWeb()


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path, web: FakeWeb) -> Iterator[Runtime]:
    (tmp_path / "docs").mkdir()
    runtime = Runtime(
        Settings(database_url=test_database_url, documents_dir=tmp_path / "docs"), web=web
    )
    yield runtime
    runtime.dispose()


@pytest.fixture
def client(runtime: Runtime) -> TestClient:
    auth = AuthSettings(api_key=SecretStr(_KEY), web_origin=_ORIGIN)
    return TestClient(build_app(runtime, auth))


def _documents(security_id: UUID) -> str:
    return f"/api/v1/securities/{security_id}/documents"


def _add_url(
    client: TestClient, security_id: UUID, url: str, **extra: str
) -> tuple[int, dict[str, object]]:
    body = {"url": url, "source_type": "jaarverslag"} | extra
    response = client.post(f"{_documents(security_id)}/url", json=body, headers=_HEADERS)
    return response.status_code, response.json()


def _get(client: TestClient, security_id: UUID, document_id: object) -> dict[str, object]:
    listed: list[dict[str, object]] = client.get(_documents(security_id), headers=_HEADERS).json()
    found = [d for d in listed if d["id"] == document_id]
    assert len(found) == 1
    return found[0]


def _passages(client: TestClient, security_id: UUID, document_id: object) -> list[str]:
    document = _get(client, security_id, document_id)
    extraction = document["extraction"]
    assert isinstance(extraction, dict)
    assert extraction["status"] == "gereed"
    path = f"{_documents(security_id)}/{document_id}/passages"
    return [
        client.get(f"{path}/{n}", headers=_HEADERS).json()["text"]
        for n in range(1, extraction["item_count"] + 1)
    ]


def _origins(document: dict[str, object]) -> list[str]:
    origins = document["origins"]
    assert isinstance(origins, list)
    return [origin["requested_url"] for origin in origins]


def _count(url: str, table: str) -> int:
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            return int(connection.execute(text(f"SELECT count(*) FROM evidence.{table}")).one()[0])  # noqa: S608
    finally:
        engine.dispose()


def test_an_html_url_becomes_a_document_with_origin_read_like_an_upload(
    runtime: Runtime, client: TestClient, web: FakeWeb
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    web.serve(_A, _HTML)

    status, added = _add_url(client, ahold, _A)

    assert status == 201
    assert (added["media_type"], added["filename"]) == ("text/html", "Jaarbericht 2025.html")
    assert added["extraction"]["status"] == "bezig"  # type: ignore[index]
    assert added["origins"] == [
        {
            "requested_url": _A,
            "final_url": _A,
            "fetched_at": "2026-11-10T09:30:00Z",
            "title": "Jaarbericht 2025",
            "published_on": "2026-03-05",
        }
    ]
    # De achtergrondtaak van de TestClient is na het antwoord klaar.
    assert _passages(client, ahold, added["id"]) == ["Jaarbericht", "Omzet steeg.", "Omzet | 100"]

    again, same = _add_url(client, ahold, _A)
    assert (again, same["id"], _origins(same)) == (200, added["id"], [_A])

    download = client.get(f"{_documents(ahold)}/{added['id']}", headers=_HEADERS)
    assert download.content == _HTML
    assert download.headers["content-disposition"].startswith("attachment;")
    assert download.headers["x-content-type-options"] == "nosniff"


def test_same_content_by_upload_and_two_urls_is_one_document_with_both_origins(
    runtime: Runtime, client: TestClient, web: FakeWeb, test_database_url: str
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    uploaded = client.post(
        _documents(ahold),
        params={"filename": "eigen.html", "source_type": "presentatie"},
        content=_HTML,
        headers=_HEADERS | {"Content-Type": "text/html"},
    )
    assert uploaded.status_code == 201
    first = uploaded.json()
    assert first["origins"] == []
    web.serve(_A, _HTML)
    web.serve(_B, _HTML)

    via_a = _add_url(client, ahold, _A)
    via_b = _add_url(client, ahold, _B, source_type="overig", source_description="nieuws")

    assert [status for status, _ in (via_a, via_b)] == [200, 200]
    assert {body["id"] for _, body in (via_a, via_b)} == {first["id"]}
    kept = _get(client, ahold, first["id"])
    assert _origins(kept) == [_A, _B]
    assert (kept["filename"], kept["source_type"]) == ("eigen.html", "presentatie")

    web.serve(_A, _HTML.replace(b"100", b"110"))
    status, changed = _add_url(client, ahold, _A)

    assert status == 201
    assert changed["id"] != first["id"]
    assert _origins(changed) == [_A]
    assert _get(client, ahold, first["id"]) == kept
    assert _count(test_database_url, "document_origins") == 3


def test_content_of_a_withdrawn_document_returns_it_with_its_withdrawal(
    runtime: Runtime, client: TestClient, web: FakeWeb
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    web.serve(_A, _HTML)
    web.serve(_B, _HTML)
    _, added = _add_url(client, ahold, _A)
    with runtime.evidence() as evidence:
        withdrawn = evidence.withdraw_document(ahold, UUID(str(added["id"])))
    assert withdrawn.withdrawn_at is not None

    status, again = _add_url(client, ahold, _B)

    assert (status, again["id"]) == (200, added["id"])
    assert again["withdrawn_at"] == withdrawn.withdrawn_at.isoformat().replace("+00:00", "Z")
    assert _origins(again) == [_A, _B]


def test_charset_only_in_the_header_gives_the_same_passages_on_reextraction(
    runtime: Runtime, client: TestClient, web: FakeWeb
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    web.serve(_A, "<p>café €</p>".encode("windows-1252"), charset="windows-1252")

    _, added = _add_url(client, ahold, _A)
    first = _passages(client, ahold, added["id"])
    restarted = client.post(f"{_documents(ahold)}/{added['id']}/extraction", headers=_HEADERS)

    assert restarted.status_code == 202
    assert first == ["café €"]
    assert _passages(client, ahold, added["id"]) == first


def test_without_access_or_with_invalid_input_nothing_is_fetched_or_stored(
    runtime: Runtime, client: TestClient, web: FakeWeb, test_database_url: str, tmp_path: Path
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    path = f"{_documents(ahold)}/url"
    body = {"url": _A, "source_type": "jaarverslag"}
    web.serve(_A, _HTML)

    assert client.post(path, json=body).status_code == 401
    unlocked = client.post("/api/v1/auth/unlock", json={"key": _KEY}, headers={"Origin": _ORIGIN})
    assert unlocked.status_code == 204
    assert client.post(path, json=body, headers={"Origin": "http://elders.test"}).status_code == 403
    form = client.post(path, data=body, headers={"Origin": _ORIGIN})
    assert form.status_code == 415
    client.cookies.clear()
    for wrong in ({"source_type": "overig"}, {"source_type": "blog"}, {"bron": "x"}):
        status, _ = _add_url(client, ahold, _A, **wrong)
        assert status == 422, wrong
    assert web.calls == []

    web.answers[_A] = WebSourceRefusedError("het adres van de host is niet toegestaan")
    web.answers[_B] = WebSourceUnavailableError("HTTP 404")
    refused = _add_url(client, ahold, _A)
    unavailable = _add_url(client, ahold, _B)
    unknown = _add_url(client, UUID(int=0), _A)

    assert refused == (422, {"detail": "Het adres van de host is niet toegestaan."})
    assert unavailable == (502, {"detail": "De bron gaf geen document: HTTP 404."})
    assert unknown[0] == 404
    assert web.calls == [_A, _B]
    assert _count(test_database_url, "documents") == 0
    assert list((tmp_path / "docs").rglob("*")) == []


def test_reading_paths_make_no_web_request_and_deleting_removes_the_origin(
    runtime: Runtime,
    client: TestClient,
    web: FakeWeb,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    web.serve(_A, _HTML)
    _, added = _add_url(client, ahold, _A)
    web.calls.clear()
    blocked_calls: list[object] = []

    def blocked(*args: object, **kwargs: object) -> NoReturn:
        blocked_calls.append(args)
        raise OSError("netwerk geblokkeerd")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(urllib.request, "urlopen", blocked)

    assert _origins(_get(client, ahold, added["id"])) == [_A]
    passages = _passages(client, ahold, added["id"])
    restarted = client.post(f"{_documents(ahold)}/{added['id']}/extraction", headers=_HEADERS)
    assert restarted.status_code == 202
    assert _passages(client, ahold, added["id"]) == passages
    assert cli._run(runtime, cli._parser().parse_args(["bevestiging", str(ahold)]), None) == 0

    assert web.calls == []
    assert blocked_calls == []

    deleted = client.delete(f"{_documents(ahold)}/{added['id']}", headers=_HEADERS)
    assert deleted.status_code == 204
    assert _count(test_database_url, "document_origins") == 0


def test_adding_from_a_url_runs_with_the_rights_of_the_api_role(
    runtime: Runtime, web: FakeWeb, test_database_url: str, tmp_path: Path
) -> None:
    """Toevoegen, herkomst erbij en wissen met elke verbinding als aimm_app (zoals `api`)."""
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    web.serve(_A, _HTML)
    web.serve(_B, _HTML)
    as_app = make_url(test_database_url).update_query_dict({"options": "-c role=aimm_app"})
    url = as_app.render_as_string(hide_password=False)
    app_runtime = Runtime(Settings(database_url=url, documents_dir=tmp_path / "docs"), web=web)
    auth = AuthSettings(api_key=SecretStr(_KEY), web_origin=_ORIGIN)
    try:
        app_client = TestClient(build_app(app_runtime, auth))
        created = _add_url(app_client, ahold, _A)
        known = _add_url(app_client, ahold, _B)
        document_id = created[1]["id"]
        deleted = app_client.delete(f"{_documents(ahold)}/{document_id}", headers=_HEADERS)
    finally:
        app_runtime.dispose()

    assert (created[0], known[0], _origins(known[1])) == (201, 200, [_A, _B])
    assert deleted.status_code == 204
    assert _count(test_database_url, "document_origins") == 0
