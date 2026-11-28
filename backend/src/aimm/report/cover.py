"""Pagina 1, voorpagina: 900 × 1273 pagina-eenheden, uniform geschaald naar A4.

Volgt `.ai/features/rapport-voorpagina/design.md` (elementen #1–#21): advies en afstand tot
de modelgrenzen, prijs tegenover waarde en historie, bedrijfskwaliteit, scenario's en de
omslagmultiples. Alleen geometrie en tekst: elke waarde, status en lacune komt uit de
voorbereide schema-8-invoer. Een tekst die niet in haar vak past, geeft ValueError met
'Voorpagina'; geen tekst is kleiner dan 11,5 eenheden (7,6 pt).
"""

# ruff: noqa: PLR0913, PLR0915, PLR0917, RUF001, RUF002, RUF003 — letterlijke designgeometrie met Nederlandse typografie

import math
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
    pdfmetrics,
)
from aimm.report.fonts import register_fonts
from aimm.report.text import citation_text
from aimm.report.text import compact_percentage as pct
from aimm.report.text import cover_number as number

type Data = dict[str, Any]

MIN_SIZE = 11.5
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
        p = Paragraph(
            str(text) if markup else escape(str(text)),
            ParagraphStyle(
                "cover",
                fontName=_font(bold),
                fontSize=size,
                leading=size * 1.2,
                textColor=HexColor(color),
                alignment=align,
            ),
        )
        _, h = p.wrap(w, 2000)
        if h > maxh + 0.05:
            raise overflow(str(text)[:100])
        if x < 39.5 or x + w > 860.5 or y + h > 1273:
            raise ValueError("Voorpagina: tekst buiten pagina: " + str(text)[:60])
        if not measure:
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
    _price_card(d, p)
    _quality_card(d, p)
    _scenario_card(d, p)
    _switch_card(d, p)
    _judgments(d, p)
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
    size = next((s for s in (26, 22, 18, 15, 13, MIN_SIZE) if width(full, s, True) <= 640), None)
    if size is None:
        raise overflow("naam")
    # 5 eenheden onder het midden van het vak: de letters blijven binnen de bovenmarge van 25 pt.
    p.text(title, 40, 31 + (32 - size * 1.2) / 2, 640, size, True, maxh=32, markup=True)
    price = str(d["price_label"])
    psize = next((s for s in (26, 22, 18, 15) if width(price, s, True) <= 180), None)
    if psize is None:
        raise overflow("koers")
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
        size = next((s for s in sizes if width(text, s, True) <= 188), None)
        if size is None:
            raise overflow("advies")
        p.text(text, 56, 146, 188, size, True, WHITE, maxh=37)
    if boundary:
        label, fill, color = boundary
        w = width(label, MIN_SIZE, True) + 20
        p.box(56, 194, w, 22, fill, 11)
        p.text(label, 56, 198, w, MIN_SIZE, True, color, maxh=16, align=1)
    if d.get("interpretation"):
        p.text(d["interpretation"], 40, 244, 820, MIN_SIZE, maxh=32)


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
    lefts = spread(
        [(xx(v) - width(t, MIN_SIZE) / 2, width(t, MIN_SIZE)) for v, t, _ in ticks],
        left,
        left + span,
        "rendement",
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
    if kop.startswith("[ontbreekt"):
        p.text(kop, x + 16, 150, w - 32, MIN_SIZE, color=TEXT2, maxh=70)
    else:
        p.text(kop, x + 16, 148, w - 32, 18, True, maxh=66)


def _axis(d: Data) -> tuple[float, float]:
    """#11: van een hele euro onder het laagste tot een hele euro boven het hoogste koerspunt."""
    z, r, v0 = d["zones"], d.get("price_range"), d["price_tile"].get("v0")
    low = [d["price"], *(x for x in (z["buy"], v0, r and r["low"]) if x is not None)]
    high = [d["price"], *(x for x in (z["sell"], z["buy"], v0, r and r["high"]) if x is not None)]
    lo, hi = math.floor(min(low) * 0.98), math.ceil(max(high) * 1.02)
    return float(lo), float(hi if hi > lo else lo + 1)


def _price_tile(d: Data, p: Pen, scale: tuple[float, float]) -> None:
    t = d["price_tile"]
    x, w = 672.0, 188.0
    card(p, x, 112, w, 124)
    chip(p, "M", x + w - 36, 124)
    p.text(t["title"], x + 16, 126, w - 60, 16, True, maxh=40)
    if t["v0"] is None:
        p.text(t["status"], x + 16, 172, w - 32, MIN_SIZE, color=TEXT2, maxh=46)
    else:
        lo, hi = scale
        left, span = x + 16, w - 32

        def xx(v: float) -> float:
            return left + span * (v - lo) / (hi - lo)

        track(p, left, 192, span)
        color = SELL_TEXT if d["price"] > t["v0"] else BUY_TEXT
        sym = str(d["currency_symbol"])
        for compact in (False, True):
            points = sorted(
                [
                    (t["v0"], "V0 " + sym + short(t["v0"]) if compact else t["v0_label"], BRAND),
                    (
                        d["price"],
                        "P0 " + sym + short(d["price"]) if compact else t["p0_label"],
                        color,
                    ),
                ]
            )
            try:
                lefts = spread(
                    [
                        (xx(v) - width(lab, MIN_SIZE) / 2, width(lab, MIN_SIZE))
                        for v, lab, _ in points
                    ],
                    x + 8,
                    x + w - 8,
                    "prijs",
                )
                break
            except ValueError:
                if compact:
                    raise
        for v, _, c in points:
            p.dot(xx(v), 197, 6, c)
        for (_, label, c), lx in zip(points, lefts, strict=True):
            p.text(label, lx, 206, width(label, MIN_SIZE), MIN_SIZE, color=c, maxh=16)
    _notes(p, [t["switch"]], x + 16, 221, w - 32, 15, "omslag-kₑ")


# ------------------------------------------------------------------------ koersladder (#10–#15)


def _ladder(d: Data, p: Pen, scale: tuple[float, float]) -> None:
    heading(p, "Waar staat de koers?", 40, 292, 300, "M")
    lo, hi = scale

    def xx(v: float) -> float:
        return 40 + 820 * (min(max(v, lo), hi) - lo) / (hi - lo)

    z = d["zones"]
    buy, sell = z["buy"], z["sell"]
    x = xx(d["price"])  # koersstreep (#14), 4 breed
    if buy is not None and (z["equal"] or sell is not None):
        a = xx(buy)
        b = a if z["equal"] else xx(sell)
        parts = [(a - 40, BUY_FILL, BUY_TEXT, "KOPEN")]
        if b > a:
            parts.append((b - a, TRACK, TEXT, "HOUDEN"))
        parts.append((860 - b, SELL_FILL, SELL_TEXT, "VERKOPEN"))
        p.stack(40, 338, 820, 34, [(w, fill) for w, fill, _, _ in parts], 6)
        left = 40.0
        outside = False  # HOUDEN past niet in zijn vlak: dan boven het vlak, tussen de grenslabels
        for w, _, color, label in parts:
            lw = width(label, MIN_SIZE, True)
            if lw <= w:  # gemeten breedte past: in het vlak, zo centraal als de koersstreep toelaat
                lx = _free_left(left + (w - lw) / 2, lw, [(x, 4)], left, left + w)
                if lx is not None:
                    p.text(label, lx, 348, lw, MIN_SIZE, True, color, maxh=16, align=1)
                elif label == "HOUDEN":
                    outside = True
                else:
                    raise overflow("zone " + label)
            elif label == "HOUDEN":
                outside = True
            left += w
        _boundary_labels(p, z, a, b, outside)
    else:
        p.box(40, 338, 820, 34, TRACK, 6)
        p.text(z["note"], 56, 340, 788, MIN_SIZE, maxh=30)
    p.box(x - 2, 334, 4, 44, TEXT)
    now = "nu " + d["price_label"]
    nw = width(now, 12.5, True)
    p.text(now, max(40, min(x - nw / 2, 860 - nw)), 380, nw, 12.5, True, maxh=17)
    r = d.get("price_range")
    if r is None:
        p.text(
            "[ontbreekt: koersbereik laatste 12 maanden]",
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
    lefts = spread([(x0, width(t, MIN_SIZE)) for x0, t in bereik], 40, 860, "slotbereik")
    for (_, label), lx in zip(bereik, lefts, strict=True):
        p.text(label, lx, 410, width(label, MIN_SIZE), MIN_SIZE, color=TEXT2, maxh=16)


def _boundary_labels(p: Pen, z: Data, a: float, b: float, houden: bool) -> None:
    """#12: K(q) en houdprijs boven hun grens; met `houden` staat HOUDEN ertussen, gecentreerd
    boven het Houden-vlak (#13) dat te smal is voor zijn label."""
    buy_w, hold_w = width(z["buy_label"], MIN_SIZE, True), width("HOUDEN", MIN_SIZE, True)
    hx = (a + b - hold_w) / 2
    labels = [(a - buy_w / 2, z["buy_label"], BUY_TEXT)]
    if houden:
        labels = [(min(a - buy_w / 2, hx - 6 - buy_w), z["buy_label"], BUY_TEXT)]
        labels.append((hx, "HOUDEN", TEXT))
    if not z["equal"]:
        sell_x = b - width(z["sell_label"], MIN_SIZE, True) / 2
        labels.append(
            (max(sell_x, hx + hold_w + 6) if houden else sell_x, z["sell_label"], SELL_TEXT)
        )
    lefts = spread([(x0, width(t, MIN_SIZE, True)) for x0, t, _ in labels], 40, 860, "grenslabels")
    for (_, label, color), lx in zip(labels, lefts, strict=True):
        p.text(label, lx, 318, width(label, MIN_SIZE, True), MIN_SIZE, True, color, maxh=16)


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
    raise overflow(what)


def _price_card(d: Data, p: Pen) -> None:
    card(p, 40, 438, 402, 300)
    heading(p, "Prijs: wat betaal je?", 56, 454, 370, "F")
    _valuation(d["valuation"], p)
    _payout(d["payout"], p)


def _valuation(v: Data, p: Pen) -> None:
    left, right = 56.0, 426.0
    if v["label"] is None:
        p.text(v["reason"], left, 484, 370, MIN_SIZE, color=TEXT2, maxh=60)
        return
    line = v["label"] + " · " + ("historie " + v["years"] if v["years"] else "eigen historie")
    p.text(line, left, 488, 260, 12, "semi", TEXT2, maxh=16)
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
            v["reason"] or "[ontbreekt: historie]", left, 510, 370, MIN_SIZE, color=TEXT2, maxh=60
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
        p.text("Terug aan aandeelhouders", left, 580, 370, 12, "semi", TEXT2, maxh=16)
        p.text(
            r["reason"] + (" " + refs if refs else ""),
            left,
            600,
            370,
            MIN_SIZE,
            color=TEXT2,
            maxh=56,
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
            + (pct(dividend, signed=True) if dividend is not None else str(r["dividend_reason"])),
            BRAND,
        ),
        (
            "netto inkoop "
            + (pct(buyback, signed=True) if buyback is not None else str(r["buyback_reason"])),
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


# ------------------------------------------------------------------------ kaart Kwaliteit (#17)


def _quality_card(d: Data, p: Pen) -> None:
    card(p, 458, 438, 402, 300)
    heading(p, "Kwaliteit: wat koop je?", 474, 454, 370, "F")
    _margins(d["margins"], p)
    _revenue(d["revenue"], p)
    _key_figures(d["key_figures"], p)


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
    volgt de weigering met 'Voorpagina'."""
    values = [v for col in columns for v, _, _ in col if v is not None] + list(lines)
    lo, hi = min([0.0, *values]), max([0.0, *values])
    hi = hi if hi > lo else lo + 1
    for shift in range(0, int(bottom - top - 12) + 1, 14):

        def yy(v: float, start: float = top + shift) -> float:
            return bottom - (bottom - start) * (v - lo) / (hi - lo)

        layout = _bar_layout(columns, left, w, bar, yy, ceiling, lines)
        if layout is not None:
            break
    else:
        raise overflow("staaflabels")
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
    ceiling: float,
    lines: list[float],
) -> tuple[list[tuple[float, float, float, str]], list[tuple[str, float, float, float]]] | None:
    """Staven en labels zonder overlap met elkaar of met een lijn, of None als een label boven
    `ceiling` zou komen."""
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
            x = start + j * (bar + 4) + bar / 2 - lw / 2
            y = (yy(v) if v is not None and v >= 0 else yy(0)) - 15
            while any(
                x < bx + bw + 1 and bx < x + lw + 1 and y < by + bh and by < y + 14
                for bx, by, bw, bh in taken
            ):
                y -= 14
            if y < ceiling:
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
    _, yy = _bars(
        p, left, w, 534, 566, columns, 16, [model] if model is not None else [], ceiling=516
    )
    step = w / len(m["rows"])
    for i, r in enumerate(m["rows"]):
        p.text(r["year"], left + step * i, 569, step, MIN_SIZE, color=TEXT2, maxh=16, align=1)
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
    rows = r["rows"]
    columns = [
        [(row["value"], " ".join([row["label"], citation_text(row["refs"])]).strip(), HISTORY)]
        for row in rows
    ]
    _bars(p, left, w, 532, 566, columns, 24, ceiling=501)
    step = w / len(rows)
    for i, row in enumerate(rows):
        x = left + step * i
        p.text(row["year"], x, 569, step, MIN_SIZE, color=TEXT2, maxh=16, align=1)
        g = row["growth"]
        color = TEXT2 if g is None or g == 0 else BUY_TEXT if g > 0 else SELL_TEXT
        p.text(row["growth_label"], x, 584, step, MIN_SIZE, True, color, maxh=16, align=1)
    _notes(p, r["notes"], left, 600, w, 30, "omzet")


def _key_figures(rows: list[Data], p: Pen) -> None:
    p.line(474, 636, 844, 636, TRACK)
    for i, row in enumerate(rows):
        x = 474 + 185 * i
        if row["value"] is not None:
            p.text(row["value"], x, 644, 177, 18, True, maxh=23)
        else:
            _notes(
                p, [[row["status"], row["status"].split(":", 1)[0]]], x, 646, 177, 28, "kerncijfers"
            )
        p.text(row["label"], x, 676, 177, MIN_SIZE, color=TEXT2, maxh=30)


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
        if b - a >= lw + 8:  # binnen de staaf, aan het uiteinde
            lx = b - lw - 4 if r["irr"] >= 0 else a + 4
            color = WHITE if dark else TEXT
        else:  # buiten de staaf; past dat niet, dan aan de andere kant van de nullijn
            lx = b + 4 if r["irr"] >= 0 else a - lw - 4
            if lx < left or lx + lw > right:
                lx = a - lw - 4 if r["irr"] >= 0 else b + 4
            color = TEXT
        if lx < left or lx + lw > right:
            raise overflow("scenario " + label)
        p.text(label, lx, y + 1, lw, MIN_SIZE, True, color, maxh=16)
    p.line(56, bottom + 4, 426, bottom + 4, BORDER)
    gy = bottom + 18
    p.text("Gewogen", 56, gy - 7, 104, 12, True, maxh=16)
    if weighted["irr"] is None:
        p.text(weighted["label"], left, gy - 7, right - left, MIN_SIZE, color=TEXT2, maxh=16)
    else:
        x = xx(weighted["irr"])
        p.diamond(x, gy, 12, TEXT)
        lw = width(weighted["label"], 12, True)
        gx = _free_left(  # na de titel, vrij van ruit (12), nullijn (1) en eislijn (2)
            x - lw / 2, lw, [(x, 12), (zero, 1), (xx(q), 2)], 56 + width("Gewogen", 12, True), right
        )
        if gx is None:
            raise overflow("gewogen rendement")
        p.text(weighted["label"], gx, gy - 7, lw, 12, True, maxh=16)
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
    for limit in s["limit"]:
        lw = min(width(limit, MIN_SIZE), 170)
        lh = p.text(limit, 0 + 416 - lw, 0, lw, MIN_SIZE, maxh=2000, measure=True)
        th = p.text(s["text"], 66, 0, 338 - lw, 12, True, maxh=2000, measure=True)
        if lh <= 28 and th <= 29:
            p.text(s["text"], 66, 981 - th / 2, 338 - lw, 12, True, maxh=29)
            p.text(limit, 416 - lw, 981 - lh / 2, lw, MIN_SIZE, color=TEXT2, maxh=28)
            return
    raise overflow("stresspad")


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


def _switch_card(d: Data, p: Pen) -> None:
    card(p, 458, 754, 402, 260)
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
        return
    p.text(o["title"], left, 836, 260, 12, "semi", TEXT2, maxh=16)
    if o["model"] is not None:
        p.text("model " + multiple(o["model"]), 734, 836, 110, 12, True, maxh=16, align=2)
    anchors = [
        v for v in (o["model"], o["hold"], o["required"], o["now"], *o["band"]) if v is not None
    ]
    caption = _switch_caption(o)
    if not anchors:  # geen aswaarde: alleen de opgeslagen statussen, zonder as of ticks
        p.text(caption, left, 858, 370, MIN_SIZE, color=TEXT2, maxh=140)
        return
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
        label = "nu " + multiple(o["now"])
        lw = width(label, MIN_SIZE)
        p.text(label, max(left, min(x - lw / 2, right - lw)), 894, lw, MIN_SIZE, maxh=16)
    p.text(caption, left, 914, 370, MIN_SIZE, color=TEXT2, maxh=90)


def _switch_caption(o: Data) -> str:
    """Onderschrift van #19b: historie, Negatief, onbruikbare ankers met hun opgeslagen status
    en de curvelacunes."""
    caption = (
        "grijs = eigen historie " + number(o["band"][0], 1) + "–" + multiple(o["band"][1])
        if o["band"]
        else "eigen historie [ontbreekt: historie]"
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
        p.box(x, 1030, 265, 64, fill, 10)
        p.text(j["label"], x + 16, 1038, 233, MIN_SIZE, True, color, maxh=16)
        if str(j["text"]).startswith("[ontbreekt"):
            p.text(j["text"], x + 16, 1058, 233, MIN_SIZE, color=TEXT2, maxh=32)
        else:
            p.text(j["text"], x + 16, 1056, 233, 13, "semi", maxh=34)
