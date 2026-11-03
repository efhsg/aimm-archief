"""Echte effectidentiteit en meerdere noteringen; uitsluitend vooruit migreren."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("securities", sa.Column("isin", sa.String(12)), schema="securities")
    op.add_column("securities", sa.Column("share_class", sa.Text()), schema="securities")
    op.create_unique_constraint("uq_securities_isin", "securities", ["isin"], schema="securities")
    # Fictieve bestaande effecten krijgen bewust geen verzonnen ISIN of aandelenklasse.
    op.drop_constraint("uq_listings_security_id", "listings", schema="securities")
    op.create_index(
        "ix_securities_listings_security_id", "listings", ["security_id"], schema="securities"
    )
    op.add_column(
        "listings",
        sa.Column("quote_unit", sa.Numeric(), nullable=False, server_default="1"),
        schema="securities",
    )
    op.alter_column("listings", "quote_unit", server_default=None, schema="securities")
    op.create_table(
        "provider_identifiers",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("listing_id", sa.Uuid(), sa.ForeignKey("securities.listings.id"), nullable=False),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("valid_from", sa.Date(), nullable=False),
        sa.Column("valid_until", sa.Date()),
        sa.UniqueConstraint("provider", "code", name="uq_provider_identifiers_provider_code"),
        sa.CheckConstraint(
            "valid_until IS NULL OR valid_until >= valid_from",
            name=op.f("ck_provider_identifiers_validity"),
        ),
        schema="securities",
    )
    op.create_index(
        "ix_securities_provider_identifiers_listing_id",
        "provider_identifiers",
        ["listing_id"],
        schema="securities",
    )


def downgrade() -> None:
    raise NotImplementedError("0004 is alleen vooruit; herstel een passende back-up")
