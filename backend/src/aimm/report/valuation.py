"""Pagina 3, waardering: vier tegels, waarderingscurve en twee bewijskolommen.

Geport uit aandeel 3.57.2: confidence_layout.py (draw, _draw, _curve, place_curve_label);
confidence_page.py exporteert alleen deze draw.
"""

# ruff: noqa: PLR0912, PLR0913, PLR0915, PLR0917, RUF001 — letterlijke handoffgeometrie met Nederlandse typografie

import copy
import itertools
from typing import Any

from aimm.report.canvas import Drawing, axis_ticks, label_positions, label_width, scratch_canvas
from aimm.report.text import boundary_percentage, citation_text, display_date, meets_return
from aimm.report.text import compact_percentage as pct
from aimm.report.text import valuation_number as number

type Data = dict[str, Any]

INK = "#1d2a3a"
MUTED = "#59626e"
LINE = "#dfe3e8"
BLUE = "#306ca5"
ORANGE = "#b4501a"
NEUTRAL = "#f5f6f8"
GLYPHS = "−→←≈≥≤×½"
# AIMM: de tegels zijn hoger dan in de skill, zodat een opgeslagen status met reden past;
# het curvepaneel begint zoveel lager.
TILES = 32


class _CurveLabelError(Exception):
    """De labels hebben een legenda onder de curve nodig."""


def _horizon(years: float) -> str:
    return number(years, 0 if float(years).is_integer() else 1)


