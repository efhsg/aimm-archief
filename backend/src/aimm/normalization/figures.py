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

import calendar as months
import itertools
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal

from aimm.evidence.contracts import (
    FIGURE_REASON_MAX_LENGTH,
    FIGURE_SCALES,
    FIGURE_TEXT_MAX_CHARS,
    Concept,
    FigureCell,
    FigureProposal,
    FigureQuote,
    FigureReading,
    FigureRejection,
    FigureRequest,
)

# Schaalwoorden per schaal; als los woord, zonder onderscheid tussen hoofd- en kleine letters.
SCALE_WORDS: dict[int, tuple[str, ...]] = {
    1_000: ("thousand", "thousands", "duizend", "Tsd.", "TEUR", "k€", "€k", "€000", "milliers"),
    1_000_000: (
        "million",
        "millions",
        "miljoen",
        "mln",
        "m€",
        "€m",
        "£m",
        "$m",
        "Mio.",
        "MEUR",
        "mEUR",
        "MSEK",
        "MDKK",
        "MNOK",
        "MCHF",
    ),
    1_000_000_000: (
        "billion",
        "billions",
        "miljard",
        "mrd",
        "Mrd.",
        "bn",
        "€bn",
        "£bn",
        "$bn",
        "milliards",
    ),
}
# Valutasymbolen; naast de ISO-code zelf.
CURRENCY_SYMBOLS: dict[str, tuple[str, ...]] = {
    "EUR": ("€",),
    "GBP": ("£",),
    "USD": ("$",),
    "SEK": ("kr",),
    "DKK": ("kr",),
    "NOK": ("kr",),
    "PLN": ("zł",),
    "CHF": ("Fr.",),
}
# Valutanamen als los woord, hoofdletterongevoelig ("d'euros" telt als "euros").
CURRENCY_NAMES: dict[str, tuple[str, ...]] = {
    "EUR": ("euro", "euros"),
    "GBP": ("pound", "pounds", "sterling"),
    "USD": ("dollar", "dollars"),
    "CHF": ("franc", "francs", "Franken"),
    "DKK": ("krone", "kroner"),
    "NOK": ("krone", "kroner"),
    "SEK": ("krona", "kronor"),
}
# Wie de leescode wijzigt (`figures.py`, `adapters/figure_prompt.py`, de figure-lezers in
# `adapters/codex.py` en `adapters/claude.py`, `figure_request`, `record_figure_run` en
# `_figure_values` in `evidence/api.py`, en hun hulpfuncties), verhoogt dit getal.
FIGURE_READ_VERSION = 4
_ISO = re.compile(r"[A-Z]{3}")
_MINUS = ("-", "\u2212", "\u2013")  # koppelteken-min, wiskundige min en en-dash
_APOSTROPHES = "'\u2019"
_SHAPE = re.compile(r"[0-9](?:[0-9,. " + _APOSTROPHES + r"]*[0-9])?")
_GROUP = 3  # cijfers na een duizendtalscheiding
# Celgrens in een ruwe regel: twee of meer witruimtes, of ` | ` uit `html_passages`.
_CELL_BOUNDARY = re.compile(r"\s+\|\s+|\s{2,}")
# Celgrens in een HTML-tabelrij (`_table`): ook een of meer ` |` (een lege HTML-cel scheidt
# ook), gevolgd door witruimte of het regeleinde.
_HTML_CELL_BOUNDARY = re.compile(r"(?:\s+\|)+(?:\s+|$)|\s{2,}")
_FOOTNOTE = r"(?:[0-9¹²³⁴⁵⁶⁷⁸⁹⁰]{1,2}(?![0-9]))?"


def normalize(text: str) -> str:
    """Witruimte genormaliseerd: elke reeks (ook vaste of smalle spaties) wordt één spatie."""
    return " ".join(text.split())


@dataclass(frozen=True, slots=True)
class ShownNumber:
    """Het getal uit de getoonde tekst, zonder schaal; `decimals` is het aantal getoonde
    decimalen en `negative` of een min-teken of haakjes het negatief maakten."""

    magnitude: Decimal
    decimals: int
    negative: bool


