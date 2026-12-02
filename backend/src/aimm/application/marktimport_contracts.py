"""De marktimporttaak en haar lokale status."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal, Protocol
from uuid import UUID

MARKTNAMEN = {
    "risicovrije_rente": "Risicovrije rente",
    "erp": "ERP",
    "impliciet_indexrendement": "Indexrendement",
    "wettelijk_belastingtarief": "Belastingtarief",
    "ongeleverde_sectorbeta": "Sectorbèta",
}


@dataclass(frozen=True, slots=True)
class MarktImportTaak:
    effect_id: UUID
    id: UUID
    gestart: datetime
    peildatum: date
    status: Literal["bezig", "actueel", "geslaagd", "deels mislukt", "mislukt"]
    reden: str | None = None


@dataclass(frozen=True, slots=True)
class MarktImportStand:
    begrippen: int
    feiten: int
    taak: MarktImportTaak | None


class MarktImportTaken(Protocol):
    def start(self, taak: MarktImportTaak) -> bool: ...

    def laatste(self, effect_id: UUID) -> MarktImportTaak | None: ...

    def lees(self, effect_id: UUID, taak_id: UUID) -> MarktImportTaak | None: ...

    def bewaar(self, taak: MarktImportTaak) -> None: ...

    def onderbreek(self, gestart_voor: datetime) -> int: ...
