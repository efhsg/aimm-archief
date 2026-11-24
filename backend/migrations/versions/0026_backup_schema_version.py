"""Leg de schemaversie van elk back-upbestand vast."""

from collections.abc import Sequence

from alembic import op

revision: str = "0026"
down_revision: str | Sequence[str] | None = "0025"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TABLE backup.files ADD COLUMN schema_version text")
    op.execute(
        """
        CREATE FUNCTION backup.database_version() RETURNS text
            LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            RETURN (SELECT NULLIF(min(version_num), '') FROM public.alembic_version
                    HAVING count(*) = 1);
        EXCEPTION WHEN undefined_table THEN
            RETURN NULL;
        END;
        $$
        """
    )
    op.execute("REVOKE ALL ON FUNCTION backup.database_version() FROM PUBLIC")
    op.execute("GRANT EXECUTE ON FUNCTION backup.database_version() TO aimm_app")


def downgrade() -> None:
    op.execute("DROP FUNCTION backup.database_version()")
    op.execute("ALTER TABLE backup.files DROP COLUMN schema_version")
