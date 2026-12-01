"""Documenten per aandeel tegen PostgreSQL, via de HTTP-grens en een tijdelijke documentmap.

Kern: opgeslagen bytes blijven ongewijzigd en binnen hun dossier. Risico's: inhoud over de
dossiergrens, gewijzigde bytes, dubbele documenten (ook gelijktijdig), een weigering die
toch metadata achterlaat, een onveilige bestandsnaam, een brontypecorrectie die meer
wijzigt dan brontype en omschrijving, en een migratie die bestaande documenten verliest.
"""

import hashlib
from collections.abc import Iterator
from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from test_security_identity import AHOLD, ASML

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app

pytestmark = pytest.mark.integration

_KEY = "c" * 64
_ORIGIN = "http://aimm-test.localhost:8504"
_HEADERS = {"Authorization": f"Bearer {_KEY}"}
_PDF = b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\nsynthetisch jaarverslag\n\x00\xff%%EOF\n"
_TEXT = "Notulen AVA — synthetisch\r\n".encode()


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    runtime = Runtime(Settings(database_url=test_database_url, documents_dir=tmp_path / "docs"))
    (tmp_path / "docs").mkdir()
    yield runtime
    runtime.dispose()


@pytest.fixture
def client(runtime: Runtime) -> TestClient:
    auth = AuthSettings(api_key=SecretStr(_KEY), web_origin=_ORIGIN)
    return TestClient(build_app(runtime, auth))


def _documents(security_id: UUID) -> str:
    return f"/api/v1/securities/{security_id}/documents"


def _upload(  # noqa: PLR0913, PLR0917 — elke uploadparameter is een eigen argument
    client: TestClient,
    security_id: UUID,
    name: str,
    content: bytes,
    media_type: str,
    source: dict[str, str] | None = None,
) -> tuple[int, dict[str, object]]:
    response = client.post(
        _documents(security_id),
        params={"filename": name} | ({"source_type": "jaarverslag"} if source is None else source),
        content=content,
        headers=_HEADERS | {"Content-Type": media_type},
    )
    return response.status_code, response.json()


def _document_rows(url: str) -> int:
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            return int(connection.execute(text("SELECT count(*) FROM evidence.documents")).one()[0])
    finally:
        engine.dispose()


def test_each_dossier_shows_and_returns_only_its_own_unchanged_document(
    runtime: Runtime, client: TestClient
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    asml = use_cases.create_security(runtime.securities, ASML).id

    status, report = _upload(client, ahold, "jaarverslag.pdf", _PDF, "application/pdf")
    assert status == 201
    assert report["sha256"] == hashlib.sha256(_PDF).hexdigest()
    assert report["size_bytes"] == len(_PDF)
    assert _upload(client, asml, "notulen.txt", _TEXT, "text/plain")[0] == 201

    listed = client.get(_documents(ahold), headers=_HEADERS).json()
    assert [(d["filename"], d["media_type"]) for d in listed] == [
        ("jaarverslag.pdf", "application/pdf")
    ]
    assert [d["filename"] for d in client.get(_documents(asml), headers=_HEADERS).json()] == [
        "notulen.txt"
    ]

    download = client.get(f"{_documents(ahold)}/{report['id']}", headers=_HEADERS)
    assert download.status_code == 200
    assert download.content == _PDF
    assert hashlib.sha256(download.content).hexdigest() == report["sha256"]
    assert download.headers["content-type"] == "application/pdf"
    assert download.headers["content-disposition"].startswith("attachment;")
    assert download.headers["x-content-type-options"] == "nosniff"

    across = client.get(f"{_documents(asml)}/{report['id']}", headers=_HEADERS)
    assert across.status_code == 404
    assert b"synthetisch" not in across.content


def test_refusals_leave_no_metadata_and_no_file(
    runtime: Runtime, client: TestClient, test_database_url: str, tmp_path: Path
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    refused = [(ahold, b"", "application/pdf", 422)]

    for security_id, content, media_type, expected in refused:
        assert _upload(client, security_id, "x.pdf", content, media_type)[0] == expected

    assert _document_rows(test_database_url) == 0
    assert list((tmp_path / "docs").rglob("*")) == []
