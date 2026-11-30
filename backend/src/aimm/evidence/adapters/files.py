"""Documentbestanden van Evidence in de documentmap (het named volume `documents`).

Een bestand staat op zijn inhoudshash: `<eerste twee hextekens>/<sha256>`. De
oorspronkelijke bestandsnaam komt nooit in het pad; die staat alleen in de metadata.
Bestanden zijn onveranderlijk: een bestaand bestand wordt niet overschreven, alleen
verwijderd als geen document het meer gebruikt (`verwijderen.document_verwijderen`). Bestanden
zijn leesbaar voor anderen (0644) en mappen doorzoekbaar (0755), zodat de back-updienst
ze zonder capabilities kan kopiëren.
"""

import os
import re
import tempfile
from pathlib import Path, PurePosixPath
from typing import BinaryIO

from aimm.evidence.contracts import DocumentFileUnavailableError

_SHA256 = re.compile(r"[0-9a-f]{64}")
_FILE_MODE = 0o644
_DIR_MODE = 0o755


def _fsync_directory(path: Path) -> None:
    directory = os.open(path, os.O_RDONLY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


class LocalDocumentFiles:
    def __init__(self, root: Path) -> None:
        self._root = root

    def store(self, sha256: str, content: bytes) -> str:
        """Schrijf naar een tijdelijk bestand in dezelfde map, fsync en hernoem atomair.

        Elke geslaagde aanroep doet daarna zelf `fsync` op de submap en de documentmap,
        ook als het bestand of de submap al bestond: een gelijktijdige of eerder mislukte
        aanroep kan die nog niet hebben gesynchroniseerd.
        """
        if not _SHA256.fullmatch(sha256):
            raise ValueError("ongeldige SHA-256")
        storage_ref = f"{sha256[:2]}/{sha256}"
        target = self._resolve(storage_ref)
        if not target.is_file():
            target.parent.mkdir(mode=_DIR_MODE, exist_ok=True)
            target.parent.chmod(_DIR_MODE)
            handle, temporary = tempfile.mkstemp(dir=target.parent, prefix=".", suffix=".part")
            try:
                with os.fdopen(handle, "wb") as file:
                    file.write(content)
                    file.flush()
                    os.fsync(file.fileno())
                Path(temporary).chmod(_FILE_MODE)
                Path(temporary).replace(target)
            except BaseException:
                Path(temporary).unlink(missing_ok=True)
                raise
        _fsync_directory(target.parent)
        _fsync_directory(target.parent.parent)
        return storage_ref

    def open(self, storage_ref: str) -> BinaryIO:
        path = self._resolve(storage_ref)
        try:
            return path.open("rb")
        except FileNotFoundError, IsADirectoryError, NotADirectoryError:
            raise DocumentFileUnavailableError("het bestand ontbreekt in de documentmap") from None

    def remove(self, storage_ref: str) -> None:
        """Verwijder het bestand en synchroniseer de submap; een ontbrekend bestand is al weg."""
        path = self._resolve(storage_ref)
        try:
            path.unlink()
        except FileNotFoundError:
            return
        _fsync_directory(path.parent)

    def path(self, storage_ref: str) -> Path:
        """Het gecontroleerde pad, voor een extern leesproces zoals pdftotext."""
        path = self._resolve(storage_ref)
        if not path.is_file():
            raise DocumentFileUnavailableError("het bestand ontbreekt in de documentmap")
        return path

    def _resolve(self, storage_ref: str) -> Path:
        """Alleen een relatieve verwijzing die, ook na symlinks, onder de documentmap blijft."""
        relative = PurePosixPath(storage_ref)
        if (
            not storage_ref
            or "\0" in storage_ref
            or relative.is_absolute()
            or ".." in relative.parts
        ):
            raise DocumentFileUnavailableError("de verwijzing wijst buiten de documentmap")
        root = self._root.resolve()
        path = (root / relative).resolve()
        if path == root or not path.is_relative_to(root):
            raise DocumentFileUnavailableError("de verwijzing wijst buiten de documentmap")
        return path
