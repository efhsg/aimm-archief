"""Document toevoegen vanaf een URL tegen PostgreSQL, via de HTTP-grens en een nepbron.

Risico's: een tweede opslag- of extractieroute naast de upload, een dubbel document of
gewijzigde herkomst bij dezelfde inhoud, herkomst die verdwijnt of wijzigt, een andere
uitkomst bij herextractie zonder netwerk, een request met ongeldige invoer, een weigering
die toch iets achterlaat, en een lees- of extractiepad dat het web aanspreekt.
"""

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from test_security_identity import AHOLD

from aimm.application import use_cases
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
_CONFIRMED: dict[str, str | int] = {
    "uitkomst": "verwijderen",
    "waarnemingen": 0,
    "ingetrokken_keuzes": 0,
}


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


def test_invalid_input_or_a_refused_source_fetches_or_stores_nothing(
    runtime: Runtime, client: TestClient, web: FakeWeb, test_database_url: str, tmp_path: Path
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    web.serve(_A, _HTML)

    for wrong in ({"source_type": "blog"},):
        status, _ = _add_url(client, ahold, _A, **wrong)
        assert status == 422, wrong
    assert web.calls == []

    web.answers[_A] = WebSourceRefusedError("het adres van de host is niet toegestaan")
    web.answers[_B] = WebSourceUnavailableError("HTTP 404")
    refused = _add_url(client, ahold, _A)
    unavailable = _add_url(client, ahold, _B)

    assert (refused[0], unavailable[0]) == (422, 502)
    assert refused[1]["detail"]
    assert unavailable[1]["detail"]
    assert web.calls == [_A, _B]
    assert _count(test_database_url, "documents") == 0
    assert list((tmp_path / "docs").rglob("*")) == []
