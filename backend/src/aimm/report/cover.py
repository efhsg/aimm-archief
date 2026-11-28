"""Pagina 1, voorpagina: 900 × 1273-handoff, uniform geschaald naar A4.

Geport uit aandeel 3.57.2: cover_layout.py (Pen, panelen, zonebalk, rendementszone) en
cover_widgets.py (validate_template). Aangepast voor AIMM: advies (O) naast modelzone (M), de
these als reden bij een afwijkend advies, gevoeligheden met zoneomslag, netto
uitkeringsrendement met teken, één grens bij gelijke normen en opgeslagen statussen.
"""

# ruff: noqa: PLR0913, PLR0917, RUF001, RUF002 — letterlijke handoffgeometrie met Nederlandse typografie

import math
from collections.abc import Sequence
from datetime import date
from typing import Any
from xml.sax.saxutils import escape

from aimm.report.canvas import A4, HexColor, Paragraph, ParagraphStyle, label_positions, pdfmetrics
from aimm.report.fonts import register_fonts
from aimm.report.text import citation_text
from aimm.report.text import compact_percentage as pct
from aimm.report.text import cover_number as number

type Data = dict[str, Any]

INK = "#1B1F24"
MUTED = "#5B6470"
BLUE = "#2F6FB0"
LINE = "#DDE1E6"
PANEL = "#F4F6F8"
BUY = BLUE
HOLD = "#D5DAE0"
SELL = "#F2C9A0"
SELL_TEXT = "#6B3A10"
PALETTE = {
    "positief": "#2F5D8A",
    "basis": "#7FA3C8",
    "tegenvaller": "#E8B07A",
    "negatief": "#B4561A",
}
PANELS = {
    "advice": (40, 116, 232, 114),
    "return": (286, 116, 183.33, 114),
    "quality": (481.33, 116, 183.34, 114),
    "price": (676.67, 116, 183.33, 114),
    "valuation": (40, 414, 402, 382),
    "business": (458, 414, 402, 382),
    "outcomes": (40, 812, 402, 211),
    "switches": (458, 812, 402, 211),
}
_MONTHS = ("jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec")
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


class Pen:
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
        color: str = INK,
        maxh: float = 30,
        align: int = 0,
        markup: bool = False,
        measure: bool = False,
        leading: float | None = None,
    ) -> float:
        if isinstance(text, dict):
            text = text.get("text", "")
        p = Paragraph(
            str(text) if markup else escape(str(text)),
            ParagraphStyle(
                "cover",
                fontName="IS" if bold == "semi" else "IB" if bold else "I",
                fontSize=size,
                leading=leading or size * 1.2,
                textColor=HexColor(color),
                alignment=align,
            ),
        )
        _, h = p.wrap(w, 2000)
        if h > maxh + 0.05:
            raise ValueError("Voorpagina: tekst te lang voor vast handoff-vak: " + str(text)[:100])
        if x < 39.5 or x + w > 860.5 or y + h > 1273:
            raise ValueError("Voorpagina: tekst buiten pagina.")
        if not measure:
            p.drawOn(self.canvas, x, 1273 - y - h)
        return float(h)

    def box(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        color: str = "#FFFFFF",
        radius: float = 0,
        border: str | None = None,
        stroke: float = 1,
    ) -> None:
        c = self.canvas
        c.setFillColor(HexColor(color))
        c.setStrokeColor(HexColor(border or color))
        c.setLineWidth(stroke)
        c.roundRect(x, 1273 - y - h, w, h, radius, stroke=bool(border), fill=1)

    def stack(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        parts: list[tuple[float, str]],
        radius: float = 4,
    ) -> None:
        c = self.canvas
        c.saveState()
        path = c.beginPath()
        path.roundRect(x, 1273 - y - h, w, h, radius)
        c.clipPath(path, stroke=0, fill=0)
        current = x
        for fraction, color in parts:
            width = w * fraction
            self.box(current, y, width, h, color)
            current += width
        c.restoreState()

    def line(
        self,
        x: float,
        y: float,
        xx: float,
        yy: float,
        color: str = LINE,
        width: float = 1,
        dash: Sequence[float] | None = None,
    ) -> None:
        c = self.canvas
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(width)
        c.setDash(dash or [])
        c.line(x, 1273 - y, xx, 1273 - yy)
        c.setDash([])

    def dot(
        self,
        x: float,
        y: float,
        r: float = 6,
        color: str = MUTED,
        open: bool = False,
    ) -> None:
        c = self.canvas
        c.setStrokeColor(HexColor(color))
        c.setFillColor(HexColor("#FFFFFF" if open else color))
        c.setLineWidth(3 if open else 0)
        c.circle(x, 1273 - y, r, stroke=int(open), fill=1)


