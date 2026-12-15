"""Een document verwijderen tegen PostgreSQL, via de HTTP-grens en een tijdelijke documentmap.

Risico's: tekst of metadata die achterblijft, een gedeeld bestand dat bij het andere
aandeel verdwijnt (ook bij een gelijktijdige toevoeging), een verwijdering over de
dossiergrens, een bestand dat binnen of vóór de commit verdwijnt, een mislukte
bestandsverwijdering die het verwijderen terugdraait, en een extractie die na het
verwijderen toch tekst vastlegt; en dat de hele keten werkt met de rechten van `aimm_app`.
"""

from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from test_security_identity import AHOLD, ASML

from aimm.application import use_cases, verwijderen
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.evidence import Evidence
from aimm.application.http import build_app
from aimm.application.use_cases import Dossier
from aimm.evidence.adapters.files import LocalDocumentFiles
from aimm.evidence.api import DocumentStorage

pytestmark = pytest.mark.integration

_KEY = "e" * 64
_HEADERS = {"Authorization": f"Bearer {_KEY}"}
_TEXT = b"Notulen AVA, synthetisch.\n\nTweede passage.\n"
_PDF = b"%PDF-1.7\nsynthetisch jaarverslag\n%%EOF\n"
_BEVESTIGD = verwijderen.Bevestiging("verwijderen")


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


_CONFIRMED: dict[str, str | int] = {
    "uitkomst": "verwijderen",
    "waarnemingen": 0,
}


def _delete(client: TestClient, security_id: UUID, document_id: object) -> int:
    response = client.delete(
        _document(security_id, document_id), params=_CONFIRMED, headers=_HEADERS
    )
    return response.status_code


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

    @contextmanager
    def counted_dossier() -> Iterator[Dossier]:
        nonlocal open_now
        with runtime.dossier() as dossier:
            open_now += 1
            try:
                yield dossier
            finally:
                open_now -= 1

    class CheckedFiles(LocalDocumentFiles):
        def remove(self, storage_ref: str) -> None:
            assert open_now == 0, "bestand verwijderd binnen een open transactie"
            assert _rows(test_database_url) == (0, 0, 0), "bestand verwijderd vóór de commit"
            removed.append(storage_ref)
            super().remove(storage_ref)

    open_evidence: Callable[[], AbstractContextManager[Evidence]] = counted
    verwijderen.document_verwijderen(
        counted_dossier,
        open_evidence,
        DocumentStorage(CheckedFiles(tmp_path / "docs")),
        runtime.document_file_lock,
        ahold,
        UUID(str(report["id"])),
        _BEVESTIGD,
    )

    assert removed == [f"{str(report['sha256'])[:2]}/{report['sha256']}"]
    assert _files(tmp_path) == []
