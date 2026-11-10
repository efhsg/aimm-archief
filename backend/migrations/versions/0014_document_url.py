"""Evidence: HTML-documenten, charset en herkomst per URL (document-url)

`text/html` wordt een documenttype naast PDF en tekst. De charset uit de response of het
Content-Type van een upload staat bij het document; aimm_app krijgt er geen wijzigrecht op
(alleen brontype en omschrijving blijven te corrigeren, 0007). De herkomst heeft per
document en gevraagde URL één rij; aimm_app mag lezen, toevoegen en, bij het wissen van het
document (F2.4), verwijderen, niet wijzigen. De verwijzende sleutel heeft geen cascade: de
applicatie verwijdert de herkomst expliciet in dezelfde transactie. Uitsluitend vooruit
migreren.

Revision ID: 0014
Revises: 0013
Create Date: 2026-11-10
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0014"
down_revision: str | Sequence[str] | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE evidence.documents
            DROP CONSTRAINT ck_documents_media_type,
            ADD CONSTRAINT ck_documents_media_type
                CHECK (media_type IN ('application/pdf', 'text/plain', 'text/html')),
            ADD COLUMN charset text CONSTRAINT ck_documents_charset
                CHECK (charset ~ '^[a-z0-9._:-]{1,40}$')
        """
    )
    op.execute(
        """
        CREATE TABLE evidence.document_origins (
            document_id uuid NOT NULL CONSTRAINT fk_document_origins_document
                REFERENCES evidence.documents (id),
            requested_url text NOT NULL CONSTRAINT ck_document_origins_requested_url
                CHECK (length(requested_url) BETWEEN 1 AND 2048),
            final_url text NOT NULL CONSTRAINT ck_document_origins_final_url
                CHECK (length(final_url) BETWEEN 1 AND 2048),
            fetched_at timestamptz NOT NULL,
            title text CONSTRAINT ck_document_origins_title
                CHECK (length(title) BETWEEN 1 AND 500),
            published_on date,
            CONSTRAINT pk_document_origins PRIMARY KEY (document_id, requested_url)
        )
        """
    )
    op.execute("GRANT SELECT, INSERT, DELETE ON evidence.document_origins TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0014 is alleen vooruit; herstel een passende back-up")
