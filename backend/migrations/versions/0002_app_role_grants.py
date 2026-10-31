"""Rechten voor de applicatierol aimm_app

De rol zelf maakt docker/db-init.sh bij een nieuw databasevolume. De migratierol blijft
eigenaar; aimm_app mag alleen lezen, toevoegen en wijzigen, en de migratiestatus lezen
voor readiness.

Revision ID: 0002
Revises: 0001
Create Date: 2026-10-31
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("GRANT USAGE ON SCHEMA securities TO aimm_app")
    op.execute("GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA securities TO aimm_app")
    # Tabellen uit latere migraties krijgen dezelfde rechten, zonder ze te vergeten.
    op.execute(
        "ALTER DEFAULT PRIVILEGES IN SCHEMA securities "
        "GRANT SELECT, INSERT, UPDATE ON TABLES TO aimm_app"
    )
    op.execute("GRANT SELECT ON public.alembic_version TO aimm_app")


def downgrade() -> None:
    op.execute("REVOKE SELECT ON public.alembic_version FROM aimm_app")
    op.execute(
        "ALTER DEFAULT PRIVILEGES IN SCHEMA securities "
        "REVOKE SELECT, INSERT, UPDATE ON TABLES FROM aimm_app"
    )
    op.execute("REVOKE SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA securities FROM aimm_app")
    op.execute("REVOKE USAGE ON SCHEMA securities FROM aimm_app")
