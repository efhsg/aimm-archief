"""Pagina 2, prijs en kwaliteit: letterlijke 794 × 1123-handoff uit voorbereide waarden.

Geport uit aandeel 3.57.2: business_layout.py (draw, fan, ladder, mini, pack); business_page.py
exporteert alleen deze draw.
"""

# ruff: noqa: PLR0912, PLR0913, PLR0915, PLR0917, RUF001, RUF002 — letterlijke handoffgeometrie met Nederlandse typografie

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
    glyph_width,
    meld_opmaak,
    stringWidth,
)
from aimm.report.fonts import register_fonts

type Data = dict[str, Any]

INK = "#1b2430"
SECOND = "#3d4652"
MUTED = "#5b6573"
LINE = "#d9dee5"
AXIS = "#8a939f"
PALE = "#f3f5f8"
GLYPHS = "−→≈≥≤"
COLORS = SCENARIO_COLORS
TEXT_COLORS = SCENARIO_TEXT
SHORT = {"negatief": "Neg", "tegenvaller": "Teg", "basis": "Basis", "positief": "Pos"}


def fmt(v: float, decimals: int = 1) -> str:
    return f"{v:.{decimals}f}".replace(".", ",").replace("-", "−")


def trim(v: float, decimals: int = 1) -> str:
    return fmt(v, decimals).rstrip("0").rstrip(",") if decimals else fmt(v, 0)


def signed(v: float, decimals: int = 1) -> str:
    return ("+" if v > 0 else "") + fmt(v * 100, decimals)


class Pen:
    def __init__(self, c: Any) -> None:
        self.c = c

    def text(
        self,
        s: Any,
        x: float,
        y: float,
        w: float,
        size: float = 11,
        bold: bool = False,
        color: str = INK,
        leading: float | None = None,
        maxh: float = 30,
        align: int = 0,
        markup: bool = False,
        measure: bool = False,
    ) -> float:
        s = str(s)
        content = s if markup else escape(s)
        content = re.sub(
            "[" + GLYPHS + "]", lambda m: '<font name="D">' + m[0] + "</font>", content
        )
        p = Paragraph(
            content,
            ParagraphStyle(
                "p2",
                fontName="CB" if bold else "C",
                fontSize=size,
                leading=leading or size * 1.4,
                textColor=HexColor(color),
                alignment=align,
            ),
        )
        fitted, h = fit_paragraph(p, w, maxh if measure else min(maxh, 1123 - y))
        if not measure and fitted is not p:
            meld_opmaak(self.c, "ingekort", p.getPlainText())
        p = fitted
        if not measure and h > 0:
            p.drawOn(self.c, x, 1123 - y - h)
        return float(h)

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
        c = self.c
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(width)
        c.setDash(dash or [])
        c.line(x, 1123 - y, xx, 1123 - yy)
        c.setDash([])

    def box(self, x: float, y: float, w: float, h: float, color: str = PALE, r: float = 0) -> None:
        c = self.c
        c.setFillColor(HexColor(color))
        c.roundRect(x, 1123 - y - h, w, h, r, fill=1, stroke=0)

    def dot(self, x: float, y: float, r: float, color: str, open: bool = False) -> None:
        c = self.c
        c.setFillColor(HexColor("#ffffff" if open else color))
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(1.5)
        c.circle(x, 1123 - y, r, fill=1, stroke=int(open))

    def label(
        self,
        s: str,
        x: float,
        y: float,
        left: float,
        right: float,
        size: float = 10,
        bold: bool = False,
        color: str = MUTED,
    ) -> None:
        w = glyph_width(s, "CB" if bold else "C", size, GLYPHS) + 3
        self.text(s, max(left, min(x - w / 2, right - w)), y, w, size, bold, color, maxh=size * 1.5)


