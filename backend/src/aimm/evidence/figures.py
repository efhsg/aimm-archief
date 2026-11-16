"""Cijfers uit documenten (documentcijfers): de vaste controle van een voorgestelde waarde.

Pure functies, zonder opslag, netwerk of klok. Een taalmodel noemt per waarde begrip,
periode, pagina, regellabel, kolomkop, de getoonde tekst van het getal, schaal en valuta;
deze module accepteert de waarde alleen als die gegevens op de genoemde pagina staan en de
getoonde tekst een toegestane getalnotatie heeft. Elke vergelijking gebeurt na normalisatie
van witruimte (ook een vaste of smalle spatie wordt één gewone spatie).

Getalnotatie: cijfers, één min-teken vooraan of haakjes eromheen, `,` en `.`, en als
duizendtalscheiding ook een spatie of apostrof (`'` of U+2019). Een spatie of apostrof is altijd
een duizendtalscheiding en wordt door precies drie cijfers gevolgd. Staan `,` en `.` er
beide in, dan is het laatste het decimaalteken; staat er één van beide in, gevolgd door
precies drie cijfers, dan is het een duizendtalscheiding, anders een decimaalteken. Elke
andere vorm wordt afgewezen.
"""

import re
from dataclasses import dataclass
from decimal import Decimal

from aimm.evidence.contracts import FIGURE_SCALES, Concept, FigureProposal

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
_ISO = re.compile(r"[A-Z]{3}")
_MINUS = ("-", "\u2212")  # koppelteken-min en het wiskundige minteken (U+2212)
_APOSTROPHES = "'\u2019"
_SHAPE = re.compile(r"[0-9](?:[0-9,. " + _APOSTROPHES + r"]*[0-9])?")
_GROUP = 3  # cijfers na een duizendtalscheiding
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
        text, negative = text[1:-1], True
    if text[:1] in _MINUS:
        if negative:
            return None
        text, negative = text[1:], True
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


def half_unit(shown: str, scale: int) -> Decimal | None:
    """De halve afrondingseenheid: de helft van het laatste getoonde cijfer maal de schaal.
    `994` in miljoenen geeft 500000, `0.65` in eenheden 0,005; None bij een ongeldige
    notatie."""
    number = shown_number(shown)
    if number is None:
        return None
    return Decimal("0.5").scaleb(-number.decimals) * scale


@dataclass(frozen=True, slots=True)
class CheckedFigure:
    """Een voorstel dat de paginacontrole doorstond: de waarde met schaal en teken, en de
    tekstregel waarop regellabel en getal staan."""

    value: Decimal
    line: str


def check_figure(  # noqa: PLR0911 — elke controle heeft haar eigen reden
    proposal: FigureProposal, page: str, concept: Concept
) -> CheckedFigure | str:
    """Toets één voorstel tegen de tekst van zijn pagina; anders de korte reden.

    Regellabel en getoonde tekst staan samen op één tekstregel (een voetnootcijfer direct
    achter het label telt niet mee); elk woord van de kolomkop staat op de pagina; bij een
    schaal boven 1 een schaalwoord van die schaal; bij een bedrag de ISO-code of een symbool
    van de valuta. Bij een niet-negatief begrip telt de absolute waarde.
    """
    if proposal.scale not in FIGURE_SCALES:
        return f"schaal {proposal.scale} is niet 1, duizend, miljoen of miljard"
    number = shown_number(proposal.shown)
    if number is None:
        return f"getoonde tekst {proposal.shown!r} volgt de getalnotatie niet"
    label, shown = normalize(proposal.label), normalize(proposal.shown)
    if not label:
        return "geen regellabel"
    line = _line_with(page, label, shown)
    if line is None:
        return f"regellabel en getal {shown!r} staan niet samen op één regel van die pagina"
    flat = normalize(page)
    column = normalize(proposal.column).split()
    if not column or any(word not in flat for word in column):
        return f"kolomkop {proposal.column!r} staat niet op die pagina"
    if proposal.scale > 1 and not any(
        _word(word, flat, ignore_case=True) for word in SCALE_WORDS[proposal.scale]
    ):
        return f"geen schaalwoord voor schaal {proposal.scale} op die pagina"
    if concept.unit == "bedrag" and not _currency_on_page(proposal.currency or "", flat):
        return f"valuta {proposal.currency!r} staat niet op die pagina"
    value = number.magnitude * proposal.scale
    if number.negative and concept.sign != "niet-negatief":
        value = -value
    return CheckedFigure(value, line)


