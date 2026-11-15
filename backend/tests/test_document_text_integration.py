"""Tekstextractie tegen PostgreSQL en de echte pdftotext uit de testimage (F2.8).

Synthetische bestanden uit `pdf_samples`; geen echte documenten. `BackgroundTasks` draait
in de TestClient na het antwoord en vóór de terugkeer, dus de uitkomst is direct leesbaar.

Risico's: tekst op de verkeerde pagina, een scan of kapot bestand dat als gelezen telt,
een proces dat na een limiet doorloopt, een herhaling die oude en nieuwe tekst mengt,
tekst over de dossiergrens, een open transactie tijdens het uitlezen, en een mislukt
vastleggen dat `bezig` laat staan of de vorige tekst half vervangt.
"""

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
from pdf_samples import pdf
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError, OperationalError
from test_security_identity import AHOLD, ASML

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.evidence.adapters.files import LocalDocumentFiles
from aimm.evidence.adapters.pdf_text import PdfText
from aimm.evidence.api import DocumentReader, Evidence, prepare_document
from aimm.evidence.contracts import Document, DocumentUpload, ExtractedText

pytestmark = pytest.mark.integration

_KEY = "d" * 64
_HEADERS = {"Authorization": f"Bearer {_KEY}"}
_REPORT = pdf(
    [
        "Netto-omzet 2025: 1.234,5 miljoen euro",
        None,
        "Dividend per aandeel (voorstel) 0,52",
    ]
)
_BIG = pdf([f"Pagina {number} met synthetische tekst" for number in range(1, 3001)])


@pytest.fixture
def make_client(
    test_database_url: str, tmp_path: Path
) -> Iterator[Callable[[PdfText | None], tuple[Runtime, TestClient]]]:
    """Een client per pdftotext-instelling; alle clients delen database en documentmap."""
    (tmp_path / "docs").mkdir()
    runtimes: list[Runtime] = []

    def make(pdf_text: PdfText | None = None) -> tuple[Runtime, TestClient]:
        settings = Settings(database_url=test_database_url, documents_dir=tmp_path / "docs")
        runtime = Runtime(settings, pdf_text=pdf_text)
        runtimes.append(runtime)
        auth = AuthSettings(api_key=SecretStr(_KEY), web_origin="http://aimm-test.localhost")
        return runtime, TestClient(build_app(runtime, auth))

    yield make
    for runtime in runtimes:
        runtime.dispose()


def _documents(security_id: UUID) -> str:
    return f"/api/v1/securities/{security_id}/documents"


def _upload(
    client: TestClient, security_id: UUID, content: bytes, media_type: str = "application/pdf"
) -> dict[str, object]:
    response = client.post(
        _documents(security_id),
        params={"filename": "bron", "source_type": "jaarverslag"},
        content=content,
        headers=_HEADERS | {"Content-Type": media_type},
    )
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def _extraction(client: TestClient, security_id: UUID, document_id: object) -> dict[str, object]:
    listed = client.get(_documents(security_id), headers=_HEADERS).json()
    found: dict[str, object] = next(d for d in listed if d["id"] == document_id)["extraction"]
    return found


def _passage(client: TestClient, security_id: UUID, document_id: object, position: int) -> object:
    response = client.get(
        f"{_documents(security_id)}/{document_id}/passages/{position}", headers=_HEADERS
    )
    return response.json()["text"] if response.status_code == 200 else response.status_code


def _pdftotext_processes() -> list[str]:
    """De opdrachtregels van alle pdftotext-processen in deze container."""
    found = []
    for entry in Path("/proc").iterdir():
        try:
            command = (entry / "cmdline").read_bytes().split(b"\x00")
        except OSError:
            continue
        if entry.name.isdigit() and command and command[0].endswith(b"pdftotext"):
            found.append(b" ".join(command).decode(errors="replace"))
    return found


