"""PostgreSQL-opslag voor Backups (schema `backup`, zie migratie 0003).

aimm_app mag hier alleen lezen en een aanvraag toevoegen. De adapter commit nooit.
"""

from collections.abc import Sequence
from typing import Any, TypeIs, get_args

from sqlalchemy import Row, text
from sqlalchemy.orm import Session

from aimm.backups.contracts import (
    BackupFile,
    BackupJob,
    BackupJobKind,
    BackupJobStatus,
)


def _is_kind(value: object) -> TypeIs[BackupJobKind]:
    return value in get_args(BackupJobKind)


def _is_status(value: object) -> TypeIs[BackupJobStatus]:
    return value in get_args(BackupJobStatus)


def _to_job(row: Row[*tuple[Any, ...]]) -> BackupJob:
    job_id, kind, status, file, message, requested_at, finished_at = row
    # De CHECK-constraints garanderen dit; een afwijking is een fout, geen stille cast.
    if not (_is_kind(kind) and _is_status(status)):
        raise ValueError(f"Onbekende soort of status in backup.jobs {job_id}")
    return BackupJob(
        id=job_id,
        kind=kind,
        status=status,
        file=file,
        message=message,
        requested_at=requested_at,
        finished_at=finished_at,
    )


class PostgresBackupsStore:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_files(self) -> list[BackupFile]:
        rows: Sequence[Row[*tuple[Any, ...]]] = self._session.execute(
            text(
                "WITH current_version AS MATERIALIZED "
                "(SELECT backup.database_version() AS version) "
                "SELECT name, created_at, size_bytes, schema_version, version "
                "FROM backup.files CROSS JOIN current_version ORDER BY name DESC"
            )
        ).all()
        return [
            BackupFile(
                name=name,
                created_at=created_at,
                size_bytes=size_bytes,
                schema_version=schema_version,
                database_schema_version=database_version,
            )
            for name, created_at, size_bytes, schema_version, database_version in rows
        ]

    def file_exists(self, name: str) -> bool:
        query = text("SELECT EXISTS (SELECT 1 FROM backup.files WHERE name = :name)")
        return bool(self._session.execute(query, {"name": name}).scalar_one())

    def recent_jobs(self, limit: int) -> list[BackupJob]:
        query = text(
            "SELECT id, kind, status, file, message, requested_at, finished_at "
            "FROM backup.jobs ORDER BY id DESC LIMIT :limit"
        )
        return [_to_job(row) for row in self._session.execute(query, {"limit": limit})]

    def add_job(self, kind: BackupJobKind, file: str | None) -> BackupJob | None:
        # De enige botsing is de unieke index op open aanvragen (ux_jobs_one_open).
        query = text(
            "INSERT INTO backup.jobs (kind, file) VALUES (:kind, :file) ON CONFLICT DO NOTHING "
            "RETURNING id, kind, status, file, message, requested_at, finished_at"
        )
        row = self._session.execute(query, {"kind": kind, "file": file}).one_or_none()
        return None if row is None else _to_job(row)
