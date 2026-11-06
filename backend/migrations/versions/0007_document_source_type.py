"""Evidence: brontype per document (F2.8)

Elk document heeft precies één brontype uit een vaste lijst; bij `overig` hoort een
omschrijving van 1 tot en met 200 tekens, bij een ander type geen. Bestaande documenten
krijgen `overig` met `Nog niet ingedeeld`; de eigenaar deelt ze daarna in. aimm_app mag
alleen brontype en omschrijving wijzigen; bestand, hash, naam, grootte en datum blijven
onveranderlijk. Uitsluitend vooruit migreren.

Revision ID: 0007
Revises: 0006
Create Date: 2026-11-06
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0007"
down_revision: str | Sequence[str] | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE evidence.documents ADD COLUMN source_type text, "
        "ADD COLUMN source_description text"
    )
    op.execute(
        "UPDATE evidence.documents "
        "SET source_type = 'overig', source_description = 'Nog niet ingedeeld'"
    )
    op.execute(
        """
        ALTER TABLE evidence.documents
            ALTER COLUMN source_type SET NOT NULL,
            ADD CONSTRAINT ck_documents_source_type CHECK (source_type IN (
                'jaarverslag', 'kwartaalbericht', 'transcript', 'presentatie',
                'toezichthouder', 'statistiek', 'overig'
            )),
            ADD CONSTRAINT ck_documents_source_description CHECK (
                CASE WHEN source_type = 'overig'
                    THEN source_description IS NOT NULL
                        AND length(source_description) BETWEEN 1 AND 200
                    ELSE source_description IS NULL
                END
            )
        """
    )
    op.execute("GRANT UPDATE (source_type, source_description) ON evidence.documents TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0007 is alleen vooruit; herstel een passende back-up")
