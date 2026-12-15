"""PostgreSQL-opslag voor Equity Intelligence (schema `equity_intelligence`, migraties 0017
en 0018).

Alleen de actuele inhoud: wijzigen vervangt de rij en verhoogt de revisie, verwijderen is
definitief. Elke wijziging en verwijdering vergelijkt de revisie in dezelfde opdracht. De
adapter commit nooit.
"""

import json
from dataclasses import asdict
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import Row, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from aimm import text_search
from aimm.analysebronnen import Adviescitaat
from aimm.equity_intelligence.contracts import (
    Aanbeveling,
    Adviesversie,
    AnalysisRecordNotFoundError,
    Beslissing,
    Bronvermelding,
    DragendeAanname,
    FragmentPart,
    Keuze,
    Note,
    NoteHit,
    NoteSearch,
    NoteSummary,
    Onderbouwingsregel,
    PreparedNote,
    SourceReference,
    Uitkomst,
)

_CITATEN = TypeAdapter(dict[UUID, Adviescitaat])
_COLUMNS = "id, security_id, title, content, schema_version, revision, created_at, updated_at"
# Dezelfde tekst als de zoekvector (migratie 0018): titel, regeleinde, zoektekst.
_HEADLINE_TEXT = text_search.headline_text("(n.title || E'\\n' || n.search_text)")


def _to_note(row: Row[*tuple[Any, ...]]) -> Note:
    note_id, security_id, title, content, schema_version, revision, created, updated = row
    if not isinstance(content, dict):  # ck_notes_content garandeert een object
        raise ValueError(f"Inhoud van notitie {note_id} is geen object")
    return Note(note_id, security_id, title, content, schema_version, revision, created, updated)


def _json(content: dict[str, object]) -> str:
    return json.dumps(content, ensure_ascii=False, separators=(",", ":"))


def _onderbouwing(opgeslagen: object) -> tuple[Onderbouwingsregel, ...]:
    if opgeslagen is None:
        return ()
    if not isinstance(opgeslagen, list):  # ck_recommendations_onderbouwing: een lijst
        raise ValueError("Ongeldige onderbouwing in equity_intelligence.recommendations")
    return tuple(
        Onderbouwingsregel(
            regel["veld"],
            regel["tekst"],
            tuple(
                Bronvermelding(UUID(b["document_id"]), b["positie"], UUID(b["citaat_id"]))
                for b in regel["bronnen"]
            ),
            regel.get("datum"),
            regel.get("drempel"),
        )
        for regel in opgeslagen
    )


