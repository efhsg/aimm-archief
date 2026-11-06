"""Evidence: tekst per pagina of passage van een document (F2.8)

De tekst is afgeleid van het ongewijzigde bestand en altijd opnieuw te maken. Per document
één extractie met status, extractor en aantallen; `run_id` hoort bij de laatste start, en
alleen die run legt zijn uitkomst vast. Een passage is een fysieke PDF-pagina of een
tekstpassage, genummerd vanaf 1; het mediatype van het document bepaalt welke. Een nieuwe
extractie vervangt beide, dus aimm_app mag hier ook wijzigen en verwijderen;
`evidence.documents` houdt zijn rechten. Uitsluitend vooruit migreren.

Revision ID: 0008
Revises: 0007
Create Date: 2026-11-06
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0008"
down_revision: str | Sequence[str] | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE evidence.document_extractions (
            document_id uuid CONSTRAINT pk_document_extractions PRIMARY KEY
                CONSTRAINT fk_document_extractions_document REFERENCES evidence.documents (id),
            run_id uuid NOT NULL,
            status text NOT NULL CONSTRAINT ck_document_extractions_status
                CHECK (status IN ('bezig', 'gereed', 'geen_tekst', 'mislukt')),
            extractor text,
            extractor_version text,
            item_count integer CONSTRAINT ck_document_extractions_item_count
                CHECK (item_count >= 0),
            empty_count integer CONSTRAINT ck_document_extractions_empty_count
                CHECK (empty_count BETWEEN 0 AND item_count),
            reason text CONSTRAINT ck_document_extractions_reason
                CHECK (length(reason) BETWEEN 1 AND 200),
            started_at timestamptz NOT NULL,
            finished_at timestamptz,
            CONSTRAINT ck_document_extractions_finished
                CHECK ((status = 'bezig') = (finished_at IS NULL)),
            CONSTRAINT ck_document_extractions_failed
                CHECK ((status = 'mislukt') = (reason IS NOT NULL))
        )
        """
    )
    op.execute(
        """
        CREATE TABLE evidence.document_passages (
            document_id uuid NOT NULL CONSTRAINT fk_document_passages_extraction
                REFERENCES evidence.document_extractions (document_id),
            position integer NOT NULL CONSTRAINT ck_document_passages_position
                CHECK (position >= 1),
            text text NOT NULL,
            CONSTRAINT pk_document_passages PRIMARY KEY (document_id, position)
        )
        """
    )
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE "
        "ON evidence.document_extractions, evidence.document_passages TO aimm_app"
    )


def downgrade() -> None:
    raise NotImplementedError("0008 is alleen vooruit; herstel een passende back-up")