def pack(
    points: list[tuple[float, Any]],
    low: float,
    high: float,
    gap: float = 4,
    melding: tuple[Any, str] | None = None,
) -> list[list[Any]]:
    """Pack label positions only; values and point locations never move. Passen de labels
    niet, dan staan ze volledig binnen [low, high], met overlap en een opmaakregel."""
    result = sorted(points, key=lambda a: a[0])
    out: list[list[Any]] = []
    for y, label in result:
        out.append([max(low, y, out[-1][0] + gap if out else low), label])
    if out and out[-1][0] > high:
        out[-1][0] = high
        for i in range(len(out) - 2, -1, -1):
            out[i][0] = min(out[i][0], out[i + 1][0] - gap)
    if out and out[0][0] < low:
        if melding is not None:
            meld_opmaak(melding[0], "grafieklabels met overlap", melding[1])
        for item in out:
            item[0] = max(item[0], low)
    return out


def mini(p: Pen, d: Data, x: float, y: float, w: float) -> None:
    values: list[float] = [
        v for v in (d.get(k) for k in ("market", "norm", "basis", "history")) if v is not None
    ]
    if not values:
        return
    low = min(-0.02, *values)
    high = max(0.04, *values) + 0.01

    def xx(v: float) -> float:
        return x + (v - low) / (high - low) * w

    p.line(x, y + 16, x + w, y + 16, AXIS)
    if low <= 0 <= high:
        p.line(xx(0), y + 12, xx(0), y + 21, AXIS)
    n = d.get("norm")
    if n is not None:
        q = xx(n)
        p.line(q, y, q, y + 22, "#1f3f73", 2, [3, 2])
        p.label("norm " + signed(n), q + 32, y - 3, x, x + w, 9, True, "#1f3f73")
    markers: list[tuple[float, str, float, str]] = []
    for key, label, color in [
        ("market", "markt", MUTED),
        ("basis", "Basis", "#3a6fae"),
        ("history", "historie", MUTED),
    ]:
        v = d.get(key)
        if v is None:
            continue
        q = xx(v)
        p.dot(
            q,
            y + 16,
            4.5 if key == "basis" else 4,
            COLORS["basis"] if key == "basis" else AXIS,
            key == "market",
        )
        s = label + " " + signed(v, 1 if key == "basis" else 0)
        width = glyph_width(s, "C", 9, GLYPHS) + 2
        markers.append((q, s, width, color))
    # Reference keeps norm above and the other three labels below. Pack their
    # horizontal boxes so near/equal values cannot print over one another.
    occupied: list[list[Any]] = []
    for q, s, width, color in sorted(markers):
        left = max(x, min(q - width / 2, x + w - width))
        if occupied:
            left = max(left, occupied[-1][1] + 5)
        occupied.append([left, left + width, s, color])
    if occupied and occupied[-1][1] > x + w:
        delta = occupied[-1][1] - (x + w)
        for row in occupied:
            row[0] -= delta
            row[1] -= delta
    for left, right, s, color in occupied:
        p.text(s, left, y + 23, right - left, 9, color=color, maxh=14)


def _unavailable(reason: str) -> str:
    """Behoud de voorbereide zin met oorzaak."""
    return reason if reason.startswith("Nog geen ") else "Niet beschikbaar: " + reason


