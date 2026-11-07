"""Documenten per aandeel tegen PostgreSQL, via de HTTP-grens en een tijdelijke documentmap.

Risico's: inhoud over de dossiergrens, gewijzigde bytes, dubbele documenten (ook
gelijktijdig), een weigering die toch metadata achterlaat, een opgeslagen verwijzing
die een bestand buiten de documentmap oplevert, en een brontypecorrectie die meer
wijzigt dan brontype en omschrijving.
"""

import hashlib
import threading
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from test_security_identity import AHOLD, ASML

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.evidence.adapters.files import LocalDocumentFiles
from aimm.evidence.api import DocumentStorage
from aimm.evidence.contracts import DOCUMENT_MAX_BYTES, DOCUMENT_SOURCE_TYPES, DocumentUpload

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
    unknown = client.get(f"{_documents(ahold)}/{uuid4()}", headers=_HEADERS)
    assert unknown.status_code == 404
    assert unknown.json()["detail"] == "Document niet gevonden"


def test_same_file_twice_also_concurrently_gives_one_document_per_dossier(
    runtime: Runtime, client: TestClient, test_database_url: str
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    asml = use_cases.create_security(runtime.securities, ASML).id
    upload = DocumentUpload("jaarverslag.pdf", "application/pdf", _PDF, "jaarverslag")
    start = threading.Barrier(4)
    ids: list[UUID] = []

    def add() -> None:
        start.wait()
        added = use_cases.add_document(
            runtime.securities,
            runtime.evidence,
            runtime.document_storage,
            runtime.document_file_lock,
            ahold,
            upload,
            datetime.now(UTC),
        )
        ids.append(added.document.id)

    threads = [threading.Thread(target=add) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(ids) == 4 and len(set(ids)) == 1
    status, again = _upload(client, ahold, "andere-naam.pdf", _PDF, "application/pdf")
    assert (status, again["id"]) == (200, str(ids[0]))
    assert _upload(client, asml, "jaarverslag.pdf", _PDF, "application/pdf")[0] == 201
    assert _document_rows(test_database_url) == 2


def test_file_is_stored_outside_every_open_transaction(runtime: Runtime, tmp_path: Path) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    open_now = 0

    def counted[T](
        open_context: Callable[[], AbstractContextManager[T]],
    ) -> Callable[[], AbstractContextManager[T]]:
        @contextmanager
        def opened() -> Iterator[T]:
            nonlocal open_now
            with open_context() as api:
                open_now += 1
                try:
                    yield api
                finally:
                    open_now -= 1

        return opened

    class CheckedFiles(LocalDocumentFiles):
        def store(self, sha256: str, content: bytes) -> str:
            assert open_now == 0, "bestand weggeschreven binnen een open transactie"
            return super().store(sha256, content)

    added = use_cases.add_document(
        counted(runtime.securities),
        counted(runtime.evidence),
        DocumentStorage(CheckedFiles(tmp_path / "docs")),
        runtime.document_file_lock,
        ahold,
        DocumentUpload("jaarverslag.pdf", "application/pdf", _PDF, "jaarverslag"),
        datetime.now(UTC),
    )

    assert added.created
    assert (
        tmp_path / "docs" / added.document.sha256[:2] / added.document.sha256
    ).read_bytes() == _PDF


def test_refusals_leave_no_metadata_and_no_file(
    runtime: Runtime, client: TestClient, test_database_url: str, tmp_path: Path
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    refused = [
        (ahold, b"", "application/pdf", 422, "leeg"),
        (ahold, b"%PDF-" + b"0" * DOCUMENT_MAX_BYTES, "application/pdf", 413, "50 MB"),
        (ahold, b"<html>", "text/html", 422, "PDF of platte tekst"),
        (ahold, b"<html>%PDF-", "application/pdf", 422, "%PDF-"),
        (ahold, b"caf\xe9", "text/plain", 422, "UTF-8"),
        (uuid4(), _PDF, "application/pdf", 404, "Effect niet gevonden"),
    ]

    for security_id, content, media_type, expected, message in refused:
        status, body = _upload(client, security_id, "x.pdf", content, media_type)
        assert (status, message in str(body["detail"])) == (expected, True)
    wrong_sources = [
        ({}, "source_type"),
        ({"source_type": "blog"}, "source_type"),
        ({"source_type": "overig"}, "korte omschrijving"),
        ({"source_type": "overig", "source_description": "  "}, "korte omschrijving"),
        ({"source_type": "overig", "source_description": "\x00"}, "NUL-teken"),
        ({"source_type": "jaarverslag", "source_description": "FY2025"}, "Alleen bij"),
    ]
    for source, message in wrong_sources:
        status, body = _upload(client, ahold, "x.pdf", _PDF, "application/pdf", source)
        assert (status, message in str(body["detail"])) == (422, True)

    assert _document_rows(test_database_url) == 0
    assert list((tmp_path / "docs").rglob("*")) == []


def test_unsafe_filename_never_reaches_the_storage_path(
    runtime: Runtime, client: TestClient, tmp_path: Path
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    name = '../../buiten\r\nX-Kop: ja\x07"; café.txt'

    status, report = _upload(client, ahold, name, _TEXT, "text/plain")

    assert status == 201
    assert report["filename"] == 'buitenX-Kop: ja"; café.txt'
    stored = [p for p in tmp_path.rglob("*") if p.is_file()]
    assert stored == [tmp_path / "docs" / str(report["sha256"])[:2] / str(report["sha256"])]
    download = client.get(f"{_documents(ahold)}/{report['id']}", headers=_HEADERS)
    assert download.content == _TEXT
    assert "x-kop" not in download.headers
    disposition = download.headers["content-disposition"]
    assert disposition == (
        'attachment; filename="buitenX-Kop: ja__ caf_.txt"; '
        "filename*=UTF-8''buitenX-Kop%3A%20ja%22%3B%20caf%C3%A9.txt"
    )


def test_missing_file_or_reference_outside_the_map_gives_an_explained_error(
    runtime: Runtime, client: TestClient, test_database_url: str, tmp_path: Path
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    _, report = _upload(client, ahold, "jaarverslag.pdf", _PDF, "application/pdf")
    sha256 = str(report["sha256"])
    (tmp_path / "docs" / sha256[:2] / sha256).unlink()

    missing = client.get(f"{_documents(ahold)}/{report['id']}", headers=_HEADERS)
    assert missing.status_code == 500
    assert (
        missing.json()["detail"] == "Het bestand van dit document ontbreekt in de documentopslag."
    )
    assert "Traceback" not in missing.text

    (tmp_path / "geheim.txt").write_bytes(b"buiten de documentmap")
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        for reference in ("../geheim.txt", str(tmp_path / "geheim.txt")):
            with engine.begin() as connection:  # als eigenaar; aimm_app mag dit niet
                connection.execute(
                    text("UPDATE evidence.documents SET storage_ref = :ref WHERE id = :id"),
                    {"ref": reference, "id": report["id"]},
                )
            outside = client.get(f"{_documents(ahold)}/{report['id']}", headers=_HEADERS)
            assert outside.status_code == 500
            assert b"buiten de documentmap" not in outside.content
    finally:
        engine.dispose()


def test_each_source_type_is_stored_and_the_same_file_keeps_its_source(
    runtime: Runtime, client: TestClient
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    added: dict[str, str] = {}
    for number, source_type in enumerate(DOCUMENT_SOURCE_TYPES):
        source: dict[str, str] = {"source_type": source_type}
        if source_type == "overig":
            source["source_description"] = " Notulen AVA "
        status, report = _upload(
            client, ahold, f"{source_type}.txt", f"bron {number}\n".encode(), "text/plain", source
        )
        assert (status, report["source_type"]) == (201, source_type)
        added[str(report["id"])] = source_type

    listed = client.get(_documents(ahold), headers=_HEADERS).json()
    assert {d["id"]: d["source_type"] for d in listed} == added
    assert {d["source_type"]: d["source_description"] for d in listed}["overig"] == "Notulen AVA"
    assert {d["source_description"] for d in listed if d["source_type"] != "overig"} == {None}

    status, again = _upload(
        client, ahold, "kopie.txt", b"bron 0\n", "text/plain", {"source_type": "presentatie"}
    )
    assert (status, again["source_type"], again["filename"]) == (
        200,
        "jaarverslag",
        "jaarverslag.txt",
    )


def test_correcting_the_source_changes_only_source_type_and_description(
    runtime: Runtime, client: TestClient, tmp_path: Path
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    asml = use_cases.create_security(runtime.securities, ASML).id
    _, before = _upload(client, ahold, "jaarverslag.pdf", _PDF, "application/pdf")
    document = f"{_documents(ahold)}/{before['id']}"
    patch = _HEADERS | {"Content-Type": "application/json"}

    changed = client.patch(
        document, json={"source_type": "overig", "source_description": "Notulen"}, headers=patch
    )
    assert changed.status_code == 200
    after = changed.json()
    assert (after["source_type"], after["source_description"]) == ("overig", "Notulen")
    unchanged = ("id", "security_id", "filename", "media_type", "size_bytes", "sha256", "added_at")
    assert {key: after[key] for key in unchanged} == {key: before[key] for key in unchanged}
    back = client.patch(document, json={"source_type": "presentatie"}, headers=patch).json()
    assert (back["source_type"], back["source_description"]) == ("presentatie", None)
    assert client.get(document, headers=_HEADERS).content == _PDF
    assert [p for p in tmp_path.rglob("*") if p.is_file()] == [
        tmp_path / "docs" / str(before["sha256"])[:2] / str(before["sha256"])
    ]
    status, again = _upload(client, ahold, "kopie.pdf", _PDF, "application/pdf")
    assert (status, again["source_type"]) == (200, "presentatie")

    for url in (f"{_documents(asml)}/{before['id']}", f"{_documents(ahold)}/{uuid4()}"):
        missing = client.patch(url, json={"source_type": "jaarverslag"}, headers=patch)
        assert (missing.status_code, missing.json()["detail"]) == (404, "Document niet gevonden")
    for body in (
        {"source_type": "blog"},
        {"source_type": "overig"},
        {"source_type": "overig", "source_description": "Notulen\x00"},
        {"source_type": "jaarverslag", "source_description": "FY2025"},
        {"source_type": "jaarverslag", "sha256": "0" * 64},
    ):
        assert client.patch(document, json=body, headers=patch).status_code == 422
    listed = client.get(_documents(ahold), headers=_HEADERS).json()
    assert [(d["source_type"], d["sha256"]) for d in listed] == [("presentatie", before["sha256"])]


@pytest.mark.parametrize("test_database_url", ["0006"], indirect=True)
def test_forward_migration_marks_existing_documents_as_not_yet_classified(
    test_database_url: str,
) -> None:
    engine = create_engine(test_database_url, hide_parameters=True)
    insert = text(
        "INSERT INTO evidence.documents (id, security_id, filename, media_type, size_bytes, "
        "sha256, storage_ref, added_at) VALUES (:id, :security_id, 'oud.pdf', "
        "'application/pdf', 10, :sha256, 'ab/x', now())"
    )
    try:
        with engine.begin() as connection:
            connection.execute(insert, {"id": uuid4(), "security_id": uuid4(), "sha256": "a" * 64})
        command.upgrade(Config("alembic.ini"), "head")
        with engine.connect() as connection:
            assert connection.execute(
                text("SELECT source_type, source_description FROM evidence.documents")
            ).all() == [("overig", "Nog niet ingedeeld")]
            privileges = connection.execute(
                text(
                    "SELECT has_column_privilege('aimm_app', 'evidence.documents', 'source_type', "
                    "'UPDATE'), has_column_privilege('aimm_app', 'evidence.documents', "
                    "'source_description', 'UPDATE'), has_column_privilege('aimm_app', "
                    "'evidence.documents', 'sha256', 'UPDATE')"
                )
            ).one()
            assert tuple(privileges) == (True, True, False)
        for source_type, description in (("blog", None), ("overig", None), ("transcript", "x")):
            with pytest.raises(IntegrityError), engine.begin() as connection:
                connection.execute(
                    text(
                        "UPDATE evidence.documents "
                        "SET source_type = :type, source_description = :description"
                    ),
                    {"type": source_type, "description": description},
                )
    finally:
        engine.dispose()
