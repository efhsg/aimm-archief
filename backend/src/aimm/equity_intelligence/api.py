"""Publieke Equity Intelligence-operaties: onderzoeksnotities per effect (F2.2) en zoeken
daarin (F2.3).

Validatie en revisiecontrole zitten hier. De opslag wordt geïnjecteerd.
Zoeken gebruikt de zoekvector van PostgreSQL (migratie 0018) over titel en `search_text`;
`rebuild_search_text` leidt `search_text` opnieuw af na een wijziging van de extractor.
Of een nieuwe bronverwijzing naar een bestaande pagina of passage wijst, controleert
Application via Evidence: deze module kent documenten alleen als ID.
"""

from datetime import datetime
from typing import NoReturn, Protocol
from unicodedata import category
from uuid import UUID, uuid4

from aimm.equity_intelligence import content as _content
from aimm.equity_intelligence.contracts import (
    NOTE_HIT_LIMIT,
    NOTE_SCHEMA_VERSION,
    NOTE_TERM_MAX_LENGTH,
    Aanbeveling,
    AanbevelingInput,
    Beslissing,
    BeslissingInput,
    InvalidNoteError,
    InvalidNoteTermError,
    Keuze,
    Note,
    NoteInput,
    NoteNotFoundError,
    NoteRevisionConflictError,
    NoteSearch,
    NoteSummary,
    PreparedNote,
    SearchRebuild,
    SourceReference,
    Uitkomst,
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


def note_term(raw: str) -> str:
    """De getrimde zoekterm voor notities; InvalidNoteTermError als die leeg of te lang is of
    een NUL-teken bevat. Dezelfde regels als voor passages."""
    if "\x00" in raw:
        raise InvalidNoteTermError("De zoekterm bevat een ongeldig teken (NUL).")
    term = raw.strip()
    if not term:
        raise InvalidNoteTermError("Vul een zoekterm in.")
    if len(term) > NOTE_TERM_MAX_LENGTH:
        raise InvalidNoteTermError(
            f"Gebruik een zoekterm van hoogstens {NOTE_TERM_MAX_LENGTH} tekens."
        )
    return term


class _EquityIntelligenceStore(Protocol):
    def add_recommendation(self, run_id: UUID, note: Aanbeveling) -> None: ...

    def add_decision(self, run_id: UUID, decision: Beslissing) -> None: ...

    def recommendations(self, run_id: UUID) -> tuple[Aanbeveling, ...]: ...

    def decisions(self, run_id: UUID) -> tuple[Beslissing, ...]: ...

    def latest_outcomes(self, run_ids: tuple[UUID, ...]) -> dict[UUID, Uitkomst]: ...

    def latest_choices(self, run_ids: tuple[UUID, ...]) -> dict[UUID, Keuze]: ...

    def delete_analysis_records(self, security_id: UUID) -> None: ...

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

    def delete_security_notes(self, security_id: UUID) -> None:
        """Verwijder alle notities van dit effect."""
        ...

    def search_notes(self, security_id: UUID, term: str, limit: int) -> NoteSearch: ...

    def lock_contents(self) -> list[tuple[UUID, dict[str, object], str]]:
        """ID, inhoud en zoektekst van elke notitie, vergrendeld tot het einde van de
        transactie."""
        ...

    def set_search_text(self, note_id: UUID, search_text: str) -> None:
        """Alleen de zoektekst; revisie en `updated_at` blijven gelijk."""
        ...


class EquityIntelligence:
    def __init__(self, store: _EquityIntelligenceStore) -> None:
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

    def delete_security_notes(self, security_id: UUID) -> None:
        """Verwijder alle notities van dit effect, in de transactie van de aanroeper; deel van
        het verwijderen van een heel dossier."""
        self._store.delete_security_notes(security_id)

    def search_notes(self, security_id: UUID, raw_term: str) -> NoteSearch:
        """Zoek in titel en tekst van de notities van dit effect; alleen lezen."""
        return self._store.search_notes(security_id, note_term(raw_term), NOTE_HIT_LIMIT)

    def rebuild_search_text(self) -> SearchRebuild:
        """Leid de zoektekst van elke notitie opnieuw af uit de inhoud, in de transactie van
        de aanroeper. Inhoud die de huidige controle weigert, geeft InvalidNoteError met het
        ID van de notitie; dan wijzigt de aanroeper niets."""
        notes = self._store.lock_contents()
        changed = 0
        for note_id, content, stored in notes:
            try:
                search_text = _content.check_content(content).search_text
            except InvalidNoteError as error:
                raise InvalidNoteError(f"Notitie {note_id}: {error}") from None
            if search_text != stored:
                self._store.set_search_text(note_id, search_text)
                changed += 1
        return SearchRebuild(len(notes), changed)

    def _refuse(self, security_id: UUID, note_id: UUID) -> NoReturn:
        raise NoteRevisionConflictError(self.note(security_id, note_id).revision)

    def recommend(self, run_id: UUID, advice: AanbevelingInput, now: datetime) -> Aanbeveling:
        if not 1 <= len(advice.dragende_aannames) <= 3:
            raise ValueError("Geef één tot drie dragende aannames")
        for value in (advice.these, *advice.dragende_aannames, advice.tegenbewijs, advice.auteur):
            if not 1 <= len(value) <= 2000 or any(category(c) in {"Cc", "Cs"} for c in value):
                raise ValueError("Gebruik per tekst 1 tot 2.000 tekens zonder stuurtekens")
        record = Aanbeveling(
            advice.uitkomst,
            advice.these,
            advice.dragende_aannames,
            advice.tegenbewijs,
            advice.auteur,
            uuid4(),
            now,
        )
        self._store.add_recommendation(run_id, record)
        return record

    def decide(self, run_id: UUID, decision: BeslissingInput, now: datetime) -> Beslissing:
        if (
            not decision.reden.strip()
            or "\x00" in decision.reden
            or any(category(c) == "Cs" for c in decision.reden)
        ):
            raise ValueError("Geef een geldige reden voor de beslissing")
        record = Beslissing(
            decision.keuze,
            decision.reden,
            decision.aanbeveling_id,
            uuid4(),
            now,
        )
        self._store.add_decision(run_id, record)
        return record

    def recommendations(self, run_id: UUID) -> tuple[Aanbeveling, ...]:
        return self._store.recommendations(run_id)

    def decisions(self, run_id: UUID) -> tuple[Beslissing, ...]:
        return self._store.decisions(run_id)

    def latest_outcomes(self, run_ids: tuple[UUID, ...]) -> dict[UUID, Uitkomst]:
        return self._store.latest_outcomes(run_ids)

    def latest_choices(self, run_ids: tuple[UUID, ...]) -> dict[UUID, Keuze]:
        return self._store.latest_choices(run_ids)

    def delete_analysis_records(self, security_id: UUID) -> None:
        self._store.delete_analysis_records(security_id)
