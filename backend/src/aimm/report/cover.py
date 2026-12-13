"""Pagina 1, voorpagina: 900 × 1273 pagina-eenheden, uniform geschaald naar A4.

Volgt `.ai/features/rapport-voorpagina/design.md` (elementen #1–#21): advies en afstand tot
de modelgrenzen, prijs tegenover waarde en historie, bedrijfskwaliteit, scenario's en de
omslagmultiples. Alleen geometrie en tekst: elke waarde, status en lacune komt uit de
voorbereide schema-8-invoer. Tekst die niet in haar vak past krimpt tot 11,5 eenheden (7,6 pt)
en wordt daarna ingekort; een getallabel dat niet vrij past, staat volledig met overlap.
"""

# ruff: noqa: PLR0913, PLR0915, PLR0917, RUF001, RUF002, RUF003 — letterlijke designgeometrie met Nederlandse typografie

import itertools
import math
import re
from collections.abc import Sequence
from typing import Any
from xml.sax.saxutils import escape

from aimm.report.canvas import (
    A4,
    SCENARIO_COLORS,
    SCENARIO_TEXT,
    HexColor,
    Paragraph,
    ParagraphStyle,
    fit_paragraph,
    meld_opmaak,
    pdfmetrics,
    zonder_bronnummer,
)
from aimm.report.fonts import register_fonts
from aimm.report.text import citation_text, plain_text
from aimm.report.text import compact_percentage as pct
from aimm.report.text import cover_number as number

type Data = dict[str, Any]

MIN_SIZE = 11.5
# Een bedrag, percentage of multiple (regel 2): nooit ingekort.
_GETAL = re.compile(r"[€$£¥]\s?[−+-]?\d[\d.,]*|[−+-]?\d[\d.,]*\s?[×%]")
MIN_GAP = 4.0  # kleinste leesbare tussenruimte tussen labels op één regel (#9, #13)
TEXT = "#1a3540"
TEXT2 = "#4d6c79"
BRAND = "#1a4a55"
BRAND_LIGHT = "#b5e2ee"
BORDER = "#d0dce0"
TRACK = "#e6eef0"
BUY_TEXT, BUY_FILL = "#3b755f", "#e8f0ec"
SELL_TEXT, SELL_FILL = "#a5443f", "#f5e8e7"
HISTORY = "#748e98"
HISTORY_BAND = "#d0dce0"
BUYBACK = "#4ab8d5"
REPORTED = "#b8c7cd"
WHITE = "#ffffff"
_REMOVED = {
    "reverse_cashflow",
    "chart",
    "chart_reason",
    "chart_note",
    "estimate",
    "benchmark_ref",
    "purchase_style",
    "position_plan",
}


def validate_template(cover: object) -> None:
    """cover_widgets.validate_template."""
    if not isinstance(cover, dict):
        raise ValueError("Voorpagina vereist cover.")
    removed = _REMOVED & set(cover)
    if removed:
        raise ValueError(
            "Vervallen voorpagina-invoer: "
            + ", ".join(sorted(removed))
            + ". Gebruik de huidige blokken en modeltokens."
        )
    definition = cover.get("cashflow_definition")
    if not isinstance(definition, str) or not definition.strip() or len(definition) > 180:
        raise ValueError(
            "Voorpagina vereist cover.cashflow_definition: korte definitie van de gebruikte "
            "ontvangsten/kasmaatstaf, maximaal 180 tekens."
        )


def get_currency_symbol(code: str) -> str:
    return {"EUR": "€", "USD": "$", "GBP": "£", "JPY": "¥"}.get(code, code + " ")


def _font(bold: bool | str) -> str:
    return "IS" if bold == "semi" else "IB" if bold else "I"


def width(text: str, size: float, bold: bool | str = False) -> float:
    """Tekstbreedte met één eenheid speling, zodat een vak van deze breedte niet afbreekt."""
    return float(pdfmetrics.stringWidth(text, _font(bold), size)) + 1


def ink(text: str, size: float, bold: bool | str = False) -> float:
    """Werkelijke tekstbreedte, zonder speling; voor plaatsing naast merktekens."""
    return float(pdfmetrics.stringWidth(text, _font(bold), size))


def overflow(what: str) -> ValueError:
    return ValueError("Voorpagina: tekst te lang voor vast handoff-vak: " + what)


class Pen:
    """Tekenen in pagina-eenheden met (x, y) linksboven; y loopt naar beneden."""

    def __init__(self, c: Any = None) -> None:
        register_fonts()
        self.canvas = c

    def text(
        self,
        text: Any,
        x: float,
        y: float,
        w: float,
        size: float = 12,
        bold: bool | str = False,
        color: str = TEXT,
        maxh: float = 30,
        align: int = 0,
        markup: bool = False,
        measure: bool = False,
    ) -> float:
        if size < MIN_SIZE:
            raise ValueError("Voorpagina: tekst kleiner dan 11,5 eenheden: " + str(text)[:100])
        limit = maxh if measure else min(maxh, 1273 - y)
        full = str(text)

        def para(content: str, s: float) -> Any:
            return Paragraph(
                content if markup else escape(content),
                ParagraphStyle(
                    "cover",
                    fontName=_font(bold),
                    fontSize=s,
                    leading=s * 1.2,
                    textColor=HexColor(color),
                    alignment=align,
                ),
            )

        def fits(q: Any) -> bool:
            return bool(q.wrap(w, 2000)[1] <= limit + 0.01)

        for s in (size, MIN_SIZE):  # regel 1: eerst krimpen tot de minimale maat, dan inkorten
            p = para(full, s)
            if fits(p):
                break
        vak, kaal = None, full
        if fits(p) or markup or not _GETAL.search(full):
            fitted, h = fit_paragraph(p, w, limit)
            vak = None if fitted is p else "ingekort"
        else:
            # Regel 2: een bedrag, percentage of multiple blijft heel. Eerst vervalt het
            # bronnummer; dan wordt alleen tekst na het laatste getal ingekort; anders staat de
            # tekst volledig, met overlap.
            kaal = zonder_bronnummer(full)
            einde = max(m.end() for m in _GETAL.finditer(kaal))
            fitted = para(kaal, MIN_SIZE)
            vak = "met overlap"
            if fits(fitted):
                vak = "bronnummer weggelaten"
            elif fits(kort := para(kaal[:einde].rstrip() + " …", MIN_SIZE)):
                fitted, vak = kort, "ingekort"
            h = float(fitted.wrap(w, 2000)[1])
        if x < 39.5 or x + w > 860.5:
            raise ValueError("Voorpagina: tekst buiten pagina: " + full[:60])
        if not measure and vak is not None:
            if kaal is not full and vak != "bronnummer weggelaten" and re.search(r"\[\d+\]", full):
                meld_opmaak(self.canvas, "bronnummer weggelaten", p.getPlainText())
            meld_opmaak(self.canvas, vak, p.getPlainText())
        p = fitted
        if not measure and h > 0:
            p.drawOn(self.canvas, x, 1273 - y - h)
        return float(h)

    def box(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        color: str = WHITE,
        radius: float = 0,
        border: str | None = None,
    ) -> None:
        c = self.canvas
        c.setFillColor(HexColor(color))
        c.setStrokeColor(HexColor(border or color))
        c.setLineWidth(1)
        c.roundRect(x, 1273 - y - h, w, h, min(radius, w / 2, h / 2), stroke=bool(border), fill=1)

    def stack(
        self, x: float, y: float, w: float, h: float, parts: list[tuple[float, str]], radius: float
    ) -> None:
        """Aaneengesloten vlakken binnen één afgeronde rechthoek."""
        c = self.canvas
        c.saveState()
        path = c.beginPath()
        path.roundRect(x, 1273 - y - h, w, h, radius)
        c.clipPath(path, stroke=0, fill=0)
        current = x
        for part, color in parts:
            self.box(current, y, part, h, color)
            current += part
        c.restoreState()

    def line(
        self,
        x: float,
        y: float,
        xx: float,
        yy: float,
        color: str = BORDER,
        lw: float = 1,
        dash: Sequence[float] | None = None,
    ) -> None:
        c = self.canvas
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(lw)
        c.setDash(dash or [])
        c.line(x, 1273 - y, xx, 1273 - yy)
        c.setDash([])

    def dot(self, x: float, y: float, r: float, color: str) -> None:
        c = self.canvas
        c.setFillColor(HexColor(color))
        c.circle(x, 1273 - y, r, stroke=0, fill=1)

    def arrow(self, x: float, y: float, direction: int, color: str) -> None:
        """Pijlpunt 6 × 8 met de basis op x, wijzend naar links (−1) of rechts (1)."""
        c = self.canvas
        c.setFillColor(HexColor(color))
        path = c.beginPath()
        path.moveTo(x, 1273 - y + 4)
        path.lineTo(x + 6 * direction, 1273 - y)
        path.lineTo(x, 1273 - y - 4)
        path.close()
        c.drawPath(path, stroke=0, fill=1)

    def diamond(self, x: float, y: float, size: float, color: str) -> None:
        c = self.canvas
        c.setFillColor(HexColor(color))
        half = size / 2
        path = c.beginPath()
        path.moveTo(x, 1273 - y + half)
        path.lineTo(x + half, 1273 - y)
        path.lineTo(x, 1273 - y - half)
        path.lineTo(x - half, 1273 - y)
        path.close()
        c.drawPath(path, stroke=0, fill=1)


