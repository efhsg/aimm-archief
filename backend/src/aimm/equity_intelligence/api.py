"""Publieke Equity Intelligence-operaties: onderzoeksnotities per effect (F2.2).

Validatie en revisiecontrole zitten hier; de opslag wordt geïnjecteerd via `_NotesStore`.
Of een nieuwe bronverwijzing naar een bestaande pagina of passage wijst, controleert
Application via Evidence: deze module kent documenten alleen als ID.
"""

from datetime import datetime
from typing import NoReturn, Protocol
from uuid import UUID, uuid4

from aimm.equity_intelligence import content as _content
from aimm.equity_intelligence.contracts import (
    NOTE_SCHEMA_VERSION,
    Note,
    NoteInput,
    NoteNotFoundError,
    NoteRevisionConflictError,
    NoteSummary,
    PreparedNote,
    SourceReference,
)


def prepare_note(note: NoteInput) -> PreparedNote:
    """Controleer titel en inhoud en leid de zoektekst af; ongeldig geeft InvalidNoteError
    met de reden. Puur: geen opslag."""
    title = _content.note_title(note.title)
    checked = _content.check_content(note.content)
    return PreparedNote(title, checked.content, checked.search_text, checked.references)


def note_references(note: Note) -> tuple[SourceReference, ...]:
    """De bronverwijzingen van een opgeslagen notitie, in leesvolgorde, elk één keer."""
    return _content.source_references(note.content)


class _NotesStore(Protocol):
    def notes(self, security_id: UUID) -> list[NoteSummary]:
        """Laatst gewijzigd eerst."""
        ...

    def note(self, security_id: UUID, note_id: UUID) -> Note | None: ...

    def add_note(self, note: Note, search_text: str) -> None: ...

    def update_note(
        self,
        security_id: UUID,
        note_id: UUID,
        expected_revision: int,
        note: PreparedNote,
        now: datetime,
    ) -> Note | None:
        """Vervang titel, inhoud en zoektekst en verhoog de revisie, alleen als de opgeslagen
        revisie de verwachte is; anders None en niets gewijzigd."""
        ...

    def delete_note(self, security_id: UUID, note_id: UUID, expected_revision: int) -> bool:
        """Verwijder definitief, alleen bij de verwachte revisie; anders False."""
        ...


class EquityIntelligence:
    def __init__(self, store: _NotesStore) -> None:
        self._store = store

    def notes(self, security_id: UUID) -> list[NoteSummary]:
        return self._store.notes(security_id)

    def note(self, security_id: UUID, note_id: UUID) -> Note:
        """Een notitie van een ander effect geeft niet-gevonden."""
        found = self._store.note(security_id, note_id)
        if found is None:
            raise NoteNotFoundError
        return found

    def create_note(self, security_id: UUID, note: PreparedNote, now: datetime) -> Note:
        """Leg de notitie vast met revisie 1, in de transactie van de aanroeper."""
        created = Note(
            id=uuid4(),
            security_id=security_id,
            title=note.title,
            content=note.content,
            schema_version=NOTE_SCHEMA_VERSION,
            revision=1,
            created_at=now,
            updated_at=now,
        )
        self._store.add_note(created, note.search_text)
        return created

    def new_references(
        self, security_id: UUID, note_id: UUID, expected_revision: int, note: PreparedNote
    ) -> tuple[SourceReference, ...]:
        """De bronverwijzingen van `note` die niet in de opgeslagen revisie staan.

        Een andere opgeslagen revisie geeft NoteRevisionConflictError; een verwijzing die al
        in de opgeslagen revisie stond, blijft toegestaan, ook als het document weg is.
        """
        stored = self.note(security_id, note_id)
        if stored.revision != expected_revision:
            raise NoteRevisionConflictError(stored.revision)
        known = set(note_references(stored))
        return tuple(r for r in note.references if r not in known)

    def update_note(
        self,
        security_id: UUID,
        note_id: UUID,
        expected_revision: int,
        note: PreparedNote,
        now: datetime,
    ) -> Note:
        """Vervang de inhoud en verhoog de revisie met 1, ook bij ongewijzigde inhoud.

        Twee gelijktijdige wijzigingen op dezelfde revisie: de tweede wacht op de rij en ziet
        daarna een andere revisie, dus precies één slaagt.
        """
        updated = self._store.update_note(security_id, note_id, expected_revision, note, now)
        if updated is None:
            self._refuse(security_id, note_id)
        return updated

    def delete_note(self, security_id: UUID, note_id: UUID, expected_revision: int) -> None:
        """Verwijder definitief, alleen bij de verwachte revisie."""
        if not self._store.delete_note(security_id, note_id, expected_revision):
            self._refuse(security_id, note_id)

    def _refuse(self, security_id: UUID, note_id: UUID) -> NoReturn:
        raise NoteRevisionConflictError(self.note(security_id, note_id).revision)
