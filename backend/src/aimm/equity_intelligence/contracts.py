"""Publieke contracten van Equity Intelligence: onderzoeksnotities (F2.2), zonder opslagdetails.

Een notitie hoort bij één effect (alleen als ID) en bewaart alleen de actuele inhoud: een
titel en een Tiptap-document als JSON. Een bronverwijzing wijst naar een pagina of passage
van een document van hetzelfde effect, als document-ID en positie; het label komt bij het
lezen van Evidence en staat niet in de notitie.
"""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

# De versie van het inhoudsschema hieronder (toegestane nodes, marks en attributen).
NOTE_SCHEMA_VERSION = 1
NOTE_TITLE_MAX_LENGTH = 200
# De inhoud als compacte JSON in UTF-8.
NOTE_CONTENT_MAX_BYTES = 1_000_000
# `doc` telt als niveau 1.
NOTE_MAX_DEPTH = 20


@dataclass(frozen=True, slots=True)
class SourceReference:
    """Een pagina (PDF) of passage (tekst, HTML) van een document; `position` vanaf 1."""

    document_id: UUID
    position: int


@dataclass(frozen=True, slots=True)
class NoteInput:
    """Titel en inhoud zoals aangeleverd; nog ongecontroleerd."""

    title: str
    content: object


@dataclass(frozen=True, slots=True)
class PreparedNote:
    """Een gecontroleerde notitie: getrimde titel, inhoud, afgeleide zoektekst en de
    bronverwijzingen in leesvolgorde, elk één keer."""

    title: str
    content: dict[str, object]
    search_text: str
    references: tuple[SourceReference, ...]


@dataclass(frozen=True, slots=True)
class NoteSummary:
    id: UUID
    security_id: UUID
    title: str
    revision: int
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class Note:
    id: UUID
    security_id: UUID
    title: str
    content: dict[str, object]
    schema_version: int
    revision: int
    created_at: datetime
    updated_at: datetime


class InvalidNoteError(ValueError):
    """De titel, de inhoud of een nieuwe bronverwijzing is ongeldig; de melding zegt welke."""


class NoteNotFoundError(Exception):
    """Geen notitie met dit ID bij dit effect."""


class NoteRevisionConflictError(Exception):
    """De opgeslagen revisie is een andere dan de verwachte; er is niets gewijzigd."""

    def __init__(self, current_revision: int) -> None:
        super().__init__(f"De opgeslagen revisie is {current_revision}")
        self.current_revision = current_revision
