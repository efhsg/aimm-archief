"""Gedeelde tekenprimitieven, F/M/O-badges en asgeometrie; geen financiële gegevens.

Geport uit aandeel 3.57.2: report_canvas.py (Drawing, ticks), provenance.py (badges,
TaggedParagraph) en report_geometry.py (label_width, axis_ticks, label_positions,
label_position). Alle reportlab-imports staan hier, zodat één plek de ontbrekende
typestubs afvangt.
"""

# ruff: noqa: PLR0913, PLR0917, RUF001 — tekenprimitieven krijgen positie, maat en stijl als losse argumenten

import io
import logging
import math
import re
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor  # type: ignore[import-untyped]
from reportlab.lib.pagesizes import A4  # type: ignore[import-untyped]
from reportlab.lib.styles import ParagraphStyle  # type: ignore[import-untyped]
from reportlab.pdfbase import pdfmetrics  # type: ignore[import-untyped]
from reportlab.pdfbase.pdfmetrics import stringWidth  # type: ignore[import-untyped]
from reportlab.pdfbase.ttfonts import TTFont  # type: ignore[import-untyped]
from reportlab.pdfgen.canvas import Canvas  # type: ignore[import-untyped]
from reportlab.platypus import Paragraph  # type: ignore[import-untyped]

__all__ = [
    "A4",
    "GLYPHS",
    "SCENARIO_COLORS",
    "SCENARIO_TEXT",
    "Canvas",
    "Drawing",
    "HexColor",
    "Paragraph",
    "ParagraphStyle",
    "TTFont",
    "TaggedParagraph",
    "axis_ticks",
    "badge_width",
    "draw_badge",
    "fit_paragraph",
    "glyph_width",
    "label_position",
    "label_positions",
    "label_width",
    "meld_opmaak",
    "opmaakregels",
    "pdfmetrics",
    "scratch_canvas",
    "stringWidth",
    "ticks",
    "zonder_bronnummer",
]

GLYPHS = "−→←≈≥≤×½"
MIN_SIZE = 7.5

# --- opmaakregels (bugfix keten-zonder-weigering) --------------------------------------

_log = logging.getLogger("aimm.report")
_OPMAAK: ContextVar[tuple[Any, dict[str, None]] | None] = ContextVar("opmaak", default=None)


@contextmanager
def opmaakregels(canvas: Any) -> Iterator[dict[str, None]]:
    """Verzamel de opmaakregels van wat op `canvas` getekend wordt; kladcanvassen tellen niet."""
    regels: dict[str, None] = {}
    token = _OPMAAK.set((canvas, regels))
    try:
        yield regels
    finally:
        _OPMAAK.reset(token)


def meld_opmaak(canvas: Any, vak: str, tekst: str) -> None:
    """Een inkorting, weggelaten bronnummer of overlap op het echte canvas: één opmaakregel
    voor de verantwoording en een waarschuwing in het log. Opmaak weigert nooit."""
    staat = _OPMAAK.get()
    if staat is None or canvas is not staat[0]:
        return
    regel = f"Opmaak: p. {canvas.getPageNumber()}, {vak}: {' '.join(tekst.split())}"
    if regel not in staat[1]:
        staat[1][regel] = None
        _log.warning(regel)


def zonder_bronnummer(label: str) -> str:
    """Het label zonder bronnummers als [3]; de bron blijft in de verantwoording."""
    return re.sub(r"\s*\[\d+\]", "", label).strip()


# --- provenance.py ---------------------------------------------------------------------

_CODE = r"[FMO](?:/[FMO]){0,2}"
_MARKER = re.compile(r"(?<![\w/])(" + _CODE + r")\s*·\s*")
_STANDALONE = re.compile(r"^\s*(" + _CODE + r")\s*$")
_LEADING_SOURCE = re.compile(r"^\s*(" + _CODE + r")(?=\s*\[)\s*")
_TRAILING = re.compile(r"·\s*(" + _CODE + r")(?=\s*(?:\[|$))")
_STYLED_LABEL = re.compile(r"<(b|strong|i)>\s*(" + _CODE + r")\s*</\1>\s*·\s*")
_SPACE = "  "
_BACKGROUND = "#4A5866"