def chip(p: Pen, label: str, x: float, y: float) -> None:
    w = pdfmetrics.stringWidth(label, "IB", 11) + 12
    p.box(x, y, w, 17, "#E9EDF1", 4)
    p.text(label, x + 6, y + 1, w - 12, 11, True, "#3D4550", maxh=15)


def missing(p: Pen, what: str, x: float, y: float, w: float = 370) -> None:
    p.text("[ontbreekt: " + what + "]", x, y, w, 12, color=MUTED, maxh=44)


def fmt(v: float, n: int = 1) -> str:
    return number(v, n).rstrip("0").rstrip(",") if n else number(v, 0)


def signed(v: float, n: int = 0) -> str:
    return ("+" if v > 0 else "") + number(v * 100, n).replace("-", "−") + "%"


def compact_number(value: float) -> str:
    for scale, label in ((1e9, "mrd"), (1e6, "mln"), (1e3, "k")):
        if abs(value) >= scale:
            return fmt(value / scale, 1) + label
    return number(value, 1)


def compact_date(s: str, year: bool = False) -> str:
    d = date.fromisoformat(s[:10])
    return str(d.day) + " " + _MONTHS[d.month - 1] + (" " + str(d.year) if year else "")


def month(s: str) -> str:
    d = date.fromisoformat(s[:10])
    return _MONTHS[d.month - 1] + " '" + str(d.year)[2:]


def limits(values: list[float], padding: float = 0.1) -> tuple[float, float]:
    lo, hi = min(values), max(values)
    span = max(hi - lo, abs(hi) * 0.1, 1e-6)
    rough = span / 8
    power = 10 ** math.floor(math.log10(rough))
    step = next(x * power for x in (1, 2, 5, 10) if x * power >= rough)
    return math.floor((lo - span * padding) / step) * step, math.ceil(
        (hi + span * padding) / step
    ) * step


def _tagged(value: Data | None, what: str) -> str:
    """Oordeeltekst met haar bronnummers, of de lacune."""
    if not value:
        return "[ontbreekt: " + what + "]"
    return str(value["text"]) + (
        " " + citation_text(value["source_refs"]) if value.get("source_refs") else ""
    )


def draw(c: Any, data: Data, source_page: int) -> str:
    """Teken pagina 1; geeft de getekende F/M/O-legendaregel terug."""
    d = dict(data["cover"], currency_symbol=get_currency_symbol(data["currency_code"]))
    c.saveState()
    c.scale(A4[0] / 900, A4[1] / 1273)
    p = Pen(c)
    _header(d, data, p)
    _tiles(d, p)
    _zones(d, p)
    for key in ("valuation", "business", "outcomes", "switches"):
        p.box(*PANELS[key], radius=10, border=LINE)
    p.text("Prijs: wat betaal je, wat krijg je?", 57, 430, 370, 16, True, maxh=22)
    _price(d, p)
    _judgment(d, p)
    _outcomes(d, p)
    _limits(d, p)
    cashflow_top = max(1162, _event(d, p) + 8)
    p.text(
        "Kasstroombasis: " + d["cashflow_definition"],
        40,
        cashflow_top,
        820,
        12,
        color=MUTED,
        maxh=min(48, 1218 - cashflow_top),
    )
    p.line(40, 1222, 860, 1222)
    legend = (
        "F feit · M model · O oordeel · bronnen: "
        + d.get("source_caption", "p. 5")
        + " · details p. 2–5"
    )
    p.text(legend, 40, 1233, 800, 12, color=MUTED, maxh=30)
    p.text("1", 844, 1233, 16, 12, color=MUTED, maxh=18, align=2)
    c.restoreState()
    return str(legend)


