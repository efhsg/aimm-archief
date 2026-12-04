"""Application: de eerste analyseopdracht bewaart de gekozen horizon (spec 36)

Bestaande opdrachten krijgen 5 jaar, de standaard van vóór deze keuze. Uitsluitend vooruit
migreren.

Revision ID: 0042
Revises: 0041
Create Date: 2026-12-04
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0042"
down_revision: str | Sequence[str] | None = "0041"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE application.eerste_analyses "
        "ADD COLUMN horizon smallint NOT NULL DEFAULT 5 CHECK (horizon IN (1, 2, 3, 5))"
    )


def downgrade() -> None:
    raise NotImplementedError("0042 is alleen vooruit; herstel een passende back-up")
