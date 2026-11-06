"""Documentmap: een opgeslagen verwijzing kan nooit een bestand buiten de map opleveren."""

import hashlib
from pathlib import Path

import pytest

from aimm.evidence.adapters.files import LocalDocumentFiles
from aimm.evidence.contracts import DocumentFileUnavailableError


def test_reference_outside_the_document_directory_gives_an_error_even_if_it_exists(
    tmp_path: Path,
) -> None:
    root = tmp_path / "documents"
    root.mkdir()
    secret = tmp_path / "geheim.txt"
    secret.write_text("buiten de documentmap")
    (root / "ab").mkdir()
    (root / "ab" / "link").symlink_to(secret)
    files = LocalDocumentFiles(root)

    for reference in ("../geheim.txt", str(secret), "ab/../../geheim.txt", "ab/link", "", "."):
        with pytest.raises(DocumentFileUnavailableError):
            files.open(reference)


def test_stored_file_is_unchanged_readable_for_the_backup_and_named_by_hash(
    tmp_path: Path,
) -> None:
    content = b"%PDF-1.7\n\x00\xff synthetisch\r\n"
    sha256 = hashlib.sha256(content).hexdigest()
    files = LocalDocumentFiles(tmp_path)

    reference = files.store(sha256, content)

    assert reference == f"{sha256[:2]}/{sha256}"
    assert (tmp_path / reference).stat().st_mode & 0o777 == 0o644
    assert (tmp_path / sha256[:2]).stat().st_mode & 0o777 == 0o755
    with files.open(reference) as file:
        assert file.read() == content
    assert [path.name for path in (tmp_path / sha256[:2]).iterdir()] == [sha256]  # geen restant
    with pytest.raises(DocumentFileUnavailableError):
        files.open(f"{sha256[:2]}/{'0' * 64}")