def _header(d: Data, data: Data, p: Pen) -> None:
    company, ticker = data["company"], data["ticker"]
    title = f'<b>{escape(company)}</b> <font color="#5B6470">· {escape(ticker)}</font>'
    title_width = pdfmetrics.stringWidth(company, "IB", 28) + pdfmetrics.stringWidth(
        " · " + ticker, "I", 28
    )
    size = 28.0 if title_width <= 600 else 14.0
    if size == 14 and p.text(title, 40, 34, 600, size, maxh=200, markup=True, measure=True) > 36:
        size = 11.4
    title_top = 38 if size == 11.4 else 34
    title_height = p.text(title, 40, title_top, 600, size, maxh=42, markup=True)
    price = d["price_label"]
    if pdfmetrics.stringWidth(price, "IB", 28) > 180:
        price = d["currency_symbol"] + compact_number(d["price"])
    p.text(price, 680, 34, 180, 28, True, maxh=36, align=2)
    note_top = max(74, title_top + title_height + 4)
    p.text(d["header_line"], 40, note_top, 560, 13, color=MUTED, maxh=18)
    note = d["quote_note"] + " " + citation_text(d.get("price_refs", []))
    p.text(note, 600, note_top, 260, 13, color=MUTED, maxh=18, align=2)
    p.line(40, 99, 860, 99, INK, 2)


def _tiles(d: Data, p: Pen) -> None:
    """Advies (O) en drie modeltegels (M): waarde, of de opgeslagen status met reden."""
    p.box(*PANELS["advice"], color=INK, radius=10)
    herkomst = d.get("advice_provenance", "O")
    p.text("ADVIES · " + herkomst, 56, 128, 200, 12, True, "#C9D3DE", maxh=16)
    # Een lang handelingslabel (ONVOLDOENDE BASIS) mag over twee regels.
    height = p.text(d["action_label"], 56, 146, 200, 22, True, "#FFFFFF", maxh=54)
    p.text(d["advice_note"], 56, 150 + height, 200, 12, color="#E3E8EE", maxh=78 - height)
    for key, tile in zip(("return", "quality", "price"), d["tiles"], strict=True):
        x, y, w, h = PANELS[key]
        p.box(x, y, w, h, radius=10, border=LINE)
        p.text(tile["label"], x + 14, y + 12, w - 50, 13, "semi", color=MUTED, maxh=18)
        chip(p, "M", x + w - 32, y + 13)
        if tile["value"] is not None:
            p.text(tile["value"], x + 14, y + 31, w - 28, 28, True, maxh=36)
            p.text(tile["note"], x + 14, y + 70, w - 28, 12, color=MUTED, maxh=34)
        else:
            p.text(tile["status"], x + 14, y + 33, w - 28, 12, color=MUTED, maxh=72)


def _zones(d: Data, p: Pen) -> None:
    """De theoretische prijsgrenzen uit de run; de actuele modelzone staat apart (tegel)."""
    p.text("Waar staat de koers?", 40, 246, 165, 16, True, maxh=22)
    chip(p, "M", 211, 249)
    z = d["zones"]
    buy, sell, cur, sym = z["buy"], z["sell"], d["price"], d["currency_symbol"]
    two = buy is not None and sell is not None and 0 < buy < sell and not z["equal"]
    one = buy is not None and buy > 0 and z["equal"]
    r = d.get("price_range")
    extremes = [r["low"], r["high"]] if r else []
    if two or one:
        if z.get("distance_label"):
            p.text(z["distance_label"], 430, 248, 430, 13, color="#3D4550", maxh=18, align=2)
        lo, hi = limits([cur, buy] + ([sell] if two else []) + extremes)

        def xx(v: float) -> float:
            return 40 + 820 * (v - lo) / (hi - lo)

        a = xx(buy)
        b = xx(sell) if two else a
        p.box(40, 304, a - 40, 38, BUY, 6)
        p.box(a - 6, 304, 6, 38, BUY)
        if two:
            p.box(a, 304, b - a, 38, HOLD)
        p.box(b, 304, 860 - b, 38, SELL, 6)
        p.box(b, 304, 6, 38, SELL)
        if a - 40 > 65:
            p.text("KOPEN", 43, 308, a - 46, 13, True, "#FFFFFF", maxh=17, align=1)
            p.text(
                "t/m " + sym + fmt(buy, 2), 43, 324, a - 46, 12, color="#FFFFFF", maxh=16, align=1
            )
        if two and b - a > 65:
            p.text("HOUDEN", a + 3, 308, b - a - 6, 13, True, INK, maxh=17, align=1)
        if 860 - b > 120:
            p.text("VERKOPEN", b + 16, 308, 844 - b, 13, True, SELL_TEXT, maxh=18)
            p.text(
                "boven " + sym + fmt(sell if two else buy, 2),
                b + 16,
                324,
                844 - b,
                12,
                color=SELL_TEXT,
                maxh=16,
            )
        p.line(xx(cur), 294, xx(cur), 352, INK, 3)
        # Op de grens hoort de koers bij KOPEN.
        zone = "KOPEN" if cur <= buy else ("HOUDEN" if two and cur <= sell else "VERKOPEN")
        p.text(
            "nu " + sym + number(cur, 2) + " · " + zone,
            max(40, min(xx(cur) - 90, 680)),
            274,
            180,
            13,
            True,
            maxh=18,
            align=1,
        )
    else:
        p.box(40, 304, 820, 38, HOLD, 6)
        p.text(z["note"], 56, 307, 788, 12, maxh=32)
    if r:
        # Het bereik deelt de schaal van de prijsgrenzen; zonder grenzen een eigen schaal.
        if not (two or one):
            lo, hi = limits([r["low"], r["high"], cur])
        left, right = (
            40 + 820 * (r["low"] - lo) / (hi - lo),
            40 + 820 * (r["high"] - lo) / (hi - lo),
        )
        p.line(left, 365, right, 365, "#8C96A3", 6)
        p.dot(left, 365, 6, "#8C96A3", True)
        p.dot(right, 365, 6, "#8C96A3", True)
        p.text(r["low_label"], 40, 378, 265, 12, color=MUTED, maxh=17)
        p.text(r["label"], 310, 378, 280, 12, color=MUTED, maxh=17, align=1)
        p.text(r["high_label"], 595, 378, 265, 12, color=MUTED, maxh=17, align=2)
    else:
        missing(p, "koersbereik laatste 12 maanden", 100, 378, 660)


