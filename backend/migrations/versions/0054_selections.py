"""selections

Revision ID: 0054
Revises: 0053
Create Date: 2026-12-15 03:21:55.159687
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0054"
down_revision: str | Sequence[str] | None = "0053"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE evidence.selections (
            id uuid PRIMARY KEY,
            company_id uuid NOT NULL REFERENCES securities.companies(id) ON DELETE CASCADE,
            reference_date date NOT NULL,
            content jsonb NOT NULL
        )
    """)
    op.execute(
        "CREATE INDEX ix_selections_company_day ON evidence.selections(company_id, reference_date)"
    )
    op.execute("GRANT SELECT, INSERT ON evidence.selections TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0054 is alleen vooruit; herstel een passende back-up")