# Het enige scenariopalet voor alle rapportpagina's: vlak (staaf, stip, lijn) en tekst.
SCENARIO_COLORS = {
    "positief": "#17487f",
    "basis": "#6c9bd2",
    "tegenvaller": "#e3a66c",
    "negatief": "#5c2f0e",
}
SCENARIO_TEXT = dict(SCENARIO_COLORS, basis="#3a6fae", tegenvaller="#9a5a14")


def badge_width(label: str) -> float:
    return float(stringWidth(_SPACE + label + _SPACE, "DB", 8))


def _draw_background(canvas: Any, left: float, bottom: float, width: float, height: float) -> None:
    canvas.roundRect(left, bottom, width, height, min(3, height / 4), fill=1, stroke=0)


def draw_badge(canvas: Any, label: str, left: float, top: float) -> None:
    """Teken dezelfde afgeronde badge; top en maten zijn in PDF-punten."""
    width = badge_width(label)
    canvas.saveState()
    canvas.setFillColor(HexColor(_BACKGROUND))
    _draw_background(canvas, left, top - 12, width, 12)
    canvas.setFillColor(HexColor("#FFFFFF"))
    canvas.setFont("DB", 8)
    canvas.drawCentredString(left + width / 2, top - 9, label)
    canvas.restoreState()


def _icon(label: str) -> str:
    return (
        '<nobr><font name="DB" size="8" color="#FFFFFF" backColor="'
        + _BACKGROUND
        + '">'
        + _SPACE
        + label
        + _SPACE
        + "</font></nobr>&#160;"
    )


def badge_markup(text: str) -> str:
    """Vervang alleen expliciete classificaties, buiten HTML-tags/attributen."""
    text = _STYLED_LABEL.sub(lambda m: m[2] + " · ", text)
    parts = re.split(r"(<[^>]+>)", text)
    for i in range(0, len(parts), 2):
        segment = parts[i]
        # A repeated prefix is one classification, not two adjacent badges.
        segment = re.sub(
            r"(?<![\w/])(" + _CODE + r")\s*·\s*(?:\1\s*·\s*)+", lambda m: m[1] + " · ", segment
        )
        if _STANDALONE.fullmatch(segment):
            parts[i] = _icon(segment.strip())
            continue
        segment = _LEADING_SOURCE.sub(lambda m: _icon(m[1]), segment)
        segment = _TRAILING.sub(lambda m: _icon(m[1]), segment)
        parts[i] = _MARKER.sub(lambda m: _icon(m[1]), segment)
    return "".join(parts)


_ABBREVIATIONS = {
    "bijv",
    "bv",
    "o.a",
    "m.a.w",
    "d.w.z",
    "enz",
    "ca",
    "resp",
    "incl",
    "excl",
    "mr",
    "dr",
    "prof",
    "nr",
    "p",
    "t.o.v",
    "d.d",
    "m.b.t",
    "a.s",
    "jl",
    "zgn",
    "c.q",
    "e.d",
    "e.v",
    "t.a.v",
    "nl",
}


def _sentence_boundaries(text: str) -> list[int]:
    ends = []
    for match in re.finditer(r"[.!?](?:[’”\"])?(?=\s|$)", text):
        token = re.search(r"[\w.]+$", text[: match.start()])
        if (
            match[0].startswith(".")
            and match.end() < len(text)
            and token
            and (token[0].lower() in _ABBREVIATIONS or (len(token[0]) == 1 and token[0].isupper()))
        ):
            continue
        ends.append(match.end())
    return ends


