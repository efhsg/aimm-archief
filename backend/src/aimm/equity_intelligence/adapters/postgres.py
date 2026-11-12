"""PostgreSQL-opslag voor Equity Intelligence (schema `equity_intelligence`, migratie 0017).

Alleen de actuele inhoud: wijzigen vervangt de rij en verhoogt de revisie, verwijderen is
definitief. Elke wijziging en verwijdering vergelijkt de revisie in dezelfde opdracht. De
adapter commit nooit.
"""

import json
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Row, text
from sqlalchemy.orm import Session

from aimm.equity_intelligence.contracts import Note, NoteSummary, PreparedNote

_COLUMNS = "id, security_id, title, content, schema_version, revision, created_at, updated_at"


def _to_note(row: Row[*tuple[Any, ...]]) -> Note:
    note_id, security_id, title, content, schema_version, revision, created, updated = row
    if not isinstance(content, dict):  # ck_notes_content garandeert een object
        raise ValueError(f"Inhoud van notitie {note_id} is geen object")
    return Note(note_id, security_id, title, content, schema_version, revision, created, updated)


def _json(content: dict[str, object]) -> str:
    return json.dumps(content, ensure_ascii=False, separators=(",", ":"))


class PostgresNotesStore:
    def __init__(self, session: Session) -> None:
        self._session = session

    def notes(self, security_id: UUID) -> list[NoteSummary]:
        rows = self._session.execute(
            text(
                "SELECT id, security_id, title, revision, updated_at "
                "FROM equity_intelligence.notes WHERE security_id = :security_id "
                "ORDER BY updated_at DESC, id"
            ),
            {"security_id": security_id},
        )
        return [NoteSummary(*row) for row in rows]

    def note(self, security_id: UUID, note_id: UUID) -> Note | None:
        row = self._session.execute(
            text(
                f"SELECT {_COLUMNS} FROM equity_intelligence.notes "  # noqa: S608 — vaste tekst
                "WHERE id = :id AND security_id = :security_id"
            ),
            {"id": note_id, "security_id": security_id},
        ).one_or_none()
        return None if row is None else _to_note(row)

    def add_note(self, note: Note, search_text: str) -> None:
        self._session.execute(
            text(
                f"INSERT INTO equity_intelligence.notes ({_COLUMNS}, search_text) "  # noqa: S608
                "VALUES (:id, :security_id, :title, CAST(:content AS jsonb), :schema_version, "
                ":revision, :created_at, :updated_at, :search_text)"
            ),
            {
                "id": note.id,
                "security_id": note.security_id,
                "title": note.title,
                "content": _json(note.content),
                "schema_version": note.schema_version,
                "revision": note.revision,
                "created_at": note.created_at,
                "updated_at": note.updated_at,
                "search_text": search_text,
            },
        )

    def update_note(
        self,
        security_id: UUID,
        note_id: UUID,
        expected_revision: int,
        note: PreparedNote,
        now: datetime,
    ) -> Note | None:
        row = self._session.execute(
            text(
                "UPDATE equity_intelligence.notes SET title = :title, "  # noqa: S608
                "content = CAST(:content AS jsonb), search_text = :search_text, "
                "revision = revision + 1, updated_at = :now "
                "WHERE id = :id AND security_id = :security_id AND revision = :revision "
                f"RETURNING {_COLUMNS}"
            ),
            {
                "id": note_id,
                "security_id": security_id,
                "revision": expected_revision,
                "title": note.title,
                "content": _json(note.content),
                "search_text": note.search_text,
                "now": now,
            },
        ).one_or_none()
        return None if row is None else _to_note(row)

    def delete_note(self, security_id: UUID, note_id: UUID, expected_revision: int) -> bool:
        deleted = self._session.execute(
            text(
                "DELETE FROM equity_intelligence.notes "
                "WHERE id = :id AND security_id = :security_id AND revision = :revision "
                "RETURNING id"
            ),
            {"id": note_id, "security_id": security_id, "revision": expected_revision},
        ).one_or_none()
        return deleted is not None