def test_each_sentence_is_on_its_physical_page_also_after_an_empty_page(
    make_client: Callable[[PdfText | None], tuple[Runtime, TestClient]],
) -> None:
    runtime, client = make_client(None)
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    asml = use_cases.create_security(runtime.securities, ASML).id

    added = _upload(client, ahold, _REPORT)

    assert isinstance(added["extraction"], dict)
    assert added["extraction"]["status"] == "bezig"
    extraction = _extraction(client, ahold, added["id"])
    assert {k: extraction[k] for k in ("status", "extractor", "item_count", "empty_count")} == {
        "status": "gereed",
        "extractor": "pdftotext",
        "item_count": 3,
        "empty_count": 1,
    }
    assert str(extraction["extractor_version"])[:1].isdigit()
    assert "Netto-omzet 2025: 1.234,5 miljoen euro" in str(_passage(client, ahold, added["id"], 1))
    assert str(_passage(client, ahold, added["id"], 2)).strip() == ""
    assert "Dividend per aandeel (voorstel) 0,52" in str(_passage(client, ahold, added["id"], 3))
    assert _passage(client, ahold, added["id"], 4) == 404
    assert _passage(client, asml, added["id"], 1) == 404
    assert _passage(client, ahold, uuid4(), 1) == 404
    other = client.post(f"{_documents(asml)}/{added['id']}/extraction", headers=_HEADERS)
    assert other.status_code == 404
    assert _extraction(client, ahold, added["id"])["status"] == "gereed"


def test_scan_broken_and_password_pdf_are_never_read_and_stay_downloadable(
    make_client: Callable[[PdfText | None], tuple[Runtime, TestClient]],
) -> None:
    runtime, client = make_client(None)
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    broken = b"%PDF-1.4\nkapot, geheim-woord\n"

    scan = _extraction(client, ahold, _upload(client, ahold, pdf([None, None]))["id"])
    assert (scan["status"], scan["item_count"], scan["empty_count"]) == ("geen_tekst", 2, 2)
    failed = _upload(client, ahold, broken)
    extraction = _extraction(client, ahold, failed["id"])
    assert extraction["status"] == "mislukt"
    assert "pdftotext kon de PDF niet lezen" in str(extraction["reason"])
    assert "geheim-woord" not in str(extraction["reason"])
    download = client.get(f"{_documents(ahold)}/{failed['id']}", headers=_HEADERS)
    assert (download.status_code, download.content) == (200, broken)
    locked = _extraction(client, ahold, _upload(client, ahold, pdf(["x"], password=True))["id"])
    assert (locked["status"], locked["reason"]) == (
        "mislukt",
        "de PDF is beveiligd met een wachtwoord",
    )


def test_text_file_passages_are_numbered_in_order(
    make_client: Callable[[PdfText | None], tuple[Runtime, TestClient]],
) -> None:
    runtime, client = make_client(None)
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    content = b"Vraag van analist\n\nAntwoord CFO:\nmarge 4,1%\r\n\r\nSlot\n"

    added = _upload(client, ahold, content, "text/plain")

    extraction = _extraction(client, ahold, added["id"])
    assert (extraction["status"], extraction["extractor"], extraction["item_count"]) == (
        "gereed",
        "aimm-tekst",
        3,
    )
    assert [_passage(client, ahold, added["id"], n) for n in (1, 2, 3, 4)] == [
        "Vraag van analist",
        "Antwoord CFO:\nmarge 4,1%",
        "Slot",
        404,
    ]


@pytest.mark.parametrize(
    ("limited", "reason"),
    [
        (PdfText(timeout_seconds=0.05), "tijdlimiet van 0.05 seconden overschreden"),
        (PdfText(output_bytes=4096), "uitvoerlimiet van 0.00390625 MiB overschreden"),
        (PdfText(memory_bytes=16 * 1024 * 1024), "pdftotext"),
    ],
)
def test_a_limit_fails_the_extraction_and_stops_the_process(
    make_client: Callable[[PdfText | None], tuple[Runtime, TestClient]],
    limited: PdfText,
    reason: str,
) -> None:
    runtime, client = make_client(limited)
    ahold = use_cases.create_security(runtime.securities, AHOLD).id

    added = _upload(client, ahold, _BIG)

    extraction = _extraction(client, ahold, added["id"])
    assert extraction["status"] == "mislukt"
    assert reason in str(extraction["reason"])
    assert _pdftotext_processes() == []
    assert _passage(client, ahold, added["id"], 1) == 404


