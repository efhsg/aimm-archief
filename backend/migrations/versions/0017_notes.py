"""Equity Intelligence: onderzoeksnotities per effect (F2.2)

Een notitie is eigen onderzoek: een titel en een Tiptap-document (`content`, JSON volgens
`schema_version`), met alleen de actuele inhoud. `revision` begint bij 1 en stijgt bij elke
opslag; een wijziging of verwijdering met een andere verwachte revisie wijzigt niets.
`search_text` is de leesbare tekst van de inhoud, afgeleid bij elke opslag in dezelfde
transactie (zie `aimm.equity_intelligence.content`); F2.3 bouwt daar het zoeken op.

Het effect staat er alleen als ID: geen verwijzende sleutel naar een tabel van een andere
module, ook niet naar documenten. Een bronverwijzing in de inhoud houdt een document dus
niet vast. aimm_app mag lezen, toevoegen, wijzigen en verwijderen: verwijderen is definitief.
Uitsluitend vooruit migreren.

Revision ID: 0017
Revises: 0016
Create Date: 2026-11-12
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0017"
down_revision: str | Sequence[str] | None = "0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA equity_intelligence")
    op.execute(
        """
        CREATE TABLE equity_intelligence.notes (
            id uuid CONSTRAINT pk_notes PRIMARY KEY,
            security_id uuid NOT NULL,
            title text NOT NULL CONSTRAINT ck_notes_title
                CHECK (btrim(title) <> '' AND char_length(title) <= 200),
            content jsonb NOT NULL
                CONSTRAINT ck_notes_content CHECK (jsonb_typeof(content) = 'object'),
            schema_version integer NOT NULL
                CONSTRAINT ck_notes_schema_version CHECK (schema_version >= 1),
            revision integer NOT NULL CONSTRAINT ck_notes_revision CHECK (revision >= 1),
            search_text text NOT NULL,
            created_at timestamptz NOT NULL,
            updated_at timestamptz NOT NULL
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_notes_security ON equity_intelligence.notes (security_id, updated_at)"
    )
    op.execute("GRANT USAGE ON SCHEMA equity_intelligence TO aimm_app")
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON equity_intelligence.notes TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0017 is alleen vooruit; herstel een passende back-up")