def shown_number(raw: str) -> ShownNumber | None:  # noqa: PLR0911 — de notatieregels staan bij elkaar
    """Lees de getoonde tekst volgens de getalnotatie; None bij elke andere vorm."""
    text = normalize(raw)
    negative = False
    if text.startswith("(") and text.endswith(")"):
        text, negative = text[1:-1].removeprefix(" "), True
    if text[:1] in _MINUS:
        if negative:
            return None
        text, negative = text[1:].removeprefix(" "), True
    if not _SHAPE.fullmatch(text):
        return None
    if any(
        c in " " + _APOSTROPHES and not _three_digits_follow(text, i) for i, c in enumerate(text)
    ):
        return None
    marks = [(i, c) for i, c in enumerate(text) if c in ",."]
    decimal_at: int | None = None
    if {c for _, c in marks} == {",", "."}:
        decimal_at, mark = marks[-1]
        if any(c == mark or not _three_digits_follow(text, i) for i, c in marks[:-1]):
            return None
    elif marks:
        decimals = [i for i, _ in marks if not _three_digits_follow(text, i)]
        if len(decimals) > 1 or (decimals and decimals[0] != marks[-1][0]):
            return None
        decimal_at = decimals[0] if decimals else None
    whole = text if decimal_at is None else text[:decimal_at]
    fraction = "" if decimal_at is None else text[decimal_at + 1 :]
    if not fraction.isdigit() and fraction:
        return None
    digits = "".join(c for c in whole if c.isdigit())
    magnitude = Decimal(f"{digits}.{fraction}" if fraction else digits)
    return ShownNumber(magnitude, len(fraction), negative)


def _three_digits_follow(text: str, index: int) -> bool:
    """Wordt het teken op `index` door precies drie cijfers gevolgd (daarna geen cijfer)?"""
    group = text[index + 1 : index + 4]
    rest = text[index + 4 : index + 5]
    return len(group) == _GROUP and group.isdigit() and not rest.isdigit()


@dataclass(frozen=True, slots=True)
class CheckedFigure:
    """Een voorstel dat de paginacontrole doorstond: de waarde met schaal en teken, de
    tekstregel waarop regellabel en getal staan, de afrondingsafstand: een halve eenheid
    van het laatste getoonde cijfer maal de schaal, en hoeveel cellen na het label op die
    regel deze getoonde tekst hebben."""

    value: Decimal
    line: str
    rounding: Decimal
    cells: int = 1


def check_figure(  # noqa: PLR0911 — elke controle heeft haar eigen reden
    proposal: FigureProposal, page: str, concept: Concept, context: str | None = None
) -> CheckedFigure | str:
    """Toets één voorstel tegen de tekst van zijn pagina; anders de korte reden.

    Regellabel en getoonde tekst staan samen op één tekstregel (een voetnootcijfer direct
    achter het label telt niet mee); elk woord van de kolomkop staat op de pagina; bij een
    schaal boven 1 een schaalwoord van die schaal; bij een bedrag de ISO-code of een symbool
    van de valuta. Bij een niet-negatief begrip telt de absolute waarde. Met `context` (de
    tabel van een HTML-tabelrij, `_table`) gelden kolomkop, schaalwoord en valuta daartegen
    en scheidt ook een lege HTML-cel cellen (`_HTML_CELL_BOUNDARY`).
    """
    if proposal.scale not in FIGURE_SCALES:
        return f"schaal {proposal.scale} is niet 1, duizend, miljoen of miljard"
    number = shown_number(proposal.shown)
    if number is None:
        return f"getoonde tekst {proposal.shown!r} volgt de getalnotatie niet"
    label, shown = normalize(proposal.label), normalize(proposal.shown)
    if not label:
        return "geen regellabel"
    boundary = _CELL_BOUNDARY if context is None else _HTML_CELL_BOUNDARY
    bound = _line_with(page, label, shown, boundary)
    if bound is None:
        return f"regellabel en getal {shown!r} staan niet samen op één regel van die pagina"
    line, number, cells = bound
    flat = normalize(page if context is None else context)
    column = normalize(proposal.column).split()
    if not column or any(word not in flat for word in column):
        return f"kolomkop {proposal.column!r} staat niet op die pagina"
    if proposal.scale > 1 and not any(
        _word(word, flat, ignore_case=True) for word in SCALE_WORDS[proposal.scale]
    ):
        return f"geen schaalwoord voor schaal {proposal.scale} op die pagina"
    if concept.unit == "bedrag" and not _currency_on_page(proposal.currency or "", flat):
        return f"valuta {proposal.currency!r} staat niet op die pagina"
    value = signed_value(number, proposal.scale, concept)
    rounding = Decimal(5).scaleb(-number.decimals - 1) * proposal.scale
    return CheckedFigure(value, line, rounding, cells)


