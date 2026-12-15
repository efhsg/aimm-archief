"""pending_deliveries

Revision ID: 0053
Revises: 0052
Create Date: 2026-12-15 02:37:14.019566
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0053"
down_revision: str | Sequence[str] | None = "0052"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Herhaalde downloads kunnen dezelfde levering hebben met een andere ophaaltijd.
    op.execute("""
        CREATE TABLE evidence.pending_deliveries (
            attempt_id uuid PRIMARY KEY,
            delivery_id uuid NOT NULL REFERENCES evidence.deliveries(id) ON DELETE CASCADE,
            metadata jsonb NOT NULL CHECK (NOT (metadata->'record'->'parameters' ? 'api_token'))
        )
    """)
    op.execute("CREATE INDEX ix_pending_delivery ON evidence.pending_deliveries (delivery_id)")
    op.execute("GRANT SELECT, INSERT, DELETE ON evidence.pending_deliveries TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0053 is alleen vooruit; herstel een passende back-up")
