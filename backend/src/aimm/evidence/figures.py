"""Cijfers uit documenten (documentcijfers): de vaste controle van een voorgestelde waarde.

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
_MINUS = ("-", "\u2212", "\u2013")  # koppelteken-min, wiskundige min en en-dash
_APOSTROPHES = "'\u2019"
_SHAPE = re.compile(r"[0-9](?:[0-9,. " + _APOSTROPHES + r"]*[0-9])?")
_GROUP = 3  # cijfers na een duizendtalscheiding
# Celgrens in een ruwe regel: twee of meer witruimtes, of ` | ` uit `html_passages`.
_CELL_BOUNDARY = re.compile(r"\s+\|\s+|\s{2,}")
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
    bound = _line_with(page, label, shown)
    if bound is None:
        return f"regellabel en getal {shown!r} staan niet samen op één regel van die pagina"
    line, number = bound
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


def _line_with(page: str, label: str, shown: str) -> tuple[str, ShownNumber] | None:
    """Bind aan een hele cel na het label, vóór normalisatie van de ruwe layoutregel.

    Twee of meer witruimtes (ook tabs) en de scheiding ` | ` van `html_passages` scheiden
    cellen; één witruimteteken kan een duizendtalscheiding zijn. Alleen een volledig geldig
    getal levert een waarde. De getaltekst moet mét teken of haakjes gelijk zijn aan de cel
    (`(56)` past niet op `56`); het teken van de waarde komt uit die cel.
    """
    words = r"(?:\s+\|\s+|\s+)".join(re.escape(word) for word in label.split(" "))
    head = re.compile(r"(?<!\w)" + words + _FOOTNOTE + r"(?![^\W\d_])")
    wanted = _signed(shown)
    for raw in page.splitlines():
        label_at = head.search(raw)
        if label_at is None:
            continue
        for cell in _CELL_BOUNDARY.split(raw[label_at.end() :]):
            number = shown_number(cell)
            if number is not None and _signed(cell) == wanted:
                return normalize(raw), number
    return None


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


# Rechtsvormen aan het eind van een ondernemingsnaam; de naamcontrole (rapporten-zoeken) laat
# ze weg, omdat een rapport de naam vaak zonder of met een andere schrijfwijze noemt.
LEGAL_FORMS = (
    "N.V.",
    "NV",
    "B.V.",
    "BV",
    "SE",
    "AG",
    "plc",
    "S.A.",
    "SA",
    "ASA",
    "AB",
    "Oyj",
    "S.p.A.",
    "SpA",
    "A/S",
    "GmbH",
    "Inc.",
    "Ltd",
)
_LEGAL_FORM = re.compile(
    r"[\s,]+(?:" + "|".join(re.escape(form) for form in LEGAL_FORMS) + r")\.?$", re.IGNORECASE
)


def company_core(name: str) -> str:
    """De naam van de onderneming zonder rechtsvorm aan het eind, met genormaliseerde
    witruimte; blijft er niets over, dan de hele naam."""
    full = normalize(name)
    core = _LEGAL_FORM.sub("", full).strip()
    return core or full


def names_company(first_page: str, company_name: str) -> bool:
    """Staat de naam van de onderneming (zonder rechtsvorm aan het eind) in de tekst van de
    eerste pagina of passage, hoofdletterongevoelig en met genormaliseerde witruimte?"""
    core = company_core(company_name).casefold()
    return bool(core) and core in normalize(first_page).casefold()