def check_quote(quote: str, passage: str) -> str | None:
    """Staat het citaat letterlijk in zijn pagina of passage, met witruimte genormaliseerd
    (`normalize`)? None als het past, anders de korte reden."""
    text = normalize(quote)
    if not text:
        return "leeg citaat"
    if text not in normalize(passage):
        return "het citaat staat niet letterlijk in die pagina of passage"
    return None


def signed_value(number: ShownNumber, scale: int, concept: Concept) -> Decimal:
    """Het getoonde getal maal de schaal, met de tekenregel: bij een niet-negatief begrip telt
    de absolute waarde, anders maken een min-teken of haakjes het negatief."""
    value = number.magnitude * scale
    return -value if number.negative and concept.sign != "niet-negatief" else value


def check_cells(
    proposal: FigureProposal, pages: Sequence[str], concept: Concept, *, html: bool = False
) -> list[tuple[FigureCell, CheckedFigure]] | str:
    """Toets elke cel van een voorstel met `check_figure` op haar eigen pagina (`pages[0]` is
    positie 1); anders de reden, bij een som met de pagina van de cel. Elke getoonde cel telt
    hooguit één keer: een getoonde tekst telt op een gebonden tekstregel hooguit zo vaak als
    hij daar als cel na het label staat, welke kolomkop het model ook noemt. Bij een
    HTML-document (`html`) is een passage met ` | ` een tabelrij: daar gelden kolomkop,
    schaalwoord en valuta tegen de tabel (`_table`) en scheidt een lege cel cellen. Andere
    passages en documenten houden de controle per pagina."""
    cells = proposal.cells
    checked: list[tuple[FigureCell, CheckedFigure]] = []
    seen: Counter[tuple[int, str, str]] = Counter()
    for cell in cells:
        where = "" if len(cells) == 1 else f"cel p. {cell.position}: "
        if not 1 <= cell.position <= len(pages):
            return f"{where}positie {cell.position} bestaat niet in het document"
        one = replace(
            proposal,
            position=cell.position,
            label=cell.label,
            column=cell.column,
            shown=cell.shown,
            scale=cell.scale,
            added=(),
        )
        index = cell.position - 1
        context = (
            _table(pages, index, _row(pages[index], one.label, one.shown))
            if html and " | " in pages[index]
            else None
        )
        found = check_figure(one, pages[index], concept, context)
        if isinstance(found, str):
            return where + found
        key = (cell.position, found.line, _signed(cell.shown))
        seen[key] += 1
        if seen[key] > found.cells:
            return f"{where}de cel staat twee keer in de som"
        checked.append((cell, found))
    return checked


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


