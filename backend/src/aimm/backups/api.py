"""Publieke Backups-operaties: lijst tonen en de back-updienst een opdracht geven.

De dienst (docker/backup.sh) voert de aanvragen uit met de migratierol; deze module
schrijft alleen de aanvraag. De opslag wordt geïnjecteerd via `_BackupsStore`.
"""

from typing import Protocol

from aimm.backups.contracts import (
    BackupBusyError,
    BackupFile,
    BackupJob,
    BackupJobKind,
    BackupNotFoundError,
    BackupOverview,
)

_RECENT_JOBS = 10


class _BackupsStore(Protocol):
    def list_files(self) -> list[BackupFile]: ...

    def file_exists(self, name: str) -> bool: ...

    def recent_jobs(self, limit: int) -> list[BackupJob]: ...

    def add_job(self, kind: BackupJobKind, file: str | None) -> BackupJob | None:
        """Voegt een aanvraag toe; None als er al een open aanvraag is."""
        ...


class Backups:
    def __init__(self, store: _BackupsStore) -> None:
        self._store = store

    def overview(self) -> BackupOverview:
        return BackupOverview(
            files=self._store.list_files(), jobs=self._store.recent_jobs(_RECENT_JOBS)
        )

    def request_backup(self) -> BackupJob:
        return self._add(self._store.add_job("manual", None))

    def request_restore(self, name: str) -> BackupJob:
        """Herstel van een back-up uit de lijst; de dienst maakt eerst een back-up."""
        if not self._store.file_exists(name):
            raise BackupNotFoundError(name)
        return self._add(self._store.add_job("restore", name))

    @staticmethod
    def _add(job: BackupJob | None) -> BackupJob:
        if job is None:
            raise BackupBusyError
        return job
