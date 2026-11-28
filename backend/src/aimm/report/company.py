"""Pagina 4, het bedrijf (layout fundamentals) uit voorbereide sectorgegevens.

Geport uit aandeel 3.57.2: company_layout.py (draw, _scorecard, _growth, _conversion, _facts),
company_page.py (exporteert draw) en model_display.py (scenario_color).
Alleen layout fundamentals; lege reeksen en blokken tonen een lacune. AIMM-toevoegingen:
_source_rows, de bronnen per boekjaar en waarde onder de onderste blokken, en de kasblokken
_cash_bridge (jaarbrug J1) en _cash_buffer (kasbuffer per jaar) uit het Basispad van de run.
"""

# ruff: noqa: PLR0912, PLR0913, PLR0915, PLR0917, RUF001 — letterlijke handoffgeometrie met Nederlandse typografie

import math
from collections.abc import Callable
from typing import Any

from aimm.report.canvas import Drawing, glyph_width, stringWidth, ticks
from aimm.report.text import citation_text, display_date, labelled_text
from aimm.report.text import plain_text as plain

type Data = dict[str, Any]
type TextFn = Callable[..., float]
type LineFn = Callable[..., None]
type BoxFn = Callable[..., None]

INK = "#1B2430"
MUTED = "#5B6573"
LINE = "#D5DAE0"
BLUE = "#1F5FA8"
HISTORY = "#5B6573"
COMPANION = "#AEB6C1"
STRESS = "#A44E0D"
GLYPHS = "−→←≈≥≤"
STATUS = {
    "sterk": ("Sterk", "#EEF3F9", "#17487F"),
    "gemengd": ("Gemengd", "#F0F2F4", "#3D4652"),
    "let_op": ("Let op", "#FDF0E3", "#8A410B"),
}

# model_display.py: het enige scenariopalet voor alle rapportpagina's.
TYPE_COLORS = {
    "positief": "#17487F",
    "basis": "#6C9BD2",
    "tegenvaller": "#E3A66C",
    "negatief": "#A44E0D",
    "stress": "#A44E0D",
    "herstel": "#6250D6",
}
SCENARIO_TYPES = {
    "Negatief": "negatief",
    "Bescheiden tegenvaller": "tegenvaller",
    "Basis": "basis",
    "Positief": "positief",
}


def scenario_color(name: str) -> str:
    """Accept a canonical scenario name or its validated display type."""
    return TYPE_COLORS[SCENARIO_TYPES.get(name, name)]


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError("Het bedrijf: " + message)


def number(value: float | None, metric: Data) -> str:
    if value is None:
        return "n.v.t."
    precision = metric.get("decimals", 1)
    result = f"{value * 100 if metric['format'] == 'pct' else value:.{precision}f}".replace(
        ".", ","
    )
    return result + ("%" if metric["format"] == "pct" else "")


def value(value_: float | None, metric: Data) -> str:
    return number(value_, metric) + (" " + metric["unit"] if metric["format"] != "pct" else "")