def chip(p: Pen, label: str, x: float, y: float) -> None:
    """F/M/O-chip: cirkel 20 met de letter in 11,5 vet."""
    p.dot(x + 10, y + 10, 10, TRACK)
    p.text(label, x, y + 3, 20, MIN_SIZE, True, TEXT, maxh=16, align=1)


def heading(p: Pen, text: str, x: float, y: float, w: float, label: str, size: float = 15) -> None:
    """Een kaarttitel met de F/M/O-chip er direct achter."""
    p.text(text, x, y, w - 28, size, True, maxh=size * 1.2 + 1)
    chip(p, label, x + min(width(text, size, True), w - 28) + 8, y - 1)


def spread(
    items: list[tuple[float, float]], left: float, right: float, what: str, gap: float = 6
) -> list[float]:
    """Linkerranden voor labels op één regel in volgorde, zo dicht mogelijk bij de gewenste
    plaats, zonder overlap en binnen [left, right]."""
    out: list[float] = []
    for desired, _ in items:
        out.append(max(desired, left, out[-1] + items[len(out) - 1][1] + gap if out else left))
    for i in range(len(out) - 1, -1, -1):
        limit = right - items[i][1] if i == len(out) - 1 else out[i + 1] - gap - items[i][1]
        out[i] = min(out[i], limit)
    if out and out[0] < left - 0.01:
        raise overflow(what)
    return out


def placed(
    p: Pen,
    items: list[tuple[float, float]],
    left: float,
    right: float,
    what: str,
    labels: list[str],
) -> list[float]:
    """`spread`; passen de labels niet, dan staan ze volledig op hun gewenste plaats binnen
    [left, right], met overlap en een opmaakregel."""
    try:
        return spread(items, left, right, what)
    except ValueError:
        meld_opmaak(p.canvas, what + " met overlap", " · ".join(labels))
        return [max(left, min(x, right - w)) for x, w in items]


def card(p: Pen, x: float, y: float, w: float, h: float) -> None:
    p.box(x, y, w, h, WHITE, 10, BORDER)


def track(p: Pen, x: float, y: float, w: float) -> None:
    p.box(x, y, w, 10, TRACK, 5)


def tick(p: Pen, x: float, track_y: float, color: str) -> None:
    p.box(x - 1.5, track_y - 4, 3, 18, color)


def short(value: float) -> str:
    """Een groot bedrag kort (mrd, mln, k) voor een smal vak; alleen weergave."""
    for scale, label in ((1e9, "mrd"), (1e6, "mln"), (1e3, "k")):
        if abs(value) >= scale:
            return number(value / scale, 1) + label
    return number(value, 2)


def multiple(value: float) -> str:
    return number(value, 1).replace("-", "−") + "×"


def draw(c: Any, data: Data, source_page: int) -> str:
    """Teken pagina 1; geeft de getekende F/M/O-legendaregel terug."""
    d = data["cover"]
    c.saveState()
    c.scale(A4[0] / 900, A4[1] / 1273)
    p = Pen(c)
    _header(d, data, p)
    _advice(d, p)
    _return_tile(d, p)
    _quality_tile(d, p)
    scale = _axis(d)
    _price_tile(d, p, scale)
    _ladder(d, p, scale)
    price_height = _price_card(d, p)
    quality_height = _quality_card(d, p)
    c.saveState()
    c.translate(0, 300 - price_height)
    _scenario_card(d, p)
    c.restoreState()
    c.saveState()
    c.translate(0, 300 - quality_height)
    switch_height = _switch_card(d, p)
    c.restoreState()
    c.saveState()
    c.translate(0, min(300 - price_height, 560 - quality_height - switch_height))
    _judgments(d, p)
    c.restoreState()
    p.line(40, 1233, 860, 1233, BORDER)
    legend = str(d["legend"])
    p.text(legend, 40, 1241, 780, MIN_SIZE, color=TEXT2, maxh=16)
    p.text("1", 830, 1241, 30, MIN_SIZE, color=TEXT2, maxh=16, align=2)
    c.restoreState()
    return legend


# ------------------------------------------------------------------------ kop (#1–#5)


def _header(d: Data, data: Data, p: Pen) -> None:
    name, ticker = str(data["company"]), str(data["ticker"])
    title = escape(name) + f'<font color="{TEXT2}"> · {escape(ticker)}</font>'
    full = name + " · " + ticker
    size = next(
        (s for s in (26, 22, 18, 15, 13, MIN_SIZE) if width(full, s, True) <= 640), MIN_SIZE
    )
    # 5 eenheden onder het midden van het vak: de letters blijven binnen de bovenmarge van 25 pt.
    p.text(title, 40, 31 + (32 - size * 1.2) / 2, 640, size, True, maxh=32, markup=True)
    price = str(d["price_label"])
    psize = next((s for s in (26, 22, 18, 15) if width(price, s, True) <= 180), 15)
    p.text(price, 680, 31 + (32 - psize * 1.2) / 2, 180, psize, True, maxh=32, align=2)
    p.text(d["meta_left"], 40, 64, 520, 12, color=TEXT2, maxh=16)
    p.text(d["meta_right"], 560, 64, 300, 12, color=TEXT2, maxh=16, align=2)
    p.line(40, 93.5, 860, 93.5, BRAND, 3)


# ------------------------------------------------------------------------ tegels (#6–#9)

