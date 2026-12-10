"""HTML uitlezen (document-url): passages, titel en publicatiedatum, zonder netwerk.

Pure functies over de bewaarde bytes en de bewaarde charset; ze kennen geen aandeel,
document of database, en geven bij herextractie dezelfde uitkomst. Elke HTML-bron
(upload of URL) loopt hierlangs.

Passages (documentketen 3): elk blokelement is een tekstblok; opeenvolgende blokken worden
samengevoegd tot passages van hooguit `PASSAGE_MAX_CHARS` tekens, één blok per regel. Een
langer blok blijft één passage. Het blok direct boven een tabel blijft een eigen passage,
zodat de tabelcontext van cijfers lezen (`figures._table`) alleen dat blok is. Elke tabel is
één passage met één rij per regel, ook een rij met één cel, de cellen gescheiden door ` | `;
blokelementen binnen een cel beginnen geen nieuwe regel. Een lege cel houdt haar plaats,
zodat een waarde onder haar eigen kolom blijft; inline-elementen (`strong`, `span`) voegen
nergens witruimte toe. `script`, `style`, `noscript`, `template`, `svg`, `iframe` en de
verborgen XBRL-kop `ix:header` tellen niet mee, net als `title` (metadata, geen
paginatekst). Witruimte binnen een regel wordt samengevoegd, entiteiten gedecodeerd en lege
regels weggelaten.
"""

import codecs
import re
from dataclasses import dataclass
from datetime import date, datetime
from email.message import Message
from html.parser import HTMLParser

HTML_EXTRACTOR = "aimm-html"
# Verhoog bij een inhoudelijke wijziging van `html_passages`.
HTML_EXTRACTOR_VERSION = "2"
# Samengevoegde tekstblokken; een tabel of een enkel langer blok blijft één passage.
PASSAGE_MAX_CHARS = 3_000
TITLE_MAX_LENGTH = 500
_CHARSET_MAX_LENGTH = 40

_SKIPPED = frozenset(
    {"script", "style", "noscript", "template", "svg", "iframe", "title", "ix:header"}
)
_BLOCKS = frozenset(
    {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "pre"}
    | {"section", "article", "br"}
)
_CELLS = frozenset({"td", "th"})
_TABLE_PARTS = _CELLS | {"tr", "table"}
_CHARSET_TOKEN = re.compile(r"[a-z0-9._:-]{1,40}")
# Een numerieke entiteit; meer dan acht cijfers (zonder voorloopnullen) ligt boven U+10FFFF.
_NUMERIC_CHARREF = re.compile(r"&#(?:([xX])0*([0-9a-fA-F]+)|0*([0-9]+))")
_CHARREF_MAX_DIGITS = 8
_META_SCAN_BYTES = 4096
_PROBE = bytes(range(256))
# Een losse surrogaat (UTF-7 `+2AA-`) is geen geldig teken voor opslag of JSON.
_SURROGATE = re.compile("[\ud800-\udfff]")


def charset_label(raw: str | None) -> str | None:
    """Een tekstencoding die Python kent, als klein label; anders None. Een codec die
    geen tekstencoding is (`base64_codec`) of geen vervanging kent (`idna`), telt niet."""
    if raw is None:
        return None
    label = raw.strip().strip("\"'").lower()
    if not _CHARSET_TOKEN.fullmatch(label):
        return None
    try:
        codecs.lookup(label)
        _PROBE.decode(label, errors="replace")
    except LookupError, UnicodeError, ValueError:
        return None
    return label


def charset_parameter(content_type: str) -> str | None:
    """De parameter `charset` uit een Content-Type, als Python die kent. Alleen een
    parameter met precies die naam telt, dus niet `x-charset`, en een `;` binnen een
    aangehaalde waarde scheidt geen parameters; zoals de web-adapter de header leest."""
    header = Message()
    header["Content-Type"] = content_type
    value = header.get_param("charset")
    return charset_label(value) if isinstance(value, str) else None


