"""Back-up: aanvragen en bestandslijst voor het beheermenu

Schema `backup` hoort bij de back-updienst (docker/backup.sh), die als migratierol
werkt. De dienst neemt dit schema niet op in een back-up, zodat herstel de aanvragen
en de lijst niet terugzet. aimm_app mag alleen lezen en een aanvraag toevoegen; een
gedeeltelijke unieke index laat hoogstens één open aanvraag tegelijk toe.

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-01
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA backup")
    op.execute(
        r"""
        CREATE TABLE backup.jobs (
            id bigint GENERATED ALWAYS AS IDENTITY CONSTRAINT pk_jobs PRIMARY KEY,
            kind text NOT NULL
                CONSTRAINT ck_jobs_kind CHECK (kind IN ('daily', 'manual', 'restore')),
            status text NOT NULL DEFAULT 'requested'
                CONSTRAINT ck_jobs_status
                CHECK (status IN ('requested', 'running', 'succeeded', 'failed')),
            -- Gelijk aan BACKUP_NAME_PATTERN (aimm.backups.contracts) en docker/backup.sh.
            file text CONSTRAINT ck_jobs_file
                CHECK (file ~ '^aimm-[0-9]{8}T[0-9]{6}Z-(daily|manual|pre-restore)\.dump$'),
            message text,
            requested_at timestamptz NOT NULL DEFAULT now(),
            finished_at timestamptz,
            CONSTRAINT ck_jobs_restore_file CHECK (kind <> 'restore' OR file IS NOT NULL)
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX ux_jobs_one_open ON backup.jobs ((true)) "
        "WHERE status IN ('requested', 'running')"
    )
    op.execute(
        r"""
        CREATE TABLE backup.files (
            name text CONSTRAINT pk_files PRIMARY KEY
                CONSTRAINT ck_files_name
                CHECK (name ~ '^aimm-[0-9]{8}T[0-9]{6}Z-(daily|manual|pre-restore)\.dump$'),
            size_bytes bigint NOT NULL,
            created_at timestamptz NOT NULL
        )
        """
    )
    op.execute("GRANT USAGE ON SCHEMA backup TO aimm_app")
    op.execute("GRANT SELECT ON backup.jobs, backup.files TO aimm_app")
    op.execute("GRANT INSERT (kind, file) ON backup.jobs TO aimm_app")


def downgrade() -> None:
    op.execute("DROP SCHEMA backup CASCADE")