def _price(d: Data, p: Pen) -> None:
    m = d["multiple"]
    if m.get("value") is not None:
        p.text(fmt(m["value"]) + "×", 57, 470, 130, 22, True, maxh=29)
        p.text(m["label"], 57, 499, 144, 12, color=MUTED, maxh=30)
    else:
        p.text("EV/EBITDA bij P0: " + m["reason"], 57, 470, 150, 11, color=MUTED, maxh=66)
    _payout(d["payout"], p)
    p.text(
        "Is de waardering hoog? Tegenover eigen historie (EV/EBITDA)",
        57,
        560,
        370,
        12,
        "semi",
        MUTED,
        maxh=17,
    )
    rows = d.get("multiple_points", [])
    if rows:
        lo, hi = limits([r["value"] for r in rows], 0.2)

        def xx(val: float) -> float:
            return float(57 + 370 * (val - lo) / (hi - lo))

        p.line(57, 600, 427, 600, "#E3E7EB", 4)
        markers = [
            {
                "x": xx(row["value"]),
                "label": row["label"] + " " + fmt(row["value"]) + "×",
                "current": row["kind"] == "current",
                "lane": 1 if row["kind"] == "current" or i % 2 == 0 else -1,
            }
            for i, row in enumerate(rows)
        ]
        for marker in label_positions(markers, 57, 427, 600, 11):
            x, now = marker["x"], marker["current"]
            top = 610 if marker["lane"] == 1 else 578
            middle = marker["left"] + marker["width"] / 2
            if abs(middle - x) > 4:
                p.line(x, 600, middle, top if marker["lane"] == 1 else top + 14, MUTED)
            p.dot(x, 600, 10 if now else 6, INK if now else "#8C96A3")
            p.text(
                marker["label"],
                marker["left"],
                top,
                marker["width"],
                11,
                now,
                INK if now else MUTED,
                maxh=16,
                align=1,
            )
    else:
        missing(p, "vergelijkbare eigen historie", 57, 590)
    p.text(
        "Verwacht rendement tegenover jouw grenzen · % per jaar",
        57,
        628,
        370,
        12,
        "semi",
        MUTED,
        maxh=17,
    )
    _return_zone(d, p, 648)
    p.canvas.setDash([4, 3])
    p.box(57, 726, 370, 56, radius=8, border="#AEB6BF")
    p.canvas.setDash([])
    p.text(d["peer_text"], 67, 732, 350, 11, color=MUTED, maxh=16)
    p.text(d["fact_text"], 67, 750, 350, 11, maxh=28)


