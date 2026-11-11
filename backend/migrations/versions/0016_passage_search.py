"""Evidence: zoeken in de uitgelezen tekst van documenten (F2.8 zoeken)

`search_vector` is een gegenereerde kolom van elke passage: de Engelse en de Nederlandse
tekstzoekconfiguratie samen, over precies de eerste 100.000 tekens van de passage (tekens,
geen bytes; de hele passage als die korter is). Tekst na die grens blijft leesbaar, maar is
niet doorzoekbaar; zo blijft de vector ruim onder de grens van PostgreSQL voor één
`tsvector`. Een nieuwe extractie schrijft passages, en daarmee de kolom, in dezelfde
transactie; er is geen aparte herbouw. De GIN-index maakt zoeken per effect snel.

PostgreSQL-beperking: posities boven 16.383 vallen samen, en het samenvoegen verschuift de
posities van de tweede taal; een woordgroep kan daardoor ook binnen de grens missen.

De migratie verandert geen bestaande tekst; de rechten van aimm_app blijven die van 0008.
Uitsluitend vooruit migreren.

Revision ID: 0016
Revises: 0015
Create Date: 2026-11-11
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0016"
down_revision: str | Sequence[str] | None = "0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE evidence.document_passages ADD COLUMN search_vector tsvector
            GENERATED ALWAYS AS (
                to_tsvector('english'::regconfig, left(text, 100000))
                || to_tsvector('dutch'::regconfig, left(text, 100000))
            ) STORED
        """
    )
    op.execute(
        "CREATE INDEX ix_document_passages_search "
        "ON evidence.document_passages USING gin (search_vector)"
    )


def downgrade() -> None:
    raise NotImplementedError("0016 is alleen vooruit; herstel een passende back-up")