_BOUNDARY = {
    "sell": ("op de grens met Verkopen", SELL_FILL, SELL_TEXT),
    "buy": ("op de grens met Kopen", BUY_FILL, BUY_TEXT),
    "both": ("Op beide modelgrenzen", TRACK, TEXT),
}


def _advice(d: Data, p: Pen) -> None:
    a = d["advice"]
    p.box(40, 112, 220, 124, BRAND, 10)
    p.text(a["label"], 56, 126, 188, MIN_SIZE, True, BRAND_LIGHT, maxh=16)
    boundary = _BOUNDARY.get(a.get("boundary") or "")
    if a.get("status") is not None:
        p.text(a["text"], 56, 146, 188, 18, True, WHITE, maxh=23)
        p.text(
            a["status"],
            56,
            170,
            188,
            MIN_SIZE,
            color=BRAND_LIGHT,
            maxh=(190 if boundary else 230) - 170,
        )
    else:
        text = str(a["text"])
        sizes = (30,) if " " not in text else (22, 20, 18)
        size = next((s for s in sizes if width(text, s, True) <= 188), sizes[-1])
        p.text(text, 56, 146, 188, size, True, WHITE, maxh=37)
    if boundary:
        label, fill, color = boundary
        w = width(label, MIN_SIZE, True) + 20
        p.box(56, 194, w, 22, fill, 11)
        p.text(label, 56, 198, w, MIN_SIZE, True, color, maxh=16, align=1)
    duiding = []
    if d.get("quality_detail"):
        duiding.append("Kwaliteit (O): " + plain_text(d["quality_detail"]))
    if d.get("interpretation"):
        duiding.append(d["interpretation"])
    if duiding:
        p.text(" · ".join(duiding), 40, 253, 820, MIN_SIZE, maxh=42)


def _return_tile(d: Data, p: Pen) -> None:
    r = d["return"]
    x, w = 272.0, 188.0
    card(p, x, 112, w, 124)
    p.text("Rendement", x + 16, 126, w - 52, 12, "semi", TEXT2, maxh=16)
    chip(p, "M", x + w - 36, 124)
    if r["value"] is None:
        p.text(r["status"], x + 16, 146, w - 32, MIN_SIZE, color=TEXT2, maxh=84)
        return
    p.text(r["label"], x + 16, 146, w - 32, 26, True, maxh=32)
    p.text("p.j.", x + 20 + width(r["label"], 26, True), 158, 40, 12, color=TEXT2, maxh=16)
    left, span = x + 16, w - 32
    top = max(0.12, r["q"] + 0.02)

    def xx(v: float) -> float:
        return float(left + span * min(max(v, 0.0), top) / top)

    track(p, left, 192, span)
    if r["value"] > 0:
        p.box(left, 192, xx(r["value"]) - left, 10, BRAND, 5)
    ticks = []
    if r["hold"] is not None and r["hold"] != r["q"]:
        ticks.append((r["hold"], r["hold_label"], SELL_TEXT))
    ticks.append((r["q"], r["q_label"], BUY_TEXT))
    lefts = placed(
        p,
        [(xx(v) - width(t, MIN_SIZE) / 2, width(t, MIN_SIZE)) for v, t, _ in ticks],
        left,
        left + span,
        "rendementslabels",
        [t for _, t, _ in ticks],
    )
    for (v, label, color), lx in zip(ticks, lefts, strict=True):
        tick(p, xx(v), 192, color)
        p.text(label, lx, 210, width(label, MIN_SIZE), MIN_SIZE, color=color, maxh=16)


def _quality_tile(d: Data, p: Pen) -> None:
    x, w = 472.0, 188.0
    card(p, x, 112, w, 124)
    p.text("Kwaliteit", x + 16, 126, w - 52, 12, "semi", TEXT2, maxh=16)
    chip(p, "O", x + w - 36, 124)
    kop = str(d["quality"])
    if reden := d.get("quality_reason"):
        p.text(kop, x + 16, 148, w - 32, 16, True, maxh=22)
        reden += "."
        if p.text(reden, x + 16, 0, w - 32, MIN_SIZE, maxh=2000, measure=True) > 56.01:
            # Een te lange reden past niet in dit vaste vak; de meegroeiende kaarten Kans en
            # Risico (_judgments) tonen haar volledig. De stand blijft hier staan.
            reden = reden.partition(": ")[0] + "; de reden staat bij Kans en Risico."
        p.text(reden, x + 16, 176, w - 32, MIN_SIZE, color=TEXT2, maxh=56)
    else:
        p.text(kop, x + 16, 148, w - 32, 18, True, maxh=66)


def _axis(d: Data) -> tuple[float, float]:
    """#11: van een hele euro onder min(laag, K(q), P0) × 0,98 tot een hele euro boven
    max(hoog, houdprijs, P0) × 1,02; V0 verlengt de as niet. Bij gelijke normen is K(q) de
    houdprijs."""
    z, r = d["zones"], d.get("price_range")
    low = [d["price"], *(x for x in (z["buy"], r and r["low"]) if x is not None)]
    high = [d["price"], *(x for x in (z["sell"], z["buy"], r and r["high"]) if x is not None)]
    lo, hi = math.floor(min(low) * 0.98), math.ceil(max(high) * 1.02)
    return float(lo), float(hi if hi > lo else lo + 1)


def _price_tile(d: Data, p: Pen, scale: tuple[float, float]) -> None:
    t = d["price_tile"]
    x, w = 672.0, 188.0
    card(p, x, 112, w, 138)
    chip(p, "M", x + w - 36, 124)
    p.text(t["title"], x + 16, 119, w - 60, 16, True, maxh=40)
    if t["v0"] is None:
        p.text(t["status"], x + 16, 159, w - 32, MIN_SIZE, color=TEXT2, maxh=28)
    else:
        lo, hi = scale
        left, span = x + 16, w - 32
        v0 = t["v0"]
        out = -1 if v0 < lo else 1 if v0 > hi else 0  # V0 buiten de koersas van #11
        # Buiten de as staat V0 op de rand van het spoor; de as wijkt daar 14 in, zodat de
        # stippen (12) elkaar niet raken. P0 houdt zijn plaats op de as.
        a0, a1 = left + 14 * (out < 0), left + span - 14 * (out > 0)

        def xx(v: float) -> float:
            return a0 + (a1 - a0) * (v - lo) / (hi - lo)

        track(p, left, 159, span)
        color = SELL_TEXT if d["price"] > v0 else BUY_TEXT
        sym = str(d["currency_symbol"])
        v0x = left if out < 0 else left + span if out > 0 else xx(v0)
        # Eerst volle bedragen, daarna compacte aslabels. Past ook dat niet, dan staan de
        # compacte labels volledig, met overlap en een opmaakregel.
        attempts = [(c, g) for c in (False, True) for g in (6.0, MIN_GAP)]
        for compact, gap in attempts:
            points = sorted(
                [
                    (v0x, "V0 " + sym + short(v0) if compact and not out else t["v0_label"], BRAND),
                    (
                        xx(d["price"]),
                        "P0 " + sym + short(d["price"]) if compact else t["p0_label"],
                        color,
                    ),
                ]
            )
            items = [(px - width(lab, MIN_SIZE) / 2, width(lab, MIN_SIZE)) for px, lab, _ in points]
            try:
                lefts = spread(items, x + 8, x + w - 8, "prijs", gap)
                break
            except ValueError:
                if (compact, gap) == attempts[-1]:
                    labels = [lab for _, lab, _ in points]
                    lefts = placed(p, items, x + 8, x + w - 8, "prijslabels", labels)
        widths = [width(label, MIN_SIZE) for _, label, _ in points]
        for px, _, c in points:
            p.dot(px, 164, 6, c)
        if out:  # pijl naar buiten, tussen de stip en de kaartrand
            p.arrow(v0x + out * 8, 164, out, BRAND)
        for (_, label, c), lx, label_width in zip(points, lefts, widths, strict=True):
            p.text(label, lx, 173, label_width, MIN_SIZE, color=c, maxh=16)
    _notes(p, [t["switch"]], x + 16, 188, w - 32, 15, "omslag-kₑ")
    if eindmultiple := t.get("end_multiple"):
        _notes(p, [eindmultiple], x + 16, 203, w - 32, 42, "eindmultiple")