def _payout(r: Data, p: Pen) -> None:
    """Netto uitkeringsrendement uit de run; negatieve netto inkoop met teken, zonder stapel."""
    p.text("Netto uitkeringsrendement", 217, 466, 210, 12, "semi", MUTED, maxh=17)
    refs = citation_text(r.get("source_refs", []))
    if r["total"] is None:
        p.text(r["reason"] + (" " + refs if refs else ""), 217, 484, 210, 11, color=MUTED, maxh=56)
        return
    p.text(r["total_label"], 217, 482, 120, 22, True, maxh=29)
    p.text(
        r["period"] + " · " + r["basis"] + (" " + refs if refs else ""),
        217,
        509,
        210,
        11,
        color=MUTED,
        maxh=16,
    )
    dividend, buyback = r["dividend"], r["buyback"]
    parts = [
        "dividend " + (signed(dividend, 1) if dividend is not None else str(r["dividend_reason"])),
        "netto inkoop " + (signed(buyback, 1) if buyback is not None else str(r["buyback_reason"])),
    ]
    if (
        dividend is not None
        and buyback is not None
        and dividend >= 0
        and buyback >= 0
        and (dividend + buyback > 0)
    ):
        width = 200
        split = width * dividend / (dividend + buyback)
        p.stack(217, 525, width, 12, [(split / width, "#2F5D8A"), (1 - split / width, "#7FA3C8")])
    p.text(" · ".join(parts), 217, 540, 210, 10, maxh=14)


def _return_zone(d: Data, p: Pen, y: float) -> None:
    r, h, q = d["returns"]["r"], d["hold_floor"], d["required_return"]
    if r is None:
        p.text("Gewogen IRR: " + d["returns"]["reason"], 57, y + 18, 370, 12, color=MUTED, maxh=50)
        return
    low_edge = h if h is not None else q
    gap = max(q - low_edge, 0.01)
    lo = min(low_edge - gap, r - gap * 0.15)
    hi = max(q + gap * 2 / 3, r + gap * 0.15)

    def xx(v: float) -> float:
        return float(57 + 370 * (v - lo) / (hi - lo))

    span = hi - lo
    p.stack(
        57,
        y + 22,
        370,
        30,
        [((low_edge - lo) / span, SELL), ((q - low_edge) / span, HOLD), ((hi - q) / span, BUY)],
        6,
    )
    zones = [(lo, low_edge, SELL, "VERKOPEN < " + pct(low_edge))]
    if h is not None and q > h:
        zones.append((h, q, HOLD, "HOUDEN"))
    zones.append((q, hi, BUY, "KOPEN ≥ " + pct(q)))
    for a, b, color, text in zones:
        x, w = xx(a), xx(b) - xx(a)
        if w > pdfmetrics.stringWidth(text, "IB", 12) + 8:
            fg = "#FFFFFF" if color == BUY else SELL_TEXT if color == SELL else INK
            p.text(text, x + 4, y + 29, w - 8, 12, True, fg, maxh=17, align=1)
    p.line(xx(r), y + 14, xx(r), y + 60, INK, 3)
    p.text(
        "gewogen IRR " + pct(r), max(57, min(xx(r) - 70, 287)), y, 140, 12, True, maxh=17, align=1
    )


def _judgment(d: Data, p: Pen) -> None:
    """Oordeel (O) naast de modelzone (M): de these bij een afwijkend advies en de
    gevoeligheden die de modelzone omslaan."""
    x, top, w, h = PANELS["business"]
    left, width, bottom = x + 17, w - 34, top + h - 12
    p.text("Advies en modelzone", left, top + 16, width - 40, 16, True, maxh=22)
    y = float(top + 46)
    y += (
        p.text(
            "Advies "
            + d["action_label"]
            + f" ({d.get('advice_provenance', 'O')}) · modelzone "
            + d["modelzone_label"]
            + " (M)",
            left,
            y,
            width,
            12,
            True,
            maxh=46,
        )
        + 6
    )
    if d["these"]:
        y += (
            p.text(
                "Waarom het advies afwijkt (these, O): " + _tagged(d["these"], "these"),
                left,
                y,
                width,
                11,
                maxh=max(14.0, bottom - y - 60),
            )
            + 8
        )
    p.text("Gevoeligheden (M)", left, y, width, 12, "semi", MUTED, maxh=17)
    y += 20
    rows = d["sensitivities"]
    if not rows:
        y += p.text(
            "[ontbreekt: gevoeligheden in de run]", left, y, width, 11, color=MUTED, maxh=17
        )
    texts = [
        (
            row["name"] + ": " + row["zone_label"] + " · geen zoneomslag"
            if row["zone"] is None
            else row["name"]
            + " ("
            + row["assumption"]
            + "): gewogen IRR "
            + row["irr_label"]
            + " → modelzone "
            + row["zone"]
            + (" · andere zone" if row["flip"] else ""),
            bool(row["flip"]),
        )
        for row in rows
    ]
    # De aanname noemt de scenario's; past de lijst niet op 11 pt, dan een kleinere maat.
    for size in (11, 10, 9):
        need = sum(
            p.text(text, left, 0, width, size, flip, maxh=2000, measure=True) + 4
            for text, flip in texts
        )
        if y + need <= bottom:
            break
    for text, flip in texts:
        y += p.text(text, left, y, width, size, flip, maxh=max(14.0, bottom - y)) + 4
    if y > bottom:
        raise ValueError("Voorpagina: tekst te lang voor vast handoff-vak: advies en modelzone")


