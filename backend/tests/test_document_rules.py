"""Documentregels van Evidence, vóór enige opslag: type, grootte en een veilige naam."""

import pytest

from aimm.evidence.api import document_filename, document_media_type
from aimm.evidence.contracts import DOCUMENT_MAX_BYTES, DocumentUpload, InvalidDocumentError


@pytest.mark.parametrize(
    ("media_type", "content", "message"),
    [
        ("application/pdf", b"", "leeg"),
        ("application/pdf", b"%PDF-" + b"0" * DOCUMENT_MAX_BYTES, "50 MB"),
        ("application/pdf", b"<html>%PDF-", "%PDF-"),
        ("text/plain", b"caf\xe9", "UTF-8"),
        ("text/html", b"<script>", "PDF of platte tekst"),
        ("", b"tekst", "PDF of platte tekst"),
    ],
)
def test_invalid_document_is_refused_with_a_reason(
    media_type: str, content: bytes, message: str
) -> None:
    with pytest.raises(InvalidDocumentError, match=message):
        document_media_type(DocumentUpload("x", media_type, content, "jaarverslag"))


def test_accepted_types_include_parameters_and_the_exact_limit() -> None:
    pdf = DocumentUpload(
        "x", "application/PDF", b"%PDF-" + b"0" * (DOCUMENT_MAX_BYTES - 5), "jaarverslag"
    )
    assert document_media_type(pdf) == "application/pdf"
    text = DocumentUpload("x", "text/plain; charset=utf-8", "café".encode(), "jaarverslag")
    assert document_media_type(text) == "text/plain"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("../../etc/passwd", "passwd"),
        ("C:\\Users\\x\\jaarverslag 2025.pdf", "jaarverslag 2025.pdf"),
        ("ver\x00slag\x1b[31m\u202e.pdf", "verslag[31m.pdf"),
        ("..", "document"),
        ("/", "document"),
        ("a" * 300, "a" * 255),
    ],
)
def test_filename_keeps_only_a_safe_last_component(raw: str, expected: str) -> None:
    assert document_filename(raw) == expected