# ------------------------------------------------------------------------ koersladder (#10–#15)


def _ladder(d: Data, p: Pen, scale: tuple[float, float]) -> None:
    heading(p, "Waar staat de koers?", 40, 296, 300, "M")
    lo, hi = scale

    def xx(v: float) -> float:
        return 40 + 820 * (min(max(v, lo), hi) - lo) / (hi - lo)

    z = d["zones"]
    buy, sell = z["buy"], z["sell"]
    x = xx(d["price"])  # koersstreep (#14), 4 breed
    now = "nu " + d["price_label"]
    nw = width(now, 12.5, True)
    nx = max(40, min(x - nw / 2, 860 - nw))
    if buy is not None and (z["equal"] or sell is not None):
        a = xx(buy)
        b = a if z["equal"] else xx(sell)
        parts = [(a - 40, BUY_FILL, BUY_TEXT, "KOPEN")]
        if b > a:
            parts.append((b - a, TRACK, TEXT, "HOUDEN"))
        parts.append((860 - b, SELL_FILL, SELL_TEXT, "VERKOPEN"))
        p.stack(40, 338, 820, 34, [(w, fill) for w, fill, _, _ in parts], 6)
        left = 40.0
        outside: list[tuple[str, str, float, float]] = []  # label, kleur, vlak van–tot
        for w, _, color, label in parts:  # in het eigen vlak, zo centraal als de streep toelaat
            if w <= 0:  # grens op de asrand: geen zichtbaar vlak
                continue
            lw = ink(label, MIN_SIZE, True)
            lx = _free_left(left + (w - lw) / 2, lw, [(x, 4)], left, left + w)
            if lx is None:
                outside.append((label, color, left, left + w))
            else:
                p.text(label, lx, 348, lw, MIN_SIZE, True, color, maxh=16)  # maxh: één regel
            left += w
        _zone_and_boundary_labels(p, z, a, b, outside, (nx, nw))
    else:
        p.box(40, 338, 820, 34, TRACK, 6)
        p.text(z["note"], 56, 340, 788, MIN_SIZE, maxh=30)
    p.box(x - 2, 334, 4, 44, TEXT)
    p.text(now, nx, 380, nw, 12.5, True, maxh=17)
    r = d.get("price_range")
    if r is None:
        reden = d.get("price_range_reason") or "de lokale koersreeks is niet eenduidig herleidbaar"
        p.text(
            f"Nog geen koersbereik: {reden}.",
            40,
            402,
            820,
            MIN_SIZE,
            color=TEXT2,
            maxh=16,
        )
        return
    a, b = xx(r["low"]), xx(r["high"])
    p.box(a, 402, max(b - a, 1), 4, HISTORY)
    for end in (a, b):
        p.box(end - 1, 398, 2, 12, HISTORY)
    bereik = [
        (a - 6 - width(r["low_label"], MIN_SIZE), str(r["low_label"])),
        (a + 0.7 * (b - a) - width(r["label"], MIN_SIZE) / 2, str(r["label"])),
        (b + 6, str(r["high_label"])),
    ]
    lefts = placed(
        p,
        [(x0, width(t, MIN_SIZE)) for x0, t in bereik],
        40,
        860,
        "slotbereiklabels",
        [t for _, t in bereik],
    )
    for (_, label), lx in zip(bereik, lefts, strict=True):
        p.text(label, lx, 410, width(label, MIN_SIZE), MIN_SIZE, color=TEXT2, maxh=16)


type _Label = tuple[float, float, str, str, tuple[float, float] | None]


def _row(items: list[_Label], left: float, right: float) -> list[float] | None:
    """Linkerranden voor labels (gewenst midden, breedte, …) in één rij, of None als de rij
    niet past, ook niet met de kleinste leesbare tussenruimte."""
    for gap in (6.0, MIN_GAP):
        try:
            return spread([(m - w / 2, w) for m, w, *_ in items], left, right, "zones", gap)
        except ValueError:
            pass
    return None


def _shift(items: list[_Label], lefts: list[float]) -> float:
    return sum(abs(lx + i[1] / 2 - i[0]) for i, lx in zip(items, lefts, strict=True))


def _zone_and_boundary_labels(
    p: Pen,
    z: Data,
    a: float,
    b: float,
    outside: list[tuple[str, str, float, float]],
    now: tuple[float, float],
) -> None:
    """#12: K(q) en houdprijs boven hun grens (y 318).

    #13: een zonelabel dat niet leesbaar in zijn vlak past, staat direct boven de zonebalk (in
    de rij van #12) of eronder (in de rij van ‘nu’, y 380, naast dat label), zo dicht mogelijk
    bij het midden van zijn zone en met een korte verbindingslijn naar die zone. Elk label kiest
    zelf boven of onder; gekozen wordt de verdeling met de kleinste totale verschuiving van de
    labels. Past geen verdeling, dan staan alle labels volledig boven de balk, met overlap en
    een opmaakregel."""
    bounds: list[_Label] = [
        (a, width(z["buy_label"], MIN_SIZE, True), z["buy_label"], BUY_TEXT, None)
    ]
    if not z["equal"]:
        bounds.append((b, width(z["sell_label"], MIN_SIZE, True), z["sell_label"], SELL_TEXT, None))
    zones: list[_Label] = [
        ((va + vb) / 2, width(t, MIN_SIZE, True), t, c, (va, vb)) for t, c, va, vb in outside
    ]
    nx, nw = now
    options: list[tuple[float, list[tuple[float, list[_Label], list[float]]]]] = []
    for down in itertools.product((False, True), repeat=len(zones)):
        up = sorted(
            bounds + [i for i, d in zip(zones, down, strict=True) if not d], key=lambda i: i[0]
        )
        under = [i for i, d in zip(zones, down, strict=True) if d]
        left = [i for i in under if i[0] < nx + nw / 2]
        right = [i for i in under if i[0] >= nx + nw / 2]
        ul, ll, rl = _row(up, 40, 860), _row(left, 40, nx - 6), _row(right, nx + nw + 6, 860)
        if ul is not None and ll is not None and rl is not None:
            shift = _shift(up, ul) + _shift(left, ll) + _shift(right, rl)
            options.append((shift, [(318, up, ul), (380, left + right, ll + rl)]))
    if not options:
        up = sorted(bounds + zones, key=lambda i: i[0])
        lefts = placed(
            p,
            [(m - w / 2, w) for m, w, *_ in up],
            40,
            860,
            "grens- en zonelabels",
            [i[2] for i in up],
        )
        options.append((0, [(318, up, lefts), (380, [], [])]))
    rows = min(options, key=lambda o: o[0])[1]
    for y, items, lefts in rows:
        for (_, w, text, color, zone), lx in zip(items, lefts, strict=True):
            p.text(text, lx, y, w, MIN_SIZE, True, color, maxh=16)
            if zone is not None:  # korte lijn van het label naar het dichtstbije punt van de zone
                va, vb = zone
                tx = min(max(lx + w / 2, va + 1), vb - 1) if vb - va > 2 else (va + vb) / 2
                lx_anchor = min(max(tx, lx + 2), lx + w - 2)
                if y == 318:
                    p.line(lx_anchor, 332, tx, 338, color)
                else:
                    p.line(tx, 372, lx_anchor, 380, color)


