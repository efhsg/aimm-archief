"""Gedeelde controle van een getoonde cel, onafhankelijk van een catalogus."""

import calendar as months
import itertools
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal, InvalidOperation

from aimm.evidence.contracts import (
    FIGURE_SCALES,
    Concept,
    FigureCell,
    FigureProposal,
    InputDefinition,
    InvalidObservationError,
    MarketProof,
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
    proposal: FigureProposal,
    page: str,
    concept: Concept | InputDefinition,
    context: str | None = None,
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
    if isinstance(concept, InputDefinition):
        # Een aanvulling moet één schaal bewijzen. Ook schaal 1 is een keuze.
        scales = {
            scale
            for scale, words in SCALE_WORDS.items()
            if any(_word(word, flat, ignore_case=True) for word in words)
        }
        if (scales or {1}) != {proposal.scale}:
            return f"schaal {proposal.scale} past niet eenduidig bij de snapshotpassage"
        if not in_column(page, line, proposal):
            return "de cel hoort niet eenduidig bij de gevraagde kolom"
    elif proposal.scale > 1 and not any(
        _word(word, flat, ignore_case=True) for word in SCALE_WORDS[proposal.scale]
    ):
        return f"geen schaalwoord voor schaal {proposal.scale} op die pagina"
    if concept.unit == "bedrag" and not _currency_on_page(proposal.currency or "", flat):
        return f"valuta {proposal.currency!r} staat niet op die pagina"
    value = signed_value(number, proposal.scale, concept)
    rounding = Decimal(5).scaleb(-number.decimals - 1) * proposal.scale
    return CheckedFigure(value, line, rounding, cells)


def signed_value(number: ShownNumber, scale: int, concept: Concept | InputDefinition) -> Decimal:
    """Het getoonde getal maal de schaal, met de tekenregel: bij een niet-negatief begrip telt
    de absolute waarde, anders maken een min-teken of haakjes het negatief."""
    value = number.magnitude * scale
    return -value if number.negative and concept.sign != "niet-negatief" else value


def _label_pattern(label: str) -> re.Pattern[str]:
    words = r"(?:\s+\|\s+|\s+)".join(re.escape(word) for word in label.split(" "))
    return re.compile(r"(?<!\w)" + words + _FOOTNOTE + r"(?![^\W\d_])")


_YEAR = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")


def in_column(page: str, line: str, proposal: FigureProposal) -> bool:
    """Bind de cel op volgorde aan de periodekop in de oorspronkelijke tabel.
    Een losse kop mag ook onder een enkele rij staan. Bij onvoldoende kolomgrenzen
    of meerdere mogelijke rijen is de aangewezen cel niet bewezen."""
    lines = page.splitlines()
    rows = [i for i, raw in enumerate(lines) if normalize(raw) == line]
    if len(rows) != 1:
        return False
    row = rows[0]
    label = _label_pattern(normalize(proposal.label)).search(lines[row])
    if not label:
        return False
    tail = lines[row][label.end() :].strip().removeprefix("|").strip()
    cells = _CELL_BOUNDARY.split(tail)
    if len(cells) == 1 and shown_number(tail.removesuffix("%")) is None:
        cells = tail.split()
    if any(c not in _EMPTY_CELL and shown_number(c.removesuffix("%")) is None for c in cells):
        return False
    index = _column_index(lines, row, normalize(proposal.column), len(cells))
    return index is not None and _signed(cells[index]) == _signed(proposal.shown)


def _column_index(lines: list[str], row: int, column: str, count: int) -> int | None:
    headers = [raw for raw in lines[:row] if _YEAR.search(raw)]
    if not headers:
        headers = [raw for raw in lines[row + 1 :] if _YEAR.search(raw)]
        if len(headers) != 1:
            return None
    header = normalize(headers[-1])
    if len(_YEAR.findall(header)) != count or len(_YEAR.findall(column)) != 1:
        return None
    # Een jaarkop 2025 is geen deel van de afzonderlijke datumkop 2025-12-28.
    positions = list(re.finditer(r"(?<![\w./-])" + re.escape(column) + r"(?![\w./-])", header))
    if len(positions) != 1:
        return None
    return len(_YEAR.findall(header[: positions[0].start()]))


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
    head = _label_pattern(label)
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


def market_source_value(proof: MarketProof) -> Decimal:
    """Reken uitsluitend de opgegeven eenheidsomzetting na, zonder afronding."""
    shown = proof.source_number.strip()
    if not re.fullmatch(r"[+-]?\d+(?:[.,]\d+)?\s*%?", shown):
        raise InvalidObservationError("Brongetal is geen enkel decimaal getal")
    value = Decimal(shown.removesuffix("%").strip().replace(",", "."))
    if "%" in shown and proof.conversion not in {
        "procent_naar_fractie",
        "continu_procent_naar_fractie",
    }:
        raise InvalidObservationError("Bronpercentage vraagt omzetting naar fractie")
    if proof.conversion in {"procent_naar_fractie", "continu_procent_naar_fractie"}:
        value /= 100
    elif proof.conversion == "basispunten_naar_fractie":
        value /= 10000
    elif proof.conversion != "geen":
        raise InvalidObservationError("Onbekende omzetting van het brongetal")
    if proof.conversion == "continu_procent_naar_fractie":
        try:
            value = value.exp() - 1
        except InvalidOperation:
            raise InvalidObservationError("Ongeldige continue rente") from None
    return value


def supports_market_number(text: str, proof: MarketProof) -> bool:
    """Het brongetal staat als los getal in de passage; rij, kolom of schijf noemt de reden."""
    shown = proof.source_number.strip()
    number = re.compile(r"(?<![\w.,])" + re.escape(shown) + r"(?![\w]|[.,]\d)")
    return number.search(" ".join(text.split())) is not None