def fit_paragraph(
    paragraph: Any, width: float, maxh: float, *, fallback: str | None = None
) -> tuple[Any, float]:
    """Behoud passende opmaak; kort alleen bij overloop op een zinsgrens af."""
    _, height = paragraph.wrap(width, 2000)
    if height <= maxh + 0.01:
        return paragraph, float(height)
    text = paragraph.getPlainText()
    # Een punt in een bedrag, afkorting of bronmarkering is geen zinsgrens.
    boundaries = _sentence_boundaries(text)
    if fallback is None and not boundaries and len(text) <= 80:
        # Korte as- en waardelabels zijn geen proza; behoud minstens hun hele woorden.
        boundaries = [m.end() for m in re.finditer(r"\S+(?=\s|$)", text)]
    low, high = 0, len(boundaries) - 1
    best = type(paragraph)(fallback if fallback is not None else "…", paragraph.style)
    _, best_height = best.wrap(width, 2000)
    if best_height > maxh + 0.01:
        best = type(paragraph)("", paragraph.style)
        best_height = 0.0
    while low <= high:
        mid = (low + high) // 2
        candidate = type(paragraph)(
            escape(text[: boundaries[mid]].rstrip() + " …"), paragraph.style
        )
        _, height = candidate.wrap(width, 2000)
        if height <= maxh + 0.01:
            best, best_height = candidate, float(height)
            low = mid + 1
        else:
            high = mid - 1
    return best, best_height


class TaggedParagraph(Paragraph):  # type: ignore[misc]
    def __init__(self, text: str, style: Any) -> None:
        super().__init__(badge_markup(text) if text else text, style)

    def draw(self) -> None:
        # Paragraph positions its own fragment background, so badge and glyphs
        # stay together when wrapping. Round only those backgrounds, locally.
        canvas = self.canv
        original = canvas.rect

        def rounded(
            left: float, bottom: float, width: float, height: float, stroke: int = 1, fill: int = 0
        ) -> Any:
            if fill and not stroke and canvas._fillColorObj == HexColor(_BACKGROUND):
                return _draw_background(canvas, left, bottom, width, height)
            return original(left, bottom, width, height, stroke=stroke, fill=fill)

        canvas.rect = rounded
        try:
            super().draw()
        finally:
            canvas.rect = original


# --- report_canvas.py ------------------------------------------------------------------


def scratch_canvas() -> Any:
    """Wegwerpcanvas voor de pasproef vóór het echte tekenen."""
    return Canvas(io.BytesIO(), pagesize=(595.28, 841.89))


def ticks(values: list[float]) -> tuple[float, float, list[float]]:
    low = min([0, *values])
    high = max([0, *values])
    span = max(high - low, 1e-6)
    low -= span * 0.1 if low < 0 else 0
    high += span * 0.1
    rough = (high - low) / 5
    power = 10 ** math.floor(math.log10(rough))
    step = next(n * power for n in (1, 2, 2.5, 5, 10) if n * power >= rough)
    lo = math.floor(low / step) * step
    hi = math.ceil(high / step) * step
    if (hi - lo) / step > 5:
        step *= 2
        lo = math.floor(low / step) * step
        hi = math.ceil(high / step) * step
    return lo, hi, [lo + i * step for i in range(round((hi - lo) / step) + 1)]


