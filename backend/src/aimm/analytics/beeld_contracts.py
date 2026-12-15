"""Opgeslagen ankers en uitkomsten voor de aannames van een run."""

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Literal

type Strooksleutel = Literal[
    "verkoopmultiple", "ebitmarge", "kans", "omzet", "investeringen", "k_e"
]
type Strookeenheid = Literal["procent", "multiple", "bedrag"]


@dataclass(frozen=True, slots=True)
class Aannamestip:
    rol: str
    waarde: Decimal | None
    # De modelreden uit de herkomst; None zonder reden.
    reden: str | None
    # Verkoopstrook: de omzetgroei in jaar 5 van dit scenario.
    onder: Decimal | None = None


@dataclass(frozen=True, slots=True)
class Bandbreedte:
    laag: Decimal
    hoog: Decimal
    # Het eerste en laatste boekjaar van de eigen historie; None zonder jaartallen.
    van: str | None
    tot: str | None


@dataclass(frozen=True, slots=True)
class Omslag:
    """De ruit voor KOPEN: waarde op de as, relatieve afstand en wat ze aanneemt."""

    waarde: Decimal | None
    afstand: Decimal | None
    label: str | None
    reden: str | None


@dataclass(frozen=True, slots=True)
class Aannamestrook:
    sleutel: Strooksleutel
    naam: str
    eenheid: Strookeenheid
    maat: str | None
    stippen: tuple[Aannamestip, ...]
    gewogen: Decimal | None
    gewogen_reden: str | None
    anker: Decimal | None
    anker_label: str | None
    anker_reden: str | None
    historie: Bandbreedte | None
    historie_reden: str | None
    omslag: Omslag
    waarschuwingen: tuple[str, ...]
    # Het tegenbewijs van de dragende aanname uit het nieuwste advies; None zonder.
    tegenargument: str | None = None
    tegenargumenten: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Groeireeks:
    rol: str
    # Omzet(t) / omzet(t-1) - 1 per opgeslagen modeljaar 1..5; None zonder vorige omzet.
    groei: tuple[Decimal | None, ...]
    omzet_jaar5: Decimal | None


@dataclass(frozen=True, slots=True)
class OverigeAanname:
    rol: str
    kasbuffer: Decimal | None
    uitkering: Decimal | None
    inkoop: Decimal | None


@dataclass(frozen=True, slots=True)
class AannamesInBeeld:
    irr: Decimal | None
    q: Decimal
    houdgrens: Decimal | None
    # Gewogen rendement min eis, in fractie; de weergave toont het in procentpunt.
    verschil_met_eis: Decimal | None
    stroken: tuple[Aannamestrook, ...]
    groei: tuple[Groeireeks, ...]
    omzet_nu: Decimal | None
    ttm_groei: Decimal | None
    ttm_reden: str | None
    boekjaargroei: Decimal | None
    boekjaar: str | None
    overige: tuple[OverigeAanname, ...]
    overige_waarschuwingen: tuple[str, ...]
    horizon: int