def _outcomes(d: Data, p: Pen) -> None:
    p.text("Gewogen horizon-IRR per scenario", 57, 829, 330, 16, True, maxh=22)
    chip(p, "M", 403, 831)
    rows = [r for r in d["scenarios"] if r["irr"] is not None]
    values = [0.0, d["required_return"]] + [r["irr"] for r in rows]
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1.0

    def xx(v: float) -> float:
        return float(161 + 170 * (v - lo) / span)

    for i, r in enumerate(d["scenarios"]):
        y = 862 + i * 26
        weight = "" if r["weight"] is None else " " + pct(r["weight"], 0)
        p.text(r["label"] + weight, 57, y, 100, 12, maxh=17)
        if r["irr"] is not None:
            end, zero = xx(r["irr"]), xx(0)
            p.box(min(end, zero), y + 2, max(1.0, abs(end - zero)), 14, PALETTE[r["kind"]], 3)
        p.text(r["irr_label"], 339, y, 87, 12, True, maxh=30)
    p.line(xx(d["required_return"]), 856, xx(d["required_return"]), 970, BLUE, 2)
    p.text(
        "blauw: q " + pct(d["required_return"]) + " · % per jaar",
        57,
        995,
        360,
        12,
        color=MUTED,
        maxh=17,
    )


def _limits(d: Data, p: Pen) -> None:
    p.text("Grenzen uit de run", 475, 829, 300, 16, True, maxh=22)
    chip(p, "M", 803, 831)
    y = 860.0
    for row in d["limits"]:
        y += (
            p.text(
                "<b>" + escape(row["label"]) + "</b> · " + escape(row["text"]),
                475,
                y,
                370,
                11,
                maxh=40,
                markup=True,
            )
            + 6
        )
    if y > 1012:
        raise ValueError("Voorpagina: tekst te lang voor vast handoff-vak: grenzen")


def _event(d: Data, p: Pen) -> float:
    entries = [
        (56, "Kans: " + _tagged(d.get("kans"), "kans")),
        (456, "Risico: " + _tagged(d.get("risico"), "risico")),
    ]
    size = 11.4
    height = max(p.text(text, x, 0, 388, size, maxh=1000, measure=True) for x, text in entries)
    leading = size * 1.2 if height <= 79 else size
    height *= leading / (size * 1.2)
    if height > 103:
        return _stacked_event(p, [text for _, text in entries], size)
    top = max(1054, min(1078, 1157 - height))
    heading = min(1051, top - 21)
    panel_top = min(1039, heading - 7)
    bottom = max(1142, top + height + 5)
    p.box(40, panel_top, 820, bottom - panel_top, color=PANEL, radius=10)
    p.text("Kansen en risico's", 56, heading, 300, 16, True, maxh=23)
    chip(p, "O", 230, heading + 2)
    for x, text in entries:
        p.text(text, x, top, 388, size, maxh=1157 - top, leading=leading)
    return bottom


def _stacked_event(p: Pen, entries: list[str], size: float) -> float:
    # Brede woorden krijgen de volle breedte als de twee kolommen te veel regels vragen.
    heights = [
        p.text(text, 56, 0, 788, size, leading=size, maxh=1000, measure=True) for text in entries
    ]
    top = 1050.0
    bottom = top + sum(heights) + 9
    p.box(40, 1026, 820, bottom - 1026, color=PANEL, radius=10)
    p.text("Kansen en risico's", 56, 1029, 300, 16, True, maxh=23)
    chip(p, "O", 230, 1031)
    for text, height in zip(entries, heights, strict=True):
        p.text(text, 56, top, 788, size, leading=size, maxh=height)
        top += height + 4
    return bottom