def fan(p: Pen, d: Data, x: float, y: float, w: float) -> float:
    p.text(d["title"], x, y, w, 8 if d.get("cashbasis") else 12, True, maxh=24)
    history = d.get("history", [])
    ends = d.get("ends", [])
    guide = d.get("guidance")
    if not ends and (not history or not d.get("cashbasis")):
        used = p.text(
            _unavailable(d.get("reason", "vergelijkbare historie of modelreeks ontbreekt.")),
            x,
            y + 28,
            w,
            11,
            color=MUTED,
            maxh=120,
        )
        return 28 + used + 8
    if not ends and d.get("cashbasis"):
        p.text(d["reason"], x + w / 2, y + 50, w / 2, 8, color=MUTED, maxh=60)
    scale = w / 245
    top = y + (28 if d.get("cashbasis") else 20)
    vals = (
        [r["value"] for r in history]
        + [r["value"] for r in ends]
        + ([guide["value"]] if guide else [])
    )
    # One scale for observations, guidance and scenarios. Reference reserves
    # the same generous whitespace above the fan and room for the axis below.
    lo, hi = min(vals), max(vals)
    span = max(hi - lo, abs(hi) * 0.05, 1e-8)
    # Nice limits enclose every value; no data are clipped or moved.
    step = 10 ** math.floor(math.log10(span)) * 0.2
    lo = math.floor((lo - span * 0.05) / step) * step
    hi = math.ceil((hi + span * 0.05) / step) * step

    def yy(v: float) -> float:
        return float(top + (100 - (v - lo) / (hi - lo) * 85) * scale)

    def xx(v: float) -> float:
        return x + v * scale

    p.line(xx(20), top + 100 * scale, xx(240), top + 100 * scale, LINE)
    rows = history  # het schema levert alleen de getoonde jaren, elk met zijn bronnummers
    xs = [30 + 80 * i / max(1, len(rows) - 1) for i in range(len(rows))]
    for a, b, xa, xb in zip(rows, rows[1:], xs, xs[1:], strict=False):
        p.line(xx(xa), yy(a["value"]), xx(xb), yy(b["value"]), AXIS, 2 * scale)
    for r, q in zip(rows, xs, strict=False):
        p.dot(xx(q), yy(r["value"]), 2.5 * scale, AXIS)
    startx: float | None = None
    startv = 0.0
    if rows:
        for i, (r, q) in enumerate(zip(rows, xs, strict=False)):
            refs = "".join(f" [{n}]" for n in r.get("source_refs", []))
            # Eindpunten boven hun punt met jaartal; een middenpunt eronder, zodat het niet
            # over de labels van de eindpunten valt.
            end = i in (0, len(rows) - 1)
            ly = yy(r["value"]) + (-15 if end else 5) * scale
            p.label(fmt(r["value"]) + refs, xx(q), ly, x, x + w, 8 * scale)
            if end:
                p.label(r["label"], xx(q), top + 106 * scale, x, x + w, 8 * scale)
        startx, startv = xs[-1], rows[-1]["value"]
    else:
        # AIMM: scenariopaden zonder snapshothistorie; de lacune staat waar de historie hoort.
        p.text(
            d.get("history_reason", ""),
            xx(20),
            top + 8 * scale,
            120 * scale,
            8 * scale,
            color=MUTED,
            maxh=40 * scale,
        )
    if guide:
        p.dot(xx(150), yy(guide["value"]), 3.5 * scale, AXIS, True)
        p.label(guide["label"], xx(150), top + 106 * scale, x, x + w, 8 * scale)
        gy = yy(guide["value"]) - 15 * scale if guide.get("fan_anchor") else top + 78 * scale
        p.label(guide.get("prefix", "≈") + trim(guide["value"]), xx(150), gy, x, x + w, 8 * scale)
        if guide.get("fan_anchor"):
            startx, startv = 150, guide["value"]
    for row in ends:
        kind = row["kind"]
        if startx is not None:
            p.line(
                xx(startx),
                yy(startv),
                xx(205),
                yy(row["value"]),
                COLORS[kind],
                1.6 * scale if kind == "basis" else scale,
                None if kind == "basis" else [3 * scale, 2 * scale],
            )
        p.dot(xx(205), yy(row["value"]), (4 if kind == "basis" else 3.5) * scale, COLORS[kind])
    packed = pack(
        [(yy(r["value"]), r) for r in ends],
        top + 8,
        top + 98 * scale,
        11 * scale,
        (p.c, " · ".join(fmt(r["value"]) for r in ends)),
    )
    for ly, r in packed:
        if abs(ly - yy(r["value"])) > 2:
            p.line(xx(209), yy(r["value"]), xx(212), ly, TEXT_COLORS[r["kind"]], 0.5)
        p.text(
            fmt(r["value"]),
            xx(212),
            ly - 6 * scale,
            32 * scale,
            8 * scale,
            r["kind"] == "basis",
            TEXT_COLORS[r["kind"]],
            maxh=12 * scale,
        )
    p.label(d["end_label"], xx(205), top + 106 * scale, x, x + w, 8 * scale)
    return 192


