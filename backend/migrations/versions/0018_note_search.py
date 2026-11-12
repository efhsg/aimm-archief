"""Equity Intelligence: zoeken in notities (F2.3)

`search_vector` is een gegenereerde kolom van elke notitie over de titel, een regeleinde en
`search_text`, via `equity_intelligence.note_search_vector`. Die functie is gelijk aan
`evidence.passage_search_vector` uit 0016, met dezelfde redenen: beide talen op de echte
positie van elk woord, alleen de eerste 100.000 tekens doorzoekbaar en elke positie boven
15.383 op 16.383. Een eigen functie per schema: een module gebruikt geen databaseobject van
een andere module, en 0016 ligt vast.

Opslaan schrijft inhoud, `search_text` en dus de vector in één transactie. Na een wijziging
van de extractor berekent `aimm notities herbouw` `search_text` opnieuw; de vector volgt.
De rechten van aimm_app blijven die van 0017. Uitsluitend vooruit migreren.

Revision ID: 0018
Revises: 0017
Create Date: 2026-11-12
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0018"
down_revision: str | Sequence[str] | None = "0017"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        r"""
        CREATE FUNCTION equity_intelligence.note_search_vector(note text) RETURNS tsvector
            LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE
        RETURN (
            SELECT coalesce(string_agg(entry, ' '), '')::tsvector
            FROM (
                SELECT '''' || replace(replace(v.lexeme, '\', '\\'), '''', '''''') || ''''
                    || ':' || string_agg(
                        DISTINCT (CASE WHEN p > 15383 THEN 16383 ELSE p END)::text, ','
                    ) AS entry
                FROM (
                    SELECT lexeme, positions
                    FROM unnest(to_tsvector('english'::regconfig, left(note, 100000)))
                    UNION ALL
                    SELECT lexeme, positions
                    FROM unnest(to_tsvector('dutch'::regconfig, left(note, 100000)))
                ) v CROSS JOIN unnest(v.positions) p
                GROUP BY v.lexeme
            ) entries
        )
        """
    )
    op.execute(
        "ALTER TABLE equity_intelligence.notes ADD COLUMN search_vector tsvector "
        "GENERATED ALWAYS AS "
        "(equity_intelligence.note_search_vector(title || E'\\n' || search_text)) STORED"
    )
    op.execute(
        "CREATE INDEX ix_notes_search ON equity_intelligence.notes USING gin (search_vector)"
    )


def downgrade() -> None:
    raise NotImplementedError("0018 is alleen vooruit; herstel een passende back-up")
