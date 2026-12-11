"""De eerste analyseopdracht en haar opslag binnen Application."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Literal, Protocol
from uuid import UUID

# De horizon die de belegger bij de eerste analyse kiest, in jaren (spec 36).
Horizon = Literal[1, 2, 3, 5]
HERSTARTREDEN = "Eerste analyse onderbroken door een herstart van de API. Kies Opnieuw opstellen."
# De uitkomst van een herziening die volgens Analytics de invoer van haar vertrekpunt houdt.
GEEN_WIJZIGING = "Geen aanname gewijzigd"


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
    horizon: Horizon = 5


@dataclass(frozen=True, slots=True)
class EersteAnalyseStart(EersteAnalyseOpdracht):
    """Het antwoord op de start: de opdracht met de peildatum van haar snapshot."""

    peildatum: date | None = None


Stapsoort = Literal["snapshot", "aannames", "controle", "bijstellen"]
# De soorten met een gemeten duur; `advies` is de aanbevelingsopdracht na de analyse.
Duursoort = Literal["aannames", "controle", "bijstellen", "advies"]


@dataclass(frozen=True, slots=True)
class Kasbrugreden:
    """De kasbrugtoets die het herstel startte.

    afwijking = |basis_j1 - gerealiseerd| / |gerealiseerd|, zoals in de toets zelf.
    """

    soort: Literal["kasbrug"]
    boekjaar: str
    gerealiseerd: Decimal
    basis_j1: Decimal
    afwijking: Decimal
    richting: Literal["hoger", "lager"]


@dataclass(frozen=True, slots=True)
class Overigereden:
    soort: Literal["overig"]
    herstelreden: str


@dataclass(frozen=True, slots=True)
class EersteAnalyseStap:
    opdracht_id: UUID
    nummer: int
    effect_id: UUID
    soort: Stapsoort
    poging: int
    begin: datetime
    einde: datetime | None = None
    uitkomst: Literal["klaar", "bijstellen", "mislukt"] | None = None
    reden: Kasbrugreden | Overigereden | None = None


@dataclass(frozen=True, slots=True)
class Verwachting:
    """Verwachte eindtijden; een vervallen tijd is None, met `reden` als beide vervallen."""

    analyse: datetime | None
    advies: datetime | None
    reden: Literal["langer", "geen_meting"] | None


@dataclass(frozen=True, slots=True)
class EersteAnalyseStand:
    snapshot_id: UUID | None
    peildatum: date | None
    opdracht: EersteAnalyseOpdracht | None
    # Peildatum van het snapshot van de opdracht, los van een later opgeslagen snapshot.
    opdracht_peildatum: date | None
    stappen: tuple[EersteAnalyseStap, ...]
    verwacht: Verwachting | None


class EersteAnalyseOpdrachten(Protocol):
    def onderbreek(self, gestart_voor: datetime) -> int: ...

    def start(self, opdracht: EersteAnalyseOpdracht) -> None: ...

    def laatste(self, effect_id: UUID, *, lock: bool = False) -> EersteAnalyseOpdracht | None: ...

    def bewaar(self, opdracht: EersteAnalyseOpdracht) -> None: ...

    def bewaar_stap(self, stap: EersteAnalyseStap) -> None: ...

    def stappen(self, opdracht_id: UUID) -> tuple[EersteAnalyseStap, ...]: ...

    def duren(self, aantal: int) -> dict[Duursoort, tuple[timedelta, ...]]: ...
