"""Evidence: dataset en keuze van bronsoort SEC.

Revision ID: 0046
Revises: 0045
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0046"
down_revision: str | Sequence[str] | None = "0045"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_DATASET = (
    "CHECK (dataset IN ('eod', 'div', 'splits', 'fundamentals', 'esef', 'wisselkoers', 'sec'))"
)


def upgrade() -> None:
    for table in ("deliveries", "imports"):
        op.execute(
            f"ALTER TABLE evidence.{table} DROP CONSTRAINT ck_{table}_dataset, "
            f"ADD CONSTRAINT ck_{table}_dataset {_DATASET}"
        )
    op.execute(
        "ALTER TABLE evidence.choices DROP CONSTRAINT ck_choices_source, "
        "ADD CONSTRAINT ck_choices_source CHECK (source IN ('esef', 'sec', 'eodhd', 'document'))"
    )


def downgrade() -> None:
    raise NotImplementedError("0046 is alleen vooruit; herstel een passende back-up")
