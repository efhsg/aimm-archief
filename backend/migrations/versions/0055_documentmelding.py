"""documentmelding

Revision ID: 0055
Revises: 0054
Create Date: 2026-12-15 12:55:13.194321
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0055"
down_revision: str | Sequence[str] | None = "0054"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "recommendations", sa.Column("documentmelding", sa.Text()), schema="equity_intelligence"
    )
    # Alleen een afgeronde opdracht met dezelfde adviesversie bewijst een eerdere melding.
    op.execute("""
        UPDATE equity_intelligence.recommendations AS advies
        SET documentmelding = opdracht.reden
        FROM application.aanbevelingsopdrachten AS opdracht
        WHERE opdracht.run_id = advies.run_id AND opdracht.aanbeveling_id = advies.id
          AND opdracht.status = 'gereed' AND opdracht.reden IS NOT NULL
    """)


def downgrade() -> None:
    raise NotImplementedError("0055 is alleen vooruit; herstel een passende back-up")