class Drawing:
    """A4 primitives measured from the top, shared by the page layouts."""

    def __init__(
        self,
        canvas: Any,
        *,
        font: str = "C",
        bold_font: str = "CB",
        prefix: str = "PDF",
        leading: float = 1.2,
        normalizer: Callable[[Any], str] = str,
        glyphs: str = "",
        size: float = 9,
        maxh: float = 26,
        radius: float = 7,
        stroke: float = 0.7,
        ink: str = "#1B2430",
        left_bound: float = 35,
        right_bound: float = 560,
    ) -> None:
        self.canvas = canvas
        self.font = font
        self.bold_font = bold_font
        self.prefix = prefix
        self.leading = leading
        self.normalizer = normalizer
        self.glyphs = glyphs
        self.size = size
        self.maxh = maxh
        self.radius = radius
        self.stroke = stroke
        self.ink = ink
        self.left_bound = left_bound
        self.right_bound = right_bound

    def text(
        self,
        content: Any,
        left: float,
        top: float,
        width: float,
        size: float | None = None,
        bold: bool = False,
        color: str | None = None,
        maxh: float | None = None,
        align: int = 0,
        markup: bool = False,
        measure: bool = False,
        min_size: float | None = None,
        preferred_height: float | None = None,
        fallback: str | None = None,
    ) -> float:
        size = self.size if size is None else size
        maxh = self.maxh if maxh is None else maxh
        fit_height = maxh if preferred_height is None else preferred_height
        if min(size, min_size or size) < MIN_SIZE:
            raise ValueError(self.prefix + ": lettergrootte onder 7,5 pt.")
        color = self.ink if color is None else color
        content = self.normalizer(content)
        content = content if markup else escape(content)
        if self.glyphs:
            content = re.sub(
                "[" + re.escape(self.glyphs) + "]",
                lambda m: '<font name="D">' + m[0] + "</font>",
                content,
            )
        attempts = [(size, content)]
        if min_size is not None:
            # ReportLab splitst een te breed woord op tekengrenzen. Gebruik dat
            # alleen als gewone woordafbreking zelfs op de kleinere maat overloopt.
            parts = re.split(r"(<[^>]+>)", content)
            parts[::2] = [part.replace(" ", "\u00a0") for part in parts[::2]]
            attempts.extend(((min_size, content), (min_size, "".join(parts))))
        elif size > MIN_SIZE:
            attempts.append((MIN_SIZE, content))  # regel 1: eerst krimpen, dan inkorten
        for font_size, wrapped_content in attempts:
            p = TaggedParagraph(
                wrapped_content,
                ParagraphStyle(
                    "report",
                    fontName=self.bold_font if bold else self.font,
                    fontSize=font_size,
                    leading=font_size * self.leading,
                    textColor=HexColor(color),
                    alignment=align,
                ),
            )
            _, height = p.wrap(width, 1000)
            if height <= fit_height + 0.01:
                break
        if not measure:
            maxh = min(maxh, 842 - top)
        fitted, height = fit_paragraph(p, width, maxh, fallback=fallback)
        if left < self.left_bound or left + width > self.right_bound:
            raise ValueError(self.prefix + ": tekst buiten pagina.")
        if not measure and fitted is not p:
            meld_opmaak(self.canvas, "ingekort", p.getPlainText())
        p = fitted
        if not measure and height > 0:
            p.drawOn(self.canvas, left, 842 - top - height)
        return float(height)

    def line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: str = "#D5DAE0",
        width: float = 0.6,
        dash: Sequence[float] | None = None,
    ) -> None:
        c = self.canvas
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(width)
        c.setDash(dash or [])
        c.line(x1, 842 - y1, x2, 842 - y2)
        c.setDash([])

    def box(
        self,
        left: float,
        top: float,
        width: float,
        height: float,
        color: str = "#FFFFFF",
        radius: float | None = None,
        border: str | None = None,
        stroke: float | None = None,
    ) -> None:
        c = self.canvas
        radius = self.radius if radius is None else radius
        c.setFillColor(HexColor(color))
        c.setStrokeColor(HexColor(border or color))
        c.setLineWidth(self.stroke if stroke is None else stroke)
        c.roundRect(left, 842 - top - height, width, height, radius, fill=1, stroke=bool(border))

    def dot(
        self,
        x: float,
        y: float,
        r: float = 3,
        color: str = "#1F5FA8",
        open: bool = False,
        *,
        stroke: bool = False,
    ) -> None:
        c = self.canvas
        c.setFillColor(HexColor("#FFFFFF" if open else color))
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(1.4)
        c.circle(x, 842 - y, r, fill=1, stroke=stroke)


# --- report_geometry.py ----------------------------------------------------------------


def glyph_width(value: str, font: str, size: float, glyphs: str) -> float:
    """Breedte zoals getekend: tekens uit `glyphs` staan in DejaVu (D), de rest in `font`.

    Afwijking van 3.57.2: de skill mat met alleen `font`. Met Liberation Sans zijn de
    vervangen tekens smaller dan in DejaVu, waardoor reportlab 4.5 het label afbrak.
    """
    return float(sum(stringWidth(char, "D" if char in glyphs else font, size) for char in value))