def test_restarting_replaces_the_earlier_outcome_also_after_a_failure(
    make_client: Callable[[PdfText | None], tuple[Runtime, TestClient]],
    test_database_url: str,
    tmp_path: Path,
) -> None:
    runtime, client = make_client(None)
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    added = _upload(client, ahold, _REPORT)
    stored = tmp_path / "docs" / str(added["sha256"])[:2] / str(added["sha256"])
    restart = f"{_documents(ahold)}/{added['id']}/extraction"

    stored.rename(tmp_path / "weg")
    started = client.post(restart, headers=_HEADERS)
    assert (started.status_code, started.json()["status"]) == (202, "bezig")
    failed = _extraction(client, ahold, added["id"])
    assert (failed["status"], failed["reason"]) == (
        "mislukt",
        "het bestand ontbreekt in de documentopslag",
    )
    assert _passage(client, ahold, added["id"], 1) == 404

    (tmp_path / "weg").rename(stored)
    assert client.post(restart, headers=_HEADERS).status_code == 202
    assert _extraction(client, ahold, added["id"])["status"] == "gereed"
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(text("UPDATE evidence.document_passages SET text = 'oud'"))
        assert client.post(restart, headers=_HEADERS).status_code == 202
        with engine.connect() as connection:
            rows = connection.execute(
                text("SELECT position, text FROM evidence.document_passages ORDER BY position")
            ).all()
    finally:
        engine.dispose()
    assert [position for position, _ in rows] == [1, 2, 3]
    assert "oud" not in [passage for _, passage in rows]


class _TaggedReader(DocumentReader):
    """Elke run levert eigen tekst, zodat een mengsel van twee runs zichtbaar is."""

    def __init__(self, tag: str, start: threading.Barrier) -> None:
        self._tag = tag
        self._start = start

    def extract(self, document: Document, storage_ref: str) -> ExtractedText:
        self._start.wait()
        return ExtractedText("test", "1", tuple(f"{self._tag}-{n}" for n in range(1, 51)))


def test_concurrent_restarts_never_mix_two_outcomes(
    make_client: Callable[[PdfText | None], tuple[Runtime, TestClient]],
    test_database_url: str,
) -> None:
    runtime, client = make_client(None)
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    document_id = UUID(str(_upload(client, ahold, _REPORT)["id"]))
    start = threading.Barrier(4)
    runs: dict[str, UUID] = {}
    errors: list[BaseException] = []

    def restart(tag: str) -> None:
        try:
            started = use_cases.start_extraction(
                runtime.evidence, ahold, document_id, datetime.now(UTC)
            )
            runs[tag] = started.run_id
            use_cases.run_extraction(
                runtime.evidence,
                _TaggedReader(tag, start),
                ahold,
                document_id,
                started.run_id,
                lambda: datetime.now(UTC),
            )
        except BaseException as error:
            errors.append(error)

    threads = [threading.Thread(target=restart, args=(f"run{n}",)) for n in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert errors == []
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            run_id, status = connection.execute(
                text("SELECT run_id, status FROM evidence.document_extractions")
            ).one()
            passages = connection.execute(
                text("SELECT text FROM evidence.document_passages ORDER BY position")
            ).scalars()
            tags = {passage.split("-")[0] for passage in passages}
    finally:
        engine.dispose()
    assert status == "gereed"
    assert len(tags) == 1
    assert runs[tags.pop()] == run_id


def test_no_transaction_is_open_while_reading_the_text(
    make_client: Callable[[PdfText | None], tuple[Runtime, TestClient]],
    tmp_path: Path,
) -> None:
    runtime, client = make_client(None)
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    document_id = UUID(str(_upload(client, ahold, _REPORT)["id"]))
    open_now = 0

    @contextmanager
    def counted() -> Iterator[Evidence]:
        nonlocal open_now
        with runtime.evidence() as evidence:
            open_now += 1
            try:
                yield evidence
            finally:
                open_now -= 1

    class CheckedReader(DocumentReader):
        def extract(self, document: Document, storage_ref: str) -> ExtractedText:
            assert open_now == 0, "tekst gelezen binnen een open transactie"
            return super().extract(document, storage_ref)

    open_evidence: Callable[[], AbstractContextManager[Evidence]] = counted
    started = use_cases.start_extraction(runtime.evidence, ahold, document_id, datetime.now(UTC))
    recorded = use_cases.run_extraction(
        open_evidence,
        CheckedReader(LocalDocumentFiles(tmp_path / "docs"), PdfText()),
        ahold,
        document_id,
        started.run_id,
        lambda: datetime.now(UTC),
    )

    assert recorded is not None
    assert recorded.status == "gereed"


# Twee echte fouten van PostgreSQL bij het vastleggen, beide ná de DELETE van de oude
# passages: een NUL-teken faalt bij de INSERT, en een uitgestelde trigger laat de COMMIT
# zelf falen.
_WRITE_FAILURE = "tekst\x00met NUL"
_COMMIT_FAILURE = "commit-fout"
_FAILURES = pytest.mark.parametrize("bad_text", [_WRITE_FAILURE, _COMMIT_FAILURE])


def _refuse_commit_of(database_url: str) -> None:
    """Een uitgestelde trigger weigert de COMMIT van een passage `commit-fout`."""
    engine = create_engine(database_url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "CREATE FUNCTION evidence.refuse_commit() RETURNS trigger LANGUAGE plpgsql "
                    "AS $$ BEGIN RAISE EXCEPTION 'commit geweigerd'; END $$"
                )
            )
            connection.execute(
                text(
                    "CREATE CONSTRAINT TRIGGER refuse_commit AFTER INSERT "
                    "ON evidence.document_passages DEFERRABLE INITIALLY DEFERRED "
                    "FOR EACH ROW WHEN (NEW.text = 'commit-fout') "
                    "EXECUTE FUNCTION evidence.refuse_commit()"
                )
            )
    finally:
        engine.dispose()