# ------------------------------------------------------------------------ kaart Prijs (#16)


def _notes(
    p: Pen, notes: list[list[str]], x: float, y: float, w: float, maxh: float, what: str
) -> None:
    """Status per waarde zonder getal: met redenen als dat past, anders alleen de status."""
    if not notes:
        return
    for form in (0, 1):
        text = " · ".join(n[form] for n in notes)
        if p.text(text, x, y, w, MIN_SIZE, color=TEXT2, maxh=2000, measure=True) <= maxh + 0.05:
            p.text(text, x, y, w, MIN_SIZE, color=TEXT2, maxh=maxh)
            return
    p.text(text, x, y, w, MIN_SIZE, color=TEXT2, maxh=maxh)


def _price_card(d: Data, p: Pen) -> float:
    v = d["valuation"]
    empty = v["label"] is None or not (v["band"] or v["points"] or v["now"] is not None)
    reason_height = p.text(v.get("reason") or "", 56, 0, 370, MIN_SIZE, maxh=2000, measure=True)
    shift = max(0, 80 - reason_height) if empty else 0
    # _payout begrenst de ontbreekreden al tot 66 eenheden binnen deze kaart.
    # Onbegrensde groei zou de scenario's en oordelen onder de pagina duwen.
    height = 300 - shift
    card(p, 40, 438, 402, height)
    heading(p, "Prijs: wat betaal je?", 56, 454, 370, "F")
    _valuation(v, p)
    p.canvas.saveState()
    p.canvas.translate(0, shift)
    _payout(d["payout"], p)
    p.canvas.restoreState()
    return height


def _valuation(v: Data, p: Pen) -> None:
    left, right = 56.0, 426.0
    if v["label"] is None:
        p.text(v["reason"], left, 484, 370, MIN_SIZE, color=TEXT2, maxh=60)
        return
    line = v["label"] + " · " + ("historie " + v["years"] if v["years"] else "eigen historie")
    p.text(line, left, 488, 260, 12, "semi", TEXT2, maxh=16)
    if v["now"] is not None and (period := v.get("now_period")):
        p.text(period, left, 505, 260, MIN_SIZE, color=TEXT2, maxh=14)
    p.text(
        multiple(v["now"]) if v["now"] is not None else "—",
        316,
        482,
        110,
        18,
        True,
        maxh=23,
        align=2,
    )
    values = [
        *v["band"],
        *(pt["value"] for pt in v["points"]),
        *([v["now"]] if v["now"] is not None else []),
    ]
    if not values:
        p.text(
            v["reason"] or "Nog geen historie: er is geen vergelijkbare reeks vastgelegd.",
            left,
            510,
            370,
            MIN_SIZE,
            color=TEXT2,
            maxh=60,
        )
        return
    lo, hi = math.floor(min(values) - 0.5), math.ceil(max(values) + 0.5)

    def xx(val: float) -> float:
        return float(left + (right - left) * (val - lo) / (hi - lo))

    track(p, left, 522, right - left)
    if v["band"]:
        a, b = xx(v["band"][0]), xx(v["band"][1])
        p.box(a, 522, max(b - a, 2), 10, HISTORY_BAND, 5)
    for pt in v["points"]:
        p.dot(xx(pt["value"]), 527, 6, HISTORY)
    if v["now"] is not None:
        p.box(xx(v["now"]) - 2, 514, 4, 26, TEXT)
    p.text(multiple(lo), left, 542, 60, MIN_SIZE, color=TEXT2, maxh=16)
    p.text(multiple(hi), right - 60, 542, 60, MIN_SIZE, color=TEXT2, maxh=16, align=2)
    if v["reason"]:
        p.text(
            v["reason"], left + 64, 542, right - left - 128, MIN_SIZE, color=TEXT2, maxh=30, align=1
        )


def _payout(r: Data, p: Pen) -> None:
    left, right = 56.0, 426.0
    refs = citation_text(r.get("source_refs", []))
    if r["total"] is None:
        head = "Terug aan aandeelhouders"
        if r.get("period"):
            head += " · " + r["period"]
        p.text(head + (" " + refs if refs else ""), left, 580, 370, 12, "semi", TEXT2, maxh=32)
        dividend = r.get("dividend")
        betaald = r.get("dividend_paid_label")
        if dividend is not None or betaald:
            label = "dividendrendement " + _two_decimals(dividend) if dividend is not None else ""
            if betaald:
                label += (" · " if label else "") + "dividend betaald " + betaald
                label += " over " + r["dividend_paid_period"]
            p.text(label, left, 616, 370, MIN_SIZE, color=BRAND, maxh=28)
        p.text(
            r["reason"] + (" " + refs if refs else ""),
            left,
            648 if dividend is not None or betaald else 616,
            370,
            MIN_SIZE,
            color=TEXT2,
            maxh=66,
        )
        return
    head = f"Terug aan aandeelhouders · {r['period']} · {r['basis']}" + (" " + refs if refs else "")
    p.text(head, left, 580, 270, 12, "semi", TEXT2, maxh=32)
    p.text(r["total_label"], 326, 574, 100, 18, True, maxh=23, align=2)
    dividend, buyback = r["dividend"], r["buyback"]
    if (
        dividend is not None
        and buyback is not None
        and dividend >= 0
        and buyback >= 0
        and dividend + buyback > 0
    ):
        split = (right - left) * dividend / (dividend + buyback)
        p.stack(left, 610, right - left, 18, [(split, BRAND), (right - left - split, BUYBACK)], 4)
    parts = [
        (
            "dividend "
            + (_two_decimals(dividend) if dividend is not None else str(r["dividend_reason"]))
            + (
                " · betaald " + r["dividend_paid_label"] + " over " + r["dividend_paid_period"]
                if r.get("dividend_paid_label")
                else ""
            ),
            BRAND,
        ),
        (
            "netto inkoop "
            + (_one_decimal(buyback) if buyback is not None else str(r["buyback_reason"])),
            BUYBACK,
        ),
    ]
    x = left
    for label, color in parts:
        p.box(x, 638, 10, 10, color, 2)
        w = min(width(label, MIN_SIZE), right - x - 14)
        h = p.text(label, x + 14, 636, w, MIN_SIZE, color=TEXT2, maxh=90)
        x = x + 14 + w + 12 if h < 20 and x + 14 + w + 12 < right - 80 else left
        if x == left:
            break
    if x == left and len(parts) == 2:
        label, color = parts[1]
        p.box(left, 660, 10, 10, color, 2)
        p.text(label, left + 14, 658, 356, MIN_SIZE, color=TEXT2, maxh=70)


def _two_decimals(value: float) -> str:
    """Het dividendrendement met twee decimalen (spec 34: 3,37% bij Ahold, niet 3,4%)."""
    tekst = f"{value * 100:+.2f}".replace(".", ",").replace("-", "\N{MINUS SIGN}")
    return tekst + "%"


