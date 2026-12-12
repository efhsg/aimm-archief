"""Evidence: wat leesroutes uit een levering nodig hebben (bugfix trage-leesrequests).

De normalisatie slaat per levering en normalisatieversie van haar dataset op wat een
leesroute of analyse uit de ruwe levering afleidt; een leespad leest de ruwe levering niet
meer. `aimm leveringen hernormaliseren` vult de tabel voor bestaande leveringen (deploy).
Verwijderen van een levering neemt haar afleiding mee.

Revision ID: 0051
Revises: 0050
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0051"
down_revision: str | Sequence[str] | None = "0050"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE evidence.delivery_extracts (
            delivery_id uuid NOT NULL CONSTRAINT fk_delivery_extracts_delivery_id_deliveries
                REFERENCES evidence.deliveries ON DELETE CASCADE,
            normalization_version smallint NOT NULL,
            extract jsonb NOT NULL,
            CONSTRAINT pk_delivery_extracts PRIMARY KEY (delivery_id, normalization_version)
        )
        """
    )
    op.execute("GRANT SELECT, INSERT ON evidence.delivery_extracts TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0051 is alleen vooruit; herstel een passende back-up")
