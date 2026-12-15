"""Cijfers uit documenten (documentcijfers): de vaste controle van een voorgestelde waarde,
en van een citaat voor een tekstbegrip (documentketen 4a: `check_quote`).

Pure functies, zonder opslag, netwerk of klok. Een taalmodel noemt per waarde begrip,
periode, pagina, regellabel, kolomkop, de getoonde tekst van het getal, schaal en valuta;
deze module accepteert de waarde alleen als die gegevens op de genoemde pagina staan en de
getoonde tekst een toegestane getalnotatie heeft. Kolomgrenzen worden vóór normalisatie
uit de ruwe layout gelezen; binnen een cel wordt witruimte genormaliseerd.

Getalnotatie: cijfers, één min-teken vooraan of haakjes eromheen, `,` en `.`, en als
duizendtalscheiding ook een spatie of apostrof (`'` of U+2019). Een spatie of apostrof is altijd
een duizendtalscheiding en wordt door precies drie cijfers gevolgd. Staan `,` en `.` er
beide in, dan is het laatste het decimaalteken; staat er één van beide in, gevolgd door
precies drie cijfers, dan is het een duizendtalscheiding, anders een decimaalteken. Elke
andere vorm wordt afgewezen.
"""

from collections.abc import Sequence
from dataclasses import replace
from decimal import Decimal

from aimm.evidence.contracts import (
    FIGURE_REASON_MAX_LENGTH,
    FIGURE_TEXT_MAX_CHARS,
    FigureProposal,
    FigureQuote,
    FigureReading,
    FigureRejection,
    FigureRequest,
)
from aimm.figure_proof import (
    check_cells,
    check_figure,
    column_dates,
    normalize,
    shown_number,
    signed_value,
)

# Wie de leescode wijzigt (`figures.py`, `adapters/figure_prompt.py`, de figure-lezers in
# `adapters/codex.py` en `adapters/claude.py`, `figure_request`, `record_figure_run` en
# `_figure_values` in `evidence/api.py`, en hun hulpfuncties), verhoogt dit getal.
FIGURE_READ_VERSION = 4
__all__ = [
    "FIGURE_READ_VERSION",
    "check_cells",
    "check_figure",
    "check_quote",
    "column_dates",
    "figure_parts",
    "merge_readings",
    "most_precise",
    "shown_number",
    "signed_value",
]


def check_quote(quote: str, passage: str) -> str | None:
    """Staat het citaat letterlijk in zijn pagina of passage, met witruimte genormaliseerd
    (`normalize`)? None als het past, anders de korte reden."""
    text = normalize(quote)
    if not text:
        return "leeg citaat"
    if text not in normalize(passage):
        return "het citaat staat niet letterlijk in die pagina of passage"
    return None


def most_precise(values: Sequence[tuple[Decimal, Decimal]]) -> int | None:
    """Van (waarde, afrondingsafstand) de index van de preciezste waarde, als elke andere
    binnen haar eigen afrondingsafstand ervan ligt; anders None."""
    best = min(range(len(values)), key=lambda index: values[index][1])
    exact = values[best][0]
    return best if all(abs(value - exact) <= rounding for value, rounding in values) else None


def figure_parts(request: FigureRequest) -> tuple[FigureRequest, ...]:
    """Opeenvolgende delen van hooguit `FIGURE_TEXT_MAX_CHARS` tekens op pagina- of
    passagegrenzen; een grotere pagina is een eigen deel. Elk deel heeft dezelfde vraag en
    alleen zijn eigen pagina's, genummerd zoals in het document."""
    parts: list[FigureRequest] = []
    start = size = 0
    for index, page in enumerate(request.pages):
        if index > start and size + len(page) > FIGURE_TEXT_MAX_CHARS:
            parts.append(replace(request, pages=request.pages[start:index], first=start + 1))
            start, size = index, 0
        size += len(page)
    parts.append(replace(request, pages=request.pages[start:], first=start + 1))
    return tuple(parts)


def merge_readings(
    parts: Sequence[FigureRequest], readings: Sequence[FigureReading]
) -> FigureReading:
    """Eén uitkomst uit de modelbeurten per deel (`figure_parts`).

    Zegt een deel dat de tekst over een andere onderneming gaat, dan telt geen deel: de
    uitkomst heeft die reden. Een mislukt deel wordt een afwijzing "deel N: <reden>"; een
    voorstel met een cel buiten zijn deel wordt afgewezen, net als een citaat buiten zijn deel.
    Telt geen deel, dan heeft de uitkomst de reden(en). Bij één deel blijft de uitkomst zoals
    de beurt haar gaf."""
    many = len(parts) > 1
    if not many and not readings[0].other_company:
        return readings[0]
    proposals: list[FigureProposal] = []
    quotes: list[FigureQuote] = []
    rejections: list[FigureRejection] = []
    failed: list[str] = []
    for number, (part, reading) in enumerate(zip(parts, readings, strict=True), 1):
        prefix = f"deel {number}: " if many else ""
        if reading.other_company:
            other = f"{prefix}de tekst gaat over een andere onderneming dan {part.company}"
            return _merged(readings, (), (), other, ())
        if reading.reason is not None:
            failed.append(prefix + reading.reason)
            continue
        last = part.first + len(part.pages) - 1
        for proposal in reading.proposals:
            outside = [c.position for c in proposal.cells if not part.first <= c.position <= last]
            if many and outside:
                rejections.append(
                    FigureRejection(
                        proposal.concept[:100],
                        proposal.period[:100],
                        proposal.position,
                        f"positie {outside[0]} valt buiten deel {number} "
                        f"(pagina {part.first} tot en met {last})",
                    )
                )
                continue
            proposals.append(proposal)
        for quote in reading.quotes:
            if many and not part.first <= quote.position <= last:
                rejections.append(
                    FigureRejection(
                        quote.concept[:100],
                        "",
                        quote.position,
                        f"positie {quote.position} valt buiten deel {number} "
                        f"(pagina {part.first} tot en met {last})",
                    )
                )
                continue
            quotes.append(quote)
    if len(failed) == len(parts):
        return _merged(readings, (), (), "; ".join(failed), ())
    rejections += [
        FigureRejection("", "", None, reason[:FIGURE_REASON_MAX_LENGTH]) for reason in failed
    ]
    return _merged(readings, tuple(proposals), tuple(rejections), None, tuple(quotes))


def _merged(
    readings: Sequence[FigureReading],
    proposals: tuple[FigureProposal, ...],
    rejections: tuple[FigureRejection, ...],
    reason: str | None,
    quotes: tuple[FigureQuote, ...],
) -> FigureReading:
    """De samengevoegde uitkomst met CLI-versie, model en uitvoersoorten van de beurten."""
    return FigureReading(
        next((r.cli_version for r in readings if r.cli_version is not None), None),
        next((r.model for r in readings if r.model is not None), None),
        proposals,
        tuple(dict.fromkeys(item for r in readings for item in r.items)),
        reason,
        rejections=rejections,
        quotes=quotes,
    )
