"""Tekstextractie zonder database of pdftotext: paginagrenzen, passages en status.

Risico's: tekst op de verkeerde pagina (een extra of verdwenen pagina rond een form feed),
een scan die als gelezen telt, en een NUL-teken dat het vastleggen laat falen.
"""

from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from aimm.evidence.adapters.pdf_text import split_pages
from aimm.evidence.api import DocumentReader, extraction_status, text_passages
from aimm.evidence.contracts import (
    Document,
    DocumentFileUnavailableError,
    DocumentMediaType,
    ExtractedText,
    TextExtractionError,
)


def test_pages_follow_the_form_feeds_including_empty_pages_in_the_middle_and_at_the_end() -> None:
    assert split_pages(b"een\n\f\ftwee\n\f\f") == ("een\n", "", "twee\n", "")
    assert split_pages(b"\f\f") == ("", "")
    assert split_pages(b"") == ()
    assert split_pages(b"a\x00b\xff\f") == ("ab�",)


def test_text_is_split_on_blank_lines_into_numbered_passages_in_order() -> None:
    content = "﻿Eerste alinea\r\nloopt door\r\n \r\n\r\nTweede\x00 alinea\n\t\nDerde\n\n\n".encode()

    assert text_passages(content) == ("Eerste alinea\nloopt door", "Tweede alinea", "Derde")
    assert text_passages(b" \n\n\t\n") == ()


def test_a_scan_or_empty_file_is_never_read_and_a_reason_means_failed() -> None:
    assert extraction_status(ExtractedText("x", "1", ("", " \n"))) == "geen_tekst"
    assert extraction_status(ExtractedText("x", "1", ())) == "geen_tekst"
    assert extraction_status(ExtractedText("x", "1", ("", "tekst"))) == "gereed"
    assert extraction_status(ExtractedText("x", "1", ("tekst",), "kapot")) == "mislukt"


class _Files:
    def __init__(self, content: bytes | None) -> None:
        self._content = content

    def store(self, sha256: str, content: bytes) -> str:
        raise NotImplementedError

    def open(self, storage_ref: str) -> BinaryIO:
        if self._content is None:
            raise DocumentFileUnavailableError("/data/documents/ab/geheim-pad")
        return BytesIO(self._content)

    def path(self, storage_ref: str) -> Path:
        if self._content is None:
            raise DocumentFileUnavailableError("/data/documents/ab/geheim-pad")
        return Path("/data/documents") / storage_ref

    def remove(self, storage_ref: str) -> None:
        raise NotImplementedError


class _Pdf:
    def __init__(self, error: str | None = None) -> None:
        self._error = error

    def version(self) -> str:
        return "25.03.0"

    def pages(self, path: Path) -> tuple[str, ...]:
        if self._error is not None:
            raise TextExtractionError(self._error)
        return ("pagina 1", "")


def _document(media_type: DocumentMediaType) -> Document:
    return Document(
        uuid4(), uuid4(), "x", media_type, 1, "a" * 64, datetime.now(UTC), "jaarverslag", None
    )


def test_reader_reports_a_failure_as_an_outcome_with_a_short_reason_without_path() -> None:
    pdf = _document("application/pdf")
    text = _document("text/plain")

    assert DocumentReader(_Files(b"%PDF-"), _Pdf()).extract(pdf, "ab/x") == ExtractedText(
        "pdftotext", "25.03.0", ("pagina 1", "")
    )
    failed = DocumentReader(_Files(b"%PDF-"), _Pdf("kapot")).extract(pdf, "ab/x")
    assert failed.extractor_version == "25.03.0"
    assert failed.reason is not None
    assert "kapot" in failed.reason
    for document in (pdf, text):
        missing = DocumentReader(_Files(None), _Pdf()).extract(document, "ab/x")
        assert missing.reason is not None
        assert "geheim-pad" not in missing.reason
    assert DocumentReader(_Files(b"a\n\nb"), _Pdf()).extract(text, "ab/x").items == ("a", "b")