def _draw(c: Any, pdf: Data, source_page: int) -> None:
    spec = pdf["confidence_page"]
    v = spec["valuation_view"]
    p = Drawing(
        c, prefix="Pagina 3", ink=INK, glyphs=GLYPHS, radius=7, left_bound=30, right_bound=566
    )
    t = p.text
    r, q = spec["weighted_return"], spec["required_return"]
    # Zonder houdgrens valt HOUDEN weg: de grens ligt dan op q.
    h = q if spec["hold_floor"] is None else spec["hold_floor"]
    hold = "uit" if spec["hold_floor"] is None else pct(h)
    horizon = _horizon(v["horizon_years"])
    header_height = t(
        pdf["company"] + " · " + pdf["ticker"] + " · is het aandeel goedkoop?",
        30,
        25,
        290,
        9,
        True,
        maxh=33,
        min_size=7.5,
    )
    t(
        display_date(pdf["as_of"])
        + " · "
        + pdf["currency"]
        + number(spec["price"], 2)
        + " "
        + citation_text(pdf["cover"].get("price_refs", []))
        + " · horizon "
        + horizon
        + " jaar · norm "
        + pct(q)
        + " · houd "
        + hold,
        326,
        27,
        239,
        8.5,
        color=MUTED,
        maxh=22,
        align=2,
    )
    rule = max(49, 27 + header_height)
    p.line(30, rule, 565, rule)
    t(v.get("headline_provenance", "O") + " · " + v["headline"], 30, 61, 393, 18, True, maxh=43.2)
    t(v["subtitle"], 30, 112, 393, 10, color=MUTED, maxh=36)
    style = v["judgment_style"]
    p.box(433, 61, 132, 89, style["background"])
    t(spec["action"], 441, 70, 116, 10, True, style["color"], maxh=24, align=2)
    t(
        (boundary_percentage(r, (h, q), meets=meets_return) + " p.j.") if r is not None else "—",
        441,
        97,
        116,
        18,
        True,
        style["color"],
        maxh=22,
        align=2,
    )
    t("norm " + pct(q) + " · houd " + hold, 441, 122, 116, 8.5, color=MUTED, maxh=11, align=2)
    t(v["qualification"], 441, 135, 116, 8.5, color=MUTED, maxh=11, align=2)
    tiles = v["tiles"]
    width = (535 - 8 * (len(tiles) - 1)) / len(tiles)
    for i, row in enumerate(tiles):
        x = 30 + i * (width + 8)
        p.box(x, 160, width, 65 + TILES, NEUTRAL)
        t(
            row["label"] + " · " + row["provenance"],
            x + 8,
            162,
            width - 16,
            8.5,
            True,
            MUTED,
            maxh=20.4,
        )
        t(row["value"], x + 8, 182.4, width - 16, 17, True, maxh=21, min_size=9)
        t(row["sub"], x + 8, 203, width - 16, 8.5, color=MUTED, maxh=20.4 + TILES, min_size=7.5)
    curve_top = 238 + TILES
    curve_height = float(300 - TILES)
    if not v["curve"]["points"]:
        curve_height = 46 + t(
            _curve_summary(v),
            42,
            0,
            511,
            10,
            color=MUTED,
            maxh=2000,
            measure=True,
        )
        curve_height = min(300 - TILES, curve_height)
    p.box(30, curve_top, 535, curve_height, NEUTRAL)
    t(
        "F/M · Wat levert het op bij welke waardering over " + horizon + " jaar?",
        42,
        250 + TILES,
        400,
        11,
        True,
        maxh=14,
    )
    if v["curve"]["points"]:
        t("% per jaar", 455, 250 + TILES, 98, 8.5, color=MUTED, maxh=11, align=2)
    _curve(p, v, spec)
    evidence_top = curve_top + curve_height + 4
    evidence_height = 203 if any(v["evidence"].values()) else 100
    p.box(30, evidence_top, 535, evidence_height, border=LINE)
    t(
        "F/O · Waarom niet goedkoper, waarom niet duurder?",
        42,
        evidence_top + 12,
        511,
        11,
        True,
        maxh=15,
    )
    for side, x, title, color in [
        ("lower", 42, "Spreekt voor een lagere waardering", ORANGE),
        ("higher", 307, "Spreekt voor een gelijke of hogere waardering", BLUE),
    ]:
        t(title, x, evidence_top + 36, 246, 9, True, color, maxh=22)
        y = evidence_top + 61
        items = v["evidence"][side]
        for index, item in enumerate(items):
            ruimte = max(0, (evidence_top + 195 - y) / (len(items) - index) - 4)
            used = t(
                item["text"] + " " + citation_text(item["source_refs"]),
                x,
                y,
                246,
                9,
                color=MUTED,
                maxh=min(112.2, ruimte),
                min_size=7.5,
            )
            y += used + 4
        if not items:
            y += t(
                "Beperking: geen onderbouwd argument aangeleverd.",
                x,
                y,
                246,
                9,
                color=MUTED,
                maxh=32.4,
            )
    omitted = v.get("omitted", [])
    if omitted:
        t(
            "Wegens ruimte in rekenbijlage: " + ", ".join(omitted) + ".",
            30,
            751,
            535,
            8.5,
            color=MUTED,
            maxh=22,
        )
    p.line(30, 779, 565, 779)
    t(v["footnote"], 30, 786, 517, 8.5, color=MUTED, maxh=30.6)
    t("3", 551, 814, 14, 8.5, color=MUTED, maxh=11, align=2)


def _path_summary(data: Data) -> str:
    return " · ".join(
        f"{row['label']} {number(row['value'])}×"
        if row["value"] is not None
        else f"Nog geen omslag voor {row['label']}: de analyse bevat geen bruikbare waarde."
        for row in data.get("paths", [])
    )


def _curve_summary(v: Data) -> str:
    data = v["curve"]
    summary = []
    if metric := data.get("metric_label"):
        summary.append(metric)
        if (now := data["multiple"].get("now")) is not None:
            summary.append(
                " · ".join(filter(None, ("Nu bij P0 " + number(now) + "×", data.get("now_period"))))
            )
        if history := data["history"]:
            summary.append(
                "Historie " + number(history["low"]) + "–" + number(history["high"]) + "×"
            )
    if paths := _path_summary(data):
        summary.append("Omslag per pad · " + paths)
    return " · ".join(summary + v["notes"] + data["limitations"])


