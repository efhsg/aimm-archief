"""De prompts van de AI-beurten als versiebeheerde documenten (spec 34).

Elk bestand heeft een metakop tussen `---`-regels met het versienummer; de modeltekst eronder
staat onder Rol, Doel, Invoer, Uitvoer en Grenzen. De beurten voegen alleen JSON toe.
"""

from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from typing import Literal

type Promptnaam = Literal["aanname", "herzien", "herstel", "advies"]

NAMEN: dict[Promptnaam, str] = {
    "aanname": "Aannamebeurt",
    "herzien": "Herzieningsbeurt",
    "herstel": "Herstelbeurt",
    "advies": "Adviesbeurt",
}


@dataclass(frozen=True, slots=True)
class Prompt:
    naam: Promptnaam
    titel: str
    versie: int
    tekst: str


@cache
def prompt(naam: Promptnaam) -> Prompt:
    """De actuele prompt: versie uit de metakop, modeltekst zonder metakop."""
    inhoud = files(__package__).joinpath(f"{naam}.md").read_text(encoding="utf-8")
    _, kop, tekst = inhoud.split("---\n", 2)
    velden = dict(regel.split(": ", 1) for regel in kop.strip().splitlines())
    return Prompt(naam, NAMEN[naam], int(velden["versie"]), tekst.strip())


def prompts() -> tuple[Prompt, ...]:
    return tuple(prompt(naam) for naam in NAMEN)
