"""Laat verschillende effecten dezelfde ESEF-LEI gebruiken.

Revision ID: 0045
Revises: 0044
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0045"
down_revision: str | Sequence[str] | None = "0044"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint(
        "uq_provider_identifiers_provider_code",
        "provider_identifiers",
        schema="securities",
        type_="unique",
    )
    op.create_index(
        "uq_provider_identifiers_provider_code",
        "provider_identifiers",
        ["provider", "code"],
        schema="securities",
        unique=True,
        postgresql_where=sa.text("provider <> 'esef'"),
    )


def downgrade() -> None:
    raise NotImplementedError("0045 is alleen vooruit; herstel een passende back-up")