def _line_with(
    page: str, label: str, shown: str, boundary: re.Pattern[str]
) -> tuple[str, ShownNumber, int] | None:
    """Bind aan een hele cel na het label, vóór normalisatie van de ruwe layoutregel.

    `boundary` scheidt de cellen: `_CELL_BOUNDARY` (twee of meer witruimtes, ook tabs, en de
    scheiding ` | ` van `html_passages`) of in een HTML-tabelrij `_HTML_CELL_BOUNDARY`; één
    witruimteteken kan een duizendtalscheiding zijn. Alleen een volledig geldig getal levert
    een waarde. De getaltekst moet mét teken of haakjes gelijk zijn aan de cel (`(56)` past
    niet op `56`); het teken van de waarde komt uit die cel. Geeft ook het aantal cellen na
    het label met die getaltekst.
    """
    words = r"(?:\s+\|\s+|\s+)".join(re.escape(word) for word in label.split(" "))
    head = re.compile(r"(?<!\w)" + words + _FOOTNOTE + r"(?![^\W\d_])")
    wanted = _signed(shown)
    for raw in page.splitlines():
        label_at = head.search(raw)
        if label_at is None:
            continue
        tail = raw[label_at.end() :]
        matches = [
            number
            for cell in boundary.split(tail)
            if (number := shown_number(cell)) is not None and _signed(cell) == wanted
        ] or _single_spaced(tail, wanted)
        if matches:
            return normalize(raw), matches[0], len(matches)
    return None


# Een lege cel in een tekstregel: een streep in plaats van een getal.
_EMPTY_CELL = frozenset({"\u2014", "\u2013", "-"})
_GROUP_HEAD = re.compile("\\(?[-\u2212\u2013]?\\d{1,3}")
_GROUP_TAIL = re.compile(r"\d{3}(?:[.,]\d+)?\)?")


def _single_spaced(tail: str, wanted: str) -> list[ShownNumber]:
    """Cellen die de extractie met één spatie scheidt (een HTML-passage zonder tabel): de
    reeks getallen direct na het label, tot het eerste woord, telt als cellen. Kan één spatie
    ook een duizendtalscheiding zijn (`1 234`), dan bindt de regel niet."""
    if " " in wanted:
        return []
    run: list[str] = []
    for token in tail.split():
        if shown_number(token) is None and token not in _EMPTY_CELL:
            break
        run.append(token)
    if any(
        _GROUP_HEAD.fullmatch(left) and _GROUP_TAIL.fullmatch(right)
        for left, right in itertools.pairwise(run)
    ):
        return []
    return [
        number
        for token in run
        if (number := shown_number(token)) is not None and _signed(token) == wanted
    ]


def _row(page: str, label: str, shown: str) -> int:
    """De regel van de tabelpassage waaraan label en getal binden, zoals `_line_with`; anders
    de laatste regel."""
    lines = page.splitlines()
    label, shown = normalize(label), normalize(shown)
    return next(
        (
            number
            for number, line in enumerate(lines)
            if label and _line_with(line, label, shown, _HTML_CELL_BOUNDARY) is not None
        ),
        len(lines) - 1,
    )


def _table(passages: Sequence[str], index: int, row: int) -> str:
    """De tabel van een HTML-rij (regel `row` van de tabelpassage op `index`): de regels met
    ` | ` direct erboven, ook uit eerdere passages, elk van onder naar boven gelezen, tot en
    met de eerste regel zonder ` | `, zoals een eencellige rij, een bijschrift
    (`EUR thousands`) of het blok direct boven de tabel. Zo is de context dezelfde als toen
    elke tabelrij een eigen passage was (documentketen 3)."""
    lines = passages[index].splitlines()[: row + 1]
    context = lines[-1:]
    pending = lines[:-1]
    position = index
    while True:
        while pending:
            line = pending.pop()
            context.append(line)
            if " | " not in line:
                return "\n".join(reversed(context))
        if position == 0:
            return "\n".join(reversed(context))
        position -= 1
        pending = passages[position].splitlines()


def _signed(text: str) -> str:
    """De getaltekst met teken voor de vergelijking: witruimte genormaliseerd (ook vaste en
    smalle spaties), elk min-teken als `-` en zonder spatie na het min-teken of binnen de
    haakjes. `U+2212 56` en `-56` worden `-56`; `( 56)` wordt `(56)`."""
    text = normalize(text)
    if text.startswith("(") and text.endswith(")"):
        return "(" + text[1:-1].strip() + ")"
    if text[:1] in _MINUS:
        return "-" + text[1:].lstrip()
    return text


