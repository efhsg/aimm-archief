"""Documentregels van Evidence, vóór enige opslag: type, grootte en een veilige naam."""

import pytest

from aimm.evidence.contracts import DocumentUpload, InvalidDocumentError
from aimm.normalization.api import document_filename, document_media_type


@pytest.mark.parametrize(
    ("media_type", "content", "message"),
    [("application/pdf", b"", "leeg"), ("image/png", b"<script>", "HTML")],
)
def test_invalid_document_is_refused_with_a_reason(
    media_type: str, content: bytes, message: str
) -> None:
    with pytest.raises(InvalidDocumentError, match=message):
        document_media_type(DocumentUpload("x", media_type, content, "jaarverslag"))


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("../../etc/passwd", "passwd"), ("ver\x00slag\x1b[31m\u202e.pdf", "verslag[31m.pdf")],
)
def test_filename_keeps_only_a_safe_last_component(raw: str, expected: str) -> None:
    assert document_filename(raw) == expected
