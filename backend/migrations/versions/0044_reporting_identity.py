"""Securities bewaart de juridische naam en de datum van verdergaan zonder ESEF.

Revision ID: 0044
Revises: 0043
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0044"
down_revision: str | Sequence[str] | None = "0043"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "provider_identifiers",
        sa.Column("legal_name", sa.Text(), nullable=True),
        schema="securities",
    )
    op.add_column(
        "securities", sa.Column("without_esef_on", sa.Date(), nullable=True), schema="securities"
    )


def downgrade() -> None:
    raise NotImplementedError("0044 is alleen vooruit; herstel een passende back-up")