def _word(word: str, text: str, *, ignore_case: bool = False) -> bool:
    """Staat `word` als los woord in `text`: niet direct na of voor een letter of cijfer."""
    flags = re.IGNORECASE if ignore_case else 0
    return re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", text, flags) is not None


def _currency_on_page(currency: str, text: str) -> bool:
    """De ISO-code (ook met een schaalvoorvoegsel zoals in `TEUR` of `MCHF`), een symbool of
    de naam van die valuta staat op de pagina."""
    if not _ISO.fullmatch(currency):
        return False
    if re.search(r"(?<![A-Za-z])[TMmk]?" + currency + r"(?![A-Za-z])", text):
        return True
    return any(
        symbol in text if symbol in "€£$" else _word(symbol, text)
        for symbol in CURRENCY_SYMBOLS.get(currency, ())
    ) or any(_word(name, text, ignore_case=True) for name in CURRENCY_NAMES.get(currency, ()))


# Maandnamen in kolomkoppen, Engels en Nederlands, op hun eerste drie letters.
_MONTHS = {
    name: number
    for number, names in enumerate(
        (
            ("jan",),
            ("feb",),
            ("mar", "mrt", "maa"),
            ("apr",),
            ("may", "mei"),
            ("jun",),
            ("jul",),
            ("aug",),
            ("sep",),
            ("oct", "okt"),
            ("nov",),
            ("dec",),
        ),
        1,
    )
    for name in names
}
_DAY_MONTH_YEAR = re.compile(r"\b(\d{1,2})\.?\s+([A-Za-z]{3,})\.?,?\s+(\d{4})\b")
_MONTH_DAY_YEAR = re.compile(r"\b([A-Za-z]{3,})\.?\s+(\d{1,2}),?\s+(\d{4})\b")
_ISO_DAY = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
# Een numerieke datum (`30/09/2026`, `30-09-2026`, `30.09.2026`); dag of maand volgt uit het
# getal boven 12, anders is ze dubbelzinnig.
_NUMERIC_DAY = re.compile(r"(?<![\d./-])(\d{1,2})([./-])(\d{1,2})\2(\d{4})\b")
_MONTH_YEAR = re.compile(r"\b([A-Za-z]{3,})\.?\s+(\d{4})\b")


def column_dates(column: str) -> tuple[date, ...]:
    """De balansdatums die een kolomkop noemt: dag, maand en jaar (`Sep 27, 2026`,
    `27 september 2026`, `2026-09-27`, `30/09/2026`), of maand en jaar als het einde van die
    maand. Een numerieke datum met dag en maand allebei 12 of lager is dubbelzinnig en telt
    niet. Leeg als de kop geen datum noemt, zoals `Q3 2026`."""
    found: list[date] = []

    def add(year: str, month: int | None, day: int | None) -> None:
        if month is None:
            return
        last = months.monthrange(int(year), month)[1]
        if day is None or 1 <= day <= last:
            found.append(date(int(year), month, last if day is None else day))

    def month(name: str) -> int | None:
        return _MONTHS.get(name[:3].lower())

    for d, m, y in _DAY_MONTH_YEAR.findall(column):
        add(y, month(m), int(d))
    for m, d, y in _MONTH_DAY_YEAR.findall(column):
        add(y, month(m), int(d))
    for y, m, d in _ISO_DAY.findall(column):
        add(y, int(m) if 1 <= int(m) <= 12 else None, int(d))
    for first, _, second, y in _NUMERIC_DAY.findall(column):
        a, b = int(first), int(second)
        if a > 12 >= b:
            add(y, b, a)
        elif b > 12 >= a:
            add(y, a, b)
    if not found:
        for m, y in _MONTH_YEAR.findall(column):
            add(y, month(m), None)
    return tuple(found)
