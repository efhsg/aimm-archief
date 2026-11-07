"""Een document verwijderen tegen PostgreSQL, via de HTTP-grens en een tijdelijke documentmap.

Risico's: tekst of metadata die achterblijft, een gedeeld bestand dat bij het andere
aandeel verdwijnt (ook bij een gelijktijdige toevoeging), een verwijdering over de
dossiergrens, een bestand dat binnen of vóór de commit verdwijnt, een mislukte
bestandsverwijdering die het verwijderen terugdraait, en een extractie die na het
verwijderen toch tekst vastlegt; en dat de hele keten werkt met de rechten van `aimm_app`.
"""

import logging
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import BinaryIO
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Connection, Engine, create_engine, event, make_url, text
from test_security_identity import AHOLD, ASML

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.evidence.adapters.files import LocalDocumentFiles
from aimm.evidence.adapters.pdf_text import PdfText
from aimm.evidence.api import DocumentReader, DocumentStorage, Evidence
from aimm.evidence.contracts import DocumentNotFoundError, DocumentUpload

pytestmark = pytest.mark.integration

_KEY = "e" * 64
_HEADERS = {"Authorization": f"Bearer {_KEY}"}
_TEXT = b"Notulen AVA, synthetisch.\n\nTweede passage.\n"
_PDF = b"%PDF-1.7\nsynthetisch jaarverslag\n%%EOF\n"


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    (tmp_path / "docs").mkdir()
    runtime = Runtime(Settings(database_url=test_database_url, documents_dir=tmp_path / "docs"))
    yield runtime
    runtime.dispose()


def _client(runtime: Runtime) -> TestClient:
    auth = AuthSettings(api_key=SecretStr(_KEY), web_origin="http://aimm-test.localhost")
    return TestClient(build_app(runtime, auth))


@pytest.fixture
def client(runtime: Runtime) -> TestClient:
    return _client(runtime)


def _document(security_id: UUID, document_id: object = "") -> str:
    return f"/api/v1/securities/{security_id}/documents" + (
        f"/{document_id}" if document_id else ""
    )


def _upload(
    client: TestClient, security_id: UUID, content: bytes = _TEXT, media_type: str = "text/plain"
) -> dict[str, object]:
    response = client.post(
        _document(security_id),
        params={"filename": "bron.txt", "source_type": "jaarverslag"},
        content=content,
        headers=_HEADERS | {"Content-Type": media_type},
    )
    assert response.status_code in {200, 201}, response.text
    body: dict[str, object] = response.json()
    return body


def _delete(client: TestClient, security_id: UUID, document_id: object) -> int:
    return client.delete(_document(security_id, document_id), headers=_HEADERS).status_code


def _rows(url: str) -> tuple[int, int, int]:
    """Aantal documenten, extracties en passages, over alle aandelen."""
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            documents, extractions, passages = connection.execute(
                text(
                    "SELECT (SELECT count(*) FROM evidence.documents), "
                    "(SELECT count(*) FROM evidence.document_extractions), "
                    "(SELECT count(*) FROM evidence.document_passages)"
                )
            ).one()
            return int(documents), int(extractions), int(passages)
    finally:
        engine.dispose()


def _files(tmp_path: Path) -> list[Path]:
    return sorted(path for path in (tmp_path / "docs").rglob("*") if path.is_file())


def _file(tmp_path: Path, report: dict[str, object]) -> Path:
    sha256 = str(report["sha256"])
    return tmp_path / "docs" / sha256[:2] / sha256