class _MetaCharset(HTMLParser):
    """De charset uit de eerste `meta`-tag die een bekende encoding declareert: `charset`,
    of `content` bij `http-equiv="Content-Type"`. Een `meta` binnen een overgeslagen element
    (`template`, `svg`, `noscript`) telt niet; `HTMLParser` slaat commentaar en de inhoud
    van `script` en `style` zelf al over."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.charset: str | None = None
        self._skip_tag: str | None = None
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._skip_tag is not None:
            self._skip_depth += tag == self._skip_tag
            return
        if tag in _SKIPPED:
            self._skip_tag, self._skip_depth = tag, 1
            return
        if tag != "meta" or self.charset is not None:
            return
        values = dict(attrs)
        if values.get("charset") is not None:
            self.charset = charset_label(values["charset"])
        elif (values.get("http-equiv") or "").strip().lower() == "content-type":
            self.charset = charset_parameter(values.get("content") or "")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        # Een leeg element (`<meta/>`, `<template/>`) opent niets.
        if tag not in _SKIPPED:
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if tag == self._skip_tag:
            self._skip_depth -= 1
            if self._skip_depth == 0:
                self._skip_tag = None


def _numeric_charref(match: re.Match[str]) -> str:
    """Zonder voorloopnullen; een te groot getal wordt U+FFFD, zoals HTML voorschrijft, in
    plaats van een `ValueError` uit Pythons limiet op lange getallen."""
    hex_mark, digits = match[1] or "", match[2] or match[3]
    if len(digits) > _CHARREF_MAX_DIGITS:
        return "&#xfffd" if hex_mark else "&#65533"
    return f"&#{hex_mark}{digits}"


def _feed(parser: HTMLParser, text: str) -> None:
    parser.feed(_NUMERIC_CHARREF.sub(_numeric_charref, text))
    parser.close()


def _decode(content: bytes, charset: str | None) -> str:
    """De bewaarde charset, anders die uit de `meta`-tag, anders UTF-8 met vervanging."""
    label = charset_label(charset)
    if label is None:
        # Latin-1 leest elke byte; de tags zelf zijn ASCII.
        meta = _MetaCharset()
        _feed(meta, content[:_META_SCAN_BYTES].decode("latin-1"))
        label = meta.charset
    try:
        text = content.decode(label or "utf-8", errors="replace")
    except UnicodeError:
        # Een tekstencoding die ook met vervanging op deze inhoud faalt: UTF-8.
        text = content.decode("utf-8", errors="replace")
    text = _SURROGATE.sub("\ufffd", text)
    return text.removeprefix("\ufeff").replace("\x00", "")


def _collapse(text: str) -> str:
    return " ".join(text.split())


class _Parser(HTMLParser):
    def __init__(self, *, collect_tables: bool = False) -> None:
        super().__init__(convert_charrefs=True)
        self.passages: list[str] = []
        self.published: list[str] = []
        self.title: str | None = None
        self._text: list[str] = []
        # Tekstblokken die nog een passage worden, en de regels van de open tabel (None
        # buiten een tabel); `_table_open` alleen na `<table>`, niet bij een losse rij.
        self._blocks: list[str] = []
        self._rows: list[str] | None = None
        self._table_open = False
        self._skip_tag: str | None = None
        self._skip_depth = 0
        self._title: list[str] | None = None
        # Tabelrij: de cellen tot nu toe, de open cel, en geneste tabellen binnen een cel.
        self._row: list[str] | None = None
        self._cell: list[str] | None = None
        self._nested = 0
        self._collect_tables = collect_tables
        self.tables: list[list[tuple[int, tuple[str, ...]]]] = []
        self._table: list[tuple[int, tuple[str, ...]]] | None = None

    def _break(self) -> None:
        """Sluit het tekstblok af: in een tabel een eigen regel, anders een blok."""
        block = _collapse("".join(self._text))
        self._text = []
        if not block:
            return
        (self._blocks if self._rows is None else self._rows).append(block)

    def _flush_blocks(self, *, before_table: bool) -> None:
        """Voeg de blokken samen tot passages; vóór een tabel blijft het laatste blok apart."""
        blocks, self._blocks = self._blocks, []
        last = blocks.pop() if before_table and blocks else None
        current = ""
        for block in blocks:
            if current and len(current) + 1 + len(block) > PASSAGE_MAX_CHARS:
                self.passages.append(current)
                current = ""
            current = f"{current}\n{block}" if current else block
        if current:
            self.passages.append(current)
        if last is not None:
            self.passages.append(last)

    def _start_table(self, *, element: bool) -> None:
        """Een nieuwe tabel: eerst de tekst erboven, dan de regels van deze tabel."""
        self._break()
        self._end_table()
        self._flush_blocks(before_table=True)
        self._rows = []
        self._table_open = element
        if element and self._collect_tables:
            self._table = []
            self.tables.append(self._table)

    def _end_table(self) -> None:
        if self._rows:
            self.passages.append("\n".join(self._rows))
        self._rows = None
        self._table_open = False
        self._table = None

    def _close_cell(self) -> None:
        if self._row is not None and self._cell is not None:
            self._row.append(_collapse("".join(self._cell)))
        self._cell = None

    def _close_row(self) -> None:
        self._close_cell()
        # Lege cellen houden hun plaats; een rij met alleen lege cellen vervalt.
        if self._row is not None and any(self._row) and self._rows is not None:
            self._rows.append(" | ".join(self._row).strip())
            if self._table is not None:
                # De tabel wordt de eerstvolgende passage.
                self._table.append((len(self.passages) + 1, tuple(self._row)))
        self._row = None

    def _skip(self, tag: str, *, start: bool) -> bool:
        """Binnen een overgeslagen element; True als deze tag daardoor niet meetelt."""
        if self._skip_tag is None:
            if start and tag in _SKIPPED:
                self._skip_tag, self._skip_depth = tag, 1
                if tag == "title" and self.title is None:
                    self._title = []
                return True
            return False
        if tag == self._skip_tag:
            self._skip_depth += 1 if start else -1
            if self._skip_depth == 0:
                if self._title is not None:
                    self.title = _collapse("".join(self._title))[:TITLE_MAX_LENGTH] or None
                    self._title = None
                self._skip_tag = None
        return True

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._skip(tag, start=True):
            return
        if tag == "meta":
            values = dict(attrs)
            if values.get("property") == "article:published_time" and values.get("content"):
                self.published.append(values["content"] or "")
            return
        self._structure(tag, start=True)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        # `<br/>` en `<meta/>` zijn leeg; een leeg overgeslagen element (`<svg/>`) ook.
        if self._skip_tag is None and tag not in _SKIPPED:
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if self._skip(tag, start=False):
            return
        self._structure(tag, start=False)

    def _structure(self, tag: str, *, start: bool) -> None:
        if self._cell is not None or self._nested:
            self._in_cell(tag, start=start)
            return
        if tag == "table":
            self._close_row()
            self._break()
            self._end_table()
            if start:
                self._start_table(element=True)
        elif tag == "tr":
            self._close_row()
            if start:
                self._open_row()
        elif tag in _CELLS and start:
            if self._row is None:
                self._open_row()
            self._cell = []
        elif tag in _BLOCKS:
            self._break()
            # Een losse rij buiten `<table>` eindigt bij het volgende blok.
            if not self._table_open and self._row is None:
                self._end_table()

    def _open_row(self) -> None:
        """Een rij; buiten `<table>` begint een losse rij haar eigen tabel."""
        if self._rows is None:
            self._start_table(element=False)
        else:
            self._break()
        self._row = []

    def _in_cell(self, tag: str, *, start: bool) -> None:
        """Binnen een cel: een geneste tabel en blokelementen zijn alleen een spatie;
        een inline-element voegt niets toe, zodat `1<strong>00</strong>` 100 blijft."""
        if tag == "table" and start:
            self._nested += 1
        elif tag == "table" and self._nested:
            self._nested -= 1
        elif self._nested == 0 and tag in _CELLS:
            self._close_cell()
            if start:
                self._cell = []
            return
        elif self._nested == 0 and tag in {"tr", "table"}:
            self._close_row()
            if tag == "tr" and start:
                self._row = []
            elif tag == "table":
                self._end_table()
            return
        if self._cell is not None and (tag in _BLOCKS or tag in _TABLE_PARTS):
            self._cell.append(" ")

    def handle_data(self, data: str) -> None:
        if self._skip_tag is not None:
            if self._title is not None:
                self._title.append(data)
            return
        if self._cell is not None:
            self._cell.append(data)
        elif self._row is None:
            self._text.append(data)

    def close(self) -> None:
        super().close()
        self._close_row()
        self._break()
        self._end_table()
        self._flush_blocks(before_table=False)


@dataclass(frozen=True, slots=True)
class HtmlDetails:
    """Titel en publicatiedatum van een HTML-pagina; None als onbekend."""

    title: str | None
    published_on: date | None


def _parse(content: bytes, charset: str | None, *, collect_tables: bool = False) -> _Parser:
    parser = _Parser(collect_tables=collect_tables)
    _feed(parser, _decode(content, charset))
    return parser


def html_passages(content: bytes, charset: str | None) -> tuple[str, ...]:
    """De passages van een HTML-document in volgorde; leeg als de pagina geen tekst heeft."""
    return tuple(_parse(content, charset).passages)


def html_table_rows(content: bytes, charset: str | None) -> list[list[tuple[int, tuple[str, ...]]]]:
    """Bewaar de tabelgrenzen en bestaande passagenummers voor een controle op datumkolom."""
    return _parse(content, charset, collect_tables=True).tables


def _published_on(raw: str) -> date | None:
    value = raw.strip()
    try:
        return datetime.fromisoformat(value).date()
    except ValueError:
        return None


def html_details(content: bytes, charset: str | None) -> HtmlDetails:
    """De `title`, en de publicatiedatum alleen uit precies één geldige
    `article:published_time`; een `<time>`-element of `Last-Modified` telt niet."""
    parser = _parse(content, charset)
    dates = [found for raw in parser.published if (found := _published_on(raw)) is not None]
    return HtmlDetails(parser.title, dates[0] if len(dates) == 1 else None)