def ladder(p: Pen, d: Data, y: float) -> None:
    values = [
        v
        for v in (d.get("current"), d.get("norm"), (d.get("peak") or {}).get("value"))
        if v is not None
    ]
    values += [r["value"] for r in d.get("scenarios", [])] + d.get("history", [])
    if not values:
        if not d.get("note"):
            p.text(
                _unavailable(d.get("reason", "vergelijkbare waarderingsmaatstaf ontbreekt.")),
                44,
                y + 35,
                706,
                11,
                color=MUTED,
                maxh=45,
            )
        return
    low, high = math.floor(min(values) - 1), math.ceil(max(values) + 1)

    def xx(v: float) -> float:
        return float(44 + (v - low) / (high - low) * 706)

    hist = d.get("history")
    if hist:
        a, b = map(xx, hist)
        p.box(a, y + 44, b - a, 22, "#e6e9ee", 3)
        p.label(
            "historie " + trim(hist[0]) + "–" + trim(hist[1]) + "×",
            (a + b) / 2,
            y + 47,
            44,
            750,
            color=SECOND,
        )
    p.line(44, y + 66, 750, y + 66, AXIS)
    for key, color, dash in [("current", INK, None), ("norm", "#a3470d", [5, 4])]:
        v = d.get(key)
        if v is None:
            continue
        q = xx(v)
        p.line(q, y + 16, q, y + 66, color, 2, dash)
        if key == "current":
            label = (
                "nu "
                + fmt(v)
                + "×"
                + (
                    " → ±" + fmt(d["constant_return"] * 100, 0) + "% p.j."
                    if d.get("constant_return") is not None
                    else ""
                )
            )
        else:
            label = "norm " + fmt(v) + "×"
        # Shift to a second label lane only if the two actual boxes collide.
        top = y
        if key == "norm" and d.get("current") is not None and abs(q - xx(d["current"])) < 155:
            top = y + 19
        p.label(label, q, top, 44, 750, 11, True, color)
    peak = d.get("peak")
    if peak:
        q = xx(peak["value"])
        p.line(q, y + 34, q, y + 66, AXIS)
        p.label("piek " + peak["label"] + " " + fmt(peak["value"]) + "×", q, y + 20, 44, 750, 10)
    labels = []
    for r in d.get("scenarios", []):
        q = xx(r["value"])
        kind = r["kind"]
        p.dot(q, y + 66, 5.5 if kind == "basis" else 4.5, COLORS[kind])
        labels.append((q, r))
    positions = pack(
        labels,
        60,
        734,
        85,
        (p.c, " · ".join(SHORT[r["kind"]] + " " + trim(r["value"]) for _, r in labels)),
    )
    for q, r in positions:
        p.label(
            SHORT[r["kind"]] + " " + trim(r["value"]),
            q,
            y + 75,
            44,
            750,
            10,
            r["kind"] == "basis",
            TEXT_COLORS[r["kind"]],
        )
    p.text(trim(low, 0) + "×", 44, y + 94, 80, 10, color=MUTED, maxh=16)
    p.text(trim(high, 0) + "×", 670, y + 94, 80, 10, color=MUTED, align=2, maxh=16)


def _amount_nbsp(match: re.Match[str]) -> str:
    return match[0].replace(" ", "&nbsp;")