def _line_with(page: str, label: str, shown: str) -> str | None:
    """De eerste genormaliseerde regel met het regellabel als los woord (met eventueel een
    voetnootcijfer erachter) en daarna de getoonde tekst als volledig getal.

    Volledig: geen cijfer, scheidingsteken of teken direct ervoor of erna, en ook niet over één
    spatie (de regel is eerst genormaliseerd): geen deel van een groter getal, zoals `234` in
    `1 234`, en geen min-teken of haakje ervoor of erna, zoals in `- 56`. Een onzekere
    binding wordt afgewezen; een regel die al met `,`, `.` of een apostrof groepeert, kent
    geen spatie als duizendtalscheiding (`_uncertain`).
    """
    words = r"(?: \| | )".join(re.escape(word) for word in label.split(" "))
    head = re.compile(r"(?<!\w)" + words + _FOOTNOTE + r"(?![^\W\d_])")
    number = re.compile(
        r"(?<![\w.,(\-\u2212"
        + _APOSTROPHES
        + "])"
        + re.escape(shown)
        + r"(?![\d)]|[.,"
        + _APOSTROPHES
        + r"]\d)"
    )
    for raw in page.splitlines():
        line = normalize(raw)
        label_at = head.search(line)
        if label_at is None:
            continue
        for found in number.finditer(line, label_at.end()):
            if not _uncertain(line, label_at.end(), found.start(), found.end(), shown):
                return line
    return None


_BEFORE = re.compile(r"([0-9][0-9,." + _APOSTROPHES + r"]*) $")
_AFTER = re.compile(r" ([0-9][0-9,." + _APOSTROPHES + r"]*)")
_SIGN_BEFORE = re.compile(r"[(\-\u2212] $")
_SIGN_AFTER = re.compile(r" \)")


def _uncertain(line: str, after_label: int, start: int, end: int, shown: str) -> bool:
    """Staat over één spatie ervoor of erna een min-teken, een haakje, of een getal dat met
    de getoonde tekst samen een geldig getal vormt? Dan kunnen teken of duizendtallen ontbreken.
    Alleen tekst na het regellabel (met zijn voetnootcijfer) telt.

    Groepeert de regel duizendtallen al met `,`, `.` of een apostrof, zoals `3,734`, dan is een
    spatie op die regel een kolomgrens en geen duizendtalscheiding: een tabelregel uit
    `pdftotext -layout` zoals `994   958   3,734` levert na normalisatie anders `994 958`.
    """
    if _SIGN_BEFORE.search(line, after_label, start) or _SIGN_AFTER.match(line, end):
        return True
    if _groups_otherwise(line[after_label:]):
        return False
    before = _BEFORE.search(line, after_label, start)
    after = _AFTER.match(line, end)
    return (before is not None and shown_number(f"{before.group(1)} {shown}") is not None) or (
        after is not None and shown_number(f"{shown} {after.group(1)}") is not None
    )


_TOKEN = re.compile(r"[0-9][0-9,." + _APOSTROPHES + r"]*[0-9]")


def _groups_otherwise(text: str) -> bool:
    """Bevat de tekst een getal (zonder spatie) met `,`, `.` of een apostrof als
    duizendtalscheiding volgens de getalnotatie, zoals `3,734` of `1.234,5`?"""
    for token in _TOKEN.findall(text):
        number = shown_number(token)
        marks = sum(c in ",." + _APOSTROPHES for c in token)
        if number is not None and marks > (1 if number.decimals else 0):
            return True
    return False


def _word(word: str, text: str, *, ignore_case: bool = False) -> bool:
    """Staat `word` als los woord in `text`: niet direct na of voor een letter of cijfer."""
    flags = re.IGNORECASE if ignore_case else 0
    return re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", text, flags) is not None


def _currency_on_page(currency: str, text: str) -> bool:
    """De ISO-code (ook met een schaalvoorvoegsel zoals in `TEUR` of `MCHF`) of een symbool
    van die valuta staat op de pagina."""
    if not _ISO.fullmatch(currency):
        return False
    if re.search(r"(?<![A-Za-z])[TMmk]?" + currency + r"(?![A-Za-z])", text):
        return True
    return any(
        symbol in text if symbol in "€£$" else _word(symbol, text)
        for symbol in CURRENCY_SYMBOLS.get(currency, ())
    )