def _one_decimal(value: float) -> str:
    """Getekend percentage met altijd één decimaal, zodat dividend en inkoop gelijk ogen."""
    text = pct(value, signed=True)
    return text if "," in text else text[:-1] + ",0%"


# ------------------------------------------------------------------------ kaart Kwaliteit (#17)


def _quality_card(d: Data, p: Pen) -> float:
    empty = d["margins"].get("reason") and d["revenue"].get("reason")
    reason_height = max(
        p.text(d[key].get("reason") or "", x, 0, w, MIN_SIZE, maxh=2000, measure=True)
        for key, x, w in (("margins", 474, 176), ("revenue", 660, 184))
    )
    shift = max(0, 120 - reason_height) if empty else 0
    revenue_end = _revenue_missing(d["revenue"], p, measure=True)
    extra = max(0, revenue_end - 630)
    card(p, 458, 438, 402, 300 - shift + extra)
    heading(p, "Kwaliteit: wat koop je?", 474, 454, 370, "F")
    _margins(d["margins"], p)
    _revenue(d["revenue"], p)
    p.canvas.saveState()
    p.canvas.translate(0, shift - extra)
    _key_figures(d["key_figures"], p)
    p.canvas.restoreState()
    return 300 - shift + extra


def _bars(
    p: Pen,
    left: float,
    w: float,
    top: float,
    bottom: float,
    columns: list[list[tuple[float | None, str, str]]],
    bar: float,
    lines: list[float] = (),  # type: ignore[assignment]
    ceiling: float = 0.0,
) -> tuple[float, Any]:
    """Staven vanaf nul per kolom met hun waardelabel erboven; geeft de nullijn en de y-functie
    terug. `lines` zijn waarden van horizontale lijnen over de hele breedte (de modellijn).
    Een label dat een ander label, een staaf of zo'n lijn raakt, schuift een rij hoger, niet
    boven `ceiling`; past het dan niet, dan worden de staven korter. Blijft er overlap, dan
    vervallen de bronnummers in de labels; daarna staan de volledige labels met overlap.
    Elke aanpassing krijgt een opmaakregel."""
    values = [v for col in columns for v, _, _ in col if v is not None] + list(lines)
    lo, hi = min([0.0, *values]), max([0.0, *values])
    hi = hi if hi > lo else lo + 1
    kaal = [[(v, zonder_bronnummer(label), c) for v, label, c in col] for col in columns]
    full = [label for col in columns for _, label, _ in col]

    def scale(start: float) -> Any:
        return lambda v: bottom - (bottom - start) * (v - lo) / (hi - lo)

    layout, yy = None, scale(top)
    for cols in [columns] + ([kaal] if kaal != columns else []):
        for shift in range(0, int(bottom - top - 12) + 1, 14):
            yy = scale(top + shift)
            layout = _bar_layout(cols, left, w, bar, yy, ceiling, lines)
            if layout is not None:
                break
        if layout is not None:
            for label in full if cols is kaal else []:
                if label != zonder_bronnummer(label):
                    meld_opmaak(p.canvas, "bronnummer weggelaten", label)
            break
    if layout is None:
        meld_opmaak(p.canvas, "staaflabels met overlap", " · ".join(full))
        yy = scale(top)
        layout = _bar_layout(columns, left, w, bar, yy, None, lines) or ([], [])
    bars, labels = layout
    for x, y, h, color in bars:
        p.box(x, y, bar, h, color)
    for label, x, y, lw in labels:
        p.text(label, x, y, lw, MIN_SIZE, color=TEXT, maxh=16)
    p.line(left, yy(0), left + w, yy(0), HISTORY, 1)
    return yy(0), yy


def _bar_layout(
    columns: list[list[tuple[float | None, str, str]]],
    left: float,
    w: float,
    bar: float,
    yy: Any,
    ceiling: float | None,
    lines: list[float],
) -> tuple[list[tuple[float, float, float, str]], list[tuple[str, float, float, float]]] | None:
    """Staven en labels zonder overlap met elkaar of met een lijn, of None als een label boven
    `ceiling` zou komen. Zonder `ceiling` staat elk label direct boven zijn staaf, ook bij
    overlap."""
    step = w / len(columns)
    bars, labels = [], []
    for i, col in enumerate(columns):
        start = left + step * (i + 0.5) - (len(col) * bar + (len(col) - 1) * 4) / 2
        for j, (v, _, color) in enumerate(col):
            if v is not None:
                y0, y1 = sorted((yy(0), yy(v)))
                bars.append((start + j * (bar + 4), y0, max(y1 - y0, 1), color))
    # Een lijn van 2 eenheden dik telt met 1 eenheid speling aan beide kanten.
    taken = [(x, y, bar, h) for x, y, h, _ in bars] + [(left, yy(v) - 2, w, 4) for v in lines]
    for i, col in enumerate(columns):
        start = left + step * (i + 0.5) - (len(col) * bar + (len(col) - 1) * 4) / 2
        for j, (v, label, _) in enumerate(col):
            lw = width(label, MIN_SIZE)
            x = max(40, min(start + j * (bar + 4) + bar / 2 - lw / 2, 860 - lw))
            y = (yy(v) if v is not None and v >= 0 else yy(0)) - 15
            while ceiling is not None and any(
                x < bx + bw + 1 and bx < x + lw + 1 and y < by + bh and by < y + 14
                for bx, by, bw, bh in taken
            ):
                y -= 14
            if ceiling is not None and y < ceiling:
                return None
            taken.append((x, y, lw, 14))
            labels.append((label, x, y, lw))
    return bars, labels


def _margins(m: Data, p: Pen) -> None:
    left, w = 474.0, 176.0
    p.text("EBIT-marge %", left, 484, w, 12, "semi", TEXT2, maxh=16)
    if m["reason"]:
        p.text(m["reason"], left, 502, w, MIN_SIZE, color=TEXT2, maxh=60)
        return
    x = left
    for label, color in (("underlying", BRAND), ("gerapporteerd", REPORTED)):
        p.box(x, 503, 8, 8, color, 1)
        p.text(label, x + 11, 500, width(label, MIN_SIZE), MIN_SIZE, color=TEXT2, maxh=16)
        x += 11 + width(label, MIN_SIZE) + 8
    columns = [
        [
            (r[key], "—" if r[key] is None else number(r[key] * 100, 1), color)
            for key, color in (("underlying", BRAND), ("reported", REPORTED))
        ]
        for r in m["rows"]
    ]
    model = m["model"]
    bottom = 566 if m["notes"] else 596  # zonder notities lopen de staven door in hun band
    _, yy = _bars(
        p, left, w, 534, bottom, columns, 16, [model] if model is not None else [], ceiling=516
    )
    step = w / len(m["rows"])
    for i, r in enumerate(m["rows"]):
        p.text(
            r["year"], left + step * i, bottom + 3, step, MIN_SIZE, color=TEXT2, maxh=16, align=1
        )
    if model is not None:
        p.line(left, yy(model), left + w, yy(model), SCENARIO_TEXT["basis"], 2, [3, 2])
        p.text(
            m["model_label"],
            left + w - 90,
            484,
            90,
            MIN_SIZE,
            True,
            SCENARIO_TEXT["basis"],
            maxh=16,
            align=2,
        )
    _notes(p, m["notes"], left, 585, w, 29, "marge")


