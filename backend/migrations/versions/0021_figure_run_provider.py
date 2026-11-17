"""Evidence: de provider van een figure-run (ai-providers)

Elke figure-run legt vast welke provider de cijfers las: `codex` of `claude`
(`AIMM_AI_PROVIDER`). Bestaande runs lazen met Codex en krijgen `codex`. Zonder standaard:
een nieuwe run krijgt de provider bij de start. Uitsluitend vooruit migreren.

Revision ID: 0021
Revises: 0020
Create Date: 2026-11-17
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0021"
down_revision: str | Sequence[str] | None = "0020"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE evidence.figure_runs
            ADD COLUMN provider text NOT NULL DEFAULT 'codex'
                CONSTRAINT ck_figure_runs_provider CHECK (provider IN ('codex', 'claude'))
        """
    )
    op.execute("ALTER TABLE evidence.figure_runs ALTER COLUMN provider DROP DEFAULT")


def downgrade() -> None:
    raise NotImplementedError("0021 is alleen vooruit; herstel een passende back-up")
