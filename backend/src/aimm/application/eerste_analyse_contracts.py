"""De eerste analyseopdracht en haar opslag binnen Application."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal, Protocol
from uuid import UUID


@dataclass(frozen=True, slots=True)
class EersteAnalyseOpdracht:
    effect_id: UUID
    snapshot_id: UUID
    id: UUID
    gestart: datetime
    status: Literal["bezig", "gereed", "mislukt"]
    reden: str | None
    provider: str
    cli_versie: str | None = None
    model: str | None = None
    run_id: UUID | None = None


@dataclass(frozen=True, slots=True)
class EersteAnalyseStand:
    snapshot_id: UUID | None
    peildatum: date | None
    opdracht: EersteAnalyseOpdracht | None


class EersteAnalyseOpdrachten(Protocol):
    def onderbreek(self, gestart_voor: datetime) -> int: ...

    def start(self, opdracht: EersteAnalyseOpdracht) -> None: ...

    def laatste(self, effect_id: UUID, *, lock: bool = False) -> EersteAnalyseOpdracht | None: ...

    def bewaar(self, opdracht: EersteAnalyseOpdracht) -> None: ...
