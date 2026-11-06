"""Evidence: documenten per aandeel (F2.4)

Metadata van de bestanden in het documentvolume. `storage_ref` is een relatieve
verwijzing onder de documentmap, nooit een hostpad. Een document is uniek per aandeel en
inhoud (SHA-256), zodat hetzelfde bestand bij hetzelfde aandeel geen tweede regel maakt,
ook niet gelijktijdig. `security_id` heeft bewust geen foreign key naar schema
`securities`, zoals 0005. Alleen toevoegen: aimm_app mag lezen en toevoegen, niet
wijzigen of verwijderen. Uitsluitend vooruit migreren.

Revision ID: 0006
Revises: 0005
Create Date: 2026-11-06
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0006"
down_revision: str | Sequence[str] | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE evidence.documents (
            id uuid CONSTRAINT pk_documents PRIMARY KEY,
            security_id uuid NOT NULL,
            filename text NOT NULL CONSTRAINT ck_documents_filename
                CHECK (length(filename) BETWEEN 1 AND 255),
            media_type text NOT NULL CONSTRAINT ck_documents_media_type
                CHECK (media_type IN ('application/pdf', 'text/plain')),
            size_bytes bigint NOT NULL CONSTRAINT ck_documents_size
                CHECK (size_bytes BETWEEN 1 AND 52428800),
            sha256 text NOT NULL CONSTRAINT ck_documents_sha256 CHECK (sha256 ~ '^[0-9a-f]{64}$'),
            storage_ref text NOT NULL,
            added_at timestamptz NOT NULL,
            CONSTRAINT uq_documents_content UNIQUE (security_id, sha256)
        )
        """
    )
    op.execute("GRANT SELECT, INSERT ON evidence.documents TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0006 is alleen vooruit; herstel een passende back-up")