def draw(c: Any, data: Data, source_page: int) -> None:
    register_fonts()
    d = data["business_page"]["price_quality_data"]
    c.saveState()
    c.scale(A4[0] / 794, A4[1] / 1123)
    p = Pen(c)
    rightw = stringWidth(d["dateline"], "C", 12) + 2
    heading, _, advice = d["header"].rpartition(" · advies ")
    advice = advice.removesuffix(" (p.1)")
    header = (
        f'{escape(heading)} · <font color="{INK}">advies {escape(advice)}</font> '
        '<font name="C">(p.1)</font>'
    )
    width = 706 - rightw - 12
    header_height = p.text(
        header, 44, 40, width, 13, True, MUTED, leading=15, maxh=1000, markup=True, measure=True
    )
    size, leading = (13, 15) if header_height <= 30 else (10.1, 10.5)
    header_height = p.text(
        header, 44, 40, width, size, True, MUTED, leading=leading, maxh=42, markup=True
    )
    p.text(d["dateline"], 750 - rightw, 40, rightw, 12, color=MUTED, leading=15, align=2, maxh=17)
    rule = max(62, 44 + header_height)
    p.line(44, rule, 750, rule, INK, 1.5)
    p.text(d["title"], 44, max(86, rule + 4), 706, 24, True, leading=28.8, maxh=58)
    p.text(d["subtitle"], 44, 150, 706, 13, color=SECOND, leading=18.2, maxh=37)
    xs = [44, 283.333, 522.667]
    w = 227.333
    for i, tile in enumerate(d["tiles"]):
        x = xs[i]
        p.box(x, 211, w, 159, PALE, 8)
        p.text(tile["label"], x + 16, 225, w - 32, 10, True, MUTED, maxh=15)
        if tile.get("value") is not None:
            p.text(
                tile["value"],
                x + 16,
                239,
                w - 32,
                28,
                True,
                INK if i == 0 else "#1f3f73",
                leading=30.8,
                maxh=32,
            )
        yy = 278.0
        for text in tile.get("lines", []):
            yy += p.text(text, x + 16, yy, w - 32, 11, color=SECOND, leading=15.4, maxh=63) + 5
        if i == 2:
            mini(p, d.get("growth", {}), x + 16, 317, w - 32)
    # CSS flex heading and unwrapped legend share the same baseline.
    p.text(d["quality_heading"], 44, 395, 340, 15, True, leading=18, maxh=54)
    labels = [("grijs = historie", MUTED)] + [
        (
            ("Tegenv." if r["kind"] == "tegenvaller" else SHORT[r["kind"]])
            + " "
            + trim(r["weight"] * 100, 0)
            + "%"
            + (" (centraal)" if r["kind"] == "basis" else ""),
            TEXT_COLORS[r["kind"]],
        )
        for r in d["scenarios"]
    ]
    widths = [stringWidth(s, "C" if i == 0 else "CB", 10) for i, (s, _) in enumerate(labels)]
    x = 750 - sum(widths) - 10 * (len(widths) - 1)
    for i, ((s, color), width) in enumerate(zip(labels, widths, strict=False)):
        p.text(s, x, 401, width + 1, 10, i > 0, color, maxh=15)
        x += width + 10
    chart_bottom = 444.0
    for i, chart in enumerate(d["charts"]):
        x = 44 + i * 365
        chart_height = fan(p, chart, x, 444, 341)
        end = 444 + chart_height
        note_height = p.text(
            chart.get("note", ""), x, end, 341, 11, color=SECOND, leading=15.4, maxh=62, markup=True
        )
        chart_bottom = max(
            chart_bottom, end + (max(55, note_height) if chart_height == 192 else note_height)
        )
    price_top = min(707, chart_bottom + 16)
    p.text("2 · Prijs: welke verkoopmultiple is nodig?", 44, price_top, 706, 15, True, maxh=22)
    valuation = d["valuation"]
    values = [valuation.get(k) for k in ("current", "norm", "peak")]
    has_values = (
        any(v is not None for v in values) or valuation.get("scenarios") or valuation.get("history")
    )
    if has_values:
        ladder(p, valuation, price_top + 28)
        note_top = price_top + 151
    else:
        note_top = price_top + 28
    note = valuation.get("note") or ("" if has_values else _unavailable(valuation["reason"]))
    note_height = p.text(note, 44, note_top, 706, 11, color=SECOND, leading=15.4, maxh=62)
    watch_top = (
        max(898 - (707 - price_top), note_top + note_height + 8)
        if has_values
        else note_top + note_height + 16
    )
    p.text("3 · Wat moet je volgen?", 44, watch_top, 706, 15, True, maxh=22)
    rows = d.get("watch", [])
    if rows and d.get("watch_note"):
        p.text(d["watch_note"], 300, watch_top + 4, 450, 10, color=MUTED, maxh=15, align=2)
    # AIMM: kleinere tabel dan de skill (10 in plaats van 11, 7,5 pt na schaling), zodat beide
    # modeldrempels en de zoneomslagen van p. 1 er samen in passen; DREMPEL is het breedst.
    starts = [44, 172, 332, 632]
    col_widths = [118, 150, 290, 118]
    for s, x, cw in zip(
        ("WANNEER", "WAT METEN", "DREMPEL", "GEVOLG"), starts, col_widths, strict=False
    ):
        if rows:
            p.text(s, x, watch_top + 24, cw, 10, True, MUTED, maxh=15)
            p.line(x, watch_top + 38, x + cw, watch_top + 38)
    y = watch_top + (44 if rows else 24)
    # Tot aan de voettekst: vijf rijen krijgen elk minstens één leesbare regel.
    einde = 1060 - (16 if d.get("watch_reason") else 0)
    for i, row in enumerate(rows):
        ruimte = max(0, (einde - y) / (len(rows) - i) - 4)
        heights = []
        for j, key in enumerate(("when", "measure", "threshold", "effect")):
            text = escape(row[key])
            chip = row.get("chip") if j == 3 else None
            if chip:
                if chip == "KOPEN":
                    fill, fg = "#dfeadf", "#24543a"
                elif chip == "VERKOPEN":
                    fill, fg = "#f6e0d3", "#7a2f06"
                else:
                    fill, fg = "#e6e9ee", SECOND
                cw = stringWidth(chip, "CB", 10) + 10
                p.box(starts[j], y - 1, cw, 13, fill, 6.5)
                p.text(chip, starts[j] + 5, y, cw - 10, 10, True, fg, leading=12, maxh=15)
                text = (
                    '<font color="'
                    + fg
                    + '">'
                    + ("&nbsp;" * (int(cw / 2.78) + 2))
                    + "</font>"
                    + text
                )
            # Keep currency amount and multiplier units on the same line.
            text = re.sub(r"([€$£]|EUR|USD|GBP)\s+([\d,.]+)(\s+(?:mrd|mln))?", _amount_nbsp, text)
            heights.append(
                p.text(
                    text,
                    starts[j],
                    y,
                    col_widths[j],
                    10,
                    j == 0,
                    leading=12,
                    maxh=min(38, ruimte),
                    markup=True,
                )
            )
        y += max(heights) + 4
        if i < len(rows) - 1:
            for x, cw in zip(starts, col_widths, strict=False):
                p.line(x, y - 3, x + cw, y - 3, "#eef0f3")
    if d.get("watch_reason") or not rows:
        # Zonder controlepunt blijft de lacune zichtbaar, ook onder statusregels.
        y += p.text(
            _unavailable(
                d.get("watch_reason") or "geen doorgerekende, meetbare adviesdrempel vastgelegd."
            ),
            44,
            y,
            706,
            11,
            color=MUTED,
            maxh=max(0, 1064 - y),
        )
    p.line(44, 1068, 750, 1068)
    p.text(
        d["footnote"].replace("{source_page}", str(source_page)),
        44,
        1074,
        681,
        9,
        color=MUTED,
        leading=13.05,
        maxh=52.3,
    )
    p.text("2", 738, 1074, 12, 11, color=MUTED, maxh=16)
    c.restoreState()