def test_delete_removes_document_text_and_unused_file(
    runtime: Runtime, client: TestClient, test_database_url: str, tmp_path: Path
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    report = _upload(client, ahold)
    kept = _upload(client, ahold, _PDF, "application/pdf")
    passage = f"{_document(ahold, report['id'])}/passages/1"
    assert client.get(passage, headers=_HEADERS).json()["text"] == "Notulen AVA, synthetisch."
    assert _rows(test_database_url) == (2, 2, 2)

    assert _delete(client, ahold, report["id"]) == 204

    assert _rows(test_database_url) == (1, 1, 0)
    assert _files(tmp_path) == [_file(tmp_path, kept)]
    assert client.get(_document(ahold, report["id"]), headers=_HEADERS).status_code == 404
    assert client.get(passage, headers=_HEADERS).status_code == 404
    extraction = client.post(f"{_document(ahold, report['id'])}/extraction", headers=_HEADERS)
    assert extraction.status_code == 404
    listed = client.get(_document(ahold), headers=_HEADERS).json()
    assert [d["id"] for d in listed] == [kept["id"]]


def test_a_shared_file_stays_until_the_last_document_is_deleted(
    runtime: Runtime, client: TestClient, tmp_path: Path
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    asml = use_cases.create_security(runtime.securities, ASML).id
    at_ahold = _upload(client, ahold)
    at_asml = _upload(client, asml)
    assert at_ahold["id"] != at_asml["id"]

    assert _delete(client, ahold, at_ahold["id"]) == 204

    download = client.get(_document(asml, at_asml["id"]), headers=_HEADERS)
    assert (download.status_code, download.content) == (200, _TEXT)
    assert _files(tmp_path) == [_file(tmp_path, at_asml)]
    assert _delete(client, asml, at_asml["id"]) == 204
    assert _files(tmp_path) == []


def test_unknown_deleted_or_foreign_document_gives_404_and_changes_nothing(
    runtime: Runtime, client: TestClient, test_database_url: str, tmp_path: Path
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    asml = use_cases.create_security(runtime.securities, ASML).id
    gone = _upload(client, ahold, _PDF, "application/pdf")
    assert _delete(client, ahold, gone["id"]) == 204
    own = _upload(client, ahold)
    foreign = _upload(client, asml, _PDF, "application/pdf")
    before = (_rows(test_database_url), _files(tmp_path))

    for security_id, document_id in (
        (ahold, uuid4()),
        (ahold, gone["id"]),
        (ahold, foreign["id"]),
        (asml, own["id"]),
        (uuid4(), own["id"]),
    ):
        response = client.delete(_document(security_id, document_id), headers=_HEADERS)
        assert (response.status_code, response.json()["detail"]) == (404, "Document niet gevonden")

    assert (_rows(test_database_url), _files(tmp_path)) == before
    for security_id, report in ((ahold, own), (asml, foreign)):
        assert client.get(_document(security_id, report["id"]), headers=_HEADERS).status_code == 200


def test_the_same_file_can_be_added_again_as_a_new_document(
    runtime: Runtime, client: TestClient, tmp_path: Path
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    first = _upload(client, ahold)
    assert _delete(client, ahold, first["id"]) == 204

    again = use_cases.add_document(
        runtime.securities,
        runtime.evidence,
        runtime.document_storage,
        runtime.document_file_lock,
        ahold,
        DocumentUpload("bron.txt", "text/plain", _TEXT, "jaarverslag"),
        datetime.now(UTC),
    )

    assert again.created
    assert str(again.document.id) != first["id"]
    assert again.document.extraction is not None
    assert again.document.extraction.status == "bezig"
    assert _file(tmp_path, first).read_bytes() == _TEXT


def test_an_extraction_that_ends_after_the_delete_leaves_nothing(
    runtime: Runtime, client: TestClient, test_database_url: str, tmp_path: Path
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    document_id = UUID(str(_upload(client, ahold)["id"]))
    started = use_cases.start_extraction(runtime.evidence, ahold, document_id, datetime.now(UTC))
    deleted = False

    class DeletingWhileReading(LocalDocumentFiles):
        """Het verwijderen valt tussen het ophalen van de bron en het vastleggen."""

        def open(self, storage_ref: str) -> BinaryIO:
            nonlocal deleted
            content = super().open(storage_ref)
            assert _delete(client, ahold, document_id) == 204
            deleted = True
            return content

    reader = DocumentReader(DeletingWhileReading(tmp_path / "docs"), PdfText())
    recorded = use_cases.run_extraction(
        runtime.evidence, reader, ahold, document_id, started.run_id, lambda: datetime.now(UTC)
    )

    assert deleted
    assert recorded is None
    assert _rows(test_database_url) == (0, 0, 0)


def test_the_file_is_removed_only_after_the_commit_and_outside_a_transaction(
    runtime: Runtime, client: TestClient, test_database_url: str, tmp_path: Path
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    report = _upload(client, ahold)
    open_now = 0
    removed: list[str] = []

    @contextmanager
    def counted() -> Iterator[Evidence]:
        nonlocal open_now
        with runtime.evidence() as evidence:
            open_now += 1
            try:
                yield evidence
            finally:
                open_now -= 1

    class CheckedFiles(LocalDocumentFiles):
        def remove(self, storage_ref: str) -> None:
            assert open_now == 0, "bestand verwijderd binnen een open transactie"
            assert _rows(test_database_url) == (0, 0, 0), "bestand verwijderd vóór de commit"
            removed.append(storage_ref)
            super().remove(storage_ref)

    open_evidence: Callable[[], AbstractContextManager[Evidence]] = counted
    use_cases.delete_document(
        open_evidence,
        DocumentStorage(CheckedFiles(tmp_path / "docs")),
        runtime.document_file_lock,
        ahold,
        UUID(str(report["id"])),
    )

    assert removed == [f"{str(report['sha256'])[:2]}/{report['sha256']}"]
    assert _files(tmp_path) == []


def test_a_failed_file_removal_keeps_the_document_deleted(
    runtime: Runtime,
    test_database_url: str,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    added = use_cases.add_document(
        runtime.securities,
        runtime.evidence,
        runtime.document_storage,
        runtime.document_file_lock,
        ahold,
        DocumentUpload("bron.txt", "text/plain", _TEXT, "jaarverslag"),
        datetime.now(UTC),
    ).document
    report: dict[str, object] = {"id": str(added.id), "sha256": added.sha256}

    class FailingFiles(LocalDocumentFiles):
        def remove(self, storage_ref: str) -> None:
            raise PermissionError(storage_ref)

    # Direct aan de logger: `aimm` propageert niet naar de root na `_configure_logging`, en
    # `fileConfig` in migrations/env.py schakelt bij het migreren in de fixture bestaande
    # loggers uit (alleen in de test; in productie migreert een aparte container).
    logger = logging.getLogger(use_cases.__name__)
    monkeypatch.setattr(logger, "disabled", False)
    logger.addHandler(caplog.handler)
    try:
        use_cases.delete_document(
            runtime.evidence,
            DocumentStorage(FailingFiles(tmp_path / "docs")),
            runtime.document_file_lock,
            ahold,
            UUID(str(report["id"])),
        )
    finally:
        logger.removeHandler(caplog.handler)

    assert _rows(test_database_url) == (0, 0, 0)
    assert _files(tmp_path) == [_file(tmp_path, report)]  # een wees-bestand, aanvaardbaar
    assert "niet opgeruimd" in caplog.text
    assert "PermissionError" in caplog.text
    with pytest.raises(DocumentNotFoundError):
        use_cases.open_document(runtime.evidence, ahold, UUID(str(report["id"])))


def _waiting_for_a_lock(url: str) -> bool:
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            return bool(
                connection.execute(
                    text(
                        "SELECT EXISTS (SELECT 1 FROM pg_locks "
                        "WHERE locktype = 'advisory' AND NOT granted)"
                    )
                ).scalar_one()
            )
    finally:
        engine.dispose()


def test_adding_the_same_file_elsewhere_during_a_delete_never_loses_the_file(
    runtime: Runtime, client: TestClient, test_database_url: str, tmp_path: Path
) -> None:
    """Een toevoeging bij ASML heeft het (nog bestaande) bestand al weggeschreven, maar haar
    document nog niet vastgelegd, terwijl het enige andere document wordt verwijderd."""
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    asml = use_cases.create_security(runtime.securities, ASML).id
    at_ahold = _upload(client, ahold)
    stored, release = threading.Event(), threading.Event()
    errors: list[BaseException] = []
    added: list[UUID] = []

    class HeldFiles(LocalDocumentFiles):
        def store(self, sha256: str, content: bytes) -> str:
            storage_ref = super().store(sha256, content)
            stored.set()
            assert release.wait(30)
            return storage_ref

    def run(work: Callable[[], object]) -> threading.Thread:
        def target() -> None:
            try:
                work()
            except BaseException as error:  # de test toetst dit hieronder
                errors.append(error)

        thread = threading.Thread(target=target)
        thread.start()
        return thread

    adder = run(
        lambda: added.append(
            use_cases.add_document(
                runtime.securities,
                runtime.evidence,
                DocumentStorage(HeldFiles(tmp_path / "docs")),
                runtime.document_file_lock,
                asml,
                DocumentUpload("bron.txt", "text/plain", _TEXT, "jaarverslag"),
                datetime.now(UTC),
            ).document.id
        )
    )
    assert stored.wait(30)
    deleter = run(
        lambda: use_cases.delete_document(
            runtime.evidence,
            runtime.document_storage,
            runtime.document_file_lock,
            ahold,
            UUID(str(at_ahold["id"])),
        )
    )
    # Het verwijderen is gecommit en wacht op het alleenrecht op het bestand (of is, zonder
    # dat alleenrecht, al klaar: dan verdwijnt het bestand onder de toevoeging uit).
    deadline = time.monotonic() + 30
    while not (
        _rows(test_database_url)[0] == 0
        and (_waiting_for_a_lock(test_database_url) or not deleter.is_alive())
    ):
        assert time.monotonic() < deadline, "het verwijderen kwam niet tot de controle"
        time.sleep(0.05)
    release.set()
    adder.join(30)
    deleter.join(30)

    assert errors == []
    download = client.get(_document(asml, added[0]), headers=_HEADERS)
    assert (download.status_code, download.content) == (200, _TEXT)
    assert _files(tmp_path) == [_file(tmp_path, at_ahold)]


def test_the_api_role_may_delete_a_document_but_not_change_its_file(
    test_database_url: str,
) -> None:
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            privileges = connection.execute(
                text(
                    "SELECT has_table_privilege('aimm_app', 'evidence.documents', 'DELETE'), "
                    "has_column_privilege('aimm_app', 'evidence.documents', 'sha256', 'UPDATE'), "
                    "has_column_privilege('aimm_app', 'evidence.documents', 'storage_ref', "
                    "'UPDATE')"
                )
            ).one()
    finally:
        engine.dispose()
    assert tuple(privileges) == (True, False, False)


def _membership(url: str) -> tuple[bool, bool]:
    """(mag omschakelen naar aimm_app, erft de rechten van aimm_app) voor de testrol."""
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            may_set, inherits = connection.execute(
                text(
                    "SELECT pg_has_role(current_user, 'aimm_app', 'SET'), "
                    "pg_has_role(current_user, 'aimm_app', 'USAGE')"
                )
            ).one()
            return bool(may_set), bool(inherits)
    finally:
        engine.dispose()


def test_the_delete_chain_runs_with_the_rights_of_the_api_role(
    runtime: Runtime, client: TestClient, test_database_url: str, tmp_path: Path
) -> None:
    """Het verwijderen via HTTP, met elke verbinding omgeschakeld naar aimm_app (zoals `api`).

    Opzet en controles draaien als eigenaar aimm_test; alleen het verwijderen als aimm_app.
    """
    membership = _membership(test_database_url)
    if membership != (True, False):
        pytest.fail(
            f"aimm_test moet zonder overerving kunnen omschakelen naar aimm_app, maar is "
            f"(SET, overerving) = {membership}; zie README: Databaserollen (AIMM_DB_TEST_AS_APP)"
        )
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    report = _upload(client, ahold)
    documents, extractions, passages = _rows(test_database_url)
    assert (documents, extractions) == (1, 1)
    assert passages > 0

    as_app = make_url(test_database_url).update_query_dict({"options": "-c role=aimm_app"})
    url = as_app.render_as_string(hide_password=False)
    app_runtime = Runtime(Settings(database_url=url, documents_dir=tmp_path / "docs"))
    executed: list[tuple[str, str]] = []  # (opdracht, current_user tijdens die opdracht)

    def record(conn: Connection, _cursor: object, statement: str, *_: object) -> None:
        if statement != "SELECT current_user":
            user = conn.exec_driver_sql("SELECT current_user").scalar_one()
            executed.append((" ".join(statement.split()), str(user)))

    event.listen(Engine, "after_cursor_execute", record)
    try:
        status = _delete(_client(app_runtime), ahold, report["id"])
    finally:
        event.remove(Engine, "after_cursor_execute", record)
        app_runtime.dispose()

    assert status == 204
    assert {user for _, user in executed} == {"aimm_app"}
    statements = [statement for statement, _ in executed]
    for expected in (
        "DELETE FROM evidence.document_passages",
        "DELETE FROM evidence.document_extractions",
        "DELETE FROM evidence.documents",
        "SELECT pg_advisory_lock",  # het opruimen na de commit, onder het alleenrecht
        "SELECT EXISTS (SELECT 1 FROM evidence.documents",
    ):
        assert any(s.startswith(expected) for s in statements), expected
    assert _rows(test_database_url) == (0, 0, 0)
    assert _files(tmp_path) == []
