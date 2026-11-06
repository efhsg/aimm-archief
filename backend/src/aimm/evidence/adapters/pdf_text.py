"""pdftotext (poppler-utils) als extractor van Evidence voor PDF's (F2.8).

Een PDF is onbetrouwbare invoer. Elke aanroep heeft een vaste argumentenlijst zonder
shell en een minimale omgeving zonder geheimen. `prlimit` begrenst geheugen en uitvoer
van het proces zelf; de kernel stopt het bij overschrijding, en de tijdlimiet stopt het
vanuit hier. Geen `preexec_fn`: de extractie draait in een thread van het API-proces.
pdftotext gebruikt geen netwerk. De reden bij falen is een eigen korte tekst, zonder pad,
foutuitvoer of documenttekst.
"""

import os
import re
import signal
import subprocess
import tempfile
from pathlib import Path

from aimm.evidence.contracts import TextExtractionError

_ENV = {"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8"}
_VERSION = re.compile(rb"pdftotext version (\S+)")
_VERSION_TIMEOUT_SECONDS = 10
_MIB = 1024 * 1024
_ERRORS_READ_BYTES = 64 * 1024


def split_pages(output: bytes) -> tuple[str, ...]:
    """De tekst per fysieke pagina: pdftotext sluit elke pagina af met een form feed.

    De laatste form feed levert dus geen extra pagina op; een lege pagina blijft een lege
    tekst. NUL-tekens verdwijnen, want PostgreSQL `text` kan ze niet bevatten.
    """
    pages = output.decode("utf-8", errors="replace").replace("\x00", "").split("\f")
    if pages[-1] == "":
        pages.pop()
    return tuple(pages)


class PdfText:
    """De limieten zijn per instantie instelbaar; de standaard staat in de README."""

    def __init__(
        self,
        *,
        timeout_seconds: float = 120,
        memory_bytes: int = 2 * 1024 * _MIB,
        output_bytes: int = 64 * _MIB,
    ) -> None:
        self._timeout = timeout_seconds
        self._memory = memory_bytes
        self._output = output_bytes
        self._version: str | None = None

    def version(self) -> str:
        """Eén keer per instantie bepaald, uit `pdftotext -v`."""
        if self._version is None:
            try:
                completed = subprocess.run(
                    ["pdftotext", "-v"],  # noqa: S607 — vaste opdracht, PATH uit _ENV
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    env=_ENV,
                    timeout=_VERSION_TIMEOUT_SECONDS,
                    check=False,
                )
            except OSError, subprocess.TimeoutExpired:
                raise TextExtractionError("pdftotext is niet beschikbaar") from None
            found = _VERSION.search(completed.stderr + completed.stdout)
            if found is None:
                raise TextExtractionError("de versie van pdftotext is onbekend")
            self._version = found.group(1).decode("ascii", errors="replace")
        return self._version

    def pages(self, path: Path) -> tuple[str, ...]:
        command = [
            "prlimit",
            f"--as={self._memory}",
            f"--fsize={self._output}",
            "--core=0",
            "--",
            "pdftotext",
            "-enc",
            "UTF-8",
            "-layout",
            str(path),
            "-",
        ]
        with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as errors:
            try:
                completed = subprocess.run(  # noqa: S603 — vaste argumenten, pad uit de documentmap
                    command,
                    stdin=subprocess.DEVNULL,
                    stdout=output,
                    stderr=errors,
                    env=_ENV,
                    timeout=self._timeout,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                # subprocess.run heeft het proces al gestopt en opgeruimd.
                raise TextExtractionError(
                    f"tijdlimiet van {self._timeout:g} seconden overschreden"
                ) from None
            except OSError:
                raise TextExtractionError("pdftotext is niet beschikbaar") from None
            code = completed.returncode
            if code == -signal.SIGXFSZ or os.fstat(output.fileno()).st_size >= self._output:
                raise TextExtractionError(
                    f"uitvoerlimiet van {self._output / _MIB:g} MiB overschreden"
                )
            if code < 0:
                raise TextExtractionError(
                    "pdftotext stopte onverwacht (geheugenlimiet of interne fout)"
                )
            if code != 0:
                errors.seek(0)
                if b"password" in errors.read(_ERRORS_READ_BYTES).lower():
                    raise TextExtractionError("de PDF is beveiligd met een wachtwoord")
                raise TextExtractionError(f"pdftotext kon de PDF niet lezen (exitcode {code})")
            output.seek(0)
            return split_pages(output.read())