class PostgresEquityIntelligenceStore:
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

    def add_note_citations(
        self, note_id: UUID, citations: tuple[tuple[SourceReference, UUID | None], ...]
    ) -> None:
        if not citations:
            return
        self._session.execute(
            text(
                "INSERT INTO equity_intelligence.note_citations "
                "(note_id, document_id, position, citation_id) "
                "VALUES (:note_id, :document_id, :position, :citation_id) "
                "ON CONFLICT (note_id, document_id, position) "
                "DO UPDATE SET citation_id = EXCLUDED.citation_id"
            ),
            [
                {
                    "note_id": note_id,
                    "document_id": reference.document_id,
                    "position": reference.position,
                    "citation_id": citation_id,
                }
                for reference, citation_id in citations
            ],
        )

    def keep_note_citations(self, note_id: UUID, references: tuple[SourceReference, ...]) -> None:
        self._session.execute(
            text(
                "DELETE FROM equity_intelligence.note_citations n WHERE n.note_id = :note_id "
                "AND (n.document_id, n.position) NOT IN (SELECT * FROM unnest("
                "CAST(:documents AS uuid[]), CAST(:positions AS integer[])))"
            ),
            {
                "note_id": note_id,
                "documents": [r.document_id for r in references],
                "positions": [r.position for r in references],
            },
        )

    def note_citations(self, note_id: UUID) -> dict[SourceReference, UUID | None]:
        rows = self._session.execute(
            text(
                "SELECT document_id, position, citation_id "
                "FROM equity_intelligence.note_citations WHERE note_id = :note_id"
            ),
            {"note_id": note_id},
        ).all()
        return {SourceReference(r.document_id, r.position): r.citation_id for r in rows}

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

    def delete_security_notes(self, security_id: UUID) -> None:
        self._session.execute(
            text("DELETE FROM equity_intelligence.notes WHERE security_id = :security_id"),
            {"security_id": security_id},
        )

    def search_notes(self, security_id: UUID, term: str, limit: int) -> NoteSearch:
        structure = self._session.execute(
            text(text_search.TERM_STRUCTURE), {"term": term}
        ).scalar_one()
        words = self._session.execute(
            text(text_search.TERM_FORMS),
            {"words": " ".join(text_search.QUERY_LEXEME.findall(structure))},
        ).all()
        structure, placeholders = text_search.with_placeholders(
            structure, [(row.word, row.forms) for row in words]
        )
        reduced = self._session.execute(
            text(text_search.TERM_REDUCED), {"structure": structure}
        ).scalar_one()
        query = text_search.QUERY_LEXEME.sub(lambda match: placeholders[match[0]], reduced)
        # De best passende `limit + 1` notities; het fragment alleen voor de getoonde `limit`,
        # in de Engelse configuratie en anders de Nederlandse, zoals bij passages.
        rows = self._session.execute(
            text(
                "WITH q AS MATERIALIZED (SELECT "  # noqa: S608 — vaste tekst
                "CAST(:query AS tsquery) AS query), "
                "found AS MATERIALIZED (SELECT n.id, n.updated_at, "
                "ts_rank(n.search_vector, q.query) AS rank "
                "FROM equity_intelligence.notes n CROSS JOIN q "
                "WHERE n.security_id = :security_id AND n.search_vector @@ q.query "
                "ORDER BY rank DESC, n.updated_at DESC, n.id LIMIT :limit + 1), "
                "shown AS (SELECT * FROM found ORDER BY rank DESC, updated_at DESC, id "
                "LIMIT :limit) "
                "SELECT n.id, n.title, n.revision, n.updated_at, "
                "CASE WHEN strpos(h.english, E'\\x01') > 0 THEN h.english "
                "ELSE ts_headline('dutch'::regconfig, "
                f"{_HEADLINE_TEXT}, q.query, :options) END AS headline, "
                "(SELECT count(*) FROM found) > :limit AS truncated "
                "FROM shown s CROSS JOIN q "
                "JOIN equity_intelligence.notes n ON n.id = s.id "
                "CROSS JOIN LATERAL (SELECT ts_headline('english'::regconfig, "
                f"{_HEADLINE_TEXT}, q.query, :options) AS english) h "
                "ORDER BY s.rank DESC, s.updated_at DESC, s.id"
            ),
            {
                "security_id": security_id,
                "query": query,
                "limit": limit,
                "options": text_search.HEADLINE_OPTIONS,
            },
        ).all()
        hits = tuple(
            NoteHit(
                row.id,
                row.title,
                row.revision,
                row.updated_at,
                tuple(FragmentPart(*part) for part in text_search.fragment(row.headline)),
            )
            for row in rows
        )
        return NoteSearch(hits, bool(rows) and rows[0].truncated)

    def lock_contents(self) -> list[tuple[UUID, dict[str, object], str]]:
        rows = self._session.execute(
            text(
                "SELECT id, content, search_text FROM equity_intelligence.notes "
                "ORDER BY id FOR UPDATE"
            )
        ).all()
        contents: list[tuple[UUID, dict[str, object], str]] = []
        for note_id, content, search_text in rows:
            if not isinstance(content, dict):  # ck_notes_content garandeert een object
                raise ValueError(f"Inhoud van notitie {note_id} is geen object")
            contents.append((note_id, content, search_text))
        return contents

    def set_search_text(self, note_id: UUID, search_text: str) -> None:
        self._session.execute(
            text("UPDATE equity_intelligence.notes SET search_text = :search_text WHERE id = :id"),
            {"id": note_id, "search_text": search_text},
        )

    def _insert_record(self, sql: str, run_id: UUID, values: dict[str, Any]) -> None:
        try:
            self._session.execute(text(sql), {"run_id": run_id, **values})
        except IntegrityError as error:
            constraint = getattr(getattr(error.orig, "diag", None), "constraint_name", None)
            if constraint in {"recommendation_run", "decision_run", "decision_recommendation"}:
                raise AnalysisRecordNotFoundError(
                    "Analyse of aanbeveling bij deze analyse niet gevonden"
                ) from None
            raise

    def add_recommendation(
        self, run_id: UUID, note: Aanbeveling, citaten: dict[UUID, Adviescitaat]
    ) -> None:
        values = asdict(note)
        values["citaten"] = _CITATEN.dump_json(citaten).decode()
        values["dragende_aannames"] = [
            a if isinstance(a, str) else a.aanname for a in note.dragende_aannames
        ]
        values["aannames"] = json.dumps(
            [asdict(a) for a in note.dragende_aannames if isinstance(a, DragendeAanname)],
            default=str,
        )
        # Afwezig blijft NULL; anders per veld tekst en bronnen met hun citaat.
        values["onderbouwing"] = (
            json.dumps(
                [
                    {
                        "veld": regel.veld,
                        "tekst": regel.tekst,
                        "datum": regel.datum,
                        "drempel": regel.drempel,
                        "bronnen": [
                            {
                                "document_id": str(bron.document_id),
                                "positie": bron.positie,
                                "citaat_id": str(bron.citaat_id),
                            }
                            for bron in regel.bronnen
                        ],
                    }
                    for regel in note.onderbouwing
                ]
            )
            if note.onderbouwing
            else None
        )
        self._insert_record(
            """
            INSERT INTO equity_intelligence.recommendations
                (id, run_id, tijdstip, uitkomst, these, dragende_aannames, tegenbewijs, auteur,
                 onderbouwing, aannames, documentmelding, citaten)
            VALUES (:id, :run_id, :tijdstip, :uitkomst, :these, :dragende_aannames,
                    :tegenbewijs, :auteur, CAST(:onderbouwing AS jsonb), CAST(:aannames AS jsonb),
                    :documentmelding, CAST(:citaten AS jsonb))
            """,
            run_id,
            values,
        )

    def add_decision(self, run_id: UUID, decision: Beslissing) -> None:
        self._insert_record(
            """
            INSERT INTO equity_intelligence.decisions
                (id, run_id, tijdstip, keuze, reden, aanbeveling_id)
            VALUES (:id, :run_id, :tijdstip, :keuze, :reden, :aanbeveling_id)
            """,
            run_id,
            asdict(decision),
        )

    def adviesversie(self, run_id: UUID, advies_id: UUID | None) -> Adviesversie | None:
        row = self._session.execute(
            text("""
            SELECT uitkomst, these, tijdstip, onderbouwing, citaten
            FROM equity_intelligence.recommendations
            WHERE run_id=:run AND (CAST(:advies AS uuid) IS NULL OR id=:advies)
            ORDER BY sequence DESC LIMIT 1
        """),
            {"run": run_id, "advies": advies_id},
        ).one_or_none()
        if row is None:
            return None
        return Adviesversie(
            row.uitkomst,
            row.these,
            row.tijdstip,
            _onderbouwing(row.onderbouwing),
            _CITATEN.validate_python(row.citaten or {}),
        )

    def recommendations(self, run_id: UUID) -> tuple[Aanbeveling, ...]:
        rows = self._session.execute(
            text("""
                SELECT uitkomst, these, dragende_aannames, tegenbewijs, auteur, id, tijdstip,
                    onderbouwing, aannames, documentmelding
                FROM equity_intelligence.recommendations WHERE run_id = :run_id
                ORDER BY sequence DESC
                """),
            {"run_id": run_id},
        )
        return tuple(
            Aanbeveling(
                row.uitkomst,
                row.these,
                tuple(
                    DragendeAanname(
                        a["aanname"],
                        a["anker"],
                        a["bereik"],
                        a["tegenbewijs"],
                        a["omslagvoorwaarde"],
                        tuple(
                            Bronvermelding(
                                UUID(b["document_id"]), b["positie"], UUID(b["citaat_id"])
                            )
                            for b in a["bronnen"]
                        ),
                    )
                    for a in row.aannames
                )
                if row.aannames
                else tuple(row.dragende_aannames),
                row.tegenbewijs,
                row.auteur,
                row.id,
                row.tijdstip,
                _onderbouwing(row.onderbouwing),
                row.documentmelding,
            )
            for row in rows
        )

    def decisions(self, run_id: UUID) -> tuple[Beslissing, ...]:
        rows = self._session.execute(
            text("""
                SELECT keuze, reden, aanbeveling_id, id, tijdstip
                FROM equity_intelligence.decisions WHERE run_id = :run_id
                ORDER BY sequence DESC
                """),
            {"run_id": run_id},
        )
        return tuple(Beslissing(*row) for row in rows)

    def latest_outcomes(self, run_ids: tuple[UUID, ...]) -> dict[UUID, Uitkomst]:
        return dict(
            self._session.execute(
                text("""
                SELECT DISTINCT ON (run_id) run_id, uitkomst
                FROM equity_intelligence.recommendations
                WHERE run_id = ANY(:run_ids) ORDER BY run_id, sequence DESC
                """),
                {"run_ids": list(run_ids)},
            )
            .tuples()
            .all()
        )

    def latest_choices(self, run_ids: tuple[UUID, ...]) -> dict[UUID, Keuze]:
        return dict(
            self._session.execute(
                text("""
                SELECT DISTINCT ON (run_id) run_id, keuze FROM equity_intelligence.decisions
                WHERE run_id = ANY(:run_ids) ORDER BY run_id, sequence DESC
                """),
                {"run_ids": list(run_ids)},
            )
            .tuples()
            .all()
        )

    def delete_analysis_records(self, security_id: UUID) -> None:
        self._session.execute(
            text("SELECT equity_intelligence.delete_analysis_records(:security_id)"),
            {"security_id": security_id},
        )

    def citing_runs(self, citation_ids: tuple[UUID, ...]) -> dict[UUID, UUID]:
        rows = self._session.execute(
            text(
                "SELECT DISTINCT c.id, a.run_id FROM equity_intelligence.recommendations a, "
                "equity_intelligence.citation_ids(a.onderbouwing, a.aannames) AS c(id) "
                "WHERE c.id = ANY (:ids)"
            ),
            {"ids": list(citation_ids)},
        ).all()
        return {row.id: row.run_id for row in rows}

    def delete_analyses(self, security_id: UUID, run_ids: tuple[UUID, ...]) -> tuple[UUID, ...]:
        return tuple(
            self._session.execute(
                text("SELECT * FROM equity_intelligence.delete_analyses(:security_id, :runs)"),
                {"security_id": security_id, "runs": list(run_ids)},
            ).scalars()
        )