def label_width(value: str, size: float = 9) -> float:
    return float(
        sum(stringWidth(char, "D" if char in GLYPHS else "CB", size) for char in value) + 4
    )


def axis_ticks(values: list[float]) -> tuple[float, float, list[float]]:
    low, high = min(values), max(values)
    span = max(high - low, max(abs(low), 1.0) * 0.1)
    rough = span * 1.1 / 4
    power = 10 ** math.floor(math.log10(rough))
    step = next(v * power for v in (1, 2, 2.5, 4, 5, 10) if v * power >= rough)
    lo = math.floor((low - span * 0.05) / step) * step
    hi = math.ceil((high + span * 0.05) / step) * step
    if low >= 0:
        lo = max(0.0, lo)
    return lo, hi, [lo + i * step for i in range(round((hi - lo) / step) + 1)]


def label_positions(
    markers: list[dict[str, Any]],
    left: float,
    right: float,
    axis_y: float,
    size: float = 9,
    canvas: Any = None,
) -> list[dict[str, Any]]:
    """Pack actual label boxes in two lanes with a four-point gap. Past een label nergens,
    dan staat het volledig op zijn eigen plaats, met overlap en een opmaakregel."""
    occupied: dict[int, list[tuple[float, float]]] = {-1: [], 1: []}
    out = []
    for marker in markers:
        width = label_width(marker["label"], size)
        preferred = marker.get("lane", 1)
        options = []
        for lane in (preferred, -preferred):
            desired = max(left, min(marker["x"] - width / 2, right - width))
            candidates = (
                [desired, left, right - width]
                + [end + 4 for start, end in occupied[lane]]
                + [start - width - 4 for start, end in occupied[lane]]
            )
            candidates = [
                v
                for v in candidates
                if left <= v <= right - width
                and all(
                    v + width + 3.99 <= start or v >= end + 3.99 for start, end in occupied[lane]
                )
            ]
            if candidates:
                options.append(
                    (
                        lane != preferred,
                        min((abs(v - desired), i, v) for i, v in enumerate(candidates))[2],
                        lane,
                        desired,
                    )
                )
        if not options:
            meld_opmaak(canvas, "schaalmarkerlabel met overlap", marker["label"])
            desired = max(left, min(marker["x"] - width / 2, right - width))
            options.append((False, desired, preferred, desired))
        _, x, lane, _ = min(options, key=lambda v: (v[0], abs(v[1] - v[3])))
        occupied[lane].append((x, x + width))
        out.append(
            dict(
                marker,
                left=x,
                top=axis_y - 25 if lane == -1 else axis_y + 13,
                width=width,
                lane=lane,
            )
        )
    return out


def label_position(
    value: float,
    width: float,
    left: float,
    right: float,
    forbidden: list[float],
    occupied: list[tuple[float, float]] | tuple[()] = (),
    prefer_left: bool = False,
    *,
    canvas: Any = None,
    label: str = "",
) -> float:
    """Place a complete endpoint label in a corridor clear of every marker; anders volledig op
    de voorkeursplaats, met overlap en een opmaakregel."""
    preferred = [value - width - 4, value + 4] if prefer_left else [value + 4, value - width - 4]
    fallback = (
        [left, right - width]
        + [x + 3 for x in forbidden]
        + [x - width - 3 for x in forbidden]
        + [b + 3 for a, b in occupied]
        + [a - width - 3 for a, b in occupied]
    )
    candidates = preferred + sorted(fallback, key=lambda x: abs(x + width / 2 - value))
    for x in candidates:
        if x < left or x + width > right:
            continue
        if any(x - 2 < f < x + width + 2 for f in forbidden):
            continue
        if any(x < b + 3 and x + width > a - 3 for a, b in occupied):
            continue
        return x
    meld_opmaak(canvas, "eindlabel met overlap", label)
    return max(left, min(preferred[0], right - width))
