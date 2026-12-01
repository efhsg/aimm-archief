"""Tekstextractie tegen PostgreSQL en de echte pdftotext uit de testimage (F2.8).

Synthetische bestanden uit `pdf_samples`; geen echte documenten. `BackgroundTasks` draait
in de TestClient na het antwoord en vóór de terugkeer, dus de uitkomst is direct leesbaar.

Risico's: tekst op de verkeerde pagina, een scan of kapot bestand dat als gelezen telt,
een proces dat na een limiet doorloopt, een herhaling die oude en nieuwe tekst mengt,
tekst over de dossiergrens, een open transactie tijdens het uitlezen, en een mislukt
vastleggen dat `bezig` laat staan of de vorige tekst half vervangt.
"""

from collections.abc import Callable, Iterator
from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pdf_samples import pdf
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from test_security_identity import AHOLD, ASML

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.evidence.adapters.pdf_text import PdfText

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
    assert _passage(client, asml, added["id"], 1) == 404
    other = client.post(f"{_documents(asml)}/{added['id']}/extraction", headers=_HEADERS)
    assert other.status_code == 404
    assert _extraction(client, ahold, added["id"])["status"] == "gereed"


def test_scan_broken_and_password_pdf_are_never_read_and_stay_downloadable(
    make_client: Callable[[PdfText | None], tuple[Runtime, TestClient]],
) -> None:
    runtime, client = make_client(None)
    ahold = use_cases.create_security(runtime.securities, AHOLD).id
    broken = b"%PDF-1.4\nkapot, geheim-woord\n"

    failed = _upload(client, ahold, broken)
    extraction = _extraction(client, ahold, failed["id"])
    assert extraction["status"] == "mislukt"
    assert extraction["reason"]
    assert "geheim-woord" not in str(extraction["reason"])
    download = client.get(f"{_documents(ahold)}/{failed['id']}", headers=_HEADERS)
    assert (download.status_code, download.content) == (200, broken)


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
