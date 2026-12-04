"""Evidence: dataset `wisselkoers` voor de dagkoersen van een valutapaar (spec 11)

De controles op de dataset van leveringen en imports staan nu ook `wisselkoers` toe; een
wisselkoersreeks is een EODHD-levering van `<paar>.FOREX` bij de slotkoersnotering.
Bestaande rijen veranderen niet. Uitsluitend vooruit migreren.

Revision ID: 0041
Revises: 0040
Create Date: 2026-12-04
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0041"
down_revision: str | Sequence[str] | None = "0040"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_DATASET = "CHECK (dataset IN ('eod', 'div', 'splits', 'fundamentals', 'esef', 'wisselkoers'))"


def upgrade() -> None:
    for table in ("deliveries", "imports"):
        op.execute(
            f"ALTER TABLE evidence.{table} DROP CONSTRAINT ck_{table}_dataset, "
            f"ADD CONSTRAINT ck_{table}_dataset {_DATASET}"
        )


def downgrade() -> None:
    raise NotImplementedError("0040 is alleen vooruit; herstel een passende back-up")
