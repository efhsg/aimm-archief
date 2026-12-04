"""Evidence: de leesversie van een figure-run (spec 38)

Elke nieuwe figure-run legt naast de catalogusversie de leesversie (`FIGURE_READ_VERSION`)
vast waaronder hij las. Bestaande runs krijgen 1, zodat de invoering niets opnieuw laat lezen
(besluit Erwin, 4 december 2026). Uitsluitend vooruit migreren.

Revision ID: 0043
Revises: 0042
Create Date: 2026-12-04
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0043"
down_revision: str | Sequence[str] | None = "0042"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE evidence.figure_runs
            ADD COLUMN read_version integer NOT NULL DEFAULT 1
                CONSTRAINT ck_figure_runs_read_version CHECK (read_version > 0)
        """
    )
    op.execute("ALTER TABLE evidence.figure_runs ALTER COLUMN read_version DROP DEFAULT")


def downgrade() -> None:
    raise NotImplementedError("0043 is alleen vooruit; herstel een passende back-up")
