"""Welke bedrijfsdata rekenkern, rapport en modelvragen uit een snapshot lezen, en voor welke
periode (spec 41).

Dit is de enige declaratie; de verplichting in Evidence volgt uit de verplichte regels, de
open combinaties uit alle regels, beide via de samenstelling.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

Periode = Literal[
    "laatste_boekjaar", "laatste_jaareinde", "peildatum", "alle_boekjaren", "alle_jaareinden"
]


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
        "rentelasten_totaal",
        "rentebaten",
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
    *_regels("laatste_jaareinde", False, "contractverplichtingen"),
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
        "kortlopende_beleggingen",
        "netto_omzet",
        "bedrijfsresultaat_ifrs",
        "afschrijvingen_amortisatie",
        "capex_totaal",
        "aandelengebaseerde_beloning",
    ),
    # Tekstbegrippen op de peildatum (documentketen 4a): de aannamebeurt leest hun citaten als
    # anker voor groei, uitkering en stresspad; de rekenkern leest ze niet.
    *_regels("peildatum", False, "guidance", "kapitaalbeleid", "hoofdrisicos"),
    # De historie: maatstaven, kasbrug en multiples per afgesloten boekjaar, en wat het rapport
    # en de eerste analyse per boekjaar lezen (nieuwe schuld en aflossing).
    *_regels(
        "alle_boekjaren",
        False,
        "netto_omzet",
        "bedrijfsresultaat_ifrs",
        "afschrijvingen_amortisatie",
        "underlying_bedrijfsresultaat",
        "nettowinst_gewone_aandeelhouders",
        "operationele_kasstroom",
        "capex_totaal",
        "leasebetalingen",
        "betaalde_rente_buiten_cfo",
        "betaald_dividend",
        "inkoop_eigen_aandelen",
        "opname_schuld",
        "aflossing_schuld",
        "mutatie_werkkapitaal",
        "aandelengebaseerde_beloning",
        "leaseaflossingen",
        "leaserente",
        "rentelasten_totaal",
        "resultaat_voor_belasting",
        "belastinglast",
    ),
    *_regels(
        "alle_jaareinden",
        False,
        "aandelen_uitstaand",
        "slotkoers",
        "bruto_schuld_totaal",
        "liquide_middelen",
        "kortlopende_beleggingen",
        "minderheidsbelangen",
        "eigen_vermogen",
    ),
)

_GEDECLAREERD = frozenset((r.begrip, r.periode) for r in LEESBEHOEFTE)


def leest(begrip: str, periode: Periode) -> None:
    """Weiger een leespunt dat een niet-gedeclareerde combinatie leest."""
    if (begrip, periode) not in _GEDECLAREERD:
        raise ValueError(f"De rekenkern declareert {begrip} niet voor {periode}")


def leest_historie(begrip: str) -> None:
    """Weiger een lezing in de historie van een begrip dat niet voor alle boekjaren of alle
    jaareinden gedeclareerd is."""
    if not {(begrip, "alle_boekjaren"), (begrip, "alle_jaareinden")} & _GEDECLAREERD:
        raise ValueError(f"De rekenkern declareert {begrip} niet voor de historie")


class Jaarwaarden(dict[str, Decimal]):
    """De waarden van één afgesloten boekjaar; elke lezing toetst `leest_historie`."""

    def __getitem__(self, begrip: str) -> Decimal:
        leest_historie(begrip)
        return super().__getitem__(begrip)

    def __contains__(self, begrip: object) -> bool:
        leest_historie(str(begrip))
        return super().__contains__(begrip)

    def get(self, begrip: str, default: Decimal | None = None) -> Decimal | None:  # type: ignore[override]
        leest_historie(begrip)
        return super().get(begrip, default)
