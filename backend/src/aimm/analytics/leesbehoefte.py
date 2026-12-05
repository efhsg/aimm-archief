"""Welke bedrijfsdata de rekenkern uit een snapshot leest, en voor welke periode (spec 41).

Dit is de enige declaratie; de verplichting in Evidence volgt eruit via de samenstelling.
"""

from dataclasses import dataclass
from typing import Literal

Periode = Literal["laatste_boekjaar", "laatste_jaareinde", "peildatum"]


@dataclass(frozen=True, slots=True)
class Leesregel:
    begrip: str
    periode: Periode
    # Verplicht: de rekenkern leest de waarde voor waardering, opening of kasbrug, dus zonder
    # haar is het snapshot onvolledig. Niet verplicht: ze leest het begrip alleen als
    # alternatief, ter vergelijking of als tussentijdse opening.
    verplicht: bool


def _regels(periode: Periode, verplicht: bool, *begrippen: str) -> tuple[Leesregel, ...]:
    return tuple(Leesregel(begrip, periode, verplicht) for begrip in begrippen)


LEESBEHOEFTE: tuple[Leesregel, ...] = (
    # Stromen van het laatste afgesloten boekjaar: basislijn, opening en kasbrug.
    *_regels(
        "laatste_boekjaar",
        True,
        "netto_omzet",
        "bedrijfsresultaat_ifrs",
        "afschrijvingen_amortisatie",
        "aandelengebaseerde_beloning",
        "rentelasten_totaal",
        "rentebaten",
        "resultaat_voor_belasting",
        "belastinglast",
        "nettowinst_gewone_aandeelhouders",
        "betaalde_rente_buiten_cfo",
        "operationele_kasstroom",
        "capex_totaal",
        "leasebetalingen",
        "mutatie_werkkapitaal",
    ),
    *_regels(
        "laatste_boekjaar",
        False,
        "leaserente",
        "leaseaflossingen",
        "vrije_kasstroom_onderneming",
    ),
    # Balans per het laatste jaareinde: opening, werkkapitaal, marktinvoer en EV-posten.
    *_regels(
        "laatste_jaareinde",
        True,
        "liquide_middelen",
        "voorraden",
        "handelsvorderingen",
        "schulden_aan_leveranciers",
        "bruto_schuld_totaal",
        "minderheidsbelangen",
        "kortlopende_beleggingen",
    ),
    # Op de peildatum: de beurswaarde, en de tussentijdse opening als die er is.
    *_regels("peildatum", True, "aandelen_uitstaand", "slotkoers"),
    *_regels(
        "peildatum",
        False,
        "liquide_middelen",
        "bruto_schuld_totaal",
        "voorraden",
        "handelsvorderingen",
        "schulden_aan_leveranciers",
    ),
)

_GEDECLAREERD = frozenset((r.begrip, r.periode) for r in LEESBEHOEFTE)


def leest(begrip: str, periode: Periode) -> None:
    """Weiger een leespunt dat een niet-gedeclareerde combinatie leest."""
    if (begrip, periode) not in _GEDECLAREERD:
        raise ValueError(f"De rekenkern declareert {begrip} niet voor {periode}")
