"""Securities: onderneming, effect en notering

Revision ID: 0001
Revises:
Create Date: 2026-10-30
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(sa.schema.CreateSchema("securities"))
    op.create_table(
        "companies",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("seed_key", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_companies")),
        sa.UniqueConstraint("seed_key", name=op.f("uq_companies_seed_key")),
        schema="securities",
    )
    op.create_table(
        "securities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("is_fictitious", sa.Boolean(), nullable=False),
        sa.CheckConstraint(
            "char_length(name) BETWEEN 1 AND 200", name=op.f("ck_securities_name_length")
        ),
        sa.ForeignKeyConstraint(
            ["company_id"],
            ["securities.companies.id"],
            name=op.f("fk_securities_company_id_companies"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_securities")),
        schema="securities",
    )
    op.create_index(
        op.f("ix_securities_securities_company_id"),
        "securities",
        ["company_id"],
        unique=False,
        schema="securities",
    )
    op.create_table(
        "listings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("security_id", sa.Uuid(), nullable=False),
        sa.Column("exchange", sa.Text(), nullable=False),
        sa.Column("symbol", sa.Text(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.ForeignKeyConstraint(
            ["security_id"],
            ["securities.securities.id"],
            name=op.f("fk_listings_security_id_securities"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_listings")),
        sa.UniqueConstraint("exchange", "symbol", name=op.f("uq_listings_exchange_symbol")),
        sa.UniqueConstraint("security_id", name=op.f("uq_listings_security_id")),
        schema="securities",
    )


def downgrade() -> None:
    op.drop_table("listings", schema="securities")
    op.drop_index(
        op.f("ix_securities_securities_company_id"), table_name="securities", schema="securities"
    )
    op.drop_table("securities", schema="securities")
    op.drop_table("companies", schema="securities")
    op.execute(sa.schema.DropSchema("securities"))