def _stored(database_url: str) -> tuple[tuple[object, ...], list[tuple[object, ...]]]:
    """De extractierij en alle passages, zoals een andere verbinding ze ziet."""
    engine = create_engine(database_url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            extraction = connection.execute(
                text("SELECT run_id, status, item_count, reason FROM evidence.document_extractions")
            ).one()
            passages = connection.execute(
                text("SELECT position, text FROM evidence.document_passages ORDER BY position")
            ).all()
    finally:
        engine.dispose()
    return tuple(extraction), [tuple(passage) for passage in passages]


class _FixedReader(DocumentReader):
    def __init__(self, items: tuple[str, ...]) -> None:
        self._items = items

    def extract(self, document: Document, storage_ref: str) -> ExtractedText:
        return ExtractedText("test", "1", self._items)


@pytest.mark.schema_wijziging
@_FAILURES
def test_a_failed_write_or_commit_keeps_the_previous_passages_whole(
    make_client: Callable[[PdfText | None], tuple[Runtime, TestClient]],
    test_database_url: str,
    bad_text: str,
) -> None:
    runtime, client = make_client(None)
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    document_id = UUID(str(_upload(client, ahold, _REPORT)["id"]))
    _refuse_commit_of(test_database_url)
    before = _stored(test_database_url)
    assert before[0][1] == "gereed"
    assert len(before[1]) == 3

    # Dezelfde run vervangt zijn tekst; de fout valt na de DELETE van de oude passages.
    replacement = ExtractedText("test", "1", ("nieuw", bad_text, "nieuw"))
    with pytest.raises(DBAPIError), runtime.evidence() as evidence:
        evidence.record_extraction(
            document_id, UUID(str(before[0][0])), replacement, datetime.now(UTC)
        )

    assert _stored(test_database_url) == before


@pytest.mark.schema_wijziging
@_FAILURES
def test_a_failed_write_or_commit_ends_in_mislukt_after_rollback(
    make_client: Callable[[PdfText | None], tuple[Runtime, TestClient]],
    test_database_url: str,
    bad_text: str,
) -> None:
    runtime, client = make_client(None)
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    document_id = UUID(str(_upload(client, ahold, _REPORT)["id"]))
    _refuse_commit_of(test_database_url)
    started = use_cases.start_extraction(runtime.evidence, ahold, document_id, datetime.now(UTC))

    recorded = use_cases.run_extraction(
        runtime.evidence,
        _FixedReader(("nieuw", bad_text)),
        ahold,
        document_id,
        started.run_id,
        lambda: datetime.now(UTC),
    )

    assert recorded is not None
    assert recorded.run_id == started.run_id
    assert recorded.status == "mislukt"
    assert str(recorded.reason).startswith("uitkomst niet vastgelegd (")
    assert bad_text not in str(recorded.reason)
    assert _stored(test_database_url)[1] == []
    assert _extraction(client, ahold, str(document_id))["status"] == "mislukt"


def test_a_failed_write_never_overrides_a_newer_run_and_is_retried_once(
    make_client: Callable[[PdfText | None], tuple[Runtime, TestClient]],
    test_database_url: str,
) -> None:
    runtime, client = make_client(None)
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    document_id = UUID(str(_upload(client, ahold, _REPORT)["id"]))
    reader = _FixedReader(("nieuw", _WRITE_FAILURE))

    # Een nieuwere start tussen het mislukte vastleggen en de terugvalpoging wint.
    opened = 0

    @contextmanager
    def newer_run_before_fallback() -> Iterator[Evidence]:
        nonlocal opened
        opened += 1
        if opened == 3:
            use_cases.start_extraction(runtime.evidence, ahold, document_id, datetime.now(UTC))
        with runtime.evidence() as evidence:
            yield evidence

    started = use_cases.start_extraction(runtime.evidence, ahold, document_id, datetime.now(UTC))
    open_evidence: Callable[[], AbstractContextManager[Evidence]] = newer_run_before_fallback
    outcome = use_cases.run_extraction(
        open_evidence, reader, ahold, document_id, started.run_id, lambda: datetime.now(UTC)
    )
    assert outcome is None
    newer_run, status, _, _ = _stored(test_database_url)[0]
    assert (newer_run != started.run_id, status) == (True, "bezig")

    # Database onbereikbaar na het ophalen: één terugvalpoging, dan de fout; `bezig` blijft.
    opened = 0

    @contextmanager
    def unavailable_after_reading() -> Iterator[Evidence]:
        nonlocal opened
        opened += 1
        if opened > 1:
            raise OperationalError("COMMIT", {}, ConnectionError("database onbereikbaar"))
        with runtime.evidence() as evidence:
            yield evidence

    open_evidence = unavailable_after_reading
    with pytest.raises(OperationalError):
        use_cases.run_extraction(
            open_evidence, reader, ahold, document_id, UUID(str(newer_run)), datetime.now
        )
    assert opened == 3
    assert _stored(test_database_url)[0][:2] == (newer_run, "bezig")


@pytest.mark.parametrize("test_database_url", ["0007"], indirect=True)
def test_a_document_from_before_the_migration_is_not_read_until_started(
    make_client: Callable[[PdfText | None], tuple[Runtime, TestClient]],
    test_database_url: str,
) -> None:
    runtime, client = make_client(None)
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    old = prepare_document(
        DocumentUpload("oud.txt", "text/plain", b"oud\n\nverslag", "jaarverslag")
    )
    document_id = uuid4()
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.begin() as connection:  # een document van vóór 0008
            connection.execute(
                text(
                    "INSERT INTO evidence.documents (id, security_id, filename, media_type, "
                    "size_bytes, sha256, storage_ref, added_at, source_type, source_description) "
                    "VALUES (:id, :security_id, 'oud.txt', 'text/plain', :size, :sha256, :ref, "
                    "now(), 'overig', 'Nog niet ingedeeld')"
                ),
                {
                    "id": document_id,
                    "security_id": ahold,
                    "size": len(old.content),
                    "sha256": old.sha256,
                    "ref": runtime.document_storage.store(old),
                },
            )
    finally:
        engine.dispose()
    command.upgrade(Config("alembic.ini"), "head")

    assert _extraction(client, ahold, str(document_id)) is None
    started = client.post(f"{_documents(ahold)}/{document_id}/extraction", headers=_HEADERS)
    assert (started.status_code, started.json()["status"]) == (202, "bezig")
    extraction = _extraction(client, ahold, str(document_id))
    assert (extraction["status"], extraction["item_count"]) == ("gereed", 2)