def draw(c: Any, data: Data) -> None:
    cp = data["company_page"]
    x = 36
    w = 523
    pen = Drawing(c, prefix="Het bedrijf", normalizer=plain, glyphs=GLYPHS)
    text, line, box = pen.text, pen.line, pen.box
    c.saveState()
    header_height = text(
        data["company"] + " · het bedrijf", x, 30, 298, 10.5, True, MUTED, maxh=42, min_size=8.5
    )
    header_shift = max(0.0, header_height - 15)
    money = data["currency"] + " " + f"{data['cover']['price']:.2f}".replace(".", ",")
    money += " " + citation_text(data["cover"].get("price_refs", []))
    text(
        display_date(data["as_of"]) + " · koers " + money,
        341,
        30,
        218,
        9.5,
        color=MUTED,
        maxh=15,
        align=2,
    )
    line(x, 51 + header_shift, x + w, 51 + header_shift, INK, 1.4)
    headline_top = 62 + header_shift
    headlineh = text(cp["headline"], x, headline_top, w, 19.5, True, maxh=67, min_size=8.5)
    summary_top = max(100 + header_shift, headline_top + headlineh + 4)
    summaryh = text(cp["summary"], x, summary_top, w, 9.8, maxh=24)
    row2 = max(132, summary_top + summaryh + 4)
    cards = cp.get("scorecard") or []
    if cards:
        _scorecard(cards, row2, text, box)
        score_height = 52 * math.ceil(len(cards) / 3) + 9 * (math.ceil(len(cards) / 3) - 1)
        row2 += score_height + 10
    row3 = row2 + 265
    require(row3 + 196 <= 784, "inhoud past niet op pagina; kort inhoudelijk in.")
    box(36, row2, 257, 254, border=LINE)
    box(302, row2, 257, 254, border=LINE)
    _growth(cp["growth"], row2, text, line, box)
    if cp.get("conversion"):
        _conversion(cp["conversion"], row2, text, line, box)
    else:
        _facts(cp["vulnerability"], 302, row2, 257, 254, text, line, box)
    box(36, row3, 286, 196, border=LINE)
    box(331, row3, 228, 196, border=LINE)
    _cash_bridge(cp["cash_bridge"], row3, text, line, box)
    _cash_buffer(cp["cash_buffer"], row3, text, line)
    if cp["growth"].get("source_rows"):
        _source_rows(cp["growth"], row3 + 205, 784, text, line, box)
    line(x, 789, x + w, 789)
    history = cp["growth"]["history"]
    last = history[-1]["period_end"] if history else None
    foot = (
        (
            "Historie: volledige boekjaren t/m " + display_date(last)
            if last
            else "Historie: " + "[ontbreekt: kerncijfers]"
        )
        + ". Model vanaf "
        + display_date(data["as_of"])
        + ". "
        + data.get("cover", {}).get("cashflow_definition", "")
        + " "
        + cp["cash_note"]
        + " Kwaliteitsoordelen zijn interpretatie. Bronnen: p. 5."
    )
    text(foot, x, 795, w - 15, 8.5, color=MUTED, maxh=34)
    text("4", 545, 819, 14, 9, color=MUTED, maxh=12, align=2)
    c.restoreState()