def _revenue(r: Data, p: Pen) -> None:
    left, w = 660.0, 184.0
    unit = r.get("unit")
    p.text("Netto-omzet" + (f" · {unit}" if unit else ""), left, 484, w, 12, "semi", TEXT2, maxh=16)
    if r.get("reason"):
        p.text(r["reason"], left, 502, w, MIN_SIZE, color=TEXT2, maxh=60)
        return
    if r.get("missing_reason"):
        _revenue_missing(r, p)
        return
    rows = r["rows"]
    columns = [
        [(row["value"], " ".join([row["label"], citation_text(row["refs"])]).strip(), HISTORY)]
        for row in rows
    ]
    bottom = 566 if r["notes"] else 596  # zonder notities lopen de staven door in hun band
    _bars(p, left, w, 532, bottom, columns, 24, ceiling=501)
    step = w / len(rows)
    for i, row in enumerate(rows):
        x = left + step * i
        p.text(row["year"], x, bottom + 3, step, MIN_SIZE, color=TEXT2, maxh=16, align=1)
        g = row["growth"]
        color = TEXT2 if g is None or g == 0 else BUY_TEXT if g > 0 else SELL_TEXT
        p.text(row["growth_label"], x, bottom + 18, step, MIN_SIZE, True, color, maxh=16, align=1)
    _notes(p, r["notes"], left, 600, w, 30, "omzet")


def _revenue_missing(r: Data, p: Pen, *, measure: bool = False) -> float:
    """Een onvolledige omzetreeks als tekst; bedragen en groei blijven bij hun boekjaar."""
    if not r.get("missing_reason"):
        return 0
    top = 502.0
    for row in r["rows"]:
        if row["value"] is None:
            continue
        label = (
            f"{row['year']} · {row['label']} {citation_text(row['refs'])}"
            f" · groei {row['growth_label']}"
        )
        top += p.text(label, 660, top, 184, MIN_SIZE, color=TEXT2, maxh=1000, measure=measure) + 4
    top += p.text(
        r["missing_reason"], 660, top, 184, MIN_SIZE, color=TEXT2, maxh=1000, measure=measure
    )
    if r["notes"]:
        top += 4
        if not measure:
            _notes(p, r["notes"], 660, top, 184, 30, "omzet")
        top += 30
    return top


def _key_figures(rows: list[Data], p: Pen) -> None:
    p.line(474, 636, 844, 636, TRACK)
    for i, row in enumerate(rows):
        x = 474 + 185 * i
        label_top = 676.0
        if row["value"] is not None:
            p.text(row["value"], x, 644, 177, 18, True, maxh=23)
        elif str(row["status"]).startswith("Nog geen "):
            used = p.text(row["status"], x, 644, 177, MIN_SIZE, color=TEXT2, maxh=60)
            label_top = max(label_top, 650 + used)
        else:
            _notes(
                p, [[row["status"], row["status"].split(":", 1)[0]]], x, 646, 177, 28, "kerncijfers"
            )
        p.text(row["label"], x, label_top, 177, MIN_SIZE, color=TEXT2, maxh=30)


# ------------------------------------------------------------------------ kaart Scenario's (#18)


def _scenario_card(d: Data, p: Pen) -> None:
    card(p, 40, 754, 402, 260)
    heading(p, "Scenario’s · % p.j.", 56, 770, 370, "M")
    rows, q = d["scenarios"], d["required_return"]
    weighted = d["weighted"]
    irrs = [r["irr"] for r in rows if r["irr"] is not None]
    if weighted["irr"] is not None:
        irrs.append(weighted["irr"])
    lo = min([0.0, *irrs]) - 0.02
    hi = max([q, *irrs]) + 0.02
    left, right = 164.0, 426.0

    def xx(v: float) -> float:
        return float(left + (right - left) * (v - lo) / (hi - lo))

    zero = xx(0)
    bottom = 800 + 26 * len(rows)
    for i, r in enumerate(rows):
        y = 800 + 26 * i
        kind = r["kind"]
        p.text(r["label"], 56, y + 1, 104, MIN_SIZE, True, SCENARIO_TEXT[kind], maxh=16)
        if r["irr"] is None:
            p.text(
                r["irr_label"], zero + 4, y + 1, right - zero - 4, MIN_SIZE, color=TEXT2, maxh=16
            )
            continue
        end = xx(r["irr"])
        a, b = sorted((zero, end))
        p.box(a, y, max(b - a, 1), 16, SCENARIO_COLORS[kind], 3)
        label = r["irr_label"]
        lw = width(label, MIN_SIZE, True)
        dark = kind in ("positief", "negatief", "basis")
        marks: list[tuple[float, float]] = [(zero, 1), (xx(q), 2)]  # nullijn en eislijn
        # Binnen de staaf vanaf het uiteinde, anders erbuiten, anders aan de andere kant van nul.
        inside = (b - lw - 4, a + 2, b - 2) if r["irr"] >= 0 else (a + 4, a + 2, b - 2)
        beyond = (b + 4, b + 2, right) if r["irr"] >= 0 else (a - lw - 4, left, a - 2)
        other = (a - lw - 4, left, a - 2) if r["irr"] >= 0 else (b + 4, b + 2, right)
        color = WHITE if dark else TEXT
        for want, lo_x, hi_x in (inside, beyond, other):
            lx = _free_left(want, lw, marks, lo_x, hi_x) if hi_x > lo_x else None
            if lx is not None:
                break
            color = TEXT  # buiten de staaf
        if lx is None:  # volledig buiten de staaf, met overlap
            meld_opmaak(p.canvas, "scenariolabel met overlap", label)
            lx = max(left, min(beyond[0], right - lw))
        p.text(label, lx, y + 1, lw, MIN_SIZE, True, color, maxh=16)
    p.line(56, bottom + 4, 426, bottom + 4, BORDER)
    gy = bottom + 18
    p.text("Gewogen", 56, gy - 7, 104, 12, True, maxh=16)
    if weighted["irr"] is None:
        p.text(weighted["label"], left, gy - 7, right - left, MIN_SIZE, color=TEXT2, maxh=16)
    else:
        x = xx(weighted["irr"])
        p.diamond(x, gy, 12, TEXT)
        lw = ink(weighted["label"], 12, True)
        gx = _free_left(  # na de titel, vrij van ruit (12), nullijn (1) en eislijn (2)
            x - lw / 2, lw, [(x, 12), (zero, 1), (xx(q), 2)], 56 + ink("Gewogen", 12, True), right
        )
        if gx is None:  # volledig op de ruit, met overlap
            meld_opmaak(p.canvas, "gewogen rendement met overlap", weighted["label"])
            gx = max(56 + ink("Gewogen", 12, True), min(x - lw / 2, right - lw))
        p.text(weighted["label"], gx, gy - 7, lw, 12, True, maxh=16)  # maxh: één regel
    p.line(zero, 796, zero, gy + 10, HISTORY, 1)
    p.line(xx(q), 796, xx(q), gy + 10, BUY_TEXT, 2)
    label = "eis " + pct(q)
    lw = width(label, MIN_SIZE)
    p.text(
        label,
        max(left, min(xx(q) - lw / 2, right - lw)),
        gy + 12,
        lw,
        MIN_SIZE,
        color=BUY_TEXT,
        maxh=16,
    )
    s = d["stress"]
    p.box(56, 966, 370, 30, SELL_FILL if s["kind"] == "loss" else TRACK, 6)
    tw = width(
        s["text"], 12, True
    )  # de stresspadtekst op één regel; het limietlabel krijgt de rest
    for limit in s["limit"]:
        lw = min(width(limit, MIN_SIZE), 338 - tw)
        if lw <= 0:
            break
        lh = p.text(limit, 416 - lw, 0, lw, MIN_SIZE, maxh=2000, measure=True)
        if lh <= 28:
            p.text(s["text"], 66, 974, tw, 12, True, maxh=16)
            p.text(limit, 416 - lw, 981 - lh / 2, lw, MIN_SIZE, color=TEXT2, maxh=28)
            return
    p.text(s["text"], 66, 974, 338, MIN_SIZE, maxh=16)


