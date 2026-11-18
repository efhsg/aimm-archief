"""Evidence: de catalogusversie van een figure-run (lease-definitie)

Elke nieuwe figure-run legt de catalogusversie vast waaronder hij las. Een run van vóór deze
migratie blijft zonder versie (NULL): die geldt als ouder dan elke versie, zodat een run onder
een nieuwere versie zijn niet opnieuw geleverde automatische waarden kan intrekken.
Uitsluitend vooruit migreren.

Revision ID: 0023
Revises: 0022
Create Date: 2026-11-18
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0023"
down_revision: str | Sequence[str] | None = "0022"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE evidence.figure_runs
            ADD COLUMN catalog_version integer
                CONSTRAINT ck_figure_runs_catalog_version CHECK (catalog_version > 0)
        """
    )


def downgrade() -> None:
    raise NotImplementedError("0023 is alleen vooruit; herstel een passende back-up")