def _curve(p: Drawing, v: Data, spec: Data) -> None:
    data = v["curve"]
    points = data["points"]
    t = p.text
    paths = _path_summary(data)
    bottom, top, left, right = 474.0, 302 + TILES, 85, 537
    notes = list(v["notes"])
    legend = v.get("curve_legend")
    if legend:
        notes.insert(0, legend + ".")
    # De verkoopmaatstaf van Basis staat bij nu, historie, model en de omslagankers.
    metric = (data.get("metric_label") or "") + " "
    limitations = " ".join(notes + data["limitations"]) if points else ""
    notes_top = bottom + (43 if paths else 32)
    if limitations:
        # Maak ruimte voor de beperkingen en behoud ook bij de compacte
        # zonelegenda minstens 80 punten voor de grafiek.
        notes_space = 538 - notes_top
        extra_space = bottom - 318 - TILES - 80
        used = t(
            limitations,
            42,
            notes_top,
            511,
            8.5,
            color=MUTED,
            maxh=notes_space + extra_space,
            measure=True,
        )
        shift = max(0.0, used - notes_space)
        bottom -= shift
        notes_top -= shift
    if paths and points:
        t("Omslag per pad · " + paths, 42, bottom + 32, 511, 8.5, color=MUTED, maxh=11)
    if not points:
        t(
            _curve_summary(v),
            42,
            274 + TILES,
            511,
            10,
            color=MUTED,
            maxh=222,
        )
        return
    q = spec["required_return"]
    h = q if spec["hold_floor"] is None else spec["hold_floor"]
    low, high = data["domain"]
    x: float
    y: float
    ylow, yhigh, ticks = axis_ticks([0, h, q] + [row["annual_return"] for row in points])

    def xx(value: float) -> float:
        return float(left + (value - low) / (high - low) * (right - left))

    compact_zones = (q - h) / (yhigh - ylow) * (bottom - top) < 14
    if compact_zones:
        top = 318 + TILES

    def yy(value: float) -> float:
        return bottom - (value - ylow) / (yhigh - ylow) * (bottom - top)

    for zone_low, zone_high, bg in ((ylow, h, "#fbe3d3"), (h, q, "#eef0f3"), (q, yhigh, "#dcefe2")):
        a, b = max(zone_low, ylow), min(zone_high, yhigh)
        if b > a:
            p.box(left, yy(b), right - left, yy(a) - yy(b), bg, 0)
    history = data["history"]
    vertical: list[float] = []
    topmarks: list[Data] = []
    if history and (history["high"] < low or history["low"] > high):
        history = None
    if history:
        a, b = xx(max(low, history["low"])), xx(min(high, history["high"]))
        c = p.canvas
        c.saveState()
        path = c.beginPath()
        path.rect(a, 842 - bottom, b - a, bottom - top)
        c.clipPath(path, stroke=0)
        for x in range(int(a - (bottom - top)), int(b) + 10, 7):
            p.line(x, bottom, x + bottom - top, top, "#bac4ce", 0.35)
        c.restoreState()
        for x in (a, b):
            p.line(x, top, x, bottom, MUTED, 0.7, [2, 2])
            vertical.append(x)
        topmarks.append(
            dict(
                x=(a + b) / 2,
                label="historie "
                + metric
                + number(history["low"])
                + "–"
                + number(history["high"])
                + "×",
                lane=-1,
            )
        )
    multiple = data["multiple"]
    now = multiple.get("now")
    fund = data["fundamental"]
    if now is not None and low <= now <= high:
        x = xx(now)
        vertical.append(x)
        p.line(x, top, x, bottom, INK, 1.3)
        topmarks.append(
            dict(
                x=x,
                label="nu "
                + metric
                + number(now)
                + "× "
                + data["now_label"]
                + (
                    " → " + pct(multiple["constant_return"])
                    if multiple.get("constant_return") is not None
                    else ""
                ),
                lane=-1,
            )
        )
    if fund is not None and low <= fund <= high:
        x = xx(fund)
        vertical.append(x)
        p.line(x, top, x, bottom, MUTED, 0.7, [2, 2])
        if not v.get("omit_fundamental_label"):
            topmarks.append(
                dict(x=x, label="bij Ke " + pct(data["ke"]) + " → " + number(fund) + "×", lane=1)
            )
    for item in label_positions(topmarks, 42, 553, 289, 8.5, canvas=p.canvas):
        # Two lanes, entirely above the plot. Only labels move.
        t(
            item["label"],
            item["left"],
            (273 if item["lane"] == -1 else 286) + TILES,
            item["width"],
            8.5,
            bool(item["label"].startswith("nu ")),
            MUTED,
            maxh=11,
        )
    coords = [(xx(row["multiple"]), yy(row["annual_return"])) for row in points]
    for (ax, ay), (bx, by) in itertools.pairwise(coords):
        p.line(ax, ay, bx, by, BLUE, 2)
    for tick in sorted({*ticks, 0, h, q}):
        y = yy(tick)
        if tick == 0:
            p.line(left, y, right, y, "#a3abb6", 0.7)
        # Required thresholds have zone labels; do not crowd nearby numeric ticks.
        if tick not in (h, q):
            t(number(tick * 100, 0), 42, y - 5, 36, 8.5, color=MUTED, maxh=11, align=2)
    occupied: list[tuple[float, float, float, float]] = []
    for index, (label, value, color) in enumerate(
        [
            ("KOPEN ≥ " + pct(q), q, "#2f7a4b"),
            ("HOUDEN " + pct(h) + "–" + pct(q), h, MUTED),
            ("VERKOPEN < " + pct(h), ylow, ORANGE),
        ]
    ):
        y = yy(q) - 13 if value == q else yy(h) - 12 if value == h else yy(h) + 5
        width = label_width(label, 8.5)
        x = left + 5
        if compact_zones:
            x = 42 + index * 171
            y = 302 + TILES
            p.box(x - 2, y - 1, width + 4, 13, ("#dcefe2", "#eef0f3", "#fbe3d3")[index], 2)
        t(label, x, y, width, 8.5, True, color, maxh=11)
        occupied.append((x, y, width, 11))
    markers: list[Data] = []
    for key, value, annual, color, opened in [
        ("model", multiple.get("model"), spec["weighted_return"], ORANGE, False),
        ("now", now, multiple.get("constant_return"), INK, False),
        ("hold", multiple.get("hold"), h, INK, True),
        ("required", multiple.get("required"), q, BLUE, True),
    ]:
        if value is None or annual is None or not low <= value <= high:
            continue
        x, y = xx(value), yy(annual)
        p.dot(x, y, 3.6 if key != "now" else 2.4, color, open=opened, stroke=True)
        if key == "now":
            continue
        label = {
            "model": "model " + metric + number(value) + "× → " + pct(annual),
            "hold": "modelzone HOUDEN ≥ " + metric + number(value) + "×",
            "required": "modelzone KOPEN ≥ " + metric + number(value) + "×",
        }[key]
        markers.append(dict(x=x, y=y, label=label, color=color, key=key))
    if not legend:
        for marker in markers:
            plek = place_curve_label(
                marker, coords, vertical, occupied, left, right, top, bottom, [yy(0)]
            )
            if plek is None:
                raise _CurveLabelError(" · ".join(item["label"] for item in markers))
            x, y, w = plek
            t(marker["label"], x, y, w, 8.5, True, marker["color"], maxh=11)
            occupied.append((x, y, w, 11))
    _, _, xticks = axis_ticks([low, high])
    # De uiteinden hebben voorrang boven ronde tussenlabels die te dichtbij vallen.
    label_bounds: list[tuple[float, float]] = []
    for tick in (low, high, *(n for n in xticks if low < n < high)):
        label = number(tick, 0 if tick == int(tick) else 2 if abs(tick) < 0.1 else 1) + "×"
        width = max(32, label_width(label, 8.5))
        x = xx(tick) - width / 2
        if any(x < end and x + width > start for start, end in label_bounds):
            continue
        t(
            label,
            x,
            bottom + 5,
            width,
            8.5,
            color=MUTED,
            maxh=11,
            align=1,
        )
        label_bounds.append((x, x + width))
    t(
        "waardering bij verkoop over "
        + _horizon(v["horizon_years"])
        + " jaar · "
        + data["metric_label"],
        42,
        bottom + 19,
        511,
        8.5,
        color=MUTED,
        maxh=11,
        align=1,
    )
    if limitations:
        t(limitations, 42, notes_top, 511, 8.5, color=MUTED, maxh=538 - notes_top)