def _free_left(
    want: float, lw: float, marks: list[tuple[float, float]], left: float, right: float
) -> float | None:
    """Linkerrand van een label (breedte `lw`) zo dicht bij `want` als kan, binnen `left`–`right`
    en vrij van elk merkteken (midden, werkelijke breedte). Eerst met 2 eenheden speling rond
    elk merkteken en binnen de randen; past het nergens, dan op de werkelijke afmetingen.
    Geen plek: None."""
    for gap in (2.0, 0.0):
        blocked = sorted((m - t / 2 - gap, m + t / 2 + gap) for m, t in marks)
        found, start = [], left + gap
        for a, b in [*blocked, (right, right)]:
            end = min(a, right - gap)
            if end - start >= lw - 1e-9:  # vrij stuk waarin het label past
                found.append(min(max(want, start), end - lw))
            start = max(start, b)
        if found:
            return min(found, key=lambda lx: abs(lx - want))
    return None


# ------------------------------------------------------------------------ kaart Omslag (#19)


def _switch_card(d: Data, p: Pen) -> float:
    o = d["omslag"]
    height = 260.0
    if o.get("metric") is None:
        height = (
            858 - 754 + p.text(o["reason"], 474, 0, 370, MIN_SIZE, maxh=2000, measure=True) + 16
        )
    card(p, 458, 754, 402, height)
    heading(p, "Wat laat het advies omslaan?", 474, 770, 370, "M")
    s = d["switch"]
    p.text("Koers", 474, 800, 60, 12, maxh=16)
    if s["status"] is not None:
        p.text(s["status"], 534, 800, 310, MIN_SIZE, color=TEXT2, maxh=30, align=2)
    else:
        markup = (
            f'Verkopen boven <b><font color="{SELL_TEXT}">{escape(s["sell"])}</font></b> · '
            f'Kopen t/m <b><font color="{BUY_TEXT}">{escape(s["buy"])}</font></b>'
        )
        p.text(markup, 534, 800, 310, 12, maxh=16, align=2, markup=True)
    o = d["omslag"]
    left, right = 474.0, 844.0
    if o.get("metric") is None:
        p.text(o["title"], left, 836, 370, 12, "semi", TEXT2, maxh=16)
        p.text(o["reason"], left, 858, 370, MIN_SIZE, color=TEXT2, maxh=140)
        return height
    p.text(o["title"], left, 836, 260, 12, "semi", TEXT2, maxh=16)
    if o["model"] is not None:
        p.text("model " + multiple(o["model"]), 734, 836, 110, 12, True, maxh=16, align=2)
    anchors = [
        v for v in (o["model"], o["hold"], o["required"], o["now"], *o["band"]) if v is not None
    ]
    caption = _switch_caption(o)
    if not anchors:  # geen aswaarde: alleen de opgeslagen statussen, zonder as of ticks
        p.text(caption, left, 858, 370, MIN_SIZE, color=TEXT2, maxh=140)
        return height
    lo, hi = min(anchors) - 0.5, max(anchors) + 0.5

    def xx(v: float) -> float:
        return float(left + (right - left) * (v - lo) / (hi - lo))

    track(p, left, 876, right - left)
    if o["band"]:
        a, b = xx(o["band"][0]), xx(o["band"][1])
        p.box(a, 876, max(b - a, 2), 10, HISTORY_BAND, 5)
    if o["model"] is not None:
        p.box(left, 879, xx(o["model"]) - left, 4, BRAND, 2)
    labels = []
    for value, text, color in (
        (o["hold"], "Verkopen onder ", SELL_TEXT),
        (o["required"], "Kopen vanaf ", BUY_TEXT),
    ):
        if value is not None:
            tick(p, xx(value), 876, color)
            labels.append((value, text + multiple(value), color))
    labels.sort()
    lefts = spread(
        [(xx(v) - width(t, MIN_SIZE, True) / 2, width(t, MIN_SIZE, True)) for v, t, _ in labels],
        left,
        right,
        "omslagmultiple",
    )
    for (_, label, color), lx in zip(labels, lefts, strict=True):
        p.text(label, lx, 856, width(label, MIN_SIZE, True), MIN_SIZE, "semi", color, maxh=16)
    if o["now"] is not None:
        x = xx(o["now"])
        p.line(x, 870, x, 892, TEXT, 1.5)
        label = " · ".join(filter(None, ("nu " + multiple(o["now"]), o.get("now_period"))))
        lw = width(label, MIN_SIZE)
        p.text(label, max(left, min(x - lw / 2, right - lw)), 894, lw, MIN_SIZE, maxh=16)
    p.text(caption, left, 914, 370, MIN_SIZE, color=TEXT2, maxh=90)
    return height


def _switch_caption(o: Data) -> str:
    """Onderschrift van #19b: historie, Negatief, onbruikbare ankers met hun opgeslagen status
    en de curvelacunes."""
    caption = (
        "grijs = eigen historie " + number(o["band"][0], 1) + "–" + multiple(o["band"][1])
        if o["band"]
        else "Nog geen historie: er is geen vergelijkbare reeks vastgelegd."
    )
    if o["negative"] is not None:
        caption += " · Negatief rekent met " + multiple(o["negative"])
    return " · ".join(
        [caption, *o.get("anchor_status", []), *([o["reason"]] if o["reason"] else [])]
    )


# ------------------------------------------------------------------------ oordelen (#20)

_JUDGMENTS = {"buy": (BUY_FILL, BUY_TEXT), "sell": (SELL_FILL, SELL_TEXT), "hold": (TRACK, BRAND)}


def _judgments(d: Data, p: Pen) -> None:
    for i, j in enumerate(d["judgments"]):
        x = 40 + i * 277.5
        fill, color = _JUDGMENTS[j["kind"]]
        height = 190.0 if j["label"] == "VOLGMOMENT · M" else 64.0
        toelichting = (
            plain_text(j["detail"])
            if j.get("detail")
            else j["reason"] + "."
            if j.get("reason")
            else None
        )
        if toelichting:
            height = 50 + p.text(toelichting, x + 16, 0, 233, MIN_SIZE, maxh=2000, measure=True)
        p.box(x, 1030, 265, height, fill, 10)
        p.text(j["label"], x + 16, 1038, 233, MIN_SIZE, True, color, maxh=16)
        if j["label"] == "VOLGMOMENT · M":
            kop, _, drempel = j["text"].partition("\n")
            hoogte = p.text(kop, x + 16, 1056, 233, 13, "semi", maxh=64)
            p.text(drempel, x + 16, 1060 + hoogte, 233, MIN_SIZE, color=TEXT2, maxh=150 - hoogte)
        elif toelichting:
            p.text(j["text"], x + 16, 1056, 233, 13, "semi", maxh=20)
            p.text(toelichting, x + 16, 1078, 233, MIN_SIZE, color=TEXT2, maxh=height - 50)
        else:
            p.text(j["text"], x + 16, 1056, 233, 13, "semi", maxh=34)
