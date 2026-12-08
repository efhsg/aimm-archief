"""Application bezit de uitvoering; Equity Intelligence bezit het advies."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol
from uuid import UUID

from aimm.evidence.contracts import HeadlessReading


@dataclass(frozen=True, slots=True)
class Aanbevelingsopdracht:
    run_id: UUID
    id: UUID
    gestart: datetime
    status: Literal["bezig", "gereed", "mislukt"]
    reden: str | None
    provider: str
    cli_versie: str | None = None
    model: str | None = None
    aanbeveling_id: UUID | None = None


class AdviesSchrijver(Protocol):
    @property
    def provider(self) -> str: ...

    def read_json(self, schema: dict[str, object], text: str) -> HeadlessReading: ...


class Opdrachten(Protocol):
    def onderbreek(self, gestart_voor: datetime, now: datetime) -> int: ...

    def start(self, opdracht: Aanbevelingsopdracht) -> None: ...

    def eindtijd(self, run_id: UUID, opdracht_id: UUID) -> datetime | None: ...

    def laatste(self, run_id: UUID, *, lock: bool = False) -> Aanbevelingsopdracht | None: ...

    def bewaar(self, opdracht: Aanbevelingsopdracht) -> None: ...