def _scorecard(cards: list[Data], start: float, text: TextFn, box: BoxFn) -> None:
    cw = (523 - 14) / 3
    for i, card in enumerate(cards):
        x = 36 + (i % 3) * (cw + 7)
        top = start + (i // 3) * 61
        box(x, top, cw, 52, border=LINE)
        label, bg, fg = STATUS[card["status"]]
        chipw = math.ceil(stringWidth(label, "CB", 8.5)) + 12
        box(x + cw - chipw - 8, top + 8, chipw, 14, bg, 7)
        text(label, x + cw - chipw - 3, top + 10, chipw - 10, 8.5, True, fg, maxh=12, align=1)
        text(card["name"], x + 9, top + 8, cw - chipw - 24, 9.6, True, maxh=14)
        text(
            card["why"]
            + (" " + citation_text(card.get("source_refs", [])) if card.get("source_refs") else ""),
            x + 9,
            top + 27,
            cw - 18,
            8.5,
            color=MUTED,
            maxh=22,
        )


def _growth(g: Data, top: float, text: TextFn, line: LineFn, box: BoxFn) -> None:
    x = 48
    w = 233
    text(labelled_text(g["title"]), x, top + 12, w, 11.1, True, maxh=28)
    if not g["history"] and not g["forecast"]:
        text(
            g.get("missing", "[ontbreekt: kerncijfers]"), x, top + 60, w, 9.5, color=MUTED, maxh=50
        )
        return
    refs = sorted({n for h in g["history"] for n in h.get("source_refs", [])})
    text(
        g["primary"]["unit"] + " · kleur = model, grijs = historie " + citation_text(refs),
        x,
        top + 43,
        w,
        8.5,
        color=MUTED,
        maxh=12,
    )
    records = [dict(h, model=False, label=h["period"]) for h in g["history"]] + [
        dict(f, model=True, label=f["period"]) for f in g["forecast"]
    ]
    primary = dict(g["primary"])
    secondary = dict(g["secondary"])
    companion = g.get("companion")
    if "decimals" in g:
        primary["decimals"] = g["decimals"]
    if "secondary_decimals" in g:
        secondary["decimals"] = g["secondary_decimals"]
    values = [r["value"] for r in records]
    if companion:
        values.extend(r["companion"] for r in records)
    if g.get("show_band"):
        values.extend(v for f in g["forecast"] for v in (f["low"], f["high"]))
    lo, hi, grid = ticks(values)
    left = x + 23
    right = x + w
    charttop = top + 69
    bottom = top + 156

    def yy(v: float) -> float:
        return bottom - (v - lo) / (hi - lo) * (bottom - charttop)

    for v in grid:
        y = yy(v)
        line(left, y, right, y, "#E2E6EB", 0.4)
        text(
            number(v, dict(format=primary["format"], decimals=0)),
            x - 7,
            y - 4,
            26,
            8.5,
            color=MUTED,
            maxh=12,
            align=2,
        )
    line(left, yy(0), right, yy(0), "#8592A0", 0.8)
    step = (right - left) / len(records)
    split = left + len(g["history"]) * step
    line(split, charttop - 2, split, bottom + 39, "#8592A0", 0.7, [3, 2])
    annotations = {r["period_index"]: r["text"] for r in g.get("annotations", [])}
    for i, row in enumerate(records):
        center = left + (i + 0.5) * step
        zero = yy(0)
        bw = min(12, (step - 5) / (2 if companion else 1))
        specs = [
            (
                "value",
                scenario_color(g["scenario_type"]) if row["model"] else HISTORY,
                -bw / 2 - 1 if companion else 0,
            )
        ]
        if companion:
            specs.append(
                (
                    "companion",
                    scenario_color(g["scenario_type"]) if row["model"] else COMPANION,
                    bw / 2 + 1,
                )
            )
        for key, color, offset in specs:
            y = yy(row[key])
            outline = row["model"] and key == "companion"
            box(
                center + offset - bw / 2,
                min(zero, y),
                bw,
                max(0.01, abs(y - zero)),
                "#FFFFFF" if outline else color,
                1,
                border=color if outline else None,
            )
        if row["model"] and g.get("show_band"):
            a, b = yy(row["low"]), yy(row["high"])
            line(center, a, center, b, INK, 0.8)
            line(center - 2, a, center + 2, a, INK, 0.8)
            line(center - 2, b, center + 2, b, INK, 0.8)
        text(row["label"], center - step / 2, bottom + 5, step, 8.5, True, maxh=22, align=1)
        text(
            number(row["secondary"], secondary),
            center - step / 2,
            bottom + 25,
            step,
            8.5,
            True,
            STRESS if secondary.get("kind") == "ratio" else INK,
            maxh=12,
            align=1,
        )
        if row["model"] and row["period_index"] in annotations:
            text(
                annotations[row["period_index"]],
                center - step / 2,
                charttop - 14,
                step,
                8.5,
                color=MUTED,
                maxh=12,
                align=1,
            )
    if "reference_history" in g:
        ref = g["history"][g["reference_history"]]
        line(split, yy(ref["value"]), right, yy(ref["value"]), BLUE, 0.7, [2, 2])
    legend = [(g["primary"]["label"], scenario_color(g["scenario_type"]))]
    if companion:
        legend.append((companion["label"], scenario_color(g["scenario_type"])))
    for i, (label, color) in enumerate(legend):
        legend_left = x + i * 121
        box(
            legend_left,
            top + 205,
            8,
            8,
            "#FFFFFF" if i else color,
            1,
            border=color if i else None,
        )
        text(label, legend_left + 12, top + 203, 109, 8.5, color=MUTED, maxh=22)
    caption = (
        "% = " + companion["label"] + " / " + g["primary"]["label"]
        if companion and secondary.get("kind") == "ratio"
        else secondary["label"] + " · " + secondary["unit"]
    )
    text(caption, x, top + 189, w, 8.5, color=MUTED, maxh=12)
    text(g.get("interpretation") or g.get("note"), x, top + 228, w, 8.7, maxh=24)


def _source_rows(g: Data, top: float, limit: float, text: TextFn, line: LineFn, box: BoxFn) -> None:
    """AIMM: per boekjaar en per waarde alle bronnummers; een cel mag meerdere regels
    beslaan. Wat niet boven `limit` past, wordt geweigerd."""
    x = 48
    w = 499
    colw = (w - 70) / 2
    cols = ((x, 66.0), (x + 70, colw - 6), (x + 70 + colw, colw - 6))
    title = labelled_text({"label": "F", "text": "Bronnen per boekjaar"})
    th = text(title, x, top + 10, w, 11.1, True, maxh=28, measure=True)
    rows = []
    cursor = top + 31 + th
    for row in g["source_rows"]:
        cells = (
            row["period"],
            citation_text(row["primary_refs"]) or "–",
            citation_text(row["secondary_refs"]) or "–",
        )
        room = limit - 6 - cursor
        require(room > 0, "bronnen per boekjaar passen niet op de pagina.")
        height = max(
            text(cell, left, cursor, width, 8.5, maxh=room, measure=True)
            for (left, width), cell in zip(cols, cells, strict=True)
        )
        rows.append((cursor, height, cells))
        cursor += height + 5
    box(36, top, 523, cursor + 1 - top, border=LINE)
    text(title, x, top + 10, w, 11.1, True, maxh=28)
    for (left, width), label in zip(
        cols, ("Boekjaar", g["primary"]["label"], g["secondary"]["label"]), strict=True
    ):
        text(label, left, top + 16 + th, width, 8.5, True, MUTED, maxh=12)
    for y, height, cells in rows:
        line(x, y - 3, x + w, y - 3, "#E2E6EB", 0.4)
        for (left, width), cell in zip(cols, cells, strict=True):
            text(cell, left, y, width, 8.5, maxh=height)


def _conversion(conv: Data, top: float, text: TextFn, line: LineFn, box: BoxFn) -> None:
    x = 314
    w = 233
    text(labelled_text(conv["title"]), x, top + 12, w, 11.1, True, maxh=28)
    text(
        conv["numerator"]["label"] + " als % van " + conv["denominator"]["label"] + " · model",
        x,
        top + 43,
        w,
        8.5,
        color=MUTED,
        maxh=22,
    )
    periods = conv["periods"]
    series = conv["series"]
    if not periods:
        text(
            conv.get("limitation", "Geen volledige modelperiode binnen de horizon."),
            x,
            top + 89,
            w,
            9.5,
            color=MUTED,
            maxh=50,
        )
        return
    vals = [v for s in series for v in s["values"] if v is not None]
    lo, hi, grid = ticks(vals or [0])
    left = x + 28
    right = x + w
    charttop = top + 76
    bottom = top + 160

    def yy(v: float) -> float:
        return bottom - (v - lo) / (hi - lo) * (bottom - charttop)

    for v in grid:
        y = yy(v)
        line(left, y, right, y, "#E2E6EB", 0.45)
        text(
            number(v, dict(format="pct", decimals=0)),
            x - 6,
            y - 4,
            30,
            8.5,
            color=MUTED,
            maxh=12,
            align=2,
        )
    line(left, yy(0), right, yy(0), "#8592A0", 0.8)
    step = (right - left) / len(periods)
    bw = min(16, (step - 5) / len(series))
    for i, period in enumerate(periods):
        start = left + i * step + (step - len(series) * bw - 2 * (len(series) - 1)) / 2
        for j, s in enumerate(series):
            v = s["values"][i]
            if v is None:
                continue
            y = yy(v)
            zero = yy(0)
            cx = start + j * (bw + 2)
            box(
                cx,
                min(y, zero),
                bw,
                max(0.01, abs(y - zero)),
                scenario_color(s["scenario_type"] or s["ref"]),
                1,
            )
            if s["ref"] == "Basis":
                text(
                    number(v, dict(format="pct", decimals=0)),
                    cx - 5,
                    min(y, zero) - 15,
                    bw + 10,
                    8.5,
                    True,
                    maxh=12,
                    align=1,
                )
        text(period["label"], left + i * step, bottom + 5, step, 8.5, True, maxh=22, align=1)
    for i, s in enumerate(series):
        legend_left = x + i * 121
        box(legend_left, top + 192, 8, 8, scenario_color(s["scenario_type"] or s["ref"]), 1)
        text(s["label"], legend_left + 12, top + 190, 109, 8.5, color=MUTED, maxh=12)
    legend = ""
    if any(v is None for s in series for v in s["values"]):
        legend = "n.v.t. bij verlies"
    j1 = conv.get("j1")
    if j1:
        legend += (
            (" · " if legend else "")
            + j1.get("label", "J1")
            + " vanaf "
            + display_date(j1["start"])
        )
    text(legend, x, top + 205, w, 8.5, color=MUTED, maxh=12)
    text(conv["note"], x, top + 224, w, 8.7, maxh=27)


_KIND_COLORS = {
    "available": BLUE,
    "debt": "#8B95A3",
    "commitment": STRESS,
    "contingent": STRESS,
    "restricted": "#D5DAE0",
    "risk": STRESS,
}


def _facts(
    block: Data,
    x: float,
    top: float,
    w: float,
    h: float,
    text: TextFn,
    line: LineFn,
    box: BoxFn,
) -> None:
    inner = x + 12
    iw = w - 24
    titleh = text(labelled_text(block["title"]), inner, top + 12, iw, 11.1, True, maxh=28)
    items = block["items"]
    mode = block.get("mode", "bars")
    shared = len({(item["unit"], item["format"]) for item in items}) == 1
    unit = (items[0]["unit"] + " · ") if shared and items[0]["format"] != "pct" else ""
    ph = text(
        unit + block["period"] + " " + citation_text(block.get("source_refs", [])),
        inner,
        top + 17 + titleh,
        iw,
        8.5,
        color=MUTED,
        maxh=22,
    )
    start = top + 24 + titleh + ph
    if not items:
        conclusion_top = start
    elif mode == "columns":
        lo, hi, grid = ticks([item["value"] for item in items])
        charttop = start + 10
        bottom = top + h - 68
        tick_labels = [number(v, items[0]) for v in grid]
        axis_width = max(25, max(stringWidth(label, "C", 8.5) for label in tick_labels) + 2)

        def yy(v: float) -> float:
            return bottom - (v - lo) / (hi - lo) * (bottom - charttop)

        left = inner + axis_width
        right = inner + iw
        for v, label in zip(grid, tick_labels, strict=False):
            y = yy(v)
            line(left, y, right, y, "#E2E6EB", 0.4)
            text(label, inner - 4, y - 5, axis_width, 8.5, color=MUTED, maxh=12, align=2)
        line(left, yy(0), right, yy(0), "#8592A0", 0.8)
        step = (right - left) / len(items)
        for i, item in enumerate(items):
            cx = left + (i + 0.5) * step
            y = yy(item["value"])
            zero = yy(0)
            box(cx - step * 0.23, min(y, zero), step * 0.46, max(0.01, abs(y - zero)), BLUE, 1)
            text(
                number(item["value"], item),
                cx - step / 2,
                min(y, zero) - 14,
                step,
                8.5,
                True,
                maxh=12,
                align=1,
            )
            text(item["name"], cx - step / 2, bottom + 5, step, 8.5, color=MUTED, maxh=22, align=1)
        conclusion_top = top + h - 40
    elif mode == "composition":
        cursor = inner
        for i, item in enumerate(items):
            width = iw * item["value"]
            box(cursor, start, width, 13, BLUE if i % 2 == 0 else HISTORY, 0)
            cursor += width
        text(
            "; ".join(item["name"] + " " + number(item["value"], item) for item in items),
            inner,
            start + 20,
            iw,
            8.5,
            maxh=34,
        )
        conclusion_top = start + 62
    else:
        groups: dict[Any, list[Data]] = {}
        for item in items:
            groups.setdefault(item["group"], []).append(item)
        cursor = start
        for group in groups.values():
            lo, hi, _ = ticks([item["value"] for item in group])
            for item in group:
                valuew = 60 if shared else 88
                amount = number(item["value"], item) if shared else value(item["value"], item)
                name_left = inner + (6 if mode == "cards" else 0)
                name = " ".join([item["name"], citation_text(item.get("source_refs", []))])
                th = text(
                    name.strip(),
                    name_left,
                    cursor + 3,
                    iw - valuew - 5,
                    8.7,
                    True,
                    maxh=22,
                    measure=True,
                )
                vh = text(
                    amount,
                    inner + iw - valuew,
                    cursor + 3,
                    valuew,
                    8.7,
                    True,
                    maxh=22,
                    align=2,
                    measure=True,
                )
                itemh = max(th, vh)
                if mode == "cards":
                    box(inner, cursor, iw, max(30, itemh + 11), "#F4F6F8", 4)
                text(name.strip(), name_left, cursor + 3, iw - valuew - 5, 8.7, True, maxh=22)
                text(amount, inner + iw - valuew, cursor + 3, valuew, 8.7, True, maxh=22, align=2)
                if mode != "cards":
                    a = inner + (0 - lo) / (hi - lo) * iw
                    b = inner + (item["value"] - lo) / (hi - lo) * iw
                    box(
                        min(a, b),
                        cursor + itemh + 7,
                        max(0.01, abs(b - a)),
                        8,
                        _KIND_COLORS[item["kind"]],
                        1,
                    )
                cursor += max(32, itemh + 20)
                if item.get("note"):
                    nh = text(item["note"], inner, cursor - 3, iw, 8.5, color=MUTED, maxh=22)
                    cursor += nh
        conclusion_top = cursor + 3
    notes = [block.get("context") or block.get("note")]
    notes.extend(item["context"] for item in items if item.get("context"))
    text(
        " ".join(plain(n) for n in notes if n),
        inner,
        conclusion_top,
        iw,
        8.7,
        maxh=top + h - 5 - conclusion_top,
    )


def _amount(value_: float) -> str:
    return number(value_, dict(format="number", decimals=1)).replace("-", "−")


def _cash_bridge(bridge: Data, top: float, text: TextFn, line: LineFn, box: BoxFn) -> None:
    """AIMM: de opgeslagen jaarbrug J1, één rij per stroom; staven vanaf nul, geen cumulatie."""
    x = 48
    w = 262
    th = text(labelled_text(bridge["title"]), x, top + 12, w, 11.1, True, maxh=28)
    ph = text(bridge["period"], x, top + 17 + th, w, 8.5, color=MUTED, maxh=22)
    cursor = top + 22 + th + ph
    rows = bridge["rows"]
    if not rows:
        text(bridge["note"], x, cursor + 4, w, 9.5, color=MUTED, maxh=top + 190 - cursor)
        return
    step = min(14.0, (top + 190 - cursor) / len(rows))
    require(step >= 10.5, "kasbrug past niet op de pagina.")
    scale = max(abs(row["value"]) for row in rows) or 1.0
    plotleft, plotright = x + 128, x + 206
    for row in rows:
        label = (row["sign"] + " " if row["sign"] else "") + row["name"]
        text(label, x, cursor, 124, 8.5, row["bold"], INK if row["bold"] else MUTED, maxh=11)
        bar = abs(row["value"]) / scale * (plotright - plotleft)
        color = BLUE if row["bold"] else COMPANION if row["sign"] == "−" else HISTORY
        box(plotleft, cursor + 1.5, max(0.6, bar), 7, color, 1)
        text(_amount(row["value"]), x + 208, cursor, 54, 8.5, row["bold"], maxh=11, align=2)
        cursor += step


def _cash_buffer(block: Data, top: float, text: TextFn, line: LineFn) -> None:
    """AIMM: kas, buffer en bufferruimte per jaarultimo; bij een tekort het opgeslagen tekort.

    Eén regel per jaarultimo. Lettergrootte en rijafstand volgen het aantal jaarrijen (8,5 pt,
    anders 7,5 pt), de kolombreedtes de breedste afgeronde cel; past het niet, dan weigert het
    rapport in plaats van rijen weg te laten."""
    x = 339
    w = 212
    th = text(labelled_text(block["title"]), x, top + 12, w, 11.1, True, maxh=28)
    ph = text(block["period"], x, top + 17 + th, w, 8.5, color=MUTED, maxh=22)
    cursor = top + 22 + th + ph
    rows = block["rows"]
    if not rows:
        text(block["note"], x, cursor + 4, w, 9.5, color=MUTED, maxh=top + 190 - cursor)
        return
    header = ("Jaar", "Kas", "Buffer", "Bufferruimte")
    cells = [
        (
            row["period"],
            _amount(row["cash"]),
            _amount(row["buffer"]),
            _amount(row["room"])
            if row["shortfall_label"] is None
            else row["shortfall_label"] + " " + _amount(row["shortfall"]),
        )
        for row in rows
    ]
    short = [row["shortfall_label"] is not None for row in rows]
    gap = 4.0
    for size in (8.5, 7.5):
        lead = size * 1.2
        body = cursor + lead + 3
        step = 15.0 if len(rows) == 1 else min(15.0, (top + 193 - lead - body) / (len(rows) - 1))
        widths = [
            max(
                glyph_width(cell, "CB" if bold else "C", size, GLYPHS) + 1
                for cell, bold in [(header[i], True)]
                + [(r[i], i == 3 and s) for r, s in zip(cells, short, strict=True)]
            )
            for i in range(4)
        ]
        if step >= lead and sum(widths) + 3 * gap <= w:
            break
    require(
        step >= lead and sum(widths) + 3 * gap <= w,
        f"kasbuffer met {len(rows)} jaarrijen past niet leesbaar op de pagina.",
    )
    # Jaar links; de bedragkolommen rechts uitgelijnd en verdelen de overige breedte.
    spare = (w - sum(widths) - 3 * gap) / 3
    widths = [widths[0], *(width + spare for width in widths[1:])]
    lefts = [x + sum(widths[:i]) + i * gap for i in range(4)]
    cols = [
        (left, width, 0 if i == 0 else 2)
        for i, (left, width) in enumerate(zip(lefts, widths, strict=True))
    ]
    for (left, width, align), label in zip(cols, header, strict=True):
        text(label, left, cursor, width, size, True, MUTED, maxh=lead + 0.5, align=align)
    cursor = body
    for values, tekort in zip(cells, short, strict=True):
        # Een tekort staat vet in de kleur van de stress.
        styles = ((False, INK),) * 3 + ((tekort, STRESS if tekort else INK),)
        # Een scheidingslijn alleen als er ruimte tussen de regels is; anders raakt ze de cijfers.
        if step - lead >= 2:
            line(x, cursor - (step - lead) / 2, x + w, cursor - (step - lead) / 2, "#E2E6EB", 0.4)
        for (left, width, align), cell, (bold, color) in zip(cols, values, styles, strict=True):
            text(cell, left, cursor, width, size, bold, color, maxh=lead + 0.5, align=align)
        cursor += step