def place_curve_label(
    marker: Data,
    curve: list[tuple[float, float]],
    vertical: list[float],
    occupied: list[tuple[float, float, float, float]],
    left: float,
    right: float,
    top: float,
    bottom: float,
    horizontal: list[float],
) -> tuple[float, float, float] | None:
    """Geometry only: keep text clear of all reference lines and curve segments."""
    w = label_width(marker["label"], 8.5)
    x0, y0 = marker["x"], marker["y"]
    xs = [x0 - w - 7, x0 + 7, left + 5, right - w - 5]
    xs += [x + 4 for x in vertical] + [x - w - 4 for x in vertical]
    ys = [y0 + 8, y0 - 20, y0 - 32, y0 + 20, y0 - 44, y0 + 32]
    choices = []
    for y in ys:
        for x in xs:
            if x < left or x + w > right or y < top or y + 11 > bottom:
                continue
            if any(x - 2 < line < x + w + 2 for line in vertical):
                continue
            if any(y - 2 < line < y + 13 for line in horizontal):
                continue
            if any(
                x < bw + bx + 3 and x + w > bx - 3 and y < by + bh + 3 and y + 11 > by - 3
                for bx, by, bw, bh in occupied
            ):
                continue
            crosses = False
            for (ax, ay), (bx, by) in itertools.pairwise(curve):
                a, b = max(ax, x - 3), min(bx, x + w + 3)
                if a > b:
                    continue
                ya = ay + (by - ay) * (a - ax) / (bx - ax)
                yb = ay + (by - ay) * (b - ax) / (bx - ax)
                if min(ya, yb) < y + 14 and max(ya, yb) > y - 3:
                    crosses = True
                    break
            if not crosses:
                choices.append((abs(x + w / 2 - x0) + abs(y - y0), x, y, w))
    if not choices:
        return None
    _, x, y, w = min(choices)
    return x, y, w


def draw(c: Any, pdf: Data, source_page: int) -> None:
    """Teken pagina 3; laat bij tekstoverloop stapsgewijs vaste onderdelen weg."""
    data = copy.deepcopy(pdf)
    v = data["confidence_page"]["valuation_view"]
    v["omitted"] = []
    for attempt in range(4):
        try:
            try:
                _draw(scratch_canvas(), data, source_page)
            except _CurveLabelError as exc:
                v["curve_legend"] = str(exc)
                _draw(scratch_canvas(), data, source_page)
            _draw(c, data, source_page)
        except ValueError as exc:
            if "tekst te lang" not in str(exc) or attempt == 3:
                raise
        else:
            return
        if attempt == 0:
            removed = False
            for items in v["evidence"].values():
                if len(items) == 3:
                    items.pop()
                    removed = True
            if removed:
                v["omitted"].append("derde bewijsitem")
        elif attempt == 1:
            v["omit_fundamental_label"] = True
            v["omitted"].append("label fundamentele lijn")
        elif attempt == 2:
            v["tiles"].pop()
            v["omitted"].append("historietegel")
