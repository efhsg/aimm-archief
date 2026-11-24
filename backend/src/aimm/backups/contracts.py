"""Publieke Backups-contracten: back-upbestanden en aanvragen, zonder opslagdetails."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

# Eigen back-upbestanden: UTC-tijdstempel en soort. Gelijk aan de controles in migratie
# 0003 en docker/backup.sh; de dienst raakt alleen bestanden met deze naam aan.
BACKUP_NAME_PATTERN = r"^aimm-[0-9]{8}T[0-9]{6}Z-(daily|manual|pre-restore)\.dump$"

BackupJobKind = Literal["daily", "manual", "restore"]
BackupJobStatus = Literal["requested", "running", "succeeded", "failed"]
BackupSchemaReason = Literal[
    "database_version_unknown", "backup_version_unknown", "version_mismatch"
]


@dataclass(frozen=True, slots=True)
class BackupFile:
    name: str
    created_at: datetime
    size_bytes: int
    schema_version: str | None
    database_schema_version: str | None

    @property
    def schema_reason(self) -> BackupSchemaReason | None:
        if self.database_schema_version is None:
            return "database_version_unknown"
        if self.schema_version is None:
            return "backup_version_unknown"
        if self.schema_version != self.database_schema_version:
            return "version_mismatch"
        return None


@dataclass(frozen=True, slots=True)
class BackupJob:
    """Een aanvraag aan de back-updienst. `file` is bij herstel de gekozen back-up,
    anders de gemaakte; `message` licht een mislukking of het resultaat toe."""

    id: int
    kind: BackupJobKind
    status: BackupJobStatus
    file: str | None
    message: str | None
    requested_at: datetime
    finished_at: datetime | None


@dataclass(frozen=True, slots=True)
class BackupOverview:
    """Bestanden van nieuw naar oud en de recentste aanvragen, nieuwste eerst."""

    files: list[BackupFile]
    jobs: list[BackupJob]


class BackupNotFoundError(Exception):
    """De gekozen back-up staat niet in de lijst."""

    def __init__(self, name: str) -> None:
        super().__init__(f"Back-up {name} bestaat niet")
        self.name = name


class BackupBusyError(Exception):
    """Er staat al een back-up of herstel open; er loopt er hoogstens één tegelijk."""
